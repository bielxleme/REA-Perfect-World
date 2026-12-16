# TK-03-E08 — Matriz de Aceite `V01..V10` (`tasks.data` v55)

**Classificação consolidada:** `TK-03-E08 / PARTIAL / PRIVATE_STRUCTURAL_TASKS_V55_EXTRACTION_AND_CONVERSION_VALIDATED`

| Nível | Dimensão | Estado | Evidência objetiva |
|---|---|---|---|
| `V01` | Integridade | `PASS` | Fonte privada `/PWServer/gamed/config/tasks.data` (`20.784.995` B, SHA-256 `2c37bd5a069747efc8924c7139a9b1dc692622000e2a62cc163ea8312ffffaf2`) verificada antes e depois de `P0`, `P2`, `P3`, `P4` e `P5`; reconstruções `A` e `B` idênticas byte a byte (`0` diferenças). |
| `V02` | Estrutura e Schema | `PASS` | `7.993` segmentos (`1` `HEADER_AND_OFFSETS_V55` de `11.280` B + `2.817` `TASK_ROOT` + `5.175` `TASK_SUBNODE` = `7.992` nós `ATaskTempl`), cobertura `100,0%`, `0` desalinhamentos de offset, `EOF` exato (`residual_bytes = 0`), validação integral em [tasks-catalog-0.1.json](schemas/tasks-catalog-0.1.json). |
| `V03` | Referências Cruzadas | `EVIDENCE_ONLY` | IDs brutos preservados sem decodificação especulativa (`references.state == "NOT_DECODED"` para itens, criaturas, NPCs, habilidades, zonas e pré-requisitos). |
| `V04` | Semântica de Domínio | `PARTIAL` | Hierarquia pai/filho (`MAX_TASK_DEPTH = 32`), flags/contadores de controle, `6` blocos de recompensa, `4` envelopes de string mascarada (`UNKNOWN_XOR_MASKED_UTF16LE`) e `5` árvores `talk_proc` comprovados; campos internos de blocos fixos e `SRV-13` (`libtask.so`) permanecem `PARTIAL`. |
| `V05` | Matemática / Fórmulas | `NOT_TESTED` | Contagem de registros não constitui fórmula; as `111` fórmulas oficiais (`63` asserções) permanecem intactas (`mathematics = null` na política `missions`). |
| `V06` | Comportamento / Runtime | `NOT_TESTED` | Nenhum binário original (`gs`, `libtask.so`, cliente) foi executado; sem implementação funcional do motor de missões. |
| `V07` | Fidelidade Visual | `NOT_TESTED` | Escopo estritamente binário/estrutural de `tasks.data` v55, sem renderização DTF/UI. |
| `V08` | Desempenho / Runtime de Jogo | `NOT_TESTED` | Execução restrita ao perfil Econômico do toolkit (`WindowsJob` `25%` CPU / `512 MiB` RAM; pico `230,17 MiB` em `P5`). |
| `V09` | Integração E2E | `NOT_TESTED` | `E08-P6` permanece `PLANNED / NOT_AUTHORIZED_TO_IMPLEMENT` ([TK-03-E08-P6-PRELIMINARY-PLAN.md](../history/TK-03-E08-P6-PRELIMINARY-PLAN.md)). |
| `V10` | Regressão e Determinismo | `PASS` | Piloto `P3` vs `P4` (`10` raízes / `40` registros) com `0` divergências em `9` dimensões; `40/40` registros idênticos na expansão `P5`; suíte completa com `121` testes (`117 PASS, 0 FAIL, 4 SKIP`). |
