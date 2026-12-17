using System.Diagnostics;
using System.Globalization;
using Rea.SimLab;

// Simulation Lab headless (LOTE-040, EXPERIMENTAL, somente dados sintéticos).
//   run    <experimento.json> <relatorio.json> [--checkpoint <arquivo>] [--budget <rodadas>]
//          sem checkpoint: tudo em memória. Com checkpoint: retoma se existir; grava a cada checkpointEvery.
//   verify <experimento.json> <relatorio.json>          reexecuta todas as rodadas e compara com o relatório
//   replay <experimento.json> <variante> <rodada>       escreve o rea.result 0.2.0 da rodada
//   export <experimento.json> <variante> <rodada> <cenario.json>   cenário rea.scenario 0.2.0 da rodada
// Saída: 0 ok, 2 recusado ou divergente, 3 incompleto (checkpoint salvo), 64 uso, 66 arquivo ilegível.
// REA_SIMLAB_CRASH_AFTER=<n> mata o próprio processo logo após o n-ésimo checkpoint (teste de interrupção).
var crashAfter = int.TryParse(Environment.GetEnvironmentVariable("REA_SIMLAB_CRASH_AFTER"), NumberStyles.None, CultureInfo.InvariantCulture, out var crash) ? crash : -1;
using var cancel = new CancellationTokenSource();
Console.CancelKeyPress += (_, e) =>
{
    e.Cancel = true; // não encerra à força: descarta a rodada em curso, salva o checkpoint e sai com 3
    cancel.Cancel();
};

static int Usage()
{
    Console.Error.WriteLine("usage: Rea.SimTool run|verify|replay|export <experiment.json> ...");
    return 64;
}

static bool Count(string text, out int value) => int.TryParse(text, NumberStyles.None, CultureInfo.InvariantCulture, out value);

static void Atomic(string path, byte[] content)
{
    var full = Path.GetFullPath(path);
    var temporary = $"{full}.tmp";
    using (var stream = new FileStream(temporary, FileMode.Create, FileAccess.Write, FileShare.None))
    {
        stream.Write(content);
        stream.Flush(flushToDisk: true);
    }

    File.Move(temporary, full, overwrite: true);
}

if (args.Length < 2)
{
    return Usage();
}

try
{
    if (new FileInfo(args[1]).Length > ExperimentCodec.MaxBytes)
    {
        Console.Error.WriteLine("INVALID_EXPERIMENT : larger than 1 MiB");
        return 2;
    }

    var experiment = ExperimentCodec.Parse(File.ReadAllBytes(args[1]));
    switch (args[0])
    {
        case "run" when args.Length >= 3:
        {
            string? checkpointPath = null;
            var budget = int.MaxValue;
            for (var i = 3; i < args.Length; i += 2)
            {
                if (i + 1 >= args.Length)
                {
                    return Usage();
                }

                if (args[i] == "--checkpoint")
                {
                    checkpointPath = args[i + 1];
                }
                else if (args[i] == "--budget" && Count(args[i + 1], out var parsed) && parsed > 0)
                {
                    budget = parsed;
                }
                else
                {
                    return Usage();
                }
            }

            LabState state;
            bool complete;
            if (checkpointPath is null)
            {
                state = Lab.Fresh(experiment);
                complete = Lab.Advance(experiment, state, budget, cancel.Token);
            }
            else
            {
                using var file = CheckpointFile.Acquire(checkpointPath);
                state = file.Load(experiment) ?? Lab.Fresh(experiment);
                var saved = 0;
                complete = Lab.Advance(experiment, state, budget, cancel.Token, s =>
                {
                    file.Save(experiment, s);
                    if (++saved == crashAfter)
                    {
                        Process.GetCurrentProcess().Kill();
                        Thread.Sleep(Timeout.Infinite);
                    }
                });
            }

            Console.Error.WriteLine($"runs {state.Next}/{experiment.Total}");
            if (!complete)
            {
                return 3;
            }

            var report = Lab.Report(experiment, state);
            Atomic(args[2], report);
            return Verification(report) == 0 ? 0 : 2;
        }

        case "verify" when args.Length == 3:
        {
            var state = Lab.Fresh(experiment);
            Lab.Advance(experiment, state, int.MaxValue, cancel.Token);
            var expected = File.ReadAllBytes(args[2]);
            if (!state.Complete(experiment) || !Lab.Report(experiment, state).AsSpan().SequenceEqual(expected))
            {
                Console.Error.WriteLine("MISMATCH: the report does not reproduce");
                return 2;
            }

            Console.Error.WriteLine($"reproduced {experiment.Total} runs byte for byte");
            return 0;
        }

        case "replay" or "export" when args.Length == (args[0] == "replay" ? 4 : 5):
        {
            if (!Count(args[2], out var v) || v >= experiment.Variants.Count || !Count(args[3], out var run) || run >= experiment.Runs)
            {
                return Usage();
            }

            var variant = experiment.Variants[v];
            var trace = Simulator.Run(experiment, variant, run);
            if (args[0] == "export")
            {
                Atomic(args[4], ScenarioWriter.Write(trace.Scenario, variant.Formulas.Id, variant.Formulas.Version));
                return 0;
            }

            if (trace.ResultDocument is null)
            {
                Console.Error.WriteLine(trace.Record.Error);
                return 2;
            }

            using var output = Console.OpenStandardOutput();
            output.Write(trace.ResultDocument);
            return 0;
        }

        default:
            return Usage();
    }
}
catch (ExperimentException error)
{
    Console.Error.WriteLine($"INVALID_EXPERIMENT {error.Path}: {error.Message}");
    return 2;
}
catch (LabException error)
{
    Console.Error.WriteLine(error.Error.ToString().ToUpperInvariant());
    return 2;
}
catch (Exception error) when (error is IOException or UnauthorizedAccessException)
{
    Console.Error.WriteLine($"cannot read or write: {error.GetType().Name}");
    return 66;
}

static int Verification(byte[] report)
{
    using var document = System.Text.Json.JsonDocument.Parse(report);
    var mismatches = document.RootElement.GetProperty("verification").GetProperty("mismatches").GetInt32();
    if (mismatches != 0)
    {
        Console.Error.WriteLine($"MISMATCH: {mismatches} replayed run(s) differ");
    }

    return mismatches;
}
