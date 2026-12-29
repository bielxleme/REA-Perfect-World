using System.Numerics;

namespace Rea.Core.Rpg;

// Modelo B2 (LOTE-038). EXPERIMENTAL, somente dados sintéticos: nenhum nome, valor ou regra do PW.

public enum Kind
{
    Character,
    Creature,
}

public enum Slot
{
    Weapon,
    Armor,
    Accessory,
    Consumable,
}

public enum SkillKind
{
    Damage,
    Heal,
}

public sealed record Attributes(long Strength, long Vitality, long Agility, long Intellect)
{
    public static readonly Attributes Zero = new(0, 0, 0, 0);

    /// <summary>Soma verificada: estouro de Int64 vira <see cref="RpgError.NumericOverflow"/>.</summary>
    public Attributes Plus(ItemEffects bonus, string path) => new(
        Numeric.Add(Strength, bonus.Strength, path),
        Numeric.Add(Vitality, bonus.Vitality, path),
        Numeric.Add(Agility, bonus.Agility, path),
        Numeric.Add(Intellect, bonus.Intellect, path));
}

/// <summary>Efeitos não negativos de um item: bônus enquanto equipado, ou restauração ao usar.</summary>
public sealed record ItemEffects(
    long Attack = 0,
    long Defense = 0,
    long Strength = 0,
    long Vitality = 0,
    long Agility = 0,
    long Intellect = 0,
    long Health = 0,
    long Energy = 0)
{
    public static readonly ItemEffects None = new();
}

public sealed record ItemDefinition(string Id, Slot Slot, long RequiredLevel, ItemEffects Effects);

/// <summary><see cref="Power"/> em pontos percentuais (100 = 100%). <see cref="Range"/> em células (Chebyshev).</summary>
public sealed record SkillDefinition(string Id, SkillKind Kind, long Power, long Cost, int Range);

public sealed record Equipment(string? Weapon = null, string? Armor = null, string? Accessory = null)
{
    public static readonly Equipment Empty = new();

    public string? this[Slot slot] => slot switch
    {
        Slot.Weapon => Weapon,
        Slot.Armor => Armor,
        Slot.Accessory => Accessory,
        _ => null,
    };

    public Equipment With(Slot slot, string? item) => slot switch
    {
        Slot.Weapon => this with { Weapon = item },
        Slot.Armor => this with { Armor = item },
        Slot.Accessory => this with { Accessory = item },
        _ => throw new ArgumentOutOfRangeException(nameof(slot)),
    };

    public IEnumerable<string> Items() => new[] { Weapon, Armor, Accessory }.OfType<string>();
}

/// <summary>Entidade como o cenário a declara. Criaturas têm <see cref="Reward"/>; personagens, zero.</summary>
public sealed record CombatantSpec(
    string Id,
    Kind Kind,
    int X,
    int Y,
    BigInteger Experience,
    Attributes Attributes,
    IReadOnlyList<string> Skills,
    IReadOnlyList<string> Inventory,
    BigInteger Reward);

/// <summary>Estado de uma entidade. Nível e XP sem teto (BigInteger); recursos em Int64 verificado.</summary>
public sealed record Combatant(
    string Id,
    Kind Kind,
    int X,
    int Y,
    BigInteger Experience,
    BigInteger Level,
    Attributes Base,
    long Health,
    long Energy,
    string? Target,
    Equipment Equipment,
    IReadOnlyList<string> Inventory,
    IReadOnlyList<string> Skills,
    BigInteger Reward,
    IReadOnlyList<string>? Abilities = null,
    IReadOnlyList<ActiveEffect>? Effects = null,
    Inventory? Belongings = null,
    long Gold = 0,
    bool AutoCollect = false,
    Journal? Journal = null,
    Vitals? Vitals = null)
{
    public bool Alive => Health > 0;
}

/// <summary>
/// LOTE-050-A (só no 0.13.0, só personagens): <see cref="Revive"/> é o tick em que o personagem caído volta (0 enquanto está de pé
/// ou antes de o Core marcar a volta); <see cref="Havens"/>, os pontos seguros desbloqueados, na ordem do catálogo. Igualdade por valor.
/// </summary>
public sealed record Vitals(long Revive, IReadOnlyList<string> Havens)
{
    public bool Equals(Vitals? other) => other is not null && Revive == other.Revive && Havens.SequenceEqual(other.Havens);

    public override int GetHashCode() => HashCode.Combine(Revive, Havens.Count);
}

/// <summary>Valores derivados pelas fórmulas, já convertidos para Int64 com verificação.</summary>
public sealed record Derived(Attributes Attributes, long MaxHealth, long MaxEnergy, long Attack, long Defense);

public sealed record FormulaRef(string Id, string Version);

public sealed record RpgScenario(
    long Seed,
    World World,
    FormulaRef Formulas,
    IReadOnlyList<SkillDefinition> Skills,
    IReadOnlyList<ItemDefinition> Items,
    IReadOnlyList<CombatantSpec> Entities,
    IReadOnlyList<RpgCommand> Commands);

public abstract record RpgCommand(string EntityId);

public sealed record Walk(string EntityId, int Dx, int Dy) : RpgCommand(EntityId);

public sealed record Roam(string EntityId) : RpgCommand(EntityId);

public sealed record SelectTarget(string EntityId, string TargetId) : RpgCommand(EntityId);

/// <summary>Alvo vivo mais próximo do outro tipo (personagem × criatura); empate pelo id ordinal.</summary>
public sealed record SelectNearest(string EntityId) : RpgCommand(EntityId);

public sealed record Attack(string EntityId) : RpgCommand(EntityId);

public sealed record Cast(string EntityId, string SkillId) : RpgCommand(EntityId);

public sealed record Equip(string EntityId, string ItemId) : RpgCommand(EntityId);

public sealed record Unequip(string EntityId, Slot Slot) : RpgCommand(EntityId);

public sealed record UseItem(string EntityId, string ItemId) : RpgCommand(EntityId);

// LOTE-047-B: passos internos do Core, com o alvo já decidido e validado por quem chama (Spatial). Nenhum contrato os lê.

/// <summary>Um golpe em <see cref="TargetId"/> com as fórmulas do B2; <see cref="Attack"/> substitui o ataque atual de quem golpeia.</summary>
internal sealed record Burst(string EntityId, string TargetId, string? SkillId, long Power, long? Attack = null) : RpgCommand(EntityId);

/// <summary>A cura do B2 em <see cref="TargetId"/>, com os atributos de <see cref="RpgCommand.EntityId"/>.</summary>
internal sealed record Restore(string EntityId, string TargetId, string SkillId, long Power) : RpgCommand(EntityId);

internal sealed record Pay(string EntityId, string SkillId, long Cost) : RpgCommand(EntityId);

public abstract record RpgEvent(long Tick, string EntityId);

public sealed record Walked(long Tick, string EntityId, int X, int Y) : RpgEvent(Tick, EntityId);

public sealed record Targeted(long Tick, string EntityId, string TargetId) : RpgEvent(Tick, EntityId);

public sealed record Damaged(long Tick, string EntityId, string TargetId, string? SkillId, long Amount, long Health) : RpgEvent(Tick, EntityId);

public sealed record Healed(long Tick, string EntityId, string? SkillId, long Amount, long Health) : RpgEvent(Tick, EntityId);

public sealed record Spent(long Tick, string EntityId, string SkillId, long Cost, long Energy) : RpgEvent(Tick, EntityId);

public sealed record Defeated(long Tick, string EntityId, string By) : RpgEvent(Tick, EntityId);

/// <summary>LOTE-046-C: a criatura voltou à origem com vida e energia cheias (só no espaço com comportamento).</summary>
public sealed record Respawned(long Tick, string EntityId) : RpgEvent(Tick, EntityId);

/// <summary>LOTE-050-A: o personagem caído voltou no ponto seguro <see cref="Haven"/> com <see cref="Health"/> de vida; a energia é a de antes.</summary>
public sealed record Revived(long Tick, string EntityId, string Haven, long Health) : RpgEvent(Tick, EntityId);

/// <summary>
/// LOTE-047-A: uma fase de um ataque. <see cref="Stage"/>: <c>windup</c> (o impacto será em <see cref="Until"/>), <c>impact</c>
/// ou <c>miss</c> (a recuperação acaba em <see cref="Until"/>) e <c>cancelled</c>. <see cref="Reason"/>: por que errou ou parou.
/// </summary>
public sealed record Swung(long Tick, string EntityId, string TargetId, string AttackId, string Stage, long Until, string? Reason) : RpgEvent(Tick, EntityId);

/// <summary>LOTE-047-A: a ordem de ataque do jogador acabou, e por quê.</summary>
public sealed record Disengaged(long Tick, string EntityId, string TargetId, string Reason) : RpgEvent(Tick, EntityId);

/// <summary>
/// LOTE-047-B: uma fase de uma habilidade, com os mesmos nomes e prazos de <see cref="Swung"/>. Sobre si mesmo, o alvo é
/// quem a usa.
/// </summary>
public sealed record Invoked(long Tick, string EntityId, string TargetId, string AbilityId, string Stage, long Until, string? Reason) : RpgEvent(Tick, EntityId);

/// <summary>LOTE-047-B: um efeito temporário foi aplicado ou renovado em <see cref="TargetId"/>, com os acúmulos que ficaram.</summary>
public sealed record Affected(long Tick, string EntityId, string TargetId, string AbilityId, int Index, EffectKind Kind, int Stacks, long Until) : RpgEvent(Tick, EntityId);

/// <summary>LOTE-047-B: um efeito temporário de <see cref="EntityId"/> chegou ao fim do prazo.</summary>
public sealed record Faded(long Tick, string EntityId, string AbilityId, int Index) : RpgEvent(Tick, EntityId);

public sealed record Gained(long Tick, string EntityId, BigInteger Amount, BigInteger Total) : RpgEvent(Tick, EntityId);

public sealed record LeveledUp(long Tick, string EntityId, BigInteger Level) : RpgEvent(Tick, EntityId);

public sealed record Equipped(long Tick, string EntityId, string ItemId, Slot Slot) : RpgEvent(Tick, EntityId);

public sealed record Unequipped(long Tick, string EntityId, string ItemId, Slot Slot) : RpgEvent(Tick, EntityId);

public sealed record Used(long Tick, string EntityId, string ItemId, long Health, long Energy) : RpgEvent(Tick, EntityId);

/// <summary>
/// Estado determinístico completo entre dois ticks: basta para retomar a simulação de onde parou
/// (base da persistência do B3 e do Simulation Lab do B4, que não são implementados aqui).
/// </summary>
public sealed record BattleState(long Tick, ulong Random, IReadOnlyList<Combatant> Combatants);

public sealed record BattleOutcome(BattleState State, IReadOnlyList<RpgEvent> Events);

public enum RpgError
{
    InvalidSeed,
    InvalidWorld,
    InvalidEntityCount,
    TooManyCommands,
    DuplicateEntity,
    EntityOutOfBounds,
    UnknownEntity,
    InvalidStep,
    MoveOutOfBounds,
    UnknownFormulas,
    DuplicateSkill,
    DuplicateItem,
    UnknownSkill,
    UnknownItem,
    InvalidDefinition,
    EntityDefeated,
    NoTarget,
    InvalidTarget,
    OutOfRange,
    SkillNotKnown,
    NotEnoughEnergy,
    ItemNotInInventory,
    WrongSlot,
    LevelTooLow,
    SlotEmpty,
    InventoryFull,
    NumericOverflow,
    /// <summary>Só no espaço contínuo (LOTE-045-A): a entidade ainda espera o intervalo entre ações.</summary>
    NotReady,
    /// <summary>Só no espaço contínuo: comando fora da ordem dos ticks ou além do fim.</summary>
    InvalidTick,
    /// <summary>Só no contrato 0.4.0 (LOTE-045-B): salto pedido no ar.</summary>
    NotGrounded,
    /// <summary>Só no contrato 0.4.0: duas entidades começam uma sobre a outra.</summary>
    EntityOverlap,
    /// <summary>Só no contrato 0.6.0 (LOTE-047-A): a entidade cita um ataque que o catálogo não tem.</summary>
    UnknownAttack,
    /// <summary>Só no contrato 0.6.0: ordem com um ataque que a entidade não tem.</summary>
    AttackNotKnown,
    /// <summary>Só no contrato 0.6.0: o terreno está entre a habilidade e o alvo.</summary>
    NoLineOfSight,
    /// <summary>Só no contrato 0.7.0 (LOTE-047-B): a entidade cita uma habilidade que o catálogo não tem.</summary>
    UnknownAbility,
    /// <summary>Só no contrato 0.7.0: a entidade não aprendeu a habilidade.</summary>
    AbilityNotKnown,
    /// <summary>Só no contrato 0.7.0: a habilidade ainda está em recarga.</summary>
    OnCooldown,
    /// <summary>Só no contrato 0.8.0 (LOTE-048-A): quantidade que a pilha ou o limite não permite.</summary>
    InvalidQuantity,
    /// <summary>Só no contrato 0.8.0: espaço que o inventário não tem, ou o próprio espaço do item.</summary>
    InvalidSpace,
    /// <summary>Só no contrato 0.8.0: a divisão precisa de um espaço vazio.</summary>
    SpaceOccupied,
    /// <summary>Só no contrato 0.8.0: a pilha de destino já está no limite.</summary>
    StackFull,
    /// <summary>Só no contrato 0.8.0: o item não é consumível.</summary>
    NotConsumable,
    /// <summary>Só no contrato 0.8.0: consumir agora não mudaria nada; o item fica.</summary>
    NoEffect,

    /// <summary>Só no contrato 0.9.0: o drop citado não existe (já coletado ou expirado).</summary>
    UnknownDrop,

    /// <summary>Há parede, degrau alto ou queda entre quem coleta e o drop.</summary>
    DropUnreachable,
    NothingToCollect,

    /// <summary>O saldo de Ouro chegaria ao teto; o Ouro fica no chão.</summary>
    GoldLimit,

    /// <summary>Só no contrato 0.12.0 (LOTE-049-A): o NPC citado não existe.</summary>
    UnknownNpc,

    /// <summary>Só no contrato 0.12.0: escolha ou saída sem conversa aberta.</summary>
    NoConversation,

    /// <summary>Só no contrato 0.12.0: a opção não existe no ponto atual da conversa.</summary>
    UnknownOption,

    /// <summary>Só no contrato 0.12.0: a opção existe, mas suas condições não valem agora.</summary>
    ConditionNotMet,

    /// <summary>Só no contrato 0.12.0: a missão citada não existe.</summary>
    UnknownQuest,

    /// <summary>Só no contrato 0.12.0: a missão não pode ser aceita (requisito, já aceita ou concluída).</summary>
    QuestUnavailable,

    /// <summary>Só no contrato 0.12.0: a missão não está em andamento.</summary>
    QuestNotActive,

    /// <summary>Só no contrato 0.12.0: falta cumprir objetivo, ou quem recebe a entrega é outro NPC.</summary>
    QuestIncomplete,

    /// <summary>Só no contrato 0.12.0: não há recompensa pendente dessa missão.</summary>
    NoPendingReward,

    /// <summary>Só no contrato 0.14.0 (LOTE052): o instrutor com quem se conversa não tem essa oferta.</summary>
    UnknownOffer,

    /// <summary>Só no contrato 0.14.0: o personagem já sabe a habilidade.</summary>
    AlreadyLearned,

    /// <summary>Só no contrato 0.14.0: o personagem já sabe o máximo de habilidades.</summary>
    AbilityLimit,

    /// <summary>Só no contrato 0.14.0: o saldo não paga o preço.</summary>
    NotEnoughGold,

    /// <summary>Só no contrato 0.14.0: faltam, guardados, itens do preço.</summary>
    NotEnoughItems,

    /// <summary>Só no contrato 0.15.0 (LOTE053): o número do pedido não é o da próxima negociação (repetido ou fora de ordem).</summary>
    StaleRequest,

    /// <summary>Só no contrato 0.15.0: o que está equipado não se vende.</summary>
    ItemIsEquipped,

    /// <summary>Só no contrato 0.15.0: item vinculado ao personagem.</summary>
    ItemBound,

    /// <summary>Só no contrato 0.15.0: item essencial a uma missão, ou unidades que uma missão em andamento ainda vai recolher.</summary>
    QuestItem,

    /// <summary>Só no contrato 0.15.0: o mercador com quem se conversa não compra esse item.</summary>
    ItemNotAccepted,

    /// <summary>Só no contrato 0.16.0: o destino está fora do mundo ou ocupado por terreno, entidade viva ou NPC.</summary>
    DestinationBlocked,

    /// <summary>Só no contrato 0.16.0: não há caminho até o destino dentro do limite de busca.</summary>
    NoRoute,

    /// <summary>Só no contrato 0.16.0: não há viagem suspensa esperando confirmação.</summary>
    NothingToResume,

    /// <summary>
    /// Só no contrato 0.17.0: a busca de rota esgotou o orçamento de células sem provar que não há caminho. No 0.17.0,
    /// <see cref="NoRoute"/> passa a dizer só que o destino é inacessível de onde se está.
    /// </summary>
    SearchExhausted,

    /// <summary>Só no contrato 0.18.0 (LOTE060-A): o artesão com quem se conversa não tem essa receita.</summary>
    UnknownRecipe,
}

/// <summary>Entrada ou comando recusado pelo Core B2. <see cref="Path"/> é um JSON Pointer.</summary>
public sealed class RpgViolation(RpgError error, string path) : Exception($"{error} at {path}")
{
    public RpgError Error { get; } = error;

    public string Path { get; } = path;
}
