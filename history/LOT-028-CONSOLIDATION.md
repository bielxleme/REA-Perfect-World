# LOTE-028 — Consolidação da extração e conversão estrutural de Trajetórias

**Estado:** `LOCAL_CONSOLIDATED / READY_FOR_MANUAL_PUBLICATION`
**Versão documental:** `v0.1.36-lot028` (base: `v0.1.35-lot027`, `e1cd9cd0848a5e54e9416566768e1b27ca624bdf`)
**Classificação:** `TK-03-E10 / PARTIAL / PRIVATE_STRUCTURAL_PATHS_V1_EXTRACTION_AND_CONVERSION_VALIDATED`

## 1. Resultados

- `227` trajetórias (`3.385` pontos e `3.158` segmentos aninhados), `EOF` exato, reconstruções `A`/`B` sem diferenças.
- Inventário privado: `59.569 → 59.796`; `111` fórmulas preservadas.

## 2. Compatibilidade

Alteração aditiva: nova categoria `path_catalog` no conversor (`0.8.0 → 0.9.0`); categorias anteriores sem mudança de contrato. Nenhuma dependência instalada.

## 3. Verificações

Suíte completa com `131` testes (`127 PASS`, `0 FAIL`, `4 SKIP`), validação documental, `63` asserções matemáticas, `111` fórmulas, parse de JSON/schemas, sintaxe, links, privacidade e `git diff --check`.

Detalhes: [TK-03-E10-REPORT.md](TK-03-E10-REPORT.md), [TK03-E10-SPEC.md](../toolkit/TK03-E10-SPEC.md), [TK03-E10-MANIFEST.json](../toolkit/TK03-E10-MANIFEST.json), [TK03-E10-ACCEPTANCE-MATRIX.md](../toolkit/TK03-E10-ACCEPTANCE-MATRIX.md), [TK-03-E10-P6-PRELIMINARY-PLAN.md](TK-03-E10-P6-PRELIMINARY-PLAN.md), [LOT-028-CHECKPOINT.md](LOT-028-CHECKPOINT.md).
