# Rastreabilidade — expansões, longevidade e eventos dinâmicos

**Fonte:** `SRC-179`, 30/12/2026. [Direções](../decisions/EXPANSIONS-AND-DYNAMIC-EVENTS-DIRECTIONS.md).

## Do pedido aos registros

| Tema recebido | ID | Relação | Registros anteriores | Pontos e lacunas |
| --- | --- | --- | --- | --- |
| F1-1 Equipamentos antigos | EXL-01 | Reafirmação | DEC-008, GD17, GD36, GD75, GD96, PCR-07, WLI-06, HOU-06, CCX-01 | PA-EXL-01, LAC-EXL-02 |
| F1-2 Regiões antigas | EXL-02 | Reafirmação | DEC-006, GD31, GD62, GD75, DCH-04 | — |
| F1-3 Evolução histórica | EXL-03 | Complemento | DEC-022, GD34, WLI-03, WLI-05, WLI-08 | LAC-EXL-04 |
| F1-4 Liberdade de exploração | EXL-04 | Complemento | DEC-022, GD31, GD51, GD62, DEC-019 | LAC-EXL-03 |
| F1-5 Expansões orgânicas | EXL-05 | Complemento | DEC-012, DEC-022, GD96, EVO-11, WLI-03 | — |
| F1-6 Projetos do mundo | EXL-06 | Complemento | PCR-11, GLD-03, GLD-05, WLI-03, GD33, DCH-09 | LAC-EXL-05 |
| F1-7 Tecnologia regional | EXL-07 | Complemento | DEC-022, REQ-LOTE007-NPC-INTELLIGENCE, WLI-09 | — |
| F1-8 Coexistência de civilizações | EXL-08 | Complemento | DEC-022, WLI-09 | — |
| F1-9 Retorno de jogadores | EXL-09 | Complemento | GD63, GD30–GD54, WLI-08, `SRC-072` | LAC-EXL-06 |
| F1-10 Reconhecimento histórico | EXL-10 | Complemento | GD13, GD55, GD56, IDN-01, REQ-LOTE006-CUSTOM-TITLES, REQ-MONETIZATION | PA-EXL-02, LAC-EXL-07 |
| F2-1 Origem dos acontecimentos | EVD-01 | Reafirmação | DEC-009, DEC-014, DEC-022, GD19, GD55 | — |
| F2-2 Escala e propagação | EVD-02 | Complemento | GD55, WLI-02, WLI-04, WLI-08 | LAC-EVD-01 |
| F2-3 Descoberta e comunicação | EVD-03 | Complemento | DEC-022, WLI-08, REQ-LOTE007-NPC-INTELLIGENCE, REQ-LOTE007-WORLD-MAP | PA-EVD-01, LAC-EVD-01 |
| F2-4 Conhecimento individual | EVD-04 | Complemento | DEC-022, GD52, PCR-01, REQ-LOTE007-NPC-INTELLIGENCE | LAC-EVD-01 |
| F2-5 Rumores (`EXPERIMENTAL` na avaliação) | EVD-05 | Complemento | DEC-022, GD52, GLD-10, WLI-08 | LAC-EVD-02 |
| F2-6 Ciclo de vida | EVD-06 | Complemento | DEC-014, GD34, WLI-02, WLI-03 | LAC-EVD-03 |
| F2-7 Temporalidade | EVD-07 | Complemento | GD32, GD55, WLI-02, CCX-02, HOU-07 | PA-EVD-02, LAC-EVD-03 |
| F2-8 Missões contextuais | EVD-08 | Complemento | DEC-014, GD19, GLD-04 | LAC-EVD-04 |
| F2-9 Respostas das comunidades | EVD-09 | Reafirmação | DEC-022, GD33, WLI-03, REQ-LOTE007-NPC-INTELLIGENCE | LAC-EVD-05 |
| F2-10 Memória seletiva | EVD-10 | Complemento | ATD-05, GD34, GD80, WLI-07, WLI-08, REQ-LOTE007-NPC-INTELLIGENCE | LAC-EVD-06 |

## Dos registros aos itens

| Registro anterior | Itens | Efeito sobre o registro |
| --- | --- | --- |
| DEC-006, DEC-008, DEC-012, DEC-019 | EXL-01, 02, 04, 05 | Nenhum; texto e estado inalterados |
| DEC-009, DEC-014 | EVD-01, 06, 08 | Nenhum |
| DEC-022 | EXL-03–05, 07, 08; EVD-01, 03–05, 09 | Nenhum; eras seguem narrativas; restrição aos bots inalterada |
| GD13–GD75 (citados) | EXL-01–04, 06, 09, 10; EVD-01, 02, 04–10 | Nenhum; GD31, GD32 e GD33 conservam suas pendências |
| GD80, GD96 | EXL-01, 05; EVD-10 | Nenhum; retenção e critérios de expansão seguem `PENDING` |
| WLI-01–10 (citados) | EXL-01, 03, 05–09; EVD-02–07, 09, 10 | Nenhum; WLI-02 ver PA-EVD-02; WLI-06 ver PA-EXL-01 |
| CMP-03, CMP-07 | condições gerais | Nenhum |
| GLD-03–05, GLD-10 | EXL-06; EVD-05, 08 | Nenhum |
| HOU-03, 06, 07, 10 | EXL-01; EVD-07; condições gerais | Nenhum |
| CCX-01, CCX-02 | EXL-01; EVD-07 | Nenhum; recuperação offline segue em avaliação |
| DCH-04, DCH-09 | EXL-02, 06 | Nenhum |
| STU-01–15 | condições gerais | Sem sobreposição direta; vale a autoridade do Core. STU-04 usa "eventos confirmados pelo Core" para apresentação, outro sentido de "evento" |
| IDN-01, PCR-01, PCR-07, PCR-11 | EXL-01, 06, 10; EVD-04 | Nenhum; reserva de PCR-11 preservada |
| ATD-05, ATD-14, EVO-11 | EXL-05; EVD-10; condições gerais | Nenhum |
| REQ-LOTE006, REQ-LOTE007, REQ-MONETIZATION (citados) | EXL-07, 10; EVD-03, 04, 09, 10 | Nenhum; ver PA-EVD-01 |

## Resoluções posteriores (`SRC-181`, 30/12/2026)

| Ponto | Itens | Estado | Preservado | Segue aberto |
| --- | --- | --- | --- | --- |
| PA-EVD-01 | EVD-03 | `APPROVED_CONCEPTUALLY` | REQ-LOTE007-WORLD-MAP #7 e DEC-022 | LAC-EVD-07 |
| PA-EVD-02 | EVD-07 | `APPROVED_CONCEPTUALLY` | WLI-02 e GD32; tempo do jogo como padrão | Nenhum tipo de acontecimento com tempo real aprovado |
| PA-EXL-01 | EXL-01 | `APPROVED_CONCEPTUALLY` | WLI-06 e HOU-06 | — |
| PA-EXL-02 | EXL-10 | `APPROVED_CONCEPTUALLY` | Progressão essencial equivalente; `PA-GD13` | Reedições `PENDING` |

Os pontos e estados `PENDING` citados na tabela "Do pedido aos registros" são o retrato de `SRC-179`.

## Proveniência e limites

- As séries `EXL` e `EVD` são novas. Não se criou `DEC-033+`, como nas consolidações anteriores.
- Os textos das diretrizes vêm da mensagem do proprietário (`SRC-179`). A classificação, a sobreposição, os pontos de atenção e as lacunas são desta consolidação.
- A revisão cruzada leu as direções WLI, CMP, GLD, HOU, CCX, STU, DCH, IDN, PCR, ATD e EVO, as decisões GD e DEC citadas e os requisitos citados. Combate avançado, arte, som e animação não se sobrepõem aos temas e não foram relidos por inteiro.
- Nenhuma fórmula, número, algoritmo, ferramenta ou asset foi introduzido. Nenhuma pesquisa de ferramentas foi feita; a GOV-005 é `PENDING` para quando houver proposta de implementação.
