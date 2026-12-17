# LOTE-041-R1 — Contenção da árvore de processos, evidências afetadas e falhas do Toolkit

**Estado:** `IMPLEMENTED / VERIFIED_WITH_CAVEATS`. P01–P03 concluídos; P04–P06, B6, P6 e monetização fora do escopo.
**Versão documental:** `v0.1.55-lot041-r1` (base: `v0.1.54-lot041`, `22810d4`, preservada).
**Fonte:** SRC-047 (autorização do proprietário, 17/12/2026; execução local).

## 1. Decisões do proprietário

| ID | Decisão `APPROVED` | Cumprimento |
|---|---|---|
| D41R1-01 | P01: causa da fuga do Job Object e contenção de executáveis Python e não Python, com toda a descendência; falha de contenção é `BLOCKED` | seções 2–4 |
| D41R1-02 | GOV-005 com prioridade ao reaproveitamento | seção 3 |
| D41R1-03 | Validar Python da Store, venv, dotnet, Godot e subprocessos indiretos; comprovar CPU, memória, processos, tempo e pisos de RAM sem flexibilização | seção 4 |
| D41R1-04 | P02: evidências afetadas, inclusive antes do LOTE-039; revalidar só as comprometidas, preservando o histórico | seção 5 |
| D41R1-05 | P03: investigar as 26 falhas e 2 erros do Toolkit sem presumir causas | seção 6 |
| D41R1-06 | Confirmar a precedência do complemento operacional da DEC-029, preservando a decisão original | [DEC-029](../decisions/DEC-029.md#confirmação-lote-041-r1-src-047) |
| D41R1-07 | Preservar funcionalidades, contratos, dados, fórmulas, Frente A e gates; regressões, auditoria e validação documental; commit e tag anotada, sem push | seção 7 |

## 2. Causa (P01)

O Python da Microsoft Store é um **app empacotado**. Por padrão, o Windows cria os filhos de um app empacotado "fora do ambiente de app desktop" (`PROCESS_CREATION_DESKTOP_APP_BREAKAWAY_ENABLE_PROCESS_TREE`, padrão quando nenhuma política é dada), e esses filhos saem de **qualquer** Job Object, mesmo sem `BREAKAWAY_OK` no job. Sonda local, com o Python da Store como raiz do job:

| Filho criado pelo Python da Store | No job? |
|---|---|
| `python.exe` do mesmo pacote | sim |
| `cmd.exe`, Godot (e o `dotnet`/`conhost` dele), lançador de venv | **não** |
| `cmd.exe` com política `DISABLE_PROCESS_TREE` (`0x2`) | sim, com toda a descendência |
| `cmd.exe` com política `OVERRIDE` (`0x4`) | só o próprio processo |

O interpretador real iniciado por um lançador de venv volta a ser app empacotado com a política padrão: os filhos dele escapam mesmo quando o lançador está contido.

## 3. Correção e GOV-005

Reaproveitamento interno: `WindowsJob` e `ContainedProcess` do Toolkit (inalterados), `contained.py` e seus testes. Nada externo foi adotado: Job Objects aninhados e a política de app desktop são do próprio Windows; não há biblioteca que trate essa política do Python da Store.

| Peça (`game/tools/contained.py`) | Papel |
|---|---|
| `TreeProcess` | a raiz nasce no job (`PROC_THREAD_ATTRIBUTE_JOB_LIST`) e com `DESKTOP_APP_POLICY = DISABLE_PROCESS_TREE`, herdada pela árvore |
| `resolve_venv` | lançador de venv na raiz é trocado pelo interpretador base com `__PYVENV_LAUNCHER__` (o que o lançador faz), para que a política alcance o interpretador |
| `Tree` | observador: a cada 50 ms, instantâneo do sistema; todo descendente (pai conhecido, criação posterior à do pai, handle mantido para o pid não ser reutilizado) é conferido com `IsProcessInJob`; fora do job, é encerrado, o fim comprovado e a etapa vira `BLOCKED` |
| antes da execução | job com `BREAKAWAY_OK` ou `SILENT_BREAKAWAY_OK` é recusado (`BLOCKED`) |
| medidas novas | `cpu_seconds` e `job_processes` (contabilidade do kernel), `descendants_seen`, `unverified_exits` |

Os três casos de fuga proposital rodam numa etapa da CI fora de job externo (`escape-tests`, registrada com `contained: false` e o motivo): dentro de uma etapa contida, o observador da etapa também os acusaria.

## 4. Validação (perfil de teste ou Econômico, sem flexibilização)

| Caso | Resultado |
|---|---|
| Python da Store → `cmd` → `ping` | 3 processos no job |
| CPU: 5 laços `cmd` ocupados, 12 CPUs, teto 25% | fração `0,230–0,250` (sem teto seria `0,417`) |
| Memória: PowerShell neto, job de 200 MiB | 20 MB alocados; 300 MB recusados |
| Processos: limite 2 | segundo `cmd` recusado |
| Tempo: `cmd` ocupado, limite 2 s | `BLOCKED`; o neto não sobrevive |
| Pisos de RAM (início e execução) | testes anteriores mantidos e aprovados |
| venv na raiz | `sys.prefix` do venv; interpretador, `cmd` e `ping` no job |
| venv iniciado dentro da árvore | os filhos do interpretador escapam: **acusado, encerrado, `BLOCKED`** |
| sem a política (como antes do R1) | `cmd` escapa: acusado e encerrado (reproduz a causa) |
| política de fuga explícita num descendente | acusado e encerrado |
| `dotnet` neto; Godot neto e o `dotnet` dele | contados no job (`REA_DOTNET`, `REA_GODOT`) |
| job que permite breakaway | recusado |

Testes do supervisor: `26` + `3` de fuga, `0` falhas. CI `--reproducible`: `PASS` na primeira tentativa ([resumo](lot041-r1/ci-summary.json)).

## 5. Evidências afetadas (P02)

Afetadas: etapas em que um script do Python da Store iniciou programa fora do pacote dentro de `contained.py`. Os resultados funcionais continuam válidos; o que fica comprometido é a afirmação de que os descendentes rodaram sob os tetos de CPU, memória e processos (tempo e pisos de RAM valiam, pois dependem do supervisor).

| Lote | Evidência | Afetada? | Revalidação no R1 |
|---|---|---|---|
| anteriores ao 037 (TK, LAB) | sem `contained.py`; trabalhadores do Toolkit são o Python do mesmo pacote, criados no job, sem descendentes | não | — |
| 037 | etapas `dotnet` diretas | não | — |
| 038 | `contained-tests` (netos Python do mesmo pacote); regressão do Toolkit (cenários com venv) | só os cenários com venv do Toolkit | Toolkit `218`, `4` SKIP, `0` falhas, `126` processos no job ([resumo](lot041-r1/toolkit-summary.txt)) |
| 039 | `interruption` (`dotnet` do SaveTool); Toolkit | sim | `58` verificações, `30` processos no job |
| 040 | `simlab-end-to-end` (`dotnet`); Toolkit | sim | `72/72`, `51` processos no job; `644/644` |
| 041 | `client-end-to-end` (`dotnet`); Toolkit | sim | `1.113` verificações, `9` processos no job; Godot já era contido (`3` processos) |

Os registros dos LOTE-038 a 041 são preservados e recebem adendo. Código de Core, contratos, Simulation Lab e cliente não mudou desde então; a revalidação usa o commit atual.

## 6. Falhas do Toolkit no LOTE-041 (P03)

Log original preservado em [`lot041-r1/toolkit-failed-run-lot041.log`](lot041-r1/toolkit-failed-run-lot041.log) (RAM livre mínima `1.537` MiB). As 28 entradas são **24 testes** (um com 5 subtestes).

| Grupo | Testes | Evidência | Classificação |
|---|---|---|---|
| reproduzidos | 16 | com `available_memory_mb` = 1.500 MiB falham com a mesma assinatura; com 6.000 passam ([reprodução](lot041-r1/reproduce_toolkit_floor.json)) | bloqueio legítimo do piso |
| coordenador em outro processo, log com `BLOCKED` ou mensagem do piso | 6 | a substituição não alcança outro processo; passam com RAM livre | bloqueio legítimo (pela mensagem) |
| coordenador em outro processo, sem mensagem direta | 2 (`0 != 1` no checkpoint; `KeyError 'created_pid'`) | ambos dependem de um coordenador que, na mesma execução, reportava o piso; passam com RAM livre | **inferido**, não comprovado |

Nenhum defeito real foi encontrado. Os testes do Toolkit usam o mesmo piso de 2.048 MiB e, ao rodar abaixo dele, recebem `BLOCKED` onde esperam outro estado; o supervisor só confere o piso no início da etapa. Isso é limitação dos testes (não distinguem `BLOCKED` por piso), não alterada aqui.

Uma execução da reprodução terminou com código `1` e saída vazia; a repetição sem alteração passou. Causa `UNKNOWN`.

## 7. Regressões, segurança e preservado

- CI completa (`147` + `38` + `53` testes C#, ponta a ponta, validação independente `154/154` e `644/644`, build reproduzível): `PASS`; os assemblies não mudaram.
- Toolkit: `218`, `4` SKIP, `0` falhas, código inalterado (`git diff` vazio em `toolkit/`).
- Segurança: o observador só encerra processos descendentes (pai conhecido e criação posterior) que estejam fora do job; handles mantidos evitam reutilização de pid; ambiente do venv é o do supervisor mais `__PYVENV_LAUNCHER__`; sem rede; sem dados pessoais nas evidências.

**Limitações:** um descendente que nasce **e** termina entre duas varreduras (50 ms) não é visto; se esteve fora do job, a fuga passa sem registro (a contabilidade do kernel mostra quantos estiveram dentro: `job_processes` ≥ `descendants_seen`). A política impede a fuga por padrão; código que pede explicitamente `ENABLE_PROCESS_TREE` só é acusado se viver ao menos uma varredura. Um venv iniciado **dentro** da árvore continua escapando e vira `BLOCKED`: use o interpretador base. Um host Windows.

Preservados: funcionalidades, contratos, dados, fórmulas, perfil Econômico, Frente A, `GATE-001/002/003`, tag `v0.1.54-lot041`. Sem push.

## Adendo do LOTE-041-R2

Registrado em 17/12/2026 (SRC-048); o texto acima é preservado. O R2 mostrou que a política herdada não atravessa a ativação de um app empacotado (Python da Store dentro da árvore) e eliminou a causa ao adotar o CPython convencional já instalado. O observador passou a ser fail-closed: a medida `unverified_exits` deixou de existir. As evidências deste registro ficam como estão; a revalidação com o novo supervisor está na [seção 6 do R2](LOT-041-R2-CONSOLIDATION.md#6-evidências-afetadas-e-bloqueio).
