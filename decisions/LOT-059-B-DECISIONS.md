# LOTE059-B — identificação Git na CI

**Encerramento (`SRC-143`):** `LOCAL_CONSOLIDATED / TECHNICAL_ACCEPTANCE_RECORDED / REPRODUCIBLE_CI_PASSED / VERIFIED_WITH_CAVEATS / NOT_COMMITTED`. CI `20261228T221952Z-0cdcc8f6` `PASSED 167/167`, `leftovers=0`, `git_head_status=VERIFIED`, motivo vazio e `git_head=3291c79b4a389dd51d30ba48889b3bfba53127da`, igual ao Git local. O formato compacto abrevia para `head=3291c79b4a38`; esta correspondência decorre do formatador e dos dados do resumo, sem captura independente da linha histórica. O `source_tree_hash` da árvore local abrangida pela CI coincide com o manifesto, conforme [evidência](../history/LOT-059-B-VALIDATION.md). Hash do commit-base e hash das fontes locais são evidências distintas. Aceite técnico registrado; interface humana não exigida. LOTE058-B permanece historicamente `UNVERIFIED` quanto à associação do HEAD.

Fonte `SRC-142`, autorização explícita do proprietário sobre `3291c79b4a389dd51d30ba48889b3bfba53127da`. HEAD e origin/main sincronizados e árvore limpa na partida. SRC-141 foi publicado nessa base.

## Avaliação GOV-005 antes da implementação

Reutilizar Git instalado e `subprocess` da biblioteca padrão Python, já utilizados pela infraestrutura. Git resolve referências normais, empacotadas e HEAD destacado sem parser próprio. Consulta local, com timeout, sem instalação ou dependência nova. O catálogo e a política priorizam infraestrutura existente. Alternativa de leitura manual de referências foi descartada por duplicar a resolução nativa e omitir formatos suportados pelo Git. Licenças e distribuição dos executáveis existentes seguem a governança vigente, sem incorporação de binários.

## Escopo autorizado

Resolver HEAD nativamente, registrar hash completo e motivo explícito em falhas, preservar manifestos antigos, retomada, seletividade e fingerprints. Evidências históricas do LOTE058-B e `ref: refs/he` preservadas. LOTE059-A permanece `PROPOSED / NOT_AUTHORIZED_TO_IMPLEMENT`.

## Implementação e rastreabilidade

`game/tools/ci_resume.py` usa `git rev-parse --verify HEAD^{commit}` com timeout de cinco segundos, valida identificadores hexadecimais de 40 ou 64 caracteres e registra `git_head`, `git_head_status` e `git_head_reason`. Falha de processo, indisponibilidade, timeout ou saída inválida produzem `UNVERIFIED` e motivo estável, sem expor stderr ou caminhos privados. `VERIFIED` refere-se à resolução local, não certifica a árvore suja nem a história de outro run.

Manifestos novos guardam hash completo. JSON compacto e status preservam esse valor, enquanto a linha de terminal abrevia os hashes resolvidos para 12 caracteres. Manifestos antigos mantêm seu `git_head` original e recebem indicação de metadados de resolução ausentes nos relatórios, sem regravar sua identidade. Retomada continua comparando source_tree_hash, ambiente, ferramentas e dependências. Os cálculos de fingerprint e a quantidade de 167 etapas não mudaram. A alteração do motor da CI causa invalidação seletiva conservadora conforme as políticas existentes.

`game/tools/test_ci_resume.py` cobre Git real normal, packed-refs e detached HEAD, falhas simuladas, JSON, resumo e status históricos, e validação de manifestos antigos para retomada. Evidência histórica LOTE058-B continua `UNVERIFIED` na associação ao HEAD. Nenhuma validação integral desta entrega foi executada.
