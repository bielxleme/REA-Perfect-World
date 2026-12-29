using System.Buffers;
using System.Globalization;
using System.Numerics;
using System.Security.Cryptography;
using System.Text.Json;
using Rea.Core.Rpg;
using Rea.Core.Spatial;

namespace Rea.Contracts;

/// <summary>
/// Escrita canônica de <c>contracts/result-0.2.schema.json</c>: sem espaços, ordem fixa, inteiros de
/// precisão arbitrária (nível, XP, recompensa, estado do PRNG) como texto decimal.
/// </summary>
public static class ResultCodecV2
{
    public const string Version = "0.2.0";

    public static (bool Accepted, byte[] Document) Execute(ReadOnlyMemory<byte> scenario)
    {
        try
        {
            var parsed = ScenarioCodecV2.Parse(scenario);
            var (rules, state) = Battle.Start(parsed);
            var events = new List<RpgEvent>(parsed.Commands.Count);
            for (var index = 0; index < parsed.Commands.Count; index++)
            {
                (state, var produced) = Battle.Step(rules, state, parsed.Commands[index], index);
                events.AddRange(produced);
            }

            return (true, Ok(rules, state, events));
        }
        catch (ContractViolation violation)
        {
            return (false, Rejected(violation.Code, violation.Path));
        }
        catch (RpgViolation violation)
        {
            return (false, Rejected(Code(violation.Error), violation.Path));
        }
    }

    public static byte[] Ok(Rules rules, BattleState state, IReadOnlyList<RpgEvent> events)
    {
        ArgumentNullException.ThrowIfNull(rules);
        ArgumentNullException.ThrowIfNull(state);
        ArgumentNullException.ThrowIfNull(events);
        var hash = Convert.ToHexStringLower(SHA256.HashData(Write(writer =>
        {
            writer.WriteStartObject();
            Body(writer, rules, state, events);
            writer.WriteEndObject();
        })));

        return Write(writer =>
        {
            Header(writer, "ok");
            Body(writer, rules, state, events);
            writer.WriteString("sha256", hash);
            writer.WriteEndObject();
        });
    }

    public static byte[] Rejected(string code, string path) => Rejected(code, path, Version);

    internal static byte[] Rejected(string code, string path, string version) => Write(writer =>
    {
        Header(writer, "rejected", version);
        writer.WriteStartObject("error");
        writer.WriteString("code", code);
        writer.WriteString("path", path);
        writer.WriteEndObject();
        writer.WriteEndObject();
    });

    /// <summary>Nomes estáveis no contrato; os nove primeiros são os mesmos da 0.1.0.</summary>
    public static string Code(RpgError error) => error switch
    {
        RpgError.InvalidSeed => "INVALID_SEED",
        RpgError.InvalidWorld => "INVALID_WORLD",
        RpgError.InvalidEntityCount => "INVALID_ENTITY_COUNT",
        RpgError.TooManyCommands => "TOO_MANY_COMMANDS",
        RpgError.DuplicateEntity => "DUPLICATE_ENTITY",
        RpgError.EntityOutOfBounds => "ENTITY_OUT_OF_BOUNDS",
        RpgError.UnknownEntity => "UNKNOWN_ENTITY",
        RpgError.InvalidStep => "INVALID_STEP",
        RpgError.MoveOutOfBounds => "MOVE_OUT_OF_BOUNDS",
        RpgError.UnknownFormulas => "UNKNOWN_FORMULAS",
        RpgError.DuplicateSkill => "DUPLICATE_SKILL",
        RpgError.DuplicateItem => "DUPLICATE_ITEM",
        RpgError.UnknownSkill => "UNKNOWN_SKILL",
        RpgError.UnknownItem => "UNKNOWN_ITEM",
        RpgError.InvalidDefinition => "INVALID_DEFINITION",
        RpgError.EntityDefeated => "ENTITY_DEFEATED",
        RpgError.NoTarget => "NO_TARGET",
        RpgError.InvalidTarget => "INVALID_TARGET",
        RpgError.OutOfRange => "OUT_OF_RANGE",
        RpgError.SkillNotKnown => "SKILL_NOT_KNOWN",
        RpgError.NotEnoughEnergy => "NOT_ENOUGH_ENERGY",
        RpgError.ItemNotInInventory => "ITEM_NOT_IN_INVENTORY",
        RpgError.WrongSlot => "WRONG_SLOT",
        RpgError.LevelTooLow => "LEVEL_TOO_LOW",
        RpgError.SlotEmpty => "SLOT_EMPTY",
        RpgError.InventoryFull => "INVENTORY_FULL",
        RpgError.NumericOverflow => "NUMERIC_OVERFLOW",
        RpgError.NotReady => "NOT_READY", // só no contrato 0.3.0
        RpgError.InvalidTick => "INVALID_TICK", // só no contrato 0.3.0
        RpgError.NotGrounded => "NOT_GROUNDED", // só no contrato 0.4.0
        RpgError.EntityOverlap => "ENTITY_OVERLAP", // só no contrato 0.4.0
        RpgError.UnknownAttack => "UNKNOWN_ATTACK", // só no contrato 0.6.0
        RpgError.AttackNotKnown => "ATTACK_NOT_KNOWN", // só no contrato 0.6.0
        RpgError.NoLineOfSight => "NO_LINE_OF_SIGHT", // só no contrato 0.6.0
        RpgError.UnknownAbility => "UNKNOWN_ABILITY", // só no contrato 0.7.0
        RpgError.AbilityNotKnown => "ABILITY_NOT_KNOWN", // só no contrato 0.7.0
        RpgError.OnCooldown => "ON_COOLDOWN", // só no contrato 0.7.0
        RpgError.InvalidQuantity => "INVALID_QUANTITY", // só no contrato 0.8.0, como os cinco seguintes
        RpgError.InvalidSpace => "INVALID_SPACE",
        RpgError.SpaceOccupied => "SPACE_OCCUPIED",
        RpgError.StackFull => "STACK_FULL",
        RpgError.NotConsumable => "NOT_CONSUMABLE",
        RpgError.NoEffect => "NO_EFFECT",
        RpgError.UnknownDrop => "UNKNOWN_DROP",
        RpgError.DropUnreachable => "DROP_UNREACHABLE",
        RpgError.NothingToCollect => "NOTHING_TO_COLLECT",
        RpgError.GoldLimit => "GOLD_LIMIT",
        RpgError.UnknownNpc => "UNKNOWN_NPC", // só no contrato 0.12.0, como os oito seguintes
        RpgError.NoConversation => "NO_CONVERSATION",
        RpgError.UnknownOption => "UNKNOWN_OPTION",
        RpgError.ConditionNotMet => "CONDITION_NOT_MET",
        RpgError.UnknownQuest => "UNKNOWN_QUEST",
        RpgError.QuestUnavailable => "QUEST_UNAVAILABLE",
        RpgError.QuestNotActive => "QUEST_NOT_ACTIVE",
        RpgError.QuestIncomplete => "QUEST_INCOMPLETE",
        RpgError.NoPendingReward => "NO_PENDING_REWARD",
        RpgError.UnknownOffer => "UNKNOWN_OFFER", // só no contrato 0.14.0, como os quatro seguintes
        RpgError.AlreadyLearned => "ALREADY_LEARNED",
        RpgError.AbilityLimit => "ABILITY_LIMIT",
        RpgError.NotEnoughGold => "NOT_ENOUGH_GOLD",
        RpgError.NotEnoughItems => "NOT_ENOUGH_ITEMS",
        RpgError.StaleRequest => "STALE_REQUEST", // só no contrato 0.15.0, como os quatro seguintes
        RpgError.ItemIsEquipped => "ITEM_IS_EQUIPPED",
        RpgError.ItemBound => "ITEM_BOUND",
        RpgError.QuestItem => "QUEST_ITEM",
        RpgError.ItemNotAccepted => "ITEM_NOT_ACCEPTED",
        RpgError.DestinationBlocked => "DESTINATION_BLOCKED", // só no contrato 0.16.0, como os dois seguintes
        RpgError.NoRoute => "NO_ROUTE",
        RpgError.NothingToResume => "NOTHING_TO_RESUME",
        RpgError.SearchExhausted => "SEARCH_EXHAUSTED", // só no contrato 0.17.0
        RpgError.UnknownRecipe => "UNKNOWN_RECIPE", // só no contrato 0.18.0
        _ => throw new ArgumentOutOfRangeException(nameof(error)),
    };

    internal static void Header(Utf8JsonWriter writer, string status, string version = Version)
    {
        writer.WriteStartObject();
        writer.WriteString("contract", ResultCodec.Contract);
        writer.WriteString("version", version);
        writer.WriteString("status", status);
    }

    private static void Body(Utf8JsonWriter writer, Rules rules, BattleState state, IReadOnlyList<RpgEvent> events)
    {
        writer.WriteNumber("tick", state.Tick);
        writer.WriteStartObject("rules");
        writer.WriteString("formulas", rules.Formulas.Id);
        writer.WriteString("version", rules.Formulas.Version);
        writer.WriteString("status", rules.Formulas.Status);
        writer.WriteEndObject();
        writer.WriteString("random", state.Random.ToString(CultureInfo.InvariantCulture));
        writer.WriteStartArray("entities");
        foreach (var combatant in state.Combatants)
        {
            Entity(writer, combatant, Battle.Derive(rules, combatant, "/entities"));
        }

        writer.WriteEndArray();
        writer.WriteStartArray("events");
        foreach (var item in events)
        {
            Event(writer, item);
        }

        writer.WriteEndArray();
    }

    /// <summary><paramref name="place"/> escreve a posição do espaço contínuo (0.3.0) no lugar das células.</summary>
    internal static void Entity(Utf8JsonWriter writer, Combatant c, Derived d, Action<Utf8JsonWriter>? place = null)
    {
        writer.WriteStartObject();
        writer.WriteString("id", c.Id);
        writer.WriteString("kind", c.Kind == Kind.Character ? "character" : "creature");
        if (place is null)
        {
            writer.WriteNumber("x", c.X);
            writer.WriteNumber("y", c.Y);
        }
        else
        {
            place(writer);
        }

        writer.WriteBoolean("alive", c.Alive);
        writer.WriteString("level", Text(c.Level));
        writer.WriteString("experience", Text(c.Experience));
        writer.WriteString("reward", Text(c.Reward));
        writer.WriteNumber("health", c.Health);
        writer.WriteNumber("maxHealth", d.MaxHealth);
        writer.WriteNumber("energy", c.Energy);
        writer.WriteNumber("maxEnergy", d.MaxEnergy);
        writer.WriteNumber("attack", d.Attack);
        writer.WriteNumber("defense", d.Defense);
        AttributesObject(writer, "base", c.Base);
        AttributesObject(writer, "attributes", d.Attributes);
        OptionalString(writer, "target", c.Target);
        if (c.Belongings is { } belongings)
        {
            Inventory(writer, belongings);
        }
        else
        {
            writer.WriteStartObject("equipment");
            OptionalString(writer, "weapon", c.Equipment.Weapon);
            OptionalString(writer, "armor", c.Equipment.Armor);
            OptionalString(writer, "accessory", c.Equipment.Accessory);
            writer.WriteEndObject();
            Strings(writer, "inventory", c.Inventory);
        }

        Strings(writer, "skills", c.Skills);
        writer.WriteEndObject();
    }

    /// <summary>LOTE-048-A: as instâncias de uma entidade no 0.8.0, guardadas (<c>space</c>) e equipadas (<c>slot</c>).</summary>
    public static void Inventory(Utf8JsonWriter writer, Inventory inventory)
    {
        ArgumentNullException.ThrowIfNull(writer);
        ArgumentNullException.ThrowIfNull(inventory);
        writer.WriteStartObject("inventory");
        writer.WriteNumber("capacity", inventory.Capacity);
        writer.WriteNumber("minted", inventory.Minted);
        writer.WriteNumber("readyAt", inventory.ReadyAt);
        writer.WriteStartArray("items");
        foreach (var (instance, place) in inventory.Holdings)
        {
            writer.WriteStartObject();
            writer.WriteString("uid", instance.Uid);
            writer.WriteString("item", instance.Item);
            writer.WriteNumber("quantity", instance.Quantity);
            OptionalString(writer, "slot", place.Slot);
            if (place.Slot is null)
            {
                writer.WriteNumber("space", place.Space);
            }
            else
            {
                writer.WriteNull("space");
            }

            writer.WriteEndObject();
        }

        writer.WriteEndArray();
        writer.WriteEndObject();
    }

    /// <summary>Os campos próprios de um evento de item (LOTE-048-A); falso se o evento é outro.</summary>
    public static bool ItemFields(Utf8JsonWriter writer, RpgEvent item)
    {
        ArgumentNullException.ThrowIfNull(writer);
        void Named(string uid, string id)
        {
            writer.WriteString("uid", uid);
            writer.WriteString("item", id);
        }

        switch (item)
        {
            case ItemEquipped e:
                Named(e.Uid, e.ItemId);
                writer.WriteString("slot", e.SlotId);
                return true;
            case ItemUnequipped e:
                Named(e.Uid, e.ItemId);
                writer.WriteString("slot", e.SlotId);
                writer.WriteNumber("space", e.Space);
                return true;
            case ItemUsed e:
                Named(e.Uid, e.ItemId);
                writer.WriteNumber("quantity", e.Quantity);
                writer.WriteNumber("health", e.Health);
                writer.WriteNumber("energy", e.Energy);
                return true;
            case ItemMoved e:
                Named(e.Uid, e.ItemId);
                writer.WriteNumber("space", e.Space);
                return true;
            case ItemMerged e:
                Named(e.Uid, e.ItemId);
                writer.WriteString("into", e.Into);
                writer.WriteNumber("quantity", e.Quantity);
                return true;
            case ItemDivided e:
                Named(e.Uid, e.ItemId);
                writer.WriteString("from", e.From);
                writer.WriteNumber("quantity", e.Quantity);
                writer.WriteNumber("space", e.Space);
                return true;
            default:
                return false;
        }
    }

    /// <summary>Os campos próprios de um evento de drop (LOTE-048-B); falso se o evento é outro.</summary>
    public static bool LootFields(Utf8JsonWriter writer, RpgEvent item)
    {
        ArgumentNullException.ThrowIfNull(writer);
        void Named(string drop, string? id, int quantity)
        {
            writer.WriteString("drop", drop);
            writer.WriteString("item", id);
            writer.WriteNumber("quantity", quantity);
        }

        switch (item)
        {
            case Dropped e:
                Named(e.DropId, e.ItemId, e.Quantity);
                writer.WriteNumber("x", e.X);
                writer.WriteNumber("y", e.Y);
                writer.WriteNumber("z", e.Z);
                writer.WriteNumber("until", e.Until);
                return true;
            case Collected e:
                Named(e.DropId, e.ItemId, e.Quantity);
                writer.WriteString("gold", e.Gold.ToString(CultureInfo.InvariantCulture));
                return true;
            case Expired e:
                Named(e.DropId, e.ItemId, e.Quantity);
                return true;
            case Released e: // LOTE-048-B-R1: a ida até um drop acabou sem coleta
                writer.WriteString("drop", e.DropId);
                writer.WriteString("reason", e.Reason);
                return true;
            case Withheld e:
                writer.WriteString("item", e.ItemId);
                writer.WriteNumber("quantity", e.Quantity);
                return true;
            default:
                return false;
        }
    }

    /// <summary>LOTE-050-A (0.13.0): os campos próprios do <c>revived</c>, sem o cabeçalho; falso se não for ele. Usado também pelo cliente.</summary>
    public static bool VitalityFields(Utf8JsonWriter writer, RpgEvent item)
    {
        ArgumentNullException.ThrowIfNull(writer);
        if (item is not Revived e)
        {
            return false;
        }

        writer.WriteString("haven", e.Haven);
        writer.WriteNumber("health", e.Health);
        return true;
    }

    /// <summary>LOTE055-A (0.16.0): os campos próprios de um evento de viagem, sem o cabeçalho; falso se não for um deles. Usado também pelo cliente.</summary>
    public static bool TravelFields(Utf8JsonWriter writer, RpgEvent item)
    {
        ArgumentNullException.ThrowIfNull(writer);
        switch (item)
        {
            case TravelStarted e:
                writer.WriteNumber("x", e.X);
                writer.WriteNumber("y", e.Y);
                return true;
            case TravelEnded e:
                writer.WriteNumber("x", e.X);
                writer.WriteNumber("y", e.Y);
                writer.WriteString("reason", e.Reason);
                return true;
            case TravelHeld e: // só no protocolo do cliente: nenhum segmento o reproduz
                writer.WriteNumber("x", e.X);
                writer.WriteNumber("y", e.Y);
                writer.WriteString("problem", e.Problem is { } problem ? Code(problem) : null);
                return true;
            default:
                return false;
        }
    }

    /// <summary>LOTE-049-A (0.12.0): o tipo de um evento de conversa ou missão no rea.result.</summary>
    private static string LoreType(RpgEvent item) => item switch
    {
        Talked => "talked",
        Chose => "chose",
        TalkEnded => "talk-ended",
        QuestAccepted => "quest-accepted",
        QuestProgressed => "quest-progressed",
        QuestDelivered => "quest-delivered",
        QuestRewarded => "quest-rewarded",
        RewardWithheld => "reward-withheld",
        AbilityLearned => "ability-learned", // LOTE052 (0.14.0)
        ItemBought => "item-bought", // LOTE053 (0.15.0)
        ItemSold => "item-sold",
        ItemCrafted => "item-crafted", // LOTE060-A (0.18.0)
        _ => "quest-abandoned",
    };

    /// <summary>
    /// LOTE-049-A (0.12.0): os campos próprios de um evento de conversa ou missão, sem o cabeçalho; falso se não for um deles. Usado
    /// também pelo protocolo do cliente. <c>gold</c> é o saldo, em texto como no <c>collected</c>; <c>earned</c>, o Ouro da recompensa.
    /// </summary>
    public static bool LoreFields(Utf8JsonWriter writer, RpgEvent item)
    {
        ArgumentNullException.ThrowIfNull(writer);
        void Piles(string name, IReadOnlyList<(string Item, int Quantity)> piles)
        {
            writer.WriteStartArray(name);
            foreach (var (id, quantity) in piles)
            {
                writer.WriteStartObject();
                writer.WriteString("item", id);
                writer.WriteNumber("quantity", quantity);
                writer.WriteEndObject();
            }

            writer.WriteEndArray();
        }

        void Deal(string id, int quantity, long price, long total, long balance)
        {
            writer.WriteString("item", id);
            writer.WriteNumber("quantity", quantity);
            writer.WriteNumber("price", price);
            writer.WriteNumber("total", total);
            writer.WriteString("gold", balance.ToString(CultureInfo.InvariantCulture));
        }

        switch (item)
        {
            case Talked e:
                writer.WriteString("npc", e.NpcId);
                writer.WriteString("node", e.Node);
                break;
            case Chose e:
                writer.WriteString("npc", e.NpcId);
                writer.WriteString("node", e.Node);
                writer.WriteString("option", e.OptionId);
                break;
            case TalkEnded e:
                writer.WriteString("npc", e.NpcId);
                writer.WriteString("reason", e.Reason);
                break;
            case QuestAccepted e:
                writer.WriteString("quest", e.QuestId);
                break;
            case QuestProgressed e:
                writer.WriteString("quest", e.QuestId);
                writer.WriteNumber("objective", e.Objective);
                writer.WriteNumber("value", e.Value);
                break;
            case QuestDelivered e:
                writer.WriteString("quest", e.QuestId);
                writer.WriteString("npc", e.NpcId);
                Piles("taken", e.Taken);
                break;
            case QuestRewarded e:
                writer.WriteString("quest", e.QuestId);
                writer.WriteString("experience", Text(e.Experience));
                writer.WriteNumber("earned", e.Gold);
                Piles("items", e.Items);
                writer.WriteString("gold", e.Balance.ToString(CultureInfo.InvariantCulture));
                break;
            case RewardWithheld e:
                writer.WriteString("quest", e.QuestId);
                writer.WriteString("reason", e.Reason);
                break;
            case QuestAbandoned e:
                writer.WriteString("quest", e.QuestId);
                break;
            case AbilityLearned e: // LOTE052 (0.14.0): paid é o Ouro cobrado; gold, o saldo que ficou
                writer.WriteString("npc", e.NpcId);
                writer.WriteString("offer", e.OfferId);
                writer.WriteString("ability", e.AbilityId);
                writer.WriteNumber("paid", e.Gold);
                Piles("taken", e.Taken);
                writer.WriteString("gold", e.Balance.ToString(CultureInfo.InvariantCulture));
                break;
            case ItemBought e: // LOTE053 (0.15.0): price é por unidade; total, o Ouro que mudou de mão; gold, o saldo que ficou
                writer.WriteString("npc", e.NpcId);
                writer.WriteString("offer", e.OfferId);
                Deal(e.ItemId, e.Quantity, e.Price, e.Total, e.Balance);
                break;
            case ItemSold e:
                writer.WriteString("npc", e.NpcId);
                writer.WriteString("uid", e.Uid);
                Deal(e.ItemId, e.Quantity, e.Price, e.Total, e.Balance);
                break;
            case ItemCrafted e: // LOTE060-A (0.18.0): taken é o consumido; item e quantity, o produzido
                writer.WriteString("npc", e.NpcId);
                writer.WriteString("recipe", e.RecipeId);
                Piles("taken", e.Taken);
                writer.WriteString("item", e.ItemId);
                writer.WriteNumber("quantity", e.Quantity);
                break;
            default:
                return false;
        }

        return true;
    }

    internal static void Event(Utf8JsonWriter writer, RpgEvent item)
    {
        writer.WriteStartObject();
        writer.WriteNumber("tick", item.Tick);
        switch (item)
        {
            case Walked e:
                Head(writer, "moved", e);
                writer.WriteNumber("x", e.X);
                writer.WriteNumber("y", e.Y);
                break;
            case Targeted e:
                Head(writer, "targeted", e);
                writer.WriteString("target", e.TargetId);
                break;
            case Damaged e:
                Head(writer, "damaged", e);
                writer.WriteString("target", e.TargetId);
                OptionalString(writer, "skill", e.SkillId);
                writer.WriteNumber("amount", e.Amount);
                writer.WriteNumber("health", e.Health);
                break;
            case Healed e:
                Head(writer, "healed", e);
                OptionalString(writer, "skill", e.SkillId);
                writer.WriteNumber("amount", e.Amount);
                writer.WriteNumber("health", e.Health);
                break;
            case Spent e:
                Head(writer, "spent", e);
                writer.WriteString("skill", e.SkillId);
                writer.WriteNumber("cost", e.Cost);
                writer.WriteNumber("energy", e.Energy);
                break;
            case Defeated e:
                Head(writer, "defeated", e);
                writer.WriteString("by", e.By);
                break;
            case Respawned e:
                Head(writer, "respawned", e);
                break;
            case Revived e: // LOTE-050-A (0.13.0)
                Head(writer, "revived", e);
                VitalityFields(writer, e);
                break;
            case Swung e:
                Head(writer, "swung", e);
                writer.WriteString("target", e.TargetId);
                writer.WriteString("attack", e.AttackId);
                writer.WriteString("stage", e.Stage);
                writer.WriteNumber("until", e.Until);
                OptionalString(writer, "reason", e.Reason);
                break;
            case Invoked e:
                Head(writer, "ability", e);
                writer.WriteString("target", e.TargetId);
                writer.WriteString("ability", e.AbilityId);
                writer.WriteString("stage", e.Stage);
                writer.WriteNumber("until", e.Until);
                OptionalString(writer, "reason", e.Reason);
                break;
            case Affected e:
                Head(writer, "affected", e);
                writer.WriteString("target", e.TargetId);
                writer.WriteString("ability", e.AbilityId);
                writer.WriteNumber("index", e.Index);
                writer.WriteString("effect", e.Kind.ToString().ToLowerInvariant());
                writer.WriteNumber("stacks", e.Stacks);
                writer.WriteNumber("until", e.Until);
                break;
            case Faded e:
                Head(writer, "faded", e);
                writer.WriteString("ability", e.AbilityId);
                writer.WriteNumber("index", e.Index);
                break;
            case Disengaged e:
                Head(writer, "disengaged", e);
                writer.WriteString("target", e.TargetId);
                writer.WriteString("reason", e.Reason);
                break;
            case Gained e:
                Head(writer, "gained", e);
                writer.WriteString("amount", Text(e.Amount));
                writer.WriteString("total", Text(e.Total));
                break;
            case LeveledUp e:
                Head(writer, "leveled", e);
                writer.WriteString("level", Text(e.Level));
                break;
            case Equipped e:
                Head(writer, "equipped", e);
                writer.WriteString("item", e.ItemId);
                writer.WriteString("slot", SlotName(e.Slot));
                break;
            case Unequipped e:
                Head(writer, "unequipped", e);
                writer.WriteString("item", e.ItemId);
                writer.WriteString("slot", SlotName(e.Slot));
                break;
            case Used e:
                Head(writer, "used", e);
                writer.WriteString("item", e.ItemId);
                writer.WriteNumber("health", e.Health);
                writer.WriteNumber("energy", e.Energy);
                break;
            case ItemEquipped or ItemUnequipped or ItemUsed or ItemMoved or ItemMerged or ItemDivided:
                Head(writer, item.GetType().Name.Replace("Item", "item-", StringComparison.Ordinal).ToLowerInvariant(), item);
                ItemFields(writer, item);
                break;
            case Dropped or Collected or Expired or Released or Withheld:
                Head(writer, item.GetType().Name.ToLowerInvariant(), item);
                LootFields(writer, item);
                break;
            case Talked or Chose or TalkEnded or QuestAccepted or QuestProgressed or QuestDelivered or QuestRewarded or RewardWithheld or QuestAbandoned or AbilityLearned
                or ItemBought or ItemSold or ItemCrafted:
                Head(writer, LoreType(item), item); // LOTE-049-A
                LoreFields(writer, item);
                break;
            case TravelStarted or TravelEnded: // LOTE055-A
                Head(writer, item is TravelStarted ? "travel-started" : "travel-ended", item);
                TravelFields(writer, item);
                break;
            default:
                throw new ArgumentException($"unsupported event {item.GetType().Name}", nameof(item));
        }

        writer.WriteEndObject();
    }

    private static void Head(Utf8JsonWriter writer, string type, RpgEvent item)
    {
        writer.WriteString("type", type);
        writer.WriteString("entity", item.EntityId);
    }

    private static string SlotName(Slot slot) => slot switch
    {
        Slot.Weapon => "weapon",
        Slot.Armor => "armor",
        Slot.Accessory => "accessory",
        _ => "consumable",
    };

    private static void AttributesObject(Utf8JsonWriter writer, string name, Attributes a)
    {
        writer.WriteStartObject(name);
        writer.WriteNumber("strength", a.Strength);
        writer.WriteNumber("vitality", a.Vitality);
        writer.WriteNumber("agility", a.Agility);
        writer.WriteNumber("intellect", a.Intellect);
        writer.WriteEndObject();
    }

    private static void OptionalString(Utf8JsonWriter writer, string name, string? value)
    {
        if (value is null)
        {
            writer.WriteNull(name);
        }
        else
        {
            writer.WriteString(name, value);
        }
    }

    private static void Strings(Utf8JsonWriter writer, string name, IReadOnlyList<string> values)
    {
        writer.WriteStartArray(name);
        foreach (var value in values)
        {
            writer.WriteStringValue(value);
        }

        writer.WriteEndArray();
    }

    private static string Text(BigInteger value) => value.ToString(CultureInfo.InvariantCulture);

    internal static byte[] Write(Action<Utf8JsonWriter> write)
    {
        var buffer = new ArrayBufferWriter<byte>();
        using (var writer = new Utf8JsonWriter(buffer))
        {
            write(writer);
        }

        return buffer.WrittenSpan.ToArray();
    }
}
