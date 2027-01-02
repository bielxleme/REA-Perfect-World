# Rastreabilidade — VIS-01–VIS-08, referências e encerramento do LOTE062-B

**Fonte:** `SRC-217`, 02/01/2027. [Diretrizes](../decisions/VISUAL-QUALITY-DIRECTIONS.md). Estado das diretrizes: `APPROVED_CONCEPTUALLY / NOT_AUTHORIZED_TO_IMPLEMENT`; proposta de lotes e de CI: `PROPOSED`.

## Do pedido aos registros

| Item do pedido | Onde ficou | Relação | Pontos e lacunas |
| --- | --- | --- | --- |
| Encerramento do LOTE062-B | [Validação](LOT-062-B-VALIDATION.md#publicação-e-referência-da-ci-src-217-02012027), [decisões](../decisions/LOT-062-B-DECISIONS.md), `PROJECT_STATUS.md`, `CHANGELOG.md` | Registro de fato | Ressalvas e pendências preservadas |
| Identidade artística original | VIS-01 | Reafirmação | — |
| Qualidade gráfica híbrida | VIS-02 | Complemento | PA-VIS-01, LAC-VIS-04 |
| Câmera híbrida | VIS-03 | Complemento | PA-VIS-02, LAC-VIS-05 |
| Aparência sem vínculo com nível ou poder | VIS-04 | Reafirmação | PA-VIS-03 |
| Interfaces originais e GOV-006 especializada | VIS-05, [GOV-006](../governance/GOV-006.md#complemento-src-217-02012027) | Complemento | LAC-VIS-03 |
| Estratégia híbrida do Studio | VIS-06 | Reafirmação, sem decisão nova | — |
| Área piloto no Vale | VIS-07 | Nova | PA-VIS-04, LAC-VIS-04 |
| Equilíbrio das entregas e evidência visual | VIS-08 | Nova | PA-VIS-06 |
| Seis vídeos | [REF-VID-47–52](../governance/references/ART-TECH-VIDEO-REFERENCE-LIBRARY.md#seis-vídeos-de-qualidade-audiovisual-src-217-02012027) | Referências novas | LAC-VIS-01, LAC-VIS-02 |
| Grand Chase | [Referência conceitual](../decisions/VISUAL-QUALITY-DIRECTIONS.md#referência-conceitual-grand-chase) | Referência nova | PA-VIS-05, LAC-VIS-06 |
| Exclusão de conteúdo | [Restrição](../decisions/VISUAL-QUALITY-DIRECTIONS.md#restrição-de-conteúdo-preservada) | Complemento | — |
| Próximos lotes e CI seletiva | [Proposta](../governance/roadmap/NEXT-LOTS-AND-SELECTIVE-CI-PROPOSAL.md) | `PROPOSED` | Gates e critérios aprovados inalterados |

## Dos registros existentes às diretrizes (sobreposições)

| Família | Registros cruzados | Diretrizes |
| --- | --- | --- |
| Decisões | DEC-002, DEC-003, DEC-004, DEC-009, DEC-021, DEC-022, DEC-023, DEC-032 | VIS-01, 02, 05, 06, 07; restrição de conteúdo |
| Arte, som e animação | ART-01, ART-10–12, SND-09, ANI-08, ANI-10–12 | VIS-01, 02, 04, 06 |
| Arte e tecnologia recentes | ATD-01, 02, 03, 07, 10, 12, 13 | VIS-02, 03, 04, 06, 07 |
| REA Studio | STU-01, STU-03, STU-05, STU-10 | VIS-04, 06 |
| Referências audiovisuais | RV-05, RV-11 | VIS-02, 04 |
| GD | GD10, GD51, GD85, GD87, GD89, GD97 | VIS-01, 02, 03, 04, 05, 08 |
| EVO | EVO-02, EVO-13, EVO-14, EVO-16, EVO-17 | VIS-01, 02, 03, 05, 06, 07 |
| Demonstração e UI/UX (`SRC-107`) | B01, B02, B10, U01, U05 | VIS-01, 05, 07, 08 |
| Requisitos | REQ-LOTE008-CHARACTER-CREATION, REQ-MONETIZATION | VIS-04 |
| Governança | GOV-003, GOV-005, GOV-006 | VIS-05, 06, 08 |

## Cobertura

Os oito identificadores provisórios têm classificação: três reafirmações (VIS-01, 04, 06), três complementos (VIS-02, 03, 05) e duas diretrizes novas (VIS-07, 08). A restrição de conteúdo é complemento; os seis vídeos e Grand Chase são referências novas. A conferência de duplicação dos vídeos foi por **nome de arquivo e identificador**: 47–52 estavam livres e nenhum dos seis nomes aparece na biblioteca; a duplicação de conteúdo é `UNVERIFIED`, porque os arquivos não estão no repositório.

## Respostas posteriores (`SRC-218`, 02/01/2027)

| Item | Onde ficou | Estado |
| --- | --- | --- |
| PA-VIS-01–06 | [Esclarecimentos](../decisions/VISUAL-QUALITY-DIRECTIONS.md#esclarecimentos-aprovados-pa-vis-0106-src-218-02012027) | `APPROVED_CONCEPTUALLY / NOT_AUTHORIZED_TO_IMPLEMENT`; nenhuma decisão nova |
| Avaliador de UI/UX | [GOV-006](../governance/GOV-006.md#complemento-src-218-02012027) | LAC-VIS-03 respondida quanto a quem |
| Sequência dos lotes | [Seção 7](../governance/roadmap/NEXT-LOTS-AND-SELECTIVE-CI-PROPOSAL.md#7-aprovação-da-sequência-e-ensaio-da-ci-seletiva-src-218) | `APPROVED`, condicionada a gates; nenhum lote autorizado |
| Ensaio da CI seletiva | mesma seção | Executado em estado isolado; uso como aceite não autorizado |
| "Opção D aprovada" | — | Citada sem definição neste repositório; nada foi derivado dela |

No quadro acima, `PROPOSED` para a sequência é histórico.

**"Opção D" definida (`SRC-219`, 02/01/2027):** é a aprovação da sequência (P-0 reduzido, LOTE063 e P-1 a P-5), dos esclarecimentos PA-VIS-01–06 e do ensaio controlado da CI seletiva como verificação intermediária. **Não autoriza implementação.** A linha "citada sem definição" é histórica.

## O que não mudou

Nenhum estado anterior foi alterado. Gates, Frentes A/B, GD95, GD97, critérios de aceite da CI e a ordem de lotes permanecem. O LOTE063 continua sendo o sistema inicial de coleta, sem autorização de implementação. Nada em `game/` ou `toolkit/` foi alterado.
