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

/// <summary>
/// LOTE-045-B (EXPERIMENTAL): superfície do terreno, um retângulo [X0,X1)×[Y0,Y1) em unidades. A altura é a de
/// <see cref="H0"/> em toda a superfície (<see cref="Slope"/> = 0) ou vai linearmente de <see cref="H0"/> a
/// <see cref="H1"/> ao longo de x (1) ou de y (2), com divisão que arredonda para −∞.
/// </summary>
public sealed record Surface(long X0, long Y0, long X1, long Y1, int Slope, long H0, long H1);

/// <summary>Geometria do mundo, versionada e sem apresentação: altura-base e superfícies; vale a mais alta em cada ponto.</summary>
public sealed record Terrain(string Id, string Version, long Base, IReadOnlyList<Surface> Surfaces);

/// <summary>
/// Parâmetros físicos EXPERIMENTAIS (não são fórmulas oficiais). Velocidades verticais em unidades/tick e gravidade em
/// unidades/tick². <see cref="Radius"/> é a meia-largura da base quadrada do corpo. <see cref="MaxGradient"/> é a maior
/// inclinação de rampa caminhável, em milésimos (1000 = 45°); uma rampa mais íngreme só deixa subir até a altura dos pés.
/// </summary>
public sealed record Physics(long Gravity, long JumpSpeed, long MaxFall, long StepUp, long StepDown, long Radius, long MaxGradient);

/// <summary><see cref="Terrain"/> e <see cref="Physics"/> só existem nos cenários 0.4.0; sem eles vale o LOTE-045-A, inalterado.</summary>
/// <remarks><see cref="Armory"/> (LOTE-047-A) só existe no 0.6.0: com ele, o ataque tem fases (<c>Combat.cs</c>).</remarks>
public sealed record SpatialRules(Rules Combat, SimulationSettings Settings, Terrain? Terrain = null, Physics? Physics = null, Autonomy? Autonomy = null,
    Armory? Armory = null, Repertoire? Repertoire = null, Rewards? Rewards = null, Lore? Lore = null, Vitality? Vitality = null,
    Training? Training = null, Commerce? Commerce = null, TravelRules? Travel = null, Workshop? Crafting = null)
{
    /// <summary>
    /// LOTE055-B-R3: sem <see cref="Navigation.Recover"/>, como no LOTE055-A. Só <see cref="Field.RunWithoutRecovery"/> liga, para
    /// reproduzir um save daquela versão; não vem do cenário, não é gravado e nenhuma sessão em jogo o usa.
    /// </summary>
    internal bool WithoutRecovery { get; init; }
}

/// <summary>
/// Posição e intenção de uma entidade. <see cref="RestX"/> e <see cref="RestY"/> guardam a fração de unidade ainda
/// não percorrida, em 1/<see cref="Motion.Divisor"/>, sempre em [0, Divisor): a representação é única e o movimento
/// não acumula erro. <see cref="Z"/> (altura dos pés) é sempre 0 sem terreno (0.3.0); com terreno (0.4.0), <see cref="Vz"/> e <see cref="Grounded"/> descrevem o movimento vertical.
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
    long ReadyAt,
    long Vz = 0,
    bool Grounded = true);

/// <summary>
/// Estado completo entre dois ticks; <see cref="Bodies"/> segue a ordem de <see cref="Combatants"/>. <see cref="Minds"/>
/// (LOTE-046-C, só a partir do 0.5.0) segue a mesma ordem, com nulo em quem não tem comportamento; <see cref="Fighters"/>
/// (LOTE-047-A, só no 0.6.0) também, com um para cada entidade. <see cref="Drops"/> (LOTE-048-B, só no 0.9.0) é o que está no
/// chão, do mais antigo ao mais novo, e <see cref="Dropped"/> o último número usado nos identificadores deles.
/// </summary>
public sealed record SpatialState(long Tick, ulong Random, IReadOnlyList<Combatant> Combatants, IReadOnlyList<Body> Bodies, IReadOnlyList<Mind?>? Minds = null,
    IReadOnlyList<Fighter>? Fighters = null, IReadOnlyList<Drop>? Drops = null, long Dropped = 0);

/// <summary>Posição inicial e velocidade (unidades por segundo) de uma entidade do cenário.</summary>
public sealed record BodySpec(long X, long Y, long Speed);

/// <summary>Comando aplicado quando o estado está em <see cref="Tick"/>, antes do movimento desse tick.</summary>
public sealed record TimedCommand(long Tick, RpgCommand Command);

/// <summary>Anda na direção <see cref="Heading"/> até outra intenção.</summary>
public sealed record Steer(string EntityId, int Heading) : RpgCommand(EntityId);

public sealed record Stop(string EntityId) : RpgCommand(EntityId);

/// <summary>LOTE-045-B: salta se estiver no chão. Não depende do intervalo entre ações, então não conflita com o combate.</summary>
public sealed record Jump(string EntityId) : RpgCommand(EntityId);

/// <summary>LOTE-047-A (só no 0.6.0): ordem de atacar o alvo escolhido com <see cref="AttackId"/>, aproximando-se se preciso.</summary>
public sealed record Engage(string EntityId, string AttackId) : RpgCommand(EntityId);

/// <summary>LOTE-047-B (só no 0.7.0): usar a habilidade uma vez, aproximando-se do alvo escolhido se preciso.</summary>
public sealed record Invoke(string EntityId, string AbilityId) : RpgCommand(EntityId);

/// <summary>LOTE-047-A (a partir do 0.6.0): desiste da ordem e da preparação. Sem nada a cancelar, não faz nada.</summary>
public sealed record Cancel(string EntityId) : RpgCommand(EntityId);

/// <summary><see cref="Combat"/> traz catálogo, mundo e entidades; seus comandos e coordenadas não são usados.</summary>
public sealed record SpatialScenario(
    RpgScenario Combat,
    SimulationSettings Settings,
    IReadOnlyList<BodySpec> Bodies,
    long Ticks,
    IReadOnlyList<TimedCommand> Commands,
    Terrain? Terrain = null,
    Physics? Physics = null,
    IReadOnlyList<Behaviour?>? Behaviours = null,
    IReadOnlyList<AttackProfile>? Attacks = null,
    IReadOnlyList<IReadOnlyList<string>>? Armed = null,
    AbilityCatalog? Abilities = null,
    IReadOnlyList<IReadOnlyList<string>>? Learned = null,
    ItemCatalog? Items = null,
    IReadOnlyList<InventorySpec>? Stored = null,
    LootSpec? Loot = null,
    LoreSpec? Lore = null,
    VitalitySpec? Vitality = null,
    TrainerSpec? Trainer = null,
    MerchantSpec? Merchant = null,
    TravelSpec? Travel = null,
    CraftingSpec? Crafting = null);
