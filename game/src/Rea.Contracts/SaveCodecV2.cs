using System.Globalization;
using System.Text;
using System.Text.Json;
using Rea.Core;
using Rea.Core.Rpg;
using Rea.Core.Spatial;
using static Rea.Contracts.JsonRead;

namespace Rea.Contracts;

/// <summary>
/// Formato <c>rea.save 0.2.0</c> (<c>contracts/save-0.2.schema.json</c>): definição do cenário, estado de origem do
/// segmento, comandos desde a origem e estado atual. Ler reproduz os comandos e exige o mesmo documento, byte a byte.
/// A origem de um segmento posterior ao primeiro só tem SHA-256 e invariantes: os segmentos antigos não são guardados.
/// </summary>
public static class SaveCodecV2
{
    public const string Version = "0.2.0";

    /// <summary>LOTE-045-B: save de uma sessão 0.4.0 (terreno e física); guarda também <c>vz</c> e <c>grounded</c>.</summary>
    public const string VersionPhysics = "0.3.0";

    /// <summary>LOTE-046-C: save de uma sessão 0.5.0; guarda também <c>mind</c>, o estado comportamental.</summary>
    public const string VersionBehaviour = "0.4.0";

    /// <summary>LOTE-047-A: save de uma sessão 0.6.0; guarda também <c>fighter</c>: golpe em andamento, ordem e vida.</summary>
    public const string VersionCombat = "0.5.0";

    /// <summary>LOTE-047-B: save de uma sessão 0.7.0; guarda também o aprendido, as recargas, a conjuração pendente e os efeitos.</summary>
    public const string VersionAbilities = "0.6.0";

    /// <summary>LOTE-048-A: save de uma sessão 0.8.0; guarda as instâncias de item, com identidade, quantidade e lugar.</summary>
    public const string VersionItems = "0.7.0";

    /// <summary>LOTE-048-B: o 0.7.0 com os drops do chão, o saldo de Ouro e a coleta automática (cenário 0.9.0).</summary>
    public const string VersionLoot = "0.8.0";

    /// <summary>LOTE-048-B-R1: o 0.8.0 com a ida até um drop e drops sem prazo (cenário 0.10.0).</summary>
    public const string VersionFetch = "0.9.0";

    /// <summary>LOTE-048-B-R2: o 0.9.0 com o chão persistente (cenário 0.11.0).</summary>
    public const string VersionWorld = "0.10.0";

    /// <summary>LOTE-049-A: o 0.10.0 com o diário de cada personagem (missões e conversa aberta; cenário 0.12.0).</summary>
    public const string VersionQuests = "0.11.0";

    /// <summary>LOTE-050-A: o 0.11.0 com o retorno de cada personagem (hora da volta e pontos seguros; cenário 0.13.0).</summary>
    public const string VersionVitality = "0.12.0";

    /// <summary>LOTE052: o 0.12.0 com os instrutores (cenário 0.14.0); o aprendido segue em <c>abilities</c>, na ordem em que foi aprendido.</summary>
    public const string VersionTrainer = "0.13.0";

    /// <summary>LOTE053: o 0.13.0 com os mercadores (cenário 0.15.0) e <c>trades</c> no diário. O estoque é ilimitado e não é guardado.</summary>
    public const string VersionMerchant = "0.14.0";

    /// <summary>LOTE055-A: o 0.14.0 com a viagem até um ponto (cenário 0.16.0), suspensa ou em andamento, em cada personagem.</summary>
    public const string VersionTravel = "0.15.0";

    /// <summary>LOTE058-A: o 0.15.0 com a viagem de longa distância (cenário 0.17.0); os campos do estado são os mesmos.</summary>
    public const string VersionLongTravel = "0.16.0";

    /// <summary>LOTE060-A: o 0.16.0 com a fabricação (cenário 0.18.0) e <c>crafts</c> no diário.</summary>
    public const string VersionCrafting = "0.17.0";

    public const int MaxBytes = SaveCodec.MaxBytes;

    /// <summary>A versão de save que uma sessão com estas regras grava.</summary>
    public static string VersionOf(SpatialRules rules)
    {
        ArgumentNullException.ThrowIfNull(rules);
        return rules.Crafting is not null ? VersionCrafting : rules.Travel is { Extended: true } ? VersionLongTravel : rules.Travel is not null ? VersionTravel : rules.Commerce is not null ? VersionMerchant :rules.Training is not null ? VersionTrainer : rules.Vitality is not null ? VersionVitality : rules.Lore is not null ? VersionQuests : rules.Rewards is { } loot ? (loot.Capacity > 0 ? VersionWorld : loot.Fetch ? VersionFetch : VersionLoot) : rules.Combat.Wares is not null ? VersionItems : rules.Repertoire is not null ? VersionAbilities : rules.Armory is not null ? VersionCombat : rules.Autonomy is not null ? VersionBehaviour : rules.Physics is null ? Version : VersionPhysics;
    }

    /// <summary>A versão declarada por um documento desta família, ou nulo.</summary>
    public static string? Declared(ReadOnlyMemory<byte> utf8) =>
        new[] { Version, VersionPhysics, VersionBehaviour, VersionCombat, VersionAbilities, VersionItems, VersionLoot, VersionFetch, VersionWorld }.FirstOrDefault(v => ScenarioCodecV2.Declares(utf8, v, MaxBytes))
        // LOTE-049-A: o cenário 0.12.0 dentro do save aninha mais fundo; lido com o limite do próprio save.
        ?? (ScenarioCodecV2.Declares(utf8, VersionQuests, MaxBytes, 16) ? VersionQuests : null)
        ?? (ScenarioCodecV2.Declares(utf8, VersionVitality, MaxBytes, 16) ? VersionVitality : null) // LOTE-050-A
        ?? (ScenarioCodecV2.Declares(utf8, VersionTrainer, MaxBytes, 16) ? VersionTrainer : null) // LOTE052
        ?? (ScenarioCodecV2.Declares(utf8, VersionMerchant, MaxBytes, 16) ? VersionMerchant : null) // LOTE053
        ?? (ScenarioCodecV2.Declares(utf8, VersionTravel, MaxBytes, 16) ? VersionTravel : null) // LOTE055-A
        ?? (ScenarioCodecV2.Declares(utf8, VersionLongTravel, MaxBytes, 16) ? VersionLongTravel : null) // LOTE058-A
        ?? (ScenarioCodecV2.Declares(utf8, VersionCrafting, MaxBytes, 16) ? VersionCrafting : null); // LOTE060-A

    private static readonly string[] Place = ["x", "y", "z", "restX", "restY", "heading", "moving", "speed", "readyAt"];
    private const long MaxZ = 1_000_000_000_000_000;

    private static readonly string[] PlacePhysics = [.. Place, "vz", "grounded"];

    public static byte[] Write(SpatialSession session)
    {
        ArgumentNullException.ThrowIfNull(session);
        var (document, _) = Document(session);
        return document.Length <= MaxBytes ? document : throw new SaveFormatException(false, "save exceeds the size limit");
    }

    /// <summary>O documento e onde termina a parte que não depende da reprodução: do contrato aos comandos.</summary>
    private static (byte[] Document, int Given) Document(SpatialSession session)
    {
        var given = 0L;
        var document = ResultCodecV2.Write(writer =>
        {
            writer.WriteStartObject();
            writer.WriteString("contract", SaveCodec.Contract);
            writer.WriteString("version", VersionOf(session.Rules));
            writer.WriteBoolean("synthetic", true);
            writer.WriteStartObject("formulas");
            writer.WriteString("formulas", session.Rules.Combat.Formulas.Id);
            writer.WriteString("version", session.Rules.Combat.Formulas.Version);
            writer.WriteString("status", session.Rules.Combat.Formulas.Status);
            writer.WriteEndObject();
            writer.WritePropertyName("scenario");
            writer.WriteRawValue(session.Definition.Span);
            if (session.MigratedFrom is { } source)
            {
                writer.WriteStartObject("migratedFrom");
                writer.WriteString("version", source.Version);
                writer.WriteString("slot", source.Slot);
                writer.WriteNumber("revision", source.Revision);
                writer.WriteString("sha256", source.Sha256);
                writer.WriteEndObject();
            }
            else
            {
                writer.WriteNull("migratedFrom");
            }

            writer.WriteNumber("segment", session.Segment);
            State(writer, "origin", session.Rules, session.Origin);
            writer.WriteStartArray("commands");
            foreach (var command in session.Commands)
            {
                ScenarioCodecV3.WriteCommand(writer, command);
            }

            writer.WriteEndArray();
            given = writer.BytesCommitted + writer.BytesPending;
            State(writer, "state", session.Rules, session.State);
            ResultCodecV3.Events(writer, session.Events);
            writer.WriteEndObject();
        });
        return (document, checked((int)given));
    }

    /// <summary>Verdadeiro se o documento é um <c>rea.save</c> desta família.</summary>
    public static bool Declares(ReadOnlyMemory<byte> utf8) => Declared(utf8) is not null;

    public static SpatialSession Read(ReadOnlyMemory<byte> utf8, IFormulaSet? formulas = null)
    {
        if (utf8.Length > MaxBytes)
        {
            throw new SaveFormatException(false, "save exceeds the size limit");
        }

        try
        {
            using var document = JsonDocument.Parse(utf8, Options(16));
            return Read(document.RootElement, utf8.Span, formulas);
        }
        catch (ContractViolation violation)
        {
            throw new SaveFormatException(false, $"invalid save: {violation.Code} at {violation.Path}");
        }
        catch (RpgViolation violation)
        {
            throw new SaveFormatException(false, $"invalid save: {violation.Error} at {violation.Path}");
        }
        catch (Exception error) when (error is JsonException or InvalidOperationException or KeyNotFoundException or OverflowException)
        {
            throw new SaveFormatException(false, $"unreadable save: {error.GetType().Name}");
        }
    }

    private static SpatialSession Read(JsonElement root, ReadOnlySpan<byte> utf8, IFormulaSet? formulas)
    {
        if (root.ValueKind != JsonValueKind.Object || !root.TryGetProperty("contract", out var contract)
            || contract.ValueKind != JsonValueKind.String || !contract.ValueEquals(SaveCodec.Contract))
        {
            throw new SaveFormatException(false, "not a rea.save document");
        }

        var version = root.GetProperty("version").GetString();
        if (version != Version && version != VersionPhysics && version != VersionBehaviour && version != VersionCombat && version != VersionAbilities && version != VersionItems
            && version != VersionLoot && version != VersionFetch && version != VersionWorld && version != VersionQuests && version != VersionVitality && version != VersionTrainer && version != VersionMerchant
            && version != VersionTravel && version != VersionLongTravel && version != VersionCrafting)
        {
            throw new SaveFormatException(true, $"save format {version} is not supported (expected {Version}, {VersionPhysics}, {VersionBehaviour}, {VersionCombat}, {VersionAbilities}, {VersionItems}, {VersionLoot}, {VersionFetch}, {VersionWorld}, {VersionQuests}, {VersionVitality}, {VersionTrainer}, {VersionMerchant}, {VersionTravel}, {VersionLongTravel} or {VersionCrafting})");
        }

        Require(root, "", "contract", "version", "synthetic", "formulas", "scenario", "migratedFrom", "segment", "origin", "commands", "state", "events");
        var used = root.GetProperty("formulas");
        Require(used, "/formulas", "formulas", "version", "status");
        var reference = new FormulaRef(used.GetProperty("formulas").GetString()!, used.GetProperty("version").GetString()!);
        if (formulas is null && FormulaCatalog.Find(reference) is null)
        {
            throw new SaveFormatException(true, $"formula set {reference.Id} {reference.Version} is not available");
        }

        var start = SpatialSession.Start(Encoding.UTF8.GetBytes(root.GetProperty("scenario").GetRawText()), formulas);
        Check(version == VersionOf(start.Rules), "the save version does not match the scenario");
        var source = ReadSource(root.GetProperty("migratedFrom"), version!);
        var segment = (int)Integer(root.GetProperty("segment"), "/segment", 0, int.MaxValue);
        // O primeiro segmento de uma sessão não migrada começa no cenário: uma origem diferente é recusada na comparação.
        var origin = segment == 0 && source is null ? start.State : ReadOrigin(start, root.GetProperty("origin"));
        Check(segment > 0 || origin.Tick == 0, "the first segment starts at tick 0");

        var saved = root.GetProperty("state");
        string[] ground = start.Rules.Rewards is null ? [] : ["drops", "dropped"];
        Require(saved, "/state", ["tick", "random", "entities", .. ground]);
        var tick = Integer(saved.GetProperty("tick"), "/state/tick", origin.Tick, checked(origin.Tick + ScenarioCodecV3.MaxTicks));
        var commands = ListOf(root, "commands", "", 0, ScenarioCodecV3.MaxCommands,
            (item, path) => ScenarioCodecV3.ReadCommand(item, path, "tick", long.MaxValue, start.Rules.Physics is not null, start.Rules.Armory is not null, start.Rules.Repertoire is not null,
                start.Rules.Combat.Wares is not null, start.Rules.Rewards is not null, start.Rules.Rewards is { Fetch: true }, start.Rules.Lore is not null, start.Rules.Training is not null, start.Rules.Commerce is not null, start.Rules.Travel is not null,
                start.Rules.Crafting is not null));
        SpatialSession With(SpatialState state, List<RpgEvent> events) =>
            new(start.Definition.ToArray(), start.Scenario, start.Rules, origin, state, segment, source, commands, events);

        // LOTE055-B-R3: só o 0.15.0 tem saves publicados por regras que mudaram depois (Navigation.Recover).
        var earlier = version == VersionTravel;
        RpgViolation? refused = null;
        try
        {
            var events = new List<RpgEvent>();
            var session = With(Field.Run(start.Rules, origin, commands, tick, events), events);
            if (Document(session).Document.AsSpan().SequenceEqual(utf8))
            {
                return session;
            }
        }
        catch (RpgViolation violation) when (earlier && violation.Error != RpgError.InvalidTick)
        {
            refused = violation; // um comando que valia quando foi gravado
        }

        return (earlier ? Earlier(With, origin, start.Rules, commands, tick, utf8) : null)
            ?? throw (Exception?)refused ?? new SaveFormatException(false, "inconsistent save: the commands do not reproduce the saved state");
    }

    /// <summary>
    /// LOTE055-B-R3: a sessão de um save do LOTE055-A publicado, reproduzida uma vez pelas regras dele, ou nulo. O que não depende da
    /// reprodução (cenário, origem e comandos) já tem de ser igual, e o documento inteiro também, byte a byte. O estado gravado abre
    /// um segmento, como em <see cref="SpatialSession.HoldTravel"/>: dali em diante só valem as regras de hoje.
    /// </summary>
    private static SpatialSession? Earlier(Func<SpatialState, List<RpgEvent>, SpatialSession> with, SpatialState origin, SpatialRules rules,
        List<TimedCommand> commands, long tick, ReadOnlySpan<byte> utf8)
    {
        var (blank, given) = Document(with(origin, []));
        if (!utf8.StartsWith(blank.AsSpan(0, given)))
        {
            return null;
        }

        var events = new List<RpgEvent>();
        SpatialSession session;
        try
        {
            session = with(Field.RunWithoutRecovery(rules, origin, commands, tick, events), events);
        }
        catch (RpgViolation)
        {
            return null; // também não valia lá: responde a recusa das regras de hoje
        }

        if (!Document(session).Document.AsSpan().SequenceEqual(utf8))
        {
            return null;
        }

        session.Roll();
        return session;
    }

    /// <param name="version">
    /// A versão do save lido. Só um 0.16.0 pode ter vindo de um 0.15.0, e um 0.17.0 só vem de um 0.16.0 (a única migração que o produz).
    /// </param>
    private static MigrationSource? ReadSource(JsonElement item, string version)
    {
        if (item.ValueKind == JsonValueKind.Null)
        {
            return null;
        }

        Require(item, "/migratedFrom", "version", "slot", "revision", "sha256");
        var hash = item.GetProperty("sha256").GetString()!;
        var from = item.GetProperty("version").GetString();
        var older = from == SaveCodec.Version || from == Version || from == VersionPhysics || from == VersionBehaviour || from == VersionCombat || from == VersionAbilities || from == VersionItems || from == VersionLoot || from == VersionFetch || from == VersionWorld || from == VersionQuests || from == VersionVitality || from == VersionTrainer || from == VersionMerchant || (version == VersionLongTravel && from == VersionTravel);
        Check((version == VersionCrafting ? from == VersionLongTravel : older) && hash.Length == 64 && hash.All(char.IsAsciiHexDigitLower), "migratedFrom");
        return new MigrationSource(
            from!,
            Id(item.GetProperty("slot"), "/migratedFrom/slot"),
            Integer(item.GetProperty("revision"), "/migratedFrom/revision", 1, long.MaxValue),
            hash);
    }

    /// <summary>Estado de origem com os invariantes do combate (os do 0.1.0) e os do movimento.</summary>
    private static SpatialState ReadOrigin(SpatialSession start, JsonElement item)
    {
        var rewards = start.Rules.Rewards;
        Require(item, "/origin", ["tick", "random", "entities", .. rewards is null ? [] : new[] { "drops", "dropped" }]);
        var tick = Integer(item.GetProperty("tick"), "/origin/tick", 0, long.MaxValue - ScenarioCodecV3.MaxTicks - Field.MaxRecovery);
        Check(ulong.TryParse(item.GetProperty("random").GetString(), NumberStyles.None, CultureInfo.InvariantCulture, out var random), "random");
        var initial = start.State;
        var entities = item.GetProperty("entities");
        Check(entities.GetArrayLength() == initial.Combatants.Count, "entity count");
        var ids = initial.Combatants.Select(c => c.Id).ToHashSet(StringComparer.Ordinal);
        var combatants = new List<Combatant>(initial.Combatants.Count);
        var bodies = new List<Body>(initial.Combatants.Count);
        var minds = start.Rules.Autonomy is null ? null : new List<Mind?>(initial.Combatants.Count);
        var armory = start.Rules.Armory;
        var repertoire = start.Rules.Repertoire;
        var fighters = armory is null ? null : new List<Fighter>(initial.Combatants.Count);
        string[] fields = [.. start.Rules.Physics is null ? Place : PlacePhysics, .. minds is null ? [] : new[] { "mind" }, .. armory is null ? [] : new[] { "fighter" },
            .. repertoire is null ? [] : new[] { "abilities", "effects" }, .. rewards is null ? [] : new[] { "gold", "autoCollect" },
            .. start.Rules.Lore is null ? [] : new[] { "journal" }, .. start.Rules.Vitality is null ? [] : new[] { "vitals" }];
        var wait = Math.Max(start.Rules.Settings.Recovery, Math.Max(armory?.LongestInterval ?? 0, repertoire?.LongestRecovery ?? 0));
        for (var i = 0; i < initial.Combatants.Count; i++)
        {
            var path = $"/origin/entities/{i}";
            var entity = entities[i];
            var wares = start.Rules.Combat.Wares;
            var known = repertoire is null ? initial.Combatants[i] : ReadGifts(repertoire, wares, initial.Combatants, i, entity, tick, path);
            known = wares is null ? known : known with { Belongings = ReadInventory(wares, known, entity.GetProperty("inventory"), tick, $"{path}/inventory") };
            known = rewards is null ? known : ReadPurse(known, entity);
            known = start.Rules.Lore is not { } lore ? known : known with
            {
                Journal = ReadJournal(lore, start.Rules.Commerce is not null, start.Rules.Crafting is not null, known, entity.GetProperty("journal"), $"{path}/journal"),
            };
            known = start.Rules.Vitality is not { } vitality ? known : known with { Vitals = ReadVitals(vitality, known, entity.GetProperty("vitals"), tick, $"{path}/vitals") };
            combatants.Add(SaveCodec.ReadEntity(start.Rules.Combat, known, ids, entity, path, fields));
            Check(wares is null || combatants[i].Belongings!.Holdings.All(h => h.Place.Slot is null || wares.Types[h.Instance.Item].Level <= combatants[i].Level), "equipment level");
            minds?.Add(ReadMind(start.Rules.Autonomy!.Behaviours[i], combatants[i], entity.GetProperty("mind"), tick, $"{path}/mind"));
            long Value(string name, long minimum, long maximum) => Integer(entity.GetProperty(name), $"{path}/{name}", minimum, maximum);
            var speed = initial.Bodies[i].Speed;
            var body = new Body(
                Value("x", 0, long.MaxValue), Value("y", 0, long.MaxValue), start.Rules.Physics is null ? Value("z", 0, 0) : Value("z", -Ground.MaxHeight, MaxZ),
                Value("restX", 0, Motion.Divisor - 1), Value("restY", 0, Motion.Divisor - 1),
                (int)Value("heading", 0, Motion.Headings - 1), entity.GetProperty("moving").GetBoolean(),
                Value("speed", speed, speed), Value("readyAt", 0, checked(tick + wait)),
                start.Rules.Physics is null ? 0 : Value("vz", -MaxZ, MaxZ),
                start.Rules.Physics is null || entity.GetProperty("grounded").GetBoolean());
            Check(Field.Inside(start.Rules.Combat.World, body.X, body.Y), "position");
            if (start.Rules.Physics is { } physics)
            {
                var support = Ground.Support(start.Rules.Terrain!, body.X, body.Y, physics.Radius);
                Check(body.Z >= support && (!body.Grounded || body.Z == support), "height");
            }

            Check(combatants[i].Alive || !body.Moving, "a defeated entity does not move");
            bodies.Add(body);
            fighters?.Add(ReadFighter(armory!, repertoire, rewards is { Fetch: true }, start.Rules.Travel is not null, i, entity.GetProperty("fighter"), tick, $"{path}/fighter"));
            if (fighters?[^1].Travel is { } journey) // LOTE055-A
            {
                Check(combatants[i].Alive && combatants[i].Kind == Kind.Character && !(journey.Held && body.Moving), "travel");
            }
        }

        for (var i = 0; fighters is not null && i < fighters.Count; i++)
        {
            var (fighter, actor) = (fighters[i], combatants[i]);
            Check(actor.Alive || (fighter.Stage == Stage.None && fighter.Order is null && fighter.Fetch is null), "a defeated entity does not fight");
            // Só personagem vai até um drop, e nunca junto com uma ordem de ataque. O drop pode já ter sumido: o Core encerra.
            Check(fighter.Fetch is null || (actor.Kind == Kind.Character && fighter.Order is null), "fetch");
            Check(fighter.Target is null || (OnSelf(fighter.Ability, fighter.Target, i) ? Own(i, fighter.Target, fighter.TargetLife) : Opponent(actor, fighter.Target, fighter.TargetLife)),
                "attack target");
            Check(fighter.Order is not { } order || (order.Attack is null && OnSelf(order.Ability, order.Target, i) ? Own(i, order.Target, order.Life) : Opponent(actor, order.Target, order.Life)),
                "order target");
        }

        // Um dano periódico não sobrevive a quem o aplicou, nem efeito algum a quem caiu. LOTE-050-A: o personagem que volta a um ponto
        // seguro guarda os modificadores até o prazo; só o dano periódico sobre ele acaba.
        foreach (var victim in combatants)
        {
            Check(victim.Alive || victim.Effects is not { Count: > 0 } || (victim.Vitals is not null && victim.Effects.All(e => e.Spec.Kind != EffectKind.Dot)),
                "a defeated entity has no effects");
            Check(victim.Vitals is not { } vitals || (victim.Alive ? vitals.Revive == 0 : vitals.Revive <= checked(tick + start.Rules.Vitality!.Revival.Delay)),
                "revival");
            Check((victim.Effects ?? []).All(e => e.Spec.Kind != EffectKind.Dot || combatants.Any(c => c.Id == e.Source && c.Alive)), "the source of a periodic effect");
        }

        // LOTE-049-A: uma conversa aberta é com um NPC por perto e de quem está de pé; o fim do tick a teria fechado.
        for (var i = 0; start.Rules.Lore is { } lore && i < combatants.Count; i++)
        {
            Check(combatants[i].Journal?.Talk is not { } talk || (combatants[i].Alive && Quests.Near(lore, bodies[i], lore.NpcById[talk.Npc])), "conversation");
        }

        var (drops, dropped) = rewards is null ? (null, 0L) : ReadDrops(start.Rules, combatants, item, tick);
        return new SpatialState(tick, random, combatants, bodies, minds, fighters, drops, dropped);

        bool OnSelf(string? ability, string target, int i) => ability is not null && Abilities.SelfCentred(repertoire!.Abilities[ability], target, combatants[i].Id);

        bool Own(int i, string id, long life) => id == combatants[i].Id && life == fighters![i].Life;

        // O alvo existe, é do outro tipo e a vida citada já aconteceu.
        bool Opponent(Combatant actor, string id, long life)
        {
            var at = combatants.FindIndex(c => c.Id == id);
            return at >= 0 && combatants[at].Kind != actor.Kind && life <= fighters![at].Life;
        }
    }

    /// <summary>Combate de uma origem (LOTE-047-A): só ataques que a entidade tem e tempos que o perfil permite.</summary>
    /// <summary>LOTE-048-B: o saldo (nunca negativo nem acima do teto) e a coleta automática; criatura não tem nem um nem outro.</summary>
    private static Combatant ReadPurse(Combatant owner, JsonElement item)
    {
        var text = item.GetProperty("gold");
        Check(text.ValueKind == JsonValueKind.String && long.TryParse(text.GetString(), NumberStyles.None, CultureInfo.InvariantCulture, out var parsed) && parsed <= Looting.MaxGold, "gold");
        var gold = long.Parse(text.GetString()!, CultureInfo.InvariantCulture);
        var flag = item.GetProperty("autoCollect");
        Check(flag.ValueKind is JsonValueKind.True or JsonValueKind.False, "autoCollect");
        Check(owner.Kind == Kind.Character || (gold == 0 && flag.ValueKind == JsonValueKind.False), "a creature holds no gold");
        return owner with { Gold = gold, AutoCollect = flag.GetBoolean() };
    }

    /// <summary>
    /// LOTE-050-A: o retorno de uma origem. Criatura não tem; o personagem cita pontos seguros do catálogo, ao menos um, uma vez e na
    /// ordem dele. A hora da volta nunca é anterior ao começo nem passa do tick mais a espera (conferido depois, com a vida lida).
    /// </summary>
    private static Vitals? ReadVitals(Vitality vitality, Combatant owner, JsonElement item, long tick, string path)
    {
        if (owner.Kind != Kind.Character)
        {
            Check(item.ValueKind == JsonValueKind.Null, "a creature has no vitals");
            return null;
        }

        Require(item, path, "revive", "havens");
        var revive = Integer(item.GetProperty("revive"), $"{path}/revive", 0, checked(tick + vitality.Revival.Delay));
        var havens = ListOf(item, "havens", path, 1, Vitalities.MaxHavens, Id);
        var order = havens.Select(h => vitality.Havens.ToList().FindIndex(k => k.Spec.Id == h)).ToList();
        Check(order.All(k => k >= 0) && order.Zip(order.Skip(1)).All(p => p.First < p.Second), "havens");
        return new Vitals(revive, havens);
    }

    /// <summary>
    /// LOTE-049-A: o diário de uma origem. Criatura não tem; o de um personagem só cita missões do catálogo, uma vez, na ordem dele, com
    /// requisitos concluídos, nível bastante e contadores dentro do pedido (a coleta não guarda contador). A conversa cita um ponto do
    /// diálogo do NPC.
    /// </summary>
    private static Journal? ReadJournal(Lore lore, bool trades, bool crafts, Combatant owner, JsonElement item, string path)
    {
        if (owner.Kind != Kind.Character)
        {
            Check(item.ValueKind == JsonValueKind.Null, "a creature has no journal");
            return null;
        }

        Require(item, path, ["quests", "talk", .. trades ? new[] { "trades" } : [], .. crafts ? new[] { "crafts" } : []]); // LOTE053 e LOTE060-A
        var last = -1;
        var entries = ListOf(item, "quests", path, 0, Quests.MaxQuests, (entry, at) =>
        {
            Require(entry, at, "id", "status", "progress");
            var id = Id(entry.GetProperty("id"), $"{at}/id");
            Check(lore.QuestById.TryGetValue(id, out var quest), "unknown quest");
            var index = Quests.IndexOf(lore, id);
            Check(index > last, "quest order");
            last = index;
            var status = OneOf(entry.GetProperty("status"), $"{at}/status", "active", "pending", "done") switch
            {
                "active" => QuestStatus.Active,
                "pending" => QuestStatus.Pending,
                _ => QuestStatus.Done,
            };
            var progress = ListOf(entry, "progress", at, quest!.Objectives.Count, quest.Objectives.Count, (value, place) => (int)Integer(value, place, 0, Quests.MaxCount));
            for (var k = 0; k < progress.Count; k++)
            {
                var goal = quest.Objectives[k];
                Check(progress[k] <= goal.Count && (goal.Kind != ObjectiveKind.Collect || progress[k] == 0), "quest progress");
            }

            return (Entry: new QuestEntry(id, status, progress), Quest: quest);
        });
        foreach (var (entry, quest) in entries)
        {
            Check(owner.Level >= quest.Level && quest.Requires.All(r => entries.Any(e => e.Entry.Quest == r && e.Entry.Status == QuestStatus.Done)), "quest requirements");
        }

        var talk = item.GetProperty("talk");
        Conversation? open = null;
        if (talk.ValueKind != JsonValueKind.Null)
        {
            Require(talk, $"{path}/talk", "npc", "node");
            var npc = Id(talk.GetProperty("npc"), $"{path}/talk/npc");
            var node = Id(talk.GetProperty("node"), $"{path}/talk/node");
            Check(lore.NpcById.TryGetValue(npc, out var who) && lore.Dialogues[who.Spec.Dialogue].Nodes.Any(n => n.Id == node), "conversation");
            open = new Conversation(npc, node);
        }

        long Count(string name) => Integer(item.GetProperty(name), $"{path}/{name}", 0, long.MaxValue - 1);
        return new Journal([.. entries.Select(e => e.Entry)], open, trades ? Count("trades") : 0, crafts ? Count("crafts") : 0);
    }

    /// <summary>LOTE-048-B: o chão de um segmento novo. Cada drop confere com a tabela, o mundo e os prazos.</summary>
    private static (List<Drop>, long) ReadDrops(SpatialRules rules, List<Combatant> combatants, JsonElement origin, long tick)
    {
        var (rewards, wares) = (rules.Rewards!, rules.Combat.Wares!);
        var dropped = Integer(origin.GetProperty("dropped"), "/origin/dropped", 0, long.MaxValue - 1);
        long last = 0;
        var drops = ListOf(origin, "drops", "/origin", 0, rewards.Capacity > 0 ? rewards.Capacity : Looting.MaxDrops, (item, path) =>
        {
            Require(item, path, "id", "source", "item", "quantity", "x", "y", "z", "until");
            var id = ScenarioCodecV3.DropId(item.GetProperty("id"), $"{path}/id");
            var number = long.Parse(id.AsSpan(id.IndexOf(':', StringComparison.Ordinal) + 1), CultureInfo.InvariantCulture);
            Check(number > last && number <= dropped, "drop identity");
            last = number;
            var source = Id(item.GetProperty("source"), $"{path}/source");
            var owner = combatants.FindIndex(c => c.Id == source);
            Check(owner >= 0 && rewards.Tables[owner] is not null, "drop source");
            var what = item.GetProperty("item").ValueKind == JsonValueKind.Null ? null : Id(item.GetProperty("item"), $"{path}/item");
            Check(what is null || wares.Types.ContainsKey(what), "unknown item");
            var quantity = (int)Integer(item.GetProperty("quantity"), $"{path}/quantity", 1, what is null ? Looting.MaxGoldDrop : wares.Types[what].Stack);
            long Value(string name, long minimum, long maximum) => Integer(item.GetProperty(name), $"{path}/{name}", minimum, maximum);
            var (x, y) = (Value("x", 0, long.MaxValue), Value("y", 0, long.MaxValue));
            Check(Field.Inside(rules.Combat.World, x, y), "drop position");
            var z = Value("z", -Ground.MaxHeight, MaxZ);
            Check(z == Ground.Support(rules.Terrain!, x, y, rules.Physics!.Radius), "drop height");
            // Sem prazo, until é 0; com prazo, ainda não venceu e não passa do prazo de quem deixou.
            var lifetime = rewards.LifetimeOf(owner);
            var until = lifetime == 0 ? Value("until", 0, 0) : Value("until", checked(tick + 1), checked(tick + lifetime));
            return new Drop(number, source, what, quantity, x, y, z, until);
        });
        // LOTE-048-B-R2: o chão e o que está reservado para os vivos cabem na capacidade.
        Check(rewards.Capacity == 0 || drops.Count + Looting.Reserved(rewards, combatants) <= rewards.Capacity, "ground capacity");
        return (drops, dropped);
    }

    private static Fighter ReadFighter(Armory armory, Repertoire? repertoire, bool roaming, bool walking, int index, JsonElement item, long tick, string path)
    {
        string[] gifts = repertoire is null ? [] : ["ability"];
        Require(item, path, ["life", "stage", "attack", "target", "targetLife", "until", "order", .. gifts, .. repertoire is null ? [] : new[] { "cooldowns" },
            .. roaming ? new[] { "fetch" } : [], .. walking ? new[] { "travel" } : []]);
        Journey? journey = null;
        if (walking && item.GetProperty("travel") is { ValueKind: not JsonValueKind.Null } road)
        {
            Require(road, $"{path}/travel", "x", "y", "wayX", "wayY", "lastX", "lastY", "stalls", "held");
            var far = (long)Simulation.MaxWorldSide * Motion.Unit;
            long Value(string name, long minimum, long maximum) => Integer(road.GetProperty(name), $"{path}/travel/{name}", minimum, maximum);
            var held = road.GetProperty("held");
            Check(held.ValueKind is JsonValueKind.True or JsonValueKind.False, "travel/held");
            journey = new Journey(Value("x", 0, far), Value("y", 0, far), Value("wayX", -1, far), Value("wayY", -1, far), Value("lastX", -1, far), Value("lastY", -1, far),
                (int)Value("stalls", 0, int.MaxValue), held.GetBoolean());
        }
        Fetch? sought = null;
        if (roaming && item.GetProperty("fetch") is { ValueKind: not JsonValueKind.Null } trip)
        {
            Require(trip, $"{path}/fetch", "drop", "wayX", "wayY", "lastX", "lastY", "stalls");
            var far = (long)Simulation.MaxWorldSide * Motion.Unit;
            long Value(string name, long minimum, long maximum) => Integer(trip.GetProperty(name), $"{path}/fetch/{name}", minimum, maximum);
            var id = ScenarioCodecV3.DropId(trip.GetProperty("drop"), $"{path}/fetch/drop");
            sought = new Fetch(long.Parse(id.AsSpan(id.IndexOf(':', StringComparison.Ordinal) + 1), CultureInfo.InvariantCulture),
                Value("wayX", -1, far), Value("wayY", -1, far), Value("lastX", 0, far), Value("lastY", 0, far), (int)Value("stalls", 0, int.MaxValue));
        }
        var stage = Enum.Parse<Stage>(OneOf(item.GetProperty("stage"), $"{path}/stage", "none", "windup", "recovery"), ignoreCase: true);
        Check(journey is null || (sought is null && stage != Stage.Windup), "travel replaces fetch and windup");
        var life = Integer(item.GetProperty("life"), $"{path}/life", 0, long.MaxValue);
        var order = item.GetProperty("order");
        Order? read = null;
        if (order.ValueKind != JsonValueKind.Null)
        {
            Require(order, $"{path}/order", ["attack", "target", "life", "wayX", "wayY", "lastX", "lastY", "stalls", .. gifts]);
            var far = (long)Simulation.MaxWorldSide * Motion.Unit;
            long Value(string name, long minimum, long maximum) => Integer(order.GetProperty(name), $"{path}/order/{name}", minimum, maximum);
            var (attack, pending) = (Named(order, "attack"), repertoire is null ? null : Named(order, "ability"));
            Check(attack is not null || pending is not null, "an order orders something");
            read = new Order(attack is null ? null : Known(attack), Id(order.GetProperty("target"), $"{path}/order/target"), Value("life", 0, long.MaxValue),
                Value("wayX", -1, far), Value("wayY", -1, far), Value("lastX", 0, far), Value("lastY", 0, far), (int)Value("stalls", 0, int.MaxValue), pending is null ? null : Gift(pending).Id);
        }

        var cooldowns = repertoire is null ? null : ReadCooldowns(repertoire, item, tick, path);
        var used = repertoire is null ? null : Named(item, "ability");

        if (stage == Stage.None)
        {
            Check(used is null && item.GetProperty("attack").ValueKind == JsonValueKind.Null && item.GetProperty("target").ValueKind == JsonValueKind.Null, "no attack in progress");
            Integer(item.GetProperty("targetLife"), $"{path}/targetLife", 0, 0);
            Integer(item.GetProperty("until"), $"{path}/until", 0, 0);
            Check(journey is null || read is null, "travel replaces the order");
            return Fighter.Fresh with { Life = life, Order = read, Cooldowns = cooldowns, Fetch = sought, Travel = journey };
        }

        var swung = Named(item, "attack");
        Check(swung is null != used is null, "one attack or one ability in progress");
        Check(journey is null || read is null, "travel replaces the order");
        var (windup, recovery) = swung is null ? (Gift(used!).Cast, Gift(used!).Recovery) : (armory.Profiles[Known(swung)].Windup, armory.Profiles[swung].Recovery);
        return new Fighter(life, stage, swung, Id(item.GetProperty("target"), $"{path}/target"),
            Integer(item.GetProperty("targetLife"), $"{path}/targetLife", 0, long.MaxValue),
            Integer(item.GetProperty("until"), $"{path}/until", tick, checked(tick + (stage == Stage.Windup ? windup : recovery))), read, used, cooldowns, sought, journey);

        string? Named(JsonElement owner, string name) => owner.GetProperty(name).ValueKind == JsonValueKind.Null ? null : Id(owner.GetProperty(name), $"{path}/{name}");

        Ability Gift(string id) => repertoire!.Abilities.TryGetValue(id, out var ability) ? ability : throw new SaveFormatException(false, "inconsistent save: unknown ability");

        string Known(string id)
        {
            Check(armory.Known[index].Contains(id, StringComparer.Ordinal), "attack not known by the entity");
            return id;
        }
    }

    /// <summary>Recargas em curso (LOTE-047-B): do catálogo, em ordem e dentro do prazo de cada habilidade.</summary>
    private static List<Cooldown> ReadCooldowns(Repertoire repertoire, JsonElement item, long tick, string path)
    {
        var last = "";
        return ListOf(item, "cooldowns", path, 0, Abilities.MaxAbilities, (entry, at) =>
        {
            Require(entry, at, "ability", "until");
            var id = Id(entry.GetProperty("ability"), $"{at}/ability");
            Check(string.CompareOrdinal(last, id) < 0 && repertoire.Abilities.ContainsKey(id), "cooldowns");
            last = id;
            return new Cooldown(id, Integer(entry.GetProperty("until"), $"{at}/until", tick, checked(tick + repertoire.Abilities[id].Cooldown)));
        });
    }

    /// <summary>O aprendido e os efeitos em vigor de uma origem (LOTE-047-B): só o que o catálogo permite, uma vez e em ordem.</summary>
    private static Combatant ReadGifts(Repertoire repertoire, Wares? wares, IReadOnlyList<Combatant> entities, int index, JsonElement item, long tick, string path)
    {
        var learned = ListOf(item, "abilities", path, 0, Abilities.MaxLearned, Id);
        Check(learned.All(repertoire.Abilities.ContainsKey) && learned.Distinct(StringComparer.Ordinal).Count() == learned.Count, "learned abilities");
        (string Ability, int Index) last = ("", -1);
        var effects = ListOf(item, "effects", path, 0, Abilities.MaxAbilities * Abilities.MaxEffects, (entry, at) =>
        {
            Require(entry, at, "ability", "index", "source", "stacks", "attack", "next", "until");
            long Value(string name, long minimum, long maximum) => Integer(entry.GetProperty(name), $"{at}/{name}", minimum, maximum);
            var id = Id(entry.GetProperty("ability"), $"{at}/ability");
            // Um efeito vem de uma habilidade ou, no 0.8.0, de um consumível; os dois catálogos não repetem ids.
            var specs = repertoire.Abilities.TryGetValue(id, out var ability) ? ability.Effects
                : wares is not null && wares.Types.TryGetValue(id, out var type) ? type.Effects : [];
            Check(specs.Count > 0, "effect ability");
            var position = (int)Value("index", 0, specs.Count - 1);
            var order = string.CompareOrdinal(last.Ability, id);
            Check(specs[position].Lasting && (order < 0 || (order == 0 && last.Index < position)), "effect order");
            last = (id, position);
            var (spec, source) = (specs[position], Id(entry.GetProperty("source"), $"{at}/source"));
            Check(entities.Any(e => e.Id == source && (e.Kind != entities[index].Kind) == spec.Harmful), "effect source");
            Check(ability is not null || source == entities[index].Id, "an item only affects its user");
            var dot = spec.Kind == EffectKind.Dot;
            return new ActiveEffect(id, position, spec, source, (int)Value("stacks", 1, spec.Stacks), Value("attack", 0, dot ? long.MaxValue : 0),
                dot ? Value("next", tick, checked(tick + spec.Period)) : Value("next", 0, 0), Value("until", tick, checked(tick + spec.Duration)));
        });
        return entities[index] with { Abilities = learned, Effects = effects };
    }

    /// <summary>
    /// As instâncias de uma origem (LOTE-048-A): do catálogo, cada uma com identidade própria já emitida, num lugar só seu que ela
    /// pode ocupar, em quantidade válida e na ordem canônica.
    /// </summary>
    private static Inventory ReadInventory(Wares wares, Combatant owner, JsonElement item, long tick, string path)
    {
        Require(item, path, "capacity", "minted", "readyAt", "items");
        var capacity = owner.Belongings!.Capacity;
        Integer(item.GetProperty("capacity"), $"{path}/capacity", capacity, capacity);
        var minted = Integer(item.GetProperty("minted"), $"{path}/minted", 0, 999_999_999_999_999_999);
        var holdings = ListOf(item, "items", path, 0, Belongings.MaxCapacity + Belongings.MaxSlots, (entry, at) =>
        {
            Require(entry, at, "uid", "item", "quantity", "slot", "space");
            var uid = ScenarioCodecV3.Uid(entry.GetProperty("uid"), $"{at}/uid");
            var id = Id(entry.GetProperty("item"), $"{at}/item");
            Check(wares.Types.ContainsKey(id), "unknown item");
            var type = wares.Types[id];
            Check(uid.StartsWith(owner.Id + ":", StringComparison.Ordinal) && long.Parse(uid.AsSpan(owner.Id.Length + 1), CultureInfo.InvariantCulture) <= minted, "item identity");
            var quantity = (int)Integer(entry.GetProperty("quantity"), $"{at}/quantity", 1, type.Stack);
            if (entry.GetProperty("slot").ValueKind == JsonValueKind.Null)
            {
                return new Holding(new ItemInstance(uid, id, quantity), ItemPlace.Bag((int)Integer(entry.GetProperty("space"), $"{at}/space", 0, capacity - 1)));
            }

            var slot = Id(entry.GetProperty("slot"), $"{at}/slot");
            Check(entry.GetProperty("space").ValueKind == JsonValueKind.Null && wares.Slots.TryGetValue(slot, out var place) && place.Accepts == type.Fits, "equipment");
            return new Holding(new ItemInstance(uid, id, quantity), ItemPlace.On(slot));
        });
        var inventory = new Inventory(capacity, minted, Integer(item.GetProperty("readyAt"), $"{path}/readyAt", 0, checked(tick + wares.Interval)), holdings);
        Check(holdings.Select(h => h.Instance.Uid).Distinct(StringComparer.Ordinal).Count() == holdings.Count && holdings.Select(h => h.Place).Distinct().Count() == holdings.Count,
            "duplicated item");
        Check(inventory.Change([], []).Holdings.SequenceEqual(holdings), "item order");
        return inventory;
    }

    /// <summary>Estado comportamental de uma origem, com os invariantes que ligam a ele a vida da entidade.</summary>
    private static Mind? ReadMind(Behaviour? config, Combatant combatant, JsonElement item, long tick, string path)
    {
        if (config is null)
        {
            Check(item.ValueKind == JsonValueKind.Null, "an entity without behaviour has no mind");
            return null;
        }

        Require(item, path, "profile", "mode", "until", "goalX", "goalY", "wayX", "wayY", "seen", "calm", "lastX", "lastY", "stalls");
        Check(item.GetProperty("profile").ValueEquals(config.Profile.ToString().ToLowerInvariant()), "profile");
        long Value(string name, long minimum, long maximum) => Integer(item.GetProperty(name), $"{path}/{name}", minimum, maximum);
        var named = OneOf(item.GetProperty("mode"), $"{path}/mode", "idle", "patrol", "chase", "attack", "return", "defeated", "respawn");
        var mode = Enum.Parse<Mode>(named, ignoreCase: true);
        Check(combatant.Alive == (mode is not (Mode.Defeated or Mode.Respawn)), "mode does not match the life of the entity");
        var far = (long)Simulation.MaxWorldSide * Motion.Unit;
        var later = checked(tick + ScenarioCodecV3.MaxTicks);
        return new Mind(mode, Value("until", 0, later), Value("goalX", -far, 2 * far), Value("goalY", -far, 2 * far),
            Value("wayX", -far, 2 * far), Value("wayY", -far, 2 * far), Value("seen", 0, later), Value("calm", 0, later),
            Value("lastX", 0, far), Value("lastY", 0, far), (int)Value("stalls", 0, int.MaxValue));
    }

    private static void State(Utf8JsonWriter writer, string name, SpatialRules rules, SpatialState state)
    {
        writer.WriteStartObject(name);
        writer.WriteNumber("tick", state.Tick);
        ResultCodecV3.Entities(writer, rules, state);
        writer.WriteEndObject();
    }

    private static void Check(bool condition, string what)
    {
        if (!condition)
        {
            throw new SaveFormatException(false, $"inconsistent save: {what}");
        }
    }
}
