# TK-01 — Batch Processor

**Estado:** `VALIDATED` para fixtures sintéticas e processamento privado local. Não autoriza TK-02–TK-13, fontes originais, Docker, VM, PW Reference, GATE-001 ou REA.

## Arquitetura implementada

- `toolkit.batch.processor`: `BatchTask`, fila persistente, resolução de dependências, cache, checkpoints, scheduler, workers e controles operacionais.
- SQLite privado em `cache/batch-processor.sqlite3`, com WAL, transações, estados, dependências, histórico, índices de cache e metadados de checkpoint.
- Arquivos privados nas áreas de workspace para resultados, IRs futuros, controles, temporários e logs; publicação JSON por escrita temporária, `fsync` e `os.replace`.
- Cache determinístico por hashes de fonte/configuração, módulo, contrato, schema, operação, payload e hashes das dependências diretas.
- Job Object do Windows compartilhado por onda de workers. CPU, memória e máximo de processos são limites agregados do job; workers só iniciam após configuração e atribuição bem-sucedidas. Falha de enforcement bloqueia a execução afetada.
- Um lock atômico por workspace impede ondas simultâneas de coordenadores distintos. Lock residual não é removido automaticamente: a remoção exige comando explícito e é recusada enquanto um coordenador estiver ativo.
- Um segundo arquivo de guarda em `checkpoints/` mantém um lock do sistema operacional enquanto o coordenador roda; o sistema o libera se o processo morrer. Ele distingue interrupção real de coordenador ativo.
- O Job Object encerra os workers quando o coordenador termina, e o worker só começa a trabalhar depois de receber o sinal de partida, já dentro do job.
- Contenção antes do trabalho (LOTE-034-R3): os limites do job são relidos e conferidos; o worker nasce dentro do job da onda (`PROC_THREAD_ATTRIBUTE_JOB_LIST`), tem a pertinência verificada e só recebe a partida depois de informar um PID que também esteja no job. Qualquer falha nessa sequência deixa a tarefa `BLOCKED` e encerra o processo.
- O worker usa sempre o interpretador base, nunca o redirecionador de venv: com o Python da Microsoft Store, o interpretador filho do redirecionador ficava fora do job. O toolkit não tem dependências de terceiros.
- Antes de cada onda, o coordenador comprova que está em um job próprio com o teto do perfil; sem comprovação, a onda é `BLOCKED`. O job da onda é filho dele e não tem taxa de CPU própria: no perfil Econômico, coordenador e worker somados ficam em 25% de CPU e 512 MiB. O limite permanece no processo coordenador enquanto ele viver. Os subprocessos dele saem desse job (*breakaway* silencioso): os alheios ao toolkit não são limitados nem encerrados. O job-âncora do R2 foi removido.
- Encerramento: o retorno de `TerminateJobObject` é verificado e o fim dos processos é comprovado, com alternativa processo a processo. Sem comprovação, o job é fechado, a tarefa falha e a instância do coordenador não abre novas ondas.
- Monitoramento de RAM: se a consulta falhar, a onda não começa; se falhar durante a onda, os workers são encerrados e os resultados rejeitados.
- **Não há autorização para processamento real com o TK-01.**
- A identidade do cache inclui as versões do processador e, nas operações de conversão e validação, dos componentes envolvidos. Entradas antigas são preservadas, mas não reaproveitadas.

## Recuperação e controles

- Abrir o processador ou consultar o status não altera tarefas de um coordenador ativo. Só tarefas `RUNNING` sem coordenador vivo passam a `PARTIAL`; não ocorre retomada automática.
- `resume` é explícito; STOP bloqueia novas ondas e exige continuação explícita.
- Uma tarefa `FAILED` pode ser recuperada por `resume` com o identificador da tarefa (`batch-resume --id`): volta a `PENDING`, sem saída herdada e sem nova tentativa automática. Dependentes que ficaram `BLOCKED` exigem o próprio `resume`.
- Pausa, cancelamento e STOP funcionam a partir de outro processo por arquivo de controle privado. São cooperativos: só são observados nos pontos seguros dos workers sintéticos `sleep`, `busy_cpu` e `allocate_memory`. Nas demais operações, o próximo limite seguro é o fim da própria operação: pausa resulta em `COMPLETED` e STOP impede a onda seguinte.
- Cancelamento aceito durante a execução vale para qualquer operação: a tarefa fica `CANCELLED`, sem cache nem saída, mesmo que o worker falhe ou o coordenador seja interrompido. Depois de confirmado o resultado, o cancelamento é rejeitado. Um pedido mais fraco não substitui um mais forte (cancelar, STOP, pausar).
- Migração: encerre os coordenadores antigos antes de atualizar. No Windows, um lock antigo ainda aberto impede a recuperação e o `batch-unlock`; um lock residual fechado segue o fluxo normal. O esquema SQLite não muda.
- Diagnósticos ficam no workspace privado; as mensagens de erro da CLI também são sanitizadas.
- A causa de uma falha fica em `tasks.error` e no histórico, com código de saída, mensagem final e quadros mais internos, após remoção por padrões de caminhos, nome de usuário, e-mail e segredos evidentes.
- Saídas incompletas, ilegíveis ou com hash divergente, worker com falha, timeout e cache corrompido não são aceitos como cache válido.
- Não misture versões do toolkit no mesmo workspace: a proteção contra coordenadores anteriores ao LOTE-030 é parcial e só existe no Windows.

## Semântica de recursos

| Perfil | CPU agregada | Memória agregada | Máximo de workers | Timeout por tarefa |
|---|---:|---:|---:|---:|
| Econômico | 25% | 512 MB | 1 | 15 min |
| Equilibrado | 50% | 2 GB | 2 | 30 min |
| Intensivo | 80% | 4 GB | 4 | 60 min |

O perfil Econômico exige ainda 2.048 MiB de RAM livre para iniciar uma onda e 1.024 MiB para mantê-la, com teto de 8 processos (um por worker na onda). Os testes do coordenador dependem desse piso de partida no host. Definição formal em [EXECUTION-VALIDATION](../governance/toolkit/EXECUTION-VALIDATION.md).

No Windows, CPU é a taxa agregada do Job Object, relativa à capacidade do host. Uma única tarefa pode usar um núcleo inteiro quando isso ainda respeita o orçamento agregado; a validação usa múltiplos workers para medir o conjunto. Os limites de teste reduzem duração e memória somente em fixtures sintéticas.

## Limitações preservadas

- A defesa contra links e reparse points é implementada antes e depois da escrita atômica. A criação de fixtures reais de symlink continua `UNVERIFIED` nesta sessão por ausência de privilégio Windows.
- O agendador processa módulos sintéticos. Conversores, formatos do Perfect World, Resource Validator, painel web, API e MCP permanecem fora de escopo.
- Controle de CPU/memória depende de Windows Job Objects; em plataforma ou ambiente onde não estejam disponíveis, a onda é `BLOCKED`, não executada sem proteção.

Consulte [as demonstrações](TK01-DEMONSTRATIONS.md), a [matriz de aceite](TK01-ACCEPTANCE-MATRIX.md) e o [checkpoint](../history/TK-01-LOCAL-CHECKPOINT.md).
