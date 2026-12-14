# TK-04 — Matriz dos critérios gerais de aceite

| Critério | Estado | Evidência sanitizada |
|---|---|---|
| TK-AC-01 contratos/schemas | `VALIDATED` | contrato 0.1 e schema de manifesto seletivo |
| TK-AC-02 testes | `VALIDATED` | quatro testes TK-04 sintéticos iniciais + quatro controles adicionais |
| TK-AC-03 determinismo | `VALIDATED` | dois pilotos privados com mesmo hash de manifesto e conversão |
| TK-AC-04 fontes preservadas | `VALIDATED` | fonte hash antes/depois; bytes apenas fora do Git |
| TK-AC-05 procedência/hash | `VALIDATED` | allow-list, hash fonte, hash de registro e manifestos |
| TK-AC-06 Batch Processor | `PARTIAL` | controles já demonstrados em TK-01; fonte privada não executada pelo worker |
| TK-AC-07 Resource Validator | `PARTIAL` | V01/V02/V05 aplicáveis aprovados; demais preservados |
| TK-AC-08 incremento | `PARTIAL` | piloto e expansão determinísticos; cache privado dedicado pendente |
| TK-AC-09 cancelamento/recuperação | `PARTIAL` | controles TK-01 sintéticos; interrupção de extração privada não exercitada |
| TK-AC-10 limites | `PARTIAL` | perfil Econômico declarado; medição específica do extrator pendente |
| TK-AC-11 desconhecidos | `VALIDATED` | registros fixos completos preservados opacamente no armazenamento privado |
| TK-AC-12 erros | `VALIDATED` | hash, versão, contagem, truncamento, intervalo e travessia rejeitados sinteticamente |
| TK-AC-13 documentação | `VALIDATED` | plano, contrato, matriz, manifesto e checkpoint sanitizados |
| TK-AC-14 sem IA generativa | `VALIDATED` | Python padrão; nenhuma dependência de IA no extrator |
| TK-AC-15 regressões | `VALIDATED` | TK-00 a TK-04 e documentação reexecutados |

## Adendo TK-03-E02

| Critério | Estado E02 | Evidência |
|---|---|---|
| estrutura, fonte, determinismo, desconhecidos e erros | `VALIDATED` | lista 0, piloto A/B e expansão privada; testes sintéticos de limites e rejeições |
| Batch/cache/recuperação/limites | `PARTIAL` | controles TK-01 sintéticos reutilizados; não houve propagação de fonte privada |
| semântica/fidelidade | `NOT_TESTED` | V04 e V06–V09 permanecem pendentes |
