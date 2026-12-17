# LOTE-040 — B4: Simulation Lab experimental `0.0.1-D`

**Estado:** `IMPLEMENTED / VERIFIED_WITH_CAVEATS`, somente com dados sintéticos.
**Versão documental:** `v0.1.53-lot040` (base: `v0.1.52-lot039`, `522a827`, publicada).
**Fonte:** SRC-045 (autorização do proprietário, 17/12/2026; execução local).

## 1. Decisões do proprietário

| ID | Decisão `APPROVED` | Cumprimento |
|---|---|---|
| D40-01 | Autorizar o B4 sobre `v0.1.52-lot039` (`522a827`) | seções 3–6 |
| D40-02 | Pesquisa GOV-005 antes de desenvolver ferramentas próprias | seção 2 |
| D40-03 | Simulation Lab independente do Game Core, reutilizando contratos e interfaces; simular combate, atributos, equipamentos, habilidades, XP e progressão | seção 3 |
| D40-04 | Comparar conjuntos versionados de fórmulas, variar parâmetros, lotes com sementes determinísticas; relatórios com métricas, distribuições, divergências, limites numéricos e indicadores configuráveis | seção 3 e [fórmulas e métricas](../mathematics/LOTE-040-SIMLAB-FORMULAS-AND-METRICS.md) |
| D40-05 | Replay e reprodução exata (parâmetros, sementes, versões, hashes); execução incremental, cancelamento e retomada por checkpoint no perfil Econômico; precisão `BigInteger`; gravador único se reutilizar SQLite | seções 3–4 |
| D40-06 | Somente dados sintéticos; sem fidelidade ao PW nem equilíbrio definitivo; preservar contratos, Toolkit, gates e Frente A; sem B5, B6 e P6; CI, testes, validação independente e auditoria; commit e tag anotada, sem push | seções 5–7 |

Escolhas técnicas deste lote (`EXPERIMENTAL`, não são decisões do proprietário): checkpoint em arquivo JSON em vez de SQLite; nenhuma dependência nova; política única `rea.simlab.greedy 0.1.0`; conjunto paramétrico `rea.simlab.parametric 0.1.0`.

## 2. GOV-005

Pesquisa por resultados de busca pública em 17/12/2026; nada foi baixado, instalado ou executado.

| Candidato | Compatibilidade | Segurança e procedência | Resultado |
|---|---|---|---|
| [Machinations](https://gamedesigntools.notion.site/Machinations-c10c16c912b64b629240ee56d150e474) | Diagramas de economia em serviço web; exporta planilhas/CSV; não executa o Core nem os contratos REA | SaaS proprietário: os dados sairiam do host | não adotado |
| [Math.NET Numerics](https://numerics.mathdotnet.com/) (MIT) | Estatística descritiva sobre `double` | procedência clara | não adotado: perde a precisão exigida (`BigInteger`) |
| [MM-Lib](https://github.com/vrozen/MM-Lib) (Micro-Machinations, acadêmico) | DSL de economia, não de combate nem de progressão | código de pesquisa | não adotado |
| [D&D Combat Balancer](https://madteapartydevelopment.itch.io/dnd-combat-balancer) e simuladores Monte Carlo de jogos específicos | Regras de outros jogos; sem sementes documentadas | licença e procedência não confirmadas | não adotado |
| Reaproveitamento interno (GOV-003) | `Battle.Start/Step` com fórmulas injetadas, `IFormulaSet`, `ScenarioCodecV2`, `ResultCodecV2`, `ExactInteger`, `SplitMix64`, `contained.py`, validador Python | já auditados nos LOTE-037 a 039 | **adotado** |

Nenhuma ferramenta encontrada executa o Core REA, mantém inteiros exatos e reproduz rodadas por semente; por isso o laboratório é próprio, construído sobre as interfaces existentes. Não foram avaliadas bibliotecas de teste por propriedade (CsCheck, FsCheck): os testes usam o `SplitMix64` do Core.

## 3. Implementação

| Peça | Papel |
|---|---|
| `game/src/Rea.SimLab` | experimento, fórmulas paramétricas, política, rodada, métricas, análises, relatório e checkpoint; referencia só `Rea.Contracts` |
| `game/src/Rea.SimTool` | `run` (com `--checkpoint` e `--budget`), `verify`, `replay`, `export` |
| `game/contracts/simlab-experiment-0.1.schema.json`, `simlab-report-0.1.schema.json` | contratos novos; os anteriores não mudam |
| `game/simlab/duel-basic.json` | experimento sintético: 5 variantes × 40 rodadas |
| `game/tools/test_simlab.py`, `validate_simlab.py` | ponta a ponta com processos reais e validação independente |

- **Independência:** o Core e os contratos não conhecem o laboratório; o laboratório não referencia persistência nem SQLite (teste por reflexão). As regras são as do Core: o laboratório só escolhe comandos e injeta o conjunto de fórmulas.
- **Rodada:** semente derivada por SplitMix64; a política gera um comando por tick até um lado cair, `maxTicks` ou recusa do Core (registrada como `rejected` com o código, nunca exceção). O registro guarda semente, desfecho, ticks, golpes, dano, derrotas, golpes que derrubam de vida cheia, habilidades, cura, XP, níveis, maior valor e os SHA-256 dos comandos e do resultado `rea.result 0.2.0`.
- **Comparação:** todas as variantes usam as mesmas sementes; divergências pareadas contra a variante 0. Varreduras geram variantes `conjunto.parametro.valor`.
- **Relatório:** JSON canônico com SHA-256, sem data nem caminho; aviso fixo de que não há fidelidade ao PW nem veredito de equilíbrio. Reexecuta a primeira e a última rodada de cada variante.
- **Replay:** `replay` reescreve o resultado da rodada; `export` grava um `rea.scenario 0.2.0` com os comandos gerados, executável pelo `Rea.Headless` quando as fórmulas estão no catálogo do Core; `verify` reexecuta tudo e compara o relatório byte a byte.
- **Checkpoint:** `rea.simlab.checkpoint 0.1.0`, escrito em `.tmp`, descarregado no disco e renomeado; um único gravador por `.lock` exclusivo. Na leitura: forma canônica, SHA-256, experimento e versão, ordem e semente de cada rodada e reexecução da última. Cancelamento descarta só a rodada em curso. Uma thread, sem paralelismo.

## 4. Falhas encontradas durante o lote

- Com 10 projetos, `restore` e `list package --vulnerable` abriram nós do MSBuild além da cota de 8 processos do perfil Econômico. A CI passou a restaurar com um nó (`-m:1 -nodeReuse:false`) e a auditar projeto a projeto, mesmo critério de completude.
- Um `restore` local, fora da CI e sem `-nodeReuse:false`, deixou 9 nós do MSBuild (~740 MiB) vivos; foram encerrados com `dotnet build-server shutdown`.
- Um teste esperava `-0.000000`; o código escreve `0.000000`, que é o correto. Corrigido o teste.

## 5. Evidências

CI `--reproducible`, SDK `10.0.405`, cada etapa no perfil Econômico. Quatro tentativas foram bloqueadas pelo piso de 2.048 MiB livres (código `75`), sem exceção ao piso; a quinta passou.

| Verificação | Resultado |
|---|---|
| Restore travado e auditoria dos 10 projetos (um a um) | nenhum pacote vulnerável; nenhuma dependência nova |
| Build | `0` avisos |
| Testes C# | Core `147`, persistência `38`, Simulation Lab `53`; `0` falhas, `0` SKIP |
| Matemática | paramétrico padrão ≡ básico (3.200 níveis, 20.300 XP, grade de dano, 40 rodadas com os mesmos comandos); raiz inteira exata para `k = 1..6`; limiares exatos em 5 parametrizações; média e variância exatas; `ROUND_HALF_UP` com sinal; limites Int64 e de 1.000 dígitos iguais à forma fechada; XP de 10⁴⁰ somada sem perda |
| Determinismo | relatórios idênticos em dois processos; mudam com a semente; sementes iguais à sequência SplitMix64 (vetor publicado conferido em Python) |
| Incremental e retomada | orçamentos 1, 2, 3, 7 (em processo) e 7 por processo (29 invocações): relatório final idêntico; cancelamento descarta só a rodada em curso; processo morto após os checkpoints 1, 3, 7 e 19 e retomado: idêntico |
| Checkpoint | segundo gravador recusado (`BUSY`); truncado, editado, lixo, adulteração coerente, semente alheia e outro experimento recusados |
| Replay | as 40 rodadas básicas exportadas rodam no Core com o mesmo resultado; `Rea.Headless` reproduz a rodada exportada byte a byte; variantes paramétricas reproduzidas com fórmulas injetadas; `verify` reproduz as 200 rodadas |
| Ponta a ponta (`test_simlab.py`) | `72/72` |
| Validação independente (`validate_simlab.py`) | `644/644`: schemas, SHA-256, sementes, variantes, métricas, distribuições, divergências, indicadores e análises recalculados em Python; 10 adulterações coerentes do relatório detectadas |
| Regressão B1–B3 | supervisor `14`, validador `8`, contratos `147/147`, interrupção do B3 `58` |
| Build reproduzível | assemblies idênticos em outra pasta |
| Toolkit (sem alteração de código; `git diff` vazio em `toolkit/`) | `BLOCKED` no commit do lote: 10 tentativas recusadas pelo piso de RAM (1.379–1.702 MiB livres), sem exceção ao piso. **Adendo (17/12/2026), após o proprietário liberar memória:** `218` testes, `4` SKIP, `0` falhas, perfil Econômico (pico 233 MiB) |

| Assembly | SHA-256 |
|---|---|
| `Rea.Core.dll` | `66ec3d525f73e4a90219e8bfc77d75020f3cf0189d3eb32a20a42c24e6bb1021` |
| `Rea.Contracts.dll` | `110efded83b0295abc2903118476a628aeba609cf3fde51f4aea68ec3f3ea7f6` |
| `Rea.Headless.dll` | `c7ef4cf56ffcc0c7d476af02cfcc5e90bc768928d7ce8bd098acedd5e40d5f20` |
| `Rea.Persistence.dll` | `8078df3bca07774f98c1e58bc60705d3749f946de7a720ad56feb99b26ddb93f` |
| `Rea.SaveTool.dll` | `855c95251daae6378eece57eb21659cbe23a8dcc8faf51b12c95b7575c25af06` |
| `Rea.SimLab.dll` | `f29950cfe2095aa8c123ee08909c1018dd83deceb87ad04c371d189781bf1b13` |
| `Rea.SimTool.dll` | `dec093ee7646fc5c22bbe7321332472a3a6d5b515b02db71c9a80b84af0e98e2` |

Os SHA-256 de Core, Contracts, Headless, Persistence e SaveTool mudaram só pela versão `0.0.1-d.1`; o código deles não mudou. Os resultados `0.1.0`/`0.2.0` e os saves continuam idênticos aos de referência.

### Resultado do experimento sintético `duel-basic`

Ilustra o relatório; **não** é medida de equilíbrio. `param` (paramétrico com padrões) reproduz `basic` com divergência 0. O herói vence 8/40 em `basic` e `param`, 0/40 em `harsh` e em `mitigation = 60` e 40/40 em `mitigation = 160`; os indicadores de vitória e de divergência ficam `FLAGGED` nessas variantes, como esperado de limiares arbitrários.

### Auditoria de segurança

- Nenhum pacote novo; NuGetAudit (`all`, `low`) sem supressões; restore travado.
- Entradas limitadas: experimento até 1 MiB (conferido antes da leitura), profundidade JSON 16, chaves duplicadas recusadas, inteiros lidos do texto sem arredondamento, até 20.000 rodadas, 16 variantes, 1.000 ticks; checkpoint até 16 MiB; busca de limites até 2⁴⁰⁹⁶.
- Saídas gravadas por arquivo temporário e renomeação; sem rede, relógio, caminho ou dado pessoal no relatório; uma thread.
- A integridade do checkpoint detecta corrupção e adulteração na última rodada; adulteração coerente no meio só é pega pelo `verify` (seção 7).

## 6. Reprodução

```bash
# REA_DOTNET: dotnet.exe do SDK de game/global.json
# REA_PYDEPS: pip install --require-hashes --target <pasta> -r game/tools/requirements.lock
python -B game/tools/ci.py --reproducible
python -B game/tools/contained.py python -B -m unittest discover -s toolkit/tests
node tools/documentation/validate-docs.mjs
```

Uso da ferramenta: [`game/README.md`](../game/README.md#simulation-lab-b4).

## 7. Limitações e preservado

- Os resultados refletem a política tanto quanto as fórmulas: há uma única política, simples. Os limiares de `duel-basic.json` são arbitrários; um indicador `FLAGGED` pede investigação, não declara desequilíbrio.
- Integridade do checkpoint: um registro intermediário forjado de forma coerente (hash recalculado) só é detectado pelo `verify`, que reexecuta tudo (a CI o executa).
- O `Rea.Headless` recusa as variantes paramétricas (`UNKNOWN_FORMULAS`), que existem só no laboratório; elas são reproduzidas pelo `Rea.SimTool` e pelo Core com fórmulas injetadas.
- A busca dos limites numéricos supõe valores monótonos no nível (vale para os conjuntos atuais).
- Interrupção testada só por morte de processo; Ctrl+C testado só dentro do processo (token de cancelamento). Um experimento de referência; um host Windows x64.

Preservados: contratos `0.1.0`/`0.2.0` e `rea.save 0.1.0`, Toolkit, perfil Econômico, `GATE-001/002/003`, Frente A, inventário `60.354`, `111` fórmulas. Nenhum dado real do PW, nenhum B5, B6 ou P6, sem push. B5 e B6 continuam `PROPOSED`.

## Adendo do LOTE-041

Registrado em 17/12/2026 por autorização do proprietário (SRC-046); o texto acima é preservado.

- **Falha inicial do Toolkit:** na regressão que precede o adendo da seção 5, a primeira tentativa após a liberação de memória terminou com código `1` **sem gravar nada no log**. A repetição, sem ajuste algum, passou (`218` testes, `4` SKIP). Causa `UNKNOWN`: não há log para analisar; fonte é o relato da sessão de execução.
- **Relatórios retomados do Simulation Lab:** um relatório produzido com retomada por checkpoint só é confiável depois de `Rea.SimTool verify`, que reexecuta todas as rodadas. A integridade do checkpoint não detecta um registro intermediário forjado de forma coerente.

## Adendo do LOTE-041-R1

Os `dotnet` iniciados pelo `test_simlab.py` (e os cenários com venv da regressão do Toolkit) rodaram fora do Job Object: tempo e pisos de RAM valiam, os tetos de CPU, memória e processos não. Revalidados no R1 com a árvore contida: `72/72`, `644/644`, Toolkit `218`. [Registro](LOT-041-R1-CONSOLIDATION.md#5-evidências-afetadas-p02).
