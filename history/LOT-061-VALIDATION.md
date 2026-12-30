# LOTE061 — evidências

Fontes `SRC-170` a `SRC-179`. Base `1a1dcc1edbb7380c827548ea2264007728dbe111` (`v0.1.91-lot060b`). Estado: **`LOCAL_CONSOLIDATED / DIRECTED_TESTS_PASSED / HUMAN_ACCEPTANCE_APPROVED / REPRODUCIBLE_CI_PASSED / VERIFIED_WITH_CAVEATS / NOT_COMMITTED`**. Aceites gerais em `SRC-171` e `SRC-172`; CI integral 177/177 auditada em `SRC-177`; commit e tag `PENDING`. [Decisões](../decisions/LOT-061-DECISIONS.md) · [roteiro de aceite](LOT-061-ACCEPTANCE.md).

**Atualização `SRC-179` (30/12/2026):** o lote está **`PUBLISHED / VERIFIED_WITH_CAVEATS`**. `NOT_COMMITTED`, "commit e tag `PENDING`" e "publicação `PENDING`" neste arquivo são históricos.

## Publicação do LOTE061 (conferida por leitura, 30/12/2026, `SRC-179`)

- Commit `fcd0103f27a93af3048f48835a145c13f5c0739d`; `HEAD`, `main` local e `main` remota nesse commit.
- Tag anotada `v0.1.92-lot061` (objeto `1c863e97912f5c3ff69b30c238dac076ef546c62`), local e remota, no mesmo commit.
- CI reproduzível `20261230T115309Z-9ef9a587`, 177/177, executada antes do commit, sobre `HEAD` `1a1dcc1` com as alterações locais.
- O `source_tree_hash` de uma extração do commit publicado (sem conversão de fim de linha) é `0cced62c8bcee9f5861fd945eab36a84899f4e28be7f7b66b2a8d19bde757d1c`, diferente do `cefe0ed2…` da CI. Comparação arquivo a arquivo de `game/` e `toolkit/`: 27 arquivos diferem só no fim de linha (CRLF na árvore de trabalho) e a árvore local tem a mais três `.pyc` antigos, ignorados pelo Git; nenhum outro conteúdo difere. Diferente do LOTE060-B, o hash da CI não se reproduz a partir de uma extração nova.
- Aceite humano (`SRC-171`, `SRC-172`), limites de teste e erros 5 sem causa comprovada continuam como registrados abaixo.
- As alterações documentais posteriores ao commit (`SRC-178` a `SRC-181`) não estão publicadas e aguardam autorização.
- **Pendência técnica futura (`SRC-181`), `PENDING`:** a reprodutibilidade do `source_tree_hash` entre a árvore de trabalho e uma extração do commit. Por ora o algoritmo não muda e os arquivos não são normalizados; qualquer correção exige autorização própria.

## Publicação do LOTE060-B (conferida por leitura, 29/12/2026)

- `HEAD`, `main` e `origin/main` em `1a1dcc1edbb7380c827548ea2264007728dbe111`; árvore limpa antes do lote.
- Tag anotada `v0.1.91-lot060b` (objeto `0c8084db4f1d643664aeb176b75ef1c4ea4eb226`), local e remota, no mesmo commit.
- `source_tree_hash` da árvore publicada `8d487f0a20455e8813068a04b6700559953d5a513e8e9a01b25d9e5db90474c9`, igual ao da CI do lote.

## CI reproduzível e auditoria pós-CI (`SRC-177`, 30/12/2026)

Execução `20261230T115309Z-9ef9a587`, iniciada pelo proprietário: **`PASSED`, 177/177**, `cached=0`, `reused=0`, `HEAD` `1a1dcc1edbb7380c827548ea2264007728dbe111` (`VERIFIED`), perfil Econômico. Soma das etapas 2628,5 s; memória livre mínima 2182 MiB; pico do job 397,3 de 480 MiB; pico do supervisor 32,6 MiB; nenhum processo sobrevivente. Auditoria só por leitura.

| Conferência | Resultado |
| --- | --- |
| `source_tree_hash` `cefe0ed2cc5bb805be9d96e9ec0a4ac29891c9ead0cccdf57f67e91982977f49` | igual ao recalculado na árvore atual |
| Fingerprints de ferramentas, dependências e ambiente | iguais aos recalculados |
| Checkpoints | 177 de 177, selos válidos; 251 saídas declaradas presentes e sem alteração |
| Resultado das etapas | todas aprovadas; código 0 em 122 e código 2 esperado em 55; nenhuma reutilizada ou pulada |
| Objetos | 408, todos com o hash do nome |
| `repro-copy` e `game/` | 770 arquivos em cada, sem diferença |
| Vulnerabilidades | 11 projetos, nenhuma relatada |
| Testes | Core 808, persistência 188, SimLab 53, contenção 61, retomada 15, seletivo 28, validador 53; sem falha |
| Validação independente | contratos 3234/3234 e SimLab 644/644 |
| Fim a fim | interrupção 81/81 e SimLab 72/72 |
| Processos residuais | nenhum `python`, `godot`, `dotnet`, `testhost`, `ping` ou `WerFault` |

### Registros do supervisor

| Classe | Quantidade | Origem |
| --- | --- | --- |
| Recusa esperada | 55 | etapas `headless-rejects-*`, código 2, o esperado |
| Queda provocada de propósito | 3 | `contained-tests` (1 filho, `0xC0000005`), `interruption` (10 mortes do `Rea.SaveTool`), `simlab-end-to-end` (4 do `Rea.SimTool`) |
| Falha simulada, registro interno da etapa 18 | 23 | pisos, limites, leitura, encerramento, privacidade e **os dois erros 5 simulados** (membro do job e descendente) |
| Falha inesperada | **0** | nenhum registro com alocação negada, processo não aberto ou bloqueio fora dos testes |

Os 58 primeiros são os registros externos da execução; os 23 internos vão para pastas temporárias e não se somam a eles.

### Execuções anteriores e reset (`SRC-176`)

- A `FAILED` `20261230T031408Z-6087553e` foi copiada antes dos diagnósticos (abaixo).
- Antes do reset, as cinco execuções aprovadas que ele apagaria (`…b298de19`, `…9572936d`, `…0cdcc8f6`, `…249d375f` e `…49536916`, 15 466 arquivos no total com os ponteiros) foram copiadas para `%USERPROFILE%\REA-private\ci-runs-aprovadas-20261230\`, idênticas às origens (`MANIFEST.sha256`: `82ca1f4fa9990c135f5ae7ec33c1a91e325db01bf7ded0a7d2247d5105ae6546`).
- `ci.ps1 reset -KeepBaseline` foi autorizado e executado. Manteve só a referência `20261229T224241Z-e4e9e37c`, inalterada, e deixou o estado `IDLE`. A opção apaga todas as execuções menos a referência, não só a atual.

### Preservação da execução aprovada (`SRC-178`)

Depois da auditoria, a execução `20261230T115309Z-9ef9a587` foi copiada para o armazenamento privado do proprietário, fora do repositório: a execução completa, os ponteiros de estado da CI, os 58 registros externos do supervisor e os 23 internos da etapa 18. São 3501 arquivos (cerca de 228 MB), listados num manifesto SHA-256 (`MANIFEST.sha256`: `892425121c58e188d81617039fe412abe6e3fb1eb7d9ec8dc399eb6b75a478b5`).

Integridade confirmada: origem e cópia sem divergência, e os 3501 arquivos conferiram com o manifesto na cópia e numa releitura posterior. A referência da CI, que passou a ser esta execução, os registros originais e o repositório não foram alterados pela cópia. A cópia e os registros não são publicados.

### Aceite, testes dirigidos e CI

O lote reúne aceite humano geral (`SRC-171`, `SRC-172`), aprovação de P61-01–P61-08 com testes dirigidos (`SRC-173`) e a CI acima. A CI repetiu as suítes do cliente sem janela, inclusive as de `main.tscn` e `field.tscn`, que os testes locais não tinham rodado. Ela não substitui o aceite humano nem amplia a cobertura.

**Limites que permanecem:** dano durante a ida sem teste dirigido (D61-07); textos de P61-03, ângulo dos pontos (P61-06) e escolha de opção de P61-08 com cobertura parcial ou sem teste; casos montados no próprio teste; o Core não foi levado a encerrar viagem sem caminho ou no limite de busca; desenho, cursor, aparência e perda de foco real só pelo aceite humano, que foi geral, curto e sem resultado por passo. Os erros 5 reais anteriores e o `KeyError: 'reused'` não apareceram nesta execução, que não os explica nem os encerra.

## CI interrompida e correção do teste (`SRC-174` e `SRC-175`, 30/12/2026)

A CI reproduzível `20261230T031408Z-6087553e` terminou `FAILED` em `contained-tests` (etapa 18), com 17 de 177 etapas concluídas. `test_an_access_error_on_a_job_member_is_recorded_with_the_process_data` esperava `job member` e recebeu `descendant python.exe (…) could not be opened (5)`; os outros 60 testes passaram.

**Causa: condição de corrida na simulação do teste.** `Tree._discover` lê primeiro a lista de membros do job e depois o instantâneo dos processos. O teste recusa a abertura de todo processo que não seja a raiz, sem controlar quando o filho nasce. Um filho criado entre as duas leituras aparece só no instantâneo e é recusado como `descendant`. Nos dois caminhos o supervisor bloqueou, como deve. `contained.py` e `test_contained.py` eram idênticos aos de `1a1dcc1`: o LOTE061 não os tinha alterado.

| Antes da correção | Resultado |
| --- | --- |
| Filho forçado a nascer entre as duas leituras | 30 de 30 falhas, com a mensagem da CI |
| Filho forçado a existir antes da primeira | 30 de 30 aprovações |
| Ordem natural, sem supervisor | 9 falhas em 2000 |
| Ordem natural, sob o supervisor econômico | 7 falhas em 600 |

A `REA_SUPERVISOR_LOGS` herdada da sessão de aceite não mostrou relação: o módulo de teste a substitui ao ser importado, e as taxas com ela definida e ausente foram parecidas (5 e 4 em 1000). Ela só definiu onde o supervisor externo gravou o registro da etapa.

**Correção** (só `access_refused`, no caso de membro do job): o instantâneo simulado mostra apenas os processos que a lista do job já devolveu. Asserções, caso de descendente, `contained.py`, limites e política de contenção inalterados.

| Depois da correção | Resultado |
| --- | --- |
| Pior caso forçado, sem e sob o supervisor | 100 de 100 |
| Filho antes da primeira leitura | 20 de 20 |
| Ordem natural, sem e sob o supervisor | 1000 de 1000 |
| Casos de erro 5, `FailClosedTests` e `PidTests`, sem e sob o supervisor | 11 de 11 em cada |
| `test_contained.py` completo sob o supervisor, 3 rodadas | 61 de 61 em cada; pico de 397,1 de 480 MiB |
| Cópia temporária do supervisor que ignora a recusa de um membro do job | o teste corrigido falhou em 20 de 20 |
| `test_ci_resume` e `test_ci_selective` sob o supervisor | 15 e 28, aprovados |
| Plano reproduzível | **177 etapas** (conferidas por `test_ci_resume`) |

A recusa na ordem em que o filho só está no instantâneo continua coberta por `test_an_access_error_on_a_descendant_…` e `test_a_descendant_that_cannot_be_opened_blocks`.

**Não se aplica aos erros 5 reais.** Os bloqueios por erro 5 observados em execuções anteriores (LOTE052, LOTE055 e LOTE060-B) não usaram simulação. Esta causa não é atribuída a eles, que continuam sem causa comprovada.

**Preservação da execução interrompida.** Antes dos novos testes, a execução, os ponteiros de estado, o registro do supervisor da sessão de aceite e os registros temporários do teste que falhou foram copiados para fora do repositório (`%USERPROFILE%\REA-private\lote061-ci-falha-20261230\`), com SHA-256 (`MANIFEST.sha256`: `72cbe7d0531be4b0d760932be46de9e010add837abaf4a54e7f23d4322d6dbfe`). A execução original não foi retomada nem apagada.

A CI integral **não foi repetida** e segue `PENDING`. A correção muda o `source_tree_hash`: a execução `FAILED` não pode ser retomada, e uma nova depende de `reset`, não autorizado. Esse era o estado em `SRC-175`; o `reset` e a nova CI estão na seção acima.

## Testes complementares (`SRC-173`, 30/12/2026)

Só a suíte `npc` mudou (`game/client/npc_autoplay.gd`); nenhum código funcional foi alterado. **771 verificações, 0 divergências** (eram 695), em cerca de 167 s, abaixo do limite de 900 s da etapa. Nenhum defeito funcional apareceu.

| Alvo | O que o teste faz | O que é montado |
| --- | --- | --- |
| P61-02 | Com `click_to_move` desligado, clique real num personagem distante: um aviso, nenhum pedido, intenção, viagem ou conversa | só a opção desligada |
| P61-04 | Item e criatura sob o rastreador e sob o aviso, com o botão esquerdo e o direito: nada é pedido; o mesmo clique sem HUD pede `fetch` ou `target` | o item e a criatura, postos e retirados sem quadro no meio |
| P61-07 | `unreachable` e `exhausted`, perto e longe: perto, `talk` uma vez e sem aviso; longe, um aviso e sem `talk` | a intenção e o evento de fim, entregue ao tratamento de eventos da cena |

O Core não foi levado a encerrar uma viagem sem caminho ou com a busca no limite. A leitura de `Travel.cs` mostra que o evento de fim leva o destino pedido, que é o que o cliente confere.

O plano continua com 177 etapas: nada mudou em `game/tools` desde o encerramento abaixo. As demais suítes do cliente não foram repetidas; a `npc_autoplay.gd` é carregada por todas, e compilou.

Seguem sem teste dirigido ou com cobertura parcial: dano durante a ida (D61-07), os textos de P61-03 por inteiro, o ângulo dos pontos (P61-06) e a escolha de opção em P61-08.

## Encerramento pré-CI (`SRC-172`, 30/12/2026)

| Verificação | Resultado |
| --- | --- |
| Plano reproduzível | **177 etapas** esperadas; o teste do planejador exige esse número no modo reproduzível |
| `test_ci_resume` e `test_ci_selective` | 43 de 43, repetidos no encerramento |
| Validação documental, JSON e `git diff --check` | aprovados |
| Registros da sessão e saves | [conferidos](LOT-061-ACCEPTANCE.md#aceite-da-aproximação-registrado-src-172-30122026); sessão ainda aberta naquele momento |

Nenhum código mudou neste encerramento; as suítes do cliente não foram repetidas. Seguem valendo os limites abaixo: casos montados no próprio teste, casos sem teste dirigido e o que só o aceite humano vê. A CI integral não foi executada. Para executá-la, o jogo precisa estar fechado.

## Revisão de D61-02 (`SRC-171`)

Estado final do código, com o Godot sem janela e sob o supervisor.

| Verificação | Resultado |
| --- | --- |
| Suíte `npc` | 695 verificações, 0 divergências |
| `travel` | 377, 0 divergências (a asserção do clique distante passou a esperar a ida e a conversa) |
| Outras 23 suítes em `region.tscn` | mesmas contagens da tabela abaixo, 0 divergências, 0 erros de script |
| `test_ci_resume` e `test_ci_selective` | 43 de 43 |
| Plano reproduzível | 177 etapas, sem mudança: a revisão só estende a suíte `npc` (cerca de 145 s, limite de 900 s) |
| Roteiro curto de aceite | bloco ensaiado sem janela, em pasta temporária: código 0, save real inalterado, nenhum registro do supervisor |

Casos da suíte `npc`: clique distante real e conversa na chegada, pedida uma vez; mesmo alvo clicado de novo; troca de alvo; `X`, outro destino e tecla de movimento; `T` no caminho; conversa já aberta; inventário; pausa; perda de foco antes e depois da confirmação; salvar, carregar e retomar; viagem suspensa substituída; meio de outra viagem; cenário sem viagem. O primeiro ponto ocupado foi recusado de verdade pelo Core (Mercadora Tessa vista de trás do Artesão Caio) e o segundo serviu.

Montados no próprio teste, sem partir do jogo: derrota (estado alterado em um quadro), resposta perdida (resultado sintético), recusas `NO_ROUTE`, `SEARCH_EXHAUSTED`, `ROUTE_BUDGET` e `OUT_OF_RANGE`, o limite de três pontos, o destino igual ao da viagem em curso e a conferência de alcance na volta.

Sem teste dirigido naquele momento: dano durante a ida (D61-07; o cliente não olha o dano e o Core não cancela a viagem por ele), fim por `unreachable` ou `exhausted` e `click_to_move` desligado. Os dois últimos passaram a ser testados em `SRC-173`; o dano continua sem teste.

Ajuste feito por releitura, antes de qualquer falha observada: se o destino pedido é o da viagem em curso, o Core não emite evento; a intenção passou a ser confirmada também pelo estado.

A primeira execução da suíte revisada não terminou: três nomes novos já existiam nas suítes herdadas, o script não compilou e o jogo ficou aberto. A execução foi encerrada, sem processo restante, e os nomes trocados. Outra divergência foi do teste (faltava um quadro entre a tecla e o tick).

## Verificações de `SRC-170`, antes da revisão

O Godot rodou sem janela, sob o supervisor, com saves, relatórios e cenários gerados em pasta temporária.

| Verificação | Resultado |
| --- | --- |
| Suíte nova `npc` | 373 verificações, 0 divergências |
| Cadeia `merchant` → `travel` → `long-travel` → `crafting` | 223, 368, 292 e 515; 0 divergências |
| `quests`, `ui-foundation`, `minimap`, `region-map` | 155, 220, 308 e 567; 0 divergências |
| `loot`, `drops`, `drops-crowd`, `world`, `gear`, `items`, `abilities` | 72, 93, 116, 58, 138, 110 e 103; 0 divergências |
| `combat`, `trainer`, `vitality`, `journey`, `behaviour` | 70, 189, 71, 157 e 56; 0 divergências |
| `region`, `humanoid`, `creatures`, `region-persistence` | 2147, 159, 327 e 44; 0 divergências |
| Plano reproduzível | 177 etapas; `godot-npc` com banco próprio, conferido pelo validador independente |
| `test_ci_resume` e `test_ci_selective` | 43 de 43 |
| Bloco PowerShell do roteiro | ensaiado sem janela, com a sessão em pasta temporária: duas aberturas com código 0, save real inalterado, nenhum registro do supervisor |

As 25 suítes do cliente em `region.tscn` terminaram com código 0 e sem erro de script. As de `main.tscn` e `field.tscn` não foram rodadas: não usam os arquivos alterados.

## Defeito encontrado e corrigido

A primeira execução da suíte `npc` mostrou o destaque sobre um personagem coberto por uma janela. O destaque dependia só do registro de cursor do Godot, que não existe sem janela do sistema e não muda quando uma janela abre sob o cursor parado. `aim_at` passou a conferir o retângulo das janelas e do diário. O clique em si já ficava na janela.

As outras divergências das primeiras execuções eram da própria suíte e foram corrigidas nela: em 1152×648 a oficina cobria a Mercadora Tessa (os vizinhos passaram a ser testados em 1920×1080), um trajeto de 0,85 m terminava antes da conferência do destino e o Batedor ficava fora da vista ou sob o rastreador (o clique distante passou a ser feito de um ponto intermediário).

## Antes de haver memória disponível

A memória livre do host ficou entre 1,2 e 1,6 GB, abaixo do piso de 2048 MiB do supervisor; o piso não foi contornado e as execuções esperaram. Nesse intervalo, 2 dos 43 testes da CI devolveram `PAUSED` (76) pelo mesmo piso e passaram com memória simulada; a repetição sem simulação passou os 43.

## Verificações não executadas

Os testes automáticos não rodam em janela: o desenho do anel, o cursor de mão, o registro de cursor do Godot, a aparência do avental e do martelo e a perda de foco real (`Alt+Tab`) dependem do aceite humano. Os dois aceites foram gerais, sem resultado por passo, com os limites registrados no [roteiro](LOT-061-ACCEPTANCE.md). A CI integral foi executada depois (`SRC-177`), sem cobrir esses pontos.

## Registro de alterações por ferramenta

- **Publicação e direções conceituais (`SRC-179`), por ferramentas de edição:** só documentação fora de `game/`. A extração do commit publicado, usada na comparação, foi gravada fora do repositório, pelo shell. Nenhum gerador rodou.
- **Preservação da execução aprovada (`SRC-178`):** a cópia e o manifesto foram gravados fora do repositório, por script; o registro no repositório, por ferramentas de edição.
- **Auditoria e consolidação (`SRC-177`), por ferramentas de edição:** só documentação fora de `game/`. Sondas de leitura e cópias foram gravadas fora do repositório, pelo shell. Nenhum gerador rodou.

- **Correção do teste (`SRC-175`), por ferramentas de edição:** `game/tools/test_contained.py` e a documentação. Sondas, cópia alterada do supervisor, registros e a cópia da execução foram gravados fora do repositório, em parte pelo shell. Nenhum gerador rodou.
- **Revisão (`SRC-171`), por ferramentas de edição:** `game/client/npc_approach.gd` (novo), `region.gd`, `travel_layer.gd`, `npc_autoplay.gd`, `travel_autoplay.gd`, `game/README.md` e a documentação.
- **Ferramentas de edição de arquivo (`SRC-170`):** `game/client/npc_picker.gd` e `npc_autoplay.gd` (novos); `region.gd`, `quest_layer.gd`, `travel_layer.gd`, `map_canvas.gd`, `region_map.gd`, `npc-looks.json`, `long_travel_autoplay.gd`; `game/tools/ci_resume.py`, `test_ci_resume.py`, `test_ci_selective.py`; `game/README.md` e a documentação.
- **Geradores do projeto:** nenhum gravou arquivo versionado. `test_drops.py`, `test_world.py` e `test_region.py` gravaram cenários e bancos só na pasta temporária.
- **Shell:** nenhuma gravação em arquivo versionado; scripts de execução, logs e bancos ficaram em pasta temporária.

`long_travel_autoplay.gd` não estava na lista prevista: usava a função de clique em personagem que deixou `travel_layer.gd` e passou a usar `aim_at`.

Os arquivos novos gravados pela ferramenta de edição estão com CRLF na árvore de trabalho, como cerca de vinte arquivos anteriores de `game/`; o `.gitattributes` de `game/` os normaliza para LF no commit. O `source_tree_hash` da árvore local pode, por isso, diferir do de uma cópia recém-extraída.
