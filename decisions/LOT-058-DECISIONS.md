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
