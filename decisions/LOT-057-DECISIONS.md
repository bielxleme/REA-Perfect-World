# LOTE057 — mapa regional interativo

**Fontes:** `SRC-128` (pedido de planejamento e autorização de implementação), `SRC-127` (publicação das consolidações ATD-01–19), `SRC-129` (evidência final de CI, aceite e decisão conceitual posterior) e `SRC-130` (anexo de publicação posterior), 27–28/12/2026, sobre `582274b` (`main` = `origin/main` na conferência de partida; a tag funcional `v0.1.84-lot056` aponta para `aa693507`).

**Estado de encerramento documental:** `LOCAL_CONSOLIDATED / HUMAN_ACCEPTANCE_RECORDED / REPRODUCIBLE_CI_PASSED / VERIFIED_WITH_CAVEATS / NOT_COMMITTED`.

## Decisões do proprietário (`APPROVED`)

| Nº | Decisão |
| --- | --- |
| D1 | o LOTE057 é o mapa regional interativo |
| D2 | o clique no mapa regional pode mover, reutilizando exclusivamente o `move-to` existente |
| D3 | tecla `M`, Norte fixo, janela não modal e filtros independentes dos do minimapa |
| D4 | registrar a publicação das consolidações ATD-01–19 junto deste lote |
| Arquitetura | alternativa B: janela regional independente, com componente cartográfico compartilhado |

Condições: distinguir distância em linha reta de distância percorrida; uma só textura cartográfica; não repetir no cliente os limites de navegação do Core; arrastar nunca envia ordem; extrair o componente e validar o minimapa antes de prosseguir; preservar os atalhos da loja e a prioridade de entrada das janelas; não aumentar os limites de memória do supervisor; manter os recursos gráficos atuais. Core, host, contratos, saves, cenários, fixtures e supervisor preservados; sem dependências externas; sem commit, tag, push ou reset. CI integral reproduzível e aceite humano com o proprietário.

Fora do escopo (`PENDING / NOT_AUTHORIZED_TO_IMPLEMENT`): rotas regionais ou entre regiões, teletransporte, mapa mundial, névoa ou descoberta, marcadores pessoais salvos, círculo de alcance, linha de rota e refinamento artístico.

## O que foi implementado

Somente apresentação e pedidos, no cliente.

| Parte | Arquivo | Papel |
| --- | --- | --- |
| Desenho compartilhado | `game/client/map_canvas.gd` (novo) | terreno, trilhas, marcadores, nomes, destino, recusa, jogador e legenda, em qualquer tamanho |
| Minimapa | `game/client/minimap.gd` | passa a desenhar com o componente; ganha o botão que abre o mapa regional |
| Mapa regional | `game/client/region_map.gd` (novo) | janela, zoom 1×/2×/4×, deslocamento, filtros, legenda, lista de pontos e ordens |
| Suíte | `game/client/region_map_autoplay.gd` (novo) | suíte Godot `region-map` |
| Integração | `region.gd`, `ui_window.gd`, `controls.json` | tecla `M` depois da conversa; botão extra na barra de título; `keys.region_map` |
| CI | `game/tools/ci_resume.py`, `test_ci_resume.py` | etapa `godot-region-map`, de `157` para `158`; o banco que ela grava entra na validação independente |

- A imagem do terreno é a do minimapa (`minimap.source`): não há segunda geração. A janela só é construída na primeira abertura.
- O clique entra pelo mesmo `order_at` do chão e do minimapa. O cliente não procura rota nem conhece o limite de 30 m: um destino distante é enviado e o Core o recusa.
- A ordem só sai ao soltar o botão, se o ponteiro não passou de 6 px; vale o ponto apontado ao pressionar, porque a vista acompanha o personagem e corre sob o cursor.
- `M` na loja continua sendo a quantidade máxima, com o mapa aberto ou fechado.
- A extração foi validada antes do mapa regional: suíte `minimap` com 308 verificações, 0 divergências e a mesma imagem de terreno (`14c39056…`) da árvore sem alteração; três capturas em janela idênticas pixel a pixel na área do minimapa (as outras duas diferiram porque a execução pausou por perda de foco).

## Interpretações da implementação (`PROPOSED`, a confirmar)

| Nº | Interpretação | Motivo |
| --- | --- | --- |
| D57-01 | a lista mostra só a distância em linha reta, escrita "em linha reta"; a percorrida não aparece | o Core não publica a rota inteira; calculá-la no cliente criaria uma segunda busca de caminho |
| D57-02 | os filtros valem para o mapa e a lista; jogador, destino, recusa, viagem suspensa e paredes não são filtráveis | esconder o destino ocultaria um pedido em andamento |
| D57-03 | clicar na lista destaca e centraliza; não há botão "ir" | a lista não altera o mundo |
| D57-04 | a vista acompanha o personagem até ser arrastada, ampliada no cursor ou levada pela lista; "Centralizar em mim" volta a acompanhar | |
| D57-05 | no 1× arrastar não move nada | a região inteira já está à vista |
| D57-06 | personagem fora da vista aparece como seta vazada na borda | |
| D57-07 | legenda visível por padrão, numa faixa abaixo do mapa | dentro da coluna ela ficava fora da vista |
| D57-08 | zoom, filtros, legenda e lugar da janela valem na sessão do jogo; destaque e acompanhamento voltam ao padrão em `F2` | nada vai para saves |

## Desvios do plano aprovado

- `ui_window.gd` não constava dos arquivos previstos: ganhou `add_tool`, para o botão de abrir na barra do minimapa, e reduz o espaçamento da barra que o usa, sem o que o título "Mapa · região" não cabia.
- O `MANIFEST.json` foi editado diretamente. O plano citava o gerador, mas `build-recovered-index.mjs` regravaria o manifesto só com as fontes iniciais; ele não foi executado.
- A legenda saiu da coluna de filtros para uma faixa própria.

## Medições

Máquina do proprietário, Godot 4.7.2, renderizador Compatibility. "Meta" é a estimativa do plano; não era requisito aprovado.

| Medida | Meta | Observado |
| --- | --- | --- |
| Segunda geração da imagem | nenhuma | nenhuma, inclusive depois de `F2` |
| Fechado, em viagem | zero redesenho | 0 |
| Aberto e parado | zero redesenho | 0 em 120 quadros |
| Redesenho em viagem (CPU) | menos de 1 ms | sem janela: média 0,18 ms (1×) e 0,14 ms (4×), máximo 0,45 ms; janela: 0,24 e 0,19 ms, máximo 0,37 ms |
| Memória estática na primeira abertura | sem meta | cerca de 0,6 MB sem janela e 0,5 MB em janela |
| Chamadas de desenho, sem → com o mapa aberto | medir | 351 → 451 |
| Lado do mapa | caber em 1152×648 e 800×600 | 506 px e 458 px; 434 px em 1024×576; 512 px em 1280×720 e 1920×1080 |
| 20 cliques seguidos | sem rajada | 2 pedidos `move-to` |

O erro de clique medido pela suíte foi 0,000 m com eventos sintéticos; com o mouse, um pixel vale cerca de 0,11 m no 1× e 0,03 m no 4×.

Regressão do minimapa ao fim do lote: redesenho médio 0,21 ms, máximo 0,56 ms, mesma imagem de terreno.

## Testes

Todos sob o supervisor `contained.py`, sem processos remanescentes e sem mudar limites.

| Verificação | Resultado |
| --- | --- |
| Suíte `region-map` sem janela (formato da CI) | 564 verificações, 0 divergências, pico do job 171 MiB |
| Suíte `region-map` com janela | 564, 0 divergências, pico 488 MiB |
| Regressão `minimap` | 308, 0 divergências |
| Regressão `merchant` | 223, 0 divergências |
| Regressão `travel`, com `--legacy-save 1` | 368, 0 divergências |
| Regressão `ui-foundation` | 220, 0 divergências |
| Regressão `quests` | 155, 0 divergências |
| `test_ci_resume.py` / `test_ci_selective.py` | 11/11 e 27/27 |
| Validador independente sobre os bancos `region-map`, `minimap`, `travel`, `merchant`, `ui-foundation` e `quests` | 810/810 |

Saídas e sementes: a etapa `godot-region-map` declara `godot-region-map.json` e `region-map-gui.db`, sem `seed_sources`. Na regressão local `travel`, o banco começou como cópia do deixado pela `merchant` desta mesma rodada, como o `seed_sources` de `godot-travel` faz na CI.

Não executados: CI integral, testes C# (nenhum arquivo .NET mudou) e as demais suítes Godot.

Correções feitas durante os testes: o título do minimapa era cortado pelo botão novo; a legenda ficava fora da vista na coluna. Nas primeiras execuções, algumas verificações da própria suíte estavam mal posicionadas (clique "fora do mapa" que caía no chão, ponto de partida e alcance da caminhada) e foram corrigidas sem mudar o produto.

## Limitações e pendências

- Uma das três execuções em janela terminou `BLOCKED`: o `WerFault.exe` saiu do Job Object e o supervisor encerrou a árvore, durante o passo de resoluções. Não há evento, relatório ou despejo de falha no Windows, e a repetição passou. Causa não identificada.
- O pico em janela (488–489 MiB) passa do limite de 480 MiB do job; o contador inclui pedidos recusados. Em janela não há folga. A CI roda a suíte sem janela.
- O tempo de desenho mede só a emissão dos comandos pela CPU.
- A janela cobre boa parte do HUD e do combate; não pausa o jogo e fecha com `Esc` ou `M`.
- A imagem ampliada fica pixelada em 4×.
- Em 800×600 a nota no pé da coluna só aparece rolando; cada linha da lista já diz "em linha reta".
- O mapa mostra o relevo, não a navegabilidade; criaturas, itens e a rota não aparecem.
- A tecla `M` não entrou na linha de ajuda do rodapé; o botão do minimapa a informa.
- Com `movement.click_to_move` falso, o clique no mapa regional também não anda.
- A região tem 56×56 m e o minimapa já a mostra inteira: o ganho é tamanho, deslocamento, filtros e lista, não território novo.

## Roteiro de aceite humano

Abrir com `python -B game/tools/contained.py <godot.exe> --path game/client` (o supervisor encerra após 900 s).

1. Abrir com `M` e pelo botão de seta do minimapa; conferir posição e Norte contra o mundo; fechar com `M`, `Esc` e o `X`.
2. Aproximar com a roda sobre um ponto, arrastar e usar "Centralizar em mim".
3. Ligar e desligar filtros, esconder a legenda, clicar em um nome da lista; o minimapa não muda.
4. Clicar perto, sobre um obstáculo e longe: o personagem anda ou a recusa aparece com o motivo.
5. Arrastar o mapa várias vezes: o personagem não anda, a câmera não gira, nada é atacado ou coletado.
6. Com a loja aberta, `M` escolhe a quantidade máxima. Com diário e inventário abertos, `Esc` fecha um de cada vez.
7. Salvar (`F5`) durante uma viagem e carregar (`F9`): o destino suspenso aparece no mapa; `Y` retoma e `X` descarta.
8. Redimensionar a janela do jogo para 800×600.

Para cada passo, anotar aprovado ou reprovado; nenhum resultado individual é presumido.

## Encerramento documental (`SRC-129`)

A auditoria do escopo estabilizado confirma componente cartográfico e textura compartilhados entre minimapa e mapa regional, filtros independentes, zoom, arraste, centralização e controles. O clique regional usa exclusivamente o mesmo `order_at`/`move-to`; o cliente não pesquisa caminho, não duplica os limites do Core e não transforma relevo ou trilhas em navegabilidade. Core, host, contratos, saves, cenários, fixtures e supervisor não aparecem nas alterações do LOTE057. A etapa `godot-region-map` declara `godot-region-map.json` e `region-map-gui.db`, não tem `seed_sources` e alimenta a validação independente.

Evidência do proprietário: CI economic reproduzível `20261228T020059Z-1e789964`, `PASSED 158/158`, `cached=0`, `ran=158`, `reused=0`, `leftovers=0`, `elapsed_s=1922.3`, `cpu_s=1243.19`, `min_free_mib=5645`, `max_job_mib=400.2`, `max_sup_mib=33.6`, `git_head=582274b73d6f`. O proprietário confirmou o funcionamento correto dos demais itens do roteiro; a confusão inicial entre `X` de fechamento e o comando de cancelamento foi esclarecida, e o comportamento de cancelamento está correto. Não são atribuídos resultados individuais além desse aceite geral.

D57-01–D57-08 permanecem `PROPOSED`. Ressalvas preservadas: ocorrência inconclusiva de `WerFault.exe`; pico de `488–489 MiB` em execução com janela; nota de distância em linha reta parcialmente fora da área inicial em `800×600`; pixelização e refinamento visual futuro; revisão necessária do gerador de `MANIFEST.json`; limite experimental herdado de `30 m` e orçamento de busca de `4.000` células. A recusa acima de `30 m` é limitação herdada do LOTE055, não regressão do LOTE057.

## Candidato LOTE058 (`SRC-129`)

`LOTE058` é `APPROVED_CONCEPTUALLY / NOT_AUTHORIZED_TO_IMPLEMENT`: candidato para navegação de longa distância, preservação de compatibilidade histórica, migração explícita e distinção entre inacessibilidade e esgotamento do orçamento computacional. Não há plano, implementação, alteração de Core, contrato, save, CI ou próximo lote autorizados por este registro.

## Publicação posterior (`SRC-130`)

O `LOTE057` foi publicado em `4d1b3641bd40e3d523cd96154871ec33c46dcb48`, com a tag anotada `v0.1.85-lot057`. A CI reproduzível `20261228T020059Z-1e789964` (`PASSED 158/158`) e o aceite humano geral permanecem registrados em `SRC-129`; este anexo não altera seu estado histórico, ressalvas ou D57-01–D57-08 (`PROPOSED`).
