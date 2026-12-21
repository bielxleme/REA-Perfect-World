# LOTE-049-A — Decisões: NPCs, diálogos e missões

**Estado:** `LOCAL_CONSOLIDATED / HUMAN_ACCEPTANCE_PENDING`
**Base:** `2107c7d` (tag `v0.1.73-lot048c`). **Fonte:** `SRC-075`, autorização do proprietário (20/12/2026).
**Divisão do LOTE-049:** não havia divisão registrada; o proprietário escolheu um único sublote, **049-A completo**. Ficam para lotes futuros: cadeias de missões, repetíveis, missões de classe e NPCs com funções além de diálogo e missões.
**Parâmetros e valores:** `EXPERIMENTAL`. Nenhuma decisão aprovada foi alterada. Este lote implementa parte da diretriz G4 (NPCs e missões) do [encerramento do LOTE-048-B](LOT-048-B-CLOSURE-DECISIONS.md), antes `APPROVED / NOT_IMPLEMENTED`.

## O que o proprietário autorizou

1. **NPCs:** arquitetura reutilizável e orientada por configuração. Identidade, posição, aparência e funções são configuráveis, e funções combináveis ficam possíveis no futuro. A seleção e a interação dependem da proximidade. Os modelos são procedurais e originais, sobre o humanoide existente.
2. **Diálogos:** textos e opções definidos por dados e interface reutilizável. Há condições, requisitos e consequências, e as decisões relevantes ficam no Game Core.
3. **Missões:**
   - estados de disponibilidade, aceitação, progresso, conclusão, entrega e abandono;
   - objetivos de interação, combate e coleta;
   - recompensas de XP, Ouro e itens pelos sistemas existentes, sem duplicação nem perda silenciosa;
   - com o inventário cheio, a recompensa fica guardada, sem entrega parcial nem repetida;
   - progresso salvo nos saves e conteúdo original no Vale.
4. **Interface:** identificação dos NPCs, indicadores de interação e de missões, painel de diálogo e acompanhamento de missões, sem copiar interfaces proprietárias.
5. **Restrições:**
   - preservar offline-first, determinismo e autoridade do Core;
   - não antecipar comércio, fabricação, profissões, recompensas diárias nem novas classes;
   - fazer migração segura;
   - seguir GOV-005, GateGuard e o perfil Econômico;
   - não baixar nem instalar nada.

## Decisões de projeto

| # | Decisão | Estado |
|---|---|---|
| Q1 | **Contratos novos e versões anteriores preservadas.** Cenário, resultado e protocolo do cliente passam a `0.12.0`; o save, a `0.11.0`. O bloco `lore` é obrigatório no `0.12.0` e só vale num mundo persistente (`loot.capacity > 0`). Os contratos `0.1.0`–`0.11.0` e os saves `0.1.0`–`0.10.0` continuam aceitos como antes | `EXPERIMENTAL` |
| Q2 | **NPCs por configuração:** `id`, `name`, `roles`, `x`, `y`, `heading`, `dialogue` e `visual`.<br>- `roles` é uma lista: hoje `dialogue` (obrigatória) e `quests`, e cada função futura entra como mais um valor.<br>- Os NPCs ocupam espaço e bloqueiam o movimento.<br>- Não combatem nem podem ser alvo.<br>- Posição validada: dentro do mundo, em chão livre, sem sobrepor entidades ou outros NPCs | `EXPERIMENTAL` |
| Q3 | **Proximidade decidida pelo Core.**<br>- Alcance `range`: 3 m no Vale; mínimo de 4 raios e máximo de 10 m. Distância em 3D a partir do herói.<br>- Falar de longe é recusado (`OUT_OF_RANGE`).<br>- A conversa fecha sozinha quando o personagem se afasta (`away`) ou cai (`defeated`) | `EXPERIMENTAL` |
| Q4 | **Diálogos por dados.**<br>- Nós com texto e até 6 opções.<br>- Condições por opção: nível mínimo, estado de missão ou item no inventário.<br>- Consequências: `accept`, `deliver`, `claim`.<br>- Próximo nó, ou fim da conversa.<br>- O Core confere cada condição e aplica as consequências em ordem; uma recusa (`CONDITION_NOT_MET`, `QUEST_INCOMPLETE` ...) não muda nada.<br>- O cliente só recebe as opções que valem agora | `EXPERIMENTAL` |
| Q5 | **Estados de missão.**<br>- Derivados das regras: `locked` (requisito de nível ou missão anterior), `available` e `ready` (em andamento e cumprida).<br>- Guardados no diário: `active`, `pending` (entregue, com a recompensa guardada) e `done`.<br>- Cada missão é feita uma vez.<br>- Abandonar só vale para missão em andamento, zera o progresso e a devolve a `available`; uma recompensa guardada não pode ser abandonada | `EXPERIMENTAL` |
| Q6 | **Objetivos (até 4 por missão).**<br>- `defeat`: derrotar criaturas da lista; conta para quem deu o golpe final, e as criaturas ressurgem como antes.<br>- `collect`: itens no inventário (bolsa), conferidos na hora e consumidos uma vez na entrega.<br>- `interact`: falar com um NPC | `EXPERIMENTAL` |
| Q7 | **Recompensas pelos sistemas existentes.**<br>- XP por `Battle.Award`, com subida de nível como no combate.<br>- Ouro dentro do limite já existente.<br>- Itens por `Looting.Fit`, como instâncias novas do mesmo contador.<br>- **Tudo ou nada:** se Ouro ou itens não couberem, a entrega acontece uma vez (os itens de coleta são consumidos), a recompensa fica `pending` e o evento `reward-withheld` diz o motivo (`full` ou `limit`).<br>- O resgate (`claim`) sai pelo diário ou pela opção do NPC e paga tudo de uma vez, nunca em parte nem duas vezes | `EXPERIMENTAL` |
| Q8 | **Saves.**<br>- O diário de cada personagem (missões, progresso e conversa aberta) vai no save `0.11.0`, conferido ao carregar: missões conhecidas, ordem canônica, progresso dentro dos limites, requisitos cumpridos e conversa ao alcance.<br>- Um save `0.10.0` (mundo persistente) só migra por pedido explícito (F7), numa cópia com backup e diário vazio.<br>- Saves mais antigos passam antes pelas migrações existentes | `EXPERIMENTAL` |
| Q9 | **Cliente só desenha e pede.**<br>- `client/quest_layer.gd`: modelos dos NPCs com o humanoide do LOTE-046-A e paletas de `client/npc-looks.json`, por `visual`.<br>- Nome e sinal sobre a cabeça: `!` missão disponível, `?` pronta para entregar, `…` em andamento.<br>- Aviso "T — falar com …" ao alcance.<br>- Painel de diálogo: teclas 1–6 ou clique, Esc encerra.<br>- Diário (J) com objetivos, recompensa, abandonar e resgatar.<br>- Visual original, sem referência a interfaces de terceiros | `EXPERIMENTAL` |
| Q10 | **Conteúdo original de demonstração no Vale** (`client/region-quests-scenario.json`, gerado por `tools/make_region.py`).<br>- NPCs: Guardiã Ilda e Batedor Bento.<br>- *Notícias do Batedor*: falar com Bento; 40 XP, 15 Ouro e 2 tônicos.<br>- *Gosma no Prado*: 2 slimes e 16 géis; 150 XP, 60 Ouro e 2 poções de fúria.<br>- *Sentinela de Pedra*: nível 2, derrubar o golem; 300 XP, 120 Ouro e 1 amuleto.<br>- Só itens já existentes no catálogo | `EXPERIMENTAL` |
| Q11 | **Determinismo.**<br>- As novas regras não usam sorteio.<br>- Os eventos saem na ordem dos comandos e das derrotas do tick.<br>- O replay independente em Python (`tools/validate_quests.py`) reproduz eventos, diários e recompensas | `EXPERIMENTAL` |
| Q12 | **Fora deste lote:**<br>- cadeias além do requisito simples de missão anterior;<br>- missões repetíveis, de classe e dinâmicas;<br>- funções de NPC além de diálogo e missões (comércio, fabricação e treinamento continuam proibidos aqui);<br>- recompensas diárias, novas classes e localização dos textos | `NOT_IMPLEMENTED` |

## Procedência (GOV-005)

Implementação própria, sobre o Core, os contratos, os validadores, o humanoide e as suítes existentes, que foram reaproveitados. **Nada foi baixado, instalado ou importado.** Nenhuma ferramenta nova (extrator, editor ou conversor) foi desenvolvida: `tools/derive_contracts_0_12.py` só deriva os esquemas novos dos anteriores, como os `derive_contracts_0_N.py` dos lotes anteriores. Os textos, os nomes e as paletas são originais.

## Limitações conhecidas

1. A navegação das criaturas e a ida automática até um drop não contornam os NPCs: eles bloqueiam o movimento, mas o caminho não os considera, e um NPC no caminho pode travar uma perseguição.
2. O estado de missões que o cliente recebe (sinais, conversa e diário) é o do **primeiro personagem** (jogo de um jogador).
3. Só quem dá o golpe final avança um objetivo de derrota; ajuda de companheiros não conta.
4. Coleta conta só a bolsa: itens equipados não contam nem são consumidos.
5. O replay independente ainda não foi exercitado com **várias derrotas no mesmo tick**, em que a ordem entre progresso e recompensas pode diferir do Core.
6. Os NPCs ficam parados, com o rosto na direção configurada e animação de repouso; não há animação de fala nem de virar para o jogador.
7. Enquanto uma missão está em andamento, quem a deu e quem a recebe mostram o mesmo sinal `…`.
8. Textos só em português, sem localização.
9. Abandonar zera o progresso; refazer um objetivo de derrota depende do ressurgimento da criatura.

## Roteiro de aceite humano (cliente com janela)

Abrir `res://region.tscn`, cujo cenário padrão agora é o do Vale com missões (`0.12.0`).

| ID | Passo | Esperado |
|---|---|---|
| NQ01 | Olhar ao redor do início | Guardiã Ilda e Batedor Bento com nome; `!` sobre Ilda |
| NQ02 | Apertar `T` longe de todos; depois chegar perto de Ilda | longe nada acontece; perto aparece "T — falar com Guardiã Ilda" |
| NQ03 | `T`, escolher com `1`–`6` e com o mouse | painel com fala e opções; as teclas não disparam habilidades |
| NQ04 | Aceitar *Notícias do Batedor* | aviso de missão aceita; `…` sobre Ilda e Bento |
| NQ05 | Abrir o diário (`J`) | missão em andamento, objetivo 0/1, recompensa; `J` fecha |
| NQ06 | Falar com Bento e relatar | `?` antes de relatar; 40 XP, 15 Ouro e 2 tônicos uma vez; a opção some |
| NQ07 | Aceitar *Gosma no Prado*, derrotar slimes e juntar géis | progresso no diário |
| NQ08 | Entregar a Ilda | géis consumidos uma vez; recompensa paga |
| NQ09 | Entregar uma missão com o inventário cheio | "Recompensa guardada": nada perdido nem pago em parte; liberar espaço e resgatar no diário ou com Ilda |
| NQ10 | Abandonar uma missão no diário | progresso zerado; dá para aceitar de novo |
| NQ11 | Afastar-se durante uma conversa | a conversa termina com aviso |
| NQ12 | Salvar (`F5`), reiniciar (`R`), carregar (`F9`) | o diário volta como estava |
| NQ13 | `F7` com um save do mundo persistente | cópia convertida, diário vazio, original intacto |
| NQ14 | Pedir *Sentinela de Pedra* no nível 1 | a opção não aparece até o nível 2 |

Resultado do aceite humano: `HUMAN_ACCEPTANCE_RECORDED / VERIFIED_WITH_CAVEATS` (parecer geral, `SRC-076`: satisfatório, incluindo a correção do aviso de interação e dos cliques nos diálogos do R1; evidências visuais do proprietário). **Resultados individuais de NQ01–NQ14 não inferidos.** [Encerramento](LOT-049-A-CLOSURE-DECISIONS.md).

## Estados preservados

`DEC-027` a `DEC-030` seguem `APPROVED` no escopo conceitual. Das diretrizes do encerramento do LOTE-048-B, só a parte de G4 descrita acima foi implementada (`EXPERIMENTAL`). Continuam `APPROVED / NOT_IMPLEMENTED` as diretrizes G1–G3 e G5–G7, as decisões G2 (derrota) e G4 (recompensas diárias), e as missões repetíveis, de classe e dinâmicas.
