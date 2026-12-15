# LOTE-021 — Extração estrutural privada do catálogo Premium

**Estado:** `LOCAL_CONSOLIDATED / READY_FOR_MANUAL_PUBLICATION`.

## Escopo autorizado

Consolida exclusivamente `TK-03-E05` como
`PARTIAL / PRIVATE_STRUCTURAL_PREMIUM_CATALOG_EXTRACTION_AND_CONVERSION_VALIDATED`.
Nenhuma nova fonte privada foi aberta para esta consolidação; foram revisados os
checkpoints e manifestos já gerados sob a autorização específica de E05.

## Reconciliação técnica

| Item | Resultado |
|---|---|
| Registros Premium | 64/64 estruturalmente convertidos em área privada |
| Categorias | 8; distribuição `[0,6,7,3,1,4,18,25]` |
| Slots de oferta | 256, quatro preservados por registro |
| Piloto A/B | 10 registros por execução, determinísticos e independentes |
| Reconstrução | privada, byte a byte, aprovada |
| Fonte | SHA-256 pré/pós idêntico; 86.952 B |
| Bytes auxiliares | 4.520 B preservados como cabeçalho e oito regiões de categoria |
| Cobertura | 86.952/86.952 B, sem lacunas ou sobreposições |
| Inventário acumulado | 9.556 registros/valores privados |

Preços brutos e a representação decimal exata são mantidos apenas onde o campo
e a unidade foram comprovados. Zeros, valores especiais e palavras
desconhecidas não receberam nova semântica. Referências de produto permanecem
`NOT_DECODED`; a relação `MONSTER_TYPE ↔ MONSTER_ESSENCE` também permanece
`NOT_DECODED`.

## Governança e limitações

A matriz `V01–V10` foi preservada em `toolkit/TK03-E05-ACCEPTANCE-MATRIX.md`.
O checkpoint privado é
`1de0b8d62e063de13f59f7b35c134fb3bf2ea099a40060b9810b5909b4227b6f`.
`TK-03-E05-P6` permanece `PLANNED / NOT_AUTHORIZED_TO_IMPLEMENT`.

`PROJECT_MASTER.md` não foi localizado na base; isso permanece uma lacuna de
localização documental, sem impacto sobre a validação estrutural de E05 e sem
aprovação implícita de decisões pendentes.

Não foram incluídos fonte original, IR privada, cache, log, binário,
credencial, informação pessoal nem caminho privado no conteúdo publicado.

## Validações

- 92 testes: 87 `PASS`, 0 `FAIL`, 5 `SKIP` justificados por indisponibilidade
  de privilégios/fixtures para links, junctions ou fixtures elevadas;
- 63 asserções matemáticas da baseline preservadas; nenhuma fórmula oficial
  ou expressão experimental foi alterada;
- 703 verificações documentais, JSON/schemas, sintaxe Python e
  `git diff --check` aprovados.

Próxima etapa: revisão governada e autorização separada para E05-P6, caso sua
fonte e finalidade sejam definidas. Não há autorização para iniciá-la.
