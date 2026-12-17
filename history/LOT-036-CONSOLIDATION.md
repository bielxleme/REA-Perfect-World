# LOTE-036 — Frente A1: seleção do recorte inicial

**Estado:** `EXECUTED / PARTIAL_SELECTION / GAPS_REGISTERED`
**Versão documental:** `v0.1.49-lot036` (base: `v0.1.48-lot035`, `38c048d`)
**Fonte:** SRC-041 (autorização e decisões do proprietário, 17/12/2026; execução privada somente leitura).

## 1. Autorização e limites

O proprietário autorizou o A1: consulta somente leitura a dados privados **já extraídos e convertidos**, sob o perfil Econômico. Não houve nova extração, P6, ferramenta externa nem processamento real pelo TK-01. As decisões aprovadas no lote (AC01, AC05, AC11, SKIP, AC10, voo/natação, cenário) estão na [resolução da D35](../decisions/LOT-035-DECISIONS.md).

## 2. Fontes consultadas (somente leitura)

Onze arquivos no workspace privado `LAB-006`/`LAB-007`, com SHA-256 registrados antes e depois. Nenhum conteúdo proprietário, nome original ou caminho pessoal foi publicado.

| Arquivo privado (relativo) | SHA-256 |
|---|---|
| `TK-03-E04/.../tk04-elements-extraction.json` (criaturas, `list 37/38`) | `079f181752446e3ce13aaeb37c70ce578f435f791a12084ffcf1b80bdfa1e748` |
| `TK-04-R1/.../weapon.converted.json` (armas, `list 3`) | `238b29e2983c423c26585ff11a5f8467edc22302c67ec7b883303866000025a8` |
| `TK-04-R1/.../weapon.validation.json` | `9f25a8df33ed957a611dd62778602cab615fe61d14901281d409824338b23462` |
| `TK-04-R1/.../tk04-elements-extraction.json` | `98a3702bce7e9db89ca63747a91d6b3925cda3693877691c5334b17b7179740a` |
| `L07-02/private/ir/elements.ir.json` (classes, XP) | `bd6df71bcbff754e135694147191a9bc745826bac79f3512eae4d4f54ea94667` |
| `L07-02/private/ir/npcgen.ir.json` | `55b165cd9451dad35f6c1f4b6cdf47c2506cfc463ee2c7b598418275079092c2` |
| `LAB-006` D05 habilidades, D06 equipamentos, D07 criaturas e spawn, D09 mundo (5 catálogos) | hashes no `before.json` privado |

Resultado: **11/11 hashes idênticos** antes e depois. A pasta de arquivos originais do cliente não foi aberta.

## 3. Seleção

| Elemento | Resultado | Estado | Evidência | Lacuna |
|---|---|---|---|---|
| Região | Cidade das Espadas / Estalagem Pengcheng | `APPROVED` (proprietário) | LAB-006, LAB-007 L07-04 | setor não delimitado (T1) |
| Classe | Guerreiro: `list 71`, `record_id 2`, `class_id 0`, índice 0 | `APPROVED`; campos `PARTIAL` | `elements.ir.json`; XP `list 77` `VALIDATED` (níveis 1–3: `55`, `220`, `495`) | semântica dos atributos (C1); vínculo com espécie humana não está no registro |
| Criatura | Provisória: `original_id 16` (índice 0, offset `5079348`, registro `d7b59c…ea2a`) | `HYPOTHESIS` | `MONSTER_ESSENCE` nível 1, HP 29, defesa física 8, `aggro_range` 15 | spawn na região não verificado (T4) |
| Arma | Provisória: `original_id 19` (índice 3, offset `151412`, 1.404 B, registro `e3ed60…a5f2`) | `HYPOTHESIS` | texto exibido observado indica espada de material básico (não publicado) | nível, tipo e restrição de classe não decodificados (F3) |
| Habilidade | nenhuma | `PENDING` | habilidades não extraídas | A2 |

**Critério da criatura (só campos armazenados):** entre os 49 registros de nível 1, ficaram os que não têm texto-marcador `ERR` e têm `strategy_id` diferente de zero. Três atendem: `16`, `1000` e `1001` (HP 29; defesa 8, 8 e 6). A provisória é o menor ID. O `strategy_id` foi usado só como filtro de campo; o vínculo com IA continua `NOT_DECODED` (H2).

**Não presumido:** equivalência entre `original_id` do E04, IDs do `npcgen`/E06 e `strategy_id`/E07; que nível 1 implique spawn na região; que o nome da arma indique nível ou classe.

## 4. AC10 e a rota direta controlada

A execução do A1 usou a rota direta controlada:
- processo filho criado suspenso, dentro de um Windows Job, e só depois retomado;
- teto rígido de CPU de 25%, 512 MiB de memória do job, um processo ativo e prioridade abaixo do normal;
- medição pelo próprio job.

| Medida | Valor |
|---|---|
| Pico de memória do job | `20,27 MiB` |
| CPU (usuário + núcleo) | `0,0625 s + 0,0781 s` |
| Duração | `0,132 s` |
| Processos no job | `1` |

Conclusão (`PARTIAL`):
- **O que atende ao AC10 oficial ("limites"):** os limites foram aplicados antes de qualquer instrução do processo, e o uso foi medido.
- **O que não atende:** não substitui o contrato do TK-01 (perfil formalizado, pisos de RAM livre, teto conjunto com o coordenador, falha fechada comprovada).
- **Execução anterior que não atende:** o launcher do E06 atribuía o job depois de iniciar o processo e não media o uso.
- **Condição para a rota direta valer como AC10:** cada execução precisa repetir criação suspensa dentro do job, teto do perfil e medição registrada.

Execução de leitura, não processamento real pelo TK-01. Scripts e resultados ficam no workspace privado (`LAB-007/A1/`, pasta nova; `before.json` `7a95db77…5582`):

| Arquivo | SHA-256 |
|---|---|
| `select_a1.py` | `ac5e9152…5f17` |
| `launch_a1.py` | `609b2865…85d2` |
| `selection.json` | `91aa009f…4a1d` |
| `launch-result.json` | `0f73f06f…b479` |

## 5. Lacunas

T4 (spawn), F3 (campos da arma), H1 (habilidade), C1 (atributos do Guerreiro), H2 (IA da criatura) e T1–T3 (terreno). Dependências e ordem no [roadmap](../governance/roadmap/ROADMAP-AND-GATES.md). A IR E06 convertida não foi localizada no host, e o `npcgen.ir.json` do L07-02 está `BLOCKED`.

## 6. Verificação

`validate-docs.mjs`: aprovado, `829` verificações. `test-formulas.mjs`: aprovado, `63` asserções. Na consolidação, os 11 hashes privados foram conferidos de novo: inalterados. Nenhum código do toolkit foi alterado.

## 7. Preservado

Inventário `60.354`, `111` fórmulas, schemas, código, TK-01 sem processamento real, TK-03 `PARTIAL`, `GATE-001/002/003`.
