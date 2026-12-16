# LOTE-027 — Consolidação da extração e conversão estrutural de Extra Drops

**Estado:** `LOCAL_CONSOLIDATED / READY_FOR_MANUAL_PUBLICATION`
**Versão documental:** `v0.1.35-lot027` (base: `v0.1.34-lot026`, `d9cdfec2ea41e1540c6713d395098f4aca2bbebc`)
**Classificação:** `TK-03-E09 / PARTIAL / PRIVATE_STRUCTURAL_EXTRA_DROPS_V1_EXTRACTION_AND_CONVERSION_VALIDATED`

## 1. Resultados

- `15` tabelas e `1.034` entradas preenchidas (`1.049` registros), `EOF` exato, reconstruções `A`/`B` sem diferenças.
- Inventário privado: `58.520 → 59.569`; `111` fórmulas preservadas.

## 2. Compatibilidade

Alteração aditiva: nova categoria `extra_drops_catalog` no conversor (`0.7.0 → 0.8.0`); categorias anteriores sem mudança de contrato. Nenhuma dependência instalada.

## 3. Verificações

Suíte completa com `126` testes (`122 PASS`, `0 FAIL`, `4 SKIP`), validação documental, `63` asserções matemáticas, `111` fórmulas, parse de JSON/schemas, sintaxe, links, privacidade e `git diff --check`.

Detalhes: [TK-03-E09-REPORT.md](TK-03-E09-REPORT.md), [TK03-E09-SPEC.md](../toolkit/TK03-E09-SPEC.md), [TK03-E09-MANIFEST.json](../toolkit/TK03-E09-MANIFEST.json), [TK03-E09-ACCEPTANCE-MATRIX.md](../toolkit/TK03-E09-ACCEPTANCE-MATRIX.md), [LOT-027-CHECKPOINT.md](LOT-027-CHECKPOINT.md).
