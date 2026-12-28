using Rea.Core.Rpg;

namespace Rea.Core.Spatial;

// LOTE055-A (EXPERIMENTAL, somente dados sintéticos): o personagem vai sozinho até um ponto do terreno. Usa a rota, as
// colisões e a detecção de travamento das criaturas (Navigation.Next); tudo em inteiros, sem relógio e sem sorteio.

/// <summary>
/// O bloco <c>travel</c> do cenário 0.16.0 e do 0.17.0. <see cref="Extended"/> (LOTE058) vem da versão do cenário, não do
/// bloco: tetos maiores, e uma busca que esgota o orçamento é dita como tal, não como falta de rota.
/// </summary>
public sealed record TravelSpec(string Id, string Version, long Range, int Search, bool Extended = false);

/// <summary>Limites experimentais: até que distância um destino é aceito e quantas células cada busca de rota pode abrir.</summary>
public sealed record TravelRules(long Range, int Search, bool Extended = false);

/// <summary>
/// A viagem de um personagem até (<see cref="X"/>, <see cref="Y"/>). <see cref="WayX"/>: próximo ponto da rota (−1 = nenhum).
/// <see cref="LastX"/> e <see cref="Stalls"/> detectam travamento (−1 = ainda sem medida). <see cref="Held"/>: veio de um
/// carregamento e espera a confirmação; não anda.
/// </summary>
public sealed record Journey(long X, long Y, long WayX, long WayY, long LastX, long LastY, int Stalls, bool Held)
{
    public static Journey To(long x, long y) => new(x, y, -1, -1, -1, -1, 0, false);
}

/// <summary>Ir até um ponto do terreno, em unidades. Um destino recusado não altera a ordem anterior.</summary>
public sealed record MoveTo(string EntityId, long X, long Y) : RpgCommand(EntityId);

/// <summary>Autoriza a retomada da viagem suspensa por um carregamento.</summary>
public sealed record ResumeTravel(string EntityId) : RpgCommand(EntityId);

/// <summary>Começou, ou recomeçou, a ida até o ponto.</summary>
public sealed record TravelStarted(long Tick, string EntityId, long X, long Y) : RpgEvent(Tick, EntityId);

/// <summary>A ida acabou: <c>arrived</c>, <c>cancelled</c>, <c>unreachable</c> ou, só no 0.17.0, <c>exhausted</c>.</summary>
public sealed record TravelEnded(long Tick, string EntityId, long X, long Y, string Reason) : RpgEvent(Tick, EntityId);

/// <summary>
/// Um carregamento deixou a viagem esperando a confirmação. <see cref="Problem"/>: por que ela seria recusada agora (nulo:
/// pode retomar). Não faz parte da reprodução de um segmento: o estado suspenso já é a origem dele.
/// </summary>
public sealed record TravelHeld(long Tick, string EntityId, long X, long Y, RpgError? Problem) : RpgEvent(Tick, EntityId);

public static class Travel
{
    public const long MinRange = Motion.Unit;

    /// <summary>Teto experimental do destino: o mesmo da perseguição (30 m).</summary>
    public const long MaxRange = Combat.PursuitLimit;
    public const int MinSearch = 64;

    /// <summary>Teto experimental de células por busca (4.000).</summary>
    public const int MaxSearch = Combat.SearchLimit;

    /// <summary>LOTE058: teto experimental do destino no 0.17.0 (80 m). Só a viagem; ataque, coleta e criaturas têm os deles.</summary>
    public const long MaxExtendedRange = 80 * Motion.Unit;

    /// <summary>
    /// LOTE058: teto experimental de células por busca no 0.17.0 (8.000). No Vale cabe a maior área que se percorre; numa região
    /// maior, uma busca pode esgotá-lo sem provar que não há caminho.
    /// </summary>
    public const int MaxExtendedSearch = 8_000;

    internal static TravelRules Load(TravelSpec spec) =>
        spec.Range >= MinRange && spec.Range <= (spec.Extended ? MaxExtendedRange : MaxRange)
        && spec.Search >= MinSearch && spec.Search <= (spec.Extended ? MaxExtendedSearch : MaxSearch)
            ? new TravelRules(spec.Range, spec.Search, spec.Extended)
            : throw new RpgViolation(RpgError.InvalidDefinition, "/travel");

    /// <summary>
    /// Por que (<paramref name="x"/>, <paramref name="y"/>) não serve de destino agora, nesta ordem: fora do mundo, longe
    /// demais, ocupado (terreno, entidade viva ou NPC) ou sem rota dentro do limite; no 0.17.0, se alguma busca parou no
    /// limite, é <see cref="RpgError.SearchExhausted"/>, porque nada provou que não há caminho. Nulo: serve.
    /// </summary>
    public static RpgError? Problem(SpatialRules rules, SpatialState state, int at, long x, long y)
    {
        ArgumentNullException.ThrowIfNull(rules);
        ArgumentNullException.ThrowIfNull(state);
        if (!Field.Inside(rules.Combat.World, x, y))
        {
            return RpgError.DestinationBlocked;
        }

        var body = state.Bodies[at];
        var z = Ground.Support(rules.Terrain!, x, y, rules.Physics!.Radius);
        if (!Combat.Within(body, body with { X = x, Y = y, Z = z }, rules.Travel!.Range))
        {
            return RpgError.OutOfRange;
        }

        if (!Ground.Free(rules, state.Combatants, state.Bodies, at, x, y, z))
        {
            return RpgError.DestinationBlocked;
        }

        var report = rules.Travel.Extended ? new SearchReport() : null;
        return Way(rules, state, at, x, y, report) is not null ? null
            : report is { Exhausted: true } ? RpgError.SearchExhausted : RpgError.NoRoute;
    }

    /// <summary>
    /// Restaurar não é retomar: toda viagem carregada para, e só <see cref="ResumeTravel"/> a solta. Sem viagem andando,
    /// devolve o mesmo estado.
    /// </summary>
    public static (SpatialState State, IReadOnlyList<RpgEvent> Events) Hold(SpatialRules rules, SpatialState state)
    {
        ArgumentNullException.ThrowIfNull(rules);
        ArgumentNullException.ThrowIfNull(state);
        var events = new List<RpgEvent>();
        if (rules.Travel is null)
        {
            return (state, events);
        }

        for (var i = 0; i < state.Combatants.Count; i++)
        {
            if (state.Fighters![i].Travel is not { } journey || !state.Combatants[i].Alive)
            {
                continue;
            }

            if (!journey.Held)
            {
                state = Stopped(Set(state, i, Journey.To(journey.X, journey.Y) with { Held = true }), i);
            }

            events.Add(new TravelHeld(state.Tick, state.Combatants[i].Id, journey.X, journey.Y, Problem(rules, state, i, journey.X, journey.Y)));
        }

        return (state, events);
    }

    /// <summary>
    /// Um destino aceito substitui o anterior, o ataque, a habilidade pendente e a coleta. Repetir o mesmo destino, já a
    /// caminho, não muda nada.
    /// </summary>
    internal static (SpatialState State, IReadOnlyList<RpgEvent> Events) Start(SpatialRules rules, SpatialState state, int at, MoveTo command, string path)
    {
        if (state.Combatants[at].Kind != Kind.Character)
        {
            throw new RpgViolation(RpgError.InvalidTarget, $"{path}/entity");
        }

        if (state.Fighters![at].Travel is { Held: false } old && old.X == command.X && old.Y == command.Y)
        {
            return (state, []);
        }

        if (Problem(rules, state, at, command.X, command.Y) is { } problem)
        {
            throw new RpgViolation(problem, path);
        }

        var (calm, events) = Combat.Interrupt(Set(state, at, null), at, "cancelled");
        events.Add(new TravelStarted(state.Tick + 1, command.EntityId, command.X, command.Y));
        return (Set(calm, at, Journey.To(command.X, command.Y)), events);
    }

    /// <summary>Revalida e solta a viagem suspensa; recusada, ela continua suspensa.</summary>
    internal static (SpatialState State, IReadOnlyList<RpgEvent> Events) Resume(SpatialRules rules, SpatialState state, int at, string path)
    {
        if (state.Fighters![at].Travel is not { Held: true } journey)
        {
            throw new RpgViolation(RpgError.NothingToResume, path);
        }

        if (Problem(rules, state, at, journey.X, journey.Y) is { } problem)
        {
            throw new RpgViolation(problem, path);
        }

        return (Set(state, at, journey with { Held = false }),
            [new TravelStarted(state.Tick + 1, state.Combatants[at].Id, journey.X, journey.Y)]);
    }

    /// <summary>Desiste da viagem, se há uma, e para o corpo.</summary>
    internal static SpatialState Cancel(SpatialState state, int at, List<RpgEvent> events) =>
        state.Fighters?[at].Travel is null ? state : End(state, at, "cancelled", events);

    /// <summary>Conduz quem está viajando, depois das ordens de ataque e da coleta e antes do movimento.</summary>
    internal static SpatialState Pursue(SpatialRules rules, SpatialState state, List<RpgEvent> events)
    {
        if (rules.Travel is null)
        {
            return state;
        }

        for (var i = 0; i < state.Combatants.Count; i++)
        {
            if (state.Fighters![i].Travel is { Held: false } journey && state.Combatants[i].Alive && state.Bodies[i].Grounded)
            {
                state = Pursue(rules, state, i, journey, events);
            }
        }

        return state;
    }

    private static SpatialState Pursue(SpatialRules rules, SpatialState state, int i, Journey journey, List<RpgEvent> events)
    {
        var body = state.Bodies[i];
        if (Reached(body, journey.X, journey.Y))
        {
            return End(state, i, "arrived", events);
        }

        var think = (state.Tick + i) % Behaviours.ThinkTicks == 0;
        if (think)
        {
            // Esperar sem rota também conta: as tentativas são limitadas.
            var stuck = Behaviours.Stuck(body with { Moving = body.Moving || journey.WayX < 0 }, journey.LastX, journey.LastY);
            journey = journey with { LastX = body.X, LastY = body.Y, Stalls = stuck ? journey.Stalls + 1 : 0 };
            if (journey.Stalls >= Behaviours.MaxStalls)
            {
                return End(state, i, GiveUp(rules, state, i, journey), events);
            }

            if (journey.Stalls > 1)
            {
                journey = journey with { WayX = -1, WayY = -1 };
            }
        }

        // A rota que serve é mantida: só se refaz ao chegar ao ponto dela, ao travar ou, sem rota, a cada decisão.
        if (journey.WayX < 0 ? think || journey.LastX < 0 : Reached(body, journey.WayX, journey.WayY))
        {
            var way = Way(rules, state, i, journey.X, journey.Y);
            journey = journey with { WayX = way?.X ?? -1, WayY = way?.Y ?? -1 };
        }

        body = journey.WayX < 0
            ? body with { Moving = false }
            : body with { Moving = true, Heading = Behaviours.Toward(journey.WayX - body.X, journey.WayY - body.Y) };
        return Set(state, i, journey) with { Bodies = Combat.With(state.Bodies, i, body) };
    }

    /// <summary>A três quartos de um passo (no mínimo 6 cm) do ponto, em cada eixo: ninguém fica indo e voltando.</summary>
    private static bool Reached(Body body, long x, long y)
    {
        var near = Math.Max(60_000, body.Speed / Motion.TickRate * 3 / 4);
        return Math.Abs(body.X - x) <= near && Math.Abs(body.Y - y) <= near;
    }

    /// <summary>
    /// LOTE058: por que a ida foi abandonada depois das tentativas. Só o 0.17.0 pergunta de novo, e só quando ficou sem rota; o
    /// resultado depende só do estado, sem campo novo.
    /// </summary>
    private static string GiveUp(SpatialRules rules, SpatialState state, int i, Journey journey)
    {
        if (!rules.Travel!.Extended || journey.WayX >= 0)
        {
            return "unreachable";
        }

        var report = new SearchReport();
        return Way(rules, state, i, journey.X, journey.Y, report) is null && report.Exhausted ? "exhausted" : "unreachable";
    }

    /// <summary>O próximo ponto até o destino; nulo se não há caminho, nem saindo de uma beira (<see cref="Navigation.Recover"/>).</summary>
    private static (long X, long Y)? Way(SpatialRules rules, SpatialState state, int i, long x, long y, SearchReport? report = null)
    {
        var body = state.Bodies[i];
        var others = Behaviours.Others(state.Combatants, state.Bodies, i, -1);
        var limit = rules.Travel!.Search;
        return Navigation.Route(rules, others, body.X, body.Y, x, y, null, limit, report: report)
            ?? Navigation.Recover(rules, others, body.X, body.Y, x, y, null, limit, report);
    }

    private static SpatialState End(SpatialState state, int i, string reason, List<RpgEvent> events)
    {
        var journey = state.Fighters![i].Travel!;
        events.Add(new TravelEnded(state.Tick + 1, state.Combatants[i].Id, journey.X, journey.Y, reason));
        return Stopped(Set(state, i, null), i);
    }

    private static SpatialState Set(SpatialState state, int at, Journey? journey) =>
        state with { Fighters = Combat.With(state.Fighters!, at, state.Fighters![at] with { Travel = journey }) };

    private static SpatialState Stopped(SpatialState state, int at) =>
        state with { Bodies = Combat.With(state.Bodies, at, state.Bodies[at] with { Moving = false }) };
}
