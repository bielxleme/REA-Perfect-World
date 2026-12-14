# TK-03-E04 — Criaturas: extração e conversão estrutural seletiva

**Estado:** `PARTIAL / PRIVATE_STRUCTURAL_CREATURE_EXTRACTION_AND_CONVERSION_VALIDATED`.

## Resultado efetivo

A única fonte original autorizada foi verificada antes e depois: `elements.data`,
16.649.938 bytes, SHA-256
`e5f294ed6ce90191687c73a2875cc336f9138f71b4e93f76c08a40b040d4ec6b`.
Somente as listas lógicas zero-based 37 e 38 foram abertas estruturalmente.

| Categoria | Lista | Cabeçalho | Registros | Tamanho | Convertidos |
|---|---:|---:|---:|---:|---:|
| `MONSTER_TYPE` | 37 | 5.059.936 | 99 | 196 B | 99 |
| `MONSTER_ESSENCE` | 38 | 5.079.344 | 2.550 | 1.500 B | 2.550 |

O piloto A/B processou 10 registros de cada categoria e gerou hash estrutural
`fd751fa08c2ee7316f254b5d70de5241d87348fa2223c790527355a75667e3ee` nas duas
passagens. A expansão resultou em
`8e934be428ed392ac50ae279602074669fc9c9c5c00a2a4514c752c784426f02`.
Os hashes de conversão são
`69a252469af3ced6490640652b28eb056d15ce308192afc542a1398d601be981` para tipo e
`84d95b71c144d918889d001ec71cd3f83d20ec4076384a5835095609e1518cf7` para definição.
O inventário acumulado passa de 6.843 para **9.492** registros e valores privados.

## Campos e limitações

`MONSTER_TYPE` preserva ID, índice, ordem, proveniência e registro opaco.
`MONSTER_ESSENCE` preserva ID, textos observados pelo cliente, tamanho, nível,
ID de estratégia, HP, defesa física, velocidades, ranges e flag observada.
São valores armazenados: não são fórmulas, unidades, regras de combate ou
comportamento provados.

A relação entre definição e tipo ficou `NOT_DECODED`; nenhum campo com
representação comprovada foi encontrado. Não houve resolução por igualdade de
ID. IA, habilidades, drops, equipamentos, NPCGen, modelos, animações, texturas,
GFX e áudio não foram abertos nem interpretados.

As razões históricas de HP continuam observações de amostra: elites
`5×..13,26×`, chefe de instância `28,27×`; não são fórmulas universais.
`PW-H03`, `SRV-13` e `libtask.so` permanecem distintos.

## Segurança e validação

O extrator reutiliza allow-list, hash, descritor somente leitura, recusa de
reparse points, limites fixos, detecção de sobreposição e escrita privada
atômica. Registros brutos, IRs privadas, caches e logs não foram versionados.
Python 3.13.17 executou uma tarefa. O perfil Econômico foi declarado, sem
alegação de telemetria efetiva de CPU/RAM.

Os testes sintéticos TK-03/TK-04 aprovaram campos diretos, truncamento, hash,
categorias não autorizadas, referências e desconhecidos. A regressão integral
TK-00–TK-04 passou com 85 testes, 81 aprovados, zero falhas e quatro skips
justificados por privilégios Windows indisponíveis para fixtures de links.
Também passaram 700 verificações documentais, 63 asserções de fórmulas, parse
de 10 JSON/schemas, compilação de quatro módulos Python e `git diff --check`.
Isso não altera V04–V09 nem prova fidelidade.

## Próximo passo

`TK-03-E05` segue `PLANNED / NOT_AUTHORIZED_TO_IMPLEMENT`; seu plano é apenas
documental e `gshop.data` não foi aberto.
