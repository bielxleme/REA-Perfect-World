# CI-RES-01-A — CI manual retomável, checkpoints verificáveis e pausa segura

**Estado:** `IMPLEMENTED / TARGETED_TESTS_PASSED / FULL_CI_PENDING`
**Base:** `v0.1.75-lot050a` (`24262abadc5662fa3b378306edca434f1382e7a1`), **tag publicada preservada sem alteração** e **sem push**.
**Fonte:** autorização do proprietário para entrega `CI-RES-01-A` (`SRC-089`, 22/12/2026).

## Decisões implementadas

1. **Estado externo ao repositório (`AGENTS.md` `P1`):** checkpoints, manifesto, artefatos intermediários, logs completos e cópia `repro-copy` residem em `%LOCALAPPDATA%\Rea\ci-state` (ou `$env:REA_CI_STATE`), recusando execução (`BLOCKED`) se apontado para dentro do repositório.
2. **Checkpoints verificáveis e retomada estrita (`fail-closed`):** cada uma das **122 etapas** (as 121 originais preservadas + `ci-resume-tests` como etapa 19 após `contained-tests`) grava atomicamente (`fsync` + `os.replace`) seu checkpoint com `SHA-256` das saídas declaradas. A retomada só prossegue com `source_tree_hash`, `env_fingerprint`, `tools_fingerprint`, `deps_fingerprint`, `reproducible` e `profile="economic"` idênticos e artefatos anteriores íntegros.
3. **Proteção contra concorrência e resíduos parciais:** `StateLock` (`msvcrt.locking` em `coordinator.guard`) impede duas instâncias simultâneas e é liberado pelo kernel em caso de queda/reinicialização; `active-step.json` garante limpeza das saídas declaradas e sidecars SQLite (`-wal`, `-shm`, `-journal`) antes de reexecutar etapa interrompida.
4. **Pausa segura por memória insuficiente:** mantém integralmente o perfil `ECONOMIC` (`2048 MiB` partida / `1024 MiB` execução, `480 MiB` job, `25%` CPU, `8` processos). Memória baixa antes da etapa aguarda até `--memory-wait-seconds` (padrão `60 s`) por estabilização ou pausa limpa com código `76` (`PAUSED`); queda abaixo de `1024 MiB` durante a etapa encerra o job e pausa com código `76` preservando todos os checkpoints anteriores.
5. **CLI PowerShell e relatórios compactos:** `game/tools/ci.ps1` expõe `start`, `pause [-Immediate]`, `resume`, `status [-Json]` e `reset` com descoberta simplificada de `REA_PYTHON`/`REA_DOTNET`; `summary.compact.json` (< 2 KiB) reduz o consumo de cotas de IA preservando 100% dos logs em `logs/` e `report-full.json`.

## Limitações conhecidas (Entrega B planejada, não implementada)

- Invalidação seletiva por módulo/categoria (Entrega A recusa retomada diante de qualquer mudança em código, dependências ou ferramentas).
- Detecção e limpeza avançada de processos órfãos pré-existentes.
- Perfil `ultra-economic` (`12%` CPU / `IDLE`).

## Evidências direcionadas

- `python -I -B game/tools/test_ci_resume.py`: **8/8 testes PASS** (`2,879 s`), cobrindo recusa de `state_dir` no repositório, retomada após falha com limpeza de `.db-wal`, preservação/restauração de bancos SQLite pré-populados (`.seed`, inclusive entre `godot-robustness` e `client-godot-check`), atualização atômica de `status = BLOCKED` em falha de verificação/ausência de saída declarada após falha anterior, invalidação `fail-closed`, pausa por memória baixa (`exit 76`), pausa cooperativa + lock e auditoria do plano de 122 etapas (`godot-drops-crowd` declarando apenas `godot-drops-crowd.json`).
- Fluxo isolado `client` (`client-end-to-end`, `godot-first`, `godot-second`, `godot-robustness`, `godot-movement`, `client-godot-check`): **6/6 PASS** (`64,5 s`).
- Fluxo isolado `drops` (`drops-end-to-end`, `godot-drops`, `godot-drops-crowd`): **3/3 PASS** (`283,2 s`).
- Smoke check `game/tools/ci.ps1 status` e `reset`: **PASS** (`exit 0`).
- CI reproduzível completa (122 etapas): **PENDING** (reservada para execução manual pelo proprietário; como o código da CI mudou, executar `.\game\tools\ci.ps1 reset` antes de `start -Reproducible`).

## Roteiro de aceite manual (proprietário)

1. `.\game\tools\ci.ps1 start -Reproducible` (opcional `-GodotExe <caminho>` / `-PyDepsDir <pasta>`).
2. Durante a execução, testar `.\game\tools\ci.ps1 status` e `.\game\tools\ci.ps1 pause`; confirmar saída `PAUSED` (`exit 76`) e retomada com `.\game\tools\ci.ps1 resume` sem repetir etapas já concluídas.
3. Ao concluir, validar `CI PASSED`, `steps=122/122`, build reproduzível e `summary.compact.json` no diretório de estado informado por `status`.
