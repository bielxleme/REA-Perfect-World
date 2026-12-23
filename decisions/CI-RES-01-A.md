# CI-RES-01-A — CI manual retomável, checkpoints verificáveis e pausa segura

**Estado:** `IMPLEMENTED / TARGETED_TESTS_PASSED / FULL_CI_PENDING`
**Base:** `v0.1.75-lot050a` (`24262abadc5662fa3b378306edca434f1382e7a1`), **tag publicada preservada sem alteração** e **sem push**.
**Fonte:** autorização do proprietário para entrega `CI-RES-01-A` (`SRC-089`, 22/12/2026).

## Correção independente pós-incidente (23/12/2026)

**Fonte:** revisão solicitada pelo proprietário (`SRC-092`). **Estado:** `IMPLEMENTED / TARGETED_TESTS_PASSED / FULL_CI_PENDING`.

- A sessão preservada `20261223T113908Z-38fc5ff2` alcançou os checkpoints `001`–`090`, mas a etapa `godot-robustness` removia `gui-saves.db.seed` por ele próprio constar simultaneamente como saída e seed de entrada. A restauração subsequente ocorria fora do tratamento de falha, deixando o manifesto incorretamente em `RUNNING` e a consulta sem resumo em `done=0`.
- O seed-base de `client-end-to-end` permanece `gui-saves.db.seed`; `godot-robustness` agora restaura apenas esse seed e produz o snapshot distinto, com digest próprio, `gui-saves.robustness.db.seed`. `client-godot-check` consome somente o snapshot pós-robustez. Assim, cada checkpoint é dono de uma saída imutável e uma retomada posterior não invalida o produtor anterior.
- Falhas de preparação (limpeza/restauração), validação de retomada, checkpoint ilegível e marcador ativo ilegível agora persistem `BLOCKED`/relatório. `status` conta checkpoints reais e, sem `StateLock` ativo, converte um coordenador interrompido de `RUNNING`/`WAITING_MEMORY` para `BLOCKED` recuperável.
- A sessão foi preservada, sem `reset`, como `BLOCKED`, `done=90/122`, razão `COORDINATOR_NOT_RUNNING`; tag e remoto permanecem inalterados. Não é autorização para retomar com insumos alterados: o `fail-closed` continua aplicável.

## Correção pontual `godot-world` (23/12/2026)

**Fonte:** solicitação do proprietário (`SRC-093`). `test_world.py` produz `world-gui.db` com 10.000 drops, mas `world-end-to-end` não declarava seu seed e `godot-world` removia o banco como saída antes de consumi-lo. `world-end-to-end` agora produz `world-gui.db.seed`; `godot-world` o restaura via `seed_sources` e permanece dono apenas do banco pós-job e do relatório. `godot-quests` e `godot-vitality` foram verificados: seus testes ponta a ponta não produzem bancos GUI pré-populados, portanto não recebem seeds. Critérios e regras permanecem inalterados; CI completa `PENDING`.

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

- `python -I -B game/tools/test_ci_resume.py`: **11/11 testes PASS** (`18,027 s` na revisão), cobrindo recusa de `state_dir` no repositório, retomada após falha com limpeza de `.db-wal`, preservação/restauração de bancos SQLite pré-populados, snapshots versionados entre `godot-robustness` e `client-godot-check`, seed ausente antes da etapa persistindo `BLOCKED`, interrupção do coordenador, falha ao gravar checkpoint após execução, invalidação `fail-closed`, pausa por memória baixa (`exit 76`), pausa cooperativa + lock e auditoria do plano de 122 etapas (`godot-drops-crowd` declarando apenas `godot-drops-crowd.json`).
- Fluxo isolado `client` (`client-end-to-end`, `godot-first`, `godot-second`, `godot-robustness`, `godot-movement`, `client-godot-check`): **6/6 PASS** (`64,5 s`).
- Fluxo isolado `drops` (`drops-end-to-end`, `godot-drops`, `godot-drops-crowd`): **3/3 PASS** (`283,2 s`).
- Smoke check `game/tools/ci.ps1 status` e `reset`: **PASS** (`exit 0`).
- CI reproduzível completa (122 etapas): **PENDING** (reservada para execução manual pelo proprietário; como o código da CI mudou, executar `.\game\tools\ci.ps1 reset` antes de `start -Reproducible`).

## Roteiro de aceite manual (proprietário)

1. `.\game\tools\ci.ps1 start -Reproducible` (opcional `-GodotExe <caminho>` / `-PyDepsDir <pasta>`).
2. Durante a execução, testar `.\game\tools\ci.ps1 status` e `.\game\tools\ci.ps1 pause`; confirmar saída `PAUSED` (`exit 76`) e retomada com `.\game\tools\ci.ps1 resume` sem repetir etapas já concluídas.
3. Ao concluir, validar `CI PASSED`, `steps=122/122`, build reproduzível e `summary.compact.json` no diretório de estado informado por `status`.
