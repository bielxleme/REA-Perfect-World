# TK-03-E01 — Itens e equipamentos

**Resultado:** `PARTIAL / SYNTHETIC_SCHEMAS_VALIDATED / PRIVATE_RECORDS_UNAVAILABLE`.

## Disponibilidade

A leitura técnica autorizada de `elements.ir.json` confirmou duas estruturas individuais conhecidas: experiência e classes. Não há registros individuais disponíveis de itens, armas, armaduras ou acessórios na IR investigativa atual. Nenhuma categoria não autorizada foi extraída ou exportada.

## Implementação sintética

O contrato comum do Data Converter aceita `item_common`, `weapon`, `armor` e `accessory` como JSON-IR versionado. Todas preservam `original_id`, índice, campos conhecidos, bloco desconhecido, classificação, limitações e procedência. As especializações não inferem ataque, defesa, requisitos, durabilidade, addons, conjuntos, visuais ou preços quando esses campos não estão presentes.

As demonstrações sintéticas de armas, armaduras e acessórios passaram; conversão piloto privada e expansão automática são `BLOCKED` por ausência de registros individuais na IR autorizada.

## TK-04

TK-04 não é implementado. Uma futura autorização deve escolher: IR investigativa contendo registros individuais já exportados, ou capacidade mínima de extração que recupere somente as listas de equipamentos necessárias, preservando a mesma allow-list e isolamento.
