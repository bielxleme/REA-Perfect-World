# LAB-004C — Adaptadores reais controlados

`adapters.py` integra CLIs instalados, porém só `lab004c.py --run-codex` envia uma tarefa. Descoberta não envia prompts. O estado persistente fica em `state.sqlite3`, excluído de publicação futura por conter registros operacionais.

## Regras de execução

- Prioridade: Claude, Codex, Gemini, local.
- Apenas um processo de executor por chamada.
- Claude está desabilitado por limite semanal informado.
- Codex exige sessão local autenticada; Gemini e Ollama exigem CLI/daemon autorizados.
- A tarefa controlada é uma única resposta curta, em sandbox `read-only`, com limite de 25% de CPU e 512 MB de memória por Windows Job Object.
- Resultados, erro, duração, hash e checkpoint seguro são escritos no SQLite. Não há retomada automática de tarefa concluída, pausada ou parada.

## Limites

O Job Object somente governa o processo filho iniciado pelo adaptador. Não revela saldo de franquia, não interpreta percentuais e não modifica credenciais. Uma parada/queda deixa a tarefa como `PAUSED` na próxima abertura, exigindo ação explícita.
