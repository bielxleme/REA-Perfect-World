# LOTE-045-B — Terreno, gravidade e colisões (Frente B)

**Estado:** `LOCAL_CONSOLIDATED / HUMAN_ACCEPTANCE_RECORDED / VERIFIED_WITH_CAVEATS` (aceite humano e ressalva da câmera registrados em [LOTE-045-B-R1](LOT-045-B-R1-CAMERA.md); o texto abaixo é o original e a câmera descrita em D45B-09 foi refinada pelo R1: o `SpringArm3D` foi substituído por consulta direta equivalente)
**Versão:** `v0.1.64-lot045b`
**Base:** `v0.1.63-lot045a`, commit `b6d4b1061068bdf5775a5b96b39ee9dc6fd36667`.
**Fonte:** `SRC-057`, autorização do proprietário (18/12/2026) e a retomada que decide: *entidades vivas bloqueiam a passagem, mas não servem de plataforma de apoio nesta etapa; pontes, cavernas e sobreposições verticais ficam adiadas*. Conteúdo original e sintético; nada aqui é dado, regra ou constante do Perfect World.

## Decisões

- **D45B-01 — Geometria única.** O terreno (`rea.terrain 0.1.0`) é dado do cenário: altura-base mais até 256 superfícies retangulares, planas ou em rampa linear em um eixo, em inteiros (1 m = 1.000.000 unidades). Vale a mais alta das superfícies sob a base do corpo. O Core, o validador independente e o cliente leem a mesma geometria; o cliente só a desenha. Nenhuma apresentação entra no contrato.
- **D45B-02 — Altura do corpo.** O corpo é uma coluna de meia-largura `radius`; a altura de apoio é o máximo do terreno sob o quadrado da base. Os pés seguem o terreno ao andar (sobe até `stepUp`, desce até `stepDown`; além disso, cai).
- **D45B-03 — Gravidade e salto.** `vz = max(vz − gravity, −maxFall)` por tick; pouso quando `z + vz ≤ apoio` com `vz ≤ 0`. O comando `jump` só vale no chão (`NOT_GROUNDED` no ar) e não mexe no intervalo de combate. Sem dano de queda e sem voo.
- **D45B-04 — Colisão.** Cada eixo é percorrido em sub-passos de até 0,25 m, X e depois Y; ao encontrar bloqueio, uma bisseção inteira leva o corpo exatamente até encostar (sem fresta, sem atravessar, em qualquer velocidade) e o outro eixo continua (deslizamento). Uma rampa mais íngreme que `maxGradient` (milésimos; 1000 = 45°) só deixa subir até a altura dos pés, ou seja, se comporta como parede, independentemente do tamanho do passo. Bordas do mundo no centro do corpo, a 0,5 m.
- **D45B-05 — Entidades.** Criaturas e o personagem vivos bloqueiam por coluna (|dx| < 2·raio e |dy| < 2·raio, qualquer altura); **não** servem de apoio. Derrotados não bloqueiam. Ordem de índice por tick. Cenário que começa com corpos sobrepostos é recusado (`ENTITY_OVERLAP`).
- **D45B-06 — Parâmetros `EXPERIMENTAL`.** `gravity 27.778`/tick², `jumpSpeed 247.000`/tick, `maxFall 400.000`/tick, `stepUp 300.000`, `stepDown 300.000`, `radius 300.000`, `maxGradient 1000`; salto de ≈ 0,976 m de altura em 17 ticks. Nenhum é regra oficial. Aceitação conceitual não substitui validação técnica nem humana.
- **D45B-07 — Contratos e saves.** Novos: `rea.scenario`/`rea.result`/`rea.client 0.4.0` e `rea.save 0.3.0` (= 0.3.0/0.2.0 mais `terrain`, `physics`, comando `jump`, `z` livre, `vz`, `grounded`). Os anteriores e seus resultados de referência não foram alterados; um save 0.2.0 continua carregando no cenário plano. Um cenário plano continua sendo servido como `0.3.0`.
- **D45B-08 — Migração explícita.** Save 0.2.0 → slot novo 0.3.0 pelo `SaveStore.MigrateToTerrain` (F7), com backup `*.pre-terrain.bak` conferido e transação. O tick volta a 0, o tempo restante do intervalo de combate é preservado e o personagem pousa no terreno; recusa com `SAVE_OTHER_SCENARIO`, `SAVE_ALREADY_TERRAIN`, `SAVE_NOT_PLACEABLE` ou, se a posição migrada sobrepõe outro corpo, `ENTITY_OVERLAP`. Um save plano nunca é tocado por uma sessão de terreno (`SAVE_NEEDS_MIGRATION` ao carregar; `SAVE_INCOMPATIBLE` ao salvar por cima).
- **D45B-09 — Câmera.** `SpringArm3D` nativo do Godot, com forma esférica e uma camada de colisão própria que só a câmera consulta; as peças desenhadas do terreno estão nessa camada. A física do Godot não decide posição de nenhum personagem.

## GOV-005 — recursos existentes

Nenhuma dependência nova.

- **Usado:** `SpringArm3D` (e `SphereShape3D`, `StaticBody3D`) do Godot `4.7.2` para a câmera; API de backup do SQLite (`Microsoft.Data.Sqlite`) para a migração; tick de física do motor, como no 045-A.
- **Avaliado e não usado:** `CharacterBody3D`/`move_and_slide` e o motor de física do Godot para a lógica, porque usam ponto flutuante, variam com o quadro e a autoridade é do Core (determinismo, replay, qualquer FPS). Ferramentas de terreno e mapas externos: sem necessidade; o terreno de teste é original e gerado por `make_fixtures.py`.
- **Proveniência:** os schemas 0.4.0/0.3.0 foram derivados dos 0.3.0/0.2.0 por `game/tools/derive_contracts_0_4.py` (avulso, fora da CI; valem os schemas gerados, conferidos pelos fixtures válidos e inválidos).

## Implementação

| Parte | Onde | Resumo |
|---|---|---|
| Física | `game/src/Rea.Core/Spatial/Ground.cs`, `Field.cs`, `Model.cs` | `Terrain`, `Surface`, `Physics`; `Body` com `Vz`/`Grounded`; sub-passos, bisseção, apoio e queda; `Jump`. Sem `Physics`, o 045-A roda inalterado. |
| Contratos | `game/contracts`, `Rea.Contracts` | Schemas 0.4.0/0.3.0; leitura rigorosa de terreno (limites, eixo, mundo) e de física (inclusive `MaxGradient × SubStep ≤ StepUp`); salto só com física. |
| Migração | `SpatialMigration.ToTerrain`, `SaveStore.MigrateToTerrain` | Ver D45B-08. |
| Host | `Rea.ClientHost/SpatialHost.cs` | `Version` por instância; `terrain`/`physics` só nas respostas completas; `jump`; `RpgViolation` tratada. |
| Cliente | `client/terrain.gd`, `terrain.tscn`, `prediction.gd`, `terrain-scenario.json`, `controls.json` | Área de 10 × 10 m (escada, rampa suave, rampa íngreme, caixas, parede, plataforma); previsão com a física inteira do Core; tecla `E`. |
| Validação | `game/tools/validate_contracts.py`, `test_terrain.py`, `client/terrain_autoplay.gd` | Port independente da física em Python; protocolo e2e; suítes `terrain` e `terrain-persistence` no Godot. |

## Evidência (local, perfil Econômico, contenção inalterada)

Resultado da execução final de `python -B game/tools/ci.py --reproducible`: ver "Resultado da CI" ao fim deste arquivo.

| Critério | Resultado |
|---|---|
| Rampas, degraus, rampa íngreme (parede), caixa, plataforma, bordas, queda | Testes do Core (`TerrainTests`, 22) e do validador independente |
| Salto e aterrissagem determinísticos; segundo salto recusado | Core, validador, host (`NOT_GROUNDED`) e cliente (previsão = Core) |
| Nada atravessa parede fina, nem a 100 m/s, nas 256 direções | Core, validador e cliente (`_pure_terrain`) |
| Entidades vivas bloqueiam e não são apoio; sem sobreposição em 10.000 ticks aleatórios | Core |
| Determinismo e replay; lotes de 1, 3 e 8 ticks; dois processos e Headless | Idênticos, byte a byte |
| Mesmo resultado de 20 a 240 FPS (com saltos) | Cliente (`terrain`) |
| Previsão × Core em ticks aleatórios com saltos (CI: 10.000) | 0 divergências (criaturas paradas, previsão exata) |
| Câmera encurta atrás de parede e volta ao ar livre | Cliente (`_camera`) |
| Salvar no ar, carregar; migração plano → terreno pela interface | Cliente (`terrain-persistence`) e `test_terrain.py` |
| Contratos, saves e resultados anteriores | Preservados. Um teste do 045-A (`Tampered_save_is_refused`) trocou `0.3.0` por `0.4.0` como "versão futura", pois `0.3.0` passou a existir para o save |

## Limitações

- A previsão exata com criaturas em movimento não é provada (elas decidem no host); por isso a comparação de 10.000 ticks usa criaturas paradas (`--static`), e o resto é contado à parte como divergência corrigida pelo Core.
- Altura máxima do mundo de 100 m; no máximo 256 superfícies; sem pontes, cavernas, sobreposições verticais, pisos que se movem, água, dano de queda, voo ou natação.
- O corpo é um quadrado de lado `2·radius` para altura e uma coluna para entidades; não há inclinação do personagem.
- A câmera usa o motor de física do Godot apenas para consulta visual; o resultado não volta ao Core.
- Valores de física são `EXPERIMENTAL`; ajuste fino depende da validação humana.
- Aceitação humana final: terreno, gravidade, salto, colisões e movimentação considerados satisfatórios; transparência do personagem funciona. A câmera ainda se aproxima excessivamente em certas geometrias, limitação visual aceita pelo proprietário sem novo refinamento neste momento. Não há resultados individuais adicionais para MB01–MB09.

## Roteiro de validação humana (histórico concluído)

Abrir como em `game/README.md` (a cena inicial é a do terreno; o perfil Econômico encerra o jogo em 900 s; salve com F5 antes).

1. **MB01 — Terreno.** Ande pela área: escada e rampa suave sobem sem travar; o personagem acompanha a altura (a linha de estado mostra a altura).
2. **MB02 — Rampa íngreme.** A rampa mais alta funciona como parede até a altura dos pés: não dá para subir andando.
3. **MB03 — Salto.** `E` salta; o segundo `E` no ar não faz nada e aparece `NOT_GROUNDED`; o Espaço continua atacando e o salto não muda o intervalo do ataque.
4. **MB04 — Aterrissagem.** Salte sobre as caixas e a plataforma: pousa em cima quando a altura permite; cai ao sair da borda, sem dano.
5. **MB05 — Paredes e deslizamento.** Corra em diagonal contra a parede e as caixas: desliza ao longo delas, sem atravessar, mesmo em movimento rápido.
6. **MB06 — Criaturas.** Elas bloqueiam a passagem, mas não é possível ficar em cima de uma.
7. **MB07 — Câmera.** Gire e aproxime com a roda perto da parede: a câmera encurta em vez de atravessar; ao sair, volta; rotação, acompanhamento e zoom como antes.
8. **MB08 — Saves.** Salte e salve no ar (F5); ande; F9 volta ao instante salvo, ainda no ar, e o salto termina. Com um save do 045-A em `field`, F7 o migra para `terrain`; o original continua abrindo em `field.tscn`.
9. **MB09 — Responsividade.** Compare "resposta visual" e "Core" na linha de estado e alterne WASD: deve continuar como no 045-A.
10. Registrar a impressão de cada item como aceite ou ajuste, quando houver evidência individual disponível.

## Encerramento R1/R2 e backlog

Os testes de `R1` e `R2` são validações direcionadas ao cliente/câmera; não substituem nem foram apresentados como nova execução da CI completa registrada para o lote original. O proprietário aceitou a limitação residual da câmera e decidiu não investir em refinamentos adicionais agora.

`BACKLOG-045B-CAM-001` — investigar refinamento visual de câmera em geometrias que ainda a aproximam excessivamente. Prioridade baixa; `PROPOSED / NOT_AUTHORIZED_TO_IMPLEMENT`. Não bloqueia o encerramento do LOTE-045-B nem autoriza o LOTE-045-C.

## Preservações

Contratos e saves anteriores, fórmulas, DEC-024–027, GOV-004/005, `GATE-001/002/003`, B6, monetização, Frente A e `contained.py` inalterados. 045-C, arte definitiva, voo, natação, monetização, multiplayer e B6 não iniciados. Sem push.

## Resultado da CI

`python -B game/tools/ci.py --reproducible` (perfil Econômico, piso de 2.048 MiB respeitado; as tentativas anteriores foram `BLOCKED` por RAM livre insuficiente no host e repetidas sem flexibilizar): **`PASS`**.

- Testes C#: Core 240, Persistence 55, SimLab 53; 0 falhas.
- Protocolo: cliente 1.256, espaço plano 855, **terreno 528** verificações; interrupção 81.
- Validação independente de contratos: 387/387; SimLab 72/72 e 644/644.
- Godot: suítes de grade e de campo do 045-A inalteradas; `terrain` 109 verificações e `terrain-persistence` 83, ambas com 0 divergências; verificação cruzada com o host: terreno 8, campo 24.
- Build reproduzível: assemblies idênticos em dois diretórios.
