# Proposta Mínima de Autorização — TK-03-E06-R1-V (Validação Empírica Somente-Leitura contra `npcgen.data`)

**Status:** `TK-03-E06-R1-V / PLANNED / NOT_AUTHORIZED_TO_IMPLEMENT`
**Predecessor concluído:** `TK-03-E06-R1-B02..B06` (`9/9` lacunas `GAP-01`..`GAP-09` comprovadas estaticamente em `CNPCGenMan::Load` @ `0x081f83a4` no binário `gs`).
**Classificação vigente preservada:** `TK-03-E06 / BLOCKED / INDIVIDUAL_SEGMENTATION_UNVERIFIED`

---

## 1. Objetivo Único de R1-V
Validar empiricamente, em modo **estritamente somente-leitura**, se a especificação estrutural candidata de `npcgen.data` versão `10` ([TK03-E06-R1-B05-NPCGEN-V10-SPEC.md](../toolkit/TK03-E06-R1-B05-NPCGEN-V10-SPEC.md)) delimita todas as entradas individuais do arquivo real `npcgen.data` sem sobreposições, sem lacunas e com fechamento exato em `2.217.119` bytes (ou registrando eventuais bytes residuais caso existam).

---

## 2. Fonte Privada Única Proposta (Não Autorizada até Aprovação Explícita)
- **Fonte:** `npcgen.data` (caminho histórico `/PWServer/gamed/config/world/npcgen.data`, utilizando exclusivamente a cópia privada já autorizada anteriormente no `TK-03-E06` — sem ligar VM e sem abrir VMDK).
- **Tamanho esperado:** `2.217.119` bytes.
- **SHA-256 esperado (antes e depois):** `4217fc2e3a584dddfa1eedeb66b89ba32bb6d4d16c74176ddf8b5fc7243670c4`.

---

## 3. Escopo Estritamente Permitido em R1-V
1. Validar identidade, caminho, ausência de symlink/redirecionamento, tamanho (`2.217.119` B) e SHA-256 antes e depois.
2. Executar script validador privado somente-leitura (armazenado fora do Git, sob `D:\REA-PW-Lab\evidence\tk03-e06-r1-v\`) encapsulado em `WindowsJob` (`25%` CPU, `512 MiB` RAM, `TerminateJobObject`, guarda de RAM do host `>= 2 GiB` / interrupção `< 1 GiB`, timeout `15` min).
3. Aplicar estritamente as regras determinísticas de `CNPCGenMan::Load` para `v10`:
   - Cabeçalho `20` B (`dwVersion=10`, `12.972`, `2.237`, `1.157`, `455`);
   - Região 1 (`71` B por área + `60` B × `iNumGen_i`), contabilizando $\sum iNumGen_i$, mínimos/máximos e verificando ausência de `iNumGen_i < 0`;
   - Região 2 (`42` B por área de recurso + `20` B × `iNumRes_i`), contabilizando $\sum iNumRes_i$ e verificando ausência de `iNumRes_i < 0`;
   - Região 3 (`24` B × `1.157` = `27.768` B);
   - Região 4 (`199` B × `455` = `90.545` B), verificando distribuição de bytes/encoding de `szName[128]` sem exportar textos privados ao Git.
4. Comparar o `cursor_final` exatamente contra `2.217.119` bytes (`residual_bytes = 2.217.119 - cursor_final`) e produzir relatório sanitizado com veredito objetivo (`PASS_EXACT_EOF` ou diagnóstico de divergência).

---

## 4. Proibições em R1-V
- **Não** alterar ainda `toolkit/extraction/npcgen.py`, `toolkit/schemas/npcgen-catalog-0.1.json`, `toolkit/conversion/data_converter.py`, `toolkit/tests/*`, inventário privado (`9.556`), fórmulas (`111`) ou retomar `E06-P2..P5` antes de aprovação separada pós-`R1-V`.
- **Não** exportar registros brutos, nomes/strings proprietárias ou dumps para o Git.
- **Não** abrir `gs`, Ghidra, VM, VMDK ou realizar commit/tag/push.
