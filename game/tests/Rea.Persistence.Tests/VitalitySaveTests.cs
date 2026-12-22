using System.Text;
using System.Text.Json.Nodes;
using Rea.Contracts;
using Rea.Core.Rpg;
using Rea.Core.Spatial;
using Xunit;

namespace Rea.Persistence.Tests;

/// <summary>
/// LOTE-050-A: save 0.12.0 (cenário 0.13.0) com a vitalidade de cada personagem, inclusive caído à espera da volta, e a migração
/// explícita das missões (save 0.11.0) com backup, sem perder nada e com os pontos desbloqueados do catálogo.
/// </summary>
public sealed class VitalitySaveTests : IDisposable
{
    private readonly string _folder = Directory.CreateTempSubdirectory("rea-vitality-").FullName;

    private string Db => Path.Combine(_folder, "saves.db");

    public void Dispose() => Directory.Delete(_folder, recursive: true);

    private static byte[] Fixture(string name) => File.ReadAllBytes(Path.Combine(AppContext.BaseDirectory, "fixtures", name));

    /// <summary>O roteiro de um cenário até <paramref name="ticks"/>, comando a comando, numa sessão começada sem roteiro.</summary>
    private static SpatialSession Played(byte[] scenario, int ticks)
    {
        var script = ScenarioCodecV3.Parse(scenario).Commands.Select(c => (c.Tick, c.Command)).ToList();
        var bare = JsonNode.Parse(scenario)!.AsObject();
        (bare["commands"], bare["ticks"]) = (new JsonArray(), 0);
        var s = SpatialSession.Start(Encoding.UTF8.GetBytes(bare.ToJsonString()));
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

    private static Combatant Hero(SpatialSession s) => s.State.Combatants[Field.Find(s.State, "hero")];

    private static void Wait(SpatialSession s, int ticks)
    {
        for (var i = 0; i < ticks; i++)
        {
            s.Tick();
        }
    }

    /// <summary>A definição das missões no 0.13.0: a mesma, com o bloco de vitalidade da fixture e a aproximação híbrida da Onda de Impacto.</summary>
    private static byte[] Target(SpatialSession old)
    {
        var target = JsonNode.Parse(old.Definition.Span)!.AsObject();
        target["version"] = "0.13.0";
        var shockWave = target["abilities"]!["entries"]!.AsArray().First(a => (string)a!["id"]! == "shock-wave")!.AsObject();
        shockWave["approachSelectedTarget"] = true;
        shockWave["approachMargin"] = 1_000_000;
        target["vitality"] = JsonNode.Parse(Fixture("vitality-fight.json"))!["vitality"]!.DeepClone();
        return Encoding.UTF8.GetBytes(target.ToJsonString());
    }

    [Fact]
    public void A_fallen_hero_saves_and_loads_and_returns_at_the_same_tick_as_without_the_save()
    {
        var straight = Played(Fixture("vitality-fight.json"), 120);
        var s = Played(Fixture("vitality-fight.json"), 60);
        Assert.Equal((false, 94L), (Hero(s).Alive, Hero(s).Vitals!.Revive));

        var store = SaveStore.Open(Db);
        store.Save("vitality", s, 0);
        var loaded = store.LoadSpatial("vitality").Session;
        Assert.Equal(s.Result(), loaded.Result());
        Assert.Contains("\"version\":\"0.12.0\"", Encoding.UTF8.GetString(SaveCodecV2.Write(loaded)));

        // Um segmento novo guarda o caído, com a hora da volta, na origem.
        loaded.Roll();
        store.Save("vitality", loaded, 1);
        var again = store.LoadSpatial("vitality").Session;
        Assert.Equal(loaded.Result(), again.Result());
        Wait(again, 60);
        Assert.True(Hero(again).Alive);
        Assert.True(JsonNode.DeepEquals(JsonNode.Parse(straight.Result())!["entities"], JsonNode.Parse(again.Result())!["entities"]));
        Assert.Equal(again.Result(), again.Replay());
    }

    [Fact]
    public void A_save_with_an_impossible_return_or_a_locked_haven_is_refused()
    {
        var s = Played(Fixture("vitality-fight.json"), 60);
        s.Roll();
        var save = JsonNode.Parse(SaveCodecV2.Write(s))!.AsObject();

        JsonNode Vitals(JsonNode document) => document["origin"]!["entities"]!.AsArray().First(e => (string)e!["id"]! == "hero")!["vitals"]!;

        foreach (var edit in new Action<JsonNode>[]
                 {
                     d => Vitals(d)["revive"] = 1000, // mais longe que o atraso permite
                     d => Vitals(d)["havens"] = new JsonArray("yard-camp", "yard-camp"),
                     d => Vitals(d)["havens"] = new JsonArray("yard-gate", "yard-camp"),
                     d => Vitals(d)["havens"] = new JsonArray("nowhere"),
                     d => Vitals(d)["havens"] = new JsonArray(),
                     d => d["origin"]!["entities"]!.AsArray().First(e => (string)e!["id"]! == "slime-a")!["vitals"] = Vitals(d).DeepClone(),
                 })
        {
            var tampered = save.DeepClone();
            edit(tampered);
            Assert.Throws<SaveFormatException>(() => SaveCodecV2.Read(Encoding.UTF8.GetBytes(tampered.ToJsonString())));
        }
    }

    [Fact]
    public void A_quests_save_migrates_to_vitality_with_backup_everything_kept_and_the_unlocked_havens()
    {
        var old = Played(Fixture("quests-fight.json"), 400);
        var store = SaveStore.Open(Db);
        store.Save("quests", old, 0);
        var before = store.LoadSpatial("quests").Session.Result();
        var definition = Target(old);

        var migrated = store.MigrateToVitality("quests", "vitality", definition);
        Assert.Contains("pre-vitality", Path.GetFileName(migrated.Backup));
        Assert.True(File.Exists(migrated.Backup));
        Assert.Equal(before, store.LoadSpatial("quests").Session.Result());

        var now = store.LoadSpatial("vitality").Session;
        Assert.Equal(("quests", "0.11.0", 0L), (now.MigratedFrom!.Slot, now.MigratedFrom.Version, now.State.Tick));
        Assert.Equal((old.State.Random, old.State.Dropped), (now.State.Random, now.State.Dropped));
        foreach (var (was, one) in old.State.Combatants.Zip(now.State.Combatants))
        {
            Assert.Equal(was.Belongings?.Holdings, one.Belongings?.Holdings);
            Assert.Equal((was.Gold, was.Health, was.Energy, was.Experience, was.Alive), (one.Gold, one.Health, one.Energy, one.Experience, one.Alive));
            Assert.Equal(was.Journal, one.Journal);
            Assert.Equal(one.Kind == Kind.Character ? new Vitals(0, ["yard-camp"]) : null, one.Vitals);
        }

        now.Tick();
        Assert.Equal(now.Result(), now.Replay());
        Assert.Equal(SaveError.Conflict, Assert.Throws<SaveException>(() => store.MigrateToVitality("quests", "vitality", definition)).Error);
        Assert.Equal("SAVE_ALREADY_VITALITY", Assert.Throws<ContractViolation>(() => store.MigrateToVitality("vitality", "again", definition)).Code);
    }

    [Fact]
    public void A_save_before_the_quests_or_of_another_scenario_is_refused_and_nothing_is_written()
    {
        var store = SaveStore.Open(Db);
        store.Save("world", Played(Fixture("world-fight.json"), 50), 0);
        var quests = Played(Fixture("quests-fight.json"), 50);
        store.Save("quests", quests, 0);
        var target = JsonNode.Parse(Target(quests))!.AsObject();
        var definition = Encoding.UTF8.GetBytes(target.ToJsonString());

        Assert.Equal("SAVE_OTHER_SCENARIO", Assert.Throws<ContractViolation>(() => store.MigrateToVitality("world", "new", definition)).Code);
        target["seed"] = 1;
        Assert.Equal("SAVE_OTHER_SCENARIO", Assert.Throws<ContractViolation>(() => store.MigrateToVitality("quests", "new", Encoding.UTF8.GetBytes(target.ToJsonString()))).Code);
        target["seed"] = JsonNode.Parse(quests.Definition.Span)!["seed"]!.DeepClone();
        target.Remove("vitality"); // um 0.13.0 sem o bloco nem chega a ser cenário
        Assert.Equal("SCHEMA", Assert.Throws<ContractViolation>(() => store.MigrateToVitality("quests", "new", Encoding.UTF8.GetBytes(target.ToJsonString()))).Code);
        Assert.Equal(SaveError.NotFound, Assert.Throws<SaveException>(() => store.LoadSpatial("new")).Error);
    }
}
