# LOTE062 — HUD responsivo

Fontes `SRC-182` (auditoria e plano) e `SRC-183` (autorização), 30/12/2026. Base `7b0de6a74d19fe062e1e7cec4bb358e3673fc58f` (código funcional `v0.1.92-lot061`). Estado: **`AUTHORIZED / IMPLEMENTED_LOCAL / DIRECTED_TESTS_PASSED`** (sem janela e em janela real; [evidências](../history/LOT-062-VALIDATION.md)). Aceite combinado `VALIDATED` com ressalvas (`SRC-199`); CI integral 178/178 aprovada ([`SRC-200`](../history/LOT-062-VALIDATION.md#ci-integral-reproduzível-src-200-31122026)); commit, tag e push `PENDING`. [Roteiro de aceite](../history/LOT-062-ACCEPTANCE.md).

**Atualização `SRC-202` (31/12/2026):** **`PUBLISHED / VERIFIED_WITH_CAVEATS`** — commit `6b301528006326fc70b1ff792e43e73fb991241f`, tag `v0.1.93-lot062`, na `main` local e remota; referência padrão da CI promovida pelo proprietário. "commit, tag e push `PENDING`" acima é histórico. TEC62-01 segue `PENDING` e UX-17 a UX-20 `PROPOSED`. [Publicação e ressalvas](../history/LOT-062-VALIDATION.md#publicação-e-referência-da-ci-conferidas-por-leitura-31122026-src-202).

## Aceite combinado (`SRC-199`, 31/12/2026)

| ID | Estado | Decisão |
| --- | --- | --- |
| A62-01 | `APPROVED` | Opção D: o aceite do lote combina as evidências humanas e automatizadas. Substitui, só neste lote, a exigência de julgamento humano de todo o roteiro A1–A7 (`SRC-197`). Justificativa: o proprietário não soube disparar os alertas. Impacto: A3, A4 e parte de A2 e A5 sem teste manual comprovado. |

Consolidado sem critério A1–A7 descoberto ([cobertura](../history/LOT-062-ACCEPTANCE.md)). Ressalvas: 959,2 MiB de 1024 na `hud` em janela; textos de `SRC-197`/`SRC-198` sem validação visual. UX-17 a UX-20 `PROPOSED / NOT_AUTHORIZED_TO_IMPLEMENT` ([cruzamento](../history/LOT-062-UX-REVIEW.md)). `SRC-199` e A62-01 foram confirmados pelo proprietário em `SRC-200`, que autorizou a CI integral (executada e aprovada). Os "Aceite humano `PENDING`" nas seções abaixo são históricos.

**Aceite parcial (`SRC-189`):** funcionalidades com avaliação favorável; a organização visual foi `REJECTED`. O proprietário pediu a revisão do planejamento (`PROPOSED / NOT_AUTHORIZED_TO_IMPLEMENT`); as decisões abaixo continuam vigentes até que outra decisão as substitua.

## F4 do save danificado (`SRC-198`, 31/12/2026)

O resultado de `SRC-197` está `APPROVED`. O F4 passa a dizer que o `F8` tenta recuperar uma cópia íntegra da **gravação manual, não do autosave** (`IMPLEMENTED_LOCAL / DIRECTED_TESTS_PASSED` sem janela). A frase do alerta, os mecanismos de recuperação, a persistência e o contrato do Core não mudaram.

| Pendência técnica | Estado |
| --- | --- |
| TEC62-01 — recuperação específica de autosaves (hoje o `F8` só atende o slot manual). | `PENDING / NOT_AUTHORIZED_TO_IMPLEMENT` |

## Decisão depois da revisão visual (`SRC-197`, 31/12/2026)

| ID | Estado | Decisão |
| --- | --- | --- |
| P62-16, P62-17 | `APPROVED` | Como implementadas. |
| P62-18 | `APPROVED` com condição, **cumprida** (`IMPLEMENTED_LOCAL / DIRECTED_TESTS_PASSED` sem janela) | A frase deixa de garantir a recuperação: "A gravação está danificada. Pressione F8 para tentar recuperar uma cópia anterior." O F4 diz que depende de existir uma cópia íntegra e que o que veio depois dela pode se perder. Regras de recuperação sem mudança. |

A organização visual está aprovada para o estágio atual. UX-12 a UX-16, FUT62-05 (cura nominal e efetiva) e FUT62-06 (espaço do minimapa) são `APPROVED_CONCEPTUALLY / NOT_AUTHORIZED_TO_IMPLEMENT`; a padronização das informações do mundo entra em FUT62-01/02 ([cruzamento](../history/LOT-062-UX-REVIEW.md)). Aceite humano A1–A7 `PENDING`.

**Ressalva de memória mantida:** a `hud` em janela chegou a **959,2 MiB de 1024** (`SRC-196`), margem de 64,8 MiB. Limite inalterado.

## Últimas correções de UI/UX (`SRC-195`, 30/12/2026): `APPROVED / IMPLEMENTED_LOCAL / DIRECTED_TESTS_PASSED` sem janela

Autorizadas pelo proprietário depois da revisão das imagens pelo ChatGPT. Conferidas em janela real em `SRC-196` (suítes `hud`, `region-map` e `ui-foundation`); aceite humano `PENDING`, e P62-16 a P62-18 continuam para aprovação ([evidências](../history/LOT-062-VALIDATION.md), [aceite](../history/LOT-062-ACCEPTANCE.md)). A **barra de XP foi considerada funcional** pelo proprietário e não foi alterada.

| Ajuste | Como ficou |
| --- | --- |
| Leitura do histórico | Quem está no fim acompanha as mensagens novas; quem subiu continua na mesma linha, com mensagem nova, alerta, marca de resolvido, corte do limite de 200 e histórico recolhido. |
| Dica de interação | Continua centrada acima da barra; quando cairia sobre o histórico, passa para a direita dele (sem largura para isso, para cima). |
| Alertas | Sem nomes de slot nem códigos; recusas de save em frase curta com as teclas; o F4 explica o que cada opção faz e o que se perde; o F3 guarda o texto técnico. "Nada é repetido sozinho" aparece uma vez, no F4. |
| Histórico vazio e recolhido | Vazio, só o cabeçalho; com conteúdo, a altura acompanha as linhas até o limite anterior. Recolhido pelo jogador, nenhuma mensagem, alerta ou sessão nova o reabre. |
| Atalhos das habilidades | O número fica numa plaqueta no canto, fora do texto do nome. |

| ID | Estado | Decisão do proprietário |
| --- | --- | --- |
| P62-11 | `APPROVED` | Com os ajustes acima. |
| P62-12 | `APPROVED` | Com os ajustes acima: as frases ficam sem a repetição de "Nada será repetido sozinho" e sem nome de slot. O "F4 com os mesmos alertas do HUD" de `SRC-193` passa a ser: as mesmas frases, seguidas da explicação. |
| P62-13 | `APPROVED` (revisada) | O alerta entra no histórico na chegada, sem segunda linha depois, preservando a resolução. |
| P62-14 | Mantida como solução **provisória** | Sem mudança. |
| P62-15 | `APPROVED` | Com os ajustes acima. |

**Escolhas desta correção** (`PENDING`, para o proprietário avaliar no aceite):

| ID | Escolha |
| --- | --- |
| P62-16 | "Preservando sua resolução" foi lido como: as regras que encerram cada alerta não mudam, e a linha do histórico recebe "· resolvido" quando o alerta se resolve. Recusas que só saem do destaque pelo tempo não recebem marca. |
| P62-17 | Os botões do modo compacto passam de 60 para 66 px de altura, para o número ter faixa própria e o nome caber em duas linhas. A largura de P62-09 não muda. |
| P62-18 | Recusa `SAVE_CORRUPTED`, que aparecia como "A ação foi recusada.", passa a oferecer o `F8` e a dizer o que ele não recupera. |

**Melhorias futuras** — `APPROVED_CONCEPTUALLY / NOT_AUTHORIZED_TO_IMPLEMENT` neste lote:

| ID | Melhoria | Relação |
| --- | --- | --- |
| FUT62-01 | Regras visuais independentes para nomes, marcadores e números de dano. | P62-14, UX-04, UX-10 |
| FUT62-02 | Tratamento de sobreposição dos textos do mundo. | UX-08 |
| FUT62-03 | Refinamento da oficina. | — |
| FUT62-04 | Refinamento artístico do minimapa, do rastreador e das demais interfaces. | UX-11 |

O histórico aberto cobrir parte do cenário **não é defeito por si só** (UX-03); os painéis continuam bloqueando o clique.

## Implementação da revisão visual (`SRC-193`, 30/12/2026): `APPROVED / IMPLEMENTED_LOCAL / DIRECTED_TESTS_PASSED` sem janela

O proprietário aprovou visualmente a maquete de `SRC-192` como referência e autorizou V62-01 a V62-06, a escala 1,0 nas resoluções menores e 1,25 em 1080p (sem 1,5 sem avaliação) e três ajustes: contraste dos nomes e custos das habilidades, histórico recolhido junto da borda inferior disponível e F4 com os mesmos alertas amigáveis do HUD. Janela real e aceite humano desta revisão `PENDING`.

| ID | Estado | Como ficou |
| --- | --- | --- |
| V62-01 | `APPROVED / IMPLEMENTED_LOCAL` | `hud_layout.gd` em três áreas: estado, alertas e histórico. |
| V62-02 | `APPROVED / IMPLEMENTED_LOCAL` | Estado compacto (246 px de largura): título, três barras e só o que importa no momento. Equipado, alvo, altura e ação pronta deixam de ficar fixos (inventário, painel do alvo e F3). |
| V62-03 | `APPROVED / IMPLEMENTED_LOCAL` | Alertas em painel próprio abaixo do estado; F4 igual ao HUD; F3 com o texto técnico, a operação e a natureza, numerados na ordem do F4. |
| V62-04 | `APPROVED / IMPLEMENTED_LOCAL` | `_note(texto, tipo)` na origem; `hud_history.gd` guarda até 200 entradas. "Conversa" reservada, sem produtor. |
| V62-05 | `APPROVED / IMPLEMENTED_LOCAL` | `content_scale_factor` 1,25 a partir de 1600×900 de janela; 1,0 abaixo. `world_text.gd` limita a altura dos textos do mundo, sem depender da escala: itens têm altura fixa de 14–20 px; nomes têm só o teto de 15–22 px. **Não há altura mínima para nomes:** distantes medem 6–9 px (janela real, `SRC-194`; UX-04). |
| V62-06 | `APPROVED / IMPLEMENTED_LOCAL` | O histórico fica só em memória e é limpo ao reiniciar. |

**Substituições** (aprovadas pela autorização de `SRC-193`; o texto anterior fica abaixo como histórico):

| Antes | Passa a valer |
| --- | --- |
| D62-03 (até 4 linhas de avisos no compacto) | O histórico mostra 4 linhas abaixo de 720 px lógicos de altura e 7 acima. |
| D62-04 (vida, energia, XP e avisos juntos, até 320 px) | Estado e alertas no alto à esquerda; acontecimentos no histórico, embaixo. |
| D62-08 (escala de interface fora do lote) | Escala 1,0 / 1,25 pelo tamanho da janela. |
| P62-02 (botão "F1 · Controles") | Indicação "F1 ajuda" no cabeçalho do estado. |
| P62-08 (avisos comuns roláveis) | Alertas inteiros ou contados, como antes; os comuns vão para o histórico. |

D62-05 continua: a posição automática das janelas não cobre o estado, os alertas nem a barra de habilidades; o histórico fica por baixo das janelas e do diário.

**Escolhas de implementação** (decididas depois em `SRC-195`, acima; o texto abaixo fica como foi proposto):

| ID | Escolha |
| --- | --- |
| P62-11 | A passagem para 1,25 exige largura de 1600 e altura de 900 da janela, para o HUD continuar no modo normal (1280×720 lógicos). 1440×900 fica em 1,0. Testado em 1599×900, 1600×896, 1600×899, 1600×900 e 1600×904. |
| P62-12 | Frases de jogador para os textos da ligação: a operação pelo nome comum; recusa sem descrição vira "A ação foi recusada."; "salvo: …" vira "Jogo salvo." (o detalhe fica no F3). |
| P62-13 | O que está em destaque nos alertas não se repete no histórico enquanto estiver em destaque. |
| P62-14 | A regra de altura vale também para os marcadores "!" e os números de dano, como na maquete. |
| P62-15 | Recolhido, o histórico encosta na borda inferior quando cabe ao lado da barra; senão, fica 4 px acima da fileira de botões. |

### Descrição individual de P62-11 a P62-15 (`SRC-194`, para aprovação)

**P62-11 — quando a escala passa a 1,25.** A janela precisa de área interna de pelo menos 1600 de largura **e** 900 de altura; abaixo disso, 1,0; nunca 1,5. Assim a interface tem ao menos 1280×720 lógicos e continua no modo normal. Consequências: 1440×900 e 1599×900 ficam em 1,0; 1600×900, 1920×991 (maximizada) e 1920×1080 ficam em 1,25. Visto em janela real: entre 1599 e 1600 de largura o texto do HUD cresce (título de 15 para 18,8 px), o histórico sai do lado da barra e sobe para cima dela, e os textos do mundo não mudam. Alternativa: decidir só pela altura (1440×900 passaria a 1,25 e ao modo compacto).

**P62-12 — frases de jogador.** Os textos da ligação com o Core são reescritos só na tela: resultado incerto vira "Não sabemos se o último movimento foi concluído. Nada será repetido sozinho." (com o nome comum de cada operação); pedido descartado, indisponibilidade, ocupado, fabricação sem confirmação, resposta tardia e reconexão ganham frases equivalentes; "recusado: descrição (CÓDIGO)" vira "Não foi possível: descrição", e código sem descrição vira "A ação foi recusada."; "salvo: …, revisão N" vira "Jogo salvo."; identificadores viram nomes. O F3 guarda o original, na mesma ordem do F4. Ressalva vista: o alerta ainda cita `slot "crafting"` (UX-06). Alternativa: voltar aos textos anteriores, técnicos.

**P62-13 — alerta não se repete no histórico.** Enquanto uma mensagem está em destaque nos alertas, ela não aparece no histórico. A recusa volta ao histórico quando o destaque vence (10 s) e o crítico quando é resolvido, cada um na posição cronológica original, que pode estar acima de linhas mais novas e passar despercebida. Alternativa: registrar no histórico já na chegada, mesmo repetindo.

**P62-14 — "!" e números de dano seguem a regra dos nomes.** Usam o mesmo teto de 15–22 px (19,8 px numa janela de 900) e, como os nomes, encolhem com a distância; o texto de humor das criaturas usa 80% do teto. Números de dano foram legíveis nas imagens; o "!" se perde no cenário (UX-10). Alternativa: tamanho próprio, maior, para "!" e números.

**P62-15 — onde o histórico fica recolhido.** Vira uma aba de 99×38 px. Cabendo ao lado da barra, encosta na borda inferior; não cabendo, fica 4 px acima dos botões, ou acima da conjuração e dos efeitos se eles chegarem ao canto. Visto em 800×576, 1280×720, 1599×900, 1600×900 e 1920×1080, sem cobrir botões. Alternativa: manter a aba sempre no mesmo lugar, acima da barra.

**Limite novo:** o histórico só cabe ao lado da barra a partir de cerca de 1440 px lógicos de largura (1920×1080 em 1,25, por exemplo). Abaixo disso, aberto ele fica acima dela e ocupa 360×116 px do canto inferior esquerdo (cerca de 360×173 px a partir de 720 px de altura, como em 1280×720 e 1600×900); um clique ali é dele, e não do mundo. Recolhido, ocupa 99×38 px. Três suítes anteriores passaram a recolhê-lo ou a escolher outro ponto ([evidências](../history/LOT-062-VALIDATION.md)).

Arquivos: `hud_layout.gd`, `hud_history.gd` (novo), `world_text.gd` (novo), `ability_bar.gd`, `region.gd`, `main.gd` (categoria, `_forget_notes` e o grupo dos rótulos), `loot_fx.gd`, `quest_layer.gd`, `travel_layer.gd` (grupo e proteção de cliques) e as suítes `hud_autoplay.gd`, `travel_autoplay.gd`, `region_map_autoplay.gd` e `npc_autoplay.gd`. Nada em Core, host, contratos, saves, cenários, supervisor ou renderizador. GOV-005: `RichTextLabel`, `StyleBoxFlat` e `content_scale_factor` do próprio Godot; nenhuma dependência ou pesquisa externa.

## Revisão visual (`SRC-190`): `APPROVED_CONCEPTUALLY` (superada por `SRC-193`)

Autorizada **somente a maquete**, em cópia temporária do cliente, sem alterar código versionado, comparada com a interface atual em 800×576 e 1920×1080; janelas do Godot só depois de o proprietário confirmar disponibilidade. A implementação definitiva aguarda a aprovação da maquete.

- **V62-01:** evoluir o `hud_layout` em três áreas (estado, histórico, alertas), com acabamento original; maquete antes do restante.
- **V62-02:** HUD superior compacto, sem histórico de acontecimentos; dados técnicos no F3.
- **V62-03:** alertas críticos separados e perceptíveis, junto do HUD superior.
- **V62-04:** categoria do histórico informada na origem.
- **V62-05 (condicionada à avaliação visual e técnica):** escala global do Godot ou tamanhos pelo tema; nenhum fator fixado antes da avaliação; imagem, cliques e posicionamento devem corresponder.
- **V62-06:** o histórico não é salvo entre sessões.

Prioridades da maquete: distinção clara entre habilidades aprendidas e não aprendidas; textos do mundo com tamanho controlado, independente da escala do HUD; organização familiar aos MMORPGs clássicos com identidade original.

O plano de `SRC-182` foi entregue como `PROPOSED / NOT_AUTHORIZED_TO_IMPLEMENT` (alternativas: A, correções pontuais; B, uma regra de layout no cliente; C, escala global; D, todas as janelas arrastáveis). O proprietário autorizou a **alternativa B**.

## Decisões `APPROVED` (`SRC-183`)

| ID | Decisão |
| --- | --- |
| D62-01 | Uma regra de layout no cliente, só nos cenários de `region.tscn`, sem personalização nem persistência de HUD. |
| D62-02 | Janela com mínimo de 800×576; referência 1152×648. |
| D62-03 | Modo compacto abaixo de 1280 de largura ou 720 de altura: botões menores, rastreador recolhível e até 4 linhas de avisos. |
| D62-04 | Zonas: vida, energia, XP e avisos (até 320 px, com quebra) no alto à esquerda; alvo no alto ao centro; minimapa e rastreador à direita; barra embaixo. |
| D62-05 | Por padrão nenhuma janela cobre as barras nem a barra de habilidades; no compacto pode cobrir minimapa, rastreador e alvo. O arraste continua livre. |
| D62-06 | Todo painel com fundo consome o clique; área transparente não. |
| D62-07 | Dados técnicos ocultos, F3 mostra; controles em F1. Falha do Core, resultado incerto e recusas sempre visíveis. |
| D62-08 | Fora do lote: escala de interface, fontes novas, HUD editável, aviso de prazo do supervisor no jogo e gráficos. |
| D62-09 | Nova etapa `godot-hud` na CI (177 → 178). |

Requisitos adicionais de `SRC-183`:

- o limite de quatro linhas não pode ocultar mensagens críticas, recusas relevantes ou resultados incertos;
- distinguir área interna de dimensão externa da janela, considerando a área útil do Windows no mínimo de 800×576;
- preservar uma indicação discreta e acessível de F1 e verificar conflitos de F1/F3;
- o posicionamento automático preserva vida, energia, XP e habilidades, com arraste manual livre;
- validar a volta entre compacto e normal e a ausência de cliques atravessando painéis;
- não atribuir problemas de memória do redimensionamento ao layout sem evidências;
- toda exceção ao tamanho mínimo nas execuções automáticas é explícita e não enfraquece a cobertura;
- preservar Core, contratos, saves, cenários, funcionalidades de jogo, supervisor, renderizador e limites dos perfis.

## Como foi implementado

Só no cliente. Nenhuma mudança arquitetural, de Core, host, contratos, saves, cenários, fixtures, supervisor, renderizador ou limites de perfil.

- `game/client/hud_layout.gd` (novo): zonas, modo compacto, tamanho mínimo, F1 e F3, avisos e o lugar automático das janelas. `main.gd` não mudou: os mesmos nós (título, barras, informações, avisos e estado) são remontados num painel com fundo.
- **Mínimo:** vale para a área interna. A moldura é medida em execução (`window_get_size_with_decorations`) e, se a área útil do sistema não comportar 800×576 mais a moldura, vale o que couber. O mínimo é aplicado na abertura do jogo.
- **Exceção explícita:** com `--report` (execuções automáticas) o mínimo não é aplicado sozinho, porque as suítes anteriores redimensionam a janela abaixo dele de propósito. A regra é conferida à parte pela suíte `hud`, que aplica o mínimo e pede 640×360. Nenhuma suíte anterior teve tamanhos removidos.
- **Barra:** botões de 112×66 no normal e 96×60 no compacto, encolhendo até 72 px de largura.
- **Janelas:** conversa, inventário, diário, mapa regional, viagem suspensa, ajuda e painel técnico nascem fora da coluna das barras e acima da barra de habilidades; o que não cabe rola.
- **Cliques:** painel das barras, painel do alvo e rastreador passam a consumir clique e roda.
- **F1 e F3:** `keys.help` e `keys.technical` em `client/controls.json`. Antes do lote, nenhum arquivo do cliente usava F1 ou F3.
- **Avisos:** os críticos ficam até se resolver; as demais recusas ficam em destaque por 10 s. O limite de altura vale só para os avisos comuns (P62-08).
- **O que encerra um crítico (`SRC-187`):** uma sessão nova **confirmada** pelo Core (carregar, recuperar, continuar, reiniciar, migrar, conectar) encerra todos, menos o de fabricação sem confirmação ao conectar, como na oficina. Fora isso: um resultado incerto só sai pela resposta tardia daquele pedido; um pedido descartado sem envio, pelo mesmo pedido atendido; uma recusa de arquivo, pela mesma operação atendida (um salvar também encerra a de carregar sem save, e o autosave a de continuar); "Core indisponível", por qualquer resposta atendida. Um salvar não apaga o alerta de outra ação, e a tentativa de reconectar não apaga nada.
- **Descarte (`SRC-188`, `APPROVED`):** o aviso "descartado sem envio" de um tique sai quando o tique seguinte é confirmado, sem encerrar resultado incerto nem alerta de outra operação.
- **Barra de habilidades (`SRC-187`):** fundos opacos, nas cores do tema padrão, nos botões (inclusive seguros pelo mouse), na barra de conjuração e na linha de efeitos. A ordem de desenho não mudou: a interface já é desenhada sobre o mundo.
- **Diário:** quando dividiria a faixa com o painel do alvo, começa abaixo dele e rola.
- **Nomes:** `tag_name()` em `main.gd` (identificador) é substituído em `region.gd` pelo nome sobre cada entidade; a recompensa do diário usa o nome do item.
- Também alterados: `region.gd`, `quest_layer.gd`, `ability_bar.gd`, `travel_layer.gd`, `region_map.gd`, `inventory_panel.gd`, `ui_window.gd`, `main.gd`, a cadeia de verificação (`hud_autoplay.gd`, novo; `autoplay.gd`, `terrain_autoplay.gd` e `abilities_autoplay.gd`) e, na CI, `ci_resume.py` e os seus testes.

## Escolhas de implementação

Não estavam nas decisões D62. O proprietário decidiu P62-01 a P62-07 em `SRC-185` e P62-08 a P62-10 em `SRC-186` (conceito) e `SRC-187` (avaliação visual), em 30/12/2026.

| ID | Estado | Escolha |
| --- | --- | --- |
| P62-01 | `APPROVED` | O jogador vê nomes no lugar de identificadores ("Herói" no título e sobre o personagem, "você" e o nome do alvo nos avisos, nomes de itens nas recompensas), sem o código técnico do fim das mensagens. F3 mostra os identificadores, o último código e as mensagens originais. A correção de "hero" e "tonic" foi exigida na aprovação. |
| P62-02 | `APPROVED` | Ajuda (F1) e painel técnico (F3) são janelas comuns, que `Esc` fecha e que só são criadas no primeiro uso. O indicador é o botão "F1 · Controles" no painel das barras. |
| P62-03 | `APPROVED` como solução **provisória** | A classe de cada aviso (crítico, recusa ou comum) é reconhecida pelo começo ou por um trecho do texto. Uma mensagem nova precisa entrar em `weight()` para ser destacada. |
| P62-04 | `APPROVED` | O rastreador ganha um botão de recolher; no compacto a dica some antes do corpo, e ele fica oculto enquanto o diário o cobriria. |
| P62-05 | `APPROVED` | O mapa regional fica no centro da tela só quando isso não cobre as barras; senão, o mais perto do centro no espaço livre. Em telas compactas o mapa fica menor (390 px de lado em 1152×648). Para a lista continuar sem rolagem, a coluna alarga de 208 para 288 px e cada ponto passa a ocupar duas linhas; no compacto a janela pode então cobrir parte do minimapa. |
| P62-06 | `APPROVED` | No modo normal a conversa não cobre o painel do alvo (a lista rola) e desvia do rastreador e do minimapa quando há espaço. |
| P62-07 | `REJECTED` (`SRC-185`), substituída por P62-08 | O `log_label` (avisos) passava a ficar numa área rolável com altura limitada pela barra de habilidades. Na janela real, o segundo alerta crítico ficava cortado em 800×576. |
| P62-08 | `APPROVED` (`SRC-186` conceito, `SRC-187` visual) | Os alertas (críticos e recusas em destaque) ficam num rótulo próprio, fora da rolagem, e só aparecem inteiros; os críticos têm prioridade. Os que não cabem são contados num botão "+N alertas · ver todos (F4)", que abre a janela "Alertas ativos" com todos por extenso. Só os avisos comuns rolam, com altura de 4 linhas no compacto e 8 no normal. A tecla F4 é nova (`keys.alerts`); Alt+F4 continua com o sistema. |
| P62-09 | `APPROVED` (`SRC-186` conceito, `SRC-187` visual) | Para não partir palavras, os botões de habilidade do modo compacto passam de 96 para 108 px de largura (a barra ocupa 780 dos 800 px); abaixo disso o nome diminui. O nome inteiro segue na dica do botão. |
| P62-10 | `APPROVED` (`SRC-186` conceito, `SRC-187` visual) | O aviso do inventário quebra em linhas e fica fixo abaixo da área que rola; `ui_window.gd` ganha `pin()` para isso. |

## Avaliação de reaproveitamento (GOV-005)

Foram reaproveitados os contêineres, âncoras e tema do próprio Godot e a fundação de interface do LOTE054 (`ui_theme.gd`, `ui_window.gd`, `ui_windows.gd`). Não há no projeto outra ferramenta de layout; nenhuma pesquisa externa, instalação ou dependência foi feita.

## Limites

- O painel das barras consome o clique numa área que antes, sendo só texto, o deixava passar (284×306 px no alto à esquerda, em 1152×648). Um personagem, item ou ponto do chão atrás dele só se alcança girando a câmera ou andando.
- A CI roda o Godot sem janela: aparência, legibilidade, escala do Windows, arraste da borda até o mínimo e maximização dependem do aceite humano.
- Em 800×576, conversa, loja, oficina e diário podem cobrir minimapa, rastreador ou painel do alvo (permitido por D62-05) e podem cobrir um ao outro quando abertos juntos.
- A causa do pico de memória em janela real não está estabelecida e não é atribuída ao layout.
- Os demais painéis do HUD continuam levemente translúcidos; nomes do mundo aparecem esmaecidos atrás deles (fora do escopo de `SRC-187`).
- Permanecem as pendências anteriores (LOTE060-B e LOTE061): Artesão Caio sobre o objeto de 0,81 m, erro 5, margem em 480 MiB e gráficos G60.
