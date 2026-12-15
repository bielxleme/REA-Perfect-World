# Proposta Revisada de Autorização — TK-03-E06-R1-B (Engenharia Reversa Estática de `gs`)

**Status:** `TK-03-E06-R1-B / PLANNED / NOT_AUTHORIZED_TO_IMPLEMENT`
**Preparação operacional:** `TK-03-E06-R1-B00` (concluída sem acesso às fontes privadas).
**Classificação vigente do bloco:** `TK-03-E06 / BLOCKED / INDIVIDUAL_SEGMENTATION_UNVERIFIED`

---

## 1. Allow-List Exata das Fontes Candidatas (Não Autorizadas até Aprovação Explícita)

> **Regra:** Nenhuma fonte abaixo está autorizada antes da aprovação explícita do usuário. Caminhos absolutos no Windows ausentes dos documentos do repositório permanecem marcados como não documentados (sem invenção e sem acesso à VM/VMDK).

| Ordem | Fonte candidata | Identidade histórica / localização documentada | Caminho Windows documentado | Tamanho esperado | SHA-256 completo documentado | Dependências / observações |
| --- | --- | --- | --- | --- | --- | --- |
| 1 (`R1-B01`) | `lab005f-f06-symbols.txt` | `/data/evidence/lab005f-f06-symbols.txt` (volume Docker `rea-pw-lab-data`, `LAB-005F` F06) | Não documentado diretamente no repositório (reside no volume `rea-pw-lab-data`) | Não documentado no repositório | `3e43ea0f838c85074bc053da6e0a1106c6da7b206dcc96c69ea4ecdec9c76201` | Reaproveitamento prioritário de custo mínimo; não depende de VM/VMDK |
| 2 (`R1-B01`) | `lab005f-f06-gs-decomp.txt` | `/data/evidence/lab005f-f06-gs-decomp.txt` (volume Docker `rea-pw-lab-data`, `LAB-005F` F06) | Não documentado diretamente no repositório (reside no volume `rea-pw-lab-data`) | Não documentado no repositório | `5c20e9c06b05bbffa6b830b45bd80c28afe2d5d73215ca1c3b915f9a5c09533b` | Pode já conter trechos decompilados de `npc_generator` / `SRV-12` |
| 3 (`R1-B02`..`B04`) | Executável `gs` | `/PWServer/gamed/gs` (`ELF32` x86, GCC `3.3.3`, `86.833` `.symtab`, `103,22 MiB` `.debug_info`) | `D:\REA-PW-Lab\server-samples\f04\gs` (`attrib +R`, montado `:ro` no `LAB-005F`) | `135.643.138` bytes (`129,36 MiB`) | `812ced58a8be6f3578979421dddb6a7d8a95049a3ae0ee8ce1b79fca830e7c8e` | Já extraído em F04; acesso somente-leitura, sem VM/VMDK |
| 4 (contingência) | Projeto Ghidra `lab005f-server:/gs` | `/data/ghidra-projects/lab005f-server` (programa `/gs`, volume `rea-pw-lab-data`) | Não documentado diretamente no repositório (reside no volume `rea-pw-lab-data`) | Projeto multi-arquivo (sem tamanho único) | Sem hash único de projeto; integridade histórica controlada por `-readOnly -noanalysis` + SHA-256 de `gs` e dos `18` artefatos `lab005f-*` | Uso apenas se `R1-B01` e consulta seletiva de `gs` não bastarem |

---

## 2. Sequência Condicionada de Menor Custo (`R1-B01` → `R1-B06`)
1. **`R1-B01` — Reaproveitamento prioritário dos artefatos históricos:** validar SHA-256 de `lab005f-f06-symbols.txt` e `lab005f-f06-gs-decomp.txt` e buscar símbolos/decompilações já existentes de `npc_generator`, `spawner`, `npcgen`, `crontab_t`, `entry_t`. Se todas as lacunas `GAP-01`..`GAP-09` ficarem comprovadas aqui, encerrar sem abrir `.debug_info` completo ou Ghidra.
2. **`R1-B02` — Investigação seletiva de símbolos e DWARF:** validar SHA-256 de `D:\REA-PW-Lab\server-samples\f04\gs` (`135.643.138 B`), filtrar `.symtab` e consultar seletivamente CUs/DIEs DWARF ligados a `npc_generator` (`0x080f38fa`, `0x080f36c4`, `0x080fa186`), evitando carga global de `103,22 MiB`.
3. **`R1-B03` — Identificação da rotina de carregamento:** localizar a função exata de abertura e leitura de `npcgen.data` (chamadas `fopen`/`fread`/`read` e ramo `version == 10`), distinguindo-a dos métodos de runtime em RAM.
4. **`R1-B04` — Recuperação da ordem de leitura e estruturas serializadas:** extrair ordem das 4 seções, tamanhos em disco, tipos, sub-contadores internos, strings, padding/alinhamento e comportamento real diante de `EOF` ou bytes residuais (sem presumir verificação automática de `EOF`).
5. **`R1-B05` — Reconciliação da especificação:** cruzar cada regra recuperada contra os agregados conhecidos (`version=10`, `12.972`, `2.237`, `1.157`, `455`, `2.217.119 B`).
6. **`R1-B06` — Documentação, validações e checkpoint:** produzir especificação sanitizada no repositório, registrar evidências privadas no destino autorizado e atualizar índice/validações.

---

## 3. Destino Privado Proposto e Operações Permitidas vs. Proibidas
- **Destino privado proposto para saídas brutas / endereços / dumps intermediários:** diretório privado dedicado fora do repositório Git (sob `D:\REA-PW-Lab\evidence\tk03-e06-r1-b\` ou `/data/evidence/` no volume `rea-pw-lab-data`), preservando o repositório Git apenas com especificações e matrizes sanitizadas.
- **Operações permitidas (quando autorizadas):** leitura `:ro`, verificação de SHA-256, filtragem de símbolos, extração direcionada de DIEs DWARF/disassembly das rotinas de carga de `npcgen.data`, registro de endereços e geração de especificação sanitizada.
- **Operações estritamente proibidas:** ligar VM, abrir VMDK, executar `gs` ou cliente original, abrir `npcgen.data` (reservado à futura etapa `R1-V` após aprovação), alterar `toolkit/extraction/npcgen.py`, `toolkit/tests/*`, inventário (`9.556`), fórmulas (`111`), ou realizar commit/tag/push.

---

## 4. Controle de Recursos Obrigatório na Execução Futura
- Reutilizar `WindowsJob` e `WorkspaceLock` de `toolkit/batch/processor.py` (com acréscimo de `JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE` / `TerminateJobObject` no runner privado para encerramento garantido de processos descendentes).
- **Perfil alvo:** `1` agente, `1` tarefa por vez, **`25%` CPU** (`JOB_OBJECT_CPU_RATE_CONTROL_HARD_CAP`), **`512 MB` RAM** (`JOB_OBJECT_LIMIT_JOB_MEMORY` agregado), **timeout de `15` minutos** por subetapa (`R1-B01`..`R1-B06`), checkpoint persistente por subetapa e registro de consumo observado (`elapsed`, `process_time`, pico de memória do Job).
- Caso o enforcement de `WindowsJob` esteja indisponível, bloquear imediatamente a subetapa sem executar sem proteção.

---

## 5. Evidências Mínimas por Lacuna, Critérios de Passagem, Parada e Encerramento Parcial
- **Evidências mínimas para `GAP-01`..`GAP-09`:**
  - `GAP-01` (ordem das seções): sequência exata de chamadas de leitura após os `20` bytes iniciais na rotina de carga de `npc_generator`.
  - `GAP-02`..`GAP-05` (`12.972` creature sets, `2.237` resource sets, `1.157` dynamics, `455` triggers): endereço da função leitora + layout exato lido por `fread`/equivalente e tamanho de cada bloco.
  - `GAP-06` (subestruturas aninhadas): laços internos, contadores (`N_entries`, pontos/rotas) e tipos inteiros.
  - `GAP-07` (padding e strings): `sizeof`/deslocamento de ponteiro entre leituras e leitura de `char[N]` vs. string com prefixo de tamanho.
  - `GAP-08` (`EOF` / bytes residuais): verificação explícita do comportamento real da função (se checa `feof`/tamanho ou apenas retorna após o último bloco).
  - `GAP-09` (ramo `version == 10`): comparação explícita do ramo condicional `version == 10` no código de carga.
- **Critérios de passagem:** `9/9` lacunas documentadas com referência estática direta (função + offset/instrução ou tipo DWARF + leitura em disco), permitindo propor a etapa futura **`R1-V`** (validação somente-leitura da especificação contra `npcgen.data`, preservando `R1-A` recuperação documental, `R1-B` engenharia reversa estática, `R1-C` referências externas, `R1-D` investigação dinâmica).
- **Condições de interrupção imediata:** divergência de SHA-256, tentativa de abertura de arquivo fora da allow-list, falha de `WindowsJob`, estouro de `512 MB` / `15` min, ou necessidade de VM/VMDK.
- **Encerramento parcial permitido:** se `R1-B01`..`R1-B04` resolverem apenas parte das 4 seções antes de atingir limite de tempo/memória, registrar checkpoint de subetapa com as seções comprovadas e manter `TK-03-E06 / BLOCKED` até conclusão das restantes.
