# TK-03 — Matriz de ferramentas existentes (LOTE-033)

**Estado:** `UNVERIFIED` — levantamento documental; nenhuma ferramenta foi validada. Consulta em 16/12/2026, conforme [GOV-005](../GOV-005.md) e C4.

## 1. Leitura da matriz

- **Compatibilidade:** nenhuma é **comprovada**: nada foi baixado, instalado ou executado. `Presumida` = a fonte declara o formato. `Não demonstrada` = a versão-alvo não é declarada.
- **Base-alvo:** PW 1.2.6 — `elements` v7, `tasks` v55, `npcgen` v10, `aipolicy` v0, `extra_drops` v1, `path` v1, `precinct` v6, `region` v5.
- **Evidência:** `P` = página de origem lida (texto extraído por agente de leitura); `B` = só resultado de busca; `H` = evidência anterior do repositório.
- **Versão:** `n/e` = não exibida na evidência consultada.
- **Procedência** é o autor/repositório indicado no link; autoria e cadeia de direitos sobre o conhecimento dos formatos não foram auditadas.

## 2. `RECOMMENDED_FOR_EVALUATION` (7)

| Ferramenta e fonte | Ev. | Versão | Formatos | Compatibilidade | Licença | Riscos | Reaproveitamento |
|---|---|---|---|---|---|---|---|
| [MyAceEditor](https://github.com/ipasetto/MyAceEditor) | P | 1.0 | `elements`, `tasks`, `gshop`, `aipolicy`, `npcgen`, `precinct.clt`, `domain.data/.sev`, `.pck`, `.rmap` | Presumida; testada pelo autor em 1.5.5; `elements` v6–v623 declarado; demais versões sem garantia | GPL-3.0 | Binário sem assinatura; muda rápido; escreve arquivos | Referência e verificação cruzada de E01–E08 e E12 |
| [autoangel-rs](https://github.com/Smertig/autoangel-rs) | P | n/e | `elements` (leitura/escrita), `.pck/.pkx`, modelos | Não demonstrada para v7; configurações escolhidas pelo cabeçalho | MIT | Autor declara pouca atividade com PW | Leitor independente para E01–E04 |
| [PW Tools](https://sourceforge.net/projects/pw-tools/) (`sELedit`, `sTASKedit`, `sNPCedit`, `sMAPtool`) | P | n/e; atualizado em 2018 | `elements`, `tasks`, `npcgen`, [`path.sev`, mapas](https://sourceforge.net/p/pw-tools/doc/sMAPtool/) | Não demonstrada; páginas não declaram versões | MIT (declarada na página) | Fork privado de projeto de 2013; antigo | Nomes de campos e layouts para E01–E04, E06, E08, E10 |
| [EDE](https://github.com/root-a/EDE) | P | n/e | `extra_drops.sev` (leitura/escrita) | Presumida; versão não declarada | Apache-2.0 | 9 commits; grafa `extra_drop.sev` | Verificação cruzada de E09 |
| [python-jsonschema](https://pypi.org/project/jsonschema/) | P | 4.26.0 | JSON Schema 2020-12 e anteriores | Presumida; exige Python ≥ 3.10 | MIT | Dependências transitivas não revisadas | Validador independente principal (LOTE-034) |
| [Ajv](https://github.com/ajv-validator/ajv) | P/B | 8.20.0 (B) | JSON Schema 2020-12, JTD | Presumida; Node ≥ 18 | MIT | Dependências não revisadas; modo estrito pode divergir | Segunda opinião no LOTE-034 |
| Ghidra ([DEC-026](../../decisions/DEC-026.md)) | H | 12.2 | Binários ELF/PE | Já usada em laboratórios anteriores | Não reavaliada | Resultados estáticos exigem revisão | Carregadores sem ferramenta pública |

## 3. `CONDITIONAL` (8)

| Ferramenta e fonte | Ev. | Versão | Formatos | Compatibilidade | Licença | Riscos e condição para avaliar |
|---|---|---|---|---|---|---|
| [REA](https://github.com/morluto/rea) | H | 7.0.0 | Investigação de binários | Testada só com executável próprio (LAB-002) | Não reavaliada | Respostas vão ao provedor do modelo; revisão de código parcial |
| [NextAIPolicyEditor2](https://github.com/Kn1fe/NextAIPolicyEditor2) | P/B | n/e | `aipolicy.data` | Não demonstrada; fórum relata leitura só de 1.5.3 (B) | Apache-2.0 | 1 commit; conferir leitura de v0 |
| [NPCGenEditorPW](https://github.com/Joslian/NPCGenEditorPW) | P | n/e | `npcgen.data` | Não demonstrada | BSD-3-Clause | 4 commits; há `bin/Debug` versionado: usar só o código |
| [Ultimate_Gshop](https://github.com/Stertz/Ultimate_Gshop) | P | n/e | `gshop` cliente e servidor | Não demonstrada | GPL-3.0-or-later | Versões de PW não declaradas |
| [Perfect-World-Explorer](https://github.com/kasperfriend/Perfect-World-Explorer) | P | n/e | Leitura: `task_npc`, `elements`; também `tasks`, `dyn_tasks`, `aipolicy`, `domain`, `gshop` (resumo da página) | Presumida só para 1.4.2 | GPL-2.0 | Cliente 1.4.2; sem escrita |
| [jsonschema-rs](https://pypi.org/project/jsonschema-rs/) | P | 0.66.1 (resumo) | JSON Schema 2020-12 | Presumida; CPython 3.10–3.15 | MIT | Componente nativo compilado |
| [hyperjump/json-schema](https://github.com/hyperjump-io/json-schema) | P/B | 1.17.8 (B) | JSON Schema 2020-12 | Presumida; versão de Node não exibida | MIT | Alternativa a Ajv |
| [santhosh-tekuri/jsonschema](https://github.com/santhosh-tekuri/jsonschema) | P | 6.0.3 | JSON Schema 2020-12 | Presumida | Apache-2.0 | Exige toolchain Go |

## 4. `INCOMPATIBLE` (3)

| Ferramenta e fonte | Ev. | Versão, formatos e licença | Motivo |
|---|---|---|---|
| [sGSHOPedit (emudevs)](https://github.com/emudevs/sGSHOPedit) | P | n/e; `gshop`, `gshop1`; licença n/e | Declara cliente 1.4.2 ou posterior (presumidamente incompatível com 1.2.6) |
| [FixGeneratorRateEditor](https://github.com/emudevs/FixGeneratorRateEditor) | B | n/e; `gs`, `gfaction`, `gdeliveryd`; n/e | Altera binários do servidor, não trata os formatos de dados |
| [pwAdmin](https://github.com/hrace009/pwAdmin) | B | n/e; painel web; n/e | Administra servidor em execução; fora do escopo |

## 5. `REJECTED` (6)

| Ferramenta e fonte | Ev. | Versão, formatos e licença | Motivo |
|---|---|---|---|
| [autoangel (legado)](https://github.com/Smertig/autoangel) | P | n/e; `elements`, `.pck`; MIT | Obsoleto; substituído por `autoangel-rs` |
| [AipolicyEditor](https://github.com/Kn1fe/AipolicyEditor) | P | n/e; `aipolicy`; sem licença | Sem licença para reaproveitar |
| [PWDataEditor](https://github.com/x5qubits/PWDataEditor) | P | n/e; vários; sem licença | README diz que nunca funcionará; pasta "Lecence Activator" não explicada |
| [Angelica Core Editor](https://github.com/Shin-ShinCode/Perfect-World-Angelica-Engine-Core---Elements-Editor) | P | n/e; `elements`, `tasks`, `.pck` | Sem licença de redistribuição |
| [Rody's Elements Editor](https://alexdnepro.net/?topic=10) | B | n/e; `elements` e outros; fechada | Paga e não auditável |
| [Universal Data Editor](https://forum.ragezone.com/threads/perfect-world-universal-data-editor-tool.1155623/) | B | n/e; `domain`, região, drops | Sem código; link temporário; relato de golpe em publicação relacionada |

## 6. `INSUFFICIENT_EVIDENCE` (10)

| Ferramenta e fonte | Ev. | Versão, formatos e licença | O que falta |
|---|---|---|---|
| [pwmirage/editor](https://github.com/pwmirage/editor) | P | n/e; formatos não descritos; MIT | Formatos |
| [skynet2/tools](https://github.com/skynet2/tools) | P/B | n/e; `region.sev` (B); n/e | README, licença e versão; único candidato para `region.sev` |
| [mEXTRADROPSedit](https://forum.ragezone.com/threads/release-mextradropsedit-a-minimal-extra_drops-sev-editor.1123276/) | B | n/e; `extra_drops.sev`; n/e | Página recusou a leitura (HTTP 403) |
| [domaineditor](https://mmorpg-devs.ru/threads/demo-domaineditor.10873/) | B | demo; `domain.data/.sev`; n/e | Código, licença, versão |
| [AIPolicy Editor (dyndev)](https://www.dyndev.ru/threads/perfect-world-aipolicy-editor.4751/) | B | n/e; `aipolicy` 1.2.6–1.5.1; n/e | Código e licença; declara a versão-alvo |
| [PW Tools AI Policy Editor (hrace009)](https://www.forum.hrace009.com/resources/ai-policy-editor.29/) | B | n/e; `aipolicy`; n/e | Origem, licença, versão |
| [npcgen editor (alexdnepro)](https://alexdnepro.net/?topic=2) | B | n/e; `npcgen`; n/e | Código e licença |
| [elEditor](https://github.com/koerriav/elEditor) | B | n/e; `elements`; n/e | Versão-alvo e licença |
| [idealworld-142-inrust](https://github.com/kasperfriend/idealworld-142-inrust) | B | n/e; `.pck`, modelos; n/e | Relevância para dados de servidor |
| [GameForge 3D Studio, PRs](https://github.com/shaddowdaniel/GameForge-3D-Studio-/pull/7) | B | n/e; formatos Angelica; n/e | Proposta sem merge confirmado |

## 7. Cobertura por fonte

| Fonte | Candidatos | Situação |
|---|---|---|
| E01–E04 (`elements`) e listas restantes | MyAceEditor, autoangel-rs, PW Tools | Candidato recomendado |
| E05 `gshop.data` | MyAceEditor; Ultimate_Gshop | Candidato recomendado |
| E06 `npcgen.data` | MyAceEditor, PW Tools; NPCGenEditorPW | Candidato recomendado |
| E07 `aipolicy.data` | MyAceEditor; NextAIPolicyEditor2 | Candidato recomendado |
| E08 `tasks.data` | MyAceEditor, PW Tools | Candidato recomendado |
| E09 `extra_drops.sev` | EDE | Candidato recomendado |
| E10 `path.sev` | PW Tools (`sMAPtool`) | Candidato recomendado |
| E11 `precinct.sev`, `region.sev` | skynet2 (insuficiente); `precinct.clt` no MyAceEditor é outro arquivo | **Nenhuma adequada localizada** |
| E12 `domain.data/.sev` | MyAceEditor | Candidato recomendado |
| `task_npc.data`, `dyn_tasks.data` | Perfect-World-Explorer | Só condicional |
| Mapas `a*`/`b*` | Os de E06, E10 e E11 | Mesmos limites |
| `map/` | `sMAPtool` (`.hmap`, `.rmap`, `.wmap`) | Correspondência não confirmada |
| `ExtDataID.dat`, `world_targets.sev`, `rare_item.conf`, `global_api.lua`, `auctionid.txt`, `filters`, `clsconfig`, `airmap/`, `movemap/`, `watermap/` | — | **Nenhuma adequada localizada** |

**Alcance:** busca web geral, predominantemente em inglês e limitada a resultados dos EUA; sem busca autenticada em GitHub, sem o Google Code arquivado e sem leitura de fóruns que recusam acesso automatizado. `global_api.lua` teve uma busca simples; `rare_item.conf`, `world_targets.sev`, `auctionid.txt` e `filters`, uma busca conjunta. Arquivos de texto podem ser lidos sem ferramenta dedicada, mas sua sintaxe não foi avaliada. Ausência de resultado não prova inexistência. Para `clsconfig`, fóruns citam o comando de exportação do próprio `gamedbd`, o que exigiria executar binário original e não é candidato.

## 8. Oportunidades e limites de reaproveitamento

1. Verificação cruzada, sem substituir extratores validados: E12 (MyAceEditor), E09 (EDE), E10 (`sMAPtool`), E01–E04 (`autoangel-rs`).
2. Consultar nomes de campos para reduzir bytes opacos e apoiar `V04` e P6; cada nome segue `UNVERIFIED` até prova na base 1.2.6.
3. Antes de desenvolver para `task_npc`/`dyn_tasks`, examinar os leitores existentes.
4. Não há arquivo de licença neste repositório. Copiar código GPL criaria obrigações de licença; isso é decisão do proprietário. Consultar formato não é autorização para copiar código.
5. Qualquer download ou execução exige autorização própria, ambiente isolado e cópias das fontes.

## 9. Preparação do LOTE-034 (validação independente de schemas)

- **Escopo:** 19 schemas em `toolkit/schemas/`, todos JSON Schema 2020-12.
- **Palavras-chave em uso:** `type`, `required`, `properties`, `items`, `$ref`, `$defs`, `oneOf`, `allOf`, `enum`, `const`, `pattern`, `additionalProperties`, `minimum`, `maximum`, `minItems`, `maxItems`, `minLength`.
- **Proposta:** `python-jsonschema` como principal e Ajv como segunda opinião opcional; checar cada schema contra o metaschema e usar somente casos sintéticos positivos e negativos.
- **Pendente:** autorização para instalar, revisão das dependências e fixação de versões com hash. [Bowtie](https://docs.bowtie.report/en/latest/) pode servir de referência de conformidade (não consultado em detalhe).
