# LAB-005A — Primeira investigação do Perfect World

**Estado:** BLOCKED antes da análise  
**Data:** 2026-12-06  
**Escopo solicitado:** análise estática supervisionada em REA/Ghidra; nenhum binário executado.

## Fontes consultadas

- `D:\Claude\REA-Perfect-World\decisions\DEC-026.md` — investigação autorizada exige procedência, hash, análise estática e isolamento; não autoriza redistribuição ou reaproveitamento automático.
- `D:\Claude\REA-Perfect-World\decisions\DEC-027.md` — investigação é linha supervisionada e candidata, dependente de DEC-026.
- Registros LAB-001–LAB-004D consolidados no projeto oficial, especialmente LAB-003 e LAB-004D.

## Seleção preliminar, sem abertura

Foi feito somente o inventário de nomes/tamanhos de executáveis autorizados. O candidato principal identificado é:

```text
D:\Claude\Perfect World\Para o REA\PWLug-Clássico\element\ElementClient.exe
```

**Fato comprovado:** o arquivo existe e tem 12.293.120 bytes.  
**Hipótese:** pelo nome/localização, é candidato a cliente principal.  
**Desconhecido:** versão interna, arquitetura, hash, seções, imports, bibliotecas, subsistemas e correspondência exata com Perfect World 1.2.6. Nenhum desses dados foi inferido.

## Verificação de isolamento

O MCP `rea-lab` ativo foi confirmado como Docker isolado com rede `none`, sistema somente leitura, `tmpfs` em `/tmp`, capacidades removidas, `no-new-privileges`, memória limitada e PID limitados. Contudo, sua única montagem de alvo é:

```text
D:\REA-Lab\fixtures\mathfix.exe -> /target/mathfix.exe (read-only)
```

O `ElementClient.exe` não está montado no contêiner atual. Portanto, abrir o novo alvo pelo MCP vigente não é possível sem alterar a configuração de montagem/escopo. Como não há ambiente REA isolado já configurado para esse arquivo, a condição de isolamento prévia à análise não foi satisfeita.

## Resultado e continuidade

Nenhum binário foi aberto, executado, copiado, hashado, decompilado, anotado ou exportado. Não houve acesso a rede, credenciais ou dados pessoais; não foram alterados o ambiente REA, o projeto oficial, Git, ou a configuração global do MCP.

O próximo passo exige autorização explícita para criar **um novo MCP de projeto/laboratório**, separado do `rea-lab` existente, que monte exclusivamente esse executável como somente leitura e use novo volume privado de checkpoints, preservando `--network none` e demais limites. Só após a verificação dessa configuração poderá começar a análise estática.

## Retomada autorizada — `rea-pw-lab`

**Estado:** BLOCKED por timeout do provedor; configuração e isolamento `VALIDATED`.

### Referência selecionada

LAB-001 confirma que `PWLug-Clássico` é apenas referência complementar. A referência principal foi localizada dentro de `PW.zip` no caminho interno `PW 126 CLIENTE/element/elementclient.exe`.

Foi extraído **somente** esse arquivo para:

```text
D:\REA-PW-Lab\targets\elementclient-126.exe
```

O arquivo original no ZIP não foi alterado. Identidade da cópia de análise:

| Campo | Valor |
|---|---|
| Tamanho | 5.226.496 bytes |
| SHA-256 | `5FC88D47E01DA3CAEA7D6CE4911B71B0F7085060A2D13889A380FC5BA7F0ED14` |
| Arquitetura histórica | x86, conforme inventário LAB-001; ainda não revalidada pelo REA nesta sessão |
| Versão “1.2.6” | proveniente do nome da pasta; não confirmada por metadado interno |

### Isolamento do novo MCP

Foi criado `rea-pw-lab` sem alterar `rea-lab`. A configuração validada monta apenas a cópia de análise como leitura em `/target/elementclient-126.exe`, usa o volume privado `rea-pw-lab-data` em `/data`, e aplica:

- `--network none`;
- `--read-only` e `--tmpfs /tmp`;
- `--cap-drop ALL` e `no-new-privileges`;
- `--cpus 0.25`, `--memory 2500m`, `--pids-limit 512`.

Uma negociação MCP interativa foi concluída com sucesso: o servidor REA 7.0.0 respondeu a `initialize` e `tools/list`. Nenhuma ferramenta de análise foi chamada nesse teste.

### Tentativa estática única

Foi iniciada uma única sessão MCP para `open_binary` e inspeções estáticas planejadas (`binary_overview`, layout PE, imports, hardening e segmentos), com exportação de evidência/checkpoint prevista para o volume privado. Sob o limite de 0,25 CPU, o provedor Ghidra não respondeu dentro do intervalo controlado. A sessão foi encerrada sem reenvio de comandos.

O contêiner correspondente foi identificado por suas montagens, rede e limites e parado isoladamente; os contêineres do `rea-lab` anterior não foram modificados. O hash do alvo foi conferido após o encerramento e permanece inalterado.

### Resultado factual

- **Comprovado:** referência principal correta selecionada; extração mínima, hash e isolamento do `rea-pw-lab` validados; servidor MCP disponível.
- **Não obtido:** cabeçalho PE, arquitetura revalidada, seções, bibliotecas/imports, dependências, tecnologias, subsistemas, pontos de interesse, anotações Ghidra, checkpoint e bundle de evidências.
- **Hipóteses:** nenhuma inferência nova de subsistemas foi registrada.
- **Próximo bloqueio:** diagnóstico do timeout do Ghidra ou ajuste de limite de CPU/tempo para uma futura tentativa expressamente autorizada. Não reiniciar a análise automaticamente.

## Retomada autorizada — 1 núcleo e tentativa controlada

**Estado:** BLOCKED por provável timeout interno de análise Ghidra/REA.  
**Escopo:** uma única nova tentativa estática; nenhum binário executado.

### Recursos e configuração

Antes da execução foram observados 12 processadores lógicos, aproximadamente 6.9 GiB de memória livre e 77.5 GiB livres em `D:`. O timeout anterior estava registrado no próprio LAB-005A. Uma sessão residual do `rea-pw-lab` foi identificada por volume/montagens e parada antes da nova tentativa.

Foi alterado exclusivamente `--cpus` de `0.25` para `1`. Permaneceram inalterados: rede `none`, rootfs somente leitura, `tmpfs /tmp`, capacidades removidas, `no-new-privileges`, 2.5 GiB de memória, 512 PIDs, montagem somente leitura do alvo e volume privado `rea-pw-lab-data`.

### Resultado da tentativa

O cliente MCP aplicou watchdog total de 20 minutos; a sessão terminou em 912.472 s, sem atingir o watchdog.

| Operação | Tempo | Resultado |
|---|---:|---|
| `open_binary` | 5.589 s | resposta recebida; início de importação estática |
| `binary_overview` | 902.304 s | resposta marcada como erro pelo provedor |
| `inspect_native_load_image`, layout PE, imports, hardening, segmentos | até 0.092 s cada | não retornaram dados utilizáveis após o erro anterior |

Amostras durante a análise: cerca de 24.3%–24.9% de CPU, 666.7–884.2 MiB de 2.441 GiB de memória e 31–39 PIDs. Não houve pressão de memória, atingimento do limite de PID nem acesso à rede observado.

### Checkpoint e evidência

O volume privado preserva:

| Artefato | Tamanho | SHA-256 | Estado |
|---|---:|---|---|
| `/data/checkpoints/lab005a-elementclient-126.snapshot` | 2.059 bytes | `932b3db97ee0d4aa8a90e5ac798df182daef424df141524cd9f69a4d952e4ed9` | checkpoint disponível, sem análise material concluída |
| `/data/evidence/lab005a-elementclient-126.json` | 125 bytes | `092a7576a2f777e68bb819527b23761d1f9e4d8969f10dfa2843c66a4b38fcbc` | bundle válido porém vazio (`records=[]`) |

### Causa provável e próximos limites

**Causa provável:** timeout interno do provedor de análise Ghidra/REA durante `binary_overview`. A duração de aproximadamente 902 s é compatível com um prazo interno próximo de 15 minutos; a importação inicial rápida e os recursos abaixo dos limites tornam insuficiência de CPU/RAM uma explicação improvável.

Esse diagnóstico é `INFERRED`, pois a resposta detalhada de erro não foi retida no bundle vazio. Não foram obtidos dados suficientes para afirmar arquitetura revalidada, seções, imports, bibliotecas, tecnologias ou subsistemas. Não há nova tentativa automática. Uma continuação exigirá autorização explícita para ajustar o prazo do provedor ou reduzir o perfil de análise, sem ampliar acesso ao binário ou à rede.

## Retomada segmentada — inspeção PE sem análise global

**Estado:** `VALIDATED` para a coleta estática segmentada; a análise global do Ghidra permanece `BLOCKED`.

### Método e limites preservados

Foram consultados o checkpoint e os registros da tentativa anterior. A importação por `open_binary` havia respondido em 5,589 s, enquanto `binary_overview` consumiu 902,304 s e retornou erro. A interface do REA disponível expõe `open_binary` sem parâmetro para desativar análise automática; não foi feita nova importação para testar esse ponto. Em vez disso, foram usadas cinco consultas diretas sobre o arquivo montado somente para leitura, sem `open_binary`, `binary_overview` ou execução do cliente:

| Consulta estática | Tempo | Resultado |
|---|---:|---|
| `inspect_with_objdump(file_headers)` | 1,522 s | concluída |
| `inspect_with_objdump(section_headers)` | 0,140 s | concluída |
| `inspect_pe_imports` | 0,104 s | concluída |
| `inspect_native_exports` | 0,065 s | concluída |
| `inspect_binary_hardening` | 0,062 s | concluída |

Todos os comandos foram processados no `rea-pw-lab`, com rede desativada, alvo somente-leitura, rootfs somente-leitura, sem capacidades elevadas, 1 CPU, 2,5 GiB de RAM e limite de 512 PIDs. Não houve execução do binário, alteração do ZIP original ou alteração do repositório oficial.

### Fatos observados

| Item | Evidência estática |
|---|---|
| Formato / arquitetura | PE32 `pei-i386`; x86 de 32 bits; machine `332`; little-endian |
| Ponto de entrada | `0x00800870` |
| Image base | `0x00400000` |
| Hash do alvo | `5FC88D47E01DA3CAEA7D6CE4911B71B0F7085060A2D13889A380FC5BA7F0ED14` |
| Import hash | MD5/pefile `701ff9bacdbc711076eaba905cdd42b7` |
| Exportações do executável | nenhuma (0); diretório de exportação ausente |
| Anomalias de cabeçalho / issues do parser | nenhuma relatada |

Seções observadas:

| Seção | Tamanho | RVA/VMA | Atributos principais |
|---|---:|---:|---|
| `.text` | `0x43b785` | `0x00401000` | código, somente leitura |
| `.rdata` | `0x06bb7c` | `0x0083d000` | dados, somente leitura |
| `.data` | `0x04e000` | `0x008a9000` | dados |
| `.tls` | `0x001044` | `0x00933000` | dados TLS |
| `.data1` | `0x0008e0` | `0x00935000` | dados |
| `.rsrc` | `0x001108` | `0x00936000` | recursos, somente leitura |

Dependências de importação observadas (nomes e contagens de símbolos importados): `zlibwapi.dll` (3), `ElementSkill.dll` (23), `KERNEL32.dll` (92), `ADVAPI32.dll` (7), `USER32.dll` (59), `GDI32.dll` (16), `SHELL32.dll` (1), `WS2_32.dll` (20), `IMM32.dll` (11), `d3d8.dll` (1), `DDRAW.dll` (1), `DSOUND.dll` (1), `ole32.dll` (2), `SpeedTreeRT.dll` (40), `FTDriver.dll` (1), `SHLWAPI.dll` (3), `WININET.dll` (8), `MSVCRT.dll` (167), `WINMM.dll` (1) e `ImmWrapper.dll` (8).

Os nomes de DLL comprovam vínculos de importação, não uso efetivo em execução nem um subsistema completo. Eles sustentam, como hipótese de baixo nível para futura análise, dependências relacionadas a rede (`WS2_32`, `WININET`), gráficos legados (`d3d8`, `DDRAW`), áudio (`DSOUND`), IME (`IMM32`/`ImmWrapper`) e vegetação (`SpeedTreeRT`). Nenhuma dessas hipóteses foi aprofundada.

Propriedades de endurecimento observadas no cabeçalho: `dynamic_base`/ASLR, `nx_compat`, `force_integrity`, `no_seh` e `guard_cf` estão desativadas; `high_entropy_va` não se aplica a PE32; não há assinatura Authenticode, registro de depuração nem diretório de configuração de carga. Isto descreve apenas o cabeçalho analisado, sem inferir vulnerabilidade ou comportamento em execução.

### Diagnóstico atualizado

**INFERRED (fortalecido):** o timeout está concentrado no caminho de análise global acionado por `binary_overview`, não na leitura PE nem na disponibilidade de CPU/RAM. As cinco operações independentes retornaram entre 0,062 s e 1,522 s sob os mesmos limites e isolamento. O mecanismo de importação sem análise automática não ficou demonstrado: o schema de `open_binary` não apresentou essa opção, e não houve nova tentativa deliberada.

### Evidências e retomada

| Artefato privado | Tamanho | SHA-256 | Estado |
|---|---:|---|---|
| `/data/evidence/lab005a-segmented-static.json` | 81.449 bytes | `435df50059c9eb9386abf935884071ae83dc1f56ffd18f321e55ad9fa658bf0e` | evidência da coleta segmentada disponível |
| `/data/checkpoints/lab005a-elementclient-126.snapshot` | 2.059 bytes | `932b3db97ee0d4aa8a90e5ac798df182daef424df141524cd9f69a4d952e4ed9` | checkpoint anterior preservado |

Não há contêiner `rea-pw-lab` ativo após a coleta. O `rea-lab` preexistente não foi modificado.

### Alternativa pendente — Ghidra headless segmentado

Caso seja autorizada uma etapa futura, a alternativa é criar um projeto privado do Ghidra em volume do laboratório e usar `analyzeHeadless` para importar o PE com um perfil explícito de analisadores reduzido/desativado. Em seguida, a análise deve ser invocada somente em regiões ou funções identificadas por endereço, com prazo curto por operação e exportação de evidência ao volume privado. A implementação, o perfil de analisadores, a seleção de regiões/funções e qualquer nova importação ficam `PENDING`; não foram executados nesta etapa.
