using System.Text;
using System.Text.Json.Nodes;
using Rea.Contracts;
using Rea.Core.Spatial;
using Xunit;

namespace Rea.Persistence.Tests;

/// <summary>
/// LOTE-048-B-R2: save 0.10.0 (cenário 0.11.0, chão persistente) e a migração explícita de 0.7.0, 0.8.0 e 0.9.0 com backup,
/// com identidade e lugar de cada drop, sem perder nada.
/// </summary>
public sealed partial class DropSaveTests
{
    private static byte[] World(int capacity = Looting.MaxCapacity, Action<JsonObject>? edit = null) => Scenario("0.11.0", 0, d =>
    {
        d["loot"]!["capacity"] = capacity;
        edit?.Invoke(d);
    });

    /// <summary>A sessão com o chão trocado por <paramref name="count"/> equipamentos empilhados, por um segmento novo.</summary>
    private static SpatialSession Heaped(SpatialSession s, int count)
    {
        s.Tick();
        s.Roll();
        var save = JsonNode.Parse(SaveCodecV2.Write(s))!;
        foreach (var part in new[] { "origin", "state" })
        {
            save[part]!["drops"] = new JsonArray([.. Enumerable.Range(1, count).Select(n => (JsonNode)new JsonObject
            {
                ["id"] = $"drop:{n}", ["source"] = "slime-a", ["item"] = "short-blade", ["quantity"] = 1,
                ["x"] = 7_500_000, ["y"] = 7_500_000, ["z"] = 0, ["until"] = 0,
            })]);
            save[part]!["dropped"] = count;
        }

        return SaveCodecV2.Read(Bytes(save));
    }

    [Theory]
    [InlineData("0.9.0", 3600, "0.8.0")]
    [InlineData("0.10.0", 0, "0.9.0")]
    public void A_save_with_drops_migrates_to_the_persistent_ground_with_identity_and_place(string source, int lifetime, string saveVersion)
    {
        var old = Fought(Scenario(source, lifetime));
        Assert.Equal(2, old.State.Drops!.Count);
        var store = SaveStore.Open(Db);
        store.Save("old", old, 0);
        var before = store.LoadSpatial("old").Session.Result();

        var migrated = store.MigrateToWorld("old", "new", World());
        Assert.Contains("pre-world", Path.GetFileName(migrated.Backup));
        Assert.True(File.Exists(migrated.Backup));
        Assert.Equal(before, store.LoadSpatial("old").Session.Result());

        var now = store.LoadSpatial("new").Session;
        Assert.Equal(("old", saveVersion, 0L), (now.MigratedFrom!.Slot, now.MigratedFrom.Version, now.State.Tick));
        Assert.Equal((old.State.Random, old.State.Dropped), (now.State.Random, now.State.Dropped));
        Assert.Equal(old.State.Drops!.Select(d => (d.Id, d.Source, d.Item, d.Quantity, d.X, d.Y, d.Z)),
            now.State.Drops!.Select(d => (d.Id, d.Source, d.Item, d.Quantity, d.X, d.Y, d.Z)));
        Assert.All(now.State.Drops!, d => Assert.True(d.Lasting));
        foreach (var (was, one) in old.State.Combatants.Zip(now.State.Combatants))
        {
            Assert.Equal(was.Belongings?.Holdings, one.Belongings?.Holdings);
            Assert.Equal((was.Gold, was.Health, was.Experience), (one.Gold, one.Health, one.Experience));
        }

        now.Tick();
        Assert.Equal(now.Result(), now.Replay());
        Assert.Contains("\"version\":\"0.10.0\"", Encoding.UTF8.GetString(SaveCodecV2.Write(now)));
        Assert.Equal(SaveError.Conflict, Assert.Throws<SaveException>(() => store.MigrateToWorld("old", "new", World())).Error);
        Assert.Equal("SAVE_ALREADY_WORLD", Assert.Throws<ContractViolation>(() => store.MigrateToWorld("new", "again", World())).Code);
    }

    [Fact]
    public void An_item_save_migrates_straight_to_the_persistent_ground()
    {
        var plain = JsonNode.Parse(Scenario("0.10.0", 0))!.AsObject();
        plain["version"] = "0.8.0";
        plain.Remove("loot");
        var store = SaveStore.Open(Db);
        store.Save("items", Fought(Bytes(plain)), 0);

        store.MigrateToWorld("items", "world", World());
        var now = store.LoadSpatial("world").Session;
        Assert.Equal("0.7.0", now.MigratedFrom!.Version);
        Assert.Empty(now.State.Drops!);
    }

    [Fact]
    public void A_ground_larger_than_the_capacity_is_refused_and_nothing_is_written()
    {
        var store = SaveStore.Open(Db);
        store.Save("old", Heaped(SpatialSession.Start(Scenario("0.10.0", 0)), 5), 0);
        var before = store.LoadSpatial("old").Session.Result();

        var refused = Assert.Throws<ContractViolation>(() => store.MigrateToWorld("old", "new", World(capacity: 4)));
        Assert.Equal("SAVE_GROUND_FULL", refused.Code);
        Assert.Equal(before, store.LoadSpatial("old").Session.Result());
        Assert.Equal(SaveError.NotFound, Assert.Throws<SaveException>(() => store.LoadSpatial("new")).Error);
    }

    /// <summary>O chão no teto: o save cabe com folga, volta igual e o banco guarda só as últimas revisões.</summary>
    [Fact]
    public void Ten_thousand_drops_save_and_load_well_inside_the_size_limit()
    {
        const int Count = Looting.MaxCapacity - 2; // o que o slime-a vivo pode deixar fica reservado
        var s = Heaped(SpatialSession.Start(World()), Count);
        var store = SaveStore.Open(Db);
        store.Save("full", s, 0);
        var loaded = store.LoadSpatial("full").Session;
        Assert.Equal(s.State.Drops, loaded.State.Drops);
        Assert.InRange(SaveCodecV2.Write(loaded).Length, 1_000_000, SaveCodecV2.MaxBytes / 2);
    }
}
