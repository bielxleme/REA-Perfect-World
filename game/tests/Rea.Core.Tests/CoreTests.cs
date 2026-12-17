using System.Globalization;
using System.Text;
using System.Text.Json;
using Rea.Contracts;
using Rea.Core;
using Xunit;

namespace Rea.Core.Tests;

public sealed class CoreTests
{
    private static Scenario Sample(long seed = 7, params Command[] commands) => new(
        seed,
        new World(4, 4),
        [new Entity("hero", 0, 0), new Entity("dummy", 3, 3)],
        commands.Length > 0 ? commands : [new Move("hero", 1, 1), new Wander("dummy"), new Wander("hero")]);

    private static byte[] Run(Scenario scenario) => ResultCodec.Ok(Simulation.Run(scenario));

    [Fact]
    public void SplitMix64_matches_reference_vector()
    {
        var random = new SplitMix64(0);
        Assert.Equal(0xE220A8397B1DCDAFUL, random.Next());
        Assert.Equal(0x6E789E6AA1B965F4UL, random.Next());
    }

    [Fact]
    public void Move_updates_position_and_emits_one_event_per_tick()
    {
        var outcome = Simulation.Run(Sample(7, new Move("hero", 1, 0), new Move("hero", 0, 0)));

        Assert.Equal(2, outcome.Tick);
        Assert.Equal([new Entity("dummy", 3, 3), new Entity("hero", 1, 0)], outcome.Entities);
        Assert.Equal([new Moved(1, "hero", 1, 0), new Moved(2, "hero", 1, 0)], outcome.Events);
    }

    [Fact]
    public void Same_input_gives_identical_bytes()
    {
        var first = Run(Sample());
        for (var i = 0; i < 100; i++)
        {
            Assert.Equal(first, Run(Sample()));
        }
    }

    [Fact]
    public void Result_ignores_entity_input_order_and_host_culture()
    {
        var expected = Run(Sample());
        var reordered = Sample() with { Entities = [.. Sample().Entities.Reverse()] };
        var previous = CultureInfo.CurrentCulture;
        try
        {
            var odd = (CultureInfo)CultureInfo.InvariantCulture.Clone();
            odd.NumberFormat.NegativeSign = "~";
            CultureInfo.CurrentCulture = odd;
            Assert.Equal(expected, Run(reordered));
        }
        finally
        {
            CultureInfo.CurrentCulture = previous;
        }
    }

    [Fact]
    public void Seed_changes_the_wander_sequence()
    {
        var commands = Enumerable.Repeat<Command>(new Wander("hero"), 20).ToArray();
        Assert.NotEqual(Run(Sample(1, commands)), Run(Sample(2, commands)));
    }

    [Fact]
    public void Wander_never_leaves_the_world()
    {
        for (var seed = 0; seed < 200; seed++)
        {
            var scenario = new Scenario(
                seed,
                new World(2, 1),
                [new Entity("hero", 0, 0)],
                [.. Enumerable.Repeat<Command>(new Wander("hero"), 50)]);
            Assert.All(Simulation.Run(scenario).Events, e => Assert.True(e.X is 0 or 1 && e.Y == 0));
        }
    }

    [Fact]
    public void Core_rejects_invalid_input_without_help_from_the_codec()
    {
        AssertRule(RuleError.InvalidSeed, Sample() with { Seed = -1 });
        AssertRule(RuleError.InvalidWorld, Sample() with { World = new World(0, 4) });
        AssertRule(RuleError.InvalidEntityCount, Sample() with { Entities = [] });
        AssertRule(RuleError.TooManyCommands, Sample(1, [.. Enumerable.Repeat<Command>(new Wander("hero"), 1001)]));
        AssertRule(RuleError.InvalidStep, Sample(1, new Move("hero", 2, 0)));
        AssertRule(RuleError.MoveOutOfBounds, Sample(1, new Move("hero", -1, 0)));
        AssertRule(RuleError.UnknownEntity, Sample(1, new Wander("ghost")));
    }

    private static void AssertRule(RuleError expected, Scenario scenario) =>
        Assert.Equal(expected, Assert.Throws<RuleViolation>(() => Simulation.Run(scenario)).Error);

    public static TheoryData<string> FixtureFiles() => [.. Index().Select(f => f.File)];

    [Theory]
    [MemberData(nameof(FixtureFiles))]
    public void Fixture_has_the_declared_verdict(string file)
    {
        var fixture = Index().Single(f => f.File == file);
        var (accepted, document) = ResultCodec.Execute(Read(file));
        using var result = JsonDocument.Parse(document);

        Assert.Equal(fixture.Code is null, accepted);
        if (fixture.Code is not null)
        {
            Assert.Equal(fixture.Code, result.RootElement.GetProperty("error").GetProperty("code").GetString());
        }
    }

    [Fact]
    public void Valid_fixture_matches_the_committed_golden_result()
    {
        var (accepted, document) = ResultCodec.Execute(Read("valid/walk.json"));

        Assert.True(accepted);
        Assert.Equal(Encoding.UTF8.GetString(Read("valid/walk.result.json")).TrimEnd('\n'), Encoding.UTF8.GetString(document));
    }

    [Fact]
    public void Oversized_document_is_rejected_before_parsing()
    {
        var (accepted, document) = ResultCodec.Execute(new byte[ScenarioCodec.MaxBytes + 1]);

        Assert.False(accepted);
        Assert.Contains("TOO_LARGE", Encoding.UTF8.GetString(document), StringComparison.Ordinal);
    }

    [Fact]
    public void Core_depends_only_on_the_base_class_library()
    {
        // System.Runtime.Numerics (BigInteger) entra no LOTE-038; continua sendo a biblioteca base.
        string[] allowed = ["System.Runtime", "System.Collections", "System.Linq", "System.Runtime.Numerics"];
        var references = typeof(Simulation).Assembly.GetReferencedAssemblies().Select(a => a.Name!).ToArray();

        Assert.All(references, name => Assert.Contains(name, allowed));
    }

    [Fact]
    public void Contracts_depend_only_on_core_and_the_base_class_library()
    {
        var references = typeof(ResultCodec).Assembly.GetReferencedAssemblies().Select(a => a.Name!);

        Assert.All(references, name => Assert.True(name == "Rea.Core" || name.StartsWith("System.", StringComparison.Ordinal), name));
    }

    private static byte[] Read(string file) => File.ReadAllBytes(Path.Combine(AppContext.BaseDirectory, "fixtures", file));

    private static IEnumerable<(string File, string? Code)> Index()
    {
        using var index = JsonDocument.Parse(Read("index.json"));
        return
        [
            .. index.RootElement.GetProperty("fixtures").EnumerateArray().Select(f => (
                f.GetProperty("file").GetString()!,
                f.TryGetProperty("code", out var code) ? code.GetString() : null)),
        ];
    }
}
