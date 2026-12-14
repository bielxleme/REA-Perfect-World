# LOTE-011 — Planejamento e arquitetura do Toolkit de Conversão

**Estado:** `PUBLISHED / CONTEXTUAL_RECOVERY` para o LOTE-011; a fundação local TK-00 é consolidada separadamente no LOTE-012.
**Fonte:** `SRC-017`, instrução contextual consolidada do proprietário, SHA-256 `8F54E5B8601FA7866CF54651C07B7B8C4DEB9BF284FBD7FED849059426572E59`.
**Escopo:** arquitetura e planejamento documental. Nenhum módulo foi implementado ou promovido a funcional.

## Cobertura decisória

| Discussão | Opção | Estado | Registro |
|---|---|---|---|
| 01 Arquitetura geral | D — híbrida modular | `APPROVED / CONTEXTUAL` | [Arquitetura](ARCHITECTURE.md) |
| 02 Tecnologias e linguagens | D — tecnológica híbrida | `APPROVED / CONTEXTUAL` | [Arquitetura](ARCHITECTURE.md) |
| 03 Diretórios e repositórios | D — híbrida evolutiva | `APPROVED / CONTEXTUAL` | [Arquitetura](ARCHITECTURE.md) |
| 04 Contratos | D — híbridos versionados | `APPROVED / CONTEXTUAL` | [Contratos e IR](CONTRACTS-IR.md) |
| 05 IR universal | D — híbrida extensível | `APPROVED / CONTEXTUAL` | [Contratos e IR](CONTRACTS-IR.md) |
| 06 Cache e incremento | D — inteligente recuperável | `APPROVED / CONTEXTUAL` | [Execução e validação](EXECUTION-VALIDATION.md) |
| 07 Validação e procedência | D — híbrida progressiva rastreável | `APPROVED / CONTEXTUAL` | [Execução e validação](EXECUTION-VALIDATION.md) |
| 08 Interface humana | D — híbrida integrada | `APPROVED / CONTEXTUAL` | [Operações e executores](OPERATIONS-EXECUTORS.md) |
| 09 IAs e coordenador | D — híbrida adaptativa | `APPROVED / CONTEXTUAL` | [Operações e executores](OPERATIONS-EXECUTORS.md) |
| 10 Ordem e aceite | D — incremental por dependências | `APPROVED / CONTEXTUAL` | [Roadmap e aceite](ROADMAP-ACCEPTANCE.md) |

## Limites permanentes

- O texto de `SRC-017` é uma fonte contextual consolidada, não uma transcrição literal das mensagens históricas.
- O Toolkit permanece independente de IA generativa e de qualquer coordenador externo.
- Fontes originais, IRs privadas, caches, checkpoints, logs, recursos convertidos e assets permanecem fora do repositório oficial.
- A sequência aprovada continua `LAB-007 → Toolkit de conversão → PW Reference → GATE-001 → REA 0.0.1 → GATE-002 → REA 0.1.0 → GATE-003`.

Consulte também a [matriz de dependências](DEPENDENCY-MATRIX.md), o [catálogo dos 14 módulos](MODULE-CATALOG.md), o [plano TK-00](TK-00-PLAN.md), a [fundação implementada](../../toolkit/TK00-IMPLEMENTATION.md), o [Batch Processor](../../toolkit/TK01-IMPLEMENTATION.md), a [preparação de TK-02](TK-02-PREPARATION.md), a [implementação sintética TK-02](../../toolkit/TK02-IMPLEMENTATION.md), a [preparação TK-03](TK-03-PREPARATION.md) e os [checkpoints dos LOTES 011](../../history/LOT-011-CHECKPOINT.md) e [012](../../history/LOT-012-CHECKPOINT.md).
