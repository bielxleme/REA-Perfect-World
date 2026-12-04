# SIM-PROG-001 — Simulador de progressão

**Estado:** RECONSTRUCTION_REQUIRED  
**Fonte:** SRC-005, componente interativo renderizado em sessão autenticada.  
**Código original:** não recuperado.

## Especificação observável recuperada

O componente permitia ajustar:

| Controle | Valor visível | Papel |
|---|---:|---|
| Nível | 100 | variável `L` |
| Coeficiente | 100 | parâmetro `a` |
| Expoente | 1,65 | parâmetro `b` |

O resultado visível era aproximadamente **199.526 XP**, compatível com:

\[
XP(L) = aL^b
\]

para `L = 100`, `a = 100` e `b = 1,65`.

## Recuperável e não recuperável

- A fórmula, os controles, os valores exemplificativos e o resultado podem ser reconstruídos fielmente como interface nova.
- Layout, limites dos controles, incrementos, formato numérico, acessibilidade, código-fonte, eventos, persistência e licença do componente não foram recuperados.
- Uma reconstrução deve ser registrada como implementação nova, nunca como exportação do simulador original.

Veja também [FML-001](../mathematics/FORMULA_CATALOG.md) e [GRAPH-PROG-001](../charts/GRAPH-PROG-001.md).

## Relação com o Lote 1

O Lote 1 tornou visíveis outros cinco componentes/estados interativos: progresso inicial, estimativa de prazo, evolução de espécies, expansão de classes e especialização de atributos. Eles não são automaticamente variantes deste simulador. Seus limites e código continuam ausentes; o inventário está em [LOT-01](../history/recovery_batches/LOT-01.md). A única reconstrução nova é o [laboratório de expansão de classes](SIM-CLASS-EXPANSION-001.md), explicitamente parcial e independente.
