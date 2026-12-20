using System.Text;
using System.Text.Json.Nodes;
using Rea.Contracts;
using Rea.Core.Rpg;
using Rea.Core.Spatial;
using Xunit;

namespace Rea.Persistence.Tests;

/// <summary>LOTE-048-A: save 0.7.0 com instâncias, e migração explícita do 0.6.0 sem perder item algum.</summary>
public sealed class ItemSaveTests : IDisposable
{
    private readonly string _folder = Directory.CreateTempSubdirectory("rea-items-").FullName;

    private string Db => Path.Combine(_folder, "saves.db");

    public void Dispose() => Directory.Delete(_folder, recursive: true);

    private static byte[] Bytes(JsonNode node) => Encoding.UTF8.GetBytes(node.ToJsonString());

    private static JsonObject Plain(string id, string slot, string effects, int level = 1) =>
        new() { ["id"] = id, ["slot"] = slot, ["level"] = level, ["effects"] = JsonNode.Parse(effects) };

    /// <summary>0.7.0, com os itens do contrato antigo.</summary>
    private static JsonObject Old(params string[] inventory)
    {
        var document = JsonNode.Parse(File.ReadAllBytes(Path.Combine(AppContext.BaseDirectory, "fixtures", "terrain-idle.json")))!.AsObject();
        document["version"] = "0.7.0";
        document["attacks"] = new JsonArray(new JsonObject { ["id"] = "slash", ["style"] = "melee", ["windup"] = 8, ["recovery"] = 10, ["interval"] = 30, ["range"] = 1_600_000 });
        document["abilities"] = new JsonObject
        {
            ["id"] = "test", ["version"] = "0.1.0",
            ["entries"] = new JsonArray(new JsonObject
            {
                ["id"] = "guard", ["name"] = "g", ["description"] = "g", ["level"] = 1, ["learned"] = true, ["cost"] = 3, ["cast"] = 0, ["recovery"] = 5, ["cooldown"] = 200,
                ["target"] = "self", ["range"] = 0, ["radius"] = 0, ["animation"] = "a", ["visual"] = "v",
                ["effects"] = JsonNode.Parse("""[{"kind":"buff","stat":"defense","power":100,"duration":150,"stacks":2}]"""),
            }),
        };
        document["items"] = new JsonArray(
            Plain("blade", "weapon", """{"attack":6,"strength":1}"""), Plain("vest", "armor", """{"defense":4,"vitality":2}"""),
            Plain("charm", "accessory", """{"agility":2}"""), Plain("tonic", "consumable", """{"health":40,"energy":10}"""));
        foreach (var (index, entity) in document["entities"]!.AsArray().Index())
        {
            entity!["attacks"] = new JsonArray("slash");
            entity["abilities"] = index == 0 ? new JsonArray("guard") : [];
            entity["inventory"] = index == 0 ? new JsonArray([.. inventory.Select(i => (JsonNode)i)]) : [];
        }

        return document;
    }

    private static JsonObject New(string id, string category, int stack, string bonus, string effects) => new()
    {
        ["id"] = id, ["name"] = id, ["description"] = id, ["category"] = category, ["subcategory"] = "any", ["level"] = 1, ["fits"] = category == "consumable" ? null : category,
        ["stack"] = stack, ["bonus"] = JsonNode.Parse(bonus), ["effects"] = JsonNode.Parse(effects), ["attack"] = null, ["visual"] = id,
    };

    /// <summary>O mesmo cenário no 0.8.0. O inventário dele é outro de propósito: na migração vale o do save.</summary>
    private static byte[] Target(int capacity = 4, Action<JsonObject>? edit = null)
    {
        var document = Old();
        document["version"] = "0.8.0";
        document["items"] = new JsonObject
        {
            ["id"] = "test", ["version"] = "0.1.0", ["interval"] = 15,
            ["slots"] = JsonNode.Parse("""[{"id":"hand","name":"h","accepts":"weapon"},{"id":"body","name":"b","accepts":"armor"},{"id":"ring-1","name":"r","accepts":"accessory"}]"""),
            ["entries"] = new JsonArray(
                New("blade", "weapon", 1, """{"attack":6,"strength":1}""", "[]"), New("vest", "armor", 1, """{"defense":4,"vitality":2}""", "[]"),
                New("charm", "accessory", 1, """{"agility":2}""", "[]"),
                New("tonic", "consumable", 3, "{}", """[{"kind":"health","amount":40},{"kind":"energy","amount":10}]"""),
                New("brew", "consumable", 3, "{}", """[{"kind":"buff","stat":"attack","power":50,"duration":60,"stacks":2}]""")),
        };
        foreach (var (index, entity) in document["entities"]!.AsArray().Index())
        {
            entity!["inventory"] = index == 0 ? JsonNode.Parse($$"""{"capacity":{{capacity}},"items":[{"item":"blade","quantity":1},{"item":"brew","quantity":3}]}""") : JsonNode.Parse("""{"capacity":0,"items":[]}""");
        }

        edit?.Invoke(document);
        return Bytes(document);
    }

    private static List<RpgEvent> Step(SpatialSession s, int tick)
    {
        var events = new List<RpgEvent>();
        RpgCommand? command = (tick % 40) switch
        {
            0 => new EquipItem("hero", "hero:1", "hand"),
            5 => new SplitItem("hero", "hero:2", 1, 3),
            16 => new ConsumeItem("hero", "hero:2"),
            20 => new Invoke("hero", "guard"),
            31 => new UnequipItem("hero", "hand"),
            35 => new MoveItem("hero", "hero:1", 2),
            _ => null,
        };
        if (command is not null)
        {
            try
            {
                events.AddRange(s.Apply(command));
            }
            catch (RpgViolation)
            {
                // recusado nas duas sessões, igualmente
            }
        }

        events.AddRange(s.Tick());
        return events;
    }

    [Theory]
    [InlineData(false)]
    [InlineData(true)]
    public void Saving_on_every_tick_keeps_identity_quantity_place_and_bonuses(bool roll)
    {
        var (whole, resumed) = (SpatialSession.Start(Target()), SpatialSession.Start(Target()));
        var store = SaveStore.Open(Db);
        long revision = 0;
        var (a, b) = (new List<RpgEvent>(), new List<RpgEvent>());
        for (var tick = 0; tick < 130; tick++)
        {
            a.AddRange(Step(whole, tick));
            b.AddRange(Step(resumed, tick));
            if (roll)
            {
                whole.Roll();
                resumed.Roll();
            }

            revision = store.Save("t", resumed, revision);
            resumed = store.LoadSpatial("t").Session;
            Assert.Equal(whole.Result(), resumed.Result());
        }

        Assert.Equal(a, b);
        Assert.Contains(a, e => e is ItemEquipped);
        Assert.Contains(a, e => e is ItemUsed);
        Assert.Contains(a, e => e is ItemDivided);
        Assert.Contains("\"version\":\"0.7.0\"", Encoding.UTF8.GetString(SaveCodecV2.Write(resumed)));
    }

    /// <summary>Origem confiada (segmento novo) com a lâmina equipada, duas pilhas e um efeito vindo de item.</summary>
    [Theory]
    [InlineData("inventory/items/0/quantity", "0")]
    [InlineData("inventory/items/0/quantity", "4")]
    [InlineData("inventory/items/0/uid", "\"hero:1\"")]
    [InlineData("inventory/items/0/uid", "\"hero:9\"")]
    [InlineData("inventory/items/0/uid", "\"slime-a:1\"")]
    [InlineData("inventory/items/0/item", "\"ghost\"")]
    [InlineData("inventory/items/0/space", "4")]
    [InlineData("inventory/items/0/space", "3")]
    [InlineData("inventory/items/0/space", "null")]
    [InlineData("inventory/items/0/slot", "\"body\"")]
    [InlineData("inventory/items/2/slot", "\"body\"")]
    [InlineData("inventory/items/2/slot", "null")]
    [InlineData("inventory/capacity", "5")]
    [InlineData("inventory/minted", "2")]
    [InlineData("inventory/readyAt", "9999")]
    [InlineData("attack", "999")]
    [InlineData("effects/0/ability", "\"tonic\"")]
    [InlineData("effects/0/source", "\"slime-a\"")]
    public void Tampered_items_are_refused(string path, string value)
    {
        var s = SpatialSession.Start(Target());
        for (var tick = 0; tick < 18; tick++)
        {
            Step(s, tick);
        }

        s.Roll();
        var node = JsonNode.Parse(SaveCodecV2.Write(s))!;
        Assert.NotNull(SaveCodecV2.Read(Bytes(node)));
        var place = node["origin"]!["entities"]!.AsArray().First(e => (string)e!["id"]! == "hero")!;
        Assert.Equal((3, 1), (place["inventory"]!["items"]!.AsArray().Count, place["effects"]!.AsArray().Count));
        var parts = path.Split('/');
        foreach (var part in parts.SkipLast(1))
        {
            place = int.TryParse(part, out var index) ? place[index]! : place[part]!;
        }

        place[parts[^1]] = JsonNode.Parse(value);
        Assert.Throws<SaveFormatException>(() => SaveCodecV2.Read(Bytes(node)));
    }

    private SpatialSession Veteran(params string[] inventory)
    {
        var old = SpatialSession.Start(Bytes(Old(inventory)));
        old.Apply(new Equip("hero", "blade"));
        for (var i = 0; i < 40; i++)
        {
            old.Tick();
        }

        old.Apply(new Invoke("hero", "guard"));
        old.Tick();
        old.Tick();
        SaveStore.Open(Db).Save("old", old, 0);
        return old;
    }

    [Fact]
    public void An_abilities_save_migrates_with_every_item_a_backup_and_the_original_intact()
    {
        var old = Veteran("tonic", "blade", "tonic", "vest", "blade", "tonic", "tonic");
        var store = SaveStore.Open(Db);
        var before = store.LoadSpatial("old").Session.Result();
        Assert.Equal("SAVE_ITEMS_DO_NOT_FIT", Assert.Throws<ContractViolation>(() => store.MigrateToItems("old", "small", Target(3))).Code);
        Assert.Equal(SaveError.NotFound, Assert.Throws<SaveException>(() => store.LoadSpatial("small")).Error);
        var migrated = store.MigrateToItems("old", "new", Target(4));
        Assert.Contains("pre-items", Path.GetFileName(migrated.Backup));
        Assert.True(File.Exists(migrated.Backup));
        Assert.Equal(before, store.LoadSpatial("old").Session.Result());

        var now = store.LoadSpatial("new").Session;
        var (was, hero) = (old.State.Combatants[0], now.State.Combatants[0]);
        Assert.Equal(("old", "0.6.0", 0L), (now.MigratedFrom!.Slot, now.MigratedFrom.Version, now.State.Tick));
        Assert.Equal(["0 hero:1 tonic 3", "1 hero:2 vest 1", "2 hero:3 blade 1", "3 hero:4 tonic 1", "hand hero:5 blade 1"],
            hero.Belongings!.Holdings.Select(h => $"{h.Place.Slot ?? h.Place.Space.ToString()} {h.Instance.Uid} {h.Instance.Item} {h.Instance.Quantity}"));
        Assert.Equal(was.Inventory.Append("blade").Order(), hero.Belongings.Holdings.SelectMany(h => Enumerable.Repeat(h.Instance.Item, h.Instance.Quantity)).Order());
        Assert.Equal(Battle.Derive(old.Rules.Combat, was, ""), Battle.Derive(now.Rules.Combat, hero, ""));
        Assert.Equal((was.Health, was.Energy, was.Experience), (hero.Health, hero.Energy, hero.Experience));

        // O efeito e a recarga em curso terminam no mesmo tempo dos dois lados.
        Assert.Single(hero.Effects!);
        Assert.Equal(was.Effects![0].Until - old.State.Tick, hero.Effects![0].Until);
        Assert.Equal(old.State.Fighters![0].Cooldowns![0].Until - old.State.Tick, now.State.Fighters![0].Cooldowns![0].Until);
        Assert.Equal(now.Result(), now.Replay());

        Assert.Equal(SaveError.Conflict, Assert.Throws<SaveException>(() => store.MigrateToItems("old", "new", Target())).Error);
        Assert.Throws<ContractViolation>(() => store.MigrateToItems("new", "again", Target()));
    }

    [Fact]
    public void A_catalogue_that_changes_or_drops_an_old_item_is_refused()
    {
        Veteran("tonic", "blade");
        var store = SaveStore.Open(Db);
        foreach (var edit in new Action<JsonObject>[]
        {
            d => d["items"]!["entries"]!.AsArray().RemoveAt(2),
            d => d["items"]!["entries"]![0]!["bonus"]!["attack"] = 7,
            d => d["items"]!["entries"]![0]!["level"] = 2,
            d => d["items"]!["entries"]![3]!["effects"]![0]!["amount"] = 41,
            d => d["entities"]![1]!["attributes"]!["vitality"] = 50,
        })
        {
            Assert.Equal("SAVE_OTHER_SCENARIO", Assert.Throws<ContractViolation>(() => store.MigrateToItems("old", "other", Target(edit: edit))).Code);
        }
    }
}
