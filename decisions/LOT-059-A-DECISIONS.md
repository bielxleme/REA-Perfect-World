# LOTE059-A — execução em segundo plano

**Encerramento (`SRC-147`):** aceite humano geral 8/8 e visual da indicação confirmados; CI reproduzível 167/167 aprovada com ressalvas. `LOCAL_CONSOLIDATED / HUMAN_ACCEPTANCE_RECORDED / REPRODUCIBLE_CI_PASSED / VERIFIED_WITH_CAVEATS / NOT_COMMITTED`. Menções posteriores neste registro a aceite ou CI pendentes refletem estados históricos. [Evidências](../history/LOT-059-A-VALIDATION.md).

**Complemento (`SRC-146`):** o proprietário confirmou os dois testes de pausa com `P`, completando o aceite humano dos oito testes comunicados. Autorizou indicação visual vinculada ao estado real: escurecimento suave, `PAUSADO` centralizado e `Pressione P para continuar`; visível após minimizar/restaurar em pausa, oculta durante execução e após retomada. Sem menu completo ou alterações de Core, host, contratos, saves ou supervisor.

Fonte `SRC-144`, autorização expressa do proprietário sobre `f432baafe90e8f583e59e582f0d24b5833f785c0`, tag `v0.1.88-lot059b`. HEAD e origin/main coincidentes, árvore limpa. Publicação do LOTE059-B confirmada; evidências SRC-143 e ressalva histórica do LOTE058-B preservadas.

## GOV-005 e escopo

Reutilizar os callbacks do Godot, Prediction, Bridge, recursos nativos de janela, áudio e renderização, suíte Godot e supervisor existentes. A política do catálogo prioriza essa infraestrutura. A solução evita dependência, instalação e processo adicional; viabilidade em minimização exige POC real sob supervisor. A alternativa de temporização no host exige autorização distinta, caso o cliente seja insuficiente.

Proprietário aprova continuidade em segundo plano, redução gráfica, áudio configurável desativado por padrão, bloqueio de entrada sem foco e liberação de teclas, pausa voluntária offline e ausência de simulação com jogo fechado. Cadência de 30 Hz, autoridade do Core e limites de previsão e IPC preservados.

## Implementação local e aceite

`field.gd` separa pausa voluntária (`Pause`) e estado de segundo plano; mantém `_physics_process`, `tick`, `_pump` e polling do Bridge. A perda de foco libera entrada e descarta intenções não enviadas, preservando ordens autoritativas de viagem; o limite de previsão e a regra de descartar tempo de engasgos continuam. O modo minimizado e o foco nativo são conferidos em janela real; os testes headless usam notificações sintéticas. Renderização é suspensa em segundo plano e restaurada no foco; `controls.json` permite `background.audio=true` (padrão `false`), preservando o estado anterior do mute. `terrain.gd`, `region.gd` e `travel_layer.gd` bloqueiam entradas e solicitações de viagem do usuário enquanto desfocado ou em pausa.

O host, Core, contratos, saves e supervisor permanecem sem alteração. A entrega exige revisão dos resultados de janela real e regressões. [Evidências](../history/LOT-059-A-VALIDATION.md).

Resultado final local: 32/32 verificações em janela real e 446/446 `spatial`, 265/265 `long-travel`, 157/157 `journey` sem divergências, `leftovers=0`. A implementação está `IMPLEMENTED_LOCAL / TARGETED_TESTS_PASSED / FULL_CI_PENDING / HUMAN_ACCEPTANCE_PENDING / NOT_COMMITTED`. Margem de memória em janela real de 9,7 MiB abaixo do teto do job, com ressalvas de medição e testes descritas no histórico.

Roteiro humano: iniciar região padrão com banco de teste; comandar viagem longa, minimizar e restaurar após alguns segundos; conferir chegada, posição confirmada, relógios e efeitos. Durante combate, alternar foco e conferir continuidade e ausência de comandos involuntários. Conferir tecla mantida antes da perda de foco, pausa/retomada por `Pause`, configuração de áudio, F5/F9 e autosave em ponto seguro, e encerramento normal sem simulação residual. Teste humano permanece pendente.

**Ajuste posterior (`SRC-145`):** proprietário aprovou seis dos oito testes de aceite humano, sem identificar resultados individuais. Os dois testes de pausa continuam pendentes: teclado sem tecla `Pause`. Autorizado acrescentar `P` como alternativa à mesma rotina de pausa/retomada; `Pause` permanece. A pesquisa de `KEY_P` e mapeamentos do cliente não encontrou uso anterior. Campos de texto conservam a entrada. Roteiro: com o jogo em foco, pressionar `P`, aguardar e confirmar que o mundo parou; pressionar `P` novamente e confirmar retomada. Em teclado que possua `Pause`, repetir com esse atalho.
