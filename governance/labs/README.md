# Registros de laboratório — LOTE-003

**Estado:** PARTIAL / rastreável  
**Fonte de importação:** SRC-008 — registros locais de laboratório, revisados em 06/12/2026.  
**Escopo:** coordenação experimental de IAs e investigação REA em executável de teste. Não contém conteúdo, ativos ou binários do Perfect World.

## Conteúdo importado

| Registro | Estado consolidado | Material preservado | Limites/pedências |
|---|---|---|---|
| LAB-001 | PARTIAL | inventário disponível | `LAB-001-relatorio.md` não foi localizado; o inventário não o substitui. |
| LAB-002 | PARTIAL | relatório e plano | continuidade de laboratório anterior; sem repetição neste lote. |
| LAB-003 | VALIDATED | relatório e checkpoint de assinatura `lab_gcd` | ambiente REA preservado; evidência original do volume não é distribuída. |
| LAB-004A | VALIDATED | avaliação OpenClaw | candidato opcional; não instalado. |
| LAB-004B | VALIDATED (simulado) | coordenador Python/SQLite e autoteste | limites de recursos eram só registros nesta fase. |
| LAB-004C | VALIDATED com pendências | adaptadores independentes e controles Windows Job Object | Claude pendente de retorno operacional; Gemini ausente; Ollama teve timeout; limites de franquia permanecem `UNVERIFIED`. |
| LAB-004D | VALIDATED / BLOCKED | painel localhost, pipeline e evidências sanitizadas | automação REA pelo MCP não interativo permanece bloqueada; nenhum binário do jogo foi acessado. |

## Política de distribuição

- Os relatórios são cópias rastreáveis dos registros locais; hashes estão em [LAB_MANIFEST.json](LAB_MANIFEST.json).
- `prototype/` contém somente código-fonte de protótipos, não bancos SQLite, logs brutos, sessões, credenciais ou executáveis.
- `evidence/` contém somente os JSONs sanitizados de tentativas bloqueadas do LAB-004D.
- `rea-lab.project-config.toml.example` é uma referência documental não ativa: foi renomeada para não configurar MCP automaticamente quando este repositório for aberto.

## Estado operacional consolidado

1. O coordenador local mantém fila, estados, checkpoints, evidências, prioridade `Claude → Codex → Gemini → local`, pausa/STOP persistentes e retomada automática somente para `WAITING_LIMIT` com checkpoint seguro.
2. OpenClaw é `OPTIONAL_CANDIDATE`; Google Antigravity é `CANDIDATE_INTEGRATION`. Nenhum foi instalado/configurado para o projeto.
3. A investigação REA é temporariamente supervisionada. As tentativas não interativas do Codex não receberam ferramentas `mcp__rea_lab__`, inclusive após confiança de projeto e declaração MCP por projeto; o estado correto é `BLOCKED`.
4. A tarefa de painel marcada `STOPPED` continua sem retomada automática.

Consulte [DEC-028](../../decisions/DEC-028.md), [DEC-029](../../decisions/DEC-029.md) e [o relatório LAB-004D](LAB-004D/LAB-004D-relatorio.md) para proveniência e limitações.
