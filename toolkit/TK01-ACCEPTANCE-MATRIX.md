# TK-01 — Matriz dos critérios gerais de aceite

| Critério | Estado | Evidência |
|---|---|---|
| TK-AC-01 contratos/schemas | `VALIDATED` | `BatchTask` integra contrato/schema 0.x de TK-00 |
| TK-AC-02 testes | `VALIDATED` | 24 testes: 22 aprovados; 2 skips documentados |
| TK-AC-03 determinismo | `VALIDATED` | resultados canônicos e demo repetida |
| TK-AC-04 fontes preservadas | `VALIDATED` | apenas workspace temporário e fixtures |
| TK-AC-05 procedência/hash | `VALIDATED` | chaves, hashes, cache e corrupção verificada |
| TK-AC-06 Batch Processor | `VALIDATED` | fila, scheduler, workers e cache persistentes |
| TK-AC-07 Resource Validator | `NOT_APPLICABLE` | reservado a TK-02 |
| TK-AC-08 incremento | `VALIDATED` | cache/invalidação direta e transitiva |
| TK-AC-09 cancelamento/recuperação | `VALIDATED` | pausa, cancelamento, STOP, checkpoint e recuperação |
| TK-AC-10 limites | `VALIDATED` | Windows Job Object agregado, CPU/memória/concorrência/timeout sintéticos e lock por workspace |
| TK-AC-11 desconhecidos | `VALIDATED` | envelope IR de TK-00 preservado; Batch não transforma dados |
| TK-AC-12 erros | `VALIDATED` | falha, timeout, corrupção e erros CLI sanitizados |
| TK-AC-13 documentação | `VALIDATED` | registros técnicos e tutorial humano validado |
| TK-AC-14 sem IA generativa | `VALIDATED` | biblioteca padrão, sem provedor ou executor de IA |
| TK-AC-15 regressões | `VALIDATED` | suíte TK-00 reexecutada junto de TK-01 |

Links/reparse points reais continuam `UNVERIFIED` onde a sessão não permite criar a fixture; o código recusa conservadoramente links observados.
