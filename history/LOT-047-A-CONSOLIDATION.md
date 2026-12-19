# LOTE-047-A — Arquitetura de combate

**Estado:** `LOCAL_CONSOLIDATED / HUMAN_ACCEPTANCE_RECORDED / VERIFIED_WITH_CAVEATS`
**Base:** `v0.1.68-lot046c` (`64f51baf65fc8c594f75e4b702a043041fcfcf9a`). Tag desta entrega: `v0.1.69-lot047a`. Sem push.
**Fonte:** `SRC-065`, autorização do proprietário (19/12/2026).
**Parâmetros de combate:** `EXPERIMENTAL`. Não são balanceamento definitivo.

## Escopo e resultado

Um único ciclo de ataque, determinístico e configurável, decidido **só no Game Core** e igual para personagens, criaturas e futuras classes.

- **Regras** (`Rea.Core/Spatial/Combat.cs`): preparação → impacto → recuperação, em ticks; ordem de ataque do jogador, aproximação, cancelamento e validação no impacto.
- **Configuração:** catálogo `attacks` no cenário e lista `attacks` por entidade. A criatura usa o primeiro da sua lista.
- **Apresentação** (`region.gd`, `humanoid.gd`, `creature_base.gd`): desenha a fase que o Core informou.
- **Reaproveitado sem cópia:** navegação, linha de visão, colisão e percepção do 046-C; dano, defesa, XP, recompensa e sorteio do B2 (`Battle`).
- **Contratos novos:** cenário, resultado e protocolo do cliente `0.6.0`; save `0.5.0`. Tudo que é novo só vale nessas versões: cenários anteriores dão os mesmos resultados, byte a byte, dos arquivos de referência.
- **Vale dos Primeiros Passos:** `region-combat-scenario.json`, gerado por `make_region.py`, é o padrão de `region.tscn`. Os cenários `0.4.0` e `0.5.0` permanecem e são aceitos com `--scenario`.

## Perfis (`EXPERIMENTAL`)

30 ticks = 1 segundo. O dano é sempre o do ataque básico que já existia: o perfil não tem potência.

| Perfil | Quem usa | Estilo | Preparação | Recuperação | Intervalo | Alcance |
|---|---|---|---|---|---|---|
| `sword` | herói | corpo a corpo | 8 | 12 | 30 | 1,6 m |
| `shot` | herói | à distância | 14 | 12 | 36 | 8,0 m |
| `slam` | slimes | corpo a corpo | 12 | 12 | 30 | 1,8 m |
| `smash` | golem | corpo a corpo | 15 | 15 | 30 | 2,0 m |

Limites do contrato: fases de 1 a 300 ticks; intervalo até 3.000 e nunca menor que preparação + recuperação; alcance de 0,9 a 30 m; até 64 perfis no catálogo e 8 por entidade.

Constantes do Core: ordem e perseguição até 30 m do alvo; aproximação com folga de 0,5 m dentro do alcance (no máximo um terço dele); rota recalculada a cada 6 ticks, com até 4.000 nós; desiste após 5 decisões sem avançar.

## Decisões

1. **Dano no impacto, uma vez.** A preparação guarda o alvo e a *vida* dele (um contador que sobe a cada ressurgimento). No tick do impacto conferem-se, nesta ordem: mesma vida, alvo vivo e elegível, alcance, linha de visão. Falhou, o golpe erra, com o motivo no evento (`respawned`, `defeated`, `range`, `sight`).
2. **Ordem do tick:** comandos, impactos e fins de recuperação, decisões das criaturas, aproximação dos jogadores, movimento. Impactos no mesmo tick seguem a ordem das entidades: se o primeiro derrota o segundo, o golpe preparado do segundo não sai.
3. **O intervalo conta do início da preparação** e não volta ao cancelar: cancelar não acelera o próximo ataque.
4. **A ordem repete o ataque** até ser cancelada ou o alvo cair, sair dos 30 m ou ficar inalcançável. Depois disso o personagem fica parado: nunca escolhe alvo nem começa combate sozinho.
5. **O movimento manual vence:** andar, parar, saltar, cancelar ou trocar de alvo interrompe preparação e aproximação. A recuperação já iniciada termina.
6. **Tecla de movimento já segurada ao ordenar:** a ordem vale; a tecla volta a valer quando a ordem termina ou quando o jogador muda as teclas. É uma escolha do cliente.
7. **Linha de visão** para ataques e habilidades do jogador, com a mesma regra das criaturas (olhos a 0,7 m, contra o terreno). Habilidade recusada (`NO_LINE_OF_SIGHT`) não gasta energia. As habilidades não mudaram em mais nada e seguem imediatas.
8. **À distância sem projétil:** o resultado é decidido no tick do impacto; o traço na tela só mostra o que já foi decidido.
9. **Aproximação com folga:** parar no limite exato do alcance fazia o golpe errar sempre que o alvo andava para longe (três erros seguidos no primeiro percurso de teste). Com a folga, o mesmo percurso não errou.
10. **Saves:** o `0.5.0` guarda fase, alvo, vida do alvo, prazo e ordem com a rota. Campos incoerentes são recusados.
11. **Migração explícita:** um save `0.4.0` do mesmo cenário vira `0.5.0` por `migrate` (F7), com cópia `pre-combat`; o original não muda. Como nas migrações anteriores, o relógio recomeça em 0 e os prazos são ajustados. Carregar direto é recusado (`SAVE_NEEDS_MIGRATION`).

## Cliente

- **Protagonista:** o deslocamento provisório deu lugar a um ataque articulado do tronco para cima: corte diagonal (corpo a corpo) ou mira e disparo (à distância). Nos cenários anteriores o deslocamento antigo continua.
- **Criaturas:** poses aprovadas no 046-B/R1 sem alteração. Só o relógio mudou: a fase vem do Core, e o ponto de contato coincide com o dano. O desenho nunca passa do impacto antes de o Core confirmá-lo.
- **Indicadores:** número de dano, realce, recuo do herói e das criaturas, “errou” quando o golpe falha e linha “Ataque” no painel.
- **Teclas:** `Tab`/clique alvo, `Espaço` golpe, `Q` tiro, `X` cancela (`Q` e `X` em `controls.json`).
- **Previsão:** durante uma ordem quem conduz é o Core; o cliente repete o último rumo e corrige. Essas correções são contadas à parte das divergências.

## GOV-005

Avaliação feita com o que já estava no repositório e o conhecimento geral das ferramentas, **sem pesquisa externa, download ou instalação**:

- Addons de combate e habilidades para Godot decidiriam no cliente, fora do Core; não servem a um Core autoritativo em C#.
- Bibliotecas .NET de ECS ou de estados acrescentariam dependência para uma máquina de três estágios.
- A infraestrutura do projeto (navegação, linha de visão, `Battle`, sessões, saves, ferramentas de teste) cobre o necessário.

**Decisão:** implementação própria sobre o que existe, sem dependências novas.

## Validação

| Item autorizado | Onde |
|---|---|
| Alvos válidos, inválidos e derrotados | `CombatTests`, `test_combat.py` |
| Dentro e fora do alcance | `CombatTests`, `test_combat.py`, Godot `combat` |
| Aproximação e cancelamento | os três acima |
| Obstáculos e perda de visão | `CombatTests` (contorno, perda na preparação, habilidades), `v6-cast-through-a-wall` |
| Impacto e dano no mesmo tick | `CombatTests`, `test_combat.py`, validador independente, Godot `combat` |
| Ataques simultâneos | `CombatTests` (troca no mesmo tick, dois atacantes e uma só recompensa) |
| Salvar e carregar em combate | `CombatSaveTests` (a cada tick de uma luta), `test_combat.py` (cinco momentos), Godot `combat` |
| Ressurgimento com ataque pendente | `CombatTests`, `test_combat.py` |
| Determinismo e regressão | repetição byte a byte, lotes de 1 e 8 ticks, Headless, arquivos de referência, Simulation Lab |

O validador independente (`validate_combat.py`) refaz o ciclo, as ordens e a aproximação em Python, sem código C#, e compara todas as fases gravadas em resultados e saves.

## Limitações conhecidas

1. Perfis sem potência: golpe e tiro causam o mesmo dano.
2. A navegação é a do 046-C (grade de 0,5 m, sem saltos nem quedas maiores que um degrau): um alvo depois de uma passagem estreita ou de um desnível é dado como inalcançável.
3. Habilidades continuam imediatas e sem fases; no cliente o gesto delas é só um relógio local.
4. Só o terreno bloqueia a visão; outras criaturas no caminho não bloqueiam.
5. Durante a aproximação há pequenas correções da previsão, porque o rumo é decidido no Core.
6. Um save `0.3.0` precisa migrar primeiro para `0.4.0` (cenário do 046-C) e só depois para `0.5.0`.
7. Uma criatura termina o golpe que começou, mesmo que o alvo saia do alcance: o golpe erra.
8. O Simulation Lab usa o duelo por turnos do B2 e confirma que as fórmulas não mudaram; ele ainda não simula o ciclo novo.
9. Os tempos medidos são desta máquina; sem medição de GPU.
10. Permanecem as limitações do 046-C não citadas aqui.

## Aceitação humana registrada

O proprietário considerou satisfatórias a animação de ataque corpo a corpo, o ataque contínuo e o cancelamento do ataque automático pela movimentação. O reposicionamento automático para obter linha de visão e atacar atrás de obstáculos foi considerado ótimo. O ataque à distância é funcional, mas sua representação visual permanece provisória: o feixe parte do centro do peito e as mãos têm movimentação simples.

A limitação visual do ataque à distância foi aceita para aprimoramento futuro associado a armas e às animações correspondentes. Não foram fornecidos resultados individuais, novas medições ou evidências específicas para CB01–CB12; este encerramento não atribui aprovação individual ao roteiro.

## Roteiro de aceitação humana (histórico concluído)

Execução: `godot --path game/client res://region.tscn` (com `REA_DOTNET` definido e a solução compilada, como em `game/README.md`).

| ID | Verificação | Esperado |
|---|---|---|
| CB01 | Escolher o `slime-a` de longe e pressionar `Espaço` | O herói vai até ele sozinho, prepara e golpeia |
| CB02 | Observar o golpe | Braço e tronco se movem; o corpo não desliza; o dano aparece no contato |
| CB03 | Pressionar `X` durante a aproximação e durante a preparação | Para na hora, sem dano |
| CB04 | Andar durante a aproximação ou a preparação | O movimento vence e o ataque é interrompido |
| CB05 | Pressionar `Q` a alguns metros do alvo | Pose de mira, traço e dano, sem se aproximar |
| CB06 | Atacar e usar `2` com uma rocha ou parede no meio | O ataque contorna ou encerra; a habilidade é recusada sem gastar energia |
| CB07 | Derrotar um alvo e esperar | Uma recompensa; o herói não ataca mais ninguém nem o slime ressurgido |
| CB08 | Lutar com o `slime-b` e com o golem | A preparação deles é visível antes do dano; o herói recua ao ser atingido |
| CB09 | Afastar-se durante a preparação de uma criatura | O golpe erra e aparece “errou” |
| CB10 | Salvar (F5) no meio de um golpe, seguir e carregar (F9) | Volta ao golpe armado; o dano ocorre uma vez |
| CB11 | Com um save antigo do Vale, pressionar F7 | Migra para o slot `combat`; o save `valley` permanece |

O roteiro permanece como referência do aceite realizado, sem resultados individualizados registrados.
| CB12 | Avaliação geral | Observações livres sobre ritmo, alcances, teclas e leitura dos ataques |

## Pendências

- `BACKLOG-046B-ANIM-001` — sincronização entre animação e dano: implementada neste lote para os ataques básicos do cenário `0.6.0`; `HUMAN_ACCEPTANCE_RECORDED / VERIFIED_WITH_CAVEATS` no escopo básico.
- `BACKLOG-046B-GOLEM-001` — queda do golem em terreno irregular. `PENDING / NOT_AUTHORIZED_TO_IMPLEMENT`.
- `BACKLOG-046B-CORE-COMM-001` — intermitência de comunicação com o Core em `godot-robustness`. `UNVERIFIED / CAUSE_UNKNOWN`.
- `BACKLOG-045B-CAM-001` — não implementado.
- `BACKLOG-047A-RANGED-VISUAL-001` — aprimorar origem do feixe e animações de mãos do ataque à distância, associado a armas e animações futuras. `PENDING / NOT_AUTHORIZED_TO_IMPLEMENT`.
- LOTE-047-B (sistema de habilidades) — não iniciado.

## Fechamento da validação

`python -B game/tools/ci.py --reproducible` (SDK 10.0.405, Godot 4.7.2, perfil Econômico): **PASS** na primeira execução completa, 72 etapas, sem processos remanescentes, com compilação idêntica em dois diretórios. Compilação sem avisos nem erros.

| Verificação | Resultado | No 046-C |
|---|---|---|
| Testes do Core / Persistência / SimLab | 312 / 76 / 53, sem falhas | 268 / 64 / 53 |
| Validador independente de contratos | 729/729 | 563/563 |
| `test_combat.py` (novo) | 4.017 | — |
| `test_behaviour.py` | 2.227 | 2.227 |
| Protocolos cliente / espaço / terreno / região | 1.256 / 855 / 528 / 1.578 | iguais |
| Godot `combat` (nova) | 70 | — |
| Godot `behaviour` | 56 | 56 |
| Godot `region` / `humanoid` / `creatures` / `region-persistence` | 2.147 / 156 / 327 / 44 | iguais |
| Godot `terrain` / `terrain-persistence` | 3.341 / 83 | iguais |
| Godot `robustness` / `movement` | 506 / 2.399 | iguais |
| SimLab ponta a ponta / validação independente | 72/72 / 644/644 | iguais |

### Recursos medidos (CI, perfil Econômico)

Carga com 60 criaturas no cenário `0.6.0`, por 2.400 ticks: pedido de 8 ticks (267 ms de jogo) respondido em média em **6,0 ms**, p95 18,6 ms, máximo 71,9 ms; pico do host 62 MiB. Na mesma execução, o cenário `0.5.0` ficou em 6,7 / 16,8 / 69,6 ms e 55 MiB. Pico do job na suíte Godot `combat`: 117,7 MiB. Menor memória livre do computador durante a CI: 3.409 MiB (piso: 2.048).

### Verificação visual complementar

Fora da CI, o cliente rodou uma vez com janela e relógio real: aproximação automática a partir do ponto inicial do herói, sem recuo visível (maior passo por quadro: 0,14 m), cinco impactos e nenhuma divergência de previsão fora das ordens (35 correções durante ordens em 279 comparações). Isso não substitui a aceitação humana.

A falha intermitente de `godot-robustness` **não reapareceu**. Não houve mudança voltada a ela: permanece `UNVERIFIED / CAUSE_UNKNOWN`.
