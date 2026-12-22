# LOTE-050-A — Decisões: regeneração natural, derrota e volta ao ponto seguro

**Estado:** `LOCAL_CONSOLIDATED / HUMAN_ACCEPTANCE_RECORDED / REPRODUCIBLE_CI_PASSED / VERIFIED_WITH_CAVEATS` (encerrado documentalmente em `SRC-088` sobre `94439326dcdaa6f71615f535442b44201f61633b`; ver [encerramento e decisões GD9–GD29](LOT-050-A-CLOSURE-DECISIONS.md))
**Base:** `b9c74ea` (tag `v0.1.74-lot049a`, publicada e confirmada no remoto pelo proprietário). **Fonte:** `SRC-079`, autorização do proprietário (21/12/2026).
**Divisão do LOTE-050:** consolidação da primeira região jogável, em sublotes aprovados pelo proprietário:
- **050-A**, este lote: regeneração (diretriz G1) e derrota com volta (diretriz G2).
- **050-B**, que agora une o 050-B e o 050-C propostos: integração, rastreador de missões, kit mínimo, salvamento automático e a validação integrada `journey`. **Não iniciado.**

**Parâmetros e valores:** `EXPERIMENTAL`. Nenhuma decisão aprovada foi alterada. Este lote implementa parte das diretrizes G1 e G2 do [encerramento do LOTE-048-B](LOT-048-B-CLOSURE-DECISIONS.md), antes `APPROVED / NOT_IMPLEMENTED`, com a resolução de G2 por `SRC-072` (sem perda de XP por padrão).

## O que o proprietário autorizou

1. **Volta por pontos seguros desbloqueados.** A arquitetura prevê vários pontos. Nesta etapa há um único ponto, perto da Ilda, sem o sistema completo de checkpoints.
2. **Volta experimental com 50% da vida máxima.** A energia é a de antes da derrota: morrer não recupera nada de graça.
3. **Nada muda com a derrota:** recargas, missões, XP, nível, itens e Ouro ficam como estavam. A derrota não pode servir para recuperar recursos nem para tirar penalidades.
4. **Regeneração natural** com a mesma taxa-base dentro e fora do combate, modificável só por efeitos específicos.
5. **Para o futuro 050-B:** rastreador de missões e kit mínimo aprovados; o 050-B e o 050-C viram um só; o salvamento automático deve preservar os saves manuais, sem sobrescrever nem perder nada em silêncio.
6. **Restrições:**
   - preservar os contratos anteriores e fazer migração segura;
   - seguir GOV-005, GateGuard, as regras 6–8 do `AGENTS.md` e o perfil Econômico;
   - não iniciar o 050-B e não fazer push.

## Decisões de projeto

| # | Decisão | Estado |
|---|---|---|
| V1 | **Contratos novos, versões anteriores preservadas.**<br>- Cenário, resultado e protocolo do cliente passam a `0.13.0`; o save, a `0.12.0`.<br>- O bloco `vitality` é obrigatório no `0.13.0` e só vale com o bloco `lore` (mundo do 049-A).<br>- Os contratos `0.1.0`–`0.12.0` e os saves `0.1.0`–`0.11.0` continuam aceitos e se comportam como antes: sem regeneração e com a derrota definitiva | `EXPERIMENTAL` |
| V2 | **Regeneração natural no Core.**<br>- A cada `interval` ticks, todo personagem de pé recebe `life` de vida e `energy` de energia, até o máximo.<br>- A taxa é a mesma em combate e fora dele.<br>- Só personagens regeneram; criaturas, não.<br>- No Vale: 3 de vida e 2 de energia a cada 90 ticks (3 s).<br>- Não há evento por pulso: a vida e a energia novas vêm no estado | `EXPERIMENTAL` |
| V3 | **Modificador específico `recovery`.**<br>- Novo atributo de efeito, válido só no `0.13.0`: um reforço (`buff`) aumenta a regeneração em `power`%; um enfraquecimento (`debuff`) a reduz, até zero.<br>- Usa a mesma conta dos modificadores de ataque e defesa, com arredondamento ROUND_HALF_UP.<br>- Ataque, defesa, equipamentos e atributos não mudam a regeneração.<br>- Num cenário anterior, `recovery` é recusado (`SCHEMA`).<br>- O conteúdo do Vale ainda não usa o modificador; ele existe só na fixture (habilidade *Fôlego*) e nos testes | `EXPERIMENTAL` |
| V4 | **Derrota de personagem.**<br>- Ao cair, o personagem recebe a hora da volta: `revive = tick da derrota + delay` (no Vale, 150 ticks = 5 s).<br>- Caído, não age (`ENTITY_DEFEATED`), não regenera e fica fora da tela.<br>- As criaturas continuam como antes: caem e ressurgem pelas regras do LOTE-046-C | `EXPERIMENTAL` |
| V5 | **Volta ao ponto seguro desbloqueado mais próximo do corpo.**<br>- Mais próximo pela distância no plano; num empate, vence o menor `id`.<br>- Só os pontos da lista `vitals.havens` do personagem contam; no começo, os marcados `unlocked` no catálogo.<br>- Se o ponto estiver ocupado por outra entidade viva ou por um NPC, a volta espera até ele ficar livre; não se usa outro ponto.<br>- A volta é imediata, de uma vez, com a orientação do ponto, parado e no chão.<br>- O evento `revived` informa o ponto e a vida | `EXPERIMENTAL` |
| V6 | **O que a volta restaura e o que mantém.**<br>- Vida: `max(1, ROUND_HALF_UP(vida máxima × life / 1000))`; no Vale, `life = 500`, ou seja, 50%.<br>- **Mantém, como estavam:** energia, recargas (que continuam correndo durante a espera), reforços e enfraquecimentos (que continuam expirando no tempo), XP, nível, itens, Ouro, diário e coleta automática.<br>- Os danos contínuos sobre o caído terminam, como já acontecia antes.<br>- O ciclo de ataque recomeça do zero. O alvo do personagem e os alvos postos nele são limpos | `EXPERIMENTAL` |
| V7 | **Pontos seguros por configuração.**<br>- Catálogo `vitality.havens`, de 1 a 16 pontos: `id`, `name`, `x`, `y`, `heading`, `unlocked`.<br>- Precisa haver pelo menos um desbloqueado, e os `id` são únicos.<br>- Cada ponto precisa estar dentro do mundo (`ENTITY_OUT_OF_BOUNDS`) e não pode ficar sobre um NPC (`ENTITY_OVERLAP`).<br>- A altura é a maior do terreno sob a base, como na colocação das entidades: um ponto sobre um bloco põe o personagem em cima dele.<br>- O desbloqueio durante o jogo (checkpoints) fica para depois; a lista por personagem já está no save | `EXPERIMENTAL` |
| V8 | **Saves.**<br>- A vitalidade de cada personagem (`vitals`: hora da volta e pontos desbloqueados) vai no save `0.12.0`.<br>- Ao carregar, o save é conferido:<br>  - criaturas sem `vitals`;<br>  - de pé, `revive = 0`; caído, `revive` até `tick + delay`;<br>  - pontos conhecidos, sem repetição, na ordem do catálogo.<br>- Salvar caído e carregar dá a mesma volta, no mesmo tick.<br>- Um save `0.11.0` (missões) só migra por pedido explícito (F7), numa cópia com backup (`pre-vitality`), com tudo igual e os pontos desbloqueados do catálogo | `EXPERIMENTAL` |
| V9 | **O cliente só mostra.**<br>- `client/region.gd` no `0.13.0`:<br>  - slot `vitality`; F7 a partir do `quests` e, sem ele, dos anteriores;<br>  - caído: o título e o painel mostram a contagem até a volta e o nome do ponto;<br>  - avisos "Você caiu" e "Você voltou ao … com N de vida";<br>  - na volta, a previsão recomeça do ponto e a vista vai direto até ele, sem deslizar do lugar da queda; `client/prediction.gd` conta o salto da volta à parte, como a queda, e não como divergência.<br>- O `R` continua reiniciando a sessão inteira; a confirmação do `R` é do 050-B | `EXPERIMENTAL` |
| V10 | **Conteúdo do Vale.**<br>- `client/region-vitality-scenario.json`, gerado por `tools/make_region.py`: o cenário das missões no `0.13.0` com o ponto *Acampamento da Ilda* em (10,6; 43,4) m.<br>- Passa a ser o cenário padrão de `res://region.tscn` | `EXPERIMENTAL` |
| V11 | **Determinismo.**<br>- A fase de vitalidade roda no fim de cada tick, depois das conversas, na ordem das entidades, sem sorteio.<br>- O replay independente em Python (`tools/validate_vitality.py`) reproduz a regeneração, a volta, os eventos e os saves | `EXPERIMENTAL` |
| V12 | **Fora deste lote:**<br>- desbloqueio de pontos durante o jogo e checkpoints;<br>- tutorial sem penalidades e regras especiais de desafios e PvP;<br>- regeneração por atributos, classes ou equipamentos;<br>- tudo o que é do 050-B: rastreador de missões, kit mínimo, salvamento automático, confirmação do `R` e `journey` | `NOT_IMPLEMENTED` |

## Procedência (GOV-005)

Implementação própria, sobre o Core, os contratos, os validadores, o cliente e as suítes existentes, que foram reaproveitados. **Nada foi baixado, instalado ou importado.** Nenhum extrator, editor ou conversor foi desenvolvido. `tools/derive_contracts_0_13.py` só deriva os esquemas novos dos anteriores, como os `derive_contracts_0_N.py` dos lotes anteriores. Os nomes e textos são originais.

## Limitações conhecidas

1. **Ponto aberto para o proprietário:** quem cai com menos de 50% da vida volta com 50%. O custo da derrota é a espera (5 s no Vale), a volta ao acampamento, longe da luta, e o ciclo de ataque recomeçado. Energia, recargas e efeitos não mudam. Se a vida devolvida for considerada recuperação indevida, há duas saídas para avaliar: reduzir a fração (`revival.life`) ou devolver a vida de antes da última queda.
2. Os pontos são só do catálogo: ainda não há como desbloquear um ponto jogando.
3. Um ponto ocupado faz a volta esperar sem limite de tempo: basta outra entidade viva parada sobre ele, como uma criatura ou um companheiro. No Vale, nenhuma criatura patrulha o acampamento.
4. O estado de vitalidade mostrado pelo cliente é o do **primeiro personagem** (jogo de um jogador), como nas missões.
5. A regeneração não depende de atributos, classes nem equipamentos; só do modificador `recovery`.
6. Não há animação de queda nem de volta do personagem: ele some ao cair e aparece no ponto.
7. Uma criatura que perseguia o personagem só desiste pelas próprias regras; na volta, o alvo dela é limpo.
8. O atributo de efeito `recovery` (regeneração) tem o mesmo nome da habilidade `recovery` (*Recuperação*, cura imediata) já existente. São coisas diferentes, e a habilidade não foi alterada.

## Roteiro de aceite humano (cliente com janela)

Abrir `res://region.tscn`. O cenário padrão agora é o do Vale com vitalidade (`0.13.0`).

| ID | Passo | Esperado |
|---|---|---|
| NV01 | Tomar dano de uma criatura e se afastar | a vida sobe 3 a cada 3 s; a energia gasta sobe 2 a cada 3 s |
| NV02 | Ficar em combate, sem fugir | a vida e a energia sobem na mesma taxa (descontado o dano recebido) |
| NV03 | Ser derrubado (o golem, ao norte, derruba quem fica parado) | o herói some; aviso "Você caiu. Volta em 5 s no Acampamento da Ilda"; contagem no título e no painel |
| NV04 | Tentar andar ou atacar caído | nada acontece |
| NV05 | Esperar a volta | o herói aparece no acampamento, perto da Ilda, com metade da vida; aviso "Você voltou…"; a câmera vai junto, sem deslizar pelo mapa |
| NV06 | Comparar energia, XP, nível, Ouro, itens e missões antes e depois da queda | iguais |
| NV07 | Usar *Fortificação* (recarga de 20 s) e cair logo depois | depois da volta, a recarga continua de onde estava |
| NV08 | Cair sob o reforço de *Fortificação* | depois da volta, o reforço continua até o fim do tempo dele |
| NV09 | Salvar (`F5`) caído, reiniciar (`R`), carregar (`F9`) | a contagem continua e a volta acontece no mesmo momento |
| NV10 | `F7` com um save das missões | cópia convertida, missões e itens iguais, original intacto |

Resultado histórico inicial do 050-A base: **pendente**.
**Atualização de encerramento (`SRC-088`, 22/12/2026, sobre `9443932`):** parecer humano geral satisfatório registrado para `050-A`, `R1` e `R2` (`HUMAN_ACCEPTANCE_RECORDED / VERIFIED_WITH_CAVEATS`), **sem inferir resultados individuais** para `NV01`–`NV10`, acompanhado de CI reproduzível completa manual aprovada em `121` etapas. Registro completo em [LOT-050-A-CLOSURE-DECISIONS.md](LOT-050-A-CLOSURE-DECISIONS.md).

## Estados preservados

`DEC-027` a `DEC-030` seguem `APPROVED` no escopo conceitual. Das diretrizes do encerramento do LOTE-048-B, só as partes de G1 e G2 descritas acima foram implementadas (`EXPERIMENTAL`). G2 segue a resolução de `SRC-072`: sem perda de XP, nível ou equipamentos. Continuam `APPROVED / NOT_IMPLEMENTED` o restante de G1 e G2 (V12), as diretrizes G3 e G5–G7, as recompensas diárias de G4, as decisões GD1–GD8 e, a partir do encerramento `SRC-088`, as decisões conceituais [GD9–GD29](LOT-050-A-CLOSURE-DECISIONS.md). O 050-B está aprovado no escopo e **não foi iniciado**.
