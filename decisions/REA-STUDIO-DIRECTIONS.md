# Direções conceituais do REA Studio

**Fonte:** `SRC-160`, pedido do proprietário de 29/12/2026 que consolida discussões feitas em paralelo ao LOTE060-B. É uma síntese, não uma transcrição literal; as discussões originais não estão no repositório.
**Estado de cada item:** `APPROVED_CONCEPTUALLY / NOT_AUTHORIZED_TO_IMPLEMENT`. STU-06 é também `EXPERIMENTAL`.
**Alcance:** não cria lote, ferramenta, contrato, save, asset ou parâmetro; não altera gates, roadmap, ordem de lotes, o LOTE060-B nem decisões anteriores. "REA Studio" é o REA Game Studio de [DEC-024](DEC-024.md).

**Atualização `SRC-161` (29/12/2026):** o proprietário aprovou as leituras de PA-STU-01 a PA-STU-04 ([pontos de atenção](#pontos-de-atenção)), preservando a DEC-029, a autoridade do Core e o `EXPERIMENTAL` de STU-06; manteve pendente a questão de conteúdo comunitário e mods; e corrigiu a identificação dos seis vídeos ([referências](../governance/references/ART-TECH-VIDEO-REFERENCE-LIBRARY.md)). Continua sem autorização de implementação.

[Matriz de rastreabilidade](../history/REA-STUDIO-TRACEABILITY.md).

## STU-01–STU-15

`REAFIRMAÇÃO`: o conteúdo já está registrado e é apenas reunido aqui, sem substituir a origem. `COMPLEMENTO`: há um elemento que os registros citados não dizem. Nenhum item é inteiramente inédito.

| ID | Diretriz | Classificação | Base existente | Elemento acrescentado |
| --- | --- | --- | --- | --- |
| STU-01 | Arquitetura modular do Studio, com reaproveitamento de ferramentas existentes e aplicação da GOV-005 antes de qualquer desenvolvimento próprio. | `REAFIRMAÇÃO` | DEC-024, GOV-005, GD92, GD93 | — |
| STU-02 | Editores de habilidades, criaturas, NPCs, missões, diálogos, mapas, itens, fabricação e interfaces ([detalhe](#editores-previstos-stu-02)). | `REAFIRMAÇÃO` | DEC-024 e módulos citados abaixo | — |
| STU-03 | Produção audiovisual híbrida, assistida por IA, com componentes reutilizáveis. | `REAFIRMAÇÃO` | ART-11, SND-09, ANI-10–12, ATD-01, ATD-10, EVO-16 | — |
| STU-04 | Editor audiovisual em linha do tempo que sincroniza animações, VFX, SFX e eventos **confirmados pelo Core**. A apresentação não decide resultado. | `COMPLEMENTO` | DEC-009 subdivisão 9 (linha do tempo de animações, efeitos e acontecimentos), SND-05, ATD-10 | SFX na linha do tempo e a sincronia com eventos confirmados como função do editor (o som sincronizado a resultados autoritativos já consta de SND-05) |
| STU-05 | Evolução visual das habilidades pela maestria e variantes personalizáveis, sem vantagem competitiva. | `REAFIRMAÇÃO` | DEC-009 subdivisão 2, GD43, ATD-12, ATD-13 | — |
| STU-06 | Priorização adaptativa de efeitos, **`EXPERIMENTAL`**. A apresentação completa permanece como referência para a avaliação humana. | `COMPLEMENTO` | ATD-03, DEC-009 subdivisão 8, SND-11, EVO-13 | A apresentação completa como referência de comparação |
| STU-07 | Interações ambientais visuais, físicas e persistentes, respeitando proteções e as qualidades gráficas. | `COMPLEMENTO` | ATD-04, ATD-05, ATD-14, DEC-009 subdivisões 7 e 8 | Respeito a proteções como condição explícita das interações persistentes (a persistência do mundo modificado já é pressuposta em DEC-009 subdivisão 8) |
| STU-08 | Áudio espacial, ambiental e configurável. | `REAFIRMAÇÃO` | SND-04, SND-07–08, SND-10, GD84 | — |
| STU-09 | Laboratório de habilidades do Studio integrado ao SimLab, com as regras do Core. | `COMPLEMENTO` | DEC-009 subdivisão 9, DEC-024, ATD-10, ATD-17 | Um laboratório de habilidades do Studio integrado ao SimLab (a validação de habilidades pelo Simulation Lab já consta de DEC-009) |
| STU-10 | Biblioteca de componentes parametrizáveis, licenciados e versionados. | `REAFIRMAÇÃO` | ART-12, SND-12, ANI-12, ATD-01, ATD-06 | — |
| STU-11 | Catálogo de habilidades multidimensional e expansível, que preserva descobertas e segredos. | `COMPLEMENTO` | DEC-009 subdivisão 3, GD52, ATD-16 | Classificação em várias dimensões, expansível (a proteção contra spoilers já consta de GD52 e ATD-16) |
| STU-12 | Balanceamento assistido por IA, sem alteração oficial automática: toda mudança oficial depende de aprovação humana. Parâmetros seguem `EXPERIMENTAL`. | `REAFIRMAÇÃO` | DEC-009 subdivisão 9, DEC-029, DEC-030, EVO-12 | — |
| STU-13 | Pipeline de publicação versionado, integrado ao Git e à CI. | `COMPLEMENTO` | DEC-030, DEC-024, DEC-009 subdivisão 9, ATD-06, GD91, GD92 | Integração explícita da publicação de conteúdo com Git e CI |
| STU-14 | Orquestração de várias IAs considerando qualidade, custo, disponibilidade e privacidade. | `COMPLEMENTO` | DEC-028, DEC-029 | Privacidade como critério de escolha |
| STU-15 | Os seis vídeos recentes como referências conceituais de técnicas audiovisuais, sem reprodução de assets. | `COMPLEMENTO` | `SRC-122`, `SRC-125`, [biblioteca](../governance/references/ART-TECH-VIDEO-REFERENCE-LIBRARY.md) | Seis referências enviadas em 29/12/2026, REF-VID-23–28 (`SRC-161`); antes, classificado como reafirmação sobre REF-VID-17–22, que seguem preservadas e sem associação |

## Editores previstos (STU-02)

Nomes conceituais, de implementação progressiva. Nenhum existe como software.

| Editor | Registro anterior |
| --- | --- |
| Habilidades | Skill Studio e Skill Editor (DEC-009) |
| Criaturas | Creature Studio (DEC-013); Creature Editor (DEC-024, `SRC-015`) |
| NPCs | NPC Studio (REQ-LOTE007-NPC-INTELLIGENCE) |
| Missões | Quest & Event Studio (DEC-014) |
| Diálogos | Quest & Event Studio (DEC-014), que já inclui diálogos |
| Mapas | World Studio (DEC-012) |
| Itens | Equipment Studio (DEC-008); Item Editor (DEC-024, `SRC-015`) |
| Fabricação | Profession Studio (DEC-016); Crafting Studio (REQ-LOTE008-ITEM-CRAFTING) |
| Interfaces | UI Studio (DEC-023) |

## Condições já registradas que continuam valendo

- A autoridade é do Game Core; apresentação, editor e laboratório não decidem dano, estado, coleta ou navegação (DEC-009 subdivisão 9, ATD-14).
- Regras efetivas iguais em todos os perfis gráficos e visibilidade de perigos preservada (DEC-009 subdivisão 8); indicadores essenciais de combate não são omitidos (ATD-03). Isso limita STU-06 e STU-07.
- Física decorativa separada da autoritativa (ATD-04).
- Aprovação humana antes da publicação (DEC-009 subdivisão 9, DEC-029).
- Ferramentas, assets e modelos externos dependem de licença, avaliação (GOV-005) e autorização próprias (ATD-01, ART-12).
- Frequências, metas, fórmulas e pesos já classificados como `EXPERIMENTAL` continuam assim, incluindo os de DEC-009 subdivisão 8, a fórmula `S` de DEC-029 e os parâmetros de EVO-12.

## Pontos de atenção

PA-STU-01 a PA-STU-04 foram sugeridos como `PROPOSED` em `SRC-160`; as leituras abaixo estão `APPROVED_CONCEPTUALLY` desde `SRC-161`. PA-STU-05 continua `PENDING`.

| ID | Ponto | Leitura | Estado |
| --- | --- | --- | --- |
| PA-STU-01 | DEC-029 fixa a prioridade Claude → ChatGPT → Gemini → gratuitas entre executores elegíveis; STU-14 pede escolha por qualidade, custo, disponibilidade e privacidade. | Os quatro critérios definem a elegibilidade e a prioridade vale entre os elegíveis. A DEC-029 é preservada, sem revisão. | `APPROVED_CONCEPTUALLY` |
| PA-STU-02 | STU-07 pede persistência; ATD-05 registra destruição com efeitos temporários e alterações específicas, e ATD-04 separa a física decorativa. | Só o que o Core registra persiste; efeitos decorativos continuam temporários. A autoridade do Core é preservada. | `APPROVED_CONCEPTUALLY` |
| PA-STU-03 | STU-09 integra o laboratório ao SimLab; o campo de treino do jogador (GD50, ATD-17) mantém o reaproveitamento do SimLab `PENDING`. | STU-09 vale só para o laboratório do Studio. A integração ao treino do jogador fica fora deste escopo, sem proibição definitiva. | `APPROVED_CONCEPTUALLY` |
| PA-STU-04 | A priorização de STU-06 pode ocultar informação em combate. | Os limites de ATD-03 e DEC-009 subdivisão 8 prevalecem sobre a priorização. STU-06 segue `EXPERIMENTAL`. | `APPROVED_CONCEPTUALLY` |
| PA-STU-05 | STU-13 não diz se cobre conteúdo da comunidade; `PA-GD23` (mods isolados contra conteúdo aceito no cliente oficial) segue aberto. | Nenhuma leitura aprovada. | `PENDING` |

## Lacunas documentais

| ID | Falta |
| --- | --- |
| LAC-STU-01 | As discussões paralelas originais, com datas e redação. |
| LAC-STU-02 | Os seis vídeos foram identificados por nome de arquivo (REF-VID-23–28, `SRC-161`). Faltam autoria, origem, licença e a técnica de cada um; os arquivos não estão no repositório e não foram vistos; a relação com REF-VID-17–22 é `UNVERIFIED`. |
| LAC-STU-03 | Contratos, formatos, ordem de entrega e quais editores entram no primeiro Studio; a lista dos 32 módulos de DEC-024 nunca foi recuperada. |
| LAC-STU-04 | Formato da linha do tempo e contrato dos eventos confirmados pelo Core (STU-04). |
| LAC-STU-05 | Critérios, métricas, limiares e protocolo de avaliação humana da priorização (STU-06). |
| LAC-STU-06 | O que são as "proteções" ambientais, o que persiste, por quanto tempo e com que orçamento (STU-07). |
| LAC-STU-07 | Interface entre laboratório e SimLab (STU-09). |
| LAC-STU-08 | Modelo de licença e esquema de versão da biblioteca (STU-10). |
| LAC-STU-09 | Quais são as dimensões do catálogo e as regras de descoberta e segredo (STU-11). |
| LAC-STU-10 | Quais IAs, dados e fluxo de aprovação no balanceamento (STU-12). |
| LAC-STU-11 | Repositório de conteúdo, o que a CI executa, assinatura e reversão (STU-13). |
| LAC-STU-12 | Classificação de privacidade dos dados, orçamento e peso de cada critério (STU-14). |
| LAC-STU-13 | Registros CHR, VFX, WLD, ENV e ARC, que continuam sem consolidação (ver ATD). |

## Pendências para aprovação do proprietário

As confirmações sobre PA-STU-01 a PA-STU-04 e a identificação dos vídeos foram resolvidas por `SRC-161`. Continuam abertos:

1. PA-STU-05: decidir se o pipeline alcança conteúdo da comunidade e mods (`PA-GD23`).
2. LAC-STU-02: se for útil, confirmar se algum dos seis vídeos repete REF-VID-17–22 e informar origem e licença.
3. LAC-STU-06 e LAC-STU-09: definir as proteções ambientais e as dimensões do catálogo, quando oportuno.
4. Qualquer implementação, POC, ferramenta ou lote do Studio exige autorização própria, precedida da GOV-005.
