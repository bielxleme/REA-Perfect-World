# TK-03 — Matriz dos critérios gerais de aceite

| Critério | Estado | Evidência |
|---|---|---|
| TK-AC-01 contratos/schemas | `VALIDATED` | contratos de fonte/conversor e schema 0.1 |
| TK-AC-02 testes | `VALIDATED` | suíte TK-00–03 sintética |
| TK-AC-03 determinismo | `VALIDATED` | ordenação canônica e duas conversões sintéticas equivalentes |
| TK-AC-04 fontes preservadas | `PARTIAL` | P0 sintético; IR privada bloqueada |
| TK-AC-05 procedência/hash | `VALIDATED` | allow-list exata, descritor, hashes e proveniência |
| TK-AC-06 Batch Processor | `VALIDATED` | operação `data_convert` no worker existente |
| TK-AC-07 Resource Validator | `VALIDATED` | relatório V01–V05/V10 conforme aplicável |
| TK-AC-08 incremento | `VALIDATED` | chave TK-01 inclui hashes/configuração/payload |
| TK-AC-09 cancelamento/recuperação | `VALIDATED` | controles TK-01 exercitados em conversão sintética |
| TK-AC-10 limites | `PARTIAL` | perfil Econômico e trava agregada; broker global não implementado |
| TK-AC-11 desconhecidos | `VALIDATED` | conteúdo opaco preservado em IR sintética |
| TK-AC-12 erros | `VALIDATED` | fonte, hash, formato, categoria e IDs inválidos rejeitados |
| TK-AC-13 documentação | `VALIDATED` | técnica, checkpoint e tutorial humano |
| TK-AC-14 sem IA generativa | `VALIDATED` | biblioteca padrão somente |
| TK-AC-15 regressões | `VALIDATED` | suítes anteriores reexecutadas |

## Adendo LOTE-017

`TK-AC-04` e `TK-AC-11` receberam evidência complementar privada para as três
categorias autorizadas pelo TK-04-R1: fonte inalterada, registros completos
opacos e referências verificáveis por hash. O resultado histórico da matriz
permanece preservado; a evidência não encerra V04 nem V06–V09.

## Adendo TK-03-E02

| Critério | Estado E02 | Evidência sanitizada |
|---|---|---|
| TK-AC-01–03 | `VALIDATED` | schema de addon, 77 testes totais e piloto A/B determinístico |
| TK-AC-04–05 | `VALIDATED` | lista 0 allow-list, hash de fonte, hashes de registros e checkpoint privado |
| TK-AC-06 / 08–10 | `PARTIAL` | controles TK-01 permanecem sintéticos; fonte privada usou rota direta controlada |
| TK-AC-07 | `PARTIAL` | V01/V02/V05 aprovados; demais níveis preservados conforme aplicabilidade |
| TK-AC-11–12 | `VALIDATED` | três palavras e bytes opacos preservados; rejeições sintéticas exercitadas |
| TK-AC-13–15 | `VALIDATED` | relatório, checkpoint, plano E03 e regressões TK-00–04 |

O adendo não muda os resultados históricos e não converte `NOT_DECODED` em
referência inválida ou efeito comprovado.
