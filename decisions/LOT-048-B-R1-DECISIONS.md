# Decisões do proprietário — LOTE-048-B-R1 (coleta, permanência dos drops e animações)

**Fonte:** `SRC-069`, autorização do proprietário (20/12/2026), sobre o commit `01e4d32`.
**Estado:** `APPROVED` no escopo conceitual. Valores e parâmetros: `EXPERIMENTAL`.

Este registro complementa [as decisões do LOTE-048-B](LOT-048-B-DECISIONS.md) e substitui **somente** o item D1.6 no modo offline, sem apagar o texto anterior.

## D4 — Coleta

| # | Decisão | Neste lote |
|---|---|---|
| D4.1 | O estado da coleta automática fica visível no HUD e as mudanças são avisadas | implementado |
| D4.2 | Clique escolhe um item específico; o personagem se aproxima sozinho, se preciso, e o coleta | implementado (`fetch`) |
| D4.3 | `Z` coleta os itens elegíveis ao alcance; `V` liga e desliga a coleta automática | já existia; preservado |
| D4.4 | Movimento manual ou `X` cancelam a aproximação | implementado |
| D4.5 | A coleta automática não desloca o personagem nem interrompe o combate | preservado e testado |
| D4.6 | Animação original de recolhimento, só visual, também quando queda e coleta caem no mesmo tick | implementado |

## D5 — Permanência dos drops (substitui D1.6 no modo offline)

| Item | Registro |
|---|---|
| Antes (D1.6, `SRC-068`) | permanência temporária, configurável (3.600 ticks no Vale) |
| Agora (`SRC-069`) | **permanência indefinida por padrão no offline**; a expiração continua configurável por conteúdo e para uso multiplayer futuro |
| Justificativa | parecer humano sobre o 048-B e sugestões aprovadas pelo proprietário |
| Impacto | contratos novos (`rea.scenario`, `rea.result` e `rea.client` `0.10.0`; save `0.9.0`); o `0.9.0` mantém o prazo que tinha |

### Escolha de implementação a confirmar pelo proprietário (`EXPERIMENTAL`)

O chão continua limitado a 256 drops. Permanência realmente ilimitada exigiria outra arquitetura de estado, save e protocolo e **não foi implementada**. Dentro do limite:

1. materiais iguais e próximos se juntam numa pilha; o Ouro também; equipamentos nunca se juntam;
2. um drop sem prazo nunca é removido para abrir espaço;
3. com o chão no teto, a recompensa nova vai direto para quem venceu;
4. **se nem o inventário nem o Ouro comportarem, a recompensa não é entregue e se perde**, com o aviso `withheld` na tela.

O item 4 não é uma exclusão silenciosa, mas é uma perda. Alternativas, se o proprietário não a aceitar: um depósito de excedentes salvo à parte, ou um teto maior. Nenhuma foi implementada.

## Registrado para entregas futuras (nada implementado)

| Item | Estado |
|---|---|
| Painel de informações do alvo (LOTE-048-C) | `PENDING / NOT_AUTHORIZED_TO_IMPLEMENT` |
| Filtros avançados de coleta | `PENDING / NOT_AUTHORIZED_TO_IMPLEMENT` |
| Efeitos sonoros | `PENDING / NOT_AUTHORIZED_TO_IMPLEMENT` |
| Efeitos visuais especiais de raridade | `PENDING / NOT_AUTHORIZED_TO_IMPLEMENT` |

## Confronto com a documentação existente

Nenhum conflito com decisão `DEC-*` `APPROVED`. A única decisão revista é o D1.6 do próprio 048-B, registrada acima. Monetização, raridade avançada, refinamento e comércio seguem como estavam.
