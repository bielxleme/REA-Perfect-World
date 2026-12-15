# TK-03-E06 — Matriz de aceite V01–V10

| Critério | Resultado | Limite da evidência |
|---|---|---|
| V01 Integridade | `PASS` | tamanho e SHA-256 do único arquivo autorizado; leitura por descritor e regular-file check |
| V02 Estrutural | `PARTIAL` | cabeçalho de 20 B validado; entradas individuais e restante do formato não delimitados |
| V03 Referencial | `EVIDENCE_ONLY` | nenhuma referência externa foi resolvida; `NOT_DECODED` preservado |
| V04 Semântico | `EVIDENCE_ONLY` | não há semântica de campos além do cabeçalho comprovado |
| V05 Matemático | `NOT_TESTED` | nenhuma regra matemática foi autorizada ou inferida |
| V06 Funcional | `NOT_TESTED` | sem execução de cliente, servidor ou VM |
| V07 Visual | `NOT_TESTED` | sem recurso visual autorizado |
| V08 Dinâmico | `NOT_TESTED` | sem investigação em runtime autorizada |
| V09 Comparativo | `NOT_TESTED` | sem PW Reference para comparação |
| V10 Regressão | `PASS` | 98 testes do toolkit: 93 PASS, 0 FAIL, 5 SKIP justificados |

As rejeições de gap, overlap, offset inválido, entrada não delimitada,
referência resolvida por suposição e conversão não determinística são controles
suplementares; não redefinem V01–V10.
