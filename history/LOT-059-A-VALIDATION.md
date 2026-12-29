# Evidências direcionadas — LOTE059-A

## Encerramento (`SRC-147`)

Estado: `LOCAL_CONSOLIDATED / HUMAN_ACCEPTANCE_RECORDED / REPRODUCIBLE_CI_PASSED / VERIFIED_WITH_CAVEATS / NOT_COMMITTED`. O proprietário confirmou o aceite humano geral 8/8 e o aceite visual do escurecimento, `PAUSADO` e instrução para continuar com `P`. Os estados pendentes abaixo são históricos.

Manifesto e resumo da execução `20261229T011659Z-249d375f`: `PASSED`, 167/167, `cached=122`, `ran=45`, `reused=0`, `leftovers=0`, `reproducible=true`, `selective=false`, perfil `economic`; 2147,3 s, CPU 1435,66 s, mínimo livre 1686 MiB, pico job 394,9 MiB e supervisor 33,3 MiB. O proprietário relata pausa `LOW_MEMORY_PRE_STEP` após 122 etapas (2002 MiB < 2048 MiB após 60 s) e retomada das 45 restantes no mesmo run; o detalhe da pausa não foi localizado nos registros finais consultados.

O `git_head` do manifesto está `VERIFIED`, motivo vazio, e coincide com o HEAD Git `f432baafe90e8f583e59e582f0d24b5833f785c0`, commit-base, não identificação das alterações locais. O `source_tree_hash` registrado e recalculado pelo método da CI coincide: `535f322ea6d33f49f74f45977615b2fb8f5facddfc3ae684bd7e6557e1e38e59` (fontes abrangidas em `game` e `toolkit`).

O pico histórico de 486,8 MiB não comprova consumo efetivo acima do limite nominal nem regressão da indicação: o contador pode incluir pedidos recusados. Não houve comparação controlada; a contribuição da indicação permanece indeterminada. Preservam-se as medições e limitações de cobertura em janela real abaixo e o histórico dos sublotes anteriores.

## Indicação visual de pausa (`SRC-146`)

O proprietário confirmou os dois testes pendentes de pausa com `P`; os oito testes humanos relatados estão aceitos, sem inferir resultados individuais adicionais. `field.gd` mostra uma camada de escurecimento e texto somente enquanto `paused`, preservada ao minimizar e restaurar.

Teste em janela real sob supervisor econômico: 44 verificações, zero divergências, inclusive visibilidade em execução, pausa, minimização/restauração e dimensões 800×600, 1152×648 e 1920×1080; pausa e retomada por `P` e `Pause`. Pico job 486,8 MiB, supervisor 18,9 MiB, 21,7 s, CPU 10,02 s, mínimo livre 2228 MiB, zero leftovers. O pico reportado excede o limite nominal de 480 MiB do job (o contador pode incluir pedidos recusados); investigar margem antes de ampliar testes em janela. Os testes conferem estado e dimensões, não constituem avaliação visual humana de contraste e composição. CI integral permanece pendente.

Fonte `SRC-144`. Base `f432baafe90e8f583e59e582f0d24b5833f785c0`, tag `v0.1.88-lot059b`, HEAD e origin/main sincronizados, árvore inicial limpa.

Prova em janela real do Windows, Godot 4.7.2 Compatibility, sob supervisor econômico, bancos e relatórios temporários fora do repositório. Uma segunda janela nativa tomou o foco; o modo real `MINIMIZED` foi observado, seguido de restauração. Viagem de longa distância concluída, pausa e retomada voluntárias, mute e restauração de desenho/áudio verificados. 32 verificações, 0 divergências. Nenhuma simulação após encerramento do processo; `leftovers=0`.

| Condição | Ticks/s confirmados | Quadros desenhados | Latência típica de resposta |
| --- | ---: | ---: | ---: |
| Foco | 29,84 | 181 em 3,016 s | ~17 ms |
| Sem foco | 29,88 | 0 em 3,012 s | ~16,4 ms |
| Minimizado | 29,97 | 0 em 4,004 s | ~16,5 ms |
| Restaurado | 30,00 | 180 em 3 s | ~17 ms |

Correções de posição: 2 sem foco (até 0,0454 m), 1 minimizado (0,0046 m), nenhuma nas demais fases observadas. Pico job 451,6 MiB; supervisor 18,6 MiB; CPU acumulada 8,98 s em 19,6 s totais; mínimo livre 2679 MiB. Não se mediu consumo de CPU/RAM por fase isolada; redução de desenho comprovada por quadros. Cadência observada em máquina e carga atuais, sem promessa sob host lento ou suspensão do sistema operacional. O limite de 30 Hz e a ausência de recuperação em rajada preservam a política anterior de descarte de tempo sob indisponibilidade.

Desvios: primeira chamada bloqueada por configuração de executável, segunda por classificação de aplicativo empacotado ao usar alias Python. Os caminhos de ferramenta do manifesto aprovado permitiram execução contida. Primeira prova real mostrou 29,99 ticks/s minimizado e zero quadros, mas perdeu foco novamente após restauração e falhou duas verificações; confirmação por foco nativo e espera de estabilização resolveram a repetição. Nenhum limite do supervisor foi alterado.

## Validação da versão final

Após a prova inicial, `spatial` apresentou dez divergências de entrada headless (latência sem amostras e inversão de teclas); `long-travel` daquela versão foi interrompido pelo operador após erros decorrentes da entrada bloqueada, com zero processos remanescentes. `journey` falhou antes de iniciar por caminho relativo do cenário. Separaram-se modos de janela nativos e notificações headless, ignorando eventos de foco anteriores à inicialização, e repetiram-se as regressões com caminho absoluto de cenário.

| Suíte | Verificações | Divergências | Tempo | Pico job / CPU acumulada |
| --- | ---: | ---: | ---: | --- |
| `spatial` | 446 | 0 | 69,9 s | 81,9 MiB / 29,36 s |
| `long-travel` (sem seed de migração histórica) | 265 | 0 | 99,1 s | 163,3 MiB / 52,48 s |
| `journey` | 157 | 0 | 77,1 s | 183,6 MiB / 38,41 s |
| `background-window` final, janela real | 32 | 0 | 19,7 s | 470,3 MiB / 8,73 s |

Todas as quatro execuções finais usaram o supervisor sem leftovers. Repetição real final: foco 88 ticks/3 s (29,33/s), sem foco 92/3,012 s (30,54/s), minimizado 122/4,015 s (30,39/s), restaurado 90/3 s (30/s). Contagens são de ticks confirmados por janela de medição e variam nas fronteiras de pedidos em trânsito; taxa lógica permanece 30 Hz. Quadros desenhados: 180, 0, 0, 180. Latência típica ~16–17 ms, com uma resposta minimizada de 83,124 ms; correções como na prova anterior. Supervisor 19,0 MiB; mínimo livre 2421 MiB. Margem do job de somente 9,7 MiB ante o limite de 480 MiB é ressalva para janela real. Valores de CPU/RAM agregados, não por fase. A suíte real comprovou viagem, entrada bloqueada, pausa e mute padrão/restauração; áudio explicitamente habilitado e combate/coleta/autosave durante minimização não foram exercitados individualmente na janela real (regressões de jornada e viagem em headless).

Estado `IMPLEMENTED_LOCAL / TARGETED_TESTS_PASSED / FULL_CI_PENDING / HUMAN_ACCEPTANCE_PENDING / NOT_COMMITTED`. A prova real foi executada isoladamente; plano da CI conserva 167 etapas, com regressão de foco sintético atualizada na suíte `spatial`. CI integral e aceite humano pendentes.

## Ajuste de acessibilidade do atalho (`SRC-145`)

Aceite humano parcial comunicado pelo proprietário: seis de oito testes aprovados, dois relativos à pausa pendentes devido à ausência da tecla `Pause`. Adicionado `P` à mesma rotina, com proteção de campos de texto e ajuda atualizada. Prova em janela real sob supervisor com `Pause` e `P`: 34 verificações, zero divergências, job 461,9 MiB, supervisor 18,9 MiB, 20,7 s, CPU 9,62 s, mínimo livre 2391 MiB, zero leftovers. Os testes humanos de pausa continuam pendentes até o reteste do proprietário.

Regressão `spatial` após o ajuste: 446 verificações, zero divergências, job 82,2 MiB e zero leftovers. Validação documental: 1168 checks; JSON, unicidade de fontes e `git diff --check` aprovados.
