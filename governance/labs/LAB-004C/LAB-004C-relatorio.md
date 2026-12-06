# LAB-004C — Integração real controlada dos executores

**Estado:** VALIDATED com pendências explícitas  
**Data:** 2026-12-06  
**Escopo:** adaptadores locais para CLI; OpenClaw não instalado; nenhum material do Perfect World, REA ou repositório oficial foi acessado/alterado.

## Resultado

Foram implementados adaptadores para Claude Code, Codex, Gemini CLI e Ollama, reutilizando o coordenador SQLite de LAB-004B. Os adaptadores detectam CLI/autorização, registram estado/atividade e executam no máximo um processo de executor por chamada. Prioridade preservada: **Claude → Codex → Gemini → local**.

O estado operacional fica em `state.sqlite3` e não deve ser publicado. O programa aplica limites reais a processos filhos no Windows via **Job Object**: CPU hard-cap e limite de memória de processo. Pausa, retomada e parada foram validadas em um processo Python local inofensivo submetido ao mesmo mecanismo.

## Disponibilidade observada

| Executor | Situação | Modelo / limite |
|---|---|---|
| Claude Code 2.1.337 | Instalado; validação real pendente | Usuário informou franquia semanal esgotada. Adaptador preparado e marcado indisponível, sem prompt enviado. |
| Codex CLI 0.174.0-alpha.17 | Autenticado via ChatGPT; validado | CLI não expôs identificador do modelo para esta execução (`UNVERIFIED`). Nenhum percentual de franquia foi inferido. |
| Gemini CLI | Não instalado | `PENDING`; nenhum instalador foi usado. |
| Ollama | Daemon e `qwen2.5vl:7b` detectados; tentativa registrada | Uma execução curta excedeu 90 s e foi encerrada; não foi repetida. |

## Testes reais e controlados

### Codex — `VALIDATED`

- Uma única tarefa em modo `read-only`: resposta esperada `LAB-004C_OK`.
- Resultado: `returncode=0`, resposta recebida, duração `10.425 s`.
- Limites aplicados ao processo filho: `25%` de CPU e `512 MB` de memória; o adaptador registrou `resource_limits_applied=true`.
- Checkpoint seguro criado com SHA-256 `e60d731c34e4edab8fb6bbb7cf9e51b3cbe4401488e88a99227c47a3d0787868`.
- A saída JSON do Codex informou uso de tokens, mas não forneceu percentual/saldo de franquia; portanto esse dado permanece `UNVERIFIED`.
- Avisos não bloqueantes de configuração local obsoleta foram devolvidos pelo CLI; nenhuma configuração foi modificada.

### Ollama local — `FAILED` (sem repetição)

- Uma única tarefa curta foi iniciada para `qwen2.5vl:7b`.
- Não terminou dentro de 90 s. O controlador encerrou o processo filho e registrou a situação para recuperação persistente.
- Na reabertura do coordenador, a tarefa que havia ficado `RUNNING` foi recuperada como `PAUSED`; não ocorreu retomada automática.
- A primeira tentativa expôs saída não UTF-8 do CLI ao encerrar. O adaptador foi corrigido para tratar saída binária com substituição de caracteres e, em próximas execuções aprovadas, registrar `FAILED`/erro/checkpoint não seguro. A inferência local **não foi repetida**.
- O Job Object limita somente o cliente `ollama` iniciado pelo adaptador; o daemon/modelo já residente é processo separado. Assim, limite de recurso integral do runtime Ollama continua `PENDING` para uma futura execução em contêiner/serviço isolado.

## Controles de processo e persistência

Teste local independente de IAs, sob `10%` de CPU e `128 MB`:

```json
{"paused_alive": true, "resumed_alive": true, "stopped": true, "resource_limits_applied": true}
```

O controle usa `NtSuspendProcess`, `NtResumeProcess` e `TerminateProcess` sobre filho controlado. Estados `PAUSED`, `STOPPED`, `WAITING_LIMIT` e recuperação de término não limpo continuam sob controle do SQLite do LAB-004B. `STOPPED` não reinicia automaticamente; retomada automática só é permitida para `WAITING_LIMIT` com `auto_resume=1` e checkpoint seguro.

## Arquivos entregues

- `adapters.py` — sondagem, adaptadores, execução controlada, checkpoints e Job Object.
- `lab004c.py` — interface local: descoberta, estado, validações de processo e tarefas controladas.
- `README.md` — instruções e regras de segurança.
- `state.sqlite3` — estado operacional local (não distribuir/publicar).

## Limitações e testes pendentes

1. Claude: integração preparada, teste real pendente até renovação autorizada da franquia.
2. Gemini: CLI ausente; não instalar nesta etapa.
3. Ollama: o modelo foi detectado, mas a única tentativa esgotou o timeout. Não há nova execução sem solicitação explícita.
4. Modelo ativo/limites: identificar somente quando o executor os expõe; não há percentual inventado.
5. O processo `codex` foi efetivamente limitado. Para Ollama, a limitação total precisa encapsular o **daemon** em executor isolado, não somente o cliente.
6. OpenClaw permanece integração opcional futura e não foi instalado.
7. Não foi repetida a verificação de LAB-001 nem qualquer teste já aprovado no LAB-004B.

## Preservação de escopo

- Sem acesso ou modificação do ambiente REA.
- Sem acesso a materiais do Perfect World.
- Sem alteração no repositório oficial, commit ou push.
- Sem chamadas Claude/Gemini, sem instalação de software e sem tentativa de provocar esgotamento de franquias.
