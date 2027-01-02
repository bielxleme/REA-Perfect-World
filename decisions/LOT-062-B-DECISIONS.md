# LOTE062-B — Observabilidade essencial

Fontes `SRC-205` (auditoria e plano), `SRC-206` (escopo técnico e OBS-B01–B08) e `SRC-207` (autorização), 31/12/2026. Base `f4a0b7b` (código funcional `v0.1.93-lot062`). Estado: **`AUTHORIZED`**; implementado localmente, CI integral 180/180 aprovada e CA13 concluído (`SRC-215`, 01/01/2027); **publicado** em `5ab60fc` / `v0.1.94-lot062b`, com a referência da CI promovida em 02/01/2027 (`SRC-217`, [registro](../history/LOT-062-B-VALIDATION.md#publicação-e-referência-da-ci-src-217-02012027); a publicação antes constava `PENDING`); resultados e ressalvas na [validação](../history/LOT-062-B-VALIDATION.md#aprovação-da-ci-integral-e-encerramento-src-215-01012027). Etapa intermediária entre o LOTE062 e o LOTE063 (coleta), que não muda de número nem de escopo.

## Autorizado

Módulo no cliente Godot que grava JSON Lines (`rea.obs/1`) em armazenamento local separado dos saves, marcação manual de problemas, verificador independente em Python com resumo da sessão, suíte própria e duas etapas na CI (de 178 para 180). Sem dependência nova. Core, contratos, host C#, persistência, supervisor e limites computacionais preservados.

Fora: replay, telemetria em rede, instrumentação do host e do Core, integração avançada com SimLab, supervisor e REA Studio.

## OBS-B01 a OBS-B08 (`SRC-206`)

| ID | Decisão |
| --- | --- |
| OBS-B01 | Resumo da sessão: duração, atividade, intervalos sem entrada, ações, acontecimentos, resultados, recusas, erros, marcas e cobertura comprovada; distingue informação ausente ou descartada. |
| OBS-B02 | Marcação de problemas com atalho livre, ligada ao contexto recente; sem texto digitado nem captura de tela. |
| OBS-B03 | Distinguir solicitação, resultado confirmado, recusa, resultado incerto e acontecimento observado; não inferir causalidade. |
| OBS-B04 | Distinguir ausência de entrada, pausa, falta de foco, minimização e simulação ativa; não presumir ausência física. |
| OBS-B05 | 5 MiB por sessão; 50 MiB ou 20 sessões comuns; 100 MiB para sessões com falha ou marca; reserva para erros, marcas e encerramento; perdas e saturação informadas. |
| OBS-B06 | Lista fechada de campos e valores; sem credenciais, texto digitado, caminhos pessoais, identificação da máquina, erros brutos ou dumps de save; sem transmissão. |
| OBS-B07 | Orçamentos `EXPERIMENTAL` de 2 MiB de memória e 1% do tempo de quadro; comparação ligado/desligado repetida, sem mudar limites do supervisor. |
| OBS-B08 | Falha de escrita, limite atingido ou registro desligado não afetam o jogo; o registro não é autoridade. |

## Decisões finais (`SRC-207`)

| ID | Decisão |
| --- | --- |
| D62B-01 | `F10`, configurável, marca um problema. |
| D62B-02 | Ligado por padrão ao jogar em janela. |
| D62B-03 | Armazenamento em `user://obs/`. |
| D62B-04 | Falhas do host só por mecanismo seguro que não bloqueie o IPC. |
| D62B-05 | Inatividade e contexto de 30 s, `EXPERIMENTAL`. |
| D62B-06 | Duas etapas novas na CI, total previsto de 180. |
| D62B-07 | Comparações de desempenho conforme o plano. |
| D62B-08 | Identificadores controlados ou anonimizados por sessão; a privacidade não depende só de expressão regular. |
| D62B-09 | A captura de `stderr` é adiada se exigir mudar host, supervisor ou comunicação. |
| D62B-10 | Distinguir encerramento normal, registro saturado, falha de escrita e encerramento indeterminado; sem `session.end` não há prova de queda. |
| D62B-11 | Rotação segura: protege saves, arquivos externos e sessões simultâneas, com contraprovas. |
| D62B-12 | Medir memória com as métricas disponíveis e o supervisor; resultado inconclusivo não é aprovação. |

**Aplicação de D62B-04 e D62B-09:** a captura de `stderr` foi **adiada** — exigiria ler outro canal do processo na ponte, sem documentação sobre o bloqueio. O registro guarda o código fechado da falha de conexão que o cliente já conhece.

## Correções da auditoria independente (`SRC-210`, 01/01/2027)

Autorizadas, sem mudar as decisões acima: **B01** (os descartes por fila ou catálogo de erros cheios são contados e informados), **B02** (nada é gravado em área do repositório; a rotação só remove o que reconhece como próprio), **B03** (o que `obs-godot-check` consome é coberto pela integridade dos checkpoints) e a distinção, no resumo, entre pedidos recusados e comandos recusados. Demais achados: só avaliados. Resultados na [validação](../history/LOT-062-B-VALIDATION.md#correções-da-auditoria-independente-src-210-01012027).

**Correção final (`SRC-212`, 01/01/2027):** autorizadas A2, A3 e N1; A4, N2, N3 e N4 ficam como pendências ou limitações. Resultados na [validação](../history/LOT-062-B-VALIDATION.md#correção-final-src-212-01012027).

**Fechamento técnico (`SRC-213`, 01/01/2027):** autorizados N5, a conferência dos demais contadores de `session.end` e a adequação do teste de foco aos modos com e sem janela. Resultados na [validação](../history/LOT-062-B-VALIDATION.md#fechamento-técnico-src-213-01012027).

## GOV-005

Pesquisa autorizada por `SRC-206`. Godot: o [log nativo em arquivo](https://docs.godotengine.org/en/stable/tutorials/scripting/logging.html) não tem estrutura; [`Logger`](https://docs.godotengine.org/en/4.7/classes/class_logger.html) com `OS.add_logger` intercepta erros e é reaproveitado, assim como `FileAccess`, `DirAccess`, `Time`, `Crypto` e `Performance`. Formato: [JSON Lines](https://jsonlines.org/). Não adotados: [OTLP em arquivo](https://opentelemetry.io/docs/specs/otel/protocol/file-exporter/) (em desenvolvimento, sem consumidor) e complementos de terceiros ([GodotLogger](https://godotengine.org/asset-library/asset/2022), [gologger](https://github.com/burloe/gologger)), que seriam dependência; só a listagem de busca foi lida e as licenças não foram verificadas. Parte das páginas é a `stable` (4.8); o projeto usa 4.7.2.

## Relação com OBS-01–05

Aplica [OBS-01 a OBS-04](OBSERVABILITY-DIRECTIONS.md) na alternativa do cliente (B daquele registro). OBS-05 (supervisor) continua sem autorização. A reprodução de sessões segue `EXPERIMENTAL`.
