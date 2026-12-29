using System.Globalization;
using System.Security.Cryptography;
using Microsoft.Data.Sqlite;
using Rea.Contracts;
using Rea.Core.Rpg;

namespace Rea.Persistence;

public enum SaveError
{
    NotFound,
    /// <summary>O arquivo é um SQLite de outro programa, ou nem é SQLite: nada é escrito nele.</summary>
    NotASaveFile,
    /// <summary>Esquema, formato de save ou fórmulas mais novos ou desconhecidos: nada é escrito.</summary>
    Incompatible,
    Corrupted,
    /// <summary>A revisão gravada não é a que o chamador leu: nada é sobrescrito em silêncio.</summary>
    Conflict,
    Busy,
    Io,
}

public sealed class SaveException(SaveError error, string detail, Exception? inner = null) : Exception($"{error}: {detail}", inner)
{
    public SaveError Error { get; } = error;
}

public sealed record Loaded(Session Session, long Revision);

/// <summary>Resultado da recuperação explícita: a revisão usada e as revisões estragadas que ficaram para trás.</summary>
public sealed record Recovered(Session Session, long Revision, IReadOnlyList<long> Damaged);

/// <summary>Sessão espacial (<c>rea.save 0.2.0</c>) lida de um slot; <see cref="Damaged"/> só vem da recuperação.</summary>
public sealed record SpatialLoaded(SpatialSession Session, long Revision, IReadOnlyList<long> Damaged);

/// <summary>Migração concluída: o slot novo, a cópia do arquivo feita antes e a sessão convertida.</summary>
public sealed record Migrated(SpatialSession Session, long Revision, string Backup);

/// <summary>
/// Saves em SQLite (WAL, <c>synchronous=FULL</c>). O Game Core não conhece esta camada. Cada gravação é
/// uma transação que acrescenta uma revisão com SHA-256; as últimas <see cref="KeptRevisions"/> revisões
/// íntegras são mantidas e revisões estragadas nunca são apagadas (evidência).
/// </summary>
public sealed class SaveStore
{
    public const int SchemaVersion = 2;
    public const int KeptRevisions = 3;
    public const int ApplicationId = 0x52454153; // "REAS"

    private readonly string _path;
    private readonly Action<string> _checkpoint;

    private SaveStore(string path, Action<string> checkpoint) => (_path, _checkpoint) = (path, checkpoint);

    /// <summary>
    /// Abre ou cria o arquivo, confere identidade e integridade e migra esquemas antigos.
    /// <paramref name="checkpoint"/> é chamado em pontos nomeados, para testes de interrupção.
    /// </summary>
    public static SaveStore Open(string path, Action<string>? checkpoint = null)
    {
        ArgumentException.ThrowIfNullOrWhiteSpace(path);
        var store = new SaveStore(Path.GetFullPath(path), checkpoint ?? (_ => { }));
        Guard(() => store.Prepare());
        return store;
    }

    public long Save(string slot, Session session, long? expectedRevision = null)
    {
        CheckSlot(slot);
        ArgumentNullException.ThrowIfNull(session);
        var payload = SaveCodec.Write(session);
        // O que vai para o disco precisa poder ser lido de volta.
        Parse(payload, session.Rules.Formulas);
        return Insert(slot, payload, expectedRevision, (connection, transaction) => RefuseOtherFormat(connection, transaction, slot, spatial: false));
    }

    /// <summary>
    /// Grava uma sessão espacial. Um slot guarda um só formato: gravar um sobre o outro é recusado, porque a
    /// retenção apagaria o original aos poucos.
    /// </summary>
    public long Save(string slot, SpatialSession session, long? expectedRevision = null)
    {
        CheckSlot(slot);
        ArgumentNullException.ThrowIfNull(session);
        var payload = SaveCodecV2.Write(session);
        ParseSpatial(payload, session.Rules.Combat.Formulas);
        return Insert(slot, payload, expectedRevision, (connection, transaction) => RefuseOtherFormat(connection, transaction, slot, spatial: true, payload));
    }

    public SpatialLoaded LoadSpatial(string slot, IFormulaSet? formulas = null)
    {
        CheckSlot(slot);
        var (revision, payload, hash) = Rows(slot, 1) is [var row] ? row : throw new SaveException(SaveError.NotFound, slot);
        Verify(revision, payload, hash);
        return new SpatialLoaded(ParseSpatial(payload, formulas), revision, []);
    }

    /// <summary>A mesma recuperação explícita de <see cref="Recover"/>, para sessões espaciais.</summary>
    public SpatialLoaded RecoverSpatial(string slot, IFormulaSet? formulas = null)
    {
        CheckSlot(slot);
        var (session, revision, damaged) = Recover(slot, payload => ParseSpatial(payload, formulas));
        return new SpatialLoaded(session, revision, damaged);
    }

    /// <summary>
    /// Migração explícita de um save 0.1.0 (grade) para um slot novo, em espaço contínuo. Ordem: o original é validado
    /// e reproduzido pelas regras antigas; o arquivo é copiado e a cópia, conferida; uma só transação grava o slot
    /// novo. O original não é tocado, e uma interrupção em qualquer ponto deixa o arquivo como estava.
    /// </summary>
    public Migrated Migrate(string slot, string target, IFormulaSet? formulas = null) =>
        Migrate(slot, target, formulas, "pre-spatial",
            (payload, source) => SpatialMigration.Convert(SaveCodec.Read(payload, formulas), source, formulas), SaveCodec.Version);

    /// <summary>
    /// LOTE-045-B: migração explícita de um save 0.2.0 (espaço plano) para um slot novo no mundo com terreno e física
    /// (<paramref name="target"/> é o cenário 0.4.0). Mesmas garantias da migração da grade; o backup se chama <c>pre-terrain</c>.
    /// </summary>
    public Migrated MigrateToTerrain(string slot, string newSlot, ReadOnlyMemory<byte> target, IFormulaSet? formulas = null) =>
        Migrate(slot, newSlot, formulas, "pre-terrain",
            (payload, source) => SpatialMigration.ToTerrain(SaveCodecV2.Read(payload, formulas), target, source, formulas), SaveCodecV2.Version);

    /// <summary>
    /// LOTE-046-C: migração explícita de um save 0.3.0 (terreno) para um slot novo no cenário com comportamento
    /// (<paramref name="target"/> é o 0.5.0). Mesmas garantias das anteriores; o backup se chama <c>pre-behavior</c>.
    /// </summary>
    public Migrated MigrateToBehaviour(string slot, string newSlot, ReadOnlyMemory<byte> target, IFormulaSet? formulas = null) =>
        Migrate(slot, newSlot, formulas, "pre-behavior",
            (payload, source) => SpatialMigration.ToBehaviour(SaveCodecV2.Read(payload, formulas), target, source, formulas), SaveCodecV2.VersionPhysics);

    /// <summary>
    /// LOTE-047-A: migração explícita de um save 0.4.0 (comportamento) para o mesmo cenário com ciclo de ataque
    /// (<paramref name="target"/> é o 0.6.0). Mesmas garantias das anteriores; o backup se chama <c>pre-combat</c>.
    /// </summary>
    public Migrated MigrateToCombat(string slot, string newSlot, ReadOnlyMemory<byte> target, IFormulaSet? formulas = null) =>
        Migrate(slot, newSlot, formulas, "pre-combat",
            (payload, source) => SpatialMigration.ToCombat(SaveCodecV2.Read(payload, formulas), target, source, formulas), SaveCodecV2.VersionBehaviour);

    /// <summary>
    /// Leva um save com ciclo de ataque (0.5.0, LOTE-047-A) para outro slot, no mesmo cenário com habilidades
    /// (<paramref name="target"/>, 0.7.0), com backup antes; o original não é alterado.
    /// </summary>
    public Migrated MigrateToAbilities(string slot, string newSlot, ReadOnlyMemory<byte> target, IFormulaSet? formulas = null) =>
        Migrate(slot, newSlot, formulas, "pre-abilities",
            (payload, source) => SpatialMigration.ToAbilities(SaveCodecV2.Read(payload, formulas), target, source, formulas), SaveCodecV2.VersionCombat);

    /// <summary>
    /// LOTE-048-A: leva um save com habilidades (0.6.0) para outro slot, no mesmo cenário com itens por instância
    /// (<paramref name="target"/>, 0.8.0), com backup <c>pre-items</c> antes; o original não é alterado e nenhum item se perde.
    /// </summary>
    public Migrated MigrateToItems(string slot, string newSlot, ReadOnlyMemory<byte> target, IFormulaSet? formulas = null) =>
        Migrate(slot, newSlot, formulas, "pre-items",
            (payload, source) => SpatialMigration.ToItems(SaveCodecV2.Read(payload, formulas), target, source, formulas), SaveCodecV2.VersionAbilities);

    /// <summary>LOTE-048-B: converte um save com itens em outro slot, com as recompensas; a origem fica e há backup.</summary>
    public Migrated MigrateToLoot(string slot, string newSlot, ReadOnlyMemory<byte> target, IFormulaSet? formulas = null) =>
        Migrate(slot, newSlot, formulas, "pre-loot",
            (payload, source) => SpatialMigration.ToLoot(SaveCodecV2.Read(payload, formulas), target, source, formulas), SaveCodecV2.VersionItems);

    /// <summary>
    /// LOTE-048-B-R1: leva um save com recompensas (0.8.0) ou com itens (0.7.0) para outro slot, no cenário 0.10.0, com backup
    /// <c>pre-drops</c> antes; o original não é alterado e nada do que há no chão ou no inventário se perde.
    /// </summary>
    public Migrated MigrateToDrops(string slot, string newSlot, ReadOnlyMemory<byte> target, IFormulaSet? formulas = null) =>
        Migrate(slot, newSlot, formulas, "pre-drops",
            (payload, source) => SpatialMigration.ToDrops(SaveCodecV2.Read(payload, formulas), target, source, formulas), null);

    /// <summary>
    /// LOTE-048-B-R2: converte um save com itens, recompensas ou drops em outro slot, com o chão persistente; o que está no
    /// chão vai com identidade e lugar, a origem fica e há backup.
    /// </summary>
    public Migrated MigrateToWorld(string slot, string newSlot, ReadOnlyMemory<byte> target, IFormulaSet? formulas = null) =>
        Migrate(slot, newSlot, formulas, "pre-world",
            (payload, source) => SpatialMigration.ToWorld(SaveCodecV2.Read(payload, formulas), target, source, formulas), null);

    /// <summary>
    /// LOTE-049-A: converte um save do mundo persistente (0.10.0) em outro slot, com NPCs, diálogos e missões (cenário 0.12.0); tudo
    /// segue igual, cada personagem começa com o diário vazio, a origem fica e há backup.
    /// </summary>
    public Migrated MigrateToQuests(string slot, string newSlot, ReadOnlyMemory<byte> target, IFormulaSet? formulas = null) =>
        Migrate(slot, newSlot, formulas, "pre-quests",
            (payload, source) => SpatialMigration.ToQuests(SaveCodecV2.Read(payload, formulas), target, source, formulas), null);

    /// <summary>
    /// LOTE-050-A: converte um save com missões (0.11.0) em outro slot, com regeneração e pontos seguros (cenário 0.13.0); vida, energia,
    /// recargas, diário, itens e Ouro seguem iguais, a origem fica e há backup.
    /// </summary>
    public Migrated MigrateToVitality(string slot, string newSlot, ReadOnlyMemory<byte> target, IFormulaSet? formulas = null) =>
        Migrate(slot, newSlot, formulas, "pre-vitality",
            (payload, source) => SpatialMigration.ToVitality(SaveCodecV2.Read(payload, formulas), target, source, formulas), null);

    /// <summary>
    /// LOTE052: converte um save com vitalidade (0.12.0) em outro slot, com instrutores (cenário 0.14.0); tudo segue igual, inclusive as
    /// habilidades já aprendidas, a origem fica e há backup.
    /// </summary>
    public Migrated MigrateToTrainer(string slot, string newSlot, ReadOnlyMemory<byte> target, IFormulaSet? formulas = null) =>
        Migrate(slot, newSlot, formulas, "pre-trainer",
            (payload, source) => SpatialMigration.ToTrainer(SaveCodecV2.Read(payload, formulas), target, source, formulas), null);

    /// <summary>
    /// LOTE053: converte um save com instrutores (0.13.0) ou com vitalidade (0.12.0) em outro slot, com mercadores (cenário 0.15.0); tudo
    /// segue igual, a origem fica e há backup.
    /// </summary>
    public Migrated MigrateToMerchant(string slot, string newSlot, ReadOnlyMemory<byte> target, IFormulaSet? formulas = null) =>
        Migrate(slot, newSlot, formulas, "pre-merchant",
            (payload, source) => SpatialMigration.ToMerchant(SaveCodecV2.Read(payload, formulas), target, source, formulas), null);

    /// <summary>
    /// LOTE055-A: converte um save com mercadores (0.14.0) em outro slot, com a viagem até um ponto (cenário 0.16.0); tudo segue
    /// igual, a origem fica e há backup.
    /// </summary>
    public Migrated MigrateToTravel(string slot, string newSlot, ReadOnlyMemory<byte> target, IFormulaSet? formulas = null) =>
        Migrate(slot, newSlot, formulas, "pre-travel",
            (payload, source) => SpatialMigration.ToTravel(SaveCodecV2.Read(payload, formulas), target, source, formulas), null);

    /// <summary>
    /// LOTE058-A: converte um save com viagem (0.15.0, inclusive o histórico do LOTE055-A) ou com mercadores (0.14.0) em outro
    /// slot, com a viagem de longa distância (cenário 0.17.0). Viagem em andamento sai suspensa; a origem fica e há backup.
    /// </summary>
    public Migrated MigrateToLongTravel(string slot, string newSlot, ReadOnlyMemory<byte> target, IFormulaSet? formulas = null) =>
        Migrate(slot, newSlot, formulas, "pre-long-travel",
            (payload, source) => SpatialMigration.ToLongTravel(SaveCodecV2.Read(payload, formulas), target, source, formulas), null);

    /// <summary>
    /// LOTE060-A: converte um save com a viagem de longa distância (0.16.0) em outro slot, com a fabricação (cenário 0.18.0); tudo
    /// segue igual, a contagem de fabricações começa em zero, a viagem em andamento sai suspensa, a origem fica e há backup.
    /// </summary>
    public Migrated MigrateToCrafting(string slot, string newSlot, ReadOnlyMemory<byte> target, IFormulaSet? formulas = null) =>
        Migrate(slot, newSlot, formulas, "pre-crafting",
            (payload, source) => SpatialMigration.ToCrafting(SaveCodecV2.Read(payload, formulas), target, source, formulas), null);

    /// <param name="sourceVersion">Nulo quando há mais de uma origem: vale a versão que o próprio save declara.</param>
    private Migrated Migrate(string slot, string target, IFormulaSet? formulas, string label,
        Func<byte[], MigrationSource, SpatialSession> convert, string? sourceVersion)
    {
        CheckSlot(slot);
        CheckSlot(target);
        if (slot == target)
        {
            throw new ArgumentException("the migrated save needs another slot", nameof(target));
        }

        var (revision, payload, hash) = Rows(slot, 1) is [var row] ? row : throw new SaveException(SaveError.NotFound, slot);
        Verify(revision, payload, hash);
        SpatialSession session;
        try
        {
            session = convert(payload, new MigrationSource(sourceVersion ?? SaveCodecV2.Declared(payload) ?? SaveCodecV2.VersionItems, slot, revision, hash));
        }
        catch (SaveFormatException error)
        {
            throw Refusal(error);
        }

        var converted = SaveCodecV2.Write(session);
        ParseSpatial(converted, formulas);
        if (Rows(target, 1).Count != 0)
        {
            throw new SaveException(SaveError.Conflict, $"slot {target} already exists");
        }

        _checkpoint("convert:before-backup");
        var backup = Guard(() =>
        {
            using var connection = Connect(SqliteOpenMode.ReadWrite);
            return Backup(connection, label, slot, revision, hash);
        });
        _checkpoint("convert:after-backup");
        // Zero revisões no destino, conferidas de novo sob o bloqueio de escrita.
        var written = Insert(target, converted, 0, (connection, transaction) =>
        {
            if (Read(connection, transaction, slot, 1) is not [var now] || now.Revision != revision || now.Hash != hash)
            {
                throw new SaveException(SaveError.Conflict, $"slot {slot} changed during the migration");
            }
        });
        return new Migrated(session, written, backup);
    }

    private long Insert(string slot, byte[] payload, long? expectedRevision, Action<SqliteConnection, SqliteTransaction> check)
    {
        return Guard(() =>
        {
            using var connection = Connect(SqliteOpenMode.ReadWrite);
            using var transaction = connection.BeginTransaction(deferred: false);
            var latest = Scalar(connection, transaction, "SELECT IFNULL(MAX(revision), 0) FROM saves WHERE slot = $slot", ("$slot", slot));
            if (expectedRevision is { } expected && expected != latest)
            {
                throw new SaveException(SaveError.Conflict, $"slot {slot} is at revision {latest}, expected {expected}");
            }

            check(connection, transaction);
            var revision = checked(latest + 1);
            Execute(connection, transaction, "INSERT INTO saves(slot, revision, payload, sha256) VALUES($slot, $revision, $payload, $hash)",
                ("$slot", slot), ("$revision", revision), ("$payload", payload), ("$hash", Hash(payload)));
            _checkpoint("save:after-insert");
            Prune(connection, transaction, slot);
            _checkpoint("save:before-commit");
            transaction.Commit();
            _checkpoint("save:after-commit");
            return revision;
        });
    }

    /// <summary>Carrega a última revisão. Se ela estiver estragada, recusa; nunca troca por outra em silêncio.</summary>
    public Loaded Load(string slot, IFormulaSet? formulas = null)
    {
        CheckSlot(slot);
        var (revision, payload, hash) = Rows(slot, 1) is [var row] ? row : throw new SaveException(SaveError.NotFound, slot);
        Verify(revision, payload, hash);
        return new Loaded(Parse(payload, formulas), revision);
    }

    /// <summary>
    /// Pedido explícito de recuperação: a revisão íntegra mais nova. Versão incompatível não é pulada,
    /// porque voltar para uma revisão antiga descartaria um save legítimo de um programa mais novo.
    /// </summary>
    public Recovered Recover(string slot, IFormulaSet? formulas = null)
    {
        CheckSlot(slot);
        var (session, revision, damaged) = Recover(slot, payload => Parse(payload, formulas));
        return new Recovered(session, revision, damaged);
    }

    private (T Session, long Revision, List<long> Damaged) Recover<T>(string slot, Func<byte[], T> parse)
    {
        var damaged = new List<long>();
        var rows = Rows(slot, int.MaxValue);
        foreach (var (revision, payload, hash) in rows)
        {
            try
            {
                Verify(revision, payload, hash);
                return (parse(payload), revision, damaged);
            }
            catch (SaveException error) when (error.Error == SaveError.Corrupted)
            {
                damaged.Add(revision);
            }
        }

        throw rows.Count == 0
            ? new SaveException(SaveError.NotFound, slot)
            : new SaveException(SaveError.Corrupted, $"slot {slot} has no intact revision");
    }

    private void Prepare()
    {
        var exists = File.Exists(_path) && new FileInfo(_path).Length > 0;
        var version = 0L;
        if (exists)
        {
            // Primeiro contato somente leitura: um arquivo alheio ou mais novo não é modificado.
            using var probe = Connect(SqliteOpenMode.ReadOnly);
            var application = Scalar(probe, null, "PRAGMA application_id");
            version = Scalar(probe, null, "PRAGMA user_version");
            var tables = Scalar(probe, null, "SELECT COUNT(*) FROM sqlite_schema");
            var empty = application == 0 && version == 0 && tables == 0;
            if (!empty && application != ApplicationId)
            {
                throw new SaveException(SaveError.NotASaveFile, "application_id is not REA");
            }

            if (version > SchemaVersion)
            {
                throw new SaveException(SaveError.Incompatible, $"schema {version} is newer than {SchemaVersion}");
            }

            if (!empty && version < 1)
            {
                throw new SaveException(SaveError.Corrupted, "schema version is missing");
            }

            CheckIntegrity(probe);
        }
        else
        {
            Directory.CreateDirectory(Path.GetDirectoryName(_path)!);
        }

        using var connection = Connect(SqliteOpenMode.ReadWriteCreate);
        if (Text(connection, "PRAGMA journal_mode=WAL") != "wal")
        {
            throw new SaveException(SaveError.Io, "WAL mode is not available");
        }

        if (version == 1)
        {
            Backup(connection);
        }

        using var transaction = connection.BeginTransaction(deferred: false);
        // Releitura sob o bloqueio de escrita: outro processo pode ter criado ou migrado nesse intervalo.
        version = Scalar(connection, transaction, "PRAGMA user_version");
        if (version > SchemaVersion)
        {
            throw new SaveException(SaveError.Incompatible, $"schema {version} is newer than {SchemaVersion}");
        }

        if (version == SchemaVersion)
        {
            return;
        }

        if (version == 0)
        {
            Execute(connection, transaction, Table("saves"));
            Execute(connection, transaction, $"PRAGMA application_id = {ApplicationId}");
        }
        else
        {
            MigrateFrom1(connection, transaction);
        }

        Execute(connection, transaction, $"PRAGMA user_version = {SchemaVersion}");
        _checkpoint("migrate:before-commit");
        transaction.Commit();
    }

    /// <summary>Esquema 1 (sintético, predecessor para exercitar migração): uma revisão por slot.</summary>
    private void MigrateFrom1(SqliteConnection connection, SqliteTransaction transaction)
    {
        Execute(connection, transaction, Table("saves_v2"));
        Execute(connection, transaction, "INSERT INTO saves_v2(slot, revision, payload, sha256) SELECT slot, 1, payload, sha256 FROM saves");
        _checkpoint("migrate:after-copy");
        var before = Scalar(connection, transaction, "SELECT COUNT(*) FROM saves");
        if (Scalar(connection, transaction, "SELECT COUNT(*) FROM saves_v2") != before)
        {
            throw new SaveException(SaveError.Corrupted, "migration lost rows");
        }

        Execute(connection, transaction, "DROP TABLE saves");
        Execute(connection, transaction, "ALTER TABLE saves_v2 RENAME TO saves");
    }

    private static string Table(string name) =>
        $"CREATE TABLE {name}(slot TEXT NOT NULL, revision INTEGER NOT NULL CHECK(revision >= 1), " +
        "payload BLOB NOT NULL, sha256 TEXT NOT NULL, PRIMARY KEY(slot, revision)) STRICT";

    /// <summary>Cópia consistente antes de migrar. Uma cópia anterior nunca é sobrescrita.</summary>
    private void Backup(SqliteConnection connection)
    {
        var target = $"{_path}.v1.bak";
        for (var n = 2; File.Exists(target); n++)
        {
            target = $"{_path}.v1.{n}.bak";
        }

        using var copy = new SqliteConnection(new SqliteConnectionStringBuilder { DataSource = target, Pooling = false }.ToString());
        copy.Open();
        connection.BackupDatabase(copy);
    }

    /// <summary>
    /// Cópia consistente (API de backup do SQLite, que inclui o WAL) antes de converter um save. É escrita com nome
    /// provisório e só recebe o definitivo depois de conferida; uma cópia anterior nunca é sobrescrita.
    /// </summary>
    private string Backup(SqliteConnection connection, string label, string slot, long revision, string hash)
    {
        var partial = $"{_path}.{label}.partial";
        File.Delete(partial); // sobra de uma migração interrompida; nunca foi uma cópia válida
        using (var copy = new SqliteConnection(new SqliteConnectionStringBuilder { DataSource = partial, Pooling = false }.ToString()))
        {
            copy.Open();
            connection.BackupDatabase(copy);
            // A cópia herda o modo WAL; sem ele, fica inteira em um só arquivo.
            Text(copy, "PRAGMA journal_mode=DELETE");
            CheckIntegrity(copy);
            if (Read(copy, null, slot, 1) is not [var row] || row.Revision != revision || row.Hash != hash || Hash(row.Payload) != hash)
            {
                throw new SaveException(SaveError.Conflict, $"the backup does not hold revision {revision} of {slot}");
            }
        }

        _checkpoint("convert:backup-unnamed");
        for (var n = 1; ; n++)
        {
            var target = n == 1 ? $"{_path}.{label}.bak" : $"{_path}.{label}.{n}.bak";
            if (!File.Exists(target))
            {
                File.Move(partial, target);
                return target;
            }
        }
    }

    private static void RefuseOtherFormat(SqliteConnection connection, SqliteTransaction transaction, string slot, bool spatial, byte[]? next = null)
    {
        // LOTE-045-B, 046-C e 047-A: cada slot guarda uma só versão espacial (plano, terreno, comportamento ou combate).
        if (next is not null && Read(connection, transaction, slot, 1) is [var held] && Hash(held.Payload) == held.Hash
            && SaveCodecV2.Declared(held.Payload) is { } kept && SaveCodecV2.Declared(next) is { } coming && kept != coming)
        {
            throw new SaveException(SaveError.Incompatible, $"slot {slot} holds another save format");
        }

        // Uma revisão estragada não declara nada; gravar por cima dela continua permitido, como antes.
        if (Read(connection, transaction, slot, 1) is [var row] && Hash(row.Payload) == row.Hash && SaveCodecV2.Declares(row.Payload) != spatial)
        {
            throw new SaveException(SaveError.Incompatible, $"slot {slot} holds another save format");
        }
    }

    private void Prune(SqliteConnection connection, SqliteTransaction transaction, string slot)
    {
        var intact = 0;
        var old = new List<long>();
        foreach (var (revision, payload, hash) in Read(connection, transaction, slot, int.MaxValue))
        {
            if (Hash(payload) == hash && ++intact > KeptRevisions)
            {
                old.Add(revision);
            }
        }

        foreach (var revision in old)
        {
            Execute(connection, transaction, "DELETE FROM saves WHERE slot = $slot AND revision = $revision",
                ("$slot", slot), ("$revision", revision));
        }
    }

    private List<(long Revision, byte[] Payload, string Hash)> Rows(string slot, int limit) => Guard(() =>
    {
        using var connection = Connect(SqliteOpenMode.ReadWrite);
        return Read(connection, null, slot, limit);
    });

    private static List<(long Revision, byte[] Payload, string Hash)> Read(
        SqliteConnection connection, SqliteTransaction? transaction, string slot, int limit)
    {
        using var command = Command(connection, transaction,
            "SELECT revision, CASE WHEN length(payload) <= $max THEN payload END, sha256 " +
            "FROM saves WHERE slot = $slot ORDER BY revision DESC LIMIT $limit",
            ("$slot", slot), ("$limit", limit), ("$max", SaveCodec.MaxBytes));
        using var reader = command.ExecuteReader();
        var rows = new List<(long, byte[], string)>();
        while (reader.Read())
        {
            // Um payload acima do limite não é trazido para a memória; o hash vazio o marca como estragado.
            rows.Add(reader.IsDBNull(1) ? (reader.GetInt64(0), [], "") : (reader.GetInt64(0), (byte[])reader[1], reader.GetString(2)));
        }

        return rows;
    }

    private static void Verify(long revision, byte[] payload, string hash)
    {
        if (Hash(payload) != hash)
        {
            throw new SaveException(SaveError.Corrupted, $"revision {revision}: SHA-256 mismatch");
        }
    }

    private static Session Parse(byte[] payload, IFormulaSet? formulas)
    {
        try
        {
            return SaveCodec.Read(payload, formulas);
        }
        catch (SaveFormatException error)
        {
            throw Refusal(error);
        }
    }

    private static SpatialSession ParseSpatial(byte[] payload, IFormulaSet? formulas)
    {
        try
        {
            return SaveCodecV2.Read(payload, formulas);
        }
        catch (SaveFormatException error)
        {
            throw Refusal(error);
        }
    }

    private static SaveException Refusal(SaveFormatException error) =>
        new(error.Incompatible ? SaveError.Incompatible : SaveError.Corrupted, error.Message, error);

    private static void CheckIntegrity(SqliteConnection connection)
    {
        if (Text(connection, "PRAGMA quick_check(1)") != "ok")
        {
            throw new SaveException(SaveError.Corrupted, "SQLite integrity check failed");
        }
    }

    private SqliteConnection Connect(SqliteOpenMode mode)
    {
        var connection = new SqliteConnection(new SqliteConnectionStringBuilder
        {
            DataSource = _path,
            Mode = mode,
            Pooling = false,
            DefaultTimeout = 5,
        }.ToString());
        try
        {
            connection.Open();
            Execute(connection, null, "PRAGMA synchronous = FULL");
            Execute(connection, null, "PRAGMA trusted_schema = OFF");
            return connection;
        }
        catch
        {
            connection.Dispose();
            throw;
        }
    }

    private static SqliteCommand Command(SqliteConnection connection, SqliteTransaction? transaction, string sql, params (string Name, object Value)[] values)
    {
        var command = connection.CreateCommand();
        command.Transaction = transaction;
        command.CommandText = sql;
        foreach (var (name, value) in values)
        {
            command.Parameters.AddWithValue(name, value);
        }

        return command;
    }

    private static void Execute(SqliteConnection connection, SqliteTransaction? transaction, string sql, params (string, object)[] values)
    {
        using var command = Command(connection, transaction, sql, values);
        command.ExecuteNonQuery();
    }

    private static long Scalar(SqliteConnection connection, SqliteTransaction? transaction, string sql, params (string, object)[] values)
    {
        using var command = Command(connection, transaction, sql, values);
        return Convert.ToInt64(command.ExecuteScalar(), CultureInfo.InvariantCulture);
    }

    private static string Text(SqliteConnection connection, string sql)
    {
        using var command = Command(connection, null, sql);
        return command.ExecuteScalar() as string ?? "";
    }

    private static string Hash(byte[] payload) => Convert.ToHexStringLower(SHA256.HashData(payload));

    private static void CheckSlot(string slot)
    {
        ArgumentNullException.ThrowIfNull(slot);
        if (slot.Length is < 1 or > 32 || !char.IsAsciiLetterLower(slot[0])
            || !slot.All(c => char.IsAsciiLetterLower(c) || char.IsAsciiDigit(c) || c == '-'))
        {
            throw new ArgumentException("slot must match ^[a-z][a-z0-9-]{0,31}$", nameof(slot));
        }
    }

    private static void Guard(Action action) => Guard(() =>
    {
        action();
        return true;
    });

    private static T Guard<T>(Func<T> action)
    {
        try
        {
            return action();
        }
        catch (SqliteException error)
        {
            var kind = error.SqliteErrorCode switch
            {
                26 => SaveError.NotASaveFile, // SQLITE_NOTADB
                11 or 1 => SaveError.Corrupted, // SQLITE_CORRUPT; SQLITE_ERROR = esquema inesperado
                5 or 6 => SaveError.Busy,
                _ => SaveError.Io,
            };
            throw new SaveException(kind, $"SQLite error {error.SqliteErrorCode}", error);
        }
        catch (Exception error) when (error is IOException or UnauthorizedAccessException or InvalidCastException)
        {
            throw new SaveException(error is InvalidCastException ? SaveError.Corrupted : SaveError.Io, error.GetType().Name, error);
        }
    }
}
