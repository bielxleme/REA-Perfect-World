using System.Buffers;
using System.Numerics;
using System.Security.Cryptography;
using System.Text.Json;
using Rea.Contracts;
using Rea.Core;
using Rea.Core.Rpg;

namespace Rea.SimLab;

/// <summary>
/// Política <c>rea.simlab.greedy 0.1.0</c> (EXPERIMENTAL): escolhe o próximo comando a partir do estado,
/// sem sorteio próprio. Age a entidade viva de índice <c>tick mod vivos</c> (ordem ordinal dos ids).
/// Ordem de prioridade: equipar item em slot vazio (personagem) → curar-se abaixo de 40% da vida
/// (habilidade de cura útil, senão consumível) → escolher o alvo mais próximo → habilidade de dano
/// de maior poder ao alcance → ataque corpo a corpo → um passo em direção ao alvo.
/// </summary>
public static class Policy
{
    public const int LowHealthPercent = 40;

    /// <summary>Próximo comando, ou nulo quando um dos lados não tem mais ninguém vivo.</summary>
    public static RpgCommand? Next(Rules rules, BattleState state)
    {
        ArgumentNullException.ThrowIfNull(rules);
        ArgumentNullException.ThrowIfNull(state);
        var alive = state.Combatants.Where(c => c.Alive).ToList();
        if (alive.All(c => c.Kind == Kind.Character) || alive.All(c => c.Kind == Kind.Creature))
        {
            return null;
        }

        var actor = alive[(int)(state.Tick % alive.Count)];
        var all = state.Combatants.ToDictionary(c => c.Id, StringComparer.Ordinal);
        var derived = Battle.Derive(rules, actor, "/policy");

        if (actor.Kind == Kind.Character)
        {
            foreach (var itemId in actor.Inventory)
            {
                var item = rules.Items[itemId];
                if (item.Slot != Slot.Consumable && actor.Equipment[item.Slot] is null && actor.Level >= item.RequiredLevel)
                {
                    return new Equip(actor.Id, itemId);
                }
            }
        }

        if ((BigInteger)actor.Health * 100 < (BigInteger)derived.MaxHealth * LowHealthPercent)
        {
            var heal = actor.Skills.Select(s => rules.Skills[s])
                .Where(s => s.Kind == SkillKind.Heal && s.Cost <= actor.Energy
                    && rules.Formulas.Heal(actor.Level, derived.Attributes, s.Power).Sign > 0)
                .OrderByDescending(s => s.Power).ThenBy(s => s.Id, StringComparer.Ordinal)
                .FirstOrDefault();
            if (heal is not null)
            {
                return new Cast(actor.Id, heal.Id);
            }

            var potion = actor.Inventory.FirstOrDefault(i =>
                rules.Items[i].Slot == Slot.Consumable && actor.Level >= rules.Items[i].RequiredLevel && rules.Items[i].Effects.Health > 0);
            if (potion is not null)
            {
                return new UseItem(actor.Id, potion);
            }
        }

        if (actor.Target is null || !all[actor.Target].Alive)
        {
            return new SelectNearest(actor.Id);
        }

        var target = all[actor.Target];
        var distance = Math.Max(Math.Abs(actor.X - target.X), Math.Abs(actor.Y - target.Y));
        var strike = actor.Skills.Select(s => rules.Skills[s])
            .Where(s => s.Kind == SkillKind.Damage && s.Cost <= actor.Energy && s.Range >= distance)
            .OrderByDescending(s => s.Power).ThenBy(s => s.Id, StringComparer.Ordinal)
            .FirstOrDefault();
        if (strike is not null)
        {
            return new Cast(actor.Id, strike.Id);
        }

        return distance <= Battle.AttackRange
            ? new Attack(actor.Id)
            : new Walk(actor.Id, Math.Sign(target.X - actor.X), Math.Sign(target.Y - actor.Y));
    }
}

/// <summary>Resumo exato de uma rodada; basta, com a semente, para reproduzi-la e conferi-la.</summary>
public sealed record RunRecord(
    int Variant,
    int Run,
    long Seed,
    string Outcome,
    string? Error,
    long Ticks,
    long Hits,
    BigInteger Damage,
    long MinHit,
    long MaxHit,
    long Defeats,
    long OneShots,
    long Casts,
    BigInteger Healed,
    BigInteger Experience,
    BigInteger Levels,
    long? FirstLevelTick,
    BigInteger MaxValue,
    string Commands,
    string? Result);

/// <summary>Uma rodada completa, com os comandos gerados e o resultado canônico (<c>rea.result 0.2.0</c>).</summary>
public sealed record RunTrace(RunRecord Record, RpgScenario Scenario, byte[]? ResultDocument, long[] HitBuckets);

public static class Simulator
{
    public const int Buckets = 64;

    private const ulong Gamma = 0x9E3779B97F4A7C15UL;

    /// <summary>Semente da rodada <paramref name="run"/>: o (run+1)-ésimo valor do SplitMix64 da semente do experimento, sem o bit de sinal.</summary>
    public static long SeedFor(long experimentSeed, int run)
    {
        ArgumentOutOfRangeException.ThrowIfNegative(run);
        // O estado do SplitMix64 avança uma constante por valor: pular direto ao estado da rodada.
        var random = new SplitMix64(unchecked((ulong)experimentSeed + ((ulong)run * Gamma)));
        return (long)(random.Next() >> 1);
    }

    /// <summary>Executa uma rodada. Nunca lança por regra do Core: um comando recusado vira resultado "rejected".</summary>
    public static RunTrace Run(Experiment experiment, Variant variant, int run, CancellationToken cancel = default)
    {
        ArgumentNullException.ThrowIfNull(experiment);
        ArgumentNullException.ThrowIfNull(variant);
        var seed = SeedFor(experiment.Seed, run);
        var commands = new List<RpgCommand>();
        var events = new List<RpgEvent>();
        var scenario = experiment.Template with { Seed = seed, Commands = commands };
        string? error = null;
        Rules? rules = null;
        BattleState? state = null;
        try
        {
            (rules, state) = Battle.Start(experiment.Template with { Seed = seed }, variant.Formulas);
            while (state.Tick < experiment.MaxTicks)
            {
                cancel.ThrowIfCancellationRequested();
                var command = Policy.Next(rules, state);
                if (command is null)
                {
                    break;
                }

                commands.Add(command);
                (state, var produced) = Battle.Step(rules, state, command, commands.Count - 1);
                events.AddRange(produced);
            }
        }
        catch (RpgViolation violation)
        {
            error = ResultCodecV2.Code(violation.Error);
        }

        var buckets = new long[Buckets];
        long hits = 0, minHit = 0, maxHit = 0, defeats = 0, oneShots = 0, casts = 0;
        BigInteger damage = 0, healed = 0, experience = 0, levels = 0;
        long? firstLevel = null;
        var damaged = new HashSet<string>(StringComparer.Ordinal);
        foreach (var item in events)
        {
            switch (item)
            {
                case Damaged e:
                    hits++;
                    damage += e.Amount;
                    minHit = hits == 1 ? e.Amount : Math.Min(minHit, e.Amount);
                    maxHit = Math.Max(maxHit, e.Amount);
                    buckets[(int)Math.Min(Buckets - 1, BigInteger.Abs(e.Amount).GetBitLength())]++;
                    if (e.Health == 0 && !damaged.Contains(e.TargetId))
                    {
                        oneShots++; // derrotado pelo primeiro golpe recebido, ainda com a vida cheia
                    }

                    damaged.Add(e.TargetId);
                    break;
                case Defeated:
                    defeats++;
                    break;
                case Spent:
                    casts++;
                    break;
                case Healed e:
                    healed += e.Amount;
                    break;
                case Gained e:
                    experience += e.Amount;
                    break;
                case LeveledUp e:
                    levels++;
                    firstLevel ??= e.Tick;
                    break;
            }
        }

        var maxValue = (BigInteger)maxHit;
        byte[]? document = null;
        string? resultHash = null;
        var outcome = "rejected";
        if (error is null && rules is not null && state is not null)
        {
            try
            {
                foreach (var combatant in state.Combatants)
                {
                    var d = Battle.Derive(rules, combatant, "/entities");
                    maxValue = new[] { maxValue, d.MaxHealth, d.MaxEnergy, d.Attack, d.Defense, combatant.Experience, combatant.Level }.Max();
                }

                document = ResultCodecV2.Ok(rules, state, events);
                using var parsed = JsonDocument.Parse(document);
                resultHash = parsed.RootElement.GetProperty("sha256").GetString();
                var characters = state.Combatants.Any(c => c.Alive && c.Kind == Kind.Character);
                var creatures = state.Combatants.Any(c => c.Alive && c.Kind == Kind.Creature);
                outcome = characters && creatures ? "timeout" : characters ? "character" : "creature";
            }
            catch (RpgViolation violation)
            {
                (error, document, resultHash) = (ResultCodecV2.Code(violation.Error), null, null);
            }
        }
        else
        {
            error ??= "INVALID_DEFINITION";
        }

        var record = new RunRecord(variant.Index, run, seed, outcome, error, state?.Tick ?? 0, hits, damage, minHit, maxHit,
            defeats, oneShots, casts, healed, experience, levels, firstLevel, maxValue,
            Convert.ToHexStringLower(SHA256.HashData(ScenarioWriter.Commands(commands))), resultHash);
        return new RunTrace(record, scenario with { Commands = [.. commands] }, document, buckets);
    }
}

/// <summary>
/// Escrita canônica de um cenário <c>rea.scenario 0.2.0</c>: o replay de uma rodada é um cenário comum,
/// que o <c>Rea.Headless</c> executa quando as fórmulas estão no catálogo do Core.
/// </summary>
public static class ScenarioWriter
{
    public static byte[] Write(RpgScenario scenario, string formulas, string version)
    {
        ArgumentNullException.ThrowIfNull(scenario);
        return Json(writer =>
        {
            writer.WriteStartObject();
            writer.WriteString("contract", ScenarioCodec.Contract);
            writer.WriteString("version", ScenarioCodecV2.Version);
            writer.WriteBoolean("synthetic", true);
            writer.WriteNumber("seed", scenario.Seed);
            writer.WriteStartObject("world");
            writer.WriteNumber("width", scenario.World.Width);
            writer.WriteNumber("height", scenario.World.Height);
            writer.WriteEndObject();
            writer.WriteStartObject("rules");
            writer.WriteString("formulas", formulas);
            writer.WriteString("version", version);
            writer.WriteEndObject();
            writer.WriteStartArray("skills");
            foreach (var skill in scenario.Skills)
            {
                writer.WriteStartObject();
                writer.WriteString("id", skill.Id);
                writer.WriteString("kind", skill.Kind == SkillKind.Damage ? "damage" : "heal");
                writer.WriteNumber("power", skill.Power);
                writer.WriteNumber("cost", skill.Cost);
                writer.WriteNumber("range", skill.Range);
                writer.WriteEndObject();
            }

            writer.WriteEndArray();
            writer.WriteStartArray("items");
            foreach (var item in scenario.Items)
            {
                var e = item.Effects;
                writer.WriteStartObject();
                writer.WriteString("id", item.Id);
                writer.WriteString("slot", SlotName(item.Slot));
                writer.WriteNumber("level", item.RequiredLevel);
                writer.WriteStartObject("effects");
                foreach (var (name, value) in new[] { ("attack", e.Attack), ("defense", e.Defense), ("strength", e.Strength), ("vitality", e.Vitality),
                    ("agility", e.Agility), ("intellect", e.Intellect), ("health", e.Health), ("energy", e.Energy) })
                {
                    if (value != 0)
                    {
                        writer.WriteNumber(name, value);
                    }
                }

                writer.WriteEndObject();
                writer.WriteEndObject();
            }

            writer.WriteEndArray();
            writer.WriteStartArray("entities");
            foreach (var entity in scenario.Entities)
            {
                writer.WriteStartObject();
                writer.WriteString("id", entity.Id);
                writer.WriteString("kind", entity.Kind == Kind.Character ? "character" : "creature");
                writer.WriteNumber("x", entity.X);
                writer.WriteNumber("y", entity.Y);
                writer.WriteString("experience", Exact.Text(entity.Experience));
                writer.WriteStartObject("attributes");
                writer.WriteNumber("strength", entity.Attributes.Strength);
                writer.WriteNumber("vitality", entity.Attributes.Vitality);
                writer.WriteNumber("agility", entity.Attributes.Agility);
                writer.WriteNumber("intellect", entity.Attributes.Intellect);
                writer.WriteEndObject();
                Strings(writer, "skills", entity.Skills);
                Strings(writer, "inventory", entity.Inventory);
                if (entity.Kind == Kind.Creature)
                {
                    writer.WriteString("reward", Exact.Text(entity.Reward));
                }

                writer.WriteEndObject();
            }

            writer.WriteEndArray();
            writer.WritePropertyName("commands");
            CommandArray(writer, scenario.Commands);
            writer.WriteEndObject();
        });
    }

    /// <summary>Lista canônica de comandos (a mesma forma do cenário); o SHA-256 dela identifica a rodada.</summary>
    public static byte[] Commands(IReadOnlyList<RpgCommand> commands) => Json(writer => CommandArray(writer, commands));

    private static void CommandArray(Utf8JsonWriter writer, IReadOnlyList<RpgCommand> commands)
    {
        writer.WriteStartArray();
        foreach (var command in commands)
        {
            writer.WriteStartObject();
            switch (command)
            {
                case Walk c:
                    Head(writer, "move", c);
                    writer.WriteNumber("dx", c.Dx);
                    writer.WriteNumber("dy", c.Dy);
                    break;
                case Roam c:
                    Head(writer, "wander", c);
                    break;
                case SelectTarget c:
                    Head(writer, "target", c);
                    writer.WriteString("target", c.TargetId);
                    break;
                case SelectNearest c:
                    Head(writer, "target-nearest", c);
                    break;
                case Attack c:
                    Head(writer, "attack", c);
                    break;
                case Cast c:
                    Head(writer, "cast", c);
                    writer.WriteString("skill", c.SkillId);
                    break;
                case Equip c:
                    Head(writer, "equip", c);
                    writer.WriteString("item", c.ItemId);
                    break;
                case Unequip c:
                    Head(writer, "unequip", c);
                    writer.WriteString("slot", SlotName(c.Slot));
                    break;
                case UseItem c:
                    Head(writer, "use", c);
                    writer.WriteString("item", c.ItemId);
                    break;
                default:
                    throw new ArgumentException($"unsupported command {command.GetType().Name}", nameof(commands));
            }

            writer.WriteEndObject();
        }

        writer.WriteEndArray();
    }

    private static void Head(Utf8JsonWriter writer, string type, RpgCommand command)
    {
        writer.WriteString("type", type);
        writer.WriteString("entity", command.EntityId);
    }

    private static string SlotName(Slot slot) => slot switch
    {
        Slot.Weapon => "weapon",
        Slot.Armor => "armor",
        Slot.Accessory => "accessory",
        _ => "consumable",
    };

    private static void Strings(Utf8JsonWriter writer, string name, IReadOnlyList<string> values)
    {
        writer.WriteStartArray(name);
        foreach (var value in values)
        {
            writer.WriteStringValue(value);
        }

        writer.WriteEndArray();
    }

    internal static byte[] Json(Action<Utf8JsonWriter> write)
    {
        var buffer = new ArrayBufferWriter<byte>();
        using (var writer = new Utf8JsonWriter(buffer))
        {
            write(writer);
        }

        return buffer.WrittenSpan.ToArray();
    }
}
