# Ferramentas de documentação

Todos os scripts usam somente recursos internos do Node.js e funcionam offline.

| Comando | Efeito |
|---|---|
| `node tools/documentation/build-recovered-index.mjs` | Reparte mecanicamente DEC-001–DEC-023 da fonte preservada, referencia DEC-024–DEC-026 revisadas em fonte primária e atualiza `MANIFEST.json` |
| `node tools/documentation/test-formulas.mjs` | Confere propriedades numéricas de expressões recuperadas, sem validar parâmetros de produção |
| `node tools/documentation/validate-docs.mjs` | Verifica arquivos obrigatórios, decisões extraídas, catálogo e links locais |

O gerador nunca cria conteúdo de decisão por inferência. Revise o diff antes de publicar resultados de qualquer automação.
