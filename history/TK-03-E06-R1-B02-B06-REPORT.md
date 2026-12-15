# Relatório Consolidado — TK-03-E06-R1-B02..B06 (Análise Estática Direcionada de `CNPCGenMan` em `gs`)

**Data:** 2026-12-15
**Classificação vigente preservada:** `TK-03-E06 / BLOCKED / INDIVIDUAL_SEGMENTATION_UNVERIFIED`
**Resultado objetivo de R1-B02..B06:** `STATIC_SPECIFICATION_COMPLETE_PENDING_R1V` (`9/9` lacunas `GAP-01`..`GAP-09` comprovadas estaticamente no código de `CNPCGenMan::Load`; pronta para revisão visando autorização de `R1-V`).
**Baseline verificada:** `D:\Claude\REA-Perfect-World`, branch `main`, `HEAD = a201768c417fd07def24b8264dfbac889fd87400`, tag `v0.1.30-lot022`, inventário acumulado `9.556` (inalterado), `12` arquivos locais anteriores preservados integralmente.

---

## 1. Integridade da Fonte Única Autorizada (`/PWServer/gamed/gs`)
- **Caminho local verificado:** `D:\REA-PW-Lab\server-samples\f04\gs` (`Attrs = ReadOnly, Archive`, arquivo regular, `is_symlink = false`, `realpath` idêntico).
- **Formato:** ELF32 x86 LSB (GCC `3.3.3`).
- **Tamanho verificado (antes e depois):** `135.643.138` bytes (`MATCH`).
- **SHA-256 antes da investigação:** `812ced58a8be6f3578979421dddb6a7d8a95049a3ae0ee8ce1b79fca830e7c8e` (`MATCH`).
- **SHA-256 após a investigação:** `812ced58a8be6f3578979421dddb6a7d8a95049a3ae0ee8ce1b79fca830e7c8e` (`MATCH`).
- **Fontes mantidas intocadas:** `npcgen.data`, projeto Ghidra `lab005f-server:/gs`, artefatos de `R1-B01`, VM e VMDK.

---

## 2. Ferramentas, Ambiente e Controles de Recursos
- **Priorização nativa (zero Docker / zero WSL2):** todas as subetapas `R1-B02..B04` foram executadas nativamente em Python `3.13.14` no Windows (leitor seletivo ELF32 `.symtab`/`.rel.plt`/`.rodata` + leitor DWARF2 CU-por-CU sem dump global de `.debug_info` + decodificador estrito IA-32 com validação de `0` instruções desalinhadas), mantendo o Docker Desktop em seu estado inicial (`STOPPED`).
- **Armazenamento privado fora do Git:** scripts investigativos, listas de símbolos, DWARF bruto e disassembly completo foram mantidos exclusivamente em `D:\REA-PW-Lab\evidence\tk03-e06-r1-b\`.
- **Controles efetivamente aplicados:** `toolkit.batch.processor.WindowsJob(cpu_percent=25, memory_mb=512, max_processes=8)` + `TerminateJobObject` + monitoramento de `GlobalMemoryStatusEx` (`>= 2048 MiB` para iniciar, interrupção imediata se `< 1024 MiB`, timeout `900 s`).

| Execução controlada | Duração (`s`) | Pico `PeakJobMemoryUsed` (`MiB`) | RAM livre no host antes (`MiB`) | RAM livre no host depois (`MiB`) | Interrupção |
| --- | ---: | ---: | ---: | ---: | --- |
| `R1-B02` (verificação `gs` + `.symtab` + CU DWARF `npcgendata.cpp`) | `1,223` | `63,61` | `2.983,8` | `2.989,1` | Nenhuma |
| `R1-B03/B04` (chamadores + vars DWARF + disassembly `Load` / `InitNPCGenerator`) | `0,831` | `50,78` | `3.284,4` | `3.270,1` | Nenhuma |
| `R1-B03` (contexto de chamadores + revalidação SHA-256 de `gs`) | `0,418` | `39,47` | `2.333,1` | `2.348,5` | Nenhuma |

---

## 3. Síntese por Subetapa (`R1-B02` a `R1-B06`)
1. **`R1-B02` (CONCLUÍDA — critério de passagem satisfeito):**
   - Localizou em `.symtab` (`86.511` símbolos totais) a CU **`npcgendata.cpp`** e todos os símbolos de `CNPCGenMan`: `_ZN10CNPCGenMan4LoadEPKc` (`0x081f83a4`, `2.087` B), construtores (`0x081f7da4`, `0x081f7ec4`), destrutores (`0x081f7fe4`, `0x081f8124`, `0x081f8264`), getters (`0x080fa860..0x080fa97b`) e `world::InitNPCGenerator(CNPCGenMan &)` (`0x08055e9c`, `148` B).
   - Extraiu seletivamente da CU DWARF `npcgendata.cpp` (sem dump global dos `108,2 MB` de `.debug_info`) as definições das structs packed de disco (`NPCGENFILEHEADER/6/7`, `NPCGENFILEAREA/7`, `NPCGENFILEAIGEN`, `NPCGENFILERESAREA/6/7`, `NPCGENFILERES`, `NPCGENFILEDYNOBJ/9/10`, `NPCGENFILECTRL/8`, `NPCCTRLTIME`) separadas das structs alinhadas em RAM (`CNPCGenMan`, `AREA`, `NPCGEN`, `RESAREA`, `RES`, `DYNOBJ`, `CONTROLLER`).
2. **`R1-B03` (CONCLUÍDA — critério de passagem satisfeito):**
   - Comprovou a cadeia completa de carregamento: `global_world_manager::Init` (`0x08161dcd`, chave `.rodata` `"NPCGenFile"` @ `0x0850990c`) e `instance_world_manager::Init` (`0x081532a6`, `"NPCGenFile"` @ `0x08507200`) constroem `CNPCGenMan` (`0x081f7ec4`) e chamam `CNPCGenMan::Load(const char *)` (`0x081f83a4`), que abre o arquivo via `fopen(szFileName, "rb")`, lê `dwVersion` (`4` B), valida **`dwVersion <= 10`** (`cmp 10; jbe`, vazando `fp` caso `> 10`), lê o cabeçalho (`16` B para `v >= 7`) e transfere os dados para os `6` vetores de `CNPCGenMan`.
   - Comprovou que `world::InitNPCGenerator(CNPCGenMan &)` (`0x08055e9c`, `47` insns, `0` desalinhamentos) obtém `rect` de `world::GetGrid() + 20` e chama `npc_generator::LoadGenData(CNPCGenMan &, rect &)` (`0x080f38fa`), seguido por `InitIncubator`, `StartHeartbeat` e `BeginSpawn`.
3. **`R1-B04` (CONCLUÍDA):**
   - Decodificou todas as `523` instruções (`0` desalinhamentos) de `CNPCGenMan::Load` (`0x081f83a4..0x081f8bcb`), comprovando cada `fread(ptr, 1, N, fp)` em ordem exata para `version == 10`: cabeçalho `20` B (`4 + 16`), Região 1 (`71` B + `iNumGen × 60` B), Região 2 (`42` B + `iNumRes × 20` B), Região 3 (`24` B × `iNumDynObj`), Região 4 (`199` B × `iNumNPCCtrl` com `szName[128]` via `strncpy`), e comprovando que o carregador **não** verifica retorno de `fread` nem `EOF` antes de chamar `fclose(fp)` (`0x081f8bac`).
4. **`R1-B05` (CONCLUÍDA):**
   - Produziu a especificação candidata [TK03-E06-R1-B05-NPCGEN-V10-SPEC.md](../toolkit/TK03-E06-R1-B05-NPCGEN-V10-SPEC.md) (distinção rigorosa A/B/C/D/E) e a matriz atualizada [TK03-E06-R1-B05-GAPS-MATRIX.md](../toolkit/TK03-E06-R1-B05-GAPS-MATRIX.md) (`9/9` `STATIC_PROVEN_PENDING_R1V`).
5. **`R1-B06` (CONCLUÍDA):**
   - Consolidou catálogo sanitizado [TK03-E06-R1-B02-B06-EVIDENCE-CATALOG.json](../toolkit/TK03-E06-R1-B02-B06-EVIDENCE-CATALOG.json), checkpoint local [TK-03-E06-R1-B06-LOCAL-CHECKPOINT.md](TK-03-E06-R1-B06-LOCAL-CHECKPOINT.md) e proposta mínima para validação empírica [TK-03-E06-R1-V-PROPOSAL.md](TK-03-E06-R1-V-PROPOSAL.md).

---

## 4. Avaliação de Prontidão para `R1-V`
- **Prontidão técnica:** **ALTA (`9/9` lacunas estaticamente especificadas, `0` ambiguidades em `CNPCGenMan::Load`)**.
- **Condição obrigatória pendente:** autorização explícita do usuário para `TK-03-E06-R1-V` (leitura empírica somente-leitura de `npcgen.data`, `2.217.119` B, SHA-256 `4217fc2e...`). Enquanto `R1-V` não for executado e aprovado, permanece vigente **`TK-03-E06 / BLOCKED / INDIVIDUAL_SEGMENTATION_UNVERIFIED`**.
