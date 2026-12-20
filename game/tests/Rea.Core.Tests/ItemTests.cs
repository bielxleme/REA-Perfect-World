using System.Text;
using System.Text.Json.Nodes;
using Rea.Contracts;
using Rea.Core.Rpg;
using Rea.Core.Spatial;
using Xunit;

namespace Rea.Core.Tests;

/// <summary>LOTE-048-A: itens, inventário, equipamentos e consumíveis no Core, só por configuração. Parâmetros EXPERIMENTAIS.</summary>
public sealed class ItemTests
{
    private static JsonObject Item(string id, string category, int stack = 1, string bonus = "{}", string effects = "[]", long level = 1) => new()
    {
        ["id"] = id, ["name"] = "Nome " + id, ["description"] = "Descrição.", ["category"] = category, ["subcategory"] = "any", ["level"] = level,
        ["fits"] = category is "consumable" or "material" ? null : category, ["stack"] = stack, ["bonus"] = JsonNode.Parse(bonus),
        ["effects"] = JsonNode.Parse(effects), ["attack"] = null, ["visual"] = id,
    };

    private static JsonObject Place(string id, string accepts) => new() { ["id"] = id, ["name"] = id, ["accepts"] = accepts };

    /// <summary>O pátio 0.8.0 só com o herói por perto: <paramref name="piles"/> é "item quantidade" por espaço.</summary>
    private static SpatialSession World(int capacity, params string[] piles)
    {
        var document = JsonNode.Parse(File.ReadAllBytes(Path.Combine(AppContext.BaseDirectory, "fixtures", "valid/items-fight.json")))!.AsObject();
        (document["ticks"], document["commands"]) = (0, new JsonArray());
        document["items"] = new JsonObject
        {
            ["id"] = "test", ["version"] = "0.1.0", ["interval"] = 10,
            ["slots"] = new JsonArray(Place("hand", "weapon"), Place("body", "armor"), Place("ring-1", "accessory"), Place("ring-2", "accessory")),
            ["entries"] = new JsonArray(
                Item("sword", "weapon", bonus: """{"attack":6,"strength":1}"""), Item("axe", "weapon", bonus: """{"attack":9}"""),
                Item("plate", "armor", bonus: """{"defense":4,"vitality":10,"intellect":10}"""), Item("ring", "accessory", bonus: """{"agility":2}"""),
                Item("crown", "accessory", level: 5), Item("potion", "consumable", 10, effects: """[{"kind":"health","amount":40},{"kind":"energy","amount":10}]"""),
                Item("brew", "consumable", 5, effects: """[{"kind":"buff","stat":"attack","power":50,"duration":60,"stacks":1}]"""),
                Item("salve", "consumable", 5, effects: """[{"kind":"heal","power":100}]"""), Item("gel", "material", 20)),
        };
        foreach (var (index, entity) in document["entities"]!.AsArray().Index())
        {
            var items = index > 0 ? [] : piles.Select(p => p.Split(' ')).Select(p => (JsonNode)new JsonObject { ["item"] = p[0], ["quantity"] = int.Parse(p[1]) }).ToArray();
            entity!["inventory"] = new JsonObject { ["capacity"] = index > 0 ? 0 : capacity, ["items"] = new JsonArray(items) };
            entity.AsObject().Remove("behavior");
        }

        return SpatialSession.Start(Encoding.UTF8.GetBytes(document.ToJsonString()));
    }

    private static Combatant Hero(SpatialSession s) => s.State.Combatants[Field.Find(s.State, "hero")];

    private static Derived Stats(SpatialSession s) => Battle.Derive(s.Rules.Combat, Hero(s), "");

    /// <summary>"espaço:uid item quantidade" ou "lugar:uid ...", na ordem do estado.</summary>
    private static string[] Bag(SpatialSession s) =>
        [.. Hero(s).Belongings!.Holdings.Select(h => $"{h.Place.Slot ?? h.Place.Space.ToString()}:{h.Instance.Uid[5..]} {h.Instance.Item} {h.Instance.Quantity}")];

    private static int Total(SpatialSession s) => Hero(s).Belongings!.Holdings.Sum(h => h.Instance.Quantity);

    private static List<RpgEvent> Do(SpatialSession s, ItemCommand command)
    {
        for (var i = 0; i < 10; i++)
        {
            s.Tick(); // o intervalo do catálogo
        }

        return [.. s.Apply(command)];
    }

    /// <summary>A recusa certa, e o estado inteiro (e o que será salvo) igual ao de antes.</summary>
    private static void Refused(SpatialSession s, RpgError error, ItemCommand command)
    {
        var (state, save) = (s.State, SaveCodecV2.Write(s));
        Assert.Equal(error, Assert.Throws<RpgViolation>(() => s.Apply(command)).Error);
        Assert.Same(state, s.State);
        Assert.Equal(save, SaveCodecV2.Write(s));
    }

    /// <summary>A mesma sessão com outra vida e energia, por um save de segmento novo: assim há o que restaurar.</summary>
    private static SpatialSession Weak(SpatialSession s, long health = 1, long energy = 1)
    {
        s.Tick(); // um segmento só fecha entre ticks
        s.Roll();
        var save = JsonNode.Parse(SaveCodecV2.Write(s))!;
        foreach (var part in new[] { "origin", "state" })
        {
            var hero = save[part]!["entities"]!.AsArray().First(e => (string)e!["id"]! == "hero")!;
            (hero["health"], hero["energy"], hero["alive"]) = (health, energy, health > 0);
        }

        return SaveCodecV2.Read(Encoding.UTF8.GetBytes(save.ToJsonString()));
    }

    [Fact]
    public void An_empty_inventory_has_nothing_to_move_wear_or_use()
    {
        var s = World(0);
        Assert.Empty(Bag(s));
        Refused(s, RpgError.ItemNotInInventory, new MoveItem("hero", "hero:1", 0));
        Refused(s, RpgError.ItemNotInInventory, new SplitItem("hero", "hero:1", 1, 0));
        Refused(s, RpgError.ItemNotInInventory, new EquipItem("hero", "hero:1", "hand"));
        Refused(s, RpgError.ItemNotInInventory, new ConsumeItem("hero", "hero:1"));
        Refused(s, RpgError.SlotEmpty, new UnequipItem("hero", "hand"));
    }

    [Fact]
    public void Piles_move_swap_merge_up_to_the_limit_and_split_with_a_new_identity()
    {
        var s = World(5, "potion 7", "potion 5", "gel 3");
        Assert.Equal(["0:1 potion 7", "1:2 potion 5", "2:3 gel 3"], Bag(s));
        Assert.Equal([new ItemMoved(1, "hero", "hero:3", "gel", 4)], s.Apply(new MoveItem("hero", "hero:3", 4)));
        Assert.Equal([new ItemMoved(1, "hero", "hero:3", "gel", 0), new ItemMoved(1, "hero", "hero:1", "potion", 4)], s.Apply(new MoveItem("hero", "hero:3", 0)));
        Assert.Equal([new ItemMerged(1, "hero", "hero:2", "potion", "hero:1", 3)], s.Apply(new MoveItem("hero", "hero:2", 4)));
        Assert.Equal(["0:3 gel 3", "1:2 potion 2", "4:1 potion 10"], Bag(s));
        Refused(s, RpgError.StackFull, new MoveItem("hero", "hero:2", 4));
        Assert.Equal([new ItemDivided(1, "hero", "hero:4", "potion", "hero:1", 8, 2)], s.Apply(new SplitItem("hero", "hero:1", 8, 2)));
        s.Apply(new MoveItem("hero", "hero:2", 2));
        Assert.Equal(["0:3 gel 3", "2:4 potion 10", "4:1 potion 2"], Bag(s));

        // A identidade da pilha que acabou (2) não volta.
        s.Apply(new SplitItem("hero", "hero:4", 1, 1));
        Assert.Equal("1:5 potion 1", Bag(s)[1]);
        Assert.Equal(15, Total(s));
    }

    [Fact]
    public void Invalid_quantities_and_spaces_change_nothing()
    {
        var s = World(3, "potion 7", "gel 1");
        Refused(s, RpgError.InvalidQuantity, new SplitItem("hero", "hero:1", 7, 2));
        Refused(s, RpgError.InvalidQuantity, new SplitItem("hero", "hero:1", 0, 2));
        Refused(s, RpgError.InvalidQuantity, new SplitItem("hero", "hero:1", -3, 2));
        Refused(s, RpgError.InvalidQuantity, new SplitItem("hero", "hero:2", 1, 2));
        Refused(s, RpgError.SpaceOccupied, new SplitItem("hero", "hero:1", 1, 1));
        Refused(s, RpgError.InvalidSpace, new SplitItem("hero", "hero:1", 1, 3));
        Refused(s, RpgError.InvalidSpace, new MoveItem("hero", "hero:1", -1));
        Refused(s, RpgError.InvalidSpace, new MoveItem("hero", "hero:1", 3));
        Refused(s, RpgError.InvalidSpace, new MoveItem("hero", "hero:1", 0));
        Refused(s, RpgError.ItemNotInInventory, new MoveItem("friend", "hero:1", 2));
    }

    [Fact]
    public void Equipping_replacing_and_unequipping_adds_and_removes_each_bonus_once()
    {
        var s = World(3, "sword 1", "axe 1", "ring 1");
        var bare = Stats(s);
        Do(s, new EquipItem("hero", "hero:1", "hand"));
        Assert.Equal(bare.Attack + 8, Stats(s).Attack); // 6 da arma e 2·FOR
        Assert.Equal(["1:2 axe 1", "2:3 ring 1", "hand:1 sword 1"], Bag(s));
        var swap = Do(s, new EquipItem("hero", "hero:2", "hand"));
        Assert.Equal([new ItemUnequipped(21, "hero", "hero:1", "sword", "hand", 1), new ItemEquipped(21, "hero", "hero:2", "axe", "hand")], swap);
        Assert.Equal((bare.Attack + 9, bare.Attributes), (Stats(s).Attack, Stats(s).Attributes));
        Assert.Equal(["1:1 sword 1", "2:3 ring 1", "hand:2 axe 1"], Bag(s));
        Do(s, new UnequipItem("hero", "hand"));
        Assert.Equal(bare, Stats(s));

        // Vestir e tirar muitas vezes não acumula nada.
        for (var i = 0; i < 20; i++)
        {
            Do(s, new EquipItem("hero", "hero:3", i % 2 == 0 ? "ring-1" : "ring-2"));
            Assert.Equal(bare.Attributes.Agility + 2, Stats(s).Attributes.Agility);
            Do(s, new UnequipItem("hero", i % 2 == 0 ? "ring-1" : "ring-2"));
        }

        Assert.Equal(bare, Stats(s));
        Assert.Equal((3, 3L), (Total(s), Hero(s).Belongings!.Minted));
    }

    [Fact]
    public void With_a_full_inventory_a_replacement_fits_but_taking_off_is_refused()
    {
        var s = World(2, "sword 1", "gel 5");
        Do(s, new EquipItem("hero", "hero:1", "hand"));
        s.Apply(new SplitItem("hero", "hero:2", 1, 0));
        for (var i = 0; i < 10; i++)
        {
            s.Tick();
        }

        Refused(s, RpgError.InventoryFull, new UnequipItem("hero", "hand"));

        var t = World(2, "sword 1", "axe 1");
        Do(t, new EquipItem("hero", "hero:1", "hand"));
        t.Apply(new MoveItem("hero", "hero:2", 0));
        Do(t, new EquipItem("hero", "hero:2", "hand"));
        Assert.Equal(["0:1 sword 1", "hand:2 axe 1"], Bag(t));
        Assert.Throws<RpgViolation>(() => World(1, "sword 1", "axe 1"));
    }

    [Fact]
    public void Requirements_and_compatibility_are_checked()
    {
        var s = World(5, "sword 1", "crown 1", "potion 2", "gel 1");
        Refused(s, RpgError.WrongSlot, new EquipItem("hero", "hero:1", "body"));
        Refused(s, RpgError.WrongSlot, new EquipItem("hero", "hero:1", "tail"));
        Refused(s, RpgError.WrongSlot, new EquipItem("hero", "hero:3", "hand"));
        Refused(s, RpgError.WrongSlot, new UnequipItem("hero", "tail"));
        Refused(s, RpgError.LevelTooLow, new EquipItem("hero", "hero:2", "ring-1"));
        Refused(s, RpgError.NotConsumable, new ConsumeItem("hero", "hero:1"));
        Refused(s, RpgError.NotConsumable, new ConsumeItem("hero", "hero:4"));
        s.Apply(new EquipItem("hero", "hero:1", "hand"));
        Refused(s, RpgError.NotReady, new ConsumeItem("hero", "hero:3"));
        Do(s, new UnequipItem("hero", "hand"));
        Do(s, new EquipItem("hero", "hero:1", "hand"));
        Refused(s, RpgError.ItemNotInInventory, new MoveItem("hero", "hero:1", 4)); // equipado não está no inventário
        for (var i = 0; i < 10; i++)
        {
            s.Tick();
        }

        Refused(s, RpgError.ItemNotInInventory, new EquipItem("hero", "hero:1", "hand"));
    }

    [Fact]
    public void A_larger_maximum_does_not_heal_and_a_smaller_one_cuts_the_excess()
    {
        var s = World(2, "plate 1");
        var (health, energy) = (Hero(s).Health, Hero(s).Energy);
        Assert.Equal((Stats(s).MaxHealth, Stats(s).MaxEnergy), (health, energy));
        Do(s, new EquipItem("hero", "hero:1", "body"));
        Assert.Equal((health + 100, energy + 50), (Stats(s).MaxHealth, Stats(s).MaxEnergy));
        Assert.Equal((health, energy), (Hero(s).Health, Hero(s).Energy));

        s = Weak(s, health + 70, energy + 5);
        Do(s, new UnequipItem("hero", "body"));
        Assert.Equal((health, energy), (Hero(s).Health, Hero(s).Energy));
        s = Weak(s, 10, 3);
        Do(s, new EquipItem("hero", "hero:1", "body"));
        Do(s, new UnequipItem("hero", "body"));
        Assert.Equal((10L, 3L), (Hero(s).Health, Hero(s).Energy));
    }

    [Fact]
    public void Consuming_applies_the_effects_and_takes_one_unit_only_when_it_worked()
    {
        var s = World(4, "potion 2", "brew 1", "salve 1");
        Refused(s, RpgError.NoEffect, new ConsumeItem("hero", "hero:1"));
        Refused(s, RpgError.NoEffect, new ConsumeItem("hero", "hero:3"));
        s = Weak(s);
        var events = s.Apply(new ConsumeItem("hero", "hero:1"));
        Assert.Equal([new ItemUsed(2, "hero", "hero:1", "potion", 1, 41, 11), new Healed(2, "hero", "potion", 40, 41)], events);
        Refused(s, RpgError.NotReady, new ConsumeItem("hero", "hero:1")); // repetir o pedido não consome de novo
        Assert.Equal("0:1 potion 1", Bag(s)[0]);
        Do(s, new ConsumeItem("hero", "hero:1"));
        Assert.DoesNotContain(Bag(s), b => b.Contains("potion", StringComparison.Ordinal));
        for (var i = 0; i < 10; i++)
        {
            s.Tick();
        }

        Refused(s, RpgError.ItemNotInInventory, new ConsumeItem("hero", "hero:1")); // já acabou

        var attack = Stats(s).Attack;
        s.Apply(new ConsumeItem("hero", "hero:2"));
        Assert.Equal(("brew", (attack * 3 + 1) / 2), (Hero(s).Effects![0].Ability, Stats(s).Attack));
        for (var i = 0; i < 62; i++)
        {
            s.Tick();
        }

        Assert.Equal((0, attack), (Hero(s).Effects!.Count, Stats(s).Attack));
        var health = Hero(s).Health;
        Assert.Contains(s.Apply(new ConsumeItem("hero", "hero:3")), e => e is Healed { SkillId: "salve" });
        Assert.True(Hero(s).Health > health);
        Assert.Empty(Bag(s));
    }

    [Fact]
    public void A_potion_never_passes_the_maximum_and_the_fallen_use_nothing()
    {
        var s = Weak(World(2, "potion 3", "sword 1"), energy: 1);
        s = Weak(s, Stats(s).MaxHealth - 1, Stats(s).MaxEnergy);
        s.Apply(new ConsumeItem("hero", "hero:1"));
        Assert.Equal((Stats(s).MaxHealth, Stats(s).MaxEnergy), (Hero(s).Health, Hero(s).Energy));
        s = Weak(s, 0);
        Refused(s, RpgError.EntityDefeated, new ConsumeItem("hero", "hero:1"));
        Refused(s, RpgError.EntityDefeated, new EquipItem("hero", "hero:2", "hand"));
        Refused(s, RpgError.EntityDefeated, new MoveItem("hero", "hero:1", 1));
    }

    [Fact]
    public void A_windup_blocks_wearing_and_using_but_not_arranging()
    {
        var s = Weak(World(4, "sword 1", "potion 2"), 50, 60);
        s.Apply(new Invoke("hero", "recovery"));
        for (var i = 0; i < 5; i++)
        {
            s.Tick();
        }

        Assert.Equal(Stage.Windup, s.State.Fighters![Field.Find(s.State, "hero")].Stage);
        Refused(s, RpgError.NotReady, new EquipItem("hero", "hero:1", "hand"));
        Refused(s, RpgError.NotReady, new ConsumeItem("hero", "hero:2"));
        s.Apply(new MoveItem("hero", "hero:2", 3));
        Assert.Equal(Stage.Windup, s.State.Fighters![Field.Find(s.State, "hero")].Stage);
    }

    /// <summary>Comandos ao acaso, válidos ou não: só consumir diminui o total, cada lugar tem um item e cada item um lugar.</summary>
    [Fact]
    public void Random_commands_never_create_lose_or_overlap_items()
    {
        var s = World(8, "sword 1", "axe 1", "plate 1", "ring 1", "potion 10", "potion 6", "gel 20");
        var dice = new Random(48);
        string[] slots = ["hand", "body", "ring-1", "ring-2"];
        var (accepted, refused, used) = (0, 0, 0);
        for (var i = 0; i < 6000; i++)
        {
            string uid = $"hero:{dice.Next(1, (int)Hero(s).Belongings!.Minted + 2)}";
            ItemCommand command = dice.Next(6) switch
            {
                0 or 1 => new MoveItem("hero", uid, dice.Next(-1, 9)),
                2 => new SplitItem("hero", uid, dice.Next(0, 8), dice.Next(0, 9)),
                3 => new EquipItem("hero", uid, slots[dice.Next(4)]),
                4 => new UnequipItem("hero", slots[dice.Next(4)]),
                _ => new ConsumeItem("hero", uid),
            };
            var (before, total) = (s.State, Total(s));
            try
            {
                s.Apply(command);
                accepted++;
                used += command is ConsumeItem ? 1 : 0;
                Assert.Equal(total - (command is ConsumeItem ? 1 : 0), Total(s));
            }
            catch (RpgViolation)
            {
                refused++;
                Assert.Same(before, s.State);
            }

            var held = Hero(s).Belongings!;
            Assert.Equal(held.Holdings.Count, held.Holdings.Select(h => h.Place).Distinct().Count());
            Assert.Equal(held.Holdings.Count, held.Holdings.Select(h => h.Instance.Uid).Distinct().Count());
            Assert.All(held.Holdings, h => Assert.InRange(h.Instance.Quantity, 1, s.Rules.Combat.Wares!.Types[h.Instance.Item].Stack));
            Assert.All(held.Holdings, h => Assert.True(h.Place.Slot is not null || h.Place.Space < held.Capacity));
            if (dice.Next(4) == 0)
            {
                s.Tick();
            }
        }

        Assert.True(accepted > 500 && refused > 500, $"{accepted} {refused} {used}");
        Assert.Equal(s.Result(), s.Replay());
    }
}
