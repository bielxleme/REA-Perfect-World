# TK-03-E11 — Matriz de Aceite `V01..V10` (`precinct.sev` v6 e `region.sev` v5)

**Classificação:** `TK-03-E11 / PARTIAL / PRIVATE_STRUCTURAL_PRECINCTS_V6_AND_REGIONS_V5_EXTRACTION_AND_CONVERSION_VALIDATED`

| Nível | Dimensão | `precinct.sev` | `region.sev` | Evidência objetiva |
|---|---|---|---|---|
| `V01` | Integridade | `PASS` | `PASS` | Tamanho e SHA-256 conferidos em `P0` e antes/depois de `P2..P5`; reconstruções `A` e `B` sem diferenças. |
| `V02` | Estrutura e Schema | `PASS` | `PASS` | `82.120` B e `12.676` B cobertos, `0` resíduos; conformidade contratual; recontagem em Node, sem código compartilhado, com os mesmos totais. Validação de schema por biblioteca independente: `NOT_TESTED`. |
| `V03` | Referências Cruzadas | `EVIDENCE_ONLY` | `EVIDENCE_ONLY` | IDs brutos preservados, sem cruzamento. |
| `V04` | Semântica de Domínio | `PARTIAL` | `PARTIAL` | Nomes de campo vêm do DWARF; efeito em jogo não comprovado. |
| `V05` | Matemática / Fórmulas | `NOT_TESTED` | `NOT_TESTED` | Nenhuma fórmula criada ou alterada; geometria não avaliada. |
| `V06` | Comportamento / Runtime | `NOT_TESTED` | `NOT_TESTED` | Nenhum binário original executado. |
| `V07` | Fidelidade Visual | `NOT_TESTED` | `NOT_TESTED` | Fora do escopo. |
| `V08` | Desempenho / Runtime de Jogo | `NOT_TESTED` | `NOT_TESTED` | Apenas limites do toolkit. |
| `V09` | Integração E2E | `NOT_TESTED` | `NOT_TESTED` | `P6` não autorizado. |
| `V10` | Regressão e Determinismo | `PASS` | `PASS` | `P3` x `P4` com `0` divergências em `9` dimensões; `10/10` registros de cada piloto idênticos em `P5`; suíte de `136` testes (`132 PASS`, `4 SKIP`). |
