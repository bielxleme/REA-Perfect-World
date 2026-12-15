# Proposta Mínima de Autorização — TK-03-E06-R1-B02..B06 (Análise Estática Direcionada de `CNPCGenMan` em `gs`)

**Status:** `TK-03-E06-R1-B02..B06 / PLANNED / NOT_AUTHORIZED_TO_IMPLEMENT`
**Predecessor concluído:** `TK-03-E06-R1-B01` (`0/9` lacunas de disco resolvidas nos dois artefatos textuais de `LAB-005F`; alvo estreitado para a classe `CNPCGenMan`).
**Classificação vigente do bloco:** `TK-03-E06 / BLOCKED / INDIVIDUAL_SEGMENTATION_UNVERIFIED`

---

## 1. Justificativa Baseada nos Achados de R1-B01
A inspeção somente-leitura de `/data/evidence/lab005f-f06-symbols.txt` (`26.486` B) e `/data/evidence/lab005f-f06-gs-decomp.txt` (`28.708` B) comprovou que:
1. O endereço histórico `0x080f38fa` (`4.339` B) é `_ZN13npc_generator11LoadGenDataER10CNPCGenManR4rect` (`npc_generator::LoadGenData(CNPCGenMan &, rect &)`), isto é, um **consumidor em memória** de `CNPCGenMan &`, e não o leitor direto do arquivo `npcgen.data`.
2. Os endereços `0x080f36c4` (`TriggerSpawn`) e `0x080fa186` (`InsertSpawnControl`) também são rotinas puramente de runtime.
3. Os símbolos e métodos da classe **`CNPCGenMan`** não foram exportados nos dois arquivos textuais de F06, tornando indispensável a consulta estática seletiva ao executável `gs`.

---

## 2. Allow-List Mínima Proposta (Não Autorizada até Aprovação Explícita)

| Ordem | Fonte candidata | Caminho documentado (`LAB-005F`) | Tamanho esperado | SHA-256 esperado | Escopo estritamente permitido |
| --- | --- | --- | --- | --- | --- |
| 1 (primária) | Executável `gs` (`/PWServer/gamed/gs`) | `D:\REA-PW-Lab\server-samples\f04\gs` (somente leitura `:ro`) | `135.643.138` bytes (`129,36 MiB`) | `812ced58a8be6f3578979421dddb6a7d8a95049a3ae0ee8ce1b79fca830e7c8e` | `readelf` / `nm` / `objdump` seletivos sobre `.symtab`, `.rodata` e compilation unit DWARF de `CNPCGenMan` + `0x080f38fa` (`LoadGenData`) e seu chamador imediato |
| 2 (contingência opcional) | Projeto Ghidra `lab005f-server:/gs` | `/data/ghidra-projects/lab005f-server` (`volume-subpath=ghidra-projects`, `:ro`, `-readOnly -noanalysis`) | Multi-arquivo | Sem hash único; validado contra SHA-256 de `gs` | Somente caso disassembly `objdump -d --start-address --stop-address` + DWARF de `CNPCGenMan` em `gs` deixem ambiguidade de fluxo de controle |

> **Observação de custo mínimo:** Como `gs` (`GCC 3.3.3`) possui `.symtab` (`86.833` símbolos) e `.debug_info` DWARF (`103,22 MiB`), `readelf -Ws` + `objdump -d --start-address=... --stop-address=...` + extração filtrada apenas da compilation unit DWARF de `CNPCGenMan` dentro do contêiner `rea-lab:7.0.0-ghidra12.2` (`--memory 512m`, `--cpus 1.0`, `--network none`, `--read-only`) dispensa abrir a JVM do Ghidra na quase totalidade dos cenários, mantendo o pico de RAM na casa de dezenas de MiB.

---

## 3. Subetapas Propostas (`R1-B02` a `R1-B06`)
- **`R1-B02` — Símbolos e DWARF seletivos de `CNPCGenMan`:** validar SHA-256 de `gs` antes e depois; listar todos os símbolos `.symtab` contendo `CNPCGenMan` (e chamadores de `0x080f38fa`) e recuperar apenas as definições de `struct` da compilation unit de `CNPCGenMan` em `.debug_info`.
- **`R1-B03` — Rotina real de abertura e leitura em disco:** inspecionar via `objdump -d` por faixa de endereços exata o método `CNPCGenMan::Load*`, comprovando abertura de arquivo, verificação de `version == 10` (`GAP-09`) e chamadas reais de leitura (`fread`/`read` ou equivalente).
- **`R1-B04` — Ordem das seções, structs serializadas e `EOF`:** comprovar a partir das instruções de leitura em `CNPCGenMan::Load*` a ordem das 4 seções (`GAP-01`), campos/tamanhos em disco (`GAP-02`..`GAP-05`), contadores aninhados (`GAP-06`), strings/alinhamento (`GAP-07`) e comportamento real no término/`EOF` (`GAP-08`), cruzando se necessário com `npc_generator::LoadGenData` (`0x080f38fa`).
- **`R1-B05` — Reconciliação estrutural da especificação:** consolidar especificação verificável distinguindo structs de arquivo (`CNPCGenMan` I/O) de objetos runtime (`npc_generator` / `base_spawner`).
- **`R1-B06` — Documentação sanitizada, validações e proposta `R1-V`:** registrar especificação sanitizada, atualizar matriz de lacunas, validar suíte documental/testes e, somente se `9/9` lacunas forem resolvidas, propor autorização separada para `R1-V` (validação somente-leitura contra `npcgen.data`).

---

## 4. Controles de Recursos e Restrições Mantidas
- **Controles obrigatórios:** `WindowsJob` (`25%` CPU, `512 MB` RAM, `TerminateJobObject`) no processo cliente Windows + limites cgroup v2 diretos no contêiner temporário (`--cpus 1.0`, `--memory 512m`, `--memory-swap 512m`, `--pids-limit 64`, `--network none`, `--read-only`, montagem `:ro` restrita apenas a `gs`), timeout de `15` min por operação e remoção garantida do contêiner temporário + parada do Docker Desktop ao encerrar.
- **Proibições estritas:** não abrir `npcgen.data`, não executar `gs`, não ligar VM/VMDK, não exportar dumps brutos ou caminhos pessoais para o Git, não alterar `toolkit/extraction/npcgen.py`, schemas, testes, fórmulas (`111`), inventário (`9.556`), nem criar commit/tag/push.
