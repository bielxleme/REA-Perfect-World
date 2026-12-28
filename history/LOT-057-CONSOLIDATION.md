# Encerramento documental — LOTE057: mapa regional interativo

**Base:** `582274b73d6fdbfa1c7328b4fb104b253b7c7893`.
**Fontes:** `SRC-127`–`SRC-130`.
**Estado:** `LOCAL_CONSOLIDATED / HUMAN_ACCEPTANCE_RECORDED / REPRODUCIBLE_CI_PASSED / VERIFIED_WITH_CAVEATS / NOT_COMMITTED`.

## Auditoria de escopo

O mapa regional é uma janela cliente que compartilha `MapCanvas` e a textura do minimapa, sem segunda geração. Zoom, arraste, centralização, filtros e lista são de apresentação. O clique chega ao mesmo `order_at`/`move-to` do mundo e do minimapa; só o Core aceita, recusa e limita. O diff funcional do lote está restrito ao cliente Godot, ao plano da CI e à documentação; Core, host, contratos, saves, cenários, fixtures e supervisor foram preservados.

`godot-region-map` declara `godot-region-map.json` e `region-map-gui.db`, sem `seed_sources`; seu banco é consumido pela validação independente. A revisão confirma a transição de `157` para `158` etapas e as verificações dirigidas/medições registradas na decisão, sem reexecutá-las neste encerramento. A publicação documental das consolidações ATD-01–19 foi conferida em `SRC-127`.

## Evidência e aceite

CI economic reproduzível `20261228T020059Z-1e789964`: `PASSED 158/158`, `cached=0`, `ran=158`, `reused=0`, `leftovers=0`, `elapsed_s=1922.3`, `cpu_s=1243.19`, `min_free_mib=5645`, `max_job_mib=400.2`, `max_sup_mib=33.6`, `git_head=582274b73d6f`.

O proprietário confirmou os demais itens do roteiro como funcionais. A tecla `X` foi inicialmente confundida com fechamento, mas a função de cancelamento foi confirmada correta. Não há resultados individuais inferidos.

## Ressalvas e futuro

- `WerFault.exe` em uma execução com janela permanece inconclusivo; a repetição passou.
- Pico de `488–489 MiB` em janela excede o limite de job de `480 MiB`; a CI executa sem janela.
- A nota de distância em linha reta pode ficar parcialmente fora da área inicial em `800×600`; pixelização e refinamento visual continuam futuros.
- O gerador de `MANIFEST.json` requer revisão; não foi executado nem alterado.
- Limite experimental de `30 m` e orçamento de `4.000` células são herdados do LOTE055; não são regressão do LOTE057.
- D57-01–D57-08 permanecem `PROPOSED`.
- LOTE058 é somente candidato `APPROVED_CONCEPTUALLY / NOT_AUTHORIZED_TO_IMPLEMENT`, para navegação longa, compatibilidade histórica, migração explícita e distinção entre inacessibilidade e orçamento esgotado.

## Publicação posterior (`SRC-130`)

O LOTE057 foi publicado em `4d1b3641bd40e3d523cd96154871ec33c46dcb48`, tag anotada `v0.1.85-lot057`. O estado local acima, a CI `20261228T020059Z-1e789964` `PASSED 158/158` e o aceite humano geral são históricos e permanecem atribuídos a `SRC-129`; nenhuma ressalva ou interpretação D57 é promovida por este anexo.
