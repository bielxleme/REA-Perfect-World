# Evidências direcionadas — LOTE060-B

Fonte `SRC-152`. Base `ece22f0a6e3de87a126e95778288ff1730c6a20f` (`v0.1.90-lot060a`). Estado: `LOCAL_CONSOLIDATED / HUMAN_ACCEPTANCE_RECORDED / REPRODUCIBLE_CI_PASSED / VERIFIED_WITH_CAVEATS / NOT_COMMITTED` ([CI reproduzível 176/176](#encerramento-técnico-e-ci-reproduzível-src-169-29122026), `SRC-169`; [aceite geral com 1024 MiB](#aceite-humano-geral-e-conferência-das-evidências-src-167-29122026), confirmado em `SRC-168`; antes de `SRC-169`, `IMPLEMENTED_LOCAL / FULL_CI_PENDING`; antes, `HUMAN_ACCEPTANCE_PARTIAL / STABILITY_NOT_APPROVED`, do [aceite parcial](#aceite-humano-parcial-src-155-29122026)). [Decisões](../decisions/LOT-060-B-DECISIONS.md).

## Resultados (29/12/2026, sob `tools/contained.py`)

| Verificação | Resultado |
| --- | --- |
| Suíte Godot `crafting` (sem janela) | 515 verificações, 0 divergências; 86,8 s; pico do job 218,8 MiB, supervisor 18,6 MiB; `leftovers=0`; menor mínimo livre 2108 MiB |
| Suítes Godot `merchant` → `travel` → `long-travel` (a cadeia que alimenta o banco da oficina) | 223, 368 e 292 verificações, 0 divergências |
| Suítes Godot `ui-foundation`, `trainer`, `quests`, `region-map` | 220, 189, 155 e 564 verificações, 0 divergências |
| Validador independente sobre os bancos da oficina e da viagem longa | 919/919 |
| Validador independente sobre os bancos da oficina e das mochilas de teste (execução final) | 830/830 |
| `test_ci_resume.py` / `test_ci_selective.py` | 15/15 e 27/27 |
| `make_region.py --check` | arquivos idênticos, geometria ok |

Host usado: o `Rea.ClientHost` `Release` já construído, mais novo que todas as fontes C# (nenhuma mudou).

## O que a suíte `crafting` cobre

- **Contrato e migração:** `0.18.0`, slots `crafting` / `crafting-autosave`; F9 não converte; F7 converte o save `long-travel` com backup `pre-crafting`; segundo F7 recusado; original carrega no `0.17.0`; save `0.17.0` não carrega direto; save `0.16.0` não pula versão (`SAVE_OTHER_SCENARIO`).
- **Janela:** materiais guardados, reservados e disponíveis; cinco tamanhos (1152×648, 1920×1080, 1280×720, 1024×576, 800×600) sem sobrepor a barra e sem rolar; arraste e restauração; clique e roda sobre a janela não chegam ao mundo; botões não seguram o teclado.
- **Vale, de ponta a ponta:** coleta de gel em combate, fabricação, salvar, reiniciar, carregar, consumir o tônico, salvar, host novo, carregar.
- **Recusas e repetições:** sem materiais (clique e `Enter`), material reservado, inventário cheio e o caso em que o lugar do gel consumido serve ao tônico, sem conversa, número repetido, dois pedidos iguais no mesmo lote, segundo clique e `Enter` com pedido pendente.
- **Pedido em andamento:** pausa e perda de foco antes do envio (não enviado); pausa depois do envio; fechar com o pedido na fila e enviado; afastar-se; prazo estourado (incerto, sem reenvio) e resposta tardia; host perdido; F2 com o pedido enviado.

Reserva e capacidade usam cópias temporárias do cenário com outra mochila; a receita é a mesma. O colete sintético não entra no cliente.

## Medições (uma máquina, uma execução)

| Medida | Valor |
| --- | --- |
| Do clique à resposta do Core, relógio real, host local, 8 fabricações | mediana 50,2 ms, máximo 50,3 ms (um tick de 20 Hz) |
| Reconstrução completa da oficina, média de 200 | 1,5 ms (0,9 a 1,5 ms entre execuções) |
| Memória estática do motor, sem janela | 104,5 MiB; +18,3 KiB e nenhum nó a mais depois de 20 aberturas e fechamentos |
| Menor fonte na oficina | 14 px |
| Pico do job, sem janela | 218,8 MiB de 480 |

## Defeitos encontrados e corrigidos durante o lote

- `craft_order.gd` usava um método `_set`, que colide com o do `Object`: erro de análise, antes de qualquer execução.
- Em 1024×576 a janela precisava rolar: o título "Oficina" passou a sair em janela baixa (D60-12).
- Na própria suíte: ponto de chegada não alcançável ou mais perto da mercadora que do artesão, e `Esc` sem janela aberta encerrando o jogo.

## Desvios e ressalvas

- **Aceite humano e CI integral pendentes.** A etapa `godot-crafting` foi acrescentada à CI, mas a CI integral não rodou. (O aceite foi registrado depois, em `SRC-167`/`168`, e a CI passou em `SRC-169`.)
- **Posição do Caio (preexistente, do cenário do LOTE060-A, não alterada):** ele fica sobre um objeto de 0,81 m e a 2,2 m da Mercadora Tessa. Do lado oeste, o `T` abre a Tessa em boa parte do espaço ao redor. Corrigir exigiria mudar o cenário publicado, o que pede aprovação.
- **Aparência:** o Caio usa o visual `villager-trainer`, igual ao da Dalva, e não há símbolo próprio de artesão no minimapa e no mapa.
- **Janela real não aprovada.** As suítes com janela não são confiáveis neste host e ficam no limite de memória; os limites do supervisor não foram alterados.
  - `crafting`, 1ª rodada (antes da correção de 1024×576): 515 verificações, 5 divergências (a de 1024×576 e 4 em torno da perda de foco, com o foco real da janela interferindo, por inferência); pico 487,5 MiB; a captura de 1152×648 falhou por falta de memória.
  - `crafting`, rodadas seguintes: duas pararam com `BLOCKED` depois da primeira imagem (na segunda, o motivo registrado foi o `WerFault` fora do job, sinal de queda do processo); uma sem `--shots` terminou em falha de segmentação com `Parameter "mem" is null`.
  - Para comparação, `long-travel` com janela, no cenário `0.17.0`, sem oficina: 114 divergências em 396 verificações, pico 472,6 MiB e mínimo livre 1987 MiB. Sugere que o problema não vem da oficina; não houve comparação sobre o commit-base, então isso não está provado.
  - Imagens conferidas (1ª rodada): 800×600 e 1280×720 legíveis, e a de material reservado em 1152×648. A correção de 1024×576 está conferida só pela geometria da rodada sem janela, não por imagem.
  - **Risco para o aceite:** jogando em janela grande sob o supervisor, o jogo pode cair por falta de memória.
- Não rodaram as demais suítes Godot (entre elas `minimap`, `vitality`, `journey`, `world` e `background-window`) nem os testes C#, porque Core, host e persistência não mudaram.
- Latência medida com o host local, sem rede; não diz nada sobre um servidor remoto.
- As ressalvas do LOTE060-A permanecem: sem a qualidade variável de `PCR-04`; a visão `crafting` descreve o primeiro personagem; a observação sobre `Vitals.Revive` em migrações antigas.

## Repetição em janela real (`SRC-153`, 29/12/2026)

O proprietário informou que usava o computador e precisou minimizar o Godot nas rodadas em janela acima. A ressalva "Janela real não aprovada" fica como histórico; esta seção a corrige. Repetição avisada antes, limites do supervisor originais, sem mudança em código, cenários ou contratos. Um monitor fora do job registrou a cada 250 ms a janela em foco e a memória: o Godot ficou em primeiro plano e sem minimizar em todas as amostras desde que a janela apareceu. A base `ece22f0` rodou de uma cópia extraída para pasta temporária, com o mesmo host, banco-semente, argumentos e monitor.

| Rodada | Resultado | Pico do job (limite 480) | Menor mínimo livre |
| --- | --- | ---: | ---: |
| `crafting`, atual | 515 verificações, 4 divergências | 488,3 MiB | 3942 MiB |
| `long-travel`, atual, 1ª | queda: `Parameter "mem" is null` | 480,7 MiB | 4275 MiB |
| `long-travel`, atual, 2ª | 292, 0 divergências | 473,7 MiB | 4134 MiB |
| `long-travel`, base, 1ª | 292, 0 divergências | 478,9 MiB | 4187 MiB |
| `long-travel`, base, 2ª | 292, 0 divergências | 477,5 MiB | 3945 MiB |

- **As 114 divergências da `long-travel` não se repetiram** (0 em duas rodadas completas, atual e base). A causa mais provável é a minimização informada.
- **As 4 divergências da `crafting` são um defeito da própria suíte, não interferência.** A inferência anterior estava errada. A suíte simula a perda de foco com `main.notification`; com janela, `field.gd` recalcula o foco a cada quadro a partir da janela real e desfaz a simulação. O pedido na fila foi descartado (`unsent`), mas o comando direto seguinte, que deveria ser recusado, saiu e fabricou uma unidade; as outras três falhas decorrem disso. Sem janela, 515 e 0. Não corrigido (código não podia mudar); correção `PROPOSED`: pular esse trecho quando há janela, ou provocar perda de foco real.
- **Memória:** com janela, o job trabalha entre 474 e 488 MiB, no limite de 480, tanto na base quanto no atual (cerca de 450 MiB privados do Godot; sem janela, o job fica em torno de 170 a 220 MiB). A margem apertada é anterior a este lote. A queda foi intermitente: uma em duas rodadas atuais e nenhuma em duas da base; a amostra é pequena demais para afirmar que o lote não influencia.
- **Visual:** as seis imagens (800×600, 1024×576, 1152×648, 1280×720, 1920×1080 e material reservado) estão legíveis. Em 1024×576 a oficina cabe sem rolar e sem o título "Oficina", o que antes só estava conferido por geometria. Em 800×600 e 1024×576 ela cobre parte do minimapa e do rastreador; a janela é arrastável.
- **Ainda não coberto:** perda de foco real com um pedido na fila, na janela (passo 10 do roteiro).

## Correção do teste de perda de foco (`SRC-154`, 29/12/2026)

A correção `PROPOSED` e o "ainda não coberto" acima são históricos. Só `client/crafting_autoplay.gd` mudou; o código de produção, Core, host, contratos, cenários e supervisor não.

- **Sem janela:** a perda de foco simulada continua como estava, com as três verificações.
- **Com janela:** as três simuladas não rodam, porque `field.gd` lê o foco real. Entraram verificações com foco real, como na suíte `background-window`: uma segunda janela nativa toma o foco.
  - Pedido na fila: descartado (`unsent`), nenhum pedido aceito sem foco, nada fabricado na volta.
  - Pedido enviado (host com 250 ms): a resposta chega sem foco e confirma uma única fabricação.
- **O que não roda é registrado:** sai como `crafting NÃO EXECUTADO` no log e em `not_run` no resumo, fora da contagem de verificações.

| Rodada | Verificações | Divergências | Não executadas | Pico do job |
| --- | ---: | ---: | --- | ---: |
| Sem janela | 515 | 0 | 2 (foco real, na fila e enviado) | 218,4 MiB |
| Com janela, 1ª | 525 | 0 | 3 (foco simulado) | 489,2 MiB |
| Com janela, 2ª | 525 | 0 | 3 (foco simulado) | 488,7 MiB |

Nas duas rodadas com janela os dois casos de foco real executaram, com o Godot em primeiro plano nas amostras do monitor (a janela de teste é do mesmo processo, então as amostras não mostram a troca; quem a confirma são as verificações). Validador independente sobre os três bancos: 1129/1129.

**Limitações:** a memória continua no limite. Na 2ª rodada com janela a captura de 1152×648 falhou por falta de memória (`Parameter "mem" is null`, em `_shoot`); a suíte terminou, mas faltou essa imagem. Duas rodadas sem queda não mostram que a queda intermitente acabou. A perda de foco real foi provocada por outra janela do próprio jogo, não por outro programa; minimizar com um pedido pendente não foi testado. O caso "enviado" depende de a troca de foco ser mais rápida que os 250 ms do host; se não for, ele é registrado como não executado.

## Impacto na CI

175 → 176 etapas: `godot-crafting`, depois de `godot-long-travel`, com cópia do banco dele em `seed_sources` e o próprio banco conferido pela validação independente. O mapa da CI seletiva já cobre o nome por `godot-*`.

**Contagem conferida (`SRC-168`, 29/12/2026):** o planejador `build_step_plan` foi chamado sem executar etapa alguma, na árvore atual e numa cópia temporária do `HEAD` `0e4f10e`.

| Plano | Etapas |
| --- | ---: |
| `--reproducible`, árvore atual | **176** (ids distintos) |
| `--reproducible`, `HEAD` | 175 |
| Sem `--reproducible`, árvore atual | 174 |

A única diferença de ids é `godot-crafting`. A CI reproduzível esperada é de 176 etapas executadas; isso **não** prevê que passem. Sem `REA_GODOT`, 38 delas ficam puladas.

## Roteiro de aceite humano (`PENDING`)

Na raiz do repositório, em PowerShell. `python` é o interpretador convencional (python.org).

```powershell
$env:REA_DOTNET = '<sdk>\dotnet.exe'
$env:REA_GODOT = '<pasta do Godot>\godot_console.exe'
$saves = "$env:TEMP\rea-060b\saves.db"
New-Item -ItemType Directory -Force (Split-Path $saves) | Out-Null
# A: partida anterior (0.17.0)
python -B game/tools/contained.py $env:REA_GODOT --path game/client res://region.tscn -- --scenario "$PWD\game\client\region-long-travel-scenario.json" --saves $saves
# B: oficina (padrão, 0.18.0), com o mesmo banco
python -B game/tools/contained.py $env:REA_GODOT --path game/client res://region.tscn -- --saves $saves
```

| # | Passo | Esperado |
| ---: | --- | --- |
| 1 | Em A, equipe com `F`, ande um pouco, `F5`, `Esc` | Save `long-travel` gravado |
| 2 | Em B, `F9`; depois `F7`; `F7` de novo | `F9` não converte; o primeiro `F7` converte e diz de onde; o segundo recusa sobrescrever |
| 3 | Vá ao Artesão Caio, ao sul (ele aparece no minimapa), e aperte `T` | Janela do Caio com a oficina; se abrir a Mercadora, afaste-se dela pelo sul e tente de novo |
| 4 | Sem gel, clique em "Fabricar" | "faltam materiais" e "o Core recusou"; nada muda |
| 5 | Derrote slimes no prado, `Z` para recolher, até ter 3 géis | Guardado e disponível sobem |
| 6 | Volte ao Caio e clique em "Fabricar" uma vez | Sem janela de confirmação; −3 géis, +1 tônico, "o Core fabricou" |
| 7 | Com 3 géis ou mais, aperte `Enter` | Uma unidade por toque |
| 8 | Arraste a janela, restaure; clique e gire a roda sobre ela; mude o tamanho da tela (inclusive 800×600 e maximizada) | Legível; o personagem não anda nem a câmera muda |
| 9 | `Esc`; abra de novo e saia andando | A oficina fecha com a conversa |
| 10 | Com a oficina aberta, `P` e `P`; depois `Alt+Tab` e volte | Nada é fabricado sozinho |
| 11 | `F5`, reinicie (`R` duas vezes), `F9` | Gel e tônicos como salvos |
| 12 | Gaste energia com uma habilidade, `C`, `F5`, feche, abra B e `F9` | O tônico consumido continua consumido |
| 13 | Aceite as missões da Ilda e do Bento até "Gosma no Prado" e abra a oficina com gel | Reservado mostra o que a missão pede; sem 3 disponíveis, recusa por material reservado |
| 14 | Confira `M` (mapa), minimapa e uma viagem longa | Como antes |

Resposta incerta, host perdido e reconexão não se produzem à mão; estão cobertos pela suíte.

## Aceite humano parcial (`SRC-155`, 29/12/2026)

O roteiro acima deixa de estar `PENDING` por inteiro. Resultado informado pelo proprietário, sem resultados por passo:

| Item | Situação |
| --- | --- |
| Funcionamento visual | confirmado |
| Fabricação | confirmada |
| Estabilidade geral | **não aprovada** |

Travamentos e encerramentos intermitentes em combate, redimensionamento, movimento atrás de árvore, aceite de missão, minimapa e minimização.

O banco do aceite ficou em pasta temporária `rea-060b-aceite-*`, com o save `long-travel` e os slots `crafting` e `crafting-autosave`. O cliente não grava log em arquivo (`project.godot` desliga), e a saída do supervisor só ficou no terminal.

Diagnóstico de causa raiz solicitado antes de qualquer correção ([resultado](#diagnóstico-de-causa-raiz-src-156-29122026)). Nenhum código de produção, limite ou supervisor foi alterado.

## Diagnóstico de causa raiz (`SRC-156`, 29/12/2026)

O proprietário autorizou seis execuções comparativas em janela, com os limites atuais, e entregou o histórico do terminal do aceite.

### O que o terminal do aceite mostra

| # | Cenário | Fim | Pico | Leitura |
| ---: | --- | --- | ---: | --- |
| 1 | `0.17.0` | 14,9 s, medidas impressas | 413,8 | normal |
| 2 | `0.18.0` | 681,8 s, medidas impressas | 490,0 | ao menos uma alocação negada; o Godot não imprimiu erro |
| 3 | `0.18.0` | `BLOCKED`: `godot.exe` não aberto (erro 5); `WerFault` fora do job | — | supervisor encerrou; houve falha com relatório do Windows |
| 4 | `0.18.0` | `BLOCKED`: `dotnet.exe` (erro 5) | — | supervisor encerrou; origem não determinável |
| 5 | `0.18.0` | `BLOCKED`: `dotnet.exe` (erro 5); `WerFault` | — | supervisor encerrou; houve falha com relatório do Windows |
| 6 | `0.18.0` | `BLOCKED`: `dotnet.exe` (erro 5) | — | supervisor encerrou; origem não determinável |
| 7 | `0.18.0` | 46,4 s, medidas impressas | 462,8 | **nenhuma alocação negada**; causa do encerramento não registrada |

Nenhuma das sete chegou aos 900 s do supervisor nem perto do piso de memória livre (mínimo de 2706 MiB nas que imprimiram medidas).

### O pico acima de 480 não é consumo

Experimento sem janela, em job próprio limitado a 100 MiB: um pedido de 200 MiB foi negado, o uso continuou em 36,7 MiB e `PeakJobMemoryUsed` foi a 237,1 MiB (com 80 MiB: negado, pico 116,9). O contador inclui o pedido negado. Logo, `peak_job_mib` acima do limite prova ao menos uma negativa, e não uso acima do limite. **Correção:** onde a seção `SRC-153` diz que o job "trabalha entre 474 e 488 MiB", leia-se que esses eram picos com pedido negado incluído; nas amostras de agora o uso nunca passou de 480,0 MiB.

Pela mesma razão, a checagem final `pico + supervisor > 512` (`contained.py:623`) compara um valor que pode nunca ter sido consumido. Não disparou nestas execuções.

### Seis execuções em janela

Base `ece22f0` e árvore atual em cópias temporárias, mesmo host, mesmo roteiro, `APPDATA` isolado com a mesma cópia do cache de shaders, `contained.run()` com o perfil inalterado. Um observador externo só acrescentou escuta: avisos do Job Object, códigos de saída e saída preservada. Aviso `JOB_MEMORY_LIMIT` = alocação negada.

| Rodada | Negativa (fase) | Resultado |
| --- | --- | --- |
| base `0.17.0`, 1ª | `godot.exe` atrás da árvore; `dotnet.exe` no aceite de missão | shader não compilou (`C9999: out of memory`); diálogo falhou ao alocar; **Core morreu** (`0xe0434352`) e o mundo parou até o fim |
| base `0.17.0`, 2ª | `godot.exe` e `dotnet.exe` ao redimensionar | terminou |
| atual `0.17.0`, 1ª | `godot.exe` em combate | **queda** `0xc0000005` 1,7 s depois |
| atual `0.17.0`, 2ª | `godot.exe` ao redimensionar | terminou |
| atual `0.18.0`, 1ª | `godot.exe` ao redimensionar | **queda** `0xc00000fd`, `WerFault` fora do job, `BLOCKED` 3 s depois |
| atual `0.18.0`, 2ª | `godot.exe` ao redimensionar | **queda** `0xc0000005` |

- **Memória antes da falha:** Godot entre 446 e 453 MiB privados, Core entre 24 e 28 MiB, job em 477–480 MiB. A folga é de poucos MiB.
- **CPU:** no máximo 1,13 núcleo dos 3 permitidos. O teto de CPU não explica os travamentos.
- **Memória livre:** mínimo de 2649 MiB; o piso de 1024 não atuou.
- **Quadros:** pior quadro de 819 ms na fase das árvores da rodada em que o shader falhou; nas demais, até cerca de 200 ms, no início e ao redimensionar.
- **Minimapa e minimização:** nenhuma negativa nem falha nessas fases.
- **Eventos do Windows:** nenhum registro de Application Error, WER ou .NET Runtime para essas falhas. A ausência deles no aceite não indica que não houve queda.
- **Base contra atual:** a negativa de memória ocorreu nas seis. A condição é anterior ao LOTE060-B. Com duas execuções por configuração, não dá para dizer se o lote muda a frequência das quedas (no `0.18.0` foram 2 em 2).

### Causas comprovadas

1. **O limite de 480 MiB nega alocações do cliente com janela**, na base e na atual, nos gatilhos árvore, combate, missão e redimensionamento.
2. A negativa **derruba o Godot** em parte dos casos, **mata o Core** em outros (tela viva, mundo parado) ou passa sem efeito visível.
3. **A evidência se perde:** em `BLOCKED` o supervisor descarta a saída e encerra o `WerFault`; o cliente não grava log e não lê o `stderr` do Core (`bridge.gd:58` usa só `stdio`).

Não está provado que cada encerramento do aceite teve essa causa.

### Hipóteses restantes

- **Acesso negado (erro 5):** não reproduzido em 9 inícios sob o supervisor, e um filho que sai ou é encerrado normalmente devolve erro 87, não 5 (853 mil aberturas). Hipótese: cópia do processo criada pelo Windows Error Reporting ao coletar a falha (mesmo nome, número novo, não abrível). Combina com 2 dos 4 bloqueios que citam `WerFault`; não observada diretamente.
- **Falso positivo por número de processo reaproveitado** (o do `remoting_desktop.exe`, LOTE055): pouco provável aqui, porque os nomes são da própria árvore.
- **Fim da execução 2 (681,8 s):** Core morto com janela fechada pelo jogador, ou outra causa. **Fim da execução 7 (46,4 s):** não é memória; `Esc` sem janela aberta (`main.gd:264`) ou o `X` encerram o jogo. O código de saída não foi impresso.

### Preservação de logs no bloqueio (`PROPOSED`, não implementada)

No `BLOCKED` ou saída diferente de zero, gravar fora do repositório: `stdout`/`stderr` já capturados (limitados aos 8 MiB atuais), o motivo, os processos conhecidos com código de saída (pelos handles que o supervisor já segura), pico e uso do job, e, no erro 5, nome, pai e estado do pai. Opcionalmente, a escuta `JOB_MEMORY_LIMIT`. Não muda limites, o que é encerrado nem o que vira `BLOCKED`. O observador temporário demonstrou a viabilidade: recuperou o código `0xc00000fd` de uma queda que terminou em `BLOCKED` sem nenhuma saída. Cuidados: os registros podem conter caminhos pessoais (não versionar); falha ao gravar não pode esconder o erro original. O `stderr` do Core e o log do Godot exigem mudança no cliente, à parte.

### Limites do diagnóstico

Roteiro automático de cerca de 2 minutos; arraste manual da borda, sessões longas e `Esc` acidental não foram cobertos; o erro 5 não se reproduziu; uma máquina só. Os registros brutos estão em pasta temporária, fora do repositório.

## Preservação de logs e evidências (`SRC-157`, 29/12/2026)

O proprietário autorizou a preservação em `contained.py`. A proposta acima passa a `IMPLEMENTED_LOCAL / TARGETED_TESTS_PASSED / NOT_COMMITTED`; o texto anterior é histórico, e a referência `contained.py:623` vale para o arquivo de antes desta mudança.

**Quando grava:** `BLOCKED`; outro erro do supervisor; raiz com saída diferente de zero; processo da árvore encerrado com código de exceção (`0x80000000` ou acima, como `0xc0000005` e `0xe0434352`); pico acima do limite do job (houve ao menos uma alocação negada), mesmo com saída zero. Um fim normal não grava nada.

**O que grava,** uma pasta por execução: `record.json` (motivo, gatilhos, comando, perfil, tempo, memória livre quando medida, pico, CPU, processos com o estado no instante da falha e depois da limpeza, e os processos que não puderam ser abertos, com nome, pai e estado do pai), `stdout.log` e `stderr.log` (os já capturados, até os 8 MiB de sempre).

**Onde e privacidade:** `REA_SUPERVISOR_LOGS` ou `%USERPROFILE%\REA-private\supervisor-logs`; uma pasta dentro do repositório é recusada. A pasta e o nome do usuário e o nome do computador viram marcadores; o ambiente não é gravado. O conteúdo impresso pelo programa é gravado como veio, fora essas trocas. Sem cifra, cópia de segurança nem expiração: a exclusão é manual. Neste host a pasta só é legível pelo próprio usuário, administradores e sistema.

**Contenção inalterada:** limites, perfil, o que é encerrado, o que vira `BLOCKED`, o retorno e a saída padrão são os mesmos; acrescenta-se uma linha em `stderr` quando grava. No bloqueio, a limpeza pode levar até 4 s a mais esperando a captura. Falha ao registrar vira aviso e não troca o erro original.

**Registros brutos do diagnóstico:** em `%USERPROFILE%\REA-private\lote060-b-diagnostico`, com `MANIFEST.sha256`: execuções comparativas, execuções anteriores em janela, scripts de observação, cópias do banco do aceite e o histórico de terminal fornecido pelo proprietário. As cópias foram conferidas por SHA-256 e não foram anonimizadas. Os caches de shader por execução ficaram de fora. A pasta original do aceite não foi alterada. O cliente não grava log em arquivo, então não há log do Godot do aceite a recolher.

**Testes dirigidos:**

| Verificação | Resultado |
| --- | --- |
| `test_contained.py` antes da mudança | 48/48 |
| `test_contained.py` depois (10 novos: fim normal, bloqueio, falha de processo, queda de filho, alocação negada, erro 5 em membro do job e em descendente, privacidade, destino no repositório, falha ao gravar) | 58/58, fora e sob o supervisor (aninhado: pico de 396,1 de 480 MiB) |
| `test_ci_resume.py` sob o supervisor | 15/15 |
| `test_ci_selective.py` fora do supervisor | 27/27 em três rodadas |
| `test_ci_selective.py` sob o supervisor | **26/27 na única rodada que começou** |

A falha é `KeyError: 'reused'` em `test_corrupted_or_missing_baseline_objects_are_not_reused`. A causa **não foi identificada** (`PENDING`). O teste isolado passou 25 vezes em 25 fora do supervisor, com o mesmo ambiente filtrado. Ele usa um executor simulado e não chama `contained.run`, do que se infere, sem provar, que a mudança não está no caminho. A repetição sob o supervisor foi recusada pelo piso de 2048 MiB livres (1,2 a 2,0 GiB no momento, por programas alheios), que não foi contornado.

**Limites:** o erro 5 real não se reproduziu e é simulado na abertura do processo; `Ctrl+C` e a morte do próprio supervisor não geram registro; o registro diz que houve alocação negada, mas não qual processo nem quando (a escuta `JOB_MEMORY_LIMIT` não foi implementada); o `stderr` do Core e o log do Godot continuam dependendo de mudança no cliente. Cada execução de `test_contained.py` sob o supervisor deixa um registro `PROCESS_CRASH`, pelo filho derrubado de propósito.

A proposta de perfil interativo está na [decisão do lote](../decisions/LOT-060-B-DECISIONS.md#perfil-interativo-proposed-src-157) e não foi implementada.

## Repetição do seletivo e conferência das evidências (`SRC-158`, 29/12/2026)

O proprietário autorizou repetir `test_ci_selective` sob o supervisor quando houvesse memória, com comparação com a base `ece22f0` caso a falha se reproduzisse, e aprovou no conceito o perfil interativo, sem autorizar a implementação.

| Verificação sob o supervisor, limites inalterados | Resultado |
| --- | --- |
| Suíte `test_ci_selective.py` completa, 10 rodadas | 27/27 em todas (270 execuções de teste); livre ao iniciar de 2907 a 3322 MiB |
| Só o teste que falhou, repetido por 541 s | 378 repetições, **0 falhas**; pico do job 112,4 MiB; menor livre 1696 MiB |
| `test_contained.py` | 58/58; pico 395,5 MiB |

**A falha não se reproduziu**, por isso não houve comparação com a base e **nenhuma causa é atribuída**, nem às alterações atuais nem à base.

O que a saída preservada da ocorrência mostra: a segunda execução daquele teste terminou com `ran=5 reused=3`, contra `ran=4 reused=4` quando passa. Exatamente uma etapa a mais foi executada, e é `headless-battle-1`, a que não trouxe `reused`; as duas asserções anteriores passaram e a execução terminou `PASSED`. É o comportamento de reaproveitamento recusado por não poder ser comprovado. O motivo da recusa fica no registro da etapa, no repositório temporário que o teste apaga, e **não foi preservado**. Hipótese não verificada: leitura de arquivo recém-gravado que falhou por um instante.

**Sugestão (`PROPOSED`, não aplicada):** a asserção passar a mostrar o motivo (`selective.reason`) quando falhar, para a próxima ocorrência se explicar no registro do supervisor. Muda só o teste.

**Preservação dos logs:** quatro registros em `supervisor-logs`, gravados por queda provocada (dois), saída diferente de zero (a própria falha do seletivo) e recusa por memória livre. Nos arquivos deles não sobrou o nome do usuário, o do computador, a pasta pessoal nem o e-mail do Git. O e-mail **não** é substituído pela troca de identificadores: não apareceu, mas apareceria se um programa o imprimisse.

**Integridade e permissões:** as 225 cópias do diagnóstico conferem com o `MANIFEST.sha256` (nenhuma alterada, ausente ou extra), e o banco original do aceite continua igual à cópia. Em `%USERPROFILE%\REA-private`, todos os itens herdam acesso apenas para o usuário, administradores e sistema. A pasta não está sob OneDrive; como o restante do disco, é alcançável pelo compartilhamento administrativo `C$`, restrito a administradores. O manifesto está na mesma pasta que as cópias: detecta corrupção, não adulteração deliberada.

## Motivo da recusa no teste e e-mail do Git (`SRC-159`, 29/12/2026)

O proprietário autorizou as duas alterações propostas, sem mudar reaproveitamento, limites ou critérios da CI, e sem o perfil interativo.

**Correção do registro anterior:** o motivo da recusa fica em `selective.reuse_rejection`, e não em `selective.reason` como diz a sugestão da seção `SRC-158`; `reason` descreve o armazenamento da etapa. Pelo mesmo erro, a sonda das 378 repetições teria impresso o campo errado se houvesse falha; a contagem de falhas não muda.

**Teste seletivo:** `test_corrupted_or_missing_baseline_objects_are_not_reused` passa a falhar mostrando `reuse_rejection`, `changed_components` e o estado da referência, antes de o teste apagar os temporários; a mensagem vai para o `stderr` e, sob o supervisor, para o registro da falha. A condição de aprovação é a mesma (a etapa trazer `reused` verdadeiro); antes a recusa aparecia como `ERROR` por `KeyError`, agora como `FAIL`. Um teste novo força a recusa e confere a mensagem. `ci_selective.py` é idêntico à base.

**E-mail:** novos registros trocam por `%GIT_EMAIL%` os e-mails das configurações de Git de sistema, usuário, repositório do diretório de trabalho e do REA, com os arquivos incluídos, e os de `GIT_AUTHOR_EMAIL`, `GIT_COMMITTER_EMAIL` e `EMAIL`. A leitura é dos arquivos locais: não inicia processo, não usa rede e não exibe o endereço. A saída devolvida a quem chamou não muda.

| Verificação | Fora do supervisor | Sob o supervisor |
| --- | --- | --- |
| `test_contained.py` (3 testes novos) | 61/61 | 61/61, pico 397,0 MiB |
| `test_ci_selective.py` (1 teste novo) | 28/28 | 28/28, pico 70,6 MiB |
| `test_ci_resume.py` | — | 15/15, pico 95,5 MiB |

O e-mail configurado neste host foi detectado (sem ser exibido). Os 236 arquivos privados anteriores continuam idênticos; nem os registros do supervisor nem as cópias brutas do diagnóstico o contêm.

**Limitações restantes:**

- Só são trocados e-mails configurados. Endereços de terceiros ou digitados em outro lugar permanecem.
- Não são lidos `GIT_CONFIG_COUNT`/`GIT_CONFIG_PARAMETERS`, configurações de outros repositórios nem caminhos de rede escritos como `\\servidor`.
- Formas codificadas (UTF-16, base64, `%40`, endereço partido entre linhas) escapam, como já ocorre com os nomes.
- Arquivo de configuração ilegível não impede o registro, para não perder a evidência: fica em `git_config_unreadable`, com aviso em `stderr`.
- O motivo da recusa aparece só nesse teste; outros testes do seletivo seguem sem ele.
- A causa da falha original continua **desconhecida** (`PENDING`).
- A mudança no teste e no supervisor invalida o reaproveitamento na próxima CI; CI integral segue pendente.

## Perfil interativo experimental (`SRC-162`, 29/12/2026)

O proprietário autorizou implementar o perfil conforme a proposta de `SRC-157`/`158`, sem tocar no Econômico, no Core, nos contratos, no renderizador ou nas funcionalidades do cliente, e pediu que as execuções em janela só comecem com a sua disponibilidade. Base: `0e4f10e`, cujo `game/` é idêntico ao de `ece22f0`.

**O que mudou:** `game/tools/play.py` (novo, sobre o `contained.py`), `game/tools/test_play.py` (novo, fora da CI), uma mensagem em `contained.py` e os comandos PowerShell no [README](../game/README.md#perfil-interativo-experimental-só-para-jogar-e-aceitar).

| Verificação | Fora do supervisor | Sob o supervisor Econômico |
| --- | --- | --- |
| `test_play.py` (27: separação, padrões, faixas, argumentos, memória, prazo, aviso, encerramentos, saves, registros) | 27/27 | 27/27, com 2 pulados; pico 53,8 MiB |
| `test_contained.py` | 61/61 | 61/61, pico 396,1 MiB |
| `test_ci_resume.py` | 15/15 | 15/15, pico 94,9 MiB |
| `test_ci_selective.py` | 28/28 | 28/28, pico 69,4 MiB |

Os dois casos pulados pedem centenas de MiB e não cabem no job externo de 480 MiB; fora dele, um pedido de 520 MiB é negado pelo Econômico e aceito pelo interativo, e um de 900 MiB é negado e registrado. Memória livre, executável do Godot e prazos curtos são simulados nos testes; o encerramento da árvore é verificado em processos reais, inclusive com a morte do próprio supervisor.

**Cliente real, sem janela, pelo `play.py`, com `APPDATA` e saves isolados:**

| Execução | Resultado |
| --- | --- |
| Suíte `crafting` | 97 ações, 478 verificações, 0 divergências; pico 215,5 MiB |
| Cliente parado sobre esses saves, `--seconds 360` | aviso no terminal; `BLOCKED: exceeded 360 s`; Godot e Core rodando no corte e encerrados depois; registro com 768 MiB; pico 158,1 MiB |
| Saves depois do prazo | banco idêntico byte a byte; o slot carrega em host novo com o mesmo estado |
| Ensaio do roteiro das seis (`0.18.0`) | limite aplicado de 768 MiB; `DONE`; pico 167,1 MiB; sem negativa |

Os saves reais do proprietário conservaram o mesmo hash antes e depois.

**Limites:**

- sem janela não há renderizador: esses picos **não** medem a margem frente aos 80%;
- o prazo com o cliente real não pegou uma gravação em andamento; esse caso só tem o teste com SQLite, que não é o host do jogo;
- o aviso aparece no terminal, não no jogo;
- `Ctrl+C` e a morte do supervisor encerram a árvore, mas não geram registro, como no Econômico;
- as saídas do jogo só chegam ao terminal no fim e continuam limitadas a 8 MiB; ultrapassar bloqueia, e numa sessão longa isso não foi medido;
- o erro 5 sem causa e as quedas que não sejam de memória não são resolvidos pelo perfil.

**Execuções em janela:** `PENDING`, aguardando o proprietário. O roteiro repete a matriz de `SRC-156` (base `0.17.0`, atual `0.17.0` e atual `0.18.0`, duas vezes cada) em cópias temporárias novas.

**Gravação:** arquivos versionados só pelas ferramentas de edição. Pelo shell, só em pasta temporária (cópias para o roteiro, bancos, logs) e os registros do supervisor. O CI integral não foi executado; a mudança em `contained.py` e os arquivos novos em `game/` invalidam o reaproveitamento na próxima CI.

## Execuções em janela no perfil interativo (`SRC-163`, 29/12/2026)

O proprietário aprovou as escolhas operacionais do perfil e autorizou as seis execuções com 768 MiB, sem aumento automático, com a memória conferida antes de cada uma e bancos isolados. O `PENDING` da seção anterior é histórico.

**Método:** a matriz e o observador de `SRC-156` (base `ece22f0` e árvore atual em cópias novas, `APPDATA` e saves isolados, mesmo roteiro automático), agora pela entrada `play.py`. O roteiro ganhou um teto de 600 s por execução, que não atuou. Memória livre antes de cada início: de 7034 a 7717 MiB.

| Rodada | Duração (s) | Pico informado (MiB) | Maior amostra do job (MiB) | Negativa | Pior quadro (ms) | Fim |
| --- | ---: | ---: | ---: | --- | ---: | --- |
| base `0.17.0`, 1ª | 106,4 | 769,2 | 761,8 | `godot.exe`, redimensionar +9,2 s | 213 | saída 0, `DONE` |
| atual `0.17.0`, 1ª | 105,9 | 775,5 | 767,2 | `godot.exe`, redimensionar +9,2 s | 186 | saída 0, `DONE` |
| atual `0.18.0`, 1ª | 116,1 | 768,4 | 733,1 | `godot.exe`, redimensionar +9,1 s | 194 | saída 0, `DONE` |
| base `0.17.0`, 2ª | 107,2 | 771,1 | 756,1 | `godot.exe`, redimensionar +9,2 s | 188 | saída 0, `DONE` |
| atual `0.17.0`, 2ª | 105,7 | 774,0 | 745,5 | `godot.exe`, redimensionar +9,1 s | 191 | saída 0, `DONE` |
| atual `0.18.0`, 2ª | 116,2 | 772,5 | 725,7 | `godot.exe`, redimensionar +9,1 s | 186 | saída 0, `DONE` |

### Aprovado

- **Execução:** 6 de 6, todas com saída 0 em todos os processos, sem queda, `WerFault`, `BLOCKED`, processo sobrando, falha no cliente ou linha em `stderr`.
- **Core:** cerca de 30 ticks por segundo em todas as fases.
- **Quadros:** o pior foi de 213 ms, na fase parada do início; fora dela, até 58 ms.
- **Saves:** os seis bancos isolados passam em `integrity_check`, os hashes dos dados conferem e cada slot carrega em um host novo.
- **Preservação:** saves reais, árvore do repositório (1327 arquivos, `sha256`), as 225 cópias do diagnóstico e os registros privados anteriores inalterados.
- **Registros:** um por execução, `MEMORY_DENIED`, com o perfil de 768 MiB e 3600 s.

### Reprovado

- **Alocação negada em 6 de 6.** Sempre no mesmo ponto: na passagem dos 12 tamanhos seguidos para a janela maximizada.
- **Meta de 614,4 MiB não atingida.** O job chegou ao limite (de 94% a 100% nas amostras). Os picos acima de 768 incluem o pedido recusado e não são consumo.
- **Critério 3 da proposta não cumprido.** A proposta manda, nesse caso, rever o padrão; nada foi aumentado.

Antes do redimensionamento o job ficou em até 475,5 MiB (62% do orçamento). Do redimensionar em diante subiu a 725–767 MiB, manteve-se alto na minimização e voltou a no máximo 496,7 MiB ao fim. A demanda real no redimensionamento é **desconhecida**, porque o limite a corta.

**Comparação com `SRC-156` (480 MiB):** lá houve negativa nas seis, em várias fases, com três quedas do Godot e uma morte do Core; aqui, negativa nas seis só no redimensionamento, sem queda. Base e árvore atual se comportam igual, logo a negativa não vem do LOTE060-B. São duas execuções por configuração: não provam que uma negativa nunca derrube o jogo.

### Inconclusivo

O observador externo marcou a janela como **sem resposta** (`IsHungAppWindow`) em cerca de 90% das amostras, como também ocorre nos registros de `SRC-156`. Os quadros e os ticks medidos por dentro continuaram normais, e a mesma verificação marcou 0 de 13 outras janelas abertas. A causa não foi identificada; a responsividade vista pelo jogador depende de observação humana.

### Não executado

- sessão manual de 30 minutos ou mais, com arraste da borda e amostras de memória (critério 4);
- fim do prazo em janela, aviso de 5 minutos em sessão real e aceite humano (critérios 5, em janela, e 6);
- gravação em andamento no instante do prazo com o host do jogo;
- outro orçamento além de 768 MiB;
- fechamento pelo jogador (`Esc`, `X`) e `Ctrl+C` com o cliente em janela;
- CI integral; `test_play.py` continua fora da CI.

### Ressalvas mantidas

O aviso de encerramento aparece só no terminal. O prazo durante uma gravação só foi testado com SQLite, não com o host. A CI não detecta regressões no perfil.

**Registros brutos:** em `%USERPROFILE%\REA-private\lote060-b-perfil-interativo-20261229`, com `MANIFEST.sha256` (101 arquivos, 3 MiB, sem os caches de shader), sem anonimização. A cópia foi feita por script, fora do repositório.

## Medição com 1024 MiB (`SRC-164`, 29/12/2026)

O proprietário autorizou duas execuções com 1024 MiB **exclusivamente para medição**, mantendo 768 MiB como padrão, sem mudar código, configurações, limites da CI ou evidências.

**Método:** o mesmo de `SRC-163` (mesma cópia do cliente atual, observador, cache de shaders, roteiro e sequência de redimensionamento), com `--memory-mb 1024`, `APPDATA` e saves isolados. Memória livre antes: 5543 e 5590 MiB.

| Medida (MiB) | `0.17.0` | `0.18.0` |
| --- | ---: | ---: |
| Antes (mediana dos 5 s anteriores) | 457,9 | 470,7 |
| Durante: maior amostra do job (ao maximizar) | 815,4 | 828,3 |
| Pico informado pelo contador do job | 815,4 | 828,3 |
| Do qual `godot.exe` / `dotnet.exe` (maiores amostras) | 785,2 / 27,6 | 797,5 / 28,1 |
| Janela restaurada, antes de minimizar (último 1 s) | 737,7 | 757,9 |
| Depois das três minimizações, fim do roteiro | 487,7 | 495,4 |
| Saldo em relação ao "antes" | +29,8 | +24,7 |
| Alocações negadas | 0 | 0 |
| Frente a 819,2 (80%) | 79,6%, dentro | 80,9%, **9,1 acima** |

Sem negativa, o pico informado é consumo real e coincide com a maior amostra (amostragem a cada 0,1 s; maior intervalo 105 ms). Cada passo do redimensionamento soma memória que não volta ao tamanho seguinte: cerca de 458 a 471 antes, 596 a 607 em 1920×1080, 711 a 712 após os 12 tamanhos seguidos, 815 a 828 maximizada.

**Retorno:** parcial. A restauração da janela libera pouco; a queda grande só aparece com as minimizações, e sobram 25 a 30 MiB. Nas execuções de 768 MiB o saldo do `0.18.0` foi parecido (+21 a +22) e o do `0.17.0`, próximo de zero. Sem minimizar, não se mediu se a memória voltaria sozinha.

**Correção (`SRC-165`):** a leitura "a restauração libera pouco; a queda grande só aparece com as minimizações" está **errada**. A amostra "antes de minimizar" terminava cerca de 1,5 s depois do último redimensionamento, e a memória cai sozinha cerca de 3 s depois dele. Os valores medidos acima continuam válidos; a interpretação é [a de `SRC-165`](#ciclos-restauração-sem-minimizar-e-cena-vazia-src-165-29122026).

**Responsividade:** 30 ticks por segundo; pior quadro de 200 ms no início e até 56 ms nas demais fases; no redimensionar, até 33 ms. O indicador externo de janela sem resposta repetiu o comportamento anterior (cerca de 90%) e segue **inconclusivo**.

**Saves e encerramento:** saída 0 em todos os processos, sem falha, `stderr` vazio e sem registro do supervisor (fim normal não grava). Os dois bancos passam em `integrity_check`, os hashes conferem e carregam em host novo. Saves reais, árvore (1327 arquivos) e as duas pastas anteriores de evidência inalterados.

**Contadores do motor (indício, não prova):** a memória de vídeo que o Godot reporta sobe de 43 para até 55 MiB com a resolução e volta a 45; a estática fica em 89. Os cerca de 350 MiB a mais aparecem só na memória privada do processo, fora do que o motor contabiliza. O renderizador é `gl_compatibility` (OpenGL 3.3, driver NVIDIA 621.47); a hipótese é alocação do driver ou de buffers de janela, **não verificada**.

### Investigação proposta (`PROPOSED`, não autorizada)

Só em cópias temporárias, sem mudar o cliente ou o renderizador do projeto:

1. restaurar sem minimizar e amostrar por 60 s, para ver se a memória volta sozinha;
2. repetir o ciclo várias vezes na mesma sessão (`REA_DIAG_CYCLES`), para distinguir patamar de vazamento;
3. repetir a sequência numa cena vazia, para separar motor e driver do conteúdo do cliente;
4. comparar com outro driver de renderização do Godot (por exemplo `opengl3_angle`);
5. só se preciso, avaliar ferramenta existente de análise de memória (GOV-005) antes de qualquer instalação.

Os itens 1 a 3 foram autorizados e executados em `SRC-165` (abaixo); 4 e 5 seguem não autorizados.

**Limites:** uma execução por cenário, um só computador e uma só tela; outra resolução pode exigir mais. A negativa a 768 MiB não derrubou o jogo nas seis execuções de `SRC-163`, o que não garante que nunca derrube.

**Registros brutos:** em `%USERPROFILE%\REA-private\lote060-b-medicao-1024-20261229`, com `MANIFEST.sha256`, sem anonimização; cópia feita por script, fora do repositório.

## Ciclos, restauração sem minimizar e cena vazia (`SRC-165`, 29/12/2026)

O proprietário autorizou os itens 1 a 3 da investigação proposta em `SRC-164`, só em cópias temporárias, com saves isolados, orçamento de 1024 MiB, repetições limitadas e parada em nova negativa ou contenção. Os itens 4 (outro driver) e 5 (ferramenta externa) não foram autorizados.

**Método:** um único roteiro temporário, igual nas duas cenas: 10 s parado; 5 ciclos com a sequência de redimensionamento de `SRC-163`/`164`; janela restaurada sem minimizar por 60 s após o 1º e o 5º ciclo e por 10 s após os demais; uma minimização no fim, como contraste. Cliente atual no cenário `0.18.0`, parado no ponto inicial; cena vazia em projeto temporário (um só nó, sem câmera, sem Core) com a mesma janela, o mesmo teto de quadros e o mesmo renderizador (`gl_compatibility`, OpenGL 3.3, NVIDIA 621.47, tela 1920×1080). Perfil interativo com `--memory-mb 1024`, `APPDATA` e saves isolados, o mesmo observador, amostras a cada 0,1 s. Quatro execuções alternadas, nenhuma repetida. Livre antes de cada uma: de 5436 a 5648 MiB.

| Job agregado (MiB) | Cliente 1ª | Cliente 2ª | Vazia 1ª | Vazia 2ª |
| --- | ---: | ---: | ---: | ---: |
| Antes (fim dos 10 s parado) | 435,6 | 417,4 | 211,1 | 211,3 |
| Pico, ciclo 1 | 828,5 | 829,4 | 560,8 | 544,9 |
| Pico, ciclo 2 | 846,0 | 865,3 | 612,5 | 553,7 |
| Pico, ciclo 3 | 854,5 | 832,3 | 592,2 | 577,3 |
| Pico, ciclo 4 | 849,3 | 837,2 | 606,9 | 572,1 |
| Pico, ciclo 5 | 803,4 | 841,6 | 624,1 | 536,3 |
| Restaurada, ciclo 1 (60 s) | 492,3 | 466,7 | 242,4 | 238,7 |
| Restaurada, ciclo 2 | 501,4 | 481,2 | 233,1 | 234,5 |
| Restaurada, ciclo 3 | 491,5 | 471,3 | 241,4 | 243,9 |
| Restaurada, ciclo 4 | 482,6 | 470,9 | 219,4 | 247,3 |
| Restaurada, ciclo 5 (60 s) | 465,2 | 459,4 | 245,3 | 247,1 |
| Depois de minimizar | 465,2 | 447,0 | 219,4 | 247,1 |

| Por processo (MiB) | Cliente 1ª | Cliente 2ª | Vazia 1ª | Vazia 2ª |
| --- | ---: | ---: | ---: | ---: |
| `godot.exe` antes | 405,7 | 387,5 | 209,7 | 209,9 |
| `godot.exe` restaurada, ciclo 1 | 462,1 | 436,4 | 241,1 | 237,4 |
| `godot.exe` restaurada, ciclo 5 | 437,8 | 432,0 | 244,0 | 245,8 |
| `godot.exe` maior amostra | 827,5 | 835,1 | 622,8 | 576,1 |
| Core (`dotnet.exe`), faixa | 19,1 a 27,6 | 19,2 a 27,7 | não existe | não existe |

### O que os dados mostram

- **Recuperação, sem minimizar:** a memória cai sozinha de 2,8 a 3,2 s depois do último redimensionamento, nos 20 ciclos, e fica estável até o fim da espera.
- **Patamar, sem crescimento contínuo nos 5 ciclos:** o nível restaurado não sobe de ciclo para ciclo; no cliente, o do 5º ficou abaixo do do 1º. Os picos variam sem tendência.
- **Retorno parcial:** sobram, acima do nível de antes, de 30 a 66 MiB no cliente e de 8 a 36 MiB na cena vazia. No cliente, 14 a 16 MiB aparecem nos contadores do próprio motor (memória de vídeo e de buffers, que não voltam); na cena vazia os contadores não mudam.
- **Core:** não cresce com o redimensionamento; a sobra é do `godot.exe`.
- **Cena vazia:** o pico também aparece sem conteúdo e sem Core, com 325 a 413 MiB acima do nível parado, contra 368 a 448 no cliente. O conteúdo do cliente não é necessário para o fenômeno. A cena vazia **não separa** motor, driver e sistema de janelas, e **nada é atribuído ao driver**.
- **Minimizar** no fim mudou de 0 a 26 MiB; não é o que devolve a parte grande.
- **Orçamento:** nenhuma negativa a 1024 MiB. Os picos do cliente chegaram a 854,5 e 865,4 MiB (83,4% e 84,5%), acima da meta de 80% e acima do padrão de 768 MiB, que não foi alterado. A escolha do valor segue `PENDING`.

**Hipótese não testada:** como a devolução leva cerca de 3 s e a sequência muda o tamanho a cada 0,12 a 1,5 s, o degrau de cada passo pode ser memória ainda não devolvida dos passos anteriores. Repetir com intervalos maiores que 3 s testaria isso; `PROPOSED`, não executado.

**Responsividade e encerramento:** saída 0 em todos os processos, sem negativa, queda, `BLOCKED`, `stderr` ou registro do supervisor. Pior quadro ao redimensionar: 56 ms; restaurada: 23 ms. A janela ficou em primeiro plano; só esteve minimizada na fase prevista. Os dois bancos do cliente passam em `integrity_check`, a árvore do repositório (1327 arquivos) ficou idêntica durante a série e nenhum `godot`/`dotnet` restou.

**Limites:** um computador, uma tela, um renderizador e um driver; redimensionamento por roteiro, não por arraste; cliente parado, sem combate, árvores ou mapas, por isso o "antes" (417 a 436 MiB) é menor que o de `SRC-164` e os picos não são comparáveis um a um; cena vazia sem câmera, logo sem os buffers 3D; 5 ciclos (cerca de 4 min por execução) não excluem um crescimento lento em sessão longa.

**Registros brutos:** em `%USERPROFILE%\REA-private\lote060-b-memoria-ciclos-20261229`, com roteiro, amostras e `MANIFEST.sha256` (42 arquivos), sem anonimização e sem os caches de shader; cópia feita por script, fora do repositório. Nenhum arquivo do cliente, do supervisor, da CI ou do perfil foi alterado; só a documentação, pelas ferramentas de edição.

## Encerramento da investigação e preparo do aceite (`SRC-166`, 29/12/2026)

O proprietário deu por encerrada a investigação direcionada de memória, com as limitações e a meta de 80% não atingida, e pediu o [roteiro de aceite com o perfil de 1024 MiB](LOT-060-B-ACCEPTANCE.md). O roteiro acima, da seção `LOTE060-B`, é histórico. Candidatas gráficas: [decisões](../decisions/LOT-060-B-DECISIONS.md#encerramento-da-investigação-de-memória-src-166-29122026).

**Ensaio dos comandos (sem janela):** os blocos foram extraídos do arquivo e executados em pasta temporária, com `--headless --quit-after 900` acrescentado. Seis blocos sem erro de sintaxe; três aberturas com saída 0 (pico de 157 MiB de 1024); o amostrador encontrou Godot e Core e parou sozinho. O ensaio levou a duas correções antes da entrega: o resumo descarta os 30 s de abertura e os 5 s finais, e o roteiro indica onde aparece a linha do pico. O resumo corrigido foi conferido com amostras sintéticas. **Não ensaiados:** a janela, os 14 passos, o prazo e o bloco de conferência do save real.

Nenhum código foi alterado; sem CI integral. Documentação pelas ferramentas de edição; pelo shell, só arquivos em pasta temporária.

## Aceite humano geral e conferência das evidências (`SRC-167`, 29/12/2026)

O proprietário **aprovou o aceite humano geral** do LOTE060-B com o perfil interativo de 1024 MiB e autorizou levar o padrão a 1024 MiB se as evidências não contradissessem o aceite. **Não contradizem.** Elas também não comprovam os passos do roteiro um a um.

A execução não seguiu o bloco de preparação do [roteiro](LOT-060-B-ACCEPTANCE.md): os saves ficaram em `%TEMP%\rea-060b-aceite-*`, sem `Tee-Object`, e o amostrador gravou o CSV na raiz de `D:`. Foram conferidos o histórico do PowerShell, os registros do supervisor, o CSV e cópias dos bancos.

### Sessão de 1024 MiB

| Item | O que há |
| --- | --- |
| Comando | `play.py --memory-mb 1024 --seconds 3600`, partes 0 e 1, com saves isolados |
| Duração amostrada sem lacunas | 16:48:23 a 17:10:50: **22 min 27 s**, 1317 amostras. Passa dos 900 s do Econômico |
| Duração compatível, **não comprovada** | cerca de 32 min: a parte 1 abriu perto das 16:38 e o jogo fechou às 17:10:50. Os registros não provam que foi uma única abertura |
| Godot + Core (memória privada, 1 amostra/s) | 444 a 465 MiB com o jogo aberto, Core de 24 a 33; sem crescimento |
| Pico do job | **não guardado** (só apareceu no terminal) |
| Alocação negada, queda, `BLOCKED`, saída diferente de 0 | **nenhum registro** do supervisor; qualquer um deles geraria um. Interrupção por `Ctrl+C` ou fechamento do terminal não gera |
| Saves | `integrity_check` `ok` e SHA-256 das revisões conferido; conversão com backup `pre-crafting` |

No intervalo amostrado não há pico compatível com redimensionamento (os de `SRC-165` passam de 800 MiB e duram segundos), e a pasta dos saves não mudou depois de 16:44:47, o que indica que não houve salvar nem carregar. Os registros não dizem o que foi feito nesse intervalo.

**O que o último save (16:44:17) registra:** conversa, caminhada e viagens (com um cancelamento), habilidades, um slime derrotado, saque recolhido, **uma fabricação** (−3 géis, +1 tônico), "Notícias do Batedor" aceita, entregue e paga uma vez, "Gosma no Prado" aceita e não concluída, e dois autosaves. O progresso posterior a esse horário não foi gravado.

**Sem registro, nem a favor nem contra:** minimapa e mapa, redimensionamento, maximização, minimização, segundo plano, pausa, `Enter` na oficina, recusa sem material, consumo de tônico, `F9` e `F6` depois de reabrir, `Shift+F5` final, parte 2 e prazo.

### Tentativas com o perfil econômico (480 MiB), separadas do aceite

Depois do roteiro de `SRC-166`, `contained.py` foi usado sem `--saves`. Os registros guardam quatro encerramentos; o histórico mostra uma só linha, porque repetições seguidas do mesmo comando não são contáveis por ele.

| Início | Fim | Resultado | Pico (MiB) | Negativa |
| --- | --- | --- | ---: | --- |
| 16:12 | 16:27 | `BLOCKED`: passou de 900 s | 458,7 | não |
| 16:27 | 16:31 | `BLOCKED`: `godot.exe` não aberto (erro 5) | 487,0 | sim |
| 16:32 | 16:33 | `BLOCKED`: o mesmo, e `WerFault` fora do job | 483,7 | sim |
| 16:35 | 16:36 | saída 0 | 486,2 | sim |

Pico acima de 480 inclui o pedido negado. Essas tentativas **não entram no aceite** e não dizem nada sobre o perfil de 1024 MiB. Como rodaram sem `--saves`, usaram o **save real**, modificado às 16:35:42 nesse intervalo: ele passa em `integrity_check` e os SHA-256 das revisões conferem, mas não há hash anterior para comparar. A sessão de 1024 MiB não o alterou (a data dele é anterior a ela). A tentativa da manhã, também em 480 MiB, é a do aceite parcial de `SRC-155`, anterior ao perfil.

### Mudança e testes

`MEMORY_MB` em `play.py` passou de `(640, 768, 1024)` para `(640, 1024, 1024)`: padrão igual ao teto, início com 2560 MiB livres, 3600 s mantidos. `contained.py`, o perfil Econômico e a CI não mudaram.

| Verificação | Resultado |
| --- | --- |
| `test_play.py`, antes da mudança | 27/27 |
| `test_play.py`, depois | 27/27; sob o Econômico, 27/27 com 2 pulados (pico 55,0 MiB) |
| `test_contained.py`, sob o Econômico | 61/61 (pico 398,3 MiB) |
| Cliente real sem janela, sem `--memory-mb`, `APPDATA` e saves isolados | job de 1024 MiB, saída 0, pico 156,6 MiB, sem registro; save real inalterado |

Os valores esperados de `test_play.py` acompanharam o padrão; o pedido que deve ser negado passou de 900 para 1100 MiB. **Sem execução em janela** com o padrão novo e sem CI integral.

**Meta de 80%:** continua **não atingida** nas medições automatizadas: 854,5 e 865,4 MiB (83,4% e 84,5% de 1024). Os 465 MiB desta sessão são amostras de memória privada, não o pico do job, e não revogam essas medições.

**Registros:** cópias em `%USERPROFILE%\REA-private\lote060-b-aceite-20261229`, com `MANIFEST.sha256`; os quatro registros de 480 MiB estão em `supervisor-logs`. Feitas pelo shell, fora do repositório; documentação e código pelas ferramentas de edição.

## Saves reais nas tentativas fora do roteiro (`SRC-168`)

O proprietário pediu o registro e determinou que os saves reais **não sejam modificados, restaurados ou excluídos**.

- As [tentativas em 480 MiB](#tentativas-com-o-perfil-econômico-480-mib-separadas-do-aceite) de depois de `SRC-166` rodaram sem `--saves`, portanto sobre o banco real: `saves.db`, na pasta de dados do cliente no perfil do usuário (`app_userdata`).
- `saves.db` foi modificado pela última vez em 29/12 às 16:35:42, dentro dessas tentativas, e a data continua essa nesta conferência.
- A integridade e os hashes das revisões foram conferidos em `SRC-167`. Não há hash anterior às tentativas: **não dá para saber o que elas mudaram**.
- A pasta não tem backup `pre-crafting`, que o `F7` cria na conversão; isso indica que não houve conversão nela.
- Os dois backups mais antigos (`pre-behavior` e `pre-world`, de 19 e 20/12) não têm data alterada.
- O SHA-256 dos três arquivos foi guardado na pasta privada da evidência, para detectar mudanças **a partir de agora**. Só leitura; os bancos não foram abertos nesta conferência.

## Aprovação final pré-CI (`SRC-168`, 29/12/2026)

D60-07 a D60-12 `APPROVED` para o escopo do lote; aceite humano geral e estabilidade do perfil de 1024 MiB nas condições avaliadas confirmados, em `VERIFIED_WITH_CAVEATS`. A lacuna de duração e a meta de 80% não atingida foram aceitas como ressalvas; nenhuma verificação sem registro passa a comprovada. [Decisão e pendências preservadas](../decisions/LOT-060-B-DECISIONS.md#aprovação-final-pré-ci-src-168-29122026).

Nenhum código foi alterado nesta etapa; sem CI integral, commit, tag, push ou reset. Documentação pelas ferramentas de edição; pelo shell, só fora do repositório (cópia do `HEAD` e scripts de contagem em pasta temporária e o arquivo de hashes na pasta privada).

## Encerramento técnico e CI reproduzível (`SRC-169`, 29/12/2026)

O proprietário executou a CI reproduzível e pediu a conferência, a classificação dos registros e a documentação para publicação. Manifesto, resumo, relatório, checkpoints e registros locais foram lidos; a CI **não** foi repetida.

### Execução

`20261229T224241Z-e4e9e37c`: `PASSED 176/176`, `cached=0`, `ran=176`, `reused=0`, `leftovers=0`, `reproducible=true`, `selective=false`, perfil `economic`, SDK 10.0.405, `elapsed_s=2155.6`, `cpu_s=1394.7`, `min_free_mib=3314`, `max_job_mib=396.2`, `max_sup_mib=33.2`. `git_head_status=VERIFIED`, motivo vazio, `git_head=0e4f10eabb922280b7ec85259dce95045c55ab56`: é o commit-base, não as alterações locais testadas.

### Correspondência com as fontes locais

Recalculado depois da execução, com as funções da própria CI:

| Item | Valor no manifesto | Conferência |
| --- | --- | --- |
| `source_tree_hash` (`game/` e `toolkit/`) | `8d487f0a20455e8813068a04b6700559953d5a513e8e9a01b25d9e5db90474c9` | igual à árvore atual |
| `deps_fingerprint` | `f447dfdbc7cb54d35bd481235f9e1ac81ce563747eec63e6607ca5afeb7e01d7` | igual |
| `env_fingerprint` | `10c7c8fb8d8dd746c90a99acde73fe910777da7c60ff5faa1c2c13a28e04c4d1` | igual |
| `tools_fingerprint` (Python, .NET, Godot) | SHA-256 dos três executáveis | iguais |

Os 176 checkpoints têm selo válido, artefatos declarados com o mesmo hash, saída igual à esperada e nenhum passo pulado ou reaproveitado. As DLLs da cópia limpa são idênticas às da árvore.

| Verificação da execução | Resultado |
| --- | --- |
| Testes C#: Core, persistência, SimLab | 808, 188 e 53, sem falha |
| `test_contained`, `test_ci_resume`, `test_ci_selective`, validador | 61, 15, 28 e 53 |
| `godot-crafting` | 515 verificações, 0 divergências; **2 não executadas** (foco real, sem janela) |
| `godot-long-travel` | 292 verificações, 0 divergências |
| Validação independente: contratos e SimLab | 3193/3193 e 644/644 |

### Registros de falha gravados durante a execução

58 registros do supervisor, entre 19:44 e 20:18 (hora local), todos `COMPLETED`, no mesmo perfil Econômico, **mantidos** onde estão.

| Classe | Registros | Etapas | O que confirma |
| --- | ---: | --- | --- |
| Recusa esperada | 55 | `headless-rejects-*` | saída 2, a esperada; são as 55 fixtures inválidas, uma vez cada |
| Falha simulada | 1 | `contained-tests` | um filho encerrado de propósito com `0xc0000005` |
| Falha simulada | 1 | `interruption` | 10 processos que se matam nos pontos de `REA_CRASH_AT` |
| Falha simulada | 1 | `simlab-end-to-end` | 4 processos que se matam por `REA_SIMLAB_CRASH_AFTER` |
| **Contenção inesperada** | **0** | — | nenhum `BLOCKED` nem prazo, nenhuma alocação negada, nenhum processo que não pôde ser aberto |

### Observações de publicação (não bloqueantes)

- Três `.pyc` em `toolkit/`, de 16/12 (anteriores ao lote), entraram no `source_tree_hash` e são ignorados pelo Git. Os três fontes `.py` são rastreados.
- Com `core.autocrlf=true` e sem `.gitattributes`, 27 arquivos de `game/` e `toolkit/` diferem, só no fim de linha, do que o commit grava (25 sem alteração desde o `HEAD`, mais `game/README.md` e `make_region.py`).
- Por isso o `source_tree_hash` comprova a correspondência **com esta árvore de trabalho**; um clone novo pode calcular outro valor com o mesmo conteúdo.

### Ressalvas que permanecem

- **Aceite humano:** geral, com 22 min 27 s comprovados e sem resultado individual por passo.
- **Perfil interativo:** `EXPERIMENTAL`.
- **Memória:** meta de 80% não atingida; em 480 MiB o cliente com janela não tem margem; a CI não mede o cliente com janela.
- **Cobertura:** a CI roda o Godot sem janela (sem desenho nem foco real) e não roda `test_play.py`.
- **Estabilidade:** satisfatória nas condições avaliadas. O erro 5 e o `KeyError: 'reused'` não apareceram nesta execução; uma execução não os explica nem os encerra.

As [pendências preservadas](../decisions/LOT-060-B-DECISIONS.md#pendências-preservadas) continuam, salvo a CI integral. O estado externo da CI pode ser apagado pela próxima execução; cópias do manifesto, do resumo, do relatório e a classificação com o SHA-256 dos registros estão em `%USERPROFILE%\REA-private\lote060-b-ci-20261229`, com `MANIFEST.sha256`. Feitas pelo shell, fora do repositório; a documentação, pelas ferramentas de edição. Nenhum código foi alterado; sem staging, commit, tag, push ou reset.

## Arquivos e como foram gravados

- **`SRC-159`:** `contained.py`, `test_contained.py`, `test_ci_selective.py`, `game/README.md` e a documentação, pelas ferramentas de edição. Pelo shell, nada no repositório: hashes de conferência em pasta temporária e os registros gravados pelos testes.
- **`SRC-158`:** só documentação, pelas ferramentas de edição. Pelo shell, nada em arquivo versionado: clone local da base em pasta temporária (não usado, porque a falha não se reproduziu), sondas e conferências em pasta temporária e os registros gravados pelos testes.
- **`SRC-157`:** `game/tools/contained.py`, `test_contained.py`, `game/README.md` e a documentação, pelas ferramentas de edição. Pelo shell, só fora do repositório: cópia dos registros brutos e do manifesto para a pasta privada (PowerShell), extração do histórico de terminal da transcrição da sessão para a mesma pasta (script Python em pasta temporária) e os registros gravados pelos testes. Nenhum gerador do projeto gravou arquivo.
- **Ferramentas de edição de arquivo:** `game/client/craft_order.gd`, `workshop_panel.gd` e `crafting_autoplay.gd` (novos); `quest_layer.gd` e `region.gd`; `game/tools/ci_resume.py`, `test_ci_resume.py`, `test_ci_selective.py` e `make_region.py` (só o comentário do cabeçalho); `game/README.md` e a documentação.
- **Geradores do projeto:** nenhum gravou arquivo (`make_region.py` só com `--check`).
- **Shell:** nenhuma gravação em arquivo versionado; scripts de execução, bancos, logs e imagens ficaram em pasta temporária fora do repositório.
