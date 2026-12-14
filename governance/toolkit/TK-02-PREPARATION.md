# TK-02 — Preparação do Resource Validator

**Estado histórico:** `PLANNED / NOT_AUTHORIZED_TO_IMPLEMENT`.

**Atualização de implementação:** `VALIDATED / SYNTHETIC_ONLY` (TK-02 local). A autorização posterior aprovou a política progressiva, a matriz de 16 categorias e fontes exclusivamente sintéticas. Os limites de fidelidade por conversor/categoria e qualquer fonte não sintética permanecem pendentes.

TK-02 validará recursos e representações intermediárias pelo contrato TK-00 e executará como trabalho do Batch Processor TK-01. Esta preparação não implementa validador, não processa fontes originais e não autoriza TK-03 ou etapas posteriores.

## Integração planejada

| Componente | Papel de TK-02 |
|---|---|
| TK-00 | manifestos 0.x, IR, procedência, classificações, hashes e informações desconhecidas |
| TK-01 | fila, limites efetivos, cache, checkpoints, isolamento de falhas e relatórios atômicos |
| Validador | módulo declarando formatos, níveis V01–V10, resultado estruturado, divergências e limitações |

## Níveis de validação

| Nível | Aplicável com fixtures sintéticas | Depende de conversor especializado ou PW Reference |
|---|---|---|
| V01 integridade | sim: hashes, tamanho, JSON e corrupção | não |
| V02 estrutural | sim: schema, tipos, limites e campos obrigatórios | formatos binários específicos |
| V03 referencial | sim: IDs e relações sintéticas | catálogos completos de referência |
| V04 semântica | parcial: enums e unidades declaradas | interpretação de formatos e regras originais |
| V05 matemática | sim: vetores e fórmulas já comprovadas | dados/fórmulas ainda parciais |
| V06 funcional | parcial: comportamento do validador | comportamento do jogo/PW Reference |
| V07 visual | não | conversores gráficos e PW Reference |
| V08 dinâmica | não | sessões dinâmicas/S2/S3 autorizadas futuramente |
| V09 comparativa | parcial: baselines sintéticos | comparação com PW Reference |
| V10 regressão | sim: fixtures e manifestos versionados | baselines especializados quando disponíveis |

## Arquitetura proposta

1. Receber IR/manifesto com procedência e classificação sem modificar a fonte.
2. Selecionar níveis aplicáveis à categoria, ao schema e à evidência disponível.
3. Produzir relatório versionado com resultado por regra: `VALIDATED`, `PARTIAL`, `UNVERIFIED` ou `BLOCKED`.
4. Preservar campos desconhecidos, divergências e limitações; nunca preencher valores ausentes por inferência.
5. Usar o cache de TK-01 somente se fonte, configuração, regra, contrato e schema permanecerem compatíveis.
6. Tratar falhas por recurso sem invalidar resultados independentes.

## Critérios de entrada

- TK-00 e TK-01 revisados.
- Fixtures sintéticas, schemas e vetores de teste autorizados.
- Política de severidade inicial documentada para resultados estruturais e de integridade.

## Decisões humanas realmente pendentes

1. Limiar de bloqueio por categoria para V04–V09, pois depende da finalidade e do risco dos dados originais.
2. Autorização independente para qualquer fonte não sintética e para os formatos específicos que deverão compor a primeira matriz de validação.

Nenhuma dessas decisões bloqueia a futura implementação sintética inicial de V01, V02, V03, V05 e V10, mas ambas bloqueiam alegações de fidelidade ao Perfect World original.
