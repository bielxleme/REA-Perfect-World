namespace Rea.Core;

public sealed record World(int Width, int Height);

public sealed record Entity(string Id, int X, int Y);

public abstract record Command(string EntityId);

/// <summary>Passo de até uma célula por eixo; (0, 0) é esperar.</summary>
public sealed record Move(string EntityId, int Dx, int Dy) : Command(EntityId);

/// <summary>Passo sorteado entre os vizinhos dentro do mundo.</summary>
public sealed record Wander(string EntityId) : Command(EntityId);

public sealed record Scenario(long Seed, World World, IReadOnlyList<Entity> Entities, IReadOnlyList<Command> Commands);

public sealed record Moved(long Tick, string EntityId, int X, int Y);

public sealed record Outcome(long Tick, IReadOnlyList<Entity> Entities, IReadOnlyList<Moved> Events);

public enum RuleError
{
    InvalidSeed,
    InvalidWorld,
    InvalidEntityCount,
    TooManyCommands,
    DuplicateEntity,
    EntityOutOfBounds,
    UnknownEntity,
    InvalidStep,
    MoveOutOfBounds,
}

/// <summary>Entrada que o Core recusa. <see cref="Path"/> aponta o campo (JSON Pointer).</summary>
public sealed class RuleViolation(RuleError error, string path) : Exception($"{error} at {path}")
{
    public RuleError Error { get; } = error;

    public string Path { get; } = path;
}
