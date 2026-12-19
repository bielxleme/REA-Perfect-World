using System.Text;
using System.Text.Json.Nodes;
using Rea.Contracts;
using Rea.Core.Rpg;
using Rea.Core.Spatial;
using Xunit;

namespace Rea.Persistence.Tests;

/// <summary>LOTE-046-C: save 0.4.0 com o estado comportamental e migração explícita do terreno (0.3.0).</summary>
public sealed class BehaviourSaveTests : IDisposable
{
    private readonly string _folder = Directory.CreateTempSubdirectory("rea-behaviour-").FullName;

    private string Db => Path.Combine(_folder, "saves.db");

    public void Dispose() => Directory.Delete(_folder, recursive: true);

    private static byte[] Terrain() => File.ReadAllBytes(Path.Combine(AppContext.BaseDirectory, "fixtures", "terrain-idle.json"));

    /// <summary>A fixture do terreno em 0.5.0: slime-a agressivo, slime-b reativo.</summary>
    private static byte[] Behaving(long respawn = 120, Action<JsonNode>? edit = null)
    {
        var document = JsonNode.Parse(Terrain())!;
        document["version"] = "0.5.0";
        foreach (var (index, profile) in new[] { (1, "aggressive"), (2, "reactive") })
        {
            document["entities"]![index]!["behavior"] = new JsonObject
            {
                ["profile"] = profile, ["perception"] = 6_000_000, ["attackRange"] = 1_500_000,
                ["patrol"] = 1_000_000, ["leash"] = 8_000_000, ["respawn"] = respawn,
            };
        }

        edit?.Invoke(document);
        return Encoding.UTF8.GetBytes(document.ToJsonString());
    }

    private static void Ticks(SpatialSession session, int ticks)
    {
        for (var i = 0; i < ticks; i++)
        {
            session.Tick();
        }
    }

    private static void Same(SpatialSession expected, SpatialSession actual, int ticks)
    {
        Assert.Equal(expected.Result(), actual.Result());
        for (var i = 0; i < ticks; i++)
        {
            expected.Tick();
            actual.Tick();
            Assert.Equal(expected.Result(), actual.Result());
        }
    }

    [Fact]
    public void A_save_in_the_middle_of_a_chase_continues_exactly_like_the_uninterrupted_session()
    {
        var session = SpatialSession.Start(Behaving());
        session.Apply(new Steer("hero", 0));
        Ticks(session, 10);
        Assert.Contains(session.State.Minds!, m => m is { Mode: Mode.Chase or Mode.Attack });
        var store = SaveStore.Open(Db);
        store.Save("t", session, 0);
        Assert.Contains("\"version\":\"0.4.0\"", Encoding.UTF8.GetString(SaveCodecV2.Write(session)));
        var loaded = SaveStore.Open(Db).LoadSpatial("t").Session;
        Assert.Equal(session.State.Minds, loaded.State.Minds);
        Same(session, loaded, 300);
    }

    [Fact]
    public void A_save_during_the_respawn_count_resumes_it_without_real_time()
    {
        var session = SpatialSession.Start(Behaving());
        session.Apply(new SelectTarget("hero", "slime-a"));
        session.Apply(new Cast("hero", "bolt"));
        Ticks(session, 30);
        Assert.False(session.State.Combatants[1].Alive);
        var due = session.State.Minds![1]!.Until;
        var store = SaveStore.Open(Db);
        store.Save("t", session, 0);
        var loaded = store.LoadSpatial("t").Session;
        Assert.Equal(session.State.Tick, loaded.State.Tick);
        Assert.Equal(due, loaded.State.Minds![1]!.Until);
        Same(session, loaded, 200);
        Assert.True(loaded.State.Combatants[1].Alive);
    }

    [Fact]
    public void A_segment_roll_keeps_the_minds()
    {
        var session = SpatialSession.Start(Behaving());
        Ticks(session, 45);
        session.Roll();
        var store = SaveStore.Open(Db);
        store.Save("t", session, 0);
        var loaded = store.LoadSpatial("t").Session;
        Assert.Equal(session.Origin.Minds, loaded.Origin.Minds);
        Same(session, loaded, 120);
    }

    [Theory]
    [InlineData("mode", "defeated")]
    [InlineData("mode", "sleeping")]
    [InlineData("profile", "passive")]
    public void A_tampered_mind_is_refused(string field, string value)
    {
        var session = SpatialSession.Start(Behaving());
        session.Roll(); // a origem passa a ser confiada: os invariantes precisam valer
        var node = JsonNode.Parse(SaveCodecV2.Write(session))!;
        node["origin"]!["entities"]![1]!["mind"]![field] = value;
        Assert.Throws<SaveFormatException>(() => SaveCodecV2.Read(Encoding.UTF8.GetBytes(node.ToJsonString())));
    }

    [Fact]
    public void A_terrain_save_migrates_to_behaviour_with_a_backup_leaving_the_original()
    {
        var store = SaveStore.Open(Db);
        var terrain = SpatialSession.Start(Terrain());
        terrain.Apply(new Steer("hero", 0));
        Ticks(terrain, 25);
        terrain.Apply(new Stop("hero"));
        terrain.Tick();
        store.Save("region", terrain, 0);
        var before = store.LoadSpatial("region").Session.Result();
        var migrated = store.MigrateToBehaviour("region", "behaviour", Behaving());
        Assert.Equal(1, migrated.Revision);
        Assert.True(File.Exists(migrated.Backup));
        Assert.Contains("pre-behavior", Path.GetFileName(migrated.Backup));
        Assert.Equal(before, store.LoadSpatial("region").Session.Result());
        var after = store.LoadSpatial("behaviour").Session;
        Assert.NotNull(after.Rules.Autonomy);
        Assert.Equal(("region", "0.3.0"), (after.MigratedFrom!.Slot, after.MigratedFrom.Version));
        Assert.Equal(0, after.State.Tick);
        Assert.Equal(terrain.State.Random, after.State.Random);
        Assert.Equal(terrain.State.Bodies.Select(b => (b.X, b.Y, b.Z)), after.State.Bodies.Select(b => (b.X, b.Y, b.Z)));
        Assert.Equal(terrain.State.Combatants.Select(c => (c.Health, c.Energy, c.Experience)), after.State.Combatants.Select(c => (c.Health, c.Energy, c.Experience)));
        Assert.Null(after.State.Minds![0]);
        Assert.Equal(Mode.Idle, after.State.Minds[1]!.Mode);
        Ticks(after, 60);
        Assert.Equal(SaveError.Conflict, Assert.Throws<SaveException>(() => store.MigrateToBehaviour("region", "behaviour", Behaving())).Error);
        Assert.Throws<ContractViolation>(() => store.MigrateToBehaviour("behaviour", "again", Behaving()));
    }

    [Fact]
    public void Migration_needs_the_same_scenario()
    {
        var store = SaveStore.Open(Db);
        store.Save("region", SpatialSession.Start(Terrain()), 0);
        var other = Behaving(edit: n => n["entities"]![1]!["attributes"]!["vitality"] = 50);
        Assert.Throws<ContractViolation>(() => store.MigrateToBehaviour("region", "other", other));
        Assert.Equal(SaveError.NotFound, Assert.Throws<SaveException>(() => store.LoadSpatial("other")).Error);
    }

    [Fact]
    public void A_slot_keeps_one_save_version()
    {
        var store = SaveStore.Open(Db);
        var (terrain, behaving) = (SpatialSession.Start(Terrain()), SpatialSession.Start(Behaving()));
        store.Save("old", terrain, 0);
        store.Save("new", behaving, 0);
        Assert.Equal(SaveError.Incompatible, Assert.Throws<SaveException>(() => store.Save("old", behaving, 1)).Error);
        Assert.Equal(SaveError.Incompatible, Assert.Throws<SaveException>(() => store.Save("new", terrain, 1)).Error);
        Assert.Equal(terrain.Result(), store.LoadSpatial("old").Session.Result());
    }
}
