using System.Numerics;
using System.Text;
using System.Text.Json;
using System.Text.Json.Nodes;
using Rea.Contracts;
using Rea.Core.Rpg;
using Rea.Persistence;
using Saved = Rea.Contracts.Session;

// Uso: Rea.ClientHost <cenario.json> [<saves.db>]. Um cenário 0.3.0 usa o protocolo rea.client 0.3.0
// (SpatialHost.cs, LOTE-045-A); um 0.2.0, o de sempre: protocolo rea.client 0.2.0 (EXPERIMENTAL): uma
// requisição JSON por linha na entrada, uma resposta JSON por linha na saída. Só o Core aplica regras;
// aqui há apenas transporte, a apresentação do estado, a política sintética das criaturas e, com
// <saves.db>, salvar e carregar pela persistência B3 (o cliente nunca abre o SQLite).
// REA_CLIENT_FAULT=<tipo>@<seq>[:<ms>] simula falhas do host para os testes do cliente (LOTE-041-R4);
// latency@<seq>:<ms> atrasa todas as respostas a partir de <seq> (LOTE-045-A).
if (args.Length is < 1 or > 2 || !Fault.TryParse(Environment.GetEnvironmentVariable("REA_CLIENT_FAULT"), out var fault))
{
    Console.Error.WriteLine("usage: Rea.ClientHost <scenario.json> [<saves.db>]");
    return 64;
}

using var output = Console.OpenStandardOutput();
using var input = Console.OpenStandardInput();
Func<long, byte[], (byte[] Response, bool Quit)> handle;
var version = Session.Version;
try
{
    using var file = File.OpenRead(args[0]);
    var buffer = new byte[ScenarioCodecV3.MaxBytes + 1];
    var length = file.ReadAtLeast(buffer, buffer.Length, throwOnEndOfStream: false);
    var document = buffer.AsMemory(0, length);
    var saves = args.Length == 2 ? Path.GetFullPath(args[1]) : null;
    if (ScenarioCodecV3.Declares(document))
    {
        var spatial = new SpatialHost(document, saves);
        version = spatial.Version;
        handle = spatial.Handle;
    }
    else
    {
        handle = new Session(ScenarioCodecV2.Parse(document), document, saves).Handle;
    }
}
catch (Exception error) when (error is IOException or UnauthorizedAccessException)
{
    Console.Error.WriteLine($"cannot read input: {error.GetType().Name}");
    return 66;
}
catch (ContractViolation violation)
{
    Send(Session.Failure(0, violation.Code, violation.Path, version));
    return 2;
}
catch (RpgViolation violation)
{
    Send(Session.Failure(0, ResultCodecV2.Code(violation.Error), violation.Path, version));
    return 2;
}

var reader = new LineReader(input, 4096);
for (long seq = 1; reader.Next(out var line, out var tooLong); seq++)
{
    var (response, quit) = tooLong ? (Session.Failure(seq, ContractViolation.TooLarge, "", version), false) : handle(seq, line);
    if (fault is { Kind: "latency" } slow && seq >= slow.At)
    {
        Thread.Sleep(slow.Milliseconds);
    }
    else if (fault is { } injected && injected.At == seq)
    {
        // A requisição já foi processada: para o cliente, o resultado é incerto.
        switch (injected.Kind)
        {
            case "delay":
                Thread.Sleep(injected.Milliseconds);
                break;
            case "hang":
                Thread.Sleep(Timeout.Infinite);
                break;
            case "exit":
                return 3;
            case "partial":
                output.Write(response.AsSpan(0, response.Length / 2));
                output.Flush();
                return 3;
            case "garbage":
                response = "not a protocol line"u8.ToArray();
                break;
            case "exit-after":
                Send(response);
                return 3;
        }
    }

    Send(response);
    if (quit)
    {
        break;
    }
}

return 0;

void Send(byte[] response)
{
    output.Write(response);
    output.WriteByte((byte)'\n');
    output.Flush();
}

/// <summary>Falha simulada do host, só para testes: <c>delay|latency|hang|exit|partial|garbage|exit-after@seq[:ms]</c>.</summary>
internal sealed record Fault(string Kind, long At, int Milliseconds)
{
    private static readonly string[] Kinds = ["delay", "latency", "hang", "exit", "partial", "garbage", "exit-after"];

    public static bool TryParse(string? text, out Fault? fault)
    {
        fault = null;
        if (string.IsNullOrEmpty(text))
        {
            return true;
        }

        var at = text.IndexOf('@');
        if (at < 1 || !Kinds.Contains(text[..at]))
        {
            return false;
        }

        var rest = text[(at + 1)..].Split(':');
        var style = System.Globalization.NumberStyles.None;
        var culture = System.Globalization.CultureInfo.InvariantCulture;
        if (rest.Length > 2 || !long.TryParse(rest[0], style, culture, out var seq) || seq < 1)
        {
            return false;
        }

        var ms = 0;
        if (rest.Length == 2 && !int.TryParse(rest[1], style, culture, out ms))
        {
            return false;
        }

        fault = new Fault(text[..at], seq, ms);
        return true;
    }
}

/// <summary>Linhas com teto: o excesso é descartado sem entrar na memória.</summary>
internal sealed class LineReader(Stream stream, int limit)
{
    private readonly BufferedStream _stream = new(stream);

    public bool Next(out byte[] line, out bool tooLong)
    {
        var bytes = new List<byte>(256);
        tooLong = false;
        int next;
        while ((next = _stream.ReadByte()) >= 0 && next != '\n')
        {
            if (bytes.Count < limit)
            {
                bytes.Add((byte)next);
            }
            else
            {
                tooLong = true;
            }
        }

        line = [.. bytes];
        return next >= 0 || bytes.Count > 0;
    }
}

internal sealed class Session
{
    private const string Protocol = "rea.client";
    public const string Version = "0.2.0";

    private readonly RpgScenario _scenario;
    private readonly string _base;
    private readonly string? _saves;
    private readonly Dictionary<string, long> _revisions = new(StringComparer.Ordinal);
    private readonly List<RpgCommand> _log = [];
    private readonly List<RpgEvent> _history = [];
    private Rules _rules = null!;
    private BattleState _state = null!;

    public Session(RpgScenario scenario, ReadOnlyMemory<byte> document, string? saves)
    {
        if (scenario.Commands.Count != 0)
        {
            throw new ContractViolation("SCENARIO_HAS_COMMANDS", "/commands");
        }

        _scenario = scenario;
        _base = Base(document);
        _saves = saves;
        Restart();
    }

    public static byte[] Failure(long seq, string code, string path, string version = Version) =>
        Response(seq, false, writer => Error(writer, code, path), version);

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
            var fields = root.EnumerateObject().Count();
            if (name == "command" && fields == 2 && root.TryGetProperty("command", out var command))
            {
                return (Play(seq, ScenarioCodecV2.ParseCommand(command)), false);
            }

            if (name is "save" or "load" or "recover")
            {
                return (Persist(seq, name, root, fields), false);
            }

            if (fields != 1)
            {
                return (Failure(seq, "INVALID_REQUEST", ""), false);
            }

            switch (name)
            {
                case "state":
                    return (Snapshot(seq, []), false);
                case "restart":
                    Restart();
                    return (Snapshot(seq, []), false);
                case "result":
                    return (Result(seq), false);
                case "quit":
                    return (Snapshot(seq, []), true);
                default:
                    return (Failure(seq, "INVALID_REQUEST", "/op"), false);
            }
        }
        catch (ContractViolation violation)
        {
            return (Failure(seq, violation.Code, violation.Path), false);
        }
        catch (Exception error) when (error is JsonException or InvalidOperationException)
        {
            return (Failure(seq, ContractViolation.MalformedJson, ""), false);
        }
    }

    /// <summary>
    /// P05 (LOTE-041-R4): salvar, carregar e recuperar pela persistência B3. Uma falha nunca muda a sessão
    /// nem substitui uma revisão gravada: a gravação exige a última revisão que esta sessão conhece
    /// (nenhuma = slot novo) ou <c>"replace": true</c>, pedido explícito do jogador.
    /// </summary>
    private byte[] Persist(long seq, string name, JsonElement root, int fields)
    {
        var replace = false;
        if (name == "save" && root.TryGetProperty("replace", out var flag))
        {
            if (flag.ValueKind != JsonValueKind.True)
            {
                return Failure(seq, "INVALID_REQUEST", "/replace");
            }

            replace = true;
        }

        if (fields != (replace ? 3 : 2) || !root.TryGetProperty("slot", out var field) || field.ValueKind != JsonValueKind.String)
        {
            return Failure(seq, "INVALID_REQUEST", "/slot");
        }

        var slot = field.GetString()!;
        if (!ValidSlot(slot))
        {
            return Failure(seq, "INVALID_SLOT", "/slot");
        }

        if (_saves is null)
        {
            return Failure(seq, "SAVES_UNAVAILABLE", "");
        }

        try
        {
            return name == "save" ? Save(seq, slot, replace) : Load(seq, slot, name == "recover");
        }
        catch (SaveException error)
        {
            return Failure(seq, Code(error.Error), "/slot");
        }
        catch (SaveFormatException)
        {
            return Failure(seq, "SAVE_TOO_LARGE", "");
        }
    }

    private byte[] Save(long seq, string slot, bool replace)
    {
        // Grava-se a reprodução, pelo Core, dos comandos aceitos: ela precisa dar exatamente esta sessão.
        var replay = Saved.Start(Encoding.UTF8.GetBytes(Document())).Advance();
        if (!replay.Result().AsSpan().SequenceEqual(ResultCodecV2.Ok(_rules, _state, _history)))
        {
            return Failure(seq, "SAVE_REPLAY_MISMATCH", "");
        }

        var store = SaveStore.Open(_saves!);
        var revision = store.Save(slot, replay, replace ? null : _revisions.GetValueOrDefault(slot));
        _revisions[slot] = revision;
        return Response(seq, true, writer => Stored(writer, slot, revision, null));
    }

    private byte[] Load(long seq, string slot, bool recover)
    {
        // Carregar não cria arquivo.
        if (!File.Exists(_saves))
        {
            throw new SaveException(SaveError.NotFound, slot);
        }

        var store = SaveStore.Open(_saves);
        Saved saved;
        long revision;
        IReadOnlyList<long> damaged = [];
        if (recover)
        {
            var recovered = store.Recover(slot);
            (saved, revision, damaged) = (recovered.Session, recovered.Revision, recovered.Damaged);
        }
        else
        {
            var loaded = store.Load(slot);
            (saved, revision) = (loaded.Session, loaded.Revision);
        }

        // Só se adota um save desta sessão interativa: mesmo cenário, sem comandos por executar.
        if (saved.Remaining != 0)
        {
            return Failure(seq, "SAVE_PENDING_COMMANDS", "/slot");
        }

        if (Base(saved.ScenarioDocument) != _base)
        {
            return Failure(seq, "SAVE_OTHER_SCENARIO", "/slot");
        }

        // Autoridade do Core: os comandos gravados, reproduzidos, precisam dar o estado gravado.
        var replay = Saved.Start(saved.ScenarioDocument).Advance();
        if (!replay.Result().AsSpan().SequenceEqual(saved.Result()))
        {
            return Failure(seq, "SAVE_REPLAY_MISMATCH", "/slot");
        }

        (_rules, _state) = (replay.Rules, replay.State);
        _log.Clear();
        _log.AddRange(replay.Scenario.Commands);
        _history.Clear();
        _history.AddRange(replay.Events);
        // Revisões estragadas ficam como evidência; a próxima gravação vai por cima da mais nova.
        _revisions[slot] = damaged.Append(revision).Max();
        return Snapshot(seq, [], writer => Stored(writer, slot, revision, recover ? damaged : null));
    }

    /// <summary>O cenário sem os comandos, em forma compacta, para comparar sessões.</summary>
    private static string Base(ReadOnlyMemory<byte> document)
    {
        var node = JsonNode.Parse(document.Span)!.AsObject();
        node.Remove("commands");
        return node.ToJsonString();
    }

    /// <summary>O cenário 0.2.0 desta sessão: o original com os comandos aceitos.</summary>
    private string Document()
    {
        using var stream = new MemoryStream();
        using (var writer = new Utf8JsonWriter(stream))
        {
            writer.WriteStartArray();
            foreach (var command in _log)
            {
                Command(writer, command);
            }

            writer.WriteEndArray();
        }

        var node = JsonNode.Parse(_base)!.AsObject();
        node["commands"] = JsonNode.Parse(stream.ToArray());
        return node.ToJsonString();
    }

    internal static void Stored(Utf8JsonWriter writer, string slot, long revision, IReadOnlyList<long>? damaged, string? migratedFrom = null)
    {
        writer.WriteStartObject("save");
        writer.WriteString("slot", slot);
        writer.WriteNumber("revision", revision);
        if (damaged is not null)
        {
            writer.WriteStartArray("damaged");
            foreach (var item in damaged)
            {
                writer.WriteNumberValue(item);
            }

            writer.WriteEndArray();
        }

        if (migratedFrom is not null)
        {
            writer.WriteString("migratedFrom", migratedFrom);
        }

        writer.WriteEndObject();
    }

    internal static string Code(SaveError error) => error switch
    {
        SaveError.NotFound => "SAVE_NOT_FOUND",
        SaveError.NotASaveFile => "SAVE_NOT_A_SAVE_FILE",
        SaveError.Incompatible => "SAVE_INCOMPATIBLE",
        SaveError.Corrupted => "SAVE_CORRUPTED",
        SaveError.Conflict => "SAVE_CONFLICT",
        SaveError.Busy => "SAVE_BUSY",
        _ => "SAVE_IO",
    };

    internal static bool ValidSlot(string slot) =>
        slot.Length is >= 1 and <= 32 && char.IsAsciiLetterLower(slot[0])
        && slot.All(c => char.IsAsciiLetterLower(c) || char.IsAsciiDigit(c) || c == '-');

    private void Restart()
    {
        (_rules, _state) = Battle.Start(_scenario);
        _log.Clear();
        _history.Clear();
    }

    private Combatant? Find(string id) => _state.Combatants.FirstOrDefault(c => c.Id == id);

    private byte[] Play(long seq, RpgCommand command)
    {
        var actor = Find(command.EntityId);
        if (actor is { Kind: not Kind.Character })
        {
            return Failure(seq, "NOT_CONTROLLABLE", "/command/entity");
        }

        // A sessão cabe sempre num cenário 0.2.0, para poder ser reproduzida: até duas jogadas por criatura.
        var creatures = _state.Combatants.Count(c => c.Kind == Kind.Creature);
        if (_log.Count + 1 + (2 * creatures) > Battle.MaxCommands)
        {
            return Failure(seq, "TOO_MANY_COMMANDS", "/command");
        }

        var events = new List<RpgEvent>();
        try
        {
            Apply(command, events);
        }
        catch (RpgViolation violation)
        {
            return Failure(seq, ResultCodecV2.Code(violation.Error), violation.Path);
        }

        // Escolher alvo não passa a vez.
        if (actor is not null && command is not (SelectTarget or SelectNearest))
        {
            CreatureTurns(actor.Id, events);
        }

        return Snapshot(seq, events);
    }

    private void Apply(RpgCommand command, List<RpgEvent> events)
    {
        var (state, produced) = Battle.Step(_rules, _state, command, _log.Count);
        _state = state;
        _log.Add(command);
        _history.AddRange(produced);
        events.AddRange(produced);
    }

    /// <summary>
    /// Política sintética da demonstração (não é regra do jogo): cada criatura viva mira o personagem
    /// que agiu e ataca; se o Core recusar por distância, vagueia.
    /// </summary>
    private void CreatureTurns(string hero, List<RpgEvent> events)
    {
        foreach (var id in _state.Combatants.Where(c => c.Kind == Kind.Creature).Select(c => c.Id).ToList())
        {
            var creature = Find(id)!;
            if (!creature.Alive || !Find(hero)!.Alive)
            {
                continue;
            }

            if (creature.Target != hero)
            {
                Apply(new SelectTarget(id, hero), events);
            }

            try
            {
                Apply(new Attack(id), events);
            }
            catch (RpgViolation violation) when (violation.Error == RpgError.OutOfRange)
            {
                Apply(new Roam(id), events);
            }
        }
    }

    private byte[] Snapshot(long seq, IReadOnlyList<RpgEvent> events, Action<Utf8JsonWriter>? extra = null) => Response(seq, true, writer =>
    {
        extra?.Invoke(writer);
        writer.WriteStartObject("state");
        writer.WriteString("tick", Text(_state.Tick));
        writer.WriteStartObject("world");
        writer.WriteNumber("width", _rules.World.Width);
        writer.WriteNumber("height", _rules.World.Height);
        writer.WriteEndObject();
        writer.WriteStartArray("entities");
        foreach (var c in _state.Combatants)
        {
            Entity(writer, _rules, c);
        }

        writer.WriteEndArray();
        writer.WriteEndObject();
        writer.WriteStartArray("events");
        foreach (var e in events)
        {
            Event(writer, e);
        }

        writer.WriteEndArray();
    });

    /// <summary><paramref name="place"/> escreve a posição do espaço contínuo no lugar das células.</summary>
    internal static void Entity(Utf8JsonWriter writer, Rules rules, Combatant c, Action<Utf8JsonWriter>? place = null)
    {
        var derived = Battle.Derive(rules, c, "/state");
        var floor = rules.Formulas.ExperienceForLevel(c.Level);
        var next = rules.Formulas.ExperienceForLevel(c.Level + 1);
        writer.WriteStartObject();
        writer.WriteString("id", c.Id);
        writer.WriteString("kind", c.Kind == Kind.Character ? "character" : "creature");
        if (place is null)
        {
            writer.WriteNumber("x", c.X);
            writer.WriteNumber("y", c.Y);
        }
        else
        {
            place(writer);
        }

        writer.WriteBoolean("alive", c.Alive);
        writer.WriteString("target", c.Target);
        writer.WriteString("health", Text(c.Health));
        writer.WriteString("maxHealth", Text(derived.MaxHealth));
        writer.WriteNumber("healthPermille", Permille(c.Health, derived.MaxHealth));
        writer.WriteString("energy", Text(c.Energy));
        writer.WriteString("maxEnergy", Text(derived.MaxEnergy));
        writer.WriteNumber("energyPermille", Permille(c.Energy, derived.MaxEnergy));
        writer.WriteString("level", Text(c.Level));
        writer.WriteString("experience", Text(c.Experience));
        writer.WriteString("levelFloor", Text(floor));
        writer.WriteString("levelNext", Text(next));
        writer.WriteNumber("experiencePermille", Permille(c.Experience - floor, next - floor));
        writer.WriteStartArray("skills");
        foreach (var skill in c.Skills)
        {
            writer.WriteStringValue(skill);
        }

        writer.WriteEndArray();
        if (c.Belongings is { } belongings)
        {
            // LOTE-048-A: as instâncias e os valores já calculados pelo Core, para o painel.
            ResultCodecV2.Inventory(writer, belongings);
            writer.WriteString("attack", Text(derived.Attack));
            writer.WriteString("defense", Text(derived.Defense));
            Attributes("base", c.Base);
            Attributes("attributes", derived.Attributes);
            writer.WriteEndObject();
            return;
        }

        writer.WriteStartArray("inventory");
        foreach (var item in c.Inventory)
        {
            writer.WriteStartObject();
            writer.WriteString("id", item);
            writer.WriteString("slot", Name(rules.Items[item].Slot));
            writer.WriteEndObject();
        }

        writer.WriteEndArray();
        writer.WriteString("weapon", c.Equipment.Weapon);
        writer.WriteString("armor", c.Equipment.Armor);
        writer.WriteString("accessory", c.Equipment.Accessory);
        writer.WriteEndObject();

        void Attributes(string name, Attributes a)
        {
            writer.WriteStartObject(name);
            writer.WriteString("strength", Text(a.Strength));
            writer.WriteString("vitality", Text(a.Vitality));
            writer.WriteString("agility", Text(a.Agility));
            writer.WriteString("intellect", Text(a.Intellect));
            writer.WriteEndObject();
        }
    }

    internal static void Event(Utf8JsonWriter writer, RpgEvent e)
    {
        writer.WriteStartObject();
        writer.WriteString("type", e.GetType().Name.ToLowerInvariant());
        writer.WriteString("tick", Text(e.Tick));
        writer.WriteString("entity", e.EntityId);
        switch (e)
        {
            case Walked w:
                writer.WriteNumber("x", w.X);
                writer.WriteNumber("y", w.Y);
                break;
            case Targeted t:
                writer.WriteString("target", t.TargetId);
                break;
            case Damaged d:
                writer.WriteString("target", d.TargetId);
                writer.WriteString("skill", d.SkillId);
                writer.WriteString("amount", Text(d.Amount));
                break;
            case Swung s:
                writer.WriteString("target", s.TargetId);
                writer.WriteString("attack", s.AttackId);
                writer.WriteString("stage", s.Stage);
                writer.WriteString("until", Text(s.Until));
                writer.WriteString("reason", s.Reason);
                break;
            case Invoked v:
                writer.WriteString("target", v.TargetId);
                writer.WriteString("ability", v.AbilityId);
                writer.WriteString("stage", v.Stage);
                writer.WriteString("until", Text(v.Until));
                writer.WriteString("reason", v.Reason);
                break;
            case Affected a:
                writer.WriteString("target", a.TargetId);
                writer.WriteString("ability", a.AbilityId);
                writer.WriteNumber("index", a.Index);
                writer.WriteString("effect", a.Kind.ToString().ToLowerInvariant());
                writer.WriteNumber("stacks", a.Stacks);
                writer.WriteString("until", Text(a.Until));
                break;
            case Faded f:
                writer.WriteString("ability", f.AbilityId);
                writer.WriteNumber("index", f.Index);
                break;
            case Disengaged o:
                writer.WriteString("target", o.TargetId);
                writer.WriteString("reason", o.Reason);
                break;
            case Healed h:
                writer.WriteString("skill", h.SkillId);
                writer.WriteString("amount", Text(h.Amount));
                break;
            case Spent s:
                writer.WriteString("skill", s.SkillId);
                writer.WriteString("amount", Text(s.Cost));
                break;
            case Gained g:
                writer.WriteString("amount", Text(g.Amount));
                break;
            case LeveledUp l:
                writer.WriteString("level", Text(l.Level));
                break;
            case Equipped q:
                writer.WriteString("item", q.ItemId);
                break;
            case Unequipped u:
                writer.WriteString("item", u.ItemId);
                break;
            case Used i:
                writer.WriteString("item", i.ItemId);
                break;
            default:
                if (!ResultCodecV2.ItemFields(writer, e) && !ResultCodecV2.LoreFields(writer, e) && !ResultCodecV2.VitalityFields(writer, e) && !ResultCodecV2.TravelFields(writer, e)) // LOTE-049-A, LOTE-050-A, LOTE055-A
                {
                    ResultCodecV2.LootFields(writer, e); // LOTE-048-B
                }

                break;
        }

        writer.WriteEndObject();
    }

    /// <summary>Comandos aceitos (no formato do cenário) e o rea.result 0.2.0 do estado atual.</summary>
    private byte[] Result(long seq) => Response(seq, true, writer =>
    {
        writer.WriteStartArray("commands");
        foreach (var command in _log)
        {
            Command(writer, command);
        }

        writer.WriteEndArray();
        writer.WritePropertyName("result");
        writer.WriteRawValue(ResultCodecV2.Ok(_rules, _state, _history));
    });

    private static void Command(Utf8JsonWriter writer, RpgCommand command)
    {
        var (type, key, value) = command switch
        {
            Walk => ("move", (string?)null, (string?)null),
            Roam => ("wander", null, null),
            SelectTarget s => ("target", "target", s.TargetId),
            SelectNearest => ("target-nearest", null, null),
            Attack => ("attack", null, null),
            Cast c => ("cast", "skill", c.SkillId),
            Equip q => ("equip", "item", q.ItemId),
            Unequip u => ("unequip", "slot", Name(u.Slot)),
            UseItem i => ("use", "item", i.ItemId),
            _ => throw new ArgumentOutOfRangeException(nameof(command)),
        };
        writer.WriteStartObject();
        writer.WriteString("type", type);
        writer.WriteString("entity", command.EntityId);
        if (command is Walk walk)
        {
            writer.WriteNumber("dx", walk.Dx);
            writer.WriteNumber("dy", walk.Dy);
        }

        if (key is not null)
        {
            writer.WriteString(key, value);
        }

        writer.WriteEndObject();
    }

    internal static byte[] Response(long seq, bool ok, Action<Utf8JsonWriter> body, string version = Version)
    {
        using var stream = new MemoryStream();
        using (var writer = new Utf8JsonWriter(stream))
        {
            writer.WriteStartObject();
            writer.WriteString("protocol", Protocol);
            writer.WriteString("version", version);
            writer.WriteNumber("seq", seq);
            writer.WriteBoolean("ok", ok);
            body(writer);
            writer.WriteEndObject();
        }

        return stream.ToArray();
    }

    private static void Error(Utf8JsonWriter writer, string code, string path)
    {
        writer.WriteStartObject("error");
        writer.WriteString("code", code);
        writer.WriteString("path", path);
        writer.WriteEndObject();
    }

    private static string Name(Slot slot) => slot.ToString().ToLowerInvariant();

    private static string Text(BigInteger value) => value.ToString(System.Globalization.CultureInfo.InvariantCulture);

    private static int Permille(BigInteger value, BigInteger max) =>
        max.Sign <= 0 ? 0 : (int)BigInteger.Clamp(value * 1000 / max, 0, 1000);
}
