using System.Text;
using System.Text.Json.Nodes;
using Rea.Contracts;
using Rea.Core.Rpg;
using Rea.Core.Spatial;
using Xunit;

namespace Rea.Core.Tests;

/// <summary>
/// LOTE055-A (cenário 0.16.0): o personagem vai sozinho até um ponto do terreno. Um destino recusado não muda nada; o controle
/// manual, o ataque e a habilidade vencem a viagem; o dano não; a derrota a encerra. Limites EXPERIMENTAIS (30 m, 4.000 células).
/// </summary>
public sealed class TravelTests
{
    private const long M = 1_000_000;

    private static JsonObject Yard(Action<JsonObject>? edit = null)
    {
        var document = JsonNode.Parse(File.ReadAllBytes(Path.Combine(AppContext.BaseDirectory, "fixtures", "valid/travel-fight.json")))!.AsObject();
        (document["ticks"], document["commands"]) = (0, new JsonArray());
        edit?.Invoke(document);
        return document;
    }

    private static (SpatialRules Rules, SpatialState State) Start(Action<JsonObject>? edit = null) =>
        Field.Start(ScenarioCodecV3.Parse(Encoding.UTF8.GetBytes(Yard(edit).ToJsonString())));

    /// <summary>O pátio sem ameaça: o slime que ataca à vista só revida.</summary>
    private static (SpatialRules Rules, SpatialState State) Calm(Action<JsonObject>? edit = null) => Start(d =>
    {
        Entity(d, "slime-a")["behavior"]!["profile"] = "reactive";
        Entity(d, "slime-a")["behavior"]!["patrol"] = 0;
        edit?.Invoke(d);
    });

    private static JsonNode Entity(JsonObject document, string id) => document["entities"]!.AsArray().First(e => (string)e!["id"]! == id)!;

    private static Body Hero(SpatialState state) => state.Bodies[Field.Find(state, "hero")];

    private static Fighter Orders(SpatialState state) => state.Fighters![Field.Find(state, "hero")];

    private static MoveTo To(double x, double y) => new("hero", (long)(x * M), (long)(y * M));

    private static SpatialState Do(SpatialRules rules, SpatialState state, RpgCommand command, List<RpgEvent>? events = null)
    {
        var (next, produced) = Field.Apply(rules, state, command, 0);
        events?.AddRange(produced);
        return next;
    }

    private static SpatialState Walk(SpatialRules rules, SpatialState state, int ticks, List<RpgEvent>? events = null)
    {
        for (var tick = 0; tick < ticks; tick++)
        {
            state = Field.Advance(rules, state, events ?? []);
        }

        return state;
    }

    /// <summary>Anda até a viagem acabar; falha se não acabar no prazo.</summary>
    private static SpatialState Finish(SpatialRules rules, SpatialState state, List<RpgEvent> events, int most = 300)
    {
        for (var tick = 0; tick < most && Orders(state).Travel is not null; tick++)
        {
            state = Field.Advance(rules, state, events);
        }

        Assert.Null(Orders(state).Travel);
        return state;
    }

    private static void Arrived(SpatialState state, List<RpgEvent> events, double x, double y)
    {
        Assert.Equal("arrived", events.OfType<TravelEnded>().Last(e => e.EntityId == "hero").Reason);
        var body = Hero(state);
        double dx = body.X - (x * M), dy = body.Y - (y * M);
        Assert.True((dx * dx) + (dy * dy) <= 0.25 * M * 0.25 * M, $"stopped at {body.X}, {body.Y}");
        Assert.False(body.Moving);
    }

    private static void Refused(RpgError error, SpatialRules rules, SpatialState state, RpgCommand command)
    {
        var (body, fighter) = (Hero(state), Orders(state));
        Assert.Equal(error, Assert.Throws<RpgViolation>(() => Field.Apply(rules, state, command, 0)).Error);
        Assert.Same(body, Hero(state));
        Assert.Same(fighter, Orders(state));
    }

    [Fact]
    public void The_versions_are_the_new_ones_and_the_limits_are_the_experimental_ones()
    {
        var (rules, state) = Start();
        Assert.Equal(("0.16.0", "0.15.0"), (ResultCodecV3.VersionOf(rules), SaveCodecV2.VersionOf(rules)));
        Assert.Equal((30 * M, 4000), (rules.Travel!.Range, rules.Travel.Search));
        Assert.Null(Orders(state).Travel);
    }

    [Fact]
    public void A_destination_is_reached_around_a_companion_and_up_the_ramp()
    {
        var (rules, state) = Calm();
        foreach (var (x, y) in new[] { (1.5, 3.5), (6.0, 1.5), (1.5, 6.0) })
        {
            var events = new List<RpgEvent>();
            state = Do(rules, state, To(x, y), events);
            Assert.Equal(((long)(x * M), (long)(y * M)), (Assert.Single(events.OfType<TravelStarted>()).X, ((TravelStarted)events[0]).Y));
            for (var tick = 0; tick < 300 && Orders(state).Travel is not null; tick++)
            {
                state = Field.Advance(rules, state, events);
                Assert.False(Ground.Overlaps(state.Combatants, state.Bodies, Field.Find(state, "hero"), Hero(state).X, Hero(state).Y, rules.Physics!.Radius));
                Assert.False(rules.Lore!.Blocks(Hero(state).X, Hero(state).Y, rules.Physics.Radius));
            }

            Arrived(state, events, x, y);
        }
    }

    [Theory]
    [InlineData(1.5, 2.5, RpgError.DestinationBlocked)] // o companheiro
    [InlineData(3.0, 1.0, RpgError.DestinationBlocked)] // o Vigia
    [InlineData(8.5, 1.5, RpgError.DestinationBlocked)] // fora do mundo
    [InlineData(3.25, 6.0, RpgError.NoRoute)] // o alto da parede
    public void A_refused_destination_keeps_the_travel_and_the_attack_order_as_they_were(double x, double y, RpgError error)
    {
        var (rules, state) = Calm();
        var walking = Walk(rules, Do(rules, state, To(1.5, 6)), 5);
        Refused(error, rules, walking, To(x, y));

        var fighting = Do(rules, Do(rules, state, new SelectTarget("hero", "slime-a")), new Engage("hero", "slash"));
        Refused(error, rules, fighting, To(x, y));
        Assert.NotNull(Orders(fighting).Order);
    }

    [Fact]
    public void Range_and_search_limits_come_from_the_scenario()
    {
        var (near, state) = Calm(d => d["travel"]!["range"] = 2 * M);
        Refused(RpgError.OutOfRange, near, state, To(1.5, 6));

        void Maze(JsonObject d)
        {
            // Uma parede entre o herói e o destino, com a passagem longe: a rota existe, mas pede mais de 64 células.
            d["terrain"]!["surfaces"] = new JsonArray(new JsonObject
            { ["x0"] = 4 * M, ["y0"] = 0, ["x1"] = 4_500_000, ["y1"] = 6 * M, ["axis"] = "none", ["h0"] = 3 * M, ["h1"] = 3 * M });
        }

        var (rules, open) = Calm(Maze);
        var events = new List<RpgEvent>();
        var end = Finish(rules, Do(rules, open, To(5.5, 1.5)), events);
        Arrived(end, events, 5.5, 1.5);

        var (tight, same) = Calm(d =>
        {
            Maze(d);
            d["travel"]!["search"] = 64;
        });
        Refused(RpgError.NoRoute, tight, same, To(5.5, 1.5));
    }

    [Fact]
    public void Limits_beyond_the_experimental_ceilings_are_not_accepted()
    {
        var scenario = ScenarioCodecV3.Parse(Encoding.UTF8.GetBytes(Yard().ToJsonString()));
        foreach (var spec in new[]
        {
            scenario.Travel! with { Range = Travel.MaxRange + 1 }, scenario.Travel with { Range = 0 },
            scenario.Travel with { Search = Travel.MaxSearch + 1 }, scenario.Travel with { Search = 1 },
        })
        {
            Assert.Equal(RpgError.InvalidDefinition, Assert.Throws<RpgViolation>(() => Field.Start(scenario with { Travel = spec })).Error);
        }
    }

    [Fact]
    public void A_new_destination_replaces_the_old_one_and_repeating_it_changes_nothing()
    {
        var (rules, state) = Calm();
        var walking = Walk(rules, Do(rules, state, To(1.5, 6)), 5);
        var events = new List<RpgEvent>();
        Assert.Same(walking, Do(rules, walking, To(1.5, 6), events));
        Assert.Empty(events);

        var turned = Do(rules, walking, To(6, 1.5), events);
        Assert.IsType<TravelStarted>(Assert.Single(events));
        Assert.Equal((6 * M, 1_500_000L), (Orders(turned).Travel!.X, Orders(turned).Travel!.Y));
        events.Clear();
        Arrived(Finish(rules, turned, events), events, 6, 1.5);
    }

    [Theory]
    [InlineData("steer")]
    [InlineData("stop")]
    [InlineData("jump")]
    [InlineData("cancel")]
    [InlineData("attack")]
    [InlineData("ability")]
    public void Manual_control_and_combat_orders_end_the_travel(string kind)
    {
        var (rules, state) = Calm();
        var walking = Walk(rules, Do(rules, Do(rules, state, new SelectTarget("hero", "slime-a")), To(1.5, 6)), 5);
        RpgCommand command = kind switch
        {
            "steer" => new Steer("hero", 64),
            "stop" => new Stop("hero"),
            "jump" => new Jump("hero"),
            "cancel" => new Cancel("hero"),
            "attack" => new Engage("hero", "slash"),
            _ => new Invoke("hero", "fortify"),
        };

        var events = new List<RpgEvent>();
        var after = Do(rules, walking, command, events);
        Assert.Null(Orders(after).Travel);
        Assert.Equal("cancelled", Assert.Single(events.OfType<TravelEnded>()).Reason);
        Assert.Equal(kind == "steer", Hero(after).Moving);
    }

    [Fact]
    public void Selecting_a_creature_neither_attacks_nor_stops_the_travel()
    {
        var (rules, state) = Calm();
        var walking = Walk(rules, Do(rules, state, To(1.5, 6)), 5);
        var events = new List<RpgEvent>();
        var after = Do(rules, walking, new SelectTarget("hero", "slime-a"), events);
        Assert.Equal(Orders(walking).Travel, Orders(after).Travel);
        Assert.Null(Orders(after).Order);
        Arrived(Finish(rules, after, events), events, 1.5, 6);
    }

    [Fact]
    public void A_destination_replaces_the_attack_order()
    {
        var (rules, state) = Calm();
        var fighting = Walk(rules, Do(rules, Do(rules, state, new SelectTarget("hero", "slime-a")), new Engage("hero", "slash")), 2);
        var events = new List<RpgEvent>();
        var walking = Do(rules, fighting, To(1.5, 6), events);
        Assert.Null(Orders(walking).Order);
        Assert.Equal(Stage.None, Orders(walking).Stage);
        Assert.Equal("cancelled", Assert.Single(events.OfType<Disengaged>()).Reason);
        Assert.IsType<TravelStarted>(events[^1]);
    }

    [Fact]
    public void Being_hit_does_not_cancel_the_travel()
    {
        // Sem o companheiro, o slime que ataca à vista escolhe o herói.
        var (rules, state) = Start(d => d["entities"]!.AsArray().Remove(Entity(d, "friend")));
        var events = new List<RpgEvent>();
        var hit = false;
        for (var tick = 0; tick < 900 && !hit; tick++)
        {
            if (Orders(state).Travel is null) // vai e volta até ser atingido no meio de um percurso
            {
                state = Do(rules, state, To(1.5, Hero(state).Y > 4 * M ? 1.5 : 6), events);
            }

            var (seen, travel) = (events.Count, Orders(state).Travel!);
            state = Field.Advance(rules, state, events);
            hit = events.Skip(seen).OfType<Damaged>().Any(d => d.TargetId == "hero") && Orders(state).Travel is { } now && now.X == travel.X && now.Y == travel.Y;
        }

        Assert.True(hit, "the creature never hit the hero on the way");
        Assert.DoesNotContain(events.OfType<TravelEnded>(), e => e.Reason == "cancelled");
    }

    [Fact]
    public void Defeat_ends_the_travel()
    {
        var (rules, state) = Start(d => d["entities"]!.AsArray().Remove(Entity(d, "friend")));
        Combatant[] combatants = [.. state.Combatants];
        var at = Field.Find(state, "hero");
        combatants[at] = combatants[at] with { Health = 1 };
        state = Do(rules, state with { Combatants = combatants }, To(1.5, 6));
        for (var tick = 0; tick < 900 && state.Combatants[at].Alive; tick++)
        {
            state = Field.Advance(rules, state, []);
            if (state.Combatants[at].Alive && Orders(state).Travel is null)
            {
                state = Do(rules, state, To(1.5, Hero(state).Y > 4 * M ? 1.5 : 6));
            }
        }

        Assert.False(state.Combatants[at].Alive);
        Assert.Null(Orders(state).Travel);
        Assert.False(Hero(state).Moving);
        Assert.Equal(RpgError.EntityDefeated, Assert.Throws<RpgViolation>(() => Field.Apply(rules, state, To(1.5, 6), 0)).Error);
    }

    /// <summary>Põe o companheiro em (x, y), pousado no chão.</summary>
    private static SpatialState Friend(SpatialRules rules, SpatialState state, double x, double y) => Place(rules, state, "friend", x, y);

    private static SpatialState Place(SpatialRules rules, SpatialState state, string id, double x, double y)
    {
        var at = Field.Find(state, id);
        Body[] bodies = [.. state.Bodies];
        var (px, py) = ((long)(x * M), (long)(y * M));
        bodies[at] = bodies[at] with { X = px, Y = py, Z = Ground.Support(rules.Terrain!, px, py, rules.Physics!.Radius) };
        return state with { Bodies = bodies };
    }

    [Fact]
    public void A_destination_that_becomes_occupied_is_given_up_after_a_limited_number_of_tries()
    {
        var (rules, state) = Calm();
        state = Friend(rules, Do(rules, state, To(1.5, 6)), 1.5, 6);
        var events = new List<RpgEvent>();
        var end = Finish(rules, state, events);
        Assert.Equal("unreachable", Assert.Single(events.OfType<TravelEnded>()).Reason);
        Assert.False(Hero(end).Moving);
    }

    [Fact]
    public void A_blockage_that_clears_in_time_is_recalculated_around()
    {
        var (rules, state) = Calm();
        var blocked = Friend(rules, Walk(rules, Do(rules, state, To(1.5, 6)), 3), 1.5, 6);
        var waiting = Walk(rules, blocked, 12);
        Assert.NotNull(Orders(waiting).Travel);
        var events = new List<RpgEvent>();
        Arrived(Finish(rules, Friend(rules, waiting, 1.5, 2.5), events), events, 1.5, 6);
    }

    [Fact]
    public void A_held_travel_does_not_move_until_it_is_authorised()
    {
        var (rules, state) = Calm();
        var walking = Walk(rules, Do(rules, state, To(1.5, 6)), 8);
        var (held, events) = Travel.Hold(rules, walking);
        var notice = Assert.IsType<TravelHeld>(Assert.Single(events));
        Assert.Null(notice.Problem);
        Assert.True(Orders(held).Travel!.Held);
        Assert.False(Hero(held).Moving);

        var still = Walk(rules, held, 90);
        Assert.Equal((Hero(held).X, Hero(held).Y), (Hero(still).X, Hero(still).Y));
        Assert.Same(still, Travel.Hold(rules, still).State); // já suspensa: nada muda

        var resumed = new List<RpgEvent>();
        var going = Do(rules, still, new ResumeTravel("hero"), resumed);
        Assert.False(Orders(going).Travel!.Held);
        Assert.IsType<TravelStarted>(Assert.Single(resumed));
        Refused(RpgError.NothingToResume, rules, going, new ResumeTravel("hero"));
        Arrived(Finish(rules, going, resumed), resumed, 1.5, 6);
    }

    [Fact]
    public void A_held_travel_that_no_longer_fits_stays_held_until_cancelled()
    {
        var (rules, state) = Calm();
        var held = Travel.Hold(rules, Do(rules, state, To(1.5, 6))).State;
        var occupied = Friend(rules, held, 1.5, 6);
        Assert.Equal(RpgError.DestinationBlocked, Assert.IsType<TravelHeld>(Assert.Single(Travel.Hold(rules, occupied).Events)).Problem);
        Refused(RpgError.DestinationBlocked, rules, occupied, new ResumeTravel("hero"));
        Assert.Null(Orders(Do(rules, occupied, new Cancel("hero"))).Travel);
        Assert.Null(Orders(Do(rules, occupied, new Steer("hero", 0))).Travel);
    }

    // LOTE055-B-R1: como no Vale, um objeto baixo entra 15 cm sob a base do corpo pousado no ponto de retorno (1,0; 3,5), sem
    // chegar ao centro dele: o corpo fica à altura do objeto, com o centro sobre o chão.
    private const long Low = 411_000;

    private static void Block(JsonObject document, long height) => document["terrain"]!["surfaces"]!.AsArray().Add(new JsonObject
    { ["x0"] = 500_000, ["y0"] = 3_650_000, ["x1"] = 1_900_000, ["y1"] = 4_150_000, ["axis"] = "none", ["h0"] = height, ["h1"] = height });

    /// <summary>Põe o herói parado em (x, y), sobre o que houver sob a base.</summary>
    private static SpatialState Stand(SpatialRules rules, SpatialState state, double x, double y)
    {
        var at = Field.Find(state, "hero");
        Body[] bodies = [.. state.Bodies];
        var (px, py) = ((long)(x * M), (long)(y * M));
        bodies[at] = bodies[at] with { X = px, Y = py, Z = Ground.Support(rules.Terrain!, px, py, rules.Physics!.Radius), Moving = false };
        return state with { Bodies = bodies };
    }

    /// <summary>Anda até a viagem acabar, conferindo a cada tick que o corpo só fez o que a física permite.</summary>
    private static SpatialState FinishByWalking(SpatialRules rules, SpatialState state, List<RpgEvent> events)
    {
        state = WalkWhile(rules, state, events, s => Orders(s).Travel is not null);
        Assert.Null(Orders(state).Travel);
        return state;
    }

    private static SpatialState WalkWhile(SpatialRules rules, SpatialState state, List<RpgEvent> events, Func<SpatialState, bool> going)
    {
        var at = Field.Find(state, "hero");
        for (var tick = 0; tick < 400 && going(state); tick++)
        {
            var before = Hero(state);
            state = Field.Advance(rules, state, events);
            var now = Hero(state);
            var step = (before.Speed / Motion.TickRate) + 1;
            Assert.True(Math.Abs(now.X - before.X) <= step && Math.Abs(now.Y - before.Y) <= step, $"jumped from {before} to {now}");
            Assert.True(Ground.Free(rules, state.Combatants, state.Bodies, at, now.X, now.Y, now.Z), $"inside something at {now}");
            Assert.True(now.Z - before.Z <= rules.Physics!.StepUp && before.Z - now.Z <= Math.Max(rules.Physics.StepDown, rules.Physics.MaxFall));
            Assert.True(now.Grounded || now.Vz < 0, "the travel never jumps");
        }

        return state;
    }

    private static bool HeroHit(List<RpgEvent> events) => events.OfType<Damaged>().Any(d => d.TargetId == "slime-a");

    /// <summary>O pátio calmo com o objeto na beira e o slime-a longe do alcance de quem está no ponto de retorno.</summary>
    private static (SpatialRules Rules, SpatialState State) Aside(long height, Action<JsonObject>? edit = null) => Calm(d =>
    {
        Block(d, height);
        (Entity(d, "slime-a")["x"], Entity(d, "slime-a")["y"]) = (1_500_000, 800_000);
        (Entity(d, "friend")["x"], Entity(d, "friend")["y"]) = (6_500_000, 2_300_000);
        edit?.Invoke(d);
    });

    /// <summary>Ordena o ataque ao slime-a, de longe, e anda até o primeiro dano ou até desistir.</summary>
    private static SpatialState Charge(SpatialRules rules, SpatialState state, List<RpgEvent> events)
    {
        state = Do(rules, Do(rules, state, new SelectTarget("hero", "slime-a"), events), new Engage("hero", "slash"), events);
        return WalkWhile(rules, state, events, s => !HeroHit(events) && Orders(s).Order is not null);
    }

    /// <summary>Deixa um drop de Ouro sem prazo em (x, y).</summary>
    private static SpatialState Loose(SpatialRules rules, SpatialState state, double x, double y)
    {
        var (px, py) = ((long)(x * M), (long)(y * M));
        var drop = new Drop(state.Dropped + 1, "slime-b", null, 5, px, py, Ground.Support(rules.Terrain!, px, py, rules.Physics!.Radius), 0);
        return state with { Drops = [.. state.Drops!, drop], Dropped = drop.Number };
    }

    /// <summary>Manda buscar o último drop e anda até a ida acabar.</summary>
    private static SpatialState Gather(SpatialRules rules, SpatialState state, List<RpgEvent> events)
    {
        state = Do(rules, state, new FetchDrop("hero", state.Drops![^1].Id), events);
        return WalkWhile(rules, state, events, s => Orders(s).Fetch is not null);
    }

    [Theory]
    [InlineData("attack")]
    [InlineData("fetch")]
    public void After_a_defeat_the_attack_and_the_fetch_leave_the_return_point(string order)
    {
        var (rules, state) = Start(d =>
        {
            d["entities"]!.AsArray().Remove(Entity(d, "friend"));
            Block(d, Low);
        });
        Combatant[] combatants = [.. state.Combatants];
        var at = Field.Find(state, "hero");
        combatants[at] = combatants[at] with { Health = 1 };
        state = state with { Combatants = combatants };
        var events = new List<RpgEvent>();
        for (var tick = 0; tick < 900 && !events.OfType<Revived>().Any(); tick++)
        {
            state = Field.Advance(rules, state, events);
        }

        Assert.Equal((1 * M, 3_500_000L, Low), (Hero(state).X, Hero(state).Y, Hero(state).Z));
        events.Clear();
        state = Place(rules, state, "slime-a", 1.5, 0.8); // o algoz continua por perto: o ataque tem de ser de longe
        if (order == "attack")
        {
            Charge(rules, state, events);
            Assert.True(HeroHit(events), string.Join("; ", events.OfType<Disengaged>()));
        }
        else
        {
            Gather(rules, Loose(rules, state, 1.5, 1.5), events);
            Assert.Single(events.OfType<Collected>());
        }
    }

    [Fact]
    public void Attack_and_fetch_leave_every_side_and_corner_of_a_low_block()
    {
        var (rules, state) = Aside(Low);
        var count = 0;
        var failed = new List<string>();
        for (var x = 0.52; x < 2.2; x += 0.13)
        {
            for (var y = 3.36; y < 4.45; y += 0.07)
            {
                var start = Stand(rules, state, x, y);
                if (Hero(start).Z != Low || (x is >= 0.5 and <= 1.9 && y is >= 3.65 and <= 4.15))
                {
                    continue;
                }

                count++;
                var hits = new List<RpgEvent>();
                Charge(rules, start, hits);
                var loot = new List<RpgEvent>();
                Gather(rules, Loose(rules, start, 1.5, 1.5), loot);
                if (!HeroHit(hits) || !loot.OfType<Collected>().Any())
                {
                    failed.Add($"({x:0.00}; {y:0.00}) hit={HeroHit(hits)} collected={loot.OfType<Collected>().Any()}");
                }
            }
        }

        Assert.InRange(count, 80, 300);
        Assert.True(failed.Count == 0, $"{failed.Count} of {count}: {string.Join(", ", failed.Take(8))}");
    }

    /// <summary>A ordem é aceita, como sempre, e desiste; a coleta é recusada.</summary>
    private static void Stays(SpatialRules rules, SpatialState state)
    {
        var events = new List<RpgEvent>();
        var after = Charge(rules, state, events);
        Assert.False(HeroHit(events));
        Assert.Equal("unreachable", Assert.Single(events.OfType<Disengaged>()).Reason);
        Assert.Equal((Hero(state).X, Hero(state).Y), (Hero(after).X, Hero(after).Y));
        var loose = Loose(rules, state, 1.5, 1.5);
        Refused(RpgError.DropUnreachable, rules, loose, new FetchDrop("hero", loose.Drops![^1].Id));
    }

    [Theory]
    [InlineData(1.0, 3.5, 3 * M)]
    [InlineData(1.0, 3.5, 975_993)]
    [InlineData(1.0, 3.9, Low)]
    [InlineData(1.0, 3.65, Low)]
    public void Attack_and_fetch_keep_the_height_limits(double x, double y, long height)
    {
        var (rules, state) = Aside(height);
        Stays(rules, Stand(rules, state, x, y));
    }

    [Fact]
    public void Attack_and_fetch_do_not_pass_through_walls_when_leaving_an_edge()
    {
        var (rules, state) = Aside(Low, d =>
        {
            foreach (var (x0, y0, x1, y1) in new[] { (0L, 2_700_000L, 2_200_000L, 3_000_000L), (1_900_000L, 2_700_000L, 2_200_000L, 4_800_000L), (0L, 4_500_000L, 2_200_000L, 4_800_000L) })
            {
                d["terrain"]!["surfaces"]!.AsArray().Add(new JsonObject
                { ["x0"] = x0, ["y0"] = y0, ["x1"] = x1, ["y1"] = y1, ["axis"] = "none", ["h0"] = 3 * M, ["h1"] = 3 * M });
            }
        });
        Stays(rules, Stand(rules, state, 1.0, 3.5));
    }

    /// <summary>Sem o bloco de viagem (saves já publicados), a reprodução não pode mudar: nem o ataque nem a coleta descem da beira.</summary>
    [Fact]
    public void Scenarios_without_travel_keep_the_old_attack_and_fetch()
    {
        var (rules, state) = Aside(Low, d =>
        {
            d["version"] = "0.15.0";
            d.Remove("travel");
        });
        Stays(rules, Stand(rules, state, 1.0, 3.5));
    }

    [Fact]
    public void After_a_defeat_the_travel_leaves_the_return_point_without_manual_help()
    {
        var (rules, state) = Start(d =>
        {
            d["entities"]!.AsArray().Remove(Entity(d, "friend"));
            Block(d, Low);
        });
        Combatant[] combatants = [.. state.Combatants];
        var at = Field.Find(state, "hero");
        combatants[at] = combatants[at] with { Health = 1 };
        state = state with { Combatants = combatants };
        var events = new List<RpgEvent>();
        for (var tick = 0; tick < 900 && !events.OfType<Revived>().Any(); tick++)
        {
            state = Field.Advance(rules, state, events);
        }

        Assert.Single(events.OfType<Revived>());
        Assert.Equal((1 * M, 3_500_000L, Low), (Hero(state).X, Hero(state).Y, Hero(state).Z));

        state = Do(rules, state, To(1.5, 1.5), events);
        Arrived(FinishByWalking(rules, state, events), events, 1.5, 1.5);
    }

    [Theory]
    [InlineData(1.5, 1.5)] // para o lado livre
    [InlineData(2.5, 3.5)] // ao longo do objeto
    [InlineData(1.0, 4.7)] // atrás do objeto: contorna
    public void A_body_resting_on_the_edge_of_a_low_block_travels_away_and_around_it(double x, double y)
    {
        var (rules, state) = Calm(d => Block(d, Low));
        state = Friend(rules, Stand(rules, state, 1.0, 3.5), 6.5, 2.3);
        Assert.Equal(Low, Hero(state).Z);
        var events = new List<RpgEvent>();
        state = Do(rules, state, To(x, y), events);
        var end = FinishByWalking(rules, state, events);
        Arrived(end, events, x, y);
        Assert.InRange(Hero(end).Z, 0, 250_000); // no chão ou no degrau vizinho, não mais no objeto
    }

    [Fact]
    public void Every_side_and_corner_of_a_low_block_can_be_left()
    {
        // Nenhuma posição depende de a amostra de 25 cm cair fora do objeto: todas as que só se encostam nele têm saída.
        var (rules, state) = Calm(d => Block(d, Low));
        state = Friend(rules, state, 6.5, 2.3);
        var count = 0;
        for (var x = 0.52; x < 2.2; x += 0.13)
        {
            for (var y = 3.36; y < 4.45; y += 0.07)
            {
                var start = Stand(rules, state, x, y);
                if (Hero(start).Z != Low || (x is >= 0.5 and <= 1.9 && y is >= 3.65 and <= 4.15))
                {
                    continue;
                }

                count++;
                var events = new List<RpgEvent>();
                Arrived(FinishByWalking(rules, Do(rules, start, To(1.5, 1.5), events), events), events, 1.5, 1.5);
            }
        }

        Assert.InRange(count, 80, 300);
    }

    [Fact]
    public void A_held_travel_resumes_from_the_edge_of_a_low_block()
    {
        var (rules, state) = Calm(d => Block(d, Low));
        state = Do(rules, Stand(rules, state, 1.0, 3.5), To(2.5, 3.5));
        var (held, notices) = Travel.Hold(rules, state);
        Assert.Null(Assert.IsType<TravelHeld>(Assert.Single(notices)).Problem);
        var events = new List<RpgEvent>();
        Arrived(FinishByWalking(rules, Do(rules, held, new ResumeTravel("hero"), events), events), events, 2.5, 3.5);
    }

    [Theory]
    [InlineData(1.0, 3.5, 3 * M)] // na beira de uma parede de 3 m: mais alto que o próprio salto
    [InlineData(1.0, 3.5, 975_993)] // uma unidade acima do salto
    [InlineData(1.0, 3.9, Low)] // com o centro sobre o objeto: desce-se andando pelas teclas, como antes
    [InlineData(1.0, 3.65, Low)] // com o centro na própria quina
    public void Height_limits_still_hold_for_other_raised_starts(double x, double y, long height)
    {
        var (rules, state) = Calm(d => Block(d, height));
        state = Stand(rules, state, x, y);
        Assert.Equal(height, Hero(state).Z);
        Refused(RpgError.NoRoute, rules, state, To(1.5, 1.5));

        // O movimento manual não mudou: anda para fora, cai e, no chão, a viagem é aceita.
        var walked = Walk(rules, Do(rules, state, new Steer("hero", 192)), 12);
        var landed = Walk(rules, Do(rules, walked, new Stop("hero")), 40);
        Assert.Equal((0L, true), (Hero(landed).Z, Hero(landed).Grounded));
        Assert.NotNull(Orders(Do(rules, landed, To(1.5, 1.5))).Travel);
    }

    [Fact]
    public void The_highest_edge_the_travel_leaves_is_what_a_jump_can_reach()
    {
        var (rules, state) = Calm(d => Block(d, 975_992));
        state = Stand(rules, state, 1.0, 3.5);
        var jumping = Do(rules, Stand(rules, state, 2.8, 3.5), new Jump("hero"));
        var top = 0L;
        for (var tick = 0; tick < 30; tick++)
        {
            jumping = Field.Advance(rules, jumping, []);
            top = Math.Max(top, Hero(jumping).Z);
        }

        Assert.Equal(975_992, top);
        var events = new List<RpgEvent>();
        Arrived(FinishByWalking(rules, Do(rules, state, To(1.5, 1.5), events), events), events, 1.5, 1.5);
    }

    [Fact]
    public void Leaving_an_edge_does_not_pass_through_bodies_or_walls()
    {
        // Paredes em volta do ponto de retorno: não há por onde sair, mesmo descendo do objeto.
        var (rules, state) = Calm(d =>
        {
            Block(d, Low);
            foreach (var (x0, y0, x1, y1) in new[] { (0L, 2_700_000L, 2_200_000L, 3_000_000L), (1_900_000L, 2_700_000L, 2_200_000L, 4_800_000L), (0L, 4_500_000L, 2_200_000L, 4_800_000L) })
            {
                d["terrain"]!["surfaces"]!.AsArray().Add(new JsonObject
                { ["x0"] = x0, ["y0"] = y0, ["x1"] = x1, ["y1"] = y1, ["axis"] = "none", ["h0"] = 3 * M, ["h1"] = 3 * M });
            }

            Entity(d, "friend")["x"] = 6_500_000;
            Entity(d, "friend")["y"] = 2_300_000;
        });
        Refused(RpgError.NoRoute, rules, Stand(rules, state, 1.0, 3.5), To(1.5, 1.5));
        Refused(RpgError.NoRoute, rules, Stand(rules, state, 1.0, 3.5), To(5.5, 3.5));

        // Um corpo no caminho é contornado: em nenhum tick os dois se sobrepõem (conferido por Ground.Free).
        var (open, yard) = Calm(d => Block(d, Low));
        yard = Friend(open, Stand(open, yard, 1.0, 3.5), 1.0, 2.6);
        var events = new List<RpgEvent>();
        Arrived(FinishByWalking(open, Do(open, yard, To(1.5, 1.5), events), events), events, 1.5, 1.5);
    }

    [Fact]
    public void Creatures_and_the_shared_route_keep_the_step_down_limit()
    {
        var (rules, state) = Calm(d => Block(d, Low));
        var body = Hero(Stand(rules, state, 1.0, 3.5));
        Assert.False(Navigation.Straight(rules, [], body.X, body.Y, 1 * M, 1_500_000));
        Assert.Null(Navigation.Next(rules, [], body.X, body.Y, 1 * M, 1_500_000, null, 0, 0, 0, 4000));
    }

    [Fact]
    public void Without_travel_there_is_nothing_to_hold_and_creatures_do_not_travel()
    {
        var (rules, state) = Calm();
        var (same, events) = Travel.Hold(rules, state);
        Assert.Same(state, same);
        Assert.Empty(events);
        Assert.Equal(RpgError.InvalidTarget, Assert.Throws<RpgViolation>(() => Field.Apply(rules, state, new MoveTo("slime-b", 5 * M, 6 * M), 0)).Error);
    }

    [Fact]
    public void Older_scenarios_do_not_know_the_travel_commands()
    {
        var (rules, state) = Field.Start(ScenarioCodecV3.Parse(Encoding.UTF8.GetBytes(Yard(d =>
        {
            d["version"] = "0.15.0";
            d.Remove("travel");
        }).ToJsonString())));
        Assert.Equal("0.15.0", ResultCodecV3.VersionOf(rules));
        Assert.Throws<ArgumentException>(() => Field.Apply(rules, state, To(1.5, 6), 0));
        Assert.Throws<ArgumentException>(() => Field.Apply(rules, state, new ResumeTravel("hero"), 0));
    }
}
