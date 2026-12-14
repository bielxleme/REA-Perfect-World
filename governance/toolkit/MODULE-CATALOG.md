# Catálogo planejado dos 14 módulos

| ID | Módulo | Maturidade inicial | Reaproveitamento LAB-007 | Dependência inicial |
|---|---|---|---|---|
| TK-01 | Batch Processor | `PLANNED` | runner/caches/checkpoints investigativos | TK-00 |
| TK-02 | Resource Validator | `PLANNED` | hashes, manifestos e verificadores | TK-00 |
| TK-03 | Data Converter | `PLANNED` | IRs elements/tasks/gshop/npcgen/aipolicy | contratos mínimos; pode iniciar com IR existente |
| TK-04 | Archive Extractor | `PLANNED` | extratores/allowlists estáticos | TK-00; fontes autorizadas |
| TK-05 | Formula Registry | `PLANNED` | catálogo de 111 fórmulas e oráculos | TK-00; preservar 9 expressões experimentais |
| TK-06A | Model Converter | `PLANNED` | catálogos de modelos | TK-00 e dados de formato |
| TK-06B | Skeleton Converter | `PLANNED` | inventários de esqueletos | dados de formato |
| TK-06C | Animation Converter | `PLANNED` | catálogos de animação | dados de formato |
| TK-06D | Texture Converter | `PLANNED` | texturas/materiais | codec validado |
| TK-07A | Terrain Converter | `PLANNED` | setores/tiles/terreno | transformação espacial limitada |
| TK-07B | Collision Converter | `BLOCKED` | catálogos de colisão | interpretação de hulls/regras físicas |
| TK-08 | Effect Converter | `PLANNED` | GFX e vínculos | formatos/sincronização incompletos |
| TK-09 | Quest Converter | `PLANNED` | IR tasks | autoridade de servidor parcial |
| TK-10 | Audio Converter | `PLANNED` | inventário de áudio | codecs/reprodução espacial pendentes |

Os módulos TK-11 a TK-13 são etapas de integração, validação e região piloto, não conversores adicionais. Maturidade: `0 PLANNED`, `1 EXPERIMENTAL`, `2 FUNCTIONAL`, `3 INTEGRATED`, `4 VALIDATED`, `5 STABLE`. Nenhum módulo sai de `PLANNED` por este lote.

## Adendo LOTE-017

TK-03 e TK-04 possuem implementação parcial local para o escopo estritamente
autorizado de equipamentos: TK-03 converteu IR privada e TK-04 extraiu apenas
as listas 3/6/9 da variante comprovada de `elements.data`. Os estados da
tabela acima registram o planejamento original e não devem ser lidos como
negação desse adendo nem como maturidade de fidelidade ao PW.
