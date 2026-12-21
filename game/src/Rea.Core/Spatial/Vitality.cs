using System.Numerics;
using Rea.Core.Rpg;

namespace Rea.Core.Spatial;

// LOTE-050-A (EXPERIMENTAL, somente dados sintéticos): regeneração natural (G1) e derrota com retorno a um ponto seguro (G2), no
// contrato 0.13.0. Valores provisórios, sem balanceamento. Sem o bloco `vitality`, nada aqui roda e os contratos anteriores ficam iguais.

/// <summary>
/// Regeneração natural: a cada <see cref="Interval"/> ticks, <see cref="Life"/> pontos de vida e <see cref="Energy"/> de energia, na
/// mesma taxa em combate e fora dele. Só um efeito de <see cref="Stat.Recovery"/> a muda.
/// </summary>
public sealed record Regeneration(int Interval, long Life, long Energy);

/// <summary>O retorno: <see cref="Delay"/> ticks depois da queda, com <see cref="Life"/> milésimos da vida máxima.</summary>
public sealed record Revival(int Delay, long Life);

/// <summary>
/// Um ponto seguro do mapa. <see cref="Unlocked"/>: já desbloqueado no começo. Nesta etapa não há como desbloquear outro: a lista
/// guardada por personagem é a arquitetura para isso. <see cref="Name"/> é da apresentação.
/// </summary>
public sealed record HavenSpec(string Id, string Name, long X, long Y, int Heading, bool Unlocked);

/// <summary>O bloco <c>vitality</c> do 0.13.0.</summary>
public sealed record VitalitySpec(string Id, string Version, Regeneration Regeneration, Revival Revival, IReadOnlyList<HavenSpec> Havens);

/// <summary>O bloco já validado; <see cref="Havens"/> na ordem do catálogo, com a altura do chão.</summary>
public sealed class Vitality(Regeneration regeneration, Revival revival, IReadOnlyList<(HavenSpec Spec, long Z)> havens)
{
    public Regeneration Regeneration { get; } = regeneration;

    public Revival Revival { get; } = revival;

    public IReadOnlyList<(HavenSpec Spec, long Z)> Havens { get; } = havens;

    public IReadOnlyDictionary<string, (HavenSpec Spec, long Z)> HavenById { get; } = havens.ToDictionary(h => h.Spec.Id, StringComparer.Ordinal);

    /// <summary>Os pontos desbloqueados no começo, na ordem do catálogo: o que todo personagem recebe.</summary>
    public IReadOnlyList<string> Initial { get; } = [.. havens.Where(h => h.Spec.Unlocked).Select(h => h.Spec.Id)];
}

public static class Vitalities
{
    public const int MaxInterval = 3000;
    public const long MaxAmount = 10_000;
    public const int MaxDelay = 18_000;
    public const long Permille = 1000;
    public const int MaxHavens = 16;

    /// <summary>Valida o bloco e dá a cada personagem os pontos desbloqueados no começo.</summary>
    internal static Vitality Load(SpatialScenario scenario, Combatant[] combatants)
    {
        var (spec, terrain, physics, world) = (scenario.Vitality!, scenario.Terrain!, scenario.Physics!, scenario.Combat.World);
        var (regeneration, revival) = (spec.Regeneration, spec.Revival);
        if (regeneration.Interval is < 1 or > MaxInterval || regeneration.Life is < 0 or > MaxAmount
            || regeneration.Energy is < 0 or > MaxAmount)
        {
            throw Fail(RpgError.InvalidDefinition, "/vitality/regeneration");
        }

        if (revival.Delay is < 0 or > MaxDelay || revival.Life is < 1 or > Permille)
        {
            throw Fail(RpgError.InvalidDefinition, "/vitality/revival");
        }

        if (spec.Havens.Count is < 1 or > MaxHavens || !spec.Havens.Any(h => h.Unlocked))
        {
            throw Fail(RpgError.InvalidDefinition, "/vitality/havens");
        }

        var havens = new List<(HavenSpec, long)>();
        var seen = new HashSet<string>(StringComparer.Ordinal);
        for (var index = 0; index < spec.Havens.Count; index++)
        {
            var (haven, path) = (spec.Havens[index], $"/vitality/havens/{index}");
            if (!seen.Add(haven.Id))
            {
                throw Fail(RpgError.InvalidDefinition, $"{path}/id");
            }

            if (!Field.Inside(world, haven.X, haven.Y) || haven.Heading is < 0 or >= Motion.Headings)
            {
                throw Fail(RpgError.EntityOutOfBounds, path);
            }

            // Um ponto seguro dentro de parede ou sobre um NPC nunca ficaria livre.
            var z = Ground.Support(terrain, haven.X, haven.Y, physics.Radius);
            if (Ground.Blocked(terrain, physics, haven.X, haven.Y, z)
                || scenario.Lore!.Npcs.Any(n => Math.Abs(n.X - haven.X) < 2 * physics.Radius && Math.Abs(n.Y - haven.Y) < 2 * physics.Radius))
            {
                throw Fail(RpgError.EntityOverlap, path);
            }

            havens.Add((haven, z));
        }

        var vitality = new Vitality(regeneration, revival, havens);
        for (var i = 0; i < combatants.Length; i++)
        {
            if (combatants[i].Kind == Kind.Character)
            {
                combatants[i] = combatants[i] with { Vitals = new Vitals(0, vitality.Initial) };
            }
        }

        return vitality;
    }

    /// <summary>
    /// O fim do tick, depois do movimento e das conversas (o contador já avançou). Na ordem das entidades: quem está de pé regenera
    /// no pulso; quem caiu recebe a hora da volta e, chegada a hora, volta no ponto desbloqueado mais próximo de onde caiu (empate
    /// pelo id), se o lugar estiver livre; senão espera.
    /// </summary>
    internal static SpatialState Tick(SpatialRules rules, SpatialState state, List<RpgEvent> events)
    {
        var vitality = rules.Vitality!;
        var now = state.Tick;
        var pulse = now % vitality.Regeneration.Interval == 0;
        for (var i = 0; i < state.Combatants.Count; i++)
        {
            var c = state.Combatants[i];
            if (c.Vitals is not { } vitals)
            {
                continue;
            }

            if (c.Alive)
            {
                if (pulse)
                {
                    state = Regenerate(rules, state, i);
                }

                continue;
            }

            if (vitals.Revive == 0)
            {
                vitals = vitals with { Revive = checked(now + vitality.Revival.Delay) };
                state = With(state, i, c with { Vitals = vitals });
            }

            if (now >= vitals.Revive)
            {
                state = Revive(rules, state, i, events);
            }
        }

        return state;
    }

    private static SpatialState Regenerate(SpatialRules rules, SpatialState state, int i)
    {
        var c = state.Combatants[i];
        var derived = Battle.Derive(rules.Combat, c, "/entities");
        var regeneration = rules.Vitality!.Regeneration;
        var health = Gain(c.Health, derived.MaxHealth, regeneration.Life, c.Effects);
        var energy = Gain(c.Energy, derived.MaxEnergy, regeneration.Energy, c.Effects);
        return health == c.Health && energy == c.Energy ? state : With(state, i, c with { Health = health, Energy = energy });
    }

    /// <summary>O valor de antes mais a regeneração já modificada, sem passar do máximo; acima do máximo, fica como está.</summary>
    public static long Gain(long value, long max, long amount, IReadOnlyList<ActiveEffect>? effects)
    {
        if (value >= max)
        {
            return value;
        }

        var gained = Modifiers.Apply(amount, effects, Stat.Recovery);
        return (long)BigInteger.Min(max, value + gained);
    }

    /// <summary>A vida da volta: a fração da vida máxima, com ROUND_HALF_UP e pelo menos 1.</summary>
    public static long ReturnLife(long maxHealth, long permille) =>
        (long)BigInteger.Max(1, Numeric.DivideHalfUp((BigInteger)maxHealth * permille, Permille));

    private static SpatialState Revive(SpatialRules rules, SpatialState state, int i, List<RpgEvent> events)
    {
        var (vitality, physics, c, body) = (rules.Vitality!, rules.Physics!, state.Combatants[i], state.Bodies[i]);
        var haven = vitality.Havens.Where(h => c.Vitals!.Havens.Contains(h.Spec.Id, StringComparer.Ordinal))
            .OrderBy(h => Squared(h.Spec.X - body.X, h.Spec.Y - body.Y)).ThenBy(h => h.Spec.Id, StringComparer.Ordinal).First();
        var (x, y) = (haven.Spec.X, haven.Spec.Y);
        if (Ground.Overlaps(state.Combatants, state.Bodies, i, x, y, physics.Radius) || rules.Lore?.Blocks(x, y, physics.Radius) == true)
        {
            return state;
        }

        var derived = Battle.Derive(rules.Combat, c, "/entities");
        var health = ReturnLife(derived.MaxHealth, vitality.Revival.Life);
        Combatant[] combatants = [.. state.Combatants];
        // A energia, as recargas, os efeitos restantes, o diário, a experiência, os itens e o Ouro são os de antes da queda.
        combatants[i] = c with { Health = health, Target = null, Vitals = c.Vitals! with { Revive = 0 } };
        for (var j = 0; j < combatants.Length; j++)
        {
            if (combatants[j].Target == c.Id)
            {
                combatants[j] = combatants[j] with { Target = null };
            }
        }

        Body[] bodies = [.. state.Bodies];
        bodies[i] = new Body(x, y, haven.Z, 0, 0, haven.Spec.Heading, false, body.Speed, state.Tick);
        var fighters = state.Fighters;
        if (fighters is not null)
        {
            var old = fighters[i];
            fighters = Combat.With(fighters, i, Fighter.Fresh with { Life = checked(old.Life + 1), Cooldowns = old.Cooldowns });
        }

        events.Add(new Revived(state.Tick, c.Id, haven.Spec.Id, health));
        return state with { Combatants = combatants, Bodies = bodies, Fighters = fighters };
    }

    private static Int128 Squared(long dx, long dy) => ((Int128)dx * dx) + ((Int128)dy * dy);

    private static SpatialState With(SpatialState state, int at, Combatant c) => state with { Combatants = Combat.With(state.Combatants, at, c) };

    private static RpgViolation Fail(RpgError error, string path) => new(error, path);
}
