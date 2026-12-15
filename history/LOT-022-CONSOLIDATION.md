# LOTE-022 — NPCGen: checkpoint bloqueado e plano de recuperação

**Estado:** `LOCAL_CONSOLIDATED / READY_FOR_MANUAL_PUBLICATION`.

## Escopo consolidado

O lote consolida `TK-03-E06` como
`BLOCKED / INDIVIDUAL_SEGMENTATION_UNVERIFIED`. P1 foi validado com contrato,
schema, extrator, conversor e testes sintéticos. P2 confirmou, sem nova
extração, a identidade da fonte privada: 2.217.119 B, versão 10 e SHA-256
`4217fc2e3a584dddfa1eedeb66b89ba32bb6d4d16c74176ddf8b5fc7243670c4`.

O cabeçalho comprovou 12.972 conjuntos de criaturas, 2.237 de recursos, 1.157
entradas dinâmicas e 455 controladores/gatilhos. Isso não prova limites de
estruturas individuais: os bytes posteriores continuam opacos. P3–P5 não foram
iniciados, P6 permanece não autorizado e o inventário acumulado permanece em
9.556 registros/valores privados.

Nenhuma entidade, coordenada, referência, respawn, estrutura individual ou
semântica foi inferida. Relações prévias, inclusive `MONSTER_TYPE ↔
MONSTER_ESSENCE`, seguem `NOT_DECODED`.

## Evidência, privacidade e retomada

O checkpoint privado sanitizado é
`f028df3ebed5165c275a67dc0d069f4953a71b6164fb6883a2ffea14b39a19b9`.
Não foram incorporados fonte original, bytes brutos, IR privada, cache, logs,
caminhos pessoais, credenciais, binários, VMDKs, bancos ou dados pessoais.

`TK-03-E06-R1` é somente uma proposta compatível de retomada:
`PLANNED / NOT_AUTHORIZED_TO_IMPLEMENT`. O plano prioriza evidências
sanitizadas existentes; qualquer leitura de nova fonte, análise de carregador,
referência externa ou coleta dinâmica exige autorização nova e específica.

## Validações

- 98 testes: 93 `PASS`, 0 `FAIL`, 5 `SKIP` justificados por privilégios ou
  fixtures de links/junctions indisponíveis;
- 63 asserções matemáticas preservadas; 111 fórmulas oficiais e 9 expressões
  `EXPERIMENTAL` não alteradas;
- validação documental, JSON/schemas, sintaxe Python, revisão de privacidade e
  `git diff --check` aprovados.

Consulte [o relatório E06](TK-03-E06-REPORT.md), a
[matriz V01–V10](../toolkit/TK03-E06-ACCEPTANCE-MATRIX.md) e o
[plano R1](TK-03-E06-R1-PLAN.md).
