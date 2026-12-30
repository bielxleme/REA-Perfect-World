# LOTE061 — clique, seleção e identidade dos personagens

Fonte `SRC-170`, 29/12/2026. Base `1a1dcc1edbb7380c827548ea2264007728dbe111` (`v0.1.91-lot060b`). Estado: **`AUTHORIZED / IMPLEMENTED_LOCAL / DIRECTED_TESTS_PASSED / HUMAN_ACCEPTANCE_APPROVED`**. Aceite humano geral da implementação de `SRC-170` (`SRC-171`) e da aproximação por clique (`SRC-172`) `APPROVED`, com os limites registrados. CI integral reproduzível `REPRODUCIBLE_CI_PASSED / VERIFIED_WITH_CAVEATS` (`20261230T115309Z-9ef9a587`, 177/177, `SRC-177`); commit e tag `PENDING`. [Evidências](../history/LOT-061-VALIDATION.md) · [roteiro de aceite](../history/LOT-061-ACCEPTANCE.md).

**Atualização `SRC-179` (30/12/2026):** **`PUBLISHED / VERIFIED_WITH_CAVEATS`** — commit `fcd0103f27a93af3048f48835a145c13f5c0739d`, tag `v0.1.92-lot061`, na `main` local e remota. "Commit e tag `PENDING`" acima é histórico. [Publicação](../history/LOT-061-VALIDATION.md#publicação-do-lote061-conferida-por-leitura-30122026-src-179).

## Autorização (`SRC-170`)

O proprietário aprovou a alternativa A (só o cliente: personagens) e autorizou implementar o escopo proposto sobre a base acima, com estas exigências:

- destaque do alvo e seleção pelo clique consistentes;
- disputa entre alvos resolvida de forma determinística;
- prioridade dos itens no chão mantida;
- nenhum clique involuntário através da interface;
- o Core continua autoritativo sobre a conversa e o alcance; a interação por `T` é preservada;
- artesão visualmente diferente, inclusive por símbolo no mapa e na legenda, sem depender só de cor;
- testes dirigidos e regressões, impacto de 177 etapas na CI e roteiro de aceite em um único bloco, com o perfil interativo e saves isolados;
- sem CI integral, commit, tag, push ou reset.

## Decisões `APPROVED` (`SRC-170`)

| ID | Decisão |
| --- | --- |
| D61-01 | Clicar em um personagem ao alcance durante uma viagem interrompe a viagem antes de falar. |
| D61-02 | Clicar longe, ou no mapa, continua só com o aviso; nada anda até o personagem. **`SUPERSEDED` para o clique no cenário** pela revisão de `SRC-171`; no mapa, continua valendo. |
| D61-03 | A identidade do artesão é paleta e avental, escolhidos no cliente pelo papel, sem mudar o cenário. |
| D61-04 | `T` continua falando com o personagem mais próximo ao alcance. |

## Revisão de D61-02 (`SRC-171`, 29/12/2026)

Depois do aceite geral, o proprietário pediu uma proposta e autorizou incorporar a revisão ao LOTE061, sem mudar contratos, Core, host, saves ou marcadores dos mapas. O clique no cenário em um personagem distante inicia uma viagem autoritativa até o alcance e abre a conversa na chegada. Isso substitui, para este ponto, o "movimentação automática até NPCs fora do lote" de `SRC-170`.

| ID | Decisão `APPROVED` |
| --- | --- |
| D61-02 (revisada) | Clicar longe num personagem, no cenário, leva até o alcance e abre a conversa. No mapa, continua só o aviso. |
| D61-05 | Parar a cerca de 1,8 m e então conversar. |
| D61-06 | A intenção de uma viagem já confirmada é preservada na perda de foco (texto do proprietário) e na pausa; o `talk` só é pedido com o foco de volta, conferidos de novo alcance, alvo e estado. O que ainda não foi enviado ou confirmado segue a regra de segurança existente. |
| D61-07 | Levar dano não cancela; a conversa abre na chegada. |
| D61-08 | O save guarda só a viagem; retomada, ela anda sem abrir conversa. |

Limites pedidos: no máximo três pontos de aproximação, e outro ponto só depois de recusa confirmada de destino ocupado ou sem rota; pedido de confirmação incerta não é reenviado.

Como foi implementado, só no cliente:

- `game/client/npc_approach.gd` (novo) guarda a intenção, que vale enquanto a viagem for exatamente a que ela pediu. Outro destino, cancelamento, ataque, movimento, salto, carga, reinício, derrota, resposta perdida ou conversa aberta no caminho a descartam.
- Os três pontos ficam a 1,8 m: o lado de onde o herói vem e os dois a 90 graus.
- O `talk` é pedido uma vez; a intenção é apagada antes do pedido.
- Fim por `unreachable` ou `exhausted`: conversa se já estiver ao alcance; senão, avisa.
- Cenários sem viagem (até o `0.15.0`) e `movement.click_to_move` desligado: só o aviso, como antes.
- O clique distante substitui uma viagem suspensa por um save carregado, como o clique no chão.

Nenhuma mudança arquitetural foi necessária.

## Aprovação pós-aceite (`SRC-172`, 30/12/2026)

O proprietário aprovou o aceite humano geral da aproximação automática e a revisão de D61-02 com D61-05 a D61-08. Fica aprovada a preservação da intenção na perda de foco **e na pausa** nas condições implementadas:

- só a intenção de uma viagem já confirmada pelo Core é preservada;
- o `talk` só é pedido com o jogo de volta, conferidos de novo alcance, alvo e estado;
- o que ainda não foi confirmado é descartado, sem reenvio.

Essa aprovação não se estendeu às escolhas P61, aprovadas depois em `SRC-173` (abaixo). [Conferência dos registros](../history/LOT-061-ACCEPTANCE.md#aceite-da-aproximação-registrado-src-172-30122026).

## Fora do lote

HUD responsivo, alteração de cenários (inclusive a posição do Artesão Caio), coleta de recursos, profissões e otimização gráfica. Core, host, contratos, saves, fixtures e supervisor não mudam.

## Como foi implementado

- `game/client/npc_picker.gd` (novo): o alvo sob o cursor. Destaque e clique usam a mesma função (`region.gd` `aim_at`).
- Interface: o HUD, as janelas e o diário são conferidos pelo retângulo, além do registro de cursor do Godot.
- Ordem: interface; item no chão; depois, entre personagem e criatura, o mais próximo do cursor em pixels inteiros; no empate, o mais perto da câmera; depois o identificador.
- Personagem: quatro pontos (pés, corpo, cabeça e nome) com folga de 34 px. Criatura: o centro, com folga de 70 px, como antes.
- Destaque: anel no chão sob o alvo (forma, além da cor) e cursor de mão. Some sobre a interface, em pausa, em segundo plano, com confirmação aberta, girando a câmera ou com o personagem caído.
- Avental no ponto `chest_front` do modelo (`quest_layer.gd`); paleta por papel em `npc-looks.json`.
- Mapas: o artesão tem o símbolo de martelo, entrada na legenda e filtro no mapa regional.

## Escolhas de implementação (`APPROVED`, `SRC-173`; antes, `PROPOSED`)

Não estavam nas autorizações nem em D61-01 a D61-08. Em 30/12/2026 (`SRC-173`) o proprietário **aprovou P61-01 a P61-08** para o escopo do LOTE061, confirmou o aceite humano satisfatório e autorizou complementar só os testes de P61-02, P61-04 e P61-07. A aprovação não torna completa a cobertura indicada na última coluna.

| ID | Escolha | Teste dirigido |
| --- | --- | --- |
| P61-01 | Clicar em quem já está na conversa aberta não a recomeça. | sim |
| P61-02 | Sem viagem (contratos até o `0.15.0`) ou com `movement.click_to_move` desligado, o clique longe só mostra o aviso. | sim (desligado: `SRC-173`) |
| P61-03 | Textos dos avisos: perto, "`T` ou clique — falar com …"; longe, "chegue perto e clique no personagem ou aperte `T`". | em parte: a palavra "clique" no de perto e o começo do de longe |
| P61-04 | O clique sobre item ou criatura também é barrado sob o HUD (antes, só o clique no chão). | sim (`SRC-173`): rastreador e aviso, botões esquerdo e direito, alvos montados no teste |
| P61-05 | Ao falar de perto, a viagem suspensa por um save carregado continua esperando; o clique distante a substitui, como o clique no chão. | sim |
| P61-06 | Os três pontos de parada são o lado de quem chega e os dois a 90 graus. | em parte: o lado de chegada e três pontos distintos, sem conferir o ângulo |
| P61-07 | Fim por `unreachable` ou `exhausted`: conversa se já estiver ao alcance; senão, aviso. | sim (`SRC-173`): perto e longe, com o evento de fim montado no teste |
| P61-08 | No caminho, outra conversa aberta (`T` ou escolha) descarta a intenção; abrir janelas não; clicar de novo no mesmo personagem não repete o pedido. | sim, salvo a escolha de opção |

## Avaliação de reaproveitamento (GOV-005)

Antes de criar o seletor foi considerado o que o Godot já oferece: colisores (`Area3D`) com raio da física (`intersect_ray`) e o evento de entrada por objeto. Não foram usados: pediriam um corpo por alvo, outra camada de física e uma segunda regra de disputa ao lado da projeção na tela, que o cliente já usa para itens e criaturas, além de depender do quadro de física. Nenhuma pesquisa externa, instalação ou dependência foi feita.

## Pendências e limites

- A CI roda o Godot sem janela: o desenho do destaque, o cursor e a aparência dependem do aceite humano.
- Em 1152×648, a conversa com o Artesão Caio (com a oficina) pode cobrir a Mercadora Tessa: para trocar pelo clique é preciso arrastar ou fechar a janela. É do HUD responsivo, fora deste lote.
- O texto e as barras de registro no canto esquerdo do HUD (rótulos sem fundo) continuam deixando o clique passar, como antes.
- Permanecem as pendências do LOTE060-B (Artesão Caio sobre o objeto de 0,81 m, erro 5, falta de margem em 480 MiB, gráficos G60).
- A corrida corrigida no teste do supervisor (`SRC-175`) não explica os erros 5 reais, que seguem sem causa comprovada. A nova CI integral passou (`SRC-177`), sem encerrar esses erros. [Evidências](../history/LOT-061-VALIDATION.md#ci-interrompida-e-correção-do-teste-src-174-e-src-175-30122026).
