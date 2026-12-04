# SIM-AGENT-PERFORMANCE-001 — modelo independente de desempenho de agentes

**Estado:** RECONSTRUCTED_PARTIAL.  
**Decisão relacionada:** DEC-011 (APPROVED); valores e fórmula permanecem EXPERIMENTAL.  
**Fonte observada:** SRC-005, Lote 3; [inventário](../history/recovery_batches/LOT-03.md).

O estado renderizado exibiu população 1.000, com 30 agentes próximos, 170 regionais e 800 em LOD2, custos relativos 1 / 0,1 / 0,005, custo equivalente 51 e economia teórica aproximada de 94,9%. O [modelo local](lot03-observation-labs.html#agent-performance) permite alterar somente esses parâmetros de demonstração.

Ele usa `C = N0c0 + N1c1 + N2c2` e `R = 1 − C/(N×c0)`. Não mede CPU, GPU, memória, rede ou FPS e não replica o Agent Performance Lab original.
