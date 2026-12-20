using System.Numerics;
using Rea.Core.Rpg;

namespace Rea.Core.Spatial;

/// <summary>
/// Regras dos itens (LOTE-048-A, EXPERIMENTAL, só no 0.8.0). Cada comando confere tudo e devolve um estado novo; recusado, lança e
/// o estado recebido continua valendo inteiro. Os bônus não são guardados: <see cref="Battle.Derive"/> os soma do que está equipado.
/// </summary>
public static class Belongings
{
    public const int MaxTypes = 256;
    public const int MaxSlots = 16;
    public const int MaxStack = 9999;
    public const int MaxCapacity = 100;
    public const int MaxEffects = Abilities.MaxEffects;
    public const int MaxInterval = Field.MaxRecovery;

    /// <summary>O que depende de mais de um campo: cada categoria só tem o que faz sentido para ela.</summary>
    public static bool Valid(ItemType t)
    {
        ArgumentNullException.ThrowIfNull(t);
        var b = t.Bonus;
        return t.Level >= 1 && t.Stack is >= 1 and <= MaxStack && t.Effects.Count <= MaxEffects && t.Effects.All(Valid)
            && b is { Attack: >= 0, Defense: >= 0, Strength: >= 0, Vitality: >= 0, Agility: >= 0, Intellect: >= 0, Health: 0, Energy: 0 }
            && t.Wearable == (t.Fits is not null) && (t.Wearable ? t.Stack == 1 : b == ItemEffects.None)
            && (t.Category == ItemCategory.Consumable) == (t.Effects.Count > 0)
            && (t.Attack is null || t.Category == ItemCategory.Weapon);
    }

    /// <summary>Os componentes benéficos do 047-B, e a restauração fixa de vida ou energia.</summary>
    private static bool Valid(EffectSpec e) => e.Kind switch
    {
        EffectKind.Heal or EffectKind.Buff => Abilities.Valid(e),
        EffectKind.Health or EffectKind.Energy => e.Power is >= 1 and <= Battle.MaxPower && e == new EffectSpec(e.Kind, e.Power),
        _ => false,
    };

    /// <summary>Valida o catálogo e os inventários iniciais, e escreve estes nos <paramref name="combatants"/>.</summary>
    internal static Wares Load(SpatialScenario scenario, Combatant[] combatants, Armory armory, Repertoire repertoire)
    {
        var (catalog, stored) = (scenario.Items!, scenario.Stored);
        if (stored is null || stored.Count != scenario.Combat.Entities.Count)
        {
            throw new ArgumentException("items need one inventory per entity", nameof(scenario));
        }

        if (catalog.Interval is < 0 or > MaxInterval)
        {
            throw Fail(RpgError.InvalidDefinition, "/items/interval");
        }

        var slots = new Dictionary<string, ItemSlot>(StringComparer.Ordinal);
        for (var index = 0; index < catalog.Slots.Count; index++)
        {
            if (index >= MaxSlots || !slots.TryAdd(catalog.Slots[index].Id, catalog.Slots[index]))
            {
                throw Fail(RpgError.InvalidDefinition, $"/items/slots/{index}");
            }
        }

        var types = new Dictionary<string, ItemType>(StringComparer.Ordinal);
        for (var index = 0; index < catalog.Entries.Count; index++)
        {
            var (type, path) = (catalog.Entries[index], $"/items/entries/{index}");
            // Um efeito é identificado pela habilidade ou pelo item de que veio: os dois catálogos não repetem ids.
            if (index >= MaxTypes || !Valid(type) || repertoire.Abilities.ContainsKey(type.Id) || (type.Fits is { } fits && slots.Values.All(s => s.Accepts != fits)))
            {
                throw Fail(RpgError.InvalidDefinition, path);
            }

            if (type.Attack is { } attack && !armory.Profiles.ContainsKey(attack))
            {
                throw Fail(RpgError.UnknownAttack, $"{path}/attack");
            }

            if (!types.TryAdd(type.Id, type))
            {
                throw Fail(RpgError.DuplicateItem, $"{path}/id");
            }
        }

        for (var index = 0; index < stored.Count; index++)
        {
            var (spec, path) = (stored[index], $"/entities/{index}/inventory");
            if (spec.Capacity is < 0 or > MaxCapacity)
            {
                throw Fail(RpgError.InvalidDefinition, $"{path}/capacity");
            }

            var id = scenario.Combat.Entities[index].Id;
            var at = Array.FindIndex(combatants, c => c.Id == id);
            var inventory = new Inventory(spec.Capacity, 0, 0, []);
            for (var k = 0; k < spec.Items.Count; k++)
            {
                var (item, quantity) = spec.Items[k];
                if (!types.TryGetValue(item, out var type))
                {
                    throw Fail(RpgError.UnknownItem, $"{path}/items/{k}");
                }

                if (quantity < 1 || quantity > type.Stack)
                {
                    throw Fail(RpgError.InvalidQuantity, $"{path}/items/{k}/quantity");
                }

                inventory = Store(inventory, id, item, quantity) ?? throw Fail(RpgError.InventoryFull, $"{path}/items/{k}");
            }

            combatants[at] = combatants[at] with { Belongings = inventory };
        }

        return new Wares(catalog.Interval, slots, types);
    }

    /// <summary>Uma pilha nova no primeiro espaço vazio; nulo se não há.</summary>
    public static Inventory? Store(Inventory inventory, string owner, string item, int quantity)
    {
        ArgumentNullException.ThrowIfNull(inventory);
        var space = inventory.FirstFree();
        if (space < 0)
        {
            return null;
        }

        var (minted, created) = inventory.Mint(owner, item, quantity);
        return minted.Change([], [new Holding(created, ItemPlace.Bag(space))]);
    }

    internal static (SpatialState State, List<RpgEvent> Events) Apply(SpatialRules rules, SpatialState state, int at, ItemCommand command, string path)
    {
        var wares = rules.Combat.Wares!;
        var (actor, now) = (state.Combatants[at], state.Tick);
        var inventory = actor.Belongings!;
        if (command is MoveItem or SplitItem)
        {
            // Arrumar o inventário não custa tempo nem depende do combate.
            var (arranged, done) = command is MoveItem move ? Move(wares, actor, inventory, move, now + 1, path) : Split(actor, inventory, (SplitItem)command, now + 1, path);
            return (With(state, at, actor with { Belongings = arranged }), done);
        }

        // Usar e trocar esperam o próprio intervalo, e não acontecem no meio da preparação de um golpe ou habilidade.
        if (now < inventory.ReadyAt || state.Fighters![at].Stage == Stage.Windup)
        {
            throw Fail(RpgError.NotReady, path);
        }

        inventory = inventory with { ReadyAt = checked(now + wares.Interval) };
        switch (command)
        {
            case EquipItem equip:
            {
                var (dressed, events) = Equip(wares, actor, inventory, equip, now + 1, path);
                return (With(state, at, Settle(rules.Combat, actor with { Belongings = dressed }, path)), events);
            }

            case UnequipItem unequip:
            {
                var (undressed, taken) = Unequip(wares, actor, inventory, unequip, now + 1, path);
                return (With(state, at, Settle(rules.Combat, actor with { Belongings = undressed }, path)), new List<RpgEvent> { taken });
            }

            case ConsumeItem consume:
                return Consume(rules, state, at, inventory, consume, path);
            default:
                throw new ArgumentException($"unsupported item command {command.GetType().Name}", nameof(command));
        }
    }

    private static Holding Stored(Inventory inventory, string uid, string path) =>
        inventory.Find(uid) is { Place.Slot: null } held ? held : throw Fail(RpgError.ItemNotInInventory, $"{path}/uid");

    private static ItemPlace Space(Inventory inventory, int space, string path) =>
        space >= 0 && space < inventory.Capacity ? ItemPlace.Bag(space) : throw Fail(RpgError.InvalidSpace, $"{path}/space");

    private static (Inventory, List<RpgEvent>) Move(Wares wares, Combatant actor, Inventory inventory, MoveItem move, long tick, string path)
    {
        var held = Stored(inventory, move.Uid, path);
        var (place, item) = (Space(inventory, move.Space, path), held.Instance);
        if (place == held.Place)
        {
            throw Fail(RpgError.InvalidSpace, $"{path}/space");
        }

        var there = inventory.At(place);
        var limit = wares.Types[item.Item].Stack;
        if (there is null || limit == 1 || !item.StacksWith(there.Instance))
        {
            var (old, now) = (new List<Holding> { held }, new List<Holding> { held with { Place = place } });
            var events = new List<RpgEvent> { new ItemMoved(tick, actor.Id, item.Uid, item.Item, move.Space) };
            if (there is not null)
            {
                // Ocupado por outro item, que vem para o espaço deste.
                old.Add(there);
                now.Add(there with { Place = held.Place });
                events.Add(new ItemMoved(tick, actor.Id, there.Instance.Uid, there.Instance.Item, held.Place.Space));
            }

            return (inventory.Change(old, now), events);
        }

        var moved = Math.Min(item.Quantity, limit - there.Instance.Quantity);
        if (moved == 0)
        {
            throw Fail(RpgError.StackFull, $"{path}/space");
        }

        var grown = there with { Instance = there.Instance with { Quantity = there.Instance.Quantity + moved } };
        return (inventory.Change([held, there], [grown, .. Less(held, moved)]), new List<RpgEvent> { new ItemMerged(tick, actor.Id, item.Uid, item.Item, there.Instance.Uid, moved) });
    }

    private static (Inventory, List<RpgEvent>) Split(Combatant actor, Inventory inventory, SplitItem split, long tick, string path)
    {
        var held = Stored(inventory, split.Uid, path);
        if (split.Quantity < 1 || split.Quantity >= held.Instance.Quantity)
        {
            throw Fail(RpgError.InvalidQuantity, $"{path}/quantity");
        }

        var place = Space(inventory, split.Space, path);
        if (inventory.At(place) is not null)
        {
            throw Fail(RpgError.SpaceOccupied, $"{path}/space");
        }

        var (minted, created) = inventory.Mint(actor.Id, held.Instance.Item, split.Quantity);
        return (minted.Change([held], [.. Less(held, split.Quantity), new Holding(created, place)]),
            new List<RpgEvent> { new ItemDivided(tick, actor.Id, created.Uid, created.Item, held.Instance.Uid, split.Quantity, split.Space) });
    }

    /// <summary>
    /// O item substituído vai para o espaço que o novo deixou: equipamento não empilha, então esse espaço sempre fica livre e a
    /// troca nunca perde um item, nem com o inventário cheio.
    /// </summary>
    private static (Inventory, List<RpgEvent>) Equip(Wares wares, Combatant actor, Inventory inventory, EquipItem equip, long tick, string path)
    {
        var held = Stored(inventory, equip.Uid, path);
        var (item, type) = (held.Instance, wares.Types[held.Instance.Item]);
        if (type.Fits is null || !wares.Slots.TryGetValue(equip.SlotId, out var slot) || slot.Accepts != type.Fits)
        {
            throw Fail(RpgError.WrongSlot, $"{path}/slot");
        }

        if (actor.Level < type.Level)
        {
            throw Fail(RpgError.LevelTooLow, $"{path}/uid");
        }

        var (place, events) = (ItemPlace.On(slot.Id), new List<RpgEvent>());
        var (old, now) = (new List<Holding> { held }, new List<Holding> { held with { Place = place } });
        if (inventory.At(place) is { } worn)
        {
            old.Add(worn);
            now.Add(worn with { Place = held.Place });
            events.Add(new ItemUnequipped(tick, actor.Id, worn.Instance.Uid, worn.Instance.Item, slot.Id, held.Place.Space));
        }

        events.Add(new ItemEquipped(tick, actor.Id, item.Uid, item.Item, slot.Id));
        return (inventory.Change(old, now), events);
    }

    private static (Inventory, RpgEvent) Unequip(Wares wares, Combatant actor, Inventory inventory, UnequipItem unequip, long tick, string path)
    {
        if (!wares.Slots.ContainsKey(unequip.SlotId))
        {
            throw Fail(RpgError.WrongSlot, $"{path}/slot");
        }

        var worn = inventory.At(ItemPlace.On(unequip.SlotId)) ?? throw Fail(RpgError.SlotEmpty, $"{path}/slot");
        var space = inventory.FirstFree();
        return space < 0
            ? throw Fail(RpgError.InventoryFull, path)
            : (inventory.Change([worn], [worn with { Place = ItemPlace.Bag(space) }]),
                new ItemUnequipped(tick, actor.Id, worn.Instance.Uid, worn.Instance.Item, unequip.SlotId, space));
    }

    /// <summary>
    /// Aplica os efeitos em quem usa e só então tira uma unidade. Se nada mudaria (vida e energia já cheias), recusa e o item fica.
    /// </summary>
    private static (SpatialState, List<RpgEvent>) Consume(SpatialRules rules, SpatialState state, int at, Inventory inventory, ConsumeItem consume, string path)
    {
        var held = Stored(inventory, consume.Uid, path);
        var (item, type, before) = (held.Instance, rules.Combat.Wares!.Types[held.Instance.Item], state.Combatants[at]);
        if (type.Category != ItemCategory.Consumable)
        {
            throw Fail(RpgError.NotConsumable, $"{path}/uid");
        }

        if (before.Level < type.Level)
        {
            throw Fail(RpgError.LevelTooLow, $"{path}/uid");
        }

        var events = new List<RpgEvent>();
        for (var index = 0; index < type.Effects.Count; index++)
        {
            var effect = type.Effects[index];
            state = effect.Kind switch
            {
                EffectKind.Heal => Combat.Act(rules, state, new Restore(before.Id, before.Id, item.Item, effect.Power), events),
                EffectKind.Buff => Abilities.Afflict(rules, state, at, at, item.Item, index, effect, events),
                _ => Refill(rules.Combat, state, at, item.Item, effect, events, path),
            };
        }

        var after = state.Combatants[at];
        if (after.Health == before.Health && after.Energy == before.Energy && !type.Effects.Any(e => e.Lasting))
        {
            throw Fail(RpgError.NoEffect, $"{path}/uid");
        }

        events.Insert(0, new ItemUsed(state.Tick + 1, before.Id, item.Uid, item.Item, item.Quantity - 1, after.Health, after.Energy));
        return (With(state, at, after with { Belongings = inventory.Change([held], [.. Less(held, 1)]) }), events);
    }

    private static SpatialState Refill(Rules rules, SpatialState state, int at, string item, EffectSpec effect, List<RpgEvent> events, string path)
    {
        var actor = state.Combatants[at];
        var derived = Battle.Derive(rules, actor, path);
        if (effect.Kind == EffectKind.Energy)
        {
            return With(state, at, actor with { Energy = (long)BigInteger.Min(derived.MaxEnergy, (BigInteger)actor.Energy + effect.Power) });
        }

        var health = (long)BigInteger.Min(derived.MaxHealth, (BigInteger)actor.Health + effect.Power);
        events.Add(new Healed(state.Tick + 1, actor.Id, item, effect.Power, health));
        return With(state, at, actor with { Health = health });
    }

    /// <summary>A pilha com menos <paramref name="taken"/> unidades, ou nada se acabou.</summary>
    private static IEnumerable<Holding> Less(Holding held, int taken) =>
        held.Instance.Quantity > taken ? [held with { Instance = held.Instance with { Quantity = held.Instance.Quantity - taken } }] : [];

    /// <summary>
    /// A regra dos máximos, a mesma do B2 e aplicada uma vez só, com o conjunto final: máximo maior não cura nem dá energia;
    /// menor, reduz o que passar dele.
    /// </summary>
    private static Combatant Settle(Rules rules, Combatant actor, string path)
    {
        var derived = Battle.Derive(rules, actor, path);
        return actor with { Health = Math.Min(actor.Health, derived.MaxHealth), Energy = Math.Min(actor.Energy, derived.MaxEnergy) };
    }

    private static SpatialState With(SpatialState state, int at, Combatant combatant) =>
        state with { Combatants = Combat.With(state.Combatants, at, combatant) };

    private static RpgViolation Fail(RpgError error, string path) => new(error, path);
}
