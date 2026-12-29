using System.Numerics;
using Rea.Core.Rpg;

namespace Rea.Core.Spatial;

// LOTE-049-A (EXPERIMENTAL, somente dados sintéticos): NPCs, diálogos e missões no contrato 0.12.0. Tudo é configuração: um NPC,
// uma fala, uma opção, uma condição, uma consequência, uma missão e cada objetivo são dados do cenário; o Core decide. A tela só pede
// (falar, escolher, sair, abandonar, resgatar) e desenha o que o Core devolve.
//
// Estados de uma missão para um personagem: bloqueada e disponível saem dos requisitos (não são guardadas); em andamento, pronta
// (objetivos cumpridos), entregue com recompensa pendente e concluída. Entregar acontece uma vez só: a recompensa inteira (XP, Ouro e
// itens) entra de uma vez ou fica pendente inteira, nunca em parte, e resgatá-la não repete a entrega.

/// <summary>Funções de um NPC; uma lista, para que um NPC possa combinar funções.</summary>
public enum NpcRole
{
    Dialogue,
    Quests,

    /// <summary>LOTE052 (só no 0.14.0): ensina as habilidades das ofertas dele (<c>Trainers.cs</c>).</summary>
    Trainer,

    /// <summary>LOTE053 (só no 0.15.0): compra e vende os itens do catálogo dele (<c>Merchants.cs</c>).</summary>
    Merchant,

    /// <summary>LOTE060-A (só no 0.18.0): fabrica as receitas dele (<c>Crafting.cs</c>).</summary>
    Crafter,
}

/// <summary>Um NPC como o cenário o declara: identidade, posição, rumo (0..255, como o do Core), diálogo inicial e aparência (só id).</summary>
public sealed record NpcSpec(string Id, string Name, IReadOnlyList<NpcRole> Roles, long X, long Y, int Heading, string Dialogue, string Visual);

public enum ConditionKind
{
    /// <summary>Nível do personagem pelo menos <see cref="Condition.Amount"/>.</summary>
    Level,

    /// <summary>A missão <see cref="Condition.Quest"/> num dos estados de <see cref="Condition.Statuses"/>.</summary>
    Quest,

    /// <summary>Pelo menos <see cref="Condition.Amount"/> unidades de <see cref="Condition.Item"/> guardadas (não equipadas).</summary>
    Item,
}

/// <summary>Uma condição de uma opção de diálogo. Estados válidos: locked, available, active, ready, pending e done.</summary>
public sealed record Condition(ConditionKind Kind, long Amount = 0, string? Quest = null, IReadOnlyList<string>? Statuses = null, string? Item = null);

public enum ConsequenceKind
{
    /// <summary>Aceitar a missão; só com quem a oferece.</summary>
    Accept,

    /// <summary>Entregar a missão pronta; só com quem a recebe.</summary>
    Deliver,

    /// <summary>Resgatar a recompensa pendente.</summary>
    Claim,

    /// <summary>LOTE052 (só no 0.14.0): aprender uma oferta; só com o instrutor dela.</summary>
    Learn,
}

/// <summary><see cref="Subject"/>: a missão ou, em <see cref="ConsequenceKind.Learn"/>, a oferta.</summary>
public sealed record Consequence(ConsequenceKind Kind, string Subject);

/// <summary>Uma opção: só aparece e só vale se as condições valerem; <see cref="Next"/> nulo encerra a conversa.</summary>
public sealed record DialogueOption(string Id, string Text, IReadOnlyList<Condition> When, IReadOnlyList<Consequence> Then, string? Next);

public sealed record DialogueNode(string Id, string Text, IReadOnlyList<DialogueOption> Options);

/// <summary>Um diálogo: a conversa começa no primeiro ponto.</summary>
public sealed record Dialogue(string Id, IReadOnlyList<DialogueNode> Nodes);

public enum ObjectiveKind
{
    /// <summary>Derrotar <see cref="Objective.Count"/> vezes qualquer das criaturas de <see cref="Objective.Targets"/>.</summary>
    Defeat,

    /// <summary>Ter <see cref="Objective.Count"/> unidades do item <see cref="Objective.Targets"/>[0]; a entrega as recolhe.</summary>
    Collect,

    /// <summary>Falar com o NPC <see cref="Objective.Targets"/>[0].</summary>
    Interact,
}

public sealed record Objective(ObjectiveKind Kind, string Text, IReadOnlyList<string> Targets, int Count);

/// <summary>Recompensa de uma missão, pelos sistemas que já existem: experiência, Ouro e itens do catálogo.</summary>
public sealed record QuestReward(BigInteger Experience, long Gold, IReadOnlyList<(string Item, int Quantity)> Items);

/// <summary><see cref="Level"/> e <see cref="Requires"/> (missões concluídas antes) decidem se ela está disponível.</summary>
public sealed record QuestDefinition(string Id, string Name, string Summary, string Giver, string Receiver, long Level, IReadOnlyList<string> Requires,
    IReadOnlyList<Objective> Objectives, QuestReward Reward);

/// <summary>O bloco <c>lore</c> do 0.12.0. <see cref="Range"/>: distância máxima para falar, em unidades.</summary>
public sealed record LoreSpec(string Id, string Version, long Range, IReadOnlyList<NpcSpec> Npcs, IReadOnlyList<Dialogue> Dialogues, IReadOnlyList<QuestDefinition> Quests);

/// <summary>Um NPC posto no terreno: <see cref="Z"/> é a altura do chão onde ele está.</summary>
public sealed record Npc(NpcSpec Spec, long Z)
{
    public string Id => Spec.Id;
}

/// <summary>O bloco <c>lore</c> já validado, com índices.</summary>
public sealed class Lore
{
    public Lore(long range, IReadOnlyList<Npc> npcs, IReadOnlyList<Dialogue> dialogues, IReadOnlyList<QuestDefinition> quests)
    {
        (Range, Npcs, Quests) = (range, npcs, quests);
        NpcById = npcs.ToDictionary(n => n.Id, StringComparer.Ordinal);
        Dialogues = dialogues.ToDictionary(d => d.Id, StringComparer.Ordinal);
        QuestById = quests.ToDictionary(q => q.Id, StringComparer.Ordinal);
    }

    public long Range { get; }

    public IReadOnlyList<Npc> Npcs { get; }

    public IReadOnlyList<QuestDefinition> Quests { get; }

    public IReadOnlyDictionary<string, Npc> NpcById { get; }

    public IReadOnlyDictionary<string, Dialogue> Dialogues { get; }

    public IReadOnlyDictionary<string, QuestDefinition> QuestById { get; }

    /// <summary>A posição (x, y) cai dentro do corpo de algum NPC, com a mesma meia-largura das entidades.</summary>
    public bool Blocks(long x, long y, long radius)
    {
        foreach (var npc in Npcs)
        {
            if (Math.Abs(npc.Spec.X - x) < 2 * radius && Math.Abs(npc.Spec.Y - y) < 2 * radius)
            {
                return true;
            }
        }

        return false;
    }
}

/// <summary>Um pedido de conversa ou de missão de quem o dá. Recusado, nada muda.</summary>
public abstract record LoreCommand(string EntityId) : RpgCommand(EntityId);

/// <summary>Abrir a conversa com um NPC por perto (recomeça do primeiro ponto do diálogo dele).</summary>
public sealed record TalkTo(string EntityId, string NpcId) : LoreCommand(EntityId);

/// <summary>Escolher uma opção do ponto atual da conversa; o Core confere as condições e aplica as consequências.</summary>
public sealed record ChooseOption(string EntityId, string OptionId) : LoreCommand(EntityId);

public sealed record LeaveTalk(string EntityId) : LoreCommand(EntityId);

/// <summary>Desistir de uma missão em andamento: o progresso some e ela volta a ficar disponível. Pendente ou concluída, não.</summary>
public sealed record AbandonQuest(string EntityId, string QuestId) : LoreCommand(EntityId);

/// <summary>Resgatar a recompensa pendente de uma missão já entregue, de qualquer lugar.</summary>
public sealed record ClaimReward(string EntityId, string QuestId) : LoreCommand(EntityId);

/// <summary>A conversa foi aberta ou passou ao ponto <see cref="Node"/>.</summary>
public sealed record Talked(long Tick, string EntityId, string NpcId, string Node) : RpgEvent(Tick, EntityId);

public sealed record Chose(long Tick, string EntityId, string NpcId, string Node, string OptionId) : RpgEvent(Tick, EntityId);

/// <summary>A conversa acabou: <c>closed</c> (pelo diálogo), <c>left</c>, <c>away</c> (afastou-se) ou <c>defeated</c>.</summary>
public sealed record TalkEnded(long Tick, string EntityId, string NpcId, string Reason) : RpgEvent(Tick, EntityId);

public sealed record QuestAccepted(long Tick, string EntityId, string QuestId) : RpgEvent(Tick, EntityId);

/// <summary>Um contador de objetivo mudou; <see cref="Value"/> é o novo valor.</summary>
public sealed record QuestProgressed(long Tick, string EntityId, string QuestId, int Objective, int Value) : RpgEvent(Tick, EntityId);

/// <summary>A entrega, uma vez por missão. <see cref="Taken"/>: o que os objetivos de coleta recolheram do inventário.</summary>
public sealed record QuestDelivered(long Tick, string EntityId, string QuestId, string NpcId, IReadOnlyList<(string Item, int Quantity)> Taken) : RpgEvent(Tick, EntityId);

/// <summary>A recompensa inteira entrou. <see cref="Balance"/>: o saldo de Ouro já com ela.</summary>
public sealed record QuestRewarded(long Tick, string EntityId, string QuestId, BigInteger Experience, long Gold, IReadOnlyList<(string Item, int Quantity)> Items, long Balance)
    : RpgEvent(Tick, EntityId);

/// <summary>A recompensa não coube (<c>full</c>) ou passaria do teto de Ouro (<c>limit</c>): fica pendente, inteira.</summary>
public sealed record RewardWithheld(long Tick, string EntityId, string QuestId, string Reason) : RpgEvent(Tick, EntityId);

public sealed record QuestAbandoned(long Tick, string EntityId, string QuestId) : RpgEvent(Tick, EntityId);

/// <summary>Regras dos NPCs, diálogos e missões. Só o Core decide.</summary>
public static class Quests
{
    public const int MaxNpcs = 32;
    public const int MaxDialogues = 64;
    public const int MaxNodes = 32;
    public const int MaxOptions = 6;
    public const int MaxConditions = 4;
    public const int MaxConsequences = 3;
    public const int MaxQuests = 64;
    public const int MaxObjectives = 4;
    public const int MaxTargets = 8;
    public const int MaxRewardItems = 4;
    public const int MaxCount = 999;
    public const int MaxRequires = 4;
    public const long MaxRange = 10 * Motion.Unit;

    /// <summary>Teto da experiência de uma missão (EXPERIMENTAL): o bastante para a demonstração, longe de qualquer estouro.</summary>
    public static readonly BigInteger MaxExperience = 1_000_000_000;

    public static readonly string[] Statuses = ["locked", "available", "active", "ready", "pending", "done"];

    internal static Lore Load(SpatialScenario scenario, Combatant[] combatants, Body[] bodies, Wares wares)
    {
        var (spec, terrain, physics, world) = (scenario.Lore!, scenario.Terrain!, scenario.Physics!, scenario.Combat.World);
        var radius = physics.Radius;
        if (spec.Range < 4 * radius || spec.Range > MaxRange)
        {
            throw Fail(RpgError.InvalidDefinition, "/lore/range");
        }

        var npcs = new List<Npc>();
        var known = combatants.Select(c => c.Id).ToHashSet(StringComparer.Ordinal);
        for (var index = 0; index < spec.Npcs.Count; index++)
        {
            var (npc, path) = (spec.Npcs[index], $"/lore/npcs/{index}");
            // Um NPC não divide o nome com uma entidade: os pedidos e os eventos citam os dois pelo id.
            if (index >= MaxNpcs || !known.Add(npc.Id))
            {
                throw Fail(RpgError.InvalidDefinition, $"{path}/id");
            }

            // Toda interação é por conversa: a função de diálogo é obrigatória, e cada função aparece uma vez.
            if (npc.Roles.Count == 0 || npc.Roles.Distinct().Count() != npc.Roles.Count || !npc.Roles.Contains(NpcRole.Dialogue))
            {
                throw Fail(RpgError.InvalidDefinition, $"{path}/roles");
            }

            if (!Field.Inside(world, npc.X, npc.Y) || npc.Heading is < 0 or >= Motion.Headings)
            {
                throw Fail(RpgError.EntityOutOfBounds, path);
            }

            var z = Ground.Support(terrain, npc.X, npc.Y, radius);
            // Nem dentro de parede, nem sobre uma entidade ou outro NPC: o corpo dele bloqueia como o das entidades.
            if (Ground.Blocked(terrain, physics, npc.X, npc.Y, z)
                || bodies.Any(b => Math.Abs(b.X - npc.X) < 2 * radius && Math.Abs(b.Y - npc.Y) < 2 * radius)
                || npcs.Any(o => Math.Abs(o.Spec.X - npc.X) < 2 * radius && Math.Abs(o.Spec.Y - npc.Y) < 2 * radius))
            {
                throw Fail(RpgError.EntityOverlap, path);
            }

            npcs.Add(new Npc(npc, z));
        }

        var byNpc = npcs.ToDictionary(n => n.Id, StringComparer.Ordinal);
        var quests = new Dictionary<string, QuestDefinition>(StringComparer.Ordinal);
        for (var index = 0; index < spec.Quests.Count; index++)
        {
            var (quest, path) = (spec.Quests[index], $"/lore/quests/{index}");
            if (index >= MaxQuests || quests.ContainsKey(quest.Id))
            {
                throw Fail(RpgError.InvalidDefinition, $"{path}/id");
            }

            foreach (var (who, field) in new[] { (quest.Giver, "giver"), (quest.Receiver, "receiver") })
            {
                if (!byNpc.TryGetValue(who, out var npc))
                {
                    throw Fail(RpgError.UnknownNpc, $"{path}/{field}");
                }

                if (!npc.Spec.Roles.Contains(NpcRole.Quests))
                {
                    throw Fail(RpgError.InvalidDefinition, $"{path}/{field}");
                }
            }

            // Só missões declaradas antes: a cadeia de requisitos nunca dá volta.
            if (quest.Level < 1 || quest.Requires.Count > MaxRequires || quest.Requires.Distinct(StringComparer.Ordinal).Count() != quest.Requires.Count)
            {
                throw Fail(RpgError.InvalidDefinition, path);
            }

            for (var k = 0; k < quest.Requires.Count; k++)
            {
                if (!quests.ContainsKey(quest.Requires[k]))
                {
                    throw Fail(RpgError.UnknownQuest, $"{path}/requires/{k}");
                }
            }

            if (quest.Objectives.Count is < 1 or > MaxObjectives)
            {
                throw Fail(RpgError.InvalidDefinition, $"{path}/objectives");
            }

            for (var k = 0; k < quest.Objectives.Count; k++)
            {
                Check(combatants, byNpc, wares, quest.Objectives[k], $"{path}/objectives/{k}");
            }

            var reward = quest.Reward;
            if (reward.Experience.Sign < 0 || reward.Experience > MaxExperience || reward.Gold is < 0 or > Looting.MaxGoldDrop || reward.Items.Count > MaxRewardItems)
            {
                throw Fail(RpgError.InvalidDefinition, $"{path}/reward");
            }

            for (var k = 0; k < reward.Items.Count; k++)
            {
                var (item, quantity) = reward.Items[k];
                if (!wares.Types.TryGetValue(item, out var type))
                {
                    throw Fail(RpgError.UnknownItem, $"{path}/reward/items/{k}/item");
                }

                if (quantity < 1 || quantity > type.Stack)
                {
                    throw Fail(RpgError.InvalidQuantity, $"{path}/reward/items/{k}/quantity");
                }
            }

            quests.Add(quest.Id, quest);
        }

        var dialogues = new Dictionary<string, Dialogue>(StringComparer.Ordinal);
        for (var index = 0; index < spec.Dialogues.Count; index++)
        {
            var dialogue = spec.Dialogues[index];
            if (index >= MaxDialogues || !dialogues.TryAdd(dialogue.Id, dialogue))
            {
                throw Fail(RpgError.InvalidDefinition, $"/lore/dialogues/{index}/id");
            }
        }

        for (var index = 0; index < npcs.Count; index++)
        {
            if (!dialogues.ContainsKey(npcs[index].Spec.Dialogue))
            {
                throw Fail(RpgError.InvalidDefinition, $"/lore/npcs/{index}/dialogue");
            }
        }

        for (var index = 0; index < spec.Dialogues.Count; index++)
        {
            var dialogue = spec.Dialogues[index];
            Check(dialogue, [.. npcs.Where(n => n.Spec.Dialogue == dialogue.Id)], quests, scenario.Trainer?.Offers ?? [], wares, $"/lore/dialogues/{index}");
        }

        for (var i = 0; i < combatants.Length; i++)
        {
            if (combatants[i].Kind == Kind.Character)
            {
                combatants[i] = combatants[i] with { Journal = Journal.Empty };
            }
        }

        return new Lore(spec.Range, npcs, spec.Dialogues, spec.Quests);
    }

    private static void Check(Combatant[] combatants, Dictionary<string, Npc> npcs, Wares wares, Objective objective, string path)
    {
        var targets = objective.Targets;
        if (objective.Count is < 1 or > MaxCount || targets.Count is < 1 or > MaxTargets || targets.Distinct(StringComparer.Ordinal).Count() != targets.Count
            || (objective.Kind != ObjectiveKind.Defeat && targets.Count != 1))
        {
            throw Fail(RpgError.InvalidDefinition, path);
        }

        for (var k = 0; k < targets.Count; k++)
        {
            var known = objective.Kind switch
            {
                ObjectiveKind.Defeat => combatants.Any(c => c.Id == targets[k] && c.Kind == Kind.Creature),
                ObjectiveKind.Collect => wares.Types.ContainsKey(targets[k]),
                _ => npcs.ContainsKey(targets[k]),
            };
            if (!known)
            {
                throw Fail(objective.Kind switch { ObjectiveKind.Defeat => RpgError.UnknownEntity, ObjectiveKind.Collect => RpgError.UnknownItem, _ => RpgError.UnknownNpc },
                    $"{path}/targets/{k}");
            }
        }

        // Falar é uma vez só: contar mais não teria como avançar.
        if (objective.Kind == ObjectiveKind.Interact && objective.Count != 1)
        {
            throw Fail(RpgError.InvalidDefinition, $"{path}/count");
        }
    }

    /// <summary>
    /// Um diálogo: pontos e opções únicos, cada <c>next</c> num ponto do mesmo diálogo, condições e consequências com o que existe.
    /// Aceitar só com quem oferece, entregar só com quem recebe e aprender só com o instrutor da oferta: todo NPC que usa o diálogo
    /// precisa ser esse. As ofertas em si são conferidas depois, por <c>Trainers.Load</c>.
    /// </summary>
    private static void Check(Dialogue dialogue, List<Npc> speakers, Dictionary<string, QuestDefinition> quests, IReadOnlyList<Offer> offers, Wares wares, string path)
    {
        if (dialogue.Nodes.Count is < 1 or > MaxNodes)
        {
            throw Fail(RpgError.InvalidDefinition, $"{path}/nodes");
        }

        var nodes = new HashSet<string>(StringComparer.Ordinal);
        for (var n = 0; n < dialogue.Nodes.Count; n++)
        {
            if (!nodes.Add(dialogue.Nodes[n].Id))
            {
                throw Fail(RpgError.InvalidDefinition, $"{path}/nodes/{n}/id");
            }
        }

        for (var n = 0; n < dialogue.Nodes.Count; n++)
        {
            var (node, at) = (dialogue.Nodes[n], $"{path}/nodes/{n}");
            if (node.Options.Count is < 1 or > MaxOptions || node.Options.Select(o => o.Id).Distinct(StringComparer.Ordinal).Count() != node.Options.Count)
            {
                throw Fail(RpgError.InvalidDefinition, $"{at}/options");
            }

            for (var o = 0; o < node.Options.Count; o++)
            {
                var (option, where) = (node.Options[o], $"{at}/options/{o}");
                if (option.Next is { } next && !nodes.Contains(next))
                {
                    throw Fail(RpgError.InvalidDefinition, $"{where}/next");
                }

                if (option.When.Count > MaxConditions || option.Then.Count > MaxConsequences)
                {
                    throw Fail(RpgError.InvalidDefinition, where);
                }

                for (var c = 0; c < option.When.Count; c++)
                {
                    if (!Valid(option.When[c], quests, wares))
                    {
                        throw Fail(RpgError.InvalidDefinition, $"{where}/when/{c}");
                    }
                }

                for (var c = 0; c < option.Then.Count; c++)
                {
                    var consequence = option.Then[c];
                    string? npc;
                    if (consequence.Kind == ConsequenceKind.Learn) // LOTE052
                    {
                        npc = (offers.FirstOrDefault(o => o.Id == consequence.Subject) ?? throw Fail(RpgError.UnknownOffer, $"{where}/then/{c}/offer")).Npc;
                    }
                    else if (quests.TryGetValue(consequence.Subject, out var quest))
                    {
                        npc = consequence.Kind switch
                        {
                            ConsequenceKind.Accept => quest.Giver,
                            ConsequenceKind.Deliver => quest.Receiver,
                            _ => null,
                        };
                    }
                    else
                    {
                        throw Fail(RpgError.UnknownQuest, $"{where}/then/{c}/quest");
                    }

                    if (npc is not null && speakers.Any(s => s.Id != npc))
                    {
                        throw Fail(RpgError.InvalidDefinition, $"{where}/then/{c}");
                    }
                }

                // Uma mesma missão (ou oferta) não aparece duas vezes nas consequências de uma opção.
                if (option.Then.Select(t => (t.Kind == ConsequenceKind.Learn, t.Subject)).Distinct().Count() != option.Then.Count)
                {
                    throw Fail(RpgError.InvalidDefinition, $"{where}/then");
                }
            }
        }
    }

    /// <summary>Uma condição só com o que existe; vale para as opções de diálogo e para as ofertas dos instrutores.</summary>
    internal static bool Valid(Condition condition, IReadOnlyDictionary<string, QuestDefinition> quests, Wares wares) => condition.Kind switch
    {
        ConditionKind.Level => condition.Amount >= 1,
        ConditionKind.Quest => condition.Quest is { } q && quests.ContainsKey(q) && condition.Statuses is { Count: > 0 } s
            && s.All(Statuses.Contains) && s.Distinct(StringComparer.Ordinal).Count() == s.Count,
        _ => condition.Item is { } item && wares.Types.ContainsKey(item) && condition.Amount is >= 1 and <= MaxCount,
    };

    /// <summary>Quantas unidades do item estão guardadas (fora do equipado).</summary>
    public static int Held(Combatant actor, string item)
    {
        ArgumentNullException.ThrowIfNull(actor);
        var held = 0;
        foreach (var h in actor.Belongings?.Holdings ?? [])
        {
            if (h.Place.Slot is null && h.Instance.Item == item)
            {
                held += h.Instance.Quantity;
            }
        }

        return held;
    }

    /// <summary>O valor de um objetivo agora, até o pedido: o contador guardado ou, na coleta, o que está no inventário.</summary>
    public static int Current(Combatant actor, QuestDefinition quest, QuestEntry entry, int objective)
    {
        ArgumentNullException.ThrowIfNull(quest);
        ArgumentNullException.ThrowIfNull(entry);
        var goal = quest.Objectives[objective];
        return Math.Min(goal.Count, goal.Kind == ObjectiveKind.Collect ? Held(actor, goal.Targets[0]) : entry.Progress[objective]);
    }

    public static bool Complete(Combatant actor, QuestDefinition quest, QuestEntry entry)
    {
        ArgumentNullException.ThrowIfNull(quest);
        for (var i = 0; i < quest.Objectives.Count; i++)
        {
            if (Current(actor, quest, entry, i) < quest.Objectives[i].Count)
            {
                return false;
            }
        }

        return true;
    }

    /// <summary>locked, available, active, ready, pending ou done, para este personagem.</summary>
    public static string StatusOf(Lore lore, Combatant actor, QuestDefinition quest)
    {
        ArgumentNullException.ThrowIfNull(lore);
        ArgumentNullException.ThrowIfNull(actor);
        ArgumentNullException.ThrowIfNull(quest);
        var journal = actor.Journal ?? Journal.Empty;
        if (journal.Find(quest.Id) is not { } entry)
        {
            return actor.Level >= quest.Level && quest.Requires.All(r => journal.Find(r)?.Status == QuestStatus.Done) ? "available" : "locked";
        }

        return entry.Status switch
        {
            QuestStatus.Active => Complete(actor, quest, entry) ? "ready" : "active",
            QuestStatus.Pending => "pending",
            _ => "done",
        };
    }

    public static bool Holds(Lore lore, Combatant actor, Condition condition)
    {
        ArgumentNullException.ThrowIfNull(lore);
        ArgumentNullException.ThrowIfNull(actor);
        ArgumentNullException.ThrowIfNull(condition);
        return condition.Kind switch
        {
            ConditionKind.Level => actor.Level >= condition.Amount,
            ConditionKind.Quest => condition.Statuses!.Contains(StatusOf(lore, actor, lore.QuestById[condition.Quest!])),
            _ => Held(actor, condition.Item!) >= condition.Amount,
        };
    }

    /// <summary>As opções do ponto atual que valem agora para quem conversa; as outras não aparecem.</summary>
    public static IEnumerable<DialogueOption> Offered(Lore lore, Combatant actor, DialogueNode node)
    {
        ArgumentNullException.ThrowIfNull(node);
        return node.Options.Where(o => o.When.All(c => Holds(lore, actor, c)));
    }

    public static DialogueNode NodeOf(Lore lore, Conversation talk)
    {
        ArgumentNullException.ThrowIfNull(lore);
        ArgumentNullException.ThrowIfNull(talk);
        return lore.Dialogues[lore.NpcById[talk.Npc].Spec.Dialogue].Nodes.First(n => n.Id == talk.Node);
    }

    /// <summary>
    /// O sinal sobre o NPC para este personagem: <c>ready</c> (há o que entregar a ele), <c>available</c> (oferece algo), <c>active</c>
    /// (há missão dele em andamento ou pendente) ou vazio.
    /// </summary>
    public static string Marker(Lore lore, Combatant actor, Npc npc)
    {
        ArgumentNullException.ThrowIfNull(lore);
        ArgumentNullException.ThrowIfNull(npc);
        var (ready, available, active) = (false, false, false);
        foreach (var quest in lore.Quests)
        {
            var status = StatusOf(lore, actor, quest);
            ready |= quest.Receiver == npc.Id && status == "ready";
            available |= quest.Giver == npc.Id && status == "available";
            active |= (quest.Receiver == npc.Id || quest.Giver == npc.Id) && status is "active" or "pending";
        }

        return ready ? "ready" : available ? "available" : active ? "active" : "";
    }

    public static bool Near(Lore lore, Body body, Npc npc)
    {
        ArgumentNullException.ThrowIfNull(lore);
        ArgumentNullException.ThrowIfNull(body);
        ArgumentNullException.ThrowIfNull(npc);
        var (dx, dy, dz) = ((Int128)body.X - npc.Spec.X, (Int128)body.Y - npc.Spec.Y, (Int128)body.Z - npc.Z);
        return (dx * dx) + (dy * dy) + (dz * dz) <= (Int128)lore.Range * lore.Range;
    }

    internal static (SpatialState State, IReadOnlyList<RpgEvent> Events) Apply(SpatialRules rules, SpatialState state, int at, LoreCommand command, string path)
    {
        var lore = rules.Lore!;
        var actor = state.Combatants[at];
        if (actor.Kind != Kind.Character || actor.Journal is not { } journal)
        {
            throw Fail(RpgError.InvalidTarget, $"{path}/entity");
        }

        var (tick, events) = (state.Tick + 1, new List<RpgEvent>());
        switch (command)
        {
            case TalkTo talk:
            {
                if (!lore.NpcById.TryGetValue(talk.NpcId, out var npc))
                {
                    throw Fail(RpgError.UnknownNpc, $"{path}/npc");
                }

                if (!Near(lore, state.Bodies[at], npc))
                {
                    throw Fail(RpgError.OutOfRange, $"{path}/npc");
                }

                if (journal.Talk is { } open)
                {
                    events.Add(new TalkEnded(tick, actor.Id, open.Npc, "left"));
                }

                var first = lore.Dialogues[npc.Spec.Dialogue].Nodes[0].Id;
                journal = journal with { Talk = new Conversation(npc.Id, first) };
                events.Add(new Talked(tick, actor.Id, npc.Id, first));
                // Falar com o NPC cumpre os objetivos de interação das missões em andamento.
                journal = Advance(lore, journal, tick, actor.Id, events, goal => goal.Kind == ObjectiveKind.Interact && goal.Targets[0] == npc.Id);
                return (With(state, at, actor with { Journal = journal }), events);
            }

            case ChooseOption choose:
                return Choose(rules, state, at, actor, journal, choose, tick, path, events);
            case LeaveTalk:
            {
                var open = journal.Talk ?? throw Fail(RpgError.NoConversation, path);
                events.Add(new TalkEnded(tick, actor.Id, open.Npc, "left"));
                return (With(state, at, actor with { Journal = journal with { Talk = null } }), events);
            }

            case AbandonQuest abandon:
            {
                var quest = Known(lore, abandon.QuestId, path);
                if (journal.Find(quest.Id) is not { Status: QuestStatus.Active } entry)
                {
                    throw Fail(RpgError.QuestNotActive, $"{path}/quest");
                }

                events.Add(new QuestAbandoned(tick, actor.Id, quest.Id));
                return (With(state, at, actor with { Journal = journal with { Quests = [.. journal.Quests.Where(q => q != entry)] } }), events);
            }

            case ClaimReward claim:
            {
                var quest = Known(lore, claim.QuestId, path);
                var (paid, problem) = ClaimOf(rules, actor, quest, tick, events, path);
                return problem is { } error ? throw Fail(error, $"{path}/quest") : (With(state, at, paid!), events);
            }

            case Learn learn when rules.Training is not null: // LOTE052: só na conversa aberta com o instrutor, e perto dele
            {
                var open = journal.Talk ?? throw Fail(RpgError.NoConversation, path);
                var npc = lore.NpcById[open.Npc];
                return Near(lore, state.Bodies[at], npc)
                    ? (With(state, at, Trainers.Teach(rules, actor, npc, learn.OfferId, tick, events, $"{path}/offer")), events)
                    : throw Fail(RpgError.OutOfRange, path);
            }

            case Trade trade when rules.Commerce is not null: // LOTE053: só na conversa aberta com o mercador, e perto dele
            {
                var open = journal.Talk ?? throw Fail(RpgError.NoConversation, path);
                var npc = lore.NpcById[open.Npc];
                return Near(lore, state.Bodies[at], npc)
                    ? (With(state, at, Merchants.Deal(rules, actor, npc, trade, tick, events, path)), events)
                    : throw Fail(RpgError.OutOfRange, path);
            }

            case CraftItem craft when rules.Crafting is not null: // LOTE060-A: só na conversa aberta com o artesão, e perto dele
            {
                var open = journal.Talk ?? throw Fail(RpgError.NoConversation, path);
                var npc = lore.NpcById[open.Npc];
                return Near(lore, state.Bodies[at], npc)
                    ? (With(state, at, Crafting.Make(rules, actor, npc, craft, tick, events, path)), events)
                    : throw Fail(RpgError.OutOfRange, path);
            }

            default:
                throw new ArgumentException($"unsupported lore command {command.GetType().Name}", nameof(command));
        }
    }

    private static (SpatialState, IReadOnlyList<RpgEvent>) Choose(SpatialRules rules, SpatialState state, int at, Combatant actor, Journal journal, ChooseOption choose,
        long tick, string path, List<RpgEvent> events)
    {
        var lore = rules.Lore!;
        var talk = journal.Talk ?? throw Fail(RpgError.NoConversation, path);
        var npc = lore.NpcById[talk.Npc];
        if (!Near(lore, state.Bodies[at], npc))
        {
            throw Fail(RpgError.OutOfRange, path);
        }

        var node = NodeOf(lore, talk);
        var option = node.Options.FirstOrDefault(o => o.Id == choose.OptionId) ?? throw Fail(RpgError.UnknownOption, $"{path}/option");
        if (!option.When.All(c => Holds(lore, actor, c)))
        {
            throw Fail(RpgError.ConditionNotMet, $"{path}/option");
        }

        events.Add(new Chose(tick, actor.Id, npc.Id, node.Id, option.Id));
        // Cada consequência sobre o resultado da anterior; uma recusa desfaz a escolha inteira (o estado é imutável).
        foreach (var consequence in option.Then)
        {
            if (consequence.Kind == ConsequenceKind.Learn) // LOTE052: a mesma regra do pedido direto
            {
                actor = Trainers.Teach(rules, actor, npc, consequence.Subject, tick, events, $"{path}/option");
                continue;
            }

            var quest = lore.QuestById[consequence.Subject];
            var status = StatusOf(lore, actor, quest);
            switch (consequence.Kind)
            {
                case ConsequenceKind.Accept:
                    if (status != "available" || quest.Giver != npc.Id)
                    {
                        throw Fail(RpgError.QuestUnavailable, $"{path}/option");
                    }

                    actor = actor with { Journal = Put(lore, actor.Journal!, new QuestEntry(quest.Id, QuestStatus.Active, [.. quest.Objectives.Select(_ => 0)])) };
                    events.Add(new QuestAccepted(tick, actor.Id, quest.Id));
                    break;
                case ConsequenceKind.Deliver:
                    if (status is not ("active" or "ready"))
                    {
                        throw Fail(RpgError.QuestNotActive, $"{path}/option");
                    }

                    if (status != "ready" || quest.Receiver != npc.Id)
                    {
                        throw Fail(RpgError.QuestIncomplete, $"{path}/option");
                    }

                    actor = Deliver(rules, actor, quest, npc, tick, events, path);
                    break;
                default:
                    var (paid, problem) = ClaimOf(rules, actor, quest, tick, events, path);
                    actor = problem is { } error ? throw Fail(error, $"{path}/option") : paid!;
                    break;
            }
        }

        var after = actor.Journal!;
        if (option.Next is { } next)
        {
            after = after with { Talk = talk with { Node = next } };
            events.Add(new Talked(tick, actor.Id, npc.Id, next));
        }
        else
        {
            after = after with { Talk = null };
            events.Add(new TalkEnded(tick, actor.Id, npc.Id, "closed"));
        }

        return (With(state, at, actor with { Journal = after }), events);
    }

    /// <summary>
    /// A entrega, uma vez só: recolhe o que os objetivos de coleta pedem e tenta a recompensa. Se não couber, a missão fica entregue
    /// com a recompensa pendente inteira; nada é dado em parte.
    /// </summary>
    private static Combatant Deliver(SpatialRules rules, Combatant actor, QuestDefinition quest, Npc npc, long tick, List<RpgEvent> events, string path)
    {
        var taken = new List<(string Item, int Quantity)>();
        var inventory = actor.Belongings!;
        foreach (var goal in quest.Objectives.Where(g => g.Kind == ObjectiveKind.Collect))
        {
            inventory = Take(inventory, goal.Targets[0], goal.Count);
            taken.Add((goal.Targets[0], goal.Count));
        }

        actor = actor with { Belongings = inventory };
        events.Add(new QuestDelivered(tick, actor.Id, quest.Id, npc.Id, taken));
        var (paid, problem) = Pay(rules, actor, quest, tick, events, path);
        if (paid is not null)
        {
            return paid;
        }

        events.Add(new RewardWithheld(tick, actor.Id, quest.Id, problem == RpgError.GoldLimit ? "limit" : "full"));
        return actor with { Journal = Put(rules.Lore!, actor.Journal!, actor.Journal!.Find(quest.Id)! with { Status = QuestStatus.Pending }) };
    }

    private static (Combatant? Actor, RpgError? Problem) ClaimOf(SpatialRules rules, Combatant actor, QuestDefinition quest, long tick, List<RpgEvent> events, string path) =>
        actor.Journal!.Find(quest.Id) is { Status: QuestStatus.Pending } ? Pay(rules, actor, quest, tick, events, path) : (null, RpgError.NoPendingReward);

    /// <summary>A recompensa inteira, ou o motivo de não caber; quem recebe fica com a missão concluída.</summary>
    private static (Combatant? Actor, RpgError? Problem) Pay(SpatialRules rules, Combatant actor, QuestDefinition quest, long tick, List<RpgEvent> events, string path)
    {
        var reward = quest.Reward;
        if (actor.Gold > Looting.MaxGold - reward.Gold)
        {
            return (null, RpgError.GoldLimit);
        }

        var inventory = actor.Belongings!;
        foreach (var (item, quantity) in reward.Items)
        {
            if (Looting.Fit(rules.Combat.Wares!, inventory, actor.Id, item, quantity) is not { } fitted)
            {
                return (null, RpgError.InventoryFull);
            }

            inventory = fitted;
        }

        var journal = Put(rules.Lore!, actor.Journal!, actor.Journal!.Find(quest.Id)! with { Status = QuestStatus.Done });
        actor = actor with { Gold = actor.Gold + reward.Gold, Belongings = inventory, Journal = journal };
        events.Add(new QuestRewarded(tick, actor.Id, quest.Id, reward.Experience, reward.Gold, reward.Items, actor.Gold));
        return (reward.Experience.Sign > 0 ? Battle.Award(rules.Combat, actor, reward.Experience, tick, path, events) : actor, null);
    }

    /// <summary>Tira <paramref name="count"/> unidades do item, das pilhas guardadas na ordem do inventário; já se sabe que há.</summary>
    internal static Inventory Take(Inventory inventory, string item, int count)
    {
        foreach (var held in inventory.Holdings.Where(h => h.Place.Slot is null && h.Instance.Item == item).ToList())
        {
            if (count == 0)
            {
                break;
            }

            var used = Math.Min(count, held.Instance.Quantity);
            inventory = used == held.Instance.Quantity
                ? inventory.Change([held], [])
                : inventory.Change([held], [held with { Instance = held.Instance with { Quantity = held.Instance.Quantity - used } }]);
            count -= used;
        }

        return count == 0 ? inventory : throw new InvalidOperationException("delivery without the collected items");
    }

    /// <summary>Põe ou troca a entrada, mantendo a ordem do catálogo.</summary>
    private static Journal Put(Lore lore, Journal journal, QuestEntry entry)
    {
        var rest = journal.Quests.Where(q => q.Quest != entry.Quest).Append(entry);
        return journal with { Quests = [.. rest.OrderBy(q => IndexOf(lore, q.Quest))] };
    }

    public static int IndexOf(Lore lore, string quest)
    {
        ArgumentNullException.ThrowIfNull(lore);
        for (var i = 0; i < lore.Quests.Count; i++)
        {
            if (lore.Quests[i].Id == quest)
            {
                return i;
            }
        }

        return -1;
    }

    /// <summary>Soma um aos contadores (até o pedido) das missões em andamento cujos objetivos <paramref name="counts"/> aceita.</summary>
    private static Journal Advance(Lore lore, Journal journal, long tick, string actor, List<RpgEvent> events, Func<Objective, bool> counts)
    {
        foreach (var entry in journal.Quests.Where(q => q.Status == QuestStatus.Active).ToList())
        {
            var quest = lore.QuestById[entry.Quest];
            int[] progress = [.. entry.Progress];
            var changed = false;
            for (var i = 0; i < quest.Objectives.Count; i++)
            {
                var goal = quest.Objectives[i];
                if (goal.Kind != ObjectiveKind.Collect && progress[i] < goal.Count && counts(goal))
                {
                    progress[i]++;
                    changed = true;
                    events.Add(new QuestProgressed(tick, actor, quest.Id, i, progress[i]));
                }
            }

            if (changed)
            {
                journal = Put(lore, journal, entry with { Progress = progress });
            }
        }

        return journal;
    }

    /// <summary>Uma vez para cada derrota em <paramref name="happened"/>: conta para quem derrubou, se for personagem.</summary>
    internal static SpatialState Observe(SpatialRules rules, SpatialState state, IReadOnlyList<RpgEvent> happened, List<RpgEvent> events)
    {
        if (rules.Lore is not { } lore)
        {
            return state;
        }

        foreach (var death in happened.OfType<Defeated>().ToList())
        {
            var killer = Field.Find(state, death.By);
            if (killer < 0 || state.Combatants[killer].Journal is not { } journal)
            {
                continue;
            }

            var after = Advance(lore, journal, death.Tick, death.By, events, goal => goal.Kind == ObjectiveKind.Defeat && goal.Targets.Contains(death.EntityId));
            if (!ReferenceEquals(after, journal))
            {
                state = With(state, killer, state.Combatants[killer] with { Journal = after });
            }
        }

        return state;
    }

    /// <summary>O fim do tick: a conversa de quem se afastou demais ou caiu acaba sozinha.</summary>
    internal static SpatialState Close(SpatialRules rules, SpatialState state, List<RpgEvent> events)
    {
        var lore = rules.Lore!;
        for (var i = 0; i < state.Combatants.Count; i++)
        {
            if (state.Combatants[i].Journal is { Talk: { } talk } journal
                && (!state.Combatants[i].Alive || !Near(lore, state.Bodies[i], lore.NpcById[talk.Npc])))
            {
                events.Add(new TalkEnded(state.Tick, state.Combatants[i].Id, talk.Npc, state.Combatants[i].Alive ? "away" : "defeated"));
                state = With(state, i, state.Combatants[i] with { Journal = journal with { Talk = null } });
            }
        }

        return state;
    }

    private static QuestDefinition Known(Lore lore, string id, string path) =>
        lore.QuestById.TryGetValue(id, out var quest) ? quest : throw Fail(RpgError.UnknownQuest, $"{path}/quest");

    private static SpatialState With(SpatialState state, int at, Combatant actor) => state with { Combatants = Combat.With(state.Combatants, at, actor) };

    private static RpgViolation Fail(RpgError error, string path) => new(error, path);
}
