# TK-03 — Data Converter inicial

**Estado:** `PARTIAL / PRIVATE_SUBSETS_CONVERTED / LIMITATIONS_PRESERVED`.

TK-03 converte apenas duas categorias JSON-IR: progressão de experiência e configurações de classes. Ele preserva ID original, índice, campos conhecidos, conteúdo desconhecido, classificação histórica, limitações, hashes e transformações canônicas. A saída é IR do Toolkit; não é dado original, PW Reference ou adaptação do REA.

## TK-03-P0

| Verificação | Resultado |
|---|---|
| P0-01 travessia/reparse | `VALIDATED` no escopo Windows testado: travessia, junction e symlinks reais de arquivo/diretório demonstrados; fixture criada por elevação pontual e testada sem elevação |
| P0-02 allow-list | `VALIDATED` para arquivo exato, categoria, finalidade, operação e SHA-256 |
| P0-03 isolamento | `VALIDATED` sinteticamente: descritor somente leitura, `fstat`, hash, paths não-link e workspace TK-01 |
| P0-04 recurso agregado | `VALIDATED` como restrição: trava compartilhada recusa execução TK-03 Econômica concorrente; não cria scheduler |
| P0-05 liberação de IR | `VALIDATED` para a exceção R2: allow-list individual e extração limitada de `elements` produziram somente experiência/classes privadas; nenhuma outra categoria foi convertida |

## Alcance demonstrado

As 20 demonstrações usam apenas fixtures sintéticas. Incluem identificação/rejeição de fonte, formato, integridade, isolamento, junction, symlink real, trava agregada, registro, conversões de experiência/classes, IDs, desconhecidos, normalização, classificação, validador, worker, cache, invalidação e controles de recuperação. A proteção foi executada sem elevação; a elevação pontual criou apenas as fixtures e elas foram removidas sem seguir links.

## CLI

```powershell
& $python -m toolkit.interfaces.cli converters
& $python -m toolkit.interfaces.cli conversion-categories
& $python -m toolkit.interfaces.cli conversion-demo
& $python -m toolkit.interfaces.cli convert-synthetic --fixture <fixture-json-ir-sintetico>
```

Cada saída é JSON sanitizado. O worker `data_convert` aceita somente payload sintético. TK-03 não tem comando que autorize fonte privada.

## Limitações

- duas IRs autorizadas condicionalmente não foram acessadas nem convertidas;
- os dois subconjuntos R2 foram convertidos privadamente (150 experiência; 8 classes), mas não constituem cobertura integral de `elements`;
- elementos, itens, criaturas, gshop, npcgen, aipolicy, tasks e configurações complementares permanecem fora deste escopo;
- V06–V09 permanecem não demonstrados; aprovação estrutural não prova fidelidade ao PW;
- nenhum arquivo original, VM, Docker, TK-04+ ou REA foi iniciado.

## E01 — Itens e equipamentos

Schemas sintéticos `item_common`, `weapon`, `armor` e `accessory` foram preparados com preservação de desconhecidos. A IR autorizada de `elements` não contém registros individuais dessas categorias; piloto privado e expansão automática permanecem `BLOCKED`. Consulte `history/TK-03-E01-REPORT.md`.

## Adendo LOTE-017 — estado atual de E01

O bloqueio histórico acima é preservado como o estado da IR originalmente
autorizada. TK-04-R1 disponibilizou posteriormente, sob autorização separada,
registros privados estruturados: 1.489 armas, 1.036 armaduras e 561
acessórios. O piloto de 30 registros foi reproduzível em duas passagens; a
expansão e conversão privadas foram concluídas. Isso não promove os campos
opacos a semântica comprovada nem demonstra fidelidade funcional: V04 e
V06–V09 continuam pendentes.

## Adendo TK-03-E02 — addons

Sob autorização posterior e isolada, TK-03/TK-04 extraíram e converteram
privadamente os 1.649 registros da lista lógica zero-based 0. O contrato
preserva ID, nome, um metadado estrutural e três palavras brutas, além da
referência opaca a cada registro; não interpreta tipo numérico, cardinalidade,
unidade ou efeito. O piloto de 10 registros teve duas passagens idênticas e a
expansão concluiu `1.649/1.649`. Referências estáticas de armas, armaduras e
acessórios permanecem `NOT_DECODED`, pois as IRs E01 não expõem uma posição de
origem comprovada. Consulte `history/TK-03-E02-REPORT.md` e
`toolkit/TK03-E02-MANIFEST.json`.

## Adendo TK-03-E03 — receitas

O conversor agora aceita os envelopes estruturais `recipe_major_type`,
`recipe_sub_type` e `recipe_essence` produzidos exclusivamente pelo extrator
autorizado. Para uma receita, preserva quatro slots de produto e 32 slots de
ingrediente, incluindo zeros e duplicidades, além de campos diretos cuja
posição é evidenciada. A resolução só retorna `RESOLVED` quando o chamador
fornece representação e namespace comprovados; igualdade numérica isolada não
é uma referência. A validação de contagem não é usada como fórmula de
fabricação: V05 fica `NOT_TESTED` até que exista regra independente.

## Adendo TK-03-E04 — criaturas

Sob autorização isolada, TK-03 aceita `monster_type` e `monster_essence` do
único extrator TK-04. A execução privada confirmou 99 tipos e 2.550 definições
estruturais. O contrato preserva offsets observados e a referência opaca do
registro; não cria relação por igualdade de ID e não interpreta IA, habilidades,
drops, NPCGen ou recursos. Consulte `history/TK-03-E04-REPORT.md`.

## Adendo TK-03-E05 — catálogo premium

Sob autorização isolada, TK-03 aceita somente a representação estrutural de
`premium_shop_catalog`: 64 registros, oito slots de categoria e quatro slots
de oferta por registro. Preços brutos e sua representação decimal exata são
preservados sem inferir regra econômica; referências de produto e campos
auxiliares continuam `NOT_DECODED`. Consulte
`history/TK-03-E05-REPORT.md` e `toolkit/TK03-E05-MANIFEST.json`.

## Adendo LOTE-032 — E06 a E12

As seções acima descrevem o escopo na data de cada adendo. Posteriormente foram entregues, todas `PARTIAL` e sem referências externas resolvidas:

| Etapa | Fonte | Registros | Relatório |
|---|---|---:|---|
| E06 | `npcgen.data` v10 (`world/`) | `37.596` | [E06](../history/TK-03-E06-REPORT.md) |
| E07 | `aipolicy.data` v0 | `3.376` | [E07](../history/TK-03-E07-REPORT.md) |
| E08 | `tasks.data` v55 | `7.992` | [E08](../history/TK-03-E08-REPORT.md) |
| E09 | `extra_drops.sev` v1 | `1.049` | [E09](../history/TK-03-E09-REPORT.md) |
| E10 | `path.sev` v1 (`world/`) | `227` | [E10](../history/TK-03-E10-REPORT.md) |
| E11 | `precinct.sev` v6, `region.sev` v5 (`world/`) | `463` | [E11](../history/TK-03-E11-REPORT.md) |
| E12 | `domain.data`, `domain.sev` (layout empírico) | `95` | [E12](../history/TK-03-E12-REPORT.md) |

Inventário privado: `60.354`. Planejamento atual: [próximos lotes](../governance/toolkit/TK-03-NEXT-LOTS.md).
