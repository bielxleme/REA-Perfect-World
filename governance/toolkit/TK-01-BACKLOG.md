# TK-01 — Backlog (LOTE-034-R3)

**Estado:** `PENDING`. Nenhum item foi implementado no R3. **Fonte:** SRC-039; lista definida na revisão do R2 (feita no ChatGPT) e informada pelo proprietário em 17/12/2026. Impacto e critérios abaixo são a redação deste lote, a partir de inspeção estática do código. Registro não é autorização para implementar.

## P05 — Conversor aceita booleanos em determinados campos inteiros

- **Onde:** `toolkit/conversion/data_converter.py`, em verificações `isinstance(valor, int)` que não excluem `bool`, entre elas experiência, campos escalares e argumentos de adicionais, `unknown_words` e identificadores de referência.
- **Impacto:** em Python `True` é um `int`; um booleano pode ser aceito como número e passar para o documento convertido, contra o contrato, que rejeita booleano onde pede inteiro.
- **Resolver quando:** todas as verificações de inteiro estiverem inventariadas contra os contratos; booleanos forem rejeitados, com teste por campo; D03=C for preservado (inteiro matemático como `1.0` segue aceito na camada JSON Schema, sem conversão silenciosa nem mudança de hash); as restrições binárias (inteiro real, faixas) permanecerem; a versão do conversor for incrementada.

## P06 — Divergência entre CLI e manifesto do TK-01

- **Onde:** lista `artifacts` de `toolkit/TK01-MANIFEST.json`. `interfaces/cli.py` já divergia antes do R2. `batch/processor.py`, `tests/test_tk01_control.py` e `TK01-IMPLEMENTATION.md` também não conferem mais com essa lista, por causa de lotes posteriores.
- **Impacto:** a lista não serve para conferir a integridade do estado atual; os comandos e opções da CLI podem não corresponder ao que o manifesto descreve.
- **Resolver quando:** cada divergência tiver origem identificada (commit e lote); CLI e manifesto forem reconciliados em um bloco novo, sem reescrever as entradas históricas; uma verificação automática acusar nova divergência.

## P07 — Leituras internas do coordenador permanecem permissivas

- **Onde:** `toolkit/batch/processor.py`: especificação de tarefa lida do SQLite, arquivo de controle, resposta e partida do worker, especificação lida pelo worker e erro extraído da saída.
- **Impacto:** campos ausentes, extras ou de tipo errado podem ser aceitos ou gerar exceção fora do tratamento previsto; alteração no workspace privado pode não ser detectada na leitura.
- **Resolver quando:** cada leitura tiver contrato explícito e for validada conforme ele; entrada inválida produzir estado `FAILED` ou `BLOCKED` com diagnóstico sanitizado; houver teste negativo por leitura; dados já gravados por versões anteriores tiverem tratamento definido.

## Outras limitações conhecidas (fora do backlog acima)

Estão nas ressalvas do [LOTE-034-R3](../../history/LOT-034-R3-CONSOLIDATION.md#6-ressalvas) e nos registros dos lotes anteriores.

## LOTE-035

P05–P07 não são bloqueadores gerais do jogo ([D35-07](../../decisions/LOT-035-DECISIONS.md)). Eles bloqueiam somente o uso do TK-01 em processamento real, que continua sem autorização.
