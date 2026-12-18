using Rea.Core.Rpg;

namespace Rea.Core.Spatial;

// LOTE-045-A (EXPERIMENTAL, somente dados sintéticos): movimento espacial contínuo em ticks fixos.
// Tudo em inteiros: 1 metro (1 célula da grade antiga) = 1.000.000 unidades. O Core não conhece relógio;
// "30 ticks por segundo" só converte velocidade em deslocamento por tick.

/// <summary>
/// Parâmetros EXPERIMENTAIS do cenário, que não são fórmulas oficiais: <see cref="Recovery"/>, ticks entre duas
/// ações da mesma entidade; <see cref="Reach"/>, folga somada ao alcance (em metros) na distância euclidiana.
/// </summary>
public sealed record SimulationSettings(int Recovery, long Reach);

public sealed record SpatialRules(Rules Combat, SimulationSettings Settings);

/// <summary>
/// Posição e intenção de uma entidade. <see cref="RestX"/> e <see cref="RestY"/> guardam a fração de unidade ainda
/// não percorrida, em 1/<see cref="Motion.Divisor"/>, sempre em [0, Divisor): a representação é única e o movimento
/// não acumula erro. <see cref="Z"/> (altura) é sempre 0 no LOTE-045-A.
/// </summary>
public sealed record Body(
    long X,
    long Y,
    long Z,
    long RestX,
    long RestY,
    int Heading,
    bool Moving,
    long Speed,
    long ReadyAt);

/// <summary>Estado completo entre dois ticks; <see cref="Bodies"/> segue a ordem de <see cref="Combatants"/>.</summary>
public sealed record SpatialState(long Tick, ulong Random, IReadOnlyList<Combatant> Combatants, IReadOnlyList<Body> Bodies);

/// <summary>Posição inicial e velocidade (unidades por segundo) de uma entidade do cenário.</summary>
public sealed record BodySpec(long X, long Y, long Speed);

/// <summary>Comando aplicado quando o estado está em <see cref="Tick"/>, antes do movimento desse tick.</summary>
public sealed record TimedCommand(long Tick, RpgCommand Command);

/// <summary>Anda na direção <see cref="Heading"/> até outra intenção.</summary>
public sealed record Steer(string EntityId, int Heading) : RpgCommand(EntityId);

public sealed record Stop(string EntityId) : RpgCommand(EntityId);

/// <summary><see cref="Combat"/> traz catálogo, mundo e entidades; seus comandos e coordenadas não são usados.</summary>
public sealed record SpatialScenario(
    RpgScenario Combat,
    SimulationSettings Settings,
    IReadOnlyList<BodySpec> Bodies,
    long Ticks,
    IReadOnlyList<TimedCommand> Commands);
