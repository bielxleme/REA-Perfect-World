# TK-03-E06-R1-A — Matriz de Lacunas Estruturais e Reconciliação

**Status vigente:** `TK-03-E06 / BLOCKED / INDIVIDUAL_SEGMENTATION_UNVERIFIED`
**Resultado de R1-A:** `INSUFFICIENT` (evidência documental e sanitizada existente no repositório **não** sustenta especificação estrutural verificável além do cabeçalho de 20 bytes).
**Autorização:** `TK-03-E06-R1-A` (somente recuperação documental; `R1-B`, `R1-C`, `R1-D` e retomada da extração permanecem não autorizados).

---

## 1. Reconciliação Estrutural Quantitativa (Fatos Provados vs. Opacos)

| Item | Valor observado | Status epistêmico | Fonte primária sanitizada | Observação técnica |
| --- | --- | --- | --- | --- |
| Tamanho total histórico | `2.217.119` bytes | `PROVEN` (metadado/cabeçalho consolidado) | `history/TK-03-E06-REPORT.md` | SHA-256 prefixo histórico `4217fc2e...` |
| Cabeçalho inicial | `20` bytes (`0..19`) | `PROVEN` | `history/TK-03-E06-REPORT.md`, `toolkit/TK03-E06-ACCEPTANCE-MATRIX.md` (`V01 PASS`) | 5 inteiros compatíveis com `(version, creature_sets, resource_sets, dynamics, triggers)` |
| Versão (`version`) | `10` | `PROVEN` | `history/TK-03-E06-REPORT.md` | Validada na leitura do cabeçalho |
| Conjuntos de criaturas (`creature_sets`) | `12.972` | `PROVEN` (contagem de cabeçalho) | `history/TK-03-E06-REPORT.md`, `LAB-006-CONSOLIDATION-CATALOG.md` | Sem comprovação do tamanho ou layout por registro em disco |
| Conjuntos de recursos (`resource_sets`) | `2.237` | `PROVEN` (contagem de cabeçalho) | `history/TK-03-E06-REPORT.md`, `LAB-006-CONSOLIDATION-CATALOG.md` | Reconciliado no cabeçalho; layout individual não comprovado |
| Entradas dinâmicas (`dynamics`) | `1.157` | `PROVEN` (contagem de cabeçalho) | `history/TK-03-E06-REPORT.md` | Formato em disco e relação com controladores não comprovados |
| Controladores/gatilhos (`triggers`) | `455` | `PROVEN` (contagem de cabeçalho + contagem `spawner_ctrl`) | `history/TK-03-E06-REPORT.md`, `PW126-CATALOGO-UNIFICADO.md` | Distinto de `aipolicy.data` (`293`) e dos `8` modos `ai_policy`; serialização em arquivo não comprovada |
| Payload restante | `2.217.099` bytes (`20..2.217.118`) | `OPAQUE_NOT_INDIVIDUALLY_DELIMITED` | `history/TK-03-E06-REPORT.md`, `history/TK-03-E06-R1-PLAN.md` | Nenhuma divisão aritmética pelos 4 contadores é aceita como evidência de registro fixo ou variável |

---

## 2. Separação entre Estruturas em Memória e Serialização em Arquivo

| Classe / Símbolo (`LAB-005F` §9.3) | Evidência em memória (estática) | Evidência de serialização em `npcgen.data` v10 | Lacuna |
| --- | --- | --- | --- |
| `npc_generator` (`0x080f38fa`, `0x080f36c4`, `0x080fa186`) | Símbolos e endereços identificados em `gs` | Ordem de leitura (`fread`), verificações de versão e loop por seção **ausentes** dos documentos sanitizados | Sem decompilação/análise da função de carga |
| `base_spawner` (`SetRegion`, `GeneratePos`, `Heartbeat` @ `0x0805f468` + `mutex_spinlock`) | Métodos runtime e lock documentados | Mapeamento entre `struct` de arquivo e campos de instância `base_spawner` **ausente** | Campos de runtime ≠ layout de arquivo |
| `npc_spawner` (`SetRebornTime`, `SetGenLimit`, `CreateMobBase`), `mobs_spawner`, `group_spawner`, `boss_spawner` (`CreateMasterMob` @ `0x080f6f46`, `CreateMinorMob`), `server_spawner` | Hierarquia de spawners em memória | Não está comprovado quais subtipos correspondem aos `12.972` conjuntos de criaturas ou aos `1.157` dinâmicos | Sem offsets ou discriminadores binários |
| `spawner_ctrl`, `InsertSpawnControl`, `crontab_t`, `entry_t` | Estrutura de controle e agendamento | Estrutura serializada dos `455` controladores (tamanho, flags, strings, datas `crontab_t`) **ausente** | Sem especificação de bytes por entrada |
| `PlayerTaskInterface::SetMonsterController` (`0x081ff08e -> world::TriggerSpawn / ClearSpawn`) | Integração com gatilhos de missão em memória | Apenas contrato de runtime; não define formato em disco | Fora do escopo de layout binário de arquivo |
| `elementclient-126.exe` (`LAB-005D`) | Não possui parser/lógica de spawn NPCGen | Confirma que o cliente não é fonte para segmentação de `npcgen.data` | Autoridade exclusiva do servidor `gs` |

---

## 3. Matriz de Lacunas Estruturais do Formato `npcgen.data` v10

| ID da Lacuna | Domínio | O que se conhece hoje (sanitizado) | O que falta comprovar | Impacto no bloqueio |
| --- | --- | --- | --- | --- |
| `GAP-01` | Ordem das seções no arquivo | Cabeçalho `20` B traz `version=10` seguido de 4 contagens | Ordem exata e separação das 4 seções após offset `20` | Bloqueia qualquer leitura após byte `19` (`V02 PARTIAL`) |
| `GAP-02` | Seção de conjuntos de criaturas (`12.972`) | Total `12.972`; relação conceitual com `npc_spawner`/`mobs_spawner`/`group_spawner`/`boss_spawner` | Campos fixos vs. sub-contagens variáveis (ex.: lista de `entry_t`/mobs por spawner) | Bloqueia segmentação individual e extração de spawns (`V03`, `V06`) |
| `GAP-03` | Seção de conjuntos de recursos (`2.237`) | Total `2.237` (reutilizado no D07/D10 como contagem de conjuntos de recursos) | Tamanho do cabeçalho do conjunto e lista interna de recursos/coordenadas | Bloqueia segmentação e vínculo com recursos (`V04`, `V07`) |
| `GAP-04` | Seção de entradas dinâmicas (`1.157`) | Total `1.157` | Estrutura binária exata, strings/IDs associados e se há blocos opcionais por versão 10 | Bloqueia parser completo sem lacunas (`V02`, `V08`) |
| `GAP-05` | Seção de controladores/gatilhos (`455`) | Total `455` (`spawner_ctrl`, `crontab_t`) | Layout serializado, tamanho de texto/nome, flags iniciais e condição de término | Bloqueia delimitação do bloco final e validação `EOF` (`V02`, `V09`) |
| `GAP-06` | Subestruturas aninhadas e cardinalidades | Existência de `entry_t`, `crontab_t`, grupos/rotas em memória | Contadores internos (`N_entries`, pontos de patrulha, etc.) e tipos inteiros (`int32`/`uint32`/`float`) | Impede cálculo determinístico de avanço de offset |
| `GAP-07` | Alinhamento, padding e strings | Não documentado nos relatórios sanitizados | Se os registros são packed sem padding ou alinhados, e se há strings ASCII/GBK/UTF-16 ou fixas (`char[N]`) | Qualquer erro de 1 byte dessincroniza todo o restante do arquivo |
| `GAP-08` | Condições de término e `EOF` | Contrato `NpcgenExtractor` (`toolkit/extraction/npcgen.py`) exige zero gaps e zero overlaps até EOF | Confirmar se a soma exata das 4 seções fecha em `2.217.119` bytes ou se existe rodapé/checksum | Necessário para validar integridade integral em `R1-C` (`V05`) |
| `GAP-09` | Compatibilidade com v10 | `LAB-005F` aponta `gs` ELF32 como fonte histórica do servidor 1.2.6 | Comprovar no código de carga de `gs` o ramo específico `version == 10` (vs. versões < 10 ou > 10) | Evita importar layout de outra versão de `npcgen.data` |

---

## 4. Avaliação dos 9 Critérios de Desbloqueio (R1-A → R1-B vs. R1-C)

| # | Critério de verificação | Atendido por R1-A? | Situação atual |
| --- | --- | --- | --- |
| 1 | Função(ões) exata(s) de carregamento em disco de `npcgen.data` identificadas e lidas (não apenas nome de classe) | **NÃO** | Somente nomes/endereços em `LAB-005F` §9.3 (`npc_generator` etc.), sem corpo/sequência de leitura nos documentos sanitizados |
| 2 | Ramo `version == 10` comprovado (ordem de leitura e tratamento de versão) | **NÃO** | Apenas o valor `10` nos bytes `0..3` está provado (`TK-03-E06`) |
| 3 | Ordem de serialização das 4 seções confirmada contra o leitor binário | **NÃO** | Ordem dos 4 contadores no cabeçalho não comprova automaticamente campos internos nem ordem caso haja seções intercaladas |
| 4 | Campos e tamanhos da estrutura de conjunto de criaturas (`12.972`) comprovados | **NÃO** | Não recuperado nos artefatos do repositório |
| 5 | Campos e tamanhos da estrutura de conjunto de recursos (`2.237`) comprovados | **NÃO** | Não recuperado nos artefatos do repositório |
| 6 | Campos e tamanhos das entradas dinâmicas (`1.157`) comprovados | **NÃO** | Não recuperado nos artefatos do repositório |
| 7 | Campos e tamanhos dos controladores/gatilhos (`455`) e `crontab_t` em disco comprovados | **NÃO** | Apenas contagem `455` e existência em memória de `spawner_ctrl`/`crontab_t` |
| 8 | Tratamento de sub-contadores, arrays internos, strings e padding comprovado | **NÃO** | Totalmente ausente das evidências sanitizadas |
| 9 | Condição de EOF exata compatível com `2.217.119` bytes e política de erro/truncamento definida | **NÃO** | Pendente de recuperação estática em `gs` (`R1-B`) antes de qualquer teste contra `npcgen.data` (`R1-C`) |

**Conclusão objetiva sobre desbloqueio:** `0/9` critérios de especificação individual atendidos por fontes documentais sanitizadas. O desbloqueio exige obrigatoriamente autorização explícita para **`TK-03-E06-R1-B`** sobre o binário do servidor `gs`.
