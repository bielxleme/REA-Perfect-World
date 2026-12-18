using System.Text;
using System.Text.Json.Nodes;
using Rea.Contracts;
using Rea.Core.Rpg;
using Rea.Core.Spatial;
using Xunit;

namespace Rea.Persistence.Tests;

/// <summary>LOTE-045-B: save 0.3.0 com estado vertical e migração explícita do espaço plano (0.2.0) para o terreno.</summary>
public sealed class TerrainSaveTests : IDisposable
{
    private readonly string _folder = Directory.CreateTempSubdirectory("rea-terrain-").FullName;

    private string Db => Path.Combine(_folder, "saves.db");

    public void Dispose() => Directory.Delete(_folder, recursive: true);

    private static byte[] Fixture(string name) => File.ReadAllBytes(Path.Combine(AppContext.BaseDirectory, "fixtures", name));

    private static SaveError Refused(Action action) => Assert.Throws<SaveException>(action).Error;

    /// <summary>Herói que anda para a rampa (x 3–5), sobe e salta: salvo no meio do salto.</summary>
    private static SpatialSession Airborne()
    {
        var session = SpatialSession.Start(Fixture("terrain-idle.json"));
        session.Apply(new Steer("hero", 0));
        for (var i = 0; i < 25; i++)
        {
            session.Tick();
        }

        session.Apply(new Jump("hero"));
        for (var i = 0; i < 4; i++)
        {
            session.Tick();
        }

        Assert.False(session.State.Bodies[0].Grounded);
        Assert.NotEqual(0, session.State.Bodies[0].Vz);
        return session;
    }

    [Fact]
    public void Vertical_state_is_saved_and_resumed_identically()
    {
        var session = Airborne();
        var store = SaveStore.Open(Db);
        store.Save("t", session, 0);
        var loaded = SaveStore.Open(Db).LoadSpatial("t").Session;
        Assert.Equal(session.State, loaded.State, new StateComparer());
        Assert.Equal(session.Result(), loaded.Result());
        for (var i = 0; i < 40; i++)
        {
            session.Tick();
            loaded.Tick();
            Assert.Equal(session.Result(), loaded.Result());
        }

        Assert.True(loaded.State.Bodies[0].Grounded);
        Assert.Contains("\"version\":\"0.3.0\"", Encoding.UTF8.GetString(SaveCodecV2.Write(session)));
    }

    [Fact]
    public void A_save_taken_after_a_segment_roll_keeps_height_and_velocity()
    {
        var session = Airborne();
        session.Roll();
        var store = SaveStore.Open(Db);
        store.Save("t", session, 0);
        var loaded = store.LoadSpatial("t").Session;
        Assert.Equal(1, loaded.Segment);
        Assert.Equal(session.Origin.Bodies, loaded.Origin.Bodies);
        Assert.Equal(session.Result(), loaded.Result());
    }

    [Fact]
    public void Tampered_vertical_state_is_refused()
    {
        var text = Encoding.UTF8.GetString(SaveCodecV2.Write(Airborne()));
        var node = JsonNode.Parse(text)!;
        node["state"]!["entities"]![0]!["z"] = 1;
        Assert.Throws<SaveFormatException>(() => SaveCodecV2.Read(Encoding.UTF8.GetBytes(node.ToJsonString())));
        node = JsonNode.Parse(text)!;
        node["version"] = "0.2.0";
        Assert.Throws<SaveFormatException>(() => SaveCodecV2.Read(Encoding.UTF8.GetBytes(node.ToJsonString())));
    }

    [Fact]
    public void A_flat_save_migrates_to_the_terrain_world_in_another_slot_leaving_the_original()
    {
        var store = SaveStore.Open(Db);
        var flat = SpatialSession.Start(Fixture("field-idle.json"));
        flat.Apply(new Steer("hero", 20));
        for (var i = 0; i < 40; i++)
        {
            flat.Tick();
        }

        flat.Apply(new Stop("hero"));
        flat.Tick();
        store.Save("field", flat, 0);
        var before = store.LoadSpatial("field").Session.Result();
        var migrated = store.MigrateToTerrain("field", "terrain", Fixture("terrain-idle.json"));
        Assert.Equal(1, migrated.Revision);
        Assert.True(File.Exists(migrated.Backup));
        Assert.Equal(before, store.LoadSpatial("field").Session.Result());
        var terrain = store.LoadSpatial("terrain").Session;
        Assert.NotNull(terrain.Rules.Physics);
        Assert.Equal("field", terrain.MigratedFrom!.Slot);
        Assert.Equal("0.2.0", terrain.MigratedFrom.Version);
        Assert.Equal(flat.State.Bodies[0].X, terrain.State.Bodies[0].X);
        Assert.True(terrain.State.Bodies[0].Grounded);
        Assert.Equal(SaveError.Conflict, Refused(() => store.MigrateToTerrain("field", "terrain", Fixture("terrain-idle.json"))));
        Assert.Equal(SaveError.NotFound, Refused(() => store.MigrateToTerrain("nothing", "other", Fixture("terrain-idle.json"))));
        // Um save que já é do terreno não migra de novo.
        Assert.Throws<ContractViolation>(() => store.MigrateToTerrain("terrain", "again", Fixture("terrain-idle.json")));
    }

    [Fact]
    public void Migration_is_refused_when_the_body_would_land_inside_a_wall()
    {
        var store = SaveStore.Open(Db);
        var flat = SpatialSession.Start(Fixture("field-idle.json"));
        store.Save("field", flat, 0);
        var target = JsonNode.Parse(Fixture("terrain-idle.json"))!.AsObject();
        // Uma torre de 5 m sobre o herói (1,5; 1,5) não é transponível: sobe-se nela, mas a sobreposição com criatura não.
        target["entities"]![1]!["x"] = target["entities"]![0]!["x"]!.DeepClone();
        target["entities"]![1]!["y"] = target["entities"]![0]!["y"]!.DeepClone();
        var flatBody = JsonNode.Parse(Fixture("field-idle.json"))!.AsObject();
        flatBody["entities"]![1]!["x"] = flatBody["entities"]![0]!["x"]!.DeepClone();
        flatBody["entities"]![1]!["y"] = flatBody["entities"]![0]!["y"]!.DeepClone();
        var overlapped = SpatialSession.Start(Encoding.UTF8.GetBytes(flatBody.ToJsonString()));
        store.Save("overlap", overlapped, 0);
        Assert.Throws<RpgViolation>(() => store.MigrateToTerrain("overlap", "terrain", Encoding.UTF8.GetBytes(target.ToJsonString())));
    }

    private sealed class StateComparer : IEqualityComparer<SpatialState>
    {
        public bool Equals(SpatialState? a, SpatialState? b) =>
            a is not null && b is not null && a.Tick == b.Tick && a.Random == b.Random && a.Bodies.SequenceEqual(b.Bodies);

        public int GetHashCode(SpatialState state) => state.Tick.GetHashCode();
    }
}
