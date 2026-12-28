using System.Security.Cryptography;
using System.Text;
using System.Text.Json.Nodes;
using Microsoft.Data.Sqlite;
using Rea.Contracts;
using Rea.Core.Rpg;
using Rea.Core.Spatial;
using Xunit;

namespace Rea.Persistence.Tests;

/// <summary>
/// LOTE058-A: save 0.16.0 (cenário 0.17.0) e a migração explícita dos saves 0.15.0 (inclusive o histórico do LOTE055-A) e 0.14.0,
/// com backup, o original intacto e a viagem em andamento suspensa.
/// </summary>
public sealed class LongTravelSaveTests : IDisposable
{
    private readonly string _folder = Directory.CreateTempSubdirectory("rea-long-travel-").FullName;

    private string Db => Path.Combine(_folder, "saves.db");

    public void Dispose() => Directory.Delete(_folder, recursive: true);

    private static byte[] Fixture(string name) => File.ReadAllBytes(Path.Combine(AppContext.BaseDirectory, "fixtures", name));

    private static byte[] Bytes(JsonNode document) => Encoding.UTF8.GetBytes(document.ToJsonString());

    private static string Hash(byte[] bytes) => Convert.ToHexStringLower(SHA256.HashData(bytes));

    private static SpatialSession Played(byte[] scenario, int ticks)
    {
        var script = ScenarioCodecV3.Parse(scenario).Commands.Select(c => (c.Tick, c.Command)).ToList();
        var bare = JsonNode.Parse(scenario)!.AsObject();
        (bare["commands"], bare["ticks"]) = (new JsonArray(), 0);
        var s = SpatialSession.Start(Bytes(bare));
        for (var tick = 0; tick < ticks; tick++)
        {
            foreach (var (_, command) in script.Where(c => c.Tick == tick))
            {
                s.Apply(command);
            }

            s.Tick();
        }

        return s;
    }

    private static void Ticks(SpatialSession s, int ticks)
    {
        for (var tick = 0; tick < ticks; tick++)
        {
            s.Tick();
        }
    }

    private static Body Hero(SpatialSession s) => s.State.Bodies[Field.Find(s.State, "hero")];

    private static Journey? Road(SpatialSession s) => s.State.Fighters![Field.Find(s.State, "hero")].Travel;

    private static string Written(SpatialSession s) => Encoding.UTF8.GetString(SaveCodecV2.Write(s));

    /// <summary>No meio da ida de 43,5 m, contornando a parede.</summary>
    private static SpatialSession Midway() => Played(Fixture("long-travel.json"), 100);

    /// <summary>A definição de um save com a viagem de longa distância: a mesma, só com a versão e o bloco da viagem.</summary>
    private static JsonObject Target(ReadOnlyMemory<byte> definition)
    {
        var target = JsonNode.Parse(definition.Span)!.AsObject();
        target["version"] = "0.17.0";
        target["travel"] = JsonNode.Parse(Fixture("long-travel.json"))!["travel"]!.DeepClone();
        return target;
    }

    private byte[] Payload(string slot)
    {
        using var connection = new SqliteConnection(new SqliteConnectionStringBuilder { DataSource = Db, Pooling = false }.ToString());
        connection.Open();
        using var command = connection.CreateCommand();
        command.CommandText = "SELECT payload FROM saves WHERE slot = $s ORDER BY revision DESC LIMIT 1";
        command.Parameters.AddWithValue("$s", slot);
        return (byte[])command.ExecuteScalar()!;
    }

    [Fact]
    public void A_long_travel_is_saved_and_goes_on_the_same()
    {
        var s = Midway();
        Assert.False(Road(s)!.Held);
        var store = SaveStore.Open(Db);
        store.Save("road", s, 0);
        var loaded = store.LoadSpatial("road").Session;
        Assert.Contains("\"version\":\"0.16.0\"", Written(loaded));
        Assert.Equal(s.Result(), loaded.Result());

        Ticks(s, 250);
        Ticks(loaded, 250);
        Assert.Null(Road(s));
        Assert.Equal(s.Result(), loaded.Result());
        Assert.Equal(loaded.Result(), loaded.Replay());
    }

    [Fact]
    public void A_long_travel_across_a_new_segment_loads_held_and_resumes()
    {
        var s = Midway();
        s.Roll();
        Ticks(s, 30);
        var store = SaveStore.Open(Db);
        store.Save("road", s, 0);
        var loaded = store.LoadSpatial("road").Session;
        Assert.Equal((1, Written(s)), (loaded.Segment, Written(loaded)));

        Assert.Null(Assert.IsType<TravelHeld>(Assert.Single(loaded.HoldTravel())).Problem);
        var at = (Hero(loaded).X, Hero(loaded).Y);
        Ticks(loaded, 90);
        Assert.Equal(at, (Hero(loaded).X, Hero(loaded).Y));

        loaded.Apply(new ResumeTravel("hero"));
        Ticks(loaded, 300);
        Assert.Null(Road(loaded));
        Assert.True(Math.Abs(Hero(loaded).X - 45_000_000) < 250_000 && Math.Abs(Hero(loaded).Y - 1_500_000) < 250_000);
        Assert.Equal(loaded.Result(), loaded.Replay());
        store.Save("road", loaded, 1);
        Assert.Equal(loaded.Result(), store.LoadSpatial("road").Session.Result());
    }

    /// <summary>Tudo o que a partida tem, menos os prazos, que passam a contar do tick 0.</summary>
    private static void Kept(SpatialSession old, SpatialSession now)
    {
        Assert.Equal((old.State.Random, old.State.Dropped), (now.State.Random, now.State.Dropped));
        Assert.Equal(old.State.Drops!.Select(d => (d.Number, d.Source, d.Item, d.Quantity, d.X, d.Y, d.Z)),
            now.State.Drops!.Select(d => (d.Number, d.Source, d.Item, d.Quantity, d.X, d.Y, d.Z)));
        foreach (var (was, one) in old.State.Combatants.Zip(now.State.Combatants))
        {
            Assert.Equal((was.Id, was.Gold, was.Health, was.Energy, was.Experience, was.Alive, was.Target),
                (one.Id, one.Gold, one.Health, one.Energy, one.Experience, one.Alive, one.Target));
            Assert.Equal(was.Abilities, one.Abilities);
            Assert.Equal(was.Belongings?.Holdings, one.Belongings?.Holdings);
            Assert.Equal(was.Journal?.Trades, one.Journal?.Trades);
            Assert.Equal(was.Journal?.Quests, one.Journal?.Quests);
        }

        Assert.Equal(old.State.Bodies.Select(b => (b.X, b.Y, b.Z, b.Heading)), now.State.Bodies.Select(b => (b.X, b.Y, b.Z, b.Heading)));
    }

    [Theory]
    [InlineData(230, false, false)] // ninguém viajando
    [InlineData(270, false, true)] // andando
    [InlineData(270, true, true)] // já suspensa
    public void A_travel_save_migrates_with_backup_and_any_journey_comes_held(int ticks, bool held, bool travelling)
    {
        var old = Played(Fixture("travel-fight.json"), ticks);
        if (held)
        {
            old.HoldTravel();
        }

        var store = SaveStore.Open(Db);
        store.Save("travel", old, 0);
        var original = Payload("travel");
        var definition = Bytes(Target(old.Definition));

        var migrated = store.MigrateToLongTravel("travel", "long-travel", definition);
        Assert.Contains("pre-long-travel", Path.GetFileName(migrated.Backup));
        Assert.True(File.Exists(migrated.Backup));
        Assert.Equal(original, Payload("travel"));

        var now = store.LoadSpatial("long-travel").Session;
        Assert.Equal(("travel", "0.15.0", Hash(original), 0L),
            (now.MigratedFrom!.Slot, now.MigratedFrom.Version, now.MigratedFrom.Sha256, now.State.Tick));
        Kept(store.LoadSpatial("travel").Session, now);
        Assert.Equal(travelling, Road(now) is not null);
        if (travelling)
        {
            var before = Road(store.LoadSpatial("travel").Session)!;
            Assert.Equal((before.X, before.Y, true), (Road(now)!.X, Road(now)!.Y, Road(now)!.Held));
            Assert.False(Hero(now).Moving);
            var at = (Hero(now).X, Hero(now).Y);
            Ticks(now, 60);
            Assert.Equal(at, (Hero(now).X, Hero(now).Y));
            now.Apply(new ResumeTravel("hero"));
            Ticks(now, 200);
            Assert.Null(Road(now));
        }

        Assert.Equal(now.Result(), now.Replay());
        Assert.Equal(SaveError.Conflict, Assert.Throws<SaveException>(() => store.MigrateToLongTravel("travel", "long-travel", definition)).Error);
        Assert.Equal("SAVE_ALREADY_LONG_TRAVEL",
            Assert.Throws<ContractViolation>(() => store.MigrateToLongTravel("long-travel", "again", definition)).Code);
    }

    [Fact]
    public void A_merchant_save_migrates_straight_to_the_long_travel()
    {
        var old = Played(Fixture("merchant-fight.json"), 226);
        var store = SaveStore.Open(Db);
        store.Save("merchant", old, 0);
        var original = Payload("merchant");

        store.MigrateToLongTravel("merchant", "long-travel", Bytes(Target(old.Definition)));
        var now = store.LoadSpatial("long-travel").Session;
        Assert.Equal(("0.14.0", "0.17.0"), (now.MigratedFrom!.Version, ResultCodecV3.VersionOf(now.Rules)));
        Kept(old, now);
        Assert.All(now.State.Fighters!, f => Assert.Null(f.Travel));
        Assert.Equal(original, Payload("merchant"));
        now.Apply(new MoveTo("hero", Hero(now).X, Hero(now).Y - 1_000_000));
        Ticks(now, 30);
        Assert.Equal(now.Result(), now.Replay());
    }

    /// <summary>O save 0.15.0 publicado do LOTE055-A (LOTE055-B-R3) entra pela via histórica e migra sem ser alterado.</summary>
    [Fact]
    public void The_published_historical_save_migrates_and_stays_as_it_was()
    {
        const string gaveUp = "a1e27d7700cd558630cb94c08ff4eb63f85194049d7d405534eacdf383231831";
        var published = Fixture("lot055a-attack-gave-up.json");
        Assert.Equal(gaveUp, Hash(published));
        var store = SaveStore.Open(Db);
        using (var connection = new SqliteConnection(new SqliteConnectionStringBuilder { DataSource = Db, Pooling = false }.ToString()))
        {
            connection.Open();
            using var command = connection.CreateCommand();
            command.CommandText = "INSERT INTO saves(slot, revision, payload, sha256) VALUES('old', 1, $p, $h)";
            command.Parameters.AddWithValue("$p", published);
            command.Parameters.AddWithValue("$h", gaveUp);
            command.ExecuteNonQuery();
        }

        var definition = Bytes(Target(Bytes(JsonNode.Parse(published)!["scenario"]!)));
        store.MigrateToLongTravel("old", "long-travel", definition);
        Assert.Equal(published, Payload("old"));
        var now = store.LoadSpatial("long-travel").Session;
        Assert.Equal(("0.15.0", gaveUp), (now.MigratedFrom!.Version, now.MigratedFrom.Sha256));
        Kept(store.LoadSpatial("old").Session, now);
        now.Apply(new Engage("hero", "slash"));
        Ticks(now, 90);
        Assert.Contains(now.Events.OfType<Damaged>(), d => d.TargetId == "slime-a");
        Assert.Equal(now.Result(), now.Replay());
    }

    [Fact]
    public void A_fallen_hero_keeps_only_the_time_left_to_return()
    {
        var yard = JsonNode.Parse(Fixture("travel-fight.json"))!.AsObject();
        (yard["commands"], yard["ticks"]) = (new JsonArray(), 0);
        var entities = yard["entities"]!.AsArray();
        entities.Remove(entities.First(e => (string)e!["id"]! == "friend"));
        entities.First(e => (string)e!["id"]! == "hero")!["attributes"]!["vitality"] = 1;
        entities.First(e => (string)e!["id"]! == "slime-a")!["attributes"]!["strength"] = 40;
        var old = SpatialSession.Start(Bytes(yard));
        var at = Field.Find(old.State, "hero");
        for (var tick = 0; tick < 900 && old.State.Combatants[at].Alive; tick++)
        {
            old.Tick();
        }

        Ticks(old, 10);
        var left = old.State.Combatants[at].Vitals!.Revive - old.State.Tick;
        Assert.True(!old.State.Combatants[at].Alive && left > 0, $"not waiting to return: {left}");
        var store = SaveStore.Open(Db);
        store.Save("travel", old, 0);

        store.MigrateToLongTravel("travel", "long-travel", Bytes(Target(old.Definition)));
        var now = store.LoadSpatial("long-travel").Session;
        Assert.Equal(left, now.State.Combatants[at].Vitals!.Revive);
        Ticks(now, (int)left + 1);
        Assert.True(now.State.Combatants[at].Alive);
    }

    [Fact]
    public void A_save_of_another_scenario_or_too_old_is_refused_and_nothing_is_written()
    {
        var store = SaveStore.Open(Db);
        var travel = Played(Fixture("travel-fight.json"), 270);
        store.Save("travel", travel, 0);
        store.Save("trainer", Played(Fixture("trainer-fight.json"), 20), 0);
        store.Save("taken", Midway(), 0);
        var (original, taken) = (Payload("travel"), Payload("taken"));

        void Refused(string code, string slot, Action<JsonObject> edit)
        {
            var target = Target(travel.Definition);
            edit(target);
            Assert.Equal(code, Assert.Throws<ContractViolation>(() => store.MigrateToLongTravel(slot, "new", Bytes(target))).Code);
            Assert.Equal(SaveError.NotFound, Assert.Throws<SaveException>(() => store.LoadSpatial("new")).Error);
        }

        Refused("SAVE_OTHER_SCENARIO", "trainer", _ => { });
        Refused("SAVE_OTHER_SCENARIO", "travel", d => d["seed"] = 1);
        Refused("SAVE_OTHER_SCENARIO", "travel", d => d["merchant"]!["offers"]![0]!["buy"] = 6);
        Refused("SAVE_OTHER_SCENARIO", "travel", d => d["world"]!["width"] = 48);
        Refused("SAVE_OTHER_SCENARIO", "travel", d =>
        {
            d["version"] = "0.16.0"; // o destino precisa ser a viagem de longa distância
            d["travel"]!["range"] = 30_000_000;
            d["travel"]!["search"] = 4000;
        });
        Refused("SCHEMA", "travel", d => d.Remove("travel"));
        Assert.Equal(SaveError.Conflict,
            Assert.Throws<SaveException>(() => store.MigrateToLongTravel("travel", "taken", Bytes(Target(travel.Definition)))).Error);
        Assert.Equal(original, Payload("travel"));
        Assert.Equal(taken, Payload("taken"));
        Assert.Empty(Directory.GetFiles(_folder, "*pre-long-travel*"));
    }

    [Theory]
    [InlineData("convert:before-backup")]
    [InlineData("convert:backup-unnamed")]
    [InlineData("convert:after-backup")]
    public void An_interrupted_migration_leaves_the_original_and_can_be_repeated(string point)
    {
        var old = Played(Fixture("travel-fight.json"), 270);
        SaveStore.Open(Db).Save("travel", old, 0);
        var original = Payload("travel");
        var definition = Bytes(Target(old.Definition));

        var broken = SaveStore.Open(Db, at =>
        {
            if (at == point)
            {
                throw new InvalidOperationException("interrupted");
            }
        });
        Assert.Throws<InvalidOperationException>(() => broken.MigrateToLongTravel("travel", "long-travel", definition));
        var store = SaveStore.Open(Db);
        Assert.Equal(SaveError.NotFound, Assert.Throws<SaveException>(() => store.LoadSpatial("long-travel")).Error);
        Assert.Equal(original, Payload("travel"));

        store.MigrateToLongTravel("travel", "long-travel", definition);
        Assert.True(Road(store.LoadSpatial("long-travel").Session)!.Held);
        Assert.Equal(original, Payload("travel"));
    }

    /// <summary>A origem 0.15.0 só existe no save 0.16.0: num save 0.15.0 ela continua recusada, como antes.</summary>
    [Fact]
    public void An_earlier_save_cannot_claim_to_come_from_a_travel_save()
    {
        var old = Played(Fixture("travel-fight.json"), 40);
        var document = JsonNode.Parse(SaveCodecV2.Write(old))!;
        document["migratedFrom"] = new JsonObject { ["version"] = "0.15.0", ["slot"] = "other", ["revision"] = 1, ["sha256"] = new string('a', 64) };
        Assert.Throws<SaveFormatException>(() => SaveCodecV2.Read(Bytes(document)));
    }
}
