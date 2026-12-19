# LOTE-046-C — Comportamento autônomo das criaturas

**Estado:** `LOCAL_CONSOLIDATED / HUMAN_ACCEPTANCE_RECORDED / VERIFIED_WITH_CAVEATS`
**Base:** `v0.1.67-lot046b` (`9973bc3d906d781945d3df39bde262e3e34288e7`). Tag desta entrega: `v0.1.68-lot046c`. Sem push.
**Fonte:** `SRC-064`, autorização do proprietário (19/12/2026).
**Parâmetros comportamentais:** `EXPERIMENTAL`.

## Escopo e resultado

Criaturas com comportamento autônomo, determinístico e configurável, decidido **só no Game Core**, independente do modelo e da animação.

- **Máquina de estados** (`Rea.Core/Spatial/Behaviour.cs`): `Idle`, `Patrol`, `Chase`, `Attack`, `Return`, `Defeated`, `Respawn`. As decisões usam os ticks do Core e o gerador aleatório do estado (SplitMix64); só inteiros.
- **Navegação** (`Rea.Core/Spatial/Navigation.cs`): linha de visão contra o terreno e A* inteiro sobre uma grade de 0,5 m, com limite de nós, sobre o mesmo terreno, degraus e colisões do movimento.
- **Contratos versionados:** cenário `0.5.0` (= `0.4.0` + `behavior` opcional em criaturas), resultado `0.5.0`, save `0.4.0`, protocolo do cliente `0.5.0`. Cenários, resultados, saves e protocolos anteriores seguem iguais.
- **Vale dos Primeiros Passos:** `region-behavior-scenario.json`, gerado por `make_region.py`, é o padrão de `region.tscn`. `region-scenario.json` (`0.4.0`) permanece.
- **Cliente:** só mostra. Perfil e estado numa linha sob o nome, orientação no ataque, ressurgimento sem deslizar. Animações do 046-B/R1 reaproveitadas sem alteração.

## Perfis

| Perfil | Regra |
|---|---|
| `passive` | Não adquire alvo, não revida. |
| `reactive` | Ao ser ferida por um personagem dentro do seu território, persegue e ataca quem a feriu. |
| `aggressive` | Adquire o personagem vivo mais próximo que percebe, vê e que está dentro do território; também revida. |

O perfil é configuração da criatura, sem relação com a categoria visual.

## Parâmetros (`EXPERIMENTAL`)

Por criatura (`behavior` no cenário; a velocidade é o `speed` que a entidade já tinha). Valores do Vale:

| Criatura | Perfil | Percepção | Ataque | Patrulha | Perseguição (da origem) | Ressurgimento | Velocidade |
|---|---|---|---|---|---|---|---|
| `slime-a` | `passive` | 6 m | 1,5 m | 4 m | 8 m | 450 ticks (15 s) | 1,5 m/s |
| `slime-b` | `reactive` | 6 m | 1,5 m | 4 m | 10 m | 450 ticks (15 s) | 1,5 m/s |
| `golem` | `aggressive` | 8 m | 1,7 m | 3 m | 12 m | 900 ticks (30 s) | 1,5 m/s |

Limites aceitos pelo contrato: percepção 0–30 m; ataque 0,9–10 m; perseguição 0–60 m; patrulha ≤ perseguição; ressurgimento 0–27.000 ticks (0 = não ressurge).

Constantes do Core: decisão a cada 6 ticks (escalonada); repouso 60 ticks; patrulha até 300 ticks; abandona após 90 ticks sem ver o alvo, após 5 decisões sem avançar, ou com criatura ou alvo a mais de `leash` + 1 m da origem; 90 ticks sem adquirir alvo depois de desistir; busca de rota limitada a 1.500 nós (4.000 no retorno), e, fora do retorno, dentro de `leash` + 2 m da origem; olhos a 0,7 m para a linha de visão.

## Decisões

1. **Ordem do tick:** reação imediata aos eventos do comando (dano e derrota), depois decisões das criaturas na ordem das entidades, depois o movimento. Os ataques das criaturas usam as fórmulas, o intervalo e as recompensas que já existiam; só o alcance vem da configuração.
2. **Percepção e ataque pedem linha de visão** ao terreno; um obstáculo alto bloqueia, um baixo não.
3. **Perseguição inviável:** sem rota, sem visão ou fora do território, a criatura abandona e volta à origem por rota (não atravessa obstáculos, não cai de degraus).
4. **Ressurgimento:** na origem, com vida e energia cheias, apenas quando o lugar está livre; ninguém herda o alvo da vida anterior. Cada derrota legítima recompensa uma vez.
5. **Saves:** o save `0.4.0` guarda, por criatura, perfil, estado, temporizadores, destino, ponto de rota, último visto, calma, posição anterior e contagem de travamentos, além do estado aleatório. A origem vem do cenário. Tempo com o jogo fechado não conta.
6. **Migração explícita:** um save `0.3.0` do mesmo cenário sem comportamento vira `0.4.0` por `migrate` (F7), com cópia de segurança `pre-behavior`; o original não muda. Carregar direto é recusado (`SAVE_NEEDS_MIGRATION`).
7. **No host**, criaturas com comportamento deixam de usar a política de revide antiga; cenários sem comportamento mantêm a antiga.

## GOV-005

Avaliados, sem baixar nem instalar nada: LimboAI e Beehave (addons do Godot: rodariam no cliente, fora do Core) e bibliotecas .NET de estados e navegação, como DotRecast (ponto flutuante ou exigem download). **Decisão:** máquina de estados própria e A* inteiro sobre a infraestrutura existente. Sem IA generativa em execução; sem dependências novas.

## Correção encontrada durante o lote

A busca de rota partia do centro da célula inicial, que perto de uma parede cai dentro da área bloqueada: a criatura desistia na hora. Passou a partir da posição real e a aceitar como chegada uma célula vizinha do destino com trajeto livre. Coberto por teste, no Core e no validador independente.

Um teste antigo usava `"0.4.0"` como versão de save “do futuro”; como ela agora existe, o teste passou a usar `"0.5.0"`.

## Validação

- **Core** (`BehaviourTests.cs`): três perfis, alcance e velocidade configuráveis, parede, rampa e obstáculo baixo, contorno, retorno, desistência, bordas, derrota, ressurgimento e recompensa única, lugar ocupado, patrulha e determinismo, repetição byte a byte, 60 criaturas sem sobreposição, configuração inválida.
- **Saves** (`BehaviourSaveTests.cs`): salvar na perseguição e no ressurgimento, segmentos, adulteração recusada, migração com cópia de segurança.
- **Ponta a ponta** (`test_behaviour.py`): percurso no Vale, determinismo entre lotes e no Headless, saves no meio dos estados, migração, carga com 60 criaturas.
- **Validador independente** (`validate_behaviour.py`): reimplementa o comportamento em Python, sem código C#, e confere resultados e saves.
- **Godot** (suíte `behaviour`): contrato e slot, linha de estado, percepção, perseguição, ataque, salvar e carregar em combate, desistência, derrota e ressurgimento.
- **Fixtures:** `behaviour-fight` (resultado de referência) e quatro entradas inválidas `v5-*`.

Números no fechamento abaixo.

## Limitações conhecidas

1. Os ataques e habilidades **do jogador** não mudaram: ainda podem atravessar obstáculos finos. A linha de visão vale só para percepção e ataque das criaturas.
2. Uma criatura reativa ferida por quem ela não vê nem alcança a pé desiste logo em seguida.
3. A criatura não recupera vida ao voltar; só ao ressurgir.
4. O ressurgimento é sempre na origem e espera o lugar ficar livre.
5. Uma agressiva volta a tentar um alvo inalcançável a cada cerca de 90 ticks (com busca limitada).
6. A previsão do cliente trata as criaturas como paradas: em contato com uma criatura em movimento há pequenas correções do Core (7 em 838 comparações numa execução da suíte `behaviour`, a 0,63–0,76 m).
7. Grade de 0,5 m com 8 direções: passagens muito estreitas podem não ser achadas, e rotas longas podem esgotar o limite de nós.
8. Criaturas não saltam, não coordenam entre si e podem bloquear umas às outras.
9. Os tempos medidos são desta máquina; sem medição de GPU.
10. Pendências anteriores seguem: sincronização animação/dano, queda do golem em terreno irregular, intermitência em `godot-robustness`.

## Aceitação humana registrada

O parecer humano geral foi satisfatório. O proprietário observou que a derrota das criaturas concede somente XP, sem drops visíveis. Esse comportamento é compatível com o escopo autorizado: fórmulas de XP e recompensas existentes foram preservadas, enquanto o sistema de drops não foi implementado.

Não foram fornecidos resultados individuais, novas medições ou evidências específicas para BA01–BA13. Este encerramento não atribui aprovação individual ao roteiro, não implementa drops e não altera as limitações ou pendências anteriores.

## Roteiro de aceitação humana (histórico concluído)

Execução: `godot --path game/client res://region.tscn` (com `REA_DOTNET` definido e a solução compilada, como em `game/README.md`).

| ID | Verificação | Esperado |
|---|---|---|
| BA01 | Observar as criaturas sem chegar perto | Repouso e patrulha perto da origem; linha “perfil · estado” sob o nome |
| BA02 | Chegar perto do `slime-a` | Ele não reage nem persegue |
| BA03 | Atacar o `slime-a` | Recebe dano e não revida |
| BA04 | Chegar perto do `slime-b` | Não inicia combate |
| BA05 | Atacar o `slime-b` | Persegue e revida |
| BA06 | Aproximar-se do golem à vista | Ele persegue e ataca |
| BA07 | Esconder-se atrás de rocha ou parede | Não é percebido através dela; o perseguidor contorna ou desiste |
| BA08 | Fugir para longe | O golem desiste e volta à origem sem atravessar nada |
| BA09 | Derrotar uma criatura e esperar | Ressurge na origem, com vida cheia (15 s slimes, 30 s golem) |
| BA10 | Salvar (F5) em perseguição, seguir, carregar (F9) | Posições, estado e vida voltam como estavam |
| BA11 | Fechar o jogo, abrir e carregar | Os temporizadores continuam de onde pararam |
| BA12 | Com um save antigo do Vale, pressionar F7 | Migra para o slot `valley`; o save `region` permanece |
| BA13 | Avaliação geral | Observações livres sobre ritmo, alcances e tempos |

O roteiro permanece como referência do aceite realizado, sem resultados individualizados registrados.

## Pendências futuras preservadas

- `BACKLOG-046B-ANIM-001` — sincronização entre animação e aplicação do dano. `PENDING / NOT_AUTHORIZED_TO_IMPLEMENT`.
- `BACKLOG-046B-GOLEM-001` — queda do golem em terreno irregular. `PENDING / NOT_AUTHORIZED_TO_IMPLEMENT`.
- `BACKLOG-046B-CORE-COMM-001` — intermitência de comunicação com o Core em `godot-robustness`. `UNVERIFIED / CAUSE_UNKNOWN`.
- `BACKLOG-045B-CAM-001` — não implementado.

## Fechamento da validação

`python -B game/tools/ci.py --reproducible` (SDK 10.0.405, Godot 4.7.2, perfil Econômico): **PASS** na primeira execução completa, sem processos remanescentes, com compilação idêntica em dois diretórios. Compilação sem avisos nem erros.

| Verificação | Resultado |
|---|---|
| Testes do Core / Persistence / SimLab | 268 / 64 / 53, sem falhas |
| Validador independente de contratos (inclui resultados e saves do comportamento) | 563/563 |
| `test_behaviour.py` | 2.227 |
| Protocolos cliente / espaço / terreno / região | 1.256 / 855 / 528 / 1.578 |
| Godot `behaviour` (nova) | 56 |
| Godot `region` / `humanoid` / `creatures` / `region-persistence` | 2.147 / 156 / 327 / 44 |
| Godot `terrain` / `terrain-persistence` | 3.341 / 83 |
| Godot `robustness` / `movement` | 506 / 2.399 |
| SimLab ponta a ponta / validação independente | 72/72 / 644/644 |

### Recursos medidos (CI, perfil Econômico)

Carga com **60 criaturas** durante 2.400 ticks (até 14 perseguindo ao mesmo tempo, 488 golpes de criaturas): pedido de 8 ticks (267 ms de jogo) respondido em média em **7,1 ms**, p95 19,1 ms, máximo 54,0 ms; pico do host 55 MiB. Na suíte Godot `behaviour`, o pico do job foi 112,6 MiB.

A falha intermitente de `godot-robustness` **não reapareceu** nesta execução. Como não houve investigação nem mudança voltada a ela, permanece `UNVERIFIED / CAUSE_UNKNOWN`.
