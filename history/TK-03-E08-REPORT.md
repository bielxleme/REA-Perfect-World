# TK-03-E08 — Relatório Técnico: Extração e Conversão Estrutural de Missões (`tasks.data` v55)

**Classificação final:** `TK-03-E08 / PARTIAL / PRIVATE_STRUCTURAL_TASKS_V55_EXTRACTION_AND_CONVERSION_VALIDATED`  
**Base inicial:** `e614db5c28e44d5c589ed14bb625f33934693548` (`v0.1.33-lot025`)

---

## 1. Execução Sequencial Condicionada (`P0..P5`)

1. **`E08-P0` (Baseline, Fonte e Recursos):** confirmados branch `main`, commit `e614db5c28e44d5c589ed14bb625f33934693548`, tag `v0.1.33-lot025`, working tree limpa, fonte privada única autorizada `/PWServer/gamed/config/tasks.data` (`20.784.995` B, SHA-256 `2c37bd5a069747efc8924c7139a9b1dc692622000e2a62cc163ea8312ffffaf2`) e compatibilidade `100%` com a especificação v55 do [LAB-005C](../governance/labs/LAB-005C/LAB-005C-relatorio.md) sem reabrir `gs` ou `libtask.so`.
2. **`E08-P1` (Contrato Oficial e Suíte Sintética):** implementados [tasks-catalog-0.1.json](../toolkit/schemas/tasks-catalog-0.1.json), [tasks.py](../toolkit/extraction/tasks.py) (`0.1.0`), suporte `tasks_catalog` em [data_converter.py](../toolkit/conversion/data_converter.py) (`0.7.0`) e [test_tk08.py](../toolkit/tests/test_tk08.py) (`+5` métodos `unittest`). Durante a primeira tentativa de `P1`, a guarda automática de RAM livre do host (`< 2.048 MiB`, observados `347,6 MiB`) pausou a execução com segurança no checkpoint privado `e067c36bea76d7bf37ac46a7b7e8b14374ae9d3646ae1238c2dfd915a5334706`. Após liberação de RAM (`> 4,2 GiB`), `P1` aprovou **`121` testes (`117 PASS, 0 FAIL, 4 SKIP`)** sob `WindowsJob` (`137,77 MiB` pico).
3. **`E08-P2` (Segmentação Integral e `EOF` Exato):** validados `7.993` segmentos contíguos (`1` `HEADER_AND_OFFSETS_V55` de `11.280` B + `2.817` `TASK_ROOT` + `5.175` `TASK_SUBNODE` = `7.992` nós `ATaskTempl`), `2.817/2.817` offsets raiz exatos (`0` desalinhamentos), profundidade máxima `3` (`4` níveis: `2.817` / `2.622` / `2.197` / `356`), cobertura `100,0%`, `0` bytes residuais e manifesto estrutural `c280ed4cc41523f53dd2962da698894636d31ac3e31c05626ce1f41637a81fe8` (`0,37 s`, pico `58,44 MiB`).
4. **`E08-P3` e `E08-P4` (Piloto Determinístico A/B):** selecionadas deterministicamente `10` missões-raiz (ordinais `[0, 1, 2, 3, 4, 5, 10, 116, 782, 1320]`) e `100%` dos seus `30` descendentes (`40` registros totais, `84.962` B, `17` propriedades estruturais cobertas). A repetição independente em processo separado (`P4`) registrou **`0` divergências nas `9` dimensões** (manifesto `dfc67f900e2b6659202ef1cefc4ad45d78398e0d877beb2d57c3e7db9d4c1ed3`).
5. **`E08-P5` (Expansão Integral e Reconstruções `A` e `B`):** extraídos e convertidos `7.992` registros estruturais (`extraction_result_hash` `facfb1fa8dcf4095ea5847894e508d1803ea45ce604c1e82c6da91944b991b2d`, `converted_result_hash` `d36670edb79d1c9355b21ceeb4d464e725a31612e1ff83e733e617d9c9b237b4`), `40/40` registros do piloto idênticos na expansão (`0` divergências) e reconstruções `A` (segmentos extraídos) e `B` (IR convertida + store binário associado com revalidação estrutural completa) idênticas à fonte (`20.784.995` B, `0` diferenças, SHA-256 `2c37bd5a069747efc8924c7139a9b1dc692622000e2a62cc163ea8312ffffaf2`, `10,48 s`, pico `230,17 MiB`).

---

## 2. Contabilização Oficial e Limitações Preservadas

- **Elegibilidade e ausência de duplicidade:** contabilizados exclusivamente os `7.992` nós `ATaskTempl` individuais (`2.817` `TASK_ROOT` + `5.175` `TASK_SUBNODE`), excluindo o cabeçalho/tabela de offsets (`HEADER_AND_OFFSETS_V55`) e sem duplicar subestruturas internas embutidas (`284` horários, `389` itens pré-requisito, `154` itens fornecidos, `164` entradas de equipe, `1.347` monstros-alvo, `2.105` itens-alvo, `2.480` candidatos de recompensa / `6.701` itens, `31.968` slots de string mascarada e `39.960` slots `talk_proc` / `12.496` janelas / `16.326` opções).
- **Inventário privado acumulado:** `50.528` (`LOTE-025`) + `7.992` (`TK-03-E08`) = **`58.520`**.
- **Limitações preservadas:** referências externas `NOT_DECODED`, strings mascaradas `UNKNOWN_XOR_MASKED_UTF16LE` (zero texto proprietário extraído), semântica interna de blocos fixos e `SRV-13` (`libtask.so`) `PARTIAL`, `E08-P6` `PLANNED / NOT_AUTHORIZED_TO_IMPLEMENT`.
