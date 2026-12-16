# TK-03-E11 — Especificação Estrutural `precinct.sev` v6 e `region.sev` v5

**Estado:** `PARTIAL / STRUCTURAL_LAYOUT_PROVEN_AND_EMPIRICALLY_VALIDATED`
**Origem do layout:** inspeção estática de `/PWServer/gamed/gs` (ELF32/DWARF2/IA-32): `CELPrecinctSet::Load` (`0x081e61b0`) e `CELPrecinct::Load` (`0x081e58fa`) de `el_precinct.cpp`; `CELRegionSet::Load` (`0x081e78b2`), `CELRegion::Load` (`0x081e68c6`) e `CELTransportBox::Load` (`0x081e6f28`) de `el_region.cpp`. O binário não foi executado.

Todos os inteiros são `LE` de `4` B; `VECTOR3` são três `float32` (`12` B).

## 1. `precinct.sev` v6

Cabeçalho (`12` B): `version == 6`, `precinct_count`, carimbo de tempo.

| Ordem | Campo do recinto | Tamanho em disco |
|---:|---|---|
| 1 | `vertex_count` | `4` B |
| 2 | `priority` | `4` B |
| 3 | `dst_instance_id` | `4` B |
| 4 | `src_instance_id` | `4` B |
| 5 | `domain_id` | `4` B |
| 6 | `city_position` (`VECTOR3`) | `12` B |
| 7 | vértices | `vertex_count × 12` B |

## 2. `region.sev` v5

Cabeçalho (`16` B): `version == 5`, `region_count`, `transport_box_count`, carimbo de tempo. Seguem os dois tipos de registro, intercalados, cada um com um marcador:

| Marcador | Registro | Conteúdo após o marcador |
|---:|---|---|
| `0` | `REGION` | `vertex_count` + vértices (`vertex_count × 12` B) |
| `1` | `TRANSBOX` | `instance_id`, `src_instance_id`, `level_limit`, `position`, `extents`, `target` (`48` B) |

O carregador lê de `REGION` apenas os vértices: não há campo de tipo de região no arquivo.

## 3. Unidade de registro

`PRECINCT`, `REGION` e `TRANSBOX` são entradas serializadas independentes, com classe própria no servidor, e contam como registros. Vértices ficam aninhados, na ordem serializada, e não são contados.

## 4. Fronteiras preservadas

- O toolkit aceita somente as versões observadas e exige contagens declaradas e `EOF` exato; o carregador original não exige `EOF`.
- Unidades, orientação e regras territoriais não são presumidas; `value` é `null` para valores não finitos e `raw_hex` é autoritativo.
- Relações entre as duas fontes e com outros arquivos permanecem `NOT_DECODED`.
- Caixas envolventes e o índice das caixas de transporte são calculados pelo servidor, não estão no arquivo e não são reproduzidos.
- A reconstrução `B` usa o IR convertido e apenas o carimbo de tempo do cabeçalho preservado.
- Os validadores de [precinct-catalog-0.1.json](schemas/precinct-catalog-0.1.json) e [region-catalog-0.1.json](schemas/region-catalog-0.1.json) interpretam o subconjunto de JSON Schema usado; são testes de conformidade contratual, não validação independente de schema.
