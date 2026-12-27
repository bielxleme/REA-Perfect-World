using System.Text;
using System.Text.Json.Nodes;
using Rea.Core.Rpg;
using Rea.Core.Spatial;

namespace Rea.Contracts;

/// <summary>Save 0.1.0 (grade) de onde uma sessão foi migrada; o original não é alterado.</summary>
public sealed record MigrationSource(string Version, string Slot, long Revision, string Sha256);

/// <summary>
/// Sessão espacial em andamento, dividida em segmentos: guarda o estado de origem do segmento, os comandos desde
/// ele e o estado atual. Reproduzir os comandos a partir da origem dá o estado atual, byte a byte. Quando o
/// segmento enche, o estado atual vira a origem do próximo (<see cref="Roll"/>); a simulação não percebe.
/// </summary>
public sealed class SpatialSession
{
    /// <summary>Teto de eventos que abre um novo segmento; um tick pode passar dele, dentro do limite do contrato.</summary>
    public const int RollEvents = 10_000;

    /// <summary>
    /// LOTE-048-B-R2: teto de drops × ticks num segmento. Salvar e carregar refazem o segmento, e cada tick olha o chão inteiro:
    /// com o chão muito cheio o segmento fecha mais cedo (10.000 drops: 2.700 ticks). Até 1.000 drops, vale o de sempre.
    /// </summary>
    public const long RollGround = 27_000_000;

    private readonly byte[] _definition;
    private readonly List<TimedCommand> _commands;
    private readonly List<RpgEvent> _events;

    internal SpatialSession(byte[] definition, SpatialScenario scenario, SpatialRules rules, SpatialState origin, SpatialState state,
        int segment, MigrationSource? migratedFrom, List<TimedCommand> commands, List<RpgEvent> events)
    {
        (_definition, Scenario, Rules, Origin, State) = (definition, scenario, rules, origin, state);
        (Segment, MigratedFrom, _commands, _events) = (segment, migratedFrom, commands, events);
    }

    /// <summary>Cenário 0.3.0 sem comandos: mundo, catálogo e estado inicial.</summary>
    public ReadOnlyMemory<byte> Definition => _definition;

    public SpatialScenario Scenario { get; }

    public SpatialRules Rules { get; }

    public SpatialState Origin { get; private set; }

    public SpatialState State { get; private set; }

    public int Segment { get; private set; }

    public MigrationSource? MigratedFrom { get; }

    public IReadOnlyList<TimedCommand> Commands => _commands;

    public IReadOnlyList<RpgEvent> Events => _events;

    public static SpatialSession Start(ReadOnlyMemory<byte> scenario, IFormulaSet? formulas = null)
    {
        var parsed = ScenarioCodecV3.Parse(scenario);
        if (parsed.Commands.Count != 0 || parsed.Ticks != 0)
        {
            throw new ContractViolation("SCENARIO_HAS_COMMANDS", "/commands");
        }

        var (rules, state) = Field.Start(parsed, formulas);
        return new SpatialSession(Canonical(scenario), parsed, rules, state, state, 0, null, [], []);
    }

    /// <summary>Aplica um comando no tick atual e o registra; recusado, lança e nada muda.</summary>
    public IReadOnlyList<RpgEvent> Apply(RpgCommand command)
    {
        ArgumentNullException.ThrowIfNull(command);
        var (state, events) = Field.Apply(Rules, State, command, _commands.Count);
        _commands.Add(new TimedCommand(State.Tick, command));
        State = state;
        _events.AddRange(events);
        return events;
    }

    /// <summary>Fecha o tick; devolve o que as criaturas com comportamento fizeram (LOTE-046-C).</summary>
    public IReadOnlyList<RpgEvent> Tick()
    {
        var events = new List<RpgEvent>();
        State = Field.Advance(Rules, State, events);
        _events.AddRange(events);
        return events;
    }

    /// <summary>Abre outro segmento se mais <paramref name="ticks"/> ticks e <paramref name="commands"/> comandos não couberem neste.</summary>
    public bool RollIfNeeded(int ticks, int commands)
    {
        var span = Rules.Rewards is { Capacity: > 0 } && State.Drops!.Count > 0
            ? Math.Min(ScenarioCodecV3.MaxTicks, RollGround / State.Drops.Count) : ScenarioCodecV3.MaxTicks;
        if (State.Tick - Origin.Tick + ticks <= span && _commands.Count + commands <= ScenarioCodecV3.MaxCommands
            && _events.Count < RollEvents)
        {
            return false;
        }

        Roll();
        return true;
    }

    /// <summary>
    /// LOTE055-A: quem carrega para jogar chama isto. A viagem restaurada para e espera <see cref="ResumeTravel"/>; o estado
    /// suspenso abre um segmento, para a reprodução continuar exata. Sem viagem, nada muda. Ler um save, sozinho, só restaura.
    /// </summary>
    public IReadOnlyList<RpgEvent> HoldTravel()
    {
        var (held, events) = Travel.Hold(Rules, State);
        if (!ReferenceEquals(held, State))
        {
            Roll();
            Origin = State = held;
        }

        return events;
    }

    public void Roll()
    {
        if (_commands.Count > 0 && _commands[^1].Tick == State.Tick)
        {
            throw new InvalidOperationException("a segment only closes between ticks");
        }

        Origin = State;
        Segment = checked(Segment + 1);
        _commands.Clear();
        _events.Clear();
    }

    /// <summary>Documento <c>rea.result 0.3.0</c> do estado atual, com os eventos deste segmento.</summary>
    public byte[] Result() => ResultCodecV3.Ok(Rules, State, _events);

    /// <summary>Resultado de reproduzir, pelo Core, os comandos deste segmento a partir da origem.</summary>
    public byte[] Replay()
    {
        var events = new List<RpgEvent>();
        var state = Field.Run(Rules, Origin, _commands, State.Tick, events);
        return ResultCodecV3.Ok(Rules, state, events);
    }

    /// <summary>O documento em forma compacta, para comparar cenários.</summary>
    private static byte[] Canonical(ReadOnlyMemory<byte> document) =>
        Encoding.UTF8.GetBytes(JsonNode.Parse(document.Span)!.ToJsonString());
}
