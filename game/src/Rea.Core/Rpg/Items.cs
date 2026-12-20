namespace Rea.Core.Rpg;

// LOTE-048-A (EXPERIMENTAL, somente dados sintéticos): itens do contrato 0.8.0. Cinco coisas separadas: a definição (ItemType,
// no catálogo), a instância individual (ItemInstance), a propriedade (a entidade que tem o Inventory), a localização (ItemPlace)
// e a representação visual (só o identificador ItemType.Visual, que nenhuma regra lê). Um item novo é só configuração.

public enum ItemCategory
{
    Weapon,
    Armor,
    Accessory,
    Consumable,
    Material,
}

/// <summary>Um lugar de equipamento, por configuração: recebe os itens cujo <see cref="ItemType.Fits"/> é <see cref="Accepts"/>.</summary>
public sealed record ItemSlot(string Id, string Name, string Accepts);

/// <summary>
/// Definição de um item. <see cref="Fits"/>: tipo de lugar em que se equipa, ou nulo. <see cref="Stack"/>: quantos cabem num
/// espaço. <see cref="Bonus"/>: ataque, defesa e atributos enquanto equipado. <see cref="Effects"/>: o que faz ao ser consumido.
/// <see cref="Attack"/>: perfil de ataque que uma arma poderá usar; é validado, mas nenhuma regra o lê ainda.
/// </summary>
public sealed record ItemType(string Id, string Name, string Description, ItemCategory Category, string Subcategory, long Level, string? Fits, int Stack,
    ItemEffects Bonus, IReadOnlyList<EffectSpec> Effects, string? Attack, string Visual)
{
    public bool Wearable => Category is ItemCategory.Weapon or ItemCategory.Armor or ItemCategory.Accessory;
}

/// <summary>Catálogo versionado, como o cenário o declara. <see cref="Interval"/>: ticks entre dois usos ou trocas de equipamento.</summary>
public sealed record ItemCatalog(string Id, string Version, int Interval, IReadOnlyList<ItemSlot> Slots, IReadOnlyList<ItemType> Entries);

/// <summary>O catálogo já validado, por id.</summary>
public sealed class Wares(int interval, IReadOnlyDictionary<string, ItemSlot> slots, IReadOnlyDictionary<string, ItemType> types)
{
    public int Interval { get; } = interval;

    public IReadOnlyDictionary<string, ItemSlot> Slots { get; } = slots;

    public IReadOnlyDictionary<string, ItemType> Types { get; } = types;
}

/// <summary>
/// Um item existente (ou uma pilha). <see cref="Uid"/> é <c>entidade:número</c>, de quem o criou, e nunca é reaproveitado. O estado
/// individual futuro (raridade, refinamento, durabilidade) entra aqui, e quem decide se duas pilhas se juntam é
/// <see cref="StacksWith"/>.
/// </summary>
public sealed record ItemInstance(string Uid, string Item, int Quantity)
{
    public bool StacksWith(ItemInstance other)
    {
        ArgumentNullException.ThrowIfNull(other);
        return Item == other.Item;
    }
}

/// <summary>Onde o item está: num espaço do inventário (<see cref="Slot"/> nulo) ou equipado num lugar (<see cref="Space"/> −1).</summary>
public sealed record ItemPlace(string? Slot, int Space)
{
    public static ItemPlace Bag(int space) => new(null, space);

    public static ItemPlace On(string slot) => new(slot, -1);
}

public sealed record Holding(ItemInstance Instance, ItemPlace Place);

/// <summary>
/// Tudo o que uma entidade possui, guardado e equipado, sempre na mesma ordem (espaços, depois lugares por id).
/// <see cref="Minted"/>: último número usado nos <c>Uid</c> desta entidade. <see cref="ReadyAt"/>: tick do próximo uso ou troca.
/// </summary>
public sealed record Inventory(int Capacity, long Minted, long ReadyAt, IReadOnlyList<Holding> Holdings)
{
    public Holding? Find(string uid) => Holdings.FirstOrDefault(h => h.Instance.Uid == uid);

    public Holding? At(ItemPlace place) => Holdings.FirstOrDefault(h => h.Place == place);

    /// <summary>O primeiro espaço vazio, ou −1.</summary>
    public int FirstFree()
    {
        var taken = Holdings.Where(h => h.Place.Slot is null).Select(h => h.Place.Space).ToHashSet();
        for (var space = 0; space < Capacity; space++)
        {
            if (!taken.Contains(space))
            {
                return space;
            }
        }

        return -1;
    }

    /// <summary>Tira <paramref name="old"/> e põe <paramref name="now"/>, de uma vez e na ordem canônica.</summary>
    public Inventory Change(IReadOnlyList<Holding> old, IReadOnlyList<Holding> now) => this with
    {
        Holdings = [.. Holdings.Except(old).Concat(now).OrderBy(h => h.Place.Slot is not null).ThenBy(h => h.Place.Space).ThenBy(h => h.Place.Slot, StringComparer.Ordinal)],
    };

    /// <summary>Cria uma instância nova, com o próximo número desta entidade.</summary>
    public (Inventory Inventory, ItemInstance Created) Mint(string owner, string item, int quantity)
    {
        var next = checked(Minted + 1);
        return (this with { Minted = next }, new ItemInstance($"{owner}:{next}", item, quantity));
    }
}

/// <summary>O inventário inicial de uma entidade, como o cenário o declara: cada pilha ocupa o espaço seguinte.</summary>
public sealed record InventorySpec(int Capacity, IReadOnlyList<(string Item, int Quantity)> Items);

/// <summary>Um comando sobre os itens de quem o dá. Recusado, nada muda.</summary>
public abstract record ItemCommand(string EntityId) : RpgCommand(EntityId);

public sealed record EquipItem(string EntityId, string Uid, string SlotId) : ItemCommand(EntityId);

public sealed record UnequipItem(string EntityId, string SlotId) : ItemCommand(EntityId);

public sealed record ConsumeItem(string EntityId, string Uid) : ItemCommand(EntityId);

/// <summary>Leva a pilha a outro espaço: vazio, move; com item igual, junta até o limite; com outro, troca.</summary>
public sealed record MoveItem(string EntityId, string Uid, int Space) : ItemCommand(EntityId);

/// <summary>Separa <see cref="Quantity"/> unidades numa pilha nova, num espaço vazio.</summary>
public sealed record SplitItem(string EntityId, string Uid, int Quantity, int Space) : ItemCommand(EntityId);

public sealed record ItemEquipped(long Tick, string EntityId, string Uid, string ItemId, string SlotId) : RpgEvent(Tick, EntityId);

public sealed record ItemUnequipped(long Tick, string EntityId, string Uid, string ItemId, string SlotId, int Space) : RpgEvent(Tick, EntityId);

/// <summary>Uma unidade foi consumida. <see cref="Quantity"/>: quantas restam na pilha; vida e energia já com os efeitos.</summary>
public sealed record ItemUsed(long Tick, string EntityId, string Uid, string ItemId, int Quantity, long Health, long Energy) : RpgEvent(Tick, EntityId);

public sealed record ItemMoved(long Tick, string EntityId, string Uid, string ItemId, int Space) : RpgEvent(Tick, EntityId);

/// <summary><see cref="Quantity"/> unidades passaram de <see cref="Uid"/> para <see cref="Into"/>.</summary>
public sealed record ItemMerged(long Tick, string EntityId, string Uid, string ItemId, string Into, int Quantity) : RpgEvent(Tick, EntityId);

/// <summary>A pilha nova <see cref="Uid"/> saiu de <see cref="From"/>.</summary>
public sealed record ItemDivided(long Tick, string EntityId, string Uid, string ItemId, string From, int Quantity, int Space) : RpgEvent(Tick, EntityId);
