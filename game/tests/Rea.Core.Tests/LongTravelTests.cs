using System.Text;
using System.Text.Json.Nodes;
using Rea.Contracts;
using Rea.Core.Rpg;
using Rea.Core.Spatial;
using Xunit;

namespace Rea.Core.Tests;

/// <summary>
/// LOTE058-A (cenário 0.17.0): destinos além de 30 m, busca esgotada distinta de falta de rota e o orçamento experimental de
/// 8.000 células no Vale. O 0.16.0 continua com os seus limites e respostas. Valores EXPERIMENTAIS.
/// </summary>
public sealed class LongTravelTests
{
    private const long M = 1_000_000;

    /// <summary>O pátio de 48 x 8 m da fixture, com uma parede a 10 m que deixa 2 m de passagem, e sem ameaça.</summary>
    private static JsonObject Yard(Action<JsonObject>? edit = null)
    {
        var document = Fixture("valid/long-travel.json");
        (document["ticks"], document["commands"]) = (0, new JsonArray());
        var slime = Entity(document, "slime-a")["behavior"]!;
        (slime["profile"], slime["patrol"]) = ("reactive", 0);
        edit?.Invoke(document);
        return document;
    }

    private static JsonObject Fixture(string name) =>
        JsonNode.Parse(File.ReadAllBytes(Path.Combine(AppContext.BaseDirectory, "fixtures", name)))!.AsObject();

    private static (SpatialRules Rules, SpatialState State) Start(JsonObject document) =>
        Field.Start(ScenarioCodecV3.Parse(Encoding.UTF8.GetBytes(document.ToJsonString())));

    private static (SpatialRules Rules, SpatialState State) Calm(Action<JsonObject>? edit = null) => Start(Yard(edit));

    /// <summary>O mesmo pátio no 0.16.0, com os tetos dele.</summary>
    private static void Short(JsonObject document)
    {
        document["version"] = "0.16.0";
        document["travel"]!["range"] = 30 * M;
        document["travel"]!["search"] = 4000;
    }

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

    private static SpatialState Finish(SpatialRules rules, SpatialState state, List<RpgEvent> events, int most)
    {
        for (var tick = 0; tick < most && Orders(state).Travel is not null; tick++)
        {
            state = Field.Advance(rules, state, events);
        }

        Assert.Null(Orders(state).Travel);
        return state;
    }

    private static RpgError Refused(SpatialRules rules, SpatialState state, RpgCommand command)
    {
        var (body, fighter) = (Hero(state), Orders(state));
        var error = Assert.Throws<RpgViolation>(() => Field.Apply(rules, state, command, 0)).Error;
        Assert.Same(body, Hero(state));
        Assert.Same(fighter, Orders(state));
        return error;
    }

    private static SpatialState Place(SpatialRules rules, SpatialState state, string id, long x, long y)
    {
        var at = Field.Find(state, id);
        Body[] bodies = [.. state.Bodies];
        bodies[at] = bodies[at] with { X = x, Y = y, Z = Ground.Support(rules.Terrain!, x, y, rules.Physics!.Radius), RestX = 0, RestY = 0 };
        return state with { Bodies = bodies };
    }

    [Fact]
    public void The_versions_are_the_new_ones_and_the_limits_are_the_experimental_ones()
    {
        var (rules, _) = Calm();
        Assert.Equal(("0.17.0", "0.16.0"), (ResultCodecV3.VersionOf(rules), SaveCodecV2.VersionOf(rules)));
        Assert.Equal((80 * M, 8000, true), (rules.Travel!.Range, rules.Travel.Search, rules.Travel.Extended));

        var (old, _) = Calm(Short);
        Assert.Equal(("0.16.0", "0.15.0"), (ResultCodecV3.VersionOf(old), SaveCodecV2.VersionOf(old)));
        Assert.False(old.Travel!.Extended);
    }

    [Fact]
    public void A_destination_beyond_thirty_metres_is_reached_around_the_wall()
    {
        var (rules, state) = Calm();
        var from = (Hero(state).X, Hero(state).Y);
        var events = new List<RpgEvent>();
        var end = Finish(rules, Do(rules, state, To(45, 1.5), events), events, 900);
        Assert.Equal("arrived", events.OfType<TravelEnded>().Single().Reason);
        Assert.True(Navigation.Far(Hero(end).X, Hero(end).Y, from.X, from.Y, 40 * M));

        var (old, same) = Calm(Short);
        Assert.Equal(RpgError.OutOfRange, Refused(old, same, To(45, 1.5)));
    }

    [Fact]
    public void Limits_beyond_the_ceilings_of_each_version_are_not_accepted()
    {
        var far = ScenarioCodecV3.Parse(Encoding.UTF8.GetBytes(Yard().ToJsonString()));
        var near = ScenarioCodecV3.Parse(Encoding.UTF8.GetBytes(Yard(Short).ToJsonString()));
        foreach (var scenario in new[]
        {
            far with { Travel = far.Travel! with { Range = Travel.MaxExtendedRange + 1 } },
            far with { Travel = far.Travel! with { Search = Travel.MaxExtendedSearch + 1 } },
            near with { Travel = near.Travel! with { Range = Travel.MaxRange + 1 } },
            near with { Travel = near.Travel! with { Search = Travel.MaxSearch + 1 } },
        })
        {
            Assert.Equal(RpgError.InvalidDefinition, Assert.Throws<RpgViolation>(() => Field.Start(scenario)).Error);
        }
    }

    [Fact]
    public void A_search_that_runs_out_of_budget_is_not_the_same_as_no_route()
    {
        var (tight, state) = Calm(d => d["travel"]!["search"] = 64);
        Assert.Equal(RpgError.SearchExhausted, Refused(tight, state, To(45, 1.5)));
        Assert.Equal("SEARCH_EXHAUSTED", ResultCodecV2.Code(RpgError.SearchExhausted));

        // O alto da parede: com orçamento para a grade inteira, está provado que não há caminho.
        var (rules, open) = Calm();
        Assert.Equal(RpgError.NoRoute, Refused(rules, open, To(10.25, 3)));

        // No 0.16.0 as duas coisas continuam com o mesmo nome.
        var (old, same) = Calm(d =>
        {
            Short(d);
            d["travel"]!["search"] = 64;
        });
        Assert.Equal(RpgError.NoRoute, Refused(old, same, To(20, 1.5)));
    }

    [Fact]
    public void A_refusal_keeps_the_travel_under_way_and_repeating_the_destination_changes_nothing()
    {
        var (rules, state) = Calm(d => d["travel"]!["search"] = 64);
        var walking = Do(rules, state, To(1.5, 6));
        Assert.Equal(RpgError.SearchExhausted, Refused(rules, walking, To(45, 1.5)));

        var events = new List<RpgEvent>();
        for (var i = 0; i < 32; i++)
        {
            Assert.Same(walking, Do(rules, walking, To(1.5, 6), events));
        }

        Assert.Empty(events);
    }

    /// <summary>
    /// O pátio de 8 x 8 m com uma parede a 4 m e duas passagens de 1,25 m: a da frente do herói e outra no fim. Com o
    /// companheiro na primeira, só sobra a volta longa. Os NPCs do pátio ficam todos acima de y = 2,5 m.
    /// </summary>
    private static void TwoDoors(JsonObject document, int search)
    {
        document["world"]!["width"] = 8;
        JsonObject Wall(long from, long to) => new()
        { ["x0"] = 4 * M, ["y0"] = from, ["x1"] = 4_500_000, ["y1"] = to, ["axis"] = "none", ["h0"] = 3 * M, ["h1"] = 3 * M };
        document["terrain"]!["surfaces"] = new JsonArray(Wall(0, 3 * M), Wall(4_250_000, 6_750_000));
        Entity(document, "hero")["y"] = 3_750_000;
        document["travel"]!["search"] = search;
    }

    [Theory]
    [InlineData(64, false, "exhausted")]
    [InlineData(8000, false, "arrived")] // com orçamento, dá a volta
    [InlineData(64, true, "unreachable")] // o 0.16.0 não distingue
    public void A_travel_that_loses_its_way_says_why_it_was_given_up(int search, bool previous, string reason)
    {
        var (rules, state) = Calm(d =>
        {
            TwoDoors(d, Math.Min(search, previous ? 4000 : 8000));
            if (previous)
            {
                d["version"] = "0.16.0";
                d["travel"]!["range"] = 30 * M;
            }
        });
        var events = new List<RpgEvent>();
        state = Do(rules, state, To(6.5, 3.75), events);
        state = Place(rules, state, "friend", 4_250_000, 3_750_000);
        Finish(rules, state, events, 900);
        Assert.Equal(reason, events.OfType<TravelEnded>().Single(e => e.EntityId == "hero").Reason);
    }

    /// <summary>O Vale do cliente como cenário 0.17.0, com as criaturas quietas.</summary>
    private static (SpatialRules Rules, SpatialState State) Valley()
    {
        var document = Fixture("region-travel-scenario.json");
        document["version"] = "0.17.0";
        document["travel"]!["range"] = Travel.MaxExtendedRange;
        document["travel"]!["search"] = Travel.MaxExtendedSearch;
        foreach (var entity in document["entities"]!.AsArray())
        {
            if (entity!["behavior"] is { } behavior)
            {
                (behavior["profile"], behavior["patrol"]) = ("passive", 0);
            }
        }

        return Start(document);
    }

    /// <summary>As ligações da grade de rota, como a busca as vê, sem corpos (um corpo só tira caminho).</summary>
    private static (int Width, List<int>[] Links) Grid(SpatialRules rules)
    {
        const long cell = Navigation.Cell;
        var (width, height) = ((int)(rules.Combat.World.Width * M / cell), (int)(rules.Combat.World.Height * M / cell));
        var radius = rules.Physics!.Radius;
        (long X, long Y) Middle(int i, int j) => ((i * cell) + (cell / 2), (j * cell) + (cell / 2));
        bool Walks((long X, long Y) a, (long X, long Y) b) => Navigation.Straight(rules, [], a.X, a.Y, b.X, b.Y);
        var links = new List<int>[width * height];
        for (var node = 0; node < links.Length; node++)
        {
            var (i, j) = (node % width, node / width);
            links[node] = [];
            foreach (var (sx, sy) in new[] { (1, 0), (0, 1), (-1, 0), (0, -1), (1, 1), (-1, 1), (-1, -1), (1, -1) })
            {
                var (ni, nj) = (i + sx, j + sy);
                if (ni < 0 || nj < 0 || ni >= width || nj >= height)
                {
                    continue;
                }

                var there = Middle(ni, nj);
                if (rules.Lore?.Blocks(there.X, there.Y, radius) != true && Walks(Middle(i, j), there)
                    && (sx == 0 || sy == 0 || (Walks(Middle(i, j), Middle(ni, j)) && Walks(Middle(i, j), Middle(i, nj)))))
                {
                    links[node].Add((nj * width) + ni);
                }
            }
        }

        return (width, links);
    }

    private static List<int> Reach(List<int>[] links, int start)
    {
        var seen = new bool[links.Length];
        var found = new List<int> { start };
        seen[start] = true;
        for (var head = 0; head < found.Count; head++)
        {
            foreach (var next in links[found[head]])
            {
                if (!seen[next])
                {
                    seen[next] = true;
                    found.Add(next);
                }
            }
        }

        return found;
    }

    /// <summary>
    /// Guarda do orçamento: de nenhuma célula do Vale se alcança mais do que uma busca pode abrir, então ela não desiste de um
    /// destino alcançável. Se o mapa crescer e isto falhar, o orçamento de 8.000 precisa ser revisto com medições.
    /// </summary>
    [Fact]
    public void The_budget_covers_everything_reachable_from_any_cell_of_the_valley()
    {
        var (rules, _) = Valley();
        var (_, links) = Grid(rules);
        var largest = Enumerable.Range(0, links.Length).Max(node => Reach(links, node).Count);
        Assert.InRange(largest, 7000, Travel.MaxExtendedSearch);
    }

    [Fact]
    public void The_far_ends_of_the_valley_are_accepted_and_reached()
    {
        var (rules, start) = Valley();
        var hero = Field.Find(start, "hero");
        var camp = (Hero(start).X, Hero(start).Y);
        var (width, links) = Grid(rules);
        var free = Reach(links, (int)((camp.Y / Navigation.Cell * width) + (camp.X / Navigation.Cell)))
            .Select(n => (X: (n % width * Navigation.Cell) + (Navigation.Cell / 2), Y: (n / width * Navigation.Cell) + (Navigation.Cell / 2)))
            .Where(p => Ground.Free(rules, start.Combatants, start.Bodies, hero, p.X, p.Y, Ground.Support(rules.Terrain!, p.X, p.Y, rules.Physics!.Radius)))
            .ToList();
        var ends = new[] { free.MinBy(p => p.X), free.MaxBy(p => p.X), free.MinBy(p => p.Y), free.MaxBy(p => p.Y) };

        var beyond = 0;
        foreach (var (x, y) in ends)
        {
            var events = new List<RpgEvent>();
            var state = Do(rules, start, new MoveTo("hero", x, y), events);
            Finish(rules, state, events, 3000);
            Assert.Equal("arrived", events.OfType<TravelEnded>().Single().Reason);
            beyond += Navigation.Far(x, y, camp.X, camp.Y, Travel.MaxRange) ? 1 : 0;
        }

        Assert.True(beyond > 0, "no far end is beyond the old limit");

        // Fora da área que se percorre (a borda atrás do paredão): está provado que não há caminho.
        Assert.Equal(RpgError.NoRoute, Refused(rules, start, To(0.75, 0.75)));
    }
}
