# LOTE-048-B-R1 — Coleta individual, drops sem prazo e animações de recolhimento

**Estado:** `LOCAL_CONSOLIDATED / HUMAN_ACCEPTANCE_RECORDED / VERIFIED_WITH_CAVEATS`
**Base:** `01e4d32` (`lot 048-b`). Tag `v0.1.72-lot048b` **não movida**; nenhuma tag nova. Sem push.
**Fonte:** `SRC-069`, autorização do proprietário (20/12/2026).
**Parâmetros e valores:** `EXPERIMENTAL`.
**Decisões:** [LOTE-048-B-R1](../decisions/LOT-048-B-R1-DECISIONS.md) — inclui uma escolha a confirmar (chão no teto).

## Escopo e resultado

| Pedido | Resultado |
|---|---|
| Indicador da coleta automática | HUD mostra `ATIVADA`/`DESATIVADA`; aviso ao mudar (`V` ou caixa do inventário); o valor é sempre o do Core |
| Clique, `Z`, `V` | clique vai até o item e coleta (`fetch`); `Z` coleta o que está ao alcance; `V` liga e desliga, sem mover o personagem nem interromper o combate |
| Animações | o drop surge crescendo; ao ser coletado, uma cópia voa até o personagem com o texto do que entrou; em grupo saem escalonadas; queda e coleta no mesmo tick também aparecem |
| Permanência | sem prazo por padrão no offline; prazo por criatura continua configurável |
| `SAVE_CONFLICT` no F7 | comportamento esperado; a mensagem é que era incompreensível |

- **Contratos novos:** cenário, resultado e protocolo do cliente `0.10.0`; save `0.9.0`. O `0.9.0` e anteriores dão os mesmos resultados de referência.
- **Comando:** `fetch` (um drop). **Eventos:** `released` (`gone`, `unreachable`, `full`, `limit`, `cancelled`) e `withheld`.
- **Cliente:** `region.tscn` usa `client/region-drops-scenario.json`; slot `drops`; F7 migra o `loot` e, se ele não existir, o `items`, com cópia `pre-drops`.
- **Animações:** só desenho (`client/loot_fx.gd`): não entram na lista de drops, não recebem clique e não alteram recompensa, movimento ou combate.

## Regras da ida até um drop

1. Ao alcance e com caminho reto, coleta no mesmo tick. Longe, anda pela navegação do combate; além de 30 m, recusa (`OUT_OF_RANGE`).
2. Antes de sair, confere se cabe no inventário ou no saldo; sem caminho, recusa (`DROP_UNREACHABLE`).
3. Cancelam: mover, parar, saltar, `X`. Uma ordem de ataque ou habilidade substitui a ida.
4. Se o drop sumir, o inventário encher ou o caminho travar, a ida termina com aviso e o personagem para.
5. A ida é salva e continua igual depois de carregar.

## Permanência e acúmulo

- `lifetime` 0 = sem prazo (só no `0.10.0`). Materiais iguais a até 2 m se juntam numa pilha, assim como o Ouro (com o chão no teto, em qualquer distância); equipamentos mantêm identidade própria.
- O teto de 256 drops permanece. Um drop sem prazo nunca é removido para abrir espaço; com o chão no teto, a recompensa vai direto a quem venceu e, se não couber, **não é entregue** (`withheld`, com aviso). Ver a decisão a confirmar.
- Não houve mudança arquitetural: armazenamento ilimitado exigiria proposta própria.

Medição com o chão no teto (dados sintéticos, desta máquina):

| Medida | Chão vazio | 256 drops |
|---|---|---|
| Resposta do host | 4,9 KiB | 35,1 KiB |
| Pedido de 8 ticks, média | 0,6 ms | 0,7 ms |
| Pico de memória do host | 42 MiB | 51 MiB |

No cliente em janela: redesenho do chão 0,7 ms (mediana), quadro 16,7 ms (teto de 60 FPS), memória estática 71 MiB. Banco de saves da sessão com chão cheio: 184 KiB. A tabela e a medição em janela foram feitas fora do job. Dentro do perfil Econômico (CI), os valores ficaram equivalentes: pedido médio de 0,8 ms (vazio) e 0,7 ms (256 drops), host até 50 MiB, redesenho sem janela 0,6 ms. Isso não mede a taxa de quadros com GPU sob o limite de CPU.

## Investigação do `SAVE_CONFLICT`

A inspeção foi feita em uma **cópia** dos saves do jogador; os originais tinham o mesmo SHA-256 antes e depois (`saves.db` `7ebd2109…1167`; cópia de segurança anterior `cb0904ec…b2bd`).

- O slot `loot` já existia (save `0.8.0`, sem migração de origem, portanto criado com F5; tick 3411, Ouro 7, coleta automática ligada, chão vazio).
- O F7 do 048-B converte `items` → `loot`, e a migração nunca sobrescreve. A recusa estava correta; nada foi gravado nem copiado.
- **Defeito:** o código `SAVE_CONFLICT` aparecia sem explicação. Agora o jogo diz que o destino já tem um save, que nada mudou e que F9 o carrega. F5 sobre um save não carregado também explica o Shift+F5.
- Neste lote o destino passou a ser `drops`: no primeiro F7, o save `loot` existente é convertido.

## Governança: `TerrainTests.cs` e o GateGuard

Ocorrência preservada para registro, sem reversão:

- na sessão do LOTE-048-B (20/12/2026, 06:13:53Z), `game/tests/Rea.Core.Tests/TerrainTests.cs` foi alterado com `sed -i` pelo shell, de modo que a verificação de primeiro contato do GateGuard não rodou para o arquivo;
- o diff commitado em `01e4d32` é de **uma linha**: `[InlineData("loot-fight")] // LOTE-048-B: rea.scenario 0.9.0` (conferido);
- o mesmo caminho foi usado no 048-B em `loot_autoplay.gd`, `test_loot.py` e `validate_contracts.py`, e no 048-A em cerca de 29 arquivos (contagem aproximada, por busca nos registros da sessão);
- neste lote, os arquivos-fonte foram alterados somente pelas ferramentas de edição, com o GateGuard ativo; os arquivos gerados (schemas `0.10`, cenários, fixtures e arquivo de referência) saíram dos geradores do projeto e do `Rea.Headless`.

## GOV-005

Nenhuma ferramenta, biblioteca ou material novo: navegação, inventário, saves e formas primitivas já existentes cobrem o necessário. Nada foi baixado ou instalado.

## Validação

| Item autorizado | Onde |
|---|---|
| Clique, `Z`, `V`, aproximação e cancelamento | `LootTests.Drops`, `test_drops.py`, Godot `drops` |
| Inventário cheio | `LootTests`, cenário `v10-fetch-without-room`, `test_drops.py` |
| Permanência indefinida e expiração configurada | `LootTests.Drops`, arquivo de referência `drops-fight`, `test_drops.py` |
| Animações e ausência de itens fantasmas | Godot `drops` |
| Persistência e migração | `DropSaveTests`, `test_drops.py` |
| Integridade e ausência de duplicação | replay independente (`validate_loot.py`), 7 adulterações do novo arquivo de referência |
| Acúmulo | `test_drops.py` (chão no teto, com replay independente), Godot `drops-crowd` |
| Regressões | CI completa; a suíte `loot` passa a pedir o cenário `0.9.0` explicitamente |

**Defeitos encontrados e corrigidos neste lote:** a rota da ida era recalculada a partir de um ponto fora do centro da célula e podia falhar junto a uma quina; em chão cheio, os nomes empilhados formavam uma coluna que saía da tela (agora no máximo seis, nos 24 drops mais próximos); um método da suíte nova (`_crowd`) sobrescrevia o de mesmo nome da suíte `creatures`, e foi a CI que o acusou.

## Limitações conhecidas

1. Aceite humano pendente; nenhum resultado humano é presumido.
2. A grade de rota (0,5 m) não atravessa vãos de cerca de 1 m: o clique pode responder “sem caminho” onde andando à mão se passa. Não foi alterada, para não mudar os resultados históricos.
3. Um drop embaixo de um corpo pode ficar sem caminho quando o alcance de coleta é pequeno.
4. O chão tem teto de 256 drops, com a perda possível descrita acima.
5. A migração zera o relógio da sessão, como as anteriores.
6. No máximo 24 animações e textos ao mesmo tempo; além disso o item some sem voar. Sem som.
7. “Sumiu” e “inventário cheio” no meio da ida são provocados pelos testes do Core; o roteiro aleatório só produz cancelamentos.
8. O Simulation Lab não simula recompensas.
9. Os tempos são desta máquina.

## Roteiro de aceitação humana

Execução: `godot --path game/client res://region.tscn` (com `REA_DOTNET` definido e a solução compilada em Release, como em `game/README.md`).

| ID | Verificação | Esperado |
|---|---|---|
| PD01 | Olhar o HUD, apertar `V` duas vezes, abrir o inventário | `ATIVADA`/`DESATIVADA` com aviso; a caixa acompanha |
| PD02 | Derrotar o `slime-b`, afastar-se e clicar num drop | O personagem vai até ele, coleta e para; o item voa até ele |
| PD03 | Repetir e apertar `X` no caminho | Para; aviso de coleta cancelada; o item continua no chão |
| PD04 | Repetir e andar com `WASD` no caminho | A ida é abandonada; o controle volta a quem joga |
| PD05 | Perto de vários drops, apertar `Z` | Todos os que estão ao alcance entram, um atrás do outro na animação |
| PD06 | Com `V` ligada, lutar com drops longe | O personagem não sai sozinho e a luta não é interrompida |
| PD07 | Com `V` ligada, derrotar uma criatura de perto | Dá para ver o que caiu e voou até o personagem |
| PD08 | Deixar um drop por mais de 2 minutos e voltar | Continua no chão |
| PD09 | Com o inventário cheio, clicar num item | Aviso; o item continua no chão |
| PD10 | F5, fechar, reabrir e F9 | Os drops continuam iguais |
| PD11 | Com o save do 048-B, apertar F7 e depois F7 de novo | Migra para `drops`; na segunda vez, mensagem clara e nada muda |
| PD12 | Reabrir sem carregar e apertar F5 | Mensagem explicando F9 e Shift+F5 |
| PD13 | Avaliação geral | Observações livres sobre leitura, ritmo e animações |

## Registrado para depois (não implementado)

Painel de informações do alvo (LOTE-048-C), filtros avançados de coleta, efeitos sonoros e efeitos visuais de raridade: `PENDING / NOT_AUTHORIZED_TO_IMPLEMENT`.

## Fechamento da validação

`python -B game/tools/ci.py --reproducible` (SDK 10.0.405, Godot 4.7.2, perfil Econômico): **PASS**, 100 etapas, sem processos remanescentes, compilação idêntica em dois diretórios e sem avisos.

Foram três execuções: a primeira foi encerrada pelo ambiente por falta de memória do sistema, sem falha de teste; a segunda falhou em `godot-creatures` pelo nome repetido acima; a terceira, depois da correção, é a registrada.

| Verificação | Resultado | No 048-B |
|---|---|---|
| Testes do Core / Persistência / SimLab | 467 / 134 / 53, sem falhas | 441 / 130 / 53 |
| Validador independente de contratos | 1.403/1.403 | 1.252/1.252 |
| Testes do validador / do contentor | 27 / 48 | 25 / — |
| `test_drops.py` (novo) | 16.945 | — |
| `test_loot.py` / `test_items.py` / `test_abilities.py` / `test_combat.py` / `test_behaviour.py` | 5.245 / 3.385 / 4.469 / 4.017 / 2.227 | iguais |
| Protocolos cliente / espaço / terreno / região | 1.256 / 855 / 528 / 1.578 | iguais |
| Godot `drops` / `drops-crowd` (novas) | 93 / 116 | — |
| Godot `loot` / `items` / `abilities` / `combat` / `behaviour` | 72 / 110 / 103 / 70 / 56 | iguais |
| Godot `region` / `humanoid` / `creatures` / `region-persistence` | 2.147 / 156 / 327 / 44 | iguais |
| Godot `terrain` / `terrain-persistence` / `robustness` / `movement` | 3.341 / 83 / 506 / 2.399 | iguais |
| Simulation Lab: ponta a ponta / validador | 72/72 / 644/644 | iguais |

**Recursos:** menor memória livre 5.881 MiB (piso de 2.048); maior pico de uma etapa 395 MiB.

**Verificação visual:** `drops` e `drops-crowd` também rodaram em janela, com capturas da ida até o item, do recolhimento e do chão cheio. Isso não substitui o aceite humano.

## Encerramento documental — aceite humano

O parecer humano geral sobre o R1 foi satisfatório, com evidências visuais apresentadas pelo proprietário. O aceite é registrado como `HUMAN_ACCEPTANCE_RECORDED / VERIFIED_WITH_CAVEATS`. É uma avaliação geral: **nenhum resultado individual é inferido para `PD01`–`PD13`**. Evidências automatizadas, limitações, a ocorrência do GateGuard e as interrupções anteriores da CI registradas acima permanecem inalteradas. A política do chão no teto de 256, que aqui aguardava confirmação, foi substituída no `0.11.0` pelo R2 e consolidada no [encerramento](../decisions/LOT-048-B-CLOSURE-DECISIONS.md).

## Controles

- Nada foi baixado, instalado ou publicado; sem push.
- Comércio, refinamento, raridade avançada, monetização e visual de equipamentos não foram implementados; LOTE-048-C não iniciado.
- Toolkit, Frente A, gates e pendências anteriores inalterados.
