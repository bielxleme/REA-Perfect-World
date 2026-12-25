# CI-RES-01-B — invalidação seletiva da CI local (LOTE051)

**Estado:** `LOCAL_CONSOLIDATED / HUMAN_ACCEPTANCE_RECORDED / REPRODUCIBLE_CI_PASSED / SELECTIVE_VALIDATED / VERIFIED_WITH_CAVEATS / NOT_COMMITTED` (encerramento documental da seção 8, `SRC-101`; a seção 7, `SRC-100`, e as anteriores são preservadas como histórico, e o texto anterior deste campo era `IMPLEMENTED_LOCAL / CORRECTED_LOCAL / TARGETED_TESTS_PASSED / FULL_CI_PENDING / NOT_COMMITTED`)
**Base:** `148617dade185935c7bfee98f45786d04139b7b2` (HEAD publicado; tag remota `v0.1.77-lot050b` → `91d574e`, não recriada nem alterada).
**Fonte:** `SRC-099` — autorização do proprietário, 25/12/2026, exclusivamente para a invalidação seletiva. Limpeza avançada de processos órfãos e perfil `ultra-economic` continuam **fora do escopo** (`PLANNED / NOT_STARTED`).
**Relação:** complementa [CI-RES-01-A](CI-RES-01-A.md) sem alterar seus critérios; `GOV-003` (reaproveitamento), `GOV-005` (avaliação prévia de ferramentas) e GD91/GD97 (testes proporcionais; P0 integridade).

## 1. Escopo entregue

- `game/tools/ci_selective.py` (novo): mapa explícito de insumos, impressão digital por etapa, registros selados, armazenamento imutável de objetos por SHA-256, validação SQLite e reuso transacional.
- `game/tools/ci_resume.py`: integração opcional (`selective=True`), selo `record_sha256` verificado na retomada, avanço (*roll-forward*) de reuso interrompido, ponteiro `last-passed.json`, `reset --keep-baseline` e contagem `reused` nos relatórios.
- `game/tools/ci.py` e `ci.ps1`: `--selective`/`-Selective` (só com `start`), `--input-map`/`inputmap` e `--keep-baseline`/`-KeepBaseline`; `--selective` com `--reproducible` é recusado.
- `game/tools/test_ci_selective.py` (novo) como 124ª etapa `ci-selective-tests`; `test_ci_resume.py` passa a exigir 124 etapas com identificadores únicos.

Sem `--selective` o comportamento é o da 01-A (todas as etapas executam); a contabilidade seletiva nunca reprova uma etapa: falhas dela tornam o registro apenas não reaproveitável.

## 2. Regras de reaproveitamento (todas obrigatórias)

1. A etapa tem política `reuse` em `POLICY_TABLE`. Sem mapeamento → `UNMAPPED`, sempre executa. `sdk`, `restore`, `vulnerabilities *` (base externa variável) e `contained-tests` (estado do host) são `ALWAYS`; `clean-restore`/`clean-build` são `NEVER`.
2. A impressão digital atual é idêntica à da mesma etapa na última execução `PASSED` (`last-passed.json`). Ela cobre: comando normalizado (caminhos de execução substituídos por `<ART>`, `<GAME>`, `<REPO>`, `<python>`…), `cwd`, código esperado, saídas declaradas, seeds e `seed_sources`; domínios do repositório da política; conteúdo de todo arquivo ou pasta do repositório citado nos argumentos; fechamento transitivo das importações locais de cada script `.py` (importação dinâmica → domínio `python` inteiro); árvore `bin/Release` inteira quando a etapa consome build; conteúdo, antes da etapa, dos grupos de artefatos citados (argumentos, saídas e seeds), o que propaga dependências transitivas por conteúdo; motor da CI (`ci.py`, `ci_resume.py`, `ci_selective.py`, `contained.py` e suas importações reais, transitivas, inclusive dinâmicas com nome literal; carga dinâmica não resolvível no motor → domínio `python` inteiro; ver seção 7); ferramentas; dependências; versão do SDK; e ambiente (plataforma, versão do Windows, Python, limites do perfil `ECONOMIC`, `godot_enabled` e as variáveis de `ENV_KEYS`, incluindo `PATH`).
3. O registro de referência está selado (`record_sha256` confere), aprovado, `reusable`, com o mesmo esquema e código de saída esperado; execuções `FAILED`, `BLOCKED` ou pausadas nunca são referência.
4. Cada artefato a reaproveitar, inclusive logs, existe no armazenamento de objetos da referência, confere com o SHA-256 e, se for SQLite (bancos e seeds), passa em `PRAGMA integrity_check` (aberto `immutable=1`, somente leitura). O `build` só é reaproveitado se a árvore `bin/Release` atual for idêntica à aprovada.
5. Insumo ausente, ilegível, desconhecido, argumento fora do repositório e dos artefatos, leitura de build sem política, SDK desconhecido, efeitos fora dos grupos declarados, alteração da árvore de build ou do repositório durante a etapa → `UNPROVEN`: a etapa executa e não vira referência.

O reuso copia os objetos verificados para o armazenamento da própria execução antes de tocar os artefatos e grava `active-step.json` (`mode: reuse`). Interrupção durante a aplicação → `PAUSED`; a retomada conclui o reuso a partir desses objetos (`recovered: true`) ou bloqueia se algum objeto não conferir. Cada execução aprovada fica autossuficiente e passa a ser a nova referência.

Preservados sem mudança: `--reproducible` (executa todas as etapas), checkpoints e retomada `fail-closed` da 01-A, pausa cooperativa e por memória, pisos `2048/1024 MiB`, limites do job, `StateLock`, estado fora do repositório e `summary.compact.json` < 2 KiB.

## 3. Avaliação de reaproveitamento (`GOV-005`)

Sem pesquisa externa, instalação ou execução de ferramentas novas. Reutilizados: `ci_resume.py`/`contained.py` (plano, execução contida, checkpoints) e `toolkit.core.foundation` (`canonical`, `file_hash`, `load_json`). Não adotados: o cache de `toolkit.batch.processor` (exige o modelo de *workers* do Toolkit, incompatível com o executor de etapas) e sistemas de build incrementais genéricos (Bazel, Ninja, make, ccache, build incremental do .NET), avaliados apenas por características conhecidas: exigiriam dependências novas ou redeclarar as 124 etapas sem cobrir Godot, seeds SQLite e os critérios da CI. Compatibilidade: biblioteca padrão do Python 3.13; segurança: somente leitura no repositório; procedência: código próprio.

## 4. Evidências locais (25/12/2026)

| Verificação | Resultado |
|---|---|
| `test_ci_selective.py` | **22/22 PASS** (10,5 s) |
| `test_ci_resume.py` | **11/11 PASS** (7,3 s), plano real com 124 etapas e identificadores únicos |
| Auditoria a seco do plano real (somente leitura) | 108 etapas `reuse` com impressão digital comprovada, 14 `ALWAYS`, 2 `NEVER`, 0 `UNMAPPED`; custo do cálculo das 124 impressões: 15,6 s |
| CLI | `inputmap` (20 políticas), `status` retrocompatível; `--selective` sem `--start` e `-Selective -Reproducible` recusados |
| CI integral | **não executada** (`PENDING`, a cargo do proprietário — seção 5) |

Os 22 testes cobrem: alteração isolada (script Godot e dados do cliente refazem exatamente seus leitores), dependência transitiva (DLL nova invalida consumidores e os consumidores dos seus artefatos; recompilação com DLL idêntica mantém os consumidores), objeto ausente ou adulterado, selo adulterado, seed SQLite corrompido, mudança de ferramenta, de ambiente e do motor da CI, domínio/arquivo ausente, argumento fora do repositório, SDK desconhecido, efeito colateral fora dos grupos, regravação do repositório durante a etapa (só `mtime` mantém o reuso; conteúdo novo o anula), pausa e retomada em execução seletiva, reuso interrompido com avanço na retomada, objeto preparado corrompido (bloqueio), selo de checkpoint adulterado na retomada, execução com falha nunca vira referência, `reset --keep-baseline` e ponteiro inseguro.

## 5. Validação a cargo do proprietário

A execução `20261225T032202Z-f5e6e99c` é anterior à 01-B e não serve de referência. A primeira execução reproduzível integral cria a referência e é também o aceite da entrega (critérios inalterados, agora `124/124`):

```powershell
# <REPO> = raiz do repositório; <TOOLS> = pasta local das ferramentas isoladas (SDK .NET 10.0.405 e PyDeps b1)
Set-Location '<REPO>'
$env:REA_PYTHON = "$env:LOCALAPPDATA\Programs\Python\Python313\python.exe"
$env:REA_DOTNET = '<TOOLS>\dotnet-sdk-10.0.405\dotnet.exe'
$env:REA_PYDEPS = '<TOOLS>\rea-pydeps-b1'
$env:REA_GODOT  = (Get-ChildItem "$env:LOCALAPPDATA\Microsoft\WinGet\Packages" -Recurse -Filter 'Godot*console*.exe' | Select-Object -First 1).FullName
# 1) Validação integral (referência): esperado PASS 124/124, reused=0
.\game\tools\ci.ps1 start -Reproducible
# 2) Reuso sem alterações (na mesma sessão do PowerShell): esperado PASS 122/122 (sem clean-restore/clean-build), reused=108, ran=14
.\game\tools\ci.ps1 start -Selective
# 3) Reuso parcial: alterar só um script do cliente Godot; devem executar apenas as 14 ALWAYS, godot-*, *-godot-check e
#    independent-validation; build, testes .NET, headless e *-end-to-end devem aparecer como REUSED
Add-Content game\client\region.gd "`n# sonda LOTE051"
.\game\tools\ci.ps1 start -Selective
git checkout -- game/client/region.gd
# 4) Decisões por etapa da última execução
$run = (Get-Content "$env:LOCALAPPDATA\Rea\ci-state\current-run.json" | ConvertFrom-Json).run_id
Get-ChildItem "$env:LOCALAPPDATA\Rea\ci-state\runs\$run\checkpoints" | ForEach-Object { $r = Get-Content $_.FullName -Raw | ConvertFrom-Json; '{0,-40} {1,-8} {2}' -f $r.step_id, $(if ($r.reused) { 'REUSED' } else { 'RAN' }), $r.selective.reason }
```

Durante as esperas, `.\game\tools\ci.ps1 status`, `pause` e `resume` funcionam como na 01-A. A sonda do passo 3 deve ser revertida antes de qualquer commit.

## 6. Riscos e limitações

- **Leitura não declarada:** dependências entre etapas são provadas pelos grupos de artefatos citados nos argumentos; um script que lesse outro grupo sem citá-lo escaparia da prova. Mitigação: auditoria do plano atual (sem casos), verificação de efeitos fora dos grupos e aceite de lote sempre reproduzível integral.
- **Desempenho não remedido:** etapas reaproveitadas não repetem medições de tempo (por exemplo, `godot-drops-crowd`); valem as da referência, registradas em `baseline_measures`.
- **Cache por `(tamanho, mtime_ns)`** da árvore `bin/Release` dentro de uma execução; o reuso do `build`, o registro pós-build e a confirmação de efeitos colaterais usam hash integral (o `mtime` é só filtro rápido, também no repositório).
- **Ambiente estrito:** mudança de `PATH`, versão do Windows ou terminal com variáveis diferentes anula o reuso (conservador por desenho).
- **Disco:** cada execução guarda cerca de 30 MiB de objetos além dos artefatos; execuções antigas continuam acumulando como na 01-A (`reset -KeepBaseline` limpa).
- **Custo fixo:** cerca de 20–40 s por execução integral para calcular impressões e armazenar objetos.
- **Versão formal** da documentação mantida em `0.1.76-ci-res01a` (o validador exige esse valor); nova versão/tag depende do proprietário.

## 7. Correção — invalidação seletiva real anulada pelo motor (`SRC-100`, 25/12/2026)

As seções 1–6 descrevem o código anterior à correção e são preservadas como histórico.

**Execuções do proprietário (evidências preservadas em `%LOCALAPPDATA%\Rea\ci-state\runs`, sem reset):**

| Execução | Modo | Resultado |
|---|---|---|
| `20261225T153640Z-8e5fbb84` | `-Reproducible` | PASS `124/124`, `ran=124`, `reused=0`, `1.399,2 s`, `leftovers=0`, job máx. `399,0 MiB`, livre mín. `3.880 MiB` |
| `20261225T160149Z-57ae070d` | `-Selective`, sem alterações | PASS `122/122`, `ran=14`, `reused=108`, `45,0 s`, `leftovers=0`, job máx. `399,9 MiB`, livre mín. `4.844 MiB` |
| `20261225T161025Z-b502a779` | `-Selective`, comentário temporário em `game/tools/validate_simlab.py` | PASS `122/122`, `ran=122`, `reused=0`, `1.360,2 s` — **esperado `ran=18`, `reused=104`** |

**Causa raiz (comprovada):** `python_closure` seguia, além das importações, todo texto `<nome>.py` existente em `tools/`. Aplicada ao motor, ela incorporava os 21 scripts de etapa citados no plano de `ci_resume.py`: o fechamento do motor tinha 52 arquivos, incluindo todos os `test_*.py`, `validate_*.py` e `validate_simlab.py`. Como o motor entra na impressão de todas as etapas, qualquer edição em um script de etapa invalidava as 108. Evidências: a referência escolhida estava correta (`57ae070d`, 108 registros reaproveitáveis); 0 de 108 impressões coincidiram, embora as listas de insumos por etapa fossem idênticas; ferramentas, dependências, ambiente e SDK `10.0.405` iguais; `source_tree_hash` (identidade global) mudou como esperado, mas só serve à retomada e não entra nas impressões. Agravante de auditoria: o motivo "inputs changed since baseline" era sobrescrito no registro final.

**Correção:**

1. O motor segue somente importações reais pela AST (`import`, `from … import`, `importlib.import_module`/`__import__`/`runpy.run_module` com nome literal, `runpy.run_path`/`spec_from_file_location` com caminho literal). Não há exclusão por padrão de nome: os scripts de etapa saem do motor porque o motor não os importa, e continuam rastreados como insumo de cada etapa (incluindo textos `.py`, necessários quando um script chama outro por subprocesso). Carga dinâmica não resolvível (nome não literal, `exec`, `eval`, `compile`) inclui o domínio `python` inteiro, também no motor. Fechamento real do motor: 23 arquivos (`ci.py`, `ci_resume.py`, `ci_selective.py`, `contained.py` e `toolkit/…`), sem carga dinâmica.
2. Cada registro guarda `components` (digest por componente: `engine:<arquivo>`, `file:<arquivo>`, `domain:<nome>`, ferramentas, ambiente, grupos…); a recusa de reuso fica em `reuse_rejection` e `changed_components`, sem ser sobrescrita pelo motivo de armazenamento (`reason`).
3. Esquema `rea.ci.selective/2`: registros anteriores (inclusive os da referência atual) são recusados como "schema differs"; é preciso nova referência reproduzível.

**Testes direcionados (sem CI integral):** `test_ci_selective.py` **27/27 PASS**; `test_ci_resume.py` **11/11 PASS**; auditoria a seco do plano real 108/14/2/0. Novos testes: script de etapa citado pelo motor refaz só quem o usa, com `changed_components = [file:game/tools/client_step.py]`; motor real sem scripts de etapa e com dependências transitivas reais (`contained.py`, `toolkit/`); mudança em módulo importado e em módulo carregado dinamicamente pelo motor invalida todas as etapas; carga não resolvível no motor liga-o ao domínio `python`; detecção estrutural de cargas dinâmicas. Sonda a seco no plano real (hash alterado em memória, nada gravado): `validate_simlab.py` → 4 etapas (`ci-resume-tests`, `ci-selective-tests`, `simlab-end-to-end`, `independent-simlab-validation`; 18 executadas), `contained.py` e `toolkit/batch/processor.py` → 108, `game/client/region.gd` → 26 `godot-*`.

**Procedimento do proprietário (nova referência e testes seletivos):**

```powershell
Set-Location '<REPO>'
# REA_PYTHON / REA_DOTNET / REA_PYDEPS / REA_GODOT como na seção 5
function Show-Decisions {
  $run = (Get-Content "$env:LOCALAPPDATA\Rea\ci-state\current-run.json" | ConvertFrom-Json).run_id
  Get-ChildItem "$env:LOCALAPPDATA\Rea\ci-state\runs\$run\checkpoints" | ForEach-Object { Get-Content $_.FullName -Raw | ConvertFrom-Json } |
    Where-Object { -not $_.reused } | ForEach-Object { '{0,-34} {1}' -f $_.step_id, (($_.selective.changed_components | Select-Object -First 4) -join ', ') }
}
# 1) Nova referência (esquema /2): PASS 124/124, reused=0
.\game\tools\ci.ps1 start -Reproducible
# 2) Sem alterações: PASS 122/122, ran=14, reused=108
.\game\tools\ci.ps1 start -Selective
# 3) Sonda reversível em validate_simlab.py: ran=18, reused=104
$f = 'game\tools\validate_simlab.py'; $bak = "$env:TEMP\rea-lote051-validate_simlab.py.bak"
Copy-Item $f $bak; $orig = (Get-FileHash $f).Hash
Add-Content $f "`n# sonda LOTE051"
.\game\tools\ci.ps1 start -Selective; Show-Decisions
Copy-Item $bak $f -Force; if ((Get-FileHash $f).Hash -ne $orig) { throw 'reversao falhou' }
# 4) Após reverter: as mesmas 4 etapas reexecutam (referência = execução da sonda); depois estabiliza em ran=14
.\game\tools\ci.ps1 start -Selective; Show-Decisions
.\game\tools\ci.ps1 start -Selective
git status --short game/tools
```

## 8. Encerramento documental da invalidação seletiva (`SRC-101`, 25/12/2026)

Somente documentação: nenhum código funcional alterado e nenhuma CI, reset, commit, tag ou push executados no encerramento. As seções 1–7 são preservadas como histórico.

### 8.1 Validações finais aprovadas

Tempos “reais” são os informados pelo proprietário; `elapsed_s` de `summary.compact.json` é menor por não incluir o custo fixo fora das etapas (seção 6).

| Execução | Modo | Resultado | Tempo real (proprietário) | `elapsed_s` (compacto) |
|---|---|---|---|---|
| `20261225T194942Z-50b6aca4` | `-Reproducible` | PASS `124/124`, `ran=124`, `reused=0`, `leftovers=0`, livre mín. `4.526 MiB`, job máx. `398,9 MiB` | `1.424,415 s` | `1.393,0 s` |
| `20261225T201832Z-5f07c7ba` | `-Selective`, sem alterações | PASS `122/122`, `ran=14`, `reused=108`, `leftovers=0` | `64,970 s` | `43,4 s` |
| `20261225T211310Z-8a0e5ae4` | `-Selective`, sonda em `validate_simlab.py` | PASS `122/122`, `ran=18`, `reused=104`, `leftovers=0` | `119,991 s` | `98,1 s` |
| `20261225T214425Z-011532a2` | `-Selective`, após reverter a sonda | PASS `122/122`, `ran=18`, `reused=104`, `leftovers=0` | `114,859 s` | `93,6 s` |
| `20261225T214704Z-35db4622` | `-Selective`, estabilização | PASS `122/122`, `ran=14`, `reused=108`, `leftovers=0` | `64,375 s` | `42,9 s` |

As cinco execuções foram conferidas de forma somente leitura nos resumos compactos (cadeia de referências: `50b6aca4` → `5f07c7ba` → `8a0e5ae4` → `011532a2` → `35db4622`, `last-passed.json` em `35db4622`); `50b6aca4` foi lida na cópia de segurança, pois o `reset -KeepBaseline` posterior à falha a removeu do estado ativo.

**Quatro etapas invalidadas pela sonda** (`changed_components = [file:game/tools/validate_simlab.py]`, 18 executadas = 14 sempre executadas + 4): `ci-resume-tests`, `ci-selective-tests`, `simlab-end-to-end`, `independent-simlab-validation`. Na reversão as mesmas quatro reexecutam (a referência passa a ser a execução da sonda) e a estabilização volta a `ran=14`. Correção da seção 7 confirmada: a sonda que antes refazia `122` etapas (`b502a779`) agora refaz `18`.

**Economia de tempo real no cenário sem alterações:** `1 − 64,970 / 1.424,415 = 95,4%` (`5f07c7ba`) e `1 − 64,375 / 1.424,415 = 95,5%` (`35db4622`). O valor de `95,5%` autorizado pelo proprietário corresponde à estabilização; `5f07c7ba` calcula `95,4%` (arredondamento a uma casa; divergência registrada, não ajustada). Sonda: `91,6%` (`119,991 s`); reversão: `91,9%` (`114,859 s`).

**Processos residuais:** `leftovers=0` em todas as cinco execuções; consulta somente leitura posterior não encontrou `dotnet`, `MSBuild`, `VBCSCompiler`, `python` nem `godot`. **Restauração:** `game/tools/validate_simlab.py` sem diferença no `git status` e SHA-256 `2B919BEE305E868C40C5F2F3FE8FAB5DCFC663439AE5434C899DE90DC221163F`, o mesmo confirmado após o `reset`.

### 8.2 Histórico preservado (cronologia)

1. **Falha inicial (`SRC-100`):** a sonda `b502a779` refez `122` etapas por o fechamento do motor absorver os scripts de etapa; correção (seção 7) e nova referência reproduzível `50b6aca4`.
2. **Bloqueio do supervisor:** a execução `20261225T204256Z-d88b235a` (baseline `5f07c7ba`) parou em `BLOCKED 10/122`, etapa `vulnerabilities Rea.Core.Tests`: `descendant remoting_desktop.exe (61560) could not be opened (5)`, com `leftovers=0`. O processo pertence ao Chrome Remote Desktop (serviço em sessão 0, acesso negado); a causa mais provável é reutilização de PID (inferência, sem prova direta). A retomada foi recusada por falta de comprovação de compatibilidade dos insumos; a sonda foi revertida e o SHA-256 de `validate_simlab.py` confirmado.
3. **Backup e reset:** cópia integral de `ci-state` para pasta privada externa ao repositório (`%USERPROFILE%\Documents\Rea-backups\ci-state-20261225T210854Z`), `10.094` arquivos e SHA-256 idênticos; só então `ci.ps1 reset -KeepBaseline`, que removeu apenas `d88b235a` do estado ativo (preservada na cópia, com as demais execuções `8e5fbb84`, `57ae070d`, `b502a779`, `f5e6e99c`, `50b6aca4`, `5f07c7ba`). `last-passed.json` e os `1.006` arquivos de `5f07c7ba` mantidos.
4. **Pausa por memória e retomada bem-sucedida:** informadas pelo proprietário no ciclo de validação (pisos `2048/1024 MiB` da 01-A); os resumos das cinco execuções finais não registram bloqueio e este encerramento não reexaminou o log da pausa.
5. **Validações finais:** tabela 8.1.

### 8.3 Riscos residuais e pendências

- **Reutilização de PID (`PENDING`, avaliação técnica posterior):** em `contained.py` (`_discover`) o descendente é aberto antes de conferir pai e horário de criação, e qualquer recusa de abertura (erro `5`) bloqueia a execução; um PID reaproveitado de processo privilegiado pode gerar falso `BLOCKED`. Supervisor **não modificado**; mitigação operacional: não manter o serviço do Chrome Remote Desktop ativo durante a CI.
- **Dependências não declaradas:** um script que leia grupo de artefatos sem citá-lo nos argumentos escapa da prova de dependência (seção 6); o aceite de lote continua sendo a execução reproduzível integral.
- **Retomada após `BLOCKED`:** exige comprovar a compatibilidade dos insumos; na ausência dela, o caminho seguro é o descrito em 8.2 (backup, `reset -KeepBaseline`, nova sonda).
- **Limpeza avançada de órfãos e perfil `ultra-economic`:** `PLANNED / NOT_STARTED`, fora do escopo.
- **Divergência de arredondamento** de `95,4%` × `95,5%` e a diferença entre tempo real e `elapsed_s` (8.1) preservadas como informadas.
- **Publicação:** `LOTE051` não commitado, sem tag nem push; versão formal mantida em `0.1.76-ci-res01a`.
