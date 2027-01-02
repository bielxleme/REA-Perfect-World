# Diretrizes visuais e de qualidade audiovisual — VIS-01–VIS-08

**Fonte:** `SRC-217`, decisões estratégicas informadas como aprovadas pelo proprietário, 02/01/2027.
**Estado de cada item:** `APPROVED_CONCEPTUALLY / NOT_AUTHORIZED_TO_IMPLEMENT`.
**Alcance:** não cria lote, ferramenta, contrato, save, asset, dependência, orçamento ou parâmetro; não altera gates, roadmap, ordem de lotes nem decisões anteriores. Os identificadores `VIS-` são **provisórios**.

[Matriz de rastreabilidade](../history/VISUAL-QUALITY-TRACEABILITY.md) · [referências REF-VID-47–52 e Grand Chase](../governance/references/ART-TECH-VIDEO-REFERENCE-LIBRARY.md#seis-vídeos-de-qualidade-audiovisual-src-217-02012027) · [proposta de próximos lotes e CI seletiva](../governance/roadmap/NEXT-LOTS-AND-SELECTIVE-CI-PROPOSAL.md) (`PROPOSED`)

## VIS-01–VIS-08

`REAFIRMAÇÃO`: o conteúdo já está registrado e é apenas reunido, sem substituir a origem. `COMPLEMENTO`: há elemento que os registros citados não dizem. `NOVA`: não há registro anterior que diga a mesma coisa, embora haja temas relacionados.

| ID | Diretriz aprovada | Classificação | Base existente | Elemento acrescentado |
| --- | --- | --- | --- | --- |
| VIS-01 | Identidade artística original inspirada nos MMORPGs clássicos, com evolução gráfica adaptável. Não reproduzir recursos, mapas, personagens ou interfaces específicas de outros jogos. | `REAFIRMAÇÃO` | DEC-021, ART-01, GD85, EVO-16, U01, DEC-003, DEC-004 | — |
| VIS-02 | Qualidade gráfica híbrida: predefinições, personalização manual, recomendação automática local e adaptação opcional. Apresentação clássica ou aprimorada, sem mudar regras, dar vantagem ou ocultar informação essencial. Nomes de perfis e parâmetros discutidos são ilustrativos. | `COMPLEMENTO` | DEC-009 subdivisão 8, DEC-021, ATD-03, ART-10, EVO-13, GD85, GD89, RV-11 | Recomendação automática **local** e adaptação **opcional** |
| VIS-03 | Câmera híbrida: primeira pessoa, terceira pessoa manual, acompanhamento automático configurável, intervenção manual e visão elevada. Preservar os controles clássicos e suas melhorias. A primeira pessoa em combate precisa ser validada. Considerar acessibilidade, enjoo, obstáculos e sensibilidade configurável. | `COMPLEMENTO` | ATD-02, GD87, EVO-17, GD51, WLI-10 | Acompanhamento automático configurável; validação da primeira pessoa em combate; enjoo, obstáculos e sensibilidade como critérios |
| VIS-04 | Nível e poder não determinam aparência. A evolução visual decorre dos equipamentos e cosméticos utilizados. Cosméticos não dão poder. | `REAFIRMAÇÃO` (classificação do proprietário) | `REQ-LOTE008-CHARACTER-CREATION` #5, GD10, REQ-MON-005, ANI-08, ATD-13 | A frase "nível e poder não determinam aparência" não foi localizada com essa redação nos registros; fica registrada aqui |
| VIS-05 | Interfaces originais com atmosfera clássica e recursos modernos de legibilidade, acessibilidade e personalização. Temas futuros podem compartilhar o mesmo funcionamento. Aplicar a GOV-006 com avaliação especializada de UI/UX, não só validação funcional. | `COMPLEMENTO` | DEC-023, U01, U05, EVO-14, GD51, [GOV-006](../governance/GOV-006.md) | Avaliação **especializada** na aplicação da GOV-006 |
| VIS-06 | Estratégia híbrida do REA Studio e laboratório: produção manual, procedural e automatizada; recursos reutilizáveis, próprios ou licenciados. | `REAFIRMAÇÃO` | ART-11, ART-12, SND-09, ANI-10–12, ATD-01, ATD-10, EVO-16, STU-01, STU-03, STU-10, DEC-032, GOV-005 | — **Nenhuma decisão nova:** o ID só aponta para as existentes |
| VIS-07 | Área piloto de qualidade audiovisual integrada no Vale existente, reunindo ambiente, personagem, interface, combate e áudio, como referência artística própria para futuras expansões. A posição no roadmap depende dos gates. | `NOVA` | Relacionados: EVO-02 e B01–B02 (demonstração em região pequena), ATD-07 (cenas controladas), DEC-009 subdivisão 9 | Área piloto no Vale como referência artística |
| VIS-08 | Equilibrar entregas técnicas, jogabilidade e evolução audiovisual; evitar longas sequências só técnicas quando não forem necessárias; pedir evidência visual nas entregas que afetem a experiência do jogador; mudança visual não é obrigatória em todo lote técnico. | `NOVA` | Relacionados: GOV-003, GD97, B10 (`PROPOSED`), GOV-006 | Regra de equilíbrio e de evidência visual por entrega |

## Restrição de conteúdo preservada

**Classificação:** `COMPLEMENTO`. A exclusão de religião e mitologia (DEC-002, DEC-022, DEC-021 e demais) continua. O proprietário explicita que a exclusão alcança conteúdos **religiosos, demoníacos, ocultistas e espíritas**, inclusive **nomes, narrativas e símbolos**. Mitologia não é repetida no texto novo e **segue excluída** pelas decisões anteriores. Vale também para referências, assets, efeitos, áudio e cosméticos.

## Referência conceitual: Grand Chase

**Classificação:** `NOVA` referência. Referência conceitual ampla de habilidades e combos de **todo o elenco**, especialmente execução, animação, fluidez, impacto e composição audiovisual. Não reproduzir habilidades específicas, nomes, personagens, recursos, áudio ou arte protegidos. Nenhum material de Grand Chase foi importado ou visto para este registro.

## Pontos de atenção

A tabela abaixo guarda os pontos e as leituras do primeiro registro (`SRC-217`). Eles foram **respondidos** pelos [esclarecimentos aprovados](#esclarecimentos-aprovados-pa-vis-0106-src-218-02012027), que prevalecem. Nenhum altera decisão anterior.

| ID | Ponto | Leitura sugerida |
| --- | --- | --- |
| PA-VIS-01 | DEC-009 subdivisão 8 nomeia seis perfis gráficos; VIS-02 diz que os nomes discutidos são ilustrativos. | A lista da DEC-009 fica preservada como registrada; VIS-02 não a substitui nem a amplia. Os nomes definitivos continuam `PENDING`, como já diz a DEC-021 para temas. |
| PA-VIS-02 | VIS-03 não cita as perspectivas de ombro e de foto, nem a terceira pessoa como padrão (ATD-02). | Continuam valendo; VIS-03 não as retira. |
| PA-VIS-03 | VIS-04 diz que nível e poder não determinam aparência; DEC-009 subdivisão 2, RV-05, STU-05 e ATD-12 preveem evolução visual das **habilidades** pela progressão. | VIS-04 trata da aparência do **personagem**; a evolução visual das habilidades fica preservada, sem dar poder. |
| PA-VIS-04 | VIS-07 usa "área piloto"; DEC-026 e D35-03 tratam de região piloto do **PW Reference**. | São coisas diferentes: o Vale é conteúdo original da Frente B. VIS-07 não muda a região aprovada da Frente A. |
| PA-VIS-05 | O documento mestre diz que o projeto não depende de Grand Chase. | Referência conceitual não cria dependência; "todo o elenco" é o alcance da observação, não uma lista de habilidades a recriar. |
| PA-VIS-06 | VIS-08 pede evidência visual; a GOV-006 não autoriza, por si, abrir janelas ou capturar telas. | Cada captura continua seguindo as autorizações aplicáveis; o pedido de lote que afete a experiência deve incluí-la. |

## Esclarecimentos aprovados PA-VIS-01–06 (`SRC-218`, 02/01/2027)

Parecer do gestor, informado pelo proprietário. **Estado:** `APPROVED_CONCEPTUALLY / NOT_AUTHORIZED_TO_IMPLEMENT`. São esclarecimentos de VIS-01–08 e das decisões existentes; não criam decisão paralela.

| ID | Esclarecimento aprovado |
| --- | --- |
| PA-VIS-01 | Os nomes dos perfis gráficos são provisórios. A estética clássica não precisa estar vinculada a uma qualidade gráfica inferior. |
| PA-VIS-02 | Preservar as diretrizes existentes sobre câmera de ombro e modo fotografia, além da primeira pessoa, da terceira pessoa manual e automática e da visão elevada. A primeira pessoa em combate depende de validação de viabilidade e jogabilidade. |
| PA-VIS-03 | A aparência permanente do personagem não depende do nível ou do poder. A apresentação de equipamentos e cosméticos segue as decisões anteriores. Efeitos temporários de habilidades seguem as próprias regras. |
| PA-VIS-04 | A área piloto será desenvolvida no Vale original do REA, sem reproduzir uma região específica de Perfect World. |
| PA-VIS-05 | Grand Chase é referência exclusivamente conceitual para habilidades, combos, animações e efeitos audiovisuais, sem dependência técnica ou reprodução de conteúdo protegido. As restrições religiosas estabelecidas são preservadas. |
| PA-VIS-06 | Capturas automatizadas exigem autorização e devem preservar a privacidade. |

A avaliação especializada de UI/UX (VIS-05) está no [complemento da GOV-006](../governance/GOV-006.md#complemento-src-218-02012027).

## Lacunas documentais

| ID | Falta |
| --- | --- |
| LAC-VIS-01 | Arquivos, autoria, origem e licença de REF-VID-47–52; texto da análise do gestor; validação de áudio, desempenho e das afirmações de uso de IA. |
| LAC-VIS-02 | Relação de conteúdo entre REF-VID-47–52 e REF-VID-01–46 (`UNVERIFIED`). |
| LAC-VIS-03 | Quem faz e como se faz a avaliação especializada de UI/UX (VIS-05). **Quem:** respondido (`SRC-218`). O roteiro de como avaliar continua em aberto. |
| LAC-VIS-04 | Orçamentos de memória, quadro e tamanho de assets e o hardware de referência (VIS-02, VIS-07). |
| LAC-VIS-05 | Critérios de validação da primeira pessoa em combate (VIS-03). |
| LAC-VIS-06 | Quais materiais de Grand Chase foram observados e por qual fonte. |
