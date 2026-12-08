# Requisitos Aprovados (LOTE-006) — REA Bot Learning

- **Estado:** `APPROVED` (requisito conceitual aprovado; **não implementado** neste lote e mantido fora do `PW Reference`).
- **Fonte:** `SRC-011` (`LOTE-006`, consolidado em `08/12/2026`).
- **Decisões relacionadas:** [DEC-020](DEC-020.md), [DEC-025](DEC-025.md), [DEC-028](DEC-028.md), [DEC-029](DEC-029.md), [Especializações e Contratos](REQ-LOTE006-SPECIALIZATIONS-AND-CONTRACTS.md).

## 1. Escopo de Armazenamento e Aprendizado Local

O sistema de bots do REA deverá suportar armazenamento local estruturado e aprendizado contínuo contemplando:

- Experiências e histórico de sessões.
- Interações com jogadores, NPCs e outros bots.
- Comportamentos e padrões emergentes.
- Estratégias de combate, coleta, comércio e cooperação.
- Ações ofensivas e defensivas.
- Falhas, derrotas e comportamentos previsíveis (detecção e correção).
- Conhecimento adquirido sobre mundo, criaturas e economia.
- Feedback de desempenho e avaliações.
- Melhorias propostas e hipóteses de ajuste.
- Testes automatizados em simulação.
- Modelos, parâmetros e checkpoints versionados.

## 2. Modos de Aprendizado e Governança Técnica

- **Operação offline-first sem dependência obrigatória de IA externa:** durante o funcionamento normal do jogo, os bots operam localmente sem exigir conexão ou API paga.
- **Análise opcional por IAs externas autorizadas:** preservada a possibilidade de exportar/analisar registros sanitizados por IAs externas exclusivamente mediante comandos explícitos e autorizados pelo usuário.
- **Modalidades:** aprendizado individual, coletivo e supervisionado.
- **Controles obrigatórios:** limites rígidos de CPU/RAM/disco, privacidade (zero dados pessoais), versionamento de modelos, validação prévia em ambiente isolado e rollback seguro em caso de regressão.
