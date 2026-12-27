using System.Security.Cryptography;
using System.Text;
using System.Text.Json.Nodes;
using Microsoft.Data.Sqlite;
using Rea.Contracts;
using Rea.Core.Rpg;
using Rea.Core.Spatial;
using Xunit;

namespace Rea.Persistence.Tests;

/// <summary>
/// LOTE055-B-R3: saves 0.15.0 gravados pelo ClientHost publicado do LOTE055-A (be95d5b), em que um ataque sem saída da beira desistia.
/// A procedência e a receita estão em <c>fixtures/saves/README.md</c>; os SHA-256 daqui são os dos documentos que ele gravou.
/// </summary>
public sealed class EarlierSaveTests : IDisposable
{
    private const string GaveUp = "a1e27d7700cd558630cb94c08ff4eb63f85194049d7d405534eacdf383231831";
    private const string LaterCommand = "6419ec5d52940a08d3bf90840b17f0b9db6f01762a17b00f5286476718997938";

    private readonly string _folder = Directory.CreateTempSubdirectory("rea-earlier-").FullName;

    private string Db => Path.Combine(_folder, "saves.db");

    public void Dispose() => Directory.Delete(_folder, recursive: true);

    private static byte[] Published() => File.ReadAllBytes(Path.Combine(AppContext.BaseDirectory, "fixtures", "lot055a-attack-gave-up.json"));

    private static string Hash(byte[] bytes) => Convert.ToHexStringLower(SHA256.HashData(bytes));

    private static byte[] Edited(byte[] save, Action<JsonNode> edit)
    {
        var document = JsonNode.Parse(save)!;
        edit(document);
        return Encoding.UTF8.GetBytes(document.ToJsonString());
    }

    private static JsonNode Hero(JsonNode document, string part) =>
        document[part]!["entities"]!.AsArray().First(e => (string)e!["id"]! == "hero")!;

    /// <summary>O mesmo começo com um salto no tick 1: no chão da beira ele valia; hoje o herói já está caindo dela.</summary>
    private static byte[] PublishedWithLaterCommand() => Edited(Published(), d =>
    {
        d["commands"]!.AsArray().Add(new JsonObject { ["tick"] = 1, ["type"] = "jump", ["entity"] = "hero" });
        var hero = Hero(d, "state");
        (hero["z"], hero["vz"], hero["grounded"]) = (1_386_992, 24_776, false);
    });

    private static byte[] Case(string hash)
    {
        var bytes = hash == GaveUp ? Published() : PublishedWithLaterCommand();
        Assert.Equal(hash, Hash(bytes)); // o documento é, byte a byte, o que o publicado gravou
        return bytes;
    }

    private void Insert(string slot, long revision, byte[] payload, string? hash = null)
    {
        using var connection = new SqliteConnection(new SqliteConnectionStringBuilder { DataSource = Db, Pooling = false }.ToString());
        connection.Open();
        using var command = connection.CreateCommand();
        command.CommandText = "INSERT INTO saves(slot, revision, payload, sha256) VALUES($s, $r, $p, $h)";
        command.Parameters.AddWithValue("$s", slot);
        command.Parameters.AddWithValue("$r", revision);
        command.Parameters.AddWithValue("$p", payload);
        command.Parameters.AddWithValue("$h", hash ?? Hash(payload));
        command.ExecuteNonQuery();
    }

    private static void Ticks(SpatialSession s, int ticks)
    {
        for (var tick = 0; tick < ticks; tick++)
        {
            s.Tick();
        }
    }

    [Theory]
    [InlineData(GaveUp)] // o estado diverge
    [InlineData(LaterCommand)] // hoje um comando é recusado no meio
    public void A_published_save_loads_with_its_state_and_goes_on_by_todays_rules(string hash)
    {
        var published = Case(hash);
        var store = SaveStore.Open(Db);
        Insert("old", 1, published);
        var file = Hash(File.ReadAllBytes(Db));
        var s = store.LoadSpatial("old").Session;
        Assert.Equal(file, Hash(File.ReadAllBytes(Db))); // carregar não grava

        var loaded = JsonNode.Parse(SaveCodecV2.Write(s))!;
        var saved = JsonNode.Parse(published)!;
        Assert.True(JsonNode.DeepEquals(saved["state"], loaded["state"]));
        Assert.True(JsonNode.DeepEquals(saved["state"], loaded["origin"]));
        Assert.Equal((1, 0, 0), (s.Segment, s.Commands.Count, s.Events.Count));
        Assert.Equal((string)saved["version"]!, (string)loaded["version"]!);
        Assert.Equal(saved.AsObject().Select(p => p.Key), loaded.AsObject().Select(p => p.Key)); // nada novo no formato

        Ticks(s, 40);
        s.Apply(new Engage("hero", "slash"));
        Ticks(s, 90);
        Assert.Contains(s.Events.OfType<Damaged>(), d => d.TargetId == "slime-a"); // agora sai da beira
        Assert.Equal(s.Result(), s.Replay());

        store.Save("new", s, 0);
        var again = store.LoadSpatial("new").Session;
        Assert.Equal((s.Segment, s.Commands.Count), (again.Segment, again.Commands.Count)); // pelas regras de hoje, sem abrir outro
        Assert.Equal(s.Result(), again.Result());
        Assert.True(JsonNode.DeepEquals(saved["state"], JsonNode.Parse(SaveCodecV2.Write(store.LoadSpatial("old").Session))!["state"]));
    }

    [Fact]
    public void Recover_takes_the_published_save_and_not_an_older_revision()
    {
        var published = Case(GaveUp);
        var store = SaveStore.Open(Db);
        var before = SpatialSession.Start(Encoding.UTF8.GetBytes(JsonNode.Parse(published)!["scenario"]!.ToJsonString()));
        store.Save("a", before, 0);
        Insert("a", 2, published);
        var recovered = store.RecoverSpatial("a");
        Assert.Equal((2L, 9L), (recovered.Revision, recovered.Session.State.Tick));
        Assert.Empty(recovered.Damaged);

        // Estragada de verdade, a mais nova continua pulada, e só no pedido explícito.
        Insert("a", 3, published, new string('0', 64));
        Insert("a", 4, Edited(published, d => Hero(d, "state")["health"] = 1));
        Assert.Equal(SaveError.Corrupted, Assert.Throws<SaveException>(() => store.LoadSpatial("a")).Error);
        recovered = store.RecoverSpatial("a");
        Assert.Equal(2L, recovered.Revision);
        Assert.Equal([4L, 3L], recovered.Damaged);
    }

    [Fact]
    public void A_tampered_published_save_is_still_refused()
    {
        foreach (var published in new[] { Case(GaveUp), Case(LaterCommand) })
        {
            Assert.Equal(1, SaveCodecV2.Read(Edited(published, _ => { })).Segment); // reescrito sem mudar nada, continua valendo
            foreach (var (name, edit) in new (string, Action<JsonNode>)[]
            {
                ("state", d => Hero(d, "state")["x"] = 1_000_001),
                ("health", d => Hero(d, "state")["health"] = 1249),
                ("random", d => d["state"]!["random"] = "20261218"),
                ("command", d => d["commands"]!.AsArray().RemoveAt(1)),
                ("other command", d => d["commands"]![1]!["attack"] = "shot"),
                ("order", d => d["commands"]!.AsArray().Add(new JsonObject { ["tick"] = 9, ["type"] = "stop", ["entity"] = "hero" })),
                ("event", d => d["events"]!.AsArray().RemoveAt(1)),
                ("reason", d => d["events"]![1]!["reason"] = "defeated"),
                ("origin", d => Hero(d, "origin")["x"] = 1_000_001),
                ("scenario", d => Hero(d, "scenario")["x"] = 1_000_001),
                ("segment", d => d["segment"] = 1),
                ("version", d => d["version"] = "0.14.0"),
                ("extra", d => d["withoutRecovery"] = true),
            })
            {
                var error = Record.Exception(() => SaveCodecV2.Read(Edited(published, edit)));
                if (name == "segment")
                {
                    Assert.Null(error); // como sempre: outro número de segmento é um documento coerente
                    continue;
                }

                Assert.True(error is SaveFormatException { Incompatible: false }, name);
            }

            var spaced = Encoding.UTF8.GetBytes(Encoding.UTF8.GetString(published) + "\n");
            Assert.Throws<SaveFormatException>(() => SaveCodecV2.Read(spaced)); // igualdade byte a byte
        }
    }

    /// <summary>Sem viagem (0.14.0) nunca houve saída da beira: vale a reprodução de sempre, no mesmo segmento, e não há segunda.</summary>
    [Fact]
    public void An_older_version_has_a_single_replay()
    {
        var scenario = JsonNode.Parse(Case(GaveUp))!["scenario"]!.AsObject();
        scenario["version"] = "0.15.0";
        scenario.Remove("travel");
        var s = SpatialSession.Start(Encoding.UTF8.GetBytes(scenario.ToJsonString()));
        s.Apply(new SelectTarget("hero", "slime-a"));
        s.Apply(new Engage("hero", "slash"));
        Ticks(s, 9);
        var save = SaveCodecV2.Write(s);
        Assert.Contains("\"version\":\"0.14.0\"", Encoding.UTF8.GetString(save));
        Assert.Equal("unreachable", Assert.Single(s.Events.OfType<Disengaged>()).Reason);
        var loaded = SaveCodecV2.Read(save);
        Assert.Equal((0, 2), (loaded.Segment, loaded.Commands.Count));
        Assert.Throws<SaveFormatException>(() => SaveCodecV2.Read(Edited(save, d => Hero(d, "state")["x"] = 1_000_001)));
    }
}
