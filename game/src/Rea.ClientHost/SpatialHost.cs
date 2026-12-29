using System.Text.Json;
using System.Text.Json.Nodes;
using Rea.Contracts;
using Rea.Core.Rpg;
using Rea.Core.Spatial;
using Rea.Persistence;

/// <summary>
/// Protocolo rea.client 0.3.0 (EXPERIMENTAL; LOTE-045-A), para cenários 0.3.0. O Core só avança quando o cliente pede:
/// <c>{"op":"advance","from":T,"ticks":n,"commands":[{"at":k,...}]}</c>, com até 8 ticks. <c>from</c> precisa ser o tick
/// atual, então um pedido repetido ou fora de ordem é recusado sem efeito. O host não tem relógio.
/// </summary>
internal sealed class SpatialHost
{
    /// <summary>
    /// "0.3.0" para cenários planos (LOTE-045-A); "0.4.0" com terreno e física (LOTE-045-B); "0.5.0" com comportamento
    /// (LOTE-046-C); "0.6.0" com ciclo de ataque (LOTE-047-A); "0.7.0" com habilidades (LOTE-047-B); "0.8.0" com itens por instância (LOTE-048-A);
    /// "0.9.0" com recompensas, drops e Ouro (LOTE-048-B); "0.10.0" com a ida até um drop (LOTE-048-B-R1); "0.11.0" com o
    /// chão persistente (LOTE-048-B-R2); "0.12.0" com NPCs, diálogos e missões (LOTE-049-A); "0.13.0" com regeneração e pontos seguros (LOTE-050-A);
    /// "0.14.0" com instrutores (LOTE052); "0.15.0" com mercadores (LOTE053); "0.16.0" com a viagem até um ponto (LOTE055-A);
    /// "0.17.0" com a viagem de longa distância (LOTE058-A); "0.18.0" com a fabricação (LOTE060-A).
    /// </summary>
    public string Version { get; }

    /// <summary>LOTE058-A: pedidos de rota (<c>move-to</c> e <c>resume-travel</c>) que um <c>advance</c> leva ao Core, no 0.17.0.</summary>
    private const int RoutesPerAdvance = 4;

    private readonly byte[] _scenario;
    private readonly JsonNode _definition;
    private readonly string? _saves;
    private readonly Dictionary<string, long> _revisions = new(StringComparer.Ordinal);
    private SpatialSession _session;

    public SpatialHost(ReadOnlyMemory<byte> scenario, string? saves)
    {
        (_scenario, _saves) = (scenario.ToArray(), saves);
        _session = SpatialSession.Start(_scenario);
        _definition = JsonNode.Parse(_session.Definition.Span)!;
        Version = ResultCodecV3.VersionOf(_session.Rules);
    }

    public byte[] Failure(long seq, string code, string path) => Session.Failure(seq, code, path, Version);

    public (byte[] Response, bool Quit) Handle(long seq, byte[] line)
    {
        try
        {
            using var document = JsonDocument.Parse(line, new JsonDocumentOptions { MaxDepth = 4, AllowDuplicateProperties = false });
            var root = document.RootElement;
            if (root.ValueKind != JsonValueKind.Object || !root.TryGetProperty("op", out var op) || op.ValueKind != JsonValueKind.String)
            {
                return (Failure(seq, "INVALID_REQUEST", "/op"), false);
            }

            var name = op.GetString();
            switch (name)
            {
                case "advance":
                    return (Advance(seq, ScenarioCodecV3.ParseAdvance(root, _session.Rules.Physics is not null, _session.Rules.Armory is not null, _session.Rules.Repertoire is not null, _session.Rules.Combat.Wares is not null,
                        _session.Rules.Rewards is not null, _session.Rules.Rewards is { Fetch: true }, _session.Rules.Lore is not null,
                        _session.Rules.Training is not null, _session.Rules.Commerce is not null, _session.Rules.Travel is not null, _session.Rules.Crafting is not null)), false);
                case "save" or "load" or "recover" or "migrate":
                    return (Persist(seq, name, root), false);
            }

            if (root.EnumerateObject().Count() != 1)
            {
                return (Failure(seq, "INVALID_REQUEST", ""), false);
            }

            switch (name)
            {
                case "state":
                    return (Snapshot(seq), false);
                case "restart":
                    _session = SpatialSession.Start(_scenario);
                    return (Snapshot(seq), false);
                case "result":
                    return (Result(seq), false);
                case "quit":
                    return (Snapshot(seq), true);
                default:
                    return (Failure(seq, "INVALID_REQUEST", "/op"), false);
            }
        }
        catch (ContractViolation violation)
        {
            return (Failure(seq, violation.Code, violation.Path), false);
        }
        catch (RpgViolation violation)
        {
            return (Failure(seq, ResultCodecV2.Code(violation.Error), violation.Path), false);
        }
        catch (Exception error) when (error is JsonException or InvalidOperationException)
        {
            return (Failure(seq, ContractViolation.MalformedJson, ""), false);
        }
    }

    /// <summary>
    /// Em cada tick: comandos do jogador, decisões das criaturas, movimento. Um comando recusado pelo Core (longe, cedo,
    /// sem energia) volta em <c>rejected</c> e não impede o resto do lote; um pedido inválido não aplica nada.
    /// </summary>
    /// <remarks>
    /// LOTE058-A: no 0.17.0, cada rota custa uma busca na região. Um personagem leva ao Core um pedido por tick, e um
    /// <c>advance</c>, no máximo <see cref="RoutesPerAdvance"/>; o que passa disso volta com <c>ROUTE_BUDGET</c>, não chega ao
    /// Core e não é gravado. Conta só a ordem dos comandos, sem relógio; cancelar e os demais comandos nunca contam.
    /// </remarks>
    private byte[] Advance(long seq, AdvanceRequest request)
    {
        if (request.From != _session.State.Tick)
        {
            return Failure(seq, "OUT_OF_SYNC", "/from");
        }

        for (var i = 0; i < request.Commands.Count; i++)
        {
            var at = Field.Find(_session.State, request.Commands[i].Command.EntityId);
            if (at >= 0 && _session.State.Combatants[at].Kind != Kind.Character)
            {
                return Failure(seq, "NOT_CONTROLLABLE", $"/commands/{i}/entity");
            }
        }

        var creatures = _session.State.Combatants.Count(c => c.Kind == Kind.Creature);
        _session.RollIfNeeded(request.Ticks, request.Commands.Count + (creatures * CreaturePolicy.MaxCommands * request.Ticks));
        var events = new List<RpgEvent>();
        var rejected = new List<(int Index, string Code)>();
        var next = 0;
        var limited = _session.Rules.Travel is { Extended: true };
        var routes = 0;
        var asked = new HashSet<string>(StringComparer.Ordinal);
        for (var tick = 0; tick < request.Ticks; tick++)
        {
            asked.Clear();
            for (; next < request.Commands.Count && request.Commands[next].Tick == _session.State.Tick; next++)
            {
                var command = request.Commands[next].Command;
                if (limited && command is MoveTo or ResumeTravel)
                {
                    if (routes == RoutesPerAdvance || !asked.Add(command.EntityId))
                    {
                        rejected.Add((next, "ROUTE_BUDGET"));
                        continue;
                    }

                    routes++;
                }

                try
                {
                    events.AddRange(_session.Apply(command));
                }
                catch (RpgViolation violation)
                {
                    rejected.Add((next, ResultCodecV2.Code(violation.Error)));
                }
            }

            // Com comportamento no Core (0.5.0) o host não decide nada; a política sintética fica para os cenários anteriores.
            if (_session.Rules.Autonomy is null)
            {
                CreaturePolicy.Act(_session, command => events.AddRange(_session.Apply(command)));
            }

            events.AddRange(_session.Tick());
        }

        return Snapshot(seq, events, writer =>
        {
            writer.WriteStartArray("rejected");
            foreach (var (index, code) in rejected)
            {
                writer.WriteStartObject();
                writer.WriteNumber("index", index);
                writer.WriteString("code", code);
                writer.WriteEndObject();
            }

            writer.WriteEndArray();
        }, false);
    }

    private byte[] Persist(long seq, string name, JsonElement root)
    {
        var fields = root.EnumerateObject().Count();
        var replace = name == "save" && root.TryGetProperty("replace", out var flag) && flag.ValueKind == JsonValueKind.True;
        if (fields != (replace || name == "migrate" ? 3 : 2))
        {
            return Failure(seq, "INVALID_REQUEST", "");
        }

        if (!Slot(root, "slot", out var slot))
        {
            return Failure(seq, "INVALID_SLOT", "/slot");
        }

        var from = "";
        if (name == "migrate" && (!Slot(root, "from", out from) || from == slot))
        {
            return Failure(seq, "INVALID_SLOT", "/from");
        }

        if (_saves is null)
        {
            return Failure(seq, "SAVES_UNAVAILABLE", "");
        }

        try
        {
            return name switch
            {
                "save" => Save(seq, slot, replace),
                "migrate" => Migrate(seq, from, slot),
                _ => Load(seq, slot, name == "recover"),
            };
        }
        catch (SaveException error)
        {
            return Failure(seq, Session.Code(error.Error), "/slot");
        }
        catch (SaveFormatException)
        {
            return Failure(seq, "SAVE_TOO_LARGE", "");
        }
    }

    private static bool Slot(JsonElement root, string name, out string slot)
    {
        slot = root.TryGetProperty(name, out var field) && field.ValueKind == JsonValueKind.String ? field.GetString()! : "";
        return Session.ValidSlot(slot);
    }

    private byte[] Save(long seq, string slot, bool replace)
    {
        if (!_session.Replay().AsSpan().SequenceEqual(_session.Result()))
        {
            return Failure(seq, "SAVE_REPLAY_MISMATCH", "");
        }

        var revision = SaveStore.Open(_saves!).Save(slot, _session, replace ? null : _revisions.GetValueOrDefault(slot));
        _revisions[slot] = revision;
        return Session.Response(seq, true, writer => Session.Stored(writer, slot, revision, null), Version);
    }

    private byte[] Load(long seq, string slot, bool recover)
    {
        var store = Existing(slot);
        SpatialLoaded loaded;
        try
        {
            loaded = recover ? store.RecoverSpatial(slot) : store.LoadSpatial(slot);
        }
        catch (SaveException error) when (error.Error == SaveError.Incompatible && IsGrid(store, slot))
        {
            return Failure(seq, "SAVE_NEEDS_MIGRATION", "/slot");
        }

        // Ler já reproduziu o segmento pelo Core; falta ser o mesmo cenário.
        if ((_session.Rules.Physics is not null && loaded.Session.Rules.Physics is null)
            || (_session.Rules.Autonomy is not null && loaded.Session.Rules.Autonomy is null)
            || (_session.Rules.Armory is not null && loaded.Session.Rules.Armory is null)
            || (_session.Rules.Repertoire is not null && loaded.Session.Rules.Repertoire is null)
            || (_session.Rules.Combat.Wares is not null && loaded.Session.Rules.Combat.Wares is null)
            || (_session.Rules.Rewards is not null && loaded.Session.Rules.Rewards is null)
            || (_session.Rules.Rewards is { Fetch: true } && loaded.Session.Rules.Rewards is not { Fetch: true }) // LOTE-048-B-R1
            || (_session.Rules.Rewards is { Capacity: > 0 } && loaded.Session.Rules.Rewards is not { Capacity: > 0 }) // LOTE-048-B-R2
            || (_session.Rules.Lore is not null && loaded.Session.Rules.Lore is null) // LOTE-049-A
            || (_session.Rules.Vitality is not null && loaded.Session.Rules.Vitality is null) // LOTE-050-A
            || (_session.Rules.Training is not null && loaded.Session.Rules.Training is null) // LOTE052
            || (_session.Rules.Commerce is not null && loaded.Session.Rules.Commerce is null) // LOTE053
            || (_session.Rules.Travel is not null && loaded.Session.Rules.Travel is null) // LOTE055-A
            || (_session.Rules.Travel is { Extended: true } && loaded.Session.Rules.Travel is not { Extended: true }) // LOTE058-A
            || (_session.Rules.Crafting is not null && loaded.Session.Rules.Crafting is null)) // LOTE060-A
        {
            return Failure(seq, "SAVE_NEEDS_MIGRATION", "/slot");
        }

        if (!JsonNode.DeepEquals(JsonNode.Parse(loaded.Session.Definition.Span), _definition))
        {
            return Failure(seq, "SAVE_OTHER_SCENARIO", "/slot");
        }

        _session = loaded.Session;
        // Revisões estragadas ficam como evidência; a próxima gravação vai por cima da mais nova.
        _revisions[slot] = loaded.Damaged.Append(loaded.Revision).Max();
        // LOTE055-A: restaurar não é retomar; a viagem carregada espera o resume-travel do jogador.
        return Snapshot(seq, _session.HoldTravel(), writer => Session.Stored(writer, slot, loaded.Revision, recover ? loaded.Damaged : null));
    }

    /// <summary>Converte um save da grade em outro slot e passa a jogar a sessão convertida; o original fica como está.</summary>
    private byte[] Migrate(long seq, string from, string slot)
    {
        var store = Existing(from);
        if (_session.Rules.Physics is not null)
        {
            var terrain = _session.Rules.Crafting is not null ? store.MigrateToCrafting(from, slot, _scenario) // LOTE060-A
                : _session.Rules.Travel is { Extended: true } ? store.MigrateToLongTravel(from, slot, _scenario) // LOTE058-A
                : _session.Rules.Travel is not null ? store.MigrateToTravel(from, slot, _scenario)
                : _session.Rules.Commerce is not null ? store.MigrateToMerchant(from, slot, _scenario)
                : _session.Rules.Training is not null ? store.MigrateToTrainer(from, slot, _scenario)
                : _session.Rules.Vitality is not null ? store.MigrateToVitality(from, slot, _scenario)
                : _session.Rules.Lore is not null ? store.MigrateToQuests(from, slot, _scenario)
                : _session.Rules.Rewards is { Capacity: > 0 } ? store.MigrateToWorld(from, slot, _scenario)
                : _session.Rules.Rewards is { Fetch: true } ? store.MigrateToDrops(from, slot, _scenario)
                : _session.Rules.Rewards is not null ? store.MigrateToLoot(from, slot, _scenario)
                : _session.Rules.Combat.Wares is not null ? store.MigrateToItems(from, slot, _scenario)
                : _session.Rules.Repertoire is not null ? store.MigrateToAbilities(from, slot, _scenario)
                : _session.Rules.Armory is not null ? store.MigrateToCombat(from, slot, _scenario)
                : _session.Rules.Autonomy is not null ? store.MigrateToBehaviour(from, slot, _scenario)
                : store.MigrateToTerrain(from, slot, _scenario);
            _session = terrain.Session;
            _revisions[slot] = terrain.Revision;
            // A viagem que veio suspensa da migração se anuncia como a de um save carregado; sem viagem, não há evento.
            return Snapshot(seq, _session.HoldTravel(), writer => Session.Stored(writer, slot, terrain.Revision, null, from), true);
        }

        var converted = SpatialMigration.Convert(store.Load(from).Session.ScenarioDocument);
        if (!JsonNode.DeepEquals(JsonNode.Parse(converted), _definition))
        {
            return Failure(seq, "SAVE_OTHER_SCENARIO", "/from");
        }

        var migrated = store.Migrate(from, slot);
        _session = migrated.Session;
        _revisions[slot] = migrated.Revision;
        return Snapshot(seq, [], writer => Session.Stored(writer, slot, migrated.Revision, null, from), true);
    }

    private static bool IsGrid(SaveStore store, string slot)
    {
        try
        {
            store.Load(slot);
            return true;
        }
        catch (SaveException)
        {
            return false;
        }
    }

    /// <summary>Ler não cria arquivo.</summary>
    private SaveStore Existing(string slot) =>
        File.Exists(_saves) ? SaveStore.Open(_saves) : throw new SaveException(SaveError.NotFound, slot);

    private byte[] Snapshot(long seq, IReadOnlyList<RpgEvent>? events = null, Action<Utf8JsonWriter>? extra = null, bool full = true) => Session.Response(seq, true, writer =>
    {
        extra?.Invoke(writer);
        var (rules, state) = (_session.Rules, _session.State);
        writer.WriteStartObject("state");
        writer.WriteNumber("tick", state.Tick);
        writer.WriteNumber("segment", _session.Segment);
        writer.WriteStartObject("world");
        writer.WriteNumber("width", rules.Combat.World.Width);
        writer.WriteNumber("height", rules.Combat.World.Height);
        writer.WriteEndObject();
        writer.WriteStartObject("simulation");
        writer.WriteNumber("tickRate", Motion.TickRate);
        writer.WriteNumber("unit", Motion.Unit);
        writer.WriteNumber("recovery", rules.Settings.Recovery);
        writer.WriteNumber("reach", rules.Settings.Reach);
        writer.WriteEndObject();
        if (full && rules.Physics is not null)
        {
            // A mesma geometria do cenário, para a tela desenhar e prever com o que o Core usa.
            writer.WritePropertyName("terrain");
            writer.WriteRawValue(_definition["terrain"]!.ToJsonString());
            writer.WritePropertyName("physics");
            writer.WriteRawValue(_definition["physics"]!.ToJsonString());
        }

        if (full && rules.Armory is not null)
        {
            // O catálogo de ataques, para a tela escolher a pose e a duração; quem decide o golpe é o Core.
            writer.WritePropertyName("attacks");
            writer.WriteRawValue(_definition["attacks"]!.ToJsonString());
        }

        if (full && rules.Repertoire is not null)
        {
            // O catálogo de habilidades, para a barra e os efeitos visuais; quem decide o uso é o Core.
            writer.WritePropertyName("abilities");
            writer.WriteRawValue(_definition["abilities"]!["entries"]!.ToJsonString());
        }

        if (full && rules.Combat.Wares is not null)
        {
            // Lugares de equipamento e definições, para o painel; quem decide cada operação é o Core.
            writer.WritePropertyName("items");
            writer.WriteRawValue(_definition["items"]!.ToJsonString());
        }

        if (full && rules.Rewards is { } rewards)
        {
            // Alcance e duração, para a tela; as tabelas e o sorteio são só do Core.
            writer.WriteStartObject("loot");
            writer.WriteNumber("lifetime", rewards.Lifetime);
            writer.WriteNumber("range", rewards.Range);
            writer.WriteEndObject();
        }

        writer.WriteStartArray("entities");
        for (var i = 0; i < state.Combatants.Count; i++)
        {
            var (body, index) = (state.Bodies[i], i);
            Session.Entity(writer, rules.Combat, state.Combatants[i], w =>
            {
                ResultCodecV3.Place(w, body, rules.Physics is not null);
                ResultCodecV3.Mind(w, rules, state, index);
                ResultCodecV3.Fighter(w, rules, state, index);
                ResultCodecV3.Gifts(w, state, index);
                ResultCodecV3.Purse(w, rules, state, index);
                ResultCodecV3.Vitals(w, rules, state, index); // LOTE-050-A
                if (rules.Armory is { } armory)
                {
                    w.WriteStartArray("attacks");
                    foreach (var attack in armory.Known[index])
                    {
                        w.WriteStringValue(attack);
                    }

                    w.WriteEndArray();
                }
            });
        }

        writer.WriteEndArray();
        if (rules.Rewards is { Capacity: > 0 } persistent)
        {
            // LOTE-048-B-R2: o Core e o save guardam o chão inteiro; a tela recebe só o que pode desenhar, e os totais.
            ResultCodecV3.Drops(writer, rules, state with { Drops = Nearby(state) });
            writer.WriteStartObject("ground");
            writer.WriteNumber("total", state.Drops!.Count);
            writer.WriteNumber("capacity", persistent.Capacity);
            writer.WriteNumber("held", Looting.Held(rules, state));
            writer.WriteEndObject();
        }
        else
        {
            ResultCodecV3.Drops(writer, rules, state);
        }

        if (rules.Lore is { } lore)
        {
            Lore(writer, lore, state, full);
        }

        if (rules.Vitality is { } vitality)
        {
            Vitality(writer, vitality, full);
        }

        if (rules.Training is { } training)
        {
            Trainer(writer, rules.Lore!, training, state);
        }

        if (rules.Commerce is { } commerce)
        {
            Merchant(writer, rules, commerce, state);
        }

        if (rules.Crafting is { } workshop)
        {
            Workshop(writer, rules, workshop, state);
        }

        writer.WriteEndObject();
        writer.WriteStartArray("events");
        foreach (var e in events ?? [])
        {
            Session.Event(writer, e);
        }

        writer.WriteEndArray();
    }, Version);

    /// <summary>
    /// LOTE-050-A: as taxas, para a tela mostrar a espera e o retorno, e (no estado completo) os pontos seguros, para desenhá-los.
    /// Quando e onde alguém volta é só do Core.
    /// </summary>
    private static void Vitality(Utf8JsonWriter writer, Vitality vitality, bool full)
    {
        writer.WriteStartObject("vitality");
        writer.WriteNumber("interval", vitality.Regeneration.Interval);
        writer.WriteNumber("life", vitality.Regeneration.Life);
        writer.WriteNumber("energy", vitality.Regeneration.Energy);
        writer.WriteNumber("delay", vitality.Revival.Delay);
        writer.WriteNumber("returnLife", vitality.Revival.Life);
        if (full)
        {
            writer.WriteStartArray("havens");
            foreach (var (spec, z) in vitality.Havens)
            {
                writer.WriteStartObject();
                writer.WriteString("id", spec.Id);
                writer.WriteString("name", spec.Name);
                writer.WriteNumber("x", spec.X);
                writer.WriteNumber("y", spec.Y);
                writer.WriteNumber("z", z);
                writer.WriteNumber("heading", spec.Heading);
                writer.WriteEndObject();
            }

            writer.WriteEndArray();
        }

        writer.WriteEndObject();
    }

    /// <summary>
    /// LOTE-049-A: o que a tela desenha dos NPCs, da conversa e das missões, do ponto de vista do primeiro personagem. Os estados,
    /// os sinais, as opções que valem e os contadores vêm do Core; a tela não decide nada disso.
    /// </summary>
    private static void Lore(Utf8JsonWriter writer, Lore lore, SpatialState state, bool full)
    {
        var at = Viewer(state);
        var actor = state.Combatants[at];
        writer.WriteStartObject("lore");
        writer.WriteNumber("range", lore.Range);
        if (full)
        {
            writer.WriteStartArray("npcs");
            foreach (var npc in lore.Npcs)
            {
                writer.WriteStartObject();
                writer.WriteString("id", npc.Id);
                writer.WriteString("name", npc.Spec.Name);
                writer.WriteStartArray("roles");
                foreach (var role in npc.Spec.Roles)
                {
                    writer.WriteStringValue(role.ToString().ToLowerInvariant());
                }

                writer.WriteEndArray();
                writer.WriteNumber("x", npc.Spec.X);
                writer.WriteNumber("y", npc.Spec.Y);
                writer.WriteNumber("z", npc.Z);
                writer.WriteNumber("heading", npc.Spec.Heading);
                writer.WriteString("visual", npc.Spec.Visual);
                writer.WriteEndObject();
            }

            writer.WriteEndArray();
        }

        writer.WriteString("viewer", actor.Id);
        writer.WriteStartObject("markers");
        foreach (var npc in lore.Npcs)
        {
            writer.WriteStartObject(npc.Id);
            writer.WriteString("marker", Quests.Marker(lore, actor, npc));
            writer.WriteBoolean("near", actor.Alive && Quests.Near(lore, state.Bodies[at], npc));
            writer.WriteEndObject();
        }

        writer.WriteEndObject();
        if (actor.Journal?.Talk is { } talk)
        {
            var node = Quests.NodeOf(lore, talk);
            writer.WriteStartObject("talk");
            writer.WriteString("npc", talk.Npc);
            writer.WriteString("name", lore.NpcById[talk.Npc].Spec.Name);
            writer.WriteString("node", node.Id);
            writer.WriteString("text", node.Text);
            writer.WriteStartArray("options");
            foreach (var option in Quests.Offered(lore, actor, node))
            {
                writer.WriteStartObject();
                writer.WriteString("id", option.Id);
                writer.WriteString("text", option.Text);
                writer.WriteBoolean("ends", option.Next is null);
                writer.WriteEndObject();
            }

            writer.WriteEndArray();
            writer.WriteEndObject();
        }
        else
        {
            writer.WriteNull("talk");
        }

        // O registro: tudo o que não está bloqueado, na ordem do catálogo.
        writer.WriteStartArray("quests");
        foreach (var quest in lore.Quests)
        {
            var status = Quests.StatusOf(lore, actor, quest);
            if (status == "locked")
            {
                continue;
            }

            var entry = actor.Journal?.Find(quest.Id);
            writer.WriteStartObject();
            writer.WriteString("id", quest.Id);
            writer.WriteString("name", quest.Name);
            writer.WriteString("summary", quest.Summary);
            writer.WriteString("status", status);
            writer.WriteString("giver", lore.NpcById[quest.Giver].Spec.Name);
            writer.WriteString("receiver", lore.NpcById[quest.Receiver].Spec.Name);
            writer.WriteStartArray("objectives");
            for (var k = 0; k < quest.Objectives.Count; k++)
            {
                var goal = quest.Objectives[k];
                writer.WriteStartObject();
                writer.WriteString("kind", goal.Kind.ToString().ToLowerInvariant());
                writer.WriteString("text", goal.Text);
                writer.WriteNumber("current", entry is null ? 0 : status is "pending" or "done" ? goal.Count : Quests.Current(actor, quest, entry, k));
                writer.WriteNumber("count", goal.Count);
                writer.WriteEndObject();
            }

            writer.WriteEndArray();
            writer.WriteStartObject("reward");
            writer.WriteString("experience", quest.Reward.Experience.ToString(System.Globalization.CultureInfo.InvariantCulture));
            writer.WriteNumber("gold", quest.Reward.Gold);
            writer.WriteStartArray("items");
            foreach (var (item, quantity) in quest.Reward.Items)
            {
                writer.WriteStartObject();
                writer.WriteString("item", item);
                writer.WriteNumber("quantity", quantity);
                writer.WriteEndObject();
            }

            writer.WriteEndArray();
            writer.WriteEndObject();
            writer.WriteEndObject();
        }

        writer.WriteEndArray();
        writer.WriteEndObject();
    }

    /// <summary>
    /// LOTE052: as ofertas dos instrutores, do ponto de vista do primeiro personagem. <c>refusal</c> é o código com que o Core
    /// recusaria aprendê-la agora (vazio se nada impede), pela mesma conferência do pedido; a conversa e a distância ficam para ele.
    /// </summary>
    private static void Trainer(Utf8JsonWriter writer, Lore lore, Training training, SpatialState state)
    {
        var actor = state.Combatants[Viewer(state)];
        writer.WriteStartObject("trainer");
        writer.WriteNumber("limit", Abilities.MaxLearned);
        writer.WriteStartArray("offers");
        foreach (var offer in training.Offers)
        {
            writer.WriteStartObject();
            writer.WriteString("id", offer.Id);
            writer.WriteString("npc", offer.Npc);
            writer.WriteString("ability", offer.Ability);
            writer.WriteNumber("level", offer.When.Where(c => c.Kind == ConditionKind.Level).Select(c => c.Amount).DefaultIfEmpty(1).Max());
            writer.WriteNumber("gold", offer.Gold);
            writer.WriteStartArray("items");
            foreach (var (item, quantity) in offer.Items)
            {
                writer.WriteStartObject();
                writer.WriteString("item", item);
                writer.WriteNumber("quantity", quantity);
                writer.WriteNumber("held", Quests.Held(actor, item));
                writer.WriteEndObject();
            }

            writer.WriteEndArray();
            writer.WriteString("refusal", Trainers.Refusal(lore, actor, offer) is { } error ? ResultCodecV2.Code(error) : "");
            writer.WriteEndObject();
        }

        writer.WriteEndArray();
        writer.WriteEndObject();
    }

    /// <summary>
    /// LOTE053: o comércio do ponto de vista do primeiro personagem. <c>next</c>: o número do próximo pedido; <c>offers</c>: o que cada
    /// mercador vende; <c>counter</c>: com a conversa aberta com um mercador, tudo o que o personagem tem, com o preço dele. Em cada linha,
    /// <c>most</c> é o máximo de uma vez agora e <c>refusal</c> o código com que o Core recusaria uma unidade (vazio se nada impede),
    /// pelas mesmas conferências do pedido.
    /// </summary>
    private static void Merchant(Utf8JsonWriter writer, SpatialRules rules, Commerce commerce, SpatialState state)
    {
        var (actor, wares, lore) = (state.Combatants[Viewer(state)], rules.Combat.Wares!, rules.Lore!);
        writer.WriteStartObject("merchant");
        writer.WriteNumber("next", (actor.Journal?.Trades ?? 0) + 1);
        writer.WriteNumber("limit", Merchants.MaxQuantity);
        writer.WriteStartArray("offers");
        foreach (var offer in commerce.Offers.Where(o => o.Buy is not null))
        {
            writer.WriteStartObject();
            writer.WriteString("id", offer.Id);
            writer.WriteString("npc", offer.Npc);
            writer.WriteString("item", offer.Item);
            writer.WriteNumber("price", offer.Buy!.Value);
            writer.WriteNumber("most", Merchants.MostToBuy(wares, actor, offer));
            writer.WriteString("refusal", Merchants.RefusalToBuy(wares, actor, offer, 1) is { } error ? ResultCodecV2.Code(error) : "");
            writer.WriteEndObject();
        }

        writer.WriteEndArray();
        if (actor.Journal?.Talk is { } talk && lore.NpcById[talk.Npc].Spec.Roles.Contains(NpcRole.Merchant))
        {
            writer.WriteStartObject("counter");
            writer.WriteString("npc", talk.Npc);
            writer.WriteStartArray("items");
            foreach (var held in actor.Belongings!.Holdings)
            {
                writer.WriteStartObject();
                writer.WriteString("uid", held.Instance.Uid);
                writer.WriteString("item", held.Instance.Item);
                writer.WriteNumber("quantity", held.Instance.Quantity);
                writer.WriteNumber("price", commerce.PriceTo(talk.Npc, held.Instance.Item) ?? 0);
                writer.WriteNumber("most", Merchants.MostToSell(commerce, lore, actor, talk.Npc, held));
                writer.WriteString("refusal", Merchants.RefusalToSell(commerce, lore, actor, talk.Npc, held, 1) is { } error ? ResultCodecV2.Code(error) : "");
                writer.WriteEndObject();
            }

            writer.WriteEndArray();
            writer.WriteEndObject();
        }
        else
        {
            writer.WriteNull("counter");
        }

        writer.WriteEndObject();
    }

    /// <summary>
    /// LOTE060-A: as receitas, do ponto de vista do primeiro personagem. <c>next</c>: o número do próximo pedido. Em cada ingrediente,
    /// <c>held</c> é o que está guardado e <c>reserved</c>, o que as missões em andamento vão recolher; <c>refusal</c> é o código com
    /// que o Core recusaria fabricar agora (vazio se nada impede), pela mesma conferência do pedido; a conversa e a distância ficam
    /// para ele. É dado do protocolo: a tela da oficina não faz parte deste lote.
    /// </summary>
    private static void Workshop(Utf8JsonWriter writer, SpatialRules rules, Workshop workshop, SpatialState state)
    {
        var (actor, wares, lore) = (state.Combatants[Viewer(state)], rules.Combat.Wares!, rules.Lore!);
        writer.WriteStartObject("crafting");
        writer.WriteNumber("next", (actor.Journal?.Crafts ?? 0) + 1);
        writer.WriteStartArray("recipes");
        foreach (var recipe in workshop.Recipes)
        {
            writer.WriteStartObject();
            writer.WriteString("id", recipe.Id);
            writer.WriteString("npc", recipe.Npc);
            writer.WriteStartArray("inputs");
            foreach (var (item, quantity) in recipe.Inputs)
            {
                writer.WriteStartObject();
                writer.WriteString("item", item);
                writer.WriteNumber("quantity", quantity);
                writer.WriteNumber("held", Quests.Held(actor, item));
                writer.WriteNumber("reserved", Merchants.Reserved(lore, actor, item));
                writer.WriteEndObject();
            }

            writer.WriteEndArray();
            writer.WriteStartObject("output");
            writer.WriteString("item", recipe.Output.Item);
            writer.WriteNumber("quantity", recipe.Output.Quantity);
            writer.WriteEndObject();
            writer.WriteString("refusal", Crafting.Refusal(wares, lore, actor, recipe) is { } error ? ResultCodecV2.Code(error) : "");
            writer.WriteEndObject();
        }

        writer.WriteEndArray();
        writer.WriteEndObject();
    }

    /// <summary>O primeiro personagem: o da tela.</summary>
    private static int Viewer(SpatialState state)
    {
        var at = 0;
        while (at < state.Combatants.Count - 1 && state.Combatants[at].Kind != Kind.Character)
        {
            at++;
        }

        return at;
    }

    /// <summary>LOTE-048-B-R2: quantos drops vão para a tela e até onde (só a visão; a coleta vale para o chão todo).</summary>
    private const int Shown = 128;
    private const long Sight = 40 * Motion.Unit;

    /// <summary>
    /// Os drops mais próximos do primeiro personagem, mais o que alguém vai buscar, do mais antigo ao mais novo. Só escolhe o
    /// que mostrar: não muda o estado.
    /// </summary>
    private static List<Drop> Nearby(SpatialState state)
    {
        var at = 0;
        while (at < state.Combatants.Count - 1 && state.Combatants[at].Kind != Kind.Character)
        {
            at++;
        }

        var body = state.Bodies[at];
        var close = new List<(long Distance, Drop Drop)>();
        foreach (var drop in state.Drops!)
        {
            var (dx, dy) = (drop.X - body.X, drop.Y - body.Y);
            if (Math.Abs(dx) <= Sight && Math.Abs(dy) <= Sight && ((dx * dx) + (dy * dy)) is var distance && distance <= Sight * Sight)
            {
                close.Add((distance, drop));
            }
        }

        close.Sort((a, b) => a.Distance != b.Distance ? a.Distance.CompareTo(b.Distance) : a.Drop.Number.CompareTo(b.Drop.Number));
        var shown = close.Take(Shown).Select(c => c.Drop).ToList();
        foreach (var fetch in state.Fighters?.Select(f => f.Fetch).OfType<Fetch>() ?? [])
        {
            if (shown.All(d => d.Number != fetch.Drop) && state.Drops!.FirstOrDefault(d => d.Number == fetch.Drop) is { } wanted)
            {
                shown.Add(wanted);
            }
        }

        shown.Sort((a, b) => a.Number.CompareTo(b.Number));
        return shown;
    }

    /// <summary>Comandos do segmento atual e o rea.result 0.3.0 do estado.</summary>
    private byte[] Result(long seq) => Session.Response(seq, true, writer =>
    {
        writer.WriteNumber("segment", _session.Segment);
        writer.WriteStartArray("commands");
        foreach (var command in _session.Commands)
        {
            ScenarioCodecV3.WriteCommand(writer, command);
        }

        writer.WriteEndArray();
        writer.WritePropertyName("result");
        writer.WriteRawValue(_session.Result());
    }, Version);
}
