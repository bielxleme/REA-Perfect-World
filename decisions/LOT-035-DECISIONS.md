# LOTE-035 — Decisões D35-01 a D35-07

**Estado:** `APPROVED` (decisão explícita do proprietário, 17/12/2026, `SRC-040`). As decisões foram propostas na revisão do LOTE-035 feita fora do repositório; o texto aprovado foi informado pelo proprietário nesta conversa e está reproduzido abaixo sem reconstrução.
**Não é:** autorização de implementação, extração, P6, processamento real pelo TK-01 ou execução de ferramentas externas. Não cria `DEC-033+`.
**Emendas:** [DEC-026](DEC-026.md) e [DEC-027](DEC-027.md) (adendos LOTE-035), [critérios do TK-03](../governance/toolkit/TK-03-CLOSURE-CRITERIA.md), [roadmap e gates](../governance/roadmap/ROADMAP-AND-GATES.md).

| ID | Decisão aprovada | Impacto | Emenda |
|---|---|---|---|
| D35-01 | `0.0.1` como demonstração jogável e `0.1.0` como primeira versão jogável oficial. | `0.0.1` deixa de ser descrita só como "fundação técnica"; mantém os seis comportamentos aprovados no LOTE-009. | DEC-027 |
| D35-02 | Desenvolvimento paralelo de componentes experimentais com dados sintéticos, preservando os gates obrigatórios de integração e aprovação. | Cria a Frente B (experimental). Nada dela integra dados do PW nem conta como `0.0.1` antes do `GATE-001`. | DEC-026, DEC-027 |
| D35-03 | `PW Reference` inicial limitado a uma região, uma classe, uma criatura, uma habilidade e um equipamento. | Reduz o recorte submetido ao `GATE-001`; a expansão progressiva (etapa 6 da DEC-026) é preservada. | DEC-026 |
| D35-04 | Classificação dos TK-AC essenciais, mediante conferência dos critérios oficiais. | Define a lista que o C6 deixava pendente (abaixo). | TK-03-CLOSURE-CRITERIA |
| D35-05 | Avaliação isolada de ferramentas externas, sem incorporar código GPL ao REA. | Complementa a GOV-005; avaliar não autoriza executar neste lote. | GOV-005 (aplicação) |
| D35-06 | Adiamentos propostos aprovados, preservando o escopo final. | Registro C2 abaixo; o TK-03 segue `PARTIAL`. | TK-03-CLOSURE-CRITERIA, DEC-027 |
| D35-07 | Priorizar a rota direta controlada quando segura. O TK-01 permanece sem autorização para processamento real; P05–P07 não são bloqueadores gerais do jogo. | A Frente A não espera o TK-01; P05–P07 seguem no [backlog](../governance/toolkit/TK-01-BACKLOG.md). | DEC-026 |

## D35-04 — TK-AC essenciais

**Aprovado pelo proprietário.** Essenciais, sem ressalva que substitua o cumprimento: `TK-AC-01`, `02`, `03`, `04`, `05`, `10`, `11`, `12`, `14`, `15`. Admitem ressalva expressamente aprovada pelo proprietário: `TK-AC-06`, `07`, `08`, `09`, `13`.

### Conferência com os critérios oficiais ([ROADMAP-ACCEPTANCE](../governance/toolkit/ROADMAP-ACCEPTANCE.md))

O significado oficial de cada critério **não foi alterado**. A redação do proprietário é registrada como forma de verificação. Onde ela vai além do critério oficial, a divergência fica `PENDING` até o proprietário confirmar.

| Critério oficial | Verificação aprovada (proprietário) | Conferência |
|---|---|---|
| 01 contratos/schemas versionados | todo formato usado tem contrato versionado, validado por biblioteca independente | **Divergência:** a validação independente é o C8, que admite adiamento aprovado. Como essencial em AC01, ela deixa de ser adiável para os formatos usados. `PENDING` |
| 02 testes aprovados + 15 ausência de regressões | suíte completa com zero falhas na revisão de encerramento | Compatível. Observação: a suíte atual tem `4 SKIP`; falta definir se SKIP é aceito. `PENDING` |
| 03 determinismo aplicável | duas execuções da mesma fonte geram hashes idênticos | Compatível |
| 04 fontes preservadas | hash da fonte igual antes e depois | Compatível; mantém as recusas de raiz sobreposta/travessia já verificadas |
| 05 procedência/hash | todo registro tem fonte, hash e posição | **Divergência:** a "posição" por registro é nova; a verificação atual é por envelope IR. `PENDING` |
| 10 limites | execução real dentro do perfil Econômico, medida | Compatível no significado, mas depende de processamento real, ainda não autorizado (D35-07). Até lá, o AC10 não pode ser cumprido e impede o encerramento do TK-03 |
| 11 desconhecidos preservados | reconstrução da fonte sem diferença de bytes ou cobertura declarada | **Divergência:** a redação corresponde ao C3 (reconstrução). O critério oficial é a preservação de campos desconhecidos na IR. A preservação permite a reconstrução, mas não é o mesmo requisito. `PENDING` |
| 12 erros adequados | entrada inválida rejeitada, com teste negativo | Compatível |
| 14 independência de IA generativa | funcionamento sem IA generativa | Compatível |
| 06–09, 13 | ressalva admitida | Compatível com os nomes oficiais (06 Batch Processor/rota em lote, 07 Resource Validator, 08 incremento, 09 cancelamento/recuperação/retomada, 13 documentação) |

## D35-06 — Adiamentos (registro C2 / GOV-004)

**Aprovados pelo proprietário.** Adiar não exclui funcionalidade. O escopo final das DEC-001–DEC-032 é preservado, e cada item volta quando houver consumidor no caminho crítico.

| Item adiado | Justificativa aprovada | Relação |
|---|---|---|
| `gshop` (E05) e leilão (`auctionid.txt`) | monetização não é requisito inicial | DEC-027 já exclui monetização da `0.1.0`; E05-P6 continua planejado, não executado |
| Territórios (E12), construção (DEC-032) e voo/água | fora do recorte inicial | Ver divergência abaixo |
| Áudio, GFX e modelos originais | não bloqueiam as regras; o cliente começa com marcadores | TK-06/TK-08/TK-10 adiados; LAB-007 L07-04 preservado |
| Mapas de outras instâncias (`a*`/`b*`, `airmap`/`watermap` etc.) e arquivos auxiliares | sem consumidor no marco inicial | Item 3 do [TK-03-NEXT-LOTS](../governance/toolkit/TK-03-NEXT-LOTS.md) passa de "nenhuma adiada" para adiadas com justificativa |
| Toolkit TK-05 a TK-12 completo | desenvolver somente os módulos exigidos pelo caminho crítico | [ROADMAP-ACCEPTANCE](../governance/toolkit/ROADMAP-ACCEPTANCE.md) |

**Divergência a confirmar (`PENDING`):** o vertical slice da DEC-027 (quantidades `PROPOSED`) inclui "movimentação terrestre/voo/natação". O adiamento vale para o `PW Reference` inicial e para a `0.0.1`. Se também vale para a `0.1.0`, o proprietário precisa confirmar.

## Preservado

DEC-026/027 originais e adendos anteriores; sequência LOTE-009 com `GATE-001/002/003`; TK-03 `PARTIAL`; TK-01 sem processamento real; GOV-004/GOV-005; inventário `60.354`; `111` fórmulas.
