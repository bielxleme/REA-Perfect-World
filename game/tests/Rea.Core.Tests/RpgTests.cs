using System.Globalization;
using System.Numerics;
using System.Text;
using Rea.Contracts;
using Rea.Core.Rpg;
using Xunit;

namespace Rea.Core.Tests;

/// <summary>B2 (LOTE-038): regras, fórmulas EXPERIMENTAL, limites numéricos e determinismo.</summary>
public sealed class RpgTests
{
    private static readonly SyntheticBasicV1 Basic = new();

    private static byte[] Read(string file) => File.ReadAllBytes(Path.Combine(AppContext.BaseDirectory, "fixtures", file));

    private static RpgScenario Battle1() => ScenarioCodecV2.Parse(Read("valid/battle.json"));

    private static BigInteger Big(string text) => BigInteger.Parse(text, CultureInfo.InvariantCulture);

    private static CombatantSpec Spec(string id, Kind kind, int x, int y, string experience = "0", string reward = "0") =>
        new(id, kind, x, y, Big(experience), new Attributes(1, 1, 1, 1), [], [], Big(reward));

    private static RpgScenario Small(params RpgCommand[] commands) => new(
        1,
        new World(10, 10),
        new FormulaRef("rea.synthetic.basic", "1.0.0"),
        [],
        [],
        [Spec("hero", Kind.Character, 5, 5), Spec("b-slime", Kind.Creature, 7, 5, reward: "1"), Spec("a-slime", Kind.Creature, 3, 5, reward: "1")],
        commands);

    private static RpgError Error(Action action) => Assert.Throws<RpgViolation>(action).Error;

    [Theory]
    [InlineData(5, 2, 3)]
    [InlineData(4, 2, 2)]
    [InlineData(7, 3, 2)]
    [InlineData(8, 3, 3)]
    [InlineData(1, 2, 1)]
    [InlineData(1, 3, 0)]
    [InlineData(0, 7, 0)]
    public void Division_rounds_half_up(long numerator, long denominator, long expected) =>
        Assert.Equal(new BigInteger(expected), Numeric.DivideHalfUp(numerator, denominator));

    [Fact]
    public void Cube_root_is_exact_far_beyond_int64()
    {
        var big = BigInteger.Pow(10, 300) + 7;
        foreach (var n in new[] { BigInteger.Zero, 1, 7, 8, 26, 27, long.MaxValue, BigInteger.Pow(big, 3), BigInteger.Pow(big, 3) - 1 })
        {
            var root = Numeric.CubeRoot(n);
            Assert.True(BigInteger.Pow(root, 3) <= n && BigInteger.Pow(root + 1, 3) > n, n.ToString(CultureInfo.InvariantCulture));
        }
    }

    [Fact]
    public void Level_and_experience_thresholds_are_inverse()
    {
        Assert.Equal([1, 1, 2, 2, 3, 3, 4], new[] { 0, 99, 100, 799, 800, 2699, 2700 }.Select(x => (int)Basic.LevelFor(x)));
        foreach (var level in new[] { BigInteger.One, 2, 1000, long.MaxValue, BigInteger.Pow(10, 100) })
        {
            var threshold = Basic.ExperienceForLevel(level);
            Assert.Equal(level, Basic.LevelFor(threshold));
            if (level > 1)
            {
                Assert.Equal(level - 1, Basic.LevelFor(threshold - 1));
            }
        }
    }

    [Fact]
    public void Basic_formulas_match_their_specification()
    {
        var a = new Attributes(5, 4, 3, 2);
        Assert.Equal(new BigInteger(50 + 40 + 10), Basic.MaxHealth(3, a));
        Assert.Equal(new BigInteger(20 + 10 + 4), Basic.MaxEnergy(3, a));
        Assert.Equal(new BigInteger(10 + 3 + 2 + 6), Basic.Attack(3, a, 6));
        Assert.Equal(new BigInteger(4 + 3 + 4), Basic.Defense(3, a, 4));
        Assert.Equal(Numeric.DivideHalfUp(21 * 900 * 100, 100 * 102), Basic.Damage(21, 2, 900, 10));
        Assert.Equal(BigInteger.One, Basic.Damage(1, 1_000_000, 1, 0));
        Assert.Equal(Numeric.DivideHalfUp(((2 * 2) + 2) * 150, 100), Basic.Heal(3, a, 150));
        Assert.Equal("EXPERIMENTAL", ((IFormulaSet)Basic).Status);
    }

    [Fact]
    public void Int64_conversion_is_checked_at_both_ends()
    {
        Assert.Equal(long.MaxValue, Numeric.ToInt64(long.MaxValue, "/x"));
        Assert.Equal(long.MinValue, Numeric.ToInt64(long.MinValue, "/x"));
        Assert.Equal(RpgError.NumericOverflow, Error(() => Numeric.ToInt64((BigInteger)long.MaxValue + 1, "/x")));
        Assert.Equal(RpgError.NumericOverflow, Error(() => Numeric.Add(long.MaxValue, 1, "/x")));
        Assert.Equal(RpgError.NumericOverflow, Error(() => new Attributes(long.MaxValue, 0, 0, 0).Plus(new ItemEffects(Strength: 1), "/x")));
    }

    [Fact]
    public void Battle_fixture_runs_the_whole_script()
    {
        var outcome = Battle.Run(Battle1());
        var hero = outcome.State.Combatants.Single(c => c.Id == "hero");

        Assert.Equal(15, outcome.State.Tick);
        Assert.Equal(new BigInteger(820), hero.Experience);
        Assert.Equal(new BigInteger(3), hero.Level);
        Assert.All(outcome.State.Combatants.Where(c => c.Kind == Kind.Creature), c => Assert.False(c.Alive));
        Assert.Equal(2, outcome.Events.OfType<LeveledUp>().Count());
        Assert.Equal(["slime-a", "slime-b"], outcome.Events.OfType<Defeated>().Select(d => d.EntityId));
        Assert.Equal(new Equipment(null, "padded-vest", "lucky-charm"), hero.Equipment);
        Assert.Equal(["tonic", "short-blade"], hero.Inventory);
    }

    [Fact]
    public void Same_input_gives_identical_bytes_across_runs_and_cultures()
    {
        var first = ResultCodec.Execute(Read("valid/battle.json")).Document;
        var previous = CultureInfo.CurrentCulture;
        try
        {
            var odd = (CultureInfo)CultureInfo.InvariantCulture.Clone();
            odd.NumberFormat.NegativeSign = "~";
            odd.NumberFormat.NumberGroupSeparator = "_";
            CultureInfo.CurrentCulture = odd;
            for (var i = 0; i < 50; i++)
            {
                Assert.Equal(first, ResultCodec.Execute(Read("valid/battle.json")).Document);
            }
        }
        finally
        {
            CultureInfo.CurrentCulture = previous;
        }
    }

    [Fact]
    public void Battle_fixture_matches_the_committed_golden_result()
    {
        var (accepted, document) = ResultCodec.Execute(Read("valid/battle.json"));

        Assert.True(accepted);
        Assert.Equal(Encoding.UTF8.GetString(Read("valid/battle.result.json")).TrimEnd('\n'), Encoding.UTF8.GetString(document));
    }

    [Fact]
    public void Integral_float_power_gives_the_same_result() =>
        Assert.Equal(ResultCodec.Execute(Read("valid/battle.json")).Document, ResultCodec.Execute(Read("valid/battle-integral-power.json")).Document);

    [Fact]
    public void Resuming_from_any_saved_state_gives_the_same_end()
    {
        var scenario = Battle1();
        var whole = Battle.Run(scenario);
        for (var cut = 0; cut <= scenario.Commands.Count; cut++)
        {
            var (rules, state) = Battle.Start(scenario);
            var events = new List<RpgEvent>();
            for (var i = 0; i < cut; i++)
            {
                (state, var produced) = Battle.Step(rules, state, scenario.Commands[i], i);
                events.AddRange(produced);
            }

            // "Persistência": só o BattleState atravessa o corte (tick, estado do PRNG, entidades).
            var saved = new BattleState(state.Tick, state.Random, [.. state.Combatants]);
            var (rules2, _) = Battle.Start(scenario);
            for (var i = cut; i < scenario.Commands.Count; i++)
            {
                (saved, var produced) = Battle.Step(rules2, saved, scenario.Commands[i], i);
                events.AddRange(produced);
            }

            Assert.Equal(whole.State.Tick, saved.Tick);
            Assert.Equal(whole.State.Random, saved.Random);
            Assert.Equal(whole.Events, events);
            Assert.Equal(ResultCodecV2.Ok(rules, whole.State, whole.Events), ResultCodecV2.Ok(rules2, saved, events));
        }
    }

    [Fact]
    public void Step_does_not_change_the_state_it_receives()
    {
        var scenario = Battle1();
        var (rules, state) = Battle.Start(scenario);
        var before = ResultCodecV2.Ok(rules, state, []);
        Battle.Step(rules, state, scenario.Commands[0], 0);
        Assert.Equal(before, ResultCodecV2.Ok(rules, state, []));
    }

    [Fact]
    public void Nearest_target_breaks_ties_by_ordinal_id()
    {
        var outcome = Battle.Run(Small(new SelectNearest("hero")));
        Assert.Equal("a-slime", outcome.State.Combatants.Single(c => c.Id == "hero").Target);
    }

    [Fact]
    public void Nearest_target_ignores_the_same_kind()
    {
        var scenario = Small(new SelectNearest("hero")) with
        {
            Entities = [Spec("hero", Kind.Character, 0, 0), Spec("ally", Kind.Character, 1, 1)],
        };
        Assert.Equal(RpgError.NoTarget, Error(() => Battle.Run(scenario)));
    }

    [Fact]
    public void Level_has_no_artificial_ceiling_with_a_plugged_formula_set()
    {
        var flat = new FlatFormulas();
        var experience = BigInteger.Pow(10, 300);
        var reward = BigInteger.Pow(10, 299);
        var scenario = Small(new SelectTarget("hero", "a-slime"), new Walk("hero", -1, 0), new Attack("hero")) with
        {
            Entities = [Spec("hero", Kind.Character, 5, 5, experience.ToString(CultureInfo.InvariantCulture)),
                        Spec("a-slime", Kind.Creature, 3, 5, reward: reward.ToString(CultureInfo.InvariantCulture))],
        };

        var outcome = Battle.Run(scenario, flat);
        var hero = outcome.State.Combatants.Single(c => c.Id == "hero");

        Assert.True(hero.Level > long.MaxValue);
        Assert.Equal(experience + reward, hero.Experience);
        Assert.Equal(flat.LevelFor(hero.Experience), hero.Level);
        Assert.Contains(outcome.Events, e => e is LeveledUp);
    }

    [Fact]
    public void Formula_sets_are_pluggable_and_versioned()
    {
        var scenario = Small(new SelectTarget("hero", "a-slime"), new Walk("hero", -1, 0), new Attack("hero"));
        var basic = Battle.Run(scenario).Events.OfType<Damaged>().Single();
        var flat = Battle.Run(scenario, new FlatFormulas()).Events.OfType<Damaged>().Single();

        Assert.Equal(1000, flat.Amount);
        Assert.NotEqual(basic.Amount, flat.Amount);
        Assert.NotNull(FormulaCatalog.Find(new FormulaRef("rea.synthetic.basic", "1.0.0")));
        Assert.Null(FormulaCatalog.Find(new FormulaRef("rea.synthetic.basic", "1.0.1")));
        Assert.Equal(RpgError.UnknownFormulas, Error(() => Battle.Run(scenario with { Formulas = new FormulaRef("rea.synthetic.basic", "2.0.0") })));
        Assert.All(FormulaCatalog.All, f => Assert.Equal("EXPERIMENTAL", f.Status));
    }

    [Fact]
    public void Inventory_full_is_refused_even_from_a_constructed_state()
    {
        var scenario = Small() with { Items = [new ItemDefinition("blade", Slot.Weapon, 1, ItemEffects.None)] };
        var (rules, state) = Battle.Start(scenario);
        var hero = state.Combatants.Single(c => c.Id == "hero") with
        {
            Equipment = new Equipment(Weapon: "blade"),
            Inventory = [.. Enumerable.Repeat("blade", Battle.MaxInventory)],
        };
        var crowded = state with { Combatants = [.. state.Combatants.Select(c => c.Id == "hero" ? hero : c)] };

        Assert.Equal(RpgError.InventoryFull, Error(() => Battle.Step(rules, crowded, new Unequip("hero", Slot.Weapon), 0)));
    }

    [Fact]
    public void Restoration_at_int64_limits_stops_at_the_maximum()
    {
        var scenario = ScenarioCodecV2.Parse(Read("valid/battle-int64-boundaries.json"));
        var (rules, state) = Battle.Start(scenario);
        var use = scenario.Commands.ToList().FindIndex(c => c is UseItem);
        for (var i = 0; i <= use; i++)
        {
            (state, _) = Battle.Step(rules, state, scenario.Commands[i], i);
        }

        var hero = state.Combatants.Single(c => c.Id == "hero");
        var derived = Battle.Derive(rules, hero, "/");
        Assert.Equal((derived.MaxHealth, derived.MaxEnergy), (hero.Health, hero.Energy));
    }

    [Fact]
    public void Refused_command_reports_the_pointer()
    {
        var error = Assert.Throws<RpgViolation>(() => Battle.Run(Small(new Walk("hero", 0, 0), new Cast("hero", "nothing"))));
        Assert.Equal((RpgError.SkillNotKnown, "/commands/1/skill"), (error.Error, error.Path));
    }

    /// <summary>Conjunto de teste: recursos fixos, dano fixo, XP = nível − 1.</summary>
    private sealed class FlatFormulas : IFormulaSet
    {
        public string Id => "test.flat";

        public string Version => "0.0.1";

        public int RollRange => 1;

        public BigInteger ExperienceForLevel(BigInteger level) => level - 1;

        public BigInteger LevelFor(BigInteger experience) => experience + 1;

        public BigInteger MaxHealth(BigInteger level, Attributes attributes) => 1000;

        public BigInteger MaxEnergy(BigInteger level, Attributes attributes) => 10;

        public BigInteger Attack(BigInteger level, Attributes attributes, long weaponAttack) => 1;

        public BigInteger Defense(BigInteger level, Attributes attributes, long armorDefense) => 0;

        public BigInteger Damage(BigInteger attack, BigInteger defense, long power, int roll) => 1000;

        public BigInteger Heal(BigInteger level, Attributes attributes, long power) => 1;

        public BigInteger Reward(BigInteger baseReward, BigInteger victimLevel, BigInteger killerLevel) => baseReward;
    }
}
