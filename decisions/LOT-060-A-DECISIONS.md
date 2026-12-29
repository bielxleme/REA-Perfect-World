# LOTE060-A — fabricação (backend)

**Encerramento (`SRC-151`):** `LOCAL_CONSOLIDATED / REPRODUCIBLE_CI_PASSED / VERIFIED_WITH_CAVEATS / NOT_COMMITTED`; aceite técnico do núcleo registrado, CI reproduzível 175/175 e fontes abrangidas conferidas. Aceite humano da oficina permanece para o LOTE060-B, não autorizado. Estados anteriores de CI pendente são históricos. [Evidências](../history/LOT-060-A-VALIDATION.md).

**Estado:** `IMPLEMENTED_LOCAL / TARGETED_TESTS_PASSED / FULL_CI_PENDING / NOT_COMMITTED` (29/12/2026). Sem interface: o aceite humano fica para quando houver oficina.

**Fonte `SRC-148`:** autorização expressa do proprietário para implementar exclusivamente o LOTE060-A sobre `3e7dc46a326a78677815f6ec7f15dec9bb1a9f1f`, tag `v0.1.89-lot059a`. O texto do planejamento citado pelo proprietário não está no repositório; este registro se baseia nos sete ajustes da mensagem de autorização.

**Publicação do LOTE059-A, conferida antes da implementação:** árvore limpa, `HEAD` = `origin/main` = `3e7dc46a326a78677815f6ec7f15dec9bb1a9f1f`, tag anotada `v0.1.89-lot059a` presente no remoto e apontando para esse commit. Os estados `NOT_COMMITTED` dos registros do LOTE059-A são históricos.

## Ajustes aprovados pelo proprietário (`APPROVED`)

1. Fabricação manual, instantânea e determinística, sem taxa adicional de Ouro neste MVP.
2. Itens exclusivos de missão protegidos; reserva seletiva do que as missões ativas vão recolher, conforme os objetivos; o excedente continua utilizável; missões não aceitas e aprendizado futuro não reservam.
3. Duas receitas experimentais, uma para produto empilhável e outra para equipamento individual: tônico com gel de slime; colete com materiais coerentes ou, se indisponíveis, receita sintética restrita aos testes técnicos.
4. Impedir arbitragem infinita de compra, fabricação e revenda a NPCs sem impedir o lucro legítimo das profissões.
5. `rea.scenario`, `rea.result` e `rea.client` `0.18.0`; `rea.save` `0.17.0`; contratos publicados e replays históricos preservados.
6. Migração explícita, com backup, validação, original preservado e slots separados.
7. Transação autoritativa e atômica: requisitos, materiais, proximidade, capacidade depois do consumo e pedido sequencial; UIDs preservados, sem duplicação nem mutação parcial; contador persistente de fabricação.

Fora do escopo: interface da oficina, progressão de profissões e o restante do LOTE060-B. Sem CI integral, commit, tag, push ou reset.

## Como ficou

- **Colete:** o catálogo não tem tecido nem couro. O Vale (`client/region-crafting-scenario.json`) recebe só a receita do tônico (3 géis → 1 tônico); o colete é a receita sintética `synthetic-vest` (2 géis + 2 rações), só nas fixtures técnicas. O catálogo de itens não mudou.
- **Proximidade:** função de NPC `crafter`; fabricar exige a conversa aberta com o NPC da receita e estar ao alcance dele.
- **Pedido:** uma execução de receita por pedido; o número é a contagem de fabricações (`journal.crafts`) mais um. Recusa não gasta o número.
- **Reserva:** a mesma conta da venda ao mercador (`Merchants.Reserved`): objetivos de coleta das missões `active`.
- **Anti-arbitragem, conferida ao carregar o cenário:** receitas não formam voltas; uma receita cujos materiais se conseguem só com Ouro (comprados, ou fabricados de comprados, com frações exatas) não pode render na venda o que custou ou mais. Material sem preço de compra é esforço, e o lucro sobre ele é permitido.
- **Protocolo:** o estado traz `crafting` com todas as receitas, o que há, o reservado e o motivo da recusa; como as visões de mercador e instrutor, descreve o primeiro personagem.
- **Migração:** só do save `0.16.0` (cenário `0.17.0`) para o mesmo cenário com o bloco `crafting` e NPCs e diálogos acrescentados ao fim das listas. Saves mais antigos migram antes para a longa distância. Viagem em andamento chega suspensa e a volta marcada de quem caiu fica com o tempo que faltava.

## Escolhas de implementação (`PROPOSED`, sujeitas à revisão do proprietário)

**Aprovação posterior (`SRC-149`, 29/12/2026):** o proprietário aprovou D60-01–D60-06 com as ressalvas apresentadas; passam a `APPROVED` no recorte do LOTE060-A. O título acima e a tabela ficam como registro do estado `PROPOSED` anterior. Ressalvas que acompanham a aprovação: D60-05 exigirá revisão se houver reciclagem ou desmonte; a qualidade variável de `PCR-04` segue não implementada; as demais de [evidências](../history/LOT-060-A-VALIDATION.md) permanecem. A aprovação é das regras, não uma validação de desempenho: a mesma fonte autorizou as duas verificações adicionais (migração com personagem caído e custo da conferência em catálogos próximos dos limites), ainda `PENDING` neste registro. Não autoriza o LOTE060-B, CI integral, commit, tag, push ou reset.

**Resultado das verificações (`SRC-149`):** o `PENDING` acima é histórico. A migração com personagem caído passou; a medição achou custo exponencial na conferência anti-arbitragem, no validador e no Core (dois defeitos `OPEN`, correção `PROPOSED`, não aplicada). D60-05 continua aprovada como regra. [Evidências](../history/LOT-060-A-VALIDATION.md).

**Correção autorizada (`SRC-150`, 29/12/2026):** o proprietário autorizou a correção pontual: frações exatas reduzidas no Core e custo guardado por item no validador, sem mudar regras, contratos, saves, limites ou escopo. Aplicada e verificada com testes dirigidos; os dois defeitos deixam de estar `OPEN`. [Antes e depois](../history/LOT-060-A-VALIDATION.md).

| ID | Escolha |
| --- | --- |
| D60-01 | NPC `crafter` com conversa e alcance, como instrutor e mercador |
| D60-02 | Sem quantidade em lote: um pedido, uma execução |
| D60-03 | Receitas aceitam as condições `when` de diálogo e de lição (nível, missão, item) |
| D60-04 | Itens bloqueados (`bound`, `quest`) não entram como material nem como produto |
| D60-05 | Regra anti-arbitragem acima, inclusive a proibição de qualquer volta entre receitas e de empate na revenda |
| D60-06 | Limites: 64 receitas, 4 materiais por receita, produto até 999 e dentro de uma pilha |

D60-05 limita receitas futuras de reciclagem ou desmonte: elas exigirão rever a regra.

## Relação com as direções PCR

`PCR-01`–`PCR-11` seguem `APPROVED_CONCEPTUALLY`; esta autorização cobre apenas o recorte acima. A qualidade variável de `PCR-04` **não** foi implementada; os valores de prevenção de ciclos de `PCR-07` continuam `PENDING` como regra de jogo; as reservas de `PCR-10` se limitam aqui às missões ativas.

## GOV-005

Reutilizados: condições e conversa das lições, reserva do mercador, `Quests.Take`, `Looting.Fit`, codecs, migração com `Waiting`/`Settled`, replay independente dos mercadores e da viagem, supervisor e geradores de fixtures e do Vale. Sem dependência, ferramenta externa ou instalação nova. O único script novo de derivação (`tools/derive_contracts_0_18.py`) segue o padrão dos anteriores.

[Evidências, medições e ressalvas](../history/LOT-060-A-VALIDATION.md).
