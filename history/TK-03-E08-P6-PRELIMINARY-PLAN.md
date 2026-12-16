# TK-03-E08-P6 — Plano Preliminar Não Autorizativo: Resolução Seletiva de Semântica e Referências de Missões

**Estado:** `PLANNED / NOT_AUTHORIZED_TO_IMPLEMENT`  
**Aviso de governança:** Este documento registra apenas o planejamento preliminar posterior a `E08-P5` ([TK-03-E08-REPORT.md](TK-03-E08-REPORT.md)) e **não autoriza** acesso a fontes privadas, reabertura de `gs`/`libtask.so`, decodificação de textos proprietários nem implementação funcional no Game Core.

---

## 1. Escopo Futuro Condicionado (`E08-P6`)

1. **Mapeamento semântico seletivo comprovado por consumidores:** identificar, somente mediante autorização específica e comprovação em código consumidor, os offsets internos estritamente necessários de `ATaskTemplFixedData` (`534` B), `AWARD_DATA` (`75` B), `MONSTER_WANTED` (`22` B) e `ITEM_WANTED` (`13` B).
2. **Resolução referencial cruzada (`V03`):** vincular de forma tipada e auditável os namespaces já extraídos em `TK-03-E01..E07` (itens, receitas, criaturas, spawns `npcgen`, políticas `aipolicy`), mantendo `NOT_DECODED` para qualquer campo sem prova independente.
3. **Fronteira `SRV-13` (`libtask.so`):** manter separada a desserialização estrutural comprovada de `tasks.data` v55 das rotinas de execução autoritativa do servidor enquanto `SRV-13` permanecer `PARTIAL`.
4. **Proteção de textos proprietários:** qualquer tratamento futuro de strings mascaradas (`UNKNOWN_XOR_MASKED_UTF16LE`) e árvores `talk_proc` deve permanecer restrito ao ambiente privado autorizado, sem publicação de textos originais no repositório oficial.
