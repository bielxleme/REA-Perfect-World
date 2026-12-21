using System.Numerics;
using System.Text.Json;
using Rea.Core;
using Rea.Core.Rpg;
using static Rea.Contracts.JsonRead;

namespace Rea.Contracts;

/// <summary>
/// Leitura estrita de <c>contracts/scenario-0.2.schema.json</c> (B2, EXPERIMENTAL). O contrato 0.1.0
/// continua lido por <see cref="ScenarioCodec"/>; a escolha é feita pelo campo <c>version</c>.
/// </summary>
public static class ScenarioCodecV2
{
    public const string Version = "0.2.0";

    private static readonly string[] EffectNames = ["attack", "defense", "strength", "vitality", "agility", "intellect", "health", "energy"];
    private static readonly string[] AttributeNames = ["strength", "vitality", "agility", "intellect"];

    public static RpgScenario Parse(ReadOnlyMemory<byte> utf8)
    {
        if (utf8.Length > ScenarioCodec.MaxBytes)
        {
            throw new ContractViolation(ContractViolation.TooLarge, "");
        }

        try
        {
            using var document = JsonDocument.Parse(utf8, Options(8));
            return Read(document.RootElement);
        }
        catch (Exception error) when (error is JsonException or InvalidOperationException)
        {
            throw new ContractViolation(ContractViolation.MalformedJson, "");
        }
    }

    /// <summary>Verdadeiro se o documento é JSON válido e declara a versão 0.2.0.</summary>
    public static bool Declares(ReadOnlyMemory<byte> utf8) => Declares(utf8, Version, ScenarioCodec.MaxBytes);

    /// <param name="depth">8 em todas as versões; 12 só no cenário 0.12.0 (LOTE-049-A), cujo bloco lore aninha diálogos.</param>
    internal static bool Declares(ReadOnlyMemory<byte> utf8, string expected, int maxBytes, int depth = 8)
    {
        if (utf8.Length > maxBytes)
        {
            return false;
        }

        try
        {
            using var document = JsonDocument.Parse(utf8, Options(depth));
            var root = document.RootElement;
            return root.ValueKind == JsonValueKind.Object
                && root.TryGetProperty("version", out var version)
                && version.ValueKind == JsonValueKind.String
                && version.ValueEquals(expected);
        }
        catch (Exception error) when (error is JsonException or InvalidOperationException)
        {
            return false;
        }
    }

    private static RpgScenario Read(JsonElement root)
    {
        Require(root, "", "contract", "version", "synthetic", "seed", "world", "rules", "skills", "items", "entities", "commands");
        Const(root, "version", Version);
        return ReadCatalog(root, (item, path) => ReadEntity(item, path, 1)) with
        {
            Commands = ListOf(root, "commands", "", 0, Battle.MaxCommands, (item, path) => ReadCommand(item, path)),
        };
    }

    /// <summary>A parte comum às versões 0.2.0 e 0.3.0: tudo menos a versão e os comandos.</summary>
    internal static RpgScenario ReadCatalog(JsonElement root, Func<JsonElement, string, CombatantSpec> readEntity, bool plainItems = true)
    {
        Const(root, "contract", ScenarioCodec.Contract);
        if (root.GetProperty("synthetic").ValueKind != JsonValueKind.True)
        {
            throw Invalid("/synthetic");
        }

        var seed = Integer(root.GetProperty("seed"), "/seed", 0, long.MaxValue);
        var world = root.GetProperty("world");
        Require(world, "/world", "width", "height");
        var rules = root.GetProperty("rules");
        Require(rules, "/rules", "formulas", "version");

        return new RpgScenario(
            seed,
            new World(
                (int)Integer(world.GetProperty("width"), "/world/width", 1, Simulation.MaxWorldSide),
                (int)Integer(world.GetProperty("height"), "/world/height", 1, Simulation.MaxWorldSide)),
            new FormulaRef(
                Name(rules.GetProperty("formulas"), "/rules/formulas"),
                SemVer(rules.GetProperty("version"), "/rules/version")),
            ListOf(root, "skills", "", 0, Battle.MaxSkills, ReadSkill),
            plainItems ? ListOf(root, "items", "", 0, Battle.MaxItems, ReadItem) : [],
            ListOf(root, "entities", "", 1, Battle.MaxEntities, readEntity),
            []);
    }

    private static SkillDefinition ReadSkill(JsonElement item, string path)
    {
        Require(item, path, "id", "kind", "power", "cost", "range");
        return new SkillDefinition(
            Id(item.GetProperty("id"), $"{path}/id"),
            OneOf(item.GetProperty("kind"), $"{path}/kind", "damage", "heal") == "damage" ? SkillKind.Damage : SkillKind.Heal,
            Integer(item.GetProperty("power"), $"{path}/power", 1, Battle.MaxPower),
            Integer(item.GetProperty("cost"), $"{path}/cost", 0, long.MaxValue),
            (int)Integer(item.GetProperty("range"), $"{path}/range", 0, Battle.MaxRange));
    }

    private static ItemDefinition ReadItem(JsonElement item, string path)
    {
        Require(item, path, "id", "slot", "level", "effects");
        var effects = item.GetProperty("effects");
        Allow(effects, $"{path}/effects", [], EffectNames);
        long Effect(string name) =>
            effects.TryGetProperty(name, out var value) ? Integer(value, $"{path}/effects/{name}", 0, long.MaxValue) : 0;

        return new ItemDefinition(
            Id(item.GetProperty("id"), $"{path}/id"),
            ToSlot(OneOf(item.GetProperty("slot"), $"{path}/slot", "weapon", "armor", "accessory", "consumable")),
            Integer(item.GetProperty("level"), $"{path}/level", 1, long.MaxValue),
            new ItemEffects(Effect("attack"), Effect("defense"), Effect("strength"), Effect("vitality"),
                Effect("agility"), Effect("intellect"), Effect("health"), Effect("energy")));
    }

    /// <summary>
    /// <paramref name="unit"/> é quantas unidades tem uma célula (1 na grade); as coordenadas viram células.
    /// <paramref name="extra"/> são campos próprios de outra versão, lidos por quem chama. Sem <paramref name="plainItems"/>
    /// (0.8.0), o inventário também é lido por quem chama.
    /// </summary>
    internal static CombatantSpec ReadEntity(JsonElement item, string path, long unit, string[]? extra = null, bool plainItems = true)
    {
        extra ??= [];
        if (item.ValueKind != JsonValueKind.Object || !item.TryGetProperty("kind", out var kindValue))
        {
            throw Invalid($"{path}/kind");
        }

        var kind = OneOf(kindValue, $"{path}/kind", "character", "creature") == "character" ? Kind.Character : Kind.Creature;
        if (kind == Kind.Character)
        {
            Require(item, path, ["id", "kind", "x", "y", "experience", "attributes", "skills", "inventory", .. extra]);
        }
        else
        {
            Require(item, path, ["id", "kind", "x", "y", "experience", "attributes", "skills", "inventory", "reward", .. extra]);
        }

        var attributes = item.GetProperty("attributes");
        Require(attributes, $"{path}/attributes", AttributeNames);
        long Attribute(string name) => Integer(attributes.GetProperty(name), $"{path}/attributes/{name}", 0, long.MaxValue);

        return new CombatantSpec(
            Id(item.GetProperty("id"), $"{path}/id"),
            kind,
            (int)(Integer(item.GetProperty("x"), $"{path}/x", 0, (Simulation.MaxWorldSide * unit) - 1) / unit),
            (int)(Integer(item.GetProperty("y"), $"{path}/y", 0, (Simulation.MaxWorldSide * unit) - 1) / unit),
            Natural(item.GetProperty("experience"), $"{path}/experience"),
            new Attributes(Attribute("strength"), Attribute("vitality"), Attribute("agility"), Attribute("intellect")),
            ListOf(item, "skills", path, 0, Battle.MaxKnownSkills, Id),
            plainItems ? ListOf(item, "inventory", path, 0, Battle.MaxInventory, Id) : [],
            kind == Kind.Creature ? Natural(item.GetProperty("reward"), $"{path}/reward") : BigInteger.Zero);
    }

    /// <summary>Um comando avulso no formato de <c>commands[]</c> (cliente interativo, LOTE-041).</summary>
    public static RpgCommand ParseCommand(JsonElement command) => ReadCommand(command, "/command");

    /// <summary><paramref name="clock"/> é o campo de tick da versão 0.3.0, lido por quem chama.</summary>
    internal static RpgCommand ReadCommand(JsonElement item, string path, string? clock = null)
    {
        if (item.ValueKind != JsonValueKind.Object || !item.TryGetProperty("type", out var type) || type.ValueKind != JsonValueKind.String)
        {
            throw Invalid($"{path}/type");
        }

        string[] time = clock is null ? [] : [clock];
        string Entity() => Id(item.GetProperty("entity"), $"{path}/entity");
        switch (type.GetString())
        {
            case "move":
                Require(item, path, [.. time, "type", "entity", "dx", "dy"]);
                return new Walk(Entity(), (int)Integer(item.GetProperty("dx"), $"{path}/dx", -1, 1), (int)Integer(item.GetProperty("dy"), $"{path}/dy", -1, 1));
            case "wander":
                Require(item, path, [.. time, "type", "entity"]);
                return new Roam(Entity());
            case "target":
                Require(item, path, [.. time, "type", "entity", "target"]);
                return new SelectTarget(Entity(), Id(item.GetProperty("target"), $"{path}/target"));
            case "target-nearest":
                Require(item, path, [.. time, "type", "entity"]);
                return new SelectNearest(Entity());
            case "attack":
                Require(item, path, [.. time, "type", "entity"]);
                return new Attack(Entity());
            case "cast":
                Require(item, path, [.. time, "type", "entity", "skill"]);
                return new Cast(Entity(), Id(item.GetProperty("skill"), $"{path}/skill"));
            case "equip":
                Require(item, path, [.. time, "type", "entity", "item"]);
                return new Equip(Entity(), Id(item.GetProperty("item"), $"{path}/item"));
            case "unequip":
                Require(item, path, [.. time, "type", "entity", "slot"]);
                return new Unequip(Entity(), ToSlot(OneOf(item.GetProperty("slot"), $"{path}/slot", "weapon", "armor", "accessory")));
            case "use":
                Require(item, path, [.. time, "type", "entity", "item"]);
                return new UseItem(Entity(), Id(item.GetProperty("item"), $"{path}/item"));
            default:
                throw Invalid($"{path}/type");
        }
    }

    private static Slot ToSlot(string name) => name switch
    {
        "weapon" => Slot.Weapon,
        "armor" => Slot.Armor,
        "accessory" => Slot.Accessory,
        _ => Slot.Consumable,
    };

    /// <summary>Id de conjunto de fórmulas: <c>^[a-z][a-z0-9.-]{0,63}$</c>.</summary>
    private static string Name(JsonElement value, string path)
    {
        var text = value.ValueKind == JsonValueKind.String ? value.GetString()! : "";
        var valid = text.Length is >= 1 and <= 64
            && char.IsAsciiLetterLower(text[0])
            && text.All(c => char.IsAsciiLetterLower(c) || char.IsAsciiDigit(c) || c is '-' or '.');
        return valid ? text : throw Invalid(path);
    }

    /// <summary><c>MAJOR.MINOR.PATCH</c>, cada parte "0" ou sem zero à esquerda, até 6 dígitos.</summary>
    private static string SemVer(JsonElement value, string path)
    {
        var text = value.ValueKind == JsonValueKind.String ? value.GetString()! : "";
        var parts = text.Split('.');
        var valid = parts.Length == 3 && parts.All(p => p.Length is >= 1 and <= 6 && p.All(char.IsAsciiDigit) && (p.Length == 1 || p[0] != '0'));
        return valid ? text : throw Invalid(path);
    }
}
