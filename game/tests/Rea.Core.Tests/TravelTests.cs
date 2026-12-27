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
    private static SpatialState Friend(SpatialRules rules, SpatialState state, double x, double y)
    {
        var at = Field.Find(state, "friend");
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
