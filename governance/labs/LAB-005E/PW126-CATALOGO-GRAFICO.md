# Catálogo Gráfico Consolidado e Arquitetura Visual — `LAB-005E` (E01–E07)

**Data de consolidação:** 2026-12-06  
**Escopo:** Síntese integral dos lotes **E01 a E06** (Angelica Engine / Direct3D 8 do cliente 1.2.6) e proposta de arquitetura gráfica, editores, metodologia de conversão e plano de protótipos/benchmarks para o **REA-Perfect-World**.  
**Separação documental:** Documento privado de referência do laboratório, mantido fora do repositório oficial `D:\Claude\REA-Perfect-World`. Nenhum ativo proprietário foi copiado para o repositório oficial e nenhuma decisão aprovada foi alterada.

---

## 1. Consolidação de formatos, estruturas binárias e carregadores (PW 1.2.6)

### 1.1 Inventário consolidado de formatos gráficos (`PROVEN` em `elementclient-126.exe` e `19` amostras)

| Formato | Pacote PCK (vol. / arq.) | Assinatura / Versão | Carregador comprovado | Estrutura validada / Confiança |
|---|---|---|---|---|
| **`.pck`** | 16 pacotes (`0x008aea34`) | `0x00020002` (`0xFDFDFEEE` / `0xF00DBEEF`) | `AFilePackMan::OpenFilePackage` (`0x006fa330`), `AFilePackage::Open` (`0x006f9130`) | VFS zlib + XOR (`0xA8937462` / `0xF1A43653`), fallback `"sepfile"` (`HIGH`). |
| **`.ecm`** | `models.pck` (`2.742`) | Texto GBK `MOXTVersion: 21` | `CECModel` (`0x008ab4a5`) | Aponta `.smd`, `BoneScale`, ações combinadas (`16`), eventos `.gfx`/`wav` (`HIGH`). |
| **`.smd`** | `models.pck` (`1.761`) | `"MOXBDMSA"` (`0x41534d44`), `ver=5` | `A3DSkinModel::Load` (`0x0071ad00`) | Cabeçalho `88 B`, `.bon`, `.phy`, ações nomeadas, skins/hangers (`HIGH`). |
| **`.ski`** | `models.pck` (`7.546`), `facedata.pck` (`156`) | `"MOXBIKSA"`, `ver=8` | `A3DSkin::Load` (`0x00737b30`), `A3DSkinMesh`/`Rigid`/`Morph` | **Validado até `EXACT_EOF` em 2 amostras**: cabeçalho `108 B`, texturas, material `80 B`, vértices `48 B` (skin, 4 ossos, sem tangentes) / `32 B` (rígido), índices `uint16` (`HIGH`). |
| **`.bon`** | `models.pck` (`1.788`) | `"MOXBEKSA"`, `ver=5` | `A3DSkeleton::Load` (`0x0073c850`), `A3DJoint` (`0x0076ba1c`), `A3DSkeletonHook` (`0x0073bd6e`) | Cabeçalho `100 B`, `20` ossos validados (`2×` matrizes `4×4` + hierarquia), juntas, *hooks* e `287` quadros @ `15 FPS` embutidos (`HIGH`; segmentos de keyframes `PARTIAL`). |
| **`.stck`** | `models.pck` (**`0` arquivos em 1.2.6**) | — | `0x0075d3e1`, `A3DTrackMan` (`0x00732f5f`) | Suportado no binário, não utilizado em `models.pck` 1.2.6 (`HIGH`). |
| **`.dds` / `.tga` / `.bmp`** | `textures.pck` (`943`), `building.pck` (`3.659`), `models.pck` (`4.372`) | `"DDS "` (`DXT3`, `9` mips) / TGA v2 (`32 bpp` BGRA) | `A3DTextureMan` (`0x00740900`), `A3DTexture::LoadFromFile` (`0x00713e50`) | **Validado até tamanho exato**: `world_tex.dds` (`87.536 B`), `sample.tga` (`65.580 B`); espaço gamma legado D3D8; fallback `MissingTex.bmp` (`HIGH`). |
| **`.sdr` + VS/PS** | `shaders.pck` (`25 .sdr`, `111 .txt`) | `version 5` / `vs.1.1` / `ps.1.4` | `A3DShader::Load` (`0x00739c00`), `A3DVertexShader` (`0x0071a282`), `A3DPixelShader` (`0x00713ba2`) | Gramática multi-estágio D3D8 completa + assembly `vs.1.1`/`ps.1.4` (Fresnel de Schlick em água) (`HIGH`). |
| **`.eface` / `.ini`** | `facedata.pck` (`91 .eface`, `142 .ini`) | Texto `MOXT` / INI `Version=1` | `CECFace::Init` (`0x004976e2`), `CFaceBoneController` | Personalização facial por matrizes `4×4` de ossos (`29` ossos na amostra) + sliders `uint8` (`0..255`) (`HIGH`). |
| **`.ecwld`, `.trn2`, `.t2*`, `.ecbsd`, `.cld`** | `maps/` (soltos fora dos 4 PCKs de E05) | — | `CECWorld::LoadWorld` (`0x00426c2c`), `A3DTerrain2::Load` (`0x00704a01`), `CHBasedCD` | Streaming por blocos (`.t2bk`), splatting (`.t2mk`), lightmaps (`.t2lm`), alturas (`.t2hc`), água em 3 tiers e colisões convexas (`.cld`) (`HIGH` no binário; cabeçalhos em disco `PENDING`). |
| **`.spt` / `.mox` / `.bmd`** | `trees.pck` (`100 .spt`), `grasses.pck` (`138 .mox`), `litmodels.pck` (`24.121 .bmd`) | `"__IdvSpt_02_"` / `"MOXBFRAME: "` / `"MOXB"` `0x10000002` | `CSpeedTreeRT` (`40` imports), `A3DLitModel::Load` (`0x007452d7`) | SpeedTree v2 (árvores + `.tbh` billboard), grama rígida `.mox` + `.ecp`, edificações pré-iluminadas `.bmd` com posição global e texturas em `building.pck` (`HIGH`). |
| **`.gfx` / `.olm`** | `gfx.pck` (`1.874 .gfx`), `loddata.pck` (`147 .olm`, `1.076 .dds`) | Texto `MOXT` (`v34`/`v37`) / `"wklo"` (`v2`) | `A3DGFXEx`, `A3DParticleSystem` (`0x00720b3a`), `0x00426c87..0x00426cee` | Partículas 3D (`ID 124`), decals (`ID 100`), `Priority`, `FadeByDist`, `Warp`; malhas LOD horizonte `.olm` (`993` vértices) + `birdviews/256` e `1024` (`HIGH`). |

### 1.2 Contradições identificadas e reconciliadas entre E01–E06
1. **`.stck` em `models.pck`:** previsto em E01 pelo carregador `0x0075d3e1`, mas E02 comprovou `0` arquivos `.stck` em `models.pck` 1.2.6 (animações embutidas em `.bon`).
2. **Papel de `building.pck` vs. `litmodels.pck`:** E01 listou `building.pck` como pacote de edificações; E05 comprovou que `building.pck` contém **apenas texturas** (`3.637 .dds`) enquanto `litmodels.pck` contém todos os **`24.121` modelos estáticos `.bmd`**.
3. **Personalização facial (morph vs. ossos):** E01/E02 identificaram `A3DMorphSkinMesh` no binário; E04 comprovou que a personalização facial real em `facedata.pck` usa **matrizes `4×4` de ossos faciais** (`.eface` + `CFaceBoneController`) com sliders `uint8 (0..255)`.

### 1.3 Integridade revalidada (`100%` — `13/13` evidências + `19/19` amostras)
- **Evidências em `rea-pw-lab-data`:** `13 / 13` arquivos `lab005e-*.txt` revalidados via `sha256sum` sem divergência.
- **Amostras mínimas em `D:\REA-PW-Lab\data-samples\e02..e06-sample\`:** `19 / 19` arquivos revalidados via `sha256sum` sem divergência. Total acumulado extraído em todo o `LAB-005E`: **`433.187 B` (`423,03 KiB`)**, com **`0` pacotes `.pck` extraídos integralmente para disco**.

---

## 2. Arquitetura gráfica consolidada do REA (`REA_PROPOSAL / UNTESTED`)

> Alinhada integralmente a `DEC-012` (mundo expansível), `DEC-021` (3 temas intercambiáveis + baixo desempenho/mobile), `DEC-024` (REA Game Studio) e `DEC-025` (arquitetura híbrida desacoplada; **Godot 4** como candidato a cliente visual, sujeito a validação em protótipos/benchmarks).

```mermaid
flowchart TB
    GC["Game Core (Regras / Combate / Economia / Estado)\nTotalmente desacoplado de gráficos"] -->|"IDs estáveis + Eventos"| AM["Asset & Manifest Manager\n(GLB/glTF + KTX2/PNG + Manifestos JSON versionados)"]
    AM --> VTE["Visual Theme Engine (DEC-021)\nClássico Remasterizado | Artístico | Realismo Moderno + Fallback"]
    PERF["Perfis Adaptativos\nModesto (GL) | Interm. | Avançado (Vulkan) | Mobile"] --> RT
    VTE --> RT["Cliente Gráfico Candidato (Godot 4)"]
    subgraph RT["Subsistema Visual Desacoplado (Godot 4)"]
        MOD["Modelos & Animação\nSkeleton3D + Retargeting + DNA Personalização"]
        WLD["Mundo Expansível (DEC-012)\nSetores (sx,sz) + Floating Origin + Streaming"]
        ENV["Vegetação / Construções / VFX / Luz\nMultiMesh3D + GPUParticles3D + WorldEnvironment"]
        SAFE["Camada de Legibilidade Protegida\nTelegraphs, AoE e Status sempre visíveis"]
    end
    GC -->|"Invariante ao Tema"| PHY["Física & Navegação\nHeightMapShape3D + ConvexShapes + NavigationMesh"]
```

- **Pilares arquiteturais consolidados:**
  1. **Formatos abertos canônicos:** **glTF 2.0 / GLB** (malhas, `<= 4` ossos/vértice, esqueletos, clipes de animação, BlendShapes), **PNG** (autoria) → **KTX2 / Basis Universal** (runtime desktop `BC7/DXT` e mobile `ASTC/ETC2`) e **Manifestos JSON versionados** (substituindo `.ecm`/`.smd`/`.trn2`/`.gfx`).
  2. **Visual Theme Engine (`DEC-021`):** resolve IDs abstratos (`model.*`, `mat.*`, `vfx.*`, `biome.*`) para qualquer um dos **3 temas independentes** com fallback determinístico e **zero impacto** em colisões, física, navegação ou regras de combate.
  3. **Desempenho adaptativo e legibilidade protegida:** 4 perfis desacoplados do tema (*PC Modesto*, *Intermediário*, *Avançado*, *Mobile*) controlando mipmap bias, sombras, água, *animation LOD* (`60→30→15 Hz`) e descarte de partículas cosméticas por prioridade, **nunca** ocultando telegraphs de combate.

---

## 3. Editor Integrado do REA — Consolidação dos 12 módulos (`DEC-024`)

Para evitar duplicação de funcionalidades, os 12 módulos compartilham **4 serviços centrais comuns**: **(S1) Asset & Manifest Registry**, **(S2) Viewport 3D / Preview Multi-Tema & Multi-Perfil**, **(S3) Pipeline GLB/KTX2 + Validadores de Contrato** e **(S4) Undo/Redo, Versionamento e Auditoria**.

| Fase | Módulo Studio | Responsabilidade principal | Dependências diretas |
|---:|---|---|---|
| **F1 (Base)** | **Texture Studio** | Importação PNG, espaço sRGB/Linear, mipmaps, transcodificação KTX2, orçamento VRAM. | S1, S3 |
| **F1 (Base)** | **Material Studio** | Parâmetros PBR/estilizados, shaders `spatial`, preview por tema e fallback. | Texture Studio, S2 |
| **F1 (Base)** | **Visual Theme Studio** | Mapeamento de IDs abstratos → 3 temas, regras de fallback, empacotamento por tema. | Texture + Material Studio, S1 |
| **F2 (Entidades)** | **Model Studio** | Importação GLB, validação AABB/UV/`<=4` ossos, *hooks* (`BoneAttachment3D`), cadeia LOD. | Material Studio, S2, S3 |
| **F2 (Entidades)** | **Animation Studio** | Clipes glTF, `AnimationTree`, *retargeting* humanoide, trilhas de eventos VFX/SFX. | Model Studio, S2 |
| **F2 (Entidades)** | **Character Studio** | DNA de aparência (`0..255` ossos + BlendShapes), cabelos/equipamentos e presets. | Model + Animation + Material Studio |
| **F3 (Mundo)** | **Terrain Studio** | Escultura de heightmaps, splatmaps multi-camada, biomas, água e `HeightMapShape3D`. | Material + Texture Studio, S2 |
| **F3 (Mundo)** | **Vegetation Studio** | Catálogo GLB de árvores/gramíneas, vento, LOD/impostors, pincel de densidade `MultiMesh3D`. | Model + Terrain Studio |
| **F3 (Mundo)** | **Building Studio** | Peças modulares GLB, *snapping*, colisões convexas, lightmaps e agrupamento reutilizável. | Model + Material Studio |
| **F3 (Mundo)** | **Map Studio** | Composição de setores `(sx, sz)` manuais/procedurais, streaming, transições e `NavigationMesh`. | Terrain + Vegetation + Building Studio |
| **F4 (Atmosfera)** | **VFX Studio** | Emissores `GPUParticles3D`, decals no solo, prioridades de culling e legibilidade de combate. | Texture + Material + Animation Studio |
| **F4 (Atmosfera)** | **Environment & Lighting Studio** | Ciclo dia/noite, sol/lua, neblina, clima (chuva/neve), luzes e pós-processamento por perfil. | Map + VFX + Visual Theme Studio |

---

## 4. Metodologia modular de conversão e matriz de compatibilidade

> **Aviso de rigor:** nenhuma conversão abaixo é considerada **validada** até ser executada e verificada em testes efetivos com protótipos dedicados (`UNTESTED`). O pipeline serve para pesquisa/ferramentas internas e **não autoriza redistribuir assets proprietários**.

**Pipeline em 5 estágios:** `1. Leitura (VFS/Parser)` → `2. Validação Estrutural (EOF, limites, AABB, normalização)` → `3. Conversão Canônica (LH→RH, GLB, PNG/KTX2, JSON)` → `4. Importação no Studio (contratos + LOD + colisões)` → `5. Substituição por Ativos Originais do REA (Visual Theme Engine)`.

| Grupo de formato PW 1.2.6 | Classificação de conversão | Observação técnica |
|---|---|---|
| **`.ski` + `.bon` (esqueleto) + `.dds`/`.tga`/`.bmp` + `.mox`** | **Compatibilidade estrutural direta** | Mapeiam 1:1 para GLB (invertendo eixo `Z` e *winding*) e PNG/KTX2. |
| **`.ecm` + `.smd` + `.eface` + `.ini` + `.gfx` + `.bmd`** | **Reconstrução estrutural recomendada** | Dados declarativos/conceituais traduzíveis para manifestos JSON, `AnimationTree`, DNA de aparência, `GPUParticles3D` e GLB instanciado (sem duplicar `24.121` `.bmd`s). |
| **`.sdr` + `vs.1.1`/`ps.1.4` + `.spt` (SpeedTree v2)** | **Substituição completa obrigatória** | D3D8 fixed-function/SM1.x e SpeedTreeRT são proprietários/obsoletos; reescrever em `StandardMaterial3D`/GLSL e `MultiMesh3D`. |
| **Keyframes compactados em `.bon`, `.ecwld`/`.trn2`/`.t2*`, `.sgc`, `.action`** | **Necessita investigação adicional (se conversão direta for desejada)** | Não bloqueiam o REA, que usará formatos abertos próprios desde o início. |

---

## 5. Plano futuro de protótipos e benchmarks (`UNTESTED` — não executados neste lote)

Todos os protótipos devem usar **exclusivamente ativos sintéticos ou originais do REA** (sem assets proprietários do PW):

1. **`PROTO-E01` (Modelos e Animações):** 1 rig humanoide GLB + 1 equipamento modular + `AnimationTree` + *animation LOD* (`60/30/15 Hz`).
2. **`PROTO-E02` (Personalização):** DNA de aparência (`uint8` ossos + BlendShapes) com troca de cabelo/armadura sem clipping.
3. **`PROTO-E03` (Mundo Expansível):** grade `5×5` de setores `(sx, sz)` em streaming assíncrono + *floating origin* + `HeightMapShape3D` + `MultiMesh3D`.
4. **`PROTO-E04` (Visual Theme Engine):** alternância em runtime entre os **3 temas** (Clássico Remasterizado, Artístico, Realismo) provando invariância de física/colisão e fallback.
5. **`PROTO-E05` (VFX, Iluminação e Legibilidade):** cena de combate com `GPUParticles3D`, ciclo dia/noite e degradação adaptativa preservando telegraphs/AoE.
6. **`PROTO-E06` (Suíte de Benchmarks):** câmera em trilho fixo (60 s × 3 cenas × 3 temas × 4 perfis) coletando FPS médio, 1%/0,1% low, *frame-time* p50/p95/p99, CPU/GPU time, draw calls, RAM e VRAM em PC modesto, intermediário, avançado e mobile.

---

## 6. Comparação final com `DEC-012`, `DEC-021`, `DEC-024`, `DEC-025` e backlog técnico

| Decisão REA | Alinhamento da arquitetura consolidada | Pontos de atenção / Backlog técnico (`GFX-01..GFX-06`) |
|---|---|---|
| **`DEC-012`** (Mundo híbrido expansível) | **Alinhado:** setores `(sx, sz)` + *floating origin* superam o teto fixo de `.trn2`/`.ecwld`. | **`GFX-01`:** definir tamanho padrão de setor e contrato de *floating origin* + `NavigationMesh` em fronteiras. |
| **`DEC-021`** (3 temas intercambiáveis + baixo desempenho/mobile) | **Alinhado:** IDs abstratos + GLB/KTX2 + 4 perfis adaptativos + legibilidade protegida. | **`GFX-02`:** especificar esquema JSON do *Visual Theme Manifest* e políticas de fallback. **`GFX-03`:** validar compressão KTX2 (BC7 vs. ASTC/ETC2) em hardware modesto. |
| **`DEC-024`** (REA Game Studio) | **Alinhado:** 12 módulos sem duplicação sobre 4 serviços compartilhados, construídos em 4 fases. | **`GFX-04`:** definir contratos de validação automática de ativos (orçamento de triângulos, VRAM, `<= 4` ossos/vértice). |
| **`DEC-025`** (Arquitetura híbrida desacoplada) | **Alinhado:** Godot 4 permanece como candidato sujeito à validação empírica de `PROTO-E01..E06` (`TEC-01..TEC-12`). | **`GFX-05`:** executar `PROTO-E01..E06` com ativos sintéticos. **`GFX-06`:** registrar resultados de benchmark no Simulation Lab antes de congelar a stack gráfica. |
