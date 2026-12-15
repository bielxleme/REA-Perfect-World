# TK-03-E05 — Lojas premium: extração estrutural e conversão

**Estado:** `PARTIAL / PRIVATE_STRUCTURAL_PREMIUM_CATALOG_EXTRACTION_AND_CONVERSION_VALIDATED`.

## Escopo e segurança

Foi usada exclusivamente a fonte privada autorizada, identificada pelo SHA-256
`bcd05a3d0a7a81a926b1b47bb981852034f2d3231a0fb4418d28f2f706bb8181`
(86.952 B). Não houve leitura de outra IR, binário ou fonte privada; nenhuma
saída bruta, cache, ícone, texto, executável ou credencial foi incorporado ao
repositório.

O perfil Econômico foi efetivamente aplicado por Windows Job: 25% CPU, 512 MB,
um processo e prazo de 15 minutos. A execução terminou em 0,766 s.

## Resultado P1–P5

- P1: contrato, schema, fixtures e rejeições negativas aprovados antes da
  abertura da fonte.
- P2: cabeçalho de 8 B, 64 registros de 1.288 B, oito slots de categoria de
  564 B e cobertura de 86.952/86.952 bytes sem lacunas ou sobreposições.
- P3: piloto determinístico de 10 registros: primeiro de cada categoria não
  vazia, seguido pelos menores índices restantes.
- P4: conversão repetida em workspace independente: hashes idênticos.
- P5: expansão de 64 registros; reconstituição privada byte a byte e hash
  pré/pós iguais à fonte autorizada.

A distribuição estrutural confirmada é `[0, 6, 7, 3, 1, 4, 18, 25]`. O
inventário acumulado passa de 9.492 para **9.556** registros/valores privados.

## Limitações preservadas

Os quatro slots de oferta são preservados estruturalmente. Preço bruto e a
derivação decimal exata em Gold são distintos de regra econômica funcional.
Palavras auxiliares dos slots, interior dos slots de categoria e referências de
produto permanecem `NOT_DECODED`; igualdade numérica de IDs não foi usada.
Não há declaração de fidelidade funcional, visual, econômica ou transacional.

O estágio seguinte é `TK-03-E05-P6 — relações e semântica`, `PLANNED /
NOT_AUTHORIZED_TO_IMPLEMENT`, pois exigiria nova fonte ou investigação
explicitamente autorizada.
