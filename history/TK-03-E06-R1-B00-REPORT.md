# Relatório de Preparação Operacional — TK-03-E06-R1-B00

**Data:** 2026-12-15
**Classificação vigente:** `TK-03-E06 / BLOCKED / INDIVIDUAL_SEGMENTATION_UNVERIFIED`
**Status da etapa R1-B:** `TK-03-E06-R1-B / PLANNED / NOT_AUTHORIZED_TO_IMPLEMENT`
**Baseline verificada:** branch `main`, `HEAD = a201768c417fd07def24b8264dfbac889fd87400`, tag `v0.1.30-lot022`, inventário privado acumulado `9.556` (inalterado).

---

## 1. Identificação Documental das Fontes Candidatas (Sem Abertura de Binários)
Recuperado exclusivamente a partir de `governance/labs/LAB-005F/LAB-005F-relatorio.md` e documentos sanitizados do repositório:

1. **Executável `gs` (`/PWServer/gamed/gs`):**
   - **Caminho Windows documentado:** `D:\REA-PW-Lab\server-samples\f04\gs` (`attrib +R`, extraído do VMDK em F04).
   - **Tamanho esperado:** `135.643.138` bytes (`129,36 MiB`).
   - **SHA-256 completo:** `812ced58a8be6f3578979421dddb6a7d8a95049a3ae0ee8ce1b79fca830e7c8e`.
   - **Dependências:** nenhuma de VM/VMDK (já extraído em modo `:ro`).
2. **`lab005f-f06-symbols.txt`:**
   - **Localização documentada:** `/data/evidence/lab005f-f06-symbols.txt` no volume Docker privado `rea-pw-lab-data` (caminho direto no host Windows não documentado no repositório).
   - **Tamanho esperado:** não documentado no repositório.
   - **SHA-256 completo:** `3e43ea0f838c85074bc053da6e0a1106c6da7b206dcc96c69ea4ecdec9c76201`.
   - **Alternativa de menor custo:** prioridade máxima (`R1-B01`) por ser saída textual já filtrada/gerada no `LAB-005F`.
3. **`lab005f-f06-gs-decomp.txt`:**
   - **Localização documentada:** `/data/evidence/lab005f-f06-gs-decomp.txt` no volume `rea-pw-lab-data` (caminho direto no Windows não documentado no repositório).
   - **Tamanho esperado:** não documentado no repositório.
   - **SHA-256 completo:** `5c20e9c06b05bbffa6b830b45bd80c28afe2d5d73215ca1c3b915f9a5c09533b`.
4. **Projeto Ghidra `lab005f-server:/gs`:**
   - **Localização documentada:** `/data/ghidra-projects/lab005f-server` (programa `/gs`, volume `rea-pw-lab-data`; caminho Windows não documentado no repositório).
   - **Integridade:** projeto multi-arquivo sem hash único; controle histórico via abertura `-readOnly -noanalysis` em contêiner isolado (`--network none --read-only`) + verificação de SHA-256 do binário `gs` e dos `18` artefatos `/data/evidence/lab005f-*`.

---

## 2. Avaliação dos Mecanismos de Controle de Recursos (`LAB-004` e `TK-03`)
Foram identificados e inspecionados documentalmente dois mecanismos nativos já presentes no repositório:
- **`governance/labs/LAB-004C/prototype/adapters.py`:** protótipo pioneiro com `CreateJobObjectW`, `SetInformationJobObject` (classes `9` memória e `15` CPU hard-cap), `NtSuspendProcess`/`NtResumeProcess`/`TerminateProcess` e `state.sqlite3`.
- **`toolkit/batch/processor.py` (`WindowsJob`, `WorkspaceLock`, `BatchStore`):** implementação produtiva reutilizada por `TK-01`..`TK-03`:
  - **Compatibilidade com PowerShell:** total via `python` invocando `kernel32` (`ctypes.WinDLL("kernel32")`).
  - **Windows Job Objects:** aplica `JOB_OBJECT_LIMIT_JOB_MEMORY` (`512 MB` agregados), `JOB_OBJECT_LIMIT_ACTIVE_PROCESS` e `JOB_OBJECT_CPU_RATE_CONTROL_HARD_CAP` (`25%` CPU).
  - **Timeout:** suportado via `subprocess.wait(timeout=...)` (`15` min por subetapa).
  - **Encerramento de descendentes:** `WindowsJob` atual em `processor.py` não ativa `JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE` (`0x2000`) por padrão; para `R1-B`, recomenda-se adicionar `TerminateJobObject` / `KILL_ON_JOB_CLOSE` no runner privado de subetapas.
  - **Bloqueio exclusivo, checkpoints e telemetria:** `WorkspaceLock` (lock exclusivo), `BatchStore` (SQLite/WAL) e coleta de `elapsed`, `process_time` e `PeakJobMemoryUsed`.

### Sonda Sintética Executada (Sem Fontes Privadas)
Executada sonda inofensiva usando `WindowsJob(cpu_percent=25, memory_mb=512, max_processes=2)` sobre subprocesso Python sintético + teste de timeout:
- `job_created`: `true`
- `child_rc`: `0`, `child_cpu_s`: `0.0312`, `elapsed_s`: `0.2158`
- `timeout_triggered`: `true`, `killed_rc`: `1`

**Distinção obrigatória:** na sessão atual `R1-B00`, o shell PowerShell do agente não está dentro de um Job Object do kernel; os limites nativos foram comprovados apenas sobre o processo filho sintético via `WindowsJob`. Na execução futura de `R1-B`, toda subetapa deverá rodar obrigatoriamente encapsulada em `WindowsJob`.

---

## 3. Compatibilidade de Nomenclatura (`R1-V`) e Proposta Atualizada
- Preservada integralmente a nomenclatura `R1-A` (recuperação documental), `R1-B` (engenharia reversa estática), `R1-C` (referências externas) e `R1-D` (investigação dinâmica).
- Proposta a sigla **`R1-V`** (status `PLANNED / NOT_AUTHORIZED`) para a futura validação somente-leitura da especificação recuperada contra `npcgen.data` (`2.217.119 B`), compatível com `GOV-001`–`GOV-003` por separar recuperação estática (`R1-B`) de validação empírica (`R1-V`) sem redefinir `R1-C`/`R1-D`.
- Proposta completa atualizada em [TK-03-E06-R1-B-PROPOSAL.md](TK-03-E06-R1-B-PROPOSAL.md).

---

**Estado de encerramento:** `TK-03-E06-R1-B / PLANNED / NOT_AUTHORIZED_TO_IMPLEMENT`
