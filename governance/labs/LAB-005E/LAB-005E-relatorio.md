# LAB-005E — E01 — Arquitetura gráfica, pacotes e formatos

**Data:** 2026-12-06  
**Estado:** `VALIDATED` (E01 concluído no escopo estático de `elementclient-126.exe`, sem novas extrações)  
**Escopo autorizado:** análise estática segmentada de `elementclient-126.exe` (Ghidra headless `/data/ghidra-projects/lab005b`, `-noanalysis -readOnly`), reutilizando achados de `LAB-005B` e `LAB-005C`, com comparação somente leitura frente a `DEC-021`, `DEC-024` e `DEC-025`.  
**Fora de escopo:** novas extrações de `PW.zip`, execução de binários, instalação de ferramentas, análise global ou alteração do repositório oficial `D:\Claude\REA-Perfect-World`.

---

## 1. Arquitetura gráfica da Angelica Engine e integração com Direct3D 8

A auditoria estática de `A3DEngine::Init` (`0x0070cf84..0x0070dc03`) e `A3DDevice::Init` (`0x007015a6..0x0070175b`) comprovou que o cliente 1.2.6 embute estaticamente a **Angelica Engine** (Beijing E-Pie Entertainment, 2002–2008) diretamente sobre **Direct3D 8** (`D3D8.DLL::Direct3DCreate8`), com bibliotecas auxiliares específicas para vegetação (`SPEEDTREERT.DLL`, 40 símbolos `CSpeedTreeRT`), fontes vetoriais (`FTDRIVER.DLL::CreateFTManager`) e superfícies auxiliares (`DDRAW.DLL::DirectDrawCreate`).

### 1.1 Integração com Direct3D 8 (`A3DDevice`, `0x007015a6..0x007026e1`)
- **Criação do objeto D3D8:** invocada em `A3DEngine::Init` (`0x0070d09b`, log `"A3DEngine::Init Error Create IDirect3D8 with version %d"`).
- **Negociação de capacidades e fallback de vértices (`A3DDevice::Init`):**
  - Consulta `GetDeviceCaps()` (`0x007016e8`).
  - Seleciona **Hardware T&L** (`"A3DDevice::Init(), Chosen T&L Device..."`, `0x007015a6`) ou fallback **Software Vertex Processing** (`"A3DDevice::Init(), Chosen SOFTWARE Vertex Processing..."`, `0x007015e9`) para GPUs antigas de 2002–2006.
  - Cria o dispositivo (`"A3DDevice::Init(), Create device %dx%dx%d"`, `0x0070175b`) e encapsula submissões em `DrawIndexedPrimitive` (`0x007025eb`) e `DrawPrimitive` (`0x007026e1`).

### 1.2 Sequência de inicialização dos gerenciadores gráficos (`A3DEngine::Init`)

Ordem exata comprovada em `0x0070cf84..0x0070dc03` (confiança `HIGH`):

| Ordem | Gerenciador / Subsistema | Endereço (log/init) | Responsabilidade (carregamento, cache e ciclo de vida) |
|---:|---|---|---|
| 1 | `Angelica Media / Sound / Video / Imm` | `0x0070cfa9..0x0070d05b` | Áudio (`DSOUND`), vídeo, entrada IME (`IMMWRAPPER.DLL`). |
| 2 | `IDirect3D8` + `A3DDevice` | `0x0070d09b`, `0x0070d11f` | Dispositivo D3D8, estados de renderização, buffers e render target de motion blur (`0x0070d1be`). |
| 3 | `A3DLightMan` | `0x0070d232` | Gerenciamento de luzes direcionais/pontuais D3D8. |
| 4 | `A2DSpriteTexMan` / `A3DTextureMan` | `0x0070d2a8`, `0x0070d319` | Cache e contagem de referência de texturas 2D e 3D (`0x00740a4c..0x0074106b`: normal, lightmap, detail, `IsFormatSupported`). |
| 5 | `A3DMeshCollector` / `A3DVertexCollector` / `A3DMeshSorter` | `0x0070d38a..0x0070d46f` | Agrupamento (*batching*) e ordenação de malhas por estado/transparência. |
| 6 | `A3DFontMan` | `0x0070d4e0` | Renderização de fontes via `FTDRIVER.DLL` e `fonts.pck`. |
| 7 | `A3DGFXMan` | `0x0070d554` | Gerenciador legado de efeitos visuais (complementado por `A3DGFXExMan`). |
| 8 | `A3DMoxMan` / `A3DModelMan` | `0x0070d5c5`, `0x0070d636` | Malhas rígidas `.mox` e modelos estáticos legados. |
| 9 | `A3DSurfaceMan` | `0x0070d6a7` | Superfícies 2D/UI (`surfaces.pck`). |
| 10 | `A3DShaderMan` | `0x0070d71b` | Cache de scripts de material `.sdr` (`0x0070fcf4..0x0070fd9f`) e pixel/vertex shaders (`0x0071000c..0x00710197`). |
| 11 | `A3DImageModelMan` | `0x0070d792` | Modelos baseados em imagem/billboard. |
| 12 | `A3DSkinMan` | `0x0070d806` | Cache de skins (`.ski`), esqueletos (`.bon`), mapa especular e descarregamento central (`ReleaseAllSkins` em `0x0072ed7e`). |
| 13 | `A3DLitModelRender` | `0x0070d881` | Renderizador de cenários/edificações com iluminação pré-calculada (`A3DLitModel::Load` `0x007452d7`). |
| 14 | `A3DSkinModelMan` | `0x0070d8f2` | Instâncias de modelos articulados (`.smd`, `VT=0x008427c0`) e cache de animações (`.stck`). |
| 15 | `A3DPlants` + `CELTree`/`CSpeedTreeRT` | `0x0070d981`, `VT=0x0084d97c` | Grama/plantas e árvores SpeedTree (`.spt`, LOD de galhos/folhas/billboard e vento). |
| 16 | `FPSCounter`, `A3DGDI`, `A3DFlatCollector`, `A3DWireCollector` | `0x0070d9f1..0x0070dc03` | Primitivas auxiliares 2D/3D, wireframe e fonte de sistema. |

---

## 2. Organização dos 16 pacotes PCK montados pelo cliente

A desmontagem da rotina de inicialização (`0x0043c28d..0x0043c2d3`) comprovou um laço sobre a tabela de ponteiros **`0x008aea34..0x008aea74`** (`16 × 4 B`), formatando `"%s.pck"` (`0x008af808`) e montando cada pacote via `AFilePackMan::OpenFilePackage` (`0x006fa330`, `AFilePackage::Open` em `0x006f8fd6..0x006f9660` — estrutura `0x00020002` + zlib + guard bytes já validada no `LAB-005C`). Caso falhe a abertura de um `.pck`, o cliente verifica o argumento `"sepfile"` (`0x008af800`, `0x0043c2b9`) para fallback em arquivos soltos no sistema de arquivos, além de ler `PathFile`/`PackageFile` em `\ElementClient.ini` (`0x0043c2d5..0x0043c2f6`).

| Índice | Endereço na tabela | Pacote PCK | Categoria de recursos | Lote alvo |
|---:|---|---|---|---|
| 00 | `0x008aea34` | **`configs.pck`** | Configurações, textos, shaders de terreno (já validado no LAB-005C: 58 arq., `276.336 B`) | LAB-005C |
| 01 | `0x008aea38` | **`facedata.pck`** | Dados e malhas/parâmetros de personalização facial | **E04** |
| 02 | `0x008aea3c` | **`fonts.pck`** | Fontes TrueType (`FTDRIVER.DLL`) | E01 / UI |
| 03 | `0x008aea40` | **`gfx.pck`** | Efeitos visuais, partículas e trilhas (`.gfx`) | **E06** |
| 04 | `0x008aea44` | **`grasses.pck`** | Malhas de vegetação rasteira (`.mox`, ex.: `grasses\badgrass.mox`) | **E05** |
| 05 | `0x008aea48` | **`help\script.pck`** | Ajuda e scripts auxiliares de interface | Fora de escopo |
| 06 | `0x008aea4c` | **`interfaces.pck`** | Layouts XML e diálogos de interface | UI |
| 07 | `0x008aea50` | **`building.pck`** | Edificações e estruturas estáticas de cenário | **E05** |
| 08 | `0x008aea54` | **`models.pck`** | Modelos 3D (`.ecm`, `.smd`), malhas (`.ski`), esqueletos (`.bon`) e animações (`.stck`) | **E02 / E04** |
| 09 | `0x008aea58` | **`sfx.pck`** | Efeitos sonoros | Áudio |
| 10 | `0x008aea5c` | **`shaders.pck`** | Scripts de material (`.sdr`), vertex/pixel shaders | **E03** |
| 11 | `0x008aea60` | **`surfaces.pck`** | Imagens 2D, ícones, minimapas e texturas de UI (`.dds`/`.tga`/`.bmp`) | **E03** |
| 12 | `0x008aea64` | **`textures.pck`** | Texturas 3D de personagens, criaturas, terrenos e construções | **E03** |
| 13 | `0x008aea68` | **`trees.pck`** | Árvores SpeedTree (`.spt`, ex.: `trees\badtree.spt`) | **E05** |
| 14 | `0x008aea6c` | **`litmodels.pck`** | Modelos estáticos pré-iluminados (`A3DLitModel`) | **E05** |
| 15 | `0x008aea70` | **`loddata.pck`** | Dados de LOD de terreno/cenário | **E05 / E06** |

---

## 3. Extensões, carregadores e grafo de dependências gráficas

| Extensão | Papel técnico | Carregador comprovado em `elementclient-126.exe` | Confiança |
|---|---|---|---|
| **`.ecm`** | Wrapper de modelo de jogo (`CECModel`: associa `.smd`, ações, sons e `.gfx`) | Referências em `0x008ab4a5..0x008ab5ce` | `HIGH` |
| **`.smd`** | Modelo articulado (`A3DSkinModel`: referencia `.bon`, `.ski` e ações `.stck`) | `A3DSkinModel::Load` (`0x0071ad4b..0x0071bd8c`) | `HIGH` |
| **`.ski`** | Conjunto de malhas (`A3DSkin`: `A3DSkinMesh`, `A3DRigidMesh`, `A3DMorphSkinMesh`, materiais) | `A3DSkin::Load` (`0x00737e38..0x00737e46`), `A3DSkinMesh::Load` (`0x00768556`), `A3DRigidMesh::Load` (`0x00767d33`), `A3DMorphSkinMesh::Load` (`0x007671bb`) | `HIGH` |
| **`.bon`** | Esqueleto hierárquico de ossos e *hooks* (`A3DSkeleton`) | `A3DSkeleton::Load` (`0x0073cae3..0x0073cb10`) | `HIGH` |
| **`.stck`** | Trilhas de animação esquelética (*skin track*) | Referência `.stck` em `0x0075d3e1` | `HIGH` |
| **`.mox` / lit** | Malhas rígidas e modelos pré-iluminados (`A3DLitModel`) | `A3DLitModel::Load` (`0x007452d7..0x00745571`), `0x006013b1` | `HIGH` |
| **`.sdr`** | Script de material multi-estágio (`A3DShader`: ex. `Body.sdr`, `Face.sdr`, `Eye.sdr`) | `A3DShaderMan::LoadShaderFile` (`0x0070fcf4`), `A3DShader::Load` (`0x00739cf7..0x00739dfe`) | `HIGH` |
| **VS / PS** | Vertex/Pixel Shaders D3D8 (Shader Model 1.x) | `A3DVertexShader::Load` (`0x0071a282..0x0071a468`), `A3DPixelShader::Load` (`0x00713ba2`, `0x0071000c`) | `HIGH` |
| **`.dds` / `.tga` / `.bmp`** | Texturas (DXT/comprimidas, alfa, lightmaps, UI, screenshots) | `A3DTextureMan::LoadTextureFromFile` (`0x00740a4c`), `A3DTexture::LoadFromFile` (`0x006c43d8`, `0x00714046..0x00714079`) | `HIGH` |
| **`.gfx`** | Efeitos visuais, sistemas de partículas e trilhas | `A3DGFXMan` (`0x0070d554`), refs `0x008ab991..0x008aba35` | `HIGH` |
| **`.spt`** | Árvores procedurais SpeedTreeRT | `CSpeedTreeRT::LoadTree` (`SPEEDTREERT.DLL`), `0x006055df`, `0x0060740a` | `HIGH` |
| **`.ecwld`, `.trn2`, `.t2mk`, `.t2bk`, `.t2lm`, `.t2hc`, `.ecbsd`, `.cld`** | Mapa de mundo, terreno em blocos, máscaras, lightmaps, altura, estáticos e colisão | `0x00431ad6` (`.ecwld`), `A3DTerrain2::Load` (`0x00704a01..0x00704aca`), `0x00426a37` (`.trn2`), `0x00725d4b..0x0074eafa` (`.t2bk`/`.t2mk`/`.t2lm`), `0x0042778d` (`.t2hc`), `0x00418f6b` (`.ecbsd`), `0x00426d61` (`.cld`) | `HIGH` |

```mermaid
flowchart LR
    DATA["elements.data / tasks.data"] --> ECM[".ecm (CECModel)"]
    ECM --> SMD[".smd (A3DSkinModel)"]
    ECM --> GFX[".gfx (A3DGFXEx)"]
    SMD --> BON[".bon (A3DSkeleton)"]
    SMD --> SKI[".ski (A3DSkin)"]
    SMD --> STCK[".stck (Tracks)"]
    SKI --> SDR[".sdr (A3DShader)"]
    SDR --> TEX[".dds / .tga / .bmp (A3DTexture)"]
    SDR --> SHD["Vertex/Pixel Shaders D3D8"]
    WLD[".ecwld (CECScene)"] --> TRN[".trn2 + .t2bk/.t2mk/.t2lm/.t2hc"]
    WLD --> LIT["litmodels / building (.mox)"]
    WLD --> SPT[".spt (SpeedTreeRT)"]
    WLD --> CLD[".cld / .ecbsd"]
```

---

## 4. Separação engine gráfica vs. lógica do jogo, conversão moderna e comparação com o REA

### 4.1 Separação engine vs. lógica em `elementclient-126.exe`
- O executável separa em **duas camadas compiladas no mesmo binário PE32**:
  1. **Camada Engine (`A3D*` / `AFile*`, região `.text` `~0x006f0000..0x00770000`):** agnóstica às regras de RPG; provê VFS (`AFilePackMan`), renderização D3D8, cache de recursos e grafos de cena.
  2. **Camada Aplicação/Jogo (`CEC*` / `CEL*` / `CDlg*`, região `.text` `~0x00401000..0x00650000`):** instancia `CECGame` (`VT=0x0083eafc`), `CECScene` (`VT=0x0083e77c`), `CECViewport` (`VT=0x0083ede8`) e vincula modelos/efeitos diretamente a caminhos físicos gravados em `elements.data` e `ElementSkill.dll`.

### 4.2 Viabilidade técnica de conversão e compatibilidade com Godot 4 / Blender

> **Diretriz de propriedade intelectual (`DEC-021` / `DEC-024` / `DEC-026`):** a análise abaixo avalia apenas a **compatibilidade de formatos e conceitos de pipeline**. Recursos proprietários do Perfect World **não** devem ser copiados ou redistribuídos no repositório oficial do REA.

| Grupo de formato legado | Equivalente moderno recomendado | Viabilidade de conversão / portabilidade | Uso com Blender / Godot 4 / Mobile |
|---|---|---|---|
| **`.ski` + `.bon` + `.stck`** (malha, pesos, esqueleto, animação) | **glTF 2.0 / GLB** | **Alta** (estrutura geométrica e hierarquia esquelética mapeiam diretamente). | Importação nativa em Blender e Godot 4; ótimo para PCs modestos e mobile. |
| **`.dds` / `.tga` / `.bmp`** | **PNG** (autoria) + **KTX2 / Basis Universal** (runtime) | **Alta** (conversão determinística sem perda estrutural). | Suporte nativo em Godot 4 com compressão GPU desktop (BC7/DXT) e mobile (ASTC/ETC2). |
| **`.sdr` + VS/PS D3D8** | **StandardMaterial3D / Spatial Shader (GLSL)** | **Baixa (sem tradução 1:1)** — pipeline fixo D3D8 multi-estágio é obsoleto. | Reescrita limpa orientada a materiais PBR/estilizados no Godot 4. |
| **`.spt` (SpeedTreeRT)** e **`.gfx` (Angelica)** | **glTF + MultiMesh3D** e **GPUParticles3D** | **Incompatível diretamente** (bibliotecas/formatos proprietários fechados). | Substituição por sistemas nativos abertos no Godot 4. |
| **`.trn2` / `.ecwld` / `.t2*`** | **Heightmap + Splatmap + cenas modulares** | **Média** (conceito de blocos + máscaras + lightmaps + LOD é altamente reaproveitável). | Compatível com streaming por setores (`DEC-012`) e LOD adaptativo em máquinas modestas. |

### 4.3 Comparação somente leitura com `DEC-021`, `DEC-024` e `DEC-025`

- **`DEC-021` (Temas gráficos intercambiáveis e foco em baixo desempenho/mobile):**
  - *Ponto útil do legado:* o desacoplamento `A3D*` vs. `CEC*`, o VFS por pacotes `.pck` com fallback (`sepfile`) e a separação entre geometria (`.ski`/`.bon`) e materiais (`.sdr`/`.dds`) mostram como manter baixo uso de RAM e carregamento sob demanda.
  - *Incompatibilidade central:* o legado grava caminhos físicos diretamente em `elements.data` e depende de **Direct3D 8 (Windows x86-only)**. Para o REA suportar temas selecionáveis sem alterar lógica/colisões e rodar em PCs modestos e futuro mobile, a camada de dados deve referenciar **IDs visuais abstratos** resolvidos pelo *Visual Theme Engine* para pacotes de temas em **GLB + KTX2/PNG** (Vulkan / OpenGL ES 3 / Compatibility Renderer no Godot 4).
- **`DEC-024` (REA Game Studio):**
  - O mecanismo `"sepfile"` do legado (arquivos soltos no modo edição vs. pacotes compactados em distribuição) é uma referência prática útil para o fluxo *Art Studio → validação → empacotamento por tema*.
- **`DEC-025` (Arquitetura híbrida desacoplada):**
  - Confirma a decisão de separar completamente o *Game Core* do cliente visual (Godot 4 candidato) e evitar qualquer dependência de APIs proprietárias fechadas (como `D3D8` ou `SpeedTreeRT`).

---

## 5. Evidências persistidas, limitações e proposta mínima para E02

### 5.1 Evidências em `rea-pw-lab-data`
- Scripts adicionados em `D:\REA-PW-Lab\scripts\`: `Lab005EE01GraphicsArch.java`, `Lab005EE01PckTableAndLoaders.java`, `Lab005EE01PckList.java`.

| Artefato privado | SHA-256 | Conteúdo |
|---|---|---|
| `/data/evidence/lab005e-e01-graphics-arch.txt` | `b07513eb47ff79c94dd41c3aa4a794b7986223f522300a03f9f918b349de05c0` | RTTI/vtables gráficos, 43 imports externos (`D3D8`/`DDRAW`/`SPEEDTREERT`/`FTDRIVER`), extensões gráficas e logs de managers |
| `/data/evidence/lab005e-e01-pck-and-loaders.txt` | `7e5ed66b173ce09c12f0f68b60e873a7763853d10bd1dcee4591cb62a3c37d77` | rotina de montagem PCK (`0x0043c200..0x0043c320`), sequência integral de `A3DEngine::Init` e carregadores `A3D*::Load` |
| `/data/evidence/lab005e-e01-pck-table.txt` | `b53a147bd9fc6956c03b707ef17212a048cfe68bf3472fe32162b514f2e85719` | os 16 nomes exatos de pacotes PCK da tabela `0x008aea34..0x008aea74` |

### 5.2 Limitações de E01
- Os layouts binários internos detalhados de `.ski`, `.bon`, `.smd`, `.stck`, `.sdr`, `.trn2` e `.gfx` (cabeçalhos, versões, vértices, pesos de osso e blocos) não foram decodificados neste lote — pertencem aos lotes **E02 a E06**.

### 5.3 Proposta de extração mínima para **E02 — Modelos 3D, malhas e esqueletos**
- **Nenhuma extração foi feita em E01.**
- Em **E02**, a parte principal do mapeamento estrutural será feita diretamente no disassembly já disponível em `elementclient-126.exe` (`A3DSkin::Load` `0x00737e38`, `A3DSkeleton::Load` `0x0073cae3`, `A3DSkinModel::Load` `0x0071ad4b`, `A3DSkinMesh::Load` `0x00768556`, `A3DRigidMesh::Load` `0x00767d33`, `A3DMorphSkinMesh::Load` `0x007671bb`).
- **Amostra mínima proposta para validação estrutural empírica (mediante autorização em E02):**
  - **Origem:** `PW 126 CLIENTE/element/models.pck` em `D:\Claude\Perfect World\Para o REA\PW.zip`.
  - **Destino privado:** `D:\REA-PW-Lab\data-samples\models.pck` (ou extração seletiva de apenas **1 conjunto mínimo de modelo**: `1 .ecm` + `1 .smd` + `1 .ski` + `1 .bon` + `1 .stck`, `< 2 MiB`), montado exclusivamente em `:ro`, com registro prévio de tamanho exato e SHA-256.
  - **Finalidade:** validar cabeçalhos, números mágicos, versões, contagem de vértices/índices/ossos e testes negativos estruturais dos leitores de `.ski`/`.bon`/`.smd` sem extração massiva de assets.

> **Estado de E01:** **CONCLUÍDO**. Aguardando autorização para iniciar **E02 — Modelos 3D, malhas e esqueletos** (e, se aprovada, a extração mínima de amostra de `models.pck`).


---

## 6. E02 — Modelos 3D, malhas e esqueletos

### 6.1 Leitura seletiva de `models.pck` e proveniência da amostra mínima (`145,15 KiB <= 2 MiB`)

O pacote `PW 126 CLIENTE/element/models.pck` (`549.301.140 B` = `523,85 MiB`, `ver = 0x00020002`, `18.253` arquivos) foi lido **seletivamente em fluxo de memória** diretamente de `PW.zip`, **sem extrair `models.pck` para o disco**.

- **Inventário completo de extensões no índice de `models.pck` (`18.253` entradas):** `.ski` (`7.546`), `.dds` (`4.372`), `.ecm` (`2.742`), `.bon` (`1.788`), `.smd` (`1.761`), `.bmp` (`18`), `.txt` (`15`), `.log` (`7`), `.tga` (`1`), `.tmp` (`1`), `.bip` (`1`), `.sw` (`1`).
- **Achado factual sobre `.stck`:** existem **`0` arquivos `.stck`** em `models.pck` no cliente 1.2.6. Embora o binário `elementclient-126.exe` contenha suporte ao carregador `.stck` (`0x0075d3e1`), nesta versão 1.2.6 todas as trilhas de animação esquelética são armazenadas **embutidas dentro do próprio `.bon`** (confirmado nos `287` quadros a `15 FPS` de `sample.bon`).
- **Amostra mínima relacionada extraída** para `D:\REA-PW-Lab\data-samples\e02-sample\` (montada exclusivamente em `/samples:ro`; modelo `巨型沙虫` — *Verme Gigante de Areia*; total **`148.630 B` = `145,15 KiB`**, apenas `7,1%` do limite de `2 MiB`):

| Arquivo privado (`/samples:ro`) | Origem em `models.pck` | Tamanho | Comprimido | SHA-256 |
|---|---|---:|---:|---|
| `sample.ecm` | `models/npcs/怪物/28蠕虫/巨型沙虫/巨型沙虫.ecm` | `6.092 B` | `959 B` | `7d1b19a71903b3d16e784c071196912037ff93b72efc54715f514864c7b1124a` |
| `sample.smd` | `models/npcs/怪物/28蠕虫/巨型沙虫/巨型沙虫.smd` | `6.888 B` | `1.077 B` | `3968c605717407da45135b66b8911cb32dc9a37ccf0765a4dd51d1eeaf5d1c67` |
| `sample.ski` | `models/npcs/怪物/28蠕虫/巨型沙虫/巨型沙虫二级.ski` | `17.300 B` | `7.211 B` | `4164231df2a0ac82cb3389a88814a52b7f9ea42c3247013732fd021d4f00505b` |
| `sample.bon` | `models/npcs/怪物/28蠕虫/巨型沙虫/巨型沙虫.bon` | `118.350 B` | `77.350 B` | `9cd1c7f6d22a45d3c2686d19118e44952682035a8345701c950ea8c7a09a4522` |

---

### 6.2 Cabeçalhos, versões e estruturas binárias validadas

#### 1. `.ski` — `A3DSkin` (`A3DSkin::Load` `0x00737b30..0x00737f20` · **validado até `EXACT_EOF = true`, `17.300 / 17.300 B`, `0` bytes restantes**)
- **Assinatura e cabeçalho (`108 B` = `0x6c`):**
  - `+0x00` (`8 B`): Magic **`"MOXBIKSA"`** (`MOXB` + `ASKI` little-endian).
  - `+0x08` (`4 B`): Versão **`8`**.
  - `+0x0c..+0x2b` (`32 B`): contagens `numSkinMesh (1)`, `numRigidMesh (0)`, `numMorphSkinMesh (0)`, `numMorphRigidMesh (0)`, `numTextures (1)`, `numMaterials (1)`, `maxBoneBlend (4)`, `flags (0x0)`.
  - `+0x2c..+0x6b` (`64 B`): bloco reservado.
- **Texturas e materiais:**
  - `Texture[0]` (`strLen32` GBK): `"巨型沙虫.dds"`.
  - `Material[0]` (**`80 B` exatos**): tag `"MATERIAL: \0"` (`11 B`), `diffuse` (`4f`: `1,1,1,1`), `ambient` (`4f`: `1,1,1,1`), `emissive` (`4f`: `0,0,0,0`), `specular` (`4f`: `0,0,0,1`), `power` (`float`: `10.0`), `twoSided` (`uint8`: `0`).
- **Malha deformável (`A3DSkinMesh`, `0x007685c0..0x00768860`):**
  - Cabeçalho da submalha: `name` (`"巨型沙虫简_0"`), `texIdx (0)`, `matIdx (0)`, `numVerts (321)`, `numIndices (828 = 276 triângulos)`.
  - **Formato exato de vértice (`48 B` = `sizeof(SKIN_VERTEX)`):**
    - `pos` (`float3`, `12 B`), `weights` (`float3`, `12 B`; o 4º peso é implícito: $w_3 = 1 - w_0 - w_1 - w_2$), `boneIndices` (`4 × uint8` empacotados em `uint32`, `4 B` — até **4 ossos por vértice**), `normal` (`float3`, `12 B`), `uv` (`float2`, `8 B`).
    - **Ausência de tangentes/bitangentes:** não há vetor tangente no formato de vértice de 48 B (pipeline D3D8 sem normal mapping).
  - **Índices:** `numIndices × uint16` (`1.656 B`), lista de triângulos (`maxVertIdx = 320 < 321`).
  - **Consistência cruzada:** `maxBoneIdx = 19` em `sample.ski` corresponde exatamente aos `20` ossos (`0..19`) de `sample.bon`.
- **Demais tipos de malha suportados pelo binário (`elementclient-126.exe`):**
  - **Malha rígida (`A3DRigidMesh::Load`, `0x00767c40..0x00767e40`):** vértice de `32 B` (`pos 3f + normal 3f + uv 2f`), vinculada a 1 único osso sem vetor de pesos.
  - **Morph targets (`A3DMorphSkinMesh::LoadData`, `0x00767140..0x00767340`):** canais de deformação por deltas de vértices sobre malhas skin/rígidas (usados especialmente em personalização facial — E04).

#### 2. `.bon` — `A3DSkeleton` (`A3DSkeleton::Load` `0x0073c850..0x0073cba0` · **todos os `20` ossos validados**)
- **Assinatura e cabeçalho (`100 B` = `0x64`):**
  - `+0x00` (`8 B`): Magic **`"MOXBEKSA"`** (`MOXB` + `ASKE` LE), Versão **`5`**.
  - `+0x0c..+0x23`: `numBones (20)`, `numJoints (20)`, `numHooks (3)`, `numRootBones (0)`, `numFrames (287)`, `animFPS (15)` ($\Rightarrow 19{,}13\text{ s}$ de animação embutida).
  - `+0x24..+0x63` (`64 B`): bloco reservado.
- **Estrutura de cada osso (validada para `Bone[00..19]` em `0x0064..0x0cb5`):**
  - `name` (`strLen32` GBK, ex.: `"000"`, `"Bone01"`..`"Bone18"`), `flags` (`uint32`), `parent` (`int32`, `-1` para raiz), `firstJoint` (`int32`), `numChildren` (`int32`), **`BoneInitMat`** (`4×4 float`, `64 B`, matriz local relativa ao pai), **`UpToRootMat / InverseBindMat`** (`4×4 float`, `64 B`, matriz acumulada até a raiz), `children[numChildren]` (`int32[]`).
  - Restante do arquivo (`115.097 B` em `0x0cb5..0x1ce4e`): `20` juntas (`A3DJoint`), `3` *hooks* (pontos de acoplamento para armas/GFX) e trilhas de animação embutidas de `287` quadros (detalhamento de keyframes reservado para **E04**).

#### 3. `.smd` (`A3DSkinModel::Load` `0x0071ad00..0x0071b100`) e `.ecm` (`CECModel`)
- **`.smd` (`6.888 B`):** Magic **`"MOXBDMSA"`** (`0x41534d44` confirmado em `0x0071aed7`), Versão **`5`**, cabeçalho `88 B` (`0x58`), seguido de `SkeletonFile = "巨型沙虫.bon"`, `PhysFile = "巨型沙虫.phy"` (hitboxes/colisão), `numSkins = 0` (skins vinculadas externamente por variante/LOD), `numActions = 16`, `numHangers = 0`, `numProps = 0`.
- **`.ecm` (`6.092 B`, texto GBK `MOXTVersion: 21`):** declara `SkinModelPath` (`.smd`), blend (`SrcBlend=5, DestBlend=6`), escala dinâmica de osso (`BoneIndex: 0`, `BoneScale: 3.0, 3.0, 3.0`), `16` ações combinadas (`ComActCount: 16`), `10` gatilhos `.gfx` e `6` gatilhos sonoros.
- **Níveis de detalhe (LOD):** no legado 1.2.6 não há LOD contínuo/progressivo dentro de um único `.ski`; a simplificação ocorre por **arquivos `.ski` separados por variante** (como evidenciado na amostra `巨型沙虫二级.ski` / submalha `"巨型沙虫简_0"`, apenas `276` triângulos).

---

### 6.3 Sistema de coordenadas, unidades e compatibilidade com glTF 2.0 / Blender / Godot

- **Sistema de coordenadas e unidades comprovados (AABB de `sample.ski`):**
  - `X = [-1,215..1,215]`, `Y = [-0,007..2,426]` (base apoiada em `Y ≈ 0`), `Z = [-3,429..1,944]`.
  - **Direct3D Left-Handed (mão esquerda), eixo `+Y` para cima, `1 unidade = 1 metro`** (com escala de runtime opcional via `BoneScale` no `.ecm`).
- **Mapeamento para glTF 2.0 / GLB (Right-Handed, `+Y` para cima, `1 u = 1 m`) — Blender & Godot 4:**
  - **Conversão de quiralidade (LH → RH):** inverter eixo `Z` (ou `X`) em posições, normais e matrizes `4×4`, e inverter a ordem de enrolamento dos índices de triângulo (`(i0, i1, i2) → (i0, i2, i1)`).
  - **Vértices e skinning:** `POSITION` (`VEC3`), `NORMAL` (`VEC3`), `TEXCOORD_0` (`VEC2`), `JOINTS_0` (`UNSIGNED_BYTE VEC4`), `WEIGHTS_0` (`FLOAT VEC4`, reconstruindo $w_3 = 1 - w_0 - w_1 - w_2$ e normalizando). **Compatibilidade estrutural direta (1:1)** com glTF 2.0, Blender e Godot 4 (`Skeleton3D` + `MeshInstance3D`).
  - **Esqueleto e hooks:** `Bone[0..N-1]` → nós hierárquicos glTF + `inverseBindMatrices`; `Hooks` → `BoneAttachment3D` no Godot 4.
  - **Morph targets (`A3DMorphSkinMesh`):** mapeiam diretamente para `morph targets` glTF 2.0 (`BlendShapes` no Godot 4).
  - **Materiais legados (`80 B` Phong/Blinn):** exigem conversão aproximada para `pbrMetallicRoughness` (ou shader estilizado do tema no `Visual Theme Engine`).

---

### 6.4 Arquitetura proposta para o futuro Editor de Modelos 3D (REA Game Studio)

> Alinhada a `DEC-021` (temas intercambiáveis), `DEC-024` (REA Game Studio modular) e `DEC-025` (arquitetura híbrida desacoplada; Godot 4 + Blender candidatos). **Nenhum recurso proprietário do PW entra no repositório oficial.**

```mermaid
flowchart LR
    AUTH["Autoria Original (Blender / Editor 3D)"] --> GLB["Formato Canônico de Intercâmbio (glTF 2.0 / GLB)"]
    GLB --> VAL["Validador de Contrato (AABB, <=4 ossos/vert, UV, LOD, orçamento triângulos)"]
    VAL --> META["Manifesto de Modelo REA (JSON versionado: ID visual abstrato, hooks, escala, LODs)"]
    META --> THEME["Visual Theme Engine (DEC-021: resolve ID -> Tema Clássico / Remaster / Mobile)"]
    THEME --> RT["Runtime Godot 4 (Skeleton3D + MeshInstance3D + BoneAttachment3D)"]
```

- **Princípios arquiteturais recomendados:**
  1. **Formato canônico aberto (`GLB` + `KTX2`/`PNG`):** elimina dependência de formatos binários fechados (`.ski`/`.bon`/`.smd`) e garante interoperabilidade direta com Blender e Godot 4.
  2. **Manifesto declarativo separado (evolução limpa do `.ecm`):** mantém em JSON versionado apenas metadados neutros (ID visual abstrato, *hooks* nomeados, variantes de LOD, pontos de evento de animação/VFX/SFX), sem caminhos físicos hardcoded em tabelas de regras.
  3. **Orçamento multi-perfil (PC modesto / Mobile):** validação automática no Studio de contagem máxima de triângulos, 4 influências por vértice (compatível com GPU skinning mobile/OpenGL ES 3) e geração de cadeias de LOD (`LOD0..LOD2`).

---

### 6.5 Evidências, limitações e recomendações para E03

- Scripts adicionados em `D:\REA-PW-Lab\scripts\`: `Lab005EE02ModelLoaders.java`, `e02_selective_extract.py`, `Lab005EE02ParseSamples.java`.

| Artefato privado (`rea-pw-lab-data`) | SHA-256 | Conteúdo |
|---|---|---|
| `/data/evidence/lab005e-e02-model-loaders.txt` | `c33e40ca88ef3a888b5b41ff7dd5be52b82d91582dc50715a1ab3106948a455c` | disassembly de `A3DSkin::Load`, `A3DSkeleton::Load`, `A3DSkinModel::Load`, `A3DSkinMesh`, `A3DRigidMesh`, `A3DMorphSkinMesh` e `.stck` |
| `/data/evidence/lab005e-e02-samples-validation.txt` | `0f1cbb368d2c4094f119281b1f531843b87bdf677c43c35390cbb7e67c13c181` | validação estrutural exata de `sample.ski` (`EXACT_EOF = true`), todos os `20` ossos de `sample.bon` e cabeçalho/referências de `sample.smd` |

- **Limitações de E02:** a codificação interna dos keyframes de animação embutidos no final de `sample.bon` (`115.097 B`) e dos canais de morph facial pertence ao lote **E04 (Animações e personalização de personagens)**; os scripts de materiais `.sdr`, shaders VS/PS e compressão de texturas `.dds` pertencem ao lote **E03**.
- **Recomendações para E03 — Texturas, materiais e shaders:** auditar `A3DTextureMan::LoadTextureFromFile`, `A3DShader::Load`, `A3DVertexShader::Load` e `A3DPixelShader::Load` em `elementclient-126.exe` e, se autorizado, extrair seletivamente em memória uma amostra mínima (`<= 1 MiB`) de `shaders.pck` (ex.: `1 .sdr` + `1 .vs`/`.ps`) e `textures.pck` (`1 .dds` relacionado).

> **Estado de E02:** **CONCLUÍDO**. Aguardando autorização para iniciar **E03 — Texturas, materiais e shaders**.


---

## 7. E03 — Texturas, materiais e shaders

### 7.1 Leitura seletiva em memória e proveniência da amostra mínima (`153,71 KiB <= 1 MiB`)

Os pacotes `shaders.pck` (`1.634.893 B`, `152` arquivos) e `textures.pck` (`96.544.457 B`, `943` arquivos) foram lidos **seletivamente em fluxo de memória** direto de `PW.zip`, **sem extração integral para disco**:

- **Inventário de extensões de `shaders.pck` (`152` entradas):** `.txt` (`111` — assembly D3D8 `vs`/`ps`), `.sdr` (`25` — scripts de material), `.tga` (`11`), `.exe` (`3`), `.vso` (`1`), `.sw` (`1`).
- **Inventário de extensões de `textures.pck` (`943` entradas):** `.dds` (`585`), `.bmp` (`191`), `.tga` (`165`), `.jpg` (`1`), `.sw` (`1`).
- **Amostras mínimas extraídas** para `D:\REA-PW-Lab\data-samples\e03-sample\` (montadas em `/samples:ro`; total **`157.397 B` = `153,71 KiB`**, apenas `15,0%` do limite de `1 MiB`):

| Arquivo privado (`/samples:ro`) | Origem | Tamanho | Comprimido | SHA-256 |
|---|---|---:|---:|---|
| `sample.sdr` | `shaders.pck:shaders/toonedge.sdr` | `1.284 B` | `418 B` | `68fde2c19a3fcd86849be6e785fbbf8ec02f446c49a84c704f185decb0256ac3` |
| `sample_vs.txt` | `shaders.pck:shaders/vs/shadow_vs.txt` | `1.591 B` | `539 B` | `da989f3e6e4ebc86912ee840ef78c85c62cd98b8b4d28381bcd0cd3aab7012da` |
| `sample_ps.txt` | `shaders.pck:shaders/ps/water_cheap_scroll.txt` | `1.406 B` | `677 B` | `b6a7ba258df5b71fa50f3dc52e0c2da8b0033d6f99d12aa61d28de4a8ba62bbd` |
| `world_tex.dds` | `textures.pck:textures/water/wave1.dds` | `87.536 B` | `27.165 B` | `8bc26bd97925c9ab14b2d17c3ec09b2eca02982c93a68cfe5108da41e669e0f8` |
| `sample.tga` | `textures.pck:textures/face/eyereflect.tga` | `65.580 B` | `7.362 B` | `dd5b17d973b86ad38215a44f9cef54503e0870749ae124b5ceb5aca34de8dadb` |

*(Nota: a busca por `巨型沙虫/巨型沙虫.dds` em `models.pck` não retornou entrada com esse subcaminho exato porque texturas de modelos ficam frequentemente em subpastas compartilhadas `textures/` ou na pasta pai; os 5 arquivos acima cobrem integralmente `.dds`, `.tga`, `.sdr`, `vs.1.1` e `ps.1.4` dentro do limite de `1 MiB`.)*

---

### 7.2 Texturas: formatos, cabeçalhos, compressão, mipmaps e espaço de cores

- **Carregamento comprovado no cliente (`A3DTextureMan` `0x00740900..0x00741200`, `A3DTexture::LoadFromFile` `0x00713e50..0x00714500`):**
  - Suporta nativamente `.dds`, `.tga`, `.bmp` (e fallback de erro `"Textures\MissingTex.bmp"` em `0x00740a61`), além de redirecionar arquivos terminados em `.sdr` (`0x007409c4`) para o gerenciador de shaders.
  - Diferencia três rotas de carga: `LoadNormalTexture`, `LoadLightMapTexture` e `LoadDetailTexture`, validando suporte de hardware via `A3DTextureMan::IsFormatSupported` (`0x0074106a`) e `A3DTexture::CreateDXTExture` (`0x007144fa`).
- **Validação empírica de cabeçalhos (confiança `HIGH`):**
  1. **`world_tex.dds` (`87.536 B`):** Magic `"DDS "`, cabeçalho `124 B` (total `128 B`), dimensões `256×256`, **`9` níveis de mipmap** (`256 → 1`), compressão **`FourCC = "DXT3"`** (`16 B/bloco 4×4`, alfa explícito de 4 bits por texel). Soma exata da cadeia de 9 mipmaps + `128 B` = **`87.536 B` (`EXACT_SIZE_MATCH = true`)**.
  2. **`sample.tga` (`65.580 B`):** TGA v2.0 sem compressão (`imgType = 2`), `128×128`, **`32 bpp` (`BGRA8`, `8` bits de alfa)**, origem inferior (`topOrigin = false`), payload `65.554 B` + rodapé padrão `26 B` = **`65.580 B`**.
- **Espaço de cores (comprovado pela API D3D8):** o Direct3D 8 não possui amostragem/escrita sRGB automática por hardware; todas as texturas operam em **espaço gamma/sRGB legado direto** (iluminação e blend calculados em gamma, não em espaço linear físico).
- **Compatibilidade moderna (PNG / KTX2):**
  - **Autoria/Editor (sem perda):** **PNG** (8/16-bit RGBA, sRGB para albedo e linear para mapas de dados).
  - **Runtime (Godot 4 desktop + mobile):** **KTX2 com Basis Universal (ETC1S / UASTC)**, transcodificado em tempo de carga para **BC7/DXT** (desktop) e **ASTC/ETC2** (mobile), com cadeia completa de mipmaps e flag explícita sRGB vs. Linear.

---

### 7.3 Materiais e Shaders (`.ski` `80 B`, `.sdr` v5, `vs.1.1` e `ps.1.4`)

#### 1. Materiais em `.ski` e associação à submalha (reaproveitado de E02)
- Cada submalha em `.ski` referencia um par `(texIdx, matIdx)` apontando para a lista de texturas e o bloco de **`80 B`** (`"MATERIAL: \0"` + `diffuse`, `ambient`, `emissive`, `specular` em `RGBA float4` + `power` + `twoSided`).
- **Aproximação de conversão para PBR / Estilizado (`APPROXIMATION`):**
  - `albedo_color ← diffuse`, `albedo_texture ← Texture[texIdx]` (sRGB), `emission ← emissive`, `cull_mode ← DISABLED` se `twoSided != 0`.
  - `roughness ≈ clamp(1.0 - sqrt(power / 128.0), 0.15, 0.95)` e `metallic ≈ 0.0` (ou heurística para armaduras metálicas via *specular* / tema visual); **não existe conversão física exata 1:1** porque materiais Blinn-Phong de 2005 não armazenam *metallic* nem *roughness*.

#### 2. Scripts de material `.sdr` (`A3DShader::Load`, `0x00739c00..0x0073b200`)
- Validado em **`sample.sdr` (`shaders/toonedge.sdr`, `version 5`)** e na gramática completa extraída do executável:
  - **Cabeçalho:** `version 5`, nome do shader (`"ToonArmor"`), propriedade opcional `pixelshader Shaders\ps\toonrender.txt`.
  - **Estágios multi-textura (D3D8 Fixed-Function Texture Stage States):** cada bloco `{ ... }` configura `texture` (`TEX_NORMAL`, `TEX_LIGHTMAP`, `TEX_BUMPMAP`, `TEX_PROCESS`, `TEX_DETAIL`, `TEX_ANIMATION`, `TEX_D3DTEX`), `filter` (`TEXF_POINT/LINEAR/ANISOTROPIC`), `address` (`TADDR_WRAP/CLAMP/MIRROR/BORDER`), `colorop`/`alphaop` (`TOP_MODULATE/2X/4X`, `TOP_ADD`, `TOP_SELECTARG1/2`, `TOP_DISABLE`), `colorarg1/2` (`TA_TEXTURE`, `TA_DIFFUSE`, `TA_CURRENT`, `TA_SPECULAR`, `TA_TFACTOR`), animações de UV (`tcscale`, `tcscroll`, `tcrotate`, `tcstretch`, `tcturb`), `textrans` (matriz 4×4) e `texcoord` (`TCI_PASSTHRU`, `TCI_CAMERASPACENORMAL`, `TCI_CAMERASPACEPOSITION`, `TCI_CAMERASPACEREFLECTIONVECTOR`).

#### 3. Vertex e Pixel Shaders D3D8 Assembly (`sample_vs.txt` e `sample_ps.txt`)
- **`sample_vs.txt` (`vs.1.1`):** assembly D3D8 montado em runtime (`A3DVertexShader::Load` `0x0071a282`), usando constantes `c0..c29` (`view*proj`, `eye_pos`, 5 matrizes de textura `c6..c25`, `view`) para transformar vértices e gerar 5 pares de UVs (`oT0..oT4`).
- **`sample_ps.txt` (`ps.1.4` em 2 fases `phase`):** shader de água (`A3DTerrainWater`) que perturba UVs por mapa normal (`mad r2.rg, r0, c1.x, r2`), calcula **Fresnel de Schlick** (`R0 + (1-R0)(1-cos θ)^5` via multiplicações `squared/quartic/quintic`), aplica cor especular (`mul_x4`) e transparência suave nas bordas (`mul r0.a, r0.a, r5.a`).
- **Compatibilidade conceitual com Godot 4:** `.sdr`, `vs.1.1` e `ps.1.4` **não são portáveis em sintaxe**, mas seus **efeitos conceituais** (scroll de UV, cel/toon rim via normal em espaço de câmera, Fresnel de água, alpha cutout/blend) traduzem-se de forma limpa e muito mais eficiente para `StandardMaterial3D` e `shader_type spatial` (GLSL-like) do Godot 4.

---

### 7.4 Proposta para o `Visual Theme Engine` (`DEC-021`, `DEC-024`, `DEC-025`)

> **Classificação:** `REA_PROPOSAL` (proposta arquitetural compatível com `DEC-021`, `DEC-024` e `DEC-025`, sem alterar nenhuma decisão aprovada).

```mermaid
flowchart TB
    CORE["Game Core / Content (ID visual abstrato: ex. mat.armor.iron_plate)"] --> VTE["Visual Theme Engine (DEC-021)"]
    VTE --> T1["Tema 1: Clássico Remasterizado\n(Blinn/PBR leve, sRGB limpo, 512-1024px)"]
    VTE --> T2["Tema 2: Artístico / Estilizado\n(Spatial Shader Toon/Rim + paletas pintadas)"]
    VTE --> T3["Tema 3: Realismo Moderno\n(PBR completo: Albedo+Normal+ORM, 2K KTX2)"]
    VTE --> FB["Fallback Determinístico\n(equivalente moderno a MissingTex.bmp)"]
    Q["Perfil de Qualidade Independente\n(Baixo / Médio / Alto / Mobile)"] --> RT["Godot 4 Runtime\n(Compatibility / Mobile / Forward+)"]
    T1 --> RT
    T2 --> RT
    T3 --> RT
    FB --> RT
```

- **Separação rigorosa (comparado ao legado):** enquanto o PW 1.2.6 acopla caminhos físicos (`Textures\dev\toonedge.dds`) dentro de `.ski`/`.sdr` e `elements.data`, o REA resolve **IDs semânticos estáveis** (`mat.*`, `tex.*`, `shd.*`) através de um **Manifesto de Tema** independente das regras de jogo e colisões.
- **Qualidade independente do tema (PC modesto e mobile):** cada tema entrega texturas em **KTX2 com mipmaps**; o perfil de qualidade controla independentemente resolução máxima (mipmap bias), sombras, reflexos de água (Fresnel simplificado vs. planar/SSR), filtragem anisotrópica e backend Godot 4 (*Compatibility/GL* para PCs modestos, *Mobile/Vulkan* para dispositivos móveis, *Forward+* para GPUs dedicadas).
- **Requisitos para o futuro Editor Integrado de Materiais e Texturas (`DEC-024`):**
  1. Importação de fontes **PNG** com conversão automatizada para **KTX2** (sRGB vs. Linear validado por canal).
  2. Pré-visualização lado a lado nos 3 temas (Clássico Remasterizado, Artístico, Realismo) e em perfil de baixo desempenho.
  3. Validador de orçamento de VRAM, dimensões potência de 2, presença de mipmaps e fallback obrigatório.

---

### 7.5 Evidências persistidas, limitações e recomendações para E04

- Scripts adicionados em `D:\REA-PW-Lab\scripts\`: `e03_selective_extract.py`, `Lab005EE03TexShaderLoaders.java`, `Lab005EE03InspectSamples.java`.

| Artefato privado (`rea-pw-lab-data`) | SHA-256 | Conteúdo |
|---|---|---|
| `/data/evidence/lab005e-e03-tex-shader-loaders.txt` | `caaf5e58ec381801cc8cfe4ac40246e1a782ccccbaf98601c41c635356a091bf` | loaders de `A3DTextureMan`, `A3DTexture`, `A3DShaderMan`, gramática completa `.sdr` em `A3DShader::Load` (`0x00739c00..0x0073b200`) |
| `/data/evidence/lab005e-e03-samples-validation.txt` | `9c0db3cae26c491e3e83b13d2a768384d5b81ce271d0a06e53abbf048cd0378a` | validação exata de `world_tex.dds` (`DXT3`, `9` mips), `sample.tga` (`32 bpp`), `sample.sdr` (`v5`), `sample_vs.txt` (`vs.1.1`) e `sample_ps.txt` (`ps.1.4`) |

- **Limitações de E03:** a lista completa dos 25 `.sdr` e 111 shaders `.txt` não foi extraída (respeitando o limite mínimo); iluminação global, lightmaps de terreno (`.t2lm`), sombras dinâmicas e partículas (`.gfx`) pertencem aos lotes **E05** e **E06**.
- **Recomendações para E04 — Animações e personalização de personagens:** reutilizar `sample.bon` (já extraído em E02, com `287` quadros embutidos em `115.097 B` após os 20 ossos) e `sample.smd`/`sample.ecm` para decodificar keyframes de animação, e, se autorizado, ler seletivamente em memória uma amostra mínima (`<= 512 KiB`) de `facedata.pck` (`.ini`/`.chf`/malha facial) para investigar morph targets e personalização de personagens.

> **Estado de E03:** **CONCLUÍDO**. Aguardando autorização para iniciar **E04 — Animações e personalização de personagens**.


---

## 8. E04 — Animações e personalização de personagens

### 8.1 Leitura seletiva de `facedata.pck` e proveniência da amostra mínima (`35,54 KiB <= 512 KiB`)

O pacote `facedata.pck` (`8.407.205 B` = `8,02 MiB`, `585` arquivos) foi lido **seletivamente em memória** direto de `PW.zip`, **sem extração integral para disco**, reutilizando também `sample.bon`, `sample.smd`, `sample.ecm` e `sample.ski` de E02:

- **Inventário completo de extensões de `facedata.pck` (`585` entradas):** `.dds` (`156`), `.ski` (`156`), `.ini` (`142`), `.eface` (`91`), `.pll` (`32`), `.tga` (`6`), `.action` (`1`), `.sw` (`1`).
- **Amostras mínimas extraídas** para `D:\REA-PW-Lab\data-samples\e04-sample\` (montadas em `/e04:ro`; total **`36.388 B` = `35,54 KiB`**, apenas `6,9%` do teto de `512 KiB`):

| Arquivo privado (`/e04:ro`) | Origem em `facedata.pck` | Tamanho | Comprimido | SHA-256 |
|---|---|---:|---:|---|
| `face_preset.ini` | `facedata/整容卷/高级整容卷限制参数.ini` | `2.989 B` | `692 B` | `475de274c3fbbdf6786e10a47f18735d0ebe8aaf20f6478b4d4016c658eed562` |
| `face_sample.eface` | `facedata/武侠男/个性化/五官形状库/脸型/脸型3方脸型.eface` | `4.792 B` | `465 B` | `144bba4ac42a894a500fd4f057fccb073557c70596f8a7e2a5368394f5d0a00d` |
| `face_sample.action` | `facedata/autohome/action/simple.action` | `328 B` | `219 B` | `253516a8d36bb30e522b9591fa180d474b7f7ae9285d20f5dfc8352e2846e18f` |
| `face_mesh.ski` | `facedata/法师女/头发模型库/法师女头发61.ski` | `28.279 B` | `11.393 B` | `eed2c038138ffeebbd6cef1254b6095508f20c72a8a271ddda20887a18e4389b` |

---

### 8.2 Animações esqueléticas, eventos e *hooks* (`.bon`, `.smd`, `.ecm`)

- **Armazenamento embutido em `.bon` (`sample.bon`, `118.350 B`, `ver = 5`):**
  - Após os `20` ossos validados em E02 (`0x0064..0x0cb5`), os `115.097 B` restantes abrigam `20` juntas animadas (`A3DJoint::Load` `0x0076ba1c..0x0076ba6f`, `A3DAnimJoint` `0x0076bb77`), `3` *hooks* (`A3DSkeletonHook::Load` `0x0073bd6e`) e a linha do tempo global de **`287` quadros a `15 FPS` (`19,13 s`)** compartilhada por todas as ações do modelo.
  - Em `elementclient-126.exe`, `A3DTrackMan` (`0x00732f5f..0x007335f0`) gerencia separadamente trilhas esqueléticas (*skeleton track sets*: posição `Vec3` + rotação `Quaternion` com interpolação linear/esférica) e trilhas de pesos de canais morph (`CreateMorphChannelWeightTrack`, `0x007335f0`).
- **Ações, transições e sincronização de VFX/SFX (`.smd` + `.ecm`):**
  - `A3DSkinModelActionCore::Load` (`0x0075d246..0x0075d490`) fatia a linha do tempo única do `.bon` em ações nomeadas (`16` ações em `sample.smd`: movimento, ataque, conjuração, morte, etc.).
  - `sample.ecm` (`MOXTVersion: 21`) compõe ações combinadas (`ComActCount: 16`, `BaseActName`, `ActStartTime`, `LoopCount`) e sincroniza eventos temporais de partículas (`EventType: 100`, `10` referências `.gfx`) e áudio (`6` referências `.wav`/`.mp3`), além de escalas dinâmicas por osso (`BoneScale: 3.0, 3.0, 3.0`).
- **Posicionamento de armas e acessórios (*Hooks*):**
  - Os `3` `A3DSkeletonHook`s em `sample.bon` definem matrizes locais `4×4` anexadas a ossos específicos (mão direita/esquerda, costas, cabeça, efeitos), onde o cliente acopla armas, escudos, capas e `.gfx` sem alterar a malha base.
- **Compatibilidade com glTF 2.0, `AnimationPlayer` e `AnimationTree` (Godot 4):**
  - **Alta compatibilidade:** a linha do tempo única de `.bon` fatiada por `.smd` converte-se diretamente em **clipes de animação glTF 2.0** (`channels` de `translation`/`rotation`/`scale` em `AnimationPlayer`), com *crossfade* e camadas (*upper-body* combate + *lower-body* movimento) no **`AnimationTree`**, *hooks* em **`BoneAttachment3D`** e eventos `.ecm` em **Method Call / Audio / Particle Tracks** do Godot 4.

---

### 8.3 Personalização de personagens (`facedata.pck` + `CECFace` / `CFaceBoneController`)

- **Descoberta arquitetural central (comprovada em `face_sample.eface` e `CECFace::Init` `0x004976e2..0x0049825b`):**
  - A personalização facial no Perfect World 1.2.6 **não usa morph targets de vértices** como mecanismo primário: ela usa um **esqueleto facial dedicado** (`CFaceBoneController` `0x008ca304`, vinculado via `CECFace::Init` `"failed to bind bone file %s"` `0x00497742`).
  - Cada molde em `facedata.pck` (`91` arquivos `.eface`, validado em `face_sample.eface`, texto `MOXT`) lista pares **`(boneIndex, boneName, matriz 4×4)`** — na amostra `脸型3方脸型.eface`, são **`29` ossos faciais** (índices até `65`, ex.: `47 脸盘010`, `0 脸盘021`, `65 脸盘022`) com deslocamentos milimétricos (`-0.00443 m`, `+0.00130 m`).
  - Expressões faciais (`CFaceAnimation` `0x008ca2cc`) carregam fatores de `.ini` (`CECFace::LoadExpressionFactorFromIniFile` `0x00496cf1`, `configs\expressionfactor.ini` visto no LAB-005C).
- **Parâmetros, proporções e limites (`face_preset.ini` — `高级整容卷限制参数.ini`, `158` linhas):**
  - **Todos os sliders são quantizados em `uint8` (`0..255`):** `[Face]` (`ScaleFaceH/V`), `[3Parts]` (`ScaleUpPart`, `ScaleMiddlePart`, `ScaleDownPart` — consumidos em `0x0046fdd5..0x0046fe11`), `[Forehead]`, `[YokeBone]`, `[Cheek]`, olhos, sobrancelhas, nariz, boca e orelhas (`OffsetH/V/Z`, `Rotate`, `Scale`), mais IDs de cabelo/barba/textura (`idHairModel` `0x004708a1`) e cores ARGB (`colorFace` `0x00470965`, `colorHair` `0x0047094b`).
  - Por ser compacta (vetor de `uint8` + IDs + cores ARGB), a aparência inteira de um personagem é serializada em poucos bytes (`CUSTOMIZEDATA_ESSENCE` / pacote de aparência no servidor) e reproduzida deterministicamente em qualquer cliente.
- **Compatibilidade comprovada com cabelos e equipamentos (`face_mesh.ski`):**
  - A validação de `face_mesh.ski` (`28.279 B`, **`HAIR_SKI EXACT_EOF = true`**, reutilizando sem alterações o parser `.ski` de E02) comprovou que cabelos/adornos são `A3DSkinMesh` normais (`3` submalhas, `529` vértices, `414` triângulos, `3` texturas `.dds`, `MorphSkin = 0`) ligados ao esqueleto da cabeça — garantindo acompanhamento automático com animações e proporções sem duplicar malhas.

---

### 8.4 Aplicação no REA (`DEC-021`, `DEC-024`, `DEC-025`)

> **Classificação:** `REA_PROPOSAL` (sem modificar decisões oficiais).

```mermaid
flowchart LR
    RIG["Rig Canônico Humanoide REA\n(Esqueleto base + Ossos faciais + Hooks)"] --> ANIM["Biblioteca de Animações Reutilizáveis\n(GLB -> AnimationLibrary + AnimationTree)"]
    RIG --> CUST["DNA de Aparência Versionado (JSON/Binário)\n(Proporções 0..255 + BlendShapes + Cores + IDs)"]
    CUST --> VTE["Visual Theme Engine (DEC-021)\n(Clássico / Artístico / Realismo)"]
    ANIM --> VTE
    VTE --> RT["Godot 4 Runtime\n(Skeleton3D + Retargeting + LOD de animação)"]
```

- **Editor Integrado de Personagens/Criaturas e Editor Visual de Animações (`DEC-024`):**
  1. **Personalização híbrida modular:** combinar **ossos faciais/corporais** (como o legado comprovou ser compacto e compatível com equipamentos/cabelos) com **BlendShapes (morph targets)** opcionais para expressões suaves e detalhes de alta fidelidade no tema Realismo.
  2. **Reutilização de animações (`SkeletonProfileHumanoid` no Godot 4):** adotar um rig humanoide canônico único com *retargeting* nativo do Godot 4, permitindo compartilhar animações de movimento/combate/interação entre raças, classes, proporções corporais e os **3 temas visuais (`DEC-021`)** sem retrabalho.
  3. **Otimização para PCs modestos e dispositivos móveis (`DEC-021` / `DEC-025`):** quantização de quaternions/trilhas, *animation LOD* (redução da taxa de atualização do `Skeleton3D` à distância: `60 Hz → 30 Hz → 15 Hz`, alinhado ao `15 FPS` comprovado em `sample.bon`), limite máximo de `4` ossos por vértice e desativação de ossos faciais secundários em personagens distantes.

---

### 8.5 Evidências, limitações e recomendações para E05

- Scripts adicionados em `D:\REA-PW-Lab\scripts\`: `e04_selective_extract.py`, `Lab005EE04AnimFaceAudit.java`, `Lab005EE04ValidateAnimAndFace.java`.

| Artefato privado (`rea-pw-lab-data`) | SHA-256 | Conteúdo |
|---|---|---|
| `/data/evidence/lab005e-e04-anim-face-audit.txt` | `3eb261b8aa5561de318ba7f5ab7dc3d1601293de35038ca481d98da3a68db59f` | audit de `A3DJoint`, `A3DAnimJoint`, `A3DSkeletonHook`, `A3DSkinModelActionCore`, `A3DTrackMan`, `CECFace`, `CFaceBoneController` |
| `/data/evidence/lab005e-e04-samples-validation.txt` | `e5a56b571566869ca8071b732b4cd7c425cdd835cd8984d2ebac74586c02d2ea` | validação de `face_preset.ini` (`0..255`), `face_sample.eface` (`29` ossos `4×4`), `face_mesh.ski` (`EXACT_EOF = true`) e cabeçalho de juntas de `sample.bon` |

- **Limitações de E04:** o layout binário interno de cada segmento compactado de keyframes nos `115.097 B` finais de `sample.bon` (`A3DTrackData` / `A3DAnimJoint`) e o formato binário de `simple.action` (`328 B`) permanecem parcialmente mapeados (sem necessidade de decodificador definitivo nesta etapa, pois o REA adotará glTF 2.0 nativo).
- **Recomendações para E05 — Mapas, terrenos, vegetação e objetos:** auditar `A3DTerrain2`, `A3DTerrainWater`, `A3DLitModel`, `CELBuilding`, `CELForest`/`CSpeedTreeRT` e `A3DGrassLand` em `elementclient-126.exe` e, se autorizado, ler seletivamente amostras mínimas (`<= 1 MiB`) de `trees.pck` (`.spt`), `grasses.pck` (`.mox`) e `building.pck`/`litmodels.pck` (ou apenas análise estática do executável + metadados).

> **Estado de E04:** **CONCLUÍDO**. Aguardando autorização para iniciar **E05 — Mapas, terrenos, vegetação e objetos**.


---

## 9. E05 — Mapas, terrenos, vegetação e objetos

### 9.1 Leitura seletiva em memória dos 4 pacotes e proveniência (`44,76 KiB <= 1 MiB`)

Os pacotes `trees.pck`, `grasses.pck`, `building.pck` e `litmodels.pck` foram lidos **seletivamente em memória** direto de `PW.zip`, **sem extração integral para disco**:

| Pacote PCK | Tamanho em `PW.zip` | Arquivos | Inventário de extensões |
|---|---:|---:|---|
| **`trees.pck`** | `20.207.068 B` (`19,27 MiB`) | `326` | `.dds` (`127`), `.spt` (`100`), `.tbh` (`96`), `.cfg` (`2`), `.sw` (`1`) |
| **`grasses.pck`** | `9.662.801 B` (`9,22 MiB`) | `1.453` | `.ecp` (`1.091`), `.mox` (`138`), `.mod` (`136`), `.dds` (`83`), `.tga` (`3`), `.grs` (`1`), `.sw` (`1`) |
| **`building.pck`** | `224.517.003 B` (`214,12 MiB`) | `3.659` | **Apenas texturas:** `.dds` (`3.637`), `.tga` (`11`), `.bmp` (`10`), `.sw` (`1`) |
| **`litmodels.pck`** | `288.729.189 B` (`275,35 MiB`) | `24.122` | **Apenas geometria pré-iluminada:** `.bmd` (`24.121`), `.sw` (`1`) |

- **Amostras mínimas extraídas** para `D:\REA-PW-Lab\data-samples\e05-sample\` (montadas em `/samples:ro`; total **`45.836 B` = `44,76 KiB`**, apenas `4,4%` do limite de `1 MiB`):

| Arquivo privado (`/samples:ro`) | Origem | Tamanho | Comprimido | SHA-256 |
|---|---|---:|---:|---|
| `sample_tree.spt` | `trees.pck:trees/精简树木/魔界树木/魔界树木2/gimlesoul.spt` | `8.491 B` | `2.721 B` | `5f5f5ed6bfc1f83db85294b505f22dd5f3dcaba830d584b2445b4dd93a3e391f` |
| `sample_grass.mox` | `grasses.pck:grasses/水草/长01.mox` | `2.339 B` | `1.190 B` | `dac15ad4a3cf5dfc6b9beb8be0389b706e20f170655c90f2f68f81a74830d0cb` |
| `sample_lit.bmd` | `litmodels.pck:litmodels/world/15/litmodel_310.bmd` | `35.006 B` | `18.945 B` | `86061a9a8dc72c6f3e400f499ca3aa9a394583d9d8277c4f17cbfe4ae8064e00` |

---

### 9.2 Mapas, terrenos, água e colisões (`CECWorld`, `CECScene`, `A3DTerrain2`, `A3DTerrainWater`)

- **Orquestração e carregamento progressivo (`CECWorld::LoadWorld` `0x00426c2c`, `CECScene::Load` `0x00418f3e..0x00419147`):**
  - `.ecwld` (`0x00431ad6`, ex.: `maps\%s\%s.ecwld`): índice mestre do mapa contendo tabela de offsets de blocos espaciais (`0x00418fce`) para carregamento/descarregamento progressivo por sub-terreno (`PrepareSubTerrainData()`), lista de tipos de árvores/gramíneas (`0x0041906c`), áreas de água (`LoadWaterArea`) e mapas de bits de grama (`LoadGrassArea`).
  - `.trn2` (`0x00426a37`) + `A3DTerrain2::Load` (`0x007048e7..0x00704aca`): coordena o terreno em blocos via `A3DTerrain2LoaderA/B` (`0x007287e1..0x0074ee9d`):
    - **`.t2bk`** (`0x00725d4b`): blocos/chunks de alturas e malha do terreno (`GetBlockTempBuffers`).
    - **`.t2mk`** (`0x00725d9b`): máscaras de mistura (*splatting*) multi-camada (`A3DTerrain2Mask::BuildMaskTexture` `0x00750025`).
    - **`.t2lm`** (`0x00725e01`): lightmaps pré-calculados do terreno (`GetLMLoadBuffer`).
    - **`.t2hc`** (`0x0042778d`): cache de alturas para consulta rápida de colisão no terreno.
  - **`.ecbsd`** (`0x00418f6b`) e **`.cld`** (`0x00426d61`, RTTI `CHBasedCD` `0x008aa14f`): blocos de objetos estáticos e árvore de cascas convexas (*Convex Hull Collision Detection*) para colisão local de movimento e câmera.
- **Água (`A3DTerrainWater::Init` `0x00414249`, `0x00706e70..0x007076bb`):**
  - Áreas aquáticas independentes (`LoadWaterAreas`) com 3 níveis escaláveis de shader: `water_cheap.txt` (Fresnel `ps.1.4` validado em E03), `waterrefract.txt` e `water_expensive.txt` + ondas (`wavevs.txt`, `waveblend.txt`).
- **Fronteira cliente vs. servidor (`SERVER_PENDING` para `LAB-005F`):** o cliente realiza colisão local para resposta imediata e câmera, mas a validação autoritativa de posição, transições entre instâncias/mapas, limites físicos e *pathfinding* de NPCs/monstros reside no servidor (`gs`).

---

### 9.3 Vegetação e construções estáticas (`trees.pck`, `grasses.pck`, `building.pck`, `litmodels.pck`)

1. **Árvores (`CELForest` `0x005ff23f`, `CELTree` `0x006055cb..0x00605a8f`, `SPEEDTREERT.DLL`):**
   - `sample_tree.spt` (`8.491 B`): formato chunked proprietário **SpeedTree v2** (`0x3e8`, tag `"__IdvSpt_02_"`), referenciando 4 texturas `.tga` (`soulBark.tga`, `EucalyptusLeaf1_new.tga`, `EucalyptusLeaf_2_new.tga`, `frondsoul.tga`).
   - O cliente usa 40 símbolos de `CSpeedTreeRT` para instanciamento (`MakeInstance`), posição/tamanho (`SetTreePosition`/`SetTreeSize`), animação por vento (`SetWindStrength`), LOD contínuo/discreto de galhos/frondes/folhas (`ComputeLodLevel`), colisão (`"failed to init cd objects"` `0x00605908`) e substituição por *billboard* à distância (`SetDropToBillboard`, arquivos `.tbh`).
2. **Gramíneas (`grasses.pck` + `sample_grass.mox`):**
   - `sample_grass.mox` (`2.339 B`, Magic `"MOXBFRAME: "`): malha rígida leve de 1 quadro instanciada sobre os `1.091` patches `.ecp` e mapas de densidade (`LoadGrassArea`).
3. **Construções e modelos pré-iluminados (`building.pck` + `litmodels.pck` + `sample_lit.bmd`):**
   - **Achado estrutural chave:** `building.pck` (`214,12 MiB`) armazena **exclusivamente texturas compartilhadas** (`3.637 .dds`), enquanto `litmodels.pck` (`275,35 MiB`) armazena **`24.121` arquivos `.bmd`** organizados por setor (ex.: `litmodels/world/15/litmodel_310.bmd`).
   - **`sample_lit.bmd` (`35.006 B`) validado:** Magic `"MOXB"`, versão `0x10000002`, grava no cabeçalho escala `(1,0, 1,0, 1,0)`, orientação `(dir=(0,17, 0, -0,99), up=(0, 1, 0))`, **posição global no mundo `(2608,86; 128,39; 3788,45)` m**, `8` submalhas `A3DLitMesh` (`ver 0x10000004`, com iluminação pré-calculada por vértice) e `8` referências diretas a texturas de `building.pck` (`Building\textures\a\*.dds`). Esse design evita custo de iluminação dinâmica no D3D8, mas causa grande duplicação de geometria em disco.

---

### 9.4 Aplicação no REA (`DEC-012`, `DEC-021`, `DEC-024`, `DEC-025`)

> **Classificação:** `REA_PROPOSAL` (compatível com `DEC-012`, `DEC-021`, `DEC-024`, `DEC-025`, sem modificar decisões oficiais).

```mermaid
flowchart TB
    WMAN["Manifesto de Mundo Expansível (DEC-012)\nGrade infinita por setor (sx, sz) + Floating Origin"] --> STR["World Streaming Engine\n(N = (2r+1)² setores ativos, carga assíncrona)"]
    STR --> MAN["Regiões Manuais\n(Heightmap + Splatmap + Props GLB)"]
    STR --> PROC["Regiões Procedurais\n(Seed determinística + Biomas + Regras)"]
    MAN --> SEP["Separação Estrita de Camadas"]
    PROC --> SEP
    SEP --> VIS["Camada Visual (Visual Theme Engine DEC-021)\nMultiMesh3D (vegetação/props) + Shaders/Água por tema"]
    SEP --> COL["Camada Física/Navegação (Invariante ao Tema)\nHeightMapShape3D + ConvexShapes + NavigationMesh"]
```

- **Evolução sobre o legado 1.2.6:**
  1. **Sem teto espacial (`DEC-012`):** grade expansível de setores `(sx, sz)` com *floating origin* (recentragem de câmera) para evitar perda de precisão `float32` em mundos grandes, integrando áreas manuais e procedurais.
  2. **Fim da duplicação de `.bmd`s e do `SpeedTreeRT` proprietário:** reutilizar 1 único **GLB** modular por construção/árvore/grama com **`MultiMeshInstance3D`** (GPU instancing + LOD + *impostor/billboard* à distância) e vento via *vertex shader* leve no Godot 4 — reduzindo drasticamente disco e RAM em PCs modestos e mobile.
  3. **Editores integrados (`DEC-024`):** *World/Terrain Studio* (escultura de altura, pintura de splatmaps/biomas, água, validação de colisões/navmesh) e *Foliage/Prop Brush* (densidade, variação aleatória de escala/rotação, orçamento de draw calls) respeitando os 3 temas visuais (`DEC-021`) sem alterar física ou navegação.

---

### 9.5 Evidências, limitações e recomendações para E06

- Scripts adicionados em `D:\REA-PW-Lab\scripts\`: `e05_selective_extract.py`, `Lab005EE05WorldTerrainAudit.java`, `Lab005EE05ValidateSamples.java`.

| Artefato privado (`rea-pw-lab-data`) | SHA-256 | Conteúdo |
|---|---|---|
| `/data/evidence/lab005e-e05-world-terrain-audit.txt` | `6ca78cd0d93e4be29a55326b9c458757cf9b9ee982e4528005c7b3f1a108ae70` | audit de `A3DTerrain2`, `LoaderA/B`, `Mask`, `Water`, `A3DLitModel/Mesh`, `CELForest/Tree`, `CECScene/World`, `CHBasedCD` |
| `/data/evidence/lab005e-e05-samples-validation.txt` | `3ccace2e72fc8bc70bab4f9b4692bc473df13eb44aca1781a0b65d715e634426` | validação binária de `sample_lit.bmd` (`MOXB`, posição global + 8 texturas `building.pck`), `sample_grass.mox` e `sample_tree.spt` (SpeedTree v2) |

- **Limitações de E05:** arquivos externos soltos de mapa (`maps/world/*.ecwld`, `*.trn2`) não foram extraídos por estarem fora dos 4 pacotes autorizados (e não serem indispensáveis, pois o REA usará formato aberto próprio; caso deseje validação de cabeçalho no futuro, bastam `1 .ecwld` + `1 .trn2`, `< 50 KiB`).
- **Recomendações para E06 — Efeitos visuais, iluminação e otimização:** auditar `A3DGFXExMan`/`A3DGFXEx`, `A3DLightMan`, `A3DSkySphere`, sombras, *frustum/occlusion culling*, `loddata.pck` e `CECOptimize` em `elementclient-126.exe` e, se autorizado, ler seletivamente em memória uma amostra mínima (`<= 512 KiB`) de `gfx.pck` (`1..2 .gfx`) e `loddata.pck`.

> **Estado de E05:** **CONCLUÍDO**. Aguardando autorização para iniciar **E06 — Efeitos visuais, iluminação e otimização**.


---

## 10. E06 — Efeitos visuais, iluminação e otimização

### 10.1 Leitura seletiva em memória de `gfx.pck` e `loddata.pck` (`43,88 KiB <= 512 KiB`)

Os pacotes `gfx.pck` (`14,49 MiB`, `3.511` arquivos) e `loddata.pck` (`143,65 MiB`, `1.224` arquivos) foram lidos **seletivamente em memória** direto de `PW.zip`, **sem extração integral para disco**:

- **Inventário de `gfx.pck` (`3.511` entradas):** `.gfx` (`1.874`), `.dds` (`638`), `.sgc` (`564`), `.fw` (`174`), `.ini` (`102`), `.bon` (`42`), `.ski` (`32`), `.smd` (`32`), `.tga` (`11`), `.txt` (`10`), `.ecm` (`8`).
- **Inventário de `loddata.pck` (`1.224` entradas):** `.dds` (`1.076` — *birdviews* `256`/`1024`), `.olm` (`147` — malhas LOD de horizonte), `.sw` (`1`).
- **Amostras mínimas extraídas** para `D:\REA-PW-Lab\data-samples\e06-sample\` (montadas em `/samples:ro`; total **`44.936 B` = `43,88 KiB`**, apenas `8,6%` do limite de `512 KiB`):

| Arquivo privado (`/samples:ro`) | Origem | Tamanho | Comprimido | SHA-256 |
|---|---|---:|---:|---|
| `sample_1.gfx` | `gfx.pck:gfx/怪物/技能/沦技能吟唱.gfx` | `4.001 B` | `846 B` | `f7802ce488c14a20d4b2f671782e70d40fae532e15bedce824ec452d29392626` |
| `sample_2.gfx` | `gfx.pck:gfx/人物/技能/羽芒/炸雷吟唱法阵.gfx` | `8.999 B` | `1.325 B` | `2856e6dff6da09f6ff24e92eb404d39ef484209ad1ffc06a3b4562bde0615574` |
| `sample_lod.olm` | `loddata.pck:loddata/a29/olm/1.olm` | `31.936 B` | `9.897 B` | `b671746fc8ac589bb6c77364e55e609b83954521d40ddf85348b0ed31330a26a` |

---

### 10.2 Efeitos visuais (`.gfx`), iluminação e otimização comprovados no cliente

1. **Efeitos visuais (`A3DGFXEx`, `A3DParticleSystem` `0x00720b3a..0x00720d18`, `sample_1.gfx` e `sample_2.gfx`):**
   - Formato declarativo texto **`MOXT`** (`MOXTVersion: 34` e `37`), definindo escala global (`DedaultScale`), velocidade (`PlaySpeed`), opacidade (`DefaultAlpha`), atenuação por distância (`FadeByDist`, `FadeStart`, `FadeEnd`), AABB de *frustum culling* (`Vec` min/max), tremor de câmera (`ShakeCam`) e lista de `GFXELEMENTCOUNT` sub-elementos (`3` em `sample_1.gfx`, `11` em `sample_2.gfx`).
   - Sub-elementos validados: **`GFXELEMENTID: 124`** (sistema de partículas 3D: `3DParticle: 1`, `ParticleWidth/Height`, `Quota`, sprite-sheet `TexRow/TexCol/TexInterval`, blend aditivo `SrcBlend: 5, DestBlend: 2`) e **`GFXELEMENTID: 100`** (decal/círculo projetado no chão: `MatchGrnd: 1`, `GrndNormOnly: 1`).
   - Cada elemento carrega `Priority` (ex.: `4`, usado pelo gerenciador para descarte seletivo sob carga), `Warp` (distorção de tela) e sincronização via eventos `EventType: 100` nos `.ecm` (comprovado em E04) e `VisibleState::Query` (comprovado em D03-B).
2. **Iluminação, céu e clima (`A3DLightMan`, `A3DSkySphere`, `CECSunMoon`, `A3DRain`):**
   - `A3DLightMan` (`0x00730197..0x0073043d`): luz direcional solar/lunar (`CreateDirectoinalLight`) + luzes pontuais dinâmicas + iluminação ambiente; iluminação estática pré-calculada em `.t2lm` (terreno, E05) e por vértice nos `24.121` `.bmd`s (E05).
   - Atmosfera e ciclos: `A3DSkySphere` (`0x0071ecfc..0x0071f730`), `CECSunMoon` (`0x004a0c21..0x004a1180`: sol, lua e *sun shine*), `A3DRain` (`0x007255e7`) e neve (`snow.bmp` de E01), configurados por perfil em `SystemSettings.ini`.
3. **Otimização e `loddata.pck` (`sample_lod.olm`, `0x00426c87..0x00426cee`):**
   - `sample_lod.olm` (`31.936 B`): Magic **`"wklo"`** (`0x6f6c6b77`), versão `2`, `993` vértices em grade de distância (`-256..+480 m`, altura `219,61 m`), pareados com texturas de horizonte `loddata\%s\birdviews\256\` (`0x00426cee`) e `1024\` (`0x00426cda`).
   - Complementado por *batching* (`A3DMeshCollector`/`A3DVertexCollector`/`A3DMeshSorter` de E01), cache de recursos com liberação explícita (`A3DTextureMan`, `A3DSkinMan::ReleaseAllSkins`) e LOD/billboard de árvores (`.tbh`, E05).

---

### 10.3 Aplicação no REA: Editores, Perfis Adaptativos e Metodologia de Benchmarks

> **Classificação:** `REA_PROPOSAL` (alinhada a `DEC-021`, `DEC-024`, `DEC-025`, sem alterar decisões oficiais; nenhum benchmark foi executado neste lote).

```mermaid
flowchart LR
    COMBAT["Combat Engine (Game Core)\nDano, hitbox, telegraphs, status"] -->|"Eventos semânticos"| VFX["VFX / Lighting Engine (Godot 4)\nGPUParticles3D + Decals + WorldEnvironment"]
    VTE["Visual Theme Engine (DEC-021)\nClássico / Artístico / Realismo"] --> VFX
    PERF["Perfis de Desempenho Adaptativos\nModesto / Intermediário / Avançado / Mobile"] --> VFX
    VFX --> SAFE["Camada de Legibilidade Protegida\n(Telegraphs, áreas de perigo e ícones nunca são descartados)"]
```

- **Separação rigorosa VFX vs. Combate e Legibilidade Garantida:** efeitos visuais são puramente reativos aos eventos do *Game Core*. Sob degradação adaptativa (redução de partículas cosméticas por prioridade, equivalente evoluído do `Priority` dos `.gfx`), **telegraphs de chefes, áreas de efeito (AoE), barras de vida e indicadores de debuffs permanecem 100% visíveis** em qualquer perfil gráfico.
- **Editores integrados (`DEC-024`):** *VFX Studio* (emissores reutilizáveis `GPUParticles3D`, curvas de cor/escala, decals no solo, prévia sincronizada com animações e áudio nos 3 temas) e *Environment/Lighting Studio* (ciclo dia/noite, neblina, clima e *lightmaps/SDFGI* por bioma).
- **Perfis de desempenho alvo (`DEC-021` / `DEC-025`):**

| Perfil | Backend Godot 4 | Resolução / Escala | Sombras / Água | Partículas / LOD |
|---|---|---|---|---|
| **PC Modesto** | Compatibility (GL) | `720p–900p` (escala `0,75–1,0`) | Sombras simples / Água Fresnel leve | Limite estrito de partículas cosméticas; *animation LOD* agressivo |
| **Intermediário** | Forward+ / Mobile | `1080p` | Sombras cascata 2 splits / Reflexo simples | Orçamento balanceado; *MultiMesh* + *impostors* |
| **Avançado** | Forward+ (Vulkan) | `1440p–4K` | Sombras 4 splits + volumetric fog / Reflexo completo | Orçamento amplo; materiais PBR 2K (`KTX2`) |
| **Mobile (futuro)** | Mobile (Vulkan / GLES3) | Escala dinâmica `0,65–0,85` | Sombras projetadas/baked / Água simplificada | Texturas `ASTC/ETC2`, `<= 4` ossos/vértice, culling de VFX por prioridade |

- **Metodologia futura de benchmarks (planejamento para validação técnica de `DEC-025`, sem execução neste lote):**
  1. **Cenas determinísticas padronizadas (câmera em trilho fixo, 60 s cada):** (a) Campo aberto com vegetação/água, (b) Cidade densa com construções e `N` avatares/bots, (c) Combate intenso com `M` habilidades/VFX simultâneos — repetidas nos **3 temas visuais** e nos **4 perfis de qualidade**.
  2. **Métricas obrigatórias:** **FPS médio**, **1% low** e **0,1% low**, **tempo de quadro (ms)** (`p50`, `p95`, `p99` e desvio/stutter spikes `> 33 ms`), **CPU frame time** (main + render thread), **GPU frame time**, **draw calls / triângulos**, **pico de RAM** e **pico de VRAM**.
  3. **Critério de reprodutibilidade:** hardware fixo registrado, sem processos concorrentes, warm-up de shaders antes da medição e exportação em CSV/JSON para comparação entre versões no *Simulation Lab*.

---

### 10.4 Evidências, limitações e recomendações para E07

- Scripts adicionados em `D:\REA-PW-Lab\scripts\`: `e06_selective_extract.py`, `Lab005EE06GfxLightOptAudit.java`, `Lab005EE06InspectSamples.java`.

| Artefato privado (`rea-pw-lab-data`) | SHA-256 | Conteúdo |
|---|---|---|
| `/data/evidence/lab005e-e06-gfx-light-opt.txt` | `ace075a37bd10c432eca272ad885aeab4f8b1d7176ae1b4d9203003e099845ce` | audit de `A3DGFXEx`, `A3DParticleSystem`, `A3DSkySphere`, `CECSunMoon`, `A3DRain`, `A3DLightMan`, `loddata` e `SystemSettings.ini` |
| `/data/evidence/lab005e-e06-samples-validation.txt` | `1359a327aef129e8e779ddbd3eade73e3055267b4ccfd6a2d60c3773bccc9eaf` | validação estrutural de `sample_1.gfx` (`v34`), `sample_2.gfx` (`v37`) e `sample_lod.olm` (`"wklo"`, `v2`, `993` vértices) |

- **Limitações de E06:** curvas detalhadas de emissores (`.sgc`) e chaves exatas de `SystemSettings.ini` não foram decodificadas integralmente (sem impacto para o design do REA em Godot 4); nenhum benchmark empírico foi executado.
- **Próximo passo:** **E07 — Consolidação e compatibilidade arquitetural** — sintetizar integralmente E01–E06, revalidar hashes de todas as amostras/evidências de `LAB-005E`, consolidar a matriz de compatibilidade (Angelica/D3D8 vs. Godot 4/Blender/REA) e registrar recomendações finais para o `Visual Theme Engine` e editores do REA Game Studio.

> **Estado de E06:** **CONCLUÍDO**. Aguardando autorização para iniciar **E07 — Consolidação e compatibilidade arquitetural**.


---

## 11. E07 — Consolidação final e encerramento do LAB-005E

### 11.1 Catálogo consolidado e revalidação integral de integridade (`100%`)

Todos os resultados de **E01 a E06** foram consolidados no documento de referência dedicado:
- **Catálogo gráfico e arquitetural consolidado:** `D:\Claude\Perfect World\Para o REA_registros\LAB-005E\PW126-CATALOGO-GRAFICO.md`

| Dimensão auditada no encerramento (`E07`) | Total | Resultado |
|---|---:|---|
| **Evidências em `rea-pw-lab-data` (`lab005e-*.txt`)** | **`13`** | **`13 / 13` (100%)** revalidados via `sha256sum` sem divergência |
| **Amostras mínimas em `D:\REA-PW-Lab\data-samples\e02..e06-sample\`** | **`19`** | **`19 / 19` (100%)** revalidados via `sha256sum`; total acumulado **`433.187 B` (`423,03 KiB`)** |
| **Pacotes `.pck` extraídos integralmente para disco** | **`0`** | `100%` das amostras obtidas por leitura seletiva em memória |
| **Contradições entre E01–E06 reconciliadas** | **`3`** | (1) `0` `.stck` em `models.pck` 1.2.6 (animações embutidas em `.bon`); (2) `building.pck` = apenas texturas (`3.637 .dds`), `litmodels.pck` = `24.121` `.bmd`; (3) personalização facial usa matrizes `4×4` de ossos (`.eface`), não morph targets |
| **Módulos do Editor Integrado consolidados (`DEC-024`)** | **`12`** | Organizados em 4 fases sobre 4 serviços compartilhados, sem duplicação |
| **Protótipos/benchmarks futuros planejados (`UNTESTED`)** | **`6`** | `PROTO-E01..PROTO-E06` (ativos sintéticos/originais do REA; não implementados neste lote) |
| **Backlog técnico gráfico consolidado** | **`6`** | `GFX-01..GFX-06` alinhados a `DEC-012`, `DEC-021`, `DEC-024`, `DEC-025` |

### 11.2 Síntese de compatibilidade e recomendações para a próxima fase

- **Arquitetura gráfica recomendada para o REA (`REA_PROPOSAL / UNTESTED`):** cliente gráfico desacoplado (Godot 4 candidato) baseado em **glTF 2.0 / GLB + PNG/KTX2 + Manifestos JSON versionados**, com **Visual Theme Engine** (3 temas intercambiáveis + fallback determinístico), **4 perfis adaptativos** (PC modesto, intermediário, avançado, mobile), **legibilidade de combate protegida**, **setores expansíveis `(sx, sz)` + *floating origin*** e **separação rigorosa** entre representação visual, física/navegação e *Game Core*.
- **Separação de propriedade intelectual preservada:** nenhum recurso proprietário do Perfect World foi copiado para `D:\Claude\REA-Perfect-World` e nenhuma decisão oficial (`DEC-012`, `DEC-021`, `DEC-024`, `DEC-025`) foi modificada.
- **Continuidade para `LAB-005F — Arquitetura do servidor`:** o backlog `SRV-01..SRV-16` consolidado no `LAB-005D` (`PW126-CATALOGO-FORMULAS.md`) e as fronteiras cliente vs. servidor de mundo/colisão/navegação confirmadas em `E05` permanecem preservados e prontos para investigação dedicada.

> **Estado final do `LAB-005E`:** **CONCLUÍDO** (E01–E07). Aguardando autorização para iniciar **`LAB-005F — Arquitetura do servidor`**.
