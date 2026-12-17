using System.Numerics;

namespace Rea.Core.Rpg;

/// <summary>
/// Conjunto plugável de fórmulas, identificado por id e versão. Todo conjunto é <c>EXPERIMENTAL</c>
/// até validação do proprietário. As fórmulas trabalham em BigInteger, sem ponto flutuante; o motor
/// converte para Int64 com verificação e recusa o que não couber (nunca satura nem arredonda calado).
/// </summary>
public interface IFormulaSet
{
    string Id { get; }

    string Version { get; }

    string Status => "EXPERIMENTAL";

    /// <summary>Quantidade de valores do sorteio de variação de dano: o motor sorteia em [0, RollRange).</summary>
    int RollRange { get; }

    /// <summary>XP total para alcançar <paramref name="level"/> (>= 1). Estritamente crescente; nível 1 exige 0.</summary>
    BigInteger ExperienceForLevel(BigInteger level);

    /// <summary>Maior nível L com ExperienceForLevel(L) &lt;= <paramref name="experience"/>. Sem teto.</summary>
    BigInteger LevelFor(BigInteger experience);

    BigInteger MaxHealth(BigInteger level, Attributes attributes);

    BigInteger MaxEnergy(BigInteger level, Attributes attributes);

    BigInteger Attack(BigInteger level, Attributes attributes, long weaponAttack);

    BigInteger Defense(BigInteger level, Attributes attributes, long armorDefense);

    /// <summary>Dano de um golpe; deve ser >= 1.</summary>
    BigInteger Damage(BigInteger attack, BigInteger defense, long power, int roll);

    BigInteger Heal(BigInteger level, Attributes attributes, long power);

    BigInteger Reward(BigInteger baseReward, BigInteger victimLevel, BigInteger killerLevel);
}

/// <summary>Catálogo dos conjuntos disponíveis. Uma versão publicada nunca muda: correção cria versão nova.</summary>
public static class FormulaCatalog
{
    private static readonly IFormulaSet[] Known = [new SyntheticBasicV1()];

    public static IReadOnlyList<IFormulaSet> All => Known;

    public static IFormulaSet? Find(FormulaRef reference)
    {
        ArgumentNullException.ThrowIfNull(reference);
        return Known.FirstOrDefault(f => f.Id == reference.Id && f.Version == reference.Version);
    }
}

/// <summary>
/// <c>rea.synthetic.basic 1.0.0</c> — EXPERIMENTAL, sintético, sem relação com fórmulas do PW.
/// <list type="bullet">
/// <item>XP para o nível L: 100·(L−1)³; nível = ⌊∛(⌊XP/100⌋)⌋ + 1.</item>
/// <item>Vida máx.: 50 + 10·VIT + 5·(L−1). Energia máx.: 20 + 5·INT + 2·(L−1).</item>
/// <item>Ataque: 2·FOR + AGI + (L−1) + arma. Defesa: VIT + AGI + armadura.</item>
/// <item>Dano: max(1, ROUND_HALF_UP(ataque·poder·(90+sorteio) / (100·(100+defesa)))), sorteio em [0, 20].</item>
/// <item>Cura: ROUND_HALF_UP((2·INT + (L−1))·poder / 100). Recompensa: a base da criatura.</item>
/// </list>
/// </summary>
public sealed class SyntheticBasicV1 : IFormulaSet
{
    public string Id => "rea.synthetic.basic";

    public string Version => "1.0.0";

    public int RollRange => 21;

    public BigInteger ExperienceForLevel(BigInteger level)
    {
        Numeric.RequirePositive(level);
        return 100 * BigInteger.Pow(level - 1, 3);
    }

    public BigInteger LevelFor(BigInteger experience)
    {
        Numeric.RequireNatural(experience);
        return Numeric.CubeRoot(experience / 100) + 1;
    }

    public BigInteger MaxHealth(BigInteger level, Attributes attributes) =>
        50 + (10 * (BigInteger)attributes.Vitality) + (5 * (level - 1));

    public BigInteger MaxEnergy(BigInteger level, Attributes attributes) =>
        20 + (5 * (BigInteger)attributes.Intellect) + (2 * (level - 1));

    public BigInteger Attack(BigInteger level, Attributes attributes, long weaponAttack) =>
        (2 * (BigInteger)attributes.Strength) + attributes.Agility + (level - 1) + weaponAttack;

    public BigInteger Defense(BigInteger level, Attributes attributes, long armorDefense) =>
        (BigInteger)attributes.Vitality + attributes.Agility + armorDefense;

    public BigInteger Damage(BigInteger attack, BigInteger defense, long power, int roll) =>
        BigInteger.Max(1, Numeric.DivideHalfUp(attack * power * (90 + roll), 100 * (100 + defense)));

    public BigInteger Heal(BigInteger level, Attributes attributes, long power) =>
        Numeric.DivideHalfUp(((2 * (BigInteger)attributes.Intellect) + (level - 1)) * power, 100);

    public BigInteger Reward(BigInteger baseReward, BigInteger victimLevel, BigInteger killerLevel) => baseReward;
}

/// <summary>Aritmética exata e verificada usada pelas fórmulas e pelo motor.</summary>
public static class Numeric
{
    /// <summary>ROUND_HALF_UP de numerador/denominador, numerador não negativo e denominador positivo.</summary>
    public static BigInteger DivideHalfUp(BigInteger numerator, BigInteger denominator)
    {
        if (numerator.Sign < 0 || denominator.Sign <= 0)
        {
            throw new ArgumentOutOfRangeException(nameof(numerator), "half-up division takes a natural numerator and a positive denominator");
        }

        var quotient = BigInteger.DivRem(numerator, denominator, out var remainder);
        return remainder * 2 >= denominator ? quotient + 1 : quotient;
    }

    /// <summary>⌊∛n⌋ exato para n >= 0, por busca binária: sem ponto flutuante.</summary>
    public static BigInteger CubeRoot(BigInteger n)
    {
        RequireNatural(n);
        if (n < 8)
        {
            return n.IsZero ? 0 : 1;
        }

        var low = BigInteger.One;
        var high = BigInteger.One << (int)((n.GetBitLength() / 3) + 1);
        while (low < high)
        {
            var middle = (low + high + 1) >> 1;
            if (BigInteger.Pow(middle, 3) <= n)
            {
                low = middle;
            }
            else
            {
                high = middle - 1;
            }
        }

        return low;
    }

    /// <summary>Converte para Int64 ou recusa com <see cref="RpgError.NumericOverflow"/> em <paramref name="path"/>.</summary>
    public static long ToInt64(BigInteger value, string path) =>
        value >= long.MinValue && value <= long.MaxValue ? (long)value : throw new RpgViolation(RpgError.NumericOverflow, path);

    public static long Add(long left, long right, string path) => ToInt64((BigInteger)left + right, path);

    public static void RequireNatural(BigInteger value)
    {
        if (value.Sign < 0)
        {
            throw new ArgumentOutOfRangeException(nameof(value), "must not be negative");
        }
    }

    public static void RequirePositive(BigInteger value)
    {
        if (value.Sign <= 0)
        {
            throw new ArgumentOutOfRangeException(nameof(value), "must be positive");
        }
    }
}
