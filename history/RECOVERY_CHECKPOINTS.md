# Checkpoints de recuperação

Este registro permite retomar a auditoria sem converter cobertura parcial em consolidação integral.

## CP-LOTE-005-2026-12-07

| Campo | Registro |
|---|---|
| Estado | PARTIAL — consolidação documental e auditoria de fontes locais concluídas; fontes originais pendentes continuam ausentes |
| Escopo | DEC-031, DEC-032, PROTO-01/01C/02/03, recomendação técnica DEC-025, convenção FML-001, índices e manifestos |
| Fonte usada | SRC-010 (instrução explícita do responsável e relatórios locais sanitizados), SRC-009 e corpus oficial existente |
| Evidência recuperada | Aprovação explícita de DEC-032 e subdivisões; resultados documentais dos quatro protótipos; ROUND_HALF_UP empregado nos ensaios cruzados |
| Registro principal | [Catálogo de validação](../governance/labs/PROTOTYPE_VALIDATION_CATALOG.md) e [DEC-032](../decisions/DEC-032.md) |
| Validações | validação documental, testes matemáticos e verificação de integridade pendentes de execução final deste lote |
| Limites | Texto original de DEC-031 e conteúdo completo das subdivisões de DEC-032 ainda indisponíveis; nenhum código/artefato bruto de protótipo foi distribuído |
| Próxima retomada | Publicar somente após revisão/aprovação; implementação de 0.0.1 continua fora do escopo |

Não declare consolidação integral: a aprovação explícita não substitui a recuperação dos textos, anexos, referências visuais licenciadas e artefatos originais ausentes.

## CP-LOT-01-2026-12-03

| Campo | Registro |
|---|---|
| Estado | PARTIAL — salvo após recuperação primária e validação local; a exportação complementar continua necessária |
| Escopo | Mensagens iniciais, cartão do documento mestre e DEC-001 a DEC-005 |
| Fonte usada | SRC-005, conversa original em sessão autenticada; SRC-001 como preservação anterior |
| Evidência recuperada | Escolhas C/D/B/C/D e respostas de aprovação de DEC-001 a DEC-005; cinco componentes interativos ou seus estados visíveis; metadados do documento mestre histórico |
| Registro principal | [LOT-01](recovery_batches/LOT-01.md) |
| Validações | índice reconstruído; 11 asserções de fórmulas; 193 verificações documentais; sintaxe do laboratório independente aprovada |
| Arquivo portátil | `exports/REA-Perfect-World-Documentation-v0.1.4-lot01.zip` |
| Integridade do arquivo portátil | SHA-256 em `exports/REA-Perfect-World-Documentation-v0.1.4-lot01.zip.sha256` |
| Limites | Sem transcrição bruta, anexos, código-fonte de simuladores, metadados/licenças visuais ou download verificável do documento histórico |
| Próxima retomada | LOT-02 — iniciar em DEC-006 e recuperar DEC-006 a DEC-010 antes de avançar |

Não marque este checkpoint como consolidação integral. A exportação sanitizada continua necessária para fechar as lacunas cronológicas e de artefatos.

## CP-LOT-02-2026-12-03

| Campo | Registro |
|---|---|
| Estado | PARTIAL — salvo após recuperação primária incremental; exportação sanitizada continua necessária |
| Escopo | DEC-006 a DEC-010, fórmulas e estados visíveis de progressão, equipamento, habilidades e recursos |
| Fonte usada | SRC-005 como fonte primária; SRC-001 como preservação textual; SRC-004 apenas como conversa relacionada de instruções |
| Evidência recuperada | Escolhas/respostas D/D/D/D para DEC-006–DEC-009; escolha A de DEC-010; vinte fórmulas adicionais; sete componentes/estados visíveis |
| Registro principal | [LOT-02](recovery_batches/LOT-02.md) |
| Validações | índice reconstruído; 19 asserções de fórmulas; 243 verificações documentais; sintaxe dos três laboratórios do Lote 2 aprovada |
| Arquivo portátil | `exports/REA-Perfect-World-Documentation-v0.1.5-lot02.zip` |
| Integridade do arquivo portátil | SHA-256 em `exports/REA-Perfect-World-Documentation-v0.1.5-lot02.zip.sha256` |
| Limites no momento do checkpoint | Resposta formal de DEC-010, transcrição bruta, anexos, código de componentes, dados completos de gráfico/XP e metadados/licenças visuais continuavam ausentes |
| Próxima retomada | LOT-03 — iniciar em DEC-011 e recuperar DEC-011 a DEC-015 |

Não marque este checkpoint como consolidação integral. A seleção observada de DEC-010 não substituía sua resposta formal então `PENDING_EXPORT`; essa resposta foi recuperada posteriormente e anexada no Lote 3, sem reescrever este registro histórico.

## CP-LOT-03-2026-12-03

| Campo | Registro |
|---|---|
| Estado | PARTIAL — salvo após recuperação primária incremental; a exportação sanitizada continua necessária |
| Escopo | Correção da aprovação formal da DEC-010; DEC-011 a DEC-015, fórmulas e estados visíveis de agentes, mundo, criaturas, missões e economia |
| Fonte usada | SRC-005 como fonte primária; SRC-001 como preservação textual; SRC-004 apenas como conversa relacionada de instruções |
| Evidência recuperada | Resposta formal de DEC-010; escolhas e respostas D/D/D/D/D para DEC-011–DEC-015; 33 fórmulas anexadas; 21 componentes/estados visíveis |
| Registro principal | [LOT-03](recovery_batches/LOT-03.md) |
| Validações | índice reconstruído; testes aritméticos; validação documental; sintaxe dos quatro modelos do Lote 3 aprovada |
| Arquivo portátil | `exports/REA-Perfect-World-Documentation-v0.1.6-lot03.zip` |
| Integridade do arquivo portátil | SHA-256 em `exports/REA-Perfect-World-Documentation-v0.1.6-lot03.zip.sha256` |
| Limites | Sem transcrição bruta, anexos, código-fonte de componentes, dados-fonte de gráficos, benchmarks ou metadados/licenças visuais |
| Próxima retomada | LOT-04 — iniciar em DEC-016 e recuperar DEC-016 a DEC-020 antes de avançar |

Não marque este checkpoint como consolidação integral. A confirmação de seis respostas formais adicionais melhora a cobertura decisória, mas não substitui a exportação cronológica nem recupera artefatos originais.

## CP-LOT-04A-2026-12-03

| Campo | Registro |
|---|---|
| Estado | PARTIAL — checkpoint incremental da DEC-016; exportação sanitizada continua necessária |
| Escopo | Escolha/resposta formal da DEC-016, fórmulas e estados de profissões/fabricação; observação não confirmatória da proposta DEC-017 |
| Fonte usada | SRC-005 como fonte primária; SRC-001 como preservação textual; SRC-004 apenas como conversa relacionada de instruções |
| Evidência recuperada | Escolha/resposta D de DEC-016; oito fórmulas adicionais; cinco componentes/estados visíveis |
| Registro principal | [LOT-04A](recovery_batches/LOT-04A.md) |
| Validações | índice reconstruído; testes aritméticos; validação documental; sintaxe do laboratório independente de fabricação aprovada |
| Arquivo portátil | `exports/REA-Perfect-World-Documentation-v0.1.7-lot04a.zip` |
| Integridade do arquivo portátil | SHA-256 em `exports/REA-Perfect-World-Documentation-v0.1.7-lot04a.zip.sha256` |
| Limites | Sem transcrição bruta, anexos, código-fonte, dados-fonte, benchmarks ou metadados/licenças visuais; DEC-017 não foi confirmada neste lote |
| Próxima retomada | Continuação do Lote 4 — recuperar DEC-017 antes de avançar a DEC-018–DEC-020 |

Não marque este checkpoint como consolidação integral. A proposta visível de DEC-017 não é aprovação e não altera seu estado de cobertura direta.

## CP-LOT-04B-2026-12-03

| Campo | Registro |
|---|---|
| Estado | PARTIAL — checkpoint de reconciliação primária; exportação sanitizada continua necessária |
| Escopo | DEC-017: proposta, estado, fórmulas e componentes visíveis; DEC-018–DEC-020: estados de painel; reconciliação da divergência com SRC-001 |
| Fonte usada | SRC-005 como fonte primária; SRC-001 como preservação textual conflitante; SRC-004 somente como conversa relacionada |
| Evidência recuperada | DEC-017 “Em discussão”, sem escolha formal; DEC-018–020 “Pendente”; oito fórmulas e cinco componentes/estados de recuperação/derrota visíveis |
| Registro principal | [LOT-04B](recovery_batches/LOT-04B.md) |
| Validações incrementais | catálogo e testes de fórmulas atualizados; laboratório independente de recuperação criado; validação completa reservada para a entrega |
| Arquivo portátil | Não gerado neste checkpoint, para evitar pacote intermediário |
| Limites | Sem transcrição bruta, anexos, código-fonte, dados-fonte, benchmarks ou metadados/licenças visuais; conflito de fontes ainda aberto |
| Próxima retomada | Consolidar os registros existentes de DEC-021–DEC-026 e GOV-001/GOV-002, preservando estados e lacunas sem reabrir decisões concluídas |

Não marque este checkpoint como consolidação integral. A observação de estado `PENDING` não autoriza descartar o texto preservado de SRC-001; ela apenas impede tratá-lo como aprovação confirmada.

## CP-COVERAGE-2026-12-03

| Campo | Registro |
|---|---|
| Estado | PARTIAL — passagem determinística até DEC-026 e GOV-001/GOV-002 concluída com os registros locais existentes |
| Escopo | DEC-021–DEC-026, GOV-001, GOV-002 e artefatos pendentes relacionados |
| Fonte usada | Apenas fontes e documentos locais já inventariados; nenhuma nova leitura interativa |
| Evidência recuperada | Nenhuma evidência primária adicional; estados e lacunas foram reconciliados em [COVERAGE_RECONCILIATION.md](COVERAGE_RECONCILIATION.md) |
| Validações | validação completa prevista para a entrega desta execução |
| Arquivo portátil | Não gerado, para evitar ZIP intermediário |
| Próxima retomada | Exportação sanitizada/arquivos equivalentes para resolver conflitos, mensagens brutas e artefatos originais |

Esta passagem conclui a cobertura documental disponível até DEC-026, mas não a consolidação integral do histórico.

## CP-EXPORT-01-2026-12-04

| Campo | Registro |
|---|---|
| Estado | PARTIAL — texto cronológico e aprovações recuperados; artefatos externos e arquivos-fonte ainda incompletos |
| Escopo | Exportação oficial: DEC-017–DEC-026, GOV-001/GOV-002, fórmulas e inventário de artefatos |
| Fonte usada | SRC-006 — exportação oficial, tratada localmente e sanitizada; ZIP bruto mantido fora do repositório |
| Evidência recuperada | 82 mensagens canônicas; escolhas/respostas formais de DEC-017–DEC-026 e GOV-001/GOV-002; 26 fórmulas adicionais |
| Registro principal | [LOT-EXPORT-01](recovery_batches/LOT-EXPORT-01.md) |
| Validações | análise determinística, extração de evidência por decisão, catálogo de artefatos e validação documental final pendente |
| Arquivo portátil | será gerado somente após a auditoria final, excluindo a área local de evidências |
| Próxima retomada | artefatos ainda indisponíveis: anexos, assets/licenças, dados-fonte e código independente |

Não declare recuperação integral: a exportação confirmou a conversa textual, mas não materializou todos os artefatos que a conversa referencia.

## Checkpoint LOTE-006 (08/12/2026 — `SRC-011`)

- Consolidados em [LAB-006-CONSOLIDATION-CATALOG.md](../governance/labs/LAB-006/LAB-006-CONSOLIDATION-CATALOG.md) e [LAB-006-MANIFEST.json](../governance/labs/LAB-006/LAB-006-MANIFEST.json) os 18 laboratórios `LAB-006A`–`LAB-006E-S1` (`124` funcionalidades: `57 PROVEN`, `67 PARTIAL`; `101/101` JSONs válidos; `190/190` evidências SHA-256 válidas).
- Bloqueadores P0 atualizados: `VAL-P0-01` (`LIVE_VALIDATED_PARTIAL`), `VAL-P0-02` (`OFFLINE_RESOLVED`, sem fidelidade visual declarada) e `VAL-P0-03` (`PARTIALLY_RESOLVED`, offsets `4000/5500` mantidos `HYPOTHESIS`).
- Ressalva de governança registrada sem omissões: Sessão S1 monitorada de `12:45:28` a `13:30:04` (`44m36s`, `0` conexões externas) sem evidência de checkpoint intermediário aos 20 minutos (`GAP-030`).
- Nenhuma etapa do `LAB-007`, conversor definitivo, funcionalidade do REA ou versão `0.0.1` foi iniciada.

## Checkpoint LOTE-007 (10/12/2026 — `SRC-012`)

| Campo | Registro |
|---|---|
| Estado | `RECOVERED_ORIGINAL` para 110 mensagens sanitizadas; `APPROVED` para 36/36 subdivisões Opção D |
| Escopo | Narrativa, recompensas diárias, mapa/navegação e inteligência dos NPCs |
| Evidência | [LOT-007](recovery_batches/LOT-007.md), [matriz](source_extracts/LOTE-007/LOTE-007-36-SUBDIVISION-TRACEABILITY.md) e [fonte JSON sanitizada](source_extracts/LOTE-007/LOTE-007-CANONICAL-MESSAGES.sanitized.json) |
| Limite | Markup textual preservado; assets, imagens, código independente e comportamento executável de componentes não recuperados |
| Próxima retomada | Somente detalhamento, implementação ou recuperação de artefatos mediante nova autorização; não reabrir as 36 decisões aprovadas |

## Checkpoint LOTE-008 (10/12/2026 — `SRC-013` / `SRC-014`)

| Campo | Registro |
|---|---|
| Estado | `PARTIAL`: 18/18 subdivisões `RECOVERED_ORIGINAL`; oito complementos `APPROVED_BY_RECONFIRMATION` |
| Ramo | `39c8dc0b-3882-4582-b0e6-0d0534b04efa`, autorizado explicitamente; divergência e ancestral comum preservados |
| Evidência | [LOT-008](recovery_batches/LOT-008.md), [fonte canônica](source_extracts/LOTE-008/LOTE-008-CANONICAL-MESSAGES.sanitized.json), [comparação](source_extracts/LOTE-008/LOTE-008-COMPLEMENT-01-PROVENANCE.json) |
| Limite | Mensagens dos oito complementos, assets, código, simuladores executáveis e fórmulas definitivas permanecem indisponíveis |
| Próxima retomada | Só com autorização para detalhamento/implementação; não reabrir aprovações nem iniciar LOTE-009/LAB-007 |

## Checkpoint LOTE-009 (10/12/2026 — `SRC-015`)

| Campo | Registro |
|---|---|
| Estado | `PARTIAL / CONTEXTUAL_RECOVERY`; 9/9 subdivisões Opção D documentadas como `APPROVED` |
| Fonte | Documento contextual alternativo fornecido pelo responsável, hash `1DA305F48C0156709237883939AA3C69786FD1846C53E3B5275753440E6C6F39` |
| Evidência | [LOT-009](recovery_batches/LOT-009.md) e [matriz](source_extracts/LOTE-009/LOTE-009-9-SUBDIVISION-TRACEABILITY.md) |
| Limite | Não é exportação literal; mensagens, IDs, timestamps, código, assets e simuladores executáveis não foram recuperados |
| Próxima retomada | Revisão humana da consolidação; LAB-007 somente mediante autorização explícita posterior |
