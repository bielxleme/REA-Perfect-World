# Matriz de dependências e conflitos

| Relação | Situação | Resolução planejada |
|---|---|---|
| TK-01 ↔ TK-02 | ambos exigem identificação, hashes, estados e resultado mínimos | TK-00 fornece contrato mínimo compartilhado antes de implementá-los |
| TK-03 ↔ TK-04 | Data Converter pode usar IRs investigativas existentes, mas fontes adicionais podem exigir extração | iniciar TK-03 com IR autorizada; integrar TK-04 sem reprocessamento desnecessário |
| TK-05 ↔ fórmulas | 111 fórmulas preservadas e 9 expressões experimentais | registro separa estado, proveniência e evidência; não promove expressões |
| TK-06/08/10 ↔ formatos | modelos/GFX/áudio têm estruturas parcialmente conhecidas | contratos aceitam `PARTIAL` e campos desconhecidos; investigação apenas quando demonstrada |
| TK-07B ↔ colisão/movimento | interpretação estrutural ainda bloqueada | manter `BLOCKED`; não impedir módulos independentes |
| TK-09 ↔ `libtask.so`/SRV-13/PW-H03 | identificadores distintos e autoridade parcial | manter classificações separadas; validar somente quando necessário |
| Interface ↔ núcleo | painel não pode virar fonte independente de estado | núcleo e contratos precedem painel |
| IA ↔ Toolkit | integrações externas incompletas e MCP não interativo bloqueado | operações determinísticas e manual assistido continuam válidos |

Não há dependência circular inevitável se TK-00 entregar o contrato mínimo. A única circularidade aparente entre extração e conversão é resolvida pelo uso controlado de IRs investigativas existentes em TK-03, preservando a procedência.
