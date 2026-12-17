using System.Globalization;
using System.Numerics;
using System.Security.Cryptography;
using System.Text;
using Rea.Core.Rpg;

namespace Rea.SimLab;

/// <summary>
/// <c>rea.simlab.parametric 0.1.0</c> — EXPERIMENTAL, sintético. Mesma forma de
/// <c>rea.synthetic.basic 1.0.0</c>, com os coeficientes como parâmetros; com os valores padrão o
/// resultado é idêntico ao do conjunto básico (verificado por teste). Nada aqui vem do PW.
/// <list type="bullet">
/// <item>XP(L) = xpScale·(L−1)^xpExponent; nível = ⌊ᵏ√(⌊XP/xpScale⌋)⌋ + 1.</item>
/// <item>Vida = healthBase + healthPerVitality·VIT + healthPerLevel·(L−1); energia análoga.</item>
/// <item>Ataque = attackPerStrength·FOR + attackPerAgility·AGI + attackPerLevel·(L−1) + arma.</item>
/// <item>Defesa = defensePerVitality·VIT + defensePerAgility·AGI + armadura.</item>
/// <item>Dano = max(1, ROUND_HALF_UP(ataque·poder·(damageBase+sorteio) / (100·(mitigation+defesa)))), sorteio em [0, rollRange).</item>
/// <item>Cura = ROUND_HALF_UP((healPerIntellect·INT + healPerLevel·(L−1))·poder / 100).</item>
/// <item>Recompensa = ROUND_HALF_UP(base·rewardPercent / 100).</item>
/// </list>
/// </summary>
public sealed class ParametricFormulas : IFormulaSet
{
    public const string FormulaId = "rea.simlab.parametric";
    public const string FormulaVersion = "0.1.0";

    /// <summary>Nome, padrão (igual ao conjunto básico), mínimo e máximo, em ordem canônica.</summary>
    public static readonly IReadOnlyList<(string Name, long Default, long Minimum, long Maximum)> Definitions =
    [
        ("xpScale", 100, 1, 1_000_000_000),
        ("xpExponent", 3, 1, 6),
        ("healthBase", 50, 1, 1_000_000_000),
        ("healthPerVitality", 10, 0, 1_000_000),
        ("healthPerLevel", 5, 0, 1_000_000),
        ("energyBase", 20, 0, 1_000_000_000),
        ("energyPerIntellect", 5, 0, 1_000_000),
        ("energyPerLevel", 2, 0, 1_000_000),
        ("attackPerStrength", 2, 0, 1_000_000),
        ("attackPerAgility", 1, 0, 1_000_000),
        ("attackPerLevel", 1, 0, 1_000_000),
        ("defensePerVitality", 1, 0, 1_000_000),
        ("defensePerAgility", 1, 0, 1_000_000),
        ("damageBase", 90, 0, 1_000_000),
        ("rollRange", 21, 1, 1000),
        ("mitigation", 100, 1, 1_000_000_000),
        ("healPerIntellect", 2, 0, 1_000_000),
        ("healPerLevel", 1, 0, 1_000_000),
        ("rewardPercent", 100, 0, 1_000_000),
    ];

    private readonly Dictionary<string, long> _values;

    /// <param name="overrides">Parâmetros alterados; os demais ficam no padrão. Nome ou valor inválido: <see cref="ArgumentException"/>.</param>
    public ParametricFormulas(IReadOnlyDictionary<string, long>? overrides = null)
    {
        _values = Definitions.ToDictionary(d => d.Name, d => d.Default, StringComparer.Ordinal);
        foreach (var (name, value) in overrides ?? new Dictionary<string, long>())
        {
            var definition = Definitions.FirstOrDefault(d => d.Name == name);
            if (definition.Name is null)
            {
                throw new ArgumentException($"unknown parameter {name}", nameof(overrides));
            }

            if (value < definition.Minimum || value > definition.Maximum)
            {
                throw new ArgumentOutOfRangeException(nameof(overrides), $"parameter {name} outside [{definition.Minimum}, {definition.Maximum}]");
            }

            _values[name] = value;
        }

        Fingerprint = Convert.ToHexStringLower(SHA256.HashData(Encoding.ASCII.GetBytes(string.Concat(
            Definitions.Select(d => $"{d.Name}={_values[d.Name].ToString(CultureInfo.InvariantCulture)}\n")))));
    }

    public string Id => FormulaId;

    public string Version => FormulaVersion;

    /// <summary>Todos os parâmetros, na ordem canônica.</summary>
    public IReadOnlyList<(string Name, long Value)> Values => [.. Definitions.Select(d => (d.Name, _values[d.Name]))];

    /// <summary>SHA-256 de "nome=valor\n" de todos os parâmetros, na ordem canônica.</summary>
    public string Fingerprint { get; }

    public int RollRange => (int)P("rollRange");

    private long P(string name) => _values[name];

    public BigInteger ExperienceForLevel(BigInteger level)
    {
        Numeric.RequirePositive(level);
        return P("xpScale") * BigInteger.Pow(level - 1, (int)P("xpExponent"));
    }

    public BigInteger LevelFor(BigInteger experience)
    {
        Numeric.RequireNatural(experience);
        return Exact.Root(experience / P("xpScale"), (int)P("xpExponent")) + 1;
    }

    public BigInteger MaxHealth(BigInteger level, Attributes attributes) =>
        P("healthBase") + (P("healthPerVitality") * (BigInteger)attributes.Vitality) + (P("healthPerLevel") * (level - 1));

    public BigInteger MaxEnergy(BigInteger level, Attributes attributes) =>
        P("energyBase") + (P("energyPerIntellect") * (BigInteger)attributes.Intellect) + (P("energyPerLevel") * (level - 1));

    public BigInteger Attack(BigInteger level, Attributes attributes, long weaponAttack) =>
        (P("attackPerStrength") * (BigInteger)attributes.Strength) + (P("attackPerAgility") * (BigInteger)attributes.Agility)
        + (P("attackPerLevel") * (level - 1)) + weaponAttack;

    public BigInteger Defense(BigInteger level, Attributes attributes, long armorDefense) =>
        (P("defensePerVitality") * (BigInteger)attributes.Vitality) + (P("defensePerAgility") * (BigInteger)attributes.Agility) + armorDefense;

    public BigInteger Damage(BigInteger attack, BigInteger defense, long power, int roll) =>
        BigInteger.Max(1, Numeric.DivideHalfUp(attack * power * (P("damageBase") + roll), 100 * (P("mitigation") + defense)));

    public BigInteger Heal(BigInteger level, Attributes attributes, long power) =>
        Numeric.DivideHalfUp(((P("healPerIntellect") * (BigInteger)attributes.Intellect) + (P("healPerLevel") * (level - 1))) * power, 100);

    public BigInteger Reward(BigInteger baseReward, BigInteger victimLevel, BigInteger killerLevel) =>
        Numeric.DivideHalfUp(baseReward * P("rewardPercent"), 100);
}

/// <summary>Conjuntos que o laboratório sabe montar: o catálogo do Core e o paramétrico.</summary>
public static class LabFormulas
{
    public static IFormulaSet Resolve(string id, string version, IReadOnlyDictionary<string, long>? parameters)
    {
        if (id == ParametricFormulas.FormulaId && version == ParametricFormulas.FormulaVersion)
        {
            return new ParametricFormulas(parameters);
        }

        if (parameters is { Count: > 0 })
        {
            throw new ArgumentException($"formula set {id} {version} takes no parameters", nameof(parameters));
        }

        return FormulaCatalog.Find(new FormulaRef(id, version)) ?? throw new ArgumentException($"unknown formula set {id} {version}", nameof(id));
    }
}

/// <summary>Aritmética exata do laboratório: raízes inteiras, razões e arredondamento declarado.</summary>
public static class Exact
{
    /// <summary>⌊ᵏ√n⌋ exato para n ≥ 0 e k ≥ 1, por busca binária, sem ponto flutuante.</summary>
    public static BigInteger Root(BigInteger n, int k)
    {
        Numeric.RequireNatural(n);
        if (k < 1)
        {
            throw new ArgumentOutOfRangeException(nameof(k));
        }

        if (k == 1 || n < 2)
        {
            return n;
        }

        var low = BigInteger.One;
        var high = BigInteger.One << (int)((n.GetBitLength() / k) + 1);
        while (low < high)
        {
            var middle = (low + high + 1) >> 1;
            if (BigInteger.Pow(middle, k) <= n)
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

    /// <summary>ROUND_HALF_UP com sinal: o módulo é arredondado e o sinal reaplicado (−0,5 → −1).</summary>
    public static BigInteger RoundHalfUp(BigInteger numerator, BigInteger denominator)
    {
        if (denominator.Sign <= 0)
        {
            throw new ArgumentOutOfRangeException(nameof(denominator));
        }

        var magnitude = Numeric.DivideHalfUp(BigInteger.Abs(numerator), denominator);
        return numerator.Sign < 0 ? -magnitude : magnitude;
    }

    /// <summary>Teto de a/b para a ≥ 0 e b > 0.</summary>
    public static BigInteger Ceiling(BigInteger a, BigInteger b) => (a + b - 1) / b;

    /// <summary>Texto decimal com <paramref name="places"/> casas, ROUND_HALF_UP com sinal.</summary>
    public static string Decimal(BigInteger numerator, BigInteger denominator, int places = 6)
    {
        var scaled = RoundHalfUp(numerator * BigInteger.Pow(10, places), denominator);
        var negative = scaled.Sign < 0;
        var digits = BigInteger.Abs(scaled).ToString(CultureInfo.InvariantCulture).PadLeft(places + 1, '0');
        var text = places == 0 ? digits : $"{digits[..^places]}.{digits[^places..]}";
        return negative ? $"-{text}" : text;
    }

    /// <summary>Fração reduzida com denominador positivo.</summary>
    public static (BigInteger Numerator, BigInteger Denominator) Reduce(BigInteger numerator, BigInteger denominator)
    {
        if (denominator.IsZero)
        {
            throw new DivideByZeroException();
        }

        if (denominator.Sign < 0)
        {
            (numerator, denominator) = (-numerator, -denominator);
        }

        var divisor = BigInteger.GreatestCommonDivisor(numerator, denominator);
        return divisor.IsZero || divisor.IsOne ? (numerator, denominator) : (numerator / divisor, denominator / divisor);
    }

    public static string Text(BigInteger value) => value.ToString(CultureInfo.InvariantCulture);

    /// <summary>Bits livres até o máximo de Int64 (63 − tamanho em bits); negativo se já não cabe.</summary>
    public static long Headroom(BigInteger value) => 63 - (long)BigInteger.Abs(value).GetBitLength();
}
