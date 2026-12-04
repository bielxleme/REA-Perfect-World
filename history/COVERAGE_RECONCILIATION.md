# Reconciliação de cobertura — DEC-021 a DEC-030 e governança

## Atualização LOTE-002

SRC-007 registra instrução explícita e aprovações conceituais de GOV-003 e DEC-027–DEC-030. Esses registros são `APPROVED` com cobertura `PARTIAL`: não recuperam mensagens literais, artefatos originais, resultados de teste, licenças ou critérios completos. DEC-026 recebeu limites complementares de investigação; nenhum material de laboratório foi acessado.

**Checkpoint derivado:** `CP-COVERAGE-2026-12-03`  
**Método:** consolidação determinística dos registros locais já existentes; nenhuma nova decisão, fórmula, artefato ou aprovação foi inferida.  
**Objetivo:** encerrar a passagem documental até DEC-026 e GOV-001/GOV-002 sem repetir leituras interativas ou converter alegações em evidência.

## Regra aplicada

Este registro reutiliza somente documentos, manifestos e matrizes já presentes no diretório. Onde a fonte primária não está preservada como mensagem cronológica exportável, o estado permanece `PARTIAL`, `UNVERIFIED`, `PENDING_EXPORT` ou `BLOCKED`, conforme o caso. A reconciliação de DEC-017–DEC-020 no Lote 4B não é estendida por inferência às decisões posteriores.

## Cobertura por registro

| Escopo | Fonte registrada | Cobertura local | Estado operacional | Ação pendente |
|---|---|---|---|---|
| DEC-021–DEC-023 | SRC-001 | Texto mecânico do documento mestre e registros individuais gerados | PARTIAL | Exportação sanitizada para confirmar mensagens, alternativas, escolha, resposta formal e artefatos |
| DEC-024 | SRC-005; SRC-002 | Registro manual parcial em `decisions/DEC-024.md` | PARTIAL | Mensagem cronológica, anexos, critérios e identificadores exportáveis |
| DEC-025 | SRC-005; SRC-002 | Registro manual parcial em `decisions/DEC-025.md`, fórmulas/curvas já catalogadas | PARTIAL | Mensagem cronológica, benchmarks, anexos e dados-fonte |
| DEC-026 | SRC-005; SRC-002 | Registro manual parcial em `decisions/DEC-026.md` | PARTIAL | Discussão integral, laboratórios, anexos e limites de investigação exportáveis |
| GOV-001 | SRC-005; SRC-002 | Registro de governança local | PARTIAL | Mensagem bruta, confirmação cronológica e anexos |
| GOV-002 | SRC-002; contexto SRC-005 | Registro de governança local | PARTIAL | Corpo decisório independente e confirmação cronológica |
| Gráficos, simuladores, diagramas, imagens e anexos | SRC-005; registros de lacuna | Estados/metadados parciais, 10 reconstruções independentes e 1 tabela de gráfico | PARTIAL / BLOCKED | Código, arquivos-fonte, capturas, dados, autoria e licenças autorizadas |

## Artefatos preservados e limites

- `REA_PERFECT_WORLD.md` continua fonte preservada, não transcrição cronológica.
- Os registros DEC-024–DEC-026 e GOV-001/GOV-002 não foram reescritos nesta passagem; seus limites anteriores permanecem em vigor.
- As FML-001–FML-078 permanecem `EXPERIMENTAL`; nenhuma foi promovida a regra de produção.
- Os 10 laboratórios locais são `RECONSTRUCTED_PARTIAL`, sem alegação de código ou ativos originais.
- A fonte necessária para fechar o conjunto é uma exportação sanitizada que contenha a conversa correta, seus anexos e identificadores cronológicos.

## Resultado da passagem

O corpus foi percorrido documentalmente até DEC-026 e GOV-001/GOV-002 usando as evidências locais disponíveis. Não há cobertura suficiente para declarar consolidação integral, confirmar aprovações conflitantes ou recuperar artefatos originais pendentes.

Não foi identificada uma atividade que exigisse aumento de raciocínio; o bloqueio é de proveniência e disponibilidade de fonte, não de complexidade de processamento.
