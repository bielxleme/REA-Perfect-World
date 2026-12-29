using System.Text;
using System.Text.Json.Nodes;
using Microsoft.Data.Sqlite;
using Rea.Contracts;
using Rea.Core.Rpg;
using Rea.Core.Spatial;
using Xunit;

namespace Rea.Persistence.Tests;

/// <summary>
/// LOTE060-A: save 0.17.0 (cenário 0.18.0) com o que foi fabricado, e a migração explícita, com backup, do save da viagem longa
/// (0.16.0). Os saves anteriores continuam carregando no próprio cenário, sem mudança.
/// </summary>
public sealed class CraftingSaveTests : IDisposable
{
    private readonly string _folder = Directory.CreateTempSubdirectory("rea-crafting-").FullName;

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

    /// <summary>A definição antiga no 0.18.0: a mesma, com a artesã no fim das listas e as receitas.</summary>
    private static JsonObject Target(SpatialSession old)
    {
        var (target, source) = (JsonNode.Parse(old.Definition.Span)!.AsObject(), JsonNode.Parse(Fixture("crafting-fight.json"))!);
        target["version"] = "0.18.0";
        foreach (var list in new[] { "npcs", "dialogues" })
        {
            var (now, all) = (target["lore"]![list]!.AsArray(), source["lore"]![list]!.AsArray());
            foreach (var added in all.Skip(now.Count).ToList())
            {
                now.Add(added!.DeepClone());
            }
        }

        target["crafting"] = source["crafting"]!.DeepClone();
        return target;
    }

    [Fact]
    public void What_was_crafted_survives_the_save_and_a_repeated_request_is_still_refused()
    {
        var s = Played(Fixture("crafting-fight.json"), 10);
        Assert.Equal(2, Hero(s).Journal!.Crafts);
        var store = SaveStore.Open(Db);
        store.Save("crafting", s, 0);
        var loaded = store.LoadSpatial("crafting").Session;
        Assert.Equal(s.Result(), loaded.Result());
        Assert.Contains("\"version\":\"0.17.0\"", Encoding.UTF8.GetString(SaveCodecV2.Write(loaded)));

        loaded.Roll(); // a contagem está no estado, não na lista de pedidos do segmento
        store.Save("crafting", loaded, 1);
        var again = store.LoadSpatial("crafting").Session;
        Assert.Equal(2L, Hero(again).Journal!.Crafts);
        Assert.Equal(Hero(s).Belongings!.Holdings, Hero(again).Belongings!.Holdings);
        Assert.Equal(Hero(s).Belongings!.Minted, Hero(again).Belongings!.Minted);
        again.Apply(new TalkTo("hero", "artisan"));
        Assert.Equal(RpgError.StaleRequest, Assert.Throws<RpgViolation>(() => again.Apply(new CraftItem("hero", "brew-tonic", 2))).Error);
        again.Tick();
        Assert.Equal(again.Result(), again.Replay());
    }

    [Fact]
    public void A_save_with_a_missing_or_negative_count_is_refused()
    {
        var s = Played(Fixture("crafting-fight.json"), 10);
        s.Roll();
        var save = JsonNode.Parse(SaveCodecV2.Write(s))!.AsObject();
        foreach (var edit in new Action<JsonObject>[] { j => j["crafts"] = -1, j => j.Remove("crafts"), j => j["crafts"] = 1.5 })
        {
            var tampered = save.DeepClone();
            edit(tampered["origin"]!["entities"]!.AsArray().First(e => (string)e!["id"]! == "hero")!["journal"]!.AsObject());
            Assert.Throws<SaveFormatException>(() => SaveCodecV2.Read(Bytes(tampered)));
        }
    }

    [Fact]
    public void A_long_travel_save_migrates_with_backup_and_keeps_everything()
    {
        var old = Played(Fixture("long-travel.json"), 200); // o herói está a caminho
        var walking = old.State.Fighters![Field.Find(old.State, "hero")].Travel!;
        Assert.False(walking.Held);
        var store = SaveStore.Open(Db);
        store.Save("before", old, 0);
        var result = store.LoadSpatial("before").Session.Result();
        Assert.Equal(old.Result(), result);
        var definition = Bytes(Target(old));

        var migrated = store.MigrateToCrafting("before", "crafting", definition);
        Assert.Contains("pre-crafting", Path.GetFileName(migrated.Backup));
        Assert.True(File.Exists(migrated.Backup));
        Assert.Equal(result, store.LoadSpatial("before").Session.Result()); // o original não muda

        var now = store.LoadSpatial("crafting").Session;
        Assert.Equal(("before", "0.16.0", 0L), (now.MigratedFrom!.Slot, now.MigratedFrom.Version, now.State.Tick));
        foreach (var (was, one) in old.State.Combatants.Zip(now.State.Combatants))
        {
            Assert.Equal(was.Abilities, one.Abilities);
            Assert.Equal(was.Belongings?.Holdings, one.Belongings?.Holdings);
            Assert.Equal(was.Belongings?.Minted, one.Belongings?.Minted);
            Assert.Equal((was.Gold, was.Health, was.Energy, was.Experience, was.Alive), (one.Gold, one.Health, one.Energy, one.Experience, one.Alive));
            Assert.Equal(was.Journal?.Quests, one.Journal?.Quests);
            Assert.Equal((was.Journal?.Trades ?? 0, 0L), (one.Journal?.Trades ?? 0, one.Journal?.Crafts ?? 0));
        }

        var held = now.State.Fighters![Field.Find(now.State, "hero")].Travel!;
        Assert.Equal((walking.X, walking.Y, true), (held.X, held.Y, held.Held));
        now.Tick();
        Assert.Equal(now.Result(), now.Replay());

        Assert.Equal(SaveError.Conflict, Assert.Throws<SaveException>(() => store.MigrateToCrafting("before", "crafting", definition)).Error);
        Assert.Equal("SAVE_ALREADY_CRAFTING", Assert.Throws<ContractViolation>(() => store.MigrateToCrafting("crafting", "again", definition)).Code);

        // O save novo só pode dizer que veio do 0.16.0.
        now.Roll();
        var forged = JsonNode.Parse(SaveCodecV2.Write(now))!.AsObject();
        forged["migratedFrom"]!["version"] = "0.15.0";
        Assert.Throws<SaveFormatException>(() => SaveCodecV2.Read(Bytes(forged)));
    }

    [Fact]
    public void A_fallen_hero_migrates_with_the_time_left_to_return_and_the_original_and_backup_stay()
    {
        var yard = JsonNode.Parse(Fixture("travel-fight.json"))!.AsObject();
        (yard["commands"], yard["ticks"], yard["version"]) = (new JsonArray(), 0, "0.17.0");
        yard["travel"] = JsonNode.Parse(Fixture("long-travel.json"))!["travel"]!.DeepClone();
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

        for (var tick = 0; tick < 10; tick++)
        {
            old.Tick();
        }

        var left = old.State.Combatants[at].Vitals!.Revive - old.State.Tick;
        Assert.True(!old.State.Combatants[at].Alive && left > 0 && old.State.Tick > 0, $"not waiting to return: {left}"); // sem deslocar, ficaria tick + left
        var store = SaveStore.Open(Db);
        store.Save("fallen", old, 0);
        var original = Payload(Db, "fallen");
        Assert.Contains("\"version\":\"0.16.0\"", Encoding.UTF8.GetString(original));

        var migrated = store.MigrateToCrafting("fallen", "crafting", Bytes(Target(old)));
        Assert.Equal(original, Payload(Db, "fallen"));
        Assert.Contains("pre-crafting", Path.GetFileName(migrated.Backup));
        Assert.Equal(original, Payload(migrated.Backup, "fallen"));

        var now = store.LoadSpatial("crafting").Session;
        Assert.Contains("\"version\":\"0.17.0\"", Encoding.UTF8.GetString(SaveCodecV2.Write(now)));
        Assert.Equal((0L, false, left), (now.State.Tick, now.State.Combatants[at].Alive, now.State.Combatants[at].Vitals!.Revive));

        // A volta acontece depois do mesmo número de ticks no save migrado e no original recarregado.
        static int Return(SpatialSession s, int at)
        {
            var ticks = 0;
            while (!s.State.Combatants[at].Alive && ticks < 900)
            {
                s.Tick();
                ticks++;
            }

            return ticks;
        }

        var before = store.LoadSpatial("fallen").Session;
        var (waited, expected) = (Return(now, at), Return(before, at));
        Assert.True(now.State.Combatants[at].Alive);
        Assert.Equal(expected, waited);
        Assert.Equal(before.State.Combatants[at].Health, now.State.Combatants[at].Health);
        Assert.Equal((before.State.Bodies[at].X, before.State.Bodies[at].Y), (now.State.Bodies[at].X, now.State.Bodies[at].Y));
        Assert.Equal(now.Result(), now.Replay());
    }

    private static byte[] Payload(string database, string slot)
    {
        using var connection = new SqliteConnection(new SqliteConnectionStringBuilder { DataSource = database, Pooling = false }.ToString());
        connection.Open();
        using var command = connection.CreateCommand();
        command.CommandText = "SELECT payload FROM saves WHERE slot = $s ORDER BY revision DESC LIMIT 1";
        command.Parameters.AddWithValue("$s", slot);
        return (byte[])command.ExecuteScalar()!;
    }

    [Fact]
    public void An_older_save_or_one_of_another_scenario_is_refused_and_nothing_is_written()
    {
        var store = SaveStore.Open(Db);
        store.Save("merchant", Played(Fixture("merchant-fight.json"), 20), 0);
        var far = Played(Fixture("long-travel.json"), 20);
        store.Save("far", far, 0);

        void Refused(string code, string slot, Action<JsonObject> edit)
        {
            var target = Target(far);
            edit(target);
            Assert.Equal(code, Assert.Throws<ContractViolation>(() => store.MigrateToCrafting(slot, "new", Bytes(target))).Code);
            Assert.Equal(SaveError.NotFound, Assert.Throws<SaveException>(() => store.LoadSpatial("new")).Error);
        }

        Refused("SAVE_OTHER_SCENARIO", "merchant", _ => { }); // migra antes para a viagem longa
        Refused("SAVE_OTHER_SCENARIO", "far", d => d["seed"] = 1);
        Refused("SAVE_OTHER_SCENARIO", "far", d => d["merchant"]!["offers"]![0]!["buy"] = 50); // os preços não mudam na migração
        Refused("SAVE_OTHER_SCENARIO", "far", d => d["lore"]!["npcs"]![0]!["name"] = "Outra");
        Refused("SCHEMA", "far", d => d.Remove("crafting"));

        // A migração da viagem longa não aceita um cenário com fabricação: cada migração leva ao seu contrato.
        store.Save("travel", Played(Fixture("travel-fight.json"), 20), 0);
        Assert.Equal("SAVE_OTHER_SCENARIO", Assert.Throws<ContractViolation>(() => store.MigrateToLongTravel("travel", "new", Bytes(Target(far)))).Code);
    }
}
