using System.Text.Json;
using Rea.Core;

namespace Rea.Contracts;

/// <summary>
/// Leitura estrita de <c>contracts/scenario-0.1.schema.json</c> com o System.Text.Json nativo.
/// A paridade com o schema é verificada por um validador independente (tools/validate_contracts.py).
/// </summary>
public static class ScenarioCodec
{
    public const string Contract = "rea.scenario";
    public const string Version = "0.1.0";
    public const int MaxBytes = 1024 * 1024;

    private static readonly JsonDocumentOptions Strict = JsonRead.Options(8);

    public static Scenario Parse(ReadOnlyMemory<byte> utf8)
    {
        if (utf8.Length > MaxBytes)
        {
            throw new ContractViolation(ContractViolation.TooLarge, "");
        }

        try
        {
            using var document = JsonDocument.Parse(utf8, Strict);
            return Read(document.RootElement);
        }
        catch (Exception error) when (error is JsonException or InvalidOperationException)
        {
            // InvalidOperationException: texto com UTF-8 ou par substituto inválido.
            throw new ContractViolation(ContractViolation.MalformedJson, "");
        }
    }

    private static Scenario Read(JsonElement root)
    {
        Require(root, "", "contract", "version", "synthetic", "seed", "world", "entities", "commands");
        Const(root, "contract", Contract);
        Const(root, "version", Version);
        if (root.GetProperty("synthetic").ValueKind != JsonValueKind.True)
        {
            throw Invalid("/synthetic");
        }

        var seed = Integer(root.GetProperty("seed"), "/seed", 0, long.MaxValue);

        var world = root.GetProperty("world");
        Require(world, "/world", "width", "height");

        return new Scenario(
            seed,
            new World(
                (int)Integer(world.GetProperty("width"), "/world/width", 1, Simulation.MaxWorldSide),
                (int)Integer(world.GetProperty("height"), "/world/height", 1, Simulation.MaxWorldSide)),
            Array(root, "entities", 1, Simulation.MaxEntities, ReadEntity),
            Array(root, "commands", 0, Simulation.MaxCommands, ReadCommand));
    }

    private static Entity ReadEntity(JsonElement item, string path)
    {
        Require(item, path, "id", "x", "y");
        return new Entity(
            Id(item.GetProperty("id"), $"{path}/id"),
            (int)Integer(item.GetProperty("x"), $"{path}/x", 0, Simulation.MaxWorldSide - 1),
            (int)Integer(item.GetProperty("y"), $"{path}/y", 0, Simulation.MaxWorldSide - 1));
    }

    private static Command ReadCommand(JsonElement item, string path)
    {
        if (item.ValueKind != JsonValueKind.Object || !item.TryGetProperty("type", out var type) || type.ValueKind != JsonValueKind.String)
        {
            throw Invalid($"{path}/type");
        }

        switch (type.GetString())
        {
            case "move":
                Require(item, path, "type", "entity", "dx", "dy");
                return new Move(
                    Id(item.GetProperty("entity"), $"{path}/entity"),
                    (int)Integer(item.GetProperty("dx"), $"{path}/dx", -1, 1),
                    (int)Integer(item.GetProperty("dy"), $"{path}/dy", -1, 1));
            case "wander":
                Require(item, path, "type", "entity");
                return new Wander(Id(item.GetProperty("entity"), $"{path}/entity"));
            default:
                throw Invalid($"{path}/type");
        }
    }

    private static void Require(JsonElement element, string path, params string[] names) => JsonRead.Require(element, path, names);

    private static void Const(JsonElement root, string name, string expected) => JsonRead.Const(root, name, expected);

    private static long Integer(JsonElement value, string path, long minimum, long maximum) => JsonRead.Integer(value, path, minimum, maximum);

    private static string Id(JsonElement value, string path) => JsonRead.Id(value, path);

    private static List<T> Array<T>(JsonElement root, string name, int minimum, int maximum, Func<JsonElement, string, T> read) =>
        JsonRead.ListOf(root, name, "", minimum, maximum, read);

    private static ContractViolation Invalid(string path) => JsonRead.Invalid(path);
}
