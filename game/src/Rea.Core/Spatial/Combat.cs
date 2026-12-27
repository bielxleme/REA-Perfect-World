using Rea.Core.Rpg;

namespace Rea.Core.Spatial;

// LOTE-047-A (EXPERIMENTAL, somente dados sintéticos): o ciclo de um ataque no espaço contínuo, igual para personagens e
// criaturas. Dano, defesa, XP e recompensa continuam os do B2 (Battle); aqui se decide só quando e se o golpe acerta.

/// <summary>Só distingue a apresentação e o alcance esperado; a regra do acerto é a mesma (sem projétil físico).</summary>
public enum Style
{
    Melee,
    Ranged,
}

/// <summary>
/// Um ataque configurável, em ticks e unidades: preparação, recuperação, intervalo entre o início de dois ataques e alcance
/// centro a centro. Não tem potência: o dano é sempre o do ataque básico.
/// </summary>
public sealed record AttackProfile(string Id, Style Style, int Windup, int Recovery, int Interval, long Range);

public enum Stage
{
    None,
    Windup,
    Recovery,
}

/// <summary>
/// Intenção do jogador: atacar <see cref="Target"/> (na vida <see cref="Life"/>) até cancelar ou o alvo deixar de valer.
/// <see cref="WayX"/>: próximo ponto da rota (−1 = nenhum). <see cref="LastX"/> e <see cref="Stalls"/> detectam travamento.
/// </summary>
/// <remarks>
/// LOTE-047-B: <see cref="Ability"/> é uma habilidade pendente, que sai uma vez só; depois dela a ordem continua com
/// <see cref="Attack"/>, se houver. Uma habilidade sobre si mesmo, sem ataque ordenado, tem o próprio como alvo.
/// </remarks>
public sealed record Order(string? Attack, string Target, long Life, long WayX, long WayY, long LastX, long LastY, int Stalls, string? Ability = null);

/// <summary>LOTE-047-B: a habilidade volta a poder ser usada no tick <see cref="Until"/>.</summary>
public sealed record Cooldown(string Ability, long Until);

/// <summary>
/// Estado de combate de uma entidade, salvo com o resto. <see cref="Life"/> conta os ressurgimentos: um golpe preparado
/// contra uma vida não vale para a seguinte. <see cref="Until"/>: tick do impacto, ou do fim da recuperação.
/// </summary>
/// <remarks>
/// LOTE-047-B: numa habilidade em andamento, <see cref="Ability"/> no lugar de <see cref="Attack"/>. <see cref="Cooldowns"/>: as
/// recargas em curso, por id.
/// </remarks>
public sealed record Fighter(long Life, Stage Stage, string? Attack, string? Target, long TargetLife, long Until, Order? Order,
    string? Ability = null, IReadOnlyList<Cooldown>? Cooldowns = null, Fetch? Fetch = null, Journey? Travel = null)
{
    public static readonly Fighter Fresh = new(0, Stage.None, null, null, 0, 0, null);

    public Fighter Idle() => Fresh with { Life = Life, Order = Order, Cooldowns = Cooldowns, Fetch = Fetch, Travel = Travel };
}

/// <summary>Catálogo de ataques e os de cada entidade, na ordem do estado. O primeiro é o que uma criatura usa.</summary>
public sealed class Armory(IReadOnlyDictionary<string, AttackProfile> profiles, IReadOnlyList<IReadOnlyList<string>> known)
{
    public IReadOnlyDictionary<string, AttackProfile> Profiles { get; } = profiles;

    public IReadOnlyList<IReadOnlyList<string>> Known { get; } = known;

    public int LongestInterval { get; } = profiles.Values.Select(p => p.Interval).DefaultIfEmpty(0).Max();
}

public static class Combat
{
    public const int MaxProfiles = 64;
    public const int MaxKnown = 8;
    public const int MaxPhase = 300;
    public const int MaxInterval = Field.MaxRecovery;

    /// <summary>Folga com que a aproximação entra no alcance (no máximo um terço dele).</summary>
    public const long Slack = 500_000;
    public const long MinRange = Behaviours.MinAttackRange;
    public const long MaxRange = 30 * Motion.Unit;

    /// <summary>Além disto o alvo não é ordenado nem seguido.</summary>
    public const long PursuitLimit = 30 * Motion.Unit;
    public const int SearchLimit = Behaviours.ReturnLimit;

    public static bool Valid(AttackProfile p)
    {
        ArgumentNullException.ThrowIfNull(p);
        return p.Windup is >= 1 and <= MaxPhase && p.Recovery is >= 1 and <= MaxPhase
            && p.Interval >= p.Windup + p.Recovery && p.Interval <= MaxInterval && p.Range is >= MinRange and <= MaxRange;
    }

    /// <summary>Alvo elegível: vivo e do outro tipo (personagem × criatura).</summary>
    public static bool Eligible(Combatant actor, Combatant target)
    {
        ArgumentNullException.ThrowIfNull(actor);
        ArgumentNullException.ThrowIfNull(target);
        return target.Alive && target.Kind != actor.Kind;
    }

    /// <summary>O critério único de acerto, para jogador e criaturas: distância nos três eixos e linha de visão.</summary>
    public static bool CanHit(SpatialRules rules, Body from, Body to, long range)
    {
        ArgumentNullException.ThrowIfNull(rules);
        return Within(from, to, range) && Navigation.LineOfSight(rules.Terrain!, from, to);
    }

    public static bool Within(Body from, Body to, long range) => Field.SquaredDistance(from, to) <= (Int128)range * range;

    /// <summary>Começa a preparação: para, encara o alvo e conta o intervalo. O dano só vem em <see cref="Resolve"/>.</summary>
    internal static void Begin(AttackProfile profile, Combatant[] combatants, Body[] bodies, Fighter[] fighters, int i, int target, long now, List<RpgEvent> events)
    {
        var (body, prey) = (bodies[i], bodies[target]);
        var impact = checked(now + profile.Windup);
        fighters[i] = fighters[i] with
        {
            Stage = Stage.Windup, Attack = profile.Id, Target = combatants[target].Id, TargetLife = fighters[target].Life, Until = impact,
        };
        bodies[i] = body with
        {
            Moving = false, Heading = Behaviours.Toward(prey.X - body.X, prey.Y - body.Y), ReadyAt = checked(now + profile.Interval),
        };
        events.Add(new Swung(now + 1, combatants[i].Id, combatants[target].Id, profile.Id, "windup", impact, null));
    }

    /// <summary>
    /// Impactos e fins de recuperação do tick, na ordem das entidades: quem cai antes, no mesmo tick, não golpeia. Alvo,
    /// vida do alvo, alcance e linha de visão são conferidos de novo aqui; se algo falha, o golpe erra e não há dano.
    /// </summary>
    internal static SpatialState Resolve(SpatialRules rules, SpatialState state, List<RpgEvent> events)
    {
        for (var i = 0; i < state.Combatants.Count; i++)
        {
            var fighter = state.Fighters![i];
            if (fighter.Stage == Stage.None || state.Tick < fighter.Until)
            {
                continue;
            }

            state = fighter.Stage == Stage.Windup && fighter.Ability is not null ? Abilities.Land(rules, state, i, events)
                : fighter.Stage == Stage.Windup ? Impact(rules, state, i, fighter, events)
                : state with { Fighters = With(state.Fighters, i, fighter.Idle()) };
        }

        return state;
    }

    private static SpatialState Impact(SpatialRules rules, SpatialState state, int i, Fighter fighter, List<RpgEvent> events)
    {
        var profile = rules.Armory!.Profiles[fighter.Attack!];
        var target = Field.Find(state, fighter.Target!);
        var (actor, victim) = (state.Combatants[i], state.Combatants[target]);
        var miss = Miss(rules, state, i, target, fighter.TargetLife, profile.Range);
        var until = checked(state.Tick + profile.Recovery);
        events.Add(new Swung(state.Tick + 1, actor.Id, victim.Id, profile.Id, miss is null ? "impact" : "miss", until, miss));
        state = state with { Fighters = With(state.Fighters!, i, fighter with { Stage = Stage.Recovery, Until = until }) };

        // O golpe é o ataque básico do B2, contra o alvo deste ataque (que pode já não ser o selecionado).
        return miss is null ? Act(rules, state, new Burst(actor.Id, victim.Id, null, Battle.AttackPower), events) : state;
    }

    /// <summary>Por que um golpe preparado contra aquela vida do alvo não acerta agora; nulo se acerta.</summary>
    internal static string? Miss(SpatialRules rules, SpatialState state, int i, int target, long life, long range) =>
        state.Fighters![target].Life != life ? "respawned"
            : !Eligible(state.Combatants[i], state.Combatants[target]) ? "defeated"
            : !Within(state.Bodies[i], state.Bodies[target], range) ? "range"
            : !Navigation.LineOfSight(rules.Terrain!, state.Bodies[i], state.Bodies[target]) ? "sight" : null;

    /// <summary>Um passo do B2 já validado, com a reação das criaturas e o que a queda de alguém encerra.</summary>
    internal static SpatialState Act(SpatialRules rules, SpatialState state, RpgCommand step, List<RpgEvent> events)
    {
        var (after, produced) = Battle.Step(rules.Combat, new BattleState(state.Tick, state.Random, state.Combatants), step, 0);
        Body[] bodies = [.. state.Bodies.Select((b, j) => b.Moving && !after.Combatants[j].Alive ? b with { Moving = false } : b)];
        (state, var observed) = Behaviours.Observe(rules, state with { Random = after.Random, Combatants = after.Combatants, Bodies = bodies }, produced);
        events.AddRange(observed);
        state = Looting.Reward(rules, state, observed, events); // LOTE-048-B: uma vez por derrota
        return Settle(Quests.Observe(rules, state, observed, events)); // LOTE-049-A: e conta para as missões de quem derrubou
    }

    /// <summary>
    /// Quem caiu larga o golpe, a ordem e as recargas; a contagem de vidas fica. LOTE-050-A: o personagem que volta a um ponto seguro
    /// (com <see cref="Vitals"/>, só no 0.13.0) guarda as recargas, que seguem correndo: cair não as zera.
    /// </summary>
    internal static SpatialState Settle(SpatialState state)
    {
        if (state.Fighters is not { } fighters)
        {
            return state;
        }

        for (var i = 0; i < fighters.Count; i++)
        {
            var keeps = state.Combatants[i].Vitals is not null;
            if (!state.Combatants[i].Alive && (fighters[i].Stage != Stage.None || fighters[i].Order is not null || fighters[i].Fetch is not null
                || fighters[i].Travel is not null || (!keeps && fighters[i].Cooldowns is { Count: > 0 })))
            {
                fighters = With(fighters, i, Fighter.Fresh with { Life = fighters[i].Life, Cooldowns = keeps ? fighters[i].Cooldowns : null });
            }
        }

        state = state with { Fighters = fighters };
        return state.Combatants[0].Effects is null ? state : Abilities.Settle(state);
    }

    /// <summary>
    /// A ordem do jogador: guarda a intenção, sem custo e a qualquer momento. Repetir a mesma ordem não muda nada.
    /// Quem aproxima e golpeia é <see cref="Pursue(SpatialRules, SpatialState, List{RpgEvent})"/>, e só enquanto a ordem existir.
    /// </summary>
    internal static SpatialState Engage(SpatialRules rules, SpatialState state, int at, string attack, string path)
    {
        if (!rules.Armory!.Known[at].Contains(attack, StringComparer.Ordinal))
        {
            throw new RpgViolation(RpgError.AttackNotKnown, $"{path}/attack");
        }

        var target = Prey(state, at, path);
        var (name, body) = (state.Combatants[target].Id, state.Bodies[at]);
        var (fighter, life) = (state.Fighters![at], state.Fighters[target].Life);
        var old = fighter.Order;
        if (old is not null && old.Attack == attack && old.Target == name && old.Life == life)
        {
            return state;
        }

        // Uma habilidade pendente sai antes do ataque, se ainda vale para ele.
        var pending = old?.Ability is { } ability && (Abilities.SelfCentred(rules.Repertoire!.Abilities[ability], old.Target, state.Combatants[at].Id)
            || (old.Target == name && old.Life == life)) ? ability : null;
        return state with { Fighters = With(state.Fighters, at, fighter with { Order = new Order(attack, name, life, -1, -1, body.X, body.Y, 0, pending) }) };
    }

    /// <summary>O alvo selecionado, se uma ordem contra ele pode ser aceita.</summary>
    internal static int Prey(SpatialState state, int at, string path)
    {
        var actor = state.Combatants[at];
        var target = Field.Find(state, actor.Target ?? throw new RpgViolation(RpgError.NoTarget, path));
        if (!Eligible(actor, state.Combatants[target]))
        {
            throw new RpgViolation(RpgError.InvalidTarget, path);
        }

        return Within(state.Bodies[at], state.Bodies[target], PursuitLimit) ? target : throw new RpgViolation(RpgError.OutOfRange, path);
    }

    /// <summary>
    /// Cancela a preparação e a ordem (a recuperação segue até o fim, sem prender o movimento). O intervalo já contado fica:
    /// cancelar não adianta o próximo ataque. Sem nada a cancelar, devolve o mesmo estado. LOTE-048-B-R1: também desiste da ida
    /// até um drop, menos quando só se trocou de alvo.
    /// </summary>
    internal static (SpatialState State, List<RpgEvent> Events) Interrupt(SpatialState state, int at, string reason)
    {
        var events = new List<RpgEvent>();
        if (state.Fighters is not { } fighters)
        {
            return (state, events);
        }

        var id = state.Combatants[at].Id;
        if (fighters[at].Fetch is { } fetch && reason != "retargeted")
        {
            events.Add(new Released(state.Tick + 1, id, fetch.Id, "cancelled"));
            state = Looting.Halt(state, at);
            fighters = state.Fighters!;
        }

        if (reason != "retargeted")
        {
            state = Spatial.Travel.Cancel(state, at, events); // LOTE055-A: o controle manual vence a viagem
            fighters = state.Fighters!;
        }

        var fighter = fighters[at];
        if (fighter.Stage == Stage.Windup)
        {
            events.Add(fighter.Ability is { } ability
                ? new Invoked(state.Tick + 1, id, fighter.Target!, ability, "cancelled", state.Tick, reason)
                : new Swung(state.Tick + 1, id, fighter.Target!, fighter.Attack!, "cancelled", state.Tick, reason));
            fighter = fighter.Idle();
            state = state with { Fighters = With(fighters, at, fighter) };
        }

        return fighter.Order is null ? (state, events) : (Release(state, at, reason, events), events);
    }

    /// <summary>
    /// Aproximação e início dos ataques ordenados, depois das criaturas e antes do movimento. Usa a rota, as colisões e a
    /// detecção de travamento das criaturas. A ordem acaba quando o alvo cai ou fica inalcançável.
    /// </summary>
    internal static SpatialState Pursue(SpatialRules rules, SpatialState state, List<RpgEvent> events)
    {
        for (var i = 0; i < state.Combatants.Count; i++)
        {
            if (state.Fighters![i].Order is not null)
            {
                state = Pursue(rules, state, i, events);
            }
        }

        return state;
    }

    private static SpatialState Pursue(SpatialRules rules, SpatialState state, int i, List<RpgEvent> events)
    {
        var (fighter, body, now) = (state.Fighters![i], state.Bodies[i], state.Tick);
        var order = fighter.Order!;
        var ability = order.Ability is { } pending ? rules.Repertoire!.Abilities[pending] : null;
        if (ability is not null && Abilities.SelfCentred(ability, order.Target, state.Combatants[i].Id))
        {
            return !body.Grounded ? state
                : fighter.Stage == Stage.None ? Abilities.Begin(rules, state, i, ability, i, events)
                : body.Moving ? state with { Bodies = With(state.Bodies, i, body with { Moving = false }) } : state;
        }

        var target = Field.Find(state, order.Target);
        if (state.Fighters[target].Life != order.Life || !Eligible(state.Combatants[i], state.Combatants[target]))
        {
            return Release(state, i, "defeated", events);
        }

        var prey = state.Bodies[target];
        if (!Within(body, prey, PursuitLimit))
        {
            return Release(state, i, "unreachable", events);
        }

        if (!body.Grounded)
        {
            return state;
        }

        if (fighter.Stage != Stage.None)
        {
            return body.Moving ? state with { Bodies = With(state.Bodies, i, body with { Moving = false }) } : state;
        }

        var range = ability is null ? rules.Armory!.Profiles[order.Attack!].Range : Abilities.Reach(ability);
        // Com alguém andando, entra no alcance com folga, para o alvo não sair dele na preparação; uma habilidade híbrida pode
        // declarar a sua própria margem. Ela só antecipa a posição de início, nunca diminui o alcance real do impacto.
        var margin = ability is { } configured && Abilities.Margin(configured) > 0
            ? Abilities.Margin(configured) : Math.Min(range / 3, Slack);
        var closing = (body.Moving || prey.Moving) && order.Stalls == 0 && !Within(body, prey, range - margin);
        if (!closing && CanHit(rules, body, prey, range))
        {
            if (ability is not null)
            {
                return Abilities.Begin(rules, state, i, ability, target, events);
            }

            Body[] bodies = [.. state.Bodies];
            Fighter[] fighters = [.. state.Fighters];
            fighters[i] = fighter with { Order = order with { WayX = -1, WayY = -1, LastX = body.X, LastY = body.Y, Stalls = 0 } };
            bodies[i] = body with { Moving = false, Heading = Behaviours.Toward(prey.X - body.X, prey.Y - body.Y) };
            if (now >= body.ReadyAt)
            {
                Begin(rules.Armory!.Profiles[order.Attack!], [.. state.Combatants], bodies, fighters, i, target, now, events);
            }

            return state with { Bodies = bodies, Fighters = fighters };
        }

        var think = (now + i) % Behaviours.ThinkTicks == 0;
        if (think)
        {
            order = order with { LastX = body.X, LastY = body.Y, Stalls = Behaviours.Stuck(body, order.LastX, order.LastY) ? order.Stalls + 1 : 0 };
            if (order.Stalls >= Behaviours.MaxStalls)
            {
                return Release(state, i, "unreachable", events);
            }
        }

        if (think || order.WayX < 0 || Behaviours.Arrived(body, order.WayX, order.WayY))
        {
            var others = Behaviours.Others(state.Combatants, state.Bodies, i, target);
            bool Reaches(long x, long y) => CanHit(rules, Behaviours.Standing(rules, body, x, y), prey, range);
            var found = Navigation.Next(rules, others, body.X, body.Y, prey.X, prey.Y, Reaches, 0, 0, 0, SearchLimit)
                ?? (state.Combatants[i].Kind == Kind.Character
                    ? Navigation.Recover(rules, others, body.X, body.Y, prey.X, prey.Y, Reaches, SearchLimit) // só a saída da beira
                    : null);
            if (found is not { } way)
            {
                return Release(state, i, "unreachable", events);
            }

            order = order with { WayX = way.X, WayY = way.Y };
        }

        return state with
        {
            Fighters = With(state.Fighters, i, fighter with { Order = order }),
            Bodies = With(state.Bodies, i, body with { Moving = true, Heading = Behaviours.Toward(order.WayX - body.X, order.WayY - body.Y) }),
        };
    }

    private static SpatialState Release(SpatialState state, int i, string reason, List<RpgEvent> events)
    {
        var fighter = state.Fighters![i];
        events.Add(new Disengaged(state.Tick + 1, state.Combatants[i].Id, fighter.Order!.Target, reason));
        return state with
        {
            Fighters = With(state.Fighters, i, fighter with { Order = null }),
            Bodies = With(state.Bodies, i, state.Bodies[i] with { Moving = false }),
        };
    }

    internal static T[] With<T>(IReadOnlyList<T> list, int index, T value)
    {
        T[] copy = [.. list];
        copy[index] = value;
        return copy;
    }
}
