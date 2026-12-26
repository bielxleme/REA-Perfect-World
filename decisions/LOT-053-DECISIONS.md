# LOTE053 — comércio básico com NPCs mercadores

**Fontes:** `SRC-105` (autorização de implementação) e `SRC-106` (evidências, aceite e auditoria documental do proprietário), 26/12/2026, sobre `v0.1.79-lot052` (`2847b861936d016402d2d529d50961b15ac777ec`).
**Estado:** `LOCAL_CONSOLIDATED / HUMAN_ACCEPTANCE_RECORDED / REPRODUCIBLE_CI_PASSED / VERIFIED_WITH_CAVEATS / NOT_COMMITTED`. Não há commit, tag, push ou promoção de gate autorizados.

**Consolidação posterior:** `SRC-107` registra decisões conceituais de economia, demonstração e UI/UX; não altera as cinco interpretações abaixo, que seguem `PROPOSED`. Ver [consolidação](LOT-053-CONSOLIDATED-DECISIONS.md).

## Regras aprovadas nesta tarefa

Aprovadas pelo proprietário no texto da autorização; nenhuma altera GD, EVO ou DEC existentes. É recorte de G6 e GD25 (somente comércio com NPC).

| Regra | Estado |
|---|---|
| Compra e venda por quantidade com NPC de papel Merchant; catálogo imutável e validado, definido por cenário | `APPROVED`, implementada |
| Preços inteiros configuráveis | `APPROVED`; todos os valores são `EXPERIMENTAL` |
| Estoque ilimitado e não persistente | `APPROVED`, implementada |
| Transações atômicas, sem efeito parcial em recusa | `APPROVED`, implementada |
| Venda bloqueada para equipados, itens essenciais de missão e itens vinculados | `APPROVED`; ver interpretações 1 e 2 |
| Pedido duplicado não é processado; negociações consecutivas intencionais passam | `APPROVED`; ver interpretação 3 |
| Sem arbitragem trivial de compra e revenda imediata nos catálogos experimentais | `APPROVED`, implementada na leitura do cenário |
| Limites numéricos existentes reutilizados | `APPROVED`: 999 unidades (contagem de missão), preço até 1.000.000 (Ouro por drop), saldo até 999.999.999.999 |
| `merchant-autosave` separado de `trainer-autosave`; migração explícita com backup | `APPROVED`, implementada |

## Interpretações do implementador, a confirmar (`PROPOSED`)

1. **Item vinculado:** o modelo de itens não tem vínculo por instância. O bloqueio é por tipo de item, no catálogo (`locked`, razão `bound`). No Vale, só o Amuleto da Sorte.
2. **Item essencial de missão:** além da razão `quest` no catálogo, as unidades que uma missão de coleta em andamento ainda vai recolher ficam reservadas; só o excedente pode ser vendido.
3. **Repetição:** cada pedido leva o número seguinte ao da última negociação concluída, guardado no diário (`trades`). Uma recusa não gasta o número.
4. **Venda por pilha:** cada pedido de venda sai de uma única pilha (`uid`); vender várias pilhas são vários pedidos.
5. **Arbitragem:** a verificação compara preços do mesmo item entre todos os mercadores do cenário. Não cobre ciclos por missões, drops ou futura fabricação.

## Contratos e saves

`rea.scenario`, `rea.result` e `rea.client` `0.15.0`; `rea.save` `0.14.0`. Os anteriores são preservados. A migração aceita saves `0.13.0` e `0.12.0`, cria o backup `pre-merchant`, mantém a origem e começa a contagem em zero.

## Evidências técnicas locais (26/12/2026)

Build 0 avisos/0 erros; Core `663/663`; Persistência `156/156`; validador independente `519/519` nas fixtures, `875/875` nos resultados e bancos ponta a ponta e `724/724` nos saves do Godot; `test_merchant.py`, `test_trainer.py`, `test_vitality.py` e `test_quests.py` aprovados; Godot Merchant `223`, Trainer `189`, Journey `157`, Vitality `71` e Quests `155` verificações, sem divergências; `test_ci_resume.py` `11/11` e `test_ci_selective.py` `27/27`.

**CI reproduzível aprovada (`SRC-106`):** execução `20261226T051137Z-c62dc2f8`, `PASSED 143/143`, `cached=0`, `ran=143`, `reused=0`, `elapsed=1618.2s`, `min_free=5503MiB` e `max_job=398.8MiB`. Esta é evidência fornecida pelo proprietário; esta auditoria não repetiu a CI integral.

**Aceite humano:** o proprietário confirmou aceite funcional geral e avaliação visual da interface comercial com ressalvas. Não foram fornecidos nem inferidos resultados individuais de roteiro humano.

## Auditoria das interpretações `PROPOSED`

| # | Constatação técnica | Estado de produto/governança |
|---|---|---|
| 1 | O modelo atual não possui vínculo por instância. O bloqueio `bound` é configurado por tipo de item e é recusado pelo Core antes da venda. | `PROPOSED`: não define a política futura de vínculo por instância, conta, personagem ou tipo. |
| 2 | A venda consulta os objetivos de coleta das missões em curso e limita a quantidade negociável ao excedente; a suíte de mercador cobre a missão pronta sem permitir que a entrega seja inviabilizada. | `PROPOSED`: a regra de reserva, seu alcance para estados futuros de missão e eventuais exceções continuam sujeitos a decisão explícita. |
| 3 | O contador persistido `trades` exige o próximo número, só avança em negociação concluída e é restaurado pelo save; repetição é recusada. | `PROPOSED`: a semântica de idempotência/reenvio para futuras redes ou múltiplos clientes não está aprovada. |
| 4 | A venda referencia uma única pilha por `uid`; a quantidade é validada antes da mutação. | `PROPOSED`: não aprova agrupamento automático entre pilhas, nem UX definitiva para venda múltipla. |
| 5 | A carga do catálogo recusa compra e revenda direta do mesmo item sem perda, entre os mercadores do cenário. | `PROPOSED`: não demonstra nem aprova prevenção de ciclos com drops, missões, fabricação ou economia dinâmica. |

## Ressalvas visuais e proposta futura

Foram observados menus não arrastáveis, hierarquia e legibilidade insuficientes, ausência de cores semânticas para preço/recusa/confirmação/aviso, baixo destaque de títulos/abas/ações e sobreposição entre loja e rastreador de missões. O aceite funcional geral não elimina essas ressalvas.

**Fundação compartilhada de UI/UX Godot:** `PROPOSED / NOT_AUTHORIZED_TO_IMPLEMENT`. Avaliar futuramente tema global, janelas flutuantes, arraste, foco, limites de tela, estados visuais, contraste, tipografia e acessibilidade, aplicáveis ao cliente inteiro e não apenas à loja. Não reproduzir interfaces proprietárias; referências visuais exigem origem e licença registradas. Não altera o escopo deste lote, contratos, regras de jogo ou gates.

## Limitações e pendências

- Fora do escopo, `PENDING`: estoque limitado e reposição, recompra (prevista em G6), comércio entre jogadores, economia dinâmica, reparação, profissões, moeda premium e multiplayer.
- Nenhum preço é do jogo clássico, e não há fórmula definitiva nem balanceamento.
- Com a loja aberta, `V`, `M`, `+`, `−` e `Enter` pertencem à loja; fora da conversa, `V` segue sendo a coleta automática.
- O risco `remoting_desktop.exe` do supervisor permanece `PENDING`; o supervisor não foi alterado.
- A CI reproduzível de 143 etapas está registrada em `SRC-106`; investigações ou alterações do supervisor continuam fora do escopo.
- A fundação compartilhada de UI/UX é somente `PROPOSED`; priorização, requisitos de acessibilidade e critérios de aceite permanecem `PENDING`.
