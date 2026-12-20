using System.Text;
using System.Text.Json.Nodes;
using Rea.Contracts;
using Rea.Core.Rpg;
using Rea.Core.Spatial;
using Xunit;

namespace Rea.Persistence.Tests;

/// <summary>LOTE-048-B: save 0.8.0 com drops, Ouro e coleta automática, e migração explícita do 0.7.0 com backup.</summary>
public sealed class LootSaveTests : IDisposable
{
    private readonly string _folder = Directory.CreateTempSubdirectory("rea-loot-").FullName;

    private string Db => Path.Combine(_folder, "saves.db");

    public void Dispose() => Directory.Delete(_folder, recursive: true);

    private static byte[] Bytes(JsonNode node) => Encoding.UTF8.GetBytes(node.ToJsonString());

    private static byte[] Fixture(string name) => File.ReadAllBytes(Path.Combine(AppContext.BaseDirectory, "fixtures", $"{name}.json"));

    /// <summary>O mesmo cenário sem roteiro, como uma sessão pede.</summary>
    private static byte[] Idle(byte[] scenario)
    {
        var document = JsonNode.Parse(scenario)!;
        (document["commands"], document["ticks"]) = (new JsonArray(), 0);
        return Bytes(document);
    }

    /// <summary>Aplica o que o roteiro manda neste tick e avança um.</summary>
    private static List<RpgEvent> Step(SpatialSession s, IReadOnlyList<(long Tick, RpgCommand Command)> script, long tick)
    {
        var events = new List<RpgEvent>();
        foreach (var (_, command) in script.Where(c => c.Tick == tick))
        {
            events.AddRange(s.Apply(command));
        }

        events.AddRange(s.Tick());
        return events;
    }

    private static (long, RpgCommand)[] Script(byte[] scenario) =>
        [.. ScenarioCodecV3.Parse(scenario).Commands.Select(c => (c.Tick, c.Command))];

    [Fact]
    public void Saving_on_every_tick_keeps_drops_timers_gold_and_the_generator()
    {
        var scenario = Fixture("loot-fight");
        var script = Script(scenario);
        var (whole, resumed) = (SpatialSession.Start(Idle(scenario)), SpatialSession.Start(Idle(scenario)));
        var store = SaveStore.Open(Db);
        long revision = 0;
        var (a, b) = (new List<RpgEvent>(), new List<RpgEvent>());
        for (var tick = 0; tick < 900; tick++)
        {
            a.AddRange(Step(whole, script, tick));
            b.AddRange(Step(resumed, script, tick));
            whole.Roll();
            resumed.Roll();
            if (tick % 50 == 0 || tick is 152 or 163 or 390 or 391 or 608)
            {
                revision = store.Save("t", resumed, revision);
                resumed = store.LoadSpatial("t").Session;
            }
            else
            {
                resumed = SaveCodecV2.Read(SaveCodecV2.Write(resumed));
            }

            Assert.Equal(whole.Result(), resumed.Result());
        }

        Assert.Equal(a, b);
        Assert.Equal(6, a.OfType<Dropped>().Count());
        Assert.Equal(4, a.OfType<Collected>().Count());
        Assert.Equal(2, a.OfType<Expired>().Count());
        Assert.Contains("\"version\":\"0.8.0\"", Encoding.UTF8.GetString(SaveCodecV2.Write(resumed)));
    }

    /// <summary>Origem confiada (segmento novo) logo depois da primeira queda: três drops no chão e Ouro no companheiro.</summary>
    [Theory]
    [InlineData("drops/0/id", "\"drop:3\"")]
    [InlineData("drops/0/id", "\"drop:99\"")]
    [InlineData("drops/0/id", "\"drop:01\"")]
    [InlineData("drops/0/source", "\"hero\"")]
    [InlineData("drops/0/item", "\"ghost\"")]
    [InlineData("drops/0/quantity", "0")]
    [InlineData("drops/0/quantity", "21")]
    [InlineData("drops/0/x", "1")]
    [InlineData("drops/0/z", "5")]
    [InlineData("drops/0/until", "1")]
    [InlineData("drops/0/until", "99999")]
    [InlineData("dropped", "1")]
    [InlineData("entities/0/gold", "\"-1\"")]
    [InlineData("entities/0/gold", "\"1000000000000\"")]
    [InlineData("entities/0/gold", "\"05\"")]
    [InlineData("entities/0/autoCollect", "1")]
    public void Tampered_loot_is_refused(string path, string value)
    {
        var scenario = Fixture("loot-fight");
        var script = Script(scenario);
        var s = SpatialSession.Start(Idle(scenario));
        for (var tick = 0; tick < 155; tick++)
        {
            Step(s, script, tick);
        }

        s.Roll();
        var node = JsonNode.Parse(SaveCodecV2.Write(s))!;
        Assert.NotNull(SaveCodecV2.Read(Bytes(node)));
        var place = node["origin"]!;
        Assert.Equal((3, 4L), (place["drops"]!.AsArray().Count, (long)place["dropped"]!));
        var parts = path.Split('/');
        foreach (var part in parts.SkipLast(1))
        {
            place = int.TryParse(part, out var index) ? place[index]! : place[part]!;
        }

        place[parts[^1]] = JsonNode.Parse(value);
        Assert.Throws<SaveFormatException>(() => SaveCodecV2.Read(Bytes(node)));
    }

    /// <summary>O cenário de itens (0.8.0) com tabelas de recompensa: o que o 0.9.0 pede a um save antigo.</summary>
    private static byte[] Target(Action<JsonObject>? edit = null)
    {
        var document = JsonNode.Parse(Fixture("items-fight"))!.AsObject();
        document["version"] = "0.9.0";
        document["loot"] = JsonNode.Parse("""{"id":"test","version":"0.1.0","lifetime":240,"range":2000000,"tables":[{"entity":"slime-a","gold":{"min":3,"max":3},"items":[]}]}""");
        (document["commands"], document["ticks"]) = (new JsonArray(), 0);
        edit?.Invoke(document);
        return Bytes(document);
    }

    [Fact]
    public void An_item_save_migrates_with_a_backup_nothing_lost_and_the_original_intact()
    {
        var scenario = Fixture("items-fight");
        var script = Script(scenario);
        var old = SpatialSession.Start(Idle(scenario));
        for (var tick = 0; tick < 200; tick++)
        {
            Step(old, script, tick);
        }

        Assert.False(old.State.Combatants[Field.Find(old.State, "slime-a")].Alive);
        var store = SaveStore.Open(Db);
        store.Save("old", old, 0);
        var before = store.LoadSpatial("old").Session.Result();

        var migrated = store.MigrateToLoot("old", "new", Target());
        Assert.Contains("pre-loot", Path.GetFileName(migrated.Backup));
        Assert.True(File.Exists(migrated.Backup));
        Assert.Equal(before, store.LoadSpatial("old").Session.Result());

        var now = store.LoadSpatial("new").Session;
        Assert.Equal(("old", "0.7.0", 0L), (now.MigratedFrom!.Slot, now.MigratedFrom.Version, now.State.Tick));
        Assert.Equal(old.State.Random, now.State.Random);
        foreach (var (was, one) in old.State.Combatants.Zip(now.State.Combatants))
        {
            Assert.Equal(was.Belongings?.Holdings, one.Belongings?.Holdings);
            Assert.Equal((was.Health, was.Energy, was.Experience, was.Alive, 0L, false), (one.Health, one.Energy, one.Experience, one.Alive, one.Gold, one.AutoCollect));
        }

        // Quem já estava caído não deixa nada: a recompensa só nasce de uma derrota vista pelo 0.9.0.
        Assert.Empty(now.State.Drops!);
        for (var tick = 0; tick < 200; tick++)
        {
            now.Tick();
        }

        Assert.Empty(now.State.Drops!);
        Assert.Equal(now.Result(), now.Replay());

        Assert.Equal(SaveError.Conflict, Assert.Throws<SaveException>(() => store.MigrateToLoot("old", "new", Target())).Error);
        Assert.Equal("SAVE_ALREADY_LOOT", Assert.Throws<ContractViolation>(() => store.MigrateToLoot("new", "again", Target())).Code);
        var other = Assert.Throws<ContractViolation>(() => store.MigrateToLoot("old", "other", Target(d => d["entities"]![1]!["attributes"]!["vitality"] = 50)));
        Assert.Equal("SAVE_OTHER_SCENARIO", other.Code);
        Assert.Equal(SaveError.NotFound, Assert.Throws<SaveException>(() => store.LoadSpatial("other")).Error);
    }
}
