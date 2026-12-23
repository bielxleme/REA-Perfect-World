using System.Globalization;
using System.Text;
using System.Text.Json.Nodes;
using Rea.Contracts;
using Rea.Core.Rpg;
using Rea.Core.Spatial;
using Xunit;

namespace Rea.Core.Tests;

/// <summary>
/// LOTE-049-A (cenário 0.12.0): NPCs, diálogos e missões só por configuração. Proximidade, condições e consequências decididas pelo
/// Core; objetivos de interação, combate e coleta; recompensa inteira ou pendente inteira; abandono; save; migração do 0.11.0.
/// </summary>
public sealed class QuestTests
{
    private const long M = 1_000_000;

    private static JsonObject Npc(string id, double x, double y, string dialogue) => new()
    {
        ["id"] = id, ["name"] = id.ToUpperInvariant(), ["roles"] = new JsonArray("dialogue", "quests"),
        ["x"] = (long)(x * M), ["y"] = (long)(y * M), ["heading"] = 0, ["dialogue"] = dialogue, ["visual"] = "villager",
    };

    private static JsonObject Option(string id, JsonArray? when = null, JsonArray? then = null, string? next = null) => new()
    {
        ["id"] = id, ["text"] = $"Opção {id}", ["when"] = when ?? [], ["then"] = then ?? [], ["next"] = next,
    };

    private static JsonObject Is(string quest, params string[] statuses) =>
        new() { ["kind"] = "quest", ["quest"] = quest, ["is"] = new JsonArray([.. statuses.Select(s => (JsonNode)s)]) };

    private static JsonObject Do(string kind, string quest) => new() { ["kind"] = kind, ["quest"] = quest };

    private static JsonObject Goal(string kind, int count, params string[] targets) =>
        new() { ["kind"] = kind, ["text"] = $"{kind} {count}", ["targets"] = new JsonArray([.. targets.Select(t => (JsonNode)t)]), ["count"] = count };

    private static JsonObject Quest(string id, string giver, string receiver, JsonObject[] goals, long experience, long gold, string[]? items = null,
        string[]? requires = null) => new()
    {
        ["id"] = id, ["name"] = $"Missão {id}", ["summary"] = "Resumo.", ["giver"] = giver, ["receiver"] = receiver, ["level"] = 1,
        ["requires"] = new JsonArray([.. (requires ?? []).Select(r => (JsonNode)r)]),
        ["objectives"] = new JsonArray([.. goals]),
        ["reward"] = new JsonObject
        {
            ["experience"] = experience, ["gold"] = gold,
            ["items"] = new JsonArray([.. (items ?? []).Select(p => p.Split(' ')).Select(p => (JsonNode)new JsonObject { ["item"] = p[0], ["quantity"] = int.Parse(p[1], CultureInfo.InvariantCulture) })]),
        },
    };

    /// <summary>
    /// Ilda (perto do herói) oferece e recebe "hunt" (derrotar o slime-a e juntar 2 gel) e oferece "visit" (falar com Bento, longe).
    /// Bento recebe "visit". Cada opção só aparece no estado em que faz sentido.
    /// </summary>
    private static JsonObject Lore() => new()
    {
        ["id"] = "test-lore", ["version"] = "0.1.0", ["range"] = 5 * M / 2,
        ["npcs"] = new JsonArray(Npc("ilda", 3.5, 1.5, "dlg-ilda"), Npc("bento", 6.0, 4.0, "dlg-bento")),
        ["dialogues"] = new JsonArray(
            new JsonObject
            {
                ["id"] = "dlg-ilda",
                ["nodes"] = new JsonArray(
                    new JsonObject
                    {
                        ["id"] = "start", ["text"] = "Olá.",
                        ["options"] = new JsonArray(
                            Option("take-hunt", [Is("hunt", "available")], [Do("accept", "hunt")], "after"),
                            Option("give-hunt", [Is("hunt", "active", "ready")], [Do("deliver", "hunt")]),
                            Option("take-visit", [Is("visit", "available")], [Do("accept", "visit")]),
                            Option("claim-hunt", [Is("hunt", "pending")], [Do("claim", "hunt")]),
                            Option("rich", [new JsonObject { ["kind"] = "level", ["min"] = 99 }]),
                            Option("bye")),
                    },
                    new JsonObject { ["id"] = "after", ["text"] = "Boa sorte.", ["options"] = new JsonArray(Option("ok")) }),
            },
            new JsonObject
            {
                ["id"] = "dlg-bento",
                ["nodes"] = new JsonArray(new JsonObject
                {
                    ["id"] = "start", ["text"] = "Oi.",
                    ["options"] = new JsonArray(Option("give-visit", [Is("visit", "ready")], [Do("deliver", "visit")]), Option("bye")),
                }),
            }),
        ["quests"] = new JsonArray(
            Quest("hunt", "ilda", "ilda", [Goal("defeat", 1, "slime-a"), Goal("collect", 2, "slime-gel")], 50, 20, ["tonic 2", "lucky-charm 1"]),
            Quest("visit", "ilda", "bento", [Goal("interact", 1, "bento")], 10, 5, requires: ["hunt"])),
    };

    /// <summary>
    /// O pátio do 0.11.0 com o bloco lore: herói em (1,5; 1,5) m, slime-a ao lado, slime-b e o companheiro longe. Nenhuma criatura
    /// deixa nada: o gel da coleta vem do inventário inicial (<paramref name="piles"/>, "item quantidade" por espaço).
    /// </summary>
    private static SpatialSession World(int capacity = 8, string[]? piles = null, Action<JsonObject>? edit = null)
    {
        var document = JsonNode.Parse(File.ReadAllBytes(Path.Combine(AppContext.BaseDirectory, "fixtures", "valid/loot-fight.json")))!.AsObject();
        (document["ticks"], document["commands"], document["version"]) = (0, new JsonArray(), "0.12.0");
        document["loot"] = new JsonObject
        {
            ["id"] = "test", ["version"] = "0.1.0", ["lifetime"] = 0, ["range"] = 2 * M, ["capacity"] = 64, ["tables"] = new JsonArray(),
        };
        var entities = document["entities"]!.AsArray();
        foreach (var (index, entity) in entities.Index())
        {
            var items = index > 0 ? [] : (piles ?? []).Select(p => p.Split(' ')).Select(p => (JsonNode)new JsonObject { ["item"] = p[0], ["quantity"] = int.Parse(p[1], CultureInfo.InvariantCulture) }).ToArray();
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
        document["lore"] = Lore();
        edit?.Invoke(document);
        return SpatialSession.Start(Encoding.UTF8.GetBytes(document.ToJsonString()));
    }

    private static Combatant Hero(SpatialSession s) => s.State.Combatants[Field.Find(s.State, "hero")];

    private static Body Body(SpatialSession s) => s.State.Bodies[Field.Find(s.State, "hero")];

    private static JsonNode Entity(JsonNode save, string id) => save["origin"]!["entities"]!.AsArray().First(e => (string)e!["id"]! == id)!;

    private static Journal Book(SpatialSession s) => Hero(s).Journal!;

    private static string Status(SpatialSession s, string quest) => Quests.StatusOf(s.Rules.Lore!, Hero(s), s.Rules.Lore!.QuestById[quest]);

    private static string Marker(SpatialSession s, string npc) => Quests.Marker(s.Rules.Lore!, Hero(s), s.Rules.Lore!.NpcById[npc]);

    private static string[] Bag(SpatialSession s) => [.. Hero(s).Belongings!.Holdings.Where(h => h.Place.Slot is null).Select(h => $"{h.Instance.Item} {h.Instance.Quantity}")];

    private static List<RpgEvent> Wait(SpatialSession s, int ticks)
    {
        var events = new List<RpgEvent>();
        for (var i = 0; i < ticks; i++)
        {
            events.AddRange(s.Tick());
        }

        return events;
    }

    private static List<RpgEvent> Kill(SpatialSession s, string creature)
    {
        Wait(s, 31);
        var events = s.Apply(new SelectTarget("hero", creature)).ToList();
        events.AddRange(s.Apply(new Cast("hero", "bolt")));
        Assert.Contains(events, e => e is Defeated d && d.EntityId == creature);
        return events;
    }

    private static List<RpgEvent> Say(SpatialSession s, string npc, params string[] options)
    {
        var events = s.Apply(new TalkTo("hero", npc)).ToList();
        foreach (var option in options)
        {
            events.AddRange(s.Apply(new ChooseOption("hero", option)));
        }

        return events;
    }

    /// <summary>Recusado: o erro esperado, e nem o estado nem o save mudam.</summary>
    private static void Refused(SpatialSession s, RpgError error, LoreCommand command)
    {
        var (state, save) = (s.State, SaveCodecV2.Write(s));
        Assert.Equal(error, Assert.Throws<RpgViolation>(() => s.Apply(command)).Error);
        Assert.Same(state, s.State);
        Assert.Equal(save, SaveCodecV2.Write(s));
    }

    [Fact]
    public void Npcs_dialogues_and_quests_come_from_the_scenario_and_characters_start_with_an_empty_journal()
    {
        var s = World();
        Assert.Equal("0.12.0", ResultCodecV3.VersionOf(s.Rules));
        Assert.Equal("0.11.0", SaveCodecV2.VersionOf(s.Rules));
        Assert.Equal(["ilda", "bento"], s.Rules.Lore!.Npcs.Select(n => n.Id));
        Assert.Equal(Journal.Empty, Book(s));
        Assert.Null(s.State.Combatants[Field.Find(s.State, "slime-a")].Journal);
        Assert.Equal(("available", "locked"), (Status(s, "hunt"), Status(s, "visit")));
        Assert.Equal(("available", ""), (Marker(s, "ilda"), Marker(s, "bento")));
    }

    [Fact]
    public void Talking_needs_a_known_npc_nearby_and_only_the_options_whose_conditions_hold_are_offered()
    {
        var s = World();
        Refused(s, RpgError.UnknownNpc, new TalkTo("hero", "nobody"));
        Refused(s, RpgError.OutOfRange, new TalkTo("hero", "bento"));
        Refused(s, RpgError.NoConversation, new ChooseOption("hero", "bye"));
        Refused(s, RpgError.NoConversation, new LeaveTalk("hero"));
        Assert.Equal(RpgError.InvalidTarget, Assert.Throws<RpgViolation>(() => s.Apply(new TalkTo("slime-a", "ilda"))).Error);

        var events = s.Apply(new TalkTo("hero", "ilda"));
        Assert.Equal(new Talked(s.State.Tick + 1, "hero", "ilda", "start"), Assert.Single(events));
        Assert.Equal(new Conversation("ilda", "start"), Book(s).Talk);
        var lore = s.Rules.Lore!;
        Assert.Equal(["take-hunt", "bye"], Quests.Offered(lore, Hero(s), Quests.NodeOf(lore, Book(s).Talk!)).Select(o => o.Id));
        Refused(s, RpgError.UnknownOption, new ChooseOption("hero", "nothing"));
        Refused(s, RpgError.ConditionNotMet, new ChooseOption("hero", "rich"));
        Refused(s, RpgError.ConditionNotMet, new ChooseOption("hero", "give-hunt"));
        Assert.Equal(new TalkEnded(s.State.Tick + 1, "hero", "ilda", "left"), Assert.Single(s.Apply(new LeaveTalk("hero"))));
        Assert.Null(Book(s).Talk);
    }

    [Fact]
    public void A_quest_goes_from_accepted_through_defeat_and_collection_to_a_single_complete_reward()
    {
        var s = World(piles: ["slime-gel 3", "tonic 1"]);
        var accepted = Say(s, "ilda", "take-hunt");
        Assert.Contains(new QuestAccepted(s.State.Tick + 1, "hero", "hunt"), accepted);
        Assert.Equal(new Conversation("ilda", "after"), Book(s).Talk);
        var entry = Assert.Single(Book(s).Quests);
        Assert.Equal(("hunt", QuestStatus.Active), (entry.Quest, entry.Status));
        Assert.Equal([0, 0], entry.Progress);
        Assert.Equal(("active", "active"), (Status(s, "hunt"), Marker(s, "ilda")));
        s.Apply(new ChooseOption("hero", "ok"));
        Assert.Null(Book(s).Talk);

        // A coleta é o que está guardado (3 de 2); só falta a derrota, que conta para quem derrubou.
        Assert.Equal(2, Quests.Current(Hero(s), s.Rules.Lore!.QuestById["hunt"], Book(s).Find("hunt")!, 1));
        s.Apply(new TalkTo("hero", "ilda"));
        Refused(s, RpgError.QuestIncomplete, new ChooseOption("hero", "give-hunt"));
        var fight = Kill(s, "slime-a");
        Assert.Contains(fight, e => e is QuestProgressed { QuestId: "hunt", Objective: 0, Value: 1 });
        Assert.Equal(("ready", "ready"), (Status(s, "hunt"), Marker(s, "ilda")));

        var (experience, level) = (Hero(s).Experience, Hero(s).Level);
        var delivered = Say(s, "ilda", "give-hunt");
        var handed = Assert.Single(delivered.OfType<QuestDelivered>());
        Assert.Equal(("hunt", "ilda"), (handed.QuestId, handed.NpcId));
        Assert.Equal([("slime-gel", 2)], handed.Taken);
        var paid = Assert.Single(delivered.OfType<QuestRewarded>());
        Assert.Equal((50, 20L, 20L), ((int)paid.Experience, paid.Gold, paid.Balance));
        Assert.Contains(delivered, e => e is Gained g && g.Amount == 50);
        Assert.DoesNotContain(delivered, e => e is RewardWithheld);
        Assert.Equal(experience + 50, Hero(s).Experience);
        Assert.True(Hero(s).Level >= level);
        Assert.Equal(20, Hero(s).Gold);
        Assert.Equal(["slime-gel 1", "tonic 3", "lucky-charm 1"], Bag(s));
        Assert.Equal(QuestStatus.Done, Book(s).Find("hunt")!.Status);
        Assert.Equal(("done", "available"), (Status(s, "hunt"), Status(s, "visit")));
        Assert.Null(Book(s).Talk); // a opção sem próximo ponto encerra

        // Entregar outra vez não existe: a opção some e, forçada, é recusada sem mudar nada.
        s.Apply(new TalkTo("hero", "ilda"));
        Refused(s, RpgError.ConditionNotMet, new ChooseOption("hero", "give-hunt"));
        Refused(s, RpgError.ConditionNotMet, new ChooseOption("hero", "take-hunt"));
        Refused(s, RpgError.NoPendingReward, new ClaimReward("hero", "hunt"));
        Assert.Equal(20, Hero(s).Gold);
    }

    [Fact]
    public void Talking_to_the_target_completes_an_interaction_and_the_receiver_must_be_the_one_who_hears_it()
    {
        var s = World(piles: ["slime-gel 2"]);
        Say(s, "ilda", "take-hunt", "ok");
        Kill(s, "slime-a");
        Say(s, "ilda", "give-hunt");
        Say(s, "ilda", "take-visit");
        Assert.Equal(("active", "active"), (Status(s, "visit"), Marker(s, "bento")));

        // Ir até Bento: rumo nordeste até ficar ao alcance; a conversa com Ilda já tinha terminado.
        s.Apply(new Steer("hero", 32));
        var bento = s.Rules.Lore!.NpcById["bento"];
        for (var i = 0; i < 600 && !Quests.Near(s.Rules.Lore!, Body(s), bento); i++)
        {
            s.Tick();
        }

        s.Apply(new Stop("hero"));
        Assert.True(Quests.Near(s.Rules.Lore!, Body(s), bento));
        var talk = s.Apply(new TalkTo("hero", "bento"));
        Assert.Contains(talk, e => e is QuestProgressed { QuestId: "visit", Objective: 0, Value: 1 });
        Assert.Equal("ready", Status(s, "visit"));
        var delivered = s.Apply(new ChooseOption("hero", "give-visit"));
        Assert.Contains(delivered, e => e is QuestRewarded { QuestId: "visit", Gold: 5 });
        Assert.Equal(25, Hero(s).Gold);
    }

    [Fact]
    public void A_conversation_ends_by_itself_when_the_character_walks_away()
    {
        var s = World();
        s.Apply(new TalkTo("hero", "ilda"));
        s.Apply(new Steer("hero", 128)); // para oeste, longe de Ilda
        var events = Wait(s, 120);
        var ended = Assert.Single(events.OfType<TalkEnded>());
        Assert.Equal(("ilda", "away"), (ended.NpcId, ended.Reason));
        Assert.Null(Book(s).Talk);
        Refused(s, RpgError.NoConversation, new ChooseOption("hero", "take-hunt"));
    }

    [Fact]
    public void With_a_full_inventory_the_whole_reward_stays_pending_and_is_claimed_once_when_there_is_room()
    {
        // Oito espaços cheios; a entrega libera o espaço do gel, mas o tônico e o amuleto não cabem os dois.
        var s = World(capacity: 8, piles: ["slime-gel 2", "short-blade 1", "short-blade 1", "short-blade 1", "short-blade 1", "short-blade 1", "short-blade 1", "padded-vest 1"]);
        Say(s, "ilda", "take-hunt", "ok");
        Kill(s, "slime-a");
        var (experience, gold) = (Hero(s).Experience, Hero(s).Gold);
        var delivered = Say(s, "ilda", "give-hunt");
        Assert.Contains(delivered, e => e is QuestDelivered);
        Assert.Equal("full", Assert.Single(delivered.OfType<RewardWithheld>()).Reason);
        Assert.DoesNotContain(delivered, e => e is QuestRewarded or Gained);
        Assert.Equal((experience, gold), (Hero(s).Experience, Hero(s).Gold)); // nada em parte: nem XP, nem Ouro, nem item
        Assert.Equal(7, Bag(s).Length);
        Assert.Equal(("pending", "active", "locked"), (Status(s, "hunt"), Marker(s, "ilda"), Status(s, "visit")));

        // Ainda cheio: recusado, e nada muda. Pendente não se abandona nem se entrega de novo.
        Refused(s, RpgError.InventoryFull, new ClaimReward("hero", "hunt"));
        Refused(s, RpgError.QuestNotActive, new AbandonQuest("hero", "hunt"));
        s.Apply(new TalkTo("hero", "ilda"));
        Refused(s, RpgError.ConditionNotMet, new ChooseOption("hero", "give-hunt"));
        Refused(s, RpgError.InventoryFull, new ChooseOption("hero", "claim-hunt"));

        // Com espaço, o resgate entra inteiro, uma vez.
        var blade = Hero(s).Belongings!.Holdings.First(h => h.Instance.Item == "short-blade").Instance.Uid;
        Wait(s, 31);
        s.Apply(new EquipItem("hero", blade, "weapon"));
        var paid = Assert.Single(s.Apply(new ClaimReward("hero", "hunt")).OfType<QuestRewarded>());
        Assert.Equal(("hunt", 20L), (paid.QuestId, paid.Gold));
        Assert.Equal((experience + 50, gold + 20), (Hero(s).Experience, Hero(s).Gold));
        Assert.Contains("tonic 2", Bag(s));
        Assert.Contains("lucky-charm 1", Bag(s));
        Assert.Equal("done", Status(s, "hunt"));
        Refused(s, RpgError.NoPendingReward, new ClaimReward("hero", "hunt"));
    }

    [Fact]
    public void Gold_that_would_pass_the_ceiling_keeps_the_reward_pending()
    {
        var s = World(piles: ["slime-gel 2"]);
        Say(s, "ilda", "take-hunt", "ok");
        Kill(s, "slime-a");
        s = Rich(s);
        var delivered = Say(s, "ilda", "give-hunt");
        Assert.Equal("limit", Assert.Single(delivered.OfType<RewardWithheld>()).Reason);
        Assert.Equal(Looting.MaxGold - 5, Hero(s).Gold);
        Refused(s, RpgError.GoldLimit, new ClaimReward("hero", "hunt"));
    }

    /// <summary>A mesma sessão num segmento novo, com o herói perto do teto de Ouro.</summary>
    private static SpatialSession Rich(SpatialSession s)
    {
        s.Tick();
        s.Roll();
        var save = JsonNode.Parse(SaveCodecV2.Write(s))!;
        foreach (var part in new[] { "origin", "state" })
        {
            save[part]!["entities"]!.AsArray().First(e => (string)e!["id"]! == "hero")!["gold"] = (Looting.MaxGold - 5).ToString(CultureInfo.InvariantCulture);
        }

        return SaveCodecV2.Read(Encoding.UTF8.GetBytes(save.ToJsonString()));
    }

    [Fact]
    public void Abandoning_clears_the_progress_and_makes_the_quest_available_again()
    {
        var s = World(piles: ["slime-gel 2"]);
        Refused(s, RpgError.UnknownQuest, new AbandonQuest("hero", "nothing"));
        Refused(s, RpgError.QuestNotActive, new AbandonQuest("hero", "hunt"));
        Say(s, "ilda", "take-hunt", "ok");
        Kill(s, "slime-a");
        Assert.Equal([1, 0], Book(s).Find("hunt")!.Progress);
        Assert.Equal(new QuestAbandoned(s.State.Tick + 1, "hero", "hunt"), Assert.Single(s.Apply(new AbandonQuest("hero", "hunt"))));
        Assert.Empty(Book(s).Quests);
        Assert.Equal("available", Status(s, "hunt"));
        Assert.Equal(["slime-gel 2"], Bag(s)); // abandonar não tira nada do inventário
        Say(s, "ilda", "take-hunt");
        Assert.Equal([0, 0], Book(s).Find("hunt")!.Progress);
    }

    [Fact]
    public void Npcs_block_bodies_like_entities()
    {
        var s = World();
        var (at, z) = (Field.Find(s.State, "hero"), Body(s).Z);
        Assert.False(Ground.Free(s.Rules, s.State.Combatants, s.State.Bodies, at, 3_500_000, 1_500_000, z));
        Assert.True(Ground.Free(s.Rules, s.State.Combatants, s.State.Bodies, at, 3_500_000, 2_300_000, z));
    }

    [Fact]
    public void The_journal_and_an_open_conversation_survive_a_save_byte_for_byte()
    {
        var s = World(piles: ["slime-gel 2"]);
        Say(s, "ilda", "take-hunt", "ok");
        Kill(s, "slime-a");
        s.Apply(new TalkTo("hero", "ilda"));
        s.Tick(); // o pedido vale no tick seguinte
        var save = SaveCodecV2.Write(s);
        var loaded = SaveCodecV2.Read(save);
        Assert.Equal(save, SaveCodecV2.Write(loaded));
        Assert.Equal(Book(s).Talk, Book(loaded).Talk);
        Assert.Equal(Book(s).Quests.Single().Progress, Book(loaded).Quests.Single().Progress);

        // Num segmento novo, o diário vem da origem.
        s.Tick();
        s.Roll();
        var rolled = SaveCodecV2.Write(s);
        var again = SaveCodecV2.Read(rolled);
        Assert.Equal(rolled, SaveCodecV2.Write(again));
        Assert.Equal("ready", Status(again, "hunt"));
        var json = JsonNode.Parse(rolled)!;
        Assert.Equal("active", (string)Entity(json, "hero")["journal"]!["quests"]![0]!["status"]!);
        Assert.Null(Entity(json, "slime-a")["journal"]);
    }

    [Theory]
    [InlineData("unknown-quest")]
    [InlineData("progress-over")]
    [InlineData("collect-counter")]
    [InlineData("requirement")]
    [InlineData("far-talk")]
    [InlineData("creature-journal")]
    public void A_damaged_journal_in_the_origin_is_refused(string damage)
    {
        var s = World(piles: ["slime-gel 2"]);
        Say(s, "ilda", "take-hunt", "ok");
        s.Tick();
        s.Roll();
        var save = JsonNode.Parse(SaveCodecV2.Write(s))!;
        var hero = Entity(save, "hero");
        var entry = hero["journal"]!["quests"]![0]!;
        switch (damage)
        {
            case "unknown-quest": entry["id"] = "nothing"; break;
            case "progress-over": entry["progress"]![0] = 2; break;
            case "collect-counter": entry["progress"]![1] = 1; break;
            case "requirement": entry["id"] = "visit"; entry["progress"] = new JsonArray(0); break;
            case "far-talk": hero["journal"]!["talk"] = new JsonObject { ["npc"] = "bento", ["node"] = "start" }; break;
            default: Entity(save, "slime-a")["journal"] = new JsonObject { ["quests"] = new JsonArray(), ["talk"] = null }; break;
        }

        Assert.Throws<SaveFormatException>(() => SaveCodecV2.Read(Encoding.UTF8.GetBytes(save.ToJsonString())));
    }

    [Theory]
    [InlineData("npc-named-like-an-entity", RpgError.InvalidDefinition)]
    [InlineData("npc-on-an-entity", RpgError.EntityOverlap)]
    [InlineData("npc-outside", RpgError.EntityOutOfBounds)]
    [InlineData("giver-without-quests", RpgError.InvalidDefinition)]
    [InlineData("accept-by-another-npc", RpgError.InvalidDefinition)]
    [InlineData("requires-later-quest", RpgError.UnknownQuest)]
    [InlineData("defeat-a-character", RpgError.UnknownEntity)]
    [InlineData("collect-unknown-item", RpgError.UnknownItem)]
    [InlineData("reward-over-stack", RpgError.InvalidQuantity)]
    [InlineData("next-unknown-node", RpgError.InvalidDefinition)]
    [InlineData("range-too-short", RpgError.InvalidDefinition)]
    [InlineData("interact-twice", RpgError.InvalidDefinition)]
    public void Inconsistent_lore_is_refused_at_load(string damage, RpgError error)
    {
        var thrown = Assert.Throws<RpgViolation>(() => World(edit: d =>
        {
            var lore = d["lore"]!;
            var quests = lore["quests"]!.AsArray();
            switch (damage)
            {
                case "npc-named-like-an-entity": lore["npcs"]![1]!["id"] = "friend"; break;
                case "npc-on-an-entity": (lore["npcs"]![0]!["x"], lore["npcs"]![0]!["y"]) = (2_600_000, 1_500_000); break;
                case "npc-outside": lore["npcs"]![0]!["x"] = 9_000_000; break;
                case "giver-without-quests": lore["npcs"]![0]!["roles"] = new JsonArray("dialogue"); break;
                case "accept-by-another-npc": quests[0]!["giver"] = "bento"; break;
                case "requires-later-quest": quests[0]!["requires"] = new JsonArray("visit"); break;
                case "defeat-a-character": quests[0]!["objectives"]![0]!["targets"]![0] = "friend"; break;
                case "collect-unknown-item": quests[0]!["objectives"]![1]!["targets"]![0] = "nothing"; break;
                case "reward-over-stack": quests[0]!["reward"]!["items"]![1]!["quantity"] = 2; break;
                case "next-unknown-node": lore["dialogues"]![0]!["nodes"]![0]!["options"]![0]!["next"] = "nowhere"; break;
                case "range-too-short": lore["range"] = 100_000; break;
                default: quests[1]!["objectives"]![0]!["count"] = 2; break;
            }
        }));
        Assert.Equal(error, thrown.Error);
    }

    [Fact]
    public void The_same_commands_give_the_same_journal()
    {
        static byte[] Play()
        {
            var s = World(piles: ["slime-gel 2"]);
            Say(s, "ilda", "take-hunt", "ok");
            Kill(s, "slime-a");
            Say(s, "ilda", "give-hunt");
            return SaveCodecV2.Write(s);
        }

        Assert.Equal(Play(), Play());
    }

    [Fact]
    public void A_world_save_migrates_with_everything_kept_and_empty_journals()
    {
        var old = World(piles: ["slime-gel 2", "tonic 3"], edit: d =>
        {
            d["version"] = "0.11.0";
            d.Remove("lore");
        });
        Kill(old, "slime-a");
        old.Tick();
        var definition = JsonNode.Parse(old.Definition.Span)!.AsObject();
        definition["version"] = "0.12.0";
        definition["lore"] = Lore();
        var target = Encoding.UTF8.GetBytes(definition.ToJsonString());
        var source = new MigrationSource("0.10.0", "world", 1, new string('a', 64));
        var migrated = SpatialMigration.ToQuests(old, target, source);
        Assert.Equal(0, migrated.State.Tick);
        Assert.Equal(old.State.Combatants.Select(c => (c.Id, c.Experience, c.Gold, c.Health, c.Alive)), migrated.State.Combatants.Select(c => (c.Id, c.Experience, c.Gold, c.Health, c.Alive)));
        Assert.Equal(old.State.Combatants.Select(c => c.Belongings!.Holdings.Count), migrated.State.Combatants.Select(c => c.Belongings!.Holdings.Count));
        Assert.Equal(Journal.Empty, migrated.State.Combatants[Field.Find(migrated.State, "hero")].Journal);
        Assert.Null(migrated.State.Combatants[Field.Find(migrated.State, "slime-a")].Journal);
        var save = SaveCodecV2.Write(migrated);
        Assert.Equal(save, SaveCodecV2.Write(SaveCodecV2.Read(save)));

        Assert.Equal("SAVE_ALREADY_QUESTS", Assert.Throws<ContractViolation>(() => SpatialMigration.ToQuests(migrated, target, source)).Code);
        definition["seed"] = 99;
        var other = Encoding.UTF8.GetBytes(definition.ToJsonString());
        Assert.Equal("SAVE_OTHER_SCENARIO", Assert.Throws<ContractViolation>(() => SpatialMigration.ToQuests(old, other, source)).Code);
    }

    [Fact]
    public void Navigation_avoids_npcs_instead_of_routing_through_them()
    {
        var session = World();
        var npc = session.Rules.Lore!.Npcs[0];
        var r = session.Rules.Physics!.Radius;
        // Hero west of NPC, goal east of NPC on the same Y line
        var fromX = npc.Spec.X - 3 * r;
        var goalX = npc.Spec.X + 3 * r;
        var y = npc.Spec.Y;
        Assert.False(Navigation.Straight(session.Rules, [], fromX, y, goalX, y));
        var next = Navigation.Next(session.Rules, [], fromX, y, goalX, y, null, 0, 0, 0, 200);
        Assert.NotNull(next);
        Assert.NotEqual(y, next.Value.Y);
    }
}
