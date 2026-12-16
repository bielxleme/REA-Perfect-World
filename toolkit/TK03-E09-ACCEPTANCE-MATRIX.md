# TK-03-E09 — Matriz de Aceite `V01..V10` (`extra_drops.sev` v1)

**Classificação:** `TK-03-E09 / PARTIAL / PRIVATE_STRUCTURAL_EXTRA_DROPS_V1_EXTRACTION_AND_CONVERSION_VALIDATED`

| Nível | Dimensão | Estado | Evidência objetiva |
|---|---|---|---|
| `V01` | Integridade | `PASS` | Fonte de `39.352` B e SHA-256 conferidos em `P0` e antes/depois de `P2..P5`; reconstruções `A` e `B` sem diferenças. |
| `V02` | Estrutura e Schema | `PASS` | Cabeçalho + `15` tabelas, `39.352` B cobertos, `0` resíduos; conformidade com o schema; recontagem independente em Node com os mesmos totais e `EOF`. |
| `V03` | Referências Cruzadas | `EVIDENCE_ONLY` | IDs brutos preservados, sem vínculo com criaturas ou itens. |
| `V04` | Semântica de Domínio | `PARTIAL` | Estrutura e enumeração de tipo comprovadas; comportamento de drop não comprovado. |
| `V05` | Matemática / Fórmulas | `NOT_TESTED` | Nenhuma fórmula criada ou alterada. |
| `V06` | Comportamento / Runtime | `NOT_TESTED` | Nenhum binário original executado. |
| `V07` | Fidelidade Visual | `NOT_TESTED` | Fora do escopo. |
| `V08` | Desempenho / Runtime de Jogo | `NOT_TESTED` | Apenas limites do toolkit (`WindowsJob` `25%` CPU / `512 MiB`). |
| `V09` | Integração E2E | `NOT_TESTED` | `P6` não autorizado. |
| `V10` | Regressão e Determinismo | `PASS` | `P3` x `P4` com `0` divergências em `9` dimensões; `649/649` registros do piloto idênticos em `P5`; suíte de `126` testes (`122 PASS`, `4 SKIP`). |
