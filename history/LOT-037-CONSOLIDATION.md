# LOTE-037 — B1: fundação experimental `0.0.1-A`

**Estado:** `IMPLEMENTED / VERIFIED_WITH_CAVEATS`, somente com dados sintéticos.
**Versão documental:** `v0.1.50-lot037` (base: `v0.1.49-lot036`, `80d91b0`).
**Fonte:** SRC-042 (autorização e decisões do proprietário, 17/12/2026; execução local).

## 1. Decisões do proprietário

| ID | Decisão `APPROVED` | Cumprimento |
|---|---|---|
| D37-01 | Fundação experimental `0.0.1-A`, só dados sintéticos | [`game/`](../game/README.md); o contrato exige `synthetic: true` |
| D37-02 | .NET SDK 10 estável de fonte oficial, com procedência e integridade | seção 3 |
| D37-03 | Código no repositório atual, em `game/` | seção 2 |
| D37-04 | Pesquisa GOV-005 antes de escolher; reaproveitar; sem GPL | seção 4 |
| D37-05 | Investigar e resolver `NU1903`; não suprimir alertas | seção 5 |
| D37-06 | Aplicar AC01, AC02/15, AC03, AC12, AC14 | seção 7 |

Durante o lote o proprietário também decidiu: (a) Core próprio mínimo, com o GameLattice registrado como referência a reavaliar no B2; (b) sem exceção ao piso de 2.048 MiB de RAM livre; (c) liberar o `dotnet.exe` no firewall em vez de baixar pacotes por outro caminho.

## 2. Implementado

Estrutura, comandos e reprodução: [README do jogo](../game/README.md).

- `Rea.Core`: mundo em grade, entidades, comandos `move` e `wander`, ticks, eventos, limites verificados pelo próprio Core; PRNG SplitMix64 com vetor de referência.
- Contratos `rea.scenario` e `rea.result` `0.1.0` (`EXPERIMENTAL`), JSON Schema 2020-12; leitura estrita nativa (`System.Text.Json`) e escrita canônica com SHA-256 do conteúdo.
- Executável headless, 36 testes, 25 fixtures sintéticas e CI local (`game/tools/ci.py`).
- Independência: `Core` referencia só a biblioteca base; `Contracts` só Core e base (testado). Os três projetos de produção não têm pacote NuGet. Não há renderização, persistência nem IA generativa.

Fora do escopo: personagem, criatura, habilidade, item e XP (B2); persistência (B3); cliente Godot (B5).

## 3. SDK e procedência

| Item | Valor |
|---|---|
| Versão | .NET SDK `10.0.405` (runtime `10.0.16`), LTS, publicada em 08/12/2026 |
| Origem | `https://builds.dotnet.microsoft.com/dotnet/Sdk/10.0.405/dotnet-sdk-10.0.405-win-x64.zip`, `303.609.984` bytes |
| Integridade | SHA-512 igual ao dos metadados oficiais `release-metadata/10.0/releases.json` (`0f6f74b0…9237c282`) |
| Assinatura | `dotnet.exe` com Authenticode `Valid`, `CN=.NET` |
| Instalação | pasta nova e isolada no host, sem `PATH`, sem registro e sem elevação |

Já existia no laboratório um SDK `10.0.404` isolado (PROTO-01C); não foi usado nem alterado. A observação do LOTE-036 ("nenhum SDK") vale para a instalação global.

## 4. Pesquisa GOV-005 (antes do código)

Fontes: NuGet (`nuspec`), PyPI, GitHub Advisory, metadados .NET e busca na web, em 17/12/2026. A licença foi lida no pacote; nada foi executado antes da escolha.

| Necessidade | Avaliado | Licença | Escolha e motivo |
|---|---|---|---|
| Core de jogo | GameLattice `0.1.7` (RPG em JSON, PCG32, save/load) | Apache-2.0 | não adotado por decisão do proprietário: `0.1.x`, `netstandard2.1`, modelo próprio; reavaliar no B2 |
| Core de jogo | Forge, Klotho, Lunar, OpenRpg | MIT / não verificada / LGPL-3.0 | não inspecionados a fundo; fora do foco ou copyleft |
| Serialização | `System.Text.Json` | nativo | adotado |
| PRNG | `System.Random` | nativo | rejeitado: sequência com semente não garantida entre versões; SplitMix64 (domínio público) |
| Testes | `xunit.v3 3.2.2`; NUnit | Apache-2.0; MIT | xunit.v3: executável próprio, sem adaptador nem `Test.Sdk`. A linha `4.0.x` não foi avaliada |
| Validação no C# | `JsonSchema.Net` `9.x`; `7.4.0` | binários sob EULA com taxa; MIT | não adotado: leitura estrita própria, conferida por biblioteca externa |
| Validação no C# | `NJsonSchema`; `Corvus.Json.Validator` | MIT; Apache-2.0 | não adotados: dependências extras; Corvus gera código em execução (custo não medido) |
| Validação independente | Python `jsonschema 4.26.0` (LOTE-034) | MIT | adotado; linguagem e implementação distintas do Core |
| Contenção e medição | `WindowsJob`/`ContainedProcess` do toolkit | interno | reaproveitado por importação; toolkit inalterado |

Nenhum código GPL foi incorporado.

### Dependências

- Produção: **nenhuma**.
- Testes (lock em `game/tests/Rea.Core.Tests/packages.lock.json`): `xunit.v3 3.2.2` e família (`Apache-2.0`), `xunit.analyzers 1.27.0` (`Apache-2.0`), `Microsoft.Testing.* 1.9.1`, `Microsoft.ApplicationInsights 2.23.0`, `Microsoft.Bcl.AsyncInterfaces 6.0.0`, `Microsoft.Win32.Registry 5.0.0` (`MIT`). A telemetria transitiva é desligada pela CI (`TESTINGPLATFORM_TELEMETRY_OPTOUT`).
- Validador: `jsonschema 4.26.0`, `attrs 26.1.0`, `jsonschema-specifications 2025.9.1`, `referencing 0.37.0`, `rpds-py 2026.9.1`, por `--require-hashes` (`game/tools/requirements.lock`).

## 5. `NU1903`

`GHSA-2m69-gcr7-jv3q` (`CVE-2025-6965`, alta): `SQLitePCLRaw.lib.e_sqlite3 <= 2.1.11`. Reprodução em projeto descartável fora do repositório:

| `Microsoft.Data.Sqlite` | `lib.e_sqlite3` resolvido | Resultado |
|---|---|---|
| `10.0.0` | `2.1.11` | `NU1903` e listado como vulnerável |
| `10.0.16` | `2.1.14` | nenhum pacote vulnerável |

**Resolução:** o B1 não usa SQLite. O B3 deve adotar `Microsoft.Data.Sqlite >= 10.0.16` e repetir a auditoria. Em `game/`, `NuGetAudit` cobre todo o grafo a partir de severidade baixa, avisos são erros, não há supressão e a CI falha se houver pacote vulnerável ou auditoria incompleta. Resultado do lote: nenhum pacote vulnerável "considerando as fontes atuais".

## 6. Evidências

CI `--reproducible`, SDK `10.0.405`:

- restore travado, auditoria, build com `0` avisos e `0` erros;
- `36` testes, `0` falhas, `0` SKIP;
- dois processos com saída idêntica; entrada recusada com código de saída `2`;
- validação independente `34/34` (schemas, 25 fixtures, resultados e SHA-256 recalculado);
- build em outra pasta com assemblies idênticos:

| Assembly | SHA-256 |
|---|---|
| `Rea.Core.dll` | `c13f4f972cfbf8be3e3c22e8d69592ebe2f931bd1ee169e81dca0ca55dbb8828` |
| `Rea.Contracts.dll` | `f95f11f4e67d33699b6176d67c3026e2db5407dce64b6b3e7b90c65c90f0d048` |
| `Rea.Headless.dll` | `12a336687215e9f9bc6dd3d9c9bbfc5094abed801adf80255bc0e191568ed054` |

Regressão do toolkit (sem alteração de código): `218` testes, `0` falhas, `4` SKIP por fixtures que a sessão não permite criar (link simbólico, junção, redirecionamento e fixtures elevadas), em `101 s`, pico `232 MiB`. Validadores documentais: ver seção 9.

### Recursos (perfil Econômico)

Job com CPU 25%, 480 MiB (mais o supervisor, dentro dos 512 MiB), 8 processos, prioridade abaixo do normal, 900 s. Picos do job: restore `168 MiB`, auditoria `152 MiB`, build `121 MiB`, testes `21 MiB`, suíte do toolkit `232 MiB`. Cada etapa da CI levou até `8 s`; o primeiro restore bloqueado durou `189 s` e o download do SDK `104 s`. RAM livre mínima observada: `1.900 MiB` durante uma etapa (acima do piso de execução de 1.024 MiB). Nenhum limite foi relaxado.

## 7. Aceite

| TK-AC | Resultado | Ressalva |
|---|---|---|
| 01 contratos versionados + validação independente | atendido para `rea.scenario` e `rea.result` `0.1.0` | a paridade C#↔schema é amostrada pelas fixtures, não provada |
| 02/15 testes e regressões | atendido: 0 falhas | 4 SKIP do toolkit, justificados acima |
| 03 determinismo | atendido: mesma saída em processos distintos, ordem e cultura; assemblies reproduzíveis | medido em um host, Windows x64 |
| 12 entrada inválida | atendido: 22 fixtures recusadas com código e caminho, mais limite de tamanho | sem fuzzing |
| 14 independência de IA generativa | atendido: nenhum pacote nem referência de IA | — |

## 8. Ocorrências

- A RAM livre chegou a `428 MiB`; a execução esperou o proprietário liberar memória. A CI bloqueou uma vez com `2.046 MiB` e foi repetida acima do piso.
- O `dotnet.exe` recém-extraído teve a conexão com `api.nuget.org` negada; a causa provável é o firewall de aplicativo do host (não confirmada). O proprietário liberou o executável.
- O Python do host é o da Microsoft Store, cujo redirecionador de venv escapa do Job Object; o validador usa o interpretador base com dependências em pasta própria.
- Um gancho local de proteção (GateGuard) exigiu justificativas antes de criar ou editar arquivos; elas foram apresentadas e o gancho não foi desativado.

## 9. Verificação documental

`validate-docs.mjs` e `test-formulas.mjs`: aprovados na consolidação.

## 10. Lacunas e recomendação para o B2

- CI somente local; não há execução em nuvem nem em outro sistema operacional.
- A CI importa o toolkit e depende dele para conter os processos.
- Contratos `0.1.0` cobrem só grade e deslocamento; o B2 deve criar `0.2.0`, preservando `0.1.0`.
- **B2 (`PROPOSED`):** personagem, criatura, habilidade, item e XP sintéticos, com fórmulas plugáveis `EXPERIMENTAL`, `checked(Int64)`/`BigInteger`, `ROUND_HALF_UP` e sem constante do PW; antes de escrever regras, reavaliar o GameLattice (GOV-005). Não exige dependência nova por si.

## 11. Preservado

Inventário `60.354`, `111` fórmulas, toolkit e schemas existentes, TK-01 sem processamento real, TK-03 `PARTIAL`, `GATE-001/002/003`. Nenhum dado real do PW, nenhuma Frente A, nenhum P6, sem push.
