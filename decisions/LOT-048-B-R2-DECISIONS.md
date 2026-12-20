# Decisões do proprietário — LOTE-048-B-R2 (chão persistente, sem perda de recompensas)

**Fonte:** `SRC-070`, autorização do proprietário (20/12/2026), sobre o commit `211b42a`, conforme a alternativa A da proposta técnica.
**Estado:** `APPROVED` no escopo conceitual. Valores e parâmetros: `EXPERIMENTAL`.

Este registro complementa [as decisões do R1](LOT-048-B-R1-DECISIONS.md). Ele **substitui**, no `0.11.0`, a política do chão no teto do R1 (teto de 256, recompensa perdida quando não cabe), que fica `SUPERSEDED` sem ser apagada; o `0.10.0` e anteriores continuam com o comportamento que tinham.

## Antes da autorização

Sobre o `211b42a`, o proprietário aprovou a persistência dos drops no mundo e **rejeitou** tanto a perda de recompensas quanto um depósito portátil de excedentes. A proposta técnica comparou alternativas e recomendou a A: teto maior no estado atual, com pausa de ressurgimento como proteção.

## D6 — Chão persistente

| # | Decisão | Neste lote |
|---|---|---|
| D6.1 | Teto experimental de 10.000 drops persistentes, **condicionado** à validação de desempenho, memória e tamanho dos saves com margem | implementado (`loot.capacity`); medições dentro da margem nesta máquina (ver [registro](../history/LOT-048-B-R2-CONSOLIDATION.md)) |
| D6.2 | Pausa de ressurgimento como proteção excepcional; capacidade reservada às recompensas de todas as criaturas vivas; retomada automática | implementado |
| D6.3 | Agrupamento a até 2 m, respeitando obstáculos, altura, compatibilidade e limite das pilhas | implementado |
| D6.4 | Transmissão dos 128 drops mais próximos; os demais continuam acessíveis pelas regras de coleta | implementado |
| D6.5 | Sem coleta forçada, descarte, expiração antecipada ou depósito portátil | preservado e testado |
| D6.6 | Aviso compreensível a 80% da capacidade e quando o ressurgimento estiver suspenso | implementado |
| D6.7 | Integridade, determinismo, identidades, lugar, migração com backup e saves anteriores | implementado e testado |
| D6.8 | Validar conservação, agrupamento, coleta, expiração, reserva, retomada, persistência e carga | ver registro |
| D6.9 | Se 10.000 não forem sustentáveis, apresentar resultados e aguardar | não foi necessário: sustentável nos limites atuais |

## Escolhas de implementação (`EXPERIMENTAL`, a confirmar)

1. **Capacidade reservada pelo pior caso**: cada criatura viva reserva uma vaga para o Ouro (se a tabela dá Ouro) e uma por item da tabela, mesmo que o sorteio dê menos.
2. **A suspensão só conta depois do prazo de ressurgir**: antes disso a criatura está apenas derrotada.
3. **O que se transmite não limita o que existe**: o host envia os 128 drops mais próximos do personagem, até 40 m, e sempre o item que está sendo buscado. O estado, o save e as regras têm o chão inteiro.
4. **Sem “juntar em qualquer lugar”**: no `0.11.0`, drops só se juntam a até 2 m e com caminho reto. Nada vai direto ao inventário por falta de espaço.
5. **Segmento mais curto com o chão cheio**: o histórico de comandos do save fecha a cada `27.000.000 / drops` ticks (no teto, 2.700 ticks, cerca de 90 s). O estado é sempre completo; o que encurta é o trecho reproduzível.
6. **Migração que não cabe é recusada** (`SAVE_GROUND_FULL`), sem escrever nada. Os saves existentes têm no máximo 256 drops.

## Pontos de avaliação futura

| Item | Estado | Observação |
|---|---|---|
| Pausa de ressurgimento | `PENDING` (avaliar após jogo humano) | pode incomodar se o jogador não coletar; alternativas não implementadas |
| Particionamento do chão por região | `PENDING / NOT_AUTHORIZED_TO_IMPLEMENT` | candidato se o mundo crescer ou o teto deixar de bastar |

## Confronto com a documentação existente

Nenhum conflito com decisão `DEC-*` `APPROVED`. O D5 (sem prazo no offline) é preservado; o item “a confirmar” do R1 (perda com o chão no teto) é respondido pelo D6. Monetização, raridade avançada, refinamento e comércio seguem como estavam.
