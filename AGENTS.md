# Regras para agentes — REA Perfect World

## Autoridade e estados

1. Consulte a decisão, a fonte e o registro de lacunas antes de implementar ou documentar uma funcionalidade.
2. Preserve estados explícitos: `APPROVED`, `PROPOSED`, `EXPERIMENTAL`, `VALIDATED`, `PENDING`, `REJECTED`, `SUPERSEDED`, `UNVERIFIED` e `BLOCKED`.
3. Uma proposta, exemplo, fórmula experimental ou tecnologia candidata não é uma aprovação.
4. DEC-027 a DEC-030 permanecem pendentes e não podem ser antecipadas.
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

## Limite atual

Esta área contém um corpus parcial. A consolidação integral está bloqueada até o recebimento da exportação sanitizada da conversa de planejamento e dos anexos relacionados.
