# TK-03-E12 — Arquivos de domínio: extração e conversão estrutural

**Classificação:** `TK-03-E12 / PARTIAL / PRIVATE_EMPIRICAL_DOMAIN_STRUCTURAL_EXTRACTION_AND_CONVERSION_VALIDATED`
**Base:** `1a1a3be24d66c59703f71e79f82472d83a4f4bfc` (`v0.1.39-lot030-r1`)

## 1. Fontes

- `/PWServer/gamed/config/domain.data`, `30.760` B, SHA-256 `b58885a60dbda91e87d0c4fcb57b2a8a61b0516c6af262a43b5ec35b102a67df`.
- `/PWServer/gdeliveryd/domain.sev`, `1.904` B, SHA-256 `139532f38e50c4d54b6318aabf68aab06847cc362a8a57f45ecc0d1d0cf77c25`.
- `/PWServer/gamed/gs`, SHA-256 `812ced58a8be6f3578979421dddb6a7d8a95049a3ae0ee8ce1b79fca830e7c8e`, somente inspeção estática de símbolos e strings, sem achar carregador.

Nenhuma ferramenta externa foi pesquisada, baixada ou executada; nenhum outro binário foi acessado.

## 2. Resultados por fonte

| Etapa | `domain.data` | `domain.sev` |
|---|---|---|
| `P2` | `46` segmentos, `0` resíduos | `53` segmentos, `0` resíduos |
| `P3`/`P4` | `10` registros, `0` divergências | `10` registros, `0` divergências |
| `P5` | `44` registros | `51` registros |
| Reconstruções `A`/`B` | `30.760` B, `0` diferenças | `1.904` B, `0` diferenças |

`P1` comum: [especificação](../toolkit/TK03-E12-SPEC.md), `domains.py` (`0.1.0`), dois schemas, `data_converter.py` (`0.11.0`) e `test_tk12.py` (`5` testes sintéticos).

## 3. Contabilização

- `44 + 51 = 95` registros principais, com `word_1` e posições únicos dentro de cada fonte; pilotos e reconstruções não são somados de novo e não há conteúdo de registro repetido.
- Aninhados e fora da contagem: `1.398` pontos, `1.310` trincas de índices e `214` itens de lista (`domain.data`); `248` itens de lista (`domain.sev`); `21` trincas de blocos finais (`14 + 7`) e `2` palavras finais.
- Inventário privado: `60.259 + 95 = 60.354`. A unidade é o registro serializado por arquivo, não a entidade distinta: os valores `word_1` de `1` a `44` ocorrem nas duas fontes. Nada aqui afirma que sejam as mesmas entidades; se isso for comprovado depois, as entidades distintas seriam `51`.

## 4. Observações estruturais (por fonte, sem significado presumido)

- `word_1` forma a sequência `1..44` e `1..51`.
- Em `domain.data`, `44/44` registros têm `trincas = pontos − 2` e todos os índices caem dentro dos pontos; `10` a `61` pontos por registro; todos os nomes têm terminador e preenchimento com zeros.
- Nas duas fontes, todo item de lista pertence ao conjunto de `word_1` da própria fonte.

## 5. Recursos

Um processo por etapa, `WindowsJob` `25%` CPU / `512 MiB` / `900 s`. Pico observado: `148,1 MiB` (suíte completa); etapas sobre as fontes abaixo de `24 MiB`.

Interrupções por memória do hospedeiro: o `P0` foi encerrado duas vezes quando a RAM livre caiu abaixo de `1 GiB` (`1.021 MiB` e `890 MiB`) e uma sondagem do `P1` não iniciou (`657 MiB`). A execução esperou a RAM voltar; nenhum resultado dessas tentativas foi usado.

## 6. Limitações

Layout inferido, não comprovado por código de carregamento; suporte restrito aos arquivos autorizados (não há campo de versão). Significados e relações `NOT_DECODED`; `P6` não autorizado. Os testes de schema verificam conformidade com o contrato do próprio projeto.
