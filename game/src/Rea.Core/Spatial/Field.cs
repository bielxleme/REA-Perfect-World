using Rea.Core.Rpg;

namespace Rea.Core.Spatial;

/// <summary>
/// Integrador do movimento: inteiro, sem seno, raiz ou ponto flutuante em execução. Duas etapas: deslocamento
/// desejado e resolução contra o mundo (no LOTE-045-A, só as bordas; terreno e colisão entram aqui depois).
/// </summary>
public static class Motion
{
    public const long Unit = 1_000_000;
    public const int TickRate = 30;
    public const int Headings = 256;
    public const long Divisor = TickRate * Unit;
    public const long MaxSpeed = 100 * Unit;

    /// <summary>O centro de uma entidade alcança os mesmos extremos da grade antiga: meia célula da borda.</summary>
    public const long Edge = Unit / 2;

    // ROUND(sen(k·π/128)·10^6), k = 0..64. Os outros quadrantes saem por simetria: opostos se anulam exatamente.
    private static readonly int[] Quarter =
    [
        0, 24_541, 49_068, 73_565, 98_017, 122_411, 146_730, 170_962, 195_090, 219_101, 242_980, 266_713, 290_285,
        313_682, 336_890, 359_895, 382_683, 405_241, 427_555, 449_611, 471_397, 492_898, 514_103, 534_998, 555_570, 575_808,
        595_699, 615_232, 634_393, 653_173, 671_559, 689_541, 707_107, 724_247, 740_951, 757_209, 773_010, 788_346, 803_208,
        817_585, 831_470, 844_854, 857_729, 870_087, 881_921, 893_224, 903_989, 914_210, 923_880, 932_993, 941_544, 949_528,
        956_940, 963_776, 970_031, 975_702, 980_785, 985_278, 989_177, 992_480, 995_185, 997_290, 998_795, 999_699, 1_000_000,
    ];

    /// <summary>Um quarto da tabela, para o cliente prever com os mesmos números do Core.</summary>
    public static IReadOnlyList<int> QuarterSine => Quarter;

    /// <summary>Vetor unitário (×10^6): 0 = +x, 64 = +y, 128 = −x, 192 = −y.</summary>
    public static (long X, long Y) Direction(int heading)
    {
        ArgumentOutOfRangeException.ThrowIfNegative(heading);
        ArgumentOutOfRangeException.ThrowIfGreaterThanOrEqual(heading, Headings);
        return (Sine((heading + 64) % Headings), Sine(heading));
    }

    /// <summary>Um tick de movimento. Parado, devolve o mesmo corpo.</summary>
    public static Body Advance(World world, Body body)
    {
        ArgumentNullException.ThrowIfNull(world);
        ArgumentNullException.ThrowIfNull(body);
        if (!body.Moving || body.Speed == 0)
        {
            return body;
        }

        var (ux, uy) = Direction(body.Heading);
        var (x, restX) = Axis(body.X, body.RestX, checked(body.Speed * ux), world.Width);
        var (y, restY) = Axis(body.Y, body.RestY, checked(body.Speed * uy), world.Height);
        return body with { X = x, Y = y, RestX = restX, RestY = restY };
    }

    private static long Sine(int angle) => angle switch
    {
        <= 64 => Quarter[angle],
        <= 128 => Quarter[128 - angle],
        <= 192 => -Quarter[angle - 128],
        _ => -Quarter[256 - angle],
    };

    /// <summary>
    /// Posição + resto + impulso, exatos. A divisão arredonda para −∞, então o resto fica em [0, Divisor) e voltar
    /// pelo mesmo caminho devolve os mesmos números. Na borda, desliza: só o eixo bloqueado para, sem resto.
    /// </summary>
    /// <summary>Deslocamento inteiro e resto de <paramref name="rest"/> + <paramref name="push"/>, com resto em [0, Divisor).</summary>
    public static (long Whole, long Left) Split(long rest, long push)
    {
        var (whole, left) = Math.DivRem(checked(rest + push), Divisor);
        if (left < 0)
        {
            left += Divisor;
            whole--;
        }

        return (whole, left);
    }

    private static (long Position, long Left) Axis(long position, long rest, long push, int side)
    {
        var (whole, left) = Split(rest, push);

        position = checked(position + whole);
        var last = (side * Unit) - Edge;
        return position < Edge ? (Edge, 0) : position >= last ? (last, 0) : (position, left);
    }
}

/// <summary>
/// Regras espaciais, puras e determinísticas. Em cada tick: comandos na ordem recebida (<see cref="Apply"/>) e
/// depois o movimento de todos (<see cref="Tick"/>). O combate é o do B2 (<see cref="Battle"/>), com as mesmas
/// fórmulas; mudam só a distância e o intervalo entre ações, ambos EXPERIMENTAIS.
/// </summary>
public static class Field
{
    public const int MaxRecovery = 3000;
    public const long MaxReach = 10 * Motion.Unit;

    public static (SpatialRules Rules, SpatialState State) Start(SpatialScenario scenario, IFormulaSet? formulas = null)
    {
        ArgumentNullException.ThrowIfNull(scenario);
        var (recovery, reach) = scenario.Settings;
        if (recovery is < 0 or > MaxRecovery || reach is < 0 or > MaxReach)
        {
            throw Fail(RpgError.InvalidDefinition, "/simulation");
        }

        if (scenario.Bodies.Count != scenario.Combat.Entities.Count)
        {
            throw new ArgumentException("one body per entity is required", nameof(scenario));
        }

        var (rules, start) = Battle.Start(scenario.Combat with { Commands = [] }, formulas);
        if ((scenario.Terrain is null) != (scenario.Physics is null))
        {
            throw new ArgumentException("terrain and physics come together", nameof(scenario));
        }

        var bodies = new Dictionary<string, Body>(StringComparer.Ordinal);
        for (var index = 0; index < scenario.Bodies.Count; index++)
        {
            var spec = scenario.Bodies[index];
            if (!Inside(rules.World, spec.X, spec.Y))
            {
                throw Fail(RpgError.EntityOutOfBounds, $"/entities/{index}");
            }

            if (spec.Speed is < 0 or > Motion.MaxSpeed)
            {
                throw Fail(RpgError.InvalidDefinition, $"/entities/{index}/speed");
            }

            var z = scenario.Terrain is null ? 0 : Ground.Support(scenario.Terrain, spec.X, spec.Y, scenario.Physics!.Radius);
            bodies.Add(scenario.Combat.Entities[index].Id, new Body(spec.X, spec.Y, z, 0, 0, 0, false, spec.Speed, 0));
        }

        if (scenario.Physics is { } physics)
        {
            for (var index = 0; index < scenario.Bodies.Count; index++)
            {
                var others = scenario.Combat.Entities.Select(e => bodies[e.Id]).ToArray();
                var alive = start.Combatants;
                if (Ground.Overlaps(alive, others, index, others[index].X, others[index].Y, physics.Radius))
                {
                    throw Fail(RpgError.EntityOverlap, $"/entities/{index}");
                }
            }
        }

        long last = 0;
        for (var index = 0; index < scenario.Commands.Count; index++)
        {
            var tick = scenario.Commands[index].Tick;
            if (tick < last || tick >= scenario.Ticks)
            {
                throw Fail(RpgError.InvalidTick, $"/commands/{index}/tick");
            }

            last = tick;
        }

        // X e Y do combatente são da grade; no espaço contínuo só o Body vale, e eles ficam zerados.
        Combatant[] combatants = [.. start.Combatants.Select(c => c with { X = 0, Y = 0 })];
        Body[] ordered = [.. start.Combatants.Select(c => bodies[c.Id])];
        var (autonomy, minds) = scenario.Behaviours is null ? (null, null) : Autonomous(scenario, combatants, ordered);
        var armory = scenario.Attacks is null ? null : Arm(scenario, combatants);
        var repertoire = scenario.Abilities is null ? null : Abilities.Load(scenario, combatants);
        if (scenario.Items is not null)
        {
            rules = rules with { Wares = Belongings.Load(scenario, combatants, armory!, repertoire!) };
        }

        if (scenario.Loot is not null && (rules.Wares is null || scenario.Physics is null))
        {
            throw new ArgumentException("loot tables need the item catalogue and terrain", nameof(scenario));
        }

        var rewards = scenario.Loot is null ? null : Looting.Load(scenario, combatants, rules.Wares!);
        if (scenario.Lore is not null && rewards is not { Capacity: > 0 })
        {
            throw new ArgumentException("npcs and quests need the 0.11.0 persistent world", nameof(scenario));
        }

        var lore = scenario.Lore is null ? null : Quests.Load(scenario, combatants, ordered, rules.Wares!); // LOTE-049-A
        if (scenario.Vitality is not null && lore is null)
        {
            throw new ArgumentException("regeneration and safe havens need the 0.12.0 lore", nameof(scenario));
        }

        // LOTE-050-A: um modificador da regeneração só existe com ela; nos contratos anteriores ele não teria efeito nenhum.
        for (var index = 0; scenario.Vitality is null && index < (scenario.Abilities?.Entries.Count ?? 0); index++)
        {
            if (scenario.Abilities!.Entries[index].Effects.Any(Recovers))
            {
                throw Fail(RpgError.InvalidDefinition, $"/abilities/entries/{index}");
            }
        }

        for (var index = 0; scenario.Vitality is null && index < (scenario.Items?.Entries.Count ?? 0); index++)
        {
            if (scenario.Items!.Entries[index].Effects.Any(Recovers))
            {
                throw Fail(RpgError.InvalidDefinition, $"/items/entries/{index}");
            }
        }

        var vitality = scenario.Vitality is null ? null : Vitalities.Load(scenario, combatants); // LOTE-050-A
        if (scenario.Trainer is not null && vitality is null)
        {
            throw new ArgumentException("trainers need the 0.13.0 vitality", nameof(scenario));
        }

        var training = scenario.Trainer is null ? null : Trainers.Load(scenario, lore!, repertoire!, rules.Wares!); // LOTE052
        if (scenario.Merchant is not null && training is null)
        {
            throw new ArgumentException("merchants need the 0.14.0 trainers", nameof(scenario));
        }

        var commerce = scenario.Merchant is null ? null : Merchants.Load(scenario, lore!, rules.Wares!); // LOTE053
        if (scenario.Travel is not null && commerce is null)
        {
            throw new ArgumentException("travel needs the 0.15.0 merchants", nameof(scenario));
        }

        var travel = scenario.Travel is null ? null : Spatial.Travel.Load(scenario.Travel); // LOTE055-A
        if (scenario.Crafting is not null && travel is not { Extended: true })
        {
            throw new ArgumentException("crafting needs the 0.17.0 long travel", nameof(scenario));
        }

        var workshop = scenario.Crafting is null ? null : Spatial.Crafting.Load(scenario, lore!, rules.Wares!, commerce!); // LOTE060-A
        return (new SpatialRules(rules, scenario.Settings, scenario.Terrain, scenario.Physics, autonomy, armory, repertoire, rewards, lore, vitality, training, commerce, travel,
                workshop),
            new SpatialState(0, start.Random, combatants, ordered, minds, armory is null ? null : [.. combatants.Select(_ => Fighter.Fresh)],
                rewards is null ? null : []));
    }

    /// <summary>LOTE-047-A: catálogo de ataques e os de cada entidade; usa o terreno e a rota das criaturas.</summary>
    private static Armory Arm(SpatialScenario scenario, Combatant[] combatants)
    {
        var (attacks, armed) = (scenario.Attacks!, scenario.Armed);
        if (scenario.Behaviours is null || armed is null || armed.Count != scenario.Combat.Entities.Count)
        {
            throw new ArgumentException("attacks need behaviour and one list per entity", nameof(scenario));
        }

        var profiles = new Dictionary<string, AttackProfile>(StringComparer.Ordinal);
        for (var index = 0; index < attacks.Count; index++)
        {
            if (index >= Combat.MaxProfiles || !Combat.Valid(attacks[index]) || !profiles.TryAdd(attacks[index].Id, attacks[index]))
            {
                throw Fail(RpgError.InvalidDefinition, $"/attacks/{index}");
            }
        }

        var byId = new Dictionary<string, IReadOnlyList<string>>(StringComparer.Ordinal);
        for (var index = 0; index < armed.Count; index++)
        {
            var known = armed[index];
            if (known.Count is < 1 or > Combat.MaxKnown || known.Distinct(StringComparer.Ordinal).Count() != known.Count)
            {
                throw Fail(RpgError.InvalidDefinition, $"/entities/{index}/attacks");
            }

            for (var k = 0; k < known.Count; k++)
            {
                if (!profiles.ContainsKey(known[k]))
                {
                    throw Fail(RpgError.UnknownAttack, $"/entities/{index}/attacks/{k}");
                }
            }

            // A criatura só começa o golpe de onde ele alcança.
            if (scenario.Behaviours[index] is { } behaviour && behaviour.AttackRange > profiles[known[0]].Range)
            {
                throw Fail(RpgError.InvalidDefinition, $"/entities/{index}/behavior/attackRange");
            }

            byId.Add(scenario.Combat.Entities[index].Id, known);
        }

        return new Armory(profiles, [.. combatants.Select(c => byId[c.Id])]);
    }

    /// <summary>LOTE-046-C: configurações e origens na ordem do estado; o comportamento exige o terreno do 0.4.0.</summary>
    private static (Autonomy?, Mind?[]?) Autonomous(SpatialScenario scenario, Combatant[] combatants, Body[] bodies)
    {
        var declared = scenario.Behaviours!;
        if (scenario.Physics is null || declared.Count != scenario.Combat.Entities.Count)
        {
            throw new ArgumentException("behaviour needs terrain and one entry per entity", nameof(scenario));
        }

        var byId = new Dictionary<string, Behaviour?>(StringComparer.Ordinal);
        for (var index = 0; index < declared.Count; index++)
        {
            var entity = scenario.Combat.Entities[index];
            if (declared[index] is { } behaviour && (entity.Kind != Kind.Creature || !Behaviours.Valid(behaviour)))
            {
                throw Fail(RpgError.InvalidDefinition, $"/entities/{index}/behavior");
            }

            byId.Add(entity.Id, declared[index]);
        }

        for (var index = 0; index < scenario.Commands.Count; index++)
        {
            // Quem decide por uma criatura com comportamento é só o Core.
            if (byId.GetValueOrDefault(scenario.Commands[index].Command.EntityId) is not null)
            {
                throw Fail(RpgError.InvalidDefinition, $"/commands/{index}/entity");
            }
        }

        Behaviour?[] behaviours = [.. combatants.Select(c => byId[c.Id])];
        Mind?[] minds = [.. behaviours.Select((b, i) => b is null
            ? null
            : Behaviours.Start(bodies[i].X, bodies[i].Y, Behaviours.IdleTicks + ((long)Behaviours.IdleStagger * i)))];
        return (new Autonomy(behaviours, [.. bodies.Select(b => (b.X, b.Y))]), minds);
    }

    /// <summary>
    /// Executa de <paramref name="state"/> até o tick <paramref name="until"/>, com os comandos em ordem de tick.
    /// É a única reprodução: o cenário, o save e cada segmento de uma sessão passam por aqui.
    /// </summary>
    public static SpatialState Run(SpatialRules rules, SpatialState state, IReadOnlyList<TimedCommand> commands, long until, List<RpgEvent> events)
    {
        ArgumentNullException.ThrowIfNull(state);
        ArgumentNullException.ThrowIfNull(commands);
        ArgumentNullException.ThrowIfNull(events);
        var next = 0;
        while (state.Tick < until)
        {
            for (; next < commands.Count && commands[next].Tick == state.Tick; next++)
            {
                (state, var produced) = Apply(rules, state, commands[next].Command, next);
                events.AddRange(produced);
            }

            state = Advance(rules, state, events);
        }

        return next == commands.Count ? state : throw Fail(RpgError.InvalidTick, $"/commands/{next}/tick");
    }

    /// <summary>
    /// LOTE055-B-R3: <see cref="Run"/> pelas regras do LOTE055-A publicado, em que ninguém saía sozinho de uma beira. Só para conferir
    /// um save gravado por ele; o jogo segue sempre com as regras de hoje.
    /// </summary>
    public static SpatialState RunWithoutRecovery(SpatialRules rules, SpatialState state, IReadOnlyList<TimedCommand> commands, long until, List<RpgEvent> events)
    {
        ArgumentNullException.ThrowIfNull(rules);
        return Run(rules with { WithoutRecovery = true }, state, commands, until, events);
    }

    public static bool Inside(World world, long x, long y)
    {
        ArgumentNullException.ThrowIfNull(world);
        return x >= Motion.Edge && x <= (world.Width * Motion.Unit) - Motion.Edge
            && y >= Motion.Edge && y <= (world.Height * Motion.Unit) - Motion.Edge;
    }

    /// <summary>Distância euclidiana (três eixos) até <paramref name="range"/> metros mais a folga. Exata: compara quadrados.</summary>
    public static bool Reaches(SimulationSettings settings, Body from, Body to, int range)
    {
        ArgumentNullException.ThrowIfNull(settings);
        var limit = checked((range * Motion.Unit) + settings.Reach);
        return SquaredDistance(from, to) <= (Int128)limit * limit;
    }

    public static Int128 SquaredDistance(Body from, Body to)
    {
        ArgumentNullException.ThrowIfNull(from);
        ArgumentNullException.ThrowIfNull(to);
        checked
        {
            Int128 dx = (Int128)from.X - to.X, dy = (Int128)from.Y - to.Y, dz = (Int128)from.Z - to.Z;
            return (dx * dx) + (dy * dy) + (dz * dz);
        }
    }

    /// <summary>
    /// Aplica um comando no tick atual, sem avançar o tempo; recusado, lança e o estado recebido continua valendo.
    /// Direção, parada, vagar e escolha de alvo são livres. As outras ações esperam o intervalo da entidade, que não
    /// prende o movimento.
    /// </summary>
    public static (SpatialState State, IReadOnlyList<RpgEvent> Events) Apply(SpatialRules rules, SpatialState state, RpgCommand command, int index)
    {
        ArgumentNullException.ThrowIfNull(rules);
        ArgumentNullException.ThrowIfNull(state);
        ArgumentNullException.ThrowIfNull(command);
        var path = $"/commands/{index}";
        var at = Find(state, command.EntityId);
        if (at < 0)
        {
            throw Fail(RpgError.UnknownEntity, $"{path}/entity");
        }

        if (!state.Combatants[at].Alive)
        {
            throw Fail(RpgError.EntityDefeated, $"{path}/entity");
        }

        var body = state.Bodies[at];
        switch (command)
        {
            // O movimento manual vem antes da ordem de ataque: cancela a preparação e a aproximação (só no 0.6.0).
            case Steer steer:
                return steer.Heading is >= 0 and < Motion.Headings
                    ? Manual("moved", b => b with { Heading = steer.Heading, Moving = true })
                    : throw Fail(RpgError.InvalidStep, $"{path}/heading");
            case Stop:
                return Manual("stopped", b => b with { Moving = false });
            case Roam:
                var random = new SplitMix64(state.Random);
                var heading = random.NextBelow(Motion.Headings);
                state = state with { Random = random.State };
                return Manual("moved", b => b with { Heading = heading, Moving = true });
            case Jump when rules.Physics is { } physics:
                return body.Grounded
                    ? Manual("jumped", b => b with { Vz = physics.JumpSpeed, Grounded = false })
                    : throw Fail(RpgError.NotGrounded, path);
            case Engage engage when rules.Armory is not null: // uma ordem nova substitui a ida até um drop (LOTE-048-B-R1)
                return Replaced(Looting.Halt(Combat.Engage(rules, state, at, engage.AttackId, path), at));
            case Invoke invoke when rules.Repertoire is not null:
                return Replaced(Looting.Halt(Abilities.Invoke(rules, state, at, invoke.AbilityId, path), at));
            case MoveTo move when rules.Travel is not null: // LOTE055-A
                return Spatial.Travel.Start(rules, state, at, move, path);
            case ResumeTravel when rules.Travel is not null:
                return Spatial.Travel.Resume(rules, state, at, path);
            case MoveTo or ResumeTravel:
                throw new ArgumentException("travel needs the 0.16.0 rules", nameof(command));
            case Invoke:
                throw new ArgumentException("abilities need the 0.7.0 repertoire", nameof(command));
            case Cancel when rules.Armory is not null:
                return Combat.Interrupt(state, at, "cancelled");
            case Engage or Cancel:
                throw new ArgumentException("attack orders need the 0.6.0 combat", nameof(command));
            case ItemCommand item when rules.Combat.Wares is not null:
                return Belongings.Apply(rules, state, at, item, path);
            case ItemCommand:
                throw new ArgumentException("item instances need the 0.8.0 catalogue", nameof(command));
            case LootCommand loot when rules.Rewards is not null:
                return Looting.Apply(rules, state, at, loot, path);
            case LootCommand:
                throw new ArgumentException("loot commands need the 0.9.0 reward tables", nameof(command));
            case LoreCommand lore when rules.Lore is not null: // LOTE-049-A: conversa e missões, sem o intervalo entre ações
                return Quests.Apply(rules, state, at, lore, path);
            case LoreCommand:
                throw new ArgumentException("conversations and quests need the 0.12.0 lore", nameof(command));
            case Equip or Unequip or UseItem when rules.Combat.Wares is not null:
                throw new ArgumentException("0.8.0 items are instances, named by uid", nameof(command));
            case Attack when rules.Armory is not null:
                throw new ArgumentException("0.6.0 attacks are orders with a profile", nameof(command));
            case Jump:
                throw new ArgumentException("jumping needs the 0.4.0 physics", nameof(command));
            case Walk:
                throw new ArgumentException("grid steps do not exist in continuous space", nameof(command));
        }

        var free = command is SelectTarget or SelectNearest;
        if (!free && (state.Tick < body.ReadyAt || state.Fighters?[at] is { Stage: Stage.Windup, Ability: not null }))
        {
            throw Fail(RpgError.NotReady, path);
        }

        var (after, events) = Battle.Step(rules.Combat, new BattleState(state.Tick, state.Random, state.Combatants), command, index, new Plane(rules, state));
        var bodies = free ? state.Bodies : With(state.Bodies, at, body with { ReadyAt = checked(state.Tick + rules.Settings.Recovery) });
        for (var i = 0; i < bodies.Count; i++)
        {
            if (bodies[i].Moving && !after.Combatants[i].Alive)
            {
                bodies = With(bodies, i, bodies[i] with { Moving = false });
            }
        }

        var retargeted = free && after.Combatants[at].Target != state.Combatants[at].Target;
        var (next, observed) = Behaviours.Observe(rules, state with { Random = after.Random, Combatants = after.Combatants, Bodies = bodies }, events);
        List<RpgEvent> produced = [.. observed];
        next = Looting.Reward(rules, next, observed, produced); // LOTE-048-B
        next = Quests.Observe(rules, next, observed, produced); // LOTE-049-A: derrotas que contam para missões
        if (!retargeted)
        {
            return (Combat.Settle(next), produced);
        }

        // Trocar de alvo desiste do ataque ao anterior.
        (next, var cut) = Combat.Interrupt(next, at, "retargeted");
        cut.AddRange(produced);
        return (next, cut);

        (SpatialState, IReadOnlyList<RpgEvent>) Manual(string reason, Func<Body, Body> move)
        {
            var (calm, dropped) = Combat.Interrupt(state, at, reason);
            return (calm with { Bodies = With(calm.Bodies, at, move(calm.Bodies[at])) }, dropped);
        }

        // Ataque e habilidade aceitos substituem a viagem (LOTE055-A).
        (SpatialState, IReadOnlyList<RpgEvent>) Replaced(SpatialState accepted)
        {
            var ended = new List<RpgEvent>();
            return (Spatial.Travel.Cancel(accepted, at, ended), ended);
        }
    }

    /// <summary>
    /// O resto do tick, depois dos comandos: impactos devidos (LOTE-047-A), decisões das criaturas (LOTE-046-C), ordens dos
    /// personagens (LOTE-047-A) e movimento.
    /// </summary>
    public static SpatialState Advance(SpatialRules rules, SpatialState state, List<RpgEvent> events)
    {
        ArgumentNullException.ThrowIfNull(events);
        if (rules.Repertoire is not null)
        {
            state = Abilities.Tick(rules, state, events); // LOTE-047-B: efeitos temporários e recargas, antes dos impactos
        }

        if (rules.Armory is not null)
        {
            state = Combat.Resolve(rules, state, events);
        }

        var (decided, produced) = Behaviours.Think(rules, state);
        events.AddRange(produced);
        var ordered = rules.Armory is null ? decided : Looting.Pursue(rules, Combat.Pursue(rules, decided, events), events); // LOTE-048-B-R1: ida até um drop
        ordered = Spatial.Travel.Pursue(rules, ordered, events); // LOTE055-A: viagem até um ponto
        var closed = Tick(rules, ordered);
        closed = rules.Rewards is null ? closed : Looting.Close(rules, closed, events); // LOTE-048-B: expiração e coleta automática
        closed = rules.Lore is null ? closed : Quests.Close(rules, closed, events); // LOTE-049-A: conversa de quem se afastou
        return rules.Vitality is null ? closed : Vitalities.Tick(rules, closed, events); // LOTE-050-A: regeneração e volta ao ponto seguro
    }

    /// <summary>Fecha o tick: move todos os que andam e avança o contador.</summary>
    public static SpatialState Tick(SpatialRules rules, SpatialState state)
    {
        ArgumentNullException.ThrowIfNull(rules);
        ArgumentNullException.ThrowIfNull(state);
        var tick = checked(state.Tick + 1);
        if (rules.Physics is not null)
        {
            if (!state.Bodies.Any(b => b.Moving || !b.Grounded))
            {
                return state with { Tick = tick };
            }

            Body[] moved = [.. state.Bodies];
            for (var i = 0; i < moved.Length; i++)
            {
                moved[i] = Ground.Step(rules, state.Combatants, moved, i);
            }

            return state with { Tick = tick, Bodies = moved };
        }

        return state.Bodies.Any(b => b.Moving)
            ? state with { Tick = tick, Bodies = [.. state.Bodies.Select(b => Motion.Advance(rules.Combat.World, b))] }
            : state with { Tick = tick };
    }

    /// <summary>Índice da entidade, ou −1.</summary>
    public static int Find(SpatialState state, string id)
    {
        ArgumentNullException.ThrowIfNull(state);
        for (var i = 0; i < state.Combatants.Count; i++)
        {
            if (string.Equals(state.Combatants[i].Id, id, StringComparison.Ordinal))
            {
                return i;
            }
        }

        return -1;
    }

    private static Body[] With(IReadOnlyList<Body> bodies, int index, Body body)
    {
        Body[] copy = [.. bodies];
        copy[index] = body;
        return copy;
    }

    private static RpgViolation Fail(RpgError error, string path) => new(error, path);

    private static bool Recovers(EffectSpec e) => e.Kind is EffectKind.Buff or EffectKind.Debuff && e.Stat == Stat.Recovery;

    private sealed class Plane(SpatialRules rules, SpatialState state) : ISpace
    {
        public bool Reaches(Combatant from, Combatant to, int range) => Field.Reaches(rules.Settings, Of(from), Of(to), range);

        // LOTE-047-A: só o 0.6.0 confere visão e tipo do alvo; os saves anteriores precisam se reproduzir como antes.
        public bool Sees(Combatant from, Combatant to) => rules.Armory is null || Navigation.LineOfSight(rules.Terrain!, Of(from), Of(to));

        public bool Allows(Combatant from, Combatant to) => rules.Armory is null || from.Kind != to.Kind;

        public Int128 Distance(Combatant from, Combatant to) => SquaredDistance(Of(from), Of(to));

        private Body Of(Combatant combatant) => state.Bodies[Find(state, combatant.Id)];
    }
}
