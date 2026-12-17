# LOTE-041-R3 — Finalização do R2: garantia restrita, limpeza robusta e checkpoint consolidado

**Estado:** `IMPLEMENTED / VERIFIED_WITH_CAVEATS`. Revalidações contidas executadas com o CPython convencional. A validação real de uma fuga proposital fica `BLOCKED` (item 4).
**Versão documental:** `v0.1.57-lot041-r3`. É o checkpoint consolidado do LOTE-041, R1, R2 e R3.
**Fonte:** SRC-049 (autorização do proprietário, 17/12/2026; execução local). Fora do escopo: P04–P06, B6 e implementação da monetização.

## 1. Decisões do proprietário

| ID | Decisão `APPROVED` | Cumprimento |
|---|---|---|
| D41R3-01 | Garantia de contenção só para ferramentas e rotas conhecidas, autorizadas e validadas; sem sandbox universal | seção 2 |
| D41R3-02 | P08/P09: handles fechados em todas as exceções, limpeza dos demais descendentes continua, erros originais preservados, encerramento comprovado | seção 3 |
| D41R3-03 | P10: documentar e restringir rotas não garantidas, inclusive caminho absoluto de app empacotado; filtragem do PATH não é garantia | seção 2 |
| D41R3-04 | P11: sem fuga proposital real sem controles de recursos efetivos e independentes; testes simulados; validação real `BLOCKED` | seção 4 |
| D41R3-05 | Generalizar caminhos locais nas evidências e no histórico dos três commits não publicados, preservando originais e o histórico publicado | seção 5 |
| D41R3-06 | Revalidar com o CPython convencional só com RAM suficiente, sem encerrar aplicativos, flexibilizar limites ou repetir tentativas bloqueadas | seção 6 |
| D41R3-07 | Preservar Toolkit, funcionalidades, contratos, Frente A, gates e decisões; checkpoint e tag anotada, sem push; sem novas ferramentas | seção 7 |

## 2. Escopo da garantia (itens 1 e 3)

| Rota | Garantia |
|---|---|
| raiz = CPython convencional (`REA_PYTHON` ou o interpretador do supervisor), `REA_DOTNET` ou `REA_GODOT` | **garantida e validada**: nasce suspensa, no job, com a política de árvore; descendentes comuns não saem do job sem `BREAKAWAY_OK`, que é recusado |
| raiz = qualquer outro executável | **recusada** antes de criar processo (`root is not a known, validated tool`) |
| raiz = app empacotado (`WindowsApps`) | **recusada** antes de criar processo |
| descendente que chama um app empacotado por **nome** | o PATH da árvore não tem `WindowsApps`, o que reduz o alcance. **Não é garantia**: o programa pode montar o caminho sozinho |
| descendente que chama um app empacotado por **caminho absoluto** | **não garantida**: o app nasce fora do job. Só é detectado pelo observador (varredura a cada 50 ms), encerrado e `BLOCKED`. Se nascer e terminar entre duas varreduras, passa sem registro |
| processos criados por serviços (Agendador, WMI, COM fora do processo) | **fora do escopo**: não são descendentes |

Use o supervisor só com as ferramentas validadas acima. Ele não é uma sandbox para código arbitrário.

## 3. Limpeza (item 2)

| Problema no R2 | Correção |
|---|---|
| handle aberto vazava se a leitura do pai, do job ou do pacote falhasse antes de o processo ser registrado | o handle é fechado antes de propagar a falha; depois do registro, `close()` o fecha |
| a primeira falha de encerramento interrompia os demais | todos são tentados; as falhas são reunidas num `BLOCKED` |
| se a descoberta falhasse no meio do encerramento, os já conhecidos ficavam sem encerrar | os já conhecidos são encerrados antes de a falha subir |
| uma falha de limpeza no `finally` substituía o erro original | `cleanup()` executa todas as ações (fim do job, descendentes, handles, job) e anexa as falhas como notas do erro original; sem erro original, levanta `BLOCKED` |
| o CLI mostrava só a mensagem | `describe()` imprime o erro e as notas (CI e `contained.py`) |

O encerramento continua comprovado pela espera de cada processo e pela confirmação do kernel de que o job ficou vazio. Ajuste num teste do LOTE-038: com tempo esgotado e encerramento não confirmado, o motivo exibido agora é o original (`exceeded 1 s`), e `termination not confirmed` vem como nota. O bloqueio continua.

## 4. Fuga proposital (item 4)

Um processo que sai do job fica sem nenhum teto de CPU, memória ou processos até ser encerrado. Não há controle independente que o limite: um job externo não o alcança. Por isso a etapa `escape-tests` e o caso real com o Python da Store foram **removidos**. Fuga, fuga concorrente, falha de encerramento, falhas de verificação e reutilização de pid são exercitados com um sistema simulado: 15 casos do R2 e 7 novos. **A validação real de uma fuga fica `BLOCKED`.** A sonda do R2 (`lot041-r2/probe_routes.py`) continua registrada como histórico e não deve ser executada.

## 5. Caminhos locais e histórico (item 5)

| Commit original (preservado) | Reescrito | Mudança |
|---|---|---|
| `22810d4` (LOTE-041, tag `v0.1.54-lot041`) | `22810d4` | nenhuma (sem caminhos locais) |
| `13c1dbc` (R1, tag `v0.1.55-lot041-r1`) | `4b61256` | `lot041-r1/toolkit-failed-run-lot041.log`: repositório → `<repo>`, pacote da Store → `<store-python>` |
| `237390e` (R2, tag `v0.1.56-lot041-r2`) | `d591e59` | mesma generalização na seção 7 do registro do R2 |

Os originais continuam locais no ramo `lot041-original` e nas tags antigas, que não foram movidas. O histórico publicado (`origin/main` = `3d3fd8d`) não foi alterado. Uma primeira tentativa também alterou documentos antigos já publicados (TK-03, LOTE-008, LOTE-009); ela foi descartada antes deste registro, e esses documentos seguem como estavam, com caminhos locais anteriores ao LOTE-041. Decisão do proprietário: generalizá-los, se desejar, num commit novo. As evidências novas (`lot041-r3/`) usam `<python.org>`.

## 6. Revalidação (item 6)

RAM livre conferida antes de cada execução: 4.460 a 4.850 MiB. Nada foi encerrado; o perfil Econômico foi mantido.

| Evidência | Resultado |
|---|---|
| CI `--reproducible` ([resumo](lot041-r3/ci-summary.json)) | `PASS`; testes do supervisor `48` (26 com processos reais + 22 simulados); C# `147` + `38` + `53`; `interruption` `58`; protocolo do cliente `1.113`; Godot `670` + `670`; validação independente; build reproduzível |
| regressão do Toolkit ([resumo](lot041-r3/toolkit-summary.txt)) | `218`, `4` SKIP, `0` falhas; `126` processos no job, `123` vistos pelo observador |
| primeira CI do R3 | falhou num teste do LOTE-038 por causa da mudança de comportamento da seção 3 (não foi bloqueio); teste ajustado e CI executada de novo |

A diferença entre `job_processes` e `descendants_seen` são processos de vida curta **dentro** do job (contados pelo kernel). As revalidações cobrem as evidências afetadas do R1/R2 (seção 6 do R2). As duas ocorrências inferidas do Toolkit e a execução sem saída continuam **não conclusivas**.

## 7. Preservado e limitações

Preservados: Toolkit (inalterado), funcionalidades, contratos, dados, fórmulas, Frente A, `GATE-001/002/003`, decisões anteriores, todas as tags. Nenhuma ferramenta nova; sem push.

Limitações: as rotas não garantidas da seção 2; validação real de fuga `BLOCKED`; um host Windows; o observador é complementar e não substitui a prevenção.
