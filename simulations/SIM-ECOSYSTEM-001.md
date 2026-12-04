# SIM-ECOSYSTEM-001 — modelo independente de população de criaturas

**Estado:** RECONSTRUCTED_PARTIAL.  
**Decisão relacionada:** DEC-013 (APPROVED); cálculo continua EXPERIMENTAL.  
**Fonte observada:** SRC-005, Lote 3; [inventário](../history/recovery_batches/LOT-03.md).

O estado observado mostrou população inicial 200, recuperação 20/h, mortes 15/h, capacidade 300 e resultado de 300 após 24 h. O [modelo local](lot03-observation-labs.html#ecosystem) itera `N(t+1)=clamp(Nt+Gt−Dt,0,K)` por hora.

Ele não é uma simulação ecológica, não inclui migração, reprodução, jogadores, spawn real ou dados de servidor.
