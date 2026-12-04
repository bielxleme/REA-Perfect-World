# SIM-CLASS-EXPANSION-001 — Laboratório de expansão de espécies e classes

**Estado:** RECONSTRUCTED_PARTIAL  
**Elemento original observado:** `SIM-CLASS-EXPANSION-001`, em SRC-005, resposta de DEC-004.  
**Código original:** UNAVAILABLE.  
**Reconstrução independente:** [class-expansion-lab.html](class-expansion-lab.html).

## Evidência observável original

O componente exibido na conversa autenticada mostrava, no estado inicial:

| Campo | Valor visível |
|---|---:|
| Quantidade de espécies | 3 |
| Quantidade de classes | 6 |
| Combinações possíveis | 18 |
| Crescimento sobre o lançamento | +0% |
| Ação disponível | Restaurar configuração inicial |

O texto também esclarecia que os limites do simulador eram ilustrativos e não representavam limites do jogo.

## O que a reconstrução faz

O laboratório novo calcula `combinações = espécies × classes` e compara o resultado com a configuração-base 3 × 6 = 18. Ele inclui uma ação de restauração e deixa explícito que os limites de entrada são escolhas desta reconstrução, não parâmetros recuperados do componente original.

## O que não foi recuperado

- código, design visual, acessibilidade e eventos originais;
- limites, passos e validações originais dos controles;
- persistência, telemetria ou integração com Game Studio;
- regra de balanceamento além da multiplicação observável.

Logo, o HTML local é uma ferramenta documental independente, não uma cópia fiel ou uma implementação de jogo.
