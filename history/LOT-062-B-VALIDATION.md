# LOTE062-B — Evidências da observabilidade essencial

Decisões: [LOT-062-B-DECISIONS.md](../decisions/LOT-062-B-DECISIONS.md). Base `f4a0b7b`, 31/12/2026. Estado atual (02/01/2027): **`PUBLISHED / VERIFIED_WITH_CAVEATS`** — `5ab60fc`, `v0.1.94-lot062b`, [referência da CI promovida](#publicação-e-referência-da-ci-src-217-02012027). Estado anterior, de 01/01/2027: `IMPLEMENTED_LOCAL / CI_PASSED / VERIFIED_WITH_CAVEATS / NOT_COMMITTED` — [CI integral aprovada e CA13 concluído](#aprovação-da-ci-integral-e-encerramento-src-215-01012027). Os estados e os `PENDING` das seções abaixo são os da época de cada uma. Na entrega: Aceite humano combinado: [registrado com ressalvas](#aceite-humano-combinado-01012027), anterior às [correções da auditoria](#correções-da-auditoria-independente-src-210-01012027) à [correção final](#correção-final-src-212-01012027) e ao [fechamento técnico](#fechamento-técnico-src-213-01012027). Reauditoria e CI integral: `PENDING`.

As seções até o roteiro descrevem o lote como foi entregue à auditoria; o que mudou depois está nas seguintes, em ordem.

## Entregue

| Componente | Arquivo |
| --- | --- |
| Gravação, teto por sessão e rotação | `game/client/obs_log.gd` |
| Fatos observados, contexto e marcação | `game/client/obs_session.gd` |
| Erros do motor (tipo, arquivo, linha) | `game/client/obs_logger.gd` |
| Lista fechada `rea.obs/1` | `game/client/obs_schema.json` |
| Avisos da ponte (só observação) | `game/client/bridge.gd` |
| Montagem, recusa local e ajuda | `game/client/main.gd`, `field.gd`, `hud_layout.gd`, `controls.json` |
| Suíte `observability` e modos auxiliares (encerramento forçado, pasta impossível, medição) | `game/client/obs_autoplay.gd`, `region.gd` |
| Verificador, resumo e testes | `game/tools/obs_report.py`, `test_obs_report.py` |
| Etapas `godot-obs` e `obs-godot-check` (178 → 180) | `game/tools/ci_resume.py`, `ci_selective.py` e testes |

Core, contratos, host C#, persistência, supervisor e limites computacionais não foram alterados. Nenhuma dependência nova.

## Testes

Os desta seção são sem janela (a janela real vem depois), sob o supervisor no perfil econômico, com saves, registros e pasta de usuário do Godot temporários. A pasta real `user://obs/` não foi criada.

| Verificação | Resultado |
| --- | --- |
| Suíte `observability` | 1762 verificações, 0 divergências (hoje 1798, com o aviso do `F10`) |
| `test_obs_report.py` (verificador e lista fechada contra C# e cliente) | 60 verificações aprovadas |
| `test_obs_report.py --godot` (relatório, registros, pasta impossível, encerramento forçado) | 90 verificações aprovadas |
| `test_ci_resume.py` · `test_ci_selective.py` | 15/15 · 28/28 |
| `validate-docs.mjs` · `git diff --check` | aprovados |

## Critérios de aceitação

| ID | Critério | Situação |
| --- | --- | --- |
| CA01 | Sete falhas simuladas do host com o estado correto | atendido |
| CA02 | Individuais mais agregados igualam a contagem das respostas | atendido |
| CA03 | Ao menos 5 códigos de recusa com índice, e a recusa local | atendido (`NO_TARGET`, `UNKNOWN_NPC`, `UNKNOWN_QUEST`, `NO_CONVERSATION`, `SKILL_NOT_KNOWN`) |
| CA04 | Marca jogando, pausado e com janela aberta | atendido, também em janela real |
| CA05 | Intervalos com erro de até 1 s; minimização em janela real | atendido em janela real, com minimização e troca de foco provocadas por programa |
| CA06 | Caminhada reta: até 20 registros por minuto | atendido: 13 em 60 s |
| CA07 | Tetos, ordem de descarte, perdas exatas e arquivo alheio intacto | atendido |
| CA08 | Dados falsos de usuário, e-mail, caminho e slot ausentes | atendido |
| CA09 | Ligado, desligado, falhando, sem pasta e saturado: mesmo resultado do Core | atendido |
| CA10 | Processo morto deixa no máximo uma linha parcial | atendido |
| CA11 | Verificador reproduz amostra fixa e rejeita linha inválida | atendido |
| CA12 | Orçamentos de memória e tempo | atendido sem janela e em janela real |
| CA13 | CI completa | atendido: 180/180 em `20270101T214351Z-b3c25fcf` ([registro](#aprovação-da-ci-integral-e-encerramento-src-215-01012027)) |

## Contraprovas

Cada garantia foi estragada numa cópia do cliente, fora do repositório; o controle sem alteração passou.

| Alteração | Reprovou em |
| --- | --- |
| sem o aviso de recusa local | recusa local registrada |
| sem o código de recusa do Core | toda recusa do Core está no registro |
| acontecimento omitido | reconciliação com as respostas |
| identificador gravado cru | dados falsos presentes |
| sem rotação | gravação e rotação |
| sem descarga na marcação | a marca já está no disco |
| sem nenhuma descarga | leitura das sessões (reprovação indireta) |
| avanço vazio gravado | caminhada: 78 registros |
| contagem antiga de direções fundidas | direção gravada ou fundida, nunca as duas (5 + 23 de 16) |

## Regressões

Etapas 22 a 176 da CI executadas uma a uma, com os mesmos argumentos, sem o motor da CI (sem tocar em estado ou referência). Todas aprovadas; o registro fica desligado nelas. Não repetidas, por não dependerem do que mudou: SDK, restauração, compilação, testes .NET e SimLab.

Contagens comparadas com `20261231T151942Z-3c32099f`: 35 de 36 suítes idênticas; `hud` passou de 1943 para 1944 (uma verificação por tecla configurada; entrou o `F10`). Validador independente: 3277/3277.

## Desempenho (sem janela, 10 execuções por modo, alternadas)

| Medida (mediana) | Desligado | Ligado | Orçamento `EXPERIMENTAL` |
| --- | --- | --- | --- |
| Memória estática do Godot | 79,62 MiB | 79,81 MiB (+0,18) | até +2 MiB |
| Pico do job (Godot e host) | 177,05 MiB | 177,20 MiB | — |
| Resposta do Core p95 | 19,7 ms | 19,4 ms | sem diferença mensurável |
| Custo do próprio módulo, média e p99 | — | 0,041 e 0,164 ms (pior p99: 0,212) | 0,17 e 1 ms |

Roteiro de cerca de 27 s e 187 linhas, 20 KB. Não mede renderização, sessões longas nem memória em build release.

## Janela real (`SRC-208`, 31/12/2026)

Perfil interativo de 1024 MiB (`play.py`, prazo de 300 s), 1152×648, cópia temporária do cliente com uma sonda acrescentada, saves, registros e `APPDATA` temporários. Nenhum processo restante; save real com o mesmo SHA-256; `user://obs/` real não criada. Entradas injetadas: nenhuma tecla física foi usada. A correção da contagem de fundidas entrou entre as duas rodadas da sonda; os números abaixo são os da segunda.

| Verificação | Resultado |
| --- | --- |
| Sonda (`F10`, painéis, intervalos, inatividade, integridade) | 1134 verificações, 0 divergências; pico do job 500,8 MiB |
| `F10` | 7 marcas: jogando, pausado, inventário, mapa regional, minimapa alternado, ajuda e fim |
| Pausa 5,000 s | registrada 5,000 s (erro ≤1 ms) |
| Minimização 5,017 s | registrada 5,011 s (erro ≤16 ms) |
| Perda de foco 5,025 s | registrada 5,085 s (erro ≤139 ms) |
| Sem entrada, prazo real de 30 s | marcada aos 30,016 s, início com erro 0 |
| Contexto | marca 1 com 10 direções descartadas; marcas seguintes sem repeti-las; nada cortado; nenhuma perda |
| Jogo normal sem argumentos do registro | sessão criada, falta de entrada aos 30,003 s, `session.end` normal |
| `--obs off` | pasta `obs/` não criada |

Desempenho, 5 execuções por modo, alternadas (medianas):

| Medida | Desligado | Ligado |
| --- | --- | --- |
| Memória estática p50 · máxima | 86,76 · 86,82 MiB | 86,93 · 87,08 MiB (+0,16 · +0,26) |
| Pico do job | 443,1 MiB (441,0–447,4) | 446,9 MiB (445,6–449,4) |
| Quadro p50 · p95 · p99 | 16,665 · 16,718 · 16,807 ms | 16,669 · 16,719 · 16,804 ms |
| Resposta do Core p95 · p99 | 18,25 · 31,06 ms | 18,42 · 30,92 ms |
| Custo do módulo, média · pior p99 | — | 0,039 · 0,145 ms (máximo isolado 2,39) |

O quadro fica limitado a cerca de 60 por segundo: a medida mostra que não houve quadros atrasados a mais, não a folga restante.

### Contexto de 30 s e os 10 s do resumo

Os 10 s eram um desvio do verificador: o contexto aprovado é de 30 s (`D62B-05`). Agora o resumo cita por número as linhas dos 30 s anteriores, sem copiá-las. O buffer guarda só o que não está no arquivo (contados e direções descartadas); gravado num `ctx`, o item sai dele. O resumo declara o que falta: itens não gravados, corte pelo limite de 400 e descarte por teto da sessão; `cut` na marca registra o corte.

### GOV-006 — sugestões (`PROPOSED / NOT_AUTHORIZED_TO_IMPLEMENT`)

Observado nas capturas da sonda: a confirmação "Marca N registrada" aparece só no histórico, legível também pausado e com painéis abertos; a linha do `F10` fica no fim da ajuda (`F1`) e é legível.

| ID | Prioridade | Visto | Efeito e proposta | Decisão (`SRC-209`) |
| --- | --- | --- | --- | --- |
| GOV-062B-01 | média | confirmação só no histórico (que pode ser recolhido; recolhido, não avisa, conforme `SRC-194`) | a pessoa pode não saber que marcou; aviso curto fora do histórico | `APPROVED`, implementada |
| GOV-062B-02 | baixa | confirmações empilhadas sem horário | difícil ligar a marca ao momento; mostrar o tempo da sessão | melhoria futura, sem implementação |
| GOV-062B-03 | baixa | nada indica na tela que o registro está ligado (a ajuda cita o `F10`) | opinião: dizer na ajuda onde o registro fica e como desligar | `APPROVED`, implementada |

## Melhorias GOV-006 (`SRC-209`, 31/12/2026 e 01/01/2027)

- **Aviso do `F10`:** nó próprio, 2,5 s, abaixo do painel do alvo; ignora mouse e foco; não reabre o histórico nem usa os alertas. A linha do histórico continua como antes.
- **Estados comunicados:** marca registrada (só depois de gravada e descarregada), registro desativado, indisponível, cheio, falha de escrita e limite de marcas.
- **Ajuda (`F1`):** o que o `F10` faz, que o registro é local e sem envio, a pasta (sem o nome do usuário do sistema) e `--obs off`.
- **Defeito corrigido no resumo:** a saída normal aparecia como "Conexão perdida"; `ended` depois de um `quit` aceito não é mais listado como perda.

| Verificação | Resultado |
| --- | --- |
| Suíte `observability` (histórico aberto e recolhido, sucesso, desligado, saturado, indisponível, falha de escrita, 800×576 e 1920×991, combate) | 1798 verificações, 0 divergências |
| `test_obs_report.py`, sozinho e com o jogo | 62 e 100 aprovadas |
| Suíte `hud` (regressão) | 1944 verificações, 0 divergências |
| Janela real, registro ligado e desligado, mínima e maximizada | 52 verificações cada, 0 divergências; desligado sem criar `obs/`; pico do job 633 e 645 MiB de 1024 |

Contraprovas, em cópias temporárias (controle aprovado): confirmar sem gravar, aviso capturando o mouse, sem aviso próprio, aviso que não some, aviso sobre o estado do herói e aviso reabrindo o histórico. As seis reprovaram. A falta do aviso antes encerrava o teste num erro de script sem divergência; agora reprova.

Não coberto: aviso sobre janelas abertas no tamanho mínimo (fica por cima delas durante os 2,5 s) e leitura por quem joga, que é do aceite humano.

### Ressalvas de desempenho

- As comparações ligado/desligado são **anteriores ao aviso**, que só existe depois de um `F10`; não foram repetidas.
- **Memória estática** do Godot (+0,16 a +0,26 MiB em janela) e **pico total do job** (Godot e host, 443,1 → 446,9 MiB nas mesmas execuções) são medidas diferentes; o orçamento `EXPERIMENTAL` de +2 MiB vale para a primeira. O pico variou entre execuções e não tem orçamento.
- Picos de jobs com outra janela ou outro roteiro (500,8; 633; 645 MiB) não são comparáveis com esses.

## Amostra real (sessão principal da suíte)

```json
{"n":1,"t":3,"k":"session.start","schema":"rea.obs/1","sid":"cd185f3b","utc":"2027-01-01T01:37:45Z","client":"0.0.1-e.1","godot":"4.7.2-stable (official)","scenario":"region-crafting-scenario.json","contract":"0.18.0","scenario_sha":"f00826af","mode":"normal"}
{"n":16,"t":2712,"k":"req","r":48,"c":1,"q":48,"op":"advance","cmds":[{"i":0,"type":"attack","ref":"sword","at":0}]}
{"n":17,"t":2728,"k":"res","r":48,"c":1,"q":48,"op":"advance","status":"accepted","ms":15,"rejected":[{"i":0,"code":"NO_TARGET","type":"attack"}],"tick":171}
{"n":61,"t":7994,"k":"evt","seen_in":93,"tick":264,"type":"damaged","entity":"hero","target":"slime-a","amount":12}
{"n":71,"t":8929,"k":"mark","id":1,"tick":304,"hp":90,"energy":35,"window":"none","conn":"ready","flags":["focus","sim"],"context":1}
{"n":100,"t":13494,"k":"session.end","end":"normal","marks":3,"errors":1}
```

Resumo gerado por `obs_report.py` (trecho):

```text
Sessão cd185f3b de 2027-01-01T01:37:45Z — normal
Duração: 00:13 · 100 registros · cliente 0.0.1-e.1 · cenário region-crafting-scenario.json 0.18.0
Resultados: aceitos 24, recusados 5, incertos 0, não enviados 1, tardios 0, sem resposta gravada 0
Acontecimentos: swung 4, damaged 2, targeted 1
Erros: error em engine:1023 (2x)
Marcas: 3
  1. 00:08 tique 304, vida 90, energia 35, janela none, conexão ready, 40 registros nos 10 s anteriores
```

O erro da amostra foi provocado pela própria suíte.

## Defeitos encontrados pelos testes e corrigidos no lote

- Nomes de acontecimentos derivados das classes do Core em vez do protocolo (`moved`, `leveled`, `item-used` sairiam como `other`).
- Código `SCHEMA` fora da lista fechada.
- Recusas comuns consumiam a reserva, e a marca era descartada na saturação.
- Recusa do cliente de grade sem aviso ao registro.
- Tique perdido na marca e direção fundida gravada sem resposta.

## Limitações

- `stderr` do host não é lido (adiado por `D62B-04` e `D62B-09`): a falha aparece como código de conexão, sem a exceção.
- `seen_in` diz em qual resposta o acontecimento chegou, não o que o causou.
- Avanço aceito sem comando só é contado; direções trocadas em menos de 250 ms são fundidas.
- O `ctx` traz apenas o que não está no arquivo e pode ser vazio; o contexto completo é ele mais as linhas dos 30 s anteriores.
- Uma direção adiada é gravada com o instante da gravação, até 250 ms depois do envio.
- A minimização provocada por programa não registrou perda de foco; `Alt+Tab` e a tecla `F10` físicos ficam para o aceite humano.
- Não cobertos em janela: painéis de conversa, comércio, oficina e diário.
- Conexão que nunca cai aparece como "não observado" na cobertura.
- `--obs-dir` relativo ou dentro do projeto é recusado sem aviso na tela; `F10` responde "Registro desligado".
- A memória estática só existe em build de depuração; em release fica nula.
- Um registro sem `session.end` é `indeterminado`.
- 30 s para falta de entrada e contexto seguem `EXPERIMENTAL`; os testes reduzem a 1 s.

## Roteiro de aceite humano (não executado)

Jogue naturalmente, aperte `F10`, confira o aviso "Marca 1 registrada" e feche a janela.

O bloco autossuficiente, com os caminhos deste computador, foi entregue ao proprietário e guardado com as evidências privadas (`aceite.ps1`). Ele confere os arquivos e a memória livre (2560 MiB), usa save, registro e logs do supervisor numa pasta nova em `REA-private`, confere o save real e gera o resumo. Foi ensaiado com fechamento automático: código 0, save real inalterado e nenhum registro de falha.

## Aceite humano combinado (01/01/2027)

Registrado por instrução do proprietário (`SRC-210`): o roteiro foi jogado duas vezes, e as duas sessões valem juntas. Ambas sobre `f4a0b7b` com o lote local **antes das correções**; save, registro e logs em pastas novas de `REA-private`.

| Evidência | Sessão `8a3c1f7a` | Sessão `2a398315` |
| --- | --- | --- |
| Duração · registros | 00:17 · 26 | 09:43 · 406 |
| Marca `F10` | 1, aos 00:03 | 1, aos 08:18 |
| Pedidos aceitos · comandos recusados neles | 2 · 0 | 128 · 12 |
| Perda de foco · sem entrada | 3x (00:08) · nenhuma | 4x (00:13) · 2x (07:55) |
| Erros · perdas no registro | nenhum · nenhuma | nenhum · nenhuma |
| Quadro p95 · máximo | 16,69 · 154,4 ms | 16,67 · 134,9 ms |
| Pico do job (de 1024 MiB) | 446,4 MiB | 593,1 MiB |
| Encerramento · save real · falhas do supervisor | código 0 · inalterado · 0 | código 0 · inalterado · 0 |

Os 12 comandos recusados: `attack:INVALID_TARGET` 4, `jump:NOT_GROUNDED` 4, `craft:NOT_ENOUGH_ITEMS` 2, `collect-nearby:NOTHING_TO_COLLECT` 1, `move-to:NO_ROUTE` 1.

**Ressalvas estabelecidas pelo gestor (`SRC-211`).** Substituem as que o agente havia deduzido das evidências.

- Sessão `2a398315`: 09:43, 406 registros, encerramento normal com código 0, save real declarado inalterado, zero registros de falha do supervisor.
- Uma marca `F10`, com contexto de 30 s e sem perdas.
- Uma captura enviada pelo proprietário confirma o aviso "Marca 1 registrada", legível e com o histórico aberto. Comprova a apresentação, não necessariamente a leitura. A captura do proprietário foi avaliada pelo gestor, mas não integra o conjunto de evidências privadas disponível ao executor (`SRC-212`).
- Histórico recolhido, ajuda e demais condições de janela apoiam-se nas verificações automatizadas anteriores.
- 07:55 sem entrada: não representa combate intenso nem teste de estresse.
- Custo do registro p99 de 0,148 ms; pico do job de 593,1 MiB, conforme a auditoria independente.
- Quadro máximo de 134,863 ms, sem evidência que permita atribuí-lo à observabilidade.
- O orçamento de memória estática não se confunde com o pico total do job.
- O aceite antecede as correções B01–B03.

Nova sessão humana não é exigida. A necessidade de regressão automatizada em janela depois das correções será avaliada na reauditoria.

**GOV-006 (revisão do gestor).** P1: nenhuma. P2: nenhuma no aviso do `F10`. P3: a transparência do histórico deixa elementos do mundo aparecerem atrás dele; rever no futuro, como complemento do [`UX-16`](LOT-062-UX-REVIEW.md) (apresentação do histórico), sem item novo. `APPROVED_CONCEPTUALLY / NOT_AUTHORIZED_TO_IMPLEMENT`, como o `UX-16`.

## Correções da auditoria independente (`SRC-210`, 01/01/2027)

O relatório da auditoria não foi fornecido; o trabalho seguiu os achados descritos no pedido (os não bloqueantes chegaram depois, em `SRC-211`). As três falhas foram reproduzidas no código auditado antes de dar a correção por feita.

| Achado | No código auditado | Correção |
| --- | --- | --- |
| B01 | 400 erros entregues, 299 gravados, 101 sumiam sem aviso | o coletor conta o que não cabe na fila (100) e a sessão, o que não cabe no catálogo (200 tipos); `loss` com `queue_full` e `catalog_full`; o resumo informa ocorrências "de tipo e local desconhecidos". Tetos mantidos; só dois contadores |
| B02 | gravava em pasta do repositório fora de `game/client`, direto ou por junção; com os tetos esgotados, apagava arquivo vazio de origem desconhecida | a pasta é resolvida antes (links, junções, unidade `subst`, nome curto) e recusada se estiver no projeto, na raiz com `.git` ou em qualquer cópia reconhecida por `game/Rea.slnx`; o que não se comprova (relativo, rede, `\\?\`) também. A rotação só remove sessão cujo cabeçalho confere com o nome e marcador com conteúdo `rea.obs/1`; link conta como alheio; o sinal de vida de sessão aberta fica |
| B03 | os registros lidos por `obs-godot-check` ficavam soltos em `obs/logs`, fora do checkpoint | a suíte os reúne em `godot-observability.json.logs.json`, saída declarada de `godot-obs`; a conferência lê só esse pacote |
| Resumo | "recusados 0" podia vir junto de uma lista de recusas | pedidos integralmente recusados, pedidos não enviados e comandos recusados dentro de pedidos aceitos em linhas separadas, com os agregados nomeados |

`CA07` estava marcado como atendido e não estava por inteiro (B01 e B02). A limitação de pasta relativa ou no repositório continua sem aviso na tela.

| Verificação (sem janela, sob o supervisor) | Resultado |
| --- | --- |
| Suíte `observability` | 2291 verificações, 0 divergências; 21 pastas recusadas; pico do job 188 MiB |
| `test_obs_report.py`, sozinho e com o jogo | 133 e 195 aprovadas (12 registros do pacote) |
| `test_ci_resume.py` · `test_ci_selective.py` | 16/16 · 28/28 |
| Suíte `hud`, com o registro ligado na pasta padrão redirecionada | 1944 verificações, 0 divergências; sessão gravada com `session.end` normal |
| Pastas reais, só consulta | pasta padrão do jogo e `REA-private` aceitas; repositório, `subst` e nome curto recusados |
| Os dois registros do aceite com o verificador novo | válidos, 0 violações, arquivos inalterados |

Contraprovas, em cópias fora do repositório (controle aprovado, 2288/0; três casos só existem dentro do repositório). Todas reprovaram:

| Alteração | Divergências |
| --- | --- |
| B01: fila sem contagem · catálogo sem contagem · perda não gravada | 3 · 1 · 4 |
| B02: sem a marca do repositório · sem resolver links · só o caminho físico | 13 · 7 · 1 |
| B02: vazio tratado como próprio · sem conferir a sessão · apaga qualquer marcador · apaga sinal de vida velho | 3 · 4 · 5 · 1 |
| B03: `ci_resume.py` auditado com o teste novo | reprova: o pacote não é saída declarada |

No teste novo da CI, o pacote, o relatório e a cópia da sessão são alterados, apagados e cortados: os nove casos bloqueiam a retomada.

**Não verificado.** Link simbólico de arquivo (o sistema não deixou criar sem privilégio); sistemas não Windows; janela real depois das correções; CI integral.

**Limitações da correção.** A pasta é conferida na abertura, não a cada escrita; uma cópia do repositório sem `game/Rea.slnx` não é reconhecida; o reconhecimento de arquivo próprio é pelo conteúdo, não por prova criptográfica; marcadores vazios gravados pela versão anterior não são mais reconhecidos e ficam (a pasta real `user://obs/` não existe).

### Achados não bloqueantes (conferidos, não corrigidos — `SRC-211`)

A1–A4 são da auditoria independente; N1–N4, da revisão do agente. "Violação" é descumprimento demonstrado de requisito vigente; "limitação" não contraria requisito ou não ocorre na configuração atual. A classificação é do agente e fica para a reauditoria; nenhum encaminhamento está autorizado. A2–A4 e N2 foram reproduzidos por sonda em cópia fora do repositório.

| ID | Conferência | Classificação | Encaminhamento (`PROPOSED`) |
| --- | --- | --- | --- |
| A1 | 128 pedidos aceitos, 0 integralmente recusados, 12 comandos recusados em respostas aceitas, 8.621 avanços vazios agregados, 44 movimentos fundidos; o resumo antigo se lia de modo ambíguo | esclarecimento autorizado e implementado (`SRC-210`) | nenhum |
| A2 | se a descarga final falha depois de gravada a `session.end`, ficam a linha e o marcador `.failed`, e o resumo diz "normal": a linha tem prioridade | **violação** de `D62B-10`, em caso-limite | o marcador `.failed` prevalecer no resumo — **corrigido** (`SRC-212`) |
| A3 | com a sessão saturada, 8 marcas pedidas, 6 gravadas e confirmadas, 2 em `loss` (`mark:session_cap`), mas `session.end` declara `marks: 8`. O resumo conta as linhas e diz 6, com o descarte; a perda por limite de 100 marcas sai na categoria `session` e não marca a cobertura "marcas" | **inconsistência** no registro (campo que inclui marca não gravada; `OBS-B01`), resumo correto; severidade baixa | `session.end` contar só as gravadas; `mark_limit` na categoria `mark` — **corrigido** (`SRC-212`) |
| A4 | cada falha definitiva com pedido em andamento deixa esse pedido em `_pending` até o fim da sessão (50 falhas, 50 retidos); `req` e `res` incerto já estão gravados | limitação: retenção sem perda de informação, limitada ao número de falhas | remover o pedido ao falhar a conexão |
| N1 | `obs-godot-check` lê `game/src/*.cs` (`coverage()`) e a política declara só `data` e `client`; a árvore de build entra no fingerprint | desvio do mapa explícito de insumos (`CI-RES-01-B`); reuso indevido não demonstrado | acrescentar o domínio `build` — **corrigido** (`SRC-212`) |
| N2 | amostras limitadas a 4000 por minuto, sem declarar o corte (8640 quadros simulados, 4000 amostrados); o projeto fixa `max_fps=60`, no máximo 3600 por minuto | limitação latente: não ocorre na configuração atual. Corrige a versão anterior desta tabela, que a dava como possível acima de ~66 quadros por segundo sem considerar o teto | se o teto de quadros mudar, contar o excedente |
| N3 | repetições de erro recusadas pelo teto da sessão contam como um registro, não como as ocorrências | limitação: a perda é informada, em registros (`OBS-B05`) | informar também as ocorrências |
| N4 | o `ctx` de um erro não declara o corte do buffer, que a marca declara | limitação: nenhum requisito identificado | incluir `cut` ou deixar como está |

Referência de caminho pessoal preexistente (`governance/labs/LAB-002/LAB-002-relatorio.md`, linha 18, commit `0db801b`): saneamento documental **separado**, `PENDING`, fora deste lote. Nada foi alterado, nenhum backup foi apagado ou lido e o histórico Git não foi reescrito.

## Correção final (`SRC-212`, 01/01/2027)

Autorizadas: A2, A3 e N1. Estado: **`IMPLEMENTED_LOCAL / TARGETED_TESTS_PASSED / NOT_COMMITTED`**; parecer do gestor `PENDING`.

| Item | Correção |
| --- | --- |
| A2 | o marcador `.failed` prevalece sobre a `session.end`: a sessão é "falha de escrita", com o encerramento gravado informado à parte (`end_recorded`) e a frase de que a falha é do registro, não do jogo; sem encerramento, o resumo diz que não há prova de como o jogo terminou. Basta o marcador existir, mesmo vazio |
| A3 | só conta, e só recebe número, a marca que entrou no arquivo; a recusada pelo teto fica em `loss` (`mark:session_cap`). A recusa pelo limite de 100 passa à categoria `mark` (era `session`) e aparece na cobertura "marcas" |
| N1 | exigência conferida: a impressão digital da `CI-RES-01-B` (seção 2, itens 2 e 5) cobre os domínios declarados, os arquivos citados e as importações, e as fontes `.cs` lidas pela conferência não estavam em nenhum deles. A política de `obs-godot-check` passa de `data` + `client` para `build` + `client`, com o domínio que já existia. O plano continua com 180 etapas. No plano real não se demonstrou reuso indevido, porque a etapa `build` roda de novo quando a fonte muda |

| Verificação | Resultado |
| --- | --- |
| Suíte `observability`, sem janela | 2410 verificações, 0 divergências |
| `test_obs_report.py`, sozinho e com o jogo | 185 e 261 aprovadas (14 registros do pacote) |
| `test_ci_selective.py` · `test_ci_resume.py` | 29/29 · 16/16 |
| Suíte `hud`, com o registro ligado | 1944 verificações, 0 divergências |
| Registro da sonda com `session.end` e `.failed` | verificador anterior: "normal"; corrigido: "falha de escrita" |

Contraprovas, em cópias fora do repositório (controle aprovado). Todas reprovaram: verificador anterior; linha de encerramento com prioridade sobre o marcador; `obs_session.gd` anterior (2 divergências); contar antes de gravar (1); limite na categoria antiga (1); política de CI anterior (a impressão digital não muda com a fonte).

As contagens de `test_obs_report.py` citadas nas seções anteriores (133, 195) variavam com a ordem de um conjunto no próprio teste; a ordem agora é fixa.

### Regressão em janela real

Perfil interativo de 1024 MiB, cópias temporárias do cliente, save, registro e `APPDATA` temporários, entradas injetadas, sem participação humana.

| Execução | Resultado |
| --- | --- |
| Sonda do `F10` (histórico aberto e recolhido, pausado, inventário, ajuda) | 173 verificações, 0 divergências; 5 marcas gravadas e declaradas; aviso na tela; resumo "normal", sem perdas; pico do job 483,3 MiB |
| `--obs off` | aviso de registro desativado; pasta `obs/` não criada |
| Jogo comum, sem argumentos do registro, janela fechada pelo pedido de fechamento | código 0, `session.end` normal, falta de entrada registrada, verificador aprovado, nenhuma falha do supervisor, nenhum processo restante; pico 438,1 MiB |
| Suíte `observability` inteira | **2395 verificações, 1 divergência** (`foco: [true]`); pico 629,7 MiB |
| Os 14 registros dessa execução | 0 violações; marcas declaradas iguais às gravadas, inclusive 100 no limite e 5 com a sessão cheia |
| Save real (3 arquivos, SHA-256 antes e depois) · `user://obs/` real | inalterados · ausente |

A divergência é do teste, não das correções: em janela o módulo lê o foco real (`window.has_focus()`), e a suíte só envia notificações simuladas, que valem sem janela. O código anterior a esta rodada diverge na mesma verificação (2274/1). Por causa dela o processo saiu com código 1, o supervisor guardou um registro da execução e `obs-godot-check` recusou os artefatos da janela; os registros foram conferidos à parte. Ajustar o teste não foi autorizado.

**Não verificado em janela depois das correções:** perda de foco real, minimização e desempenho. **Não verificado:** CI integral.

### Pendências preservadas

- A4, N2, N3 e N4: pendências ou limitações documentadas, sem implementação.
- **N5 (novo, não corrigido, `PROPOSED`):** com a sessão saturada, `session.end` declara em `errors` também o erro que não foi gravado (8 declarados, 7 gravados, 1 informado em `loss`). Mesmo padrão do A3, na contagem de erros; a perda é informada. — **corrigido** (`SRC-213`)
- Suíte `observability` em janela: a verificação de foco supõe execução sem janela (`PROPOSED`). — **adequada** (`SRC-213`)
- Separadas, documentais: saneamento do caminho pessoal e a duplicidade de `UX-16` na [revisão de UX](LOT-062-UX-REVIEW.md) (dois itens com o mesmo número).

## Fechamento técnico (`SRC-213`, 01/01/2027)

Estado: **`IMPLEMENTED_LOCAL / TARGETED_TESTS_PASSED / NOT_COMMITTED`**; reauditoria independente `PENDING`. O aceite humano combinado é mantido; nenhuma sessão nova foi pedida.

**Contadores de `session.end`.** São dois, `marks` e `errors`; `end` não é contagem. `marks` foi corrigido no A3. Não há outro do mesmo tipo.

**N5.** `errors` conta os erros distintos (origem, tipo, arquivo e linha) cuja primeira linha entrou no arquivo, e só eles recebem número e contexto. As ocorrências ficam no `repeat` das linhas `err`. O que não foi gravado fica em `loss`: em `queue_full` e `catalog_full`, ocorrências; em `session_cap`, linhas recusadas (N3, preservado: sob saturação as ocorrências não se reconciliam).

**Teste de foco.** Sem janela, a simulação anterior, com o aviso de que perda real e minimização não são verificadas. Com janela, uma segunda janela do sistema toma o foco e o devolve, e a do jogo é minimizada e restaurada; o registro tem de mostrar as duas transições, e a suíte confere que a janela auxiliar não é embutida, que o jogo recebeu a perda e que recuperou o foco. O relatório informa o modo (`focus_stimulus`). O passo de falta de entrada passa a contar de uma entrada recente. A primeira tentativa desta rodada deixava a janela auxiliar embutida (troca interna ao motor), o que a conferência acrescentada agora impede.

**Limitação confirmada:** minimizada por programa, a janela continua informando foco no Godot (`focus_while_minimized: true`), embora o primeiro plano do Windows passe a outro programa. O registro mostra a minimização (`minimized`), não uma perda de foco nesse intervalo, como já constava nesta validação. Minimizar pelo botão ou por atalho não foi verificado aqui.

| Verificação | Resultado |
| --- | --- |
| Suíte `observability` sem janela | 2646 verificações, 0 divergências; `obs-godot-check` 362 aprovadas (16 registros) |
| Suíte `observability` **em janela**, duas execuções seguidas | 2842 verificações, 0 divergências em cada; foco `[true, false, true]`, minimização `[false, true, false]`; pico do job 648,8 e 623,7 MiB |
| `obs-godot-check` sobre as execuções em janela | 362 aprovadas nas duas |
| Suíte `hud` sem janela, com o registro ligado | 1944 verificações, 0 divergências |
| `test_obs_report.py` · `test_ci_selective.py` · `test_ci_resume.py` | 262 · 29/29 · 16/16 |
| Save real (3 arquivos, SHA-256 antes e depois) · `user://obs/` real | inalterados · ausente |

| Contraprova (cópia fora do repositório) | Reprovou em |
| --- | --- |
| `obs_session.gd` anterior · contar antes de gravar | "erros declarados 12, gravados 7" |
| Conferência do pacote sem a contagem de erros | pacote com erros declarados a mais é aceito |
| Foco não registrado, sem janela | `foco: [true]` |
| Foco e minimização não registrados, em janela | `foco: [true]` e `minimização: [false]` |
| Janela auxiliar embutida | janela do sistema, tomada do foco e `foco: [true]`; também duas verificações de falta de entrada, sem causa investigada |

A suíte em janela exige o jogo em primeiro plano e ocupa a tela por cerca de um minuto. A regressão do `F10` e o jogo comum da rodada anterior não foram repetidos; a confirmação do `F10` faz parte da suíte em janela. Uma contraprova foi bloqueada pelo piso de 2048 MiB livres do supervisor, com a memória ocupada por outro programa, e executada depois que ela foi liberada; nenhum limite mudou. **CI integral: não executada.**

## CI integral e falha em `godot-obs` (`SRC-214`, 01/01/2027)

Estado: **`IMPLEMENTED_LOCAL / TARGETED_TESTS_PASSED / NOT_COMMITTED`**; CA13 continua `PENDING`.

**Duas tentativas de CI integral (180 etapas), nenhuma concluída.**

| Execução | Resultado |
| --- | --- |
| `20270101T170028Z-437c633b` | interrompida na etapa 167: o Claude Code encerrou o comando de segundo plano por pouca memória; 166 etapas com checkpoint; não retomada |
| `20270101T182303Z-1142dee0` (pelo proprietário, terminal independente) | 171 etapas aprovadas, falha na 172 (`godot-obs`, saída 1, três divergências); memória livre mínima de 4143 MiB |

**Causa.** Defeito do teste, não do produto. A CI passa `--obs-dir` com `\`; a suíte montava o caminho esperado a partir dele e o comparava como texto com a resposta do registro, que devolve sempre `/`. As três conferências (pasta de fora aceita, link legítimo no destino físico, gravação no destino conferido) reprovavam embora o destino estivesse certo, e o arquivo foi gravado nele. Todas as execuções dirigidas anteriores passaram o caminho com `/`, por isso não reproduziam a CI.

**Correção.** Só `_same`, em `game/client/obs_autoplay.gd`: equipara o separador antes de comparar. Produto, proteção de pastas, rotação e limites do supervisor inalterados.

**Reprodução** (plano verdadeiro da CI, mesmo executor e perfil Econômico, estado isolado novo, APPDATA temporário, junções reais; maior caminho criado: 182 caracteres):

| Verificação | Resultado |
| --- | --- |
| `godot-obs` antes da correção, com `\` | saída 1, as mesmas três divergências |
| `godot-obs` antes da correção, só o separador trocado para `/` | saída 0: caminho longo, estado, APPDATA e junções descartados como causa |
| `godot-obs` · `obs-godot-check` corrigidos, com `\` | aprovadas |
| `test_obs_report.py` sozinho | 262 aprovadas |
| `godot-minimap` · `godot-region-map` (nunca alcançadas pela CI) | aprovadas |

| Contraprova (cópia fora do repositório, com `\`) | Divergências |
| --- | --- |
| Controle, com a correção | 0 |
| Sem a correção | 3 |
| Destino pelo caminho do link · destino trocado | 2 · 5 |
| Sem a marca do repositório · sem resolver links · só o caminho físico | 13 · 7 · 1 |

O número total de verificações da suíte variou entre 2642 e 2648 de uma execução para outra; a causa não foi investigada.

**Alcance sobre as 171 etapas aprovadas.** `region.gd` carrega `obs_autoplay.gd` em todas as suítes regionais; a função alterada só é chamada na de observabilidade. Pelo mapa de insumos (`CI-RES-01-B`), 34 das 171 etapas leem `game/client`. A árvore mudou, então a execução falha não pode ser retomada, e a CI seletiva exige referência `PASSED` e não combina com `--reproducible`. As etapas 176 a 180 nunca rodaram sobre este lote. Uma composição de execuções não é CI integral: CA13 depende de uma nova execução de 180 etapas ou de decisão do proprietário que mude o critério.

O roteiro de execução entregue ao proprietário exigia também uma etapa `obs-report-tests`, que não existe no plano (esses testes rodam dentro de `obs-godot-check`); com ele, uma CI aprovada sairia marcada como não aprovada. A lista do roteiro precisa dessa correção antes de novo uso.

## Aprovação da CI integral e encerramento (`SRC-215`, 01/01/2027)

**CA13: atendido.** A CI integral, executada pelo proprietário, passou, e a conferência final não achou divergência entre o código validado e o local.

### As três tentativas

| Tentativa | Execução | Natureza | Resultado |
| --- | --- | --- | --- |
| 1ª | `20270101T170028Z-437c633b` | **interrupção externa** | o Claude Code encerrou o comando de segundo plano por memória baixa, na etapa 167; 166 com checkpoint; o manifesto ficou `RUNNING`; nenhuma etapa falhou; não retomada |
| 2ª | `20270101T182303Z-1142dee0` | **falha do teste** | 171 aprovadas, falha na 172 (`godot-obs`), três divergências por comparação de separadores; produto correto; corrigida em `SRC-214` |
| 3ª | `20270101T214351Z-b3c25fcf` | **execução integral aprovada** | `PASSED`, 180/180, reprodutível, não seletiva |

As duas primeiras não foram retomadas, e suas etapas não contam para o resultado da terceira.

### Terceira execução

Evidências em `REA-private/lote062b-ci3-20270101-184257`; SHA-256 do `MANIFEST.sha256`: `b11632aac1952e5dbff01f6e2b71465abf771ef220977fca6fa4a5fbaf448d2f`.

| Conferência | Resultado |
| --- | --- |
| Etapas | 180 executadas; nenhuma pulada, retomada ou reaproveitada |
| Códigos de saída | todos iguais aos esperados pelo plano (125 com 0; 55 recusas esperadas com 2) |
| Base e árvore | `f4a0b7b` verificada; `source_tree_hash` `0ea21cff…0fe0c4c5` |
| Saídas declaradas · selos dos checkpoints | 257 íntegras · conferidos |
| `obs-godot-check` | 362 verificações aprovadas |
| Memória | pico do job 396,2 MiB; pico do supervisor 32,1 MiB; mínima livre 7298 MiB |
| Supervisor | 58 registros (3 quedas e 55 recusas, esperadas de testes); memória negada 0; processos não abertos 0; nenhum sobrevivente |
| Duração | 41,6 min (soma das etapas 2443 s) |
| Durante a execução | `HEAD`, referências, índice, arquivos, CIs anteriores, save real e pasta privada inalterados |

A tabela vem do relatório da própria auditoria (`RESULTADO.txt`). Na conferência final, independente dela: os 3635 arquivos do `MANIFEST.sha256` foram recalculados sem divergência; o manifesto da execução diz `PASSED` com 180 checkpoints; o `source_tree_hash` recalculado é o validado; e nenhum arquivo do repositório tinha mudado desde a CI, antes desta atualização documental. Ela altera só arquivos fora de `game/` e `toolkit/`, que não entram nesse hash.

A referência padrão da CI segue `20261231T151942Z-3c32099f` e **não foi promovida**.

### Ressalvas preservadas

- Aceite humano combinado anterior às correções B01–B03 e às seguintes; a captura citada pelo gestor não está nas evidências do executor.
- Comparações de desempenho anteriores ao aviso do `F10` e não repetidas.
- Depois das correções, o jogo comum em janela foi exercitado na rodada do `SRC-212`; no `SRC-213`, só a suíte.
- Minimizada por programa, a janela continua informando foco; `Alt+Tab`, botão de minimizar e `F10` físicos sem verificação automatizada.
- Link simbólico de arquivo e sistemas não Windows não verificados.
- A4, N2, N3 e N4 sem implementação; variação do total de verificações de `godot-obs` (2642–2648) sem causa investigada.
- A [reauditoria independente](#reauditoria-independente-src-216-01012027) cobre as correções até `SRC-213`. Não houve reauditoria posterior a `SRC-214`: a correção do teste foi validada depois pelas verificações dirigidas e pela CI integral de 180 etapas.
- Separadas, documentais: caminho pessoal preexistente em `LAB-002` e numeração duplicada de `UX-16`.

## Reauditoria independente (`SRC-216`, 01/01/2027)

Confirmada pelo gestor: reauditoria independente em 01/01/2027 por Codex (GPT-6.2 Sol, raciocínio Alto), abrangendo as correções até `SRC-213`, com **parecer favorável à CI integral e nenhum bloqueante residual**. Ela antecede as tentativas de CI integral.

| Conferência informada | Resultado |
| --- | --- |
| Hashes das evidências | 704/704 |
| Candidatos | 27/27 |
| Arquivos da referência anterior | 3278/3278 |
| Verificações documentais | 1366 |

Registro pelo relato do gestor: o relatório e as evidências dessa reauditoria não foram conferidos pelo executor.

## Publicação e referência da CI (`SRC-217`, 02/01/2027)

Os `NOT_COMMITTED`, "publicação `PENDING`" e "referência não promovida" das seções anteriores são históricos.

| Item | Registro |
| --- | --- |
| Versão e commit publicado | `v0.1.94-lot062b`, `5ab60fcc131ba8ee4ef2bcbe71e73f0e45b5d58a`; o objeto da tag no remoto (`8cfbdc3`) aponta para o commit |
| CI integral aprovada | `20270101T214351Z-b3c25fcf`, `PASSED` 180/180; rodou antes do commit, sobre `f4a0b7b` com o lote local, e o `source_tree_hash` confere com o publicado |
| Promoção da referência | 02/01/2027, autorizada pelo proprietário, após SHA-256 da ferramenta conferido e simulação com as 13 verificações aprovadas |
| Reconhecimento | `ci.py --status` lê 180/180 e a busca de referência da CI seletiva encontra a nova execução |
| CI seletiva | **nenhuma execução seletiva real** foi feita com a referência nova |
| Referências anteriores | LOTE061 e LOTE062 conferidas com os manifestos das evidências; `20261229T224241Z-e4e9e37c` segue no estado padrão, sem conferência por manifesto |
| Tentativas malsucedidas | `437c633b` e `1142dee0` preservadas e conferidas com os manifestos |
| Reversão | cópia dos ponteiros e da execução do LOTE062 em `REA-private/lote062b-referencia-20270102-002813-662139`; a ferramenta de promoção desfaz a troca sem apagar nada |
| Estado isolado | `ci-state-lote062b-20270101-184257` precisa continuar existindo |

Permanecem todas as [ressalvas](#ressalvas-preservadas) e pendências: A4, N2, N3 e N4; `GOV-062B-02`; saneamento do caminho pessoal em `LAB-002`; numeração duplicada de `UX-16`.
