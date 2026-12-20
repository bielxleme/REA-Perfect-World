using System.Text.Json.Nodes;
using Rea.Contracts;
using Rea.Core.Rpg;
using Rea.Core.Spatial;
using Xunit;

namespace Rea.Core.Tests;

/// <summary>
/// LOTE-048-B-R2 (cenário 0.11.0): chão persistente com capacidade, espaço reservado aos vivos, pausa e retomada do
/// ressurgimento, agrupamento só por perto e o chão com milhares de drops.
/// </summary>
public sealed partial class LootTests
{
    /// <summary>O pátio no 0.11.0: <paramref name="ground"/> é a capacidade do chão, <paramref name="bag"/> a do inventário.</summary>
    private static SpatialSession Persistent(JsonObject[] tables, int ground = Looting.MaxCapacity, int bag = 8, int lifetime = 0,
        string[]? piles = null, Action<JsonObject>? edit = null) =>
        World(tables, bag, lifetime, piles: piles, edit: d =>
        {
            d["version"] = "0.11.0";
            d["loot"]!["capacity"] = ground;
            edit?.Invoke(d);
        });

    private static bool Alive(SpatialSession s, string id) => s.State.Combatants[At(s, id)].Alive;

    /// <summary>Drops iguais empilhados no mesmo lugar, do número 1 em diante.</summary>
    private static JsonObject[] Heap(int count, string item = "short-blade", long x = 7_500_000, long y = 7_500_000) =>
        [.. Enumerable.Range(1, count).Select(n => Lies(n, item, 1, x, y))];

    private static JsonObject[] OneEach() => [Table("slime-a", 5, 5), Table("slime-b", 7, 7)];

    [Theory]
    [InlineData(2, true)]
    [InlineData(1, false)]
    public void The_ground_must_hold_what_every_living_creature_may_leave(int ground, bool accepted)
    {
        if (accepted)
        {
            Assert.Empty(Persistent(OneEach(), ground).State.Drops!);
        }
        else
        {
            var error = Assert.Throws<RpgViolation>(() => Persistent(OneEach(), ground));
            Assert.Equal((RpgError.InvalidDefinition, "/loot/capacity"), (error.Error, error.Path));
        }
    }

    [Fact]
    public void A_creature_without_reserved_room_waits_and_returns_when_something_is_collected()
    {
        var s = Persistent(OneEach(), ground: 2);
        Kill(s, "slime-a");
        var waited = Wait(s, 600);
        Assert.DoesNotContain(waited, e => e is Respawned or Expired or Collected or Withheld);
        Assert.False(Alive(s, "slime-a"));
        Assert.Equal((1, 1), (Looting.Held(s.Rules, s.State), Ground(s).Count));
        Assert.Equal(["gold 5"], Lying(s)); // a espera não apaga nem recolhe nada

        s.Apply(new CollectDrop("hero", "drop:1"));
        Assert.Contains(Wait(s, 2), e => e is Respawned r && r.EntityId == "slime-a");
        Assert.True(Alive(s, "slime-a"));
        Assert.Equal((0, 5L), (Looting.Held(s.Rules, s.State), Hero(s).Gold));
    }

    [Fact]
    public void Every_living_creature_can_always_drop_within_the_capacity()
    {
        var tables = new[] { Table("slime-a", 5, 5, Entry("short-blade")), Table("slime-b", 7, 7, Entry("long-blade")) };
        var s = Persistent(tables, ground: 4);
        var events = Kill(s, "slime-a");
        events.AddRange(Kill(s, "slime-b"));
        events.AddRange(Wait(s, 900));
        Assert.Equal(["gold 12", "short-blade 1", "long-blade 1"], Lying(s)); // o Ouro, caído perto, junta-se
        Assert.Equal(4, events.OfType<Dropped>().Count());
        Assert.DoesNotContain(events, e => e is Withheld or Expired or Collected or Respawned);
        Assert.Equal(2, Looting.Held(s.Rules, s.State));
    }

    [Theory]
    [InlineData(5_600_000, true)]  // mesmo lado, 1,5 m
    [InlineData(2_600_000, false)] // 1,5 m, do outro lado da parede
    [InlineData(6_200_000, false)] // 2,1 m
    public void Stacks_merge_only_within_two_metres_and_without_an_obstacle(long x, bool merged)
    {
        var s = Persistent([Table("slime-a", 5, 5)], edit: d =>
        {
            var entities = d["entities"]!.AsArray();
            (entities[0]!["x"], entities[0]!["y"]) = (5_000_000, 6_500_000);
            (entities[1]!["x"], entities[1]!["y"]) = (4_100_000, 6_500_000);
        });
        s = Laid(s, Lies(1, null, 10, x, 6_500_000));
        Kill(s, "slime-a");
        Assert.Equal(merged ? ["gold 15"] : new[] { "gold 10", "gold 5" }, Lying(s));
    }

    [Fact]
    public void Stacks_do_not_merge_up_a_ledge_taller_than_a_step()
    {
        var s = Persistent([Table("slime-a", 5, 5)], edit: d =>
        {
            var entities = d["entities"]!.AsArray();
            (entities[0]!["x"], entities[0]!["y"]) = (2_400_000, 7_000_000);
            (entities[1]!["x"], entities[1]!["y"]) = (1_500_000, 7_000_000);
        });
        s = Laid(s, Lies(1, null, 10, 500_000, 7_000_000, 800_000)); // em cima do bloco de 0,8 m, a 1,3 m
        Kill(s, "slime-a");
        Assert.Equal(["gold 10", "gold 5"], Lying(s));
    }

    [Fact]
    public void Lasting_drops_never_expire_and_a_configured_lifetime_still_does()
    {
        var s = Persistent([Timed(Table("slime-a", 0, 0, Entry("short-blade")), 90), Table("slime-b", 7, 7)]);
        Kill(s, "slime-a");
        Kill(s, "slime-b");
        var events = Wait(s, Looting.MaxLifetime + 100);
        Assert.Equal("short-blade", events.OfType<Expired>().First().ItemId);
        Assert.DoesNotContain(events.OfType<Expired>(), e => e.ItemId is null);
        Assert.Contains("gold 7", Lying(s));
    }

    [Fact]
    public void A_full_bag_keeps_the_drop_and_a_smaller_pile_of_the_same_item_still_fits()
    {
        var s = Persistent([Table("slime-a", 5, 5)], bag: 1, piles: ["slime-gel 19"]);
        s = Laid(s, Lies(1, "slime-gel", 3, 1_500_000, 1_500_000), Lies(2, "slime-gel", 2, 1_500_000, 1_500_000),
            Lies(3, "slime-gel", 1, 1_500_000, 1_500_000), Lies(4, "short-blade", 1, 1_500_000, 1_500_000));
        var events = s.Apply(new CollectNearby("hero"));
        Assert.Equal("drop:3", Assert.Single(events.OfType<Collected>()).DropId); // só a de 1 cabe na pilha de 19
        Assert.Equal(["slime-gel 3", "slime-gel 2", "short-blade 1"], Lying(s));
        Refused(s, RpgError.InventoryFull, new CollectNearby("hero"));
        Refused(s, RpgError.InventoryFull, new CollectDrop("hero", "drop:4"));
    }

    [Theory]
    [InlineData("drop:0")]
    [InlineData("drop:01")]
    [InlineData("drop:+1")]
    [InlineData("drop: 1")]
    [InlineData("drip:1")]
    public void Only_the_exact_identifier_names_a_drop(string name)
    {
        var s = Laid(Persistent([Table("slime-a", 5, 5)]), Lies(1, null, 3, 1_500_000, 1_500_000));
        Refused(s, RpgError.UnknownDrop, new CollectDrop("hero", name));
    }

    [Fact]
    public void Thousands_of_drops_are_saved_reproduced_and_collected_without_loss()
    {
        const int Count = Looting.MaxCapacity - 1; // um espaço reservado ao slime-a, o único com tabela
        var s = Laid(Persistent([Table("slime-a", 5, 5)]), Heap(Count, x: 1_500_000, y: 1_500_000));
        var save = SaveCodecV2.Write(s);
        Assert.InRange(save.Length, 1_000_000, SaveCodecV2.MaxBytes * 3 / 4);
        var loaded = SaveCodecV2.Read(save);
        Assert.Equal(s.State.Drops, loaded.State.Drops);

        loaded.Apply(new SetAutoCollect("hero", true));
        var events = Wait(loaded, 40);
        var taken = events.OfType<Collected>().Select(e => e.DropId).ToList();
        Assert.Equal(8, taken.Count); // o inventário tem 8 espaços; o resto fica
        Assert.Equal(Count, taken.Count + Ground(loaded).Count);
        Assert.Empty(taken.Intersect(Ground(loaded).Select(d => d.Id)));
        Assert.Equal(SaveCodecV2.Write(loaded), SaveCodecV2.Write(SaveCodecV2.Read(SaveCodecV2.Write(loaded))));
    }

    [Fact]
    public void A_crowded_ground_closes_the_segment_earlier_without_changing_the_game()
    {
        var s = Laid(Persistent([Table("slime-a", 5, 5)]), Heap(Looting.MaxCapacity - 1));
        var span = SpatialSession.RollGround / (Looting.MaxCapacity - 1);
        var (origin, segment) = (s.Origin.Tick, s.Segment);
        Wait(s, (int)span);
        Assert.Equal(origin, s.Origin.Tick);
        var (tick, ground) = (s.State.Tick, s.State.Drops);
        Assert.True(s.RollIfNeeded(8, 0));
        Assert.Equal((segment + 1, tick, tick), (s.Segment, s.State.Tick, s.Origin.Tick));
        Assert.Same(ground, s.Origin.Drops);
    }

    [Fact]
    public void More_drops_and_reservations_than_the_capacity_are_refused_on_reading()
    {
        Assert.Throws<SaveFormatException>(() => Laid(Persistent(OneEach(), ground: 4), Heap(3)));
        Assert.Equal(2, Laid(Persistent(OneEach(), ground: 4), Heap(2)).State.Drops!.Count);
    }
}
