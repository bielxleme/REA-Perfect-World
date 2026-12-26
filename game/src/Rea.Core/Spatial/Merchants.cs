using Rea.Core.Rpg;

namespace Rea.Core.Spatial;

// LOTE053 (EXPERIMENTAL, somente dados sintéticos): comprar de e vender a um NPC mercador, no contrato 0.15.0. O catálogo é
// configuração imutável do cenário: quem negocia, qual item e por quanto Ouro. O estoque é ilimitado e não é guardado. O Core decide
// tudo numa operação só: ou o Ouro e os itens mudam juntos, ou recusa e nada muda. Nenhum preço daqui é do PW.
//
// Cada pedido leva o número da próxima negociação do personagem. Concluída, o número avança; repetir o mesmo pedido (clique duplo,
// reenvio) é recusado, e uma negociação seguinte, com o número novo, vale mesmo que seja idêntica.

/// <summary>
/// Um item no catálogo de um mercador. <see cref="Buy"/>: quanto o personagem paga por unidade; <see cref="Sell"/>: quanto recebe.
/// Nulo: o mercador não vende, ou não compra, o item.
/// </summary>
public sealed record Ware(string Id, string Npc, string Item, long? Buy, long? Sell);

/// <summary>Por que um item nunca pode ser vendido.</summary>
public enum LockReason
{
    /// <summary>Vinculado ao personagem.</summary>
    Bound,

    /// <summary>Essencial a uma missão.</summary>
    Quest,
}

/// <summary>O bloco <c>merchant</c> do 0.15.0.</summary>
public sealed record MerchantSpec(string Id, string Version, IReadOnlyList<Ware> Offers, IReadOnlyList<(string Item, LockReason Reason)> Locked);

/// <summary>O bloco <c>merchant</c> já validado, com índices.</summary>
public sealed class Commerce(IReadOnlyList<Ware> offers, IReadOnlyList<(string Item, LockReason Reason)> locked)
{
    public IReadOnlyList<Ware> Offers { get; } = offers;

    public IReadOnlyDictionary<string, Ware> OfferById { get; } = offers.ToDictionary(o => o.Id, StringComparer.Ordinal);

    public IReadOnlyDictionary<string, LockReason> Locked { get; } = locked.ToDictionary(l => l.Item, l => l.Reason, StringComparer.Ordinal);

    /// <summary>Quanto este mercador paga por unidade do item; nulo se não o compra.</summary>
    public long? PriceTo(string npc, string item) => Offers.FirstOrDefault(o => o.Npc == npc && o.Item == item)?.Sell;
}

/// <summary>
/// Uma negociação com o mercador com quem se conversa. <see cref="Request"/>: o número da próxima negociação do personagem
/// (<see cref="Journal.Trades"/> + 1). Recusada, nada muda, nem esse número.
/// </summary>
public abstract record Trade(string EntityId, int Quantity, long Request) : LoreCommand(EntityId);

/// <summary>Comprar <see cref="Trade.Quantity"/> unidades de uma oferta.</summary>
public sealed record BuyItem(string EntityId, string OfferId, int Quantity, long Request) : Trade(EntityId, Quantity, Request);

/// <summary>Vender <see cref="Trade.Quantity"/> unidades de uma pilha guardada.</summary>
public sealed record SellItem(string EntityId, string Uid, int Quantity, long Request) : Trade(EntityId, Quantity, Request);

/// <summary>A compra inteira. <see cref="Price"/>: por unidade; <see cref="Total"/>: o cobrado; <see cref="Balance"/>: o saldo que ficou.</summary>
public sealed record ItemBought(long Tick, string EntityId, string NpcId, string OfferId, string ItemId, int Quantity, long Price, long Total, long Balance)
    : RpgEvent(Tick, EntityId);

/// <summary>A venda inteira, da pilha <see cref="Uid"/>. <see cref="Total"/>: o recebido; <see cref="Balance"/>: o saldo já com ele.</summary>
public sealed record ItemSold(long Tick, string EntityId, string NpcId, string Uid, string ItemId, int Quantity, long Price, long Total, long Balance)
    : RpgEvent(Tick, EntityId);

/// <summary>Regras dos mercadores. Só o Core decide. Os limites são os que o jogo já tinha.</summary>
public static class Merchants
{
    public const int MaxOffers = Trainers.MaxOffers;
    public const int MaxQuantity = Quests.MaxCount;
    public const long MaxPrice = Looting.MaxGoldDrop;

    internal static Commerce Load(SpatialScenario scenario, Lore lore, Wares wares)
    {
        var (_, _, offers, locked) = scenario.Merchant!;
        if (offers.Count is < 1 or > MaxOffers)
        {
            throw Fail(RpgError.InvalidDefinition, "/merchant/offers");
        }

        var (ids, pairs) = (new HashSet<string>(StringComparer.Ordinal), new HashSet<(string, string)>());
        for (var index = 0; index < offers.Count; index++)
        {
            var (offer, path) = (offers[index], $"/merchant/offers/{index}");
            if (!ids.Add(offer.Id))
            {
                throw Fail(RpgError.InvalidDefinition, $"{path}/id");
            }

            if (!lore.NpcById.TryGetValue(offer.Npc, out var npc))
            {
                throw Fail(RpgError.UnknownNpc, $"{path}/npc");
            }

            if (!npc.Spec.Roles.Contains(NpcRole.Merchant))
            {
                throw Fail(RpgError.InvalidDefinition, $"{path}/npc");
            }

            if (!wares.Types.ContainsKey(offer.Item))
            {
                throw Fail(RpgError.UnknownItem, $"{path}/item");
            }

            // Um item por mercador uma vez só: o preço de venda sai do item, sem escolher entre ofertas.
            if (!pairs.Add((offer.Npc, offer.Item)))
            {
                throw Fail(RpgError.InvalidDefinition, $"{path}/item");
            }

            if ((offer.Buy is null && offer.Sell is null) || offer.Buy is < 1 or > MaxPrice || offer.Sell is < 1 or > MaxPrice)
            {
                throw Fail(RpgError.InvalidDefinition, path);
            }
        }

        // Comprar e revender na hora, no mesmo mercador ou entre dois, sempre perde Ouro.
        for (var index = 0; index < offers.Count; index++)
        {
            if (offers[index].Sell is { } paid && offers.Any(o => o.Item == offers[index].Item && o.Buy <= paid))
            {
                throw Fail(RpgError.InvalidDefinition, $"/merchant/offers/{index}/sell");
            }
        }

        var names = new HashSet<string>(StringComparer.Ordinal);
        for (var index = 0; index < locked.Count; index++)
        {
            var (item, path) = (locked[index].Item, $"/merchant/locked/{index}/item");
            if (!wares.Types.ContainsKey(item))
            {
                throw Fail(RpgError.UnknownItem, path);
            }

            // Um preço para o que nunca se vende seria uma promessa falsa.
            if (!names.Add(item) || offers.Any(o => o.Item == item && o.Sell is not null))
            {
                throw Fail(RpgError.InvalidDefinition, path);
            }
        }

        return new Commerce(offers, locked);
    }

    /// <summary>Unidades do item que as missões em andamento ainda vão recolher na entrega.</summary>
    public static int Reserved(Lore lore, Combatant actor, string item)
    {
        ArgumentNullException.ThrowIfNull(lore);
        ArgumentNullException.ThrowIfNull(actor);
        return (actor.Journal ?? Journal.Empty).Quests.Where(q => q.Status == QuestStatus.Active)
            .SelectMany(q => lore.QuestById[q.Quest].Objectives)
            .Where(o => o.Kind == ObjectiveKind.Collect && o.Targets[0] == item)
            .Sum(o => o.Count);
    }

    /// <summary>
    /// Por que este personagem não compra esta quantidade agora, sem olhar a conversa nem a distância; nulo se nada impede. É a mesma
    /// conferência no pedido e no que a tela mostra. A ordem é fixa: oferta, quantidade, Ouro, espaço.
    /// </summary>
    public static RpgError? RefusalToBuy(Wares wares, Combatant actor, Ware offer, int quantity)
    {
        ArgumentNullException.ThrowIfNull(actor);
        ArgumentNullException.ThrowIfNull(offer);
        return offer.Buy is not { } price ? RpgError.UnknownOffer
            : quantity is < 1 or > MaxQuantity ? RpgError.InvalidQuantity
            : actor.Gold < checked(price * quantity) ? RpgError.NotEnoughGold
            : Room(wares, actor.Belongings!, offer.Item) < quantity ? RpgError.InventoryFull : null;
    }

    /// <summary>
    /// O mesmo para a venda a <paramref name="npc"/>. A ordem é fixa: equipado, vinculado ou essencial, se o mercador compra,
    /// quantidade, o que há na pilha, o que as missões em andamento reservam, teto de Ouro.
    /// </summary>
    public static RpgError? RefusalToSell(Commerce commerce, Lore lore, Combatant actor, string npc, Holding held, int quantity)
    {
        ArgumentNullException.ThrowIfNull(commerce);
        ArgumentNullException.ThrowIfNull(actor);
        ArgumentNullException.ThrowIfNull(held);
        var item = held.Instance.Item;
        return held.Place.Slot is not null ? RpgError.ItemIsEquipped
            : commerce.Locked.TryGetValue(item, out var reason) ? reason == LockReason.Bound ? RpgError.ItemBound : RpgError.QuestItem
            : commerce.PriceTo(npc, item) is not { } price ? RpgError.ItemNotAccepted
            : quantity is < 1 or > MaxQuantity ? RpgError.InvalidQuantity
            : quantity > held.Instance.Quantity ? RpgError.NotEnoughItems
            : quantity > Quests.Held(actor, item) - Reserved(lore, actor, item) ? RpgError.QuestItem
            : actor.Gold > Looting.MaxGold - checked(price * quantity) ? RpgError.GoldLimit : null;
    }

    /// <summary>O máximo que se compra de uma vez agora; 0 se nada.</summary>
    public static int MostToBuy(Wares wares, Combatant actor, Ware offer)
    {
        ArgumentNullException.ThrowIfNull(actor);
        ArgumentNullException.ThrowIfNull(offer);
        return offer.Buy is { } price
            ? (int)Math.Min(MaxQuantity, Math.Min(actor.Gold / price, Room(wares, actor.Belongings!, offer.Item))) : 0;
    }

    /// <summary>O máximo que se vende desta pilha de uma vez agora; 0 se nada.</summary>
    public static int MostToSell(Commerce commerce, Lore lore, Combatant actor, string npc, Holding held)
    {
        if (RefusalToSell(commerce, lore, actor, npc, held, 1) is not null)
        {
            return 0;
        }

        var item = held.Instance.Item;
        var free = Math.Min(held.Instance.Quantity, Quests.Held(actor, item) - Reserved(lore, actor, item));
        return (int)Math.Min(MaxQuantity, Math.Min(free, (Looting.MaxGold - actor.Gold) / commerce.PriceTo(npc, item)!.Value));
    }

    /// <summary>
    /// Negocia de uma vez: o personagem devolvido já tem o Ouro, os itens e o número da negociação novos. Qualquer recusa lança antes
    /// de haver um personagem novo. Quem chama já conferiu a conversa e a distância.
    /// </summary>
    internal static Combatant Deal(SpatialRules rules, Combatant actor, Npc npc, Trade trade, long tick, List<RpgEvent> events, string path)
    {
        var (commerce, wares, journal) = (rules.Commerce!, rules.Combat.Wares!, actor.Journal!);
        if (trade.Request != checked(journal.Trades + 1))
        {
            throw Fail(RpgError.StaleRequest, $"{path}/request");
        }

        var inventory = actor.Belongings!;
        if (trade is BuyItem buy)
        {
            // De outro mercador, inexistente ou que ele não vende: para quem pede, dá no mesmo.
            if (commerce.OfferById.GetValueOrDefault(buy.OfferId) is not { Buy: { } cost } offer || offer.Npc != npc.Id)
            {
                throw Fail(RpgError.UnknownOffer, $"{path}/offer");
            }

            Check(RefusalToBuy(wares, actor, offer, buy.Quantity), "offer");
            var limit = wares.Types[offer.Item].Stack;
            for (var left = buy.Quantity; left > 0; left -= Math.Min(left, limit))
            {
                inventory = Looting.Fit(wares, inventory, actor.Id, offer.Item, Math.Min(left, limit)) ?? throw Fail(RpgError.InventoryFull, path);
            }

            var total = checked(cost * buy.Quantity);
            actor = Settled(actor.Gold - total);
            events.Add(new ItemBought(tick, actor.Id, npc.Id, offer.Id, offer.Item, buy.Quantity, cost, total, actor.Gold));
            return actor;
        }

        var sell = (SellItem)trade;
        var held = inventory.Find(sell.Uid) ?? throw Fail(RpgError.ItemNotInInventory, $"{path}/uid");
        Check(RefusalToSell(commerce, rules.Lore!, actor, npc.Id, held, sell.Quantity), "uid");
        var item = held.Instance;
        inventory = inventory.Change([held], item.Quantity == sell.Quantity ? [] : [held with { Instance = item with { Quantity = item.Quantity - sell.Quantity } }]);
        var price = commerce.PriceTo(npc.Id, item.Item)!.Value;
        var earned = checked(price * sell.Quantity);
        actor = Settled(checked(actor.Gold + earned));
        events.Add(new ItemSold(tick, actor.Id, npc.Id, item.Uid, item.Item, sell.Quantity, price, earned, actor.Gold));
        return actor;

        Combatant Settled(long gold) => actor with { Gold = gold, Belongings = inventory, Journal = journal with { Trades = checked(journal.Trades + 1) } };

        void Check(RpgError? error, string subject)
        {
            if (error is { } refused)
            {
                throw Fail(refused, $"{path}/{(refused is RpgError.InvalidQuantity or RpgError.NotEnoughItems ? "quantity" : subject)}");
            }
        }
    }

    /// <summary>Quantas unidades do item ainda cabem: o que falta nas pilhas dele e os espaços vazios.</summary>
    private static long Room(Wares wares, Inventory inventory, string item)
    {
        long limit = wares.Types[item].Stack;
        var stored = inventory.Holdings.Where(h => h.Place.Slot is null).ToList();
        return ((inventory.Capacity - stored.Count) * limit) + stored.Where(h => h.Instance.Item == item).Sum(h => limit - h.Instance.Quantity);
    }

    private static RpgViolation Fail(RpgError error, string path) => new(error, path);
}
