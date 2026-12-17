using System.Numerics;
using System.Reflection;
using System.Text;
using System.Text.Json;
using System.Text.Json.Nodes;
using Rea.Contracts;
using Rea.Core;
using Rea.Core.Rpg;
using Xunit;

namespace Rea.SimLab.Tests;

/// <summary>B4 (LOTE-040): matemática exata, determinismo, retomada, replay, limites e independência.</summary>
public sealed class SimLabTests : IDisposable
{
    private readonly string _folder = Directory.CreateTempSubdirectory("rea-simlab-").FullName;

    public void Dispose() => Directory.Delete(_folder, recursive: true);

    private static CancellationToken Ct => TestContext.Current.CancellationToken;

    private static byte[] File(string folder, string name) => System.IO.File.ReadAllBytes(Path.Combine(AppContext.BaseDirectory, folder, name));

    private static byte[] Bytes(Action<JsonNode>? edit = null)
    {
        var node = JsonNode.Parse(File("simlab", "duel-basic.json"))!;
        edit?.Invoke(node);
        return Encoding.UTF8.GetBytes(node.ToJsonString());
    }

    private static Experiment Load(Action<JsonNode>? edit = null) => ExperimentCodec.Parse(Bytes(edit));

    private static Experiment Small(Action<JsonNode>? edit = null) => Load(node =>
    {
        node["runs"] = 5;
        node["checkpointEvery"] = 2;
        edit?.Invoke(node);
    });

    private static byte[] RunAll(Experiment experiment)
    {
        var state = Lab.Fresh(experiment);
        Assert.True(Lab.Advance(experiment, state, int.MaxValue, Ct));
        return Lab.Report(experiment, state);
    }

    private static JsonElement Root(byte[] report) => JsonDocument.Parse(report).RootElement;

    private static IEnumerable<BigInteger> Samples(int count, int bits)
    {
        var random = new SplitMix64(42);
        for (var i = 0; i < count; i++)
        {
            var bytes = new byte[(bits / 8) + 1];
            for (var b = 0; b < bytes.Length; b++)
            {
                bytes[b] = (byte)random.Next();
            }

            bytes[^1] = 0; // positivo
            yield return new BigInteger(bytes) >> (int)(random.Next() % (ulong)bits);
        }
    }

    // --- matemática ---

    [Fact]
    public void ParametricDefaultsMatchTheBasicSetExactly()
    {
        var basic = new SyntheticBasicV1();
        var parametric = new ParametricFormulas();
        Assert.Equal(basic.RollRange, parametric.RollRange);
        var levels = Enumerable.Range(1, 3000).Select(l => (BigInteger)l).Concat(Samples(200, 400).Select(v => v + 1));
        foreach (var level in levels)
        {
            Assert.Equal(basic.ExperienceForLevel(level), parametric.ExperienceForLevel(level));
            var attributes = new Attributes((long)(level % 97), (long)(level % 89), (long)(level % 83), (long)(level % 79));
            Assert.Equal(basic.MaxHealth(level, attributes), parametric.MaxHealth(level, attributes));
            Assert.Equal(basic.MaxEnergy(level, attributes), parametric.MaxEnergy(level, attributes));
            Assert.Equal(basic.Attack(level, attributes, 7), parametric.Attack(level, attributes, 7));
            Assert.Equal(basic.Defense(level, attributes, 5), parametric.Defense(level, attributes, 5));
            Assert.Equal(basic.Heal(level, attributes, 300), parametric.Heal(level, attributes, 300));
            Assert.Equal(basic.Reward(level, 1, level), parametric.Reward(level, 1, level));
        }

        foreach (var experience in Enumerable.Range(0, 20000).Select(x => (BigInteger)x).Concat(Samples(300, 600)))
        {
            Assert.Equal(basic.LevelFor(experience), parametric.LevelFor(experience));
        }

        for (var attack = 0; attack < 60; attack += 7)
        {
            for (var defense = 0; defense < 60; defense += 11)
            {
                for (var roll = 0; roll < basic.RollRange; roll++)
                {
                    Assert.Equal(basic.Damage(attack, defense, 150, roll), parametric.Damage(attack, defense, 150, roll));
                }
            }
        }
    }

    [Fact]
    public void RootIsTheExactIntegerRoot()
    {
        foreach (var n in Samples(300, 900).Concat([0, 1, 2, 7, 8, 9, 26, 27, 28, 63, 64, 65]))
        {
            for (var k = 1; k <= 6; k++)
            {
                var r = Exact.Root(n, k);
                Assert.True(BigInteger.Pow(r, k) <= n && BigInteger.Pow(r + 1, k) > n, $"root {k} of {n}");
            }
        }
    }

    [Theory]
    [InlineData(1, 1)]
    [InlineData(1, 6)]
    [InlineData(7, 2)]
    [InlineData(1000, 3)]
    [InlineData(999_999_937, 5)]
    public void ParametricThresholdsAreExactInverses(long scale, long exponent)
    {
        var formulas = new ParametricFormulas(new Dictionary<string, long> { ["xpScale"] = scale, ["xpExponent"] = exponent });
        foreach (var level in Enumerable.Range(1, 500).Select(l => (BigInteger)l).Concat(Samples(100, 300).Select(v => v + 1)))
        {
            Assert.True(Analysis.RoundTrip(formulas, level), $"level {level}");
            Assert.True(formulas.ExperienceForLevel(level + 1) > formulas.ExperienceForLevel(level));
        }
    }

    [Theory]
    [InlineData(1, 3, 6, "0.333333")]
    [InlineData(2, 3, 6, "0.666667")]
    [InlineData(-2, 3, 6, "-0.666667")]
    [InlineData(1, 2, 0, "1")]
    [InlineData(-1, 2, 0, "-1")]
    [InlineData(5, 1, 2, "5.00")]
    [InlineData(0, 7, 3, "0.000")]
    [InlineData(-1, 3000000, 6, "0.000000")] // sem zero negativo
    public void DecimalUsesSignedHalfUp(long numerator, long denominator, int places, string expected) =>
        Assert.Equal(expected, Exact.Decimal(numerator, denominator, places));

    [Fact]
    public void SummaryIsExact()
    {
        var s = Summary.Of(Enumerable.Range(1, 10).Select(v => (BigInteger)v))!;
        Assert.Equal((10L, (BigInteger)1, (BigInteger)5, (BigInteger)9, (BigInteger)10, (BigInteger)55), (s.Count, s.Min, s.P50, s.P90, s.Max, s.Sum));
        Assert.Equal(((BigInteger)11, (BigInteger)2), s.Mean);
        Assert.Equal(((BigInteger)33, (BigInteger)4), s.Variance); // (n² − 1)/12
        var huge = BigInteger.Pow(10, 300);
        var single = Summary.Of([huge])!;
        Assert.Equal((huge, BigInteger.One), single.Mean);
        Assert.Equal((BigInteger.Zero, BigInteger.One), single.Variance);
        Assert.Null(Summary.Of([]));
    }

    [Fact]
    public void SeedsFollowTheSplitMix64Sequence()
    {
        var random = new SplitMix64(20261217);
        for (var run = 0; run < 2000; run++)
        {
            Assert.Equal((long)(random.Next() >> 1), Simulator.SeedFor(20261217, run));
        }
    }

    [Fact]
    public void BasicNumericLimitsMatchTheClosedForm()
    {
        var analysis = Root(RunAll(Small())).GetProperty("analysis")[0];
        var limits = analysis.GetProperty("limits");
        // Herói equipado (FOR 6, VIT 6, AGI 5, INT 5): a vida 50 + 60 + 5(L−1) é o primeiro valor a passar de Int64.
        var maxInt64 = ((BigInteger.Pow(2, 63) - 1 - 110) / 5) + 1;
        Assert.Equal(maxInt64.ToString(), limits.GetProperty("maxLevelInt64").GetString());
        var maxDigits = Exact.Root((BigInteger.Pow(10, 1000) - 1) / 100, 3) + 1;
        Assert.Equal(maxDigits.ToString(), limits.GetProperty("maxLevelContractExperience").GetString());
        Assert.Equal(0, limits.GetProperty("roundTripFailures").GetInt32());
        var huge = analysis.GetProperty("levels").EnumerateArray().Single(l => l.GetProperty("level").GetString()!.Length == 31);
        Assert.Equal((100 * BigInteger.Pow(BigInteger.Pow(10, 30) - 1, 3)).ToString(), huge.GetProperty("experience").GetString());
        Assert.False(huge.GetProperty("equipped").GetProperty("fitsInt64").GetBoolean());
    }

    [Fact]
    public void HugeRewardsStayExact()
    {
        var reward = "1" + new string('0', 40);
        var experiment = Small(node => node["scenario"]!["entities"]![2]!["reward"] = reward);
        var state = Lab.Fresh(experiment);
        Lab.Advance(experiment, state, int.MaxValue, Ct);
        // "harsh" (variante 2) multiplica a recompensa por 1,5; as demais a mantêm.
        var won = state.Records.Where(r => r.Variant != 2 && r.Outcome == "character").ToList();
        Assert.NotEmpty(won);
        Assert.All(won, r => Assert.Equal(BigInteger.Parse(reward) + 300, r.Experience));
        Assert.All(won, r => Assert.True(r.Levels > 1));
    }

    [Fact]
    public void OverflowBecomesARejectedRunNotACrash()
    {
        var experiment = Small(node =>
        {
            node["scenario"]!["entities"]![0]!["experience"] = "100000000000000000000000000000000000000";
            node["formulaSets"]!.AsArray().Add(JsonNode.Parse("""{"label":"linear","formulas":"rea.simlab.parametric","version":"0.1.0","parameters":{"xpScale":1,"xpExponent":1}}"""));
        });
        var report = Root(RunAll(experiment));
        var linear = experiment.Variants.Single(v => v.Label == "linear").Index;
        Assert.All(report.GetProperty("runs").EnumerateArray().Where(r => r.GetProperty("variant").GetInt32() == linear),
            r => Assert.Equal("NUMERIC_OVERFLOW", r.GetProperty("error").GetString()));
        var flag = report.GetProperty("indicators").EnumerateArray()
            .Single(i => i.GetProperty("variant").GetInt32() == linear && i.GetProperty("indicator").GetString() == "rejected");
        Assert.Equal("FLAGGED", flag.GetProperty("state").GetString());
    }

    // --- determinismo, comparação e indicadores ---

    [Fact]
    public void ReportsAreDeterministicAndDependOnTheSeed()
    {
        var first = RunAll(Load());
        Assert.Equal(first, RunAll(Load()));
        Assert.NotEqual(first, RunAll(Load(node => node["seed"] = 7)));
    }

    [Fact]
    public void ParametricDefaultsReproduceTheBasicRuns()
    {
        var experiment = Load();
        var state = Lab.Fresh(experiment);
        Lab.Advance(experiment, state, int.MaxValue, Ct);
        var basic = state.Records.Where(r => r.Variant == 0).ToList();
        var param = state.Records.Where(r => r.Variant == 1).ToList();
        Assert.Equal(basic.Select(r => r with { Variant = 1, Result = null }), param.Select(r => r with { Result = null }));
        Assert.All(state.Records, r => Assert.Null(r.Error));
        var divergence = Root(Lab.Report(experiment, state)).GetProperty("divergences")[0];
        Assert.Equal(0, divergence.GetProperty("outcomeDiffers").GetInt32());
        Assert.Equal("0", divergence.GetProperty("expectedAttackDelta").GetProperty("numerator").GetString());
    }

    [Fact]
    public void IndicatorStatesFollowTheirThresholds()
    {
        var report = Root(RunAll(Load(node => node["indicators"]!["hitSpreadMax"] = 1)));
        foreach (var flag in report.GetProperty("indicators").EnumerateArray())
        {
            var value = flag.GetProperty("value").GetInt64();
            var low = flag.GetProperty("min").ValueKind == JsonValueKind.Null ? long.MinValue : flag.GetProperty("min").GetInt64();
            var high = flag.GetProperty("max").ValueKind == JsonValueKind.Null ? long.MaxValue : flag.GetProperty("max").GetInt64();
            Assert.Equal(value < low || value > high ? "FLAGGED" : "OK", flag.GetProperty("state").GetString());
        }

        Assert.Contains(report.GetProperty("indicators").EnumerateArray(),
            f => f.GetProperty("indicator").GetString() == "hitSpread" && f.GetProperty("state").GetString() == "FLAGGED");
    }

    // --- execução incremental, cancelamento e retomada ---

    [Theory]
    [InlineData(1)]
    [InlineData(2)]
    [InlineData(3)]
    [InlineData(7)]
    public void IncrementalRunsWithCheckpointsGiveTheSameReport(int budget)
    {
        var experiment = Small();
        var expected = RunAll(experiment);
        byte[]? saved = null;
        var invocations = 0;
        while (true)
        {
            invocations++;
            var state = saved is null ? Lab.Fresh(experiment) : Checkpoint.Read(experiment, saved);
            if (Lab.Advance(experiment, state, budget, Ct, s => saved = Checkpoint.Write(experiment, s)))
            {
                Assert.Equal(expected, Lab.Report(experiment, state));
                break;
            }
        }

        Assert.Equal((int)Math.Ceiling(experiment.Total / (double)budget), invocations);
    }

    [Fact]
    public void CancellationKeepsOnlyWholeRunsAndResumesExactly()
    {
        var experiment = Small();
        var expected = RunAll(experiment);
        using var cancel = new CancellationTokenSource();
        byte[]? saved = null;
        var checkpoints = 0;
        var state = Lab.Fresh(experiment);
        Assert.False(Lab.Advance(experiment, state, int.MaxValue, cancel.Token, s =>
        {
            saved = Checkpoint.Write(experiment, s);
            if (++checkpoints == 2)
            {
                cancel.Cancel();
            }
        }));
        Assert.Equal(4, state.Next);
        var resumed = Checkpoint.Read(experiment, saved!);
        Assert.True(Lab.Advance(experiment, resumed, int.MaxValue, Ct));
        Assert.Equal(expected, Lab.Report(experiment, resumed));

        var none = Lab.Fresh(experiment);
        Assert.False(Lab.Advance(experiment, none, int.MaxValue, cancel.Token));
        Assert.Equal(0, none.Next);
    }

    [Fact]
    public void CheckpointFileHasASingleWriterAndAtomicReplacement()
    {
        var experiment = Small();
        var path = Path.Combine(_folder, "lab.ckpt");
        using (var file = CheckpointFile.Acquire(path))
        {
            Assert.Equal(LabError.Busy, Assert.Throws<LabException>(() => CheckpointFile.Acquire(path)).Error);
            Assert.Null(file.Load(experiment));
            var state = Lab.Fresh(experiment);
            Lab.Advance(experiment, state, 3, Ct, s => file.Save(experiment, s));
            Assert.Equal(3, file.Load(experiment)!.Next);
            Assert.False(System.IO.File.Exists($"{path}.tmp"));
        }

        using var again = CheckpointFile.Acquire(path);
        Assert.Equal(3, again.Load(experiment)!.Next);
    }

    [Fact]
    public void DamagedOrForeignCheckpointsAreRefused()
    {
        var experiment = Small();
        var state = Lab.Fresh(experiment);
        Lab.Advance(experiment, state, 4, Ct);
        var good = Checkpoint.Write(experiment, state);
        Assert.Equal(4, Checkpoint.Read(experiment, good).Next);

        LabError Refused(byte[] bytes, Experiment? other = null) =>
            Assert.Throws<LabException>(() => Checkpoint.Read(other ?? experiment, bytes)).Error;

        var text = Encoding.UTF8.GetString(good);
        Assert.Equal(LabError.Corrupted, Refused(good[..^10]));
        Assert.Equal(LabError.Corrupted, Refused("garbage"u8.ToArray()));
        Assert.Equal(LabError.Corrupted, Refused(Encoding.UTF8.GetBytes(text.Replace("\"ticks\":", "\"ticks\": ", StringComparison.Ordinal))));
        var ticks = state.Records[1].Ticks;
        Assert.Equal(LabError.Corrupted, Refused(Encoding.UTF8.GetBytes(text.Replace($"\"ticks\":{ticks},", $"\"ticks\":{ticks + 1},", StringComparison.Ordinal))));
        Assert.Equal(LabError.Mismatch, Refused(good, Small(node => node["seed"] = 9)));

        // Adulteração coerente (hash recalculado): a última rodada não se reproduz.
        var forged = Lab.Fresh(experiment);
        Lab.Advance(experiment, forged, 4, Ct);
        forged.Records[3] = forged.Records[3] with { Ticks = forged.Records[3].Ticks + 1 };
        Assert.Equal(LabError.Corrupted, Refused(Checkpoint.Write(experiment, forged)));

        var foreign = Lab.Fresh(experiment);
        Lab.Advance(experiment, foreign, 1, Ct);
        foreign.Records[0] = foreign.Records[0] with { Seed = 1 };
        Assert.Equal(LabError.Corrupted, Refused(Checkpoint.Write(experiment, foreign)));
    }

    // --- replay ---

    [Fact]
    public void ExportedRunsReplayInTheCoreWithTheSameHash()
    {
        var experiment = Load();
        var basic = experiment.Variants[0];
        for (var run = 0; run < experiment.Runs; run++)
        {
            var trace = Simulator.Run(experiment, basic, run, Ct);
            var scenario = ScenarioWriter.Write(trace.Scenario, basic.Formulas.Id, basic.Formulas.Version);
            var (accepted, document) = ResultCodecV2.Execute(scenario);
            Assert.True(accepted);
            Assert.Equal(trace.ResultDocument, document);
            Assert.Equal(trace.Record.Result, Root(document).GetProperty("sha256").GetString());
            Assert.Equal(trace.Record, Simulator.Run(experiment, basic, run, Ct).Record);
        }
    }

    [Fact]
    public void ParametricRunsReplayThroughTheFormulaOverride()
    {
        var experiment = Load();
        foreach (var variant in experiment.Variants.Skip(1))
        {
            var trace = Simulator.Run(experiment, variant, 3, Ct);
            var parsed = ScenarioCodecV2.Parse(ScenarioWriter.Write(trace.Scenario, variant.Formulas.Id, variant.Formulas.Version));
            var outcome = Battle.Run(parsed, variant.Formulas);
            var (rules, _) = Battle.Start(parsed, variant.Formulas);
            Assert.Equal(trace.ResultDocument, ResultCodecV2.Ok(rules, outcome.State, outcome.Events));
        }
    }

    [Theory]
    [InlineData("battle.json")]
    [InlineData("battle-int64-boundaries.json")]
    [InlineData("battle-integral-power.json")]
    [InlineData("battle-huge-experience.json")]
    public void ScenarioWriterRoundTripsTheContract(string fixture)
    {
        var original = File("fixtures", fixture);
        var parsed = ScenarioCodecV2.Parse(original);
        var written = ScenarioWriter.Write(parsed, parsed.Formulas.Id, parsed.Formulas.Version);
        Assert.Equal(written, ScenarioWriter.Write(ScenarioCodecV2.Parse(written), parsed.Formulas.Id, parsed.Formulas.Version));
        var (before, after) = (ResultCodecV2.Execute(original), ResultCodecV2.Execute(written));
        Assert.True(before.Accepted && after.Accepted);
        Assert.Equal(before.Document, after.Document);
    }

    // --- contrato do experimento ---

    [Theory]
    [InlineData("synthetic", "false", "/synthetic")]
    [InlineData("runs", "0", "/runs")]
    [InlineData("runs", "5001", "/runs")]
    [InlineData("runs", "1.5", "/runs")]
    [InlineData("maxTicks", "1001", "/maxTicks")]
    [InlineData("seed", "-1", "/seed")]
    [InlineData("extra", "1", "/extra")]
    [InlineData("id", "\"Bad Id\"", "/id")]
    [InlineData("policy", """{"id":"rea.simlab.random","version":"0.1.0"}""", "/policy")]
    public void InvalidExperimentsAreRefused(string field, string json, string path)
    {
        var error = Assert.Throws<ExperimentException>(() => Load(node => node[field] = JsonNode.Parse(json)));
        Assert.StartsWith(path, error.Path, StringComparison.Ordinal);
    }

    [Theory]
    [InlineData("""{"label":"x","formulas":"rea.simlab.parametric","version":"0.1.0","parameters":{"nope":1}}""")]
    [InlineData("""{"label":"x","formulas":"rea.simlab.parametric","version":"0.1.0","parameters":{"xpExponent":7}}""")]
    [InlineData("""{"label":"x","formulas":"rea.simlab.parametric","version":"0.1.0","parameters":{"rollRange":0}}""")]
    [InlineData("""{"label":"x","formulas":"rea.synthetic.basic","version":"1.0.0","parameters":{"xpScale":1}}""")]
    [InlineData("""{"label":"x","formulas":"rea.synthetic.basic","version":"9.9.9"}""")]
    [InlineData("""{"label":"basic","formulas":"rea.synthetic.basic","version":"1.0.0"}""")]
    public void InvalidFormulaSetsAreRefused(string set)
    {
        var error = Assert.Throws<ExperimentException>(() => Load(node => node["formulaSets"]!.AsArray().Add(JsonNode.Parse(set))));
        Assert.StartsWith("/formulaSets/3", error.Path, StringComparison.Ordinal);
    }

    [Fact]
    public void TemplatesAndSweepsAreChecked()
    {
        Assert.StartsWith("/scenario/commands", Assert.Throws<ExperimentException>(() => Load(node =>
            node["scenario"]!["commands"] = JsonNode.Parse("""[{"type":"attack","entity":"hero"}]"""))).Path, StringComparison.Ordinal);
        Assert.StartsWith("/scenario", Assert.Throws<ExperimentException>(() => Load(node =>
            node["scenario"]!["synthetic"] = false)).Path, StringComparison.Ordinal);
        Assert.StartsWith("/sweeps/0/set", Assert.Throws<ExperimentException>(() => Load(node =>
            node["sweeps"]![0]!["set"] = "basic")).Path, StringComparison.Ordinal);
        Assert.StartsWith("/analysis", Assert.Throws<ExperimentException>(() => Load(node =>
            node["analysis"]!["defender"] = "nobody")).Path, StringComparison.Ordinal);
        Assert.StartsWith("/indicators/characterWinPermille", Assert.Throws<ExperimentException>(() => Load(node =>
            node["indicators"]!["characterWinPermille"]!["min"] = 900)).Path, StringComparison.Ordinal);
        Assert.StartsWith("/runs", Assert.Throws<ExperimentException>(() => Load(node => node["runs"] = 5000)).Path, StringComparison.Ordinal);
        Assert.Equal(["basic", "param", "harsh", "param.mitigation.60", "param.mitigation.160"], Load().Variants.Select(v => v.Label));
    }

    // --- independência ---

    [Fact]
    public void TheGameCoreDoesNotKnowTheLab()
    {
        static IEnumerable<string> References(Type type) => type.Assembly.GetReferencedAssemblies().Select(a => a.Name!);
        Assert.DoesNotContain(References(typeof(Battle)), n => n.StartsWith("Rea.", StringComparison.Ordinal));
        Assert.DoesNotContain(References(typeof(ResultCodecV2)), n => n is "Rea.SimLab" or "Rea.Persistence");
        Assert.DoesNotContain(References(typeof(Lab)), n => n.Contains("Persistence", StringComparison.Ordinal) || n.Contains("Sqlite", StringComparison.Ordinal));
        Assert.Contains("Rea.Contracts", References(typeof(Lab)));
        Assert.Null(Type.GetType("Rea.SimLab.Lab, Rea.Core"));
        Assert.DoesNotContain(typeof(Battle).Assembly.GetTypes(), t => t.Namespace?.StartsWith("Rea.SimLab", StringComparison.Ordinal) == true);
        Assert.Equal("0.0.1-d.1", typeof(Lab).Assembly.GetCustomAttribute<AssemblyInformationalVersionAttribute>()!.InformationalVersion);
    }
}
