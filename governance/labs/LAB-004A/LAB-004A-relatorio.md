# LAB-004A — Avaliação da infraestrutura autônoma

**Estado:** VALIDATED (avaliação documental; nenhuma instalação ou configuração realizada)  
**Data:** 2026-12-05  
**Escopo:** infraestrutura de orquestração; sem acesso a materiais do Perfect World, sem commit, push ou alteração do ambiente REA.

## 1. Conclusão executiva

OpenClaw é uma base **parcialmente adequada** para a fase de avaliação prevista em DEC-029: oferece runtimes para Codex e agentes ACP, seleção de modelo/fallback, UI operacional, sessões, automações e controles de sandbox. Não substitui, por si só, o *Task Manager*, o *Checkpoint Manager* e o *Resource Manager* exigidos pelas decisões.

A solução mínima recomendada é manter o REA isolado como está e acrescentar, antes de qualquer instalação do OpenClaw, um coordenador local pequeno e determinístico: fila persistente, manifesto de handoff/evidências com hashes e wrappers explícitos de `start`, `pause`, `stop` e `resume`. OpenClaw seria apenas uma camada de execução e visualização, não a fonte de verdade do estado.

Não é possível afirmar que a alternância entre todas as assinaturas terá custo adicional zero. A rota Codex OAuth é documentada como distinta de faturamento de API; já Claude Code e Gemini CLI dependem dos CLIs, da autenticação autorizada e das regras/limites de cada fornecedor. Nenhuma automação deve contornar limites, credenciais ou termos de uso.

## 2. Recuperação do checkpoint LAB-003

**Resultado: VALIDATED.** Pelo MCP REA já configurado, foi feita somente a abertura do executável de teste, a leitura da assinatura da função e o fechamento normal. O checkpoint persistente foi recuperado com:

```text
int __cdecl lab_gcd(int a, int b)
```

Não houve nova investigação, alteração da assinatura, reinstalação, mudança de isolamento nem acesso a qualquer material do Perfect World. A evidência segue sendo a já registrada no LAB-003: `lab003-gcd-signature-persistent.json`, SHA-256 `a6572e82bd6540054b0f6f650c49e3164750903d7e0e5a3792976c3ae28970a9`.

## 3. Fontes e escopo consultados

- `LAB-002-relatorio.md` e `LAB-003-relatorio.md` em `Para o REA/_registros`.
- DEC-028 e DEC-029 no repositório oficial local, ambas `APPROVED`.
- Documentação oficial do OpenClaw: [Agent runtimes](https://docs.openclaw.ai/concepts/agent-runtimes), [Model failover](https://docs.openclaw.ai/model-failover), [Control UI](https://docs.openclaw.ai/web/control-ui), [Session management](https://docs.openclaw.ai/concepts/session), [Sandbox modes/scope/backend](https://docs.openclaw.ai/gateway/sandboxing/modes-scope-and-backend), [ACP setup](https://docs.openclaw.ai/tools/acp-agents-setup) e [repositório oficial](https://github.com/openclaw/openclaw).

**Lacuna preservada:** `LAB-001-relatorio.md` não foi localizado no caminho informado de registros. Não foi feita busca ampla nem reconstrução desse relatório.

## 4. Matriz de capacidade

| Necessidade | Classificação | Avaliação e limite |
|---|---|---|
| Codex com assinatura existente | Nativa, condicionada | Runtime Codex/app-server e OAuth documentados. A rota de conta ChatGPT/Codex não implica cobrança de API, mas continua sujeita à assinatura e aos seus limites. |
| Claude Code e Gemini CLI | Complemento | Podem ser usados via ACP/acpx quando os CLIs e autenticações autorizadas estiverem presentes. OpenClaw não cria direito de uso, nem transforma uma assinatura em API. |
| IAs locais | Nativa/condicionada | Há suporte a provedores/runtimes locais, porém requer modelo, runtime e capacidade de hardware já disponíveis. Nenhum foi validado nesta etapa. |
| Alternar no limite e voltar ao prioritário | Parcialmente nativa | Fallback ordenado, rotação de perfil e retorno após período de ociosidade são previstos para fluxos de modelo configurados. Não há garantia uniforme para sessões de CLIs externos, nem para limites que o fornecedor não exponha. |
| Mostrar IA ativa, atividade e progresso | Nativa, condicionada | A Control UI prevê detalhes da sessão, modelo, tarefas de fundo, automações e progresso. A qualidade dos dados de limite depende do provedor/harness. |
| Tarefas em segundo plano | Nativa, condicionada | Há automações/cron e tarefas de fundo enquanto o Gateway estiver em execução persistente. Recuperação após reinício requer serviço/launcher externo, não avaliado nem configurado. |
| Pausar/parar/salvar/retomar após reinício | Complemento necessário | Sessões e desligamento gracioso existem, mas uma execução de CLI interrompida não ganha continuidade semântica universal. O requisito DEC-029 exige checkpoint seguro e um estado externo para retomar. |
| Compartilhar checkpoints, evidências e REA | Complemento necessário | Agentes podem trabalhar em áreas isoladas; a transferência confiável deve ocorrer por manifesto versionado, hashes e caminhos autorizados. Não compartilhar conversas, volumes ou credenciais implicitamente. |
| Limitar CPU, RAM, processos e preservar isolamento | Parcialmente nativa + complemento | Sandbox e políticas limitam ferramentas/escopo. Quotas rígidas de CPU/RAM/processos devem ser aplicadas pelo executor (Docker/WSL/Windows), com perfil por tarefa. O contêiner REA atual já mantém limites próprios e não deve ser alterado. |

## 5. O que não é viável declarar agora

1. **Custo adicional zero garantido:** depende das condições de cada assinatura, de autorização e de disponibilidade dos respectivos CLIs. O OpenClaw não elimina essa dependência.
2. **Troca automática universal por franquia esgotada:** só é segura quando o limite/erro é efetivamente detectável e o harness suporta a interrupção no checkpoint. Não deve haver tentativa de burlar franquias.
3. **Retomada transparente no meio de qualquer comando após reinício:** o comportamento seguro é abortar ou parar no checkpoint consistente e reexecutar a etapa idempotente, não presumir continuidade de processo.
4. **Memória compartilhada integral entre IAs como função nativa:** a fonte compartilhada deve ser explícita e sanitizada; transcrições e contextos proprietários não devem ser tratados como banco comum.
5. **Telemetria uniforme de saldo/limite:** quando o provedor não disponibiliza dado legível pelo harness, o estado correto é `UNVERIFIED`.

## 6. Solução mínima proposta para aprovação

### Camada 1 — fonte de verdade local (nova; determinística)

Criar um diretório de estado fora de repositórios públicos, com SQLite ou JSON append-only, contendo por tarefa: identificador, executor prioritário/fallback, estado (`PENDING`, `RUNNING`, `PAUSED`, `STOPPED`, `BLOCKED`, `COMPLETED`), checkpoint seguro, comando idempotente, hashes de entrada/saída, evidências e motivo de troca. Esse registro implementa as semânticas de pausa/parada da DEC-029.

### Camada 2 — wrappers de execução (nova; determinística)

Quatro comandos locais: `start`, `pause`, `stop` e `resume`. Eles gravam o estado antes/depois de cada unidade segura, nunca copiam credenciais, e somente iniciam um executor autorizado. A política de prioridade deve ser a já aprovada: Claude, ChatGPT/Codex, Gemini, recurso gratuito/local; fallback somente em checkpoint verificável.

### Camada 3 — OpenClaw (futura; opcional nesta fase)

Usar o Gateway/UI como adaptador de runtime, monitoramento e automações, inicialmente com **um** executor autorizado e um diretório de trabalho de teste sem conteúdo do projeto. A sua configuração não passa a ser fonte de verdade; toda mudança operacional deverá ser registrada na Camada 1.

### Camada 4 — isolamento e REA (reutilização)

Manter o MCP REA e seu contêiner/volume existentes, sem montar diretórios adicionais. Handoffs ao REA devem levar somente referência de checkpoint, hash da evidência e instrução mínima. Para novos executores, aplicar rede, montagem, CPU, memória, processos e permissões mínimos por perfil; não reutilizar credenciais do Claude Code.

## 7. Plano objetivo sujeito à aprovação

1. Aprovar o desenho e os estados persistentes acima, sem instalar OpenClaw.
2. Implementar e testar somente o coordenador determinístico contra uma tarefa inofensiva de laboratório; validar `pause/stop/resume` e recuperação depois de reinício simulado.
3. Em ambiente limpo e separado, instalar/configurar OpenClaw com um único harness já autorizado e confirmar autenticação, estado e isolamento. Não usar materiais do Perfect World.
4. Adicionar um segundo executor apenas depois da validação de fallback por checkpoint e de uma revisão das regras de assinatura/uso.
5. Só então avaliar integração limitada com o REA por manifesto de evidências, mantendo o contêiner atual imutável.

## 8. Validações realizadas

- Leitura incremental de LAB-002, LAB-003, DEC-028 e DEC-029.
- Recuperação real do checkpoint LAB-003 pelo MCP REA, sem repetir a investigação.
- Consulta à documentação e ao repositório oficiais do OpenClaw.
- Nenhuma instalação, configuração, serviço contratado, alteração de credencial, commit ou push.
- Nenhum material do Perfect World foi acessado nesta atividade.

## 9. Pendências e riscos

- `LAB-001-relatorio.md` ausente no caminho de registros informado (`PENDING`).
- Elegibilidade e limites de Claude Code, Codex/ChatGPT e Gemini CLI para automação em segundo plano (`UNVERIFIED`; requer confirmação de conta e termos antes de configurar).
- Disponibilidade de IA local e orçamento de hardware (`UNVERIFIED`).
- Compatibilidade prática de cada CLI via ACP/acpx e qualidade da telemetria de limites (`PENDING`; testar somente após aprovação).
- DEC-027 a DEC-030 não foram alteradas. DEC-028 e DEC-029 foram usadas exclusivamente como restrições aprovadas.
