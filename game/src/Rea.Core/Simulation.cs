namespace Rea.Core;

/// <summary>
/// Regras autoritativas, puras: sem arquivo, relógio, rede, renderização, persistência ou IA.
/// Cada comando consome um tick. Um comando recusado recusa o cenário inteiro.
/// </summary>
public static class Simulation
{
    public const int MaxWorldSide = 1000;
    public const int MaxEntities = 64;
    public const int MaxCommands = 1000;

    public static Outcome Run(Scenario scenario)
    {
        ArgumentNullException.ThrowIfNull(scenario);
        var entities = Load(scenario);
        var random = new SplitMix64((ulong)scenario.Seed);
        var events = new List<Moved>(scenario.Commands.Count);
        long tick = 0;

        for (var index = 0; index < scenario.Commands.Count; index++)
        {
            var command = scenario.Commands[index];
            if (!entities.TryGetValue(command.EntityId, out var entity))
            {
                throw new RuleViolation(RuleError.UnknownEntity, $"/commands/{index}/entity");
            }

            var next = command switch
            {
                Move move => Step(scenario.World, entity, move, index),
                Wander => Roam(scenario.World, entity, ref random),
                _ => throw new ArgumentException($"unsupported command {command.GetType().Name}", nameof(scenario)),
            };

            tick = checked(tick + 1);
            entities[next.Id] = next;
            events.Add(new Moved(tick, next.Id, next.X, next.Y));
        }

        return new Outcome(tick, [.. entities.Values], events);
    }

    private static SortedDictionary<string, Entity> Load(Scenario scenario)
    {
        if (scenario.Seed < 0)
        {
            throw new RuleViolation(RuleError.InvalidSeed, "/seed");
        }

        var world = scenario.World;
        if (world.Width is < 1 or > MaxWorldSide || world.Height is < 1 or > MaxWorldSide)
        {
            throw new RuleViolation(RuleError.InvalidWorld, "/world");
        }

        if (scenario.Entities.Count is < 1 or > MaxEntities)
        {
            throw new RuleViolation(RuleError.InvalidEntityCount, "/entities");
        }

        if (scenario.Commands.Count > MaxCommands)
        {
            throw new RuleViolation(RuleError.TooManyCommands, "/commands");
        }

        // Ordem ordinal: o resultado não depende da ordem de entrada nem da cultura do host.
        var entities = new SortedDictionary<string, Entity>(StringComparer.Ordinal);
        for (var index = 0; index < scenario.Entities.Count; index++)
        {
            var entity = scenario.Entities[index];
            if (!Inside(world, entity.X, entity.Y))
            {
                throw new RuleViolation(RuleError.EntityOutOfBounds, $"/entities/{index}");
            }

            if (!entities.TryAdd(entity.Id, entity))
            {
                throw new RuleViolation(RuleError.DuplicateEntity, $"/entities/{index}/id");
            }
        }

        return entities;
    }

    private static bool Inside(World world, int x, int y) => x >= 0 && x < world.Width && y >= 0 && y < world.Height;

    private static Entity Step(World world, Entity entity, Move move, int index)
    {
        if (move.Dx is < -1 or > 1 || move.Dy is < -1 or > 1)
        {
            throw new RuleViolation(RuleError.InvalidStep, $"/commands/{index}");
        }

        var x = checked(entity.X + move.Dx);
        var y = checked(entity.Y + move.Dy);
        return Inside(world, x, y)
            ? entity with { X = x, Y = y }
            : throw new RuleViolation(RuleError.MoveOutOfBounds, $"/commands/{index}");
    }

    private static Entity Roam(World world, Entity entity, ref SplitMix64 random)
    {
        var options = new List<Entity>(9);
        for (var dy = -1; dy <= 1; dy++)
        {
            for (var dx = -1; dx <= 1; dx++)
            {
                if (Inside(world, entity.X + dx, entity.Y + dy))
                {
                    options.Add(entity with { X = entity.X + dx, Y = entity.Y + dy });
                }
            }
        }

        return options[random.NextBelow(options.Count)];
    }
}
