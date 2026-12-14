# Backlog técnico — referências de criaturas

**Estado:** `PENDING / NOT_AUTHORIZED_TO_INVESTIGATE`.

## Lacuna central

As IRs E04 preservam `MONSTER_TYPE` e `MONSTER_ESSENCE` como tabelas
independentes. Nenhum campo de definição foi comprovado como referência para um
tipo; o resultado é `NOT_DECODED`, não ausência, erro ou inaplicabilidade.
Não houve resolução por igualdade numérica.

## Evidências reutilizáveis

- LAB-005D confirmou listas 37/38, seus tamanhos e consumidores de campos;
- TK-04 preserva registro privado opaco por lista, índice, offset e hash;
- TK-03-E04 preserva ID de estratégia sem abrir AI Policy;
- nenhuma IR E01 foi necessária ou consultada: não há origem comprovada de
  referência a equipamento no escopo E04.

## Pendências

1. campo, representação, namespace e cardinalidade da relação tipo-definição;
2. referências de equipamento apenas se uma origem estrutural for provada;
3. IA, habilidades, drops, NPCGen, spawn, modelos, animações, GFX, áudio e
   recursos externos, cada qual sob autorização separada;
4. semântica de estratégia, recompensa, combate e autoridade do servidor.

## Autorização e critérios futuros

Uma investigação futura exige autorização explícita para regiões privadas
estritamente necessárias, sem abrir caminhos referenciados ou usar igualdade
de IDs. A origem, offset, representação, limites e namespace devem ser
comprovados. Estados `RESOLVED`, `UNRESOLVED`, `AMBIGUOUS`, `INVALID` e
`NOT_DECODED` permanecem distintos; V03 só passa com relação verificável e
V04 continua independente.
