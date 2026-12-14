# TK-02 — Matriz dos critérios gerais de aceite

| Critério | Estado | Evidência |
|---|---|---|
| TK-AC-01 contratos/schemas | `VALIDATED` | contratos 0.1, schema e políticas versionadas |
| TK-AC-02 testes | `VALIDATED` | suíte TK-00–02 sintética executada |
| TK-AC-03 determinismo | `VALIDATED` | JSON canônico, chave de validação e referência imutável |
| TK-AC-04 fontes preservadas | `VALIDATED` | `source_scope=synthetic` obrigatório |
| TK-AC-05 procedência/hash | `VALIDATED` | hash/tamanho V01, política, versão e evidência no relatório |
| TK-AC-06 Batch Processor | `VALIDATED` | operação `resource_validate` no worker existente |
| TK-AC-07 Resource Validator | `VALIDATED` | V01–V05/V10 sintéticos e V06–V09 extensíveis |
| TK-AC-08 incremento | `VALIDATED` | chave inclui fonte, política, versões e referência |
| TK-AC-09 cancelamento/recuperação | `VALIDATED` | herda checkpoint/controle/recuperação do TK-01 |
| TK-AC-10 limites | `VALIDATED` | herda Job Object e perfil Econômico do TK-01 |
| TK-AC-11 desconhecidos | `VALIDATED` | fixture preserva conteúdo opaco sem normalização |
| TK-AC-12 erros | `VALIDATED` | corrupção, estrutura, referência, semântica, matemática e regressão |
| TK-AC-13 documentação | `VALIDATED` | implementação, demonstrações, matriz e tutorial humano |
| TK-AC-14 sem IA generativa | `VALIDATED` | Python padrão, sem provedor ou executor IA |
| TK-AC-15 regressões | `VALIDATED` | V10 sintético e suíte anterior reexecutada |

`VALIDATED` neste documento significa validação de infraestrutura com fixtures autorizadas. Não equivale a fidelidade ao PW original.
