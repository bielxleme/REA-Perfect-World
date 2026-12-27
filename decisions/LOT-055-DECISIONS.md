# LOTE055 — navegação inteligente

**Fonte:** `SRC-111` (decisões NAV-01–NAV-12 e autorização de implementação do `LOTE055-A`, pelo proprietário), 26/12/2026, sobre `9754b6e86b6ef7b8f56a8d54fbc50e9812ee61f4` (`v0.1.81-lot054`, publicação confirmada).
**Estado do `LOTE055-A`:** `LOCAL_CONSOLIDATED / REPRODUCIBLE_CI_PASSED / VERIFIED_WITH_CAVEATS / HUMAN_ACCEPTANCE_PENDING / NOT_COMMITTED`.

## Decisões conceituais

As doze decisões são `APPROVED` no escopo conceitual. A coluna da direita diz o que o `LOTE055-A` implementou; aprovação não é implementação.

| ID | Decisão | No `LOTE055-A` |
|---|---|---|
| NAV-01 | Movimentação híbrida por teclado, terreno, minimapa e mapa mundial, com modalidades configuráveis | Só o comando do Game Core (`move-to`); nenhuma entrada de interface |
| NAV-02 | Controle manual prioritário; novo destino válido substitui o anterior; destino inválido preserva a ordem anterior; câmera e consulta de interfaces não interrompem a viagem | Implementado no Core; câmera e interfaces não enviam comandos ao Core |
| NAV-03 | Aproximação contextual para NPCs, objetos e coleta; selecionar criatura não inicia ataque. Expansão das interações é futura | Seleção não ataca nem interrompe; a aproximação de coleta já existente foi preservada; nenhuma interação nova |
| NAV-04 | Dano não cancela por padrão (interrupção configurável no futuro); ataque e habilidades substituem o percurso; derrota cancela; efeitos incapacitantes suspendem quando aplicável | Implementado, menos a configuração e a suspensão por incapacitação (o jogo ainda não tem esse efeito: `PENDING`) |
| NAV-05 | Recálculo adaptativo, detecção de travamento, tentativas limitadas, reutilização de percursos válidos e determinismo | Implementado |
| NAV-06 | Orientação por missões, níveis de assistência e integração futura com o assistente de builds, sem spoilers indevidos | Não implementado |
| NAV-07 | Viagens longas por navegação local e regional segmentada, respeitando acessos e capacidades; limites atuais experimentais | Só o trecho local, de um segmento, até 30 m |
| NAV-08 | Indicadores visuais configuráveis, apresentação intermediária como padrão, cor acompanhada de símbolo e texto | Não implementado |
| NAV-09 | Trajetos rápidos, seguros e equilibrados (padrão: equilibrado), com análise de riscos conhecidos | Não implementado; a rota é a da grade existente |
| NAV-10 | Navegação e bot oficial compartilham infraestrutura, com responsabilidades e autorizações separadas | Reutiliza `Navigation.Next`; nenhum bot. Bot com o jogo fechado segue `PENDING` |
| NAV-11 | Estado da viagem persistido, revalidado e confirmado antes de retomar (padrão); preferências futuras; nenhuma progressão com o jogo fechado | Implementado, menos as preferências |
| NAV-12 | Entradas contextuais e remapeáveis; prioridade de modais, interfaces, objetos, personagens e terreno; clique curto distinto do arraste de câmera (futuro) | Não implementado |

Diário de missões, planejador de viagens e telas de configuração discutidos são **referências visuais aprovadas**, não interfaces implementadas. As imagens não foram anexadas ao repositório.

## O que o `LOTE055-A` entrega

- Comandos `move-to` (x, y) e `resume-travel`, e o estado de viagem de cada personagem, executados pelo Game Core.
- Bloco `travel` no cenário, com o alcance (`range`, até 30 m) e o limite de busca (`search`, até 4.000 células). Os dois tetos são `EXPERIMENTAL`.
- Recusas, na ordem: fora do mundo (`DESTINATION_BLOCKED`), além do alcance (`OUT_OF_RANGE`), terreno, entidade viva ou NPC no ponto (`DESTINATION_BLOCKED`) e sem rota (`NO_ROUTE`); `resume-travel` sem viagem suspensa dá `NOTHING_TO_RESUME`. Recusa não muda o estado.
- Eventos `travel-started` e `travel-ended` (`arrived`, `cancelled`, `unreachable`); no protocolo do cliente, também `travelheld`, com o motivo quando o destino deixou de servir.
- Contratos `rea.scenario`, `rea.result` e `rea.client` `0.16.0` e `rea.save` `0.15.0`, confirmado pela auditoria (o estado da viagem faz parte do estado salvo). Versões anteriores preservadas; migração explícita de `0.14.0` com backup `pre-travel`.
- Validador independente `validate_travel.py`, testes do Core, de persistência e de ponta a ponta, fixtures válidas e inválidas, e 11 etapas novas na CI (total `155`).

## Interpretações desta implementação (`PROPOSED`)

1. Encerram a viagem: ataque, habilidade, coleta com caminhada, `steer`, `stop`, `jump` e `cancel`. Não encerram: selecionar alvo, conversar, usar item, coleta imediata e receber dano.
2. Repetir o destino em andamento não faz nada; um novo destino substitui o anterior sem emitir `travel-ended`.
3. Só personagens viajam; criaturas continuam com o próprio comportamento.
4. O personagem chega quando está, em cada eixo, a até 0,06 m ou três quartos do passo de um tick (o que for maior).
5. A cada 0,2 s o travamento é conferido; na segunda falha a rota é recalculada e na quinta a viagem termina em `unreachable`.
6. Carregar um jogo restaura o estado como foi salvo; o host do cliente suspende as viagens em um novo segmento. `resume-travel` revalida o destino; `cancel` descarta. A revalidação no carregamento só avisa: não apaga o destino.
7. A derrota apaga a viagem sem evento próprio, como já acontece com ordem de ataque e coleta.
8. Selecionar `move-to` durante um ataque cancela o ataque pelas regras existentes.

## Desvios do planejamento

- A mitigação "no máximo uma validação de destino por tick" **não foi implementada**. Medido nesta máquina, com o cenário do Vale: uma recusa por falta de rota custa em geral 5–15 ms, com picos de cerca de 50 ms (um tick tem 33 ms), e a primeira num processo recém-aberto cerca de 0,4 s.
- O bloco `travel` do cenário não constava do plano: foi a forma de manter os limites experimentais como dado, com teto no Core.

## Limitações e pendências

- A grade de rota de 0,5 m pode não achar passagem em corredores de cerca de 1 m para um corpo de 0,3 m de raio (visto no pátio da fixture, entre a rampa e a parede). Comportamento herdado da navegação das criaturas, não alterado.
- Destinos além de 30 m, ou cuja rota exija mais de 4.000 células, são recusados; não há segmentação.
- `LOTE055-B` (não iniciado): clique no terreno, marcadores e suíte Godot. A predição do cliente (`prediction.gd`) só considera ataque e coleta como movimento conduzido pelo Core; terá de considerar a viagem, ou enviará `stop` e a cancelará.
- Minimapa, mapa mundial, rotas entre regiões, orientação por missões, riscos, voo, montarias, teletransporte, bot e configurações: sem autorização.
- Não há aceite humano visual de clique; pertence ao LOTE055-B. CI futura multinível/otimização e supervisor seguem `PENDING / NOT_AUTHORIZED_TO_IMPLEMENT`.

## Evidência reproduzível e encerramento (`SRC-112`)

`20261227T025302Z-10f41f7c`: `PASSED 155/155`, reproduzível/economic, `cached=0`, `ran=155`, `reused=0`, `elapsed_s=2206.7`, `cpu_s=1824.71`, `min_free=4967MiB`, `max_job=399.3MiB`, `max_sup=34.3MiB`, `leftovers=0`, base `9754b6e86b6e`. Sem divergência funcional comprovada nesta auditoria; ressalvas de rota, grade, prediction e efeitos incapacitantes permanecem.

## Validação direcionada

Build `Release` com 0 avisos e 0 erros; `Rea.Core.Tests` 710, `Rea.Persistence.Tests` 162 e `Rea.SimLab.Tests` 53, sem falhas; `validate_contracts.py` 551/551; `test_validate_contracts.py` 41/41; `test_ci_resume.py` 11/11; `test_ci_selective.py` 27/27; `test_travel.py`, `test_client.py`, `test_merchant.py`, `test_trainer.py`, `test_vitality.py`, `test_quests.py`, `test_world.py` e `test_interruption.py` aprovados; os 20 resultados de referência idênticos byte a byte e as 162 recusas semânticas com o mesmo código. Nenhuma suíte Godot foi executada.
