using Rea.Core.Rpg;

namespace Rea.Core.Spatial;

// LOTE-046-C (EXPERIMENTAL, somente dados sintéticos): comportamento autônomo das criaturas, decidido só aqui, em ticks
// e inteiros. O combate continua o do B2 (mesmas fórmulas, XP e recompensas); muda quem emite o ataque.

public enum Temper
{
    /// <summary>Não inicia combate nem revida.</summary>
    Passive,

    /// <summary>Revida quando atacada.</summary>
    Reactive,

    /// <summary>Inicia o combate ao detectar um alvo elegível.</summary>
    Aggressive,
}

public enum Mode
{
    Idle,
    Patrol,
    Chase,
    Attack,
    Return,
    Defeated,
    Respawn,
}

/// <summary>
/// Configuração de uma criatura, em unidades e ticks: alcance de percepção e de ataque (centro a centro), raio de
/// patrulha em torno da origem (0 = não patrulha), distância máxima de perseguição a partir da origem e ticks até
/// ressurgir (0 = não ressurge). A velocidade é a do corpo (<see cref="BodySpec.Speed"/>).
/// </summary>
public sealed record Behaviour(Temper Profile, long Perception, long AttackRange, long Patrol, long Leash, long Respawn);

/// <summary>
/// Estado comportamental, salvo com o resto. <see cref="Until"/>: fim do repouso ou da patrulha, ou tick do
/// ressurgimento. <see cref="GoalX"/>/<see cref="GoalY"/>: destino da patrulha, último lugar onde o alvo foi visto ou
/// a origem. <see cref="WayX"/>: próximo ponto da rota (−1 = nenhum). <see cref="Seen"/>: último tick com o alvo à vista.
/// <see cref="Calm"/>: até quando não procura outro alvo, depois de desistir. <see cref="LastX"/> e <see cref="Stalls"/>:
/// detecção de quem tenta andar e não sai do lugar.
/// </summary>
public sealed record Mind(Mode Mode, long Until, long GoalX, long GoalY, long WayX, long WayY, long Seen, long Calm, long LastX, long LastY, int Stalls);

/// <summary>Configurações e origens, na ordem das entidades do estado; o cache de rota é derivado do terreno.</summary>
public sealed class Autonomy(IReadOnlyList<Behaviour?> behaviours, IReadOnlyList<(long X, long Y)> homes)
{
    public IReadOnlyList<Behaviour?> Behaviours { get; } = behaviours;

    public IReadOnlyList<(long X, long Y)> Homes { get; } = homes;

    internal Dictionary<long, bool> Edges { get; } = [];
}

public static class Behaviours
{
    public const int ThinkTicks = 6;
    public const int IdleTicks = 60;
    public const int IdleStagger = 7;
    public const int PatrolTicks = 300;
    public const int LostSightTicks = 90;
    public const int CalmTicks = 90;
    public const int MaxStalls = 5;
    public const long StallDistance = 50_000;
    public const long ArriveDistance = 250_000;
    public const long LeashSlack = Motion.Unit;
    public const int SearchLimit = 1500;
    public const int ReturnLimit = 4000;
    public const long RouteMargin = 2 * Motion.Unit;

    public const long MinAttackRange = 900_000;
    public const long MaxAttackRange = 10 * Motion.Unit;
    public const long MaxPerception = 30 * Motion.Unit;
    public const long MaxLeash = 60 * Motion.Unit;
    public const long MaxRespawn = 27_000;

    public static bool Valid(Behaviour b)
    {
        ArgumentNullException.ThrowIfNull(b);
        return b.Perception is >= 0 and <= MaxPerception && b.AttackRange is >= MinAttackRange and <= MaxAttackRange
            && b.Leash is >= 0 and <= MaxLeash && b.Patrol >= 0 && b.Patrol <= b.Leash && b.Respawn is >= 0 and <= MaxRespawn;
    }

    public static Mind Start(long x, long y, long until) => new(Mode.Idle, until, 0, 0, -1, -1, 0, 0, x, y, 0);

    /// <summary>A direção, das 256, que mais aponta para (dx, dy); empate, a menor.</summary>
    public static int Toward(long dx, long dy)
    {
        var (best, most) = (0, long.MinValue);
        for (var heading = 0; heading < Motion.Headings; heading++)
        {
            var (ux, uy) = Motion.Direction(heading);
            var dot = checked((dx * ux) + (dy * uy));
            if (dot > most)
            {
                (best, most) = (heading, dot);
            }
        }

        return best;
    }

    // Partilhado com a aproximação do jogador (Combat.Pursue, LOTE-047-A).

    /// <summary>Quer andar e quase não saiu do lugar desde a última decisão.</summary>
    internal static bool Stuck(Body body, long lastX, long lastY) =>
        body.Moving && Math.Abs(body.X - lastX) + Math.Abs(body.Y - lastY) < StallDistance;

    internal static bool Arrived(Body body, long x, long y)
    {
        var near = Math.Max(ArriveDistance, body.Speed / Motion.TickRate);
        return Math.Abs(body.X - x) <= near && Math.Abs(body.Y - y) <= near;
    }

    /// <summary>Os corpos vivos que bloqueiam a rota de <paramref name="i"/>; o alvo (−1 = nenhum) não bloqueia.</summary>
    internal static List<(long X, long Y)> Others(IReadOnlyList<Combatant> combatants, IReadOnlyList<Body> bodies, int i, int target)
    {
        var others = new List<(long X, long Y)>(bodies.Count);
        for (var j = 0; j < bodies.Count; j++)
        {
            if (j != i && j != target && combatants[j].Alive)
            {
                others.Add((bodies[j].X, bodies[j].Y));
            }
        }

        return others;
    }

    /// <summary>Um corpo pousado no terreno em (x, y).</summary>
    internal static Body Standing(SpatialRules rules, Body body, long x, long y) =>
        body with { X = x, Y = y, Z = Ground.Support(rules.Terrain!, x, y, rules.Physics!.Radius) };

    /// <summary>
    /// Reação imediata ao que o comando de um personagem acabou de produzir: a derrota de uma criatura começa a contagem
    /// do ressurgimento; a reativa (e a agressiva) passa a perseguir quem a feriu, se ele está dentro do seu território.
    /// </summary>
    internal static (SpatialState State, IReadOnlyList<RpgEvent> Events) Observe(SpatialRules rules, SpatialState state, IReadOnlyList<RpgEvent> events)
    {
        if (rules.Autonomy is not { } autonomy)
        {
            return (state, events);
        }

        var turn = new Turn(rules, autonomy, state);
        turn.Events.AddRange(events);
        foreach (var item in events)
        {
            switch (item)
            {
                case Damaged hit:
                    turn.Provoke(Field.Find(state, hit.TargetId), Field.Find(state, hit.EntityId));
                    break;
                case Affected { Kind: EffectKind.Debuff or EffectKind.Dot } curse: // LOTE-047-B: enfraquecer ou ferir também provoca
                    turn.Provoke(Field.Find(state, curse.TargetId), Field.Find(state, curse.EntityId));
                    break;
                case Defeated death:
                    turn.Fall(Field.Find(state, death.EntityId));
                    break;
            }
        }

        return (turn.Result(), turn.Events);
    }

    /// <summary>As decisões do tick atual, na ordem das entidades, antes do movimento.</summary>
    public static (SpatialState State, IReadOnlyList<RpgEvent> Events) Think(SpatialRules rules, SpatialState state)
    {
        ArgumentNullException.ThrowIfNull(rules);
        ArgumentNullException.ThrowIfNull(state);
        if (rules.Autonomy is not { } autonomy)
        {
            return (state, []);
        }

        var turn = new Turn(rules, autonomy, state);
        for (var i = 0; i < state.Combatants.Count; i++)
        {
            if (autonomy.Behaviours[i] is { } config)
            {
                turn.Act(i, config);
            }
        }

        return (turn.Result(), turn.Events);
    }

    /// <summary>Cópia de trabalho do estado durante um tick.</summary>
    private sealed class Turn(SpatialRules rules, Autonomy autonomy, SpatialState state)
    {
        private readonly Combatant[] _combatants = [.. state.Combatants];
        private readonly Body[] _bodies = [.. state.Bodies];
        private readonly Mind?[] _minds = [.. state.Minds!];
        private readonly Fighter[]? _fighters = state.Fighters is null ? null : [.. state.Fighters];
        private ulong _random = state.Random;

        public List<RpgEvent> Events { get; } = [];

        private long Now => state.Tick;

        public SpatialState Result() => state with { Random = _random, Combatants = _combatants, Bodies = _bodies, Minds = _minds, Fighters = _fighters };

        public void Provoke(int victim, int attacker)
        {
            if (victim < 0 || attacker < 0 || autonomy.Behaviours[victim] is not { } config || config.Profile == Temper.Passive
                || !_combatants[victim].Alive || _combatants[attacker].Kind != Kind.Character || !_combatants[attacker].Alive
                || _minds[victim]!.Mode is Mode.Chase or Mode.Attack)
            {
                return;
            }

            var home = autonomy.Homes[victim];
            if (!Navigation.Far(_bodies[attacker].X, _bodies[attacker].Y, home.X, home.Y, config.Leash))
            {
                Engage(victim, attacker);
            }
        }

        public void Fall(int i)
        {
            if (i < 0 || autonomy.Behaviours[i] is not { } config)
            {
                return;
            }

            _combatants[i] = _combatants[i] with { Target = null };
            _bodies[i] = _bodies[i] with { Moving = false };
            _minds[i] = Start(_bodies[i].X, _bodies[i].Y, config.Respawn > 0 ? checked(Now + config.Respawn) : 0) with { Mode = Mode.Defeated };
        }

        public void Act(int i, Behaviour config)
        {
            var mind = _minds[i]!;
            if (!_combatants[i].Alive)
            {
                if (mind.Mode == Mode.Defeated && config.Respawn > 0 && Now >= mind.Until)
                {
                    _minds[i] = mind with { Mode = Mode.Respawn };
                }

                if (_minds[i]!.Mode == Mode.Respawn)
                {
                    Rise(i);
                }

                return;
            }

            if (_fighters is not null && _fighters[i].Stage != Stage.None)
            {
                return; // LOTE-047-A: golpe em andamento; a criatura fica comprometida até o fim da recuperação
            }

            var think = (Now + i) % ThinkTicks == 0;
            var body = _bodies[i];
            if (think)
            {
                _minds[i] = mind with { Stalls = Stuck(body, mind.LastX, mind.LastY) ? mind.Stalls + 1 : 0, LastX = body.X, LastY = body.Y };
            }

            switch (_minds[i]!.Mode)
            {
                case Mode.Idle:
                    Idle(i, config, think);
                    break;
                case Mode.Patrol:
                    Patrol(i, config, think);
                    break;
                case Mode.Chase or Mode.Attack:
                    Chase(i, config, think);
                    break;
                case Mode.Return:
                    Return(i, think);
                    break;
            }

            Steer(i);
        }

        private void Idle(int i, Behaviour config, bool think)
        {
            if ((think && Acquire(i, config)) || config.Patrol == 0 || Now < _minds[i]!.Until)
            {
                return;
            }

            var random = new SplitMix64(_random);
            var heading = random.NextBelow(Motion.Headings);
            var distance = (long)random.NextBelow(checked((int)config.Patrol));
            _random = random.State;
            var home = autonomy.Homes[i];
            var (ux, uy) = Motion.Direction(heading);
            var (x, y) = (home.X + Ground.FloorDiv(ux * distance, Motion.Unit), home.Y + Ground.FloorDiv(uy * distance, Motion.Unit));
            var way = Route(i, -1, x, y, null, config.Leash + RouteMargin, SearchLimit);
            _minds[i] = way is { } next
                ? _minds[i]! with { Mode = Mode.Patrol, Until = Now + PatrolTicks, GoalX = x, GoalY = y, WayX = next.X, WayY = next.Y, Stalls = 0 }
                : _minds[i]! with { Until = Now + IdleTicks };
        }

        private void Patrol(int i, Behaviour config, bool think)
        {
            if (think && Acquire(i, config))
            {
                return;
            }

            var mind = _minds[i]!;
            if (Arrived(i, mind.GoalX, mind.GoalY) || Now >= mind.Until || mind.Stalls >= MaxStalls)
            {
                Rest(i);
                return;
            }

            if (Due(i, think))
            {
                if (Route(i, -1, mind.GoalX, mind.GoalY, null, config.Leash + RouteMargin, SearchLimit) is { } next)
                {
                    _minds[i] = mind with { WayX = next.X, WayY = next.Y };
                }
                else
                {
                    Rest(i);
                }
            }
        }

        private void Chase(int i, Behaviour config, bool think)
        {
            var target = _combatants[i].Target is { } id ? Field.Find(state, id) : -1;
            if (target < 0 || !_combatants[target].Alive)
            {
                GiveUp(i);
                return;
            }

            var (body, prey, home) = (_bodies[i], _bodies[target], autonomy.Homes[i]);
            var limit = config.Leash + LeashSlack;
            if (Navigation.Far(body.X, body.Y, home.X, home.Y, limit) || Navigation.Far(prey.X, prey.Y, home.X, home.Y, limit))
            {
                GiveUp(i);
                return;
            }

            var close = Combat.Within(body, prey, config.AttackRange);
            var visible = Navigation.LineOfSight(rules.Terrain!, body, prey);
            var mind = _minds[i]!;
            if (visible)
            {
                _minds[i] = mind = mind with { Seen = Now, GoalX = prey.X, GoalY = prey.Y };
            }

            if (close && visible)
            {
                _minds[i] = mind with { Mode = Mode.Attack, WayX = -1, WayY = -1, Stalls = 0 };
                _bodies[i] = body with { Moving = false, Heading = Toward(prey.X - body.X, prey.Y - body.Y) };
                if (Now >= body.ReadyAt && _fighters is not null)
                {
                    var armory = rules.Armory!;
                    Combat.Begin(armory.Profiles[armory.Known[i][0]], _combatants, _bodies, _fighters, i, target, Now, Events);
                }
                else if (Now >= body.ReadyAt)
                {
                    Strike(i, config);
                }

                return;
            }

            _minds[i] = mind = mind with { Mode = Mode.Chase };
            if (Now - mind.Seen >= LostSightTicks || (!visible && Arrived(i, mind.GoalX, mind.GoalY)) || mind.Stalls >= MaxStalls)
            {
                GiveUp(i);
                return;
            }

            if (Due(i, think))
            {
                // Basta chegar a uma célula de onde o alvo esteja ao alcance e à vista.
                Func<long, long, bool>? accept = visible ? (x, y) => Combat.CanHit(rules, Standing(rules, prey, x, y), prey, config.AttackRange) : null;
                if (Route(i, target, mind.GoalX, mind.GoalY, accept, config.Leash + RouteMargin, SearchLimit) is { } next)
                {
                    _minds[i] = mind with { WayX = next.X, WayY = next.Y };
                }
                else
                {
                    GiveUp(i);
                }
            }
        }

        private void Return(int i, bool think)
        {
            var home = autonomy.Homes[i];
            if (Arrived(i, home.X, home.Y))
            {
                Rest(i);
                return;
            }

            if (Due(i, think))
            {
                var next = Route(i, -1, home.X, home.Y, null, 0, ReturnLimit);
                _minds[i] = _minds[i]! with { WayX = next?.X ?? -1, WayY = next?.Y ?? -1 };
            }
        }

        /// <summary>Rota nova nos ticks de decisão e ao chegar ao ponto atual.</summary>
        private bool Due(int i, bool think) => think || (_minds[i]!.WayX >= 0 && Arrived(i, _minds[i]!.WayX, _minds[i]!.WayY));

        private void Steer(int i)
        {
            var (mind, body) = (_minds[i]!, _bodies[i]);
            if (mind.Mode is not (Mode.Patrol or Mode.Chase or Mode.Return))
            {
                return;
            }

            _bodies[i] = mind.WayX < 0
                ? body with { Moving = false }
                : body with { Moving = true, Heading = Toward(mind.WayX - body.X, mind.WayY - body.Y) };
        }

        private bool Arrived(int i, long x, long y) => Behaviours.Arrived(_bodies[i], x, y);

        private (long X, long Y)? Route(int i, int target, long x, long y, Func<long, long, bool>? accept, long bound, int limit)
        {
            var others = Others(_combatants, _bodies, i, target);
            var home = autonomy.Homes[i];
            return Navigation.Next(rules, others, _bodies[i].X, _bodies[i].Y, x, y, accept, home.X, home.Y, bound, limit);
        }

        /// <summary>Só a agressiva procura alvo: o personagem vivo mais próximo que ela percebe, vê e pode perseguir.</summary>
        private bool Acquire(int i, Behaviour config)
        {
            if (config.Profile != Temper.Aggressive || Now < _minds[i]!.Calm)
            {
                return false;
            }

            var (best, nearest, home) = (-1, Int128.Zero, autonomy.Homes[i]);
            for (var j = 0; j < _bodies.Length; j++)
            {
                if (_combatants[j].Kind != Kind.Character || !_combatants[j].Alive)
                {
                    continue;
                }

                var gap = Field.SquaredDistance(_bodies[i], _bodies[j]);
                if (gap <= (Int128)config.Perception * config.Perception && (best < 0 || gap < nearest)
                    && !Navigation.Far(_bodies[j].X, _bodies[j].Y, home.X, home.Y, config.Leash)
                    && Navigation.LineOfSight(rules.Terrain!, _bodies[i], _bodies[j]))
                {
                    (best, nearest) = (j, gap);
                }
            }

            if (best < 0)
            {
                return false;
            }

            Engage(i, best);
            return true;
        }

        private void Engage(int i, int target)
        {
            var id = _combatants[target].Id;
            if (_combatants[i].Target != id)
            {
                _combatants[i] = _combatants[i] with { Target = id };
                Events.Add(new Targeted(Now + 1, _combatants[i].Id, id));
            }

            _minds[i] = _minds[i]! with { Mode = Mode.Chase, GoalX = _bodies[target].X, GoalY = _bodies[target].Y, WayX = -1, WayY = -1, Seen = Now, Stalls = 0 };
        }

        private void Rest(int i)
        {
            _minds[i] = _minds[i]! with { Mode = Mode.Idle, Until = Now + IdleTicks, WayX = -1, WayY = -1, Stalls = 0 };
            _bodies[i] = _bodies[i] with { Moving = false };
        }

        private void GiveUp(int i)
        {
            var home = autonomy.Homes[i];
            _combatants[i] = _combatants[i] with { Target = null };
            _minds[i] = _minds[i]! with { Mode = Mode.Return, GoalX = home.X, GoalY = home.Y, WayX = -1, WayY = -1, Calm = Now + CalmTicks, Stalls = 0 };
            _bodies[i] = _bodies[i] with { Moving = false };
        }

        private void Strike(int i, Behaviour config)
        {
            var space = new Arm(rules, _combatants, _bodies, config.AttackRange);
            var (after, events) = Battle.Step(rules.Combat, new BattleState(Now, _random, _combatants), new Attack(_combatants[i].Id), 0, space);
            _random = after.Random;
            for (var j = 0; j < _combatants.Length; j++)
            {
                _combatants[j] = after.Combatants[j];
                if (!_combatants[j].Alive)
                {
                    _bodies[j] = _bodies[j] with { Moving = false };
                }
            }

            _bodies[i] = _bodies[i] with { ReadyAt = checked(Now + rules.Settings.Recovery) };
            Events.AddRange(events);
        }

        /// <summary>Ressurge na origem, com vida e energia cheias, quando o lugar está livre; senão tenta no próximo tick.</summary>
        private void Rise(int i)
        {
            var (physics, home, body) = (rules.Physics!, autonomy.Homes[i], _bodies[i]);
            if (Ground.Overlaps(_combatants, _bodies, i, home.X, home.Y, physics.Radius))
            {
                return;
            }

            // LOTE-048-B-R2: sem espaço reservado no chão para o que pode deixar, espera; volta sozinha quando houver.
            if (rules.Rewards is { } rewards && !Looting.Room(rewards, _combatants, state.Drops!.Count, i))
            {
                return;
            }

            var derived = Battle.Derive(rules.Combat, _combatants[i], "/entities");
            var id = _combatants[i].Id;
            _combatants[i] = _combatants[i] with { Health = derived.MaxHealth, Energy = derived.MaxEnergy, Target = null };
            var z = Ground.Support(rules.Terrain!, home.X, home.Y, physics.Radius);
            _bodies[i] = new Body(home.X, home.Y, z, 0, 0, 0, false, body.Speed, Now);
            _minds[i] = Start(home.X, home.Y, Now + IdleTicks);
            if (_fighters is not null)
            {
                _fighters[i] = Fighter.Fresh with { Life = checked(_fighters[i].Life + 1) };
            }

            for (var j = 0; j < _combatants.Length; j++)
            {
                // A vida nova não herda o alvo que alguém tinha na anterior.
                if (_combatants[j].Target == id)
                {
                    _combatants[j] = _combatants[j] with { Target = null };
                }
            }

            Events.Add(new Respawned(Now + 1, id));
        }

        /// <summary>O alcance do ataque desta criatura é o da configuração; as fórmulas do golpe são as mesmas.</summary>
        private sealed class Arm(SpatialRules rules, Combatant[] combatants, Body[] bodies, long range) : ISpace
        {
            public bool Reaches(Combatant from, Combatant to, int meters) =>
                Field.SquaredDistance(Of(from), Of(to)) <= (Int128)range * range && Navigation.LineOfSight(rules.Terrain!, Of(from), Of(to));

            public Int128 Distance(Combatant from, Combatant to) => Field.SquaredDistance(Of(from), Of(to));

            private Body Of(Combatant combatant) => bodies[Array.FindIndex(combatants, c => c.Id == combatant.Id)];
        }
    }
}
