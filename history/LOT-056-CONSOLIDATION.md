# Encerramento documental — LOTE056: fundação cartográfica e minimapa funcional

**Base publicada:** `d6770a41edf224b5a5deea3045c37db581cf35dd` / `v0.1.83-lot055b`.
**Fontes:** `SRC-120` (autorização e escopo) e `SRC-121` (evidências finais e aceite).
**Estado:** `LOCAL_CONSOLIDATED / HUMAN_ACCEPTANCE_RECORDED / REPRODUCIBLE_CI_PASSED / VERIFIED_WITH_CAVEATS / NOT_COMMITTED`.

## Auditoria de escopo

As alterações funcionais estabilizadas pertencem ao cliente Godot e à infraestrutura da etapa `godot-minimap`: projeção de coordenadas, raster do terreno, janela/entrada do minimapa, suíte de autoplay, integração visual da região e registro da etapa na CI. A revisão não encontrou alteração do Game Core, host, contratos, saves, cenários, fixtures nem supervisor pelo LOTE056. A publicação do LOTE055-B permanece registrada na base `d6770a4`/`v0.1.83-lot055b`.

O minimapa é representação, não autoridade: altitude, paredes e trilhas decorativas não afirmam navegabilidade. Cliques chamam o mesmo `move-to` do terreno; o Core conserva aceite, recusa e limites. A suíte cobre conversões, zoom, rumo Norte/Câmera, prioridades de entrada, arraste, `Esc`, janelas e regressões dos cenários anteriores. A etapa `godot-minimap` eleva o plano de `156` para `157` etapas.

## Evidências e aceite

O proprietário registrou CI economic reproduzível `20261227T175355Z-c8987d4e`: `PASSED 157/157`, `cached=0`, `ran=157`, `reused=0`, `leftovers=0`, `elapsed_s=1799.6`, `cpu_s=1212.07`, `min_free_mib=4341`, `max_job_mib=398.9`, `max_sup_mib=33.7`, `git_head=d6770a41edf2`.

Há aceite funcional geral, incluindo a confirmação posterior à explicação e ao teste da diferença entre Norte e Câmera. Não há atribuição de aprovação individual a cada passo do roteiro. O proprietário considera o minimapa funcionalmente satisfatório; melhorias estéticas permanecem futuras.

## Ressalvas e pendências preservadas

- O pico com janela de `489 MiB` excede o limite de job de `480 MiB`; a CI executa a suíte sem janela.
- A meta de redesenho de `0,5 ms` não é garantia absoluta: houve máximo anterior de `1,13 ms`.
- A orientação Câmera segue o ângulo solicitado ao personagem, não o desvio físico da câmera diante de obstáculos.
- Persistem as limitações de precisão de clique, nomes omitidos quando se sobrepõem, ausência de rota/itens/criaturas, comportamento de `Esc`, ajuda de `N` e as demais limitações da decisão.
- D56-01–D56-07 continuam `PROPOSED`; nenhuma foi promovida por este encerramento. A solicitação menciona cinco interpretações, mas o registro local lista sete; a fonte não identifica exclusões, portanto todas permanecem com a mesma classificação.
- Estilo cartográfico, minimapa circular/quadrado, bússola, marcadores e filtros, limites regionais, preferências locais e trilhas mais naturais são `PROPOSED / NOT_AUTHORIZED_TO_IMPLEMENT`, sem promessa de navegabilidade.

Não foram criados novos contratos, saves, integrações externas, commits, tags ou publicação por este encerramento.

## Publicação posterior (`SRC-122`)

O proprietário informou a publicação posterior em `aa693507c0f60554ebba73bfe210e4a2ffc19820`, tag `v0.1.84-lot056`. Esta seção anexa a evidência sem reescrever o estado histórico do encerramento nem reclassificar D56-01–D56-07.
