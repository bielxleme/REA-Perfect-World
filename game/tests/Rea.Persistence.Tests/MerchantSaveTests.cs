using System.Text;
using System.Text.Json.Nodes;
using Rea.Contracts;
using Rea.Core.Rpg;
using Rea.Core.Spatial;
using Xunit;

namespace Rea.Persistence.Tests;

/// <summary>
/// LOTE053: save 0.14.0 (cenário 0.15.0) com o que foi negociado, e a migração explícita, com backup, do save com instrutores (0.13.0)
/// ou direto do com vitalidade (0.12.0). Os saves anteriores continuam carregando no próprio cenário, sem mudança.
/// </summary>
public sealed class MerchantSaveTests : IDisposable
{
    private readonly string _folder = Directory.CreateTempSubdirectory("rea-merchant-").FullName;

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

    /// <summary>A definição antiga no 0.15.0: a mesma, com o que a fixture nova acrescenta no fim das listas.</summary>
    private static JsonObject Target(SpatialSession old)
    {
        var (target, source) = (JsonNode.Parse(old.Definition.Span)!.AsObject(), JsonNode.Parse(Fixture("merchant-fight.json"))!);
        target["version"] = "0.15.0";
        foreach (var list in new[] { "npcs", "dialogues" })
        {
            var (now, all) = (target["lore"]![list]!.AsArray(), source["lore"]![list]!.AsArray());
            foreach (var added in all.Skip(now.Count).ToList())
            {
                now.Add(added!.DeepClone());
            }
        }

        if (target["trainer"] is null)
        {
            target["trainer"] = source["trainer"]!.DeepClone();
        }

        target["merchant"] = source["merchant"]!.DeepClone();
        return target;
    }

    [Fact]
    public void What_was_traded_survives_the_save_and_a_repeated_request_is_still_refused()
    {
        var s = Played(Fixture("merchant-fight.json"), 226);
        Assert.Equal(5, Hero(s).Journal!.Trades);
        var store = SaveStore.Open(Db);
        store.Save("merchant", s, 0);
        var loaded = store.LoadSpatial("merchant").Session;
        Assert.Equal(s.Result(), loaded.Result());
        Assert.Contains("\"version\":\"0.14.0\"", Encoding.UTF8.GetString(SaveCodecV2.Write(loaded)));

        loaded.Roll(); // a contagem está no estado, não na lista de pedidos do segmento
        store.Save("merchant", loaded, 1);
        var again = store.LoadSpatial("merchant").Session;
        Assert.Equal((Hero(s).Gold, 5L), (Hero(again).Gold, Hero(again).Journal!.Trades));
        Assert.Equal(Hero(s).Belongings!.Holdings, Hero(again).Belongings!.Holdings);
        Assert.Equal(RpgError.StaleRequest, Assert.Throws<RpgViolation>(() => again.Apply(new SellItem("hero", "hero:5", 1, 5))).Error);
        again.Apply(new SellItem("hero", "hero:5", 1, 6));
        again.Tick();
        Assert.Equal((Hero(s).Gold + 2, 6L), (Hero(again).Gold, Hero(again).Journal!.Trades));
        Assert.Equal(again.Result(), again.Replay());
    }

    [Fact]
    public void A_save_with_a_missing_or_negative_count_is_refused()
    {
        var s = Played(Fixture("merchant-fight.json"), 226);
        s.Roll();
        var save = JsonNode.Parse(SaveCodecV2.Write(s))!.AsObject();
        foreach (var edit in new Action<JsonObject>[] { j => j["trades"] = -1, j => j.Remove("trades"), j => j["trades"] = 1.5 })
        {
            var tampered = save.DeepClone();
            edit(tampered["origin"]!["entities"]!.AsArray().First(e => (string)e!["id"]! == "hero")!["journal"]!.AsObject());
            Assert.Throws<SaveFormatException>(() => SaveCodecV2.Read(Bytes(tampered)));
        }
    }

    [Theory]
    [InlineData("trainer-fight.json", "0.13.0", 185)]
    [InlineData("vitality-fight.json", "0.12.0", 300)]
    public void An_earlier_save_migrates_with_backup_and_keeps_everything(string fixture, string version, int ticks)
    {
        var old = Played(Fixture(fixture), ticks);
        var store = SaveStore.Open(Db);
        store.Save("before", old, 0);
        var result = store.LoadSpatial("before").Session.Result();
        Assert.Equal(old.Result(), result); // o save antigo carrega como antes
        var definition = Bytes(Target(old));

        var migrated = store.MigrateToMerchant("before", "merchant", definition);
        Assert.Contains("pre-merchant", Path.GetFileName(migrated.Backup));
        Assert.True(File.Exists(migrated.Backup));
        Assert.Equal(result, store.LoadSpatial("before").Session.Result());

        var now = store.LoadSpatial("merchant").Session;
        Assert.Equal(("before", version, 0L), (now.MigratedFrom!.Slot, now.MigratedFrom.Version, now.State.Tick));
        foreach (var (was, one) in old.State.Combatants.Zip(now.State.Combatants))
        {
            Assert.Equal(was.Abilities, one.Abilities);
            Assert.Equal(was.Belongings?.Holdings, one.Belongings?.Holdings);
            Assert.Equal((was.Gold, was.Health, was.Energy, was.Experience, was.Alive), (one.Gold, one.Health, one.Energy, one.Experience, one.Alive));
            Assert.Equal(was.Journal?.Quests, one.Journal?.Quests);
            Assert.Equal(0, one.Journal?.Trades ?? 0);
        }

        now.Tick();
        Assert.Equal(now.Result(), now.Replay());
        Assert.Equal(SaveError.Conflict, Assert.Throws<SaveException>(() => store.MigrateToMerchant("before", "merchant", definition)).Error);
        Assert.Equal("SAVE_ALREADY_MERCHANT", Assert.Throws<ContractViolation>(() => store.MigrateToMerchant("merchant", "again", definition)).Code);
    }

    [Fact]
    public void A_save_before_the_vitality_or_of_another_scenario_is_refused_and_nothing_is_written()
    {
        var store = SaveStore.Open(Db);
        store.Save("quests", Played(Fixture("quests-fight.json"), 50), 0);
        var trainer = Played(Fixture("trainer-fight.json"), 20);
        store.Save("trainer", trainer, 0);

        void Refused(string code, string slot, Action<JsonObject> edit)
        {
            var target = Target(trainer);
            edit(target);
            Assert.Equal(code, Assert.Throws<ContractViolation>(() => store.MigrateToMerchant(slot, "new", Bytes(target))).Code);
            Assert.Equal(SaveError.NotFound, Assert.Throws<SaveException>(() => store.LoadSpatial("new")).Error);
        }

        Refused("SAVE_OTHER_SCENARIO", "quests", _ => { });
        Refused("SAVE_OTHER_SCENARIO", "trainer", d => d["seed"] = 1);
        Refused("SAVE_OTHER_SCENARIO", "trainer", d => d["trainer"]!["offers"]![0]!["gold"] = 1); // as lições não mudam de preço na migração
        Refused("SAVE_OTHER_SCENARIO", "trainer", d => d["entities"]![0]!["abilities"] = new JsonArray("power-strike"));
        Refused("SAVE_OTHER_SCENARIO", "trainer", d => d["lore"]!["npcs"]![0]!["name"] = "Outra");
        Refused("SCHEMA", "trainer", d => d.Remove("merchant"));

        // O alvo dos instrutores não aceita um cenário com mercadores: cada migração leva ao seu contrato.
        store.Save("vitality", Played(Fixture("vitality-fight.json"), 20), 0);
        var both = Bytes(Target(Played(Fixture("vitality-fight.json"), 20)));
        Assert.Equal("SAVE_OTHER_SCENARIO", Assert.Throws<ContractViolation>(() => store.MigrateToTrainer("vitality", "new", both)).Code);
    }
}
