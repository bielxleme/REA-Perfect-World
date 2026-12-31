# LOTE062 — evidências (HUD responsivo)

Fontes `SRC-182` a `SRC-201`, 30 e 31/12/2026. Base `7b0de6a74d19fe062e1e7cec4bb358e3673fc58f`, árvore local sem commit. Estado: **`DIRECTED_TESTS_PASSED`**; aceite combinado `VALIDATED` com ressalvas ([`SRC-199`](#aceite-combinado-src-199-31122026)). [CI integral 178/178](#ci-integral-reproduzível-src-200-31122026) aprovada (`SRC-200`). Commit e tag `PENDING`. [Decisões](../decisions/LOT-062-DECISIONS.md) · [roteiro de aceite](LOT-062-ACCEPTANCE.md).

**Atualização `SRC-202` (31/12/2026):** o lote está **`PUBLISHED / VERIFIED_WITH_CAVEATS`**. "árvore local sem commit", "Commit e tag `PENDING`" e "publicação `PENDING`" neste arquivo são históricos.

## Publicação e referência da CI (conferidas por leitura, 31/12/2026, `SRC-202`)

- Commit `6b301528006326fc70b1ff792e43e73fb991241f`; `HEAD`, `main` local e `main` remota nesse commit.
- Tag anotada `v0.1.93-lot062` (objeto `444948dba7c3fcdf071f0f860937a197b6f927ec`), no mesmo commit.
- O proprietário promoveu a referência padrão da CI para a execução `20261231T151942Z-3c32099f`, `PASSED` 178/178, executada antes do commit sobre `7b0de6a` com as alterações locais. Os ponteiros da execução atual e da última aprovada apontam para ela, e a cópia promovida e a original conferem com o manifesto SHA-256 da evidência (`c4d8d1ee…`).
- A execução do LOTE061 (`20261230T115309Z-9ef9a587`) continua no estado padrão e confere com o seu manifesto (`89242512…`).
- Reversão disponível: os ponteiros anteriores e a execução do LOTE061 foram copiados para fora do repositório na promoção. A simulação da reversão passou nas quatro condições; a reversão não foi executada.
- Antes da promoção, o procedimento foi testado em cópias isoladas dos estados: três ciclos de promoção e reversão, falha no meio da gravação, interrupção com um só ponteiro trocado e bloqueios por adulteração ou por CI mais nova. Uma falha achada no primeiro teste (arquivo temporário que sobrava) foi corrigida antes de repetir a bateria. A ferramenta é privada e não faz parte do repositório.

Ressalvas:

- A CI seletiva com a nova referência **não foi executada**: não há evidência de reaproveitamento a partir dela.
- Os registros da execução promovida apontam para o diretório de estado em que ela rodou, que precisa ser mantido.
- `ci.py` sem ação explícita, depois de uma aprovação, e o `reset` de `ci.ps1` apagam execuções do estado padrão, inclusive a do LOTE061; a cópia privada de `SRC-178` não é afetada.
- O `source_tree_hash` não foi recalculado sobre uma extração do commit publicado; a pendência técnica de `SRC-181` continua.
- Continuam as ressalvas do aceite: 959,2 MiB de 1024 na `hud` em janela; textos de `SRC-197`/`SRC-198` sem validação visual; A3, A4 e parte de A2 e A5 sem teste manual.

## Ambiente

Godot `4.7.2.stable` sem janela, sob `game/tools/contained.py` no perfil econômico (480 MiB), com saves, `APPDATA` e registros do supervisor em pasta temporária fora do repositório. Nenhuma janela do Godot foi aberta.

## Testes dirigidos e regressões

As 26 suítes de `region.tscn` passaram sobre o código final. A contagem de verificações foi comparada com a mesma suíte executada sobre o cliente da base, extraído para pasta temporária.

| Suíte | Base | LOTE062 | Suíte | Base | LOTE062 |
| --- | ---: | ---: | --- | ---: | ---: |
| `hud` (nova) | — | 441 | `minimap` | 308 | 308 |
| `abilities` | 103 | 103 | `npc` | 771 | 771 |
| `behaviour` | 56 | 56 | `quests` | 155 | 155 |
| `combat` | 70 | 70 | `region` | 2147 | 2147 |
| `crafting` | 515 | 515 | `region-map` | 567 | 568 |
| `creatures` | 327 | 327 | `region-persistence` | 44 | 44 |
| `drops` | 93 | 93 | `trainer` | 189 | 189 |
| `drops-crowd` | 116 | 116 | `travel` | 377 | 379 |
| `gear` | 138 | 138 | `ui-foundation` | 220 | 220 |
| `humanoid` | 159 | 159 | `vitality` | 71 | 71 |
| `items` | 110 | 110 | `world` | 58 | 58 |
| `journey` | 157 | 157 | `loot` | 72 | 72 |
| `long-travel` | 292 | 292 | `merchant` | 223 | 223 |

`region-map` e `travel` ganharam as asserções descritas abaixo; nas demais a contagem é a mesma.

Outras conferências:

- `test_ci_resume.py` e `test_ci_selective.py`: 43 testes, `OK`; o plano da CI passa a ter 178 etapas, com `godot-hud`.
- `tools/test_region.py --godot` sobre os novos relatórios: 27 verificações.
- Validador independente sobre os bancos das suítes `hud`, `npc`, `region-map`, `minimap`, `ui-foundation`, `travel`, `long-travel` e `crafting`: 1178/1178; sobre o banco final da suíte `hud`: 631/631.

## Adaptações em testes existentes

| Arquivo | Mudança | Motivo |
| --- | --- | --- |
| `region_map_autoplay.gd` | "no centro da tela" passa a "o mais perto do centro sem cobrir as barras" | D62-05: a 1152×648 o centro exato cobriria a coluna das barras |
| `region_map_autoplay.gd` | o giro de câmera começa abaixo do painel das barras, com asserção de que o ponto é do mundo (+1) | o painel passa a consumir o clique (D62-06) |
| `region_map_autoplay.gd` | o destino do clique em movimento é dado em metros, não em pixels | o mapa ficou menor, e 50 px passaram a cair em terreno intransitável |
| `travel_autoplay.gd` | o clique sobre barra e habilidades é conferido por "é interface" e "nada pedido", no lugar do contador da camada da viagem (+2) | o clique agora para na própria interface e não chega à camada que contava |
| `npc_autoplay.gd` | a câmera gira quando o personagem cai atrás do painel, em dois trechos | sem isso um trecho era pulado sem falhar (771 → 763) |
| `npc_autoplay.gd` | o clique "sobre a conversa" vai para a margem da moldura | com a nova altura da janela, o ponto escolhia uma opção de conversa sem querer |
| `creature_autoplay.gd` | o clique na criatura é feito a 1152×648 e o tamanho é restaurado | sem janela a tela tem 64×64, abaixo do mínimo, e o painel a cobriria inteira |
| `test_ci_resume.py`, `test_ci_selective.py` | 177 → 178 e asserções de `godot-hud` | etapa nova |

**Exceção ao tamanho mínimo:** com `--report`, o mínimo não é aplicado sozinho. A suíte `hud` aplica a regra e pede 640×360; nenhuma suíte perdeu tamanhos ou verificações.

## Defeitos encontrados e corrigidos nos testes

- O rastreador deixava o clique passar.
- O mapa regional passou a exigir rolagem a 1152×648 (coluna de 467 px em 390); a coluna larga resolveu (382 em 390).
- Ajuda e painel técnico criados na abertura quebravam a lista de janelas conferida por `ui-foundation`; passaram a nascer no primeiro uso.
- A suíte `hud` não gravava save, e a etapa `godot-hud` não produziria o banco que declara; ela agora grava, recebe a recusa real do Core depois de `F2` e a encerra com `F9`.
- O trecho pulado de `npc` descrito acima.

## Medições

Retângulos (`x, y, largura × altura`) com alvo selecionado:

| Tela | Barras e avisos | Habilidades | Alvo | Minimapa | Rastreador |
| --- | --- | --- | --- | --- | --- |
| 800×576 | 8, 8, 284×306 | 52, 508, 696×60 | 300, 12, 250×126 | 572, 8, 220×280 | 468, 296, 320×131 |
| 1152×648 | 8, 8, 284×306 | 228, 580, 696×60 | 451, 12, 250×126 | 924, 8, 220×280 | 820, 296, 320×131 |
| 1920×1080 | 8, 8, 308×284 | 556, 1006, 808×66 | 835, 12, 250×126 | 1692, 8, 220×280 | 1588, 296, 320×122 |

A suíte também confere 800×600, 1024×576, 1280×720 e 2560×1080, sem sobreposição entre essas partes.

**Janela externa e área útil** (lidas do Windows, sem abrir o Godot): área útil 1920×1020, escala 125% (120 DPI); uma moldura padrão sem escala leva 800×576 internos a 818×623 externos. O código mede a moldura em execução; o valor real da janela do Godot, o comportamento com a escala de 125% e o arraste até o mínimo são `UNVERIFIED` até o aceite.

**Memória** (pico do job sem janela, uma execução cada, base → LOTE062): de −3,9 a +6,6 MiB; por exemplo `merchant` 186,2 → 189,1, `npc` 176,9 → 179,9, `region-map` 171,2 → 174,1. Sem repetição, não separa efeito de variação. Nada foi medido ao redimensionar uma janela real.

## Interrupções por memória do host

A memória livre caiu por programas do host fora dos testes. Uma execução de `crafting` foi interrompida pelo supervisor (1022 MiB, piso 1024), suítes não foram iniciadas abaixo de 2048 MiB e um teste do planejador da CI falhou por pausa de memória. Os pisos não foram alterados; tudo foi repetido depois com memória suficiente.

## Rodada em janela real (`SRC-184`, 30/12/2026)

Autorizada depois das seções anteriores, que descrevem a rodada sem janela (o "nenhuma janela foi aberta" e o "não executado" abaixo valem para aquela rodada). Perfil interativo de 1024 MiB (`game/tools/play.py`, prazo de 900 s), saves e registros temporários, código sem alteração, configurações do Windows intactas, save real com o mesmo SHA-256, nenhum registro de falha do supervisor e nenhum processo restante. Imagens só do viewport do jogo, em pasta temporária.

Suítes `hud`, `region-map` e `ui-foundation`: código de saída 0. Maximizar, restaurar e o mínimo não são cobertos por elas e foram conferidos por uma sonda numa cópia temporária do cliente.

- **Mínimo:** pedidos de 640×360 ficaram em 800×576; janela externa 818×623, moldura 18×47, área útil 1920×1020, 120 DPI, escala informada pelo Godot 1,00 (os textos não acompanham os 125% do Windows).
- **Modos:** duas voltas mínimo → maximizada (1920×991, normal) → restaurada (compacto), sem sobra de posição ou tamanho.
- **Ao redor do painel:** os pontos à direita, abaixo e na diagonal continuam no mundo. O painel ocupa 18,9% da tela em 800×576 (27,4% com avisos longos) e 4,6% maximizada.
- **Mapa regional sobre o minimapa:** 85% em 800×576, 76% em 800×600, 54% em 1024×576, 35% em 1152×648 e 0% em 1920×1080.

Falhas vistas nas imagens (nenhuma corrigida):

1. 800×576, diário aberto: o painel do alvo é desenhado por cima do título e do texto do diário.
2. 800×576, dois alertas e informações longas: o segundo alerta fica cortado e só se lê rolando. D62-07 ("sempre visíveis") não é cumprida nesse caso.
3. Modo compacto: "Enfraquecimento" quebra no meio da palavra no botão de habilidade.
4. Inventário: a recusa longa termina em reticências.
5. Identificadores ainda visíveis: "hero" sobre o personagem e "tonic" na recompensa do diário.

| Medição de pico do job | MiB de 1024 |
| --- | ---: |
| `hud` com imagens (duas execuções) | 962,4 e 845,1 |
| `hud` sem imagens (duas execuções, uma instrumentada) | 872,1 e 844,0 |
| `region-map` | 664,7 |
| `ui-foundation` | 617,2 |
| sonda de janela | 662,5 |
| mesma sequência de tamanhos e maximizações: base / LOTE062 | 670,2 / 692,2 |

A `hud` passou da meta de 80% nas quatro execuções. A sequência só de redimensionamentos não reproduz o valor. Na amostragem por etapa (memória privada somada, não a medida do job) o maior valor, 815 MiB, foi na etapa das janelas. A causa não está estabelecida: a suíte não existe na base para comparação.

Não verificado: arraste da borda com o mouse, outras escalas do Windows, outro monitor e legibilidade julgada por uma pessoa.

## Não executado (primeira rodada, sem janela)

CI integral; suítes de `main.tscn`, `field.tscn` e `terrain.tscn`, testes .NET e testes Python de ponta a ponta; execuções com janela, imagens (`--shots`) e aceite humano.

## Correção das falhas da janela real (`SRC-185`, 30/12/2026)

Os registros da rodada anterior foram copiados para `REA-private/lote062-janela-rodada1-20261230`, fora do repositório, com `MANIFEST.sha256` (141 arquivos, 85 imagens, conferido). As imagens da primeira execução da `hud` (962 MiB) já tinham sido sobrescritas pelas execuções de medição e não estão na cópia; o relatório dela está.

| Falha | Correção | Verificação nova na `hud` |
| --- | --- | --- |
| Alvo sobre o diário | o diário começa abaixo do painel do alvo quando dividiriam a faixa | sem interseção, nos sete tamanhos |
| Segundo alerta cortado | P62-08: alertas fora da rolagem, inteiros ou contados; lista completa por botão e F4; avisos comuns com altura limitada | linhas e retângulos dos alertas, contagem, lista por extenso, oito críticos |
| "Enfraquecimento" partido | P62-09: botões compactos de 108 px | nenhuma palavra mais larga que o rótulo; fonte 11; nome na dica |
| Recusa com reticências | P62-10: aviso do inventário em várias linhas, fixo abaixo da rolagem | todas as linhas dentro da janela, nos sete tamanhos |
| "hero" e "tonic" | nome sobre cada entidade e na recompensa do diário; F3 mantém os identificadores | rótulos e texto do diário sem identificadores |

Contraprova: numa cópia temporária do cliente, cada uma das cinco correções foi desfeita isoladamente e a suíte reprovou pela falha correspondente (5, 5, 4, 7 e 11 divergências; no caso dos alertas, a coluna passa da barra).

**Limite do mínimo:** em 800×576, com o texto de informações atual, cabe na coluna **um** alerta longo. Com dois críticos, o segundo aparece como "+1 alerta · ver todos (F4)"; com três alertas, "+2". Em 1920×1080 os nove do teste cabem. Os avisos comuns ficam ocultos quando os alertas tomam o espaço (continuam no F3).

### Testes sem janela sobre o código corrigido

- 26 suítes de `region.tscn`: todas passaram. Contagens iguais às da primeira rodada, exceto `hud`, de 441 para 839.
- Cenas `main`, `field` e `terrain`, como na CI (mudaram `main.gd`, `autoplay.gd` e `terrain_autoplay.gd`): as etapas de ponta a ponta, as etapas do Godot e as conferências `--godot` passaram, inclusive `test_region.py --godot` (27 verificações).
- Adaptações: `abilities_autoplay.gd` procura a recusa de recarga nos alertas; `autoplay.gd` e `terrain_autoplay.gd` conferem o rótulo com `tag_name()`, que fora da região continua devolvendo o identificador.
- A execução conjunta em segundo plano foi encerrada pelo Claude Code por pouca memória no sistema, depois de 25 suítes; o restante foi executado em seguida, em primeiro plano, com 4 GiB livres e piso de 2048 MiB por etapa.
- Save real com o mesmo SHA-256 e nenhum processo de Godot ou .NET restante.

### Memória: o que os registros permitem afirmar

| Observação | Valor |
| --- | --- |
| `hud` sem janela (pico do job) | 171–172 MiB |
| `hud` em janela real, código anterior (pico do job) | 844–962 MiB |
| Só tamanhos e maximizações, base / LOTE062 (amostra de memória privada) | 669 / 691 MiB |
| `hud` instrumentada: amostra antes da 1ª etapa → "zonas" → "janelas" | 410 → 676 → 815 MiB |
| Contadores do próprio Godot nessa execução (estática / vídeo) | até 91 / 45 MiB |

O excesso só aparece com janela e renderizador reais. A varredura de tamanhos chega a um patamar parecido na base e no lote; a etapa que abre janelas em vários tamanhos soma mais cerca de 130 MiB na amostra. Os contadores do Godot explicam só uma fração do total. **A causa não está estabelecida** e nada foi otimizado. A suíte corrigida tem mais tamanhos conferidos do que a anterior e **não foi medida em janela**; no pior caso anterior restavam 62 MiB até o limite de 1024, então o supervisor pode interromper uma execução. A próxima rodada deve amostrar por processo e por etapa. Limite de 1024 MiB e meta de 80% inalterados.

### Não executado nesta rodada

CI integral; testes .NET e os testes do planejador da CI (nada deles mudou); execução em janela real do código corrigido; aceite humano.

## Segunda rodada em janela real (`SRC-186`, 30/12/2026)

Código sem alteração (hashes de `game/` iguais antes e depois). Perfil interativo de 1024 MiB, uma pasta por execução com `APPDATA`, save, imagens, registros do supervisor e amostra de memória próprios; a única exceção foi a segunda `hud`, que reutilizou o `APPDATA` da primeira. Save real com o mesmo SHA-256, nenhum registro de falha, alocação negada, interrupção ou processo restante. Cópia em `REA-private/lote062-janela-rodada2-20261230`, com `MANIFEST.sha256` (235 arquivos, 131 imagens, conferido).

| Execução | Verificações | Divergências | Pico do job (MiB de 1024) |
| --- | ---: | ---: | ---: |
| `hud`, `APPDATA` novo | 839 | 0 | 936,5 |
| `hud`, `APPDATA` reutilizado | 839 | 0 | 897,4 |
| `region-map` | 568 | 0 | 621,6 |
| `ui-foundation` | 220 | 0 | 641,7 |
| sonda (cópia temporária do cliente) | 120 | 0 | 662,6 |

### Observado (sonda e parte das imagens)

- As cinco correções aparecem nas imagens: diário abaixo do alvo; alertas inteiros ou contados; "Enfraquecimento" inteiro (rótulo de 102 px, fonte 11); recusa do inventário por extenso; "Herói" e "Tônico".
- Dois críticos (uma recusa real do Core e um resultado incerto injetado) permaneceram depois de 12 s, de uma recusa comum vencida, de oito avisos comuns, de três voltas de maximizar e restaurar e de abrir e fechar a lista. Em 800×576 um aparece inteiro e o outro é contado; maximizada (1920×991), os dois.
- F4 abre e fecha a lista, `Esc` fecha, o botão abre; a lista ficou dentro da tela ao maximizar e restaurar com ela aberta.
- Oito críticos: um visível em 800×576, 800×600 e 1024×576, dois em 1152×648, oito em 1920×1080 (coluna até y=913, barra em 958). A lista traz todos; em 800×576 é preciso rolar.
- `F9` encerrou os críticos. Um `F5` atendido encerrou um resultado incerto de movimento injetado.
- Mínimo: pedido de 640×360 ficou em 800×576 (externa 818×623).

### Ressalvas

- Em 800×576, o nome "Mercadora Tessa" atravessa os botões 4 e 5 quando a câmera a põe atrás da barra, que é translúcida. Já aparecia nas imagens da rodada anterior; não conferido na base.
- A área de avisos comuns, no mínimo e com um alerta, mostra cerca de uma linha e rola.
- O resultado incerto da sonda é injetado: não se derrubou o Core com janela aberta.
- Não verificado: arraste da borda com o mouse, clique físico, outras escalas do Windows, outro monitor e legibilidade julgada por uma pessoa.

### Memória

A `hud` passou da meta experimental de 80% nas duas execuções; a margem até o limite foi de 87,5 MiB no pior caso. Na amostra por processo (memória privada, a cada 250 ms mais o tempo da consulta), o processo `godot` chegou a 905 e 866 MiB e os dois `dotnet` somaram no máximo 53 MiB; no instante do maior total, o `godot` respondia por cerca de 97%. Nas demais execuções o `godot` ficou entre 590 e 632 MiB. Os contadores do Godot na sonda foram até 86 MiB (estática) e 69 MiB (vídeo). O excesso está no processo gráfico; **a causa não está estabelecida**, e uma execução de cada não separa o efeito do `APPDATA` reutilizado da variação. Limite e meta inalterados.

## Correções antes do aceite (`SRC-187`, 30/12/2026)

Só no cliente: `hud_layout.gd`, `ability_bar.gd` e a suíte `hud_autoplay.gd`. Sem Core, contratos, saves, renderizador ou supervisor.

**Alertas.** O salvar apagava o resultado incerto de outra ação. A revisão achou mais dois casos na mesma regra: qualquer resposta tardia apagava todos os incertos, e o `F2` apagava os críticos antes de o Core confirmar a sessão nova. A regra atual está nas [decisões](../decisions/LOT-062-DECISIONS.md). No fluxo real o canal recusa novos pedidos enquanto um está incerto; por isso o `F5` sobre um movimento incerto, visto em `SRC-186`, só ocorria com o aviso injetado pela sonda.

**Barra.** Os fundos do tema padrão são translúcidos, e o `hover_pressed` só desenha a borda (o botão ficava vazado enquanto seguro). Agora são opacos.

**Testes novos na `hud`:** regra de cada alerta, com um `F5` atendido de verdade; um caminho real com host atrasado em 250 ms (tentativa de reconectar, tick incerto, `F5` recusado pelo canal, resposta tardia); fundos opacos em cada estado. A comparação de imagem, com rótulos do mundo atrás de cada botão, precisa de janela: **escrita e ainda não executada** (marcada como não executada na saída).

**Contraprova** em cópias temporárias: salvar apagando tudo, 31 divergências; `F2` apagando na tentativa, 2; resposta tardia apagando todos, 1; barra translúcida, 36.

**Regressões sem janela:** as 26 suítes de `region.tscn` passaram. `hud` foi de 839 para 962 verificações; as outras 25 têm a mesma contagem. As cenas `main`, `field` e `terrain` não carregam os arquivos alterados e não foram repetidas. A memória livre do host caiu abaixo do piso de 2048 MiB no meio da bateria: as etapas não iniciadas, e duas que falharam por falta do cenário gerado, foram repetidas quando a memória voltou; o piso não mudou. Pico do job da `hud` sem janela: 175,5 MiB.

**Não executado:** janela real deste código; CI integral; validador independente e `test_region.py --godot`; aceite humano.

## Confirmação em janela real (`SRC-188`, 30/12/2026)

Código versionado sem alteração (hashes de `game/` iguais). Duas cópias temporárias do cliente com o mesmo roteiro extra no fim da suíte `hud` (botão pressionado, conjuração, efeitos e o aviso de descarte) e que diferem só em `ability_bar.gd`: a atual e a sem a correção. Perfil interativo de 1024 MiB, pastas, `APPDATA` e saves por execução; save real inalterado; nenhum processo restante. Cópia em `REA-private/lote062-janela-rodada3-20261230`, com `MANIFEST.sha256` (163 arquivos, 106 imagens, conferido).

| Execução | Verificações | Divergências | Pico do job (MiB) |
| --- | ---: | ---: | ---: |
| barra atual | 983 | 0 | 907,8 |
| contraprova, barra antiga | 983 | 49 (esperado) | 916,1 |

- Atual: rótulos do mundo atrás não mudam a imagem do botão no estado normal e pressionado (`Golpe potente` e `Enfraquecimento`), da conjuração e da linha de efeitos. Antiga: mudam em todos, e a comparação dos sete botões reprova; as demais divergências são as das molduras translúcidas.
- Os rótulos aparecem nos vãos de 4 px entre os botões, sem cobrir texto.
- O efeito exibido é sintético, desenhado pelo caminho normal da barra.
- "Pressionado" foi o estado sem cursor sobre o botão (`draw_mode` 1); o `hover_pressed` é conferido só pelas molduras.
- Com cinco alertas de origens diferentes, um tique confirmado encerrou só "descartado sem envio: advance".
- O fundo dos botões ficou quase preto, e os não aprendidos se distinguem pouco pelo fundo; o texto "não aprendida" os identifica.
- Pico acima da meta experimental de 80% nas duas; causa não estabelecida.

## Aceite humano parcial (`SRC-189`, 30/12/2026)

**Resultado:** funcionalidades com avaliação favorável; **organização visual `REJECTED`** (não aprovada). O aceite do lote segue `PENDING`. O resultado de cada um dos 18 passos não foi informado.

Problemas apontados pelo proprietário:

1. Painel esquerdo excessivamente grande, misturando atributos atuais, estados, informações técnicas e histórico de acontecimentos.
2. Textos de identificação dos itens no mundo desproporcionais em resoluções maiores.
3. Interface com aparência excessivamente técnica.

Sessão registrada em `REA-private/aceite-062-20261230-153900` (base `7b0de6a` com as alterações locais): saída 0, 1466 s, pico do job 651,0 MiB de 1024 (63,6%), mínimo livre 2467 MiB, nenhum registro do supervisor, save real inalterado. Não há imagens nem registro das ações da sessão.

Análise de código, não medida: os rótulos de itens, do saque e da viagem usam `fixed_size`, e a altura deles acompanha a altura da janela (rótulo de item: cerca de 20 px em 648 e 33 px em 1080), enquanto o texto do HUD fica em px constantes.

## Maquete visual (`SRC-190`, `SRC-191`, 30/12/2026)

Cópias temporárias do cliente; código versionado e save real inalterados; duas janelas no perfil interativo (picos de 635,9 e 591,2 MiB de 1024), nenhum processo restante. Imagens, fontes e `comparativo.html` em `REA-private/lote062-maquete-20261230`. Aprovação visual `PENDING`.

| Medida | Atual | Maquete |
| --- | --- | --- |
| Painel esquerdo, 800×576 (px) | 284×418 | HUD 246×85 e alerta 280×75 |
| Texto de item no mundo, 576 e 1080 (px) | 17,7 e 33,1 | 14 e 20 |
| Maior nome no mundo, 576 e 1080 (px) | 49 e 92 | 15 e 22 |

- Nenhuma sobreposição entre os painéis medidos; clique no botão da barra e no histórico e coincidência entre ponteiro e projeção conferidos em todas as variações.
- **Escala global:** todas as variações inteiras. Em 1,25 o histórico cabe ao lado da barra; em 1,0 o texto fica pequeno; em 1,5 o histórico sobe e cobre o mundo.
- **Tema:** ajuste de 255 controles um a um; o desenho do mapa não acompanha e o custo das habilidades é cortado no rodapé.
- **Recomendação (`PROPOSED`):** escala global, 1,0 abaixo de 900 px de altura e 1,25 em 1080; 1,5 ou mais só depois de avaliado em tela maior.
- Limitações: as imagens mostram 1000/1000 nas barras (erro da maquete, corrigido e conferido só sem janela); XP sem número nas imagens; o texto dos alertas segue técnico; a imagem em tema 1,5 tem um alerta a mais, resíduo do teste de clique; histórico e itens são dados de exemplo; alturas de texto são nominais, calculadas da câmera; 1440 px ou mais não foi avaliado.

### Execução final (`SRC-192`)

Uma janela, cópia temporária, escala global 1,0 em 800×576 e 1,25 em 1920×1080; pico do job 658,8 MiB de 1024; 26 verificações, 0 divergências; código versionado e save real inalterados. Imagens em `REA-private/lote062-maquete-20261230/final`.

- Vida 90 / 90, Energia 35 / 35 e XP 0 / 100 corretos; histórico recolhido e aberto; alerta em linguagem de jogador; texto técnico preservado no F3; nenhuma sobreposição entre os painéis medidos.
- Só o alerta de movimento incerto aparece nas imagens; as outras frases amigáveis não foram exibidas. Na maquete o F4 mostra o texto técnico.
- O F3 aberto cobre parte do mapa e do rastreador em 800×576.
- Aprovação visual `PENDING` (concedida depois, em `SRC-193`).

## Implementação da revisão visual (`SRC-193`, 30/12/2026)

**Sem janela**, sob o supervisor, saves e `APPDATA` temporários; `HEAD` `7b0de6a` com as alterações locais; save real inalterado; nenhum processo restante. **Nada desta revisão foi visto em janela:** aparência, legibilidade, nitidez em 1,25, comparação de imagem da barra e memória em janela estão `PENDING`.

| Grupo | Resultado |
| --- | --- |
| `hud` | 1699 verificações, 0 divergências, 1 não executada (pixels). Antes: 962 no mesmo modo. |
| 25 outras suítes da região | Mesmas contagens de antes, 0 divergências. |
| `main`, `field`, `terrain` (16 etapas, como na CI) | Saída 0, 0 divergências; não haviam sido rodadas na rodada anterior. |

O aumento da `hud` vem das verificações novas: escala e passagem em 900 px, ponteiro em px lógicos, estado compacto, alertas à parte, F3/F4, histórico (categorias, limite, recolher em sete tamanhos), textos do mundo, contraste da barra e cliques sobre os novos painéis. Verificações antigas ligadas ao layout anterior (larguras 280/260, avisos roláveis) foram reescritas para o novo, não removidas.

**Contraprovas** (cópias temporárias do cliente, suíte `hud`), todas detectadas:

| Defeito introduzido | Divergências |
| --- | --- |
| Histórico e alertas fora da proteção de cliques | 4 |
| Categoria ignorada | 3 |
| Recolhido sem descer | 5 |
| F3 sem o texto técnico dos alertas | 1 |

Primeiras execuções com falhas, e a correção:

- `hud`: os textos do mundo não eram limitados (a câmera nasce depois do HUD). Código corrigido; a falha aparece nas quatro resoluções na primeira execução.
- `travel`, `region-map` e `npc`: pontos clicados no mundo ficaram atrás do histórico aberto. **É uma mudança de comportamento, não só de teste:** ali o clique agora é do painel. `travel` e `npc` recolhem o histórico; `region-map` escolhe um ponto acima dele. `long-travel` falhava por partir do save truncado de `travel`.
- `travel` terminou com saída 0 **sem resumo** (um `Esc` da suíte sem janela aberta fecha o jogo): a saída sozinha não basta, e a conferência passou a exigir o relatório e a contagem.
- `world` deu 60 verificações sobre um banco já usado; regenerado o cenário, 58, como antes.

A saída da primeira execução falha de `npc` (721 verificações, 40 divergências) foi sobrescrita pela repetição; as das outras estão em `REA-private/lote062-revisao-20261230/sem-janela`, com `MANIFEST.sha256`.

Não rodados: CI integral, validador independente, `test_region --godot` e os testes Python da CI (os arquivos deles não mudaram nesta revisão).

**Limitação histórica (`SRC-194`):** a saída original da primeira execução falha de `npc` não existe mais e não será reconstruída; ficam só os números acima, anotados na ocasião.

## Janela real da revisão visual (`SRC-194`, 30/12/2026)

Perfil interativo de 1024 MiB (`play.py`, prazo de 900 s), uma pasta por execução com `APPDATA`, saves, imagens, registros do supervisor e amostra de memória. Código funcional sem alteração (hashes de `game/client` e `git status` iguais antes e depois das execuções); save real com o mesmo SHA-256; nenhum registro de falha nem processo restante. Cópia em `REA-private/lote062-janela-revisao-20261230`, com `MANIFEST.sha256` (150 arquivos, 117 imagens, conferido).

| Execução | O que é | Verificações | Divergências | Imagens | Pico do job (MiB de 1024) |
| --- | --- | ---: | ---: | ---: | ---: |
| `01-hud` | suíte do repositório | 1706 | 0 | 46 | 953,3 |
| `02-region-map` | suíte do repositório | 568 | 0 | 9 | 666,3 |
| `03-ui-foundation` | suíte do repositório | 220 | 0 | 7 | 694,2 |
| `04-capturas` | roteiro temporário com erro de sintaxe (nomes repetidos); parado, sem imagens | — | — | 0 | — |
| `05-capturas` | o mesmo roteiro corrigido, em cópia temporária | 66 | 0 | 50 | 729,7 |
| `06-itens` | itens **injetados** no chão, em cópia temporária | 14 | 0 | 5 | 682,6 |

As cópias diferem do cliente do repositório só pelo roteiro acrescentado e pela linha de `region.gd` que o carrega. Em `05`, combate, números de dano e o "4 de Ouro" vieram do Core; alertas e mensagens de exemplo foram injetados.

**Observado:**

- Escala: 1,0 em 800×576, 1280×720, 1599×900, 1600×899 e 1599×904; 1,25 em 1600×900, 1600×904 e 1920×1080; ida e volta sem sobra.
- Altura na tela: itens 14 px (576 e 720), 17,1 (900) e 20 (1080). Nomes: até 19,8 px em 900, e 6–9 px nos distantes.
- Histórico: no fim, acompanha a mensagem nova; recolhido, recebe e mostra tudo ao reabrir; rolado para cima, **a mensagem nova leva de volta ao fim** (UX-01). A roda sobre ele não muda o zoom. Recolhido não há aviso de mensagem nova.
- A dica de conversa é desenhada sobre o histórico em 800×576 (UX-02); o histórico aberto cobre itens do chão (UX-03).
- F3 com o texto técnico na ordem do F4; F4 igual ao HUD; conversas, inventário, diário e mapa fora do estado, dos alertas e da barra.

**Memória:** a `hud` chegou a 953,3 MiB (93,1% de 1024; margem de 70,7 MiB), acima da meta experimental de 80%; o processo `godot` chegou a 921 MiB de memória privada. As demais ficaram entre 65% e 72%. Faixa parecida com as rodadas anteriores (844–962 MiB); **causa não estabelecida**, nada otimizado, limite e meta inalterados.

**Não verificado:** arraste da borda, clique físico, outras escalas do Windows, outro monitor, telas acima de 1920×1080 (salvo a captura 2560×1080 da `hud`) e legibilidade julgada por uma pessoa. A avaliação visual do proprietário está `PENDING`. Sugestões: [avaliação de Game UI/UX](LOT-062-UX-REVIEW.md).

## Últimas correções de UI/UX (`SRC-195`, 30/12/2026)

Só no cliente: `hud_history.gd`, `hud_layout.gd`, `ability_bar.gd`, `quest_layer.gd` e a suíte `hud_autoplay.gd`. Sem Core, host, contratos, saves, cenários, supervisor, renderizador ou limites de perfil. GOV-005: `RichTextLabel`, `Label` e `StyleBoxFlat` do próprio Godot; nenhuma dependência ou pesquisa externa.

**Sem janela**, sob `contained.py` (480 MiB), saves e `APPDATA` temporários, `HEAD` `7b0de6a` com as alterações locais. **Nada desta correção foi visto em janela real.**

| Grupo | Resultado |
| --- | --- |
| `hud` | 1933 verificações, 0 divergências (antes, 1699); pico do job 182,0 MiB de 480. |
| 25 outras suítes da região | 0 divergências, mesmas contagens da rodada anterior. |

`main`, `field` e `terrain` não carregam os arquivos alterados e não foram repetidas. Depois das 25 suítes houve um ajuste de frase nas recusas do `F7` (`hud_layout.gd`) e a redução da etapa nova da dica para quatro tamanhos e quatro capturas; só a `hud` foi repetida depois deles.

**Medido na `hud`:** em 800×576, 800×600 e 1024×576 a dica centrada cairia sobre o histórico e passa para x = 376; nos sete tamanhos da rodada em que isso foi medido, não houve outro desvio.

**Contraprovas** (cópias temporárias do cliente, suíte `hud`), todas reprovadas pela falha correspondente: sem guardar a posição de leitura; dica sempre centrada; recusa de save sem tradução; histórico vazio em tamanho cheio; número dentro do nome; sem marca de resolvido.

**Falhas nas primeiras execuções, e a correção:**

- A suíte ficou parada cerca de 11 minutos sem saída: um nome de função repetido (`_wheel`) impedia o script de carregar, e o cliente sem janela não fecha sozinho. Os quatro processos iniciados para o teste foram encerrados pelo identificador.
- A plaqueta do atalho encostava 1 px no nome e o nome entrava 1 px na faixa do custo; corrigidas as três medidas.

**Ambiente:** memória livre entre 5,4 e 6,4 GiB; piso de 2048 MiB inalterado. Saídas em `REA-private/lote062-correcoes-20261230`, com `MANIFEST.sha256` (138 arquivos, conferido).

**Não executado:** janela real, avaliação de Game UI/UX das imagens novas, aceite humano, CI integral, validador independente, `test_region --godot` e os testes Python da CI (os arquivos deles não mudaram). A memória da `hud` em janela, que já chegava a 953,3 de 1024 MiB, **não foi medida** com as etapas novas: o supervisor pode interromper a execução.

## Auditoria de pré-publicação (`SRC-201`, 31/12/2026)

Somente leitura de Git, código e evidências; sem CI, staging, commit, tag, push, reset ou troca de referência.

- `HEAD`, `main` e `origin/main` em `7b0de6a`; índice e stash vazios. Última tag, local e remota, `v0.1.92-lot061`; a próxima pela convenção é **`v0.1.93-lot062`**, anotada.
- 38 candidatos (28 modificados e 10 novos), todos texto; no texto acrescentado, sem usuário, máquina, e-mail, segredos, saves, logs ou artefatos de CI.
- Os 893 arquivos de `game/` e `toolkit/` são os validados pela CI; `source_tree_hash` `5e41c592…` igual. Depois da CI só mudaram documentos.
- Manifestos SHA-256 das pastas privadas do lote conferidos; `SRC-182` a `SRC-201` no manifesto e no inventário, sem duplicata.
- O commit normaliza o fim de linha para LF; o conteúdo é o mesmo. A reprodutibilidade do `source_tree_hash` a partir do commit segue `PENDING` (`SRC-181`).
- Ressalvas e pendências mantidas: 959,2 MiB de 1024 na `hud` em janela; textos de `SRC-197`/`SRC-198` sem validação visual; A3, A4 e parte de A2 e A5 sem teste manual; TEC62-01; UX-17 a UX-20; FUT62 e observabilidade só conceituais; referência padrão da CI ainda no LOTE061.

## CI integral reproduzível (`SRC-200`, 31/12/2026)

Execução `20261231T151942Z-3c32099f`: **`PASSED`, 178/178**, `cached=0`, `reused=0`, nenhuma etapa pulada. `HEAD` `7b0de6a74d19fe062e1e7cec4bb358e3673fc58f` (`VERIFIED`) com as alterações locais do LOTE062; `source_tree_hash` `5e41c5929c618b5e1484323740ae1c13c1dfbd7905c8ede69a0d74e83bcc8648`. Perfil Econômico, `ci.ps1 start -Reproducible`.

| Medida | Valor |
| --- | --- |
| Início / fim (hora local) | 12:19:40 / 13:00:16 |
| Soma das etapas | 2384,0 s |
| Falhas, interrupções, pausas ou retomadas | nenhuma |
| Memória livre mínima | 4118 MiB (piso 2048) |
| Maior pico do job | 395,9 de 480 MiB (`contained-tests`); `drops-end-to-end` 337,4; `godot-hud` 181,2 |
| Maior pico do supervisor | 32,7 MiB |
| Processos sobreviventes | 0 |

| Conferência (auditoria só por leitura) | Resultado |
| --- | --- |
| Árvore antes e depois: 1348 arquivos, `HEAD`, referências, índice e `source_tree_hash` | iguais; nada em staging |
| Fingerprints de ferramentas e dependências | iguais aos recalculados |
| Checkpoints e saídas declaradas | 178 selos válidos; 253 saídas presentes e sem alteração |
| Códigos de saída | 0 em 123 etapas; 2, o esperado, em 55 |
| `repro-copy` e `game/` | 774 arquivos em cada, sem diferença |
| Testes | Core 808, persistência 188, SimLab 53, contenção 61, retomada 15, seletivo 28, validador 53; sem falha |
| Suíte `hud` (`godot-hud`, sem janela) | 1943 verificações, 0 divergências |
| Validação independente | contratos 3262/3262, SimLab 644/644; fim a fim SimLab 72/72 |
| Vulnerabilidades | 11 projetos, nenhuma |
| Registros do supervisor | 55 recusas esperadas e 3 quedas provocadas pelos testes; nenhuma alocação negada nem processo não aberto; 23 internos da etapa 18 à parte |
| Save real | pasta inteira (23 arquivos) sem alteração; a CI usou `APPDATA` isolado |
| CIs anteriores | os 6513 arquivos do estado padrão sem alteração |

**Referência da CI:** para não sobrescrever os ponteiros anteriores, a execução usou um diretório de estado próprio (`Rea\ci-state-lote062`). O ponteiro padrão continua em `20261230T115309Z-9ef9a587` (LOTE061).

**Preservação:** `REA-private/lote062-ci-20261231-121926`, com a execução, os registros, os retratos antes e depois e a auditoria; 3530 arquivos conferidos, `MANIFEST.sha256` `c4d8d1ee0ce8432cd30896f5bab8fc75be961d4c654aef8071f9ea94c06571f7`.

A CI roda o Godot sem janela: não mede a memória em janela nem valida o visual. As ressalvas abaixo continuam.

## Aceite combinado (`SRC-199`, 31/12/2026)

Critérios e cobertura: [aceite](LOT-062-ACCEPTANCE.md). Nenhum teste nem janela foi executado nesta consolidação; o código não mudou.

**Sessão humana** (`REA-private/aceite-062-final-20261231-112416`), perfil interativo `EXPERIMENTAL`:

| Medida | Valor |
| --- | --- |
| Duração | 2090 s, com períodos de inatividade |
| Pico de memória do job | 488,2 MiB de 1024 (47,7%) |
| Memória livre no início / mínima | 5735 / 2925 MiB |
| Código de saída | 0 |
| Save real | inalterado |
| Registros do supervisor / processos restantes | 0 / 0 |

- A pasta tem `resumo.txt`, `jogo.txt`, `base.txt`, `arvore.txt` e `saves.db`; **não tem imagens nem registro das ações na tela**. A revisão visual é a do gestor, como informada em `SRC-199`.
- Uma cópia do `saves.db` mostra duas gravações atendidas (ticks 62381 e 62395). Isso não prova que algum alerta foi visto. O proprietário informou que não soube dispará-los.
- O pico baixo desta sessão **não substitui** o da `hud` em janela, que redimensiona e abre janelas em vários tamanhos.
- SHA-256: `resumo.txt` `52f80e03…`, `jogo.txt` `eb43564b…`, `saves.db` `74a87760…`.

**Ligação com o código atual:** `hud_layout.gd` e `hud_autoplay.gd` têm os mesmos SHA-256 registrados em `SRC-198`. Entre os arquivos listados na janela de `SRC-196`, só esses dois mudaram depois dela (frases de `SRC-197` e `SRC-198` e as suas verificações). A última `hud` sem janela sobre eles é a de `SRC-198`: 1943 verificações, 0 divergências.

**Ressalvas mantidas:**

- Memória: **959,2 MiB de 1024** na `hud` em janela (`SRC-196`), margem de 64,8 MiB, acima da meta experimental de 80%; causa não estabelecida.
- Textos do save danificado e do F4 (`SRC-197`, `SRC-198`): **sem validação visual**.
- Não verificado: arraste da borda, outras escalas do Windows, outro monitor.
- TEC62-01 `PENDING`.

## Texto do F4 sobre o autosave (`SRC-198`, 31/12/2026)

`hud_layout.gd` (frase do F4) e a `hud_autoplay.gd` (caso vindo do autosave). `hud` sem janela: 1943 verificações, 0 divergências; validação documental. Recusa injetada pela suíte; **não visto em janela** nem repetido com o Core real. TEC62-01 registrada. Saídas em `REA-private/lote062-texto-src198-20261231`.

## Correção textual de P62-18 (`SRC-197`, 31/12/2026)

Só texto em `hud_layout.gd` e duas asserções na `hud_autoplay.gd`. `hud` **sem janela** (480 MiB): 1935 verificações, 0 divergências, pico 182,4 MiB; a recusa é o código `SAVE_CORRUPTED` injetado pela suíte. **Não repetidos:** janela real (a frase nova não foi vista na tela), recusa real do Core, as demais suítes e a CI integral. Saídas em `REA-private/lote062-texto-src197-20261231`.

**Ressalva de memória:** 959,2 de 1024 MiB na `hud` em janela (`SRC-196`, abaixo); não medida de novo.

**Observado e não alterado:** se o save danificado for o **autosave**, a mesma frase oferece o `F8`, que recupera o save manual, não o autosave. O comportamento é anterior a esta correção.

## Janela real das últimas correções (`SRC-196`, 30/12/2026)

Autorizada pelo proprietário depois de a auditoria independente do Codex apontar que as 117 capturas anteriores antecediam `SRC-195`. Perfil interativo (1024 MiB), saves e `APPDATA` isolados, limites inalterados. Código de cliente idêntico antes e depois (122 hashes, DLLs inclusas); save real inalterado.

| Suíte em janela | Verificações | Divergências | Pico do job | Capturas |
| --- | --- | --- | --- | --- |
| `hud` | 1940 | 0 | 959,2 MiB (margem 64,8) | 50 |
| `region-map` | 568 | 0 | 671,2 MiB | 9 |
| `ui-foundation` | 220 | 0 | 717,2 MiB | 7 |

**Situações que as suítes não fotografam:** roteiro temporário numa cópia do cliente (só muda a linha que carrega o script em `region.gd`), sem nada injetado — mensagens, recusas, recarga e save danificado vêm do Core. Para o `SAVE_CORRUPTED`, o hash da última revisão foi alterado só no banco isolado; o `F8` recuperou a anterior.

| O que se conferiu | Resultado em janela |
| --- | --- |
| Leitura do histórico | Rolado, continua na mesma linha quando chega mensagem; no fim, acompanha, inclusive depois de redimensionar (1920↔800 e 1280→800). |
| Dica de interação | Fora do histórico junto à Tessa e ao Caio; ver UX-13 sobre o rastreador. |
| Alertas e saves | Sem slot nem código no HUD; riscos no F4; texto técnico no F3. |
| Vazio e recolhido | Só o cabeçalho; recolhido continua assim após `F2` e nova recusa. |
| Atalhos e P62-17 | Número separado; botões 108×66 no compacto e 112×66 maximizado. |
| P62-16 | Linha marcada "· resolvido" depois de `F9` e de `F8`, sem outra linha. |
| P62-18 | Recusa real com `F8` no alerta e o que ele não recupera no F4. |

**Outras conferências:**

- Validador independente sobre os bancos das três suítes: 713/713; só o da `hud`: 644/644. O banco danificado de propósito ficou de fora.
- `test_ci_resume.py` 15, `test_ci_selective.py` 28, `test_validate_contracts.py` 53 e `test_contained.py` 61: todos `OK`.
- `region`, `humanoid`, `creatures` e `region-persistence` refeitas sem janela; `test_region.py --godot`: 27 verificações.
- Validação documental: 1310 verificações antes destes registros.

**Ocorrências durante a janela, todas do roteiro temporário:**

- A primeira execução teve 2 divergências: o Windows retirou as aspas do código passado como argumento e o banco não foi danificado. Repetida com o código em arquivo.
- Uma sonda ficou parada 620 s (nome de função repetido, sem `--check-only` antes) e foi encerrada pelo identificador; outra foi recusada por pedir prazo menor que 300 s.
- Nas fotos de dica da suíte `hud`, a última linha do histórico aparece cortada: a etapa de cliques roda a roda sobre ele antes, e ele fica em leitura. Não é defeito; as capturas selecionadas vêm do roteiro temporário.

Saídas em `REA-private/lote062-janela-src195-20261230`: 12 capturas em `00-selecao`, com `MANIFEST.sha256`. Sugestões: [avaliação de Game UI/UX](LOT-062-UX-REVIEW.md).

**Não verificado:** arraste da borda, clique físico, outras escalas do Windows, outro monitor, altura do rastreador com texto maior, legibilidade julgada por uma pessoa. CI integral e aceite humano `PENDING`.
