using System.Text;
using System.Text.Json.Nodes;
using Rea.Contracts;
using Rea.Core.Rpg;
using Rea.Core.Spatial;
using Xunit;

namespace Rea.Persistence.Tests;

/// <summary>
/// LOTE052: save 0.13.0 (cenário 0.14.0) com o que foi aprendido, e a migração explícita da vitalidade (save 0.12.0) com backup, que
/// mantém habilidades, Ouro, itens e diário. Um save 0.12.0 continua carregando no próprio cenário sem mudança.
/// </summary>
public sealed class TrainerSaveTests : IDisposable
{
    private readonly string _folder = Directory.CreateTempSubdirectory("rea-trainer-").FullName;

    private string Db => Path.Combine(_folder, "saves.db");

    public void Dispose() => Directory.Delete(_folder, recursive: true);

    private static byte[] Fixture(string name) => File.ReadAllBytes(Path.Combine(AppContext.BaseDirectory, "fixtures", name));

    private static byte[] Bytes(JsonNode document) => Encoding.UTF8.GetBytes(document.ToJsonString());

    private static SpatialSession Played(byte[] scenario, int ticks, params (long Tick, RpgCommand Command)[] extra)
    {
        var script = ScenarioCodecV3.Parse(scenario).Commands.Select(c => (c.Tick, c.Command)).Concat(extra).ToList();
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

    private static Combatant Hero(SpatialSession s) => s.State.Combatants[Field.Find(s.State, "hero")];

    /// <summary>A definição da vitalidade no 0.14.0: a mesma, com a instrutora, a conversa e as ofertas da fixture.</summary>
    private static JsonObject Target(SpatialSession old)
    {
        var (target, source) = (JsonNode.Parse(old.Definition.Span)!.AsObject(), JsonNode.Parse(Fixture("trainer-fight.json"))!);
        target["version"] = "0.14.0";
        target["lore"]!["npcs"]!.AsArray().Add(source["lore"]!["npcs"]![2]!.DeepClone());
        target["lore"]!["dialogues"]!.AsArray().Add(source["lore"]!["dialogues"]![2]!.DeepClone());
        target["trainer"] = source["trainer"]!.DeepClone();
        target["entities"]![0]!["abilities"] = new JsonArray("power-strike"); // quem começa agora sabe menos; quem vem de um save, não
        return target;
    }

    [Fact]
    public void What_was_learned_and_paid_survives_the_save_and_a_new_segment()
    {
        var straight = Played(Fixture("trainer-fight.json"), 210);
        var s = Played(Fixture("trainer-fight.json"), 185);
        Assert.Equal(["power-strike", "energy-burst", "fortify", "weaken", "lasting-wound"], Hero(s).Abilities!);
        var store = SaveStore.Open(Db);
        store.Save("trainer", s, 0);
        var loaded = store.LoadSpatial("trainer").Session;
        Assert.Equal(s.Result(), loaded.Result());
        Assert.Contains("\"version\":\"0.13.0\"", Encoding.UTF8.GetString(SaveCodecV2.Write(loaded)));

        loaded.Roll();
        store.Save("trainer", loaded, 1);
        var again = store.LoadSpatial("trainer").Session;
        Assert.Equal((Hero(s).Gold, 5), (Hero(again).Gold, Hero(again).Abilities!.Count));
        again.Apply(new SelectTarget("hero", "slime-b"));
        again.Apply(new Invoke("hero", "weaken")); // aprendida: já não é recusada
        again.Tick();
        Assert.Equal(again.Result(), again.Replay());
        Assert.Equal(Hero(straight).Abilities!, Hero(again).Abilities!);
    }

    [Fact]
    public void A_save_with_a_repeated_or_unknown_ability_is_refused()
    {
        var s = Played(Fixture("trainer-fight.json"), 185);
        s.Roll();
        var save = JsonNode.Parse(SaveCodecV2.Write(s))!.AsObject();
        foreach (var name in new[] { "weaken", "flight" })
        {
            var tampered = save.DeepClone();
            tampered["origin"]!["entities"]!.AsArray().First(e => (string)e!["id"]! == "hero")!["abilities"]!.AsArray().Add(name);
            Assert.Throws<SaveFormatException>(() => SaveCodecV2.Read(Bytes(tampered)));
        }
    }

    [Fact]
    public void A_vitality_save_migrates_with_backup_and_keeps_every_ability_gold_item_and_quest()
    {
        var old = Played(Fixture("vitality-fight.json"), 300);
        var store = SaveStore.Open(Db);
        store.Save("vitality", old, 0);
        var before = store.LoadSpatial("vitality").Session.Result(); // o 0.12.0 carrega como antes
        Assert.Equal(old.Result(), before);
        var definition = Bytes(Target(old));

        var migrated = store.MigrateToTrainer("vitality", "trainer", definition);
        Assert.Contains("pre-trainer", Path.GetFileName(migrated.Backup));
        Assert.True(File.Exists(migrated.Backup));
        Assert.Equal(before, store.LoadSpatial("vitality").Session.Result());

        var now = store.LoadSpatial("trainer").Session;
        Assert.Equal(("vitality", "0.12.0", 0L), (now.MigratedFrom!.Slot, now.MigratedFrom.Version, now.State.Tick));
        Assert.True(Hero(old).Abilities!.Count > 1);
        foreach (var (was, one) in old.State.Combatants.Zip(now.State.Combatants))
        {
            Assert.Equal(was.Abilities, one.Abilities);
            Assert.Equal(was.Belongings?.Holdings, one.Belongings?.Holdings);
            Assert.Equal((was.Gold, was.Health, was.Energy, was.Experience, was.Alive), (one.Gold, one.Health, one.Energy, one.Experience, one.Alive));
            Assert.Equal(was.Journal?.Quests, one.Journal?.Quests);
        }

        now.Tick();
        Assert.Equal(now.Result(), now.Replay());
        Assert.Equal(SaveError.Conflict, Assert.Throws<SaveException>(() => store.MigrateToTrainer("vitality", "trainer", definition)).Error);
        Assert.Equal("SAVE_ALREADY_TRAINER", Assert.Throws<ContractViolation>(() => store.MigrateToTrainer("trainer", "again", definition)).Code);
    }

    [Fact]
    public void A_hero_standing_where_the_instructor_now_is_moves_aside()
    {
        // Anda quase um metro antes de salvar: no lugar de partida, o próprio cenário novo já recusaria o instrutor.
        var scenario = JsonNode.Parse(Fixture("vitality-fight.json"))!;
        scenario["commands"] = new JsonArray();
        var old = Played(Bytes(scenario), 6, (0, new Steer("hero", 128)), (5, new Stop("hero")));
        var target = Target(old);
        var body = old.State.Bodies[Field.Find(old.State, "hero")];
        (target["lore"]!["npcs"]![2]!["x"], target["lore"]!["npcs"]![2]!["y"]) = (body.X, body.Y);
        var store = SaveStore.Open(Db);
        store.Save("vitality", old, 0);
        store.MigrateToTrainer("vitality", "trainer", Bytes(target));
        var now = store.LoadSpatial("trainer").Session;
        var moved = now.State.Bodies[Field.Find(now.State, "hero")];
        Assert.NotEqual((body.X, body.Y), (moved.X, moved.Y));
        Assert.True(Math.Max(Math.Abs(moved.X - body.X), Math.Abs(moved.Y - body.Y)) <= 3_000_000, "too far from where the hero was");
        now.Apply(new Steer("hero", 0));
        now.Tick();
        Assert.Equal(now.Result(), now.Replay());
    }

    [Fact]
    public void A_save_before_the_vitality_or_of_another_scenario_is_refused_and_nothing_is_written()
    {
        var store = SaveStore.Open(Db);
        store.Save("quests", Played(Fixture("quests-fight.json"), 50), 0);
        var vitality = Played(Fixture("vitality-fight.json"), 20);
        store.Save("vitality", vitality, 0);

        void Refused(string code, string slot, Action<JsonObject> edit)
        {
            var target = Target(vitality);
            edit(target);
            Assert.Equal(code, Assert.Throws<ContractViolation>(() => store.MigrateToTrainer(slot, "new", Bytes(target))).Code);
            Assert.Equal(SaveError.NotFound, Assert.Throws<SaveException>(() => store.LoadSpatial("new")).Error);
        }

        Refused("SAVE_OTHER_SCENARIO", "quests", _ => { });
        Refused("SAVE_OTHER_SCENARIO", "vitality", d => d["seed"] = 1);
        Refused("SAVE_OTHER_SCENARIO", "vitality", d => d["lore"]!["npcs"]![0]!["name"] = "Outra");
        Refused("SAVE_OTHER_SCENARIO", "vitality", d => d["lore"]!["quests"]![0]!["reward"]!["gold"] = 900);
        Refused("SCHEMA", "vitality", d => d.Remove("trainer"));
    }
}
