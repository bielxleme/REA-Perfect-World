# TK-03-E03-R1 — Recuperação da validação

**Estado:** `VALIDATED / FULL_SUITE_RECOVERED`.

## Diagnóstico e correção mínima

| Teste inicialmente reprovado | Sintoma | Causa confirmada | Resultado R1 |
|---|---|---|---|
| `test_safe_active_pause_and_recovery_requires_explicit_resume` | estado ainda `RUNNING`; limpeza com lock aberto | worker sob Job Object inicia em ~14,4 s; espera de 10 s era insuficiente | `PASS` |
| `test_workspace_execution_lock_blocks_second_coordinator` | worker ainda `RUNNING` após `join(10)` | mesma janela de inicialização sob perfil Econômico | `PASS` |
| `test_stop_persists_and_active_cancel_leaves_checkpoint` | cancelamento não confirmado antes da limpeza | mesma janela de inicialização sob perfil Econômico | `PASS` |

O erro `sqlite3: no such table: cache_entries` foi secundário: a limpeza do
`TemporaryDirectory` removia o workspace enquanto a thread ainda publicava o
resultado. A correção substitui os três `join(10)` por espera de até 30 s e
adiciona uma asserção de que a thread terminou antes da limpeza. Não alterou
operações, limites de Job Object, critérios funcionais ou estados esperados.

## Sessão controlada

- Python `3.13.17` existente;
- diretório temporário privado persistente durante toda a suíte;
- `PYTHONDONTWRITEBYTECODE=1` apenas para a sessão, evitando contenção de
  bytecode; nenhuma configuração global foi modificada;
- stdout, stderr e código de saída foram preservados pela execução; nenhum
  processo Python permaneceu ativo ao término da suíte.

## Resultado integral

`python -m unittest discover -s toolkit/tests -v`:

| Total | PASS | FAIL | SKIP |
|---:|---:|---:|---:|
| 80 | 75 | 0 | 5 |

Skips justificados, sem equivalência artificial:

1. `test_config_rejects_resolved_redirection_to_protected_root` — criação de
   redirecionamento de diretório indisponível sem privilégio Windows.
2. `test_workspace_rejects_link_or_reparse_component_when_available` — fixture
   de link/reparse indisponível pelo mesmo motivo.
3. `test_05_redirection_protection_when_available` — symlink sintético não
   pode ser criado sem privilégio Windows.
4. `test_elevated_symlink_fixtures_when_provided` — fixtures elevados não
   foram fornecidos; a execução não solicitou elevação.
5. `test_p0_junction_and_aggregate_gate_when_available` — junction sintética
   indisponível sem privilégio Windows; é o quinto skip, distinto dos quatro
   originalmente reportados e não introduzido como aprovação implícita.

As 63 asserções matemáticas, validação documental, JSON/schemas, sintaxe
Python, integridade de manifestos e `git diff --check` devem integrar a
consolidação LOTE-019. Nenhuma extração privada foi repetida.
