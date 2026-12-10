# DEC-025 — Recomendação técnica pós-protótipos

**Estado:** `RECOMMENDED_TECHNICAL / VALIDATED_PROTOTYPE`  
**Decisão-mãe:** [DEC-025](DEC-025.md), `APPROVED` para arquitetura híbrida, modular e desacoplada.  
**Fonte:** `SRC-010` e [catálogo sanitizado de protótipos](../governance/labs/PROTOTYPE_VALIDATION_CATALOG.md).  
**Não é:** uma alteração silenciosa da DEC-025, aprovação de fornecedor, início de `0.0.1` ou aceitação de parâmetros experimentais.

## Recomendação

Para uma futura implementação autorizada, a evidência atual recomenda a seguinte combinação, mantida modular e substituível por contratos:

| Camada | Recomendação técnica | Base de evidência | Estado |
|---|---|---|---|
| Regras / simulação | C#/.NET com `BigInteger`, `Int64` verificado e ponto fixo quando for necessário determinismo bit a bit | `PROTO-01C` demonstrou paridade controlada com o protótipo Node e validação pelo oráculo | `RECOMMENDED_TECHNICAL` |
| Cliente visual | Godot 4, com camada visual separada do Game Core | `PROTO-03` validou contrato desacoplado e invariância em cena sintética | `RECOMMENDED_TECHNICAL` |
| Persistência local | SQLite WAL, migrações versionadas e ledger idempotente | `PROTO-02` validou cenários controlados de WAL, rollback e concorrência | `RECOMMENDED_TECHNICAL` |
| Automação / oráculos | Scripts locais determinísticos e Python para validação independente | `PROTO-01` e `PROTO-01C` usaram verificações cruzadas | `RECOMMENDED_TECHNICAL` |

## Restrições preservadas

- Godot, .NET, SQLite, formatos GLB/KTX2 e bibliotecas de IA permanecem componentes substituíveis; a DEC-025 aprova a arquitetura, não versões, licenças ou desempenho de produtos individuais.
- Toda fórmula própria continua `EXPERIMENTAL` até balanceamento e decisão apropriada.
- Metas de performance foram medidas em cenários sintéticos e hardware específico; exigem revalidação reprodutível por alvo.
- A dependência que apresentou alerta `NU1903` no complemento C# exige auditoria de cadeia de dependências antes de qualquer distribuição.
- A migração desta recomendação para código de produto requer autorização específica, contratos versionados, revisão de segurança/licenças e nova bateria de testes.

## Atualização LOTE-006 (08/12/2026 — `SRC-011`)

## Atualização LOTE-009 (`SRC-015`) — Fundação modular

O LOTE-009 preserva esta arquitetura como recomendação técnica para uma fundação modular local: Game Core autoritativo, cliente Godot, persistência SQLite e módulos verificáveis. A referência a C#/.NET 10 LTS, Godot 4, TypeScript/Node.js e SQLite não converte versões, contratos ou fornecedores em decisão implementada. Domínios numéricos devem prevenir overflow e admitir `BigInteger` quando necessário; o exemplo de capacidade numérica é demonstrativo.

Consolidação da arquitetura tecnológica aprovada (preservando modularidade, substituibilidade e restrições dos protótipos):

- **Game Core:** `C#/.NET` com `Int64` verificado e `BigInteger` quando necessário, e `FML-001` com arredondamento `ROUND_HALF_UP`.
- **Representação visual:** `Godot 4`, desacoplada do Game Core.
- **Persistência local:** `SQLite` (modo `WAL`, migrações versionadas e ledger idempotente).
- **REA Studio:** `TypeScript / Node.js`.
- **Automação e conversão:** `Python` e `Node.js`.
- **Formatos de ativos:** `GLB` e `KTX2`, preservando alternativas compatíveis (ex.: fallback PNG observado no `PROTO-03` `TEC-11`).
- **Separação estrutural obrigatória:** Game Core, apresentação visual, persistência e ferramentas permanecem desacoplados por contratos versionados.
- **Limitações preservadas (não validadas):** desempenho/compatibilidade mobile não comprovados, auditoria da dependência `NU1903` no complemento C# pendente, e início da versão `0.0.1` mantido suspenso.
