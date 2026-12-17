# TK-03 — Dependências P6 e próximos lotes

**Estado:** `PLANNED / NOT_AUTHORIZED_TO_IMPLEMENT`. Os lotes abaixo não têm numeração oficial; ela é atribuída na autorização.

## 1. Dependências P6 após E01–E12

"Disponível" significa extração estrutural privada concluída; não significa referência resolvida.

| P6 planejado | Entradas | Situação da dependência |
|---|---|---|
| E05 | Referências de produto do catálogo | Destino não comprovado nos planos. |
| E06 | E04 (criaturas), listas de `elements`, E10 (`path.sev`) | Disponíveis em parte; demais listas não extraídas. |
| E07 | E04, E06 (controladores), habilidades em `gs` | E04/E06 disponíveis; habilidades não extraídas. |
| E08 | Namespaces de E01–E07 | Disponíveis estruturalmente; `SRV-13` `PARTIAL`. |
| E10 | E06 (`iPathID`) e E10 | Disponíveis; consumidor não inspecionado. Está contido no item `iPathID` do E06-P6. |
| E11 | E12 (`domain.data`/`domain.sev`), E06, E10 | Decodificação estrutural feita no E12 (layout empírico); consumidores não inspecionados. |

E02 e E04 têm apenas backlog de referências; E01, E03, E09 e E12 não têm plano P6.

## 2. Próximos lotes

1. **Pesquisa centralizada de ferramentas** (exige autorização de pesquisa externa): todos os formatos, com pesquisa retrospectiva de E01–E12 e dos pendentes, com a avaliação da [GOV-005](../GOV-005.md).
2. **Preparação da validação independente de schemas:** escolher biblioteca candidata (pela GOV-005), inventariar os schemas e o dialeto usado e definir casos positivos e negativos. Instalação e execução exigem autorização.
3. **Inventário e priorização das fontes restantes:** a partir do [LAB-005F](../labs/LAB-005F/LAB-005F-relatorio.md): `ExtDataID.dat`, `task_npc.data`, `dyn_tasks.data`, `world_targets.sev`, `rare_item.conf`, `global_api.lua`, `auctionid.txt`, `filters`, `clsconfig`, mapas das instâncias `a*`/`b*`, `airmap`/`map`/`movemap`/`watermap` e listas restantes de `elements.data`. Nenhuma está dispensada nem adiada. Registrar importância, prioridade e dependências de cada fonte.
4. **Integrações P6 agrupadas:** (a) E10 + E06 + E07; (b) E11; (c) E05 com os backlogs E02/E04; (d) E08. Uma inspeção estática por grupo. Para o C5, avaliar também E01, E02, E03, E04, E09 e E12, sem plano P6.

**LOTE-033:** o item 1 foi executado como levantamento ([matriz](TK-03-TOOL-MATRIX.md)); o item 2 é o LOTE-034, ainda não autorizado.

**LOTE-034:** o item 2 foi executado com ressalvas ([registro](../../history/LOT-034-CONSOLIDATION.md)); a correção proposta é o [LOTE-034-R1](TK-03-LOT-034-R1-PLAN.md), não autorizado.

**LOTE-034-R2:** autorizado e executado com ressalvas ([registro](../../history/LOT-034-R2-CONSOLIDATION.md)); resolve a contenção dos workers do TK-01 que a linha do R1 abaixo dava como pendente.

**LOTE-034-R1:** autorizado e executado com ressalvas ([registro](../../history/LOT-034-R1-CONSOLIDATION.md)). Pendente de autorização própria: contenção dos workers do TK-01 quando executado a partir de um venv.

Ordem recomendada: 1 → 2 → 3 → extrações priorizadas → 4.

**LOTE-035:** a ordem acima é subordinada ao [roadmap do jogo](../roadmap/ROADMAP-AND-GATES.md). Mapas de outras instâncias, arquivos auxiliares, `gshop` (E05), leilão e territórios (E12) foram adiados com justificativa aprovada ([D35-06](../../decisions/LOT-035-DECISIONS.md)). As demais fontes do item 3 seguem sem adiamento. P6 só onde a Frente A exigir.
