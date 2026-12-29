# Rastreabilidade — direções conceituais do REA Studio

**Fonte:** `SRC-160`, 29/12/2026, síntese e não transcrição literal. [Direções](../decisions/REA-STUDIO-DIRECTIONS.md).

## Do pedido aos registros

| Item do pedido | ID | Registros anteriores | Relação | Pontos e lacunas |
| --- | --- | --- | --- | --- |
| Arquitetura modular, reaproveitamento e GOV-005 | STU-01 | DEC-024, GOV-005, GD92, GD93 | Reafirmação | — |
| Editores | STU-02 | DEC-008, DEC-009, DEC-012, DEC-013, DEC-014, DEC-016, DEC-023, DEC-024, REQ-LOTE007-NPC-INTELLIGENCE, REQ-LOTE008-ITEM-CRAFTING | Reafirmação | LAC-STU-03 |
| Produção audiovisual híbrida | STU-03 | ART-11, SND-09, ANI-10–12, ATD-01, ATD-10, EVO-16 | Reafirmação | LAC-STU-13 |
| Editor em linha do tempo | STU-04 | DEC-009, SND-05, ATD-10 | Complemento | LAC-STU-04 |
| Maestria e variantes | STU-05 | DEC-009, GD43, ATD-12, ATD-13 | Reafirmação | — |
| Priorização adaptativa (`EXPERIMENTAL`) | STU-06 | ATD-03, DEC-009, SND-11, EVO-13 | Complemento | PA-STU-04, LAC-STU-05 |
| Interações ambientais | STU-07 | ATD-04, ATD-05, ATD-14, DEC-009 | Complemento | PA-STU-02, LAC-STU-06 |
| Áudio espacial e ambiental | STU-08 | SND-04, SND-07–08, SND-10, GD84 | Reafirmação | — |
| Laboratório e SimLab | STU-09 | DEC-009, DEC-024, ATD-10, ATD-17 | Complemento | PA-STU-03, LAC-STU-07 |
| Biblioteca de componentes | STU-10 | ART-12, SND-12, ANI-12, ATD-01, ATD-06 | Reafirmação | LAC-STU-08 |
| Catálogo de habilidades | STU-11 | DEC-009, GD52, ATD-16 | Complemento | LAC-STU-09 |
| Balanceamento assistido por IA | STU-12 | DEC-009, DEC-029, DEC-030, EVO-12 | Reafirmação | LAC-STU-10 |
| Pipeline de publicação | STU-13 | DEC-030, DEC-024, DEC-009, ATD-06, GD91, GD92 | Complemento | PA-STU-05, LAC-STU-11 |
| Orquestração de IAs | STU-14 | DEC-028, DEC-029 | Complemento | PA-STU-01, LAC-STU-12 |
| Seis vídeos | STU-15 | `SRC-122`, `SRC-125`; novas REF-VID-23–28 (`SRC-161`) | Complemento | LAC-STU-02 |

## Dos registros aos itens

| Registro anterior | Itens STU | Efeito sobre o registro |
| --- | --- | --- |
| DEC-009 | 02, 04, 05, 06, 07, 09, 11, 12, 13 | Nenhum; texto e estado inalterados |
| DEC-024 | 01, 02, 09, 13 | Nenhum |
| DEC-028 / DEC-029 | 12, 14 | Nenhum; ver PA-STU-01 |
| DEC-030 | 12, 13 | Nenhum |
| DEC-008, 012, 013, 014, 016, 023 | 02 | Nenhum |
| GOV-005 | 01 | Nenhum; vale para cada editor futuro |
| ATD-01–17 (citados) | 03–07, 09–11, 13 | Nenhum; ATD-17 conserva o `PENDING` do treino do jogador |
| ART-11/12, SND-04–12, ANI-10–12 | 03, 04, 06, 08, 10 | Nenhum |
| GD43, GD52, GD84, GD91–93 | 01, 05, 08, 11, 13 | Nenhum |
| EVO-12, EVO-13, EVO-16 | 03, 06, 12 | Nenhum |

## Aprovações posteriores (`SRC-161`, 29/12/2026)

| Ponto | Itens | Estado | Preservado |
| --- | --- | --- | --- |
| PA-STU-01 | STU-14 | `APPROVED_CONCEPTUALLY` | DEC-029 sem revisão |
| PA-STU-02 | STU-07 | `APPROVED_CONCEPTUALLY` | Autoridade do Core; ATD-04/05 |
| PA-STU-03 | STU-09 | `APPROVED_CONCEPTUALLY` | GD50 e ATD-17 seguem `PENDING` para o treino do jogador |
| PA-STU-04 | STU-06 | `APPROVED_CONCEPTUALLY` | `EXPERIMENTAL`; ATD-03 e DEC-009 subdivisão 8 |
| PA-STU-05 | STU-13 | `PENDING` | `PA-GD23` aberto |

STU-15 passou de reafirmação a complemento com a correção dos vídeos. REF-VID-17–22 não foram alteradas nem associadas às novas.

## Proveniência e limites

- A série `STU` é nova. Não se criou `DEC-033+`, como nas consolidações anteriores.
- As discussões paralelas originais não estão no repositório (`LAC-STU-01`); a classificação de cada item compara o pedido consolidado com os registros existentes.
- Nenhuma fórmula, número, ferramenta ou asset foi introduzido.
- Nenhuma pesquisa de ferramentas foi feita nesta consolidação; a avaliação da GOV-005 é `PENDING` para quando houver proposta de implementação.
- Os vídeos não estão no repositório e não foram vistos para este registro.
