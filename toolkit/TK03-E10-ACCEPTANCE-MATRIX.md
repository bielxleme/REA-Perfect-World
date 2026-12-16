# TK-03-E10 — Matriz de Aceite `V01..V10` (`path.sev` v1)

**Classificação:** `TK-03-E10 / PARTIAL / PRIVATE_STRUCTURAL_PATHS_V1_EXTRACTION_AND_CONVERSION_VALIDATED`

| Nível | Dimensão | Estado | Evidência objetiva |
|---|---|---|---|
| `V01` | Integridade | `PASS` | Fonte de `200.384` B e SHA-256 conferidos em `P0` e antes/depois de `P2..P5`; reconstruções `A` e `B` sem diferenças. |
| `V02` | Estrutura e Schema | `PASS` | Cabeçalho + `227` trajetórias, `200.384` B cobertos, `0` resíduos; conformidade contratual com o schema; recontagem em Node, sem código compartilhado, com os mesmos totais e `EOF`. Validação de schema por biblioteca independente: `NOT_TESTED`. |
| `V03` | Referências Cruzadas | `EVIDENCE_ONLY` | `227` `object_id` distintos; `global_id` e `next_global_id` negativos nas `227`; índices de ponto dos segmentos dentro da contagem. Sem vínculo com `NPCGen`. |
| `V04` | Semântica de Domínio | `PARTIAL` | Estrutura serializada comprovada; unidades, eixos e significado em jogo não comprovados. |
| `V05` | Matemática / Fórmulas | `NOT_TESTED` | Nenhuma fórmula criada ou alterada; a curva não foi avaliada. |
| `V06` | Comportamento / Runtime | `NOT_TESTED` | Nenhum binário original executado. |
| `V07` | Fidelidade Visual | `NOT_TESTED` | Fora do escopo. |
| `V08` | Desempenho / Runtime de Jogo | `NOT_TESTED` | Apenas limites do toolkit (`WindowsJob` `25%` CPU / `512 MiB`). |
| `V09` | Integração E2E | `NOT_TESTED` | `P6` não autorizado. |
| `V10` | Regressão e Determinismo | `PASS` | `P3` x `P4` com `0` divergências em `9` dimensões; `10/10` registros do piloto idênticos em `P5`; suíte de `131` testes (`127 PASS`, `4 SKIP`). |
