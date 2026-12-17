# LOTE-035 — Decisões D35, roadmap do jogo e gates

**Estado:** `LOCAL_CONSOLIDATED / READY_FOR_MANUAL_PUBLICATION`
**Versão documental:** `v0.1.48-lot035` (base: `v0.1.47-lot034-r3`, `be26ace63c85b64822216a855ae32fecb6f5bfe3`)
**Fonte:** SRC-040 (decisões do proprietário, 17/12/2026).

## 1. Autorização

O proprietário aprovou D35-01–D35-07 e pediu a formalização das decisões, as emendas às DEC-026/027, o roadmap, os gates, a proposta do recorte inicial e os lotes das duas frentes. **Fora do escopo:** implementação, extrações, P6 e execução de ferramentas externas.

As listas da D35-04 (TK-AC essenciais) e da D35-06 (adiamentos) não existiam no repositório. Foram pedidas ao proprietário durante o lote, e ele as informou. Nada foi reconstruído.

## 2. Entregas

| Artefato | Conteúdo |
|---|---|
| [LOT-035-DECISIONS](../decisions/LOT-035-DECISIONS.md) | D35-01–D35-07; conferência D35-04 × critérios oficiais; registro C2 da D35-06 |
| [DEC-026](../decisions/DEC-026.md), [DEC-027](../decisions/DEC-027.md) | Emendas LOTE-035 anexadas; textos anteriores preservados |
| [ROADMAP-AND-GATES](../governance/roadmap/ROADMAP-AND-GATES.md) | Sequência, gates, recorte inicial (`PROPOSED`), antecipação da `0.0.1`, lotes A1–A6 e B1–B6, alternância entre IAs |
| TK-03-CLOSURE-CRITERIA, ROADMAP-ACCEPTANCE, TK-03-NEXT-LOTS, TK-01-BACKLOG | Adendos LOTE-035 |

## 3. Conferência D35-04 (sem alterar o significado oficial)

Compatíveis: AC02/15, AC03, AC04, AC10, AC12, AC14 e a lista de ressalvas (06–09, 13). Divergentes, `PENDING`:

- **AC01:** acrescenta a validação independente, que é o C8 adiável.
- **AC05:** acrescenta a posição por registro.
- **AC11:** a redação descreve reconstrução (C3), não preservação de desconhecidos.
- **AC02/15:** não define se SKIP é aceito.

O AC10 essencial depende de processamento real, não autorizado.

## 4. Pendências para o proprietário

1. Confirmar ou ajustar AC01, AC05, AC11 e o tratamento de SKIP.
2. Dizer se o adiamento de voo/água vale também para a `0.1.0`.
3. Aprovar o recorte inicial proposto. A identidade da criatura, da habilidade e da arma depende do lote A1; a habilidade depende também do A2 (não extraída).

## 5. Verificação

`node tools/documentation/validate-docs.mjs`: aprovado, `826` verificações. `node tools/documentation/test-formulas.mjs`: aprovado, `63` asserções. `MANIFEST.json` válido. A suíte Python do toolkit não foi executada, porque nenhum código foi alterado.

## 6. Preservado

Código funcional, schemas, inventário `60.354`, `111` fórmulas, estados TK-00..TK-13, TK-01 sem processamento real, TK-03 `PARTIAL`, `GATE-001/002/003`. Nenhum dado privado, binário ou credencial foi incluído.
