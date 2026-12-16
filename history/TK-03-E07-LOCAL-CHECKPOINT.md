# Checkpoint local — TK-03-E07

**Estado proposto:** `PARTIAL / PRIVATE_STRUCTURAL_AIPOLICY_EXTRACTION_AND_CONVERSION_VALIDATED`.

- **base:** `98461abf4f4b835736d997b084d8cac9efb22576` (`v0.1.32-lot024`);
- **P0 / P1:** baseline confirmada, recuperação estática ELF32/DWARF2/IA-32 de `policy.cpp` em `/PWServer/gamed/gs` (`135.643.138` B, SHA-256 `812ced58...` pré/pós), contrato oficial `aipolicy_catalog`, schema `aipolicy-catalog-0.1.json`, extrator `0.1.0`, conversor `0.6.0` e `116` testes sintéticos aprovados (`112 PASS, 0 FAIL, 4 SKIP`);
- **P2:** segmentação integral de `/PWServer/gamed/config/aipolicy.data` (`231.898` B, SHA-256 `e4a0d4ea...` pré/pós), `uVersion = 0`, `293` políticas, `3.377` segmentos (`3.376` registros estruturais), cobertura `100,0%`, `0` resíduos e manifesto `03ea600d97caceff6f9cfd3a2b407f4ab44e24f9d2fe2d874926f4b0a1d37e04`;
- **P3 / P4:** piloto determinístico de `10` políticas-raiz (`201` registros = `10` políticas + `67` gatilhos + `124` ações; `14.433` B) repetido independentemente com `0` divergências em `9` dimensões (`pilot_manifest_sha256 = 712a0f296235e71d057acb710f52b9c9059f66851fa9a3d44f2064bd5b836dac`);
- **P5:** expansão integral de `3.376` registros estruturais (`293` políticas-raiz + `3.083` registros subordinados: `1.022` gatilhos e `2.061` ações; `1.153` nós embutidos de árvores de condições), `201/201` registros do piloto revalidados na expansão e dupla reconstrução binária `A` e `B` de `231.898` B com `0` diferenças e SHA-256 `e4a0d4eabf6a9b02dfae1567978d37562d62ebc2055a5f36047989d7b487d3d6`;
- **checkpoint privado sanitizado (`P5`):** `0c97e65e89f5bd0e748ecdec4a6498ab69a0eae9d95c6544972a154b9e45637c` (checkpoint histórico de pausa de RAM em `P0→P1`: `d737807813357f34d77de6f7d4d493d1b4374b16244d67782e0947f496d11c45`);
- **inventário privado acumulado:** `47.152 + 3.376 = 50.528` registros/valores;
- **matriz V01..V10:** `V01 PASS`, `V02 PASS`, `V03 EVIDENCE_ONLY`, `V04 PARTIAL`, `V05..V09 NOT_TESTED`, `V10 PASS`;
- **preservado:** `111` fórmulas oficiais (`63` asserções), `encoding = UNKNOWN` em `szName[128]` e `O_TALK_TEXT`, referências externas `NOT_DECODED` e `E07-P6` em `PLANNED / NOT_AUTHORIZED_TO_IMPLEMENT`.
