# LOTE062 — aceite humano (HUD responsivo, perfil interativo)

## Resultado: aceite combinado (`SRC-199`, 31/12/2026) — é este o vigente

Estado: **`VALIDATED`, com ressalvas**. O proprietário escolheu a **opção D**: aceite combinado, com as evidências humanas e automatizadas. Informou que não soube disparar os alertas. Isso substitui, **só para este lote**, a exigência de que todo o roteiro A1–A7 fosse julgado por uma pessoa (`SRC-197`, preservada abaixo). **Impacto:** A3 e A4, e parte de A2 e A5, ficam aceitos sem teste manual comprovado.

| # | Evidência humana (sessão e revisão visual do gestor) | Evidência automatizada | Cobertura |
| --- | --- | --- | --- |
| A1 | Visual favorável. | `hud` (vazio só com o cabeçalho; cresce com a mensagem); janela `SRC-196`. | Humana e automatizada. |
| A2 | **Parcial.** | `hud`: mensagens, alertas e sessão nova não reabrem; o jogador reabre. Janela `SRC-196`: recolhido após `F2` e nova recusa. | Humana parcial, completada pela automatizada. |
| A3 | **Não confirmado manualmente.** | `hud`: a leitura não se move; no fim, acompanha. Janela `SRC-196`. Roda sintética, sem clique físico. | Só automatizada. |
| A4 | **Não confirmado manualmente.** | `hud`: dica fora do histórico. Janela `SRC-196`, junto de Tessa e Caio. | Só automatizada. |
| A5 | Só o `F3` confirmado; o restante **não confirmado manualmente**. | `hud`: alertas sem slot nem código, F4, `Esc`, F3 na ordem do F4. Janela `SRC-196`: risco no F4 e "· resolvido" após `F9`/`F8`. | Humana só no F3; o resto automatizado. |
| A6 | Visual favorável. | `hud` (botões e atalhos); janela `SRC-196`, também em recarga. | Humana e automatizada. |
| A7 | **Comprovado:** código 0, save real inalterado, 0 registros do supervisor, 0 processos restantes. | — | Humana. |

Os textos de `SRC-197` e `SRC-198` (save danificado e F4) foram conferidos **só pela `hud` sem janela**: a validação visual deles não foi feita. [Evidências](LOT-062-VALIDATION.md#aceite-combinado-src-199-31122026).

## Roteiro definitivo A1–A7 (`SRC-197`), aplicado na sessão de `SRC-199`

Estado na emissão: `PENDING` (o resultado está acima; a coluna "Resultado" não foi preenchida à mão). As janelas automáticas já passaram (`SRC-196`); este roteiro é o julgamento de uma pessoa. Cobre os cinco ajustes. Precisa de **2560 MiB livres** (feche o que puder antes). Perfil interativo `EXPERIMENTAL` (1024 MiB, 3600 s), saves isolados. Cole o bloco inteiro em um PowerShell novo; ele termina quando o jogo fecha.

```powershell
Set-Location D:\Claude\REA-Perfect-World
$py = "$env:LOCALAPPDATA\Programs\Python\Python313\python.exe"
$env:REA_DOTNET = 'D:\REA-PW-Lab\tools\dotnet-sdk-10.0.405\dotnet.exe'
$env:REA_GODOT = "$env:LOCALAPPDATA\Microsoft\WinGet\Packages\GodotEngine.GodotEngine_Microsoft.Winget.Source_8wekyb3d8bbwe\godot_console.exe"
$sessao = "$env:USERPROFILE\REA-private\aceite-062-final-$(Get-Date -Format yyyyMMdd-HHmmss)"
New-Item -ItemType Directory -Force $sessao | Out-Null
$env:REA_SUPERVISOR_LOGS = "$sessao\supervisor"
$saves = "$sessao\saves.db"
$real = "$env:APPDATA\Godot\app_userdata\REA synthetic client\saves.db"
$antes = if (Test-Path $real) { (Get-FileHash $real).Hash } else { 'ausente' }
git rev-parse HEAD | Tee-Object "$sessao\base.txt"
git status --porcelain | Out-File -Encoding utf8 "$sessao\arvore.txt"
"memoria livre antes: $([int]((Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory / 1024)) MiB" | Tee-Object "$sessao\resumo.txt"
$inicio = Get-Date
& $py -B game/tools/play.py $env:REA_GODOT --path game/client res://region.tscn -- --saves $saves 2>&1 | ForEach-Object { "$_" } | Tee-Object "$sessao\jogo.txt"
"codigo de saida: $LASTEXITCODE - duracao: $([int]((Get-Date) - $inicio).TotalSeconds) s" | Tee-Object -Append "$sessao\resumo.txt"
$depois = if (Test-Path $real) { (Get-FileHash $real).Hash } else { 'ausente' }
"save real: $(if ($antes -eq $depois) { 'inalterado' } else { 'MUDOU' })" | Tee-Object -Append "$sessao\resumo.txt"
"registros do supervisor: $(@(Get-ChildItem "$sessao\supervisor" -ErrorAction SilentlyContinue).Count)" | Tee-Object -Append "$sessao\resumo.txt"
"pasta: $sessao"
```

Comece com a janela no tamanho mínimo e siga a ordem (o A5 usa o alerta criado no A2).

| # | O que fazer | Esperado | Resultado |
| --- | --- | --- | --- |
| A1 | Olhar o histórico ao abrir; depois apertar `F5`. | Vazio, é só o cabeçalho "Histórico"; com a primeira mensagem ganha uma linha e cresce conforme o conteúdo. | |
| A2 | Recolher no "–"; apertar `F5`, `F2`, `F5`; reabrir no "+". | Continua recolhido mesmo com mensagem e alerta novos; reaberto, mostra tudo. | |
| A3 | Encher o histórico (usar várias vezes a habilidade `6`, por exemplo), subir com a roda e usar outra habilidade; depois descer até o fim. | Lendo as antigas, a tela não sai do lugar; no fim, acompanha as novas. | |
| A4 | Chegar perto da Mercadora Tessa ou do Artesão Caio. | A dica "T ou clique — falar com…" aparece inteira, fora do histórico. | |
| A5 | Com o alerta de gravação do A2 na tela, ler o alerta, abrir `F4`, `Esc`, abrir `F3`, `Esc`; depois `F9`. | Alerta curto, sem nome de slot nem código; o `F4` diz o que `F9` e `Shift+F5` fazem e o que se perde; o `F3` mostra o texto técnico. Depois do `F9` o alerta sai e a linha do histórico fica "· resolvido", sem repetir. | |
| A6 | Olhar os botões de habilidade no mínimo e maximizado, também em recarga. | Número num canto, separado do nome; nome, custo e estado fáceis de ler. | |
| A7 | Fechar com `Esc`. | `resumo.txt` com código 0, save real inalterado e 0 registros do supervisor. | |

Informe o resultado por número e a pasta impressa.

**Já conhecido, não precisa reportar de novo** (melhorias registradas, sem autorização): a contagem de recarga cobre o nome (UX-12), a dica encosta no rastreador no mínimo (UX-13), recusa comum usa o cartão vermelho (UX-14) e há uma linha cortada no alto do histórico (UX-16). A mensagem de save danificado não se provoca à mão: é conferida pela suíte `hud`.

## Revisão visual (`SRC-193`) — roteiro anterior, histórico

Usa o perfil interativo `EXPERIMENTAL` no padrão atual (1024 MiB, 3600 s) e saves isolados. Estado: **`PENDING`**. Vale para o código de `SRC-193` e cobre **só o que a revisão mudou**; o roteiro de 18 passos (no fim) fica como histórico, com o aceite parcial de `SRC-189`, e não precisa ser repetido.

Cerca de 12 minutos (estimativa). Precisa de 2560 MiB livres. Cole o bloco inteiro em um PowerShell novo; ele termina quando o jogo fecha.

```powershell
Set-Location D:\Claude\REA-Perfect-World
$py = "$env:LOCALAPPDATA\Programs\Python\Python313\python.exe"
$env:REA_DOTNET = 'D:\REA-PW-Lab\tools\dotnet-sdk-10.0.405\dotnet.exe'
$env:REA_GODOT = "$env:LOCALAPPDATA\Microsoft\WinGet\Packages\GodotEngine.GodotEngine_Microsoft.Winget.Source_8wekyb3d8bbwe\godot_console.exe"
$sessao = "$env:USERPROFILE\REA-private\aceite-062-rev-$(Get-Date -Format yyyyMMdd-HHmmss)"
New-Item -ItemType Directory -Force $sessao | Out-Null
$env:REA_SUPERVISOR_LOGS = "$sessao\supervisor"
$saves = "$sessao\saves.db"
$real = "$env:APPDATA\Godot\app_userdata\REA synthetic client\saves.db"
$antes = if (Test-Path $real) { (Get-FileHash $real).Hash } else { 'ausente' }
git rev-parse HEAD | Tee-Object "$sessao\base.txt"
git status --porcelain | Out-File -Encoding utf8 "$sessao\arvore.txt"
$inicio = Get-Date
& $py -B game/tools/play.py $env:REA_GODOT --path game/client res://region.tscn -- --saves $saves 2>&1 | ForEach-Object { "$_" } | Tee-Object "$sessao\jogo.txt"
"codigo de saida: $LASTEXITCODE - duracao: $([int]((Get-Date) - $inicio).TotalSeconds) s" | Tee-Object -Append "$sessao\resumo.txt"
$depois = if (Test-Path $real) { (Get-FileHash $real).Hash } else { 'ausente' }
"save real: $(if ($antes -eq $depois) { 'inalterado' } else { 'MUDOU' })" | Tee-Object -Append "$sessao\resumo.txt"
"registros do supervisor: $(@(Get-ChildItem "$sessao\supervisor" -ErrorAction SilentlyContinue).Count)" | Tee-Object -Append "$sessao\resumo.txt"
"pasta: $sessao"
```

| # | O que fazer | Esperado | Resultado |
| --- | --- | --- | --- |
| R1 | Olhar a tela ao abrir e depois maximizada. | Como na maquete: estado pequeno no alto à esquerda ("F1 ajuda"), histórico embaixo à esquerda, sem texto técnico; maximizada, a interface fica maior e nítida. | |
| R2 | Diminuir ao mínimo e voltar, puxando a borda por 1600 de largura e 900 de altura. | A escala muda sem sobras, cortes ou painéis presos; nada se sobrepõe. | |
| R3 | Olhar os botões de habilidade, aprendidas e não aprendidas, no mínimo e maximizado. | Distinção clara; nomes e custos fáceis de ler, também em recarga. | |
| R4 | Olhar nomes, itens no chão, marcadores "!" e números de dano, no mínimo e maximizado. | Legíveis e proporcionais; o "!" continua fácil de achar. | |
| R5 | Andar, atacar, coletar, salvar (`F5`) e ligar a coleta (`V`). | O histórico mostra esses acontecimentos como Combate, Coleta e Sistema; nada inventado. | |
| R6 | No mínimo e maximizado: recolher e abrir o histórico; clicar e usar a roda sobre ele; recolhido, clicar no canto onde ele estava. | Recolhido fica junto da borda (ou logo acima dos botões) sem cobri-los; sobre o painel o mundo não reage; fora dele reage. | |
| R7 | `F5`, `F2`, `F5` sem carregar; `F4`, `Esc`, `F3`; depois `F9`. | Alerta vermelho em linguagem comum; o `F4` mostra as mesmas frases, o `F3` os textos técnicos numerados na mesma ordem; o carregar encerra o alerta. | |
| R8 | Conversar com um personagem, abrir `I`, `M` e `J` no mínimo. | As janelas não cobrem o estado, os alertas nem as habilidades, e ficam por cima do histórico. | |
| R9 | Fechar com `Esc`. | `resumo.txt` com código 0, save real inalterado e 0 registros do supervisor. | |

Um resultado incerto de pedido não se provoca à mão: ele é conferido pela suíte `hud`. Ao terminar, informe o resultado por número e a pasta impressa.

## Roteiro anterior (`SRC-187`), histórico

Descreve o layout antes da revisão visual; os passos 1, 11 e 12 falam do painel antigo.

| # | O que fazer | Esperado | Resultado |
| --- | --- | --- | --- |
| 1 | Olhar a tela ao abrir. | Vida, energia e XP num painel no alto à esquerda, com "F1 · Controles"; sem texto de ajuda no rodapé, sem "dados sintéticos" e sem identificadores. | |
| 2 | `F1`, ler, `Esc`; depois clicar em "F1 · Controles" e apertar `F1`. | A janela de controles abre e fecha sem cobrir as barras; o jogo não sai. | |
| 3 | `F3` e `F3`. | O painel técnico abre (slot, tick, identificadores) e fecha. | |
| 4 | Arrastar a borda da janela para diminuir ao máximo, na largura e na altura. | A área do jogo para em 800×576; a janela inteira, com a moldura, cabe na área de trabalho; o HUD fica compacto e nada se sobrepõe no HUD fixo. | |
| 5 | No tamanho mínimo, clicar no "−" do rastreador e no "+". | A missão recolhe e volta. | |
| 6 | Maximizar, restaurar e diminuir de novo, duas vezes. | O HUD volta ao normal e ao compacto sem sobras, cortes ou posições presas. | |
| 7 | Conversar com o Artesão Caio e com a Mercadora Tessa, no mínimo e maximizado. | As janelas não cobrem as barras nem a barra de habilidades; a lista rola quando não cabe. | |
| 8 | No mínimo: `I`, `M` e `J`. Arrastar uma delas sobre as barras e usar o botão de restaurar. | Nascem fora das barras; o arraste é livre; restaurar volta ao lugar. | |
| 9 | Clicar, clicar com o direito e usar a roda sobre o painel das barras, o rastreador e o painel do alvo. | O personagem não anda nem ataca, o alvo não muda e o zoom não muda. | |
| 10 | No mínimo, mover a câmera até um nome de personagem passar atrás da barra de habilidades; apertar um botão e segurar. | O nome não aparece através de nenhum botão, nem com ele seguro; os textos da barra se leem. | |
| 11 | `F5`, `F2`, `F5` de novo, sem carregar; depois usar a mesma habilidade duas vezes seguidas. | A gravação depois do `F2` é recusada com "!". Cada alerta aparece inteiro ou é contado em "+N alertas · ver todos (F4)"; a recusa de recarga sai do destaque depois de uns 10 s. | |
| 12 | Com o alerta de pé, abrir a lista por `F4` (e pelo botão, se ele aparecer) e fechar com `Esc`; depois `Shift+F5`. | A lista mostra os alertas por extenso; o salvar que substitui o slot encerra o alerta de gravação. | |
| 13 | `F2`, `F5` (recusado de novo) e `F9`. | O carregar encerra o alerta. | |
| 14 | No tamanho mínimo: abrir o diário com um alvo selecionado e olhar os botões de habilidade. | O painel do alvo não cobre o diário; "Enfraquecimento" não é partido. | |
| 15 | Abrir o inventário e provocar a recusa (`F2`, `F5`). | O aviso do inventário aparece inteiro, sem reticências. | |
| 16 | Olhar o nome sobre o personagem e a recompensa no diário. | "Herói" e nomes de itens, sem "hero" nem "tonic". | |
| 17 | Ler o HUD na escala do Windows em uso (125% neste host). | Textos legíveis no normal e no compacto. | |
| 18 | Jogar um pouco (andar, atacar, coletar) e fechar com `Esc`. | `resumo.txt` com código 0, save real inalterado e 0 registros do supervisor. | |

Um resultado incerto de pedido não se provoca à mão: a regra que o mantém depois de um salvar é conferida pela suíte `hud`.

Ao terminar, informe o resultado por número e a pasta impressa. Memória alta ou travamento ao redimensionar deve ser registrado com o número do passo, sem atribuir causa antes de medição.
