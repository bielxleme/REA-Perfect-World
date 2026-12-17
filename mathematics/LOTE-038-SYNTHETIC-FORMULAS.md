# LOTE-038 — Fórmulas sintéticas do Core B2 (`rea.synthetic.basic 1.0.0`)

**Fonte:** `SRC-043` (autorização do proprietário, 17/12/2026). **Estado:** `EXPERIMENTAL`.

Estas fórmulas são **sintéticas**: foram escritas para exercitar o Core B2 e não reproduzem nem aproximam fórmulas do Perfect World. Não alteram o catálogo oficial de 111 fórmulas nem as expressões do [LOTE-009](LOTE-009-EXPERIMENTAL-EXPRESSIONS.md). Implementação: [`Formulas.cs`](../game/src/Rea.Core/Rpg/Formulas.cs); conferência independente em Python: [`validate_contracts.py`](../game/tools/validate_contracts.py).

## Regras de cálculo

- Aritmética inteira exata (`BigInteger`), sem ponto flutuante. Divisões usam `ROUND_HALF_UP` sobre numerador natural.
- O motor converte os resultados para `Int64` com verificação; o que não cabe recusa a entrada com `NUMERIC_OVERFLOW` (nunca satura nem arredonda).
- Nível e XP não têm teto artificial: são `BigInteger` e escritos como texto decimal nos contratos `0.2.0`.
- Um conjunto publicado não muda; correção cria nova versão (`FormulaCatalog`).

## Conjunto `rea.synthetic.basic 1.0.0`

`L` = nível; atributos efetivos = base + bônus dos itens equipados.

| ID | Grandeza | Expressão |
|---|---|---|
| L038-F01 | XP total para o nível `L` | `100 × (L − 1)³` |
| L038-F02 | Nível para a XP `X` | `⌊∛⌊X / 100⌋⌋ + 1` |
| L038-F03 | Vida máxima | `50 + 10 × VIT + 5 × (L − 1)` |
| L038-F04 | Energia máxima | `20 + 5 × INT + 2 × (L − 1)` |
| L038-F05 | Ataque | `2 × FOR + AGI + (L − 1) + ataque dos itens` |
| L038-F06 | Defesa | `VIT + AGI + defesa dos itens` |
| L038-F07 | Dano (sorteio `r` em `[0, 20]`, poder em %) | `max(1, ROUND_HALF_UP(ataque × poder × (90 + r) / (100 × (100 + defesa))))` |
| L038-F08 | Cura (poder em %) | `ROUND_HALF_UP((2 × INT + (L − 1)) × poder / 100)` |
| L038-F09 | Recompensa de XP | recompensa-base da criatura |

Regras de jogo associadas, também `EXPERIMENTAL`: ataque básico com poder `100` e alcance `1` (Chebyshev); subir de nível restaura vida e energia ao novo máximo; equipar ou remover reduz vida e energia que passem do máximo; consumível restaura até o máximo.

## Limites conhecidos

- Com estas fórmulas, a vida máxima passa de `Int64` a partir de `L ≈ 1,84 × 10¹⁸`; o cenário é então recusado com `NUMERIC_OVERFLOW`. O motor aceita níveis acima de `Int64` com outro conjunto de fórmulas (teste `Level_has_no_artificial_ceiling_with_a_plugged_formula_set`).
- Não há validação de equilíbrio, curva de dificuldade nem comparação com o jogo original.
