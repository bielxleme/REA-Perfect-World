using System.Globalization;
using System.Numerics;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using Rea.Contracts;
using Rea.Core.Rpg;

namespace Rea.SimLab;

/// <summary>Uma variante simulada: conjunto de fórmulas e, no paramétrico, seus parâmetros.</summary>
public sealed record Variant(int Index, string Label, IFormulaSet Formulas)
{
    /// <summary>Parâmetros na ordem canônica (vazio fora do conjunto paramétrico).</summary>
    public IReadOnlyList<(string Name, long Value)> Parameters => Formulas is ParametricFormulas p ? p.Values : [];

    /// <summary>SHA-256 dos parâmetros, ou nulo fora do conjunto paramétrico.</summary>
    public string? ParametersSha256 => (Formulas as ParametricFormulas)?.Fingerprint;
}

/// <summary>Limiares configuráveis. Sinalizam desvios para investigação; não são veredito de equilíbrio.</summary>
public sealed record Indicators(
    long CharacterWinMin,
    long CharacterWinMax,
    long TimeoutMax,
    long OneShotMax,
    long HitSpreadMax,
    long HeadroomBitsMin,
    long DivergenceMax,
    long RejectedMax);

/// <summary>Análises exatas, sem sorteio: tabela por nível, progressão, limites e dano esperado.</summary>
public sealed record AnalysisSpec(string Attacker, string Defender, IReadOnlyList<BigInteger> Levels, int ProgressionMaxLevel);

public sealed record Experiment(
    string Id,
    string Sha256,
    long Seed,
    int Runs,
    int MaxTicks,
    int CheckpointEvery,
    RpgScenario Template,
    IReadOnlyList<Variant> Variants,
    AnalysisSpec Analysis,
    Indicators Indicators)
{
    public int Total => Runs * Variants.Count;
}

/// <summary>Experimento recusado. <see cref="Path"/> é um JSON Pointer.</summary>
public sealed class ExperimentException(string path, string detail) : Exception($"invalid experiment at {path}: {detail}")
{
    public string Path { get; } = path;
}

/// <summary>Leitura estrita de <c>contracts/simlab-experiment-0.1.schema.json</c>.</summary>
public static class ExperimentCodec
{
    public const string Contract = "rea.simlab.experiment";
    public const string Version = "0.1.0";
    public const string PolicyId = "rea.simlab.greedy";
    public const string PolicyVersion = "0.1.0";
    public const int MaxBytes = 1024 * 1024;
    public const int MaxRuns = 5000;
    public const int MaxVariants = 16;
    public const int MaxTotalRuns = 20000;
    public const int MaxLevels = 32;
    public const int MaxProgressionLevel = 200;

    public static Experiment Parse(byte[] utf8)
    {
        ArgumentNullException.ThrowIfNull(utf8);
        if (utf8.Length > MaxBytes)
        {
            throw Invalid("", "larger than 1 MiB");
        }

        JsonDocument document;
        try
        {
            document = JsonDocument.Parse(utf8, new JsonDocumentOptions
            {
                AllowDuplicateProperties = false,
                AllowTrailingCommas = false,
                CommentHandling = JsonCommentHandling.Disallow,
                MaxDepth = 16,
            });
        }
        catch (JsonException)
        {
            throw Invalid("", "malformed JSON");
        }

        using (document)
        {
            return Read(document.RootElement, Convert.ToHexStringLower(SHA256.HashData(utf8)));
        }
    }

    private static Experiment Read(JsonElement root, string sha)
    {
        Exactly(root, "", "contract", "version", "synthetic", "id", "seed", "runs", "maxTicks", "checkpointEvery",
            "policy", "formulaSets", "sweeps", "analysis", "indicators", "scenario");
        Constant(root, "contract", Contract);
        Constant(root, "version", Version);
        if (root.GetProperty("synthetic").ValueKind != JsonValueKind.True)
        {
            throw Invalid("/synthetic", "must be true: only synthetic data");
        }

        var policy = root.GetProperty("policy");
        Exactly(policy, "/policy", "id", "version");
        if (Text(policy, "id", "/policy") != PolicyId || Text(policy, "version", "/policy") != PolicyVersion)
        {
            throw Invalid("/policy", $"only {PolicyId} {PolicyVersion} exists");
        }

        var template = Scenario(root.GetProperty("scenario"));
        var variants = Variants(root);
        var runs = (int)Integer(root, "runs", "", 1, MaxRuns);
        if ((long)runs * variants.Count > MaxTotalRuns)
        {
            throw Invalid("/runs", $"runs × variants above {MaxTotalRuns}");
        }

        return new Experiment(
            Label(root.GetProperty("id"), "/id"),
            sha,
            Integer(root, "seed", "", 0, long.MaxValue),
            runs,
            (int)Integer(root, "maxTicks", "", 1, Battle.MaxCommands),
            (int)Integer(root, "checkpointEvery", "", 1, MaxTotalRuns),
            template,
            variants,
            Analysis(root.GetProperty("analysis"), template),
            ReadIndicators(root.GetProperty("indicators")));
    }

    private static RpgScenario Scenario(JsonElement element)
    {
        RpgScenario scenario;
        try
        {
            scenario = ScenarioCodecV2.Parse(Encoding.UTF8.GetBytes(element.GetRawText()));
        }
        catch (ContractViolation violation)
        {
            throw Invalid($"/scenario{violation.Path}", violation.Code);
        }

        if (scenario.Commands.Count != 0)
        {
            throw Invalid("/scenario/commands", "the lab generates the commands; the template must have none");
        }

        try
        {
            Battle.Start(scenario, new SyntheticBasicV1());
        }
        catch (RpgViolation violation)
        {
            throw Invalid($"/scenario{violation.Path}", ResultCodecV2.Code(violation.Error));
        }

        return scenario;
    }

    private static List<Variant> Variants(JsonElement root)
    {
        var variants = new List<Variant>();
        var sets = new Dictionary<string, (string Id, string Version, Dictionary<string, long> Parameters)>(StringComparer.Ordinal);
        var list = Array(root, "formulaSets", "", 1, MaxVariants);
        for (var index = 0; index < list.Count; index++)
        {
            var path = $"/formulaSets/{index}";
            var item = list[index];
            Allowed(item, path, ["label", "formulas", "version"], ["label", "formulas", "version", "parameters"]);
            var label = Label(item.GetProperty("label"), $"{path}/label");
            var parameters = new Dictionary<string, long>(StringComparer.Ordinal);
            if (item.TryGetProperty("parameters", out var values))
            {
                if (values.ValueKind != JsonValueKind.Object)
                {
                    throw Invalid($"{path}/parameters", "must be an object");
                }

                foreach (var property in values.EnumerateObject())
                {
                    parameters[property.Name] = Number(property.Value, $"{path}/parameters/{property.Name}", 0, long.MaxValue);
                }
            }

            var (id, version) = (Text(item, "formulas", path), Text(item, "version", path));
            Add(variants, label, id, version, parameters, path);
            sets[label] = (id, version, parameters);
        }

        var sweeps = Array(root, "sweeps", "", 0, MaxVariants);
        for (var index = 0; index < sweeps.Count; index++)
        {
            var path = $"/sweeps/{index}";
            var sweep = sweeps[index];
            Exactly(sweep, path, "set", "parameter", "values");
            var set = Label(sweep.GetProperty("set"), $"{path}/set");
            if (!sets.TryGetValue(set, out var basis) || basis.Id != ParametricFormulas.FormulaId)
            {
                throw Invalid($"{path}/set", "a sweep varies a parametric set declared in formulaSets");
            }

            var parameter = Text(sweep, "parameter", path);
            var values = Array(sweep, "values", path, 1, MaxVariants);
            for (var v = 0; v < values.Count; v++)
            {
                var value = Number(values[v], $"{path}/values/{v}", 0, long.MaxValue);
                var parameters = new Dictionary<string, long>(basis.Parameters, StringComparer.Ordinal) { [parameter] = value };
                var label = $"{set}.{parameter.ToLowerInvariant()}.{value.ToString(CultureInfo.InvariantCulture)}";
                Add(variants, label, basis.Id, basis.Version, parameters, $"{path}/values/{v}");
            }
        }

        return variants;
    }

    private static void Add(List<Variant> variants, string label, string id, string version, Dictionary<string, long> parameters, string path)
    {
        if (variants.Count >= MaxVariants)
        {
            throw Invalid(path, $"more than {MaxVariants} variants");
        }

        if (variants.Any(v => v.Label == label))
        {
            throw Invalid(path, $"duplicate label {label}");
        }

        IFormulaSet formulas;
        try
        {
            formulas = LabFormulas.Resolve(id, version, parameters);
        }
        catch (ArgumentException error)
        {
            throw Invalid(path, error.Message);
        }

        variants.Add(new Variant(variants.Count, label, formulas));
    }

    private static AnalysisSpec Analysis(JsonElement element, RpgScenario template)
    {
        Exactly(element, "/analysis", "attacker", "defender", "levels", "progressionMaxLevel");
        var attacker = Text(element, "attacker", "/analysis");
        var defender = Text(element, "defender", "/analysis");
        if (template.Entities.All(e => e.Id != attacker) || template.Entities.All(e => e.Id != defender) || attacker == defender)
        {
            throw Invalid("/analysis", "attacker and defender must be two different entities of the scenario");
        }

        var levels = Array(element, "levels", "/analysis", 1, MaxLevels);
        var parsed = new List<BigInteger>();
        for (var index = 0; index < levels.Count; index++)
        {
            var text = levels[index].ValueKind == JsonValueKind.String ? levels[index].GetString()! : "";
            if (text.Length is < 1 or > 100 || !text.All(char.IsAsciiDigit) || text[0] == '0')
            {
                throw Invalid($"/analysis/levels/{index}", "a positive decimal integer as text, up to 100 digits");
            }

            parsed.Add(BigInteger.Parse(text, CultureInfo.InvariantCulture));
        }

        return new AnalysisSpec(attacker, defender, parsed,
            (int)Integer(element, "progressionMaxLevel", "/analysis", 1, MaxProgressionLevel));
    }

    private static Indicators ReadIndicators(JsonElement element)
    {
        const string path = "/indicators";
        Exactly(element, path, "characterWinPermille", "timeoutPermilleMax", "oneShotPermilleMax", "hitSpreadMax",
            "headroomBitsMin", "divergencePermilleMax", "rejectedMax");
        var win = element.GetProperty("characterWinPermille");
        Exactly(win, $"{path}/characterWinPermille", "min", "max");
        var (minimum, maximum) = (Integer(win, "min", $"{path}/characterWinPermille", 0, 1000), Integer(win, "max", $"{path}/characterWinPermille", 0, 1000));
        if (minimum > maximum)
        {
            throw Invalid($"{path}/characterWinPermille", "min above max");
        }

        return new Indicators(
            minimum,
            maximum,
            Integer(element, "timeoutPermilleMax", path, 0, 1000),
            Integer(element, "oneShotPermilleMax", path, 0, 1000),
            Integer(element, "hitSpreadMax", path, 1, long.MaxValue),
            Integer(element, "headroomBitsMin", path, 0, 63),
            Integer(element, "divergencePermilleMax", path, 0, 1000),
            Integer(element, "rejectedMax", path, 0, MaxTotalRuns));
    }

    // --- leitura estrita ---

    private static void Exactly(JsonElement element, string path, params string[] names) => Allowed(element, path, names, names);

    private static void Allowed(JsonElement element, string path, string[] required, string[] allowed)
    {
        if (element.ValueKind != JsonValueKind.Object)
        {
            throw Invalid(path, "must be an object");
        }

        foreach (var name in required)
        {
            if (!element.TryGetProperty(name, out _))
            {
                throw Invalid($"{path}/{name}", "missing");
            }
        }

        foreach (var property in element.EnumerateObject())
        {
            if (!allowed.Contains(property.Name, StringComparer.Ordinal))
            {
                throw Invalid($"{path}/{property.Name}", "unknown property");
            }
        }
    }

    private static void Constant(JsonElement root, string name, string expected)
    {
        if (Text(root, name, "") != expected)
        {
            throw Invalid($"/{name}", $"must be {expected}");
        }
    }

    private static string Text(JsonElement owner, string name, string path)
    {
        var value = owner.GetProperty(name);
        var text = value.ValueKind == JsonValueKind.String ? value.GetString()! : "";
        return text.Length is >= 1 and <= 64 && text.All(c => c is >= ' ' and <= '~') ? text : throw Invalid($"{path}/{name}", "a short ASCII string");
    }

    /// <summary>Rótulo: <c>^[a-z][a-z0-9.-]{0,63}$</c> (sem caracteres que o JSON canônico escaparia).</summary>
    private static string Label(JsonElement value, string path)
    {
        var text = value.ValueKind == JsonValueKind.String ? value.GetString()! : "";
        var valid = text.Length is >= 1 and <= 64 && char.IsAsciiLetterLower(text[0])
            && text.All(c => char.IsAsciiLetterLower(c) || char.IsAsciiDigit(c) || c is '-' or '.');
        return valid ? text : throw Invalid(path, "must match ^[a-z][a-z0-9.-]{0,63}$");
    }

    private static long Integer(JsonElement owner, string name, string path, long minimum, long maximum) =>
        Number(owner.GetProperty(name), $"{path}/{name}", minimum, maximum);

    /// <summary>Inteiro lido do texto JSON, sem arredondamento (reutiliza <see cref="ExactInteger"/>).</summary>
    private static long Number(JsonElement value, string path, long minimum, long maximum) =>
        value.ValueKind == JsonValueKind.Number && ExactInteger.TryParse(value.GetRawText(), 19, out var number)
        && number >= minimum && number <= maximum
            ? (long)number
            : throw Invalid(path, $"an integer in [{minimum}, {maximum}]");

    private static List<JsonElement> Array(JsonElement owner, string name, string path, int minimum, int maximum)
    {
        var array = owner.GetProperty(name);
        if (array.ValueKind != JsonValueKind.Array || array.GetArrayLength() < minimum || array.GetArrayLength() > maximum)
        {
            throw Invalid($"{path}/{name}", $"an array of {minimum} to {maximum} items");
        }

        return [.. array.EnumerateArray()];
    }

    private static ExperimentException Invalid(string path, string detail) => new(path, detail);
}
