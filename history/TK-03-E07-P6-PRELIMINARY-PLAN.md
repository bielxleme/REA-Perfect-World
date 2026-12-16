# TK-03-E07-P6 — Relações externas, encoding e semântica de execução das políticas de IA

**Estado:** `PLANNED / NOT_AUTHORIZED_TO_IMPLEMENT`.

## Escopo preliminar condicionado (sem autorização atual)

Após a validação estrutural e binária privada de `E07-P0..P5` (`PARTIAL / PRIVATE_STRUCTURAL_AIPOLICY_EXTRACTION_AND_CONVERSION_VALIDATED`), permanecem fora de escopo até autorização específica e allow-list por SHA-256:

1. **Resolução de referências externas (`references.state = "NOT_DECODED"`):**
   - vínculo entre `AIPOLICY_POLICY.uID` e `MONSTER_ESSENCE` (`id_strategy`) em `elements.data`;
   - vínculo entre `O_USE_SKILL.uSkill` / `uLevel` e habilidades do servidor (`libskill.so` / `ElementSkill`);
   - vínculo entre `O_ACTIVE_CONTROLLER.uID` e controladores de `npcgen.data` (`NPCGENFILECTRL8`).
2. **Encoding e unidades não comprovadas:**
   - encoding textual de `CTriggerData.szName[128]` e `O_TALK_TEXT.szData` (`encoding = UNKNOWN`);
   - unidades de `O_CREATE_TIMER` (`uPeriod`, `uCounter`), ticks do servidor e semântica de `O_ATTACK_TYPE.uType`.
3. **Semântica funcional em runtime (`V05..V09`):** `NOT_TESTED`.

## Restrições obrigatórias

- Não resolver referências externas por igualdade numérica de IDs.
- Não abrir fontes privadas, binários ou IRs anteriores sem autorização explícita.
- Não implementar máquina de execução de IA no jogo com base neste plano preliminar.
