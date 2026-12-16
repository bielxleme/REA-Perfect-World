# LOTE-026 — Consolidação da extração e conversão estrutural de Missions (`tasks.data` v55)

**Estado:** `LOCAL_CONSOLIDATED / READY_FOR_MANUAL_PUBLICATION`
**Versão documental:** `v0.1.34-lot026` (base: `v0.1.33-lot025`, `e614db5c28e44d5c589ed14bb625f33934693548`)
**Classificação consolidada de `TK-03-E08`:** **`TK-03-E08 / PARTIAL / PRIVATE_STRUCTURAL_TASKS_V55_EXTRACTION_AND_CONVERSION_VALIDATED`**

## 1. Retomada e revisão

- Execução interrompida por esgotamento de cota do agente anterior; retomada verificou: nenhum processo residual da operação, fonte privada íntegra (SHA-256 `2c37bd5a...ffaf2`), checkpoints `p0..p5` e logs `P1..P5` consistentes em `D:\REA-PW-Lab\evidence\tk03-e08`. Etapas `P0..P5` não foram repetidas.
- `run_job.py`/`stage_runner.py` revisados: locais, sem rede, `rmtree` restrito aos diretórios de saída privados, `WindowsJob` `25%` CPU / `512 MiB` / `900 s`, RAM inicial `≥ 2 GiB`, aborto `< 1 GiB`.
- Validação final de retomada: suíte completa `121` testes (`117 PASS, 0 FAIL, 4 SKIP`) sob `WindowsJob` (`38,9 s`, pico `134,75 MiB`); `validate-docs.mjs` aprovado.

## 2. Resultados e inventário

- `7.993` segmentos (`1` cabeçalho de `11.280` B + `2.817` `TASK_ROOT` + `5.175` `TASK_SUBNODE`), cobertura `100,0%`, `EOF` exato, `0` resíduos, hierarquia até profundidade `3`.
- Piloto A/B: `10` raízes / `40` registros, `0` divergências em `9` dimensões; expansão `7.992` registros; reconstruções `A`/`B` de `20.784.995` B com `0` diferenças.
- Inventário privado: `50.528 + 7.992 = 58.520`; `111` fórmulas preservadas.
- Matriz `V01..V10`: `V01 PASS`, `V02 PASS`, `V03 EVIDENCE_ONLY`, `V04 PARTIAL`, `V05..V09 NOT_TESTED`, `V10 PASS`.

## 3. Limitações e arquivos

Referências externas `NOT_DECODED`, strings mascaradas `UNKNOWN`, motor de missões não implementado, `E08-P6` `PLANNED / NOT_AUTHORIZED_TO_IMPLEMENT` ([plano](TK-03-E08-P6-PRELIMINARY-PLAN.md)). Detalhes: [TK-03-E08-REPORT.md](TK-03-E08-REPORT.md), [TK03-E08-SPEC.md](../toolkit/TK03-E08-SPEC.md), [TK03-E08-MANIFEST.json](../toolkit/TK03-E08-MANIFEST.json), [TK03-E08-ACCEPTANCE-MATRIX.md](../toolkit/TK03-E08-ACCEPTANCE-MATRIX.md), [LOT-026-CHECKPOINT.md](LOT-026-CHECKPOINT.md).
