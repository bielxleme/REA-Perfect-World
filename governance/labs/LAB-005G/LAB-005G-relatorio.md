# LAB-005G — Consolidação Geral da Engenharia Reversa e Planejamento da Implementação

**Data:** 2026-12-07  
**Estado:** `COMPLETED / PLANNING_READY` (consolidação documental, análise técnica e planejamento concluídos sem execução de binários originais, sem boot de VM, sem novas extrações, sem implementação de protótipos e sem alteração do repositório oficial `D:\Claude\REA-Perfect-World`)  
**Fontes consolidadas (sem duplicação):** `LAB-001` a `LAB-005F`, [PW126-CATALOGO-UNIFICADO.md](../LAB-005F/PW126-CATALOGO-UNIFICADO.md), [PW126-CATALOGO-FORMULAS.md](../LAB-005D/PW126-CATALOGO-FORMULAS.md), [PW126-CATALOGO-GRAFICO.md](../LAB-005E/PW126-CATALOGO-GRAFICO.md) e decisões oficiais `DEC-001..DEC-030` (+ referências conceituais `DEC-031`, `DEC-032` e `DEC-032.1`).

---

## 1. Consolidação Geral (`LAB-001` a `LAB-005F`)

A investigação estática completa do Perfect World 1.2.6 (cliente Windows x86 + servidor Linux ELF32 `classico`) atingiu maturidade suficiente para encerrar a fase de descoberta e transicionar para validação por protótipos limpos (*clean-room*).

| Categoria epistêmica | Itens consolidados | Referência primária |
|---|---|---|
| **Mecanismos comprovados (`PROVEN`)** | **`15/16` itens `SRV-*`** (`SRV-01..12`, `SRV-14..16`), **`23` identificadores de fórmulas** (`24` classificações cliente/servidor), **`11` tabelas estáticas** (`PW-T01..T11`), equivalência `100%` byte-a-byte de `elements.data`, `tasks.data` e `gshop.data`, arquitetura de 5 serviços `GNET`/`WDB`, `ARandomGen` (`RANMAR`), pipeline gráfico `Angelica/D3D8` (`19` amostras, `423,03 KiB`). | `LAB-005A..F`, `PW126-CATALOGO-UNIFICADO.md`, `25/25` SHA-256 revalidados em F07 + `37/37` em D09 + `32/32` em E07 |
| **Parcialmente comprovados (`PARTIAL_PROVEN`)** | **`SRV-13` (Missões no servidor):** `tasks.data` (`ver=55`, `2.817` raízes) e `PlayerTaskInterface` (`0x081fe22e..0x081ff3da`) comprovados em `gs`, porém a lógica interna reside na biblioteca externa `libtask.so` (não extraída por restrição de escopo). | `LAB-005F` Seção 9.4 |
| **Hipóteses remanescentes (`HYPOTHESIS`)** | **`PW-H03`:** tendências empíricas de HP/PDef de criaturas comuns/elites/chefes em `List 38` (valores tabelados sem fórmula geradora fechada). *(`PW-H01` e `PW-H02` foram promovidas a `PROVEN` em F04).* | `PW126-CATALOGO-FORMULAS.md` Seção 3 |
| **Propostas arquiteturais não testadas (`PROPOSAL`)** | Monólito modular C#/.NET (`Game Core`), Godot 4 (`Forward+`/`Compatibility`), `GLB/KTX2`, `Visual Theme Engine` (3 temas), SQLite `WAL` (`Save Manager` + `Economy Ledger`), `Simulation Lab` headless, `REA Studio` web/API/CLI, bots `FSM/BT/Utility AI`. | `DEC-024..030`, `LAB-005E`, `LAB-005F` Seção 10.3 |
| **Funcionalidades não investigadas (`OUT_OF_SCOPE`)** | `gauthd`/`authd` (autenticação/contas), `gacd` (anti-cheat), interna de `libtask.so`, captura de pacotes de rede em tempo real, subsistema de áudio cliente. | Restrições de privacidade e segurança (`LAB-005F`) |
| **Validações técnicas pendentes (`PENDING_TEST`)** | **`TEC-01..TEC-12`** (`DEC-025`), benchmarks de RAM/FPS em hardware modesto e mobile, contenção de escrita SQLite sob simulação de bots, e publicação sanitizada do `LOTE-004`. | `DEC-025`, `PROTO-01..03` (Seção 5) |

---

## 2. Matriz de Reaproveitamento Conceitual (Clean-Room)

> **Princípio legal e técnico (`DEC-026`/`DEC-027`):** nenhum código-fonte, binário ou ativo proprietário do PW 1.2.6 será copiado. "Reaproveitar conceitualmente" refere-se exclusivamente a padrões arquiteturais e modelos matemáticos públicos/observados, reimplementados do zero.

| Sistema / Mecanismo legado | Classificação | Justificativa técnica | Dependências | Evidência |
|---|---|---|---|---|
| **Atributos base (`STR, AGI, INT, VIT`) e trio `HP/EP/IP`** | **Reaproveitar conceitualmente** | Clareza de design e alinhamento direto com `DEC-005` e `DEC-010`. | `Balance Engine` | `SRV-01`, `PW-F04` |
| **Mitigação hiperbólica dependente de `L_atk` + `DoDamageReduce` + PvP** | **Adaptar** | Forma $D/(D+K(L_{\text{atk}}))$ escala bem, mas precisa de coeficientes versionados e suporte a `int64`/`double` para progressão infinita (`DEC-006`/`DEC-007`). | `Combat Engine`, `Simulation Lab` | `SRV-03`, `GetDamageReduce` (`0x080b1290`) |
| **Arquitetura `filter_man` (`UNIQUE`/`WEAK`/`MERGE` + anti-reentrância)** | **Reaproveitar conceitualmente** | Modelo limpo, determinístico e seguro contra mutação durante iteração de buffs/debuffs e efeitos periódicos. | `Filter Engine`, `Combat Engine` | `SRV-07`, `filter_man` (`0x08087b54`) |
| **Ativação de equipamentos em ponto fixo (`RefreshEquipment`) + reparo proporcional** | **Reaproveitar conceitualmente** | Resolve dependências circulares de bônus de atributos em equipamentos sem hacks; reparo proporcional (`PW-F12`) é sumidouro justo. | `Inventory & Equipment Engine` | `SRV-08`, `RefreshEquipment` (`0x08073aec`) |
| **Separação `Template ↔ Política de IA ↔ Controlador de Spawn`** | **Adaptar** | Desacoplamento comprovado (`List 38` / `aipolicy.data` / `npcgen.data`), a expandir com geração procedural e bots autônomos (`DEC-011..013`). | `AI/Spawn Engine`, `World Engine` | `SRV-11`, `SRV-12` |
| **Transações atômicas multi-tabela (`TradeSave`, `DBAuctionBid`, `WriteRestSyncData`) + sumidouros (`5%`/`2%`/reparo)** | **Adaptar** | Comprova que atomicidade evita duplicação (`SRV-14`/`SRV-16`); adaptar de BDB/blobs opacos para SQLite `WAL` com *ledger* de partidas dobradas. | `Economy Ledger`, `Save Manager` | `F03`, `F06`, `DBAuctionTimeout` (`0x0809976c`) |
| **Ciclo de habilidades `Pray / Execute / Post` + margem anti-latência (`PW-F08`)** | **Adaptar** | Boa separação temporal; substituir 823 subclasses C++ compiladas por motor 100% orientado a dados (`DEC-009`). | `Skill Engine`, `REA Studio` | `SRV-06`, `PW-F05`, `PW-F08` |
| **Motor gráfico Angelica/D3D8, `.pck`/`.ski`/`.sdr` e topologia de 6+ daemons ELF32 + BDB** | **Substituir** | Tecnologias obsoletas (2004, `GCC 3.3.3`, D3D8, `int32`) e incompatíveis com `offline-first`, mobile e temas modulares (`DEC-025`). | `Godot 4`, `Game Core`, `SQLite` | `LAB-005E`, `F03` |
| **PRNG global com spinlock (`ARandomGen` / `RANMAR`)** | **Substituir** | `RANMAR` global serializado limita paralelismo e reprodutibilidade por subsistema; substituir por PRNG determinístico moderno com seed explícita por contexto (`PCG`/`Xoshiro256**`). | `Simulation Lab`, `Game Core` | `SRV-15`, `0x0821a730` |
| **Tabela de XP `L1..150`, fallback `500*L^2` (`int32`), limite `class < 8`, crítico linear e APS `50 ms`** | **Descartar** | Causam overflow `int32` (`>2,14B`), quebras descontínuas e incompatibilidade estrutural com progressão infinita (`DEC-006`). | `DEC-004`, `DEC-006`, `DEC-007` | `SRV-01`, `SRV-02`, `SRV-10` |
| **Refinamento punitivo `+0..+12` (regressão a `+0`, `37,5×`, zero *pity*)** | **Descartar** | Conflita frontalmente com evolução contínua e orçamento de poder de `DEC-008`. | `DEC-008` | `SRV-09`, `0x0816d65a` |
| **Bots autônomos (`DEC-011`), `Visual Theme Engine` (`DEC-023`), construção/aquisição territorial (`DEC-032`/`DEC-032.1`), `REA Studio` (`DEC-024`)** | **Desenvolver originalmente** | Ausentes no PW 1.2.6 (que possui apenas `World_house1..6` instanciado em `gs.conf`). | `DEC-011`, `DEC-023`, `DEC-024`, `DEC-032` | `F03`, `LAB-005E` |
| **Interna de `libtask.so` (`SRV-13`) e subsistema de áudio** | **Investigar posteriormente** *(apenas se necessário)* | Não bloqueiam o `Quest Engine` nem o vertical slice `0.1.0`; reavaliar somente se surgir necessidade específica. | Opcional pós-`0.1.0` | `SRV-13` (`PARTIAL_PROVEN`) |

---

## 3. Alinhamento com Decisões (`DEC-001` a `DEC-032.1`)

- **`DEC-001..DEC-030` (`APPROVED`):** integralmente preservadas sem alteração. O vertical slice de **`DEC-027`** permanece estritamente limitado ao escopo aprovado (`1` espécie e `1` classe jogáveis — com núcleo preparado para `3` espécies e `6` classes —, `1` cidade/região, `~10` criaturas/chefe, `5` habilidades, `10` missões, `10` bots, `30` tipos de item, níveis `1–10` sem teto conceitual, `HP/EP/IP`, `STR/AGI/INT/VIT`, terra/voo/natação, persistência local, interface clássica remasterizada e operação offline).
- **`DEC-031` *(monetização aprovada conceitualmente no chat; aguardando documentação no LOTE-004)*:** a arquitetura do `Economy Ledger` prevê trilha auditável de transações (conceito validado em `GShopLog → shoplog`), porém **nenhuma loja paga ou regra comercial entra no vertical slice `0.1.0`**, aguardando a formalização documental de `DEC-031` no `LOTE-004`.
- **`DEC-032` *(construção híbrida, em discussão)* e `DEC-032.1` *(aquisição territorial livre, preços fixos por m², identificação de proprietários, compra imediata e advertências sobre criaturas hostis)*:** tratadas exclusivamente como **pontos de extensão futuros no `World Engine` e `Economy Ledger`** (metadados de parcelas/proprietário por coordenada e consulta de risco de criaturas na região), **sem ampliar automaticamente o escopo da versão `0.1.0` (`DEC-027`)** e sem inventar regras ainda não aprovadas.

---

## 4. Arquitetura Modular Proposta para o REA

> **Separação rigorosa:** a arquitetura modular desacoplada é **`APPROVED`** (`DEC-025`); as tecnologias citadas (**Godot 4**, **C#/.NET**, **SQLite WAL**, **Python**, **TypeScript/React**) permanecem **`CANDIDATE / UNVALIDATED`** até aprovação de `PROTO-01..03`.

```mermaid
flowchart TB
    subgraph Apps["Camada de Apresentação e Ferramentas (Desacoplada)"]
        CLI["Cliente Godot 4 (CANDIDATE)\nRender, Input, UI Clássica Remasterizada"]
        VTE["Visual Theme Engine\n3 Temas Independentes + Perfis LOD"]
        STU["REA Studio (Web/API/CLI)\nEditores Declarativos + Content Validator"]
        SIM["Simulation Lab (Headless)\nTestes Determinísticos, Balanceamento, Bots"]
    end
    subgraph Core["Game Core (Núcleo Headless · C#/.NET CANDIDATE)"]
        ATTR["Attributes & Infinite Progression\nint64 / BigInteger · Curvas Versionadas"]
        COMB["Combat Engine\nMitigação, Acerto, Crítico, Camadas"]
        SKL["Skill Engine\nOrientado a Dados · Pray/Execute/Post"]
        FLT["Filter Engine\nEventos + UNIQUE/WEAK/MERGE"]
        INV["Inventory & Equipment Engine\nRefresh Ponto Fixo · Durabilidade/Reparo"]
        ECO["Economy Ledger\nPartidas Dobradas · Anti-Duplicação"]
        ASQ["AI, Spawn & Quest Engine\nFSM/BT/Utility AI · Spawners · Missões"]
        WLD["World Engine\nRegiões, Navegação, Hooks DEC-032"]
    end
    subgraph Infra["Persistência e Contratos"]
        CON["Contracts & Content Packs\nJSON/Manifestos Versionados + PRNG Determinístico"]
        SAV["Save Manager (SQLite WAL CANDIDATE)\nschema_version, Backups Atômicos, Migrações"]
    end
    CLI <--> VTE
    CLI <--> Core
    SIM <--> Core
    STU --> CON
    Core <--> CON
    Core <--> SAV
    ECO <--> SAV
```

| Módulo | Responsabilidade principal | Interfaces principais | Dependências |
|---|---|---|---|
| **`Game Core`** | Orquestração determinística de ticks, estado de sessão e validação autoritativa de comandos | `ICommandBus`, `IEventStream`, `ISimulationClock` | `Contracts`, `Save Manager` |
| **`Simulation Lab`** | Execução headless acelerada (sem GPU) para balanceamento, economia, IA e *stress tests* | `IScenarioRunner`, `IMetricsSink`, `IRngFactory` | `Game Core` |
| **Atributos & Progressão Ilimitada** | `STR/AGI/INT/VIT`, `HP/EP/IP`, XP/nível sem teto rígido (`int64`/`BigInteger`), curvas configuráveis | `IStatCalculator`, `IProgressionCurve` | `Contracts` |
| **`Combat Engine`** | Pipeline de dano, mitigação dependente de `L_atk`, acerto/esquiva assintóticos, crítico, camadas | `ICombatResolver`, `IDamagePipeline` | Atributos, `Filter Engine`, `IRngFactory` |
| **`Skill Engine`** | Execução orientada a dados (`Pray/Execute/Post`), custos, recargas, alcance e maestria | `ISkillExecutor`, `ICooldownTracker` | `Combat Engine`, `Filter Engine` |
| **`Filter Engine`** | Buffs, debuffs, efeitos periódicos e controle de ação com proteção contra reentrância | `IFilterManager` (`Add/Remove/Modify/ClearByMask/Tick`) | Atributos, `Combat Engine` |
| **`Inventory & Equipment Engine`** | Slots, ativação em ponto fixo, encaixes, evolução contínua, durabilidade e reparo | `IInventoryService`, `IEquipmentRefresher` | Atributos, `Economy Ledger` |
| **`Economy Ledger`** | Moedas, compras/vendas, leilão/trocas, sumidouros e *ledger* idempotente anti-duplicação | `ILedgerTransaction`, `IMarketService` | `Save Manager` |
| **`Save Manager`** | Persistência transacional (`SQLite WAL`), `schema_version`, backups atômicos e rollback | `ISaveRepository`, `IMigrationRunner` | `Contracts` |
| **`AI, Spawn & Quest Engine`** | Comportamento de criaturas/bots autônomos (`FSM/BT/Utility AI`), spawners e missões | `IAiDirector`, `ISpawnController`, `IQuestService` | `World Engine`, `Combat Engine` |
| **`World Engine`** | Mapa, setores/chunks, colisão/altura, zonas seguras e pontos de extensão territorial (`DEC-032.1`) | `IWorldSpatialIndex`, `IZoneQuery` | `Contracts` |
| **`Visual Theme Engine`** | Desacoplamento visual com 3 temas independentes, paletas, materiais e perfis adaptativos de LOD | `IThemeProvider`, `IQualityProfile` | `Contracts` |
| **`Cliente Godot`** | Entrada do jogador, renderização 3D (`GLB/KTX2`), animação, câmera e UI clássica remasterizada | Consome `ICommandBus` e `IEventStream` | `Game Core`, `Visual Theme Engine` |
| **`REA Studio`** | Criação/edição declarativa de conteúdo, validação de integridade (`Content Validator`) e exportação | API/CLI sobre `Contracts` | `Contracts`, `Simulation Lab` |

---

## 5. Planejamento dos Protótipos (`PROTO-01`, `PROTO-02`, `PROTO-03` × `TEC-01..TEC-12`)

> **Nenhum protótipo será iniciado neste lote.** Todos operam em branches/diretórios isolados e geram relatórios objetivos de aprovação ou rejeição.

| Protótipo | Testes `TEC-*` cobertos | Objetivo e Hipóteses | Escopo mínimo e Candidatos | Critérios de aceitação / Rejeição e Limites |
|---|---|---|---|---|
| **`PROTO-01` — `Game Core` + `Simulation Lab` headless** | **`TEC-01`..`TEC-04`** (precisão numérica, combate, progressão infinita, PRNG/bots) | Validar que o núcleo headless resolve combate, `filter_man`, `RefreshEquipment` e progressão de `L=1` até `L=10.000+` sem overflow nem regressão de desempenho. | C#/.NET (`CANDIDATE`), `int64`/`BigInteger`, `Xoshiro256**` com seed fixa, 10 bots sintéticos em 10.000 ticks headless. | **Aprova:** `0` overflows até `L=10.000`, 100% determinismo com mesma seed, `< 2 ms/tick` em 1 CPU / `< 256 MiB` RAM, 100% testes unitários/propriedade passando. **Rejeita:** divergência não determinística, overflow ou latência > `10 ms/tick`. |
| **`PROTO-02` — `Save Manager` (SQLite WAL) + `Economy Ledger`** | **`TEC-05`..`TEC-08`** (persistência local, transações anti-duplicação, migrações, rollback) | Validar atomicidade de trocas/leilão/inventário sob falhas simuladas e migração versionada sem perda silenciosa de progresso (`DEC-015`/`DEC-030`). | SQLite em modo `WAL` (`CANDIDATE`), tabela `schema_version`, *ledger* de partidas dobradas, 1.000 transações concorrentes/falhas injetadas. | **Aprova:** invariante de conservação monetária/itens (`soma_antes == soma_depois - taxas`) em 100% dos cenários de crash simulado, rollback íntegro de migração `v1→v2→v1`, `< 5 ms` p95 por commit. **Rejeita:** qualquer duplicação/perda de item ou corrupção de banco. |
| **`PROTO-03` — `Cliente Godot 4` + `Visual Theme Engine`** | **`TEC-09`..`TEC-12`** (renderização `GLB/KTX2`, troca de tema, orçamento de RAM/FPS em PC modesto e alvo mobile) | Validar integração desacoplada Godot 4 ↔ `Game Core`, carregamento progressivo de terreno, movimentação terra/voo/natação e troca de tema visual. | Godot 4 (`CANDIDATE`), cena mínima com 1 terreno, 1 personagem `GLB`, 10 entidades móveis, 2 perfis de qualidade (Modesto/Alto) e 2 temas sintéticos. | **Aprova:** `>= 60 FPS` (perfil Alto) e `>= 30 FPS` estável em perfil Modesto/Compatibility, `< 1,5 GiB` RAM, troca de tema sem recriar estado do `Game Core`. **Rejeita:** vazamento de memória, acoplamento de regras no GDScript ou falha de render em modo Compatibility. |

---

## 6. Planejamento da Primeira Versão Jogável (`DEC-027` + `DEC-028`/`DEC-029`)

### 6.1 Entregas incrementais alinhadas aos marcos da `DEC-027`

| Marco | Entregável principal | Caminho crítico (sequencial) | Atividades paralelizáveis | Checkpoint de saída |
|---|---|---|---|---|
| **`0.0.1` Fundação técnica** | Monorepo, `Contracts`, `PROTO-01` + `PROTO-02` aprovados, CI local | Contratos → `PROTO-01` → `PROTO-02` | Documentação `LOTE-004` e definição de schemas JSON | `PROTO-01/02` `PASSED` + testes automatizados verdes |
| **`0.0.2` Exploração e movimentação** | `PROTO-03` aprovado, `World Engine` (1 cidade + 1 região), movimento terra/voo/natação | `PROTO-03` → `World Engine` → integração Godot ↔ Core | Criação de assets sintéticos `GLB/KTX2` e `Visual Theme Engine` | Navegação fluida em 1 região com persistência de posição |
| **`0.0.3` Combate e progressão** | `Combat/Skill/Filter Engine`, `5` habilidades, `STR/AGI/INT/VIT`, `HP/EP/IP`, níveis `1–10` (sem teto) | `Filter Engine` → `Combat/Skill Engine` → UI de combate | `Inventory & Equipment Engine` (`30` itens) e testes no `Simulation Lab` | Combate ponta-a-ponta determinístico e validado |
| **`0.0.4` Mundo funcional** | `~10` criaturas + chefe, `10` missões, `10` bots autônomos offline, economia/reparo local | `AI/Spawn Engine` → `Quest Engine` → `Economy Ledger` | Balanceamento automatizado no `Simulation Lab` | Loop completo missão → combate → loot → reparo → save |
| **`0.1.0` Vertical slice jogável** | Integração completa, UI clássica remasterizada, `Save Manager` com backup/rollback, QA final | Integração → QA/Soak test offline → Empacotamento local | Manual operacional e validação de perfis de hardware modesto | Critérios `DEC-027` 100% verificados em modo offline |

### 6.2 Operação multi-IA e governança (`DEC-028` e `DEC-029`)
- **Prioridade fixa entre executores elegíveis (`DEC-029`):** **`Claude` → `Codex/ChatGPT` → `Gemini/Antigravity` → ferramentas/scripts locais** (com scripts determinísticos assumindo ~40% das tarefas repetitivas de build/test/validação).
- **Divisão sugerida por perfil:** `Architect/Reviewer` (Claude) para decisões críticas e revisão de contratos; `Developer/Test` (Codex/Antigravity) em worktrees isolados para módulos paralelos; scripts locais Python/dotnet para testes automatizados e validação de integridade.
- **Controles obrigatórios:** trocas de executor **somente em checkpoints persistidos**; franquias não expostas registradas como `UNKNOWN`; `PAUSED`/`STOPPED` persistentes (sem reinício automático em `STOPPED`); **automação integral via MCP permanece `BLOCKED`** no Codex não interativo (conforme evidência `LAB-004D`), mantendo operação **supervisionada**.

---

## 7. Preparação do `LOTE-004` (Documentação Sanitizada para o Repositório Oficial)

> **Nenhuma publicação ou alteração no repositório oficial foi realizada neste lote.** A tabela abaixo lista exclusivamente os artefatos **sanitizados** candidatos ao `LOTE-004` (excluindo `100%` de binários originais, VMDK, bancos de dados reais, credenciais, IPs/portas privadas, assets proprietários e dados pessoais).

| Documento / Artefato candidato ao `LOTE-004` | Origem privada | Tamanho (B) | Conteúdo / Finalidade sanitizada |
|---|---|---:|---|
| `LAB-005A-relatorio.md` | `Para o REA_registros\LAB-005A\` | `13.398` | Inventário inicial seguro e isolamento do laboratório |
| `LAB-005B-relatorio.md` | `Para o REA_registros\LAB-005B\` | `34.320` | Arquitetura estática do cliente `elementclient-126.exe` |
| `LAB-005C-relatorio.md` | `Para o REA_registros\LAB-005C\` | `39.885` | Estrutura de dados e tabelas estáticas (`elements.data`) |
| `LAB-005D-relatorio.md` + `PW126-CATALOGO-FORMULAS.md` | `Para o REA_registros\LAB-005D\` | `157.162` | Relatório D01–D09 + catálogo de referência de fórmulas cliente (`23` IDs / `24` classificações) |
| `LAB-005E-relatorio.md` + `PW126-CATALOGO-GRAFICO.md` | `Para o REA_registros\LAB-005E\` | `84.760` | Relatório E01–E07 + catálogo gráfico Angelica/D3D8 e proposta Godot 4 |
| `LAB-005F-relatorio.md` + `PW126-CATALOGO-UNIFICADO.md` | `Para o REA_registros\LAB-005F\` | `110.345` | Relatório F01–F07 + catálogo técnico unificado cliente+servidor (`SRV-01..16`) |
| `LAB-005G-relatorio.md` | `Para o REA_registros\LAB-005G\` | *(este doc)* | Consolidação geral, matriz de reaproveitamento, arquitetura, `PROTO-01..03` e plano `0.1.0` |
| **Manifesto de integridade sanitizado** | Derivado de D09/E07/F07 | — | Hashes SHA-256 dos relatórios/catálogos e evidências de texto permitidas (sem binários/dumps brutos) |
| **Lacunas documentais pendentes no `LOTE-004`** | `DEC-031`, `DEC-032`, `DEC-032.1`, `SRV-13` (`libtask.so`) | — | Formalização documental de `DEC-031` e `DEC-032` pelo responsável; registro de `SRV-13` como `PARTIAL_PROVEN` |

---

## 8. Conclusão Geral da Engenharia Reversa, Riscos e Proposta de Início

- **Conclusão geral:** a campanha `LAB-001` a `LAB-005G` atingiu seu objetivo técnico integralmente em modo *clean-room* offline e somente leitura (`15/16` `SRV-*` `PROVEN`, `1/16` `PARTIAL_PROVEN`, `100%` de integridade em todos os hashes auditados). O projeto possui agora base documental completa para iniciar a fundação técnica própria sem dependência de código ou ativos legados.
- **Riscos técnicos restantes:** (1) inflação numérica e balanceamento em progressão infinita (`DEC-006`); (2) contenção de escrita em SQLite sob simulação de bots; (3) desempenho em hardware modesto/mobile no Godot 4 (`DEC-025`); (4) crescimento prematuro de escopo antes do vertical slice `0.1.0` (`DEC-027`).
- **Proposta de próximo passo autorizado:**
  1. **Revisão e publicação do `LOTE-004`** (documentação sanitizada + formalização de `DEC-031`/`DEC-032` no repositório oficial, mediante sua autorização explícita).
  2. **Execução de `PROTO-01` (`Game Core` headless + `Simulation Lab`)** como primeiro marco técnico de validação (`TEC-01..TEC-04`), seguido de `PROTO-02` e `PROTO-03`.

> **Estado do `LAB-005G`:** **CONCLUÍDO**. Aguardando autorização explícita antes de iniciar a publicação do `LOTE-004` ou a implementação de **`PROTO-01`**.
