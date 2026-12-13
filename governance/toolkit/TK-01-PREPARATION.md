# TK-01 — Preparação do Batch Processor

**Estado histórico do plano:** `PLANNED / NOT_AUTHORIZED_TO_IMPLEMENT`.

**Execução posterior:** TK-01 foi autorizado e validado localmente com fixtures sintéticas; consulte `toolkit/TK01-IMPLEMENTATION.md`. Esta atualização não altera os limites nem autoriza TK-02.

Este plano prepara o Batch Processor após a fundação validada de TK-00. Não cria fila, processo trabalhador, cache operacional, banco SQLite, mecanismo de limite ou conversor; nenhuma fonte original é necessária para a preparação.

## Reaproveitamento permitido

| Referência | Uso planejado | Limite |
|---|---|---|
| TK-00 | `ModuleManifest`, configuração protegida, IR, hashes, estados e CLI | contratos 0.x; limites continuam declarativos até TK-01 |
| LAB-007 L07-01-R2 | evidência privada do runner incremental, cache, checkpoints, invalidação e escrita atômica | reutilizar princípios e casos de aceite, não publicar fontes privadas nem copiar dados originais |
| LAB-004B–D | padrões privados de fila persistente, checkpoints e controle de pausa/parada | coordenador e executores de IA permanecem independentes e opcionais |

## Arquitetura proposta

1. Receber tarefa com manifesto e referência de fonte já autorizada.
2. Validar contrato, configuração e proteção de caminhos antes de criar saída.
3. Calcular chave de cache com hash de entrada, versão da ferramenta, configuração e contrato.
4. Persistir tarefa, dependências e checkpoint em armazenamento local transacional.
5. Executar um trabalhador isolável por tarefa, respeitando um adaptador de recursos do sistema operacional.
6. Escrever resultado em área temporária; validar hash e promover atomicamente apenas resultado completo.
7. Registrar falha, timeout, cancelamento e saída parcial sem promovê-los ao cache válido.
8. Permitir pausa, cancelamento explícito e retomada a partir de checkpoint íntegro.

IA generativa, MCP, Docker, VM e executores externos não fazem parte do caminho de execução.

## Contratos a integrar

- `ModuleManifest`: capacidades, formatos, dependências, limites declarados, validações, checkpoint e cancelamento.
- `Config`: saída exclusiva nas áreas do workspace, sem sobreposição com fontes originais ou registros privados.
- `IREnvelope`: proveniência, classificações, valores desconhecidos, limitações e integridade.
- `Task`: estados válidos, solicitação explícita de cancelamento e referência de checkpoint.

## Casos de aceite planejados

| Caso | Evidência esperada |
|---|---|
| primeira execução | todas as entradas sintéticas autorizadas processadas uma vez |
| repetição idêntica | reutilização integral de cache válido |
| mudança de entrada | invalidação apenas dos resultados dependentes |
| mudança de ferramenta/configuração | invalidação seletiva correspondente |
| interrupção/retomada | resultados completos preservados; parcial não promovido |
| corrupção | hash divergente detectado e resultado reprocessado |
| falha/timeout | estado e evidência preservados; cache não aceito |
| limites | aplicação efetiva demonstrada por medição, não apenas declarada |
| concorrência | máximo configurado respeitado e isolamento de falhas comprovado |
| reprodutibilidade | resultado canônico equivalente sob mesmas entradas e configuração |

## Decisões que exigem aprovação humana antes da implementação

1. Backend de persistência operacional (SQLite WAL ou alternativa) e política de retenção/limpeza de checkpoints locais.
2. Mecanismo por plataforma para impor CPU, memória e timeout — a seleção deve comprovar limites efetivos sem ampliar privilégios ou iniciar Docker.
3. Política de recuperação de tarefas interrompidas: somente retomada explícita ou retomada automática autorizada por tarefa.
4. Política de concorrência entre tarefas investigativas e eventuais atividades de estabilidade, para não contaminar medições futuras.

## Critérios de entrada

- TK-00 revisado e publicado com seus limites preservados.
- Ambiente local capaz de executar Python 3.13 por caminho absoluto validado.
- Autorização específica para implementar TK-01.
- Fixtures sintéticas definidas; fontes privadas somente após autorização independente.

## Critérios de saída

TK-01 poderá ser considerado apenas após testes reproduzíveis dos casos acima, aplicação efetiva dos limites, ausência de escrita em fontes protegidas e checkpoint retomável. Isso não autoriza TK-02–TK-13, PW Reference, GATE-001 ou REA.
