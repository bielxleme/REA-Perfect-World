# LOTE-048-A — Itens, inventário, equipamentos e consumíveis

**Estado:** `LOCAL_CONSOLIDATED / HUMAN_ACCEPTANCE_RECORDED / VERIFIED_WITH_CAVEATS`
**Base:** `v0.1.70-lot047b` (`f39ec87decaafe11a8eeadba5624b7e1b7a03db0`). Tag desta entrega: `v0.1.71-lot048a`. Sem push.
**Fonte:** `SRC-067`, autorização do proprietário (20/12/2026).
**Parâmetros, nomes e valores dos itens:** `EXPERIMENTAL`. Não são balanceamento definitivo.

## Encerramento documental — aceite humano

O parecer humano geral foi satisfatório. O proprietário observou que armas equipadas não aparecem nas mãos do personagem. Esse comportamento é esperado neste escopo: a representação visual de equipamentos pertence ao LOTE-048-C, que não foi iniciado.

O aceite é registrado como `HUMAN_ACCEPTANCE_RECORDED / VERIFIED_WITH_CAVEATS`. Trata-se de uma avaliação geral, sem resultados individuais, medições ou observações específicas inferidas para `IT01`–`IT14`. Evidências automatizadas, limitações conhecidas e o caráter `EXPERIMENTAL` dos parâmetros, nomes e valores permanecem inalterados.

## Escopo e resultado

Um item novo é uma entrada de catálogo, não código. O Game Core decide tudo; o cliente desenha e pede.

| Conceito | Onde fica |
|---|---|
| Definição (nome, categoria, requisito, bônus, efeitos) | `ItemType`, no catálogo `items` do cenário |
| Instância (identidade, quantidade) | `ItemInstance` |
| Propriedade | o `Inventory` de cada entidade |
| Localização (espaço ou lugar de equipamento) | `ItemPlace` |
| Representação visual | `visual` no catálogo, desenhado por `client/item-looks.json` |

- **Regras** em `Rea.Core/Spatial/Belongings.cs`; **tipos** em `Rea.Core/Rpg/Items.cs`.
- **Reaproveitado sem cópia:** `Battle.Derive` soma os bônus e continua com as mesmas fórmulas; `heal` e `buff` são os componentes do 047-B.
- **Contratos novos:** cenário, resultado e protocolo do cliente `0.8.0`; save `0.7.0`; formato do catálogo `0.1.0`. Os cenários anteriores dão os mesmos resultados, byte a byte, dos arquivos de referência.
- **Vale dos Primeiros Passos:** `region-items-scenario.json`, gerado por `make_region.py`, é o padrão de `region.tscn`. Os cenários `0.4.0` a `0.7.0` permanecem e são aceitos com `--scenario`.

## Itens do Vale (`EXPERIMENTAL`)

Inventário de teste com 20 espaços. Não há drops.

| Item | Categoria | Nível | Pilha | Bônus ou efeito | Início | Origem |
|---|---|---|---|---|---|---|
| Lâmina Curta | arma | 1 | 1 | +6 ataque, +1 força | 1 | já existia |
| Colete Acolchoado | armadura | 1 | 1 | +4 defesa, +2 vitalidade | 1 | já existia |
| Amuleto da Sorte | acessório | 2 | 1 | +2 agilidade, +2 intelecto | 1 | já existia |
| Tônico | consumível | 1 | 10 | 40 de vida e 10 de energia | 6 e 3 | já existia |
| Cajado de Treino | arma | 1 | 1 | +3 ataque, +3 intelecto | 1 | novo, para substituir |
| Lâmina Longa | arma | 3 | 1 | +12 ataque, +2 força | 1 | nova, para o requisito |
| Poção de Fúria | consumível | 1 | 5 | +40% de ataque por 300 ticks (10 s) | 3 | nova, para o efeito temporário |
| Gel de Slime | material | 1 | 20 | nenhum | 12 | novo, para pilhas |

Lugares de equipamento: arma, armadura e dois acessórios. Intervalo entre equipar, tirar e usar: 30 ticks (1 s).

## Configuração

- **Catálogo:** `id`, `version`, `interval`, `slots` (`id`, `name`, `accepts`) e `entries`.
- **Item:** `id`, `name`, `description`, `category` (`weapon`, `armor`, `accessory`, `consumable`, `material`), `subcategory`, `level`, `fits`, `stack`, `bonus`, `effects`, `attack`, `visual`.
- **Entidade:** `inventory` com `capacity` e os `items` iniciais (`item`, `quantity`).

| Efeito de consumível | Campos | O que faz |
|---|---|---|
| `heal`, `buff` | os do 047-B | os mesmos componentes das habilidades |
| `health`, `energy` | `amount` | valor fixo, até o máximo |

Limites: 256 definições, 16 lugares, 100 espaços, pilha de 9.999, 4 efeitos por item. Combinações sem sentido são recusadas (material com bônus, arma que empilha, consumível sem efeito ou que cause dano).

**Extensões futuras, só preparadas:** atributos individuais, raridade, refinamento e durabilidade entram como campos novos da instância, que já tem identidade própria e viaja inteira entre espaço, equipamento e save. `StacksWith` é o único ponto que decide se dois itens são iguais. `attack` associa arma e perfil de ataque: é validado, mas **nenhuma regra o lê** e os controles não mudaram. Nenhum desses sistemas foi implementado.

## Decisões

1. **Identidade:** `entidade:número`, com contador salvo e nunca reaproveitado. É determinística: a mesma sessão gera os mesmos identificadores.
2. **Arrumar** (mover, juntar, dividir) não custa tempo. Mover para espaço vazio move; sobre o mesmo item junta até o limite, e o resto fica; sobre outro item, troca.
3. **Dividir** exige espaço vazio e deixa ao menos uma unidade na pilha original. A parte nova recebe identidade nova.
4. **Equipar, tirar e usar** têm intervalo próprio, separado do intervalo do ataque, e são recusados durante a preparação de um golpe ou habilidade.
5. **Substituir** põe o item antigo no espaço que o novo deixou. Como equipamento não empilha, esse espaço sempre existe: a troca funciona com o inventário cheio e nunca perde um item. A recusa por falta de espaço, pedida na autorização, ocorre ao **tirar** um equipamento (`INVENTORY_FULL`), único caso em que pode faltar espaço.
6. **Bônus** não são guardados: são somados a cada leitura a partir do que está equipado. Não há como acumular nem sobrar.
7. **Vida e energia máximas:** um máximo maior não cura; um menor reduz o excesso. Numa substituição a conta é feita uma vez, com o conjunto final. Tirar e recolocar, portanto, nunca dá vida.
8. **Consumir:** os efeitos são aplicados e só então a quantidade diminui. Se nada mudaria (vida e energia cheias), recusa com `NO_EFFECT` e o item fica. Repetir o pedido cai no intervalo e não consome outro.
9. **Recusas** devolvem um código e deixam o estado intacto.
10. **Requisito de nível** é conferido ao equipar e ao usar.
11. **Derrota** não faz perder itens; quem está caído não usa nem arruma.
12. **Save `0.7.0`** guarda identidade, quantidade, lugar, contador e intervalo. Campos incoerentes são recusados na leitura.
13. **Migração explícita:** um save `0.6.0` do mesmo cenário vira `0.7.0` por `migrate` (F7), com cópia `pre-items`; o original não muda. Valem os itens **do save**, não os do cenário novo: os guardados viram pilhas e os equipados continuam equipados. Se algum item não couber (`SAVE_ITEMS_DO_NOT_FIT`) ou tiver sumido ou mudado no catálogo (`SAVE_OTHER_SCENARIO`), a migração inteira é recusada; nada é descartado em silêncio.

## Cliente

- **Tecla `I`** abre e fecha (configurável em `controls.json`); `Esc` fecha o painel quando aberto e, fechado, sai do jogo como antes.
- **Painel:** lugares de equipamento, espaços com ícone e quantidade, descrição com bônus, efeito e requisito, atributos atuais (entre parênteses, o que vem do equipamento) e linha de aviso.
- **Mouse:** clique seleciona; clique duplo equipa, tira ou usa; botões `Equipar`/`Tirar`/`Usar`, `Mover` e `Dividir` com quantidade.
- **Preservado:** movimento, ataque, habilidades e a barra funcionam com o painel aberto. `F`, `G` e `C` continuam: equipar o próximo que couber num lugar livre, tirar a arma, usar o primeiro consumível.
- **Troca:** `panel_script` em `region.gd` e `item-looks.json` podem ser substituídos sem tocar no Core. Um `visual` desconhecido vira um quadrado.

## GOV-005

Avaliação com o que já está no repositório e o conhecimento geral das ferramentas, **sem pesquisa externa, download ou instalação**: os addons de inventário para Godot guardam e decidem no cliente, e os sistemas de outros motores não servem a um Core em C# autoritativo e determinístico. Os itens do B2, `Battle.Derive`, os efeitos do 047-B e a infraestrutura de saves e replay cobrem o necessário.

**Decisão:** implementação própria sobre o que existe, sem dependências novas.

## Validação

| Item autorizado | Onde |
|---|---|
| Inventário vazio e cheio | `ItemTests`, cenários `v8-*` recusados |
| Empilhar, dividir, mover | `ItemTests`, `test_items.py`, Godot `items` |
| Equipar, substituir, tirar | `ItemTests`, `test_items.py`, Godot `items` |
| Requisitos inválidos | `ItemTests`, cenários `v8-*`, Godot `items` |
| Bônus aplicados e removidos | `ItemTests` (20 trocas seguidas), `test_items.py` |
| Consumíveis | `ItemTests`, `test_items.py`, Godot `items` |
| Recusas sem perda nem duplicação | `ItemTests` (estado e save idênticos; 6.000 comandos aleatórios), Godot `items` |
| Salvar, carregar, migrar | `ItemSaveTests` (a cada tick, 18 adulterações, migração), `test_items.py`, Godot `items` |
| Combate e habilidades | `test_items.py` (poção no meio da luta, oito sessões aleatórias) |
| Simulation Lab | suítes do laboratório, sem mudança nos resultados |

O validador independente (`validate_items.py`) refaz tudo em Python, sem código C#: identidades, quantidades, lugares, bônus, vida, energia e a **lista inteira de eventos**. A cada comando confere que nada surgiu nem sumiu, e acusa 14 adulterações diferentes do arquivo de referência.

**Defeitos encontrados e corrigidos neste lote:** a migração falhava em personagens sem recargas (achado por `ItemSaveTests`); o clique duplo agia sobre o item selecionado antes, não sobre o clicado (achado pela suíte Godot); o painel cobria o personagem e mal mostrava os espaços vazios (achado nas capturas de tela).

## Limitações conhecidas

1. O Simulation Lab confirma que as fórmulas não mudaram, mas não simula inventários do `0.8.0`.
2. As criaturas têm inventário vazio e não usam itens.
3. Itens não mudam de dono: não há drops, coleta, Ouro, troca ou descarte.
4. O evento de cura informa o valor nominal do item (40), mesmo quando a vida chega ao máximo antes disso; a vida resultante é a correta.
5. Equipar não muda a aparência do personagem (048-C), e a arma não muda o ataque usado.
6. O painel não tem arrastar e soltar, ordenação automática nem comparação com o item equipado.
7. Ícones são formas simples geradas por código.
8. Dois itens com a mesma quantidade e definição são iguais: ainda não há atributo individual.
9. Um save anterior ao `0.6.0` precisa passar pelas migrações intermediárias.
10. Os tempos medidos são desta máquina; sem medição de GPU.
11. Permanecem as limitações do 047-B não citadas aqui. A regeneração de energia continua ausente.

## Roteiro de aceitação humana

Execução: `godot --path game/client res://region.tscn` (com `REA_DOTNET` definido e a solução compilada, como em `game/README.md`).

| ID | Verificação | Esperado |
|---|---|---|
| IT01 | Pressionar `I` duas vezes | O painel abre e fecha; personagem e barra de habilidades ficam visíveis |
| IT02 | Clicar na Lâmina Curta | Nome, descrição, +6 ataque e +1 força |
| IT03 | Clicar em `Equipar` | A lâmina vai para o lugar da arma; o ataque sobe 8 |
| IT04 | Logo em seguida, tentar equipar o colete | “Ainda não”; um segundo depois, funciona |
| IT05 | Equipar o colete com a vida cheia | Vida máxima sobe 20; a vida atual não muda |
| IT06 | Equipar o Cajado com a Lâmina equipada | Trocam de lugar; nenhum item some |
| IT07 | Tentar a Lâmina Longa no nível 1 | Recusa por nível, com aviso |
| IT08 | `Dividir` o gel e depois `Mover` uma pilha sobre a outra | Divide na quantidade escolhida e junta de volta, somando 12 |
| IT09 | Usar um Tônico ferido e depois com vida e energia cheias | O primeiro cura e gasta um; o segundo é recusado e não gasta |
| IT10 | Usar a Poção de Fúria e lutar | +40% de ataque por 10 s, com o tempo na tela |
| IT11 | Andar, atacar e usar `1` a `7` com o painel aberto | Tudo continua funcionando |
| IT12 | Salvar (F5), mudar itens e carregar (F9) | Volta exatamente ao inventário salvo |
| IT13 | Com um save do 047-B, pressionar F7 | Migra para o slot `items` com todos os itens; o save `abilities` permanece |
| IT14 | Avaliação geral | Observações livres sobre clareza, tamanho, cliques e textos |

## Pendências

- `BACKLOG-046B-GOLEM-001` — queda do golem em terreno irregular. `PENDING / NOT_AUTHORIZED_TO_IMPLEMENT`.
- `BACKLOG-045B-CAM-001` — não implementado.
- `BACKLOG-047A-RANGED-VISUAL-001` — origem do feixe e mãos do ataque à distância. `PENDING / NOT_AUTHORIZED_TO_IMPLEMENT`.
- LOTE-048-B (drops, coleta e Ouro) e LOTE-048-C (modelos visuais) dependem de autorização.

## Fechamento da validação

`python -B game/tools/ci.py --reproducible` (SDK 10.0.405, Godot 4.7.2, perfil Econômico): **PASS** na primeira execução completa, 85 etapas, sem processos remanescentes, com compilação idêntica em dois diretórios e sem avisos.

| Verificação | Resultado | No 047-B |
|---|---|---|
| Testes do Core / Persistência / SimLab | 408 / 112 / 53, sem falhas | 362 / 90 / 53 |
| Validador independente de contratos | 1.088/1.088 | 909/909 |
| Testes do validador | 23 | 21 |
| `test_items.py` (novo) | 3.385 | — |
| `test_abilities.py` / `test_combat.py` / `test_behaviour.py` | 4.469 / 4.017 / 2.227 | iguais |
| Protocolos cliente / espaço / terreno / região | 1.256 / 855 / 528 / 1.578 | iguais |
| Godot `items` (nova) | 110 | — |
| Godot `abilities` / `combat` / `behaviour` | 103 / 70 / 56 | iguais |
| Godot `region` / `humanoid` / `creatures` / `region-persistence` | 2.147 / 156 / 327 / 44 | iguais |
| Godot `terrain` / `terrain-persistence` | 3.341 / 83 | iguais |
| Godot `robustness` / `movement` | 506 / 2.399 | iguais |
| Simulation Lab: ponta a ponta / validador | 72/72 / 644/644 | iguais |

**Recursos:** menor memória livre 6.317 MiB (piso de 2.048); maior pico de uma etapa 393 MiB (testes contidos). Com 60 criaturas, um pedido de 8 ticks levou 5,4 ms em média, 15,1 ms no percentil 95 e 70,3 ms no máximo.

**Verificação visual:** execuções em janela com capturas mostraram o painel, a recusa e o uso de consumível; a versão final do texto dos lugares de acessório vazios não foi revista em janela. Isso não substitui o aceite humano.
