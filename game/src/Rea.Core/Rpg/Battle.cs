using System.Numerics;

namespace Rea.Core.Rpg;

/// <summary>Contexto imutável de uma simulação B2: mundo, fórmulas e catálogos.</summary>
public sealed record Rules(
    World World,
    IFormulaSet Formulas,
    IReadOnlyDictionary<string, SkillDefinition> Skills,
    IReadOnlyDictionary<string, ItemDefinition> Items,
    Wares? Wares = null);

/// <summary>Distância usada pelo combate. A grade (Chebyshev) é o padrão; o espaço contínuo traz a sua (LOTE-045-A).</summary>
public interface ISpace
{
    bool Reaches(Combatant from, Combatant to, int range);

    /// <summary>Serve só para ordenar: maior é mais longe.</summary>
    Int128 Distance(Combatant from, Combatant to);

    /// <summary>Nada entre os dois. Só o contrato 0.6.0 (LOTE-047-A) confere; antes dele, sempre verdadeiro.</summary>
    bool Sees(Combatant from, Combatant to) => true;

    /// <summary>O alvo é do tipo que este pode atacar. Só o 0.6.0 confere.</summary>
    bool Allows(Combatant from, Combatant to) => true;
}

/// <summary>
/// Regras B2, puras e determinísticas (LOTE-038, EXPERIMENTAL). Cada comando consome um tick e um
/// comando recusado recusa o cenário inteiro. <see cref="Step"/> não altera o estado recebido: a
/// sequência de estados pode ser gravada e retomada (preparação para B3/B4, sem implementá-los).
/// </summary>
public static class Battle
{
    public const int MaxEntities = 64;
    public const int MaxCommands = 1000;
    public const int MaxSkills = 64;
    public const int MaxItems = 128;
    public const int MaxKnownSkills = 16;
    public const int MaxInventory = 64;
    public const int MaxRange = 1000;
    public const long MaxPower = 1_000_000;
    public const int AttackRange = 1;
    public const long AttackPower = 100;

    public static BattleOutcome Run(RpgScenario scenario, IFormulaSet? formulas = null)
    {
        var (rules, state) = Start(scenario, formulas);
        var events = new List<RpgEvent>(scenario.Commands.Count);
        for (var index = 0; index < scenario.Commands.Count; index++)
        {
            (state, var produced) = Step(rules, state, scenario.Commands[index], index);
            events.AddRange(produced);
        }

        return new BattleOutcome(state, events);
    }

    /// <summary>Valida o cenário e monta o estado do tick 0. <paramref name="formulas"/> substitui o catálogo (testes, Simulation Lab).</summary>
    public static (Rules Rules, BattleState State) Start(RpgScenario scenario, IFormulaSet? formulas = null)
    {
        ArgumentNullException.ThrowIfNull(scenario);
        if (scenario.Seed < 0)
        {
            throw Fail(RpgError.InvalidSeed, "/seed");
        }

        var world = scenario.World;
        if (world.Width is < 1 or > Simulation.MaxWorldSide || world.Height is < 1 or > Simulation.MaxWorldSide)
        {
            throw Fail(RpgError.InvalidWorld, "/world");
        }

        formulas ??= FormulaCatalog.Find(scenario.Formulas) ?? throw Fail(RpgError.UnknownFormulas, "/rules");
        if (scenario.Entities.Count is < 1 or > MaxEntities)
        {
            throw Fail(RpgError.InvalidEntityCount, "/entities");
        }

        if (scenario.Commands.Count > MaxCommands)
        {
            throw Fail(RpgError.TooManyCommands, "/commands");
        }

        var rules = new Rules(world, formulas, LoadSkills(scenario.Skills), LoadItems(scenario.Items));
        var combatants = new SortedDictionary<string, Combatant>(StringComparer.Ordinal);
        for (var index = 0; index < scenario.Entities.Count; index++)
        {
            var combatant = LoadEntity(rules, scenario.Entities[index], $"/entities/{index}");
            if (!combatants.TryAdd(combatant.Id, combatant))
            {
                throw Fail(RpgError.DuplicateEntity, $"/entities/{index}/id");
            }
        }

        return (rules, new BattleState(0, (ulong)scenario.Seed, [.. combatants.Values]));
    }

    /// <param name="space">Distâncias do espaço contínuo; nulo é a grade, com seus passos.</param>
    public static (BattleState State, IReadOnlyList<RpgEvent> Events) Step(Rules rules, BattleState state, RpgCommand command, int index, ISpace? space = null)
    {
        ArgumentNullException.ThrowIfNull(rules);
        ArgumentNullException.ThrowIfNull(state);
        ArgumentNullException.ThrowIfNull(command);
        var path = $"/commands/{index}";
        var all = new SortedDictionary<string, Combatant>(StringComparer.Ordinal);
        foreach (var combatant in state.Combatants)
        {
            all.Add(combatant.Id, combatant);
        }

        if (!all.TryGetValue(command.EntityId, out var actor))
        {
            throw Fail(RpgError.UnknownEntity, $"{path}/entity");
        }

        if (!actor.Alive)
        {
            throw Fail(RpgError.EntityDefeated, $"{path}/entity");
        }

        var turn = new Turn(rules, all, new SplitMix64(state.Random), checked(state.Tick + 1), path, space ?? Grid.Instance);
        turn.Apply(actor, command);
        return (new BattleState(turn.Tick, turn.Random.State, [.. all.Values]), turn.Events);
    }

    /// <summary>
    /// Soma <paramref name="amount"/> (positivo) à experiência de <paramref name="actor"/>, com a regra de nível de sempre: subir
    /// restaura vida e energia ao novo máximo (EXPERIMENTAL). O combate do B2 e as missões (LOTE-049-A) passam por aqui.
    /// </summary>
    public static Combatant Award(Rules rules, Combatant actor, BigInteger amount, long tick, string path, List<RpgEvent> events)
    {
        ArgumentNullException.ThrowIfNull(rules);
        ArgumentNullException.ThrowIfNull(actor);
        ArgumentNullException.ThrowIfNull(events);
        var total = actor.Experience + amount;
        var level = rules.Formulas.LevelFor(total);
        actor = actor with { Experience = total };
        events.Add(new Gained(tick, actor.Id, amount, total));
        if (level > actor.Level)
        {
            // Subir de nível restaura vida e energia ao novo máximo (regra EXPERIMENTAL).
            actor = actor with { Level = level };
            var derived = Derive(rules, actor, path);
            actor = actor with { Health = derived.MaxHealth, Energy = derived.MaxEnergy };
            events.Add(new LeveledUp(tick, actor.Id, level));
        }

        return actor;
    }

    /// <summary>Atributos efetivos e valores derivados; estouro de Int64 recusa com <paramref name="path"/>.</summary>
    public static Derived Derive(Rules rules, Combatant combatant, string path)
    {
        ArgumentNullException.ThrowIfNull(rules);
        ArgumentNullException.ThrowIfNull(combatant);
        var attributes = combatant.Base;
        long attack = 0, defense = 0;
        // LOTE-048-A: no 0.8.0 o equipamento são instâncias do inventário; a soma e as fórmulas são as mesmas.
        var worn = combatant.Belongings is { } belongings
            ? belongings.Holdings.Where(h => h.Place.Slot is not null).Select(h => rules.Wares!.Types[h.Instance.Item].Bonus)
            : combatant.Equipment.Items().Select(item => rules.Items[item].Effects);
        foreach (var effects in worn)
        {
            attributes = attributes.Plus(effects, path);
            attack = Numeric.Add(attack, effects.Attack, path);
            defense = Numeric.Add(defense, effects.Defense, path);
        }

        var formulas = rules.Formulas;
        var level = combatant.Level;
        return new Derived(
            attributes,
            Numeric.ToInt64(formulas.MaxHealth(level, attributes), path),
            Numeric.ToInt64(formulas.MaxEnergy(level, attributes), path),
            Numeric.ToInt64(Modifiers.Apply(formulas.Attack(level, attributes, attack), combatant.Effects, Stat.Attack), path),
            Numeric.ToInt64(Modifiers.Apply(formulas.Defense(level, attributes, defense), combatant.Effects, Stat.Defense), path));
    }

    private static Dictionary<string, SkillDefinition> LoadSkills(IReadOnlyList<SkillDefinition> skills)
    {
        if (skills.Count > MaxSkills)
        {
            throw Fail(RpgError.InvalidDefinition, "/skills");
        }

        var loaded = new Dictionary<string, SkillDefinition>(StringComparer.Ordinal);
        for (var index = 0; index < skills.Count; index++)
        {
            var skill = skills[index];
            if (skill.Power is < 1 or > MaxPower || skill.Cost < 0 || skill.Range is < 0 or > MaxRange)
            {
                throw Fail(RpgError.InvalidDefinition, $"/skills/{index}");
            }

            if (!loaded.TryAdd(skill.Id, skill))
            {
                throw Fail(RpgError.DuplicateSkill, $"/skills/{index}/id");
            }
        }

        return loaded;
    }

    private static Dictionary<string, ItemDefinition> LoadItems(IReadOnlyList<ItemDefinition> items)
    {
        if (items.Count > MaxItems)
        {
            throw Fail(RpgError.InvalidDefinition, "/items");
        }

        var loaded = new Dictionary<string, ItemDefinition>(StringComparer.Ordinal);
        for (var index = 0; index < items.Count; index++)
        {
            var item = items[index];
            var e = item.Effects;
            if (item.RequiredLevel < 1 || e.Attack < 0 || e.Defense < 0 || e.Strength < 0 || e.Vitality < 0
                || e.Agility < 0 || e.Intellect < 0 || e.Health < 0 || e.Energy < 0)
            {
                throw Fail(RpgError.InvalidDefinition, $"/items/{index}");
            }

            if (!loaded.TryAdd(item.Id, item))
            {
                throw Fail(RpgError.DuplicateItem, $"/items/{index}/id");
            }
        }

        return loaded;
    }

    private static Combatant LoadEntity(Rules rules, CombatantSpec spec, string path)
    {
        var a = spec.Attributes;
        if (spec.Experience.Sign < 0 || spec.Reward.Sign < 0 || (spec.Kind == Kind.Character && !spec.Reward.IsZero)
            || a.Strength < 0 || a.Vitality < 0 || a.Agility < 0 || a.Intellect < 0)
        {
            throw Fail(RpgError.InvalidDefinition, path);
        }

        if (spec.X < 0 || spec.X >= rules.World.Width || spec.Y < 0 || spec.Y >= rules.World.Height)
        {
            throw Fail(RpgError.EntityOutOfBounds, path);
        }

        if (spec.Skills.Count > MaxKnownSkills)
        {
            throw Fail(RpgError.InvalidDefinition, $"{path}/skills");
        }

        for (var index = 0; index < spec.Skills.Count; index++)
        {
            if (!rules.Skills.ContainsKey(spec.Skills[index]))
            {
                throw Fail(RpgError.UnknownSkill, $"{path}/skills/{index}");
            }

            if (spec.Skills.Take(index).Contains(spec.Skills[index], StringComparer.Ordinal))
            {
                throw Fail(RpgError.DuplicateSkill, $"{path}/skills/{index}");
            }
        }

        if (spec.Inventory.Count > MaxInventory)
        {
            throw Fail(RpgError.InventoryFull, $"{path}/inventory");
        }

        for (var index = 0; index < spec.Inventory.Count; index++)
        {
            if (!rules.Items.ContainsKey(spec.Inventory[index]))
            {
                throw Fail(RpgError.UnknownItem, $"{path}/inventory/{index}");
            }
        }

        var combatant = new Combatant(
            spec.Id, spec.Kind, spec.X, spec.Y, spec.Experience, rules.Formulas.LevelFor(spec.Experience), spec.Attributes,
            0, 0, null, Equipment.Empty, [.. spec.Inventory], [.. spec.Skills], spec.Reward);
        var derived = Derive(rules, combatant, path);
        if (derived.MaxHealth < 1 || derived.MaxEnergy < 0)
        {
            throw Fail(RpgError.InvalidDefinition, path);
        }

        return combatant with { Health = derived.MaxHealth, Energy = derived.MaxEnergy };
    }

    private static RpgViolation Fail(RpgError error, string path) => new(error, path);

    /// <summary>Distância em células (Chebyshev), a dos contratos 0.2.0.</summary>
    private sealed class Grid : ISpace
    {
        public static readonly Grid Instance = new();

        public bool Reaches(Combatant from, Combatant to, int range) => Distance(from, to) <= range;

        public Int128 Distance(Combatant from, Combatant to) => Math.Max(Math.Abs(from.X - to.X), Math.Abs(from.Y - to.Y));
    }

    /// <summary>Um comando aplicado sobre uma cópia do estado.</summary>
    private sealed class Turn(Rules rules, SortedDictionary<string, Combatant> all, SplitMix64 random, long tick, string path, ISpace space)
    {
        private SplitMix64 _random = random;

        public long Tick { get; } = tick;

        public SplitMix64 Random => _random;

        public List<RpgEvent> Events { get; } = [];

        public void Apply(Combatant actor, RpgCommand command)
        {
            switch (command)
            {
                case Walk walk:
                    Move(actor, walk);
                    break;
                case Roam:
                    Wander(actor);
                    break;
                case SelectTarget select:
                    Choose(actor, select.TargetId);
                    break;
                case SelectNearest:
                    Choose(actor, Nearest(actor));
                    break;
                case Attack:
                    Hit(actor, Victim(actor, AttackRange), AttackPower, null);
                    break;
                case Cast cast:
                    Spell(actor, cast.SkillId);
                    break;
                case Equip equip:
                    Wear(actor, equip.ItemId);
                    break;
                case Unequip unequip:
                    TakeOff(actor, unequip.Slot);
                    break;
                case UseItem use:
                    Consume(actor, use.ItemId);
                    break;
                case Burst burst:
                    Hit(actor, all[burst.TargetId], burst.Power, burst.SkillId, burst.Attack);
                    break;
                case Restore restore:
                    Mend(actor, restore.TargetId, restore.Power, restore.SkillId);
                    break;
                case Pay pay:
                    Spend(actor, pay.SkillId, pay.Cost);
                    break;
                default:
                    throw new ArgumentException($"unsupported command {command.GetType().Name}", nameof(command));
            }
        }

        private void Move(Combatant actor, Walk walk)
        {
            if (walk.Dx is < -1 or > 1 || walk.Dy is < -1 or > 1)
            {
                throw Fail(RpgError.InvalidStep, path);
            }

            var x = actor.X + walk.Dx;
            var y = actor.Y + walk.Dy;
            if (!Inside(x, y))
            {
                throw Fail(RpgError.MoveOutOfBounds, path);
            }

            Moved(actor, x, y);
        }

        private void Wander(Combatant actor)
        {
            var options = new List<(int X, int Y)>(9);
            for (var dy = -1; dy <= 1; dy++)
            {
                for (var dx = -1; dx <= 1; dx++)
                {
                    if (Inside(actor.X + dx, actor.Y + dy))
                    {
                        options.Add((actor.X + dx, actor.Y + dy));
                    }
                }
            }

            var (x, y) = options[_random.NextBelow(options.Count)];
            Moved(actor, x, y);
        }

        private void Moved(Combatant actor, int x, int y)
        {
            all[actor.Id] = actor with { X = x, Y = y };
            Events.Add(new Walked(Tick, actor.Id, x, y));
        }

        private bool Inside(int x, int y) => x >= 0 && x < rules.World.Width && y >= 0 && y < rules.World.Height;

        private string Nearest(Combatant actor) =>
            all.Values
                .Where(c => c.Alive && c.Kind != actor.Kind)
                .OrderBy(c => space.Distance(actor, c))
                .ThenBy(c => c.Id, StringComparer.Ordinal)
                .Select(c => c.Id)
                .FirstOrDefault() ?? throw Fail(RpgError.NoTarget, path);

        private void Choose(Combatant actor, string target)
        {
            if (!all.TryGetValue(target, out var chosen))
            {
                throw Fail(RpgError.UnknownEntity, $"{path}/target");
            }

            if (chosen.Id == actor.Id || !chosen.Alive || !space.Allows(actor, chosen))
            {
                throw Fail(RpgError.InvalidTarget, $"{path}/target");
            }

            all[actor.Id] = actor with { Target = chosen.Id };
            Events.Add(new Targeted(Tick, actor.Id, chosen.Id));
        }

        private Combatant Victim(Combatant actor, int range)
        {
            if (actor.Target is null)
            {
                throw Fail(RpgError.NoTarget, path);
            }

            var target = all[actor.Target];
            if (!target.Alive || !space.Allows(actor, target))
            {
                throw Fail(RpgError.InvalidTarget, path);
            }

            if (!space.Reaches(actor, target, range))
            {
                throw Fail(RpgError.OutOfRange, path);
            }

            return space.Sees(actor, target) ? target : throw Fail(RpgError.NoLineOfSight, path);
        }

        private void Spell(Combatant actor, string skillId)
        {
            if (!actor.Skills.Contains(skillId, StringComparer.Ordinal))
            {
                throw Fail(RpgError.SkillNotKnown, $"{path}/skill");
            }

            var skill = rules.Skills[skillId];
            if (actor.Energy < skill.Cost)
            {
                throw Fail(RpgError.NotEnoughEnergy, path);
            }

            // O alvo é validado antes de gastar energia.
            var victim = skill.Kind == SkillKind.Damage ? Victim(actor, skill.Range) : null;
            actor = Spend(actor, skill.Id, skill.Cost);
            if (victim is not null)
            {
                Hit(actor, victim, skill.Power, skill.Id);
                return;
            }

            Mend(actor, actor.Id, skill.Power, skill.Id);
        }

        private Combatant Spend(Combatant actor, string skillId, long cost)
        {
            actor = actor with { Energy = actor.Energy - cost };
            all[actor.Id] = actor;
            Events.Add(new Spent(Tick, actor.Id, skillId, cost, actor.Energy));
            return actor;
        }

        /// <summary>Cura com os atributos de quem usa, até a vida máxima de quem recebe.</summary>
        private void Mend(Combatant actor, string patientId, long power, string skillId)
        {
            var patient = all[patientId];
            var amount = Numeric.ToInt64(rules.Formulas.Heal(actor.Level, Derive(rules, actor, path).Attributes, power), path);
            var health = (long)BigInteger.Min(Derive(rules, patient, path).MaxHealth, (BigInteger)patient.Health + amount);
            all[patientId] = patient with { Health = health };
            Events.Add(new Healed(Tick, patientId, skillId, amount, health));
        }

        private void Hit(Combatant actor, Combatant victim, long power, string? skillId, long? attack = null)
        {
            var attacker = attack ?? Derive(rules, actor, path).Attack;
            var defender = Derive(rules, victim, path);
            var roll = _random.NextBelow(rules.Formulas.RollRange);
            var damage = Numeric.ToInt64(rules.Formulas.Damage(attacker, defender.Defense, power, roll), path);
            if (damage < 1)
            {
                throw new InvalidOperationException($"formula set {rules.Formulas.Id} {rules.Formulas.Version} produced damage below 1");
            }

            var health = victim.Health - Math.Min(damage, victim.Health);
            all[victim.Id] = victim with { Health = health };
            Events.Add(new Damaged(Tick, actor.Id, victim.Id, skillId, damage, health));
            if (health > 0)
            {
                return;
            }

            Events.Add(new Defeated(Tick, victim.Id, actor.Id));
            if (actor.Kind == Kind.Character)
            {
                Gain(all[actor.Id], rules.Formulas.Reward(victim.Reward, victim.Level, actor.Level));
            }
        }

        private void Gain(Combatant actor, BigInteger amount)
        {
            if (amount.Sign <= 0)
            {
                return;
            }

            all[actor.Id] = Award(rules, actor, amount, Tick, path, Events);
        }

        private ItemDefinition Owned(Combatant actor, string itemId)
        {
            if (!actor.Inventory.Contains(itemId, StringComparer.Ordinal))
            {
                throw Fail(RpgError.ItemNotInInventory, $"{path}/item");
            }

            var item = rules.Items[itemId];
            return actor.Level >= item.RequiredLevel ? item : throw Fail(RpgError.LevelTooLow, $"{path}/item");
        }

        private void Wear(Combatant actor, string itemId)
        {
            var item = Owned(actor, itemId);
            if (item.Slot == Slot.Consumable)
            {
                throw Fail(RpgError.WrongSlot, $"{path}/item");
            }

            var inventory = Without(actor.Inventory, itemId);
            var previous = actor.Equipment[item.Slot];
            if (previous is not null)
            {
                inventory.Add(previous);
                Events.Add(new Unequipped(Tick, actor.Id, previous, item.Slot));
            }

            Settle(actor with { Equipment = actor.Equipment.With(item.Slot, itemId), Inventory = inventory });
            Events.Add(new Equipped(Tick, actor.Id, itemId, item.Slot));
        }

        private void TakeOff(Combatant actor, Slot slot)
        {
            var item = actor.Equipment[slot] ?? throw Fail(RpgError.SlotEmpty, $"{path}/slot");
            if (actor.Inventory.Count >= MaxInventory)
            {
                throw Fail(RpgError.InventoryFull, path);
            }

            Settle(actor with { Equipment = actor.Equipment.With(slot, null), Inventory = [.. actor.Inventory, item] });
            Events.Add(new Unequipped(Tick, actor.Id, item, slot));
        }

        /// <summary>Recalcula os máximos e reduz vida e energia que passarem deles.</summary>
        private void Settle(Combatant actor)
        {
            var derived = Derive(rules, actor, path);
            all[actor.Id] = actor with
            {
                Health = Math.Min(actor.Health, derived.MaxHealth),
                Energy = Math.Min(actor.Energy, derived.MaxEnergy),
            };
        }

        private void Consume(Combatant actor, string itemId)
        {
            var item = Owned(actor, itemId);
            if (item.Slot != Slot.Consumable)
            {
                throw Fail(RpgError.WrongSlot, $"{path}/item");
            }

            var derived = Derive(rules, actor, path);
            var health = (long)BigInteger.Min(derived.MaxHealth, (BigInteger)actor.Health + item.Effects.Health);
            var energy = (long)BigInteger.Min(derived.MaxEnergy, (BigInteger)actor.Energy + item.Effects.Energy);
            all[actor.Id] = actor with { Health = health, Energy = energy, Inventory = Without(actor.Inventory, itemId) };
            Events.Add(new Used(Tick, actor.Id, itemId, health, energy));
        }

        private static List<string> Without(IReadOnlyList<string> inventory, string itemId)
        {
            var copy = inventory.ToList();
            copy.RemoveAt(copy.FindIndex(i => i == itemId));
            return copy;
        }
    }
}
