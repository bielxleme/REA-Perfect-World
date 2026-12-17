# REA — jogo (`0.0.1-A`, fundação experimental)

**Estado:** `EXPERIMENTAL`, somente dados sintéticos (LOTE-037). Nada aqui é dado, regra ou constante do Perfect World.
Registro, decisões e pesquisa GOV-005: [LOTE-037](../history/LOT-037-CONSOLIDATION.md).

## Estrutura

| Caminho | Conteúdo | Depende de |
|---|---|---|
| `src/Rea.Core` | Regras puras e determinísticas (mover, vagar) e PRNG SplitMix64 | só a biblioteca base do .NET |
| `src/Rea.Contracts` | Leitura estrita do cenário e escrita canônica do resultado | Core |
| `src/Rea.Headless` | `Rea.Headless <cenario.json>`: `0` aceito, `2` recusado | Contracts |
| `tests/Rea.Core.Tests` | xunit.v3 | Contracts |
| `contracts/` | JSON Schema 2020-12 `rea.scenario` e `rea.result`, versão `0.1.0` | — |
| `fixtures/` | Entradas sintéticas válidas e inválidas, com o código de erro esperado | — |
| `tools/` | CI local, execução contida e validador independente | toolkit (só importação) |

O Core não conhece arquivo, relógio, rede, renderização, persistência nem IA. Godot e SQLite entram depois, por fora, através dos contratos.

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

A CI faz restore em modo travado, auditoria de vulnerabilidades, build, testes, dois processos comparados byte a byte, rejeição, validação independente e um segundo build em outra pasta. Cada etapa roda sozinha no perfil Econômico (CPU 25%, 512 MiB, 8 processos, 900 s) e **bloqueia** com menos de 2.048 MiB de RAM livre.

Se o restore falhar com acesso a soquete proibido, o firewall do host está bloqueando o `dotnet.exe` do SDK extraído.

## Contratos

Mudança incompatível cria nova versão de schema; as anteriores são preservadas. `integer` segue o JSON Schema (`1.0` é aceito). Chaves duplicadas, comentários, vírgula final, `NaN` e documentos acima de 1 MiB são recusados.
