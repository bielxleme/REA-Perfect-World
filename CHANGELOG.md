# Changelog

## Sequência dos próximos lotes e ensaio da CI seletiva (`SRC-218`)

- **Sequência:** P-0 (avaliação reduzida), LOTE063 e P-1 a P-5 aprovados quanto à ordem, condicionados a gates e dependências; nenhum lote autorizado.
- **PA-VIS-01–06:** esclarecimentos `APPROVED_CONCEPTUALLY / NOT_AUTHORIZED_TO_IMPLEMENT`; **GOV-006:** avaliação de UI/UX pelo ChatGPT gestor ou outra IA especializada, com decisão artística final do proprietário.
- **CI seletiva:** ensaio isolado `20270102T040518Z-7cae34a2`, `PASSED` 178/178 (14 executadas, 164 reaproveitadas); invalidações planejadas sobre cópia temporária. Critérios de aceite e referência padrão inalterados. [Detalhes](governance/roadmap/NEXT-LOTS-AND-SELECTIVE-CI-PROPOSAL.md#7-aprovação-da-sequência-e-ensaio-da-ci-seletiva-src-218).

## Encerramento do LOTE062-B e diretrizes visuais (`SRC-217`)

- **Publicação:** LOTE062-B em `5ab60fc`, `v0.1.94-lot062b`; referência padrão da CI promovida para `20270101T214351Z-b3c25fcf` (180/180) após 13 verificações, com as anteriores preservadas. Nenhuma CI seletiva real. Os "publicação aguarda autorização" abaixo são históricos. [Registro](history/LOT-062-B-VALIDATION.md#publicação-e-referência-da-ci-src-217-02012027).
- **VIS-01–08:** `APPROVED_CONCEPTUALLY / NOT_AUTHORIZED_TO_IMPLEMENT` — três reafirmações, três complementos e duas diretrizes novas; exclusão de conteúdo religioso, demoníaco, ocultista e espírita detalhada. [Diretrizes](decisions/VISUAL-QUALITY-DIRECTIONS.md) · [matriz](history/VISUAL-QUALITY-TRACEABILITY.md).
- **Referências:** REF-VID-47–52 e Grand Chase (conceitual), sem importar conteúdo. **GOV-006:** complemento sobre avaliação especializada de UI/UX.
- **Proposta (`PROPOSED`):** próximos lotes e uso da CI seletiva; gates e critérios inalterados. [Proposta](governance/roadmap/NEXT-LOTS-AND-SELECTIVE-CI-PROPOSAL.md). Somente documentação.

## LOTE062-B — CI integral aprovada e encerramento (`SRC-215`)

- CI integral `20270101T214351Z-b3c25fcf`: 180/180, sem pulos, retomada ou reaproveitamento; CA13 concluído. Antes dela, uma tentativa interrompida por fator externo e uma reprovada por defeito do teste.
- Reauditoria independente das correções até `SRC-213` registrada (`SRC-216`): favorável, sem bloqueante residual; não houve outra depois de `SRC-214`.
- Referência padrão da CI não promovida; publicação aguarda autorização. [Registro](history/LOT-062-B-VALIDATION.md#aprovação-da-ci-integral-e-encerramento-src-215-01012027).

## LOTE062-B — Falha em `godot-obs` na CI (`SRC-214`)

- A suíte de observabilidade comparava caminhos com separadores diferentes (a CI passa `\`, o registro devolve `/`) e reprovava três conferências com o destino certo. Corrigida a comparação; o produto não mudou. CI integral segue `PENDING`.

## LOTE062-B — Fechamento técnico (`SRC-213`)

- **N5:** o encerramento conta em `errors` só os erros distintos gravados; repetições ficam nas linhas de erro e recusas, nas perdas.
- **Teste de foco:** sem janela continua simulado; com janela usa uma janela do sistema e minimiza a do jogo, e o relatório informa o modo usado.

## LOTE062-B — Correção final (`SRC-212`)

- **A2:** o resumo mostra falha de gravação do registro mesmo com o encerramento gravado, sem tratá-la como queda do jogo.
- **A3:** o encerramento declara só as marcas gravadas; o limite de marcas aparece na cobertura "marcas".
- **N1:** `obs-godot-check` declara como insumo as fontes que lê; o plano segue com 180 etapas.

## LOTE062-B — Correções da auditoria independente (`SRC-210`)

- **B01:** erros descartados pela fila cheia ou pelo catálogo cheio passam a ser contados e informados (`loss`, motivos `queue_full` e `catalog_full`).
- **B02:** a pasta do registro é resolvida (links, junções, unidade substituta, nome curto) e recusada se estiver no repositório; a rotação só remove arquivos reconhecidos pelo conteúdo.
- **B03:** os registros que `obs-godot-check` lê vêm num pacote declarado como saída de `godot-obs`, selado pelo checkpoint.
- **Resumo:** pedidos integralmente recusados separados dos comandos recusados dentro de pedidos aceitos.

## LOTE062-B — Observabilidade essencial (`SRC-205` a `SRC-207`)

- **Implementação local:** registro JSON Lines `rea.obs/1` no cliente (`user://obs/`, fora dos saves, sem rede), marcação por `F10`, rotação com teto, verificador e resumo (`game/tools/obs_report.py`), suíte `observability` e duas etapas de CI (178 → 180). Core, contratos, host, persistência e supervisor sem mudança.
- **Estado:** validado sem janela e em janela real (suíte, contraprovas, regressões, intervalos e desempenho); aceite humano e CI integral `PENDING`; nada publicado.
- **GOV-006:** aviso temporário do `F10` fora do histórico, com os estados do registro, e explicação na ajuda; o resumo não trata a saída normal como conexão perdida.
- **Correções na verificação:** o resumo usa os 30 s aprovados; o contexto não repete o que já está no arquivo; direções fundidas deixam de ser contadas em dobro. [Decisões](decisions/LOT-062-B-DECISIONS.md) · [evidências](history/LOT-062-B-VALIDATION.md).

## Encerramento do LOTE062, referências audiovisuais e ecossistemas (`SRC-202` a `SRC-204`)

- **Aprovação (`SRC-204`):** PA-ECO-01–04 e PA-RV-01–03 `APPROVED_CONCEPTUALLY`; 18 vídeos identificados como REF-VID-29–46 (amostragem visual feita pelo ChatGPT, sem validação técnica). Os `PROPOSED` e o `GAP-041` `PENDING` abaixo são históricos.
- **Publicação:** LOTE062 em `6b30152`, `v0.1.93-lot062`; referência padrão da CI promovida para `20261231T151942Z-3c32099f` (178/178), com o LOTE061 preservado. CI seletiva com a nova referência não executada. Os "publicação `PENDING`" abaixo são históricos. [Registro](history/LOT-062-VALIDATION.md#publicação-e-referência-da-ci-conferidas-por-leitura-31122026-src-202).
- **RV-01–12:** `APPROVED_CONCEPTUALLY / NOT_AUTHORIZED_TO_IMPLEMENT`; PA-RV-01–03 `PROPOSED`. [Direções](decisions/AUDIOVISUAL-REFERENCE-DIRECTIONS.md) · [matriz](history/AUDIOVISUAL-REFERENCE-TRACEABILITY.md).
- **ECO-01–10 (`SRC-203`):** `APPROVED_CONCEPTUALLY / NOT_AUTHORIZED_TO_IMPLEMENT`, com `EXPERIMENTAL` preservados e PA-ECO-01–04 `PROPOSED`; LOTE063 não autorizado. [Direções](decisions/ECOSYSTEMS-DIRECTIONS.md) · [matriz](history/ECOSYSTEMS-TRACEABILITY.md).
- **Lacunas:** `GAP-040` (ecossistemas) resolvida por `SRC-203`; vídeos não identificados (`GAP-041`) seguem `PENDING`. Somente documentação.

## LOTE062 — HUD responsivo (`SRC-182` a `SRC-201`)

- **Pré-publicação (`SRC-201`):** auditoria sem divergências no código validado e nas evidências; entrada do lote em `decisions/README.md`; tag proposta `v0.1.93-lot062`. Publicação `PENDING`.

- **CI integral (`SRC-200`):** `20261231T151942Z-3c32099f`, 178/178, sem reaproveitamento, falhas ou interrupções; pico do job 395,9 de 480 MiB; árvore, save real e CIs anteriores sem alteração. Publicação `PENDING`.

- **Aceite combinado (`SRC-199`):** evidências humanas e automatizadas consolidadas; `VALIDATED` com ressalvas, sem declarar testes manuais não comprovados; UX-17–20 só propostas. Somente documentação; CI integral `PENDING`.

- **F4 do save danificado (`SRC-198`):** diz que o `F8` tenta a gravação manual, não o autosave; recuperação e contratos sem mudança. `hud` sem janela 1943/0. TEC62-01 (recuperação de autosaves) `PENDING`, sem autorização.

- **Save danificado (`SRC-197`):** a frase passa a oferecer o `F8` como tentativa, e o F4 diz o que a recuperação exige e o que se pode perder; regras sem mudança. `hud` sem janela 1935/0. P62-16–18 `APPROVED`; UX-12–16 só conceituais; aceite A1–A7 `PENDING`.

- **Janela real das últimas correções (`SRC-196`):** `hud` 1940, `region-map` 568 e `ui-foundation` 220 verificações sem divergência; validador independente 713/713 e testes Python da CI aprovados. Os cinco ajustes aparecem como descritos; UX-12 a UX-16 `PROPOSED`. Nenhum código alterado; aceite humano e P62-16–18 `PENDING`.

- **Últimas correções de UI/UX (`SRC-195`):** leitura do histórico preservada, dica de interação fora dele, alertas sem slot nem código com opções e riscos no F4, histórico vazio só com o cabeçalho e número do atalho separado do nome. P62-11, 12, 13 (revisada) e 15 `APPROVED`; FUT62-01–04 só conceituais. `hud` com 1933 verificações e as 25 outras suítes da região sem divergência, sem janela; janela real e aceite `PENDING`.

- **Janela real da revisão visual (`SRC-194`):** `hud`, `region-map` e `ui-foundation` sem divergência, capturas preservadas e sem mudança de código; defeitos e sugestões registrados como UX-01–11 (`PROPOSED`). Nova regra GOV-006: imagens e vídeos passam por avaliação crítica de Game UI/UX.

- **Revisão visual implementada (`SRC-193`):** estado compacto, alertas à parte, histórico por categoria e recolhível, escala 1,0 / 1,25, textos do mundo limitados, habilidades com mais contraste e F4 igual ao HUD. Testada sem janela; janela real e aceite `PENDING`.

- **Maquete final (`SRC-192`):** valores corretos, histórico recolhível e alerta em linguagem de jogador; aprovação visual `PENDING`.
- **Maquete do HUD (`SRC-191`):** interface atual e maquete capturadas, com variações de escala; aprovação visual `PENDING`, nada implementado.
- **Aprovações conceituais (`SRC-190`):** revisão visual V62-01–06 (só a maquete autorizada) e observabilidade OBS-01–05, guardada em `decisions/OBSERVABILITY-DIRECTIONS.md`; nada implementado.
- **Aceite humano parcial (`SRC-189`):** funcionalidades com avaliação favorável; organização visual não aprovada. Revisão do planejamento pedida; nada implementado.
- **Confirmação em janela real (`SRC-188`):** suíte `hud` atual aprovada (983 verificações); contraprova com a barra antiga detectou o nome do mundo atravessando botões, conjuração e efeitos. Aceite humano `PENDING`.
- **Correções antes do aceite (`SRC-187`):** cada alerta crítico sai só pela própria operação ou por uma sessão nova confirmada (um salvar não apaga resultado incerto de outra ação, a resposta tardia só o do seu pedido, o `F2` só depois de confirmado); barra de habilidades opaca. Avaliação visual de P62-08 a P62-10 `APPROVED`. 26 suítes sem janela aprovadas; janela real e aceite humano `PENDING`.
- **Segunda rodada em janela real (`SRC-186`):** P62-08 a P62-10 `APPROVED` conceitualmente; `hud`, `region-map`, `ui-foundation` e a sonda de janela passaram sem interrupção, sem mudança de código; pico da `hud` de 936,5 e 897,4 MiB de 1024. Avaliação visual e aceite humano `PENDING`.
- **Correção das falhas da janela real (`SRC-185`):** diário abaixo do painel do alvo; alertas fora da rolagem, inteiros ou contados, com lista completa por botão e F4 (P62-08); botões compactos de 108 px sem partir palavras (P62-09); recusa do inventário inteira e fixa (P62-10, `ui_window.gd` ganha `pin()`); nomes no lugar de "hero" e "tonic". P62-01 a P62-06 `APPROVED`, P62-03 como provisória; P62-07 `REJECTED`; P62-08 a P62-10 `PROPOSED`. Testes sem janela aprovados; janela real `PENDING`.
- **Testes em janela real (`SRC-184`):** suítes `hud`, `region-map` e `ui-foundation` passaram; cinco falhas visuais registradas; pico da `hud` de 844 a 962 MiB de 1024, causa não estabelecida.
- **Implementação local (`SRC-183`):** regra de layout no cliente (`hud_layout.gd`): painel das barras e avisos, modo compacto abaixo de 1280×720, janela mínima de 800×576 internos, F1 (controles) e F3 (painel técnico), recusas e resultados incertos sempre visíveis, janelas sem cobrir barras nem habilidades e painéis com fundo consumindo o clique. Suíte `hud` e etapa `godot-hud` (177 → 178). Sem mudança de Core, contratos, saves, cenários ou supervisor. Aceite humano, CI integral e publicação `PENDING`. [Decisões](decisions/LOT-062-DECISIONS.md) · [evidências](history/LOT-062-VALIDATION.md) · [roteiro](history/LOT-062-ACCEPTANCE.md).

## Resoluções de EXL, EVD e CIV (`SRC-181`)

- PA-EVD-01, PA-EVD-02, PA-EXL-01, PA-EXL-02, PA-CIV-01 e PA-CIV-02 aprovadas conceitualmente; os `PENDING` desses pontos abaixo são históricos. Reedição de recompensas passadas segue `PENDING`. A reprodutibilidade do `source_tree_hash` fica como pendência técnica futura, sem mudança de algoritmo ou de arquivos. Somente documentação. [Expansões e eventos](decisions/EXPANSIONS-AND-DYNAMIC-EVENTS-DIRECTIONS.md) · [civilizações](decisions/REGIONAL-IDENTITY-AND-CIVILIZATIONS-DIRECTIONS.md).

## Identidade regional, culturas e civilizações (`SRC-180`)

- CIV-01–10 consolidadas como `APPROVED_CONCEPTUALLY / NOT_AUTHORIZED_TO_IMPLEMENT`: um tema novo, duas reafirmações e sete complementos, sem repetir EXL ou EVD nem alterar decisão anterior. Quatro capacidades autônomas são `EXPERIMENTAL`. PA-CIV-01 e PA-CIV-02 ficam `PENDING`, e as quatro pendências de `SRC-179` seguem abertas. Somente documentação. [Direções](decisions/REGIONAL-IDENTITY-AND-CIVILIZATIONS-DIRECTIONS.md) · [matriz](history/REGIONAL-IDENTITY-AND-CIVILIZATIONS-TRACEABILITY.md).

## Expansões, longevidade e eventos dinâmicos (`SRC-179`)

- EXL-01–10 e EVD-01–10 consolidadas como `APPROVED_CONCEPTUALLY / NOT_AUTHORIZED_TO_IMPLEMENT` (avaliação automática de rumores também `EXPERIMENTAL`): quatro reafirmações e dezesseis complementos, sem alterar decisão anterior. Um possível conflito com a restrição de divulgação dos bots (PA-EVD-01) e uma tensão sobre tempo real (PA-EVD-02) ficam `PENDING`. Somente documentação. [Direções](decisions/EXPANSIONS-AND-DYNAMIC-EVENTS-DIRECTIONS.md) · [matriz](history/EXPANSIONS-AND-DYNAMIC-EVENTS-TRACEABILITY.md).

## Direções conceituais do REA Studio (`SRC-160`)

- STU-01–15 consolidadas como `APPROVED_CONCEPTUALLY / NOT_AUTHORIZED_TO_IMPLEMENT` (STU-06 também `EXPERIMENTAL`): oito reafirmações e sete complementos, com matriz de rastreabilidade, cinco pontos de atenção e treze lacunas. Somente documentação; LOTE060-B, gates e ordem de lotes inalterados. [Direções](decisions/REA-STUDIO-DIRECTIONS.md) · [matriz](history/REA-STUDIO-TRACEABILITY.md).
- `SRC-161`: leituras PA-STU-01–04 aprovadas (DEC-029 e autoridade do Core preservadas); os seis vídeos de 29/12 entram como REF-VID-23–28, sem associação a REF-VID-17–22, e STU-15 passa a complemento (sete reafirmações, oito complementos). Conteúdo comunitário e mods pendentes.

## LOTE061 — clique, seleção e identidade dos personagens (`SRC-170`)

- **Publicação (`SRC-179`):** `fcd0103`, tag `v0.1.92-lot061`, conferida na `main` local e remota. Os "publicação `PENDING`" abaixo são históricos. [Publicação](history/LOT-061-VALIDATION.md#publicação-do-lote061-conferida-por-leitura-30122026-src-179).
- **Preservação da CI aprovada (`SRC-178`):** execução e registros copiados para armazenamento privado, com integridade confirmada por manifesto SHA-256. [Registro](history/LOT-061-VALIDATION.md).
- **CI reproduzível e consolidação (`SRC-176`, `SRC-177`):** `20261230T115309Z-9ef9a587` `PASSED`, 177/177, sem reutilização; árvore e fingerprints conferidos e nenhuma falha inesperada do supervisor. Execuções anteriores preservadas antes do `reset -KeepBaseline`. Publicação `PENDING`. Substitui o "CI integral `PENDING`" abaixo. [Evidências](history/LOT-061-VALIDATION.md).
- **Teste intermitente do supervisor (`SRC-174`, `SRC-175`):** a CI do lote falhou em `contained-tests` (17/177) por corrida na simulação do teste de erro 5 em membro do job; corrigido só `access_refused` em `test_contained.py`, sem mudar asserções nem o supervisor. Erros 5 reais seguem sem causa. CI integral `PENDING`. [Evidências](history/LOT-061-VALIDATION.md).
- **P61 e testes complementares (`SRC-173`):** P61-01 a P61-08 `APPROVED`; testes dirigidos de P61-02, P61-04 e P61-07 (suíte `npc` com 771 verificações), sem defeito funcional e sem mudar código funcional. Registro da sessão de aceite completado. Substitui o "seguem `PROPOSED`" abaixo.
- **Encerramento pré-CI (`SRC-172`):** aceite humano geral da aproximação automática aprovado, com D61-02 revisada e D61-05 a D61-08; P61-01 a P61-08 seguem `PROPOSED`. CI integral (177 etapas esperadas) e publicação `PENDING`. Substitui o "aceite pendente" abaixo.
- **Revisão de D61-02 (`SRC-171`):** clicar num personagem distante no cenário leva até o alcance e abre a conversa na chegada, com cancelamento, troca de alvo, pausa e perda de foco tratados no cliente; Core, host, contratos, saves e mapas inalterados. Aceite geral da implementação anterior registrado; aceite da aproximação pendente. Substitui o "longe, só avisa" abaixo, no cenário.
- Clicar em um personagem ao alcance abre a conversa; o personagem ou a criatura sob o cursor ganha um destaque, o mesmo alvo que o clique pega. Itens no chão continuam na frente e nada passa através da interface. O Artesão Caio ganha avental, cores próprias e símbolo de martelo nos mapas. CI passa a ter `godot-npc` (177 etapas). Core, host, contratos, saves, cenários e supervisor inalterados. Suíte `npc` e regressões do cliente aprovadas sem janela; CI integral e aceite humano pendentes. [Decisão](decisions/LOT-061-DECISIONS.md) · [evidências](history/LOT-061-VALIDATION.md) · [roteiro de aceite](history/LOT-061-ACCEPTANCE.md).

## LOTE060-B — oficina no cliente (`SRC-152`)

- **Publicação (`SRC-170`):** `1a1dcc1`, tag `v0.1.91-lot060b`, conferida na `main` local e remota. Os "não publicado" abaixo são históricos.
- **Encerramento (`SRC-169`):** `LOCAL_CONSOLIDATED / HUMAN_ACCEPTANCE_RECORDED / REPRODUCIBLE_CI_PASSED / VERIFIED_WITH_CAVEATS / NOT_COMMITTED`; CI economic reproduzível `20261229T224241Z-e4e9e37c` `PASSED 176/176`, `leftovers=0`, conferida contra a árvore local; 55 recusas esperadas, 3 falhas simuladas e nenhuma contenção inesperada. Perfil interativo `EXPERIMENTAL`; ressalvas de memória, cobertura e estabilidade preservadas. Os estados pendentes abaixo são históricos. [Conferência](history/LOT-060-B-VALIDATION.md).
- O Artesão Caio passa a ter oficina no cliente Godot: receita, produto e materiais guardados, reservados e disponíveis; um pedido por vez, confirmado só pelo Core; resposta incerta sem reenvio. Cenário padrão `0.18.0`, slot `crafting`, F7 converte o save `long-travel`. CI passa a ter `godot-crafting` (176 etapas). Core, host, contratos, saves e supervisor inalterados. Testes dirigidos aprovados; CI integral e aceite humano pendentes. [Decisão](decisions/LOT-060-B-DECISIONS.md) · [evidências](history/LOT-060-B-VALIDATION.md).
- Publicação do LOTE060-A conferida (`ece22f0`, `v0.1.90-lot060a`).
- Repetição em janela real (`SRC-153`): oficina legível nos cinco tamanhos; 4 divergências atribuídas à própria suíte; memória com janela no limite de 480 MiB, também na base. [Evidências](history/LOT-060-B-VALIDATION.md).
- Teste de perda de foco corrigido (`SRC-154`): simulado só sem janela, foco real com janela; 515/0 e 525/0. Produção inalterada. [Evidências](history/LOT-060-B-VALIDATION.md).
- Aceite humano parcial (`SRC-155`): visual e fabricação confirmados; travamentos e encerramentos intermitentes; **estabilidade geral não aprovada**. Diagnóstico de causa raiz solicitado, sem mudança de produção. [Evidências](history/LOT-060-B-VALIDATION.md).
- Diagnóstico (`SRC-156`): o limite de 480 MiB nega alocações do cliente com janela nas seis execuções comparativas (base e atual), derrubando o Godot ou o Core em parte delas; pico acima de 480 é pedido negado, não consumo. Preservação de logs no bloqueio `PROPOSED`. Nenhuma correção aplicada. [Evidências](history/LOT-060-B-VALIDATION.md).
- Supervisor (`SRC-157`): `contained.py` passa a preservar, fora do repositório, saídas, motivo, códigos de saída e processos quando há bloqueio, erro, queda ou alocação negada; limites e contenção inalterados. 10 testes novos (58/58). `test_ci_selective` teve uma falha sem causa identificada na única rodada sob o supervisor. Perfil interativo apenas `PROPOSED`.
- Repetição (`SRC-158`): a falha do seletivo não se reproduziu (10 suítes e 378 repetições) e segue sem causa; evidências privadas íntegras; perfil interativo de 768 MiB `APPROVED` no conceito, implementação não autorizada.
- Perfil interativo `EXPERIMENTAL` (`SRC-162`): `game/tools/play.py` joga e aceita no cliente com 768 MiB, 3600 s e início com 2304 MiB livres; o Econômico não muda e a CI não referencia o perfil. Testes dirigidos e cliente real sem janela aprovados; execuções em janela pendentes. [Comandos](game/README.md) · [evidências](history/LOT-060-B-VALIDATION.md).
- `SRC-163`: seis execuções em janela no perfil interativo, sem queda e com saves íntegros, mas com alocação negada em todas ao redimensionar e maximizar; meta de 80% não atingida, orçamento mantido em 768 MiB. [Evidências](history/LOT-060-B-VALIDATION.md).
- `SRC-164`: medição com 1024 MiB sem negativa; o redimensionamento pede 815 a 828 MiB, com retorno parcial. Padrão mantido em 768 MiB; investigação do renderizador proposta. [Evidências](history/LOT-060-B-VALIDATION.md).
- `SRC-165`: em 5 ciclos de redimensionamento a memória volta sozinha em cerca de 3 s a um patamar, sem crescimento; o pico também ocorre em cena vazia. Corrige a leitura de retorno de `SRC-164`. Sem mudança de código, padrão, supervisor ou CI. [Evidências](history/LOT-060-B-VALIDATION.md).
- `SRC-166`: investigação direcionada de memória encerrada, com a meta de 80% não atingida; roteiro de aceite humano da oficina com o perfil de 1024 MiB, padrão mantido em 768 MiB; otimizações gráficas G60-01–G60-06 `PROPOSED`. [Roteiro](history/LOT-060-B-ACCEPTANCE.md) · [decisões](decisions/LOT-060-B-DECISIONS.md).
- `SRC-167`: **aceite humano geral aprovado** com o perfil de 1024 MiB; o padrão experimental do perfil interativo passa a 1024 MiB (3600 s, início com 2560 MiB livres), com o Econômico e a CI inalterados. Meta de 80% segue não atingida; passos do roteiro sem resultado individual; D60-07–D60-12 seguem `PROPOSED`. [Evidências](history/LOT-060-B-VALIDATION.md).
- `SRC-168`: **D60-07–D60-12 `APPROVED`** para o lote; aceite humano geral e estabilidade do perfil de 1024 MiB confirmados em `VERIFIED_WITH_CAVEATS`, com a lacuna de duração e a meta de 80% como ressalvas. Uso dos saves reais fora do roteiro registrado, sem tocá-los. CI reproduzível pendente, 176 etapas conferidas no planejador. [Decisão e pendências](decisions/LOT-060-B-DECISIONS.md) · [evidências](history/LOT-060-B-VALIDATION.md).
- `SRC-159`: o teste seletivo mostra o motivo da recusa de reaproveitamento ao falhar; novos registros do supervisor trocam o e-mail do Git por `%GIT_EMAIL%`. 4 testes novos; reaproveitamento, limites e critérios da CI inalterados.

## Encerramento técnico LOTE060-A (`SRC-151`)

- Aceite técnico do núcleo, CI reproduzível `20261229T115312Z-49536916` 175/175 e correspondência do hash das fontes abrangidas; aceite humano da oficina reservado ao LOTE060-B. Ressalvas e histórico preservados. [Evidências](history/LOT-060-A-VALIDATION.md).

## Desempenho da anti-arbitragem (`SRC-150`)

- Corrigido: frações exatas reduzidas no Core e custo guardado por item no validador; cadeias compartilhadas de 64 receitas passam a ser conferidas em menos de 0,4 s. Regras, contratos e saves inalterados. [Evidências](history/LOT-060-A-VALIDATION.md).

## Aprovação D60-01–D60-06 (`SRC-149`)

- Proprietário aprovou as seis escolhas com as ressalvas apresentadas e autorizou teste de migração com personagem caído e medição de desempenho. Estados `PROPOSED` anteriores preservados. [Decisão](decisions/LOT-060-A-DECISIONS.md).
- Verificações: migração com personagem caído aprovada (persistência 188/188); custo exponencial encontrado na conferência anti-arbitragem, no Core e no validador, não corrigido. [Evidências](history/LOT-060-A-VALIDATION.md).

## LOTE060-A (`SRC-148`)

- Fabricação manual no Core, contratos `0.18.0` e save `0.17.0`, migração com backup, replay independente e ponta a ponta, sem interface. Testes dirigidos aprovados; CI integral pendente (175 etapas). LOTE059-A publicado em `3e7dc46` / `v0.1.89-lot059a`. [Decisão](decisions/LOT-060-A-DECISIONS.md) · [evidências](history/LOT-060-A-VALIDATION.md).

## Encerramento LOTE059-A (`SRC-147`)

- Aceite humano geral 8/8 e visual, CI reproduzível `20261229T011659Z-249d375f` 167/167 após retomada e confirmação do hash das fontes abrangidas. Pico anterior de 486,8 MiB inconclusivo quanto a consumo efetivo e impacto da indicação. [Evidências](history/LOT-059-A-VALIDATION.md).

## Indicação visual de pausa (`SRC-146`)

- Proprietário confirmou os dois testes de pausa com P; indicação visual de pausa acrescentada. Teste de janela passou 44 verificações, com pico job 486,8 MiB acima do limite nominal de 480 MiB. [Evidências](history/LOT-059-A-VALIDATION.md).

## Ajuste LOTE059-A (`SRC-145`)

- Aceite humano parcial de seis entre oito, sem resultados individuais inferidos. `P` acrescentado como alternativa a `Pause`; dois testes humanos de pausa e CI integral pendentes. [Registro](decisions/LOT-059-A-DECISIONS.md).

## LOTE059-A (`SRC-144`)

- Continuidade em segundo plano, redução de desenho, áudio configurável, bloqueio de entradas e pausa voluntária offline no cliente. Prova real sob supervisor. LOTE059-B publicado em `f432baa` / `v0.1.88-lot059b`. [Decisão](decisions/LOT-059-A-DECISIONS.md) · [evidências](history/LOT-059-A-VALIDATION.md).

## Encerramento LOTE059-B (`SRC-143`)

- CI reproduzível `20261228T221952Z-0cdcc8f6` `PASSED 167/167`, `leftovers=0`, aceite técnico e HEAD do manifesto igual ao Git local. Hash das fontes abrangidas coincide; associação histórica de HEAD do LOTE058-B permanece `UNVERIFIED`. [Evidência](history/LOT-059-B-VALIDATION.md).

## LOTE059-B (`SRC-142`)

- Resolução nativa do Git com hash completo, falhas `UNVERIFIED` com motivo e apresentação compacta, compatível com manifestos antigos. SRC-141 publicado em `3291c79`. [Decisão](decisions/LOT-059-B-DECISIONS.md).

## Complementos de sistemas (`SRC-141`)

- CCX-01–07 `APPROVED_CONCEPTUALLY / NOT_AUTHORIZED_TO_IMPLEMENT`, complementando armazéns, recursos, macros, guildas, combate ambiental, expedições e legado. SRC-139/140 publicados em `48308cd`. [Decisões](decisions/COMPLEMENTARY-SYSTEMS-DIRECTIONS.md) · [rastreabilidade](history/COMPLEMENTARY-SYSTEMS-TRACEABILITY.md).

## Resolução de ameaça e ordem LOTE059 (`SRC-140`)

- GD45/ACB-08 complementadas por comportamento instintivo, reativo, inteligente e adaptativo, com troca de alvo inválido; aprovação conceitual sem implementação.
- Ordem 059-B → 059-A aprovada, numeração preservada; planos `PROPOSED / NOT_AUTHORIZED_TO_IMPLEMENT`. A pendência abaixo é histórica. [Decisão](decisions/ADVANCED-COMBAT-DIRECTIONS.md).

## Combate avançado (`SRC-139`)

- Duas direções novas, sete complementos e uma reafirmação, `APPROVED_CONCEPTUALLY / NOT_AUTHORIZED_TO_IMPLEMENT`; prioridade de ameaça versus GD45 `PENDING`.
- SRC-138 publicado em `4eee626`; tag funcional `v0.1.87-lot058b` permanece em `f6d1ceb`. [Decisões](decisions/ADVANCED-COMBAT-DIRECTIONS.md) · [rastreabilidade](history/ADVANCED-COMBAT-TRACEABILITY.md).

## Moradia, identidade e guildas (`SRC-138`)

- HOU-01–10, IDN-01–03 e GLD-01–10 `APPROVED_CONCEPTUALLY / NOT_AUTHORIZED_TO_IMPLEMENT`; personalização física anterior reafirmada sem duplicação. Custos, limites, fórmulas, multiplayer e viabilidade `PENDING`.
- Publicação LOTE058-B `f6d1ceb` / `v0.1.87-lot058b`, CI `167/167`, aceite e ressalva histórica de HEAD `UNVERIFIED` preservados. [Decisões](decisions/HOUSING-PROPERTIES-DIRECTIONS.md).

## Aprovação documental final LOTE058-B (`SRC-137`)

- D58-05–07 `APPROVED`; proprietário aceita a associação histórica do HEAD `UNVERIFIED` sem nova CI. Evidências e ressalvas preservadas. [Decisão](decisions/LOT-058-DECISIONS.md).

## Encerramento LOTE058-B (`SRC-136`)

- Manifesto e resumo recuperados confirmam CI `20261228T174810Z-9572936d` `PASSED 167/167`, `leftovers=0`; proprietário confirmou aceite geral “Deu tudo certo”. A CI registrou `git_head=ref: refs/he`; associação histórica ao HEAD externo `e9617ec` permanece `UNVERIFIED`. O fingerprint atual das fontes coincide com o registrado. Estado anterior abaixo é histórico. [Encerramento](history/LOT-058-CONSOLIDATION.md).

## LOTE058-B — cliente Godot na navegação `0.17.0` (`SRC-135`, sobre `e9617ec`, 28/12/2026)

- `IMPLEMENTED_LOCAL / TARGETED_TESTS_PASSED / FULL_CI_PENDING / HUMAN_ACCEPTANCE_PENDING / NOT_COMMITTED`;
- o cenário padrão de `region.tscn` passa a `0.17.0` (80 m, 8.000 células); o `0.16.0` continua por `--scenario`;
- slots `long-travel` e `long-travel-autosave`; F7 procura `travel`, `travel-autosave`, `merchant`, `merchant-autosave` e diz de qual converteu; F9 não migra;
- mensagens para `SEARCH_EXHAUSTED`, `ROUTE_BUDGET`, `ENTITY_DEFEATED` e fim `exhausted`, sem reenvio e com a ordem anterior preservada;
- suíte `long-travel` (292 verificações) e regressões `223/368/308/564`, sem divergências; CI de `166` para `167` etapas, ainda não executada por inteiro;
- ressalvas: meta de salvar/carregar abaixo de 2 s não atingida e não medida de novo; clique no chão limitado pela câmera (cerca de 17 m no zoom padrão, até 29 m no máximo); sem aceite humano. [Decisões](decisions/LOT-058-DECISIONS.md) · [evidência](history/LOT-058-CONSOLIDATION.md).

## Direções de masmorras, mundo vivo e companheiros (`SRC-134`, 28/12/2026)

- DCH-01–10, WLI-01–10 e CMP-01–10: `APPROVED_CONCEPTUALLY / NOT_AUTHORIZED_TO_IMPLEMENT`; WLI-P01 (Biblioteca do Viajante) permanece `PROPOSED`;
- complementam registros existentes sem autorizar lote, implementação, assets, fórmulas, contratos, saves, dependências ou alteração de gates;
- publicação do LOTE058-A anexada: `2ec6db15` / `v0.1.86-lot058a`; CI `166/166`, `leftovers=0`, 1086 checks e ressalvas históricas preservadas. [DCH](decisions/DUNGEONS-CHIEFS-CHALLENGES-DIRECTIONS.md) · [WLI](decisions/LIVING-WORLD-IMMERSION-DIRECTIONS.md) · [CMP](decisions/COMPANIONS-PETS-MOUNTS-DIRECTIONS.md).

## LOTE058-A — navegação autoritativa de longa distância (`SRC-131`/`SRC-132`, sobre `d78d04c`, 28/12/2026)

- `LOCAL_CONSOLIDATED / REPRODUCIBLE_CI_PASSED / VERIFIED_WITH_CAVEATS / NOT_COMMITTED`; CI economic reproduzível `20261228T135232Z-b298de19` `PASSED 166/166`, `leftovers=0`; tentativa anterior bloqueada pela configuração de SDK antes de qualquer etapa concluída, seguida da correção das variáveis e da reinicialização exclusiva do estado da CI pelo proprietário;
- cenário, resultado e cliente `0.17.0`: destinos até `80 m` e busca até `8.000` células (`EXPERIMENTAL`); os contratos anteriores ficam como estavam;
- busca que para no orçamento passa a ser `SEARCH_EXHAUSTED` (fim de viagem `exhausted`), distinta de `NO_ROUTE`; o host limita a um pedido de rota por personagem por tick e quatro por `advance` (`ROUTE_BUDGET`), sem reter cancelamentos;
- save `0.16.0` e migração explícita de `0.14.0` e `0.15.0`, inclusive o histórico do `LOTE055-A`, com backup `pre-long-travel`, original intacto e viagem suspensa;
- cliente Godot sem mudança (`0.16.0`); sem dependências externas; CI de `158` para `166` etapas;
- ressalvas: meta de salvar/carregar abaixo de 2 s não atingida; orçamento de 8.000 células chegou a 7.840 (cerca de 2%) no Vale; defeito histórico de migrações de personagens caídos, teste sintético de exaustão e amostra de 2,4 milhões de combinações não são generalizados. Otimização de persistência e `LOTE058-B` seguem `PENDING / NOT_AUTHORIZED_TO_IMPLEMENT`; aceite humano de interface é pendente. [Encerramento](history/LOT-058-CONSOLIDATION.md) · [decisões](decisions/LOT-058-DECISIONS.md).
- D58-01–D58-04 aprovadas posteriormente (`SRC-133`); para D58-04, código e teste confirmam estado caído preservado, prazo restante transportado e renascimento somente após esse prazo. Nenhum código foi alterado por esta aprovação.

## Direções de profissões, fabricação, recursos e armazenamento (`SRC-130`, 28/12/2026)

- PCR-01–PCR-11 `APPROVED_CONCEPTUALLY / NOT_AUTHORIZED_TO_IMPLEMENT`: fabricação, profissões, qualidade/distribuição de recursos, receitas, reciclagem, personalização, reparação, armazém e contratos profissionais;
- complementam decisões econômicas, GD, EVO, ATD e UI/UX, sem reclassificar lotes/gates, autorizar implementação ou fixar receitas, valores, fórmulas, probabilidades e recompensas;
- referências de oficina/painéis são somente candidatas; persistência, renovação offline, acesso remoto, multiplayer e balanceamento seguem `PENDING`. O `LOTE057` publicado em `4d1b364` / `v0.1.85-lot057` conserva evidência CI `158/158` e aceite em `SRC-129`. [Decisões](decisions/PROFESSIONS-CRAFTING-RESOURCES-DIRECTIONS.md) · [rastreabilidade](history/PROFESSIONS-CRAFTING-RESOURCES-TRACEABILITY.md).

## LOTE057 — mapa regional interativo (`SRC-128`/`SRC-129`, sobre `582274b`, 27–28/12/2026)

- `LOCAL_CONSOLIDATED / HUMAN_ACCEPTANCE_RECORDED / REPRODUCIBLE_CI_PASSED / VERIFIED_WITH_CAVEATS / NOT_COMMITTED`; CI economic reproduzível `20261228T020059Z-1e789964` `PASSED 158/158`, `leftovers=0`, e aceite humano geral sem resultados individuais inferidos;
- mapa regional no cliente Godot (tecla `M` ou botão no minimapa): zoom 1×/2×/4×, deslocamento, centralização, filtros próprios, legenda, lista de pontos com distância em linha reta e clique que pede o `move-to`; arrastar nunca pede;
- desenho extraído para `map_canvas.gd`, compartilhado com o minimapa, sobre a mesma imagem do terreno;
- Core, host, contratos, saves, cenários, fixtures e supervisor sem mudança; sem dependências externas;
- suíte Godot `region-map`; CI de `157` para `158` etapas; D57-01–D57-08 permanecem `PROPOSED`. Ressalvas: pico em janela, `WerFault.exe` inconclusivo, pixelização, distância em `800×600`, gerador de manifesto e limites herdados de `30 m`/`4.000` células. [Encerramento](history/LOT-057-CONSOLIDATION.md) · [registro](decisions/LOT-057-DECISIONS.md).

## LOTE058 candidato conceitual (`SRC-129`, 28/12/2026)

- `APPROVED_CONCEPTUALLY / NOT_AUTHORIZED_TO_IMPLEMENT`: navegação de longa distância, compatibilidade histórica, migração explícita e distinção entre destino inacessível e orçamento computacional esgotado; sem plano, implementação ou alteração da etapa seguinte. [Registro](decisions/LOT-058-CANDIDATE.md).

## Publicação das consolidações ATD-01–19 (`SRC-127`, 27/12/2026)

- ATD-01–09 em `5e43ec76dd4a` e ATD-10–19 em `582274b73d6f`, em `origin/main`, sem tag, somente documentação; estados inalterados (`APPROVED_CONCEPTUALLY / NOT_AUTHORIZED_TO_IMPLEMENT`).

## LOTE056 — fundação cartográfica e minimapa funcional (`SRC-120`/`SRC-121`, sobre `d6770a4`, 27/12/2026)

- `LOCAL_CONSOLIDATED / HUMAN_ACCEPTANCE_RECORDED / REPRODUCIBLE_CI_PASSED / VERIFIED_WITH_CAVEATS / NOT_COMMITTED`; CI economic reproduzível `20261227T175355Z-c8987d4e` `PASSED 157/157`, `leftovers=0`, e aceite humano geral sem resultados individuais inferidos;
- minimapa no cliente Godot: imagem gerada do terreno publicado pelo Core, trilhas decorativas, marcadores por forma, texto e cor, zoom, orientação norte ou câmera, legenda, destino e recusa; o clique usa o `move-to`; tecla `N`;
- Core, host, contratos, saves, cenários, fixtures e supervisor sem mudança; sem dependências externas;
- suíte Godot `minimap`; CI de `156` para `157` etapas; ressalvas preservadas para o pico em janela, a meta de redesenho não garantida, o desvio da câmera por obstáculos e refinamento estético futuro;
- correção por anexo: o `LOTE055-B` foi publicado em `d6770a4` (`v0.1.83-lot055b`); LOTE056 publicado depois em `aa693507` (`v0.1.84-lot056`), com D56-01–D56-07 ainda `PROPOSED`. [Encerramento](history/LOT-056-CONSOLIDATION.md) · [decisões](decisions/LOT-056-DECISIONS.md).

## Direções artísticas e tecnológicas recentes (`SRC-122`, 27/12/2026)

- ATD-01–ATD-07 `APPROVED_CONCEPTUALLY / NOT_AUTHORIZED_TO_IMPLEMENT`: VFX híbrido, perspectivas, gestão de efeitos, física ambiental decorativa, destruição seletiva, pipeline rastreável e qualidade artística;
- 16 vídeos registrados apenas como referências visuais de proveniência/licença pendente; sem assets reproduzidos, avaliação auditiva detalhada ou integração;
- Effekseer, plugin Godot e skill associada entram no catálogo como `POC_REQUIRED / HIGH_PRIORITY / NOT_VALIDATED / NOT_AUTHORIZED_TO_INTEGRATE`; `vfx-review` é capacidade associada, não dependência duplicada. [Decisões](decisions/ART-TECH-RECENT-DIRECTIONS.md) · [rastreabilidade](history/ART-TECH-RECENT-TRACEABILITY.md).

## Assistência de conjuração e macros conceituais (`SRC-124`, 27/12/2026)

- ATD-08/09 `APPROVED_CONCEPTUALLY / NOT_AUTHORIZED_TO_IMPLEMENT`: recomendação contextual determinística sem conjuração e macros visuais ativadas manualmente, canceláveis, com validação de cada ação pelo Core;
- compatíveis com GD15–16, GD41–43, GD50, GD78, NAV, assistente de builds e UI/UX; sem parâmetros definitivos, IA externa, automação autônoma, repetição contínua ou políticas PvP. [Decisões](decisions/ART-TECH-RECENT-DIRECTIONS.md).

## Habilidades, audiovisual e assistência inteligente (`SRC-125`/`SRC-126`, 27/12/2026)

- ATD-10–ATD-19 `APPROVED_CONCEPTUALLY / NOT_AUTHORIZED_TO_IMPLEMENT`: produção audiovisual integrada, identidade/evolução/cosméticos, ambiente, sinergias, enciclopédia, treino, relatórios e diário;
- seis vídeos adicionados somente como referências visuais, sem autoria, licença ou validação auditiva confirmadas; painéis Ruptura de Correntes, relatório pós-combate e diário de evolução permanecem protótipos candidatos;
- SFX Designer registrado como `POC_REQUIRED / HIGH_PRIORITY / NOT_VALIDATED / NOT_AUTHORIZED_TO_INTEGRATE`; alegações do fornecedor e correspondência com o comando visto são `UNVERIFIED`. [Decisões](decisions/ART-TECH-RECENT-DIRECTIONS.md) · [catálogo](governance/tools/TOOL-CATALOG.md).

## LOTE055-B/R1–R3 (`SRC-119`, 27/12/2026)

- `LOCAL_CONSOLIDATED / HUMAN_ACCEPTANCE_RECORDED / REPRODUCIBLE_CI_PASSED / VERIFIED_WITH_CAVEATS / NOT_COMMITTED`; CI reproduzível `156/156`, `leftovers=0`;
- reprodução histórica de save `0.15.0` limitada ao carregamento; ressalvas de navegação, contenção Godot, validação e supervisor preservadas. [Registro](history/LOT-055-B-CONSOLIDATION.md).

## LOTE055-B-R3 — saves do LOTE055-A publicado (`SRC-118`, sobre o `R2` local, 27/12/2026)

- `IMPLEMENTED_LOCAL / TARGETED_TESTS_PASSED / HISTORICAL_EQUIVALENCE_VERIFIED / FULL_CI_PENDING / HUMAN_ACCEPTANCE_PENDING / NOT_COMMITTED`; encerra a decisão de compatibilidade do `R2`: a opção 1 não vale mais;
- um save `0.15.0` que as regras de hoje não reproduzem é conferido uma vez, byte a byte, pelas regras do `LOTE055-A`; aceito, o estado abre um segmento e o jogo segue com as regras de hoje. Formato, contratos e migrações sem mudança;
- 524 saves gravados pelo `be95d5b` carregam com o estado que ele próprio carrega, 144 pela via histórica; validador independente concorda e os identifica com `HISTORICAL`;
- fixture histórica em `game/fixtures/saves/`; saves intermediários locais do `R1` não são cobertos. [Registro](decisions/LOT-055-DECISIONS.md).

## LOTE055-B-R2 — recuperação na borda para ataque e coleta (`SRC-116`, sobre o `R1` local, 27/12/2026)

- `IMPLEMENTED_LOCAL / TARGETED_TESTS_PASSED / FULL_CI_PENDING / HUMAN_ACCEPTANCE_PENDING / COMPATIBILITY_DECISION_PENDING / NOT_COMMITTED`;
- viagem, ataque e coleta usam a mesma recuperação (`Navigation.Recover`), só em cenários com viagem; teto da altura do salto `APPROVED` apenas para ela;
- save `0.15.0` com ataque que desistira na beira passa a ser recusado; viagem suspensa e saves anteriores carregam iguais. `SRC-117`: opção 1 (aceitar) aprovada com condição; o `ClientHost` publicado também pode produzir esse save, e a confirmação final está pendente; roteiro de aceite finalizado;
- `field.result.json` difere só pela quebra de linha final, desde o LOTE-045-A; não alterado. [Registro](decisions/LOT-055-DECISIONS.md).

## LOTE055-B-R1 — navegação depois da derrota (`SRC-115`, sobre `be95d5b` e o `LOTE055-B` local, 27/12/2026)

- `IMPLEMENTED_LOCAL / TARGETED_TESTS_PASSED / FULL_CI_PENDING / HUMAN_ACCEPTANCE_PENDING / NOT_COMMITTED`;
- a viagem parte também de quem só se encosta na beira de um objeto baixo, como no ponto de retorno; substitui o achado `PENDING` do `LOTE055-B`;
- validador independente atualizado; regressões no Core, no roteiro de ponta a ponta e na suíte Godot `travel`; contratos, saves e cenários sem mudança;
- falha de contenção do Godot com janela explicada (compilação de shaders sem cache), sem mudar limites;
- `PENDING`: ataque a partir da beira, falso positivo do supervisor por reuso de PID, orçamento de buscas por tick. [Registro](decisions/LOT-055-DECISIONS.md).

## LOTE055-B — navegação autoritativa no cliente Godot (`SRC-114`, sobre `be95d5b`, 27/12/2026)

- `IMPLEMENTED_LOCAL / TARGETED_TESTS_PASSED / FULL_CI_PENDING / HUMAN_ACCEPTANCE_PENDING / NOT_COMMITTED`; `LOTE055-A` publicado em `be95d5b` (`v0.1.82-lot055a`);
- clique no chão pede `move-to`; marcador só depois do aceite; recusa em X com texto; viagem suspensa com janela de retomada; previsão segue o ponto de rota do Core, sem busca de caminho no cliente;
- cliques seguidos limitados no cliente; o Core e o host continuam sem limite por tick (proposta registrada);
- cenário `0.16.0` padrão da região, slot `travel`, migração do save da mercadora por F7; etapa `godot-travel` (CI `155` → `156`);
- achado `PENDING`: depois de uma derrota o Core recusa a viagem até o herói descer do objeto junto ao ponto seguro. [Registro](decisions/LOT-055-DECISIONS.md) · [uso técnico](game/README.md).

## LOTE055-A — navegação inteligente: Core, contratos e persistência (`SRC-111`/`SRC-112`, sobre `9754b6e`, 26–27/12/2026)

- `LOCAL_CONSOLIDATED / REPRODUCIBLE_CI_PASSED / VERIFIED_WITH_CAVEATS / HUMAN_ACCEPTANCE_PENDING / NOT_COMMITTED`; CI `20261227T025302Z-10f41f7c` `155/155`, `leftovers=0`; NAV-01–NAV-12 preservadas;
- comandos `move-to` e `resume-travel`, viagem autoritativa até 30 m e 4.000 células (`EXPERIMENTAL`), recusas que preservam a ordem anterior, recálculo limitado e viagem suspensa ao carregar;
- contratos `rea.scenario`, `rea.result` e `rea.client` `0.16.0` e `rea.save` `0.15.0`; anteriores preservados; migração explícita com backup;
- validador independente, testes e fixtures; plano da CI de `144` para `155` etapas; sem interface no Godot (`LOTE055-B`);
- `LOTE055-B` (clique, minimapa/mapa e predição), efeitos incapacitantes, limites de rota e supervisor seguem `PENDING`; otimização futura da CI é `PENDING / NOT_AUTHORIZED_TO_IMPLEMENT`. [Registro](decisions/LOT-055-DECISIONS.md) · [uso técnico](game/README.md).

## ART/SND/ANI (`SRC-113`, 27/12/2026)

- 36 decisões `APPROVED_CONCEPTUALLY / NOT_AUTHORIZED_TO_IMPLEMENT`; produção procedural/nativa prioritária, sem integrar ferramentas externas ou reclassificar gates. [Registro](decisions/ART-SND-ANI-DECISIONS.md).

## Catálogo de ferramentas (`SRC-112`, correção rastreável da referência duplicada, 26/12/2026)

- catálogo legível/estruturado e política de avaliação; licenças, versões, requisitos e outputs não fornecidos permanecem `UNVERIFIED`; nenhuma ferramenta externa foi instalada ou integrada.

## LOTE054 — fundação compartilhada de UI/UX (`SRC-108`, sobre `90f6263`, 26/12/2026)

- `IMPLEMENTED_LOCAL / TARGETED_TESTS_PASSED / FULL_CI_PENDING / HUMAN_ACCEPTANCE_PENDING / NOT_COMMITTED`;
- tema, janelas arrastáveis e gerenciador de foco, ordem, limites e entrada no cliente Godot, aplicados à loja, ao inventário e à confirmação de reinício;
- nova suíte Godot `ui-foundation` e etapa `godot-ui-foundation` (plano com `144` etapas); Core, contratos, saves e cenários inalterados;
- UI/UX 07–10, assistente de builds e avaliação de ferramentas externas registrados sem implementação; clique no terreno a conferir. [Registro](decisions/LOT-054-DECISIONS.md) · [uso técnico](game/README.md).

## LOTE053 — comércio básico com NPCs mercadores (`SRC-105`/`SRC-106`, sobre `2847b86`, 26/12/2026)

- `LOCAL_CONSOLIDATED / HUMAN_ACCEPTANCE_RECORDED / REPRODUCIBLE_CI_PASSED / VERIFIED_WITH_CAVEATS / NOT_COMMITTED`; preços sintéticos `EXPERIMENTAL`;
- compra e venda atômicas por quantidade, bloqueio de equipados, vinculados e itens de missão, pedido repetido recusado e catálogo sem revenda com lucro;
- contratos `rea.scenario`, `rea.result` e `rea.client` `0.15.0` e `rea.save` `0.14.0`; os anteriores são preservados; migração explícita com backup e `merchant-autosave` próprio;
- CI reproduzível `20261226T051137Z-c62dc2f8` aprovada em `143/143` (`cached=0`, `ran=143`, `reused=0`, `1618.2s`); as cinco interpretações e a fundação compartilhada de UI/UX Godot permanecem `PROPOSED`. [Auditoria](history/LOT-053-CONSOLIDATION.md) · [regras](decisions/LOT-053-DECISIONS.md) · [uso técnico](game/README.md).
- consolidadas 20 decisões econômicas, 10 diretrizes de demonstração e 6 de UI/UX (`SRC-107`), sem código, lote, gate ou promoção de maturidade; metas/candidaturas identificadas como `PROPOSED`. [Registro](decisions/LOT-053-CONSOLIDATED-DECISIONS.md).

## Planejamento de evolução até versão oficial (`SRC-104`, 25/12/2026)

- consolidadas EVO-01–EVO-21 como `APPROVED / NOT_IMPLEMENTED`: planejamento de fases, conteúdo, preservação, qualidade, validação, território, plataformas, idiomas, distribuição e roadmap público;
- mantidos clássico remasterizado, progressão ilimitada, GD41–GD43 pendentes, gates e sequência de roadmap; nenhuma promoção automática, novo lote ou publicação foi autorizada;
- registrada a fonte como síntese não literal, com ambiguidades e dependências preservadas para decisão posterior.

## LOTE052 — encerramento documental (`SRC-103`, 25/12/2026)

- auditoria confirmou contratos `0.14.0`, save `0.13.0`, recusa codificada e atômica, limite de 16, migração com backup e `trainer-autosave` separado, preservando saves anteriores;
- evidências aprovadas: Core `602`, Persistência `151`, SimLab `53`, validação independente `605/605`, Godot Trainer `189`, Journey/Vitality/Quests sem divergências, evidências visuais e aceite humano geral sem inferir resultados individuais;
- CI `20261225T225557Z-a4c4b6bc` `PASSED 133/133`; bloqueio inicial por `remoting_desktop.exe` código `5` retomado com `cached=132`, `ran=1`, `reused=0`, mantido como recorrência `PENDING` do supervisor;
- sem código alterado por este encerramento, CI adicional, reset, commit, tag ou push; aguardando aprovação do proprietário.

## LOTE052 — aprendizado de habilidades com NPC instrutor (`SRC-102`, sobre `7e3a926`, 25/12/2026)

- `IMPLEMENTED_LOCAL / TARGETED_TESTS_PASSED / FULL_CI_PENDING / NOT_COMMITTED`; valores sintéticos `EXPERIMENTAL`; o desenho do contrato segue `PROPOSED`; encerramento documental pendente;
- contratos `rea.scenario`, `rea.result` e `rea.client` `0.14.0` e `rea.save` `0.13.0`; os anteriores são preservados; migração explícita com backup;
- plano da CI com `133` etapas (`trainer-end-to-end`, `godot-trainer`, duas `headless` e cinco recusas novas);
- cobre só a parte de instrutores da GD43; talentos, maestrias, ramificações e especializações não foram implementados. [Uso técnico](game/README.md).

## LOTE051 — encerramento documental da invalidação seletiva (`SRC-101`, 25/12/2026)

- validações finais aprovadas: reproduzível `20261225T194942Z-50b6aca4` `124/124` (`1.424,415 s`); sem alterações `20261225T201832Z-5f07c7ba` (`ran=14`, `reused=108`, `64,970 s`); sonda `20261225T211310Z-8a0e5ae4` (`ran=18`, `reused=104`, `119,991 s`); reversão `20261225T214425Z-011532a2` (`18`/`104`, `114,859 s`); estabilização `20261225T214704Z-35db4622` (`14`/`108`, `64,375 s`); `leftovers=0` em todas, sem processo residual, `validate_simlab.py` restaurado (SHA-256 `2B919BEE…221163F`);
- quatro etapas invalidadas pela sonda: `ci-resume-tests`, `ci-selective-tests`, `simlab-end-to-end`, `independent-simlab-validation`; economia real de tempo sem alterações `95,4%` (`5f07c7ba`) e `95,5%` (`35db4622`), divergência de arredondamento registrada;
- histórico preservado: falha inicial e correção (`SRC-100`), bloqueio do supervisor (`d88b235a`, `remoting_desktop.exe`, erro `5`), backup `10.094` arquivos com SHA-256 idêntico e `reset -KeepBaseline`, pausa por memória e retomada informadas pelo proprietário;
- riscos residuais: possível reutilização de PID em `contained.py` (`PENDING`, supervisor não modificado), dependências não declaradas; limpeza avançada de órfãos e `ultra-economic` seguem `PLANNED / NOT_STARTED`;
- somente documentação; sem código funcional, CI, reset, commit, tag ou push. [Registro](decisions/CI-RES-01-B.md#8-encerramento-documental-da-invalidação-seletiva-src-101-25122026).

## LOTE051 — correção da invalidação seletiva real (`SRC-100`, 25/12/2026)

- causa raiz comprovada: o fechamento do motor da CI seguia textos `<nome>.py` e incorporava os 21 scripts de etapa citados no plano, de modo que a sonda em `validate_simlab.py` (`20261225T161025Z-b502a779`) refez 122 etapas em vez de 18;
- `ci_selective.py`: o motor segue só importações reais, inclusive dinâmicas com nome literal; carga não resolvível inclui o domínio `python` inteiro; registros guardam `components`, `reuse_rejection` e `changed_components`; esquema `rea.ci.selective/2` (nova referência reproduzível necessária);
- `test_ci_selective.py` 27/27 (5 testes novos), `test_ci_resume.py` 11/11; sonda a seco no plano real: `validate_simlab.py` → 4 etapas, `contained.py`/`toolkit` → 108; evidências das execuções preservadas; CI integral `PENDING`; sem reset, commit, tag ou push. [Registro](decisions/CI-RES-01-B.md#7-correção--invalidação-seletiva-real-anulada-pelo-motor-src-100-25122026).

## LOTE051 — CI-RES-01-B, invalidação seletiva da CI local (sobre `148617d`, 25/12/2026)

- adicionados `game/tools/ci_selective.py` e `game/tools/test_ci_selective.py` (124ª etapa `ci-selective-tests`); integração opcional em `ci_resume.py`, `ci.py` e `ci.ps1` (`start -Selective`, `inputmap`, `reset -KeepBaseline`), sem dependências novas;
- reuso somente de etapas com política explícita, impressão digital de insumos idêntica à da última execução `PASSED`, registro selado e aprovado, objetos verificados por SHA-256 e bancos/seeds SQLite aprovados em `integrity_check`; insumos ausentes, ilegíveis, desconhecidos ou não comprovados forçam a execução; reuso interrompido é concluído na retomada ou bloqueia;
- `--reproducible`, checkpoints, retomada `fail-closed`, pausa, pisos `2048/1024 MiB` e limites preservados; critérios de aceite inalterados (aceite segue reproduzível integral);
- testes direcionados: `test_ci_selective.py` 22/22, `test_ci_resume.py` 11/11; auditoria a seco do plano real: 108 etapas reaproveitáveis, 14 sempre executadas, 2 nunca reaproveitadas, 0 sem mapeamento; CI integral `PENDING` com o proprietário; limpeza de órfãos e perfil `ultra-economic` fora do escopo; sem commit, tag ou push. [Registro](decisions/CI-RES-01-B.md).

## Consolidação documental GD30–GD54 (23/12/2026)

- registradas 25 decisões conceituais como `APPROVED / NOT_IMPLEMENTED`, com invariantes offline-first, ausência de pay-to-win, ausência de punição por inatividade e parametrização `PENDING`;
- criada matriz de rastreabilidade para requisitos, arquitetura, dependências e pendências; nenhum código, schema, fixture, contrato ou lote foi iniciado; CI completa não foi repetida. [Decisões](decisions/LOT-050-B-GD30-GD54-DECISIONS.md) · [matriz](history/LOT-050-B-GD30-GD54-TRACEABILITY.md).

## LOTE-050-B — primeira jornada jogável integrada no Vale (sobre `v0.1.76-ci-res01a`, 23–25/12/2026)

- cenário `game/client/region-journey-scenario.json` (`0.13.0`, gerado por `make_region.py`) definido como padrão de `res://region.tscn`, com kit básico (`short-blade`, `padded-vest`, `tonic ×5`, sem `slime-gel` prévio) e coleta de `slime-trouble` ajustada para `4`;
- rastreador de missão ativa e dicas contextuais (`quest_layer.gd`) guiados exclusivamente pelo estado do Core;
- autosave em pontos seguros no slot dedicado `"autosave"` e opção de continuar (`F6`), preservando saves manuais e anteriores, além de confirmação antes de reiniciar pelo `R` (`region.gd`);
- mitigação de obstáculos de navegação por NPCs (`Navigation.cs` e `_others` em `region.gd`) e suíte integrada `--suite journey` (`journey_autoplay.gd`);
- encerramento documental sobre `0c8a21f` (`SRC-096`): corrigidas em `journey_autoplay.gd` a opção `"ok"` no nó `"good"` após `accept-slimes` e a confirmação de reinício (`_tap(KEY_R)` + `_sync()`, validando `tick == 0`, `first-steps == "available"` e `golem-watch == "locked"`); redução de `158` para `157` verificações apenas pela remoção do `_sync()` redundante de `_settled_tick()`; CI manual reproduzível `20261225T032202Z-f5e6e99c` **PASS `123/123` etapas** (`cached=0`, `ran=123`, `1.793,3 s`, `min_free=4.259 MiB`, `max_job=398,5 MiB`, `godot-journey` `33/157/0`); evidência anterior `20261223T181555Z-50031730` preservada; aceite humano geral registrado anteriormente sem atribuir aprovação individual a `JN01`–`JN08`; escopo `EXPERIMENTAL` e gates preservados; sem tag ou push. [Registro](history/LOT-050-B-CONSOLIDATION.md).

## Encerramento documental da CI-RES-01-A (sobre `bb369e407eff`, 23/12/2026)

- aceite manual registrado sobre `bb369e407eff97d5ffce6aa23410bd5236b3a353` (`SRC-094`): CI reproduzível completa **PASS em `122/122` etapas**, `1.448,2 s`, memória livre mínima `2.439 MiB`, pico por job `397,6 MiB`, `0` processos remanescentes, e `resume` subsequente reconhecendo a sessão concluída sem reexecutá-la;
- evidências anteriores de pausa e retomada intermediária (`20261222T235837Z-b8c1a64d` com pausa após 5 etapas e reaproveitamento de 5 checkpoints; `20261223T003304Z-2f412561`; `20261223T113908Z-38fc5ff2`) preservadas e distinguidas da execução final contínua; histórico completo de falhas, correções (`SRC-090` a `SRC-093`) e ressalva operacional de configuração explícita das variáveis de ambiente (`REA_DOTNET`, `REA_PYDEPS`, `REA_GODOT`, `REA_PYTHON`) registrados;
- `CI-RES-01-B` (invalidação seletiva, gerenciamento avançado de órfãos e perfil ultraeconômico) permanece planejada e **não iniciada**;
- alteração exclusivamente documental; tag local anotada `v0.1.76-ci-res01a` criada após confirmar ausência no remoto `origin`, preservando `v0.1.75-lot050a` e todas as tags anteriores; sem push e nenhum outro lote iniciado. [Encerramento CI-RES-01-A](decisions/CI-RES-01-A.md).

## Correção pontual `godot-world` (commit posterior a `14292aa`, 23/12/2026)

- `world-end-to-end` declara e fixa o seed imutável de `world-gui.db` (10.000 drops); `godot-world` o restaura por `seed_sources`, sem apagar o insumo antes da execução; quests e vitality auditados sem produtor GUI prévio;
- `test_ci_resume.py` 11/11 PASS em 17,827 s; CI completa permanece `PENDING`, sem push, reset ou alteração de tag. [Decisão](decisions/CI-RES-01-A.md).

## Revisão independente CI-RES-01-A (commit `8b7e92b`, 23/12/2026)

- corrigida a propriedade dos snapshots SQLite no fluxo `client-end-to-end` → `godot-robustness` → `client-godot-check`: o seed-base e o snapshot pós-robustez agora são artefatos distintos e imutáveis para seus respectivos checkpoints;
- falhas antes de executar uma etapa, na validação da retomada e em checkpoints/marcadores ilegíveis agora persistem o estado terminal apropriado; `status` reporta checkpoints reais e converte um coordenador sem lock de `RUNNING` para `BLOCKED` recuperável;
- sessão `20261223T113908Z-38fc5ff2` preservada sem reset como `BLOCKED`, `90/122`, após confirmar a ausência do coordenador; `test_ci_resume.py` 11/11 PASS em 18,027 s; CI completa continua `PENDING`, sem push ou alteração de tag. [Decisão e evidências](decisions/CI-RES-01-A.md).

## Entrega CI-RES-01-A — CI manual retomável e pausa segura por memória (sobre `v0.1.75-lot050a`)

- adicionados `game/tools/ci_resume.py`, `game/tools/ci.ps1` e `game/tools/test_ci_resume.py`, com integração retrocompatível em `game/tools/ci.py` e zero dependências novas;
- checkpoints atômicos verificáveis por etapa em `%LOCALAPPDATA%\Rea\ci-state` (fora do repositório, `P1`), lock de concorrência por kernel (`coordinator.guard`), limpeza de saídas parciais (`active-step.json`) e invalidação `fail-closed` para retomada apenas com insumos/ferramentas/dependências/artefatos inalterados;
- pausa segura por memória insuficiente preservando integralmente o perfil `ECONOMIC` (`2048/1024 MiB`), comandos PowerShell `start|pause|resume|status|reset`, relatórios compactos (`summary.compact.json`) e logs completos em `logs/`;
- `test_ci_resume.py` adicionado como 122ª etapa (`ci-resume-tests`), preservando integralmente as 121 etapas anteriores e `--reproducible`; entrega B (invalidação seletiva, órfãos avançado e perfil ultraeconômico) mantida apenas planejada;
- testes direcionados: `test_ci_resume.py` 8/8 PASS, fluxo isolado `client` 6/6 PASS (`64,5 s`) e fluxo isolado `drops` 3/3 PASS (`283,2 s`) após auditoria das 122 etapas (removido `drops-crowd-gui.db` inexistente de `godot-drops-crowd`, isolado `gui-saves.db` entre `godot-robustness` e `client-godot-check` via `.seed`, e garantida atualização atômica de `status = BLOCKED` em falhas de verificação de artefato/checkpoint após sessão `20261223T003304Z-2f412561`); CI completa pendente de execução manual pelo proprietário (após `reset` pela invalidação `fail-closed`); sem alteração da tag `v0.1.75-lot050a` e sem push. [Decisão e roteiro](decisions/CI-RES-01-A.md).

## Encerramento documental do LOTE-050-A, R1 e R2, decisões GD9–GD29 e prioridade de CI retomável (sobre `9443932`)

- CI reproduzível completa executada manualmente pelo proprietário sobre `94439326dcdaa6f71615f535442b44201f61633b` (`SRC-088`): **PASS em 121 etapas**, Core `565/565`, Persistência `146/146`, SimLab `53/53`, validação independente `1.809/1.809`, SimLab independente `644/644`, Godot Vitality `71` verificações e `0` divergências, build reproduzível com `0` avisos e `0` erros, tempo acumulado `1.794,7 s`, memória livre mínima `3.292 MiB`, pico por job `398,9 MiB`, `0` processos remanescentes e nenhum pacote vulnerável detectado;
- aceite humano geral do `050-A`, `R1` e `R2` consolidado como `HUMAN_ACCEPTANCE_RECORDED / REPRODUCIBLE_CI_PASSED / VERIFIED_WITH_CAVEATS`, sem inferir resultados individuais de `NV01`–`NV10`; histórico de falhas, correções, checkpoints locais (`126ac46f…abdea13` e `0c1d3442…2ebe3`), trocas de executores e processos órfãos encerrados após confirmação preservado; parâmetros `EXPERIMENTAL` (inclusive a margem de `1 m`) e pendências (queda com `< 50%` de vida devolvendo `50%`, `P4` `PROPOSED`, `LOTE-050-B` não iniciado) mantidos;
- decisões conceituais `GD9`–`GD29` consolidadas como `APPROVED / NOT_IMPLEMENTED`, preservando offline-first, ausência de pay-to-win, ausência de punições por inatividade, independência da progressão principal e valores/fórmulas/balanceamento `PENDING`, sem criar `DEC-033+`; verificação de compatibilidade registrada com seis pontos de atenção reportados sem resolução unilateral (`PA-GD10`, `PA-GD12`, `PA-GD13`, `PA-GD23`, `PA-GD27` e `PA-GD29`);
- próxima prioridade técnica registrada como `PROPOSED` (dependente de proposta técnica e autorização): CI manual retomável com checkpoints verificáveis por etapa, perfil Econômico, proteção de artefatos, limpeza segura de processos órfãos e preservação integral dos critérios das 121 etapas; recomendações operacionais de economia de cotas e prevenção de retrabalho multi-IA registradas como `PROPOSED`, distintas das regras aprovadas `P1`–`P3`;
- alteração exclusivamente documental; nenhum arquivo de código funcional, contrato, schema, fixture ou teste tocado; tag anotada local `v0.1.75-lot050a` atualizada após confirmar sua ausência no remoto `origin`; sem push e sem iniciar o `LOTE-050-B`. [Encerramento e decisões](decisions/LOT-050-A-CLOSURE-DECISIONS.md) · [registro](history/LOT-050-A-CONSOLIDATION.md).

## LOTE-050-A — regeneração natural, derrota e volta ao ponto seguro (sobre `b9c74ea`)

- divisão do LOTE-050 (`SRC-079`): 050-A (regeneração e derrota) e 050-B (integração, rastreador de missões, kit mínimo, salvamento automático e `journey`, unindo o 050-B e o 050-C propostos); só o 050-A foi feito; o 050-B está aprovado no escopo e não foi iniciado;
- Game Core:
  - regeneração natural da vida e da energia de todo personagem de pé, na mesma taxa dentro e fora do combate;
  - novo atributo de efeito `recovery`, que só reforços e enfraquecimentos específicos mudam;
  - derrota com hora marcada para a volta; caído, o personagem não age nem regenera;
  - volta ao ponto seguro desbloqueado mais próximo, com 50% da vida e a mesma energia; a volta espera se o ponto estiver ocupado;
  - recargas, reforços e enfraquecimentos continuam no tempo; XP, nível, itens, Ouro e missões ficam intocados;
- contratos `0.13.0` e save `0.12.0` com a vitalidade de cada personagem; migração explícita do save `0.11.0` com backup (F7); versões anteriores preservadas;
- cliente: slot `vitality`, contagem até a volta no título e no painel, avisos de queda e de volta, a vista vai ao ponto sem deslizar; o *Acampamento da Ilda* no Vale, agora o cenário padrão da região;
- validação: Core 564 testes, persistência 146, fixture `vitality-fight` com golden e 12 inválidas, replay independente com 8 adulterações detectadas, ponta a ponta `tools/test_vitality.py`, suíte Godot `vitality` (41 verificações, 0 divergências, depois de corrigir em `client/prediction.gd` uma divergência da previsão no salto da volta) e CI reproduzível PASS (121 etapas; a linha de base `b9c74ea` deu PASS com 114); o piso de memória não foi reduzido;
- nada baixado ou instalado; sem push; estado `LOCAL_CONSOLIDATED / HUMAN_ACCEPTANCE_PENDING`. [Decisões](decisions/LOT-050-A-DECISIONS.md) · [registro](history/LOT-050-A-CONSOLIDATION.md).

**R1 — derrota visual:** só no cliente, o modelo humanoide já apresentado é preservado no ponto da queda, cai e fica visível durante a contagem; ao `revived` autoritativo, o corpo é removido e o modelo é recriado no ponto seguro com aparência, equipamentos e transparência vindos do estado atual. Sem alteração de regras, contratos, saves, previsão ou autoridade do Core. Suíte direcionada `vitality`: 46 verificações, 0 divergências; aceite humano registrado, sem medições individuais novas; CI reproduzível completa pendente de execução manual.

**R2 — aproximação para habilidades:** a ordem pendente de uma habilidade dependente de alvo reutiliza a navegação e os obstáculos do ataque básico, recalcula a rota e só inicia quando houver alcance e visada. Perda transitória dessas condições no impacto devolve a intenção à busca, sem custo ou recarga; derrota, invalidação, ressurgimento, alvo inalcançável, movimento manual e `X` preservam os cancelamentos autoritativos. A Onda de Impacto usa a configuração já existente de área nociva autocentrada como modo híbrido: sem seleção, sai no local; com inimigo válido selecionado, aproxima pelo raio, mas o círculo permanece no personagem. Cura, fortificação e habilidades autocentradas sem área nociva não mudam. Após rejeição humana, confirmou-se que o Godot usava host/Core anterior ao refinamento; o host foi recompilado e a previsão do cliente corrigida para usar o raio da ordem híbrida. A suíte Godot integrada `vitality` (clique em alvo real + tecla `3`) passou com 65 verificações e 0 divergências. `AbilityTests` isolado está `BLOCKED` por `testhost.dll` ausente; não é tratado como aprovação. Sem contrato, save ou alteração de regra; CI reproduzível completa e novo aceite humano do R2 pendentes.

**R2 corretivo — build e configuração híbrida:** as duas falhas manuais de build (`CS8602` na ordem pendente, com memória suficiente) foram registradas. A ordem agora é validada explicitamente antes do uso, sem suprimir análise de nulidade. A opção aditiva `approachSelectedTarget` (`EXPERIMENTAL`, padrão desligado) configura a aproximação guiada por seleção por habilidade; somente a Onda de Impacto é marcada, preservando `nova`, cura e fortificação. Build oficial: 0 avisos/erros; `AbilityTests`: 27/27; Godot `vitality` com host recompilado: 65 verificações, 0 divergências. A CI reproduzível e o novo aceite humano continuam pendentes.

**R2 corretivo — margem móvel e modo sem alvo:** as ressalvas do novo aceite humano foram reproduzidas pelo fluxo Godot → host → Core. A Onda recebeu `approachMargin` configurável e `EXPERIMENTAL` (1 m no cenário de vitalidade), usada só para iniciar a aproximação antes do raio real contra alvo móvel; não altera dano, alcance, visada, custo ou recarga. Seleção obsoleta e inelegível deixa de bloquear uma nova Onda autocentrada: sem guia válido, ela conjura no local. A suíte integrada `vitality` passou com 71 verificações e 0 divergências; build oficial 0 avisos/erros e `AbilityTests` 27/27. CI reproduzível e novo aceite humano seguem pendentes.

**Aceite humano do R2:** o proprietário considerou o comportamento final satisfatório. Registro geral `HUMAN_ACCEPTANCE_RECORDED / VERIFIED_WITH_CAVEATS`, sem inferir resultados individuais. A margem de 1 m permanece `EXPERIMENTAL`; evidências automatizadas e ocorrências anteriores foram preservadas. A CI reproduzível completa permanece `PENDING`.

**R2 corretivo — regressão de ordem pendente:** a CI manual sobre `cf94657` compilou com 0 avisos/erros, mas revelou duas falhas do golden `abilities-fight`, ambas manifestas como `LEVEL_TOO_LOW` no comando 23. A comparação controlada com `fe69770` localizou a primeira divergência no tick 169: o impacto de `power-strike` apagava `rime`, já solicitada como ordem posterior. `Abilities.Land` passa a limpar somente a habilidade que terminou, preservando a substituta. Não houve alteração de fixture, requisitos, recompensas, contratos, saves ou parâmetros `EXPERIMENTAL`. Build oficial 0/0; Core 565/565; `AbilityTests` 27/27; persistência 146/146; Godot `vitality` 71/71, sem divergências. CI reproduzível completa continua `PENDING`; sem tag movida, push ou 050-B.

**R2 complementar — migração e validador:** as sete alterações interrompidas foram preservadas em checkpoint local antes da revisão. A migração para versões anteriores remove exclusivamente `approachSelectedTarget` e `approachMargin`; o validador independente reproduz a seleção híbrida, alcance, margem, área e ordem substituta do Core. Build oficial 0/0; `VitalitySaveTests` 4/4; testes do validador 34/34; contratos 424/424. Uma geração temporária reproduziu byte a byte os quatro schemas versionados; `make_region.py --check` já havia sido aprovado pelo proprietário para este estado e não foi repetido. CI reproduzível completa permanece `PENDING`; sem tag movida, push ou 050-B.

**R1 corretivo — cobertura da derrota visual:** a CI reproduzível sobre `cdf1e6e` passou 101 etapas antes de `godot-humanoid` revelar que a rota de locomoção ainda exigia o estado visual `defeat`. A rota não foi alterada: a suíte passou a cobrir a derrota separadamente pelo contrato público `defeated`, peso dominante e queda visual. `godot-humanoid` passou 159 verificações, sem divergências, recusas, mensagens perdidas ou atrasadas, e com 3.001 ticks aleatórios sem divergência. A CI reproduzível completa continua `PENDING`; sem tag movida, push ou 050-B.

## GD5 esclarecido, GD6–GD8 e adoção das regras de governança P1–P3 (sobre `8803805`)

- GD5 esclarecido: não existe desgaste com o jogo fechado; durante a jogabilidade offline a durabilidade funciona normalmente (`SRC-078`);
- GD6 (armazém), GD7 (montarias e transportes) e GD8 (exploração) `APPROVED / NOT_IMPLEMENTED`; nomes, valores, custos e restrições sujeitos a avaliação; compatíveis com `DEC-017`, `DEC-020`, `REQ-MONETIZATION` e o backlog (o auto-route pelo mapa mundial segue apenas `PROPOSED`);
- governança: P1, P2 e P3 `APPROVED` e incorporadas ao `AGENTS.md` (arquivos versionados só pelas ferramentas de edição; relatório com arquivos agrupados pela ferramenta; sem contornar recusas do GateGuard); P4 mantida `PROPOSED` para avaliação técnica futura;
- ocorrências do LOTE-034-R1, 048-B e 049-A-R1 preservadas; investigação não declarada exaustiva; GateGuard e código funcional não modificados;
- só documentação; sem push; tag anotada local `v0.1.74-lot049a` atualizada após confirmar a ausência no remoto; nenhum lote iniciado. [Decisões](decisions/LOT-049-A-CLOSURE-DECISIONS.md).

## Resolução de C1 e C2, conjuntos, durabilidade e governança do GateGuard (sobre `6efea3a`)

- C1: Intelecto (INT) é o nome oficial do quarto atributo; alteração de nomenclatura anexada ao `DEC-005`, conteúdo funcional e texto recuperado preservados (`SRC-077`);
- C2: especializações de classe com várias desbloqueáveis e uma ativa por vez; profissões e contratos simultâneos, conforme requisitos; demais especializações configuráveis; esclarecimento anexado ao requisito do LOTE-006, sem alterá-lo;
- GD4 (conjuntos de equipamentos) e GD5 (durabilidade e reparação, sem destruição permanente nem reparação exclusiva paga) `APPROVED / NOT_IMPLEMENTED`; valores e fórmulas sujeitos a avaliação; compatíveis com `DEC-008`, `DEC-017`, LOTE-048-B e `REQ-MONETIZATION`;
- governança: três ocorrências de gravação pelo shell fora da verificação de primeiro contato do GateGuard (LOTE-034-R1, 048-B, 049-A-R1), causa documentada e proposta de prevenção P1–P4 `PROPOSED`, não adotada; ferramenta não modificada e código validado não revertido;
- só documentação; sem push; tag anotada local `v0.1.74-lot049a` atualizada após reconfirmar a ausência no remoto; nenhum lote iniciado. [Decisões](decisions/LOT-049-A-CLOSURE-DECISIONS.md).

## Encerramento documental do LOTE-049-A e R1, e decisões de gameplay (sobre `39deb85`)

- aceite humano geral registrado como `HUMAN_ACCEPTANCE_RECORDED / VERIFIED_WITH_CAVEATS` (`SRC-076`): satisfatório, incluindo a correção do aviso de interação e dos cliques nos diálogos; evidências visuais do proprietário; nenhum resultado individual de NQ01–NQ14 inferido;
- distinguidas a CI reproduzível completa do 049-A (114 etapas) e os testes direcionados do R1 (155 verificações da suíte `quests`, zero divergências); limitações e ocorrências anteriores preservadas, e as do R1 registradas (memória abaixo do piso, iterações dos testes, edições do R1 por scripts no shell sem a verificação de primeiro contato do GateGuard);
- três decisões de gameplay `APPROVED / NOT_IMPLEMENTED`: armas e classes (sistema híbrido, a arma define o ataque básico), especializações (uma ativa por vez, troca jogável, sem vantagens pagas) e atributos (Força, Vitalidade, Agilidade e Intelecto, secundários expansíveis, distribuição manual e automática, SimLab); nomes adicionais, fórmulas, valores e balanceamento seguem sujeitos a avaliação;
- conflitos reportados, sem alterar os registros anteriores: "Intelecto" contra "Inteligência" em `DEC-005` (C1) e uma especialização ativa contra "múltiplas especializações simultâneas" do LOTE-006 (C2), ambos `PENDING` para o proprietário. [Decisões](decisions/LOT-049-A-CLOSURE-DECISIONS.md);
- só documentação; sem push; tag anotada local `v0.1.74-lot049a` atualizada após confirmar a ausência no remoto; nenhum outro lote iniciado.

## LOTE-049-A-R1 — aviso legível e clique nas opções (sobre `d43b56b`)

- ajuste exclusivo do cliente após o parecer humano do 049-A (satisfatório, com duas ressalvas): o aviso para falar com `T` e o painel de conversa ficam centrados logo acima da barra de habilidades, sem sobreposição, recalculados a cada quadro; o diário rola em vez de descer sobre a barra, o aviso ou a conversa, e missões concluídas aparecem numa linha;
- clique nas opções: a causa era o painel ser refeito a cada estado do Core, perdendo o clique entre o pressionar e o soltar; os botões da conversa e do diário só são refeitos quando o conteúdo muda, e os painéis param o mouse, sem acionar alvo, ataque, habilidade ou coleta atrás deles; `1`–`6` e Esc preservados;
- testes: suíte Godot `quests` com cliques pelo viewport e estados chegando com o botão segurado, e posições conferidas em cinco tamanhos de janela (155 verificações, 0 divergências); suíte `abilities` (103, 0); validação independente do banco da interface (415/415); sem alteração de Core, contratos, saves, missões ou recompensas; tag `v0.1.74-lot049a` não movida; sem push; aguarda novo aceite humano. [Registro](history/LOT-049-A-CONSOLIDATION.md).

## LOTE-049-A — NPCs, diálogos e missões (sobre `2107c7d`)

- divisão: o LOTE-049 não tinha divisão registrada; o proprietário escolheu um sublote único, 049-A completo (`SRC-075`); cadeias, repetíveis, missões de classe e funções de NPC além de diálogo e missões ficam para lotes futuros;
- Game Core:
  - NPCs por configuração (identidade, posição, aparência, funções em lista) que ocupam espaço;
  - interação por proximidade;
  - diálogos por dados, com condições (nível, estado de missão, item) e consequências (aceitar, entregar, resgatar) conferidas e aplicadas pelo Core;
  - missões com estados, objetivos de derrota, coleta e interação, e abandono;
  - recompensas de XP, Ouro e itens pelos sistemas existentes, tudo ou nada: sem espaço ou acima do limite de Ouro, a recompensa fica guardada e é resgatada uma vez, nunca em parte nem duas vezes;
- contratos `0.12.0` e save `0.11.0` com o diário; migração explícita do save `0.10.0` com backup (F7); versões anteriores preservadas;
- cliente: NPCs com o humanoide e paletas próprias (`client/npc-looks.json`), nome e sinais `!`/`?`/`…`, aviso de interação, painel de diálogo (`T`, `1`–`6`, Esc) e diário (`J`), visual original; conteúdo original no Vale (Guardiã Ilda, Batedor Bento e três missões), agora o cenário padrão da região;
- validação: Core 538 testes, persistência 142, fixtures novas, replay independente com testes de adulteração, ponta a ponta `tools/test_quests.py`, suíte Godot `quests` (79 verificações) e CI reproduzível PASS (114 etapas, após uma tentativa que falhou por 0,2 ms num limite de tempo de `godot-field-spatial`, fora do escopo, sem alterar o limite); nada baixado ou instalado; sem push; estado `LOCAL_CONSOLIDATED / HUMAN_ACCEPTANCE_PENDING`. Decisões em [LOTE-049-A](decisions/LOT-049-A-DECISIONS.md); [registro](history/LOT-049-A-CONSOLIDATION.md).

## Encerramento documental do LOTE-048-C e R1 (sobre `1f1544a`)

- aceite humano geral registrado como `HUMAN_ACCEPTANCE_RECORDED / VERIFIED_WITH_CAVEATS` (`SRC-074`): equipamentos satisfatórios, ataque à distância aprovado, empunhadura inicial do cajado estranha e a corrigida no R1 natural, com evidências visuais do proprietário; nenhum resultado individual do roteiro foi inferido;
- distinguidos a CI reproduzível completa do 048-C (106 etapas aprovadas, após tentativas `BLOCKED` por disponibilidade de memória, não falhas de teste) e os testes direcionados do R1 (138 verificações, zero divergências); limitações e parâmetros `EXPERIMENTAL` preservados;
- só documentação; sem push; tag anotada local `v0.1.73-lot048c` atualizada após confirmar a ausência no remoto; nenhum outro lote iniciado.

## LOTE-048-C-R1 — empunhadura do cajado (sobre `3c656b1`)

- ajuste visual exclusivo do cajado após o parecer humano (equipamentos, armas e tiro satisfatórios, ressalva visual no cajado): cabo menor com a mão sobre ele, inclinado para a frente e para fora (22° e 16°) em repouso e em movimento, longe do corpo e da cabeça; a ponta, de onde sai o efeito, continua sendo a referência do tiro;
- sem alteração de Core, atributos, contratos, saves ou combate; demais elementos preservados; tag `v0.1.73-lot048c` não movida; sem push; aguarda novo aceite humano. [Registro](history/LOT-048-C-CONSOLIDATION.md).

## LOTE-048-C — equipamentos visíveis, ataques coerentes e painel do alvo (sobre `1fba047`)

- equipamentos: modelos originais e procedurais para cada item equipável do catálogo (`short-blade`, `long-blade`, `training-staff`, `padded-vest`, `lucky-charm`), presos aos pontos de associação do humanoide, refeitos ao equipar, trocar, retirar, reiniciar e carregar; aparência em `client/equipment-looks.json`, separada das regras e substituível;
- ataques: animações por empunhadura (cajado apontado, lâmina que acompanha o braço); o feixe do tiro sai da mão ou da ponta do cajado, no quadro do impacto do Core, e não mais do peito (`BACKLOG-047A-RANGED-VISUAL-001`); ataque desarmado e combinações sem modelo preservados;
- painel do inimigo: nome, vida atual e máxima, categoria, comportamento, estado e efeitos em tempo real, escondido quando o alvo deixa de valer; sem nível, pois não há informação autoritativa;
- só cliente: alcance, dano, atributos, habilidades, cadência e compatibilidade das armas intactos; sem vínculo mecânico entre armas e perfis de combate; contratos `0.11.0` e save `0.10.0` preservados;
- validação: suíte Godot `gear` (138 verificações) e CI reproduzível; nada baixado ou instalado; sem push; estado `LOCAL_CONSOLIDATED / HUMAN_ACCEPTANCE_PENDING`. Decisões em [LOTE-048-C](decisions/LOT-048-C-DECISIONS.md); [registro](history/LOT-048-C-CONSOLIDATION.md).

## Resolução das pendências G2 e G4 do encerramento do LOTE-048-B (sobre `e9d1b41`)

- derrota: sem perda de XP por padrão, sem regressão de nível nem perda permanente de equipamentos, penalidades específicas só em desafios opcionais informados e sujeitos a aprovação futura, sem mecanismo pago para evitá-las; recompensas diárias: calendário opcional, flexível e recuperável, sem perda por ausência, sem condicionar a progressão; ambas `APPROVED / NOT_IMPLEMENTED` (`SRC-072`, [registro](decisions/LOT-048-B-CLOSURE-DECISIONS.md));
- só documentação; sem push; tag anotada local `v0.1.72-lot048b` atualizada após reconfirmar a ausência no remoto.

## Encerramento documental do LOTE-048-B, R1 e R2 (sobre `0bd93a8`)

- aceite humano geral registrado como `HUMAN_ACCEPTANCE_RECORDED / VERIFIED_WITH_CAVEATS`, sem resultados individuais inferidos; estados atualizados nos registros e índices, com o histórico dos lotes preservado;
- decisão final dos drops persistentes consolidada, com medições distinguidas de estimativas, e diretrizes de gameplay aprovadas só para implementação futura, com a verificação de compatibilidade e dois pontos abertos ([registro](decisions/LOT-048-B-CLOSURE-DECISIONS.md));
- sem alteração de código funcional; sem push; tag anotada local `v0.1.72-lot048b` atualizada após confirmar a ausência no remoto; LOTE-048-C não iniciado.

## LOTE-048-B-R2 — chão persistente, sem perda de recompensas (sobre `211b42a`)

- Core: teto de drops por cenário (`loot.capacity`, 10.000 no Vale); vaga reservada às recompensas de toda criatura viva; sem espaço, o ressurgimento espera e retoma sozinho; nada é descartado, coletado à força nem expirado antes; agrupamento só a até 2 m com caminho reto;
- contratos novos: cenário, resultado e protocolo `0.11.0`, save `0.10.0`; migração explícita para o slot `world`, com cópia de segurança e recusa se não couber; versões anteriores preservadas;
- host e cliente: a tela recebe os 128 drops mais próximos; avisos a 80% da capacidade e na suspensão e retomada do ressurgimento;
- validação: testes do Core e de saves, `test_world.py` (10.000 drops), replay independente e suíte Godot `world`; decisões em [LOTE-048-B-R2](decisions/LOT-048-B-R2-DECISIONS.md); nada baixado ou instalado; sem push; tag não movida; estado `LOCAL_CONSOLIDATED / HUMAN_ACCEPTANCE_PENDING`. [Registro](history/LOT-048-B-R2-CONSOLIDATION.md).

## LOTE-048-B-R1 — coleta individual, drops sem prazo e animações (sobre `01e4d32`)

- Core: comando `fetch` (vai até um drop e coleta, pela navegação existente; cancelado por movimento, salto, `X` ou ordem de ataque); drops sem prazo por padrão (`lifetime` 0), com prazo por criatura opcional; pilhas de materiais e Ouro se juntam; drop sem prazo nunca é removido para abrir espaço; eventos `released` e `withheld`;
- contratos novos: cenário, resultado e protocolo `0.10.0`, save `0.9.0`; migração explícita para o slot `drops`, com cópia de segurança; versões anteriores preservadas;
- cliente: estado da coleta automática no HUD, aviso ao mudar, clique com aproximação, animação de recolhimento só visual, nomes limitados em chão cheio e mensagens compreensíveis nas recusas de save (o `SAVE_CONFLICT` do F7 era comportamento esperado com mensagem ruim);
- validação: testes do Core e de saves, `test_drops.py`, replay independente e suítes Godot `drops` e `drops-crowd`; decisões em [LOTE-048-B-R1](decisions/LOT-048-B-R1-DECISIONS.md); nada baixado ou instalado; sem push; tag não movida; estado `LOCAL_CONSOLIDATED / HUMAN_ACCEPTANCE_PENDING`. [Registro](history/LOT-048-B-R1-CONSOLIDATION.md).

## v0.1.72-lot048b — Recompensas das criaturas, itens no chão, Ouro e coleta

- decisões do proprietário sobre drops, raridade/atributos e refinamento registradas como `APPROVED` no escopo conceitual e confrontadas com a documentação, sem conflito com decisão aprovada ([registro](decisions/LOT-048-B-DECISIONS.md)); só drops, Ouro e coleta foram implementados;
- Core: tabelas de recompensa por criatura (`loot`), sorteio único por derrota com o gerador determinístico, drops com identidade, lugar válido, origem e prazo em ticks, coleta individual, próxima e automática (opcional, desligada por padrão), alcance e caminho conferidos, inventário cheio sem perda, saldo de Ouro com teto; XP e fórmulas inalteradas; parâmetros `EXPERIMENTAL`;
- contratos novos: cenário, resultado e protocolo `0.9.0`, save `0.8.0`; migração explícita `0.7.0` → `0.8.0` com cópia de segurança; versões anteriores preservadas;
- Vale: tabelas diferentes para `slime-a`, `slime-b` e `golem` (`region-loot-scenario.json`, padrão de `region.tscn`), sem item novo; drops com nome e cor, clique, `Z`, `V` e Ouro no inventário;
- validação: testes do Core e de saves, `test_loot.py`, replay independente em Python e suíte Godot `loot`; GOV-005: nada baixado ou instalado; estado `LOCAL_CONSOLIDATED / HUMAN_ACCEPTANCE_PENDING`. [Registro](history/LOT-048-B-CONSOLIDATION.md).

## v0.1.71-lot048a — Itens, inventário, equipamentos e consumíveis

- Core: itens por configuração num catálogo versionado (`items`), com definição, instância, dono, localização e aparência separados; identidades determinísticas; inventário por espaços com pilhas (mover, juntar, dividir); lugares de equipamento configuráveis; bônus somados do que está equipado, sem acumulação; consumíveis com os efeitos do 047-B, gastos só depois de aplicados; recusas sem mudança de estado; fórmulas de combate e progressão inalteradas; parâmetros `EXPERIMENTAL`;
- contratos novos: cenário, resultado e protocolo `0.8.0`, save `0.7.0`; migração explícita `0.6.0` → `0.7.0` com cópia de segurança, levando todos os itens ou recusando inteira; versões anteriores preservadas;
- Vale: oito itens de demonstração e inventário inicial de teste (`region-items-scenario.json`, padrão de `region.tscn`); painel de inventário e equipamentos na tecla `I`, substituível;
- validação: testes do Core e de saves, `test_items.py`, replay independente em Python e suíte Godot `items`; GOV-005: nada baixado ou instalado; estado `LOCAL_CONSOLIDATED / HUMAN_ACCEPTANCE_RECORDED / VERIFIED_WITH_CAVEATS`. Parecer humano geral satisfatório, sem resultados individuais adicionais para IT01–IT14. A ausência de armas equipadas nas mãos é comportamento esperado: a representação visual de equipamentos pertence ao LOTE-048-C, não iniciado. Parâmetros `EXPERIMENTAL` preservados. [Registro](history/LOT-048-A-CONSOLIDATION.md).

## v0.1.70-lot047b — Sistema de habilidades

- Core: habilidades definidas por configuração num catálogo versionado (`abilities`), com efeitos de tipos conhecidos (dano, cura, buff, debuff e dano periódico), em alvo ou em área; preparação, impacto e recuperação do 047-A; nível, aprendizado, energia, recarga, alvo, alcance e linha de visão conferidos no pedido e de novo no impacto; custo e recarga cobrados uma única vez, só no impacto; renovação e acumulação limitadas; fórmulas de combate e progressão inalteradas; parâmetros `EXPERIMENTAL`;
- contratos novos: cenário, resultado e protocolo `0.7.0`, save `0.6.0` (com conjuração, recargas e efeitos em andamento); migração explícita `0.5.0` → `0.6.0` com cópia de segurança; versões anteriores preservadas;
- Vale: sete habilidades de demonstração (`region-abilities-scenario.json`, padrão de `region.tscn`); cliente com barra (teclas `1` a `7` e clique), custo, recarga, conjuração, efeitos ativos e um desenho simples por habilidade, todos substituíveis;
- validação: testes do Core e de saves, `test_abilities.py`, replay independente que recalcula tudo em Python (inclusive com comandos aleatórios, que revelaram um defeito, já corrigido) e suíte Godot `abilities`; intermitência de `godot-robustness` explicada como corrida no próprio teste e corrigida sem alterar o funcionamento do jogo, com 25 execuções consecutivas aprovadas; GOV-005: nada baixado ou instalado; estado `LOCAL_CONSOLIDATED / HUMAN_ACCEPTANCE_RECORDED / VERIFIED_WITH_CAVEATS`. O proprietário considerou todas as habilidades excelentes e aprovou movimentação, cancelamento e responsividade; sem resultados individuais adicionais para HB01–HB14, e parâmetros `EXPERIMENTAL` preservados. [Registro](history/LOT-047-B-CONSOLIDATION.md).

## v0.1.69-lot047a — Arquitetura de combate

- Core: ciclo de ataque único para personagens e criaturas, em ticks (preparação, impacto, recuperação e intervalo), com perfis corpo a corpo e à distância em catálogo; ordem de ataque do jogador com aproximação pela navegação existente, cancelamento e prioridade do movimento manual; alcance, linha de visão e vida do alvo conferidos de novo no impacto; ataques e habilidades do jogador deixam de atravessar obstáculos; fórmulas de dano, defesa, XP e progressão inalteradas; parâmetros `EXPERIMENTAL`;
- contratos novos: cenário, resultado e protocolo `0.6.0`, save `0.5.0` (inclusive com um golpe em andamento); migração explícita `0.4.0` → `0.5.0` com cópia de segurança; versões anteriores preservadas com o comportamento que tinham;
- cliente: ataque articulado do protagonista no lugar do deslocamento provisório, animações das criaturas na fase informada pelo Core, traço de tiro, reação ao dano e indicação de erro; `Espaço` golpe, `Q` tiro, `X` cancela;
- validação: testes do Core e de saves, `test_combat.py`, validador independente em Python e suíte Godot `combat`; GOV-005: nada baixado ou instalado; estado `HUMAN_ACCEPTANCE_RECORDED / VERIFIED_WITH_CAVEATS`. Corpo a corpo, ataque contínuo, cancelamento por movimento e reposicionamento por linha de visão aprovados; ataque à distância funcional, mas com feixe no peito e mãos simples, preservado para aprimoramento futuro ligado a armas/animações. Sem resultados individuais adicionais para CB01–CB12; `godot-robustness` permanece `UNVERIFIED / CAUSE_UNKNOWN`. [Registro](history/LOT-047-A-CONSOLIDATION.md).

## v0.1.68-lot046c — Comportamento autônomo das criaturas

- Core: máquina de estados determinística (repouso, patrulha, perseguição, ataque, retorno, derrota, ressurgimento) e navegação própria (linha de visão e A* inteiro com limite de nós); perfis `passive`, `reactive` e `aggressive`; parâmetros por criatura `EXPERIMENTAL`; fórmulas de combate, XP e recompensas inalteradas;
- contratos novos: cenário e resultado `0.5.0`, save `0.4.0`, protocolo `0.5.0`; migração explícita `0.3.0` → `0.4.0` com cópia de segurança; versões anteriores preservadas;
- Vale: `slime-a` passivo, `slime-b` reativo, `golem` agressivo (`region-behavior-scenario.json`, padrão de `region.tscn`); o cliente só mostra perfil e estado e reaproveita as animações;
- validação: testes do Core e de saves, `test_behaviour.py`, validador independente em Python e suíte Godot `behaviour`; GOV-005: nada baixado ou instalado; aceite humano `HUMAN_ACCEPTANCE_RECORDED / VERIFIED_WITH_CAVEATS`. A derrota concede somente XP, sem drops visíveis, comportamento compatível com o escopo sem sistema de drops implementado; sem resultados individuais adicionais para BA01–BA13. [Registro](history/LOT-046-C-CONSOLIDATION.md).

## LOTE-046-B-R1 — refinamento pontual das animações de criaturas (sobre `75a4523`)

- slimes: ataque num só movimento (avanço e alongamento pela mesma curva, seguido de recuperação suave; o avanço genérico do cliente não se soma ao deles) e reação ao dano um pouco mais visível (achatamento e recuo), com o realce vermelho preservado;
- golem: a derrota tomba para trás girando sobre os calcanhares, acompanha a inclinação do terreno atrás e apoia cabeça e calcanhares;
- só apresentação: Core, contratos, saves, posições, colisões, atributos e combate inalterados; animações aprovadas preservadas; sem ragdoll, dependências ou downloads; aceite final `HUMAN_ACCEPTANCE_RECORDED / VERIFIED_WITH_CAVEATS`. Permanecem pendentes a sincronização animação/dano, a queda do golem em terreno irregular e a intermitência de comunicação Core em `godot-robustness` (`UNVERIFIED / CAUSE_UNKNOWN`). [Registro](history/LOT-046-B-CONSOLIDATION.md).

## v0.1.67-lot046b — Arquitetura visual de criaturas

- cliente: arquitetura reutilizável de criaturas com base comum (`creature_base.gd`: repouso, locomoção, ataque, reação ao dano, derrota e transições suaves) e três categorias — amorfa (corpo deformável por molas), quadrúpede (corpo articulado e quatro patas) e humanoide (compõe o `humanoid.gd` do LOTE-046-A sem alterá-lo); variações por configuração (`creature-looks.json`: escala, cores, proporções) sem duplicar a lógica de animação;
- integração no Vale dos Primeiros Passos: `slime-a` e `slime-b` amorfas, `golem` humanoide; IDs, atributos, recompensas, colisões, seleção e regras de combate inalterados; o corpo derrotado cai numa peça de apresentação, some e é liberado; o quadrúpede é provado por configuração (nenhuma criatura do Vale é quadrúpede);
- só apresentação: as animações reagem ao estado e aos eventos `damaged`/`defeated` do Core (gancho `_event` em `main.gd`); nenhuma decide deslocamento, dano ou resultado; sem percepção, perseguição, patrulha, retorno ou respawn (LOTE-046-C); Core, contratos, saves, balanceamento, cenários anteriores, Toolkit e Frente A inalterados; `BACKLOG-045B-CAM-001` não implementado;
- GOV-005: reaproveita a pesquisa do LOTE-046-A; nada baixado ou instalado; conteúdo original procedural; suíte `creatures` nova (luta real contra o Core, salvar/reiniciar/carregar, 48 criaturas simultâneas); aceite humano final com ressalvas, sem resultados individuais CA01–CA12. [Registro](history/LOT-046-B-CONSOLIDATION.md).

## v0.1.66-lot046a — Personagem humanoide animado

- cliente: humanoide original e articulado (`humanoid.gd`: cabeça, tronco, braços, pernas, vestimenta inicial, 17 juntas, pontos de associação para armas, equipamentos e cosméticos futuros) com animações de repouso, caminhada, corrida, salto, queda e pouso, em transições suaves; integrado ao Vale dos Primeiros Passos (`region.tscn`); cenários anteriores preservados;
- só apresentação: a animação lê o estado do Core (chão, velocidade vertical) e a velocidade visual; não move, não colide e não decide combate; corrida é apenas representação visual da velocidade; contrato de substituição de modelo (`swap_model`) provado por um modelo substituto; Core, contratos, saves, física, Toolkit e Frente A inalterados;
- GOV-005: pesquisa de candidatos (Quaternius CC0 recomendado para uma fase de arte, KayKit CC0, Mixamo não recomendado, MakeHuman não avaliado); nada baixado ou instalado; decisão por conteúdo original procedural;
- suíte `humanoid` nova e `region` com o modelo ativo; aceite humano `HUMAN_ACCEPTANCE_RECORDED / VERIFIED_WITH_CAVEATS`: caminhada satisfatória com ressalva estilística, colisões em movimento e salto aprovados; aparência experimental aceita; ataques/habilidades continuam com deslocamento visual provisório. Sem resultados individuais adicionais para HA01–HA11, sem refinamentos artísticos novos e sem download de Quaternius. [Registro](history/LOT-046-A-CONSOLIDATION.md).

## v0.1.65-lot045c — Primeira região explorável

- cliente: região original `first-steps-valley` (56 × 56 m; bacia, colinas, mesa com rampa, três trilhas, acolhimento com fogueira, árvores, rochas, céu, luz e sombras) em `res://region.tscn`, sobre o mesmo Core; cenário experimental anterior (`terrain.tscn`) preservado como cena principal para regressões;
- geometria visual separada das regras: gerador determinístico (`make_region.py`, semente 45), cenário `rea.scenario 0.4.0` com 241 superfícies, manifesto de apresentação não contratual e tema visual substituível (`region_art.gd`); desenho, colisão da câmera e terreno do Core comparados em 3.000 pontos (diferença 0,0);
- tudo procedural e original, sem downloads, binários ou dependências (GOV-005); contratos, saves, Core e física inalterados;
- `CI --reproducible` PASS; suíte `region` 2.145 verificações, 0 divergências; protocolo `test_region.py` 1.578; fixture dourada `region-walk` conferida pelo validador independente; aceite humano geral registrado como `HUMAN_ACCEPTANCE_RECORDED / VERIFIED_WITH_CAVEATS`, sem resultados individuais adicionais para RA01–RA10 e sem refinamentos visuais novos. [Registro](history/LOT-045-C-CONSOLIDATION.md).

## v0.1.64-lot045b (R2, tag não movida) — Refinamento visual da câmera

- elevação automática aprovada; só cliente (`terrain.gd`): personagem com transparência progressiva perto da câmera, nome limitado em tamanho e oculto a curta distância, posições alternativas (inclinação e desvio lateral ≤ 30°) ordenadas por custo e histerese contra oscilação; sem distância mínima, colisões ligadas, nada visto através de paredes; Core, contratos, saves e física inalterados;
- suíte `terrain` 3.341 verificações e `terrain-persistence` 83, 0 divergências; testes direcionados, sem repetir CI completa; aceite humano registrado com ressalva da aproximação em certas geometrias, aceita sem novo refinamento agora. [Registro](history/LOT-045-B-R2-CAMERA-VISUAL.md).

## v0.1.64-lot045b (R1, tag não movida) — Refinamento da câmera do terreno

- aceite humano do LOTE-045-B registrado com ressalva: terreno, movimentação, gravidade, salto e colisões aprovados; câmera próxima/colada a paredes e objetos;
- somente cliente (`terrain.gd`): esfera de prova menor que a folga do personagem, consulta direta no quadro, pivô varrido, subida de inclinação antes de encurtar, encurtar imediato e recuperação suave; sem distância mínima e sem desligar colisões; Core, contratos, saves e física inalterados;
- suíte `terrain` 276 verificações e `terrain-persistence` 83, 0 divergências; CI completa não repetida. [Registro](history/LOT-045-B-R1-CAMERA.md).

## v0.1.64-lot045b — Terreno, gravidade e colisões

- Core: terreno versionado (`rea.terrain 0.1.0`, superfícies planas e em rampa em inteiros), gravidade e salto determinísticos, colisão com o terreno e entre entidades vivas em sub-passos com bisseção inteira (sem atravessar, com deslizamento); entidades vivas bloqueiam e não servem de apoio; parâmetros físicos `EXPERIMENTAL`; fórmulas e combate inalterados;
- contratos novos `rea.scenario`/`rea.result`/`rea.client 0.4.0` e `rea.save 0.3.0`; os anteriores, seus resultados e saves preservados; migração explícita do espaço plano (save 0.2.0) para o terreno em outro slot (F7), com backup conferido;
- cliente: área experimental original, tecla de salto configurável (`E`), previsão com a mesma geometria do Core, câmera com `SpringArm3D`; cliente do 045-A mantido em `field.tscn`;
- aceite humano final `HUMAN_ACCEPTANCE_RECORDED / VERIFIED_WITH_CAVEATS`: terreno, gravidade, salto, colisões e movimentação satisfatórios; transparência aprovada; aproximação excessiva em certas geometrias aceita como limitação visual. `BACKLOG-045B-CAM-001` permanece baixa prioridade; a CI completa é a evidência original do lote, não repetida pelos testes direcionados R1/R2. [Registro](history/LOT-045-B-CONSOLIDATION.md).

## v0.1.63-lot045a — Movimentação espacial livre

- Core: espaço contínuo em inteiros e ticks fixos (30/s, 256 direções, resto exato), sem relógio; combate do B2 com intervalo de 1 s e alcance euclidiano `EXPERIMENTAL`; fórmulas inalteradas;
- contratos novos `rea.scenario`/`rea.result`/`rea.client 0.3.0` e `rea.save 0.2.0`; os anteriores, seus resultados e saves preservados; migração explícita para outro slot (F7 ou `Rea.SaveTool migrate`), com backup conferido e transação; segmentos de 15 min;
- cliente: movimento livre com previsão da posição do próprio personagem, um pedido em trânsito, sem reenvio; latências visual e do Core medidas à parte; cliente de grade mantido em `main.tscn`;
- validação automatizada aprovada; aceite humano geral registrado como “Agora ficou excelente, sem observações adicionais”, sem inventar resultados individuais para MA01–MA09; limitações e regras `EXPERIMENTAL` preservadas. [Registro](history/LOT-045-A-CONSOLIDATION.md).

## v0.1.62-lot044 — Encerramento documental R1: fluidez do movimento

- cliente Godot: velocidade visual derivada da cadência, pedido do passo com antecedência (latência do IPC medida), dívida de tempo sem preço por direção; `visual_speed` removido de `controls.json`; Core e contratos inalterados;
- bloqueio inicial de RAM preservado como histórico; revalidação posterior `CI --reproducible` `PASS` e suíte `movement` com 2.399 verificações, 0 divergências; MH01–MH09 e fluidez visual aprovadas pelo proprietário;
- estado final `HUMAN_ACCEPTANCE_RECORDED / VERIFIED_WITH_CAVEATS`: alternância rápida WASD ainda um pouco lenta; responsividade estrutural segue para o LOTE-045, `PLANNED / NOT_AUTHORIZED_TO_IMPLEMENT` (A movimento espacial livre; B terreno/gravidade/colisões; C cenário experimental original). [Registro](history/LOT-044-R1-FLUIDITY.md).

## v0.1.62-lot044 — Movimento contínuo e câmera

- cliente Godot: WASD/setas com movimento contínuo e cadência por tempo (independente de FPS), sem vantagem na diagonal, relativo à câmera; câmera em terceira pessoa com seguimento suave, giro pelo botão direito e zoom com limites; configuração em `client/controls.json`;
- sem fila nem reenvio; foco perdido, host incerto/indisponível e F2 descartam o movimento; Core, contratos e `rea.client 0.2.0` inalterados;
- nova suíte `--suite movement` integrada à CI (232 verificações); aceitação humana `PENDING`. [Registro](history/LOT-044-CONSOLIDATION.md).

## v0.1.61-lot043 — Estratégia híbrida de desenvolvimento

- separadas Frente A (investigação e validação autorizada) e Frente B (RPG próprio progressivo sobre B1–B5);
- a reconstrução do jogo de referência deixou de ser pré-requisito para conteúdos originais, preservando `GATE-001` para integrações de referência e PW Reference;
- registrada a ordem de construção própria, mantendo monetização, offline-first, Toolkit, B6, fórmulas e gates sem alteração. [Registro](history/LOT-043-CONSOLIDATION.md).

## v0.1.60-lot042 — Monetização e arquitetura offline-first

- formalizados `REQ-MON-001..014` a partir de fonte `CONTEXTUAL_RECOVERY`: F2P sem P2W, duas economias sem conversão, cosméticos, caixas condicionais, apoiador, passes, QoL, comunidade, sustentabilidade e offline-first;
- preservadas DEC-015, DEC-024, DEC-025, DEC-027, Toolkit, Frente A, B6, fórmulas, contratos e `GATE-001/002/003`; monetização continua fora da versão inicial;
- nenhum serviço comercial, código, schema, pagamento, migração, multiplayer ou teste pesado foi iniciado. [Registro](history/LOT-042-CONSOLIDATION.md).

## v0.1.59-lot041-p06 — Aceitação humana do cliente gráfico (P06)

- registro das dez etapas da validação manual P06 do LOTE-041-R4, aprovadas pelo proprietário; evidência humana distinta das automatizadas;
- ressalvas: P06-08 repetido após o limite de 900 s; P06-07 sem log final apresentado ao Chat;
- backlog `PROPOSED`: movimentação contínua (B-P06-01) e representação visual do equipamento (B-P06-02);
- só documentação: código, contratos, contenção, Toolkit, fórmulas e gates preservados; cliente continua experimental e sintético. [Registro](history/LOT-041-P06-ACCEPTANCE.md).

## v0.1.58-lot041-r4 — Finalização gráfica do LOTE-041: P04 e P05

- P04: canal cliente/host sem bloqueio do quadro (thread por conexão), fila limitada a 4, prazo por requisição, resposta tardia aplicada na tolerância, resultado incerto nunca reenviado, host indisponível tratado e reconexão explícita (F2);
- P05: salvar (F5, Shift+F5 explícito), carregar (F9) e recuperar (F8) pela interface; o host usa a persistência B3 (`Rea.Persistence` inalterado); conflito, estrago, adulteração, arquivos alheios e banco ocupado recusados sem escrita; saves do `Rea.SaveTool` compatíveis;
- contrato `rea.client 0.2.0` aditivo (`0.1.0` preservado); falhas do host simuláveis só para testes (`REA_CLIENT_FAULT`);
- integração gráfica automatizada (`robustness`); roteiro de P06 sem aprovação humana; contenção, Toolkit, Frente A, fórmulas e gates preservados. [Registro](history/LOT-041-R4-CONSOLIDATION.md).

## v0.1.57-lot041-r3 — Checkpoint consolidado do LOTE-041

- garantia de contenção restrita a raízes validadas (CPython convencional, `REA_DOTNET`, `REA_GODOT`); rotas não garantidas documentadas; o PATH filtrado não é garantia;
- limpeza robusta: handles fechados em toda exceção, encerramento dos demais continua, erro original preservado com notas;
- fuga proposital real removida (validação real `BLOCKED`); 22 testes simulados;
- caminhos locais generalizados no histórico não publicado (originais preservados em `lot041-original` e nas tags);
- revalidação com o CPython convencional: CI `PASS`, Toolkit `218`/`4` SKIP. [Registro](history/LOT-041-R3-CONSOLIDATION.md).

## v0.1.56-lot041-r2 — Eliminação estrutural da fuga e observador fail-closed

- GOV-005: CPython 3.13.17 do python.org, já instalado e assinado, adotado; Python da Store recusado como raiz e na árvore; a raiz nasce suspensa; PATH da árvore sem `WindowsApps`;
- observador: pai lido do próprio processo, pid fixado por handle, falhas viram `BLOCKED`, encerramento repetido até nada novo aparecer (fugas concorrentes e abortos);
- testes de fuga proposital numa etapa contida que encerra e conta as fugas; 15 testes simulados aprovados;
- revalidações contidas `BLOCKED` pelo piso de RAM; privacidade dos LOTES 041/R1/R2 revisada. [Registro](history/LOT-041-R2-CONSOLIDATION.md).

## v0.1.55-lot041-r1 — Contenção da árvore de processos e falhas do Toolkit

- causa: filhos de programas fora do pacote, criados pelo Python da Store (app empacotado), saíam de todo Job Object; `contained.py` cria a raiz com `DESKTOP_APP_POLICY = DISABLE_PROCESS_TREE`, troca lançador de venv pelo interpretador base e observa a árvore: fuga é encerrada e vira `BLOCKED`;
- testes: CPU, memória, processos e tempo comprovados em descendentes não Python; venv, `dotnet`, Godot e fugas propositais; supervisor `26` + `3`;
- evidências afetadas: LOTE-039/040/041 (`dotnet` filhos de scripts) e cenários com venv do Toolkit (038–041), revalidados; anteriores não afetados;
- Toolkit do LOTE-041: 24 testes, bloqueio pelo piso de RAM (16 reproduzidos, 2 inferidos); nenhum defeito. DEC-029: precedência do complemento confirmada. [Registro](history/LOT-041-R1-CONSOLIDATION.md).

## v0.1.54-lot041 — B5: cliente gráfico experimental 0.0.1-E

- `Rea.ClientHost` (`rea.client 0.1.0`) e cliente Godot `4.7.2` em GDScript: cenário 3D sintético, movimento, alvo, combate e HUD com o estado do Core; aparência separada das mecânicas; nenhuma dependência nova;
- replay byte a byte no `Rea.Headless`, tela conferida contra o Core, janela a 60 FPS (teto) no perfil Econômico;
- achado: processos não Python iniciados pelo Python da Store saem do Job Object (afeta evidências do LOTE-039/040);
- complemento operacional da DEC-029 e adendo do LOTE-040; sem dados do PW, B6, P6 ou push. [Registro](history/LOT-041-CONSOLIDATION.md).

## v0.1.53-lot040 — B4: Simulation Lab experimental 0.0.1-D

- `Rea.SimLab` e `Rea.SimTool` fora do Game Core (só `Rea.Contracts`); contratos `rea.simlab.experiment` e `rea.simlab.report` `0.1.0`; anteriores inalterados;
- lotes com sementes SplitMix64 pareadas, conjunto paramétrico `rea.simlab.parametric 0.1.0` (padrões ≡ `rea.synthetic.basic`), varreduras, métricas e distribuições exatas (`BigInteger`), divergências, limites numéricos e 7 indicadores configuráveis;
- replay e exportação para `rea.scenario 0.2.0` (reproduzida pelo `Rea.Headless`), `verify` byte a byte, checkpoints com gravador único, execução incremental, cancelamento e retomada após morte do processo;
- GOV-005: nenhuma ferramenta externa adotada; nenhum pacote novo. CI: testes `147` + `38` + `53`, ponta a ponta `72/72`, validação independente `644/644`, build reproduzível; restore e auditoria ajustados à cota de processos do perfil Econômico; toolkit inalterado: bloqueado pelo piso de RAM no commit do lote e aprovado depois, `218` testes e `4` SKIP;
- sem dados do PW, sem fidelidade nem equilíbrio declarados, sem B5, B6, P6 ou push. [Registro](history/LOT-040-CONSOLIDATION.md).

## v0.1.52-lot039 — B3: persistência experimental 0.0.1-C

- `rea.save 0.1.0` e `Rea.Persistence` (SQLite WAL, transações, SHA-256 por revisão, migração `1→2` com backup, recuperação explícita), fora do Game Core;
- Microsoft.Data.Sqlite `10.0.16` (SQLite `3.54.0`), sem alertas e sem supressões; `11.0.1` não adotada (SQLite `3.53.4`);
- continuidade byte a byte em todos os cortes; XP e nível `BigInteger` exatos; interrupções com morte real do processo (`58` verificações);
- testes C# `147` + `38`, `147/147` verificações independentes, build reproduzível, toolkit `218`;
- corrigidos: byte perdido ao regravar um save e falha de codificação da `ci.py`. Sem dados do PW, B4, P6 ou push. [Registro](history/LOT-039-CONSOLIDATION.md).

## v0.1.51-lot038 — B2: regras sintéticas 0.0.1-B e subcheckpoint corretivo

- corrigido: inteiros lidos do texto JSON no C# (`ExactInteger`) e no validador Python (`exact_number`), sem arredondamento; 13 fixtures `0.1.0` novas, as 25 anteriores inalteradas;
- `game/tools/contained.py` revisado: encerramento sempre comprovado, falha de leitura bloqueia, saída em bytes com teto, job + supervisor conferidos contra 512 MiB; 14 testes;
- B2: personagem, criatura, atributos, vida/energia, alvo, habilidades, dano, defesa, itens, equipamento, XP e nível sem teto (`BigInteger`, `Int64` verificado); fórmulas plugáveis `rea.synthetic.basic 1.0.0` (`EXPERIMENTAL`);
- contratos `rea.scenario`/`rea.result` `0.2.0`, com `0.1.0` preservado; estado determinístico retomável para B3/B4 (não implementados);
- `147` testes C#, `112/112` verificações independentes, build reproduzível; toolkit `218` testes sem alteração;
- GameLattice reavaliado (GOV-005): não adotado. Sem dados do PW, B3/B4, P6 ou push. [Registro](history/LOT-038-CONSOLIDATION.md).

## v0.1.50-lot037 — B1: fundação experimental 0.0.1-A

- novo diretório [`game/`](game/README.md): Game Core mínimo em C#/.NET 10, contratos `rea.scenario`/`rea.result` `0.1.0`, executável headless, `36` testes, fixtures sintéticas e CI local;
- validação independente dos contratos com `jsonschema` (`34/34`); determinismo entre processos e build reproduzível;
- .NET SDK `10.0.405` oficial, verificado por SHA-512 e assinatura, em pasta isolada;
- pesquisa GOV-005 registrada; nenhuma dependência de produção; GameLattice reservado para reavaliação no B2;
- `NU1903` reproduzido e resolvido para o futuro B3 (`Microsoft.Data.Sqlite >= 10.0.16`), sem supressão de alertas;
- sem dados do PW, B2, P6, alteração do toolkit ou push. [Registro](history/LOT-037-CONSOLIDATION.md).

## v0.1.49-lot036 — Frente A1: seleção do recorte inicial

- resolvidas pelo proprietário as pendências do LOTE-035: AC01, AC05, AC11, SKIP, AC10; voo/natação adiados na `0.0.1` e preservados na `0.1.0`; cenário Cidade das Espadas / Estalagem Pengcheng com Guerreiro humano `APPROVED`;
- A1 executado somente leitura, sob job Econômico medido (pico `20,27 MiB`); 11/11 hashes privados inalterados;
- criatura `original_id 16` e arma `original_id 19` selecionadas como `HYPOTHESIS`; habilidade `PENDING`; lacunas T4, F3 e H1 registradas;
- AC10: a rota direta controlada atende em parte; não substitui o contrato do TK-01;
- roadmap: dependências de terreno, atributos de classe, habilidades e fórmulas de combate; lote A1-R; condições do B1;
- sem nova extração, P6, ferramenta externa ou processamento real pelo TK-01.

## v0.1.48-lot035 — Decisões D35, roadmap do jogo e gates

- formalizadas as decisões [D35-01–D35-07](decisions/LOT-035-DECISIONS.md) (`APPROVED`): `0.0.1` demonstração jogável, `0.1.0` primeira versão jogável oficial, frentes paralelas, recorte inicial do PW Reference, TK-AC essenciais, ferramentas externas isoladas sem GPL, adiamentos e rota direta controlada;
- emendas anexadas às DEC-026 e DEC-027, preservando os textos anteriores; critérios C6/C2 do TK-03 atualizados; TK-03 segue `PARTIAL`;
- [roadmap e gates](governance/roadmap/ROADMAP-AND-GATES.md) com recorte inicial, antecipação da `0.0.1` e lotes A1–A6/B1–B6 (`PROPOSED`);
- divergências da D35-04 (AC01, AC05, AC11, SKIP) e voo/água na `0.1.0` registradas como `PENDING`;
- sem implementação, extração, P6, processamento real pelo TK-01 ou execução de ferramentas externas.

## v0.1.47-lot034-r3 — Bloqueadores críticos do TK-01

- falha na consulta de RAM interrompe a execução; encerramento de processos verificado e comprovado;
- job-âncora removido: o worker nasce dentro do job da onda e o coordenador tem job próprio, sem arrastar subprocessos alheios;
- coordenador e workers contidos sob interpretador base ou venv, ou execução bloqueada;
- coordenador e workers somados dentro do perfil (onda aninhada no job do coordenador);
- P05–P07 registrados no [backlog](governance/toolkit/TK-01-BACKLOG.md), sem implementação;
- Batch Processor `0.3.0`, toolkit `0.2.0`; suíte com `218` testes, `0 FAIL`, `4 SKIP`; sem autorização para processamento real.

## v0.1.46-lot034-r2 — Contenção do TK-01, versões e verificação do R1

- workers do TK-01 contidos antes do trabalho, sob interpretador base ou venv; contenção não comprovada bloqueia a execução;
- perfil Econômico formalizado, com teto de processos e pisos de RAM livre; abaixo de 2.048 MiB livres a onda não inicia;
- versões incrementadas nos componentes alterados e incluídas na identidade do cache; contratos e schemas seguem `0.1`;
- `test_tk14.py` (suíte: `203` testes, `0 FAIL`, `4 SKIP`); errata anexada ao registro do R1.

## v0.1.45-lot034-r1 — Correção da validação de schemas

- interpretador único `toolkit/validation/schema_check.py` usado pelos nove validadores de catálogo; leitura, validação e serialização JSON rejeitam não finitos; o conversor recusa classificação fora do contrato em 13 catálogos;
- `test_tk13.py` (suíte: `185` testes, `0 FAIL`, `4 SKIP`); validação independente reexecutada com `11/11` sobreposições e nenhuma divergência sem explicação;
- sem alteração de schemas, inventário, fórmulas ou coordenador TK-01.

## v0.1.44-lot034 — Validação independente dos schemas

- registro do LOTE-034 (`EXECUTED / DEFECTS_IDENTIFIED / VERIFIED_WITH_CAVEATS`) e plano corretivo LOTE-034-R1 (`PLANNED`);
- C8 executado com ressalvas; nenhuma alteração de schemas, código funcional, inventário ou fórmulas.

## v0.1.43-lot033 — Pesquisa de ferramentas existentes

- matriz com 34 ferramentas e validadores, cobertura de E01–E12 e das fontes pendentes, e preparação do LOTE-034;
- nenhum download, instalação, execução, extração ou alteração de código funcional.

## v0.1.42-lot032-r1 — Revisão final dos critérios de encerramento do TK-03

- C1, C4, C5, C6 e C8 ajustados; C1–C9 registrados como `APPROVED`;
- cabeçalho do `PROJECT_STATUS.md` atualizado e dois caminhos locais omitidos, sem reescrever o histórico Git;
- sem alteração de código funcional, schemas, fórmulas ou inventário.

## v0.1.41-lot032 — Metodologia de encerramento do TK-03 e reaproveitamento de ferramentas

- registradas `GOV-004` (metodologia híbrida) e `GOV-005` (pesquisa prévia obrigatória de ferramentas), incluídas em `AGENTS.md`;
- critérios de encerramento do TK-03 (`PROPOSED`), dependências P6 e próximos lotes (`PLANNED`); estado, roadmap e implementação atualizados por adendo;
- sem alteração de código do toolkit, schemas, fórmulas (`111`) ou inventário (`60.354`).

## v0.1.40-lot031 — TK-03-E12: extração e conversão estrutural dos arquivos de domínio (`domain.data`, `domain.sev`)

- layouts inferidos empiricamente dos bytes autorizados (`gs` não tem carregador) e implementados `domains.py` (`0.1.0`), `domain-data-catalog-0.1.json`, `domain-sev-catalog-0.1.json`, suporte `domain_data_catalog`/`domain_sev_catalog` em `data_converter.py` (`0.11.0`) e `test_tk12.py` (suíte total em `166` testes: `162 PASS, 0 FAIL, 4 SKIP`);
- aprovadas `P0..P5` nas duas fontes: `44` e `51` registros, `EOF` exato e reconstruções `A`/`B` sem diferenças; significados e relações `NOT_DECODED`, `P6` não autorizado;
- atualizado o inventário privado acumulado de `60.259` para `60.354` (`+95` registros serializados), preservando as `111` fórmulas oficiais (`63` asserções).

## v0.1.39-lot030-r1 — Revisão definitiva da estabilização do TK-01

- cancelamento aceito antes da confirmação passa a prevalecer (`CANCELLED`, sem cache nem saída), inclusive em operações sem ponto seguro, falha do worker ou queda do coordenador;
- coordenador anterior ao LOTE-030 com o lock aberto deixa de ter tarefas recuperadas (Windows); sanitização ampliada, inclusive nas mensagens da CLI;
- `161` testes (`157 PASS, 0 FAIL, 4 SKIP`) e TK-01 repetido `5` vezes; fórmulas e inventário inalterados; `v0.1.38-lot030` preservada sem estas correções.

## v0.1.38-lot030 — Estabilização corretiva do TK-01 (processador em lote)

- corrigidos: status ou nova instância alterando tarefas ativas; pausa, cancelamento e STOP entre processos; worker órfão após encerramento do coordenador; causa de falha perdida; e aceitação de saída não verificada;
- `batch-resume --id` passa a recuperar tarefas `FAILED`, sem retentativa automática; erros do processador na CLI saem como JSON;
- adicionado `test_tk01_control.py` (suíte total em `151` testes: `147 PASS, 0 FAIL, 4 SKIP`) e removidas esperas fixas de `test_tk01.py`; fórmulas e inventário inalterados; gatilho da falha intermitente do LOTE-029 segue `UNVERIFIED`.
## v0.1.37-lot029 — TK-03-E11: extração e conversão estrutural de Regiões e Territórios (`precinct.sev` v6, `region.sev` v5)

- recuperados estaticamente em `gs` os dois layouts e implementados `territories.py` (`0.1.0`), `precinct-catalog-0.1.json`, `region-catalog-0.1.json`, suporte `precinct_catalog`/`region_catalog` em `data_converter.py` (`0.10.0`) e `test_tk11.py` (suíte total em `136` testes: `132 PASS, 0 FAIL, 4 SKIP`);
- aprovadas `P0..P5` nas duas fontes: `365` recintos, `67` regiões e `31` caixas de transporte, `EOF` exato e reconstruções `A`/`B` sem diferenças; `P6` apenas planejado;
- atualizado o inventário privado acumulado de `59.796` para `60.259` (`+463`), preservando as `111` fórmulas oficiais (`63` asserções).

## v0.1.36-lot028 — TK-03-E10: extração e conversão estrutural de Trajetórias (`path.sev` v1)

- recuperado estaticamente em `gs` o layout `v1` e implementados `paths.py` (`0.1.0`), `path-catalog-0.1.json`, suporte `path_catalog` em `data_converter.py` (`0.9.0`) e `test_tk10.py` (suíte total em `131` testes: `127 PASS, 0 FAIL, 4 SKIP`);
- aprovadas `P0..P5`: `227` trajetórias, `EOF` exato, piloto A/B sem divergências e reconstruções `A`/`B` de `200.384` B sem diferenças; `P6` apenas planejado;
- atualizado o inventário privado acumulado de `59.569` para `59.796` (`+227`), preservando as `111` fórmulas oficiais (`63` asserções).

## v0.1.35-lot027 — TK-03-E09: extração e conversão estrutural de Extra Drops (`extra_drops.sev` v1)

- recuperado estaticamente em `gs` o layout `v1` e implementados `extradrops.py` (`0.1.0`), `extra-drops-catalog-0.1.json`, suporte `extra_drops_catalog` em `data_converter.py` (`0.8.0`) e `test_tk09.py` (suíte total em `126` testes: `122 PASS, 0 FAIL, 4 SKIP`);
- aprovadas `P0..P5`: `15` tabelas, `1.034` entradas preenchidas, `EOF` exato, piloto A/B sem divergências e reconstruções `A`/`B` de `39.352` B sem diferenças;
- atualizado o inventário privado acumulado de `58.520` para `59.569` (`+1.049`), preservando as `111` fórmulas oficiais (`63` asserções).

## v0.1.34-lot026 — TK-03-E08: extração e conversão estrutural de Missions (`tasks.data` v55)

- implementados `tasks.py` (`0.1.0`), `tasks-catalog-0.1.json`, suporte `tasks_catalog` em `data_converter.py` (`0.7.0`) e `test_tk08.py` (`+5` métodos `unittest`, suíte total em `121` testes: `117 PASS, 0 FAIL, 4 SKIP`);
- aprovadas sequencialmente `E08-P2` (`7.993` segmentos, cobertura `100,0%`, `EOF` exato, `0` resíduos), `E08-P3`/`E08-P4` (piloto A/B de `10` raízes / `40` registros com `0` divergências em `9` dimensões) e `E08-P5` (`7.992` registros estruturais convertidos e reconstruções `A` e `B` de `20.784.995` B com `0` diferenças e SHA-256 `2c37bd5a...`);
- classificado `TK-03-E08` como `PARTIAL / PRIVATE_STRUCTURAL_TASKS_V55_EXTRACTION_AND_CONVERSION_VALIDATED` (`V01 PASS`, `V02 PASS`, `V03 EVIDENCE_ONLY`, `V04 PARTIAL`, `V05..V09 NOT_TESTED`, `V10 PASS`; `E08-P6` em `PLANNED / NOT_AUTHORIZED_TO_IMPLEMENT`);
- atualizado o inventário privado acumulado de `50.528` para `58.520` (`+7.992`: `2.817` raízes + `5.175` subnós), preservando as `111` fórmulas oficiais (`63` asserções).

## v0.1.33-lot025 — TK-03-E07: especificação estática, extração e conversão estrutural AI Policy v0

- recuperada estaticamente em `gs` (`policy.cpp`) a especificação `v0` de `aipolicy.data` e implementados `aipolicy.py` (`0.1.0`), `aipolicy-catalog-0.1.json`, suporte `aipolicy_catalog` em `data_converter.py` (`0.6.0`) e `test_tk07.py` (`+5` métodos `unittest`, suíte total em `116` testes);
- aprovadas sequencialmente `E07-P2` (`3.377` segmentos, cobertura `100,0%`, `EOF` exato, `0` resíduos), `E07-P3`/`E07-P4` (piloto A/B de `10` políticas-raiz / `201` registros com `0` divergências em `9` dimensões) e `E07-P5` (`3.376` registros estruturais convertidos e reconstruções `A` e `B` de `231.898` B com `0` diferenças e SHA-256 `e4a0d4ea...`);
- classificado `TK-03-E07` como `PARTIAL / PRIVATE_STRUCTURAL_AIPOLICY_EXTRACTION_AND_CONVERSION_VALIDATED` (`V01 PASS`, `V02 PASS`, `V03 EVIDENCE_ONLY`, `V04 PARTIAL`, `V05..V09 NOT_TESTED`, `V10 PASS`; `E07-P6` em `PLANNED / NOT_AUTHORIZED_TO_IMPLEMENT`);
- atualizado o inventário privado acumulado de `47.152` para `50.528` (`+3.376`: `293` políticas-raiz + `3.083` registros subordinados, sem duplicar os `1.153` nós de condição embutidos), preservando as `111` fórmulas oficiais (`63` asserções).

## v0.1.32-lot024 — TK-03-E06: atualização oficial do toolkit e extração/conversão estrutural NPCGen v10

- revisado e aprovado `E06-P1` complementar (`npcgen.py` `0.2.0`, `npcgen-catalog-0.1.json`, `data_converter.py` `0.5.0`, `test_tk06.py`) preservando compatibilidade retroativa da API `0.1`, preservação bit a bit IEEE-754 `float32`, flags `uint8`, `szName[128]` (`encoding = UNKNOWN`), campos descartados por `gs` e reconstrução `B` por IR convertida + store binário associado;
- aprovadas sequencialmente `E06-P2` (revalidação estrutural), `E06-P3` (Piloto A de `10` registros), `E06-P4` (Piloto B independente, `0` divergências em `9` dimensões) e `E06-P5` (`37.597` segmentos / `37.596` registros estruturais convertidos, `100,0%` cobertura, `0` resíduos, dupla reconstrução `A` e `B` de `2.217.119` B com `0` diferenças e SHA-256 `4217fc2e...`);
- classificado `TK-03-E06` como `PARTIAL / PRIVATE_STRUCTURAL_NPCGEN_EXTRACTION_AND_CONVERSION_VALIDATED`, preservando os estados históricos anteriores, `V01..V10` (`V01 PASS`, `V02 PASS`, `V03 EVIDENCE_ONLY`, `V04 PARTIAL`, `V05..V09 NOT_TESTED`, `V10 PASS`) e `E06-P6` em `PLANNED / NOT_AUTHORIZED_TO_IMPLEMENT`;
- atualizado o inventário privado acumulado de `9.556` para `47.152` (`+37.596` registros estruturais individuais de `E06`), preservando as `111` fórmulas oficiais (`63` asserções) e todos os documentos históricos de `R1` e `LOTE-023`.

## v0.1.31-lot023 — TK-03-E06-R1: recuperação estrutural e validação empírica NPCGen v10

- consolidados `TK-03-E06-R1-A`, `R1-B00..B06` (`CNPCGenMan::Load` em `gs`) e `R1-V` (`PASS_EXACT_EOF` em `npcgen.data` v10);
- validados empiricamente por dois validadores independentes `37.597` segmentos (`37.596` registros estruturais, `G = 16.708`, `R = 4.067`, cobertura `100,0%`, `0` lacunas/sobreposições/bytes residuais) e reconstrução byte-a-byte de `2.217.119` B (`SHA-256 4217fc2e...`);
- preservado historicamente `TK-03-E06 / BLOCKED / INDIVIDUAL_SEGMENTATION_UNVERIFIED` e atualizado estado para `TK-03-E06 / READY_FOR_P2_REVALIDATION` (`R1-C`/`R1-D` dispensadas para o escopo estrutural atual; `E06` não concluído; `P2..P5` em `PLANNED / NOT_AUTHORIZED_TO_IMPLEMENT`);
- preservados o inventário oficial (`9.556`), as fórmulas oficiais (`111`), o encoding `szName` (`UNKNOWN`) e as referências externas (`NOT_DECODED`).

## v0.1.30-lot022 — TK-03-E06: checkpoint NPCGen bloqueado

- consolidado o resultado de E06 sem alegar conversão individual: identidade e
  cabeçalho comprovados, regiões posteriores opacas e P3–P5 não iniciados;
- documentado o plano R1 não autorizativo, priorizando a recuperação de
  evidências sanitizadas antes de qualquer nova fonte ou investigação estática;
- preservados o checkpoint privado, V01–V10, fórmulas, lacunas e referências
  `NOT_DECODED`.

## Unreleased — TK-03-E06: NPCGen

- formalizado o contrato estrutural de NPCGen, com fixture sintética, schema,
  conversor e rejeições para layout ambíguo, preservando regiões opacas;
- confirmados exclusivamente identidade e cabeçalho v10 da fonte privada
  autorizada; P3–P5 não foram iniciados por falta de segmentação individual
  comprovada;
- preservado o bloqueio, referências `NOT_DECODED` e ausência de dados
  proprietários no repositório.

## v0.1.29-lot021 — TK-03-E05: catálogo Premium

- Adicionado conversor estrutural privado para o catálogo premium autorizado,
  com reconstrução byte a byte, validação independente e sem publicação de
  dados proprietários.

## 0.1.27-lot019 — Receitas e conversão privada seletiva

- executada localmente a extração/conversão privada seletiva das listas lógicas `67`–`69` de receitas: `16` tipos principais, `55` subtipos e `1.879` receitas, com piloto A/B determinístico e expansão condicionada;
- preservados slots de produtos e ingredientes, valores zero, referências privadas opacas e a classificação `NOT_DECODED` para destinos sem namespace comprovado;
- V05 de fabricação permanece `NOT_TESTED`; nenhuma regra de probabilidade, fabricação, economia, servidor ou fidelidade foi inferida;
- criado somente o plano preliminar não autorizativo E04; nenhuma fonte privada foi incorporada ao repositório.
- recuperada a suíte completa em sessão temporária persistente: 80 testes, 75 aprovados, 0 falhas e 5 skips justificados; os controles ativos agora aguardam a thread terminar antes da limpeza, sem alterar o perfil Econômico.

## 0.1.26-lot018 — Addons e conversão privada seletiva

- consolidada a extração/conversão privada da lista lógica 0 de `elements.data`: 1.649 addons de 84 B, piloto A/B determinístico e expansão sem duplicar a contagem do piloto;
- preservada a correção da hipótese de `+0x48`: três palavras brutas permanecem sem semântica, unidade, tipo ou cardinalidade inferidos;
- consolidada a lacuna `NOT_DECODED` de referências entre equipamentos e addons, backlog de investigação futura e plano E03 estritamente não autorizativo;
- preservados dados proprietários, IRs privadas, caches, logs, credenciais, fórmulas oficiais/experimentais e as limitações V03–V10.

## v0.1.28-lot020 — TK-03-E04: criaturas

- consolidada extração/conversão estrutural privada de 99 tipos e 2.550
  definições de criaturas, com piloto A/B determinístico e limitações preservadas;
- registrado backlog de referências de criaturas e plano E05 não autorizativo;
- preservadas relações `NOT_DECODED`, lacunas funcionais e exclusão de dados privados.

## Unreleased — TK-03-E04

- ampliados seletivamente TK-04 e TK-03 para `MONSTER_TYPE` e
  `MONSTER_ESSENCE`, com piloto A/B e expansão privada de 2.649 registros;
- preservados campos de offsets comprovados, registros opacos, hash de fonte e
  relação tipo-definição como `NOT_DECODED`;
- adicionados schemas, fixtures sintéticas, matriz de aceite, manifesto,
  checkpoint e plano não autorizativo de E05, sem abrir `gshop.data`.

## Unreleased — TK-03-E02

- executada localmente a extração e conversão privada seletiva de 1.649 addons da lista lógica 0, com hash de fonte, piloto determinístico e expansão condicionada preservados;
- corrigida antes da consolidação a interpretação indevida de uma palavra estrutural como contagem; três palavras agora permanecem opacas e sem semântica inferida;
- preservado `NOT_DECODED` para referências estáticas de equipamentos, pois as IRs E01 não comprovam uma posição de origem; criado somente o plano não autorizativo E03.

## 0.1.25-lot017 — TK-04 e conversão privada de equipamentos

- consolidada a implementação parcial do TK-04 para extração seletiva, somente leitura e com procedência verificável de armas, armaduras e acessórios da variante autorizada de `elements.data`;
- preservados exclusivamente fora do Git 3.086 registros opacos e suas referências verificáveis; lista 0/addons, PCK e demais categorias continuam fora do escopo;
- reconciliado o estado atual de TK-03-E01: piloto determinístico de 30 registros e expansão privada concluídos, sem promover campos desconhecidos ou declarar fidelidade funcional;
- registrados plano preliminar não autorizativo de TK-03-E02, matriz de aceite, schema sanitizado, checkpoint e limitações V04/V06–V09.

## Unreleased — LOTE-016 / TK-03-E01

- consolidados schemas sintéticos `item_common`, `weapon`, `armor` e `accessory`, preservando IDs, índices, procedência e desconhecidos sem inferência de propriedades;
- mantido o piloto privado bloqueado, pois a IR atual não contém registros individuais de equipamentos;
- preparado, sem implementar, o plano mínimo do TK-04 para extração estruturada seletiva e retomada de TK-03-E01.

## Unreleased — LOTE-015 / TK-03

- consolidado o Data Converter inicial como `PARTIAL / PRIVATE_SUBSETS_CONVERTED / LIMITATIONS_PRESERVED`, com segurança P0-R1/R2 e conversão privada controlada de 150 valores de experiência e 8 configurações de classes, sem publicar fontes, extratos ou valores;
- preservados os níveis de validação, a promoção bloqueada, os quatro skips justificados, integração sintética com Batch/Validator e todas as limitações de fidelidade;
- preparado, sem implementar, o plano de expansão para itens, equipamentos, atributos e receitas.

## Unreleased — TK-03 initial

- implementado Data Converter inicial apenas para fixtures JSON-IR sintéticas de experiência e configurações de classes, preservando IDs, desconhecidos, classificações, limitações, procedência e ordenação canônica;
- TK-03-P0 demonstrou allow-list exata, leitura por descritor/hash, proteção contra travessia/junction e trava agregada Econômica, mas manteve symlink real como `UNVERIFIED`; por isso nenhuma IR privada condicional foi aberta ou convertida;
- integrado ao worker/caching/checkpoints existentes de TK-01 e aos relatórios de TK-02, sem agendador paralelo, fonte original, VM, Docker ou etapa posterior.

## Unreleased — TK-02

- implementado e validado localmente o Resource Validator sintético: contratos/schema 0.1, registro de validadores, 16 políticas de categoria, V01–V10, divergências, procedência, elegibilidade de promoção e relatórios estruturados;
- integrada a validação ao worker existente do TK-01, preservando fila SQLite/WAL, cache incremental, checkpoints, cancelamento, limites do Windows Job Object, lock de workspace e publicação atômica; não foi criado agendador paralelo;
- preservado o bloqueio de promoção automática para evidência `EXPERIMENTAL`, validações obrigatórias ausentes e evidência contraditória; V06–V09 são contratos extensíveis, não validação especializada nem fidelidade ao Perfect World;
- corrigida a normalização de caminhos de workers paralelos sob notação Windows estendida e a comparação decimal explícita de tolerância em V05; nenhuma fonte não sintética, VM, Docker, GATE ou etapa TK-03+ foi iniciada.

## Unreleased — TK-01

- implementado e validado localmente o Batch Processor sintético: SQLite/WAL, fila, dependências, scheduler, workers, cache, invalidação seletiva, checkpoints, recuperação explícita, escrita atômica e CLI;
- comprovados em fixtures sintéticas os limites agregados de CPU/memória por Windows Job Object, concorrência e timeout; indisponibilidade de enforcement bloqueia a onda afetada;
- preservada a limitação de links/reparse points reais sem privilégio para criar a fixture, com rejeição conservadora implementada; nenhum material proprietário, Docker, VM ou fase posterior foi iniciada.

## Unreleased — 0.1.20-lot012

- consolidada a fundação local TK-00/R1: runtime privado Python 3.13.17 recuperado sem publicar caminho pessoal, contratos/schemas 0.x, proteção de caminhos, IR, hashes, estados, perfis somente declarativos, CLI, fixtures e tutorial humano validado;
- ampliada a validação para 8 testes aprovados e um teste de redirecionamento de diretório explicitamente pulado por falta de privilégio de symlink; corrupção, hash malformado, caminho relativo/travessia e auto-dependência foram cobertos sem antecipar TK-01;
- preservada a demonstração determinística com SHA-256 `65910984699bfe8b5cebaef4f7c8c303add9098bc54bbb9e2174599785c9a8dd`, a matriz dos 15 critérios e todas as limitações; limites efetivos continuam pendentes;
- preparado, sem implementar, o plano TK-01 para Batch Processor, com decisões humanas de persistência, enforcement de recursos, recuperação e concorrência.

## 0.1.19-lot011 — 12/12/2026

- planejada a arquitetura contextual do Toolkit de Conversão, com dez discussões Opção D, contratos, IR, cache, validação, interface, executores, 14 módulos, dependências, roadmap TK-00–TK-13, 15 critérios e maturidade;
- preservado que nenhum módulo, TK-00, VM, S2/S3, PW Reference, gate ou REA foi iniciado; a fonte é contextual e não substitui mensagens históricas literais.

## 0.1.18-lot010 — 12/12/2026

- consolidado sanitizadamente o encerramento parcial do `LAB-007` (`L07-01`–`L07-10`, complementos, IRs, extratores, oráculos, fixtures, testes, manifestos, checkpoints e evidências) por referência ao índice criptográfico privado de `257` artefatos, sem incorporar materiais proprietários brutos;
- adicionadas matriz das dez dimensões de cobertura/fidelidade, inventário de ferramentas relacionado aos `14` módulos do Conversion Toolkit, lacunas/dependências, plano S2/S3 otimizado, prontidão e checkpoint, mantendo todas as dimensões sem comparação com um PW Reference implementado; temporalidade e animações foram reconciliadas como dimensões distintas do LOTE-009;
- preservados `SRV-13` como `PARTIAL`, `libtask.so` como fronteira técnica distinta e `PW-H03` como `HYPOTHESIS`; as `111` fórmulas oficiais e nove expressões `EXPERIMENTAL` permanecem inalteradas;
- registrados `REQ-REA-FUTURE-RECONNECT-001`, `REQ-REA-FUTURE-EXIT-001` e `REQ-REA-FUTURE-BACKGROUND-001` como propostas futuras solicitadas pelo proprietário; `Alt+F4` permanece proposta complementar, não solicitação explícita;
- consolidada como proposta a regra que reserva `docs/instructions/` a tutoriais humanos, mantendo registros técnicos nos laboratórios; nenhum toolkit, VM, S2/S3, PW Reference, gate ou desenvolvimento REA foi iniciado.

## 0.1.17-lot009 — 10/12/2026

- consolidado `SRC-015`, fonte contextual alternativa com 9/9 subdivisões Opção D, fonte integral preservada com hash e matriz de rastreabilidade, sem alegar recuperação literal de mensagens;
- atualizadas DEC-024 a DEC-030 para PW Reference, fidelidade multidimensional, LAB-007 supervisionado, Toolkit de conversão proposto, escopo 0.0.1/0.1.0, QA e roadmap por gates;
- corrigida a sequência documental para `LOTE-009 → LAB-007 → conversores → PW Reference → GATE-001 → 0.0.1 → GATE-002 → 0.1.0 → GATE-003`, preservando aprovação humana em cada gate;
- mantidas 111 fórmulas oficiais; nove expressões recuperadas foram catalogadas como experimentais, e nenhuma ferramenta, conversor, laboratório ou versão do jogo foi iniciada.

## 0.1.16-lot008 — 10/12/2026

- consolidados `SRC-013` (45 mensagens de ramo alternativo explicitamente autorizado) e `SRC-014` (reconfirmação posterior de oito requisitos), sem atribuir à reconfirmação identificadores históricos inexistentes;
- adicionadas as 18 subdivisões aprovadas de criação/personalização e fabricação, com fontes sanitizadas, matriz, comparação de ramos, markup e expressões candidatas preservados;
- registradas reconciliações em DEC-004, DEC-009 e DEC-024–DEC-030: Investigador como proposta futura, aprendizado interclasse condicionado, editores acessíveis a IAs externas, processamento local/lotes/checkpoints e simulações reproduzíveis;
- mantidos 111 fórmulas existentes; 2.492 expressões candidatas e 38 SVGs permanecem inventariados, sem promoção a fórmula, asset ou implementação executável.

## 0.1.15-lot007 — 10/12/2026

- consolidado `SRC-012` / `LOT-007`: 110 mensagens canônicas sanitizadas e a matriz rastreável das 36 subdivisões `APPROVED` pela Opção D;
- atualizada `DEC-022` de `1/9` para `9/9` subdivisões recuperadas, preservando o estado histórico LOTE-006 e a restrição de não divulgação de descobertas novas pelos bots;
- adicionados requisitos aprovados para recompensas diárias, mapa/navegação e inteligência dos NPCs, incluindo atividade legítima para recompensa, universos offline/online separados, restrições de locomoção em masmorras, comercialização de informação e ausência de IA generativa integrada ao jogo;
- preservado markup textual recuperado; imagens/assets, código independente, simuladores e mockups executáveis continuam indisponíveis e não são apresentados como implementações.

## 0.1.14-lot006 — 08/12/2026

- consolidado `SRC-011` (`LOTE-006`) com o catálogo sanitizado e manifesto de `LAB-006A`, `LAB-006B`, `LAB-006C`, `LAB-006D01`–`LAB-006D13`, `LAB-006E` e `LAB-006E-S1` (`governance/labs/LAB-006/LAB-006-CONSOLIDATION-CATALOG.md` e `LAB-006-MANIFEST.json`), preservando integralmente os registros históricos `D01`–`D13` no laboratório privado;
- consolidado o estado dos bloqueadores P0: `VAL-P0-01` (`LIVE_VALIDATED_PARTIAL`), `VAL-P0-02` (`OFFLINE_RESOLVED` — `1.874/1.875` `.gfx` parseados, `1.846` únicos, `18` tipos sendo `4` desconhecidos, sem declarar fidelidade visual) e `VAL-P0-03` (`PARTIALLY_RESOLVED` — `8.192 × 11.264 m`, `88` setores, `352` tiles, `6` marcos `M1`–`M6`, offsets `4000/5500` mantidos como `HYPOTHESIS`);
- registradas todas as reconciliações (`REC-01`–`REC-17`), incluindo `List 77` (`150/150` valores, platô armazenado `1.750.000.000` em `L104–150` diferenciado do comportamento efetivo), `REC-17` (ausência de auto-route por clique no minimapa/mapa no PW 1.2.6; minimapa preservado como evolução do REA e mapa mundial como `PROPOSAL`) e a ressalva de governança da Sessão S1 (`12:45:28–13:30:04`, `44m36s`, sem evidência de checkpoint intermediário aos 20 minutos);
- atualizadas `DEC-025` (arquitetura tecnológica consolidada), `DEC-026` e `DEC-027` (metodologia revisada de 10 etapas, `PW Reference` antes da transformação em REA, `0.0.1` suspensa), `DEC-009` (**`9/9` subdivisões aprovadas pela Opção D**, incluindo Subdivisão 8 Desempenho/Otimização e Subdivisão 9 Integração com REA Studio, mantendo metas/frequências/mockups como `EXPERIMENTAL`), `DEC-022` (metodologia híbrida Opção D aprovada e **`1/9` subdivisões narrativas aprovadas**: Subdivisão 1 Origem do mundo `APPROVED` Opção D, Subdivisão 2 `EM DISCUSSÃO`, `3`–`9` `PENDENTE`, preservando integralmente a sugestão do usuário e mantendo nomes de eras/capítulos como conceituais) e `DEC-014` (vínculo narrativo com missões principais);
- verificada em fonte primária a `REC-11` (`PW-F12` reparo e `PW-F13` venda NPC presentes em `PROTO-04`/`PROTO-04B`; `PW-F14` compra NPC ausente em ambos) e registradas separadamente as `190` evidências históricas do `D13` e as `26` evidências da Sessão `S1` (`0` sobreposição por caminho normalizado → `216` caminhos distintos normalizados, sem declarar `216` conteúdos únicos por SHA-256);
- registrados sem criação de `DEC-033+` arbitrários: Especializações e Contratos (`9` subdivisões), REA Bot Learning, Sistema de Títulos Personalizados (preservando `Ansioso em finalizações` e `Humilde`) e Backlog Conceitual de Discussões Futuras;
- consolidada a preparação técnica do `LAB-007` (`L07-01`–`L07-10`, candidata de região piloto Cidade das Espadas / Estalagem Pengcheng) sem iniciar `LAB-007`, conversores definitivos ou `0.0.1`; zero binários, bancos, credenciais, dados pessoais ou capturas brutas incluídos.

## 0.1.13-lot005 — 07/12/2026

- consolidado `SRC-010` com catálogo sanitizado de `PROTO-01`, `PROTO-01C`, `PROTO-02` e `PROTO-03`, incluindo o complemento de encerramento C#/.NET; código, bancos, executáveis, logs, capturas e ativos permanecem fora do repositório;
- registrada a recomendação técnica pós-protótipos para a arquitetura aprovada pela `DEC-025`, mantendo C#/.NET, Godot 4, SQLite WAL e scripts/oráculos como componentes `RECOMMENDED_TECHNICAL`, não como aprovação automática de produto ou fornecedor;
- registrada a convenção `ROUND_HALF_UP` usada nos ensaios de `FML-001` como `VALIDATED_PROTOTYPE`, preservando fórmula e coeficientes como `EXPERIMENTAL`;
- atualizada `DEC-032` para `APPROVED` por instrução explícita do responsável, sem inventar as subdivisões cujo texto original permanece em `GAP-028`; `DEC-031` e `GAP-027` foram re-auditadas sem nova fonte primária;
- atualizados índice, manifesto, checkpoints, lacunas e regras de validação; nenhuma implementação de `0.0.1` foi iniciada.

## 0.1.12-lot004 — 07/12/2026

- consolidados como `SRC-009` os relatórios sanitizados `LAB-005A` a `LAB-005G` e os três catálogos técnicos de referência do Perfect World 1.2.6 (`PW126-CATALOGO-FORMULAS.md`, `PW126-CATALOGO-GRAFICO.md`, `PW126-CATALOGO-UNIFICADO.md`), com hashes SHA-256 em `governance/labs/LAB_MANIFEST.json`;
- formalizado o registro de aprovação conceitual de `DEC-031` (`APPROVED` conceitual / `PARTIAL / AWAITING_PRIMARY_SOURCE`, lacuna `GAP-027` sem reconstrução por suposição das 9 subdivisões ausentes em `SRC-001`–`SRC-008`);
- registrado `DEC-032` (Sistema híbrido de construção, incluindo proposta inicial `DEC-032.1`) como `IN_DISCUSSION / PENDING` (não aprovada, lacuna `GAP-028`, sem alterar o vertical slice `DEC-027`);
- incorporado o planejamento consolidado (`LAB-005G`): matriz de reaproveitamento, arquitetura de 14 módulos, protótipos `PROTO-01`–`PROTO-03` (`TEC-01`–`TEC-12`) e plano `0.0.1`–`0.1.0`, separando decisões `APPROVED` de tecnologias `CANDIDATE / UNVALIDATED`;
- mantidos `SRV-13` como `PARTIAL_PROVEN` (`libtask.so` não extraída), `PW-H03` como hipótese pendente (`GAP-029`) e o registro explícito de verificação estática + sintética sem execução em runtime de binários originais;
- preservadas integralmente `DEC-001`–`DEC-030` e as `111` fórmulas em `mathematics/FORMULA_CATALOG.md`; nenhum binário, VMDK, banco real, credencial, dado pessoal ou ativo bruto foi incluído; nenhuma implementação ou `PROTO-01` foi iniciada.

## 0.1.11-lot003 — 06/12/2026

- consolidados como SRC-008 os registros LAB-001 a LAB-004D, com manifesto de hashes, relatórios, protótipos Python e evidências sanitizadas;
- excluídos da distribuição estados SQLite, fluxos brutos de executores, credenciais, binários e materiais do jogo;
- registradas em DEC-028 e DEC-029 evidências posteriores do coordenador local, adaptadores, painel e limites operacionais, sem alterar decisões aprovadas;
- mantidos OpenClaw como candidato opcional, Google Antigravity como candidato de integração e a automação Codex→MCP REA não interativa como `BLOCKED`;
- preservadas pendências: relatório LAB-001 ausente, retorno operacional do Claude, timeout Ollama e integrações não validadas;
- nenhuma ferramenta foi instalada, nenhum LAB-005 foi iniciado e nenhum material do Perfect World foi acessado.

## 0.1.10-lot002 — 04/12/2026

- registrada GOV-003 como `APPROVED` e integradas DEC-027 a DEC-030 como aprovações conceituais `PARTIAL` de SRC-007;
- complementada DEC-026 com prioridades, limites de licenciamento e inventário futuro do laboratório, sem acessar materiais restritos;
- preservadas 104 fórmulas existentes e adicionadas sete entradas de catálogo que contêm nove expressões experimentais distintas do LOTE-002;
- documentadas especificações, não reconstruções, dos laboratórios/protótipos de autonomia e release indisponíveis;
- nenhuma implementação do jogo, instalação de ferramenta, engenharia reversa, acesso ao laboratório ou novo ZIP foi iniciada.

Todas as mudanças relevantes da base documental devem ser registradas aqui. A versão segue semântica de documentação quando aplicável.

## [Unreleased] — 2026-12-25

- registrada `SRC-098` e consolidada GD55–GD100 como `APPROVED / NOT_IMPLEMENTED`, sem autorização de implementação, reclassificação, novo lote, tag ou push;
- aplicada a revisão expressa GD95: versão clássica remasterizada como único escopo atual; modalidade acelerada adiada por prazo indeterminado e sem compromisso;
- preservado que GD97 só contém P0–P4; roadmap, gates, ordem da próxima etapa e critérios existentes não foram reordenados ou ampliados;
- conciliadas GD98–GD100 como vocabulário complementar proposto, sem substituir estados, gates, versões ou evidências vigentes.

## [0.1.9-export01] — 2026-12-04

- identificada e processada localmente a conversa REA na exportação oficial do ChatGPT, sem incorporar o ZIP bruto ou conversas alheias;
- confirmadas escolhas/respostas formais de DEC-017–DEC-026 e GOV-001/GOV-002, preservando o painel pendente de Lote 4B como estado anterior à escolha;
- adicionadas 26 fórmulas `EXPERIMENTAL` de DEC-018–DEC-020 e catalogado markup disponível de gráficos, diagramas, controles, lógica interativa e referências visuais;
- criados scripts locais de inventário, sanitização, evidência por decisão e catálogo de artefatos;
- mantidos como lacunas anexos, ativos/licenças, dados-fonte, código independente e pesquisas; nenhum conteúdo bruto da exportação foi preparado para publicação.

## [0.1.8-lot04b] — 2026-12-03

- concluída a leitura incremental da proposta DEC-017 e da continuidade cronológica visível em SRC-005; a decisão foi registrada como `PENDING`/“Em discussão”, sem escolha formal do responsável;
- registrados os estados `PENDING` de DEC-018, DEC-019 e DEC-020 vistos no painel de acompanhamento, somente como metadados e sem alegar recuperação de conteúdo decisório;
- preservada e reconciliada a divergência com a alegação de aprovação em SRC-001: o texto anterior não foi apagado, mas não é tratado como confirmação até haver exportação sanitizada;
- ampliado o catálogo de 70 para 78 fórmulas `EXPERIMENTAL` e criado o laboratório independente de recuperação, `RECONSTRUCTED_PARTIAL`;
- atualizados manifesto, índice, fontes, checkpoints, auditorias, rastreabilidade, lacunas, referências visuais e validações para o Lote 4B;
- nenhum ZIP intermediário foi gerado; DEC-021–DEC-030 não receberam aprovação por esta alteração.

## [0.1.7-lot04a] — 2026-12-03

- recuperadas visualmente de SRC-005 a escolha e a resposta formal de aprovação da opção D para DEC-016 — profissões e fabricação;
- registrado o Lote 4A como checkpoint incremental, incluindo a presença de DEC-017 somente como proposta/em discussão, sem inferir escolha ou aprovação formal;
- ampliado o catálogo de 62 para 70 expressões `EXPERIMENTAL` e criado um laboratório independente de fabricação, classificado `RECONSTRUCTED_PARTIAL`;
- inventariados estados de Crafting Balance Lab, Profession Profit Lab, Professional Mastery Lab, Central de Profissões e Profession Studio;
- atualizados manifesto, índice, fontes, checkpoints, auditorias, rastreabilidade, lacunas e referências visuais;
- mantidas DEC-017–DEC-030 sem nova aprovação por este lote; nenhum asset externo ou código original foi incorporado.

## [0.1.6-lot03] — 2026-12-03

- recuperada diretamente de SRC-005 a resposta formal “Aprovada — Opção A” da DEC-010; o registro do Lote 2, que corretamente a mantinha `PENDING_EXPORT` naquele momento, foi preservado e recebeu uma nota posterior;
- recuperadas visualmente de SRC-005 as escolhas e respostas formais de aprovação da opção D para DEC-011, DEC-012, DEC-013, DEC-014 e DEC-015;
- criado o inventário do Lote 3, distinguindo mensagens/estados diretamente visíveis, mockups somente metadados, fórmulas experimentais e lacunas de exportação;
- ampliado o catálogo de 29 para 62 expressões `EXPERIMENTAL`, com FML-030 anexada como correção limitada de IP sem substituir FML-029;
- criados, como ferramentas independentes e `RECONSTRUCTED_PARTIAL`, quatro modelos locais: desempenho de agentes, streaming espacial 2D, ecossistema de criaturas e estabilidade econômica;
- atualizados manifesto, índice, inventário de fontes, checkpoints, auditorias, rastreabilidade, lacunas e referências visuais;
- mantidas DEC-027–DEC-030 como `PENDING`; nenhuma funcionalidade de jogo, asset externo ou código original foi incorporado.

## [0.1.5-lot02] — 2026-12-03

- recuperadas visualmente de SRC-005 as escolhas e respostas formais de aprovação de DEC-006 a DEC-009, além da escolha A de DEC-010;
- registrada explicitamente a resposta formal de DEC-010 como PENDING_EXPORT, sem inferi-la a partir da escolha ou do documento mestre;
- criado o inventário do Lote 2, com fórmulas, estados de laboratórios, mocks e referências visuais observáveis separados de código/ativos não recuperados;
- ampliado o catálogo de 9 para 29 expressões, todas EXPERIMENTAL, e criados testes aritméticos de transcrição adicionais;
- reconstruídos, como ferramentas independentes e RECONSTRUCTED_PARTIAL, laboratórios de equipamento, habilidades e recursos;
- corrigida a classificação de SRC-004: a página é acessível, mas expõe uma conversa relacionada de instruções e não a conversa cronológica do REA;
- preservados DEC-027–DEC-030 como PENDING e nenhuma funcionalidade de jogo foi implementada.

## [0.1.4-lot01] — 2026-12-03

- recuperadas visualmente de SRC-005 as mensagens iniciais, o cartão do documento mestre e as escolhas/respostas de aprovação de DEC-001 a DEC-005;
- criados o inventário por mensagem do Lote 1 e o checkpoint de retomada, mantendo cada registro como PARTIAL até existir exportação cronológica;
- vinculada evidência primária complementar a DEC-001–DEC-005 sem sobrescrever o texto de preservação mecânica de SRC-001;
- inventariados cinco componentes interativos observáveis e criada uma reconstrução documental independente, parcial e explicitamente não original do laboratório de expansão de espécies/classes;
- registradas novas lacunas para transcrições brutas, download histórico, limites/steps dos controles, código de componentes e referências visuais;
- validado o checkpoint e preparado `exports/REA-Perfect-World-Documentation-v0.1.4-lot01.zip`;
- preservados DEC-027–DEC-030 como PENDING e nenhuma funcionalidade de jogo foi implementada.

## [0.1.3-authenticated-recovery] — 2026-12-03

- registrada SRC-005, consulta autorizada da conversa original em sessão autenticada, distinta do link compartilhado que continua indisponível;
- verificada a navegação desde a mensagem inicial até a DEC-026 e observações posteriores, sem declarar uma exportação integral;
- atualizados DEC-024, DEC-025 e DEC-026 com conteúdo recuperado da fonte primária e limites explícitos de transcrição;
- catalogadas curvas adicionais de progressão e modelos experimentais de custo/tempo recuperados da DEC-025;
- transcritos os dados renderizados de `GRAPH-PROG-001` e a especificação visível de `SIM-PROG-001`, ambos sem alegar posse dos arquivos-fonte;
- gerado o checkpoint portátil `exports/REA-Perfect-World-Documentation-v0.1.3-authenticated-recovery.zip` após validação documental;
- mantidas as lacunas para mensagens brutas, anexos, código, imagens, licenças, benchmarks e demais artefatos.

## [0.1.2-recovery-audit] — 2026-12-02

- registrado SRC-004, o link compartilhado indicado como fonte primária da conversa original;
- auditadas duas leituras diretas do link, ambas com resposta HTTP 503 e sem conteúdo aproveitável do projeto;
- criada auditoria de acesso para distinguir indisponibilidade da fonte de ausência histórica de artefatos;
- a consolidação integral permanece bloqueada, sem alteração silenciosa de decisões ou fórmulas.

## [0.1.1-recovered] — 2026-12-02

- registradas as fontes acessíveis e as lacunas que impedem consolidação integral;
- preparada a estrutura de governança e rastreabilidade para o corpus recuperado;
- extraídas mecanicamente DEC-001–DEC-023 e registrados DEC-024–DEC-026 com os limites de evidência correspondentes;
- catalogadas quatro expressões matemáticas explicitamente recuperáveis;
- criado Knowledge Center local, automações de validação e exportação portátil local;
- mantido o documento mestre preexistente como fonte preservada, sem alegar que seja transcrição da conversa;
- nenhuma decisão pendente foi aprovada e nenhum conteúdo de jogo foi implementado.

## [0.1.0] — 2026-11-30

- versão indicada no documento mestre preexistente.
