# LAB-004D — Painel local e investigação automatizada

**Estado:** VALIDATED (painel e controles) / BLOCKED (pipeline Codex → REA)  
**Data:** 2026-12-06  
**Escopo preservado:** localhost, executável de teste, um único executor Codex; sem Claude, Gemini, Ollama, OpenClaw, REA modificado, materiais do Perfect World, projeto oficial, commit ou push.

## Entrega

Foi criado um painel local leve, somente com biblioteca padrão do Python e SQLite. Ele reutiliza o coordenador LAB-004B e os adaptadores LAB-004C.

- `dashboard.py` — servidor HTTP ligado exclusivamente a `127.0.0.1`.
- `pipeline.py` — uma única execução limitada de coordenador → Codex → tentativa de MCP REA → evidência/checkpoint.
- `state.sqlite3` — estado local persistente; não publicar.
- `evidence/task-2-codex-rea.json` — evidência sanitizada da tentativa bloqueada; não inclui o fluxo bruto do Codex.

## Painel e controles

O painel exibe executores, disponibilidade, IA ativa, modelo quando exposto, atividade/eventos, fila, recursos, checkpoints e estados. Quando um executor não informa modelo/limite, o painel apresenta `UNVERIFIED`; não há percentuais fabricados.

Os botões chamam diretamente o coordenador SQLite:

- **Pausar:** grava `PAUSED`.
- **Continuar:** seleciona executor somente sob a política existente e grava `RUNNING`.
- **Parar:** grava `STOPPED`, remove o executor ativo e bloqueia reinício automático.

Validação pela API localhost, sobre tarefa simulada sem provedor: `PAUSED → RUNNING → STOPPED`, com estado final persistido como `STOPPED`. O painel permaneceu ligado em `http://127.0.0.1:8764` ao término desta atividade.

## Processo local inofensivo

O mecanismo de processo reutilizado do LAB-004C continua validado: pausa, retomada e parada sob Windows Job Object, com limites reais para o processo filho. Não foi necessária nova chamada de IA para esta verificação.

## Pipeline Codex → MCP REA → Ghidra

Foi realizada **uma única** tarefa Codex, limitada a 120 segundos, 25% de CPU e 512 MB de RAM. O prompt restringiu a investigação ao executável de teste `D:\REA-Lab\fixtures\mathfix.exe`, endereço `0x401000`, sem alterações e com encerramento obrigatório.

Resultado factual:

- Codex terminou (`returncode=0`) e o coordenador criou checkpoint de saída SHA-256 `349b11e5fda250c27e02db93d7c31320e66a67cd6b499a11921d8cec48619ed9`.
- A etapa MCP REA **não foi concluída**: o retorno estruturado do Codex informa `rea_mcp_used=false` e `closed=false` porque a aprovação interativa necessária não estava disponível naquela sessão.
- A tarefa foi reclassificada de `COMPLETED` para `BLOCKED`; a evidência foi sanitizada e o fluxo não foi repetido.
- Não houve abertura de binário, decompilação, modificação nem acesso a materiais além do caminho explicitamente permitido, pois o MCP não recebeu autorização operacional.

Esse bloqueio pertence ao ambiente de execução/integração interativa do Codex, não ao isolamento do contêiner REA. A recuperação segura é repetir **somente após** disponibilizar uma sessão Codex com aprovação de ferramentas MCP não interativa ou aprovação assistida; não é necessária reinstalação e não se deve relaxar o isolamento do REA.

## Como iniciar, acessar e encerrar

```powershell
cd 'D:\Claude\Perfect World\Para o REA_registros\LAB-004D'
python dashboard.py --port 8764
```

Acesse `http://127.0.0.1:8764` no navegador da mesma máquina. O serviço aceita conexões apenas de `127.0.0.1`.

Para encerrar uma execução iniciada no terminal, use `Ctrl+C`. Para uma execução em segundo plano, localize o PID que seu launcher exibiu e encerre somente aquele processo, por exemplo: `Stop-Process -Id <PID>`.

## Limitações e pendências

1. Pipeline REA/Ghidra: `BLOCKED` por aprovação MCP indisponível no Codex não interativo; não repetir sem nova autorização.
2. O painel não estima franquias, tokens restantes ou progresso de executor quando não expostos pelo próprio fornecedor.
3. Limites de Job Object cobrem o processo filho iniciado pelo adaptador. Daemons externos exigem isolamento próprio para receber limites integrais.
4. O painel não inicia tarefas de IA por botão; seus controles são somente de estado. A execução continua explícita e auditável pelo coordenador.
5. OpenClaw e Gemini continuam fora de escopo; Claude e Ollama não foram usados nesta etapa.

## Retomada de validação — autorização específica do `rea-lab`

**Data:** 2026-12-06  
**Estado:** BLOCKED, sem repetição

### Diagnóstico em duas etapas

1. A primeira tentativa foi bloqueada por aprovação interativa indisponível no `codex exec` não interativo.
2. Com autorização explícita do usuário, a segunda tentativa aplicou o mecanismo oficial `codex exec --trust` **somente a este projeto** (`LAB-004D`). Esse mecanismo salva confiança de projeto para MCPs fora do sandbox; não desativa sandbox, não concede permissão global e não muda a configuração do contêiner REA.

Após a aplicação, `codex mcp list` confirmou `rea-lab` como `enabled`, com o mesmo comando Docker restrito: `--network none`, `--read-only`, `--tmpfs /tmp`, `--cap-drop ALL`, `no-new-privileges`, memória de 2500 MB, 512 PIDs, volume de checkpoint e montagem somente-leitura do `mathfix.exe`. A tarefa previamente `STOPPED` permaneceu `STOPPED`.

### Resultado da única investigação autorizada

Foi feita uma única tarefa adicional Codex, ainda limitada a 25% CPU/512 MB e apenas ao executável de teste/endereço `0x401000`.

- O Codex retornou `rea_mcp_used=false`, `closed=false` e `REA MCP tools are not available in this session`.
- Nenhum binário foi aberto, decompilado ou alterado; a tarefa foi marcada `BLOCKED`.
- Evidência sanitizada: `evidence/task-3-codex-rea.json`; SHA-256 de saída do executor: `dce3431ea630e5aabacb5bc6e50ffa7287dcc963ab43d0168d243e3775f6349b`.
- Não houve nova tentativa.

**Causa remanescente:** a confiança por projeto resolveu a barreira de aprovação, mas não torna um servidor MCP registrado globalmente disponível na superfície de ferramentas dessa execução não interativa. Não existe arquivo `.codex/config.toml` no projeto LAB-004D; portanto o próximo mecanismo oficialmente suportado a avaliar, sob nova autorização, é declarar somente o `rea-lab` em configuração MCP **por projeto** e validar sua descoberta sem executar uma investigação. Nenhuma mudança desse tipo foi feita aqui.

## Google Antigravity — verificação documental

Google Antigravity suporta oficialmente servidores MCP locais e remotos e expõe CLI/SDK; seus MCPs podem ser definidos em configuração de projeto ou global. Não há um adaptador nativo documentado entre Antigravity e este coordenador Python/SQLite. A integração compatível futura é um adaptador MCP por projeto que leia/escreva somente o manifesto/checkpoint autorizado, sem compartilhar credenciais, estado global ou materiais do projeto. Nenhuma configuração, tarefa ou integração Antigravity foi criada nesta atividade.

## Retomada de validação — MCP por projeto

**Data:** 2026-12-06  
**Estado:** BLOCKED, validação única concluída

Com autorização explícita, foi criada exclusivamente `LAB-004D/.codex/config.toml`. Ela declara `mcp_servers.rea-lab` com o mesmo comando e todas as mesmas restrições do servidor pré-existente: Docker sem rede, somente leitura, `tmpfs` temporário, capacidades removidas, `no-new-privileges`, 2500 MB, 512 PIDs, volume de checkpoints e somente o `mathfix.exe` como montagem de arquivo. A configuração global não foi alterada.

Foi feita uma única execução não interativa do Codex para inspecionar **somente as definições de ferramentas visíveis**, sem invocar MCP, executar comandos do modelo, abrir arquivos ou binários, ou alterar estado de investigação. Resultado estruturado:

```json
{"rea_lab_available": false, "rea_lab_tool_names": [], "reason": "No visible tool definition name starts with mcp__rea_lab__."}
```

A tarefa `#4` foi marcada `BLOCKED`; evidência sanitizada: `evidence/task-4-mcp-visibility.json`; SHA-256 de saída: `c768e571c866e45bad77e23fc59a3584a40b96540212d314dd54367e04f20ee3`. A tarefa `#1` permaneceu `STOPPED`.

**Conclusão:** tanto o registro global quanto a declaração por projeto são reconhecíveis pelo CLI, mas esta superfície `codex exec` não disponibilizou os tool definitions ao agente. Isso exclui registro meramente declarado como critério de êxito. O bloqueio permanece na disponibilidade efetiva de MCP no runtime não interativo; nenhuma investigação REA adicional deve ser iniciada até que a superfície/versão do Codex exponha o servidor de fato.
