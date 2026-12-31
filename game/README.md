# REA — jogo (`0.0.1-E`, cliente gráfico experimental)

**Estado:** `EXPERIMENTAL`, somente dados sintéticos (LOTE-037 a LOTE-040). Nada aqui é dado, regra ou constante do Perfect World.
Registros, decisões e pesquisas GOV-005: [LOTE-037](../history/LOT-037-CONSOLIDATION.md) (fundação) e [LOTE-038](../history/LOT-038-CONSOLIDATION.md) (B2), [LOTE-039](../history/LOT-039-CONSOLIDATION.md) (B3, com uso do `Rea.SaveTool`), [LOTE-040](../history/LOT-040-CONSOLIDATION.md) (B4, com uso do `Rea.SimTool`). Fórmulas: [`rea.synthetic.basic 1.0.0`](../mathematics/LOTE-038-SYNTHETIC-FORMULAS.md) e [Simulation Lab](../mathematics/LOTE-040-SIMLAB-FORMULAS-AND-METRICS.md).

## Estrutura

| Caminho | Conteúdo | Depende de |
|---|---|---|
| `src/Rea.Core` | Regras puras e determinísticas (mover, vagar) e PRNG SplitMix64 | só a biblioteca base do .NET |
| `src/Rea.Core/Rpg` | B2: personagem, criatura, combate, itens, XP e nível; fórmulas plugáveis (`IFormulaSet`); `BattleState` retomável | só a biblioteca base (inclui `BigInteger`) |
| `src/Rea.Contracts` | Leitura estrita do cenário e escrita canônica do resultado | Core |
| `src/Rea.Headless` | `Rea.Headless <cenario.json>`: `0` aceito, `2` recusado | Contracts |
| `src/Rea.Persistence` | Saves SQLite WAL (`rea.save 0.1.0`): transações, integridade, migração e recuperação | Contracts, Microsoft.Data.Sqlite |
| `src/Rea.SaveTool` | Salvar, avançar, retomar e recuperar pela linha de comando | Persistence |
| `src/Rea.SimLab` | B4: lotes com sementes, fórmulas paramétricas, métricas exatas, relatório, checkpoints | Contracts (sem SQLite) |
| `src/Rea.SimTool` | Executar, verificar, reproduzir e exportar experimentos pela linha de comando | SimLab |
| `tests/Rea.Core.Tests`, `tests/Rea.Persistence.Tests`, `tests/Rea.SimLab.Tests` | xunit.v3 | Contracts, Persistence, SimLab |
| `src/Rea.Core/Spatial` | LOTE-045-A: espaço contínuo em inteiros e ticks fixos; o combate é o do B2 | só a biblioteca base |
| `contracts/` | JSON Schema 2020-12 `rea.scenario` e `rea.result` (`0.1.0`, `0.2.0`, `0.3.0`), `rea.save` (`0.1.0`, `0.2.0`), `rea.simlab.experiment` e `rea.simlab.report` `0.1.0`, respostas `rea.client` `0.1.0`, `0.2.0` e `0.3.0` | — |
| `src/Rea.ClientHost` | B5: processo que liga o cliente ao Core (`rea.client 0.2.0` desde o LOTE-041-R4: salvar, carregar e recuperar) | Persistence |
| `client/` | B5: cliente Godot `4.7.2` (GDScript), formas primitivas e `appearance.json`; canal não bloqueante (`bridge.gd`) | host, por stdin/stdout |
| `simlab/` | Experimento sintético de referência (`duel-basic.json`) | — |
| `fixtures/` | Entradas sintéticas válidas e inválidas, com o código de erro esperado; em `saves/`, documentos gravados por versões publicadas ([procedência](fixtures/saves/README.md)) | — |
| `tools/` | CI local, execução contida, validador independente e seus testes | toolkit (só importação) |

O Core não conhece arquivo, relógio, rede, renderização, persistência nem IA. O SQLite fica em `Rea.Persistence`, por fora; O Godot (LOTE-041) fica em outro processo e só recebe o estado pronto.

## Reproduzir

Requisitos: Windows x64, Python 3.13, .NET SDK `10.0.405` (fixado em `global.json`).

1. SDK: baixe `https://builds.dotnet.microsoft.com/dotnet/Sdk/10.0.405/dotnet-sdk-10.0.405-win-x64.zip`, confira o SHA-512
   `0f6f74b00a3a610520f722ae54ef00fdd5039df797eae23f42ed705a0d7d156759ca4aedbf888f5039d60d75e9a547e330e03e3f73a567a06c519fb09237c282`
   e extraia em uma pasta nova.
2. Validador: `pip install --require-hashes --only-binary :all: --target <pydeps> -r game/tools/requirements.lock`.
3. Da raiz do repositório:

```powershell
$env:REA_DOTNET = '<sdk>\dotnet.exe'
$env:REA_PYDEPS = '<pydeps>'
python -B game/tools/ci.py --reproducible
```

A CI faz restore em modo travado, auditoria de vulnerabilidades, build, testes, dois processos comparados byte a byte, rejeição, validação independente e um segundo build em outra pasta. Cada etapa roda sozinha no perfil Econômico (CPU 25%, 512 MiB, 8 processos, 900 s) e **bloqueia** com menos de 2.048 MiB de RAM livre. Desde o LOTE-041-R1 toda a árvore de processos fica no job; um descendente fora dele encerra a etapa como `BLOCKED`. Desde o LOTE-041-R2 a CI exige um interpretador convencional (python.org; `REA_PYTHON`): app da Microsoft Store, como raiz ou na árvore, é recusado. Desde o LOTE-041-R3 só são aceitas como raiz as ferramentas validadas (esse interpretador, `REA_DOTNET` e `REA_GODOT`). O supervisor não é uma sandbox universal: rotas não garantidas estão na [seção 2 do R3](../history/LOT-041-R3-CONSOLIDATION.md#2-escopo-da-garantia-itens-1-e-3).

Se o restore falhar com acesso a soquete proibido, o firewall do host está bloqueando o `dotnet.exe` do SDK extraído.

Iteração de desenvolvimento (CI-RES-01-B): `.\game\tools\ci.ps1 start -Selective` reaproveita somente as etapas cujos insumos comprovados são idênticos aos da última execução `PASSED` (registro selado, artefatos verificados por SHA-256 e bancos/seeds SQLite por `integrity_check`); `.\game\tools\ci.ps1 inputmap` imprime o mapa explícito de insumos e `reset -KeepBaseline` limpa o estado preservando a referência aprovada. O aceite de lote continua exigindo `start -Reproducible`, que executa todas as etapas. [Decisão](../decisions/CI-RES-01-B.md).

## Contratos

Mudança incompatível cria nova versão de schema; as anteriores são preservadas. O executável escolhe pela `version` declarada: `0.10.0` acrescenta a ida até um drop e os drops sem prazo (LOTE-048-B-R1: comando `fetch`, `lifetime` 0, prazo por criatura; save `0.9.0`), `0.9.0` acrescenta as recompensas (LOTE-048-B: `loot`, comandos `collect`, `collect-nearby` e `auto-pickup`; save `0.8.0`), `0.8.0` troca os itens por instâncias (LOTE-048-A: catálogo `items`, `inventory` por espaços, comandos `equip`, `unequip`, `use`, `move-item` e `split-item`; save `0.7.0`), `0.7.0` acrescenta as habilidades (LOTE-047-B: `abilities`, comando `ability`; save `0.6.0`), `0.6.0` é o ciclo de ataque (LOTE-047-A: `attacks`, comandos `attack` com perfil e `cancel`; save `0.5.0`), `0.5.0` acrescenta o comportamento das criaturas (LOTE-046-C: `behavior`; save `0.4.0`), `0.4.0` é o terreno (LOTE-045-B: `terrain`, `physics`, comando `jump`; save `0.3.0`), `0.3.0` é o espaço contínuo (LOTE-045-A, até 4 MiB), `0.2.0` segue o contrato B2; todo o resto, o `0.1.0`. `integer` segue o JSON Schema (`1.0` é aceito) e é lido do texto, sem arredondamento: `1.0000000000000000000000000000001` e `1e-400` são recusados. Nível, XP e recompensa (`0.2.0`) são texto decimal de precisão arbitrária. Chaves duplicadas, comentários, vírgula final, `NaN` e documentos acima de 1 MiB são recusados.

## Simulation Lab (B4)

A partir de `game/`, após o build:

```powershell
dotnet src/Rea.SimTool/bin/Release/net10.0/Rea.SimTool.dll run simlab/duel-basic.json report.json --checkpoint lab.ckpt --budget 50
dotnet src/Rea.SimTool/bin/Release/net10.0/Rea.SimTool.dll verify simlab/duel-basic.json report.json
dotnet src/Rea.SimTool/bin/Release/net10.0/Rea.SimTool.dll export simlab/duel-basic.json 0 3 run.json   # cenário 0.2.0 da rodada
python -B tools/validate_simlab.py simlab/duel-basic.json report.json
```

`run` devolve `3` enquanto faltar rodada (checkpoint salvo; repita o comando para continuar) e `0` ao gravar o relatório. Ctrl+C descarta a rodada em curso, salva o checkpoint e sai com `3`. Um segundo processo no mesmo checkpoint é recusado (`BUSY`).

## Cliente gráfico (B5)

Requer o Godot `4.7.2` padrão e a solução compilada. Da raiz do repositório:

```powershell
$env:REA_DOTNET = '<sdk>\dotnet.exe'
python -B game/tools/contained.py <godot.exe> --path game/client
```

**Para jogar ou aceitar com janela, use o [perfil interativo](#perfil-interativo-experimental-só-para-jogar-e-aceitar):** os 480 MiB do Econômico não bastam ao cliente com janela. `contained.py` aplica o perfil Econômico e encerra o jogo após 900 s. Em bloqueio, erro, saída diferente de zero, queda de processo da árvore ou alocação negada, ele grava saídas, motivo, códigos de saída e processos em `%USERPROFILE%\REA-private\supervisor-logs` (ou `REA_SUPERVISOR_LOGS`; nunca dentro do repositório), sem expiração, com nome do usuário, do computador, pasta pessoal e e-mails configurados no Git trocados por marcadores. Teclas: WASD/setas mover, Tab ou clique escolher alvo, Espaço atacar, 1–3 habilidades, F equipar, G tirar arma, C consumir, R reiniciar, Esc sair; roda do mouse aproxima. A aparência muda em `client/appearance.json` sem afetar regras (ou `-- --appearance <arquivo>`).

### Perfil interativo (`EXPERIMENTAL`, só para jogar e aceitar)

Separado do Econômico, que continua sendo o da CI e do `contained.py`. Só vale quando `tools/play.py` é executado, e só inicia o Godot de `REA_GODOT`. Da raiz, no PowerShell, com um Python convencional (não o da Microsoft Store):

```powershell
$env:REA_DOTNET = '<sdk>\dotnet.exe'
$env:REA_GODOT  = '<pasta>\godot.exe'

# Padrões: 1024 MiB, 3600 s, início com 2560 MiB livres
python -B game/tools/play.py $env:REA_GODOT --path game/client

# Outro orçamento (640–1024) e outra duração (300–7200); as opções vêm antes do caminho do Godot
python -B game/tools/play.py --memory-mb 896 --seconds 1800 $env:REA_GODOT --path game/client

# Para testar sem tocar nos seus saves: um banco em pasta própria
$teste = New-Item -ItemType Directory -Force "$env:TEMP\rea-teste"
python -B game/tools/play.py $env:REA_GODOT --path game/client res://region.tscn -- --saves "$teste\saves.db"

python -B game/tools/play.py --help
python -I -B game/tools/test_play.py    # testes dirigidos; fora da CI
```

| | Econômico (CI) | Interativo (padrão) |
| --- | --- | --- |
| Memória do job | 480 MiB | 1024 MiB (também o máximo) |
| Total com o supervisor | 512 MiB | orçamento + 64 |
| Duração | 900 s | 3600 s |
| Livre para iniciar | 2048 MiB | orçamento + 1536 |

CPU (25%), processos (8), piso em execução (1024 MiB) e teto de saída (8 MiB) são iguais, assim como o Job Object, o observador da árvore, o encerramento comprovado e o registro de falhas. Faltando 5 minutos, um aviso aparece **no terminal** (o jogo não o mostra); no prazo o supervisor fecha o jogo, e o que veio depois do último save gravado se perde. Saídas do jogo só aparecem no terminal quando ele termina. Ao final, o pico é comparado com a meta experimental de 80% do orçamento; o orçamento nunca sobe sozinho. Valor fora da faixa ou memória livre insuficiente são recusados antes de criar processo (código 2 para argumento, 75 para bloqueio).

**Medido (`SRC-163`):** ao redimensionar e maximizar a janela, o job chega ao limite de 768 MiB e há alocação negada (6 de 6 execuções automáticas), sem queda nessas execuções. Fora disso, ficou abaixo de 500 MiB. A meta de 80% não foi atingida; ver [evidências](../history/LOT-060-B-VALIDATION.md#execuções-em-janela-no-perfil-interativo-src-163-29122026). Com `--memory-mb 1024` (`SRC-164`, só medição), o pico foi de 815 a 828 MiB, sem negativa. Em `SRC-165` chegou a 865 MiB (84,5%), também sem negativa. **Desde `SRC-167` o padrão é 1024 MiB**, aprovado no aceite humano; a meta de 80% segue não atingida e o arraste manual da borda não tem medição.

Criaturas (LOTE-046-B): as criaturas do Vale usam `client/creature_base.gd` (repouso, locomoção, ataque, dano, derrota, transições) e as categorias `creature_amorph.gd`, `creature_quadruped.gd` e `creature_humanoid.gd`; a aparência por id (categoria, escala, cores, proporções) vem de `client/creature-looks.json`, que não é contrato do Core. As animações só reagem ao estado e aos eventos `damaged`/`defeated`; a suíte `creatures` (`--suite creatures`, com `--fight` para a luta real e `--saves`) está na CI. Aceite humano pendente; ver `history/LOT-046-B-CONSOLIDATION.md`.

Equipamentos visíveis, ataques e painel do alvo (LOTE-048-C, `EXPERIMENTAL`, só cliente): os equipamentos que o Core diz estar vestidos são desenhados no humanoide por `client/equipment_visuals.gd`, a partir de `client/equipment-looks.json` (formas procedurais originais por `visual` do catálogo e uma forma provisória por tipo de slot; não é contrato do Core; opção `--equipment-looks <arquivo>` para trocar), nos pontos de associação do LOTE-046-A. O desenho é refeito só quando muda o que está vestido (equipar, trocar, retirar, reiniciar, carregar), segue a transparência da câmera e o realce de dano do corpo e não altera item, alcance, dano, cadência nem compatibilidade. A empunhadura (`none`/`blade`/`staff`) só ajusta a pose; o tiro sai da ponta do cajado ou da mão que aponta (`emitter_point()`), no quadro do impacto informado pelo Core. `client/target_panel.gd` mostra, para a criatura selecionada por clique ou `Tab`, nome, vida atual e máxima, categoria, comportamento, estado e efeitos, e não mostra nível (as criaturas não têm nível autoral). Suíte: `res://region.tscn -- --suite gear --scenario <abs>/client/region-items-scenario.json --saves <db>` (com `--shots <pasta>` e janela grava imagens). Registro: `history/LOT-048-C-CONSOLIDATION.md`.

NPCs, diálogos e missões (LOTE-049-A, `EXPERIMENTAL`): o contrato `rea.scenario 0.12.0` traz um bloco `lore` com NPCs (`id`, `name`, `roles`, posição, `heading`, `dialogue`, `visual`), diálogos (nós, opções com condições `level`/`quest`/`item` e consequências `accept`/`deliver`/`claim`) e missões (doador, receptor, nível, requisitos, objetivos `defeat`/`collect`/`interact` e recompensa de XP, Ouro e itens). Tudo é decidido em `src/Rea.Core/Spatial/Quests.cs`: alcance, condições, progresso, entrega (os itens de coleta são consumidos uma vez) e pagamento tudo ou nada; sem espaço ou acima do limite de Ouro, a recompensa fica `pending` e é resgatada depois com `claim`. Comandos novos: `talk`, `choose`, `leave`, `abandon`, `claim`. O diário de cada personagem vai no save `0.11.0`; um save `0.10.0` migra por pedido explícito (`SaveStore.MigrateToQuests`, F7 no cliente), com backup e diário vazio. O cliente (`client/quest_layer.gd`, aparência em `client/npc-looks.json`) desenha os NPCs com o humanoide, nome e sinal (`!` disponível, `?` pronta, `…` em andamento), o aviso de interação, a conversa (`T`, `1`–`6`, Esc) e o diário (`J`). O cenário padrão de `res://region.tscn` passou a ser `client/region-quests-scenario.json` (Guardiã Ilda, Batedor Bento e três missões originais). Testes: `tests/Rea.Core.Tests/QuestTests.cs`, `tests/Rea.Persistence.Tests/QuestSaveTests.cs`, `tools/test_quests.py`, replay independente `tools/validate_quests.py` e a suíte `res://region.tscn -- --suite quests --saves <db>`. Registro: `history/LOT-049-A-CONSOLIDATION.md`.

Regeneração, derrota e volta (LOTE-050-A, `EXPERIMENTAL`): o contrato `rea.scenario 0.13.0` traz um bloco `vitality` com:
- `regeneration`: `interval`, `life` e `energy` por pulso;
- `revival`: `delay` em ticks e `life`, a fração da vida máxima, em milésimos;
- `havens`: os pontos seguros, com `id`, `name`, posição, `heading` e `unlocked`.

Tudo é decidido em `src/Rea.Core/Spatial/Vitality.cs`, no fim de cada tick:
- personagens de pé regeneram na mesma taxa dentro e fora do combate; só o atributo de efeito `recovery` muda a regeneração;
- quem cai recebe a hora da volta e, chegada a hora, volta no ponto desbloqueado mais próximo, com a fração da vida, a mesma energia, as recargas e os efeitos de antes; espera se o ponto estiver ocupado;
- XP, nível, itens, Ouro e missões não mudam.

A vitalidade de cada personagem (`vitals`) vai no save `0.12.0`. Um save `0.11.0` migra por pedido explícito (`SaveStore.MigrateToVitality`, F7 no cliente), com backup. O cliente mostra a contagem até a volta e põe a vista no ponto sem deslizar. O cenário padrão de `res://region.tscn` passou a ser `client/region-vitality-scenario.json`, com o *Acampamento da Ilda*. Testes: `tests/Rea.Core.Tests/VitalityTests.cs`, `tests/Rea.Persistence.Tests/VitalitySaveTests.cs`, `tools/test_vitality.py`, o replay independente `tools/validate_vitality.py` e a suíte `res://region.tscn -- --suite vitality --saves <db>`; a suíte `quests` agora pede `--scenario <abs>/client/region-quests-scenario.json`. Registro: `history/LOT-050-A-CONSOLIDATION.md`.

Aprendizado com instrutor (LOTE052, `EXPERIMENTAL`, valores sintéticos): o contrato `rea.scenario 0.14.0` traz um bloco `trainer` com `offers`: `id`, `npc` (com a função `trainer`), `ability`, `when` (as condições dos diálogos, todas obrigatórias), `gold` e `items`. Tudo é decidido em `src/Rea.Core/Spatial/Trainers.cs`:
- há dois caminhos, o comando `learn` e a consequência `learn` de uma opção de diálogo, e uma regra só; os dois exigem a conversa aberta com o instrutor da oferta e estar perto dele;
- o preço inteiro é cobrado e a habilidade é aprendida na mesma operação; uma recusa não muda Ouro, itens nem habilidades. Códigos: `UNKNOWN_OFFER`, `ALREADY_LEARNED`, `LEVEL_TOO_LOW`, `CONDITION_NOT_MET`, `ABILITY_LIMIT` (16), `NOT_ENOUGH_GOLD` e `NOT_ENOUGH_ITEMS`;
- itens equipados não pagam uma lição.

O aprendido vai em `abilities`, no save `0.13.0`. Um save `0.12.0` continua carregando no próprio cenário e migra por pedido explícito (`SaveStore.MigrateToTrainer`, F7 no cliente), com backup e com as habilidades que tinha; quem estava no lugar do instrutor vai para o ponto livre mais próximo. O cenário padrão de `res://region.tscn` passou a ser `client/region-trainer-scenario.json` (Instrutora Dalva, três lições); o save vai para o slot `trainer`, o automático para `trainer-autosave`, e F7 migra o do slot `vitality` (sem ele, o `autosave`). As lições aparecem na conversa, com preço e motivo da recusa; `H` dispensa ou traz de volta a dica do instrutor. Testes: `tests/Rea.Core.Tests/TrainerTests.cs`, `tests/Rea.Persistence.Tests/TrainerSaveTests.cs`, `tools/test_trainer.py`, o replay independente `tools/validate_trainer.py` e a suíte `res://region.tscn -- --suite trainer --saves <db>`. Talentos, maestrias, ramificações e especializações não fazem parte.

Comércio com mercador (LOTE053, `EXPERIMENTAL`, preços sintéticos): o contrato `rea.scenario 0.15.0` traz um bloco `merchant` com `offers` (`id`, `npc` com a função `merchant`, `item`, `buy` e `sell`, nulos quando não negocia) e `locked` (itens que nunca se vendem: `bound` ou `quest`). Tudo é decidido em `src/Rea.Core/Spatial/Merchants.cs`:
- os comandos `buy` (`offer`, `quantity`, `request`) e `sell` (`uid`, `quantity`, `request`) exigem a conversa aberta com o mercador e estar perto dele;
- cada pedido leva o número seguinte ao da última negociação concluída (`merchant.next` no estado): um pedido repetido é recusado, e um novo passa mesmo que seja igual ao anterior;
- Ouro, itens e a contagem mudam na mesma operação; uma recusa não muda nada. Códigos novos: `STALE_REQUEST`, `ITEM_IS_EQUIPPED`, `ITEM_BOUND`, `QUEST_ITEM` (inclusive o que uma missão em andamento ainda vai recolher) e `ITEM_NOT_ACCEPTED`; valem também `UNKNOWN_OFFER`, `INVALID_QUANTITY`, `NOT_ENOUGH_GOLD`, `NOT_ENOUGH_ITEMS`, `INVENTORY_FULL`, `GOLD_LIMIT` e `ITEM_NOT_IN_INVENTORY`;
- os limites são os que já existiam: 1 a 999 unidades por pedido, preço de 1 a 1.000.000 e o teto de Ouro. O cenário é recusado se algum mercador pagar por um item tanto quanto outro, ou ele mesmo, cobra;
- o estoque é ilimitado e não é guardado.

Esses comportamentos descrevem a implementação local: vínculo por tipo, reserva de quantidades de missão, contador de pedido, venda por uma pilha e verificação de arbitragem direta continuam interpretações `PROPOSED`, não decisões definitivas de gameplay. A auditoria e as ressalvas de UI/UX estão em [LOTE053](../history/LOT-053-CONSOLIDATION.md).

A contagem vai em `journal.trades`, no save `0.14.0`. Os saves `0.13.0` e `0.12.0` continuam carregando nos próprios cenários e migram por pedido explícito (`SaveStore.MigrateToMerchant`, F7 no cliente), com backup. O cenário padrão de `res://region.tscn` passou a ser `client/region-merchant-scenario.json` (Mercadora Tessa); o save vai para o slot `merchant`, o automático para `merchant-autosave`, e F7 migra o do slot `trainer` (sem ele, o `trainer-autosave`, o `vitality` e o `autosave`). A loja (`client/shop_panel.gd`) aparece na conversa: `V` troca entre comprar e vender, `+`/`−` e `M` ajustam a quantidade, `Enter` negocia. Testes: `tests/Rea.Core.Tests/MerchantTests.cs`, `tests/Rea.Persistence.Tests/MerchantSaveTests.cs`, `tools/test_merchant.py`, o replay independente `tools/validate_merchant.py` e a suíte `res://region.tscn -- --suite merchant --saves <db>`. Estoque limitado, recompra, comércio entre jogadores e economia dinâmica não fazem parte.

Viagem até um ponto (LOTE055-A no Core e LOTE055-B no cliente, limites `EXPERIMENTAL`): o contrato `rea.scenario 0.16.0` traz um bloco `travel` com `range` (até 30 m) e `search` (até 4.000 células) e os comandos `move-to` (`x`, `y`) e `resume-travel`. Tudo é decidido em `src/Rea.Core/Spatial/Travel.cs`, sobre a rota que as criaturas já usam (`Navigation.Next`):

- um destino fora do mundo, além do alcance, ocupado ou sem rota é recusado e nada muda; um novo destino válido substitui o anterior;
- ataque, habilidade, coleta com caminhada, `steer`, `stop`, `jump` e `cancel` encerram a viagem; selecionar alvo e receber dano, não; a derrota encerra;
- travado, o personagem recalcula a rota e desiste (`unreachable`) depois de um número limitado de tentativas;
- o save `0.15.0` guarda a viagem. Ao carregar pelo host, ela volta suspensa (evento `travelheld`): `resume-travel` revalida e retoma, `cancel` descarta. Nada anda com o jogo fechado;
- um save `0.15.0` do LOTE055-A publicado, gravado quando ninguém saía sozinho de uma beira, continua carregando (LOTE055-B-R3): se as regras de hoje não o reproduzem, ele é conferido uma vez, byte a byte, pelas daquela versão, e o jogo segue com as de hoje num segmento novo. O validador independente marca esse caso com `HISTORICAL`. Carregar não altera o arquivo, mas cada slot guarda só três revisões: copie um save histórico importante antes de gravar de novo no mesmo slot;
- um save `0.14.0` continua carregando no próprio cenário e migra por pedido explícito (`SaveStore.MigrateToTravel`), com backup `pre-travel`.

Testes: `tests/Rea.Core.Tests/TravelTests.cs`, `tests/Rea.Persistence.Tests/TravelSaveTests.cs`, `tools/test_travel.py` e o replay independente `tools/validate_travel.py`. Registro: [LOTE055](../decisions/LOT-055-DECISIONS.md).

Viagem de longa distância (LOTE058-A, só Core, host e persistência, limites `EXPERIMENTAL`): o contrato `rea.scenario 0.17.0` é o `0.16.0` com tetos próprios, `range` até 80 m e `search` até 8.000 células. Tudo o que vale acima continua, e:

- uma busca que para no orçamento com células ainda por abrir é recusada com `SEARCH_EXHAUSTED` (e uma viagem abandonada por isso termina com o motivo `exhausted`); `NO_ROUTE` e `unreachable` ficam para quando a busca se esgota sem caminho;
- o `ClientHost` leva ao Core um pedido de rota (`move-to` ou `resume-travel`) por personagem por tick e quatro por `advance`; o que passa disso volta com `ROUTE_BUDGET`, não é gravado e não depende de relógio. `cancel` e os demais comandos nunca contam;
- o save `0.16.0` guarda a sessão. Os saves `0.15.0` (inclusive o do LOTE055-A publicado) e `0.14.0` continuam carregando nos próprios cenários e migram por pedido explícito (`SaveStore.MigrateToLongTravel`), em slot vazio, com backup `pre-long-travel` e o original intacto; a viagem em andamento chega suspensa;

Testes: `tests/Rea.Core.Tests/LongTravelTests.cs`, `tests/Rea.Persistence.Tests/LongTravelSaveTests.cs` e `tools/test_long_travel.py`. Registro: [LOTE058](../decisions/LOT-058-DECISIONS.md).

Fabricação (LOTE060-A, só Core, host e persistência, receitas `EXPERIMENTAL`): o contrato `rea.scenario 0.18.0` é o `0.17.0` com o bloco `crafting`, a função de NPC `crafter` e o comando `craft` (`recipe`, `request`). Fabrica-se conversando com o artesão, uma execução por pedido, na hora e sem taxa; `request` é a contagem `journal.crafts` mais um. Os materiais saem do que está guardado, menos o que as missões ativas vão recolher, e o produto precisa caber depois que eles saem; recusa não muda nada. O cenário é recusado se as receitas formam uma volta ou se alguma transforma só Ouro em mais Ouro. O save `0.17.0` guarda a sessão e o `0.16.0` migra por pedido explícito (`SaveStore.MigrateToCrafting`), em slot vazio, com backup `pre-crafting`. O Vale é `client/region-crafting-scenario.json` (Artesão Caio e o tônico); a oficina no cliente é do LOTE060-B (abaixo). Testes: `tests/Rea.Core.Tests/CraftingTests.cs`, `tests/Rea.Persistence.Tests/CraftingSaveTests.cs`, `tools/validate_crafting.py` e `tools/test_crafting.py`. Registro: [LOTE060-A](../decisions/LOT-060-A-DECISIONS.md).

No cliente (LOTE061, `EXPERIMENTAL`), clicar em um personagem ao alcance abre a conversa com ele; longe, o herói vai até o alcance (cerca de 1,8 m, até três pontos) e a conversa abre na chegada (`client/npc_approach.gd`; outro pedido, carga ou derrota cancelam; sem foco, espera o foco voltar). Sem viagem, ou no mapa, só avisa. O alvo sob o cursor (personagem, criatura ou item) ganha um anel no chão e o cursor de mão, e é o mesmo que o clique pega: itens no chão primeiro; entre personagem e criatura, o mais próximo do cursor (`client/npc_picker.gd`). Nada passa através de janelas ou do HUD; `T` continua valendo; clicar ao alcance durante uma viagem a interrompe. O artesão tem avental e símbolo de martelo nos mapas. Suíte: `res://region.tscn -- --suite npc --scenario <abs>/client/region-crafting-scenario.json --saves <db>`. Registro: [LOTE061](../decisions/LOT-061-DECISIONS.md).

No cliente (LOTE060-B, `EXPERIMENTAL`), o cenário padrão de `res://region.tscn` passou a ser `client/region-crafting-scenario.json` (`0.18.0`). O `0.17.0` continua aceito com `--scenario <abs>/client/region-long-travel-scenario.json`, com os slots dele; o resto do que vale no `0.17.0` (abaixo) continua valendo.

- a oficina abre na conversa com o Artesão Caio (`T`, ao lado dele, no sul do Vale): receita, produto e, por material, o que a receita pede, o guardado, o reservado para missões e o disponível; o motivo de não dar é o que o Core mandou;
- "Fabricar" (ou `Enter`) fabrica uma vez, sem outra confirmação; os números escolhem a receita. Há um pedido sem resposta por vez: na fila, enviado, sem resposta no prazo (nada é reenviado; a resposta tardia vale), respondido, não enviado (pausa ou perda de foco antes do envio) ou sem confirmação (host perdido ou reconectado). Só o evento `itemcrafted` do Core confirma;
- o save vai para o slot `crafting` e o automático para `crafting-autosave`; F9 carrega e nunca converte;
- F7 converte uma cópia do save `long-travel` (sem ele, `long-travel-autosave`), com backup `pre-crafting` e o original intacto. Só saves `0.17.0`: um mais antigo passa antes pelo cenário `0.17.0`; `--legacy-slot <nome>` escolhe a origem.

```powershell
python -B game/tools/contained.py $env:REA_GODOT --path game/client res://region.tscn -- --scenario "$PWD\game\client\region-crafting-scenario.json" --saves <pasta>\saves.db
```

Suíte: `res://region.tscn -- --suite crafting --scenario <abs>/client/region-crafting-scenario.json --saves <db>` (com `--legacy-save 1`, o banco é uma cópia do que a suíte `long-travel` deixou; com janela, `--shots <pasta>` grava imagens). Registro: [LOTE060-B](../decisions/LOT-060-B-DECISIONS.md).

No cliente (LOTE058-B), o cenário padrão de `res://region.tscn` passou a ser `client/region-long-travel-scenario.json` (`0.17.0`, 80 m e 8.000 células, gerado por `tools/make_region.py`; terreno, entidades e regras iguais aos do `0.16.0`). O `0.16.0` continua aceito com `--scenario <abs>/client/region-travel-scenario.json`, com os slots dele. No `0.17.0`:

- o save vai para o slot `long-travel` e o automático para `long-travel-autosave`; F9 carrega e nunca converte;
- F7 converte uma cópia do primeiro save que achar, nesta ordem: `travel`, `travel-autosave`, `merchant`, `merchant-autosave`; diz de qual saiu, nunca sobrescreve, e `--legacy-slot <nome>` escolhe a origem sem procurar outra;
- o destino longo vai pelo minimapa (nível "região") ou pelo mapa regional (`M`). O clique no chão só alcança o que a câmera mostra;
- `OUT_OF_RANGE`, `DESTINATION_BLOCKED`, `NO_ROUTE` e `SEARCH_EXHAUSTED` marcam o ponto com um X; `ROUTE_BUDGET`, `ENTITY_DEFEATED` e `NOTHING_TO_RESUME` só avisam. A ordem anterior continua e nada é reenviado.

```powershell
$env:REA_DOTNET = '<sdk>\dotnet.exe'
$env:REA_GODOT = '<godot.exe>'
python -B game/tools/contained.py $env:REA_GODOT --path game/client res://region.tscn -- --scenario "$PWD\game\client\region-long-travel-scenario.json" --saves <pasta>\saves.db
```

Suíte: `res://region.tscn -- --suite long-travel --scenario <abs>/client/region-long-travel-scenario.json --saves <db>` (com `--legacy-save 1`, o banco é uma cópia do que a suíte `travel` deixou).

No cliente (LOTE055-B), o cenário padrão de `res://region.tscn` passou a ser `client/region-travel-scenario.json` (o da mercadora em `0.16.0`); o save vai para o slot `travel`, o automático para `travel-autosave`, e F7 migra o do slot `merchant` (sem ele, o `merchant-autosave`). Clicar no chão pede a viagem (`client/travel_layer.gd`): o destino só ganha marcador (anel e seta) quando o Core aceita; a recusa aparece como um X com texto no ponto clicado; a viagem carregada aparece com marcador próprio e a janela "Viagem suspensa" (`Y` retoma, `X` descarta). A prioridade do clique é modal, janelas e HUD, item no chão, criatura, NPC (só avisa: não há aproximação) e chão. O cliente não procura caminho: repete o rumo até o ponto de rota que o Core publica (`client/prediction.gd`) e não prevê nada antes da confirmação. Cliques seguidos viram no máximo um pedido em trânsito e um a cada `movement.click_spacing_ticks` (6), vencendo o último; essa proteção é do cliente, o Core e o host continuam sem limite por tick. Em `client/controls.json`: `movement.click_to_move`, `movement.click_spacing_ticks` e `keys.resume`; com `camera.rotate_button` em `left`, anda-se com o botão direito. Quem está só encostado na beira de um objeto mais alto que o degrau e não mais alto que o salto (como no ponto de retorno do Vale) sai dali viajando, atacando ou buscando um item (LOTE055-B-R1/R2, `Navigation.Recover`, só em cenários `0.16.0`); com o centro do corpo sobre o objeto, o Core ainda recusa até ele descer pelas teclas. Testes: a suíte Godot `travel` (`res://region.tscn -- --suite travel --saves <db>`; com `--legacy-save 1`, o banco já traz o save da mercadora e ela começa pela migração).

Minimapa (LOTE056, só em cenários com viagem, aparência `EXPERIMENTAL`): no canto superior direito, `client/minimap.gd` mostra o terreno (imagem que `client/map_raster.gd` gera das superfícies publicadas pelo Core, com a projeção de `client/map_projection.gd`), as trilhas decorativas do `region-art.json`, o jogador, os personagens, o ponto seguro, o destino, a viagem suspensa e a recusa. `N` esconde ou mostra; a roda e `+`/`−` mudam o zoom (12 m, 24 m, região); o botão alterna entre norte e câmera em cima; "Legenda" abre a lista de símbolos. Clicar no mapa pede o mesmo `move-to` do clique no chão, com os mesmos limites; o mapa mostra o relevo, não o que é navegável. Arrasta-se pela barra de título e `Esc` não o fecha. Padrões em `client/controls.json` (`keys.map`, `minimap.show`, `minimap.zoom`, `minimap.orientation`); nada vai para saves. Teste: suíte Godot `minimap` (`res://region.tscn -- --suite minimap --saves <db>`, com o cenário de viagem; com janela, `--shots <pasta>` grava imagens). Registro: [LOTE056](../decisions/LOT-056-DECISIONS.md).

Mapa regional (LOTE057, mesmos cenários, aparência `EXPERIMENTAL`): `M`, ou o botão de seta na barra do minimapa, abre `client/region_map.gd`, uma janela comum no centro da tela com a região inteira e o Norte sempre em cima. A roda (no ponto sob o cursor) e os botões `−`/`+` dão zoom de 1×, 2× e 4×; ampliado, arrasta-se o mapa, e "Centralizar em mim" volta a acompanhar o personagem. Há filtros por tipo de ponto e por trilhas (só deste mapa), legenda e a lista dos pontos de interesse, cuja distância é a reta até o personagem, não o caminho andado; clicar na lista só destaca e centraliza. Um clique no mapa, solto perto de onde desceu, pede o mesmo `move-to`; arrastar nunca pede, e quem aceita ou recusa o destino é o Core. O desenho é o de `client/map_canvas.gd`, compartilhado com o minimapa, sobre a mesma imagem do terreno. `M` continua sendo a quantidade máxima na loja. Padrão em `client/controls.json` (`keys.region_map`); nada vai para saves. Teste: suíte Godot `region-map` (mesma linha de comando da `minimap`). Registro: [LOTE057](../decisions/LOT-057-DECISIONS.md).

HUD responsivo (LOTE062, `res://region.tscn`, aparência `EXPERIMENTAL`): `client/hud_layout.gd` arruma um estado compacto (vida, energia, XP e só o que importa no momento) no alto à esquerda, os alertas logo abaixo, o histórico no canto inferior esquerdo, o alvo no alto ao centro, o minimapa e o rastreador à direita e a barra embaixo. A janela tem mínimo de 800×576 de área interna (menos, se a área útil do sistema não comportar); abaixo de 1280×720 lógicos o HUD fica compacto. A interface usa escala 1,0 e passa a 1,25 quando a janela tem pelo menos 1600×900. `F1` mostra os controles, `F3` o painel técnico (tick, identificadores, slot, último código, textos técnicos dos alertas, estado completo e mensagens originais) e `F4` os alertas, nas mesmas frases do HUD. Alertas aparecem inteiros ou são contados em "+N alertas · ver todos (F4)"; um alerta sai pela própria operação atendida ou por uma sessão nova confirmada pelo Core, e um salvar não apaga o resultado incerto de outra ação. O histórico (`client/hud_history.gd`) guarda até 200 acontecimentos reais em memória, com a categoria informada na origem (`_note(texto, tipo)`: sistema, combate ou coleta), pode ser recolhido e não vai para o save. Nomes, itens e números do mundo têm altura de fonte limitada (`client/world_text.gd`). A barra de habilidades é opaca e distingue pelo fundo as não aprendidas. Painéis consomem o clique; o histórico aberto cobre o mundo atrás dele. Teclas em `client/controls.json` (`keys.help`, `keys.technical`, `keys.alerts`); nada vai para saves. Teste: suíte Godot `hud` (`res://region.tscn -- --suite hud --scenario <abs>/client/region-crafting-scenario.json --saves <db>`); nas execuções com `--report` o mínimo não é aplicado sozinho. Registro: [LOTE062](../decisions/LOT-062-DECISIONS.md).

Fundação de interface (LOTE054, aparência `EXPERIMENTAL`): `client/ui_theme.gd` guarda cores, tamanhos e molduras; `client/ui_window.gd` é a janela (conteúdo em `body`); `client/ui_windows.gd` cuida de foco, ordem, limites da tela, posição na sessão, modais e campos de texto. Um painel novo estende ou cria uma `ui_window.gd`, define `placement` (lugar padrão) e entra com `windows.add(id, janela, modal)`. A barra de título arrasta; o botão circular ou o clique duplo no título restaura o lugar; `Esc` fecha a janela da frente. Nada disso vai para saves. Teste: suíte Godot `ui-foundation` com `client/region-merchant-scenario.json` e `--saves`; com janela real, `--shots <pasta>` grava imagens. Registro: [LOTE054](../decisions/LOT-054-DECISIONS.md).

Chão persistente (LOTE-048-B-R2): `res://region.tscn` usa `client/region-world-scenario.json` (`rea.scenario 0.11.0`, gerado por `tools/make_region.py`). O chão guarda até `loot.capacity` drops (10.000 no Vale, `EXPERIMENTAL`); nada é descartado nem coletado à força. Cada criatura viva tem vaga reservada: sem espaço, o ressurgimento espera e volta sozinho quando há coleta. A tela desenha os 128 drops mais próximos e avisa a 80% e na suspensão. O save vai para o slot `world`; F7 migra o do slot `drops` (sem ele, o `loot` e o `items`), com cópia de segurança. Testes: `tools/test_world.py` e a suíte Godot `world`. Registro: [LOTE-048-B-R2](../history/LOT-048-B-R2-CONSOLIDATION.md).

Coleta e permanência (LOTE-048-B-R1): `res://region.tscn -- --scenario <caminho>` com `client/region-drops-scenario.json` (`rea.scenario 0.10.0`, gerado por `tools/make_region.py`). Os drops não expiram (`lifetime` 0); o clique num item leva o personagem até ele (`X` ou mover cancela); o HUD mostra a coleta automática (`V`). O save vai para o slot `drops`; F7 migra o do slot `loot` (sem ele, o `items`), com cópia de segurança e sem sobrescrever. Testes: `tools/test_drops.py` e as suítes Godot `drops` e `drops-crowd`. Registro: [LOTE-048-B-R1](../history/LOT-048-B-R1-CONSOLIDATION.md).

Recompensas (LOTE-048-B): `res://region.tscn -- --scenario <caminho>` com `client/region-loot-scenario.json` (`rea.scenario 0.9.0`, gerado por `tools/make_region.py`). Cada criatura tem a sua tabela em `loot` (Ouro mínimo e máximo; por item, chance em milésimos e quantidade; prazo e alcance; parâmetros `EXPERIMENTAL`); o sorteio, o lugar, a coleta, o Ouro e a expiração são decididos no Core. Clique num item no chão o coleta, `Z` coleta o que estiver perto, `V` ou a caixa no inventário liga a coleta automática (desligada por padrão); o saldo de Ouro aparece no inventário. O save vai para o slot `loot`; F7 migra o do slot `items`, com cópia de segurança. Testes: `tools/test_loot.py`, o validador `tools/validate_loot.py` e a suíte Godot `loot`. Registro: [LOTE-048-B](../history/LOT-048-B-CONSOLIDATION.md).

Itens (LOTE-048-A): `res://region.tscn -- --scenario <caminho>` com `client/region-items-scenario.json` (`rea.scenario 0.8.0`, gerado por `tools/make_region.py`). Cada item é uma entrada do catálogo `items` (categoria, requisito, pilha, bônus, efeitos e `visual`; parâmetros `EXPERIMENTAL`), e cada unidade ou pilha tem identidade própria; tudo é decidido no Core. `I` abre o inventário: clique seleciona, clique duplo equipa, tira ou usa, e os botões movem e dividem pilhas. Os ícones ficam em `client/item-looks.json`, que não é contrato do Core. O save vai para o slot `items`; F7 migra o do slot `abilities`, com cópia de segurança. Testes: `tools/test_items.py`, o validador `tools/validate_items.py` e a suíte Godot `items`. Registro: [LOTE-048-A](../history/LOT-048-A-CONSOLIDATION.md).

Habilidades (LOTE-047-B; refinamento LOTE-050-A-R2): `res://region.tscn -- --scenario <caminho>` com `client/region-abilities-scenario.json` (`rea.scenario 0.7.0`, gerado por `tools/make_region.py`). Cada habilidade é uma entrada do catálogo `abilities` (custo, conjuração, recarga, alvo, alcance, área e efeitos `damage`, `heal`, `buff`, `debuff` e `dot`; parâmetros `EXPERIMENTAL`); tudo é decidido no Core. Teclas `1` a `7` ou clique na barra; `X` ou qualquer movimento interrompe sem custo. Quando uma habilidade dependente de alvo está fora de alcance ou sem visada, a intenção fica pendente e reutiliza a aproximação do ataque básico; se a condição se perder durante a conjuração, busca posição outra vez sem cobrar nem iniciar nova recarga. A opção `approachSelectedTarget` (`EXPERIMENTAL`, padrão `false`) declara por habilidade que uma área nociva autocentrada pode usar inimigo válido selecionado como guia: a Onda de Impacto, marcada com essa opção, sem seleção sai no local e, com seleção distante, aproxima pelo próprio raio; o efeito ainda é centrado no personagem. `approachMargin` (`EXPERIMENTAL`, unidades do Core) é a folga opcional antes desse raio contra alvo móvel: ela reduz apenas a distância em que a preparação começa e nunca o alcance do impacto. Seleção obsoleta ou inválida é tratada como ausência de alvo somente nesse pedido autocentrado; uma ordem pendente continua cancelando quando seu alvo deixa de valer. Cura, fortificação, `nova` e demais autocentradas sem essa opção continuam sem aproximação. Formas e gestos ficam em `client/ability-looks.json`, que não é contrato do Core. O save vai para o slot `abilities`; F7 migra o do slot `combat`, com cópia de segurança. Testes: `tools/test_abilities.py`, o validador `tools/validate_abilities.py` e a suíte Godot `abilities`. Registro: [LOTE-047-B](../history/LOT-047-B-CONSOLIDATION.md).

Combate (LOTE-047-A): `res://region.tscn -- --scenario <caminho>` com `client/region-combat-scenario.json` (`rea.scenario 0.6.0`, gerado por `tools/make_region.py`). Cada ataque tem preparação, impacto e recuperação, em ticks do Core; o catálogo fica em `attacks` (parâmetros `EXPERIMENTAL`). `Espaço` ordena o golpe e `Q` o tiro no alvo escolhido, com aproximação automática; `X` ou qualquer movimento cancela. O save vai para o slot `combat`; F7 migra o do slot `valley`, com cópia de segurança. Testes: `tools/test_combat.py`, o validador `tools/validate_combat.py` e a suíte Godot `combat`. Registro: [LOTE-047-A](../history/LOT-047-A-CONSOLIDATION.md).

Comportamento das criaturas (LOTE-046-C): `res://region.tscn -- --scenario <caminho>` com `client/region-behavior-scenario.json` (`rea.scenario 0.5.0`, gerado por `tools/make_region.py`): `slime-a` passivo, `slime-b` reativo e `golem` agressivo, configuráveis em `behavior` (parâmetros `EXPERIMENTAL`). Tudo é decidido no Core; o cliente só mostra. O save vai para o slot `valley`; F7 migra o save anterior do slot `region`, com cópia de segurança. Testes: `tools/test_behaviour.py`, o validador `tools/validate_behaviour.py` e a suíte Godot `behaviour`. Registro: [LOTE-046-C](../history/LOT-046-C-CONSOLIDATION.md).

Personagem humanoide (LOTE-046-A): na região, o herói é o modelo `client/humanoid.gd` (originais e procedurais; 17 juntas, pontos de associação, repouso/caminhada/corrida/salto/queda). Só apresentação: lê o estado do Core e a velocidade visual; corrida não é mecânica; `region.gd` tem `swap_model(script)` e o contrato do modelo está no cabeçalho de `humanoid.gd`. Suíte Godot `humanoid` na CI. Registro: [LOTE-046-A](../history/LOT-046-A-CONSOLIDATION.md).

Região explorável (LOTE-045-C): `res://region.tscn` (`godot --path client res://region.tscn`) é o Vale dos Primeiros Passos, 56 × 56 m, original e procedural. `tools/make_region.py` (semente 45; `--check` confere) gera `client/region-scenario.json` (`rea.scenario 0.4.0`, 241 superfícies) e `client/region-art.json` (manifesto de apresentação, não contratual); `client/region_art.gd` é o tema visual substituível. A cena anterior (`terrain.tscn`) segue como principal. Testes: `tools/test_region.py` e as suítes Godot `region` e `region-persistence` (já na CI). Registro: [LOTE-045-C](../history/LOT-045-C-CONSOLIDATION.md).

Terreno e salto (LOTE-045-B, padrão): a cena inicial é `res://terrain.tscn`, uma área experimental original de 10 × 10 m com escada, rampa suave, rampa íngreme demais (que se comporta como parede), caixas, parede e plataforma. **E** salta (configurável em `client/controls.json`, `keys.jump`; o ataque continua no Espaço); o salto só vale no chão e o Core recusa o segundo com `NOT_GROUNDED`. O personagem acompanha a altura do terreno, desliza em paredes e obstáculos e é bloqueado por outras criaturas vivas, sem subir nelas. A câmera (refinada no LOTE-045-B-R1) consulta a física nativa do Godot numa camada de colisão própria, só dela, com uma esfera menor que o personagem: encurta na hora diante de obstáculos, sobe de ângulo antes de colar no personagem e recupera a distância suavemente, sem distância mínima que atravesse paredes (LOTE-045-B-R2: o personagem fica transparente e o nome encolhe e some quando a câmera está muito perto; a câmera avalia posições alternativas, com histerese, antes de encurtar); rotação, acompanhamento e zoom são os de antes. A geometria vem do Core (`terrain` e `physics` na resposta completa) e é a mesma da lógica e do desenho; a física do Godot não decide nada. F7 migra um save do espaço plano (slot `field`) para o slot `terrain`, em outro slot e com backup. Os parâmetros físicos são `EXPERIMENTAL`. O cliente do 045-A continua em `res://field.tscn`.

Movimentação livre (LOTE-045-A): WASD/setas movem em qualquer direção relativa à câmera, fora da grade; a tecla mais nova vale. O Core anda em ticks de 1/30 s e só quando o cliente pede; a tela prevê apenas a posição do próprio personagem e é corrigida pelo Core. Ações têm intervalo de 1 s (`EXPERIMENTAL`), que não prende o movimento. Sem foco, o mundo pausa. F5/F9/F8 usam o slot `field`; **F7** converte o save da grade (`quick`, ou `-- --legacy-slot <nome>`) para ele, sem alterar o original e com uma cópia do banco em `saves.db.pre-spatial.bak`. Pela linha de comando: `Rea.SaveTool migrate <db> <slot> <slot-novo>`. Testes: `--suite spatial` e `--suite persistence`. [Registro](../history/LOT-045-A-CONSOLIDATION.md).

O cliente de grade dos LOTES 041–044 continua disponível: acrescente `res://main.tscn` (ou `res://field.tscn` para o 045-A) depois de `--path game/client`. Os três parágrafos seguintes o descrevem; a comunicação e os saves valem para os dois.

Movimento e câmera (LOTE-044): segurar WASD/setas move de forma contínua; soltar para; um toque dá exatamente um passo; direções simultâneas não dão vantagem (o passo na diagonal custa √2 vezes o ortogonal) e o movimento é relativo à câmera. O Core continua em grade e autoritativo: o cliente só envia o próximo passo quando o host está livre (sem fila, nada reenviado), e a cadência depende do tempo, não do FPS. Um passo recusado pelo Core não se repete até mudar a direção. Perder o foco, host incerto/indisponível ou F2 descartam o movimento. Botão direito do mouse gira a câmera, a roda dá zoom (com limites) e a câmera segue suavemente; o personagem gira para onde anda. Cadência, suavização, giro e zoom ficam em `client/controls.json` (ou `-- --controls <arquivo>`), sem afetar regras. Teste: `--suite movement`.

Salvar e carregar (LOTE-041-R4): F5 salva no slot (padrão `quick`; `-- --slot <nome>`), F9 carrega, F8 recupera a revisão íntegra mais nova, Shift+F5 substitui um slot que esta sessão não leu. O banco é `saves.db` na pasta de dados do usuário do Godot (ou `-- --saves <arquivo>`), aberto **só pelo host** com o `Rea.Persistence` (B3); o Godot nunca abre o SQLite. Sem pedido explícito, o host não grava por cima de uma revisão que a sessão não conhece (`SAVE_CONFLICT`); revisão estragada é recusada (`SAVE_CORRUPTED`) e fica como evidência; só se carregam saves do mesmo cenário, completos e cuja reprodução pelo Core dá o estado gravado.

Comunicação (LOTE-041-R4): o quadro nunca espera o host. Uma requisição por vez, fila de até 4, prazo de 5 s (20 s para saves; `-- --timeout-ms`) e tolerância de 10 s (`-- --grace-ms`). Sem resposta no prazo, o resultado fica **incerto**: nada é reenviado, a fila é descartada e a entrada é recusada; resposta na tolerância é aplicada como tardia; depois dela, ou com fim do processo ou resposta fora do protocolo, o host é encerrado e fica indisponível. F2 inicia um host novo no estado inicial (depois, F9 recarrega um save). `REA_CLIENT_FAULT=<delay|hang|exit|partial|garbage|exit-after>@<seq>[:<ms>]` simula falhas do host **só para testes**.

Verificação automática: `-- --report <relatorio.json> [--screenshot <imagem.png>]`; `-- --suite robustness` (com `--saves` e `--expected` preparados por `tools/test_client.py`) salva, carrega e recupera pela interface e simula as falhas do host. Na CI, defina `REA_GODOT`; sem ele o Godot fica como `SKIP` declarado. O Godot é lançado direto pelo supervisor: iniciado por um script do Python da Store, ele sairia do Job Object.

Relatórios do Simulation Lab retomados de checkpoint só valem após `verify`.
