# Entrega local — LOTE058-A: navegação autoritativa de longa distância

**Base:** `d78d04c247c18acda26550a0ad717f6bd6c2c133`.
**Fontes:** `SRC-129`, `SRC-131`, `SRC-132`, `SRC-133` e `SRC-134`.
**Estado:** `LOCAL_CONSOLIDATED / REPRODUCIBLE_CI_PASSED / VERIFIED_WITH_CAVEATS / NOT_COMMITTED`.

**Publicação posterior (`SRC-134`):** publicado em `2ec6db15efece7be73809efb8ef0304bb77b74b2`, tag anotada `v0.1.86-lot058a`. CI `20261228T135232Z-b298de19` `PASSED 166/166`, `leftovers=0`, 1086 verificações documentais e ressalvas preservadas são históricos; o anexo não promove o LOTE058-B.

O que foi decidido, implementado e interpretado está no [registro do lote](../decisions/LOT-058-DECISIONS.md). Aqui, só a evidência.

## Testes (28/12/2026, perfil Econômico do supervisor salvo indicação)

| Verificação | Resultado |
| --- | --- |
| compilação `Release` da solução | 0 avisos, 0 erros |
| `Rea.Core.Tests` / `Rea.Persistence.Tests` / `Rea.SimLab.Tests` | `749/749`, `183/183`, `53/53` |
| `test_long_travel.py` (processos reais) | todas as verificações |
| regressões ponta a ponta dos lotes anteriores (18 scripts) | todas passaram |
| validação independente, fixtures e saídas do `LOTE058-A` | `657/657` |
| validação independente, saídas das regressões no conjunto que a CI entrega | `1944/1944` |
| `test_validate_contracts.py` / `test_ci_resume.py` / `test_ci_selective.py` | 45, 11 e 27 testes |
| Godot `merchant`, `travel`, `minimap`, `region-map` (cliente `0.16.0`, sem janela) | 223, 368, 308 e 564 verificações, 0 divergências |
| `node tools/documentation/validate-docs.mjs` | passou (1081 verificações) |

Não executados: CI integral reproduzível, `test_contained.py` (o supervisor não mudou), as demais suítes do Godot (o cliente não mudou) e aceite humano (não há interface nova).

## Suficiência do orçamento de 8.000 células no Vale

Sonda temporária, fora do repositório, sobre `region-travel-scenario.json` no `0.17.0`:

- grade de 112 × 112; o maior conjunto alcançável a partir do centro de uma célula é de 7.740 células;
- 2.411.936 combinações de posição real (100 pontos por célula, com e sem saída de beira): o maior conjunto aberto por um primeiro passo é de **7.840** células, nenhuma acima de 8.000;
- 17 origens (acampamento, cantos, bordas e vizinhança de criaturas e NPCs), com os corpos no lugar: nenhum `SEARCH_EXHAUSTED` e nenhum `NO_ROUTE` para célula que a grade alcança.

A folga é de 160 células (2%). Ela vale para o Vale como está: uma mudança de relevo que junte áreas hoje separadas pode estourar o orçamento. `LongTravelTests` falha se o alcance a partir do centro de alguma célula passar de 8.000.

## Desempenho (ClientHost real, no supervisor: CPU a 25%, job de 480 MiB)

| Medida | Alvo do plano | Resultado |
| --- | --- | --- |
| `move-to` aceito, processo quente | p95 < 33 ms | mediana 1,0 ms, p95 2,7 ms, máximo 13,7 ms (n=292) |
| recusa `NO_ROUTE`, processo quente | — | mediana 14,5 ms, p95 21,9 ms, máximo 36,7 ms (n=106) |
| primeira recusa de um processo | ≤ 1,2 s | 614 ms |
| busca esgotada (96 × 96 m, destino cercado) | ≤ 1,2 s | a frio 177 ms; quente p95 45 ms |
| rajada: 32 `move-to` em 8 ticks (4 ao Core) | — | mediana 45 ms, p95 65 ms, máximo 602 ms (a primeira) |
| salvar / carregar, segmento quase cheio e andando (26.400 ticks) | < 2 s | **3,4–3,7 s / 2,7–2,8 s: não atingido** |
| salvar / carregar, 9.996 rotas aceitas em 9.996 ticks | < 2 s | 2,2 s / 1,8 s |
| pico de memória do job | ≤ 480 MiB | 83 MiB nas medições; 190 MiB nos testes; 183 MiB no Godot |

O alvo de salvar e carregar não foi atingido, mas o custo não é do lote: a mesma carga no `0.16.0` levou 3,67 s para salvar e 2,52 s para carregar, e um segmento do mesmo tamanho sem ninguém andando, 0,22 s. O tempo é o da reprodução dos ticks de caminhada, que a gravação faz duas vezes. Fica dentro do limite de 20 s do cliente. Reduzir isso é trabalho próprio (`PENDING`).

## Limitações e pendências

- Valores de alcance, orçamento e proteção `EXPERIMENTAL`; só o Vale e pátios sintéticos foram medidos.
- Regiões maiores pedem outra busca (hierárquica ou em pedaços), fora deste lote.
- O orçamento de 8.000 não é alcançável como `SEARCH_EXHAUSTED` no Vale: o caso é testado com orçamento reduzido e num mapa sintético maior.
- As migrações anteriores não recontam o retorno de um personagem caído (achado; só a nova reconta).
- `derive_contracts_0_17.py` foi rodado uma vez para gerar os quatro schemas; os schemas gerados é que valem.
- `LOTE058-B` (cliente) não iniciado e não autorizado.

## Auditoria e encerramento documental (`SRC-132`)

O diff confirma que o Core conserva a autoridade de rota, aceitação, recusa, suspensão e fim da viagem. O host somente impõe o limite determinístico de um pedido de rota por personagem/tick e quatro por `advance`; `cancel` não entra nessa contenção. `NO_ROUTE` prova ausência de rota dentro da busca concluída, `SEARCH_EXHAUSTED` registra busca limitada com células ainda abertas e `ROUTE_BUDGET` é recusa de proteção do host. Contratos `0.17.0` e save `0.16.0` foram adicionados sem remover os contratos anteriores. A migração explícita de saves `0.14.0`/`0.15.0` exige destino vazio, conserva o original, gera backup `pre-long-travel` e suspende a viagem migrada. O diff não contém mudanças funcionais no cliente Godot, supervisor, combate, coleta ou criaturas.

CI economic reproduzível `20261228T135232Z-b298de19`: `PASSED 166/166`; `reproducible=true`, `selective=false`, `cached=0`, `ran=166`, `reused=0`, `leftovers=0`, `elapsed_s=2319.3`, `cpu_s=1689.07`, `max_job_mib=394.4`, `max_sup_mib=31.8`, `min_free_mib=6592`. A tentativa anterior falhou por configuração do ambiente SDK antes de qualquer etapa concluída. O proprietário corrigiu as variáveis e reinicializou exclusivamente o estado da CI.

Ressalvas vigentes: a meta de salvar/carregar abaixo de 2 s não foi atingida; otimização futura de persistência é `PENDING / NOT_AUTHORIZED_TO_IMPLEMENT`. O orçamento `EXPERIMENTAL` de 8.000 células alcançou 7.840 no Vale, margem aproximada de 2%; reavaliar quando a região mudar. O defeito histórico de migrações de personagens caídos permanece nas migrações anteriores. Busca esgotada foi testada em condições sintéticas, e as 2.411.936 combinações medidas não constituem prova universal. Aceite humano da interface é `PENDING` para o LOTE058-B, não autorizado.

## Aprovação de D58-01–D58-04 (`SRC-133`)

D58-01, D58-02 e D58-03 foram aprovadas. D58-04 foi aprovada condicionada à preservação da derrota e das regras de renascimento. A conferência confirma que `ToLongTravel` preserva o combatente caído e converte o prazo absoluto de retorno em seu tempo restante ao reiniciar a sessão no tick 0. O teste `A_fallen_hero_keeps_only_the_time_left_to_return` verifica estado caído antes da migração, igualdade do prazo restante no destino e retorno à vida somente após esse prazo. Assim, D58-04 está `APPROVED`; a deficiência histórica das migrações anteriores continua ressalva, não é corrigida nem promovida por esta aprovação.

# Entrega local — LOTE058-B: cliente Godot na navegação `0.17.0`

**Publicação posterior (`SRC-138`):** `f6d1ceb1cd629e8a380617aa596d1cd31588a1c3` / `v0.1.87-lot058b`; CI `20261228T174810Z-9572936d` `PASSED 167/167`, `leftovers=0`, 1115 checks documentais, aceite geral e D58-05–07 aprovadas preservados como histórico. Hash das fontes abrangidas coincidente; associação histórica do HEAD `UNVERIFIED`, valor de CI `ref: refs/he`. Ressalvas inalteradas.

## Encerramento documental — evidência do proprietário

CI `20261228T174810Z-9572936d`: `PASSED 167/167`, `reproducible=true`, `selective=false`, `profile=economic`, `cached=0`, `ran=167`, `reused=0`, `elapsed_s=2642.0`, `cpu_s=2048.43`, `leftovers=0`, `min_free_mib=3119`, `max_job_mib=393.2`, `max_sup_mib=32.2`. Aceite humano geral: “Deu tudo certo”; sem resultados individuais inferidos.

O `git_head` da CI é literalmente `ref: refs/he`; o Git consultado externamente indica `e9617ecbd9fc56622fcf4ae4710516c3e3d70bc9`. A associação histórica entre a execução e esse commit permanece `UNVERIFIED`. O manifesto e o resumo originais foram recuperados e confirmam a execução e seus fingerprints. `read_git_head` retorna os primeiros 12 caracteres de HEAD quando a referência não existe como arquivo solto; a referência atual está em `packed-refs`, explicando o valor truncado sem comprovar a configuração histórica.

**Complemento de evidência:** `source_tree_hash=adfbbbd826d03d95d577693363278ef5f8d59e41fd1c087f1c5fb59d2b48f4dd`; `deps_fingerprint=eff61817cbd57d329c0d78bb3935a233e6fdfd535d07028a289efdd934535081`; `env_fingerprint=10c7c8fb8d8dd746c90a99acde73fe910777da7c60ff5faa1c2c13a28e04c4d1`. SHA-256: dotnet `64a0b49be5cce1c90c1d980fc195eb851be503fc6c66a314df5ccfd06308b0cd`, Godot `ab1824f85bfd8e0e4128182c000c4003a3e042245b2967848d089b2a04b22424`, Python `7c2fc2b303a4ee3cc14cc17b47bc6e8bca98c78792edd123b846a560da44b203` (informados pelo proprietário). O cálculo atual por `compute_source_tree_hash` coincide com o manifesto: abrange arquivos e tamanhos de `game` e `toolkit`, incluindo alterações locais e excluindo diretórios ignorados pela CI. Isto confirma correspondência do conteúdo abrangido no momento da conferência, não equivalência a hash de commit nem identidade histórica do HEAD. A cópia reproduzível existe; sua associação ao commit não foi comprovada.

Estado: `LOCAL_CONSOLIDATED / HUMAN_ACCEPTANCE_RECORDED / REPRODUCIBLE_CI_PASSED / VERIFIED_WITH_CAVEATS / NOT_COMMITTED`, com CI e aceite relatados pelo proprietário. D58-05–07 permanecem `PROPOSED`. A execução em segundo plano configurável com redução de custo de renderização e a correção do registro `git_head` na CI são melhorias distintas `PENDING / NOT_AUTHORIZED_TO_IMPLEMENT`; a causa técnica do comportamento em segundo plano não foi investigada. Ressalvas anteriores permanecem, inclusive duração de persistência, margem de busca, previsão, prioridade de F7 e respostas sintéticas.

**Aprovação posterior (`SRC-137`):** D58-05–07 são `APPROVED`; a classificação `PROPOSED` acima é histórica. O proprietário aceitou a associação histórica do HEAD como `UNVERIFIED`, sem nova CI. As evidências recuperadas e todas as ressalvas e melhorias não autorizadas permanecem preservadas.

**Base:** `e9617ecbd9fc56622fcf4ae4710516c3e3d70bc9`. **Fonte:** `SRC-135`. **Estado:** `IMPLEMENTED_LOCAL / TARGETED_TESTS_PASSED / FULL_CI_PENDING / HUMAN_ACCEPTANCE_PENDING / NOT_COMMITTED`. Decisões no [registro do lote](../decisions/LOT-058-DECISIONS.md).

## O que mudou

| Arquivo | Papel |
| --- | --- |
| `game/tools/make_region.py`, `game/client/region-long-travel-scenario.json` | cenário `0.17.0` gerado; difere do `0.16.0` e do da mercadora só em `version` e `travel` |
| `game/client/region.gd` | versão `0.17.0`, cenário padrão, slots, ordem do F7 e aviso da origem |
| `game/client/travel_layer.gd` | recusas e o fim `exhausted` (antes causaria erro de script: faltava o contador) |
| `game/client/long_travel_autoplay.gd` | suíte `long-travel` |
| `game/tools/ci_resume.py`, `test_ci_resume.py`, `test_ci_selective.py` | etapa `godot-long-travel` sobre cópia do banco da `godot-travel`; de `166` para `167` etapas |
| `game/tools/test_long_travel.py` | confere que o cenário do cliente é o testado |

Core, host, contratos, schemas, fixtures, testes .NET e supervisor sem mudança.

## Testes (28/12/2026, sob o supervisor, perfil Econômico)

| Verificação | Resultado |
| --- | --- |
| compilação `Release` da solução | 0 avisos, 0 erros |
| Godot `long-travel` (`0.17.0`, sem janela) | 292 verificações, 0 divergências |
| Godot `merchant`, `travel`, `minimap`, `region-map` (regressão) | 223, 368, 308 e 564 verificações, 0 divergências |
| `test_long_travel.py` | todas as verificações |
| `make_region.py --check` | arquivos idênticos aos versionados |
| `test_ci_resume.py` / `test_ci_selective.py` | 11 e 27 testes |
| validação independente dos bancos e saídas de `long-travel` e `travel` | `895/895` |
| banco de origem da `godot-travel` | SHA-256 igual antes e depois da suíte longa |

Não executados: CI integral reproduzível, testes .NET (nenhum código .NET mudou), as demais suítes do Godot, execução com janela (nenhuma imagem conferida) e aceite humano.

## Medições

Alcance do clique no chão, a partir de `(24, 38)`, janela 1152×648, amostra a cada 12 px, fora do HUD e das janelas (metros em linha reta):

| Zoom | câmera a 0° | 90° | 180° | −90° |
| --- | --- | --- | --- | --- |
| 9 (padrão) | 16,9 | 17,7 | 17,0 | 17,8 |
| 16 (máximo) | 29,4 | 28,0 à vista; 25,3 aceito | 24,9 à vista; 23,4 aceito | 27,6 |

O limite é visual: o Core não recusou nenhum desses pontos por distância (alcance de 80 m, diagonal do Vale de 79 m). Os pontos à vista não aceitos voltaram `NO_ROUTE`.

| Medida | Resultado |
| --- | --- |
| destino pelo mapa regional / pelo minimapa | 36,0 m / 35,9 m, ambos alcançados |
| 36 m com o relógio do motor | 7,0 s, 106 respostas, 3 correções da previsão, a maior de 0,56 m (na suíte `travel`, trechos curtos no `0.16.0`: 6 correções, a maior de 0,29 m) |
| F5 / F9 num percurso longo, sessão curta (1.338 ticks) | 299 ms / 300 e 283 ms |
| pico de memória do job | 167 MiB na suíte longa; 182 MiB no máximo entre as cinco (limite 480) |
| duração das suítes | `merchant` 31 s, `travel` 109 s, `long-travel` 104 s, `minimap` 65 s, `region-map` 89 s |

## Ressalvas

- A meta de salvar/carregar abaixo de 2 s continua **não atingida**: os 3,4–3,7 s / 2,7–2,8 s do LOTE058-A são de um segmento quase cheio e não foram medidos de novo; os tempos acima são de sessão curta. Otimização `PENDING / NOT_AUTHORIZED_TO_IMPLEMENT`.
- A folga do orçamento de busca no Vale segue em cerca de 2%; o terreno não mudou.
- `ENTITY_DEFEATED` e o fim `exhausted` foram conferidos no cliente com resposta montada na suíte, não provocados no jogo.
- O F7 prefere o save manual `travel` mesmo que o `travel-autosave` seja mais novo.
- Quem já jogava o `0.16.0` abre o padrão sem save: precisa do F7 (ou de `--scenario` do `0.16.0`).
- Aceite humano da interface `PENDING`.
