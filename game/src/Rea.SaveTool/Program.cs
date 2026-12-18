using System.Diagnostics;
using System.Globalization;
using Rea.Contracts;
using Rea.Persistence;

// Ferramenta headless da persistência experimental (somente dados sintéticos).
//   save    <db> <slot> <cenario.json> <ticks>   começa, executa <ticks> comandos e grava
//   advance <db> <slot> <ticks>                  carrega, executa e grava
//   resume  <db> <slot>                          carrega, executa o resto e escreve o resultado
//   recover <db> <slot>                          como resume, a partir da última revisão íntegra
//   churn   <db> <slot> <cenario.json>           grava sem parar (teste de interrupção)
//   migrate <db> <slot> <novo-slot>              converte um save 0.1.0 para 0.2.0 em outro slot (LOTE-045-A)
//   show    <db> <slot>                          escreve o rea.result do save gravado, sem executar nada
// Saída: 0 ok, 2 recusado, 64 uso, 66 arquivo ilegível.
// REA_CRASH_AT=<ponto> mata o próprio processo naquele ponto (teste de interrupção).
var crashAt = Environment.GetEnvironmentVariable("REA_CRASH_AT");
var crashSkip = int.TryParse(Environment.GetEnvironmentVariable("REA_CRASH_SKIP"), NumberStyles.None, CultureInfo.InvariantCulture, out var skip) ? skip : 0;

void Checkpoint(string point)
{
    if (point == crashAt && crashSkip-- <= 0)
    {
        Process.GetCurrentProcess().Kill();
        Thread.Sleep(Timeout.Infinite);
    }
}

static int Usage()
{
    Console.Error.WriteLine("usage: Rea.SaveTool save|advance|resume|recover|churn|migrate|show <db> <slot> [...]");
    return 64;
}

static bool Ticks(string text, out int ticks) => int.TryParse(text, NumberStyles.None, CultureInfo.InvariantCulture, out ticks);

static void Emit(byte[] document)
{
    using var output = Console.OpenStandardOutput();
    output.Write(document);
}

if (args.Length < 3)
{
    return Usage();
}

var (command, path, slot) = (args[0], args[1], args[2]);
try
{
    var store = SaveStore.Open(path, Checkpoint);
    switch (command)
    {
        case "save" when args.Length == 5 && Ticks(args[4], out var ticks):
            var started = Session.Start(File.ReadAllBytes(args[3])).Advance(ticks);
            Console.Out.WriteLine(store.Save(slot, started));
            return 0;
        case "advance" when args.Length == 4 && Ticks(args[3], out var more):
            var loaded = store.Load(slot);
            Console.Out.WriteLine(store.Save(slot, loaded.Session.Advance(more), loaded.Revision));
            return 0;
        case "resume" when args.Length == 3:
            Emit(store.Load(slot).Session.Advance().Result());
            return 0;
        case "recover" when args.Length == 3:
            var recovered = store.Recover(slot);
            Console.Error.WriteLine($"recovered revision {recovered.Revision}; damaged: [{string.Join(',', recovered.Damaged)}]");
            Emit(recovered.Session.Advance().Result());
            return 0;
        case "migrate" when args.Length == 4:
            var migrated = store.Migrate(slot, args[3]);
            Console.Out.WriteLine($"{args[3]}@{migrated.Revision} {Path.GetFileName(migrated.Backup)}");
            return 0;
        case "show" when args.Length == 3:
            byte[] shown;
            try
            {
                shown = store.LoadSpatial(slot).Session.Result();
            }
            catch (SaveException error) when (error.Error == SaveError.Incompatible)
            {
                shown = store.Load(slot).Session.Result();
            }

            Emit(shown);
            return 0;
        case "churn" when args.Length == 4:
            var scenario = File.ReadAllBytes(args[3]);
            for (var i = 0; ; i++)
            {
                var session = Session.Start(scenario);
                var revision = store.Save(slot, session.Advance(i % (session.Scenario.Commands.Count + 1)));
                Console.Out.WriteLine(revision);
                Console.Out.Flush();
            }

        default:
            return Usage();
    }
}
catch (SaveException error)
{
    Console.Error.WriteLine(error.Error);
    return 2;
}
catch (ContractViolation violation)
{
    Console.Error.WriteLine(violation.Code);
    return 2;
}
catch (Rea.Core.Rpg.RpgViolation violation)
{
    Console.Error.WriteLine(ResultCodecV2.Code(violation.Error));
    return 2;
}
catch (ArgumentException)
{
    return Usage();
}
catch (Exception error) when (error is IOException or UnauthorizedAccessException)
{
    Console.Error.WriteLine($"cannot read input: {error.GetType().Name}");
    return 66;
}
