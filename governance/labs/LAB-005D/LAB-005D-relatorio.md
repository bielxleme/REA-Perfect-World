# LAB-005D — D01 — Atributos dos personagens

**Data:** 2026-12-06  
**Estado:** `VALIDATED` para fórmulas aritméticas efetivamente presentes no cliente (`CDlgCharacter` e `CECHostPlayer`), layout de `ROLEEXTPROP` exibido na UI, identificação por consumidor de `List 71` (`CHARRACTER_CLASS_CONFIG`) e separação cliente vs. servidor; regras de cálculo primário → secundário (`HP`, `MP`, `PAtk`, `MAtk`, `PDef`, `MDef`, `Precisão`, `Esquiva`) permanecem **dependentes de autoridade do servidor** (não localizadas como cálculo local no cliente 1.2.6).  
**Escopo autorizado:** análise estática segmentada de `elementclient-126.exe` e `/samples/elements.data` no ambiente isolado `rea-pw-lab`, com comparação somente leitura frente ao repositório oficial `D:\Claude\REA-Perfect-World`.  
**Fora de escopo:** análise global, execução de binários, instalação de ferramentas ou alteração do repositório oficial.

## Continuidade e controles de isolamento

- Projeto Ghidra privado reutilizado: `/data/ghidra-projects/lab005b` (`-process elementclient-126.exe -noanalysis -readOnly`).
- Amostra reutilizada: `/samples/elements.data` (somente leitura, SHA-256 `e5f294ed6ce90191687c73a2875cc336f9138f71b4e93f76c08a40b040d4ec6b`).
- Controles preservados: `--network none`, `--read-only`, `--tmpfs /tmp`, `--cap-drop ALL`, `no-new-privileges`, 1 CPU, 2,5 GiB RAM, 512 PIDs, `--rm`. Nenhum contêiner permaneceu ativo.

## 1. Separação arquitetural comprovada: cliente vs. servidor vs. `ElementSkill.dll`

A inspeção de `CDlgCharacter::RefreshHostDetails` (`0x004b9770..0x004b9f8b`), `CECHostPlayer::GetCritRate` (`0x0045d240`) e das 23 importações de `ELEMENTSKILL.DLL` comprova uma fronteira clara de autoridade:

| Domínio | Autoridade observada | Evidência estática |
|---|---|---|
| **Atributos secundários base e finais (`max_hp`, `max_mp`, `PAtk`, `MAtk`, `PDef`, `MDef[5]`, `Precisão`, `Esquiva`, `attack_speed`, `run_speed`)** | **Servidor (`gs`) → sincronizado em `ROLEEXTPROP`** | `CDlgCharacter::RefreshHostDetails` lê diretamente os offsets de `ROLEEXTPROP` (`EDI`) sem recalcular `HP`, `MP`, `PAtk`, `MAtk`, `PDef`, `MDef`, `Precisão` ou `Esquiva` a partir de `STR/AGI/VIT/INT`. |
| **Cálculos derivados de exibição/preview no cliente** | **Cliente (`elementclient-126.exe`)** | 4 expressões aritméticas comprovadas em código x86/x87: (1) Taxa de Crítico (`0x0045d240`), (2) Velocidade de Ataque em golpes/s (`0x004b9b1f`), (3) Redução percentual de dano por defesa física e 5 mágicas (`0x004b9c7b..0x004b9ee3`), (4) Preview de distribuição de pontos primários (`0x004b9a17..0x004b9acb`). |
| **Tabela de XP por nível no cliente** | **Tabela estática em memória (`0x008f7be0`)** | `0x00468300` (`GetLevelUpExp`) indexa diretamente `dword ptr [level*4 + 0x8f7be0]` (chamada em `0x004b9922` para `Txt_ExpRequire`). |
| **Habilidades (`ELEMENTSKILL.DLL`, 23 símbolos)** | **UI, pré-requisitos, custos e estados visuais no cliente; dano/efeito real no servidor** | Os 23 símbolos importados (`GetVersion`, `GetType`, `SetLevel`, `SetAbility`, `LearnCondition`, `GetExecuteTime`, `LoadSkillData`, `PetLearn`, `Condition`, `GetAbilityPercent`, `GetName`, `NextSkill`, `VisibleState::Query`, `GetNativeName`, `Create`, `Destroy`, `TeamState::Query`, `GetIcon`, `GetAbility`, `GetRequiredSp`, `GetEffect`, `GetRequiredBook`, `GetRequiredMoney`) não expõem fórmulas de dano ou recálculo de atributos. |

## 2. Layout comprovado de `ROLEEXTPROP` consumido pela interface (`CDlgCharacter`)

Em `0x004b99a2..0x004b9ee3`, o ponteiro `EDI` (estrutura de propriedades estendidas do personagem) e `EBP` (estrutura de propriedades básicas) são lidos nos seguintes offsets comprovados:

| Offset em `EDI` (`ROLEEXTPROP`) | Tipo | Atributo exibido | Widget / Formato observado |
|---:|---|---|---|
| `+0x00` | `int32` | Vitalidade (`VIT`) | `Txt_Vit` (`%d`, somado a `[ESI+0x168]` pendente) |
| `+0x04` | `int32` | Inteligência / Energia (`INT`) | `Txt_Int` (`%d`, somado a `[ESI+0x16c]` pendente) |
| `+0x08` | `int32` | Força (`STR`) | `Txt_Str` (`%d`, somado a `[ESI+0x170]` pendente) |
| `+0x0c` | `int32` | Agilidade (`AGI`) | `Txt_Agi` (`%d`, somado a `[ESI+0x174]` pendente) |
| `+0x10` | `int32` | `HP` máximo | `Txt_HP` (`%d/%d` com `cur_hp` em `[EBP+0x8]`) |
| `+0x14` | `int32` | `MP` máximo | `Txt_MP` (`%d/%d` com `cur_mp` em `[EBP+0xc]`) |
| `+0x24` | `float32` | Velocidade de movimento (`run_speed`) | `%3.1f %s` (`0x004b9bcd`) |
| `+0x30` | `int32` | Precisão (`attack` / `Accuracy`) | `%d` (`0x004b9b77`) |
| `+0x34` / `+0x38` | `int32` / `int32` | Ataque físico mínimo / máximo | `Txt_Attack` (`%d-%d`, `0x004b9aed..0x004b9af9`) |
| `+0x3c` | `int32` | Intervalo de ataque (`attack_speed`, em ticks de `0,05 s`) | Convertido para golpes/s (`%4.2f %s`, `0x004b9b14..0x004b9b5e`) |
| `+0x6c` / `+0x70` | `int32` / `int32` | Ataque mágico mínimo / máximo | `%d-%d` (`0x004b9bf9..0x004b9c05`) |
| `+0x74..+0x84` | `int32[5]` | 5 Defesas mágicas (Metal, Madeira, Água, Fogo, Terra) | `%d` + redução `%` (`0x004b9cd3..0x004b9ee3`) |
| `+0x88` | `int32` | Defesa física (`defense`) | `Txt_PhyDefense` (`%d` + redução `%`, `0x004b9c4e..0x004b9cc8`) |
| `+0x8c` | `int32` | Esquiva (`armor` / `Dodge`) | `%d` (`0x004b9b9a`) |

Em `EBP` (propriedades básicas): `+0x00` = nível $L$, `+0x08` = `HP` atual, `+0x0c` = `MP` atual, `+0x14` = `SP` (`Txt_SP`), `+0x18` = pontos livres de atributo (`status_point`, subtraído de `[ESI+0x164]` pendente).

## 3. Fórmulas aritméticas comprovadas no código do cliente

### F1 — Redução percentual de dano por Defesa Física e 5 Defesas Mágicas

- **Endereços:** `0x004b9c7b..0x004b9ca2` (Física), `0x004b9cf6..0x004b9d13` (Metal), `0x004b9d67..0x004b9d84` (Madeira), `0x004b9dd8..0x004b9df5` (Água), `0x004b9e4c..0x004b9e6c` (Fogo), `0x004b9ec3..0x004b9ee3` (Terra).
- **Expressão matemática:**
  $$\text{DmgReduce}(\text{Def}, L) = \min\!\left(90,\ \left\lfloor \frac{100 \times \text{Def}}{\text{Def} + 40 L - 25} \right\rfloor\right)$$
- **Variáveis e unidades:** $\text{Def} \in \mathbb{Z}$ (pontos de defesa física ou mágica elementar em `ROLEEXTPROP`), $L \in \mathbb{Z}$ (nível do personagem em `[EBP+0x00]`); resultado em pontos percentuais inteiros (`%`).
- **Arredondamento e condições:** divisão inteira com sinal `CDQ; IDIV ECX` (truncamento em direção a zero); teto rígido `CMP EAX, 0x5a` (`90%`). Sem verificação explícita de denominador zero (para $L \ge 1$ e $\text{Def} \ge 0$, $\text{Def} + 40L - 25 \ge 15 > 0$).
- **Papel arquitetural:** cálculo de exibição no tooltip/painel do cliente (para um alvo de mesmo nível $L$); o dano real em combate permanece sob autoridade do servidor.
- **Confiança:** **Alta** (instruções idênticas verificadas 6 vezes).

### F2 — Taxa de Acerto Crítico (`CECHostPlayer::GetCritRate`)

- **Endereços:** `0x0045d240..0x0045d42c` (chamada em `0x004b9c29` para `Txt_Critical`, formato `%d%%`).
- **Expressão matemática:**
  $$\text{CritRate}(\%) = \text{ClassConfig}[p].\text{crit\_rate} + \left\lfloor (100 \times \text{AGI}) \times 0.0005 + 0.001 \right\rfloor + \sum_{i \in \text{Equip}} \text{EquipCrit}(i) + \sum_{s \in \text{Sets}} \text{SetCrit}(s)$$
  Simplificando a parcela de agilidade: $(100 \times \text{AGI}) \times 0.0005 = \text{AGI} / 20$ (ou seja, **+1% de crítico a cada 20 pontos de Agilidade**).
- **Variáveis e unidades:** $p$ = profissão/classe (`[EBP+0x5d4]`, consultada na tabela `DATA_TYPE = 0x48` de `elements.data`, campo `+0x70`); $\text{AGI}$ = agilidade (`[EBP+0x474]`); constantes `0x0083f5bc = 0.0005f` e `0x0083dea8 = 0.001f`; soma de bônus de itens equipados via `0x00488880` (`CECIvtrEquip`) e conjuntos de equipamento via `0x0048ae90` (com deduplicação de ID de conjunto). Resultado em `%` inteiro.
- **Arredondamento:** conversão float→int via `_ftol` (`0x00800b14`, truncamento após soma do epsilon `+0.001f` para evitar erro de representação binária em múltiplos exatos de 20).
- **Confiança:** **Alta** (instruções FPU, constantes e loop de equipamentos verificados).

### F3 — Velocidade de Ataque (Golpes por Segundo — APS)

- **Endereços:** `0x004b9b14..0x004b9b5e`.
- **Expressão matemática:**
  $$\text{APS}(\text{ticks}) = \begin{cases} 0 & \text{se } \text{ticks} = 0 \\ \dfrac{1.0}{\text{ticks} \times 0.05} = \dfrac{20.0}{\text{ticks}} & \text{se } \text{ticks} \neq 0 \end{cases}$$
- **Variáveis e unidades:** $\text{ticks} = \text{ROLEEXTPROP}[+0x3c]$ (`attack_speed`, unidade: ticks de `0,05 s` = `50 ms`); constantes `0x0083f374 = 0.05f` e `0x0083dbc0 = 1.0f`; resultado `float32` promovido a `double` e formatado como `%4.2f %s` (golpes/segundo).
- **Confiança:** **Alta**.

### F4 — Preview de alocação manual de pontos primários

- **Endereços:** `0x004b9a17..0x004b9acb`.
- **Expressão:** $\text{Stat}_{\text{ui}} = \text{Stat}_{\text{server}} + \Delta_{\text{pendente}}$ (para `STR`, `AGI`, `VIT`, `INT`) e $\text{PontosLivres}_{\text{ui}} = \text{PontosLivres}_{\text{server}} - \Delta_{\text{total}}$.
- **Confiança:** **Alta** (cálculo puramente visual até confirmação no servidor).

## 4. Identificação semântica em `elements.data` por consumidor real

- **`List 71` (`offset 15.163.758`, `160 B × 8` registros) = `CHARRACTER_CLASS_CONFIG` (`DATA_TYPE = 0x48`):**
  - **Comprovado por código consumidor em `0x0045d281..0x0045d2bc`:** itera `ID_SPACE_CONFIG (5)` buscando `DATA_TYPE == 0x48`, compara `[rec + 0x44]` com a profissão do jogador (`0..7`) e lê `[rec + 0x70]` como taxa base de crítico (`%`).
  - Registros reais observados em `/samples/elements.data`:

| Índice | ID | Nome (`UTF-16LE`) | `+0x44` (`profession`, comprovado) | `+0x70` (`base_crit_rate`, comprovado) | Campos observados ainda `UNVERIFIED` (`+0x48`, `+0x60..+0x6c`, `+0x8c..+0x90`) |
|---:|---:|---|---:|---:|---|
| 0 | 2 | `Guerreiro` | `0` | `1%` | `+48=2`; floats `2.0, 5.0, 3.0, 5.0`; `1.0, 0.0` |
| 1 | 3 | `Mago` | `1` | `1%` | `+48=2`; floats `2.0, 4.8, 3.0, 5.0`; `0.2, 1.0` |
| 2 | 4 | `Monge` | `2` | `2%` | `+48=2`; floats `2.0, 5.2, 3.0, 5.2`; `1.0, 0.0` |
| 3 | 5 | `Feiticeira` | `3` | `1%` | `+48=4`; floats `2.0, 5.1, 3.0, 5.0`; `0.6, 0.6` |
| 4 | 6 | `Bárbaro` | `4` | `1%` | `+48=4`; floats `2.0, 4.9, 3.0, 5.0`; `1.0, 0.0` |
| 5 | 7 | `Fada Cativante` | `5` | `1%` | `+48=16`; floats `2.0, 5.5, 3.1, 5.5`; `0.5, 1.0` |
| 6 | 8 | `Arqueiro` | `6` | `1%` | `+48=8`; floats `2.0, 5.2, 3.0, 5.0`; `1.0, 0.0` |
| 7 | 9 | `Sacerdote` | `7` | `1%` | `+48=8`; floats `2.0, 4.8, 3.0, 5.0`; `0.2, 1.0` |

- **`List 72` (`offset 15.165.042`, `612 B × 1` registro, `"Tabela de Revisão de Dados 1"`):** contém tabela de ajuste por diferença de nível (`40, 30, 25, 20` com multiplicadores float `1.0f`, etc.), **não** é a tabela de XP por nível. A origem da inicialização da tabela `0x008f7be0` (`GetLevelUpExp`) permanece `PENDING`.

## 5. Comparação com decisões e fórmulas do projeto oficial `REA-Perfect-World` (somente leitura)

| Aspecto | Projeto oficial `REA-Perfect-World` | Evidência no cliente legado 1.2.6 (`LAB-005D`) | Diferença / Nota |
|---|---|---|---|
| **Atributos primários (`DEC-005`)** | 4 atributos fundamentais aprovados: `STR`, `AGI`, `INT`, `VIT` (sistema híbrido extensível). | Exatamente 4 atributos primários confirmados em `ROLEEXTPROP` (`VIT`, `INT`, `STR`, `AGI`) e `CDlgCharacter`. | **Alinhado** na base inicial de 4 atributos; extensibilidade do REA é evolução de design. |
| **Progressão / XP (`DEC-006`, `FML-001`)** | Progressão infinita sem teto; `FML-001` (`100 × n^1.65`) é `EXPERIMENTAL`. | Cliente legado usa tabela discreta fixa por nível em `0x008f7be0` (`0x00468300`). | Legado é tabular finito; REA propõe fórmula configurável sem teto. |
| **Redução por Defesa (`DEC-007`)** | Fórmulas de combate `EXPERIMENTAL` / pendentes de validação no Balance Engine. | Fórmula hiperbólica inteira comprovada no cliente: $\min(90, \lfloor 100D/(D + 40L - 25)\rfloor)\%$, dependente do nível $L$ e com teto de `90%`. | Boa referência empírica para futuras simulações do Balance Engine (sem alterar `DEC-007`). |
| **Esquiva (`FML-003`)** | `FML-003` (`EXPERIMENTAL`): $E(a) = 80 \cdot a/(a+300)$. | No cliente 1.2.6, a esquiva (`armor` em `[EDI+0x8c]`) é exibida como inteiro bruto vindo do servidor; a fórmula de acerto/esquiva reside no servidor. | Não há fórmula de `%` de esquiva no código do cliente. |
| **Crítico e Equipamentos (`DEC-007`, `DEC-008`)** | Equipamentos e conjuntos integrados ao Balance Engine; coeficientes `PENDING`. | Comprovado no cliente: base por classe (`1%` ou `2%`) + `⌊AGI/20⌋` + soma de equipamentos + soma deduplicada de conjuntos (`0x0045d240`). | Confirma acoplamento direto entre classe, `AGI`, equipamentos e conjuntos. |

## 6. Evidências e scripts persistidos

- Scripts adicionados em `D:\REA-PW-Lab\scripts\`: `Lab005DCharStatsRecon.java`, `Lab005DCharacterFormulas.java`, `Lab005DExactFormulasAndTables.java`, `Lab005DInspectCharLists.java` e `Lab005DDumpCharTables.java`.
- Artefatos persistidos no volume privado `rea-pw-lab-data`:

| Artefato privado | SHA-256 | Conteúdo |
|---|---|---|
| `/data/evidence/lab005d-charstats-recon.json` | `935bfa5e5cc5c3d7251a81c5b2492fd2e66c2144823ad78c0820c36eface2dcb` | 23 símbolos `ELEMENTSKILL.DLL` + xrefs de `CDlgCharacter` e `CECHostPlayer` |
| `/data/evidence/lab005d-character-formulas.json` | `6cea8f1fdbff9ac17308403b2a854581ef433d2dd0a49b5f2f689b19c5e57439` | análise aritmética/FPU de `CDlgCharacter` (`0x004b9450..0x004bac00`) |
| `/data/evidence/lab005d-exact-formulas.json` | `600550222fb92761a6004681027b8db032198593470325c5dd688fb44745efbd` | disassembly exato de `0x004b9980..0x004b9f20`, `0x00468300` e `0x0045d240` |
| `/data/evidence/lab005d-class-and-exp-tables.json` | `ffc41943753258180f7defe307136048b85e36cddf373f5414f799bd24207bb3` | registros de `List 71` (`CHARRACTER_CLASS_CONFIG`) e amostra de `List 72` |

## 7. Limitações e próximos passos

- **Limitações:** as fórmulas que derivam `HP`, `MP`, `PAtk`, `MAtk`, `PDef`, `MDef`, `Precisão` e `Esquiva` a partir de `STR/AGI/VIT/INT` + nível + classe não existem no cliente `elementclient-126.exe`, pois o cliente apenas exibe os valores finais sincronizados em `ROLEEXTPROP` pelo servidor. Os campos `+0x48..+0x6c` e `+0x8c..+0x90` de `List 71` não receberam nomeação semântica definitiva por falta de consumidor rastreado no cliente.
- **Próximos passos recomendados:**
  1. Rastrear quem preenche `0x008f7be0` (`GetLevelUpExp`) para localizar a tabela exata de XP por nível no cliente/dados.
  2. Rastrear `0x00488880` (`CECIvtrEquip`) e `0x0048ae90` (conjuntos) para documentar como bônus de equipamentos e addons são lidos pelo cliente.
  3. Caso exista binário/material autorizado do servidor (`gs` / `gamed`) no escopo futuro do projeto, direcionar a verificação das fórmulas autoritativas de `HP`/`MP`/`PAtk`/`MAtk`/`Precisão`/`Esquiva` para esse alvo isolado.


---

## 8. D02 — Ataque, defesa e cálculo de dano

### 8.1 Escopo e verificação arquitetural (cliente vs. servidor)

A investigação D02 auditou `elementclient-126.exe` (via projeto Ghidra headless `/data/ghidra-projects/lab005b` em modo somente leitura, sem análise global) e `List 72` (`PARAM_ADJUST_CONFIG`) de `/samples/elements.data` para determinar quais operações de combate são efetivamente computadas no cliente e quais são apenas recebidas ou exibidas.

| Mecânica de combate | Calculada no cliente? | Autoridade / Origem | Evidência em `elementclient-126.exe` |
|---|---|---|---|
| **Ataque físico mín./máx.** | **Não** | Servidor (`ROLEEXTPROP` `+0x34` / `+0x38`) | Apenas formatado para exibição em `CDlgCharacter::RefreshHostDetails` (`0x004b9b50..0x004b9b80`). |
| **Ataque mágico mín./máx.** | **Não** | Servidor (`ROLEEXTPROP` `+0x6c` / `+0x70`) | Apenas formatado para exibição em `CDlgCharacter::RefreshHostDetails` (`0x004b9bb0..0x004b9be0`). |
| **Dano efetivo em combate** (`Df = Db × (1 - R)`) | **Não** | Servidor (`gs`) | Nenhuma rotina de rolagem ou aplicação de dano foi encontrada no cliente; dano exibido na tela chega por pacotes de combate. |
| **Redução de dano (%) por defesa** (Física + 5 elementais) | **Sim (exibição UI)** | Cliente UI (não presumir idêntica ao `gs`) | Exatamente **6 ocorrências** no `.text` inteiro (`0x004b9c98`, `0x004b9d09`, `0x004b9d7a`, `0x004b9deb`, `0x004b9e62`, `0x004b9ed9`), todas em `CDlgCharacter::RefreshHostDetails`. |
| **Multiplicador de dano crítico** (ex.: `2×`) | **Não** | Servidor (`gs`) | Nenhuma aplicação de multiplicador de dano crítico no cliente; apenas a **taxa (%) de crítico** é calculada localmente (`0x0045d240`). |
| **Taxa de acerto crítico (%)** | **Sim** | Cliente (`CECHostPlayer::GetCritRate`) | Calculada em `0x0045d240` a partir de `List 71`, `AGI`, equipamentos e conjuntos. |
| **Precisão, esquiva e probabilidade de acerto** | **Não** | Servidor (`ROLEEXTPROP` `+0x30` e `+0x8c`) | `attack` (`+0x30`) e `armor` (`+0x8c`) são exibidos apenas como inteiros brutos; nenhuma conversão para probabilidade de acerto/esquiva existe no cliente. |
| **Diferença de nível atacante × defensor** (`List 72`) | **Não** | Servidor (`gs`) | Auditoria de todos os 4 chamadores de `get_first_data_id` (`0x0060c290`) e todos os 200 chamadores de `get_data_ptr` (`0x0060cd70`) comprovou **0 consumidores** de `DATA_TYPE = 0x49` (`List 72`) no cliente. |
| **Velocidade de ataque (APS) e intervalo (s)** | **Sim (exibição UI)** | Cliente UI (ticks de `50 ms` do servidor) | Confirmada em 3 locais: `CDlgCharacter` (`0x004b9b14..0x004b9b3d`), tooltip de arma `CECIvtrWeapon` (`0x00493716..0x0049372b`) e tooltip de equipamento `CECIvtrEquip` (`0x00488fa3..0x00488fad`). |

---

### 8.2 Fórmulas comprovadas no cliente (D02)

> [!IMPORTANT]
> As fórmulas abaixo são **comprovadas no código do cliente para fins de exibição/UI** (`CONFIRMED_CLIENT_UI`). Não se deve presumir que o servidor (`gs`) utilize expressões idênticas sem análise direta do binário do servidor.

#### `F-D02-1` — Redução percentual por defesa (Física, Metal, Madeira, Água, Fogo, Terra)
- **Endereços:** `0x004b9c98` (Física), `0x004b9d09` (Metal), `0x004b9d7a` (Madeira), `0x004b9deb` (Água), `0x004b9e62` (Fogo), `0x004b9ed9` (Terra) — todas em `CDlgCharacter::RefreshHostDetails`.
- **Expressão matemática:**
  $$R_{\text{UI}}(D, L) = \min\!\left(90,\; \operatorname{trunc}\!\left(\frac{100 \cdot D}{D + 40L - 25}\right)\right)\%$$
- **Variáveis e unidades:** $D \in \mathbb{Z}$ = valor da defesa respectiva em `ROLEEXTPROP` (`+0x74` física, `+0x78..+0x88` resistências elementais); $L \in \mathbb{Z}_{\ge 1}$ = nível do personagem. Resultado em percentual inteiro (`%`).
- **Arredondamento e limites:** divisão inteira com sinal `CDQ; IDIV` (truncamento em direção a zero); teto explícito em `0x5a` (`90%`). Denominador $D + 40L - 25 > 0$ para todo $L \ge 1, D \ge 0$.
- **Confiança:** `HIGH` (6/6 ocorrências de `IDIV` + cap `90` no `.text` auditadas).
- **Exemplos numéricos sintéticos:**
  - $L = 1,\; D = 15 \Rightarrow \operatorname{trunc}(1500 / (15 + 40 - 25)) = \operatorname{trunc}(1500/30) = 50\%$
  - $L = 50,\; D = 1975 \Rightarrow \operatorname{trunc}(197500 / (1975 + 2000 - 25)) = \operatorname{trunc}(197500/3950) = 50\%$
  - $L = 100,\; D = 4000 \Rightarrow \operatorname{trunc}(400000 / (4000 + 4000 - 25)) = \operatorname{trunc}(400000/7975) = 50\%$
  - $L = 100,\; D = 50000 \Rightarrow \min(90,\; \operatorname{trunc}(5000000/53975)) = \min(90,\; 92) = 90\%$ (teto aplicado).

#### `F-D02-2` — Intervalo de ataque e ataques por segundo (APS)
- **Endereços:**
  - `0x004b9b14..0x004b9b3d` (`CDlgCharacter::RefreshHostDetails`, lê `ROLEEXTPROP[+0x3c]`)
  - `0x00493716..0x0049372b` (`CECIvtrWeapon`, lê `[ESI+0xd0]`)
  - `0x00488fa3..0x00488fad` (`CECIvtrEquip`, conversão de ticks para segundos)
- **Constantes de ponto flutuante comprovadas em `.rdata`:**
  - `0x0083f374 = 0.05f` (`50 ms` por tick de servidor)
  - `0x0083dbc0 = 1.0f`
- **Expressões matemáticas:**
  $$\Delta t(t) = t \cdot 0.05\;\text{s}$$
  $$\text{APS}(t) = \begin{cases} 0, & \text{se } t = 0 \\ \dfrac{1.0}{t \cdot 0.05} = \dfrac{20.0}{t}\;\text{ataques/s}, & \text{se } t \ne 0 \end{cases}$$
- **Variáveis, arredondamento e limites:** $t \in \mathbb{Z}_{\ge 0}$ = intervalo em ticks (`50 ms/tick`). Cálculo em `float32`/x87 (`FMUL`, `FDIVR`), guarda explícita para $t = 0$ evitando divisão por zero; exibição formatada como ponto flutuante (ex.: `%.2f`).
- **Confiança:** `HIGH`.
- **Exemplos numéricos sintéticos:**
  - $t = 20\;\text{ticks} \Rightarrow \Delta t = 1.00\;\text{s},\; \text{APS} = 1.00\;\text{atk/s}$
  - $t = 16\;\text{ticks} \Rightarrow \Delta t = 0.80\;\text{s},\; \text{APS} = 1.25\;\text{atk/s}$
  - $t = 10\;\text{ticks} \Rightarrow \Delta t = 0.50\;\text{s},\; \text{APS} = 2.00\;\text{atk/s}$
  - $t = 4\;\text{ticks} \Rightarrow \Delta t = 0.20\;\text{s},\; \text{APS} = 5.00\;\text{atk/s}$

#### `F-D02-3` — Taxa de acerto crítico (%)
- **Endereço:** `0x0045d240` (`CECHostPlayer::GetCritRate`, já demarcada em D01 e consolidada com exemplos sintéticos em D02).
- **Expressão matemática:**
  $$\text{Crit}(\text{cls}, \text{AGI}, B_{\text{eq}}) = \text{ClassConfig}[\text{cls}].\text{crit\_rate} + \left\lfloor (100 \cdot \text{AGI}) \cdot 0.0005 + 0.001 \right\rfloor + B_{\text{eq}}$$
  Equivalente aritmético (para $\text{AGI} \ge 0$): $+1\%$ a cada `20` pontos de `AGI` (o `+0.001` compensa imprecisão binária de `float` antes do truncamento inteiro).
- **Condições e limites:** `ClassConfig` provém de `List 71` (`1%` para a maioria das classes; `2%` para `cls=2` Monge); $B_{\text{eq}}$ soma bônus de equipamentos e conjuntos deduplicados (detalhamento reservado para D04). Não foi observado teto explícito em `0x0045d240`.
- **Confiança:** `HIGH`.
- **Exemplos numéricos sintéticos (sem equipamentos, $B_{\text{eq}} = 0$):**
  - Guerreiro (`cls = 0`, base `1%`), $\text{AGI} = 19 \Rightarrow 1 + \lfloor 0.951 \rfloor = 1\%$
  - Guerreiro (`cls = 0`, base `1%`), $\text{AGI} = 20 \Rightarrow 1 + \lfloor 1.001 \rfloor = 2\%$
  - Arqueiro (`cls = 6`, base `1%`), $\text{AGI} = 300 \Rightarrow 1 + \lfloor 15.001 \rfloor = 16\%$
  - Monge (`cls = 2`, base `2%`), $\text{AGI} = 100 \Rightarrow 2 + \lfloor 5.001 \rfloor = 7\%$

---

### 8.3 Auditoria da Lista 72 (`PARAM_ADJUST_CONFIG`) em `elements.data`

- **Ausência de consumidores no cliente (comprovada):**
  - Os **4 chamadores** de `elementdataman::get_first_data_id` (`0x0060c290`) foram auditados individualmente:
    1. `0x0042db83` (`ID_SPACE = 0`)
    2. `0x0045d278` (`ID_SPACE = 5`, `DATA_TYPE = 0x48` = `List 71` `CHARRACTER_CLASS_CONFIG`)
    3. `0x00533fc6` (`ID_SPACE = 0`, `DATA_TYPE = 0x5d`)
    4. `0x00623a76` (construtor interno de índices de `elementdataman`)
  - Os **200 chamadores** de `elementdataman::get_data_ptr` (`0x0060cd70`) foram auditados: **0 referências** a `DATA_TYPE = 0x49` (`List 72`).
  - **Conclusão:** `List 72` é carregada pelo loader compartilhado de `elements.data`, mas **não é consumida pelo cliente** — é tabela autoritativa do servidor (`gs`).
- **Estrutura serializada confirmada em `/samples/elements.data`:**
  - Localização: offset `15,165,042`, 1 registro de `612` bytes (`id = 10`, nome UTF-16LE `"Tabela de Revisão de Dados 1"`).
  - **Tabela principal (`offset +68..+451`, 16 linhas × 24 bytes):** cada linha contém 1 `int32` (`level_diff`) seguido de 5 `float32` (`f1..f5`):

| `level_diff` | `f1` | `f2` | `f3` | `f4` | `f5` |
|---:|---:|---:|---:|---:|---:|
| `+40` | `0.05` | `0.05` | `1.00` | `0.20` | `1.00` |
| `+30` | `0.10` | `0.10` | `1.00` | `0.40` | `1.00` |
| `+25` | `0.20` | `0.20` | `1.00` | `0.60` | `1.00` |
| `+20` | `0.30` | `0.30` | `1.00` | `0.70` | `1.00` |
| `+15` | `0.40` | `0.40` | `1.00` | `0.80` | `1.00` |
| `+11` | `0.50` | `0.50` | `1.00` | `0.90` | `1.00` |
| `+8` | `0.60` | `0.60` | `1.00` | `1.00` | `1.00` |
| `+5` | `0.70` | `0.70` | `1.00` | `1.00` | `1.00` |
| `+3` | `0.80` | `0.80` | `1.00` | `1.00` | `1.00` |
| `-2` | `1.00` | `1.00` | `1.00` | `1.00` | `1.00` |
| `-5` | `1.05` | `1.05` | `1.00` | `1.00` | `0.95` |
| `-8` | `1.10` | `1.10` | `1.00` | `1.00` | `0.90` |
| `-11` | `1.15` | `1.15` | `1.00` | `1.00` | `0.80` |
| `-15` | `1.20` | `1.20` | `1.00` | `1.00` | `0.70` |
| `-20` | `1.20` | `1.20` | `1.00` | `1.00` | `0.50` |
| `-40` | `1.20` | `1.20` | `1.00` | `1.00` | `0.25` |

  - **Vetor final (`offset +452..+547`):** sequência de `float32` em pares (`1.0, 1.0, 1.0, 1.0, 1.2, 1.2, 1.4, 1.4, 1.64, 1.64, 1.85, 1.85, 2.1, 2.1, ...`), seguida de zeros até o fim do registro (`+612`).
  - **Status semântico:** os papéis exatos de `f1..f5` (possivelmente ajustes de XP, espírito, dinheiro, drop, dano/defesa por diferença de nível ou tamanho de grupo no vetor final) permanecem **`HYPOTHESIS / SERVER_AUTHORITATIVE`** por inexistência de consumidor no cliente.

---

### 8.4 Comparação somente leitura com `REA-Perfect-World` (`FORMULA_CATALOG.md` / `DEC-007`)

> Nenhuma alteração foi feita no repositório oficial `D:\Claude\REA-Perfect-World`.

| Fórmula REA (`DEC-007`) | Especificação atual no REA (`EXPERIMENTAL`) | Evidência no cliente legado 1.2.6 (`D02`) | Relação / Divergência |
|---|---|---|---|
| **`FML-011`** (Redução por defesa) | $R(D) = D / (D + K)$ | $R_{\text{UI}}(D,L) = \min(90, \operatorname{trunc}(100D / (D + 40L - 25)))\%$ | **Mesma família hiperbólica**; no legado UI, $K(L) = 40L - 25$ varia com o nível e há teto rígido em `90%`. |
| **`FML-012`** (Dano final) | $D_f = D_b \cdot (1 - R)$ | Ausente no cliente (autoridade do servidor `gs`). | Sem contraparte verificável no cliente; requer análise do servidor para validação histórica. |
| **`FML-013`** (Taxa de crítico) | Assintótica saturante (`EXPERIMENTAL`) | Linear discreta em degraus: $\text{base}(\text{cls}) + \lfloor \text{AGI}/20 \rfloor + B_{\text{eq}}$ | **Divergente**: legado usa degrau linear sem assíntota; REA adota curva assintótica. |
| **`FML-003` / `FML-014`** (Esquiva / Acerto) | $E(a) = 80a/(a+300)$ / probabilidade assintótica | Ausente no cliente (`attack` e `armor` são inteiros brutos vindos do servidor). | Sem fórmula no cliente; resolução de acerto/esquiva é 100% server-side. |
| **`FML-015`** (Velocidade de ataque) | Curva assintótica contínua | Discreta em ticks de `50 ms`: $\Delta t = 0.05t$, $\text{APS} = 20/t$ | **Divergente**: legado é quantizado por tick de servidor (`50 ms`), gerando degraus discretos de APS (ex.: `1.00`, `1.25`, `2.00`, `5.00`). |

---

### 8.5 Evidências e scripts persistidos (D02)

- Scripts adicionados em `D:\REA-PW-Lab\scripts\`: `Lab005DD02CombatRecon.java`, `Lab005DD02Details.java`, `Lab005DDumpList72.java`.
- Artefatos persistidos no volume privado `rea-pw-lab-data`:

| Artefato privado | SHA-256 | Conteúdo |
|---|---|---|
| `/data/evidence/lab005d-d02-combat-recon.json` | `7fd76eaa1e327f13d9af76e804d0a0951d95201ef8d7065720c5696619fed28a` | varredura de `idiv`+cap `90`, constantes `0.05f`/`1.0f`, chamadores de `get_first_data_id` e `get_data_ptr` |
| `/data/evidence/lab005d-d02-details.json` | `bcc7949503a217a0823f22b6f2c9092f8b36df96d9d9199bbe1e6a1f4fda1544` | disassembly dos 6 blocos de defesa, 3 blocos de APS/intervalo e auditoria dos 200 chamadores de `get_data_ptr` |
| `/data/evidence/lab005d-list72-param-adjust.json` | `19cd25190a84cccd6c98b576bfe80cd30f01f980660a897397b5fd2b85d5a5f7` | dump integral de `List 72` (`PARAM_ADJUST_CONFIG`, 16 linhas + vetor final de floats) |

### 8.6 Limitações e próximos passos (após D02)

- **Limitações:** cálculo real de dano mínimo/máximo, redução aplicada no servidor, multiplicador de dano crítico, probabilidade de acerto/esquiva e aplicação de `List 72` residem no servidor (`gs`), fora do escopo do executável cliente `elementclient-126.exe`.
- **Próximos passos sugeridos:**
  1. **D03 (Habilidades e buffs):** investigar `ElementSkill.dll` e consumidores de habilidades no cliente (custos, cooldowns, alcance e modificadores de exibição).
  2. **D04 (Equipamentos, addons e conjuntos):** rastrear `CECIvtrEquip` (`0x00488880`), `CECIvtrWeapon` e a rotina de conjuntos (`0x0048ae90`) para mapear como atributos e bônus de itens são agregados.
  3. **D05 (Experiência e progressão):** localizar o preenchimento da tabela `0x008f7be0` usada por `GetLevelUpExp` (`0x00468300`).


---

## 9. D03 — Habilidades, buffs e efeitos

### 9.1 Arquitetura da interface `ElementClient` ↔ `ElementSkill.dll`

A análise estática segmentada de `elementclient-126.exe` (Ghidra headless `/data/ghidra-projects/lab005b`, `-noanalysis -readOnly`) comprovou que **toda a definição paramétrica de habilidades, estados visuais e ícones de buffs/debuffs é encapsulada em `ElementSkill.dll`** (namespace `GNET`, versão obrigatória `0xf = 15` validada na inicialização em `0x0042a798`; em caso de divergência exibe `"ElementSkill's version is incorrect!"` e encerra).

O cliente importa exatamente **23 símbolos** de `ELEMENTSKILL.DLL` (IAT `0x0083d030..0x0083d088`). Todos os 23 símbolos e seus pontos de chamada no `.text` foram rastreados:

| IAT | Símbolo (`GNET::...`) | Assinatura demangled | Chamadas no `.text` | Papel no cliente |
|---|---|---|---|---|
| `0x0083d030` | `ElementSkill::GetVersion` | `static int GetVersion()` | 1 (`0x0042a798`) | Valida ABI `== 15` (`0xf`) no boot. |
| `0x0083d034` | `ElementSkill::GetType` | `static char GetType(uint id)` | 5 (`0x00445257`, `0x0045a901`, `0x00473c46`, `0x0047c4b8`, `0x004f77d1`) | Classifica tipo (`1`=ataque, `3`=maldição/debuff, `5`=passiva, `7`=especial/combo, `9`=produção). |
| `0x0083d038` | `ElementSkill::SetLevel` | `static int SetLevel(uint id, int lvl)` | 2 (`0x0045058b`, `0x0045079b`) | Sincroniza nível aprendido na tabela global da DLL ao receber pacote do servidor. |
| `0x0083d03c` | `ElementSkill::SetAbility` | `static int SetAbility(uint id, int ab)` | 1 (`0x0045190e`) | Atualiza proficiência/habilidade de produção recebida do servidor. |
| `0x0083d040` | `ElementSkill::LearnCondition` | `static int LearnCondition(uint id, LearnRequirement& req, int lvl)` | 1 (`0x0045aa0b`) | Valida localmente pré-requisitos de aprendizagem/evolução antes de exibir/solicitar ao servidor. |
| `0x0083d044` | `ElementSkill::GetExecuteTime` | `static int GetExecuteTime(uint id, int lvl)` | 2 (`0x0044547f`, `0x0046f5f1`) | Tempo de execução (ms) usado para interpolação de deslocamento e velocidade de animação. |
| `0x0083d048` | `ElementSkill::LoadSkillData` | `static void LoadSkillData(void* buf)` | 1 (`0x00450238`) | Carrega lista de habilidades do personagem enviada pelo servidor no login/sync. |
| `0x0083d04c` | `ElementSkill::PetLearn` | `static int PetLearn(uint id, PetRequirement& req, int lvl)` | 1 (`0x0045ac13`) | Valida pré-requisitos de aprendizagem de habilidades de mascote (até 16 habilidades). |
| `0x0083d050` | `ElementSkill::Condition` | `static int Condition(uint id, UseRequirement& req, int lvl)` | 1 (`0x0045aafa`) | Valida pré-condições de uso (MP, Chi/AP, forma, arma, slots livres, munição); retorna `0` (OK) ou código de erro `1..10`. |
| `0x0083d054` | `ElementSkill::GetAbilityPercent` | `static int GetAbilityPercent(uint id)` | 1 (`0x0045ac35`) | Percentual de proficiência para UI de habilidades de produção. |
| `0x0083d058` | `ElementSkill::GetName` | `static const wchar_t* GetName(uint id)` | 1 (`0x00468d42`) | Nome localizado UTF-16LE (usado também para casar habilidades com `elements.data` `ID_SPACE=5`). |
| `0x0083d05c` | `ElementSkill::NextSkill` | `static uint NextSkill(uint id)` | 2 (`0x00468cec`, `0x00566e12`) | Iterador sequencial de todos os IDs de habilidades registrados na DLL (`0` inicia/termina). |
| `0x0083d060` | `VisibleState::Query` | `static const VisibleState* Query(int prof, int bit)` | 2 (`0x00473556`, `0x0047c83b`) | Consulta efeito visual (GFX via `vtable[+0xc]`) para cada bit `0..31` de estado visível (jogadores: `prof=[+0x5d4]`; NPCs: `prof=0x7f`). |
| `0x0083d064` | `ElementSkill::GetNativeName` | `static const char* GetNativeName(uint id)` | 2 (`0x0047b2ca`, `0x0047b4c6`) | Nome interno ASCII usado para montar caminhos de animações/ações de NPC/personagem. |
| `0x0083d068` | `ElementSkill::Create` | `static ElementSkill* Create(uint id, int lvl)` | 2 (`0x0049f6f6`, `0x0049f70c`) | Instancia núcleo da habilidade em `CECSkill` (fallback `Create(1, 1)` se retornar `NULL`). |
| `0x0083d06c` | `ElementSkill::Destroy` | `void __thiscall Destroy()` | 1 (`0x0049f77d`) | Destrói `m_pSkillCore` no destrutor de `CECSkill`. |
| `0x0083d070` | `TeamState::Query` | `static const TeamState* Query(int id)` | 4 (`0x004d3b9c`, `0x005024c3`, `0x00502acb`, `0x00506d44`) | Consulta ícone UI (via `vtable[+0x8]`) de buffs/debuffs ativos no jogador, alvo/NPC e membros do grupo. |
| `0x0083d074` | `ElementSkill::GetIcon` | `static const char* GetIcon(uint id)` | 3 (`0x004eda65`, `0x004f0178`, `0x004f7b30`) | Caminho do ícone da habilidade para diálogos e barra de atalhos. |
| `0x0083d078` | `ElementSkill::GetAbility` | `static int GetAbility(uint id)` | 1 (`0x00640735`) | Valor atual de proficiência da habilidade. |
| `0x0083d07c` | `ElementSkill::GetRequiredSp` | `static int GetRequiredSp(uint id, int lvl)` | 1 (`0x00506145`) | Custo em Alma (`SP`) para aprender/evoluir, exibido no diálogo de treino (`0x00506145`). |
| `0x0083d080` | `ElementSkill::GetEffect` | `static const char* GetEffect(uint id)` | 1 (`0x00566e26`) | Caminho de arquivo de efeito gráfico (`GFX`) pré-indexado no carregamento. |
| `0x0083d084` | `ElementSkill::GetRequiredBook` | `static int GetRequiredBook(uint id, int lvl)` | 2 (`0x0045a991`, `0x0045ab6f`) | ID do livro de habilidade exigido no inventário (`[host+0xb3c]`); ausência retorna erro `8`. |
| `0x0083d088` | `ElementSkill::GetRequiredMoney` | `static int GetRequiredMoney(uint id, int lvl)` | 1 (`0x00506153`) | Custo em moedas para aprender/evoluir, exibido junto a `GetRequiredSp` (`0x00506153`). |

---

### 9.2 Estruturas comprovadas no cliente (`CECSkill` e structs de pré-requisitos)

#### 1. `CECSkill` (`sizeof = 0x28` = 40 bytes, vtable `0x00842a1c`, construtor `0x0049f6e0`)

| Offset | Tipo | Campo / Semântica comprovada | Evidência |
|---:|---|---|---|
| `+0x00` | `void*` | `vtable` (`0x00842a1c`, destrutor `0x0049f750`) | `0x0049f6f0` |
| `+0x04` | `GNET::ElementSkill*` | `m_pSkillCore` (instância da DLL) | `0x0049f703`, `0x0049f776` |
| `+0x08` | `int32` | `m_idSkill` (ID numérico da habilidade) | `0x0049f71b` |
| `+0x0c` | `int32` | `m_iLevel` (nível atual; incrementado em `CECSkill::Rank` `0x0049f850` + `vtable[+0x3c]`) | `0x0049f71e`, `0x0049f850` |
| `+0x10` | `int32` | `m_iCoolCnt` (tempo restante de recarga em **ms**, decrementado em `CECSkill::Tick` `0x0049f7f0`) | `0x0049f7aa`, `0x0049f802` |
| `+0x14` | `int32` | `m_iCoolMax` (recarga total em **ms**, inicializada por `m_pSkillCore->vtable[+0x14]()`) | `0x0049f723`, `0x0049f7a7` |
| `+0x18` | `bool` | `m_bCooling` (`1` durante recarga; bloqueia novo cast local em `0x004568aa`) | `0x0049f7ad`, `0x0049f815` |
| `+0x1c` | `int32` | `m_iChargeCnt` (tempo decorrido de carga/canalização em **ms**, incrementado em `0x0049f82b`) | `0x0049f7d3`, `0x0049f82b` |
| `+0x20` | `int32` | `m_iChargeMax` (tempo máximo de carga em **ms**, ativado em `0x0049f7c0` se `vtable[+0x40]()` for verdadeiro) | `0x0049f7da`, `0x0049f835` |
| `+0x24` | `bool` | `m_bCharging` (`1` enquanto carrega; reacionar a mesma skill libera/dispara via `0x005a5a00` em `0x00456403..0x00456418`) | `0x0049f7dd`, `0x00456403` |

- **Armazenamento no `CECHostPlayer`:** habilidades ativas em `[host+0xbcc]` (contagem `[host+0xbd0]`, busca `0x0045a800`) e habilidades passivas/produção/especiais (`type ∈ {5, 7, 9}`) em `[host+0xbe4]` (contagem `[host+0xbe8]`, busca `0x0045a880`). Ambas as listas recebem `CECSkill::Tick` a cada frame (`0x004592b6`, `0x004592db`).

#### 2. `GNET::LearnRequirement` (`20 bytes`, preenchida em `0x0045a9bc..0x0045aa0b`)
- `[+0x00] level` (`[host+0x448]`)
- `[+0x04] sp` (`[host+0x45c]`, Alma)
- `[+0x08] money` (`[host+0x4fc]`, moedas)
- `[+0x0c] profession` (`[host+0x5d4]`, classe)
- `[+0x10] rank` (`[host+0x44c]`, cultivo/`level2`)

#### 3. `GNET::UseRequirement` (`24 bytes`, preenchida em `0x0045aa20..0x0045aafa`)
- `[+0x00] mp` (`[host+0x454]`, MP atual)
- `[+0x04] ap` (`[host+0x464]`, Chi/Vigor atual)
- `[+0x08] form` (`[host+0x560]`, forma/transformação/meio)
- `[+0x0c] weapon` (`sub_type` da arma no slot `0` se durabilidade `[+0x64] != 0` e utilizável)
- `[+0x10] freepackage` (slots vazios no inventário `[host+0xb3c]->0x004826d0()`)
- `[+0x14] arrow` (quantidade de munição/flechas no slot `11` (`0xb`) se utilizável)

---

### 9.3 Fórmulas e regras temporais comprovadas no cliente (D03)

1. **Atualização de recarga e carga (`F-D03-1`, `CECSkill::Tick` em `0x0049f7f0..0x0049f843`, confiança `HIGH`):**
   - Com $\Delta t_{\text{ms}} = \text{g\_pGame}\to\text{tickTime}$ (`[0x008f6b3c]+0x420`):
     $$C_{\text{cool}}(t + \Delta t) = \max(0,\; C_{\text{cool}}(t) - \Delta t_{\text{ms}}), \quad b_{\text{cool}} = \mathbb{I}(C_{\text{cool}} > 0)$$
     $$C_{\text{chg}}(t + \Delta t) = \min(C_{\text{chg,max}},\; C_{\text{chg}}(t) + \Delta t_{\text{ms}}), \quad b_{\text{chg}} = \mathbb{I}(C_{\text{chg}} < C_{\text{chg,max}})$$
   - *Exemplo sintético:* habilidade com `m_iCoolMax = 6000 ms`, após `3` ticks de `50 ms` ($\Delta t = 150\;\text{ms}$) $\Rightarrow C_{\text{cool}} = 5850\;\text{ms}$ (`m_bCooling = 1`); após `6000 ms` $\Rightarrow C_{\text{cool}} = 0$ (`m_bCooling = 0`).

2. **Velocidade de interpolação de deslocamento em habilidade (`F-D03-2`, `0x00445448..0x0044549c`, constante `0x0083f188 = 1300.0f`, confiança `HIGH`):**
   $$v_{\text{dash}} = \frac{1300.0 \cdot \sqrt{\Delta x^2 + \Delta y^2 + \Delta z^2}}{\text{GetExecuteTime}(\text{id}, \text{lvl})}$$
   - *Exemplo sintético:* distância $d = 10\;\text{m}$, `GetExecuteTime = 1000 ms` $\Rightarrow v_{\text{dash}} = 13.0\;\text{m/s}$.

3. **Taxa de reprodução de animação de habilidade (`F-D03-3`, `0x0046f5f1..0x0046f632`, constante `0x0083f17c = 1.2f`, confiança `HIGH`):**
   $$\text{rate}_{\text{anim}} = \frac{T_{\text{anim}}}{\text{GetExecuteTime}(\text{id}, 0)} \cdot \text{baseRate} \cdot 1.2$$
   - *Exemplo sintético:* $T_{\text{anim}} = 1000\;\text{ms}$, `GetExecuteTime = 1200 ms`, `baseRate = 1.0` $\Rightarrow \text{rate}_{\text{anim}} = 1.0$.

---

### 9.4 Buffs, debuffs, efeitos passivos, interrupções e autoridade de combate

| Aspecto | O que foi comprovado no cliente `elementclient-126.exe` | Autoridade |
|---|---|---|
| **Buffs/debuffs visuais (`VisibleState`)** | Máscara exata de **32 bits (`0..31`)** em jogadores (`[+0x348]`, `CMP EBX, 0x20` em `0x004736ad`) e NPCs (`[+0x218]`, `CMP EBX, 0x20` em `0x0047c8da`). O cliente apenas compara bit antigo vs. novo e anexa/remove o GFX retornado por `VisibleState::Query`. | **Servidor (`gs`)** |
| **Ícones de buffs/debuffs (`TeamState`)** | Vetor dinâmico de IDs `uint16` sincronizado pelo servidor (`[player+0x350/+0x354]`, `[npc+0x2f4/+0x2f8]`, `[teammate+0x4c/+0x50]`), resolvido para ícone via `TeamState::Query(id)->vtable[+0x8]()`. | **Servidor (`gs`)** |
| **Duração, acumulação (stacks), renovação e remoção de buffs** | **Não existem** contadores de duração, pilhas ou regras de renovação/remoção de buffs nas estruturas `VisibleState`/`TeamState` do cliente; o cliente reflete o conjunto de estados enviado pelo servidor. | **Servidor (`gs`)** |
| **Efeitos passivos** | Armazenados em lista separada (`[host+0xbe4]`, `type ∈ {5, 7, 9}`), mas os modificadores numéricos de atributos resultantes chegam já somados em `ROLEEXTPROP`. | **Servidor (`gs`)** |
| **Alcance, área de efeito, alvo, tempos de preparo (pray) e interrupções/imunidades** | Validação prévia local via `ElementSkill::Condition` e `CECSkill` (`m_pSkillCore`); execução real, cálculo de área/alvos, interrupções, resistências e imunidades ocorrem no servidor (e os metadados estáticos de cada skill ficam em `ElementSkill.dll`). | **Servidor (`gs`) + `ElementSkill.dll` (metadados)** |

---

### 9.5 Comparação somente leitura com `DEC-009`, `DEC-010` e `FORMULA_CATALOG.md`

> Nenhuma alteração foi feita no repositório oficial `D:\Claude\REA-Perfect-World`.

| Decisão / Fórmula REA | Modelo aprovado / `EXPERIMENTAL` no REA | Evidência no cliente legado 1.2.6 (`D03`) | Comparação |
|---|---|---|---|
| **`DEC-009`** (Sistema de habilidades) | Sistema híbrido modular (desbloqueio por nível, proficiência por uso, árvores, modificadores, maestria contínua compatível com progressão infinita). | Habilidades discretas por ID + nível inteiro (`CECSkill`), evoluídas por `level`, `SP` (Alma), `money`, `rank` (cultivo) e livro (`GetRequiredBook`), com proficiência (`GetAbility`/`GetAbilityPercent`) restrita a habilidades de produção. | O legado já separa ativas/passivas/produção e usa arquitetura de núcleo desacoplado (`ElementSkill.dll`), mas é finito e acoplado a cultivo/livros. |
| **`FML-020`..`FML-023`** (Maestria, dano, recarga e custo reduzidos) | Fórmulas analíticas contínuas `EXPERIMENTAL` com retorno decrescente ($M(s)$, $D_h$, $T_f$, $E_f$). | No cliente, recarga (`m_iCoolMax`) e tempos (`GetExecuteTime`) vêm prontos de `ElementSkill.dll` / pacotes do servidor; nenhuma dessas 4 fórmulas aparece em `elementclient-126.exe`. | Regras numéricas de dano/recarga/custo precisam ser verificadas em `ElementSkill.dll` (metadados) e no servidor (`gs`). |
| **`DEC-010`** (Recursos de combate) | **Opção A aprovada:** 3 recursos compartilhados — `HP` (Vida), `EP` (Energia) e `IP` (Impulso), sem barra `SP` separada. | `UseRequirement` (`0x0045aa20`) confirma uso exato de **MP** (`+0x454`) e **AP/Chi** (`+0x464`) junto a **HP** (`ROLEEXTPROP`), além de forma, arma, munição e espaço livre. | **Alinhamento estrutural direto** entre o trio clássico legado (`HP`, `MP`, `AP/Chi`) e o trio aprovado na `DEC-010` (`HP`, `EP`, `IP`). |
| **`FML-024`..`FML-030`** (Capacidades, regeneração, consumo e `IP`) | Expressões `EXPERIMENTAL` para `HPmax`, `EPmax`, regeneração e `IPnovo = clamp(IPatual + G - C, 0, IPmax)`. | Cliente não calcula geração/consumo de `MP`/`AP` nem `HPmax`/`MPmax`; apenas consulta valores atuais em `UseRequirement` e exibe valores recebidos do servidor. | Confirma separação limpa: cliente valida pré-condições de UI; servidor governa atualização de recursos. |

---

### 9.6 Proposta de extração mínima para autorização posterior (`ElementSkill.dll`)

Como todos os templates de habilidades, custos por nível (`GetRequiredSp`, `GetRequiredMoney`, `GetRequiredBook`), tempos (`GetExecuteTime`, `GetCoolingTime`), alcance/área/alvo e tabelas de `VisibleState`/`TeamState` residem dentro de **`ElementSkill.dll`**, propõe-se (mediante autorização explícita do usuário em lote futuro):

- **Arquivo único:** extrair apenas `element/ElementSkill.dll` do mesmo pacote `PW.zip` (cliente 1.2.6).
- **Destino privado:** `D:\REA-PW-Lab\data-samples\ElementSkill.dll`, registrando procedência, tamanho e SHA-256 completo.
- **Montagem isolada:** somente leitura em `/samples/ElementSkill.dll:ro`, importado em projeto Ghidra headless read-only **sem análise global** e **sem execução do binário**, para auditar exclusivamente os 23 exports já identificados e as estruturas de dados internas de habilidades.

---

### 9.7 Evidências, scripts, limitações e próximos passos (D03)

- Scripts adicionados em `D:\REA-PW-Lab\scripts\`: `Lab005DD03SkillsRecon.java`, `Lab005DD03CallSitesAndVtables.java`, `Lab005DD03DeepDive.java`, `Lab005DD03CastAndBuffs.java`.
- Artefatos persistidos no volume privado `rea-pw-lab-data`:

| Artefato privado | SHA-256 | Conteúdo |
|---|---|---|
| `/data/evidence/lab005d-d03-skills-recon.json` | `64844597949c75bc3f1086d28f9e0d706bbb645d75b36f8f772bbdfe710c3a47` | catálogo dos 23 símbolos de `ELEMENTSKILL.DLL` e strings RTTI de `CECSkill`/`CDlgSkill` |
| `/data/evidence/lab005d-d03-callsites-vtables.json` | `fd10e4d9d36355974c331bed80cf233f16a6ac727dbc55371c8d284118fcf9fe` | todos os pontos de chamada no `.text` dos 23 imports + vtables de `CECSkill`, `CDlgSkill*`, `CECIvtrSkill*` |
| `/data/evidence/lab005d-d03-deepdive.json` | `077f90d87673b6c09eb7ffafeec198342751962101b652b22c6cd61bad329175` | disassembly completo de `CECSkill`, `LearnRequirement`, `UseRequirement`, `PetRequirement`, `GetExecuteTime` e `VisibleState` |
| `/data/evidence/lab005d-d03-cast-buffs.json` | `a115404b6c1bb1887978c4faeec0ea5d894591ccf32c5d340451b7cda2c43d36` | limites 32-bit de `VisibleState`, listas ativa/passiva, `CECSkill::Tick`, erro de cast e constante `1300.0f` |

- **Limitações:** fórmulas internas de dano/alcance/área/custo por nível de cada habilidade estão fora de `elementclient-126.exe` (em `ElementSkill.dll` e no servidor `gs`); duração, pilhas, renovação, interrupção e imunidades de buffs são autoridade exclusiva do servidor.
- **Próximos passos sugeridos:**
  1. **D04 (Equipamentos, addons e conjuntos):** investigar `CECIvtrEquip` (`0x00488880`), `CECIvtrWeapon`, `CECIvtrSkillMat`/`CECIvtrSkillTome` e a agregação de conjuntos (`0x0048ae90`).
  2. **D05 (Experiência e progressão):** localizar o preenchimento da tabela `0x008f7be0` (`GetLevelUpExp`).
  3. **D03-B (opcional, mediante autorização):** extração mínima e análise estática isolada de `ElementSkill.dll`.


---

## 10. D03-B — ElementSkill.dll

### 10.1 Procedência, integridade e isolamento da amostra

- **Origem autorizada:** `D:\Claude\Perfect World\Para o REA\PW.zip` → entrada única `PW 126 CLIENTE/element/elementskill.dll` (timestamp `2008-05-06 22:44:42 -03:00`).
- **Destino privado:** `D:\REA-PW-Lab\data-samples\ElementSkill.dll` (montado exclusivamente em modo somente leitura em `/samples/ElementSkill.dll:ro`).
- **Tamanho:** `577,536` bytes (`0x8d000` bytes).
- **SHA-256:** `e52f6dad5044dbd2c62d2b3d24ef9fccee3bd89a3a8c391331b94a0532df4197`.
- **Projeto Ghidra separado:** `/data/ghidra-projects/lab005d-skilldll` (importado com `-noanalysis`, preservando integralmente `/data/ghidra-projects/lab005b`; todas as inspeções subsequentes executadas com `-noanalysis -readOnly`, sem execução do binário).

---

### 10.2 Estrutura da biblioteca, exportações e compatibilidade de versão

- **Seções PE (`ImageBase = 0x10000000`):** `.text` (`0x10001000..0x1004ffff`, `0x4f000` B), `.rdata` (`0x10050000..0x1005ffff`, `0x10000` B), `.data` (`0x10060000..0x1009afff`, `0x3b000` B), `.reloc` (`0x1009b000..0x100a8fff`, `0xe000` B). Sem RTTI (`/GR-`).
- **Exportações:** **86 símbolos C++ nomeados** (`Ordinal_1..86`) nas classes `GNET::ElementSkill`, `GNET::SkillStr`, `GNET::VisibleState`, `GNET::TeamState` e `GNET::SkillTimer`.
- **Compatibilidade com o cliente:** `ElementSkill::GetVersion()` (`0x10001504`: `PUSH 0xf; POP EAX; RET`) retorna **`15` (`0xf`)**, correspondendo exatamente à verificação `CMP EAX, 0xf` em `elementclient-126.exe` (`0x0042a79e`).
- **Registro e organização de habilidades:**
  - Todas as habilidades são subclasses C++ estáticas de `GNET::SkillStub` que invocam o construtor-base `0x10005ea6`, o qual registra cada instância no mapa global `0x1007e428` (acessado por `0x10004080`).
  - Contagem exata de chamadas a `0x10005ea6` em `.text`: **`823` subclasses `SkillStub`** registradas na biblioteca.
  - `Skill::Create(id, level)` (`0x100017cc`) aloca um objeto `GNET::Skill` (`0x18` bytes, vtable `0x10050144`), associa `[+0x04] = SkillStub*`, `[+0x10] = id`, limita `level` a `[1..stub->max_level]` (`[stub+0x18]`) e grava `[+0x14] = level`.

---

### 10.3 Arquitetura de `SkillStub` e separação DLL do cliente vs. servidor (`gs`)

> [!IMPORTANT]
> **Achado arquitetural central:** a vtable de `SkillStub` em `ElementSkill.dll` possui **exatamente 11 slots virtuais (`+0x00..+0x28`)**. Não existem métodos de execução de combate (`StateAttack`, `BlessMe`, `TakeEffect`, `GetDamage`, `GetHeal` ou `GetPrayTime`) nesta DLL — ela é uma compilação cliente reduzida (*client-stripped*). Quaisquer valores numéricos de dano, cura, duração ou bônus de atributos presentes na DLL existem **exclusivamente como argumentos de formatação `_snwprintf` dentro de `GetIntroduction` (`slot +0x24`)** para exibição de tooltips.

| Slot `SkillStub` | Método virtual comprovado | Natureza dos dados |
|---:|---|---|
| `+0x00` | `GetCoolingTime(Skill*)` | Constante (ms) ou fórmula por nível $L$ |
| `+0x04` | `GetRequiredSp(Skill*)` | Tabela `int32[max_lvl+1]` em `.data` |
| `+0x08` | `GetRequiredLevel(Skill*)` | Tabela `int32[max_lvl+1]` em `.data` |
| `+0x0c` | `GetRequiredAbility(Skill*)` | `0` ou tabela (habilidades de produção) |
| `+0x10` | `GetRequiredBook(Skill*)` | `0` ou tabela de ID de livro (ex.: habilidades Imortal/Demônio) |
| `+0x14` | `GetRequiredMoney(Skill*)` | Tabela `int32[max_lvl+1]` em `.data` |
| `+0x18` | `GetPraydistance(Skill*)` | Alcance da arma (`[skill+0x8]`), constante `float` ou fórmula |
| `+0x1c` | `GetMpcost(Skill*)` | Constante `float` ou fórmula analítica (linear/quadrática em $L$) |
| `+0x20` | `GetExecutetime(Skill*)` | Constante em ms (tempo de execução/animação) |
| `+0x24` | `GetIntroduction(Skill*, buf, len, fmt)` | Formatação de tooltip via `_snwprintf` (`[0x1005000c]`) — **somente UI** |
| `+0x28` | `~SkillStub()` (destrutor escalar) | Destrutor |

**Campos fixos comprovados em `SkillStub`:** `+0x04 id`, `+0x08 cls` (`0xff` = todas as classes), `+0x0c name` (UTF-16LE), `+0x10 nativename` (ASCII/GBK), `+0x14 icon`, `+0x18 max_level`, `+0x1c type` (`1`=ataque, `2`=bênção/buff, `3`=maldição/debuff, `5`=passiva, `7`/`8`/`9`/`10`=especiais/produção), `+0x20 rank` (cultivo), `+0x28 pre_id/junior`, `+0x2c is_junior`, `+0x35 allow_forms` (bitmask), `+0x36 ap_cost` (Chi/Vigor), `+0x40 arrow_cost`, `+0x4b target/range_flag`, `+0x51 is_melee_adjust`, `+0x52 exec_mode` (`1`=instantânea, `2`=durativa/canalizada, `3`=carregável), `+0x54 effect`, `+0x58 elseeffect`, `+0x5c range_type`, `+0x5e/+0x6a` vetor de armas válidas (`ValidWeapon` `0x10001a1d`).

---

### 10.4 Fórmulas comprovadas em `ElementSkill.dll`

1. **Alcance efetivo de conjuração no cliente (`F-D03B-1`, `GNET::Skill::GetPrayRange`, `0x1000184f`, confiança `HIGH`):**
   - Para habilidades com `type ∉ {1, 3, 8}` e `range_type ∈ {2, 5}` (próprio / AOE centrada em si): retorna `-1.0f`.
   - Para habilidades com `type ∈ {1, 3}` e `stub->is_melee_adjust != 0` (`[+0x51]`), seja $r = \text{GetPraydistance}(\text{skill})$:
     $$R_{\text{eff}}(r) = \begin{cases} r - 1.0, & \text{se } 0.3 \cdot r \ge 1.0 \quad (r \ge 3.333\;\text{m}) \\ 0.7 \cdot r, & \text{se } 0.3 \cdot r < 1.0 \quad (r < 3.333\;\text{m}) \end{cases}$$
   - Caso contrário retorna $r$. *(Margem de tolerância cliente-servidor para reduzir falhas de alcance por latência.)*
   - *Exemplos sintéticos:* $r = 2.0\;\text{m} \Rightarrow 1.4\;\text{m}$; $r = 5.0\;\text{m} \Rightarrow 4.0\;\text{m}$; $r = 20.0\;\text{m} \Rightarrow 19.0\;\text{m}$.

2. **Validação de cultivo e ramo Imortal/Demônio (`F-D03B-2`, `ElementSkill::LearnCondition`, `0x1000105b..0x1000109b`, constante `0x100500a0 = 0.1`, confiança `HIGH`):**
   - Exige simultaneamente:
     $$\text{req.rank} \ge \text{stub.rank} \quad \land \quad \left(\lfloor 0.1 \cdot \text{stub.rank} \rfloor = 0 \;\lor\; \lfloor 0.1 \cdot \text{stub.rank} \rfloor = \lfloor 0.1 \cdot \text{req.rank} \rfloor\right)$$
   - Caso falhe, retorna erro **`7`**. Separa automaticamente cultivo base (`0..9`, faixa `0`), Imortal/Sage (`20..22`, faixa `2`) e Demônio (`30..32`, faixa `3`).
   - **Demais códigos de erro de `LearnCondition` (`0x1000101f`):** `1`=SP insuficiente, `2`=nível insuficiente, `3`=nível fora de `[1..max_level]`, `4`=classe incompatível, `5`=skill inexistente, `6`=dinheiro insuficiente, `7`=cultivo incompatível, `11` (`0xb`)=skill já substituída.
   - **Códigos de erro de `Condition` (`0x100012f1`):** `1`=arma inválida, `2`=MP insuficiente, `5`=skill inexistente, `7`=forma não permitida (`(1 << form) & allow_forms == 0`), `8`=AP/Chi insuficiente, `9`=flechas/munição insuficiente, `10` (`0xa`)=inventário sem espaço livre.

3. **Chaveamento de `VisibleState` e tabela `TeamState` (`F-D03B-3`, `0x100040fb` e `0x1000415a`, confiança `HIGH`):**
   - `VisibleState::Query(prof, bit)` (`0x100040fb`, mapa `0x1007ecb0`, `36` referências de registro/consulta):
     $$\text{key}(\text{prof}, \text{bit}) = \begin{cases} \text{bit}, & \text{se } 0 \le \text{bit} \le 23 \;\text{(estados universais)} \\ \text{bit} + (\text{prof} + 1) \cdot 100, & \text{se } 24 \le \text{bit} \le 31 \;\text{(específicos por classe)} \end{cases}$$
   - `TeamState::Query(id)` (`0x1000415a`, mapa `0x1007e588`, `86` referências): busca direta por `id` inteiro para retornar o ícone UI. Nenhuma tabela guarda duração, pilhas ou efeitos numéricos de buffs.

---

### 10.5 Amostra representativa de 8 habilidades (validação de constantes, tabelas e fórmulas)

| ID | Classe (`cls`) | Tipo (`type`) | `max_lvl` / `rank` | Custos (MP / AP / Livro) | Tempos (`CD` / `Exec`) | Alcance (`+0x18`) | Parâmetro em `GetIntroduction` (**somente tooltip UI**) |
|---:|---:|---|---|---|---:|---|---|
| **1** (`虎击`) | `0` (WR) | `1` (Ofensiva) | `10` / `0` | $\text{MP} = 7L - 5$; `AP=0`; tabelas `reqLvl` `[0..45]`, `reqSp` `[0..36500]`, `reqMoney` `[0..48000]` | `3000 ms` / `700 ms` | Arma (`[+0x8]`) | Dano bônus quadrático: $3.9L^2 + 52.2L - 45.3$ (L1=`10.8`, L10=`866.7`) |
| **2** (`寸力`) | `0` (WR) | `1` (Ofensiva) | `10` / `0` | $\text{MP} = \operatorname{trunc}(5.6L - 2.2)$; `AP=0`; tabelas em `.data` | `8000 ms` / `700 ms` | Arma (`[+0x8]`) | Dano bônus quadrático: $7.9L^2 + 115.5L - 47.5$ (L1=`75.9`, L10=`1897.5`) |
| **76** (`疾云步`) | `0` (WR) | `2` (Defensiva/Buff) | `10` / `1` | $\text{MP} = 5(L + 2)$; `AP=0`; `exec_mode=1` (instantânea) | `60000 ms` / `0 ms` | `0.0` (próprio) | Parâmetros lineares: `5L + 10` e `5L + 40` |
| **77** (`金钟罩`) | `0` (WR) | `2` (Defensiva/Buff) | `10` / `1` | $\text{MP} = 35L + 56$; `AP=0` | `3000 ms` / `1800 ms` | `0.0` (próprio) | Parâmetro linear: `5L + 10` (L1=`15`, L10=`60`) |
| **4** (`狮子吼`) | `0` (WR) | `3` (Debuff/Controle) | `10` / `2` | $\text{MP} = \operatorname{trunc}(9.8L + 35.3)$; **`AP=35`** (`0x23`) | **Fórmula:** $(25-L)\cdot 1000\;\text{ms}$ / `1800 ms` | `5.0 m` | Duração linear: $0.3L + 3.0\;\text{s}$ (L1=`3.3 s`, L10=`6.0 s`) |
| **424** (`真·狮子吼`) | `0` (WR) | `3` (Debuff Imortal) | `1` / `20` (`junior=4`) | $\text{MP} = 175.0$; **`AP=25`** (`0x19`); **`Book=9495`**, `SP=1M`, `Money=1M` | `15000 ms` / `1800 ms` | `5.0 m` | Constantes fixas: `175` (MP), `15` (CD s), `6` (duração s) |
| **6** (`刀剑精通`) | `0` (WR) | `5` (Passiva) | `10` / `3` | `MP=0`, `AP=0`; tabelas `reqLvl/Sp/Money` | N/A | N/A | Bônus passivo exibido no tooltip; efeito real no `gs` |
| **Passiva `cls=3`** (`水性精通`) | `3` (WF) | `5` (Passiva) | `10` / `4` | `AP=0`; tabelas `reqLvl/Sp/Money` (slot `+0x1c` herda fórmula auxiliar $0.5L^2 + 8.0$ não consumida em passiva) | `2000 ms` / `800 ms` (padrão stub) | Arma | Passiva sem ação direta; efeito real no `gs` |

---

### 10.6 Comparação somente leitura com `DEC-009`, `DEC-010` e `FORMULA_CATALOG.md`

> Nenhuma alteração foi feita no repositório oficial `D:\Claude\REA-Perfect-World`.

- **`DEC-009` e `FML-020`..`FML-023`:** no legado 1.2.6, cada habilidade é uma **subclasse C++ compilada** (823 classes em `ElementSkill.dll`), combinando constantes (`AP`, `execute_time`), tabelas discretas (`reqLvl`, `reqSp`, `reqMoney`, `reqBook`) e polinômios simples em $L$ (`MP` linear, `CD` linear em algumas skills, dano de tooltip quadrático $aL^2 + bL + c$). Isso contrasta diretamente com a **`DEC-009`** do REA (Skill Engine/Studio orientados a dados, compatíveis com progressão infinita e fórmulas assintóticas `FML-020`..`FML-023`).
- **`DEC-010` e `FML-024`..`FML-030`:** reforça o alinhamento estrutural entre o legado (`MP` variável por nível + `AP/Chi` constante por habilidade) e o trio aprovado (`HP`, `EP`, `IP`). Não há redução percentual de custo por `INT` (`FML-023`/`FML-028`) em `ElementSkill.dll`.

---

### 10.7 Evidências, limitações e recomendações (D03-B)

- Scripts adicionados em `D:\REA-PW-Lab\scripts\`: `Lab005DD03BDllRecon.java`, `Lab005DD03BDllDeepDive.java`, `Lab005DD03BSkillStubAudit.java`, `Lab005DD03BSamplesAndTables.java`, `Lab005DD03BReadConstants.java`.
- Artefatos persistidos em `rea-pw-lab-data`:

| Artefato privado | SHA-256 | Conteúdo |
|---|---|---|
| `/data/evidence/lab005d-d03b-dll-recon.json` | `94b34af87e03e48ad2289cea2c1bb578782b6cf79a09fb011a7916df7e787987` | seções PE e 86 exportações nomeadas (+ 86 ordinais) de `ElementSkill.dll` |
| `/data/evidence/lab005d-d03b-dll-deepdive.json` | `bd87069c8b726e0aeded81db76aeb9c1e0dabaf5ce3719d6dd9518ebb57b113e` | `GetVersion=15`, `LearnCondition`, `Condition`, `Skill::Create`, `VisibleState::Query`, `TeamState::Query` |
| `/data/evidence/lab005d-d03b-samples-tables.json` | `064f2a72065cabbcaebdf19afa6ae75055b1b1bd01123c778f3938b57a14c39b` | vtable concreta de `GNET::Skill` (`0x10050144`), constante `0.1`, contagens de `VisibleState`/`TeamState` |
| `/data/evidence/lab005d-d03b-skillstub-audit.json` | `b67036c6ebf4e2817cb14802a5c6c0bd78b227ad6a7b8ab31bead873dcf8ff97` | contagem de `823` `SkillStub`s, `GetPrayRange`, `ValidWeapon` e amostra de 8 habilidades |
| `/data/evidence/lab005d-d03b-constants.txt` | `64ff8c19517a3c48a90c7b008a99749d1943517a799d2921d714962e1909fb56` | constantes exatas e tabelas de nível/SP/dinheiro/livro das 8 habilidades amostradas |

- **Limitações:** `ElementSkill.dll` não contém lógica de execução de combate (`StateAttack`/`TakeEffect`/`BlessMe`), cálculo real de dano/cura, tempos de preparo (`pray_time`) do servidor ou regras de aplicação/acumulação/imunidade de buffs; esses componentes residem exclusivamente no servidor (`gs`).
- **Recomendações:** encerrar D03/D03-B no escopo cliente e prosseguir para **D04 (Equipamentos, addons e conjuntos)** e **D05 (Experiência e progressão)**.


---

## 11. D04 — Equipamentos, addons e conjuntos

### 11.1 Categorias, estruturas em memória e listas de `elements.data`

A auditoria estática de `elementclient-126.exe` (projeto `/data/ghidra-projects/lab005b`, `-noanalysis -readOnly`) combinada aos registros reais de `/samples/elements.data` (`:ro`) confirmou a organização estrutural de equipamentos, addons, pedras e conjuntos:

| Lista `elements.data` | Nome semântico confirmado | `count` | `rec_size` | Papel / Consumidor no cliente |
|---:|---|---:|---:|---|
| **List 0** | `EQUIPMENT_ADDON` | `1,649` | `84 B` | Definição de addons (`+0x00 id`, `+0x04 name`, `+0x44 num_params/type`, parâmetros); indexados na tabela hash `[g_pGame+0x15c]` (`mod [+0x168]`) usada em `0x004885a0` e `0x00488880`. |
| **List 1 / 2 / 3** | `WEAPON_MAJOR_TYPE` / `SUB_TYPE` / `WEAPON_ESSENCE` | `7` / `23` / `1,489` | `68` / `356` / `1,404 B` | Consumidos por `CECIvtrWeapon` (`0x004935c0..0x00493780`, velocidade em ticks `[ESI+0xd0]`, alcance `[ESI+0xd4]`, subtipo `[ESI+0xdc]`). |
| **List 4 / 5 / 6** | `ARMOR_MAJOR_TYPE` / `SUB_TYPE` / `ARMOR_ESSENCE` | `6` / `15` / `1,036` | `68` / `72` / `1,104 B` | Armaduras (`CECIvtrArmor`). |
| **List 7 / 8 / 9** | `DECORATION_MAJOR_TYPE` / `SUB_TYPE` / `DECORATION_ESSENCE` | `3` / `8` / `561` | `68` / `72` / `1,156 B` | Ornamentos / acessórios (`CECIvtrDecoration`). |
| **List 21** | `STONE_ESSENCE` | `622` | `348 B` | Pedras de alma encaixáveis nos slots (`m_aHoles` em `[equip+0x8c]`). |
| **List 90** (`DATA_TYPE = 0x5b`) | `SUITE_ESSENCE` | `8` | `292 B` | Conjuntos de equipamentos (`0x004888f2`, `0x0048af2f`): `+0x04 name[32]`, `+0x44 max_equips` (até 12), `+0x48 equips[12]`, `+0x78 addons[11]`. |

**Layout confirmado de `CECIvtrEquip` em memória:**
- `[+0x04]` `m_iCID` (categoria/classe de item `0..18`), `[+0x08]` `m_tid` (ID do template em `elements.data`), `[+0x14]` `m_iCount`, `[+0x1c]` `m_iUnitPrice`, `[+0x34]` `m_iScaleType`, `[+0x38]` `m_fPriceScale`.
- **Requisitos de utilização:** `[+0x4c]` `req_level`, `[+0x50]` `req_str`, `[+0x54]` `req_agi`, `[+0x58]` `req_prof_mask`, `[+0x5c]` `req_vit`, `[+0x60]` `req_int`.
- **Durabilidade e reparo:** `[+0x64]` `m_iCurEndurance` (em centésimos), `[+0x68]` `m_iMaxEndurance` (em centésimos), `[+0x6c]` `m_iRepairFee`.
- **Encaixes (sockets):** `[+0x8c]` `int32* m_aHoles` (ID da pedra encaixada ou `0` se vazio), `[+0x90]` `m_iHoleNum`.
- **Addons instanciados:** `[+0xa0]` `PROPERTY* m_aProps`, `[+0xa4]` `m_iPropNum` (`sizeof(PROPERTY) = 0x18` = 24 bytes).

---

### 11.2 Requisitos de utilização, addons empacotados, encaixes e conjuntos

1. **Requisitos de utilização (`CECHostPlayer::CanUseEquipment`, `0x00459610..0x0045977f`, confiança `HIGH`):**
   - Verifica `level >= [+0x4c]`, `STR >= [+0x50]`, `AGI >= [+0x54]`, `VIT >= [+0x5c]` e `INT >= [+0x60]` (falha → erro **`2`**).
   - Valida bitmask de classe `(1 << prof) & req_prof_mask` (erro **`3`**), gênero em roupas (`[+0xb0] == gender`, erro **`4`**) e presença/compatibilidade de munição no slot `11` (`0xb`) quando arma à distância (`word [+0xb0] == 1`) está no slot `0` (erro **`5`**).

2. **Empacotamento binário de addons recebidos do servidor (`0x0048834a..0x00488396`, confiança `HIGH`):**
   - Cada addon na essência binária do item começa com um cabeçalho `uint32 raw_id` seguido de `0..3` parâmetros `int32`:
     - `id_prop = raw_id & 0x1FFF` (bits `0..12`, 13 bits)
     - `num_params = (raw_id >> 13) & 0x3` (bits `13..14`)
     - `bEmbed = (raw_id >> 15) & 0x1` (bit `15`: addon oriundo de pedra encaixada)
     - `bSuite/RefineFlag = (raw_id >> 16) & 0x1` (bit `16`: flag de propriedade especial/refino)
     - `params[0..num_params-1]` gravados em `[prop + 0x0c..+0x14]`.
   - `CECIvtrEquip::BuildAddonFlag` (`0x004885a0..0x004886dc`) percorre `[+0xa0]` e produz uma bitmask de atributos modificados para coloração azul no tooltip (ex.: bit `0x4000` em `0x004936d3` destaca intervalo de ataque reduzido).

3. **Conjuntos de equipamentos e deduplicação (`0x0048ae90`, `0x0048aed0`, `0x00488880` e `0x0045d240`, confiança `HIGH`):**
   - `CECIvtrEquip::GetSuiteID()` (`0x0048ae90`) mapeia `m_tid` (`[+0x08]`) para `suiteId` via tabela hash `[g_pGame+0x1b8]` (`mod [+0x1c4]`).
   - Com $k$ peças distintas do mesmo `suiteId` equipadas (`k > 1`), ativam-se sequencialmente os **$k - 1$ addons** em `SUITE_ESSENCE[+0x78..+0xa0]` (`addon[0]` com 2 peças, `addon[0..1]` com 3 peças, ..., `addon[0..k-2]` com $k$ peças).
   - Em `CECHostPlayer::GetCritRate` (`0x0045d240`, comprovado em D01) e `CECIvtrEquip::GetCritRate(bSuite)` (`0x00488880`), o cliente **soma aditivamente** os bônus individuais de cada peça equipada (`bSuite = 0`) e **deduplica por `suiteId`** ao somar os bônus de conjunto (`bSuite = 1`, tipos `0x96..0x9b` correspondendo a `+1%..+6%`), evitando contagem dupla por peça do mesmo conjunto.

---

### 11.3 Fórmulas comprovadas no cliente (D04)

#### `F-D04-1` — Escala de durabilidade na UI (`0x00488480`, confiança `HIGH`)
- Durabilidade interna ($d$) é armazenada em centésimos (`1/100`), convertida para exibição por divisão inteira com arredondamento para cima (constante mágica `0x51eb851f`, `SAR EDX, 5`):
  $$\text{Dur}_{\text{UI}}(d) = \left\lfloor \frac{d + 99}{100} \right\rfloor = \left\lceil \frac{d}{100} \right\rceil \quad (d \ge 0)$$
- *Exemplos sintéticos:* $d = 0 \Rightarrow 0$; $d = 1 \Rightarrow 1$; $d = 100 \Rightarrow 1$; $d = 15000 \Rightarrow 150$.

#### `F-D04-2` — Custo de reparação (`0x004884c0` e `0x004884f0`, confiança `HIGH`)
- Com $d = \text{cur\_durability}$, $D = \text{max\_durability}$, $F = \text{repair\_fee}$ (`[+0x6c]`):
  $$\text{RawRepair}(d, D, F) = \begin{cases} F, & \text{se } d = 0 \\ \dfrac{D - d}{D} \cdot F, & \text{se } 0 < d < D \\ 0, & \text{se } d \ge D \text{ ou } D \le 0 \end{cases}$$
  $$\text{RepairCost}(d, D, F) = \begin{cases} 0, & \text{se } D = 0 \text{ ou } d = D \\ \max(1,\; \operatorname{trunc}(\text{RawRepair}(d, D, F))), & \text{caso contrário} \end{cases}$$
- *Exemplos sintéticos ($D = 10000,\; F = 5000$):* $d = 10000 \Rightarrow 0$; $d = 5000 \Rightarrow 2500$; $d = 9999 \Rightarrow \max(1, \operatorname{trunc}(0.5)) = 1$; $d = 0 \Rightarrow 5000$.

#### `F-D04-3` — Preço de venda ajustado por durabilidade (`0x00488530`, constante `0x0083d834 = 0.5f`, confiança `HIGH`)
- Quando `m_iScaleType == 2` (`[+0x34]`), com `P_0 = unitPrice × count` e fator `s = m_fPriceScale` (`[+0x38]`):
  $$\text{Price} = \begin{cases} \operatorname{trunc}\!\left(\dfrac{d}{D} \cdot s \cdot P_0 + 0.5\right), & \text{se } D \ne 0 \land d \ne D \\ \operatorname{trunc}\!\left(s \cdot P_0 + 0.5\right), & \text{caso contrário} \end{cases}$$
- *Exemplos sintéticos ($P_0 = 1000,\; s = 1.0,\; D = 10000$):* $d = 10000 \Rightarrow 1000$; $d = 5000 \Rightarrow 500$; $d = 0 \Rightarrow 0$.

---

### 11.4 Separação cliente vs. autoridade do servidor (`gs`)

| Mecânica de equipamento | Calculada no cliente? | Autoridade |
|---|---|---|
| **Geração aleatória de addons, qualidade/raridade, número de encaixes** | **Não** | Servidor (`gs`) — cliente apenas desserializa a essência binária pronta (`0x00488259..0x004883a7`). |
| **Probabilidade e ganho numérico de refinamento (`+1..+12`)** | **Não** | Servidor (`gs`) — valores refinados e addons chegam já gravados na essência do item e em `ROLEEXTPROP`. |
| **Ordem de aplicação de bônus aditivos/percentuais/multiplicativos em atributos** | **Não** (exceto soma de crítico em `0x0045d240`) | Servidor (`gs`) — `ROLEEXTPROP` já contém atributos finais agregados (equipamentos + pedras + conjuntos + passivas + buffs). |
| **Desgaste em combate** | **Não** | Servidor (`gs`) — cliente apenas atualiza/exibe via `AddEndurance` (`0x00488450`) e calcula preview de reparo/venda. |
| **Validação prévia de uso, preview de reparo/preço, tooltip de conjuntos e APS/alcance de arma** | **Sim (UI)** | Cliente UI (validação final permanece no servidor). |

---

### 11.5 Comparação somente leitura com `DEC-005`, `DEC-007`, `DEC-008` e `FORMULA_CATALOG.md`

> Nenhuma alteração foi feita no repositório oficial `D:\Claude\REA-Perfect-World`.

- **`DEC-005` (Atributos primários):** `CanUseEquipment` (`0x00459610`) confirma exatamente os 4 requisitos de atributos primários (`STR`, `AGI`, `VIT`, `INT`) + nível e classe — **100% alinhado** à base de 4 atributos da `DEC-005`.
- **`DEC-007` (Combate):** confirma que a influência de equipamentos sobre ataque, defesa, HP/MP e velocidade é agregada no servidor em `ROLEEXTPROP`, restando no cliente apenas a soma aditiva deduplicada de crítico (`0x0045d240`/`0x00488880`) e a exibição de APS da arma (`20/t`).
- **`DEC-008` e `FML-016`..`FML-019` (Itemização, poder e aprimoramento):** o legado 1.2.6 usa templates estáticos em `elements.data` (`WEAPON`/`ARMOR`/`DECORATION`/`STONE`/`SUITE_ESSENCE`) com addons empacotados e refinamento server-side, sem um orçamento explícito de poder contínuo ($P(L)$, $P_f = P(L)\cdot Q\cdot M$, $M(u)=1+0.05u$, $P_i = P_f\cdot w_i$). O sistema híbrido da `DEC-008` (itens oficiais + procedurais + evolução contínua) é evolução arquitetural do REA sobre essa base clássica.

---

### 11.6 Evidências, limitações e próximos passos (D04)

- Scripts adicionados em `D:\REA-PW-Lab\scripts\`: `Lab005DD04EquipRecon.java`, `Lab005DD04EquipDeepDive.java`, `Lab005DD04RefineCheck.java`, `Lab005DD04SampleElements.java`.
- Artefatos persistidos em `rea-pw-lab-data`:

| Artefato privado | SHA-256 | Conteúdo |
|---|---|---|
| `/data/evidence/lab005d-d04-equip-recon.json` | `386bf8d47d93e265d7fe402273f183a389b430058c0a8feaa1ffef8358154145` | `CECIvtrEquip` (`0x00488880`), `GetSuiteID`/`AddSuiteDesc` (`0x0048ae90`), `CanUseEquipment` (`0x00459610`) |
| `/data/evidence/lab005d-d04-equip-deepdive.json` | `eadc04fa4341c120b8d0afb1a4c2b8c94940a0c1719e35f3641d5db0f85e2f7a` | desserialização de addons 32-bit, durabilidade, reparo, preço escalado, bitmask de addons e `CECIvtrWeapon` |
| `/data/evidence/lab005d-d04-elements-sample.txt` | `1c13c6ab7a3e6a819bfb76c486a0736ec0f40e113984f48ded7d2e5c9010506a` | contagens, tamanhos e amostra mínima das listas `0, 3, 6, 9, 21, 90` de `elements.data` |

- **Limitações:** tabelas de ganho/chance de refinamento (`+1..+12`), geração aleatória de addons/encaixes e ordem exata de aplicação (aditivo vs. multiplicativo) nos atributos finais residem no servidor (`gs`), não no executável cliente.
- **Próximo passo recomendado:** **D05 (Experiência e progressão)** — localizar quem preenche a tabela `0x008f7be0` (`GetLevelUpExp`, `0x00468300`) e comparar com `DEC-006` / `FML-001`.


---

## 12. D05 — Experiência e progressão

### 12.1 Origem e inicialização da tabela `0x008f7be0` (`GetLevelUpExp`)

A auditoria estática de `elementclient-126.exe` (Ghidra headless `/data/ghidra-projects/lab005b`, `-noanalysis -readOnly`) comprovou a origem exata da tabela de experiência usada por `GetLevelUpExp` (`0x00468300`):

- **Inicialização (`0x00468350..0x0046839b`, confiança `HIGH`):**
  - Invoca `elementdataman::get_data_ptr(id = 0xca (202), ID_SPACE = 5, &dt)` (`0x00468376..0x00468383`).
  - Copia exatamente `0xa7 = 167` `DWORD`s (**`668` bytes**) via `MOVSD.REP` (`0x00468388..0x00468396`) para o buffer estático **`0x008f7ba0`**.
  - **Fonte em `/samples/elements.data`:** **`List 77` (`PLAYER_LEVELEXP_CONFIG`)**, offset `15,815,678`, `count = 2`, `rec_size = 668 B`. O registro `id = 202` possui nome UTF-16LE `"Curva de Evolução do Jogador 1"`, cabeçalho de `68` bytes (`4 B id + 64 B name[32]`) e exatamente **`150` inteiros `uint32` (`600` bytes)** correspondendo aos níveis **`1..150`**.
- **Leitura (`GetLevelUpExp`, `0x00468300`, 4 chamadores: `0x00472b06`, `0x004b9922`, `0x004d3682`, `0x004d3690`):**
  - `MOV EAX, dword ptr [EAX*4 + 0x008f7be0]`: como `0x008f7ba0 + 0x44 = 0x008f7be4`, o índice `L = 1` lê `0x008f7be4` (`exp[0]`) e `L = 150` lê `0x008f7e38` (`exp[149]`, último `DWORD` do bloco de `668` bytes).
  - **Limites:** mínimo `L = 1`, máximo estrutural **`L = 150`**. Não há checagem de limites dentro de `0x00468300`; os chamadores de UI (`0x004d3682..0x004d369e`) apenas protegem contra denominador `<= 1` (`max(1, GetLevelUpExp(L))`) ao calcular a barra percentual de XP.

---

### 12.2 Tabela numérica de experiência, marcos e faixas de crescimento

Todos os **150 valores exatos** (`L = 1..150`) foram extraídos e persistidos em `/data/evidence/lab005d-d05-exp-table.txt`. Abaixo constam os marcos principais e a comparação direta com `FML-001` ($100 \cdot n^{1.65}$):

| Nível $L$ | XP próximo nível (Legado 1.2.6) | XP acumulada ($1 \to L$) | Razão $\frac{\text{XP}(L)}{\text{XP}(L-1)}$ | `FML-001` ($100\cdot L^{1.65}$) | Razão Legado / `FML-001` |
|---:|---:|---:|---:|---:|---:|
| `1` | `55` | `55` | — | `100.0` | `0.55×` |
| `2` | `220` | `275` | `4.0000` | `313.8` | `0.70×` |
| `5` | `1,400` | `3,050` | `1.5909` | `1,423.3` | `0.98×` |
| `10` | `5,750` | `21,850` | `1.2406` | `4,466.8` | `1.29×` |
| `20` | `25,000` | `172,605` | `1.1198` | `14,018.4` | `1.78×` |
| `30` | `63,000` | `612,435` | `1.0862` | `27,368.4` | `2.30×` |
| `40` | `130,600` | `1,582,675` | `1.0699` | `43,994.6` | `2.97×` |
| `50` | `250,750` | `3,493,575` | `1.0650` | `63,577.1` | `3.94×` |
| `60` | `468,000` | `7,088,690` | `1.0640` | `85,891.4` | `5.45×` |
| `61` | `514,186` | `7,602,876` | **`1.0987`** | `88,266.2` | `5.83×` |
| `70` | `1,153,044` | `15,083,547` | `1.0905` | `110,767.4` | `10.41×` |
| `72` | `1,437,950` | `17,778,578` | **`1.1439`** | `116,037.6` | `12.39×` |
| `80` | `3,875,270` | `38,900,617` | `1.1243` | `138,069.7` | `28.07×` |
| `90` | `11,688,300` | `114,142,739` | `1.1163` | `167,687.3` | `69.70×` |
| `91` | `13,394,199` | `127,536,938` | **`1.1459`** | `170,772.6` | `78.43×` |
| `99` | `30,412,503` | `303,626,040` | `1.1020` | `196,244.8` | `154.97×` |
| `100` | `66,954,000` | `370,580,040` | **`2.2015`** | `199,526.2` | `335.56×` |
| `101` | `267,816,000` | `638,396,040` | **`4.0000`** | `202,829.1` | `1,320.40×` |
| `102` | `535,632,000` | `1,174,028,040` | **`2.0000`** | `206,153.3` | `2,598.22×` |
| `103` | `1,339,080,000` | `2,513,108,040` | **`2.5000`** | `209,498.7` | `6,391.83×` |
| `104` | `1,750,000,000` | `4,263,108,040` | `1.3069` | `212,865.4` | `8,221.16×` |
| `105..150` | **`1,750,000,000`** | `84,763,108,040` (`L=150`) | **`1.0000`** | `389,538.7` (`L=150`) | `4,492.49×` (`L=150`) |

**Seis regimes de comportamento identificados (tabela empírica, não fórmula analítica única):**
1. **`L = 1..60` (Crescimento suave):** começa em $55 \cdot L^2$ (`L = 1..4`: `55, 220, 495, 880`) e estabiliza em `~1.064×/nível` (`L = 45..60`).
2. **`L = 61..71` (1º degrau):** salto da razão de `1.0640×` para `1.0987×` (`~+9.0%..+9.9%/nível`).
3. **`L = 72..90` (2º degrau):** salto para `1.1439×`, convergindo suavemente para `~1.112×/nível`.
4. **`L = 91..99` (3º ajuste endgame pré-100):** salto para `1.1459×` em `L = 91`, depois `1.115× → 1.102×`.
5. **`L = 100..104` (Parede exponencial / *soft cap*):** saltos multiplicativos exatos (`2.20×`, `4.00×`, `2.00×`, `2.50×`, `1.31×`), elevando o requisito de `30.4M` para `1.75B`.
6. **`L = 104..150` (Platô rígido de 32 bits):** trava constante em **`1,750,000,000`**, abaixo de `INT32_MAX = 2,147,483,647` para evitar overflow de `int32` com sinal.

#### Representação gráfica da curva (`log10(XP)` — Legado 1.2.6 vs. `FML-001`)

```mermaid
xychart-beta
    title "Curva de XP por Nivel: log10(XP_next) — Legado 1.2.6 vs FML-001"
    x-axis [1, 10, 20, 30, 40, 50, 60, 70, 80, 90, 99, 100, 102, 104, 120, 150]
    y-axis "log10(XP)" 1 --> 10
    line [1.74, 3.76, 4.40, 4.80, 5.12, 5.40, 5.67, 6.06, 6.59, 7.07, 7.48, 7.83, 8.73, 9.24, 9.24, 9.24]
    line [2.00, 3.65, 4.15, 4.44, 4.64, 4.80, 4.93, 5.04, 5.14, 5.22, 5.29, 5.30, 5.31, 5.33, 5.43, 5.59]
```
*(Linha superior a partir de `L=10`: Legado 1.2.6 `PLAYER_LEVELEXP_CONFIG`, evidenciando a parede em `L=100..104` e o platô `9.24 = log10(1.75B)` em `L=104..150`. Linha inferior: `FML-001` = $100\cdot L^{1.65}$, crescimento suave sem teto.)*

---

### 12.3 Demais mecânicas de progressão (cliente vs. servidor)

| Mecânica de progressão | Comprovado no cliente (`elementclient-126.exe` / amostras) | Autoridade |
|---|---|---|
| **Pontos de atributos por nível** | O cliente apenas exibe `status_point` (`ROLEEXTPROP`) e envia pacote de distribuição manual de `STR/AGI/VIT/INT`; o ganho por nível não é calculado no cliente. | **Servidor (`gs`)** |
| **XP de combate, penalidades por morte e bônus de grupo** | Nenhuma fórmula de concessão/perda de XP reside no cliente. `List 72` (`PARAM_ADJUST_CONFIG`, dump em D02) contém 16 linhas por diferença de nível (`+40..-40`) e vetor de pares `1.0..2.1` (hipótese: multiplicadores de grupo), mas possui **0 consumidores no cliente**. | **Servidor (`gs`)** |
| **XP de missões** | Recompensas fixas/condicionais serializadas em `tasks.data` (mapeado em LAB-005C), concedidas pelo servidor na conclusão. | **Servidor (`gs`)** |
| **Transição de nível** | Servidor envia pacote de novo nível e atributos atualizados; cliente atualiza `level` (`+0x448`), `exp` (`+0x458`) e recalcula barra UI com `GetLevelUpExp(L)`. | **Servidor (`gs`)** |
| **Outros sistemas de progressão observados** | **Alma (`SP`, `+0x45c`)** e **Cultivo (`rank`, `+0x44c`, faixas base/Imortal `20..22`/Demônio `30..32`)** usados em `LearnCondition` (D03-B); **Proficiência de produção** (`GetAbility`/`GetAbilityPercent`); **Habilidades/níveis de mascote** (`PetLearn` em D03). | **Servidor (`gs`) + metadados locais** |

---

### 12.4 Comparação com `DEC-006` e compatibilidade com níveis ilimitados

> Nenhuma decisão ou fórmula do repositório oficial `D:\Claude\REA-Perfect-World` foi modificada.

- **Comparação com `FML-001`, `FML-002`, `FML-005`, `FML-006` (`DEC-006`):** o cliente legado 1.2.6 não utiliza nenhuma fórmula fechada para XP — usa uma tabela empírica de 150 pontos projetada para frear a progressão após o nível `100` (salto `335×` a `8,221×` acima de `FML-001`).
- **Avaliação de compatibilidade com níveis ilimitados (`DEC-006`):** a arquitetura legada é **incompatível** com níveis ilimitados por três restrições comprovadas:
  1. **Armazenamento tabular finito (`150` níveis)** em `elements.data` / buffer estático `0x008f7ba0` sem checagem de limites em `GetLevelUpExp`.
  2. **Teto de `int32` com sinal (`2.147B`)**, que forçou o platô artificial em `1.75B` a partir de `L = 104`.
  3. **Acoplamento de tabelas discretas por nível** em habilidades (`GetRequiredLevel` em `ElementSkill.dll`) e equipamentos (`elements.data`), exigindo para o REA que a progressão infinita use **curvas analíticas configuráveis** (ex.: `FML-001` ou polinomial por partes) + **inteiros de 64 bits (`uint64`/`int64`)** e geração/evolução escalável de itens e habilidades (`DEC-008`, `DEC-009`).

---

### 12.5 Evidências, limitações e próximos passos (D05)

- Scripts adicionados em `D:\REA-PW-Lab\scripts\`: `Lab005DD05ExpRecon.java`, `Lab005DD05InitAndTable.java`, `Lab005DD05DumpExpTable.java`.
- Artefatos persistidos em `rea-pw-lab-data`:

| Artefato privado | SHA-256 | Conteúdo |
|---|---|---|
| `/data/evidence/lab005d-d05-exp-recon.json` | `19824e11a587dd75d71cc3aa6343c8527d297e6ce40f5ee15be85cd36fcce5f5` | referências a `0x008f7be0` e 4 chamadores de `GetLevelUpExp` (`0x00468300`) |
| `/data/evidence/lab005d-d05-init-trace.txt` | `b2446afe1137a7f9cccec27a6f1a2c9b6621bd69f7d261230b92f701f3a677aa` | disassembly de `0x00468350..0x0046839b` (cópia de `id=202`, `ID_SPACE=5`, `668 B` → `0x008f7ba0`) |
| `/data/evidence/lab005d-d05-exp-table.txt` | `bb3a08433b1f5308469ddd08a1b8209c54b942d7553980ca8c9e4d33e1b1b4d5` | dump integral dos `150` níveis de `List 77` (`PLAYER_LEVELEXP_CONFIG`), acumulados, razões e comparação com `FML-001` |

- **Limitações:** regras de concessão de XP em combate, penalidade por morte, divisão de XP em grupo, distribuição de pontos de atributo por nível e aplicação de `List 72` residem no servidor (`gs`), fora do escopo do executável cliente.
- **Próximos passos recomendados:** consolidar o encerramento do **LAB-005D (D01–D05)** no escopo cliente e, caso haja interesse do projeto, abrir **D06 (Economia, comércio, fabricação e NPCs)** ou direcionar a validação das regras server-side para binários/materiais autorizados do servidor (`gs`).


---

## 13. D06 — Criaturas e chefes

### 13.1 Listas em `elements.data` e consumidores reais no cliente

A auditoria estática de `elementclient-126.exe` (`/data/ghidra-projects/lab005b`, `-noanalysis -readOnly`) e `/samples/elements.data` (`:ro`) confirmou a organização de famílias e templates de criaturas:

| Lista `elements.data` | Nome semântico confirmado | `DATA_TYPE` | `count` | `rec_size` | Consumidores comprovados no cliente |
|---:|---|---:|---:|---:|---|
| **List 37** | `MONSTER_TYPE` | `0x26` | `99` | `196 B` | Famílias/categorias de criaturas (ex.: `id=14` `"Monstro Búfalo"`, `id=15` `"Outros"`, `id=863..866` metamorfos). |
| **List 38** | `MONSTER_ESSENCE` | `0x27` | `2,550` | `1,500 B` | Consumido em `CECServerNPC/CECMonster` (`0x0047d960..0x0047da10`) e diálogos de missões (`0x00503fdd`, `0x00504144`). Faixa de níveis observada: **`1..150`** (`516` criaturas na faixa `20.000 <= HP < 100.000` e `840` com `HP >= 100.000`, totalizando `1.356` com `HP >= 20.000`). |

**Campos efetivamente lidos pelo cliente em `MONSTER_ESSENCE` (`0x0047d9cc..0x0047da0a` e `0x00503fe9`):**
- `[+0x08]`: `name` (UTF-16LE, exibido em placa de nome, alvo e UI de missões).
- `[+0x48]` / `[+0x68]`: `prop` e `desc` (ex.: `"R-Metal V-Fogo"`, `"R-Mad. V-Metal"`, `"Sem Propriedade"` — ciclo dos 5 elementos exibido na barra de alvo).
- `[+0x210]`: `float size` (copiado para `[ESI+0x1d8]` para escala/colisão visual).
- `[+0x220]`: `int level` (copiado para `[ESI+0x124]` para exibição de nível e cor de dificuldade na UI).
- `[+0x2d4]`: flag de selecionabilidade/papel (`TEST EAX, EAX; SETZ AL` em `0x0047d9d4`).
- **Conclusão crítica:** o cliente **não calcula** atributos de combate, IA, agressividade, perseguição, retorno (*leash*), surgimento (*spawn*), fases de chefes, habilidades de monstros, XP concedida nem rolagens de drops a partir de `MONSTER_ESSENCE`.

---

### 13.2 Amostra representativa de criaturas (comuns, elites e chefes)

Selecionou-se uma amostra mínima de **9 criaturas** em três faixas de nível (`L~10`, `L~50`, `L~90`) para validar a estrutura de `MONSTER_ESSENCE` (`List 38`, `1,500 B`) e medir razões empíricas entre categorias (sem extração massiva):

| Faixa | Categoria (amostra) | ID | Nível (`+0x220`) | HP (`+0x22c`) | PDef (`+0x230`) | Walk/Run (`+0x29c/+0x2a0`) | Sight/Aggro (`+0x2c4/+0x2c8`) | Nome (`+0x08`) e afinidade (`+0x68`) |
|---|---|---:|---:|---:|---:|---:|---:|---|
| `L~10` | Comum | `3619` | `8` | `465` | `159` | `2.0 / 3.3` | `32.0 / 15.0` | *Vespão Pequeno* (`R-Mad. V-Metal`) |
| `L~10` | Variável / Forte | `1214` | `12` | `955` | `177` | `2.0 / 2.5` | `36.0 / 15.0` | *Lobo Infernal* (`Sem Propriedade`) |
| `L~10` | Topo da faixa | `3625` | `12` | `955` | `245` | `2.0 / 3.3` | `33.0 / 15.0` | *Abelha Feroz* (`R-Mad. V-Metal`) |
| `L~50` | Comum | `991` | `48` | `10,234` | `1,020` | `2.0 / 3.3` | `41.0 / 15.0` | *Caranguejo Mecânico Negro* (`R-Metal V-Fogo`) |
| `L~50` | Elite (`5.00×` HP) | `8254` | `48` | `51,170` | `1,105` | `2.0 / 2.5` | `45.0 / 15.0` | *Lobo Unicorne* (`Sem Propriedade`) |
| `L~50` | Chefe (`28.27×` HP) | `6510` | `52` | `289,339` | `2,213` | `4.6 / 1.8` | `68.4 / 100.0` | *Campeão dos Dragões* (`R-Fogo V-Água`) |
| `L~90` | Comum | `7035` | `89` | `42,730` | `1,903` | `2.0 / 3.3` | `55.3 / 15.0` | *Carniceiro* (`R-Metal V-Fogo`) |
| `L~90` | Elite (`13.26×` HP) | `13563` | `90` | `566,620` | `1,925` | `5.0 / 3.3` | `40.0 / 29.0` | *Monstro Comandante Sem Alma* (`R-Água V-Terra`) |
| `L~90` | Chefe Mundial (`468×` HP) | `11274` | `89` | `20,000,000` | `3,975` | `35.0 / 1.0` | `55.0 / 30.0` | *Matriarca Serpente* (`Sem Propriedade`) |

- **Padrões observados (dados estáticos em `elements.data`):**
  - **Comuns:** `HP` escala de `29` (`L=1`, `id=16`) → `465` (`L=8`) → `10,234` (`L=48`) → `42,730` (`L=89`); `PDef` cresce quase linearmente em torno de `~21 × L` (`159` em L8, `1,020` em L48, `1,903` em L89); velocidade padrão `walk=2.0 / run=3.3` e raio de aggro `15.0`.
  - **Elites e chefes:** multiplicadores empíricos de `HP` variam de `5×` (`L~50` elite) a `13.3×` (`L~90` elite), `28.3×` (`L~50` chefe de instância) e até `468×` (`L~90` chefe mundial `20M HP`), acompanhados de `~2.1×` em `PDef` (`2,213` vs. `1,020` em L50; `3,975` vs. `1,903` em L90) e maior alcance de aggro (`29.0..100.0`).
  - **Nota de rigor:** campos sem consumidor rastreado no cliente (como `id_strategy` `+0x228`, `+0x24c..+0x270` e blocos finais de habilidades/drops dentro dos `1,500 B`) permanecem classificados como **`STATIC_CONFIG / SERVER_AUTHORITATIVE`** até verificação em binários do servidor.

---

### 13.3 Separação: configurações estáticas vs. estados recebidos vs. lógica ausente no cliente

| Dimensão | Onde reside / Status | Evidência |
|---|---|---|
| **Aparência, nome, nível, afinidade elemental e tamanho** | `elements.data` (`List 38`) + renderização no cliente | `0x0047d960..0x0047da10` (`CECServerNPC`/`CECMonster`) |
| **Posição atual, HP atual/máx., estados visuais (`VisibleState` `prof=0x7f`) e ícones (`TeamState`)** | **Sincronizados pelo servidor via rede** | `0x0047c83b` (D03), `0x0047da88..0x0047dac7` |
| **Agressividade, seleção de alvos, perseguição, retorno (*leash*) e fases de chefes** | **Não localizados no cliente (autoridade do servidor `gs` + `aipolicy.data` via `id_strategy +0x228`)** | Ausência de motor de IA/pathing de NPCs em `elementclient-126.exe` |
| **Surgimento (*spawn*) e ressurgimento (*respawn*)** | **Não localizados no cliente (autoridade do servidor `gs` + `npcgen.data`)** | Cliente apenas instancia/remove entidades ao receber pacotes de entrada/saída de visão |
| **Rolagem de drops, XP e dinheiro ao derrotar criatura** | **Não localizados no cliente (autoridade do servidor `gs`)** | Nenhuma rotina de rolagem de drop ou cálculo de recompensa no cliente |

---

### 13.4 Comparação somente leitura com `DEC-012`, `DEC-013` e `FORMULA_CATALOG.md`

> Nenhuma alteração foi feita no repositório oficial `D:\Claude\REA-Perfect-World`.

| Referência REA | Modelo no REA (`APPROVED` / `EXPERIMENTAL`) | Evidência no legado 1.2.6 (`D06`) | Relação / Divergência |
|---|---|---|---|
| **`DEC-012` / `FML-037`** (Mundo aberto e dificuldade regional) | Mundo híbrido expansível com regiões fixas, variáveis e expedições escaláveis; razão regional $R = P(L_{\text{inimigo}})/P(L_{\text{jogador}})$. | Criaturas têm nível estático fixo (`1..150`) em `List 38` e spawns estáticos no servidor; não há escalonamento dinâmico de criaturas por região/jogador no cliente. | Evolução do REA para suportar progressão infinita (`DEC-006`). |
| **`DEC-013`** (Inimigos e chefes) | Sistema híbrido modular (oficiais + variantes procedurais + comportamentos adaptativos + chefes com múltiplas fases). | `2,550` templates estáticos fixos em `99` famílias (`List 37`/`38`), com comportamento delegado a IDs de estratégia (`+0x228`) no servidor. | O legado já separa template de criatura de política de IA (`id_strategy`), mas sem geração procedural. |
| **`FML-038`, `FML-040..FML-044`** (Poder, HP, dano, defesa, XP e TTK) | Multiplicadores exemplificativos de categoria: Comum `1×`, Elite `3×` HP, Chefe `25×` HP, Chefe Mundial `100×` HP; `DEF_e = 0.4·P(L)·M_DEF·M_d`. | Na amostra real do legado 1.2.6: Elite `5×..13.3×` HP, Chefe de instância `28.3×` HP (`~2.1×` PDef) e Chefe Mundial até `468×` HP (`20M` em L89). | **Ordem de grandeza compatível** para chefes de instância (`28×` vs. `25×`), enquanto chefes mundiais do legado escalam ainda mais alto em HP (`468×`) do que o exemplo ilustrativo de `FML-038` (`100×`). |
| **`FML-039`** (Recuperação populacional / ecossistema) | $N(t+1) = \operatorname{clamp}(N_t + G_t - D_t, 0, K)$. | Ausente no cliente (respawn é controlado no servidor). | Proposta exclusiva de ecossistema do REA. |

---

### 13.5 Evidências, limitações e próximos passos (D06)

- Scripts adicionados em `D:\REA-PW-Lab\scripts\`: `Lab005DD06MonsterRecon.java`, `Lab005DD06MonsterConsumers.java`, `Lab005DD06SampleMonsters.java`.
- Artefatos persistidos em `rea-pw-lab-data`:

| Artefato privado | SHA-256 | Conteúdo |
|---|---|---|
| `/data/evidence/lab005d-d06-monster-recon.json` | `9516d50b1d53da8422f6242e6a3d9d1310caf3e20900411cd821361858177acc` | chamadores de `DATA_TYPE = 0x26/0x27` (`MONSTER_TYPE`/`MONSTER_ESSENCE`) no cliente |
| `/data/evidence/lab005d-d06-monster-consumers.txt` | `5eab5a8b3b0aec1ca9dc6fad5b6b044c90bb8fc587d057a19bdf5a9f7017bc9d` | disassembly de `CECServerNPC`/`CECMonster` (`0x0047d960..0x0047db80`) comprovando consumo restrito a UI/render |
| `/data/evidence/lab005d-d06-monsters-sample.txt` | `f3f23cb5d052d47c7549005a9bb3b4a63cfc46e6acef866d105bfc06e779f6f5` | amostra representativa de 9 criaturas (comuns, elites e chefes em `L~10`, `L~50`, `L~90`) de `List 38` |

- **Limitações:** IA de combate, agressividade, perseguição, *leash*, fases de chefes (`aipolicy.data`), surgimento/ressurgimento (`npcgen.data`) e rolagens de drops/XP são 100% autoridade do servidor (`gs`), não residentes em `elementclient-126.exe`.
- **Próximos passos (sequência planejada):**
  1. **D07 — Missões e recompensas** (`tasks.data` + consumidores de requisitos, objetivos e recompensas no cliente).
  2. **D08 — Economia e probabilidades** (preços, taxas, fabricação, drops e comércio).
  3. **D09 — Consolidação das fórmulas** (síntese final cliente vs. servidor e matriz completa frente ao `FORMULA_CATALOG.md`).


---

## 14. D07 — Missões e recompensas

> **Correção pontual de D06:** o texto da Seção 13.1 foi corrigido para refletir as faixas disjuntas de HP em `List 38` (`516` criaturas em `20.000 <= HP < 100.000` e `840` com `HP >= 100.000`, totalizando `1.356` com `HP >= 20.000`).

### 14.1 Estrutura global e estatísticas de `tasks.data` (ver 55)

Reutilizando o leitor estrutural de `tasks.data` desenvolvido no `LAB-005C` (`magic = 0x93858361`, `ver = 55`, `20.784.995 B`, leitura até `exactEOF = true` sem bytes descartados), foram auditados todos os **7.992 nós** (`ATaskTempl`):

| Dimensão | Métrica em `tasks.data` (amostra 1.2.6) | Observação semântica |
|---|---:|---|
| **Hierarquia total** | **`7.992` nós** | **`2.817` raízes** (`depth 0`) + **`5.175` subordinadas** (`2.622` em `depth 1`, `2.197` em `depth 2`, `356` em `depth 3`). |
| **Ramificação / cadeias** | **`1.146` nós com filhos** (`1.088` com `>= 2` filhos) | Missões principais, secundárias e subetapas encadeadas ou ramificadas (escolhas/caminhos paralelos). |
| **Método de objetivo (`m_enumMethod`, disco `+0x19a`, memória `+0x19e`)** | `0`: `1.244` · `1`: `1.285` · `2`: `1.675` · `3`: `1.505` · `4`: `1.559` · `5`: `724` | `0` = Nenhum/Auto/Gatilho, `1` = Combate (abate), `2` = Coleta de itens, `3` = Interação (NPC), `4` = Exploração (zona), `5` = Espera/Especial. |
| **Missões em grupo (`bTeamwork`, disco `+0x176`)** | **`1.624` nós** | Exigem formação/regras de grupo (`ulTeamMems` em `+0x191`). |
| **Objetivos de combate / coleta** | **`1.268`** com `MONSTERS_WANTED` (`22 B`/entrada); **`1.404`** com `ITEMS_WANTED` (`13 B`/entrada) | Listas variáveis logo após o bloco fixo de `ATaskTemplFixedData`. |
| **Recompensas de sucesso (`AWARD_DATA`, `75 B` base)** | EXP (`+0x04`): **`1.492`** · Alma/SP (`+0x0c`): **`1.427`** · Ouro (`+0x00`): **`881`** · Reputação (`+0x10`): **`1.190`** | Blocos opcionais presentes conforme `m_ulAwardType_S` / `m_ulAwardType_F`. |
| **Recompensas em itens (`+0x43 m_ulCandItems`)** | **`2.160` nós** com itens · **`155`** com escolha (*Choose-One*, `m_ulCandItems > 1`) · **`845`** com itens probabilísticos (`0 < m_fProb < 1`) | Cada candidato (`AWARD_ITEMS_CAND`, `17 B` em memória) contém itens `ITEM_WANTED` (`13 B`, probabilidade em `+0x09`). |
| **Recompensas escaláveis** | **`11` nós** usam `AWARD_RATIO_SCALE` (sucesso; `0` falha) · **`0` nós** usam `AWARD_ITEMS_SCALE` | Ambas as rotinas de escalonamento existem implementadas no binário do cliente, embora `AWARD_ITEMS_SCALE` não seja populada nesta versão de `tasks.data`. |

> **Nota de layout (`ATaskTempl` em memória vs. disco):** o disassembly de `elementclient-126.exe` confirmou que a classe C++ `ATaskTempl` em memória inicia com o ponteiro de `vtable` (`+0x00`, `4 B`), deslocando os campos de `ATaskTemplFixedData` em `+0x04` (ex.: `m_enumMethod` em disco `+0x19a` → memória `+0x19e`; `m_ulMonstersWanted` `+0x1a2` → `+0x1a6`; `m_ulItemsWanted` `+0x1aa` → `+0x1ae`; `m_ulTimeLimit` em disco `+0x4d` → memória `+0x51`).

---

### 14.2 Consumidores e fórmulas comprovadas em `elementclient-126.exe`

A auditoria estática de `elementclient-126.exe` (`/data/ghidra-projects/lab005b`, `-noanalysis -readOnly`) rastreou os consumidores de `ATaskTempl` nas rotinas de seleção, pré-visualização e entrega de recompensas (`0x00629dc7..0x0062a490`, `0x0062be16..0x0062c420`):

- **Despacho Sucesso vs. Falha (`0x00629dc7..0x00629e3d` e `0x0062be16..0x0062be52`):** testa `byte [ActiveTaskEntry + 0x06] & 0x2` (flag de sucesso/falha) para escolher entre `m_ulAwardType_S` / `m_ulAwardType_F` (`0` = `AWARD_DATA` fixo, `1` = `AWARD_RATIO_SCALE`, `2` = `AWARD_ITEMS_SCALE`).

| ID | Fórmula comprovada no cliente | Variáveis / Condições / Arredondamentos | Endereço / Confiança |
|---|---|---|---|
| **`F-D07-1`** | **Escalonamento por razão de tempo (`AWARD_RATIO_SCALE`):** $$\rho = \frac{t_{\text{cur}} - t_{\text{start}}}{T_{\text{lim}}}, \quad i^* = \min \{ i \mid \rho \le \text{ratios}[i] \}$$ | Se $T_{\text{lim}} \ne 0$ (`[task_disk + 0x4d]`), calcula $\rho$ em ponto flutuante (`FILD; FIDIV`) e percorre `i = 0..count-1` (`FCOMP; TEST AH, 0x41`), selecionando o **primeiro** bloco `AWARD_DATA` (`75 B`) que satisfaz $\rho \le \text{ratios}[i]$. Conclusão mais rápida = menor $\rho$ = melhor faixa. | `0x0062a3a0..0x0062a431`, `0x0062c326..0x0062c3b4` (**Alta**) |
| **`F-D07-2`** | **Escalonamento por quantidade de item (`AWARD_ITEMS_SCALE`):** $$i^* = \min \{ i \mid q(\text{item\_id}) \ge \text{counts}[i] \}$$ | Consulta a quantidade $q$ de `item_id` (`[scale + 0x04]`, `vtable[+0x24]`), percorre `i = 0..count-1` (`CMP; JNC`) e seleciona o primeiro bloco `AWARD_DATA` cujo limite seja atingido. | `0x0062a440`, `0x0062c3b7..0x0062c41a` (**Alta**) |
| **`F-D07-3`** | **Multiplicador proporcional de recompensa:** $$R_{\text{out}} = M \cdot R_{\text{base}} \quad (R \in \{\text{Gold}, \text{EXP}, \text{SP}\})$$ | Quando o modo multiplicador está ativo (`[ATaskTempl + 0x1ee] == 1`), $M$ é a soma inteira das quantidades de itens entregues (`m_enumMethod == 2`, `vtable[+0x24/+0x28]`) ou de abates/itens (`m_enumMethod == 1`); caso contrário, $M = 1$ (`IMUL`). | `0x0062bf36..0x0062c05c` (**Alta**) |
| **`F-D07-4`** | **Coeficiente por nível com teto em L150:** $$L_{\text{eff}} = \min(L_{\text{jogador}}, 150)$$ | Quando `AWARD_DATA.m_bUseLevCo` (`+0x41`) é diferente de zero, o cliente consulta o nível do jogador (`vtable[+0x00]`), limita em `0x96 = 150` (`CMP EAX, 0x96`) e aplica a tabela de escala de nível em `0x0062c092`. | `0x0062bf60..0x0062bf87` (**Alta**) |
| **`F-D07-5`** | **Pré-verificação de slots livres de inventário (`AWARD_ITEMS_CAND`):** $$\text{slots} = \begin{cases} \text{m\_ulAwardCmn/TskItems} & \text{se } \text{m\_bRandChoose} = 0 \\ \sum [p_j \ge 1.0] + 1 & \text{se } \text{m\_bRandChoose} \ne 0 \end{cases}$$ | Valida o índice de escolha do candidato (`0 <= idx < m_ulCandItems`, senão `0`). Quando aleatório (`[cand + 0x10] != 0`), conta cada item garantido (`float [item + 0x09] >= 1.0f`, constante `0x0083dbc0`) nos contadores comum/missão e adiciona `+1` slot para a rolagem. | `0x00629e3d..0x00629ef8` (**Alta**) |

**Exemplos numéricos sintéticos:**
- **`F-D07-1`:** missão cronometrada com $T_{\text{lim}} = 600\text{ s}$ e faixas `ratios = [0.50, 0.80, 1.00]`. Concluindo em $240\text{ s}$, $\rho = 240 / 600 = 0{,}40 \le 0{,}50 \Rightarrow$ recebe o patamar `awards[0]` (máximo). Em $420\text{ s}$, $\rho = 0{,}70 \Rightarrow$ patamar `awards[1]`.
- **`F-D07-3`:** missão de coleta proporcional com `EXP_base = 500`, `Gold_base = 100` e entrega de $M = 12$ itens $\Rightarrow \text{EXP} = 6.000$, $\text{Gold} = 1.200$.
- **`F-D07-5`:** candidato aleatório com 2 itens de `prob = 1.0` e 3 itens de `prob = 0.33` exige `2 + 1 = 3` slots livres antes de permitir a entrega.

---

### 14.3 Amostra representativa de missões (sem extração massiva de textos)

Selecionou-se uma amostra mínima de **9 missões** de `tasks.data` cobrindo combate, coleta, grupo, escolha (*Choose-One*), escala por razão de tempo, itens probabilísticos, hierarquia multinível e temporização:

| Categoria | `ID` | Prof. / Hierarquia | `method` | Grupo | Estrutura / Recompensa observada (sucesso) |
|---|---:|---|---:|---:|---|
| **Combate** | `9349` | `depth 0` | `1` (abate) | `0` | `1` alvo (`MONSTERS_WANTED`), `EXP = 2.000`, `SP = 450`, `Gold = 1.200`, `4` candidatos de itens |
| **Coleta** | `9233` | `depth 0` | `2` (coleta) | `0` | `2` itens (`ITEMS_WANTED`), `EXP = 50.000`, `SP = 10.000`, `Gold = 8.000`, `Rep = 8` |
| **Grupo** | `9286` | `depth 0` | `5` (especial) | `1` | Requer grupo (`bTeamwork = 1`) |
| **Escolha (*Choose-One*)** | `7885` | `depth 0` | `1` (abate) | `1` | *Procurado Núm. 11*: `EXP = 60.000`, `SP = 15.000`, `Rep = 5`, `4` conjuntos candidatos para escolha |
| **Escala por tempo (`AWARD_RATIO_SCALE`)** | `762` | `depth 0` | `1` (abate) | `1` | *Esforços Concentrados*: `2` faixas de recompensa por razão de tempo (`rS = 2`) |
| **Item probabilístico** | `9370` | `depth 0` | `5` (especial) | `0` | `1` candidato contendo item com `0 < m_fProb < 1` |
| **Hierarquia (raiz)** | `9350` | `depth 0` (`2` filhos) | — | — | Nó raiz com `2` missões subordinadas |
| **Hierarquia (subordinada)** | `9353` | `depth 2` (pai `9351`, `2` filhos) | — | — | Nó intermediário em árvore de 4 níveis (`depth 0..3`) |
| **Temporizada / cadeia** | `9130` | `depth 0` (`1` filho) | — | — | `EXP = 100`, encadeada com submissão |

---

### 14.4 Separação: configurações estáticas, UI/validações locais e autoridade do servidor

| Dimensão | Onde reside / Status | Evidência |
|---|---|---|
| **Árvore de missões, pré-requisitos estáticos, textos de diálogo e tabelas de recompensa** | `tasks.data` (`STATIC_CONFIG`), lido integralmente pelo cliente e pelo servidor | `0x00630c10` (`LAB-005C`) e `ATaskTempl` |
| **Pré-visualização de recompensas, verificação local de pré-requisitos, slots livres e diálogos/escolhas** | **Cálculo local / UI no cliente** (mesma biblioteca compartilhada `TaskTempl` compilada no cliente) | `0x00629dc7..0x0062a490`, `0x0062be16..0x0062c420` |
| **Aceitação, contagem oficial de abates, avanço de etapa, falha por timeout/morte, abandono e bloqueio de repetição/diárias** | **Autoridade do servidor (`gs`)** | Cliente mantém `ActiveTaskList` sincronizada por pacotes e envia solicitações ao servidor |
| **Rolagem de itens probabilísticos (`m_bRandChoose` / `m_fProb`), concessão real de EXP/SP/Gold/Itens e proteção contra duplicação** | **Autoridade exclusiva do servidor (`gs`)** | O cliente apenas pré-calcula slots necessários (`F-D07-5`) e exibe valores esperados; nenhuma rolagem RNG de entrega altera o inventário localmente |

---

### 14.5 Comparação somente leitura com `DEC-014` e `FORMULA_CATALOG.md` (`FML-045..FML-050`)

> Nenhuma alteração foi feita no repositório oficial `D:\Claude\REA-Perfect-World`.

| Referência REA | Modelo no REA (`APPROVED` / `EXPERIMENTAL`) | Evidência no legado 1.2.6 (`D07`) | Relação / Divergência |
|---|---|---|---|
| **`DEC-014`** (Sistema de missões e eventos) | Sistema híbrido modular: oficiais + procedurais + emergentes + recorrentes + eventos dinâmicos, com desacoplamento entre motor de objetivos e geradores. | Catálogo 100% estático em `tasks.data` (`7.992` nós fixos em árvores de até 4 níveis, 6 métodos fixos `0..5`), sem missões procedurais nem emergentes. | O REA preserva o núcleo de objetivos (`combate`, `coleta`, `interação`, `exploração`) e a hierarquia, mas estende com geração procedural/emergente. |
| **`FML-045`** (Utilidade de missão procedural $U_q = \sum w_i f_i$) | Pontuação ponderada para seleção de missões procedurais. | Ausente no legado (seleção é manual via NPC/gatilhos estáticos). | Exclusiva do REA. |
| **`FML-046` / `FML-047`** (Recompensa base $\text{XP}_q = \text{XP}_b(L)\cdot M_d\cdot M_t\cdot F_p$, $G_q = G_b(L)\cdot M_d\cdot M_u$) | Recompensas parametrizadas dinamicamente por nível $L$, dificuldade $M_d$, tipo $M_t$ e fadiga de repetição $F_p$. | Recompensas são valores absolutos tabelados por nó em `AWARD_DATA` (`EXP`, `SP`, `Gold`, `Rep`), com modificadores pontuais apenas para razão de tempo (`F-D07-1`, `11` nós), multiplicador de coleta/abate (`F-D07-3`) e flag `m_bUseLevCo` limitada a L150 (`F-D07-4`). | O legado depende de edição manual por missão; o REA substitui por curvas paramétricas contínuas. |
| **`FML-048`** (Fadiga de repetição $F_r(n) = F_{\min} + \frac{1-F_{\min}}{1+k\cdot n}$) | Atenuação suave de recompensas em missões repetíveis. | Ausente no cliente; o legado controla repetições por flags binárias/janelas de horário (`ulTimetable`) no servidor, sem decaimento contínuo. | Evolução anti-grind do REA. |
| **`FML-049` / `FML-050`** (Orçamento $\text{XP}_h = 60\cdot \text{XP}_q / T_{\min}$, $G_h = 60\cdot G_q / T_{\min}$) | Métricas de balanceamento por hora. | Não há cálculo de orçamento por hora no legado (apenas `m_ulTimeLimit` como limite rígido de falha ou faixas de `AWARD_RATIO_SCALE`). | Ferramenta de design e balanceamento do REA. |

---

### 14.6 Evidências, limitações e próximos passos (D07)

- Scripts adicionados em `D:\REA-PW-Lab\scripts\`: `Lab005DD07TaskConsumers.java`, `Lab005DD07TasksStatsAndSample.java`, `Lab005DD07AwardAndReq.java`.
- Artefatos persistidos em `rea-pw-lab-data`:

| Artefato privado | SHA-256 | Conteúdo |
|---|---|---|
| `/data/evidence/lab005d-d07-task-consumers.json` | `3bea51df0026c94b9bcf933fbffd35936961de5098548551fc0bb50e8ce0c1df` | consumidores de `ATaskTempl` e rotinas de recompensa/escalonamento em `elementclient-126.exe` |
| `/data/evidence/lab005d-d07-tasks-stats-sample.txt` | `7b43a5de366e4c8ae354ba33e4e6658d10f24647e12ff5920aa34a6718c827b3` | estatísticas completas dos `7.992` nós de `tasks.data` (`exactEOF = true`) e amostra representativa de 9 missões |
| `/data/evidence/lab005d-d07-award-details.txt` | `a2c9a6729880be2961ed52d073bbbbf19a8bf68d902700bf1d3941652712e69b` | disassembly de `0x00629e3d..0x0062a020` (slots de inventário / `m_bRandChoose`) e `0x0062bf00..0x0062c060` (multiplicador de entrega e `m_bUseLevCo` com teto L150) |

- **Limitações:** a tabela exata de coeficientes de nível referenciada após o teto L150 em `0x0062c092`, a tabela completa de pré-requisitos secundários (como títulos/reputação/horários avaliados em `CheckDeliverTask`) e toda a execução autoritativa de RNG, entrega de itens e controle de diárias/repetições permanecem no escopo de verificação futura (servidor `gs`).
- **Próximos passos (sequência planejada):**
  1. **D08 — Economia e probabilidades** (preços, taxas, fabricação, drops, loja/leilão e probabilidades).
  2. **D09 — Consolidação das fórmulas** (síntese final cliente vs. servidor e matriz completa frente ao `FORMULA_CATALOG.md`).


---

## 15. D08 — Economia e probabilidades

### 15.1 Moedas, canais de comércio e listas econômicas em `elements.data`

A auditoria estática de `elementclient-126.exe` (`/data/ghidra-projects/lab005b`, `-noanalysis -readOnly`) e `/samples/elements.data` (`:ro`) confirmou dois recursos monetários principais e cinco canais comerciais distintos no cliente:

- **Moedas e recursos econômicos:**
  - **Moedas (*Coins / Gold* de jogo):** moeda circulante padrão em inventário, NPCs, reparos, teleporte, fabricação, leilão, lojinhas e comércio P2P (teto de referência de cálculo `200.000.000` em `CDlgAuctionSellList`).
  - **Gold / Cash (*YuanBao*):** moeda premium consumida na Loja de Gold (`CDlgQShop` / `CDlgQShopItem`) e negociável contra Moedas na Bolsa de Ouro (`CDlgGoldAccount`, `CDlgGoldTrade`, `CDlgGoldInquire`).
  - **Alma (*SP / Skill Point*):** recurso secundário consumido na aprendizagem de habilidades (D03) e ganho em missões/fabricação.
- **Canais comerciais identificados via RTTI/vtables no cliente:**
  - Loja NPC (`CDlgShop` + `List 40..44, 50, 54, 55`), Comércio P2P direto (`CDlgTrade`), Lojinha de jogador (`CDlgBooth`), Casa de Leilões (`CDlgAuctionBase/BuyList/SellList/List/Search`), Bolsa de Ouro (`CDlgGoldTrade`) e Loja de Gold (`CDlgQShop`).

| Lista `elements.data` | Nome semântico confirmado | `DATA_TYPE` | `count` | `rec_size` | Papel econômico / probabilístico |
|---:|---|---:|---:|---:|---|
| **List 3 / 6 / 9** | `WEAPON` / `ARMOR` / `DECORATION_ESSENCE` | `0x04/07/0a` | `1.489 / 1.036 / 561` | `1.404 / 1.104 / 1.156 B` | Preço base/loja, reparo, decomposição, probabilidades de encaixes (`drop`/`make`), contagem de addons e `prob_unique`. |
| **List 35** | `STONE_ESSENCE` | `0x24` | `125` | `436 B` | Pedras da Alma para encaixe (`CDlgInstall`). |
| **List 38** | `MONSTER_ESSENCE` | `0x27` | `2.550` | `1.500 B` | Fontes de moedas e tabela de drops em 2 etapas normalizadas. |
| **List 40..44** | `NPC_SELL/BUY/REPAIR/INSTALL/UNINSTALL_SERVICE` | `0x29..0x2d` | `99 / 1 / 1 / 1 / 1` | `1.224 / 72 / 72 / 200 / 200 B` | Serviços comerciais, reparo e fusão/purificação de pedras em NPCs. |
| **List 50 / 54 / 55** | `NPC_TRANSMIT/MAKE/DECOMPOSE_SERVICE` | `0x33 / 0x37 / 0x38` | `51 / 81 / 4` | `460 / 1.224 / 72 B` | Sumidouros de moedas (teleporte, fabricação e desmontagem). |
| **List 67 / 68 / 69** | `RECIPE_MAJOR_TYPE` / `SUB_TYPE` / `RECIPE_ESSENCE` | `0x44 / 0x45 / 0x46` | `16 / 55 / 1.879` | `68 / 68 / 400 B` | Categorias e catálogo integral de receitas de fabricação. |
| **List 107** | `REFINE_TICKET_ESSENCE` | `0x6c` | `19` | `436 B` | Itens de refinamento e proteção contra falha (Pedra do Céu, Pedra Maligna, Céu e Terra, Pérolas do Dragão 1★..12★). |

---

### 15.2 Fórmulas econômicas comprovadas no cliente (`elementclient-126.exe`)

| ID | Fórmula comprovada no cliente | Variáveis / Condições / Arredondamentos | Endereço / Confiança |
|---|---|---|---|
| **`F-D08-1`** | **Arredondamento comercial de compra em NPC (`CECIvtrItem::GetScaledPrice`):** $$p_0 = \lfloor P_{\text{shop}}\cdot f_{\text{scale}} + 0{,}5 \rfloor, \quad P_{\text{tot}} = Q \cdot \begin{cases} 100 \cdot \lceil p_0 / 100 \rceil & p_0 \ge 1.000 \\ 10 \cdot \lceil p_0 / 10 \rceil & 100 \le p_0 < 1.000 \\ p_0 & p_0 < 100 \end{cases}$$ | Seleciona `m_iShopPrice` (`+0x20`) quando `m_iScaleType == 1` (`SCALE_BUY`), aplica arredondamento para cima ao múltiplo de `100` (`(p0+99)/100*100`) ou `10` (`(p0+9)/10*10`) e multiplica pela quantidade $Q$. | `0x0048ebe0..0x0048ec04`, `0x0048e9d0..0x0048ea4f` (**Alta**) |
| **`F-D08-2`** | **Venda de equipamento para NPC com desgaste (`CECIvtrEquip::GetScaledPrice`):** $$P_{\text{venda}} = \left\lfloor \frac{\text{End}_{\text{cur}} \cdot f_{\text{scale}} \cdot (P_{\text{unit}} \cdot Q)}{\text{End}_{\max}} + 0{,}5 \right\rfloor$$ | Quando `m_iScaleType == 2` (`SCALE_SELL`), se $\text{End}_{\text{cur}} \ne \text{End}_{\max}$ e $\text{End}_{\max} \ne 0$, reduz o valor de venda proporcionalmente à durabilidade restante (`FILD; FMUL; FIMUL; FIDIV; FADD 0.5f; _ftol`). | `0x00488530..0x00488598` (**Alta**) |
| **`F-D08-3`** | **Custo de reparação de equipamento (`CECIvtrEquip::GetRepairCost`):** $$C_{\text{reparo}} = \begin{cases} \text{RepairFee} & \text{End}_{\text{cur}} = 0 \\ \frac{\text{End}_{\max} - \text{End}_{\text{cur}}}{\text{End}_{\max}} \cdot \text{RepairFee} & 0 < \text{End}_{\text{cur}} < \text{End}_{\max} \\ 0 & \text{End}_{\text{cur}} \ge \text{End}_{\max} \end{cases}$$ | Lê `m_iCurEndurance` (`+0x64`), `m_iMaxEndurance` (`+0x68`) e `m_iRepairFee` (`+0x6c`). Retorna `float` (`FILD; FIDIV; FIMUL`). | `0x004884f0..0x0048852e` (**Alta**) |
| **`F-D08-4`** | **Depósito de listagem no Leilão (`CDlgAuctionSellList`):** $$V = \min(P_{\text{unit}} \cdot Q,\; 200.000.000), \quad D(h) = \max\left(500,\; \left\lfloor r(h) \cdot V \right\rfloor\right)$$ | Taxas exatas por duração: **`10%`** (`V/10`, 8h), **`15%`** (`V*15/100`, 16h) e **`20%`** (`V/5`, 24h), com piso mínimo de **`500` moedas** (`0x1f4`) e teto de base em `200.000.000` (`0xbebc200`). | `0x004ad121..0x004ad1b2` (**Alta**) |
| **`F-D08-5`** | **Taxa da Bolsa de Ouro (`CDlgGoldTrade`):** $$\text{Taxa}_{\text{GT}} = \left\lfloor 0{,}02 \cdot (\text{Preço} \cdot Q) \right\rfloor$$ | Valida preço múltiplo de `100` (`IDIV 0x64`) e teto `1.000.000` (`0xf4240`); aplica **`2%`** exatos (`double [0x00844ca8] = 0.02000000`, truncado por `_ftol`). | `0x004c9eea..0x004c9f00`, `0x004ca504..0x004ca51c` (**Alta**) |

**Exemplos numéricos sintéticos:**
- **`F-D08-1`:** item com $P_{\text{shop}} = 1.234$, $f_{\text{scale}} = 1{,}0$, $Q = 3 \Rightarrow p_0 = 1.234 \ge 1.000 \Rightarrow \lceil 1.234 / 100 \rceil \cdot 100 = 1.300 \Rightarrow P_{\text{tot}} = 3.900$.
- **`F-D08-2` / `F-D08-3`:** equipamento com `End = 60/100`, `P_unit = 10.000`, `f_scale = 1.0`, `RepairFee = 2.000` → venda por `6.000` moedas; reparo por `(40/100) × 2.000 = 800` moedas.
- **`F-D08-4` / `F-D08-5`:** leilão de item com valor-base `100.000` por 16h → depósito `max(500, 15.000) = 15.000`; ordem na Bolsa de Ouro de `500.000` moedas → taxa de `10.000` (`2%`).

---

### 15.3 Fabricação e profissões (`List 67 / 68 / 69` — `RECIPE_ESSENCE`)

A auditoria integral das **`1.879` receitas** (`List 69`, `400 B` por registro) comprovou o layout exato e a normalização das probabilidades:
- **Distribuição por profissão (`id_skill` em `+0x50`, `maxSkillLv = 10`):** Ferreiro (`158`: `582` receitas), Alfaiate (`159`: `446`), Artesão (`160`: `271`), Boticário (`161`: `212`), Forja/Especial (`164`: `102`; `165`: `14`) e Sem profissão/NPC geral (`0`: `252`).
- **Normalização e ausência de falha total:** **`1.879 / 1.879` (100%)** satisfazem $\sum_{k=0}^{3} p_k + p_{\text{fail}} = 1{,}000$, com **`0` receitas** apresentando `fail_probability > 0` (`+0x78`). Em **`644` receitas** com múltiplos resultados (equipamentos), o RNG seleciona entre variantes de estrelas/qualidade — padrão típico observado: **`67%` normal (`☆`) / `30%` 2★ (`☆☆`) / `3%` 3★ (`☆☆☆`)**.
- **Custos e insumos:** `486 / 1.879` receitas cobram taxa em moedas (`+0x80`, de `40` até `200.000.000`), consomem até `7` materiais distintos (em 32 slots `(id, num)` a partir de `+0x90`), possuem tempo fixo (`+0x84`, ex.: `3,0s..15,0s`) e concedem `EXP` (`+0x88`) e `SP` (`+0x8c`).

| Amostra (`List 69`) | `ID` | Profissão / Nível | Resultados `(id: prob)` | Ouro (`+0x80`) | Tempo | EXP / SP | Materiais |
|---|---:|---|---|---:|---:|---:|---:|
| *Lâmina das Cem Batalhas* | `4` | Ferreiro `158` (nv 2) | `[29: 0,67] [4519: 0,03] [4707: 0,30]` | `0` | `12,0 s` | `50 / 15` | `3` tipos (`9` un.) |
| *Arm. de Perna de Ouro Púrpura* | `131` | Alfaiate `159` (nv 2) | `[168: 0,67] [5019: 0,03] [4899: 0,30]` | `0` | `12,0 s` | `50 / 15` | `3` tipos (`3` un.) |
| *Seda Relampejante Veloz* | `610` | Especial `164` (nv 5) | `[4304: 1,00]` | `3.000` | `3,0 s` | `100 / 25` | `2` tipos (`2` un.) |
| *☆Armadura Pesada da Ave Carmim* | `1643` | Alfaiate `159` (nv 7) | `[12582: 1,00]` | `200.000` | `15,0 s` | `500 / 125` | `1` tipo (`1` un.) |

---

### 15.4 Probabilidades: drops, equipamentos, refinamento e proteção contra falhas

1. **Tabelas de drops de criaturas (`List 38 MONSTER_ESSENCE`, modelo em 2 etapas):**
   - **Etapa 1 (`+0x4c4..+0x4d0`, 4 floats):** distribuição discreta do número de itens dropados $k \in \{0, 1, 2, 3\}$ com $\sum P(k) = 1{,}00000$ (ex.: `Vespão Pequeno` L8: `[0,48684, 0,38487, 0,10263, 0,02566]`; `Campeão dos Dragões` L52: `[0,63132, 0,27651, 0,07373, 0,01843]`).
   - **Etapa 2 (`+0x4dc..+0x5d8`, 32 pares `(id, prob)`):** seleção ponderada dos itens com soma exata $\sum_{j=1}^{32} p_j = 1{,}00000$ (soma combinada das duas etapas = `2,00000` em todas as amostras verificadas).
2. **Geração aleatória de equipamentos (`List 3 WEAPON_ESSENCE`, `1.489` registros):**
   - **100% (`1.489 / 1.489`) normalizados em `1,0`:** probabilidades de encaixes ao dropar (`+0x2ac..+0x2b4`), encaixes ao fabricar (`+0x2b8..+0x2c0`) e contagem de addons aleatórios `0..3` (`+0x2c4..+0x2d0`). Além disso, `914 / 1.489` armas possuem `prob_unique > 0` (`+0x2d4`, ex.: `0,044..0,171`).
   - Nota: a probabilidade de obter 2 encaixes é sistematicamente maior na fabricação do que em drop (ex.: `Cajado do Monge` `id=126`: `dropHole = [0,600, 0,400, 0,000]` vs. `makeHole = [0,500, 0,450, 0,050]`).
3. **Refinamento e proteção contra falhas (`List 107 REFINE_TICKET_ESSENCE`, `19` registros):**
   - **`Pedra do Céu` (`id=12750`):** bônus aditivo `+0,1500` (`+15%`) de sucesso (`+0x168`); falha zera o refino.
   - **`Pedra Maligna` (`id=12751`):** bônus aditivo `+0,0350` (`+3,5%`) em `+0x168` e proteção contra zerar (`+0x164 = 1,0000` → em falha, reduz apenas `-1` nível).
   - **`Pedra do Céu e da Terra` (`id=12980`):** preserva o nível em falha (`+0x16c = 1`) e substitui a tabela de chance de `+1` até `+12` (`+0x170..+0x19c`): `100%`, `25%`, `10%`, `4%`, `1,67%`, `0,77%`, `0,47%`, `0,25%`, `0,13%`, `0,07%`, `0,04%`, `0,02%`.
   - **`Pérolas do Dragão 1★..12★` (`id=15038..15049`):** `+0x16c = 1` e **`100%` (`1,0000`) garantido** de `+1` até `+k`.
   - **Proteção contra falhas consecutivas (*pity*):** **não identificada** em `elements.data` nem no cliente. A mitigação de risco no legado 1.2.6 é 100% baseada em itens consumíveis de `List 107`.

---

### 15.5 Separação: configurações estáticas, cálculos locais e autoridade do servidor

| Dimensão | Onde reside / Status | Evidência |
|---|---|---|
| **Preços de compra/venda em NPC (`F-D08-1`/`F-D08-2`), reparo (`F-D08-3`), depósito de leilão (`F-D08-4`) e taxa de 2% da Bolsa de Ouro (`F-D08-5`)** | **Calculados localmente para UI/pré-visualização** e validados/executados de forma autoritativa pelo servidor (`gs` / `gdeliveryd`) | `0x0048e9d0`, `0x004884f0`, `0x00488530`, `0x004ad121`, `0x004ca504` |
| **Tabelas de receitas (`List 69`), encaixes/addons (`List 3/6/9`), drops (`List 38`) e tickets de refino (`List 107`)** | **Configuração estática (`elements.data`)**; o cliente lê nomes/requisitos/custos para UI, mas **não executa RNG** | `CDlgEquipRefine` (`0x004c3080..0x004c3c00`) sem nenhuma instrução `FMUL`/`FDIV` ou rolagem aleatória |
| **Execução de RNG (drops, qualidade de craft, encaixes, addons, sucesso/falha de refino) e liquidação financeira (saldos, comissão final do leilão, anti-duplicação)** | **Autoridade exclusiva do servidor (`gs` / `gdeliveryd` / `gamedbd`)** | Ausência de motor RNG econômico/de refino em `elementclient-126.exe` |

---

### 15.6 Comparação somente leitura com `DEC-008`, `DEC-015`, `DEC-016` e `FORMULA_CATALOG.md`

> Nenhuma alteração foi feita no repositório oficial `D:\Claude\REA-Perfect-World`.

| Referência REA | Modelo no REA (`APPROVED` / `EXPERIMENTAL`) | Evidência no legado 1.2.6 (`D08`) | Relação / Divergência |
|---|---|---|---|
| **`DEC-008` / `FML-016..FML-019`** (Itemização, qualidade e aprimoramento) | Itemização híbrida (oficiais + procedurais + evolução contínua); aprimoramento linear ilustrativo $M(u)=1+0{,}05u$ e orçamento ponderado $\sum w_i = 1$. | Equipamentos estáticos com sorteio de encaixes/addons normalizados ($\sum p = 1$) e refinamento punitivo até `+12` (chance caindo até `0,02%` na Pedra do Céu e da Terra, sem *pity*, mitigado por Pérolas do Dragão `100%`). | O REA substitui a itemização puramente estática e o refino punitivo por evolução contínua e orçamento de poder controlável. |
| **`DEC-015` / `FML-051..FML-062`** (Economia autorregulada, preços dinâmicos e negociação) | Preço dinâmico $P = P_b((D+\varepsilon)/(S+\varepsilon))^\alpha$, controle monetário $M(t+1)=M_t+F_t-S_t$, inflação $\pi_t$ e desconto por atributo $B(I)$. | Preços de NPC 100% estáticos (com arredondamento `F-D08-1` e desconto por desgaste `F-D08-2`); mercado livre via Lojinhas, Leilão (`10%/15%/20%` depósito, piso `500`) e Bolsa de Ouro (`2%` taxa); sem formação dinâmica de preços por NPC nem atributo de negociação. | O legado já possui sumidouros clássicos (reparo, teleporte, receitas, leilão, Bolsa de Ouro), mas sem motor de autorregulação nem preços dinâmicos. |
| **`DEC-016` / `FML-063..FML-070`** (Profissões e fabricação modular) | Progressão profissional independente e ilimitada (`XPprof = a_p L^{b_p}`), qualidade contínua $Q = \sum w_i F_i$ e redução de tempo por maestria (`FML-070`). | 4 profissões principais (`158..161`) limitadas ao nível `10`; tempo de fabricação fixo por receita (`+0x84`); qualidade definida por sorteio discreto (`67%/30%/3%`) sem influência de atributos ou ferramentas. | Evolução direta do REA: remove teto de nível 10 e substitui RNG discreto de estrelas por qualidade ponderada e maestria contínua. |

---

### 15.7 Evidências, limitações e próximos passos (D08)

- Scripts adicionados em `D:\REA-PW-Lab\scripts\`: `Lab005DD08EconCraftRecon.java`, `Lab005DD08ElementsSample.java`, `Lab005DD08ClientConsumers.java`, `Lab005DD08ElementsDeepSample.java`, `Lab005DD08FormulasAndUI.java`, `Lab005DD08RefineAndDropStats.java`, `Lab005DD08ClientMath.java`, `Lab005DD08ExactEconFormulas.java`, `Lab005DD08Constants.java`.
- Artefatos persistidos em `rea-pw-lab-data`:

| Artefato privado | SHA-256 | Conteúdo |
|---|---|---|
| `/data/evidence/lab005d-d08-elements-deep.txt` | `5dc0760c0fecf5936a54817aa819075faaeb9ec73d0e9d652fc3c7e34b6ad0e4` | auditoria das `1.879` receitas (`List 69`), probabilidades de `1.489` armas (`List 3`) e listas tardias (`89..118`) |
| `/data/evidence/lab005d-d08-refine-drops.txt` | `77037248734337dc4a4b4828e68d2ec87656d70f7622382eec3cd5e106e6777d` | todos os `19` tickets de refino (`List 107`), drops em 2 etapas de `List 38` e serviços de NPC (`List 40/50/54`) |
| `/data/evidence/lab005d-d08-client-math.txt` | `1ef191554589e31e36f1fba3b8a06f3c57c4af8a7ba5e2c80393664a19759edb` | vtables de `CECIvtrItem`, `CECIvtrEquip`, `CDlgAuction*`, `CDlgGoldTrade`, `CDlgProduce`, `CDlgEquipRefine` e disassembly de `GetRepairCost` (`0x004884f0`) |
| `/data/evidence/lab005d-d08-exact-econ.txt` | `1181d78336a9cc7732e54e2f7761a5750f42281ccb0d0ea6d3e478982bfcb78d` | disassembly de `GetScaledPrice` (`0x0048ebe0`, `0x00488530`), `CDlgAuctionSellList`, `CDlgGoldTrade` e prova negativa de RNG em `CDlgEquipRefine` |
| `/data/evidence/lab005d-d08-constants.txt` | `f0c6080e2f813a9b5236936046e3f7087e7ec24534a45f5e511766b93ce6ca0d` | constante `0.02000000` (`[0x00844ca8]`), arredondamento comercial em `0x0048e9d0` e taxas `10%/15%/20%` (piso `500`) em `0x004ad121` |

- **Limitações:** a tabela base de chance de refinamento sem ticket (residente no servidor `gs`), a comissão percentual cobrada sobre a venda concluída no leilão (executada em `gdeliveryd`), e o algoritmo PRNG efetivo do servidor para drops, fabricação e refinamento permanecem fora do binário cliente (`SERVER_AUTHORITATIVE`).
- **Próximo passo (aguardando autorização):**
  1. **D09 — Consolidação das fórmulas** (síntese final cliente vs. servidor de D01..D08 e matriz completa frente ao `FORMULA_CATALOG.md`).


---

## 16. D09 — Consolidação final do LAB-005D

### 16.1 Catálogo consolidado de referência e totais deduplicados

Todos os resultados de **D01 a D08** (incluindo **D03-B** `ElementSkill.dll` e a correção pontual de **D06**) foram consolidados e deduplicados no catálogo dedicado:

- **Catálogo de referência legado (separado do `FORMULA_CATALOG.md` oficial):** `D:\Claude\Perfect World\Para o REA_registros\LAB-005D\PW126-CATALOGO-FORMULAS.md`

| Dimensão consolidada (deduplicada) | Quantidade | Detalhamento |
|---|---:|---|
| **Fórmulas únicas comprovadas no cliente (`CLIENT_PROVEN`)** | **`12`** | `PW-F05..F10`, `PW-F17..F21`, `PW-F22a` (temporização, alcance, cultivo, estados visuais, escalas/multiplicadores/slots de missões e custos/CD em `ElementSkill.dll`). |
| **Fórmulas únicas de interface/preview (`UI_PREVIEW`)** | **`11`** | `PW-F01..F04`, `PW-F11..F16`, `PW-F22b`, `PW-F23` (redução de defesa, crítico, APS, alocação, durabilidade, reparo, venda, compra NPC, depósito de leilão, taxa 2% Bolsa de Ouro, tooltips de skill e lookup de XP). |
| **Total de fórmulas únicas catalogadas** | **`23`** | `5` duplicidades eliminadas entre D01/D02 (`F1/F2/F3`) e D04/D08 (`reparo` e `venda`). |
| **Tabelas e conjuntos de parâmetros estáticos (`STATIC_TABLE`)** | **`11`** | `PW-T01..T11` (`List 0, 3, 6, 9, 21, 35, 37, 38, 40..44, 50, 54, 55, 57, 67..69, 71, 72, 77, 90, 107`, `tasks.data`, `ElementSkill.dll`, estruturas em memória). |
| **Aproximações e hipóteses (`APPROX_HYPOTHESIS`)** | **`3`** | `PW-H01..H03` (`List 72`, campos sem consumidor de `List 71`, tendência empírica de HP/PDef de criaturas). |
| **Regras pendentes de confirmação no servidor (`LAB-005F`)** | **`16`** | `SRV-01..SRV-16` (catálogo consolidado na Seção 6 de `PW126-CATALOGO-FORMULAS.md`). |
| **Artefatos de evidência validados (`rea-pw-lab-data`)** | **`37`** | **`37 / 37` (100%)** revalidados via `sha256sum` sem divergência. |

---

### 16.2 Reconciliação de duplicidades e inconsistências (auditoria D09)

1. **D04 (`F-D04-2`) vs. D08 (`F-D08-3`) — Reparação:** reconciliados em **`PW-F12`**, preservando ambas as camadas reais do binário (`0x004884f0` `GetRawRepairCost` em `float` + `0x004884c0` `GetRepairCost` inteiro com piso mínimo de `1` moeda quando danificado).
2. **D04 (`F-D04-3`) vs. D08 (`F-D08-2`) — Venda de equipamento com desgaste:** `100%` consistentes (`0x00488530`), unificados em **`PW-F13`**.
3. **D01 (`F1/F2/F3`) vs. D02 (`F-D02-1/2/3`):** duplicidades unificadas em **`PW-F01`**, **`PW-F02`** e **`PW-F03`**, corrigindo o erro de digitação de offsets em D02 (confirmado que em `ROLEEXTPROP`, `+0x88` é Defesa Física e `+0x74..+0x84` são as 5 Defesas Mágicas, conforme D01).
4. **D04 vs. D08 — Identificação semântica de `List 21` e `List 35`:** corrigida a rotulagem de D04 (`List 21` com `622` registros é **`SKILLTOME_ESSENCE`**, livros de habilidade; **`List 35`** com `125` registros é **`STONE_ESSENCE`**, pedras da alma), validada pela leitura UTF-16LE em D08.
5. **D06 — Contagens de HP em `List 38`:** confirmada a correção já aplicada na Seção 13.1 (`516` na faixa `20.000 <= HP < 100.000` + `840` com `HP >= 100.000` = `1.356` com `HP >= 20.000`).

---

### 16.3 Validação integral de evidências e integridade SHA-256 (`37 / 37`)

A revalidação completa via `sha256sum` no volume privado `rea-pw-lab-data` confirmou integridade **100% (`37 / 37` arquivos)**:
- Todos os `33` artefatos já tabulados nas seções D01–D08 mantiveram hashes idênticos.
- Adicionam-se ao inventário final os `4` artefatos intermediários de D08 para rastreabilidade integral:
  - `/data/evidence/lab005d-d08-econ-recon.txt` — `3b2eed1cb5ca79ef5c4f8aa9635a86e88b15061ae81b82b4ffa29ad23cab8b3d`
  - `/data/evidence/lab005d-d08-elements-sample.txt` — `d6ca9a990b920cd242885979bd3d292967366f2c7453fa7ebdc58d4c435f2d57`
  - `/data/evidence/lab005d-d08-client-consumers.txt` — `e1aea28892388c9838e8192d41c6ddf4e9297d063a34ba6656a2387d8f36cc9f`
  - `/data/evidence/lab005d-d08-formulas-ui.txt` — `3a5dc6d9466b020f1a3157ba43d4eb69554a8ca8ba403a9be203c23e8bdc829a`

---

### 16.4 Limitações finais do `LAB-005D` e recomendações para `LAB-005E` / `LAB-005F`

- **Limitações:** toda a lógica de autoridade de combate, IA, spawn, RNG de drops/fabricação/refino, liquidação econômica e progressão de atributos primário→secundário (`SRV-01..SRV-16`) reside nos binários do servidor (`gs`, `gdeliveryd`, `gamedbd`), fora do escopo do cliente 1.2.6.
- **Recomendações para `LAB-005E`:**
  1. Preservar integralmente a separação entre o catálogo histórico (`PW126-CATALOGO-FORMULAS.md`) e o `FORMULA_CATALOG.md` oficial do REA.
  2. Ao investigar formatos gráficos, interface, protocolo de rede ou motores do cliente em `LAB-005E`, reutilizar os mapas de vtables, `ROLEEXTPROP`, `CECSkill`, `CECIvtrEquip` e os leitores estruturais de `elements.data` / `tasks.data` já validados em `LAB-005C` e `LAB-005D`.
  3. Quando o projeto avançar para `LAB-005F` (Arquitetura do servidor), atacar diretamente os `16` itens de `SRV-01..SRV-16` sem repetir auditorias de cliente já concluídas.

> **Estado final do `LAB-005D`:** **CONCLUÍDO** (D01–D09 + D03-B). Aguardando autorização para iniciar **`LAB-005E`**.
