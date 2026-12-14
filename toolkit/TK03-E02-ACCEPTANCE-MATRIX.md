# TK-03-E02 — Matrizes de aceite

## Quinze critérios gerais

| Critério | Estado | Evidência |
|---|---|---|
| TK-AC-01 contratos/schemas | `VALIDATED` | contrato E02 e schema especializado 0.1 |
| TK-AC-02 testes | `VALIDATED` | 77 testes, 73 aprovados, 0 falhas, 4 skips justificados |
| TK-AC-03 determinismo | `VALIDATED` | piloto A/B com hashes iguais |
| TK-AC-04 fontes preservadas | `VALIDATED` | hash antes/depois e registros privados opacos |
| TK-AC-05 procedência/hash | `VALIDATED` | allow-list, descritor, hash e checkpoint |
| TK-AC-06 Batch Processor | `PARTIAL` | demonstrado sinteticamente; fonte privada não foi propagada |
| TK-AC-07 Resource Validator | `PARTIAL` | V01/V02/V05 aplicáveis; demais estados preservados |
| TK-AC-08 incremento | `PARTIAL` | expansão determinística; cache privado não promovido ao Batch |
| TK-AC-09 cancelamento/recuperação | `PARTIAL` | controles TK-01 sintéticos existentes |
| TK-AC-10 limites | `PARTIAL` | perfil Econômico; sem telemetria específica do extrator |
| TK-AC-11 desconhecidos | `VALIDATED` | registro opaco e três palavras preservados |
| TK-AC-12 erros | `VALIDATED` | hash, limite, versão, contagem e estrutura sintéticos rejeitados |
| TK-AC-13 documentação | `VALIDATED` | relatório, checkpoint, backlog e plano E03 |
| TK-AC-14 sem IA generativa | `VALIDATED` | biblioteca padrão e execução determinística |
| TK-AC-15 regressões | `VALIDATED` | suites TK-00–TK-04 e fórmulas |

## Vinte e cinco demonstrações

| # | Estado | # | Estado | # | Estado |
|---:|---|---:|---|---:|---|
| 1 | `PASS` | 10 | `PASS` | 19 | `PASS` |
| 2 | `PASS` | 11 | `PASS` | 20 | `NOT_DECODED` |
| 3 | `PASS` | 12 | `PASS` | 21 | `PASS` |
| 4 | `PASS` | 13 | `PASS` | 22 | `PARTIAL` |
| 5 | `PASS` | 14 | `PASS` | 23 | `PARTIAL` |
| 6 | `PASS` | 15 | `PASS` | 24 | `PARTIAL` |
| 7 | `PASS` | 16 | `PASS` | 25 | `PASS` |
| 8 | `PASS` | 17 | `PASS` |  |  |
| 9 | `PASS` | 18 | `PASS` |  |  |

Os quatro skips são os fixtures de redirecionamento, link/reparse, symlink e
symlink elevado indisponíveis nesta sessão Windows; não são aprovados por
equivalência.
