# Decisões do proprietário — LOTE-048-B (drops, raridade/atributos e refinamento)

**Fonte:** `SRC-068`, autorização do proprietário (20/12/2026).
**Estado:** `APPROVED` no escopo conceitual. Valores, probabilidades, fórmulas e parâmetros: `EXPERIMENTAL` ou `PENDING`.
**Implementado neste lote:** somente drops, Ouro e coleta. Raridade avançada, atributos aleatórios e refinamento continuam `PENDING / NOT_AUTHORIZED_TO_IMPLEMENT`.

Este registro complementa as decisões anteriores e não altera o texto de nenhuma delas.

## D1 — Drops

| # | Decisão | Neste lote |
|---|---|---|
| D1.1 | XP concedido automaticamente | já era assim; inalterado |
| D1.2 | Itens e Ouro visíveis no chão | implementado |
| D1.3 | Coleta manual individual e de itens próximos | implementado |
| D1.4 | Coleta automática opcional, gratuita e configurável | implementado (liga e desliga; desligada por padrão) |
| D1.5 | Filtros avançados poderão ser implementados futuramente | backlog |
| D1.6 | Permanência temporária dos drops, configurável | implementado (`lifetime`, em ticks) |
| D1.7 | Inventário cheio não provoca perda do item | implementado: o que não cabe fica no chão até caber ou expirar |

## D2 — Raridade e atributos

| # | Decisão | Neste lote |
|---|---|---|
| D2.1 | Atributos básicos fixos e adicionais individuais | planejado |
| D2.2 | Raridade natural independente do refinamento | planejado |
| D2.3 | Raridade não determina isoladamente a utilidade do item | princípio registrado |
| D2.4 | Categorias propostas: comum, incomum, raro, épico e lendário; parâmetros definitivos pendentes | só rótulo e cor na apresentação (`item-looks.json`); o Core não conhece raridade. Categorias `PROPOSED` |
| D2.5 | Raridade cosmética independente do poder de combate | registrado; coerente com `REQ-MON-005` |

## D3 — Refinamento (nada implementado)

1. Tentativas com possibilidade de sucesso ou falha.
2. Falhas acumulam progresso para evolução garantida.
3. Sem destruição ou rebaixamento do equipamento.
4. Progresso associado à instância individual.
5. Custos em Ouro e materiais obtidos jogando.
6. Sem moeda adicional nem vantagens de refinamento pagas.

A instância de item do LOTE-048-A já tem identidade própria e viaja inteira entre espaço, equipamento e save; o progresso de refinamento caberá nela como campo novo.

## Confronto com a documentação existente

**Conflito com decisão `APPROVED`: nenhum identificado.** Pontos de atenção:

| Documento | O que diz | Resultado |
|---|---|---|
| `DEC-008` (itemização híbrida) | raridades, limites de aprimoramento e regras de evolução pendentes | **complementa**: D2 e D3 fixam princípios; coeficientes e limites continuam pendentes |
| `REQ-LOTE008-ITEM-CRAFTING` #3 | qualidade independente de raridade | compatível |
| `REQ-MON-002` | no máximo duas moedas principais | compatível: só o Ouro existe; nenhuma moeda nova |
| `REQ-MON-003` | sem moeda própria de refinamento; Ouro por jogo legítimo | compatível com D3.6; o Ouro só entra por coleta válida no Core |
| `REQ-MON-004` | sem venda de XP, equipamento de combate, Ouro ou materiais de refinamento | compatível: nada é vendido |
| `REQ-MON-005` | cosméticos, raridade e evolução exclusivamente visuais, sem poder | **esclarecimento**: trata da raridade e evolução **cosméticas**. A raridade **natural** de D2.2–D2.3 é a do item de jogo, obtido jogando, e é um conceito distinto. Os dois não devem usar o mesmo campo nem ser confundidos na interface |
| `REQ-MON-009` | QoL essencial gratuita | compatível com D1.4 |
| `DEC-015` (integridade econômica) | proteção da economia | o saldo tem teto, não aceita valor negativo e cada drop só pode ser coletado uma vez |
| Fórmulas `FML-016`–`FML-019` | exemplos ilustrativos de raridade e aprimoramento | inalteradas; continuam `EXPERIMENTAL` |
| Referências do jogo estudado (`LAB-005D`, `LAB-005F`) | refinamento com perda possível | o projeto escolhe de propósito não destruir nem rebaixar (D3.3) |

## Pendências abertas por estas decisões

- Parâmetros de raridade: categorias definitivas, chances e efeito sobre atributos (`PENDING`).
- Atributos adicionais individuais: faixas, sorteio e exibição (`PENDING`).
- Refinamento: probabilidades, progresso por falha, limite de nível, custos (`PENDING`).
- Filtros de coleta (`PENDING`, backlog).
