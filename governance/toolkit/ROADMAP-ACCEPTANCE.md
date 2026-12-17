# Roadmap TK-00 a TK-13, aceite e maturidade

| Etapa | Objetivo | Pré-requisito | Estado |
|---|---|---|---|
| TK-00 | Fundação: contratos mínimos, schemas, configuração, fixtures e política | autorização específica de implementação | `VALIDATED / FOUNDATION_COMPLETE` |
| TK-01 | Batch Processor | TK-00 | `VALIDATED / SYNTHETIC_ONLY` |
| TK-02 | Resource Validator | TK-00, TK-01 | `VALIDATED / SYNTHETIC_ONLY`; V06–V09 são somente contratos extensíveis |
| TK-03 | Data Converter | TK-00; IRs existentes | `PLANNED` |
| TK-04 | Archive Extractor | TK-00; fontes autorizadas | `PLANNED` |
| TK-05 | Formula Registry | TK-00 | `PLANNED` |
| TK-06 | Model/Skeleton/Animation/Texture | contratos e formatos | `PLANNED` |
| TK-07 | Terrain/Collision | TK-06 quando aplicável; colisão bloqueada | `PLANNED / PARTIAL` |
| TK-08 | Effect Converter | contratos e formatos | `PLANNED` |
| TK-09 | Quest Converter | dados e autoridade suficiente | `PLANNED` |
| TK-10 | Audio Converter | contratos e formatos | `PLANNED` |
| TK-11 | Integração operacional | TK-01 a TK-10 conforme disponibilidade | `PLANNED` |
| TK-12 | Validação integrada | módulos funcionais | `PLANNED` |
| TK-13 | Preparação da região piloto | validação integrada e fontes permitidas | `PLANNED` |

Critérios gerais de aceite preservados: `TK-AC-01` contratos/schemas versionados; `02` testes aprovados; `03` determinismo aplicável; `04` fontes preservadas; `05` procedência/hash; `06` Batch Processor; `07` Resource Validator; `08` incremento; `09` cancelamento/recuperação; `10` limites; `11` desconhecidos preservados; `12` erros adequados; `13` documentação técnica/operacional; `14` independência de IA generativa; `15` ausência de regressões aplicáveis.

Maturidade é avaliada por escopo e formato, não prova fidelidade ao Perfect World original. Lacunas do LAB-007 só devem ser investigadas quando necessidade demonstrada por um conversor justificar o custo.

## Adendo LOTE-017

TK-03 está `PARTIAL / PRIVATE_EQUIPMENT_CONVERTED` e TK-04 está
`PARTIAL / SELECTIVE_ELEMENTS_VALIDATED`, sem alteração da sequência TK-05 a
TK-13. PCK, outras fontes, V04, V06–V09 e o toolkit integrado permanecem
pendentes.

## Adendo LOTE-032

TK-03 está `PARTIAL`: E01–E12 têm extração e conversão estrutural; P6 e fontes restantes estão abertos. TK-05 a TK-13 não mudam. Encerramento: [critérios](TK-03-CLOSURE-CRITERIA.md) (`APPROVED` no LOTE-032-R1), preservando `TK-AC-01..15` e `V01..V10`. Planejamento: [próximos lotes](TK-03-NEXT-LOTS.md).

## Adendo LOTE-035

TK-05 a TK-12 completos estão adiados ([D35-06](../../decisions/LOT-035-DECISIONS.md)): só são desenvolvidos os módulos exigidos pelo caminho crítico do [roadmap do jogo](../roadmap/ROADMAP-AND-GATES.md). Os estados da tabela acima não mudam. Essenciais do `TK-AC` definidos na D35-04, com as definições acima preservadas.
