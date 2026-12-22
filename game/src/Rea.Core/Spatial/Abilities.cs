using Rea.Core.Rpg;

namespace Rea.Core.Spatial;

// LOTE-047-B (EXPERIMENTAL, somente dados sintéticos): habilidades orientadas a dados sobre o ciclo de ataque do 047-A. A ordem,
// a aproximação, a preparação, o impacto, a recuperação e o cancelamento são os de Combat.cs; o dano e a cura, os do B2.

public enum Aim
{
    /// <summary>O alvo selecionado, do outro tipo.</summary>
    Enemy,

    /// <summary>Quem usa (ou em volta dele, com raio). Não precisa de alvo nem se aproxima.</summary>
    Self,
}

/// <summary>
/// Uma habilidade, só com dados: ticks e unidades. <see cref="Learned"/>: só quem a aprendeu a usa. <see cref="Cast"/>: 0 é
/// instantânea. <see cref="Radius"/>: 0 é um alvo só; senão, em volta do alvo ou de quem usa. <see cref="Name"/>,
/// <see cref="Description"/>, <see cref="Animation"/> e <see cref="Visual"/> são da apresentação: nenhuma regra os lê.
/// <see cref="ApproachSelectedTarget"/> permite que uma área nociva autocentrada use a seleção como guia de aproximação.
/// <see cref="ApproachMargin"/> é a folga configurada antes do alcance real, somente enquanto esse alvo se move.
/// </summary>
public sealed record Ability(string Id, string Name, string Description, long Level, bool Learned, long Cost, int Cast, int Recovery, int Cooldown,
    Aim Aim, long Range, long Radius, IReadOnlyList<EffectSpec> Effects, string Animation, string Visual, bool ApproachSelectedTarget, long ApproachMargin);

/// <summary>Catálogo versionado de habilidades, como o cenário o declara.</summary>
public sealed record AbilityCatalog(string Id, string Version, IReadOnlyList<Ability> Entries);

/// <summary>O catálogo já validado, por id.</summary>
public sealed class Repertoire(IReadOnlyDictionary<string, Ability> abilities)
{
    public IReadOnlyDictionary<string, Ability> Abilities { get; } = abilities;

    public int LongestRecovery { get; } = abilities.Values.Select(a => a.Recovery).DefaultIfEmpty(0).Max();
}

public static class Abilities
{
    public const int MaxAbilities = 64;
    public const int MaxLearned = 16;
    public const int MaxEffects = 4;
    public const int MaxStacks = 10;
    public const int MaxCooldown = 27_000;
    public const int MaxDuration = 27_000;
    public const long MaxModifier = 500;
    public const long MaxRadius = 15 * Motion.Unit;

    /// <summary>
    /// Uma área nociva autocentrada configurada explicitamente também pode aproveitar um inimigo selecionado para chegar perto dele.
    /// Continua centrada em quem usa: sem seleção, sai imediatamente no local; com seleção válida, só guia a aproximação.
    /// A opção não muda save nem o centro do efeito.
    /// </summary>
    public static bool Hybrid(Ability ability) => ability.Aim == Aim.Self && ability.ApproachSelectedTarget;

    /// <summary>Alcance que vale para selecionar uma posição de impacto. A área híbrida mede do usuário até o alvo-guia.</summary>
    public static long Reach(Ability ability) => Hybrid(ability) ? ability.Radius : ability.Range;

    /// <summary>A folga configurada não reduz o alcance do impacto; apenas evita começar a preparação tarde contra alvo móvel.</summary>
    public static long Margin(Ability ability) => Hybrid(ability) ? ability.ApproachMargin : 0;

    /// <summary>Uma ordem de área híbrida só é autocentrada quando cita o próprio usuário.</summary>
    public static bool SelfCentred(Ability ability, string target, string owner) => ability.Aim == Aim.Self && (!Hybrid(ability) || target == owner);

    public static bool Valid(Ability a)
    {
        ArgumentNullException.ThrowIfNull(a);
        return a.Level >= 1 && a.Cost >= 0 && a.Cast is >= 0 and <= Combat.MaxPhase && a.Recovery is >= 1 and <= Combat.MaxPhase
            && a.Cooldown is >= 0 and <= MaxCooldown && a.Radius is >= 0 and <= MaxRadius
            && (a.Aim == Aim.Self ? a.Range == 0 : a.Range is >= Combat.MinRange and <= Combat.MaxRange)
            && a.Effects.Count is >= 1 and <= MaxEffects && a.Effects.All(Valid)
            // Sobre si mesmo e sem raio, um efeito nocivo não teria em quem cair.
            && (a.Aim == Aim.Enemy || a.Radius > 0 || !a.Effects.Any(e => e.Harmful))
            && (!a.ApproachSelectedTarget
                ? a.ApproachMargin == 0
                : a.Aim == Aim.Self && a.Radius > 0 && a.Effects.Any(e => e.Harmful) && a.ApproachMargin >= 0 && a.ApproachMargin < a.Radius);
    }

    internal static bool Valid(EffectSpec e) => e.Power is >= 1 and <= Battle.MaxPower && e.Kind switch
    {
        EffectKind.Damage or EffectKind.Heal => e.Duration == 0 && e.Period == 0 && e.Stacks == 1,
        EffectKind.Buff or EffectKind.Debuff => e.Power <= MaxModifier && e.Period == 0 && Lasts(e),
        EffectKind.Dot => e.Period >= 1 && e.Period <= e.Duration && e.Duration % e.Period == 0 && Lasts(e),
        _ => false,
    };

    private static bool Lasts(EffectSpec e) => e.Duration is >= 1 and <= MaxDuration && e.Stacks is >= 1 and <= MaxStacks;

    /// <summary>Valida o catálogo e o que cada entidade aprendeu, e escreve isso nos <paramref name="combatants"/>.</summary>
    internal static Repertoire Load(SpatialScenario scenario, Combatant[] combatants)
    {
        var (entries, learned) = (scenario.Abilities!.Entries, scenario.Learned);
        if (scenario.Attacks is null || learned is null || learned.Count != scenario.Combat.Entities.Count)
        {
            throw new ArgumentException("abilities need the attack cycle and one list per entity", nameof(scenario));
        }

        var abilities = new Dictionary<string, Ability>(StringComparer.Ordinal);
        for (var index = 0; index < entries.Count; index++)
        {
            if (index >= MaxAbilities || !Valid(entries[index]) || !abilities.TryAdd(entries[index].Id, entries[index]))
            {
                throw new RpgViolation(RpgError.InvalidDefinition, $"/abilities/entries/{index}");
            }
        }

        for (var index = 0; index < learned.Count; index++)
        {
            var known = learned[index];
            if (known.Count > MaxLearned || known.Distinct(StringComparer.Ordinal).Count() != known.Count)
            {
                throw new RpgViolation(RpgError.InvalidDefinition, $"/entities/{index}/abilities");
            }

            for (var k = 0; k < known.Count; k++)
            {
                if (!abilities.ContainsKey(known[k]))
                {
                    throw new RpgViolation(RpgError.UnknownAbility, $"/entities/{index}/abilities/{k}");
                }
            }

            var at = Array.FindIndex(combatants, c => c.Id == scenario.Combat.Entities[index].Id);
            combatants[at] = combatants[at] with { Abilities = known, Effects = [] };
        }

        return new Repertoire(abilities);
    }

    /// <summary>
    /// O que impede <paramref name="at"/> de usar a habilidade agora, sem olhar o alvo; nulo se nada. É a mesma conferência no
    /// pedido, no início e no impacto.
    /// </summary>
    public static RpgError? Refusal(SpatialState state, int at, Ability ability)
    {
        ArgumentNullException.ThrowIfNull(state);
        ArgumentNullException.ThrowIfNull(ability);
        var actor = state.Combatants[at];
        return ability.Learned && !actor.Abilities!.Contains(ability.Id, StringComparer.Ordinal) ? RpgError.AbilityNotKnown
            : actor.Level < ability.Level ? RpgError.LevelTooLow
            : (state.Fighters![at].Cooldowns ?? []).Any(c => c.Ability == ability.Id && c.Until > state.Tick) ? RpgError.OnCooldown
            : actor.Energy < ability.Cost ? RpgError.NotEnoughEnergy : null;
    }

    private static string? Reason(RpgError? error) => error switch
    {
        null => null,
        RpgError.AbilityNotKnown => "learning",
        RpgError.LevelTooLow => "level",
        RpgError.OnCooldown => "cooldown",
        _ => "energy",
    };

    /// <summary>
    /// O pedido do jogador: confere tudo e deixa a habilidade pendente na ordem, sem custo. Ela sai uma vez só, assim que quem
    /// a usa estiver livre (e, contra um alvo, ao alcance e à vista). Repetir o pedido pendente não muda nada; outro o troca.
    /// </summary>
    internal static SpatialState Invoke(SpatialRules rules, SpatialState state, int at, string id, string path)
    {
        if (!rules.Repertoire!.Abilities.TryGetValue(id, out var ability))
        {
            throw new RpgViolation(RpgError.AbilityNotKnown, $"{path}/ability");
        }

        if (Refusal(state, at, ability) is { } error)
        {
            throw new RpgViolation(error, $"{path}/ability");
        }

        var fighter = state.Fighters![at];
        if (fighter.Stage == Stage.Windup && fighter.Ability == id)
        {
            throw new RpgViolation(RpgError.NotReady, path);
        }

        var (body, old) = (state.Bodies[at], fighter.Order);
        // A área híbrida é livre sem seleção. Uma seleção que já não aponta para um inimigo elegível é visualmente ausente e
        // não transforma uma conjuração local em erro; uma seleção elegível continua passando pela validação normal de alcance.
        var chosen = state.Combatants[at].Target;
        var selected = chosen is null ? -1 : Array.FindIndex([.. state.Combatants], combatant => combatant.Id == chosen);
        var guided = Hybrid(ability) && selected >= 0 && Combat.Eligible(state.Combatants[at], state.Combatants[selected]);
        var target = ability.Aim == Aim.Enemy || guided ? Combat.Prey(state, at, path) : at;
        var (name, life) = (state.Combatants[target].Id, state.Fighters[target].Life);
        var selfCentred = target == at;
        if (old is not null && old.Ability == id && (selfCentred || (old.Target == name && old.Life == life)))
        {
            return state;
        }

        var keeps = old?.Attack is not null && (selfCentred || (old.Target == name && old.Life == life));
        var order = keeps ? old! with { WayX = -1, WayY = -1, Stalls = 0, Ability = id } : new Order(null, name, life, -1, -1, body.X, body.Y, 0, id);
        return state with { Fighters = Combat.With(state.Fighters, at, fighter with { Order = order }) };
    }

    /// <summary>
    /// Começa a habilidade pendente sem perder a intenção da ordem: se o alvo sair de alcance ou da vista antes do impacto,
    /// a aproximação pode encontrar uma posição válida outra vez. Instantânea, o impacto é já. Se algo deixou de valer desde
    /// o pedido, ela é descartada sem custo.
    /// </summary>
    internal static SpatialState Begin(SpatialRules rules, SpatialState state, int i, Ability ability, int target, List<RpgEvent> events)
    {
        var (fighter, body, now) = (state.Fighters![i], state.Bodies[i], state.Tick);
        var (actor, victim) = (state.Combatants[i].Id, state.Combatants[target].Id);
        // Begin só é chamado para uma ordem pendente; ainda assim, torna a invariante explícita para
        // que nenhuma desreferência dependa de supressão de nulidade.
        var pendingOrder = fighter.Order ?? throw new InvalidOperationException("A pending ability requires an order.");
        var order = pendingOrder with { WayX = -1, WayY = -1 };
        if (Refusal(state, i, ability) is { } error)
        {
            events.Add(new Invoked(now + 1, actor, victim, ability.Id, "cancelled", now, Reason(error)));
            var discarded = pendingOrder.Attack is null ? null : pendingOrder with { WayX = -1, WayY = -1, Ability = null };
            return state with { Fighters = Combat.With(state.Fighters, i, fighter with { Order = discarded }) };
        }

        var impact = checked(now + ability.Cast);
        var prey = state.Bodies[target];
        fighter = fighter with { Stage = Stage.Windup, Attack = null, Ability = ability.Id, Target = victim, TargetLife = state.Fighters[target].Life, Until = impact, Order = order };
        state = state with
        {
            Fighters = Combat.With(state.Fighters, i, fighter),
            Bodies = Combat.With(state.Bodies, i, body with { Moving = false, Heading = target == i ? body.Heading : Behaviours.Toward(prey.X - body.X, prey.Y - body.Y) }),
        };
        if (ability.Cast == 0)
        {
            return Land(rules, state, i, events);
        }

        events.Add(new Invoked(now + 1, actor, victim, ability.Id, "windup", impact, null));
        return state;
    }

    /// <summary>
    /// O impacto: confere tudo de novo. Só aqui a energia é gasta e a recarga começa, uma vez, e só se a habilidade sai; um
    /// impacto que falha não cobra nada. Uma área em volta de si sai mesmo sem ninguém dentro.
    /// </summary>
    internal static SpatialState Land(SpatialRules rules, SpatialState state, int i, List<RpgEvent> events)
    {
        var (fighter, now) = (state.Fighters![i], state.Tick);
        var ability = rules.Repertoire!.Abilities[fighter.Ability!];
        var target = Field.Find(state, fighter.Target!);
        var (actor, victim) = (state.Combatants[i].Id, state.Combatants[target].Id);
        var miss = Reason(Refusal(state, i, ability)) ?? (target == i ? null : Combat.Miss(rules, state, i, target, fighter.TargetLife, Reach(ability)));
        var retry = miss is "range" or "sight" && fighter.Order?.Ability == ability.Id;
        if (retry)
        {
            // A habilidade ainda não saiu: não cobra, não inicia recarga e volta à navegação já validada em Combat.Pursue.
            // Mantém a mesma vida do alvo para que derrota ou ressurgimento cancelem a intenção normalmente.
            events.Add(new Invoked(now + 1, actor, victim, ability.Id, "miss", now, miss));
            var order = fighter.Order! with { WayX = -1, WayY = -1, LastX = state.Bodies[i].X, LastY = state.Bodies[i].Y, Stalls = 0 };
            return state with
            {
                Fighters = Combat.With(state.Fighters, i, fighter.Idle() with { Order = order }),
                Bodies = Combat.With(state.Bodies, i, state.Bodies[i] with { Moving = false }),
            };
        }

        var until = checked(now + ability.Recovery);
        events.Add(new Invoked(now + 1, actor, victim, ability.Id, miss is null ? "impact" : "miss", until, miss));
        // Uma ordem posterior pode ter substituído a habilidade enquanto esta ainda era conjurada.
        // Só consome a ordem que acabou de impactar; a substituta permanece pendente para o próximo tick.
        var pending = fighter.Order;
        var orderAfterImpact = pending is null ? null
            : pending.Ability != ability.Id ? pending with { WayX = -1, WayY = -1 }
            : pending.Attack is null ? null : pending with { WayX = -1, WayY = -1, Ability = null };
        fighter = fighter with { Stage = Stage.Recovery, Until = until, Order = orderAfterImpact };
        if (miss is null && ability.Cooldown > 0)
        {
            var cooldowns = (fighter.Cooldowns ?? []).Append(new Cooldown(ability.Id, checked(now + ability.Cooldown)));
            fighter = fighter with { Cooldowns = [.. cooldowns.OrderBy(c => c.Ability, StringComparer.Ordinal)] };
        }

        var body = state.Bodies[i];
        state = state with
        {
            Fighters = Combat.With(state.Fighters, i, fighter),
            Bodies = Combat.With(state.Bodies, i, body with { ReadyAt = Math.Max(body.ReadyAt, until) }),
        };
        if (miss is not null)
        {
            return state;
        }

        state = Combat.Act(rules, state, new Pay(actor, ability.Id, ability.Cost), events);
        for (var index = 0; index < ability.Effects.Count; index++)
        {
            var effect = ability.Effects[index];
            foreach (var reached in Reached(rules, state, i, target, ability, effect.Harmful))
            {
                var id = state.Combatants[reached].Id;
                state = effect.Kind switch
                {
                    EffectKind.Damage => Combat.Act(rules, state, new Burst(actor, id, ability.Id, effect.Power), events),
                    EffectKind.Heal => Combat.Act(rules, state, new Restore(actor, id, ability.Id, effect.Power), events),
                    _ => Afflict(rules, state, i, reached, ability.Id, index, effect, events),
                };
            }
        }

        return state;
    }

    /// <summary>
    /// Em quem o efeito cai, na ordem das entidades. Nocivo: os vivos do outro tipo; benéfico: quem usa e, com raio em volta de
    /// si, os seus. O centro é o alvo ou quem usa, e o terreno entre o centro e alguém o protege.
    /// </summary>
    private static List<int> Reached(SpatialRules rules, SpatialState state, int i, int target, Ability ability, bool harmful)
    {
        // A área híbrida se aproxima pelo alvo, mas o círculo e seus efeitos continuam centrados no personagem.
        var center = ability.Aim == Aim.Self ? i : harmful ? target : i;
        var wide = ability.Radius > 0 && (harmful || ability.Aim == Aim.Self);
        var reached = new List<int>();
        for (var j = 0; j < state.Combatants.Count; j++)
        {
            var other = state.Combatants[j];
            if (other.Alive && other.Kind != state.Combatants[i].Kind == harmful
                && (j == center || (wide && Combat.CanHit(rules, state.Bodies[center], state.Bodies[j], ability.Radius))))
            {
                reached.Add(j);
            }
        }

        return reached;
    }

    /// <summary>
    /// Aplica ou renova um efeito temporário. Renovar recomeça o prazo inteiro (não soma) e acrescenta um acúmulo até o teto
    /// da habilidade; o pulso já marcado fica, então renovar não adianta nem atrasa o dano periódico.
    /// </summary>
    internal static SpatialState Afflict(SpatialRules rules, SpatialState state, int i, int target, string ability, int index, EffectSpec spec, List<RpgEvent> events)
    {
        var (actor, victim, now) = (state.Combatants[i], state.Combatants[target], state.Tick);
        var effects = victim.Effects!;
        var old = effects.FirstOrDefault(e => e.Ability == ability && e.Index == index);
        var dot = spec.Kind == EffectKind.Dot;
        var fresh = new ActiveEffect(ability, index, spec, actor.Id, Math.Min(spec.Stacks, (old?.Stacks ?? 0) + 1),
            dot ? Battle.Derive(rules.Combat, actor, "/entities").Attack : 0, dot ? old?.Next ?? checked(now + spec.Period) : 0, checked(now + spec.Duration));
        ActiveEffect[] all = [.. effects.Where(e => e != old).Append(fresh).OrderBy(e => e.Ability, StringComparer.Ordinal).ThenBy(e => e.Index)];
        state = state with { Combatants = Combat.With(state.Combatants, target, victim with { Effects = all }) };
        (state, var observed) = Behaviours.Observe(rules, state, [new Affected(now + 1, actor.Id, victim.Id, ability, index, spec.Kind, fresh.Stacks, fresh.Until)]);
        events.AddRange(observed);
        return state;
    }

    /// <summary>
    /// O começo do tick, antes dos impactos: pulsos devidos e fins de prazo, na ordem das entidades e dos efeitos, e recargas
    /// cumpridas. O último pulso cai no tick em que o efeito termina. O pulso não olha distância nem visão: já foi aplicado.
    /// </summary>
    internal static SpatialState Tick(SpatialRules rules, SpatialState state, List<RpgEvent> events)
    {
        var now = state.Tick;
        for (var i = 0; i < state.Combatants.Count; i++)
        {
            foreach (var old in state.Combatants[i].Effects!)
            {
                // Um pulso anterior, deste tick, pode ter derrubado o alvo ou quem aplicou o efeito.
                if (!state.Combatants[i].Effects!.Contains(old))
                {
                    continue;
                }

                var effect = old;
                if (effect.Spec.Kind == EffectKind.Dot && now >= effect.Next)
                {
                    effect = effect with { Next = checked(effect.Next + effect.Spec.Period) };
                    state = Replace(state, i, old, effect);
                    state = Combat.Act(rules, state, new Burst(effect.Source, state.Combatants[i].Id, effect.Ability, checked(effect.Spec.Power * effect.Stacks), effect.Attack), events);
                }

                if (now >= effect.Until && state.Combatants[i].Effects!.Contains(effect))
                {
                    state = Replace(state, i, effect, null);
                    events.Add(new Faded(now + 1, state.Combatants[i].Id, effect.Ability, effect.Index));
                }
            }

            if (state.Fighters![i].Cooldowns is { Count: > 0 } cooldowns && cooldowns.Any(c => now >= c.Until))
            {
                state = state with { Fighters = Combat.With(state.Fighters, i, state.Fighters[i] with { Cooldowns = [.. cooldowns.Where(c => now < c.Until)] }) };
            }
        }

        return state;
    }

    /// <summary>
    /// Quem caiu perde os próprios efeitos, e os danos periódicos que aplicou acabam com ele: nada antigo alcança uma vida nova
    /// nem dá experiência a quem já caiu. LOTE-050-A: o personagem com <see cref="Vitals"/> (só no 0.13.0) perde só os danos
    /// periódicos sobre ele; os modificadores, bons e ruins, seguem até o prazo, e cair não serve para limpar uma penalidade.
    /// </summary>
    internal static SpatialState Settle(SpatialState state)
    {
        var dead = state.Combatants.Where(c => !c.Alive).Select(c => c.Id).ToHashSet(StringComparer.Ordinal);
        if (dead.Count == 0 || !state.Combatants.Any(c => c.Effects!.Any(e => Over(c, e))))
        {
            return state;
        }

        return state with { Combatants = [.. state.Combatants.Select(c => c.Effects!.Any(e => Over(c, e)) ? c with { Effects = [.. c.Effects!.Where(e => !Over(c, e))] } : c)] };

        bool Over(Combatant c, ActiveEffect e) => e.Spec.Kind == EffectKind.Dot
            ? !c.Alive || dead.Contains(e.Source)
            : !c.Alive && c.Vitals is null;
    }

    private static SpatialState Replace(SpatialState state, int i, ActiveEffect old, ActiveEffect? now)
    {
        var effects = new List<ActiveEffect>();
        foreach (var effect in state.Combatants[i].Effects!)
        {
            if (effect != old)
            {
                effects.Add(effect);
            }
            else if (now is not null)
            {
                effects.Add(now);
            }
        }

        return state with { Combatants = Combat.With(state.Combatants, i, state.Combatants[i] with { Effects = effects }) };
    }
}
