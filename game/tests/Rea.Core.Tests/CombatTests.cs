using System.Text;
using System.Text.Json.Nodes;
using Rea.Contracts;
using Rea.Core.Rpg;
using Rea.Core.Spatial;
using Xunit;

namespace Rea.Core.Tests;

/// <summary>LOTE-047-A: ciclo de ataque, aproximação e linha de visão no Core. Parâmetros EXPERIMENTAIS.</summary>
public sealed class CombatTests
{
    private const long M = Motion.Unit;
    private const int Windup = 8;
    private const int Recovery = 10;
    private const int Interval = 30;

    private static byte[] Read(string file) => File.ReadAllBytes(Path.Combine(AppContext.BaseDirectory, "fixtures", file));

    private static JsonObject Box(double x0, double y0, double x1, double y1, double height = 3) => new()
    {
        ["x0"] = (long)(x0 * M), ["y0"] = (long)(y0 * M), ["x1"] = (long)(x1 * M), ["y1"] = (long)(y1 * M),
        ["axis"] = "none", ["h0"] = (long)(height * M), ["h1"] = (long)(height * M),
    };

    private static JsonObject Profile(string id, string style, int windup, int recovery, int interval, double range) => new()
    {
        ["id"] = id, ["style"] = style, ["windup"] = windup, ["recovery"] = recovery, ["interval"] = interval, ["range"] = (long)(range * M),
    };

    private static JsonObject Config(string profile, long respawn = 90) => new()
    {
        ["profile"] = profile, ["perception"] = 6 * M, ["attackRange"] = M * 3 / 2, ["patrol"] = 0, ["leash"] = 10 * M, ["respawn"] = respawn,
    };

    private sealed record Creature(string Id, double X, double Y, string Profile = "passive", long Vitality = 10, long Respawn = 90, double Speed = 1.5);

    /// <summary>Cenário 0.6.0 de 24 × 24 m: o herói (golpe e tiro), as criaturas pedidas (pancada) e as superfícies dadas.</summary>
    private static JsonObject Document(double hx, double hy, Creature[] creatures, params JsonObject[] surfaces)
    {
        var document = JsonNode.Parse(Read("valid/terrain-idle.json"))!.AsObject();
        document["version"] = "0.6.0";
        document["attacks"] = new JsonArray(
            Profile("slash", "melee", Windup, Recovery, Interval, 1.6),
            Profile("shot", "ranged", 12, 8, 40, 8),
            Profile("bump", "melee", Windup, Recovery, Interval, 1.8));
        document["world"] = new JsonObject { ["width"] = 24, ["height"] = 24 };
        document["terrain"]!["surfaces"] = new JsonArray([.. surfaces.Select(s => s.DeepClone())]);
        var entities = document["entities"]!.AsArray();
        var (hero, template) = (entities[0]!.DeepClone().AsObject(), entities[1]!.DeepClone().AsObject());
        hero["x"] = (long)(hx * M);
        hero["y"] = (long)(hy * M);
        hero["attacks"] = new JsonArray("slash", "shot");
        var list = new JsonArray(hero);
        foreach (var c in creatures)
        {
            var entity = template.DeepClone().AsObject();
            entity["id"] = c.Id;
            entity["x"] = (long)(c.X * M);
            entity["y"] = (long)(c.Y * M);
            entity["speed"] = (long)(c.Speed * M);
            entity["attributes"]!["vitality"] = c.Vitality;
            entity["behavior"] = Config(c.Profile, c.Respawn);
            entity["attacks"] = new JsonArray("bump");
            list.Add((JsonNode)entity);
        }

        document["entities"] = list;
        return document;
    }

    /// <summary>O herói derruba qualquer criatura destes testes com um golpe.</summary>
    private static JsonObject Mighty(JsonObject document)
    {
        document["entities"]![0]!["attributes"]!["strength"] = 5000;
        return document;
    }

    private static JsonNode Friend(JsonObject document, double x)
    {
        var friend = document["entities"]![0]!.DeepClone();
        friend["id"] = "friend";
        friend["x"] = (long)(x * M);
        document["entities"]!.AsArray().Add(friend);
        return friend;
    }

    private static byte[] Bytes(JsonObject document) => Encoding.UTF8.GetBytes(document.ToJsonString());

    private static SpatialSession World(double hx, double hy, Creature[] creatures, params JsonObject[] surfaces) =>
        SpatialSession.Start(Bytes(Document(hx, hy, creatures, surfaces)));

    private static int At(SpatialSession s, string id) => Field.Find(s.State, id);

    private static Body BodyOf(SpatialSession s, string id) => s.State.Bodies[At(s, id)];

    private static Combatant Of(SpatialSession s, string id) => s.State.Combatants[At(s, id)];

    private static Fighter FighterOf(SpatialSession s, string id) => s.State.Fighters![At(s, id)];

    private static List<RpgEvent> Run(SpatialSession s, int ticks, Action? each = null)
    {
        var events = new List<RpgEvent>();
        for (var i = 0; i < ticks; i++)
        {
            events.AddRange(s.Tick());
            each?.Invoke();
        }

        return events;
    }

    private static void Until(SpatialSession s, Func<bool> done)
    {
        for (var i = 0; i < 2000 && !done(); i++)
        {
            s.Tick();
        }

        Assert.True(done());
    }

    private static void Order(SpatialSession s, string target, string attack = "slash", string by = "hero")
    {
        s.Apply(new SelectTarget(by, target));
        s.Apply(new Engage(by, attack));
    }

    private static RpgError Refused(Action action) => Assert.Throws<RpgViolation>(action).Error;

    private static List<Swung> Stages(IEnumerable<RpgEvent> events, string by = "hero") => [.. events.OfType<Swung>().Where(e => e.EntityId == by)];

    private static int Hits(IEnumerable<RpgEvent> events, string by = "hero") => events.OfType<Damaged>().Count(e => e.EntityId == by);

    [Fact]
    public void Damage_lands_only_on_the_impact_tick_and_once_per_attack()
    {
        var s = World(5, 5, [new("slime", 6, 5, Vitality: 2000)]);
        var health = Of(s, "slime").Health;
        Order(s, "slime");
        var events = Run(s, Windup);
        Assert.Equal(["windup"], Stages(events).Select(e => e.Stage));
        Assert.Equal(Windup, Stages(events)[0].Until);
        Assert.Equal((health, Stage.Windup), (Of(s, "slime").Health, FighterOf(s, "hero").Stage));

        events = Run(s, 1);
        var (impact, hit) = (Assert.Single(Stages(events)), Assert.Single(events.OfType<Damaged>()));
        Assert.Equal(("impact", impact.Tick, "slime"), (impact.Stage, hit.Tick, hit.TargetId));
        Assert.Equal(Windup + 1, hit.Tick); // o evento leva o tick em que o passo termina, como todos os outros
        Assert.Equal(Stage.Recovery, FighterOf(s, "hero").Stage);

        events = Run(s, Recovery);
        Assert.Equal(0, Hits(events));
        Assert.Equal(Stage.None, FighterOf(s, "hero").Stage);
        events = Run(s, Interval * 5);
        var starts = Stages(events).Where(e => e.Stage == "windup").Select(e => e.Tick).ToList();
        Assert.True(starts.Count >= 4);
        Assert.All(starts.Zip(starts.Skip(1)), pair => Assert.Equal(Interval, pair.Second - pair.First));
        Assert.Equal(Stages(events).Count(e => e.Stage == "impact"), Hits(events));
        Assert.Equal(s.Result(), s.Replay());
    }

    [Fact]
    public void The_damage_is_the_basic_attack_of_the_old_formulas()
    {
        var now = World(5, 5, [new("slime", 6, 5, Vitality: 2000)]);
        Order(now, "slime");
        var fresh = Run(now, Windup + 1).OfType<Damaged>().Single();

        var document = Document(5, 5, [new("slime", 6, 5, Vitality: 2000)]);
        document["version"] = "0.5.0";
        document.Remove("attacks");
        foreach (var entity in document["entities"]!.AsArray())
        {
            entity!.AsObject().Remove("attacks");
        }

        var old = SpatialSession.Start(Bytes(document));
        old.Apply(new SelectTarget("hero", "slime"));
        var before = old.Apply(new Attack("hero")).OfType<Damaged>().Single();
        Assert.Equal((before.Amount, before.Health), (fresh.Amount, fresh.Health));
    }

    [Fact]
    public void Targets_are_validated()
    {
        var s = World(5, 5, [new("slime", 6, 5, Vitality: 1, Respawn: 0)]);
        Assert.Equal(RpgError.NoTarget, Refused(() => s.Apply(new Engage("hero", "slash"))));
        Assert.Equal(RpgError.UnknownEntity, Refused(() => s.Apply(new SelectTarget("hero", "nobody"))));
        Assert.Equal(RpgError.InvalidTarget, Refused(() => s.Apply(new SelectTarget("hero", "hero"))));
        s.Apply(new SelectTarget("hero", "slime"));
        Assert.Equal(RpgError.AttackNotKnown, Refused(() => s.Apply(new Engage("hero", "bump"))));
        s.Apply(new Engage("hero", "slash"));
        var events = Run(s, 400);
        Assert.Single(events.OfType<Defeated>());
        Assert.Equal("defeated", Assert.Single(events.OfType<Disengaged>()).Reason);
        Assert.Null(FighterOf(s, "hero").Order);
        Assert.Equal(RpgError.InvalidTarget, Refused(() => s.Apply(new SelectTarget("hero", "slime"))));
        Assert.Equal(RpgError.InvalidTarget, Refused(() => s.Apply(new Engage("hero", "slash"))));
    }

    [Fact]
    public void Characters_are_not_eligible_targets_of_each_other()
    {
        var document = Document(5, 5, [new("slime", 12, 5)]);
        Friend(document, 6);
        var s = SpatialSession.Start(Bytes(document));
        Assert.Equal(RpgError.InvalidTarget, Refused(() => s.Apply(new SelectTarget("hero", "friend"))));
    }

    [Fact]
    public void The_player_never_fights_without_an_order()
    {
        var s = World(5, 5, [new("slime", 6, 5, "aggressive", 2000)]);
        s.Apply(new SelectTarget("hero", "slime"));
        var events = Run(s, 100);
        Assert.True(Hits(events, "slime") > 0);
        Assert.Empty(Stages(events));
        Assert.Equal((5 * M, 5 * M), (BodyOf(s, "hero").X, BodyOf(s, "hero").Y));
    }

    [Fact]
    public void An_order_out_of_range_approaches_and_then_attacks()
    {
        var s = World(5, 5, [new("slime", 12, 5, Vitality: 2000)]);
        Order(s, "slime");
        Assert.Empty(Stages(Run(s, 1)));
        Assert.True(BodyOf(s, "hero").Moving);
        var events = Run(s, 90);
        Assert.True(Hits(events) > 0);
        Assert.Equal("windup", Stages(events)[0].Stage);
        Assert.True(Combat.Within(BodyOf(s, "hero"), BodyOf(s, "slime"), (long)(1.6 * M)));
        Assert.Equal(s.Result(), s.Replay());
    }

    [Fact]
    public void A_target_too_far_away_is_refused()
    {
        var document = Document(2, 12, [new("slime", 22, 12)]);
        document["world"] = new JsonObject { ["width"] = 60, ["height"] = 24 };
        document["entities"]![1]!["x"] = 40 * M;
        var s = SpatialSession.Start(Bytes(document));
        s.Apply(new SelectTarget("hero", "slime"));
        Assert.Equal(RpgError.OutOfRange, Refused(() => s.Apply(new Engage("hero", "slash"))));
    }

    [Fact]
    public void Ranged_attacks_hit_from_afar_without_approaching()
    {
        var s = World(5, 5, [new("slime", 12, 5, Vitality: 2000)]);
        Order(s, "slime", "shot");
        var events = Run(s, 13);
        Assert.Equal(["windup", "impact"], Stages(events).Select(e => e.Stage));
        Assert.Equal((1, 5 * M), (Hits(events), BodyOf(s, "hero").X));
    }

    [Fact]
    public void The_approach_goes_around_an_obstacle_and_never_enters_it()
    {
        var s = World(8, 10, [new("slime", 12, 10, Vitality: 2000)], Box(9.8, 8, 10.2, 12));
        Order(s, "slime");
        var events = Run(s, 200, () =>
        {
            var b = BodyOf(s, "hero");
            Assert.False(Ground.Blocked(s.Rules.Terrain!, s.Rules.Physics!, b.X, b.Y, b.Z));
        });
        Assert.True(Hits(events) > 0);
        Assert.True(Navigation.LineOfSight(s.Rules.Terrain!, BodyOf(s, "hero"), BodyOf(s, "slime")));
    }

    [Theory]
    [InlineData("slash")]
    [InlineData("shot")]
    public void A_wall_between_them_stops_the_attack_of_the_player(string attack)
    {
        // Parede de ponta a ponta: perto o bastante para acertar no 0.5.0, mas sem visão nem passagem.
        var s = World(6.4, 10, [new("slime", 7.6, 10, Vitality: 2000)], Box(6.8, 0, 7.2, 24));
        Order(s, "slime", attack);
        var events = Run(s, 600);
        Assert.Equal(0, Hits(events));
        Assert.Empty(Stages(events));
        Assert.Equal("unreachable", Assert.Single(events.OfType<Disengaged>()).Reason);
        Assert.False(BodyOf(s, "hero").Moving);
    }

    [Fact]
    public void Skills_respect_the_line_of_sight_and_cost_nothing_when_refused()
    {
        var s = World(6.4, 10, [new("slime", 7.6, 10, Vitality: 2000)], Box(6.8, 0, 7.2, 24));
        s.Apply(new SelectTarget("hero", "slime"));
        var energy = Of(s, "hero").Energy;
        Assert.Equal(RpgError.NoLineOfSight, Refused(() => s.Apply(new Cast("hero", "bolt"))));
        Assert.Equal((energy, 0L), (Of(s, "hero").Energy, BodyOf(s, "hero").ReadyAt));

        var open = World(6.4, 10, [new("slime", 7.6, 10, Vitality: 2000)]);
        open.Apply(new SelectTarget("hero", "slime"));
        Assert.Single(open.Apply(new Cast("hero", "bolt")).OfType<Damaged>());
    }

    [Fact]
    public void Cancelling_stops_the_windup_and_the_approach_without_resetting_the_interval()
    {
        var s = World(5, 5, [new("slime", 6, 5, Vitality: 2000)]);
        Assert.Empty(s.Apply(new Cancel("hero"))); // nada a cancelar
        Order(s, "slime");
        Run(s, 3);
        var ready = BodyOf(s, "hero").ReadyAt;
        var events = s.Apply(new Cancel("hero"));
        Assert.Equal("cancelled", Assert.Single(events.OfType<Swung>()).Stage);
        Assert.Equal("cancelled", Assert.Single(events.OfType<Disengaged>()).Reason);
        Assert.Equal((Stage.None, (Order?)null, ready), (FighterOf(s, "hero").Stage, FighterOf(s, "hero").Order, BodyOf(s, "hero").ReadyAt));
        Assert.Equal(0, Hits(Run(s, 100)));

        // Cancelar e repetir não ataca antes do intervalo.
        var t = World(5, 5, [new("slime", 6, 5, Vitality: 2000)]);
        Order(t, "slime");
        Run(t, 3);
        t.Apply(new Cancel("hero"));
        t.Apply(new Engage("hero", "slash"));
        Assert.Equal(Interval + 1, Stages(Run(t, 60))[0].Tick);

        var far = World(5, 5, [new("slime", 12, 5, Vitality: 2000)]);
        Order(far, "slime");
        Run(far, 10);
        far.Apply(new Cancel("hero"));
        var x = BodyOf(far, "hero").X;
        Assert.Empty(Run(far, 100).OfType<Swung>());
        Assert.Equal(x, BodyOf(far, "hero").X);
    }

    [Theory]
    [InlineData("steer", "moved")]
    [InlineData("stop", "stopped")]
    [InlineData("jump", "jumped")]
    public void Manual_movement_wins_over_the_order(string kind, string reason)
    {
        RpgCommand command = kind == "steer" ? new Steer("hero", 64) : kind == "stop" ? new Stop("hero") : new Jump("hero");
        foreach (var x in new[] { 6.0, 12.0 })
        {
            var s = World(5, 5, [new("slime", x, 5, Vitality: 2000)]);
            Order(s, "slime");
            Run(s, 4);
            Assert.Equal(reason, Assert.Single(s.Apply(command).OfType<Disengaged>()).Reason);
            Assert.Equal((Stage.None, (Order?)null), (FighterOf(s, "hero").Stage, FighterOf(s, "hero").Order));
            Assert.Equal(0, Hits(Run(s, 60)));
        }
    }

    [Fact]
    public void A_new_target_drops_the_order_against_the_old_one()
    {
        var s = World(5, 5, [new("a", 6, 5, Vitality: 2000), new("b", 5, 6, Vitality: 2000)]);
        Order(s, "a");
        Run(s, 3);
        Assert.Equal("retargeted", Assert.Single(s.Apply(new SelectTarget("hero", "b")).OfType<Disengaged>()).Reason);
        Assert.Equal(0, Hits(Run(s, 100)));
    }

    [Fact]
    public void Repeating_the_order_does_not_speed_anything_up()
    {
        SpatialSession Make() => World(5, 5, [new("slime", 6, 5, Vitality: 2000)]);
        var (once, spam) = (Make(), Make());
        Order(once, "slime");
        Order(spam, "slime");
        var expected = Hits(Run(once, 200));
        Assert.Equal(expected, Hits(Run(spam, 200, () => spam.Apply(new Engage("hero", "slash")))));
    }

    [Fact]
    public void A_target_that_leaves_the_range_during_the_windup_is_missed()
    {
        // A criatura agressiva prepara o golpe; o herói sai do alcance antes do impacto.
        var s = World(5, 5, [new("slime", 6.2, 5, "aggressive", 2000)]);
        Until(s, () => FighterOf(s, "slime").Stage == Stage.Windup);
        s.Apply(new Steer("hero", 128)); // para longe, a 5,6 m/s
        var health = Of(s, "hero").Health;
        var last = Stages(Run(s, Windup + 1), "slime")[^1];
        Assert.Equal(("miss", "range"), (last.Stage, last.Reason));
        Assert.Equal(health, Of(s, "hero").Health);
    }

    [Fact]
    public void Sight_lost_during_the_windup_makes_the_attack_miss()
    {
        var s = World(8, 10, [new("slime", 11, 10, Vitality: 2000, Speed: 0)], Box(9.4, 10.4, 9.8, 16));
        Order(s, "slime", "shot");
        Run(s, 2);
        Assert.Equal(Stage.Windup, FighterOf(s, "hero").Stage);
        // Só o estado muda: o alvo aparece atrás da parede, ainda ao alcance.
        Body[] bodies = [.. s.State.Bodies];
        var at = At(s, "slime");
        bodies[at] = bodies[at] with { Y = 12 * M };
        var events = new List<RpgEvent>();
        var state = s.State with { Bodies = bodies };
        for (var i = 0; i < 12; i++)
        {
            state = Field.Advance(s.Rules, state, events);
        }

        var miss = Assert.Single(Stages(events), e => e.Stage == "miss");
        Assert.Equal("sight", miss.Reason);
        Assert.DoesNotContain(events.OfType<Damaged>(), d => d.Tick <= miss.Tick);
    }

    [Fact]
    public void Impacts_on_the_same_tick_both_count_unless_one_falls_first()
    {
        // Mesma preparação dos dois lados: a ordem dada no tick em que a criatura recomeça cai no mesmo tick.
        static List<RpgEvent> Clash(bool mighty, out SpatialSession session)
        {
            var document = Document(5, 5, [new("slime", 6, 5, "aggressive", mighty ? 1 : 2000)]);
            var s = session = SpatialSession.Start(Bytes(mighty ? Mighty(document) : document));
            Until(s, () => FighterOf(s, "slime").Stage == Stage.Windup);
            Until(s, () => s.State.Tick == BodyOf(s, "slime").ReadyAt);
            Order(s, "slime");
            return Run(s, Windup + 1);
        }

        var both = Clash(false, out _).OfType<Damaged>().ToList();
        Assert.Equal(["hero", "slime"], both.Select(e => e.EntityId).Order(StringComparer.Ordinal));
        Assert.Single(both.Select(e => e.Tick).Distinct());

        // "hero" vem antes de "slime" na ordem das entidades: derruba-a primeiro, e o golpe do derrotado não sai.
        var events = Clash(true, out var after);
        Assert.Single(events.OfType<Defeated>());
        Assert.Equal(0, Hits(events, "slime"));
        Assert.Equal(Stage.None, FighterOf(after, "slime").Stage);
    }

    [Fact]
    public void Two_attackers_on_the_same_tick_give_one_defeat_and_one_reward()
    {
        var document = Mighty(Document(5, 5, [new("slime", 6, 5, Vitality: 1)]));
        Friend(document, 7);
        var s = SpatialSession.Start(Bytes(document));
        Order(s, "slime", by: "friend");
        Order(s, "slime");
        var events = Run(s, Windup + 5);
        Assert.Single(events.OfType<Defeated>());
        Assert.Single(events.OfType<Gained>());
        Assert.Single(events.OfType<Damaged>());
        Assert.Equal("defeated", Assert.Single(events.OfType<Swung>(), e => e.Stage == "miss").Reason);
    }

    [Fact]
    public void A_pending_attack_never_hits_the_next_life_of_its_target()
    {
        // O herói derruba a criatura, que ressurge em 1 tick, enquanto o tiro do outro ainda está em preparação.
        var document = Mighty(Document(5, 5, [new("slime", 6, 5, Vitality: 1, Respawn: 1)]));
        Friend(document, 10);
        var s = SpatialSession.Start(Bytes(document));
        Order(s, "slime");                          // impacto no tick 8
        Order(s, "slime", "shot", "friend");        // impacto no tick 12
        var events = Run(s, 40);
        Assert.Single(events.OfType<Respawned>());
        var last = Stages(events, "friend")[^1];
        Assert.Equal(("miss", "respawned"), (last.Stage, last.Reason));
        Assert.Equal((0, 1), (Hits(events, "friend"), events.OfType<Gained>().Count()));
        Assert.Equal((1L, true), (FighterOf(s, "slime").Life, Of(s, "slime").Alive));
        Assert.Null(FighterOf(s, "hero").Order); // a ordem era contra a vida anterior
        Assert.Equal(s.Result(), s.Replay());
    }

    [Fact]
    public void A_creature_defeated_during_its_windup_never_lands_the_blow()
    {
        var s = World(5, 5, [new("slime", 6, 5, "aggressive", 1, Respawn: 2)]);
        Until(s, () => FighterOf(s, "slime").Stage == Stage.Windup);
        s.Apply(new SelectTarget("hero", "slime"));
        s.Apply(new Cast("hero", "bolt"));
        Assert.Equal((false, Stage.None), (Of(s, "slime").Alive, FighterOf(s, "slime").Stage));
        Assert.Equal(0, Hits(Run(s, Windup + 1), "slime"));
    }

    [Fact]
    public void Same_input_same_bytes_with_many_fighters_and_mixed_orders()
    {
        static SpatialSession Play()
        {
            var creatures = Enumerable.Range(0, 12).Select(i => new Creature($"c{i:00}", 4 + (i % 4 * 3.0), 4 + (i / 4 * 3.0),
                i % 3 == 0 ? "passive" : i % 3 == 1 ? "reactive" : "aggressive", 12, 60)).ToArray();
            var s = World(12, 20, creatures, Box(9, 12, 12, 12.4));
            for (var tick = 0; tick < 1200; tick++)
            {
                if (tick % 40 == 0 && Of(s, "hero").Alive && s.State.Combatants.Any(c => c.Kind == Kind.Creature && c.Alive))
                {
                    s.Apply(new SelectNearest("hero"));
                    s.Apply(new Engage("hero", tick % 80 == 0 ? "shot" : "slash"));
                }
                else if (tick % 170 == 5 && Of(s, "hero").Alive)
                {
                    s.Apply(tick % 340 == 5 ? new Cancel("hero") : new Steer("hero", tick % 256));
                }

                s.Tick();
            }

            return s;
        }

        var (a, b) = (Play(), Play());
        Assert.Equal(a.Result(), b.Result());
        Assert.Equal(a.Result(), a.Replay());
        // Nenhum impacto vale por dois: um dano para cada fase de impacto, e uma recompensa por derrota de criatura.
        Assert.True(a.Events.OfType<Damaged>().Count() > 5);
        Assert.Equal(a.Events.OfType<Swung>().Count(e => e.Stage == "impact"), a.Events.OfType<Damaged>().Count());
        Assert.Equal(a.Events.OfType<Defeated>().Count(e => e.EntityId != "hero"), a.Events.OfType<Gained>().Count());
    }

    [Theory]
    [InlineData("interval", 17)]
    [InlineData("windup", 0)]
    [InlineData("range", 100)]
    [InlineData("recovery", 301)]
    public void Invalid_profiles_are_refused(string field, int value)
    {
        var document = Document(5, 5, [new("slime", 6, 5)]);
        document["attacks"]![0]![field] = value;
        Assert.Throws<ContractViolation>(() => SpatialSession.Start(Bytes(document)));
    }

    [Fact]
    public void Catalog_errors_have_their_own_codes_and_older_versions_refuse_the_new_fields()
    {
        var unknown = Document(5, 5, [new("slime", 6, 5)]);
        unknown["entities"]![0]!["attacks"] = new JsonArray("kick");
        Assert.Equal(RpgError.UnknownAttack, Refused(() => SpatialSession.Start(Bytes(unknown))));

        var twice = Document(5, 5, [new("slime", 6, 5)]);
        twice["attacks"]![1]!["id"] = "slash";
        Assert.Equal(RpgError.InvalidDefinition, Refused(() => SpatialSession.Start(Bytes(twice))));

        var longer = Document(5, 5, [new("slime", 6, 5)]);
        longer["entities"]![1]!["behavior"]!["attackRange"] = 2 * M; // mais que o alcance do golpe
        Assert.Equal(RpgError.InvalidDefinition, Refused(() => SpatialSession.Start(Bytes(longer))));

        var old = Document(5, 5, [new("slime", 6, 5)]);
        old["version"] = "0.5.0";
        Assert.Throws<ContractViolation>(() => SpatialSession.Start(Bytes(old)));
    }

    [Fact]
    public void Commands_of_the_new_contract_carry_the_profile()
    {
        static (bool Accepted, string Text) Execute(params (string Type, string? Field, string? Value)[] commands)
        {
            var document = Document(5, 5, [new("slime", 6, 5)]);
            document["ticks"] = 20;
            var list = new JsonArray();
            foreach (var (type, field, value) in commands)
            {
                var command = new JsonObject { ["tick"] = 0, ["type"] = type, ["entity"] = "hero" };
                if (field is not null)
                {
                    command[field] = value;
                }

                list.Add((JsonNode)command);
            }

            document["commands"] = list;
            var (accepted, result) = ResultCodec.Execute(Bytes(document));
            return (accepted, Encoding.UTF8.GetString(result));
        }

        var (ok, text) = Execute(("target", "target", "slime"), ("attack", "attack", "slash"));
        Assert.True(ok, text);
        Assert.Contains("\"version\":\"0.6.0\"", text);
        Assert.Contains("\"type\":\"swung\"", text);
        Assert.Contains("\"fighter\":{", text);
        Assert.False(Execute(("attack", null, null)).Accepted);
        Assert.True(Execute(("cancel", null, null)).Accepted);
    }
}
