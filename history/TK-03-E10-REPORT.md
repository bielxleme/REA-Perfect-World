# TK-03-E10 — Trajetórias: extração e conversão estrutural (`path.sev` v1)

**Classificação:** `TK-03-E10 / PARTIAL / PRIVATE_STRUCTURAL_PATHS_V1_EXTRACTION_AND_CONVERSION_VALIDATED`
**Base:** `e1cd9cd0848a5e54e9416566768e1b27ca624bdf` (`v0.1.35-lot027`)

## 1. Fontes

- `/PWServer/gamed/config/world/path.sev`, `200.384` B, SHA-256 `64f4c519a3e78978db0c6d222c3ce85c5fec624e7203cd14e2c29e91a89e77a4` (cópia privada da recuperação seletiva).
- `/PWServer/gamed/gs`, SHA-256 `812ced58a8be6f3578979421dddb6a7d8a95049a3ae0ee8ce1b79fca830e7c8e`, somente inspeção estática, indispensável porque não havia layout documentado no projeto.

Não foi feita busca por editores ou leitores externos de `path.sev`, nem baixada ou executada ferramenta externa.

## 2. Etapas

1. `P0`: baseline, integridade e recursos.
2. `P1`: layout recuperado ([especificação](../toolkit/TK03-E10-SPEC.md)), `paths.py` (`0.1.0`), schema, `data_converter.py` (`0.9.0`) e `test_tk10.py` (`5` testes sintéticos).
3. `P2`: `228` segmentos (cabeçalho + `227` trajetórias), `EOF` exato, `0` resíduos.
4. `P3`/`P4`: piloto de `10` trajetórias completas em processos separados, `0` divergências em `9` dimensões.
5. `P5`: `227` registros, reconstruções `A` (trechos preservados) e `B` (somente IR convertido) de `200.384` B com `0` diferenças; `10/10` registros do piloto revalidados.

## 3. Contabilização

- `227` registros `PATH`, com identificadores e posições únicos.
- Aninhados e fora da contagem: `3.385` pontos de controle e `3.158` segmentos.
- Inventário privado: `59.569 + 227 = 59.796`.
- Observações estruturais: todas as curvas têm versão `3`; nenhuma declara sucessor (`next_global_id < 0`); de `2` a `144` pontos por trajetória; nenhum valor não finito entre `42.416` `float32`.

## 4. Recursos

Um processo por etapa, `WindowsJob` `25%` CPU / `512 MiB` / `900 s`. Pico observado: `161,23 MiB` nas verificações finais, que incluem a suíte completa (`19 s`); etapas `P0..P5` abaixo de `52 MiB` e `2 s` cada. Memória livre mínima: `2,3 GiB`.

## 5. Limitações

Unidades, eixos e interpolação não presumidos; relações externas `NOT_DECODED`; movimentação `NOT_TESTED`; `P6` não autorizado. Os testes de schema verificam conformidade com o contrato do próprio projeto.
