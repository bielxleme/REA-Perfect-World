# Relatório de cobertura e lacunas — corpus recuperado

## Atualização LOTE-007 — 10/12/2026

| População | Cobertura | Limite |
|---|---|---|
| Quatro sistemas LOTE-007 | 36/36 subdivisões `APPROVED` pela Opção D, com 110 mensagens canônicas sanitizadas | parâmetros, assets e implementação não inferidos |
| Fórmulas | 111 entradas existentes; 0 nova fórmula catalogada | expressões em apresentações permanecem conceituais/experimentais |
| Componentes interativos | markup recuperado (`svg`, `Chart`, `math`, controles e `AsyncImage`) | imagens/assets, código e comportamento executável indisponíveis |

Verificação de sanitação do pacote LOTE-007: nenhum e-mail, token, chave privada ou nome de usuário Windows detectado. A exportação bruta e conversas não relacionadas não foram incorporadas.

## Atualização LOTE-008 — 10/12/2026

| População | Cobertura | Limite |
|---|---|---|
| Personalização e fabricação | 18/18 subdivisões Opção D em 45 mensagens sanitizadas do ramo autorizado | ramo não é o `current_node`; autorização do responsável está registrada separadamente |
| Oito complementos | `APPROVED_BY_RECONFIRMATION` (`SRC-014`) | texto histórico literal não recuperado |
| Fórmulas/componentes | 111 fórmulas preservadas; 2.492 expressões candidatas e 38 SVGs inventariados | sem promoção automática, assets ou comportamento executável |

O pacote sanitizado passou validação de JSON, hashes e padrões sensíveis. Nenhuma conversa bruta ou pessoal foi incorporada.

## Atualização LOTE-002 — 04/12/2026

| População | Registros integrados | Cobertura | Limite |
|---|---:|---|---|
| DEC-001–DEC-030 | 30 | DEC-001–026 com evidência previamente catalogada; DEC-027–030 com aprovação explícita em SRC-007 | mensagens literais, anexos, critérios completos e validação técnica permanecem PARTIAL |
| GOV-001–GOV-003 | 3 | GOV-003 APPROVED em SRC-007 | sem benchmark de eficiência nem artefato original |
| Fórmulas | 111 entradas | EXPERIMENTAL | não são parâmetros, resultados ou metas de produção |

Não houve acesso ao laboratório, implementação de jogo, instalação de ferramenta ou engenharia reversa.

**Data:** 03/12/2026  
**Método:** confronto entre SRC-001/SRC-002, a leitura direta indisponível de SRC-004 e a consulta visual autenticada de SRC-005. Não há percentual de “completude integral” porque o número de mensagens, anexos e artefatos da conversa original é desconhecido e nenhuma exportação cronológica foi recebida.

## Decisões

| População explicitamente requerida | Registros identificados | Registros com texto recuperado | Registros bloqueados | Observação |
|---|---:|---:|---:|---|
| DEC-001–DEC-026 (alegações e estados reconciliados) | 26 | 16 com seleção/resposta primária RECOVERED_ORIGINAL; DEC-017 PENDING diretamente observado; DEC-018–020 PENDING em metadados; demais registros PARTIAL | 0 | DEC-001–DEC-016 têm escolha/resposta observadas nos Lotes 1–4A. O Lote 4B preserva a divergência de SRC-001 sem tratá-la como aprovação confirmada; DEC-021–026 continuam dependentes de evidência exportável |
| DEC-027–DEC-030 (4 pendentes) | 4 identificadas | 0 | 0 | Permanecem PENDING; nenhuma foi antecipada |
| GOV-001–GOV-002 (2 aprovadas) | 2 | 2 parciais | 0 | GOV-001 foi consultada na fonte primária; GOV-002 ainda não possui transcrição independente |

## Categorias de artefato

| Categoria | Recuperado | Estado |
|---|---:|---|
| Documento mestre | 1 | PARTIAL — preservado como SRC-001 |
| Fórmulas com expressão explícita | 70 | EXPERIMENTAL — catalogadas |
| Gráficos e dados | 1 gráfico/6 linhas | PARTIAL — transcrição visual; arquivo-fonte ausente |
| Simuladores/componentes interativos | 43 componentes/estados observados; 10 laboratórios independentes | PARTIAL — detalhes em `history/recovery_batches/LOT-01.md` a `LOT-04B.md`; código original ausente |
| Protótipos funcionais | 10 laboratórios documentais independentes | RECONSTRUCTED_PARTIAL — não são código do jogo nem cópias dos componentes originais |
| Diagramas editáveis | 0 | BLOCKED |
| Referências visuais autorizadas | 0 | BLOCKED — referências renderizadas sem URL/licença recuperável |
| Pesquisas, benchmarks ou observações reais | 0 | BLOCKED |

## Auditoria de escopo

- Não há implementação de Game Core, mecânicas jogáveis ou Game Studio definitivo.
- Nenhuma tecnologia candidata foi marcada como validada.
- Nenhum dado sintético foi identificado como medição real do Perfect World.
- Nenhuma imagem, código proprietário, credencial ou material de terceiros foi incorporado.
- A consolidação integral continua bloqueada, sobretudo por `GAP-001` e pelos anexos/arquivos das demais lacunas.

Consulte [RECOVERY_GAPS.md](../history/RECOVERY_GAPS.md) para os materiais necessários e [TRACEABILITY_MATRIX.md](../history/TRACEABILITY_MATRIX.md) para o vínculo entre fontes e artefatos.
