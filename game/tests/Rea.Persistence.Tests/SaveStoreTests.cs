using System.Globalization;
using System.Numerics;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json.Nodes;
using Microsoft.Data.Sqlite;
using Rea.Contracts;
using Rea.Core.Rpg;
using Xunit;

namespace Rea.Persistence.Tests;

/// <summary>B3 (LOTE-039): continuidade byte a byte, integridade, recuperação, migração e limites.</summary>
public sealed class SaveStoreTests : IDisposable
{
    private readonly string _folder = Directory.CreateTempSubdirectory("rea-save-").FullName;

    private string Db => Path.Combine(_folder, "saves.db");

    public void Dispose() => Directory.Delete(_folder, recursive: true);

    private static byte[] Fixture(string name) => File.ReadAllBytes(Path.Combine(AppContext.BaseDirectory, "fixtures", name));

    private static Session Battle(int ticks) => Session.Start(Fixture("battle.json")).Advance(ticks);

    private static byte[] Golden => Fixture("battle.result.json");

    private static SaveError Refused(Action action) => Assert.Throws<SaveException>(action).Error;

    private SqliteConnection Connect(string? path = null)
    {
        var connection = new SqliteConnection(new SqliteConnectionStringBuilder { DataSource = path ?? Db, Pooling = false }.ToString());
        connection.Open();
        return connection;
    }

    private void Sql(string sql, params (string Name, object Value)[] values)
    {
        using var connection = Connect();
        using var command = connection.CreateCommand();
        command.CommandText = sql;
        foreach (var (name, value) in values)
        {
            command.Parameters.AddWithValue(name, value);
        }

        command.ExecuteNonQuery();
    }

    private object? Query(string sql, string? path = null)
    {
        using var connection = Connect(path);
        using var command = connection.CreateCommand();
        command.CommandText = sql;
        return command.ExecuteScalar();
    }

    /// <summary>Altera o payload e recalcula o SHA-256: simula adulteração que o hash não denuncia.</summary>
    private void Rewrite(long revision, Action<JsonNode> edit)
    {
        var node = JsonNode.Parse((byte[])Query($"SELECT payload FROM saves WHERE revision = {revision}")!)!;
        edit(node);
        var bytes = Encoding.UTF8.GetBytes(node.ToJsonString());
        Sql("UPDATE saves SET payload = $p, sha256 = $h WHERE revision = $r",
            ("$p", bytes), ("$h", Convert.ToHexStringLower(SHA256.HashData(bytes))), ("$r", revision));
    }

    [Fact]
    public void Resuming_from_every_tick_is_byte_identical()
    {
        var total = Battle(0).Scenario.Commands.Count;
        for (var cut = 0; cut <= total; cut++)
        {
            var slot = $"cut-{cut}";
            var saved = Battle(cut);
            SaveStore.Open(Db).Save(slot, saved);
            var loaded = SaveStore.Open(Db).Load(slot).Session;

            Assert.Equal(saved.State.Random, loaded.State.Random);
            Assert.Equal(saved.Events, loaded.Events);
            Assert.Equal(SaveCodec.Write(saved), SaveCodec.Write(loaded));
            Assert.Equal(Golden, loaded.Advance().Result());
        }
    }

    [Fact]
    public void Save_load_save_in_several_hops_keeps_the_same_end()
    {
        var store = SaveStore.Open(Db);
        store.Save("hop", Battle(0));
        for (var i = 0; i < 15; i++)
        {
            var loaded = store.Load("hop");
            store.Save("hop", loaded.Session.Advance(1), loaded.Revision);
        }

        Assert.Equal(Golden, store.Load("hop").Session.Result());
    }

    [Fact]
    public void Inventory_equipment_and_rules_survive()
    {
        var store = SaveStore.Open(Db);
        store.Save("a", Battle(12));
        var loaded = store.Load("a").Session;
        var hero = loaded.State.Combatants.Single(c => c.Id == "hero");

        Assert.Equal(new Equipment(null, "padded-vest", "lucky-charm"), hero.Equipment);
        Assert.Equal(["tonic", "short-blade"], hero.Inventory);
        Assert.Equal(("rea.synthetic.basic", "1.0.0"), (loaded.Rules.Formulas.Id, loaded.Rules.Formulas.Version));
    }

    [Theory]
    [InlineData("battle-huge-experience.json")]
    [InlineData("battle-int64-boundaries.json")]
    public void Numeric_limits_survive(string fixture)
    {
        var session = Session.Start(Fixture(fixture)).Advance();
        var store = SaveStore.Open(Db);
        store.Save("edge", session);
        var loaded = store.Load("edge").Session;

        Assert.Equal(session.State.Combatants.Select(c => (c.Experience, c.Level, c.Health, c.Energy)),
            loaded.State.Combatants.Select(c => (c.Experience, c.Level, c.Health, c.Energy)));
        Assert.Equal(session.Result(), loaded.Result());
    }

    [Fact]
    public void Experience_and_level_beyond_int64_are_exact()
    {
        var experience = BigInteger.Pow(10, 300) + 1;
        var digits = experience.ToString(CultureInfo.InvariantCulture);
        var text = Encoding.UTF8.GetString(Fixture("battle.json"))
            .Replace("\"experience\": \"0\"", $"\"experience\": \"{digits}\"", StringComparison.Ordinal);
        var flat = new FlatFormulas();
        var session = Session.Start(Encoding.UTF8.GetBytes(text), flat).Advance(2);
        var store = SaveStore.Open(Db);
        store.Save("big", session);
        var loaded = store.Load("big", flat).Session;

        Assert.Equal(session.State.Combatants.Select(c => (c.Experience, c.Level)), loaded.State.Combatants.Select(c => (c.Experience, c.Level)));
        Assert.All(loaded.State.Combatants, c => Assert.True(c.Level > long.MaxValue));
        Assert.Contains(digits, Encoding.UTF8.GetString(SaveCodec.Write(loaded)), StringComparison.Ordinal);
    }

    [Fact]
    public void A_refused_command_keeps_the_state_of_the_previous_tick()
    {
        var session = Session.Start(Fixture("v2-defeated-actor.json"));
        Assert.Throws<RpgViolation>(() => session.Advance());
        Assert.Equal(15, session.State.Tick);

        var store = SaveStore.Open(Db);
        store.Save("a", session);
        Assert.Equal(Golden, store.Load("a").Session.Result());
    }

    [Fact]
    public void A_stale_writer_is_refused()
    {
        var store = SaveStore.Open(Db);
        var first = store.Save("a", Battle(1));
        store.Save("a", Battle(2), first);
        Assert.Equal(SaveError.Conflict, Refused(() => store.Save("a", Battle(3), first)));
        Assert.Equal(2, store.Load("a").Session.State.Tick);
    }

    [Fact]
    public void Only_the_newest_revisions_are_kept()
    {
        var store = SaveStore.Open(Db);
        for (var tick = 1; tick <= 6; tick++)
        {
            store.Save("a", Battle(tick));
        }

        Assert.Equal((long)SaveStore.KeptRevisions, Query("SELECT COUNT(*) FROM saves"));
        Assert.Equal(6, store.Load("a").Revision);
    }

    [Theory]
    [InlineData("save:after-insert")]
    [InlineData("save:before-commit")]
    public void A_failure_during_a_write_keeps_the_previous_revision(string point)
    {
        var broken = false;
        var store = SaveStore.Open(Db, p =>
        {
            if (broken && p == point)
            {
                throw new TimeoutException("synthetic failure");
            }
        });
        store.Save("a", Battle(3));
        broken = true;

        Assert.Throws<TimeoutException>(() => store.Save("a", Battle(9)));
        var loaded = SaveStore.Open(Db).Load("a");
        Assert.Equal((1L, 3L), (loaded.Revision, loaded.Session.State.Tick));
    }

    [Fact]
    public void A_damaged_payload_is_never_replaced_silently()
    {
        var store = SaveStore.Open(Db);
        store.Save("a", Battle(3));
        store.Save("a", Battle(5));
        Sql("UPDATE saves SET payload = CAST(substr(payload, 1, 40) AS BLOB) WHERE revision = 2");

        Assert.Equal(SaveError.Corrupted, Refused(() => store.Load("a")));
        var recovered = store.Recover("a");
        Assert.Equal((1L, 3L), (recovered.Revision, recovered.Session.State.Tick));
        Assert.Equal([2L], recovered.Damaged);
        Assert.Equal(Golden, recovered.Session.Advance().Result());

        // A revisão estragada fica no arquivo como evidência, mesmo depois de novas gravações.
        for (var tick = 6; tick <= 10; tick++)
        {
            store.Save("a", Battle(tick));
        }

        Assert.Equal(1L, Query("SELECT COUNT(*) FROM saves WHERE revision = 2"));
    }

    [Fact]
    public void All_revisions_damaged_is_reported()
    {
        var store = SaveStore.Open(Db);
        store.Save("a", Battle(3));
        Sql("UPDATE saves SET sha256 = 'x'");
        Assert.Equal(SaveError.Corrupted, Refused(() => store.Recover("a")));
    }

    [Theory]
    [InlineData("health")]
    [InlineData("level")]
    [InlineData("equipment")]
    [InlineData("item")]
    [InlineData("position")]
    [InlineData("random")]
    [InlineData("tick")]
    [InlineData("event")]
    [InlineData("base")]
    [InlineData("extra")]
    [InlineData("fraction")]
    [InlineData("rules")]
    [InlineData("entity")]
    public void Consistent_hash_with_inconsistent_content_is_rejected(string what)
    {
        var store = SaveStore.Open(Db);
        store.Save("a", Battle(9));
        Rewrite(1, node =>
        {
            var state = node["state"]!;
            var hero = state["entities"]![0]!;
            switch (what)
            {
                case "health": hero["health"] = 999999; break;
                case "level": hero["level"] = "99"; break;
                case "equipment": hero["equipment"]!["weapon"] = "tonic"; break;
                case "item": hero["inventory"] = new JsonArray("ghost"); break;
                case "position": hero["x"] = 500; break;
                case "random": state["random"] = "18446744073709551616"; break;
                case "tick": state["tick"] = 16; break;
                case "event": node["events"]![0]!["type"] = "teleported"; break;
                case "base": hero["base"]!["strength"] = 50; break;
                case "extra": node["extra"] = 1; break;
                case "fraction": hero["energy"] = 1.5; break;
                case "rules": node["scenario"]!["rules"]!["formulas"] = "rea.synthetic.other"; break;
                default: state["entities"]!.AsArray().RemoveAt(1); break;
            }
        });

        Assert.Equal(SaveError.Corrupted, Refused(() => store.Load("a")));
    }

    [Theory]
    [InlineData("format")]
    [InlineData("formulas")]
    public void Newer_save_content_is_incompatible_and_not_skipped(string what)
    {
        var store = SaveStore.Open(Db);
        store.Save("a", Battle(3));
        store.Save("a", Battle(5));
        Rewrite(2, node =>
        {
            if (what == "format")
            {
                node["version"] = "9.0.0";
            }
            else
            {
                node["formulas"]!["version"] = "9.0.0";
            }
        });

        Assert.Equal(SaveError.Incompatible, Refused(() => store.Load("a")));
        Assert.Equal(SaveError.Incompatible, Refused(() => store.Recover("a")));
    }

    [Fact]
    public void A_newer_schema_is_refused_without_touching_the_file()
    {
        SaveStore.Open(Db).Save("a", Battle(3));
        Sql("PRAGMA user_version = 3");
        var before = File.ReadAllBytes(Db);

        Assert.Equal(SaveError.Incompatible, Refused(() => SaveStore.Open(Db)));
        Assert.Equal(before, File.ReadAllBytes(Db));
    }

    [Fact]
    public void Another_programs_database_is_not_touched()
    {
        Sql("CREATE TABLE other(x)");
        var before = File.ReadAllBytes(Db);
        Assert.Equal(SaveError.NotASaveFile, Refused(() => SaveStore.Open(Db)));
        Assert.Equal(before, File.ReadAllBytes(Db));
    }

    [Fact]
    public void A_file_that_is_not_a_database_is_not_touched()
    {
        var garbage = Enumerable.Range(0, 4096).Select(i => (byte)(i % 251)).ToArray();
        File.WriteAllBytes(Db, garbage);
        Assert.Equal(SaveError.NotASaveFile, Refused(() => SaveStore.Open(Db)));
        Assert.Equal(garbage, File.ReadAllBytes(Db));
    }

    [Fact]
    public void A_truncated_database_is_refused()
    {
        var store = SaveStore.Open(Db);
        store.Save("a", Battle(15));
        store.Save("b", Battle(15));
        using (var file = File.Open(Db, FileMode.Open))
        {
            file.SetLength(file.Length / 2);
        }

        Assert.Contains(Refused(() => SaveStore.Open(Db).Load("a")), new[] { SaveError.Corrupted, SaveError.NotASaveFile });
    }

    [Fact]
    public void Missing_slot_and_bad_slot_names()
    {
        var store = SaveStore.Open(Db);
        Assert.Equal(SaveError.NotFound, Refused(() => store.Load("none")));
        Assert.Equal(SaveError.NotFound, Refused(() => store.Recover("none")));
        Assert.Throws<ArgumentException>(() => store.Load("../x"));
        Assert.Throws<ArgumentException>(() => store.Save("a'; DROP TABLE saves;--", Battle(1)));
    }

    private void CreateVersion1()
    {
        var payload = SaveCodec.Write(Battle(4));
        Sql("CREATE TABLE saves(slot TEXT PRIMARY KEY, payload BLOB NOT NULL, sha256 TEXT NOT NULL) STRICT");
        Sql($"PRAGMA application_id = {SaveStore.ApplicationId}");
        Sql("PRAGMA user_version = 1");
        Sql("INSERT INTO saves VALUES('a', $p, $h)", ("$p", payload), ("$h", Convert.ToHexStringLower(SHA256.HashData(payload))));
    }

    [Fact]
    public void Migration_keeps_the_data_and_a_backup_of_the_old_schema()
    {
        CreateVersion1();
        var store = SaveStore.Open(Db);

        Assert.Equal((long)SaveStore.SchemaVersion, Query("PRAGMA user_version"));
        Assert.Equal(1L, Query("PRAGMA user_version", Db + ".v1.bak"));
        Assert.Equal(1L, Query("SELECT COUNT(*) FROM saves", Db + ".v1.bak"));
        var loaded = store.Load("a");
        Assert.Equal((1L, 4L), (loaded.Revision, loaded.Session.State.Tick));
        Assert.Equal(Golden, loaded.Session.Advance().Result());
    }

    [Theory]
    [InlineData("migrate:after-copy")]
    [InlineData("migrate:before-commit")]
    public void An_interrupted_migration_rolls_back_and_can_be_retried(string point)
    {
        CreateVersion1();
        Assert.Throws<TimeoutException>(() => SaveStore.Open(Db, p =>
        {
            if (p == point)
            {
                throw new TimeoutException("synthetic failure");
            }
        }));

        Assert.Equal(1L, Query("PRAGMA user_version"));
        Assert.Equal(1L, Query("SELECT COUNT(*) FROM sqlite_schema WHERE type = 'table'"));
        Assert.Equal(4L, SaveStore.Open(Db).Load("a").Session.State.Tick);
        Assert.True(File.Exists(Db + ".v1.2.bak"), "the first backup must not be overwritten");
    }

    [Fact]
    public void The_bundled_sqlite_has_the_wal_reset_fix()
    {
        // Proteção contra rebaixamento da dependência (bug corrigido no SQLite 3.51.3).
        var version = Version.Parse((string)Query("SELECT sqlite_version()", Path.Combine(_folder, "v.db"))!);
        Assert.True(version >= new Version(3, 51, 3), version.ToString());
    }

    [Fact]
    public void Core_and_contracts_do_not_know_the_persistence_layer()
    {
        foreach (var assembly in new[] { typeof(Battle).Assembly, typeof(SaveCodec).Assembly })
        {
            Assert.DoesNotContain(assembly.GetReferencedAssemblies(),
                a => a.Name!.Contains("Sqlite", StringComparison.OrdinalIgnoreCase) || a.Name!.Contains("Persistence", StringComparison.Ordinal));
        }
    }

    private sealed class FlatFormulas : IFormulaSet
    {
        public string Id => "rea.synthetic.basic";

        public string Version => "1.0.0";

        public int RollRange => 1;

        public BigInteger ExperienceForLevel(BigInteger level) => level - 1;

        public BigInteger LevelFor(BigInteger experience) => experience + 1;

        public BigInteger MaxHealth(BigInteger level, Attributes attributes) => 1000;

        public BigInteger MaxEnergy(BigInteger level, Attributes attributes) => 100;

        public BigInteger Attack(BigInteger level, Attributes attributes, long weaponAttack) => 1;

        public BigInteger Defense(BigInteger level, Attributes attributes, long armorDefense) => 0;

        public BigInteger Damage(BigInteger attack, BigInteger defense, long power, int roll) => 1;

        public BigInteger Heal(BigInteger level, Attributes attributes, long power) => 1;

        public BigInteger Reward(BigInteger baseReward, BigInteger victimLevel, BigInteger killerLevel) => baseReward;
    }
}
