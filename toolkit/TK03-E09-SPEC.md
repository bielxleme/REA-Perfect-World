# TK-03-E09 — Especificação Estrutural `extra_drops.sev` v1

**Estado:** `PARTIAL / STRUCTURAL_LAYOUT_PROVEN_AND_EMPIRICALLY_VALIDATED`
**Origem do layout:** inspeção estática de `/PWServer/gamed/gs` (ELF32/DWARF2/IA-32), `load_extra_drop_tables` em `0x081e7fa0` e estrutura `EXTRADROPTABLE` de `extra_drop_table.cpp`. O binário não foi executado.

## 1. Cabeçalho

- `+0x00` (`uint32 LE`): `version == 1`.
- `+0x04` (`uint32 LE`): `table_count` (fonte oficial: `15`).

## 2. Tabela, na ordem serializada

| Ordem | Campo | Tamanho em disco | Preservação |
|---:|---|---|---|
| 1 | `monster_count` | `4` B | bruto |
| 2 | `id_monsters` | `monster_count × 4` B | `uint32` brutos |
| 3 | `drop_items[256]` (`uint32 id`, `float32 probability`) | `2.048` B | `id` bruto e bits da probabilidade |
| 4 | `name` (`char[128]`) | `128` B | opaco, `encoding = UNKNOWN`, SHA-256 |
| 5 | `type` (`EDT_TYPE`) | `4` B | bruto; rótulos `1 = EDT_TYPE_REPLACE`, `2 = EDT_TYPE_ADDON` |
| 6 | `drop_num_probability[8]` (`float32`) | `32` B | bits brutos |

Cada tabela ocupa `2.216 + 4 × monster_count` B. A ordem em disco difere da ordem dos membros em memória.

O carregador original não exige fim de arquivo. O toolkit exige `EOF` exato e recusa resíduos, truncamento e contagens incompatíveis com o tamanho.

## 3. Unidade de registro

- `DROP_TABLE`: uma por tabela.
- `DROP_ENTRY`: cada posição de `drop_items` com pelo menos um byte diferente de zero.
- Não são registros: o cabeçalho, os IDs de monstro (valores da tabela), as posições totalmente zeradas e as `8` probabilidades de quantidade.

## 4. Fronteiras preservadas

- Probabilidades não são normalizadas; `value` é `null` para valores não finitos e `raw_hex` é autoritativo.
- IDs de monstros e itens permanecem `NOT_DECODED`.
- A aplicação em jogo de `REPLACE`/`ADDON` e o sorteio não foram implementados nem testados.
- O validador de [extra-drops-catalog-0.1.json](schemas/extra-drops-catalog-0.1.json) interpreta o subconjunto de JSON Schema usado; é teste de conformidade, não validação independente.
