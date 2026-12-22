using System.Text;
using System.Text.Json.Nodes;
using Rea.Contracts;
using Rea.Core.Rpg;
using Rea.Core.Spatial;
using Xunit;

namespace Rea.Core.Tests;

/// <summary>LOTE-047-B: habilidades e efeitos no Core, só por configuração. Parâmetros EXPERIMENTAIS.</summary>
public sealed class AbilityTests
{
    private const long M = Motion.Unit;

    private static JsonObject Box(double x0, double y0, double x1, double y1) => new()
    {
        ["x0"] = (long)(x0 * M), ["y0"] = (long)(y0 * M), ["x1"] = (long)(x1 * M), ["y1"] = (long)(y1 * M),
        ["axis"] = "none", ["h0"] = 3 * M, ["h1"] = 3 * M,
    };

    private static JsonObject Skill(string id, string target, double range, string effects, int cast = 10, int recovery = 6, int cooldown = 60, long cost = 3,
        double radius = 0, long level = 1, bool learned = true, bool approachSelectedTarget = false, double approachMargin = 0) => new()
        {
            ["id"] = id, ["name"] = "Nome " + id, ["description"] = "Descrição.", ["level"] = level, ["learned"] = learned, ["cost"] = cost, ["cast"] = cast,
            ["recovery"] = recovery, ["cooldown"] = cooldown, ["target"] = target, ["range"] = (long)(range * M), ["radius"] = (long)(radius * M),
            ["effects"] = JsonNode.Parse(effects), ["animation"] = "cast", ["visual"] = id, ["approachSelectedTarget"] = approachSelectedTarget,
            ["approachMargin"] = (long)(approachMargin * M),
        };

    private static JsonArray Catalog() => new(
        Skill("blow", "enemy", 1.6, """[{"kind":"damage","power":200}]"""),
        Skill("bolt-x", "enemy", 8, """[{"kind":"damage","power":200}]""", cast: 30),
        Skill("flash", "enemy", 8, """[{"kind":"damage","power":50}]""", cast: 0),
        Skill("nova", "self", 0, """[{"kind":"damage","power":100}]""", radius: 3),
        Skill("shock-wave", "self", 0, """[{"kind":"damage","power":100}]""", radius: 3.5, approachSelectedTarget: true, approachMargin: 1),
        Skill("blast", "enemy", 8, """[{"kind":"damage","power":100}]""", radius: 3),
        Skill("heal", "self", 0, """[{"kind":"heal","power":400}]""", cooldown: 0),
        Skill("guard", "self", 0, """[{"kind":"buff","stat":"defense","power":100,"duration":50,"stacks":1},{"kind":"buff","stat":"attack","power":50,"duration":50,"stacks":1}]""", cast: 0, cooldown: 0),
        Skill("curse", "enemy", 8, """[{"kind":"debuff","stat":"attack","power":60,"duration":100,"stacks":2}]""", cast: 0, recovery: 1, cooldown: 0, cost: 0),
        Skill("wound", "enemy", 8, """[{"kind":"dot","power":100,"duration":90,"period":30,"stacks":2}]""", cast: 0, recovery: 1, cooldown: 0, cost: 0),
        Skill("veteran", "self", 0, """[{"kind":"heal","power":1}]""", level: 2),
        Skill("secret", "self", 0, """[{"kind":"heal","power":1}]"""),
        Skill("common", "self", 0, """[{"kind":"heal","power":1}]""", learned: false),
        Skill("priceless", "self", 0, """[{"kind":"heal","power":1}]""", cost: 1000));

    private sealed record Creature(string Id, double X, double Y, string Profile = "passive", long Vitality = 1000, long Respawn = 90);

    /// <summary>Cenário 0.7.0 de 24 × 24 m. O herói aprendeu tudo, menos <c>secret</c> e <c>common</c>.</summary>
    private static JsonObject Document(double hx, double hy, Creature[] creatures, params JsonObject[] surfaces)
    {
        var document = JsonNode.Parse(File.ReadAllBytes(Path.Combine(AppContext.BaseDirectory, "fixtures", "valid/terrain-idle.json")))!.AsObject();
        document["version"] = "0.7.0";
        document["attacks"] = new JsonArray(new JsonObject
        {
            ["id"] = "slash", ["style"] = "melee", ["windup"] = 8, ["recovery"] = 10, ["interval"] = 30, ["range"] = 1_800_000,
        });
        var catalog = Catalog();
        document["abilities"] = new JsonObject { ["id"] = "test", ["version"] = "0.1.0", ["entries"] = catalog };
        document["world"] = new JsonObject { ["width"] = 24, ["height"] = 24 };
        document["terrain"]!["surfaces"] = new JsonArray([.. surfaces.Select(s => s.DeepClone())]);
        var entities = document["entities"]!.AsArray();
        var (hero, template) = (entities[0]!.DeepClone().AsObject(), entities[1]!.DeepClone().AsObject());
        hero["x"] = (long)(hx * M);
        hero["y"] = (long)(hy * M);
        hero["attacks"] = new JsonArray("slash");
        hero["abilities"] = new JsonArray([.. catalog.Select(a => (string)a!["id"]!).Where(id => id is not ("secret" or "common")).Select(id => (JsonNode)id)]);
        var list = new JsonArray(hero);
        foreach (var c in creatures)
        {
            var entity = template.DeepClone().AsObject();
            (entity["id"], entity["x"], entity["y"]) = (c.Id, (long)(c.X * M), (long)(c.Y * M));
            entity["attributes"]!["vitality"] = c.Vitality;
            entity["attributes"]!["agility"] = 0;
            entity["behavior"] = new JsonObject
            {
                ["profile"] = c.Profile, ["perception"] = 6 * M, ["attackRange"] = M * 3 / 2, ["patrol"] = 0, ["leash"] = 12 * M, ["respawn"] = c.Respawn,
            };
            entity["attacks"] = new JsonArray("slash");
            entity["abilities"] = new JsonArray();
            list.Add((JsonNode)entity);
        }

        document["entities"] = list;
        return document;
    }

    private static byte[] Bytes(JsonObject document) => Encoding.UTF8.GetBytes(document.ToJsonString());

    private static SpatialSession World(double hx, double hy, Creature[] creatures, params JsonObject[] surfaces) =>
        SpatialSession.Start(Bytes(Document(hx, hy, creatures, surfaces)));

    private static SpatialSession Near(params Creature[] more) => World(5, 5, [new("slime", 6.2, 5), .. more]);

    private static Combatant Of(SpatialSession s, string id) => s.State.Combatants[Field.Find(s.State, id)];

    private static Fighter FighterOf(SpatialSession s, string id) => s.State.Fighters![Field.Find(s.State, id)];

    private static Derived Stats(SpatialSession s, string id) => Battle.Derive(s.Rules.Combat, Of(s, id), "");

    private static List<RpgEvent> Run(SpatialSession s, int ticks)
    {
        var events = new List<RpgEvent>();
        for (var i = 0; i < ticks; i++)
        {
            events.AddRange(s.Tick());
        }

        return events;
    }

    private static List<RpgEvent> Use(SpatialSession s, string ability, int ticks = 1, string? target = null)
    {
        if (target is not null)
        {
            s.Apply(new SelectTarget("hero", target));
        }

        s.Apply(new Invoke("hero", ability));
        return Run(s, ticks);
    }

    private static RpgError Refused(Action action) => Assert.Throws<RpgViolation>(action).Error;

    private static string[] Stages(IEnumerable<RpgEvent> events) => [.. events.OfType<Invoked>().Select(e => e.Reason is null ? e.Stage : $"{e.Stage}:{e.Reason}")];

    private static long Wait(SpatialSession s) => (FighterOf(s, "hero").Cooldowns ?? []).FirstOrDefault()?.Until ?? 0;

    [Fact]
    public void A_cast_hits_only_on_its_impact_tick_and_charges_once_there()
    {
        var s = Near();
        var (energy, health) = (Of(s, "hero").Energy, Of(s, "slime").Health);
        var before = Use(s, "blow", 10, "slime");
        Assert.Equal(["windup"], Stages(before));
        Assert.Equal((energy, health, 0L), (Of(s, "hero").Energy, Of(s, "slime").Health, Wait(s)));
        var impact = Run(s, 1);
        Assert.Equal(["impact"], Stages(impact));
        var hit = Assert.Single(impact.OfType<Damaged>());
        Assert.Equal(("blow", health - hit.Amount, energy - 3, 70L), (hit.SkillId, Of(s, "slime").Health, Of(s, "hero").Energy, Wait(s)));

        // Uma vez por comando: depois dele, mais nada acontece.
        Assert.Empty(Run(s, 200));
        Assert.Equal(energy - 3, Of(s, "hero").Energy);
        Assert.Equal((Stage.None, 0), (FighterOf(s, "hero").Stage, FighterOf(s, "hero").Cooldowns!.Count));
    }

    [Fact]
    public void An_instant_ability_lands_on_the_tick_of_the_command()
    {
        var s = Near();
        var events = Use(s, "flash", target: "slime");
        Assert.Equal(["impact"], Stages(events));
        Assert.Single(events.OfType<Damaged>());
    }

    [Fact]
    public void The_damage_is_the_old_formula_with_the_power_of_the_ability()
    {
        var s = Near();
        var (attack, defense) = (Stats(s, "hero").Attack, Stats(s, "slime").Defense);
        var roll = new SplitMix64(s.State.Random).NextBelow(21);
        var hit = Assert.Single(Use(s, "flash", target: "slime").OfType<Damaged>());
        Assert.Equal((long)new SyntheticBasicV1().Damage(attack, defense, 50, roll), hit.Amount);
    }

    [Fact]
    public void Requirements_are_checked_on_the_command_and_cost_nothing()
    {
        var s = Near();
        Assert.Equal(RpgError.NoTarget, Refused(() => s.Apply(new Invoke("hero", "blow"))));
        Assert.Equal(RpgError.AbilityNotKnown, Refused(() => s.Apply(new Invoke("hero", "secret"))));
        Assert.Equal(RpgError.AbilityNotKnown, Refused(() => s.Apply(new Invoke("hero", "none"))));
        Assert.Equal(RpgError.LevelTooLow, Refused(() => s.Apply(new Invoke("hero", "veteran"))));
        Assert.Equal(RpgError.NotEnoughEnergy, Refused(() => s.Apply(new Invoke("hero", "priceless"))));
        Assert.Equal(["impact"], Stages(Use(s, "common", 11)).TakeLast(1)); // não exige aprendizado
        Run(s, 10);
        Use(s, "flash", target: "slime");
        Run(s, 10);
        var energy = Of(s, "hero").Energy;
        Assert.Equal(RpgError.OnCooldown, Refused(() => s.Apply(new Invoke("hero", "flash"))));
        Assert.Equal((energy, 0), (Of(s, "hero").Energy, s.Events.OfType<Invoked>().Count(e => e.Stage == "cancelled")));
        var far = World(1, 1, [new("slime", 23, 23)]);
        Assert.Equal(RpgError.OutOfRange, Refused(() => Use(far, "flash", target: "slime")));
    }

    [Fact]
    public void Leveling_up_unlocks_an_ability()
    {
        var document = Document(5, 5, [new("slime", 6.2, 5, Vitality: 1)]);
        document["entities"]![0]!["attributes"]!["strength"] = 5000;
        var s = SpatialSession.Start(Bytes(document));
        Assert.Equal(RpgError.LevelTooLow, Refused(() => s.Apply(new Invoke("hero", "veteran"))));
        Assert.Single(Use(s, "flash", target: "slime").OfType<LeveledUp>());
        Assert.Equal(["windup", "impact"], Stages(Use(s, "veteran", 20)));
    }

    [Theory]
    [InlineData("steer", "moved")]
    [InlineData("stop", "stopped")]
    [InlineData("jump", "jumped")]
    [InlineData("cancel", "cancelled")]
    public void Interrupting_the_cast_costs_nothing_and_starts_no_cooldown(string how, string reason)
    {
        var s = Near();
        var (energy, health) = (Of(s, "hero").Energy, Of(s, "slime").Health);
        Use(s, "blow", 5, "slime");
        var cut = s.Apply(how switch { "steer" => new Steer("hero", 128), "stop" => new Stop("hero"), "jump" => new Jump("hero"), _ => new Cancel("hero") });
        Assert.Equal([$"cancelled:{reason}"], Stages(cut));
        Assert.Empty(Run(s, 60).OfType<Damaged>());
        Assert.Equal((energy, health, 0L), (Of(s, "hero").Energy, Of(s, "slime").Health, Wait(s)));
        Assert.Null(FighterOf(s, "hero").Order);
    }

    [Fact]
    public void Repeating_the_command_never_casts_or_charges_twice()
    {
        var s = World(5, 5, [new("slime", 14, 5)]);
        s.Apply(new SelectTarget("hero", "slime"));
        for (var i = 0; i < 5; i++)
        {
            s.Apply(new Invoke("hero", "bolt-x"));
        }

        var energy = Of(s, "hero").Energy;
        var events = Run(s, 1);
        while (FighterOf(s, "hero").Stage != Stage.Windup)
        {
            s.Apply(new Invoke("hero", "bolt-x"));
            events.AddRange(Run(s, 1));
        }

        Assert.Equal(RpgError.NotReady, Refused(() => s.Apply(new Invoke("hero", "bolt-x"))));
        events.AddRange(Run(s, 300));
        Assert.Equal(["windup", "impact"], Stages(events));
        Assert.Equal(energy - 3, Of(s, "hero").Energy);
        Assert.Single(events.OfType<Spent>());
    }

    [Fact]
    public void Out_of_range_it_approaches_on_its_own_and_then_casts()
    {
        var s = World(3, 10, [new("slime", 14, 10)], Box(8, 8, 8.4, 12));
        var events = Use(s, "blow", 400, "slime");
        Assert.Equal(["windup", "impact"], Stages(events));
        Assert.True(s.State.Bodies[Field.Find(s.State, "hero")].X > 12 * M);
        Assert.False(s.State.Bodies[Field.Find(s.State, "hero")].Moving);
    }

    [Fact]
    public void A_hybrid_area_is_self_centred_without_a_selection_and_approaches_a_selected_enemy()
    {
        var immediate = World(5, 5, [new("near", 6.2, 5)]);
        var health = Of(immediate, "near").Health;
        var here = Use(immediate, "shock-wave", 30);
        Assert.Equal(["windup", "impact"], Stages(here));
        Assert.Equal(health - Assert.Single(here.OfType<Damaged>()).Amount, Of(immediate, "near").Health);
        Assert.Equal(5 * M, immediate.State.Bodies[Field.Find(immediate.State, "hero")].X);

        var distant = World(3, 10, [new("far", 14, 10)], Box(8, 8, 8.4, 12));
        var events = Use(distant, "shock-wave", 400, "far");
        Assert.Equal(["windup", "impact"], Stages(events));
        Assert.Equal("far", Assert.Single(events.OfType<Damaged>()).TargetId);
        Assert.True(distant.State.Bodies[Field.Find(distant.State, "hero")].X > 10 * M);
    }

    [Fact]
    public void A_wall_protects_from_a_target_and_from_an_area()
    {
        var wall = Box(6.8, 0, 7.2, 24);
        var s = World(6.4, 10, [new("behind", 7.6, 10), new("beside", 6.4, 11.5)], wall);
        Assert.Empty(Use(s, "flash", 200, "behind").OfType<Damaged>());
        Assert.Equal("unreachable", Assert.Single(s.Events.OfType<Disengaged>()).Reason);
        Assert.Equal("beside", Assert.Single(Use(s, "nova", 12).OfType<Damaged>()).TargetId);
        Assert.Equal("beside", Assert.Single(Use(s, "blast", 20, "beside").OfType<Damaged>()).TargetId); // em volta do alvo, também
    }

    [Fact]
    public void An_area_hits_every_enemy_inside_once_and_nobody_outside()
    {
        var s = World(10, 10, [new("a", 11.2, 10), new("b", 10, 12.9), new("c", 8, 10), new("far", 13.1, 10)]);
        var hits = Use(s, "nova", 12).OfType<Damaged>().Select(e => e.TargetId);
        Assert.Equal(["a", "b", "c"], hits);
        var around = Use(s, "blast", 20, "far").OfType<Damaged>().Select(e => e.TargetId);
        Assert.Equal(["a", "far"], around); // o centro é o alvo
        var alone = World(10, 10, [new("far", 20, 20)]);
        var energy = Of(alone, "hero").Energy;
        Assert.Equal(["windup", "impact"], Stages(Use(alone, "nova", 12)));
        Assert.Equal(energy - 3, Of(alone, "hero").Energy);
    }

    [Fact]
    public void Healing_never_passes_the_maximum()
    {
        var s = Near();
        var full = Of(s, "hero").Health;
        Use(s, "heal", 12);
        Assert.Equal(full, Of(s, "hero").Health);
        Assert.Single(s.Events.OfType<Healed>());
    }

    [Fact]
    public void Modifiers_change_the_derived_values_for_exactly_their_duration_and_do_not_pile_up()
    {
        var s = Near();
        var plain = Stats(s, "hero");
        Use(s, "guard");
        Assert.Equal((plain.Defense * 2, (long)Numeric.DivideHalfUp(plain.Attack * 150, 100)), (Stats(s, "hero").Defense, Stats(s, "hero").Attack));
        Run(s, 20);
        Use(s, "guard"); // renova: prazo inteiro de novo, sem dobrar
        Assert.Equal(plain.Defense * 2, Stats(s, "hero").Defense);
        Assert.Equal(21 + 50, Of(s, "hero").Effects![0].Until);
        Run(s, 49);
        Assert.Equal(2, Of(s, "hero").Effects!.Count);
        Assert.Equal(2, Run(s, 1).OfType<Faded>().Count());
        Assert.Equal(plain, Stats(s, "hero"));
    }

    [Fact]
    public void A_debuff_stacks_up_to_its_limit_and_never_below_zero()
    {
        var s = Near();
        var plain = Stats(s, "slime").Attack;
        Use(s, "curse", 3, "slime");
        Assert.Equal((long)Numeric.DivideHalfUp(plain * 40, 100), Stats(s, "slime").Attack);
        for (var i = 0; i < 3; i++)
        {
            Use(s, "curse", 3);
        }

        Assert.Equal((2, 0L), (Assert.Single(Of(s, "slime").Effects!).Stacks, Stats(s, "slime").Attack));
        Run(s, 100);
        Assert.Equal((0, plain), (Of(s, "slime").Effects!.Count, Stats(s, "slime").Attack));
    }

    [Fact]
    public void Periodic_damage_pulses_on_its_period_and_ends_on_its_last_pulse()
    {
        var s = Near();
        var events = Use(s, "wound", 100, "slime");
        Assert.Equal([31L, 61L, 91L], events.OfType<Damaged>().Select(e => e.Tick));
        Assert.Equal(91, Assert.Single(events.OfType<Faded>()).Tick);
    }

    [Fact]
    public void Renewing_periodic_damage_neither_delays_nor_hurries_the_next_pulse()
    {
        var s = Near();
        Use(s, "wound", 20, "slime");
        Use(s, "wound", 100);
        Assert.Equal([31L, 61L, 91L], s.Events.OfType<Damaged>().Select(e => e.Tick)); // o segundo prazo vai até 110
        Assert.Equal(111, Assert.Single(s.Events.OfType<Faded>()).Tick);
        Assert.Equal(2, s.Events.OfType<Affected>().Last().Stacks);
    }

    [Fact]
    public void Old_effects_and_casts_never_reach_the_next_life_and_the_reward_comes_once()
    {
        var document = Document(5, 5, [new("slime", 6.2, 5, Vitality: 0, Respawn: 5)]);
        document["entities"]![0]!["attributes"]!["strength"] = 30; // ataque 63: três golpes
        var s = SpatialSession.Start(Bytes(document));
        Use(s, "curse", 3, "slime");
        Use(s, "wound", 20);
        s.Apply(new Invoke("hero", "bolt-x")); // o pulso do tick 33 derruba durante a conjuração, que acaba depois de ressurgir
        var events = Run(s, 100);
        Assert.Single(events.OfType<Defeated>());
        Assert.Single(events.OfType<Respawned>());
        Assert.Single(events.OfType<Gained>());
        Assert.Equal(["windup", "miss:respawned"], Stages(events));
        Assert.Equal((Stats(s, "slime").MaxHealth, 0), (Of(s, "slime").Health, Of(s, "slime").Effects!.Count));
        Assert.DoesNotContain(events, e => e is Spent);
    }

    [Fact]
    public void Periodic_damage_ends_with_whoever_applied_it()
    {
        var document = Document(5, 5, [new("slime", 6.2, 5, "reactive")]);
        document["entities"]![1]!["attributes"]!["strength"] = 5000;
        var s = SpatialSession.Start(Bytes(document));
        var events = Use(s, "wound", 100, "slime");
        Assert.Equal("hero", Assert.Single(events.OfType<Defeated>()).EntityId);
        Assert.DoesNotContain(events.OfType<Damaged>(), e => e.EntityId == "hero"); // caiu antes do primeiro pulso
        Assert.Empty(Of(s, "slime").Effects!);
    }

    /// <summary>Achado pela comparação aleatória com o replay independente: parado e sem ordem, quem caía guardava as recargas.</summary>
    [Fact]
    public void Whoever_falls_while_idle_loses_effects_and_cooldowns()
    {
        var document = Document(5, 5, [new("slime", 6.2, 5, "aggressive")]);
        document["entities"]![1]!["attributes"]!["strength"] = 5000;
        var s = SpatialSession.Start(Bytes(document));
        Use(s, "flash", target: "slime");
        Run(s, 60);
        Assert.False(Of(s, "hero").Alive);
        Assert.Empty(Of(s, "hero").Effects!);
        Assert.Empty(FighterOf(s, "hero").Cooldowns ?? []);
    }

    [Fact]
    public void Harm_without_damage_also_provokes_a_reactive_creature()
    {
        var s = World(5, 5, [new("slime", 9, 5, "reactive")]);
        Use(s, "curse", target: "slime");
        Assert.Equal("hero", Of(s, "slime").Target);
    }

    [Fact]
    public void An_ability_goes_between_two_basic_attacks_and_the_order_continues()
    {
        var s = Near();
        s.Apply(new SelectTarget("hero", "slime"));
        s.Apply(new Engage("hero", "slash"));
        Run(s, 3);
        s.Apply(new Invoke("hero", "blow"));
        s.Apply(new Invoke("hero", "guard")); // o último pedido pendente vale
        var events = Run(s, 120);
        Assert.Equal(["impact"], Stages(events));
        Assert.True(events.OfType<Swung>().Count(e => e.Stage == "impact" && e.EntityId == "hero") >= 4);
        Assert.Equal("slash", FighterOf(s, "hero").Order!.Attack);
        Assert.Null(FighterOf(s, "hero").Order!.Ability);
    }

    [Fact]
    public void A_target_that_leaves_range_during_windup_is_approached_again_without_duplicate_cost()
    {
        var s = World(5, 5, [new("slime", 6.2, 5)]);
        var energy = Of(s, "hero").Energy;
        Use(s, "blow", 5, "slime");
        var session = s.State;
        var at = Field.Find(session, "slime");
        Body[] bodies = [.. session.Bodies];
        bodies[at] = bodies[at] with { X = 10 * M };
        var events = new List<RpgEvent>();
        var state = session with { Bodies = bodies };
        for (var i = 0; i < 400 && !events.OfType<Invoked>().Any(e => e.Stage == "impact"); i++)
        {
            state = Field.Advance(s.Rules, state, events);
        }

        Assert.Equal(["miss:range", "windup", "impact"], Stages(events));
        Assert.Equal((energy - 3, 1), (state.Combatants[0].Energy, (state.Fighters![0].Cooldowns ?? []).Count));
    }

    [Fact]
    public void A_new_ability_is_only_data_and_older_versions_refuse_it()
    {
        var document = Document(5, 5, [new("slime", 6.2, 5)]);
        document["abilities"]!["entries"]!.AsArray().Add(Skill("drain", "enemy", 5,
            """[{"kind":"damage","power":80},{"kind":"heal","power":50},{"kind":"dot","power":10,"duration":20,"period":10,"stacks":1}]""", learned: false));
        var s = SpatialSession.Start(Bytes(document));
        var events = Use(s, "drain", 40, "slime");
        Assert.Equal(3, events.OfType<Damaged>().Count());
        Assert.Equal("hero", Assert.Single(events.OfType<Healed>()).EntityId);

        document["version"] = "0.6.0";
        Assert.Throws<ContractViolation>(() => SpatialSession.Start(Bytes(document)));
    }

    [Fact]
    public void Presentation_fields_change_no_rule()
    {
        var plain = Near();
        var document = Document(5, 5, [new("slime", 6.2, 5)]);
        foreach (var entry in document["abilities"]!["entries"]!.AsArray())
        {
            (entry!["name"], entry["description"], entry["animation"], entry["visual"]) = ("Outro", "Outra.", "other", "other");
        }

        var painted = SpatialSession.Start(Bytes(document));
        foreach (var s in new[] { plain, painted })
        {
            Use(s, "blow", 30, "slime");
            Use(s, "wound", 60);
        }

        Assert.Equal(plain.Result(), painted.Result());
    }
}
