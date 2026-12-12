# REQ-REA-FUTURE-RECONNECT-001 — Reconexão assistida após perda de sessão

**Estado:** `PROPOSED / USER_REQUESTED / NEXT_DOCUMENTATION_LOT`
**Fonte:** registro privado sanitizado do LAB-007; solicitação explícita do proprietário.
**Implementação:** `NOT_STARTED`.

Quando detectar perda de conexão, o futuro REA deverá exibir estado de reconexão e tentar restabelecer a sessão por até 60 segundos. Em êxito, a restauração seguirá um futuro contrato de sessão; em falha, o jogador será desconectado e retornará ao login.

Dependências abertas: contrato de sessão/reconexão, idempotência, recuperação de estado, comportamento de UI e critérios de segurança. Esta proposta não altera o Perfect World original, não autoriza desenvolvimento e não é requisito formalmente aprovado.
