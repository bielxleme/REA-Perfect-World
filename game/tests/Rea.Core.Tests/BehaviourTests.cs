using System.Text;
using System.Text.Json.Nodes;
using Rea.Contracts;
using Rea.Core.Rpg;
using Rea.Core.Spatial;
using Xunit;

namespace Rea.Core.Tests;

/// <summary>LOTE-046-C: comportamento autônomo das criaturas no Core. Parâmetros EXPERIMENTAIS.</summary>
public sealed class BehaviourTests
{
    private const long M = Motion.Unit;

    private static byte[] Read(string file) => File.ReadAllBytes(Path.Combine(AppContext.BaseDirectory, "fixtures", file));

    private static JsonObject Wall(double x0, double y0, double x1, double y1, double height = 3) => new()
    {
        ["x0"] = (long)(x0 * M), ["y0"] = (long)(y0 * M), ["x1"] = (long)(x1 * M), ["y1"] = (long)(y1 * M),
        ["axis"] = "none", ["h0"] = (long)(height * M), ["h1"] = (long)(height * M),
    };

    private static JsonObject Config(string profile, double perception = 6, double attack = 1.5, double patrol = 0, double leash = 10, long respawn = 90) => new()
    {
        ["profile"] = profile, ["perception"] = (long)(perception * M), ["attackRange"] = (long)(attack * M),
        ["patrol"] = (long)(patrol * M), ["leash"] = (long)(leash * M), ["respawn"] = respawn,
    };

    private sealed record Creature(string Id, double X, double Y, JsonObject? Behaviour, double Speed = 1.5);

    /// <summary>Cenário 0.5.0 de 24 × 24 m: o herói, as criaturas pedidas e as superfícies dadas.</summary>
    private static JsonObject Document(double hx, double hy, Creature[] creatures, params JsonObject[] surfaces)
    {
        var document = JsonNode.Parse(Read("valid/terrain-idle.json"))!.AsObject();
        document["version"] = "0.5.0";
        document["world"] = new JsonObject { ["width"] = 24, ["height"] = 24 };
        document["terrain"]!["surfaces"] = new JsonArray([.. surfaces.Select(s => s.DeepClone())]);
        var entities = document["entities"]!.AsArray();
        var (hero, template) = (entities[0]!.DeepClone().AsObject(), entities[1]!.DeepClone().AsObject());
        hero["x"] = (long)(hx * M);
        hero["y"] = (long)(hy * M);
        var list = new JsonArray(hero);
        foreach (var c in creatures)
        {
            var entity = template.DeepClone().AsObject();
            entity["id"] = c.Id;
            entity["x"] = (long)(c.X * M);
            entity["y"] = (long)(c.Y * M);
            entity["speed"] = (long)(c.Speed * M);
            if (c.Behaviour is not null)
            {
                entity["behavior"] = c.Behaviour.DeepClone();
            }

            list.Add((JsonNode)entity);
        }

        document["entities"] = list;
        return document;
    }

    private static byte[] Bytes(JsonObject document) => Encoding.UTF8.GetBytes(document.ToJsonString());

    private static SpatialSession World(double hx, double hy, Creature[] creatures, params JsonObject[] surfaces) =>
        SpatialSession.Start(Bytes(Document(hx, hy, creatures, surfaces)));

    private static int At(SpatialSession s, string id) => Field.Find(s.State, id);

    private static Body BodyOf(SpatialSession s, string id) => s.State.Bodies[At(s, id)];

    private static Combatant Of(SpatialSession s, string id) => s.State.Combatants[At(s, id)];

    private static Mind MindOf(SpatialSession s, string id) => s.State.Minds![At(s, id)]!;

    private static double Distance(Body body, double x, double y) =>
        Math.Sqrt(Math.Pow((body.X / (double)M) - x, 2) + Math.Pow((body.Y / (double)M) - y, 2));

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

    /// <summary>O herói ataca (quando pode) até a criatura cair; devolve os eventos.</summary>
    private static List<RpgEvent> Slay(SpatialSession s, string id)
    {
        var events = new List<RpgEvent>();
        for (var i = 0; i < 2000 && Of(s, id).Alive; i++)
        {
            if (s.State.Tick >= BodyOf(s, "hero").ReadyAt)
            {
                if (Of(s, "hero").Target != id)
                {
                    events.AddRange(s.Apply(new SelectTarget("hero", id)));
                }

                events.AddRange(s.Apply(new Attack("hero")));
            }

            events.AddRange(s.Tick());
        }

        Assert.False(Of(s, id).Alive);
        return events;
    }

    private static bool Attacked(IEnumerable<RpgEvent> events, string by) => events.OfType<Damaged>().Any(d => d.EntityId == by);

    [Fact]
    public void Passive_neither_starts_a_fight_nor_answers_one()
    {
        var s = World(5.0, 5.0, [new("slime-a", 6.0, 5.0, Config("passive"))]);
        Assert.False(Attacked(Run(s, 300), "slime-a"));
        s.Apply(new SelectTarget("hero", "slime-a"));
        var events = s.Apply(new Attack("hero")).Concat(Run(s, 300)).ToList();
        Assert.False(Attacked(events, "slime-a"));
        Assert.DoesNotContain(events.OfType<Targeted>(), t => t.EntityId == "slime-a");
        Assert.Equal(Mode.Idle, MindOf(s, "slime-a").Mode);
        Assert.Null(Of(s, "slime-a").Target);
    }

    [Fact]
    public void Reactive_waits_to_be_hit_and_then_fights_back()
    {
        var s = World(5.0, 5.0, [new("slime-a", 6.0, 5.0, Config("reactive"))]);
        Assert.False(Attacked(Run(s, 300), "slime-a"));
        Assert.Equal(Mode.Idle, MindOf(s, "slime-a").Mode);
        s.Apply(new SelectTarget("hero", "slime-a"));
        s.Apply(new Attack("hero"));
        Assert.Equal((Mode.Chase, "hero"), (MindOf(s, "slime-a").Mode, Of(s, "slime-a").Target));
        Assert.True(Attacked(Run(s, 5), "slime-a"));
        Assert.Equal(Mode.Attack, MindOf(s, "slime-a").Mode);
    }

    [Fact]
    public void Aggressive_starts_the_fight_it_perceives_and_only_then()
    {
        var near = World(5.0, 5.0, [new("slime-a", 10.0, 5.0, Config("aggressive"))]);
        var events = Run(near, 400);
        Assert.Contains(events.OfType<Targeted>(), t => t.EntityId == "slime-a" && t.TargetId == "hero");
        Assert.True(Attacked(events, "slime-a"));
        Assert.True(Distance(BodyOf(near, "slime-a"), 5, 5) <= 1.5);

        var far = World(5.0, 5.0, [new("slime-a", 12.0, 5.0, Config("aggressive"))]); // 7 m > percepção de 6
        Assert.DoesNotContain(Run(far, 400), e => e is Targeted);
        Assert.Equal(Mode.Idle, MindOf(far, "slime-a").Mode);
    }

    [Fact]
    public void Attack_range_is_configured_per_creature_and_the_speed_is_the_entitys()
    {
        var s = World(5.0, 5.0, [new("slime-a", 9.0, 5.0, Config("aggressive", attack: 3.5), 3.0)]);
        var start = BodyOf(s, "slime-a").X;
        var events = Run(s, 40);
        Assert.True(Attacked(events, "slime-a"));
        Assert.InRange(Distance(BodyOf(s, "slime-a"), 5, 5), 3.0, 3.5);
        Assert.True(start - BodyOf(s, "slime-a").X >= M / 2);
    }

    [Fact]
    public void Nothing_is_perceived_or_struck_through_a_wall()
    {
        var s = World(6.0, 5.0, [new("slime-a", 8.0, 5.0, Config("aggressive", attack: 3))], Wall(7.0, 0.0, 7.4, 24.0));
        var events = Run(s, 600);
        Assert.DoesNotContain(events, e => e is Targeted or Damaged);
        Assert.Equal(Mode.Idle, MindOf(s, "slime-a").Mode);
        Assert.False(Navigation.LineOfSight(s.Rules.Terrain!, BodyOf(s, "slime-a"), BodyOf(s, "hero")));
    }

    [Fact]
    public void Sight_is_blocked_by_ramps_and_low_obstacles_are_seen_over()
    {
        var low = World(5.0, 5.0, [new("slime-a", 9.0, 5.0, null)], Wall(7.0, 0.0, 7.4, 24.0, 0.5));
        Assert.True(Navigation.LineOfSight(low.Rules.Terrain!, BodyOf(low, "slime-a"), BodyOf(low, "hero")));
        var ramp = Wall(6.0, 0.0, 8.0, 24.0);
        ramp["axis"] = "x";
        ramp["h0"] = 0;
        ramp["h1"] = 2 * M;
        var high = World(5.0, 5.0, [new("slime-a", 9.0, 5.0, null)], ramp);
        Assert.False(Navigation.LineOfSight(high.Rules.Terrain!, BodyOf(high, "slime-a"), BodyOf(high, "hero")));
    }

    [Fact]
    public void Chase_goes_around_an_obstacle_and_strikes_only_with_sight()
    {
        var s = World(10.2, 10.0, [new("slime-a", 9.0, 10.0, Config("reactive", leash: 15), 3.0)], Wall(9.4, 8.5, 9.8, 11.5));
        s.Apply(new SelectTarget("hero", "slime-a"));
        // O golpe do jogador (regra inalterada) alcança por cima da parede fina; a criatura precisa contorná-la.
        s.Apply(new Cast("hero", "strike"));
        Assert.True(Of(s, "slime-a").Alive);
        Assert.False(Navigation.LineOfSight(s.Rules.Terrain!, BodyOf(s, "slime-a"), BodyOf(s, "hero")));
        var struck = false;
        var trail = new StringBuilder();
        for (var i = 0; i < 300 && !struck; i++)
        {
            struck = Attacked(s.Tick(), "slime-a");
            var body = BodyOf(s, "slime-a");
            Assert.False(Ground.Blocked(s.Rules.Terrain!, s.Rules.Physics!, body.X, body.Y, body.Z));
            if (i % 6 == 0)
            {
                var mind = MindOf(s, "slime-a");
                trail.Append($"\n{i}: {mind.Mode} at {body.X},{body.Y} way {mind.WayX},{mind.WayY} goal {mind.GoalX},{mind.GoalY} stalls {mind.Stalls}");
            }
        }

        Assert.True(struck, $"never reached the hero{trail}");
        Assert.True(Navigation.LineOfSight(s.Rules.Terrain!, BodyOf(s, "slime-a"), BodyOf(s, "hero")));
    }

    [Fact]
    public void Leash_ends_the_chase_and_the_creature_returns_home()
    {
        var s = World(8.0, 10.0, [new("slime-a", 5.0, 10.0, Config("aggressive", leash: 7), 3.0)]);
        Run(s, 30);
        Assert.Equal("hero", Of(s, "slime-a").Target);
        s.Apply(new Steer("hero", 0)); // o herói foge para leste, muito além do limite
        var modes = new HashSet<Mode>();
        var farthest = 0.0;
        Run(s, 500, () =>
        {
            modes.Add(MindOf(s, "slime-a").Mode);
            farthest = Math.Max(farthest, Distance(BodyOf(s, "slime-a"), 5, 10));
        });
        Assert.Contains(Mode.Return, modes);
        Assert.InRange(farthest, 2.0, 8.5);
        Assert.Null(Of(s, "slime-a").Target);
        Assert.Equal(Mode.Idle, MindOf(s, "slime-a").Mode);
        Assert.True(Distance(BodyOf(s, "slime-a"), 5, 10) <= 0.4);
    }

    [Fact]
    public void An_unreachable_target_is_given_up_without_endless_retries()
    {
        // O herói em cima de uma plataforma de 1 m: visível, mas fora do alcance de qualquer lugar ao pé dela.
        var s = World(10.0, 10.0, [new("slime-a", 6.0, 10.0, Config("aggressive", leash: 8))], Wall(8.5, 8.5, 11.5, 11.5, 1.0));
        var events = Run(s, 900);
        Assert.False(Attacked(events, "slime-a"));
        // Uma nova tentativa só depois da calma de 90 ticks: no máximo 11 em 900, cada uma com uma busca limitada.
        Assert.InRange(events.OfType<Targeted>().Count(), 1, 11);
        var body = BodyOf(s, "slime-a");
        Assert.False(Ground.Blocked(s.Rules.Terrain!, s.Rules.Physics!, body.X, body.Y, body.Z));
        Assert.Equal(0L, body.Z);
    }

    [Fact]
    public void Creatures_do_not_walk_off_ledges()
    {
        // A criatura nasce numa plataforma de 1 m e o herói está no chão: ela não se joga.
        var s = World(12.0, 10.0, [new("slime-a", 8.0, 10.0, Config("aggressive", patrol: 6, leash: 8))], Wall(6.0, 8.0, 10.0, 12.0, 1.0));
        Run(s, 1500, () => Assert.Equal(M, BodyOf(s, "slime-a").Z));
    }

    [Fact]
    public void Defeat_respawn_with_full_health_and_one_reward_per_defeat()
    {
        var s = World(5.0, 5.0, [new("slime-a", 6.0, 5.0, Config("passive", respawn: 120))]);
        var full = Of(s, "slime-a").Health;
        var events = Slay(s, "slime-a");
        Assert.Single(events.OfType<Defeated>());
        Assert.Single(events.OfType<Gained>());
        var due = MindOf(s, "slime-a").Until;
        Assert.Equal(Mode.Defeated, MindOf(s, "slime-a").Mode);
        Assert.InRange(due - s.State.Tick, 118, 120);
        // Um corpo não recebe golpe nem rende outra vez.
        Run(s, 40);
        Assert.Equal(RpgError.InvalidTarget, Assert.Throws<RpgViolation>(() => s.Apply(new SelectTarget("hero", "slime-a"))).Error);
        var later = new List<RpgEvent>();
        while (s.State.Tick < due)
        {
            Assert.False(Of(s, "slime-a").Alive);
            later.AddRange(s.Tick());
        }

        later.AddRange(s.Tick());
        later.AddRange(s.Tick());
        Assert.Single(later.OfType<Respawned>());
        Assert.DoesNotContain(later, e => e is Gained);
        Assert.Equal((true, full, Mode.Idle), (Of(s, "slime-a").Alive, Of(s, "slime-a").Health, MindOf(s, "slime-a").Mode));
        Assert.Equal((6 * M, 5 * M), (BodyOf(s, "slime-a").X, BodyOf(s, "slime-a").Y));
        Assert.Null(Of(s, "hero").Target);
        Assert.Single(Slay(s, "slime-a").OfType<Gained>());
    }

    [Fact]
    public void Respawn_zero_never_returns()
    {
        var s = World(5.0, 5.0, [new("slime-a", 6.0, 5.0, Config("passive", respawn: 0))]);
        Slay(s, "slime-a");
        Assert.DoesNotContain(Run(s, 2000), e => e is Respawned);
        Assert.False(Of(s, "slime-a").Alive);
    }

    [Fact]
    public void Respawn_waits_for_a_free_spot()
    {
        var s = World(5.0, 5.0, [new("slime-a", 6.0, 5.0, Config("passive", respawn: 60))]);
        Slay(s, "slime-a");
        s.Apply(new Steer("hero", 0)); // o herói anda até ficar sobre a origem da criatura
        for (var i = 0; i < 200 && BodyOf(s, "hero").X < 6 * M; i++)
        {
            s.Tick();
        }

        s.Apply(new Stop("hero"));
        Assert.DoesNotContain(Run(s, 200), e => e is Respawned);
        Assert.Equal(Mode.Respawn, MindOf(s, "slime-a").Mode);
        s.Apply(new Steer("hero", 64));
        Assert.Single(Run(s, 60).OfType<Respawned>());
        var (hero, slime) = (BodyOf(s, "hero"), BodyOf(s, "slime-a"));
        Assert.True(Math.Abs(hero.X - slime.X) >= 600_000 || Math.Abs(hero.Y - slime.Y) >= 600_000);
    }

    [Fact]
    public void Patrol_stays_in_its_area_and_the_same_seed_gives_the_same_walk()
    {
        SpatialSession Make() => World(2.0, 2.0, [new("slime-a", 12.0, 12.0, Config("passive", patrol: 3))]);
        var (first, second) = (Make(), Make());
        var modes = new HashSet<Mode>();
        var farthest = 0.0;
        Run(first, 3000, () =>
        {
            modes.Add(MindOf(first, "slime-a").Mode);
            farthest = Math.Max(farthest, Distance(BodyOf(first, "slime-a"), 12, 12));
        });
        Run(second, 3000);
        Assert.Contains(Mode.Patrol, modes);
        Assert.Contains(Mode.Idle, modes);
        Assert.InRange(farthest, 0.5, 3.5);
        Assert.Equal(first.Result(), second.Result());
        Assert.Equal(first.Result(), first.Replay());
    }

    [Fact]
    public void A_fight_replays_byte_for_byte_and_profiles_are_only_configuration()
    {
        Creature[] Creatures(string profile) => [new("slime-a", 8.0, 5.0, Config(profile, patrol: 2)), new("slime-b", 8.0, 9.0, Config("aggressive", patrol: 2))];
        var s = World(5.0, 5.0, Creatures("aggressive"));
        s.Apply(new SelectTarget("hero", "slime-a"));
        for (var i = 0; i < 400; i++)
        {
            if (Of(s, "hero").Alive && Of(s, "slime-a").Alive && s.State.Tick >= BodyOf(s, "hero").ReadyAt
                && Field.Reaches(s.Rules.Settings, BodyOf(s, "hero"), BodyOf(s, "slime-a"), 1))
            {
                if (Of(s, "hero").Target != "slime-a")
                {
                    s.Apply(new SelectTarget("hero", "slime-a")); // caiu e ressurgiu: o alvo foi limpo
                }

                s.Apply(new Attack("hero"));
            }

            s.Tick();
        }

        Assert.Equal(s.Result(), s.Replay());
        var calm = World(5.0, 5.0, Creatures("passive"));
        Assert.False(Attacked(Run(calm, 200), "slime-a"));
    }

    [Fact]
    public void Many_creatures_never_overlap_and_stay_on_free_ground()
    {
        var creatures = Enumerable.Range(0, 60).Select(i => new Creature(
            $"c{i:00}", 3.0 + (i % 10 * 2.0), 3.0 + (i / 10 * 2.0), Config(i % 3 == 0 ? "passive" : i % 3 == 1 ? "reactive" : "aggressive", patrol: 2))).ToArray();
        var s = World(12.0, 20.0, creatures, Wall(5.0, 16.0, 10.0, 16.5), Wall(14.0, 4.0, 14.5, 9.0));
        var radius = s.Rules.Physics!.Radius;
        for (var tick = 0; tick < 600; tick++)
        {
            s.Tick();
            var alive = s.State.Bodies.Where((_, i) => s.State.Combatants[i].Alive).ToArray();
            for (var a = 0; a < alive.Length; a++)
            {
                Assert.False(Ground.Blocked(s.Rules.Terrain!, s.Rules.Physics!, alive[a].X, alive[a].Y, alive[a].Z));
                for (var b = a + 1; b < alive.Length; b++)
                {
                    Assert.True(Math.Abs(alive[a].X - alive[b].X) >= 2 * radius || Math.Abs(alive[a].Y - alive[b].Y) >= 2 * radius);
                }
            }
        }
    }

    [Theory]
    [InlineData("hero", "profile", "passive")]
    [InlineData("slime-a", "attackRange", 100)]
    [InlineData("slime-a", "patrol", 20_000_000)]
    [InlineData("slime-a", "profile", "angry")]
    public void Invalid_behaviour_is_refused(string id, string field, object value)
    {
        var document = Document(5, 5, [new("slime-a", 6.0, 5.0, Config("passive"))]);
        var entity = document["entities"]!.AsArray().Single(e => (string)e!["id"]! == id)!.AsObject();
        entity["behavior"] ??= Config("passive");
        entity["behavior"]![field] = value is string text ? JsonValue.Create(text) : JsonValue.Create((int)value);
        Assert.Throws<ContractViolation>(() => SpatialSession.Start(Bytes(document)));
    }

    [Fact]
    public void Behaviour_needs_the_new_version_and_creatures_take_no_commands()
    {
        var document = Document(5, 5, [new("slime-a", 6.0, 5.0, Config("passive"))]);
        document["version"] = "0.4.0";
        Assert.Throws<ContractViolation>(() => SpatialSession.Start(Bytes(document)));

        document["version"] = "0.5.0";
        document["ticks"] = 1;
        document["commands"] = new JsonArray((JsonNode)new JsonObject { ["tick"] = 0, ["type"] = "stop", ["entity"] = "slime-a" });
        var (accepted, result) = ResultCodec.Execute(Bytes(document));
        Assert.False(accepted);
        Assert.Contains("\"version\":\"0.5.0\"", Encoding.UTF8.GetString(result));
        Assert.Contains("/commands/0/entity", Encoding.UTF8.GetString(result));
    }
}
