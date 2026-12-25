# CI-RES-01-A — CI manual retomável, checkpoints verificáveis e pausa segura

**Estado:** `LOCAL_CONSOLIDATED / HUMAN_ACCEPTANCE_RECORDED / REPRODUCIBLE_CI_PASSED / VERIFIED_WITH_CAVEATS`
**Base inicial:** `v0.1.75-lot050a` (`24262abadc5662fa3b378306edca434f1382e7a1`). **Commit validado no aceite manual:** `bb369e407eff97d5ffce6aa23410bd5236b3a353`. **Tag local anotada:** `v0.1.76-ci-res01a` (criada após confirmar ausência no remoto `origin`; todas as tags anteriores preservadas; sem push).
**Fontes:** `SRC-089` a `SRC-094` (22–23/12/2026).

## 1. Encerramento e aceite manual (`SRC-094`, sobre `bb369e407eff`)

O proprietário executou manualmente a CI reproduzível completa sobre `bb369e407eff97d5ffce6aa23410bd5236b3a353` e registrou o aceite manual:

| Indicador | Resultado reportado (execução final contínua) |
|---|---|
| Veredito | **PASS (`122/122` etapas, `--reproducible`)** |
| Tempo acumulado | **`1.448,2` segundos** |
| Memória livre mínima | **`2.439 MiB`** (pisos `2048/1024 MiB` do perfil `ECONOMIC` preservados) |
| Pico de memória por job | **`397,6 MiB`** (teto `480 MiB` do job / `512 MiB` total) |
| Processos remanescentes | **`0`** |
| Comportamento do `resume` pós-conclusão | Reconheceu a sessão `PASSED` (`122/122`) **sem reexecutar** nenhuma etapa |

### Distinção entre evidências de pausa/retomada e execução final contínua

- **Execução final (`bb369e407eff`):** execução contínua de ponta a ponta (`122/122` etapas) seguida de `resume` idempotente sobre sessão já concluída (`0` reexecuções). Não se infere pausa intermediária nesta rodada final.
- **Evidências anteriores preservadas de pausa e retomada em etapas intermediárias:**
  - Sessão `20261222T235837Z-b8c1a64d` (sobre `5367e15`, `SRC-090`): comprovou manualmente `pause` após `5` etapas e `resume` reaproveitando `5` checkpoints verificados antes de avançar até a etapa `91`.
  - Sessão `20261223T003304Z-2f412561` (sobre `a57b70e`, `SRC-091`): comprovou retomada após falha transitória em `godot-field-spatial` (`95/122`), superando a etapa na retomada e avançando até a etapa `114`.
  - Sessão `20261223T113908Z-38fc5ff2` (sobre `8b7e92b`, `SRC-092`): preservada como `BLOCKED` (`90/122`, `COORDINATOR_NOT_RUNNING`).

## 2. Histórico preservado de falhas, correções e ressalvas

1. **Limpeza indevida de bancos SQLite pré-populados (`SRC-090`, commit `a57b70e`):** na sessão `20261222T235837Z-b8c1a64d`, `godot-robustness` (etapa 91) falhou com 5 divergências (conflito, revisão corrompida, recuperação da revisão 1 e restauração da revisão 3) porque `_clean_declared_outputs` removia `gui-saves.db` criado por `client-end-to-end`. Introduzida preservação/restauração por snapshots `.seed` para `gui-saves.db`, `field-gui.db` e `terrain-gui.db`.
2. **Saída inexistente declarada e status congelado (`SRC-091`, commit `8b7e92b`):** na sessão `20261223T003304Z-2f412561`, `godot-drops-crowd` bloqueou porque declarava `drops-crowd-gui.db` (não produzido pela suíte `drops-crowd`) e o status permaneceu em `95/122` porque `Blocked` na checagem de artefato escapava antes de persistir o resumo. Removida a saída fictícia e centralizada a gravação atômica de `BLOCKED`.
3. **Propriedade de seeds encadeados e encerramentos pré-etapa (`SRC-092`, commit `14292aa`):** na sessão `20261223T113908Z-38fc5ff2`, `godot-robustness` listava `gui-saves.db.seed` simultaneamente como entrada e saída declarada, apagando-o na limpeza prévia e abortando fora do bloco de persistência (`RUNNING`/`done=0`). Separados snapshots imutáveis por produtor (`gui-saves.db.seed` de `client-end-to-end` e `gui-saves.robustness.db.seed` de `godot-robustness` para `client-godot-check`), persistindo estado terminal em falhas de preparação/retomada/checkpoint e apurando `done` pelos checkpoints reais quando sem `StateLock`.
4. **Seed de `world-gui.db` (`SRC-093`, commit `bb369e4`):** `world-end-to-end` (`test_world.py`, 10.000 drops) passou a declarar `world-gui.db.seed`, restaurado por `godot-world` via `seed_sources`; `quests` e `vitality` foram verificados e não possuem banco GUI pré-populado.
5. **Ressalva operacional vigente (configuração de ambiente):** a execução manual requer atualmente que as variáveis de ambiente das ferramentas e dependências (`REA_DOTNET`, `REA_PYDEPS`, `REA_GODOT` e, quando fora dos caminhos convencionais autodetectados, `REA_PYTHON`, ou os parâmetros equivalentes `-DotnetExe`, `-PyDepsDir`, `-GodotExe`, `-PythonExe` em `ci.ps1`) estejam configuradas na sessão.

## 3. Decisões arquiteturais consolidadas e escopo futuro

- **Estado externo (`AGENTS.md` `P1`):** `%LOCALAPPDATA%\Rea\ci-state` (ou `$env:REA_CI_STATE`), recusando caminhos dentro do repositório.
- **Checkpoints verificáveis e `fail-closed`:** **122 etapas** (121 originais + `ci-resume-tests`), escrita atômica (`fsync` + `os.replace`), validação estrita de `source_tree_hash`, `env_fingerprint`, `tools_fingerprint`, `deps_fingerprint`, `reproducible`, `profile="economic"` e hashes `SHA-256` dos artefatos.
- **Pausa segura por memória e concorrência:** pisos `2048/1024 MiB` do perfil `ECONOMIC` intactos (saída `76` `PAUSED`), `StateLock` (`msvcrt.locking`), `ci.ps1` (`start|pause|resume|status|reset`), `summary.compact.json` (< 2 KiB) e logs integrais em `logs/`.
- **`CI-RES-01-B` (`PLANNED / NOT_STARTED`):** invalidação seletiva por módulo/insumo, detecção e limpeza avançada de processos órfãos e perfil `ultra-economic` permanecem apenas planejados e **não iniciados**.

> **Adendo (25/12/2026, `SRC-099`):** a parte de invalidação seletiva da `CI-RES-01-B` foi autorizada no `LOTE051` e implementada localmente (`IMPLEMENTED_LOCAL / TARGETED_TESTS_PASSED / FULL_CI_PENDING`), sem alterar os critérios acima; o plano passa a ter `124` etapas. Limpeza de órfãos e `ultra-economic` continuam `PLANNED / NOT_STARTED`. [Registro](CI-RES-01-B.md). Atualização (`SRC-101`, 25/12/2026): a invalidação seletiva foi validada localmente e encerrada documentalmente, sem alterar estes critérios ([seção 8](CI-RES-01-B.md#8-encerramento-documental-da-invalidação-seletiva-src-101-25122026)).
