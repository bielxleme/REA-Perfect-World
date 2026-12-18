using System.Security.Cryptography;
using System.Text;
using System.Text.Json.Nodes;
using Microsoft.Data.Sqlite;
using Rea.Contracts;
using Rea.Core.Rpg;
using Rea.Core.Spatial;
using Xunit;

namespace Rea.Persistence.Tests;

/// <summary>LOTE-045-A: saves espaciais e migração explícita, com cópia consistente e original intacto.</summary>
public sealed class SpatialSaveTests : IDisposable
{
    private sealed class Interrupted : Exception;

    private readonly string _folder = Directory.CreateTempSubdirectory("rea-spatial-").FullName;

    private string Db => Path.Combine(_folder, "saves.db");

    public void Dispose() => Directory.Delete(_folder, recursive: true);

    private static byte[] Fixture(string name) => File.ReadAllBytes(Path.Combine(AppContext.BaseDirectory, "fixtures", name));

    private static SaveError Refused(Action action) => Assert.Throws<SaveException>(action).Error;

    /// <summary>Uma sessão de grade terminada, como as que o cliente 0.2.0 grava.</summary>
    private static Session Grid(int commands)
    {
        var node = JsonNode.Parse(Fixture("battle.json"))!;
        while (node["commands"]!.AsArray().Count > commands)
        {
            node["commands"]!.AsArray().RemoveAt(commands);
        }

        return Session.Start(Encoding.UTF8.GetBytes(node.ToJsonString())).Advance();
    }

    private static SpatialSession Moving(int ticks)
    {
        var session = SpatialSession.Start(Fixture("field-idle.json"));
        session.Apply(new Steer("hero", 20));
        for (var i = 0; i < ticks; i++)
        {
            session.Tick();
        }

        return session;
    }

    private List<(string Slot, long Revision, string Hash)> Rows(string? path = null)
    {
        using var connection = new SqliteConnection(new SqliteConnectionStringBuilder { DataSource = path ?? Db, Pooling = false }.ToString());
        connection.Open();
        using var command = connection.CreateCommand();
        command.CommandText = "SELECT slot, revision, payload, sha256 FROM saves ORDER BY slot, revision";
        using var reader = command.ExecuteReader();
        var rows = new List<(string, long, string)>();
        while (reader.Read())
        {
            Assert.Equal(reader.GetString(3), Convert.ToHexStringLower(SHA256.HashData((byte[])reader[2])));
            rows.Add((reader.GetString(0), reader.GetInt64(1), reader.GetString(3)));
        }

        return rows;
    }

    [Fact]
    public void Spatial_session_is_stored_and_resumed()
    {
        var store = SaveStore.Open(Db);
        var session = Moving(17);
        Assert.Equal(1, store.Save("walk", session, 0));
        var loaded = SaveStore.Open(Db).LoadSpatial("walk");
        Assert.Equal(session.Result(), loaded.Session.Result());
        loaded.Session.Tick();
        session.Tick();
        Assert.Equal(session.Result(), loaded.Session.Result());
        Assert.Equal(SaveError.Conflict, Refused(() => store.Save("walk", session, 0)));
        Assert.Equal(2, store.Save("walk", session, 1));
    }

    [Fact]
    public void Every_grid_save_migrates_to_a_new_slot_and_stays_intact()
    {
        var store = SaveStore.Open(Db);
        for (var cut = 0; cut <= 15; cut++)
        {
            store.Save($"old-{cut}", Grid(cut));
        }

        var before = Rows();
        for (var cut = 0; cut <= 15; cut++)
        {
            var old = store.Load($"old-{cut}").Session;
            var migrated = store.Migrate($"old-{cut}", $"new-{cut}");
            Assert.Equal(1, migrated.Revision);
            var loaded = store.LoadSpatial($"new-{cut}").Session;
            Assert.Equal(("0.1.0", $"old-{cut}", 1L), (loaded.MigratedFrom!.Version, loaded.MigratedFrom.Slot, loaded.MigratedFrom.Revision));
            Assert.Equal(
                old.State.Combatants.Select(c => (c.Id, c.Health, c.Energy, c.Experience, c.Level, c.Target, c.Equipment, string.Join(',', c.Inventory))),
                loaded.State.Combatants.Select(c => (c.Id, c.Health, c.Energy, c.Experience, c.Level, c.Target, c.Equipment, string.Join(',', c.Inventory))));
        }

        // Os originais continuam iguais, no arquivo e em cada cópia.
        Assert.Equal(before, Rows().Where(r => r.Slot.StartsWith("old-", StringComparison.Ordinal)));
        var backups = Directory.GetFiles(_folder, "saves.db.pre-spatial*.bak");
        Assert.Equal(16, backups.Length);
        Assert.All(backups, b => Assert.Equal(before, Rows(b).Where(r => r.Slot.StartsWith("old-", StringComparison.Ordinal))));
        Assert.Equal(Grid(15).Result(), SaveStore.Open(backups[0]).Load("old-15").Session.Result());
    }

    [Fact]
    public void Backup_includes_what_is_only_in_the_wal()
    {
        var store = SaveStore.Open(Db);
        // Uma leitura aberta impede o checkpoint: a revisão nova fica no arquivo -wal.
        using var reader = new SqliteConnection(new SqliteConnectionStringBuilder { DataSource = Db, Pooling = false }.ToString());
        reader.Open();
        using var transaction = reader.BeginTransaction(deferred: true);
        using var command = reader.CreateCommand();
        command.Transaction = transaction;
        command.CommandText = "SELECT COUNT(*) FROM saves";
        command.ExecuteScalar();

        store.Save("old", Grid(5));
        Assert.True(new FileInfo($"{Db}-wal").Length > 0);
        var migrated = store.Migrate("old", "new");
        Assert.Equal("old", Assert.Single(Rows(migrated.Backup)).Slot);
        Assert.False(File.Exists($"{migrated.Backup}-wal"));
    }

    [Theory]
    [InlineData("convert:before-backup")]
    [InlineData("convert:backup-unnamed")]
    [InlineData("convert:after-backup")]
    [InlineData("save:after-insert")]
    [InlineData("save:before-commit")]
    public void Interrupted_migration_changes_nothing_and_can_be_repeated(string point)
    {
        SaveStore.Open(Db).Save("old", Grid(9));
        var before = Rows();
        var store = SaveStore.Open(Db, p =>
        {
            if (p == point)
            {
                throw new Interrupted();
            }
        });
        Assert.Throws<Interrupted>(() => store.Migrate("old", "new"));
        Assert.Equal(before, Rows());

        var again = SaveStore.Open(Db).Migrate("old", "new");
        Assert.Equal(1, again.Revision);
        Assert.Contains(before[0], Rows());
        Assert.Empty(Directory.GetFiles(_folder, "*.partial"));
    }

    [Fact]
    public void Migration_never_overwrites_or_mixes_formats()
    {
        var store = SaveStore.Open(Db);
        store.Save("old", Grid(3));
        store.Save("taken", Grid(4));
        var before = Rows();
        Assert.Equal(SaveError.Conflict, Refused(() => store.Migrate("old", "taken")));
        Assert.Equal(SaveError.NotFound, Refused(() => store.Migrate("none", "new")));
        Assert.Throws<ArgumentException>(() => store.Migrate("old", "old"));
        Assert.Equal(SaveError.Incompatible, Refused(() => store.Save("old", Moving(1))));
        Assert.Equal(SaveError.Incompatible, Refused(() => store.LoadSpatial("old")));
        Assert.Equal(before, Rows());
        Assert.Empty(Directory.GetFiles(_folder, "*.bak"));

        store.Migrate("old", "new");
        Assert.Equal(SaveError.Conflict, Refused(() => store.Migrate("old", "new")));
        Assert.Equal(SaveError.Incompatible, Refused(() => store.Load("new")));
        Assert.Equal(SaveError.Incompatible, Refused(() => store.Save("new", Grid(3))));
        Assert.Equal(SaveError.Incompatible, Refused(() => store.Migrate("new", "newer")));
    }

    [Fact]
    public void Save_changed_during_the_migration_is_a_conflict()
    {
        SaveStore.Open(Db).Save("old", Grid(3));
        var store = SaveStore.Open(Db, p =>
        {
            if (p == "convert:after-backup")
            {
                SaveStore.Open(Db).Save("old", Grid(4));
            }
        });
        Assert.Equal(SaveError.Conflict, Refused(() => store.Migrate("old", "new")));
        Assert.DoesNotContain(Rows(), r => r.Slot == "new");
    }

    [Fact]
    public void Pending_or_inconsistent_grid_save_is_not_migrated()
    {
        var store = SaveStore.Open(Db);
        store.Save("pending", Session.Start(Fixture("battle.json")).Advance(5));
        Assert.Throws<ContractViolation>(() => store.Migrate("pending", "new"));

        // Um estado válido, mas que os comandos gravados não produzem.
        var node = JsonNode.Parse(SaveCodec.Write(Grid(3)))!;
        node["state"]!["entities"]![0]!["health"] = 1;
        store.Save("edited", SaveCodec.Read(Encoding.UTF8.GetBytes(node.ToJsonString())));
        Assert.Equal(SaveError.Corrupted, Refused(() => store.Migrate("edited", "new")));
        Assert.DoesNotContain(Rows(), r => r.Slot == "new");
    }

    [Fact]
    public void Recovery_uses_the_newest_intact_spatial_revision()
    {
        var store = SaveStore.Open(Db);
        store.Save("walk", Moving(1));
        store.Save("walk", Moving(2));
        using (var connection = new SqliteConnection(new SqliteConnectionStringBuilder { DataSource = Db, Pooling = false }.ToString()))
        {
            connection.Open();
            using var command = connection.CreateCommand();
            command.CommandText = "UPDATE saves SET payload = zeroblob(10) WHERE revision = 2";
            command.ExecuteNonQuery();
        }

        Assert.Equal(SaveError.Corrupted, Refused(() => store.LoadSpatial("walk")));
        var recovered = store.RecoverSpatial("walk");
        Assert.Equal((1L, 1L), (recovered.Revision, recovered.Session.State.Tick));
        Assert.Equal([2L], recovered.Damaged);
    }
}
