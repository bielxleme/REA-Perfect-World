using System.Text;
using System.Text.Json.Nodes;
using Rea.Contracts;
using Rea.Core.Rpg;
using Rea.Core.Spatial;
using Xunit;

namespace Rea.Persistence.Tests;

/// <summary>
/// LOTE-049-A: save 0.11.0 (cenário 0.12.0) com o diário de cada personagem e a migração explícita do mundo persistente (save
/// 0.10.0) com backup, sem perder nada e com o diário vazio.
/// </summary>
public sealed class QuestSaveTests : IDisposable
{
    private readonly string _folder = Directory.CreateTempSubdirectory("rea-quests-").FullName;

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

    private static Journal Book(SpatialSession s) => s.State.Combatants[Field.Find(s.State, "hero")].Journal!;

    [Fact]
    public void A_quest_session_saves_and_loads_with_the_journal_and_keeps_playing_the_same()
    {
        var s = Played(Fixture("quests-fight.json"), 400);
        Assert.Equal(["cleanup", "patrol"], Book(s).Quests.Select(q => q.Quest));
        var store = SaveStore.Open(Db);
        store.Save("quests", s, 0);
        var loaded = store.LoadSpatial("quests").Session;
        Assert.Equal(s.Result(), loaded.Result());
        Assert.Equal(Book(s).Quests.Select(q => (q.Quest, q.Status)), Book(loaded).Quests.Select(q => (q.Quest, q.Status)));
        Assert.Contains("\"version\":\"0.11.0\"", Encoding.UTF8.GetString(SaveCodecV2.Write(loaded)));

        // Um segmento novo guarda o diário na origem e continua igual.
        loaded.Roll();
        store.Save("quests", loaded, 1);
        var again = store.LoadSpatial("quests").Session;
        Assert.Equal(loaded.Result(), again.Result());
        again.Tick();
        Assert.Equal(again.Result(), again.Replay());
    }

    [Fact]
    public void A_world_save_migrates_to_quests_with_backup_everything_kept_and_empty_journals()
    {
        var old = Played(Fixture("world-fight.json"), 300);
        var store = SaveStore.Open(Db);
        store.Save("world", old, 0);
        var before = store.LoadSpatial("world").Session.Result();

        var target = JsonNode.Parse(old.Definition.Span)!.AsObject();
        target["version"] = "0.12.0";
        target["lore"] = JsonNode.Parse(Fixture("quests-fight.json"))!["lore"]!.DeepClone();
        var definition = Encoding.UTF8.GetBytes(target.ToJsonString());

        var migrated = store.MigrateToQuests("world", "quests", definition);
        Assert.Contains("pre-quests", Path.GetFileName(migrated.Backup));
        Assert.True(File.Exists(migrated.Backup));
        Assert.Equal(before, store.LoadSpatial("world").Session.Result());

        var now = store.LoadSpatial("quests").Session;
        Assert.Equal(("world", "0.10.0", 0L), (now.MigratedFrom!.Slot, now.MigratedFrom.Version, now.State.Tick));
        Assert.Equal((old.State.Random, old.State.Dropped, old.State.Drops!.Count), (now.State.Random, now.State.Dropped, now.State.Drops!.Count));
        foreach (var (was, one) in old.State.Combatants.Zip(now.State.Combatants))
        {
            Assert.Equal(was.Belongings?.Holdings, one.Belongings?.Holdings);
            Assert.Equal((was.Gold, was.Health, was.Experience, was.Alive), (one.Gold, one.Health, one.Experience, one.Alive));
            Assert.Equal(one.Kind == Kind.Character ? Journal.Empty : null, one.Journal);
        }

        now.Tick();
        Assert.Equal(now.Result(), now.Replay());
        Assert.Equal(SaveError.Conflict, Assert.Throws<SaveException>(() => store.MigrateToQuests("world", "quests", definition)).Error);
        Assert.Equal("SAVE_ALREADY_QUESTS", Assert.Throws<ContractViolation>(() => store.MigrateToQuests("quests", "again", definition)).Code);
    }

    [Fact]
    public void A_save_before_the_persistent_world_or_of_another_scenario_is_refused_and_nothing_is_written()
    {
        var store = SaveStore.Open(Db);
        store.Save("loot", Played(Fixture("loot-fight.json"), 50), 0);
        var world = Played(Fixture("world-fight.json"), 50);
        store.Save("world", world, 0);
        var target = JsonNode.Parse(world.Definition.Span)!.AsObject();
        target["version"] = "0.12.0";
        target["lore"] = JsonNode.Parse(Fixture("quests-fight.json"))!["lore"]!.DeepClone();
        var definition = Encoding.UTF8.GetBytes(target.ToJsonString());

        Assert.Equal("SAVE_OTHER_SCENARIO", Assert.Throws<ContractViolation>(() => store.MigrateToQuests("loot", "new", definition)).Code);
        target["seed"] = 1;
        Assert.Equal("SAVE_OTHER_SCENARIO", Assert.Throws<ContractViolation>(() => store.MigrateToQuests("world", "new", Encoding.UTF8.GetBytes(target.ToJsonString()))).Code);
        Assert.Equal(SaveError.NotFound, Assert.Throws<SaveException>(() => store.LoadSpatial("new")).Error);
    }
}
