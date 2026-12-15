# TK-03-E06-R1-V — Matriz de Validação Empírica (`GAP-01`..`GAP-09` e `V01`..`V10`)

**Veredito empírico de R1-V:** `PASS_EXACT_EOF`
**Classificação oficial de E06 preservada até revisão:** `TK-03-E06 / BLOCKED / INDIVIDUAL_SEGMENTATION_UNVERIFIED`

---

## 1. Resumo das Contagens, Regiões, Reconciliação Matemática e Testes Sintéticos

### 1.1 Testes Sintéticos Prévios (`R1-V01` — executados antes da abertura da fonte real)
- **`16/16` casos aprovados** (`0` falhas, `0` erros) nos validadores independentes **A** (cursor sequencial) e **B** (descritores declarativos de campos + slicing por offset): versão incorreta, cabeçalho truncado, contadores principais negativos, contadores internos negativos, contadores excessivos, áreas sem filhos, áreas com múltiplos filhos, registros truncados nas 4 regiões, extrapolação de fronteira, bytes residuais, `szName[128]` sem `NUL`, bytes não textuais/pós-`NUL`, flags fora de `{0,1}`, padrões especiais `float32` (`-0.0`, `sNaN`, `qNaN`, `±Inf`, subnormal), partição/reconstrução integral e determinismo `A == B`.

### 1.2 Regiões e Contagens Observadas na Fonte Real (`2.217.119` B)

| Região / Tipo estrutural | Offset inicial | Offset final exclusivo | Extensão (`B`) | Quantidade | Observações empíricas |
| --- | ---: | ---: | ---: | ---: | --- |
| Cabeçalho (`HEADER_V10`) | `0` | `20` | `20` | `1` | `(10, 12972, 2237, 1157, 455)` |
| Região 1 — Criaturas (`AREA7` + `AIGEN`) | `20` | `1.923.512` | `1.923.492` | `12.972` pais + `16.708` filhos | `iNumGen` $\in [0, 7]$, `20` áreas com `0` filhos (`12.972 × 71 + 16.708 × 60`) |
| Região 2 — Recursos (`RESAREA7` + `RES`) | `1.923.512` | `2.098.806` | `175.294` | `2.237` pais + `4.067` filhos | `iNumRes` $\in [0, 7]$, `1` área com `0` filhos (`2.237 × 42 + 4.067 × 20`) |
| Região 3 — Objetos dinâmicos (`DYNOBJ10`) | `2.098.806` | `2.126.574` | `27.768` | `1.157` | `1.157 × 24` B |
| Região 4 — Controladores (`CTRL8`) | `2.126.574` | `2.217.119` | `90.545` | `455` | `455 × 199` B |
| **Total particionado** | **`0`** | **`2.217.119`** | **`2.217.119`** | **`37.597` segmentos** | **Cobertura `100,0%`, `0` gaps, `0` overlaps, `0` bytes residuais** |

- **Reconciliação matemática pós-leitura (`R1-V04`):**
  - $G = \sum iNumGen = 16.708$; $R = \sum iNumRes = 4.067$
  - $3G + R = 3 \times 16.708 + 4.067 = 54.191$ (`MATCH` exato)
  - $60G + 20R = 1.002.480 + 81.340 = 1.083.820$ (`MATCH` exato)
  - $20 + 12.972 \times 71 + 60G + 2.237 \times 42 + 20R + 1.157 \times 24 + 455 \times 199 = 2.217.119$ (`MATCH` exato)
- **Concordância independente A/B e reconstrução (`R1-V05`):**
  - `37.597` segmentos idênticos (`0` divergências); SHA-256 do manifesto estrutural determinístico idêntico em A e B (`ef81b8d3b26bee9bdd6b2507c5ce6f8bae57f61df6fc39eb18447e0ab641f2c3`).
  - Reconstrução estrutural segmento-a-segmento: `2.217.119` B, `0` diferenças byte-a-byte, SHA-256 `4217fc2e3a584dddfa1eedeb66b89ba32bb6d4d16c74176ddf8b5fc7243670c4` (`100%` idêntico à fonte).

---

## 2. Reavaliação Individual de `GAP-01`..`GAP-09` (`R1-V07`)

| Lacuna | Evidência estática (`R1-B`) | Compatibilidade empírica da segmentação (`R1-V`) | Verificação dos campos | Semântica ainda desconhecida | Limitações remanescentes | Estado após `R1-V` |
| --- | --- | --- | --- | --- | --- | --- |
| `GAP-01` (Ordem das 4 seções) | Sequência linear de `fread` em `CNPCGenMan::Load` (`0x081f83a4`) | Partição contígua `[0..20..1923512..2098806..2126574..2217119]` com `A == B` | Fronteiras entre as 4 regiões validadas sem lacunas/sobreposições | Nenhuma quanto à ordem estrutural em v10 | Comprovada empiricamente apenas para `version == 10` | `EMPIRICALLY_VERIFIED_V10` |
| `GAP-02` (Conjuntos de criaturas) | `NPCGENFILEAREA7` (`71` B) + `NPCGENFILEAIGEN` (`60` B) | `12.972` áreas + `G = 16.708` filhos = `1.923.492` B exatos | `iNumGen` $\in [0,7]$ (`0` negativos); flags em `{0,1}`; `float32` `100%` finitos; `bInitGen!=0` (`12.972`) e `bValidOnce!=0` (`6.865`) presentes no disco | Significado de enums (`iType`, `iNPCType`, `iGroupType`, `iLoopType`, `iSpeedFlag`), unidades de tempo, uso no editor de `bInitGen`/`bValidOnce`/`dwGenID` e vínculo externo de `dwID`/`iPathID`/`idCtrl` | Exige preservação bruta dos campos descartados por `gs` | `SEGMENTATION_VERIFIED_SEMANTICS_PARTIAL` |
| `GAP-03` (Conjuntos de recursos) | `NPCGENFILERESAREA7` (`42` B) + `NPCGENFILERES` (`20` B) | `2.237` áreas + `R = 4.067` filhos = `175.294` B exatos | `iNumRes` $\in [0,7]$ (`0` negativos); flags em `{0,1}`; `float32` finitos; `bInitGen!=0` e `bValidOnce!=0` em `2.237` áreas | Significado de `iResType`, vínculo externo de `idTemplate`/`idCtrl`, convenção angular de `dir[2]`/`rad` e unidade de `dwRefreshTime` | Exige preservação bruta dos campos descartados por `gs` | `SEGMENTATION_VERIFIED_SEMANTICS_PARTIAL` |
| `GAP-04` (Entradas dinâmicas) | `NPCGENFILEDYNOBJ10` (`24` B em `v >= 10`) | `1.157 × 24 = 27.768` B exatos | `vPos[3]` finitos; `dir[2]`, `rad`, `idController`, `scale` delimitados em `24` B | Tabela alvo de `dwDynObjID`, convenção de `dir[2]`/`rad` e escala real de `scale` (padrão `0x10` em `v <= 9`) | Semântica funcional/visual fora do escopo de `R1-V` | `SEGMENTATION_VERIFIED_SEMANTICS_PARTIAL` |
| `GAP-05` (Controladores e gatilhos) | `NPCGENFILECTRL8` (`199` B em `v >= 8`) | `455 × 199 = 90.545` B fechando em `2.217.119` B | Flags em `{0,1}`; `ActiveTime`/`StopTime` (`24` B cada) e `iActiveTimeRange` delimitados | Encoding exato de `szName[128]` (`UNKNOWN`), diferença operacional `id` vs. `iControllerID` e interpretação de calendário/tempo | Strings não devem ser re-encodadas sem preservação de bytes | `SEGMENTATION_VERIFIED_SEMANTICS_PARTIAL` |
| `GAP-06` (Subestruturas aninhadas e cardinalidades) | Contadores `int32` `iNumGen` (`+4`) e `iNumRes` (`+20`); `NPCCTRLTIME` (`24` B) | $G = 16.708$, $R = 4.067$, $3G + R = 54.191$, `20` e `1` áreas com `0` filhos | `0` contadores negativos ou excessivos; hierarquia pai-filho idêntica entre A e B | Semântica de `iWeek`/`iMouth` em `NPCCTRLTIME` | Validado em `world/npcgen.data` v10 | `EMPIRICALLY_VERIFIED_V10` |
| `GAP-07` (Alinhamento, padding e strings) | Structs packed (`1` B alignment, `0` padding); `strncpy(..., 128)` | `37.597` segmentos packed sem padding; `455/455` `szName[128]` com `NUL` (`8..35` B) e cauda `100%` `0x00` | `454/455` prefixos possuem bytes `0x80..0xFF`; `GBK`/`GB18030` decodificam `455/455` sem erro (`ASCII`/`UTF-8`: `1/455`) | **Encoding de `szName[128]` permanece `UNKNOWN`** (decodificação sem erro não basta como prova definitiva) | Tratar `szName[128]` como bytes brutos preservados | `SEGMENTATION_VERIFIED_ENCODING_UNKNOWN` |
| `GAP-08` (Avanço de cursor e `EOF`) | `CNPCGenMan::Load` avança por `fread` sem checar retorno nem `EOF` | `cursor_final == 2.217.119`, `residual_bytes == 0`, reconstrução byte-a-byte idêntica | Cobertura `100,0%` verificada pelos validadores A e B | Nenhuma quanto ao fechamento binário da fonte | O extrator oficial do toolkit deve continuar exigindo `EOF` exato (mais rigoroso que `gs`) | `EMPIRICALLY_VERIFIED_EXACT_EOF` |
| `GAP-09` (Compatibilidade de versão) | `cmp dwVersion, 10; jbe` com ramos `<=5..>=10` | Cabeçalho real `dwVersion == 10` validado integralmente até `EOF` | Ramo `v == 10` confirmado empiricamente | Comportamento empírico de arquivos `v1..v9` | Extrator do toolkit deve aceitar exclusivamente `version == 10` salvo nova autorização | `EMPIRICALLY_VERIFIED_V10_ONLY` |

---

## 3. Avaliação `V01`..`V10` (Preservando Definições Oficiais de `TK03-E06-ACCEPTANCE-MATRIX.md`)

> **Nota:** Esta tabela registra a avaliação empírica alcançada em `R1-V` como subsídio para revisão. A matriz oficial `toolkit/TK03-E06-ACCEPTANCE-MATRIX.md` permanece inalterada nesta execução conforme Seção 12 e Seção 14.

| Critério oficial | Estado oficial vigente (`E06`) | Avaliação após `R1-V` (proposta para revisão) | Fundamentação e limite da evidência |
| --- | --- | --- | --- |
| `V01 Integridade` | `PASS` | `PASS` | Tamanho (`2.217.119` B), regular-file, ausência de symlinks/reparse points e SHA-256 (`4217fc2e...`) confirmados antes e depois |
| `V02 Estrutural` | `PARTIAL` | `PASS` *(candidato comprovado em R1-V)* | `37.597` segmentos delimitados (`100,0%` cobertura, `0` gaps, `0` overlaps, `0` bytes residuais, concordância `A == B` `ef81b8d3...` e reconstrução segmento-a-segmento com SHA-256 idêntico) |
| `V03 Referencial` | `EVIDENCE_ONLY` | `EVIDENCE_ONLY` | Nenhuma referência externa (`dwID`, `idTemplate`, `dwDynObjID`, `iPathID`, `idCtrl`) foi resolvida ou inferida; `NOT_DECODED` integralmente preservado |
| `V04 Semântico` | `EVIDENCE_ONLY` | `PARTIAL` *(ou `EVIDENCE_ONLY` caso mantido contrato puramente opaco)* | Tipos primitivos, offsets packed, contadores internos `iNumGen`/`iNumRes` e campos descartados em RAM comprovados; encoding de `szName[128]` (`UNKNOWN`) e semântica funcional/unidades permanecem `NOT_DECODED` |
| `V05 Matemático` | `NOT_TESTED` | `NOT_TESTED` | A reconciliação $3G + R = 54.191$ / $2.217.119$ B é aritmética complementar de extensão binária e **não** representa validação de fórmulas do jogo |
| `V06 Funcional` | `NOT_TESTED` | `NOT_TESTED` | Sem execução de cliente, servidor ou VM |
| `V07 Visual` | `NOT_TESTED` | `NOT_TESTED` | Sem recurso visual autorizado |
| `V08 Dinâmico` | `NOT_TESTED` | `NOT_TESTED` | Sem investigação em runtime autorizada |
| `V09 Comparativo` | `NOT_TESTED` | `NOT_TESTED` | Sem comparação funcional com PW Reference |
| `V10 Regressão` | `PASS` | `PASS` | `98` testes oficiais do toolkit (`94 PASS, 0 FAIL, 4 SKIP`), `63` asserções matemáticas, validações documentais e `16/16` testes sintéticos privados de `R1-V01` aprovados |
