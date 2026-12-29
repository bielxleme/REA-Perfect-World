using System.Text.Json;
using Rea.Core;
using Rea.Core.Rpg;
using Rea.Core.Spatial;
using static Rea.Contracts.JsonRead;

namespace Rea.Contracts;

/// <summary>Pedido <c>advance</c> do <c>rea.client 0.3.0</c>: ticks a simular a partir de <see cref="From"/>.</summary>
public sealed record AdvanceRequest(long From, int Ticks, IReadOnlyList<TimedCommand> Commands);

/// <summary>
/// Leitura estrita e escrita de <c>contracts/scenario-0.3.schema.json</c> (LOTE-045-A, EXPERIMENTAL): espaço
/// contínuo em inteiros, ticks fixos e comandos com tick. Os contratos 0.1.0 e 0.2.0 não mudam.
/// </summary>
public static class ScenarioCodecV3
{
    public const string Version = "0.3.0";

    /// <summary>LOTE-045-B (EXPERIMENTAL): o 0.3.0 mais <c>terrain</c>, <c>physics</c> e o comando <c>jump</c>.</summary>
    public const string VersionPhysics = "0.4.0";

    /// <summary>LOTE-046-C (EXPERIMENTAL): o 0.4.0 mais o bloco opcional <c>behavior</c> de cada criatura.</summary>
    public const string VersionBehaviour = "0.5.0";

    /// <summary>LOTE-047-A (EXPERIMENTAL): o 0.5.0 mais o catálogo <c>attacks</c>, os ataques de cada entidade e <c>cancel</c>.</summary>
    public const string VersionCombat = "0.6.0";

    /// <summary>LOTE-047-B (EXPERIMENTAL): o 0.6.0 mais o catálogo <c>abilities</c>, o que cada entidade aprendeu e o comando <c>ability</c>.</summary>
    public const string VersionAbilities = "0.7.0";

    /// <summary>LOTE-048-A (EXPERIMENTAL): o 0.7.0 com catálogo de itens versionado, inventário por espaços e comandos por instância.</summary>
    public const string VersionItems = "0.8.0";

    /// <summary>LOTE-048-B (EXPERIMENTAL): o 0.8.0 com as tabelas de recompensa <c>loot</c> e os comandos de coleta.</summary>
    public const string VersionLoot = "0.9.0";

    /// <summary>
    /// LOTE-048-B-R1 (EXPERIMENTAL): o 0.9.0 com drops sem prazo (<c>lifetime</c> 0), prazo opcional por criatura e o comando
    /// <c>fetch</c>, que vai até o drop.
    /// </summary>
    public const string VersionFetch = "0.10.0";

    /// <summary>
    /// LOTE-048-B-R2 (EXPERIMENTAL): o 0.10.0 com <c>loot.capacity</c>, o teto do chão persistente: sem espaço reservado, a
    /// criatura espera para ressurgir, e nada é coletado à força, descartado nem antecipado.
    /// </summary>
    public const string VersionWorld = "0.11.0";

    /// <summary>
    /// LOTE-049-A (EXPERIMENTAL): o 0.11.0 com o bloco <c>lore</c> (NPCs, diálogos e missões, só dados) e os comandos <c>talk</c>,
    /// <c>choose</c>, <c>leave</c>, <c>abandon</c> e <c>claim</c>.
    /// </summary>
    public const string VersionQuests = "0.12.0";

    /// <summary>
    /// LOTE-050-A (EXPERIMENTAL): o 0.12.0 com o bloco <c>vitality</c> (regeneração natural, retorno depois da derrota e pontos
    /// seguros) e o modificador <c>recovery</c>, que só existe nesta versão.
    /// </summary>
    public const string VersionVitality = "0.13.0";

    /// <summary>
    /// LOTE052 (EXPERIMENTAL): o 0.13.0 com o bloco <c>trainer</c> (ofertas de habilidades, só dados), a função <c>trainer</c> de um NPC,
    /// a consequência <c>learn</c> de uma opção de diálogo e o comando <c>learn</c>.
    /// </summary>
    public const string VersionTrainer = "0.14.0";

    /// <summary>
    /// LOTE053 (EXPERIMENTAL): o 0.14.0 com o bloco <c>merchant</c> (preços e itens que não se vendem, só dados), a função
    /// <c>merchant</c> de um NPC e os comandos <c>buy</c> e <c>sell</c>.
    /// </summary>
    public const string VersionMerchant = "0.15.0";

    /// <summary>
    /// LOTE055-A (EXPERIMENTAL): o 0.15.0 com o bloco <c>travel</c> (limites da viagem) e os comandos <c>move-to</c> e
    /// <c>resume-travel</c>.
    /// </summary>
    public const string VersionTravel = "0.16.0";

    /// <summary>
    /// LOTE058-A (EXPERIMENTAL): o 0.16.0 com os tetos próprios da viagem de longa distância (80 m e 8.000 células) e a busca
    /// esgotada distinta da falta de rota. O documento tem os mesmos campos.
    /// </summary>
    public const string VersionLongTravel = "0.17.0";

    /// <summary>
    /// LOTE060-A (EXPERIMENTAL): o 0.17.0 com o bloco <c>crafting</c> (receitas, só dados), a função <c>crafter</c> de um NPC e o
    /// comando <c>craft</c>.
    /// </summary>
    public const string VersionCrafting = "0.18.0";

    /// <summary>Uma fala ou o texto de uma opção (LOTE-049-A).</summary>
    public const int MaxText = 240;

    /// <summary>Versão do formato dos catálogos de habilidades, de itens e de recompensas.</summary>
    public const string VersionCatalog = "0.1.0";
    public const int MaxName = 40;
    public const int MaxDescription = 200;
    public const int MaxSurfaces = 256;
    public const int MaxBytes = 4 * 1024 * 1024;

    /// <summary>15 minutos simulados. Uma sessão mais longa é dividida em segmentos (<see cref="SpatialSession"/>).</summary>
    public const int MaxTicks = 27_000;

    /// <summary>Cabe o pior caso de um segmento: uma mudança de direção por tick, mais as ações das criaturas.</summary>
    public const int MaxCommands = 32_768;

    public const int MaxAdvanceTicks = 8;
    public const int MaxAdvanceCommands = 32;

    public static SpatialScenario Parse(ReadOnlyMemory<byte> utf8)
    {
        if (utf8.Length > MaxBytes)
        {
            throw new ContractViolation(ContractViolation.TooLarge, "");
        }

        try
        {
            using var document = JsonDocument.Parse(utf8, Options(Depth(utf8)));
            return Read(document.RootElement);
        }
        catch (Exception error) when (error is JsonException or InvalidOperationException)
        {
            throw new ContractViolation(ContractViolation.MalformedJson, "");
        }
    }

    /// <summary>Verdadeiro se o documento é JSON válido e declara uma versão desta família (0.3.0 a 0.18.0).</summary>
    public static bool Declares(ReadOnlyMemory<byte> utf8) =>
        ScenarioCodecV2.Declares(utf8, Version, MaxBytes) || ScenarioCodecV2.Declares(utf8, VersionPhysics, MaxBytes)
        || ScenarioCodecV2.Declares(utf8, VersionBehaviour, MaxBytes) || ScenarioCodecV2.Declares(utf8, VersionCombat, MaxBytes)
        || ScenarioCodecV2.Declares(utf8, VersionAbilities, MaxBytes) || ScenarioCodecV2.Declares(utf8, VersionItems, MaxBytes)
        || ScenarioCodecV2.Declares(utf8, VersionLoot, MaxBytes) || ScenarioCodecV2.Declares(utf8, VersionFetch, MaxBytes)
        || ScenarioCodecV2.Declares(utf8, VersionWorld, MaxBytes) || DeclaresQuests(utf8) || DeclaresVitality(utf8) || DeclaresTrainer(utf8) || DeclaresMerchant(utf8)
        || DeclaresTravel(utf8) || DeclaresLongTravel(utf8) || DeclaresCrafting(utf8);

    /// <summary>Profundidade máxima do JSON do 0.12.0: o bloco lore chega a 11 níveis (opção, condição, lista de estados).</summary>
    public const int LoreDepth = 12;

    /// <summary>LOTE-049-A: o documento declara 0.12.0 (lido com a profundidade do bloco lore).</summary>
    public static bool DeclaresQuests(ReadOnlyMemory<byte> utf8) => ScenarioCodecV2.Declares(utf8, VersionQuests, MaxBytes, LoreDepth);

    /// <summary>LOTE-050-A: o documento declara 0.13.0 (o bloco lore continua lá, com a mesma profundidade).</summary>
    public static bool DeclaresVitality(ReadOnlyMemory<byte> utf8) => ScenarioCodecV2.Declares(utf8, VersionVitality, MaxBytes, LoreDepth);

    /// <summary>LOTE052: o documento declara 0.14.0 (mesma profundidade).</summary>
    public static bool DeclaresTrainer(ReadOnlyMemory<byte> utf8) => ScenarioCodecV2.Declares(utf8, VersionTrainer, MaxBytes, LoreDepth);

    /// <summary>LOTE053: o documento declara 0.15.0 (mesma profundidade).</summary>
    public static bool DeclaresMerchant(ReadOnlyMemory<byte> utf8) => ScenarioCodecV2.Declares(utf8, VersionMerchant, MaxBytes, LoreDepth);

    /// <summary>LOTE055-A: o documento declara 0.16.0 (mesma profundidade).</summary>
    public static bool DeclaresTravel(ReadOnlyMemory<byte> utf8) => ScenarioCodecV2.Declares(utf8, VersionTravel, MaxBytes, LoreDepth);

    /// <summary>LOTE058-A: o documento declara 0.17.0 (mesma profundidade).</summary>
    public static bool DeclaresLongTravel(ReadOnlyMemory<byte> utf8) => ScenarioCodecV2.Declares(utf8, VersionLongTravel, MaxBytes, LoreDepth);

    /// <summary>LOTE060-A: o documento declara 0.18.0 (mesma profundidade).</summary>
    public static bool DeclaresCrafting(ReadOnlyMemory<byte> utf8) => ScenarioCodecV2.Declares(utf8, VersionCrafting, MaxBytes, LoreDepth);

    /// <summary>As versões anteriores seguem lidas com profundidade 8, como antes.</summary>
    private static int Depth(ReadOnlyMemory<byte> utf8) =>
        DeclaresQuests(utf8) || DeclaresVitality(utf8) || DeclaresTrainer(utf8) || DeclaresMerchant(utf8) || DeclaresTravel(utf8)
        || DeclaresLongTravel(utf8) || DeclaresCrafting(utf8) ? LoreDepth : 8;

    /// <summary>Corpo de <c>{"op":"advance","from":T,"ticks":n,"commands":[{"at":k,...}]}</c>; <c>at</c> é relativo a <c>from</c>.</summary>
    public static AdvanceRequest ParseAdvance(JsonElement root, bool physics = false, bool combat = false, bool abilities = false, bool items = false, bool loot = false,
        bool fetch = false, bool lore = false, bool trainer = false, bool merchant = false, bool travel = false, bool crafting = false)
    {
        Require(root, "", "op", "from", "ticks", "commands");
        var from = Integer(root.GetProperty("from"), "/from", 0, long.MaxValue - MaxAdvanceTicks);
        var ticks = (int)Integer(root.GetProperty("ticks"), "/ticks", 1, MaxAdvanceTicks);
        var commands = ListOf(root, "commands", "", 0, MaxAdvanceCommands, (item, path) => ReadCommand(item, path, "at", ticks - 1, physics, combat, abilities, items, loot, fetch, lore, trainer, merchant, travel, crafting));
        for (var i = 1; i < commands.Count; i++)
        {
            if (commands[i].Tick < commands[i - 1].Tick)
            {
                throw Invalid($"/commands/{i}/at");
            }
        }

        return new AdvanceRequest(from, ticks, [.. commands.Select(c => c with { Tick = from + c.Tick })]);
    }

    private static SpatialScenario Read(JsonElement root)
    {
        var named = root.TryGetProperty("version", out var declared) && declared.ValueKind == JsonValueKind.String ? declared.GetString() : null;
        var crafted = named == VersionCrafting; // LOTE060-A
        var far = crafted || named == VersionLongTravel; // LOTE058-A
        var walks = far || named == VersionTravel; // LOTE055-A
        var traded = walks || named == VersionMerchant; // LOTE053
        var taught = traded || named == VersionTrainer; // LOTE052
        var vital = taught || named == VersionVitality; // LOTE-050-A
        var told = vital || named == VersionQuests; // LOTE-049-A
        var persistent = told || named == VersionWorld;
        var roaming = persistent || named == VersionFetch;
        var looted = roaming || named == VersionLoot;
        var stocked = looted || named == VersionItems;
        var gifted = stocked || named == VersionAbilities;
        var fighting = gifted || named == VersionCombat;
        var behaving = fighting || named == VersionBehaviour;
        var physics = behaving || named == VersionPhysics;
        Require(root, "", ["contract", "version", "synthetic", "seed", "world", "rules", "simulation", "skills", "items", "entities", "ticks", "commands",
            .. physics ? new[] { "terrain", "physics" } : [], .. fighting ? new[] { "attacks" } : [], .. gifted ? new[] { "abilities" } : [],
            .. looted ? new[] { "loot" } : [], .. told ? new[] { "lore" } : [], .. vital ? new[] { "vitality" } : [], .. taught ? new[] { "trainer" } : [],
            .. traded ? new[] { "merchant" } : [], .. walks ? new[] { "travel" } : [], .. crafted ? new[] { "crafting" } : []]);
        Const(root, "version", crafted ? VersionCrafting : far ? VersionLongTravel : walks ? VersionTravel :traded ? VersionMerchant : taught ? VersionTrainer : vital ? VersionVitality : told ? VersionQuests : persistent ? VersionWorld : roaming ? VersionFetch : looted ? VersionLoot : stocked ? VersionItems :gifted ? VersionAbilities : fighting ? VersionCombat : behaving ? VersionBehaviour : physics ? VersionPhysics : Version);
        var simulation = root.GetProperty("simulation");
        Require(simulation, "/simulation", "tickRate", "unit", "recovery", "reach");
        Integer(simulation.GetProperty("tickRate"), "/simulation/tickRate", Motion.TickRate, Motion.TickRate);
        Integer(simulation.GetProperty("unit"), "/simulation/unit", Motion.Unit, Motion.Unit);
        var settings = new SimulationSettings(
            (int)Integer(simulation.GetProperty("recovery"), "/simulation/recovery", 0, Field.MaxRecovery),
            Integer(simulation.GetProperty("reach"), "/simulation/reach", 0, Field.MaxReach));

        var bodies = new List<BodySpec>();
        var behaviours = new List<Behaviour?>();
        var attacks = fighting ? ListOf(root, "attacks", "", 1, Combat.MaxProfiles, ReadAttack) : null;
        var armed = new List<IReadOnlyList<string>>();
        var abilities = gifted ? ReadCatalog(root.GetProperty("abilities")) : null;
        var learned = new List<IReadOnlyList<string>>();
        var items = stocked ? ReadItems(root.GetProperty("items")) : null;
        var stored = new List<InventorySpec>();
        var combat = ScenarioCodecV2.ReadCatalog(root, (item, path) =>
        {
            var declares = behaving && item.ValueKind == JsonValueKind.Object && item.TryGetProperty("behavior", out _);
            var spec = ScenarioCodecV2.ReadEntity(item, path, Motion.Unit, ["speed", .. declares ? new[] { "behavior" } : [], .. fighting ? new[] { "attacks" } : [],
                .. gifted ? new[] { "abilities" } : []], !stocked);
            if (stocked)
            {
                stored.Add(ReadInventory(item.GetProperty("inventory"), $"{path}/inventory"));
            }

            if (gifted)
            {
                learned.Add(ListOf(item, "abilities", path, 0, Abilities.MaxLearned, Id));
            }

            if (fighting)
            {
                armed.Add(ListOf(item, "attacks", path, 1, Combat.MaxKnown, Id));
            }

            behaviours.Add(declares ? ReadBehaviour(item.GetProperty("behavior"), $"{path}/behavior", spec.Kind) : null);
            bodies.Add(new BodySpec(
                Integer(item.GetProperty("x"), $"{path}/x", 0, Simulation.MaxWorldSide * Motion.Unit),
                Integer(item.GetProperty("y"), $"{path}/y", 0, Simulation.MaxWorldSide * Motion.Unit),
                Integer(item.GetProperty("speed"), $"{path}/speed", 0, Motion.MaxSpeed)));
            return spec;
        }, !stocked);

        if (!vital)
        {
            Unrecovered(abilities, items);
        }

        return new SpatialScenario(
            combat,
            settings,
            bodies,
            Integer(root.GetProperty("ticks"), "/ticks", 0, MaxTicks),
            ListOf(root, "commands", "", 0, MaxCommands, (item, path) => ReadCommand(item, path, "tick", MaxTicks - 1, physics, fighting, gifted, stocked, looted, roaming, told, taught, traded, walks, crafted)),
            physics ? ReadTerrain(root.GetProperty("terrain"), combat.World) : null,
            physics ? ReadPhysics(root.GetProperty("physics")) : null,
            behaving ? behaviours : null,
            attacks,
            fighting ? armed : null,
            abilities,
            gifted ? learned : null,
            items,
            stocked ? stored : null,
            looted ? ReadLoot(root.GetProperty("loot"), roaming, persistent) : null,
            told ? ReadLore(root.GetProperty("lore"), taught, traded, crafted) : null,
            vital ? ReadVitality(root.GetProperty("vitality")) : null,
            taught ? ReadTrainer(root.GetProperty("trainer")) : null,
            traded ? ReadMerchant(root.GetProperty("merchant")) : null,
            walks ? ReadTravel(root.GetProperty("travel"), far) : null,
            crafted ? ReadCrafting(root.GetProperty("crafting")) : null);
    }

    /// <summary>
    /// Receitas (LOTE060-A, EXPERIMENTAL): só a forma e os limites de cada campo; NPC, itens, requisitos, repetições e a economia são
    /// conferidos pelo Core (<see cref="Crafting"/>).
    /// </summary>
    private static CraftingSpec ReadCrafting(JsonElement item)
    {
        Require(item, "/crafting", "id", "version", "recipes");
        var version = OneOf(item.GetProperty("version"), "/crafting/version", VersionCatalog);
        static (string Item, int Quantity) Pile(JsonElement pile, string at)
        {
            Require(pile, at, "item", "quantity");
            return (Id(pile.GetProperty("item"), $"{at}/item"), (int)Integer(pile.GetProperty("quantity"), $"{at}/quantity", 1, Crafting.MaxQuantity));
        }

        return new CraftingSpec(Id(item.GetProperty("id"), "/crafting/id"), version, ListOf(item, "recipes", "/crafting", 1, Crafting.MaxRecipes, (recipe, path) =>
        {
            Require(recipe, path, "id", "npc", "when", "inputs", "output");
            return new Recipe(
                Id(recipe.GetProperty("id"), $"{path}/id"),
                Id(recipe.GetProperty("npc"), $"{path}/npc"),
                ListOf(recipe, "when", path, 0, Quests.MaxConditions, ReadCondition),
                ListOf(recipe, "inputs", path, 1, Crafting.MaxInputs, Pile),
                Pile(recipe.GetProperty("output"), $"{path}/output"));
        }));
    }

    /// <summary>LOTE055-A: os limites da viagem, dentro dos tetos experimentais do Core; <paramref name="far"/>: os do 0.17.0.</summary>
    private static TravelSpec ReadTravel(JsonElement item, bool far)
    {
        Require(item, "/travel", "id", "version", "range", "search");
        var version = OneOf(item.GetProperty("version"), "/travel/version", VersionCatalog);
        return new TravelSpec(Id(item.GetProperty("id"), "/travel/id"), version,
            Integer(item.GetProperty("range"), "/travel/range", Travel.MinRange, far ? Travel.MaxExtendedRange : Travel.MaxRange),
            (int)Integer(item.GetProperty("search"), "/travel/search", Travel.MinSearch, far ? Travel.MaxExtendedSearch : Travel.MaxSearch), far);
    }

    /// <summary>
    /// Catálogo dos mercadores (LOTE053, EXPERIMENTAL): só a forma e os limites de cada campo; NPC, itens, repetições e a relação entre
    /// os preços são conferidos pelo Core (<see cref="Merchants"/>).
    /// </summary>
    private static MerchantSpec ReadMerchant(JsonElement item)
    {
        Require(item, "/merchant", "id", "version", "offers", "locked");
        var version = OneOf(item.GetProperty("version"), "/merchant/version", VersionCatalog);
        return new MerchantSpec(Id(item.GetProperty("id"), "/merchant/id"), version,
            ListOf(item, "offers", "/merchant", 1, Merchants.MaxOffers, (offer, path) =>
            {
                Require(offer, path, "id", "npc", "item", "buy", "sell");
                long? Price(string name) => offer.GetProperty(name).ValueKind == JsonValueKind.Null ? null : Integer(offer.GetProperty(name), $"{path}/{name}", 1, Merchants.MaxPrice);
                return new Ware(Id(offer.GetProperty("id"), $"{path}/id"), Id(offer.GetProperty("npc"), $"{path}/npc"), Id(offer.GetProperty("item"), $"{path}/item"), Price("buy"), Price("sell"));
            }),
            ListOf(item, "locked", "/merchant", 0, Belongings.MaxTypes, (locked, path) =>
            {
                Require(locked, path, "item", "reason");
                return (Id(locked.GetProperty("item"), $"{path}/item"), OneOf(locked.GetProperty("reason"), $"{path}/reason", "bound", "quest") == "bound" ? LockReason.Bound : LockReason.Quest);
            }));
    }

    /// <summary>
    /// Ofertas dos instrutores (LOTE052, EXPERIMENTAL): só a forma e os limites de cada campo; NPC, habilidade, itens e requisitos são
    /// conferidos pelo Core (<see cref="Trainers"/>). Os requisitos têm a mesma forma dos das opções de diálogo.
    /// </summary>
    private static TrainerSpec ReadTrainer(JsonElement item)
    {
        Require(item, "/trainer", "id", "version", "offers");
        var version = OneOf(item.GetProperty("version"), "/trainer/version", VersionCatalog);
        return new TrainerSpec(Id(item.GetProperty("id"), "/trainer/id"), version, ListOf(item, "offers", "/trainer", 1, Trainers.MaxOffers, (offer, path) =>
        {
            Require(offer, path, "id", "npc", "ability", "when", "gold", "items");
            return new Offer(
                Id(offer.GetProperty("id"), $"{path}/id"),
                Id(offer.GetProperty("npc"), $"{path}/npc"),
                Id(offer.GetProperty("ability"), $"{path}/ability"),
                ListOf(offer, "when", path, 0, Quests.MaxConditions, ReadCondition),
                Integer(offer.GetProperty("gold"), $"{path}/gold", 0, Looting.MaxGoldDrop),
                ListOf(offer, "items", path, 0, Trainers.MaxItems, (pile, at) =>
                {
                    Require(pile, at, "item", "quantity");
                    return (Id(pile.GetProperty("item"), $"{at}/item"), (int)Integer(pile.GetProperty("quantity"), $"{at}/quantity", 1, Quests.MaxCount));
                }));
        }));
    }

    /// <summary>LOTE-050-A: o modificador <c>recovery</c> só existe no 0.13.0; antes dele, o valor nunca foi aceito.</summary>
    private static void Unrecovered(AbilityCatalog? abilities, ItemCatalog? items)
    {
        foreach (var (entries, prefix) in new[] { (abilities?.Entries.Select(a => a.Effects).ToList(), "/abilities/entries"), (items?.Entries.Select(i => i.Effects).ToList(), "/items/entries") })
        {
            for (var i = 0; i < (entries?.Count ?? 0); i++)
            {
                for (var k = 0; k < entries![i].Count; k++)
                {
                    if (entries[i][k].Kind is EffectKind.Buff or EffectKind.Debuff && entries[i][k].Stat == Stat.Recovery)
                    {
                        throw Invalid($"{prefix}/{i}/effects/{k}/stat");
                    }
                }
            }
        }
    }

    /// <summary>
    /// Regeneração, retorno e pontos seguros (LOTE-050-A, EXPERIMENTAL): só a forma e os limites de cada campo; o que depende do
    /// terreno, dos NPCs ou de mais de um campo é do Core (<see cref="Vitalities"/>).
    /// </summary>
    private static VitalitySpec ReadVitality(JsonElement item)
    {
        Require(item, "/vitality", "id", "version", "regeneration", "revival", "havens");
        var version = OneOf(item.GetProperty("version"), "/vitality/version", VersionCatalog);
        var regeneration = item.GetProperty("regeneration");
        Require(regeneration, "/vitality/regeneration", "interval", "life", "energy");
        var revival = item.GetProperty("revival");
        Require(revival, "/vitality/revival", "delay", "life");
        return new VitalitySpec(Id(item.GetProperty("id"), "/vitality/id"), version,
            new Regeneration(
                (int)Integer(regeneration.GetProperty("interval"), "/vitality/regeneration/interval", 1, Vitalities.MaxInterval),
                Integer(regeneration.GetProperty("life"), "/vitality/regeneration/life", 0, Vitalities.MaxAmount),
                Integer(regeneration.GetProperty("energy"), "/vitality/regeneration/energy", 0, Vitalities.MaxAmount)),
            new Revival(
                (int)Integer(revival.GetProperty("delay"), "/vitality/revival/delay", 0, Vitalities.MaxDelay),
                Integer(revival.GetProperty("life"), "/vitality/revival/life", 1, Vitalities.Permille)),
            ListOf(item, "havens", "/vitality", 1, Vitalities.MaxHavens, (haven, path) =>
            {
                Require(haven, path, "id", "name", "x", "y", "heading", "unlocked");
                var unlocked = haven.GetProperty("unlocked");
                return new HavenSpec(
                    Id(haven.GetProperty("id"), $"{path}/id"),
                    Label(haven.GetProperty("name"), $"{path}/name", MaxName),
                    Integer(haven.GetProperty("x"), $"{path}/x", 0, Simulation.MaxWorldSide * Motion.Unit),
                    Integer(haven.GetProperty("y"), $"{path}/y", 0, Simulation.MaxWorldSide * Motion.Unit),
                    (int)Integer(haven.GetProperty("heading"), $"{path}/heading", 0, Motion.Headings - 1),
                    unlocked.ValueKind switch { JsonValueKind.True => true, JsonValueKind.False => false, _ => throw Invalid($"{path}/unlocked") });
            }));
    }

    /// <summary>
    /// NPCs, diálogos e missões (LOTE-049-A, EXPERIMENTAL): só dados, com os limites de forma; nomes, ligações e o que depende de mais
    /// de um campo são do Core (<see cref="Quests"/>).
    /// </summary>
    private static LoreSpec ReadLore(JsonElement item, bool taught, bool traded, bool crafted)
    {
        Require(item, "/lore", "id", "version", "range", "npcs", "dialogues", "quests");
        var version = OneOf(item.GetProperty("version"), "/lore/version", VersionCatalog);
        return new LoreSpec(Id(item.GetProperty("id"), "/lore/id"), version,
            Integer(item.GetProperty("range"), "/lore/range", 1, Quests.MaxRange),
            ListOf(item, "npcs", "/lore", 1, Quests.MaxNpcs, (npc, path) => ReadNpc(npc, path, taught, traded, crafted)),
            ListOf(item, "dialogues", "/lore", 1, Quests.MaxDialogues, (dialogue, path) => ReadDialogue(dialogue, path, taught)),
            ListOf(item, "quests", "/lore", 0, Quests.MaxQuests, ReadQuest));
    }

    /// <summary><paramref name="taught"/>: a função <c>trainer</c> só existe a partir do 0.14.0 (LOTE052); <paramref name="traded"/>: a <c>merchant</c>, do 0.15.0 (LOTE053); <paramref name="crafted"/>: a <c>crafter</c>, do 0.18.0 (LOTE060-A).</summary>
    private static NpcSpec ReadNpc(JsonElement item, string path, bool taught, bool traded, bool crafted)
    {
        string[] roles = ["dialogue", "quests", .. taught ? new[] { "trainer" } : [], .. traded ? new[] { "merchant" } : [], .. crafted ? new[] { "crafter" } : []];
        Require(item, path, "id", "name", "roles", "x", "y", "heading", "dialogue", "visual");
        return new NpcSpec(
            Id(item.GetProperty("id"), $"{path}/id"),
            Label(item.GetProperty("name"), $"{path}/name", MaxName),
            ListOf(item, "roles", path, 1, roles.Length, (role, at) => Enum.Parse<NpcRole>(OneOf(role, at, roles), ignoreCase: true)),
            Integer(item.GetProperty("x"), $"{path}/x", 0, Simulation.MaxWorldSide * Motion.Unit),
            Integer(item.GetProperty("y"), $"{path}/y", 0, Simulation.MaxWorldSide * Motion.Unit),
            (int)Integer(item.GetProperty("heading"), $"{path}/heading", 0, Motion.Headings - 1),
            Id(item.GetProperty("dialogue"), $"{path}/dialogue"),
            Id(item.GetProperty("visual"), $"{path}/visual"));
    }

    private static Dialogue ReadDialogue(JsonElement item, string path, bool taught)
    {
        Require(item, path, "id", "nodes");
        return new Dialogue(Id(item.GetProperty("id"), $"{path}/id"), ListOf(item, "nodes", path, 1, Quests.MaxNodes, (node, at) =>
        {
            Require(node, at, "id", "text", "options");
            return new DialogueNode(Id(node.GetProperty("id"), $"{at}/id"), Label(node.GetProperty("text"), $"{at}/text", MaxText),
                ListOf(node, "options", at, 1, Quests.MaxOptions, (option, where) => ReadOption(option, where, taught)));
        }));
    }

    private static DialogueOption ReadOption(JsonElement item, string path, bool taught)
    {
        Require(item, path, "id", "text", "when", "then", "next");
        var next = item.GetProperty("next");
        return new DialogueOption(
            Id(item.GetProperty("id"), $"{path}/id"),
            Label(item.GetProperty("text"), $"{path}/text", MaxText),
            ListOf(item, "when", path, 0, Quests.MaxConditions, ReadCondition),
            ListOf(item, "then", path, 0, Quests.MaxConsequences, (then, at) =>
            {
                if (taught && then.ValueKind == JsonValueKind.Object && then.TryGetProperty("kind", out var named) && named.ValueKind == JsonValueKind.String && named.ValueEquals("learn"))
                {
                    Require(then, at, "kind", "offer"); // LOTE052
                    return new Consequence(ConsequenceKind.Learn, Id(then.GetProperty("offer"), $"{at}/offer"));
                }

                Require(then, at, "kind", "quest");
                var kind = OneOf(then.GetProperty("kind"), $"{at}/kind", "accept", "deliver", "claim");
                return new Consequence(kind == "accept" ? ConsequenceKind.Accept : kind == "deliver" ? ConsequenceKind.Deliver : ConsequenceKind.Claim,
                    Id(then.GetProperty("quest"), $"{at}/quest"));
            }),
            next.ValueKind == JsonValueKind.Null ? null : Id(next, $"{path}/next"));
    }

    /// <summary><c>level</c> (min), <c>quest</c> (quest e is, a lista de estados) ou <c>item</c> (item e min).</summary>
    private static Condition ReadCondition(JsonElement item, string path)
    {
        if (item.ValueKind != JsonValueKind.Object || !item.TryGetProperty("kind", out var named))
        {
            throw Invalid($"{path}/kind");
        }

        switch (OneOf(named, $"{path}/kind", "level", "quest", "item"))
        {
            case "level":
                Require(item, path, "kind", "min");
                return new Condition(ConditionKind.Level, Integer(item.GetProperty("min"), $"{path}/min", 1, long.MaxValue));
            case "quest":
                Require(item, path, "kind", "quest", "is");
                return new Condition(ConditionKind.Quest, Quest: Id(item.GetProperty("quest"), $"{path}/quest"),
                    Statuses: ListOf(item, "is", path, 1, Quests.Statuses.Length, (status, at) => OneOf(status, at, Quests.Statuses)));
            default:
                Require(item, path, "kind", "item", "min");
                return new Condition(ConditionKind.Item, Integer(item.GetProperty("min"), $"{path}/min", 1, Quests.MaxCount), Item: Id(item.GetProperty("item"), $"{path}/item"));
        }
    }

    private static QuestDefinition ReadQuest(JsonElement item, string path)
    {
        Require(item, path, "id", "name", "summary", "giver", "receiver", "level", "requires", "objectives", "reward");
        var reward = item.GetProperty("reward");
        Require(reward, $"{path}/reward", "experience", "gold", "items");
        return new QuestDefinition(
            Id(item.GetProperty("id"), $"{path}/id"),
            Label(item.GetProperty("name"), $"{path}/name", MaxName),
            Label(item.GetProperty("summary"), $"{path}/summary", MaxText),
            Id(item.GetProperty("giver"), $"{path}/giver"),
            Id(item.GetProperty("receiver"), $"{path}/receiver"),
            Integer(item.GetProperty("level"), $"{path}/level", 1, long.MaxValue),
            ListOf(item, "requires", path, 0, Quests.MaxRequires, Id),
            ListOf(item, "objectives", path, 1, Quests.MaxObjectives, (goal, at) =>
            {
                Require(goal, at, "kind", "text", "targets", "count");
                var kind = OneOf(goal.GetProperty("kind"), $"{at}/kind", "defeat", "collect", "interact");
                return new Objective(kind == "defeat" ? ObjectiveKind.Defeat : kind == "collect" ? ObjectiveKind.Collect : ObjectiveKind.Interact,
                    Label(goal.GetProperty("text"), $"{at}/text", MaxName * 2),
                    ListOf(goal, "targets", at, 1, Quests.MaxTargets, Id),
                    (int)Integer(goal.GetProperty("count"), $"{at}/count", 1, Quests.MaxCount));
            }),
            new QuestReward(
                Integer(reward.GetProperty("experience"), $"{path}/reward/experience", 0, (long)Quests.MaxExperience),
                Integer(reward.GetProperty("gold"), $"{path}/reward/gold", 0, Looting.MaxGoldDrop),
                ListOf(reward, "items", $"{path}/reward", 0, Quests.MaxRewardItems, (pile, at) =>
                {
                    Require(pile, at, "item", "quantity");
                    return (Id(pile.GetProperty("item"), $"{at}/item"), (int)Integer(pile.GetProperty("quantity"), $"{at}/quantity", 1, Belongings.MaxStack));
                })));
    }

    /// <summary>Tabelas de recompensa por criatura (LOTE-048-B, EXPERIMENTAL): só dados; quem sorteia é o Core.</summary>
    private static LootSpec ReadLoot(JsonElement item, bool roaming, bool persistent)
    {
        // A partir do 0.10.0, 0 é sem prazo; no 0.9.0 todo drop tem prazo, como sempre.
        int Lifetime(JsonElement value, string path) => (int)Integer(value, path, roaming ? 0 : 1, Looting.MaxLifetime);
        Require(item, "/loot", ["id", "version", "lifetime", "range", "tables", .. persistent ? new[] { "capacity" } : []]);
        var version = OneOf(item.GetProperty("version"), "/loot/version", VersionCatalog);
        return new LootSpec(Id(item.GetProperty("id"), "/loot/id"), version,
            Lifetime(item.GetProperty("lifetime"), "/loot/lifetime"),
            Integer(item.GetProperty("range"), "/loot/range", 0, Looting.MaxRange),
            ListOf(item, "tables", "/loot", 0, Simulation.MaxEntities, (table, path) =>
            {
                string[] fields = ["entity", "gold", "items"];
                Allow(table, path, fields, roaming ? [.. fields, "lifetime"] : fields);
                var gold = table.GetProperty("gold");
                Require(gold, $"{path}/gold", "min", "max");
                return new LootTable(
                    Id(table.GetProperty("entity"), $"{path}/entity"),
                    new GoldRange((int)Integer(gold.GetProperty("min"), $"{path}/gold/min", 0, Looting.MaxGoldDrop),
                        (int)Integer(gold.GetProperty("max"), $"{path}/gold/max", 0, Looting.MaxGoldDrop)),
                    ListOf(table, "items", path, 0, Looting.MaxEntries, (entry, at) =>
                    {
                        Require(entry, at, "item", "chance", "min", "max");
                        return new LootEntry(
                            Id(entry.GetProperty("item"), $"{at}/item"),
                            (int)Integer(entry.GetProperty("chance"), $"{at}/chance", 1, Looting.ChanceScale),
                            (int)Integer(entry.GetProperty("min"), $"{at}/min", 1, Belongings.MaxStack),
                            (int)Integer(entry.GetProperty("max"), $"{at}/max", 1, Belongings.MaxStack));
                    }),
                    table.TryGetProperty("lifetime", out var own) ? Lifetime(own, $"{path}/lifetime") : null);
            }),
            roaming,
            persistent ? (int)Integer(item.GetProperty("capacity"), "/loot/capacity", 1, Looting.MaxCapacity) : 0);
    }

    /// <summary>Catálogo versionado de habilidades (LOTE-047-B, EXPERIMENTAL). Só tipos de efeito conhecidos; nada é executado.</summary>
    private static AbilityCatalog ReadCatalog(JsonElement item)
    {
        Require(item, "/abilities", "id", "version", "entries");
        var version = OneOf(item.GetProperty("version"), "/abilities/version", VersionCatalog);
        return new AbilityCatalog(Id(item.GetProperty("id"), "/abilities/id"), version,
            ListOf(item, "entries", "/abilities", 1, Abilities.MaxAbilities, ReadAbility));
    }

    private static Ability ReadAbility(JsonElement item, string path)
    {
        var required = new[] { "id", "name", "description", "level", "learned", "cost", "cast", "recovery", "cooldown", "target", "range", "radius",
            "effects", "animation", "visual" };
        Allow(item, path, required, [.. required, "approachSelectedTarget", "approachMargin"]);
        long Value(string name, long minimum, long maximum) => Integer(item.GetProperty(name), $"{path}/{name}", minimum, maximum);
        long OptionalValue(string name, long minimum, long maximum) => item.TryGetProperty(name, out var value) ? Integer(value, $"{path}/{name}", minimum, maximum) : 0;
        var learned = item.GetProperty("learned");
        var ability = new Ability(
            Id(item.GetProperty("id"), $"{path}/id"),
            Label(item.GetProperty("name"), $"{path}/name", MaxName),
            Label(item.GetProperty("description"), $"{path}/description", MaxDescription),
            Value("level", 1, long.MaxValue),
            learned.ValueKind is JsonValueKind.True or JsonValueKind.False ? learned.GetBoolean() : throw Invalid($"{path}/learned"),
            Value("cost", 0, long.MaxValue),
            (int)Value("cast", 0, Combat.MaxPhase),
            (int)Value("recovery", 1, Combat.MaxPhase),
            (int)Value("cooldown", 0, Abilities.MaxCooldown),
            OneOf(item.GetProperty("target"), $"{path}/target", "enemy", "self") == "enemy" ? Aim.Enemy : Aim.Self,
            Value("range", 0, Combat.MaxRange),
            Value("radius", 0, Abilities.MaxRadius),
            ListOf(item, "effects", path, 1, Abilities.MaxEffects, ReadEffect),
            Id(item.GetProperty("animation"), $"{path}/animation"),
            Id(item.GetProperty("visual"), $"{path}/visual"),
            item.TryGetProperty("approachSelectedTarget", out var approach) && approach.ValueKind is JsonValueKind.True or JsonValueKind.False
                ? approach.GetBoolean()
                : approach.ValueKind is JsonValueKind.Undefined ? false : throw Invalid($"{path}/approachSelectedTarget"),
            OptionalValue("approachMargin", 0, Abilities.MaxRadius));
        // O que depende de mais de um campo: alcance conforme o alvo, e efeito nocivo sem em quem cair.
        return Abilities.Valid(ability) ? ability : throw Invalid(path);
    }

    /// <summary>Catálogo versionado de itens (LOTE-048-A, EXPERIMENTAL): lugares de equipamento e definições, só dados.</summary>
    private static ItemCatalog ReadItems(JsonElement item)
    {
        Require(item, "/items", "id", "version", "interval", "slots", "entries");
        var version = OneOf(item.GetProperty("version"), "/items/version", VersionCatalog);
        return new ItemCatalog(Id(item.GetProperty("id"), "/items/id"), version,
            (int)Integer(item.GetProperty("interval"), "/items/interval", 0, Belongings.MaxInterval),
            ListOf(item, "slots", "/items", 1, Belongings.MaxSlots, (slot, path) =>
            {
                Require(slot, path, "id", "name", "accepts");
                return new ItemSlot(Id(slot.GetProperty("id"), $"{path}/id"), Label(slot.GetProperty("name"), $"{path}/name", MaxName), Id(slot.GetProperty("accepts"), $"{path}/accepts"));
            }),
            ListOf(item, "entries", "/items", 1, Belongings.MaxTypes, ReadItem));
    }

    private static ItemType ReadItem(JsonElement item, string path)
    {
        Require(item, path, "id", "name", "description", "category", "subcategory", "level", "fits", "stack", "bonus", "effects", "attack", "visual");
        var bonus = item.GetProperty("bonus");
        Allow(bonus, $"{path}/bonus", [], ["attack", "defense", "strength", "vitality", "agility", "intellect"]);
        long Bonus(string name) => bonus.TryGetProperty(name, out var value) ? Integer(value, $"{path}/bonus/{name}", 0, long.MaxValue) : 0;
        string? Named(string name) => item.GetProperty(name).ValueKind == JsonValueKind.Null ? null : Id(item.GetProperty(name), $"{path}/{name}");
        var type = new ItemType(
            Id(item.GetProperty("id"), $"{path}/id"),
            Label(item.GetProperty("name"), $"{path}/name", MaxName),
            Label(item.GetProperty("description"), $"{path}/description", MaxDescription),
            Enum.Parse<ItemCategory>(OneOf(item.GetProperty("category"), $"{path}/category", "weapon", "armor", "accessory", "consumable", "material"), ignoreCase: true),
            Id(item.GetProperty("subcategory"), $"{path}/subcategory"),
            Integer(item.GetProperty("level"), $"{path}/level", 1, long.MaxValue),
            Named("fits"),
            (int)Integer(item.GetProperty("stack"), $"{path}/stack", 1, Belongings.MaxStack),
            new ItemEffects(Bonus("attack"), Bonus("defense"), Bonus("strength"), Bonus("vitality"), Bonus("agility"), Bonus("intellect")),
            ListOf(item, "effects", path, 0, Belongings.MaxEffects, ReadItemEffect),
            Named("attack"),
            Id(item.GetProperty("visual"), $"{path}/visual"));
        return Belongings.Valid(type) ? type : throw Invalid(path);
    }

    /// <summary>Os componentes benéficos das habilidades (<c>heal</c>, <c>buff</c>) e a restauração fixa (<c>health</c>, <c>energy</c>).</summary>
    private static EffectSpec ReadItemEffect(JsonElement item, string path)
    {
        if (item.ValueKind != JsonValueKind.Object || !item.TryGetProperty("kind", out var named))
        {
            throw Invalid($"{path}/kind");
        }

        var kind = OneOf(named, $"{path}/kind", "heal", "buff", "health", "energy");
        if (kind is "heal" or "buff")
        {
            return ReadEffect(item, path);
        }

        Require(item, path, "kind", "amount");
        return new EffectSpec(kind == "health" ? EffectKind.Health : EffectKind.Energy, Integer(item.GetProperty("amount"), $"{path}/amount", 1, Battle.MaxPower));
    }

    private static InventorySpec ReadInventory(JsonElement item, string path)
    {
        Require(item, path, "capacity", "items");
        return new InventorySpec(
            (int)Integer(item.GetProperty("capacity"), $"{path}/capacity", 0, Belongings.MaxCapacity),
            ListOf(item, "items", path, 0, Belongings.MaxCapacity, (pile, at) =>
            {
                Require(pile, at, "item", "quantity");
                return (Id(pile.GetProperty("item"), $"{at}/item"), (int)Integer(pile.GetProperty("quantity"), $"{at}/quantity", 1, Belongings.MaxStack));
            }));
    }

    /// <summary>Identidade de uma instância: <c>entidade:número</c>.</summary>
    internal static string Uid(JsonElement value, string path)
    {
        var text = value.ValueKind == JsonValueKind.String ? value.GetString()! : "";
        var cut = text.IndexOf(':', StringComparison.Ordinal);
        var (owner, number) = cut < 0 ? ("", "") : (text[..cut], text[(cut + 1)..]);
        var valid = owner.Length is >= 1 and <= 32 && char.IsAsciiLetterLower(owner[0]) && owner.All(c => char.IsAsciiLetterLower(c) || char.IsAsciiDigit(c) || c == '-')
            && number.Length is >= 1 and <= 18 && number[0] != '0' && number.All(char.IsAsciiDigit);
        return valid ? text : throw Invalid(path);
    }

    /// <summary>Identidade de um drop: <c>drop:número</c>.</summary>
    internal static string DropId(JsonElement value, string path)
    {
        var text = Uid(value, path);
        return text.StartsWith("drop:", StringComparison.Ordinal) ? text : throw Invalid(path);
    }

    private static EffectSpec ReadEffect(JsonElement item, string path)
    {
        if (item.ValueKind != JsonValueKind.Object || !item.TryGetProperty("kind", out var named))
        {
            throw Invalid($"{path}/kind");
        }

        long Value(string name, long maximum) => Integer(item.GetProperty(name), $"{path}/{name}", 1, maximum);
        var kind = OneOf(named, $"{path}/kind", "damage", "heal", "buff", "debuff", "dot");
        switch (kind)
        {
            case "damage" or "heal":
                Require(item, path, "kind", "power");
                return new EffectSpec(kind == "damage" ? EffectKind.Damage : EffectKind.Heal, Value("power", Battle.MaxPower));
            case "dot":
                Require(item, path, "kind", "power", "duration", "period", "stacks");
                return new EffectSpec(EffectKind.Dot, Value("power", Battle.MaxPower), Stat.Attack,
                    (int)Value("duration", Abilities.MaxDuration), (int)Value("period", Abilities.MaxDuration), (int)Value("stacks", Abilities.MaxStacks));
            default:
                Require(item, path, "kind", "stat", "power", "duration", "stacks");
                return new EffectSpec(kind == "buff" ? EffectKind.Buff : EffectKind.Debuff, Value("power", Abilities.MaxModifier),
                    OneOf(item.GetProperty("stat"), $"{path}/stat", "attack", "defense", "recovery") switch { "attack" => Stat.Attack, "defense" => Stat.Defense, _ => Stat.Recovery },
                    (int)Value("duration", Abilities.MaxDuration), 0, (int)Value("stacks", Abilities.MaxStacks));
        }
    }

    /// <summary>Texto de apresentação de uma linha: ASCII imprimível e letras latinas acentuadas.</summary>
    private static string Label(JsonElement value, string path, int maximum)
    {
        var text = value.ValueKind == JsonValueKind.String ? value.GetString()! : "";
        return text.Length >= 1 && text.Length <= maximum && text.All(c => c is (>= ' ' and <= '~') or (>= '\u00a1' and <= '\u017f'))
            ? text
            : throw Invalid(path);
    }

    /// <summary>Perfil EXPERIMENTAL de ataque (LOTE-047-A): fases e intervalo em ticks, alcance em unidades.</summary>
    private static AttackProfile ReadAttack(JsonElement item, string path)
    {
        Require(item, path, "id", "style", "windup", "recovery", "interval", "range");
        long Value(string name, long minimum, long maximum) => Integer(item.GetProperty(name), $"{path}/{name}", minimum, maximum);
        var profile = new AttackProfile(
            Id(item.GetProperty("id"), $"{path}/id"),
            OneOf(item.GetProperty("style"), $"{path}/style", "melee", "ranged") == "melee" ? Style.Melee : Style.Ranged,
            (int)Value("windup", 1, Combat.MaxPhase),
            (int)Value("recovery", 1, Combat.MaxPhase),
            (int)Value("interval", 2, Combat.MaxInterval),
            Value("range", Combat.MinRange, Combat.MaxRange));
        return Combat.Valid(profile) ? profile : throw Invalid($"{path}/interval");
    }

    /// <summary>Configuração EXPERIMENTAL de uma criatura (LOTE-046-C); só criaturas a têm.</summary>
    private static Behaviour ReadBehaviour(JsonElement item, string path, Kind kind)
    {
        if (kind != Kind.Creature)
        {
            throw Invalid(path);
        }

        Require(item, path, "profile", "perception", "attackRange", "patrol", "leash", "respawn");
        long Value(string name, long minimum, long maximum) => Integer(item.GetProperty(name), $"{path}/{name}", minimum, maximum);
        var profile = OneOf(item.GetProperty("profile"), $"{path}/profile", "passive", "reactive", "aggressive");
        var behaviour = new Behaviour(
            profile == "passive" ? Temper.Passive : profile == "reactive" ? Temper.Reactive : Temper.Aggressive,
            Value("perception", 0, Behaviours.MaxPerception),
            Value("attackRange", Behaviours.MinAttackRange, Behaviours.MaxAttackRange),
            Value("patrol", 0, Behaviours.MaxLeash),
            Value("leash", 0, Behaviours.MaxLeash),
            Value("respawn", 0, Behaviours.MaxRespawn));
        return behaviour.Patrol <= behaviour.Leash ? behaviour : throw Invalid($"{path}/patrol");
    }

    /// <summary>Geometria versionada do terreno (<c>rea.terrain 0.1.0</c>, EXPERIMENTAL), sem nada de apresentação.</summary>
    private static Terrain ReadTerrain(JsonElement item, World world)
    {
        Require(item, "/terrain", "id", "version", "base", "surfaces");
        Const(item, "version", "0.1.0");
        var surfaces = ListOf(item, "surfaces", "/terrain", 0, MaxSurfaces, (surface, path) =>
        {
            Require(surface, path, "x0", "y0", "x1", "y1", "axis", "h0", "h1");
            long Side(string name, long limit) => Integer(surface.GetProperty(name), $"{path}/{name}", 0, limit * Motion.Unit);
            long Height(string name) => Integer(surface.GetProperty(name), $"{path}/{name}", -Ground.MaxHeight, Ground.MaxHeight);
            var slope = Array.IndexOf(new[] { "none", "x", "y" }, OneOf(surface.GetProperty("axis"), $"{path}/axis", "none", "x", "y"));
            var read = new Surface(Side("x0", world.Width), Side("y0", world.Height), Side("x1", world.Width), Side("y1", world.Height), slope, Height("h0"), Height("h1"));
            return read.X0 < read.X1 && read.Y0 < read.Y1 && (slope != 0 || read.H0 == read.H1) ? read : throw Invalid(path);
        });
        return new Terrain(
            Id(item.GetProperty("id"), "/terrain/id"),
            "0.1.0",
            Integer(item.GetProperty("base"), "/terrain/base", -Ground.MaxHeight, Ground.MaxHeight),
            surfaces);
    }

    private static Physics ReadPhysics(JsonElement item)
    {
        Require(item, "/physics", "gravity", "jumpSpeed", "maxFall", "stepUp", "stepDown", "radius", "maxGradient");
        long Value(string name, long minimum, long maximum) => Integer(item.GetProperty(name), $"/physics/{name}", minimum, maximum);
        var physics = new Physics(
            Value("gravity", 1, Motion.Unit),
            Value("jumpSpeed", 0, 2 * Motion.Unit),
            Value("maxFall", 1, 2 * Motion.Unit),
            Value("stepUp", 0, Motion.Unit),
            Value("stepDown", 0, Motion.Unit),
            Value("radius", Ground.MinRadius, Motion.Edge),
            Value("maxGradient", 0, 10_000));
        // Subir uma rampa no limite avança a altura em até um sub-passo por vez, que não pode passar do degrau.
        return physics.MaxGradient * Ground.SubStep / 1000 <= physics.StepUp ? physics : throw Invalid("/physics/maxGradient");
    }

    /// <summary>Um comando com seu tick em <paramref name="clock"/>. O passo de grade (<c>move</c>) não existe aqui.</summary>
    internal static TimedCommand ReadCommand(JsonElement item, string path, string clock, long last, bool physics = false, bool combat = false, bool abilities = false, bool items = false,
        bool loot = false, bool fetch = false, bool lore = false, bool trainer = false, bool merchant = false, bool travel = false, bool crafting = false)
    {
        if (item.ValueKind != JsonValueKind.Object || !item.TryGetProperty("type", out var type) || type.ValueKind != JsonValueKind.String)
        {
            throw Invalid($"{path}/type");
        }

        RpgCommand command;
        switch (type.GetString())
        {
            case "steer":
                Require(item, path, clock, "type", "entity", "heading");
                command = new Steer(Id(item.GetProperty("entity"), $"{path}/entity"), (int)Integer(item.GetProperty("heading"), $"{path}/heading", 0, Motion.Headings - 1));
                break;
            case "stop":
                Require(item, path, clock, "type", "entity");
                command = new Stop(Id(item.GetProperty("entity"), $"{path}/entity"));
                break;
            case "jump" when physics:
                Require(item, path, clock, "type", "entity");
                command = new Jump(Id(item.GetProperty("entity"), $"{path}/entity"));
                break;
            case "attack" when combat: // no 0.6.0 o ataque é uma ordem e diz qual perfil usar
                Require(item, path, clock, "type", "entity", "attack");
                command = new Engage(Id(item.GetProperty("entity"), $"{path}/entity"), Id(item.GetProperty("attack"), $"{path}/attack"));
                break;
            case "ability" when abilities:
                Require(item, path, clock, "type", "entity", "ability");
                command = new Invoke(Id(item.GetProperty("entity"), $"{path}/entity"), Id(item.GetProperty("ability"), $"{path}/ability"));
                break;
            case "equip" when items: // no 0.8.0 os itens são instâncias, citadas por uid
                Require(item, path, clock, "type", "entity", "uid", "slot");
                command = new EquipItem(Id(item.GetProperty("entity"), $"{path}/entity"), Uid(item.GetProperty("uid"), $"{path}/uid"), Id(item.GetProperty("slot"), $"{path}/slot"));
                break;
            case "unequip" when items:
                Require(item, path, clock, "type", "entity", "slot");
                command = new UnequipItem(Id(item.GetProperty("entity"), $"{path}/entity"), Id(item.GetProperty("slot"), $"{path}/slot"));
                break;
            case "use" when items:
                Require(item, path, clock, "type", "entity", "uid");
                command = new ConsumeItem(Id(item.GetProperty("entity"), $"{path}/entity"), Uid(item.GetProperty("uid"), $"{path}/uid"));
                break;
            case "move-item" when items:
                Require(item, path, clock, "type", "entity", "uid", "space");
                command = new MoveItem(Id(item.GetProperty("entity"), $"{path}/entity"), Uid(item.GetProperty("uid"), $"{path}/uid"),
                    (int)Integer(item.GetProperty("space"), $"{path}/space", 0, Belongings.MaxCapacity - 1));
                break;
            case "split-item" when items:
                Require(item, path, clock, "type", "entity", "uid", "quantity", "space");
                command = new SplitItem(Id(item.GetProperty("entity"), $"{path}/entity"), Uid(item.GetProperty("uid"), $"{path}/uid"),
                    (int)Integer(item.GetProperty("quantity"), $"{path}/quantity", 1, Belongings.MaxStack), (int)Integer(item.GetProperty("space"), $"{path}/space", 0, Belongings.MaxCapacity - 1));
                break;
            case "cancel" when combat:
                Require(item, path, clock, "type", "entity");
                command = new Cancel(Id(item.GetProperty("entity"), $"{path}/entity"));
                break;
            case "collect" when loot:
                Require(item, path, clock, "type", "entity", "drop");
                command = new CollectDrop(Id(item.GetProperty("entity"), $"{path}/entity"), DropId(item.GetProperty("drop"), $"{path}/drop"));
                break;
            case "fetch" when fetch:
                Require(item, path, clock, "type", "entity", "drop");
                command = new FetchDrop(Id(item.GetProperty("entity"), $"{path}/entity"), DropId(item.GetProperty("drop"), $"{path}/drop"));
                break;
            case "collect-nearby" when loot:
                Require(item, path, clock, "type", "entity");
                command = new CollectNearby(Id(item.GetProperty("entity"), $"{path}/entity"));
                break;
            case "auto-pickup" when loot:
                Require(item, path, clock, "type", "entity", "enabled");
                var enabled = item.GetProperty("enabled");
                command = new SetAutoCollect(Id(item.GetProperty("entity"), $"{path}/entity"),
                    enabled.ValueKind is JsonValueKind.True or JsonValueKind.False ? enabled.GetBoolean() : throw Invalid($"{path}/enabled"));
                break;
            case "talk" when lore: // LOTE-049-A
                Require(item, path, clock, "type", "entity", "npc");
                command = new TalkTo(Id(item.GetProperty("entity"), $"{path}/entity"), Id(item.GetProperty("npc"), $"{path}/npc"));
                break;
            case "choose" when lore:
                Require(item, path, clock, "type", "entity", "option");
                command = new ChooseOption(Id(item.GetProperty("entity"), $"{path}/entity"), Id(item.GetProperty("option"), $"{path}/option"));
                break;
            case "leave" when lore:
                Require(item, path, clock, "type", "entity");
                command = new LeaveTalk(Id(item.GetProperty("entity"), $"{path}/entity"));
                break;
            case "abandon" when lore:
                Require(item, path, clock, "type", "entity", "quest");
                command = new AbandonQuest(Id(item.GetProperty("entity"), $"{path}/entity"), Id(item.GetProperty("quest"), $"{path}/quest"));
                break;
            case "claim" when lore:
                Require(item, path, clock, "type", "entity", "quest");
                command = new ClaimReward(Id(item.GetProperty("entity"), $"{path}/entity"), Id(item.GetProperty("quest"), $"{path}/quest"));
                break;
            case "learn" when trainer: // LOTE052
                Require(item, path, clock, "type", "entity", "offer");
                command = new Learn(Id(item.GetProperty("entity"), $"{path}/entity"), Id(item.GetProperty("offer"), $"{path}/offer"));
                break;
            case "buy" when merchant: // LOTE053
                Require(item, path, clock, "type", "entity", "offer", "quantity", "request");
                command = new BuyItem(Id(item.GetProperty("entity"), $"{path}/entity"), Id(item.GetProperty("offer"), $"{path}/offer"),
                    (int)Integer(item.GetProperty("quantity"), $"{path}/quantity", 1, Merchants.MaxQuantity), Integer(item.GetProperty("request"), $"{path}/request", 1, long.MaxValue));
                break;
            case "sell" when merchant:
                Require(item, path, clock, "type", "entity", "uid", "quantity", "request");
                command = new SellItem(Id(item.GetProperty("entity"), $"{path}/entity"), Uid(item.GetProperty("uid"), $"{path}/uid"),
                    (int)Integer(item.GetProperty("quantity"), $"{path}/quantity", 1, Merchants.MaxQuantity), Integer(item.GetProperty("request"), $"{path}/request", 1, long.MaxValue));
                break;
            case "move-to" when travel: // LOTE055-A
                Require(item, path, clock, "type", "entity", "x", "y");
                command = new MoveTo(Id(item.GetProperty("entity"), $"{path}/entity"),
                    Integer(item.GetProperty("x"), $"{path}/x", 0, Simulation.MaxWorldSide * Motion.Unit),
                    Integer(item.GetProperty("y"), $"{path}/y", 0, Simulation.MaxWorldSide * Motion.Unit));
                break;
            case "resume-travel" when travel:
                Require(item, path, clock, "type", "entity");
                command = new ResumeTravel(Id(item.GetProperty("entity"), $"{path}/entity"));
                break;
            case "craft" when crafting: // LOTE060-A
                Require(item, path, clock, "type", "entity", "recipe", "request");
                command = new CraftItem(Id(item.GetProperty("entity"), $"{path}/entity"), Id(item.GetProperty("recipe"), $"{path}/recipe"),
                    Integer(item.GetProperty("request"), $"{path}/request", 1, long.MaxValue));
                break;
            case "move":
                throw Invalid($"{path}/type");
            default:
                command = ScenarioCodecV2.ReadCommand(item, path, clock);
                break;
        }

        return new TimedCommand(Integer(item.GetProperty(clock), $"{path}/{clock}", 0, last), command);
    }

    /// <summary>Escrita canônica de um comando: tick, tipo, entidade e o campo próprio.</summary>
    public static void WriteCommand(Utf8JsonWriter writer, TimedCommand timed)
    {
        ArgumentNullException.ThrowIfNull(writer);
        ArgumentNullException.ThrowIfNull(timed);
        writer.WriteStartObject();
        writer.WriteNumber("tick", timed.Tick);
        writer.WriteString("type", TypeOf(timed.Command));
        writer.WriteString("entity", timed.Command.EntityId);
        switch (timed.Command)
        {
            case Steer c:
                writer.WriteNumber("heading", c.Heading);
                break;
            case Engage c:
                writer.WriteString("attack", c.AttackId);
                break;
            case Invoke c:
                writer.WriteString("ability", c.AbilityId);
                break;
            case SelectTarget c:
                writer.WriteString("target", c.TargetId);
                break;
            case Cast c:
                writer.WriteString("skill", c.SkillId);
                break;
            case Equip c:
                writer.WriteString("item", c.ItemId);
                break;
            case UseItem c:
                writer.WriteString("item", c.ItemId);
                break;
            case Unequip c:
                writer.WriteString("slot", c.Slot.ToString().ToLowerInvariant());
                break;
            case EquipItem c:
                writer.WriteString("uid", c.Uid);
                writer.WriteString("slot", c.SlotId);
                break;
            case UnequipItem c:
                writer.WriteString("slot", c.SlotId);
                break;
            case ConsumeItem c:
                writer.WriteString("uid", c.Uid);
                break;
            case MoveItem c:
                writer.WriteString("uid", c.Uid);
                writer.WriteNumber("space", c.Space);
                break;
            case SplitItem c:
                writer.WriteString("uid", c.Uid);
                writer.WriteNumber("quantity", c.Quantity);
                writer.WriteNumber("space", c.Space);
                break;
            case CollectDrop c:
                writer.WriteString("drop", c.DropId);
                break;
            case FetchDrop c:
                writer.WriteString("drop", c.DropId);
                break;
            case SetAutoCollect c:
                writer.WriteBoolean("enabled", c.Enabled);
                break;
            case TalkTo c:
                writer.WriteString("npc", c.NpcId);
                break;
            case ChooseOption c:
                writer.WriteString("option", c.OptionId);
                break;
            case AbandonQuest c:
                writer.WriteString("quest", c.QuestId);
                break;
            case ClaimReward c:
                writer.WriteString("quest", c.QuestId);
                break;
            case Learn c:
                writer.WriteString("offer", c.OfferId);
                break;
            case BuyItem c:
                writer.WriteString("offer", c.OfferId);
                writer.WriteNumber("quantity", c.Quantity);
                writer.WriteNumber("request", c.Request);
                break;
            case SellItem c:
                writer.WriteString("uid", c.Uid);
                writer.WriteNumber("quantity", c.Quantity);
                writer.WriteNumber("request", c.Request);
                break;
            case MoveTo c:
                writer.WriteNumber("x", c.X);
                writer.WriteNumber("y", c.Y);
                break;
            case CraftItem c:
                writer.WriteString("recipe", c.RecipeId);
                writer.WriteNumber("request", c.Request);
                break;
        }

        writer.WriteEndObject();
    }

    public static string TypeOf(RpgCommand command) => command switch
    {
        Steer => "steer",
        Stop => "stop",
        Jump => "jump",
        Roam => "wander",
        SelectTarget => "target",
        SelectNearest => "target-nearest",
        Attack or Engage => "attack",
        Cancel => "cancel",
        Invoke => "ability",
        Cast => "cast",
        Equip or EquipItem => "equip",
        Unequip or UnequipItem => "unequip",
        UseItem or ConsumeItem => "use",
        MoveItem => "move-item",
        SplitItem => "split-item",
        CollectDrop => "collect",
        CollectNearby => "collect-nearby",
        FetchDrop => "fetch",
        SetAutoCollect => "auto-pickup",
        TalkTo => "talk",
        ChooseOption => "choose",
        LeaveTalk => "leave",
        AbandonQuest => "abandon",
        ClaimReward => "claim",
        Learn => "learn",
        BuyItem => "buy",
        SellItem => "sell",
        MoveTo => "move-to",
        ResumeTravel => "resume-travel",
        CraftItem => "craft",
        _ => throw new ArgumentOutOfRangeException(nameof(command)),
    };
}
