# LOTE-041-P06 — Aceitação humana do cliente gráfico experimental `0.0.1-E`

**Estado:** `HUMAN_ACCEPTANCE_RECORDED / VERIFIED_WITH_CAVEATS`. Aprovação humana das dez etapas da validação manual P06 (roteiro: [R4, seção 8](LOT-041-R4-CONSOLIDATION.md#8-roteiro-curto-para-p06-aceitação-humana--não-executado-não-aprovado)), com duas melhorias registradas como backlog.
**Versão documental:** `v0.1.59-lot041-p06`. Base: `e63db84` (`v0.1.58-lot041-r4`, preservada, não movida).
**Fonte:** SRC-051 — relato do proprietário nesta conversa (18/12/2026) sobre a validação manual em janela, no perfil Econômico, sobre o checkpoint `e63db84`. Fora do escopo: código funcional, contenção, B6, monetização, push.

## 1. Natureza das evidências

| Tipo | O que é | O que **não** é |
|---|---|---|
| Automatizada (R4, seção 5) | CI `--reproducible` `PASS`, Godot headless com eventos sintéticos, `robustness` | aceite de jogabilidade |
| **Humana (este registro)** | o proprietário operou a janela do jogo e aprovou cada etapa | prova técnica: nenhum log final de P06-07 foi apresentado ao Chat; os números abaixo são relato do proprietário |

Operador: proprietário do projeto. Data de registro: 18/12/2026. Datas por etapa não foram fornecidas; este registro não as inventa. A preparação do banco de P06-07 foi feita nesta conversa, em 18/12/2026.

## 2. Resultado por etapa

| Etapa | Escopo relatado | Resultado | Observações |
|---|---|---|---|
| P06-01 | inicialização | **Aprovado** | — |
| P06-02 | controles e câmera | **Aprovado com ressalva** | manter WASD/setas pressionadas produz **apenas um movimento** → B-P06-01 |
| P06-03 | combate e equipamento | **Aprovado com ressalva** | o equipamento aparece no histórico, **sem representação visual** → B-P06-02 |
| P06-04 | (sem detalhe adicional) | **Aprovado** | — |
| P06-05 | (sem detalhe adicional) | **Aprovado** | — |
| P06-06 | (sem detalhe adicional) | **Aprovado** | — |
| P06-07 | conflito, substituição explícita e recuperação (F5, Shift+F5, F9, F8) | **Aprovado** | banco isolado com as revisões 1, 2 e 3 preparado em 1,1 s, pico de 29,7 MiB, zero processos residuais; teste final de recuperação aprovado pelo proprietário, **sem log final apresentado ao Chat** |
| P06-08 | repetição integral | **Aprovado** | a primeira tentativa foi interrompida pelo limite de 900 s do perfil Econômico; a repetição integral foi aprovada |
| P06-09 | encerramento | **Aprovado** | zero processos residuais; pico de 269,9 MiB no job e 20,4 MiB no supervisor |
| P06-10 | avaliação geral | **Satisfatória** | com as ressalvas desta seção |

A numeração P06-01 a P06-10 é a do proprietário; o roteiro do R4 tem oito itens, e as etapas 04 a 06 foram relatadas sem detalhe. Este registro não lhes acrescenta descrição.

## 3. Ressalvas

- O banco de P06-07 foi isolado (fora do `saves.db` habitual); o `saves.db` do usuário não foi tocado.
- A interrupção de P06-08 pelo limite de 900 s é o comportamento esperado da contenção (`contained.py`), não uma falha; o limite não foi alterado.
- A evidência de P06-07 é relato humano com métricas de preparação; não há relatório automatizado de P06.
- O cliente continua **experimental e sintético** (`0.0.1-E`, dados sintéticos): a aprovação não valida regra, dado ou comportamento do Perfect World.

## 4. Backlog (`PROPOSED`, não aprovado nem priorizado)

| ID | Origem | Melhoria |
|---|---|---|
| B-P06-01 | P06-02 | movimentação contínua: manter WASD/setas pressionadas deve repetir o movimento; hoje produz um só. Exige decisão sobre ritmo e determinismo (a autoridade continua no Core) |
| B-P06-02 | P06-03 | representação gráfica do equipamento no personagem, hoje só no histórico; a aparência segue sem afetar regras (`appearance.json`) |

## 5. Preservado

Código funcional, contratos (`rea.client 0.1.0` e `0.2.0`), contenção, Toolkit, Frente A, fórmulas, `GATE-001/002/003`, decisões e todas as tags. Sem B6, monetização, dados do PW ou push. Nenhuma suíte funcional foi reexecutada; só a validação documental.
