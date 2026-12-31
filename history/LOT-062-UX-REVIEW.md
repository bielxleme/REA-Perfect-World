# LOTE062 — avaliação de Game UI/UX (GOV-006)

Fonte `SRC-194`, 30/12/2026. Base: imagens em janela real da revisão de `SRC-193` ([evidências](LOT-062-VALIDATION.md)). As sugestões nasceram `PROPOSED / NOT_AUTHORIZED_TO_IMPLEMENT`; o proprietário decidiu parte delas em `SRC-195` (tabela abaixo). A tabela original não foi alterada.

## Situação depois de `SRC-195` (30/12/2026)

| ID | Situação |
| --- | --- |
| UX-01, UX-02, UX-05, UX-06, UX-09 | `APPROVED / IMPLEMENTED_LOCAL`, testadas sem janela e em janela real (`SRC-196`); avaliação do proprietário `PENDING`. |
| UX-03 | Histórico aberto cobrir o cenário não é defeito por si só; o bloqueio de clique fica. Nada a fazer. |
| UX-04, UX-08, UX-10, UX-11 | `APPROVED_CONCEPTUALLY / NOT_AUTHORIZED_TO_IMPLEMENT` como FUT62-01, 02 e 04 ([decisões](../decisions/LOT-062-DECISIONS.md)). |
| UX-07 | `PROPOSED`; sem decisão. |

A avaliação das imagens desta correção foi feita depois da janela real (`SRC-196`, abaixo).

## Propostas do aceite combinado (`SRC-199`, 31/12/2026)

A revisão do gestor não apontou defeito visual impeditivo. As quatro propostas abaixo são **`PROPOSED / NOT_AUTHORIZED_TO_IMPLEMENT`**. O pedido não detalha o que foi visto em cada uma; a prioridade é sugestão do agente, pela escala deste documento.

| ID | Pri. | Proposta | Cruzamento (sem substituir) |
| --- | --- | --- | --- |
| UX-17 | P3 | Padronizar o visual do diário de missões. | Referência visual aprovada no [LOTE055](../decisions/LOT-055-DECISIONS.md) (imagens não anexadas); UX-11 e FUT62-04 (tema e acabamento das janelas); D62-05. |
| UX-18 | P2 | Indicar que uma fabricação está indisponível. | A oficina já mostra o motivo do Core ("× faltam materiais") e o botão continua pedindo; a proposta não move a decisão para o cliente. UX-15 (recusas informativas) e FUT62-03 (oficina). |
| UX-19 | P2 | Melhorar a legibilidade do mapa regional. | P62-05 (mapa menor em telas compactas); FUT62-04. Distinto de FUT62-06, que trata do minimapa. |
| UX-20 | P3 | Organizar as informações técnicas do F3. | D62-07, V62-03 e P62-12 (o F3 guarda o texto técnico, na ordem do F4); separação do log técnico nas [direções de observabilidade](../decisions/OBSERVABILITY-DIRECTIONS.md); F3 cobrindo mapa e rastreador em 800×576 (`SRC-192`). |

## Revisão visual independente e decisão (`SRC-197`, 31/12/2026)

O proprietário informou a conclusão da revisão independente das 12 imagens: **organização visual `APPROVED` para o estágio atual do desenvolvimento**. A imagem 10 mostra a frase anterior do save danificado, substituída depois dela.

Melhorias **`APPROVED_CONCEPTUALLY / NOT_AUTHORIZED_TO_IMPLEMENT`**, cruzadas com o que já havia:

| Item | Melhoria | Relação (sem duplicar) |
| --- | --- | --- |
| UX-12 | Legibilidade da recarga das habilidades. | Novo. |
| UX-13 | Posicionamento contextual das dicas de interação. | Continua UX-02 (só o histórico) e toca UX-07 (rastreador). |
| UX-14 | Diferenciar a gravidade das notificações. | Complementa P62-13. |
| UX-15 | Mensagens de recusa mais informativas. | Continua UX-06. |
| UX-16 | Refinar a apresentação do histórico. | Posterior a UX-05. |
| FUT62-05 | Investigar cura nominal e efetiva: "Você cura 24" com a vida cheia (captura de recarga). Só investigação; regra não muda. | Novo. |
| FUT62-06 | Aproveitar melhor o espaço do minimapa. | Recorte de disposição; o acabamento artístico segue em FUT62-04. |
| FUT62-01/02 | Padronizar as informações flutuantes no mundo. | Sem novo identificador: entra nas duas (regras visuais e sobreposição). |

## Imagens das correções (`SRC-196`, 30/12/2026)

Base: capturas em janela real posteriores a `SRC-195` ([evidências](LOT-062-VALIDATION.md)). Os cinco ajustes aparecem como descritos. As sugestões nasceram `PROPOSED / NOT_AUTHORIZED_TO_IMPLEMENT`, na ordem de prioridade; a situação atual está em `SRC-197`, acima.

| ID | Pri. | Visto | Efeito | Proposta |
| --- | --- | --- | --- | --- |
| UX-12 | P2 | Durante a recarga, a contagem ("9,2 s") fica sobre o nome e o custo da habilidade. Já era assim antes do LOTE062. | Some qual habilidade está em recarga. | Contagem menor numa faixa própria, ou nome mantido legível sob o escurecimento. |
| UX-13 | P2 | Em 800×576 a dica de interação, deslocada para a direita do histórico, começa em y = 420 e o rastreador acaba em y = 427. As letras encostam na borda; nenhum texto é coberto. Rastreador mais alto não foi medido. | A correção do histórico aproximou a dica do rastreador. | A dica considerar também o rastreador e ganhar fundo próprio. |
| UX-14 | P2 | Recusa corriqueira ("habilidade não aprendida") usa o mesmo cartão vermelho "! ATENÇÃO" de uma falha de save. | O alerta grave perde peso. | Cartão mais discreto para recusas que somem sozinhas. |
| UX-15 | P2 | Na loja, o alerta "Não foi possível: ainda não". Frase anterior a esta correção. | Não diz o que falta. | Frase que nomeie a ação e a causa. |
| UX-16 | P3 | Linha cortada no alto do histórico: sobram só os pés das letras, como um traço. | Parece sujeira na tela. | Altura do painel em múltiplos da linha desenhada. |

UX-07 continua `PROPOSED`: o rastreador ainda cobre parte do cenário e de nomes em 800×576.

## Sugestões de `SRC-194`

Maturidade considerada: protótipo jogável, arte e formas sintéticas, um perfil de HUD sem personalização. Por isso a prioridade é leitura e uso, não acabamento.

**Prioridade:** P1 atrapalha ler ou jogar nesta revisão; P2 reduz clareza; P3 depende de arte ou de fase posterior.

| ID | Pri. | Visto | Efeito | Proposta |
| --- | --- | --- | --- | --- |
| UX-01 | P1 | Rolado para ler o passado, uma mensagem nova leva o histórico ao fim (medido: 404/434 → 471/471). | Em combate não se consegue reler. | Acompanhar o fim só quando já se está nele. |
| UX-02 | P1 | A dica "T ou clique — falar com…" é desenhada sobre o histórico em 800×576. | Dois textos um sobre o outro. | A dica contornar o histórico, como já contorna a barra. |
| UX-03 | P1 | Histórico aberto esconde itens no chão em 800×576 ("12 de Ouro", "Lâmina Curta" injetados) e personagens atrás dele. | Perde-se saque e clique. | Nascer menor (2–3 linhas) no compacto, ou esmaecer e deixar o clique passar quando parado. |
| UX-04 | P1 | Nomes distantes medem 6–9 px ("agressiva · repouso" 6,4; "Golem 80/80" 8; "Guardiã Ilda" 9,4). | Ilegível. | Altura mínima de cerca de 11–12 px, ou ocultar além de uma distância. |
| UX-05 | P2 | Painel do histórico vazio ocupa até 433×215 px sem conteúdo. | Parece bloco quebrado. | Altura conforme o conteúdo. |
| UX-06 | P2 | Alertas longos, "Nada será repetido sozinho." repetido em cada um, e o nome interno `slot "crafting"`. | Leitura lenta e tom técnico. | Frase curta por alerta, aviso comum uma vez, sem nome de slot (o F3 mantém). |
| UX-07 | P2 | Em 800×576 o rastreador cobre o nome e o estado da criatura em combate. | Some a informação da luta. | Recolher o rastreador durante o combate no compacto. |
| UX-08 | P2 | "NÍVEL 2" sobre "Herói 95/95"; "4 de Ouro" sobre o personagem. | Textos se misturam. | Deslocar na vertical quando colidirem. |
| UX-09 | P2 | "6 · Enfraquecimento" deixa "6 ·" sozinho na primeira linha. | Botão parece desalinhado. | Número da tecla num canto, separado do nome. |
| UX-10 | P3 | O "!" de missão (cerca de 20 px) se perde na placa e no cenário. | Missão disponível passa despercebida. | Marcador maior, com contorno ou fundo próprio. |
| UX-11 | P3 | Habilidades só em texto; janelas e painéis com bordas de estilos diferentes. | Aparência ainda de ferramenta. | Ícones originais e um tema único, quando houver fase de arte. |

A passagem de escala em 1600×900, que muda o histórico de lugar, está em P62-11 nas [decisões](../decisions/LOT-062-DECISIONS.md).
