using System.Buffers;
using System.Globalization;
using System.Numerics;
using System.Text;
using System.Text.Json;
using Rea.Core.Rpg;
using static Rea.Contracts.JsonRead;

namespace Rea.Contracts;

/// <summary>Save recusado. <see cref="Incompatible"/> separa "versão que não sei ler" de "conteúdo estragado".</summary>
public sealed class SaveFormatException(bool incompatible, string detail) : Exception(detail)
{
    public bool Incompatible { get; } = incompatible;
}

/// <summary>Uma simulação B2 em andamento: cenário original, estado atual e eventos já produzidos.</summary>
public sealed class Session
{
    private readonly byte[] _scenario;
    private readonly List<RpgEvent> _events;

    internal Session(byte[] scenario, RpgScenario parsed, Rules rules, BattleState state, List<RpgEvent> events)
    {
        (_scenario, Scenario, Rules, State, _events) = (scenario, parsed, rules, state, events);
    }

    public RpgScenario Scenario { get; }

    public Rules Rules { get; }

    public BattleState State { get; private set; }

    public IReadOnlyList<RpgEvent> Events => _events;

    public ReadOnlyMemory<byte> ScenarioDocument => _scenario;

    public int Remaining => Scenario.Commands.Count - (int)State.Tick;

    public static Session Start(ReadOnlyMemory<byte> scenario, IFormulaSet? formulas = null)
    {
        var parsed = ScenarioCodecV2.Parse(scenario);
        var (rules, state) = Battle.Start(parsed, formulas);
        // Só o objeto JSON é guardado: espaço em volta se perderia na releitura e mudaria o save regravado.
        using var document = JsonDocument.Parse(scenario, Options(8));
        var bytes = Encoding.UTF8.GetBytes(document.RootElement.GetRawText());
        return new Session(bytes, parsed, rules, state, []);
    }

    /// <summary>Executa até <paramref name="commands"/> comandos restantes. Cada comando é um tick.</summary>
    public Session Advance(int commands = int.MaxValue)
    {
        ArgumentOutOfRangeException.ThrowIfNegative(commands);
        for (var i = Math.Min(commands, Remaining); i > 0; i--)
        {
            var index = (int)State.Tick;
            var (state, produced) = Battle.Step(Rules, State, Scenario.Commands[index], index);
            State = state;
            _events.AddRange(produced);
        }

        return this;
    }

    /// <summary>Documento <c>rea.result 0.2.0</c> do estado atual.</summary>
    public byte[] Result() => ResultCodecV2.Ok(Rules, State, _events);
}

/// <summary>
/// Formato <c>rea.save 0.1.0</c> (<c>contracts/save-0.1.schema.json</c>), sem arquivo nem banco: quem
/// grava é a camada de persistência. Ler um save revalida o cenário e os invariantes do estado.
/// </summary>
public static class SaveCodec
{
    public const string Contract = "rea.save";
    public const string Version = "0.1.0";
    public const int MaxBytes = 8 * 1024 * 1024;

    /// <summary>XP e recompensas somadas podem passar dos 1.000 dígitos aceitos na entrada.</summary>
    private const int MaxDigits = 1100;

    public static byte[] Write(Session session)
    {
        ArgumentNullException.ThrowIfNull(session);
        var buffer = new ArrayBufferWriter<byte>();
        using (var writer = new Utf8JsonWriter(buffer))
        {
            writer.WriteStartObject();
            writer.WriteString("contract", Contract);
            writer.WriteString("version", Version);
            writer.WriteBoolean("synthetic", true);
            writer.WriteStartObject("formulas");
            writer.WriteString("formulas", session.Rules.Formulas.Id);
            writer.WriteString("version", session.Rules.Formulas.Version);
            writer.WriteString("status", session.Rules.Formulas.Status);
            writer.WriteEndObject();
            writer.WritePropertyName("scenario");
            writer.WriteRawValue(session.ScenarioDocument.Span);
            writer.WriteStartObject("state");
            writer.WriteNumber("tick", session.State.Tick);
            writer.WriteString("random", session.State.Random.ToString(CultureInfo.InvariantCulture));
            writer.WriteStartArray("entities");
            foreach (var combatant in session.State.Combatants)
            {
                ResultCodecV2.Entity(writer, combatant, Battle.Derive(session.Rules, combatant, "/entities"));
            }

            writer.WriteEndArray();
            writer.WriteEndObject();
            writer.WriteStartArray("events");
            foreach (var item in session.Events)
            {
                ResultCodecV2.Event(writer, item);
            }

            writer.WriteEndArray();
            writer.WriteEndObject();
        }

        return buffer.WrittenCount <= MaxBytes
            ? buffer.WrittenSpan.ToArray()
            : throw new SaveFormatException(false, "save exceeds the size limit");
    }

    /// <summary><paramref name="formulas"/> substitui o catálogo; o id e a versão precisam ser os gravados.</summary>
    public static Session Read(ReadOnlyMemory<byte> utf8, IFormulaSet? formulas = null)
    {
        if (utf8.Length > MaxBytes)
        {
            throw new SaveFormatException(false, "save exceeds the size limit");
        }

        try
        {
            using var document = JsonDocument.Parse(utf8, Options(16));
            return Read(document.RootElement, formulas);
        }
        catch (ContractViolation violation)
        {
            throw new SaveFormatException(false, $"invalid save: {violation.Code} at {violation.Path}");
        }
        catch (RpgViolation violation)
        {
            throw new SaveFormatException(false, $"invalid save: {violation.Error} at {violation.Path}");
        }
        catch (Exception error) when (error is JsonException or InvalidOperationException or KeyNotFoundException)
        {
            throw new SaveFormatException(false, $"unreadable save: {error.GetType().Name}");
        }
    }

    private static Session Read(JsonElement root, IFormulaSet? formulas)
    {
        // A versão é lida antes de qualquer outra regra: um save futuro é "incompatível", não "corrompido".
        if (root.ValueKind != JsonValueKind.Object || !root.TryGetProperty("contract", out var contract)
            || contract.ValueKind != JsonValueKind.String || !contract.ValueEquals(Contract))
        {
            throw new SaveFormatException(false, "not a rea.save document");
        }

        var version = root.GetProperty("version").GetString();
        if (version != Version)
        {
            throw new SaveFormatException(true, $"save format {version} is not supported (expected {Version})");
        }

        Require(root, "", "contract", "version", "synthetic", "formulas", "scenario", "state", "events");
        Check(root.GetProperty("synthetic").ValueKind == JsonValueKind.True, "synthetic");
        var used = root.GetProperty("formulas");
        Require(used, "/formulas", "formulas", "version", "status");
        var reference = new FormulaRef(used.GetProperty("formulas").GetString()!, used.GetProperty("version").GetString()!);
        if (formulas is null && FormulaCatalog.Find(reference) is null)
        {
            throw new SaveFormatException(true, $"formula set {reference.Id} {reference.Version} is not available");
        }

        Check(formulas is null || (formulas.Id == reference.Id && formulas.Version == reference.Version), "formulas");
        var scenario = Encoding.UTF8.GetBytes(root.GetProperty("scenario").GetRawText());
        var session = Session.Start(scenario, formulas);
        Check(session.Scenario.Formulas == reference, "formulas differ from the scenario");

        var saved = root.GetProperty("state");
        Require(saved, "/state", "tick", "random", "entities");
        var tick = Integer(saved.GetProperty("tick"), "/state/tick", 0, session.Scenario.Commands.Count);
        Check(ulong.TryParse(saved.GetProperty("random").GetString(), NumberStyles.None, CultureInfo.InvariantCulture, out var random), "random");

        var initial = session.State.Combatants;
        var entities = saved.GetProperty("entities");
        Check(entities.GetArrayLength() == initial.Count, "entity count");
        var ids = initial.Select(c => c.Id).ToHashSet(StringComparer.Ordinal);
        var combatants = new List<Combatant>(initial.Count);
        for (var i = 0; i < initial.Count; i++)
        {
            combatants.Add(ReadEntity(session.Rules, initial[i], ids, entities[i], $"/state/entities/{i}"));
        }

        var events = new List<RpgEvent>();
        long last = 0;
        foreach (var item in root.GetProperty("events").EnumerateArray())
        {
            var parsed = ReadEvent(item);
            Check(parsed.Tick >= Math.Max(last, 1) && parsed.Tick <= tick && ids.Contains(parsed.EntityId), "event order");
            last = parsed.Tick;
            events.Add(parsed);
        }

        return new Session(scenario, session.Scenario, session.Rules, new BattleState(tick, random, combatants), events);
    }

    /// <summary><paramref name="place"/> são os campos de posição do espaço contínuo (0.2.0), lidos por quem chama; nulo é a grade.</summary>
    internal static Combatant ReadEntity(Rules rules, Combatant initial, HashSet<string> ids, JsonElement item, string path, string[]? place = null)
    {
        Require(item, path, ["id", "kind", .. place ?? ["x", "y"], "alive", "level", "experience", "reward", "health", "maxHealth", "energy",
            "maxEnergy", "attack", "defense", "base", "attributes", "target", .. rules.Wares is null ? new[] { "equipment" } : [], "inventory", "skills"]);

        // Identidade, atributos base, habilidades e recompensa nunca mudam durante a simulação.
        Check(Id(item.GetProperty("id"), $"{path}/id") == initial.Id, "entity id");
        Check(item.GetProperty("kind").GetString() == (initial.Kind == Kind.Character ? "character" : "creature"), "kind");
        Check(ReadAttributes(item, "base", path) == initial.Base, "base attributes");
        Check(Strings(item, "skills", path, Battle.MaxKnownSkills).SequenceEqual(initial.Skills), "skills");
        Check(Big(item, "reward", path) == initial.Reward, "reward");

        var experience = Big(item, "experience", path);
        var level = Big(item, "level", path);
        Check(experience >= initial.Experience && level == rules.Formulas.LevelFor(experience), "level does not match experience");

        // No 0.8.0 (LOTE-048-A) as instâncias já vieram lidas em initial, por quem chama.
        var (equipment, inventory) = (initial.Equipment, initial.Inventory);
        if (rules.Wares is null)
        {
            var worn = item.GetProperty("equipment");
            Require(worn, $"{path}/equipment", "weapon", "armor", "accessory");
            inventory = Strings(item, "inventory", path, Battle.MaxInventory);
            Check(inventory.All(rules.Items.ContainsKey), "unknown item");
            equipment = new Equipment(
                Worn(rules, worn, "weapon", Slot.Weapon),
                Worn(rules, worn, "armor", Slot.Armor),
                Worn(rules, worn, "accessory", Slot.Accessory));
        }

        var target = Optional(item.GetProperty("target"));
        Check(target is null || (ids.Contains(target) && target != initial.Id), "target");

        var combatant = initial with
        {
            X = place is null ? (int)Integer(item.GetProperty("x"), $"{path}/x", 0, rules.World.Width - 1) : 0,
            Y = place is null ? (int)Integer(item.GetProperty("y"), $"{path}/y", 0, rules.World.Height - 1) : 0,
            Experience = experience,
            Level = level,
            Target = target,
            Equipment = equipment,
            Inventory = inventory,
        };

        var derived = Battle.Derive(rules, combatant, path);
        long Value(string name, long maximum) => Integer(item.GetProperty(name), $"{path}/{name}", 0, maximum);
        combatant = combatant with { Health = Value("health", derived.MaxHealth), Energy = Value("energy", derived.MaxEnergy) };
        Check(Value("maxHealth", long.MaxValue) == derived.MaxHealth && Value("maxEnergy", long.MaxValue) == derived.MaxEnergy
            && Value("attack", long.MaxValue) == derived.Attack && Value("defense", long.MaxValue) == derived.Defense
            && ReadAttributes(item, "attributes", path) == derived.Attributes, "derived values differ from the formulas");
        Check(item.GetProperty("alive").GetBoolean() == combatant.Alive, "alive flag");
        return combatant;
    }

    private static RpgEvent ReadEvent(JsonElement e)
    {
        const string path = "/events";
        var type = e.GetProperty("type").GetString();
        var tick = Integer(e.GetProperty("tick"), path, 1, Battle.MaxCommands);
        var entity = Id(e.GetProperty("entity"), path);
        string Name(string name) => Id(e.GetProperty(name), path);
        long Number(string name) => Integer(e.GetProperty(name), path, 0, long.MaxValue);
        void Fields(params string[] names) => Require(e, path, [.. names, "tick", "type", "entity"]);

        switch (type)
        {
            case "moved":
                Fields("x", "y");
                return new Walked(tick, entity, (int)Number("x"), (int)Number("y"));
            case "targeted":
                Fields("target");
                return new Targeted(tick, entity, Name("target"));
            case "damaged":
                Fields("target", "skill", "amount", "health");
                return new Damaged(tick, entity, Name("target"), Optional(e.GetProperty("skill")), Number("amount"), Number("health"));
            case "healed":
                Fields("skill", "amount", "health");
                return new Healed(tick, entity, Optional(e.GetProperty("skill")), Number("amount"), Number("health"));
            case "spent":
                Fields("skill", "cost", "energy");
                return new Spent(tick, entity, Name("skill"), Number("cost"), Number("energy"));
            case "defeated":
                Fields("by");
                return new Defeated(tick, entity, Name("by"));
            case "gained":
                Fields("amount", "total");
                return new Gained(tick, entity, Big(e, "amount", path), Big(e, "total", path));
            case "leveled":
                Fields("level");
                return new LeveledUp(tick, entity, Big(e, "level", path));
            case "equipped":
                Fields("item", "slot");
                return new Equipped(tick, entity, Name("item"), ReadSlot(e));
            case "unequipped":
                Fields("item", "slot");
                return new Unequipped(tick, entity, Name("item"), ReadSlot(e));
            case "used":
                Fields("item", "health", "energy");
                return new Used(tick, entity, Name("item"), Number("health"), Number("energy"));
            default:
                throw new SaveFormatException(false, "unknown event type");
        }
    }

    private static Slot ReadSlot(JsonElement e) => OneOf(e.GetProperty("slot"), "/events", "weapon", "armor", "accessory") switch
    {
        "weapon" => Slot.Weapon,
        "armor" => Slot.Armor,
        _ => Slot.Accessory,
    };

    private static string? Worn(Rules rules, JsonElement equipment, string name, Slot slot)
    {
        var id = Optional(equipment.GetProperty(name));
        Check(id is null || (rules.Items.TryGetValue(id, out var item) && item.Slot == slot), "equipment");
        return id;
    }

    private static Attributes ReadAttributes(JsonElement owner, string name, string path)
    {
        var a = owner.GetProperty(name);
        Require(a, $"{path}/{name}", "strength", "vitality", "agility", "intellect");
        long Value(string field) => Integer(a.GetProperty(field), $"{path}/{name}/{field}", 0, long.MaxValue);
        return new Attributes(Value("strength"), Value("vitality"), Value("agility"), Value("intellect"));
    }

    private static BigInteger Big(JsonElement owner, string name, string path) =>
        Natural(owner.GetProperty(name), $"{path}/{name}", MaxDigits);

    private static List<string> Strings(JsonElement owner, string name, string path, int maximum) =>
        ListOf(owner, name, path, 0, maximum, Id);

    private static string? Optional(JsonElement value) => value.ValueKind == JsonValueKind.Null ? null : Id(value, "/");

    private static void Check(bool condition, string what)
    {
        if (!condition)
        {
            throw new SaveFormatException(false, $"inconsistent save: {what}");
        }
    }
}
