using System.Text;
using System.Text.Json.Nodes;
using Rea.Contracts;
using Rea.Core.Rpg;
using Rea.Core.Spatial;
using Xunit;

namespace Rea.Core.Tests;

/// <summary>LOTE-045-B: terreno, gravidade e salto, colisão com o terreno e entre entidades. Parâmetros EXPERIMENTAIS.</summary>
public sealed class TerrainTests
{
    private const long M = Motion.Unit;

    private static byte[] Read(string file) => File.ReadAllBytes(Path.Combine(AppContext.BaseDirectory, "fixtures", file));

    private static JsonObject Surface(double x0, double y0, double x1, double y1, double h0, double? h1 = null, string axis = "none") => new()
    {
        ["x0"] = (long)(x0 * M), ["y0"] = (long)(y0 * M), ["x1"] = (long)(x1 * M), ["y1"] = (long)(y1 * M),
        ["axis"] = axis, ["h0"] = (long)(h0 * M), ["h1"] = (long)((h1 ?? h0) * M),
    };

    /// <summary>Sessão no cenário vazio de 8 x 8 m com as superfícies dadas; herói em (hx, hy), criaturas nos cantos distantes.</summary>
    private static SpatialSession World(double hx, double hy, double speed = SpatialMigration.CharacterSpeed, params JsonObject[] surfaces)
    {
        var document = JsonNode.Parse(Read("valid/terrain-idle.json"))!.AsObject();
        document["terrain"]!["surfaces"] = new JsonArray([.. surfaces.Select(s => s.DeepClone())]);
        var entities = document["entities"]!.AsArray();
        entities[0]!["x"] = (long)(hx * M);
        entities[0]!["y"] = (long)(hy * M);
        entities[0]!["speed"] = (long)speed;
        entities[1]!["x"] = (long)(7.5 * M);
        entities[1]!["y"] = (long)(0.5 * M);
        entities[2]!["x"] = (long)(7.5 * M);
        entities[2]!["y"] = (long)(7.5 * M);
        return SpatialSession.Start(Encoding.UTF8.GetBytes(document.ToJsonString()));
    }

    private static Body Hero(SpatialSession s) => s.State.Bodies[0];

    private static void Run(SpatialSession s, int ticks, Action<int>? each = null)
    {
        for (var i = 0; i < ticks; i++)
        {
            s.Tick();
            each?.Invoke(i);
        }
    }

    [Theory]
    [InlineData("terrain-field")]
    [InlineData("terrain-ramp")]
    [InlineData("terrain-jump-box")]
    [InlineData("terrain-fast")]
    [InlineData("behaviour-fight")] // LOTE-046-C: rea.scenario 0.5.0
    [InlineData("combat-fight")] // LOTE-047-A: rea.scenario 0.6.0
    [InlineData("abilities-fight")] // LOTE-047-B: rea.scenario 0.7.0
    [InlineData("items-fight")] // LOTE-048-A: rea.scenario 0.8.0
    [InlineData("loot-fight")] // LOTE-048-B: rea.scenario 0.9.0
    [InlineData("drops-fight")] // LOTE-048-B-R1: rea.scenario 0.10.0
    [InlineData("quests-fight")] // LOTE-049-A: rea.scenario 0.12.0
    [InlineData("vitality-fight")] // LOTE-050-A: rea.scenario 0.13.0
    [InlineData("trainer-fight")] // LOTE052: rea.scenario 0.14.0
    [InlineData("merchant-fight")] // LOTE053: rea.scenario 0.15.0
    [InlineData("travel-fight")] // LOTE055-A: rea.scenario 0.16.0
    [InlineData("long-travel")] // LOTE058-A: rea.scenario 0.17.0
    public void Terrain_fixtures_match_the_committed_golden_results(string name)
    {
        var (accepted, document) = ResultCodec.Execute(Read($"valid/{name}.json"));
        Assert.True(accepted, Encoding.UTF8.GetString(document));
        Assert.Equal(Encoding.UTF8.GetString(Read($"valid/{name}.result.json")).TrimEnd('\n'), Encoding.UTF8.GetString(document));
    }

    [Fact]
    public void Entities_start_standing_on_the_terrain()
    {
        var s = World(2.0, 2.0, surfaces: Surface(1, 1, 3, 3, 0.25));
        Assert.Equal((0.25 * M, true, 0L), (Hero(s).Z, Hero(s).Grounded, Hero(s).Vz));
    }

    [Fact]
    public void Height_follows_a_ramp_exactly_and_the_ramp_is_climbed_at_any_speed()
    {
        // Rampa de 0 a 2 m em 8 m (0,25): a altura sob a base é a da borda da frente, em inteiros.
        foreach (var speed in new long[] { 1_500_000, SpatialMigration.CharacterSpeed, 40 * M, Motion.MaxSpeed })
        {
            var s = World(1.0, 4.0, speed, Surface(0, 0, 8, 8, 0, 2, "x"));
            s.Apply(new Steer("hero", 0));
            Run(s, 600);
            Assert.Equal(7.5 * M, Hero(s).X);
            Assert.True(Hero(s).Grounded);
            var expected = Ground.Support(s.Rules.Terrain!, Hero(s).X, Hero(s).Y, s.Rules.Physics!.Radius);
            Assert.Equal(expected, Hero(s).Z);
        }
    }

    [Fact]
    public void Slope_is_followed_without_leaving_the_ground_going_down()
    {
        var s = World(7.0, 4.0, SpatialMigration.CharacterSpeed, Surface(0, 0, 8, 8, 0, 2, "x"));
        s.Apply(new Steer("hero", 128));
        Run(s, 200, _ => Assert.True(Hero(s).Grounded));
    }

    [Fact]
    public void A_ramp_steeper_than_the_step_limit_is_a_wall()
    {
        // 3 m em 2 m (1,5) passa do limite de 1,0; 0,5 m em 2 m (0,25), não.
        var steep = World(1.0, 4.0, 5 * M, Surface(3, 0, 5, 8, 0, 3, "x"));
        steep.Apply(new Steer("hero", 0));
        Run(steep, 120);
        Assert.InRange(Hero(steep).X, 0, (3 * M) - 300_000);
        Assert.Equal(0, Hero(steep).Z);
        var gentle = World(1.0, 4.0, 5 * M, Surface(3, 0, 5, 8, 0, 0.5, "x"));
        gentle.Apply(new Steer("hero", 0));
        Run(gentle, 120);
        Assert.Equal(7.5 * M, Hero(gentle).X);
    }

    [Fact]
    public void A_low_step_is_climbed_and_a_high_one_is_not()
    {
        var low = World(1.0, 4.0, 5 * M, Surface(3, 0, 8, 8, 0.3));
        low.Apply(new Steer("hero", 0));
        Run(low, 120);
        Assert.Equal((7.5 * M, 0.3 * M), (Hero(low).X, (double)Hero(low).Z));
        var high = World(1.0, 4.0, 5 * M, Surface(3, 0, 8, 8, 0.3001));
        high.Apply(new Steer("hero", 0));
        Run(high, 120);
        Assert.Equal((3 * M) - 300_000, Hero(high).X); // encosta no degrau, rente, sem fresta
    }

    [Fact]
    public void Jump_rises_falls_and_lands_on_the_same_height_deterministically()
    {
        var s = World(2.0, 2.0);
        s.Apply(new Jump("hero"));
        var heights = new List<long>();
        Run(s, 60, _ => heights.Add(Hero(s).Z));
        var apex = heights.Max();
        Assert.InRange(apex, 900_000, 1_300_000);
        var landed = heights.FindIndex(h => h == 0);
        Assert.InRange(landed, 15, 25);
        Assert.All(heights.Skip(landed), h => Assert.Equal(0, h));
        Assert.True(Hero(s).Grounded);
        Assert.Equal(0, Hero(s).Vz);
        var again = World(2.0, 2.0);
        again.Apply(new Jump("hero"));
        var second = new List<long>();
        Run(again, 60, _ => second.Add(Hero(again).Z));
        Assert.Equal(heights, second);
    }

    [Fact]
    public void Jump_is_refused_in_the_air_and_does_not_touch_the_combat_interval()
    {
        var s = World(2.0, 2.0);
        var before = Hero(s).ReadyAt;
        s.Apply(new Jump("hero"));
        Assert.Equal(before, Hero(s).ReadyAt);
        s.Tick();
        var snapshot = s.Result();
        Assert.Equal(RpgError.NotGrounded, Assert.Throws<RpgViolation>(() => s.Apply(new Jump("hero"))).Error);
        Assert.Equal(snapshot, s.Result());
        Assert.Equal(RpgError.EntityDefeated, RpgError.EntityDefeated);
    }

    [Fact]
    public void A_box_needs_a_jump_to_be_crossed_and_the_jump_clears_it()
    {
        var walk = World(2.0, 1.0, 5 * M, Surface(0, 3, 8, 3.5, 0.8));
        walk.Apply(new Steer("hero", 64));
        Run(walk, 120);
        Assert.Equal((3 * M) - 300_000, Hero(walk).Y);
        var hop = World(2.0, 1.0, 5 * M, Surface(0, 3, 8, 3.5, 0.8));
        hop.Apply(new Steer("hero", 64));
        Run(hop, 20);
        hop.Apply(new Jump("hero"));
        Run(hop, 120);
        Assert.Equal(7.5 * M, Hero(hop).Y); // passou e seguiu até a borda do mundo
    }

    [Fact]
    public void Walls_stop_flush_and_the_other_axis_slides()
    {
        var s = World(2.0, 2.0, 5 * M, Surface(3, 0, 3.5, 8, 3));
        s.Apply(new Steer("hero", 32)); // diagonal: +x e +y
        Run(s, 60);
        Assert.Equal((3 * M) - 300_000, Hero(s).X);
        Assert.Equal(0, Hero(s).RestX);
        Assert.True(Hero(s).Y > 4 * M);
        Assert.Equal(0.0, Hero(s).Z);
    }

    [Fact]
    public void Nothing_crosses_a_thin_wall_at_any_speed_or_heading()
    {
        var wall = Surface(4, 0, 4.05, 8, 3);
        foreach (var speed in new long[] { 5 * M, 30 * M, 70 * M, Motion.MaxSpeed })
        {
            foreach (var side in new[] { 1.0, 7.0 })
            {
                for (var heading = 0; heading < Motion.Headings; heading++)
                {
                    var s = World(side, 4.0, speed, wall);
                    s.Apply(new Steer("hero", heading));
                    Run(s, 20, _ =>
                    {
                        var x = Hero(s).X;
                        Assert.True(side < 4 ? x <= (4 * M) - 300_000 : x >= (4.05 * M) + 300_000, $"crossed at {heading}, {speed}");
                    });
                }
            }
        }
    }

    [Fact]
    public void Walking_off_a_ledge_falls_at_most_at_the_limit_and_lands()
    {
        var s = World(2.0, 2.0, 5 * M, Surface(0, 0, 4, 8, 6));
        Assert.Equal(6 * M, Hero(s).Z);
        s.Apply(new Steer("hero", 0));
        long worst = 0;
        Run(s, 200, _ => worst = Math.Min(worst, Hero(s).Vz));
        Assert.Equal(-s.Rules.Physics!.MaxFall, worst);
        Assert.Equal((0L, true, 0L), (Hero(s).Z, Hero(s).Grounded, Hero(s).Vz));
    }

    [Fact]
    public void A_small_drop_is_walked_down_and_a_big_one_is_a_fall()
    {
        var small = World(2.0, 2.0, 5 * M, Surface(0, 0, 4, 8, 0.3));
        small.Apply(new Steer("hero", 0));
        Run(small, 60, _ => Assert.True(Hero(small).Grounded));
        var big = World(2.0, 2.0, 5 * M, Surface(0, 0, 4, 8, 0.6));
        big.Apply(new Steer("hero", 0));
        var fell = false;
        Run(big, 60, _ => fell |= !Hero(big).Grounded);
        Assert.True(fell);
    }

    [Fact]
    public void The_world_border_still_slides()
    {
        var s = World(1.0, 1.0, 5 * M);
        s.Apply(new Steer("hero", 160)); // −x e −y
        Run(s, 120);
        Assert.Equal((Motion.Edge, Motion.Edge), (Hero(s).X, Hero(s).Y));
    }

    [Fact]
    public void Living_entities_block_each_other_and_do_not_serve_as_a_floor()
    {
        var s = World(5.0, 7.5, 4 * M);
        // slime-b está em (7,5; 7,5): o herói anda até ele e para a duas meias-larguras.
        s.Apply(new Steer("hero", 0));
        Run(s, 120);
        Assert.Equal((7.5 * M) - (2 * s.Rules.Physics!.Radius), Hero(s).X);
        // Saltar sobre ele não é possível: a coluna bloqueia em qualquer altura.
        s.Apply(new Jump("hero"));
        Run(s, 40);
        Assert.Equal((7.5 * M) - (2 * s.Rules.Physics.Radius), Hero(s).X);
        Assert.Equal(0, Hero(s).Z);
    }

    [Fact]
    public void Random_play_never_overlaps_enters_walls_or_leaves_the_world()
    {
        var document = JsonNode.Parse(Read("valid/terrain-field.json"))!.AsObject();
        document["ticks"] = 0;
        document["commands"] = new JsonArray();
        var s = SpatialSession.Start(Encoding.UTF8.GetBytes(document.ToJsonString()));
        var random = new SplitMix64(7);
        var (rules, ids) = (s.Rules, s.State.Combatants.Select(c => c.Id).ToArray());
        for (var tick = 0; tick < 10_000; tick++)
        {
            foreach (var id in ids)
            {
                var pick = random.NextBelow(40);
                try
                {
                    if (pick == 0)
                    {
                        s.Apply(new Steer(id, (int)random.NextBelow(256)));
                    }
                    else if (pick == 1)
                    {
                        s.Apply(new Jump(id));
                    }
                    else if (pick == 2)
                    {
                        s.Apply(new Stop(id));
                    }
                }
                catch (RpgViolation violation) when (violation.Error is RpgError.NotGrounded or RpgError.EntityDefeated)
                {
                }
            }

            s.Tick();
            var bodies = s.State.Bodies;
            for (var i = 0; i < bodies.Count; i++)
            {
                var b = bodies[i];
                Assert.True(Field.Inside(rules.Combat.World, b.X, b.Y));
                var support = Ground.Support(rules.Terrain!, b.X, b.Y, rules.Physics!.Radius);
                Assert.True(b.Z >= support, $"inside the ground at tick {tick}");
                Assert.True(!b.Grounded || b.Z == support);
                for (var j = i + 1; j < bodies.Count; j++)
                {
                    Assert.False(Math.Abs(bodies[j].X - b.X) < 2 * rules.Physics.Radius && Math.Abs(bodies[j].Y - b.Y) < 2 * rules.Physics.Radius,
                        $"overlap at tick {tick}");
                }
            }
        }

        Assert.Equal(s.Replay(), s.Result());
    }

    [Fact]
    public void Same_commands_give_the_same_bytes_whatever_the_slicing_of_the_run()
    {
        var one = ResultCodec.Execute(Read("valid/terrain-field.json")).Document;
        var two = ResultCodec.Execute(Read("valid/terrain-field.json")).Document;
        Assert.Equal(one, two);
        var parsed = ScenarioCodecV3.Parse(Read("valid/terrain-field.json"));
        var (rules, state) = Field.Start(parsed);
        var events = new List<RpgEvent>();
        // Em fatias de 7 ticks, como um cliente com outro FPS pediria.
        for (long until = 7; ; until += 7)
        {
            state = Field.Run(rules, state, [.. parsed.Commands.Where(c => c.Tick < until && c.Tick >= state.Tick)], Math.Min(until, parsed.Ticks), events);
            if (until >= parsed.Ticks)
            {
                break;
            }
        }

        Assert.Equal(one, ResultCodecV3.Ok(rules, state, events));
    }

    [Fact]
    public void A_flat_scenario_is_unchanged_by_the_physics_code()
    {
        var (accepted, document) = ResultCodec.Execute(Read("valid/field.json"));
        Assert.True(accepted);
        Assert.Contains("\"version\":\"0.3.0\"", Encoding.UTF8.GetString(document));
        Assert.DoesNotContain("grounded", Encoding.UTF8.GetString(document));
    }

    [Fact]
    public void A_plain_session_moves_to_the_terrain_world_keeping_state_and_refuses_other_scenarios()
    {
        var old = SpatialSession.Start(Read("valid/field-idle.json"));
        old.Apply(new Steer("hero", 20));
        Run(old, 90);
        old.Apply(new Stop("hero"));
        var target = Read("valid/terrain-idle.json");
        var source = new MigrationSource("0.2.0", "field", 1, new string('a', 64));
        var moved = SpatialMigration.ToTerrain(old, target, source);
        Assert.Equal(0, moved.State.Tick);
        Assert.Equal(old.State.Random, moved.State.Random);
        Assert.Equal(old.State.Bodies[0].X, moved.State.Bodies[0].X);
        Assert.All(moved.State.Bodies, b => Assert.True(b.Grounded && b.Vz == 0));
        var other = JsonNode.Parse(target)!.AsObject();
        other["seed"] = 1;
        Assert.Throws<ContractViolation>(() => SpatialMigration.ToTerrain(old, Encoding.UTF8.GetBytes(other.ToJsonString()), source));
        Assert.Throws<ContractViolation>(() => SpatialMigration.ToTerrain(moved, target, source));
    }
}
