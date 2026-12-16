# TK-03-E12 — Especificação Estrutural `domain.data` e `domain.sev`

**Estado:** `PARTIAL / STRUCTURAL_LAYOUT_EMPIRICALLY_INFERRED_AND_VALIDATED`
**Origem do layout:** análise dos próprios bytes autorizados. A inspeção estática de `/PWServer/gamed/gs` não encontrou carregador nem nome de arquivo para nenhuma das duas fontes (há apenas a estrutura de rede `GNET::GTerritoryDetail`, que não foi usada como layout de arquivo). `gdeliveryd` e o cliente não foram analisados. Este nível de evidência é inferior ao dos layouts recuperados de um carregador.

Todos os inteiros são `LE` de `4` B, lidos com sinal; as contagens são sem sinal. Os nomes `word_N`, `pair`, `list` e `triple` descrevem apenas posição e forma, sem significado funcional.

## 1. `domain.data`

Cabeçalho (`8` B): assinatura `MOXB`, contagem de registros.

| Ordem | Campo do registro | Tamanho em disco |
|---:|---|---|
| 1 | `name` (buffer observado como `UTF-16LE` terminado em zero) | `32` B |
| 2 | `word_1`, `word_2`, `word_3` | `12` B |
| 3 | `pair` | `8` B |
| 4 | `point_count` + pontos | `4 + 8 × n` B |
| 5 | `index_triple_count` + trincas | `4 + 12 × t` B |
| 6 | `list_count` + lista | `4 + 4 × k` B |

## 2. `domain.sev`

Cabeçalho (`4` B): contagem de registros. Cada registro: `word_1`, `word_2`, `word_3` (`12` B), `list_count` + lista (`4 + 4 × k` B).

## 3. Bloco final (comum às duas formas)

Após o último registro: `triple_count`, `triple_count × 3` inteiros e uma palavra final (`8 + 12 × m` B), terminando exatamente no `EOF`. É parte do arquivo, não um registro.

## 4. Unidade de registro

Conta como registro principal cada entrada abrangida pela contagem do cabeçalho e que tem seu próprio `word_1`. Pontos, trincas, itens de lista, trincas do bloco final e a palavra final são estruturas aninhadas ou de arquivo e não são contados.

## 5. Fronteiras preservadas

- Nenhuma das fontes tem campo de versão: o suporte fica preso ao tamanho e ao SHA-256 autorizados.
- O toolkit exige assinatura (em `domain.data`), contagens declaradas e aninhadas e `EOF` exato.
- O buffer de nome é preservado inteiro em `raw_hex`; `text` só é exposto quando há terminador e preenchimento com zeros.
- Relações entre as duas fontes e com outros arquivos permanecem `NOT_DECODED`.
- A reconstrução `A` usa os trechos preservados; a `B` sintetiza os bytes a partir do IR convertido e do bloco final decodificado, com a assinatura fixada no código.
- Os validadores de [domain-data-catalog-0.1.json](schemas/domain-data-catalog-0.1.json) e [domain-sev-catalog-0.1.json](schemas/domain-sev-catalog-0.1.json) interpretam o subconjunto de JSON Schema usado; são testes de conformidade contratual, não validação independente de schema.
