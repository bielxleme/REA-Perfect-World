using System.Globalization;
using System.Text;
using System.Text.Json.Nodes;
using Rea.Contracts;
using Rea.Core.Rpg;
using Rea.Core.Spatial;
using Xunit;

namespace Rea.Core.Tests;

/// <summary>LOTE-045-A: movimento inteiro em ticks fixos, alcance euclidiano, cadências, segmentos e conversão.</summary>
public sealed class SpatialTests
{
    private const long HeroSpeed = SpatialMigration.CharacterSpeed;
    private static readonly World Wide = new(1000, 1000);

    private static byte[] Read(string file) => File.ReadAllBytes(Path.Combine(AppContext.BaseDirectory, "fixtures", file));

    private static Body At(long x, long y, int heading = 0, bool moving = true, long speed = HeroSpeed) =>
        new(x, y, 0, 0, 0, heading, moving, speed, 0);

    private static Body Walk(Body body, int ticks, World? world = null)
    {
        for (var i = 0; i < ticks; i++)
        {
            body = Motion.Advance(world ?? Wide, body);
        }

        return body;
    }

    private static RpgError Error(Action action) => Assert.Throws<RpgViolation>(action).Error;

    private static byte[] Definition() => Read("valid/field-idle.json");

    private static SpatialSession Begin() => SpatialSession.Start(Definition());

    [Fact]
    public void Opposite_headings_cancel_exactly()
    {
        for (var heading = 0; heading < Motion.Headings; heading++)
        {
            var (x, y) = Motion.Direction(heading);
            var (ox, oy) = Motion.Direction((heading + 128) % Motion.Headings);
            Assert.Equal((-x, -y), (ox, oy));
        }

        Assert.Equal((Motion.Unit, 0L), Motion.Direction(0));
        Assert.Equal((0L, Motion.Unit), Motion.Direction(64));
    }

    [Theory]
    [InlineData(HeroSpeed)]
    [InlineData(SpatialMigration.CreatureSpeed)]
    [InlineData(1)]
    [InlineData(999_999)]
    [InlineData(Motion.MaxSpeed)]
    public void Going_and_returning_ends_at_the_exact_point(long speed)
    {
        var start = At(500 * Motion.Unit, 500 * Motion.Unit, speed: speed);
        for (var heading = 0; heading < Motion.Headings; heading++)
        {
            var back = Walk(Walk(start with { Heading = heading }, 100) with { Heading = (heading + 128) % Motion.Headings }, 100);
            Assert.Equal(start with { Heading = back.Heading }, back);
        }
    }

    [Fact]
    public void Speed_is_the_same_in_every_direction()
    {
        // 60 s simulados por direção; a tabela e os restos limitam o erro a 0,01 %.
        foreach (var speed in new[] { HeroSpeed, SpatialMigration.CreatureSpeed, 1_000L })
        {
            for (var heading = 0; heading < Motion.Headings; heading++)
            {
                var end = Walk(At(500 * Motion.Unit, 500 * Motion.Unit, heading, speed: speed), 60 * Motion.TickRate);
                var distance = Math.Sqrt(Math.Pow(end.X - (500.0 * Motion.Unit), 2) + Math.Pow(end.Y - (500.0 * Motion.Unit), 2));
                // Uma unidade (1 µm) de tolerância por eixo, pela fração ainda não percorrida.
                Assert.InRange(distance, (speed * 60 * 0.9999) - 2, (speed * 60 * 1.0001) + 2);
            }
        }
    }

    [Fact]
    public void Remainder_never_drifts()
    {
        // 1/3 de unidade por tick: depois de 3 ticks, exatamente uma unidade; em qualquer sentido.
        var slow = At(Motion.Unit, Motion.Unit, speed: 10);
        Assert.Equal((Motion.Unit, 10L * Motion.Unit), (Walk(slow, 1).X, Walk(slow, 1).RestX));
        Assert.Equal(slow with { X = Motion.Unit + 1 }, Walk(slow, 3));
        Assert.Equal(slow with { X = Motion.Unit - 1, Heading = 128 }, Walk(slow with { Heading = 128 }, 3));
        Assert.Equal((Motion.Unit - 1, 20L * Motion.Unit), (Walk(slow with { Heading = 128 }, 1).X, Walk(slow with { Heading = 128 }, 1).RestX));
        Assert.Equal((500 * Motion.Unit) + (HeroSpeed * 60), Walk(At(500 * Motion.Unit, 500 * Motion.Unit), 1800).X);
    }

    [Fact]
    public void Borders_slide_and_never_leak()
    {
        var world = new World(4, 4);
        var corner = Walk(At(2 * Motion.Unit, 2 * Motion.Unit, 20), 600, world);
        Assert.Equal((3_500_000L, 3_500_000L, 0L, 0L), (corner.X, corner.Y, corner.RestX, corner.RestY));

        var sliding = Walk(At(3_500_000, Motion.Unit, 20), 5, world);
        Assert.Equal(3_500_000, sliding.X);
        Assert.True(sliding.Y > Motion.Unit);

        var tiny = Walk(At(500_000, 500_000, 77, speed: Motion.MaxSpeed), 10, new World(1, 1));
        Assert.Equal((500_000L, 500_000L), (tiny.X, tiny.Y));
    }

    [Fact]
    public void Range_is_euclidean_and_exact_to_one_unit()
    {
        var settings = SpatialMigration.Settings;
        var origin = At(0, 0);
        Assert.True(Field.Reaches(settings, origin, At(1_500_000, 0), 1));
        Assert.False(Field.Reaches(settings, origin, At(1_500_001, 0), 1));
        Assert.True(Field.Reaches(settings, origin, At(900_000, 1_200_000), 1)); // 3-4-5: exatamente 1,5 m
        Assert.False(Field.Reaches(settings, origin, At(900_000, 1_200_001), 1));
        Assert.True(Field.Reaches(settings, origin, At(4_500_000, 0), 4));
        // Extremos do contrato: mundo de 1.000 m e alcance máximo, sem estouro.
        Assert.False(Field.Reaches(settings, origin, At(1000 * Motion.Unit, 1000 * Motion.Unit), Battle.MaxRange));
        Assert.True(Field.Reaches(new SimulationSettings(0, Field.MaxReach), origin, At(1010 * Motion.Unit, 0), Battle.MaxRange));
        Assert.Throws<OverflowException>(() => Field.SquaredDistance(At(long.MinValue, 0), At(long.MaxValue, 0)));
    }

    [Fact]
    public void Overflow_is_refused_instead_of_wrapping()
    {
        Assert.Throws<OverflowException>(() => Motion.Advance(Wide, At(long.MaxValue, 0, speed: Motion.MaxSpeed)));
        Assert.Throws<OverflowException>(() => Motion.Advance(Wide, At(0, 0, speed: long.MaxValue)));
        Assert.Throws<ArgumentOutOfRangeException>(() => Motion.Direction(256));
        Assert.Throws<ArgumentOutOfRangeException>(() => Motion.Direction(-1));
        var (rules, state) = Field.Start(ScenarioCodecV3.Parse(Definition()));
        Assert.Throws<OverflowException>(() => Field.Tick(rules, state with { Tick = long.MaxValue }));
    }

    [Fact]
    public void Action_recovery_never_holds_movement_and_is_per_entity()
    {
        var session = Begin();
        session.Apply(new Equip("hero", "short-blade"));
        session.Apply(new Steer("hero", 0));
        session.Tick();
        Assert.Equal(RpgError.NotReady, Error(() => session.Apply(new Equip("hero", "padded-vest"))));
        session.Apply(new Steer("hero", 64)); // direção nova durante o intervalo
        session.Apply(new SelectNearest("hero"));
        session.Apply(new SelectTarget("slime-a", "hero"));
        session.Apply(new Attack("slime-a")); // o intervalo do herói não é o da criatura
        Assert.Equal(6, session.Commands.Count);
        for (var i = 0; i < 29; i++)
        {
            session.Tick();
        }

        session.Apply(new Equip("hero", "padded-vest"));
        Assert.Equal(RpgError.NotReady, Error(() => session.Apply(new Attack("slime-a"))));
        Assert.True(session.State.Bodies[Field.Find(session.State, "hero")].Y > 2 * Motion.Unit);
    }

    [Fact]
    public void Refused_command_changes_nothing()
    {
        var session = Begin();
        var before = session.Result();
        Assert.Equal(RpgError.NoTarget, Error(() => session.Apply(new Attack("hero"))));
        Assert.Equal(RpgError.UnknownEntity, Error(() => session.Apply(new Stop("ghost"))));
        Assert.Equal(RpgError.InvalidStep, Error(() => session.Apply(new Steer("hero", 256))));
        Assert.Equal(before, session.Result());
        Assert.Empty(session.Commands);
    }

    [Fact]
    public void Field_fixture_matches_the_committed_golden_result()
    {
        var (accepted, document) = ResultCodec.Execute(Read("valid/field.json"));
        Assert.True(accepted, Encoding.UTF8.GetString(document));
        Assert.Equal(Encoding.UTF8.GetString(Read("valid/field.result.json")).TrimEnd('\n'), Encoding.UTF8.GetString(document));
    }

    [Fact]
    public void Same_input_gives_identical_bytes_in_any_culture()
    {
        var expected = ResultCodec.Execute(Read("valid/field.json")).Document;
        var previous = CultureInfo.CurrentCulture;
        try
        {
            var odd = (CultureInfo)CultureInfo.InvariantCulture.Clone();
            odd.NumberFormat.NegativeSign = "~";
            CultureInfo.CurrentCulture = odd;
            Assert.Equal(expected, ResultCodec.Execute(Read("valid/field.json")).Document);
        }
        finally
        {
            CultureInfo.CurrentCulture = previous;
        }
    }

    /// <summary>15 minutos simulados com direção nova a cada tick e combate: o pior caso de um segmento, sem recusa.</summary>
    [Fact]
    public void Longest_segment_fits_every_limit()
    {
        var session = Worst(ScenarioCodecV3.MaxTicks);
        Assert.Equal(0, session.Segment);
        Assert.Equal(ScenarioCodecV3.MaxTicks, session.State.Tick);
        Assert.True(session.Commands.Count is > ScenarioCodecV3.MaxTicks and <= ScenarioCodecV3.MaxCommands);

        var save = SaveCodecV2.Write(session);
        Assert.True(save.Length <= SaveCodecV2.MaxBytes / 2, $"{save.Length} bytes");
        Assert.Equal(save, SaveCodecV2.Write(SaveCodecV2.Read(save)));

        var scenario = Scenario(session.Commands, session.State.Tick);
        Assert.True(scenario.Length <= ScenarioCodecV3.MaxBytes, $"{scenario.Length} bytes");
        Assert.Equal(session.Result(), ResultCodecV3.Execute(scenario).Document);
    }

    /// <summary>Dividir a sessão não muda a simulação: os segmentos em sequência dão o estado da execução contínua.</summary>
    [Fact]
    public void Replay_across_segments_equals_one_continuous_run()
    {
        const int total = 60_000; // 33 min simulados
        var continuous = Begin();
        var split = Begin();
        var parts = new List<(SpatialState Origin, TimedCommand[] Commands, long Until)>();
        for (var tick = 0; tick < total; tick++)
        {
            var (origin, commands, until) = (split.Origin, split.Commands, split.State.Tick);
            if (split.State.Tick - split.Origin.Tick + 1 > ScenarioCodecV3.MaxTicks)
            {
                parts.Add((origin, [.. commands], until));
            }

            split.RollIfNeeded(1, 2);
            foreach (var session in new[] { continuous, split })
            {
                session.Apply(new Steer("hero", tick * 7 % Motion.Headings));
                if (tick % 60 == 0)
                {
                    session.Apply(new Roam("slime-b"));
                }

                session.Tick();
            }
        }

        parts.Add((split.Origin, [.. split.Commands], split.State.Tick));
        Assert.Equal(2, split.Segment);
        Assert.Equal(3, parts.Count);
        Assert.Equal(total, split.State.Tick);
        AssertSame(continuous.State, split.State);

        var state = parts[0].Origin;
        foreach (var part in parts)
        {
            AssertSame(part.Origin, state);
            state = Field.Run(split.Rules, state, part.Commands, part.Until, []);
        }

        AssertSame(continuous.State, state);
        var reloaded = SaveCodecV2.Read(SaveCodecV2.Write(split));
        Assert.Equal((2, 54_000L), (reloaded.Segment, reloaded.Origin.Tick));
        Assert.Equal(split.Result(), reloaded.Result());
    }

    [Fact]
    public void A_segment_rolls_on_commands_and_events_too()
    {
        var session = Begin();
        for (var i = 0; i < ScenarioCodecV3.MaxCommands; i++)
        {
            session.Apply(new Stop("hero"));
        }

        Assert.Throws<InvalidOperationException>(session.Roll); // só entre ticks
        session.Tick();
        Assert.True(session.RollIfNeeded(1, 1));
        Assert.Equal((1, 0), (session.Segment, session.Commands.Count));
        Assert.False(session.RollIfNeeded(1, 1));
    }

    [Fact]
    public void Saved_session_continues_byte_for_byte_at_any_tick()
    {
        var script = ScenarioCodecV3.Parse(Read("valid/field.json"));
        var golden = ResultCodec.Execute(Read("valid/field.json")).Document;
        foreach (var cut in new long[] { 0, 1, 60, 61, 120, 121, 216, 251, 399 })
        {
            var session = Play(Begin(), script.Commands, cut);
            var document = SaveCodecV2.Write(session);
            var loaded = SaveCodecV2.Read(document);
            Assert.Equal(document, SaveCodecV2.Write(loaded));
            Assert.Equal(golden, Play(loaded, script.Commands, script.Ticks).Result());
        }
    }

    [Fact]
    public void Tampered_save_is_refused()
    {
        var script = ScenarioCodecV3.Parse(Read("valid/field.json"));
        var document = SaveCodecV2.Write(Play(Begin(), script.Commands, 255)); // o herói está andando
        foreach (var edit in new Action<JsonNode>[]
        {
            n => n["state"]!["entities"]![0]!["x"] = 600_000,
            n => n["state"]!["tick"] = 256,
            n => n["origin"]!["entities"]![0]!["x"] = 600_000,
            n => n["origin"]!["random"] = "1",
            n => n["commands"]!.AsArray().RemoveAt(0),
            n => n["commands"]![8]!["heading"] = 6,
            n => n["events"]!.AsArray().RemoveAt(0),
            n => n["segment"] = 1,
            n => n["scenario"]!["entities"]![0]!["speed"] = 1,
            n => n["state"]!["entities"]![0]!["health"] = 1,
        })
        {
            var node = JsonNode.Parse(document)!;
            edit(node);
            if (node["segment"]!.GetValue<int>() == 1)
            {
                // Um segmento posterior confia na origem gravada, mas ela precisa respeitar os invariantes.
                node["origin"]!["entities"]![0]!["restX"] = Motion.Divisor;
            }

            var refused = Assert.Throws<SaveFormatException>(() => SaveCodecV2.Read(Encoding.UTF8.GetBytes(node.ToJsonString())));
            Assert.False(refused.Incompatible);
        }

        var newer = JsonNode.Parse(document)!;
        newer["version"] = "9.0.0"; // longe das versões que existem: 0.4.0 (LOTE-046-C) e 0.5.0 (LOTE-047-A) já foram usadas aqui
        Assert.True(Assert.Throws<SaveFormatException>(() => SaveCodecV2.Read(Encoding.UTF8.GetBytes(newer.ToJsonString()))).Incompatible);
        // Um leitor antigo não confunde o formato novo com um save estragado.
        Assert.True(Assert.Throws<SaveFormatException>(() => SaveCodec.Read(document)).Incompatible);
    }

    [Fact]
    public void Grid_session_converts_without_losing_anything()
    {
        var total = ScenarioCodecV2.Parse(Read("valid/battle.json")).Commands.Count;
        for (var cut = 0; cut <= total; cut++)
        {
            var node = JsonNode.Parse(Read("valid/battle.json"))!;
            while (node["commands"]!.AsArray().Count > cut)
            {
                node["commands"]!.AsArray().RemoveAt(cut);
            }

            var old = Session.Start(Encoding.UTF8.GetBytes(node.ToJsonString())).Advance();
            var source = new MigrationSource("0.1.0", "old", 1, new string('a', 64));
            var converted = SpatialMigration.Convert(old, source);
            Assert.Equal(old.State.Random, converted.State.Random);
            for (var i = 0; i < old.State.Combatants.Count; i++)
            {
                var (before, after) = (old.State.Combatants[i], converted.State.Combatants[i]);
                // Combatentes são registros com listas: a referência é a mesma, só a célula vira posição.
                Assert.Equal(before with { X = 0, Y = 0 }, after);
                Assert.Equal((SpatialMigration.Center(before.X), SpatialMigration.Center(before.Y)), (converted.State.Bodies[i].X, converted.State.Bodies[i].Y));
            }

            var save = SaveCodecV2.Write(converted);
            var read = SaveCodecV2.Read(save);
            Assert.Equal(source, read.MigratedFrom);
            Assert.Equal(save, SaveCodecV2.Write(read));
        }

        var pending = Session.Start(Read("valid/battle.json"));
        Assert.Throws<ContractViolation>(() => SpatialMigration.Convert(pending, new MigrationSource("0.1.0", "old", 1, new string('a', 64))));
    }

    [Fact]
    public void Converted_scenario_is_the_spatial_one()
    {
        // field-idle.json é battle.json convertido à mão pelo gerador de fixtures, com outra formatação.
        Assert.Equal(Begin().Definition.ToArray().Length, SpatialMigration.Convert(Read("valid/battle.json")).Length);
        Assert.True(JsonNode.DeepEquals(JsonNode.Parse(Definition()), JsonNode.Parse(SpatialMigration.Convert(Read("valid/battle.json")))));
    }

    [Fact]
    public void Advance_request_is_strict()
    {
        static AdvanceRequest Parse(string text) => ScenarioCodecV3.ParseAdvance(JsonNode.Parse(text)!.Deserialize());
        var request = Parse("""{"op":"advance","from":7,"ticks":3,"commands":[{"at":0,"type":"stop","entity":"hero"},{"at":2,"type":"steer","entity":"hero","heading":9}]}""");
        Assert.Equal([new TimedCommand(7, new Stop("hero")), new TimedCommand(9, new Steer("hero", 9))], request.Commands);
        foreach (var wrong in new[]
        {
            """{"op":"advance","from":7,"ticks":0,"commands":[]}""",
            """{"op":"advance","from":7,"ticks":9,"commands":[]}""",
            """{"op":"advance","from":-1,"ticks":1,"commands":[]}""",
            """{"op":"advance","from":0,"ticks":1,"commands":[{"at":1,"type":"stop","entity":"hero"}]}""",
            """{"op":"advance","from":0,"ticks":2,"commands":[{"at":1,"type":"stop","entity":"hero"},{"at":0,"type":"stop","entity":"hero"}]}""",
            """{"op":"advance","from":0,"ticks":1,"commands":[],"extra":1}""",
            """{"op":"advance","from":0,"ticks":1,"commands":[{"at":0,"type":"move","entity":"hero","dx":1,"dy":0}]}""",
        })
        {
            Assert.Throws<ContractViolation>(() => Parse(wrong));
        }
    }

    private static SpatialSession Play(SpatialSession session, IReadOnlyList<TimedCommand> script, long until)
    {
        var next = script.TakeWhile(c => c.Tick < session.State.Tick).Count();
        while (session.State.Tick < until)
        {
            for (; next < script.Count && script[next].Tick == session.State.Tick; next++)
            {
                session.Apply(script[next].Command);
            }

            session.Tick();
        }

        return session;
    }

    private static SpatialSession Worst(int ticks)
    {
        var session = Begin();
        session.Apply(new SelectNearest("hero"));
        for (var tick = 0; tick < ticks; tick++)
        {
            session.Apply(new Steer("hero", tick * 97 % Motion.Headings));
            if (tick % 30 == 0)
            {
                session.Apply(new Roam("slime-a"));
                session.Apply(new Roam("slime-b"));
                session.Apply(new SelectTarget("slime-b", "hero"));
                session.Apply(new SelectTarget("slime-a", "hero"));
            }

            session.Tick();
        }

        return session;
    }

    private static byte[] Scenario(IReadOnlyList<TimedCommand> commands, long ticks)
    {
        var node = JsonNode.Parse(Definition())!;
        node["ticks"] = ticks;
        node["commands"] = new JsonArray([.. commands.Select(c => JsonNode.Parse(Write(c)))]);
        return Encoding.UTF8.GetBytes(node.ToJsonString());
    }

    private static byte[] Write(TimedCommand command)
    {
        using var stream = new MemoryStream();
        using (var writer = new System.Text.Json.Utf8JsonWriter(stream))
        {
            ScenarioCodecV3.WriteCommand(writer, command);
        }

        return stream.ToArray();
    }

    private static void AssertSame(SpatialState expected, SpatialState actual)
    {
        Assert.Equal((expected.Tick, expected.Random), (actual.Tick, actual.Random));
        Assert.Equal(expected.Bodies, actual.Bodies);
        Assert.Equal(expected.Combatants.Select(c => (c.Id, c.Health, c.Energy, c.Experience, c.Target)),
            actual.Combatants.Select(c => (c.Id, c.Health, c.Energy, c.Experience, c.Target)));
    }
}

internal static class JsonNodeExtensions
{
    public static System.Text.Json.JsonElement Deserialize(this JsonNode node) =>
        System.Text.Json.JsonDocument.Parse(node.ToJsonString()).RootElement;
}
