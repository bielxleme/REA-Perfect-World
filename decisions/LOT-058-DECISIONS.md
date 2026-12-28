# LOTE058-A — navegação autoritativa de longa distância

**Fontes:** `SRC-129` (candidato conceitual), `SRC-131` (pedido de planejamento, plano apresentado e autorização de implementação do `LOTE058-A`), `SRC-132` (evidência final de CI e encerramento documental), `SRC-133` (aprovação posterior de D58-01–D58-04) e `SRC-134` (publicação posterior), 28/12/2026, sobre `d78d04c` (`main` = `origin/main` na conferência de partida; a tag funcional `v0.1.85-lot057` aponta para `4d1b364`, e a consolidação PCR-01–11, publicada depois em `d78d04c`, é exclusivamente documental e não tem tag própria).

**Estado de encerramento documental:** `LOCAL_CONSOLIDATED / REPRODUCIBLE_CI_PASSED / VERIFIED_WITH_CAVEATS / NOT_COMMITTED`. O aceite humano da interface permanece `PENDING` para o `LOTE058-B` (cliente), `PROPOSED / NOT_AUTHORIZED_TO_IMPLEMENT`.

**Publicação posterior (`SRC-134`):** o LOTE058-A foi publicado em `2ec6db15efece7be73809efb8ef0304bb77b74b2`, tag anotada `v0.1.86-lot058a`. O estado acima, a CI `166/166` (`20261228T135232Z-b298de19`), `leftovers=0`, as 1086 verificações documentais e todas as ressalvas permanecem históricos; este anexo não inicia o LOTE058-B.

## Decisões do proprietário (`APPROVED`)

| Tema | Decisão |
| --- | --- |
| Alcance | 80 m, `EXPERIMENTAL` |
| Orçamento de busca | 8.000 células, `EXPERIMENTAL` |
| Proteção no host | um pedido de rota por personagem por tick e quatro por `advance` |
| Divisão | `058-A` (Core, contratos, persistência, host) e `058-B` (cliente) |
| Migração | direta de saves `0.14.0` e `0.15.0`, inclusive a compatibilidade histórica do `LOTE055-B-R3` |
| Versões | cenário, resultado e cliente `0.17.0`; save `0.16.0` |
| Slots e backup | novos slots; backup `pre-long-travel` |

Condições: preservar os contratos anteriores e seus comportamentos; distinguir `NO_ROUTE`, `SEARCH_EXHAUSTED` e `ROUTE_BUDGET`; não bloquear cancelamentos; limites do host determinísticos, sem relógio; não sobrescrever saves originais, exigir destino vazio e conferir o resultado da migração; suspender viagens migradas em andamento; não mudar `Navigation.Recover`, ataque, coleta nem criaturas; testar a suficiência do orçamento em outras origens e com obstáculos, e, havendo recusa indevida de destino alcançável, interromper e propor ajuste com medições; medir desempenho; preservar o supervisor. Cliente Godot no `0.16.0`; sem dependências externas, CI integral reproduzível, commit, tag, push ou reset.

## O que foi implementado

| Parte | Arquivo | Papel |
| --- | --- | --- |
| Busca | `game/src/Rea.Core/Spatial/Navigation.cs` | parâmetro opcional de diagnóstico que informa se a busca parou no orçamento; o caminho escolhido não muda |
| Viagem | `game/src/Rea.Core/Spatial/Travel.cs` | tetos por versão, `SEARCH_EXHAUSTED` e fim `exhausted` só no `0.17.0` |
| Contratos | `ScenarioCodecV3`, `ResultCodecV2`, `ResultCodecV3`, `SaveCodecV2`; `scenario-0.17`, `result-0.17`, `save-0.16`, `client-response-0.17` | versões novas; as anteriores ficam como estavam |
| Migração | `SpatialMigration.ToLongTravel`, `SaveStore.MigrateToLongTravel` | `0.14.0` e `0.15.0` para `0.16.0`, com backup `pre-long-travel` e viagem suspensa |
| Host | `game/src/Rea.ClientHost/SpatialHost.cs` | `ROUTE_BUDGET`, `SAVE_NEEDS_MIGRATION` e migração explícita |
| Validador | `validate_contracts.py`, `validate_travel.py`, `validate_behaviour.py`, `validate_loot.py` | replay independente do `0.17.0` e saves `0.16.0` |
| Fixtures | `make_fixtures.py` (v17 e `--golden`), `long-travel`, cinco inválidas | o golden passa a ser gravado pelo próprio gerador |
| CI | `ci_resume.py`, `test_ci_resume.py`, `test_ci_selective.py` | de `158` para `166` etapas; `long-travel-end-to-end` declara as três saídas, sem `seed_sources` |

## Interpretações da implementação (`PROPOSED` na entrega)

| Nº | Interpretação | Motivo |
| --- | --- | --- |
| D58-01 | `SEARCH_EXHAUSTED` e o fim `exhausted` existem só no `0.17.0`; o `0.16.0` continua respondendo `NO_ROUTE`/`unreachable` | preservar o comportamento anterior |
| D58-02 | dentro de um tick vale o primeiro pedido de rota; os seguintes voltam `ROUTE_BUDGET` | decidir pela ordem dos comandos, sem relógio |
| D58-03 | um pedido recusado pelo Core também conta nos quatro do `advance` | a busca já foi feita; o que se limita é o custo |
| D58-04 | a migração de longa distância reconta o prazo de retorno de quem está caído a partir do tick 0 | a sessão migrada recomeça no tick 0; sem isso o retorno atrasaria |

## Aprovação posterior (`SRC-133`)

| ID | Estado definitivo | Registro aprovado |
| --- | --- | --- |
| D58-01 | `APPROVED` | `SEARCH_EXHAUSTED` e o fim `exhausted` existem somente no `0.17.0`; o `0.16.0` conserva `NO_ROUTE`/`unreachable`. |
| D58-02 | `APPROVED` | Dentro de um tick, o primeiro pedido de rota prevalece e os seguintes recebem `ROUTE_BUDGET`, sem relógio. |
| D58-03 | `APPROVED` | Pedido recusado pelo Core também consome uma das quatro tentativas do `advance`, pois a busca já ocorreu. |
| D58-04 | `APPROVED` | A condição foi confirmada: a migração preserva a derrota e respeita o renascimento, conserva `Alive=false`, transporta apenas o tempo restante de `Vitals.Revive` ao tick 0 e o teste `A_fallen_hero_keeps_only_the_time_left_to_return` confirma que o renascimento só ocorre após esse prazo. |

## Achados

- As migrações anteriores (`ToTrainer`, `ToMerchant`, `ToTravel`) não recontam o prazo de retorno de um personagem caído: depois de migrar, ele demora mais para voltar. Corrigido só na migração nova; as antigas ficaram como estavam, por não estarem no escopo (`PENDING`).

- No Vale, a posição que mais abre células no primeiro passo alcança 7.840, a 160 do orçamento de 8.000: a folga é pequena e uma mudança de relevo pede nova medição.
- Salvar um segmento quase cheio com o personagem andando leva de 3,4 a 3,7 s, acima do alvo de 2 s do plano; o mesmo acontece no `0.16.0` (3,67 s). Não é deste lote; reduzir é `PENDING`.

Medições e testes: [entrega local](../history/LOT-058-CONSOLIDATION.md).

## Encerramento documental (`SRC-132`)

Auditoria por diff e evidência aprovada: a aceitação, recusa, rota, suspensão e encerramento de viagem continuam no Core; o `ClientHost` apenas limita deterministicamente pedidos de rota e informa `ROUTE_BUDGET`, sem bloquear `cancel`. Contratos `0.17.0` e save `0.16.0` coexistem com os anteriores. A migração explícita de `0.14.0`/`0.15.0` exige slot de destino vazio, preserva o original, cria backup `pre-long-travel` e suspende viagem migrada. Não há mudança funcional no cliente Godot, no supervisor, combate, coleta ou criaturas.

CI economic reproduzível `20261228T135232Z-b298de19`: `PASSED 166/166`, `cached=0`, `ran=166`, `reused=0`, `leftovers=0`, `elapsed_s=2319.3`, `cpu_s=1689.07`, `max_job_mib=394.4`, `max_sup_mib=31.8`, `min_free_mib=6592`. Uma tentativa anterior foi bloqueada pela configuração do ambiente SDK antes de qualquer etapa concluída; o proprietário corrigiu as variáveis e reinicializou exclusivamente o estado da CI.

Ressalvas preservadas: salvar/carregar o segmento andando não atingiu a meta abaixo de dois segundos; otimização de persistência permanece `PENDING / NOT_AUTHORIZED_TO_IMPLEMENT`. O orçamento experimental de 8.000 células chegou a 7.840 no Vale (margem aproximada de 2%) e requer nova medição se a região mudar. O defeito histórico das migrações de personagens caídos segue nas migrações anteriores. `SEARCH_EXHAUSTED` foi exercitado em condições sintéticas; a amostra de 2.411.936 combinações não é prova universal. D58-01–D58-04 estão `APPROVED` conforme `SRC-133`; a condição de D58-04 foi verificada no código e no teste direcionado.

## Fora do escopo (`PENDING / NOT_AUTHORIZED_TO_IMPLEMENT`)

Cliente Godot, controles, marcadores e migração de slots pelo cliente (`LOTE058-B`); busca hierárquica ou em pedaços, regiões maiores que o Vale, rotas entre regiões e viagem automática.

# LOTE058-B — cliente Godot na navegação `0.17.0`

**Publicação posterior (`SRC-138`):** `f6d1ceb1cd629e8a380617aa596d1cd31588a1c3`, tag `v0.1.87-lot058b`. Permanecem históricos a CI `20261228T174810Z-9572936d` `PASSED 167/167`, `leftovers=0`, 1115 checks documentais, aceite geral e D58-05–07 aprovadas. O `source_tree_hash` atual abrangido coincidiu com a execução; a associação histórica do HEAD permanece `UNVERIFIED` e o valor registrado é `ref: refs/he`. Ressalvas preservadas.

**Encerramento posterior (`SRC-136`):** `LOCAL_CONSOLIDATED / HUMAN_ACCEPTANCE_RECORDED / REPRODUCIBLE_CI_PASSED / VERIFIED_WITH_CAVEATS / NOT_COMMITTED`. CI `20261228T174810Z-9572936d` `PASSED 167/167`, `leftovers=0`, e aceite geral “Deu tudo certo”. CI registrou `git_head=ref: refs/he`; HEAD externo `e9617ecbd9fc56622fcf4ae4710516c3e3d70bc9`. Associação histórica `UNVERIFIED`; manifesto e fingerprints recuperados, hash das fontes atuais coincidente. D58-05–07 permanecem `PROPOSED`. O estado inicial abaixo é histórico. [Ressalvas](../history/LOT-058-CONSOLIDATION.md).

**Fonte:** `SRC-135` (pedido de plano e autorização de implementação), 28/12/2026, sobre `e9617ec`. O texto acima sobre o `LOTE058-B` é histórico, anterior a esta autorização.

**Estado:** `IMPLEMENTED_LOCAL / TARGETED_TESTS_PASSED / FULL_CI_PENDING / HUMAN_ACCEPTANCE_PENDING / NOT_COMMITTED`.

## Decisões do proprietário (`APPROVED`)

| Nº | Decisão |
| --- | --- |
| P1 | o cenário padrão de `res://region.tscn` passa a `0.17.0`; o `0.16.0` continua por `--scenario` |
| P2 | slots `long-travel` e `long-travel-autosave`; o F7 procura `travel`, `travel-autosave`, `merchant` e `merchant-autosave`, nesta ordem |
| P3 | a câmera não muda; destino longo pelo minimapa e pelo mapa regional |
| P4 | recusas que o Vale não produz são testadas com cenários temporários de limites menores |
| P5 | `ROUTE_BUDGET` testado com dois pedidos no mesmo tick; o fim `exhausted`, com evento montado no cliente |

Complementos: informar qual slot o F7 usou; permitir `--legacy-slot`; o F9 nunca migra; medir o alcance real do clique; conferir todos os códigos de recusa sem criar códigos nem mudar contratos; preservar a ordem anterior e não reenviar; não tocar o banco de origem da etapa `godot-travel`; não modificar o terreno; preservar Core, host, contratos, saves, fixtures e supervisor; não otimizar a persistência; sem CI integral, commit, tag, push ou reset; sem moradia, propriedades ou outros blocos.

## Códigos de recusa aplicáveis

O plano dizia seis e enumerava cinco. Conferidos no Core e no host, são **sete**:

| Código | Origem | No cliente |
| --- | --- | --- |
| `OUT_OF_RANGE` | Core | X e "destino longe demais" |
| `DESTINATION_BLOCKED` | Core | X e "destino ocupado ou intransitável" |
| `NO_ROUTE` | Core | X e "sem caminho até o destino" |
| `SEARCH_EXHAUSTED` | Core | X "busca no limite"; mensagem "busca no limite: caminho não achado (pode existir)" |
| `NOTHING_TO_RESUME` | Core | só mensagem |
| `ENTITY_DEFEATED` | Core | só mensagem (queda entre o clique e o tick) |
| `ROUTE_BUDGET` | host | só mensagem: "muitos pedidos de rota: peça de novo" |

`UNKNOWN_ENTITY`, `NOT_CONTROLLABLE` e `INVALID_TARGET` não são alcançáveis pelos pedidos deste cliente.

## Interpretações da implementação (`PROPOSED`)

| Nº | Interpretação | Motivo |
| --- | --- | --- |
| D58-05 | no X e nos mapas, `SEARCH_EXHAUSTED` usa o texto curto "busca no limite"; a mensagem leva o texto inteiro | o texto inteiro não cabe nos 192 px do minimapa |
| D58-06 | recusas que não são sobre o ponto clicado (`ROUTE_BUDGET`, `ENTITY_DEFEATED`) não marcam o ponto | um X ali diria que o lugar é o problema |
| D58-07 | a mensagem com o slot de origem do F7 aparece só no `0.17.0` | não mudar a apresentação dos contratos anteriores |

**Aprovação posterior (`SRC-137`):** D58-05, D58-06 e D58-07 estão `APPROVED`. O estado `PROPOSED` acima e em `SRC-135`/`SRC-136` é histórico. O proprietário aceitou a associação histórica do HEAD como `UNVERIFIED`, sem nova CI; preservam-se `git_head=ref: refs/he`, manifesto e fingerprints recuperados, correspondência do hash atual das fontes abrangidas, CI `20261228T174810Z-9572936d` `PASSED 167/167`, `leftovers=0`, aceite geral e ressalvas.

Medições e testes: [evidência do LOTE058-B](../history/LOT-058-CONSOLIDATION.md).
