# Relatório de Execução — TK-03-E06-R1-A (Recuperação Documental e Sanitizada)

**Data:** 2026-12-15
**Classificação vigente preservada:** `TK-03-E06 / BLOCKED / INDIVIDUAL_SEGMENTATION_UNVERIFIED`
**Resultado objetivo de R1-A:** `INSUFFICIENT`
**Baseline verificada:** branch `main`, `HEAD = a201768c417fd07def24b8264dfbac889fd87400`, tag `v0.1.30-lot022`, inventário privado acumulado inalterado em `9.556` registros/valores.

---

## 1. Escopo Executado e Restrições Cumpridas
- Executado exclusivamente **`TK-03-E06-R1-A`**: investigação documental em artefatos sanitizados existentes dentro de `D:\Claude\REA-Perfect-World`.
- **Zero acesso externo:** nenhum binário, arquivo `npcgen.data` bruto, VMDK, máquina virtual, junction ou fonte privada externa ao workspace foi aberto ou lido.
- **Não executados:** `R1-B`, `R1-C`, `R1-D`, retomada da extração NPCGen (`P2–P5`), `LOTE-023`, commits, tags ou push.
- **Preservados intactos:** `PROJECT_MASTER.md` (mantido ausente como lacuna documental), fórmulas oficiais (`111`), decisões aprovadas (`DEC-028`, `DEC-029`, etc.), `toolkit/extraction/npcgen.py` e suíte de testes existente.

---

## 2. Veredito Objetivo
As evidências documentais e sanitizadas existentes no repositório **não** permitem elaborar uma especificação estrutural verificável para delimitação individual das entradas de `npcgen.data` versão `10` além do cabeçalho de `20` bytes já comprovado no `TK-03-E06`.

Portanto:
1. **Nenhuma especificação candidata de registro individual foi fabricada ou afirmada.**
2. **Nenhum critério de desbloqueio (`0/9`) foi atendido para avançar diretamente a `R1-C`.**
3. **A classificação `TK-03-E06 / BLOCKED / INDIVIDUAL_SEGMENTATION_UNVERIFIED` permanece preservada integralmente.**

---

## 3. Síntese do Catálogo de Evidências (`EV-01`..`EV-09`)
Registrado em [TK03-E06-R1-A-EVIDENCE-CATALOG.json](../toolkit/TK03-E06-R1-A-EVIDENCE-CATALOG.json), com separação estrita entre clusters independentes e repetições documentais:

- **5 clusters primários independentes (`EV-01`..`EV-05`):**
  - `EV-01` (`LAB-005F-F06` / `SRV-12`): identifica `npcgen.data` (`2.217.119 B`, `version=10`, `12.972` conjuntos de criaturas, `2.237` conjuntos de recursos, `1.157` dinâmicos, `455` controladores), confirma o binário de servidor `gs` (`135.643.138 B`, SHA-256 `812ced58a8be6f3578979421dddb6a7d8a95049a3ae0ee8ce1b79fca830e7c8e`, `ELF32` GCC `3.3.3`, `86.833` símbolos `.symtab`, `103,22 MiB` `.debug_info`) e lista classes/métodos em memória (`npc_generator` @ `0x080f38fa`, `0x080f36c4`, `0x080fa186`, `base_spawner`, `npc_spawner`, `mobs_spawner`, `group_spawner`, `boss_spawner`, `server_spawner`, `spawner_ctrl`, `crontab_t`, `entry_t`, `PlayerTaskInterface::SetMonsterController` @ `0x081ff08e`). **Não** documenta sequência `fread`, structs de arquivo, offsets em disco, sub-contadores, padding, strings ou EOF.
  - `EV-02` (`TK-03-E06` P2 probe): comprovou diretamente em `0..19` os 5 `uint32` little-endian `(10, 12972, 2237, 1157, 455)` e registrou os `2.217.099` bytes restantes (`20..2.217.118`) como `OPAQUE_NOT_INDIVIDUALLY_DELIMITED`.
  - `EV-03` (`LAB-005D`): comprova por exclusão que `elementclient-126.exe` não possui parser nem lógica de spawn de `npcgen.data`, apontando o servidor `gs` como autoridade exclusiva.
  - `EV-04` (`LAB-007` / `LOTE-010`): registra explicitamente `L07-02 / R1 / R2` e `L07-08` como `PARTIAL` com parsers semânticos individuais incompletos e spawns individuais pendentes (referenciando índice privado externo SHA-256 `73287F87...`).
  - `EV-05` (`TK-03-E04` / `LOTE-020`): confirma fronteira estrita entre Listas 37/38 (`elements.data`) e `npcgen.data`, mantendo referências como `NOT_DECODED` sem inferência por igualdade numérica de ID.
- **3 registros de referências repetidas/derivadas (`EV-06`..`EV-08`):** `PW126-CATALOGO-UNIFICADO.md` (`EV-06`, destacando que os `455` `spawner_ctrl` são distintos das `293` políticas de `aipolicy.data` e dos `8` modos `ai_policy`), `LAB-006-CONSOLIDATION-CATALOG.md` + `TK-03-PREPARATION.md` (`EV-07`), e documentos de planejamento/checkpoint do `TK-03-E06` (`EV-08`). Não contam como confirmações independentes.
- **1 contrato sintético (`EV-09`):** `DataConverter.convert` + `npcgen-catalog-0.1.json`, definindo invariantes de saída sem evidência do formato binário PW 1.2.6.

---

## 4. Lacunas Estruturais e Próximo Passo Recomendado
O detalhamento das `9` lacunas (`GAP-01`..`GAP-09`), a separação RAM vs. arquivo e a matriz de desbloqueio (`0/9`) estão em [TK03-E06-R1-A-GAPS-MATRIX.md](../toolkit/TK03-E06-R1-A-GAPS-MATRIX.md).

Diante da insuficiência documental comprovada em R1-A, foi redigida a proposta mínima não-autorizativa para a etapa estática seguinte sobre `/PWServer/gamed/gs`:
- [Proposta mínima TK-03-E06-R1-B](TK-03-E06-R1-B-PROPOSAL.md) (`PLANNED / NOT_AUTHORIZED_TO_IMPLEMENT`).
