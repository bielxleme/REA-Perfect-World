using System.Text;
using System.Text.Json.Nodes;
using Rea.Contracts;
using Rea.Core.Rpg;
using Rea.Core.Spatial;
using Xunit;

namespace Rea.Persistence.Tests;

/// <summary>LOTE-047-B: save 0.6.0 com conjuração, recargas e efeitos em andamento, e migração explícita do 0.5.0.</summary>
public sealed class AbilitySaveTests : IDisposable
{
    private readonly string _folder = Directory.CreateTempSubdirectory("rea-abilities-").FullName;

    private string Db => Path.Combine(_folder, "saves.db");

    public void Dispose() => Directory.Delete(_folder, recursive: true);

    private static JsonObject Skill(string id, string target, long range, int cast, int cooldown, string effects) => new()
    {
        ["id"] = id, ["name"] = id, ["description"] = id, ["level"] = 1, ["learned"] = true, ["cost"] = 1, ["cast"] = cast, ["recovery"] = 5,
        ["cooldown"] = cooldown, ["target"] = target, ["range"] = range, ["radius"] = 0, ["effects"] = JsonNode.Parse(effects), ["animation"] = "a", ["visual"] = "v",
    };

    private static JsonObject Fighting()
    {
        var document = JsonNode.Parse(File.ReadAllBytes(Path.Combine(AppContext.BaseDirectory, "fixtures", "terrain-idle.json")))!.AsObject();
        document["version"] = "0.6.0";
        document["attacks"] = new JsonArray(new JsonObject { ["id"] = "slash", ["style"] = "melee", ["windup"] = 8, ["recovery"] = 10, ["interval"] = 30, ["range"] = 1_600_000 });
        foreach (var (index, entity) in document["entities"]!.AsArray().Index())
        {
            entity!["attacks"] = new JsonArray("slash");
            if (index > 0)
            {
                entity["attributes"]!["vitality"] = 4;
                entity["behavior"] = new JsonObject
                {
                    ["profile"] = "reactive", ["perception"] = 6_000_000, ["attackRange"] = 1_500_000, ["patrol"] = 1_000_000, ["leash"] = 8_000_000, ["respawn"] = 60,
                };
            }
        }

        return document;
    }

    private static byte[] Bytes(JsonNode node) => Encoding.UTF8.GetBytes(node.ToJsonString());

    private static byte[] Casting(Action<JsonObject>? edit = null)
    {
        var document = Fighting();
        document["version"] = "0.7.0";
        document["abilities"] = new JsonObject
        {
            ["id"] = "test", ["version"] = "0.1.0",
            ["entries"] = new JsonArray(
                Skill("wound", "enemy", 8_000_000, 12, 20, """[{"kind":"damage","power":150},{"kind":"dot","power":90,"duration":60,"period":15,"stacks":3}]"""),
                Skill("guard", "self", 0, 0, 25, """[{"kind":"buff","stat":"defense","power":100,"duration":40,"stacks":2}]""")),
        };
        foreach (var (index, entity) in document["entities"]!.AsArray().Index())
        {
            entity!["abilities"] = index == 0 ? new JsonArray("wound", "guard") : [];
        }

        edit?.Invoke(document);
        return Bytes(document);
    }

    private static List<RpgEvent> Step(SpatialSession s, int tick)
    {
        var events = new List<RpgEvent>();
        foreach (var ability in new[] { "wound", "guard" })
        {
            if (tick % 30 == (ability == "wound" ? 0 : 14))
            {
                try
                {
                    if (s.State.Combatants[0].Target is null)
                    {
                        events.AddRange(s.Apply(new SelectNearest("hero")));
                    }

                    events.AddRange(s.Apply(new Invoke("hero", ability)));
                }
                catch (RpgViolation)
                {
                    // recusado nas duas sessões, igualmente
                }
            }
        }

        events.AddRange(s.Tick());
        return events;
    }

    [Theory]
    [InlineData(false)]
    [InlineData(true)]
    public void Saving_on_every_tick_changes_no_cost_damage_reward_or_timer(bool roll)
    {
        var (whole, resumed) = (SpatialSession.Start(Casting()), SpatialSession.Start(Casting()));
        var store = SaveStore.Open(Db);
        long revision = 0;
        var (a, b) = (new List<RpgEvent>(), new List<RpgEvent>());
        var (casting, cooling, affected) = (0, 0, 0);
        for (var tick = 0; tick < 240; tick++)
        {
            a.AddRange(Step(whole, tick));
            b.AddRange(Step(resumed, tick));
            if (roll)
            {
                whole.Roll();
                resumed.Roll();
            }

            casting += resumed.State.Fighters![0] is { Stage: Stage.Windup, Ability: not null } ? 1 : 0;
            cooling += resumed.State.Fighters[0].Cooldowns is { Count: > 0 } ? 1 : 0;
            affected += resumed.State.Combatants.Any(c => c.Effects!.Count > 0) ? 1 : 0;
            revision = store.Save("t", resumed, revision);
            resumed = store.LoadSpatial("t").Session;
            Assert.Equal(whole.Result(), resumed.Result());
        }

        Assert.True(casting > 10 && cooling > 10 && affected > 10);
        Assert.Equal(a, b);
        Assert.Contains(a, e => e is Gained);
        Assert.Contains("\"version\":\"0.6.0\"", Encoding.UTF8.GetString(SaveCodecV2.Write(resumed)));
    }

    /// <summary>Origem confiada (segmento novo) com um dano periódico e uma recarga; cada campo estragado é recusado.</summary>
    [Theory]
    [InlineData("effects/0/stacks", "4")]
    [InlineData("effects/0/until", "9999")]
    [InlineData("effects/0/next", "9999")]
    [InlineData("effects/0/source", "\"slime-b\"")]
    [InlineData("effects/0/ability", "\"ghost\"")]
    [InlineData("effects/0/index", "0")]
    [InlineData("abilities", "[\"ghost\"]")]
    [InlineData("hero/cooldowns/0/until", "9999")]
    [InlineData("hero/cooldowns/0/ability", "\"ghost\"")]
    [InlineData("hero/ability", "\"ghost\"")]
    [InlineData("hero/order", "{\"attack\":null,\"target\":\"slime-a\",\"life\":0,\"wayX\":-1,\"wayY\":-1,\"lastX\":0,\"lastY\":0,\"stalls\":0,\"ability\":null}")]
    public void Tampered_abilities_are_refused(string path, string value)
    {
        var s = SpatialSession.Start(Casting());
        for (var tick = 0; tick < 400 && !s.State.Combatants.Any(c => c.Effects!.Count > 0 && c.Kind == Kind.Creature); tick++)
        {
            Step(s, tick);
        }

        s.Roll();
        var node = JsonNode.Parse(SaveCodecV2.Write(s))!;
        Assert.NotNull(SaveCodecV2.Read(Bytes(node)));
        var entities = node["origin"]!["entities"]!.AsArray();
        var parts = path.Split('/').ToList();
        var place = parts[0] == "hero" ? entities[0]!["fighter"]! : entities.First(e => e!["effects"]!.AsArray().Count > 0 && (string)e["kind"]! == "creature")!;
        if (parts[0] == "hero")
        {
            parts.RemoveAt(0);
        }

        foreach (var part in parts.SkipLast(1))
        {
            place = int.TryParse(part, out var index) ? place[index]! : place[part]!;
        }

        place[parts[^1]] = JsonNode.Parse(value);
        Assert.Throws<SaveFormatException>(() => SaveCodecV2.Read(Bytes(node)));
    }

    [Fact]
    public void A_combat_save_migrates_in_the_middle_of_a_blow_with_a_backup_and_the_original_stays()
    {
        var store = SaveStore.Open(Db);
        var old = SpatialSession.Start(Bytes(Fighting()));
        old.Apply(new SelectNearest("hero"));
        old.Apply(new Engage("hero", "slash"));
        for (var i = 0; i < 400 && old.State.Fighters![0].Stage != Stage.Windup; i++)
        {
            old.Tick();
        }

        old.Tick();
        store.Save("combat", old, 0);
        var before = store.LoadSpatial("combat").Session.Result();
        var migrated = store.MigrateToAbilities("combat", "abilities", Casting());
        Assert.Contains("pre-abilities", Path.GetFileName(migrated.Backup));
        Assert.True(File.Exists(migrated.Backup));
        Assert.Equal(before, store.LoadSpatial("combat").Session.Result());

        var now = store.LoadSpatial("abilities").Session;
        Assert.Equal(("combat", "0.5.0", 0L), (now.MigratedFrom!.Slot, now.MigratedFrom.Version, now.State.Tick));
        Assert.Equal(["wound", "guard"], now.State.Combatants[0].Abilities);
        Assert.Equal((Stage.Windup, old.State.Fighters![0].Until - old.State.Tick), (now.State.Fighters![0].Stage, now.State.Fighters[0].Until));
        Assert.Equal(old.State.Combatants.Select(c => (c.Health, c.Energy, c.Experience, c.Target)), now.State.Combatants.Select(c => (c.Health, c.Energy, c.Experience, c.Target)));

        // Sem usar habilidades, as duas versões dão os mesmos golpes, danos e prêmios: o combate básico não mudou. O passo de
        // decisão depende do tick, então a comparação para no primeiro impacto.
        var (first, second) = (new List<RpgEvent>(), new List<RpgEvent>());
        for (var i = 0; i < 8; i++)
        {
            first.AddRange(old.Tick());
            second.AddRange(now.Tick());
        }

        Assert.Equal(first.OfType<Damaged>().Select(e => (e.EntityId, e.Amount)), second.OfType<Damaged>().Select(e => (e.EntityId, e.Amount)));
        Assert.NotEmpty(first.OfType<Damaged>());
        Assert.Equal(now.Result(), now.Replay());
        Assert.Equal(SaveError.Conflict, Assert.Throws<SaveException>(() => store.MigrateToAbilities("combat", "abilities", Casting())).Error);
        Assert.Throws<ContractViolation>(() => store.MigrateToAbilities("abilities", "again", Casting()));
        Assert.Throws<ContractViolation>(() => store.MigrateToAbilities("combat", "other", Casting(d => d["entities"]![1]!["attributes"]!["vitality"] = 50)));
        Assert.Equal(SaveError.Incompatible, Assert.Throws<SaveException>(() => store.Save("combat", now, 1)).Error);
    }
}
