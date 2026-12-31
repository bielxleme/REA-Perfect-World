# Rastreabilidade — referências audiovisuais RV-01–RV-12

**Fonte:** `SRC-202`, 31/12/2026. [Direções](../decisions/AUDIOVISUAL-REFERENCE-DIRECTIONS.md). Estado de todos: `APPROVED_CONCEPTUALLY / NOT_AUTHORIZED_TO_IMPLEMENT`.

## Do pedido aos registros

| Item do pedido | ID | Relação | Pontos e lacunas |
| --- | --- | --- | --- |
| Carregamento por posição, direção e velocidade | RV-01 | Complemento | LAC-RV-01 |
| Transições naturais sem corredores artificiais | RV-02 | Complemento | LAC-RV-01 |
| Simulação separada da representação | RV-03 | Reafirmação | PA-RV-02 |
| Habilidades em quatro fases | RV-04 | Complemento | LAC-RV-04 |
| Evolução visual das habilidades | RV-05 | Reafirmação | — |
| Representação dos estados | RV-06 | Complemento | — |
| Efeitos ambientais temporários | RV-07 | Reafirmação | — |
| Editor de efeitos sonoros | RV-08 | Complemento | LAC-RV-02 |
| Validação automatizada de som | RV-09 | Complemento | LAC-RV-03 |
| Assistente de criação de efeitos | RV-10 | Complemento | PA-RV-01 |
| Qualidade adaptável | RV-11 | Reafirmação | LAC-RV-03 |
| Composição, flashes e tremor | RV-12 | Complemento | PA-RV-03, LAC-RV-03 |

Cobertura: os 12 itens do pedido têm um ID; 4 são reafirmações, 8 são complementos e nenhum é inteiramente inédito.

## Dos registros existentes aos RV

| Família | Registros cruzados | RV |
| --- | --- | --- |
| REA Studio | STU-03, STU-04, STU-05, STU-06, STU-07, STU-09, STU-10, STU-12 | RV-04, 05, 07, 08, 10, 12 |
| Arte | ART-03, ART-04, ART-08, ART-09, ART-10, ART-12 | RV-01, 02, 07, 08, 11 |
| Som | SND-05, SND-09, SND-11, SND-12 | RV-04, 08, 09, 12 |
| Animação | ANI-03, ANI-04 | RV-04 |
| Arte e tecnologia recentes | ATD-01, 03, 04, 05, 06, 07, 10, 11, 12, 14 | RV-03 a RV-12 |
| Mundo vivo | WLI-04 | RV-03 |
| Combate avançado | ACB-02, ACB-06 | RV-04, 12 |
| Expansões | EXL-04 | RV-02 |
| GD | GD32, GD48, GD51, GD60, GD85, GD88, GD89, GD91, GD92 | RV-01, 02, 03, 06, 09, 10, 11, 12 |
| EVO | EVO-10, EVO-13, EVO-15 | RV-08, 09, 11 |
| Decisões | DEC-009, DEC-012, DEC-020, DEC-024, DEC-029 | RV-01 a RV-05, 07, 10, 11, 12 |
| Requisito | REQ-LOTE007-NPC-INTELLIGENCE | RV-03 |

GD32, DEC-024 e DEC-029 aparecem como condição ou dependência, não como origem do item.

## Dos vídeos aos RV (`SRC-204`)

Derivado da [biblioteca](../governance/references/ART-TECH-VIDEO-REFERENCE-LIBRARY.md), que traz arquivo, conteúdo observado e proveniência (amostragem visual feita pelo ChatGPT, sem validação acústica, técnica ou de desempenho).

| ID | REF-VID |
| --- | --- |
| RV-01 | 39 |
| RV-02 | 39 |
| RV-03 | 39 |
| RV-04 | 29, 32, 33, 34, 35, 36, 37, 41 |
| RV-05 | 41, 43 |
| RV-06 | 30 |
| RV-07 | 43 |
| RV-08 | 31, 32, 34, 38, 40, 45 |
| RV-09 | 38, 40, 45 |
| RV-10 | 29, 35, 38, 40, 42, 44, 45, 46 |
| RV-11 | 30, 46 |
| RV-12 | 33, 36, 37, 41, 43, 46 |

PA-RV-01 a PA-RV-03 foram aprovados em `SRC-204`.

## O que não mudou

Nenhum estado anterior foi alterado. STU-06 e os parâmetros já classificados como `EXPERIMENTAL` continuam assim; UX-17 a UX-20 seguem `PROPOSED`, TEC62-01 `PENDING` e OBS-01–05 `APPROVED_CONCEPTUALLY`, todos sem autorização de implementação.
