# Relatório de Execução — TK-03-E06-R1-B01 (Reaproveitamento Seletivo de Evidências Privadas do LAB-005F)

**Data:** 2026-12-15
**Classificação vigente preservada:** `TK-03-E06 / BLOCKED / INDIVIDUAL_SEGMENTATION_UNVERIFIED`
**Resultado objetivo de R1-B01:** `INSUFFICIENT_FOR_DISK_SERIALIZATION` (`0/9` lacunas de layout em disco resolvidas; alvo de engenharia reversa estreitado com precisão para a classe **`CNPCGenMan`** em `gs`).
**Baseline verificada:** branch `main`, `HEAD = a201768c417fd07def24b8264dfbac889fd87400`, tag `v0.1.30-lot022`, inventário privado acumulado `9.556` (inalterado), `7` arquivos locais de `R1-A`/`R1-B00` integralmente preservados.

---

## 1. Preparação Segura do Ambiente e Controles de Recursos
- **Ambiente Docker reutilizado:** Docker Engine `29.10.1` (`client=29.10.1`, `server=29.10.1`), volume local histórico `rea-pw-lab-data` e imagem local histórica `rea-lab:7.0.0-ghidra12.2` (`sha256:5ece80e15d2df67c7563a3ac9ca36619680640efefb98b9ad8d777c23d39d162`, usuário não-root `10001:10001`). Nenhum `docker pull`, `build` ou instalação foi executado.
- **Restrição mínima de exposição comprovada:** validado suporte nativo a `volume-subpath` somente-leitura por arquivo individual (`volume-subpath=evidence/lab005f-f06-symbols.txt` e `volume-subpath=evidence/lab005f-f06-gs-decomp.txt` nas consultas seletivas; `volume-subpath=evidence` `:ro` sem `readdir` nas verificações `lstat`/`realpath`/SHA-256). O diretório `/data/ghidra-projects` (`lab005f-server:/gs`) e o binário `gs` permaneceram completamente fora do namespace dos contêineres.
- **Verificação prévia dos controles (antes da montagem privada):** contêiner sintético `tk03-e06-r1-b01-ctlcheck` confirmou em cgroup v2 `memory.max = 536870912` (`512 MiB`), `memory.swap.max = 0`, `cpu.max = 100000 100000` (`--cpus 1.0`, equivalente a `8,33%` dos `12` processadores lógicos do host, dentro do orçamento de `25%`), `pids.max = 64`, `nets = lo` (`--network none`), `rootfs = READONLY`, `--tmpfs /tmp:rw,noexec,nosuid,size=32m`, `--cap-drop ALL` e `no-new-privileges`.
- **Controle no host Windows e limpeza:** cada chamada `docker run` foi encapsulada em `WindowsJob(cpu_percent=25, memory_mb=512, max_processes=8)` com `TerminateJobObject` e `docker rm -f` garantido em bloco `finally`. Ao término da inspeção, zero contêineres temporários restaram (`REMAINING_TEMP_CONTAINERS = ''`) e o daemon do Docker Desktop foi encerrado para liberar a memória do subsistema WSL2 no host (`FreePhysicalMemory` restaurada a `3.601,8 MB`, após ter caído de `3.223,7 MB` para `539,4 MB` enquanto o motor WSL2 esteve ativo).
- **Consumo observado nos contêineres controlados:** tempo decorrido entre `0,996 s` e `1,181 s` por operação (timeout configurado: `300 s` <= `15` min); `memory.peak` de `12.242.944` B (`~11,68 MiB`) nas consultas filtradas e `124.276.736` B (`~118,52 MiB`) no cálculo inicial de hash; `cpu.stat` entre `55,2 ms` e `99,5 ms`, `nr_throttled = 0`.

---

## 2. Integridade das Fontes Privadas (Antes e Depois)

| Fonte autorizada (`rea-pw-lab-data`) | Arquivo regular / sem symlink / `:ro` | Tamanho observado | Quebras de linha (`\n`) | SHA-256 antes | SHA-256 depois | Correspondência histórica |
| --- | --- | --- | --- | --- | --- | --- |
| `/data/evidence/lab005f-f06-symbols.txt` | `true` / `isSymlink=false` / `true` | `26.486` B | `287` (`288` linhas) | `3e43ea0f838c85074bc053da6e0a1106c6da7b206dcc96c69ea4ecdec9c76201` | `3e43ea0f838c85074bc053da6e0a1106c6da7b206dcc96c69ea4ecdec9c76201` | `MATCH` (`100%`) |
| `/data/evidence/lab005f-f06-gs-decomp.txt` | `true` / `isSymlink=false` / `true` | `28.708` B | `915` (`916` linhas) | `5c20e9c06b05bbffa6b830b45bd80c28afe2d5d73215ca1c3b915f9a5c09533b` | `5c20e9c06b05bbffa6b830b45bd80c28afe2d5d73215ca1c3b915f9a5c09533b` | `MATCH` (`100%`) |

---

## 3. Evidências Estruturais Recuperadas (`EV-B01-01`..`EV-B01-03`)
Registradas em [TK03-E06-R1-B01-EVIDENCE-CATALOG.json](../toolkit/TK03-E06-R1-B01-EVIDENCE-CATALOG.json):

1. **Identificação exata das três funções históricas prioritárias (`EV-B01-01`, `EV-B01-02`):**
   - `0x080f38fa` (`4.339` B): `_ZN13npc_generator11LoadGenDataER10CNPCGenManR4rect` → `npc_generator::LoadGenData(CNPCGenMan &, rect &)`. **Comprova** que `0x080f38fa` **não** abre nem lê `npcgen.data` diretamente do disco; ela consome por referência uma instância já carregada da classe **`CNPCGenMan`** filtrada por um retângulo espacial `rect &`.
   - `0x080f36c4` (`173` B): `_ZN13npc_generator12TriggerSpawnEi` → `npc_generator::TriggerSpawn(int)` (acionamento runtime de `spawner_ctrl*` em `hash_map` no offset `+0x28` sob spinlock `+0x68`).
   - `0x080fa186` (`423` B): `_ZN13npc_generator18InsertSpawnControlEiibiiiPKN9crontab_t7entry_tES3_` → `npc_generator::InsertSpawnControl(int, int, bool, int, int, int, crontab_t::entry_t const*, crontab_t::entry_t const*)` (registro runtime de controlador).
2. **Ausência de `CNPCGenMan` e da rotina de leitura de disco nos artefatos F06 (`EV-B01-01`, `EV-B01-03`):**
   - `lab005f-f06-symbols.txt` contém `43` símbolos de `npc_generator` e `*spawner*` na seção 2, mas **nenhum** símbolo de `CNPCGenMan` (omitido pelo filtro de busca histórico de F06).
   - `lab005f-f06-gs-decomp.txt` contém `18` funções decompiladas em `SRV-11..SRV-15`, sendo apenas `3` de `SRV-12` (`base_spawner::Heartbeat` @ `0x0805f468`, `npc_generator::TriggerSpawn` @ `0x080f36c4` e `boss_spawner::CreateMasterMob` @ `0x080f6f46`, que revela apenas o campo runtime `float` em `npc_spawner::entry_t + 0x44`). Nem `0x080f38fa` (`LoadGenData`) nem métodos de `CNPCGenMan` foram decompilados nesse arquivo.

---

## 4. Reconciliação das Lacunas e Decisão de Continuidade
Conforme detalhado em [TK03-E06-R1-B01-GAPS-UPDATE.md](../toolkit/TK03-E06-R1-B01-GAPS-UPDATE.md):
- **Lacunas resolvidas:** `0/9`.
- **Lacunas pendentes:** `9/9` (`GAP-01`..`GAP-09`).
- **Nenhuma especificação candidata foi elaborada** (evitando extrapolar estruturas runtime para layout de disco).
- **Continuidade:** a análise estática seletiva do executável `gs` (`135.643.138` B, SHA-256 `812ced58a8be6f3578979421dddb6a7d8a95049a3ae0ee8ce1b79fca830e7c8e`) permanece indispensável, mantendo necessárias as subetapas `R1-B02` a `R1-B06`, agora direcionadas diretamente à classe **`CNPCGenMan`** e à interface com `npc_generator::LoadGenData` (`0x080f38fa`), conforme [TK-03-E06-R1-B02-PROPOSAL.md](TK-03-E06-R1-B02-PROPOSAL.md).
