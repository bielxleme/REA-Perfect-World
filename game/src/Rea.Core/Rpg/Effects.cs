using System.Numerics;

namespace Rea.Core.Rpg;

// LOTE-047-B (EXPERIMENTAL, somente dados sintéticos): os componentes de que uma habilidade é feita. São tipos conhecidos e
// validados, sem script: uma habilidade nova combina estes efeitos por configuração.

public enum EffectKind
{
    Damage,
    Heal,
    Buff,
    Debuff,
    Dot,

    /// <summary>LOTE-048-A: restauração fixa de vida; só em itens consumíveis. Nenhuma habilidade a aceita.</summary>
    Health,

    /// <summary>LOTE-048-A: restauração fixa de energia; só em itens consumíveis.</summary>
    Energy,
}

/// <summary>Valor derivado que um modificador altera, depois da fórmula e sem mudá-la.</summary>
public enum Stat
{
    Attack,
    Defense,

    /// <summary>LOTE-050-A (só no 0.13.0): a regeneração natural de vida e de energia, a mesma em combate e fora dele.</summary>
    Recovery,
}

/// <summary>
/// Um efeito de uma habilidade. <see cref="Power"/>: pontos percentuais da fórmula (dano, cura, dano periódico) ou do valor
/// modificado (modificadores), por acúmulo. <see cref="Duration"/> e <see cref="Period"/> em ticks; zero quando não se aplicam.
/// </summary>
public sealed record EffectSpec(EffectKind Kind, long Power, Stat Stat = Stat.Attack, int Duration = 0, int Period = 0, int Stacks = 1)
{
    public bool Harmful => Kind is EffectKind.Damage or EffectKind.Debuff or EffectKind.Dot;

    public bool Lasting => Kind is EffectKind.Buff or EffectKind.Debuff or EffectKind.Dot;
}

/// <summary>
/// Efeito temporário em vigor sobre uma entidade; há no máximo um por habilidade e posição (<see cref="Index"/>) no alvo.
/// <see cref="Attack"/>: ataque de quem o aplicou, fixado na aplicação (só no dano periódico). <see cref="Next"/>: próximo
/// pulso. <see cref="Until"/>: tick em que termina.
/// </summary>
public sealed record ActiveEffect(string Ability, int Index, EffectSpec Spec, string Source, int Stacks, long Attack, long Next, long Until);

public static class Modifiers
{
    /// <summary>
    /// O valor da fórmula com a soma dos modificadores (positivos menos negativos, cada um vezes seus acúmulos), em pontos
    /// percentuais e com ROUND_HALF_UP. Nunca fica abaixo de zero. Sem modificadores, é o valor da fórmula.
    /// </summary>
    public static BigInteger Apply(BigInteger value, IReadOnlyList<ActiveEffect>? effects, Stat stat)
    {
        BigInteger percent = 100;
        foreach (var effect in effects ?? [])
        {
            if (effect.Spec.Kind is EffectKind.Buff or EffectKind.Debuff && effect.Spec.Stat == stat)
            {
                var change = (BigInteger)effect.Spec.Power * effect.Stacks;
                percent += effect.Spec.Kind == EffectKind.Buff ? change : -change;
            }
        }

        return percent == 100 ? value : Numeric.DivideHalfUp(value * BigInteger.Max(percent, 0), 100);
    }
}
