# TK-03-E11 — Regiões e Territórios: extração e conversão estrutural

**Classificação:** `TK-03-E11 / PARTIAL / PRIVATE_STRUCTURAL_PRECINCTS_V6_AND_REGIONS_V5_EXTRACTION_AND_CONVERSION_VALIDATED`
**Base:** `cfd2f6016ccf9e5482bce58a506402f5618d390a` (`v0.1.36-lot028`)

## 1. Fontes

- `/PWServer/gamed/config/world/precinct.sev`, `82.120` B, SHA-256 `1c79b1e3cd2d67d6dc6bdf7c0240188b142b6f772afb585ffd44801a95ee7590`.
- `/PWServer/gamed/config/world/region.sev`, `12.676` B, SHA-256 `08929c036929ae48875963bd51dcdf77351fed4fa5b75af0f01992f1500b55e5`.
- `/PWServer/gamed/gs`, SHA-256 `812ced58a8be6f3578979421dddb6a7d8a95049a3ae0ee8ce1b79fca830e7c8e`, somente inspeção estática, indispensável porque não havia layout documentado.

Nenhuma ferramenta externa foi pesquisada, baixada ou executada.

## 2. Resultados por fonte

| Etapa | `precinct.sev` | `region.sev` |
|---|---|---|
| `P2` | `366` segmentos, `0` resíduos | `99` segmentos, `0` resíduos |
| `P3`/`P4` | `10` registros, `0` divergências | `10` registros, `0` divergências |
| `P5` | `365` registros | `98` registros (`67` regiões, `31` caixas) |
| Reconstruções `A`/`B` | `82.120` B, `0` diferenças | `12.676` B, `0` diferenças |

`P1` comum: [especificação](../toolkit/TK03-E11-SPEC.md), `territories.py` (`0.1.0`), dois schemas, `data_converter.py` (`0.10.0`) e `test_tk11.py` (`5` testes sintéticos).

## 3. Contabilização

- `365 + 98 = 463` registros, com identificadores e posições únicos.
- Aninhados e fora da contagem: `5.869` vértices de recintos e `876` de regiões.
- Inventário privado: `59.796 + 463 = 60.259`.
- Observações estruturais: recintos com `4` a `111` vértices, `52` valores distintos de `domain_id` e `5` de `priority`; regiões com `5` a `62` vértices; `25` valores distintos de `instance_id` nas caixas; nenhum `float32` não finito.

## 4. Recursos

Um processo por etapa, `WindowsJob` `25%` CPU / `512 MiB` / `900 s`. Pico observado: `160,72 MiB` nas verificações finais, que incluem a suíte completa. A execução pausou duas vezes por RAM livre abaixo de `2 GiB` (`294 MiB` antes de processar as fontes; `1,1 GiB` antes dos testes) e foi retomada quando a memória voltou. Nenhuma etapa rodou abaixo do limite.

Ressalva de regressão: o teste anterior `test_safe_active_pause_and_recovery_requires_explicit_resume` (`test_tk01`, processador em lote) falhou de forma intermitente durante as verificações finais (`FAILED` em vez de `COMPLETED` após a retomada). Ele não usa o código do E11, não foi reproduzido em `40` execuções isoladas e a causa é `UNVERIFIED`; nenhum teste foi alterado. A contagem `132 PASS` refere-se à execução limpa usada na consolidação.

## 5. Limitações

Unidades, orientação e regras territoriais não presumidas; relações `NOT_DECODED`; `P6` não autorizado. Os testes de schema verificam conformidade com o contrato do próprio projeto.
