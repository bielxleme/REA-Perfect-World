# LOTE-041-R2 — Eliminação estrutural da fuga, observador fail-closed e revisão de privacidade

**Estado:** `IMPLEMENTED / VALIDATION_BLOCKED`. O código e os testes simulados estão concluídos; as revalidações contidas estão `BLOCKED` pelo piso de RAM (seção 6). P07–P11 apenas; P04–P06, B6, P6 e monetização fora do escopo.
**Versão documental:** `v0.1.56-lot041-r2` (base: `v0.1.55-lot041-r1`, `13c1dbc`; tags anteriores preservadas).
**Fonte:** SRC-048 (autorização do proprietário, 17/12/2026; execução local).

## 1. Decisões do proprietário

| ID | Decisão `APPROVED` | Cumprimento |
|---|---|---|
| D41R2-01 | GOV-005: interpretadores convencionais já instalados e alternativas à Store; priorizar a eliminação estrutural; nada baixado, instalado ou substituído sem autorização | seção 2 |
| D41R2-02 | P07: reutilização de PID e identificação incorreta de descendentes | seção 3 |
| D41R2-03 | P08: falhas de enumeração, abertura e verificação em modo fail-closed | seção 3 |
| D41R2-04 | P09: encerramento comprovado dos descendentes, inclusive em abortos e fugas concorrentes | seção 3 |
| D41R2-05 | P10: prevenção antes da varredura; bloquear rotas sem contenção garantida; observador mantido como proteção complementar | seções 2–3 |
| D41R2-06 | P11: controles de segurança e recursos nos testes de fuga proposital | seção 4 |
| D41R2-07 | Revalidar só evidências afetadas; manter como não conclusivas as duas ocorrências inferidas do Toolkit e a execução sem saída | seção 6 |
| D41R2-08 | Revisar logs, relatórios e captura de tela dos LOTES 041/R1/R2 quanto a informações privadas | seção 7 |
| D41R2-09 | Preservar limites Econômicos, funcionalidades, contratos, Toolkit, Frente A e gates; commit e tag anotada, sem push | seção 8 |

## 2. GOV-005 e eliminação estrutural (P10)

Sondas locais durante o desenvolvimento, em perfil de sonda (300 MiB, 8 processos, 20 s, sem pisos), com o supervisor deste lote, exceto a 4ª linha (supervisor do R1). O roteiro reproduzível é [`probe_routes.py`](lot041-r2/probe_routes.py):

| Rota | Resultado |
|---|---|
| raiz convencional → `cmd` → `ping` | 3 processos no job |
| raiz convencional; filho pede `ENABLE_PROCESS_TREE` (fuga) | o `cmd` **fica no job**; encerrado com ele |
| raiz convencional → Python da Store (alias) → `cmd` | o **próprio** Python da Store nasce fora do job; acusado e encerrado: `BLOCKED` |
| Python da Store → Python da Store → `cmd` (supervisor do R1) | o `cmd` sai do job: a política herdada não atravessa a ativação de um app empacotado |
| executar `python.exe` do pacote pelo caminho real | negado pelo Windows (ACL de `WindowsApps`) |

Conclusão: a fuga é própria de **apps empacotados**. Processo comum não sai do job sem `BREAKAWAY_OK` (recusado desde o R1). Logo, a causa só é eliminada sem nenhum app empacotado na árvore.

| Alternativa (já instalada; nada baixado) | Avaliação | Decisão |
|---|---|---|
| CPython 3.13.17 do python.org (`%LOCALAPPDATA%\Programs\Python\Python313`) | Authenticode válido (Python Software Foundation); sem pacote; mesma versão menor do da Store; dependências de `REA_PYDEPS` importam (jsonschema 4.26.0) | **adotado** (via `REA_PYTHON` ou executando a CI com ele) |
| CPython 3.12.14 gerenciado pelo uv | sem assinatura; versão menor diferente das dependências cp313 | não adotado |
| `py.exe` (lançador do python.org) | resolve para o mesmo 3.13.17; nada acrescenta | não necessário |
| executável do pacote da Store por caminho direto | negado pelo sistema | inviável |
| copiar o interpretador da Store | seria substituir interpretador | não feito (exige autorização) |
| instalar outro Python | desnecessário | não proposto |

Regras novas em `game/tools/contained.py` (prevenção):

| Regra | Momento |
|---|---|
| raiz cujo executável é de `WindowsApps` (alias ou pacote) é recusada | antes de criar qualquer processo |
| a raiz nasce **suspensa**; só roda depois de conferidos job, identidade de pacote e árvore | antes de executar |
| o PATH da árvore não contém pastas `WindowsApps` (nomes como `python` não alcançam os aliases) | na criação |
| app empacotado visto na árvore é rota não garantida: encerrado e `BLOCKED` | ao ser visto |
| `ci.py` e `test_contained.py` recusam um interpretador da Store | antes da primeira etapa |

## 3. Observador complementar (P07–P09)

| Item | Antes (R1) | Agora (R2) |
|---|---|---|
| P07: pid do instantâneo reaproveitado antes da abertura | aceito se nascido depois do pai | o pai é lido do **próprio processo** (handle aberto fixa o pid); diferente do instantâneo, é descartado sem ser encerrado |
| P07: pid da lista do job reaproveitado | aceito como membro | só entra se o kernel confirmar que está no job |
| P07: pai que terminou antes de ser aberto | mantido como pai sem handle (pid não fixado) | não existe mais: todo membro conhecido tem handle |
| P08: descendente terminou antes de ser aberto | contado (`unverified_exits`) | `BLOCKED` |
| P08: leitura do instantâneo falha no meio | lista parcial aceita em silêncio | `BLOCKED` |
| P08: identidade de pacote, pai, estado ou lista do job ilegíveis | — | `BLOCKED` |
| P09: fuga concorrente (filho criado enquanto o pai fugido é encerrado) | só os já vistos eram encerrados | descoberta e encerramento repetidos até nada novo aparecer (máximo 20 rodadas, senão `BLOCKED`) |
| P09: abortos | encerrava os fugidos já vistos | `finish()` repete a descoberta depois do encerramento do job e acusa o que for novo |

Membro do job que termina entre a lista do kernel e o instantâneo não é falha: o kernel já o confirmou dentro (só naquela varredura). Medida `unverified_exits` removida (sempre seria `BLOCKED`).

## 4. Testes de fuga proposital (P11)

Antes: a etapa `escape-tests` do R1 rodava **sem job** (`contained: false`). Agora ela roda pelo supervisor no perfil Econômico (CPU, memória, processos, tempo, pisos de RAM, saída e prioridade). Só a acusação de fuga muda: o observador da etapa **encerra e conta** (`unsafe_ended`) o que sair do job, sem bloquear, porque a fuga é o objeto do teste. O caso restante dispara um Python da Store por alias e um `ping` de até 30 s; o teste exige que o processo fugido e os filhos dele estejam mortos. Sem alias da Store no host, o caso fica `SKIP`.

## 5. Testes

| Conjunto | Casos | Situação |
|---|---|---|
| `PidTests`, `FailClosedTests`, `EndingTests` (sistema simulado, sem processos) | 15 | **aprovados**, executados diretamente (nenhum processo filho) |
| demais testes do supervisor (processos reais) | 26 + 1 de fuga | `BLOCKED` (seção 6) |

## 6. Evidências afetadas e bloqueio

| Evidência | Afetada pelo R2? | Situação |
|---|---|---|
| CI completa e testes do supervisor do R1 (`lot041-r1/ci-summary.json`) | sim: o supervisor e o interpretador mudaram | revalidação `BLOCKED` |
| regressão do Toolkit do R1 (`lot041-r1/toolkit-summary.txt`) | sim: interpretador muda para o python.org | revalidação `BLOCKED` |
| reprodução P03 (`lot041-r1/reproduce_toolkit_floor.*`) | não: mede o piso de RAM dentro do processo | mantida |
| 2 ocorrências inferidas do Toolkit; execução da reprodução sem saída | não | **não conclusivas**, sem alteração |
| evidências dos LOTE-039/040/041 revalidadas no R1 | não diretamente; dependem da CI acima | sem nova afirmação até a CI rodar |

**Bloqueio:** durante a execução, a RAM livre ficou entre 1.050 e 1.520 MiB por cerca de 15 minutos, abaixo do piso de 2.048 MiB, ocupada por aplicativos do proprietário (não encerrados). As tentativas com o python.org pararam no piso antes de iniciar qualquer etapa ([CI](lot041-r2/ci-attempt-blocked.log): 1.378 MiB; [Toolkit](lot041-r2/toolkit-attempt-blocked.log): 1.416 MiB; código 75). O piso não foi flexibilizado. Para revalidar com RAM livre ≥ 2.048 MiB:

```
set REA_PYTHON=%LOCALAPPDATA%\Programs\Python\Python313\python.exe
%REA_PYTHON% -B game/tools/ci.py --reproducible
%REA_PYTHON% -B game/tools/contained.py %REA_PYTHON% -B -m unittest discover -s toolkit/tests
```

## 7. Revisão de privacidade (041, R1, R2)

| Artefato | Achado | Ação |
|---|---|---|
| `lot041/client-screenshot.png` | só a área do jogo com dados sintéticos; sem barra de título, área de trabalho ou nomes | nenhuma |
| `lot041/*.json`, `toolkit-summary.txt`; `lot041-r1/*.json`, `*.txt` | sem caminhos de usuário, nomes, e-mails ou hosts | nenhuma |
| `lot041-r1/toolkit-failed-run-lot041.log` | nome de usuário já substituído por `<user>` no R1; restam caminhos do repositório (`<repo>`) e da pasta do pacote da Store (versão) | mantidos: não são dados pessoais; revelam só a organização do host |
| commits `22810d4` e `13c1dbc` | nenhuma linha acrescentada com nome, e-mail ou `C:\Users` | nenhuma |
| `lot041-r2/*` | sem caminhos absolutos | nenhuma |

Antes de uma publicação, o proprietário decide se os caminhos do repositório e do pacote devem ser generalizados.

## 8. Preservado e limitações

Preservados: perfil Econômico, contratos, dados, fórmulas, Frente A, `GATE-001/002/003`, Toolkit (inalterado), tags `v0.1.54-lot041` e `v0.1.55-lot041-r1`. Sem push.

Limitações: um processo comum que nasce e termina entre duas varreduras não é visto, mas não pode sair do job; um app empacotado que nasce, foge e termina dentro de 50 ms também não é visto. A prevenção reduz isso a quem chamar um alias da Store pelo caminho completo. Processos criados por serviços (Agendador, WMI, COM fora do processo) não são descendentes e ficam fora do escopo. Revalidação contida pendente (seção 6). Um host Windows.

## Adendo do LOTE-041-R3

Registrado em 17/12/2026 (SRC-049); o texto acima é preservado. Correções do R3:
- a filtragem do PATH reduz o alcance dos aliases, mas não é garantia; app empacotado chamado por caminho absoluto é rota não garantida, só detectada;
- a etapa contida de fuga proposital foi removida: o processo fugido não tem controle independente de recursos, e a validação real fica `BLOCKED`;
- a revalidação bloqueada da seção 6 foi executada no R3 com RAM suficiente: CI `PASS`, Toolkit `218`.

[Registro](LOT-041-R3-CONSOLIDATION.md).
