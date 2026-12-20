using System.Text;
using System.Text.Json.Nodes;
using Rea.Contracts;
using Rea.Core.Rpg;
using Rea.Core.Spatial;
using Xunit;

namespace Rea.Core.Tests;

/// <summary>LOTE-048-B: recompensas das criaturas, drops no chão, Ouro e coleta, só por configuração. Parâmetros EXPERIMENTAIS.</summary>
public sealed partial class LootTests
{
    private const long M = 1_000_000;

    private static JsonObject Entry(string item, int chance = 1000, int min = 1, int max = 1) =>
        new() { ["item"] = item, ["chance"] = chance, ["min"] = min, ["max"] = max };

    private static JsonObject Table(string entity, int low, int high, params JsonObject[] items) =>
        new() { ["entity"] = entity, ["gold"] = new JsonObject { ["min"] = low, ["max"] = high }, ["items"] = new JsonArray([.. items]) };

    /// <summary>
    /// O pátio 0.9.0 sem roteiro: herói forte o bastante para derrubar com um golpe, slimes mansos ao lado e o companheiro longe.
    /// <paramref name="piles"/> é "item quantidade" por espaço do inventário do herói.
    /// </summary>
    private static SpatialSession World(JsonObject[] tables, int capacity = 8, int lifetime = 27_000, long range = 2 * M, long seed = 7,
        string[]? piles = null, Action<JsonObject>? edit = null)
    {
        var document = JsonNode.Parse(File.ReadAllBytes(Path.Combine(AppContext.BaseDirectory, "fixtures", "valid/loot-fight.json")))!.AsObject();
        (document["ticks"], document["commands"], document["seed"]) = (0, new JsonArray(), seed);
        document["loot"] = new JsonObject
        {
            ["id"] = "test", ["version"] = "0.1.0", ["lifetime"] = lifetime, ["range"] = range, ["tables"] = new JsonArray([.. tables]),
        };
        var entities = document["entities"]!.AsArray();
        foreach (var (index, entity) in entities.Index())
        {
            var items = index > 0 ? [] : (piles ?? []).Select(p => p.Split(' ')).Select(p => (JsonNode)new JsonObject { ["item"] = p[0], ["quantity"] = int.Parse(p[1]) }).ToArray();
            entity!["inventory"] = new JsonObject { ["capacity"] = index > 0 ? 0 : capacity, ["items"] = new JsonArray(items) };
            if (entity["behavior"] is { } behavior)
            {
                behavior["profile"] = "passive";
                behavior["patrol"] = 0;
                behavior["respawn"] = 60;
                entity["attributes"]!["vitality"] = 0;
            }
        }

        entities[0]!["attributes"]!["strength"] = 200;
        (entities[1]!["x"], entities[1]!["y"]) = (2_500_000, 1_500_000);
        (entities[2]!["x"], entities[2]!["y"]) = (1_500_000, 2_700_000);
        (entities[3]!["x"], entities[3]!["y"]) = (7_500_000, 7_500_000);
        edit?.Invoke(document);
        return SpatialSession.Start(Encoding.UTF8.GetBytes(document.ToJsonString()));
    }

    private static int At(SpatialSession s, string id) => Field.Find(s.State, id);

    private static Combatant Hero(SpatialSession s) => s.State.Combatants[At(s, "hero")];

    private static IReadOnlyList<Drop> Ground(SpatialSession s) => s.State.Drops!;

    /// <summary>"item quantidade" de cada drop, na ordem; o Ouro é "gold".</summary>
    private static string[] Lying(SpatialSession s) => [.. Ground(s).Select(d => $"{d.Item ?? "gold"} {d.Quantity}")];

    private static string[] Bag(SpatialSession s) =>
        [.. Hero(s).Belongings!.Holdings.Select(h => $"{h.Place.Slot ?? h.Place.Space.ToString()}:{h.Instance.Uid[5..]} {h.Instance.Item} {h.Instance.Quantity}")];

    private static List<RpgEvent> Wait(SpatialSession s, int ticks)
    {
        var events = new List<RpgEvent>();
        for (var i = 0; i < ticks; i++)
        {
            events.AddRange(s.Tick());
        }

        return events;
    }

    /// <summary>Um golpe da habilidade antiga "bolt", que derruba de uma vez.</summary>
    private static List<RpgEvent> Kill(SpatialSession s, string creature)
    {
        Wait(s, 31); // o intervalo entre ações
        var events = s.Apply(new SelectTarget("hero", creature)).ToList();
        events.AddRange(s.Apply(new Cast("hero", "bolt")));
        Assert.Contains(events, e => e is Defeated d && d.EntityId == creature);
        return events;
    }

    private static void Refused(SpatialSession s, RpgError error, LootCommand command)
    {
        var (state, save) = (s.State, SaveCodecV2.Write(s));
        Assert.Equal(error, Assert.Throws<RpgViolation>(() => s.Apply(command)).Error);
        Assert.Same(state, s.State);
        Assert.Equal(save, SaveCodecV2.Write(s));
    }

    /// <summary>A mesma sessão por um save de segmento novo, com o herói alterado.</summary>
    private static SpatialSession Edited(SpatialSession s, Action<JsonNode> hero)
    {
        s.Tick(); // um segmento só fecha entre ticks
        s.Roll();
        var save = JsonNode.Parse(SaveCodecV2.Write(s))!;
        foreach (var part in new[] { "origin", "state" })
        {
            hero(save[part]!["entities"]!.AsArray().First(e => (string)e!["id"]! == "hero")!);
        }

        return SaveCodecV2.Read(Encoding.UTF8.GetBytes(save.ToJsonString()));
    }

    [Fact]
    public void A_defeat_leaves_the_guaranteed_reward_on_the_ground_and_the_experience_as_before()
    {
        var s = World([Table("slime-a", 5, 5, Entry("slime-gel", min: 2, max: 2), Entry("short-blade"))]);
        var events = Kill(s, "slime-a");
        Assert.Equal(["gold 5", "slime-gel 2", "short-blade 1"], Lying(s));
        Assert.Equal(["drop:1", "drop:2", "drop:3"], Ground(s).Select(d => d.Id));
        Assert.Equal(3, events.OfType<Dropped>().Count());
        Assert.All(Ground(s), d => Assert.Equal(("slime-a", s.State.Tick + 27_000), (d.Source, d.Until)));
        Assert.Equal(3, Ground(s).Select(d => (d.X, d.Y)).Distinct().Count());
        // Nada vai para o bolso sozinho: o Ouro é zero até a coleta, e a experiência continua automática.
        Assert.Equal((0L, false), (Hero(s).Gold, Hero(s).AutoCollect));
        Assert.Equal("120", Hero(s).Experience.ToString());
        Assert.Empty(Bag(s));
        Assert.DoesNotContain(Wait(s, 40), e => e is Collected);
        Assert.Equal(3, Ground(s).Count);
    }

    [Fact]
    public void A_creature_without_a_table_or_with_nothing_won_leaves_nothing()
    {
        var s = World([Table("slime-a", 0, 0)]);
        Assert.DoesNotContain(Kill(s, "slime-a"), e => e is Dropped);
        Assert.DoesNotContain(Kill(s, "slime-b"), e => e is Dropped);
        Assert.Empty(Ground(s));
        Assert.Equal(0, s.State.Dropped);
    }

    [Fact]
    public void Chances_and_ranges_are_respected_and_the_same_seed_gives_the_same_reward()
    {
        var (won, gold, piles) = (0, new HashSet<int>(), new HashSet<int>());
        const int Runs = 120;
        for (var seed = 1; seed <= Runs; seed++)
        {
            SpatialSession Once() => World([Table("slime-a", 2, 4, Entry("slime-gel", 500, 1, 3), Entry("short-blade"))], seed: seed);
            var s = Once();
            Kill(s, "slime-a");
            gold.Add(Ground(s).Single(d => d.Item is null).Quantity);
            Assert.Single(Ground(s), d => d.Item == "short-blade");
            foreach (var gel in Ground(s).Where(d => d.Item == "slime-gel"))
            {
                won++;
                piles.Add(gel.Quantity);
            }

            if (seed <= 3)
            {
                var again = Once();
                Kill(again, "slime-a");
                Assert.Equal(s.Result(), again.Result());
                s.Tick(); // o replay exige um tick depois do último comando
                Assert.Equal(s.Result(), s.Replay());
            }
        }

        Assert.InRange(won, Runs * 3 / 10, Runs * 7 / 10);
        Assert.Equal([2, 3, 4], gold.Order());
        Assert.Equal([1, 2, 3], piles.Order());
    }

    [Fact]
    public void Each_life_of_a_creature_rewards_exactly_once()
    {
        var s = World([Table("slime-a", 3, 3)]);
        Kill(s, "slime-a");
        // Caída, ela não pode ser atingida de novo, e nada mais cai.
        Wait(s, 31);
        Assert.Throws<RpgViolation>(() => s.Apply(new SelectTarget("hero", "slime-a")));
        Assert.Single(Ground(s));
        Assert.Contains(Wait(s, 90), e => e is Respawned r && r.EntityId == "slime-a");
        Kill(s, "slime-a");
        Assert.Equal(["drop:1", "drop:2"], Ground(s).Select(d => d.Id));
        Assert.Equal(2, s.State.Dropped);
    }

    [Fact]
    public void One_area_ability_that_fells_two_creatures_rewards_each()
    {
        var s = World([Table("slime-a", 1, 1), Table("slime-b", 2, 2)]);
        var events = s.Apply(new Invoke("hero", "shock-wave")).ToList();
        events.AddRange(Wait(s, 20));
        Assert.Equal(2, events.OfType<Defeated>().Count());
        Assert.Equal(["slime-a", "slime-b"], Ground(s).Select(d => d.Source));
        Assert.Equal(["gold 1", "gold 2"], Lying(s));
    }

    [Fact]
    public void A_defeat_by_damage_over_time_rewards_once()
    {
        var s = World([Table("slime-a", 4, 4)], edit: d => d["entities"]![0]!["experience"] = "100");
        s.Apply(new SelectTarget("hero", "slime-a"));
        var events = s.Apply(new Invoke("hero", "lasting-wound")).ToList();
        events.AddRange(Wait(s, 80));
        Assert.Contains(events, e => e is Affected);
        var fall = Assert.Single(events.OfType<Defeated>());
        var drop = Assert.Single(events.OfType<Dropped>());
        Assert.Equal((fall.Tick, "slime-a"), (drop.Tick, drop.EntityId));
        Assert.True(fall.Tick > 30, "a queda precisa vir de um pulso, não do golpe");
        Assert.Equal(["gold 4"], Lying(s));
    }

    [Fact]
    public void Collecting_one_by_one_credits_once()
    {
        var s = World([Table("slime-a", 5, 5, Entry("slime-gel", min: 2, max: 2))]);
        Refused(s, RpgError.UnknownDrop, new CollectDrop("hero", "drop:1"));
        Refused(s, RpgError.NothingToCollect, new CollectNearby("hero"));
        Kill(s, "slime-a");
        Refused(s, RpgError.InvalidTarget, new CollectDrop("slime-b", "drop:1"));
        var coin = Assert.Single(s.Apply(new CollectDrop("hero", "drop:1")).OfType<Collected>());
        Assert.Equal((5, 5L, (string?)null), (coin.Quantity, coin.Gold, coin.ItemId));
        Refused(s, RpgError.UnknownDrop, new CollectDrop("hero", "drop:1"));
        s.Apply(new CollectDrop("hero", "drop:2"));
        Assert.Equal(5, Hero(s).Gold);
        Assert.Equal(["0:1 slime-gel 2"], Bag(s));
        Assert.Empty(Ground(s));
        s.Tick();
        Assert.Equal(s.Result(), s.Replay());
    }

    [Fact]
    public void A_drop_out_of_range_or_behind_a_wall_stays_where_it_is()
    {
        var far = World([Table("slime-a", 5, 5)], range: 500_000);
        Kill(far, "slime-a");
        Refused(far, RpgError.OutOfRange, new CollectDrop("hero", "drop:1"));
        Refused(far, RpgError.NothingToCollect, new CollectNearby("hero"));

        // Do outro lado da parede do pátio: perto o bastante, mas sem caminho reto a pé.
        var s = World([Table("slime-a", 5, 5)], edit: d =>
        {
            (d["entities"]![0]!["x"], d["entities"]![0]!["y"]) = (2_500_000, 5_000_000);
            (d["entities"]![1]!["x"], d["entities"]![1]!["y"]) = (2_500_000, 6_000_000);
        });
        Kill(s, "slime-a");
        s = Edited(s, hero => (hero["x"], hero["y"]) = (4_100_000, 6_000_000));
        Refused(s, RpgError.DropUnreachable, new CollectDrop("hero", "drop:1"));
        Refused(s, RpgError.NothingToCollect, new CollectNearby("hero"));
        s.Apply(new SetAutoCollect("hero", true));
        Assert.DoesNotContain(Wait(s, 10), e => e is Collected);
        Assert.Single(Ground(s));
    }

    [Fact]
    public void A_full_inventory_loses_nothing_and_takes_what_fits()
    {
        var s = World([Table("slime-a", 5, 5, Entry("short-blade"), Entry("slime-gel", min: 3, max: 3))], capacity: 2,
            piles: ["tonic 1", "slime-gel 5"]);
        Kill(s, "slime-a");
        Refused(s, RpgError.InventoryFull, new CollectDrop("hero", "drop:2"));
        var events = s.Apply(new CollectNearby("hero"));
        Assert.Equal(["drop:1", "drop:3"], events.OfType<Collected>().Select(c => c.DropId)); // o Ouro e o que completa a pilha
        Assert.Equal(["short-blade 1"], Lying(s));
        Assert.Equal(["0:1 tonic 1", "1:2 slime-gel 8"], Bag(s));
        Refused(s, RpgError.InventoryFull, new CollectNearby("hero"));
        // Aberto um espaço, o que ficou no chão pode ser coletado.
        s = Edited(s, hero => hero["health"] = 1);
        Wait(s, 31);
        s.Apply(new ConsumeItem("hero", "hero:1"));
        s.Apply(new CollectDrop("hero", "drop:2"));
        Assert.Equal(["0:3 short-blade 1", "1:2 slime-gel 8"], Bag(s));
        Assert.Empty(Ground(s));
    }

    [Fact]
    public void A_pile_that_does_not_fit_whole_is_not_split()
    {
        var s = World([Table("slime-a", 0, 0, Entry("slime-gel", min: 3, max: 3))], capacity: 1, piles: ["slime-gel 19"]);
        Kill(s, "slime-a");
        Refused(s, RpgError.InventoryFull, new CollectDrop("hero", "drop:1"));
        Assert.Equal(["0:1 slime-gel 19"], Bag(s));
        Assert.Equal(["slime-gel 3"], Lying(s));
    }

    [Fact]
    public void Equipment_keeps_one_identity_per_piece()
    {
        var s = World([Table("slime-a", 0, 0, Entry("short-blade"), Entry("short-blade"))], piles: ["short-blade 1"]);
        Kill(s, "slime-a");
        s.Apply(new CollectNearby("hero"));
        Assert.Equal(["0:1 short-blade 1", "1:2 short-blade 1", "2:3 short-blade 1"], Bag(s));
    }

    [Fact]
    public void A_drop_lasts_its_ticks_and_then_expires()
    {
        var s = World([Table("slime-a", 5, 5)], lifetime: 90);
        var fallen = Kill(s, "slime-a").OfType<Dropped>().Single();
        Assert.Equal(s.State.Tick + 90, fallen.Until);
        Assert.DoesNotContain(Wait(s, 89), e => e is Expired);
        Assert.Single(Ground(s));
        var gone = Assert.Single(Wait(s, 1).OfType<Expired>());
        Assert.Equal((fallen.Until, "drop:1"), (gone.Tick, gone.DropId));
        Assert.Empty(Ground(s));
        Refused(s, RpgError.UnknownDrop, new CollectDrop("hero", "drop:1"));
    }

    [Fact]
    public void Automatic_collection_is_opt_in_and_takes_only_what_is_near_and_fits()
    {
        var s = World([Table("slime-a", 5, 5, Entry("short-blade"))], capacity: 0);
        Kill(s, "slime-a");
        Assert.Empty(s.Apply(new SetAutoCollect("hero", true)));
        var events = Wait(s, 5);
        Assert.Equal("drop:1", Assert.Single(events.OfType<Collected>()).DropId);
        Assert.Equal((5L, true), (Hero(s).Gold, Hero(s).AutoCollect));
        Assert.Equal(["short-blade 1"], Lying(s));
        s.Apply(new SetAutoCollect("hero", false));
        Kill(s, "slime-b");
        Assert.DoesNotContain(Wait(s, 5), e => e is Collected);
        Assert.Equal(s.Result(), s.Replay());
    }

    [Fact]
    public void The_gold_balance_never_passes_its_limit()
    {
        var s = World([Table("slime-a", 5, 5)]);
        Kill(s, "slime-a");
        s = Edited(s, hero => hero["gold"] = "999999999996");
        Refused(s, RpgError.GoldLimit, new CollectDrop("hero", "drop:1"));
        Refused(s, RpgError.GoldLimit, new CollectNearby("hero"));
        Assert.Single(Ground(s));
        s = Edited(s, hero => hero["gold"] = "999999999994");
        s.Apply(new CollectDrop("hero", "drop:1"));
        Assert.Equal(999_999_999_999, Hero(s).Gold);
    }
}
