# LOTE061 — aceite humano (personagens, perfil interativo)

Usa o perfil interativo `EXPERIMENTAL` no padrão atual (1024 MiB, 3600 s) e saves isolados.

| Aceite | Estado |
| --- | --- |
| Geral da implementação de `SRC-170` | **`APPROVED`** (`SRC-171`), com os limites abaixo |
| Aproximação por clique (D61-02 revisado) | **`APPROVED`** (`SRC-172`), geral, com os limites abaixo |

## Aceite da aproximação registrado (`SRC-172`, 30/12/2026)

O proprietário aprovou o aceite humano geral da aproximação automática. Registros privados conferidos só por leitura, por volta de 00:00 de 30/12:

| Item | Achado |
| --- | --- |
| Sessão | iniciada em 29/12 às 23:50:47, sobre `1a1dcc1` e a árvore com os arquivos do lote; o código do cliente não mudou desde antes do início |
| Encerramento | **o jogo ainda estava aberto**: sem código de saída, duração final, pico de memória nem `resumo.txt` |
| Supervisor | nenhum registro de falha até a conferência, na pasta da sessão nem na padrão |
| Save isolado | cópia aprovada em `PRAGMA integrity_check`; 1 registro, gravado às 23:51:43 |
| Save real | cópia aprovada em `integrity_check`; última gravação em 29/12 às 16:35, antes das duas sessões de aceite |
| Save isolado do aceite geral | cópia aprovada em `integrity_check`; 3 registros |

Os registros não contradizem a aprovação, mas não a completam: não há resultado por passo, e a comparação final do save real e a contagem de registros do supervisor, previstas no bloco, só rodam quando o jogo fecha.

### Encerramento da sessão (`SRC-173`, 30/12/2026)

O proprietário confirmou o aceite satisfatório e pediu para completar o registro. A tabela acima é o estado com o jogo aberto; o jogo fechou em 30/12 às 00:06:47.

| Item | Resultado |
| --- | --- |
| Código de saída | 0 |
| Duração | 960 s com a janela aberta (não é tempo de jogo medido) |
| Pico de memória do job | 460,2 MiB de 1024 MiB (44,9%); supervisor 18,6 MiB |
| Memória livre do host | 5809 MiB no início, 5249 MiB no ponto mais baixo |
| Processos restantes | 0 |
| Save real | inalterado na comparação do bloco; cópia aprovada em `integrity_check`; última gravação em 29/12 às 16:35 |
| Save isolado | cópia aprovada em `integrity_check`; 1 registro, das 23:51:43 |
| Registros do supervisor | 0 na pasta da sessão; nenhum novo na pasta padrão |
| Saída do jogo | sem mensagem de erro |

Continua sem resultado individual por passo.

## Aceite geral registrado (`SRC-171`, 29/12/2026)

O proprietário declarou o aceite humano geral do LOTE061 satisfatório. Os registros privados da sessão foram conferidos só por leitura e não o contradizem: duas aberturas com código de saída 0, save real inalterado, nenhum registro de falha do supervisor e picos do job de 476,7 e 464,4 MiB.

Limites preservados:

- a parte 1 durou cerca de 3 minutos, contra cerca de 15 estimados no roteiro;
- os passos não têm resultado individual, e a tabela de registro não foi preenchida;
- não houve amostragem de memória separada;
- o aceite é do comportamento anterior à revisão de D61-02 (clique distante só avisava).

## Roteiro curto: aproximação por clique (`SRC-171`)

Cerca de 5 minutos. Precisa de 2560 MiB livres. Cole o bloco em um PowerShell novo.

```powershell
Set-Location D:\Claude\REA-Perfect-World
$py = "$env:LOCALAPPDATA\Programs\Python\Python313\python.exe"
$env:REA_DOTNET = 'D:\REA-PW-Lab\tools\dotnet-sdk-10.0.405\dotnet.exe'
$env:REA_GODOT = "$env:LOCALAPPDATA\Microsoft\WinGet\Packages\GodotEngine.GodotEngine_Microsoft.Winget.Source_8wekyb3d8bbwe\godot_console.exe"
$sessao = "$env:USERPROFILE\REA-private\aceite-061b-$(Get-Date -Format yyyyMMdd-HHmmss)"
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

| # | O que fazer | Esperado |
| ---: | --- | --- |
| 1 | De longe, clique num personagem | Marcador de destino; anda até perto e a conversa abre sozinha, uma vez |
| 2 | Clique num distante e, no caminho, em outro | Vai ao segundo e conversa só com ele |
| 3 | Clique num distante e aperte `X`; repita com `W` e com um clique no chão | Para ou muda de rumo; nenhuma conversa abre depois |
| 4 | Clique num distante, aperte `P`, espere e aperte `P` | Continua e conversa na chegada |
| 5 | Clique num distante, use `Alt+Tab` por 30 s e volte depois da chegada | Nada abre enquanto está fora; a conversa abre ao voltar |
| 6 | De trás do Caio, clique na Tessa | Para num lado livre e conversa com ela |
| 7 | Clique num distante, `F5` no caminho, `F9`, `Y` | Ao retomar, anda e não abre conversa |
| 8 | No minimapa ou no mapa (`M`), clique num personagem | Só o aviso, como antes |
| 9 | Clique em alguém ao alcance e use `T` | Igual ao aceite anterior |

Feche com `Esc` sem janela aberta.

**Reprova:** conversa com personagem diferente do clicado; conversa que abre depois de cancelar, ou sem foco; herói que não para; jogo que fecha ou trava sozinho; código diferente de 0; save real alterado.

**Registro (preencher):** data e duração; `resumo.txt`; passos 1 a 9 (aprovado, reprovado ou não executado); observações; decisão.

## Roteiro geral (`SRC-170`, já avaliado)

O texto abaixo é o que foi usado no aceite geral. O passo 4 vale só para o comportamento anterior à revisão.

### Antes de começar

- **`Esc` sem nenhuma janela aberta fecha o jogo.** Salve com `F5` antes, se quiser conferir depois.
- O jogo só inicia com **2560 MiB de RAM livre**. Feche jogos e o navegador e não rode a CI ao mesmo tempo.
- Não é preciso compilar: o `Rea.ClientHost` `Release` existente serve.
- O bloco abaixo abre o jogo **duas vezes** (parte principal e reabertura). Cole tudo de uma vez em um PowerShell novo.

### Bloco único (PowerShell)

```powershell
Set-Location D:\Claude\REA-Perfect-World
$py = "$env:LOCALAPPDATA\Programs\Python\Python313\python.exe"
$env:REA_DOTNET = 'D:\REA-PW-Lab\tools\dotnet-sdk-10.0.405\dotnet.exe'
$env:REA_GODOT = "$env:LOCALAPPDATA\Microsoft\WinGet\Packages\GodotEngine.GodotEngine_Microsoft.Winget.Source_8wekyb3d8bbwe\godot_console.exe"
$sessao = "$env:USERPROFILE\REA-private\aceite-061-$(Get-Date -Format yyyyMMdd-HHmmss)"
New-Item -ItemType Directory -Force $sessao | Out-Null
$env:REA_SUPERVISOR_LOGS = "$sessao\supervisor"
$saves = "$sessao\saves.db"
$real = "$env:APPDATA\Godot\app_userdata\REA synthetic client\saves.db"
$antes = if (Test-Path $real) { (Get-FileHash $real).Hash } else { 'ausente' }
git rev-parse HEAD | Tee-Object "$sessao\base.txt"
git status --porcelain | Out-File -Encoding utf8 "$sessao\arvore.txt"
foreach ($parte in 1, 2) {
    "=== parte $parte ===  $(Get-Date -Format HH:mm:ss)"
    & $py -B game/tools/play.py $env:REA_GODOT --path game/client res://region.tscn -- --saves $saves 2>&1 | ForEach-Object { "$_" } | Tee-Object "$sessao\parte-$parte.txt"
    "parte $parte - codigo de saida: $LASTEXITCODE - fim: $(Get-Date -Format HH:mm:ss)" | Tee-Object -Append "$sessao\resumo.txt"
    if ($LASTEXITCODE -ne 0) { break }
}
$depois = if (Test-Path $real) { (Get-FileHash $real).Hash } else { 'ausente' }
"save real: $(if ($antes -eq $depois) { 'inalterado' } else { 'MUDOU' })" | Tee-Object -Append "$sessao\resumo.txt"
"registros do supervisor: $(@(Get-ChildItem "$sessao\supervisor" -ErrorAction SilentlyContinue).Count)" | Tee-Object -Append "$sessao\resumo.txt"
"pasta: $sessao"
```

### Parte 1 — roteiro (cerca de 15 min)

Personagens: Guardiã Ilda (acampamento), Batedor Bento (a leste, mais ao norte), Instrutora Dalva, Mercadora Tessa e Artesão Caio (ao sul, perto um do outro).

| # | O que fazer | Esperado |
| ---: | --- | --- |
| 1 | Passe o mouse sobre cada personagem, no corpo e no nome | Anel no chão sob ele e cursor de mão; some ao sair |
| 2 | Perto de cada um dos cinco, clique no corpo e, depois de `Esc`, no nome | Abre a conversa com o personagem destacado, nunca com outro |
| 3 | Entre a Tessa e o Caio, clique em um e depois no outro, de lados diferentes. Na janela pequena, a oficina do Caio pode cobrir a Tessa: arraste-a pelo título | Troca de conversa; clicar de novo no mesmo não recomeça |
| 4 | De longe, clique em um personagem | Aviso "chegue perto e clique no personagem ou aperte T"; não anda |
| 5 | Clique no chão para viajar e, ainda ao lado de um personagem, clique nele | Para de andar e conversa |
| 6 | `T` perto de um personagem | Funciona como antes |
| 7 | Com a conversa, o inventário (`I`), o minimapa (`N`) ou o mapa (`M`) por cima de um personagem, passe o mouse e clique | Sem anel; o clique fica na janela |
| 8 | Compare o Caio com a Dalva | O Caio tem avental e cores próprias |
| 9 | Veja o minimapa e o mapa regional (`M`); desligue e ligue o filtro "Artesão" | Martelo no Caio, na legenda e no filtro; dá para distinguir sem olhar a cor |
| 10 | Derrote um slime, clique na criatura e clique no item que caiu | Alvo e coleta como antes |
| 11 | Passe o mouse sobre personagens em pausa (`P`) e girando a câmera (botão direito) | Sem anel |
| 12 | `F5`, anote onde está, e feche com `Esc` sem janela aberta | Código de saída 0 |

### Parte 2 — reabertura (2 min)

`F9`, confira a posição; clique em um personagem perto; feche com `Esc`.

### Como avaliar

**Reprova:** conversa com personagem diferente do destacado; clique que atravessa janela ou HUD; item no chão perdendo para um personagem; jogo que fecha ou trava sozinho; `BLOCKED`; código diferente de 0; save real alterado.

**Registrar sem reprovar sozinho:** pico acima de 819,2 MiB (meta experimental de 80%, já não atingida).

### Registro (não preenchido)

| Campo | Valor |
| --- | --- |
| Data e duração | |
| Conteúdo de `resumo.txt` e `peak_job_mib` | |
| Passos 1 a 12 e parte 2: aprovado, reprovado ou não executado | |
| Destaque e aparência: legíveis? | |
| Observações | |
| Decisão do proprietário | |

## Limites

- Não há amostragem de memória separada: vale o pico que o perfil informa no fim.
- A disputa exata entre criatura e personagem sobrepostos é coberta pela suíte; é difícil provocar à mão.
