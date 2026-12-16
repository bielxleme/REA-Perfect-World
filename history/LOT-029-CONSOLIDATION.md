# LOTE-029 — Consolidação de Regiões e Territórios

**Estado:** `LOCAL_CONSOLIDATED / READY_FOR_MANUAL_PUBLICATION`
**Versão documental:** `v0.1.37-lot029` (base: `v0.1.36-lot028`, `cfd2f6016ccf9e5482bce58a506402f5618d390a`)
**Classificação:** `TK-03-E11 / PARTIAL / PRIVATE_STRUCTURAL_PRECINCTS_V6_AND_REGIONS_V5_EXTRACTION_AND_CONVERSION_VALIDATED`

## 1. Resultados

- `precinct.sev`: `365` recintos; `region.sev`: `67` regiões e `31` caixas de transporte; `EOF` exato e reconstruções `A`/`B` sem diferenças nas duas fontes.
- Inventário privado: `59.796 → 60.259`; `111` fórmulas preservadas.

## 2. Compatibilidade

Alteração aditiva: categorias `precinct_catalog` e `region_catalog` no conversor (`0.9.0 → 0.10.0`); categorias anteriores sem mudança de contrato. Nenhuma dependência instalada.

## 3. Verificações

Suíte completa com `136` testes (`132 PASS`, `0 FAIL`, `4 SKIP`), validação documental, `63` asserções matemáticas, `111` fórmulas, parse de JSON/schemas, sintaxe, links, privacidade e `git diff --check`.

Ressalva de regressão: o teste anterior `test_safe_active_pause_and_recovery_requires_explicit_resume` (`test_tk01`, processador em lote) falhou de forma intermitente durante as verificações finais (`FAILED` em vez de `COMPLETED` após a retomada). Ele não usa o código do E11, não foi reproduzido em `40` execuções isoladas e a causa é `UNVERIFIED`; nenhum teste foi alterado. A contagem `132 PASS` refere-se à execução limpa usada na consolidação.

Detalhes: [TK-03-E11-REPORT.md](TK-03-E11-REPORT.md), [TK03-E11-SPEC.md](../toolkit/TK03-E11-SPEC.md), [TK03-E11-MANIFEST.json](../toolkit/TK03-E11-MANIFEST.json), [TK03-E11-ACCEPTANCE-MATRIX.md](../toolkit/TK03-E11-ACCEPTANCE-MATRIX.md), [TK-03-E11-P6-PRELIMINARY-PLAN.md](TK-03-E11-P6-PRELIMINARY-PLAN.md), [LOT-029-CHECKPOINT.md](LOT-029-CHECKPOINT.md).
