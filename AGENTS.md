# Regras para agentes — REA Perfect World

## Autoridade e estados

1. Consulte a decisão, a fonte e o registro de lacunas antes de implementar ou documentar uma funcionalidade.
2. Preserve estados explícitos: `APPROVED`, `PROPOSED`, `EXPERIMENTAL`, `VALIDATED`, `PENDING`, `REJECTED`, `SUPERSEDED`, `UNVERIFIED` e `BLOCKED`.
3. Uma proposta, exemplo, fórmula experimental ou tecnologia candidata não é uma aprovação.
4. DEC-027 a DEC-030 são `APPROVED` no escopo conceitual; implementação, engenharia reversa e validações técnicas permanecem `PENDING` até evidência, autorização e testes proporcionais.
5. Não altere silenciosamente uma decisão aprovada. Registre fonte, data, justificativa, impacto e a decisão que a substitui quando aplicável.

## Preservação e rastreabilidade

1. Registre conteúdo novo no inventário de fontes e relacione-o à decisão, requisito, fórmula ou artefato afetado.
2. Preserve fórmulas, alternativas e versões anteriores; correções devem ser anexadas, não sobrescritas sem histórico.
3. Não trate reconstruções como cópias fiéis. Declare a fonte, as inferências e os itens não recuperáveis.
4. Não inclua credenciais, dados pessoais, binários não autorizados ou conteúdo proprietário de terceiros.
5. Referências visuais devem informar origem, contexto e licença quando conhecidos; ausência de licença não autoriza redistribuição.

## Execução documental

1. Atualize documentação, índice, manifesto e changelog junto com a alteração correspondente.
2. Rode `node tools/documentation/validate-docs.mjs` antes de declarar uma entrega documental pronta.
3. O gerador pode atualizar índices e extrações mecânicas, mas nunca altera decisões aprovadas automaticamente.
4. Mantenha cada commit restrito a uma unidade coerente de trabalho e revise arquivos sensíveis antes de publicar.
5. Ao trabalhar em outra conversa ou agente, devolva um relatório com fontes usadas, arquivos modificados, testes e lacunas.
6. Crie e altere arquivos versionados somente pelas ferramentas de edição de arquivo. O shell grava apenas em pastas temporárias fora do repositório (`sed -i`, `heredoc`, redirecionamento e scripts que gravam no repositório são proibidos), e os geradores do projeto (`tools/`) só gravam suas saídas documentadas (`SRC-078`, P1 aprovada).
7. Antes de cada commit, registre no relatório os arquivos alterados agrupados pela ferramenta utilizada (edição de arquivo, gerador autorizado ou shell), distinguindo as saídas de geradores autorizados; declare qualquer gravação pelo shell no próprio relatório, não no lote seguinte (P2 aprovada).
8. Se o GateGuard recusar uma ação, não contorne a recusa com ferramenta alternativa (shell, script, subagente): apresente os fatos e repita com a ferramenta de edição, ou relate o bloqueio ao proprietário (P3 aprovada). A ampliação técnica da verificação (P4) segue `PROPOSED` e exige autorização própria e avaliação conforme GOV-005.

## GOV-003 — integração adaptativa

1. Documente decisões individualmente; sincronize normalmente em lotes de três a cinco, usando integração individual apenas para dependência crítica, alteração aprovada ou necessidade imediata de implementação.
2. Reutilize scripts, catálogos, testes e estruturas existentes. Não reabra todo o histórico sem evidência nova nem reconstrua documentação já consolidada.
3. Classifique discussões como essencial, técnica ou experimental; aprovação conceitual não substitui validação técnica.
4. Crie artefatos somente quando informativos para decisão e declare reconstruções, limitações e proveniência.

## GOV-004 e GOV-005 — TK-03 e reaproveitamento

1. Antes de desenvolver extrator, editor, conversor ou ferramenta própria, pesquise ferramentas existentes e registre a avaliação de compatibilidade, segurança, procedência e reaproveitamento (`governance/GOV-005.md`). A regra não autoriza pesquisa externa, instalação ou execução.
2. O TK-03 segue a metodologia híbrida de `governance/GOV-004.md`: nenhuma fonte é adiada ou dispensada sem avaliação e aprovação do proprietário.

## GOV-006 — avaliação de Game UI/UX

Imagens e vídeos do jogo passam por avaliação crítica de Game UI/UX proporcional à maturidade atual, com sugestões numeradas e priorizadas, submetidas à aprovação antes de ampliar o escopo (`governance/GOV-006.md`).

## Limite atual

Esta área contém um corpus parcial. A exportação oficial sanitizada foi consultada para DEC-017–DEC-026; a consolidação integral segue bloqueada por anexos, assets, protótipos, licenças e evidências técnicas ausentes.
