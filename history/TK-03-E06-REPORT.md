# TK-03-E06 — NPCGen v10: atualização oficial do toolkit e extração/conversão estrutural privada (`P1..P5`)

**Estado proposto pós-`E06-P5`:** `PARTIAL / PRIVATE_STRUCTURAL_NPCGEN_EXTRACTION_AND_CONVERSION_VALIDATED`
**Estados históricos preservados:**
- `TK-03-E06 / BLOCKED / INDIVIDUAL_SEGMENTATION_UNVERIFIED` (sonda inicial pré-`R1`, `v0.1.30-lot022`);
- `TK-03-E06 / READY_FOR_P2_REVALIDATION` (após recuperação estática `R1-B` e validação empírica `R1-V`, `v0.1.31-lot023`).
**Próxima subetapa (`E06-P6`):** `PLANNED / NOT_AUTHORIZED_TO_IMPLEMENT`.

---

## 1. Baseline e Escopo Executado

- **Baseline verificada:** branch `main`, commit `a9fe15e714d4dcffbdd6426b75dddc0df5bcbf72`, tag anotada `v0.1.31-lot023` (objeto `f6f5fa39c2da63bf3a94e64a49bab80aa5866e37`), working tree inicialmente limpa, inventário privado anterior `9.556`, `111` fórmulas oficiais (`63` asserções) e `738` verificações documentais.
- **Escopo executado sequencialmente:**
  1. Revisão complementar do contrato oficial `E06-P1` (`toolkit/schemas/npcgen-catalog-0.1.json`, `toolkit/extraction/npcgen.py` `v0.2.0`, `toolkit/conversion/data_converter.py` `v0.5.0`, `toolkit/tests/test_tk06.py`) preservando compatibilidade retroativa com a API `0.1` anterior;
  2. Aprovação integral da suíte sintética oficial antes de qualquer abertura da fonte privada (`111` testes totais: `107 PASS, 0 FAIL, 4 SKIP`);
  3. `E06-P2` — Revalidação estrutural da fonte privada única pelo extrator oficial;
  4. `E06-P3` — Piloto A (`10` registros estruturais determinísticos cobrindo as `4` regiões e os `6` tipos estruturais com hierarquias completas);
  5. `E06-P4` — Piloto B independente em processo separado e diretório isolado, com comparação em `9` dimensões (`0` divergências);
  6. `E06-P5` — Expansão integral (`37.597` segmentos / `37.596` registros estruturais convertidos) e dupla reconstrução binária integral (`A` e `B`) de `2.217.119` bytes com `0` diferenças byte a byte.

Não foram abertos `gs`, Ghidra, Docker, VM, VMDK, outras fontes privadas ou artefatos privados de `R1`. Nenhum byte proprietário, nome original (`szName`), IR privada ou caminho pessoal do host foi incluído no repositório Git.

---

## 2. Alterações no Contrato Oficial e Testes Sintéticos (`E06-P1` Revisado)

- **Layout estrito `NPCGen v10` implementado conforme `TK03-E06-R1-B05-NPCGEN-V10-SPEC.md`:**
  - `HEADER_V10`: `20` B (`dwVersion == 10`, `iNumAIGen`, `iNumResArea`, `iNumDynObj`, `iNumNPCCtrl`);
  - Região 1: `NPCGENFILEAREA7` (`71` B, `iNumGen` `int32 LE` em `+4`) seguido por `iNumGen × NPCGENFILEAIGEN` (`60` B);
  - Região 2: `NPCGENFILERESAREA7` (`42` B, `iNumRes` `int32 LE` em `+20`) seguido por `iNumRes × NPCGENFILERES` (`20` B);
  - Região 3: `iNumDynObj × NPCGENFILEDYNOBJ10` (`24` B);
  - Região 4: `iNumNPCCtrl × NPCGENFILECTRL8` (`199` B).
- **Identificadores e hierarquia:** cada registro estrutural (`segment_index` `1..37596`) recebe identificador determinístico global `npcgen:<STRUCTURAL_TYPE>:<segment_index:06d>`, independente da posição no piloto, preservando `parent_segment_index`, `child_local_index`, `expected_child_count`, `source_offset`, `end_offset`, `source_size` e `segment_sha256`.
- **Preservação binária sem normalização:**
  - Padrões binários exatos IEEE-754 `float32` (`bits_u32` + `float32_value`, preservando `-0.0`, subnormais, `±Inf` e `NaN` com payload exato);
  - Flags em `uint8` bruto (`0..255`), sem coerção booleana silenciosa;
  - Campos descartados em RAM por `CNPCGenMan::Load` (`bInitGen`, `bValidOnce`, `dwGenID` em `AREA7` e `RESAREA7`) integralmente preservados sob `file_only_discarded_by_gs`;
  - `szName[128]` preservado nos `128` bytes exatos (incluindo terminador `NUL`, ausência de `NUL` e bytes posteriores ao `NUL`), mantendo `encoding = "UNKNOWN"`;
  - Unidades marcadas como `UNPROVEN_RAW_STORED_VALUE` e todas as referências externas mantidas em `references.state = "NOT_DECODED"`.
- **Suíte sintética oficial executada antes de abrir a fonte:** `111` testes (`107 PASS, 0 FAIL, 4 SKIP`), incluindo `6` testes originais preservados em `TestTk06SyntheticContracts` e `9` novos métodos em `TestTk06OfficialV10Contracts` cobrindo todos os `23` cenários obrigatórios (versão incorreta, cabeçalho truncado, contadores principais/internos negativos ou excessivos, áreas com `0` e múltiplos filhos, truncamentos nas `4` regiões, extrapolação de limites, bytes residuais, hierarquias parciais/órfãs, estabilidade de IDs entre piloto e expansão, strings sem `NUL` e com bytes não textuais/pós-`NUL`, flags fora de `{0,1}`, `float32` especiais, campos descartados/opacos, reconstruções `A` e `B`, detecção de corrupção/ausência em IR e pack binário, determinismo, validação de schema `npcgen-catalog-0.1.json` e prioridades/recusa de ampliação na seleção do piloto).

---

## 3. Integridade da Fonte e Revalidação Estrutural (`E06-P2`)

A fonte privada única autorizada (`/PWServer/gamed/config/world/npcgen.data`, `2.217.119` bytes, `version = 10`, SHA-256 `4217fc2e3a584dddfa1eedeb66b89ba32bb6d4d16c74176ddf8b5fc7243670c4`) foi validada como arquivo regular sem symlinks, junctions ou reparse points **antes e depois** de `P2`, `P3`, `P4` e `P5`, mantendo tamanho e SHA-256 `100%` idênticos em todas as verificações.

Em `E06-P2`, `NpcgenExtractor.probe_v10` confirmou:

| Região / Tipo Estrutural | Intervalo de Bytes | Tamanho Total (B) | Contagem de Segmentos |
|---|---|---:|---:|
| Cabeçalho — `HEADER_V10` (`20` B) | `[0, 20)` | `20` | `1` |
| Região 1 — `NPCGENFILEAREA7` (`71` B) + `NPCGENFILEAIGEN` (`60` B) | `[20, 1923512)` | `1.923.492` | `12.972` áreas + `16.708` gerações (`G = 16.708`) |
| Região 2 — `NPCGENFILERESAREA7` (`42` B) + `NPCGENFILERES` (`20` B) | `[1923512, 2098806)` | `175.294` | `2.237` áreas + `4.067` recursos (`R = 4.067`) |
| Região 3 — `NPCGENFILEDYNOBJ10` (`24` B) | `[2098806, 2126574)` | `27.768` | `1.157` objetos dinâmicos |
| Região 4 — `NPCGENFILECTRL8` (`199` B) | `[2126574, 2217119)` | `90.545` | `455` controladores |
| **Total do arquivo** | **`[0, 2217119)`** | **`2.217.119`** | **`37.597` segmentos (`37.596` registros estruturais)** |

- **Cobertura:** `100,0%`, cursor final `2.217.119`, `residual_bytes = 0`.
- **Equivalência com `R1-V`:** o hash canônico do manifesto estrutural produzido pelo extrator oficial coincidiu bit a bit com `R1-V`: `ef81b8d3b26bee9bdd6b2507c5ce6f8bae57f61df6fc39eb18447e0ab641f2c3`.

---

## 4. Piloto A (`E06-P3`) e Repetição Independente Piloto B (`E06-P4`)

- **Critério determinístico de seleção (`<= 10` registros estruturais, hierarquias completas):**
  - Na fonte real, não existe nenhuma área de recursos com `iNumRes == 2` (`0` ocorrências; o menor `iNumRes >= 2` é `3`, exigindo `1 + 3 = 4` registros). Assim, incluir simultaneamente `R1(0) [1] + R1(2) [3] + R2(0) [1] + R2(3) [4] + R3 [1] + R4 [1]` exigiria `11 > 10` registros.
  - Sem ampliar o limite de `10` registros e sem truncar filhos, o seletor determinístico escolheu `priority_2_both_multi_plus_r1_zero` com exatos **`10` registros estruturais** (`587` bytes), cobrindo todas as `4` regiões, todos os `6` tipos estruturais, área sem filhos (`seg 2826`, `iNumGen = 0`), áreas com múltiplos filhos tanto em criaturas (`seg 957` + filhos `958, 959`, `iNumGen = 2`) quanto em recursos (`seg 32148` + filhos `32149, 32150, 32151`, `iNumRes = 3`), objeto dinâmico (`seg 35985`) e controlador (`seg 37142`).
- **Resultados de `P3` e `P4` (processos separados e diretórios independentes `pilot_a/` e `pilot_b/`):**
  - `pilot_a_manifest_sha256 == pilot_b_manifest_sha256 == 828e71431de5c1deb90710ddae511ccb15ecb758792f00226c003b28e8ff5088`;
  - `extraction_result_hash`: `83da9304cf3a1d41aa67be951a9339be4c56bd0a2ddddffc91fadf50b8041fda`;
  - `converted_result_hash`: `2b385fc475f46fa8a6bd00214af0b7d1ce52bdbd93f2834c40097cee97bc071b`;
  - Reconstrução dos segmentos selecionados (`587` B) idêntica nos mecanismos `A` e `B`: `3ac8c44247a811ab81fbd21483f49d80908d219a925fcae40b1b98b0588c9205`;
  - **`divergences_count = 0`** nas `9` dimensões comparadas (identificadores, hierarquias, offsets, tamanhos, bytes preservados, IRs canônicas, hashes, manifestos e reconstruções).

---

## 5. Expansão Integral (`E06-P5`), Dupla Reconstrução e Contabilização Oficial

- **Extração e conversão integral:** `37.597` segmentos processados (`1` cabeçalho + `37.596` registros estruturais convertidos e validados contra `npcgen-catalog-0.1.json`), `0` identificadores duplicados, `10/10` registros do piloto revalidados contra a expansão com **`0` divergências**.
  - `extraction_result_hash`: `b2cfe638d8f3e34cc1d4c7c08080eea92dddce08e4f39615410237a72d528249`;
  - `converted_result_hash`: `12c19d129db1a6efdc72d971ea61dc9782ccf9561e950c4dc17f62fa34107b7a`;
  - `private_checkpoint_sha256`: `e7f97d948b91c10e4547d4e29f4512a6b96ef7092dedb771c7d4f71284a056b5`.
- **Distinção rigorosa dos mecanismos de reconstrução (sem releitura da fonte original):**
  - **Mecanismo A (reconstrução por segmentos brutos extraídos):** `2.217.119` bytes, `0` diferenças byte a byte, SHA-256 `4217fc2e3a584dddfa1eedeb66b89ba32bb6d4d16c74176ddf8b5fc7243670c4` (`VALIDATED`, `0,0718 s`);
  - **Mecanismo B (reconstrução a partir da IR convertida e de seu store binário indexado associado, com verificação cruzada bit a bit do reempacotamento dos campos da IR):** `2.217.119` bytes, `0` diferenças byte a byte, SHA-256 `4217fc2e3a584dddfa1eedeb66b89ba32bb6d4d16c74176ddf8b5fc7243670c4` (`VALIDATED`, `1,8226 s`);
  - **Mecanismo C (serialização semântica futura sem artefatos binários preservados):** **`NOT_PROVEN`**, fora do escopo estrutural atual.
- **Contabilização oficial compatível com `E02..E05`:**
  - Inventário privado anterior: `9.556` registros/valores;
  - Novos registros estruturais individuais convertidos em `E06-P5`: **`37.596`** (`12.972` áreas de criaturas + `16.708` entradas de geração + `2.237` áreas de recursos + `4.067` entradas de recursos + `1.157` objetos dinâmicos + `455` controladores; excluídos cabeçalho, campos individuais, cópias dos pilotos, reconstruções, manifestos e registros investigativos de `R1-V`);
  - **Novo inventário privado acumulado:** **`47.152`** registros/valores.

---

## 6. Recursos Observados (Perfil Econômico — `WindowsJob`) e Inventário Sanitizado de Saídas

Todas as execuções ocorreram com `1` agente, sequencialmente, sem subagentes, sem paralelismo, sem Docker e sem Ghidra, sob `WindowsJob` (`25%` CPU, `512 MiB` RAM agregada, `TerminateJobObject`, timeout `900 s`, guarda de RAM física livre do host `>= 2.048 MiB` para iniciar e corte `< 1.024 MiB`):

| Operação Controlada | Duração do Job (s) | Pico de RAM no Job (MiB) | RAM Livre no Host Min/Pós (MiB) | Status |
|---|---:|---:|---:|---|
| Suíte sintética completa (`111` testes) | `26,4951` | `136,66` | `3.010,5` / `3.055,2` | `PASS` |
| `E06-P2` — Revalidação estrutural | `0,4673` | `60,77` | `2.831,1` / `2.876,9` | `PASS` |
| `E06-P3` — Piloto A (`10` registros) | `1,0891` | `80,56` | `4.180,3` / `4.230,9` | `PASS` |
| `E06-P4` — Piloto B + comparação `9` dimensões | `1,0860` | `81,17` | `2.985,9` / `3.043,8` | `PASS` |
| `E06-P5` — Expansão integral + reconstruções `A` e `B` | `12,5002` | `271,65` | `2.764,8` / `3.355,1` | `PASS` |

- **Artefatos privados produzidos fora do Git (`<private-evidence-root>/tk03-e06-p2-p5/`, sem sobrepor `tk03-e06-r1-v`):** `p2_revalidation/manifest.json`, `pilot_a/` e `pilot_b/` (`store/segments/header_v10.bin`, `store/segments/records.pack`, `structural_extraction.json`, `converted_ir.json`, `reconstructed_selected_a.bin`, `reconstructed_selected_b.bin`, `manifest.json`), `p4_comparison/comparison_report.json`, `expansion/` (`store/segments/header_v10.bin` `20` B, `store/segments/records.pack` `2.217.099` B, `structural_extraction.json`, `converted_ir.json`, `reconstructed_full_a.bin` `2.217.119` B, `reconstructed_full_b.bin` `2.217.119` B, `manifest.json`), `checkpoints/` (`p2.json`, `p3.json`, `p4.json`, `p5_sanitized_checkpoint.json`) e `logs/` (`5` registros de telemetria `WindowsJob`).

---

## 7. Limitações Preservadas e Registro Histórico da Sonda Inicial

- **Limitações mantidas:** todas as referências externas (`dwID`, `idTemplate`, `dwDynObjID`, `iPathID`, `idCtrl`/`idController`) e `MONSTER_TYPE ↔ MONSTER_ESSENCE` permanecem `NOT_DECODED`; `szName[128]` permanece com `encoding = UNKNOWN`; unidades temporais, angulares e de escala permanecem `UNPROVEN_RAW_STORED_VALUE`; `V05..V09` permanecem `NOT_TESTED`; o sistema funcional de geração `NPCGen` no jogo não está implementado; `E06-P6` permanece `PLANNED / NOT_AUTHORIZED_TO_IMPLEMENT` (ver [TK-03-E06-P6-PRELIMINARY-PLAN.md](TK-03-E06-P6-PRELIMINARY-PLAN.md)).
- **Registro histórico preservado da sonda inicial (`v0.1.30-lot022`):** na primeira execução pré-`R1`, `E06-P1` entregou o contrato inicial e `6` testes sintéticos e `E06-P2` validou apenas o cabeçalho de `20` B (`0,211284 s`, checkpoint privado `f028df3ebed5165c275a67dc0d069f4953a71b6164fb6883a2ffea14b39a19b9`), interrompendo antes de `P3..P5` com `BLOCKED / INDIVIDUAL_SEGMENTATION_UNVERIFIED` e inventário `9.556` até que a trilha `TK-03-E06-R1` (`LOTE-023`) comprovasse estática e empiricamente o layout `v10`.
