using System.Text;
using System.Text.Json.Nodes;
using Rea.Contracts;
using Rea.Core.Rpg;
using Rea.Core.Spatial;
using Xunit;

namespace Rea.Core.Tests;

/// <summary>LOTE-048-B-R1 (cenário 0.10.0): drops sem prazo, pilhas, chão cheio e a ida até um drop.</summary>
public sealed partial class LootTests
{
    /// <summary>O mesmo pátio no 0.10.0; <paramref name="lifetime"/> 0 é sem prazo.</summary>
    private static SpatialSession Yard(JsonObject[] tables, int capacity = 8, int lifetime = 0, string[]? piles = null, Action<JsonObject>? edit = null) =>
        World(tables, capacity, lifetime, piles: piles, edit: d =>
        {
            d["version"] = "0.10.0";
            edit?.Invoke(d);
        });

    private static JsonObject Timed(JsonObject table, int lifetime)
    {
        table["lifetime"] = lifetime;
        return table;
    }

    private static Body HeroBody(SpatialSession s) => s.State.Bodies[At(s, "hero")];

    private static Fighter HeroFighter(SpatialSession s) => s.State.Fighters![At(s, "hero")];

    private static void Refused(SpatialSession s, RpgError error, string drop) => Refused(s, error, new FetchDrop("hero", drop));

    /// <summary>A mesma sessão por um save de segmento novo, com a origem e o estado alterados.</summary>
    private static SpatialSession Rewritten(SpatialSession s, Action<JsonNode> change)
    {
        s.Tick();
        s.Roll();
        var save = JsonNode.Parse(SaveCodecV2.Write(s))!;
        change(save["origin"]!);
        change(save["state"]!);
        return SaveCodecV2.Read(Encoding.UTF8.GetBytes(save.ToJsonString()));
    }

    private static JsonObject Lies(int number, string? item, int quantity, long x = 7_500_000, long y = 7_500_000, long z = 0, long until = 0,
        string source = "slime-a") => new()
    {
        ["id"] = $"drop:{number}", ["source"] = source, ["item"] = item, ["quantity"] = quantity, ["x"] = x, ["y"] = y, ["z"] = z, ["until"] = until,
    };

    private static SpatialSession Laid(SpatialSession s, params JsonObject[] drops) => Rewritten(s, part =>
    {
        part["drops"] = new JsonArray([.. drops.Select(d => d.DeepClone())]);
        part["dropped"] = drops.Length;
    });

    /// <summary>O herói longe do que caiu junto do slime-a, parado no chão plano.</summary>
    private static SpatialSession Away(SpatialSession s, long x = 1_500_000, long y = 4_500_000) =>
        Rewritten(s, part =>
        {
            var hero = part["entities"]!.AsArray().First(e => (string)e!["id"]! == "hero")!;
            (hero["x"], hero["y"], hero["z"]) = (x, y, 0);
        });

    private static List<RpgEvent> Until(SpatialSession s, Func<bool> done, int limit = 600)
    {
        var events = new List<RpgEvent>();
        for (var i = 0; i < limit && !done(); i++)
        {
            events.AddRange(s.Tick());
        }

        Assert.True(done(), "não terminou no prazo");
        return events;
    }

    [Fact]
    public void A_permanent_drop_outlives_the_longest_lifetime()
    {
        var s = Yard([Table("slime-a", 5, 5)]);
        Assert.Equal(0, Kill(s, "slime-a").OfType<Dropped>().Single().Until);
        Assert.DoesNotContain(Wait(s, Looting.MaxLifetime + 100), e => e is Expired);
        Assert.Equal(["gold 5"], Lying(s));
        s.Apply(new CollectDrop("hero", "drop:1"));
        Assert.Equal(5, Hero(s).Gold);
    }

    [Fact]
    public void One_creature_may_keep_its_own_lifetime_among_permanent_drops()
    {
        var s = Yard([Timed(Table("slime-a", 0, 0, Entry("short-blade")), 90), Table("slime-b", 7, 7)]);
        Kill(s, "slime-a");
        Kill(s, "slime-b");
        var gone = Wait(s, 200).OfType<Expired>().ToList();
        Assert.Equal(["drop:1"], gone.Select(e => e.DropId));
        Assert.Equal(["gold 7"], Lying(s));
    }

    [Fact]
    public void Version_0_9_0_still_requires_a_lifetime_on_every_drop()
    {
        Assert.Throws<ContractViolation>(() => World([Table("slime-a", 5, 5)], lifetime: 0));
        Assert.Throws<ContractViolation>(() => World([Timed(Table("slime-a", 5, 5), 90)]));
    }

    [Fact]
    public void Permanent_piles_of_the_same_item_join_and_equipment_never_does()
    {
        var reward = new[] { Entry("slime-gel", min: 3, max: 3), Entry("short-blade") };
        var s = Yard([Table("slime-a", 5, 5, reward), Table("slime-b", 2, 2, [.. reward.Select(e => (JsonObject)e.DeepClone())])]);
        Kill(s, "slime-a");
        var second = Kill(s, "slime-b").OfType<Dropped>().ToList();
        Assert.Equal(["gold 7", "slime-gel 6", "short-blade 1", "short-blade 1"], Lying(s));
        // O evento diz o que caiu agora, na pilha que já existia; a numeração não gasta com o que foi juntado.
        Assert.Equal([("drop:1", 2), ("drop:2", 3), ("drop:4", 1)], second.Select(e => (e.DropId, e.Quantity)));
        Assert.Equal(4, s.State.Dropped);
        s.Apply(new CollectNearby("hero"));
        Assert.Equal(7, Hero(s).Gold);
        Assert.Equal(["0:1 slime-gel 6", "1:2 short-blade 1", "2:3 short-blade 1"], Bag(s));
        s.Tick();
        Assert.Equal(s.Result(), s.Replay());
    }

    [Fact]
    public void A_pile_never_passes_the_stack_limit_and_timed_drops_never_join()
    {
        var s = Laid(Yard([Table("slime-a", 0, 0, Entry("slime-gel", min: 3, max: 3))]), Lies(1, "slime-gel", 18, 2_500_000, 1_500_000));
        Kill(s, "slime-a");
        Assert.Equal(["slime-gel 18", "slime-gel 3"], Lying(s));

        var timed = Yard([Table("slime-a", 2, 2), Table("slime-b", 3, 3)], lifetime: 27_000);
        Kill(timed, "slime-a");
        Kill(timed, "slime-b");
        Assert.Equal(["gold 2", "gold 3"], Lying(timed));
    }

    [Fact]
    public void A_full_ground_never_erases_a_permanent_drop()
    {
        JsonObject[] Full() => [.. Enumerable.Range(1, Looting.MaxDrops).Select(n => Lies(n, "short-blade", 1))];
        JsonObject Reward() => Table("slime-a", 5, 5, Entry("short-blade"));

        // Sem pilha que receba: a recompensa vai direto a quem derrubou.
        var direct = Laid(Yard([Reward()]), Full());
        var events = Kill(direct, "slime-a");
        Assert.Equal(["drop:257", "drop:258"], events.OfType<Collected>().Select(c => c.DropId));
        Assert.Equal((5L, "0:1 short-blade 1"), (Hero(direct).Gold, Assert.Single(Bag(direct))));
        Assert.Equal((Looting.MaxDrops, 258L), (Ground(direct).Count, direct.State.Dropped));
        Assert.Equal("drop:1", Ground(direct)[0].Id);

        // Sem espaço no inventário, ela não cai e é avisada; nada do que estava no chão muda.
        var tight = Laid(Yard([Reward()], capacity: 0), Full());
        var warned = Assert.Single(Kill(tight, "slime-a").OfType<Withheld>());
        Assert.Equal(("slime-a", "short-blade", 1), (warned.EntityId, warned.ItemId, warned.Quantity));
        Assert.Equal((5L, Looting.MaxDrops, 257L), (Hero(tight).Gold, Ground(tight).Count, tight.State.Dropped));
        tight.Tick();
        Assert.Equal(tight.Result(), tight.Replay());
    }

    [Fact]
    public void A_full_ground_merges_anywhere_and_expires_only_timed_drops()
    {
        var blades = Enumerable.Range(2, Looting.MaxDrops - 1).Select(n => Lies(n, "short-blade", 1)).ToArray();

        // Há uma pilha de Ouro do outro lado do pátio: recebe, sem abrir um drop novo.
        var piled = Laid(Yard([Table("slime-a", 5, 5)]), [Lies(1, null, 100), .. blades]);
        Kill(piled, "slime-a");
        Assert.Equal((105, Looting.MaxDrops, 0L), (Ground(piled)[0].Quantity, Ground(piled).Count, Hero(piled).Gold));

        // Havendo um com prazo, é ele que sai; os sem prazo ficam.
        var lasting = Enumerable.Range(2, Looting.MaxDrops - 1).Select(n => Lies(n, "short-blade", 1, source: "slime-b"));
        var mixed = Laid(Yard([Timed(Table("slime-a", 0, 0, Entry("short-blade")), 27_000), Table("slime-b", 0, 0)]),
            [Lies(1, "tonic", 1, until: 20_000), .. lasting]);
        Assert.Equal("drop:1", Assert.Single(Kill(mixed, "slime-a").OfType<Expired>()).DropId);
        Assert.Equal(Looting.MaxDrops, Ground(mixed).Count);
        Assert.Equal(1, Ground(mixed).Count(d => !d.Lasting)); // a lâmina nova, com o prazo da criatura
    }

    [Fact]
    public void Fetching_walks_to_the_drop_and_collects_it_once()
    {
        var s = Yard([Table("slime-a", 5, 5)]);
        Kill(s, "slime-a");
        s = Away(s);
        Assert.Empty(s.Apply(new FetchDrop("hero", "drop:1")));
        Assert.Equal("drop:1", HeroFighter(s).Fetch!.Id);
        var events = Until(s, () => Ground(s).Count == 0);
        Assert.Equal(5, Assert.Single(events.OfType<Collected>()).Gold);
        Assert.Null(HeroFighter(s).Fetch);
        Assert.False(HeroBody(s).Moving);
        Assert.DoesNotContain(Wait(s, 30), e => e is Collected or Released);
        Assert.Equal(s.Result(), s.Replay());
    }

    [Fact]
    public void Fetching_goes_around_a_wall()
    {
        // Uma mureta entre o herói e o drop, com passagem só pelo lado leste.
        var s = Yard([Table("slime-a", 5, 5)], edit: d => d["terrain"]!["surfaces"]!.AsArray().Add(new JsonObject
        {
            ["x0"] = 1_000_000, ["y0"] = 3_200_000, ["x1"] = 1_800_000, ["y1"] = 3_500_000, ["axis"] = "none", ["h0"] = 3_000_000, ["h1"] = 3_000_000,
        }));
        Kill(s, "slime-a");
        s = Away(s);
        s.Apply(new FetchDrop("hero", "drop:1"));
        var crossed = long.MaxValue; // o x mais a oeste em que passou pela linha da mureta
        Until(s, () =>
        {
            if (HeroBody(s).Y is > 3_200_000 and < 3_500_000)
            {
                crossed = Math.Min(crossed, HeroBody(s).X);
            }

            return Ground(s).Count == 0;
        }, 900);
        Assert.True(crossed is > 1_800_000 and < long.MaxValue, "precisa ter passado a leste da mureta");
    }

    [Fact]
    public void Fetching_a_drop_already_at_hand_takes_it_at_once()
    {
        var s = Yard([Table("slime-a", 5, 5)]);
        Kill(s, "slime-a");
        Assert.Single(s.Apply(new FetchDrop("hero", "drop:1")).OfType<Collected>());
        Assert.Null(HeroFighter(s).Fetch);
    }

    [Theory]
    [InlineData("steer")]
    [InlineData("stop")]
    [InlineData("cancel")]
    [InlineData("jump")]
    public void Moving_by_hand_or_cancelling_gives_up_the_fetch(string how)
    {
        var s = Yard([Table("slime-a", 5, 5)]);
        Kill(s, "slime-a");
        s = Away(s);
        s.Apply(new FetchDrop("hero", "drop:1"));
        Wait(s, 3);
        RpgCommand command = how switch
        {
            "steer" => new Steer("hero", 0),
            "stop" => new Stop("hero"),
            "cancel" => new Cancel("hero"),
            _ => new Jump("hero"),
        };
        var released = Assert.Single(s.Apply(command).OfType<Released>());
        Assert.Equal(("drop:1", "cancelled"), (released.DropId, released.Reason));
        Assert.Null(HeroFighter(s).Fetch);
        Assert.Equal(how == "steer", HeroBody(s).Moving);
        s.Apply(new Stop("hero"));
        Assert.DoesNotContain(Wait(s, 120), e => e is Collected);
        Assert.Single(Ground(s));
    }

    [Fact]
    public void An_attack_order_replaces_the_fetch_and_a_fetch_replaces_the_order()
    {
        var s = Yard([Table("slime-a", 5, 5)], edit: d => d["entities"]![2]!["attributes"]!["vitality"] = 500);
        Kill(s, "slime-a");
        s = Away(s);
        s.Apply(new SelectTarget("hero", "slime-b"));
        s.Apply(new FetchDrop("hero", "drop:1"));
        s.Apply(new Engage("hero", "slash"));
        Assert.Equal((null, "slash"), (HeroFighter(s).Fetch, HeroFighter(s).Order!.Attack));
        var events = s.Apply(new FetchDrop("hero", "drop:1"));
        Assert.Null(HeroFighter(s).Order);
        Assert.Equal("drop:1", HeroFighter(s).Fetch!.Id);
        Assert.Contains(events, e => e is Disengaged);
    }

    [Fact]
    public void Fetching_is_refused_or_given_up_with_a_reason()
    {
        var s = Yard([Table("slime-a", 5, 5)]);
        Refused(s, RpgError.UnknownDrop, "drop:1");

        // Em cima de um bloco alto, sem rampa: não há como chegar.
        var high = Laid(Yard([Table("slime-a", 5, 5)]), Lies(1, null, 9, 500_000, 7_000_000, 800_000));
        Refused(high, RpgError.DropUnreachable, "drop:1");

        var full = Laid(Yard([Table("slime-a", 5, 5)], capacity: 0), Lies(1, "short-blade", 1));
        Refused(full, RpgError.InventoryFull, "drop:1");

        // O drop vence durante o caminho.
        var late = Yard([Timed(Table("slime-a", 5, 5), 20)]);
        Kill(late, "slime-a");
        late = Away(late, 1_500_000, 7_500_000);
        late.Apply(new FetchDrop("hero", "drop:1"));
        var events = Wait(late, 30);
        Assert.Equal("gone", Assert.Single(events.OfType<Released>()).Reason);
        Assert.Null(HeroFighter(late).Fetch);
        Assert.False(HeroBody(late).Moving);

        // O inventário enche no caminho, pela coleta automática de outro drop.
        var race = Laid(Yard([Table("slime-a", 5, 5)], capacity: 1),
            Lies(1, "short-blade", 1, 1_500_000, 4_500_000), Lies(2, "short-blade", 1, 1_500_000, 1_500_000));
        race = Away(race, 1_500_000, 6_500_000);
        race.Apply(new SetAutoCollect("hero", true));
        race.Apply(new FetchDrop("hero", "drop:2"));
        var spent = Until(race, () => HeroFighter(race).Fetch is null);
        Assert.Equal("drop:1", Assert.Single(spent.OfType<Collected>()).DropId);
        Assert.Equal("full", Assert.Single(spent.OfType<Released>()).Reason);
    }

    [Fact]
    public void Automatic_collection_neither_moves_the_character_nor_breaks_the_attack_order()
    {
        var s = Yard([Table("slime-a", 5, 5)], edit: d => d["entities"]![2]!["attributes"]!["vitality"] = 500);
        Kill(s, "slime-a");
        s.Apply(new SelectTarget("hero", "slime-b"));
        s.Apply(new Engage("hero", "slash"));
        var (before, order) = (HeroBody(s), HeroFighter(s).Order);
        s.Apply(new SetAutoCollect("hero", true));
        Assert.Single(Wait(s, 2).OfType<Collected>());
        Assert.Equal((before.X, before.Y), (HeroBody(s).X, HeroBody(s).Y));
        Assert.Equal(order!.Attack, HeroFighter(s).Order!.Attack);
    }

    [Fact]
    public void A_save_in_the_middle_of_a_fetch_continues_the_same_way()
    {
        var s = Yard([Table("slime-a", 5, 5, Entry("short-blade"))]);
        Kill(s, "slime-a");
        s = Away(s);
        s.Apply(new FetchDrop("hero", "drop:2"));
        Wait(s, 10);
        var saved = SaveCodecV2.Write(s);
        Assert.Equal("0.9.0", SaveCodecV2.Declared(saved));
        var twin = SaveCodecV2.Read(saved);
        Assert.Equal(HeroFighter(s).Fetch, HeroFighter(twin).Fetch);
        Wait(s, 200);
        Wait(twin, 200);
        Assert.Equal(s.Result(), twin.Result());
        Assert.Single(Ground(s));
        Assert.Equal(s.Result(), s.Replay());
    }
}
