using System.Text;
using System.Text.Json.Nodes;
using Rea.Core.Rpg;
using Rea.Core.Spatial;

namespace Rea.Contracts;

/// <summary>
/// Conversão determinística da grade (cenário 0.2.0, save 0.1.0) para o espaço contínuo (LOTE-045-A). Cada célula vira
/// o seu centro; vida, XP, itens, alvos e gerador aleatório não mudam. Os parâmetros são EXPERIMENTAIS.
/// </summary>
public static class SpatialMigration
{
    /// <summary>1 s entre ações e folga de 0,5 m no alcance (corpo a corpo = 1,5 m).</summary>
    public static readonly SimulationSettings Settings = new(Motion.TickRate, Motion.Unit / 2);

    /// <summary>O ritmo do LOTE-044: uma célula a cada 180 ms.</summary>
    public const long CharacterSpeed = 5_555_556;

    public const long CreatureSpeed = 1_500_000;

    /// <summary>O cenário 0.3.0 equivalente, sem comandos. O documento 0.2.0 precisa ser válido.</summary>
    public static byte[] Convert(ReadOnlyMemory<byte> scenario)
    {
        ScenarioCodecV2.Parse(scenario);
        var old = JsonNode.Parse(scenario.Span)!.AsObject();
        JsonNode? Copy(string name) => old[name]!.DeepClone();
        var entities = new JsonArray();
        foreach (var item in old["entities"]!.AsArray())
        {
            var entity = item!.DeepClone().AsObject();
            entity["x"] = Center(Cell(entity["x"]!));
            entity["y"] = Center(Cell(entity["y"]!));
            entity["speed"] = entity["kind"]!.GetValue<string>() == "character" ? CharacterSpeed : CreatureSpeed;
            entities.Add(entity);
        }

        var converted = new JsonObject
        {
            ["contract"] = ScenarioCodec.Contract,
            ["version"] = ScenarioCodecV3.Version,
            ["synthetic"] = true,
            ["seed"] = Copy("seed"),
            ["world"] = Copy("world"),
            ["rules"] = Copy("rules"),
            ["simulation"] = new JsonObject
            {
                ["tickRate"] = Motion.TickRate,
                ["unit"] = Motion.Unit,
                ["recovery"] = Settings.Recovery,
                ["reach"] = Settings.Reach,
            },
            ["skills"] = Copy("skills"),
            ["items"] = Copy("items"),
            ["entities"] = entities,
            ["ticks"] = 0,
            ["commands"] = new JsonArray(),
        };
        return Encoding.UTF8.GetBytes(converted.ToJsonString());
    }

    /// <summary>
    /// Sessão espacial que continua a sessão de grade. Antes, os comandos antigos são reproduzidos pelas regras antigas e
    /// precisam dar o estado gravado; o histórico antigo fica no save original, citado em <paramref name="source"/>.
    /// </summary>
    public static SpatialSession Convert(Session session, MigrationSource source, IFormulaSet? formulas = null)
    {
        ArgumentNullException.ThrowIfNull(session);
        if (session.Remaining != 0)
        {
            throw new ContractViolation("SAVE_PENDING_COMMANDS", "/scenario/commands");
        }

        if (!Session.Start(session.ScenarioDocument, formulas).Advance().Result().AsSpan().SequenceEqual(session.Result()))
        {
            throw new SaveFormatException(false, "inconsistent save: the commands do not reproduce the saved state");
        }

        var start = SpatialSession.Start(Convert(session.ScenarioDocument), formulas);
        var bodies = start.State.Bodies.Select((body, i) =>
            body with { X = Center(session.State.Combatants[i].X), Y = Center(session.State.Combatants[i].Y) });
        var origin = new SpatialState(0, session.State.Random, [.. session.State.Combatants.Select(c => c with { X = 0, Y = 0 })], [.. bodies]);
        return new SpatialSession(start.Definition.ToArray(), start.Scenario, start.Rules, origin, origin, 0, source, [], []);
    }

    /// <summary>
    /// LOTE-045-B: leva uma sessão do espaço plano (0.3.0) para o cenário com terreno e física (<paramref name="target"/>,
    /// 0.4.0, mesmo catálogo). Cada corpo fica onde estava, pousado no terreno, parado no ar sem velocidade vertical;
    /// o tick volta a 0 e o intervalo restante entre ações é preservado. Posição bloqueada ou sobreposta é recusada.
    /// </summary>
    public static SpatialSession ToTerrain(SpatialSession old, ReadOnlyMemory<byte> target, MigrationSource source, IFormulaSet? formulas = null)
    {
        ArgumentNullException.ThrowIfNull(old);
        if (old.Rules.Physics is not null)
        {
            throw new ContractViolation("SAVE_ALREADY_TERRAIN", "/scenario");
        }

        var start = SpatialSession.Start(target, formulas);
        var flat = JsonNode.Parse(start.Definition.Span)!.AsObject();
        flat.Remove("terrain");
        flat.Remove("physics");
        flat["version"] = ScenarioCodecV3.Version;
        if (!JsonNode.DeepEquals(flat, JsonNode.Parse(old.Definition.Span)))
        {
            throw new ContractViolation("SAVE_OTHER_SCENARIO", "/scenario");
        }

        var (rules, tick) = (start.Rules, old.State.Tick);
        Body[] bodies = [.. old.State.Bodies.Select(b => b with
        {
            Z = Ground.Support(rules.Terrain!, b.X, b.Y, rules.Physics!.Radius),
            Vz = 0,
            Grounded = true,
            ReadyAt = Math.Max(0, b.ReadyAt - tick),
        })];
        for (var i = 0; i < bodies.Length; i++)
        {
            if (!Ground.Free(rules, old.State.Combatants, bodies, i, bodies[i].X, bodies[i].Y, bodies[i].Z))
            {
                throw new ContractViolation("SAVE_NOT_PLACEABLE", $"/entities/{i}");
            }
        }

        var origin = new SpatialState(0, old.State.Random, old.State.Combatants, bodies);
        return new SpatialSession(start.Definition.ToArray(), start.Scenario, rules, origin, origin, 0, source, [], []);
    }

    /// <summary>
    /// LOTE-046-C: leva uma sessão do terreno (0.4.0) para o mesmo cenário com comportamento (<paramref name="target"/>,
    /// 0.5.0). Posições, vida, XP, itens e gerador não mudam; o tick volta a 0. Criatura com comportamento perde o alvo
    /// e para: viva perto da origem repousa, longe dela volta; derrotada começa a contagem do ressurgimento.
    /// </summary>
    public static SpatialSession ToBehaviour(SpatialSession old, ReadOnlyMemory<byte> target, MigrationSource source, IFormulaSet? formulas = null)
    {
        ArgumentNullException.ThrowIfNull(old);
        if (old.Rules.Physics is null)
        {
            throw new ContractViolation("SAVE_NEEDS_TERRAIN", "/scenario");
        }

        if (old.Rules.Autonomy is not null)
        {
            throw new ContractViolation("SAVE_ALREADY_BEHAVING", "/scenario");
        }

        var start = SpatialSession.Start(target, formulas);
        var plain = JsonNode.Parse(start.Definition.Span)!.AsObject();
        foreach (var entity in plain["entities"]!.AsArray())
        {
            entity!.AsObject().Remove("behavior");
        }

        plain["version"] = ScenarioCodecV3.VersionPhysics;
        if (start.Rules.Autonomy is not { } autonomy || !JsonNode.DeepEquals(plain, JsonNode.Parse(old.Definition.Span)))
        {
            throw new ContractViolation("SAVE_OTHER_SCENARIO", "/scenario");
        }

        var tick = old.State.Tick;
        Combatant[] combatants = [.. old.State.Combatants];
        Body[] bodies = [.. old.State.Bodies.Select(b => b with { ReadyAt = Math.Max(0, b.ReadyAt - tick) })];
        var minds = new Mind?[bodies.Length];
        for (var i = 0; i < bodies.Length; i++)
        {
            if (autonomy.Behaviours[i] is not { } config)
            {
                continue;
            }

            combatants[i] = combatants[i] with { Target = null };
            var (body, home) = (bodies[i] with { Moving = false }, autonomy.Homes[i]);
            bodies[i] = body;
            var away = Math.Abs(body.X - home.X) > Behaviours.ArriveDistance || Math.Abs(body.Y - home.Y) > Behaviours.ArriveDistance;
            minds[i] = !combatants[i].Alive
                ? Behaviours.Start(body.X, body.Y, config.Respawn) with { Mode = Mode.Defeated }
                : away
                    ? Behaviours.Start(body.X, body.Y, 0) with { Mode = Mode.Return, GoalX = home.X, GoalY = home.Y }
                    : Behaviours.Start(body.X, body.Y, Behaviours.IdleTicks + ((long)Behaviours.IdleStagger * i));
        }

        var origin = new SpatialState(0, old.State.Random, combatants, bodies, minds);
        return new SpatialSession(start.Definition.ToArray(), start.Scenario, start.Rules, origin, origin, 0, source, [], []);
    }

    /// <summary>
    /// LOTE-047-A: leva uma sessão com comportamento (0.5.0) para o mesmo cenário com ciclo de ataque
    /// (<paramref name="target"/>, 0.6.0). Posições, vida, XP, itens, alvos, comportamento e gerador não mudam; o tick volta
    /// a 0 e os prazos continuam com o que faltava. Antes não havia golpe em andamento, então todos começam sem ataque.
    /// </summary>
    public static SpatialSession ToCombat(SpatialSession old, ReadOnlyMemory<byte> target, MigrationSource source, IFormulaSet? formulas = null)
    {
        ArgumentNullException.ThrowIfNull(old);
        if (old.Rules.Armory is not null)
        {
            throw new ContractViolation("SAVE_ALREADY_COMBAT", "/scenario");
        }

        if (old.Rules.Autonomy is null)
        {
            throw new ContractViolation("SAVE_NEEDS_BEHAVIOUR", "/scenario");
        }

        var start = SpatialSession.Start(target, formulas);
        var plain = JsonNode.Parse(start.Definition.Span)!.AsObject();
        plain.Remove("attacks");
        foreach (var entity in plain["entities"]!.AsArray())
        {
            entity!.AsObject().Remove("attacks");
        }

        plain["version"] = ScenarioCodecV3.VersionBehaviour;
        if (start.Rules.Armory is null || !JsonNode.DeepEquals(plain, JsonNode.Parse(old.Definition.Span)))
        {
            throw new ContractViolation("SAVE_OTHER_SCENARIO", "/scenario");
        }

        var tick = old.State.Tick;
        long Left(long at) => Math.Max(0, at - tick);
        Body[] bodies = [.. old.State.Bodies.Select(b => b with { ReadyAt = Left(b.ReadyAt) })];
        Mind?[] minds = [.. old.State.Minds!.Select(m => m is null ? null : m with { Until = Left(m.Until), Seen = Left(m.Seen), Calm = Left(m.Calm) })];
        var origin = new SpatialState(0, old.State.Random, old.State.Combatants, bodies, minds, start.State.Fighters);
        return new SpatialSession(start.Definition.ToArray(), start.Scenario, start.Rules, origin, origin, 0, source, [], []);
    }

    /// <summary>
    /// LOTE-047-B: leva uma sessão com ciclo de ataque (0.6.0) para o mesmo cenário com habilidades (<paramref name="target"/>,
    /// 0.7.0). Tudo o que existia continua: posições, vida, energia, XP, itens, comportamento, golpe em andamento, ordem e
    /// gerador; o tick volta a 0 e os prazos continuam com o que faltava. O aprendido é o do cenário; não há recarga nem efeito.
    /// </summary>
    public static SpatialSession ToAbilities(SpatialSession old, ReadOnlyMemory<byte> target, MigrationSource source, IFormulaSet? formulas = null)
    {
        ArgumentNullException.ThrowIfNull(old);
        if (old.Rules.Repertoire is not null)
        {
            throw new ContractViolation("SAVE_ALREADY_ABILITIES", "/scenario");
        }

        if (old.Rules.Armory is null)
        {
            throw new ContractViolation("SAVE_NEEDS_COMBAT", "/scenario");
        }

        var start = SpatialSession.Start(target, formulas);
        var plain = JsonNode.Parse(start.Definition.Span)!.AsObject();
        plain.Remove("abilities");
        foreach (var entity in plain["entities"]!.AsArray())
        {
            entity!.AsObject().Remove("abilities");
        }

        plain["version"] = ScenarioCodecV3.VersionCombat;
        if (start.Rules.Repertoire is null || !JsonNode.DeepEquals(plain, JsonNode.Parse(old.Definition.Span)))
        {
            throw new ContractViolation("SAVE_OTHER_SCENARIO", "/scenario");
        }

        var tick = old.State.Tick;
        long Left(long at) => Math.Max(0, at - tick);
        Combatant[] combatants = [.. old.State.Combatants.Select((c, i) => c with { Abilities = start.State.Combatants[i].Abilities, Effects = [] })];
        Body[] bodies = [.. old.State.Bodies.Select(b => b with { ReadyAt = Left(b.ReadyAt) })];
        Mind?[] minds = [.. old.State.Minds!.Select(m => m is null ? null : m with { Until = Left(m.Until), Seen = Left(m.Seen), Calm = Left(m.Calm) })];
        Fighter[] fighters = [.. old.State.Fighters!.Select(f => f with { Until = Left(f.Until) })];
        var origin = new SpatialState(0, old.State.Random, combatants, bodies, minds, fighters);
        return new SpatialSession(start.Definition.ToArray(), start.Scenario, start.Rules, origin, origin, 0, source, [], []);
    }

    /// <summary>
    /// LOTE-048-A: leva uma sessão com habilidades (0.7.0) para o mesmo cenário com itens por instância (<paramref name="target"/>,
    /// 0.8.0). Valem os itens que o save tinha, não os do cenário novo: os guardados viram pilhas, na ordem em que estavam, e os
    /// equipados continuam equipados. Cada definição antiga precisa existir no catálogo novo com o mesmo efeito; se os itens não
    /// couberem, a migração inteira é recusada. O resto continua como estava; o tick volta a 0 e os prazos com o que faltava.
    /// </summary>
    public static SpatialSession ToItems(SpatialSession old, ReadOnlyMemory<byte> target, MigrationSource source, IFormulaSet? formulas = null)
    {
        ArgumentNullException.ThrowIfNull(old);
        if (old.Rules.Combat.Wares is not null)
        {
            throw new ContractViolation("SAVE_ALREADY_ITEMS", "/scenario");
        }

        if (old.Rules.Repertoire is null)
        {
            throw new ContractViolation("SAVE_NEEDS_ABILITIES", "/scenario");
        }

        var start = SpatialSession.Start(target, formulas);
        if (start.Rules.Combat.Wares is not { } wares || !JsonNode.DeepEquals(Bare(start.Definition), Bare(old.Definition))
            || !old.Rules.Combat.Items.Values.All(item => wares.Types.TryGetValue(item.Id, out var type) && Same(item, type)))
        {
            throw new ContractViolation("SAVE_OTHER_SCENARIO", "/scenario");
        }

        var tick = old.State.Tick;
        long Left(long at) => Math.Max(0, at - tick);
        Combatant[] combatants = [.. old.State.Combatants.Select((c, i) => c with
        {
            Inventory = [],
            Equipment = start.State.Combatants[i].Equipment,
            Belongings = Pack(wares, c, start.State.Combatants[i].Belongings!.Capacity, $"/entities/{i}/inventory"),
            Effects = [.. c.Effects!.Select(e => e with { Next = Left(e.Next), Until = Left(e.Until) })],
        })];
        Body[] bodies = [.. old.State.Bodies.Select(b => b with { ReadyAt = Left(b.ReadyAt) })];
        Mind?[] minds = [.. old.State.Minds!.Select(m => m is null ? null : m with { Until = Left(m.Until), Seen = Left(m.Seen), Calm = Left(m.Calm) })];
        Fighter[] fighters = [.. old.State.Fighters!.Select(f => f with { Until = Left(f.Until), Cooldowns = f.Cooldowns?.Select(k => k with { Until = Left(k.Until) }).ToList() })];
        var origin = new SpatialState(0, old.State.Random, combatants, bodies, minds, fighters);
        return new SpatialSession(start.Definition.ToArray(), start.Scenario, start.Rules, origin, origin, 0, source, [], []);

        static JsonObject Bare(ReadOnlyMemory<byte> definition)
        {
            var plain = JsonNode.Parse(definition.Span)!.AsObject();
            plain.Remove("version");
            plain.Remove("items");
            foreach (var entity in plain["entities"]!.AsArray())
            {
                entity!.AsObject().Remove("inventory");
            }

            return plain;
        }
    }

    /// <summary>
    /// LOTE-048-B: leva uma sessão com itens (0.8.0) para o mesmo cenário com recompensas (<paramref name="target"/>, 0.9.0). Nada
    /// do que havia muda; o Ouro começa em 0, o chão começa vazio e quem já estava caído não deixa recompensa. O tick volta a 0
    /// e os prazos ficam com o que faltava.
    /// </summary>
    public static SpatialSession ToLoot(SpatialSession old, ReadOnlyMemory<byte> target, MigrationSource source, IFormulaSet? formulas = null)
    {
        ArgumentNullException.ThrowIfNull(old);
        if (old.Rules.Rewards is not null)
        {
            throw new ContractViolation("SAVE_ALREADY_LOOT", "/scenario");
        }

        if (old.Rules.Combat.Wares is null)
        {
            throw new ContractViolation("SAVE_NEEDS_ITEMS", "/scenario");
        }

        var start = SpatialSession.Start(target, formulas);
        if (start.Rules.Rewards is null || !JsonNode.DeepEquals(Bare(start.Definition), Bare(old.Definition)))
        {
            throw new ContractViolation("SAVE_OTHER_SCENARIO", "/scenario");
        }

        return Rebased(old, start, source, [], 0);
    }

    /// <summary>
    /// LOTE-048-B-R1: leva uma sessão com itens (0.8.0) ou com recompensas (0.9.0) para o mesmo cenário no 0.10.0
    /// (<paramref name="target"/>). De itens, vale o que <see cref="ToLoot"/> faz. De recompensas, o Ouro, a coleta automática,
    /// o inventário e o chão vão junto: o que passa a não ter prazo fica sem prazo; com prazo, fica com o que faltava.
    /// </summary>
    public static SpatialSession ToDrops(SpatialSession old, ReadOnlyMemory<byte> target, MigrationSource source, IFormulaSet? formulas = null)
    {
        ArgumentNullException.ThrowIfNull(old);
        if (old.Rules.Rewards is { Fetch: true })
        {
            throw new ContractViolation("SAVE_ALREADY_DROPS", "/scenario");
        }

        var start = SpatialSession.Start(target, formulas);
        if (start.Rules.Rewards is not { Fetch: true } rewards)
        {
            throw new ContractViolation("SAVE_OTHER_SCENARIO", "/scenario");
        }

        if (old.Rules.Rewards is null)
        {
            return ToLoot(old, target, source, formulas);
        }

        if (!JsonNode.DeepEquals(Bare(start.Definition), Bare(old.Definition)))
        {
            throw new ContractViolation("SAVE_OTHER_SCENARIO", "/scenario");
        }

        return Rebased(old, start, source, Carried(old, rewards), old.State.Dropped);
    }

    /// <summary>
    /// LOTE-048-B-R2: leva uma sessão com itens (0.8.0), recompensas (0.9.0) ou drops (0.10.0) para o mesmo cenário com o chão
    /// persistente (<paramref name="target"/>, 0.11.0). O que está no chão vai com o mesmo identificador e no mesmo lugar, e
    /// nada é juntado, recolhido nem removido. Se o que há no chão e o reservado aos vivos passam da capacidade, a migração é
    /// recusada e o save antigo fica como está.
    /// </summary>
    public static SpatialSession ToWorld(SpatialSession old, ReadOnlyMemory<byte> target, MigrationSource source, IFormulaSet? formulas = null)
    {
        ArgumentNullException.ThrowIfNull(old);
        if (old.Rules.Rewards is { Capacity: > 0 })
        {
            throw new ContractViolation("SAVE_ALREADY_WORLD", "/scenario");
        }

        var start = SpatialSession.Start(target, formulas);
        if (start.Rules.Rewards is not { Capacity: > 0 } rewards)
        {
            throw new ContractViolation("SAVE_OTHER_SCENARIO", "/scenario");
        }

        if (old.Rules.Rewards is null)
        {
            return ToLoot(old, target, source, formulas);
        }

        if (!JsonNode.DeepEquals(Bare(start.Definition), Bare(old.Definition)))
        {
            throw new ContractViolation("SAVE_OTHER_SCENARIO", "/scenario");
        }

        var drops = Carried(old, rewards);
        if (drops.Count + Looting.Reserved(rewards, old.State.Combatants) > rewards.Capacity)
        {
            throw new ContractViolation("SAVE_GROUND_FULL", "/state/drops");
        }

        return Rebased(old, start, source, drops, old.State.Dropped);
    }

    /// <summary>
    /// LOTE-049-A: leva uma sessão do chão persistente (cenário 0.11.0, save 0.10.0) para o mesmo cenário com NPCs, diálogos e missões
    /// (<paramref name="target"/>, 0.12.0). Tudo o que havia segue igual (posições, inventários, Ouro, chão); cada personagem começa
    /// com o diário vazio. Só a versão e o bloco <c>lore</c> podem mudar; um save mais antigo migra antes para o mundo persistente.
    /// </summary>
    public static SpatialSession ToQuests(SpatialSession old, ReadOnlyMemory<byte> target, MigrationSource source, IFormulaSet? formulas = null)
    {
        ArgumentNullException.ThrowIfNull(old);
        if (old.Rules.Lore is not null)
        {
            throw new ContractViolation("SAVE_ALREADY_QUESTS", "/scenario");
        }

        var start = SpatialSession.Start(target, formulas);
        if (start.Rules.Lore is null || start.Rules.Rewards is not { } rewards || old.Rules.Rewards is not { Capacity: > 0 }
            || !JsonNode.DeepEquals(Plain(start.Definition), Plain(old.Definition)))
        {
            throw new ContractViolation("SAVE_OTHER_SCENARIO", "/scenario");
        }

        var moved = Rebased(old, start, source, Carried(old, rewards), old.State.Dropped);
        var origin = moved.Origin with
        {
            Combatants = [.. moved.Origin.Combatants.Select(c => c.Kind == Kind.Character ? c with { Journal = Journal.Empty } : c)],
        };
        return new SpatialSession(moved.Definition.ToArray(), moved.Scenario, moved.Rules, origin, origin, 0, source, [], []);

        static JsonObject Plain(ReadOnlyMemory<byte> definition)
        {
            var plain = JsonNode.Parse(definition.Span)!.AsObject();
            plain.Remove("version");
            plain.Remove("lore");
            return plain;
        }
    }

    /// <summary>
    /// LOTE-050-A: leva uma sessão com missões (cenário 0.12.0, save 0.11.0) para o mesmo cenário com regeneração e pontos seguros
    /// (<paramref name="target"/>, 0.13.0). Tudo o que havia segue igual (posições, vida, energia, recargas, diário, inventários, Ouro,
    /// chão); cada personagem recebe os pontos desbloqueados no começo e nenhuma volta marcada: um personagem caído no save antigo
    /// recebe a hora da volta no primeiro tick. Só a versão e o bloco <c>vitality</c> podem mudar; um save mais antigo migra antes
    /// para as missões.
    /// </summary>
    public static SpatialSession ToVitality(SpatialSession old, ReadOnlyMemory<byte> target, MigrationSource source, IFormulaSet? formulas = null)
    {
        ArgumentNullException.ThrowIfNull(old);
        if (old.Rules.Vitality is not null)
        {
            throw new ContractViolation("SAVE_ALREADY_VITALITY", "/scenario");
        }

        var start = SpatialSession.Start(target, formulas);
        if (start.Rules.Vitality is not { } vitality || start.Rules.Rewards is not { } rewards || old.Rules.Lore is null
            || !JsonNode.DeepEquals(Plain(start.Definition), Plain(old.Definition)))
        {
            throw new ContractViolation("SAVE_OTHER_SCENARIO", "/scenario");
        }

        var moved = Rebased(old, start, source, Carried(old, rewards), old.State.Dropped);
        var origin = moved.Origin with
        {
            Combatants = [.. moved.Origin.Combatants.Select(c => c.Kind == Kind.Character ? c with { Vitals = new Vitals(0, vitality.Initial) } : c)],
        };
        return new SpatialSession(moved.Definition.ToArray(), moved.Scenario, moved.Rules, origin, origin, 0, source, [], []);

        static JsonObject Plain(ReadOnlyMemory<byte> definition)
        {
            var plain = JsonNode.Parse(definition.Span)!.AsObject();
            plain.Remove("version");
            plain.Remove("vitality");
            if (plain["abilities"]?["entries"] is JsonArray entries)
            {
                foreach (var entry in entries)
                {
                    entry?.AsObject().Remove("approachSelectedTarget");
                    entry?.AsObject().Remove("approachMargin");
                }
            }

            return plain;
        }
    }

    /// <summary>
    /// LOTE052: leva uma sessão com vitalidade (cenário 0.13.0, save 0.12.0) para o mesmo cenário com instrutores
    /// (<paramref name="target"/>, 0.14.0). Tudo o que havia segue igual, inclusive o que cada personagem já aprendeu: o aprendido no
    /// começo do cenário novo só vale para partidas novas. Podem mudar a versão, o bloco <c>trainer</c>, esse aprendido inicial e o
    /// fim das listas de NPCs e de diálogos do <c>lore</c> (os antigos ficam, iguais e na mesma ordem). Quem estava onde agora há um NPC
    /// novo vai para o ponto livre mais próximo: dentro do corpo dele, não conseguiria mais andar.
    /// </summary>
    public static SpatialSession ToTrainer(SpatialSession old, ReadOnlyMemory<byte> target, MigrationSource source, IFormulaSet? formulas = null)
    {
        ArgumentNullException.ThrowIfNull(old);
        if (old.Rules.Training is not null)
        {
            throw new ContractViolation("SAVE_ALREADY_TRAINER", "/scenario");
        }

        var start = SpatialSession.Start(target, formulas);
        if (start.Rules.Training is null || start.Rules.Rewards is not { } rewards || old.Rules.Vitality is null
            || !Grown(start.Definition, old.Definition, learned: true, "trainer"))
        {
            throw new ContractViolation("SAVE_OTHER_SCENARIO", "/scenario");
        }

        return Settled(old, start, source, rewards);
    }

    /// <summary>
    /// LOTE053: leva uma sessão com instrutores (cenário 0.14.0, save 0.13.0) para o mesmo cenário com mercadores
    /// (<paramref name="target"/>, 0.15.0). Tudo o que havia segue igual e a contagem de negociações começa em zero. Podem mudar a versão, o
    /// bloco <c>merchant</c> e o fim das listas de NPCs e de diálogos. Uma sessão com vitalidade (save 0.12.0) também entra direto, com o
    /// que <see cref="ToTrainer"/> permite mudar.
    /// </summary>
    public static SpatialSession ToMerchant(SpatialSession old, ReadOnlyMemory<byte> target, MigrationSource source, IFormulaSet? formulas = null)
    {
        ArgumentNullException.ThrowIfNull(old);
        if (old.Rules.Commerce is not null)
        {
            throw new ContractViolation("SAVE_ALREADY_MERCHANT", "/scenario");
        }

        var start = SpatialSession.Start(target, formulas);
        var direct = old.Rules.Training is null;
        if (start.Rules.Commerce is null || start.Rules.Rewards is not { } rewards || old.Rules.Vitality is null
            || !Grown(start.Definition, old.Definition, direct, direct ? ["trainer", "merchant"] : ["merchant"]))
        {
            throw new ContractViolation("SAVE_OTHER_SCENARIO", "/scenario");
        }

        return Settled(old, start, source, rewards);
    }

    /// <summary>
    /// LOTE055-A: leva uma sessão com mercadores (cenário 0.15.0, save 0.14.0) para o mesmo cenário com a viagem
    /// (<paramref name="target"/>, 0.16.0). Tudo o que havia segue igual e ninguém começa viajando. Só a versão e o bloco
    /// <c>travel</c> podem mudar; um save mais antigo migra antes para os mercadores.
    /// </summary>
    public static SpatialSession ToTravel(SpatialSession old, ReadOnlyMemory<byte> target, MigrationSource source, IFormulaSet? formulas = null)
    {
        ArgumentNullException.ThrowIfNull(old);
        if (old.Rules.Travel is not null)
        {
            throw new ContractViolation("SAVE_ALREADY_TRAVEL", "/scenario");
        }

        var start = SpatialSession.Start(target, formulas);
        if (start.Rules.Travel is null || start.Rules.Rewards is not { } rewards || old.Rules.Commerce is null
            || !JsonNode.DeepEquals(Plain(start.Definition), Plain(old.Definition)))
        {
            throw new ContractViolation("SAVE_OTHER_SCENARIO", "/scenario");
        }

        return Settled(old, start, source, rewards);

        static JsonObject Plain(ReadOnlyMemory<byte> definition)
        {
            var plain = JsonNode.Parse(definition.Span)!.AsObject();
            plain.Remove("version");
            plain.Remove("travel");
            return plain;
        }
    }

    /// <summary>
    /// LOTE058-A: leva uma sessão com a viagem (cenário 0.16.0, save 0.15.0) ou, direto, com mercadores (cenário 0.15.0, save
    /// 0.14.0) para o mesmo cenário com a viagem de longa distância (<paramref name="target"/>, 0.17.0). Só a versão e o bloco
    /// <c>travel</c> podem mudar. Uma viagem em andamento ou suspensa sai suspensa, com o mesmo destino, e espera o
    /// <see cref="ResumeTravel"/>; a volta marcada de quem caiu fica com o tempo que faltava.
    /// </summary>
    public static SpatialSession ToLongTravel(SpatialSession old, ReadOnlyMemory<byte> target, MigrationSource source, IFormulaSet? formulas = null)
    {
        ArgumentNullException.ThrowIfNull(old);
        if (old.Rules.Travel is { Extended: true })
        {
            throw new ContractViolation("SAVE_ALREADY_LONG_TRAVEL", "/scenario");
        }

        var start = SpatialSession.Start(target, formulas);
        if (start.Rules.Travel is not { Extended: true } || start.Rules.Rewards is not { } rewards || old.Rules.Commerce is null
            || !JsonNode.DeepEquals(Plain(start.Definition), Plain(old.Definition)))
        {
            throw new ContractViolation("SAVE_OTHER_SCENARIO", "/scenario");
        }

        return Waiting(start, Settled(old, start, source, rewards).Origin, old.State.Tick, source);

        static JsonObject Plain(ReadOnlyMemory<byte> definition)
        {
            var plain = JsonNode.Parse(definition.Span)!.AsObject();
            plain.Remove("version");
            plain.Remove("travel");
            return plain;
        }
    }

    /// <summary>
    /// LOTE060-A: leva uma sessão com a viagem de longa distância (cenário 0.17.0, save 0.16.0) para o mesmo cenário com a
    /// fabricação (<paramref name="target"/>, 0.18.0). Tudo o que havia segue igual e a contagem de fabricações começa em zero. Podem
    /// mudar a versão, o bloco <c>crafting</c> e o fim das listas de NPCs e de diálogos. Uma viagem em andamento ou suspensa sai
    /// suspensa, e a volta marcada de quem caiu fica com o tempo que faltava. Um save mais antigo migra antes para a longa distância.
    /// </summary>
    public static SpatialSession ToCrafting(SpatialSession old, ReadOnlyMemory<byte> target, MigrationSource source, IFormulaSet? formulas = null)
    {
        ArgumentNullException.ThrowIfNull(old);
        if (old.Rules.Crafting is not null)
        {
            throw new ContractViolation("SAVE_ALREADY_CRAFTING", "/scenario");
        }

        var start = SpatialSession.Start(target, formulas);
        if (start.Rules.Crafting is null || start.Rules.Rewards is not { } rewards || old.Rules.Travel is not { Extended: true }
            || !Grown(start.Definition, old.Definition, learned: false, "crafting"))
        {
            throw new ContractViolation("SAVE_OTHER_SCENARIO", "/scenario");
        }

        return Waiting(start, Settled(old, start, source, rewards).Origin, old.State.Tick, source);
    }

    /// <summary>
    /// A origem migrada com a volta marcada contando do tick 0 (<see cref="Rebased"/> não a move: é um tick absoluto, 0 = nenhuma) e
    /// com toda viagem suspensa, à espera do <see cref="ResumeTravel"/>.
    /// </summary>
    private static SpatialSession Waiting(SpatialSession start, SpatialState moved, long tick, MigrationSource source)
    {
        var rebased = moved with
        {
            Combatants = [.. moved.Combatants.Select(c => c.Vitals is { Revive: > 0 } vitals
                ? c with { Vitals = vitals with { Revive = Math.Max(1, vitals.Revive - tick) } } : c)],
        };
        var origin = Travel.Hold(start.Rules, rebased).State;
        return new SpatialSession(start.Definition.ToArray(), start.Scenario, start.Rules, origin, origin, 0, source, [], []);
    }

    /// <summary>A mesma partida no cenário que ganhou NPCs: ninguém de pé fica dentro do corpo de um deles.</summary>
    private static SpatialSession Settled(SpatialSession old, SpatialSession start, MigrationSource source, Rewards rewards)
    {
        var moved = Rebased(old, start, source, Carried(old, rewards), old.State.Dropped);
        var origin = moved.Origin;
        for (var i = 0; i < origin.Bodies.Count; i++)
        {
            origin = origin.Combatants[i].Alive ? Cleared(start.Rules, origin, i) : origin;
        }

        return new SpatialSession(moved.Definition.ToArray(), moved.Scenario, moved.Rules, origin, origin, 0, source, [], []);
    }

    /// <summary>
    /// A definição nova é a antiga com mais NPCs e diálogos no fim das listas (os antigos iguais e na mesma ordem) e com os
    /// <paramref name="blocks"/> novos. <paramref name="learned"/>: as habilidades iniciais das entidades também podem mudar.
    /// </summary>
    private static bool Grown(ReadOnlyMemory<byte> now, ReadOnlyMemory<byte> before, bool learned, params string[] blocks)
    {
        var (longer, shorter) = (JsonNode.Parse(now.Span)!["lore"]!, JsonNode.Parse(before.Span)!["lore"]!);
        return JsonNode.DeepEquals(Plain(now), Plain(before))
            && new[] { "npcs", "dialogues" }.All(list => shorter[list]!.AsArray().Count <= longer[list]!.AsArray().Count
                && shorter[list]!.AsArray().Zip(longer[list]!.AsArray()).All(p => JsonNode.DeepEquals(p.First, p.Second)));

        JsonObject Plain(ReadOnlyMemory<byte> definition)
        {
            var plain = JsonNode.Parse(definition.Span)!.AsObject();
            foreach (var name in blocks.Append("version"))
            {
                plain.Remove(name);
            }

            if (learned)
            {
                foreach (var entity in plain["entities"]!.AsArray())
                {
                    entity!.AsObject().Remove("abilities");
                }
            }

            plain["lore"]!.AsObject().Remove("npcs"); // conferidos acima
            plain["lore"]!.AsObject().Remove("dialogues");
            return plain;
        }
    }

    /// <summary>
    /// LOTE052: a entidade <paramref name="i"/> fora do corpo dos NPCs. Procura em anéis de 0,25 m, do mais perto ao mais longe e em 16
    /// rumos, um ponto livre à altura de um passo; a conversa aberta, se havia, acaba.
    /// </summary>
    private static SpatialState Cleared(SpatialRules rules, SpatialState state, int i)
    {
        var (body, physics) = (state.Bodies[i], rules.Physics!);
        if (!rules.Lore!.Blocks(body.X, body.Y, physics.Radius))
        {
            return state;
        }

        var level = Ground.Support(rules.Terrain!, body.X, body.Y, physics.Radius); // o chão, mesmo que o save seja no meio de um salto
        for (var ring = 1; ring <= 16; ring++)
        {
            for (var k = 0; k < Motion.Headings; k += Motion.Headings / 16)
            {
                var (dx, dy) = Motion.Direction(k);
                var (x, y) = (body.X + (dx * ring / 4), body.Y + (dy * ring / 4));
                var z = Ground.Support(rules.Terrain!, x, y, physics.Radius);
                if (!Ground.Free(rules, state.Combatants, state.Bodies, i, x, y, level) || Math.Abs(z - level) > physics.StepDown)
                {
                    continue;
                }

                Body[] bodies = [.. state.Bodies];
                Combatant[] combatants = [.. state.Combatants];
                bodies[i] = body with { X = x, Y = y, Z = z, RestX = 0, RestY = 0, Moving = false, Vz = 0, Grounded = true };
                combatants[i] = combatants[i] with { Journal = combatants[i].Journal is { } journal ? journal with { Talk = null } : null };
                return state with { Bodies = bodies, Combatants = combatants };
            }
        }

        throw new ContractViolation("SAVE_PLACE_TAKEN", $"/state/entities/{i}");
    }

    /// <summary>O chão da sessão antiga com os prazos das regras novas: sem prazo fica sem prazo, com prazo fica com o que faltava.</summary>
    private static List<Drop> Carried(SpatialSession old, Rewards rewards) => [.. old.State.Drops!.Select(d =>
    {
        var owner = Field.Find(old.State, d.Source);
        var lifetime = rewards.Tables[owner] is null ? throw new ContractViolation("SAVE_OTHER_SCENARIO", "/scenario") : rewards.LifetimeOf(owner);
        return d with { Until = lifetime == 0 ? 0 : Math.Clamp(d.Until - old.State.Tick, 1, lifetime) };
    })];

    /// <summary>A mesma partida numa sessão nova, do tick 0: cada prazo fica com o que faltava.</summary>
    private static SpatialSession Rebased(SpatialSession old, SpatialSession start, MigrationSource source, IReadOnlyList<Drop> drops, long dropped)
    {
        var tick = old.State.Tick;
        long Left(long at) => Math.Max(0, at - tick);
        Combatant[] combatants = [.. old.State.Combatants.Select(c => c with
        {
            Belongings = c.Belongings! with { ReadyAt = Left(c.Belongings!.ReadyAt) },
            Effects = [.. c.Effects!.Select(e => e with { Next = Left(e.Next), Until = Left(e.Until) })],
        })];
        Body[] bodies = [.. old.State.Bodies.Select(b => b with { ReadyAt = Left(b.ReadyAt) })];
        Mind?[] minds = [.. old.State.Minds!.Select(m => m is null ? null : m with { Until = Left(m.Until), Seen = Left(m.Seen), Calm = Left(m.Calm) })];
        Fighter[] fighters = [.. old.State.Fighters!.Select(f => f with { Until = Left(f.Until), Cooldowns = f.Cooldowns?.Select(k => k with { Until = Left(k.Until) }).ToList() })];
        var origin = new SpatialState(0, old.State.Random, combatants, bodies, minds, fighters, drops, dropped);
        return new SpatialSession(start.Definition.ToArray(), start.Scenario, start.Rules, origin, origin, 0, source, [], []);
    }

    /// <summary>A definição sem o que muda entre 0.8.0, 0.9.0 e 0.10.0: a versão e as recompensas.</summary>
    private static JsonObject Bare(ReadOnlyMemory<byte> definition)
    {
        var plain = JsonNode.Parse(definition.Span)!.AsObject();
        plain.Remove("version");
        plain.Remove("loot");
        return plain;
    }

    /// <summary>A definição nova faz o mesmo que a antiga.</summary>
    private static bool Same(ItemDefinition old, ItemType now)
    {
        if (old.RequiredLevel != now.Level || old.Slot.ToString() != now.Category.ToString())
        {
            return false;
        }

        long Restores(EffectKind kind) => now.Effects.Where(e => e.Kind == kind).Sum(e => e.Power);
        return old.Slot != Slot.Consumable
            ? now.Bonus == old.Effects with { Health = 0, Energy = 0 }
            : now.Effects.All(e => e.Kind is EffectKind.Health or EffectKind.Energy) && Restores(EffectKind.Health) == old.Effects.Health && Restores(EffectKind.Energy) == old.Effects.Energy;
    }

    private static Inventory Pack(Wares wares, Combatant owner, int capacity, string path)
    {
        var inventory = new Inventory(capacity, 0, 0, []);
        foreach (var item in owner.Inventory)
        {
            var stack = wares.Types[item].Stack;
            if (inventory.Holdings.FirstOrDefault(h => h.Instance.Item == item && h.Instance.Quantity < stack) is { } pile)
            {
                inventory = inventory.Change([pile], [pile with { Instance = pile.Instance with { Quantity = pile.Instance.Quantity + 1 } }]);
                continue;
            }

            inventory = Belongings.Store(inventory, owner.Id, item, 1) ?? throw new ContractViolation("SAVE_ITEMS_DO_NOT_FIT", path);
        }

        foreach (var item in owner.Equipment.Items())
        {
            var place = wares.Slots.Values.Where(s => s.Accepts == wares.Types[item].Fits).Select(s => ItemPlace.On(s.Id)).FirstOrDefault(p => inventory.At(p) is null)
                ?? throw new ContractViolation("SAVE_ITEMS_DO_NOT_FIT", path);
            (inventory, var worn) = inventory.Mint(owner.Id, item, 1);
            inventory = inventory.Change([], [new Holding(worn, place)]);
        }

        return inventory;
    }

    public static long Center(long cell) => checked((cell * Motion.Unit) + Motion.Edge);

    /// <summary>Coordenada já validada; o texto pode ser "1.0" ou "10e-1".</summary>
    private static long Cell(JsonNode node) =>
        ExactInteger.TryParse(node.ToJsonString(), 19, out var value) ? (long)value : throw new ContractViolation(ContractViolation.Schema, "/entities");
}
