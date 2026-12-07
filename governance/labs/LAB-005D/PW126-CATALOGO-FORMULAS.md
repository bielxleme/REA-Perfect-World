# Catálogo Consolidado de Mecânicas e Fórmulas — Perfect World 1.2.6 (`LAB-005D`)

**Data de consolidação:** 2026-12-06  
**Escopo:** Síntese integral e deduplicada de **D01 a D08** (incluindo **D03-B** `ElementSkill.dll` e a correção pontual de **D06**), baseada exclusivamente em análise estática de `elementclient-126.exe`, `ElementSkill.dll`, `elements.data` e `tasks.data`.  
**Separação documental:** Este catálogo é um **documento de referência histórica do cliente legado 1.2.6**, mantido estritamente separado do `FORMULA_CATALOG.md` oficial do projeto `REA-Perfect-World` (nenhuma decisão ou fórmula do repositório oficial foi modificada).

---

## 1. Taxonomia de classificação e totais deduplicados

| Classe | Código | Definição | Total único |
|---|---|---|---:|
| **1. Fórmulas comprovadas no cliente** | `CLIENT_PROVEN` | Lógica executada em `elementclient-126.exe` ou `ElementSkill.dll` com efeito funcional real (pré-validação, temporização, chaveamento, seleção de faixas). | **`12`** (`PW-F05..F10`, `PW-F17..F21`, `PW-F22a`) |
| **2. Fórmulas de interface e pré-visualização** | `UI_PREVIEW` | Cálculos aritméticos exatos no cliente destinados à exibição/tooltip/preview (a liquidação final depende do servidor). | **`11`** (`PW-F01..F04`, `PW-F11..F16`, `PW-F22b`, `PW-F23`) |
| **3. Tabelas e parâmetros estáticos** | `STATIC_TABLE` | Tabelas empíricas e distribuições normalizadas em `elements.data`, `tasks.data` e `ElementSkill.dll`. | **`11`** (`PW-T01..T11`) |
| **4. Aproximações e hipóteses** | `APPROX_HYPOTHESIS` | Semântica de colunas sem consumidor no cliente ou padrões empíricos sem fórmula fechada no binário. | **`3`** (`PW-H01..H03`) |
| **5. Regras pendentes no servidor (`LAB-005F`)** | `SERVER_PENDING` | Mecânicas confirmadamente ausentes no cliente e delegadas ao servidor (`gs` / `gdeliveryd` / `gamedbd`). | **`16`** (`SRV-01..SRV-16`) |

> **Totais deduplicados do `LAB-005D`:** **23 fórmulas únicas** (`12` `CLIENT_PROVEN` + `11` `UI_PREVIEW`; 5 duplicidades entre D01/D02 e D04/D08 foram eliminadas), **11 tabelas estáticas**, **3 hipóteses**, **16 pendências para `LAB-005F`**, **37 artefatos de evidência** com `100%` (37/37) dos hashes SHA-256 revalidados.

---

## 2. Catálogo de Fórmulas Únicas (`PW-F01` a `PW-F23`)

### 2.1 Combate e atributos do personagem (D01 / D02)

#### `PW-F01` — Redução percentual de dano por defesa (Física e 5 Mágicas)
- **Classe:** `UI_PREVIEW` · **Categoria:** Combate / Defesa · **Confiança:** `HIGH`
- **Expressão:**
  $$R_{\text{UI}}(D, L) = \min\!\left(90,\; \operatorname{trunc}\!\left(\frac{100 \cdot D}{D + 40L - 25}\right)\right)\%$$
- **Variáveis e unidades:** $D \in \mathbb{Z}$ = defesa em `ROLEEXTPROP` (`+0x88` física; `+0x74..+0x84` Metal, Madeira, Água, Fogo, Terra); $L \in \mathbb{Z}_{\ge 1}$ = nível do personagem (`[EBP+0x00]`). Resultado em `%` inteiro.
- **Condições, arredondamento e extremos:** divisão inteira com sinal `CDQ; IDIV` (truncamento para zero); teto explícito `0x5a = 90%`. Para $L \ge 1, D \ge 0$, denominador $\ge 15 > 0$.
- **Exemplos validados:** $(L=1, D=15) \Rightarrow 50\%$; $(L=50, D=1975) \Rightarrow 50\%$; $(L=100, D=50000) \Rightarrow \min(90, 92) = 90\%$.
- **Evidência:** `elementclient-126.exe` `0x004b9c7b..0x004b9ee3` (6 ocorrências); `lab005d-exact-formulas.json`, `lab005d-d02-details.json`.
- **REA (`DEC-007` / `FML-011`):** mesma família hiperbólica $D/(D+K)$ com $K(L)=40L-25$ e teto `90%`. **Compatível como referência empírica** (não substitui `DEC-007`).

#### `PW-F02` — Taxa de acerto crítico (`CECHostPlayer::GetCritRate`)
- **Classe:** `UI_PREVIEW` · **Categoria:** Combate / Atributos · **Confiança:** `HIGH`
- **Expressão:**
  $$\text{Crit}(\%) = \text{ClassConfig}[p].\text{crit\_rate} + \left\lfloor (100 \cdot \text{AGI}) \cdot 0{,}0005 + 0{,}001 \right\rfloor + \sum_{i \in \text{Equip}} B_i + \sum_{s \in \text{Sets}} B_s$$
- **Variáveis e constantes:** $p \in \{0..7\}$ (base `1%`, ou `2%` para `p=2` Monge em `List 71 +0x70`); $\text{AGI}$ (`[EBP+0x474]`); constantes `0x0083f5bc = 0.0005f` e `0x0083dea8 = 0.001f`; $B_i$ via `0x00488880`; $B_s$ deduplicado por `suiteId` via `0x0048ae90`.
- **Arredondamento e limites:** `_ftol` (`0x00800b14`) após epsilon `+0.001f` (evita erro binário em múltiplos de `20`); sem teto explícito no cliente.
- **Exemplos validados:** WR (`1%`), `AGI=19` $\Rightarrow 1\%$; WR, `AGI=20` $\Rightarrow 2\%$; Arqueiro, `AGI=300` $\Rightarrow 16\%$; Monge (`2%`), `AGI=100` $\Rightarrow 7\%$.
- **Evidência:** `0x0045d240..0x0045d42c`, `0x00488880`, `0x0048ae90`; `lab005d-exact-formulas.json`, `lab005d-class-and-exp-tables.json`.
- **REA (`DEC-007` / `FML-013`):** **Divergente** — legado é linear em degraus (`+1% / 20 AGI`) sem assíntota; REA usa curva assintótica saturante compatível com progressão infinita.

#### `PW-F03` — Intervalo de ataque e ataques por segundo (`APS`)
- **Classe:** `UI_PREVIEW` · **Categoria:** Combate / Velocidade · **Confiança:** `HIGH`
- **Expressão:**
  $$\Delta t(t) = 0{,}05 \cdot t\;\text{s}, \qquad \text{APS}(t) = \begin{cases} 0, & t = 0 \\ \dfrac{1{,}0}{0{,}05 \cdot t} = \dfrac{20{,}0}{t}\;\text{atk/s}, & t \ne 0 \end{cases}$$
- **Variáveis e constantes:** $t \in \mathbb{Z}_{\ge 0}$ em ticks de `50 ms` (`ROLEEXTPROP[+0x3c]`, `CECIvtrWeapon[+0xd0]`); constantes `0x0083f374 = 0.05f`, `0x0083dbc0 = 1.0f`.
- **Arredondamento e extremos:** guarda explícita contra $t = 0$; `float32`/x87 formatado em `%4.2f`.
- **Exemplos validados:** $t=20 \Rightarrow 1{,}00\text{ s} / 1{,}00\text{ atk/s}$; $t=16 \Rightarrow 0{,}80\text{ s} / 1{,}25\text{ atk/s}$; $t=4 \Rightarrow 0{,}20\text{ s} / 5{,}00\text{ atk/s}$.
- **Evidência:** `0x004b9b14`, `0x00493716`, `0x00488fa3`; `lab005d-d02-details.json`.
- **REA (`DEC-007` / `FML-015`):** **Divergente** — legado é quantizado por tick de `50 ms`; REA usa curva contínua assintótica.

#### `PW-F04` — Preview de distribuição de pontos primários
- **Classe:** `UI_PREVIEW` · **Categoria:** Atributos / UI · **Confiança:** `HIGH`
- **Expressão:** $\text{Stat}_{\text{ui}} = \text{Stat}_{\text{srv}} + \Delta_k$ ($k \in \{\text{VIT, INT, STR, AGI}\}$); $\text{Livres}_{\text{ui}} = \text{Livres}_{\text{srv}} - \sum \Delta_k$.
- **Condições e exemplos:** $\Delta_k \ge 0$, $\sum \Delta_k \le \text{Livres}_{\text{srv}}$. Ex.: `VIT=50, Δ=5, Livres=10` $\Rightarrow$ exibe `55` e `5` livres.
- **Evidência:** `0x004b9a17..0x004b9acb`; `lab005d-exact-formulas.json`.
- **REA (`DEC-005`):** **Alinhado** na base de 4 atributos (`STR`, `AGI`, `INT`, `VIT`).

---

### 2.2 Habilidades, tempos e `ElementSkill.dll` (D03 / D03-B)

#### `PW-F05` — Atualização de recarga e canalização (`CECSkill::Tick`)
- **Classe:** `CLIENT_PROVEN` · **Categoria:** Habilidades / Temporização · **Confiança:** `HIGH`
- **Expressão:**
  $$C_{\text{cool}}(t + \Delta t) = \max(0,\; C_{\text{cool}}(t) - \Delta t_{\text{ms}}), \qquad C_{\text{chg}}(t + \Delta t) = \min(C_{\text{chg,max}},\; C_{\text{chg}}(t) + \Delta t_{\text{ms}})$$
- **Variáveis e unidades:** $\Delta t_{\text{ms}}$ = frame tick (`[g_pGame+0x420]`); contadores em milissegundos (`CECSkill +0x10..+0x24`).
- **Exemplos validados:** `CoolMax=6000 ms`, $\Delta t = 150\text{ ms} \Rightarrow 5850\text{ ms}$ (`m_bCooling=1`); após `6000 ms` $\Rightarrow 0$ (`m_bCooling=0`).
- **Evidência:** `0x0049f7f0..0x0049f843`; `lab005d-d03-cast-buffs.json`.
- **REA (`DEC-009` / `FML-022`):** **Compatível** como temporizador cliente; redução de recarga por maestria (`FML-022`) é extensão do REA.

#### `PW-F06` — Velocidade de interpolação de deslocamento em habilidade
- **Classe:** `CLIENT_PROVEN` · **Categoria:** Habilidades / Movimento visual · **Confiança:** `HIGH`
- **Expressão:** $v_{\text{dash}} = \dfrac{1300{,}0 \cdot \sqrt{\Delta x^2 + \Delta y^2 + \Delta z^2}}{\text{GetExecuteTime}(\text{id}, \text{lvl})}$
- **Variáveis e constantes:** distância euclidiana em metros; `GetExecuteTime` em ms; constante `0x0083f188 = 1300.0f` (`1.3×` em m/s convertendo ms).
- **Exemplo validado:** $d=10\text{ m}, T_{\text{exec}}=1000\text{ ms} \Rightarrow v_{\text{dash}} = 13{,}0\text{ m/s}$.
- **Evidência:** `0x00445448..0x0044549c`; `lab005d-d03-deepdive.json`.
- **REA (`DEC-009`):** Detalhe de apresentação/interpolação cliente; neutro frente à arquitetura do REA.

#### `PW-F07` — Taxa de reprodução de animação de habilidade
- **Classe:** `CLIENT_PROVEN` · **Categoria:** Habilidades / Animação · **Confiança:** `HIGH`
- **Expressão:** $\text{rate}_{\text{anim}} = \dfrac{T_{\text{anim}}}{\text{GetExecuteTime}(\text{id}, 0)} \cdot \text{baseRate} \cdot 1{,}2$
- **Constante e exemplo:** `0x0083f17c = 1.2f`; $T_{\text{anim}}=1000\text{ ms}, T_{\text{exec}}=1200\text{ ms}, \text{baseRate}=1{,}0 \Rightarrow 1{,}0$.
- **Evidência:** `0x0046f5f1..0x0046f632`; `lab005d-d03-deepdive.json`.
- **REA (`DEC-009`):** Detalhe de sincronização visual cliente.

#### `PW-F08` — Alcance efetivo de conjuração (`GNET::Skill::GetPrayRange`)
- **Classe:** `CLIENT_PROVEN` · **Categoria:** Habilidades / Alcance · **Confiança:** `HIGH`
- **Expressão:** para `type ∈ {1, 3}` com `is_melee_adjust != 0` (`stub+0x51`):
  $$R_{\text{eff}}(r) = \begin{cases} r - 1{,}0, & \text{se } 0{,}3 \cdot r \ge 1{,}0 \;(r \ge 3{,}333\text{ m}) \\ 0{,}7 \cdot r, & \text{se } 0{,}3 \cdot r < 1{,}0 \end{cases}$$
  Retorna `-1.0f` para `type ∉ {1, 3, 8}` e `range_type ∈ {2, 5}` (próprio/AOE centrada).
- **Exemplos validados:** $r=2{,}0\text{ m} \Rightarrow 1{,}4\text{ m}$; $r=5{,}0\text{ m} \Rightarrow 4{,}0\text{ m}$; $r=20{,}0\text{ m} \Rightarrow 19{,}0\text{ m}$.
- **Evidência:** `ElementSkill.dll` `0x1000184f`; `lab005d-d03b-skillstub-audit.json`.
- **REA (`DEC-009`):** Boa prática de margem anti-latência cliente-servidor.

#### `PW-F09` — Validação de cultivo e ramo Imortal/Demônio (`ElementSkill::LearnCondition`)
- **Classe:** `CLIENT_PROVEN` · **Categoria:** Habilidades / Progressão · **Confiança:** `HIGH`
- **Expressão:** $\text{req.rank} \ge \text{stub.rank} \;\land\; \left(\lfloor 0{,}1\cdot \text{stub.rank}\rfloor = 0 \;\lor\; \lfloor 0{,}1\cdot \text{stub.rank}\rfloor = \lfloor 0{,}1\cdot \text{req.rank}\rfloor\right)$
- **Constante e extremos:** `0x100500a0 = 0.1` (`double`); falha retorna erro `7`. Faixas: `0..9` (base), `20..22` (Imortal), `30..32` (Demônio).
- **Exemplos validados:** `stub=20, req=21` $\Rightarrow \text{OK}$; `stub=20, req=30` $\Rightarrow$ erro `7`.
- **Evidência:** `ElementSkill.dll` `0x1000105b..0x1000109b`; `lab005d-d03b-dll-deepdive.json`, `lab005d-d03b-samples-tables.json`.
- **REA (`DEC-009`):** Específica do sistema de cultivo legado; no REA é substituída por árvores/especializações orientadas a dados.

#### `PW-F10` — Chaveamento de efeitos visuais (`VisibleState::Query`)
- **Classe:** `CLIENT_PROVEN` · **Categoria:** Buffs / Estados visuais · **Confiança:** `HIGH`
- **Expressão:** $\text{key}(\text{prof}, \text{bit}) = \begin{cases} \text{bit}, & 0 \le \text{bit} \le 23 \\ \text{bit} + (\text{prof} + 1)\cdot 100, & 24 \le \text{bit} \le 31 \end{cases}$
- **Exemplos validados:** `bit=10` $\Rightarrow 10$; `bit=25, prof=4` $\Rightarrow 525$.
- **Evidência:** `ElementSkill.dll` `0x100040fb` (mapa `0x1007ecb0`); `lab005d-d03b-dll-deepdive.json`.
- **REA (`DEC-009`):** Compatível como indexação de VFX, mas limitada a 32 bits no legado.

---

### 2.3 Equipamentos, durabilidade, preços, leilão e Bolsa de Ouro (D04 / D08)

#### `PW-F11` — Escala de durabilidade na UI (`CECIvtrEquip`)
- **Classe:** `UI_PREVIEW` · **Categoria:** Equipamentos / Durabilidade · **Confiança:** `HIGH`
- **Expressão:** $\text{Dur}_{\text{UI}}(d) = \left\lfloor \dfrac{d + 99}{100} \right\rfloor = \left\lceil \dfrac{d}{100} \right\rceil \quad (d \ge 0)$
- **Detalhes:** durabilidade interna em centésimos (`1/100`), divisão por constante mágica `0x51eb851f`, `SAR EDX, 5`.
- **Exemplos validados:** $d=0 \Rightarrow 0$; $d=1 \Rightarrow 1$; $d=100 \Rightarrow 1$; $d=15000 \Rightarrow 150$.
- **Evidência:** `0x00488480`; `lab005d-d04-equip-deepdive.json`.
- **REA (`DEC-008`):** Compatível (convenção de representação decimal inteira).

#### `PW-F12` — Custo de reparação de equipamento (`GetRawRepairCost` + `GetRepairCost`)
- **Classe:** `UI_PREVIEW` · **Categoria:** Equipamentos / Economia · **Confiança:** `HIGH` *(unifica D04 `F-D04-2` e D08 `F-D08-3`)*
- **Expressão:**
  $$\text{Raw}(d, D, F) = \begin{cases} F, & d = 0 \\ \dfrac{D - d}{D}\cdot F, & 0 < d < D \\ 0, & d \ge D \lor D \le 0 \end{cases}, \qquad C_{\text{rep}} = \begin{cases} 0, & D = 0 \lor d = D \\ \max(1,\; \operatorname{trunc}(\text{Raw})), & \text{caso contrário} \end{cases}$$
- **Variáveis:** $d = \text{m\_iCurEndurance}$ (`+0x64`), $D = \text{m\_iMaxEndurance}$ (`+0x68`), $F = \text{m\_iRepairFee}$ (`+0x6c`).
- **Exemplos validados ($D=10000, F=5000$):** $d=10000 \Rightarrow 0$; $d=5000 \Rightarrow 2500$; $d=9999 \Rightarrow \max(1, 0) = 1$; $d=0 \Rightarrow 5000$.
- **Evidência:** `0x004884f0` (`slot 19`, float bruto) e `0x004884c0` (`slot 20`, piso `1` moeda); `lab005d-d04-equip-deepdive.json`, `lab005d-d08-client-math.txt`.
- **REA (`DEC-008` / `DEC-015`):** **Compatível** como sumidouro proporcional de moedas (`S_t` em `FML-053`).

#### `PW-F13` — Preço de venda de equipamento para NPC ajustado por durabilidade
- **Classe:** `UI_PREVIEW` · **Categoria:** Equipamentos / Comércio NPC · **Confiança:** `HIGH` *(unifica D04 `F-D04-3` e D08 `F-D08-2`)*
- **Expressão (para `m_iScaleType == 2`):**
  $$P_{\text{venda}} = \begin{cases} \operatorname{trunc}\!\left(\dfrac{d}{D} \cdot s \cdot (P_{\text{unit}} \cdot Q) + 0{,}5\right), & D \ne 0 \land d \ne D \\ \operatorname{trunc}\!\left(s \cdot (P_{\text{unit}} \cdot Q) + 0{,}5\right), & \text{caso contrário} \end{cases}$$
- **Constante e exemplos ($P_{\text{unit}}\cdot Q = 1000, s=1{,}0, D=10000$):** `0x0083d834 = 0.5f`; $d=10000 \Rightarrow 1000$; $d=5000 \Rightarrow 500$; $d=0 \Rightarrow 0$.
- **Evidência:** `0x00488530..0x00488598`; `lab005d-d04-equip-deepdive.json`, `lab005d-d08-exact-econ.txt`.
- **REA (`DEC-015`):** Referência útil para depreciação por desgaste em vendas a NPC.

#### `PW-F14` — Arredondamento comercial de compra em NPC (`CECIvtrItem::GetScaledPrice`)
- **Classe:** `UI_PREVIEW` · **Categoria:** Economia / Comércio NPC · **Confiança:** `HIGH`
- **Expressão (para `m_iScaleType == 1`):** com $p_0 = \operatorname{trunc}(P_{\text{shop}}\cdot s + 0{,}5)$:
  $$P_{\text{tot}} = Q \cdot \begin{cases} 100 \cdot \lceil p_0 / 100 \rceil, & p_0 \ge 1.000 \\ 10 \cdot \lceil p_0 / 10 \rceil, & 100 \le p_0 < 1.000 \\ p_0, & p_0 < 100 \end{cases}$$
- **Exemplos validados:** $P_{\text{shop}}=1234, s=1{,}0, Q=3 \Rightarrow 1300 \times 3 = 3900$; $P_{\text{shop}}=123, s=1{,}0, Q=2 \Rightarrow 130 \times 2 = 260$.
- **Evidência:** `0x0048ebe0`, `0x0048e9d0..0x0048ea4f`; `lab005d-d08-exact-econ.txt`, `lab005d-d08-constants.txt`.
- **REA (`DEC-015` / `FML-051..052`):** Legado usa preços estáticos com arredondamento fixo; REA prevê preços dinâmicos por oferta/demanda.

#### `PW-F15` — Depósito de listagem no Leilão (`CDlgAuctionSellList`)
- **Classe:** `UI_PREVIEW` · **Categoria:** Economia / Leilão · **Confiança:** `HIGH`
- **Expressão:** $V = \min(P_{\text{unit}}\cdot Q,\; 200.000.000)$, $\;D(h) = \max\!\left(500,\; \lfloor r(h)\cdot V \rfloor\right)$ com $r(8\text{h}) = 10\%$, $r(16\text{h}) = 15\%$, $r(24\text{h}) = 20\%$.
- **Constantes:** teto `0xbebc200 = 200.000.000`; piso `0x1f4 = 500`; divisões inteiras 64-bit (`_allmul`/`_alldiv`).
- **Exemplos validados:** $V=100.000 \Rightarrow 10.000$ (8h), $15.000$ (16h), $20.000$ (24h); $V=1.000$ (8h) $\Rightarrow \max(500, 100) = 500$.
- **Evidência:** `0x004ad121..0x004ad1b2`; `lab005d-d08-constants.txt`.
- **REA (`DEC-015` / `FML-059..060`):** **Compatível** como taxa/custo de transação configurável no Economy Engine.

#### `PW-F16` — Taxa da Bolsa de Ouro (`CDlgGoldTrade`)
- **Classe:** `UI_PREVIEW` · **Categoria:** Economia / Câmbio · **Confiança:** `HIGH`
- **Expressão:** $\text{Taxa}_{\text{GT}} = \operatorname{trunc}\!\left(0{,}02 \cdot (\text{Preço} \cdot Q)\right)$, sujeito a $\text{Preço} \equiv 0 \pmod{100}$ e $\text{Preço} \le 1.000.000$.
- **Constantes e exemplo:** `double [0x00844ca8] = 0.02000000`, `0x64 = 100`, `0xf4240 = 1.000.000`. Ordem de `500.000` $\Rightarrow$ taxa `10.000`.
- **Evidência:** `0x004c9eea..0x004c9f00`, `0x004ca504..0x004ca51c`; `lab005d-d08-exact-econ.txt`, `lab005d-d08-constants.txt`.
- **REA (`DEC-015` / `FML-060`):** **Compatível** como sumidouro transacional (`T = 2%`).

---

### 2.4 Missões e recompensas (D07)

#### `PW-F17` — Seleção de recompensa por razão de tempo (`AWARD_RATIO_SCALE`)
- **Classe:** `CLIENT_PROVEN` · **Categoria:** Missões / Recompensas · **Confiança:** `HIGH`
- **Expressão:** $\rho = \dfrac{t_{\text{cur}} - t_{\text{start}}}{T_{\text{lim}}}$ ($T_{\text{lim}} \ne 0$, disco `+0x4d`); seleciona $i^* = \min\{i \mid \rho \le \text{ratios}[i]\}$.
- **Exemplo validado:** $T_{\text{lim}}=600\text{ s}$, `ratios=[0.50, 0.80, 1.00]`; $\Delta t=240\text{ s} \Rightarrow \rho=0{,}40 \Rightarrow$ patamar `0`.
- **Evidência:** `0x0062a3a0..0x0062a431`, `0x0062c326..0x0062c3b4`; `lab005d-d07-task-consumers.json`.
- **REA (`DEC-014` / `FML-046..047`):** Referência útil para bônus de desempenho/urgência (`Mu`).

#### `PW-F18` — Seleção de recompensa por quantidade de itens (`AWARD_ITEMS_SCALE`)
- **Classe:** `CLIENT_PROVEN` · **Categoria:** Missões / Recompensas · **Confiança:** `HIGH`
- **Expressão:** $i^* = \min\{i \mid q(\text{item\_id}) \ge \text{counts}[i]\}$.
- **Exemplo validado:** `counts=[10, 5, 1]`, $q=7 \Rightarrow$ patamar `1`. *(Implementado no binário; `0` ocorrências em `tasks.data` 1.2.6.)*
- **Evidência:** `0x0062a440`, `0x0062c3b7..0x0062c41a`; `lab005d-d07-task-consumers.json`.
- **REA (`DEC-014`):** Compatível com missões de entrega escalonada.

#### `PW-F19` — Multiplicador proporcional de recompensa de missão
- **Classe:** `CLIENT_PROVEN` · **Categoria:** Missões / Recompensas · **Confiança:** `HIGH`
- **Expressão:** $R_{\text{out}} = M \cdot R_{\text{base}}$ ($R \in \{\text{Gold, EXP, SP}\}$), onde $M = \sum q_j$ (itens entregues se `method==2` ou abates/itens se `method==1`) quando `[ATaskTempl+0x1ee] == 1`; caso contrário $M = 1$.
- **Exemplo validado:** `EXP_base=500, Gold_base=100, M=12` $\Rightarrow \text{EXP}=6.000,\; \text{Gold}=1.200$.
- **Evidência:** `0x0062bf36..0x0062c05c`; `lab005d-d07-award-details.txt`.
- **REA (`DEC-014`):** Compatível com entregas em lote.

#### `PW-F20` — Teto de nível para coeficiente de recompensa de missão (`m_bUseLevCo`)
- **Classe:** `CLIENT_PROVEN` · **Categoria:** Missões / Progressão · **Confiança:** `HIGH`
- **Expressão:** $L_{\text{eff}} = \min(L_{\text{jogador}}, 150)$ quando `AWARD_DATA.m_bUseLevCo (+0x41) != 0`.
- **Exemplo validado:** $L=160 \Rightarrow L_{\text{eff}}=150$ (`CMP EAX, 0x96`).
- **Evidência:** `0x0062bf60..0x0062bf87`; `lab005d-d07-award-details.txt`.
- **REA (`DEC-006` / `DEC-014`):** **Incompatível** com níveis ilimitados do REA devido ao teto rígido em `150`.

#### `PW-F21` — Pré-verificação de slots livres para recompensa em itens (`AWARD_ITEMS_CAND`)
- **Classe:** `CLIENT_PROVEN` · **Categoria:** Missões / Inventário · **Confiança:** `HIGH`
- **Expressão:** $\text{slots} = \text{m\_ulAwardCmn/TskItems}$ se `m_bRandChoose == 0`; senão $\sum [p_j \ge 1{,}0] + 1$ (constante `0x0083dbc0 = 1.0f`).
- **Exemplo validado:** `m_bRandChoose=1`, 2 itens garantidos (`p=1.0`) + 3 probabilísticos (`p=0.33`) $\Rightarrow 2 + 1 = 3$ slots.
- **Evidência:** `0x00629e3d..0x00629ef8`; `lab005d-d07-award-details.txt`.
- **REA (`DEC-014`):** Boa prática de integridade de inventário antes da entrega.

---

### 2.5 Polinômios de `ElementSkill.dll` e lookup de XP (D03-B / D05)

#### `PW-F22` — Polinômios por nível de habilidade em `ElementSkill.dll` (`PW-F22a` / `PW-F22b`)
- **Classe:** `PW-F22a` = `CLIENT_PROVEN` (`GetMpcost`, `GetCoolingTime`); `PW-F22b` = `UI_PREVIEW` (`GetIntroduction` tooltip via `_snwprintf`). **Confiança:** `HIGH`.
- **Expressões (amostra validada de D03-B):**
  - Custo MP linear (`PW-F22a`): Skill 1 $\text{MP}=7L-5$; Skill 4 $\text{MP}=\operatorname{trunc}(9{,}8L+35{,}3)$; Skill 77 $\text{MP}=35L+56$.
  - Recarga linear (`PW-F22a`): Skill 4 $\text{CD}=(25-L)\cdot 1000\text{ ms}$.
  - Dano/duração em tooltip (`PW-F22b`, **somente texto UI**): Skill 1 $3{,}9L^2 + 52{,}2L - 45{,}3$; Skill 4 duração $0{,}3L + 3{,}0\text{ s}$.
- **Exemplos validados:** Skill 1 em $L=10$: $\text{MP}=65$, tooltip=`866,7`; Skill 4 em $L=10$: $\text{CD}=15.000\text{ ms}$, duração tooltip=`6,0 s`.
- **Evidência:** `ElementSkill.dll` (823 `SkillStub`s); `lab005d-d03b-skillstub-audit.json`, `lab005d-d03b-constants.txt`.
- **REA (`DEC-009` / `FML-020..023`):** **Incompatível** com arquitetura orientada a dados e progressão infinita (823 subclasses C++ compiladas, `max_level=10`).

#### `PW-F23` — Consulta tabular de XP e proteção da barra de progresso (`GetLevelUpExp`)
- **Classe:** `UI_PREVIEW` · **Categoria:** Progressão / XP · **Confiança:** `HIGH`
- **Expressão:** $\text{XP}_{\text{req}}(L) = \text{Table}_{77}[L - 1]$ ($1 \le L \le 150$), com proteção de UI $\text{denom} = \max(1, \text{XP}_{\text{req}}(L))$.
- **Limites e exemplos:** $L=1 \Rightarrow 55$; $L=50 \Rightarrow 250.750$; $L=100 \Rightarrow 66.954.000$; $L=104..150 \Rightarrow 1.750.000.000$ (platô `int32`).
- **Evidência:** `0x00468300`, `0x00468350..0x0046839b`, `0x004d3682`, `List 77` (`id=202`, `668 B`); `lab005d-d05-init-trace.txt`, `lab005d-d05-exp-table.txt`.
- **REA (`DEC-006` / `FML-001`):** **Incompatível** com níveis ilimitados (tabela finita `150` + teto `int32`).

---

## 3. Tabelas estáticas (`PW-T01..T11`) e hipóteses (`PW-H01..H03`)

| ID | Classe | Origem / Lista | Dimensão validada | Conteúdo e validação |
|---|---|---|---|---|
| **`PW-T01`** | `STATIC_TABLE` | `List 71` (`CHARRACTER_CLASS_CONFIG`) | `8 × 160 B` | 8 classes (`0..7`), `base_crit_rate` (`+0x70`: `1%`, Monge `2%`). |
| **`PW-T02`** | `STATIC_TABLE` | `List 77` (`PLAYER_LEVELEXP_CONFIG`, `id=202`) | `150 × uint32` (`668 B`) | Curva empírica `L=1..150` em 6 regimes até platô `1.75B` (`L=104..150`). |
| **`PW-T03`** | `STATIC_TABLE` | `List 72` (`PARAM_ADJUST_CONFIG`, `id=10`) | `16 linhas + vetor` (`612 B`) | Ajuste por `level_diff` (`+40..-40`, 5 floats) + pares `1.0..2.1`; **0 consumidores no cliente**. |
| **`PW-T04`** | `STATIC_TABLE` | `ElementSkill.dll` (`SkillStub` + `VisibleState` + `TeamState`) | `823` skills · `36` VS · `86` TS | Metadados de custos, tempos, cultivo, armas válidas e ícones/VFX. |
| **`PW-T05`** | `STATIC_TABLE` | `List 0, 3, 6, 9, 21, 35, 90` (`elements.data`) | `1649/1489/1036/561/622/125/8` | Addons, Armas, Armaduras, Acessórios, Livros (`List 21`), Pedras (`List 35`), Conjuntos (`List 90`). **100% (1.489/1.489)** das armas normalizadas em `1,0` para encaixes e addons. |
| **`PW-T06`** | `STATIC_TABLE` | `List 37 / 38` (`MONSTER_TYPE` / `ESSENCE`) | `99 / 2.550` (`1.500 B`) | Criaturas `L=1..150` (`516` em `20k<=HP<100k`, `840` com `HP>=100k`); drops em 2 etapas normalizadas ($\sum P(k)=1{,}0$ e $\sum P(\text{item}_j)=1{,}0$). |
| **`PW-T07`** | `STATIC_TABLE` | `tasks.data` (`ver=55`, `exactEOF=true`) | `7.992` nós (`2.817` raízes) | Árvore de até 4 níveis, 6 métodos (`0..5`), `1.624` grupo, `155` Choose-One, `845` itens probabilísticos, `11` `AWARD_RATIO_SCALE`. |
| **`PW-T08`** | `STATIC_TABLE` | `List 67 / 68 / 69` (`RECIPE_ESSENCE`) | `16 / 55 / 1.879` (`400 B`) | **100% (1.879/1.879)** normalizadas em `1,0`; `0` com falha total; `644` multi-resultado (`67%/30%/3%`); `maxSkillLv=10`. |
| **`PW-T09`** | `STATIC_TABLE` | `List 107` (`REFINE_TICKET_ESSENCE`) | `19 × 436 B` | `Pedra do Céu` (`+15%`), `Pedra Maligna` (`+3,5%`, cai `-1`), `Céu e Terra` (preserva, `+1..+12`: `100%..0,02%`), `Pérolas 1★..12★` (`100%` até `+k`). |
| **`PW-T10`** | `STATIC_TABLE` | `List 40..44, 50, 54, 55, 57` (Serviços NPC) | `99/1/1/1/1/51/81/4/1.476` | Lojas, reparo, encaixe/purificação, teleporte, fabricação e desmontagem. |
| **`PW-T11`** | `STATIC_TABLE` | `ROLEEXTPROP` & `CECIvtrEquip` / `CECSkill` | Estruturas em memória | Layouts validados por consumidores reais no cliente (D01, D03, D04). |
| **`PW-H01`** | `APPROX_HYPOTHESIS` | `List 72` (`f1..f5` + vetor `1.0..2.1`) | Sem consumidor cliente | Hipótese de ajuste de XP/SP/drop/dano por diferença de nível e bônus de grupo no `gs`. |
| **`PW-H02`** | `APPROX_HYPOTHESIS` | `List 71` (`+0x48..+0x6c`, `+0x8c..+0x90`) | Sem consumidor cliente | Hipótese de coeficientes de crescimento de atributos/velocidade por classe no `gs`. |
| **`PW-H03`** | `APPROX_HYPOTHESIS` | `List 38` (`HP` / `PDef` de criaturas) | Tendência empírica | Comuns `PDef ≈ 21×L`; elites `5×..13,3×` HP; chefes `28,3×..468×` HP (dados tabelados, não fórmula fechada). |

---

## 4. Reconciliação de duplicidades e inconsistências (D01–D08)

| # | Item auditado | Achado | Resolução aplicada na consolidação |
|---:|---|---|---|
| 1 | `F1` (D01) vs. `F-D02-1` (D02) | Duplicidade + erro de digitação de offsets em D02 (`+0x74` física vs. D01 `+0x88` física). | Unificado em **`PW-F01`** com offsets comprovados de D01 (`+0x88` física, `+0x74..+0x84` 5 mágicas). |
| 2 | `F2` (D01) vs. `F-D02-3` (D02) | Mesma fórmula de taxa de crítico (`0x0045d240`). | Unificado em **`PW-F02`**. |
| 3 | `F3` (D01) vs. `F-D02-2` (D02) | Mesma fórmula de APS (`20/t`). | Unificado em **`PW-F03`**. |
| 4 | **`F-D04-2` (D04) vs. `F-D08-3` (D08) — Reparação** | D04 cobriu `0x004884f0` (`float`) + wrapper `0x004884c0` (`max(1, trunc)`), enquanto D08 listou apenas `0x004884f0`. | Unificado em **`PW-F12`** preservando ambas as camadas (`Raw` + piso `1` moeda). |
| 5 | **`F-D04-3` (D04) vs. `F-D08-2` (D08) — Venda com desgaste** | Mesma função `0x00488530`; 100% consistente entre D04 e D08. | Unificado em **`PW-F13`**. |
| 6 | **`List 21` (D04) vs. `List 35` (D08) — `STONE_ESSENCE`** | D04 rotulou `List 21` como `STONE_ESSENCE`, mas inspeção UTF-16LE em D08 provou que `List 21` (`622` reg.) são **Livros de Habilidade** (`SKILLTOME_ESSENCE`) e **`List 35`** (`125` reg.) é **`STONE_ESSENCE`**. | Corrigido em **`PW-T05`** e registrado na Seção 16 do relatório. |
| 7 | **Contagens de HP em D06** | `516` era `20k <= HP < 100k` (não `HP >= 20k`). | Já corrigido na Seção 13.1 (`516` + `840` = `1.356` com `HP >= 20k`). |

---

## 5. Matriz comparativa: Perfect World 1.2.6 vs. Decisões aprovadas do REA

> Nenhuma decisão ou fórmula do repositório oficial `D:\Claude\REA-Perfect-World` foi alterada.

| Decisão REA | Fórmulas REA | Legado PW 1.2.6 (`LAB-005D`) | Compatibilidade | Referências úteis / Recomendações para o REA |
|---|---|---|---|---|
| **`DEC-005`** (Atributos) | — | 4 atributos primários (`STR, AGI, INT, VIT`) em `ROLEEXTPROP` e `CanUseEquipment`. | **Compatível** | Preservar a clareza dos 4 pilares base mantendo a extensibilidade aprovada. |
| **`DEC-006`** (Progressão infinita) | `FML-001, 002, 005, 006, 010` | Tabela finita `L=1..150` (`List 77`), parede `L=100..104` e platô `1.75B` (`int32`). | **Incompatível** | Usar curvas analíticas contínuas + `int64`/`uint64` e remover tetos rígidos (`150`, `m_bUseLevCo`). |
| **`DEC-007`** (Combate) | `FML-003, 011..015` | Defesa hiperbólica `PW-F01` (cap `90%`); crítico linear `PW-F02`; APS em ticks `50 ms` `PW-F03`. | **Parcial** | `PW-F01` é ótima referência de mitigação dependente de nível; manter curvas assintóticas do REA para crítico, esquiva e velocidade. |
| **`DEC-008`** (Equipamentos) | `FML-016..019` | Templates fixos, encaixes/addons normalizados (`PW-T05`), refino punitivo `+1..+12` sem *pity* (`PW-T09`). | **Parcial** | Reaproveitar a normalização estrita ($\sum p=1$) e durabilidade/reparo (`PW-F12`/`F13`); substituir refino punitivo por evolução contínua e orçamento de poder. |
| **`DEC-009`** (Habilidades) | `FML-020..023` | 823 subclasses C++ compiladas em `ElementSkill.dll`, `max_level=10`, cultivo `PW-F09`. | **Incompatível** | Manter núcleo orientado a dados do REA; aproveitar a margem de alcance `PW-F08` e `CECSkill::Tick` `PW-F05`. |
| **`DEC-010`** (Recursos) | `FML-024..030` | Trio `HP`, `MP`, `AP/Chi` em `UseRequirement` e `ROLEEXTPROP`. | **Compatível** | Alinhamento estrutural direto com `HP`, `EP`, `IP`. |
| **`DEC-012` / `DEC-013`** (Mundo e criaturas) | `FML-037..044` | `2.550` templates estáticos (`L=1..150`), chefes `28×..468×` HP, IA separada por `id_strategy`. | **Parcial** | Separar template de criatura e política de IA como no legado, mas com escalonamento regional e variantes procedurais do REA. |
| **`DEC-014`** (Missões) | `FML-045..050` | `7.992` nós estáticos em `tasks.data`, 6 métodos, `AWARD_RATIO_SCALE`, sem fadiga contínua. | **Parcial** | Aproveitar hierarquia de submissões, `PW-F17` (bônus por tempo) e `PW-F21` (pré-checagem de slots); somar geração procedural e fadiga `FML-048`. |
| **`DEC-015`** (Economia) | `FML-051..062` | Preços NPC fixos (`PW-F14`), leilão (`10/15/20%`, piso `500`), Bolsa de Ouro (`2%`). | **Parcial** | Adotar sumidouros comprovados (reparo, teleporte, depósito de leilão, taxa `2%`) dentro do Economy Engine dinâmico do REA. |
| **`DEC-016`** (Profissões) | `FML-063..070` | 4 profissões até nível `10`, `1.879` receitas `0%` falha, RNG discreto `67%/30%/3%`. | **Parcial** | Manter ausência de destruição total de insumos; substituir teto `10` e RNG discreto pela qualidade ponderada `FML-064` e maestria `FML-070`. |

---

## 6. Backlog consolidado para `LAB-005F — Arquitetura do servidor` (`SRV-01..SRV-16`)

> Lista exclusiva do que **não** existe no cliente (evitando repetir qualquer investigação já concluída em D01–D08):

| ID | Domínio | Regra pendente de confirmação no servidor (`gs` / `gdeliveryd` / `gamedbd`) | Origem |
|---|---|---|---|
| **`SRV-01`** | Atributos | Fórmulas primário → secundário (`HP`, `MP`, `PAtk`, `MAtk`, `PDef`, `MDef`, `Precisão`, `Esquiva`) e consumo real de `List 71`. | D01 |
| **`SRV-02`** | Atributos | Ganho de pontos livres (`status_point`) e atributos automáticos por nível. | D01 / D05 |
| **`SRV-03`** | Combate | Cálculo real de dano mín./máx., redução de dano no `gs` (vs. `PW-F01` UI) e multiplicador de dano crítico. | D02 |
| **`SRV-04`** | Combate | Probabilidade de acerto/esquiva a partir de `attack` e `armor`. | D02 |
| **`SRV-05`** | Combate / XP | Consumo real das 5 colunas `f1..f5` e do vetor `1.0..2.1` de `List 72` (`PARAM_ADJUST_CONFIG`). | D02 / D05 |
| **`SRV-06`** | Habilidades | Execução real de habilidades (`StateAttack`, `BlessMe`, `TakeEffect`, dano, cura, `pray_time` e redução de canalização). | D03 / D03-B |
| **`SRV-07`** | Buffs / Estados | Duração, acumulação (stacks), renovação, dissipação, interrupções, resistências e imunidades. | D03 / D03-B |
| **`SRV-08`** | Equipamentos | Ordem exata de aplicação (aditivo vs. percentual vs. multiplicativo) de equipamentos, pedras, conjuntos e passivas em `ROLEEXTPROP`. | D04 |
| **`SRV-09`** | Equipamentos | Tabela base de chance e ganho numérico de refinamento (`+1..+12`) sem ticket e desgaste de durabilidade em combate. | D04 / D08 |
| **`SRV-10`** | Progressão | Concessão de XP/SP em combate, divisão em grupo e penalidade de XP por morte. | D05 |
| **`SRV-11`** | Criaturas / IA | Motor de IA (`aipolicy.data` via `id_strategy`), agressividade, *aggro*, perseguição, *leash* e fases de chefes. | D06 |
| **`SRV-12`** | Mundo | Surgimento (*spawn*) e ressurgimento (*respawn*) via `npcgen.data`. | D06 |
| **`SRV-13`** | Missões | Tabela de coeficientes de nível após `L150` (`0x0062c092`), controle de diárias/repetições e rolagem de recompensas probabilísticas. | D07 |
| **`SRV-14`** | Economia | Comissão final sobre venda concluída no leilão (`gdeliveryd`), liquidação da Bolsa de Ouro e transações atômicas anti-duplicação (`gamedbd`). | D08 |
| **`SRV-15`** | Probabilidades | Algoritmo PRNG do servidor para drops em 2 etapas (`List 38`), qualidade de fabricação (`List 69`) e sorteio de encaixes/addons (`List 3/6/9`). | D08 |
| **`SRV-16`** | Protocolo | Sincronização de `ROLEEXTPROP`, `ActiveTaskList`, pacotes de combate, inventário e comércio entre cliente e servidor. | D01–D08 |
