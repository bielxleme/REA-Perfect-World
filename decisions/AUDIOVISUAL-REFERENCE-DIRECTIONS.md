# Direções de referências audiovisuais — RV-01–RV-12

**Fonte:** `SRC-202`, pedido do proprietário de 31/12/2026, que informa a aprovação conceitual de RV-01 a RV-12 a partir da análise de 18 vídeos de 30/12/2026. A análise e os vídeos não estão no repositório e não foram vistos para este registro.
**Estado de cada item:** `APPROVED_CONCEPTUALLY / NOT_AUTHORIZED_TO_IMPLEMENT`.
**Alcance:** não cria lote, ferramenta, contrato, save, asset, orçamento ou parâmetro; não altera gates, roadmap, ordem de lotes nem decisões anteriores. Alegações dos vídeos não são validação técnica, e nenhum conteúdo audiovisual de terceiros foi incorporado.

[Matriz de rastreabilidade](../history/AUDIOVISUAL-REFERENCE-TRACEABILITY.md) · [biblioteca de referências](../governance/references/ART-TECH-VIDEO-REFERENCE-LIBRARY.md)

## RV-01–RV-12

`REAFIRMAÇÃO`: o conteúdo já está registrado e é apenas reunido aqui, sem substituir a origem. `COMPLEMENTO`: há um elemento que os registros citados não dizem. Nenhum item é inteiramente inédito.

| ID | Diretriz | Classificação | Base existente | Elemento acrescentado |
| --- | --- | --- | --- | --- |
| RV-01 | Carregamento progressivo de recursos do mundo, considerando posição, direção e velocidade de deslocamento. | `COMPLEMENTO` | DEC-009 subdivisão 8, DEC-012, DEC-020, ART-03, ART-10, GD88 | Posição e direção como critérios (a velocidade no planejamento do carregamento já consta de DEC-020) |
| RV-02 | Transições naturais que favoreçam carregamento antecipado, sem impor corredores artificiais à exploração. | `COMPLEMENTO` | DEC-012, ART-03, ART-04, EXL-04, GD88 | Transições a serviço do carregamento, sem restringir o caminho |
| RV-03 | Separar a simulação do mundo da sua representação visual, preservando a continuidade de NPCs, criaturas, comunidades e acontecimentos em áreas não renderizadas. | `REAFIRMAÇÃO` | DEC-009 subdivisão 8, GD88, WLI-04, REQ-LOTE007-NPC-INTELLIGENCE, ATD-04 | — |
| RV-04 | Habilidades compostas por fases de preparação, lançamento, impacto e dissipação, com VFX, SFX e animações sincronizados aos eventos confirmados pelo Core. | `COMPLEMENTO` | ACB-06, STU-04, SND-05, ANI-03–04, ATD-10, DEC-009 subdivisão 9 | Impacto e dissipação como fases, com VFX, SFX e animação em cada uma (preparação e conjuração já constam de ACB-06; a sincronia com o Core, de STU-04 e SND-05) |
| RV-05 | Evolução visual das habilidades quando coerente com sua progressão mecânica, sem comprometer legibilidade. | `REAFIRMAÇÃO` | DEC-009 subdivisão 2, STU-05, ATD-11, ATD-12, ATD-03 | — |
| RV-06 | Representação visual dos estados ativos, proteções, resistências, enfraquecimentos e efeitos temporários, sem comunicar propriedades mecânicas inexistentes. | `COMPLEMENTO` | GD48, ATD-03, ATD-14 | Representação visual do conjunto de estados (os indicadores já constam de GD48, e a proibição de o efeito declarar estado, de ATD-14) |
| RV-07 | Efeitos ambientais visuais temporários, como gelo, poeira, vapor, fragmentos e ondulações. Consequências mecânicas exigem aprovação separada. | `REAFIRMAÇÃO` | DEC-009 subdivisão 7, ATD-04, ATD-05, ATD-14, STU-07, ART-08, ART-09 | — |
| RV-08 | Editor modular de efeitos sonoros no REA Studio, com camadas editáveis, gravações próprias, síntese, recursos licenciados e geração original por IA. | `COMPLEMENTO` | SND-09, SND-12, STU-03, STU-10, ART-12, EVO-15, ATD-01, ATD-10 | Editor de som com camadas e gravações próprias (os editores de STU-02 não incluem som) |
| RV-09 | Validação automatizada de efeitos sonoros, incluindo duração, picos, distorção, sincronização, referências, simultaneidade e orçamento de recursos. Preservar a necessidade de avaliação perceptiva humana. | `COMPLEMENTO` | SND-12, ATD-07, GD91, EVO-10 | Critérios automáticos próprios de áudio |
| RV-10 | Assistente de criação de efeitos no REA Studio, com parâmetros editáveis, prévia, validação pelo SimLab, revisão humana e catalogação de recursos aprovados. | `COMPLEMENTO` | DEC-009 subdivisão 9, STU-09, STU-10, STU-12, ATD-06, GD92 | Assistente dedicado a efeitos, da prévia à catalogação |
| RV-11 | Qualidade gráfica adaptável ao perfil de desempenho, preservando os indicadores relevantes de combate. | `REAFIRMAÇÃO` | DEC-009 subdivisão 8, ART-10, ATD-03, EVO-13, GD85, GD89 | — |
| RV-12 | Limites de composição visual, priorização de efeitos relevantes, controle de flashes, tremor de câmera e redução de efeitos redundantes. | `COMPLEMENTO` | ACB-02, ATD-03, STU-06, SND-11, DEC-009 subdivisão 8, GD51, GD60 | Tremor de câmera, redução de redundâncias e limite de composição |

## Natureza das referências

As colunas separam o que é regra do jogo, o que é técnica a avaliar, o que já era experimental e o que ainda precisa existir. Nenhum RV foi declarado `EXPERIMENTAL` pelo proprietário; os estados experimentais abaixo vêm de registros anteriores e continuam como estavam.

| ID | Princípio funcional | Técnica de referência | Parte `EXPERIMENTAL` herdada | Dependências futuras |
| --- | --- | --- | --- | --- |
| RV-01 | O que o jogador vai precisar é preparado antes | Carregamento antecipado por setores | Fórmulas de carregamento e pré-carregamento (DEC-012, DEC-020) | Streaming do mundo, orçamento de memória, POC |
| RV-02 | A exploração não é afunilada para ocultar carga | Transições naturais entre áreas | — | RV-01; composição de mapas |
| RV-03 | O mundo não depende de estar desenhado | Simulação por relevância e distância | Frequências de atualização (DEC-009 subdivisão 8) | Simulação de NPCs e comunidades; limites computacionais |
| RV-04 | A apresentação segue o que o Core confirmou | Efeito em quatro fases, sincronizado | — | Formato dos eventos confirmados (LAC-STU-04); assets autorizados |
| RV-05 | A aparência acompanha a progressão e continua legível | Variantes visuais por marco | — | Progressão de habilidades; critérios de legibilidade |
| RV-06 | Só se mostra o que existe no Core | Indicadores visuais de estado | — | Estados e resistências no Core (GD48) |
| RV-07 | Efeito visual não é consequência mecânica | Partículas e marcas temporárias | — | Orçamento gráfico; aprovação separada para qualquer consequência |
| RV-08 | Todo som tem origem e edição rastreáveis | Camadas, gravação, síntese e geração por IA | — | REA Studio; GOV-005; licenças e autorização de ferramentas de IA |
| RV-09 | A automação não substitui o julgamento de quem ouve | Medições automáticas de áudio e de referências | — | Limiares e orçamentos `PENDING`; formatos de RV-08 |
| RV-10 | Nada é catalogado sem revisão humana | Assistente com parâmetros e prévia | — | REA Studio, SimLab (PA-RV-01), RV-09, DEC-029 |
| RV-11 | A qualidade gráfica não altera o combate | Perfis adaptáveis ao desempenho | Fórmulas de qualidade adaptativa e metas de FPS (DEC-009 subdivisão 8) | Perfis e medições em hardware |
| RV-12 | Clareza e conforto acima da quantidade | Limite de composição, prioridade e controles de intensidade | Priorização adaptativa (STU-06) | Critérios e métricas de avaliação (LAC-STU-05) |

## Condições já registradas que continuam valendo

- A autoridade é do Game Core; apresentação, editor e assistente não decidem dano, estado, coleta ou navegação (DEC-009 subdivisão 9, ATD-14).
- Regras iguais em todos os perfis gráficos e perigos visíveis (DEC-009 subdivisão 8); indicadores essenciais de combate não são omitidos (ATD-03).
- Só persiste o que o Core registra (PA-STU-02).
- Ferramentas, assets e modelos externos dependem de licença, avaliação (GOV-005) e autorização próprias (ATD-01, ART-12).

## Pontos de atenção

As leituras sugeridas são o registro de `SRC-202`. Vale a resolução aprovada pelo proprietário em `SRC-204` (31/12/2026, opção D).

| ID | Ponto | Leitura sugerida (`SRC-202`) | Resolução aprovada (`SRC-204`) | Estado |
| --- | --- | --- | --- | --- |
| PA-RV-01 | RV-10 pede validação pelo SimLab. Os registros atribuem ao SimLab regras do Core (DEC-024); não há registro de validação de imagem ou som nele. | O SimLab confere os eventos e tempos do Core que o efeito consome; aparência e som ficam com RV-09 e a revisão humana. | Validar eventos e tempos pelo SimLab, complementando com validação audiovisual automatizada e avaliação humana. | `APPROVED_CONCEPTUALLY` |
| PA-RV-02 | RV-03 fala em continuidade; GD32 pausa o tempo, por padrão, com o jogo fechado. | A continuidade de RV-03 vale para áreas não desenhadas com o jogo em execução, sem mudar GD32. | Preservar a regra vigente de pausa com o jogo fechado. | `APPROVED_CONCEPTUALLY` |
| PA-RV-03 | A redução de redundâncias de RV-12 pode ocultar informação em combate. | Os limites de ATD-03 e DEC-009 subdivisão 8 prevalecem, como já vale para STU-06 (PA-STU-04). | Indicadores relevantes de combate prevalecem sobre a redução dos efeitos decorativos. | `APPROVED_CONCEPTUALLY` |

## Lacunas documentais

| ID | Falta |
| --- | --- |
| LAC-RV-01 | Autoria, origem e licença dos 18 vídeos e o texto completo da análise. Os arquivos, o conteúdo observado e a relação com os RV foram informados em `SRC-204` ([REF-VID-29–46](../governance/references/ART-TECH-VIDEO-REFERENCE-LIBRARY.md)). |
| LAC-RV-02 | Relação de conteúdo entre REF-VID-29–46 e REF-VID-01–28 (`UNVERIFIED`). |
| LAC-RV-03 | Limiares, métricas e orçamentos de RV-09, RV-11 e RV-12 e os critérios da validação audiovisual automatizada de imagem (PA-RV-01). |
| LAC-RV-04 | Formato das fases e dos eventos confirmados de RV-04 (ligada a LAC-STU-04). |
