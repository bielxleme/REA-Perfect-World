# LOTE-017 — Extração estruturada inicial e conversão privada de equipamentos

**Estado:** `PARTIAL / PUBLISHED_SCOPE_PENDING_FINAL_VALIDATION`.

## Resultado consolidado

TK-04 foi implementado como extrator seletivo, somente leitura, para a variante
autorizada de `elements.data`. Antes e depois da operação privada, o hash e o
tamanho registrados coincidiram. A fonte, seus bytes, registros individuais,
IRs privadas, caches e logs permanecem fora do repositório.

| Categoria | Lista zero-based | Registros | Tamanho | Resultado |
|---|---:|---:|---:|---|
| armas | 3 | 1.489 | 1.404 B | extraídas/converidas privadamente |
| armaduras | 6 | 1.036 | 1.104 B | extraídas/converidas privadamente |
| acessórios | 9 | 561 | 1.156 B | extraídas/converidas privadamente |
| addon auxiliar | 0 | 1.649 | 84 B | identificado; não extraído |

O piloto de 30 registros foi executado duas vezes com o mesmo hash de
manifesto; a expansão contém 3.086 registros, sem dupla contagem do piloto.
TK-03-E01 deixou de estar bloqueado por indisponibilidade de registros apenas
para essas três categorias e continua `PARTIAL`.

## Escopo e limites

- campos conhecidos restringem-se ao que a evidência sustenta; registros
  completos restantes são opacos e privados;
- V01, V02 e V05 passaram; V03/V10 não se aplicam nesta IR; V04 e V06–V09
  permanecem não testados;
- não há declaração de semântica integral, fidelidade funcional, visual,
  dinâmica ou comparativa;
- PCK, contêineres, addons, outras listas, versões e fontes permanecem fora do
  escopo.

## Rastreabilidade

O checkpoint privado TK-04-R1 contém o hash da fonte, manifestos dos dois
pilotos, manifestos de expansão e hashes de conversão. A documentação pública
referencia apenas contagens, estruturas, estados e hashes sanitizados.

Consulte [TK-04 implementação](../toolkit/TK04-IMPLEMENTATION.md),
[matriz de aceite](../toolkit/TK04-ACCEPTANCE-MATRIX.md),
[manifesto](../toolkit/TK04-MANIFEST.json) e
[plano E02](TK-03-E02-PRELIMINARY-PLAN.md).
