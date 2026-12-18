using Rea.Contracts;

// Uso: Rea.Headless <cenario.json>. Saída: 0 aceito, 2 recusado, 64 uso, 66 arquivo ilegível.
if (args.Length != 1)
{
    Console.Error.WriteLine("usage: Rea.Headless <scenario.json>");
    return 64;
}

byte[] input;
try
{
    using var file = File.OpenRead(args[0]);
    // Lê no máximo um byte além do limite: um arquivo enorme não entra na memória.
    var buffer = new byte[ScenarioCodecV3.MaxBytes + 1];
    var length = file.ReadAtLeast(buffer, buffer.Length, throwOnEndOfStream: false);
    input = buffer[..length];
}
catch (Exception error) when (error is IOException or UnauthorizedAccessException)
{
    Console.Error.WriteLine($"cannot read input: {error.GetType().Name}");
    return 66;
}

var (accepted, document) = ResultCodec.Execute(input);
using var output = Console.OpenStandardOutput();
output.Write(document);
return accepted ? 0 : 2;
