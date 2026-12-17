# LOTE-040 — Fórmulas, métricas e indicadores do Simulation Lab (`0.0.1-D`)

**Fonte:** `SRC-045` (autorização do proprietário, 17/12/2026). **Estado:** `EXPERIMENTAL`.

Tudo aqui é **sintético**: serve para exercitar o Simulation Lab e não reproduz nem aproxima fórmulas do Perfect World. Nenhum resultado é declaração de equilíbrio. O catálogo oficial de 111 fórmulas, as expressões do [LOTE-009](LOTE-009-EXPERIMENTAL-EXPRESSIONS.md) e o conjunto [`rea.synthetic.basic 1.0.0`](LOTE-038-SYNTHETIC-FORMULAS.md) não mudam. Implementação: [`Formulas.cs`](../game/src/Rea.SimLab/Formulas.cs) e [`Report.cs`](../game/src/Rea.SimLab/Report.cs); conferência independente em Python: [`validate_simlab.py`](../game/tools/validate_simlab.py).

## 1. Regras de cálculo

- Inteiros exatos (`BigInteger` no C#, `int` no Python); nenhum valor passa por ponto flutuante.
- `ROUND_HALF_UP` com sinal: o módulo é arredondado e o sinal reaplicado (`−0,5 → −1`); zero nunca sai como `-0`.
- Razões são escritas como fração reduzida (`numerator`/`denominator`, denominador positivo) mais um decimal de 6 casas derivado dela.
- Um conjunto publicado não muda: correção cria versão nova.

## 2. Conjunto `rea.simlab.parametric 0.1.0`

Mesma forma de `rea.synthetic.basic 1.0.0`, com os coeficientes como parâmetros. **Com os valores padrão, o resultado é idêntico ao do conjunto básico** (comparação em 3.200 níveis, 20.300 valores de XP e todos os sorteios de uma grade de ataque e defesa, e 40 rodadas inteiras com os mesmos comandos).

| ID | Grandeza | Expressão |
|---|---|---|
| L040-F01 | XP total para o nível `L` | `xpScale × (L − 1)^xpExponent` |
| L040-F02 | Nível para a XP `X` | `⌊ᵏ√⌊X / xpScale⌋⌋ + 1`, `k = xpExponent`, raiz inteira exata por busca binária |
| L040-F03 | Vida máxima | `healthBase + healthPerVitality × VIT + healthPerLevel × (L − 1)` |
| L040-F04 | Energia máxima | `energyBase + energyPerIntellect × INT + energyPerLevel × (L − 1)` |
| L040-F05 | Ataque | `attackPerStrength × FOR + attackPerAgility × AGI + attackPerLevel × (L − 1) + ataque dos itens` |
| L040-F06 | Defesa | `defensePerVitality × VIT + defensePerAgility × AGI + defesa dos itens` |
| L040-F07 | Dano, sorteio `r ∈ [0, rollRange)` | `max(1, ROUND_HALF_UP(ataque × poder × (damageBase + r) / (100 × (mitigation + defesa))))` |
| L040-F08 | Cura | `ROUND_HALF_UP((healPerIntellect × INT + healPerLevel × (L − 1)) × poder / 100)` |
| L040-F09 | Recompensa | `ROUND_HALF_UP(base × rewardPercent / 100)` |

| Parâmetro | Padrão | Faixa | Parâmetro | Padrão | Faixa |
|---|---|---|---|---|---|
| `xpScale` | 100 | 1–10⁹ | `attackPerAgility` | 1 | 0–10⁶ |
| `xpExponent` | 3 | 1–6 | `attackPerLevel` | 1 | 0–10⁶ |
| `healthBase` | 50 | 1–10⁹ | `defensePerVitality` | 1 | 0–10⁶ |
| `healthPerVitality` | 10 | 0–10⁶ | `defensePerAgility` | 1 | 0–10⁶ |
| `healthPerLevel` | 5 | 0–10⁶ | `damageBase` | 90 | 0–10⁶ |
| `energyBase` | 20 | 0–10⁹ | `rollRange` | 21 | 1–1000 |
| `energyPerIntellect` | 5 | 0–10⁶ | `mitigation` | 100 | 1–10⁹ |
| `energyPerLevel` | 2 | 0–10⁶ | `healPerIntellect` | 2 | 0–10⁶ |
| `attackPerStrength` | 2 | 0–10⁶ | `healPerLevel` | 1 | 0–10⁶ |
| | | | `rewardPercent` | 100 | 0–10⁶ |

Identidade de uma variante: `id`, `version` e `parametersSha256` = SHA-256 de `nome=valor\n` de todos os parâmetros, na ordem da tabela.

## 3. Sementes, política e rodadas

| ID | Item | Definição |
|---|---|---|
| L040-S01 | Semente da rodada `i` | `(SplitMix64(semente do experimento)` no `(i+1)`-ésimo valor`) >> 1`; as mesmas sementes em todas as variantes (comparação pareada) |
| L040-S02 | Política `rea.simlab.greedy 0.1.0` | sem sorteio próprio; age a entidade viva de índice `tick mod vivos`; prioridades: equipar slot vazio → curar abaixo de 40% → alvo mais próximo → habilidade de dano de maior poder ao alcance → ataque → passo em direção ao alvo |
| L040-S03 | Fim da rodada | um lado sem ninguém vivo (`character`/`creature`), `maxTicks` atingido (`timeout`) ou comando recusado pelo Core (`rejected`, com o código) |
| L040-S04 | Golpe que derruba de vida cheia | `Damaged` com vida final 0 num alvo ainda não atingido na rodada |

## 4. Métricas (por variante)

| ID | Métrica | Definição |
|---|---|---|
| L040-M01 | Permilagem | `ROUND_HALF_UP(contagem × 1000 / total)`; 0 se o total é 0 |
| L040-M02 | Percentil `p` | posto mais próximo: elemento `⌈p × n / 100⌉` da lista ordenada (1-indexado) |
| L040-M03 | Média | `Σx / n`, fração exata |
| L040-M04 | Variância (população) | `(n × Σx² − (Σx)²) / n²`, fração exata |
| L040-M05 | Histograma de ticks | 10 faixas de largura `⌈(maxTicks + 1) / 10⌉` |
| L040-M06 | Faixas de golpe | `hitBuckets[b]` conta golpes com `bitLength(dano) = b` (potências de 2) |
| L040-M07 | Dispersão de golpe | `⌊maior golpe / menor golpe⌋` |
| L040-M08 | Folga numérica | `63 − bitLength(maior valor observado)` (vida, energia, ataque, defesa, XP, nível, golpe) |
| L040-M09 | Divergência pareada | rodadas cuja vitória difere da variante 0 com a mesma semente; deltas de vitória, ticks médios e dano esperado |

## 5. Análises exatas (sem sorteio)

| ID | Análise | Definição |
|---|---|---|
| L040-A01 | Tabela por nível | XP, vida, energia, ataque e defesa brutos do atacante nu e equipado (primeiro item de cada slot do inventário cujo nível o permita) |
| L040-A02 | Progressão | por nível `1..P`: XP, XP até o próximo, recompensa do defensor e abates `⌈próximo / recompensa⌉` |
| L040-A03 | Limite Int64 | maior `L ≤ 2⁴⁰⁹⁶` com os valores do atacante equipado em `Int64`; nulo se não houver limite até lá |
| L040-A04 | Limite do contrato | maior `L` com `XP(L) ≤ 10¹⁰⁰⁰ − 1` (texto de até 1.000 dígitos) |
| L040-A05 | Ida e volta | para os níveis analisados, `LevelFor(XP(L)) = L` e `LevelFor(XP(L) − 1) = L − 1` |
| L040-A06 | Dano esperado | distribuição exata sobre os `rollRange` sorteios: mínimo, máximo, média, golpes para derrubar |

A busca dos limites supõe valores monótonos no nível, o que vale para os conjuntos atuais (coeficientes não negativos). Com `rea.synthetic.basic`: limite Int64 em `L = 1.844.674.407.370.955.140` (vida `50 + 60 + 5(L − 1)` do herói equipado); limite do contrato em `L ≈ 4,64 × 10³³²`.

## 6. Indicadores configuráveis

Valores inteiros comparados com limiares do experimento; `FLAGGED` sinaliza um caso para investigar, **não** um veredito de equilíbrio.

| ID | Indicador | Sinaliza quando |
|---|---|---|
| L040-I01 | `characterWinPermille` | fora de `[min, max]` |
| L040-I02 | `timeoutPermille` | acima do máximo |
| L040-I03 | `oneShotPermille` (sobre derrotas) | acima do máximo |
| L040-I04 | `hitSpread` | acima do máximo |
| L040-I05 | `headroomBits` | abaixo do mínimo |
| L040-I06 | `rejected` | acima do máximo |
| L040-I07 | `divergencePermille` (variantes ≥ 1) | acima do máximo |
