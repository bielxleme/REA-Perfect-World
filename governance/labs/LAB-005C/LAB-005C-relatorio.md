# LAB-005C — Formatos e estruturas de dados

**Data:** 2026-12-06  
**Estado:** `VALIDATED` para rastreamento estático de `zlibwapi.dll`, estrutura de rodapé/cabeçalho de `.pck` (`AFilePackage`), cabeçalhos de `elements.data` e `tasks.data`, catálogo de arquivos de dados e tabela de pacotes de inicialização; validação empírica contra arquivos de dados reais permanece `PENDING` (nenhum arquivo de dados foi extraído ou montado nesta etapa).  
**Escopo autorizado:** análise estática segmentada exclusivamente sobre `elementclient-126.exe` já presente no ambiente isolado `rea-pw-lab`.  
**Fora de escopo:** análise global, execução de binários, instalação de ferramentas, extração/montagem imediata de assets ou alteração do repositório oficial `D:\Claude\REA-Perfect-World`.

## Continuidade, isolamento e integridade

Este laboratório continua o [LAB-005B-relatorio.md](../LAB-005B/LAB-005B-relatorio.md), utilizando exclusivamente o projeto Ghidra privado `/data/ghidra-projects/lab005b` em modo `-process elementclient-126.exe -noanalysis -readOnly` na imagem `rea-lab:7.0.0-ghidra12.2`.

- Controles preservados: `--network none`, `--read-only`, `--tmpfs /tmp`, `--cap-drop ALL`, `no-new-privileges`, 1 CPU, 2,5 GiB de RAM, 512 PIDs, `--rm`.
- Integridade do alvo verificada ao final do lote: `5FC88D47E01DA3CAEA7D6CE4911B71B0F7085060A2D13889A380FC5BA7F0ED14` (`/target/elementclient-126.exe`, somente leitura).
- Nenhum contêiner `rea-pw-lab` permaneceu ativo.

## 1. Rastreamento de `zlibwapi.dll` e separação em relação ao `.pck`

As 3 importações de `ZLIBWAPI.DLL` ocorrem por **ordinal** (sem nome exportado na tabela PE do executável) e possuem cada uma exatamente 1 thunk indireto (`JMP dword ptr [IAT]`) e 1 chamador direto (`CALL rel32`):

| Símbolo IAT | Endereço IAT | Thunk confirmado | Chamador confirmado | Padrão de argumentos observado | Classificação |
|---|---|---|---|---|---|
| `ZLIBWAPI.DLL::Ordinal_26` | `0x0083d784` | `0x00675440` (`JMP [0x0083d784]`) | `0x0057844b` (`CALL 0x00675440`) | 4 argumentos `(dst, &dstLen, src, srcLen)`, testa retorno `== 0` | **Fato:** chamada confirmada em `0x0057844b`. **Hipótese:** `uncompress` (compatível com assinatura; nome não confirmado sem a DLL). |
| `ZLIBWAPI.DLL::Ordinal_46` | `0x0083d788` | `0x0067544c` (`JMP [0x0083d788]`) | `0x00578a27` (`CALL 0x0067544c`) | 1 argumento `(srcLen)`, retorno usado para realocar buffer via `MSVCRT::realloc` | **Fato:** chamada confirmada em `0x00578a27`. **Hipótese:** `compressBound`. |
| `ZLIBWAPI.DLL::Ordinal_2` | `0x0083d78c` | `0x00675446` (`JMP [0x0083d78c]`) | `0x00578a8a` (`CALL 0x00675446`) | 4 argumentos `(dst, &dstLen, src, srcLen)`, testa retorno `== 0` | **Fato:** chamada confirmada em `0x00578a8a`. **Hipótese:** `compress`. |

**Observação arquitetural importante:** os chamadores de `zlibwapi.dll` estão concentrados em `0x005784xx–0x00578axx`, **fora** das rotinas de `AFilePackage` (`0x006f8xxx–0x006faxxx`). Isso indica que a compressão/descompressão usada por `AFilePackage` provavelmente utiliza uma implementação zlib ligada estaticamente (hipótese coerente com a string `"zlib version error"` em `.rdata` registrada no LAB-005B), enquanto `zlibwapi.dll` atende a outro módulo (candidato a compressão de protocolo/rede ou fluxo de dados em `0x00578xxx`, ainda `UNVERIFIED`).

## 2. Sistema de pacotes `.pck` (`AFilePackMan` e `AFilePackage`)

### 2.1. Lista exata de 16 pacotes abertos na inicialização (`0x0043c1f0`)

A rotina `0x0043c1f0` (chamada por `wWinMain` em `0x0043b5a1`) inicializa `EC.log`, lê o diretório corrente e `ElementClient.ini`, percorre uma tabela fixa de **16 ponteiros de strings** em `0x008aea34..0x008aea74`, formata `"%s.pck"` (`0x0043c299`) e chama `AFilePackMan::OpenFilePackage` (`0x006fa330`):

1. `configs.pck` (`0x008aea34`)
2. `facedata.pck` (`0x008aea38`)
3. `fonts.pck` (`0x008aea3c`)
4. `gfx.pck` (`0x008aea40`)
5. `grasses.pck` (`0x008aea44`)
6. `help\script.pck` (`0x008aea48`)
7. `interfaces.pck` (`0x008aea4c`)
8. `building.pck` (`0x008aea50`)
9. `models.pck` (`0x008aea54`)
10. `sfx.pck` (`0x008aea58`)
11. `shaders.pck` (`0x008aea5c`)
12. `surfaces.pck` (`0x008aea60`)
13. `textures.pck` (`0x008aea64`)
14. `trees.pck` (`0x008aea68`)
15. `litmodels.pck` (`0x008aea6c`)
16. `loddata.pck` (`0x008aea70`)

Em caso de falha ao abrir um `.pck`, a rotina verifica se `"sepfile"` está presente na linha de comando (`GetCommandLineA` + `strstr` em `0x0043c2b9`). Em seguida lê `ElementClient.ini` (`[PathFile] PackageFile`, `0x0043c2f6`) e carrega `userdata\SystemSettings.ini` e `Configs\element_client.cfg` (`0x0043c361`).

### 2.2. Estrutura de rodapé comprovada em `AFilePackage::Open()` (`0x006f9130..0x006f924b`)

| Campo / Offset relativo ao fim do arquivo | Tamanho | Evidência estática direta | Estado |
|---|---:|---|---|
| `file_size - 4` — versão do pacote | 4 bytes | `fseek(size - 4)` + `fread(4)` (`0x006f917d..0x006f919c`); aceita apenas **`0x00020002`** ou **`0x00020001`** (`0x006f91a5`, `0x006f91ac`); senão loga `"AFilePackage::Open(), Incorrect version!"` | **Comprovado** |
| `file_size - 8` — contagem de arquivos (`dwNumFiles`) | 4 bytes | `fseek(size - 8)` + `fread(4)` (`0x006f91d0..0x006f91e9`) | **Comprovado** |
| `file_size - 0x118` (`-280`) — bloco de rodapé (`SAFEHEADER`) | 272 bytes (`0x110`) | `fseek(size - 0x118)` + `fread(0x110)` em `[EBP + 0x4]` (`0x006f91f1..0x006f920f`) | **Comprovado** |
| `SAFEHEADER + 0x000` (`[EBP + 0x4]`) — `GuardByte0` | 4 bytes | `CMP ECX, 0xFDFDFEEE` (`0x006f921f`); falha → `"AFilePackage::Open(), GuardBytes corrupted [%s]"` | **Comprovado** |
| `SAFEHEADER + 0x008` (`[EBP + 0xc]`) — offset da tabela de entradas | 4 bytes | `XOR EDX, 0xA8937462` (`0x006f9219`); usado em `fseek` logo após a validação (`0x006f9248..0x006f924b`) | **Comprovado** |
| `SAFEHEADER + 0x10C` (`[EBP + 0x110]`) — `GuardByte1` | 4 bytes | `CMP dword ptr [EBP + 0x110], 0xF00DBEEF` (`0x006f9230`); falha → `"GuardBytes corrupted"` | **Comprovado** |
| Layout interno da tabela de entradas e chave de decodificação de cada entrada | — | Strings `"decode file entry fail!"` (`0x006f9631`) e `"Check Byte Error!"` (`0x006f960b`) confirmam codificação/validação por entrada, mas o laço completo de decodificação não foi inspecionado neste lote | **Pendente / Hipótese** |

## 3. Carregamento de `data\elements.data`

- **Chamada confirmada em `CECGame::Init`:**
  - `0x0042ad6c`: verifica existência de `"data\elements.data"` via `0x00438b30` (erro `"data\elements.data is missing..."` em `0x0042ad7d`).
  - `0x0042ae70`: passa `"data\elements.data"` para `0x00623750` (wrapper fino que chama o carregador real **`0x0060ff00`** e, em sucesso, pós-processa via `0x00623a60`).
- **Estrutura de cabeçalho comprovada em `0x0060ff00`:**
  - `0x0060ff1d`: `fopen(path, "rb")`.
  - `+0x00` (4 bytes, `fread` @ `0x0060ff54`): **assinatura/versão exigida = `0x30000007`** (`CMP EAX, 0x30000007` @ `0x0060ff5d`); se diferente, retorna `-1` imediatamente.
  - Em seguida, leitura sequencial de listas de registros de tamanho fixo:
    - Lista 0: lê `count` (4 bytes @ `0x0060ff7e`), reserva capacidade (`CALL 0x00616bf0`) e lê `count` registros de **`0x54` (84) bytes** (`0x0060ffad`), inserindo via `CALL 0x00617f00`.
    - Lista 1+: avança o ponteiro de coleção (`ADD EBX, 0x10`), lê novo `count` (4 bytes @ `0x0060ffe0`) e repete para as listas seguintes (não enumeradas integralmente neste lote; contagem total de listas e significado semântico de cada registro permanecem `PENDING`).

## 4. Carregamento de `data\tasks.data` e `userdata\dyn_tasks.data`

- **Chamadas confirmadas:**
  - `0x0042aeeb` (`CECGame::Init`): verifica existência de `"data\tasks.data"` (erro `"data\tasks.data is missing..."` em `0x0042aefc`).
  - `0x006280bc`: passa `"data\tasks.data"` para **`0x00630c10`** (`ATaskTemplMan::LoadTasksFromPack`, string `"LoadPack begin"` em `0x00630c2e`).
  - `0x006280d4`: imediatamente após, passa `"userdata\dyn_tasks.data"` para **`0x006305c0`**.
  - RTTI confirmada em `.rdata`: `.?AUATaskTemplFixedData@@` (`0x008cc1a0`) e `.?AVATaskTempl@@` (`0x008cc1c8`).
- **Estrutura de cabeçalho comprovada em `0x00630c10`:**
  - `0x00630c4f`: `fopen(path, "rb")`.
  - `+0x00..+0x0B` (`0x0c = 12` bytes, `fread` @ `0x00630c76`):
    - `+0x00` (4 bytes): **Magic = `0x93858361`** (`CMP EAX, 0x93858361` @ `0x00630c7f`).
    - `+0x04` (4 bytes): **Versão esperada = `55` (`0x00000037`)**, comparada com a constante em `0x008cc180` (`0x00630c8e..0x00630c93`).
    - `+0x08` (4 bytes): **`item_count`** (`N`).
  - `+0x0C..`: lê tabela de `N` offsets de 4 bytes (`fread(offsets, 4, N, fp)` @ `0x00630cd0`).
  - Para cada entrada `0..N-1`: executa `fseek(fp, offsets[i], SEEK_SET)` (`0x00630cf2`) e aloca objeto `ATaskTempl` de **`0x60c` (1.548) bytes** (`0x00630d03`). O layout interno de cada registro serializado de tarefa permanece `PENDING`.

## 5. Catálogo de outros arquivos de dados e âncoras de recursos

| Categoria | Arquivos / padrões observados | Referências confirmadas / observações | Estado |
|---|---|---|---|
| **Tabelas binárias auxiliares** | `configs\DynamicObjects.data`, `Data\gshop.data`, `Data\domain.data`, `data\task_npc.data` | `configs\DynamicObjects.data` carregado em `0x0042b0b4` (`CALL 0x00403d10`, erro em `0x0042b1cd`); demais confirmados em `.rdata` (`0x008cbdb0`, `0x008cbe24`, `0x008cbf10`) | Referências parciais; formatos `UNVERIFIED` |
| **Configurações e textos** | `ElementClient.ini`, `userdata\SystemSettings.ini`, `Configs\element_client.cfg`, `Configs\skinmodelvs.cfg`, `Configs\fonts.txt`, `Configs\buff_str.txt`, `Configs\skillstr.txt`, `Configs\item_desc.txt`, `Configs\item_ext_desc.txt`, `Configs\item_color.txt`, `Configs\item_ext_prop.txt`, `Configs\fixed_msg.txt`, `Configs\instance.txt`, `userdata\server\serverlist.txt` | `SystemSettings.ini` e `element_client.cfg` em `0x0043c361`; `skinmodelvs.cfg` em `0x0042d13d` | Nomes confirmados; schemas `UNVERIFIED` |
| **Interface / Scripts** | `Interfaces\script\config\global_api.lua`, `interfaces\IconList_Guild.dds`, propriedades 2D (`2DRender: %d`, `2DBackLayer: %d` @ `0x0067e06d`) | Âncora para `interfaces.pck` e camada AUI/Lua | Indícios confirmados; formatos `UNVERIFIED` |
| **Recursos gráficos (âncoras do LAB-005B)** | `.smd`, `.ecm`, `.ski`, `.bon`, `.mox`, `.gfx`, `.dds`, `loddata\%s\birdviews\256\`, `loddata\%s\olm\` | Alinhados aos gerenciadores de `A3DEngine::Init` (`TextureMan`, `ModelMan`, `MoxMan`, `SkinModelMan`, `A3DGFXMan`, `A3DPlants`) | Indícios confirmados; formatos `UNVERIFIED` |

## 6. Plano de extração e montagem mínima para validação empírica futura

Para validar os cabeçalhos e layouts acima em uma etapa futura autorizada (sem montar o cliente inteiro e mantendo isolamento `--network none` + montagem `:ro`), recomenda-se extrair de `PW.zip` **apenas os seguintes arquivos mínimos** para um subdiretório dedicado (ex.: `D:\REA-PW-Lab\data-samples\`), registrando SHA-256 de cada um antes da montagem somente leitura em `/samples:ro`:

| Prioridade | Arquivo mínimo no cliente (`PW 126 CLIENTE/element/...`) | Finalidade da validação |
|---:|---|---|
| 1 | `data/elements.data` | Validar versão `0x30000007`, tamanho da Lista 0 (`0x54` bytes) e contagem/tamanhos das listas sequenciais em `0x0060ff00` |
| 2 | `data/tasks.data` | Validar cabeçalho de 12 bytes (`0x93858361`, versão `55`, `item_count`) e tabela de offsets em `0x00630c10` |
| 3 | `configs.pck` (menor pacote `.pck` com arquivos de texto/cfg) | Validar rodapé de 272 bytes (`0x00020002`/`0x00020001`, `0xFDFDFEEE`, `0xF00DBEEF`, máscara `0xA8937462`) e o laço de decodificação de entradas |
| 4 | `interfaces.pck` (opcional, somente se necessário validar descritores UI) | Validar descritores de interface (`2DRender`/`2DBackLayer`) e scripts `.lua` |

## 7. Evidências persistidas no volume privado `rea-pw-lab-data`

| Artefato privado | SHA-256 | Conteúdo |
|---|---|---|
| `/data/evidence/lab005c-zlib-and-datafiles.json` | `ac65b9d5ec6ec9b7f925c27a2254baf9aee391af066d4f47075ccffce7ddf2b3` | rastreamento de `ZLIBWAPI.DLL`, catálogo de strings de dados e xrefs confirmadas em `.text` |
| `/data/logs/lab005c-zlib-and-datafiles.log` | `dcee1c1651a3978ee5bc1c29f59c6f61e34f43ef34af000dd89526deba22d92f` | log headless da passagem 1 |
| `/data/logs/lab005c-zlib-and-datafiles-script.log` | `437c5c77a49b4c94dfdca1834fa554bc896e210b976b4e6117319cbf45bb9f64` | log do script `Lab005CZlibAndDataFiles.java` |
| `/data/evidence/lab005c-format-loaders.json` | `35016ba68328c01fa7511df52c46dcdb5677931c86a86ee7e95c77736ddb6a53` | janelas de `0x0043c1f0`, `AFilePackage::Open`, `0x00623750`, `0x00630c10` e chamadores `zlibwapi` |
| `/data/logs/lab005c-format-loaders.log` | `deef9911d224fa24b404f6725cd4aa97158d05f06f25e21fd9480844bd90b19f` | log headless da passagem 2 |
| `/data/logs/lab005c-format-loaders-script.log` | `164a94e1b7d739954e931b42e95a84359cd9494449550a4e881614d673d3ae56` | log do script `Lab005CFormatLoaders.java` |
| `/data/evidence/lab005c-details-constants.json` | `a7b84b9ddbc02f34e8ffefe6b93e8920d3cbb9249950a1156378f421398c40a9` | tabela de 16 `.pck` (`0x008aea34`), versão `tasks.data` (`55`), `GuardByte1` (`0xF00DBEEF`) e cabeçalho real de `elements.data` (`0x0060ff00`) |
| `/data/logs/lab005c-details-constants.log` | `2909fb7e2aaeb26d04a35beaa1bb577a176d13d9113fc04af5fd1311b6ae3a5f` | log headless da passagem 3 |
| `/data/logs/lab005c-details-constants-script.log` | `a54d5aad705849993de23cdf1381c9fe1233f35e2059ab5d30eb23f08afda548` | log do script `Lab005CDetailsAndConstants.java` |

Scripts adicionados localmente em `D:\REA-PW-Lab\scripts\`: `Lab005CZlibAndDataFiles.java`, `Lab005CFormatLoaders.java` e `Lab005CDetailsAndConstants.java`.

## 8. Validação experimental com amostras reais autorizadas

**Data:** 2026-12-06  
**Estado:** `VALIDATED` para as estruturas de cabeçalho/rodapé/limites das três amostras reais; layouts internos de registros individuais e listas delegadas a helpers permanecem `PENDING` / `PARTIAL`.  
**Isolamento e limites preservados:** extração estritamente mínima de 3 arquivos de `PW.zip` (sem alterar `PW.zip`) para `D:\REA-PW-Lab\data-samples`, montados exclusivamente como somente leitura em `/samples:ro` no contêiner `rea-pw-lab` (`--network none`, `--read-only`, `--tmpfs /tmp`, `--cap-drop ALL`, `no-new-privileges`, 1 CPU, 2,5 GiB RAM, 512 PIDs, `--rm`). Nenhuma extração massiva de conteúdo, nenhuma execução de binário, nenhuma instalação de ferramenta e nenhuma alteração no repositório oficial `D:\Claude\REA-Perfect-World`.

### 8.1. Procedência, tamanho e integridade das amostras extraídas

| Amostra local (`D:\REA-PW-Lab\data-samples\`) | Procedência em `D:\Claude\Perfect World\Para o REA\PW.zip` | Tamanho (bytes) | SHA-256 |
|---|---|---:|---|
| `elements.data` | `PW 126 CLIENTE/element/data/elements.data` | 16.649.938 | `e5f294ed6ce90191687c73a2875cc336f9138f71b4e93f76c08a40b040d4ec6b` |
| `tasks.data` | `PW 126 CLIENTE/element/data/tasks.data` | 20.784.995 | `2c37bd5a069747efc8924c7139a9b1dc692622000e2a62cc163ea8312ffffaf2` |
| `configs.pck` | `PW 126 CLIENTE/element/configs.pck` | 276.336 | `f0b8e458a44ed8ab89ab9fb879fbaf2c6254cfb14a98a9fd8d40e75acc301b46` |

### 8.2. Validação 1 — `configs.pck` (PCK)

- **Comprovado (100% compatível com `AFilePackage::Open()`):**
  - `footer_version` (`file_size - 4`): **`0x00020002`** (previsto: `0x00020002` ou `0x00020001`).
  - `num_files` (`file_size - 8`): **`58`** arquivos.
  - `SAFEHEADER` (`offset 276.056`, 272 bytes):
    - `+0x000` `GuardByte0`: **`0xFDFDFEEE`** (exato).
    - `+0x004`: `0x00020002` (versão repetida).
    - `+0x008` `raw_entry_table_offset`: `0xA8975CE9` → `XOR 0xA8937462` = **`272.523`** (`0x0004288B`), estritamente dentro de `[0, 276.056)`, reservando **`3.533` bytes** para a tabela de entradas.
    - `+0x00C..+0x10B` descrição ASCII: `"Angelica File Package, Beijing E-Pie Entertainment Corporation 2002~2008. All Rights Reserved. "`.
    - `+0x10C` `GuardByte1`: **`0xF00DBEEF`** (exato).
  - Cabeçalho inicial (`+0x00..+0x07`): `head_dword0 = 0x4DCA23EF`, `head_dword1 = 0x00043770` (= `276.336`, idêntico ao tamanho total do arquivo).
- **Hipótese / Campos ainda não comprovados:**
  - Os primeiros 16 bytes em `offset 272.523` são `4f 74 93 a8 7e 36 a4 f1 78 01 4b ce cf 4b cb 4c`. Nota-se que `0xA893744F XOR 0xA8937462 = 0x2D` (45) e os bytes `+8..+9` são `78 01` (assinatura compatível com cabeçalho zlib Deflate). Isso sugere entradas individuais precedidas por tamanho mascarado por XOR e comprimidas via zlib, mas o decodificador completo de entradas permanece `PENDING` (nenhum arquivo interno foi descomprimido ou extraído).

### 8.3. Validação 2 — `elements.data`

- **Extração estática complementar:** `Lab005CElementsSchema.java` analisou `0x0060ff00..0x00611bd0` (2.670 instruções, 92 `fread`) e revelou que `elementdataman::load_data` lê **45 listas inline** de tamanho fixo (`List 0`..`List 44`) e depois delega as listas restantes a rotinas auxiliares (`0x0061121c..0x00611b99`, incluindo um bloco especial em `0x006113c5`).
- **Comprovado na amostra real (`16.649.938` bytes):**
  - Versão (`+0x00`): **`0x30000007`** (exata).
  - Todas as **45 listas inline** foram percorridas sequencialmente sem qualquer violação de limite, totalizando **`10.810` registros** e avançando exatamente até o **offset `9.028.252`** (exemplos: Lista 0 = `1.649 × 84 B`, Lista 3 = `1.489 × 1.404 B`, Lista 6 = `1.036 × 1.104 B`, Lista 9 = `561 × 1.156 B`, Lista 15 = `764 × 368 B`, Lista 28 = `1.029 × 208 B`, Lista 38 = `2.550 × 1.500 B`).
  - Os 16 bytes imediatamente após o offset `9.028.252` são `b5 03 00 00 08 09 00 00 56 00 69 00 fa 00 76 00` (`count = 949`, `ID = 2312`, início de nome UTF-16LE), confirmando alinhamento exato ao byte da Lista 45.
- **Desconhecido / Pendente:**
  - Os `7.621.686` bytes restantes (a partir de `9.028.252`) correspondem às listas delegadas aos helpers `0x0061121c..0x00611b99` (incluindo o bloco de formato distinto em `0x006113c5`, candidato à lista de diálogos/conversações). Os tamanhos de registro dessas listas auxiliares e o significado semântico dos campos internos de cada struct permanecem `PENDING`.

### 8.4. Validação 3 — `tasks.data`

- **Comprovado na amostra real (`20.784.995` bytes):**
  - Cabeçalho de 12 bytes: Magic **`0x93858361`** (exato), Versão **`55`** (`0x00000037`, exata), `task_count` = **`2.817` missões**.
  - Tabela de offsets (`12`..`11.280` = `2.817 × 4` bytes): todos os 2.817 offsets estão estritamente dentro de `[11.280, 20.784.995)` e são **estritamente crescentes** (`first_record_offset = 11.280`, `last_record_offset = 20.783.329`).
- **Diferenciação comprovada: estrutura em memória vs. registro serializado:**
  - **Em memória:** `ATaskTemplMan::LoadTasksFromPack` (`0x00630d03`) aloca **`1.548` bytes (`0x60c`)** por instância de `ATaskTempl`.
  - **Serializado em disco:** os spans entre offsets consecutivos variam de **`1.488` bytes** (mínimo) a **`1.221.818` bytes** (máximo; primeiros 5 registros: `2.244`, `1.987`, `1.999`, `1.675`, `1.636` bytes), comprovando que o registro serializado tem **tamanho variável** (com blocos dinâmicos e/ou sub-árvores de tarefas) e não corresponde a um dump fixo de 1.548 bytes.
- **Desconhecido / Pendente:**
  - Os primeiros 16 bytes do registro 0 (`offset 11.280`) são `9d 24 00 00 4e 5a c7 7e 66 6a 3c 76 d6 6a 26 5d` (`0x0000249d = 9373`, seguido de bytes compatíveis com nome UTF-16LE ou mascarado). O layout campo a campo do serializador de `ATaskTempl` permanece `PENDING`.

### 8.5. Novos validadores e evidências persistidas

- Scripts reutilizáveis adicionados em `D:\REA-PW-Lab\scripts\`:
  - `Lab005CElementsSchema.java` (extração estática da sequência de I/O de `0x0060ff00..0x00611bd0`)
  - `Lab005CSampleValidator.java` (validador estático mínimo em Java com checagem rígida de limites, sem extração massiva)
- Artefatos persistidos no volume privado `rea-pw-lab-data`:

| Artefato privado | SHA-256 | Conteúdo |
|---|---|---|
| `/data/evidence/lab005c-elements-schema.json` | `60aa858c41396a3e3c07012a9f07056da14ac34854b8bd046b030d15272a24ec` | sequência completa de 92 `fread` e chamadas auxiliares de `elementdataman::load_data` (`0x0060ff00..0x00611bd0`) |
| `/data/logs/lab005c-elements-schema.log` | `b912a73665153c917d335ac003189cdc521833442afce5283085f63a6e15681a` | log headless da extração do schema de `elements.data` |
| `/data/logs/lab005c-elements-schema-script.log` | `cc9de07fce7ce89c72abced97daa00ee85467e1d7f9afe8287cec8d8c1ba68dd` | log do script `Lab005CElementsSchema.java` |
| `/data/evidence/lab005c-sample-validation.json` | `32121d03904e6b8cea4a20b84a772e2d2439eae901cd362fec8831824dd90789` | validação empírica completa de `configs.pck`, `elements.data` (45 listas inline) e `tasks.data` (2.817 offsets) |

### 8.6. Próximos passos recomendados

1. **`elements.data` (listas 45+ até EOF):** inspecionar de forma segmentada os helpers `0x0061121c..0x00611b99` (especialmente o bloco variável em `0x006113c5`) para completar a cobertura de 100% dos `16.649.938` bytes até EOF.
2. **`configs.pck` (tabela de entradas):** inspecionar o laço de decodificação de entradas de `AFilePackage::Open()` (`0x006f9430..0x006f9640`) para confirmar o formato da entrada, a máscara XOR e o uso de descompressão, validando apenas a listagem de metadados (nomes/tamanhos) das 58 entradas sem extração massiva.
3. **`tasks.data` (layout serializado):** inspecionar a função de carga individual chamada no laço de `0x00630c10` após a alocação de `0x60c` bytes para documentar a ordem de leitura dos campos serializados de `ATaskTemplFixedData` / `ATaskTempl`.

## 9. Mapeamento estrutural completo — `elements.data` até EOF exato e metadados de `configs.pck`

**Data:** 2026-12-06  
**Estado:** `VALIDATED` — **cobertura estrutural de 100% (0 bytes inexplicados)** para `elements.data` (`16.649.938 / 16.649.938` bytes) e para a tabela de entradas de `configs.pck` (`58 / 58` entradas, `0` bytes inexplicados entre `272.523` e `276.056`). Identificação semântica de campos internos de cada struct permanece `PENDING`. `tasks.data` mantida para o próximo lote.  
**Isolamento e integridade preservados:** todas as execuções ocorreram no contêiner isolado `rea-pw-lab` (`--network none`, `--read-only`, `--tmpfs /tmp`, `--cap-drop ALL`, `no-new-privileges`, 1 CPU, 2,5 GiB RAM, 512 PIDs, `--rm`, `/samples:ro`, `-noanalysis -readOnly`). Nenhuma extração massiva de conteúdo, nenhuma execução de binário, nenhuma instalação de ferramenta e nenhuma alteração no repositório oficial `D:\Claude\REA-Perfect-World`.

### 9.1. Prioridade 1 — `elements.data`: 119 listas até EOF exato (0 bytes inexplicados)

A inspeção segmentada dos 36 helpers únicos em `0x0061121c..0x00611b99` (`Lab005CHelperSizesComplete.java`) e do bloco variável em `0x006113c5` → `0x00611be0` permitiu reconstruir a sequência integral de **119 listas** de `elementdataman::load_data` (`0x0060ff00..0x00611b99`):

- **Cabeçalho (`+0x00..+0x03`):** versão `0x30000007`.
- **Listas 0–44 (45 listas inline):** leitura sequencial `count (4 B) + count × record_size`, alcançando `offset 9.028.252` (`10.810` registros).
- **Listas 45–57 (13 listas via helpers fixos `0x0061121c..0x0061139c`):** mesma estrutura `count (4 B) + count × record_size`, alcançando `offset 10.798.076`.
- **Lista 58 (bloco de tamanho variável em `0x006113c5` → `0x00611be0`, `offset 10.798.076`, `3.420.642` bytes de payload):**
  - `count = 3.323` registros variáveis; cada registro contém, na ordem comprovada em `0x00611c08..0x00611d40`:
    1. `field_0` (4 B) + `name_buf` (128 B = `0x80`) + `num_windows` (4 B);
    2. para cada janela (`5.439` janelas no total): `win_field_0` (4 B) + `win_field_1` (4 B) + `text_len` (4 B) + `text_len × 2` bytes (UTF-16LE) + `num_options` (4 B) + `num_options × 136` (`0x88`) bytes (`5.641` opções no total).
- **Listas 59–118 (60 listas via helpers fixos `0x00611439..0x00611b99`):** leitura sequencial `count (4 B) + count × record_size`, encerrando **exatamente em `16.649.938` bytes**.

| Métrica de validação (`elements.data`) | Resultado comprovado |
|---|---|
| Tamanho do arquivo / cursor final | `16.649.938` / `16.649.938` bytes (`unexplained_bytes = 0`, `OK_EXACT_EOF`) |
| Listas definidas / processadas | `119 / 119` (`45` inline + `73` helpers fixos + `1` bloco variável `List 58`) |
| Total de registros (soma das 119 listas) | `23.429` registros |
| Detalhe do bloco variável (`List 58`, `0x00611be0`) | `3.323` entradas, `5.439` janelas, `5.641` opções (`3.420.642` bytes) |

**Distinção rigorosa — cobertura estrutural vs. semântica:** a validação acima comprova **100% da cobertura estrutural em disco** (limites de listas, tamanhos de registros e zero bytes residuais). A **identificação semântica** dos nomes de cada tabela e dos campos internos de cada struct (exceto o padrão de diálogo/janelas/opções em `List 58`, inferido pelo layout) permanece `PENDING` e não foi assumida.

### 9.2. Testes negativos com amostras sintéticas (`/tmp` isolado)

O validador `Lab005CFullStructuralValidator.java` foi submetido a 4 arquivos sintéticos corrompidos gerados temporariamente em `/tmp` (removidos ao final, sem tocar `/samples:ro`):

| Caso sintético | Rejeitado? | Código retornado |
|---|---|---|
| `invalid_version` (`0x12345678`) | **Sim** | `INVALID_VERSION:0x12345678` |
| `truncated_list0` (`count=2`, apenas 40 B em vez de `2×84 B`) | **Sim** | `TRUNCATED_LIST_DATA_AT_LIST_0` |
| `forged_huge_count` (`count=0x7FFFFFFF`) | **Sim** | `COUNT_OUT_OF_BOUNDS_AT_LIST_0:2147483647` |
| `trailing_unexplained_bytes` (119 listas vazias + 4 B extras) | **Sim** | `TRAILING_BYTES:4` |

### 9.3. Prioridade 2 — `configs.pck`: metadados das 58 entradas validados (sem extração massiva)

A inspeção de `0x006f9439..0x006f95a3` em `AFilePackage::Open()` comprovou o formato exato de cada entrada da tabela de entradas:

1. `raw1 (4 B) XOR 0xA8937462` → `size1`; `raw2 (4 B) XOR 0xF1A43653` → `size2`; exige `size1 == size2` (senão `"Check Byte Error!"` em `0x006f9602`).
2. Lê `size1` bytes: se `size1 == 276` (`0x114`), cópia direta; se `size1 < 276`, descomprime via zlib (`0x006fa660`) para uma struct fixa `FILEENTRY` de **276 bytes (`0x114`)**: `name[260]` (`+0x000`), `dwOffset` (`+0x104`), `dwLength` (`+0x108`), `dwCompressedLength` (`+0x10C`), `iAccessCnt` (`+0x110`).

Validação empírica das **58 entradas** em `/samples/configs.pck` (somente metadados; `payload_extracted = false`):

- `all_check_bytes_ok = true`, `all_metadata_inflate_ok = true`, `all_payload_bounds_ok = true` (todos os 58 payloads estão contidos em `[8, 272.523)`).
- A tabela de entradas inicia em `272.523` e termina **exatamente em `276.056`** (`safeheader_start`, **`0` bytes inexplicados**).
- Soma dos payloads declarados: `265.440` bytes comprimidos (`1.958.749` bytes descomprimidos); nenhum payload de arquivo interno foi extraído.
- Exemplos de metadados observados: `configs\actions_npc.txt` (`offset=12, orig=286, comp=198`), `configs\angelica.cfg` (`offset=928`), `configs\dynamicobjects.data` (`offset=7390`), `configs\element_client.cfg` (`offset=7639`), `configs\fonts.txt` (`offset=8110`), `configs\fixed_msg.txt` (`offset=269212`), `configs\version.sw` (`offset=272518, orig=5, comp=5`). Entradas 39–55 em `configs\autofamilyconfigs\parameters\...` utilizam nomes em codificação multibyte (compatível com GBK/GB2312).

### 9.4. Novas evidências e scripts persistidos

- Scripts adicionados em `D:\REA-PW-Lab\scripts\`: `Lab005CHelpersAndPckLoop.java`, `Lab005CHelperSizesComplete.java` e `Lab005CFullStructuralValidator.java`.
- Artefatos persistidos no volume privado `rea-pw-lab-data`:

| Artefato privado | SHA-256 | Conteúdo |
|---|---|---|
| `/data/evidence/lab005c-helpers-and-pckloop.json` | `d9e700f0c0e2baf42688374b8b358f763b8b1ffa59c9bf609ac4df77542e932c` | bloco variável `0x006113b8`/`0x00611be0` e laço `AFilePackage::Open()` (`0x006f9430..0x006f9640`) |
| `/data/logs/lab005c-helpers-and-pckloop.log` | `18cb4bcbb59a26d77c30b42afd8ef8c4c3b6f1fc438aec11306a54f0ee9eac7a` | log headless |
| `/data/logs/lab005c-helpers-and-pckloop-script.log` | `cd721a1f850c657f189fdf0d59991d1dd3565e7cf11140702cb2345d1238017f` | log do script |
| `/data/evidence/lab005c-helper-sizes.json` | `048b73b557290a80fd18710efcca2e08c5e58e7f7ca4ed74b6cd09eb51b4c84c` | tamanhos de registro de todos os 36 helpers únicos + cauda de `0x00611be0` |
| `/data/logs/lab005c-helper-sizes.log` | `e4d2fd6790587f52fd1650237d15cbadb6c698747838f79b6bdb408dc13b43ed` | log headless |
| `/data/logs/lab005c-helper-sizes-script.log` | `1e93421230760657755d787cbc514ab7642ad2c74a14569e702d5d18ed97232f` | log do script |
| `/data/evidence/lab005c-full-structural-validation.json` | `b9e943f7a3784bf7cba27561342852ef75e58adc0222f88ea0144e41f6447979` | catálogo completo das 119 listas de `elements.data` até EOF exato, 4 testes sintéticos negativos e metadados das 58 entradas de `configs.pck` |

### 9.5. Limitações e próximos passos

- **Limitações atuais:**
  - A cobertura de `elements.data` é **estrutural** (offsets, contagens, tamanhos até EOF); a semântica de cada uma das 119 listas e de seus campos internos ainda não foi mapeada.
  - Em `configs.pck`, apenas os metadados de índice (`FILEENTRY`) foram validados; nenhum payload foi descomprimido ou extraído.
  - `tasks.data` ainda possui apenas o cabeçalho e tabela de offsets validados; o layout serializado interno de cada registro de missão permanece `PENDING`.
- **Próximo lote recomendado:**
  1. **`tasks.data` (layout serializado completo):** inspecionar o serializador individual chamado no laço de `0x00630c10` após a alocação de `0x60c` bytes, diferenciando estrutura em memória (`ATaskTempl`) de campos serializados em disco e validando os 2.817 registros até EOF exato.
  2. **Semântica seletiva de `elements.data`:** associar apenas as listas de maior interesse arquitetural (ex.: equipamentos, habilidades, NPCs, monstros, diálogos em `List 58`) às funções consumidoras já referenciadas no cliente, sem tentar mapear todos os campos de uma vez.

## 10. Mapeamento estrutural completo de `tasks.data` até EOF exato

**Data:** 2026-12-06  
**Estado:** `VALIDATED` — **cobertura estrutural de 100% (0 bytes inexplicados e 0 desalinhamentos de offset)** sobre os `20.784.995` bytes e `2.817` missões raiz (`7.992` nós totais incluindo `5.175` missões subordinadas). Semântica campo a campo dentro dos blocos fixos de 534 B / 75 B / 22 B / 13 B permanece `PARTIAL` / `PENDING`.  
**Isolamento e integridade preservados:** todas as execuções ocorreram no contêiner isolado `rea-pw-lab` (`--network none`, `--read-only`, `--tmpfs /tmp`, `--cap-drop ALL`, `no-new-privileges`, 1 CPU, 2,5 GiB RAM, 512 PIDs, `--rm`, `/samples:ro`, `-noanalysis -readOnly`). Nenhuma extração massiva de textos, nenhuma execução de binário, nenhuma instalação de ferramenta e nenhuma alteração no repositório oficial `D:\Claude\REA-Perfect-World`.

### 10.1. Cadeia de carregamento e recursão hierárquica confirmada

- `ATaskTemplMan::LoadTasksFromPack` (`0x00630c10`):
  - lê cabeçalho de 12 B (`0x93858361`, versão `55`, `count = 2.817`) e tabela de `2.817` offsets de 4 B;
  - para cada missão raiz: `fseek(offset)`, aloca `ATaskTempl` (**`0x60c` = 1.548 bytes em memória**), inicializa 6 sub-objetos de recompensa (`2 × 0x4b`, `2 × 0x1c`, `2 × 0x20`) e chama `0x0062e550` (`ATaskTempl::LoadFromBinFile`), seguido de `0x00631110` (`AddTopTask`);
- `0x0062e550`: chama o desserializador recursivo **`0x0062f6c0`** e depois percorre os ponteiros de árvore em memória (`+0x33c` primeiro filho, `+0x338` próximo irmão) para calcular profundidade (`+0x340`);
- **`0x0062f6c0` (auto-recursiva):**
  1. `CALL 0x0062cd70` (`ATaskTemplFixedData`: base fixa + arrays condicionais/variáveis + 6 blocos de recompensa);
  2. `CALL 0x0062fc60` (3 strings UTF-16LE prefixadas por tamanho, mascaradas por `XOR WORD(task_id)`);
  3. `CALL 0x0062fde0` (1 string UTF-16LE prefixada por tamanho, mascarada por `XOR WORD(task_id)`);
  4. leitura de **5 árvores de diálogo `talk_proc`** (mesma estrutura `0x00611be0` já comprovada em `elements.data` Lista 58, com strings mascaradas por `XOR WORD(task_id)`);
  5. `fread(&sub_count, 4)` (`0x0062fafd`): laço `0..sub_count-1` alocando `0x60c` bytes, chamando `0x0062f400`, ligando o filho via `0x0062e490` (`+0x330` pai, `+0x334` irmão anterior, `+0x338` próximo irmão, `+0x33c` primeiro filho) e chamando **`0x0062f6c0` recursivamente**;
  6. `CALL 0x0062f650` (sincronização dos IDs de pai/irmão/filho na estrutura em memória).

### 10.2. Estrutura serializada em disco vs. estrutura em memória (`ATaskTempl`)

- **Em memória:** cada nó `ATaskTempl` ocupa **`1.548` bytes (`0x60c`)** fixos, contendo ponteiros para arrays dinâmicos, ponteiros de árvore (`+0x330..+0x33c`), 4 ponteiros de texto (`+0x21c..+0x228`), 6 ponteiros de recompensa (`+0x1ee..+0x202`) e 5 structs `talk_proc` (`+0x350`, `+0x3dc`, `+0x468`, `+0x4f4`, `+0x580`).
- **Serializado em disco (ordem exata comprovada por nó):**

| Ordem | Bloco serializado | Condição / Contagem | Tamanho em disco | Endereço estático |
|---:|---|---|---|---|
| 1 | Base `ATaskTemplFixedData` | Sempre | `534` B (`0x216`) | `0x0062d050` |
| 2 | Bloco condicional de assinatura/marca | `byte[+0x40] != 0` | `60` B (`0x3c`) | `0x0062d1ca..0x0062d1f1` |
| 3 | Tabela de horários (pares início/fim) | `uint32[+0x4e]` | `count × 48` B (`2 × 0x18`) | `0x0062d24d..0x0062d272` |
| 4 | Lista de itens pré-requisito (`0xca`) | `uint32[+0xca]` | `count × 13` B (`0xd`) | `0x0062d28a..0x0062d2d6` |
| 5 | Lista de itens fornecidos (`0xd3`) | `uint32[+0xd3]` | `count × 13` B (`0xd`) | `0x0062d2f1..0x0062d341` |
| 6 | Bloco condicional de equipe/grupo | `byte[+0x176] != 0` e `uint32[+0x191]` | `count × 32` B (`0x20`) | `0x0062d379..0x0062d3cc` |
| 7 | Lista de alvos/monstros (`0x1a2`) | `uint32[+0x1a2]` | `count × 22` B (`0x16`) | `0x0062d3e7..0x0062d435` |
| 8 | Lista de itens objetivo (`0x1aa`) | `uint32[+0x1aa]` | `count × 13` B (`0xd`) | `0x0062d450..0x0062d49c` |
| 9 | 2× `AWARD_DATA` (sucesso / falha) | Sempre (cada: `75` B base + `uint32[+0x43]` × `AWARD_ITEMS_CAND`) | `75` B + `Σ(1 + 4 + n×13)` B | `0x0062d4f5`, `0x0062d5ed`, `0x0062d9d0` |
| 10 | 2× `AWARD_RATIO_SCALE` (sucesso / falha) | `4` B `count` + `20` B + `count × AWARD_DATA` | Variável | `0x0062d6b8`, `0x0062d7b2`, `0x0062da90` |
| 11 | 2× `AWARD_ITEMS_SCALE` (sucesso / falha) | `4` B `count` + `4` B + `20` B + `count × AWARD_DATA` | Variável | `0x0062d8ac`, `0x0062da90` |
| 12 | 4× strings UTF-16LE prefixadas | Sempre (`4` B `len` + `len × 2` B) | Variável | `0x0062fc60`, `0x0062fde0` |
| 13 | 5× `talk_proc` (diálogos de missão) | Sempre (mesmo layout `0x00611be0`: `136` B + janelas + opções `136` B) | Variável | `0x0062f70a..0x0062faec` |
| 14 | Missões subordinadas recursivas | `4` B `sub_count` → `sub_count × readTaskNode(depth+1)` | Recursivo | `0x0062fafd..0x0062fb72` |

### 10.3. Validação empírica até EOF exato e testes negativos sintéticos

Executado `Lab005CTasksStructuralValidator.java` contra `/samples/tasks.data` (`20.784.995` bytes, `mass_text_extraction = false`, `MAX_DEPTH = 32`):

| Métrica de validação (`tasks.data`) | Resultado comprovado |
|---|---|
| Tamanho do arquivo / cursor final | **`20.784.995` / `20.784.995` bytes (`unexplained_bytes = 0`, `OK_EXACT_EOF`)** |
| Offsets raiz validados com correspondência exata | **`2.817 / 2.817` (`offset_mismatches = 0`)** |
| Nós totais / raiz / subordinados | **`7.992` nós** (`2.817` raiz + **`5.175` subordinados**; profundidade máxima observada = **`3`**) |
| Blocos condicionais / listas observados | `52` nós com assinatura (`60 B`), `1.624` nós com bloco de equipe (`32 B/item`), `284` horários, `389` itens pré-requisito, `154` itens fornecidos, `1.347` monstros-alvo, `2.105` itens-alvo, `2.480` candidatos de recompensa (`6.701` itens), `12.496` janelas e `16.326` opções de diálogo |

Testes negativos sintéticos executados em `/tmp` isolado (removidos ao final):

| Caso sintético | Rejeitado? | Status retornado |
|---|---|---|
| `invalid_magic` (`0x11223344`) | **Sim** | `INVALID_MAGIC:0x11223344` |
| `invalid_version` (`54`) | **Sim** | `INVALID_VERSION:54` |
| `truncated_root_record` (`100` B < `534` B) | **Sim** | `ERROR:TRUNCATED_BYTES_534_AT_16` |
| `forged_array_count` (`ulPremItems = 0x7FFFFFFF`) | **Sim** | `ERROR:FIXED_ARRAY_COUNT_OOB` |
| `trailing_unexplained_bytes` (`+4` B extras) | **Sim** | `TRAILING_BYTES:4` |

### 10.4. Cobertura estrutural vs. cobertura semântica

- **Cobertura estrutural (`VALIDATED` — 100%):** todos os `20.784.995` bytes, `2.817` offsets raiz e `7.992` nós hierárquicos foram validados até o EOF exato com zero bytes inexplicados e zero texto extraído.
- **Cobertura semântica (`PARTIAL` / `PENDING`):** a relação hierárquica pai/filho/irmão, os 6 grupos de recompensa, as 4 strings de missão, os 5 diálogos `talk_proc` e as contagens de arrays condicionais/variáveis estão comprovados pelo código de desserialização. Contudo, os significados individuais de cada campo interno dos blocos fixos de `534` B (`ATaskTemplFixedData`), `75` B (`AWARD_DATA`), `22` B (`MONSTER_WANTED`) e `13` B (`ITEM_WANTED`) permanecem `PENDING` (não foram inferidos sem validação de código consumidor).

### 10.5. Novas evidências e scripts persistidos

- Scripts adicionados em `D:\REA-PW-Lab\scripts\`: `Lab005CTasksLoader.java`, `Lab005CTasksDeserializer.java`, `Lab005CTasksFixedData.java` e `Lab005CTasksStructuralValidator.java`.
- Artefatos persistidos no volume privado `rea-pw-lab-data`:

| Artefato privado | SHA-256 | Conteúdo |
|---|---|---|
| `/data/evidence/lab005c-tasks-loader-pass1.json` | `dd243f57126d7e81ff1a9919aea4f5284321cc0428b866d24aad4f24f440b018` | corpo do laço `0x00630d25..0x0063106f`, `0x0062e550` e `0x00631110` |
| `/data/logs/lab005c-tasks-loader-pass1.log` | `2e95e30c892f1c331d0a12f5b9d719220397274c4904ed42e7e0b5b772a684ab` | log headless |
| `/data/logs/lab005c-tasks-loader-pass1-script.log` | `3e270f6ee1d7ac09932d2fa9bd0b4caa4f312bf83205847b374f8c66aa2693b7` | log do script |
| `/data/evidence/lab005c-tasks-deserializer.json` | `2934c8a29a70cd84795d988c6e5c80bd887e5f105bcb216fe3b0e67adb50e953` | desserializador recursivo `0x0062f6c0` e 9 sub-helpers (`0x0062fc60`, `0x0062fde0`, `0x0062e490`, `0x0062f650`, etc.) |
| `/data/logs/lab005c-tasks-deserializer.log` | `07593f633e677605403e956ee4b61536ae7f34727d2f45af21081ee82faf5e27` | log headless |
| `/data/logs/lab005c-tasks-deserializer-script.log` | `8ff0c69c0c8188897b56103e1b8b7a70b07b3d2dfe6522eb1d10a50487103fed` | log do script |
| `/data/evidence/lab005c-tasks-fixeddata.json` | `93a9c2e5ce98604dba6d3b750944dbb8fcc32480300d33a6ea505578d4edbf01` | `0x0062cd70` (`ATaskTemplFixedData`), `0x0062d9d0` (`AWARD_ITEMS_CAND`) e `0x0062da90` (`AWARD_DATA`) |
| `/data/logs/lab005c-tasks-fixeddata.log` | `f23b752d6be8c80e338df0e2e3812caff5ef5a471b30c66ac1bd98f120335d03` | log headless |
| `/data/logs/lab005c-tasks-fixeddata-script.log` | `14ce043e3286c914f899a441fc70aacf4d92d1ec9c6a66b01180cd4df6bb4753` | log do script |
| `/data/evidence/lab005c-tasks-structural-validation.json` | `329f4baa77f0c38d55c31004690150e546404aa83c5aaa5c871230c7571bb2b3` | validação estrutural completa até EOF exato (`2.817` raiz, `7.992` nós, `0` bytes inexplicados) e 5 testes sintéticos negativos |



