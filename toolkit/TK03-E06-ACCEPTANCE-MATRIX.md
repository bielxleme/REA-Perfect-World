# TK-03-E06 — Matriz de aceite V01–V10

**Classificação proposta pós-`E06-P5`:** `PARTIAL / PRIVATE_STRUCTURAL_NPCGEN_EXTRACTION_AND_CONVERSION_VALIDATED`

## Avaliação da implementação oficial (`E06-P1` revisado + `E06-P2..P5`)

| Critério | Resultado | Evidência e limite comprovado |
|---|---|---|
| V01 Integridade | `PASS` | Fonte privada única (`/PWServer/gamed/config/world/npcgen.data`, `2.217.119` B, SHA-256 `4217fc2e3a584dddfa1eedeb66b89ba32bb6d4d16c74176ddf8b5fc7243670c4`) verificada como arquivo regular sem symlinks/junctions/reparse points, com SHA-256 idêntico antes e depois de `P2`, `P3`, `P4` e `P5`; reconstruções integrais `A` (segmentos brutos extraídos) e `B` (IR convertida + artefato binário indexado associado, sem reler a fonte) com `2.217.119` B, `0` diferenças byte a byte e SHA-256 idêntico ao original. |
| V02 Estrutural | `PASS` | Expansão integral `E06-P5` validada com `100,0%` de cobertura (`37.597` segmentos totais = `1` cabeçalho `HEADER_V10` de `20` B + `37.596` registros estruturais individuais nas `4` regiões: `12.972` `NPCGENFILEAREA7`, `16.708` `NPCGENFILEAIGEN`, `2.237` `NPCGENFILERESAREA7`, `4.067` `NPCGENFILERES`, `1.157` `NPCGENFILEDYNOBJ10`, `455` `NPCGENFILECTRL8`), `0` lacunas, `0` sobreposições, `0` bytes residuais no `EOF`, manifesto estrutural idêntico a `R1-V` (`ef81b8d3b26bee9bdd6b2507c5ce6f8bae57f61df6fc39eb18447e0ab641f2c3`), piloto independente `P3 == P4` (`0` divergências em `9` dimensões) e `10/10` registros do piloto revalidados na expansão. |
| V03 Referencial | `EVIDENCE_ONLY` | Índices estruturais internos (`segment_index`, `parent_segment_index`, `child_local_index`) distinguidos dos IDs brutos do arquivo; todas as referências externas (`dwID`, `idTemplate`, `dwDynObjID`, `iPathID`, `idCtrl`/`idController`) e a relação `MONSTER_TYPE ↔ MONSTER_ESSENCE` permanecem estritamente `NOT_DECODED`, sem resolução por igualdade numérica. |
| V04 Semântico | `PARTIAL` | Layout binário `v10`, tamanhos (`20`/`71`/`60`/`42`/`20`/`24`/`199` B) e nomes/tipos de campos serializados de `CNPCGenMan::Load` comprovados e preservados sem normalização (incluindo bits IEEE-754 `float32`, flags em `uint8` bruto, `szName[128]` bruto e campos descartados pelo carregador `bInitGen`, `bValidOnce`, `dwGenID`); permanecem `UNKNOWN`/`UNVERIFIED` o encoding textual de `szName[128]`, as unidades temporais/angulares/escala (`UNPROVEN_RAW_STORED_VALUE`) e a semântica original de ferramentas dos campos descartados. |
| V05 Matemático | `NOT_TESTED` | Nenhuma fórmula ou regra matemática de geração/spawn foi inferida (`mathematics = null` na validação de `npcgen_catalog`); as `111` fórmulas oficiais e `63` asserções permanecem inalteradas. |
| V06 Funcional | `NOT_TESTED` | Sem execução de cliente, servidor `gs` ou VM; o sistema funcional de geração `NPCGen` do jogo não foi implementado. |
| V07 Visual | `NOT_TESTED` | Sem recurso visual autorizado. |
| V08 Dinâmico | `NOT_TESTED` | Sem investigação em runtime autorizada. |
| V09 Comparativo | `NOT_TESTED` | Sem execução comparativa contra PW Reference. |
| V10 Regressão | `PASS` | Suíte completa do toolkit aprovada com `111` testes (`107 PASS, 0 FAIL, 4 SKIP` justificados, incluindo `19` testes dedicados a `TK-06` cobrindo os `23` cenários sintéticos obrigatórios), mais `validate-docs.mjs`, `test-formulas.mjs` (`63` asserções), validação de schemas JSON, `compileall`, `git diff --check` e varredura de privacidade (`0` ocorrências). |

As rejeições de versão incorreta, contadores negativos/excessivos, truncamentos, extrapolação de limites, bytes residuais, hierarquias parciais/órfãs, corrupção de IR/pack binário, referências resolvidas por suposição e conversão não determinística permanecem controles suplementares do contrato oficial, sem redefinir `V01..V10`.

---

## Registro histórico preservado — Fase bloqueada inicial (`v0.1.30-lot022`)

| Critério | Resultado histórico | Limite da evidência na sonda inicial |
|---|---|---|
| V01 Integridade | `PASS` | tamanho e SHA-256 do único arquivo autorizado; leitura por descritor e regular-file check |
| V02 Estrutural | `PARTIAL` | cabeçalho de 20 B validado; entradas individuais e restante do formato não delimitados antes de `R1` |
| V03 Referencial | `EVIDENCE_ONLY` | nenhuma referência externa foi resolvida; `NOT_DECODED` preservado |
| V04 Semântico | `EVIDENCE_ONLY` | não havia semântica de campos além do cabeçalho comprovado antes de `R1-B` |
| V05..V09 | `NOT_TESTED` | sem regras matemáticas, runtime, visual ou comparação autorizadas |
| V10 Regressão | `PASS` | 98 testes do toolkit na ocasião: 93 PASS, 0 FAIL, 5 SKIP justificados |
