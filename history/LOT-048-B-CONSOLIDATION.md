# LOTE-048-B — Recompensas das criaturas, itens no chão, Ouro e coleta

**Estado:** `LOCAL_CONSOLIDATED / HUMAN_ACCEPTANCE_RECORDED / VERIFIED_WITH_CAVEATS`
**Base:** `v0.1.71-lot048a` (`eb68fba8bd8af23cf40395a9ed5292a8674e8ca6`). Tag desta entrega: `v0.1.72-lot048b`. Sem push.
**Fonte:** `SRC-068`, autorização do proprietário (20/12/2026).
**Parâmetros, tabelas e valores:** `EXPERIMENTAL`. Não são balanceamento definitivo.
**Decisões do proprietário:** [drops, raridade/atributos e refinamento](../decisions/LOT-048-B-DECISIONS.md), com o confronto documental (nenhum conflito com decisão `APPROVED`).

## Escopo e resultado

| Conceito | Onde fica |
|---|---|
| Tabela de recompensa por criatura | bloco `loot` do cenário (`lifetime`, `range`, `tables`) |
| Sorteio, drops, coleta, Ouro, expiração | `game/src/Rea.Core/Spatial/Loot.cs` |
| Item coletado | instância do LOTE-048-A, criada na coleta |
| Aparência, nome, cor e rótulo de raridade | `client/item-looks.json` (só apresentação) |

- **Contratos novos:** cenário, resultado e protocolo do cliente `0.9.0`; save `0.8.0`. Os cenários anteriores dão os mesmos resultados dos arquivos de referência.
- **Comandos:** `collect` (um drop), `collect-nearby`, `auto-pickup` (liga e desliga).
- **Eventos:** `dropped`, `collected`, `expired`.
- **Preservado:** XP e fórmulas de combate e progressão.

## Tabelas do Vale (`EXPERIMENTAL`)

Prazo de cada drop: 3.600 ticks (2 min). Alcance de coleta: 2 m. Nenhum item novo.

| Criatura | Ouro | Itens (chance; quantidade) |
|---|---|---|
| `slime-a` | 0–6 | Gel de Slime (70%; 1–3), Tônico (20%; 1) |
| `slime-b` | 8–15 | Gel de Slime (100%; 2–4), Poção de Fúria (30%; 1), Amuleto da Sorte (10%; 1) |
| `golem` | 20–40 | Tônico (100%; 1–2), Lâmina Longa (20%; 1), Colete Acolchoado (15%; 1) |

## Configuração

| Campo | Significado | Limite |
|---|---|---|
| `lifetime` | ticks que o drop permanece | 1 a 27.000 |
| `range` | alcance de coleta, em micrômetros | 0 a 10 m |
| `tables[].entity` | criatura | uma tabela por criatura |
| `tables[].gold` | `min` e `max` | até 1.000.000 por drop |
| `tables[].items[]` | `item`, `chance` (milésimos; 1000 = garantido), `min`, `max` | 8 entradas; `max` até a pilha do item |

Outros limites: 256 drops no chão (acima disso o mais antigo expira) e saldo de Ouro até 999.999.999.999.

## Regras

1. **Uma vez por derrota:** só criatura derrotada por personagem deixa recompensa, seja por ataque, habilidade, área ou dano periódico. Depois de ressurgir, pode deixar de novo.
2. **Sorteio:** usa o gerador determinístico do Core, o mesmo do restante do jogo: primeiro o Ouro, depois cada item na ordem da tabela. A posição não usa sorte.
3. **Lugar:** o do corpo ou um dos oito pontos a 0,6 m dele em cada eixo, sempre alcançável a pé em linha reta a partir do corpo.
4. **Coleta:** exige alcance em três dimensões **e** caminho reto caminhável; não atravessa obstáculo.
5. **Tudo ou nada por drop:** completa pilhas e cria no máximo uma pilha nova. Se não couber, o drop fica no chão até caber ou expirar.
6. **Coletar próximos:** pega tudo o que couber, na ordem em que caiu; se nada for coletado, informa o motivo.
7. **Automática:** opcional, gratuita, desligada por padrão; roda no fim de cada tick.
8. **Identidade:** `drop:N`, com contador salvo e nunca reaproveitado. Equipamento coletado recebe identidade de instância nova.
9. **Ouro:** guardado no Core por personagem; só entra por coleta válida. No teto, o drop fica no chão (`GOLD_LIMIT`).
10. **Tempo:** o prazo é contado em ticks; com o jogo fechado nada corre.
11. **Custo de ação:** coletar não tem intervalo nem impõe recuperação.
12. **Save `0.8.0`:** drops (identidade, origem, quantidade, posição, prazo), contador, Ouro, coleta automática e estado do gerador.
13. **Migração explícita:** um save `0.7.0` do mesmo cenário vira `0.8.0` por `migrate` (F7), com cópia `pre-loot`; o original não muda. Começa com Ouro 0 e chão vazio; criaturas já caídas não deixam nada.

Recusas novas: `UNKNOWN_DROP`, `DROP_UNREACHABLE`, `NOTHING_TO_COLLECT`, `GOLD_LIMIT`. Toda recusa deixa o estado intacto.

## Cliente

- Drops visíveis no chão, com nome, quantidade e cor; o Ouro aparece como valor.
- Clique esquerdo num drop coleta; `Z` coleta os próximos; `V` ou a caixa “Coleta automática” no inventário liga e desliga.
- O inventário (`I`) mostra o saldo de Ouro e, na descrição do item, o rótulo de raridade configurado.

## GOV-005

Avaliação com o que já está no repositório e o conhecimento geral das ferramentas, **sem pesquisa externa, download ou instalação**: os addons de drops para Godot decidem no cliente e não servem a um Core em C# autoritativo e determinístico. Catálogo, inventário, instâncias, gerador determinístico, navegação e saves já existentes cobrem o necessário.

**Decisão:** implementação própria sobre o que existe, sem dependências novas.

## Validação

| Item autorizado | Onde |
|---|---|
| Probabilidades e recompensas garantidas | `LootTests` (120 sementes), `test_loot.py` |
| Derrotas repetidas após ressurgimento | `LootTests`, `test_loot.py`, Godot `loot` |
| Dano periódico e múltiplas derrotas | `LootTests` (área e dano periódico) |
| Coleta manual e automática | `LootTests`, `test_loot.py`, Godot `loot` |
| Inventário cheio | `LootTests`, cenário `v9-inventory-full` |
| Empilhamento e identidade de equipamentos | `LootTests` |
| Expiração | `LootTests`, `test_loot.py`, arquivo de referência `loot-fight` |
| Prevenção de duplicação | `LootTests`, `LootSaveTests`, replay independente |
| Salvamento, carregamento e migração | `LootSaveTests` (a cada tick, 16 adulterações, migração), `test_loot.py` |
| Regressões dos sistemas anteriores | CI completa |

O validador independente (`validate_loot.py`) refaz sorteio, lugares, coleta, Ouro e expiração em Python, sem código C#, e acusa 15 adulterações diferentes do arquivo de referência.

**Defeitos encontrados e corrigidos neste lote:** o cliente lia o alcance de coleta de um estado parcial, que não o traz, e o Godot saía com código 0 apesar do erro de script (a CI agora falha nesse caso); os nomes de dois drops vizinhos eram desenhados um sobre o outro e a nova dica de teclas saía cortada (os dois achados nas capturas de tela em janela).

## Limitações conhecidas

1. Aceite humano pendente; nenhum resultado humano é presumido.
2. Só personagens coletam; criaturas não coletam nem usam itens.
3. Não há descarte de itens, e o Ouro ainda não tem uso.
4. Sem filtros: a coleta automática e a próxima pegam tudo o que couber.
5. `Z` e `V` são fixas; não estão em `controls.json`.
6. Drops são formas simples com texto; os nomes de drops próximos são empilhados, e muitos no mesmo ponto formam uma coluna alta.
7. Raridade é só rótulo na apresentação.
8. O Simulation Lab não simula recompensas do `0.9.0`.
9. Um save anterior ao `0.7.0` precisa passar pelas migrações intermediárias.
10. Os tempos medidos são desta máquina; sem medição de GPU.
11. Permanecem as limitações do 048-A não resolvidas aqui.

## Encerramento documental — aceite humano

O parecer humano geral sobre o 048-B (com o R1 e o R2) foi satisfatório, com evidências visuais apresentadas pelo proprietário. O aceite é registrado como `HUMAN_ACCEPTANCE_RECORDED / VERIFIED_WITH_CAVEATS`. É uma avaliação geral: **nenhum resultado individual é inferido para `LO01`–`LO14`**. Evidências automatizadas, limitações, a ocorrência do GateGuard registrada no R1 e o caráter `EXPERIMENTAL` dos parâmetros permanecem inalterados. Decisão final e diretrizes futuras: [encerramento](../decisions/LOT-048-B-CLOSURE-DECISIONS.md).

## Controles

- Nada foi baixado, instalado ou publicado; sem push.
- Raridade avançada, atributos aleatórios, refinamento, fabricação, comércio, monetização, multiplayer e visual de equipamentos (048-C) não foram implementados.
- Toolkit, Frente A, gates e pendências anteriores inalterados.

## Roteiro de aceitação humana

Execução: `godot --path game/client res://region.tscn` (com `REA_DOTNET` definido e a solução compilada, como em `game/README.md`).

| ID | Verificação | Esperado |
|---|---|---|
| LO01 | Derrotar o slime reativo (`slime-b`) | XP sobe sozinho; Ouro e gel aparecem no chão, com nome |
| LO02 | Abrir o inventário antes de coletar | Ouro 0; nada foi parar no inventário |
| LO03 | Clicar num drop estando perto | Ele é coletado; o Ouro ou o item aparece no inventário |
| LO04 | Clicar num drop de longe | Recusa por alcance; o drop fica |
| LO05 | Pressionar `Z` sobre vários drops | Todos os próximos são coletados |
| LO06 | Pressionar `Z` sem nada perto | Aviso; nada muda |
| LO07 | Ligar a coleta automática (`V` ou caixa) e andar sobre drops | São coletados sozinhos; desligada, não são |
| LO08 | Encher o inventário e coletar um item | Aviso de inventário cheio; o item continua no chão |
| LO09 | Deixar um drop por 2 minutos | Ele some |
| LO10 | Esperar o slime ressurgir e derrotá-lo de novo | Nova recompensa, uma só |
| LO11 | Salvar (F5) com drops no chão, coletar e carregar (F9) | Drops, Ouro e inventário voltam como estavam |
| LO12 | Fechar o jogo depois de salvar, reabrir e carregar | Os drops continuam, com o mesmo tempo restante |
| LO13 | Com um save do 048-A, pressionar F7 | Migra para o slot `loot` com os itens, Ouro 0 e chão vazio |
| LO14 | Avaliação geral | Observações livres sobre visibilidade, cliques, textos e ritmo |

## Pendências

- `BACKLOG-046B-GOLEM-001` — queda do golem em terreno irregular. `PENDING / NOT_AUTHORIZED_TO_IMPLEMENT`.
- `BACKLOG-045B-CAM-001` — não implementado.
- `BACKLOG-047A-RANGED-VISUAL-001` — origem do feixe e mãos do ataque à distância. `PENDING / NOT_AUTHORIZED_TO_IMPLEMENT`.
- Filtros de coleta, raridade, atributos adicionais e refinamento. `PENDING / NOT_AUTHORIZED_TO_IMPLEMENT`.
- LOTE-048-C (modelos visuais de equipamentos) depende de autorização.

## Fechamento da validação

`python -B game/tools/ci.py --reproducible` (SDK 10.0.405, Godot 4.7.2, perfil Econômico): **PASS**, 93 etapas, sem processos remanescentes, com compilação idêntica em dois diretórios e sem avisos. A CI rodou duas vezes, ambas com PASS; a segunda, depois das correções de tela, é a registrada abaixo.

| Verificação | Resultado | No 048-A |
|---|---|---|
| Testes do Core / Persistência / SimLab | 441 / 130 / 53, sem falhas | 408 / 112 / 53 |
| Validador independente de contratos | 1.252/1.252 | 1.088/1.088 |
| Testes do validador | 25 | 23 |
| `test_loot.py` (novo) | 5.245 | — |
| `test_items.py` / `test_abilities.py` / `test_combat.py` / `test_behaviour.py` | 3.385 / 4.469 / 4.017 / 2.227 | iguais |
| Protocolos cliente / espaço / terreno / região | 1.256 / 855 / 528 / 1.578 | iguais |
| Godot `loot` (nova) | 72 | — |
| Godot `items` / `abilities` / `combat` / `behaviour` | 110 / 103 / 70 / 56 | iguais |
| Godot `region` / `humanoid` / `creatures` / `region-persistence` | 2.147 / 156 / 327 / 44 | iguais |
| Godot `terrain` / `terrain-persistence` | 3.341 / 83 | iguais |
| Godot `robustness` / `movement` | 506 / 2.399 | iguais |
| Simulation Lab: ponta a ponta / validador | 72/72 / 644/644 | iguais |

**Recursos:** menor memória livre 4.156 MiB (piso de 2.048); maior pico de uma etapa 394 MiB (testes contidos). No `test_loot.py`, com 60 criaturas, um pedido de 8 ticks levou 5,3 ms em média, 15,6 ms no percentil 95 e 72,0 ms no máximo.

**Verificação visual:** a suíte `loot` rodou em janela (72 verificações), com capturas do chão e do inventário; os nomes dos drops e a ajuda aparecem legíveis e inteiros. Isso não substitui o aceite humano.
