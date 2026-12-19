# LOTE-045-C — Primeira região explorável (Vale dos Primeiros Passos)

**Estado:** `LOCAL_CONSOLIDATED / HUMAN_ACCEPTANCE_RECORDED / VERIFIED_WITH_CAVEATS`
**Base:** `v0.1.64-lot045b` (`d52fe590733b7e0154c256699779e8093cb406ba`). Tag desta entrega: `v0.1.65-lot045c`. Sem push.
**Fonte:** `SRC-060`, autorização do proprietário (19/12/2026).

## Escopo autorizado e o que foi feito

Transformar o ambiente geométrico experimental em uma primeira região explorável, com identidade visual própria, sem novos sistemas.

- Cenário original `first-steps-valley` (56 × 56 m, bacia, colinas, mesa elevada com rampa, quatro degraus de encosta, três trilhas, praça/acolhimento com fogueira, lampiões, placa, barraca, bancos e muro, 50 árvores, 16 rochas), moldura de montanhas ao redor, céu procedural, luz direcional com sombras e névoa leve.
- A região é um **segundo cliente** (`res://region.tscn`) sobre o mesmo Core. O cenário anterior (`res://terrain.tscn`, `terrain-scenario.json`) continua sendo a cena principal do projeto e **não foi alterado**, para testes e regressões.
- Nenhum sistema novo de combate, missões, multiplayer, monetização ou Studio. `BACKLOG-045B-CAM-001` **não** foi implementado. Frente A, Toolkit e gates intocados.

## Arquitetura: geometria visual separada das regras

| Camada | Arquivo | Papel |
|---|---|---|
| Gerador determinístico | `game/tools/make_region.py` | Produz o cenário do Core e o manifesto de apresentação a partir de uma semente (45); só `+ − * / sqrt` e RNG inteiro, saída idêntica byte a byte entre máquinas. `--check` regenera e compara. |
| Contrato do Core | `game/client/region-scenario.json` | `rea.scenario 0.4.0`, 241 superfícies (157 de terreno, 74 obstáculos), limite do contrato 256. Árvores, rochas e acampamento são pequenas superfícies-obstáculo. |
| Manifesto de apresentação | `game/client/region-art.json` | **Não é contrato do Core.** Lista props (tipo, posição, superfície que ocupam, giro, escala), caminhos, tour e o `sha256` do terreno ao qual pertence. |
| Tema visual substituível | `game/client/region_art.gd` | Desenha tudo (malha do chão, MultiMesh de árvores/rochas/arbustos/capim/flores, céu, luz). Trocar por outro tema não exige mexer em mecânicas. Sem manifesto, desenha todas as superfícies como terreno. |
| Cena | `game/client/region.gd`, `region.tscn` | Estende `terrain.gd`; usa o gancho novo `_build_scenery` de `main.gd` (cenas anteriores inalteradas). |

Coerência entre desenho, terreno autoritativo e colisões: a altura do tema, a malha visível e a colisão da câmera são comparadas com a altura do Core em 3.000 pontos (tolerância 0,003 m); o resultado nas execuções foi diferença **0,0**. Um achado importante: o Core usa `base` como piso, então a bacia abaixo de zero exigiu `base = −2 m` no gerador (a diferença de 0,378 m foi encontrada pelo teste de coerência e corrigida).

## Procedência dos recursos (GOV-005)

- **Nada foi baixado ou instalado.** Nenhum binário, textura, modelo, fonte ou som foi adicionado. Todo o conteúdo é original e procedural: formas geradas por código GDScript (malhas), texturas de ruído geradas em tempo de execução pelo `ShaderMaterial` e pelo `ProceduralSkyMaterial`, ambos do próprio Godot 4.7.2.
- **Avaliação de reaproveitamento:** reaproveitados o Core, `terrain.gd`/`field.gd`/`main.gd`, `Prediction`, `bridge.gd`, as suítes de autoplay, o validador independente, `make_fixtures.py` e `ci.py`. Ferramentas externas de geração de terreno ou bibliotecas de assets **não foram pesquisadas, baixadas nem executadas** (a regra não autoriza pesquisa externa nem instalação); a necessidade foi coberta pelos recursos nativos.
- Não há cópia ou recriação de mapas, nomes ou assets de terceiros. O cenário não reconstrói nenhuma região do jogo de referência.
- Capturas de tela usadas na revisão visual são locais (`%TEMP%`) e **não** foram versionadas.

## Orçamento e desempenho

Triângulos totais ≈ 45,6 mil (terreno 3.162, colisão da câmera 4.114), 32 nós de desenho, 12 MultiMesh, 1.812 instâncias, construção ≈ 112 ms; o teste impõe teto de 60.000 triângulos, 80 nós e 4.000 ms. Perfil Econômico respeitado. Médias de quadro do Godot em modo headless: 8,1 ms (p95 17,2 ms). **Não houve medição com GPU em CI**; uma revisão visual local numa GPU NVIDIA RTX 4050 não evidenciou problemas, mas isso não é métrica reprodutível.

## Validação automatizada (perfil Econômico)

- `python -B game/tools/ci.py --reproducible`: **PASS** (builds reproduzíveis entre diretórios, testes C#, persistência, simlab, determinismo duplo do Headless para `region-walk`, validador independente 432/432, todas as etapas Godot).
- Suíte `region` (Godot): **2.145 verificações, 0 divergências**; 10.001 ticks de entrada aleatória, 229 saltos; `terrain` 3.341 e `terrain-persistence` 83 (regressão do cenário anterior, após o refatoramento do `main.gd`) inalterados.
- `test_region.py` (protocolo): 1.578 verificações — arquivos gerados idênticos ao gerador; alturas iniciais iguais às do validador independente; todo obstáculo desenhado é parede (ou saltável) para o Core; os três caminhos andados de ponta a ponta em laço fechado, a trilha do prado terminando no topo da mesa; saves no ar e retomada no slot `region`; o slot da região não carrega no terreno do 045-B.
- Nova fixture dourada `region-walk` (cenário completo + resultado), conferida pelo validador independente em Python.

## Contratos e persistência

Nenhum contrato novo ou alterado: usa `rea.scenario/result/client 0.4.0` e `rea.save 0.3.0`; o slot de salvamento da região é `region` (não carrega saves de outro cenário). Saves e contratos anteriores preservados.

## Limitações conhecidas

1. Sem água, sem cavernas, pontes ou sobreposição vertical (adiados pelo 045-B).
2. As copas das árvores **não têm colisão da câmera**; a câmera pode atravessá-las (`BACKLOG-045B-CAM-001` segue pendente por decisão do proprietário).
3. Obstáculos são caixas para o Core; os visuais são arredondados — tolerância visual de até ≈ 0,2 m nas rochas; os troncos são inscritos na pegada quadrada.
4. O terreno é uma grade de rampas lineares em x; o degrau lateral entre fileiras chega a 0,27 m (limite duro 0,28 m, abaixo do `stepUp` de 0,3 m).
5. Parâmetros de `physics` seguem `EXPERIMENTAL`.
6. Acabamento artístico não é definitivo (formas simples, sem animação de vegetação).
7. Sem medição de GPU em CI.

## Aceitação humana registrada

Após a exploração humana, o proprietário declarou: **“Avançou bastante. Eu acredito que esteja tudo ok.”** O parecer é registrado como aceite geral com ressalvas, compatível com as limitações técnicas e visuais já documentadas.

Não foram fornecidos resultados individuais, novas medições ou evidências específicas para RA01–RA10. Este encerramento não atribui aprovação individual a cada linha do roteiro e não autoriza refinamentos visuais adicionais.

## Roteiro de aceitação humana (histórico concluído)

Execução: `godot --path game/client res://region.tscn` (o perfil Econômico encerra a sessão aos 900 s).

| ID | Verificação | Esperado |
|---|---|---|
| RA01 | Abrir a região | Herói no acolhimento, fogueira, lampiões, barraca e bancos visíveis |
| RA02 | Percorrer as três trilhas | Caminhos legíveis; sem prender em pedras ou árvores |
| RA03 | Subir a rampa até a mesa | Chega ao topo (3 m) e desce sem atravessar o chão |
| RA04 | Saltar e andar livre pelo prado | Salto e movimentação como no cenário anterior |
| RA05 | Encostar em árvores, rochas e no limite do mundo | Bloqueio coerente com o desenho |
| RA06 | Girar e aproximar a câmera | Sem atravessar o chão; copas podem ser atravessadas (limitação 2) |
| RA07 | Combate e criaturas | Comportamento experimental inalterado |
| RA08 | Salvar (F5) e carregar | Retoma no mesmo ponto no slot `region` |
| RA09 | Fluidez geral e aparência | Aprovação subjetiva do proprietário; observações livres |
| RA10 | Abrir `res://terrain.tscn` | Cenário experimental anterior intacto |

O roteiro permanece como referência do aceite realizado, sem resultados individualizados registrados.
