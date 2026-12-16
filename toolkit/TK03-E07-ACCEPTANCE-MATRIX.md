# TK-03-E07 — Matriz de aceite V01–V10

**Classificação proposta pós-`E07-P5`:** `PARTIAL / PRIVATE_STRUCTURAL_AIPOLICY_EXTRACTION_AND_CONVERSION_VALIDATED`

| Critério | Resultado | Evidência e limite comprovado |
|---|---|---|
| V01 Integridade | `PASS` | `/PWServer/gamed/config/aipolicy.data` (`231.898` B, SHA-256 `e4a0d4eabf6a9b02dfae1567978d37562d62ebc2055a5f36047989d7b487d3d6`) e `/PWServer/gamed/gs` (`135.643.138` B, SHA-256 `812ced58a8be6f3578979421dddb6a7d8a95049a3ae0ee8ce1b79fca830e7c8e`, inspeção estática `P1`) verificados antes e depois como arquivos regulares sem symlinks/reparse points; reconstruções integrais `A` e `B` com `231.898` B, `0` diferenças byte a byte e SHA-256 idêntico ao original. |
| V02 Estrutural | `PASS` | Cobertura integral de `100,0%` com `EOF` exato (`0` resíduos, `0` lacunas/sobreposições): `3.377` segmentos = `1` cabeçalho `HEADER_V0` (`uVersion = 0`, `iNumPolicy = 293`) + `3.376` registros estruturais (`293` políticas-raiz `AIPOLICY_POLICY` + `3.083` registros subordinados: `1.022` `AIPOLICY_TRIGGER` com `1.153` nós de árvore de condições embutidos e `2.061` `AIPOLICY_OPERATION`), piloto `P3 == P4` (`0` divergências em `9` dimensões) e `201/201` registros do piloto revalidados na expansão `P5`. |
| V03 Referencial | `EVIDENCE_ONLY` | Hierarquia interna (`policy_root` → `trigger` → `operation` + árvore recursiva de condições) preservada; referências externas (`uID` da política ↔ `MONSTER_ESSENCE`, `uSkill`, `O_ACTIVE_CONTROLLER.uID` ↔ controladores de `npcgen.data`) permanecem estritamente `NOT_DECODED`. |
| V04 Semântico | `PARTIAL` | Tipos, enumerações DWARF (`_e_condition`, `_e_operation`, `_e_target`, `_e_occupation`) e tamanhos binários comprovados a partir de `policy.cpp`, preservando bits IEEE-754 `float32`, flags `uint8`, padding de `3` B em `O_ACTIVE_CONTROLLER` v1 e buffers `szName[128]` / `O_TALK_TEXT` com `encoding = UNKNOWN`; semântica funcional e unidades de temporizadores permanecem brutas. |
| V05 Matemático | `NOT_TESTED` | Nenhuma fórmula matemática foi inferida (`mathematics = null`); as `111` fórmulas oficiais (`63` asserções) permanecem intactas. |
| V06 Funcional | `NOT_TESTED` | Sem execução de cliente, servidor `gs` ou VM; o motor de IA do jogo não foi implementado. |
| V07 Visual | `NOT_TESTED` | Sem recurso visual autorizado. |
| V08 Dinâmico | `NOT_TESTED` | Sem investigação em runtime autorizada. |
| V09 Comparativo | `NOT_TESTED` | Sem comparação em execução contra PW Reference. |
| V10 Regressão | `PASS` | Suíte completa do toolkit aprovada com `116` testes (`112 PASS, 0 FAIL, 4 SKIP` justificados), além de `validate-docs.mjs`, `test-formulas.mjs`, validação de schemas JSON, `compileall`, `git diff --check` e varredura de privacidade (`0` ocorrências). |
