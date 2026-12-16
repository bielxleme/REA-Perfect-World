# TK-03-E09 — Extra Drops: extração e conversão estrutural (`extra_drops.sev` v1)

**Classificação:** `TK-03-E09 / PARTIAL / PRIVATE_STRUCTURAL_EXTRA_DROPS_V1_EXTRACTION_AND_CONVERSION_VALIDATED`
**Base:** `d9cdfec2ea41e1540c6713d395098f4aca2bbebc` (`v0.1.34-lot026`)

## 1. Fontes

- `/PWServer/gamed/config/extra_drops.sev`, `39.352` B, SHA-256 `d1035f273e6f1998d96a1fb131ee12c7ed63f3c9cda57c055d0cbff5a063a768` (cópia privada da recuperação seletiva; hash igual ao registrado no LAB-005F).
- `/PWServer/gamed/gs`, SHA-256 `812ced58a8be6f3578979421dddb6a7d8a95049a3ae0ee8ce1b79fca830e7c8e`, somente inspeção estática, indispensável porque não havia layout documentado.

## 2. Etapas

1. `P0`: baseline, integridade e recursos.
2. `P1`: layout recuperado ([especificação](../toolkit/TK03-E09-SPEC.md)), `extradrops.py` (`0.1.0`), schema, `data_converter.py` (`0.8.0`) e `test_tk09.py` (`5` testes sintéticos).
3. `P2`: `16` segmentos (cabeçalho + `15` tabelas), `EOF` exato, `0` resíduos.
4. `P3`/`P4`: piloto de `10` tabelas completas (`649` registros) em processos separados, `0` divergências em `9` dimensões.
5. `P5`: `1.049` registros, reconstruções `A` e `B` de `39.352` B com `0` diferenças; `649/649` registros do piloto revalidados.

## 3. Contabilização

- `15` `DROP_TABLE` + `1.034` `DROP_ENTRY` = `1.049` registros, com identificadores e posições únicos.
- Fora da contagem: cabeçalho, `1.526` valores de ID de monstro (todos distintos), `2.806` posições vazias e `120` probabilidades de quantidade.
- Inventário privado: `58.520 + 1.049 = 59.569`.
- Observação estrutural: as `15` tabelas têm `type = 2`; nenhuma probabilidade é não finita.

## 4. Recursos

Um processo por etapa, `WindowsJob` `25%` CPU / `512 MiB` / `900 s`. Pico observado: `155,42 MiB` na suíte completa (`23 s`); etapas `P0..P5` abaixo de `48 MiB` e `2 s` cada.

## 5. Limitações

Referências externas `NOT_DECODED`, nomes `UNKNOWN`, comportamento de drop `NOT_TESTED`, `P6` não autorizado. Os testes de schema verificam conformidade com o contrato do próprio projeto.
