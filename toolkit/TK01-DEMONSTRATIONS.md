# TK-01 — Demonstrações sintéticas controladas

| # | Demonstração obrigatória | Evidência automatizada | Resultado |
|---:|---|---|---|
| 1 | primeira execução | `test_persistence_and_atomic_first_run_then_cache_reuse` | `COMPLETED` |
| 2 | repetição e reutilização integral | mesmo teste | `CACHED` |
| 3 | alteração de fonte | `test_incremental_changes_and_transitive_invalidation` | reprocessamento seletivo |
| 4 | alteração de configuração | mesmo teste | reprocessamento seletivo |
| 5 | alteração de versão de módulo | mesmo teste | reprocessamento seletivo |
| 6 | dependência transitiva | mesmo teste | invalidação de dependente |
| 7 | corrupção de cache | `test_corrupt_cache_is_not_reused` | cache invalidado e reprocessado |
| 8 | dependência ausente | `test_missing_and_circular_dependencies_block_safely` | `BLOCKED` |
| 9 | dependência circular | mesmo teste | rejeitada em transação |
| 10 | falha isolada | `test_worker_failure_timeout_and_atomic_rejection` | `FAILED`, sem saída válida |
| 11 | cancelamento | `test_pause_cancel_stop_and_explicit_resume` | `CANCELLED` |
| 12 | pausa e retomada | `test_safe_active_pause_and_recovery_requires_explicit_resume` | checkpoint e retomada explícita |
| 13 | STOP e retomada explícita | `test_pause_cancel_stop_and_explicit_resume` | bloqueio seguido de continuação explícita |
| 14 | timeout reduzido | `test_worker_failure_timeout_and_atomic_rejection` | worker encerrado, resultado rejeitado |
| 15 | CPU efetiva | `test_native_cpu_and_memory_limits_on_synthetic_workers` | Job Object agregado validado |
| 16 | memória efetiva | mesmo teste | alocação sintética acima do limite falhou com segurança |
| 17 | concorrência | `test_concurrency_write_conflict_and_priority` | perfil e onda concorrente respeitados |
| 18 | conflito de escrita | mesmo teste | mesmo `write_key` serializado por prioridade |
| 19 | recuperação após interrupção | `test_safe_active_pause_and_recovery_requires_explicit_resume` | `RUNNING` → `PARTIAL`, sem reinício automático |
| 20 | determinismo independente | `test_output_protection_and_deterministic_results` e demonstração TK-00 | resultados canônicos equivalentes |

Todas usam diretórios temporários e fixtures sintéticas. A demonstração CLI `batch-demo` confirma primeira execução e cache; não acessa fontes proprietárias.

Revisão LOTE-013: `test_workspace_execution_lock_blocks_second_coordinator` comprova que uma segunda instância é bloqueada no mesmo workspace; `test_stop_persists_and_active_cancel_leaves_checkpoint` comprova STOP persistente e ausência de worker ativo ao final; `test_job_object_failure_blocks_affected_wave` comprova bloqueio seguro quando a aplicação do Job Object falha.
