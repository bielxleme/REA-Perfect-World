# Saves históricos

Documentos `rea.save` gravados por versões publicadas, guardados byte a byte como regressão de compatibilidade (LOTE055-B-R3, `SRC-118`). **Não reformatar nem regerar com o código atual:** o valor deles é terem saído do programa antigo.

| Arquivo | Produtor | Versão | Tamanho | SHA-256 |
|---|---|---|---|---|
| `lot055a-attack-gave-up.json` | `Rea.ClientHost` de `be95d5b` (`v0.1.82-lot055a`), compilado fora do repositório com o SDK 10.0.405 | save `0.15.0`, cenário `0.16.0` | 23.508 bytes, uma linha, sem quebra no fim | `a1e27d7700cd558630cb94c08ff4eb63f85194049d7d405534eacdf383231831` |

É o conteúdo da coluna `payload`; o hash é o mesmo que o host gravou na coluna `sha256`. O arquivo SQLite em volta não foi guardado. Dados só sintéticos: sem nome de pessoa, e-mail, caminho local ou conteúdo de terceiros.

## Receita

1. Cenário: `valid/travel-fight.json` com `commands` vazio e `ticks` 0, mais a superfície `x 500000–1900000`, `y 3650000–4150000`, `axis none`, `h0 = h1 = 411000`; `hero` em `(1000000, 3500000)`, `slime-a` em `(1500000, 800000)` com `profile: reactive` e `patrol: 0`, `friend` em `(6500000, 2300000)`.
2. Pedidos ao host, com esse cenário e um arquivo de saves novo:

```json
{"op":"advance","from":0,"ticks":1,"commands":[{"at":0,"type":"target","entity":"hero","target":"slime-a"},{"at":0,"type":"attack","entity":"hero","attack":"slash"}]}
{"op":"advance","from":1,"ticks":8,"commands":[]}
{"op":"save","slot":"s"}
```

O ataque desiste no tick 1 (`disengaged`, `unreachable`) porque o LOTE055-A não saía da beira.

## Segundo caso, sem arquivo próprio

Com `{"at":0,"type":"jump","entity":"hero"}` no pedido do tick 1, o mesmo host gravou 23.555 bytes, SHA-256 `6419ec5d52940a08d3bf90840b17f0b9db6f01762a17b00f5286476718997938`. Só mudam o comando a mais e três campos do herói; `EarlierSaveTests` monta o documento a partir do primeiro e confere esse hash antes de usá-lo. Hoje esse salto seria recusado no meio da reprodução.
