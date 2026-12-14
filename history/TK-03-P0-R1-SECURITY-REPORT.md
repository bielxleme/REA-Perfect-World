# TK-03-P0-R1 — Segurança complementar

**Resultado:** `PARTIAL / PROTECTIONS_VALIDATED / SOURCE_IDENTIFICATION_BLOCKED`.

- A criação de symlink falhou sem privilégio, como esperado.
- Uma única elevação UAC criou dois symlinks sintéticos (arquivo e diretório) em árvore isolada.
- O Toolkit foi executado sem elevação e rejeitou ambos; junction/travessia e trava agregada também passaram.
- As fixtures e seus alvos sintéticos foram removidos explicitamente, sem seguir links.
- O manifesto `L07-02-final-manifest.json` confirma 150 valores XP e 8 registros de classes sob `elements`, mas não identifica duas IRs separadas. A abertura da IR ampla não foi autorizada e foi corretamente bloqueada.

Nenhuma IR privada, binário, VMDK, dado de usuário ou credencial foi aberto. A intervenção mínima para R1-08 é fornecer extratos separados e hashados das duas IRs, ou autorizar explicitamente uma leitura filtrada de `elements.ir.json` com procedimento revisado.
