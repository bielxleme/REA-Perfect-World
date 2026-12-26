# Consolidação autorizada LOTE053 — economia, demonstração e UI/UX

**Fonte:** `SRC-107`, síntese aprovada pelo proprietário em 26/12/2026, sobre `v0.1.79-lot052` (`2847b861`). Não é transcrição literal.
**Estado do registro:** decisões conceituais `APPROVED / NOT_IMPLEMENTED`, salvo onde indicado `PROPOSED`; não inicia lote, não promove maturidade nem altera gates. Valores, fórmulas, catálogos, limites, licenças e critérios técnicos são `PENDING`.

## Compatibilidade e limites

Este registro complementa, sem substituir, GD35, GD46–47, GD51, GD59–61, GD65–68, GD73, GD81, GD95 e GD97, e EVO-02, EVO-07–08, EVO-10, EVO-12, EVO-14, EVO-16 e EVO-20. GD95 mantém somente o clássico remasterizado no escopo atual; GD97 não reordena roadmap/gates. Parâmetros do LOTE053 continuam `EXPERIMENTAL`; suas cinco interpretações (vínculo por tipo, reserva de missão, contador, pilha e arbitragem direta) continuam `PROPOSED`.

## Bloco A — economia (20)

| ID | Decisão consolidada | Estado e limites |
|---|---|---|
| E01 | Estoque híbrido: ilimitado/não persistente no LOTE053; limitado, reposição e regional futuros. | `APPROVED` conceitual; futuro `PENDING`. |
| E02 | Preços inteiros configuráveis, elegibilidade, atomicidade, antiarbitragem trivial, autosaves e migração com backup. | Implementação local é `EXPERIMENTAL`; políticas/fórmulas `PENDING`. |
| E03 | Mercadores gerais, especializados e regionais; serviços acumuláveis e catálogos configuráveis. | `APPROVED / NOT_IMPLEMENTED`. |
| E04 | Ouro por atividade e consumo natural; sem imposto artificial, punição por inatividade ou conversão de dinheiro real. | Reafirma GD68/monetização; métricas `PENDING`. |
| E05 | Durabilidade por uso, sem destruição; reparação preserva propriedades; armazenamento não desgasta. | Complementa GD59/GD5; taxas `PENDING`. |
| E06 | Refino probabilístico, protegido ou garantido; risco explícito, sem destruição ou poder pago. | Complementa GD36/GD38; regras `PENDING`. |
| E07 | Decomposição/reciclagem voluntária, retorno parcial, confirmação e anti-ciclo. | Complementa GD46; fórmulas `PENDING`. |
| E08 | Coleta regional, básica e profissional; renovável e sem obrigação diária. | Complementa GD66; regras `PENDING`. |
| E09 | Fabricação previsível com variações controladas, básica garantida e múltiplas profissões possíveis. | Complementa GD65; receitas `PENDING`. |
| E10 | Jogadores simulados progressivos com recursos reais; sem geração arbitrária ou monopólio essencial. | Compatível com GD33; escopo offline `PENDING`. |
| E11 | Armazéns individual/compartilhado e especializados futuros; anti-duplicação e sem perda por inatividade. | Complementa GD35/GD61; autoridade `PENDING`. |
| E12 | Vínculo configurável (livre, aquisição, equipar, personagem ou perfil). | Complementa GD73; não ratifica vínculo por tipo do LOTE053. |
| E13 | Raridade separada de qualidade, nível, refino, encaixes e atributos. | Reafirma decisões existentes; sem regra nova. |
| E14 | Ouro individual e reserva voluntária entre personagens do mesmo perfil/mundo. | Resolução conceitual de compartilhamento; implementação/anti-duplicação `PENDING`. |
| E15 | Mundo fechado pausado inicialmente; continuidade limitada opcional futura, sem punição/recursos perdidos. | Resolução conceitual; segurança/limites `PENDING`. |
| E16 | Recompra limitada pelo mesmo preço, preservando características e histórico offline. | `APPROVED / NOT_IMPLEMENTED`; fora do LOTE053. |
| E17 | Favoritos, bloqueios e confirmações contra operações acidentais, persistidos e autoritativos. | `APPROVED / NOT_IMPLEMENTED`. |
| E18 | Reputação/missões/conquistas podem gerar ofertas/descontos limitados, sem bloquear essencial ou arbitragem. | Complementa GD58; parâmetros `PENDING`. |
| E19 | Economia regional e rotas futuras; lucro por atividade/transporte/disponibilidade; dinâmica futura. | `APPROVED`; não muda LOTE053. |
| E20 | Ouro é principal; fichas/medalhas só por autorização; REA Cash separado, sem P2W. | Reafirma monetização; detalhes `PENDING`. |

## Bloco B — demonstração técnica (10)

EVO-02 é complementada por uma demonstração integrada em região pequena; não é cronograma nem próxima etapa. B02 (povoado, áreas, NPCs, missões, criaturas, masmorra/chefe) e B07 (15–30 min) são **metas ilustrativas**, não requisitos rígidos.

| ID | Diretriz | Estado |
|---|---|---|
| B01–B02 | Experiência MMORPG integrada, região compacta/diversa. | `APPROVED / NOT_IMPLEMENTED`; quantidades ilustrativas. |
| B03 | Guerreiro, Arqueiro e Mago provisórios, distintos; sem associação racial definitiva. | `APPROVED / NOT_IMPLEMENTED`. |
| B04 | Criação/seleção, humano, personalização, IDs, saves independentes e offline. | `APPROVED / NOT_IMPLEMENTED`. |
| B05 | Tutorial contextual opcional e proteção inicial. | Complementa GD63; `NOT_IMPLEMENTED`. |
| B06 | Jornada 1–10 representativa, exploração livre e narrativa original. | `APPROVED`; não limita progressão. |
| B07 | Masmorra solo repetível, sem limite diário, encontros/guardião/chefe. | `APPROVED`; duração ilustrativa. |
| B08 | Dificuldade progressiva, sem escala universal oculta ou modalidade acelerada. | Compatível com GD95; `NOT_IMPLEMENTED`. |
| B09 | Ciclo básico: comércio, coleta, fabricação, durabilidade, reparo e armazém individual. | `APPROVED` conceitual; não autoriza implementação. |
| B10 | Matriz funcional/técnica/audiovisual/operacional/humana; três classes, CI, saves, desempenho, UI, PT-BR/EN, distribuição e notas. | `PROPOSED` como critério futuro; preserva GD97/gates. |

## Bloco C — UI/UX (6)

| ID | Diretriz | Estado |
|---|---|---|
| U01 | Familiaridade clássica modernizada, identidade própria, sem cópia de interface/recursos protegidos. | `APPROVED / NOT_IMPLEMENTED`; EVO-14/16. |
| U02 | Gerenciador central de janelas, HUD editável e proteção contra ações de jogo durante edição. | `PROPOSED / NOT_AUTHORIZED_TO_IMPLEMENT`. |
| U03 | Cores semânticas com texto/símbolo; paleta hexadecimal é candidata, sujeita a contraste. | `PROPOSED`; não depender só de cor. |
| U04 | Cinzel/Inter candidatas; licença, caracteres, contraste, fontes locais e escala. | `PROPOSED`; licença `PENDING`. |
| U05 | HUD clássico modernizado/personalizável; organização aprovada conceitualmente, acabamento pendente. | `APPROVED / NOT_IMPLEMENTED`. |
| U06 | Grade de inventário com filtros, busca, ordenação, arraste, favoritos/bloqueios/tooltips; exemplo visual candidato. | `PROPOSED`; Core permanece autoridade. |

A fundação UI/UX compartilhada segue candidata futura, sem interfaces/assets nesta tarefa e sem autorização de implementação.
