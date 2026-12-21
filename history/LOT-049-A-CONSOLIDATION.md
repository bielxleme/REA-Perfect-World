# LOTE-049-A — NPCs, diálogos e missões

**Estado:** `LOCAL_CONSOLIDATED / HUMAN_ACCEPTANCE_PENDING`
**Base:** `2107c7d` (tag `v0.1.73-lot048c`). Tag nova: `v0.1.74-lot049a` (anotada, local). Sem push.
**Fonte:** `SRC-075`, autorização do proprietário (20/12/2026). O LOTE-049 não tinha divisão registrada; o proprietário escolheu um sublote único, 049-A completo.
**Parâmetros e valores:** `EXPERIMENTAL`.
**Decisões:** [LOTE-049-A](../decisions/LOT-049-A-DECISIONS.md).

## Escopo e resultado

| Pedido | Resultado |
|---|---|
| NPCs configuráveis: identidade, posição, aparência e funções | bloco `lore.npcs` do cenário `0.12.0`; `roles` em lista (`dialogue`, `quests`), aberta a funções futuras; posição validada pelo Core e bloqueio de movimento |
| Interação condicionada à proximidade | alcance `range` em 3D conferido pelo Core (`OUT_OF_RANGE`); conversa fecha ao afastar ou cair |
| Diálogos por dados, com condições, requisitos e consequências no Core | nós, opções com `level`/`quest`/`item` e consequências `accept`/`deliver`/`claim`, aplicadas em ordem; recusa não muda nada |
| Estados de disponibilidade, aceitação, progresso, conclusão, entrega e abandono | `locked`/`available`/`ready` derivados; `active`/`pending`/`done` no diário; `abandon` zera o progresso |
| Objetivos de interação, combate e coleta | `interact`, `defeat` (golpe final) e `collect` (bolsa, consumida uma vez na entrega) |
| Recompensas pelos sistemas existentes, sem duplicação ou perda | XP por `Battle.Award`, Ouro no limite existente, itens por `Looting.Fit`; tudo ou nada |
| Inventário cheio: recompensa guardada, sem pagamento parcial ou repetido | `reward-withheld` e estado `pending`; `claim` paga uma vez, pelo diário ou pelo NPC |
| Persistência e migração segura | diário no save `0.11.0`, conferido ao carregar; `MigrateToQuests` do `0.10.0` com backup; versões anteriores aceitas |
| Conteúdo original no Vale | Guardiã Ilda, Batedor Bento e três missões (`client/region-quests-scenario.json`) |
| Interface original | NPCs com o humanoide e paletas próprias, nome, sinais `!`/`?`/`…`, aviso "T — falar", painel de diálogo e diário (`J`) |

**Não alterado:** comércio, fabricação, profissões, recompensas diárias e classes, que continuam fora; movimento, câmera, combate, habilidades, inventário, coleta e drops persistentes. As regras dos contratos `0.1.0`–`0.11.0` e saves `0.1.0`–`0.10.0` não mudaram.

## Arquivos

| Arquivo | Papel |
|---|---|
| `src/Rea.Core/Rpg/Journal.cs` | diário por personagem (missões, progresso, conversa), com igualdade por valor |
| `src/Rea.Core/Spatial/Quests.cs` | NPCs, diálogos, missões: carga e validação, comandos, progresso, entrega, pagamento e resgate |
| `src/Rea.Core/Rpg/Battle.cs`, `Rpg/Model.cs`, `Spatial/{Field,Combat,Ground,Model}.cs` | `Award` reaproveitado; códigos de recusa; ligação das regras ao tick; NPCs bloqueiam o chão |
| `src/Rea.Contracts/{ScenarioCodecV2,ScenarioCodecV3,ResultCodecV2,ResultCodecV3,SaveCodecV2,SpatialMigration}.cs` | contratos `0.12.0`, save `0.11.0`, migração do mundo persistente |
| `src/Rea.Persistence/SaveStore.cs` | `MigrateToQuests` (backup `pre-quests`) |
| `src/Rea.ClientHost/{Program,SpatialHost}.cs` | eventos novos; estado `lore` (NPCs, sinais, conversa, diário); F7 e `SAVE_NEEDS_MIGRATION` |
| `contracts/{scenario,result,client-response}-0.12.schema.json`, `contracts/save-0.11.schema.json` | esquemas novos, derivados por `tools/derive_contracts_0_12.py` |
| `client/quest_layer.gd`, `client/npc-looks.json`, `client/region.gd` | NPCs, sinais, aviso, conversa e diário; slot `quests`, F7 a partir do `world` |
| `client/quests_autoplay.gd`, `client/region-quests-scenario.json` | suíte Godot `quests`; cenário padrão da região |
| `tools/make_region.py`, `tools/make_fixtures.py`, `fixtures/` | conteúdo do Vale; fixture `quests-fight`, 16 inválidas e índice |
| `tools/validate_quests.py`, `tools/validate_contracts.py`, `tools/validate_loot.py`, `tools/test_validate_contracts.py` | replay independente do `0.12.0` e testes de adulteração |
| `tools/test_quests.py`, `tools/ci.py` | ponta a ponta com o host real; passos `quests-end-to-end` e `godot-quests` |
| `tests/Rea.Core.Tests/QuestTests.cs`, `tests/Rea.Persistence.Tests/QuestSaveTests.cs`, `TerrainTests.cs` | testes do Core, dos saves e do golden |

## Validação

| Verificação | Resultado |
|---|---|
| Core (`Rea.Core.Tests`) | 538 testes, 0 falhas (30 novos em `QuestTests`): recusas, fluxo completo com pagamento único, interação andando, fim por distância, inventário cheio com resgate, limite de Ouro, abandono, bloqueio pelos NPCs, saves, diário adulterado (6 casos), lore inválida (12 casos), determinismo e migração |
| Persistência (`Rea.Persistence.Tests`) | 142 testes, 0 falhas (3 novos): save e carga com o diário, segmento novo, migração com backup e conflito, recusas `SAVE_OTHER_SCENARIO` e `SAVE_ALREADY_QUESTS` |
| Fixtures | `quests-fight` válida com golden; 16 inválidas (5 de esquema, 1 do `0.11.0` sem os comandos novos, 4 de definição e 6 de regra), cada uma com o código e o caminho esperados |
| Validador independente | replay em Python do golden, dos saves e da migração; 6 adulterações detectadas (recompensa maior, recompensa sumida, segunda entrega, progresso sem derrota, diário que esquece, NPC fora do alcance) |
| Ponta a ponta (`tools/test_quests.py`) | jornada no Vale pelo host real: aceite, recusas, entrega única, abandono; três processos iguais; replay no Headless; saves em três momentos; migração com backup e diário vazio |
| Suíte Godot `quests` | 79 verificações, 0 divergências: NPCs no lugar do Core, nome e sinais, aviso, conversa por teclas sem disparar habilidades, diário, entrega única, Esc, salvar, reiniciar e carregar, F7 em cadeia |
| CI reproduzível | PASS, 114 etapas (ver abaixo) |

## CI reproduzível

Resultado final: **PASS**, 114 etapas, entre elas `quests-end-to-end`, `godot-quests` e `headless-quests-fight`. O build é reproduzível a partir de dois diretórios. A validação independente passou nas 1.677 verificações, cobrindo goldens, saves, migrações e bancos da interface. Perfil Econômico preservado, sem reduzir nenhum limite; memória livre acima do piso durante toda a execução.

Uma tentativa anterior, no mesmo dia e com o mesmo código, **falhou** na etapa `godot-field-spatial` (cliente de `field.tscn`, que este lote não altera). A causa foi um limite de tempo: o p95 da resposta visual com IPC de 0 ms deu 50,2 ms, contra o limite de 50,0 ms, com a máquina sob a carga da CI. Sozinha, a mesma suíte passou duas vezes (452 verificações, 0 divergências), e a CI completa repetida passou. O limite não foi alterado. Fica registrado como sensibilidade de tempo do ambiente.

## Procedência

Implementação própria; **nada baixado, instalado ou importado**. GOV-005 reaproveitada: o humanoide, os validadores, as suítes e os geradores existentes foram estendidos, e nenhuma ferramenta nova foi desenvolvida. Textos, nomes e paletas são originais.

## R1 — aviso legível e clique nas opções (sobre `d43b56b`)

Parecer humano do 049-A: satisfatório, com duas ressalvas e evidências visuais do proprietário: o aviso para falar com `T` sobreposto à barra de habilidades; as opções do diálogo respondiam às teclas, mas não ao clique.

- **Aviso e conversa:** antes ficavam a distâncias fixas do fundo. Agora `client/quest_layer.gd` os posiciona centrados 8 px acima da barra de habilidades (`region.gd` informa a barra), recalculando a cada quadro porque a barra cresce com a conjuração. Sem barra, ficam a 120 px do fundo. O diário rola antes de alcançar a barra, o aviso ou a conversa, e as missões concluídas ocupam uma linha.
- **Clique:** a cada estado do Core os botões eram apagados e recriados. Com um estado chegando entre o pressionar e o soltar, o botão pressionado já não existia e o clique se perdia; as teclas não dependiam dele. Agora a conversa e o diário (`Abandonar`, `Resgatar recompensa`) só são refeitos quando o conteúdo muda. Os painéis param o mouse: um clique sobre eles não chega à escolha de alvo, ao ataque nem à coleta.
- **Testes** (suíte Godot `quests`, 155 verificações, 0 divergências): cliques enviados pelo viewport, com dois ticks do Core entre pressionar e soltar, em `report`, `ask-slimes`, `accept-slimes` e `Abandonar`. A cada clique se confere que só o pedido esperado saiu (contagem de comandos da cena): nenhum alvo, ataque, habilidade ou coleta. Clique no fundo dos painéis não pede nada. Um estado igual não refaz os botões. `1`–`6` e Esc seguem testados. Aviso, conversa e diário ficam dentro da janela, fora da barra e sem se cobrir em 1152×648, 1920×1080, 1280×720, 1024×576 e 800×600. Suíte `abilities` sem divergências (103). Validação independente do banco da interface: 415/415. Validação documental.

Sem alteração de Core, contratos, saves, missões ou recompensas. A CI reproduzível completa não foi repetida: só testes direcionados. Tag não movida. Aceite humano do R1 **pendente**. Limitação: a legibilidade foi conferida por geometria em modo headless, não por imagens; tamanhos menores que 800×600 não foram verificados; a conversa não é afastada do painel do alvo, no topo.

## Limitações

Ver [as limitações das decisões](../decisions/LOT-049-A-DECISIONS.md#limitações-conhecidas):

- caminho das criaturas sem desvio dos NPCs;
- estado de missões do primeiro personagem;
- derrota conta só para o golpe final;
- coleta só da bolsa;
- várias derrotas no mesmo tick não exercitadas no replay;
- NPCs parados;
- o mesmo sinal para quem deu e quem recebe uma missão em andamento;
- textos sem localização;
- abandono zera o progresso.

## Aceite humano

Roteiro NQ01–NQ14 em [decisões](../decisions/LOT-049-A-DECISIONS.md#roteiro-de-aceite-humano-cliente-com-janela). Resultado: **pendente**.
