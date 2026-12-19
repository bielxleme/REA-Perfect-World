using System.Text;
using System.Text.Json.Nodes;
using Rea.Contracts;
using Rea.Core.Rpg;
using Rea.Core.Spatial;
using Xunit;

namespace Rea.Persistence.Tests;

/// <summary>LOTE-047-A: save 0.5.0 com golpe e ordem em andamento, e migração explícita do comportamento (0.4.0).</summary>
public sealed class CombatSaveTests : IDisposable
{
    private readonly string _folder = Directory.CreateTempSubdirectory("rea-combat-").FullName;

    private string Db => Path.Combine(_folder, "saves.db");

    public void Dispose() => Directory.Delete(_folder, recursive: true);

    private static JsonNode Behaving()
    {
        var document = JsonNode.Parse(File.ReadAllBytes(Path.Combine(AppContext.BaseDirectory, "fixtures", "terrain-idle.json")))!;
        document["version"] = "0.5.0";
        foreach (var (index, profile) in new[] { (1, "aggressive"), (2, "reactive") })
        {
            document["entities"]![index]!["behavior"] = new JsonObject
            {
                ["profile"] = profile, ["perception"] = 6_000_000, ["attackRange"] = 1_500_000,
                ["patrol"] = 1_000_000, ["leash"] = 8_000_000, ["respawn"] = 60,
            };
        }

        return document;
    }

    private static byte[] Old() => Encoding.UTF8.GetBytes(Behaving().ToJsonString());

    private static byte[] Fighting(Action<JsonNode>? edit = null)
    {
        var document = Behaving();
        document["version"] = "0.6.0";
        document["attacks"] = new JsonArray(
            new JsonObject { ["id"] = "slash", ["style"] = "melee", ["windup"] = 8, ["recovery"] = 10, ["interval"] = 30, ["range"] = 1_600_000 },
            new JsonObject { ["id"] = "shot", ["style"] = "ranged", ["windup"] = 12, ["recovery"] = 8, ["interval"] = 40, ["range"] = 8_000_000 });
        foreach (var entity in document["entities"]!.AsArray())
        {
            entity!["attacks"] = new JsonArray("slash", "shot");
        }

        edit?.Invoke(document);
        return Encoding.UTF8.GetBytes(document.ToJsonString());
    }

    /// <summary>O herói com uma ordem contra a primeira criatura.</summary>
    private static SpatialSession Ordered(string attack)
    {
        var session = SpatialSession.Start(Fighting());
        session.Apply(new SelectTarget("hero", "slime-a"));
        session.Apply(new Engage("hero", attack));
        return session;
    }

    [Theory]
    [InlineData("shot", false)]
    [InlineData("slash", false)]
    [InlineData("shot", true)]
    [InlineData("slash", true)]
    public void Saving_on_every_tick_of_a_fight_changes_nothing(string attack, bool roll)
    {
        // 60 cortes seguidos: preparação, o próprio tick do impacto, recuperação, derrota e ressurgimento.
        var (whole, resumed) = (Ordered(attack), Ordered(attack));
        var store = SaveStore.Open(Db);
        long revision = 0;
        var stages = new HashSet<Stage>();
        for (var tick = 0; tick < 60; tick++)
        {
            whole.Tick();
            resumed.Tick();
            if (roll)
            {
                whole.Roll();
                resumed.Roll();
            }

            stages.Add(resumed.State.Fighters![0].Stage);
            revision = store.Save("t", resumed, revision);
            resumed = store.LoadSpatial("t").Session;
            Assert.Equal(whole.State.Fighters, resumed.State.Fighters);
            Assert.Equal(whole.Result(), resumed.Result());
        }

        Assert.Contains(Stage.Windup, stages);
        Assert.Contains(Stage.Recovery, stages);
        Assert.Contains("\"version\":\"0.5.0\"", Encoding.UTF8.GetString(SaveCodecV2.Write(resumed)));
        for (var i = 0; i < 150; i++)
        {
            whole.Tick();
            resumed.Tick();
        }

        Assert.Equal(whole.Result(), resumed.Result());
    }

    private static SpatialSession Preparing()
    {
        var session = Ordered("shot");
        for (var i = 0; i < 300 && session.State.Fighters![0].Stage != Stage.Windup; i++)
        {
            session.Tick();
        }

        Assert.Equal(Stage.Windup, session.State.Fighters![0].Stage);
        return session;
    }

    [Fact]
    public void Loading_twice_in_the_windup_gives_the_damage_and_the_reward_once_each_time()
    {
        var store = SaveStore.Open(Db);
        store.Save("t", Preparing(), 0);
        for (var time = 0; time < 2; time++)
        {
            var loaded = store.LoadSpatial("t").Session;
            var due = loaded.State.Fighters![0].Until;
            var events = new List<RpgEvent>();
            while (loaded.State.Tick <= due)
            {
                events.AddRange(loaded.Tick());
            }

            Assert.Single(events.OfType<Damaged>(), e => e.EntityId == "hero");
            Assert.Equal(events.OfType<Defeated>().Count(e => e.EntityId != "hero"), events.OfType<Gained>().Count());
        }
    }

    [Theory]
    [InlineData("stage", "\"none\"")]
    [InlineData("stage", "\"flying\"")]
    [InlineData("attack", "\"kick\"")]
    [InlineData("target", "\"hero\"")]
    [InlineData("targetLife", "7")]
    [InlineData("until", "999")]
    public void A_tampered_fighter_is_refused(string field, string value)
    {
        var session = Preparing();
        session.Roll(); // a origem passa a ser confiada: os invariantes precisam valer
        var node = JsonNode.Parse(SaveCodecV2.Write(session))!;
        node["origin"]!["entities"]![0]!["fighter"]![field] = JsonNode.Parse(value);
        Assert.Throws<SaveFormatException>(() => SaveCodecV2.Read(Encoding.UTF8.GetBytes(node.ToJsonString())));
    }

    [Fact]
    public void A_behaviour_save_migrates_with_a_backup_leaving_the_original()
    {
        var store = SaveStore.Open(Db);
        var old = SpatialSession.Start(Old());
        for (var i = 0; i < 50; i++)
        {
            old.Tick();
        }

        store.Save("valley", old, 0);
        var before = store.LoadSpatial("valley").Session.Result();
        var migrated = store.MigrateToCombat("valley", "combat", Fighting());
        Assert.True(File.Exists(migrated.Backup));
        Assert.Contains("pre-combat", Path.GetFileName(migrated.Backup));
        Assert.Equal(before, store.LoadSpatial("valley").Session.Result());

        var after = store.LoadSpatial("combat").Session;
        Assert.Equal(("valley", "0.4.0", 0L), (after.MigratedFrom!.Slot, after.MigratedFrom.Version, after.State.Tick));
        Assert.Equal(old.State.Random, after.State.Random);
        Assert.Equal(old.State.Combatants.Select(c => (c.Health, c.Energy, c.Experience, c.Target)), after.State.Combatants.Select(c => (c.Health, c.Energy, c.Experience, c.Target)));
        Assert.Equal(old.State.Bodies.Select(b => (b.X, b.Y, b.Z)), after.State.Bodies.Select(b => (b.X, b.Y, b.Z)));
        Assert.Equal(old.State.Minds!.Select(m => m?.Mode), after.State.Minds!.Select(m => m?.Mode));
        Assert.All(after.State.Fighters!, f => Assert.Equal(Fighter.Fresh, f));
        for (var i = 0; i < 100; i++)
        {
            after.Tick();
        }

        Assert.Equal(after.Result(), after.Replay());
        Assert.Equal(SaveError.Conflict, Assert.Throws<SaveException>(() => store.MigrateToCombat("valley", "combat", Fighting())).Error);
        Assert.Throws<ContractViolation>(() => store.MigrateToCombat("combat", "again", Fighting()));
        var other = Fighting(n => n["entities"]![1]!["attributes"]!["vitality"] = 50);
        Assert.Throws<ContractViolation>(() => store.MigrateToCombat("valley", "other", other));
        Assert.Equal(SaveError.Incompatible, Assert.Throws<SaveException>(() => store.Save("valley", after, 1)).Error);
    }
}
