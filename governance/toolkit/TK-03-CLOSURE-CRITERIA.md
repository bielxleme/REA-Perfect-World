# TK-03 — Critérios verificáveis de encerramento

**Estado:** `APPROVED` (aprovação do proprietário, LOTE-032-R1, SRC-034) — redação operacional da [GOV-004](../GOV-004.md). O TK-03 permanece `PARTIAL`.

| Critério | Verificação |
|---|---|
| C1 Inventário | Toda fonte conhecida está listada com estado (extraída, priorizada, adiada ou dispensada), importância, prioridade e dependências. |
| C2 Adiamentos | Cada fonte adiada ou dispensada tem avaliação, justificativa e aprovação do proprietário. |
| C3 Extração priorizada | Cada fonte priorizada tem `P0..P5`, `EOF` ou cobertura declarada e reconstrução conforme a especificação aprovada. |
| C4 Ferramentas | Cada ferramenta nova tem a pesquisa da [GOV-005](../GOV-005.md) registrada antes do desenvolvimento, e há pesquisa retrospectiva registrada dos formatos E01–E12. |
| C5 Integração | Cada plano P6 está executado sob autorização ou adiado com justificativa aprovada. Cada categoria sem plano P6 tem a necessidade de integração avaliada e registrada. |
| C6 `TK-AC-01..15` | Cada critério está `VALIDATED` ou tem ressalva aprovada ([matriz](../../toolkit/TK03-ACCEPTANCE-MATRIX.md), [definições](ROADMAP-ACCEPTANCE.md)). Ressalva não substitui requisito essencial não atendido, que impede o encerramento. |
| C7 `V01..V10` | Cada fonte extraída declara os dez níveis; `V01`, `V02` e `V10` em `PASS`; os demais com estado e limitação explícitos, sem promoção. |
| C8 Schemas | A validação por biblioteca independente está executada, ou seu adiamento tem aprovação explícita do proprietário. |
| C9 Documentação | Estado, roadmap e índices coerentes, com validadores documental e matemático aprovados. |

A lista de requisitos essenciais do C6 ainda não está definida; depende de decisão do proprietário antes da avaliação do encerramento.

**Situação de C8 (LOTE-034):** validação independente **executada com ressalvas**, com [achados](TK-03-LOT-034-R1-PLAN.md) abertos; não promove conformidade dos schemas nem `V01..V10`.

**Situação de C8 (LOTE-034-R1):** D01–D08 corrigidos e a validação independente reexecutada com dados sintéticos ([registro](../../history/LOT-034-R1-CONSOLIDATION.md)); permanecem as ressalvas ali registradas. A avaliação do encerramento continua com o proprietário.

**Situação de C8 (LOTE-034-R2):** validadores atuais comparados com os anteriores à centralização, versões atualizadas e revalidação repetida com dados sintéticos ([registro](../../history/LOT-034-R2-CONSOLIDATION.md)). Não há promoção de `V01..V10`.

**C6 e C2 (LOTE-035, `SRC-040`):** os essenciais foram definidos na [D35-04](../../decisions/LOT-035-DECISIONS.md): `TK-AC-01`–`05`, `10`–`12`, `14`, `15`, sem ressalva substitutiva; `06`–`09` e `13` admitem ressalva aprovada. Divergências de redação em AC01, AC05 e AC11, e a aceitação de SKIP em AC02/15, estão `PENDING`. O AC10 essencial exige execução real medida, ainda não autorizada. Os adiamentos aprovados na D35-06 estão registrados no mesmo arquivo e cumprem o C2 para os itens listados. O TK-03 segue `PARTIAL`.

**C6 (LOTE-036, `SRC-041`):** as divergências de AC01, AC05 e AC11 e o tratamento de SKIP foram resolvidos pelo proprietário ([resolução](../../decisions/LOT-035-DECISIONS.md)). AC10: a rota direta controlada aplicada e medida no A1 atende em parte; não substitui o contrato do TK-01 ([verificação](../../history/LOT-036-CONSOLIDATION.md#4-ac10-e-a-rota-direta-controlada)).

Cumprir os critérios não comprova fidelidade ao PW original. O encerramento exige declaração explícita do proprietário.
