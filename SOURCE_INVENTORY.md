# Inventário de fontes recuperadas

| ID da fonte | Caminho ou origem | Conteúdo recuperado | Confiabilidade | Limitações |
|---|---|---|---|---|
| SRC-001 | `REA_PERFECT_WORLD.md` | Documento mestre de concepção; seções gerais e DEC-001–DEC-023 | Alta para o texto presente | Não é a conversa original; não traz DEC-024–026 nem artefatos interativos recuperáveis |
| SRC-002 | Especificação DOC-001/DOC-002/DOC-003 recebida em 02/12/2026 | Requisitos de consolidação, nomes/estados esperados das decisões e observações textuais sobre DEC-026 | Alta para o texto recebido | Não contém a discussão, as alternativas completas, datas, fórmulas ou arquivos originais |
| SRC-003 | Repositório GitHub indicado | Existência e estado de vazio do remoto no momento da consulta | Alta para a verificação pontual | Não fornece histórico de planejamento nem arquivos |
| SRC-004 | [Conversa compartilhada do ChatGPT](https://chatgpt.com/share/6b10abaf-03f8-83e8-93ec-24b0e0eb0b45?no_universal_links=1) | Conversa relacionada de consolidação/instruções, não a sequência original do REA | AVAILABLE_RELATED_ONLY | Duas leituras diretas em 02/12/2026 retornaram HTTP 503; em 03/12/2026 a página abriu autenticada, mas não forneceu mensagens de decisão, assets ou arquivos de fonte |
| SRC-005 | Conversa original em sessão autenticada do responsável; identificador/URL privados não persistidos | Navegação por janelas da mensagem inicial à continuação documental; Lote 1 recuperou DEC-001–005; Lote 2 recuperou DEC-006–009 e a escolha de DEC-010; Lote 3 recuperou a resposta formal de DEC-010 e DEC-011–015; Lote 4A recuperou DEC-016; Lote 4B recuperou a proposta/estado `PENDING` de DEC-017 e os estados `PENDING` de DEC-018–020 | PARTIAL | Fonte interativa e virtualizada, sem exportação de mensagens brutas, anexos ou código; afirmações conflitantes de aprovação em SRC-001 permanecem `UNVERIFIED`; cobertura e método em `history/AUTHENTICATED_HISTORY_AUDIT.md` e `history/recovery_batches/LOT-01.md` a `LOT-04B.md` |
| SRC-006 | Exportação oficial do ChatGPT, mantida fora do repositório | Conversa canônica REA com 82 mensagens; confirma DEC-017–DEC-026 e GOV-001/GOV-002, fórmulas e markup de artefatos | RECOVERED_ORIGINAL para texto cronológico | ZIP bruto e arquivos `.dat` não foram incorporados; derivados sanitizados são locais e ignorados para distribuição; consulte `history/recovery_batches/LOT-EXPORT-01.md` |
| SRC-007 | LOTE-002 recebido do responsável em 04/12/2026 | GOV-003, complemento de DEC-026 e aprovações/escopo conceitual de DEC-027–DEC-030 | Alta para as instruções e aprovações explícitas recebidas | Não é transcrição da conversa original nem contém protótipos, resultados de testes, anexos ou licenças verificáveis |
| SRC-008 | Registros locais LAB-001–LAB-004D, consolidados no LOTE-003 | Relatórios, código-fonte de protótipos e evidências sanitizadas de coordenação de IAs e REA de teste | Alta para os arquivos/hashes preservados | Não é fonte da conversa de planejamento; ausência de `LAB-001-relatorio.md` permanece registrada; bancos SQLite, fluxos brutos, credenciais, binários e materiais do jogo foram excluídos |
| SRC-009 | LOTE-004 (07/12/2026): relatórios sanitizados `LAB-005A`–`LAB-005G`, catálogos de referência PW 1.2.6 e instruções explícitas do responsável sobre `DEC-031` e `DEC-032` | Relatórios de engenharia reversa estática offline, catálogos técnicos (`PW126-CATALOGO-FORMULAS.md`, `PW126-CATALOGO-GRAFICO.md`, `PW126-CATALOGO-UNIFICADO.md`), matriz de reaproveitamento, plano arquitetural de 14 módulos, protótipos `PROTO-01`–`PROTO-03` (`TEC-01`–`TEC-12`), registro conceitual de `DEC-031` e registro em discussão de `DEC-032` (`DEC-032.1`) | Alta para os arquivos/hashes sanitizados e para o estado decisório comunicado pelo responsável | Verificação estática + sintética (nenhum binário original executado em runtime); `SRV-13` segue `PARTIAL_PROVEN` (`libtask.so` não extraída) e `PW-H03` como hipótese; mensagens originais de `DEC-031` (9 subdivisões) e `DEC-032` permanecem ausentes (`GAP-027` e `GAP-028`); binários, VMDKs, bancos reais, credenciais, dados pessoais e ativos brutos foram excluídos |

## Regra de uso

Uma fonte recuperada não converte automaticamente seus exemplos, valores numéricos, hipóteses ou propostas em decisões aprovadas. Cada registro preserva o estado informado na própria fonte e identifica o que ainda não pôde ser verificado na conversa original.

## Fontes ainda necessárias

- exportação cronológica sanitizada da conversa original;
- uma cópia exportável da conversa autenticada; SRC-004 é legível, mas contém conversa relacionada, e SRC-005 continua sendo somente consulta interativa;
- anexos e versões de documentos discutidos;
- código, parâmetros e capturas dos simuladores demonstrados;
- dados e scripts de gráficos;
- diagramas, protótipos e referências visuais autorizadas;
- resultados de investigações, benchmarks e testes, se realizados.
