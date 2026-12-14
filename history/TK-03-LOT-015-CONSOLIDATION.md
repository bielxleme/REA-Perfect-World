# LOTE-015 — Consolidação TK-03 inicial

**Estado:** `PARTIAL / PRIVATE_SUBSETS_CONVERTED / LIMITATIONS_PRESERVED`.

## Segurança e procedência

- P0-R1 demonstrou em fixtures sintéticas travessia, junction, symlink de arquivo/diretório, allow-list, leitura por descritor e trava agregada; a elevação foi pontual e limitada à criação de fixtures, enquanto o Toolkit executou sem elevação.
- P0-R2 autorizou somente a extração controlada dos dois seletores de `elements`; o hash da fonte antes/depois foi `bd6df71bcbff754e135694147191a9bc745826bac79f3512eae4d4f54ea94667`.
- Foram convertidos privadamente 150 valores de experiência e 8 registros de classes; comparações por ID, índice, campos conhecidos e desconhecidos foram integrais. Os resultados, extratos e valores permanecem privados.

## Níveis de validação

V01, V02 e V05: `PASS`; V03 e V10: `NOT_APPLICABLE` por ausência de referência/relacionamento declarado no subconjunto, com justificativa registrada; V04 e V06–V09: `NOT_TESTED`. Promoção: `BLOCKED`, preservando a classificação histórica `PARTIAL` e a ausência de fidelidade funcional demonstrada.

## Skips automatizados

| Skip | Motivo | Impacto |
|---|---|---|
| TK-00 redirecionamento | sessão normal não cria symlink | proteção analisada no R1 com fixture elevada e execução normal |
| TK-01 link/reparse | privilégio de symlink ausente | rejeição de paths permanece conservadora; validação complementar R1 |
| TK-03 criação local de symlink | privilégio de symlink ausente | substituída por fixture R1 criada pontualmente e testada sem elevação |
| TK-03 fixture elevada opcional | não fornecida na regressão completa | passou quando fornecida no R1; não é lacuna de execução administrativa |

## Limitações

Batch/cache/invalidação/cancelamento foram demonstrados sinteticamente. A conversão privada não usou o cache para evitar disseminar dados. Não há cobertura integral de `elements`, outras categorias, V04/V06–V09, fidelidade ao PW ou implementação de TK-04+.
