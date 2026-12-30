# LOTE060-B — roteiro de aceite humano da oficina (perfil interativo, 1024 MiB)

Fonte `SRC-166`, 29/12/2026. Estado: **aceite geral `APPROVED`** pelo proprietário (`SRC-167`, confirmado em `SRC-168` com `VERIFIED_WITH_CAVEATS`, 29/12/2026); antes, `PENDING`. Substitui, para a execução, o [roteiro anterior](LOT-060-B-VALIDATION.md#roteiro-de-aceite-humano-pending), que fica como histórico.

O uso de 1024 MiB vale **só para esta sessão**, pelo argumento `--memory-mb 1024`. O padrão do perfil continua 768 MiB até a avaliação do proprietário.

**Atualização (`SRC-167`):** depois da avaliação, o padrão do perfil passou a 1024 MiB; o argumento explícito nos comandos abaixo continua válido. A aprovação é **geral**: os passos 1 a 14 não têm resultado individual e a tabela de registro não foi preenchida. O que os registros mostram e o que não mostram está nas [evidências](LOT-060-B-VALIDATION.md#aceite-humano-geral-e-conferência-das-evidências-src-167-29122026).

## Antes de começar

- **`Esc` sem nenhuma janela aberta fecha o jogo.** Salve com `F5` antes de usar `Esc`.
- **Sem foco, a imagem congela.** Isso é esperado: a renderização é suspensa em segundo plano e a simulação continua.
- **Arraste manual da borda nunca foi medido.** O roteiro automático chegou a 865 MiB; arrastar pode pedir mais que 1024 e derrubar o jogo. Aperte `F5` antes dos blocos 7 e 8.
- O jogo só inicia com **2560 MiB de RAM livre** e é encerrado se a livre cair abaixo de 1024 MiB. Feche o que for pesado e não rode a CI ao mesmo tempo.
- Prazo de 3600 s por abertura. Aos 55 min aparece um aviso **no terminal**, não no jogo.
- Não é preciso compilar: o `Rea.ClientHost` `Release` existente é o das execuções anteriores.

## Comandos (PowerShell)

### Terminal 1 — preparar a sessão

Os saves, a memória e os registros ficam em uma pasta nova fora do repositório. Seus saves reais não são usados.

```powershell
Set-Location D:\Claude\REA-Perfect-World
$py = "$env:LOCALAPPDATA\Programs\Python\Python313\python.exe"
$env:REA_DOTNET = 'D:\REA-PW-Lab\tools\dotnet-sdk-10.0.405\dotnet.exe'
$env:REA_GODOT = "$env:LOCALAPPDATA\Microsoft\WinGet\Packages\GodotEngine.GodotEngine_Microsoft.Winget.Source_8wekyb3d8bbwe\godot_console.exe"

$sessao = "$env:USERPROFILE\REA-private\aceite-060b-$(Get-Date -Format yyyyMMdd-HHmm)"
New-Item -ItemType Directory -Force $sessao | Out-Null
$env:REA_SUPERVISOR_LOGS = "$sessao\supervisor"
$saves = "$sessao\saves.db"
$antigo = "$PWD\game\client\region-long-travel-scenario.json"

$real = "$env:APPDATA\Godot\app_userdata\REA synthetic client\saves.db"
if (Test-Path $real) { (Get-FileHash $real).Hash | Set-Content "$sessao\save-real-antes.txt" }
$sessao
```

### Terminal 2 — amostrar a memória

Abra um segundo PowerShell e deixe este bloco rodando. Ele espera o jogo abrir, grava uma amostra por segundo e para quando o jogo fecha. **Rode de novo antes de cada parte.** Fica fora do job, então não consome o orçamento.

```powershell
$sessao = (Get-ChildItem "$env:USERPROFILE\REA-private" -Directory -Filter 'aceite-060b-*' | Sort-Object Name | Select-Object -Last 1).FullName
$csv = "$sessao\memoria-$(Get-Date -Format HHmmss).csv"
'hora;godot_mib;core_mib;soma_mib' | Set-Content -Encoding utf8 $csv
$visto = $false
$core = $null
while ($true) {
    $g = @(Get-Process -Name godot, godot_console -ErrorAction SilentlyContinue)
    if ($g.Count -eq 0) { if ($visto) { break }; Start-Sleep 1; continue }
    $visto = $true
    if (-not $core -or $core.HasExited) {
        $id = Get-CimInstance Win32_Process -Filter "Name='dotnet.exe'" | Where-Object CommandLine -like '*Rea.ClientHost*' | Select-Object -First 1 -ExpandProperty ProcessId
        $core = if ($id) { Get-Process -Id $id -ErrorAction SilentlyContinue }
    }
    $gm = ($g | ForEach-Object { $_.PrivateMemorySize64 } | Measure-Object -Sum).Sum / 1MB
    $cm = 0
    if ($core) { $core.Refresh(); if (-not $core.HasExited) { $cm = $core.PrivateMemorySize64 / 1MB } }
    '{0:HH:mm:ss};{1:F0};{2:F0};{3:F0}' -f (Get-Date), $gm, $cm, ($gm + $cm) | Add-Content -Encoding utf8 $csv
    Start-Sleep -Seconds 1
}
"Gravado: $csv"
```

### Parte 0 — criar um save anterior (`0.17.0`), 2 min

No terminal 1:

```powershell
& $py -B game/tools/play.py --memory-mb 1024 --seconds 3600 $env:REA_GODOT --path game/client res://region.tscn -- --scenario $antigo --saves $saves | Tee-Object "$sessao\parte-0.txt"
"codigo de saida: $LASTEXITCODE"
```

No jogo: ande alguns passos, `F5`, `Esc`.

### Parte 1 — sessão principal, pelo menos 30 min

```powershell
& $py -B game/tools/play.py --memory-mb 1024 --seconds 3600 $env:REA_GODOT --path game/client res://region.tscn -- --saves $saves | Tee-Object "$sessao\parte-1.txt"
"codigo de saida: $LASTEXITCODE"
```

### Parte 2 — reabrir e conferir a persistência, 3 min

```powershell
& $py -B game/tools/play.py --memory-mb 1024 --seconds 3600 $env:REA_GODOT --path game/client res://region.tscn -- --saves $saves | Tee-Object "$sessao\parte-2.txt"
"codigo de saida: $LASTEXITCODE"
```

### Fechamento

```powershell
if (Test-Path $real) {
    if ((Get-FileHash $real).Hash -eq (Get-Content "$sessao\save-real-antes.txt")) { 'save real: inalterado' } else { 'save real: MUDOU' }
}
Get-ChildItem "$sessao\supervisor" -ErrorAction SilentlyContinue    # vazio = nenhuma falha registrada
Get-ChildItem $sessao -Filter 'memoria-*.csv' | ForEach-Object {
    "== $($_.Name)"
    # sem os 30 s de abertura e os 5 s de encerramento, que distorcem o mínimo
    Import-Csv $_.FullName -Delimiter ';' | Select-Object -Skip 30 | Select-Object -SkipLast 5 | Group-Object { $_.hora.Substring(0, 4) + '0' } | ForEach-Object {
        $m = $_.Group | ForEach-Object { [int]$_.soma_mib } | Measure-Object -Minimum -Maximum
        [pscustomobject]@{ bloco_10_min = $_.Name; minimo = $m.Minimum; maximo = $m.Maximum; amostras = $m.Count }
    } | Format-Table -AutoSize
}
```

Ao fechar o jogo, a linha `perfil interativo: pico do job …` aparece no terminal 1 **acima** da saída do Godot. Ela não vai para o `parte-N.txt`, mas o mesmo valor está lá como `peak_job_mib`.

## Roteiro

Controles: `WASD`/setas ou clique no chão para andar; botão direito gira a câmera; roda, zoom; `E` pula; `Tab` alvo; `Espaço` golpe; `Q` tiro; `1`–`4` habilidades; `X` cancela; `Z` coleta; `V` coleta automática; `I` inventário; `T` falar; `J` missões; `N` minimapa; `M` mapa regional; `P` pausa; `F5` salva (`Shift+F5` substitui); `F9` carrega; `F6` continua o autosave.

Os tempos da parte 1 somam 35 min. Anote o horário de início.

| # | Min | O que fazer | Esperado |
| ---: | ---: | --- | --- |
| 1 | 2 | Espere 1 min parado. `F9`, `F7`, `F7` de novo, `F9` | `F9` não converte; o 1º `F7` converte uma cópia do `long-travel`; o 2º recusa sobrescrever; `F9` carrega |
| 2 | 4 | **Navegação:** `WASD`, `E`, giro e zoom; clique para andar e `X` para cancelar; contorne as árvores ao norte do acampamento, girando a câmera; escolha um destino distante no mapa (`M`) | O corpo não atravessa obstáculos; a árvore que cobre o personagem não derruba o jogo; a viagem chega ou diz o motivo |
| 3 | 3 | **Minimapa:** `N` esconde e mostra; roda sobre ele; botão `Norte`/`Câmera`; clique nele; arraste a janela; abra o mapa regional, aproxime, desloque e clique | Clique viaja ao ponto; roda sobre a janela não muda o zoom da câmera; `M`/`Esc` fecha o mapa |
| 4 | 5 | **Combate:** derrote os slimes do prado (nordeste) com golpe, tiro e habilidades; `X`; recolha com `Z`, clique e `V`; junte 3 ou mais géis | Vida, energia e recargas mudam; saque vai ao inventário; se cair, volta ao Acampamento da Ilda |
| 5 | 4 | **Fabricação:** Artesão Caio, ao sul; `T` (se abrir a Mercadora, afaste-se pelo sul). Fabrique por clique e por `Enter`; continue até faltar gel e tente de novo; `C` consome um tônico depois de gastar energia | Uma unidade por pedido: −3 géis, +1 tônico, "o Core fabricou"; sem gel, recusa e nada muda |
| 6 | 5 | **Missões:** com a Ilda, aceite "Notícias do Batedor"; fale com o Bento e entregue; aceite "Gosma no Prado"; `J`; abra a oficina com gel; cumpra e entregue à Ilda | Diário acompanha; o gel pedido aparece reservado e recusa fabricar sem 3 disponíveis; recompensa paga uma vez |
| 7 | 3 | `F5`. **Redimensionamento:** arraste a borda devagar (10 s), pare 10 s; arraste rápido vai e vem (10 s), pare 10 s; deixe bem pequena e bem grande, com oficina e minimapa abertos | Interface legível; janelas dentro da tela; personagem e câmera não mudam sozinhos |
| 8 | 2 | **Maximização:** maximize e restaure 3 vezes com 5 s entre elas; depois 3 vezes em sequência | Sem travar nem cair; layout se ajusta |
| 9 | 2 | **Minimização:** 3 vezes por 10 s; uma durante uma viagem longa e uma com a oficina aberta | Volta com a imagem atual; a viagem andou; nada foi fabricado sozinho |
| 10 | 2 | **Segundo plano:** durante uma viagem, `Alt+Tab` por 30 s; segure `W` e use `Alt+Tab`; repita perto de um slime em combate | O mundo continua; o personagem não fica andando com a tecla solta; nenhum comando seu é criado; áudio mudo |
| 11 | 2 | **Pausa:** `P` em combate; espere 20 s; minimize e restaure; `P` de novo | "PAUSADO" continua visível após restaurar; nada se move nem é aceito; retoma do mesmo estado |
| 12 | 2 | **Persistência:** com progresso novo, volte ao acampamento; anote Ouro, XP, géis, tônicos e missões; `F5`; gaste um tônico; `F9`; `R` e depois `Esc` | Autosave avisado ao chegar; `F9` devolve o tônico; `R` pede confirmação e `Esc` cancela |
| 13 | até fechar 30 | Repita combate (4), arraste (7) e minimização (9) até completar **pelo menos 30 min** desde a abertura. Termine com `Shift+F5`, anote os valores e `Esc` sem janela aberta | Código de saída 0 |
| 14 | parte 2 | Reabra. Aperte `F5` **antes** de carregar; depois `F9`; confira os valores; `F6` | `F5` recusa sobrescrever um save não carregado; `F9` mostra o anotado; `F6` carrega o autosave do acampamento |

### Opcional: fim do prazo (critério 5 do perfil), 5 min

Rode a parte 2 com `--seconds 300`, `F9`, ande, `F5` por volta dos 4 min e deixe o prazo acabar. Esperado: aviso no terminal, `BLOCKED` com a mensagem de prazo (código 75), registro em `supervisor` e, ao reabrir, `F9` com o último `F5`.

## Como avaliar

**Reprova:** jogo que fecha ou trava sozinho; "Core indisponível"; `BLOCKED` ou código diferente de 0 (fora o teste de prazo); "Houve alocação negada" na linha `perfil interativo: pico do job`; mínimo de memória subindo bloco após bloco; comportamento diferente da coluna "Esperado".

**Registrar sem reprovar sozinho:** pico acima de 819,2 MiB. A meta experimental de 80% segue **não atingida** e é avaliada pelo proprietário.

Se houver negativa de memória, anote o que fazia e o horário. Não há orçamento maior: 1024 MiB é o teto do perfil.

## Registro (preencher)

| Campo | Valor |
| --- | --- |
| Data, início e fim da parte 1 | |
| Pico do job informado (partes 0, 1, 2) | |
| Códigos de saída (partes 0, 1, 2) | |
| Registros em `supervisor` | |
| Mínimos e máximos por bloco de 10 min | |
| Save real inalterado | |
| Passos 1 a 14: aprovado, reprovado ou não executado | |
| Observações | |
| Decisão do proprietário (aceite; padrão de memória) | |

## Limites deste roteiro

- A amostragem de 1 em 1 s pode perder picos curtos; o pico válido é o que o perfil informa no fim.
- Não se produzem à mão resposta incerta, host perdido e reconexão; são cobertos pela suíte.
- Perda de foco com pedido de fabricação em andamento dura cerca de 50 ms: não dá para provocar à mão.
- Os tempos por bloco são estimativas, não medidas.
