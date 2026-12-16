# TK-03-E08 — Especificação Estrutural `tasks.data` v55 (`ATaskTempl`)

**Estado:** `PARTIAL / STRUCTURAL_LAYOUT_PROVEN_AND_EMPIRICALLY_VALIDATED`  
**Escopo:** Desserialização binária contígua de `/PWServer/gamed/config/tasks.data` (versão `55`, magic `0x93858361`), reaproveitando integralmente a especificação estática e empírica recuperada no [LAB-005C](../governance/labs/LAB-005C/LAB-005C-relatorio.md) (`0x00630c10`, `0x0062e550`, `0x0062f6c0`, `0x0062cd70`) sem reabrir `gs` ou `libtask.so`.

---

## 1. Cabeçalho e Tabela de Offsets (`HEADER_AND_OFFSETS_V55`)

- `+0x00` (`uint32 LE`): `magic == 0x93858361` (`2.475.000.673`).
- `+0x04` (`uint32 LE`): `version == 55` (`0x37`).
- `+0x08` (`uint32 LE`): `root_count` (na fonte oficial: `2.817`).
- `+0x0C .. +0x0C + 4 * root_count` (`root_count × uint32 LE`): `root_offsets[0 .. root_count - 1]`, estritamente crescentes, com `root_offsets[0] == 12 + 4 * root_count` (`11.280` B) e correspondência exata (`0` desalinhamentos) com o início de cada missão-raiz `i`.

---

## 2. Segmentação Contígua por Nó `ATaskTempl` (`TASK_ROOT` e `TASK_SUBNODE`)

Cada nó `ATaskTempl` (`1.548` B = `0x60c` em memória) é particionado em disco pelo seu próprio intervalo contíguo `[self_start, self_end)`, encerrado imediatamente após o rodapé `sub_count` (`4` B), seguido em pré-ordem pelos `sub_count` nós filhos recursivos (`depth + 1`, teto `MAX_TASK_DEPTH = 32`). Tamanho mínimo próprio por nó: `1.488` B.

| Ordem | Sub-bloco | Condição / Contagem | Tamanho em disco | Preservação na IR / Store |
|---:|---|---|---|---|
| 1 | `fixed_base` (`ATaskTemplFixedData`) | Sempre | `534` B (`0x216`) | `m_ID_raw_u32` (`+0x00`), flags/contadores de controle e SHA-256 + bytes brutos no store |
| 2 | `sign_block` | `byte[+0x40] != 0` (`has_sign_raw_u8`) | `60` B ou `0` B | Flag `uint8` bruto preservado + SHA-256 + bytes brutos |
| 3 | `timetable_48b` | `uint32[+0x4E]` (`ulTimetable`) | `count × 48` B | Contagem, offset relativo, tamanho e SHA-256 + bytes brutos |
| 4 | `prem_items_13b` | `uint32[+0xCA]` (`ulPremItems`) | `count × 13` B | Contagem, offset relativo, tamanho e SHA-256 + bytes brutos |
| 5 | `given_items_13b` | `uint32[+0xD3]` (`ulGivenItems`) | `count × 13` B | Contagem, offset relativo, tamanho e SHA-256 + bytes brutos |
| 6 | `team_mems_32b` | `byte[+0x176] != 0` (`b_teamwork_raw_u8`) | `uint32[+0x191] × 32` B ou `0` B | Flag `uint8` e `ulTeamMems` bruto preservados mesmo quando não serializado |
| 7 | `monsters_wanted_22b` | `uint32[+0x1A2]` (`ulMonstersWanted`) | `count × 22` B | Contagem, offset relativo, tamanho e SHA-256 + bytes brutos |
| 8 | `items_wanted_13b` | `uint32[+0x1AA]` (`ulItemsWanted`) | `count × 13` B | Contagem, offset relativo, tamanho e SHA-256 + bytes brutos |
| 9 | `award_s`, `award_f` (`2 × AWARD_DATA`) | Sempre (`75` B + `uint32[+0x43] × AWARD_ITEMS_CAND`) | `75 + Σ(1 + 4 + n × 13)` B cada | `ulCandItems`, pares `(flag_raw_u8, item_count)` e SHA-256 + bytes brutos |
| 10 | `awak_ratio_s`, `awak_ratio_f` (`2 × AWARD_RATIO_SCALE`) | Sempre (`4` B `ulScales` + `20` B + `ulScales × AWARD_DATA`) | `24 + Σ AWARD_DATA` B cada | `ulScales`, sub-descritores `AWARD_DATA` e SHA-256 + bytes brutos |
| 11 | `awak_items_s`, `awak_items_f` (`2 × AWARD_ITEMS_SCALE`) | Sempre (`4` B `ulScales` + `4` B `ulItemId` + `20` B + `ulScales × AWARD_DATA`) | `28 + Σ AWARD_DATA` B cada | `ulScales`, `ulItemId_raw_u32`, sub-descritores e SHA-256 + bytes brutos |
| 12 | `masked_strings[0..3]` | Sempre (`4 × [uint32 char_len + char_len × 2 B]`) | `4 + char_len × 2` B cada | `encoding = UNKNOWN_XOR_MASKED_UTF16LE`, `payload_sha256` (zero texto proprietário extraído) |
| 13 | `talk_procs[0..4]` | Sempre (`5 × [136 B + num_win × (12 B + text_len×2 + 4 B + num_opt×136 B)]`) | Variável (`>= 136` B cada) | `id_talk_raw_u32`, `window_shapes`, `encoding = UNKNOWN` e SHA-256 + bytes brutos |
| 14 | `sub_count_footer` | Sempre (`uint32 LE`) | `4` B | Define `expected_child_count` da recursão hierárquica em pré-ordem |

---

## 3. Fronteiras Epistêmicas Preservadas

- **Semântica interna `PARTIAL` / `PENDING`:** campos internos não controladores nos blocos de `534` B, `75` B, `32` B, `22` B e `13` B não recebem interpretação funcional inferida.
- **Referências externas `NOT_DECODED`:** vínculos com itens, monstros, NPCs, habilidades, mapas/zonas e pré-requisitos entre missões permanecem `NOT_DECODED`.
- **Servidor e `SRV-13` (`libtask.so`):** permanece `PARTIAL`; a comprovação de desserialização estrutural até `EOF` exato não equivale à implementação ou validação funcional do motor de missões.
