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

    /// <summary>LOTE-045-B (EXPERIMENTAL): o 0.3.0 mais <c>terrain</c>, <c>physics</c> e o comando <c>jump</c>.</summary>
    public const string VersionPhysics = "0.4.0";

    /// <summary>LOTE-046-C (EXPERIMENTAL): o 0.4.0 mais o bloco opcional <c>behavior</c> de cada criatura.</summary>
    public const string VersionBehaviour = "0.5.0";

    /// <summary>LOTE-047-A (EXPERIMENTAL): o 0.5.0 mais o catálogo <c>attacks</c>, os ataques de cada entidade e <c>cancel</c>.</summary>
    public const string VersionCombat = "0.6.0";
    public const int MaxSurfaces = 256;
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

    /// <summary>Verdadeiro se o documento é JSON válido e declara a versão 0.3.0, 0.4.0, 0.5.0 ou 0.6.0.</summary>
    public static bool Declares(ReadOnlyMemory<byte> utf8) =>
        ScenarioCodecV2.Declares(utf8, Version, MaxBytes) || ScenarioCodecV2.Declares(utf8, VersionPhysics, MaxBytes)
        || ScenarioCodecV2.Declares(utf8, VersionBehaviour, MaxBytes) || ScenarioCodecV2.Declares(utf8, VersionCombat, MaxBytes);

    /// <summary>Corpo de <c>{"op":"advance","from":T,"ticks":n,"commands":[{"at":k,...}]}</c>; <c>at</c> é relativo a <c>from</c>.</summary>
    public static AdvanceRequest ParseAdvance(JsonElement root, bool physics = false, bool combat = false)
    {
        Require(root, "", "op", "from", "ticks", "commands");
        var from = Integer(root.GetProperty("from"), "/from", 0, long.MaxValue - MaxAdvanceTicks);
        var ticks = (int)Integer(root.GetProperty("ticks"), "/ticks", 1, MaxAdvanceTicks);
        var commands = ListOf(root, "commands", "", 0, MaxAdvanceCommands, (item, path) => ReadCommand(item, path, "at", ticks - 1, physics, combat));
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
        var named = root.TryGetProperty("version", out var declared) && declared.ValueKind == JsonValueKind.String ? declared.GetString() : null;
        var fighting = named == VersionCombat;
        var behaving = fighting || named == VersionBehaviour;
        var physics = behaving || named == VersionPhysics;
        Require(root, "", ["contract", "version", "synthetic", "seed", "world", "rules", "simulation", "skills", "items", "entities", "ticks", "commands",
            .. physics ? new[] { "terrain", "physics" } : [], .. fighting ? new[] { "attacks" } : []]);
        Const(root, "version", fighting ? VersionCombat : behaving ? VersionBehaviour : physics ? VersionPhysics : Version);
        var simulation = root.GetProperty("simulation");
        Require(simulation, "/simulation", "tickRate", "unit", "recovery", "reach");
        Integer(simulation.GetProperty("tickRate"), "/simulation/tickRate", Motion.TickRate, Motion.TickRate);
        Integer(simulation.GetProperty("unit"), "/simulation/unit", Motion.Unit, Motion.Unit);
        var settings = new SimulationSettings(
            (int)Integer(simulation.GetProperty("recovery"), "/simulation/recovery", 0, Field.MaxRecovery),
            Integer(simulation.GetProperty("reach"), "/simulation/reach", 0, Field.MaxReach));

        var bodies = new List<BodySpec>();
        var behaviours = new List<Behaviour?>();
        var attacks = fighting ? ListOf(root, "attacks", "", 1, Combat.MaxProfiles, ReadAttack) : null;
        var armed = new List<IReadOnlyList<string>>();
        var combat = ScenarioCodecV2.ReadCatalog(root, (item, path) =>
        {
            var declares = behaving && item.ValueKind == JsonValueKind.Object && item.TryGetProperty("behavior", out _);
            var spec = ScenarioCodecV2.ReadEntity(item, path, Motion.Unit, ["speed", .. declares ? new[] { "behavior" } : [], .. fighting ? new[] { "attacks" } : []]);
            if (fighting)
            {
                armed.Add(ListOf(item, "attacks", path, 1, Combat.MaxKnown, Id));
            }

            behaviours.Add(declares ? ReadBehaviour(item.GetProperty("behavior"), $"{path}/behavior", spec.Kind) : null);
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
            ListOf(root, "commands", "", 0, MaxCommands, (item, path) => ReadCommand(item, path, "tick", MaxTicks - 1, physics, fighting)),
            physics ? ReadTerrain(root.GetProperty("terrain"), combat.World) : null,
            physics ? ReadPhysics(root.GetProperty("physics")) : null,
            behaving ? behaviours : null,
            attacks,
            fighting ? armed : null);
    }

    /// <summary>Perfil EXPERIMENTAL de ataque (LOTE-047-A): fases e intervalo em ticks, alcance em unidades.</summary>
    private static AttackProfile ReadAttack(JsonElement item, string path)
    {
        Require(item, path, "id", "style", "windup", "recovery", "interval", "range");
        long Value(string name, long minimum, long maximum) => Integer(item.GetProperty(name), $"{path}/{name}", minimum, maximum);
        var profile = new AttackProfile(
            Id(item.GetProperty("id"), $"{path}/id"),
            OneOf(item.GetProperty("style"), $"{path}/style", "melee", "ranged") == "melee" ? Style.Melee : Style.Ranged,
            (int)Value("windup", 1, Combat.MaxPhase),
            (int)Value("recovery", 1, Combat.MaxPhase),
            (int)Value("interval", 2, Combat.MaxInterval),
            Value("range", Combat.MinRange, Combat.MaxRange));
        return Combat.Valid(profile) ? profile : throw Invalid($"{path}/interval");
    }

    /// <summary>Configuração EXPERIMENTAL de uma criatura (LOTE-046-C); só criaturas a têm.</summary>
    private static Behaviour ReadBehaviour(JsonElement item, string path, Kind kind)
    {
        if (kind != Kind.Creature)
        {
            throw Invalid(path);
        }

        Require(item, path, "profile", "perception", "attackRange", "patrol", "leash", "respawn");
        long Value(string name, long minimum, long maximum) => Integer(item.GetProperty(name), $"{path}/{name}", minimum, maximum);
        var profile = OneOf(item.GetProperty("profile"), $"{path}/profile", "passive", "reactive", "aggressive");
        var behaviour = new Behaviour(
            profile == "passive" ? Temper.Passive : profile == "reactive" ? Temper.Reactive : Temper.Aggressive,
            Value("perception", 0, Behaviours.MaxPerception),
            Value("attackRange", Behaviours.MinAttackRange, Behaviours.MaxAttackRange),
            Value("patrol", 0, Behaviours.MaxLeash),
            Value("leash", 0, Behaviours.MaxLeash),
            Value("respawn", 0, Behaviours.MaxRespawn));
        return behaviour.Patrol <= behaviour.Leash ? behaviour : throw Invalid($"{path}/patrol");
    }

    /// <summary>Geometria versionada do terreno (<c>rea.terrain 0.1.0</c>, EXPERIMENTAL), sem nada de apresentação.</summary>
    private static Terrain ReadTerrain(JsonElement item, World world)
    {
        Require(item, "/terrain", "id", "version", "base", "surfaces");
        Const(item, "version", "0.1.0");
        var surfaces = ListOf(item, "surfaces", "/terrain", 0, MaxSurfaces, (surface, path) =>
        {
            Require(surface, path, "x0", "y0", "x1", "y1", "axis", "h0", "h1");
            long Side(string name, long limit) => Integer(surface.GetProperty(name), $"{path}/{name}", 0, limit * Motion.Unit);
            long Height(string name) => Integer(surface.GetProperty(name), $"{path}/{name}", -Ground.MaxHeight, Ground.MaxHeight);
            var slope = Array.IndexOf(new[] { "none", "x", "y" }, OneOf(surface.GetProperty("axis"), $"{path}/axis", "none", "x", "y"));
            var read = new Surface(Side("x0", world.Width), Side("y0", world.Height), Side("x1", world.Width), Side("y1", world.Height), slope, Height("h0"), Height("h1"));
            return read.X0 < read.X1 && read.Y0 < read.Y1 && (slope != 0 || read.H0 == read.H1) ? read : throw Invalid(path);
        });
        return new Terrain(
            Id(item.GetProperty("id"), "/terrain/id"),
            "0.1.0",
            Integer(item.GetProperty("base"), "/terrain/base", -Ground.MaxHeight, Ground.MaxHeight),
            surfaces);
    }

    private static Physics ReadPhysics(JsonElement item)
    {
        Require(item, "/physics", "gravity", "jumpSpeed", "maxFall", "stepUp", "stepDown", "radius", "maxGradient");
        long Value(string name, long minimum, long maximum) => Integer(item.GetProperty(name), $"/physics/{name}", minimum, maximum);
        var physics = new Physics(
            Value("gravity", 1, Motion.Unit),
            Value("jumpSpeed", 0, 2 * Motion.Unit),
            Value("maxFall", 1, 2 * Motion.Unit),
            Value("stepUp", 0, Motion.Unit),
            Value("stepDown", 0, Motion.Unit),
            Value("radius", Ground.MinRadius, Motion.Edge),
            Value("maxGradient", 0, 10_000));
        // Subir uma rampa no limite avança a altura em até um sub-passo por vez, que não pode passar do degrau.
        return physics.MaxGradient * Ground.SubStep / 1000 <= physics.StepUp ? physics : throw Invalid("/physics/maxGradient");
    }

    /// <summary>Um comando com seu tick em <paramref name="clock"/>. O passo de grade (<c>move</c>) não existe aqui.</summary>
    internal static TimedCommand ReadCommand(JsonElement item, string path, string clock, long last, bool physics = false, bool combat = false)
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
            case "jump" when physics:
                Require(item, path, clock, "type", "entity");
                command = new Jump(Id(item.GetProperty("entity"), $"{path}/entity"));
                break;
            case "attack" when combat: // no 0.6.0 o ataque é uma ordem e diz qual perfil usar
                Require(item, path, clock, "type", "entity", "attack");
                command = new Engage(Id(item.GetProperty("entity"), $"{path}/entity"), Id(item.GetProperty("attack"), $"{path}/attack"));
                break;
            case "cancel" when combat:
                Require(item, path, clock, "type", "entity");
                command = new Cancel(Id(item.GetProperty("entity"), $"{path}/entity"));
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
            case Engage c:
                writer.WriteString("attack", c.AttackId);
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
        Jump => "jump",
        Roam => "wander",
        SelectTarget => "target",
        SelectNearest => "target-nearest",
        Attack or Engage => "attack",
        Cancel => "cancel",
        Cast => "cast",
        Equip => "equip",
        Unequip => "unequip",
        UseItem => "use",
        _ => throw new ArgumentOutOfRangeException(nameof(command)),
    };
}
