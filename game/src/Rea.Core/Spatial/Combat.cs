using Rea.Core.Rpg;

namespace Rea.Core.Spatial;

// LOTE-047-A (EXPERIMENTAL, somente dados sintéticos): o ciclo de um ataque no espaço contínuo, igual para personagens e
// criaturas. Dano, defesa, XP e recompensa continuam os do B2 (Battle); aqui se decide só quando e se o golpe acerta.

/// <summary>Só distingue a apresentação e o alcance esperado; a regra do acerto é a mesma (sem projétil físico).</summary>
public enum Style
{
    Melee,
    Ranged,
}

/// <summary>
/// Um ataque configurável, em ticks e unidades: preparação, recuperação, intervalo entre o início de dois ataques e alcance
/// centro a centro. Não tem potência: o dano é sempre o do ataque básico.
/// </summary>
public sealed record AttackProfile(string Id, Style Style, int Windup, int Recovery, int Interval, long Range);

public enum Stage
{
    None,
    Windup,
    Recovery,
}

/// <summary>
/// Intenção do jogador: atacar <see cref="Target"/> (na vida <see cref="Life"/>) até cancelar ou o alvo deixar de valer.
/// <see cref="WayX"/>: próximo ponto da rota (−1 = nenhum). <see cref="LastX"/> e <see cref="Stalls"/> detectam travamento.
/// </summary>
public sealed record Order(string Attack, string Target, long Life, long WayX, long WayY, long LastX, long LastY, int Stalls);

/// <summary>
/// Estado de combate de uma entidade, salvo com o resto. <see cref="Life"/> conta os ressurgimentos: um golpe preparado
/// contra uma vida não vale para a seguinte. <see cref="Until"/>: tick do impacto, ou do fim da recuperação.
/// </summary>
public sealed record Fighter(long Life, Stage Stage, string? Attack, string? Target, long TargetLife, long Until, Order? Order)
{
    public static readonly Fighter Fresh = new(0, Stage.None, null, null, 0, 0, null);

    public Fighter Idle() => Fresh with { Life = Life, Order = Order };
}

/// <summary>Catálogo de ataques e os de cada entidade, na ordem do estado. O primeiro é o que uma criatura usa.</summary>
public sealed class Armory(IReadOnlyDictionary<string, AttackProfile> profiles, IReadOnlyList<IReadOnlyList<string>> known)
{
    public IReadOnlyDictionary<string, AttackProfile> Profiles { get; } = profiles;

    public IReadOnlyList<IReadOnlyList<string>> Known { get; } = known;

    public int LongestInterval { get; } = profiles.Values.Select(p => p.Interval).DefaultIfEmpty(0).Max();
}

public static class Combat
{
    public const int MaxProfiles = 64;
    public const int MaxKnown = 8;
    public const int MaxPhase = 300;
    public const int MaxInterval = Field.MaxRecovery;

    /// <summary>Folga com que a aproximação entra no alcance (no máximo um terço dele).</summary>
    public const long Slack = 500_000;
    public const long MinRange = Behaviours.MinAttackRange;
    public const long MaxRange = 30 * Motion.Unit;

    /// <summary>Além disto o alvo não é ordenado nem seguido.</summary>
    public const long PursuitLimit = 30 * Motion.Unit;
    public const int SearchLimit = Behaviours.ReturnLimit;

    public static bool Valid(AttackProfile p)
    {
        ArgumentNullException.ThrowIfNull(p);
        return p.Windup is >= 1 and <= MaxPhase && p.Recovery is >= 1 and <= MaxPhase
            && p.Interval >= p.Windup + p.Recovery && p.Interval <= MaxInterval && p.Range is >= MinRange and <= MaxRange;
    }

    /// <summary>Alvo elegível: vivo e do outro tipo (personagem × criatura).</summary>
    public static bool Eligible(Combatant actor, Combatant target)
    {
        ArgumentNullException.ThrowIfNull(actor);
        ArgumentNullException.ThrowIfNull(target);
        return target.Alive && target.Kind != actor.Kind;
    }

    /// <summary>O critério único de acerto, para jogador e criaturas: distância nos três eixos e linha de visão.</summary>
    public static bool CanHit(SpatialRules rules, Body from, Body to, long range)
    {
        ArgumentNullException.ThrowIfNull(rules);
        return Within(from, to, range) && Navigation.LineOfSight(rules.Terrain!, from, to);
    }

    public static bool Within(Body from, Body to, long range) => Field.SquaredDistance(from, to) <= (Int128)range * range;

    /// <summary>Começa a preparação: para, encara o alvo e conta o intervalo. O dano só vem em <see cref="Resolve"/>.</summary>
    internal static void Begin(AttackProfile profile, Combatant[] combatants, Body[] bodies, Fighter[] fighters, int i, int target, long now, List<RpgEvent> events)
    {
        var (body, prey) = (bodies[i], bodies[target]);
        var impact = checked(now + profile.Windup);
        fighters[i] = fighters[i] with
        {
            Stage = Stage.Windup, Attack = profile.Id, Target = combatants[target].Id, TargetLife = fighters[target].Life, Until = impact,
        };
        bodies[i] = body with
        {
            Moving = false, Heading = Behaviours.Toward(prey.X - body.X, prey.Y - body.Y), ReadyAt = checked(now + profile.Interval),
        };
        events.Add(new Swung(now + 1, combatants[i].Id, combatants[target].Id, profile.Id, "windup", impact, null));
    }

    /// <summary>
    /// Impactos e fins de recuperação do tick, na ordem das entidades: quem cai antes, no mesmo tick, não golpeia. Alvo,
    /// vida do alvo, alcance e linha de visão são conferidos de novo aqui; se algo falha, o golpe erra e não há dano.
    /// </summary>
    internal static SpatialState Resolve(SpatialRules rules, SpatialState state, List<RpgEvent> events)
    {
        for (var i = 0; i < state.Combatants.Count; i++)
        {
            var fighter = state.Fighters![i];
            if (fighter.Stage == Stage.None || state.Tick < fighter.Until)
            {
                continue;
            }

            state = fighter.Stage == Stage.Windup
                ? Impact(rules, state, i, fighter, events)
                : state with { Fighters = With(state.Fighters, i, fighter.Idle()) };
        }

        return state;
    }

    private static SpatialState Impact(SpatialRules rules, SpatialState state, int i, Fighter fighter, List<RpgEvent> events)
    {
        var profile = rules.Armory!.Profiles[fighter.Attack!];
        var target = Field.Find(state, fighter.Target!);
        var (actor, victim) = (state.Combatants[i], state.Combatants[target]);
        var miss = state.Fighters![target].Life != fighter.TargetLife ? "respawned"
            : !Eligible(actor, victim) ? "defeated"
            : !Within(state.Bodies[i], state.Bodies[target], profile.Range) ? "range"
            : !Navigation.LineOfSight(rules.Terrain!, state.Bodies[i], state.Bodies[target]) ? "sight" : null;
        var until = checked(state.Tick + profile.Recovery);
        events.Add(new Swung(state.Tick + 1, actor.Id, victim.Id, profile.Id, miss is null ? "impact" : "miss", until, miss));
        state = state with { Fighters = With(state.Fighters, i, fighter with { Stage = Stage.Recovery, Until = until }) };
        if (miss is not null)
        {
            return state;
        }

        // O golpe é o ataque básico do B2, contra o alvo deste ataque (que pode já não ser o selecionado).
        Combatant[] before = [.. state.Combatants];
        before[i] = actor with { Target = victim.Id };
        var (after, produced) = Battle.Step(rules.Combat, new BattleState(state.Tick, state.Random, before), new Attack(actor.Id), 0, Checked.Instance);
        Combatant[] combatants = [.. after.Combatants];
        combatants[i] = combatants[i] with { Target = actor.Target };
        Body[] bodies = [.. state.Bodies.Select((b, j) => b.Moving && !combatants[j].Alive ? b with { Moving = false } : b)];
        (state, var observed) = Behaviours.Observe(rules, state with { Random = after.Random, Combatants = combatants, Bodies = bodies }, produced);
        events.AddRange(observed);
        return Settle(state);
    }

    /// <summary>Quem caiu larga o golpe e a ordem; a contagem de vidas fica.</summary>
    internal static SpatialState Settle(SpatialState state)
    {
        if (state.Fighters is not { } fighters)
        {
            return state;
        }

        for (var i = 0; i < fighters.Count; i++)
        {
            if (!state.Combatants[i].Alive && (fighters[i].Stage != Stage.None || fighters[i].Order is not null))
            {
                fighters = With(fighters, i, Fighter.Fresh with { Life = fighters[i].Life });
            }
        }

        return state with { Fighters = fighters };
    }

    /// <summary>
    /// A ordem do jogador: guarda a intenção, sem custo e a qualquer momento. Repetir a mesma ordem não muda nada.
    /// Quem aproxima e golpeia é <see cref="Pursue(SpatialRules, SpatialState, List{RpgEvent})"/>, e só enquanto a ordem existir.
    /// </summary>
    internal static SpatialState Engage(SpatialRules rules, SpatialState state, int at, string attack, string path)
    {
        if (!rules.Armory!.Known[at].Contains(attack, StringComparer.Ordinal))
        {
            throw new RpgViolation(RpgError.AttackNotKnown, $"{path}/attack");
        }

        var actor = state.Combatants[at];
        var target = Field.Find(state, actor.Target ?? throw new RpgViolation(RpgError.NoTarget, path));
        if (!Eligible(actor, state.Combatants[target]))
        {
            throw new RpgViolation(RpgError.InvalidTarget, path);
        }

        var body = state.Bodies[at];
        if (!Within(body, state.Bodies[target], PursuitLimit))
        {
            throw new RpgViolation(RpgError.OutOfRange, path);
        }

        var (fighter, life) = (state.Fighters![at], state.Fighters[target].Life);
        if (fighter.Order is { } old && old.Attack == attack && old.Target == actor.Target && old.Life == life)
        {
            return state;
        }

        return state with { Fighters = With(state.Fighters, at, fighter with { Order = new Order(attack, actor.Target, life, -1, -1, body.X, body.Y, 0) }) };
    }

    /// <summary>
    /// Cancela a preparação e a ordem (a recuperação segue até o fim, sem prender o movimento). O intervalo já contado fica:
    /// cancelar não adianta o próximo ataque. Sem nada a cancelar, devolve o mesmo estado.
    /// </summary>
    internal static (SpatialState State, List<RpgEvent> Events) Interrupt(SpatialState state, int at, string reason)
    {
        var events = new List<RpgEvent>();
        if (state.Fighters is not { } fighters)
        {
            return (state, events);
        }

        var (fighter, id) = (fighters[at], state.Combatants[at].Id);
        if (fighter.Stage == Stage.Windup)
        {
            events.Add(new Swung(state.Tick + 1, id, fighter.Target!, fighter.Attack!, "cancelled", state.Tick, reason));
            fighter = fighter.Idle();
            state = state with { Fighters = With(fighters, at, fighter) };
        }

        return fighter.Order is null ? (state, events) : (Release(state, at, reason, events), events);
    }

    /// <summary>
    /// Aproximação e início dos ataques ordenados, depois das criaturas e antes do movimento. Usa a rota, as colisões e a
    /// detecção de travamento das criaturas. A ordem acaba quando o alvo cai ou fica inalcançável.
    /// </summary>
    internal static SpatialState Pursue(SpatialRules rules, SpatialState state, List<RpgEvent> events)
    {
        for (var i = 0; i < state.Combatants.Count; i++)
        {
            if (state.Fighters![i].Order is not null)
            {
                state = Pursue(rules, state, i, events);
            }
        }

        return state;
    }

    private static SpatialState Pursue(SpatialRules rules, SpatialState state, int i, List<RpgEvent> events)
    {
        var (fighter, body, now) = (state.Fighters![i], state.Bodies[i], state.Tick);
        var order = fighter.Order!;
        var target = Field.Find(state, order.Target);
        if (state.Fighters[target].Life != order.Life || !Eligible(state.Combatants[i], state.Combatants[target]))
        {
            return Release(state, i, "defeated", events);
        }

        var prey = state.Bodies[target];
        if (!Within(body, prey, PursuitLimit))
        {
            return Release(state, i, "unreachable", events);
        }

        if (!body.Grounded)
        {
            return state;
        }

        if (fighter.Stage != Stage.None)
        {
            return body.Moving ? state with { Bodies = With(state.Bodies, i, body with { Moving = false }) } : state;
        }

        var profile = rules.Armory!.Profiles[order.Attack];
        // Com alguém andando, entra no alcance com folga, para o alvo não sair dele na preparação; travado, golpeia de onde está.
        var closing = (body.Moving || prey.Moving) && order.Stalls == 0 && !Within(body, prey, profile.Range - Math.Min(profile.Range / 3, Slack));
        if (!closing && CanHit(rules, body, prey, profile.Range))
        {
            Body[] bodies = [.. state.Bodies];
            Fighter[] fighters = [.. state.Fighters];
            fighters[i] = fighter with { Order = order with { WayX = -1, WayY = -1, LastX = body.X, LastY = body.Y, Stalls = 0 } };
            bodies[i] = body with { Moving = false, Heading = Behaviours.Toward(prey.X - body.X, prey.Y - body.Y) };
            if (now >= body.ReadyAt)
            {
                Begin(profile, [.. state.Combatants], bodies, fighters, i, target, now, events);
            }

            return state with { Bodies = bodies, Fighters = fighters };
        }

        var think = (now + i) % Behaviours.ThinkTicks == 0;
        if (think)
        {
            order = order with { LastX = body.X, LastY = body.Y, Stalls = Behaviours.Stuck(body, order.LastX, order.LastY) ? order.Stalls + 1 : 0 };
            if (order.Stalls >= Behaviours.MaxStalls)
            {
                return Release(state, i, "unreachable", events);
            }
        }

        if (think || order.WayX < 0 || Behaviours.Arrived(body, order.WayX, order.WayY))
        {
            var others = Behaviours.Others(state.Combatants, state.Bodies, i, target);
            if (Navigation.Next(rules, others, body.X, body.Y, prey.X, prey.Y, (x, y) => CanHit(rules, Behaviours.Standing(rules, body, x, y), prey, profile.Range),
                0, 0, 0, SearchLimit) is not { } way)
            {
                return Release(state, i, "unreachable", events);
            }

            order = order with { WayX = way.X, WayY = way.Y };
        }

        return state with
        {
            Fighters = With(state.Fighters, i, fighter with { Order = order }),
            Bodies = With(state.Bodies, i, body with { Moving = true, Heading = Behaviours.Toward(order.WayX - body.X, order.WayY - body.Y) }),
        };
    }

    private static SpatialState Release(SpatialState state, int i, string reason, List<RpgEvent> events)
    {
        var fighter = state.Fighters![i];
        events.Add(new Disengaged(state.Tick + 1, state.Combatants[i].Id, fighter.Order!.Target, reason));
        return state with
        {
            Fighters = With(state.Fighters, i, fighter with { Order = null }),
            Bodies = With(state.Bodies, i, state.Bodies[i] with { Moving = false }),
        };
    }

    private static T[] With<T>(IReadOnlyList<T> list, int index, T value)
    {
        T[] copy = [.. list];
        copy[index] = value;
        return copy;
    }

    /// <summary>O impacto já conferiu alcance e visão.</summary>
    private sealed class Checked : ISpace
    {
        public static readonly Checked Instance = new();

        public bool Reaches(Combatant from, Combatant to, int range) => true;

        public Int128 Distance(Combatant from, Combatant to) => 0;
    }
}
