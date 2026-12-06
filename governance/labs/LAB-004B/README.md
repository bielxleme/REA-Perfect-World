# LAB-004B — Coordenador local simulado

Protótipo isolado em Python + SQLite. Não chama Claude, Codex, Gemini, modelos locais, OpenClaw, REA ou qualquer API. Os quatro executores são apenas identificadores controlados pela tabela `executor_limits`.

## Executar a validação

```powershell
python coordinator.py --self-test
```

O banco de teste é temporário e removido ao fim. Em uma futura fase aprovada, o arquivo de estado persistente deve ficar fora de repositórios e de diretórios com conteúdo do projeto.

## Garantias do protótipo

- SQLite é a fonte de verdade da fila, atividade, limites simulados e checkpoints.
- Troca e retorno ao executor prioritário exigem checkpoint marcado como seguro.
- `PAUSED` e `STOPPED` persistem; `STOPPED` não reinicia automaticamente.
- Uma tarefa que estava `RUNNING` na reabertura passa a `PAUSED`, preservando a necessidade de retomada explícita.
- Retomada automática ocorre somente de `WAITING_LIMIT`, somente com `auto_resume=1` e checkpoint seguro.
- O perfil de CPU, memória e processos é registrado por tarefa; a imposição real desses limites fica para o futuro executor isolado.

## Não implementado por desenho

- Execução de provedores, login, credenciais, telemetria real de franquias e chamadas de rede.
- Instalação/configuração do OpenClaw.
- Aplicação real de quotas do sistema operacional/contêiner.
- Acesso a REA ou a materiais do Perfect World.
