using System.Text;
using System.Text.Json.Nodes;
using Rea.Contracts;
using Rea.Core.Rpg;
using Rea.Core.Spatial;
using Xunit;

namespace Rea.Core.Tests;

/// <summary>
/// LOTE053 (cenário 0.15.0): comprar e vender com um mercador muda Ouro, itens e a contagem de negociações numa operação só; qualquer
/// recusa deixa o personagem como estava, e um pedido repetido não negocia de novo. Preços EXPERIMENTAIS da fixture merchant-fight.
/// </summary>
public sealed class MerchantTests
{
    private const long M = 1_000_000;

    private static JsonObject Yard(Action<JsonObject>? edit = null)
    {
        var document = JsonNode.Parse(File.ReadAllBytes(Path.Combine(AppContext.BaseDirectory, "fixtures", "valid/merchant-fight.json")))!.AsObject();
        (document["ticks"], document["commands"]) = (0, new JsonArray());
        edit?.Invoke(document);
        return document;
    }

    private static (SpatialRules Rules, SpatialState State) Start(Action<JsonObject>? edit = null) =>
        Field.Start(ScenarioCodecV3.Parse(Encoding.UTF8.GetBytes(Yard(edit).ToJsonString())));

    private static SpatialState With(SpatialState state, Func<Combatant, Combatant> change)
    {
        Combatant[] combatants = [.. state.Combatants];
        var at = Field.Find(state, "hero");
        combatants[at] = change(combatants[at]);
        return state with { Combatants = combatants };
    }

    private static Combatant Hero(SpatialState state) => state.Combatants[Field.Find(state, "hero")];

    private static int Held(SpatialState state, string item) => Quests.Held(Hero(state), item);

    /// <summary>O herói com Ouro, conversando com o mercador.</summary>
    private static (SpatialRules Rules, SpatialState State) Market(long gold, Action<JsonObject>? edit = null)
    {
        var (rules, state) = Start(edit);
        return (rules, Do(rules, With(state, c => c with { Gold = gold }), new TalkTo("hero", "peddler")));
    }

    private static SpatialState Do(SpatialRules rules, SpatialState state, RpgCommand command) => Field.Apply(rules, state, command, 1).State;

    /// <summary>O pedido é recusado com o código esperado; o personagem recebido é o mesmo, com o mesmo Ouro, itens e diário.</summary>
    private static void Refused(RpgError error, SpatialRules rules, SpatialState state, RpgCommand command)
    {
        var before = Hero(state);
        var (gold, items, journal) = (before.Gold, before.Belongings!.Holdings.ToArray(), before.Journal);
        Assert.Equal(error, Assert.Throws<RpgViolation>(() => Field.Apply(rules, state, command, 1)).Error);
        Assert.Same(before, Hero(state));
        Assert.Equal((gold, journal), (Hero(state).Gold, Hero(state).Journal));
        Assert.Equal(items, Hero(state).Belongings!.Holdings);
    }

    [Fact]
    public void The_versions_are_the_new_ones_and_the_catalog_is_loaded()
    {
        var (rules, state) = Start();
        Assert.Equal(("0.15.0", "0.14.0"), (ResultCodecV3.VersionOf(rules), SaveCodecV2.VersionOf(rules)));
        Assert.Equal((7, 2), (rules.Commerce!.Offers.Count, rules.Commerce.Locked.Count));
        Assert.Equal(0, Hero(state).Journal?.Trades ?? 0);
    }

    [Fact]
    public void Buying_one_charges_the_price_and_completes_the_pile()
    {
        var (rules, state) = Market(12);
        var (after, events) = Field.Apply(rules, state, new BuyItem("hero", "wares-tonic", 1, 1), 1);
        Assert.Equal((7L, 13, 1L), (Hero(after).Gold, Held(after, "tonic"), Hero(after).Journal!.Trades));
        var bought = Assert.Single(events.OfType<ItemBought>());
        Assert.Equal(("peddler", "wares-tonic", "tonic", 1, 5L, 5L, 7L),
            (bought.NpcId, bought.OfferId, bought.ItemId, bought.Quantity, bought.Price, bought.Total, bought.Balance));
        Assert.Equal(Hero(state).Belongings!.Holdings.Count, Hero(after).Belongings!.Holdings.Count);
    }

    [Fact]
    public void Buying_many_fills_several_piles_at_once_and_the_stock_never_ends()
    {
        var (rules, state) = Market(1_000);
        var after = Do(rules, state, new BuyItem("hero", "wares-tonic", 20, 1)); // 8 + 4 de 10: 8 completam, 12 abrem outras duas
        Assert.Equal((900L, 32), (Hero(after).Gold, Held(after, "tonic")));
        Assert.Equal([10, 10, 10, 2], Hero(after).Belongings!.Holdings.Where(h => h.Instance.Item == "tonic").Select(h => h.Instance.Quantity).OrderDescending());
        Assert.Equal((1_000L, 12), (Hero(state).Gold, Held(state, "tonic"))); // o estado recebido não muda
    }

    [Fact]
    public void Selling_part_of_a_pile_keeps_the_rest_and_selling_all_frees_the_space()
    {
        var (rules, state) = Market(0);
        var (part, events) = Field.Apply(rules, state, new SellItem("hero", "hero:5", 3, 1), 1);
        Assert.Equal((6L, 5), (Hero(part).Gold, Hero(part).Belongings!.Find("hero:5")!.Instance.Quantity));
        var sold = Assert.Single(events.OfType<ItemSold>());
        Assert.Equal(("peddler", "hero:5", "tonic", 3, 2L, 6L, 6L), (sold.NpcId, sold.Uid, sold.ItemId, sold.Quantity, sold.Price, sold.Total, sold.Balance));

        var all = Do(rules, part, new SellItem("hero", "hero:3", 1, 2));
        Assert.Equal((12L, 2L), (Hero(all).Gold, Hero(all).Journal!.Trades));
        Assert.Null(Hero(all).Belongings!.Find("hero:3"));
    }

    [Fact]
    public void A_repeated_request_is_refused_and_the_next_one_goes_through()
    {
        var (rules, state) = Market(100);
        var order = new BuyItem("hero", "wares-tonic", 1, 1);
        var once = Do(rules, state, order);
        Refused(RpgError.StaleRequest, rules, once, order); // o mesmo pedido chegou duas vezes
        Refused(RpgError.StaleRequest, rules, once, new BuyItem("hero", "wares-tonic", 1, 3));
        var twice = Do(rules, once, order with { Request = 2 }); // comprar outra vez, de propósito
        Assert.Equal((90L, 14, 2L), (Hero(twice).Gold, Held(twice, "tonic"), Hero(twice).Journal!.Trades));
        Refused(RpgError.NotEnoughGold, rules, twice, new BuyItem("hero", "wares-long-blade", 1, 3));
        Assert.Equal(3L, Hero(Do(rules, twice, order with { Request = 3 })).Journal!.Trades); // a recusa não gastou o número
    }

    [Fact]
    public void Every_refused_purchase_leaves_everything_as_it_was()
    {
        var (rules, state) = Market(14);
        Refused(RpgError.NotEnoughGold, rules, state, new BuyItem("hero", "wares-tonic", 3, 1));
        Refused(RpgError.UnknownOffer, rules, state, new BuyItem("hero", "nothing", 1, 1));
        Refused(RpgError.UnknownOffer, rules, state, new BuyItem("hero", "wares-gel", 1, 1));
        foreach (var quantity in new[] { 0, -1, int.MinValue, 1_000, int.MaxValue })
        {
            Refused(RpgError.InvalidQuantity, rules, state, new BuyItem("hero", "wares-tonic", quantity, 1));
            Refused(RpgError.InvalidQuantity, rules, state, new SellItem("hero", "hero:5", quantity, 1));
        }
    }

    [Fact]
    public void A_purchase_that_does_not_fit_whole_buys_nothing()
    {
        var (rules, state) = Market(100_000, d => d["entities"]![0]!["inventory"]!["capacity"] = 10);
        var room = Merchants.MostToBuy(rules.Combat.Wares!, Hero(state), rules.Commerce!.OfferById["wares-tonic"]);
        Assert.Equal(18, room); // faltam 2 e 6 nas pilhas de 8 e de 4, e sobra um espaço de 10
        Refused(RpgError.InventoryFull, rules, state, new BuyItem("hero", "wares-tonic", room + 1, 1));
        var full = Do(rules, state, new BuyItem("hero", "wares-tonic", room, 1));
        Assert.Equal(30, Held(full, "tonic"));
        Refused(RpgError.InventoryFull, rules, full, new BuyItem("hero", "wares-blade", 1, 2));
    }

    [Fact]
    public void Every_refused_sale_leaves_everything_as_it_was()
    {
        var (rules, state) = Market(0);
        Refused(RpgError.ItemNotInInventory, rules, state, new SellItem("hero", "hero:99", 1, 1));
        Refused(RpgError.NotEnoughItems, rules, state, new SellItem("hero", "hero:5", 9, 1));
        Refused(RpgError.ItemBound, rules, state, new SellItem("hero", "hero:4", 1, 1));
        Refused(RpgError.QuestItem, rules, state, new SellItem("hero", "hero:2", 1, 1));
        Refused(RpgError.ItemNotAccepted, rules, state, new SellItem("hero", "hero:8", 1, 1));
        var worn = Do(rules, state, new EquipItem("hero", "hero:1", "weapon"));
        Refused(RpgError.ItemIsEquipped, rules, worn, new SellItem("hero", "hero:1", 1, 1));
    }

    [Fact]
    public void What_an_active_quest_will_take_is_not_sold()
    {
        var (rules, state) = Market(0);
        var on = With(state, c => c with { Journal = c.Journal! with { Quests = [new QuestEntry("cleanup", QuestStatus.Active, [0, 0])] } });
        Refused(RpgError.QuestItem, rules, on, new SellItem("hero", "hero:9", 4, 1)); // tem 5, a missão pede 2
        Assert.Equal(2, Held(Do(rules, on, new SellItem("hero", "hero:9", 3, 1)), "slime-gel"));
        Assert.Equal(3, Merchants.MostToSell(rules.Commerce!, rules.Lore!, Hero(on), "peddler", Hero(on).Belongings!.Find("hero:9")!));
    }

    [Fact]
    public void The_gold_limit_and_the_largest_deal_never_overflow()
    {
        var (rules, state) = Market(Looting.MaxGold - 5);
        Refused(RpgError.GoldLimit, rules, state, new SellItem("hero", "hero:5", 3, 1));
        Assert.Equal(Looting.MaxGold - 1, Hero(Do(rules, state, new SellItem("hero", "hero:5", 2, 1))).Gold);

        var (dear, poor) = Market(1_000, d => d["merchant"]!["offers"]![0]!["buy"] = Merchants.MaxPrice);
        Refused(RpgError.NotEnoughGold, dear, poor, new BuyItem("hero", "wares-tonic", Merchants.MaxQuantity, 1));
    }

    [Fact]
    public void Trading_needs_the_talk_with_that_merchant_and_to_be_near()
    {
        var (rules, start) = Start();
        var rich = With(start, c => c with { Gold = 1_000 });
        Refused(RpgError.NoConversation, rules, rich, new BuyItem("hero", "wares-tonic", 1, 1));
        Refused(RpgError.NoConversation, rules, rich, new SellItem("hero", "hero:5", 1, 1));
        var teacher = Do(rules, rich, new TalkTo("hero", "teacher"));
        Refused(RpgError.UnknownOffer, rules, teacher, new BuyItem("hero", "wares-tonic", 1, 1));
        Refused(RpgError.ItemNotAccepted, rules, teacher, new SellItem("hero", "hero:5", 1, 1));

        var talking = Do(rules, rich, new TalkTo("hero", "peddler"));
        Body[] bodies = [.. talking.Bodies];
        var at = Field.Find(talking, "hero");
        bodies[at] = bodies[at] with { X = 7 * M, Y = 7 * M };
        Refused(RpgError.OutOfRange, rules, talking with { Bodies = bodies }, new BuyItem("hero", "wares-tonic", 1, 1));
        Refused(RpgError.OutOfRange, rules, talking with { Bodies = bodies }, new SellItem("hero", "hero:5", 1, 1));
    }

    [Fact]
    public void Buying_and_selling_back_always_loses_gold()
    {
        var (rules, state) = Market(1_000);
        foreach (var offer in rules.Commerce!.Offers.Where(o => o.Buy is not null && o.Sell is not null))
        {
            var bought = Do(rules, state, new BuyItem("hero", offer.Id, 1, 1));
            var uid = Hero(bought).Belongings!.Holdings.Last(h => h.Instance.Item == offer.Item).Instance.Uid;
            Assert.True(Hero(Do(rules, bought, new SellItem("hero", uid, 1, 2))).Gold < 1_000, offer.Id);
        }

        // Nem entre dois mercadores: o segundo não pode pagar o que o primeiro cobra.
        Assert.Equal(RpgError.InvalidDefinition, Assert.Throws<RpgViolation>(() => Start(d =>
        {
            var other = d["lore"]!["npcs"]![3]!.DeepClone();
            (other["id"], other["x"], other["y"]) = ("rival", 5 * M, 6 * M);
            d["lore"]!["npcs"]!.AsArray().Add(other);
            d["merchant"]!["offers"]!.AsArray().Add(new JsonObject { ["id"] = "rival-tonic", ["npc"] = "rival", ["item"] = "tonic", ["buy"] = null, ["sell"] = 5 });
        })).Error);
    }

    [Fact]
    public void The_most_shown_is_exactly_what_the_order_accepts()
    {
        var (rules, state) = Market(47);
        foreach (var offer in rules.Commerce!.Offers.Where(o => o.Buy is not null))
        {
            var most = Merchants.MostToBuy(rules.Combat.Wares!, Hero(state), offer);
            Assert.Throws<RpgViolation>(() => Do(rules, state, new BuyItem("hero", offer.Id, most + 1, 1)));
            Assert.Equal(most > 0, Merchants.RefusalToBuy(rules.Combat.Wares!, Hero(state), offer, 1) is null);
            if (most > 0)
            {
                Do(rules, state, new BuyItem("hero", offer.Id, most, 1));
            }
        }
    }

    [Fact]
    public void The_previous_contract_does_not_know_merchants()
    {
        var old = Yard(d => d["version"] = "0.14.0");
        Assert.Throws<ContractViolation>(() => ScenarioCodecV3.Parse(Encoding.UTF8.GetBytes(old.ToJsonString())));
    }
}
