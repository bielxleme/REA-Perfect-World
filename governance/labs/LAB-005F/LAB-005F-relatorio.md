# LAB-005F — Investigação da Arquitetura e Regras do Servidor (F01–F07 — Concluído)

**Data:** 2026-12-07  
**Estado:** `COMPLETED / VALIDATED` (**F01–F07** integralmente concluídos por análise estática offline e somente leitura; **`25/25`** SHA-256 revalidados; **`15/16`** `SRV-*` `PROVEN` + **`1/16`** `SRV-13` `PARTIAL_PROVEN`; catálogo unificado salvo em `PW126-CATALOGO-UNIFICADO.md`)  
**Escopo autorizado:** identificação dos materiais de servidor em `PW.zip`, leitura seletiva em memória dos primeiros `64 KiB` de `classico.ova` (descritor `classico.ovf`), levantamento de recursos/ferramentas offline disponíveis, desenho de metodologia segura e plano de investigação baseado no backlog `SRV-01..SRV-16` do `LAB-005D`.  
**Fora de escopo:** inicialização da VM, execução de serviços/binários, conexões de rede, extração integral de `classico.ova`/`classico-disk001.vmdk`, acesso a contas/credenciais/chaves privadas/dados pessoais ou alteração do repositório oficial `D:\Claude\REA-Perfect-World`.

---

## 1. Identificação dos materiais do servidor (`PROVEN` vs. `HYPOTHESIS`)

### 1.1 Materiais localizados em `D:\Claude\Perfect World\Para o REA\PW.zip` (diretório central somente leitura)
- **Artefato principal do servidor:** **`classico.ova`**
  - Tamanho descomprimido: **`3.280.600.064 B` (`3.128,62 MiB` ≈ `3,06 GiB`)**.
  - Tamanho comprimido em `PW.zip`: `3.202.605.390 B` (Deflate, método `8`).
- **Indícios auxiliares no cliente (`PW 126 CLIENTE/element/`):** `data/gshop.data` (`86.952 B`), `data/backup_gshop/30.09.2025_02-44-50_gshop.7z` (`4.045 B`), `userdata/server/serverlist.txt` (`60 B`) e `userdata/currentserver.ini` (`89 B`).

### 1.2 Estrutura interna e configuração declarada de `classico.ova` (leitura em memória dos primeiros `64 KiB`)

A leitura seletiva do cabeçalho TAR de `classico.ova` comprovou o formato padrão **OVF 1.0** com 2 entradas principais:

| Entrada TAR | Offset no `.ova` | Nome | Tamanho | Papel |
|---:|---:|---|---:|---|
| 0 | `0` | **`classico.ovf`** | `8.186 B` | Descritor XML da máquina virtual (VirtualBox `1.19-windows`) |
| 1 | `8.704` | **`classico-disk001.vmdk`** | `3.280.589.824 B` (`3.128,61 MiB`) | Disco virtual único comprimido (`VMDK streamOptimized`) |

**Especificações comprovadas em `classico.ovf` (`PROVEN`):**
- **Identificador / Hipervisor:** `classico` (`virtualbox-2.2`, exportado do VirtualBox `1.19-windows`, `lastStateChange = 2025-09-30T07:22:24Z`).
- **Sistema operacional declarado:** **`Debian_64`** (`OperatingSystemSection ovf:id="96"`, Linux Debian 64-bit / `x86_64`).
- **Recursos declarados da VM:** `2` vCPUs, **`4.096 MB` (`4 GiB`) de RAM**, controladora SATA AHCI (`sataController0`), controladoras IDE (`PIIX4`), áudio `ensoniq1371` (desabilitado), adaptador de rede **`E1000` em modo `Bridged`** *(risco operacional crítico caso a VM fosse ligada; reforça a proibição absoluta de boot)*.
- **Disco virtual (`classico-disk001.vmdk`):**
  - **Formato:** `VMDK streamOptimized` (`http://www.vmware.com/interfaces/specifications/vmdk.html#streamOptimized` — grãos de `64 KiB` comprimidos com Deflate/zlib).
  - **Capacidade lógica:** **`33.792.966.656 B` (`31,47 GiB` ≈ `32 GiB`)**.
  - **Ocupação física comprimida:** **`3,06 GiB`** (`~9,7%` da capacidade lógica, indicando grande volume de blocos zerados/livres).

### 1.3 Compatibilidade com o cliente 1.2.6 e requisitos de recursos
- **Correspondência temporal (`HYPOTHESIS`):** a data `2025-09-30` em `classico.ovf` (`lastStateChange="2025-09-30T07:22:24Z"`) coincide exatamente com o carimbo do arquivo `backup_gshop/30.09.2025_02-44-50_gshop.7z` no cliente `PW 126 CLIENTE`. Contudo, a equivalência exata de versão/protocolo e arquitetura dos binários ELF (provavelmente ELF 32-bit em Debian 64-bit via `multiarch`) **não é presumida** e permanece **`UNVERIFIED`** até inspeção offline em F02.
- **Armazenamento e ferramentas disponíveis no ambiente:**
  - Unidade `D:`: **`77,51 GiB` livres** (de `465,75 GiB`) — amplamente suficiente para extrair apenas `classico-disk001.vmdk` (`3,06 GiB`) sem expandir para RAW de `32 GiB`.
  - Ferramentas offline já presentes em `rea-lab:7.0.0-ghidra12.2` (**sem instalar nada**): `debugfs`, `dumpe2fs` (`e2fsprogs`), `readelf`, `objdump`, `strings`, `tar`, `gzip`, Java 25 e Ghidra 12.2 headless.

---

## 2. Metodologia recomendada de acesso seguro (offline, somente leitura, zero boot)

```mermaid
flowchart LR
    ZIP["PW.zip (Intocado, :ro)"] -->|"F02 (autorizado): extração única do VMDK (3,06 GiB)"| VMDK["D:\\REA-PW-Lab\\vm-readonly\\classico-disk001.vmdk\n(SHA-256 registrado, montado :ro)"]
    VMDK -->|"Leitor Python VMDK streamOptimized (:ro)\nSem boot, sem mount no kernel, sem expandir 32 GiB"| INV["F02: Inventário de partições e diretórios do servidor\n(Blacklist estrita: /etc/shadow, .ssh, chaves, DB de usuários)"]
    INV -->|"F03+ (autorizado): extração mínima de ELFs/configs"| SAMP["D:\\REA-PW-Lab\\server-samples\\ (:ro)\ngs, libskill.so, gdeliveryd, gamedbd, aipolicy.data, npcgen.data"]
    SAMP --> GHIDRA["Projeto Ghidra isolado /data/ghidra-projects/lab005f-server\n(--network none, --read-only, 1 CPU, 2.5 GiB RAM, -noanalysis)"]
```

- **Controles de segurança obrigatórios:**
  1. **Zero boot / zero execução:** nenhuma inicialização no VirtualBox/QEMU, nenhum daemon executado, nenhuma conexão de rede (`--network none`).
  2. **Leitura offline direta de `VMDK streamOptimized`:** o formato `streamOptimized` usa cabeçalho aberto `KDMV` + grãos zlib de `64 KiB` + tabela de grãos no rodapé. Um leitor Python somente leitura (ou leitura seletiva de partição via `debugfs` no contêiner isolado) evita expandir `32 GiB` em disco e impede qualquer alteração acidental na imagem.
  3. **Filtro estrito de privacidade e credenciais:** **proibição absoluta** de abrir/ler `/etc/shadow`, `/etc/passwd` (hashes), `/root/.ssh`, chaves privadas, certificados, dumps SQL de contas/senhas, históricos de shell (`.bash_history`) ou logs pessoais. A inspeção limita-se estritamente aos diretórios de binários e tabelas estáticas do servidor de jogo.
  4. **Isolamento de projetos Ghidra e continuidade:** criar projeto separado `/data/ghidra-projects/lab005f-server`, preservando intactos `/data/ghidra-projects/lab005b` (cliente), `/data/ghidra-projects/lab005d-skilldll` (`ElementSkill.dll`) e todas as evidências `lab005a..e` no volume `rea-pw-lab-data`.

---

## 3. Planejamento da investigação do servidor (alinhado ao backlog `SRV-01..SRV-16`)

> Os componentes abaixo são **candidatos históricos esperados (`HYPOTHESIS / INACCESSIBLE`)** em servidores Perfect World Linux; sua presença exata, caminhos e tamanhos serão confirmados em **F02**.

| Lote planejado | Componentes candidatos no servidor | Itens do backlog `SRV-*` cobertos |
|---|---|---|
| **F02 — Inventário offline do VMDK** | Estrutura de partições + listagem segura de binários e arquivos de configuração do servidor | Pré-requisito de versão/arquitetura (ELF32 vs. ELF64) |
| **F03 — Arquitetura de serviços e persistência** | `glinkd`, `gdeliveryd`, `gamedbd`, `uniquenamed`, `gauthd`, `gs.conf`, `ptemplate.conf` | **`SRV-14`**, **`SRV-16`** (comunicação, persistência e anti-duplicação) |
| **F04 — Atributos, combate e progressão** | `gs` (binário principal do game server) + `List 71`/`72`/`77` | **`SRV-01`**, **`SRV-02`**, **`SRV-03`**, **`SRV-04`**, **`SRV-05`**, **`SRV-10`** |
| **F05 — Habilidades, buffs e equipamentos/refino** | `libskill.so` (ou símbolos de skills em `gs`) + rotinas de equipamento/refinamento em `gs` | **`SRV-06`**, **`SRV-07`**, **`SRV-08`**, **`SRV-09`** |
| **F06 — Criaturas, IA, mapas, missões e economia/loja** | `gs` + `aipolicy.data` + `npcgen.data` + `gshop.data` + `gdeliveryd` (leilão/Bolsa de Ouro) | **`SRV-11`**, **`SRV-12`**, **`SRV-13`**, **`SRV-14`**, **`SRV-15`** |
| **F07 — Consolidação final do servidor e síntese REA** | Consolidação `SRV-01..SRV-16`, reconciliação cliente vs. servidor e recomendações finais | Fechamento do `LAB-005F` |

---

## 4. Limitações, riscos e autorizações necessárias para **F02**

- **Limitações de F01:** nenhum arquivo interno do sistema de arquivos Linux dentro de `classico-disk001.vmdk` foi inspecionado (apenas `classico.ovf` de `8.186 B` em memória); os nomes exatos dos binários, versões e arquiteturas permanecem `INACCESSIBLE` até F02.
- **Riscos mapeados e mitigação:**
  1. *Rede `Bridged` configurada no OVF:* mitigado por proibição absoluta de boot da VM.
  2. *Presença eventual de credenciais/dados de contas no disco virtual:* mitigado por leitura estritamente filtrada aos diretórios de binários/dados estáticos do jogo, com exclusão explícita de bancos de usuários, logs sensíveis e diretórios de sistema/chaves.
  3. *Consumo de disco (32 GiB lógicos):* mitigado por leitura direta somente leitura do `VMDK streamOptimized` (`3,06 GiB`), sem conversão para imagem RAW completa.
- **Autorização adicional necessária para iniciar `F02`:**
  - Autorizar a **extração única e controlada** de **`classico-disk001.vmdk`** (`3.280.589.824 B` ≈ `3,06 GiB`, `D:` possui `77,51 GiB` livres) de dentro de `classico.ova` em `PW.zip` para `D:\REA-PW-Lab\vm-readonly\classico-disk001.vmdk` (com registro de SHA-256 e montagem `:ro`), **exclusivamente** para inventariar em modo offline e somente leitura a tabela de partições, o sistema de arquivos e a lista de binários/arquivos estáticos do servidor de jogo (sem extrair ainda os binários para Ghidra e sem acessar arquivos de usuários/credenciais).

> **Estado de F01:** **CONCLUÍDO** (autorização para F02 concedida e executada abaixo).

---

## 5. F02 — Inventário offline do VMDK (`classico-disk001.vmdk`)

### 5.1 Extração controlada e integridade (`PROVEN`)
- **Verificação prévia de espaço:** `77,51 GiB` livres na unidade `D:` (de `465,75 GiB`).
- **Extração por streaming (somente o VMDK autorizado):** executada via `D:\REA-PW-Lab\scripts\f02_extract_vmdk.py` lendo diretamente a entrada TAR `classico-disk001.vmdk` (offset `9.216`) dentro de `classico.ova` em `PW.zip`, sem extrair `classico.ova` nem outros arquivos.
- **Destino:** `D:\REA-PW-Lab\vm-readonly\classico-disk001.vmdk` (atributo somente leitura aplicado no host e montado `:ro` no contêiner isolado).
- **Tamanho exato:** **`3.280.589.824 B`** (`3.128,61 MiB` ≈ `3,055 GiB`).
- **SHA-256:** `cace96778cfeea587ea2892ace403ced27ba2f0215d346f410784a48c9f71815`.
- **Preservação:** `PW.zip` permaneceu estritamente intocado em modo somente leitura; nenhuma conversão para RAW (`32 GiB`) foi realizada.

### 5.2 Validação técnica offline (sem instalar ferramentas, sem conversão RAW) (`PROVEN`)
- **Método validado:** leitor puro em **Java 25** (`D:\REA-PW-Lab\scripts\Lab005FF02VmdkInspector.java`), executado dentro do contêiner isolado `rea-lab:7.0.0-ghidra12.2` (`--network none --read-only --cap-drop ALL --security-opt no-new-privileges`, VMDK montado em `/vm:ro`).
  - Decodifica diretamente o cabeçalho/rodapé `KDMV` (`VMDK streamOptimized`), a `GrainDirectory`, as `GrainTables` e os grãos comprimidos com `zlib` (`64 KiB` / `128` setores por grão) sob demanda, lendo exclusivamente os blocos de metadados de partição e diretórios.
- **Cabeçalho VMDK validado:**
  - `capacity = 66.001.920` setores (`31,47 GiB`), `grainSize = 128` setores (`65.536 B`), `numGTEsPerGT = 512`, `gdOffset = 6.407.391`.
  - Descritor embutido: `createType="streamOptimized"`, `RDONLY 66001888 SPARSE "classico-disk001.vmdk"`, `ddb.virtualHWVersion = "4"`, `ddb.adapterType="ide"`.
- **Tabela de partições MBR (Setor 0, assinatura `0xAA55` válida):**

| Partição | Boot | Tipo MBR | Start LBA | Offset (B) | Setores | Tamanho | Sistema de arquivos / Estado |
|---:|---|---|---:|---:|---:|---:|---|
| **1** | `0x80` (ativa) | `0x83` (Linux) | `2.048` | `1.048.576` | `63.997.952` | **`30,52 GiB`** | **`ext4` válido** (`magic=0xEF53`, `blockSize=4096 B`, `inodeSize=256 B`, `inodes=2.003.120`, `blocks=7.999.744`, `incompat=0x2C6`: `FILETYPE\|EXTENTS\|64BIT\|FLEX_BG\|CSUM_SEED`) |
| **2** | `0x00` | `0x05` (Estendida) | `64.002.046` | — | `1.998.850` | `0,95 GiB` | Não inspecionada (tipicamente `swap` no instalador Debian) |

- **Evidência salva no volume isolado:** `/data/evidence/lab005f-f02-vmdk-inventory.txt` (`26.912 B`, SHA-256: `f4c2122d966e687ad3b4fbc9377583a4619a2e7bff7d8fdc71464c8abe3d27be`).

### 5.3 Inventário seletivo de metadados do servidor (`/PWServer`)

> **Controles de privacidade cumpridos:** o inspetor bloqueou explicitamente `/etc`, `/var`, `/root/.ssh`, `dbdatawdb`, `dblogswdb`, `*.key`, `*.pem`, `*.sql`, `shadow`, `passwd`, `history`, `mysql` e `node_modules`. Nenhum conteúdo de binário, banco de usuários, credencial ou log foi lido ou extraído.

#### A. Daemons principais e bibliotecas do motor de jogo (`PROVEN` metadados / `HYPOTHESIS` papel funcional até F03+)

| Caminho no VMDK | Tamanho (B) | MiB | Papel provável (`HYPOTHESIS`) |
|---|---:|---:|---|
| `/PWServer/gamed/gs` | `135.643.138` | `129,36` | **Game Server principal** (simulação de mundo, combate, atributos, habilidades, IA, drops, missões). Tamanho elevado sugere vinculação estática de `libskill`/símbolos de debug (a confirmar via `readelf` em F03/F04) |
| `/PWServer/gauthd/gauthd` | `45.270.792` | `43,17` | Daemon nativo de autenticação (C++). Coexiste com `/PWServer/authd/` (Java: `authd.class`, `protocol/*.class`) |
| `/PWServer/gdeliveryd/gdeliveryd` | `45.123.639` | `43,03` | Roteamento de sessões, correio, leilão, Bolsa de Ouro, chat global, grupos e instâncias |
| `/PWServer/gamedbd/gamedbd` | `3.188.682` | `3,04` | Persistência em StorageIO/BDB (`dbdatawdb/` — bloqueado) e transações de personagens/inventário |
| `/PWServer/gamedbd/gamedbd.conv` | `2.217.164` | `2,11` | Utilitário/versão alternativa de conversão de base do `gamedbd` |
| `/PWServer/gamedbd/cashstat` | `1.463.107` | `1,40` | Estatísticas/auditoria de cash (moeda da loja) |
| `/PWServer/gamedbd/dbtool` | `1.246.821` | `1,19` | Ferramenta administrativa de inspeção/manutenção da base |
| `/PWServer/glinkd/glinkd` | `2.884.295` | `2,75` | Gateway de rede TCP com o cliente (criptografia/compressão de pacotes e multiplexação) |
| `/PWServer/gacd/gacd` | `1.803.034` | `1,72` | Daemon anti-cheat (`gacd.xml` = `37.937 B`) |
| `/PWServer/uniquenamed/uniquenamed` | `1.776.488` | `1,69` | Registro central de unicidade de nomes de personagens e clãs |
| `/PWServer/gfactiond/gfactiond` | `1.384.659` | `1,32` | Gerenciamento de clãs/facções e guerras territoriais |
| `/PWServer/logservice/logservice` | `433.768` | `0,41` | Coletor centralizado de logs operacionais |

> **Observação arquitetural crítica (`PROVEN`):** **não existe arquivo `libskill.so` separado em `/PWServer/gamed/`**. Os únicos arquivos na raiz de `/PWServer/gamed/` são `gs`, `gs.conf`, `gsalias.conf`, `ptemplate.conf`, `gmserver.conf` e o diretório `config/`. A presença ou não de dependência dinâmica de `libskill.so` (em diretório de sistema) vs. vinculação estática em `gs` será comprovada em 1 segundo via `readelf -d` após autorização de extração em F03/F04.

#### B. Arquivos de configuração e dados estáticos do servidor (`PROVEN` metadados)

| Categoria | Caminhos principais e tamanhos | Observações |
|---|---|---|
| **Configurações de serviços** | `/PWServer/gamed/gs.conf` (`66.746 B`), `ptemplate.conf` (`4.127 B`), `gsalias.conf` (`2.297 B`), `gmserver.conf` (`3.030 B`); `gamesys.conf` em `glinkd` (`3.296 B`), `gdeliveryd` (`2.579 B`), `gamedbd` (`5.620 B`), `uniquenamed` (`1.913 B`), `gfactiond` (`1.525 B`), `gacd` (`561 B`); `gauthd.conf` (`958 B`); `logservice.conf` (`1.039 B`) | Parametrização de portas IPC, mapas carregados, limites e persistência (filtrar qualquer campo de senha/IP antes de citar) |
| **Tabelas de jogo (`gamed/config/`)** | **`elements.data`** (`16.649.938 B` / `15,88 MiB`), **`tasks.data`** (`20.784.995 B` / `19,82 MiB`), **`aipolicy.data`** (`231.898 B`), **`gshop.data`** (`86.952 B`), **`ExtDataID.dat`** (`97.921 B`), **`extra_drops.sev`** (`39.352 B`), **`domain.data`** (`30.760 B`), **`task_npc.data`** (`9.192 B`), **`dyn_tasks.data`** (`2.448 B`), **`world_targets.sev`** (`1.180 B`), **`rare_item.conf`** (`857 B`), **`global_api.lua`** (`380 B`) | **`gshop.data` (`86.952 B`)** coincide **exatamente em bytes** com o cliente `PW 126 CLIENTE`. Já `elements.data` (`15,88 MiB`) e `tasks.data` (`19,82 MiB`) exigem verificação de cabeçalho/versão em F04/F06 antes de presumir equivalência estrutural com o cliente 1.2.6 |
| **Mapas, spawns e navegação** | `/PWServer/gamed/config/world/`: `npcgen.data` (`2.217.119 B`), `path.sev` (`200.384 B`), `precinct.sev` (`82.120 B`), `region.sev` (`12.676 B`), subdiretórios `airmap/`, `map/`, `movemap/`, `watermap/`. Adicionalmente: **34 instâncias `a01..a29`, `a31..a35`** e **8 mapas `b01`, `b05`, `b30..b35`** (mesma estrutura `npcgen.data`/`path.sev`/`precinct.sev`/`region.sev`) | Base direta para `SRV-11`, `SRV-12` e `SRV-13` em F06 |
| **Economia / território (`gdeliveryd/`)** | `/PWServer/gdeliveryd/auctionid.txt` (`114.484 B`), `domain.sev` (`1.904 B`), `filters` (`4.369 B`) | Base para leilão/territórios (`SRV-14`, `SRV-15`) |
| **Persistência (esquema apenas)** | `/PWServer/gamedbd/clsconfig` (`28.672 B` — templates iniciais por classe); pastas `dbdatawdb/` e `dblogswdb/` em `gamedbd` e `uniquenamed` **bloqueadas** | Somente metadados de diretórios/nomes de tabela conhecidos; nenhum registro de jogador lido |
| **Ferramentas auxiliares / fora do motor PW** | `/PWServer/pwadmin/` (`pwadmin` `14,28 MiB`, `pwadmin.so`, `processes_config.ini`, `instance.txt`), `/PWServer/LiveRanking/`, `/PWServer/broadcaster/`, `/opt/aetherion/` (frontend React/Vite) | Fora do escopo das regras de jogo do servidor PW; ignorar na análise de engenharia reversa |

### 5.4 Mapeamento atualizado dos componentes descobertos para `SRV-01..SRV-16` e lotes `F03..F07`

| Lote | Componentes reais confirmados em `/PWServer` | Itens `SRV-*` cobertos |
|---|---|---|
| **F03 — Arquitetura de serviços e persistência** | `glinkd`, `gdeliveryd`, `gamedbd`, `uniquenamed`, `gfactiond`, `gacd`, `gs.conf`, `ptemplate.conf`, `gamesys.conf` (sem credenciais) | **`SRV-14`** (parcial: protocolo/leilão/correio), **`SRV-16`** (persistência, salvamento periódico e anti-duplicação) |
| **F04 — Atributos, combate e progressão** | `/PWServer/gamed/gs` (`129,36 MiB`) + cabeçalho/tabelas `elements.data` (`15,88 MiB`) | **`SRV-01`**, **`SRV-02`**, **`SRV-03`**, **`SRV-04`**, **`SRV-05`**, **`SRV-10`** |
| **F05 — Habilidades, buffs e equipamentos/refino** | `/PWServer/gamed/gs` (símbolos de skills/buffs/refino/soquetes/durabilidade) | **`SRV-06`**, **`SRV-07`**, **`SRV-08`**, **`SRV-09`** |
| **F06 — Criaturas, IA, spawns, missões e economia/loja** | `gs` + `gdeliveryd` + `aipolicy.data` (`231,9 KiB`) + `world/npcgen.data` (`2,11 MiB`) + `extra_drops.sev` + `tasks.data` + `gshop.data` (`86,9 KiB`) + `auctionid.txt` | **`SRV-11`**, **`SRV-12`**, **`SRV-13`**, **`SRV-14`**, **`SRV-15`** |
| **F07 — Consolidação final do servidor** | Síntese completa `SRV-01..SRV-16`, reconciliação cliente 1.2.6 vs. servidor `classico` e arquitetura final do REA | Fechamento do `LAB-005F` |

### 5.5 Proposta mínima de extração e metodologia para **F03 — Serviços e persistência**

Para executar **F03** com extração estritamente mínima (sem extrair `gs` de `129,36 MiB` ainda — reservado para F04 — e sem tocar em `dbdatawdb`, `dblogswdb`, `gauthd`/`authd` ou arquivos com credenciais):

| Arquivo no VMDK (leitura offline) | Tamanho | Finalidade em F03 |
|---|---:|---|
| `/PWServer/glinkd/glinkd` | `2,75 MiB` | Arquitetura ELF, protocolos cliente↔gateway, criptografia/compressão de sessão |
| `/PWServer/gamedbd/gamedbd` | `3,04 MiB` | Modelo de persistência, transações, locks e proteção anti-duplicação (`SRV-16`) |
| `/PWServer/uniquenamed/uniquenamed` | `1,69 MiB` | Registro e garantia de unicidade de nomes/IDs |
| `/PWServer/gfactiond/gfactiond` | `1,32 MiB` | Serviço de clãs/facções e comunicação com `gdeliveryd`/`gamedbd` |
| `/PWServer/gdeliveryd/gdeliveryd` | `43,03 MiB` | Orquestração central, filas, leilão, correio e roteamento entre `glinkd`, `gs` e `gamedbd` |
| `/PWServer/gamed/gs.conf` + `ptemplate.conf` + `gsalias.conf` | `73,2 KiB` | Topologia de instâncias, limites e parâmetros operacionais do servidor de jogo |
| `gamesys.conf` de `glinkd`, `gdeliveryd`, `gamedbd`, `uniquenamed`, `gfactiond` | `14,9 KiB` | Topologia de portas IPC internas e parâmetros de persistência (com sanitização automática de qualquer eventual host/credencial) |
| **Total proposto para F03** | **`~51,92 MiB`** | Extração seletiva offline via leitor Java para `D:\REA-PW-Lab\server-samples\f03\` (somente leitura, SHA-256 registrado) |

- **Metodologia proposta para F03:**
  1. Extração seletiva direta do VMDK para `D:\REA-PW-Lab\server-samples\f03\` (`:ro`), registrando SHA-256 de cada amostra.
  2. Inspeção inicial rápida com `readelf -h -d -s` / `strings` para confirmar arquitetura (`ELF32` vs. `ELF64`), dependências dinâmicas (`DT_NEEDED`), presença de símbolos e versões de compilador.
  3. Análise estática no projeto Ghidra isolado `/data/ghidra-projects/lab005f-server` (`--network none --read-only`, `1` CPU, `2,5 GiB` RAM, importação seletiva com `-noanalysis` e scripts direcionados para protocolos IPC, rotinas de salvamento/transação em `gamedbd` e `gdeliveryd`).

> **Estado de F02:** **CONCLUÍDO** (autorização para F03 concedida e executada abaixo).

---

## 6. F03 — Arquitetura de serviços e persistência

### 6.1 Integridade das amostras extraídas e isolamento (`PROVEN`)

As 5 amostras autorizadas foram extraídas seletivamente do VMDK (montado `:ro`) via `Lab005FF03ExtractAndConfig.java` *(ambiente privado)* para `D:\REA-PW-Lab\server-samples\f03\` (marcadas somente leitura com `attrib +R` e montadas `:ro` em todas as execuções de análise). Total extraído: **`54.357.763 B` (`51,84 MiB`)**, dentro do limite de `52 MiB`.

| Origem no VMDK | Tamanho (B) | MiB | SHA-256 |
|---|---:|---:|---|
| `/PWServer/glinkd/glinkd` | `2.884.295` | `2,75` | `02b1f055c20d7512e27482ea028a4bab11673dce1beffc426c7e8262d96a26c8` |
| `/PWServer/gamedbd/gamedbd` | `3.188.682` | `3,04` | `b7a803aae67bf021206a820a8fcb04d55f9554d7c2ab5db5fcb8e8aa540f3b95` |
| `/PWServer/uniquenamed/uniquenamed` | `1.776.488` | `1,69` | `550a4e26798b0bbec60ac0fc5c6c5735b8b39255027ccba24af0024d200d5107` |
| `/PWServer/gfactiond/gfactiond` | `1.384.659` | `1,32` | `f2d657cfc46ed6dcda9d7009b0023d87e79b1f0de16b36a962b9a8288889385b` |
| `/PWServer/gdeliveryd/gdeliveryd` | `45.123.639` | `43,03` | `a9a2406b1dc30c57a8afdbb34f4cf75e4f53c2383867bab12822dfc944ca917c` |

- **Projeto Ghidra isolado:** `/data/ghidra-projects/lab005f-server` (importado apenas `gamedbd` com `-noanalysis` para decompilação direcionada de 5 funções críticas; preservados intactos `lab005b` e `lab005d-skilldll`).
- **Evidências geradas em `/data/evidence/` (SHA-256):**
  - `lab005f-f03-manifest.txt`: `5d8e2bae1324e00129026563ccf14ffe1d9d426d23b29cab97850e47e55f5042`
  - `lab005f-f03-configs-sanitized.txt`: `b9c345b41357166ab202bcaaf1e5b46e726eae7c347c6af749f98476a42cdb64`
  - `lab005f-f03-elf-profile.txt`: `123cde1443f6b4ae29b8ccf96b0277d28821876435e4dfcd74ee43247dcc07e9`
  - `lab005f-f03-persistence-symbols.txt`: `340b6406a432ab9c2c6dc152453e4eee3bbbf39f3d7f08f40da2e459e1f068e9`
  - `lab005f-f03-gamedbd-decomp.txt`: `ad5761d1c971707961aea3b4bf65eb01f128897061f27a5e7553e8ccca5a7419`

### 6.2 Caracterização estática dos binários ELF (`PROVEN`)

| Binário | Formato / ABI | Compilador (`.comment`) | Vinculação / `DT_NEEDED` | Símbolos (`.symtab` / `.dynsym`) | Depuração DWARF |
|---|---|---|---|---:|---|
| **`glinkd`** | `ELF32`, `Intel 80386`, LE, SysV | `GCC 3.3.3 20040412 (Red Hat Linux 3.3.3-7)` | **Estática** (`0` `DT_NEEDED`) | `15.173` / `0` | Não (`.eh_frame` + `.symtab` completa) |
| **`gamedbd`** | `ELF32`, `Intel 80386`, LE, SysV | `GCC 3.3.3 20040412 (Red Hat Linux 3.3.3-7)` | **Estática** (`0` `DT_NEEDED`) | `14.768` / `0` | Não (`.eh_frame` + `.symtab` completa) |
| **`uniquenamed`** | `ELF32`, `Intel 80386`, LE, SysV | `GCC 3.3.3 20040412 (Red Hat Linux 3.3.3-7)` | **Estática** (`0` `DT_NEEDED`) | `8.525` / `0` | Não (`.eh_frame` + `.symtab` completa) |
| **`gfactiond`** | `ELF32`, `Intel 80386`, LE, SysV | `GCC 3.3.3 20040412 (Red Hat Linux 3.3.3-7)` | **Dinâmica** (`libpcre.so.0`, `libstdc++.so.5`, `libm.so.6`, `libgcc_s.so.1`, `libc.so.6`) | `4.920` / `205` | **Sim** (`.debug_info` = `203 KiB`) |
| **`gdeliveryd`** | `ELF32`, `Intel 80386`, LE, SysV | `GCC 3.3.3 20040412 (Red Hat Linux 3.3.3-7)` | **Estática** (`0` `DT_NEEDED`) | `22.677` / `0` | **Sim** (`.debug_info` = `33,96 MiB` — explica `~79%` do tamanho de `43,03 MiB`) |

- **Framework comum de rede e serialização (`GNET`, `PROVEN`):**
  - **I/O assíncrono e concorrência:** `GNET::PollIO` (`iomap`), `GNET::Thread::Pool` (`[ThreadPool]`), `GNET::Timer`, `GNET::IntervalTimer`, `GNET::Conf`.
  - **Serialização binária:** `GNET::Marshal` / `GNET::Marshal::OctetsStream` (`Octets` compactos), com agrupamento e compressão (`ProtocolBinder`, `CompressBinder`, `GNET::Compress`/`Uncompress`).
  - **Camada de protocolo e segurança:** `GNET::Protocol`, `GNET::Protocol::Manager`, `GNET::Rpc`, `GNET::ProxyRpc`, máquinas de estado de protocolos permitidos por sessão (`_state_GLoginServer`, `_state_GDataExchgServer`, `_state_GDeliverServer`, `_state_GameDBServer`, etc.) e criptografia/integridade (`ARCFourSecurity` RC4, `CompressARCFourSecurity`, `DecompressARCFourSecurity`, `MD5Hash`, `HMAC_MD5Hash`, `SHA1Hash`).
- **Comprovação de versão e compatibilidade com o cliente 1.2.6 (`PROVEN`):**
  - `/PWServer/glinkd/gamesys.conf` (`[GLinkServer1..4]`) declara explicitamente **`version = 10206`** (`1.02.06` → **Perfect World 1.2.6**).
  - Somado ao tamanho idêntico de `gshop.data` (`86.952 B`), ao compilador `GCC 3.3.3` (2004) e às 8 seções de ocupação clássicas (`SWORDSMAN`, `MAGE`, `MONK`, `HAG`, `ORGE`, `GENIE`, `ARCHER`, `ANGEL`), fica **comprovada a correspondência da geração 1.2.6** entre o servidor `classico` e o cliente estudado em `LAB-005A..E` (mantendo a verificação individual de cabeçalhos de `elements.data` e `tasks.data` para F04/F06).

### 6.3 Arquitetura de serviços, responsabilidades e fluxo de comunicação

```mermaid
flowchart LR
    CLI["Cliente PW 1.2.6\n(TCP + RC4/Compress)"] <--> GL["glinkd (4 instâncias)\nGLinkServer1..4\nversion=10206"]
    GL <-->|"GDeliveryClient (TCP)\nLogin/Role/Chat/Trade/Mail/Auction"| GD["gdeliveryd\nGDeliveryServer\nmax_player_num=6000"]
    GL <-->|"GProviderServer1..4 (TCP)\nC2S/S2CGamedataSend"| GS["gs (F04+)\nWorld_gs01 + Instâncias\nTCP + UNIX sockets"]
    GL <-->|"GFactionClient (TCP)"| GF["gfactiond\nGFactionServer"]
    GD <-->|"GProviderServer (TCP)"| GS
    GD <-->|"GameDBClient (TCP)"| DB["gamedbd\nGameDBServer\nWDB (24 tabelas)"]
    GD <-->|"UniqueNameClient (TCP)"| UN["uniquenamed\nUniqueNameServer\nWDB (4 tabelas)"]
    GD <-->|"GFactionClient (TCP)"| GF
    GD <-->|"GAuthClient / GAntiCheatClient"| AUX["gauthd / gacd\n(fora de escopo F03)"]
    GF <-->|"GFactionDBClient (TCP)"| DB
    GF <-->|"UniqueNameClient (TCP)"| UN
    GD -.->|"UDP/TCP"| LOG["logservice\nLogclient"]
    DB -.->|"UDP/TCP"| LOG
```

| Serviço | Papel comprovado (`PROVEN` via `.symtab` e `gamesys.conf`) | Interfaces / Conexões |
|---|---|---|
| **`glinkd`** | Gateway TCP de borda: handshake `Challenge`/`Response`/`KeyExchange` (`ARCFourSecurity`), transição de estados (`GLoginServer` → `GRoleList` → `GSelectRoleServer` → `GDataExchgServer`), controle de limite de conexões (`SetUserCountLimit`, `SetHalfLoginLimit`), roteamento de `C2SGamedataSend`/`S2CGamedataSend` para `gs` e pacotes sociais/comerciais para `gdeliveryd`/`gfactiond`. | Aceita clientes (`GLinkServer1..4`); conecta em `gdeliveryd`, `gs` (`GProviderServer1..4`), `gfactiond` e `logservice`. |
| **`gdeliveryd`** | Coordenador central de sessão e economia assíncrona: gerencia usuários online (`UserContainer`, `max_player_num = 6000`), máquina de estados de troca P2P (`GNET::Transaction`), correio (`PostOffice`), casa de leilões (`AuctionObj`), Bolsa de Ouro (`StockExchange`), mercado de pontos (`CardMarket`) e agendamento de guerras territoriais (`BattleManager`). | Aceita `glinkd` e `gs`; conecta em `gamedbd`, `uniquenamed`, `gfactiond`, `gauthd`, `gacd` e `logservice`. |
| **`gamedbd`** | Servidor exclusivo de persistência transacional sobre `WDB::StorageEnv` (`24` tabelas, `checkpoint_interval = 60 s`). Executa todas as leituras/escritas de personagens, inventário, equipamento, banco, tarefas, clãs, leilões, correio, Bolsa de Ouro e logs econômicos (`shoplog`, `translog`). | Aceita `gdeliveryd` e `gfactiond` (`GameDBServer`); envia telemetria ao `logservice`. |
| **`uniquenamed`** | Autoridade de unicidade de nomes e alocação de IDs em duas fases (`PreCreateRole`/`PostCreateRole`, `PostDeleteRole`, `PreCreateFaction`/`PostCreateFaction`, `PostDeleteFaction`, `RolenameExists`, `UserRoleCount`) sobre `4` tabelas `WDB` (`config`, `uidrole`, `unamefaction`, `unamerole`). | Aceita `gdeliveryd` e `gfactiond` (`UniqueNameServer`). |
| **`gfactiond`** | Serviço dedicado de guildas/facções: criação, convite, expulsão, promoção (`DBFactionPromote`), evolução (`DBFactionUpgrade`), cache de membros online (`Factiondb`, `OpSyncState`) e avisos. | Aceita `glinkd`, `gdeliveryd` e `gs`; conecta em `gamedbd` (`GFactionDBClient`) e `uniquenamed`. |

### 6.4 Modelo conceitual de persistência e evidências de `SRV-14` / `SRV-16` (`PROVEN`)

1. **Motor de armazenamento (`WDB::StorageEnv`):**
   - Banco embarcado chave-valor transacional (arquitetura Berkeley DB encapsulada pelo namespace `WDB`), com `Storage::find`, `Storage::insert`, `Storage::lock`, cursores (`Storage::Cursor::walk`), snapshots (`snapshot_create`), backup quente (`save_for_wbackup`), compressão configurável (`Compressor`/`Uncompressor`) e **`checkpoint_interval = 60 s`** (WAL em `dblogswdb/`, dados em `dbdatawdb/`).
2. **Organização lógica em 24 tabelas (`gamedbd`) + 4 tabelas (`uniquenamed`):**
   - **Identidade e personagem:** `user`, `base`, `status`, `rolename`, `waitdel`, `clsconfig` (templates iniciais por classe), `config` (contadores/metadados).
   - **Inventário e progressão:** `inventory` (`GRolePocket`), `equipment`, `storehouse`, `task`, `gtask`.
   - **Social e guildas:** `friends`, `factioninfo`, `factionname`, `userfaction`, `city` (territórios).
   - **Economia assíncrona e auditoria:** `mailbox`, `messages`, `auction`, `sellpoint`, `order` (Bolsa de Ouro), `shoplog`, `translog`.
   - **Unicidade (`uniquenamed`):** `config`, `uidrole`, `unamerole`, `unamefaction`.
3. **Separação entre estado persistente e temporário (`PROVEN`):**
   - **Temporário em memória:** sessões de rede (`glinkd`), mapa de jogadores online (`UserContainer`), sessões de troca em andamento (`GNET::Transaction` em `gdeliveryd`), estado vivo de combate/posição/IA em `gs` (`World_gs01` e instâncias).
   - **Persistente transacional:** gravado exclusivamente via RPCs no `gamedbd` e `uniquenamed`, nunca diretamente por `gs` ou `glinkd` em disco.
4. **Evidências diretas em código decompilado (Ghidra — `gamedbd`) para `SRV-14` e `SRV-16`:**
   - **Salvamento resiliente de personagem (`PutRole::Server` @ `0x080724e8`, `SRV-16`):** antes de gravar, atualiza telemetria em `GameDBManager::UpdateLevel`/`UpdateMoney`/`UpdateRole` (somando dinheiro de bolso + banco) e executa `PutRole::SaveData` em laço de retentativa com backoff (`usleep(100000)` → `usleep(1000000)`, até `2` retentativas) para absorver contenção transitória de lock/transação no `WDB`.
   - **Sincronização atômica auxiliar (`WriteRestSyncData` @ `0x0804f2cc`, `SRV-14`/`SRV-16`):** grava condicionalmente o `storehouse` (quando `data_mask & 1`) e o vetor `GShopLog` na tabela `shoplog` (com ID monotônico `GameDBManager::GetShoplogid()`, marcando `data_mask |= 8`) **dentro da mesma `WDB::Transaction`** das operações de correio/leilão/comércio.
   - **Troca P2P anti-duplicação (`TradeInventory::Server` @ `0x08070258`, `TradeSave::Server` @ `0x08070eae` + `GNET::Transaction` em `gdeliveryd`, `SRV-16`):** `gdeliveryd` conduz uma máquina de 7 estados (`_TState_Init` → `_Init_half` → `_SetPossession` → `_Exchange` → `_Ready_half` → `_Ready` → `_Confirm_half`) e aciona `TradeConfirm::Write2DB` → `TradeSave::Server`, que abre **uma única `WDB::Transaction`** envolvendo os inventários de ambos os jogadores, impedindo duplicação ou perda parcial em caso de queda.
   - **Leilão e reembolso atômicos (`DBAuctionBid::Server` @ `0x08096274`, `SRV-14`/`SRV-16`):** abre simultaneamente de 4 a 5 tabelas (`auction`, `inventory`, `mailbox`, `user`/`status` e `shoplog`) dentro de **uma única `WDB::Transaction`**, garantindo débito do novo lance, geração do correio de estorno ao licitante anterior e atualização do lote de forma indivisível.
   - **Bolsa de Ouro e pontos (`StockExchange` em `gdeliveryd` + `DBStockLoad`/`DBStockTransaction`/`DBStockBalance`/`DBStockCommission`/`DBStockCancel` + `TransMan::AddTrans`, `SRV-14`):** mantém livro de ordens em memória sincronizado com tabela `order` e trilha auditável em `translog`.

### 6.5 Resumo estrutural das configurações sanitizadas (`PROVEN` — allowlist estrita)
- **`gs.conf` (`233` seções, `948` campos estruturais permitidos, `993` omitidos):** define `World_gs01` (`base_path = world/`, `grid = {800,800,25,-10000.0,-10000.0}`), arenas (`b01/`), campos de batalha (`b30..b35/`), instâncias (`a01..a35/`, `grid = {80,80,25,-1000,-1000}` ou `50 m`), casas (`house1..6`), prisão (`jail/`) e pares `MsgReceiverTCP_*` + `MsgReceiverUNIX_*` (comunicação intra-host por Unix domain socket).
- **`ptemplate.conf` (`12` seções):** `allow_login_class_mask = 255`, multiplicadores globais `exp_bonus = 1000`, `drop_bonus = 1000`, `money_bonus = 1000`, `sp_bonus = 1000` (escala interna de taxas do servidor), e 8 seções de classe + `MESMD_ADJUST`, `TEAM_ADJUST`, `TOWN_REGION`.
- **`gamesys.conf` dos 5 serviços:** `zoneid = 1`, `aid = 1`, `max_player_num = 6000` (`gdeliveryd`), `4` gateways `GLinkServer1..4` (`version = 10206`, `compress = 0`), `checkpoint_interval = 60` (`gamedbd` e `uniquenamed`), buffers TCP `64 KiB` (`so_sndbuf/rcvbuf`) e limites de enfileiramento `ibuffermax/obuffermax = 1 MiB`. Nenhum IP, porta privada, senha, chave ou credencial foi exportado.

### 6.6 Comparação com `DEC-015`, `DEC-018`, `DEC-025` e `DEC-030` e recomendações para o REA

| Decisão REA | Alinhamento com os achados do PW 1.2.6 (`PROVEN`) | Divergências e recomendações para o REA (`PROPOSAL`) |
|---|---|---|
| **`DEC-015` (Economia híbrida autorregulada)** | O PW comprova a eficácia de **autoridade central transacional** (`gdeliveryd` + `gamedbd`) com commit atômico multi-tabela (`TradeSave`, `DBAuctionBid`, `WriteRestSyncData`) e trilha de auditoria (`shoplog`/`translog`) para impedir duplicação (`SRV-14`/`SRV-16`). | No REA, unificar jogadores humanos e bots sob o mesmo **Economy Engine** transacional em SQLite/PostgreSQL com *ledger* (partidas dobradas / IDs de transação idempotentes) em vez de blobs `Octets` opacos em BDB. |
| **`DEC-018` (Grupos e guildas modulares)** | O PW isola guildas em serviço dedicado (`gfactiond`) com reserva de unicidade em 2 fases (`uniquenamed`) e cache de membros online. | No REA, manter o **Social Engine** como módulo lógico desacoplado (não obrigatoriamente um processo separado no modo offline-first), adicionando tesouraria auditável, permissões granulares e autonomia para bots (`Guild Controller`). |
| **`DEC-025` (Arquitetura híbrida desacoplada)** | O PW demonstra os benefícios de desacoplar simulação (`gs`), roteamento (`gdeliveryd`) e persistência (`gamedbd`), além de contratos binários explícitos (`GNET::Marshal`). | **Não replicar** o acoplamento a 6+ daemons Linux ELF32 + BDB no MVP offline-first do REA. Adotar **monólito modular** (C#/.NET Game Core + contratos versionados + SQLite WAL em modo local), mantendo as fronteiras de serviço (`Gateway`, `Session/Economy`, `WorldSim`, `Persistence`) prontas para extração futura em multiplayer. |
| **`DEC-030` (Testes, distribuição e atualizações)** | O PW usa `checkpoint_interval = 60 s`, `snapshot_create` e `save_for_wbackup`, mas armazena structs binárias `Octets` sem migração versionada explícita de esquema. | No REA, **Save Manager** deve combinar SQLite em modo `WAL` + `schema_version` explícita + backups atômicos antes de migrações + validação determinística no `Simulation Lab`, garantindo rollback seguro sem perda silenciosa de progresso. |

### 6.7 Planejamento da investigação de **`gs`** para **F04 — Atributos, combate e progressão**
- **Alvo principal:** `/PWServer/gamed/gs` (`135.643.138 B` ≈ `129,36 MiB`), além da leitura seletiva de cabeçalho/tabelas de `/PWServer/gamed/config/elements.data` (`15,88 MiB`) para reconciliação com o cliente 1.2.6.
- **Estratégia enxuta para F04 (evitando análise integral de 129 MiB):**
  1. Extração seletiva de `gs` para `D:\REA-PW-Lab\server-samples\f04\gs` (`:ro`, SHA-256 registrado).
  2. Triagem imediata com `readelf -h -d -S -Ws` para confirmar: (a) presença de `.symtab` e DWARF (como em `gdeliveryd`), (b) se `libskill` está estaticamente vinculado dentro de `gs`, e (c) endereços exatos das funções de atributos, dano, mitigação, acerto/esquiva, crítico e XP/nível.
  3. Importação em `/data/ghidra-projects/lab005f-server` com **`-noanalysis`** + script direcionado de decompilação exclusivo para os itens do backlog **`SRV-01`, `SRV-02`, `SRV-03`, `SRV-04`, `SRV-05` e `SRV-10`**.

> **Estado de F03:** **CONCLUÍDO** (autorização para F04 concedida e executada abaixo).

---

## 7. F04 — Atributos, combate e progressão (`gs` e `elements.data`)

### 7.1 Integridade, perfil ELF/DWARF de `gs` e reconciliação de `elements.data` (`PROVEN`)

- **Binário extraído exclusivamente:** `/PWServer/gamed/gs` → `D:\REA-PW-Lab\server-samples\f04\gs` (somente leitura `attrib +R`, montado `:ro`).
  - **Tamanho exato:** `135.643.138 B` (`129,36 MiB`).
  - **SHA-256:** `812ced58a8be6f3578979421dddb6a7d8a95049a3ae0ee8ce1b79fca830e7c8e`.
  - **Perfil ELF/DWARF:** `ELF32` (`Intel 80386`, LE, SysV, entry `0x0804d480`), `GCC 3.3.3 20040412 (Red Hat Linux 3.3.3-7)`, **`86.833` símbolos em `.symtab`**, **DWARF completo** (`.debug_info = 103,22 MiB`), `DT_NEEDED` = `libtask.so`, `libstdc++.so.5`, `libm.so.6`, `libgcc_s.so.1`, `libpthread.so.0`, `libc.so.6`. **`libskill` está estaticamente vinculado dentro de `gs`** (dispensando extração de biblioteca adicional em F05!).
- **Comparação por streaming (em memória) de `elements.data` (servidor vs. cliente `PW 126 CLIENTE`):**
  - Servidor `/PWServer/gamed/config/elements.data`: `16.649.938 B`, `ver=7`, `sig=12288`, `ts=0x00000671`, SHA-256 **`e5f294ed6ce90191687c73a2875cc336f9138f71b4e93f76c08a40b040d4ec6b`**.
  - Cliente `PW 126 CLIENTE/element/data/elements.data`: `16.649.938 B`, `ver=7`, `sig=12288`, `ts=0x00000671`, SHA-256 **`e5f294ed6ce90191687c73a2875cc336f9138f71b4e93f76c08a40b040d4ec6b`**.
  - **Resultado:** **`100%` IDÊNTICOS BYTE A BYTE** (garantindo equivalência exata de `List 71`, `List 72` e `List 77` entre cliente e servidor).
- **Evidências geradas em `/data/evidence/` (SHA-256) e projeto Ghidra `/data/ghidra-projects/lab005f-server:/gs` (`-noanalysis`):**
  - `lab005f-f04-manifest.txt`: `02957befbad893b23176d764109f83cb56dd450d1596c4b4f3f14873dab2b2d6`
  - `lab005f-f04-gs-profile.txt`: `c7d90a8945a55c4f1d1a097b428a79c424af77b4fb8876cb8e875c21e7ab025f`
  - `lab005f-f04-gs-asm.txt`: `deb018c3f8b8c1f33e512741acf98248ad51cfeff3783c11b373610f050193ce`
  - `lab005f-f04-gs-decomp.txt`: `7cdb7d3e0fa31969d5f2c0ff2a2c2f9bf13db7d143376c34bb111c255e57619d`

### 7.2 Fórmulas comprovadas no servidor `gs` (`PROVEN` — assembly + Ghidra + validação sintética)

> Todas as fórmulas abaixo foram verificadas simultaneamente em **assembly x86/x87 (`objdump -d`)**, **constantes IEEE-754 de `.rodata`**, **pseudocódigo Ghidra** e **cálculo sintético independente em Python**. As funções auxiliares universais de escala são (`0x08099f0e` e `0x08099f6a`, `0x084eb3e4 = 0.01f`, `0x084eb3e8 = 0.5f`):
> $$\text{Result}(b, f, p) = \max\!\left(0,\; \operatorname{trunc}\!\left(0{,}5 + 0{,}01\cdot(p+100)\cdot(b+f)\right)\right), \qquad \text{Result2}(b, p, post) = \max\!\left(0,\; \operatorname{trunc}\!\left(0{,}5 + 0{,}01\cdot(p+100)\cdot b\right) + post\right)$$

#### 1. `SRV-01` — Conversão de atributos primários em secundários (`property_policy::*`)
- **HP e MP Máximos (`UpdateLife` @ `0x0811df3c`, `UpdateMana` @ `0x0811dfdc`, `__GetVitHP` @ `0x080e7518`, `__GetEngMP` @ `0x080e7552`):**
  - Tipos: `int32`. Coeficientes `vit_hp` (`+0x4a8`) e `eng_mp` (`+0x4ac`) carregados por classe (`0..7`) de `List 71`.
  - $\text{MaxHP} = \text{Result}(\text{base\_hp} + \text{VIT}_{\text{enh}}\cdot \text{vit\_hp},\; \text{flat\_hp},\; \text{pct\_hp})$; $\text{MaxMP} = \text{Result}(\text{base\_mp} + \text{INT}_{\text{enh}}\cdot \text{eng\_mp},\; \text{flat\_mp},\; \text{pct\_mp})$.
  - **Regeneração (`UpdatePlayerMPHPGen` @ `0x08097330`):** $\text{HPGen} = \text{Result2}(\text{base}+\text{enh}+\lfloor\text{VIT}/5\rfloor,\; \text{pct},\; 0)$; $\text{MPGen} = \text{Result2}(\text{base}+\text{enh}+\lfloor\text{INT}/10\rfloor,\; \text{pct},\; 0)$.
- **Ataque Físico (`UpdateAttack` @ `0x08096d7c`):**
  - Constantes `.rodata`: `0x084eb234 = 0.6666667f` ($\frac{2}{3} = \frac{100}{150}$), `0x084eb238 = 0.5f`.
  - Para arma corpo a corpo (`weapon_type == 0`, usa `STR`) ou à distância (`weapon_type == 1`, usa `AGI`):
    $$P_{\text{phys}} = \operatorname{trunc}\!\left(0{,}5 + \frac{2}{3}\cdot\text{Attr}\right), \qquad \text{PAtk}_{\min/\max} = \text{Result}\!\left(\text{weapon}_{\min/\max} + \text{flat},\; \text{base}_{\min/\max},\; P_{\text{phys}} + \text{pct}\right)$$
  - *Exemplo validado:* `STR=300, weapon=500, base=10, pct=20` $\Rightarrow P_{\text{phys}}=200 \Rightarrow \text{Result}(500, 10, 220) = \operatorname{trunc}(0{,}5 + 3{,}20\cdot 510) = \mathbf{1.632}$.
- **Ataque Mágico (`UpdateMagic` @ `0x080970aa`):**
  - $\text{MAtk}_{\min/\max} = \text{Result}(\text{base}_{\min/\max} + \text{flat},\; \text{weapon\_m}_{\min/\max},\; \text{INT} + \text{pct})$ *(escala `1 + INT/100`)*.
  - *Exemplo validado:* `INT=300, weapon=600, base=10, pct=0` $\Rightarrow \operatorname{trunc}(0{,}5 + 4{,}00\cdot 610) = \mathbf{2.440}$.
- **Defesa Física (`UpdateDefense` @ `0x0809720e`) e 5 Defesas Mágicas (`UpdateMagic` @ `0x080970aa`):**
  - Constantes `.rodata`: `0x084eb248 = 0x084eb250 = 0.04f`, `0x084eb24c = 0x084eb254 = 0.5f`.
  - **Física:** $P_{\text{pdef}} = \operatorname{trunc}(0{,}5 + 0{,}04\cdot(3\,\text{STR} + 2\,\text{VIT}))$, $\text{PDef} = \text{Result2}\!\left(\text{base}+\text{flat},\; P_{\text{pdef}}+\text{pct},\; \lfloor(\text{STR}+\text{VIT})/4\rfloor\right)$.
  - **5 Mágicas ($k \in \{0..4\}$):** $P_{\text{mdef}} = \operatorname{trunc}(0{,}5 + 0{,}04\cdot(3\,\text{INT} + 2\,\text{VIT}))$, $\text{MDef}_k = \max\!\left(0,\; \text{Result}(\text{base}_k, \text{flat}_k, P_{\text{mdef}}+\text{pct}_k) + \lfloor(\text{INT}+\text{VIT})/4\rfloor\right)$.
  - *Exemplo validado:* `STR=100, VIT=100, base+flat=2000, pct=0` $\Rightarrow P_{\text{pdef}}=20, \text{post}=50 \Rightarrow \mathbf{2.450}$.
- **Precisão (`attack`) e Esquiva (`armor`) (`UpdateAttack` @ `0x08096d7c`, `UpdateDefense` @ `0x0809720e`, `__GetBasicAttackRate` @ `0x080e7a56`, `__GetBasicArmor` @ `0x080e7a90`):**
  - $\text{Attack} = \max(0, \operatorname{trunc}(0{,}5 + 0{,}01\cdot(100+\text{pct})\cdot(\text{AGI}\cdot\text{atk\_rate}_c + \text{base} + \text{flat})))$.
  - $\text{Armor} = \text{Result}(\text{AGI}\cdot\text{armor\_rate}_c,\; \text{flat},\; \text{pct})$.
- **Taxa de Crítico (`UpdateCrit` @ `0x08097430`):**
  - Constantes: `0x084eb258 = 0.05f`, `0x084eb25c = 0.001f`, teto **`0x5f = 95%`** (`cmp $0x5f, %eax`).
  - $\text{Crit}_{\text{total}} = \min\!\left(95,\; \text{Crit}_{\text{base+equip}} + \operatorname{trunc}(\text{AGI}\cdot 0{,}05 + 0{,}001)\right)\%$.
  - *Exemplo validado:* `base=1, AGI=200` $\Rightarrow \mathbf{11\%}$; `base=1, AGI=2000` $\Rightarrow \mathbf{95\%}$ (teto rígido ausente no cliente).
- **Velocidade de Ataque (`UpdateAttack` @ `0x08096d7c`) e Movimento (`UpdateSpeed` @ `0x08096a40`):**
  - Intervalo de ataque $t$ em ticks de `50 ms`: $t = \operatorname{clamp}(\text{Result}(t_{\text{base/arma}}, \text{flat}, \text{pct}),\; 4,\; 300)$ (fallback `50` ticks se arma `< 4`). Logo **`APS` máximo = `20 / 4 = 5,00 atk/s`**. Ponto de impacto: $\operatorname{trunc}(0{,}8\cdot t) - 1$ ticks (`0x084eb244 = 0.8f`).
  - Velocidades de movimento (`float32`): piso `0,1 m/s`, tetos **`walk <= 8,0 m/s`**, **`run <= 15,0 m/s`**, **`flight <= 20,0 m/s`** (`0x084eb21c/18/14`).

#### 2. `SRV-02` — Pontos livres e progressão de atributos por nível
- `player_template::GetStatusPointPerLevel()` @ `0x080894a8`: retorna **`5` pontos fixos por nível** (`int32`).
- `gplayer_imp::PlayerSetStatusPoint(vit, eng, str, agi)` @ `0x0807444e`: valida `uint32` sem overflow (`avail >= cada` e `avail >= soma`), atualiza os 4 atributos e recarrega equipamentos/stats.
- `player_template::__LevelUp` @ `0x080e71b0`: incrementa `base_hp += lvl_hp`, `base_mp += lvl_mp` e usa incremento diferencial discretizado $\operatorname{trunc}((L+1)\cdot c) - \operatorname{trunc}(L\cdot c)$ para `PAtk`, `MAtk`, `PDef` e `5× MDef` usando os coeficientes de **`List 71`** (**resolve `PW-H02`**).
- Limites: `GetMaxLevelLimit()` @ `0x080eafc6` = **`150` (`0x96`)**; `GetMaxLevel()` @ `0x08089494` lê o teto da instância; guarda interna em `__LevelUp`: `1 <= L <= 10000`.

#### 3. `SRV-03` & `SRV-04` — Pipeline exato de combate (`HandleAttackMsg` @ `0x080ad250` + `AttackJudgement` @ `0x080ace18`)
1. **Rolagem de dano bruto (`MakeAttackMsg` @ `0x080ad6ce`, `GenerateAttackDamage` @ `0x080b0c40`):** físico uniforme `Rand(PAtk_min, PAtk_max) + PhysicRune`; 5 elementais via `normalrand(min_k, max_k)`.
2. **Probabilidade de acerto vs. esquiva (`AttackJudgement` @ `0x080ace18`, `SRV-04`):**
   $$P_{\text{hit}} = \operatorname{clamp}\!\left(\frac{\text{Attack}}{\text{Attack} + \lfloor\text{Armor}_{\text{def}} / 2\rfloor},\; 0{,}05,\; 0{,}95\right) \quad (\texttt{0x084ee68c}=0{,}05f,\;\texttt{0x084ee688}=0{,}95f)$$
   Se `abase::RandUniform() > P_hit` ⇒ **MISS** (`return 0`). Se ataque à distância abaixo de `short_range` (`param_4 != 0`) ⇒ dano físico `/ 2`.
   - *Exemplos validados:* `(1000, 2000) → 50,0%`; `(1000, 10000) → 16,67%`; `(1000, 0) → 95,0%` (teto).
3. **Redução por defesa (`player_template::GetDamageReduce` @ `0x080b1290`, `SRV-03`):**
   $$R(D, L_{\text{atacante}}) = \min\!\left(0{,}90,\; \frac{D}{D + 40{,}0\cdot L_{\text{atacante}} - 25{,}0}\right) \quad (\texttt{float32}:\; \texttt{0x084ee8a8}=40{,}0f,\;\texttt{0x084ee8ac}=25{,}0f,\;\texttt{0x084ee8b0}=0{,}90f)$$
   - Aplica $(1 - R)$ no físico e em cada um dos 5 canais mágicos (após checar bitmask `immune_type`).
   - No canal físico, aplica em seguida **`gactive_imp::DoDamageReduce` @ `0x080b0c80`**: multiplica por $(100 - \min(75, \text{dmg\_reduce}))\cdot 0{,}01$ (redução percentual adicional de itens/buffs com teto **`75%`**, `0x4b`).
4. **Ajustes PvP, PvE (`List 72`) e Camadas (Chão/Ar/Água):**
   - **PvP (`gplayer_imp::AdjustDamage` @ `0x080761d2`):** fator **`0,25×`** (`0x084ea2e8`, redução de `75%` no PvP) ou **`0,125×`** (`0x084ea2ec`, com penalidade de camada ar↔chão/água).
   - **PvE (`gnpc_imp::AdjustDamage` @ `0x0809f7a4`):** aplica **`GetAttackLevelPunishment(L_atk - L_npc)`** (coluna `f5` de `List 72`) e **`0,50×`** (`0x084ec2d8`) quando há penalidade de camada.
5. **Acerto Crítico (`HandleAttackMsg` @ `0x080ad250`):** sorteio inteiro `abase::Rand(0, 99) < crit_rate` ⇒ marca bit `0x10` e dobra o multiplicador (**`2,0×` fixo**, `fStack_54 += fStack_54`).
6. **Filtros de buffs, soma, arredondamento e piso:** `EF_AdjustDamage` → `EF_DoDamage` → soma dos 6 canais → $\max\!\left(1,\; \operatorname{trunc}(0{,}5 + \text{sum}\cdot\text{factor})\right)$.
   - *Exemplo completo validado (PvP):* `raw=2000, D=3975, L_atk=100, dmg_reduce=20%, PvP=0.25`: $R=0{,}50 \Rightarrow 1000 \cdot 0{,}80 = 800{,}0 \Rightarrow$ normal = **`200`**, crítico = **`400`**.

#### 4. `SRV-05` — Consumo real de `List 72` (`PARAM_ADJUST_CONFIG`) (`PROVEN` — resolve `PW-H01`)
- Vetor `level_adjust[200]` (stride `20 B` = `5 floats`), indexado por `clamp(L_player - L_mob, -100, +99) + 100`:
  - `f1 (+0x00)` = multiplicador **XP**, `f2 (+0x04)` = **SP** (`GetExpPunishment` @ `0x080894d4`).
  - `f3 (+0x08)` = **Moedas**, `f4 (+0x0c)` = **Drop de Itens** (`GetDropPunishment` @ `0x080a3f9a`).
  - `f5 (+0x10)` = **Dano PvE** (`GetAttackLevelPunishment` @ `0x080a3f34`).
- Vetores de grupo (`SetTeamBonus` @ `0x08100c5e`): `member_count <= 6`, `class_count <= 8`, multiplicador `team_member[n] + team_class[c]` para XP e SP quando `(max_lvl - min_lvl) < 20`.

#### 5. `SRV-10` — Experiência, divisão em grupo, penalidade por morte e tipos numéricos (`PROVEN`)
- **`player_template::__GetLvlupExp` @ `0x080e7794`:** para $L \le 150$, consulta `List 77` (`int32`); **acima de `150`, cai em fallback `500 * L * L` (`int32`)** — descontinuidade abrupta (`L=150: 1.750.000.000` vs. `L=151: 11.400.500`) e **overflow de `int32` em $L \ge 2.073$**!
- **`gplayer_imp::IncExp` @ `0x0806a200`:** aplica multiplicador `1,5×` (`0x084e9b2c`) quando bônus ativo; zera XP se `level >= GetMaxLevel()`; acumula `exp` e `sp` em **`int32` com sinal** (overflow acima de `2.147.483.647`).
- **`player_team::DispatchExp` @ `0x0810047e`:** aplica `GetExpPunishment(max_lvl - mob_lvl)` + `SetTeamBonus` (se `max_lvl - min_lvl < 20`) e divide proporcionalmente ao nível efetivo $\max(20, L_i) / \sum_j \max(20, L_j)$ (arredondamento `+0,5f`).
- **`player_template::__GetResurrectExpReduce` @ `0x080e7aca`:** tabela `float` por nível para perda percentual de XP ao morrer.

### 7.3 Reconciliação Cliente (`PW126-CATALOGO-FORMULAS.md`) vs. Servidor (`gs`)

| Fórmula / Tabela no Cliente (`LAB-005D`) | Classificação vs. Servidor `gs` | Divergência / Detalhe comprovado |
|---|---|---|
| **`PW-F01` — Redução de dano por defesa** | **Parcialmente equivalente (UI aproximada)** | Mesma forma $D/(D+40L-25)$ com teto `90%`, porém cliente usa `int32` truncado e **nível próprio** (`L_self`), enquanto `gs` usa **`float32` contínuo** e **nível do atacante** (`L_atk`) + camada extra `DoDamageReduce` (cap `75%`). |
| **`PW-F02` — Taxa de acerto crítico** | **Parcialmente equivalente** | Mesma fórmula base `+1% / 20 AGI` (`0.05f * AGI + 0.001f`), porém o **`gs` impõe teto rígido em `95%`** (`0x5f`) ausente no cliente. |
| **`PW-F03` — Intervalo de ataque / APS** | **Idêntica (com clamps no servidor)** | Mesma quantização em ticks de `50 ms` (`APS = 20/t`); `gs` impõe clamp `[4, 300]` ticks (`APS_max = 5,00`) e calcula ponto de impacto em `trunc(0.8*t) - 1`. |
| **`PW-F04` — Distribuição de pontos** | **Idêntica** | `PlayerSetStatusPoint` aplica exatamente `STR/AGI/INT/VIT` com guarda anti-overflow `uint32`. |
| **`PW-T03` / `PW-H01` (`List 72` `PARAM_ADJUST_CONFIG`)** | **Confirmada no servidor (ausente no cliente)** | Todas as 5 colunas (`XP, SP, Moeda, Drop, Dano PvE`) + bônus de grupo (`membros + classes`) são consumidas em `gs`. |
| **`PW-T01` / `PW-H02` (`List 71` `CHARRACTER_CLASS_CONFIG`)** | **Confirmada no servidor** | Consumida por `__GetVitHP`, `__GetEngMP`, `__GetBasicAttackRate`, `__GetBasicArmor` e `__LevelUp`. |
| **`PW-F23` / `PW-T02` (XP níveis 1–150)** | **Idêntica para `L=1..150` / Diferente para `L>150`** | `elements.data` tem SHA-256 idêntico; acima de `L=150`, `gs` usa fallback descontínuo `500 * L^2` em `int32`. |

### 7.4 Comparação com `DEC-004`, `DEC-005`, `DEC-006`, `DEC-007` e `DEC-010` (sem alterar o repositório oficial)
- **`DEC-004` (6 classes iniciais expansíveis):** `gs` limita `class_id < 8` em código compilado (`if (param_2 < 8)` em `player_template`). No REA, manter tabela de classes 100% orientada a dados sem limite fixo de 8 slots.
- **`DEC-005` (4 atributos fundamentais extensíveis):** as relações do PW (`STR/AGI` → `+2/3%` PAtk, `INT` → `+1%` MAtk, `3*STR+2*VIT` → PDef, `3*INT+2*VIT` → MDef, `VIT` → HP, `INT` → MP) servem de referência histórica clara, mas exigem no REA curvas configuráveis com retornos decrescentes para evitar explosão linear em níveis altos.
- **`DEC-006` (Progressão infinita e segurança numérica):** **`gs` comprova na prática os riscos de `int32` + tabelas finitas**: platô artificial em `1,75B` (`L=104..150`), quebra descontínua `500*L^2` em `L=151` e **overflow `int32` em `exp/sp`** (`> 2,14B`) e `500*L^2` (`L >= 2073`). Confirma integralmente a escolha do REA por `int64`/`BigInteger` (`DEC-025`) e curvas analíticas contínuas sem teto rígido.
- **`DEC-007` (Combate modular):** a mitigação hiperbólica dependente do nível do atacante ($D/(D+40L_{\text{atk}}-25)$) e a separação entre defesa, redução percentual (`DoDamageReduce`), ajuste PvP (`0,25×`) e camadas (`0,50×`) são referências sólidas; já o crítico linear (`+1%/20 AGI`, cap `95%`), o acerto `Atk/(Atk+Armor/2)` e o APS discretizado em ticks `50 ms` (cap `5,0`) devem ser substituídos pelas curvas assintóticas contínuas do REA.
- **`DEC-010` (Recursos `HP`/`EP`/`IP`):** alinhamento direto com `HP`/`MP`/`AP(Chi)` do `gs`, inclusive na regeneração passiva baseada em `VIT` e `INT`.

### 7.5 Matriz de cobertura `F04` (`6/6` concluídos) e proposta mínima para **F05**

| Item | Domínio | Estado F04 | Funções-chave comprovadas em `gs` |
|---|---|---|---|
| **`SRV-01`** | Atributos primário → secundário & `List 71` | **`PROVEN`** | `UpdateLife`, `UpdateMana`, `UpdateAttack`, `UpdateMagic`, `UpdateDefense`, `UpdateCrit`, `UpdateSpeed`, `UpdatePlayerMPHPGen`, `Result`/`Result2` |
| **`SRV-02`** | Pontos livres & ganho por nível | **`PROVEN`** | `GetStatusPointPerLevel` (`5`), `PlayerSetStatusPoint`, `__LevelUp`, `__UpdateBasic`, `GetMaxLevel`/`GetMaxLevelLimit` (`150`) |
| **`SRV-03`** | Dano, redução, PvP, camadas e crítico | **`PROVEN`** | `HandleAttackMsg`, `AttackJudgement`, `GetDamageReduce`, `DoDamageReduce`, `gplayer_imp::AdjustDamage`, `gnpc_imp::AdjustDamage`, `GenerateAttackDamage` |
| **`SRV-04`** | Probabilidade de acerto e esquiva | **`PROVEN`** | `AttackJudgement` (`0x080ace18`): `clamp(Atk / (Atk + Armor/2), 0.05, 0.95)` |
| **`SRV-05`** | Consumo de `List 72` (`PARAM_ADJUST_CONFIG`) | **`PROVEN`** | `GetExpPunishment`, `GetDropPunishment`, `GetAttackLevelPunishment`, `SetTeamBonus` |
| **`SRV-10`** | XP/SP, divisão em grupo e penalidade por morte | **`PROVEN`** | `__GetLvlupExp`, `IncExp`, `gnpc_imp::DispatchExp`, `player_team::DispatchExp`, `__GetResurrectExpReduce` |

- **Proposta mínima para F05 — Habilidades, buffs e equipamentos/refino (`SRV-06`, `SRV-07`, `SRV-08`, `SRV-09`):**
  - **Zero novas extrações de binários necessárias!** Como `libskill` já está estaticamente vinculado dentro de `D:\REA-PW-Lab\server-samples\f04\gs` (e já importado no projeto Ghidra `/data/ghidra-projects/lab005f-server:/gs`), **F05** pode reutilizar exclusivamente `gs` (`:ro`) já validado, realizando triagem via `readelf -Ws` + decompilação direcionada em Ghidra (`-noanalysis`) para:
    - **`SRV-06`:** `SkillWrapper::Attack` / `StateAttack` / `BlessMe` / `TakeEffect`, `pray_time` e redução de canalização (`-casting`).
    - **`SRV-07`:** `filter_man` e filtros de buffs/debuffs (empilhamento, renovação, dissipação, imunidades e interrupções).
    - **`SRV-08`:** `gplayer_imp::RefreshEquipment` / `equipment_item` / pedras / conjuntos / passivas e ordem exata de aplicação em `ROLEEXTPROP`.
    - **`SRV-09`:** tabela base de refinamento (`+1..+12`) no servidor (`Refine` / `refine_table`) e desgaste de durabilidade em combate (`DoWeaponOperation` / armaduras).

> **Estado de F04:** **CONCLUÍDO (`6/6` itens `PROVEN`)** (autorização para F05 concedida e executada abaixo, sem novas extrações).

---

## 8. F05 — Habilidades, buffs, equipamentos e refinamento (`SRV-06..SRV-09`)

### 8.1 Integridade e evidências geradas (`PROVEN` — zero novas extrações)
- Reutilizados exclusivamente `D:\REA-PW-Lab\server-samples\f04\gs` (`:ro`, SHA-256 `812ced58a8be6f3578979421dddb6a7d8a95049a3ae0ee8ce1b79fca830e7c8e`) e `/data/ghidra-projects/lab005f-server:/gs` (`-process gs -noanalysis -readOnly`).
- **Evidências preservadas em `/data/evidence/` (SHA-256):**
  - `lab005f-f05-symbols.txt`: `8d0374925f164023f51162deb3886b148180c7bda1c78fb127b60447f16ea850`
  - `lab005f-f05-gs-asm.txt`: `76831bd6a94885a434b426a3fde048f8744dca6defe123d79cad06d7f2ecf49f`
  - `lab005f-f05-gs-decomp.txt`: `8b6d4fa3fde07bac5987591d502fd0f5998dd2100d17ba1388c1525a48421158`

### 8.2 Habilidades — `SRV-06` (`SkillWrapper` e `libskill` embutido em `gs`) (`PROVEN`)
- **Registro e persistência:** mapa estático `std::map<uint, GNET::SkillStub const*>` + mapa por personagem `std::map<uint, SkillWrapper::PersistentData>` (`level`, `ability`, `overridden`).
- **Aprendizado (`SkillWrapper::Learn` @ `0x0831a23a`):** instancia `Skill::Create(id)`, valida `level < GetMaxLevel()` e `ability >= GetMaxability()`, invoca `Skill::Learn()` e, se `IsSenior()` (Cultivo Imortal/Demônio), desativa a versão inferior via `OverrideSkill(GetJunior())`.
- **Ciclo de conjuração e recarga (`Condition` @ `0x0831a74e`, `StartSkill` @ `0x0831ac7a`, `Skill::Run` @ `0x08319062`):**
  - Valida pré-requisitos (`Skill::Condition() == 0`) e recarga via `TestCoolDown(skill_id + 0x400)`.
  - `Skill::FirstRun(next_time, pray_time_mod)` aplica o modificador de canalização acumulado em `SkillWrapper + 0x10` (`IncPrayTime` @ `0x0831d432` / `DecPrayTime` @ `0x0831d44e`).
  - Execução em máquina de estados (`State1` = preparação/canalização, `State2` = execução/cálculo, `State3` = pós-execução). Interrupção (`Interrupt` @ `0x0831b532` ⇒ código `1`) e cancelamento (`Cancel` @ `0x0831b670` ⇒ código `2`) disparam `SendClientMsgSkillInterrupted`.
  - Aplicação no alvo (`SkillWrapper::Attack` @ `0x0831b7ae`): invoca `Skill::StateAttack()`, registra ameaça (`SetEnmity(GetEnmity())`), testa imunidades (`GetImmune()`) e envia `SendClientEnchantResult`.
- **Reconciliação de polinômios com `ElementSkill.dll` (`PW-F22`, D03-B):**
  - `Skill1Stub::State2::Calculate` (`0x08388c68`): dano adicional `SetPlus(3.9*L^2 + 52.2*L - 45.3)` (`0x08531850/58/60`), `SetRatio(0)`, `SetDamage(GetAttack())`, consumo de MP em `State2` = `0.8 * (7*L - 5)` (`0x08531848 = 0.8`, i.e., `80%` na execução + `20%` na canalização = `7*L - 5` total). *Exemplo validado (`L=10`):* `Plus = 866,7`, `MP_exec = 52,0` (`MP_total = 65`).
  - `Skill4Stub::State2::Calculate` (`0x08389768`) + `GetCoolingtime` (`0x083596c6`): `MP_exec = 0.8 * (9.8*L + 35.3)` (`0x08531900/08/10`), recarga = `25000 - 1000*L` ms. *Exemplo validado (`L=10`):* `MP_exec = 106,64`, `CD = 15.000 ms`.
  - **Conclusão cliente vs. servidor:** os coeficientes numéricos em `ElementSkill.dll` (`PW-F22a/b`) são **idênticos** aos do `gs`, mas no cliente servem apenas para pré-validação/tooltip; no servidor, `State2::Calculate` efetivamente injeta `Plus/Ratio/Damage/Decmp` no combate.

### 8.3 Buffs e debuffs — `SRV-07` (`filter_man` @ `0x08087b54..0x080be32a`) (`PROVEN`)
- **Arquitetura de despacho:** `std::multimap<int, filter*>` indexado por `filter_id` (`+0x10`) + **10 vetores de eventos por bitmask (`mask & 0x3ff`)**, incluindo `EF_TransRecvAttack` (`0x080880a4`, bit 1), `EF_Heartbeat` (`0x0808827e`, bit 2), `EF_AdjustDamage` (`0x080b092e`, bit 3), `EF_DoDamage` (`0x080b0a20`, bit 4), `EF_BeforeDeath`, `EF_TransSendAttack/Enchant` e `EF_TransRecvEnchant`.
- **Proteção contra reentrância:** `call_mask_keeper<N>` trava o bit do evento em `this + 0x1c`; remoções durante iteração marcam `filter->is_deleted (+0xd) = 1` e executam limpeza adiada via `RemoveDeletedFilter()` (`0x08095caa`).
- **Políticas de empilhamento, substituição e renovação (`filter_man::AddFilter` @ `0x08087b54`):**
  - `mask & 0x4000` (`UNIQUE`): **substitui** todas as instâncias existentes do mesmo `filter_id` (chama `RemoveFilterFromPool` + `Release` e insere o novo).
  - `mask & 0x8000` (`WEAK`): **rejeita** o novo filtro caso já exista um ativo com o mesmo `filter_id`.
  - `mask & 0x20000` (`MERGE`): **acumula/funde** chamando `existing->Merge(new_filter)` (`vtable +0x40`) e descarta o novo objeto.
  - Ausência desses bits: permite coexistência múltipla no `multimap`.
- **Modificação, dissipação e efeitos periódicos:** `ModifyFilter` (`0x080be32a`) atualiza parâmetros em tempo real; `ClearSpecFilter(mask)` (`0x08087fe8`) dissipa em lote por máscara (ex.: purificação, morte); `EF_Heartbeat` (`0x0808827e`) processa ticks periódicos (DoTs, regenerações, controle de movimento como `filter_Sleep`/`filter_Dizzy`/`filter_Silent`/`filter_Frozen`) e remove expirados.

### 8.4 Equipamentos, durabilidade e reparação — `SRV-08` (`PROVEN`)
- **Ativação iterativa em ponto fixo (`gplayer_imp::RefreshEquipment` @ `0x08073aec`):**
  1. Desativa todos os até `19` (`0x13`) slots equipados (`item_body::Deactivate`) e atualiza limites base (`UpdatePlayerLimit`).
  2. Executa laço `do { ... } while (changed && remaining > 0)`: testa `equip_item::VerifyRequirement` (`0x0816d1ee` — exige `location == 1`, `level >= req_lvl`, bitmask de classe, `STR/AGI/INT/VIT >= req` e **`durability > 0`**). Cada item ativado atualiza imediatamente `UpdatePlayerLimit`, permitindo que bônus de atributos de um item destravem requisitos de outros itens nas passagens seguintes.
  3. **`equip_item::OnActivate` (`0x0816dc84`):** aplica na ordem: (a) `EssenceActivate` (atributos base + pedras nos soquetes), (b) vetor de **addons normais + addon de refino** (`param_1 + 3`), (c) vetor de **addons de conjunto/especiais** (`param_1[0xb]`) via `addon_manager::Activate`.
  4. Recalcula todo o `ROLEEXTPROP` via `property_policy::UpdatePlayer` e ajusta `HP/MP` atuais caso excedam os novos tetos.
- **Durabilidade e consequência da quebra:**
  - **Arma (`weapon_item::OnAfterAttack` @ `0x0816e392`):** perde **`2` pontos brutos de durabilidade por ataque** (escala `100×` UI, confirmando `PW-F11`).
  - **Armadura (`equip_item::ArmorDecDurability` @ `0x0816f900`):** subtrai `delta`, trava em `0`.
  - **Quebra (`durability == 0`):** item não é destruído, mas falha em `VerifyRequirement` (`0 < durability`), perdendo 100% dos seus bônus no `RefreshEquipment` até ser reparado.
- **Reparação (`player_template::GetRepairCost` @ `0x08089574`, `item_list::GetRepairCost` @ `0x080b72ee`):**
  - $\text{Cost} = \operatorname{round}\!\left(\sum_i \text{repair\_fee}_i \cdot \frac{\text{max\_dur}_i - \text{cur\_dur}_i}{\text{max\_dur}_i}\right)$ (`float32` acumulado → `int64`). **Idêntica à fórmula `PW-F12` do cliente.** *Exemplo validado:* `missing=2500, max=10000, fee=4000` $\Rightarrow \mathbf{1.000}$.

### 8.5 Refinamento — `SRV-09` (`PROVEN` em assembly + `.data`/`.rodata` + `RandSelect`)
- **Funções comprovadas:** `gplayer_imp::RefineItemAddon` (`0x0807aa8a`), `equip_item::RefineAddon` (`0x0816d65a`), `abase::RandSelect` (`0x08086778`, usa `ARandomGen::RandomUniform()` com **subtração sequencial sem renormalização**), `refine_table` (`0x086eebc4`), `refine_factor` (`0x086eecc0`) e `refine_failed_type` (`0x086eecf4` = `{0: SUCCESS, 2: KEEP, 3: DROP -1, 4: ZERO +0}`).
- **Teto rígido:** `+12` (`if (level > 11) return 1`).
- **Tabela completa comprovada no servidor (`gs`):**

| Transição | Chance base (sem ticket) | Falha base | Com Pedra do Céu (`+15%`) | Com Pedra Maligna (`+3,5%`, cai `-1`) | `refine_factor[L+1]` (`0x086eecc0`) | Bônus (ex.: `base=20`) |
|---|---:|---|---:|---:|---:|---:|
| `+0 → +1` | **`50%`** | Mantém `+0` | `65%` | `53,5%` | `1,00` | `+20` |
| `+1 → +2` | **`30%`** | Zera (`+0`) | `45%` | `33,5%` | `2,00` | `+40` |
| `+2 → +3` | **`30%`** | Zera (`+0`) | `45%` | `33,5%` | `3,05` | `+61` |
| `+3 → +4` | **`30%`** | Zera (`+0`) | `45%` | `33,5%` | `4,30` | `+86` |
| `+4 → +5` | **`30%`** | Zera (`+0`) | `45%` | `33,5%` | `5,75` | `+115` |
| `+5 → +6` | **`30%`** | Zera (`+0`) | `45%` | `33,5%` | `7,55` | `+151` |
| `+6 → +7` | **`30%`** | Zera (`+0`) | `45%` | `33,5%` | `9,95` | `+199` |
| `+7 → +8` | **`30%`** | Zera (`+0`) | `45%` | `33,5%` | `13,00` | `+260` |
| `+8 → +9` | **`25%`** | Zera (`+0`) | `40%` | `28,5%` | `17,05` | `+341` |
| `+9 → +10` | **`20%`** | Zera (`+0`) | `35%` | `23,5%` | `22,30` | `+446` |
| `+10 → +11` | **`12%`** | Zera (`+0`) | `27%` | `15,5%` | `29,00` | `+580` |
| `+11 → +12` | **`5%`** | Zera (`+0`) | `20%` | `8,5%` | `37,50` | `+750` |

- **Fórmula de ganho por nível:** $\text{Bonus}(L) = \operatorname{trunc}(0{,}1 + \text{base\_addon} \cdot \text{refine\_factor}[L])$ (`0x0850ae3c = 0.1f`).
- **Proteção e refinamento garantido (`ext_reserved_prob != 0` em `List 107`):** `RefineItemAddon` seta `param_4[1] = 2.0f` (`KEEP`, absorvendo `100%` das falhas sem perda de nível em `RandSelect`) e **sobrescreve `p_succ` com `ticket.fail_reserve_level_prob[level]`** (Pérolas `k★` = `1.0f` até `+k` → `100%` garantido; Pedra do Céu e da Terra = tabela própria `100%..0,02%`).
- **Ausência de *pity* (`PROVEN`):** **não existe** qualquer contador de falhas consecutivas ou compensação progressiva no servidor.

### 8.6 Comparação com `DEC-005`, `DEC-007`, `DEC-008`, `DEC-009`, `DEC-010` e `DEC-031`
- **`DEC-005` / `DEC-007` / `DEC-010`:** o laço de ponto fixo de `RefreshEquipment` e a arquitetura orientada a eventos de `filter_man` (`UNIQUE`/`WEAK`/`MERGE` + proteção contra reentrância) são referências excelentes para o `Combat Engine` e o `Balance Engine` do REA.
- **`DEC-008` (Equipamentos):** a curva super-exponencial `refine_factor` (`37,5×` em `+12`) combinada com regressão punitiva para `+0` e ausência total de *pity* confirma a incompatibilidade do refinamento legado com `DEC-008` — o REA deve preservar evolução contínua sem regressão destrutiva e com orçamento de poder controlado.
- **`DEC-009` (Habilidades):** confirma que o legado acopla 823 subclasses C++ compiladas tanto em `ElementSkill.dll` quanto em `gs`; no REA, manter o `Skill Engine` 100% orientado a dados, aproveitando o modelo de fases (`Pray/Execute/Post`) e a separação de eventos `filter_man`.
- **`DEC-031`:** **não existe arquivo aprovado `decisions/DEC-031.md`** no repositório oficial `D:\Claude\REA-Perfect-World` (consta apenas 1 menção não aprovada em `SRC-006-REA-ANALYSIS.md`, sem texto decisório); registrado como **`NOT_DEFINED`** para evitar qualquer suposição.

### 8.7 Matriz de cobertura `F05` (`4/4` `PROVEN`) e proposta mínima para **F06**

| Item | Domínio | Estado F05 | Evidência principal em `gs` |
|---|---|---|---|
| **`SRV-06`** | Habilidades (`SkillWrapper` / `libskill`) | **`PROVEN`** | `Learn`, `Condition`, `StartSkill`, `Skill::Run`, `Interrupt`, `Cancel`, `Attack`, `Skill1/4Stub::State2::Calculate` |
| **`SRV-07`** | Buffs e debuffs (`filter_man`) | **`PROVEN`** | `AddFilter` (`UNIQUE`/`WEAK`/`MERGE`), `RemoveFilter`, `ModifyFilter`, `ClearSpecFilter`, `EF_Heartbeat`, `EF_AdjustDamage`, `EF_TransRecvAttack` |
| **`SRV-08`** | Equipamentos, durabilidade e reparação | **`PROVEN`** | `RefreshEquipment`, `VerifyRequirement`, `OnActivate`, `weapon_item::OnAfterAttack` (`-2`), `ArmorDecDurability`, `GetRepairCost` |
| **`SRV-09`** | Refinamento (chances, fatores, falhas, *pity*) | **`PROVEN`** | `RefineItemAddon`, `equip_item::RefineAddon`, `abase::RandSelect`, `refine_table`, `refine_factor` (`0..37,5`), `refine_failed_type`, zero *pity* |

- **Proposta mínima para F06 — Criaturas, IA, spawns, missões, economia e PRNG (`SRV-11`, `SRV-12`, `SRV-13`, `SRV-15` + complemento de `SRV-14`):**
  - Reutilizar `gs` e `gdeliveryd` já extraídos (`:ro`) + leitura seletiva **em memória** (ou extração mínima `< 2,5 MiB` se autorizado) de `/PWServer/gamed/config/aipolicy.data` (`231,9 KiB`), `/PWServer/gamed/config/world/npcgen.data` (`2,11 MiB`), `/PWServer/gamed/config/extra_drops.sev` (`38,4 KiB`) e `/PWServer/gamed/config/gshop.data` (`86,9 KiB`, já idêntico ao cliente) para comprovar `ai_policy`/`aggro_policy` (`SRV-11`), `npc_generator` (`SRV-12`), `tasks`/diárias pós-L150 (`SRV-13`), comissão final de leilão/Bolsa de Ouro em `gdeliveryd` (`SRV-14`) e o PRNG `ARandomGen` (`SRV-15`).

> **Estado de F05:** **CONCLUÍDO (`4/4` itens `PROVEN`, zero novas extrações)** (autorização para F06 concedida e executada abaixo, sem extrações para disco).

---

## 9. F06 — Criaturas, IA, spawns, missões, economia, loja premium e PRNG (`SRV-11..SRV-15`)

### 9.1 Leitura seletiva em memória dos 5 arquivos estáticos e reconciliação de hashes (`PROVEN` — zero extrações)

| Arquivo no VMDK (lido apenas em memória) | Tamanho (B) | SHA-256 (Servidor) | Comparação com Cliente 1.2.6 (`PW.zip`) | Cabeçalho / Estrutura comprovada |
|---|---:|---|---|---|
| `/PWServer/gamed/config/aipolicy.data` | `231.898` | `e4a0d4eabf6a9b02dfae1567978d37562d62ebc2055a5f36047989d7b487d3d6` | Exclusivo do servidor | `version = 0`, **`293` políticas de IA** |
| `/PWServer/gamed/config/world/npcgen.data` | `2.217.119` | `4217fc2e3a584dddfa1eedeb66b89ba32bb6d4d16c74176ddf8b5fc7243670c4` | Exclusivo do servidor | `version = 10`, **`12.972`** creature sets, **`2.237`** resource sets, **`1.157`** dynamics, **`455`** triggers |
| `/PWServer/gamed/config/extra_drops.sev` | `39.352` | `d1035f273e6f1998d96a1fb131ee12c7ed63f3c9cda57c055d0cbff5a063a768` | Exclusivo do servidor | `version = 1`, **`15`** tabelas de drops extras |
| `/PWServer/gamed/config/gshop.data` | `86.952` | `bcd05a3d0a7a81a926b1b47bb981852034f2d3231a0fb4418d28f2f706bb8181` | **`100%` IDÊNTICO** (mesmo SHA-256) | `ts = 1206433535`, **`64` itens** × `1.288 B` (`0x508`), `8` categorias (`exactEOF = true`) |
| `/PWServer/gamed/config/tasks.data` | `20.784.995` | `2c37bd5a069747efc8924c7139a9b1dc692622000e2a62cc163ea8312ffffaf2` | **`100%` IDÊNTICO** (mesmo SHA-256) | `version = 55`, **`2.817` missões-raiz** (`7.992` nós) |

- **Evidências geradas em `/data/evidence/` (SHA-256):**
  - `lab005f-f06-static-mem.txt`: `510639fa38285591ac5d6becc09ce5080ff44fe5ed842dbaac442afdcf22e53b`
  - `lab005f-f06-symbols.txt`: `3e43ea0f838c85074bc053da6e0a1106c6da7b206dcc96c69ea4ecdec9c76201`
  - `lab005f-f06-gs-decomp.txt`: `5c20e9c06b05bbffa6b830b45bd80c28afe2d5d73215ca1c3b915f9a5c09533b`
  - `lab005f-f06-db-decomp.txt`: `fad6474111966eae3643bd75d1db12449ac0af73594965e48b85076fefafc685`
  - `lab005f-f06-prng-asm.txt`: `bfa1f600b9ec2e5a0d4d84f94ad317eabdc96b7b749b7f4fea5d03e357831e87`

### 9.2 Criaturas e IA — `SRV-11` (`PROVEN`)
- **Gerenciamento de ameaça (`aggro_policy` @ `0x080cacf4..0x080caddc`):** `AggroGen` adiciona raiva (`aggro_list::AddRage`) e reinicia o temporizador (`+0x20 = aggro_time`) quando o topo muda; `OnHeartbeat` decrementa o temporizador a cada tick e, ao zerar, remove o alvo do topo (`RemoveFirst`) e promove o próximo ou encerra o combate. Suporta `BeTaunted`, `AggroFade`, `AggroAlarm` e `TryCryForHelp` (comportamento coletivo de pedido de socorro em grupo).
- **Decisão e comportamentos (`ai_policy` @ `0x080d7fa0..0x080e0154`):**
  - `OnAggro` ativa o estado de combate, dispara gatilhos de `aipolicy.data` (`SetAITrigger` / `TriggerEvent` para os `293` perfis de chefes/fases) e chama `DeterminePolicy` (até 3 tentativas de seleção de alvo).
  - `AddPrimaryTask` (`0x080e0154`) despacha **8 perfis comportamentais (`0..7`)**: `0=ai_melee_task`, `1=ai_range_task`, `2=ai_magic_task`, `3=ai_magic_melee_task`, `4=ai_fix_melee_task`, `5=ai_runaway_task`, `6=passivo`, `7=ai_fix_magic_task` — e, sob silenciamento (`seal_mode & 2`), alterna para `ai_silent_runaway_task` ou `ai_silent_task`. Retorno à origem controlado por `GetReturnHomeRange` (`0x080e0568`).
- **Morte e distribuição de drops (`gnpc_imp::OnDeath` @ `0x0809ebb6`):** executa habilidade de morte se configurada, chama `DispatchExp` (calcula maior causador de dano/grupo), notifica sistema de missões (`0x47`), dispara `gnpc_imp::DropItem` (que consome `List 38` + `extra_drops.sev` com `15` tabelas) e agenda limpeza do corpo (`PostLazyMessage`, teto `4.000` ticks).

### 9.3 Geração de criaturas e NPCs — `SRV-12` (`PROVEN`)
- **`npc_generator` (`0x080f38fa`, `0x080f36c4`, `0x080fa186`):** carrega `npcgen.data` (`ver=10`: `12.972` conjuntos de criaturas, `2.237` recursos, `1.157` dinâmicos e `455` controladores/triggers no mapa `world/`), registrando `spawner_ctrl` por ID (inclusive agendamentos por `crontab_t` em `InsertSpawnControl`).
- **Hierarquia de spawners:** `base_spawner` (`SetRegion`, `GeneratePos`, `Heartbeat` @ `0x0805f468` com `mutex_spinlock`) → `npc_spawner` (`SetRebornTime`, `SetGenLimit`, `CreateMobBase`) → `mobs_spawner`, `group_spawner` (líder + seguidores), `boss_spawner` (`CreateMasterMob` @ `0x080f6f46` + `CreateMinorMob`) e `server_spawner` (NPCs).
- **Relação `npcgen.data` ↔ `aipolicy.data` ↔ Missões:** cada `entry_t` de `npcgen.data` vincula o `tid` da criatura (`List 38`, que aponta para `id_strategy` em `aipolicy.data`) e o `controller_id`, acionável dinamicamente por `PlayerTaskInterface::SetMonsterController` (`0x081ff08e` → `world::TriggerSpawn` / `ClearSpawn`).

### 9.4 Missões — `SRV-13` (`PARTIAL_PROVEN` — fronteira explícita em `libtask.so`)
- **`tasks.data` (`20.784.995 B`, `ver=55`, `2.817` raízes):** **`100%` idêntico byte a byte** entre servidor e cliente (SHA-256 `2c37bd5a...`).
- **Integração comprovada em `gs` (`PlayerTaskInterface` @ `0x081fe22e..0x081ff3da`):**
  - `gs` delega a máquina de regras de missões à biblioteca dinâmica **`libtask.so`** (`DT_NEEDED`, via `OnTaskCheckDeliver`, `OnTaskCheckAward`, `OnTaskKillMonster`, `OnTaskTeamKillMonster`, `OnTaskMining`, `OnTaskPlayerLevelUp`, `OnTaskPlayerKilled`, `OnTaskCheckAllTimeLimits`).
  - `PlayerTaskInterface::DeliverExperience` (`0x081fe374`) aplica máscara `exp & 0x3fffffff` (teto `1.073.741.823` por entrega!) e filtro `anti_wallow::AdjustTaskExpSP`; `DeliverGold` (`0x081fe2e0`) aplica `anti_wallow::AdjustTaskMoney`; `UnitRand` (`0x081feb28`) usa `abase::Rand`; `SetMonsterController` (`0x081ff08e`) dispara/limpa spawns no mundo.
- **Lacuna explicitamente registrada:** como `libtask.so` não foi extraída (respeitando a proibição de novas extrações em F06), a tabela interna de coeficientes pós-`L150` dentro de `libtask.so` permanece `UNVERIFIED_EXTERNAL_SO` (não bloqueante para a arquitetura do REA).

### 9.5 Economia (`SRV-14` complemento) e Loja Premium (`gshop.data`) (`PROVEN`)
- **Comissão efetiva do leilão (`gamedbd` `DBAuctionTimeout::Server` @ `0x0809976c`):**
  - **Venda concluída:** constantes `.rodata` `0x081e91a8 = 0.95` (`double`) e `0x081e91b0 = 0.5` (`double`) ⇒ **comissão final efetiva = `5%`** (`seller_receives = trunc(0.5 + 0.95 * winning_bid)`), entregue por correio dentro da mesma `WDB::Transaction` que remove o lote. *Exemplos validados:* `bid = 50.000` ⇒ vendedor recebe `47.500` (taxa `2.500`); `bid = 1.000.000` ⇒ `950.000` (taxa `50.000`).
  - **Expiração sem lances (`bidder == 0`):** devolve o item + **`50%` do depósito** (`deposit >> 1`) ao vendedor; os outros `50%` são removidos da economia.
- **Bolsa de Ouro:** `StockExchange` (`gdeliveryd`) + `DBStock*` (`gamedbd`) com persistência na tabela `order`, auditoria em `translog` e taxa `2%` (`PW-F16`).
- **Loja Premium (`gshop.data` + `load_malldata` @ `0x081e8644` + `netgame::mall`):**
  - **`gshop.data`** é `100%` idêntico entre servidor e cliente (`86.952 B`, `64` itens × `1.288 B` [`0x508`], `exactEOF = true`), com `4` slots de oferta `(price, expire_time, duration)` por item.
  - **Distribuição comprovada dos `64` itens por categoria:** `Presentes (0)`, `Roupas / Cosméticos (6)`, `Fogos Art. (7)`, `Vôo (3 — Humano/Selvagem/Alado)`, `Montaria (1)`, `Megafone (4)`, `Auxiliar (18 — Amuletos, Aprimor./Refino, Teleporte, Livros, Bilhetes)`, `Outros (25 — Disfarce, Flores, Minerais, Materiais)`.
  - **Preços e validade:** unidade interna = `0,01` unidade de Ouro (`100 = 1,00 G`), faixa `30,00 G` a `11.400,00 G`, `3` itens com prazo/duração configurados.
  - **Validação e registro transacional:** `load_malldata` carrega o catálogo em `global_mall_item_service`; compras são consultadas via `netgame::mall::QueryGoods` (`0x0814aed2`), registradas como `GShopLog` (`OI_GetMallOrders` @ `0x0808193a`), persistidas atomicamente na tabela `shoplog` via `WriteRestSyncData` (`gamedbd` `0x0804f2cc`) e confirmadas por `gplayer_imp::MallSaveDone` (`0x0809a2fa`).

### 9.6 Aleatoriedade / PRNG — `SRV-15` (`PROVEN` em assembly)
- **Algoritmo central (`ARandomGen::RandomUniform` @ `0x0821a730`, `RandomInitialize` @ `0x0821a5c4`):** implementa o gerador clássico **Marsaglia–Zaman–Tsang `RANMAR` (1990)** — Fibonacci atrasado de `97` `double`s (`u[97]`, `i97 = 97 [0x61]`, `j97 = 33 [0x21]`) combinado com sequência de Weyl (`c = 362436/2^24`, `cd = 7654321/2^24`, `cm = 16777213/2^24`), sementes padrão `(1802 [0x70a], 9373 [0x249d])`, serializado globalmente por `spin_autolock` (`__global_RandomLock`). *Validação sintética independente (`(1802, 9373)`):* primeiros 5 uniformes = `[0.116391, 0.964847, 0.882970, 0.420487, 0.495856]`.
- **Distribuições derivadas:**
  - **Inteiro uniforme fechado `[lo, hi]` (`ARandomGen::RandomInt` @ `0x0809486e`):** `lo + trunc((hi - lo + 1) * RandomUniform())` (combate físico, crítico `Rand(0, 99)`).
  - **Gaussiana (`ARandomGen::RandomGaussian` @ `0x0821a80c`):** algoritmo ratio-of-uniforms de **Leva (1992)**, usado por `normalrand(min, max)` em danos elementais.
  - **Seleção ponderada (`abase::RandSelect` @ `0x08086778`):** subtração sequencial sem renormalização sobre `RandomUniform()` (usado em refinamento, drops de `List 38` e sorteio de encaixes/addons).

### 9.7 Reconciliação complementar do refinamento (`D08` vs. `F05`, sem alterar `DEC-008`)
- **Por que houve diferença aparente entre `D08` e `F05`:** em `D08` (`PW-T09`), somente `List 107` (`REFINE_TICKET_ESSENCE` em `elements.data`) era visível no cliente — ela contém **apenas os modificadores dos tickets**, nunca as chances-base do servidor.
- **Modelo unificado comprovado em `gs` (`RefineItemAddon` + `equip_item::RefineAddon` + `abase::RandSelect`):**
  1. **Base sem ticket (`refine_table` @ `0x086eebc4`):** `+0→+1` = `50%` (falha mantém `+0`); `+1→+2..+7→+8` = `30%`, `+8→+9` = `25%`, `+9→+10` = `20%`, `+10→+11` = `12%`, `+11→+12` = `5%` (falha **zera para `+0`**).
  2. **Tickets aditivos (`ext_reserved_prob == 0`):** `Pedra do Céu` soma `+0,15` (`+15 p.p.`) em `p_succ` (falha ainda zera); `Pedra Maligna` soma `+0,035` (`+3,5 p.p.`) em `p_succ` e ativa `option[2]` (`DROP -1`, falha cai apenas 1 nível).
  3. **Tickets com preservação (`ext_reserved_prob != 0`):** `Pedra do Céu e da Terra` e `Pérolas 1★..12★` somam `+2,0` em `option[1]` (`KEEP`, zerando risco de perda) **e substituem** `p_succ` por `ticket.fail_reserve_level_prob[level]` (`100%` até `+k` nas Pérolas; `100%..0,02%` na Céu e Terra).
  4. **Ganho numérico:** `trunc(0,1 + base_val * refine_factor[L])` com `refine_factor[1..12] = [1,00; 2,00; 3,05; 4,30; 5,75; 7,55; 9,95; 13,00; 17,05; 22,30; 29,00; 37,50]`.
  5. **Ausência de *pity*:** escopo integral em todas as transições `+0..+12` (zero contador de falhas; chamadas independentes a `RANMAR`).

### 9.8 Matriz de cobertura `F06` (`SRV-11..SRV-15`) e panorama global (`SRV-01..SRV-16`)

| Item | Domínio | Estado | Evidência principal | Lacunas / Notas |
|---|---|---|---|---|
| **`SRV-11`** | Criaturas, IA e drops | **`PROVEN`** | `aggro_policy`, `ai_policy` (`8` modos), `gnpc_imp::OnDeath`, `aipolicy.data` (`293`), `extra_drops.sev` (`15`) | Nenhuma crítica |
| **`SRV-12`** | Spawns e patrulhamento | **`PROVEN`** | `npc_generator`, `base/npc/group/boss_spawner`, `world/npcgen.data` (`12.972` sets, `455` triggers) | Nenhuma crítica |
| **`SRV-13`** | Missões (servidor) | **`PARTIAL_PROVEN`** | `tasks.data` (`100%` idêntico ao cliente) + `PlayerTaskInterface` + hooks `OnTask*` em `gs` | Interna de `libtask.so` (não extraída por restrição de escopo) |
| **`SRV-14`** | Economia + Loja (`gshop`) | **`PROVEN`** | `DBAuctionTimeout` (`5%` comissão, `50%` estorno), `StockExchange` (`2%`), `gshop.data` (`64` itens, `100%` idêntico), `WriteRestSyncData` | Nenhuma crítica |
| **`SRV-15`** | Aleatoriedade (PRNG) | **`PROVEN`** | `ARandomGen` = **Marsaglia `RANMAR`** (`u[97]`, `(1802, 9373)`), `RandomGaussian` (**Leva 1992**), `RandSelect` | Nenhuma crítica |
| **Global `SRV-01..16`** | **Backlog completo `LAB-005D`** | **`15/16` `PROVEN` + `1/16` `PARTIAL_PROVEN`** | F03 (`SRV-14/16`), F04 (`SRV-01..05, 10`), F05 (`SRV-06..09`), F06 (`SRV-11..15`) | Pronto para consolidação final em **F07** |

> **Estado de F06:** **CONCLUÍDO** (autorização para F07 concedida e executada abaixo, sem novas extrações).

---

## 10. F07 — Consolidação final do servidor e preparação para a Etapa G

### 10.1 Auditoria completa de integridade (`25/25` SHA-256 revalidados — `100%` íntegros)
- **Arquivo original preservado:** `D:\Claude\Perfect World\Para o REA\PW.zip` (`5.785.338.084 B`, `LastWriteTime = 04/12/2026 10:27:36`, intocado).
- **Imagem virtual (`:ro`):** `D:\REA-PW-Lab\vm-readonly\classico-disk001.vmdk` (`3.280.589.824 B`) — SHA-256 `cace96778cfeea587ea2892ace403ced27ba2f0215d346f410784a48c9f71815` (**MATCH**).
- **6 binários ELF extraídos (`:ro`, `181,20 MiB` total — `6/6` MATCH):**
  - `f03/glinkd`: `02b1f055c20d7512e27482ea028a4bab11673dce1beffc426c7e8262d96a26c8`
  - `f03/gamedbd`: `b7a803aae67bf021206a820a8fcb04d55f9554d7c2ab5db5fcb8e8aa540f3b95`
  - `f03/uniquenamed`: `550a4e26798b0bbec60ac0fc5c6c5735b8b39255027ccba24af0024d200d5107`
  - `f03/gfactiond`: `f2d657cfc46ed6dcda9d7009b0023d87e79b1f0de16b36a962b9a8288889385b`
  - `f03/gdeliveryd`: `a9a2406b1dc30c57a8afdbb34f4cf75e4f53c2383867bab12822dfc944ca917c`
  - `f04/gs`: `812ced58a8be6f3578979421dddb6a7d8a95049a3ae0ee8ce1b79fca830e7c8e`
- **18 artefatos de evidência em `/data/evidence/lab005f-*` (`18/18` MATCH):** `f02-vmdk-inventory`, `f03-{configs-sanitized,elf-profile,gamedbd-decomp,manifest,persistence-symbols}`, `f04-{gs-asm,gs-decomp,gs-profile,manifest}`, `f05-{gs-asm,gs-decomp,symbols}`, `f06-{db-decomp,gs-decomp,prng-asm,static-mem,symbols}` — zero divergências, zero arquivos ausentes.
- **3 projetos Ghidra preservados intactos:** `lab005b`, `lab005d-skilldll` e `lab005f-server`.

### 10.2 Catálogo unificado e matriz final de cobertura (`SRV-01..SRV-16`)
O catálogo técnico unificado de referência histórica (`LAB-005A` a `LAB-005F`) — incluindo reconciliação cliente vs. servidor, esclarecimentos sobre `gshop.data`, IA, refinamento e `LAB-005D`, e comparação com `DEC-001..DEC-032` — foi consolidado em **`PW126-CATALOGO-UNIFICADO.md`**.

| ID | Domínio | Lote | Análise estática (`readelf`/`objdump`/Ghidra) | Validação sintética (Python) | Validação em execução | Estado final |
|---|---|---:|---|---|---|---|
| **`SRV-01`** | Atributos primário → secundário & `List 71` | F04 | **Sim (`PROVEN`)** | **Sim** | Não *(proibida)* | **`PROVEN`** |
| **`SRV-02`** | Pontos livres (`5/nv`) e ganho por nível | F04 | **Sim (`PROVEN`)** | **Sim** | Não *(proibida)* | **`PROVEN`** |
| **`SRV-03`** | Dano, mitigação, PvP `0,25×`, camadas, crítico `2×` | F04 | **Sim (`PROVEN`)** | **Sim** | Não *(proibida)* | **`PROVEN`** |
| **`SRV-04`** | Probabilidade de acerto/esquiva (`[0,05..0,95]`) | F04 | **Sim (`PROVEN`)** | **Sim** | Não *(proibida)* | **`PROVEN`** |
| **`SRV-05`** | `List 72` (`PARAM_ADJUST_CONFIG`, `f1..f5` + grupo) | F04 | **Sim (`PROVEN`)** | **Sim** | Não *(proibida)* | **`PROVEN`** |
| **`SRV-06`** | Habilidades (`SkillWrapper` / `libskill`) | F05 | **Sim (`PROVEN`)** | **Sim** | Não *(proibida)* | **`PROVEN`** |
| **`SRV-07`** | Buffs e debuffs (`filter_man`: `UNIQUE`/`WEAK`/`MERGE`) | F05 | **Sim (`PROVEN`)** | N/A *(máquina de estados)* | Não *(proibida)* | **`PROVEN`** |
| **`SRV-08`** | Equipamentos (`RefreshEquipment`), durabilidade, reparo | F05 | **Sim (`PROVEN`)** | **Sim** | Não *(proibida)* | **`PROVEN`** |
| **`SRV-09`** | Refinamento (`refine_table`, `refine_factor`, zero *pity*) | F05/F06 | **Sim (`PROVEN`)** | **Sim** | Não *(proibida)* | **`PROVEN`** |
| **`SRV-10`** | XP/SP, grupo, morte, fallback `500*L^2` (`int32`) | F04 | **Sim (`PROVEN`)** | **Sim** | Não *(proibida)* | **`PROVEN`** |
| **`SRV-11`** | Criaturas, `aggro_policy`, `ai_policy`, `aipolicy.data`, drops | F06 | **Sim (`PROVEN`)** | N/A *(estrutura/fluxo)* | Não *(proibida)* | **`PROVEN`** |
| **`SRV-12`** | `npc_generator`, spawners e `world/npcgen.data` | F06 | **Sim (`PROVEN`)** | N/A *(estrutura/fluxo)* | Não *(proibida)* | **`PROVEN`** |
| **`SRV-13`** | Missões (`tasks.data` + `PlayerTaskInterface` / `libtask.so`) | F06 | **Parcial** (`libtask.so` não extraída) | N/A | Não *(proibida)* | **`PARTIAL_PROVEN`** |
| **`SRV-14`** | Leilão (`5%` / `50%` dep.), Bolsa (`2%`), `gshop.data` (`64` itens) | F03/F06 | **Sim (`PROVEN`)** | **Sim** | Não *(proibida)* | **`PROVEN`** |
| **`SRV-15`** | PRNG (`ARandomGen` = `RANMAR`, `Leva`, `RandSelect`) | F06 | **Sim (`PROVEN`)** | **Sim** | Não *(proibida)* | **`PROVEN`** |
| **`SRV-16`** | Persistência `WDB` (`24+4` tabelas), `TradeSave`, `PutRole` | F03 | **Sim (`PROVEN`)** | N/A *(transacional)* | Não *(proibida)* | **`PROVEN`** |

### 10.3 Síntese arquitetural para o REA (`PROVEN` legado vs. `PROPOSAL` REA ainda não testada)
1. **Núcleo do jogo (`PROPOSAL`):** monólito modular em C#/.NET (`Game Core` headless desacoplado de Godot 4), adotando as fronteiras lógicas de `gs`/`gdeliveryd`/`gamedbd` sem o custo operacional de 6+ daemons Linux ELF32 no modo `offline-first`.
2. **Combate e progressão (`PROPOSAL`):** curvas analíticas contínuas em `int64`/`BigInteger` (eliminando overflow `int32` e teto `L150` do `gs`), mitigação hiperbólica dependente do nível do atacante, `filter_man` orientado a eventos com políticas explícitas (`UNIQUE`/`WEAK`/`MERGE`), e `RefreshEquipment` em ponto fixo.
3. **Mundo e conteúdo (`PROPOSAL`):** separação estrita entre templates de criaturas, políticas de IA e controladores de spawn (como `List 38` / `aipolicy.data` / `npcgen.data`), mas com regiões escaláveis e geração procedural (`DEC-012..014`).
4. **Economia e monetização (`PROPOSAL`):** `Economy Engine` com *ledger* transacional atômico, sumidouros configuráveis (inspirados nos `5%` leilão, `2%` Bolsa, reparo), e total aderência às regras éticas da `DEC-031` (aguardando formalização no LOTE-004).
5. **Persistência (`PROPOSAL`):** SQLite em modo `WAL` com `schema_version` explícita, backups atômicos e migrações testáveis no `Save Manager` (`DEC-030`), substituindo blobs `Octets` opacos em BDB.
6. **Inteligência artificial (`PROPOSAL`):** estender o modelo de perfis + gatilhos do legado com `FSM`/`Behavior Trees`/`Utility AI` para bots autônomos (`DEC-011`) e PRNG determinístico com seed explícita por contexto (substituindo o `RANMAR` global com spinlock).
7. **REA Studio (`PROPOSAL`):** editores declarativos orientados a dados (JSON/SQLite versionados + `Content Validator` + `Simulation Lab`) eliminando subclasses C++ compiladas como as 823 de `ElementSkill.dll`/`gs`.
8. **PCs modestos e dispositivos móveis (`PROPOSAL`):** Godot 4 (`Forward+`/`Compatibility`), ativos `GLB/glTF` + `KTX2`, `Visual Theme Engine` com 3 temas independentes e perfis adaptativos de LOD (`LAB-005E`).
9. **Segurança e prevenção de inconsistências (`PROPOSAL`):** transações multi-tabela idempotentes com *ledger* de partidas dobradas, validação server/core-authoritative de inventário/trocas e testes de propriedade (*property-based testing*) no `Simulation Lab`.

### 10.4 Planejamento proposto para a **Etapa G** (Consolidação geral da engenharia reversa e transição para implementação)
- **Dependências:** fechamento formal do **`LOTE-004`** (documentação sanitizada de `DEC-031`, `DEC-032` e síntese executiva de `LAB-005A..F` para o repositório oficial, sem dados sensíveis ou assets protegidos).
- **Lacunas restantes:** (a) interna de `libtask.so` (`SRV-13`, baixa prioridade — desnecessária para implementar o `Quest Engine` do REA); (b) validação empírica de `TEC-01..TEC-12` (`DEC-025`), pois todas as propostas do REA permanecem não testadas em execução.
- **Protótipos necessários (Etapa G / pós-aprovação):**
  1. `PROTO-01` (**Game Core + Simulation Lab headless**): validar curvas `int64`/`BigInteger` (`DEC-006`), combate (`DEC-007`), `filter_man` e PRNG determinístico.
  2. `PROTO-02` (**Save Manager SQLite WAL + Ledger**): validar transações atômicas anti-duplicação (`DEC-015`/`DEC-030`) e migração versionada.
  3. `PROTO-03` (**Godot 4 + Visual Theme Engine**): validar pipeline `GLB/KTX2` e orçamento de FPS/RAM em hardware modesto (`DEC-025`/`LAB-005E`).
- **Riscos técnicos principais:** inflação numérica em progressão ilimitada, contenção de escrita em SQLite sob simulação massiva de bots, e escopo excessivo antes do MVP jogável (`DEC-027`).
- **Ordem recomendada de implementação:** (1) Contratos e `Game Core` headless + `Simulation Lab` → (2) `Save Manager` (SQLite WAL) + `Economy/Inventory Ledger` → (3) `Combat/Skill/Filter Engine` → (4) `AI/Spawn/Quest Engine` → (5) Cliente Godot 4 + `Visual Theme Engine` → (6) `REA Studio` local.

> **Estado de F07 e do `LAB-005F`:** **INTEGRALMENTE CONCLUÍDO (`25/25` SHA-256 revalidados; `15/16` `PROVEN`, `1/16` `PARTIAL_PROVEN`)**. Aguardando autorização explícita para iniciar a **Etapa G**.
