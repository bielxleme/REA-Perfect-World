# Checkpoint local — TK-03-E06

**Estado proposto:** `PARTIAL / PRIVATE_STRUCTURAL_NPCGEN_EXTRACTION_AND_CONVERSION_VALIDATED`.

- **base:** `a9fe15e714d4dcffbdd6426b75dddc0df5bcbf72` (`v0.1.31-lot023`, objeto de tag `f6f5fa39c2da63bf3a94e64a49bab80aa5866e37`);
- **estados históricos preservados:** `TK-03-E06 / BLOCKED / INDIVIDUAL_SEGMENTATION_UNVERIFIED` (checkpoint inicial `f028df3ebed5165c275a67dc0d069f4953a71b6164fb6883a2ffea14b39a19b9`) e `TK-03-E06 / READY_FOR_P2_REVALIDATION` (`LOTE-023`);
- **P1 revisado:** contrato oficial `npcgen_catalog` `v10`, schema compatível `npcgen-catalog-0.1.json`, extrator `v0.2.0`, conversor `v0.5.0` e `19` testes dedicados em `test_tk06.py` cobrindo os `23` cenários sintéticos obrigatórios;
- **P2:** revalidação estrutural oficial de `/PWServer/gamed/config/world/npcgen.data` (`2.217.119` B, SHA-256 `4217fc2e3a584dddfa1eedeb66b89ba32bb6d4d16c74176ddf8b5fc7243670c4` pré/pós), `37.597` segmentos, `0` resíduos e equivalência exata com o manifesto `R1-V` (`ef81b8d3b26bee9bdd6b2507c5ce6f8bae57f61df6fc39eb18447e0ab641f2c3`);
- **P3 / P4:** piloto determinístico de `10` registros estruturais (`[957, 958, 959, 2826, 32148, 32149, 32150, 32151, 35985, 37142]`, `587` B) executado em processos e diretórios independentes (`pilot_a` vs `pilot_b`) com **`0` divergências** nas `9` dimensões e manifesto `828e71431de5c1deb90710ddae511ccb15ecb758792f00226c003b28e8ff5088`;
- **P5:** expansão integral de `37.596` registros estruturais convertidos (`12.972` `AREA7`, `16.708` `AIGEN`, `2.237` `RESAREA7`, `4.067` `RES`, `1.157` `DYNOBJ10`, `455` `CTRL8`), `10/10` registros do piloto revalidados na expansão e dupla reconstrução binária integral (`A` por segmentos extraídos e `B` por IR convertida + store binário associado, sem reler a fonte) de `2.217.119` B com `0` diferenças byte a byte e SHA-256 `4217fc2e3a584dddfa1eedeb66b89ba32bb6d4d16c74176ddf8b5fc7243670c4`;
- **checkpoint privado sanitizado (`P5`):** `e7f97d948b91c10e4547d4e29f4512a6b96ef7092dedb771c7d4f71284a056b5`;
- **inventário privado acumulado:** `9.556 + 37.596 = 47.152` registros/valores;
- **matriz V01..V10:** `V01 PASS`, `V02 PASS`, `V03 EVIDENCE_ONLY`, `V04 PARTIAL`, `V05..V09 NOT_TESTED`, `V10 PASS`;
- **regressão:** `111` testes do toolkit (`107 PASS`, `0 FAIL`, `4 SKIP` justificados por privilégio/fixtures de links e junctions indisponíveis);
- **preservado:** `111` fórmulas oficiais (`63` asserções), `encoding = UNKNOWN` em `szName[128]`, referências externas `NOT_DECODED` (incluindo `MONSTER_TYPE ↔ MONSTER_ESSENCE`) e todos os documentos históricos de `R1`.

`E06-P6` permanece `PLANNED / NOT_AUTHORIZED_TO_IMPLEMENT` e a consolidação `LOTE-024` aguarda revisão e autorização explícita.
