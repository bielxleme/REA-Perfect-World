# TK-03-E10 — Especificação Estrutural `path.sev` v1 (trajetórias)

**Estado:** `PARTIAL / STRUCTURAL_LAYOUT_PROVEN_AND_EMPIRICALLY_VALIDATED`
**Origem do layout:** inspeção estática de `/PWServer/gamed/gs` (ELF32/DWARF2/IA-32): `CSevBezierMan::Load` (`0x081fd3c8`) e `CSevBezier::Load` (`0x081fbe9e`) de `sevbezier.cpp`; `path_manager::Init` (`0x081fa104`) de `pathman.cpp`. O binário não foi executado.

## 1. Cabeçalho

- `+0x00` (`int32 LE`): versão do arquivo. O carregador recusa valores acima de `1`; o toolkit exige `1`.
- `+0x04` (`uint32 LE`): quantidade de trajetórias (fonte oficial: `227`).

## 2. Trajetória (`CSevBezier`), na ordem serializada

| Ordem | Campo | Tamanho em disco | Preservação |
|---:|---|---|---|
| 1 | versão da curva | `4` B | bruto |
| 2 | `object_id` | `4` B | bruto |
| 3 | `global_id`, `next_global_id` | `8` B, somente se versão `> 1` | brutos |
| 4 | `point_count` | `4` B | bruto |
| 5 | pontos: posição e direção (`6 × float32`) | `point_count × 24` B | bits brutos |
| 6 | `segment_count` | `4` B | bruto |
| 7 | segmentos: âncora inicial, âncora final (`6 × float32`), ponto inicial, ponto final (`int32`), comprimento (`float32`) | `segment_count × 36` B | bits brutos |

O toolkit exige `EOF` exato e recusa resíduos, truncamento e contagens incompatíveis com o tamanho. A fonte oficial contém apenas curvas de versão `3`; o ramo de versão `≤ 1` foi testado somente com dados sintéticos.

## 3. Unidade de registro

- `PATH`: uma por trajetória. É a unidade que o carregador indexa (tabela por `object_id`).
- Pontos e segmentos ficam aninhados na trajetória, na ordem serializada. Não têm identificador próprio e não são contados como registros.

## 4. Fronteiras preservadas

- Unidades espaciais, orientação dos eixos e interpolação não são presumidas; `value` é `null` para valores não finitos e `raw_hex` é autoritativo.
- Encadeamento (`next_global_id`) e relação com `NPCGen` (`iPathID`) permanecem `NOT_DECODED`.
- A amostragem de pontos de rota que o servidor faz em memória (`path_manager::Init`) não está no arquivo e não foi implementada.
- O validador de [path-catalog-0.1.json](schemas/path-catalog-0.1.json) interpreta o subconjunto de JSON Schema usado; é teste de conformidade contratual, não validação independente de schema.
