namespace Rea.Core;

/// <summary>
/// SplitMix64 (domínio público). Implementado aqui porque a sequência de <see cref="Random"/>
/// com semente não é garantida entre versões do .NET.
/// </summary>
public struct SplitMix64(ulong seed)
{
    private ulong _state = seed;

    /// <summary>Estado interno: <c>new SplitMix64(State)</c> continua exatamente a mesma sequência (LOTE-038).</summary>
    public readonly ulong State => _state;

    public ulong Next()
    {
        unchecked
        {
            var z = _state += 0x9E3779B97F4A7C15UL;
            z = (z ^ (z >> 30)) * 0xBF58476D1CE4E5B9UL;
            z = (z ^ (z >> 27)) * 0x94D049BB133111EBUL;
            return z ^ (z >> 31);
        }
    }

    /// <summary>Inteiro uniforme em [0, bound), por rejeição (sem viés de módulo).</summary>
    public int NextBelow(int bound)
    {
        ArgumentOutOfRangeException.ThrowIfNegativeOrZero(bound);
        var range = (ulong)bound;
        var limit = ulong.MaxValue - ulong.MaxValue % range;
        ulong value;
        do
        {
            value = Next();
        }
        while (value >= limit);

        return (int)(value % range);
    }
}
