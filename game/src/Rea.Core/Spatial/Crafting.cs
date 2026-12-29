using System.Numerics;
using Rea.Core.Rpg;

namespace Rea.Core.Spatial;

// LOTE060-A (EXPERIMENTAL, somente dados sintéticos): fabricar itens com um NPC artesão, no contrato 0.18.0. A receita é configuração:
// quem a oferece, com que requisitos (as mesmas condições dos diálogos), o que consome e o que produz. A fabricação é manual (um pedido
// do personagem), instantânea, determinística e sem taxa em Ouro. O Core decide tudo numa operação só: ou os materiais saem, o produto
// entra e o número da fabricação avança, ou recusa e nada muda. Nenhuma receita daqui é do PW.
//
// Cada pedido leva o número da próxima fabricação do personagem, como as negociações do LOTE053: repetido ou fora de ordem, é recusado.

/// <summary>Uma receita: <see cref="Inputs"/> saem das pilhas guardadas (nunca do equipado) e <see cref="Output"/> entra no inventário.</summary>
public sealed record Recipe(string Id, string Npc, IReadOnlyList<Condition> When, IReadOnlyList<(string Item, int Quantity)> Inputs, (string Item, int Quantity) Output);

/// <summary>O bloco <c>crafting</c> do 0.18.0.</summary>
public sealed record CraftingSpec(string Id, string Version, IReadOnlyList<Recipe> Recipes);

/// <summary>O bloco <c>crafting</c> já validado, com índice.</summary>
public sealed class Workshop(IReadOnlyList<Recipe> recipes)
{
    public IReadOnlyList<Recipe> Recipes { get; } = recipes;

    public IReadOnlyDictionary<string, Recipe> RecipeById { get; } = recipes.ToDictionary(r => r.Id, StringComparer.Ordinal);
}

/// <summary>
/// Fabricar uma vez a receita do artesão com quem se conversa. <see cref="Request"/>: o número da próxima fabricação do personagem
/// (<see cref="Journal.Crafts"/> + 1). Recusada, nada muda, nem esse número.
/// </summary>
public sealed record CraftItem(string EntityId, string RecipeId, long Request) : LoreCommand(EntityId);

/// <summary>A fabricação inteira. <see cref="Taken"/>: o consumido; <see cref="ItemId"/> e <see cref="Quantity"/>: o produzido.</summary>
public sealed record ItemCrafted(long Tick, string EntityId, string NpcId, string RecipeId, IReadOnlyList<(string Item, int Quantity)> Taken, string ItemId, int Quantity)
    : RpgEvent(Tick, EntityId);

/// <summary>Regras da fabricação. Só o Core decide.</summary>
public static class Crafting
{
    public const int MaxRecipes = Trainers.MaxOffers;
    public const int MaxInputs = Trainers.MaxItems;
    public const int MaxQuantity = Quests.MaxCount;

    internal static Workshop Load(SpatialScenario scenario, Lore lore, Wares wares, Commerce commerce)
    {
        var recipes = scenario.Crafting!.Recipes;
        var ids = new HashSet<string>(StringComparer.Ordinal);
        if (recipes.Count is < 1 or > MaxRecipes)
        {
            throw Fail(RpgError.InvalidDefinition, "/crafting/recipes");
        }

        for (var index = 0; index < recipes.Count; index++)
        {
            var (recipe, path) = (recipes[index], $"/crafting/recipes/{index}");
            if (!ids.Add(recipe.Id))
            {
                throw Fail(RpgError.InvalidDefinition, $"{path}/id");
            }

            if (!lore.NpcById.TryGetValue(recipe.Npc, out var npc))
            {
                throw Fail(RpgError.UnknownNpc, $"{path}/npc");
            }

            if (!npc.Spec.Roles.Contains(NpcRole.Crafter))
            {
                throw Fail(RpgError.InvalidDefinition, $"{path}/npc");
            }

            if (recipe.When.Count > Quests.MaxConditions)
            {
                throw Fail(RpgError.InvalidDefinition, $"{path}/when");
            }

            for (var c = 0; c < recipe.When.Count; c++)
            {
                if (!Quests.Valid(recipe.When[c], lore.QuestById, wares))
                {
                    throw Fail(RpgError.InvalidDefinition, $"{path}/when/{c}");
                }
            }

            if (recipe.Inputs.Count is < 1 or > MaxInputs || recipe.Inputs.Select(i => i.Item).Distinct(StringComparer.Ordinal).Count() != recipe.Inputs.Count)
            {
                throw Fail(RpgError.InvalidDefinition, $"{path}/inputs");
            }

            for (var k = 0; k < recipe.Inputs.Count; k++)
            {
                Check(recipe.Inputs[k], MaxQuantity, $"{path}/inputs/{k}");
            }

            // O produto cabe numa pilha; um equipamento sai um de cada vez, com identidade própria.
            Check(recipe.Output, wares.Types.TryGetValue(recipe.Output.Item, out var made) ? Math.Min(made.Stack, MaxQuantity) : MaxQuantity, $"{path}/output");
        }

        Economy(recipes, commerce);
        return new Workshop(recipes);

        void Check((string Item, int Quantity) pile, int most, string path)
        {
            if (!wares.Types.ContainsKey(pile.Item))
            {
                throw Fail(RpgError.UnknownItem, $"{path}/item");
            }

            // O vinculado e o exclusivo de missão não são consumidos nem reproduzidos por receita.
            if (commerce.Locked.ContainsKey(pile.Item))
            {
                throw Fail(RpgError.InvalidDefinition, $"{path}/item");
            }

            if (pile.Quantity < 1 || pile.Quantity > most)
            {
                throw Fail(RpgError.InvalidQuantity, $"{path}/quantity");
            }
        }
    }

    /// <summary>
    /// A economia das receitas: nenhuma dá volta (PCR-07, ciclos exploráveis), e nenhuma transforma só Ouro em mais Ouro. O custo de um
    /// item é o menor que se paga só com Ouro — comprando-o ou fabricando-o de itens que têm esse custo; o que só vem de criaturas,
    /// missões ou outro esforço não tem custo em Ouro, e vender o que se fabrica com ele é o ganho legítimo da profissão.
    /// </summary>
    private static void Economy(IReadOnlyList<Recipe> recipes, Commerce commerce)
    {
        var costs = new Dictionary<string, (BigInteger Gold, BigInteger Units)?>(StringComparer.Ordinal);
        var path = new HashSet<string>(StringComparer.Ordinal);
        for (var index = 0; index < recipes.Count; index++)
        {
            var recipe = recipes[index];
            _ = Cost(recipe.Output.Item, index);
            var paid = commerce.Offers.Where(o => o.Item == recipe.Output.Item).Max(o => o.Sell);
            if (paid is { } price && Batch(recipe, index) is { } batch && price * (BigInteger)recipe.Output.Quantity * batch.Units >= batch.Gold)
            {
                throw Fail(RpgError.InvalidDefinition, $"/crafting/recipes/{index}/output");
            }
        }

        // O menor custo por unidade, como fração exata; nulo se não se obtém só com Ouro. `from` é a receita citada se houver volta.
        (BigInteger Gold, BigInteger Units)? Cost(string item, int from)
        {
            if (costs.TryGetValue(item, out var known))
            {
                return known;
            }

            if (!path.Add(item))
            {
                throw Fail(RpgError.InvalidDefinition, $"/crafting/recipes/{from}/inputs");
            }

            (BigInteger Gold, BigInteger Units)? best = commerce.Offers.Where(o => o.Item == item).Min(o => o.Buy) is { } buy ? (buy, BigInteger.One) : null;
            for (var index = 0; index < recipes.Count; index++)
            {
                var recipe = recipes[index];
                if (recipe.Output.Item == item && Batch(recipe, index) is { } batch)
                {
                    var (gold, units) = Reduced(batch.Gold, batch.Units * recipe.Output.Quantity);
                    if (best is not { } current || gold * current.Units < current.Gold * units)
                    {
                        best = (gold, units);
                    }
                }
            }

            path.Remove(item);
            costs[item] = best;
            return best;
        }

        // O custo de uma execução inteira da receita; nulo se algum ingrediente não se obtém só com Ouro.
        (BigInteger Gold, BigInteger Units)? Batch(Recipe recipe, int index)
        {
            var (gold, units, bought) = (BigInteger.Zero, BigInteger.One, true);
            foreach (var (item, quantity) in recipe.Inputs)
            {
                // Todos os ingredientes são visitados, mesmo depois de um sem custo: uma volta por qualquer deles é recusada.
                if (Cost(item, index) is { } cost)
                {
                    (gold, units) = Reduced((gold * cost.Units) + (cost.Gold * quantity * units), units * cost.Units);
                }
                else
                {
                    bought = false;
                }
            }

            return bought ? (gold, units) : null;
        }

        // A mesma fração nos menores termos. Sem isto, numa cadeia compartilhada o denominador cresce a cada nível como o produto dos
        // anteriores, e a conferência deixa de terminar. `units` é sempre positivo, então o divisor nunca é zero.
        static (BigInteger Gold, BigInteger Units) Reduced(BigInteger gold, BigInteger units)
        {
            var common = BigInteger.GreatestCommonDivisor(gold, units);
            return (gold / common, units / common);
        }
    }

    /// <summary>
    /// Por que este personagem não fabrica a receita agora, sem olhar a conversa, a distância nem o número do pedido; nulo se nada
    /// impede. É a mesma conferência no pedido e no que a tela mostra. A ordem é fixa: requisitos, materiais, o que as missões em
    /// andamento reservam, espaço depois do consumo.
    /// </summary>
    public static RpgError? Refusal(Wares wares, Lore lore, Combatant actor, Recipe recipe)
    {
        ArgumentNullException.ThrowIfNull(actor);
        ArgumentNullException.ThrowIfNull(recipe);
        return recipe.When.FirstOrDefault(c => !Quests.Holds(lore, actor, c)) is { } unmet
                ? unmet.Kind == ConditionKind.Level ? RpgError.LevelTooLow : RpgError.ConditionNotMet
            : recipe.Inputs.Any(i => Quests.Held(actor, i.Item) < i.Quantity) ? RpgError.NotEnoughItems
            : recipe.Inputs.Any(i => Quests.Held(actor, i.Item) - Merchants.Reserved(lore, actor, i.Item) < i.Quantity) ? RpgError.QuestItem
            : Made(wares, actor, recipe) is null ? RpgError.InventoryFull : null;
    }

    /// <summary>
    /// Fabrica de uma vez: o personagem devolvido já tem os materiais a menos, o produto e o número da fabricação novos. Qualquer
    /// recusa lança antes de haver um personagem novo. Quem chama já conferiu a conversa e a distância.
    /// </summary>
    internal static Combatant Make(SpatialRules rules, Combatant actor, Npc npc, CraftItem craft, long tick, List<RpgEvent> events, string path)
    {
        var (wares, journal) = (rules.Combat.Wares!, actor.Journal!);
        if (craft.Request != checked(journal.Crafts + 1))
        {
            throw Fail(RpgError.StaleRequest, $"{path}/request");
        }

        // De outro artesão ou inexistente: para quem pede, dá no mesmo.
        if (rules.Crafting!.RecipeById.GetValueOrDefault(craft.RecipeId) is not { } recipe || recipe.Npc != npc.Id)
        {
            throw Fail(RpgError.UnknownRecipe, $"{path}/recipe");
        }

        if (Refusal(wares, rules.Lore!, actor, recipe) is { } error)
        {
            throw Fail(error, $"{path}/recipe");
        }

        actor = actor with { Belongings = Made(wares, actor, recipe)!, Journal = journal with { Crafts = craft.Request } };
        events.Add(new ItemCrafted(tick, actor.Id, npc.Id, recipe.Id, recipe.Inputs, recipe.Output.Item, recipe.Output.Quantity));
        return actor;
    }

    /// <summary>O inventário depois de consumir e produzir, ou nulo se o produto não cabe no espaço que sobra.</summary>
    private static Inventory? Made(Wares wares, Combatant actor, Recipe recipe)
    {
        var inventory = actor.Belongings!;
        foreach (var (item, quantity) in recipe.Inputs)
        {
            inventory = Quests.Take(inventory, item, quantity);
        }

        return Looting.Fit(wares, inventory, actor.Id, recipe.Output.Item, recipe.Output.Quantity);
    }

    private static RpgViolation Fail(RpgError error, string path) => new(error, path);
}
