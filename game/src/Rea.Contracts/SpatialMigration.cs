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

    public static long Center(long cell) => checked((cell * Motion.Unit) + Motion.Edge);

    /// <summary>Coordenada já validada; o texto pode ser "1.0" ou "10e-1".</summary>
    private static long Cell(JsonNode node) =>
        ExactInteger.TryParse(node.ToJsonString(), 19, out var value) ? (long)value : throw new ContractViolation(ContractViolation.Schema, "/entities");
}
