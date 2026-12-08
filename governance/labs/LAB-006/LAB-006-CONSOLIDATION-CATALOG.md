# Catálogo Consolidado Sanitizado — LAB-006 (`LAB-006A` a `LAB-006E-S1`)

- **Fonte:** `SRC-011` (`LOTE-006`, consolidado em `08/12/2026`).
- **Política de segurança e propriedade intelectual:** Este documento contém exclusivamente metadados, sínteses técnicas, classificações epistemológicas, reconciliações e referências sanitizadas. Nenhum binário original, cliente/servidor, disco virtual, banco de dados, credencial, IP privado operacional de credencial, dado pessoal ou captura bruta proprietária é incluído neste repositório.
- **Preservação histórica:** Todos os catálogos históricos `D01`–`D13`, matrizes originais do `LAB-006D` e registros do `LAB-006E` permanecem preservados integralmente no ambiente privado de laboratório; atualizações posteriores são registradas como adendos e referências cruzadas.

---

## 1. Inventário Consolidado dos 18 Laboratórios (`LAB-006A`–`LAB-006E-S1`)

| Registro | Escopo | Estado | Síntese Verificada |
|---|---|---|---|
| `LAB-006A` | Preparação e segurança da VM | `PROVEN` | Ambiente isolado Host-Only sem NAT/bridge/gateway, snapshots base preservados. |
| `LAB-006B` | Validação do servidor original | `PROVEN` | Ordem operacional dos `9` daemons via `/PWServer/server` (`logservice` → `gs`), porta `29000` (`version=10206`) validada em loopback/Host-Only. |
| `LAB-006C` | Validação funcional cliente + servidor (`C01–C10`) | `PROVEN` | Fluxo completo (login com conta dedicada de laboratório, criação, mundo, WASD/mouse, salto duplo, combate básico, reinício limpo `C10`, `0` conexões externas) e snapshot validado. |
| `LAB-006D01` | Login, criação e personalização | `CATALOGED` | Schema reutilizável `catalog_schema.json` v1.0.0, leitor `.pck`, fluxo de login e `facedata`. |
| `LAB-006D02` | Movimentação, câmera e física | `CATALOGED` | WASD/mouse, salto simples/duplo, câmera, natação, voo e estados de animação. |
| `LAB-006D03` | Interfaces (`interfaces.pck`) | `CATALOGED` | `358/358` arquivos DTF parseados, hierarquias de controles e propriedades de layout. |
| `LAB-006D04` | Atributos, fórmulas e progressão | `CATALOGED` | `List 71` (`8` classes), `List 77` (`150` níveis XP) e identificação da divergência `L=10` (`5.750` vs. `5.005` no `PROTO-04/04B`). |
| `LAB-006D05` | Combate, habilidades e efeitos | `PARTIAL` | `823` `SkillStub`s (`ElementSkill.dll`), `414/1.875` `.gfx` em amostra inicial, defeitos `Tiger Strike` (`* 2,2`) e `Rock Strike` (sem *slow*) no `PROTO-04B`. |
| `LAB-006D06` | Equipamentos e inventário | `CATALOGED` | Armas (`1.489`), armaduras (`1.036`), acessórios (`561`), durabilidade, refino, pedras e slots. |
| `LAB-006D07` | Criaturas, chefes, IA e spawns | `CATALOGED` | `2.550` criaturas (`List 38`), `293` políticas (`aipolicy.data`), `12.972` mob sets + `2.237` resource sets (`npcgen.data`), `PW-H03` (`HYPOTHESIS`). |
| `LAB-006D08` | NPCs, diálogos, serviços e missões | `PARTIAL` | `1.476` NPCs (`List 57`), `tasks.data` (`2.817` raízes / `7.992` nós), `SRV-13` (`libtask.so`) preservado como `PARTIAL`. |
| `LAB-006D09` | Mundo, mapas, terrenos, vegetação e navegação | `PARTIAL` | `35` diretórios cliente (`32` mapas, `189` `.t2bk`) vs. `43` servidor; `24.121` `.bmd` (posições `MOXB`); `100` SpeedTree `.spt` (árvores genéricas no `PROTO-04B` = `DEFECT`); cartografia `HYPOTHESIS`. |
| `LAB-006D10` | Economia, comércio, manufatura, leilão, Bolsa e Loja Premium | `PARTIAL` | `PW-F12..F16`, leilão (`10%/15%/20%`, comissão `5%`, estorno `50%`), Bolsa (`2%`, mult. `100`, teto `1M`), `1.879` receitas, `gshop.data` (`64` itens, `exactEOF=true`), `43` DTFs econômicos. |
| `LAB-006D11` | Sistemas sociais, grupos, guildas, guerra territorial, chat, correio, PvP e multiplayer | `PARTIAL` | `6/6` ELFs servidor revalidados por SHA-256, `gfactiond` (`758` símbolos), `BattleManager`/`PostOffice`, `56` DTFs sociais (`68` ocorrências em 7 categorias), PvP `0,25x`. |
| `LAB-006D12` | Persistência, DB, sessões, logs, backup, segurança, operação e sistemas restantes | `PARTIAL` | `24 + 4` tabelas WDB + MariaDB, `checkpoint_interval = 60 s`, escopo exato de `C10`, `1.357` arquivos de áudio, `54` DTFs restantes (`56` ocorrências em 5 categorias). |
| `LAB-006D13` | Consolidação final, reconciliação global e roteiro `LAB-007` | `COMPLETED` | **`124` funcionalidades** (`57 PROVEN`, `67 PARTIAL`, `0` promoções por inferência), `101/101` JSONs válidos, `190/190` evidências SHA-256 válidas (`0` ausentes, `0` mismatches), `16` reconciliações (`7 RESOLVED`, `5 PARTIALLY_RESOLVED`, `4 OPEN`). |
| `LAB-006E` | Validações complementares offline (`VAL-P0-01..03`) | `COMPLETED` | `1.874/1.875` `.gfx` (`99,95%`) parseados, `32/32` `.cld` (`MOXB`), grade `world` `11×8 = 88` setores, `852` texturas cartográficas (`352` tiles = `4`/bloco), `List 77` `150/150` revalidada. |
| `LAB-006E-S1` | Sessão ao vivo S1 (`VAL-P0-01` e `VAL-P0-03`) | `COMPLETED_WITH_CAVEAT` | `8/8` testes executados `PASS`, `0` conexões externas (`572` amostras), `6` marcos `M1–M6`, `world.trn2` `8.192 × 11.264 m`, `precinct.sev` comprovado, **ausência de auto-route no minimapa/mapa (`REC-17`)**, encerramento seguro (`VMState="poweroff"`). |

---

## 2. Estado Consolidado dos Bloqueadores P0

| ID | Bloqueador | Estado Atual | Fatos Comprovados e Limites Preservados | Impacto no `LAB-007` |
|---|---|---|---|---|
| **`VAL-P0-01`** | Colisões e navegação | **`LIVE_VALIDATED_PARTIAL`** | WASD/mouse, salto simples/duplo, colisão sólida `.bmd`/`.cld`, rampas, água e zonas seguras `precinct.sev` validados ao vivo; `32/32` `.cld` (`MOXB`) e grade `11×8 = 88` setores comprovados. **Pendentes:** estruturas internas completas dos hulls `.cld`/`.ecbsd`, formatos `movemap`/`airmap`/`watermap` e movimentação aérea (não testada em S1). | **Não bloqueia `L07-01` até `L07-04`.** |
| **`VAL-P0-02`** | Efeitos GFX | **`OFFLINE_RESOLVED`** | `1.875` arquivos inventariados; `1.874` parseados (`99,95%`); `1.846` conteúdos únicos (SHA-256); `10.226` elementos gráficos em `18` tipos (`14` conhecidos + **`4` desconhecidos**); `528` texturas, `29` modelos, `137` sons, `2` sub-GFX. **Fidelidade visual ainda não comprovada.** | **Não bloqueia a infraestrutura de conversão (`L07-01`).** |
| **`VAL-P0-03`** | Cartografia | **`PARTIALLY_RESOLVED`** | `6` marcos cartográficos (`M1–M6`) registrados; `world.trn2` comprovado em **`8.192 × 11.264 m`** (`88` setores de `1.024 m`, `352` tiles de `512 m`); orientação `+X = Leste`, `+Z = Norte`, `+Y = Altitude`, Norte fixo no topo, sem auto-route. **Offsets `X0 = 4000` e `Z0 = 5500` permanecem `HYPOTHESIS`.** | **Não bloqueia `L07-01` até `L07-05`;** resolver e validar transformação antes do `L07-06`. |

> **Pendências preservadas sem promoção indevida:** `SRV-13` (`libtask.so`, `PARTIAL`), exceções do multiplicador PvP `0,25x` (`OPEN`), `4` tipos GFX desconhecidos (`OPEN`), `PW-H03` (`HYPOTHESIS`), `SpeedTree` `.spt` (estratégia GLB + `.tbh`) e portais das `8` instâncias extras do servidor (`35` cliente vs. `43` servidor).

---

## 3. Reconciliações Globais e Ressalva de Governança da Sessão S1

### 3.1 Reconciliações de Destaque (`REC-01`–`REC-17`)
- **`List 77` (`REC-01` — `RESOLVED`):** `150/150` valores revalidados em `elements.data` (`L1 = 55`, `L10 = 5.750` vs. `5.005` `DEFECT` em `PROTO-04/04B`), incluindo o **platô armazenado de `1.750.000.000` entre os níveis `104` e `150`**. Diferencia-se explicitamente o **valor armazenado na tabela** do **comportamento efetivo de progressão** em runtime pós-nível 104 (não assumido como idêntico sem validação ao vivo).
- **`REC-11` (`RESOLVED` — verificado em fonte primária):** auditoria direta dos arquivos-fonte confirmou **`PW-F12`** (`repair_cost`, reparação) e **`PW-F13`** (`npc_sell_price`, venda NPC com durabilidade) em `PROTO-04` (`Main.gd L365–413, L739–742` + `Pw126Core.gd L256–266`) e em `PROTO-04B` (`Pw126Core.gd L256–266`, sem botões UI em `Stage2D_Playable.gd`), corrigindo `PW126-D10-002` de `MISSING` para `PARTIAL`; **`PW-F14`** (compra NPC em degraus `100`/`10`/`1`) e `List 40` permanecem `MISSING` em ambos.
- **Distinção de conjuntos de evidências (sem soma indevida):** os registros privados compreendem separadamente **`190` evidências históricas** verificadas por SHA-256 no catálogo `D13` (`0` ausentes, `0` divergências) e **`26` evidências** verificadas por SHA-256 na Sessão `S1` (`0` sobreposição verificada por **caminho normalizado** → `216` **caminhos distintos normalizados** em `D13 ∪ S1`, sem declarar `216` conteúdos únicos por SHA-256; além das `27` do `LAB-006E`).
- **`REC-12` e `REC-13` (`RESOLVED`):** deduplicação de interfaces (`56` DTFs sociais únicos vs. `68` ocorrências em 7 categorias = `12` híbridos; `54` DTFs restantes únicos vs. `56` ocorrências = `2` híbridos).
- **`REC-16` (`RESOLVED`):** `max_player_num = 6000` é limite configurado; capacidade comprovada ao vivo é `1` conta isolada.
- **`REC-17` (`RESOLVED`):** confirmada ao vivo na Sessão S1 a **ausência de movimentação automática por clique no minimapa e no mapa mundial (`M`) no PW 1.2.6**.
  - **No `PW Reference`:** preservar o comportamento original (sem auto-route por clique no mapa/minimapa).
  - **No `REA`:** preservar a **movimentação pelo minimapa** como requisito de evolução do REA; manter a **movimentação automática pelo mapa mundial** como **`PROPOSAL`** (não aprovada automaticamente).
- Demais reconciliações (`REC-03` `Tiger Strike *2.2` = `DEFECT`, `REC-04` `Rock Strike` sem *slow* = `DEFECT`, `REC-05` `PW-H03` = tabela `List 38`, `REC-07` `SpeedTree` genérico = `DEFECT`) mantêm separação estrita entre **comportamento original**, **defeitos dos protótipos** e **divergências intencionais do REA**.

### 3.2 Ressalva de Governança — Sessão S1 (Registro Transparente)
- **Janela monitorada (`s1_live_monitor.log`):** `12:45:28`–`13:30:04` (**`44 minutos e 36 segundos`**).
- **Regra prevista:** checkpoint operacional após `20` minutos de sessão.
- **Resultado da auditoria:** **não há evidência de checkpoint intermediário nem de autorização complementar registrada aos 20 minutos** durante a execução interativa conduzida pelo usuário (o usuário encerrou e retornou com os resultados às `13:29:49`, seguido de encerramento seguro imediato da VM). A ausência dessa evidência fica registrada explicitamente como **lacuna de governança operacional**, sem justificativas inventadas.

---

## 4. Preparação do `LAB-007` (Proposta — NÃO Iniciado)

- **Região piloto tecnicamente viável (candidata, não aprovada como escopo definitivo):** **Cidade das Espadas / Estalagem Pengcheng** (setores contíguos do mapa `world`: terreno multi-bloco, muralhas `.bmd`/`.cld`, vegetação, lago em `M4`, zona segura `precinct.sev` em `M6.1`, NPCs e criaturas iniciais).
- **Sequência proposta (`L07-01` a `L07-10`, nenhum lote executado):**
  1. `L07-01`: Infraestrutura de conversão reproduzível (cache SHA-256, checkpoints) — pré-req: `LAB-006D13`/`E`.
  2. `L07-02`: Formatos intermediários (IR) e exportadores (`elements.data` com `List 77` corrigida, `tasks`, `gshop`, `npcgen`, `aipolicy`) — dep: `L07-01`.
  3. `L07-03`: Game Core de Referência (`C#/.NET` + `SQLite WAL` + `EconomyLedger` + `RANMAR` + fórmulas `PW-F`/`SRV`) — dep: `L07-02`.
  4. `L07-04`: Renderização base, terreno `.t2bk`/`.t2mk`/`.t2lm`, `.bmd`+`.cld` e vegetação GLB+`.tbh` na região piloto — dep: `L07-01`, `L07-03`.
  5. `L07-05`: Personagens (`.ski`/`.smd`/`.bon`/`.stck`), movimentação, câmera e física (resolver voo/hulls avançados) — dep: `L07-04`.
  6. `L07-06`: Interfaces DTF → Godot `Control`, HUD e cartografia calibrada (**pré-requisito obrigatório: resolver offsets `X0/Z0` de `VAL-P0-03` antes de iniciar**) — dep: `L07-04`.
  7. `L07-07`: Combate, `SkillStub`s reais (corrigindo `Tiger`/`Rock Strike`), VFX `.gfx`, equipamentos e inventário — dep: `L07-03`, `L07-05`, `L07-06`.
  8. `L07-08`: Criaturas, IA (`8` modos + `aipolicy`), NPCs (`talk_proc`) e missões piloto (sessão S2 recomendada para `SRV-13`) — dep: `L07-07`.
  9. `L07-09`: Economia, sistemas sociais base, áudio (`1.357` arquivos) e persistência/backup `VACUUM INTO` (sessão S3 recomendada) — dep: `L07-03`, `L07-06`.
  10. `L07-10`: Expansão automatizada (`88` setores `world` / `32` mapas / instâncias) e validação comparativa final (Gate `PW Reference` com aprovação manual do usuário).
