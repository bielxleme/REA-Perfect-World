# LOTE-038 — B2: regras sintéticas `0.0.1-B` e subcheckpoint corretivo

**Estado:** `IMPLEMENTED / VERIFIED_WITH_CAVEATS`, somente com dados sintéticos.
**Versão documental:** `v0.1.51-lot038` (base: `v0.1.50-lot037`, `fb4850e`).
**Fonte:** SRC-043 (autorização do proprietário, 17/12/2026; execução local).

## 1. Decisões do proprietário

| ID | Decisão `APPROVED` | Cumprimento |
|---|---|---|
| D38-01 | Autorizar o B2 sobre a baseline local `v0.1.50-lot037` | seções 4–5 |
| D38-02 | Subcheckpoint corretivo antes das funcionalidades: inteiros exatos no C# e no validador Python; revisão do `contained.py`; preservar os schemas e resultados `0.1.0` | seção 2 |
| D38-03 | Reavaliar o GameLattice isoladamente (GOV-005), sem adotá-lo como dependência sem aprovação específica | seção 3 |
| D38-04 | B2: personagem, atributos, criatura, recursos, alvo, habilidades, dano, defesa, itens, equipamentos, XP e nível; fórmulas plugáveis, versionadas, `EXPERIMENTAL`; nível sem teto artificial com `Int64` verificado e `BigInteger`; contratos `0.2.0` | seções 4–5 |
| D38-05 | Preparar o estado determinístico para a persistência (B3) e o Simulation Lab (B4), sem implementá-los | seção 4 |
| D38-06 | Somente dados sintéticos; preservar toolkit, perfil Econômico, gates e restrições da Frente A; commit e tag anotada, sem push | seção 8 |

## 2. Subcheckpoint corretivo

### 2.1 Inteiros

**Falha encontrada.** O C# lia inteiros com `TryGetDecimal`, que guarda no máximo 28 casas decimais: `5.00000000000000000000000000000000000000000000000001` virava `5` e era aceito (o teste `Decimal_would_have_rounded_a_high_precision_fraction` reproduz o arredondamento). O validador Python usava `json.loads` com `float`, que arredonda da mesma forma e transforma `1e-400` em `0.0`.

**Correção.** Nos dois lados o número é lido do texto JSON, sem `decimal`, `double` ou `float`:

- C#: `ExactInteger.TryParse` (`game/src/Rea.Contracts/JsonRead.cs`) separa dígitos e expoente, remove zeros nas pontas e só constrói o valor se ele couber no limite. Leitura comum aos contratos `0.1.0` e `0.2.0`.
- Python: `exact_number` (`validate_contracts.py`, implementação própria e independente) devolve `int` quando o valor é integral, `Fraction` quando não é, e `±inf` acima de 400 dígitos; `jsonschema` recusa os dois últimos pelo tipo `integer`.
- Valores integrais continuam aceitos, como pede o JSON Schema: `1.0`, `10e-1`, `0.5E1`, `9223372036854775807.000`.
- Expoentes com mais de 15 dígitos são decididos sem calcular `10^e`: nenhum documento de 1 MiB os compensa.

Fixtures novas `0.1.0` (as 25 anteriores ficaram byte a byte iguais): 4 válidas (`seed-int64-max`, `seed-int64-max-integral-fraction`, `integral-exponent`, `integral-exponent-upper`) e 9 recusadas com `SCHEMA` (frações de 28 e 50 casas, `1e-400`, `1e400`, `1e99999999999999999999`, `Int64` + 0,5, `Int64` + 1 em decimal e em notação científica, 5.001 dígitos).

### 2.2 `game/tools/contained.py`

| Revisão | Antes | Depois |
|---|---|---|
| Encerramento | resultado de `terminate_and_confirm` ignorado; job fechado sem conferir se ficou vazio; falha virava exceção crua | todo encerramento é comprovado (job vazio) ou vira `BLOCKED`; em aborto, o fim é comprovado antes de propagar o motivo; netos sobreviventes são contados (`leftover_processes`) |
| Leitura das saídas | exceção na thread de leitura engolida; saída ausente virava `""`; `join(10)` sem conferência; texto com substituição de caracteres | erro de leitura, pipe ainda aberto ou estouro bloqueiam a etapa; saída devolvida em bytes, sem substituição |
| Limites do perfil | memória do supervisor não medida; saída ilimitada guardada no supervisor; filho não conferido dentro do job; falha ao ler a RAM livre virava exceção não tratada | pico do job + pico do supervisor conferido contra 512 MiB; saída limitada a 8 MiB por fluxo; `IsProcessInJob` conferido; falha de leitura de RAM vira `BLOCKED` |

Perfil inalterado: CPU 25%, job 480 MiB, total 512 MiB, 8 processos, 900 s, pisos de 2.048/1.024 MiB. Testes: `game/tools/test_contained.py` (14 casos com processos reais em job reduzido).

**Achado do teste:** o contador `PeakJobMemoryUsed` do Windows inclui o pedido recusado. Um filho que tenta 200 MiB num job de 64 MiB recebe `MemoryError` (o limite funciona), mas o pico reportado é ~207 MiB. Os picos registrados são, portanto, conservadores; a contenção é provada pela recusa, não pelo pico.

## 3. GameLattice — reavaliação GOV-005

Fontes: página do pacote no NuGet e repositório público, lidas em 17/12/2026; nada foi baixado nem executado.

| Critério | Observado | Avaliação |
|---|---|---|
| Procedência | um único mantenedor; 8 versões (`0.1.0`–`0.1.7`) publicadas entre 12 e 14/06/2026; ~2,9 mil downloads | maturidade baixa |
| Licença | Apache-2.0 | compatível |
| Compatibilidade | `netstandard2.1`, cinco subpacotes; README cita NCalc para fórmulas | fórmulas avaliadas como texto em tempo de execução; tipos numéricos não documentados |
| Escopo | estatísticas, efeitos, inventário, equipamento, loot, missões, diálogo, IA, mundo, save/load; combate, XP e nível não encontrados | cobre pouco do B2 e traz muito fora dele |
| Determinismo | PCG32 com semente e transcrições de referência | compatível em princípio, não verificado |
| Segurança | código não avaliado; avaliação de expressões é superfície adicional | não avaliado |

**Resultado:** `REJECTED` como dependência do B2; mantido como referência de arquitetura (definições em JSON, pacotes de conteúdo). Nenhum código copiado. Reavaliar só com aprovação específica e versão estável.

## 4. B2 implementado

Código em `game/src/Rea.Core/Rpg/` (Core) e `game/src/Rea.Contracts/*V2.cs` (contratos). O Core continua puro: referencia só a biblioteca base (`System.Runtime.Numerics` entra para `BigInteger`, verificado por teste).

- **Entidades:** personagem e criatura; atributos FOR/VIT/AGI/INT (`Int64`, ≥ 0); vida e energia; nível e XP `BigInteger` (texto decimal no contrato, até 1.000 dígitos na entrada); criaturas com recompensa de XP.
- **Comandos:** `move`, `wander`, `target`, `target-nearest` (outro tipo, mais próximo por Chebyshev, empate pelo id ordinal), `attack` (alcance 1), `cast` (dano ou cura, custo de energia, alcance), `equip`, `unequip`, `use` (consumível). Cada comando é um tick; comando recusado recusa o cenário com código e JSON Pointer.
- **Itens e equipamento:** arma, armadura, acessório e consumível; nível mínimo; bônus de ataque, defesa e atributos; inventário com até 64 itens.
- **XP e nível:** derrotar criatura dá XP ao personagem; o nível deriva da XP pela fórmula; vários níveis podem subir de uma vez; nenhum teto artificial. Conversões para `Int64` são verificadas: o que não cabe é recusado com `NUMERIC_OVERFLOW`, nunca saturado.
- **Fórmulas:** interface `IFormulaSet` (id, versão, estado `EXPERIMENTAL`), catálogo imutável e substituição por injeção (testes e futuro Simulation Lab). Conjunto `rea.synthetic.basic 1.0.0`, documentado em [LOTE-038-SYNTHETIC-FORMULAS](../mathematics/LOTE-038-SYNTHETIC-FORMULAS.md). Aritmética inteira, `ROUND_HALF_UP`.
- **Estado para B3/B4:** `BattleState` (tick, estado do SplitMix64, entidades) e `Battle.Step` puro, que não altera o estado recebido. Retomar de qualquer tick dá o mesmo resultado, byte a byte (testado nos 16 cortes do roteiro). Nada de gravação em disco nem de Simulation Lab foi implementado.

### Contratos `0.2.0`

`game/contracts/scenario-0.2.schema.json` e `result-0.2.schema.json` (`EXPERIMENTAL`). O executável escolhe pela `version` declarada; tudo o que não declara `0.2.0` segue exatamente o caminho `0.1.0`. O resultado `0.2.0` inclui as fórmulas usadas, o estado do PRNG, as entidades (atributos base e efetivos, derivados, equipamento) e 11 tipos de evento, com SHA-256 canônico. Os 12 códigos de recusa `0.1.0` foram preservados e há 18 novos.

Compatibilidade `0.1.0`: os schemas, o resultado de referência `walk.result.json` e as 25 fixtures anteriores ficaram inalterados e passam nos testes. Única mudança observável: `invalid/wrong-version.json` declara `"0.2.0"` e passa a ser recusado no envelope `0.2.0`, com o mesmo código `SCHEMA`.

## 5. Evidências

CI `--reproducible`, SDK `10.0.405`, cada etapa no perfil Econômico:

| Verificação | Resultado |
|---|---|
| Restore travado e auditoria | nenhum pacote vulnerável; nenhuma dependência nova |
| Build | `0` avisos, `0` erros |
| Testes C# (xunit.v3) | `147`, `0` falhas, `0` SKIP (eram 36) |
| Supervisor contido | `14` testes, `0` falhas |
| Leitura numérica do validador | `7` testes, `0` falhas |
| Determinismo | `walk` e `battle` em dois processos: bytes idênticos; também ordem de entrada, cultura e retomada de estado |
| Recusa | `leaves-world` (`0.1.0`) e `v2-not-enough-energy` (`0.2.0`): saída `2` |
| Validação independente | `112/112`: 4 schemas, 82 fixtures, 2 resultados de referência e 6 resultados da CI; SHA-256 e fórmulas de nível, XP, vida e energia recalculados em Python |
| Build reproduzível | assemblies idênticos em outra pasta |
| Toolkit (regressão, sem alteração de código) | `218` testes, `0` falhas, `4` SKIP (os mesmos do LOTE-037), `143 s`, pico `233 MiB` |

| Assembly | SHA-256 |
|---|---|
| `Rea.Core.dll` | `eb92315f8cf958dd59f1ffcac56ddcdcf8297405f8087121f334e32112bef44d` |
| `Rea.Contracts.dll` | `ac4eae443960a4844beea091743da801342151bfd13d0ce4a0aa8594486aafa3` |
| `Rea.Headless.dll` | `84ea7ebf9424b90eef742c6288dac3b9907cd73fcf85ec89372c6c2d24cc6d02` |

Fixtures: 82 (`0.1.0`: 38; `0.2.0`: 44, das quais 4 válidas, 15 de schema, 1 de sintaxe e 24 semânticas). Cobertura por área:

- **funcionais:** roteiro completo de batalha e cada código de recusa;
- **matemáticos:** `ROUND_HALF_UP`, raiz cúbica exata até 10⁹⁰⁰, inversa nível↔XP, especificação de cada fórmula;
- **limites numéricos:** `Int64` mínimo e máximo, estouro de atributo, de equipamento e de nível; nível acima de `Int64` com conjunto injetado;
- **segurança:** documento acima de 1 MiB, chave duplicada, `NaN`, expoentes gigantes sem custo, contenção do supervisor.

**Recursos:** picos do job de 8–155 MiB nas etapas .NET e 228 MiB nos testes do supervisor, que contam pedidos recusados (seção 2.2); supervisor ~21 MiB; menor RAM livre observada `2.048 MiB` (piso de execução `1.024`). A execução esperou duas vezes o proprietário liberar memória: a RAM livre chegou a `466 MiB` e uma CI bloqueou corretamente com `933 MiB`. Nenhum limite foi relaxado.

## 6. Aceite

| Critério | Resultado | Ressalva |
|---|---|---|
| Inteiros sem arredondamento (C# e Python) | atendido | paridade amostrada por fixtures e testes, não provada |
| `contained.py` revisado | atendido | pico do Windows inclui pedidos recusados |
| GameLattice reavaliado (GOV-005) | `REJECTED` como dependência | só metadados públicos |
| B2 completo com fórmulas `EXPERIMENTAL` | atendido | fórmulas sintéticas sem validação de equilíbrio |
| Nível sem teto; `Int64`/`BigInteger` | atendido | com `rea.synthetic.basic`, a vida máxima estoura `Int64` em `L ≈ 1,84 × 10¹⁸` (recusa explícita) |
| Contratos `0.2.0` com `0.1.0` preservado | atendido | `wrong-version.json` muda de envelope |
| Estado para B3/B4 | atendido | não há formato de persistência nem migração |

## 7. Lacunas

- CI só local, Windows x64, um host.
- Sem fuzzing; a paridade C#↔schema é amostrada.
- Fórmulas e regras de jogo são sintéticas e provisórias: não há curva de dificuldade, balanceamento nem relação com o PW.
- Criaturas só agem por comando do cenário: não há IA.
- Sem drop, crítico, esquiva, efeitos de estado ou grupos.

## 8. Preservado

Inventário `60.354`, `111` fórmulas, toolkit sem alteração de código, perfil Econômico, TK-01 sem processamento real, TK-03 `PARTIAL`, `GATE-001/002/003`, Frente A intocada. Nenhum dado real do PW, nenhum B3/B4, nenhum P6, sem push. B3 e seguintes continuam `PROPOSED`.

## Adendo do LOTE-041-R1

As evidências do supervisor deste lote (netos Python do mesmo pacote) ficaram no job. Só os cenários com venv da regressão do Toolkit rodaram parcialmente fora do Job Object; revalidados no R1 (`218`, `4` SKIP). [Registro](LOT-041-R1-CONSOLIDATION.md#5-evidências-afetadas-p02).
