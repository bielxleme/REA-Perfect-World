# LOTE-039 — B3: persistência experimental `0.0.1-C`

**Estado:** `IMPLEMENTED / VERIFIED_WITH_CAVEATS`, somente com dados sintéticos.
**Versão documental:** `v0.1.52-lot039` (base: `v0.1.51-lot038`, `b20ab9e`, publicada).
**Fonte:** SRC-044 (autorização do proprietário, 17/12/2026; execução local).

## 1. Decisões do proprietário

| ID | Decisão `APPROVED` | Cumprimento |
|---|---|---|
| D39-01 | Autorizar o B3 sobre `v0.1.51-lot038` | seções 3–5 |
| D39-02 | Pesquisa GOV-005 e auditoria renovada do Microsoft.Data.Sqlite, estável compatível ≥ `10.0.16`, sem suprimir alertas | seção 2 |
| D39-03 | Persistência independente do Game Core; estado completo (PRNG, entidades, inventário, equipamentos, fórmulas, versões); XP e nível exatos | seção 3 |
| D39-04 | Versionamento, migrações, transações, integridade, recuperação e detecção de corrupção; continuidade determinística byte a byte | seções 3–4 |
| D39-05 | Somente dados sintéticos; preservar contratos, Toolkit, perfil Econômico e gates; sem B4 e sem P6; commit e tag anotada, sem push | seção 7 |

## 2. GOV-005 e auditoria de segurança

Fontes públicas lidas em 17/12/2026 (NuGet, GitHub Advisory, sqlite.org) e duas sondas descartáveis, fora do repositório.

| Candidato | Resolve | Alertas NuGet | Resultado |
|---|---|---|---|
| Microsoft.Data.Sqlite `10.0.16` (MIT) | SQLitePCLRaw `2.1.14`, **SQLite `3.54.0`** | nenhum vulnerável ou preterido | **adotado** |
| Microsoft.Data.Sqlite `11.0.1` (MIT) | SQLitePCLRaw `3.0.5`, SQLite `3.53.4` | nenhum | não adotado: SQLite anterior às correções da `3.54.0` |

- `GHSA-2m69-gcr7-jv3q` (CVE-2025-6965, alta) afeta `SQLitePCLRaw.lib.e_sqlite3 ≤ 2.1.11`; a versão resolvida é `2.1.14`.
- As CVEs do SQLite corrigidas em `3.54.0` (entre elas CVE-2026-119375, leitura indevida com WAL adulterado) e o defeito de corrupção "WAL-reset" (corrigido em `3.51.3`) estão cobertos pela `3.54.0`. Um teste falha se a biblioteca for rebaixada para antes de `3.51.3`.
- `NuGetAudit` (modo `all`, nível `low`) continua ligado, sem supressões; restore travado por `packages.lock.json`.
- Alternativas (EF Core, sqlite-net, LiteDB, arquivos JSON) não foram auditadas: SQLite WAL já era a recomendação técnica (DEC-025, PROTO-02) e o roteiro a cita.

A auditoria é um retrato da data; não substitui análise do código nativo.

## 3. Implementação

| Peça | Papel |
|---|---|
| `game/src/Rea.Contracts/SaveCodec.cs` | contrato `rea.save 0.1.0` e `Session` (cenário, estado, eventos); sem arquivo nem banco |
| `game/contracts/save-0.1.schema.json` | schema do save |
| `game/src/Rea.Persistence/SaveStore.cs` | SQLite; única parte que conhece o banco |
| `game/src/Rea.SaveTool` | executável headless para uso e teste de interrupção |

Core e Contracts não referenciam SQLite nem a persistência (verificado por teste).

- **Conteúdo:** fórmulas (id, versão, estado), cenário original, tick, estado do PRNG, todas as entidades (posição, XP, nível, vida, energia, base, alvo, equipamento, inventário, habilidades) e eventos. XP, nível e recompensa são texto decimal; nada passa por `float`.
- **Leitura:** revalida o cenário, recalcula derivados e nível pelas fórmulas e recusa divergência, campo extra, fração, referência inexistente ou fora de limite. Limite de 8 MiB.
- **Banco:** WAL, `synchronous=FULL`, `application_id` próprio, `user_version = 2`, tabela `STRICT` com SHA-256 por revisão. Arquivo alheio, ilegível ou mais novo é recusado após contato somente leitura.
- **Gravação:** uma transação por revisão; `expectedRevision` evita sobrescrita silenciosa; o documento é relido antes de ir ao disco. Ficam as 3 revisões íntegras mais novas; revisões estragadas não são apagadas.
- **Recuperação:** `Load` recusa uma última revisão estragada; só `Recover`, explícito, volta à anterior íntegra e informa quais ficaram para trás. Versão incompatível nunca é pulada.
- **Migração:** `1 → 2` em transação, com cópia `.v1.bak` que não sobrescreve cópias anteriores. O esquema 1 é um **predecessor sintético**, criado só para exercitar a migração: nunca foi distribuído.

## 4. Falhas encontradas durante os testes

O save guardava o cenário com o `\n` final do arquivo, perdido na releitura: a simulação era idêntica, mas regravar mudava um byte. `Session.Start` passou a guardar somente o objeto JSON. Coberto pelo teste que compara o save regravado em todos os cortes.

A `ci.py` quebrava ao imprimir, com saída redirecionada no Windows, caracteres fora de cp1252. Corrigida.

## 5. Evidências

CI `--reproducible`, SDK `10.0.405`, cada etapa no perfil Econômico:

| Verificação | Resultado |
|---|---|
| Restore travado e auditoria dos 7 projetos | nenhum pacote vulnerável |
| Build | `0` avisos |
| Testes C# | Core `147` e persistência `38`; `0` falhas, `0` SKIP |
| Continuidade | salvar em cada um dos 16 pontos do roteiro, carregar e terminar: igual ao resultado de referência, byte a byte; também em 15 saltos consecutivos |
| Interrupção real | `58` verificações: processo morto em cada ponto da transação e da migração e 8 vezes em momentos arbitrários durante gravação contínua (140 confirmadas na execução registrada); nenhuma confirmada se perdeu |
| Dados inválidos | 13 adulterações com SHA-256 recalculado, payload truncado, banco truncado, lixo, banco alheio, esquema e formato futuros |
| Limites | `Int64`, XP de 10³⁰ (fórmulas básicas) e de 10³⁰⁰ com nível acima de `Int64` (fórmulas injetadas) |
| Supervisor e validador | `14` e `8` testes, `0` falhas |
| Validação independente | `147/147`, incluindo leitura dos arquivos SQLite em Python (identidade, integridade, SHA-256, schema e fórmulas) |
| Build reproduzível | assemblies idênticos em outra pasta |
| Toolkit (sem alteração de código) | `218` testes, `4` SKIP |

| Assembly | SHA-256 |
|---|---|
| `Rea.Core.dll` | `92fab448c02cc6637752aa6e79cd42e511261ea85ff13a77a8aa772e44415787` |
| `Rea.Contracts.dll` | `fc8c86179c686cf70007aeb3de0d93e07e780898ca88358b2382d73cd137c738` |
| `Rea.Headless.dll` | `eca44863c30dcbd010731fd2b4eb91e55e2587bbfb3f654525c5d973b042a7d6` |
| `Rea.Persistence.dll` | `b45dd0242d497db847d0a187d29f862e2b6142e55b427d4666a12cefbd01e471` |
| `Rea.SaveTool.dll` | `ebd7be72cf7ae8ba7754158df73dc659b11485043c348fde89e21c8aa0042de3` |

Os SHA-256 de Core, Contracts e Headless mudaram em relação ao LOTE-038 (versão `0.0.1-c.1` e o `SaveCodec`). Os contratos e os resultados `0.1.0`/`0.2.0` não mudaram.

## 6. Reprodução

```bash
# REA_DOTNET: dotnet.exe do SDK de game/global.json
# REA_PYDEPS: pip install --require-hashes --target <pasta> -r game/tools/requirements.lock
python -B game/tools/ci.py --reproducible
python -B game/tools/contained.py python -B -m unittest discover -s toolkit/tests
node tools/documentation/validate-docs.mjs
```

Uso da ferramenta, a partir de `game/`, após o build:

```bash
dotnet src/Rea.SaveTool/bin/Release/net10.0/Rea.SaveTool.dll save <db> slot-a fixtures/valid/battle.json 7
dotnet src/Rea.SaveTool/bin/Release/net10.0/Rea.SaveTool.dll resume <db> slot-a   # ou recover
```

## 7. Limitações e preservado

- Interrupção testada só por morte de processo: queda de energia e falha de disco não foram testadas.
- SHA-256 detecta corrupção acidental, não adulteração intencional: um save editado, coerente com as fórmulas e com hash recalculado, é aceito. Não há assinatura, e os eventos não são conferidos contra o estado (um replay a partir do cenário permitiria isso; não foi implementado).
- Sem teste de disco cheio nem de dois processos gravando ao mesmo tempo (o conflito de revisão foi testado em sequência).
- Revisões estragadas se acumulam; não há limpeza.
- Sem compactação nem criptografia; CI local, um host Windows x64.

Preservados: contratos `0.1.0`/`0.2.0`, Toolkit, perfil Econômico, `GATE-001/002/003`, inventário `60.354`, `111` fórmulas. Nenhum dado real do PW, nenhum B4, nenhum P6, sem push. B4 e seguintes continuam `PROPOSED`.

## Adendo do LOTE-041-R1

Os `dotnet` iniciados pelo `test_interruption.py` (e os cenários com venv da regressão do Toolkit) rodaram fora do Job Object: tempo e pisos de RAM valiam, os tetos de CPU, memória e processos não. Revalidados no R1 com a árvore contida: `58` verificações, Toolkit `218`. [Registro](LOT-041-R1-CONSOLIDATION.md#5-evidências-afetadas-p02).
