# LOTE-025 — Consolidação da extração e conversão estrutural de AI Policy (`aipolicy.data` v0)

**Estado:** `LOCAL_CONSOLIDATED / READY_FOR_MANUAL_PUBLICATION`
**Versão documental:** `v0.1.33-lot025` (base: `v0.1.32-lot024`, `98461abf4f4b835736d997b084d8cac9efb22576`)
**Classificação consolidada de `TK-03-E07`:** **`TK-03-E07 / PARTIAL / PRIVATE_STRUCTURAL_AIPOLICY_EXTRACTION_AND_CONVERSION_VALIDATED`**

---

## 1. Revisão Técnica Pré-Consolidação (`0` defeitos / `0` incompatibilidades)
- **Compatibilidade retroativa e schema:** [data_converter.py](../toolkit/conversion/data_converter.py) (`v0.6.0`) preserva intactas todas as `14` categorias anteriores e adiciona `aipolicy_catalog` mapeada à política `creatures_ai` (`mathematics = null`). O schema [aipolicy-catalog-0.1.json](../toolkit/schemas/aipolicy-catalog-0.1.json) separa sem ambiguidade (`oneOf` disjunto) o envelope investigativo de extração e o envelope convertido.
- **Hierarquia, condições recursivas e limites de leitura:** [aipolicy.py](../toolkit/extraction/aipolicy.py) (`v0.1.0`) impõe verificação prévia de limites antes de cada leitura, `EOF` exato (`residual_bytes = 0`), hierarquia estrita em três níveis (`AIPOLICY_POLICY` → `AIPOLICY_TRIGGER` → `AIPOLICY_OPERATION`), validação de tags `{1, 2, 3, 4}` sem ramos duplicados e teto `MAX_CONDITION_TREE_DEPTH = 256` em `parse_condition_tree`/`pack_condition_tree`.
- **Preservação binária e Reconstrução B baseada na IR:** preservados bits IEEE-754 `float32` (`-0.0`, `NaN`, `±Inf`), flags `uint8`, `szName[128]` e `O_TALK_TEXT` (`encoding = UNKNOWN`), e alinhamento de `3` B em `O_ACTIVE_CONTROLLER` v1 (`padding_3b_hex`). `DataConverter.reconstruct_aipolicy` reempacota todos os campos da IR via `pack_aipolicy_record_fields` e confronta com o store binário associado sem reler a fonte original, recusando adulterações mesmo quando `result_hash` é recalculado.
- **Cobertura sintética diferenciada:** a suíte total soma **`116` testes** (`112 PASS, 0 FAIL, 4 SKIP`), sendo `111` testes herdados de `TK-01..TK-06` e **`5` novos métodos `unittest` em [test_tk07.py](../toolkit/tests/test_tk07.py)** (cobrindo versões inválidas, truncamentos, contadores negativos/excessivos, tags malformadas/duplicadas em árvores de condição, floats especiais, strings brutas, padding v1, estabilidade piloto→expansão e corrupção/adulteração de IR e pack binário), complementados na revisão do `LOTE-025` por sonda sintética dedicada confirmando `AipolicyFormatError` em `depth = 257 > 256` e `ConversionError` em adulteração de campo com `result_hash` recalculado (nota: essas duas verificações adicionais foram validadas em sonda sem editar `test_tk07.py` em respeito à vedação de alterações de código não autorizadas).

---

## 2. Resultados Estruturais e Inventário Oficial Consolidados
- **Fonte privada única de dados (`/PWServer/gamed/config/aipolicy.data`):** `231.898` B, SHA-256 `e4a0d4eabf6a9b02dfae1567978d37562d62ebc2055a5f36047989d7b487d3d6` (íntegra antes/depois; especificação estática `P1` obtida em `/PWServer/gamed/gs`, `135.643.138` B, SHA-256 `812ced58...` íntegro antes/depois).
- **Segmentação, piloto e expansão (`P2..P5`):**
  - `3.377` segmentos (`1` `HEADER_V0` com `uVersion = 0` + `3.376` registros estruturais), cobertura `100,0%`, `0` resíduos, manifesto estrutural `03ea600d97caceff6f9cfd3a2b407f4ab44e24f9d2fe2d874926f4b0a1d37e04`;
  - Piloto A/B (`P3`/`P4`): `10` políticas-raiz (`201` registros, `14.433` B), `0` divergências em `9` dimensões (`712a0f296235e71d057acb710f52b9c9059f66851fa9a3d44f2064bd5b836dac`), `201/201` revalidados na expansão;
  - Reconstruções `A` e `B`: `231.898` B, `0` diferenças byte a byte, SHA-256 `e4a0d4eabf6a9b02dfae1567978d37562d62ebc2055a5f36047989d7b487d3d6`; checkpoint privado `P5` `0c97e65e89f5bd0e748ecdec4a6498ab69a0eae9d95c6544972a154b9e45637c`.
- **Contabilização oficial aprovada (sem duplicar os `1.153` nós de condição embutidos nos gatilhos):**
  - Políticas-raiz (`AIPOLICY_POLICY`): `293`
  - Registros subordinados: `3.083` (`1.022` `AIPOLICY_TRIGGER` + `2.061` `AIPOLICY_OPERATION`)
  - **Total adicionado por `TK-03-E07`:** `3.376` → **Inventário privado acumulado:** `47.152 + 3.376 = 50.528`.
  - **Fórmulas oficiais preservadas:** `111` (`63` asserções).

---

## 3. Matriz `V01..V10`, Limitações e Arquivos Consolidados
- **Matriz `V01..V10`:** `V01 PASS`, `V02 PASS`, `V03 EVIDENCE_ONLY`, `V04 PARTIAL`, `V05..V09 NOT_TESTED`, `V10 PASS`.
- **Limitações preservadas:** referências externas (`NOT_DECODED`), `szName[128]` e `O_TALK_TEXT` (`encoding = UNKNOWN`), unidades temporais brutas, motor de IA não implementado e `E07-P6` em `PLANNED / NOT_AUTHORIZED_TO_IMPLEMENT` ([TK-03-E07-P6-PRELIMINARY-PLAN.md](TK-03-E07-P6-PRELIMINARY-PLAN.md)).
- **Arquivos consolidados:** [aipolicy.py](../toolkit/extraction/aipolicy.py), [aipolicy-catalog-0.1.json](../toolkit/schemas/aipolicy-catalog-0.1.json), [data_converter.py](../toolkit/conversion/data_converter.py), [test_tk07.py](../toolkit/tests/test_tk07.py), [TK03-E07-SPEC.md](../toolkit/TK03-E07-SPEC.md), [TK03-E07-MANIFEST.json](../toolkit/TK03-E07-MANIFEST.json), [TK03-E07-ACCEPTANCE-MATRIX.md](../toolkit/TK03-E07-ACCEPTANCE-MATRIX.md), [TK-03-E07-REPORT.md](TK-03-E07-REPORT.md), [TK-03-E07-LOCAL-CHECKPOINT.md](TK-03-E07-LOCAL-CHECKPOINT.md), [TK-03-E07-P6-PRELIMINARY-PLAN.md](TK-03-E07-P6-PRELIMINARY-PLAN.md), [LOT-025-CONSOLIDATION.md](LOT-025-CONSOLIDATION.md), [LOT-025-CHECKPOINT.md](LOT-025-CHECKPOINT.md), [CHANGELOG.md](../CHANGELOG.md), [DOCUMENTATION_INDEX.md](../DOCUMENTATION_INDEX.md), [MANIFEST.json](../MANIFEST.json), [SOURCE_INVENTORY.md](../SOURCE_INVENTORY.md), [validate-docs.mjs](../tools/documentation/validate-docs.mjs).
