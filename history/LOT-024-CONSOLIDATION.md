# LOTE-024 — Consolidação da atualização oficial do toolkit e extração/conversão estrutural NPCGen v10

**Estado:** `LOCAL_CONSOLIDATED / READY_FOR_MANUAL_PUBLICATION`
**Versão documental:** `v0.1.32-lot024` (base: `v0.1.31-lot023`, `a9fe15e714d4dcffbdd6426b75dddc0df5bcbf72`)
**Classificação consolidada de `TK-03-E06`:** **`TK-03-E06 / PARTIAL / PRIVATE_STRUCTURAL_NPCGEN_EXTRACTION_AND_CONVERSION_VALIDATED`**

---

## 1. Escopo Consolidado (`P1` Complementar → `E06-P2..P5`)
Este lote consolida integralmente a atualização controlada do toolkit oficial e a retomada condicionada da extração/conversão estrutural de `npcgen.data` v10 (`/PWServer/gamed/config/world/npcgen.data`, `2.217.119` bytes, SHA-256 `4217fc2e3a584dddfa1eedeb66b89ba32bb6d4d16c74176ddf8b5fc7243670c4`), após a revisão e aprovação do relatório de transferência de `TK-03-E06`:
- **Revisão técnica pré-consolidação:** confirmada compatibilidade retroativa integral da API `0.1` e do schema [npcgen-catalog-0.1.json](../toolkit/schemas/npcgen-catalog-0.1.json) (`oneOf` sem ambiguidade entre envelope de extração investigativa e envelope convertido), preservação bit a bit de IEEE-754 `float32` (`-0.0`, subnormais, `±Inf`, `NaN` via `bits_u32` + JSON padrão sem literais não padronizados), preservação de flags `uint8`, `szName[128]` (`encoding = UNKNOWN`), campos descartados por `CNPCGenMan::Load` (`bInitGen`, `bValidOnce`, `dwGenID`) e mecanismo `B` de reconstrução por IR convertida + store binário associado (sem consultar a fonte original e detectando adulterações em IR ou pack binário).
- **Estados históricos preservados:** `TK-03-E06 / BLOCKED / INDIVIDUAL_SEGMENTATION_UNVERIFIED` (`v0.1.30-lot022`), `R1-V / PASS_EXACT_EOF` e `TK-03-E06 / READY_FOR_P2_REVALIDATION` (`v0.1.31-lot023`).
- **Etapas aprovadas neste lote:** `P1` complementar, `E06-P2`, `E06-P3`, `E06-P4` e `E06-P5`. `E06-P6` permanece `PLANNED / NOT_AUTHORIZED_TO_IMPLEMENT`; o sistema funcional `NPCGen` do jogo **não** está implementado.

---

## 2. Resultados Estruturais, Reconstruções e Inventário Oficial Aprovados
- **Segmentação e expansão (`E06-P2` / `E06-P5`):**
  - `37.597` segmentos totais (`1` cabeçalho `HEADER_V10` + `37.596` registros estruturais individuais), cobertura integral de `100,0%`, `0` bytes residuais no `EOF`, `0` IDs duplicados;
  - SHA-256 do manifesto estrutural: `ef81b8d3b26bee9bdd6b2507c5ce6f8bae57f61df6fc39eb18447e0ab641f2c3`;
  - SHA-256 da fonte e das reconstruções integrais `A` e `B`: `4217fc2e3a584dddfa1eedeb66b89ba32bb6d4d16c74176ddf8b5fc7243670c4` (`2.217.119` B, `0` diferenças byte a byte);
  - SHA-256 do checkpoint privado sanitizado `P5`: `e7f97d948b91c10e4547d4e29f4512a6b96ef7092dedb771c7d4f71284a056b5`;
  - `extraction_result_hash`: `b2cfe638d8f3e34cc1d4c7c08080eea92dddce08e4f39615410237a72d528249`;
  - `converted_result_hash`: `12c19d129db1a6efdc72d971ea61dc9782ccf9561e950c4dc17f62fa34107b7a`.
- **Piloto A/B (`E06-P3` / `E06-P4`):** `10` registros estruturais determinísticos cobrindo as `4` regiões e os `6` tipos estruturais, `0` divergências nas `9` dimensões comparadas (`pilot_manifest_sha256 = 828e71431de5c1deb90710ddae511ccb15ecb758792f00226c003b28e8ff5088`), e `10/10` registros revalidados na expansão. Nota de cobertura: a área de recursos sem filhos (`NPCGENFILERESAREA7` com `iNumRes = 0`) não integrou o piloto real de `10` registros porque `0` áreas de recursos possuem `iNumRes == 2` na fonte real (exigindo `11 > 10` registros para incluir simultaneamente todas as `4` variantes); essa cobertura foi integralmente verificada na suíte sintética e na expansão `E06-P5`.
- **Contabilização oficial aprovada:**
  - `NPCGENFILEAREA7`: `12.972`
  - `NPCGENFILEAIGEN`: `16.708`
  - `NPCGENFILERESAREA7`: `2.237`
  - `NPCGENFILERES`: `4.067`
  - `NPCGENFILEDYNOBJ10`: `1.157`
  - `NPCGENFILECTRL8`: `455`
  - **Total adicionado por `TK-03-E06`:** `37.596` (excluindo cabeçalho, campos individuais, pilotos, reconstruções, manifestos e registros investigativos de `R1-V`).
  - **Inventário privado acumulado:** `9.556 + 37.596 = 47.152`.
  - **Fórmulas oficiais preservadas:** `111` (`63` asserções).

---

## 3. Matriz de Aceitação (`V01..V10`) e Limitações Preservadas
- **Matriz `V01..V10`:** `V01 PASS`, `V02 PASS`, `V03 EVIDENCE_ONLY`, `V04 PARTIAL`, `V05..V09 NOT_TESTED`, `V10 PASS`.
- **Limitações mantidas explicitamente:**
  - Referências externas (`dwID`, `idTemplate`, `dwDynObjID`, `iPathID`, `idCtrl`/`idController`) e `MONSTER_TYPE ↔ MONSTER_ESSENCE`: `NOT_DECODED`;
  - Encoding de `szName[128]`: `UNKNOWN`;
  - Unidades temporais, angulares e de escala: `UNPROVEN_RAW_STORED_VALUE`;
  - Semântica externa dos campos descartados pelo servidor (`bInitGen`, `bValidOnce`, `dwGenID`): `UNVERIFIED`;
  - Serialização semântica independente dos artefatos binários (Mecanismo C): `NOT_PROVEN`;
  - Sistema funcional `NPCGen`: não implementado.

---

## 4. Documentos e Artefatos Consolidados
- Código e schema oficiais: [npcgen.py](../toolkit/extraction/npcgen.py), [npcgen-catalog-0.1.json](../toolkit/schemas/npcgen-catalog-0.1.json), [data_converter.py](../toolkit/conversion/data_converter.py), [test_tk06.py](../toolkit/tests/test_tk06.py);
- Documentos de `E06`: [TK-03-E06-REPORT.md](TK-03-E06-REPORT.md), [TK-03-E06-LOCAL-CHECKPOINT.md](TK-03-E06-LOCAL-CHECKPOINT.md), [TK-03-E06-P6-PRELIMINARY-PLAN.md](TK-03-E06-P6-PRELIMINARY-PLAN.md), [TK03-E06-ACCEPTANCE-MATRIX.md](../toolkit/TK03-E06-ACCEPTANCE-MATRIX.md), [TK03-E06-MANIFEST.json](../toolkit/TK03-E06-MANIFEST.json);
- Consolidação e índices do lote: [LOT-024-CONSOLIDATION.md](LOT-024-CONSOLIDATION.md), [LOT-024-CHECKPOINT.md](LOT-024-CHECKPOINT.md), [MANIFEST.json](../MANIFEST.json), [SOURCE_INVENTORY.md](../SOURCE_INVENTORY.md), [DOCUMENTATION_INDEX.md](../DOCUMENTATION_INDEX.md), [CHANGELOG.md](../CHANGELOG.md), [validate-docs.mjs](../tools/documentation/validate-docs.mjs).
