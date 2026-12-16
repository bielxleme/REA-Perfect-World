# TK-03-E12 — Matriz de Aceite `V01..V10` (`domain.data` e `domain.sev`)

**Classificação:** `TK-03-E12 / PARTIAL / PRIVATE_EMPIRICAL_DOMAIN_STRUCTURAL_EXTRACTION_AND_CONVERSION_VALIDATED`

| Nível | Dimensão | `domain.data` | `domain.sev` | Evidência objetiva |
|---|---|---|---|---|
| `V01` | Integridade | `PASS` | `PASS` | Tamanho e SHA-256 conferidos em `P0` e antes/depois de `P2..P5`; reconstruções `A` e `B` sem diferenças. |
| `V02` | Estrutura e Schema | `PASS` | `PASS` | `30.760` B e `1.904` B cobertos, `0` resíduos; conformidade contratual; leitor próprio em Node, sem código compartilhado, com os mesmos valores no piloto e os mesmos totais. Layout empírico, sem carregador; validação de schema por biblioteca independente: `NOT_TESTED`. |
| `V03` | Referências Cruzadas | `EVIDENCE_ONLY` | `EVIDENCE_ONLY` | Valores brutos preservados, sem cruzamento entre fontes. |
| `V04` | Semântica de Domínio | `NOT_TESTED` | `NOT_TESTED` | Nenhum significado funcional atribuído. |
| `V05` | Matemática / Fórmulas | `NOT_TESTED` | `NOT_TESTED` | Nenhuma fórmula criada ou alterada. |
| `V06` | Comportamento / Runtime | `NOT_TESTED` | `NOT_TESTED` | Nenhum binário original executado. |
| `V07` | Fidelidade Visual | `NOT_TESTED` | `NOT_TESTED` | Fora do escopo. |
| `V08` | Desempenho / Runtime de Jogo | `NOT_TESTED` | `NOT_TESTED` | Apenas limites do toolkit. |
| `V09` | Integração E2E | `NOT_TESTED` | `NOT_TESTED` | `P6` não autorizado. |
| `V10` | Regressão e Determinismo | `PASS` | `PASS` | `P3` x `P4` com `0` divergências em `9` dimensões; `10/10` registros de cada piloto idênticos em `P5`; suíte de `166` testes (`162 PASS`, `4 SKIP`). |
