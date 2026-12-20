using System.Text;
using System.Text.Json.Nodes;
using Rea.Contracts;
using Rea.Core.Spatial;
using Xunit;

namespace Rea.Persistence.Tests;

/// <summary>
/// LOTE-048-B-R1: save 0.9.0 (cenário 0.10.0) com drops sem prazo, o custo de um chão cheio e a migração explícita de 0.7.0 e
/// 0.8.0 com backup.
/// </summary>
public sealed partial class DropSaveTests : IDisposable
{
    private readonly string _folder = Directory.CreateTempSubdirectory("rea-drops-").FullName;

    private string Db => Path.Combine(_folder, "saves.db");

    public void Dispose() => Directory.Delete(_folder, recursive: true);

    private static byte[] Bytes(JsonNode node) => Encoding.UTF8.GetBytes(node.ToJsonString());

    /// <summary>O pátio de itens sem roteiro, no <paramref name="version"/> pedido, com o slime-a sempre pagando 3 de Ouro.</summary>
    private static byte[] Scenario(string version, int lifetime, Action<JsonObject>? edit = null)
    {
        var document = JsonNode.Parse(File.ReadAllBytes(Path.Combine(AppContext.BaseDirectory, "fixtures", "items-fight.json")))!.AsObject();
        document["version"] = version;
        document["loot"] = JsonNode.Parse("""{"id":"test","version":"0.1.0","lifetime":0,"range":2000000,"tables":[{"entity":"slime-a","gold":{"min":3,"max":3},"items":[{"item":"short-blade","chance":1000,"min":1,"max":1}]}]}""");
        document["loot"]!["lifetime"] = lifetime;
        (document["commands"], document["ticks"]) = (new JsonArray(), 0);
        edit?.Invoke(document);
        return Bytes(document);
    }

    /// <summary>A sessão do roteiro de itens até o slime-a cair, com o que a queda deixou no chão.</summary>
    private static SpatialSession Fought(byte[] scenario)
    {
        var fight = File.ReadAllBytes(Path.Combine(AppContext.BaseDirectory, "fixtures", "items-fight.json"));
        var script = ScenarioCodecV3.Parse(fight).Commands.Select(c => (c.Tick, c.Command)).ToList();
        var s = SpatialSession.Start(scenario);
        for (var tick = 0; tick < 200; tick++)
        {
            foreach (var (_, command) in script.Where(c => c.Tick == tick))
            {
                s.Apply(command);
            }

            s.Tick();
        }

        Assert.False(s.State.Combatants[Field.Find(s.State, "slime-a")].Alive);
        return s;
    }

    [Theory]
    [InlineData(0)]
    [InlineData(3600)]
    public void A_loot_save_migrates_with_gold_bag_and_ground_and_the_original_intact(int lifetime)
    {
        var old = Fought(Scenario("0.9.0", 3600));
        Assert.Equal(2, old.State.Drops!.Count);
        var store = SaveStore.Open(Db);
        store.Save("old", old, 0);
        var before = store.LoadSpatial("old").Session.Result();
        var target = Scenario("0.10.0", lifetime);

        var migrated = store.MigrateToDrops("old", "new", target);
        Assert.Contains("pre-drops", Path.GetFileName(migrated.Backup));
        Assert.True(File.Exists(migrated.Backup));
        Assert.Equal(before, store.LoadSpatial("old").Session.Result());

        var now = store.LoadSpatial("new").Session;
        Assert.Equal(("old", "0.8.0", 0L), (now.MigratedFrom!.Slot, now.MigratedFrom.Version, now.State.Tick));
        Assert.Equal((old.State.Random, old.State.Dropped), (now.State.Random, now.State.Dropped));
        foreach (var (was, one) in old.State.Combatants.Zip(now.State.Combatants))
        {
            Assert.Equal(was.Belongings?.Holdings, one.Belongings?.Holdings);
            Assert.Equal((was.Gold, was.AutoCollect, was.Health, was.Experience), (one.Gold, one.AutoCollect, one.Health, one.Experience));
        }

        // O que estava no chão continua lá: sem prazo no destino permanente, ou com o que faltava.
        Assert.Equal(old.State.Drops!.Select(d => (d.Id, d.Source, d.Item, d.Quantity, d.X, d.Y, d.Z)),
            now.State.Drops!.Select(d => (d.Id, d.Source, d.Item, d.Quantity, d.X, d.Y, d.Z)));
        Assert.Equal(old.State.Drops!.Select(d => lifetime == 0 ? 0 : d.Until - old.State.Tick), now.State.Drops!.Select(d => d.Until));
        now.Tick();
        Assert.Equal(now.Result(), now.Replay());

        Assert.Equal(SaveError.Conflict, Assert.Throws<SaveException>(() => store.MigrateToDrops("old", "new", target)).Error);
        Assert.Equal("SAVE_ALREADY_DROPS", Assert.Throws<ContractViolation>(() => store.MigrateToDrops("new", "again", target)).Code);
        var other = Assert.Throws<ContractViolation>(() =>
            store.MigrateToDrops("old", "other", Scenario("0.10.0", lifetime, d => d["entities"]![1]!["attributes"]!["vitality"] = 50)));
        Assert.Equal("SAVE_OTHER_SCENARIO", other.Code);
        Assert.Equal(SaveError.NotFound, Assert.Throws<SaveException>(() => store.LoadSpatial("other")).Error);
    }

    [Fact]
    public void An_item_save_migrates_straight_to_the_permanent_drops()
    {
        var plain = JsonNode.Parse(Scenario("0.10.0", 0))!.AsObject();
        plain["version"] = "0.8.0";
        plain.Remove("loot");
        var old = Fought(Bytes(plain));
        var store = SaveStore.Open(Db);
        store.Save("items", old, 0);

        store.MigrateToDrops("items", "drops", Scenario("0.10.0", 0));
        var now = store.LoadSpatial("drops").Session;
        Assert.Equal("0.7.0", now.MigratedFrom!.Version);
        Assert.Empty(now.State.Drops!);
        Assert.Contains("\"version\":\"0.9.0\"", Encoding.UTF8.GetString(SaveCodecV2.Write(now)));
    }

    /// <summary>O pior caso do chão: 256 drops sem prazo. O save cabe no limite e volta igual.</summary>
    [Fact]
    public void A_full_ground_saves_and_loads_inside_the_size_limit()
    {
        var s = SpatialSession.Start(Scenario("0.10.0", 0));
        s.Tick();
        s.Roll();
        var save = JsonNode.Parse(SaveCodecV2.Write(s))!;
        var small = SaveCodecV2.Write(s).Length;
        foreach (var part in new[] { "origin", "state" })
        {
            save[part]!["drops"] = new JsonArray([.. Enumerable.Range(1, Looting.MaxDrops).Select(n => (JsonNode)new JsonObject
            {
                ["id"] = $"drop:{n}", ["source"] = "slime-a", ["item"] = "short-blade", ["quantity"] = 1,
                ["x"] = 7_500_000, ["y"] = 7_500_000, ["z"] = 0, ["until"] = 0,
            })]);
            save[part]!["dropped"] = Looting.MaxDrops;
        }

        var store = SaveStore.Open(Db);
        store.Save("full", SaveCodecV2.Read(Bytes(save)), 0);
        var loaded = store.LoadSpatial("full").Session;
        Assert.Equal(Looting.MaxDrops, loaded.State.Drops!.Count);
        var full = SaveCodecV2.Write(loaded).Length;
        // Origem e estado repetem o chão: menos de 60 KiB a mais que o mesmo save com o chão vazio.
        Assert.InRange(full - small, 1, 60 * 1024);
    }
}
