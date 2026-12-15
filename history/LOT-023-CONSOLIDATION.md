# LOTE-023 — Consolidação da recuperação estrutural do NPCGen v10

**Estado:** `LOCAL_CONSOLIDATED / READY_FOR_MANUAL_PUBLICATION`
**Versão documental:** `v0.1.31-lot023` (base: `v0.1.30-lot022`, `a201768c417fd07def24b8264dfbac889fd87400`)

---

## 1. Escopo Consolidado (`R1-A` → `R1-B` → `R1-V`)
Este lote consolida integralmente os resultados sanitizados, catálogos, matrizes, manifestos, checkpoints e propostas da trilha `TK-03-E06-R1`:
- **`R1-A` (Recuperação documental):** confirmou `INSUFFICIENT` (`0/9` critérios) nos documentos sanitizados pré-existentes (`EV-01`..`EV-09`), separando classes de RAM (`npc_generator` / `base_spawner`) da serialização em disco (`GAP-01`..`GAP-09`).
- **`R1-B00` (Preparação operacional):** inventariou documentalmente as `4` fontes candidatas (`gs`, `lab005f-f06-symbols.txt`, `lab005f-f06-gs-decomp.txt`, `lab005f-server:/gs`) e validou o mecanismo `WindowsJob` (`25%` CPU, `512 MiB` RAM) em sonda sintética.
- **`R1-B01` (Reaproveitamento seletivo privado):** revalidou `lab005f-f06-symbols.txt` (`3e43ea0f...`) e `lab005f-f06-gs-decomp.txt` (`5c20e9c0...`) em contêiner isolado somente-leitura, comprovando que `0x080f38fa` é `npc_generator::LoadGenData(CNPCGenMan &, rect &)` e estreitando a investigação para a classe `CNPCGenMan`.
- **`R1-B02..B06` (Análise estática direcionada de `CNPCGenMan` em `gs`):** sobre `/PWServer/gamed/gs` (`135.643.138` B, SHA-256 `812ced58a8be6f3578979421dddb6a7d8a95049a3ae0ee8ce1b79fca830e7c8e`), recuperou seletivamente a CU DWARF `npcgendata.cpp` e decodificou integralmente `_ZN10CNPCGenMan4LoadEPKc` (`0x081f83a4..0x081f8bcb`, `523` instruções, `0` desalinhamentos), especificando as `4` regiões e seus campos packed em disco.
- **`R1-V` (Validação empírica independente contra `npcgen.data`):** validou a especificação `v10` contra a fonte privada única autorizada (`2.217.119` B, SHA-256 `4217fc2e3a584dddfa1eedeb66b89ba32bb6d4d16c74176ddf8b5fc7243670c4`, `version = 10`) mediante dois validadores independentes (A e B), com veredito **`PASS_EXACT_EOF`**.

---

## 2. Resultados Aprovados (`R1-V: PASS_EXACT_EOF`)
- **`9/9` lacunas (`GAP-01`..`GAP-09`):** delimitação estrutural recuperada e empiricamente validada para `version == 10`, respeitando as limitações semânticas individuais.
- **Testes sintéticos prévios (`R1-V01`):** **`16/16` aprovados** (`0` falhas, `0` erros) nos validadores A e B.
- **Segmentação empírica (`R1-V02`..`R1-V05`):**
  - **`37.597` segmentos totais** (`1` cabeçalho `HEADER_V10` de `20` B + **`37.596` registros estruturais observados**);
  - **$G = \sum iNumGen = 16.708$** (`min = 0`, `max = 7`, `20` áreas de criaturas com `0` filhos);
  - **$R = \sum iNumRes = 4.067$** (`min = 0`, `max = 7`, `1` área de recursos com `0` filhos);
  - Regiões: Cabeçalho `[0, 20)` (`20` B); Região 1 `[20, 1.923.512)` (`1.923.492` B); Região 2 `[1.923.512, 2.098.806)` (`175.294` B); Região 3 `[2.098.806, 2.126.574)` (`27.768` B); Região 4 `[2.126.574, 2.217.119)` (`90.545` B);
  - Reconciliação matemática pós-leitura: $3G + R = 54.191$, $60G + 20R = 1.083.820$, soma total $= 2.217.119$ B (`cursor_final = 2.217.119`, **`residual_bytes = 0`**, **cobertura `100,0%`**);
  - **Concordância A/B e reconstrução:** `0` lacunas, `0` sobreposições, `0` bytes residuais e `0` divergências entre os validadores A e B; reconstrução estrutural segmento-a-segmento de `2.217.119` bytes `100%` idêntica à fonte (`0` diferenças de byte).
- **Hashes canônicos verificados:**
  - SHA-256 da fonte e da reconstrução estrutural: `4217fc2e3a584dddfa1eedeb66b89ba32bb6d4d16c74176ddf8b5fc7243670c4`
  - SHA-256 do manifesto estrutural determinístico (A e B): `ef81b8d3b26bee9bdd6b2507c5ce6f8bae57f61df6fc39eb18447e0ab641f2c3`
- **Ressalva obrigatória:** a reconstrução estrutural segmento-a-segmento por bytes brutos **não** representa serialização validada de uma IR oficial semântica.

---

## 3. Atualização de Estado e Matriz de Validação
- **Classificação histórica preservada:** `TK-03-E06 / BLOCKED / INDIVIDUAL_SEGMENTATION_UNVERIFIED` (registrada no `LOTE-022`, cujo bloqueio específico de segmentação individual foi resolvido por `R1-V`).
- **Classificação atualizada em `LOTE-023`:** **`TK-03-E06 / READY_FOR_P2_REVALIDATION`**.
  - **`E06` não está concluído:** `P2..P5` permanecem planejadas (`PLANNED / NOT_AUTHORIZED_TO_IMPLEMENT`) conforme [TK-03-E06-P2-P5-RESUMPTION-PROPOSAL.md](TK-03-E06-P2-P5-RESUMPTION-PROPOSAL.md).
  - **`R1-C` e `R1-D`:** registradas como **dispensadas para o escopo estrutural atual**, sem impedir futuras investigações devidamente autorizadas.
- **Avaliação `V01..V10` aprovada para `R1-V` (preservando definições oficiais):**
  - `V01 Integridade`: `PASS`
  - `V02 Estrutural`: `PASS`
  - `V03 Referencial`: `EVIDENCE_ONLY`
  - `V04 Semântico`: `PARTIAL`
  - `V05..V09`: `NOT_TESTED`
  - `V10 Regressão`: `PASS`
- **Limitações preservadas (não transferidas automaticamente a etapas futuras):**
  - Encoding de `szName[128]`: `UNKNOWN` (`455/455` com terminador `NUL` e `0` pós-`NUL` não nulos; decodificação sem erro não basta como prova);
  - Referências externas (`dwID`, `idTemplate`, `dwDynObjID`, `iPathID`, `idCtrl`) e relação `MONSTER_TYPE ↔ MONSTER_ESSENCE`: **`NOT_DECODED`**;
  - Unidades temporais, angulares e de escala, campos descartados em RAM por `gs` (`bInitGen`, `bValidOnce`, `dwGenID`) e semântica funcional permanecem não validados.

---

## 4. Inventário, Fórmulas e Validações
- **Inventário privado acumulado:** mantido exatamente em **`9.556`** registros/valores (os `37.596` registros estruturais observados em `R1-V` **não** foram contabilizados).
- **Fórmulas oficiais:** mantidas exatamente em **`111`** (`63` asserções matemáticas aprovadas).
- **Regressões e verificações:** `98` testes do toolkit executados (`94 PASS, 0 FAIL, 4 SKIP` — a diferença de `1` `SKIP` em relação ao baseline histórico `93/5` decorre exclusivamente da fixture de junction do TK-03 que executa e passa neste host Windows); `validate-docs.mjs` aprovado; validação JSON e sintaxe Python aprovadas; varredura de privacidade com `0` achados; `git diff --check` aprovado; zero artefatos privados no repositório.
