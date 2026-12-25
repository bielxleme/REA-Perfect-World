# Decisões do proprietário — GD30–GD54

**Fonte:** `SRC-097`, aprovação explícita do proprietário em 23/12/2026, após o encerramento documental do `LOTE-050-B` em `25862ff`.
**Estado:** `APPROVED / NOT_IMPLEMENTED` para todas as decisões abaixo. Esta é uma consolidação conceitual; não autoriza implementação, engenharia reversa, alteração de runtime ou início de lote.

Este registro complementa [GD9–GD29](LOT-050-A-CLOSURE-DECISIONS.md), [LOTE-050-B](LOT-050-B-DECISIONS.md) e a [matriz de rastreabilidade GD30–GD54](../history/LOT-050-B-GD30-GD54-TRACEABILITY.md). Não cria `DEC-033+`, não substitui decisões anteriores e preserva todos os gates e adiamentos vigentes.

## Invariantes transversais

1. **Offline-first e determinismo:** o modo individual funciona localmente, sem conta, IA externa ou conexão permanente; multiplayer futuro não retroativamente passa a ser requisito do jogo offline.
2. **Sem pay-to-win:** poder, progressão, automação funcional, materiais, pontos, equipamentos e informação funcional não são exclusivos premium. As duas moedas principais aprovadas e a separação entre economia jogável e cosmética permanecem intactas.
3. **Sem punição por inatividade:** ausência ou jogo fechado não remove progresso, efeitos, recursos ou conteúdo essencial. Evolução de bots com jogo fechado permanece `PENDING`.
4. **Parametrização pendente:** números, fórmulas, probabilidades, catálogos, limites, nomes adicionais e balanceamento são `PENDING`; protótipos futuros são `EXPERIMENTAL` até validação e aprovação humana.
5. **Acessibilidade e conteúdo essencial:** dificuldade extrema, escolhas secundárias, automação, desafios escaláveis e recursos visuais não bloqueiam a progressão principal.

## Decisões aprovadas

| ID | Tema | Decisão conceitual aprovada | Estado |
|---|---|---|---|
| GD30 | Comportamento das criaturas | IA híbrida configurável, determinística e offline com estados passivo, reativo, agressivo, territorial, cooperativo, evasivo, tático e patrulha; espécies, chefes, obstáculos, visão, perseguição, retorno, respawn e aliados configuráveis | `APPROVED / NOT_IMPLEMENTED` |
| GD31 | Dificuldade regional | Regiões têm dificuldade natural; instâncias e desafios opcionais podem escalar, com recompensas e mecânicas proporcionais; regiões antigas podem continuar relevantes | `APPROVED / NOT_IMPLEMENTED` |
| GD32 | Tempo e clima | Dia/noite, clima e calendário configuráveis, com efeitos ambientais e rotinas; tempo avança em execução e pausa por padrão com o jogo fechado | `APPROVED / NOT_IMPLEMENTED` |
| GD33 | Bots autônomos | Personagens simulados identificáveis, sob regras fundamentais equivalentes, com simulação distante simplificada e atividade durante a execução; sem IA externa | `APPROVED / NOT_IMPLEMENTED` |
| GD34 | Narrativa e consequências | Narrativa principal acessível; diálogos, memória, reputação, relações e consequências recuperáveis quando apropriado; escolhas irreversíveis exigem aviso | `APPROVED / NOT_IMPLEMENTED` |
| GD35 | Múltiplos personagens | Progressão individual por personagem e compartilhamento controlado de cosméticos elegíveis, conquistas, coleções, armazenamento e recursos transferíveis, com prevenção de duplicação | `APPROVED / NOT_IMPLEMENTED` |
| GD36 | Atributos de equipamentos | Fundamentos fixos, secundários com aleatoriedade controlada, personalização progressiva e probabilidades transparentes; raridades inferiores permanecem viáveis | `APPROVED / NOT_IMPLEMENTED` |
| GD37 | Recompensas em grupo | Loot individual, sorteio, rodízio, necessidade/ganância ou líder com consentimento; Ouro, participação, bots e prevenção de apropriação configuráveis | `APPROVED / NOT_IMPLEMENTED` |
| GD38 | Gemas, encaixes e encantamentos | Gemas ofensivas, defensivas e utilitárias; combinação, evolução, remoção, encaixes limitados e encantamentos jogáveis, sem destruição de equipamento | `APPROVED / NOT_IMPLEMENTED` |
| GD39 | Consumíveis | Poções, alimentos, elixires, antídotos e pergaminhos situacionais, com recarga, acumulação, restrições competitivas e uso automático opcional; sem fome/sede obrigatória | `APPROVED / NOT_IMPLEMENTED` |
| GD40 | Movimentação | Caminhar, correr, saltar e, quando compatível, nadar, mergulhar, voar, montarias, escalada e movimentos especiais; combate e restrições contextuais preservam relevância terrestre | `APPROVED / NOT_IMPLEMENTED` |
| GD41 | Talentos | Árvores gerais, de classe, especialização e utilidade, com uma especialização de classe ativa, presets, redistribuição acessível e limites de investimento | `APPROVED / NOT_IMPLEMENTED` |
| GD42 | Proficiência | Evolução por uso efetivo e investimento, para armas, armaduras, habilidades, profissões e montarias; retornos decrescentes e prevenção de repetição improdutiva | `APPROVED / NOT_IMPLEMENTED` |
| GD43 | Evolução de habilidades | Níveis, requisitos, ramificações e variantes, desbloqueados por progressão, recursos jogáveis, missões, treinadores e exploração | `APPROVED / NOT_IMPLEMENTED` |
| GD44 | Combos e sinergias | Interações contextuais opcionais entre habilidades, atributos, elementos e estados; utilidade isolada, indicadores e proteção contra multiplicadores ou controle excessivos | `APPROVED / NOT_IMPLEMENTED` |
| GD45 | Ameaça e papéis | Ameaça dinâmica por dano, cura, provocação, proximidade e criatura; papéis tanque, dano, cura, suporte, controle e híbridos, sem eliminar jogo solo | `APPROVED / NOT_IMPLEMENTED` |
| GD46 | Reciclagem de equipamentos | Venda por Ouro, desmontagem, reconstrução elegível, transferência parcial compatível, extração e desbloqueio visual, com confirmações e prevenção de duplicação | `APPROVED / NOT_IMPLEMENTED` |
| GD47 | Comércio com NPCs | Itens essenciais estáveis, variações controladas, estoques e comerciantes regionais, recompra e prevenção de ciclos econômicos infinitos | `APPROVED / NOT_IMPLEMENTED` |
| GD48 | Efeitos e resistências | Buffs, debuffs, contínuos, controle, escudos, absorção, imunidades e resistências configuráveis, com purificação, retornos decrescentes e indicadores | `APPROVED / NOT_IMPLEMENTED` |
| GD49 | Elementos e afinidades | Metal, Madeira, Água, Fogo e Terra como propriedades naturais seculares; afinidades, fraquezas e danos configuráveis, sem elemento superior permanente | `APPROVED / NOT_IMPLEMENTED` |
| GD50 | Treinamento de builds | Bonecos, arenas, inimigos, builds temporárias, comparações e treino com bots, isolados da economia e sem recompensas reais; gratuito e offline | `APPROVED / NOT_IMPLEMENTED` |
| GD51 | Dificuldade e acessibilidade | Dificuldade regional e desafios opcionais; acessibilidade independente para interface, texto, controles, efeitos, câmera e assistência, sem custo ou dificuldade extrema obrigatória | `APPROVED / NOT_IMPLEMENTED` |
| GD52 | Enciclopédia | Base essencial inicial e descoberta progressiva, filtros, favoritos, localização descoberta, probabilidades transparentes e proteção contra spoilers, derivada de dados oficiais offline | `APPROVED / NOT_IMPLEMENTED` |
| GD53 | Resolução de combate | Precisão, esquiva, crítico, bloqueio, aparar, penetração e esquiva ativa configuráveis, físicos/mágicos/elementais, determinísticos e com retornos decrescentes necessários | `APPROVED / NOT_IMPLEMENTED` |
| GD54 | Companheiros | Categorias cosmética, combate, utilitária e montarias, preservando a identidade de classes de mascotes; obtenção/evolução jogáveis, comandos, limites e sem perda permanente | `APPROVED / NOT_IMPLEMENTED` |

## Pendências e pontos de atenção

- `GD32`/`GD33`: simulação ou evolução de bots com jogo fechado continua `PENDING`; tempo pausado por padrão não resolve esse gate.
- `GD35`: escopo, autoridade e prevenção de duplicação de armazenamento/recursos compartilhados permanecem `PENDING`.
- `GD40`: compatibilidade, gates regionais, dano de queda, modalidades aéreas/aquáticas e ordem de implementação permanecem `PENDING`.
- `GD49`/`GD53`: fórmulas clássicas são apenas referência; coeficientes, afinidades, taxas e limites precisam de evidência e validação do Balance Engine/Simulation Lab.
- `GD50`: reaproveitamento do Simulation Lab é `PENDING`; ferramentas do jogador e do Studio permanecem separadas.
- `GD52`: critérios de dados oficiais, descoberta e spoiler são `PENDING`.
- `GD54`: fronteiras entre cosmético, companheiro funcional, montaria e invocação de classe permanecem `PENDING`.

Nenhum desses pontos bloqueia o estado conceitual `APPROVED`; todos bloqueiam especificação técnica e implementação até autorização própria.
