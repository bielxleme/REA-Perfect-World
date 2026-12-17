# REA — jogo (`0.0.1-E`, cliente gráfico experimental)

**Estado:** `EXPERIMENTAL`, somente dados sintéticos (LOTE-037 a LOTE-040). Nada aqui é dado, regra ou constante do Perfect World.
Registros, decisões e pesquisas GOV-005: [LOTE-037](../history/LOT-037-CONSOLIDATION.md) (fundação) e [LOTE-038](../history/LOT-038-CONSOLIDATION.md) (B2), [LOTE-039](../history/LOT-039-CONSOLIDATION.md) (B3, com uso do `Rea.SaveTool`), [LOTE-040](../history/LOT-040-CONSOLIDATION.md) (B4, com uso do `Rea.SimTool`). Fórmulas: [`rea.synthetic.basic 1.0.0`](../mathematics/LOTE-038-SYNTHETIC-FORMULAS.md) e [Simulation Lab](../mathematics/LOTE-040-SIMLAB-FORMULAS-AND-METRICS.md).

## Estrutura

| Caminho | Conteúdo | Depende de |
|---|---|---|
| `src/Rea.Core` | Regras puras e determinísticas (mover, vagar) e PRNG SplitMix64 | só a biblioteca base do .NET |
| `src/Rea.Core/Rpg` | B2: personagem, criatura, combate, itens, XP e nível; fórmulas plugáveis (`IFormulaSet`); `BattleState` retomável | só a biblioteca base (inclui `BigInteger`) |
| `src/Rea.Contracts` | Leitura estrita do cenário e escrita canônica do resultado | Core |
| `src/Rea.Headless` | `Rea.Headless <cenario.json>`: `0` aceito, `2` recusado | Contracts |
| `src/Rea.Persistence` | Saves SQLite WAL (`rea.save 0.1.0`): transações, integridade, migração e recuperação | Contracts, Microsoft.Data.Sqlite |
| `src/Rea.SaveTool` | Salvar, avançar, retomar e recuperar pela linha de comando | Persistence |
| `src/Rea.SimLab` | B4: lotes com sementes, fórmulas paramétricas, métricas exatas, relatório, checkpoints | Contracts (sem SQLite) |
| `src/Rea.SimTool` | Executar, verificar, reproduzir e exportar experimentos pela linha de comando | SimLab |
| `tests/Rea.Core.Tests`, `tests/Rea.Persistence.Tests`, `tests/Rea.SimLab.Tests` | xunit.v3 | Contracts, Persistence, SimLab |
| `contracts/` | JSON Schema 2020-12 `rea.scenario` e `rea.result` (`0.1.0`, `0.2.0`), `rea.save 0.1.0`, `rea.simlab.experiment` e `rea.simlab.report` `0.1.0` | — |
| `src/Rea.ClientHost` | B5: processo que liga o cliente ao Core (`rea.client 0.1.0`) | Contracts |
| `client/` | B5: cliente Godot `4.7.2` (GDScript), formas primitivas e `appearance.json` | host, por stdin/stdout |
| `simlab/` | Experimento sintético de referência (`duel-basic.json`) | — |
| `fixtures/` | Entradas sintéticas válidas e inválidas, com o código de erro esperado | — |
| `tools/` | CI local, execução contida, validador independente e seus testes | toolkit (só importação) |

O Core não conhece arquivo, relógio, rede, renderização, persistência nem IA. O SQLite fica em `Rea.Persistence`, por fora; O Godot (LOTE-041) fica em outro processo e só recebe o estado pronto.

## Reproduzir

Requisitos: Windows x64, Python 3.13, .NET SDK `10.0.405` (fixado em `global.json`).

1. SDK: baixe `https://builds.dotnet.microsoft.com/dotnet/Sdk/10.0.405/dotnet-sdk-10.0.405-win-x64.zip`, confira o SHA-512
   `0f6f74b00a3a610520f722ae54ef00fdd5039df797eae23f42ed705a0d7d156759ca4aedbf888f5039d60d75e9a547e330e03e3f73a567a06c519fb09237c282`
   e extraia em uma pasta nova.
2. Validador: `pip install --require-hashes --only-binary :all: --target <pydeps> -r game/tools/requirements.lock`.
3. Da raiz do repositório:

```powershell
$env:REA_DOTNET = '<sdk>\dotnet.exe'
$env:REA_PYDEPS = '<pydeps>'
python -B game/tools/ci.py --reproducible
```

A CI faz restore em modo travado, auditoria de vulnerabilidades, build, testes, dois processos comparados byte a byte, rejeição, validação independente e um segundo build em outra pasta. Cada etapa roda sozinha no perfil Econômico (CPU 25%, 512 MiB, 8 processos, 900 s) e **bloqueia** com menos de 2.048 MiB de RAM livre. Desde o LOTE-041-R1 toda a árvore de processos fica no job; um descendente fora dele encerra a etapa como `BLOCKED`. Desde o LOTE-041-R2 a CI exige um interpretador convencional (python.org; `REA_PYTHON`): app da Microsoft Store, como raiz ou na árvore, é recusado. Desde o LOTE-041-R3 só são aceitas como raiz as ferramentas validadas (esse interpretador, `REA_DOTNET` e `REA_GODOT`). O supervisor não é uma sandbox universal: rotas não garantidas estão na [seção 2 do R3](../history/LOT-041-R3-CONSOLIDATION.md#2-escopo-da-garantia-itens-1-e-3).

Se o restore falhar com acesso a soquete proibido, o firewall do host está bloqueando o `dotnet.exe` do SDK extraído.

## Contratos

Mudança incompatível cria nova versão de schema; as anteriores são preservadas. O executável escolhe pela `version` declarada: `0.2.0` segue o contrato B2; todo o resto, o `0.1.0`. `integer` segue o JSON Schema (`1.0` é aceito) e é lido do texto, sem arredondamento: `1.0000000000000000000000000000001` e `1e-400` são recusados. Nível, XP e recompensa (`0.2.0`) são texto decimal de precisão arbitrária. Chaves duplicadas, comentários, vírgula final, `NaN` e documentos acima de 1 MiB são recusados.

## Simulation Lab (B4)

A partir de `game/`, após o build:

```powershell
dotnet src/Rea.SimTool/bin/Release/net10.0/Rea.SimTool.dll run simlab/duel-basic.json report.json --checkpoint lab.ckpt --budget 50
dotnet src/Rea.SimTool/bin/Release/net10.0/Rea.SimTool.dll verify simlab/duel-basic.json report.json
dotnet src/Rea.SimTool/bin/Release/net10.0/Rea.SimTool.dll export simlab/duel-basic.json 0 3 run.json   # cenário 0.2.0 da rodada
python -B tools/validate_simlab.py simlab/duel-basic.json report.json
```

`run` devolve `3` enquanto faltar rodada (checkpoint salvo; repita o comando para continuar) e `0` ao gravar o relatório. Ctrl+C descarta a rodada em curso, salva o checkpoint e sai com `3`. Um segundo processo no mesmo checkpoint é recusado (`BUSY`).

## Cliente gráfico (B5)

Requer o Godot `4.7.2` padrão e a solução compilada. Da raiz do repositório:

```powershell
$env:REA_DOTNET = '<sdk>\dotnet.exe'
python -B game/tools/contained.py <godot.exe> --path game/client
```

`contained.py` aplica o perfil Econômico e encerra o jogo após 900 s. Teclas: WASD/setas mover, Tab ou clique escolher alvo, Espaço atacar, 1–3 habilidades, F equipar, G tirar arma, C consumir, R reiniciar, Esc sair; roda do mouse aproxima. A aparência muda em `client/appearance.json` sem afetar regras (ou `-- --appearance <arquivo>`).

Verificação automática: `-- --report <relatorio.json> [--screenshot <imagem.png>]`. Na CI, defina `REA_GODOT`; sem ele o Godot fica como `SKIP` declarado. O Godot é lançado direto pelo supervisor: iniciado por um script do Python da Store, ele sairia do Job Object.

Relatórios do Simulation Lab retomados de checkpoint só valem após `verify`.
