# LOTE055 — navegação inteligente

**Fonte:** `SRC-111` (decisões NAV-01–NAV-12 e autorização de implementação do `LOTE055-A`, pelo proprietário), 26/12/2026, sobre `9754b6e86b6ef7b8f56a8d54fbc50e9812ee61f4` (`v0.1.81-lot054`, publicação confirmada).
**Estado do `LOTE055-A`:** `LOCAL_CONSOLIDATED / REPRODUCIBLE_CI_PASSED / VERIFIED_WITH_CAVEATS / HUMAN_ACCEPTANCE_PENDING / NOT_COMMITTED`.

## Decisões conceituais

As doze decisões são `APPROVED` no escopo conceitual. A coluna da direita diz o que o `LOTE055-A` implementou; aprovação não é implementação.

| ID | Decisão | No `LOTE055-A` |
|---|---|---|
| NAV-01 | Movimentação híbrida por teclado, terreno, minimapa e mapa mundial, com modalidades configuráveis | Só o comando do Game Core (`move-to`); nenhuma entrada de interface |
| NAV-02 | Controle manual prioritário; novo destino válido substitui o anterior; destino inválido preserva a ordem anterior; câmera e consulta de interfaces não interrompem a viagem | Implementado no Core; câmera e interfaces não enviam comandos ao Core |
| NAV-03 | Aproximação contextual para NPCs, objetos e coleta; selecionar criatura não inicia ataque. Expansão das interações é futura | Seleção não ataca nem interrompe; a aproximação de coleta já existente foi preservada; nenhuma interação nova |
| NAV-04 | Dano não cancela por padrão (interrupção configurável no futuro); ataque e habilidades substituem o percurso; derrota cancela; efeitos incapacitantes suspendem quando aplicável | Implementado, menos a configuração e a suspensão por incapacitação (o jogo ainda não tem esse efeito: `PENDING`) |
| NAV-05 | Recálculo adaptativo, detecção de travamento, tentativas limitadas, reutilização de percursos válidos e determinismo | Implementado |
| NAV-06 | Orientação por missões, níveis de assistência e integração futura com o assistente de builds, sem spoilers indevidos | Não implementado |
| NAV-07 | Viagens longas por navegação local e regional segmentada, respeitando acessos e capacidades; limites atuais experimentais | Só o trecho local, de um segmento, até 30 m |
| NAV-08 | Indicadores visuais configuráveis, apresentação intermediária como padrão, cor acompanhada de símbolo e texto | Não implementado |
| NAV-09 | Trajetos rápidos, seguros e equilibrados (padrão: equilibrado), com análise de riscos conhecidos | Não implementado; a rota é a da grade existente |
| NAV-10 | Navegação e bot oficial compartilham infraestrutura, com responsabilidades e autorizações separadas | Reutiliza `Navigation.Next`; nenhum bot. Bot com o jogo fechado segue `PENDING` |
| NAV-11 | Estado da viagem persistido, revalidado e confirmado antes de retomar (padrão); preferências futuras; nenhuma progressão com o jogo fechado | Implementado, menos as preferências |
| NAV-12 | Entradas contextuais e remapeáveis; prioridade de modais, interfaces, objetos, personagens e terreno; clique curto distinto do arraste de câmera (futuro) | Não implementado |

Diário de missões, planejador de viagens e telas de configuração discutidos são **referências visuais aprovadas**, não interfaces implementadas. As imagens não foram anexadas ao repositório.

## O que o `LOTE055-A` entrega

- Comandos `move-to` (x, y) e `resume-travel`, e o estado de viagem de cada personagem, executados pelo Game Core.
- Bloco `travel` no cenário, com o alcance (`range`, até 30 m) e o limite de busca (`search`, até 4.000 células). Os dois tetos são `EXPERIMENTAL`.
- Recusas, na ordem: fora do mundo (`DESTINATION_BLOCKED`), além do alcance (`OUT_OF_RANGE`), terreno, entidade viva ou NPC no ponto (`DESTINATION_BLOCKED`) e sem rota (`NO_ROUTE`); `resume-travel` sem viagem suspensa dá `NOTHING_TO_RESUME`. Recusa não muda o estado.
- Eventos `travel-started` e `travel-ended` (`arrived`, `cancelled`, `unreachable`); no protocolo do cliente, também `travelheld`, com o motivo quando o destino deixou de servir.
- Contratos `rea.scenario`, `rea.result` e `rea.client` `0.16.0` e `rea.save` `0.15.0`, confirmado pela auditoria (o estado da viagem faz parte do estado salvo). Versões anteriores preservadas; migração explícita de `0.14.0` com backup `pre-travel`.
- Validador independente `validate_travel.py`, testes do Core, de persistência e de ponta a ponta, fixtures válidas e inválidas, e 11 etapas novas na CI (total `155`).

## Interpretações desta implementação (`PROPOSED`)

1. Encerram a viagem: ataque, habilidade, coleta com caminhada, `steer`, `stop`, `jump` e `cancel`. Não encerram: selecionar alvo, conversar, usar item, coleta imediata e receber dano.
2. Repetir o destino em andamento não faz nada; um novo destino substitui o anterior sem emitir `travel-ended`.
3. Só personagens viajam; criaturas continuam com o próprio comportamento.
4. O personagem chega quando está, em cada eixo, a até 0,06 m ou três quartos do passo de um tick (o que for maior).
5. A cada 0,2 s o travamento é conferido; na segunda falha a rota é recalculada e na quinta a viagem termina em `unreachable`.
6. Carregar um jogo restaura o estado como foi salvo; o host do cliente suspende as viagens em um novo segmento. `resume-travel` revalida o destino; `cancel` descarta. A revalidação no carregamento só avisa: não apaga o destino.
7. A derrota apaga a viagem sem evento próprio, como já acontece com ordem de ataque e coleta.
8. Selecionar `move-to` durante um ataque cancela o ataque pelas regras existentes.

## Desvios do planejamento

- A mitigação "no máximo uma validação de destino por tick" **não foi implementada**. Medido nesta máquina, com o cenário do Vale: uma recusa por falta de rota custa em geral 5–15 ms, com picos de cerca de 50 ms (um tick tem 33 ms), e a primeira num processo recém-aberto cerca de 0,4 s.
- O bloco `travel` do cenário não constava do plano: foi a forma de manter os limites experimentais como dado, com teto no Core.

## Limitações e pendências

- A grade de rota de 0,5 m pode não achar passagem em corredores de cerca de 1 m para um corpo de 0,3 m de raio (visto no pátio da fixture, entre a rampa e a parede). Comportamento herdado da navegação das criaturas, não alterado.
- Destinos além de 30 m, ou cuja rota exija mais de 4.000 células, são recusados; não há segmentação.
- `LOTE055-B` (não iniciado): clique no terreno, marcadores e suíte Godot. A predição do cliente (`prediction.gd`) só considera ataque e coleta como movimento conduzido pelo Core; terá de considerar a viagem, ou enviará `stop` e a cancelará.
- Minimapa, mapa mundial, rotas entre regiões, orientação por missões, riscos, voo, montarias, teletransporte, bot e configurações: sem autorização.
- Não há aceite humano visual de clique; pertence ao LOTE055-B. CI futura multinível/otimização e supervisor seguem `PENDING / NOT_AUTHORIZED_TO_IMPLEMENT`.

## Evidência reproduzível e encerramento (`SRC-112`)

`20261227T025302Z-10f41f7c`: `PASSED 155/155`, reproduzível/economic, `cached=0`, `ran=155`, `reused=0`, `elapsed_s=2206.7`, `cpu_s=1824.71`, `min_free=4967MiB`, `max_job=399.3MiB`, `max_sup=34.3MiB`, `leftovers=0`, base `9754b6e86b6e`. Sem divergência funcional comprovada nesta auditoria; ressalvas de rota, grade, prediction e efeitos incapacitantes permanecem.

## Validação direcionada (`LOTE055-A`)

Build `Release` com 0 avisos e 0 erros; `Rea.Core.Tests` 710, `Rea.Persistence.Tests` 162 e `Rea.SimLab.Tests` 53, sem falhas; `validate_contracts.py` 551/551; `test_validate_contracts.py` 41/41; `test_ci_resume.py` 11/11; `test_ci_selective.py` 27/27; `test_travel.py`, `test_client.py`, `test_merchant.py`, `test_trainer.py`, `test_vitality.py`, `test_quests.py`, `test_world.py` e `test_interruption.py` aprovados; os 20 resultados de referência idênticos byte a byte e as 162 recusas semânticas com o mesmo código. Nenhuma suíte Godot foi executada.

## Publicação do `LOTE055-A` (anexo de 27/12/2026)

Publicado em `be95d5bcaa14f81b6dfa47bbf3d1372666110dbd`, tag `v0.1.82-lot055a`; conferido no início do `LOTE055-B` (`HEAD`, tag e `origin` iguais, árvore limpa). A CI do proprietário é a de `SRC-112`. O `NOT_COMMITTED` no alto deste registro é histórico.

# LOTE055-B — navegação autoritativa no cliente Godot

**Fonte:** `SRC-114` (autorização de implementação do `LOTE055-B` pelo proprietário), 27/12/2026, sobre `be95d5b`.

**Publicação do `LOTE055-B` (anexo de 27/12/2026, `SRC-120`):** publicado em `d6770a41edf224b5a5deea3045c37db581cf35dd`, tag anotada `v0.1.83-lot055b`, conferidos em `origin` (`main` e a tag). A CI do proprietário é a `20261227T072323Z-ad59c7ae`. Os estados com `NOT_COMMITTED` neste registro são anteriores à publicação e ficam preservados como histórico.

**Encerramento (`SRC-119`):** `LOCAL_CONSOLIDATED / HUMAN_ACCEPTANCE_RECORDED / REPRODUCIBLE_CI_PASSED / VERIFIED_WITH_CAVEATS / NOT_COMMITTED`. A CI `20261227T072323Z-ad59c7ae` passou `156/156`, com `leftovers=0`. A reprodução histórica de `0.15.0` limita-se ao carregamento; após abrir segmento, só as regras atuais valem.
**Estado:** `IMPLEMENTED_LOCAL / TARGETED_TESTS_PASSED / FULL_CI_PENDING / HUMAN_ACCEPTANCE_PENDING / NOT_COMMITTED`.

## Escopo implementado

- Clique no chão → ponto do terreno por um raio calculado sobre as superfícies e o piso que o Core entregou (`client/travel_layer.gd`); não usa a física nem a arte do Godot. Quem valida o destino é o Core.
- `move-to` e `resume-travel`, troca de destino e cancelamentos pelas regras do Core. O cliente não procura caminho.
- Marcador do destino aceito (anel e seta), da viagem suspensa (anel, barras de pausa e "suspensa"), recusa em X com o motivo em texto, linhas no HUD e janela "Viagem suspensa" sobre a fundação do `LOTE054`.
- `client/prediction.gd`: repete o rumo até o ponto de rota publicado pelo Core; nada é previsto antes da confirmação, e a falta de tecla não vira `stop` durante a viagem.
- `client/controls.json`: `movement.click_to_move`, `movement.click_spacing_ticks`, `keys.resume`.
- Cenário `client/region-travel-scenario.json` (`0.16.0`, gerado por `tools/make_region.py`) como padrão de `region.tscn`; slot `travel`, autosave `travel-autosave`, F7 a partir de `merchant` ou `merchant-autosave`.
- Etapa `godot-travel` na CI (total `156`), semeada com o banco da suíte `merchant`.

Core, host, contratos, formato de save e validadores: inalterados. NAV-02, NAV-04, NAV-11 passam a ter interface; NAV-08 e NAV-12 só no recorte acima (sem configuração de indicadores, remapeamento em tela nem clique curto distinto do arraste).

## Interpretações (`PROPOSED`)

1. Prioridade do clique: modal, janelas e HUD (barra de habilidades, painel do alvo, barras, rastreador), item no chão, criatura (só seleciona), NPC (só avisa para chegar perto; não há aproximação) e chão.
2. Anda-se com o botão esquerdo; com a câmera no esquerdo, com o direito.
3. `Y` retoma e `X` (cancelar) descarta a viagem suspensa; fechar a janela não descarta.
4. No máximo um pedido de rota em trânsito e um a cada 6 ticks, vencendo o último clique; uma ordem posterior (ataque, habilidade, coleta, salto, cancelar, tecla de movimento) descarta o destino ainda não enviado.
5. Teclas já seguradas no clique não cancelam a viagem, nem ao serem soltas; uma tecla nova vence; recusado o destino, a caminhada manual continua.

## Proteção de processamento e desempenho

A proteção é **só do cliente**: o Core e o host continuam aceitando até 32 comandos num tick, sem limite de validações de rota. Medido nesta máquina em 27/12/2026, no host real com o cenário do Vale (ida e volta do pedido, com a serialização do estado; um tick tem 33 ms):

| Caso | n | Mediana | p95 | Máximo |
|---|---|---|---|---|
| Primeira busca, processo novo, destino em linha reta | 7 | 23 ms | 28 ms | 28 ms |
| Primeira busca, processo novo, contornando a pedra | 7 | 93 ms | 96 ms | 100 ms |
| Primeira busca, processo novo, sem rota | 7 | 497 ms | 570 ms | 598 ms |
| Tick sem comando | 100 | 0,5 ms | 1,0 ms | 6,9 ms |
| Buscas seguintes, destino acessível | 100 | 0,7 ms | 6,6 ms | 62 ms |
| Buscas seguintes, sem rota | 60 | 4,3 ms | 6,4 ms | 145 ms |
| Destino ocupado ou fora do alcance | 60 cada | 0,3 ms | 0,5 ms | 1,4 ms |
| Mesmo destino repetido | 100 | 0,4 ms | 0,6 ms | 0,7 ms |
| Tick durante uma viagem | 28 | 0,4 ms | 0,6 ms | 0,6 ms |
| 1 / 8 / 32 ordens sem rota no mesmo tick | 10 cada | 6,6 / 49 / 197 ms | 7,5 / 54 / 201 ms | 25 / 58 / 208 ms |

No cliente: 20 cliques no mesmo instante viram 2 pedidos; um clique por tick durante 90 ticks vira 13. **Os picos registrados no `LOTE055-A` não foram resolvidos:** a primeira recusa em processo novo continua perto de meio segundo, há máximos acima de um tick, e a causa desses máximos não foi investigada. O cliente só limita a frequência.

## Previsão

Na suíte `travel`, com o relógio do motor (3 viagens, 85 respostas): 6 correções, mediana 0,19 m e máximo 0,38 m, somem em 317 ms (mediana) e 350 ms (máximo). Depois de aceita, num contorno com 3 pontos de rota: 2 correções, até 0,39 m. São esperadas — o cliente não prevê antes da confirmação nem conhece o ponto de rota seguinte — e aparecem como um deslizamento no começo e nas curvas. Divergências fora da condução do Core: 0.

## Limitações e pendências

- **Ponto de retorno (`PENDING`, achado neste lote).** O ponto seguro do Vale `(10,6; 43,4)` encosta num objeto de 0,41 m; o herói volta da derrota em cima dele, e como a rota não desce mais que um degrau (0,30 m), o Core recusa `NO_ROUTE` para qualquer destino até ele descer andando pelas teclas. Confirmado no host e na suíte. O mesmo vale para quem subir saltando num objeto desse tipo. Não corrigido: exige mudar a navegação ou os dados do cenário (e a regra de migração).
- A grade de 0,5 m em corredores de cerca de 1 m segue como no `LOTE055-A`.
- O clique acerta o que está à vista: o chão encoberto por uma pedra ou árvore alta exige girar a câmera.
- A janela "Viagem suspensa" pode cobrir o marcador; ela se arrasta.
- A primeira linha da ajuda do rodapé já passava da largura de 1152 px antes deste lote; não foi redesenhada.
- Minimapa, mapa, planejador, bot, voo, natação e incapacitação: fora do escopo.

## Propostas que dependem de aprovação

1. **Limite por tick no Core ou no host** (por exemplo, uma validação de rota por personagem por tick, recusando as demais): muda a semântica do contrato e a reprodução de comandos.
2. **Ponto de retorno:** (a) a viagem partir da altura sob o centro do corpo, e não sob o raio (muda a navegação, só para a viagem); ou (b) afastar o ponto seguro ou o objeto nos dados (novo cenário e regra de migração).
3. **Primeira busca cara:** aquecer a busca quando o host abre, sem mudar o resultado; precisa de medição própria.

## Validação dirigida (`LOTE055-B`)

27/12/2026, com os argumentos, sementes e limites das etapas da CI, por um script temporário fora do repositório; **não é a CI** (sem estado, reuso nem reprodutibilidade). 45 etapas aprovadas, sem falhas:

- suítes Godot, todas com 0 divergências: `travel` 350 verificações, `merchant` 223, `ui-foundation` 220, `trainer` 189, `journey` 157, `quests` 155, `gear` 138, `drops-crowd` 116, `items` 110, `abilities` 103, `drops` 93, `loot` 72, `vitality` 71, `combat` 70, `world` 58, `behaviour` 56, além das de grade (`main`), campo, terreno, região, humanoide e criaturas e das conferências `*-godot-check`;
- `ci-resume-tests`, `ci-selective-tests`, `validator-tests`, `interruption` e as etapas `client`, `spatial`, `terrain`, `region`, `drops`, `world` e `travel` de ponta a ponta;
- validador independente sobre os 36 resultados presentes dos 142 da lista (incluem o banco da suíte `travel`): 1457/1457;
- `validate-docs.mjs` aprovado.

Não executados: build, `Rea.*.Tests`, recusas e demais etapas do Core, que este lote não alterou.

A suíte `travel` também rodou com janela e `--shots` (renderer Compatibility, RTX 4050), com as imagens conferidas. Essa execução foi direta no Godot: sob o `contained.py`, o job passou dos 480 MiB na primeira compilação de shader do marcador e o processo caiu (pico de 485 MiB). Sem janela, como na CI, o pico é de cerca de 180 MiB.

## Roteiro de aceite humano

Rodar `godot --path game/client res://region.tscn` (com `REA_DOTNET`).

1. Clicar no chão perto do acampamento: marcador, caminhada, "Chegou ao destino".
2. Clicar além de uma pedra: o personagem contorna.
3. Clicar no alto da pedra e muito longe (mais de 30 m): X e texto; a viagem em curso continua.
4. Trocar de destino andando; cancelar com `X`, WASD, `E` e `Espaço` sobre um alvo.
5. Clicar numa criatura (só seleciona), num item (busca) e num NPC (aviso).
6. Abrir inventário, loja, conversa e a confirmação do `R`: cliques não atravessam.
7. Girar a câmera, mudar o zoom e clicar numa encosta.
8. `F5` durante a viagem e `F9`: marcador de pausa e janela; `Y` retoma, `X` descarta.
9. Clicar várias vezes seguidas: vale o último destino.
10. Ser derrotado: a viagem acaba; de volta, o clique é recusado até descer andando (limitação acima). Dizer se é aceitável.
11. Com um save da mercadora e sem save em `travel`: `F7` converte, `F9` carrega.
12. Dizer se o deslizamento no começo e nas curvas incomoda.

# LOTE055-B-R1 — navegação depois da derrota

**Fonte:** `SRC-115` (autorização do proprietário, restrita à correção da navegação após derrota, com prioridade para a opção A), 27/12/2026, sobre `be95d5b` e a árvore local do `LOTE055-B`.
**Estado:** `IMPLEMENTED_LOCAL / TARGETED_TESTS_PASSED / FULL_CI_PENDING / HUMAN_ACCEPTANCE_PENDING / NOT_COMMITTED`.

Este anexo substitui, no registro do `LOTE055-B`: a limitação "Ponto de retorno", a proposta 2, a frase "Core e validadores: inalterados", o passo 10 do roteiro de aceite e a explicação da falha do `contained.py`. Os textos anteriores ficam como histórico.

## Causa confirmada

O corpo é um quadrado de 0,60 m e sua altura é a da superfície mais alta sob qualquer parte dele. No ponto de retorno `(10,6; 43,4)`, 15 cm da base ficam sobre um objeto de 0,411 m: o centro está sobre o chão, mas o corpo fica a 0,411 m. A rota partia dessa altura e não desce mais que um degrau (0,30 m); como toda saída desce cerca de 0,40 m, a resposta era `NO_ROUTE` para qualquer destino no chão. O movimento manual não tem essa restrição: anda-se para fora e a gravidade faz o resto.

Reproduzido antes da correção: 7 testes do Core com `NO_ROUTE` e, com processos reais, a derrota pelo golem seguida de `move-to`. O mesmo roteiro falha no host anterior e passa no atual.

## Correção (opção A)

- `Travel.Way`: a busca de sempre vem primeiro. Só se ela falha, e o corpo está apenas **encostado numa beira**, há uma segunda busca que pode descer dela uma vez, até o chão que já está sob o centro.
- "Encostado numa beira" (`Ground.Below`): o centro está fora do apoio, e a altura dele acima do chão sob o centro passa do degrau de descida e não passa do próprio salto (0,976 m, calculado de `gravity` e `jumpSpeed`; não há parâmetro novo). Esse teto é uma interpretação `PROPOSED / EXPERIMENTAL`.
- Se o centro passa para cima do objeto, a saída se perde e volta a valer o degrau. Do primeiro trecho em diante, nada muda.
- O corpo continua sendo movido só por `Ground.Step`: não há mudança de posição, colisão, gravidade ou ponto de retorno. Criaturas, perseguição de ataque e coleta usam a rota sem a exceção.
- Cenários, contratos, formato de save e cliente: sem mudança. Os 20 resultados de referência e os 324 códigos de recusa são os mesmos.

A primeira versão usava, ao pé da letra, a altura sob o centro. Ela resolvia o Vale, mas deixava sem rota 134 de 600 posições sorteadas em beiras, conforme onde caía a amostra de 25 cm. Foi trocada pela descrita acima: 0 de 600.

`tools/validate_travel.py` e `validate_behaviour.py` repetem a regra de forma independente. Em 160 cenários aleatórios, Core e validador concordaram em todos (aceites, recusas e percurso).

## Verificações

| Situação | Resultado |
|---|---|
| Derrota e retorno | O primeiro clique, sem nenhuma tecla, é aceito e chega: lado livre, atrás do objeto (contorna) e longe |
| Beira de objeto baixo, todos os lados e cantos | Aceito e chega; a cada tick o avanço cabe num passo e o corpo não está dentro de nada |
| Beira de parede de 3 m, ou 1 unidade acima do salto | Continua `NO_ROUTE` |
| Centro sobre o objeto (subiu saltando) | Continua `NO_ROUTE`; desce-se pelas teclas |
| Cercado por paredes; corpo no caminho | `NO_ROUTE`; contorna |
| Movimento manual | Inalterado; depois de descer, a viagem é aceita |
| Criaturas | A rota compartilhada mantém o limite; `test_behaviour.py` aprovado |
| Salvar na beira, carregar e retomar | Suspensa sem problema, retoma e chega |

Validação dirigida, sob o supervisor (não é a CI): build com 0 avisos; `Rea.Core.Tests` 723, `Rea.Persistence.Tests` 162, `Rea.SimLab.Tests` 53; `test_validate_contracts.py` 42; `test_travel.py`, `test_behaviour.py` e `test_vitality.py`; validador sobre 9 artefatos, 844/844; Godot `travel` 368 e `merchant` 223 verificações, 0 divergências. As demais suítes Godot não foram repetidas.

A suíte `travel` acusou uma divergência em "cliques seguidos" que também ocorre com o host anterior: o ponto do teste ficava atrás de uma árvore de 3,4 m, e o clique acertava a árvore conforme centímetros da parada. O ponto do teste foi trocado; o produto não mudou.

## Controles

Aprovados conceitualmente (`SRC-115`): `Y` retoma, `X` cancela e a prioridade de interação da interface. Conferido em `game/client`: `Y` não tem outro uso, e `X` já era só o cancelar; com uma viagem suspensa, `X` cancela também o que mais estiver em curso. O intervalo de 6 ticks continua `EXPERIMENTAL`.

## Falha de contenção do Godot

Medido com janela, RTX 4050, renderer Compatibility, sempre sob o `contained.py` e com os limites de sempre (480 MiB no job). Roteiro curto, uma execução de cada:

| Execução | Pico do job | Resultado |
|---|---|---|
| Sem janela (como na CI, suíte inteira) | 174 MiB | Aprovado |
| OpenGL da NVIDIA, cache de shaders do Godot já preenchido | 433 MiB | Aprovado |
| OpenGL da NVIDIA, cache vazio | 482 MiB | Caiu (sinal 11) antes do primeiro clique |
| ANGLE/Direct3D 11 (`--rendering-driver opengl3_angle`), cache vazio | 432 MiB | Aprovado |

**Causa:** com janela, o próprio processo do Godot chega a 350–460 MiB, porque o driver compila os shaders dentro dele; host e console somam cerca de 20 MiB. Sem cache, a compilação passa dos 480 MiB, o Windows nega a memória e o Godot cai ao não tratar a negativa. O job funcionou como previsto; não é vazamento nem fuga de processo. A queda ocorre antes de existir marcador: a atribuição anterior ao "shader do marcador" estava errada. A CI, sem janela, não é afetada.

Limites não alterados e nada executado fora do supervisor neste lote. **Opções (`PROPOSED`):** usar ANGLE nas capturas com janela, que coube no limite, mas com pouca folga e sem medir a suíte inteira; ou aprovar um perfil próprio para capturas.

**Achado à parte (`PENDING`):** o supervisor recusou 4 execuções com `descendant remoting_desktop.exe could not be opened (5)`. É um processo alheio, aberto antes delas, cujo pai já terminou; o Windows reaproveitou o número do pai num processo da árvore, e a data de criação que desfaria o engano não pode ser lida sem abrir o processo. É um falso positivo, mais provável em etapas com muitos processos curtos, e pode atingir a CI integral. As etapas foram repetidas sob o supervisor até concluir; `contained.py` não foi alterado.

## Pendências registradas, sem implementação

Orçamento de buscas por tick, processamento assíncrono e reformulação da navegação: `PENDING / NOT_AUTHORIZED_TO_IMPLEMENT`. As medições do `LOTE055-B` continuam valendo. A partir do ponto de retorno (host novo a cada medida, 4 por caso):

| Destino | Antes | Agora |
|---|---|---|
| Lado livre | recusado, 46 ms | aceito, 47 ms |
| Atrás do objeto | recusado, 42 ms | aceito, 62 ms |
| Sem rota, primeiro pedido | 40 ms | 412 ms (máximo 466) |
| Sem rota, pedidos seguintes | 1,4 ms | 10,6 ms (máximo 18) |

A recusa ali era barata porque a busca nem saía do lugar; agora custa o mesmo que em qualquer outro ponto do mapa.

## Ressalvas

- **Ataque com perseguição a partir da beira continua desistindo** (`unreachable`), confirmado no Core. A coleta com caminhada usa a mesma rota sem a exceção e deve se comportar igual; não foi testada. Fora do escopo desta autorização, que trata da viagem.
- Subir saltando num objeto e parar com o centro sobre ele ainda exige descer pelas teclas.
- **Saves `0.15.0` anteriores:** carregar reproduz os comandos do segmento. Se neste segmento uma viagem ficou presa numa beira (por exemplo, pedida no meio de um salto que terminou ali), a reprodução agora difere e o save seria recusado. É um caso estreito, não observado; os pedidos recusados não entram no save. Não há migração.

## Alternativa B

Não foi necessária: a opção A resolveu sem violar as regras físicas. Afastar o ponto seguro ou o objeto exigiria cenário novo e regra de migração.

## Aceite humano (substitui o passo 10)

Ser derrotado pelo golem, esperar a volta e, sem tocar no teclado, clicar no chão ao lado, atrás do objeto e longe. O personagem desce da beira e vai. Depois, atacar uma criatura a partir do mesmo ponto e dizer se a ressalva do ataque é aceitável.

# LOTE055-B-R2 — mesma recuperação para ataque e coleta

**Fonte:** `SRC-116` (autorização do proprietário, restrita à consistência da recuperação de posição inicial e à verificação de compatibilidade), 27/12/2026, sobre `be95d5b` e a árvore local do `LOTE055-B-R1`.
**Estado:** `IMPLEMENTED_LOCAL / TARGETED_TESTS_PASSED / FULL_CI_PENDING / HUMAN_ACCEPTANCE_PENDING / COMPATIBILITY_DECISION_PENDING / NOT_COMMITTED`.

Este anexo substitui, no registro do `R1`: a ressalva "Ataque com perseguição a partir da beira continua desistindo", a frase "coleta usam a rota sem a exceção" e o teto `PROPOSED / EXPERIMENTAL`. Os textos anteriores ficam como histórico.

**Decisão:** o teto de descida derivado da altura máxima do salto (hoje 0,976 m) está `APPROVED`, exclusivamente para a recuperação de posição inicial na borda. O limite normal de 0,30 m não muda.

## Causa

A mesma do `R1`. Reproduzido antes da correção, no Core: depois de uma derrota, o ataque de longe terminava em `disengaged: unreachable` e a coleta com caminhada era recusada com `DROP_UNREACHABLE`.

## Correção

- A regra está num só lugar, `Navigation.Recover`, chamada por viagem, ataque e coleta só depois que a busca normal de cada um falha. `Navigation.Route` (busca e centro da própria célula) passou a servir viagem e coleta.
- Condições: corpo apenas encostado numa beira (`Ground.Below`), chão sob o centro, colisões e limites de sempre. O corpo continua movido só por `Ground.Step`.
- Vale **somente em cenários com viagem (`0.16.0`)**. Nos anteriores, que têm saves publicados, ataque e coleta ficam como antes, também na beira.
- No ataque, só personagens. Criaturas, coleta imediata e coleta automática não mudam; dano, alcance, intervalos e contratos, também não.
- `validate_travel.py` repete a regra para os três; `validate_combat.py` e `validate_loot.py` ganharam só o ponto de extensão.

## Compatibilidade de saves

Verificado gravando com o `be95d5b` compilado à parte e carregando com o código novo, no pátio com o objeto de 0,41 m:

| Save gravado pelo publicado | Ao carregar no novo |
|---|---|
| `0.15.0`, viagem suspensa com o corpo na beira | aceito, estado idêntico |
| `0.14.0`, ataque que desistiu na beira (cenário sem viagem) | aceito, estado idêntico |
| `0.15.0`, ataque que desistiu na beira, no segmento em curso | **recusado, `SAVE_CORRUPTED`** (o arquivo não é alterado) |

- O risco investigado, viagem suspensa na borda, não se confirmou: suspensa não calcula rota na reprodução.
- Há outro, introduzido pelo ataque: o comando fica gravado no segmento e, reproduzido agora, o personagem não desiste.
- Alcance: nenhum cliente publicado tem cenário `0.16.0` (o padrão de `be95d5b` é o da mercadora, save `0.14.0`). Podem existir saves assim apenas de execuções locais do `LOTE055-B` ou do `R1` (slots `travel` e `travel-autosave`).
- A coleta recusada não entra no save. Uma coleta que ficasse presa numa beira no meio do caminho teria o mesmo efeito; é teórico, não observado. O caso estreito da viagem registrado no `R1` continua.

**Proposta (`PROPOSED`, depende de aprovação antes do commit):**

1. Aceitar a recusa desses saves locais de teste, sem migração (recomendada: não há save publicado afetado).
2. No carregamento, se a reprodução falhar, tentar a regra anterior e, conferindo, abrir um segmento novo: sem mudar o formato, mas com duas regras de reprodução no código.
3. Versão nova de save com migração explícita e backup.
4. Retirar a recuperação só do ataque, que volta a desistir na beira.

Nenhuma das alternativas 2 a 4 foi implementada.

## Resultado de referência com quebra de linha

`fixtures/valid/field.result.json` é o único dos 20 que termina em `\n`; o `Rea.Headless` não escreve quebra de linha. Os outros 19 são idênticos byte a byte, e este difere só por esse byte, tanto no `be95d5b` quanto no código novo. O arquivo é o mesmo desde o LOTE-045-A (`57a65d3`); os testes do Core comparam com `TrimEnd('\n')`, por isso passam. Não foi alterado. As afirmações anteriores de "20 idênticos byte a byte" devem ser lidas com esta ressalva.

## Verificações

Sob o supervisor, sem CI integral:

- antes da correção, os 3 testes novos do defeito falhavam; depois, `TravelTests` aprovados;
- build da solução com 0 avisos; `Rea.Core.Tests` 732, `Rea.Persistence.Tests` 165, `Rea.SimLab.Tests` 53;
- ponta a ponta: `travel` (com ataque após a derrota no Vale e ataque e coleta na beira do pátio), `client`, `spatial`, `terrain`, `region`, `behaviour`, `combat`, `abilities`, `items`, `loot`, `drops`, `world`, `quests`, `vitality`, `trainer`, `merchant` e `interruption`;
- `test_validate_contracts.py` 42, `test_ci_resume.py` 11, `test_ci_selective.py` 27; validador independente sobre os artefatos das etapas de ponta a ponta, 1859/1859;
- Godot sem janela: `merchant` 223 e `travel` 368 verificações, 0 divergências. As demais suítes Godot não foram repetidas.

Coberto no Core: derrota seguida de ataque e coleta; todos os lados e cantos do objeto; paredes em volta; parede de 3 m, uma unidade acima do salto e centro sobre o objeto; salvar e carregar durante o ataque e com a viagem suspensa. A derrota seguida de clique no terreno é a cobertura do `R1`.

## Pendências

- A decisão de compatibilidade acima.
- Com o centro sobre o objeto, continua sendo preciso descer pelas teclas.
- O custo da segunda busca no ataque e na coleta não foi medido.
- **Contenção do Godot** com janela: o registro do `R1` permanece; nada foi repetido com janela neste lote.
- **Supervisor:** a explicação do `R1` para `remoting_desktop.exe could not be opened (5)` (número de processo reaproveitado) é uma **hipótese** compatível com o observado, sem evidência direta. Não ocorreu neste lote; `contained.py` inalterado.
- Orçamento de buscas, reformulação do A*, ponto seguro, balanceamento, limites de memória e CI multinível: fora do escopo.

# LOTE055-B-R2 — decisão de compatibilidade e roteiro de aceite

**Fonte:** `SRC-117` (proprietário, 27/12/2026): aprova a opção 1, **condicionada à verificação do alcance da incompatibilidade**. Sem fallback de reprodução, migração, formato novo ou outra mudança funcional.

Este anexo corrige, na seção "Compatibilidade de saves", a frase "apenas de execuções locais do `LOTE055-B` ou do `R1`", e substitui o `COMPATIBILITY_DECISION_PENDING`.

## Alcance verificado

**Os artefatos publicados do `LOTE055-A` (`be95d5b`) podem produzir o save afetado.** O alcance é maior que o descrito quando a opção 1 foi apresentada.

| Produtor publicado | Produz o save afetado? |
|---|---|
| Core (`SpatialSession`) com `SaveStore`, como biblioteca | Sim, com cenário `0.16.0` |
| `Rea.ClientHost` | **Sim** (conferido): recebe o cenário como argumento; um `0.14.0` migrado para `0.16.0` também passa a poder |
| `Rea.SaveTool`, `Rea.Headless` | Não: o primeiro só grava a sessão em grade; o segundo não grava |
| Saves gerados por `tools/test_travel.py` publicado | Nenhum afetado: os três `0.15.0` carregam no código novo |
| Cliente Godot publicado | Não traz cenário `0.16.0` e o padrão grava `0.14.0`. Com `--scenario` apontando um `0.16.0` externo: **não testado** |

São precisas, juntas: um cenário `0.16.0` fornecido de fora (os publicados estão em `fixtures/` e no que `test_travel.py` gera), um personagem encostado na beira, um `attack` que desista ali e um save no mesmo segmento. Nada se estende a saves de outras versões, e nenhum contrato muda.

**Estado da decisão:** `OPTION_1_APPROVED_CONDITIONALLY`. A condição foi verificada; como o resultado amplia o que havia sido informado, a confirmação final é do proprietário.

## A incompatibilidade

- **Restrita** ao comportamento anterior do ataque na beira: o save registra o comando e um personagem que desistiu; a reprodução de hoje não desiste, e o resultado não confere.
- **Semântica, não física.** O arquivo está íntegro (`pragma integrity_check`: `ok`) e o publicado continua a carregá-lo. O host responde `SAVE_CORRUPTED`, o mesmo código usado para dano real: aqui ele significa "os comandos não reproduzem o estado salvo por estas regras". O texto do código não foi alterado.
- **Arquivo preservado:** o SHA-256 antes e depois da carga recusada é o mesmo (`7BF48DE1…8C69D`). Carregar não grava, não apaga e não "recupera" revisões.

## Caso de regressão

Não há teste automático da recusa no repositório: ele exige o binário anterior, e nenhum save foi versionado. Para repetir:

1. Compilar `Rea.ClientHost` de `be95d5b` numa cópia fora do repositório.
2. Cenário: `fixtures/valid/travel-fight.json` sem comandos, mais uma superfície `x 500.000–1.900.000`, `y 3.650.000–4.150.000`, altura `411.000`; herói em `(1.000.000; 3.500.000)`, `slime-a` em `(1.500.000; 800.000)` (`reactive`, sem patrulha), `friend` em `(6.500.000; 2.300.000)`.
3. No host antigo: `target slime-a` e `attack slash` no tick 0, avançar mais 8 ticks (`disengaged: unreachable`), gravar.
4. No host novo: carregar. Esperado: `SAVE_CORRUPTED`, arquivo inalterado.
5. Controles: o mesmo roteiro com o cenário em `0.15.0` (sem `travel`) e uma viagem suspensa na beira (`move-to 1.400.000; 3.500.000`) carregam com estado idêntico.

No repositório ficam as regressões do lado compatível: `Scenarios_without_travel_keep_the_old_attack_and_fetch` e `A_travel_held_on_the_edge_loads_as_saved_and_resumes`.

## Limitações e pendências

- Coleta presa numa beira no meio do caminho e viagem pedida no ar que terminou numa beira (`R1`): mesma classe de recusa, teóricas, não observadas.
- `field.result.json` difere da saída só pela quebra de linha final, desde o LOTE-045-A; **não há identidade byte a byte nele**, e o arquivo é preservado.
- CI integral e aceite humano `PENDING`. Com o centro sobre o objeto, desce-se pelas teclas. Custo da segunda busca não medido. Contenção do Godot com janela e hipótese de reuso de PID no supervisor, como no `R2`.

## Roteiro de aceite humano do LOTE055-B

Substitui o roteiro do `LOTE055-B` e o passo 10 do `R1`. Preparar: build `Release`, `REA_DOTNET` definido e `godot --path game/client res://region.tscn`. Sob o `contained.py`, a primeira execução com janela pode cair por memória (registro do `R1`).

| # | Ação | Esperado |
|---|---|---|
| 1 | Clicar no chão perto do acampamento | Marcador, caminhada, "Chegou ao destino" |
| 2 | Clicar além de uma pedra | O personagem contorna |
| 3 | Clicar no alto da pedra e a mais de 30 m | X com o motivo; a viagem em curso continua |
| 4 | Trocar o destino andando | Vale o último clique |
| 5 | Cancelar com `X`, com WASD e com `Espaço` sobre um alvo | A viagem acaba |
| 6 | Ser derrotado pelo golem; ao voltar, sem tocar no teclado, clicar ao lado, atrás do objeto e longe | Desce da beira e chega |
| 7 | Derrotado de novo; ao voltar, escolher uma criatura distante (até 30 m) e atacar | Sai da beira, aproxima-se e golpeia |
| 8 | Antes, derrotar uma criatura a até 30 m do acampamento e deixar o item no chão; ser derrotado; ao voltar, clicar no item | Sai da beira, anda e coleta. Se o item sumir ou não houver um assim, anotar "não executado" |
| 9 | `F5` durante uma viagem e `F9` | Marcador de pausa e janela "Viagem suspensa"; nada anda até `Y` (retoma) ou `X` (descarta) |
| 10 | Clicar sobre inventário, loja, conversa, janela "Viagem suspensa", barras do HUD e com a confirmação do `R` aberta | O clique não atravessa nem pede viagem |
| 11 | Girar a câmera, mudar o zoom e clicar numa encosta; dizer se o deslizamento no começo e nas curvas incomoda | Destino onde se clicou |

Anotar em cada passo: aprovado, reprovado ou não executado.

# LOTE055-B-R3 — saves do LOTE055-A publicado

**Fonte:** `SRC-118` (proprietário, 27/12/2026). Com o `ClientHost` publicado confirmado como produtor, o proprietário **retirou a opção 1**: a perda de um save válido não é aceita. Autorizou uma compatibilidade histórica restrita, condicionada à equivalência comprovada com o `be95d5b`.

**Estado:** `IMPLEMENTED_LOCAL / TARGETED_TESTS_PASSED / HISTORICAL_EQUIVALENCE_VERIFIED / FULL_CI_PENDING / HUMAN_ACCEPTANCE_PENDING / NOT_COMMITTED`.

Este anexo substitui, no `R2`: o estado `OPTION_1_APPROVED_CONDITIONALLY`, o esperado `SAVE_CORRUPTED` do passo 4 do "Caso de regressão" (agora o save carrega) e a frase de que não há teste automático nem save versionado. O roteiro de aceite humano não muda.

## Decisões do proprietário

1. Sem compatibilidade com saves intermediários locais do `R1`, nunca publicado.
2. Retenção de três revisões por slot mantida, sem backup automático adicional.
3. Documentação reaberta porque não havia edição concorrente: o aplicativo do Codex estava aberto, mas nenhum arquivo do repositório mudou fora deste trabalho.

## Implementação

- **Core:** `SpatialRules.WithoutRecovery` (interna ao `Rea.Core`) desliga `Navigation.Recover`, a única diferença de regra em relação ao `be95d5b`. Só `Field.RunWithoutRecovery` a liga, numa cópia das regras que não sai da função. Não vem de cenário, comando ou protocolo, e não é gravada.
- **Leitura (`SaveCodecV2.Read`):** SHA-256, esquema, versão, fórmulas e origem como antes; depois, a reprodução pelas regras de hoje. A histórica só acontece no save `0.15.0` e em dois casos: o documento reproduzido difere, ou um comando é recusado no meio (exceto por ordem de ticks). Antes dela, tudo que não depende da reprodução (cenário, origem, comandos) já precisa ser igual, byte a byte; depois, o documento inteiro também. O código `SAVE_CORRUPTED` não participa da decisão.
- **Depois de aceito:** o estado gravado abre um segmento (`SpatialSession.Roll`, como na viagem suspensa) e a sessão tem só as regras de hoje. Os comandos e eventos do segmento antigo saem da memória; o arquivo não muda.
- **Validador independente:** mesma segunda tentativa, com a mesma restrição, e uma linha `HISTORICAL <arquivo>[<slot>@<revisão>]` em cada aceitação.

Sem versão nova de save, migração ou mudança de contrato; a opção 3 não foi necessária.

## Equivalência com o `be95d5b`

O `ClientHost` do `be95d5b`, compilado fora do repositório, rodou 120 roteiros sorteados com semente fixa: objetos de 0,25 a 1,10 m por quatro lados e um canto, com ataques, viagens, coletas, saltos, habilidades, derrotas de criatura e recargas no meio.

| Verificação | Resultado |
|---|---|
| Saves gravados pelo publicado que carregam aqui | 524 de 524; 144 pela via histórica |
| Resposta da carga, comparada à do próprio `be95d5b` | Igual em todas, exceto o número do segmento, que sobe um na via histórica |
| Regravar em outro slot e recarregar | Igual em todas |
| Arquivo original depois da carga | SHA-256 inalterado |
| Validador independente sobre os mesmos arquivos | Sem falhas; os mesmos 144 marcados `HISTORICAL` |
| 1.870 adulterações com SHA-256 recalculado | Veredito igual nos dois hosts; nada passa aqui que o publicado recusasse |

Das adulterações, 242 são aceitas pelos dois: retirar um comando sem efeito ou somar um tick parado dá outro documento coerente. É o limite que sempre existiu: a reprodução prova coerência, não autoria.

A primeira rodada de adulterações foi descartada: o script reescrevia os acentos de outra forma, e a recusa vinha disso. A que vale tem um controle sem adulteração, aceito nos 313 saves.

## Custo da segunda reprodução

Tempo da carga completa pelo host (mediana de 7, já aquecido, herói parado na beira). As regras de hoje e o limite de contenção são os mesmos.

| Ticks no segmento | Save atual | Save histórico |
|---|---|---|
| 9 | 11,7 ms | 12,4 ms |
| 900 | 13,4 ms | 20,1 ms |
| 9.000 | 34,2 ms | 69,3 ms |
| 26.900 (quase cheio) | 79,0 ms | 100,8 ms |

O custo só existe na carga que as regras de hoje não reproduzem, no máximo cerca do dobro, e depois disso o save novo já é atual. Um `0.15.0` adulterado também o paga. Segmentos com muitas buscas de rota não foram medidos à parte.

## Regressão no repositório

`game/fixtures/saves/lot055a-attack-gave-up.json`: o documento exato gravado pelo publicado, 23.508 bytes, só dados sintéticos, SHA-256 `a1e27d7700cd558630cb94c08ff4eb63f85194049d7d405534eacdf383231831`. [Procedência e receita](../game/fixtures/saves/README.md). O caso do comando recusado no meio é montado a partir dele e conferido pelo SHA-256 do que o publicado gravou. Nenhum teste precisa do executável antigo.

`EarlierSaveTests` cobre os dois casos, o estado preservado, o ataque novo que agora sai da beira, salvar e recarregar, o arquivo inalterado, o `recover` que fica com a revisão mais nova, as adulterações e a reprodução única nas versões anteriores.

## Verificações

Sob o supervisor, sem CI integral:

- build com 0 avisos; `Rea.Core.Tests` 732, `Rea.Persistence.Tests` 170, `Rea.SimLab.Tests` 53;
- as 17 suítes de ponta a ponta do `R2`, todas aprovadas; `test_validate_contracts.py` 43, `test_ci_resume.py` 11, `test_ci_selective.py` 27;
- validador independente sem falhas nos artefatos das suítes, nenhum deles marcado `HISTORICAL`; os arquivos com chão cheio (`world-crowd`, `world-near`, `drops-crowd`), fora da lista da CI, não foram validados;
- Godot sem janela: `merchant` 223 e `travel` 368 verificações, 0 divergências; as demais suítes Godot não foram repetidas;
- resultados de referência: 19 idênticos e `field.result.json` diferente só pela quebra de linha final, como antes; nenhum alterado.

## Limitações e pendências

- **Saves do `R1` local** (viagem já saía da beira, ataque não) podem ser recusados. Decisão 1.
- **Retenção:** carregar não grava, mas cada slot guarda três revisões; gravar três vezes no mesmo slot descarta a original. Antes de gravar de novo sobre um save histórico importante, copiar o arquivo `.db` com o jogo fechado (junto com `-wal` e `-shm`, se existirem), ou gravar em outro slot.
- Uma próxima mudança de regra que afete saves publicados precisará da própria avaliação: esta via cobre só o `LOTE055-A`.
- CI integral e aceite humano `PENDING`. As demais pendências do `R2` continuam.
