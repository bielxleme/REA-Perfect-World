# TK-03-E07 — AI Policy (`aipolicy.data` v0): especificação estática, extração e conversão estrutural privada (`P0..P5`)

**Estado proposto pós-`E07-P5`:** `PARTIAL / PRIVATE_STRUCTURAL_AIPOLICY_EXTRACTION_AND_CONVERSION_VALIDATED`
**Próxima subetapa (`E07-P6`):** `PLANNED / NOT_AUTHORIZED_TO_IMPLEMENT`

---

## 1. Baseline, Fontes e Escopo Executado (`P0..P5`)
- **Baseline:** branch `main`, commit `98461abf4f4b835736d997b084d8cac9efb22576`, tag `v0.1.32-lot024`, working tree inicialmente limpa, inventário privado anterior `47.152`, `111` fórmulas oficiais (`63` asserções) e `111` testes na baseline (`107 PASS, 0 FAIL, 4 SKIP`).
- **Fontes privadas verificadas (somente leitura, SHA-256 idêntico antes e depois de cada etapa):**
  - `/PWServer/gamed/config/aipolicy.data`: `231.898` B, SHA-256 `e4a0d4eabf6a9b02dfae1567978d37562d62ebc2055a5f36047989d7b487d3d6`;
  - `/PWServer/gamed/gs` (utilizado apenas em `P1` para recuperação estática ELF32/DWARF2/IA-32 de `policy.cpp`, pois os relatórios existentes de `LAB-005F`, `LAB-006D07` e `TK-03-PREPARATION` documentavam apenas `version = 0` e `293` políticas sem o layout serializado): `135.643.138` B, SHA-256 `812ced58a8be6f3578979421dddb6a7d8a95049a3ae0ee8ce1b79fca830e7c8e`.
- **Guarda de RAM no `P0 → P1`:** na primeira tentativa de `P1`, a guarda preventiva do `WindowsJob` pausou antes de abrir `gs` por RAM livre `1.983,7 MiB < 2.048,0 MiB` (checkpoint `d737807813357f34d77de6f7d4d493d1b4374b16244d67782e0947f496d11c45`); após liberação de memória no host (`>= 2,8–3,6 GiB` livres), `P1..P5` foram concluídas sequencialmente com sucesso.

---

## 2. Especificação Estrutural e Contratos Sintéticos (`P1`)
- Recuperados de `policy.cpp` e `policy_loader.cpp` o cabeçalho `HEADER_V0` (`8` B), `AIPOLICY_POLICY` (`12` B), `AIPOLICY_TRIGGER` (`139` B + árvore binária recursiva `ReadConditonTree` + `4` B `iNumOperation`) e `AIPOLICY_OPERATION` (`iType` `0..14` + parâmetros específicos por versão de gatilho `0`/`1`, incluindo `8` B com `3` B de alinhamento em `O_ACTIVE_CONTROLLER` v1, + `_s_target` `0..7`), documentados em [TK03-E07-SPEC.md](../toolkit/TK03-E07-SPEC.md).
- Implementados [aipolicy-catalog-0.1.json](../toolkit/schemas/aipolicy-catalog-0.1.json), [aipolicy.py](../toolkit/extraction/aipolicy.py), suporte `aipolicy_catalog` em [data_converter.py](../toolkit/conversion/data_converter.py) (`v0.6.0`) e `5` métodos sintéticos abrangentes em [test_tk07.py](../toolkit/tests/test_tk07.py), aprovando a suíte completa (`116` testes: `112 PASS, 0 FAIL, 4 SKIP`) antes da abertura real de `aipolicy.data` em `P2`.

---

## 3. Segmentação (`P2`), Piloto A/B (`P3`/`P4`), Expansão (`P5`) e Contabilização
- **`E07-P2` (`PASSED`, `0,0231 s`):** confirmados naturalmente `uVersion = 0`, `293` políticas-raiz (`6` sem gatilhos), `1.022` gatilhos (`100%` `uVersion = 1`, `1.153` nós embutidos de árvores de condição em `8` tipos), `2.061` ações (`13` tipos de operação, `6` tipos de alvo), totalizando `3.377` segmentos (`3.376` registros estruturais), cobertura de `100,0%`, cursor final `231.898` e `0` bytes residuais (`structural_manifest_sha256 = 03ea600d97caceff6f9cfd3a2b407f4ab44e24f9d2fe2d874926f4b0a1d37e04`).
- **`E07-P3` / `E07-P4` (`PASSED`, `0` divergências em `9` dimensões):** amostra determinística de `10` políticas-raiz (`[1, 34, 54, 84, 90, 119, 148, 966, 1466, 2491]`) com todos os seus descendentes (`201` registros = `10` políticas + `67` gatilhos + `124` ações; `14.433` B; `32` features estruturais cobrindo `100%` dos tipos de condição, ação e alvo presentes), manifesto `712a0f296235e71d057acb710f52b9c9059f66851fa9a3d44f2064bd5b836dac` e reconstruções `A`/`B` `30938758766a9ce61d50ce39067ab37eef15ff101c5a38477f04da789fe7df23`.
- **`E07-P5` (`PASSED`, `0,9473 s`):** `3.376` registros estruturais extraídos, convertidos e validados contra schema (`0` IDs duplicados; `201/201` registros do piloto revalidados na expansão com `0` divergências); reconstruções integrais `A` (segmentos extraídos) e `B` (IR convertida + store binário associado, sem consultar a fonte) com **`231.898` B, `0` diferenças byte a byte** e SHA-256 `e4a0d4eabf6a9b02dfae1567978d37562d62ebc2055a5f36047989d7b487d3d6`; checkpoint privado `0c97e65e89f5bd0e748ecdec4a6498ab69a0eae9d95c6544972a154b9e45637c`.
- **Contabilização separada e inventário oficial (compatível com `E02..E06`):**
  - Políticas-raiz (`AIPOLICY_POLICY`): **`293`**
  - Registros subordinados: **`3.083`** (`1.022` `AIPOLICY_TRIGGER` + `2.061` `AIPOLICY_OPERATION`; os `1.153` nós de árvore de condições permanecem embutidos nos gatilhos, não sendo duplicados na contagem)
  - Total adicionado ao inventário privado: **`3.376`** (`47.152 + 3.376 = 50.528`).

---

## 4. Recursos (`WindowsJob`: `25%` CPU, `512 MiB` RAM, `900 s`) e Limitações
- **Consumo observado:** `P1` estático em `gs` até `1,98 s` / `72,38 MiB`; suíte sintética `21,07 s` / `137,51 MiB`; `P2` `0,48 s` / `23,09 MiB`; `P3` `0,47 s` / `23,37 MiB`; `P4` `0,63 s` / `22,99 MiB`; `P5` `1,38 s` / **`37,30 MiB`**.
- **Limitações mantidas:** referências externas (`NOT_DECODED`), `szName[128]` e `O_TALK_TEXT` (`encoding = UNKNOWN`), unidades temporais brutas, `V05..V09 NOT_TESTED` e `E07-P6` em `PLANNED / NOT_AUTHORIZED_TO_IMPLEMENT` (ver [TK-03-E07-P6-PRELIMINARY-PLAN.md](TK-03-E07-P6-PRELIMINARY-PLAN.md)).
