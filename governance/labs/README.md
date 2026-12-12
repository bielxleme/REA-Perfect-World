# Registros de laboratório — LOTE-003 e LOTE-004

**Estado:** PARTIAL / rastreável  
**Fontes de importação:**
- `SRC-008` (LOTE-003, revisado em 06/12/2026): coordenação experimental de IAs e investigação REA em executável de teste (`LAB-001`–`LAB-004D`).
- `SRC-009` (LOTE-004, consolidado em 07/12/2026): relatórios sanitizados de engenharia reversa estática do Perfect World 1.2.6 (`LAB-005A`–`LAB-005F`), catálogos técnicos de referência (`PW126-CATALOGO-FORMULAS.md`, `PW126-CATALOGO-GRAFICO.md`, `PW126-CATALOGO-UNIFICADO.md`) e consolidação arquitetural e de protótipos (`LAB-005G`).
- `SRC-010` (LOTE-005, consolidado em 07/12/2026): catálogo sanitizado de resultados dos protótipos isolados `PROTO-01`, `PROTO-01C`, `PROTO-02` e `PROTO-03`, sem código, bancos, executáveis ou ativos brutos.
- `SRC-011` (LOTE-006, consolidado em 08/12/2026): consolidação sanitizada dos laboratórios `LAB-006A`–`LAB-006C`, `LAB-006D01`–`LAB-006D13`, `LAB-006E` e `LAB-006E-S1`, estado dos bloqueadores `VAL-P0-01..03`, reconciliações `REC-01..17` e preparação conceitual do `LAB-007` (não iniciado).

**Política de segurança:** Este repositório contém **exclusivamente documentação, relatórios, catálogos técnicos e evidências sanitizadas**. Nenhum binário original, disco virtual (`.vmdk`/`.ova`), banco de dados real, ativo bruto proprietário, credencial ou dado pessoal é distribuído.

## LOTE-010 — Encerramento documental parcial do LAB-007

O [catálogo consolidado sanitizado](LAB-007/LAB-007-CONSOLIDATION-CATALOG.md), o [manifesto](LAB-007/LAB-007-MANIFEST.json), a [matriz de cobertura](LAB-007/LAB-007-COVERAGE-MATRIX.md) e o [inventário de prontidão do toolkit](LAB-007/LAB-007-TOOLKIT-READINESS.md) registram `L07-01`–`L07-10`, complementos, IRs, oráculos, fixtures, ferramentas, testes, checkpoints e evidências por referência ao índice privado de 257 artefatos. O LAB-007 é `PARTIAL / CONSOLIDATED`: pode ser encerrado documentalmente com limitações, mas não afirma PW Reference, fidelidade integral, toolkit definitivo ou `GATE-001`.

As dez dimensões de fidelidade não possuem comparação com PW Reference; temporal e animações permanecem dimensões independentes conforme LOTE-009. `SRV-13` continua `PARTIAL`, `PW-H03` continua `HYPOTHESIS`, S2/S3 são `PLANNED / NOT_EXECUTED` e backup/recuperação exige autorização separada. Nenhum material privado bruto foi incorporado.

## LOTE-003 — Coordenação de IAs e ambiente REA (LAB-001 a LAB-004D)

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

## LOTE-004 — Engenharia reversa estática e planejamento de implementação (LAB-005A a LAB-005G)

**Metodologia e limites comprovados:** Toda a investigação do Perfect World 1.2.6 conduzida em `LAB-005A`–`LAB-005F` ocorreu exclusivamente por **análise estática offline (somente leitura) + validação sintética** em ambiente isolado. **Nenhum binário original do cliente ou servidor foi executado em runtime.**

| Registro | Estado consolidado | Material preservado | Limites e observações |
|---|---|---|---|
| [LAB-005A](LAB-005A/LAB-005A-relatorio.md) | VALIDATED | Inventário e caracterização inicial do cliente PW 1.2.6 | Somente leitura e análise estática; sem execução de binários. |
| [LAB-005B](LAB-005B/LAB-005B-relatorio.md) | VALIDATED | Estrutura PE, bibliotecas, empacotamento `.pck` e formatos básicos | Análise estática offline; amostras fora do repositório. |
| [LAB-005C](LAB-005C/LAB-005C-relatorio.md) | VALIDATED | Subsistemas do cliente, estruturas de dados e `elements.data` | Análise estática offline. |
| [LAB-005D](LAB-005D/LAB-005D-relatorio.md) | VALIDATED | Fórmulas de cliente, combate, progressão, economia e [PW126-CATALOGO-FORMULAS.md](LAB-005D/PW126-CATALOGO-FORMULAS.md) | Fórmulas legadas registradas separadamente do catálogo próprio do REA (`mathematics/FORMULA_CATALOG.md`, preservado com 111 entradas). |
| [LAB-005E](LAB-005E/LAB-005E-relatorio.md) | VALIDATED | Pipeline gráfico, modelos, esqueletos, animações, terreno e [PW126-CATALOGO-GRAFICO.md](LAB-005E/PW126-CATALOGO-GRAFICO.md) | Proposta gráfica do REA (Godot 4, GLB/glTF, KTX2, Visual Theme Engine) classificada como `CANDIDATE / UNVALIDATED`. |
| [LAB-005F](LAB-005F/LAB-005F-relatorio.md) | VALIDATED (15/16 PROVEN; SRV-13 PARTIAL_PROVEN) | Arquitetura do servidor (`glinkd`, `gamedbd`, `uniquenamed`, `gfactiond`, `gdeliveryd`, `gs`) e [PW126-CATALOGO-UNIFICADO.md](LAB-005F/PW126-CATALOGO-UNIFICADO.md) | `25/25` SHA-256 revalidados; `SRV-13` mantido como `PARTIAL_PROVEN` (`libtask.so` não extraída); `PW-H03` mantida como hipótese pendente; nenhuma execução em runtime. |
| [LAB-005G](LAB-005G/LAB-005G-relatorio.md) | PLANNING_READY | Consolidação geral, matriz de reaproveitamento, arquitetura de 14 módulos, protótipos `PROTO-01`–`PROTO-03` (`TEC-01`–`TEC-12`) e plano `DEC-027` (`0.0.1`–`0.1.0`) | Separa explicitamente decisões `APPROVED` de tecnologias `CANDIDATE / UNVALIDATED`. Nenhuma implementação ou `PROTO-01` foi iniciada sem autorização explícita. |

Consulte também o [catálogo sanitizado de validação dos protótipos](PROTOTYPE_VALIDATION_CATALOG.md). Ele registra as evidências posteriores sem converter os protótipos em implementação de produto.

## LOTE-006 — Catalogação Sistemática, Validações Offline e Sessão S1 (LAB-006A a LAB-006E-S1)

Consulte o [Catálogo Consolidado Sanitizado do LAB-006](LAB-006/LAB-006-CONSOLIDATION-CATALOG.md) e o [Manifesto Sanitizado do LAB-006](LAB-006/LAB-006-MANIFEST.json), preservando integralmente os registros históricos `D01`–`D13` no laboratório privado e registrando o estado dos bloqueadores `VAL-P0-01` (`LIVE_VALIDATED_PARTIAL`), `VAL-P0-02` (`OFFLINE_RESOLVED`) e `VAL-P0-03` (`PARTIALLY_RESOLVED`), bem como a ressalva de governança da Sessão S1 (`44m36s` sem evidência de checkpoint intermediário aos 20 minutos). Nenhum lote do `LAB-007` ou versão `0.0.1` foi iniciado.
