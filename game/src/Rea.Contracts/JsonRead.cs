using System.Globalization;
using System.Numerics;
using System.Text.Json;

namespace Rea.Contracts;

/// <summary>
/// Leitura estrita compartilhada pelos contratos 0.1.0 e 0.2.0.
/// Números são lidos do texto JSON, nunca por decimal ou double: nada é arredondado (LOTE-038).
/// </summary>
internal static class JsonRead
{
    /// <summary>Maior quantidade de dígitos aceita em um natural de precisão arbitrária.</summary>
    public const int MaxBigDigits = 1000;

    public static JsonDocumentOptions Options(int maxDepth) => new()
    {
        AllowDuplicateProperties = false,
        AllowTrailingCommas = false,
        CommentHandling = JsonCommentHandling.Disallow,
        MaxDepth = maxDepth,
    };

    /// <summary>Objeto com exatamente estas propriedades: nem faltando, nem sobrando.</summary>
    public static void Require(JsonElement element, string path, params string[] names) =>
        Allow(element, path, names, names);

    /// <summary>Objeto com todas as obrigatórias e, além delas, só opcionais conhecidas.</summary>
    public static void Allow(JsonElement element, string path, string[] required, string[] allowed)
    {
        if (element.ValueKind != JsonValueKind.Object)
        {
            throw Invalid(path);
        }

        foreach (var name in required)
        {
            if (!element.TryGetProperty(name, out _))
            {
                throw Invalid($"{path}/{name}");
            }
        }

        foreach (var property in element.EnumerateObject())
        {
            if (!allowed.Contains(property.Name, StringComparer.Ordinal))
            {
                throw Invalid(path);
            }
        }
    }

    public static void Const(JsonElement root, string name, string expected)
    {
        var value = root.GetProperty(name);
        if (value.ValueKind != JsonValueKind.String || !value.ValueEquals(expected))
        {
            throw Invalid($"/{name}");
        }
    }

    public static string OneOf(JsonElement value, string path, params string[] options) =>
        value.ValueKind == JsonValueKind.String && options.Contains(value.GetString(), StringComparer.Ordinal)
            ? value.GetString()!
            : throw Invalid(path);

    /// <summary>
    /// "integer" do JSON Schema: o valor matemático. 1.0 e 10e-1 são 1; 1.5, 1e-400 e
    /// 1.0000000000000000000000000001 não são inteiros e são recusados, sem arredondamento.
    /// </summary>
    public static long Integer(JsonElement value, string path, long minimum, long maximum) =>
        value.ValueKind == JsonValueKind.Number
        && ExactInteger.TryParse(value.GetRawText(), 19, out var number)
        && number >= minimum
        && number <= maximum
            ? (long)number
            : throw Invalid(path);

    /// <summary>Natural de precisão arbitrária, escrito como texto decimal canônico ("0" ou sem zero à esquerda).</summary>
    public static BigInteger Natural(JsonElement value, string path, int maxDigits = MaxBigDigits)
    {
        var text = value.ValueKind == JsonValueKind.String ? value.GetString()! : "";
        var valid = text.Length >= 1 && text.Length <= maxDigits
            && text.All(char.IsAsciiDigit)
            && (text.Length == 1 || text[0] != '0');
        return valid ? BigInteger.Parse(text, CultureInfo.InvariantCulture) : throw Invalid(path);
    }

    public static string Id(JsonElement value, string path)
    {
        var text = value.ValueKind == JsonValueKind.String ? value.GetString()! : "";
        var valid = text.Length is >= 1 and <= 32
            && char.IsAsciiLetterLower(text[0])
            && text.All(c => char.IsAsciiLetterLower(c) || char.IsAsciiDigit(c) || c == '-');
        return valid ? text : throw Invalid(path);
    }

    public static List<T> ListOf<T>(JsonElement owner, string name, string path, int minimum, int maximum, Func<JsonElement, string, T> read)
    {
        var array = owner.GetProperty(name);
        if (array.ValueKind != JsonValueKind.Array || array.GetArrayLength() < minimum || array.GetArrayLength() > maximum)
        {
            throw Invalid($"{path}/{name}");
        }

        return [.. array.EnumerateArray().Select((item, index) => read(item, $"{path}/{name}/{index}"))];
    }

    public static ContractViolation Invalid(string path) => new(ContractViolation.Schema, path);
}

/// <summary>Conversão exata de um número JSON (RFC 8259) em inteiro, a partir do texto.</summary>
public static class ExactInteger
{
    /// <summary>
    /// Verdadeiro se o número é inteiro e tem no máximo <paramref name="maxDigits"/> dígitos.
    /// O expoente pode ter qualquer tamanho; o valor só é construído quando cabe no limite.
    /// </summary>
    public static bool TryParse(string json, int maxDigits, out BigInteger value)
    {
        ArgumentNullException.ThrowIfNull(json);
        value = BigInteger.Zero;
        var text = json.AsSpan();
        var negative = text.Length > 0 && text[0] == '-';
        if (negative)
        {
            text = text[1..];
        }

        var exponentAt = text.IndexOfAny('e', 'E');
        var mantissa = exponentAt < 0 ? text : text[..exponentAt];
        var exponentText = exponentAt < 0 ? ReadOnlySpan<char>.Empty : text[(exponentAt + 1)..];
        var point = mantissa.IndexOf('.');
        var whole = point < 0 ? mantissa : mantissa[..point];
        var fraction = point < 0 ? ReadOnlySpan<char>.Empty : mantissa[(point + 1)..];
        if (whole.Length == 0 || !IsDigits(whole) || (point >= 0 && (fraction.Length == 0 || !IsDigits(fraction))))
        {
            return false;
        }

        var exponentNegative = false;
        if (exponentAt >= 0)
        {
            if (exponentText.Length > 0 && exponentText[0] is '+' or '-')
            {
                exponentNegative = exponentText[0] == '-';
                exponentText = exponentText[1..];
            }

            if (exponentText.Length == 0 || !IsDigits(exponentText))
            {
                return false;
            }
        }

        // Dígitos significativos d (sem zeros nas pontas) e expoente e: valor = d * 10^e.
        var digits = string.Concat(whole, fraction).TrimStart('0');
        if (digits.Length == 0)
        {
            return true; // zero, com qualquer expoente
        }

        var trimmed = digits.TrimEnd('0');
        exponentText = exponentText.TrimStart('0');
        if (exponentText.Length > 15)
        {
            // |expoente| >= 10^15 domina a quantidade de dígitos de qualquer documento aceito (1 MiB):
            // negativo deixa dígito depois da vírgula; positivo passa de qualquer limite.
            return false;
        }

        var shift = exponentText.Length == 0 ? 0L : long.Parse(exponentText, CultureInfo.InvariantCulture);
        var exponent = (exponentNegative ? -shift : shift) - fraction.Length + (digits.Length - trimmed.Length);
        if (exponent < 0 || trimmed.Length + exponent > maxDigits)
        {
            return false;
        }

        value = BigInteger.Parse(trimmed, CultureInfo.InvariantCulture) * BigInteger.Pow(10, (int)exponent);
        if (negative)
        {
            value = -value;
        }

        return true;
    }

    private static bool IsDigits(ReadOnlySpan<char> text)
    {
        foreach (var c in text)
        {
            if (!char.IsAsciiDigit(c))
            {
                return false;
            }
        }

        return text.Length > 0;
    }
}
