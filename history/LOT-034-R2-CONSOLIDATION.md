# LOTE-034-R2 — Contenção do TK-01, versões e verificação do R1

**Classificação:** `IMPLEMENTED / VERIFIED_WITH_CAVEATS` (somente dados sintéticos)
**Versão documental:** `v0.1.46-lot034-r2` (base: `v0.1.45-lot034-r1`, `0881e37d58a5894fb8345553befb06fabb637ac2`)
**Fonte:** SRC-038. **Antecedente:** [LOTE-034-R1](LOT-034-R1-CONSOLIDATION.md). Somente dados sintéticos.

## 1. Autorização (17/12/2026, `APPROVED`)

O proprietário autorizou sete pendências (R2-01 a R2-07), preservando o commit e a tag do R1, sem instalar dependências, sem acessar dados privados originais do PW, sem extrações ou P6 e sem promover `V01..V10`.

## 2. R2-01 — Contenção dos workers do TK-01

**Causa do defeito:** o coordenador criava o worker e só depois o atribuía ao job; sob venv, o redirecionador já havia iniciado o interpretador real fora dele.

**Correção:** limites relidos e conferidos; worker criado suspenso, atribuído, com pertinência verificada, retomado e liberado só após informar um PID que esteja no job; falha em qualquer passo resulta em `BLOCKED`.

A verificação encontrou dois defeitos na primeira versão desta correção, ambos corrigidos:

1. Um teste existente mostrou que a queda do coordenador entre a criação e a atribuição deixava um worker suspenso órfão. O coordenador agora entra antes em um job próprio, sem limites, que morre com ele.
2. Com o Python da Microsoft Store, o filho do redirecionador ficava fora do job mesmo quando o redirecionador era atribuído suspenso. O worker passou a usar sempre o interpretador base; o toolkit não tem dependências de terceiros.

## 3. R2-02 — Versões, cache e hashes

| Componente | Antes | Depois |
|---|---|---|
| Batch Processor (primeira declaração) | — | `0.2.0` |
| Toolkit e `pyproject.toml` | `0.0.0` | `0.1.0` |
| Conversor de dados | `0.11.0` | `0.12.0` |
| Resource Validator | `0.1.0` | `0.2.0` |
| `aipolicy`, `domains`, `extradrops`, `paths`, `tasks`, `territories` | `0.1.0` | `0.2.0` |
| `elements` | `0.4.0` | `0.5.0` |
| `npcgen` | `0.2.0` | `0.3.0` |

`gshop` segue `0.1.0` (nenhuma função alterada). Contratos e schemas seguem `0.1`.

- **Cache:** a identidade não incluía versões, portanto um resultado de conversor anterior podia ser reaproveitado. Agora inclui; entradas antigas são preservadas e não são mais reaproveitadas.
- **Compatibilidade:** nenhum código compara a versão armazenada com a atual; artefatos históricos continuam legíveis e não foram reescritos.
- **Hashes:** com as versões revertidas só em memória, as 31 conversões e as saídas de todos os produtores reproduzem os hashes do R1. As diferenças nas versões novas vêm das versões e dos hashes derivados delas, inclusive 4 `source_hash` cujo `manifest_hash` registra a versão de `elements` (4 de 4 reproduzidos ao reverter essa constante).

## 4. R2-03 — `explain_diff.py` e GateGuard

- **Fatos:** no R1, o script privado `explain_diff.py` foi criado por redirecionamento de shell (`heredoc`) e executado no mesmo comando. A verificação de fatos do GateGuard atua nas ferramentas de edição de arquivo e trata o corpo de um `heredoc` como dado, portanto não avaliou essa criação. `probe_membership.py` foi criado da mesma forma, antes da primeira recusa do R1.
- **Não se encontrou:** tentativa de edição recusada e depois desviada pelo shell; os demais arquivos do R1 passaram pela verificação.
- **Impacto:** dois scripts privados de diagnóstico sem a declaração prévia de fatos; nenhum arquivo do repositório e nenhum comando destrutivo. `explain_diff.py` desligava o bloqueio D01 apenas na memória do próprio processo, para atribuir os hashes, como o R1 já registrava.
- **Configuração:** a verificação rotineira de comandos de shell já estava desativada por configuração anterior do usuário. Nada foi alterado.
- **Conduta no R2:** arquivos do repositório e scripts novos criados somente pelas ferramentas de edição, respondendo às recusas do GateGuard; nenhuma proteção desativada ou contornada.

## 5. R2-04 — Validadores anteriores e implementação central

Os validadores anteriores à centralização (`961bc18`) foram executados a partir do Git, em memória, contra os atuais.

| Resultado em 37.782 mutações | Casos |
|---|---:|
| Mesmo veredito | 34.390 |
| Atual rejeita o que o anterior aceitava (endurecimento) | 3.032 |
| Atual aceita o que o anterior rejeitava | 360 |

Os 360 relaxamentos são todos `1.0` onde o schema pede inteiro (decisão D03 = C). Os 49 testes anteriores usados como corpus passam. Nenhum schema mudou. Testes novos fixam as restrições legítimas dos validadores removidos e a exigência de inteiro real nos registros binários.

## 6. R2-05 — Checkpoints

- R1: 81/81 hashes conferem, incluindo dependências externas e o interpretador; nenhum arquivo da pasta fora do checkpoint.
- LOTE-034: 14/14 conferem.
- Dependências: 5/5 wheels conforme o lock e 0 arquivos divergentes do `RECORD`.
- As tags `v0.1.44-lot034` e `v0.1.45-lot034-r1` apontam para os commits registrados.
- Nenhuma evidência histórica foi sobrescrita. Os defeitos de procedência encontrados estão na [errata do R1](LOT-034-R1-CONSOLIDATION.md).

## 7. R2-06 — Perfil Econômico

Formalizado em [EXECUTION-VALIDATION](../governance/toolkit/EXECUTION-VALIDATION.md): CPU 25%, 512 MiB no job, 900 s, uma tarefa, teto de 8 processos, pisos de 2.048 MiB para iniciar e 1.024 MiB para continuar.

## 8. R2-07 — Contagens, conformidade e limitações

**Contagens:** o replay reexecuta 1.812 casos do LOTE-034 (1.809 e 3 complementares); o conjunto novo do R1 tem 1.848 casos (147 documentos, 1.237 negativos, 204 não JSON, 8 `oneOf` com dois ramos, 22 com zero ramos e 230 sondas). São conjuntos distintos.

**Conformidade sintética (revalidação repetida no R2):** `results.json` e `verify.json` idênticos byte a byte aos do R1; 0 divergências sem explicação. Não é conformidade JSON Schema integral nem fidelidade ao PW.

**Divergências justificadas:** em cada conjunto, 52 casos em que o REA rejeita e a biblioteca aceita: 44 de quebra de linha final (D05) e 8 de valor não finito (D06).

**Limitações remanescentes:**

- o conversor aceita booleano em alguns testes de inteiro e `10.0` na igualdade de `layout_version` (anterior ao R1);
- leituras internas do coordenador continuam permissivas;
- saídas privadas reais não foram reverificadas;
- a equivalência cobre apenas as palavras-chave usadas pelos schemas;
- Equilibrado e Intensivo não têm piso de RAM;
- processos criados pelo programa do coordenador após a primeira onda terminam com ele;
- o perfil Econômico agora bloqueia ondas com menos de 2.048 MiB livres, e os testes do coordenador dependem disso durante toda a execução.

## 9. Testes e recursos

| Execução final | Resultado |
|---|---|
| Suíte completa, interpretador base | 203 testes, 0 falhas, 4 ignorados (antes: 185) |
| Suíte completa, identidade venv, processo de testes contido | 203 testes, 0 falhas, 4 ignorados |
| Validador documental e matemático | aprovados |

Execuções anteriores, preservadas nos logs privados:

- suíte com RAM mínima de 1.989 MiB: 1 falha; com 1.797 MiB: 16 falhas e 1 erro. A segunda foi iniciada sem RAM suficiente e registrou `BLOCKED` pelo piso de partida; a falha única da primeira é compatível com o mesmo piso, sem o motivo capturado. O teste correspondente passou a exibi-lo;
- uma terceira tentativa não começou, por falta de memória no host;
- uma execução com o redirecionador de venv passou (203 testes), mas o interpretador real saiu do job do runner privado, sem os limites de CPU e memória. Não conta como verificação de recursos; os workers seguiram nos jobs do próprio toolkit. Ela foi substituída pela execução contida, que usa o interpretador base com a identidade do venv.

**Ressalva da execução venv:** coordenadores que os testes iniciam como subprocesso pelo redirecionador ficam fora do job do runner privado; seus workers ficam contidos pelo toolkit.

Recursos: CPU 25%, job de 512 MiB, 900 s, uma execução por vez, teto de 8 processos; pico de memória do job de 169 MiB nas execuções finais.

## 10. Evidências privadas (SHA-256, não publicadas)

```text
215040e81e8cdc24b682be14b83a861c84ea05760d459294df38eb45cce8015d guard_r2.py
83ee518b6abd22385fa55250c0d8a0cd51e7e7136ba75adc9e119d4c0e2ae8fe r2_checks.py
a3fd2129f91b0c6a52313f6f51fa70a3cc44a144c523a2a04bc6f638ab4a9f20 checkpoints.json
ffcae85618a89022970626e5bf3326bda5b732dce2d149401a4d788630a4f00b validators.json
3115fd323e261f687a0d5ee2607bb6eb4a7d93b3b1f53f4b630fe27ee1c91207 after.json
57de479db068a0bd0e1583f6788289f510783415871be7c234395e8919347d29 run-a/results.json
90491967c389d14850fe6549c9b76ca06c5d6d5532761b4eea64ccde8057d0d1 run-a/cases.jsonl
72526269a0e3ec2997be857150e775825ebe0ec5f84fb197264e1aa1e104bacf run-a/verify.json
```

## 11. O que não muda

Schemas, inventário (`60.354`), fórmulas (`111`) e `V01..V10`. Nenhuma etapa é promovida; o TK-03 segue `PARTIAL`.

## Nota anexada pelo LOTE-034-R3 (17/12/2026)

O texto acima é preservado. A criação suspensa e o job-âncora da seção 2 foram substituídos no [LOTE-034-R3](LOT-034-R3-CONSOLIDATION.md), que também corrige o monitoramento de RAM e a verificação do encerramento, e contém o coordenador.
