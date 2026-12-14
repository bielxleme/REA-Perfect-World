# TK-03-P0-R2 — Extração e conversão controladas

**Resultado:** `PARTIAL / PRIVATE_SUBSETS_CONVERTED / LIMITATIONS_PRESERVED`.

## Fonte e integridade

- Fonte individual autorizada: `elements.ir.json` de L07-02, exclusivamente para os dois seletores R2.
- SHA-256 antes/depois: `bd6df71bcbff754e135694147191a9bc745826bac79f3512eae4d4f54ea94667` (idêntico).
- Não foram seguidas referências nem lidas outras fontes privadas.

## Extratos e conversão privada

| Subconjunto | Registros | Hash do extrato | Hash da IR Toolkit |
|---|---:|---|---|
| Experiência por nível | 150 | `5ce60a1ff8430099cc1562195884c67246a38869c22ca8c46c1df0b6d12d75cb` | `5815eec911c5a11740875cf2c8ac7f79968cd9ba1985fcae345e36a3ed6ac476` |
| Configurações de classes | 8 | `0c5f76034aecbf892ee80813faca3a29d55270a5e8f50fdc91f517414fb9928b` | `387d722f78d9584f35cad87bfcada41bfdc9a8b9019f65ba59388555d4c77e80` |

As duas execuções independentes foram determinísticas. A comparação por `original_id` confirmou correspondência integral de índice, campos conhecidos e conteúdos desconhecidos. A ordenação canônica de saída não altera o índice original.

V01, V02 e V05 passaram; V03/V10 são `NOT_APPLICABLE`; V04/V06–V09 são `NOT_TESTED`. A promoção permanece `BLOCKED` por classificação histórica `PARTIAL` e validações obrigatórias especializadas pendentes. Nenhuma fidelidade funcional ao PW é declarada.

## Limitações

Os extratos e IRs resultantes permanecem privados. A conversão real foi controlada pelo allow-list e conversor; a integração de Batch Processor permanece comprovada por fixture sintética, não foi reexecutada sobre dados privados para evitar propagar o conteúdo a payloads/workspaces adicionais. Não houve cache real privado; cache e invalidação foram demonstrados sinteticamente. Nenhuma outra categoria de `elements` foi analisada ou exportada.
