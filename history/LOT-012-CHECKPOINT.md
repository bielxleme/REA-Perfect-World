# Checkpoint local — LOTE-012

**Estado:** `PREPARED_FOR_CONDITIONAL_PUBLICATION`.
**Base publicada:** `v0.1.19-lot011`, commit `0476f5c20bbf5489f21cfd15eae5e0367ddb21c3`.
**Fonte de autorização:** instrução explícita do proprietário para consolidar a fundação TK-00; a autorização não substitui fontes históricas nem altera decisões anteriores.

## Conteúdo local consolidado

- TK-00 e TK-00-R1: contratos 0.x, schemas, proteção de caminhos, IR, hashes, estados, perfis declarativos, CLI, fixtures e testes sintéticos.
- Runtime privado Python 3.13.17 recuperado por referência aos registros L07-01-R1/R2, sem incorporar caminho pessoal, configuração privada ou fontes proprietárias.
- Correções R1: erro de manifesto inválido sanitizado; rejeição de caminho relativo/travessia, auto-dependência e hashes malformados; detecção de divergência por corrupção de arquivo.
- Demonstrações determinísticas equivalentes: SHA-256 `65910984699bfe8b5cebaef4f7c8c303add9098bc54bbb9e2174599785c9a8dd`.
- Matriz dos 15 critérios preservando itens `NOT_APPLICABLE`, limites `PARTIAL / DECLARED` e redirecionamento de diretório `UNVERIFIED` por ausência do privilégio de symlink nesta sessão.
- Plano TK-01 somente documental, ainda `PLANNED / NOT_AUTHORIZED_TO_IMPLEMENT`.

## Limites preservados

- Nenhum limite de CPU, RAM, concorrência ou timeout foi apresentado como imposto efetivamente.
- Nenhuma fonte original, cache privado, checkpoint privado, credencial, binário, VM, Docker, S2/S3, PW Reference, GATE-001 ou REA foi iniciado ou incorporado.
- Fórmulas, expressões experimentais, fidelidade, lacunas LAB-007, `SRV-13`, `PW-H03`, `libtask.so`, requisitos futuros e as dez discussões do Toolkit permanecem inalterados.

## Retomada

Se as verificações finais permanecerem aprovadas, criar somente o commit `consolidate lot 012 conversion toolkit foundation`, a tag anotada `v0.1.20-lot012` e publicar normalmente. TK-01 requer autorização nova e específica.
