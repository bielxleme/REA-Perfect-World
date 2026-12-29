using System.Globalization;
using System.Security.Cryptography;
using System.Text.Json;
using Rea.Core.Rpg;
using Rea.Core.Spatial;

namespace Rea.Contracts;

/// <summary>
/// Escrita canônica de <c>contracts/result-0.3.schema.json</c>: o resultado 0.2.0 com posição, resto, direção,
/// velocidade e intervalo em inteiros. Não há evento de movimento; a posição está no estado.
/// </summary>
public static class ResultCodecV3
{
    public const string Version = "0.3.0";

    /// <summary>LOTE-045-B: com terreno e física, o resultado é 0.4.0 e traz <c>vz</c> e <c>grounded</c>.</summary>
    public const string VersionPhysics = "0.4.0";

    /// <summary>LOTE-046-C: o 0.4.0 mais <c>mind</c> em cada entidade e o evento <c>respawned</c>.</summary>
    public const string VersionBehaviour = "0.5.0";

    /// <summary>LOTE-047-A: o 0.5.0 mais <c>fighter</c> em cada entidade e os eventos <c>swung</c> e <c>disengaged</c>.</summary>
    public const string VersionCombat = "0.6.0";

    /// <summary>LOTE-047-B: o 0.6.0 mais <c>abilities</c> e <c>effects</c> em cada entidade, recargas e três eventos.</summary>
    public const string VersionAbilities = "0.7.0";

    /// <summary>LOTE-048-A: o 0.7.0 com as instâncias de item no lugar de <c>equipment</c> e da lista <c>inventory</c>, e seis eventos.</summary>
    public const string VersionItems = "0.8.0";

    /// <summary>LOTE-048-B: o 0.8.0 com <c>gold</c> e <c>autoCollect</c> em cada entidade, os drops do chão e três eventos.</summary>
    public const string VersionLoot = "0.9.0";

    /// <summary>LOTE-048-B-R1: o 0.9.0 com <c>fetch</c> no combate de cada entidade, drops sem prazo e dois eventos.</summary>
    public const string VersionFetch = "0.10.0";

    /// <summary>LOTE-048-B-R2: o 0.10.0 com o chão persistente; o documento tem a mesma forma, com até 10.000 drops.</summary>
    public const string VersionWorld = "0.11.0";

    /// <summary>LOTE-049-A: o 0.11.0 com o diário (<c>journal</c>) de cada personagem e nove eventos de conversa e missão.</summary>
    public const string VersionQuests = "0.12.0";

    /// <summary>LOTE-050-A: o 0.12.0 com <c>vitals</c> em cada entidade (retorno e pontos seguros) e o evento <c>revived</c>.</summary>
    public const string VersionVitality = "0.13.0";

    /// <summary>LOTE052: o 0.13.0 com o evento <c>ability-learned</c>; o aprendido já estava em <c>abilities</c>.</summary>
    public const string VersionTrainer = "0.14.0";

    /// <summary>LOTE053: o 0.14.0 com <c>trades</c> no diário e os eventos <c>item-bought</c> e <c>item-sold</c>.</summary>
    public const string VersionMerchant = "0.15.0";

    /// <summary>LOTE055-A: o 0.15.0 com <c>travel</c> no combate de cada entidade e os eventos <c>travel-started</c> e <c>travel-ended</c>.</summary>
    public const string VersionTravel = "0.16.0";

    /// <summary>LOTE058-A: o 0.16.0 com o fim de viagem <c>exhausted</c> e a recusa <c>SEARCH_EXHAUSTED</c>.</summary>
    public const string VersionLongTravel = "0.17.0";

    /// <summary>LOTE060-A: o 0.17.0 com <c>crafts</c> no diário, o evento <c>item-crafted</c> e a recusa <c>UNKNOWN_RECIPE</c>.</summary>
    public const string VersionCrafting = "0.18.0";

    public static string VersionOf(SpatialRules rules) =>
        rules.Crafting is not null ? VersionCrafting : rules.Travel is { Extended: true } ? VersionLongTravel : rules.Travel is not null ? VersionTravel : rules.Commerce is not null ? VersionMerchant :rules.Training is not null ? VersionTrainer : rules.Vitality is not null ? VersionVitality : rules.Lore is not null ? VersionQuests : rules.Rewards is { } loot ? (loot.Capacity > 0 ? VersionWorld : loot.Fetch ? VersionFetch : VersionLoot) : rules.Combat.Wares is not null ? VersionItems : rules.Repertoire is not null ? VersionAbilities : rules.Armory is not null ? VersionCombat : rules.Autonomy is not null ? VersionBehaviour : rules.Physics is null ? Version : VersionPhysics;

    public static (bool Accepted, byte[] Document) Execute(ReadOnlyMemory<byte> scenario)
    {
        try
        {
            var parsed = ScenarioCodecV3.Parse(scenario);
            var (rules, state) = Field.Start(parsed);
            var events = new List<RpgEvent>();
            state = Field.Run(rules, state, parsed.Commands, parsed.Ticks, events);
            return (true, Ok(rules, state, events));
        }
        catch (ContractViolation violation)
        {
            return (false, Rejected(violation.Code, violation.Path, Declared(scenario)));
        }
        catch (RpgViolation violation)
        {
            return (false, Rejected(ResultCodecV2.Code(violation.Error), violation.Path, Declared(scenario)));
        }
    }

    public static byte[] Ok(SpatialRules rules, SpatialState state, IReadOnlyList<RpgEvent> events)
    {
        ArgumentNullException.ThrowIfNull(rules);
        ArgumentNullException.ThrowIfNull(state);
        ArgumentNullException.ThrowIfNull(events);
        var hash = Convert.ToHexStringLower(SHA256.HashData(ResultCodecV2.Write(writer =>
        {
            writer.WriteStartObject();
            Body(writer, rules, state, events);
            writer.WriteEndObject();
        })));

        return ResultCodecV2.Write(writer =>
        {
            ResultCodecV2.Header(writer, "ok", VersionOf(rules));
            Body(writer, rules, state, events);
            writer.WriteString("sha256", hash);
            writer.WriteEndObject();
        });
    }

    public static byte[] Rejected(string code, string path, string version = Version) => ResultCodecV2.Rejected(code, path, version);

    private static string Declared(ReadOnlyMemory<byte> scenario) =>
        ScenarioCodecV3.DeclaresCrafting(scenario) ? VersionCrafting
        : ScenarioCodecV3.DeclaresLongTravel(scenario) ? VersionLongTravel
        : ScenarioCodecV3.DeclaresTravel(scenario) ? VersionTravel
        : ScenarioCodecV3.DeclaresMerchant(scenario) ? VersionMerchant
        : ScenarioCodecV3.DeclaresTrainer(scenario) ? VersionTrainer
        : ScenarioCodecV3.DeclaresVitality(scenario) ? VersionVitality
        : ScenarioCodecV3.DeclaresQuests(scenario) ? VersionQuests
        : ScenarioCodecV2.Declares(scenario, ScenarioCodecV3.VersionWorld, ScenarioCodecV3.MaxBytes) ? VersionWorld
        : ScenarioCodecV2.Declares(scenario, ScenarioCodecV3.VersionFetch, ScenarioCodecV3.MaxBytes) ? VersionFetch
        : ScenarioCodecV2.Declares(scenario, ScenarioCodecV3.VersionLoot, ScenarioCodecV3.MaxBytes) ? VersionLoot
        : ScenarioCodecV2.Declares(scenario, ScenarioCodecV3.VersionItems, ScenarioCodecV3.MaxBytes) ? VersionItems
        : ScenarioCodecV2.Declares(scenario, ScenarioCodecV3.VersionAbilities, ScenarioCodecV3.MaxBytes) ? VersionAbilities
        : ScenarioCodecV2.Declares(scenario, ScenarioCodecV3.VersionCombat, ScenarioCodecV3.MaxBytes) ? VersionCombat
        : ScenarioCodecV2.Declares(scenario, ScenarioCodecV3.VersionBehaviour, ScenarioCodecV3.MaxBytes) ? VersionBehaviour
        : ScenarioCodecV2.Declares(scenario, ScenarioCodecV3.VersionPhysics, ScenarioCodecV3.MaxBytes) ? VersionPhysics : Version;

    /// <summary>LOTE-046-C: o comportamento de uma entidade no 0.5.0 (nulo para quem não tem).</summary>
    public static void Mind(Utf8JsonWriter writer, SpatialRules rules, SpatialState state, int index)
    {
        ArgumentNullException.ThrowIfNull(writer);
        ArgumentNullException.ThrowIfNull(rules);
        ArgumentNullException.ThrowIfNull(state);
        if (rules.Autonomy is not { } autonomy)
        {
            return;
        }

        if (autonomy.Behaviours[index] is not { } config || state.Minds![index] is not { } mind)
        {
            writer.WriteNull("mind");
            return;
        }

        writer.WriteStartObject("mind");
        writer.WriteString("profile", config.Profile.ToString().ToLowerInvariant());
        writer.WriteString("mode", mind.Mode.ToString().ToLowerInvariant());
        writer.WriteNumber("until", mind.Until);
        writer.WriteNumber("goalX", mind.GoalX);
        writer.WriteNumber("goalY", mind.GoalY);
        writer.WriteNumber("wayX", mind.WayX);
        writer.WriteNumber("wayY", mind.WayY);
        writer.WriteNumber("seen", mind.Seen);
        writer.WriteNumber("calm", mind.Calm);
        writer.WriteNumber("lastX", mind.LastX);
        writer.WriteNumber("lastY", mind.LastY);
        writer.WriteNumber("stalls", mind.Stalls);
        writer.WriteEndObject();
    }

    /// <summary>LOTE-047-A: o combate de uma entidade no 0.6.0: vida, golpe em andamento e ordem.</summary>
    public static void Fighter(Utf8JsonWriter writer, SpatialRules rules, SpatialState state, int index)
    {
        ArgumentNullException.ThrowIfNull(writer);
        ArgumentNullException.ThrowIfNull(rules);
        ArgumentNullException.ThrowIfNull(state);
        if (state.Fighters is not { } fighters)
        {
            return;
        }

        // LOTE-047-B: no 0.7.0 entram a habilidade em andamento, a pendente e as recargas; o 0.6.0 sai como sempre.
        var gifted = state.Combatants[index].Effects is not null;
        var fighter = fighters[index];
        writer.WriteStartObject("fighter");
        writer.WriteNumber("life", fighter.Life);
        writer.WriteString("stage", fighter.Stage.ToString().ToLowerInvariant());
        writer.WriteString("attack", fighter.Attack);
        writer.WriteString("target", fighter.Target);
        writer.WriteNumber("targetLife", fighter.TargetLife);
        writer.WriteNumber("until", fighter.Until);
        if (fighter.Order is { } order)
        {
            writer.WriteStartObject("order");
            writer.WriteString("attack", order.Attack);
            writer.WriteString("target", order.Target);
            writer.WriteNumber("life", order.Life);
            writer.WriteNumber("wayX", order.WayX);
            writer.WriteNumber("wayY", order.WayY);
            writer.WriteNumber("lastX", order.LastX);
            writer.WriteNumber("lastY", order.LastY);
            writer.WriteNumber("stalls", order.Stalls);
            if (gifted)
            {
                writer.WriteString("ability", order.Ability);
            }

            writer.WriteEndObject();
        }
        else
        {
            writer.WriteNull("order");
        }

        if (gifted)
        {
            writer.WriteString("ability", fighter.Ability);
            writer.WriteStartArray("cooldowns");
            foreach (var cooldown in fighter.Cooldowns ?? [])
            {
                writer.WriteStartObject();
                writer.WriteString("ability", cooldown.Ability);
                writer.WriteNumber("until", cooldown.Until);
                writer.WriteEndObject();
            }

            writer.WriteEndArray();
        }

        if (rules.Rewards is { Fetch: true }) // LOTE-048-B-R1: a ida até um drop, no 0.10.0
        {
            if (fighter.Fetch is { } fetch)
            {
                writer.WriteStartObject("fetch");
                writer.WriteString("drop", fetch.Id);
                writer.WriteNumber("wayX", fetch.WayX);
                writer.WriteNumber("wayY", fetch.WayY);
                writer.WriteNumber("lastX", fetch.LastX);
                writer.WriteNumber("lastY", fetch.LastY);
                writer.WriteNumber("stalls", fetch.Stalls);
                writer.WriteEndObject();
            }
            else
            {
                writer.WriteNull("fetch");
            }
        }

        if (rules.Travel is not null) // LOTE055-A: a viagem até um ponto, no 0.16.0
        {
            if (fighter.Travel is { } journey)
            {
                writer.WriteStartObject("travel");
                writer.WriteNumber("x", journey.X);
                writer.WriteNumber("y", journey.Y);
                writer.WriteNumber("wayX", journey.WayX);
                writer.WriteNumber("wayY", journey.WayY);
                writer.WriteNumber("lastX", journey.LastX);
                writer.WriteNumber("lastY", journey.LastY);
                writer.WriteNumber("stalls", journey.Stalls);
                writer.WriteBoolean("held", journey.Held);
                writer.WriteEndObject();
            }
            else
            {
                writer.WriteNull("travel");
            }
        }

        writer.WriteEndObject();
    }

    /// <summary>LOTE-047-B: o que a entidade aprendeu e os efeitos temporários em vigor sobre ela, no 0.7.0.</summary>
    public static void Gifts(Utf8JsonWriter writer, SpatialState state, int index)
    {
        ArgumentNullException.ThrowIfNull(writer);
        ArgumentNullException.ThrowIfNull(state);
        var combatant = state.Combatants[index];
        if (combatant.Effects is not { } effects)
        {
            return;
        }

        writer.WriteStartArray("abilities");
        foreach (var ability in combatant.Abilities!)
        {
            writer.WriteStringValue(ability);
        }

        writer.WriteEndArray();
        writer.WriteStartArray("effects");
        foreach (var effect in effects)
        {
            writer.WriteStartObject();
            writer.WriteString("ability", effect.Ability);
            writer.WriteNumber("index", effect.Index);
            writer.WriteString("source", effect.Source);
            writer.WriteNumber("stacks", effect.Stacks);
            writer.WriteNumber("attack", effect.Attack);
            writer.WriteNumber("next", effect.Next);
            writer.WriteNumber("until", effect.Until);
            writer.WriteEndObject();
        }

        writer.WriteEndArray();
    }

    /// <summary>Os campos espaciais de uma entidade, no lugar do <c>x</c>/<c>y</c> da grade.</summary>
    public static void Place(Utf8JsonWriter writer, Body body, bool physics = false)
    {
        ArgumentNullException.ThrowIfNull(writer);
        ArgumentNullException.ThrowIfNull(body);
        writer.WriteNumber("x", body.X);
        writer.WriteNumber("y", body.Y);
        writer.WriteNumber("z", body.Z);
        writer.WriteNumber("restX", body.RestX);
        writer.WriteNumber("restY", body.RestY);
        writer.WriteNumber("heading", body.Heading);
        writer.WriteBoolean("moving", body.Moving);
        writer.WriteNumber("speed", body.Speed);
        writer.WriteNumber("readyAt", body.ReadyAt);
        if (physics)
        {
            writer.WriteNumber("vz", body.Vz);
            writer.WriteBoolean("grounded", body.Grounded);
        }
    }

    internal static void Entities(Utf8JsonWriter writer, SpatialRules rules, SpatialState state)
    {
        writer.WriteString("random", state.Random.ToString(CultureInfo.InvariantCulture));
        writer.WriteStartArray("entities");
        for (var i = 0; i < state.Combatants.Count; i++)
        {
            var (body, index) = (state.Bodies[i], i);
            ResultCodecV2.Entity(writer, state.Combatants[i], Battle.Derive(rules.Combat, state.Combatants[i], "/entities"), w =>
            {
                Place(w, body, rules.Physics is not null);
                Mind(w, rules, state, index);
                Fighter(w, rules, state, index);
                Gifts(w, state, index);
                Purse(w, rules, state, index);
                Journal(w, rules, state, index);
                Vitals(w, rules, state, index);
            });
        }

        writer.WriteEndArray();
        Drops(writer, rules, state);
    }

    /// <summary>
    /// LOTE-050-A: o retorno de um personagem no 0.13.0 (nulo para criaturas): o tick da volta (0 de pé ou antes de marcada) e os
    /// pontos seguros desbloqueados, na ordem do catálogo.
    /// </summary>
    public static void Vitals(Utf8JsonWriter writer, SpatialRules rules, SpatialState state, int index)
    {
        ArgumentNullException.ThrowIfNull(writer);
        ArgumentNullException.ThrowIfNull(rules);
        ArgumentNullException.ThrowIfNull(state);
        if (rules.Vitality is null)
        {
            return;
        }

        if (state.Combatants[index].Vitals is not { } vitals)
        {
            writer.WriteNull("vitals");
            return;
        }

        writer.WriteStartObject("vitals");
        writer.WriteNumber("revive", vitals.Revive);
        writer.WriteStartArray("havens");
        foreach (var haven in vitals.Havens)
        {
            writer.WriteStringValue(haven);
        }

        writer.WriteEndArray();
        writer.WriteEndObject();
    }

    /// <summary>
    /// LOTE-049-A: o diário de um personagem no 0.12.0 (nulo para criaturas): missões aceitas, na ordem do catálogo, com estado e
    /// contadores, e a conversa aberta.
    /// </summary>
    public static void Journal(Utf8JsonWriter writer, SpatialRules rules, SpatialState state, int index)
    {
        ArgumentNullException.ThrowIfNull(writer);
        ArgumentNullException.ThrowIfNull(rules);
        ArgumentNullException.ThrowIfNull(state);
        if (rules.Lore is null)
        {
            return;
        }

        if (state.Combatants[index].Journal is not { } journal)
        {
            writer.WriteNull("journal");
            return;
        }

        writer.WriteStartObject("journal");
        writer.WriteStartArray("quests");
        foreach (var entry in journal.Quests)
        {
            writer.WriteStartObject();
            writer.WriteString("id", entry.Quest);
            writer.WriteString("status", entry.Status.ToString().ToLowerInvariant());
            writer.WriteStartArray("progress");
            foreach (var value in entry.Progress)
            {
                writer.WriteNumberValue(value);
            }

            writer.WriteEndArray();
            writer.WriteEndObject();
        }

        writer.WriteEndArray();
        if (journal.Talk is { } talk)
        {
            writer.WriteStartObject("talk");
            writer.WriteString("npc", talk.Npc);
            writer.WriteString("node", talk.Node);
            writer.WriteEndObject();
        }
        else
        {
            writer.WriteNull("talk");
        }

        if (rules.Commerce is not null) // LOTE053
        {
            writer.WriteNumber("trades", journal.Trades);
        }

        if (rules.Crafting is not null) // LOTE060-A
        {
            writer.WriteNumber("crafts", journal.Crafts);
        }

        writer.WriteEndObject();
    }

    /// <summary>LOTE-048-B: o saldo de Ouro (em texto, como a experiência) e a opção de coleta automática, no 0.9.0.</summary>
    public static void Purse(Utf8JsonWriter writer, SpatialRules rules, SpatialState state, int index)
    {
        ArgumentNullException.ThrowIfNull(writer);
        ArgumentNullException.ThrowIfNull(rules);
        ArgumentNullException.ThrowIfNull(state);
        if (rules.Rewards is null)
        {
            return;
        }

        var combatant = state.Combatants[index];
        writer.WriteString("gold", combatant.Gold.ToString(CultureInfo.InvariantCulture));
        writer.WriteBoolean("autoCollect", combatant.AutoCollect);
    }

    /// <summary>LOTE-048-B: o que está no chão (<c>item</c> nulo é Ouro) e o último número de drop usado, no 0.9.0.</summary>
    public static void Drops(Utf8JsonWriter writer, SpatialRules rules, SpatialState state)
    {
        ArgumentNullException.ThrowIfNull(writer);
        ArgumentNullException.ThrowIfNull(rules);
        ArgumentNullException.ThrowIfNull(state);
        if (rules.Rewards is null)
        {
            return;
        }

        writer.WriteStartArray("drops");
        foreach (var drop in state.Drops!)
        {
            writer.WriteStartObject();
            writer.WriteString("id", drop.Id);
            writer.WriteString("source", drop.Source);
            writer.WriteString("item", drop.Item);
            writer.WriteNumber("quantity", drop.Quantity);
            writer.WriteNumber("x", drop.X);
            writer.WriteNumber("y", drop.Y);
            writer.WriteNumber("z", drop.Z);
            writer.WriteNumber("until", drop.Until);
            writer.WriteEndObject();
        }

        writer.WriteEndArray();
        writer.WriteNumber("dropped", state.Dropped);
    }

    internal static void Events(Utf8JsonWriter writer, IReadOnlyList<RpgEvent> events)
    {
        writer.WriteStartArray("events");
        foreach (var item in events)
        {
            ResultCodecV2.Event(writer, item);
        }

        writer.WriteEndArray();
    }

    private static void Body(Utf8JsonWriter writer, SpatialRules rules, SpatialState state, IReadOnlyList<RpgEvent> events)
    {
        writer.WriteNumber("tick", state.Tick);
        writer.WriteStartObject("rules");
        writer.WriteString("formulas", rules.Combat.Formulas.Id);
        writer.WriteString("version", rules.Combat.Formulas.Version);
        writer.WriteString("status", rules.Combat.Formulas.Status);
        writer.WriteEndObject();
        Entities(writer, rules, state);
        Events(writer, events);
    }
}
