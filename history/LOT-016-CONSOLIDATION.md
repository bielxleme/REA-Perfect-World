# LOTE-016 — Schemas iniciais de itens e equipamentos

**Estado:** `PARTIAL / SYNTHETIC_SCHEMAS_VALIDATED / PRIVATE_RECORDS_UNAVAILABLE`.

## Cobertura E01

As 15 subdivisões foram consolidadas no escopo permitido: disponibilidade, isolamento, reaproveitamento, schemas comuns/especializados, preservação de referências/desconhecidos, piloto condicionado, validação, determinismo/documentação e dependência TK-04. A leitura autorizada confirmou ausência de registros individuais de armas, armaduras e acessórios na IR atual; piloto e expansão privada permanecem `BLOCKED` sem reconstrução de dados.

Das 17 demonstrações, schemas comuns/especializados, três conversões sintéticas, IDs, valores, desconhecidos, referência pendente, estrutura incompatível, fonte não autorizada, validação, determinismo, regressão e lacuna de extração estão cobertos sinteticamente. Piloto privado e expansão privada são `BLOCKED`; fidelidade visual/funcional é `NOT_TESTED`.

## Campos e aceitação

Os schemas distinguem ausência (chave ausente), desconhecido (bloco `unknown`), não aplicável (não declarado com valor padrão) e zero (valor numérico preservado). Nenhuma propriedade sem evidência recebe semântica, valor padrão ou adaptação ao REA. A matriz de 15 critérios permanece em `toolkit/TK03-ACCEPTANCE-MATRIX.md`.

## Skips

Os quatro skips permanecem os mesmos de LOTE-015: três fixtures locais de links sem privilégio e a fixture elevada opcional não fornecida na regressão completa; R1 fornece evidência complementar para symlink/junction sem execução administrativa do Toolkit.
