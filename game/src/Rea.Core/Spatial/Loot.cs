using Rea.Core.Rpg;

namespace Rea.Core.Spatial;

// LOTE-048-B (EXPERIMENTAL, somente dados sintéticos): recompensas das criaturas no 0.9.0. A tabela de cada criatura é
// configuração; o sorteio usa o gerador do estado, uma vez por derrota; o que cai fica no chão até ser coletado ou expirar.
// LOTE-048-B-R1: permanência sem prazo (lifetime 0), pilhas juntadas sem perder identidade de equipamento, nada apagado para
// abrir espaço e, no 0.10.0, a ida até um drop escolhido (fetch).

/// <summary>Ouro de uma derrota, uniforme entre <see cref="Min"/> e <see cref="Max"/>; máximo 0 é sem Ouro.</summary>
public sealed record GoldRange(int Min, int Max);

/// <summary>Um item possível. <see cref="Chance"/> em milésimos (1000 é garantido); quantidade uniforme entre mínimo e máximo.</summary>
public sealed record LootEntry(string Item, int Chance, int Min, int Max);

/// <summary><see cref="Lifetime"/> (0.10.0): prazo só desta criatura; nulo segue o do cenário.</summary>
public sealed record LootTable(string Entity, GoldRange Gold, IReadOnlyList<LootEntry> Items, int? Lifetime = null);

/// <summary>
/// <see cref="Lifetime"/>: ticks que um drop dura; 0 é sem prazo. <see cref="Range"/>: distância máxima de coleta, em unidades.
/// <see cref="Fetch"/>: o cenário é 0.10.0 e aceita ir até um drop.
/// </summary>
public sealed record LootSpec(string Id, string Version, int Lifetime, long Range, IReadOnlyList<LootTable> Tables, bool Fetch = false);

/// <summary>As tabelas já validadas, na ordem das entidades do estado (nulo em quem não deixa nada).</summary>
public sealed record Rewards(int Lifetime, long Range, IReadOnlyList<LootTable?> Tables, bool Fetch = false)
{
    /// <summary>O prazo do que a entidade de índice <paramref name="at"/> deixa; 0 é sem prazo.</summary>
    public int LifetimeOf(int at) => Tables[at]?.Lifetime ?? Lifetime;
}

/// <summary>
/// Algo no chão. <see cref="Item"/> nulo é Ouro. <see cref="Until"/> 0 é sem prazo; senão, existe enquanto o tick do estado for
/// menor que ele.
/// </summary>
public sealed record Drop(long Number, string Source, string? Item, int Quantity, long X, long Y, long Z, long Until)
{
    public string Id => $"drop:{Number}";

    public bool Lasting => Until == 0;
}

/// <summary>Um comando de coleta. Recusado, nada muda.</summary>
public abstract record LootCommand(string EntityId) : RpgCommand(EntityId);

public sealed record CollectDrop(string EntityId, string DropId) : LootCommand(EntityId);

/// <summary>Tudo o que está ao alcance e cabe; o que não couber continua no chão.</summary>
public sealed record CollectNearby(string EntityId) : LootCommand(EntityId);

public sealed record SetAutoCollect(string EntityId, bool Enabled) : LootCommand(EntityId);

/// <summary>LOTE-048-B-R1 (0.10.0): coletar um drop, indo até ele se preciso. Andar ou cancelar desiste.</summary>
public sealed record FetchDrop(string EntityId, string DropId) : LootCommand(EntityId);

/// <summary>A ida até um drop. <see cref="WayX"/>: próximo ponto da rota (−1 = nenhum); o resto detecta travamento.</summary>
public sealed record Fetch(long Drop, long WayX, long WayY, long LastX, long LastY, int Stalls)
{
    public string Id => $"drop:{Drop}";
}

/// <summary><see cref="RpgEvent.EntityId"/> é a criatura que deixou o drop. A quantidade é a que caiu agora, mesmo se juntada.</summary>
public sealed record Dropped(long Tick, string EntityId, string DropId, string? ItemId, int Quantity, long X, long Y, long Z, long Until) : RpgEvent(Tick, EntityId);

/// <summary><see cref="Gold"/>: o saldo de quem coletou, já com a coleta.</summary>
public sealed record Collected(long Tick, string EntityId, string DropId, string? ItemId, int Quantity, long Gold) : RpgEvent(Tick, EntityId);

public sealed record Expired(long Tick, string EntityId, string DropId, string? ItemId, int Quantity) : RpgEvent(Tick, EntityId);

/// <summary>A ida até um drop acabou sem coleta: <c>gone</c>, <c>unreachable</c>, <c>full</c>, <c>limit</c> ou <c>cancelled</c>.</summary>
public sealed record Released(long Tick, string EntityId, string DropId, string Reason) : RpgEvent(Tick, EntityId);

/// <summary>
/// Chão cheio e inventário sem espaço: esta recompensa não pôde cair. <see cref="RpgEvent.EntityId"/> é a criatura.
/// </summary>
public sealed record Withheld(long Tick, string EntityId, string? ItemId, int Quantity) : RpgEvent(Tick, EntityId);

/// <summary>Regras das recompensas: gerar, coletar, buscar e expirar. Só o Core decide; a tela pede e desenha.</summary>
public static class Looting
{
    public const int MaxLifetime = 27_000;
    public const long MaxRange = 10 * Motion.Unit;
    public const int MaxEntries = 8;
    public const int MaxGoldDrop = 1_000_000;

    /// <summary>Teto do saldo: cabe num número de ponto flutuante sem perda e nunca estoura Int64.</summary>
    public const long MaxGold = 999_999_999_999;

    /// <summary>Teto de drops no mundo. Acima dele o mais antigo com prazo expira; um sem prazo nunca é apagado.</summary>
    public const int MaxDrops = 256;

    /// <summary>Até onde uma pilha sem prazo recebe o que cai do mesmo item.</summary>
    public const long MergeRange = 2 * Motion.Unit;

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
        if (spec.Lifetime is < 0 or > MaxLifetime || spec.Range is < 0 or > MaxRange)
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

            if (table.Lifetime is < 0 or > MaxLifetime)
            {
                throw Fail(RpgError.InvalidDefinition, $"{path}/lifetime");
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

        return new Rewards(spec.Lifetime, spec.Range, tables, spec.Fetch);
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
            var lifetime = rewards.LifetimeOf(victim);
            for (var k = 0; k < won.Count; k++)
            {
                var (item, quantity) = won[k];
                var (x, y) = open[k % open.Count];
                var z = Ground.Support(rules.Terrain!, x, y, rules.Physics!.Radius);
                if (lifetime == 0 && Pile(rules, drops, item, quantity, x, y, z, drops.Count >= MaxDrops) is var at && at >= 0)
                {
                    var held = drops[at];
                    drops[at] = held with { Quantity = held.Quantity + quantity };
                    events.Add(new Dropped(now, death.EntityId, held.Id, item, quantity, held.X, held.Y, held.Z, held.Until));
                    continue;
                }

                var drop = new Drop(checked(number + 1), death.EntityId, item, quantity, x, y, z, lifetime == 0 ? 0 : checked(state.Tick + lifetime));

                // Chão cheio só de drops sem prazo: nada do que está lá é apagado. Vai direto a quem derrubou; sem espaço, avisa.
                if (drops.Count >= MaxDrops && drops.All(d => d.Lasting))
                {
                    if (Give(rules, state.Combatants[killer], item, quantity).Owner is not { } richer)
                    {
                        events.Add(new Withheld(now, death.EntityId, item, quantity));
                        continue;
                    }

                    number++;
                    state = state with { Combatants = Combat.With(state.Combatants, killer, richer) };
                    events.Add(new Dropped(now, drop.Source, drop.Id, item, quantity, x, y, z, drop.Until));
                    events.Add(new Collected(now, richer.Id, drop.Id, item, quantity, richer.Gold));
                    continue;
                }

                number++;
                drops.Add(drop);
                events.Add(new Dropped(now, drop.Source, drop.Id, item, quantity, x, y, z, drop.Until));
            }

            while (drops.Count > MaxDrops)
            {
                var oldest = drops.FindIndex(d => !d.Lasting);
                events.Add(new Expired(now, drops[oldest].Source, drops[oldest].Id, drops[oldest].Item, drops[oldest].Quantity));
                drops.RemoveAt(oldest);
            }

            state = state with { Drops = drops, Dropped = number };
        }

        return state;
    }

    /// <summary>
    /// A pilha sem prazo que recebe o que caiu: mesmo item, com folga, perto e com caminho reto (com o chão cheio, em qualquer
    /// lugar). Equipamento (pilha 1) nunca é juntado. Sem nenhuma, −1.
    /// </summary>
    private static int Pile(SpatialRules rules, List<Drop> drops, string? item, int quantity, long x, long y, long z, bool anywhere)
    {
        var limit = item is null ? MaxGoldDrop : rules.Combat.Wares!.Types[item].Stack;
        return limit <= 1 ? -1 : drops.FindIndex(d => d.Lasting && d.Item == item && d.Quantity <= limit - quantity
            && (anywhere || (Squared(d.X - x, d.Y - y, d.Z - z) <= (Int128)MergeRange * MergeRange && Navigation.Straight(rules, [], d.X, d.Y, x, y))));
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
                var drop = Named(state, one.DropId, path);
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

            case FetchDrop one:
            {
                if (!rules.Rewards!.Fetch)
                {
                    throw new ArgumentException("fetching needs the 0.10.0 loot rules", nameof(command));
                }

                var drop = Named(state, one.DropId, path);
                var calm = Halt(state, at); // um novo pedido substitui o anterior
                body = calm.Bodies[at];
                if (Near(rules, body, drop) && Walkable(rules, body, drop))
                {
                    var (taken, problem) = Take(rules, calm, at, drop, tick, events);
                    return problem is { } error ? throw Fail(error, path) : (taken, events);
                }

                if (!Combat.Within(body, Moved(body, drop), Combat.PursuitLimit))
                {
                    throw Fail(RpgError.OutOfRange, $"{path}/drop");
                }

                // Sem espaço, nem começa a andar.
                if (Give(rules, actor, drop.Item, drop.Quantity).Problem is { } full)
                {
                    throw Fail(full, path);
                }

                if (Way(rules, calm, at, drop) is null)
                {
                    throw Fail(RpgError.DropUnreachable, $"{path}/drop");
                }

                // Uma ordem nova: a de ataque acaba aqui.
                var (freed, cut) = Combat.Interrupt(calm, at, "cancelled");
                events.AddRange(cut);
                var fetch = new Fetch(drop.Number, -1, -1, body.X, body.Y, 0);
                return (freed with { Fighters = Combat.With(freed.Fighters!, at, freed.Fighters![at] with { Fetch = fetch }) }, events);
            }

            default:
                throw new ArgumentException($"unsupported loot command {command.GetType().Name}", nameof(command));
        }
    }

    /// <summary>Desiste da ida, se há uma, e para o corpo que ela conduzia.</summary>
    internal static SpatialState Halt(SpatialState state, int at)
    {
        if (state.Fighters is not { } fighters || fighters[at].Fetch is null)
        {
            return state;
        }

        return state with
        {
            Fighters = Combat.With(fighters, at, fighters[at] with { Fetch = null }),
            Bodies = Combat.With(state.Bodies, at, state.Bodies[at] with { Moving = false }),
        };
    }

    /// <summary>LOTE-048-B-R1: conduz quem vai até um drop, depois das ordens de ataque e antes do movimento.</summary>
    internal static SpatialState Pursue(SpatialRules rules, SpatialState state, List<RpgEvent> events)
    {
        if (rules.Rewards is not { Fetch: true })
        {
            return state;
        }

        for (var i = 0; i < state.Combatants.Count; i++)
        {
            if (state.Fighters![i].Fetch is { } fetch)
            {
                state = Pursue(rules, state, i, fetch, events);
            }
        }

        return state;
    }

    private static SpatialState Pursue(SpatialRules rules, SpatialState state, int i, Fetch fetch, List<RpgEvent> events)
    {
        var (body, now) = (state.Bodies[i], state.Tick);
        if (state.Drops!.FirstOrDefault(d => d.Number == fetch.Drop) is not { } drop)
        {
            return Release(state, i, "gone", events);
        }

        if (!body.Grounded)
        {
            return state;
        }

        if (Near(rules, body, drop) && Walkable(rules, body, drop))
        {
            var (taken, problem) = Take(rules, state, i, drop, now + 1, events);
            return problem is null ? taken : Release(state, i, problem == RpgError.GoldLimit ? "limit" : "full", events);
        }

        if (!Combat.Within(body, Moved(body, drop), Combat.PursuitLimit))
        {
            return Release(state, i, "unreachable", events);
        }

        // O drop não anda: a rota só é refeita ao chegar ao ponto ou ao travar. Refazê-la de um ponto fora do centro da célula,
        // junto a uma quina, perderia o caminho que já servia.
        if ((now + i) % Behaviours.ThinkTicks == 0)
        {
            var stuck = Behaviours.Stuck(body, fetch.LastX, fetch.LastY);
            fetch = fetch with { LastX = body.X, LastY = body.Y, Stalls = stuck ? fetch.Stalls + 1 : 0 };
            if (fetch.Stalls >= Behaviours.MaxStalls)
            {
                return Release(state, i, "unreachable", events);
            }

            if (stuck && fetch.Stalls > 1)
            {
                fetch = fetch with { WayX = -1 };
            }
        }

        if (fetch.WayX < 0 || Reached(body, fetch.WayX, fetch.WayY))
        {
            if (Way(rules, state, i, drop) is not { } way)
            {
                return Release(state, i, "unreachable", events);
            }

            fetch = fetch with { WayX = way.X, WayY = way.Y };
        }

        return state with
        {
            Fighters = Combat.With(state.Fighters!, i, state.Fighters![i] with { Fetch = fetch }),
            Bodies = Combat.With(state.Bodies, i, body with { Moving = true, Heading = Behaviours.Toward(fetch.WayX - body.X, fetch.WayY - body.Y) }),
        };
    }

    /// <summary>
    /// Chegou ao ponto da rota: mais perto que o alcance das criaturas, porque a próxima perna sai daqui e, longe do centro da
    /// célula, pode não existir. Três quartos de um passo garantem que ninguém fica indo e voltando.
    /// </summary>
    private static bool Reached(Body body, long x, long y)
    {
        var near = Math.Max(60_000, body.Speed / Motion.TickRate * 3 / 4);
        return Math.Abs(body.X - x) <= near && Math.Abs(body.Y - y) <= near;
    }

    /// <summary>
    /// O próximo ponto até poder coletar, pela mesma navegação do combate; nulo se não há caminho. A grade não volta pela célula
    /// de onde sai: num canto apertado, primeiro vai ao centro dela.
    /// </summary>
    private static (long X, long Y)? Way(SpatialRules rules, SpatialState state, int i, Drop drop)
    {
        var body = state.Bodies[i];
        var others = Behaviours.Others(state.Combatants, state.Bodies, i, -1);
        (long X, long Y)? From(long fromX, long fromY) => Navigation.Next(rules, others, fromX, fromY, drop.X, drop.Y,
            (x, y) => Behaviours.Standing(rules, body, x, y) is var there && Near(rules, there, drop) && Walkable(rules, there, drop),
            0, 0, 0, Combat.SearchLimit);

        if (From(body.X, body.Y) is { } way)
        {
            return way;
        }

        var (cx, cy) = ((body.X / Navigation.Cell * Navigation.Cell) + (Navigation.Cell / 2), (body.Y / Navigation.Cell * Navigation.Cell) + (Navigation.Cell / 2));
        return (cx != body.X || cy != body.Y) && Navigation.Straight(rules, others, body.X, body.Y, cx, cy) && From(cx, cy) is not null ? (cx, cy) : null;
    }

    private static SpatialState Release(SpatialState state, int i, string reason, List<RpgEvent> events)
    {
        events.Add(new Released(state.Tick + 1, state.Combatants[i].Id, state.Fighters![i].Fetch!.Id, reason));
        return Halt(state, i);
    }

    /// <summary>
    /// O fim do tick, depois do movimento: expira o que venceu e, para quem ligou a coleta automática, recolhe o que está ao
    /// alcance e cabe. O que não couber fica, sem aviso, até caber ou expirar. Não move quem anda à mão nem mexe no combate.
    /// </summary>
    internal static SpatialState Close(SpatialRules rules, SpatialState state, List<RpgEvent> events)
    {
        if (state.Drops is not { Count: > 0 } drops)
        {
            return state;
        }

        bool Due(Drop drop) => !drop.Lasting && drop.Until <= state.Tick;
        if (drops.Any(Due))
        {
            foreach (var old in drops.Where(Due))
            {
                events.Add(new Expired(state.Tick, old.Source, old.Id, old.Item, old.Quantity));
            }

            state = state with { Drops = [.. drops.Where(d => !Due(d))] };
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

    /// <summary>Quem recebeu, já com o Ouro ou o item; ou o motivo de não caber.</summary>
    private static (Combatant? Owner, RpgError? Problem) Give(SpatialRules rules, Combatant actor, string? item, int quantity)
    {
        if (item is null)
        {
            return actor.Gold > MaxGold - quantity ? (null, RpgError.GoldLimit) : (actor with { Gold = actor.Gold + quantity }, null);
        }

        var stored = Fit(rules.Combat.Wares!, actor.Belongings!, actor.Id, item, quantity);
        return stored is null ? (null, RpgError.InventoryFull) : (actor with { Belongings = stored }, null);
    }

    private static (SpatialState State, RpgError? Problem) Take(SpatialRules rules, SpatialState state, int at, Drop drop, long tick, List<RpgEvent> events)
    {
        var (actor, problem) = Give(rules, state.Combatants[at], drop.Item, drop.Quantity);
        if (actor is null)
        {
            return (state, problem);
        }

        events.Add(new Collected(tick, actor.Id, drop.Id, drop.Item, drop.Quantity, actor.Gold));
        var after = state with { Combatants = Combat.With(state.Combatants, at, actor), Drops = [.. state.Drops!.Where(d => d.Number != drop.Number)] };
        // Coletado por qualquer modo, quem ia até ele já chegou.
        return (after.Fighters?[at].Fetch?.Drop == drop.Number ? Halt(after, at) : after, null);
    }

    private static Drop Named(SpatialState state, string id, string path) =>
        state.Drops!.FirstOrDefault(d => d.Id == id) ?? throw Fail(RpgError.UnknownDrop, $"{path}/drop");

    private static Body Moved(Body body, Drop drop) => body with { X = drop.X, Y = drop.Y, Z = drop.Z };

    private static Int128 Squared(long dx, long dy, long dz) => ((Int128)dx * dx) + ((Int128)dy * dy) + ((Int128)dz * dz);

    private static bool Near(SpatialRules rules, Body body, Drop drop)
    {
        Int128 range = rules.Rewards!.Range;
        return Squared(body.X - drop.X, body.Y - drop.Y, body.Z - drop.Z) <= range * range;
    }

    /// <summary>Dá para ir a pé em linha reta até o drop: sem parede, sem degrau alto nem queda no caminho.</summary>
    private static bool Walkable(SpatialRules rules, Body body, Drop drop) => Navigation.Straight(rules, [], body.X, body.Y, drop.X, drop.Y);

    private static RpgViolation Fail(RpgError error, string path) => new(error, path);
}
