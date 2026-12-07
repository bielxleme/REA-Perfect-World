# Catálogo Técnico Unificado — Perfect World 1.2.6 (`LAB-005A` a `LAB-005F`)

**Data de consolidação:** 2026-12-07  
**Escopo:** Síntese técnica integral, cliente + servidor, da engenharia reversa estática do Perfect World 1.2.6 (`LAB-005A` a `LAB-005F`), **estritamente separada** do `FORMULA_CATALOG.md` e das decisões oficiais de `D:\Claude\REA-Perfect-World`.  
**Metodologia:** `100%` análise estática offline, somente leitura (`:ro`), sem boot de VM, sem execução de binários originais, sem acesso a rede, credenciais ou bancos de usuários.

---

## 1. Arquitetura Global (Cliente Windows x86 + Servidor Linux ELF32)

```mermaid
flowchart LR
    subgraph Cliente["Cliente PW 1.2.6 (Windows x86 · Angelica Engine + D3D8)"]
        EC["elementclient-126.exe\n(UI, Física, Render, Previews)"]
        ES["ElementSkill.dll\n(823 SkillStubs · Pré-validação/Tooltips)"]
        PCK["Pacotes PCK + Dados\n(elements.data, tasks.data, gshop.data\n100% idênticos em SHA-256 ao servidor)"]
        EC --- ES
        EC --- PCK
    end
    subgraph Servidor["Servidor classico (Debian x86_64 · ELF32 GCC 3.3.3 · GNET + WDB)"]
        GL["glinkd (×4)\nversion=10206 · RC4"]
        GD["gdeliveryd\nSessões, Trade 7-estados,\nPostOffice, Auction, StockExchange"]
        GS["gs (129,36 MiB)\nSimulação, Combate, libskill embutido,\nfilter_man, IA, Spawns, GShop"]
        LT["libtask.so\n(DT_NEEDED externo)"]
        GF["gfactiond\nClãs / Facções"]
        DB["gamedbd\nWDB 24 tabelas · chkpt 60s"]
        UN["uniquenamed\nWDB 4 tabelas · 2-fases"]
        GL <--> GD
        GL <--> GS
        GL <--> GF
        GD <--> GS
        GD <--> DB
        GD <--> UN
        GD <--> GF
        GF <--> DB
        GF <--> UN
        GS --- LT
    end
    EC <-->|"TCP GNET::Marshal + ARCFour"| GL
```

- **Equivalência de versão comprovada (`PROVEN`):**
  - `glinkd/gamesys.conf` declara **`version = 10206`** (PW 1.2.6).
  - Três bases de dados estáticas são **`100%` idênticas byte a byte** entre servidor e cliente:
    - `elements.data` (`16.649.938 B`, `ver=7`, SHA-256 `e5f294ed6ce90191687c73a2875cc336f9138f71b4e93f76c08a40b040d4ec6b`).
    - `tasks.data` (`20.784.995 B`, `ver=55`, `2.817` raízes / `7.992` nós, SHA-256 `2c37bd5a069747efc8924c7139a9b1dc692622000e2a62cc163ea8312ffffaf2`).
    - `gshop.data` (`86.952 B`, `64` itens × `1.288 B`, SHA-256 `bcd05a3d0a7a81a926b1b47bb981852034f2d3231a0fb4418d28f2f706bb8181`).

---

## 2. Formatos de Arquivos, Renderização, Modelos e Animações (`LAB-005E`)

- **Motor gráfico cliente (`PROVEN`):** Angelica Engine 3D sobre **Direct3D 8** (`A3DEngine`, `A3DDevice`, `A3DSkinMan`, `A3DTextureMan`, `A3DShaderMan`, `A3DTerrain2`, `SpeedTree`).
- **Pacotes e formatos binários validados (`19` amostras extraídas, `423,03 KiB`, `0` `.pck` extraídos integralmente):**
  - **Modelos 3D e esqueletos (`models.pck`):** `.ecm` (manifesto textual UTF/GBK de eventos/VFX/anexos), `.smd` (skin model descriptor), `.ski` (malhas skinned D3D8, vértices/normais/UVs/pesos de até 4 ossos), `.bon` (hierarquia de ossos + matrizes + trilhas de animação em quaternions/posições), `.stck` (pilha externa de animações).
  - **Texturas, materiais e shaders (`textures.pck`, `shaders.pck`):** `.dds` (`DXT1/DXT3/DXT5` com mipmaps), `.tga`/`.bmp`; materiais Blinn-Phong (`diffuse`, `ambient`, `emissive`, `specular`, `power`, `2-sided`); `.sdr` (scripts declarativos multi-estágio D3D8 fixed-function).
  - **Personalização (`facedata.pck`):** morfologia facial/corporal baseada em escala/deslocamento de ossos faciais e texturas/cabelos.
  - **Mapas, vegetação e efeitos (`trees.pck`, `grasses.pck`, `building.pck`, `litmodels.pck`, `gfx.pck`, `loddata.pck`):** terrenos em blocos `.trn2`/`.t2bk`/`.t2mk`/`.t2lm`/`.t2hc`, colisão `.cld`/`.ecbsd`, SpeedTree `.spt`, construções `.bmd`, partículas `.gfx`, LODs em `loddata.pck`.
  - **Arquivos exclusivos do servidor (`gamed/config/`):** `aipolicy.data` (`231.898 B`, `ver=0`, `293` políticas), `world/npcgen.data` (`2.217.119 B`, `ver=10`, `12.972` creature sets, `2.237` resource sets, `1.157` dynamics, `455` triggers), `extra_drops.sev` (`39.352 B`, `ver=1`, `15` tabelas), `path.sev`, `precinct.sev`, `region.sev`, `domain.data`/`domain.sev`.

---

## 3. Atributos, Progressão, Combate e Habilidades (`LAB-005D` + `F04` + `F05`)

### 3.1 Funções auxiliares de escala em `gs` (`PROVEN`)
$$\text{Result}(b, f, p) = \max\!\left(0,\; \operatorname{trunc}\!\left(0{,}5 + 0{,}01\cdot(p+100)\cdot(b+f)\right)\right) \quad (\texttt{0x08099f0e})$$
$$\text{Result2}(b, p, post) = \max\!\left(0,\; \operatorname{trunc}\!\left(0{,}5 + 0{,}01\cdot(p+100)\cdot b\right) + post\right) \quad (\texttt{0x08099f6a})$$

### 3.2 Atributos primários → secundários e progressão (`SRV-01`, `SRV-02`, `SRV-10` — `PROVEN`)
- **HP / MP Máximos e Regeneração (`UpdateLife` `0x0811df3c`, `UpdateMana` `0x0811dfdc`, `UpdatePlayerMPHPGen` `0x08097330`):** coeficientes por classe `vit_hp` e `eng_mp` de `List 71`; $\text{HPGen}$ soma $\lfloor\text{VIT}/5\rfloor$, $\text{MPGen}$ soma $\lfloor\text{INT}/10\rfloor$.
- **Ataque Físico (`UpdateAttack` `0x08096d7c`):** $P_{\text{phys}} = \operatorname{trunc}(0{,}5 + \frac{2}{3}\text{Attr})$ (`0x3f2aaaab = 0.6666667f`, `STR` melee / `AGI` ranged) $\Rightarrow \text{Result}(\text{wep}+\text{flat}, \text{base}, P_{\text{phys}}+\text{pct})$.
- **Ataque Mágico (`UpdateMagic` `0x080970aa`):** $\text{Result}(\text{base}+\text{flat}, \text{wep\_m}, \text{INT}+\text{pct})$.
- **Defesa Física (`UpdateDefense` `0x0809720e`) e 5 Mágicas (`UpdateMagic` `0x080970aa`):** $P_{\text{def}} = \operatorname{trunc}(0{,}5 + 0{,}04\cdot(3\cdot\text{STR|INT} + 2\cdot\text{VIT}))$ + parcela fixa $\lfloor(\text{STR|INT}+\text{VIT})/4\rfloor$.
- **Precisão e Esquiva:** escalam com `AGI * ClassConfig[c].atk_rate` / `armor_rate` (`List 71`).
- **Taxa de Crítico (`UpdateCrit` `0x08097430`):** $\min(95,\; \text{Crit}_{\text{base+equip}} + \operatorname{trunc}(\text{AGI}\cdot 0{,}05 + 0{,}001))\%$ (teto rígido **`95%`** `0x5f`).
- **Velocidade de Ataque e Movimento (`UpdateAttack`, `UpdateSpeed` `0x08096a40`):** intervalo $t \in [4, 300]$ ticks de `50 ms` ($\text{APS}_{\max} = 5{,}00\text{ atk/s}$); ponto de impacto $\operatorname{trunc}(0{,}8t)-1$; `walk <= 8,0 m/s`, `run <= 15,0 m/s`, `flight <= 20,0 m/s`, piso `0,1 m/s`.
- **Progressão (`GetStatusPointPerLevel` `0x080894a8`, `__LevelUp` `0x080e71b0`, `__GetLvlupExp` `0x080e7794`, `IncExp` `0x0806a200`, `player_team::DispatchExp` `0x0810047e`):**
  - **`5` pontos livres/nível**; ganho automático diferencial por `List 71`; teto `GetMaxLevelLimit = 150`.
  - XP `L=1..150`: tabela `List 77` (`int32`, platô `1.750.000.000` em `L=104..150`); **fallback acima de `150`: `500 * L^2` (`int32`, descontínuo e sujeito a overflow em `L >= 2.073`)**.
  - Grupo: aplica `GetExpPunishment(max_lvl - mob_lvl)` + `SetTeamBonus(membros<=6, classes<=8)` (se `max_lvl - min_lvl < 20`), dividido por $\max(20, L_i) / \sum \max(20, L_j)$.

### 3.3 Pipeline exato de combate (`SRV-03`, `SRV-04`, `SRV-05` — `PROVEN`)
1. **Dano bruto (`MakeAttackMsg` `0x080ad6ce`):** físico uniforme `[PAtk_min, PAtk_max] + PhysicRune`; 5 elementais via `normalrand`.
2. **Acerto vs. Esquiva (`AttackJudgement` `0x080ace18`):** $P_{\text{hit}} = \operatorname{clamp}(\text{Atk} / (\text{Atk} + \lfloor\text{Armor}/2\rfloor), 0{,}05, 0{,}95)$. Penalidade `short_range` corta físico pela metade (`/ 2`).
3. **Mitigação por defesa (`GetDamageReduce` `0x080b1290` + `DoDamageReduce` `0x080b0c80`):**
   $$R(D, L_{\text{atk}}) = \min\!\left(0{,}90,\; \frac{D}{D + 40{,}0\cdot L_{\text{atk}} - 25{,}0}\right) \quad (\texttt{float32})$$
   No canal físico, aplica em seguida redução adicional $(100 - \min(75, \text{dmg\_reduce}))\cdot 0{,}01$.
4. **Ajustes PvP / PvE / Camada:** PvP = **`0,25×`** (`0,125×` com penalidade ar↔chão/água); PvE = **`GetAttackLevelPunishment(L_atk - L_npc)`** (`f5` de `List 72`) × **`0,50×`** em penalidade de camada.
5. **Crítico (`HandleAttackMsg` `0x080ad250`):** `Rand(0, 99) < crit_rate` ⇒ **`2,0×` fixo**.
6. **Filtros (`filter_man::EF_AdjustDamage`/`EF_DoDamage`), soma e piso:** $\max(1, \operatorname{trunc}(0{,}5 + \text{sum}\cdot\text{factor}))$.
7. **Consumo completo de `List 72` (`PARAM_ADJUST_CONFIG`):** array `level_adjust[200]` (`clamp(ΔL, -100, 99) + 100`) com `f1=XP`, `f2=SP`, `f3=Moeda`, `f4=Drop`, `f5=Dano PvE`.

### 3.4 Habilidades, buffs/debuffs, equipamentos e refinamento (`SRV-06..SRV-09` — `PROVEN`)
- **Habilidades (`SkillWrapper` + `libskill` embutido em `gs`):** máquina `State1/State2/State3`, cooldown `skill_id + 0x400`, `IncPrayTime`/`DecPrayTime`, `Interrupt (1)`/`Cancel (2)`, polinômios idênticos a `ElementSkill.dll` (`Skill1`: `3.9L² + 52.2L - 45.3`, `MP_exec = 0.8*(7L-5)`; `Skill4`: `CD = 25000 - 1000L` ms).
- **Buffs/Debuffs (`filter_man` `0x08087b54..0x080be32a`):** `multimap<int, filter*>` + 10 vetores de despacho por bitmask (`0x3ff`) + `call_mask_keeper<N>` anti-reentrância; políticas `0x4000` (`UNIQUE` substitui), `0x8000` (`WEAK` rejeita), `0x20000` (`MERGE` acumula); `ClearSpecFilter(mask)` e `EF_Heartbeat`.
- **Equipamentos (`RefreshEquipment` `0x08073aec`):** desativa até 19 slots e reativa em **laço de ponto fixo** (`VerifyRequirement` exige `level`, classe, `STR/AGI/INT/VIT` e **`durability > 0`**); ordem `Essence + pedras → addons + refino → conjuntos → UpdatePlayer`. Arma perde **`2` pontos brutos/ataque**; quebra (`dur==0`) zera bônus sem destruir; reparo `fee * (missing / max)` idêntico a `PW-F12`.
- **Refinamento (`RefineItemAddon` `0x0807aa8a` + `equip_item::RefineAddon` `0x0816d65a` + `abase::RandSelect` `0x08086778`):** teto `+12`, **zero *pity***, ganho `trunc(0,1 + base * refine_factor[L])` (`1,0×..37,5×`), tabela base `[50%, 30%×7, 25%, 20%, 12%, 5%]` (falha zera para `+0` a partir de `+1`), tickets `List 107` (Céu `+15 p.p.`, Maligna `+3,5 p.p.` + cai `-1`, Céu e Terra / Pérolas `KEEP += 2.0f` + sobrescreve `p_succ`).

---

## 4. IA, Spawns, Missões, Economia, Loja, Persistência e PRNG (`F03` + `F06`)

- **IA e Drops (`SRV-11`):** `aggro_policy` (`AddRage`, `OnHeartbeat`/`RemoveFirst`, `BeTaunted`, `AggroAlarm`, `TryCryForHelp`), `ai_policy` (`8` modos `0..7` + silenciamento + `GetReturnHomeRange` + `293` políticas em `aipolicy.data`), `gnpc_imp::OnDeath` (`DispatchExp` + `DropItem` + `extra_drops.sev`).
- **Spawns (`SRV-12`):** `npc_generator` + `base/npc/mobs/group/boss/server_spawner` + `crontab_t`, alimentados por `world/npcgen.data` (`12.972` creature sets, `455` triggers acionáveis por tempo ou `PlayerTaskInterface::SetMonsterController`).
- **Missões (`SRV-13` — `PARTIAL_PROVEN`):** `tasks.data` idêntico ao cliente + `PlayerTaskInterface` (`DeliverExperience` com máscara `& 0x3fffffff` e `anti_wallow`, `DeliverGold`, `UnitRand`, `SetMonsterController`); máquina interna reside na biblioteca externa `libtask.so` (não extraída).
- **Economia, Loja e Persistência (`SRV-14`, `SRV-16`):**
  - **Leilão (`DBAuctionTimeout` `0x0809976c`):** comissão final efetiva de **`5%`** (`trunc(0,5 + 0,95 * bid)`); sem lances devolve item + **`50%` do depósito** (`deposit >> 1`).
  - **Bolsa de Ouro:** `StockExchange` (`gdeliveryd`) + `DBStock*` (`gamedbd`), taxa `2%`, tabela `order` e `translog`.
  - **Loja Premium (`gshop.data`):** `64` itens × `1.288 B`, `8` categorias (`7` populadas), preços `30,00 G` a `11.400,00 G` (em centésimos de Ouro), persistência atômica `GShopLog` → `shoplog` via `WriteRestSyncData`.
  - **Persistência (`WDB::StorageEnv`):** `24` tabelas em `gamedbd` + `4` em `uniquenamed`, `checkpoint_interval = 60 s`, `PutRole::SaveData` com retry/backoff (`100 ms → 1 s`), troca P2P com máquina de 7 estados (`GNET::Transaction`) + commit bilateral (`TradeSave`), reserva de nomes em 2 fases (`PreCreate`/`PostCreate`).
- **PRNG (`SRV-15`):** `ARandomGen::RandomUniform` (`0x0821a730`) = **Marsaglia–Zaman–Tsang `RANMAR` (1990)** (`u[97]`, `(1802, 9373)`, `spin_autolock`); `RandomGaussian` (`0x0821a80c`) = **Leva (1992)**; `abase::RandSelect` = subtração sequencial sem renormalização.

---

## 5. Reconciliação Cliente vs. Servidor e Esclarecimentos Técnicos (`F07`)

### 5.1 Tabela de reconciliação rigorosa

| Mecanismo / Fórmula | Classificação oficial | Detalhe da reconciliação |
|---|---|---|
| **Redução de dano (`PW-F01` vs. `GetDamageReduce`)** | **Parcialmente equivalente** | Mesma forma $D/(D+40L-25)$ cap `90%`; cliente usa `int32` e `L_self` (UI); `gs` usa `float32`, `L_atk` e camada extra `DoDamageReduce` (cap `75%`). |
| **Taxa de crítico (`PW-F02` vs. `UpdateCrit`)** | **Parcialmente equivalente** | Mesma base `+1%/20 AGI`; **`gs` aplica teto `95%`** ausente no cliente. |
| **Intervalo de ataque / APS (`PW-F03` vs. `UpdateAttack`)** | **Idêntico** | Ticks de `50 ms` (`APS = 20/t`), com clamp `[4, 300]` (`max 5,00`) imposto no `gs`. |
| **Distribuição de pontos (`PW-F04` vs. `PlayerSetStatusPoint`)** | **Idêntico** | Mesmos 4 atributos (`STR, AGI, INT, VIT`) com guarda `uint32`. |
| **Polinômios de habilidades (`PW-F22a/b` vs. `SkillStub::State2`)** | **Idêntico (coeficientes) / Exclusivamente informativo no cliente (`PW-F22b`)** | Coeficientes idênticos; no cliente `PW-F22b` é apenas tooltip; no `gs` efetiva dano/MP (`20%/80%`). |
| **Tabela de XP `L=1..150` (`PW-F23` vs. `__GetLvlupExp`)** | **Idêntico (`1..150`) / Diferente (`>150`)** | `elements.data` idêntico; acima de `150`, `gs` usa fallback descontínuo `500*L^2` (`int32`). |
| **Reparação (`PW-F12`) e durabilidade (`PW-F11`)** | **Idêntico** | Mesma proporção `fee * (missing / max)` e escala `100×`. |
| **Acerto/esquiva, PvP `0,25×`, crítico `2×`, `filter_man`, `List 72`, `refine_table`/`refine_factor`, leilão `5%`, IA/spawns, `RANMAR`** | **Comprovado exclusivamente no servidor** | Ausentes no cliente; 100% comprovados em `gs`/`gamedbd`/`gdeliveryd`. |
| **Lógica interna de missões (`libtask.so`)** | **Parcialmente comprovado** | `tasks.data` idêntico + `PlayerTaskInterface` comprovado em `gs`; interna de `libtask.so` não extraída. |

### 5.2 Esclarecimentos obrigatórios de auditoria
1. **8 categorias declaradas vs. 7 enumeradas em `gshop.data`:** o formato binário declara exatamente **8 slots de categoria** (`Cat[0..7]`), porém `Cat[0] = "Presentes"` contém **`0` itens** nesta base (`64` itens distribuídos nas 7 categorias `Cat[1..7]`).
2. **Unidade monetária e escala de `gshop.data`:** os preços inteiros estão em **centésimos de Ouro (`0,01 G`)**, logo `100 = 1,00 G`, faixa `3.000..1.140.000` (`30,00 G` a `11.400,00 G`).
3. **Políticas vs. gatilhos de IA:** `ai_policy::AddPrimaryTask` define **8 perfis comportamentais base** (`0..7`); `aipolicy.data` contém **`293` políticas de gatilhos programáveis** (fases de chefes/falas/skills por evento); e `world/npcgen.data` contém **`455` triggers de controle de spawn** (`spawner_ctrl`).
4. **Reconciliação definitiva de refinamento (`D08` vs. `F05`):** `D08` observou apenas `List 107` (modificadores dos tickets); `F05` comprovou no `gs` a tabela base (`50%/30%×7/25%/20%/12%/5%`), `refine_factor` (`1,0×..37,5×`), a semântica sequencial sem renormalização de `abase::RandSelect` e a ausência absoluta de *pity*.
5. **Contagem de fórmulas do `LAB-005D`:** `PW126-CATALOGO-FORMULAS.md` cataloga **23 identificadores únicos (`PW-F01..PW-F23`)**, sendo **`PW-F22`** subdividido em `PW-F22a` (`CLIENT_PROVEN`) e `PW-F22b` (`UI_PREVIEW`), totalizando **24 classificações funcionais** (`12` `CLIENT_PROVEN` + `12` `UI_PREVIEW`), mais `11` tabelas (`PW-T01..T11`), `3` hipóteses (`PW-H01..H02` agora comprovadas em F04) e `16` itens `SRV-01..SRV-16`.

---

## 6. Comparação com `DEC-001` a `DEC-032` e Síntese Arquitetural para o REA

> Nenhuma decisão ou fórmula do repositório oficial `D:\Claude\REA-Perfect-World` foi alterada.

| Grupo de Decisões REA | Classificação de aproveitamento do legado PW 1.2.6 | Referências comprovadas (`PROVEN`) vs. Propostas REA (`PROPOSAL`) |
|---|---|---|
| **`DEC-001..004`** (Identidade, espécies, classes) | **Adaptar / Substituir** | Legado trava `class_id < 8` em código; REA (`PROPOSAL`) usa catálogo extensível orientado a dados sem limite de 8 classes nem restrição rígida de espécie. |
| **`DEC-005..007`, `DEC-010`** (Atributos, progressão infinita, combate, recursos) | **Reaproveitar parcialmente / Substituir limites** | **Reaproveitar:** 4 atributos base, trio `HP/EP/IP`, mitigação hiperbólica dependente de `L_atk`, separação defesa vs. redução `%` vs. ajuste PvP, arquitetura orientada a eventos `filter_man`. **Descartar:** `int32` em XP/SP (overflow), teto `L150`, fallback `500*L^2`, crítico linear, APS quantizado em ticks `50 ms`. |
| **`DEC-008..009`** (Equipamentos e habilidades) | **Reaproveitar fluxo / Descartar legado punitivo** | **Reaproveitar:** laço de ponto fixo `RefreshEquipment`, durabilidade/reparo proporcional, fases `Pray/Execute/Post`. **Descartar:** refinamento punitivo `+0..+12` com regressão a `+0`, curva `37,5×` sem *pity* e 823 subclasses C++ compiladas. |
| **`DEC-011..014`** (Bots, mundo, criaturas, missões) | **Adaptar** | **Reaproveitar:** separação template (`List 38`) ↔ política de IA (`aipolicy.data`) ↔ controlador de spawn (`npcgen.data`), hierarquia de missões. **Expandir (`PROPOSAL`):** bots autônomos (`FSM/BT/Utility AI`), geração procedural e regiões escaláveis. |
| **`DEC-015..016`, `DEC-018`** (Economia, profissões, guildas) | **Reaproveitar mecanismos transacionais** | **Reaproveitar:** commits atômicos multi-tabela (`TradeSave`, `DBAuctionBid`, `WriteRestSyncData`), sumidouros comprovados (reparo, depósito leilão `50%`, comissão `5%`, Bolsa `2%`), reserva de nomes em 2 fases (`uniquenamed`), receitas sem destruição total (`0%` falha). |
| **`DEC-017`, `DEC-019..023`** (Visual, PvE/PvP, áudio, UI, temas) | **Substituir motor / Adaptar pipeline** | Substituir Angelica/D3D8 e `.pck`/`.ski`/`.sdr` por **Godot 4 + GLB/glTF + KTX2 + Visual Theme Engine** (`LAB-005E`), com perfis adaptativos para PCs modestos e mobile (`PROPOSAL`). |
| **`DEC-024..030`** (Studio, arquitetura tecnológica, engenharia reversa, MVP, governança, testes/saves) | **Substituir topologia legada** | Substituir 6+ daemons Linux ELF32 + BDB sem versionamento por **monólito modular C#/.NET Game Core + SQLite WAL versionado (`Save Manager`) + contratos estáveis** (`offline-first`, pronto para extração futura em multiplayer) + `Simulation Lab` determinístico (seed explícita, superior ao `RANMAR` global com spinlock). |
| **`DEC-031`** *(aprovada conceitualmente no chat; aguardando LOTE-004)* | **Referência negativa / Controle ético** | `gshop.data` 1.2.6 comprova o modelo histórico (cosméticos + conveniência + itens de refinamento/amuletos) e o fluxo auditável `GShopLog → shoplog`. **Reaproveitar:** auditoria transacional atômica; **Filtrar:** políticas de monetização sujeitas integralmente à `DEC-031` formal no LOTE-004. |
| **`DEC-032`** *(construção/imobiliário, em discussão)* | **Referência estrutural mínima** | `gs.conf` contém 6 instâncias `World_house1..6` (`base_path = house/`, grid `80×80×25 m`), comprovando apenas isolamento instanciado de moradias no legado; sistemas construtivos e imobiliários do REA serão arquitetados do zero conforme `DEC-032`. |
