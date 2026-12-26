using Rea.Core.Rpg;

namespace Rea.Core.Spatial;

// LOTE052 (EXPERIMENTAL, somente dados sintéticos): aprender habilidades com um NPC instrutor, no contrato 0.14.0. A oferta é
// configuração: quem ensina, o quê, com que requisitos (as mesmas condições dos diálogos) e por quanto Ouro e quais itens. O Core
// decide tudo numa operação só: ou cobra o preço inteiro e ensina, ou recusa e nada muda. Nenhum preço ou nível daqui é do PW.
//
// Há dois caminhos para aprender, o pedido direto (learn) e a consequência de uma opção de diálogo, e uma regra só: Teach. Os dois
// exigem a conversa aberta com o instrutor daquela oferta e estar perto dele.

/// <summary>
/// O que um instrutor ensina. <see cref="When"/>: requisitos, todos obrigatórios. <see cref="Gold"/> e <see cref="Items"/>: o preço,
/// cobrado inteiro ao aprender; os itens saem das pilhas guardadas, nunca do que está equipado.
/// </summary>
public sealed record Offer(string Id, string Npc, string Ability, IReadOnlyList<Condition> When, long Gold, IReadOnlyList<(string Item, int Quantity)> Items);

/// <summary>O bloco <c>trainer</c> do 0.14.0.</summary>
public sealed record TrainerSpec(string Id, string Version, IReadOnlyList<Offer> Offers);

/// <summary>O bloco <c>trainer</c> já validado, com índice.</summary>
public sealed class Training(IReadOnlyList<Offer> offers)
{
    public IReadOnlyList<Offer> Offers { get; } = offers;

    public IReadOnlyDictionary<string, Offer> OfferById { get; } = offers.ToDictionary(o => o.Id, StringComparer.Ordinal);
}

/// <summary>Aprender uma oferta do instrutor com quem se conversa. Recusado, nada muda.</summary>
public sealed record Learn(string EntityId, string OfferId) : LoreCommand(EntityId);

/// <summary>A habilidade foi aprendida. <see cref="Gold"/> e <see cref="Taken"/>: o que foi cobrado; <see cref="Balance"/>: o saldo que ficou.</summary>
public sealed record AbilityLearned(long Tick, string EntityId, string NpcId, string OfferId, string AbilityId, long Gold, IReadOnlyList<(string Item, int Quantity)> Taken,
    long Balance) : RpgEvent(Tick, EntityId);

/// <summary>Regras dos instrutores. Só o Core decide.</summary>
public static class Trainers
{
    public const int MaxOffers = 64;
    public const int MaxItems = 4;

    internal static Training Load(SpatialScenario scenario, Lore lore, Repertoire repertoire, Wares wares)
    {
        var offers = scenario.Trainer!.Offers;
        var ids = new HashSet<string>(StringComparer.Ordinal);
        if (offers.Count is < 1 or > MaxOffers)
        {
            throw Fail(RpgError.InvalidDefinition, "/trainer/offers");
        }

        for (var index = 0; index < offers.Count; index++)
        {
            var (offer, path) = (offers[index], $"/trainer/offers/{index}");
            if (!ids.Add(offer.Id))
            {
                throw Fail(RpgError.InvalidDefinition, $"{path}/id");
            }

            if (!lore.NpcById.TryGetValue(offer.Npc, out var npc))
            {
                throw Fail(RpgError.UnknownNpc, $"{path}/npc");
            }

            if (!npc.Spec.Roles.Contains(NpcRole.Trainer))
            {
                throw Fail(RpgError.InvalidDefinition, $"{path}/npc");
            }

            if (!repertoire.Abilities.TryGetValue(offer.Ability, out var ability))
            {
                throw Fail(RpgError.UnknownAbility, $"{path}/ability");
            }

            // Quem não precisa aprender já usa: vendê-la seria cobrar por nada.
            if (!ability.Learned)
            {
                throw Fail(RpgError.InvalidDefinition, $"{path}/ability");
            }

            if (offer.When.Count > Quests.MaxConditions)
            {
                throw Fail(RpgError.InvalidDefinition, $"{path}/when");
            }

            for (var c = 0; c < offer.When.Count; c++)
            {
                if (!Quests.Valid(offer.When[c], lore.QuestById, wares))
                {
                    throw Fail(RpgError.InvalidDefinition, $"{path}/when/{c}");
                }
            }

            if (offer.Gold is < 0 or > Looting.MaxGoldDrop)
            {
                throw Fail(RpgError.InvalidDefinition, $"{path}/gold");
            }

            if (offer.Items.Count > MaxItems || offer.Items.Select(i => i.Item).Distinct(StringComparer.Ordinal).Count() != offer.Items.Count)
            {
                throw Fail(RpgError.InvalidDefinition, $"{path}/items");
            }

            for (var k = 0; k < offer.Items.Count; k++)
            {
                var (item, quantity) = offer.Items[k];
                if (!wares.Types.ContainsKey(item))
                {
                    throw Fail(RpgError.UnknownItem, $"{path}/items/{k}/item");
                }

                if (quantity is < 1 or > Quests.MaxCount)
                {
                    throw Fail(RpgError.InvalidQuantity, $"{path}/items/{k}/quantity");
                }
            }
        }

        return new Training(offers);
    }

    /// <summary>
    /// Por que este personagem não aprende a oferta agora, sem olhar a conversa nem a distância; nulo se nada impede. É a mesma
    /// conferência no pedido e no que a tela mostra. A ordem é fixa: já sabe, requisitos, limite, Ouro, itens.
    /// </summary>
    public static RpgError? Refusal(Lore lore, Combatant actor, Offer offer)
    {
        ArgumentNullException.ThrowIfNull(actor);
        ArgumentNullException.ThrowIfNull(offer);
        var known = actor.Abilities ?? [];
        return known.Contains(offer.Ability, StringComparer.Ordinal) ? RpgError.AlreadyLearned
            : offer.When.FirstOrDefault(c => !Quests.Holds(lore, actor, c)) is { } unmet
                ? unmet.Kind == ConditionKind.Level ? RpgError.LevelTooLow : RpgError.ConditionNotMet
            : known.Count >= Abilities.MaxLearned ? RpgError.AbilityLimit
            : actor.Gold < offer.Gold ? RpgError.NotEnoughGold
            : offer.Items.Any(i => Quests.Held(actor, i.Item) < i.Quantity) ? RpgError.NotEnoughItems : null;
    }

    /// <summary>
    /// Cobra e ensina, de uma vez: o personagem devolvido já pagou tudo e já sabe a habilidade. Qualquer recusa lança antes de haver
    /// um personagem novo, e o recebido continua valendo inteiro. Quem chama já conferiu a conversa e a distância.
    /// </summary>
    internal static Combatant Teach(SpatialRules rules, Combatant actor, Npc npc, string id, long tick, List<RpgEvent> events, string path)
    {
        if (rules.Training?.OfferById.GetValueOrDefault(id) is not { } offer || offer.Npc != npc.Id)
        {
            throw Fail(RpgError.UnknownOffer, path); // de outro instrutor ou inexistente: para quem pede, dá no mesmo
        }

        if (Refusal(rules.Lore!, actor, offer) is { } error)
        {
            throw Fail(error, path);
        }

        var inventory = actor.Belongings!;
        foreach (var (item, quantity) in offer.Items)
        {
            inventory = Quests.Take(inventory, item, quantity);
        }

        actor = actor with { Gold = actor.Gold - offer.Gold, Belongings = inventory, Abilities = [.. actor.Abilities!, offer.Ability] };
        events.Add(new AbilityLearned(tick, actor.Id, npc.Id, offer.Id, offer.Ability, offer.Gold, offer.Items, actor.Gold));
        return actor;
    }

    private static RpgViolation Fail(RpgError error, string path) => new(error, path);
}
