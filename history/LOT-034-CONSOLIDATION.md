# LOTE-034 — Validação independente dos schemas

**Classificação:** `EXECUTED / DEFECTS_IDENTIFIED / VERIFIED_WITH_CAVEATS`
**Versão documental:** `v0.1.44-lot034` (base: `v0.1.43-lot033`, `ef8835ef7e05f5d4a08268925ad8ef359e009328`)
**Fonte:** SRC-036. **Plano corretivo:** [LOTE-034-R1](../governance/toolkit/TK-03-LOT-034-R1-PLAN.md).

## 1. Execução

`jsonschema` 4.26.0 (com `attrs` 26.1.0, `jsonschema-specifications` 2025.9.1, `referencing` 0.37.0, `rpds-py` 2026.9.1), em ambiente isolado, instalação offline com `--require-hashes`, Python 3.13. Só dados sintéticos; referências remotas bloqueadas (0 tentativas). Sem Ajv. Nenhum schema, código, fórmula ou inventário foi alterado.

## 2. Cobertura

- 19/19 schemas no metaschema 2020-12; 1.237/1.237 restrições com caso negativo; 22/22 ramos `oneOf` com positivo e negativo.
- **1.809 casos principais**, idênticos em duas execuções: 108 documentos, 1.237 negativos, 30 de `oneOf` (22 "zero ramo" e 8 "dois ramos"), 230 sondas e 204 de `NaN`/infinito.
- **3 casos complementares**, em script separado: sobreposição dos envelopes de aipolicy, npcgen e tasks. Não entram nos 1.809.
- 126 testes existentes usados como geradores: 0 falhas, 3 ignorados.

## 3. Cobertura efetiva das sobreposições `oneOf`

Corrige o relatório preliminar, que declarou 11/11 sobreposições rejeitadas pelos dois validadores.

| Situação | Qtde. | Observação |
|---|---:|---|
| Sobreposição exercida no documento inteiro | 9 de 11 | 6 do harness e 3 complementares; biblioteca rejeita só por `oneOf` com mais de um ramo; REA rejeita com erro de domínio tratado. |
| Só no subschema | 2 de 11 | `fields` de extra-drops e region: o `fields` construído foi validado como documento inteiro e rejeitado por casar com **zero** ramos externos. A sobreposição interna não foi exercida de ponta a ponta. |

"Zero ramo": os 11 pontos `oneOf` têm ao menos um caso efetivo. Porém os 9 casos de texto na raiz casam com **dois** ramos e são rejeitados também por `type`; não são "zero ramo". Nenhuma exceção não tratada nos validadores do REA nos casos principais ou complementares. Nos negativos, a restrição alvo foi confirmada na biblioteca; no REA comparou-se só aceita/rejeita, não o motivo.

## 4. Achados

| ID | Achado | Situação |
|---|---|---|
| D01 | Quatro schemas rejeitam a saída real do conversor com `classification=EXPERIMENTAL` | defeito |
| D02 | 57 aceitações indevidas nas checagens manuais (aipolicy 28, tasks 28, npcgen 1) | defeito |
| D03 | REA rejeita `1.0` onde o schema pede inteiro (79 sondas) | divergência; decisão pendente |
| D04 | REA aceita booleano no lugar de 0/1 (3 sondas) | defeito |
| D05 | `$` aceita quebra de linha final na biblioteca e no interpretador genérico | divergência de ECMA-262 |
| D06 | `NaN`/infinito atravessam fronteiras JSON (204 sondas) | fora do JSON válido |
| D07 | Dez schemas sem consumidor identificado | lacuna |
| D08 | Isolamento, telemetria e dependências do checkpoint | ressalva de execução |

Restrições adicionais legítimas do REA: nenhuma estabelecida (invariantes extras das checagens manuais não foram sondados).

Dez schemas sem consumidor: `data-converter`, `elements-extraction`, `equipment-addon`, `ir-envelope`, `module-manifest`, `monster-essence`, `monster-type`, `premium-shop-catalog`, `recipe-essence`, `resource-validation`. Restrições cobertas; sem comparação com validador do REA. Saída real rejeitada só nos quatro de D01.

## 5. C8 e classificações

C8 está **executado com ressalvas**. Isso não declara os schemas conformes, não resolve os achados e não promove `V01..V10`, `TK-AC-01..15` nem qualquer etapa. O TK-03 segue `PARTIAL`.

## 6. Evidências

Preservadas no laboratório privado, sem publicação. Os 14 hashes foram reconferidos em 16/12/2026 (14/14). O relatório preliminar incluído entre eles mantém a afirmação corrigida na seção 3.

```text
4e90386299d29d9f154c2874e8853f962f7410046fc7ef297309347278ba540a guard.py
2e4d84c00c2420c5cd1050c06904e2bf82988bbd1252c2fc42c0a692d899e4bb harness.py
324c75875698b92f3bc9242df41dfc252c0699e17b227a33710f607cfe42b0fe overlap_extra.py
9156a95d7c40dda71ac7ca08dd5f8b87f939743b722646fe36e05f33457c2157 run_limited.py
ac2a8dbc3d90321b46533277282e920059f7a3c628d39f7798bd97be3bacf810 fetch_wheels.py
d576bcc97f7a066b2cd4cd3fe625aa8d476e90eadd87ebe251ed9d85e6843372 requirements-lock.txt
56409285886a9adb6b21e367aa355e28899eaefb44ecb0ccf1fc0aec05bf9b7c download-manifest.json
a23967cf7140e89c88b0d3f9584e91aca4007096cc3e7df5451c839b23601ce5 run-a/results.json
6f950cb837567e2e3741a78bf88231f7ec58f19c0c5ca354eeb1d1f29900e607 run-a/cases.jsonl
8e1882c10dbb4be30f9b0647d798bec4d236ff906c795bc735e548e07fb48ce5 overlap-aipolicy.json
84228b497a152d267e1b40b13b3af2fcf12a2774646f0223bceadb25dc7d08f8 overlap-extra.json
192fb3dcbd634eae68e658a8982c035483e39d293236548eb91d21e275aa1a14 overlap-npcgen.json
6f23f77919598b03d3b975a2a8da90d4b5e928542509cb8f2cfbe7c07c72d31e overlap-tasks.json
2cebae87d310d087d59d37ecdc72d4c4e4a747a6328631fbbd58c252bd9963bf REPORT.md
```
