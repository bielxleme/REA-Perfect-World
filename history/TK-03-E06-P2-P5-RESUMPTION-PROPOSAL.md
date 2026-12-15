# Proposta Condicionada de Atualização e Retomada — `TK-03-E06` (`E06-P2..P5`)

**Status:** `PLANNED / NOT_AUTHORIZED_TO_IMPLEMENT`
**Pré-requisito concluído:** `TK-03-E06-R1-V` com veredito **`PASS_EXACT_EOF`** (`37.597` segmentos totais, `37.596` registros estruturais, cobertura `100,0%`, `0` bytes residuais, `A == B`, reconstrução segmento-a-segmento byte-a-byte `100%` idêntica em `2.217.119` B).
**Classificação após LOTE-023:** `TK-03-E06 / READY_FOR_P2_REVALIDATION` (preservando historicamente a classificação anterior `TK-03-E06 / BLOCKED / INDIVIDUAL_SEGMENTATION_UNVERIFIED`, cujo bloqueio de segmentação foi resolvido por `R1-V`; `E06` **não** é classificado como concluído e `P2..P5` permanecem não autorizadas).

---

## 1. Fonte Privada Única, Destino Privado e Perfil Econômico
- **Fonte privada única autorizada (somente-leitura, a confirmar na autorização de execução):** cópia privada validada de `/PWServer/gamed/config/world/npcgen.data` (`2.217.119` bytes, `version = 10`, SHA-256 `4217fc2e3a584dddfa1eedeb66b89ba32bb6d4d16c74176ddf8b5fc7243670c4`), com validação prévia e posterior de arquivo regular, ausência de symlinks/junctions/reparse points, tamanho e SHA-256; caminho privado do host omitido do Git.
- **Destino privado exclusivo para saídas brutas/intermediárias:** diretório privado fora do repositório Git (ex.: `D:\REA-PW-Lab\evidence\tk03-e06-p2-p5\`), vedada a exportação de bytes proprietários, strings ou IR privada ao repositório público.
- **Perfil Econômico obrigatório:** `1` agente, execução sequencial (sem subagentes e sem paralelismo), controle nativo via `toolkit.batch.processor.WindowsJob` (`25%` CPU, `512 MiB` RAM agregados, `TerminateJobObject`), guarda preventiva de memória do host (`>= 2 GiB` para iniciar, interrupção se `< 1 GiB`) e timeout máximo de `15` minutos (`900 s`) por operação.

---

## 2. Adaptação Futura do Extrator Oficial e Preservação Estrutural
Quando expressamente autorizada, a atualização controlada de `toolkit/extraction/npcgen.py`, `toolkit/schemas/npcgen-catalog-0.1.json`, `toolkit/conversion/data_converter.py` e `toolkit/tests/test_tk06.py` deverá garantir:
1. **Compatibilidade estrita com a especificação `v10` validada em `R1-B05` / `R1-V`:**
   - Cabeçalho `20` B (`dwVersion = 10`, `iNumAIGen`, `iNumResArea`, `iNumDynObj`, `iNumNPCCtrl`);
   - Região 1: `NPCGENFILEAREA7` (`71` B) + `iNumGen × NPCGENFILEAIGEN` (`60` B);
   - Região 2: `NPCGENFILERESAREA7` (`42` B) + `iNumRes × NPCGENFILERES` (`20` B);
   - Região 3: `iNumDynObj × NPCGENFILEDYNOBJ10` (`24` B);
   - Região 4: `iNumNPCCtrl × NPCGENFILECTRL8` (`199` B);
   - Rejeição obrigatória de `dwVersion != 10`, contadores negativos ou excessivos, truncamentos, extrapolação de limites, gaps, overlaps e `residual_bytes != 0`.
2. **Hierarquia pai-filho e identificadores determinísticos:**
   - Atribuir `deterministic_index` / `source_index` sequencial determinístico (`0..37.596`) para todos os `37.597` segmentos;
   - Preservar vínculos `parent_index` e `child_local_index` entre `NPCGENFILEAREA7` → `NPCGENFILEAIGEN` e `NPCGENFILERESAREA7` → `NPCGENFILERES`.
3. **Preservação integral de campos opacos e representações binárias:**
   - Preservar os bytes brutos e valores dos campos descartados em RAM pelo servidor (`bInitGen`, `bValidOnce`, `dwGenID` em `AREA7`/`RESAREA7`);
   - Preservar `szName[128]` sem re-encoding forçado (mantendo `encoding = UNKNOWN`), flags em byte bruto sem coerção booleana silenciosa e padrões binários IEEE-754 `float32` sem normalização;
   - Manter `references.state == "NOT_DECODED"` para todos os vínculos externos (`dwID`, `idTemplate`, `dwDynObjID`, `iPathID`, `idCtrl`) e `MONSTER_TYPE ↔ MONSTER_ESSENCE`, proibindo resolução por igualdade numérica de IDs.

---

## 3. Escopo Faseado Proposto (`P2` → `P3` → `P4` → `P5`)
1. **Revalidação de `P2`:** revalidar integridade da fonte única (`2.217.119` B, SHA-256 `4217fc2e...`), cabeçalho de `20` B e assinatura do extrator atualizado em `WindowsJob`.
2. **Piloto limitado `P3`:** executar extração e conversão controlada sobre amostra determinística limitada cobrindo todas as 4 regiões (incluindo áreas com `0` filhos e múltiplos filhos), validando determinismo e schema no destino privado.
3. **Execução independente `P4`:** repetir a extração/conversão do piloto de forma independente (verificação cruzada e comparação canônica SHA-256 sem divergências).
4. **Expansão condicionada `P5`:** somente após aprovação de `P3` e `P4`, expandir para a totalidade dos `37.597` segmentos (`37.596` registros estruturais após o cabeçalho), exigindo **reconstrução binária** segmento-a-segmento de `2.217.119` bytes com `0` diferenças e SHA-256 `4217fc2e...` (distinguindo reconstrução estrutural por segmentos de futura serialização a partir de IR semântica).
5. **Regras de contabilização sem duplicidade:** manter o inventário privado acumulado em `9.556` durante `P2..P4` e definir explicitamente na autorização de `P5` o critério único de contabilização (sem duplicar registros entre `P3`/`P4`/`P5` e sem recontar os agregados de cabeçalho `12.972`/`2.237`).

---

## 4. Critérios de Interrupção, Validações e Restrições
- **Critérios de interrupção imediata:** divergência de tamanho ou SHA-256, detecção de symlink/reparse point, `dwVersion != 10`, contador negativo ou incompatível, gap/overlap, `residual_bytes != 0`, divergência entre `P3` e `P4`, falha na reconstrução binária, falha de `WindowsJob`, RAM livre do host `< 1 GiB` ou timeout (`900 s`).
- **Validações e regressões aplicáveis:** após aprovação e implementação futura, executar suíte completa `python -m unittest discover -s toolkit/tests`, `node tools/documentation/validate-docs.mjs`, `node tools/documentation/test-formulas.mjs`, validação JSON/schemas, sintaxe Python, `git diff --check` e varredura de privacidade (sem modificar testes para forçar aprovação).
- **Restrições permanentes até autorização explícita:** nenhuma alteração em `toolkit/extraction/npcgen.py`, conversores, schemas, testes oficiais, fórmulas (`111`) ou inventário (`9.556`) está autorizada agora; `E05-P6`, `E06-P6`, `R1-C`, `R1-D` e `LOTE-024` permanecem fora de escopo.
