# LAB-005B — Investigação segmentada por Ghidra headless

**Data:** 2026-12-06  
**Estado:** `VALIDATED` — piloto limitado concluído  
**Escopo autorizado:** importação estática sem análise automática integral e inspeção de uma única região pequena.  
**Fora de escopo:** execução do cliente, análise global, `binary_overview`, modificação dos materiais originais, alteração do repositório oficial e commit/push.

## Fonte e continuidade

Este laboratório continua o [LAB-005A-relatorio.md](../LAB-005A/LAB-005A-relatorio.md), que identificou o alvo principal e validou sua estrutura PE. O alvo de análise continuou sendo exclusivamente a cópia privada:

| Campo | Valor |
|---|---|
| Arquivo montado somente leitura | `D:\REA-PW-Lab\targets\elementclient-126.exe` → `/target/elementclient-126.exe` |
| Tamanho | 5.226.496 bytes |
| SHA-256 confirmado antes do piloto | `5FC88D47E01DA3CAEA7D6CE4911B71B0F7085060A2D13889A380FC5BA7F0ED14` |
| Projeto Ghidra privado | `/data/ghidra-projects/lab005b` |
| Volume privado | `rea-pw-lab-data` |

O ZIP original e o executável de origem não foram modificados. O `rea-lab` preexistente não foi alterado.

## Isolamento e orçamento

Foi usada a imagem já instalada `rea-lab:7.0.0-ghidra12.2`, cujo `analyzeHeadless` está em `/opt/ghidra/support/analyzeHeadless`. A execução preservou rede desativada, filesystem raiz somente leitura, `tmpfs /tmp`, remoção de capacidades, `no-new-privileges`, 1 CPU, 2,5 GiB de RAM, 512 PIDs e apenas as montagens do alvo somente leitura, scripts somente leitura e volume privado de dados.

O orçamento máximo autorizado era 20 minutos. A importação e o processamento segmentado terminaram em menos de um minuto de execução efetiva. O aviso `UnknownHostException` do log foi consequência da rede deliberadamente desativada ao tentar resolver o nome local; não indica conexão externa e não impediu a análise.

## Validação de importação sem análise automática

`analyzeHeadless` documenta e aceitou a opção `-noanalysis`. O arquivo foi importado para o projeto privado com essa opção, sem `binary_overview` e sem chamar a análise global. O carregador identificou:

- Loader: Portable Executable (PE);
- linguagem/compilador: `x86:LE:32:default:windows`;
- callbacks TLS em `0x008a9dd4`;
- bibliotecas importadas indisponíveis no projeto isolado — comportamento esperado, pois nenhuma DLL complementar foi montada nem carregada.

A primeira chamada de importação registrou uma falha de compilação no script por incompatibilidade da chamada `Program.getEntryPoint()` com esta versão da API. A importação, contudo, foi salva com êxito. O script foi corrigido para obter o entry point pela tabela de símbolos e o projeto já importado foi processado uma única vez com `-process ... -noanalysis`; não houve segunda importação.

## Região inspecionada

Foi executado somente o script local `Lab005BEntryRegion.java`, com limite rígido de 16 instruções, sem seguir saltos ou fluxo de controle. A evidência declara `auto_analysis=false` e `target_executed=false`.

| Propriedade | Resultado |
|---|---|
| Região | `.text` |
| Endereço inicial | `0x00800870` |
| Instruções solicitadas / decodificadas | 16 / 16 |
| Tipo da sequência | prólogo de função x86 e preparação de quadro de exceção SEH (`FS:[0]`) |
| Referências imediatas observadas | `0x00861f70`, `0x00800c34`, constante `2` |

Os primeiros opcodes observados incluem `PUSH EBP`, `MOV EBP,ESP`, acesso a `FS:[0]`, reserva de `0x68` bytes na pilha e preservação de `EBX`/`ESI`/`EDI`. **Fato comprovado:** essa região é código x86 válido no entry point. **Hipótese limitada:** o padrão é compatível com prólogo de rotina inicial compilada para Windows com manipulação de exceções; ele não identifica, por si só, um subsistema do jogo.

## Indícios de subsistemas

Nenhum subsistema foi atribuído a uma função nesta execução. O único novo indício diretamente observado é a existência de callback TLS, que pode participar de inicialização antes do entry point, mas não foi analisado. Os indícios de dependências de renderização, interface, recursos, comunicação e lógica de jogo permanecem os do LAB-005A, derivados exclusivamente de importações e devem continuar classificados como hipóteses até que uma função/região específica seja analisada.

| Área | Estado após o piloto |
|---|---|
| Inicialização | `UNVERIFIED`; entry point e callback TLS localizados, sem seguir fluxo |
| Renderização | `UNVERIFIED`; somente indícios de importação anteriores (`d3d8`, `DDRAW`) |
| Interface | `UNVERIFIED`; somente indícios de importação anteriores (`USER32`, `GDI32`, `IMM32`) |
| Recursos / assets | `UNVERIFIED`; sem região ou função atribuída |
| Comunicação | `UNVERIFIED`; somente indícios de importação anteriores (`WS2_32`, `WININET`) |
| Lógica de jogo | `UNVERIFIED`; sem região ou função atribuída |

## Evidências, checkpoint e compartilhamento com REA

| Artefato privado | SHA-256 | Estado |
|---|---|---|
| `/data/evidence/lab005b-entry-region.json` (1.017 bytes) | `cc94a9d5bec39542df8313d93de8e5b971ee5261906fc415a6d19c6f4feeaf65` | `VALIDATED` |
| `/data/logs/lab005b-headless.log` | `304c34c84db44864b745185d930c67aead58e5078f1d3f102f4c19baddb4616d` | log de importação preservado |
| `/data/logs/lab005b-headless-region.log` | `c32a6d08eccc4d309ea12688ff35be5a9fbe64c2e382be983bda98c1fc0d6d7d` | log de processamento preservado |
| `/data/logs/lab005b-script-region.log` | `951586da13d05dd644468a61fb3182a6caf61281d7fb06f2b5ccc782d15616fa` | log do script preservado |

O projeto e a evidência estão no mesmo volume privado montado pelo `rea-pw-lab`; portanto, o REA pode acessar os arquivos em uma sessão futura sem copiar o alvo nem repetir a importação. Essa disponibilidade de volume está `VALIDATED`. A ingestão automática no formato de evidência próprio do REA não foi acionada nem demonstrada nesta etapa; permanece `PENDING`.

## Limitações e retomada segura

- Não foi feita análise automática, de fluxo, de funções, de strings, de recursos nem de callbacks TLS.
- Não foram resolvidas DLLs externas, intencionalmente ausentes do ambiente isolado.
- Não se deve inferir uso efetivo de uma biblioteca importada, nem associar os endereços imediatos a dados ou subsistemas sem uma etapa futura limitada.
- O contêiner do piloto foi removido ao terminar; nenhum `rea-pw-lab` ficou ativo.
- Uma retomada deve escolher **uma** região limitada — por exemplo, callback TLS `0x008a9dd4` ou uma referência do entry point — e manter `-process`, `-noanalysis`, o mesmo projeto privado e prazo curto. Qualquer ampliação de perfil de análise exige nova autorização.

## Continuação — catálogo incremental de subsistemas

**Estado:** `EXPERIMENTAL` para mapeamento de subsistemas; as observações estruturais e as evidências persistidas são `VALIDATED`.

### Método complementar REA + Ghidra

Foram reutilizados, sem nova importação, o projeto privado `lab005b`, o checkpoint de entry point e a evidência de importações estáticas produzida pelo REA no LAB-005A. No Ghidra headless, sempre com `-process`, `-noanalysis` e os limites existentes, foram executadas duas consultas curtas:

1. catálogo de símbolos externos, varredura de strings ASCII técnicas apenas em `.rdata`, `.data` e `.data1`, e seleção de até uma string por área;
2. procura limitada de padrões little-endian de 4 bytes na `.text` para os três endereços selecionados.

O segundo método encontra apenas **candidatos de referência bruta**: não desassemblou chamadores, não confirma limite de instrução, xref do Ghidra ou uso em execução. A correspondência automática inicial `ClearAcquired: %d` foi descartada para interface, pois era uma coincidência do filtro textual amplo (`ui`); ela não integra o catálogo abaixo.

### Catálogo de importações e classificação

O Ghidra confirmou as contagens já observadas pelo REA: 20 bibliotecas externas e 467 símbolos externos no projeto. A categorização abaixo é de procedência/dependência, não prova de autoria nem de uso:

| Grupo | Dependências observadas | Interpretação | Confiança |
|---|---|---|---|
| Plataforma Windows | `KERNEL32`, `ADVAPI32`, `USER32`, `GDI32`, `SHELL32`, `WS2_32`, `IMM32`, `OLE32`, `SHLWAPI`, `WININET`, `WINMM` | APIs do sistema e serviços de plataforma | Alta |
| Renderização/áudio de terceiros | `D3D8`, `DDRAW`, `DSOUND`, `SpeedTreeRT` | bibliotecas/middlewares externos indicados pela tabela de importação | Alta para a dependência; baixa para uso de um recurso específico |
| Runtime/compressão | `MSVCRT`, `zlibwapi` | runtime C e compressão de terceiros | Alta para a dependência |
| Candidatas a componentes da aplicação | `ElementSkill`, `ImmWrapper`, `FTDriver` | nomes apontam para especialização do cliente, mas autoria e função permanecem não verificadas | Baixa a média |

### Pontos de interesse selecionados

| Área | Evidência estática | Endereços / referência candidata | Classificação | Confiança |
|---|---|---|---|---|
| Renderização | string `2DRender: %d`; imports `D3D8`, `DDRAW` e `SpeedTreeRT`; família de erros `D3DXERR_*` em `.rdata` | string `0x00850e3c`; padrão bruto na `.text` em `0x0067e06e` | candidato a código de renderização/diagnóstico; não é função confirmada | Média |
| Interface | símbolo/string `CreateWindowExW`; imports `USER32`, `GDI32`, `IMM32` e `ImmWrapper` | referência em dados `0x0085365c`; padrão bruto na `.text` em `0x006bb67a` | candidato a integração de janela/entrada da interface; não identifica UI própria nem fluxo de eventos | Média |
| Recursos/lógica de jogo | string `SkillTask: %d`; import `ElementSkill.dll` (23 símbolos) | string `0x0084e37c`; nenhuma correspondência bruta encontrada na `.text` | indício de domínio de habilidade/tarefa; não há vínculo de código demonstrado | Baixa |

Como contexto adicional, `FindResourceW` foi observado em `0x00853848`, e `GFXELEMENTCOUNT: %d` em `0x00850d70`; são indícios de mecanismos de recursos/gráficos, mas não foram escolhidos como quarto ponto nem aprofundados neste lote.

### Inicialização, terceiros e lógica própria

- **Inicialização:** continua separada dos pontos acima. O LAB-005B anterior localizou o entry point `0x00800870` e callback TLS `0x008a9dd4`; não seguiu seus fluxos.
- **Terceiros/plataforma:** os imports e os nomes `D3DXERR_*` sustentam somente dependências de plataforma, DirectX e middleware, não código próprio do jogo.
- **Lógica própria:** `ElementSkill.dll` e `SkillTask: %d` são os melhores indícios atuais, porém permanecem `UNVERIFIED`; não se atribuiu função, classe ou comportamento ao jogo.

### Evidências incrementais

| Artefato privado | SHA-256 | Conteúdo |
|---|---|---|
| `/data/evidence/lab005b-subsystem-catalog.json` | `0f9979e3a58ccb071b20b346c7875259d9921638d7df2c0b56a80a002614d83f` | catálogo de imports, amostras técnicas e pontos selecionados |
| `/data/evidence/lab005b-point-references.json` | `a9d3ccbc0806d9ba4db189539a0fc9bcde3e1a1938c8aac619434b64edc81ec5` | padrões brutos limitados para os três pontos |
| `/data/logs/lab005b-subsystem-catalog.log` | `72e4bcc8a65360083f980eb55781381d0cb09af5dc55b8eb239a3d64ad14a16a` | execução do catálogo |
| `/data/logs/lab005b-point-references.log` | `d1d42e52af0c508ad54c0f67a8309d2824616b91ca6855c8fe914b47031bd65f` | execução das referências candidatas |

As evidências permanecem no volume privado comum ao `rea-pw-lab`, junto da evidência REA do LAB-005A. A disponibilidade para consulta futura pelo REA é preservada; nenhuma ingestão automática foi forçada ou configurada.

### Limitações atualizadas

- O lote não criou funções, não analisou fluxo, não seguiu xrefs e não decompilou código.
- Nenhuma correspondência bruta foi promovida a xref de instrução ou chamada de função.
- Strings podem ser diagnósticos, nomes de importação ou dados não usados; não comprovam subsistema ativo.
- Não foram executados binários, carregadas DLLs externas ou alterados os limites/isolamento.
- Próxima investigação autorizável: escolher **um** dos candidatos `0x0067e06e` ou `0x006bb67a`, validar o limite de instrução e realizar desassemblagem local de uma janela pequena antes de qualquer fluxo ou decompilação.

## Continuação (investigação temporária) — confirmação de candidatos de renderização e interface

**Data:** 2026-12-06  
**Estado:** `VALIDATED` para validação de instruções, referências cruzadas reais e chamadas confirmadas nos pontos selecionados; mapeamento completo dos subsistemas permanece `EXPERIMENTAL` / `PARTIAL`.  
**Escopo e isolamento preservados:** reutilização do projeto privado `/data/ghidra-projects/lab005b` com `analyzeHeadless -process elementclient-126.exe -noanalysis -readOnly` na imagem `rea-lab:7.0.0-ghidra12.2`, mantendo `--network none`, `--read-only`, `--tmpfs /tmp`, `--cap-drop ALL`, `no-new-privileges`, 1 CPU, 2,5 GiB de RAM, 512 PIDs, alvo somente leitura (SHA-256 conferido antes e depois: `5FC88D47E01DA3CAEA7D6CE4911B71B0F7085060A2D13889A380FC5BA7F0ED14`) e nenhuma execução do binário ou análise global. O repositório oficial `D:\Claude\REA-Perfect-World` não foi alterado.

### Método segmentado (duas execuções curtas, ~25–28 s cada)

1. `Lab005BCandidateValidation.java`:
   - validou limites de instrução e decodificou janelas locais de 24 instruções para os dois padrões brutos anteriores (`0x0067e06e` e `0x006bb67a`);
   - mapeou 465 slots reais de IAT em `.rdata` e verificou instruções exatas (`CALL dword ptr [IAT]`, `JMP dword ptr [IAT]`, `MOV reg, [IAT]`) para APIs prioritárias de renderização e interface.
2. `Lab005BCallersValidation.java`:
   - localizou e decodificou chamadas diretas `CALL rel32` (`E8`) para os thunks confirmados de `Direct3DCreate8` (`0x007798b0`) e `DirectDrawCreate` (`0x007aa250`);
   - verificou referências reais aos slots dinâmicos de `CreateWindowExW` (`0x008f6818`) e `DefWindowProcW` (`0x008f681c`), além de decodificar janelas curtas do resolvedor `0x006bbbfd` (20 instruções) e do ponto de chamada `CreateWindowExA` em `0x006ea19d` (16 instruções).

### Diferenciação rigorosa: padrão bruto vs. referência cruzada real vs. chamada confirmada

| Alvo / Candidato | Padrão bruto anterior | Referência cruzada real (instrução confirmada) | Chamada confirmada | Interpretação técnica validada |
|---|---|---|---|---|
| `rendering_2DRender` (`0x00850e3c`: `"2DRender: %d"`) | `0x0067e06e` (`3c 0e 85 00`) | **Sim:** `0x0067e06d` (`68 3c 0e 85 00` → `PUSH 0x850e3c`) | Indireta local: `0x0067e073` (`CALL EBP`, alvo de `EBP` não resolvido nesta janela) e `0x0067e09a` (`CALL dword ptr [EAX + 0x18]`) | Rotina de parsing de propriedades/flags 2D (também referencia `0x00850e4c`: `"2DBackLayer: %d"` em `0x0067e0a6`, gravando flag booleana em `[ESI + 0x255]`). **Não** é o motor Direct3D em si. |
| `interface_CreateWindowExW` (`0x0085365c`: `"CreateWindowExW"`) | `0x006bb67a` (`5c 36 85 00`) | **Sim:** `0x006bb679` (`68 5c 36 85 00` → `PUSH 0x85365c`), seguida de `0x006bb67e` (`PUSH 0x85353c` → `"user32.dll"`) | **Sim:** `0x006bb683` (`CALL 0x006bbbfd`) + `0x006bb688` (`JMP dword ptr [0x008f6818]`) | **Stub/thunk de resolução dinâmica Unicode (`*W`)** (padrão wrapper de compatibilidade Win9x/NT, seguido de stubs análogos para `DefWindowProcW`, `MultiByteToWideChar` e `DeleteFileW`). O helper `0x006bbbfd` chama `KERNEL32.DLL::GetModuleHandleA` (`0x006bbc15`) e consulta `"GetFileAttributesW"`. **Não** é lógica própria de UI. |
| `D3D8.DLL::Direct3DCreate8` (IAT `0x0083d770`) | 1 ocorrência em `.text` (`0x007798b2`) | **Sim:** `0x007798b0` (`JMP dword ptr [0x0083d770]`, thunk indireto) | **Sim — 3 chamadas diretas `CALL 0x007798b0`:** `0x0040a811`, `0x0043a964`, `0x0070d08a` | `0x0070d08a` referencia logo após `"A3DEngine::Init Error Create IDirect3D8 with version %d"` (`0x008db600`), confirmando inicialização Direct3D 8 em `A3DEngine::Init`. `0x0040a811` referencia `"CECConfigs::Init"` (`0x008aa304`). |
| `DDRAW.DLL::DirectDrawCreate` (IAT `0x0083d020`) | 1 ocorrência em `.text` (`0x007aa252`) | **Sim:** `0x007aa250` (`JMP dword ptr [0x0083d020]`, thunk indireto) | **Sim — 1 chamada direta `CALL 0x007aa250`:** `0x0043aa0b` | Mesma vizinhança de `0x0043a964` (`Direct3DCreate8`), sugerindo rotina de detecção/inicialização de vídeo/dispositivo (hipótese a confirmar). |
| Slot dinâmico `CreateWindowExW` (`0x008f6818`) | 4 ocorrências em `.text` | **Sim:** `0x006bb674` (`PUSH 0x8f6818`), `0x006bb688` (`JMP dword ptr [0x008f6818]`) | **Sim — 2 chamadas indiretas `CALL dword ptr [0x008f6818]`:** `0x0043c4da`, `0x006ea5fd` | Confirma dois pontos reais de criação de janela Unicode via wrapper dinâmico. |
| Slot dinâmico `DefWindowProcW` (`0x008f681c`) | 3 ocorrências em `.text` | **Sim:** `0x006bb699` (`PUSH 0x8f681c`), `0x006bb6ad` (`JMP dword ptr [0x008f681c]`) | **Sim — 1 chamada indireta `CALL dword ptr [0x008f681c]`:** `0x0043c6d9` | Co-localizado com `CreateWindowExW` (`0x0043c4da`) e `ShowWindow` (`0x0043c569`) na região `0x0043c4xx–0x0043c6xx` (candidata forte a ciclo de janela / WindowProc principal). |
| `USER32.DLL::CreateWindowExA` (IAT `0x0083d600`) | 1 ocorrência em `.text` (`0x006ea19f`) | **Sim** | **Sim — 1 chamada indireta:** `0x006ea19d` (`CALL dword ptr [0x0083d600]`) | Co-localizada com `CreateWindowExW` (`0x006ea5fd`) na faixa `0x006ea1xx–0x006ea5xx`. |
| `USER32.DLL::ShowWindow` (IAT `0x0083d6cc`) | 4 ocorrências em `.text` | **Sim** | **Sim — 4 chamadas indiretas:** `0x0042c368`, `0x0042c40f`, `0x0042c6c0`, `0x0043c569` | Confirma pontos de controle de visibilidade de janela. |
| `IMMWRAPPER.DLL` (8 símbolos C++ em `0x0083d10c..0x0083d128`) | 9 ocorrências em `.text` | **Sim** | **Sim — 9 chamadas indiretas `CALL dword ptr [IAT]`** (`0x006f28cd`, `0x006f2914`, `0x006f29ad`, `0x006f3310`, `0x006f3345`, `0x00756240`, `0x0075624f`, `0x007564c8`, `0x0075651e`) | **Correção de hipótese anterior:** os símbolos decorados (`AMImmWrapper::Init`, `LoadImmEffect`, `AMImmEffect::Start/Stop`) indicam wrapper de efeitos **Immersion/force-feedback**, e **não** IME de entrada de texto (`IMM32.dll`). |

### Novas evidências persistidas no volume privado `rea-pw-lab-data`

| Artefato privado | SHA-256 | Conteúdo |
|---|---|---|
| `/data/evidence/lab005b-candidate-validation.json` | `4c2371d0abd59357765cd31c8415e834041252dd951e86f3b0c02818aff9ee63` | validação dos dois candidatos brutos (`0x0067e06e`, `0x006bb67a`), catálogo de IAT prioritária e xrefs/chamadas confirmadas |
| `/data/logs/lab005b-candidate-validation.log` | `b5bd8ca1c836a57e2961533461bbe29a6726f1559c40135686ebdc208c12d3b2` | log headless da validação de candidatos |
| `/data/logs/lab005b-candidate-validation-script.log` | `f454074202d6cfaf8a0ca24929497dd5243c15fb620e68483a25872825e2d36f` | log do script `Lab005BCandidateValidation.java` |
| `/data/evidence/lab005b-callers-validation.json` | `57039930a7b57d9578526c08c5a24e64685148a4865f295d689f5afffc5f8144` | chamadores `CALL rel32` de `Direct3DCreate8`/`DirectDrawCreate`, slots dinâmicos `CreateWindowExW`/`DefWindowProcW`, janela de `0x006bbbfd` e `0x006ea19d` |
| `/data/logs/lab005b-callers-validation.log` | `64942cf8f8279458b31f8c6011e0b4694fdb0defc3e392b43c1dbde7ae23187b` | log headless da confirmação de chamadores |
| `/data/logs/lab005b-callers-validation-script.log` | `d99e067d69ada2cc0c89ef7682869704364018a79fc360f78874ff68df03f2ee` | log do script `Lab005BCallersValidation.java` |

Scripts adicionados localmente em `D:\REA-PW-Lab\scripts\` (montados somente leitura no contêiner): `Lab005BCandidateValidation.java` e `Lab005BCallersValidation.java`.

### Limites e próximos passos recomendados

- Nenhum contêiner `rea-pw-lab` permaneceu ativo; o projeto `lab005b` foi aberto em modo `-readOnly` (sem mutação do banco Ghidra).
- Não foi feita decompilação nem análise global; os limites completos das funções em `0x0070d08a` (`A3DEngine::Init`), `0x0040a811` (`CECConfigs::Init`) e `0x0043c4da–0x0043c6d9` (janela/WindowProc) ainda não foram demarcados integralmente.
- Próxima etapa segmentada recomendada: inspecionar os prólogos e cadeias locais de chamadas das duas regiões recém-confirmadas (`0x0070d08a` para `A3DEngine::Init` e `0x0043c4da` / `0x0043c6d9` para criação/loop de janela), mantendo `-noanalysis -readOnly`.

## Encerramento do LAB-005B — demarcação de funções, cadeia de inicialização e mapa arquitetural inicial

**Data:** 2026-12-06  
**Estado:** `VALIDATED` para demarcação de fronteiras funcionais, cadeia de inicialização confirmada e evidências persistidas; mapa arquitetural consolidado como `PARTIAL` (subsistemas de rede, protocolo, formatos binários de dados e lógica de gameplay permanecem `PENDING` / `UNVERIFIED`).  
**Isolamento e integridade preservados:** todas as execuções reutilizaram `/data/ghidra-projects/lab005b` com `analyzeHeadless -process elementclient-126.exe -noanalysis -readOnly`, `--network none`, `--read-only`, `--tmpfs /tmp`, `--cap-drop ALL`, `no-new-privileges`, 1 CPU, 2,5 GiB de RAM, 512 PIDs e `--rm`. SHA-256 do alvo inalterado (`5FC88D47E01DA3CAEA7D6CE4911B71B0F7085060A2D13889A380FC5BA7F0ED14`). Nenhuma análise global, execução de binário ou alteração do repositório oficial `D:\Claude\REA-Perfect-World`.

### 1. Fronteiras funcionais demarcadas

| Função / Papel confirmado | Início | Fim | Tamanho / Instruções | Prólogo / Epílogo observados | Chamador / Referência confirmada | Confiança |
|---|---|---|---|---|---|---|
| `wWinMain` (inicialização principal do cliente) | `0x0043b420` | `>0x0043ba68` (janela limitada a 450 inst.) | >1.609 B / 450 inst. inspecionadas | `PUSH EBP; MOV EBP,ESP; PUSH -1; PUSH 0x83ee80; PUSH 0x800c34` (SEH) | `CALL 0x0043b420` em `0x008009c6` (CRT startup a partir do entry point `0x00800870`); string `"wWinMain"` em `0x0043b761` | Alta |
| `Client_RegisterClass` (registro da classe de janela) | `0x0043c3d0` | `0x0043c44f` (estimado antes de `0x0043c450`) | ~128 B | Referenciado em `0x0043b730` | `CALL 0x0043c3d0` em `0x0043b730` (`wWinMain`); referencia ponteiro `0x0043c5a0` (`Client_WndProc`) em `0x0043c3f1` | Alta |
| `Client_CreateWindow` (criação e exibição da janela principal) | `0x0043c450` | `0x0043c592` | 323 B / 119 inst. | `MOV EAX,[ESP+4]; SUB ESP,0x10; MOV [0x8f7af4],EAX` … `ADD ESP,0x10; RET` | `CALL 0x0043c450` em `0x0043b750` (`wWinMain`) | Alta |
| `Client_WndProc` (`LRESULT CALLBACK`, `stdcall` 4 args) | `0x0043c5a0` | `0x0043c6e5` | 326 B / 106 inst. | `MOV EAX,[ESP+8]; PUSH EBX/EBP/ESI/EDI; CMP EAX,0x204` … `RET 0x10` | Ponteiro de função gravado em `0x0043c3f1` (dentro de `0x0043c3d0`) | Alta |
| `CECGame::Init` (inicialização do objeto de jogo) | `0x0042a750` | `>0x0042ac2a` (janela limitada a 350 inst.) | >1.243 B / 350 inst. inspecionadas | `MOV EAX,FS:[0]; PUSH -1; PUSH 0x815754` (SEH) | `CALL 0x0042a750` em `0x0043b815` (`wWinMain`) | Alta |
| `CECGame::InitA3DEngine` (ponte cliente → motor gráfico) | `0x0042cd30` | `0x0042d1cb` | 1.180 B / 315 inst. | `PUSH -1; PUSH 0x8158ec; MOV EAX,FS:[0]` … `ADD ESP,0xe0; RET` | `CALL 0x0042cd30` em `0x0042a7e1` (`CECGame::Init`) | Alta |
| `A3DEngine::Init` (inicialização completa do motor Angelica 3D) | `0x0070ce60` | `0x0070dc2b` | 3.532 B / 999 inst. | `MOV EAX,FS:[0]; PUSH -1; PUSH 0x834d69` (SEH) … `ADD ESP,0x40; RET 0x14` | `CALL 0x0070ce60` em `0x0042ce0e` (`CECGame::InitA3DEngine`) | Alta |

### 2. Cadeia confirmada: inicialização do cliente ↔ gerenciamento de janelas ↔ motor gráfico

```text
PE Entry Point 0x00800870 (CRT startup)
  └─ CALL 0x0043b420 @ 0x008009c6 ──► wWinMain (0x0043b420)
       ├─ checagens de launcher/patcher ("game:cpw", ".\patcher.ini", "reportbugs\pwprotector.exe")
       ├─ CALL 0x0043a920 @ 0x0043b5c6 ──► verificação gráfica preliminar (Direct3DCreate8 @ 0x0043a964, DirectDrawCreate @ 0x0043aa0b)
       ├─ CALL 0x0043c3d0 @ 0x0043b730 ──► registro da classe de janela (associa PTR 0x0043c5a0 = Client_WndProc em 0x0043c3f1)
       ├─ CALL 0x0043c450 @ 0x0043b750 ──► Client_CreateWindow (0x0043c450..0x0043c592)
       │    ├─ checagem de instância única ("Element Client" / "ElementClient Window")
       │    ├─ CALL [0x008f6818] @ 0x0043c4da ──► CreateWindowExW (via stub Unicode dinâmico 0x006bb679 → 0x006bbbfd)
       │    └─ USER32::AdjustWindowRect, MoveWindow, ShowWindow (0x0043c569), UpdateWindow, SetForegroundWindow
       └─ CALL 0x0042a750 @ 0x0043b815 ──► CECGame::Init (0x0042a750)
            ├─ CALL [IAT] @ 0x0042a798 ──► ELEMENTSKILL.DLL::GNET::ElementSkill::GetVersion()
            ├─ CALL 0x0042cd30 @ 0x0042a7e1 ──► CECGame::InitA3DEngine (0x0042cd30..0x0042d1cb)
            │    ├─ CALL 0x0070ce60 @ 0x0042ce0e ──► A3DEngine::Init (0x0070ce60..0x0070dc2b)
            │    │    ├─ log ("A3D.log"), Angelica Media / Sound / Video Engine, Angelica Imm Wrapper ("Default.ifr")
            │    │    ├─ CALL 0x007798b0 @ 0x0070d08a ──► thunk D3D8.DLL::Direct3DCreate8
            │    │    └─ A3DDevice, motion blur RT, LightMan, 2DSpriteTexMan, TextureMan, A3DMeshCollector,
            │    │       A3DVertexCollector, Mesh Sorter, A3DFontMan, A3DGFXMan, MoxMan, ModelMan,
            │    │       SurfaceMan, ShaderMan, ImageModelMan, SkinMan, LitModelRender, SkinModelMan,
            │    │       A3DPlants, FPSCounter, A3DGDI, A3DFlatCollector, A3DWireCollector, system font
            │    └─ carga de "Configs\skinmodelvs.cfg" (0x0042d13d)
            └─ fontes (0x0042be50), shadow renderer (0x004143a0/0x004143d0), portrait renderer (0x004133e0/0x004134c0)

Client_WndProc (0x0043c5a0..0x0043c6e5, registrada em 0x0043c3f1):
  ├─ captura/cursor/thread sync (USER32::SetCapture, ReleaseCapture, SetCursor; KERNEL32::SuspendThread, ResumeThread, LeaveCriticalSection)
  ├─ CALL 0x0042c2f0 @ 0x0043c67e ──► despacho de eventos de janela para camada CECGame
  └─ CALL [0x008f681c] @ 0x0043c6d9 ──► DefWindowProcW (via wrapper Unicode dinâmico)
```

### 3. Separação: plataforma vs. bibliotecas de terceiros vs. lógica própria

| Camada | Componentes confirmados | Evidência estática | Confiança |
|---|---|---|---|
| **Plataforma Windows & CRT** | `KERNEL32`, `USER32`, `GDI32`, `ADVAPI32`, `SHELL32`, `WS2_32`, `IMM32`, `OLE32`, `SHLWAPI`, `WININET`, `WINMM`, `MSVCRT`; camada de stubs Unicode dinâmicos (`0x006bb679..0x006bbbfd`) | 465 entradas IAT mapeadas; `CreateWindowExW`/`DefWindowProcW` resolvidos dinamicamente via `0x006bbbfd` + `GetModuleHandleA`; CRT em `0x00800870` | Alta |
| **Bibliotecas / Middleware de terceiros** | `D3D8.DLL` (`Direct3DCreate8`), `DDRAW.DLL` (`DirectDrawCreate`), `DSOUND.DLL`, `SpeedTreeRT.dll` (40 símbolos), `zlibwapi.dll` (3 símbolos), `IMMWRAPPER.DLL` (8 símbolos C++ `AMImmWrapper`/`AMImmEffect` — Immersion force-feedback, carregando `Default.ifr`) | Thunks e chamadas IAT confirmadas (`0x007798b0`, `0x007aa250`, `0x006f28cd..0x0075651e`); strings `D3DXERR_*`, `zlib version error` | Alta |
| **Motor proprietário (Angelica 3D / Media)** | `A3DEngine::Init` (`0x0070ce60..0x0070dc2b`) e gerenciadores `A3DDevice`, `LightMan`, `TextureMan`, `ModelMan`, `SkinModelMan`, `ShaderMan`, `A3DGFXMan`, `A3DFontMan`, `A3DPlants`, `MoxMan`, `Angelica Media/Sound/Video` | 35+ strings literais de inicialização e 98+ chamadas internas confirmadas em `0x0070ce60..0x0070dc2b` | Alta |
| **Lógica própria do cliente (ElementClient / GNET)** | `wWinMain` (`0x0043b420`), gerenciamento de janela (`0x0043c3d0`, `0x0043c450`, `0x0043c5a0`), `CECConfigs::Init` (`0x0040a811`), `CECGame::Init` (`0x0042a750`), `CECGame::InitA3DEngine` (`0x0042cd30`), despacho de janela (`0x0042c2f0`), módulo `ElementSkill.dll` (`GNET::ElementSkill::GetVersion`), parsing de propriedades 2D (`0x0067e06d`: `2DRender: %d`, `2DBackLayer: %d`) | Chamadas diretas confirmadas, strings literais de classes `CEC*`, vínculo IAT com `ELEMENTSKILL.DLL` | Alta para estrutura e vínculos; Baixa/Média para regras internas de gameplay |

### 4. Mapa arquitetural inicial e subsistemas ainda desconhecidos

| Subsistema | Estado após LAB-005B | Cobertura confirmada | Lacunas / Desconhecido |
|---|---|---|---|
| **Bootstrap & Janela Win32** | `VALIDATED` (fluxo principal) | `0x00800870` → `wWinMain` (`0x0043b420`) → `Client_RegisterClass` (`0x0043c3d0`) + `Client_CreateWindow` (`0x0043c450`) + `Client_WndProc` (`0x0043c5a0`) | Loop principal de mensagens (`PeekMessage`/`Run`) e encerramento completo de `wWinMain` após `0x0043ba68` |
| **Motor Gráfico & Mídia (Angelica)** | `VALIDATED` (árvore de inicialização) | `CECGame::InitA3DEngine` (`0x0042cd30`) → `A3DEngine::Init` (`0x0070ce60..0x0070dc2b`) → `D3D8` + 20+ gerenciadores internos | Pipeline de renderização por frame (`Render`/`Tick`), integração detalhada com `SpeedTreeRT.dll` |
| **Configuração & Propriedades UI/2D** | `PARTIAL` | `CECConfigs::Init` (`0x0040a811`), `Configs\skinmodelvs.cfg` (`0x0042d13d`), parsing de flags 2D em `0x0067e06d` (`2DRender: %d`, `2DBackLayer: %d`) | Hierarquia completa de controles/diálogos UI (`AUI*` / `CDlg*`) e despacho interno de `0x0042c2f0` |
| **Pacotes, Assets & Formatos de Dados** | `UNVERIFIED` | Indícios de `zlibwapi.dll`, `Default.ifr`, `Configs\skinmodelvs.cfg`, `MoxMan`, `ModelMan`, `SkinModelMan`, `TextureMan` | Formatos `.pck`, `elements.data`, `tasks.data`, `.ski`/`.bon`/`.mox`/`.gfx`, tabelas de habilidades e scripts de interface |
| **Rede & Protocolo** | `UNVERIFIED` | Apenas imports `WS2_32.dll` (20) e `WININET.dll` (8) | Camada de sockets/sessão (`GNET` / `CECGameSession`), serialização de pacotes e criptografia de transporte |
| **Regras de Gameplay & Habilidades** | `UNVERIFIED` | Chamada confirmada `ELEMENTSKILL.DLL::GNET::ElementSkill::GetVersion()` em `0x0042a798`; string `SkillTask: %d` (`0x0084e37c`) | Estruturas de entidades, combate, inventário, missões, economia e uso efetivo dos outros 22 símbolos de `ElementSkill.dll` |

### 5. Novas evidências persistidas no volume privado `rea-pw-lab-data`

| Artefato privado | SHA-256 | Conteúdo |
|---|---|---|
| `/data/evidence/lab005b-function-boundaries.json` | `adc21a384742886f0fa882727a26159ed8b09279c86148b1c2af7cdb17e1e555` | prólogo e primeiras 700 instruções de `A3DEngine::Init`, chamador `CECGame::InitA3DEngine` (`0x0042ce0e`) |
| `/data/logs/lab005b-function-boundaries.log` | `4a832db723dddd040981efa30271620500588622cc45f8779591ab2ef44abaa4` | log headless da demarcação inicial |
| `/data/logs/lab005b-function-boundaries-script.log` | `03d9a02f56b377354c93a6b05cd99be4b7de62a52ea4ca0478f3008cf8d5b938` | log do script `Lab005BFunctionBoundaries.java` |
| `/data/evidence/lab005b-window-and-init-chain.json` | `6502f3393a9620337ae2d14c898b381b0bd779e3974fccb7d23973c4534c1232` | `A3DEngine::Init` completa (`0x0070ce60..0x0070dc2b`, 999 inst.), `CECGame::InitA3DEngine` completa (`0x0042cd30..0x0042d1cb`) e chamador `CECGame::Init` (`0x0042a7e1`) |
| `/data/logs/lab005b-window-and-init-chain.log` | `b67dac01bc81ce8b185885d74c3b19041cb57dfc10010397f437f43477676d73` | log headless da cadeia de inicialização |
| `/data/logs/lab005b-window-and-init-chain-script.log` | `312773be622f8cac165f02fce2704bcf3beff330f028348f8d4813fca5a7ca4b` | log do script `Lab005BWindowAndInitChain.java` |
| `/data/evidence/lab005b-client-main-unit.json` | `69cd104eb35c47ab3d138098595f157c811c8b07d18b6a4831256144bf7ed883` | `wWinMain` (`0x0043b420`), `Client_CreateWindow` (`0x0043c450..0x0043c592`), `Client_WndProc` (`0x0043c5a0..0x0043c6e5`) e entradas referenciadas em `0x0043b400..0x0043c700` |
| `/data/logs/lab005b-client-main-unit.log` | `cf09340cb14866fe976dd2bd40ac10de72314a90320aa1a4398ab9cd8cad9477` | log headless da unidade principal do cliente |
| `/data/logs/lab005b-client-main-unit-script.log` | `9cad210b27c47a566f171d45fd24cc0d234ecff3d0d628ab20ca000d8c3ba6df` | log do script `Lab005BClientMainUnit.java` |

Scripts adicionados em `D:\REA-PW-Lab\scripts\`: `Lab005BFunctionBoundaries.java`, `Lab005BWindowAndInitChain.java`, `Lab005BExactWindowAndWinMain.java` e `Lab005BClientMainUnit.java`.

### 6. Recomendações para o LAB-005C (formatos e estruturas de dados do jogo)

Com o mapa de inicialização do cliente e do motor Angelica consolidado no LAB-005B, o **LAB-005C** pode avançar de forma estática, segmentada e segura diretamente sobre os pontos de carga de arquivos e estruturas de dados, mantendo `-process -noanalysis -readOnly`:

1. **Sistema de arquivos empacotados (`.pck` / `zlibwapi.dll`):**
   - Localizar os 3 slots IAT de `zlibwapi.dll` e suas chamadas indiretas confirmadas em `.text` para identificar o leitor de pacotes (camada `AFilePackage` / `AFilePackMan`) e sua tabela de índices/compressão.
2. **Tabelas de dados do jogo (`elements.data`, `tasks.data`, `configs`):**
   - Fazer busca segmentada em `.rdata`/`.data` por nomes de arquivos de dados (`.data`, `.pck`, `.cfg`, `.ini`, `.xml`, `.txt`, `.ski`, `.ecm`, `.gfx`) e validar apenas os respectivos chamadores diretos no código de carga a partir de `CECGame::Init` (`0x0042a750`, especialmente a sequência de inicializadores entre `0x0042a805` e `0x0042ac0e`).
3. **Estruturas de modelos, texturas e interface:**
   - Usar os construtores/inicializadores já apontados em `A3DEngine::Init` (`TextureMan`, `ModelMan`, `MoxMan`, `SkinModelMan`, `A3DGFXMan`) e o leitor de propriedades 2D (`0x0067e06d`, `"2DRender: %d"` / `"2DBackLayer: %d"`) como âncoras para mapear os layouts de descritores de interface e assets sem análise global.
4. **Higiene e governança:**
   - Preservar o isolamento do `rea-pw-lab`, não montar nem distribuir assets proprietários no repositório oficial e registrar cada formato descoberto distinguindo fato observado no binário, inferência de layout e item não verificado.


