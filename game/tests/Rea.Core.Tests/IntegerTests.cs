using System.Globalization;
using System.Numerics;
using System.Text;
using System.Text.Json;
using Rea.Contracts;
using Xunit;

namespace Rea.Core.Tests;

/// <summary>LOTE-038: inteiros lidos do texto JSON, sem arredondamento silencioso.</summary>
public sealed class IntegerTests
{
    private static readonly string Walk = Encoding.UTF8.GetString(
        File.ReadAllBytes(Path.Combine(AppContext.BaseDirectory, "fixtures", "valid", "walk.json")));

    [Theory]
    [InlineData("0", "0")]
    [InlineData("-0.0", "0")]
    [InlineData("1.0", "1")]
    [InlineData("10e-1", "1")]
    [InlineData("0.5E1", "5")]
    [InlineData("5E+0", "5")]
    [InlineData("0e99999999999999999999", "0")]
    [InlineData("9223372036854775807", "9223372036854775807")]
    [InlineData("9223372036854775807.000", "9223372036854775807")]
    [InlineData("9.223372036854775807e18", "9223372036854775807")]
    [InlineData("-9223372036854775808", "-9223372036854775808")]
    public void Integral_values_are_exact(string json, string expected)
    {
        Assert.True(ExactInteger.TryParse(json, 19, out var value));
        Assert.Equal(BigInteger.Parse(expected, CultureInfo.InvariantCulture), value);
    }

    [Theory]
    [InlineData("1.5")]
    [InlineData("1.0000000000000000000000000001")]
    [InlineData("1.00000000000000000000000000000000000000000000000001")]
    [InlineData("9223372036854775807.5")]
    [InlineData("0.0000000000000000000000000001")]
    [InlineData("1e-400")]
    [InlineData("1e-99999999999999999999")]
    public void Fractions_are_rejected_however_close_to_an_integer(string json) =>
        Assert.False(ExactInteger.TryParse(json, 19, out _));

    [Theory]
    [InlineData("1e400")]
    [InlineData("1e99999999999999999999")]
    [InlineData("99999999999999999999")]
    public void Values_beyond_the_digit_limit_are_rejected(string json) =>
        Assert.False(ExactInteger.TryParse(json, 19, out _));

    [Fact]
    public void Five_thousand_digits_are_rejected_without_building_the_value() =>
        Assert.False(ExactInteger.TryParse("1" + new string('0', 5000), 19, out _));

    [Fact]
    public void Decimal_would_have_rounded_a_high_precision_fraction()
    {
        // Evidência da falha corrigida: o caminho antigo (TryGetDecimal) via 1 neste texto.
        const string json = "1.000000000000000000000000000001"; // 30 casas: decimal guarda no máximo 28
        using var document = JsonDocument.Parse(json);
        Assert.True(document.RootElement.TryGetDecimal(out var number) && number == decimal.Truncate(number));
        Assert.False(ExactInteger.TryParse(json, 19, out _));
    }

    [Theory]
    [InlineData("9223372036854775807", true)]
    [InlineData("9223372036854775807.0", true)]
    [InlineData("20261217e0", true)]
    [InlineData("9223372036854775808", false)]
    [InlineData("9223372036854775807.0000000000000000000000001", false)]
    [InlineData("1e400", false)]
    [InlineData("1e-400", false)]
    public void Seed_limits_through_the_codec(string seed, bool accepted)
    {
        var text = Walk.Replace("\"seed\": 20261217", $"\"seed\": {seed}", StringComparison.Ordinal);
        var (ok, document) = ResultCodec.Execute(Encoding.UTF8.GetBytes(text));

        Assert.Equal(accepted, ok);
        if (!accepted)
        {
            Assert.Contains("\"code\":\"SCHEMA\",\"path\":\"/seed\"", Encoding.UTF8.GetString(document), StringComparison.Ordinal);
        }
    }
}
