# Catálogo sanitizado de validação de protótipos

**Lote:** LOTE-005 (07/12/2026)  
**Estado:** `VALIDATED_EVIDENCE / NO_PRODUCT_IMPLEMENTATION`  
**Fontes:** `SRC-010` (relatórios locais sanitizados `PROTO-01`, `PROTO-01C`, `PROTO-02` e `PROTO-03`); [DEC-025](../../decisions/DEC-025.md); [FML-001](../../mathematics/FORMULA_CATALOG.md).  
**Limite:** este catálogo consolida resultados e hashes declarados nos relatórios privados. Não distribui código-fonte, executáveis, bancos SQLite, capturas, logs brutos, credenciais, materiais proprietários ou ativos de terceiros.

## Status consolidado

| Protótipo | Escopo validado | Estado da evidência | Limite para o produto |
|---|---|---|---|
| `PROTO-01` | Núcleo headless, simulação determinística, precisão, combate/filtros/equipamento e desempenho | `COMPLETED / VALIDATED_PROTOTYPE` | Implementação isolada em Node.js; não inicia a versão `0.0.1` nem aprova coeficientes experimentais. |
| `PROTO-01C` | Complemento C#/.NET 10, paridade Node↔C#, interoperabilidade SQLite e fechamento das pendências numéricas | `COMPLETED / VALIDATED_PROTOTYPE` | Evidência técnica favorável à recomendação C#; não substitui uma decisão arquitetural formal nem autoriza copiar o protótipo. |
| `PROTO-02` | Persistência local, SQLite WAL, ledger, migrações, rollback e concorrência | `COMPLETED / VALIDATED_PROTOTYPE` | Resultados pertencem ao ambiente isolado; schema e metas requerem revalidação ao integrar um produto. |
| `PROTO-03` | Cliente Godot, temas, qualidade, formatos GLB/KTX2 e invariância do contrato visual | `COMPLETED / VALIDATED_PROTOTYPE` | Testes em hardware específico; não constituem garantia de desempenho em todos os dispositivos. |

## Resultados por protótipo

### PROTO-01 — núcleo e Simulation Lab

- `TEC-01`–`TEC-04`: `PASS` no runtime Node.js v26.12.1, com oráculo independente Python `Decimal(50)`;
- progressão e XP foram testados até `L=10^12`; `BigInt` e ponto fixo `10^6` foram exatos nos nove níveis de comparação;
- três execuções de `10` bots por `10.000` ticks com seed `20261207` preservaram o mesmo digest `71b67ef5cf760a19d3aa0e0ec8073a2048a9f586027fd6fe3c20e9aae59c7d3f`;
- o resultado é evidência de protótipo, não validação dos parâmetros de `FML-001`–`FML-030`, que continuam `EXPERIMENTAL`.

### PROTO-01C — complemento C#/.NET

- `5/5` testes C# e `9/9` verificações contra o oráculo declarados como `PASS`;
- paridade declarada entre Node.js e C# para PRNG, `BigInteger` e `Float64` no conjunto de ensaio;
- a convenção inteira comum foi `ROUND_HALF_UP`; para `L=10^12`, ambos produziram `6309573444801932494344` para a instância experimental de `FML-001`;
- a interoperabilidade de SQLite WAL C#→Node foi declarada íntegra; uma dependência transitiva com alerta `NU1903` foi corrigida no complemento e permanece uma exigência de revisão de dependências antes de produção.

### PROTO-02 — Save Manager e Economy Ledger

- `TEC-05`–`TEC-08`: `PASS` declarado para WAL, modalidades, inteiros exatos, ledger de partidas dobradas, idempotência, migração/rollback, recuperação de falha e concorrência;
- ensaio de `1.000` commits: p95 declarada de `0,7849 ms` em WAL `NORMAL` e `2,0206 ms` em WAL `FULL`;
- o teste não aprova taxas, regras econômicas ou schema definitivo; serve como evidência para a arquitetura recomendada.

### PROTO-03 — cliente e Visual Theme Engine

- `TEC-09`–`TEC-12`: `PASS` declarado para três temas, perfis de qualidade, GLB/KTX2, renderizadores Forward+/Compatibility e invariância lógica;
- a validação de KTX2 em arquivo solto identificou fallback automático para PNG; isso é um achado operacional, não uma decisão de formato final;
- medições de GPU são específicas ao hardware e à cena sintética do protótipo. Não foram incorporados ativos, capturas ou instaladores ao repositório.

## Encerramento de PROTO-01C

O complemento resolve a pendência de validação específica do candidato C#/.NET que permanecia após `PROTO-01`, mas não converte tecnologias candidatas em obrigações de produto. A recomendação técnica resultante está documentada em [DEC-025-TECHNICAL-RECOMMENDATION.md](../../decisions/DEC-025-TECHNICAL-RECOMMENDATION.md).

## Integridade e continuidade

Os relatórios privados preservam manifestos de hashes de seus próprios arquivos/evidências. O catálogo público registra somente os identificadores de resultado e limitações necessários à decisão. O trabalho seguinte continua sendo planejamento/documentação: **a implementação de `0.0.1` não foi iniciada por este lote**.
