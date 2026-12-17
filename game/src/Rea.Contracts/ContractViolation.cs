namespace Rea.Contracts;

/// <summary>Documento que não cumpre o contrato. Os códigos são parte do contrato de resultado.</summary>
public sealed class ContractViolation(string code, string path) : Exception($"{code} at {path}")
{
    public const string TooLarge = "TOO_LARGE";
    public const string MalformedJson = "MALFORMED_JSON";
    public const string Schema = "SCHEMA";

    public string Code { get; } = code;

    public string Path { get; } = path;
}
