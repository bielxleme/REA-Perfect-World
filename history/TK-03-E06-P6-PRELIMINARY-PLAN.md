# TK-03-E06-P6 — Relações externas, unidades e semântica de runtime do NPCGen

**Estado:** `PLANNED / NOT_AUTHORIZED_TO_IMPLEMENT`.

## Escopo preliminar condicionado (sem autorização atual)

Após a validação estrutural e binária privada de `E06-P1..P5` (`PARTIAL / PRIVATE_STRUCTURAL_NPCGEN_EXTRACTION_AND_CONVERSION_VALIDATED`), permanecem explícitas e fora do escopo atual as seguintes lacunas que só poderão ser investigadas mediante autorização específica, allow-list exata de fontes e evidência verificável do código consumidor:

1. **Resolução de referências externas (`references.state = "NOT_DECODED"`):**
   - `NPCGENFILEAIGEN.dwID` e o mapeamento `MONSTER_TYPE ↔ MONSTER_ESSENCE` / listas de NPCs em `elements.data`;
   - `NPCGENFILERES.idTemplate` contra templates de recursos coletáveis;
   - `NPCGENFILEDYNOBJ10.dwDynObjID` contra tabelas/modelos de objetos dinâmicos;
   - `NPCGENFILEAIGEN.iPathID` contra rotas de patrulha (`path.sev`);
   - vínculos cruzados internos e externos de controladores (`idCtrl` / `idController` ↔ `NPCGENFILECTRL8.id` / `iControllerID`).
2. **Semântica, unidades e encoding não comprovados:**
   - encoding textual de `NPCGENFILECTRL8.szName[128]` (mantido como `UNKNOWN`);
   - unidades temporais (`dwRefresh`, `iLifeTime`, `iDeadTime`, `dwRefreshTime`, `iWaitTime`, `iStopTime`, `iActiveTimeRange`), convenção de calendário (`ActiveTime` / `StopTime`), quantização angular (`dir[2]`, `rad`) e fator de escala (`scale`);
   - eventual papel em ferramentas originais dos campos descartados por `CNPCGenMan::Load` (`bInitGen`, `bValidOnce`, `dwGenID`).
3. **Serialização semântica futura (Mecanismo C) e semântica funcional (`V05..V09`):**
   - permanecem `NOT_PROVEN` / `NOT_TESTED`.

## Restrições obrigatórias

- Não resolver referências externas por igualdade numérica de IDs ou coincidência estatística.
- Não abrir `gs`, `elements.data`, `path.sev`, Ghidra, VMs, VMDKs ou IRs privadas anteriores sem autorização explícita e allow-list por SHA-256.
- Não implementar lógica funcional de spawns no jogo nem iniciar `E06-P6` com base neste documento preliminar.
