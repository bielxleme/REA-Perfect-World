# LAB-004B — Coordenador local mínimo

**Estado:** VALIDATED (protótipo simulado)  
**Data:** 2026-12-05  
**Escopo:** componente local isolado; sem OpenClaw, provedores de IA, REA, projeto oficial, commit ou push.

## Resultado

Foi implementado `coordinator.py`, um protótipo pequeno em Python e SQLite. Ele modela Claude, Codex, Gemini e IA local exclusivamente como rótulos de executor simulados. Não faz chamadas de rede, login, uso de assinatura, instalação ou telemetria de fornecedor.

O SQLite é a fonte de verdade para tarefas, checkpoints, limites simulados e atividades. A fila e todos os estados são persistentes; o autoteste usa banco temporário para não deixar estado operacional nesta etapa.

## Capacidades validadas

| Requisito | Resultado | Evidência |
|---|---|---|
| Fila persistente e checkpoints | VALIDATED | Tabelas `tasks` e `checkpoints`; handoff bloqueado sem checkpoint seguro. |
| Executor e estado atual | VALIDATED | Campos `active_executor`, `state`, prioridade e perfil de recursos por tarefa. |
| Alternância Claude/Codex/Gemini/local | VALIDATED (simulada) | O teste começa em `claude`, aplica limite simulado e transfere a `codex`; os quatro rótulos participam do controle de disponibilidade. |
| Pausa e parada persistentes | VALIDATED | `PAUSED` exige retomada explícita; `STOPPED` impede reinício automático. |
| Recuperação após encerramento | VALIDATED | Ao reabrir, uma tarefa que ficou `RUNNING` é convertida em `PAUSED` e registra `RECOVERED`. |
| Retorno ao executor prioritário | VALIDATED | Depois de renovação simulada de Claude, um checkpoint seguro retorna de Codex para Claude. |
| Retomada automática após renovação | VALIDATED | Apenas `WAITING_LIMIT` com `auto_resume=1` e checkpoint seguro reinicia quando algum executor volta a disponível. |
| Limites de recursos e atividade | VALIDATED (registro) | CPU, memória e PID são registrados por tarefa; atividades registram fila, checkpoints, limites, handoffs e recuperação. |

## Teste executado

```text
python coordinator.py --self-test
LAB-004B self-test: PASS
```

O teste percorreu: fila inicial, checkpoint seguro, limite/alternância, renovação/retorno à prioridade, pausa/reabertura, recuperação de encerramento não limpo, parada persistente, bloqueio de reinício, espera por limite e retomada automática.

## Limitações deliberadas

1. Os limites de CPU/RAM/PID são **registrados**, não impostos. A aplicação real deve ser feita pelo executor isolado (por exemplo, Docker/WSL/Windows), em fase futura aprovada.
2. Não há acesso a assinaturas, APIs, CLI de fornecedores, credenciais ou dados reais de franquia; consequentemente, qualquer estado de limite real continua `UNVERIFIED`.
3. Não há instalação nem configuração do OpenClaw. O ponto de integração futuro é externo: OpenClaw pode iniciar/monitorar uma unidade, mas SQLite deve continuar sendo a fonte de verdade.
4. A retomada é por checkpoint seguro, não pela tentativa de continuar um processo interrompido no meio de uma ação.
5. Não foi implementada política de escopo de arquivos. Antes de uso fora do laboratório, o launcher deve receber somente diretórios explicitamente autorizados e manter o REA em seu contêiner atual.

## Arquivos

- `coordinator.py` — implementação e autoteste determinístico.
- `README.md` — execução e limites do protótipo.
- `LAB-004B-relatorio.md` — este registro.

## Verificação de LAB-001

Foi verificado exclusivamente o caminho solicitado: `D:\Claude\Perfect World\Para o REA_registros\LAB-001\LAB-001-relatorio.md`. O arquivo não existe nesse local. A lacuna permanece `PENDING`; nenhum inventário amplo ou reconstrução foi realizado.

## Preservação de escopo

- O ambiente REA não foi acessado nem alterado.
- Nenhum material do Perfect World foi acessado.
- DEC-028 e DEC-029 foram respeitadas como restrições de prioridade, checkpoint seguro, parada persistente e isolamento; nenhuma decisão foi modificada.
- Não houve alteração no repositório oficial, commit ou push.
