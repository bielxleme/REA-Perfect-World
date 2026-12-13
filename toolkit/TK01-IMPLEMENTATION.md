# TK-01 — Batch Processor

**Estado:** `VALIDATED` para fixtures sintéticas e processamento privado local. Não autoriza TK-02–TK-13, fontes originais, Docker, VM, PW Reference, GATE-001 ou REA.

## Arquitetura implementada

- `toolkit.batch.processor`: `BatchTask`, fila persistente, resolução de dependências, cache, checkpoints, scheduler, workers e controles operacionais.
- SQLite privado em `cache/batch-processor.sqlite3`, com WAL, transações, estados, dependências, histórico, índices de cache e metadados de checkpoint.
- Arquivos privados nas áreas de workspace para resultados, IRs futuros, controles, temporários e logs; publicação JSON por escrita temporária, `fsync` e `os.replace`.
- Cache determinístico por hashes de fonte/configuração, módulo, contrato, schema, operação, payload e hashes das dependências diretas.
- Job Object do Windows compartilhado por onda de workers. CPU, memória e máximo de processos são limites agregados do job; workers só iniciam após configuração e atribuição bem-sucedidas. Falha de enforcement bloqueia a execução afetada.
- Um lock atômico por workspace impede ondas simultâneas de coordenadores distintos. Lock residual não é removido automaticamente: a remoção exige comando explícito e é recusada enquanto houver tarefa `RUNNING`.

## Recuperação e controles

- Reabertura converte tarefas `RUNNING` interrompidas em `PARTIAL`; não ocorre retomada automática.
- `resume` é explícito; STOP bloqueia novas ondas e exige continuação explícita.
- Pausa/cancelamento ativos usam um arquivo de controle privado e são observados em pontos seguros do worker sintético.
- Saídas incompletas, worker com falha, timeout e cache corrompido não são aceitos como cache válido.

## Semântica de recursos

| Perfil | CPU agregada | Memória agregada | Máximo de workers | Timeout por tarefa |
|---|---:|---:|---:|---:|
| Econômico | 25% | 512 MB | 1 | 15 min |
| Equilibrado | 50% | 2 GB | 2 | 30 min |
| Intensivo | 80% | 4 GB | 4 | 60 min |

No Windows, CPU é a taxa agregada do Job Object, relativa à capacidade do host. Uma única tarefa pode usar um núcleo inteiro quando isso ainda respeita o orçamento agregado; a validação usa múltiplos workers para medir o conjunto. Os limites de teste reduzem duração e memória somente em fixtures sintéticas.

## Limitações preservadas

- A defesa contra links e reparse points é implementada antes e depois da escrita atômica. A criação de fixtures reais de symlink continua `UNVERIFIED` nesta sessão por ausência de privilégio Windows.
- O agendador processa módulos sintéticos. Conversores, formatos do Perfect World, Resource Validator, painel web, API e MCP permanecem fora de escopo.
- Controle de CPU/memória depende de Windows Job Objects; em plataforma ou ambiente onde não estejam disponíveis, a onda é `BLOCKED`, não executada sem proteção.

Consulte [as demonstrações](TK01-DEMONSTRATIONS.md), a [matriz de aceite](TK01-ACCEPTANCE-MATRIX.md) e o [checkpoint](../history/TK-01-LOCAL-CHECKPOINT.md).
