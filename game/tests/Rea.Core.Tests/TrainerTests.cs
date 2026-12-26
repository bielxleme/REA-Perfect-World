using System.Text;
using System.Text.Json.Nodes;
using Rea.Contracts;
using Rea.Core.Rpg;
using Rea.Core.Spatial;
using Xunit;

namespace Rea.Core.Tests;

/// <summary>
/// LOTE052 (cenário 0.14.0): aprender com um instrutor, pelo pedido direto ou por uma opção da conversa, cobra Ouro e itens e ensina
/// numa operação só; qualquer recusa deixa o personagem como estava. Preços e níveis EXPERIMENTAIS da fixture trainer-fight.
/// </summary>
public sealed class TrainerTests
{
    private const long M = 1_000_000;

    private static JsonObject Yard(Action<JsonObject>? edit = null)
    {
        var document = JsonNode.Parse(File.ReadAllBytes(Path.Combine(AppContext.BaseDirectory, "fixtures", "valid/trainer-fight.json")))!.AsObject();
        (document["ticks"], document["commands"]) = (0, new JsonArray());
        edit?.Invoke(document);
        return document;
    }

    private static (SpatialRules Rules, SpatialState State) Start(Action<JsonObject>? edit = null) =>
        Field.Start(ScenarioCodecV3.Parse(Encoding.UTF8.GetBytes(Yard(edit).ToJsonString())));

    private static SpatialState With(SpatialState state, Func<Combatant, Combatant> change)
    {
        Combatant[] combatants = [.. state.Combatants];
        var at = Field.Find(state, "hero");
        combatants[at] = change(combatants[at]);
        return state with { Combatants = combatants };
    }

    private static Combatant Hero(SpatialState state) => state.Combatants[Field.Find(state, "hero")];

    private static int Held(SpatialState state, string item) => Quests.Held(Hero(state), item);

    /// <summary>O herói com Ouro, conversando com a instrutora.</summary>
    private static (SpatialRules Rules, SpatialState State) Lesson(long gold, Action<JsonObject>? edit = null)
    {
        var (rules, state) = Start(edit);
        return (rules, Field.Apply(rules, With(state, c => c with { Gold = gold }), new TalkTo("hero", "teacher"), 0).State);
    }

    /// <summary>O pedido é recusado com o código esperado, e o estado recebido continua com o mesmo Ouro, itens e habilidades.</summary>
    private static void Refused(RpgError error, SpatialRules rules, SpatialState state, RpgCommand command)
    {
        var (before, gold) = (Hero(state), Hero(state).Gold);
        var (known, items) = (before.Abilities!.ToArray(), before.Belongings!.Holdings.ToArray());
        Assert.Equal(error, Assert.Throws<RpgViolation>(() => Field.Apply(rules, state, command, 1)).Error);
        Assert.Same(before, Hero(state));
        Assert.Equal(gold, Hero(state).Gold);
        Assert.Equal(known, Hero(state).Abilities!);
        Assert.Equal(items, Hero(state).Belongings!.Holdings);
    }

    [Fact]
    public void The_versions_are_the_new_ones_and_the_offers_are_loaded()
    {
        var (rules, state) = Start();
        Assert.Equal(("0.14.0", "0.13.0"), (ResultCodecV3.VersionOf(rules), SaveCodecV2.VersionOf(rules)));
        Assert.Equal(6, rules.Training!.Offers.Count);
        Assert.Equal(["power-strike", "energy-burst", "fortify"], Hero(state).Abilities!);
    }

    [Fact]
    public void Learning_pays_the_whole_price_once_and_adds_the_ability_after_the_known_ones()
    {
        var (rules, state) = Lesson(10);
        var gel = Held(state, "slime-gel");
        var (after, events) = Field.Apply(rules, state, new Learn("hero", "teach-weaken"), 1);
        Assert.Equal((6L, gel - 1), (Hero(after).Gold, Held(after, "slime-gel")));
        Assert.Equal(["power-strike", "energy-burst", "fortify", "weaken"], Hero(after).Abilities!);
        var learned = Assert.Single(events.OfType<AbilityLearned>());
        Assert.Equal(("teacher", "teach-weaken", "weaken", 4L, 6L), (learned.NpcId, learned.OfferId, learned.AbilityId, learned.Gold, learned.Balance));
        Refused(RpgError.AlreadyLearned, rules, after, new Learn("hero", "teach-weaken")); // não cobra de novo

        var (chosen, _) = Field.Apply(rules, state, new ChooseOption("hero", "learn-weaken"), 1);
        Assert.Equal((Hero(after).Gold, Held(after, "slime-gel")), (Hero(chosen).Gold, Held(chosen, "slime-gel")));
        Assert.Equal(Hero(after).Abilities!, Hero(chosen).Abilities!);
    }

    [Fact]
    public void Every_refusal_leaves_gold_items_and_abilities_as_they_were()
    {
        var (rules, state) = Lesson(3);
        Refused(RpgError.NotEnoughGold, rules, state, new Learn("hero", "teach-weaken"));
        Refused(RpgError.NotEnoughGold, rules, state, new ChooseOption("hero", "learn-weaken"));
        Refused(RpgError.LevelTooLow, rules, state, new Learn("hero", "teach-wound"));
        Refused(RpgError.ConditionNotMet, rules, state, new Learn("hero", "teach-wave"));
        Refused(RpgError.NotEnoughItems, rules, state, new Learn("hero", "teach-recovery"));
        Refused(RpgError.AlreadyLearned, rules, state, new Learn("hero", "teach-strike"));
        Refused(RpgError.UnknownOffer, rules, state, new Learn("hero", "nothing"));
    }

    [Fact]
    public void A_direct_order_needs_the_talk_with_that_instructor_and_to_be_near()
    {
        var (rules, start) = Start();
        var rich = With(start, c => c with { Gold = 1000 });
        Refused(RpgError.NoConversation, rules, rich, new Learn("hero", "teach-weaken"));
        var (warden, _) = Field.Apply(rules, rich, new TalkTo("hero", "warden"), 0);
        Refused(RpgError.UnknownOffer, rules, warden, new Learn("hero", "teach-weaken"));

        var (talking, _) = Field.Apply(rules, rich, new TalkTo("hero", "teacher"), 0);
        Body[] bodies = [.. talking.Bodies];
        var at = Field.Find(talking, "hero");
        bodies[at] = bodies[at] with { X = 7 * M, Y = 7 * M };
        Refused(RpgError.OutOfRange, rules, talking with { Bodies = bodies }, new Learn("hero", "teach-weaken"));
    }

    [Fact]
    public void The_limit_of_sixteen_abilities_holds_and_costs_nothing()
    {
        string[] names = [.. Enumerable.Range(0, 13).Select(i => $"extra-{i}")];
        var (rules, state) = Lesson(100, d =>
        {
            var entries = d["abilities"]!["entries"]!.AsArray();
            foreach (var name in names)
            {
                var copy = entries[0]!.DeepClone();
                copy["id"] = name;
                entries.Add(copy);
                d["entities"]![0]!["abilities"]!.AsArray().Add(name);
            }
        });
        Assert.Equal(16, Hero(state).Abilities!.Count);
        Refused(RpgError.AbilityLimit, rules, state, new Learn("hero", "teach-weaken"));
        var room = With(state, c => c with { Abilities = [.. c.Abilities!.Take(15)] });
        Assert.Equal(16, Hero(Field.Apply(rules, room, new Learn("hero", "teach-weaken"), 1).State).Abilities!.Count);
    }

    [Fact]
    public void An_option_whose_second_lesson_fails_teaches_and_charges_nothing()
    {
        var (rules, state) = Lesson(5, d => d["lore"]!["dialogues"]![2]!["nodes"]![0]!["options"]![0]!["then"] = new JsonArray(
            new JsonObject { ["kind"] = "learn", ["offer"] = "teach-weaken" }, new JsonObject { ["kind"] = "learn", ["offer"] = "teach-rime" }));
        Refused(RpgError.NotEnoughGold, rules, state, new ChooseOption("hero", "learn-weaken"));
    }

    [Fact]
    public void An_equipped_item_never_pays_for_a_lesson()
    {
        var (rules, state) = Lesson(0, d => d["trainer"]!["offers"]![0]!.AsObject()["items"] = new JsonArray(new JsonObject { ["item"] = "short-blade", ["quantity"] = 1 }));
        var free = With(state, c => c with { Gold = 4 });
        Assert.Equal(0, Held(Field.Apply(rules, free, new Learn("hero", "teach-weaken"), 1).State, "short-blade"));
        var (worn, _) = Field.Apply(rules, free, new EquipItem("hero", "hero:1", "weapon"), 1);
        Refused(RpgError.NotEnoughItems, rules, worn, new Learn("hero", "teach-weaken"));
    }

    [Fact]
    public void The_previous_contract_does_not_know_instructors()
    {
        var old = Yard(d => d["version"] = "0.13.0");
        Assert.Throws<ContractViolation>(() => ScenarioCodecV3.Parse(Encoding.UTF8.GetBytes(old.ToJsonString())));
    }
}
