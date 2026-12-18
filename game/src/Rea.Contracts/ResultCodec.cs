using System.Buffers;
using System.Security.Cryptography;
using System.Text.Json;
using Rea.Core;

namespace Rea.Contracts;

/// <summary>Escrita canônica de <c>contracts/result-0.1.schema.json</c>: sem espaços, ordem fixa.</summary>
public static class ResultCodec
{
    public const string Contract = "rea.result";
    public const string Version = "0.1.0";

    public static byte[] Ok(Outcome outcome)
    {
        ArgumentNullException.ThrowIfNull(outcome);
        var hash = Convert.ToHexStringLower(SHA256.HashData(Write(writer =>
        {
            writer.WriteStartObject();
            Body(writer, outcome);
            writer.WriteEndObject();
        })));

        return Write(writer =>
        {
            Header(writer, "ok");
            Body(writer, outcome);
            writer.WriteString("sha256", hash);
            writer.WriteEndObject();
        });
    }

    public static byte[] Rejected(string code, string path) => Write(writer =>
    {
        Header(writer, "rejected");
        writer.WriteStartObject("error");
        writer.WriteString("code", code);
        writer.WriteString("path", path);
        writer.WriteEndObject();
        writer.WriteEndObject();
    });

    /// <summary>Ponto único de execução: entrada em bytes, resultado em bytes.</summary>
    public static (bool Accepted, byte[] Document) Execute(ReadOnlyMemory<byte> scenario)
    {
        // Documento que declara 0.2.0 segue o contrato B2; todo o resto, inclusive o inválido, segue 0.1.0.
        if (ScenarioCodecV2.Declares(scenario))
        {
            return ResultCodecV2.Execute(scenario);
        }

        if (ScenarioCodecV3.Declares(scenario))
        {
            return ResultCodecV3.Execute(scenario);
        }

        try
        {
            return (true, Ok(Simulation.Run(ScenarioCodec.Parse(scenario))));
        }
        catch (ContractViolation violation)
        {
            return (false, Rejected(violation.Code, violation.Path));
        }
        catch (RuleViolation violation)
        {
            return (false, Rejected(Code(violation.Error), violation.Path));
        }
    }

    /// <summary>Nomes estáveis no contrato, independentes dos identificadores em C#.</summary>
    public static string Code(RuleError error) => error switch
    {
        RuleError.InvalidSeed => "INVALID_SEED",
        RuleError.InvalidWorld => "INVALID_WORLD",
        RuleError.InvalidEntityCount => "INVALID_ENTITY_COUNT",
        RuleError.TooManyCommands => "TOO_MANY_COMMANDS",
        RuleError.DuplicateEntity => "DUPLICATE_ENTITY",
        RuleError.EntityOutOfBounds => "ENTITY_OUT_OF_BOUNDS",
        RuleError.UnknownEntity => "UNKNOWN_ENTITY",
        RuleError.InvalidStep => "INVALID_STEP",
        RuleError.MoveOutOfBounds => "MOVE_OUT_OF_BOUNDS",
        _ => throw new ArgumentOutOfRangeException(nameof(error)),
    };

    private static void Header(Utf8JsonWriter writer, string status)
    {
        writer.WriteStartObject();
        writer.WriteString("contract", Contract);
        writer.WriteString("version", Version);
        writer.WriteString("status", status);
    }

    private static void Body(Utf8JsonWriter writer, Outcome outcome)
    {
        writer.WriteNumber("tick", outcome.Tick);
        writer.WriteStartArray("entities");
        foreach (var entity in outcome.Entities)
        {
            writer.WriteStartObject();
            writer.WriteString("id", entity.Id);
            writer.WriteNumber("x", entity.X);
            writer.WriteNumber("y", entity.Y);
            writer.WriteEndObject();
        }

        writer.WriteEndArray();
        writer.WriteStartArray("events");
        foreach (var moved in outcome.Events)
        {
            writer.WriteStartObject();
            writer.WriteNumber("tick", moved.Tick);
            writer.WriteString("type", "moved");
            writer.WriteString("entity", moved.EntityId);
            writer.WriteNumber("x", moved.X);
            writer.WriteNumber("y", moved.Y);
            writer.WriteEndObject();
        }

        writer.WriteEndArray();
    }

    private static byte[] Write(Action<Utf8JsonWriter> write)
    {
        var buffer = new ArrayBufferWriter<byte>();
        using (var writer = new Utf8JsonWriter(buffer))
        {
            write(writer);
        }

        return buffer.WrittenSpan.ToArray();
    }
}
