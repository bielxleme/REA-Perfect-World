using System.Text;
using System.Text.Json.Nodes;
using Rea.Contracts;
using Rea.Core.Rpg;
using Rea.Core.Spatial;
using Xunit;

namespace Rea.Persistence.Tests;

/// <summary>
/// LOTE055-A: save 0.15.0 (cenário 0.16.0) com a viagem em andamento. O arquivo restaura o estado como estava; quem retoma o jogo
/// suspende a viagem e só a autoriza com resume-travel. A migração do save com mercadores (0.14.0) é explícita e tem backup.
/// </summary>
public sealed class TravelSaveTests : IDisposable
{
    private readonly string _folder = Directory.CreateTempSubdirectory("rea-travel-").FullName;

    private string Db => Path.Combine(_folder, "saves.db");

    public void Dispose() => Directory.Delete(_folder, recursive: true);

    private static byte[] Fixture(string name) => File.ReadAllBytes(Path.Combine(AppContext.BaseDirectory, "fixtures", name));

    private static byte[] Bytes(JsonNode document) => Encoding.UTF8.GetBytes(document.ToJsonString());

    private static SpatialSession Played(byte[] scenario, int ticks)
    {
        var script = ScenarioCodecV3.Parse(scenario).Commands.Select(c => (c.Tick, c.Command)).ToList();
        var bare = JsonNode.Parse(scenario)!.AsObject();
        (bare["commands"], bare["ticks"]) = (new JsonArray(), 0);
        var s = SpatialSession.Start(Bytes(bare));
        Play(s, script, ticks);
        return s;
    }

    private static void Play(SpatialSession s, List<(long Tick, RpgCommand Command)> script, int ticks)
    {
        for (var tick = 0; tick < ticks; tick++)
        {
            foreach (var (_, command) in script.Where(c => c.Tick == tick))
            {
                s.Apply(command);
            }

            s.Tick();
        }
    }

    private static Body Hero(SpatialSession s) => s.State.Bodies[Field.Find(s.State, "hero")];

    private static Journey? Road(SpatialSession s) => s.State.Fighters![Field.Find(s.State, "hero")].Travel;

    private static void Ticks(SpatialSession s, int ticks)
    {
        for (var tick = 0; tick < ticks; tick++)
        {
            s.Tick();
        }
    }

    /// <summary>A fixture até o meio da viagem longa que começa no tick 262.</summary>
    private static SpatialSession Midway() => Played(Fixture("travel-fight.json"), 270);

    private static string Written(SpatialSession s) => Encoding.UTF8.GetString(SaveCodecV2.Write(s));

    [Fact]
    public void The_save_restores_the_travel_exactly_and_the_continuation_is_the_same()
    {
        var s = Midway();
        Assert.False(Road(s)!.Held);
        Assert.True(Hero(s).Moving);
        var store = SaveStore.Open(Db);
        store.Save("road", s, 0);
        var loaded = store.LoadSpatial("road").Session;
        Assert.Equal(s.Result(), loaded.Result());
        Assert.Equal(Road(s), Road(loaded));
        Assert.Contains("\"version\":\"0.15.0\"", Written(loaded));

        Ticks(s, 40);
        Ticks(loaded, 40);
        Assert.Null(Road(s));
        Assert.Equal(s.Result(), loaded.Result());
        Assert.Equal(loaded.Result(), loaded.Replay());
    }

    [Fact]
    public void A_loaded_travel_is_held_until_resumed_and_survives_another_save_as_held()
    {
        var store = SaveStore.Open(Db);
        store.Save("road", Midway(), 0);
        var loaded = store.LoadSpatial("road").Session;

        var notice = Assert.IsType<TravelHeld>(Assert.Single(loaded.HoldTravel()));
        Assert.Null(notice.Problem);
        var at = (Hero(loaded).X, Hero(loaded).Y);
        Ticks(loaded, 90);
        Assert.Equal(at, (Hero(loaded).X, Hero(loaded).Y));
        Assert.Equal(loaded.Result(), loaded.Replay());

        store.Save("road", loaded, 1);
        var again = store.LoadSpatial("road").Session;
        Assert.True(Road(again)!.Held);
        Assert.Equal(Written(loaded), Written(again));
        Assert.IsType<TravelHeld>(Assert.Single(again.HoldTravel())); // o aviso se repete; o estado não muda
        Assert.Equal(Written(loaded), Written(again));

        again.Apply(new ResumeTravel("hero"));
        Ticks(again, 60);
        Assert.Null(Road(again));
        var body = Hero(again);
        Assert.True(Math.Abs(body.X - 1_500_000) < 250_000 && Math.Abs(body.Y - 6_000_000) < 250_000);
        Assert.Equal(again.Result(), again.Replay());
        store.Save("road", again, 2);
        Assert.Equal(again.Result(), store.LoadSpatial("road").Session.Result());
    }

    [Fact]
    public void Nothing_is_held_when_nobody_is_travelling()
    {
        var s = Played(Fixture("travel-fight.json"), 230);
        Assert.Null(Road(s));
        var before = Written(s);
        Assert.Empty(s.HoldTravel());
        Assert.Equal(before, Written(s));
    }

    [Fact]
    public void A_tampered_travel_is_refused()
    {
        var s = Midway();
        s.Roll();
        var save = JsonNode.Parse(SaveCodecV2.Write(s))!.AsObject();

        JsonObject Fighter(JsonNode document, string id) =>
            document["origin"]!["entities"]!.AsArray().First(e => (string)e!["id"]! == id)!["fighter"]!.AsObject();

        Assert.NotNull(Fighter(save, "hero")["travel"]);
        foreach (var edit in new Action<JsonNode>[]
        {
            d => Fighter(d, "hero").Remove("travel"),
            d => Fighter(d, "hero")["travel"]!["held"] = 1,
            d => Fighter(d, "hero")["travel"]!["held"] = true, // suspensa não anda
            d => Fighter(d, "hero")["travel"]!["x"] = -1,
            d => Fighter(d, "hero")["travel"]!.AsObject().Remove("stalls"),
            d => Fighter(d, "slime-b")["travel"] = Fighter(d, "hero")["travel"]!.DeepClone(), // criaturas não viajam
        })
        {
            var tampered = save.DeepClone();
            edit(tampered);
            Assert.Throws<SaveFormatException>(() => SaveCodecV2.Read(Bytes(tampered)));
        }
    }

    /// <summary>
    /// LOTE055-B-R2: o pátio com um objeto de 0,41 m que entra 15 cm sob o corpo do herói em (1,0; 3,5), como no ponto de retorno
    /// do Vale, e o slime-a calmo e longe do alcance.
    /// </summary>
    private static SpatialSession OnTheEdge()
    {
        var document = JsonNode.Parse(Fixture("travel-fight.json"))!.AsObject();
        (document["commands"], document["ticks"]) = (new JsonArray(), 0);
        document["terrain"]!["surfaces"]!.AsArray().Add(new JsonObject
        { ["x0"] = 500_000, ["y0"] = 3_650_000, ["x1"] = 1_900_000, ["y1"] = 4_150_000, ["axis"] = "none", ["h0"] = 411_000, ["h1"] = 411_000 });
        foreach (var (id, x, y) in new[] { ("hero", 1_000_000, 3_500_000), ("slime-a", 1_500_000, 800_000), ("friend", 6_500_000, 2_300_000) })
        {
            var entity = document["entities"]!.AsArray().First(e => (string)e!["id"]! == id)!;
            (entity["x"], entity["y"]) = (x, y);
            if (id == "slime-a")
            {
                (entity["behavior"]!["profile"], entity["behavior"]!["patrol"]) = ("reactive", 0);
            }
        }

        return SpatialSession.Start(Bytes(document));
    }

    /// <summary>
    /// Uma viagem suspensa com o corpo na beira, como a versão anterior também gravava (um destino à mesma altura), carrega
    /// igual: suspensa não calcula rota. Retomada, segue.
    /// </summary>
    [Fact]
    public void A_travel_held_on_the_edge_loads_as_saved_and_resumes()
    {
        var s = OnTheEdge();
        s.Apply(new MoveTo("hero", 1_400_000, 3_500_000));
        s.Tick();
        Assert.Single(s.HoldTravel());
        Assert.Equal(411_000, Hero(s).Z);
        Ticks(s, 30);
        var store = SaveStore.Open(Db);
        store.Save("edge", s, 0);
        var loaded = store.LoadSpatial("edge").Session;
        Assert.Equal(Written(s), Written(loaded));
        Assert.True(Road(loaded)!.Held);

        loaded.Apply(new ResumeTravel("hero"));
        Ticks(loaded, 30);
        Assert.Null(Road(loaded));
        Assert.Equal(loaded.Result(), loaded.Replay());
        store.Save("edge", loaded, 1);
        Assert.Equal(loaded.Result(), store.LoadSpatial("edge").Session.Result());
    }

    [Theory]
    [InlineData(1)] // ainda na beira
    [InlineData(30)] // já no chão, a caminho
    public void An_attack_leaving_the_edge_saves_loads_and_continues_the_same(int ticks)
    {
        var s = OnTheEdge();
        s.Apply(new SelectTarget("hero", "slime-a"));
        s.Apply(new Engage("hero", "slash"));
        Ticks(s, ticks);
        var store = SaveStore.Open(Db);
        store.Save("charge", s, 0);
        var loaded = store.LoadSpatial("charge").Session;
        Assert.Equal(s.Result(), loaded.Result());
        Ticks(s, 90);
        Ticks(loaded, 90);
        Assert.Equal(s.Result(), loaded.Result());
        Assert.Contains(loaded.Events.OfType<Damaged>(), d => d.TargetId == "slime-a");
    }

    /// <summary>A definição antiga no 0.16.0: a mesma, com o bloco da viagem.</summary>
    private static JsonObject Target(SpatialSession old)
    {
        var target = JsonNode.Parse(old.Definition.Span)!.AsObject();
        target["version"] = "0.16.0";
        target["travel"] = JsonNode.Parse(Fixture("travel-fight.json"))!["travel"]!.DeepClone();
        return target;
    }

    [Fact]
    public void A_merchant_save_migrates_with_backup_and_keeps_everything()
    {
        var old = Played(Fixture("merchant-fight.json"), 226);
        var store = SaveStore.Open(Db);
        store.Save("before", old, 0);
        var result = store.LoadSpatial("before").Session.Result();
        Assert.Equal(old.Result(), result);
        var definition = Bytes(Target(old));

        var migrated = store.MigrateToTravel("before", "travel", definition);
        Assert.Contains("pre-travel", Path.GetFileName(migrated.Backup));
        Assert.True(File.Exists(migrated.Backup));
        Assert.Equal(result, store.LoadSpatial("before").Session.Result());

        var now = store.LoadSpatial("travel").Session;
        Assert.Equal(("before", "0.14.0", 0L), (now.MigratedFrom!.Slot, now.MigratedFrom.Version, now.State.Tick));
        foreach (var (was, one) in old.State.Combatants.Zip(now.State.Combatants))
        {
            Assert.Equal(was.Abilities, one.Abilities);
            Assert.Equal(was.Belongings?.Holdings, one.Belongings?.Holdings);
            Assert.Equal((was.Gold, was.Health, was.Energy, was.Experience, was.Alive), (one.Gold, one.Health, one.Energy, one.Experience, one.Alive));
            Assert.Equal(was.Journal?.Trades, one.Journal?.Trades);
        }

        Assert.All(now.State.Fighters!, f => Assert.Null(f.Travel));
        now.Apply(new MoveTo("hero", Hero(now).X, Hero(now).Y - 1_000_000));
        Ticks(now, 30);
        Assert.Equal(now.Result(), now.Replay());
        Assert.Equal(SaveError.Conflict, Assert.Throws<SaveException>(() => store.MigrateToTravel("before", "travel", definition)).Error);
        Assert.Equal("SAVE_ALREADY_TRAVEL", Assert.Throws<ContractViolation>(() => store.MigrateToTravel("travel", "again", definition)).Code);
    }

    [Fact]
    public void A_save_before_the_merchants_or_of_another_scenario_is_refused_and_nothing_is_written()
    {
        var store = SaveStore.Open(Db);
        store.Save("trainer", Played(Fixture("trainer-fight.json"), 20), 0);
        var merchant = Played(Fixture("merchant-fight.json"), 20);
        store.Save("merchant", merchant, 0);

        void Refused(string code, string slot, Action<JsonObject> edit)
        {
            var target = Target(merchant);
            edit(target);
            Assert.Equal(code, Assert.Throws<ContractViolation>(() => store.MigrateToTravel(slot, "new", Bytes(target))).Code);
            Assert.Equal(SaveError.NotFound, Assert.Throws<SaveException>(() => store.LoadSpatial("new")).Error);
        }

        Refused("SAVE_OTHER_SCENARIO", "trainer", _ => { });
        Refused("SAVE_OTHER_SCENARIO", "merchant", d => d["seed"] = 1);
        Refused("SAVE_OTHER_SCENARIO", "merchant", d => d["merchant"]!["offers"]![0]!["buy"] = 6); // o preço não muda na migração
        Refused("SAVE_OTHER_SCENARIO", "merchant", d => d["lore"]!["npcs"]![0]!["name"] = "Outra");
        Refused("SCHEMA", "merchant", d => d.Remove("travel"));
    }
}
