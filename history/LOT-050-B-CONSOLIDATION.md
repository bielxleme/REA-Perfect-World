# Consolidação LOTE-050-B — primeira jornada jogável integrada no Vale

**Estado:** `LOCAL_CONSOLIDATED / HUMAN_ACCEPTANCE_RECORDED / REPRODUCIBLE_CI_PASSED / VERIFIED_WITH_CAVEATS`
**Base:** `e08db76` (`v0.1.76-ci-res01a`) → consolidação técnica `0c8a21f`. **Fontes:** `SRC-095`, `SRC-096` (23–25/12/2026).

## Escopo implementado

1. **Cenário e kit básico (`game/tools/make_region.py`, `game/client/region-journey-scenario.json`):**
   - Novo cenário padrão de `res://region.tscn` (`rea.scenario 0.13.0`, sem alterar contratos ou saves): `hero` inicia com `short-blade`, `padded-vest` e `tonic ×5`, sem `slime-gel` pré-carregado nem itens de nível superior; coleta de `slime-trouble` ajustada para `4` unidades.
   - `region-vitality-scenario.json` e demais cenários anteriores preservados integralmente.
2. **Orientação inicial, rastreador e dicas contextuais (`game/client/quest_layer.gd`, `game/client/region.gd`):**
   - Painel passivo no canto superior direito (`Tracker`, `MOUSE_FILTER_IGNORE`) exibindo exclusivamente dados do `state.lore` do Core: missão ativa/pronta/pendente, objetivos, destinatário e dica contextual priorizada (equipar arma, falar com NPC, coletar drops, entregar missão ou conclusão).
3. **Autosave em pontos seguros e opção de continuar (`game/client/region.gd`):**
   - Autosave no slot dedicado `"autosave"` ao voltar de derrota (`revived`) ou ao entrar/progredir em ponto seguro desbloqueado, sem sobrescrever nem tocar o slot manual (`"vitality"`) ou saves anteriores.
   - Tecla `F6` (`continue_autosave()`) carrega o slot `"autosave"`.
4. **Confirmação antes de reiniciar pelo `R` (`game/client/region.gd`):**
   - No modo `0.13.0`, `R` exibe confirmação (`ConfirmRestart`, `R`/`Enter` confirma, `Esc`/botão cancela). `vitality_autoplay.gd` atualizado para confirmar `R+R`.
5. **Mitigação de obstáculos de navegação por NPCs (`game/src/Rea.Core/Spatial/Navigation.cs`, `game/client/region.gd`):**
   - `Navigation.Straight` e `Navigation.Search` passaram a considerar `rules.Lore?.Blocks(...)`; `region.gd` inclui posições dos NPCs em `_others` para a previsão local.
6. **Validação integrada `journey` (`game/client/journey_autoplay.gd`):**
   - Suíte `--suite journey` cobrindo kit inicial, orientação, rastreador, as três missões (`first-steps`, `slime-trouble`, `golem-watch`), cancelamento/confirmação de `R`, derrota e retorno, autosave, `F6` (continuar) e preservação do save manual (`F5`/`F9`).

## Validação direcionada

- Build oficial `Release` (`Rea.slnx`): **0 avisos, 0 erros**.
- `Rea.Core.Tests`: **566/566 PASS** (inclui novo teste `Navigation_avoids_npcs_instead_of_routing_through_them` em `QuestTests.cs`).
- `Rea.Persistence.Tests`: **146/146 PASS**.
- `validate_contracts.py`: **424/424 PASS**.
- `make_region.py --check`: **PASS** (arquivos idênticos aos regenerados e verificações geométricas OK).
- `godot-vitality` (headless antes da adição de `journey_autoplay.gd`): **71 verificações, 0 divergências**.
- `godot-journey` (headless, correção em `0c8a21f` sobre `89586ad`): **PASS (33 ações, 157 verificações, 0 divergências)** após corrigir duas falhas exclusivas de `game/client/journey_autoplay.gd`: (1) `await _pick("good")` → `await _pick("ok")` no nó `"good"` de `bento` após `accept-slimes`; (2) confirmação do `R` sem `_settled_tick()` extra (`_tap(KEY_R)` + `_sync()`) e expectativa coerente com o estado inicial (`tick == 0`, `first-steps == "available"` e `golem-watch == "locked"` por exigir nível 2 e `first-steps`). A redução de `158` para `157` verificações decorre exclusivamente da remoção da segunda chamada a `_settled_tick()` (via `_key_once(KEY_R)`), que executava um `_sync()` adicional sem relaxar critérios. Evidência anterior da CI (`20261223T181555Z-50031730`, `117/123` etapas, `158` verificações, `2` divergências) preservada.
- **CI manual reproduzível (`20261225T032202Z-f5e6e99c`, sobre `0c8a21f`, perfil `economic`):** **PASS em `123/123` etapas** (`cached=0`, `ran=123`, `1.793,3 s`, `cpu_s=1.482,59`, memória livre mínima `4.259 MiB`, pico por job `398,5 MiB`, `leftovers=0`, `godot-journey` `33/157/0`).
- **Aceite humano e limitações:** aceite humano geral do LOTE-050-B registrado anteriormente sem atribuir aprovação individual aos passos `JN01`–`JN08` (sem evidência por item); parâmetros de gameplay/jornada seguem `EXPERIMENTAL`; gates (`PARTIAL_CORPUS`, `GATE-001`) e `CI-RES-01-B` (`não iniciada`) preservados; sem tag ou push.

## Registro de ferramentas (AGENTS.md, P2)

- **Ferramentas de edição de arquivo (`write_file` / `edit_file`):** `game/src/Rea.Core/Spatial/Navigation.cs`, `game/tests/Rea.Core.Tests/QuestTests.cs`, `game/tools/make_region.py`, `game/client/quest_layer.gd`, `game/client/region.gd`, `game/client/vitality_autoplay.gd`, `game/client/journey_autoplay.gd`, `PROJECT_STATUS.md`, `CHANGELOG.md`, `DOCUMENTATION_INDEX.md`, `SOURCE_INVENTORY.md`, `history/LOT-050-B-CONSOLIDATION.md`.
- **Gerador autorizado (`game/tools/make_region.py`):** `game/client/region-journey-scenario.json` (verificado por `make_region.py --check`).
- **Gravação pelo shell:** nenhuma.

## Roteiro de aceite humano (`res://region.tscn`)

| ID | Passo | Esperado |
|---|---|---|
| JN01 | Abrir `res://region.tscn` | Herói no acampamento com `Lâmina Curta`, `Colete Acolchoado` e `Tônico ×5` (sem gel prévio); rastreador e dica de equipar (`F`) visíveis |
| JN02 | Equipar (`F`), falar com `Guardiã Ilda` (`T`) e aceitar *Notícias do Batedor* | Rastreador atualiza para `0/1` com entrega ao `Batedor Bento` |
| JN03 | Ir ao `Batedor Bento`, entregar e aceitar *Gosma no Prado* | Missão 1 concluída (`+40 XP`, `+15 Ouro`); missão 2 ativa (`0/2` slimes, `0/4` gel) |
| JN04 | Pressionar `R` e depois `Esc` | Confirmação aparece e `Esc` cancela sem reiniciar a sessão |
| JN05 | Salvar manual (`F5`), derrotar slimes, coletar gel (`Z`/clique) e voltar à `Ilda` | Chega ao nível 2+, autosave gravado ao voltar ao ponto seguro, entrega *Gosma no Prado* |
| JN06 | Aceitar *Sentinela de Pedra*, ser derrotado pelo `golem` e aguardar retorno | Retorna ao *Acampamento da Ilda* com 50% da vida, missão ativa e novo autosave |
| JN07 | Reiniciar (`R`+`R`), carregar autosave (`F6`) e testar save manual (`F9`) | `F6` retoma do último ponto seguro; `F9` carrega o save manual preservado |
| JN08 | Voltar com `F6`, derrotar `golem` e entregar à `Ilda` | Três missões concluídas e rastreador indica jornada concluída |
