using System.Text;
using System.Text.Json.Nodes;
using Rea.Contracts;
using Rea.Core.Rpg;
using Rea.Core.Spatial;
using Xunit;

namespace Rea.Core.Tests;

/// <summary>
/// LOTE-050-A (cenário 0.13.0): regeneração natural na mesma taxa em combate e fora dele, mudada só por modificadores de
/// <c>recovery</c>; derrota com retorno ao ponto seguro desbloqueado mais próximo, com metade da vida e sem recuperar energia,
/// recargas nem penalidades. Valores EXPERIMENTAIS da fixture: pulso a cada 30 ticks (+4 vida, +2 energia), volta em 60 ticks.
/// </summary>
public sealed class VitalityTests
{
    private const long M = 1_000_000;

    /// <summary>O pátio da fixture vitality-fight sem roteiro.</summary>
    private static JsonObject Yard(Action<JsonObject>? edit = null)
    {
        var document = JsonNode.Parse(File.ReadAllBytes(Path.Combine(AppContext.BaseDirectory, "fixtures", "valid/vitality-fight.json")))!.AsObject();
        (document["ticks"], document["commands"]) = (0, new JsonArray());
        edit?.Invoke(document);
        return document;
    }

    private static byte[] Bytes(JsonObject document) => Encoding.UTF8.GetBytes(document.ToJsonString());

    private static (SpatialRules Rules, SpatialState State) Start(JsonObject document) => Field.Start(ScenarioCodecV3.Parse(Bytes(document)));

    private static int At(SpatialState state, string id) => Field.Find(state, id);

    private static SpatialState With(SpatialState state, string id, Func<Combatant, Combatant> change)
    {
        Combatant[] combatants = [.. state.Combatants];
        combatants[At(state, id)] = change(combatants[At(state, id)]);
        return state with { Combatants = combatants };
    }

    private static SpatialState Place(SpatialState state, string id, double x, double y)
    {
        Body[] bodies = [.. state.Bodies];
        bodies[At(state, id)] = bodies[At(state, id)] with { X = (long)(x * M), Y = (long)(y * M), Moving = false };
        return state with { Bodies = bodies };
    }

    private static SpatialState Run(SpatialRules rules, SpatialState state, int ticks, List<RpgEvent> events)
    {
        for (var i = 0; i < ticks; i++)
        {
            state = Field.Advance(rules, state, events);
        }

        return state;
    }

    private static Combatant Hero(SpatialState state) => state.Combatants[At(state, "hero")];

    private static ActiveEffect Effect(SpatialRules rules, string ability, string source, long until, EffectSpec? spec = null) =>
        new(ability, 0, spec ?? rules.Repertoire!.Abilities[ability].Effects[0], source, 1, 0, 0, until);

    /// <summary>O roteiro da fixture até <paramref name="ticks"/>, numa sessão começada sem roteiro.</summary>
    private static SpatialSession Played(int ticks)
    {
        var fixture = File.ReadAllBytes(Path.Combine(AppContext.BaseDirectory, "fixtures", "valid/vitality-fight.json"));
        var script = ScenarioCodecV3.Parse(fixture).Commands;
        var s = SpatialSession.Start(Bytes(Yard()));
        for (var tick = 0; tick < ticks; tick++)
        {
            foreach (var timed in script.Where(c => c.Tick == tick))
            {
                s.Apply(timed.Command);
            }

            s.Tick();
        }

        return s;
    }

    [Fact]
    public void Characters_start_with_the_unlocked_havens_and_the_versions_are_the_new_ones()
    {
        var (rules, state) = Start(Yard());
        Assert.Equal(("0.13.0", "0.12.0"), (ResultCodecV3.VersionOf(rules), SaveCodecV2.VersionOf(rules)));
        Assert.Equal(["yard-camp", "yard-gate"], rules.Vitality!.Havens.Select(h => h.Spec.Id));
        Assert.Equal(new Vitals(0, ["yard-camp"]), Hero(state).Vitals);
        Assert.Equal(new Vitals(0, ["yard-camp"]), state.Combatants[At(state, "friend")].Vitals);
        Assert.Null(state.Combatants[At(state, "slime-a")].Vitals);
    }

    [Fact]
    public void Regeneration_pulses_at_the_same_rate_in_and_out_of_combat_and_never_passes_the_maximum()
    {
        // Um slime fraco e resistente: o combate dura os 300 ticks (sem derrota, sem subir de nível, que cura), e só os golpes dele
        // mudam a vida além da regeneração.
        var document = Yard(d =>
        {
            d["entities"]![1]!["attributes"]!["strength"] = 2;
            d["entities"]![1]!["attributes"]!["vitality"] = 200;
        });
        var (rules, start) = Start(document);
        start = With(start, "hero", c => c with { Health = 600, Energy = 10 });

        var calm = Run(rules, start, 300, []);
        Assert.Equal((600 + (10 * 4), 10 + (10 * 2)), (Hero(calm).Health, Hero(calm).Energy));

        var events = new List<RpgEvent>();
        var (fighting, _) = Field.Apply(rules, start, new SelectTarget("hero", "slime-a"), 0);
        (fighting, _) = Field.Apply(rules, fighting, new Engage("hero", "slash"), 1);
        fighting = Run(rules, fighting, 300, events);
        var taken = events.OfType<Damaged>().Where(d => d.TargetId == "hero").Sum(d => d.Amount);
        Assert.True(taken > 0, "the slime must have hit back");
        Assert.True(fighting.Combatants[At(fighting, "slime-a")].Alive);
        Assert.Equal(Hero(start).Level, Hero(fighting).Level);
        Assert.Equal((600 - taken + (10 * 4), 10 + (10 * 2)), (Hero(fighting).Health, Hero(fighting).Energy));

        // Perto do máximo, a regeneração só completa; no máximo, nada muda.
        var full = Run(rules, With(start, "hero", c => c with { Health = 1248, Energy = 319 }), 30, []);
        Assert.Equal((1250L, 320L), (Hero(full).Health, Hero(full).Energy));
        Assert.Equal(1250, Vitalities.Gain(1250, 1250, 4, null));
    }

    [Fact]
    public void Only_a_recovery_modifier_changes_the_regeneration()
    {
        var (rules, start) = Start(Yard());
        var buff = new EffectSpec(EffectKind.Buff, 100, Stat.Recovery, 600);
        var slow = new EffectSpec(EffectKind.Debuff, 60, Stat.Recovery, 600);
        var stop = new EffectSpec(EffectKind.Debuff, 100, Stat.Recovery, 600);

        long After(params ActiveEffect[] effects)
        {
            var state = With(start, "hero", c => c with { Health = 600, Effects = effects });
            return Hero(Run(rules, state, 30, [])).Health;
        }

        Assert.Equal(604, After());
        Assert.Equal(608, After(Effect(rules, "second-wind", "hero", 900, buff)));
        Assert.Equal(602, After(Effect(rules, "weaken", "slime-a", 900, slow))); // 4 × 40% = 1,6, ROUND_HALF_UP
        Assert.Equal(600, After(Effect(rules, "weaken", "slime-a", 900, stop)));
        Assert.Equal(604, After(Effect(rules, "fortify", "hero", 900))); // ataque e defesa não mexem na regeneração
    }

    [Fact]
    public void A_recovery_modifier_exists_only_with_the_vitality_block()
    {
        var old = Yard(d =>
        {
            d["version"] = "0.12.0";
            d.Remove("vitality");
        });
        Assert.Equal("/abilities/entries/9/effects/0/stat", Assert.Throws<ContractViolation>(() => ScenarioCodecV3.Parse(Bytes(old))).Path);

        var parsed = ScenarioCodecV3.Parse(Bytes(Yard()));
        var error = Assert.Throws<RpgViolation>(() => Field.Start(parsed with { Vitality = null }));
        Assert.Equal((RpgError.InvalidDefinition, "/abilities/entries/9"), (error.Error, error.Path));
        Assert.Throws<ArgumentException>(() => Field.Start(parsed with { Lore = null }));
    }

    [Fact]
    public void Defeat_returns_at_the_nearest_unlocked_haven_after_the_delay_with_half_life_and_nothing_else_recovered()
    {
        // A fixture: o slime-a derruba o herói no tick 34 (evento), com o reforço e a recarga do Fortificação em vigor.
        var s = Played(34);
        var fallen = Hero(s.State);
        Assert.False(fallen.Alive);
        Assert.Equal(94, fallen.Vitals!.Revive);
        Assert.Contains(fallen.Effects!, e => e.Ability == "fortify");
        var fighter = s.State.Fighters![At(s.State, "hero")];
        Assert.Contains(fighter.Cooldowns!, c => c.Ability == "fortify" && c.Until == 603);
        Assert.Equal(RpgError.EntityDefeated, Assert.Throws<RpgViolation>(() => s.Apply(new Stop("hero"))).Error);

        for (var tick = 34; tick < 93; tick++)
        {
            s.Tick();
        }

        Assert.False(Hero(s.State).Alive);
        Assert.Equal(fallen.Energy, Hero(s.State).Energy); // caído não regenera
        var events = s.Tick().ToList();
        var back = Hero(s.State);
        var body = s.State.Bodies[At(s.State, "hero")];
        Assert.Equal(new Revived(94, "hero", "yard-camp", 625), Assert.Single(events.OfType<Revived>()));
        Assert.Equal((625L, fallen.Energy, 1 * M, 7 * M / 2, false), (back.Health, back.Energy, body.X, body.Y, body.Moving));
        Assert.Equal((fallen.Experience, fallen.Gold, fallen.Journal, fallen.Belongings), (back.Experience, back.Gold, back.Journal, back.Belongings));
        Assert.Equal(new Vitals(0, ["yard-camp"]), back.Vitals);
        Assert.Contains(back.Effects!, e => e.Ability == "fortify");
        var now = s.State.Fighters![At(s.State, "hero")];
        Assert.Equal((1L, Stage.None, (Order?)null), (now.Life, now.Stage, now.Order));
        Assert.Equal(fighter.Cooldowns, now.Cooldowns);
        Assert.Null(back.Target);
        Assert.DoesNotContain(s.State.Combatants, c => c.Target == "hero");

        // De pé de novo, ele age; a recarga continua valendo.
        s.Apply(new Steer("hero", 0));
        Assert.Equal(RpgError.OnCooldown, Assert.Throws<RpgViolation>(() => s.Apply(new Invoke("hero", "fortify"))).Error);
        s.Tick();
        Assert.Equal(s.Result(), s.Replay());
    }

    [Fact]
    public void A_debuff_survives_the_defeat_while_damage_over_time_ends()
    {
        var (rules, start) = Start(Yard());
        var wound = rules.Repertoire!.Abilities["lasting-wound"].Effects[0];
        var state = With(start, "hero", c => c with
        {
            Health = 1,
            Effects = [new ActiveEffect("lasting-wound", 0, wound, "slime-a", 1, 50, 0, 180), Effect(rules, "weaken", "slime-a", 400)],
        });
        var events = new List<RpgEvent>();
        state = Run(rules, state, 1, events);
        Assert.Contains(events, e => e is Defeated { EntityId: "hero" });
        Assert.Equal(["weaken"], Hero(state).Effects!.Select(e => e.Ability));

        // Uma criatura caída segue perdendo tudo, como antes.
        Assert.Null(state.Combatants[At(state, "slime-a")].Vitals);
    }

    [Fact]
    public void The_return_waits_while_the_haven_is_occupied()
    {
        var (rules, start) = Start(Yard());
        var state = Place(With(start, "hero", c => c with { Health = 0, Vitals = new Vitals(5, ["yard-camp"]) }), "friend", 1.0, 3.5);
        var events = new List<RpgEvent>();
        state = Run(rules, state, 20, events);
        Assert.False(Hero(state).Alive);
        Assert.Empty(events.OfType<Revived>());

        state = Run(rules, Place(state, "friend", 1.5, 2.5), 1, events);
        Assert.True(Hero(state).Alive);
        Assert.Equal(21, Assert.Single(events.OfType<Revived>()).Tick);
    }

    [Fact]
    public void The_nearest_unlocked_haven_wins_and_a_tie_goes_by_id()
    {
        var nearest = Start(Yard(d => d["vitality"]!["havens"]![1]!["unlocked"] = true));
        var state = With(nearest.State, "hero", c => c with { Health = 0, Vitals = new Vitals(1, ["yard-camp", "yard-gate"]) });
        var events = new List<RpgEvent>();
        Run(nearest.Rules, state, 1, events);
        Assert.Equal("yard-gate", Assert.Single(events.OfType<Revived>()).Haven);

        var tie = Start(Yard(d => d["vitality"]!["havens"] = new JsonArray(
            new JsonObject { ["id"] = "haven-b", ["name"] = "B", ["x"] = 2 * M, ["y"] = 800_000, ["heading"] = 0, ["unlocked"] = true },
            new JsonObject { ["id"] = "haven-a", ["name"] = "A", ["x"] = 2 * M, ["y"] = 3_200_000, ["heading"] = 0, ["unlocked"] = true })));
        state = Place(With(tie.State, "hero", c => c with { Health = 0, Vitals = new Vitals(1, ["haven-b", "haven-a"]) }), "hero", 2.0, 2.0);
        events.Clear();
        Run(tie.Rules, state, 1, events);
        Assert.Equal("haven-a", Assert.Single(events.OfType<Revived>()).Haven);
    }

    [Theory]
    [InlineData(0, "unlocked", false, RpgError.InvalidDefinition, "/vitality/havens")]
    [InlineData(1, "id", "yard-camp", RpgError.InvalidDefinition, "/vitality/havens/1/id")]
    [InlineData(0, "x", 7_900_000, RpgError.EntityOutOfBounds, "/vitality/havens/0")]
    public void A_broken_haven_is_refused(int index, string field, object value, RpgError error, string path)
    {
        var document = Yard(d => d["vitality"]!["havens"]![index]![field] = JsonValue.Create(value));
        var refused = Assert.Throws<RpgViolation>(() => Start(document));
        Assert.Equal((error, path), (refused.Error, refused.Path));
    }

    [Fact]
    public void A_haven_on_an_npc_is_refused_and_one_on_a_block_returns_standing_on_top()
    {
        var npc = Assert.Throws<RpgViolation>(() => Start(Yard(d => (d["vitality"]!["havens"]![0]!["x"], d["vitality"]!["havens"]![0]!["y"]) = (3 * M, 1_200_000))));
        Assert.Equal((RpgError.EntityOverlap, "/vitality/havens/0"), (npc.Error, npc.Path));

        // Como na colocação das entidades, o ponto fica na maior altura sob a base: em cima do bloco de 3 m, não dentro dele.
        var (rules, start) = Start(Yard(d => (d["vitality"]!["havens"]![0]!["x"], d["vitality"]!["havens"]![0]!["y"]) = (3_250_000, 6 * M)));
        Assert.Equal(3 * M, rules.Vitality!.Havens[0].Z);
        var state = Run(rules, With(start, "hero", c => c with { Health = 0, Vitals = new Vitals(1, ["yard-camp"]) }), 1, []);
        Assert.Equal((3_250_000L, 6 * M, 3 * M, true), (state.Bodies[At(state, "hero")].X, state.Bodies[At(state, "hero")].Y, state.Bodies[At(state, "hero")].Z, Hero(state).Alive));
    }
}
