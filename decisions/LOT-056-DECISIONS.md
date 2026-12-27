# LOTE056 — fundação cartográfica e minimapa funcional

**Fontes:** `SRC-120` (pedido de planejamento e aprovação de implementação) e `SRC-121` (evidência final de CI e aceite humano do proprietário), 27/12/2026, sobre `d6770a4` (`v0.1.83-lot055b`).

**Estado de encerramento documental:** `LOCAL_CONSOLIDATED / HUMAN_ACCEPTANCE_RECORDED / REPRODUCIBLE_CI_PASSED / VERIFIED_WITH_CAVEATS / NOT_COMMITTED`.

## Aprovação do proprietário

A opção D (minimapa integrado à navegação existente, preparado para evolução cartográfica regional e mundial) foi aprovada conceitualmente no pedido de planejamento; o plano apresentado foi aprovado para implementação com estas condições:

1. implementação nativa no Godot, sem novas dependências externas;
2. `MiniMap-1.0` e `godot-3d-minimap` ficam no catálogo, sem integração;
3. reutilizar o `move-to` autoritativo e os limites atuais;
4. caminhos decorativos separados das áreas efetivamente navegáveis;
5. reutilizar a fundação compartilhada de UI/UX;
6. prioridade de entrada, `Esc`, arraste, zoom, rotação e soltura dos botões sobre o minimapa;
7. marcadores diferenciados por formas, textos e cores;
8. arquitetura preparada para mapas regionais e mundiais, sem implementá-los;
9. considerar perspectivas de câmera futuras (inclusive primeira pessoa), sem implementá-las;
10. etapa de CI independente `godot-minimap` (156 → 157);
11. medir geração, atualização, memória e desempenho, distinguindo meta de resultado;
12. preservar Core, host, contratos, saves, cenários, fixtures e supervisor.

Fora do escopo: exploração progressiva, mapa mundial, rotas regionais, novos sistemas de câmera e reformulação visual. CI integral reproduzível com o proprietário; sem commit, tag, push ou reset.

## O que foi implementado

Somente apresentação, no cliente. Core, host, contratos, saves, cenários, fixtures e supervisor não mudaram.

| Parte | Arquivo | Papel |
| --- | --- | --- |
| Projeção | `game/client/map_projection.gd` | metros do mundo ↔ pixels do mapa; a orientação é um ângulo |
| Imagem do terreno | `game/client/map_raster.gd` | imagem gerada só das superfícies publicadas pelo Core, com contas inteiras, 4 px/m (224×224) |
| Minimapa | `game/client/minimap.gd` | janela da fundação de UI, marcadores, zoom (12 m, 24 m, região), orientação (norte ou câmera), legenda, ordens |
| Suíte | `game/client/minimap_autoplay.gd` | suíte Godot `minimap` (cenário `region-travel-scenario.json`) |
| Integração | `region.gd`, `travel_layer.gd`, `ui_windows.gd`, `quest_layer.gd`, `controls.json` | tecla `N`, `order_at`, recusa visível, janela que o `Esc` não fecha, rastreador abaixo do mapa |
| CI | `game/tools/ci_resume.py`, `test_ci_resume.py` | etapa `godot-minimap`; o banco que ela grava entra na validação independente |

- O clique no mapa entra pelo mesmo caminho do clique no chão: o cliente não procura rota; o Core aceita ou recusa, e o alcance de 30 m continua valendo. Clicar em um personagem só avisa para chegar perto, como no mundo.
- O relevo desenhado mostra altura e paredes; não afirma que um ponto é navegável. As trilhas vêm de `region-art.json` e são decorativas.
- A janela só existe em cenários com viagem (`0.16.0`); os demais não mudam.

## Decisões tomadas na implementação (`PROPOSED`, a confirmar)

| Nº | Decisão | Motivo |
| --- | --- | --- |
| D56-01 | `Esc` não fecha o minimapa; `N` e o botão fechar escondem | é parte do HUD; o `Esc` continua fechando as outras janelas |
| D56-02 | legenda recolhida por padrão, sobre o pé do mapa; um clique a fecha | a janela não muda de tamanho nem cobre a barra de habilidades em 800×600 |
| D56-03 | o rastreador de missão desce para baixo do minimapa quando os dois se cruzam | ambos ficavam no canto superior direito; `quest_layer.gd` não constava do plano |
| D56-04 | trilhas pontilhadas com quadrados de 2 px | círculos acrescentavam cerca de 113 chamadas de desenho por quadro; quadrados, cerca de 47 |
| D56-05 | "Íngreme" só aparece na legenda se o terreno tiver superfície íngreme | o Vale não tem nenhuma |
| D56-06 | preferências do mapa (visível, zoom, orientação) valem só na sessão; o padrão está em `controls.json` | nada vai para saves |
| D56-07 | o registro da janela ganhou a opção de não fechar com `Esc` em `ui_windows.gd`; `ui_window.gd` não mudou | menor mudança na fundação |

## Medições

Máquina do proprietário (RTX 4050), Godot 4.7.2, renderizador Compatibility. "Meta" é a estimativa do plano; não era um requisito aprovado.

| Medida | Meta | Observado |
| --- | --- | --- |
| Gerar a imagem, na carga | menos de 100 ms | mediana 22,2 ms (máximo 22,6 ms), janela e sem janela |
| Imagem em memória | cerca de 200 KB | 150.528 bytes (cerca de 151 KB de memória estática) |
| Redesenho durante a viagem (CPU) | menos de 0,5 ms por quadro | média 0,28 ms e máximo 0,34 ms (janela); 0,21 e 0,38 ms (sem janela) |
| Parado | não redesenhar | 0 redesenhos em 120 quadros |
| 20 cliques seguidos | sem rajada de pedidos | 2 pedidos `move-to` |

Uma execução anterior do mesmo lote, sem janela, registrou máximo de 1,13 ms no redesenho: a meta de 0,5 ms não é garantida em todo quadro.

Custo de quadro em janela, sem sincronização vertical, medianas sem → com o minimapa:

| Situação | Chamadas de desenho | Quadro (ms) | p95 do quadro (ms) | CPU de render (ms) | GPU (ms) |
| --- | --- | --- | --- | --- | --- |
| Parado | 300 → 347 | 3,31 → 3,61 | 4,01 → 6,89 | 0,88 → 1,02 | 0,68 → 0,72 |
| Viajando | 266 → 313 | 3,41 → 3,75 | 5,13 → 4,84 | 0,85 → 0,99 | 0,60 → 0,70 |

A memória de vídeo relatada (40,89 MB) não mudou; a imagem permanece carregada com o mapa escondido. São uma única série em uma máquina: o p95 varia entre execuções.

## Testes

Todos sob o supervisor `contained.py`, sem processos remanescentes.

| Verificação | Resultado |
| --- | --- |
| Suíte `minimap` sem janela (formato da CI) | 308 verificações, 0 divergências, pico do job 163 MiB |
| Suíte `minimap` com janela | 309 verificações, 0 divergências, pico do job 489 MiB |
| Regressão `merchant` | 223, 0 divergências |
| Regressão `travel`, com `--legacy-save 1` | 368, 0 divergências |
| Regressão `ui-foundation` | 220, 0 divergências |
| Regressão `quests` | 155, 0 divergências |
| `test_ci_resume.py` / `test_ci_selective.py` | 11/11 e 27/27 |
| Validador independente sobre o banco da suíte com janela | 566/566 |

`Core`, persistência e testes C# não foram reexecutados isoladamente nesta etapa: nenhum arquivo deles mudou. A CI integral reproduzível posterior, registrada em `SRC-121`, concluiu `PASSED 157/157`.

## Limitações e pendências

- O pico registrado em janela (489 MiB) passa do limite de 480 MiB do job; o contador inclui pedidos recusados. A execução terminou sem erro, mas em janela não há folga. A CI roda a suíte sem janela.
- O tempo de desenho mede só a emissão dos comandos pela CPU.
- O mapa mostra o relevo, não a navegabilidade: o corpo tem raio de 0,3 m e quem decide é o Core.
- Na orientação "Câmera", vale o ângulo pedido ao personagem, não o desvio que a câmera faz para contornar obstáculos.
- Uma rotação de câmera iniciada fora continua sobre o desenho do mapa; nas outras partes da janela ela pausa, como nas demais janelas.
- A precisão do clique com o mouse é de um pixel: cerca de 0,13 m no raio de 12 m e 0,29 m na vista da região.
- Nomes que se cruzariam são omitidos (o nome completo aparece ao apontar o marcador).
- Sem linha de rota; criaturas e itens no chão não aparecem.
- Com `movement.click_to_move` falso, o clique no minimapa também não anda.
- Com só o minimapa aberto, `Esc` sai do jogo (comportamento que já existia sem janelas).
- A tecla `N` não entrou na linha de ajuda do rodapé, que já não cabe na tela; o botão fechar e a mensagem ao esconder a informam.
- `PENDING / NOT_AUTHORIZED_TO_IMPLEMENT`: mapa regional e mundial, exploração progressiva, rotas regionais, novas perspectivas de câmera e reformulação visual.

## Encerramento documental (`SRC-121`)

Auditoria limitada às alterações locais estabilizadas confirmou que a nova representação cartográfica continua no cliente Godot: o clique do minimapa chama o mesmo `move-to` já autoritativo, sem busca de caminho nem limite paralelo no cliente. A imagem do relevo e as trilhas decorativas não declaram navegabilidade; conversões mundo/mapa, zoom, orientação e consumo de entrada são verificados pela suíte `minimap`. Core, host, contratos, saves, cenários, fixtures e supervisor não constam das alterações do lote. A etapa `godot-minimap` integra o plano de CI, elevando-o de `156` para `157` etapas.

Evidência do proprietário: execução economic reproduzível `20261227T175355Z-c8987d4e`, `PASSED 157/157`, `cached=0`, `ran=157`, `reused=0`, `leftovers=0`, `elapsed_s=1799.6`, `cpu_s=1212.07`, `min_free_mib=4341`, `max_job_mib=398.9`, `max_sup_mib=33.7`, `git_head=d6770a41edf2`. O proprietário registrou aceite funcional geral, inclusive após distinguir orientação Norte de orientação Câmera; não há resultados individuais adicionais inferidos.

As decisões D56-01–D56-07 permanecem `PROPOSED`: não há autorização comprovada para promovê-las. A solicitação de encerramento menciona cinco interpretações, mas o registro local enumera sete; sem fonte que determine exclusão, as sete são preservadas sem reclassificação. Permanecem as ressalvas de pico de `489 MiB` com janela, meta de redesenho de `0,5 ms` não garantida em todos os quadros, desvio de câmera por obstáculos, precisão do clique, sobreposição/omissão de nomes e demais limitações acima. Melhorias estéticas, formatos circular/quadrado, bússola, marcadores/filtros, limites regionais, preferências locais e trilhas mais naturais são `PROPOSED / NOT_AUTHORIZED_TO_IMPLEMENT`; não prometem navegabilidade.

## Publicação posterior (`SRC-122`)

O LOTE056 foi publicado em `aa693507c0f60554ebba73bfe210e4a2ffc19820`, tag `v0.1.84-lot056`. O estado `NOT_COMMITTED` acima descreve o encerramento documental local anterior e é preservado como histórico; a publicação não transforma D56-01–D56-07 em decisões aprovadas nem autoriza os refinamentos pendentes.

## Roteiro de aceite humano

Abrir com `python -B game/tools/contained.py <godot.exe> --path game/client` (o supervisor encerra após 900 s).

1. Andar e girar a câmera: posição e seta do mapa acompanham o mundo; alternar "Norte"/"Câmera" mantém a coerência.
2. Mudar zoom e orientação: reconhecer terreno, trilhas, personagens e ponto seguro; abrir a legenda.
3. Clicar no mapa perto, atrás da pedra, sobre a pedra e longe: o personagem anda ou a recusa aparece com o motivo.
4. Clicar e rolar a roda sobre o minimapa: não ataca, não coleta, não anda para o ponto atrás da janela nem move a câmera.
5. Arrastar a janela, esconder com `N`, abrir inventário e conversa e usar `Esc`.
6. Salvar (`F5`) durante uma viagem e carregar (`F9`): o destino suspenso aparece no mapa; `Y` retoma e `X` descarta.

Para cada passo, anotar aprovado ou reprovado; nenhum resultado individual é presumido.
