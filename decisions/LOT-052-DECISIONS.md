# LOTE052 — aprendizado de habilidades com NPC instrutor

**Fontes:** `SRC-102` (autorização e implementação local) e `SRC-103` (evidências aprovadas, CI e aceite humano geral em 25/12/2026).
**Estado:** `LOCAL_CONSOLIDATED / HUMAN_ACCEPTANCE_RECORDED / REPRODUCIBLE_CI_PASSED / VERIFIED_WITH_CAVEATS / NOT_COMMITTED`.

## Escopo auditado

O lote implementa somente aprendizado de habilidades sintéticas por NPC instrutor: ofertas configuradas no cenário `rea.scenario 0.14.0`, comando `learn` e consequência de diálogo homônima. Ambos exigem conversa aberta, instrutor correspondente e proximidade. Talentos, maestrias, ramificações e especializações das GD41–GD43 não foram implementados; seus requisitos, fórmulas, valores, limites e balanceamento permanecem `PENDING`. Valores de preço, nível, oferta e cenário são `EXPERIMENTAL`.

## Achados de auditoria

1. Não há `LearnRefused` no diff local. As recusas agora retornam códigos do Core: `UNKNOWN_OFFER`, `ALREADY_LEARNED`, `LEVEL_TOO_LOW`, `CONDITION_NOT_MET`, `ABILITY_LIMIT`, `NOT_ENOUGH_GOLD` e `NOT_ENOUGH_ITEMS`; conversa ausente e distância permanecem protegidas por `NO_CONVERSATION` e `OUT_OF_RANGE`. A UI apenas apresenta o código. Isto é compatível com a diretriz aprovada de recusa sem efeito e não revelou divergência funcional comprovada.
2. `Trainers.Teach` verifica toda recusa antes de debitar; os testes cobrem Ouro, itens, habilidades, oferta repetida, item equipado e falha na segunda consequência de diálogo, sem alteração parcial. O limite continua `16` habilidades.
3. `rea.result`/`rea.client`/`rea.scenario` são `0.14.0`; `rea.save` é `0.13.0`. Migração explícita de `vitality` para `trainer` cria backup `pre-trainer`, preserva o slot de origem e habilidades, Ouro, itens e diário. Cenários e saves anteriores permanecem reconhecidos.
4. O cliente usa `trainer-autosave` quando o cenário é `0.14.0`; o slot automático anterior `autosave` não é sobrescrito. `abilitylearned` marca o autosave; a cadeia F7 começa em `vitality` e só então tenta o autosave anterior.

## Evidências aprovadas e ressalvas

O proprietário informou: Core `602`, Persistência `151`, SimLab `53`, validação independente `605/605`, Godot Trainer `189` verificações, Journey/Vitality/Quests sem divergências e aceite humano geral, sem resultados individuais inferidos. Evidências visuais aprovadas: recusa por Ouro insuficiente, aprendizagem de Fortificação e uso da habilidade.

CI reproduzível `20261225T225557Z-a4c4b6bc`: `PASSED 133/133`, retomada `cached=132`, `ran=1`, `reused=0`, `1523.0 s`, mínimo `5207 MiB`, job máximo `398.6 MiB`. O bloqueio inicial em `132/133` por `remoting_desktop.exe` (código `5`) é recorrência do risco de supervisor já registrado em CI-RES-01-B; causa permanece `PENDING`, sem correção neste lote.

Nenhuma decisão adicional é consolidada. Commit, tag, push, CI adicional, reset e novo lote aguardam aprovação do proprietário.
