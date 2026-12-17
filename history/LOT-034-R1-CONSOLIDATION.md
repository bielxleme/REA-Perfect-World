# LOTE-034-R1 — Correção da validação de schemas

**Classificação:** `IMPLEMENTED / VERIFIED_WITH_CAVEATS` (somente dados sintéticos)
**Versão documental:** `v0.1.45-lot034-r1` (base: `v0.1.44-lot034`, `961bc1802c8078ca147d6660a5b97066f0ae5079`)
**Fonte:** SRC-037. **Plano:** [LOTE-034-R1](../governance/toolkit/TK-03-LOT-034-R1-PLAN.md). **Origem dos achados:** [LOTE-034](LOT-034-CONSOLIDATION.md).

## 1. Decisões do proprietário (16/12/2026, `APPROVED`)

O proprietário autorizou o lote conforme o plano, com **D01 = C** e **D03 = C**. O plano não enumera as alternativas por letra; o conteúdo abaixo é o dos itens da própria autorização.

- **D01 = C:** determinar o contrato legítimo de cada classificação e corrigir produtor ou schema conforme a evidência, sem ampliar enums indiscriminadamente nem reclassificar automaticamente.
- **D03 = C:** aceitar `1.0` como inteiro na camada JSON Schema, sem conversão silenciosa nem alteração de hashes, preservando os requisitos binários específicos.

Também foram autorizados: D02, D04, D05 (validação centralizada), D06, D07, D08, os ajustes do harness e a reexecução, sem instalar dependências, sem dados privados do PW, sem extrações ou P6 e sem alterar o coordenador TK-01.

## 2. Resultado por achado

| ID | Correção | Verificação |
|---|---|---|
| D01 | O contrato dos 13 catálogos com classificação fechada é `PARTIAL`, `UNVERIFIED`, `BLOCKED`; o único produtor autorizado emite `PARTIAL`. O conversor recusa as demais antes de emitir; schemas inalterados | Recusa testada nas 13 categorias e 7 classificações excedentes; entrada não modificada |
| D02 | Interpretador único `toolkit/validation/schema_check.py`; aipolicy, npcgen e tasks mantêm só a exigência de envelope único | 57/57 aceitações indevidas agora rejeitadas |
| D03 | `1.0` satisfaz `integer`; booleano não | 79/79 sondas aceitas; documento não convertido; `isinstance` dos registros binários mantido |
| D04 | `const`/`enum` comparam tipo JSON e valor | 3/3 sondas rejeitadas |
| D05 | `$` final sem escape vira fim de texto (`\Z`) nos padrões publicados | Todos os padrões ancorados rejeitam quebra de linha final. Sem alegação de conformidade ECMA-262 integral |
| D06 | `load_json` e `allow_nan=False` na leitura, validação e serialização; inclui estouro `1e999`; extrator de elements falha com erro de domínio | 204/204 sondas rejeitadas; submissão com `NaN` não entra na fila |
| D07 | Testes de conformidade para os dez produtores com saídas reais de dados sintéticos | 10/10 com saída real, 0 rejeições; nenhuma dispensa |
| D08 | Runner privado com interpretador base e autoatribuição ao Job Object, verificada antes de executar | Filho no job; memória e criação de processo recusadas no limite; CPU medida 23,8% sob teto de 25% |

Em D01, a análise inicial contou 8 catálogos; o teste que compara a tabela do conversor com os schemas revelou 13 (faltavam `path`, `precinct`, `region`, `domain_data`, `domain_sev`). `data-converter` e `premium-shop-catalog` publicam classificação textual aberta e não mudaram; categorias sem schema também não.

## 3. Validação independente

- Dependências já instaladas, verificadas antes de executar: 5/5 wheels conforme o lock e 0 arquivos divergentes do `RECORD`; 14/14 hashes da evidência original inalterados. Nada foi instalado.
- 19/19 schemas no metaschema; 1.237/1.237 restrições com caso negativo; 22/22 ramos `oneOf` com positivo e negativo.
- **11/11 sobreposições efetivas no documento inteiro** (8 no harness, 3 no complemento); 11/11 pontos `oneOf` com caso verificado de zero ramos.
- 1.809 casos originais e 3 complementares reexecutados; 1.848 casos novos, idênticos em duas execuções.
- **Divergências sem explicação: 0.** Restam 52 em que o REA rejeita e a biblioteca aceita: 44 de quebra de linha final (D05) e 8 de valor não finito (D06). Vereditos da biblioteca inalterados.

Os ajustes do harness foram feitos em cópia privada; o original não mudou. Os 9 casos de texto, que casavam com dois ramos, deram lugar a casos com zero ramos conferido; as duas sobreposições internas (`fields`) passaram a ser inseridas em documento válido.

## 4. Testes e preservação de hashes

- Suíte: 185 testes, 0 falhas, 0 erros, 4 ignorados (antes: 166, 4 ignorados). Novo `test_tk13.py`, 19 testes.
- Fixtures sintéticas de quatro testes de `test_tk03.py` passaram de `EXPERIMENTAL` para `PARTIAL`, porque exercitavam saída que o schema nunca admitiu; os testes negativos agora conferem o motivo da rejeição.
- Antes de qualquer alteração foram registrados os hashes das saídas de todos os produtores e as entradas de 31 conversões. Depois: 27 conversões byte a byte iguais e 4 recusadas por D01. Com o bloqueio D01 desligado só em memória, essas 4 reproduzem os hashes anteriores.
- Saídas dos demais produtores: iguais, exceto 1 de 28 relatórios do `ResourceValidator`, causada pela troca da classificação na fixture; a entrada antiga ainda reproduz o hash antigo.

## 5. Recursos

Perfil Econômico: CPU 25%, 512 MiB, 900 s. Uma execução por vez. Limite de processos declarado por execução: 1 ou 2 nos testes de isolamento e verificações isoladas, 7 no teste de CPU e 8 na suíte, no harness e nos snapshots (testes criam subprocessos). Picos: suíte 141 MiB, harness 51 MiB, replay 66 MiB; suíte em cerca de 70 s. O contador de pico do job inclui pedidos de memória recusados, por isso os testes de limite registram mais de 512 MiB.

## 6. Ressalvas

1. **TK-01:** quando executado a partir de um venv, `sys.executable` é um redirecionador e o interpretador real do worker fica fora do job. Com o interpretador base (runtime suportado) os workers ficam contidos. O coordenador não foi alterado; corrigir exige autorização específica.
2. As leituras internas do coordenador continuam permissivas; `canonical` já rejeita não finito antes de gravar, portanto não se comprovou necessidade de alterá-lo.
3. As saídas privadas reais não foram reverificadas; o extrator de elements passa a falhar em float não finito, caso não observado em dados reais por este lote.
4. O comportamento do conversor e do extrator mudou sem incremento de versão, para não alterar o hash de saídas válidas.
5. A equivalência com JSON Schema cobre o subconjunto de palavras-chave usado pelos 19 schemas; palavra-chave desconhecida falha explicitamente.

## 7. O que não muda

Schemas, inventário (`60.354`), fórmulas (`111`) e `V01..V10`. Nenhuma etapa é promovida; o TK-03 segue `PARTIAL`. Conforme a [GOV-005](../governance/GOV-005.md), reutilizou-se o interpretador existente; `jsonschema` continua apenas como oráculo privado.

## 8. Evidências privadas (SHA-256, não publicadas)

```text
c8ae60150a358f6333d3d48260b7ee183f2b17f343d7fd9401d104ea77dbe36b guard_r1.py
fd56c895fd6511d52a50365c26d026a82287f13540202d60bb0b730c47362991 harness_r1.py
8eb9d35a6f8090d6a3c384907cacd87953227fb7bbd470eca266db5a0b808188 verify_r1.py
cf247778a067cddf24fb093719349a782633cfcabc52fcd8be49490193ab74d3 check_deps.py
fa0a61cbffd3bf0f75d602568ad77149e15064330233225610054e984f5f61b2 snapshot.py
32c4f51f403346f5f21d78d7361c15f4832d3bd2f5ae48859c7184b761055681 baseline-a.json
8f8cd1558e39f4df7f9c1e1765349ea8f34799dbcf0ea4d2f09798a169000bd0 after.json
57de479db068a0bd0e1583f6788289f510783415871be7c234395e8919347d29 run-a/results.json
66bbd9878ea93c1cdf4ae74bd6c2998fa908d682da56ee7e38779bb776422e63 run-a/cases.jsonl
72526269a0e3ec2997be857150e775825ebe0ec5f84fb197264e1aa1e104bacf run-a/verify.json
```

O checkpoint completo, com todas as dependências e o commit, fica no laboratório privado.

## Errata anexada pelo LOTE-034-R2 (17/12/2026)

O texto acima é preservado como registrado. Correções e esclarecimentos:

1. **Seção 3, "Restam 52":** são 52 em cada conjunto, não 52 no total. No replay de 1.812 casos (1.809 originais e 3 complementares) houve 1.760 concordâncias e 52 divergências (44 D05 e 8 D06). Nos 1.848 casos novos, outro conjunto, houve também 52 divergências (44 D05 e 8 D06).
2. **Seção 6, ressalva 1:** resolvida no [LOTE-034-R2](LOT-034-R2-CONSOLIDATION.md).
3. **Seção 6, ressalva 4:** as versões foram incrementadas no LOTE-034-R2.
4. **Seção 8:** omitiu o script privado `explain_diff.py`, que consta no checkpoint (`6209e8c13e7b675f12ffc17703bffe5d55c26c4fdc7d607c4e9301e7c1a0925f`). Sua criação está documentada no R2.
5. **Checkpoint privado:** a entrada `*CHECKPOINT-SHA256.txt` usa caminho relativo ambíguo; refere-se ao checkpoint da pasta do LOTE-034, não ao próprio arquivo.
