using System.Text;
using System.Text.Json.Nodes;
using Rea.Contracts;
using Rea.Core.Rpg;
using Rea.Core.Spatial;
using Xunit;

namespace Rea.Core.Tests;

/// <summary>
/// LOTE060-A (cenário 0.18.0): fabricar consome os materiais, entrega o produto e avança a contagem numa operação só; qualquer recusa
/// deixa o personagem como estava, um pedido repetido não fabrica de novo, e nenhuma receita transforma só Ouro em mais Ouro.
/// Receitas EXPERIMENTAIS da fixture crafting-fight; a do colete é sintética.
/// </summary>
public sealed class CraftingTests
{
    private const long M = 1_000_000;

    private static byte[] Fixture(string name) => File.ReadAllBytes(Path.Combine(AppContext.BaseDirectory, "fixtures", "valid", name));

    private static JsonObject Yard(Action<JsonObject>? edit = null)
    {
        var document = JsonNode.Parse(Fixture("crafting-fight.json"))!.AsObject();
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

    /// <summary>O mesmo estado com <paramref name="count"/> unidades a menos na pilha do item.</summary>
    private static SpatialState Fewer(SpatialState state, string item, int count) => With(state, c =>
    {
        var held = c.Belongings!.Holdings.Single(h => h.Instance.Item == item);
        return c with { Belongings = c.Belongings.Change([held], [held with { Instance = held.Instance with { Quantity = held.Instance.Quantity - count } }]) };
    });

    private static SpatialState Do(SpatialRules rules, SpatialState state, RpgCommand command) => Field.Apply(rules, state, command, 1).State;

    /// <summary>O herói conversando com a artesã.</summary>
    private static (SpatialRules Rules, SpatialState State) Bench(Action<JsonObject>? edit = null)
    {
        var (rules, state) = Start(edit);
        return (rules, Do(rules, state, new TalkTo("hero", "artisan")));
    }

    private static CraftItem Brew(long request) => new("hero", "brew-tonic", request);

    private static CraftItem Vest(long request) => new("hero", "synthetic-vest", request);

    /// <summary>O pedido é recusado com o código esperado; o personagem recebido é o mesmo, com os mesmos itens, UIDs e diário.</summary>
    private static void Refused(RpgError error, SpatialRules rules, SpatialState state, RpgCommand command)
    {
        var before = Hero(state);
        var (gold, minted, items, journal) = (before.Gold, before.Belongings!.Minted, before.Belongings.Holdings.ToArray(), before.Journal);
        Assert.Equal(error, Assert.Throws<RpgViolation>(() => Field.Apply(rules, state, command, 1)).Error);
        Assert.Same(before, Hero(state));
        Assert.Equal((gold, minted, journal), (Hero(state).Gold, Hero(state).Belongings!.Minted, Hero(state).Journal));
        Assert.Equal(items, Hero(state).Belongings!.Holdings);
    }

    private static JsonObject Pile(string item, int quantity = 1) => new() { ["item"] = item, ["quantity"] = quantity };

    private static Action<JsonObject> Recipe(string field, JsonNode value, int index = 0) => d => d["crafting"]!["recipes"]![index]![field] = value;

    private static Action<JsonObject> Recipes(params (JsonObject Input, JsonObject Output)[] steps) => d => d["crafting"]!["recipes"] =
        new JsonArray([.. steps.Select((step, k) => (JsonNode)new JsonObject
        {
            // Cópias: um teste pode usar a mesma pilha em mais de um cenário.
            ["id"] = $"step-{k}", ["npc"] = "artisan", ["when"] = new JsonArray(), ["inputs"] = new JsonArray(step.Input.DeepClone()),
            ["output"] = step.Output.DeepClone(),
        })]);

    [Fact]
    public void The_versions_are_the_new_ones_and_the_recipes_are_loaded()
    {
        var (rules, state) = Start();
        Assert.Equal(("0.18.0", "0.17.0"), (ResultCodecV3.VersionOf(rules), SaveCodecV2.VersionOf(rules)));
        Assert.Equal(["brew-tonic", "synthetic-vest"], rules.Crafting!.Recipes.Select(r => r.Id));
        Assert.Equal(0, Hero(state).Journal?.Crafts ?? 0);
    }

    [Fact]
    public void A_stackable_product_completes_a_pile_and_the_piles_keep_their_identity()
    {
        var (rules, state) = Bench();
        var (after, events) = Field.Apply(rules, state, Brew(1), 1);
        Assert.Equal((13, 2, 1L, Hero(state).Gold), (Held(after, "tonic"), Held(after, "slime-gel"), Hero(after).Journal!.Crafts, Hero(after).Gold));
        Assert.Equal(Hero(state).Belongings!.Holdings.Select(h => h.Instance.Uid), Hero(after).Belongings!.Holdings.Select(h => h.Instance.Uid));
        Assert.Equal(Hero(state).Belongings!.Minted, Hero(after).Belongings!.Minted);
        var crafted = Assert.Single(events.OfType<ItemCrafted>());
        Assert.Equal(("artisan", "brew-tonic", "tonic", 1), (crafted.NpcId, crafted.RecipeId, crafted.ItemId, crafted.Quantity));
        Assert.Equal([("slime-gel", 3)], crafted.Taken);
        Assert.Equal((12, 5), (Held(state, "tonic"), Held(state, "slime-gel"))); // o estado recebido não muda
    }

    [Fact]
    public void Each_piece_of_equipment_gets_a_new_identity_and_a_used_one_never_comes_back()
    {
        var (rules, state) = Bench(d => d["entities"]![0]!["inventory"]!["items"]![8]!["quantity"] = 2); // o gel inteiro vai na receita
        var (minted, gel) = (Hero(state).Belongings!.Minted, Hero(state).Belongings!.Holdings.Single(h => h.Instance.Item == "slime-gel").Instance.Uid);
        var after = Do(rules, state, Vest(1));
        var vests = Hero(after).Belongings!.Holdings.Where(h => h.Instance.Item == "padded-vest").Select(h => h.Instance.Uid).ToList();
        Assert.Equal(2, vests.Count);
        Assert.Equal($"hero:{minted + 1}", vests[1]);
        Assert.Null(Hero(after).Belongings!.Find(gel));
        Assert.Equal(minted + 1, Hero(after).Belongings!.Minted);
        Assert.Equal(Hero(after).Belongings!.Holdings.Count, Hero(after).Belongings!.Holdings.Select(h => h.Instance.Uid).Distinct().Count());
    }

    [Fact]
    public void A_repeated_request_is_refused_and_a_refusal_does_not_spend_the_number()
    {
        var (rules, state) = Bench();
        var once = Do(rules, state, Brew(1));
        Refused(RpgError.StaleRequest, rules, once, Brew(1)); // o mesmo pedido chegou duas vezes
        Refused(RpgError.StaleRequest, rules, once, Brew(3));
        Refused(RpgError.NotEnoughItems, rules, once, Brew(2));
        var rich = With(once, c => c with { Belongings = Looting.Fit(rules.Combat.Wares!, c.Belongings!, c.Id, "slime-gel", 3) });
        Assert.Equal(2L, Hero(Do(rules, rich, Brew(2))).Journal!.Crafts);
    }

    [Fact]
    public void Every_refused_craft_leaves_everything_as_it_was()
    {
        var (rules, start) = Start();
        Refused(RpgError.NoConversation, rules, start, Brew(1));
        var peddler = Do(rules, start, new TalkTo("hero", "peddler"));
        Refused(RpgError.UnknownRecipe, rules, peddler, Brew(1));

        var (bench, state) = Bench();
        Refused(RpgError.UnknownRecipe, bench, state, new CraftItem("hero", "nothing", 1));
        Body[] bodies = [.. state.Bodies];
        var at = Field.Find(state, "hero");
        bodies[at] = bodies[at] with { X = 7 * M, Y = 7 * M };
        Refused(RpgError.OutOfRange, bench, state with { Bodies = bodies }, Brew(1));

        var (level, young) = Bench(Recipe("when", new JsonArray(new JsonObject { ["kind"] = "level", ["min"] = 2 })));
        Refused(RpgError.LevelTooLow, level, young, Brew(1));
        var (gated, without) = Bench(Recipe("when", new JsonArray(new JsonObject { ["kind"] = "quest", ["quest"] = "patrol", ["is"] = new JsonArray("done") })));
        Refused(RpgError.ConditionNotMet, gated, without, Brew(1));
    }

    [Fact]
    public void The_room_is_the_one_left_after_the_materials_are_taken()
    {
        static void Full(JsonObject d) => d["entities"]![0]!["inventory"]!["capacity"] = 9; // os nove espaços ocupados
        var (rules, state) = Bench(Full);
        Refused(RpgError.InventoryFull, rules, state, Vest(1)); // sobram 3 de gel e 2 rações: nenhum espaço se abre
        Assert.Equal(13, Held(Do(rules, state, Brew(1)), "tonic")); // o empilhável completa a pilha que já tem

        var (whole, packed) = Bench(d =>
        {
            Full(d);
            Recipe("inputs", new JsonArray(Pile("slime-gel", 5)), 1)(d);
        });
        var after = Do(whole, packed, Vest(1)); // a pilha inteira sai e o colete ocupa o lugar dela
        Assert.Equal((2, 9), (Held(after, "padded-vest"), Hero(after).Belongings!.Holdings.Count));
    }

    [Fact]
    public void Only_what_an_active_quest_will_take_is_reserved_and_the_rest_is_usable()
    {
        var (rules, state) = Bench();
        QuestEntry Cleanup(QuestStatus status) => new("cleanup", status, [0, 0]); // pede 2 de gel
        SpatialState On(params QuestEntry[] quests) => With(state, c => c with { Journal = c.Journal! with { Quests = quests } });

        var active = On(Cleanup(QuestStatus.Active));
        Assert.Equal(2, Held(Do(rules, active, Brew(1)), "slime-gel")); // 5 = 2 reservados + 3 livres
        var fewer = Fewer(active, "slime-gel", 1);
        Refused(RpgError.QuestItem, rules, fewer, Brew(1)); // há 4, só 2 livres
        Assert.Equal(2, Held(Do(rules, fewer, Vest(1)), "slime-gel")); // o excedente ainda serve a quem pede 2

        // Não aceita, entregue com a recompensa pendente ou concluída: nada fica reservado. Uma lição que pede gel também não reserva.
        foreach (var quests in new[] { Array.Empty<QuestEntry>(), [Cleanup(QuestStatus.Pending)], [Cleanup(QuestStatus.Done)] })
        {
            var free = Fewer(On(quests), "slime-gel", 2);
            Assert.Equal(0, Held(Do(rules, free, Brew(1)), "slime-gel"));
        }

        Assert.Contains(rules.Training!.Offers, o => o.Items.Any(i => i.Item == "slime-gel"));
    }

    [Fact]
    public void What_is_equipped_is_never_consumed()
    {
        var (rules, state) = Bench(Recipes((Pile("padded-vest"), Pile("tonic"))));
        var worn = Do(rules, state, new EquipItem("hero", "hero:3", "armor"));
        Refused(RpgError.NotEnoughItems, rules, worn, new CraftItem("hero", "step-0", 1));
    }

    [Theory]
    [InlineData("field-ration", 1, "tonic", 2)] // paga 3, recebe 4
    [InlineData("field-ration", 2, "padded-vest", 1)] // paga 6, recebe 6: nem empatar, como entre os mercadores
    public void A_recipe_fed_only_by_gold_never_pays_back(string input, int taken, string output, int made)
    {
        var error = Assert.Throws<RpgViolation>(() => Start(Recipes((Pile(input, taken), Pile(output, made)))));
        Assert.Equal((RpgError.InvalidDefinition, "/crafting/recipes/0/output"), (error.Error, error.Path));
    }

    [Fact]
    public void The_cost_of_a_chain_is_exact_even_when_a_unit_costs_a_fraction()
    {
        // 1 ração (3 de Ouro) dá 2 géis: 1,5 cada. Um gel por um tônico (vende a 2) daria lucro sem fim; dois géis por um, não.
        var first = (Pile("field-ration"), Pile("slime-gel", 2));
        var error = Assert.Throws<RpgViolation>(() => Start(Recipes(first, (Pile("slime-gel"), Pile("tonic")))));
        Assert.Equal((RpgError.InvalidDefinition, "/crafting/recipes/1/output"), (error.Error, error.Path));
        Assert.Equal(2, Start(Recipes(first, (Pile("slime-gel", 2), Pile("tonic")))).Rules.Crafting!.Recipes.Count);
    }

    [Fact]
    public void What_comes_from_effort_may_be_sold_at_a_profit()
    {
        // O mercador paga 1 pelo gel e 4 pelo tônico: três géis viram 4 de Ouro em vez de 3, e o gel não se compra.
        var (rules, state) = Bench(d => d["merchant"]!["offers"]![0]!["sell"] = 4);
        var brewed = Do(rules, state, Brew(1));
        var market = Do(rules, brewed, new TalkTo("hero", "peddler"));
        var uid = Hero(market).Belongings!.Holdings.First(h => h.Instance.Item == "tonic").Instance.Uid;
        Assert.Equal(Hero(state).Gold + 4, Hero(Do(rules, market, new SellItem("hero", uid, 1, 1))).Gold);
    }

    /// <summary>
    /// Materiais sintéticos m0..m64 (só m0 se compra, a 3) e uma receita por nível, cada uma usando os até quatro produtos anteriores,
    /// <paramref name="each"/> de cada. Com o rendimento igual ao total consumido, toda unidade custa exatamente 3.
    /// </summary>
    private static Action<JsonObject> Shared(Func<int, int> made, int each = 249, long? topSells = null, bool circle = false) => d =>
    {
        var entries = d["items"]!["entries"]!.AsArray();
        var plain = entries.First(e => (string)e!["id"]! == "slime-gel")!;
        for (var k = 0; k <= 64; k++)
        {
            var item = plain.DeepClone();
            (item["id"], item["name"], item["stack"]) = ($"m{k}", $"M{k}", 999);
            entries.Add(item);
        }

        var offers = new JsonArray(new JsonObject { ["id"] = "sell-m0", ["npc"] = "peddler", ["item"] = "m0", ["buy"] = 3, ["sell"] = null });
        if (topSells is { } price)
        {
            offers.Add(new JsonObject { ["id"] = "take-top", ["npc"] = "peddler", ["item"] = "m64", ["buy"] = null, ["sell"] = price });
        }

        d["merchant"]!["offers"] = offers;
        d["crafting"]!["recipes"] = new JsonArray([.. Enumerable.Range(1, 64).Select(k =>
        {
            var used = Enumerable.Range(Math.Max(0, k - 4), Math.Min(k, 4)).Select(j => Pile($"m{j}", each)).ToList();
            if (circle && k == 1)
            {
                used.Add(Pile("m64", each));
            }

            return (JsonNode)new JsonObject
            {
                ["id"] = $"level-{k}", ["npc"] = "artisan", ["when"] = new JsonArray(), ["inputs"] = new JsonArray([.. used]),
                ["output"] = Pile($"m{k}", made(k)),
            };
        })]);
    };

    private static int Even(int level) => 249 * Math.Min(level, 4);

    /// <summary>A carga num prazo: antes da redução das frações ela não terminava. O teto é folgado para a máquina carregada.</summary>
    private static Task<SpatialRules> Load(Action<JsonObject> edit) =>
        Task.Run(() => Start(edit).Rules, TestContext.Current.CancellationToken).WaitAsync(TimeSpan.FromSeconds(60), TestContext.Current.CancellationToken);

    [Theory]
    [InlineData(999, 999)] // rendimento máximo
    [InlineData(997, 991)] // primos: as frações não se cancelam sozinhas
    [InlineData(997, 1)]
    public async Task A_shared_chain_of_every_recipe_loads_at_high_yields(int made, int each) =>
        Assert.Equal(64, (await Load(Shared(_ => made, each))).Crafting!.Recipes.Count);

    [Fact]
    public async Task At_the_end_of_a_shared_chain_a_tie_is_still_refused_and_one_coin_less_is_still_accepted()
    {
        var error = await Assert.ThrowsAsync<RpgViolation>(() => Load(Shared(Even, topSells: 3)));
        Assert.Equal((RpgError.InvalidDefinition, "/crafting/recipes/63/output"), (error.Error, error.Path));
        Assert.Equal(64, (await Load(Shared(Even, topSells: 2))).Crafting!.Recipes.Count);
    }

    [Fact]
    public async Task A_shared_chain_closed_in_a_circle_is_still_refused()
    {
        var error = await Assert.ThrowsAsync<RpgViolation>(() => Load(Shared(Even, circle: true)));
        Assert.Equal(RpgError.InvalidDefinition, error.Error);
        Assert.EndsWith("/inputs", error.Path, StringComparison.Ordinal);
    }

    [Theory]
    [InlineData(5, false)]
    [InlineData(6, true)] // 6 tônicos a 1 de Ouro pagam os 6 gastos: empate
    public void Fractional_costs_stay_exact_where_two_branches_share_an_ingredient(int made, bool refused)
    {
        void Edit(JsonObject d)
        {
            // 1 ração (3) → 2 géis (1,5 cada); 1 gel + 1 ração (4,5) → 1 elixir; 1 gel + 1 elixir (6) → `made` tônicos.
            Recipes((Pile("field-ration"), Pile("slime-gel", 2)), (Pile("slime-gel"), Pile("fury-draught")), (Pile("slime-gel"), Pile("tonic", made)))(d);
            d["crafting"]!["recipes"]![1]!["inputs"] = new JsonArray(Pile("slime-gel"), Pile("field-ration"));
            d["crafting"]!["recipes"]![2]!["inputs"] = new JsonArray(Pile("slime-gel"), Pile("fury-draught"));
            d["merchant"]!["offers"]!.AsArray().First(o => (string)o!["item"]! == "tonic")!["sell"] = 1;
        }

        if (refused)
        {
            Assert.Equal("/crafting/recipes/2/output", Assert.Throws<RpgViolation>(() => Start(Edit)).Path);
        }
        else
        {
            Assert.Equal(3, Start(Edit).Rules.Crafting!.Recipes.Count);
        }
    }

    [Theory]
    [InlineData("tonic", "tonic")]
    [InlineData("field-ration", "tonic")]
    public void Recipes_never_go_in_circles(string first, string second)
    {
        var steps = first == second
            ? new[] { (Pile(first), Pile(second)) }
            : new[] { (Pile(first), Pile(second)), (Pile(second), Pile(first)) };
        Assert.Equal(RpgError.InvalidDefinition, Assert.Throws<RpgViolation>(() => Start(Recipes(steps))).Error);
    }

    [Fact]
    public void The_same_orders_give_the_same_bytes_and_match_the_golden_result()
    {
        var (first, again) = (ResultCodecV3.Execute(Fixture("crafting-fight.json")), ResultCodecV3.Execute(Fixture("crafting-fight.json")));
        Assert.True(first.Accepted);
        Assert.Equal(first.Document, again.Document);
        Assert.Equal(Fixture("crafting-fight.result.json"), first.Document);
    }

    [Fact]
    public void The_previous_contract_does_not_know_crafting()
    {
        var old = Yard(d => d["version"] = "0.17.0");
        Assert.Throws<ContractViolation>(() => ScenarioCodecV3.Parse(Encoding.UTF8.GetBytes(old.ToJsonString())));
    }
}
