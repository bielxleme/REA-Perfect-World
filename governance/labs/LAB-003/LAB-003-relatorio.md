# LAB-003 — Continuidade Codex ↔ Claude Code

**Data:** 05/12/2026  
**Estado:** `PARTIAL / CHECKPOINT_PERSISTED`  
**Escopo:** somente o executável próprio `mathfix.exe`; nenhum material do Perfect World foi acessado.

## Continuidade recuperada

- O relatório LAB-002, as evidências, o bundle e o checkpoint do Ghidra permanecem disponíveis.
- Alvo preservado: `D:\REA-Lab\fixtures\mathfix.exe`.
- SHA-256 do alvo: `0cd21a6f08c4febeb520965ba3c5b4209fd2847f808fb9349cf5abb97807f5dc`.
- Checkpoint REA/Ghidra preservado: chave `63845ca4ffe0afb04bfbfacb36d0e6a31533631bee3582926d6912084122644c`; programa salvo com SHA-256 `2619e0c7f778e67c42593d6498c0d60ad88512b973831be46eede2b6be770876`.
- Evidência principal: `D:\REA-Lab\out\evidence\fn_0x401045.json`.

## Integração MCP do Codex

Foi registrada uma única entrada de MCP do Codex, `rea-lab`, em transporte stdio. O comando fixa:

- imagem `rea-lab:7.0.0-ghidra12.2`;
- rede desativada;
- sistema de arquivos somente leitura e `/tmp` temporário;
- capacidades removidas e `no-new-privileges`;
- limite de 2,5 GB e 512 PIDs;
- volume `rea-lab-data` e somente o bind de leitura de `D:\REA-Lab\fixtures\mathfix.exe` em `/target/mathfix.exe`.

A entrada é global no registro do Codex, mas o processo lançado é restrito ao laboratório e não contém montagem de materiais do Perfect World. Configurações, MCP e backup de credenciais do Claude Code não foram lidos nem modificados.

## Investigação da divergência `gcd`

O mapa do executável associa `_gcd` ao endereço `0x401045`. O código-fonte do gabarito declara `int gcd(int a, int b)`. A evidência preservada confirma:

- parâmetros `int` em `Stack[0x4]` e `Stack[0x8]`;
- algoritmo de Euclides reconhecido corretamente (`IDIV`, resto em `EDX`, iteração enquanto o segundo parâmetro não é zero);
- `MOV EAX, ECX` em `0x401054` antes do `RET` em `0x40105c`.

Apesar disso, o Ghidra/REA recuperou `void __cdecl FUN_00401045(int, int)` e pseudocódigo com `return;`. A causa observada é inferência incompleta do tipo de retorno: o fluxo de valor de `EAX` não foi promovido à assinatura recuperada. Não há divergência no corpo do algoritmo e não há evidência de corrupção do checkpoint.

## Limite desta retomada

O Docker Desktop e o Docker CLI não estavam disponíveis nesta sessão. Por isso, o contêiner não foi iniciado e o MCP `rea-lab` não pôde ser testado em execução. Nenhuma ferramenta foi instalada ou reinstalada.

## Retomada pelo Claude Code

1. Iniciar Docker Desktop e confirmar `docker version`.
2. Em `D:\REA-Lab\work`, usar a configuração local já existente do Claude somente se necessário; não restaurar nem abrir o backup de credenciais.
3. Iniciar o servidor `rea-lab` pelo Codex ou o MCP local já existente do Claude, sempre contra `mathfix.exe` somente leitura.
4. Abrir `0x401045` restaurando o checkpoint; confirmar a assinatura e aplicar manualmente retorno `int` somente como anotação de teste, se suportado.
5. Reexecutar a análise e exportar nova evidência. Fechar normalmente sem `snapshot_path` após edição, conforme LAB-002.
6. Registrar se o pseudocódigo passa a retornar o acumulador final; não analisar materiais do Perfect World sem autorização separada.

## Restrições preservadas

- Sem commit ou push.
- Sem acesso, execução, inventário ou análise de materiais do Perfect World.
- Sem instalação ou reinstalação de REA, Ghidra, Docker ou dependências.
- Sem acesso ao backup de credenciais do Claude Code.

## Atualização de validações pendentes — 05/12/2026

**Estado final:** `VALIDATED / CHECKPOINT_PERSISTED`.

O Docker Desktop e a CLI ficaram disponíveis nesta retomada (`client=29.10.1`, `server=29.10.1`). O servidor MCP `rea-lab` foi negociado por stdio no mesmo comando isolado configurado no Codex; expôs 274 ferramentas e executou `open_binary`, `procedure_info`, `annotate_native_function`, `export_evidence_bundle` e `close_binary` contra o executável de teste.

### Correção e confirmação

1. A assinatura observada antes da correção era `undefined __cdecl FUN_00401045(int param_1, int param_2)`.
2. A anotação aplicada foi `int lab_gcd(int a, int b)`; a leitura imediata retornou `int __cdecl lab_gcd(int a, int b)`.
3. A sessão foi fechada normalmente, sem `snapshot_path`.
4. Uma nova reabertura do contêiner recuperou `int __cdecl lab_gcd(int a, int b)`, confirmando a persistência no checkpoint.

### Correção da configuração MCP

A primeira entrada `rea-lab` não incluía `REA_GHIDRA_CHECKPOINT_DIR=/data/checkpoints`; por isso a primeira reabertura não restaurou metadados. A entrada foi substituída pela mesma configuração isolada, acrescentando somente essa variável. Rede, modo somente leitura, capacidades removidas, limites, volume e bind somente leitura do executável permaneceram inalterados.

Evidência persistida: `/data/evidence/lab003-gcd-signature-persistent.json` no volume `rea-lab-data`; 37.539 bytes; SHA-256 `a6572e82bd6540054b0f6f650c49e3164750903d7e0e5a3792976c3ae28970a9`.

### Limitação de ambiente

A indisponibilidade do Docker observada na tentativa inicial não se repetiu: a CLI e o daemon responderam nesta validação. Não há bloqueio ativo atribuível ao ambiente do Codex. Caso volte a ocorrer, confirmar `docker version` e iniciar o Docker Desktop antes de abrir o MCP; não é necessário reinstalar REA, Ghidra ou a imagem.
