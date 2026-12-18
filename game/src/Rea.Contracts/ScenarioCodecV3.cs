using System.Text.Json;
using Rea.Core;
using Rea.Core.Rpg;
using Rea.Core.Spatial;
using static Rea.Contracts.JsonRead;

namespace Rea.Contracts;

/// <summary>Pedido <c>advance</c> do <c>rea.client 0.3.0</c>: ticks a simular a partir de <see cref="From"/>.</summary>
public sealed record AdvanceRequest(long From, int Ticks, IReadOnlyList<TimedCommand> Commands);

/// <summary>
/// Leitura estrita e escrita de <c>contracts/scenario-0.3.schema.json</c> (LOTE-045-A, EXPERIMENTAL): espaço
/// contínuo em inteiros, ticks fixos e comandos com tick. Os contratos 0.1.0 e 0.2.0 não mudam.
/// </summary>
public static class ScenarioCodecV3
{
    public const string Version = "0.3.0";
    public const int MaxBytes = 4 * 1024 * 1024;

    /// <summary>15 minutos simulados. Uma sessão mais longa é dividida em segmentos (<see cref="SpatialSession"/>).</summary>
    public const int MaxTicks = 27_000;

    /// <summary>Cabe o pior caso de um segmento: uma mudança de direção por tick, mais as ações das criaturas.</summary>
    public const int MaxCommands = 32_768;

    public const int MaxAdvanceTicks = 8;
    public const int MaxAdvanceCommands = 32;

    public static SpatialScenario Parse(ReadOnlyMemory<byte> utf8)
    {
        if (utf8.Length > MaxBytes)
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

    /// <summary>Verdadeiro se o documento é JSON válido e declara a versão 0.3.0.</summary>
    public static bool Declares(ReadOnlyMemory<byte> utf8) => ScenarioCodecV2.Declares(utf8, Version, MaxBytes);

    /// <summary>Corpo de <c>{"op":"advance","from":T,"ticks":n,"commands":[{"at":k,...}]}</c>; <c>at</c> é relativo a <c>from</c>.</summary>
    public static AdvanceRequest ParseAdvance(JsonElement root)
    {
        Require(root, "", "op", "from", "ticks", "commands");
        var from = Integer(root.GetProperty("from"), "/from", 0, long.MaxValue - MaxAdvanceTicks);
        var ticks = (int)Integer(root.GetProperty("ticks"), "/ticks", 1, MaxAdvanceTicks);
        var commands = ListOf(root, "commands", "", 0, MaxAdvanceCommands, (item, path) => ReadCommand(item, path, "at", ticks - 1));
        for (var i = 1; i < commands.Count; i++)
        {
            if (commands[i].Tick < commands[i - 1].Tick)
            {
                throw Invalid($"/commands/{i}/at");
            }
        }

        return new AdvanceRequest(from, ticks, [.. commands.Select(c => c with { Tick = from + c.Tick })]);
    }

    private static SpatialScenario Read(JsonElement root)
    {
        Require(root, "", "contract", "version", "synthetic", "seed", "world", "rules", "simulation", "skills", "items", "entities", "ticks", "commands");
        Const(root, "version", Version);
        var simulation = root.GetProperty("simulation");
        Require(simulation, "/simulation", "tickRate", "unit", "recovery", "reach");
        Integer(simulation.GetProperty("tickRate"), "/simulation/tickRate", Motion.TickRate, Motion.TickRate);
        Integer(simulation.GetProperty("unit"), "/simulation/unit", Motion.Unit, Motion.Unit);
        var settings = new SimulationSettings(
            (int)Integer(simulation.GetProperty("recovery"), "/simulation/recovery", 0, Field.MaxRecovery),
            Integer(simulation.GetProperty("reach"), "/simulation/reach", 0, Field.MaxReach));

        var bodies = new List<BodySpec>();
        var combat = ScenarioCodecV2.ReadCatalog(root, (item, path) =>
        {
            var spec = ScenarioCodecV2.ReadEntity(item, path, Motion.Unit, "speed");
            bodies.Add(new BodySpec(
                Integer(item.GetProperty("x"), $"{path}/x", 0, Simulation.MaxWorldSide * Motion.Unit),
                Integer(item.GetProperty("y"), $"{path}/y", 0, Simulation.MaxWorldSide * Motion.Unit),
                Integer(item.GetProperty("speed"), $"{path}/speed", 0, Motion.MaxSpeed)));
            return spec;
        });

        return new SpatialScenario(
            combat,
            settings,
            bodies,
            Integer(root.GetProperty("ticks"), "/ticks", 0, MaxTicks),
            ListOf(root, "commands", "", 0, MaxCommands, (item, path) => ReadCommand(item, path, "tick", MaxTicks - 1)));
    }

    /// <summary>Um comando com seu tick em <paramref name="clock"/>. O passo de grade (<c>move</c>) não existe aqui.</summary>
    internal static TimedCommand ReadCommand(JsonElement item, string path, string clock, long last)
    {
        if (item.ValueKind != JsonValueKind.Object || !item.TryGetProperty("type", out var type) || type.ValueKind != JsonValueKind.String)
        {
            throw Invalid($"{path}/type");
        }

        RpgCommand command;
        switch (type.GetString())
        {
            case "steer":
                Require(item, path, clock, "type", "entity", "heading");
                command = new Steer(Id(item.GetProperty("entity"), $"{path}/entity"), (int)Integer(item.GetProperty("heading"), $"{path}/heading", 0, Motion.Headings - 1));
                break;
            case "stop":
                Require(item, path, clock, "type", "entity");
                command = new Stop(Id(item.GetProperty("entity"), $"{path}/entity"));
                break;
            case "move":
                throw Invalid($"{path}/type");
            default:
                command = ScenarioCodecV2.ReadCommand(item, path, clock);
                break;
        }

        return new TimedCommand(Integer(item.GetProperty(clock), $"{path}/{clock}", 0, last), command);
    }

    /// <summary>Escrita canônica de um comando: tick, tipo, entidade e o campo próprio.</summary>
    public static void WriteCommand(Utf8JsonWriter writer, TimedCommand timed)
    {
        ArgumentNullException.ThrowIfNull(writer);
        ArgumentNullException.ThrowIfNull(timed);
        writer.WriteStartObject();
        writer.WriteNumber("tick", timed.Tick);
        writer.WriteString("type", TypeOf(timed.Command));
        writer.WriteString("entity", timed.Command.EntityId);
        switch (timed.Command)
        {
            case Steer c:
                writer.WriteNumber("heading", c.Heading);
                break;
            case SelectTarget c:
                writer.WriteString("target", c.TargetId);
                break;
            case Cast c:
                writer.WriteString("skill", c.SkillId);
                break;
            case Equip c:
                writer.WriteString("item", c.ItemId);
                break;
            case UseItem c:
                writer.WriteString("item", c.ItemId);
                break;
            case Unequip c:
                writer.WriteString("slot", c.Slot.ToString().ToLowerInvariant());
                break;
        }

        writer.WriteEndObject();
    }

    public static string TypeOf(RpgCommand command) => command switch
    {
        Steer => "steer",
        Stop => "stop",
        Roam => "wander",
        SelectTarget => "target",
        SelectNearest => "target-nearest",
        Attack => "attack",
        Cast => "cast",
        Equip => "equip",
        Unequip => "unequip",
        UseItem => "use",
        _ => throw new ArgumentOutOfRangeException(nameof(command)),
    };
}
