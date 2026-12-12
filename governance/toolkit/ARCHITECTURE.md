# Arquitetura preliminar do Toolkit

## Decisões contextuais aprovadas

As alternativas A–C foram preservadas: ferramentas independentes, aplicação monolítica e serviços independentes; Python, C#/.NET e Rust/C++; repositório único, por módulo e por projeto. A opção D aprovada combina núcleo compartilhado, módulos independentes e evolução gradual do repositório.

## Arquitetura alvo proposta

```text
Fontes privadas somente leitura
        │
        ▼
Toolkit Core ── contratos/schemas ── Batch Processor / Resource Validator
        │                                      │
        ├── módulos de conversão ──────────────┤
        └── CLI / API local / MCP / painel ────┘
                                               │
                                 manifestos, hashes, cache, checkpoints
```

O núcleo compartilhado fornece identificação, configuração, limites de recursos, logs, cancelamento, checkpoints, hashes, cache e validação comum. Módulos podem operar individualmente ou por pipelines. CLI, API local, MCP e painel são superfícies possíveis do mesmo núcleo, não serviços obrigatórios na primeira etapa.

## Tecnologias

| Tecnologia | Papel contextual aprovado | Estado técnico |
|---|---|---|
| Python | padrão inicial para núcleo, automação, extratores e conversores | `PROPOSED_FOR_TK-00` |
| C#/.NET 10 | integração futura quando necessária ao Game Core | `PROPOSED` |
| Rust/C++ | otimização somente após medição justificável | `PENDING_EVIDENCE` |
| TypeScript/Node.js | interfaces e integrações locais | `PROPOSED` |
| SQLite | filas, índices, cache e checkpoints | `PROPOSED` |
| JSON | configuração, manifestos e intercâmbio | `PROPOSED` |
| Docker | isolamento e reprodutibilidade | `CONDITIONAL_ON_VALIDATED_RUNTIME` |
| Ghidra/REA | investigação complementar | `SUPERVISED / NOT_TOOLKIT_RUNTIME` |

Nenhuma lista equivale a instalação, licença aprovada, benchmark ou implementação.

## Organização de arquivos

O código compartilhável poderá permanecer no repositório oficial, em `toolkit/core`, `toolkit/modules`, `toolkit/interfaces`, `toolkit/schemas`, `toolkit/tests` e `toolkit/fixtures`, quando uma etapa de implementação for autorizada. A árvore `D:\Claude\REA-Workspace` é ilustrativa e não é criada por este lote.

Fontes originais, dados privados, IRs privadas, recursos convertidos, caches, checkpoints ativos, logs e temporários ficam fora do repositório e devem ser apontados por configuração. Separar repositórios somente requer justificativa técnica posterior.

## Relações com decisões existentes

- `DEC-024`: núcleo modular, contratos, GUI/API/CLI e rastreabilidade.
- `DEC-025`: tecnologias permanecem substituíveis e sem promoção de fornecedor/versão.
- `DEC-026`: investigação de referência não equivale a conversão definitiva.
- `DEC-028`/`DEC-029`: IA e coordenador são auxiliares supervisionados, nunca dependência funcional do Toolkit.
