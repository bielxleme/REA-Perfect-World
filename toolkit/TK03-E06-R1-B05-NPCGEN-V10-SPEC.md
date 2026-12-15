# Especificação Estrutural Candidata — `npcgen.data` v10 (Recuperada Estaticamente de `gs`)

**Status:** `STATIC_CANDIDATE_SPEC_PENDING_R1V_VALIDATION`
**Classificação vigente preservada:** `TK-03-E06 / BLOCKED / INDIVIDUAL_SEGMENTATION_UNVERIFIED`
**Fonte estática primária:** `/PWServer/gamed/gs` (`135.643.138` B, SHA-256 `812ced58a8be6f3578979421dddb6a7d8a95049a3ae0ee8ce1b79fca830e7c8e`), função `_ZN10CNPCGenMan4LoadEPKc` (`0x081f83a4..0x081f8bcb`, `2.087` B, `523` instruções, `0` desalinhamentos) e CU DWARF `npcgendata.cpp`.
**Ressalva obrigatória:** Esta especificação foi comprovada estaticamente no carregador do servidor `gs`, mas **ainda não foi validada contra o arquivo real `npcgen.data`** (`2.217.119` B), o que depende de autorização específica posterior (`TK-03-E06-R1-V`).

---

## 1. Condições Reais de Abertura, Versão, Leitura Incompleta e `EOF`
1. **Abertura (`0x081f83ba`):** `fopen(szFileName, "rb")`; retorna `false` (`0`) se `fp == NULL`.
2. **Versão (`0x081f83e5..0x081f83fd`):** `fread(&dwVersion, 1, 4, fp)` (`uint32` little-endian). Condição real no binário: **`cmp dwVersion, 10; jbe`** — aceita qualquer `dwVersion <= 10` (comparação *unsigned*) e rejeita apenas `dwVersion > 10` (retornando `0` diretamente sem chamar `fclose(fp)`).
3. **Semântica de leitura (`fread`):** Todas as leituras em `CNPCGenMan::Load` usam `fread(ptr, 1, N, fp)` em little-endian, **estruturas packed (`1`-byte alignment em disco, sem padding interno)**.
4. **Leitura incompleta e `EOF` (`0x081f8ba6..0x081f8bca`):**
   - O carregador original **não verifica o retorno de nenhuma chamada `fread`**.
   - O carregador original **não verifica `feof(fp)`, `ftell(fp)` nem bytes residuais** após a Região 4; chama diretamente `fclose(fp)` (`0x081f8bac`) e retorna `true` (`1`).
   - A exigência de cobertura integral (`cursor_final == tamanho_total` e falha em leitura curta) pertence ao **contrato do toolkit REA**, distinta do comportamento real de `gs`.

---

## 2. Categoria A — Layout Serializado em Arquivo (`npcgen.data` para `version == 10`)

### 2.0 Cabeçalho (`20` bytes totais em `version == 10`, offsets `0..19`)
- **`0..3` (`4` B):** `dwVersion` (`uint32`, `fread(..., 1, 4, fp)` em `0x081f83e5`).
- **`4..19` (`16` B, `NPCGENFILEHEADER7`, `fread(..., 1, 16, fp)` em `0x081f8480` para `dwVersion >= 7`):**
  - `+0` (arquivo `4..7`): `iNumAIGen` (`int32`)
  - `+4` (arquivo `8..11`): `iNumResArea` (`int32`)
  - `+8` (arquivo `12..15`): `iNumDynObj` (`int32`)
  - `+12` (arquivo `16..19`): `iNumNPCCtrl` (`int32`)
- *(Ramos históricos no código: `dwVersion <= 5` lê `8` B `NPCGENFILEHEADER`; `dwVersion == 6` lê `12` B `NPCGENFILEHEADER6`; campos ausentes são zerados via `memset`.)*

### 2.1 Região 1 — Conjuntos de Criaturas (`i = 0 .. iNumAIGen - 1`, `jl` assinado em `0x081f8495`)
Para cada conjunto `i`, o arquivo serializa sequencialmente `1` cabeçalho de área seguido imediatamente por `SrcArea.iNumGen` entradas de geração:

- **Cabeçalho de área — `NPCGENFILEAREA7` (`71` bytes packed, `fread(..., 1, 71, fp)` em `0x081f84f8` para `dwVersion >= 7`; `59` B `NPCGENFILEAREA` para `dwVersion <= 6`):**
  - `+0..+3` (`4` B): `iType` (`int32`)
  - `+4..+7` (`4` B): `iNumGen` (`int32`) — **contador interno de sub-registros aninhados**
  - `+8..+19` (`12` B): `vPos[3]` (`float32[3]`)
  - `+20..+31` (`12` B): `vDir[3]` (`float32[3]`)
  - `+32..+43` (`12` B): `vExts[3]` (`float32[3]`)
  - `+44..+47` (`4` B): `iNPCType` (`int32`)
  - `+48..+51` (`4` B): `iGroupType` (`int32`)
  - `+52` (`1` B): `bInitGen` (`bool` / `uint8`) *(presente no arquivo; descartado ao copiar para RAM)*
  - `+53` (`1` B): `bAutoRevive` (`bool` / `uint8`)
  - `+54` (`1` B): `bValidOnce` (`bool` / `uint8`) *(presente no arquivo; descartado ao copiar para RAM)*
  - `+55..+58` (`4` B): `dwGenID` (`uint32`) *(presente no arquivo; descartado ao copiar para RAM)*
  - `+59..+62` (`4` B): `idCtrl` (`int32`) *(zerado se `dwVersion <= 6`)*
  - `+63..+66` (`4` B): `iLifeTime` (`int32`) *(zerado se `dwVersion <= 6`)*
  - `+67..+70` (`4` B): `iMaxNum` (`int32`) *(zerado se `dwVersion <= 6`)*
- **Sub-registros aninhados (`j = 0 .. iNumGen - 1`, `jl` assinado em `0x081f85fe`) — `NPCGENFILEAIGEN` (`60` bytes packed, `fread(..., 1, 60, fp)` em `0x081f8613`, todas as versões `<= 10`):**
  - `+0..+3` (`4` B): `dwID` (`uint32`)
  - `+4..+7` (`4` B): `dwNum` (`uint32`)
  - `+8..+11` (`4` B): `dwRefresh` (`uint32`)
  - `+12..+15` (`4` B): `dwDiedTimes` (`uint32`)
  - `+16..+19` (`4` B): `dwAggressive` (`uint32`)
  - `+20..+23` (`4` B): `fOffsetWater` (`float32`)
  - `+24..+27` (`4` B): `fOffsetTrn` (`float32`)
  - `+28..+31` (`4` B): `dwFaction` (`uint32`)
  - `+32..+35` (`4` B): `dwFacHelper` (`uint32`)
  - `+36..+39` (`4` B): `dwFacAccept` (`uint32`)
  - `+40` (`1` B): `bNeedHelp` (`bool` / `uint8`)
  - `+41` (`1` B): `bDefFaction` (`bool` / `uint8`)
  - `+42` (`1` B): `bDefFacHelper` (`bool` / `uint8`)
  - `+43` (`1` B): `bDefFacAccept` (`bool` / `uint8`)
  - `+44..+47` (`4` B): `iPathID` (`int32`)
  - `+48..+51` (`4` B): `iLoopType` (`int32`)
  - `+52..+55` (`4` B): `iSpeedFlag` (`int32`)
  - `+56..+59` (`4` B): `iDeadTime` (`int32`)

### 2.2 Região 2 — Conjuntos de Recursos (`i = 0 .. iNumResArea - 1`, `jl` assinado em `0x081f8739`)
Para cada área de recurso `i`, `1` cabeçalho seguido imediatamente por `src.iNumRes` entradas de recurso:

- **Cabeçalho de área de recurso — `NPCGENFILERESAREA7` (`42` bytes packed, `fread(..., 1, 42, fp)` em `0x081f87fd` para `dwVersion >= 7`; `31` B em `v <= 5`, `34` B em `v == 6`):**
  - `+0..+11` (`12` B): `vPos[3]` (`float32[3]`)
  - `+12..+15` (`4` B): `fExtX` (`float32`)
  - `+16..+19` (`4` B): `fExtZ` (`float32`)
  - `+20..+23` (`4` B): `iNumRes` (`int32`) — **contador interno de sub-registros aninhados**
  - `+24` (`1` B): `bInitGen` (`bool` / `uint8`) *(descartado na cópia para RAM)*
  - `+25` (`1` B): `bAutoRevive` (`bool` / `uint8`)
  - `+26` (`1` B): `bValidOnce` (`bool` / `uint8`) *(descartado na cópia para RAM)*
  - `+27..+30` (`4` B): `dwGenID` (`uint32`) *(descartado na cópia para RAM)*
  - `+31..+32` (`2` B): `dir[2]` (`uint8[2]`) *(zerado se `v <= 5`)*
  - `+33` (`1` B): `rad` (`uint8`) *(zerado se `v <= 5`)*
  - `+34..+37` (`4` B): `idCtrl` (`int32`) *(zerado se `v <= 6`)*
  - `+38..+41` (`4` B): `iMaxNum` (`int32`) *(zerado se `v <= 6`)*
- **Sub-registros aninhados (`j = 0 .. iNumRes - 1`, `jl` assinado em `0x081f88dc`) — `NPCGENFILERES` (`20` bytes packed, `fread(..., 1, 20, fp)` em `0x081f88eb`, todas as versões `<= 10`):**
  - `+0..+3` (`4` B): `iResType` (`int32`)
  - `+4..+7` (`4` B): `idTemplate` (`int32`)
  - `+8..+11` (`4` B): `dwRefreshTime` (`uint32`)
  - `+12..+15` (`4` B): `dwNumber` (`uint32`)
  - `+16..+19` (`4` B): `fHeiOff` (`float32`)

### 2.3 Região 3 — Entradas Dinâmicas (`i = 0 .. iNumDynObj - 1`, `jl` assinado em `0x081f895a`)
- **`NPCGENFILEDYNOBJ10` (`24` bytes packed, `fread(..., 1, 24, fp)` em `0x081f89e7` para `dwVersion >= 10`; `19` B em `v <= 8`, `23` B em `v == 9`):**
  - `+0..+3` (`4` B): `dwDynObjID` (`uint32`)
  - `+4..+15` (`12` B): `vPos[3]` (`float32[3]`)
  - `+16..+17` (`2` B): `dir[2]` (`uint8[2]`)
  - `+18` (`1` B): `rad` (`uint8`)
  - `+19..+22` (`4` B): `idController` (`uint32`) *(zerado se `v <= 8`)*
  - `+23` (`1` B): `scale` (`uint8`) *(valor padrão `0x10` = `16` em memória quando `v <= 9`)*

### 2.4 Região 4 — Controladores e Gatilhos (`i = 0 .. iNumNPCCtrl - 1`, `jl` assinado em `0x081f8a70`)
- **`NPCGENFILECTRL8` (`199` bytes = `0xc7` packed, `fread(..., 1, 199, fp)` em `0x081f8ace` para `dwVersion >= 8`; `195` B = `0xc3` `NPCGENFILECTRL` em `v <= 7`):**
  - `+0..+3` (`4` B): `id` (`uint32`)
  - `+4..+7` (`4` B): `iControllerID` (`int32`)
  - `+8..+135` (`128` B): `szName[128]` (`char[128]`, string de largura fixa sem prefixo de tamanho, copiada via `strncpy(..., 128)` em `0x081f8b7b`)
  - `+136` (`1` B): `bActived` (`bool` / `uint8`)
  - `+137..+140` (`4` B): `iWaitTime` (`int32`)
  - `+141..+144` (`4` B): `iStopTime` (`int32`)
  - `+145` (`1` B): `bActiveTimeInvalid` (`bool` / `uint8`)
  - `+146` (`1` B): `bStopTimeInvalid` (`bool` / `uint8`)
  - `+147..+170` (`24` B): `ActiveTime` (`NPCCTRLTIME`: `6 × int32` — `iYear`, `iMouth` [grafia original no DWARF], `iWeek`, `iDay`, `iHours`, `iMinutes`)
  - `+171..+194` (`24` B): `StopTime` (`NPCCTRLTIME`: `6 × int32` com os mesmos campos)
  - `+195..+198` (`4` B): `iActiveTimeRange` (`int32`) *(zerado se `v <= 7`)*

---

## 3. Regra Determinística de Avanço de Bytes (`version == 10`)
A partir do offset `0`:
1. Cabeçalho: `offset = 20` (`4 + 16` B).
2. Região 1 (`iNumAIGen` iterações se `> 0`): cada entrada avança `71 + 60 × max(0, iNumGen_i)` bytes.
3. Região 2 (`iNumResArea` iterações se `> 0`): cada entrada avança `42 + 20 × max(0, iNumRes_i)` bytes.
4. Região 3 (`iNumDynObj` iterações se `> 0`): avança `24 × max(0, iNumDynObj)` bytes.
5. Região 4 (`iNumNPCCtrl` iterações se `> 0`): avança `199 × max(0, iNumNPCCtrl)` bytes.

**Referência histórica para futura reconciliação empírica em `R1-V` (não ajustada artificialmente):**
- Contagens históricas conhecidas do cabeçalho de `world/npcgen.data`: `12.972` áreas de criaturas, `2.237` áreas de recursos, `1.157` dinâmicos (`27.768` B esperados pela fórmula), `455` controladores (`90.545` B esperados pela fórmula), tamanho total `2.217.119` B.
- As somas $\sum iNumGen_i$ e $\sum iNumRes_i$ só serão conhecidas e verificadas contra `2.217.119` B quando **`R1-V`** for autorizado.

---

## 4. Separação Rigorosa das Categorias B, C, D e E
- **B. Estruturas em memória (`CNPCGenMan`, `100` B com `6` `abase::vector`):**
  - `CNPCGenMan::AREA` (`72` B, padding após `+56 bAutoRevive`), `CNPCGenMan::NPCGEN` (`64` B), `CNPCGenMan::RESAREA` (`44` B, padding após `+28 bAutoRevive` e `+42 rad`), `CNPCGenMan::RES` (`20` B), `CNPCGenMan::DYNOBJ` (`28` B, padding após `+18 rad` e `+24 scale`), `CNPCGenMan::CONTROLLER` (`204` B, padding após `+136 bActived` e `+149 bStopTimeInvalid`).
- **C. Transformações arquivo → memória comprovadas no disassembly:**
  - `NPCGENFILEAREA7` (`71` B) → `AREA` (`72` B): descarta `bInitGen`, `bValidOnce`, `dwGenID`; sintetiza `iFirstGen = m_aNPCGens.size()`.
  - `NPCGENFILEAIGEN` (`60` B) → `NPCGEN` (`64` B): prefixa `iArea = i` em `+0`.
  - `NPCGENFILERESAREA7` (`42` B) → `RESAREA` (`44` B): descarta `bInitGen`, `bValidOnce`, `dwGenID`; sintetiza `iFirstRes = m_aRes.size()`.
  - `NPCGENFILEDYNOBJ*` → `DYNOBJ` (`28` B): define `scale = 0x10` quando `dwVersion <= 9`.
  - `NPCGENFILECTRL8` (`199` B) → `CONTROLLER` (`204` B): reordena `iActiveTimeRange` para `+152` (antes de `ActiveTime` em `+156` e `StopTime` em `+180`) e copia `szName` via `strncpy(..., 128)`.
- **D. Campos opacos com extensão comprovada:** `bInitGen`, `bValidOnce` e `dwGenID` em `NPCGENFILEAREA7` (`+52`, `+54`, `+55..+58`) e `NPCGENFILERESAREA7` (`+24`, `+26`, `+27..+30`) possuem tamanho e posição exatos comprovados no arquivo, porém não são transferidos para `CNPCGenMan` em `gs` (presumivelmente usados pelo editor de mapas; permanecem opacos quanto à semântica de runtime). O encoding de `szName[128]` (`char[128]`) também depende de validação empírica em `R1-V` (sem suposição).
- **E. Campos ou regiões ainda não delimitados:** **Nenhum** no carregador estático `CNPCGenMan::Load` (`0x081f83a4`); eventual presença de bytes residuais após a Região 4 no arquivo real `world/npcgen.data` só poderá ser descartada ou confirmada empiricamente em **`R1-V`**.
