# TK-03-E03 — Matriz de aceite: receitas e fabricação

**Estado:** `PARTIAL / PRIVATE_STRUCTURAL_RECIPE_EXTRACTION_AND_CONVERSION_VALIDATED`.

## Quinze critérios gerais

| Critério | Estado | Evidência sanitizada |
|---|---|---|
| TK-AC-01 contratos/schemas | `VALIDATED` | contrato de receita 0.1 e schema especializado |
| TK-AC-02 testes | `VALIDATED` | 80 testes: 75 aprovados, 0 falhas, 5 skips individualmente justificados |
| TK-AC-03 determinismo | `VALIDATED` | piloto A/B com hashes idênticos |
| TK-AC-04 fontes preservadas | `VALIDATED` | SHA-256 da fonte antes/depois; registros privados opacos |
| TK-AC-05 procedência/hash | `VALIDATED` | allow-list individual, descritor, hash e checkpoint privado |
| TK-AC-06 Batch Processor | `PARTIAL` | integração de controles apenas sintética; fonte privada não foi propagada |
| TK-AC-07 Resource Validator | `PARTIAL` | V01/V02 aplicáveis; V05 não é inferido de contagem |
| TK-AC-08 incremento | `PARTIAL` | expansão privada determinística; cache de fonte privada não promovido |
| TK-AC-09 cancelamento/recuperação | `PARTIAL` | controles TK-01 sintéticos existentes |
| TK-AC-10 limites | `PARTIAL` | perfil Econômico declarado; sem telemetria específica de limites |
| TK-AC-11 desconhecidos | `VALIDATED` | registro opaco, slots e valores zero preservados |
| TK-AC-12 erros | `VALIDATED` | hash, versão, contagem, limites, truncamento e entradas incompatíveis rejeitados |
| TK-AC-13 documentação | `VALIDATED` | relatório, checkpoint, schema e plano E04 sanitizados |
| TK-AC-14 sem IA generativa | `VALIDATED` | biblioteca padrão e execução determinística |
| TK-AC-15 regressões | `VALIDATED` | suíte TK-00–TK-04 recuperada em sessão controlada; controles ativos confirmam término antes da limpeza |

## Vinte e cinco demonstrações

| # | Demonstração | Estado |
|---:|---|---|
| 1 | identificação estrutural das listas | `PASS` |
| 2 | rejeição de fonte não autorizada | `PASS` sintético |
| 3 | rejeição de hash divergente | `PASS` sintético |
| 4 | rejeição de estrutura incompatível | `PASS` sintético |
| 5 | rejeição de registros truncados | `PASS` sintético |
| 6 | extração sintética seletiva | `PASS` |
| 7 | conversão sintética de receitas | `PASS` |
| 8 | preservação de IDs e índices | `PASS` |
| 9 | preservação de produtos | `PASS` |
| 10 | preservação de ingredientes | `PASS` |
| 11 | preservação de quantidades | `PASS` |
| 12 | preservação de requisitos diretos | `PASS` |
| 13 | preservação dos desconhecidos | `PASS` |
| 14 | referência resolvida | `PASS` sintético |
| 15 | referência não resolvida | `PASS` sintético |
| 16 | referência não decodificada | `PASS` sintético |
| 17 | referência ambígua ou inválida | `PASS` sintético |
| 18 | piloto privado | `PASS` |
| 19 | determinismo do piloto | `PASS` |
| 20 | expansão privada condicionada | `PASS` |
| 21 | resolução referencial privada | `NOT_DECODED` — namespace de origem não comprovado |
| 22 | preservação das IRs E01 | `PASS` — hashes antes/depois |
| 23 | integração sintética TK-01 | `PARTIAL` — fonte privada por rota direta |
| 24 | TK-02, cache, invalidação e recuperação | `PARTIAL` — controles sintéticos; ciclo ativo recuperado |
| 25 | regressão das categorias anteriores | `PASS` — 80 testes, sem falhas |

Os fixtures de symlink, junction/reparse e symlink elevado podem permanecer
`SKIPPED` quando a sessão Windows não possui o privilégio necessário. Eles não
são promovidos por equivalência.
