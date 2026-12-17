# LOTE-034-R3 — Quatro bloqueadores críticos do TK-01

**Classificação:** `IMPLEMENTED / VERIFIED_WITH_CAVEATS` (somente dados sintéticos)
**Versão documental:** `v0.1.47-lot034-r3` (base: `v0.1.46-lot034-r2`, `6810c8c434703c75f5643e40a615c7a6701b44c9`)
**Fonte:** SRC-039. **Antecedente:** [LOTE-034-R2](LOT-034-R2-CONSOLIDATION.md).

## 1. Autorização (17/12/2026, `APPROVED`)

O proprietário autorizou o lote, opção C, limitado a P01–P04, com P05–P07 registrados como backlog. Sem fontes privadas originais, instalação de dependências, extrações ou P6. **O TK-01 continua sem autorização para processamento real.**

Durante o lote, o proprietário informou a lista P05–P07 (definida na revisão do R2, feita no ChatGPT) e determinou que a soma dos limites do coordenador e da onda, caso permitisse 50% de CPU e 1 GiB, fosse tratada antes do commit, por contrariar o perfil Econômico.

## 2. Resultados

| ID | Defeito no R2 | Correção | Verificação |
|---|---|---|---|
| P01 | Se a consulta de RAM falhasse, a thread de monitoramento morria e a onda seguia sem vigilância | Leitura também antes da onda (falha gera `BLOCKED`); qualquer falha durante a onda interrompe e rejeita o resultado, inclusive o de worker que terminou bem | Falha prevista e inesperada durante a execução; consulta ilegível no início |
| P02 | O retorno de `TerminateJobObject` era ignorado | Retorno verificado; fim comprovado por handles e pela lista do job; alternativa processo a processo; sem comprovação, fecha o job, falha a tarefa e bloqueia novas ondas | Recusa simulada, processos que não podem ser encerrados, `kill` recusado e recusa de encerrar o próprio coordenador |
| P03 | O job-âncora permanente encerrava quaisquer subprocessos iniciados depois | Âncora removida; o worker nasce dentro do job da onda e o job do coordenador usa *breakaway* silencioso | Subprocesso alheio sobrevive à saída do coordenador; coordenador encerrado logo após a criação não deixa worker |
| P04 | O coordenador não era contido, e sob venv escapava de limites externos | O coordenador entra em job próprio com o teto Econômico, reconferido a cada onda; sem comprovação, `BLOCKED` | Redirecionador de venv real: coordenador no próprio job, worker nos dois jobs, limites relidos no kernel |

O worker é criado com `PROC_THREAD_ATTRIBUTE_JOB_LIST` (novo `toolkit/batch/contained_process.py`), sem a sequência suspender, atribuir e retomar do R2. A biblioteca padrão não oferece esse atributo, e nenhuma dependência foi adicionada. Antes de alterar os testes, uma sondagem privada confirmou no kernel, com interpretador base e com redirecionador de venv, onde ficam worker, neto e subprocesso alheio.

### 2.1 Teto conjunto de coordenador e worker

A primeira versão deste lote criava o job da onda como irmão do job do coordenador, cada um com 25% e 512 MiB. A medição confirmou que isso permitia o dobro do perfil: sob o runner limitado a 25%, os dois jobs irmãos usaram `11,77%` do host, contra o teto proporcional de `6,25%`. Corrigido antes do commit: o job da onda passou a ser filho do job do coordenador (o worker é criado já nos dois) e não tem taxa de CPU própria, pois em job aninhado a taxa é uma fração da do pai. No mesmo ensaio, o leiaute aninhado usou `5,87%`. O limite de memória do job externo abrange coordenador e worker, verificado por teste.

## 3. Comportamento que muda

- O processo coordenador passa a ficar em um job com o teto do perfil (Econômico: 25% de CPU e 512 MiB **no total**, coordenador e worker somados) **enquanto viver**, a partir da primeira onda, inclusive em programas que usem o toolkit como biblioteca.
- A memória do coordenador sai do mesmo orçamento: sobra menos de 512 MiB para o worker.
- Perfis maiores elevam o job externo ao seu próprio limite; ele nunca fica abaixo do Econômico, para não sufocar o coordenador.
- É necessário Windows 10 ou posterior; sem isso a onda é `BLOCKED`.

## 4. Versões e preservação

Batch Processor `0.3.0`; toolkit e `pyproject.toml` `0.2.0`. Demais componentes, contratos e schemas inalterados. A versão do processador integra a identidade do cache, portanto resultados de `0.2.0` não são reaproveitados. Validadores inalterados: as 37.782 mutações do R2 não foram repetidas. Evidências e tags anteriores preservadas.

## 5. Testes e recursos

| Execução | Resultado |
|---|---|
| Direcionados, 1ª (leiaute de jobs irmãos) | 71 testes, 1 erro em teste novo (subcasos no mesmo workspace), corrigido |
| Direcionados finais (`test_tk14`, `test_tk01`, `test_tk01_control`, `test_tk13`) | 92 testes, 0 falhas, 1 ignorado |
| Suíte completa, interpretador base | 218 testes, 0 falhas, 4 ignorados (antes: 203) |
| Suíte completa, identidade venv, processo de testes contido | 218 testes, 0 falhas, 4 ignorados |
| Validador documental e matemático | aprovados |

Runner privado: CPU 25%, job de 512 MiB, 900 s, uma execução por vez, teto de 8 processos (16 na medição de CPU); pico de 258 MiB; RAM livre mínima de 2.510 MiB.

## 6. Ressalvas

- o teto externo é um só por processo: dois processadores com perfis diferentes rodando ao mesmo tempo no mesmo processo ficariam sob o perfil da última onda aberta;
- o teto conjunto de CPU foi medido sob o runner (valores proporcionais) e não em host sem limite externo;
- as saídas privadas reais não foram reverificadas;
- o bloqueio por fim não comprovado vale para a instância do coordenador, não para outras no mesmo processo;
- uma consulta de RAM que travasse, sem retornar erro, não seria detectada;
- operações que não abrem onda (envio e consulta) não contêm o coordenador;
- o processo redirecionador do venv não entra no job; ele não executa código do toolkit;
- coordenadores que os testes iniciam pelo redirecionador ficam fora do job do runner privado, mas dentro do job do próprio toolkit;
- tudo foi verificado só com dados sintéticos, em um host Windows 11 com o Python 3.13 da Microsoft Store.

## 7. Backlog

Registrado, sem implementação, em [TK-01-BACKLOG](../governance/toolkit/TK-01-BACKLOG.md): P05 (booleanos aceitos em campos inteiros), P06 (divergência entre CLI e manifesto) e P07 (leituras internas permissivas).

## 8. O que não muda

Inventário (`60.354`), fórmulas (`111`), schemas e `V01..V10`. Nenhuma etapa é promovida; o TK-03 segue `PARTIAL`.
