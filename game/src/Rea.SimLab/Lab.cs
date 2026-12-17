using System.Globalization;
using System.Numerics;
using System.Security.Cryptography;
using System.Text.Json;

namespace Rea.SimLab;

public enum LabError
{
    /// <summary>Outro processo usa o mesmo checkpoint: só existe um gravador.</summary>
    Busy,
    /// <summary>Checkpoint ilegível, adulterado ou incoerente com o experimento.</summary>
    Corrupted,
    /// <summary>Checkpoint de outro experimento ou de outra versão do laboratório.</summary>
    Mismatch,
}

public sealed class LabException(LabError error, string detail) : Exception($"{error}: {detail}")
{
    public LabError Error { get; } = error;
}

/// <summary>Progresso de um experimento: registros das rodadas concluídas, em ordem, e histogramas de golpes.</summary>
public sealed class LabState
{
    public LabState(int variants)
    {
        Buckets = [.. Enumerable.Range(0, variants).Select(_ => new long[Simulator.Buckets])];
    }

    public List<RunRecord> Records { get; } = [];

    public List<long[]> Buckets { get; }

    public int Next => Records.Count;

    public bool Complete(Experiment experiment) => Records.Count == experiment.Total;
}

/// <summary>
/// Execução em lote, incremental e retomável. A rodada global g é a rodada <c>g mod runs</c> da variante
/// <c>g div runs</c>; todas as variantes usam as mesmas sementes (comparação pareada). Um processo,
/// uma thread, sem paralelismo: perfil Econômico.
/// </summary>
public static class Lab
{
    public const string LabVersion = "0.0.1-d.1";

    public static LabState Fresh(Experiment experiment)
    {
        ArgumentNullException.ThrowIfNull(experiment);
        return new LabState(experiment.Variants.Count);
    }

    /// <summary>
    /// Executa até <paramref name="budget"/> rodadas. <paramref name="checkpoint"/> é chamado a cada
    /// <c>checkpointEvery</c> rodadas e, se algo mudou, ao parar (orçamento, cancelamento ou fim).
    /// Uma rodada cancelada no meio é descartada inteira. Devolve verdadeiro quando o experimento terminou.
    /// </summary>
    public static bool Advance(Experiment experiment, LabState state, int budget, CancellationToken cancel = default, Action<LabState>? checkpoint = null)
    {
        ArgumentNullException.ThrowIfNull(experiment);
        ArgumentNullException.ThrowIfNull(state);
        ArgumentOutOfRangeException.ThrowIfNegative(budget);
        var done = 0;
        var dirty = false;
        try
        {
            while (!state.Complete(experiment) && done < budget && !cancel.IsCancellationRequested)
            {
                var index = state.Next;
                var trace = Simulator.Run(experiment, experiment.Variants[index / experiment.Runs], index % experiment.Runs, cancel);
                state.Records.Add(trace.Record);
                var buckets = state.Buckets[trace.Record.Variant];
                for (var b = 0; b < buckets.Length; b++)
                {
                    buckets[b] += trace.HitBuckets[b];
                }

                done++;
                dirty = true;
                if (state.Next % experiment.CheckpointEvery == 0)
                {
                    checkpoint?.Invoke(state);
                    dirty = false;
                }
            }
        }
        catch (OperationCanceledException)
        {
            // a rodada interrompida não entrou no estado
        }

        if (dirty)
        {
            checkpoint?.Invoke(state);
        }

        return state.Complete(experiment);
    }

    /// <summary>Relatório final; reexecuta a primeira e a última rodada de cada variante e conta divergências.</summary>
    public static byte[] Report(Experiment experiment, LabState state)
    {
        ArgumentNullException.ThrowIfNull(experiment);
        ArgumentNullException.ThrowIfNull(state);
        if (!state.Complete(experiment))
        {
            throw new InvalidOperationException("the experiment is not complete");
        }

        var sample = experiment.Variants.SelectMany(v => new[] { v.Index * experiment.Runs, (v.Index * experiment.Runs) + experiment.Runs - 1 }).Distinct();
        return ReportWriter.Write(experiment, state.Records, state.Buckets, Verify(experiment, state.Records, sample));
    }

    /// <summary>Reexecuta as rodadas indicadas e compara com os registros: (reexecutadas, divergentes).</summary>
    public static (int Replayed, int Mismatches) Verify(Experiment experiment, IReadOnlyList<RunRecord> records, IEnumerable<int> indices)
    {
        ArgumentNullException.ThrowIfNull(experiment);
        ArgumentNullException.ThrowIfNull(records);
        ArgumentNullException.ThrowIfNull(indices);
        int replayed = 0, mismatches = 0;
        foreach (var index in indices)
        {
            replayed++;
            var record = records[index];
            if (Simulator.Run(experiment, experiment.Variants[record.Variant], record.Run).Record != record)
            {
                mismatches++;
            }
        }

        return (replayed, mismatches);
    }
}

/// <summary>
/// Checkpoint <c>rea.simlab.checkpoint 0.1.0</c>: JSON canônico. Na leitura, o documento é reescrito e
/// precisa sair idêntico byte a byte; o SHA-256 interno, a semente de cada rodada e a última rodada
/// (reexecutada) também são conferidos.
/// </summary>
public static class Checkpoint
{
    public const string Contract = "rea.simlab.checkpoint";
    public const string Version = "0.1.0";

    public static byte[] Write(Experiment experiment, LabState state)
    {
        ArgumentNullException.ThrowIfNull(experiment);
        ArgumentNullException.ThrowIfNull(state);
        void Body(Utf8JsonWriter w)
        {
            w.WriteString("lab", Lab.LabVersion);
            w.WriteString("experiment", experiment.Sha256);
            w.WriteNumber("next", state.Next);
            w.WriteStartArray("buckets");
            foreach (var buckets in state.Buckets)
            {
                w.WriteStartArray();
                foreach (var bucket in buckets)
                {
                    w.WriteNumberValue(bucket);
                }

                w.WriteEndArray();
            }

            w.WriteEndArray();
            w.WriteStartArray("runs");
            foreach (var record in state.Records)
            {
                ReportWriter.Record(w, record);
            }

            w.WriteEndArray();
        }

        var hash = Convert.ToHexStringLower(SHA256.HashData(ScenarioWriter.Json(w =>
        {
            w.WriteStartObject();
            Body(w);
            w.WriteEndObject();
        })));
        return ScenarioWriter.Json(w =>
        {
            w.WriteStartObject();
            w.WriteString("contract", Contract);
            w.WriteString("version", Version);
            Body(w);
            w.WriteString("sha256", hash);
            w.WriteEndObject();
        });
    }

    public static LabState Read(Experiment experiment, byte[] document)
    {
        ArgumentNullException.ThrowIfNull(experiment);
        ArgumentNullException.ThrowIfNull(document);
        LabState state;
        try
        {
            using var parsed = JsonDocument.Parse(document, new JsonDocumentOptions { AllowDuplicateProperties = false, MaxDepth = 8 });
            var root = parsed.RootElement;
            if (root.GetProperty("contract").GetString() != Contract || root.GetProperty("version").GetString() != Version)
            {
                throw new LabException(LabError.Corrupted, "not a checkpoint");
            }

            if (root.GetProperty("lab").GetString() != Lab.LabVersion || root.GetProperty("experiment").GetString() != experiment.Sha256)
            {
                throw new LabException(LabError.Mismatch, "checkpoint of another experiment or lab version");
            }

            state = new LabState(experiment.Variants.Count);
            var buckets = root.GetProperty("buckets").EnumerateArray().ToList();
            if (buckets.Count != experiment.Variants.Count)
            {
                throw new LabException(LabError.Corrupted, "bucket count");
            }

            for (var v = 0; v < buckets.Count; v++)
            {
                var values = buckets[v].EnumerateArray().Select(e => e.GetInt64()).ToArray();
                if (values.Length != Simulator.Buckets || values.Any(x => x < 0))
                {
                    throw new LabException(LabError.Corrupted, "bucket shape");
                }

                state.Buckets[v] = values;
            }

            foreach (var item in root.GetProperty("runs").EnumerateArray())
            {
                state.Records.Add(ReadRecord(item));
            }

            if (root.GetProperty("next").GetInt64() != state.Next)
            {
                throw new LabException(LabError.Corrupted, "next differs from the run count");
            }
        }
        catch (Exception error) when (error is JsonException or InvalidOperationException or KeyNotFoundException or FormatException or OverflowException)
        {
            throw new LabException(LabError.Corrupted, error.GetType().Name);
        }

        if (state.Next > experiment.Total)
        {
            throw new LabException(LabError.Corrupted, "more runs than the experiment has");
        }

        for (var index = 0; index < state.Records.Count; index++)
        {
            var record = state.Records[index];
            if (record.Variant != index / experiment.Runs || record.Run != index % experiment.Runs
                || record.Seed != Simulator.SeedFor(experiment.Seed, record.Run))
            {
                throw new LabException(LabError.Corrupted, $"run {index} out of order or with a foreign seed");
            }
        }

        if (!Write(experiment, state).AsSpan().SequenceEqual(document))
        {
            throw new LabException(LabError.Corrupted, "not canonical or SHA-256 differs");
        }

        if (state.Next > 0 && Lab.Verify(experiment, state.Records, [state.Next - 1]).Mismatches != 0)
        {
            throw new LabException(LabError.Corrupted, "the last run does not reproduce");
        }

        return state;
    }

    private static RunRecord ReadRecord(JsonElement e)
    {
        static BigInteger Big(JsonElement value)
        {
            var text = value.GetString() ?? "";
            return text.Length is >= 1 and <= 1000 && text.All(char.IsAsciiDigit) && (text.Length == 1 || text[0] != '0')
                ? BigInteger.Parse(text, CultureInfo.InvariantCulture)
                : throw new FormatException("natural");
        }

        static string? Text(JsonElement value) => value.ValueKind == JsonValueKind.Null ? null : value.GetString();

        var outcome = e.GetProperty("outcome").GetString();
        if (outcome is not ("character" or "creature" or "timeout" or "rejected"))
        {
            throw new FormatException("outcome");
        }

        var first = e.GetProperty("firstLevelTick");
        return new RunRecord(
            e.GetProperty("variant").GetInt32(),
            e.GetProperty("run").GetInt32(),
            e.GetProperty("seed").GetInt64(),
            outcome,
            Text(e.GetProperty("error")),
            e.GetProperty("ticks").GetInt64(),
            e.GetProperty("hits").GetInt64(),
            Big(e.GetProperty("damage")),
            e.GetProperty("minHit").GetInt64(),
            e.GetProperty("maxHit").GetInt64(),
            e.GetProperty("defeats").GetInt64(),
            e.GetProperty("oneShots").GetInt64(),
            e.GetProperty("casts").GetInt64(),
            Big(e.GetProperty("healed")),
            Big(e.GetProperty("experience")),
            Big(e.GetProperty("levels")),
            first.ValueKind == JsonValueKind.Null ? null : first.GetInt64(),
            Big(e.GetProperty("maxValue")),
            e.GetProperty("commands").GetString()!,
            Text(e.GetProperty("result")));
    }
}

/// <summary>
/// Arquivo de checkpoint com um único gravador: <c>&lt;arquivo&gt;.lock</c> fica aberto sem compartilhamento
/// enquanto a instância existir. A gravação vai para <c>.tmp</c>, é descarregada no disco e substitui o
/// arquivo por renomeação: uma interrupção deixa o checkpoint anterior ou o novo, nunca um pedaço.
/// </summary>
public sealed class CheckpointFile : IDisposable
{
    /// <summary>20.000 rodadas ocupam cerca de 8 MiB; o limite protege a memória do perfil Econômico.</summary>
    public const long MaxBytes = 16L * 1024 * 1024;

    private readonly FileStream _lock;

    private CheckpointFile(string path, FileStream lockStream) => (FilePath, _lock) = (path, lockStream);

    public string FilePath { get; }

    public static CheckpointFile Acquire(string path)
    {
        ArgumentException.ThrowIfNullOrWhiteSpace(path);
        var full = Path.GetFullPath(path);
        try
        {
            return new CheckpointFile(full, new FileStream($"{full}.lock", FileMode.OpenOrCreate, FileAccess.ReadWrite, FileShare.None, 1, FileOptions.DeleteOnClose));
        }
        catch (IOException error)
        {
            throw new LabException(LabError.Busy, $"checkpoint in use: {error.GetType().Name}");
        }
    }

    /// <summary>Estado salvo, ou nulo se ainda não há checkpoint.</summary>
    public LabState? Load(Experiment experiment)
    {
        if (!File.Exists(FilePath))
        {
            return null;
        }

        var info = new FileInfo(FilePath);
        if (info.Length > MaxBytes)
        {
            throw new LabException(LabError.Corrupted, "checkpoint above 16 MiB");
        }

        return Checkpoint.Read(experiment, File.ReadAllBytes(FilePath));
    }

    public void Save(Experiment experiment, LabState state)
    {
        var temporary = $"{FilePath}.tmp";
        using (var stream = new FileStream(temporary, FileMode.Create, FileAccess.Write, FileShare.None))
        {
            stream.Write(Checkpoint.Write(experiment, state));
            stream.Flush(flushToDisk: true);
        }

        File.Move(temporary, FilePath, overwrite: true);
    }

    public void Dispose() => _lock.Dispose();
}
