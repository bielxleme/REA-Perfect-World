# Relatório de Execução — TK-03-E06-R1-V (Validação Empírica da Especificação NPCGen v10)

**Data:** 2026-12-15
**Veredito de R1-V:** **`PASS_EXACT_EOF`**
**Classificação oficial vigente preservada:** `TK-03-E06 / BLOCKED / INDIVIDUAL_SEGMENTATION_UNVERIFIED`
**Baseline verificada:** `D:\Claude\REA-Perfect-World`, branch `main`, `HEAD = a201768c417fd07def24b8264dfbac889fd87400`, tag `v0.1.30-lot022`, inventário privado acumulado `9.556` (inalterado; os segmentos observados nesta validação não foram somados ao inventário oficial), `18` arquivos locais anteriores integralmente preservados.

---

## 1. Identidade, Procedência e Integridade da Fonte Privada
- **Correspondência documental com `E06-P2`:** confirmada pela identidade canônica registrada em `history/TK-03-E06-REPORT.md`, `toolkit/TK03-E06-MANIFEST.json` e proveniência `LAB-007 / L07-02-R2` (`2.217.119` bytes, `version = 10`, SHA-256 `4217fc2e3a584dddfa1eedeb66b89ba32bb6d4d16c74176ddf8b5fc7243670c4`). O caminho privado do host permanece omitido dos artefatos destinados ao Git.
- **Verificações de segurança e integridade:**
  - Arquivo regular (`is_regular_file = true`), `realpath` idêntico e ausência completa de symlinks, junctions ou `FILE_ATTRIBUTE_REPARSE_POINT` em toda a cadeia de diretórios ancestrais (tanto na fonte quanto no destino privado `D:\REA-PW-Lab\evidence\tk03-e06-r1-v\`).
  - **Antes da validação (`PRE_R1_V02`):** `2.217.119` bytes, SHA-256 `4217fc2e3a584dddfa1eedeb66b89ba32bb6d4d16c74176ddf8b5fc7243670c4` (`MATCH`).
  - **Após a validação (`POST_R1_V06`):** `2.217.119` bytes, SHA-256 `4217fc2e3a584dddfa1eedeb66b89ba32bb6d4d16c74176ddf8b5fc7243670c4` (`MATCH`).

---

## 2. Ambiente, Controles de Recursos e Telemetria Observada
- **Ambiente:** Python `3.13.14` nativo no Windows; **zero Docker e zero Ghidra** utilizados.
- **Controles aplicados:** `toolkit.batch.processor.WindowsJob(cpu_percent=25, memory_mb=512, max_processes=8)` + `TerminateJobObject` + guarda preventiva `GlobalMemoryStatusEx` (`>= 2048 MiB` para iniciar, interrupção imediata se `< 1024 MiB`, timeout `900 s`).

| Subetapa controlada | Duração (`s`) | Pico `PeakJobMemoryUsed` (`MiB`) | RAM livre no host antes (`MiB`) | RAM livre no host depois (`MiB`) | Interrupção |
| --- | ---: | ---: | ---: | ---: | --- |
| `R1-V01` (`16` testes sintéticos nos validadores A e B) | `0,3226` | `15,93` | `2.613,2` | `2.602,5` | Nenhuma |
| `R1-V02..V06` (validação empírica, A vs. B, reconstrução, estatísticas) | `1,0695` | `94,23` | `2.218,1` | `2.194,3` | Nenhuma |

---

## 3. Resultados por Subetapa (`R1-V01` a `R1-V07`)
1. **`R1-V01` — Preparação e Testes Sintéticos (`16/16 PASS` antes de abrir a fonte real):**
   - Implementados dois validadores privados independentes em `D:\REA-PW-Lab\evidence\tk03-e06-r1-v\`, sem alterar nenhum arquivo oficial do toolkit:
     - **Validador A (`validator_a.py`):** leitura sequencial com cursor, verificação de limites e capacidade mínima remanescente das regiões posteriores antes de cada leitura/laço.
     - **Validador B (`validator_b.py`):** implementação independente orientada por tabelas declarativas de descritores de campos e slicing indexado por offset, sem consumir a saída de A.
   - Aprovados os `16` cenários sintéticos exigidos (`0,005 s` internos).
2. **`R1-V02` — Cabeçalho de `20` Bytes (`PASS`):**
   - Confirmado `(dwVersion=10, iNumAIGen=12972, iNumResArea=2237, iNumDynObj=1157, iNumNPCCtrl=455)`.
3. **`R1-V03` & `R1-V04` — Segmentação Empírica e Reconciliação Matemática (`PASS`):**
   - Determinados empiricamente **$G = \sum iNumGen = 16.708$** (`min = 0`, `max = 7`, `20` áreas sem filhos) e **$R = \sum iNumRes = 4.067$** (`min = 0`, `max = 7`, `1` área sem filhos), com `0` contadores negativos ou fora de capacidade.
   - Total de **`37.597` segmentos individuais**: `1` `HEADER_V10` (`[0, 20)`), Região 1 `[20, 1.923.512)` (`1.923.492` B = `12.972 × 71 + 16.708 × 60`), Região 2 `[1.923.512, 2.098.806)` (`175.294` B = `2.237 × 42 + 4.067 × 20`), Região 3 `[2.098.806, 2.126.574)` (`27.768` B = `1.157 × 24`), Região 4 `[2.126.574, 2.217.119)` (`90.545` B = `455 × 199`).
   - Identidades confirmadas pós-leitura: $3G + R = 54.191$, $60G + 20R = 1.083.820$, soma total $= 2.217.119$ B, **`final_cursor = 2.217.119`**, **`residual_bytes = 0`**.
4. **`R1-V05` — Concordância Independente A/B e Reconstrução Estrutural (`PASS`):**
   - Validador A (`0,1150 s`) e Validador B (`0,1652 s`) produziram `37.597` segmentos com **`0` divergências** e o mesmo SHA-256 de manifesto estrutural determinístico (`ef81b8d3b26bee9bdd6b2507c5ce6f8bae57f61df6fc39eb18447e0ab641f2c3`).
   - Partição integral verificada (`first_offset = 0`, `0` lacunas, `0` sobreposições, `0` extrapolações, `cobertura = 100,0%`).
   - Reconstrução segmento-a-segmento (leitura individual por `(start_offset, size)` de cada um dos `37.597` segmentos): `2.217.119` bytes, **`0` diferenças byte-a-byte**, SHA-256 `4217fc2e3a584dddfa1eedeb66b89ba32bb6d4d16c74176ddf8b5fc7243670c4` (`100%` idêntico à fonte).
5. **`R1-V06` — Caracterização Estatística Sanitizada (`PASS`, zero strings exportadas):**
   - `szName[128]` (`455` controladores, `58.240` B): `455/455` possuem terminador `NUL`, prefixo não vazio entre `8` e `35` bytes (`0` vazios), e **`0` registros possuem bytes não nulos após o primeiro `NUL`** (`48.064` bytes pós-`NUL` são `0x00`). Nos prefixos, `454/455` contêm bytes `0x80..0xFF` (`1.495` ASCII imprimíveis, `8.226` bytes `0x80..0xFF`, `0` bytes de controle). Decodificação estrita sem erro em `455/455` para `GBK`/`GB18030`, `284/455` para `Big5` e `1/455` para `ASCII`/`UTF-8`; conforme Seção 10, o **encoding permanece classificado como `UNKNOWN`**.
   - Campos descartados por `gs` em RAM possuem dados reais em disco (`AREA7`: `bInitGen != 0` em `12.972`, `bValidOnce != 0` em `6.865`, `dwGenID != 0` em `0`; `RESAREA7`: `bInitGen != 0` em `2.237`, `bValidOnce != 0` em `2.237`, `dwGenID != 0` em `0`), confirmando a obrigatoriedade de preservá-los sem perda.
   - `0` bytes fora de `{0, 1}` nas flags inspecionadas e `168.887/168.887` `float32` finitos (`0` `NaN`, `0` `Inf`, `0` `-0.0`).
6. **`R1-V07` — Matriz de Aceitação e Veredito:**
   - Todos os `10` requisitos da Seção 12 foram satisfeitos, sustentando o veredito **`PASS_EXACT_EOF`**, documentado em [TK03-E06-R1-V-EMPIRICAL-MATRIX.md](../toolkit/TK03-E06-R1-V-EMPIRICAL-MATRIX.md) e [TK03-E06-R1-V-MANIFEST.json](../toolkit/TK03-E06-R1-V-MANIFEST.json), com proposta condicionada de retomada em [TK-03-E06-P2-P5-RESUMPTION-PROPOSAL.md](TK-03-E06-P2-P5-RESUMPTION-PROPOSAL.md).
