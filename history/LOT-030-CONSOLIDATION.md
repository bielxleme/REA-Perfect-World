# LOTE-030 — Estabilização corretiva do TK-01

**Estado:** `LOCAL_CONSOLIDATED / READY_FOR_MANUAL_PUBLICATION`
**Versão documental:** `v0.1.38-lot030` (base: `v0.1.37-lot029`, `2dcfcd0fd779e46132e0dfec6061d58a14f76433`)
**Classificação:** `TK-01 / CORRECTIVE_STABILIZATION / VALIDATED_WITH_SYNTHETIC_FIXTURES`
**Revisão definitiva:** `v0.1.39-lot030-r1` (seção 5); substitui `v0.1.38-lot030`, que permanece preservada.

## 1. Achados

Todos foram reproduzidos com testes sintéticos antes da correção (`12` testes: `9` falhas, `2` erros e `1` guarda de compatibilidade já aprovada).

| Achado | Efeito observado | Correção |
|---|---|---|
| Qualquer nova instância, inclusive `batch-status`, convertia `RUNNING` em `PARTIAL` | estado de tarefa ativa alterado | recuperação só sem coordenador vivo, detectado por lock do sistema operacional |
| `batch-pause`, `batch-cancel` e `batch-stop` de outro processo não chegavam ao worker | a tarefa terminava `COMPLETED` | sinalização de tarefas `RUNNING` e transições atômicas |
| Worker sobrevivia ao coordenador encerrado à força | processo órfão | Job Object encerra ao fechar; worker aguarda sinal de partida |
| Causa da falha cortada no início do traceback; `tasks.error` desatualizado | causa perdida | fim do traceback, sanitizado, em `tasks.error` e no histórico |
| `FAILED` sem recuperação pela CLI | tarefa presa | `batch-resume --id` devolve a `PENDING`, sem retentativa automática |
| Controle antigo pausava tentativa posterior | `PAUSED` indevido | controle removido antes de cada tentativa |
| STOP ou cancelamento entre a seleção e o início | tarefa executada, ou coordenador interrompido por transição inválida | nova verificação após marcar `RUNNING` |
| Saída ilegível ou com hash divergente | coordenador interrompido, ou resultado aceito | tarefa `FAILED`, sem entrada de cache |
| Esperas fixas nos testes | dependência de temporização | sincronização pelo estado persistido |

## 2. Compatibilidade

Sem mudança de esquema SQLite, contratos, estados, perfis de recurso ou assinaturas públicas. Mudanças de comportamento:

- `resume` de uma tarefa passa a aceitar `FAILED`;
- erros do processador na CLI (incluindo STOP ativo) saem como JSON com código `2`, não como traceback;
- há um arquivo de guarda privado novo em `checkpoints/`;
- workers terminam junto com o coordenador.

Não misture versões do toolkit no mesmo workspace: um coordenador anterior não é reconhecido como ativo.

## 3. Verificações

Suíte completa com `151` testes (`147 PASS`, `0 FAIL`, `4 SKIP`), conjunto TK-01 repetido `5` vezes sem falhas, validação documental, `63` asserções matemáticas, `111` fórmulas, parse de JSON, sintaxe, links, privacidade e `git diff --check`, sob limite de `25%` de CPU e `512 MiB`.

## 4. Limites e pendências

- Pausa, cancelamento e STOP são cooperativos; operações sem ponto seguro (`identity`, `data_convert`, `resource_validate`) terminam.
- A falha intermitente registrada no [LOTE-029](LOT-029-CONSOLIDATION.md) não foi reproduzida e seu gatilho continua `UNVERIFIED`. Este lote não afirma tê-la eliminado; se voltar, a causa fica registrada.
- A sanitização é por padrões e não garante a remoção de qualquer segredo presente em uma mensagem de exceção.
- Inventário privado, `SOURCE_INVENTORY.md` e fórmulas não foram alterados, por instrução do proprietário; a autorização deste lote não recebeu novo registro de fonte.
- Nenhum lote real, E12 ou P6 foi executado.

## 5. Revisão definitiva `v0.1.39-lot030-r1` (base: `c7591a3a9cc9c253e347ee47811efb43992b7c5d`)

O proprietário aprovou o JSON de erros da CLI com código `2` e a recuperação explícita de `FAILED`. A revisão confirmou com testes sintéticos `8` falhas e as corrigiu; este adendo substitui, quanto ao cancelamento, a limitação da seção 4.

- cancelamento aceito podia terminar `COMPLETED` (com cache) ou `FAILED`, inclusive em corrida com a confirmação, e se perdia se o coordenador caísse: agora resulta em `CANCELLED`;
- um pedido mais fraco substituía o cancelamento, e `resume` podia apagar um pedido da tentativa seguinte;
- um coordenador antigo ativo tinha as tarefas convertidas: o lock ainda aberto agora impede a recuperação (Windows);
- segredos entre aspas e caminhos em erros da CLI escapavam da sanitização.

`PAUSE` e STOP já seguiam o contrato de limite seguro. Verificação: `161` testes (`157 PASS`, `0 FAIL`, `4 SKIP`) e conjunto TK-01 (`40` testes, `1` skip) repetido `5` vezes, com o código desta revisão.

### 5.1 Compatibilidade

Sem mudança de esquema SQLite, estados ou assinaturas públicas. O proprietário aprovou o JSON de erros com código `2` e a recuperação de `FAILED`. Um cancelamento aceito agora altera o resultado final para `CANCELLED`. Esta subseção substitui, na seção 2, o aviso de que um coordenador anterior não é reconhecido.

### 5.2 Limitações

- pausa e STOP são cooperativos: sem ponto seguro, a operação termina;
- a detecção de coordenador antigo existe só no Windows e depende de o lock estar aberto; encerre coordenadores antigos antes de atualizar, pois um worker órfão deles não é encerrado;
- a sanitização é por padrões e diagnósticos devem continuar no workspace privado;
- o gatilho da falha intermitente do LOTE-029 continua `UNVERIFIED`.

Detalhes: [TK01-IMPLEMENTATION.md](../toolkit/TK01-IMPLEMENTATION.md), [TK01-ACCEPTANCE-MATRIX.md](../toolkit/TK01-ACCEPTANCE-MATRIX.md), [LOT-030-CHECKPOINT.md](LOT-030-CHECKPOINT.md).
