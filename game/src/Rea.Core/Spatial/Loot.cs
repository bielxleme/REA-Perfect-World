using Rea.Core.Rpg;

namespace Rea.Core.Spatial;

// LOTE-048-B (EXPERIMENTAL, somente dados sintéticos): recompensas das criaturas no 0.9.0. A tabela de cada criatura é
// configuração; o sorteio usa o gerador do estado, uma vez por derrota; o que cai fica no chão até ser coletado ou expirar.

/// <summary>Ouro de uma derrota, uniforme entre <see cref="Min"/> e <see cref="Max"/>; máximo 0 é sem Ouro.</summary>
public sealed record GoldRange(int Min, int Max);

/// <summary>Um item possível. <see cref="Chance"/> em milésimos (1000 é garantido); quantidade uniforme entre mínimo e máximo.</summary>
public sealed record LootEntry(string Item, int Chance, int Min, int Max);

public sealed record LootTable(string Entity, GoldRange Gold, IReadOnlyList<LootEntry> Items);

/// <summary><see cref="Lifetime"/>: ticks que um drop dura. <see cref="Range"/>: distância máxima de coleta, em unidades.</summary>
public sealed record LootSpec(string Id, string Version, int Lifetime, long Range, IReadOnlyList<LootTable> Tables);

/// <summary>As tabelas já validadas, na ordem das entidades do estado (nulo em quem não deixa nada).</summary>
public sealed record Rewards(int Lifetime, long Range, IReadOnlyList<LootTable?> Tables);

/// <summary>Algo no chão. <see cref="Item"/> nulo é Ouro. Existe enquanto o tick do estado for menor que <see cref="Until"/>.</summary>
public sealed record Drop(long Number, string Source, string? Item, int Quantity, long X, long Y, long Z, long Until)
{
    public string Id => $"drop:{Number}";
}

/// <summary>Um comando de coleta. Recusado, nada muda.</summary>
public abstract record LootCommand(string EntityId) : RpgCommand(EntityId);

public sealed record CollectDrop(string EntityId, string DropId) : LootCommand(EntityId);

/// <summary>Tudo o que está ao alcance e cabe; o que não couber continua no chão.</summary>
public sealed record CollectNearby(string EntityId) : LootCommand(EntityId);

public sealed record SetAutoCollect(string EntityId, bool Enabled) : LootCommand(EntityId);

/// <summary><see cref="RpgEvent.EntityId"/> é a criatura que deixou o drop.</summary>
public sealed record Dropped(long Tick, string EntityId, string DropId, string? ItemId, int Quantity, long X, long Y, long Z, long Until) : RpgEvent(Tick, EntityId);

/// <summary><see cref="Gold"/>: o saldo de quem coletou, já com a coleta.</summary>
public sealed record Collected(long Tick, string EntityId, string DropId, string? ItemId, int Quantity, long Gold) : RpgEvent(Tick, EntityId);

public sealed record Expired(long Tick, string EntityId, string DropId, string? ItemId, int Quantity) : RpgEvent(Tick, EntityId);

/// <summary>Regras das recompensas: gerar, coletar e expirar. Só o Core decide; a tela pede e desenha.</summary>
public static class Looting
{
    public const int MaxLifetime = 27_000;
    public const long MaxRange = 10 * Motion.Unit;
    public const int MaxEntries = 8;
    public const int MaxGoldDrop = 1_000_000;

    /// <summary>Teto do saldo: cabe num número de ponto flutuante sem perda e nunca estoura Int64.</summary>
    public const long MaxGold = 999_999_999_999;

    /// <summary>Teto de drops no mundo; acima dele o mais antigo expira.</summary>
    public const int MaxDrops = 256;

    public const int ChanceScale = 1000;
    private const long Spread = 600_000;

    /// <summary>Onde os drops de uma derrota são postos, em volta do corpo, na ordem de preferência.</summary>
    private static readonly (long X, long Y)[] Spots =
    [
        (0, 0), (Spread, 0), (-Spread, 0), (0, Spread), (0, -Spread), (Spread, Spread), (-Spread, Spread), (Spread, -Spread), (-Spread, -Spread),
    ];

    internal static Rewards Load(SpatialScenario scenario, IReadOnlyList<Combatant> combatants, Wares wares)
    {
        var spec = scenario.Loot!;
        if (spec.Lifetime is < 1 or > MaxLifetime || spec.Range is < 0 or > MaxRange)
        {
            throw Fail(RpgError.InvalidDefinition, "/loot");
        }

        var tables = new LootTable?[combatants.Count];
        for (var index = 0; index < spec.Tables.Count; index++)
        {
            var (table, path) = (spec.Tables[index], $"/loot/tables/{index}");
            var at = 0;
            while (at < combatants.Count && combatants[at].Id != table.Entity)
            {
                at++;
            }

            if (at == combatants.Count)
            {
                throw Fail(RpgError.UnknownEntity, $"{path}/entity");
            }

            // Só criatura deixa recompensa, e cada uma tem uma tabela só.
            if (combatants[at].Kind != Kind.Creature || tables[at] is not null)
            {
                throw Fail(RpgError.InvalidDefinition, $"{path}/entity");
            }

            if (table.Gold.Min < 0 || table.Gold.Max < table.Gold.Min || table.Gold.Max > MaxGoldDrop)
            {
                throw Fail(RpgError.InvalidDefinition, $"{path}/gold");
            }

            if (table.Items.Count > MaxEntries)
            {
                throw Fail(RpgError.InvalidDefinition, $"{path}/items");
            }

            for (var k = 0; k < table.Items.Count; k++)
            {
                var (entry, where) = (table.Items[k], $"{path}/items/{k}");
                if (!wares.Types.TryGetValue(entry.Item, out var type))
                {
                    throw Fail(RpgError.UnknownItem, $"{where}/item");
                }

                if (entry.Chance is < 1 or > ChanceScale)
                {
                    throw Fail(RpgError.InvalidDefinition, $"{where}/chance");
                }

                // Uma pilha que cai cabe sempre num espaço: equipamento cai de um em um.
                if (entry.Min < 1 || entry.Max < entry.Min || entry.Max > type.Stack)
                {
                    throw Fail(RpgError.InvalidQuantity, $"{where}/max");
                }
            }

            tables[at] = table;
        }

        return new Rewards(spec.Lifetime, spec.Range, tables);
    }

    /// <summary>
    /// Uma vez para cada derrota em <paramref name="happened"/> (só se derruba quem está vivo, então não há segunda): sorteia o
    /// Ouro e depois cada item da tabela, na ordem, e põe o que saiu no chão. A experiência não passa por aqui.
    /// </summary>
    internal static SpatialState Reward(SpatialRules rules, SpatialState state, IReadOnlyList<RpgEvent> happened, List<RpgEvent> events)
    {
        if (rules.Rewards is not { } rewards)
        {
            return state;
        }

        foreach (var death in happened.OfType<Defeated>().ToList())
        {
            var (victim, killer) = (Field.Find(state, death.EntityId), Field.Find(state, death.By));
            if (rewards.Tables[victim] is not { } table || state.Combatants[killer].Kind != Kind.Character)
            {
                continue;
            }

            var random = new SplitMix64(state.Random);
            var won = new List<(string? Item, int Quantity)>();
            if (table.Gold.Max > 0)
            {
                var gold = table.Gold.Min + random.NextBelow(table.Gold.Max - table.Gold.Min + 1);
                if (gold > 0)
                {
                    won.Add((null, gold));
                }
            }

            foreach (var entry in table.Items)
            {
                if (random.NextBelow(ChanceScale) < entry.Chance)
                {
                    won.Add((entry.Item, entry.Min + random.NextBelow(entry.Max - entry.Min + 1)));
                }
            }

            state = state with { Random = random.State };
            if (won.Count == 0)
            {
                continue;
            }

            var body = state.Bodies[victim];
            var open = Spots.Select(o => (X: body.X + o.X, Y: body.Y + o.Y)).Where(p => Navigation.Straight(rules, [], body.X, body.Y, p.X, p.Y)).ToList();
            if (open.Count == 0)
            {
                open.Add((body.X, body.Y));
            }

            var drops = state.Drops!.ToList();
            var number = state.Dropped;
            var now = state.Tick + 1;
            for (var k = 0; k < won.Count; k++)
            {
                var (x, y) = open[k % open.Count];
                var drop = new Drop(checked(++number), death.EntityId, won[k].Item, won[k].Quantity, x, y,
                    Ground.Support(rules.Terrain!, x, y, rules.Physics!.Radius), checked(state.Tick + rewards.Lifetime));
                drops.Add(drop);
                events.Add(new Dropped(now, drop.Source, drop.Id, drop.Item, drop.Quantity, drop.X, drop.Y, drop.Z, drop.Until));
            }

            while (drops.Count > MaxDrops)
            {
                events.Add(new Expired(now, drops[0].Source, drops[0].Id, drops[0].Item, drops[0].Quantity));
                drops.RemoveAt(0);
            }

            state = state with { Drops = drops, Dropped = number };
        }

        return state;
    }

    internal static (SpatialState State, IReadOnlyList<RpgEvent> Events) Apply(SpatialRules rules, SpatialState state, int at, LootCommand command, string path)
    {
        var actor = state.Combatants[at];
        if (actor.Kind != Kind.Character)
        {
            throw Fail(RpgError.InvalidTarget, $"{path}/entity");
        }

        var (body, tick, events) = (state.Bodies[at], state.Tick + 1, new List<RpgEvent>());
        switch (command)
        {
            case SetAutoCollect set:
                return (state with { Combatants = Combat.With(state.Combatants, at, actor with { AutoCollect = set.Enabled }) }, events);
            case CollectDrop one:
            {
                var drop = state.Drops!.FirstOrDefault(d => d.Id == one.DropId) ?? throw Fail(RpgError.UnknownDrop, $"{path}/drop");
                if (!Near(rules, body, drop))
                {
                    throw Fail(RpgError.OutOfRange, $"{path}/drop");
                }

                if (!Walkable(rules, body, drop))
                {
                    throw Fail(RpgError.DropUnreachable, $"{path}/drop");
                }

                var (taken, problem) = Take(rules, state, at, drop, tick, events);
                return problem is { } error ? throw Fail(error, path) : (taken, events);
            }

            case CollectNearby:
            {
                RpgError? blocked = null;
                foreach (var drop in state.Drops!.Where(d => Near(rules, body, d) && Walkable(rules, body, d)).ToList())
                {
                    (state, var problem) = Take(rules, state, at, drop, tick, events);
                    blocked ??= problem;
                }

                return events.Count > 0 ? (state, events) : throw Fail(blocked ?? RpgError.NothingToCollect, path);
            }

            default:
                throw new ArgumentException($"unsupported loot command {command.GetType().Name}", nameof(command));
        }
    }

    /// <summary>
    /// O fim do tick, depois do movimento: expira o que venceu e, para quem ligou a coleta automática, recolhe o que está ao
    /// alcance e cabe. O que não couber fica, sem aviso, até caber ou expirar.
    /// </summary>
    internal static SpatialState Close(SpatialRules rules, SpatialState state, List<RpgEvent> events)
    {
        if (state.Drops is not { Count: > 0 } drops)
        {
            return state;
        }

        if (drops.Any(d => d.Until <= state.Tick))
        {
            foreach (var old in drops.Where(d => d.Until <= state.Tick))
            {
                events.Add(new Expired(state.Tick, old.Source, old.Id, old.Item, old.Quantity));
            }

            state = state with { Drops = [.. drops.Where(d => d.Until > state.Tick)] };
        }

        for (var i = 0; i < state.Combatants.Count; i++)
        {
            if (state.Combatants[i] is not { Alive: true, AutoCollect: true })
            {
                continue;
            }

            var body = state.Bodies[i];
            foreach (var drop in state.Drops!.Where(d => Near(rules, body, d) && Walkable(rules, body, d)).ToList())
            {
                (state, _) = Take(rules, state, i, drop, state.Tick, events);
            }
        }

        return state;
    }

    /// <summary>
    /// A pilha do chão inteira no inventário (completa as pilhas do mesmo item e abre uma nova com o resto), ou nulo se não
    /// couber toda: aí nada muda e o drop fica.
    /// </summary>
    public static Inventory? Fit(Wares wares, Inventory inventory, string owner, string item, int quantity)
    {
        ArgumentNullException.ThrowIfNull(wares);
        ArgumentNullException.ThrowIfNull(inventory);
        var limit = wares.Types[item].Stack;
        foreach (var held in inventory.Holdings.Where(h => h.Place.Slot is null && h.Instance.Item == item && h.Instance.Quantity < limit).ToList())
        {
            if (quantity == 0)
            {
                break;
            }

            var moved = Math.Min(quantity, limit - held.Instance.Quantity);
            inventory = inventory.Change([held], [held with { Instance = held.Instance with { Quantity = held.Instance.Quantity + moved } }]);
            quantity -= moved;
        }

        return quantity == 0 ? inventory : Belongings.Store(inventory, owner, item, quantity);
    }

    private static (SpatialState State, RpgError? Problem) Take(SpatialRules rules, SpatialState state, int at, Drop drop, long tick, List<RpgEvent> events)
    {
        var actor = state.Combatants[at];
        if (drop.Item is null)
        {
            if (actor.Gold > MaxGold - drop.Quantity)
            {
                return (state, RpgError.GoldLimit);
            }

            actor = actor with { Gold = actor.Gold + drop.Quantity };
        }
        else
        {
            var stored = Fit(rules.Combat.Wares!, actor.Belongings!, actor.Id, drop.Item, drop.Quantity);
            if (stored is null)
            {
                return (state, RpgError.InventoryFull);
            }

            actor = actor with { Belongings = stored };
        }

        events.Add(new Collected(tick, actor.Id, drop.Id, drop.Item, drop.Quantity, actor.Gold));
        return (state with { Combatants = Combat.With(state.Combatants, at, actor), Drops = [.. state.Drops!.Where(d => d.Number != drop.Number)] }, null);
    }

    private static bool Near(SpatialRules rules, Body body, Drop drop)
    {
        Int128 dx = (Int128)body.X - drop.X, dy = (Int128)body.Y - drop.Y, dz = (Int128)body.Z - drop.Z, range = rules.Rewards!.Range;
        return (dx * dx) + (dy * dy) + (dz * dz) <= range * range;
    }

    /// <summary>Dá para ir a pé em linha reta até o drop: sem parede, sem degrau alto nem queda no caminho.</summary>
    private static bool Walkable(SpatialRules rules, Body body, Drop drop) => Navigation.Straight(rules, [], body.X, body.Y, drop.X, drop.Y);

    private static RpgViolation Fail(RpgError error, string path) => new(error, path);
}
