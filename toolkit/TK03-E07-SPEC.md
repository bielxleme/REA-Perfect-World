# TK-03-E07 — Especificação Estrutural Comprovada de `aipolicy.data` (Versão 0)

**Estado:** `PARTIAL / STATICALLY_AND_EMPIRICALLY_VERIFIED_LAYOUT`
**Fontes de comprovação (somente leitura):**
- Executável `/PWServer/gamed/gs` (`135.643.138` B, SHA-256 `812ced58a8be6f3578979421dddb6a7d8a95049a3ae0ee8ce1b79fca830e7c8e`): CU DWARF2 `policy.cpp` e desmontagem IA-32 integral de `CPolicyDataManager::Load` (`0x0821579a`, `477` B), `CPolicyData::Load` (`0x082154c4`, `260` B), `CTriggerData::ReadConditonTree` (`0x08213f94`, `346` B), `CTriggerData::Load` (`0x08214364`, `1.831` B), jump tables em `.rodata` (`0x0851c728` e `0x0851c764`), `ConvertCondition` (`0x08211408`) e `ConvertTarget` (`0x08211782`).
- Arquivo `/PWServer/gamed/config/aipolicy.data` (`231.898` B, SHA-256 `e4a0d4eabf6a9b02dfae1567978d37562d62ebc2055a5f36047989d7b487d3d6`): cobertura empírica de `100,0%` (`3.377` segmentos, cursor final `231.898`, `0` bytes residuais).

---

## 1. Hierarquia e Segmentos Binários (Little-Endian)

1. **`HEADER_V0` (`8` B, cabeçalho do arquivo em `CPolicyDataManager::Load`):**
   - `+0x00` `uVersion`: `uint32` (`== 0`; qualquer valor `!= 0` é recusado);
   - `+0x04` `iNumPolicy`: `int32` (`>= 0`; total de políticas-raiz).
2. **`AIPOLICY_POLICY` (`12` B, cabeçalho da política-raiz em `CPolicyData::Load`):**
   - `+0x00` `uVersion`: `uint32` (`== 0`);
   - `+0x04` `uID`: `uint32` (identificador bruto da política);
   - `+0x08` `iNumTrigger`: `int32` (`>= 0`; quantidade de gatilhos subordinados `CTriggerData`).
3. **`AIPOLICY_TRIGGER` (`139 + sizeof(condition_tree) + 4` B, em `CTriggerData::Load`):**
   - Prefixo fixo (`139` B):
     - `+0x00` `uVersion`: `uint32` (`0` ou `1`; na fonte real todos os `1.022` gatilhos são `uVersion == 1`);
     - `+0x04` `uID`: `uint32` (ID local do gatilho);
     - `+0x08` `bActive`: `uint8` bruto;
     - `+0x09` `bRun`: `uint8` bruto;
     - `+0x0A` `bAttackValid`: `uint8` bruto;
     - `+0x0B` `szName[128]`: `128` bytes fixos (`encoding = UNKNOWN`).
   - Árvore binária recursiva de condições (`CTriggerData::ReadConditonTree`):
     - Cada nó lê `iType` (`int32`, `_e_condition` `0..8`), `iParamSize` (`int32`) e `param[iParamSize]`:
       - `0` (`c_time_come`, `4` B): `C_TIME_COME { uint32 uID }`;
       - `1` (`c_hp_less`, `4` B): `C_HP_LESS { float32 fPercent }`;
       - `2` (`c_start_attack`, `0` B);
       - `3` (`c_random`, `4` B): `C_RANDOM { float32 fProbability }`;
       - `4` (`c_kill_player`, `0` B);
       - `5` (`c_not`, `0` B, unário);
       - `6` (`c_or`, `0` B, binário);
       - `7` (`c_and`, `0` B, binário);
       - `8` (`c_died`, `0` B).
     - Laço de tags de subnós (`int32`): `1` = ramo esquerdo (`pLeft`), `2` = ramo direito (`pRight`), `3` = terminador de folha sem filhos, `4` = terminador de nó após filhos.
   - Sufixo do gatilho (`4` B): `iNumOperation` (`int32 >= 0`, quantidade de ações subordinadas `_s_operation`).
4. **`AIPOLICY_OPERATION` (`8 + sizeof(op_param) + sizeof(target_param)` B, em `CTriggerData::Load`):**
   - `iType` (`int32`, `_e_operation` `0..14`):
     - `0` (`o_attact`): `O_ATTACK_TYPE` (`4` B: `uint32 uType`);
     - `1` (`o_use_skill`): `O_USE_SKILL` (`8` B: `uint32 uSkill, uint32 uLevel`);
     - `2` (`o_talk`): `O_TALK_TEXT` (`4` B `uint32 uSize` + `uSize` bytes brutos de `szData`, `encoding = UNKNOWN`);
     - `3` (`o_reset_hate_list`): `0` B;
     - `4` (`o_run_trigger`), `5` (`o_stop_trigger`), `6` (`o_active_trigger`), `8` (`o_kill_timer`): `4` B (`uint32 uID`);
     - `7` (`o_create_timer`): `O_CREATE_TIMER` (`12` B: `uint32 uID, uPeriod, uCounter`);
     - `9` (`o_flee`), `10` (`o_set_hate_to_first`), `11` (`o_set_hate_to_last`), `12` (`o_set_hate_fifty_percent`), `13` (`o_skip_operation`): `0` B;
     - `14` (`o_active_controller` — `O_ACTIVE_CONTROLLER`, dependente de `trigger.uVersion`):
       - se `trigger.uVersion == 0` (`0x0821464d`): `4` B em disco (`uint32 uID`; `bStop = 0` apenas em RAM);
       - se `trigger.uVersion == 1` (`0x082149d2`): `8` B em disco (`uint32 uID`, `uint8 bStop`, `3` bytes de alinhamento da struct C++ preservados brutos).
   - Alvo (`_s_target`):
     - `iTargetType` (`int32`, `_e_target` `0..7`: `t_hate_first`, `t_hate_second`, `t_hate_others`, `t_most_hp`, `t_most_mp`, `t_least_hp`, `t_occupation_list`, `t_self`);
     - se `iTargetType == 6` (`t_occupation_list`): `4` B adicionais (`uint32 uOccupationBitmask`, máscara de `_e_occupation` `1..128`); caso contrário, `0` B.

---

## 2. Fronteiras Semânticas e Referenciais Preservadas
- Nenhuma referência externa (`uID` da política ↔ `MONSTER_ESSENCE`, `uSkill`, `O_ACTIVE_CONTROLLER.uID` ↔ `npcgen.data`) é resolvida por igualdade numérica (`references.state = "NOT_DECODED"`).
- `szName[128]` e `O_TALK_TEXT` permanecem com `encoding = "UNKNOWN"` e bytes brutos preservados.
- Padrões IEEE-754 `float32`, flags `uint8` e bytes de alinhamento de `O_ACTIVE_CONTROLLER` v1 são preservados bit a bit.
