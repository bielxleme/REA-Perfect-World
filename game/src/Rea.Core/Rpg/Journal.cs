namespace Rea.Core.Rpg;

// LOTE-049-A (EXPERIMENTAL, somente dados sintéticos): o que um personagem guarda das missões e da conversa em curso, no
// contrato 0.12.0. Só estado: as definições (NPCs, diálogos, missões) ficam no cenário e as regras em Spatial/Quests.cs.

/// <summary>
/// Estado guardado de uma missão aceita. <see cref="Active"/>: em andamento. <see cref="Pending"/>: já entregue, com a recompensa
/// guardada porque não coube; resgatá-la não repete a entrega. <see cref="Done"/>: entregue e recompensada, para sempre.
/// Disponível e bloqueada não são guardadas: saem dos requisitos.
/// </summary>
public enum QuestStatus
{
    Active,
    Pending,
    Done,
}

/// <summary>
/// Uma missão no diário. <see cref="Progress"/> tem um contador por objetivo, na ordem da definição; o de coleta fica em 0,
/// porque o progresso dele é o que está no inventário. Iguais quando os valores são iguais (os contadores, um a um).
/// </summary>
public sealed record QuestEntry(string Quest, QuestStatus Status, IReadOnlyList<int> Progress)
{
    public bool Equals(QuestEntry? other) =>
        other is not null && Quest == other.Quest && Status == other.Status && Progress.SequenceEqual(other.Progress);

    public override int GetHashCode() => HashCode.Combine(Quest, Status, Progress.Count);
}

/// <summary>A conversa aberta: com quem e em que ponto do diálogo.</summary>
public sealed record Conversation(string Npc, string Node);

/// <summary>
/// Missões aceitas, na ordem do catálogo (forma canônica), e a conversa aberta, se houver. <see cref="Trades"/> (LOTE053, só no
/// 0.15.0): quantas negociações com mercadores já foram concluídas; é o que distingue um pedido repetido de um novo.
/// <see cref="Crafts"/> (LOTE060-A, só no 0.18.0): o mesmo para as fabricações. Igualdade por valor.
/// </summary>
public sealed record Journal(IReadOnlyList<QuestEntry> Quests, Conversation? Talk, long Trades = 0, long Crafts = 0)
{
    public static readonly Journal Empty = new([], null);

    public bool Equals(Journal? other) =>
        other is not null && Talk == other.Talk && Trades == other.Trades && Crafts == other.Crafts && Quests.SequenceEqual(other.Quests);

    public override int GetHashCode() => HashCode.Combine(Talk, Quests.Count, Trades, Crafts);

    public QuestEntry? Find(string quest) => Quests.FirstOrDefault(q => q.Quest == quest);
}
