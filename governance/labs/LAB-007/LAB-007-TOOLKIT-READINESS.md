# LAB-007 — Inventário de reutilização para o toolkit de conversão

**Estado:** `PARTIAL / PREPARATORY`
**Fonte de escopo:** LOTE-009 contextual, módulos 1–14.
**Limite:** este inventário não implementa nem aprova o toolkit definitivo. Os artefatos investigativos permanecem privados; o repositório armazena somente sua classificação e procedência sanitizada.

| # | Módulo previsto | Artefato investigativo relacionado | Estado de reutilização | Entrada / saída investigativa | Limitação relevante |
|---:|---|---|---|---|---|
| 1 | Archive Extractor | Extratores estáticos e allowlists de arquivos | `PARTIALLY_REUSABLE` | Arquivos/contêineres autorizados → bytes/metadados | Cobertura de formatos e permissões por fonte |
| 2 | Data Converter | IRs de elements, tasks, gshop, npcgen e aipolicy | `PARTIALLY_REUSABLE` | Dados originais privados → JSON/SQLite investigativo | Campos e semântica parciais |
| 3 | Model Converter | Catálogos de modelos e dependências | `NEEDS_COMPLETION` | Recursos de modelo → inventário/IR | Formato e fidelidade visual incompletos |
| 4 | Skeleton Converter | Inventários de esqueletos e vínculos de personagens | `EXPERIMENTAL` | Metadados de esqueleto → IR | Leitor estrutural não consolidado |
| 5 | Animation Converter | Catálogos de animação, estados e eventos | `NEEDS_COMPLETION` | Metadados/animações → IR | Temporização e transições não validadas em runtime |
| 6 | Texture Converter | Inventários de texturas e materiais | `PARTIALLY_REUSABLE` | Texturas/metadados → catálogo | Conversão/codec não demonstrados |
| 7 | Terrain Converter | Catálogo de setores, tiles e terreno | `PARTIALLY_REUSABLE` | Estruturas territoriais → IR espacial | Escala e transformação ainda limitadas |
| 8 | Collision Converter | Catálogos `.cld/.ecbsd`, movement/air/water maps | `BLOCKED` | Estruturas de colisão → IR | Sem interpretação suficiente de hulls e regras físicas |
| 9 | Effect Converter | Inventários GFX, partículas e vínculos | `NEEDS_COMPLETION` | GFX/metadados → IR | Formatos e sincronização parcialmente conhecidos |
| 10 | Quest Converter | IR de tasks e relações com NPCs/criaturas | `PARTIALLY_REUSABLE` | Tasks → IR de missão | Autoridade e comportamento de servidor incompletos |
| 11 | Audio Converter | Inventários de áudio, eventos e consumidores | `NEEDS_COMPLETION` | Recursos/metadados → IR | Codecs e reprodução espacial pendentes |
| 12 | Formula Registry | Catálogo de 111 fórmulas e oráculos investigativos | `PARTIALLY_REUSABLE` | Evidências/fórmulas → registro versionado | 9 expressões continuam `EXPERIMENTAL`; fidelidade parcial |
| 13 | Resource Validator | Runner incremental, hashes, manifestos e verificadores | `READY_FOR_INVESTIGATIVE_REUSE` | Manifestos/resultados → validação | Não substitui validação de conversor definitivo |
| 14 | Batch Processor | Runner determinístico, cache, checkpoints e cancelamento | `READY_FOR_INVESTIGATIVE_REUSE` | Lotes autorizados → resultados versionados | Perfil de recursos e integrações supervisionadas |

## Dependências comuns

Os módulos reutilizáveis dependem de fontes privadas autorizadas, hashes, cache verificável e limites de execução. Nenhum deles autoriza redistribuição de assets, executáveis, VMDKs, bancos de dados ou conteúdo de terceiros.

## Próxima utilização permitida

Os itens `READY_FOR_INVESTIGATIVE_REUSE` e `PARTIALLY_REUSABLE` podem subsidiar planejamento e protótipos investigativos apenas quando houver autorização posterior. A implementação do toolkit definitivo continua posterior ao encerramento parcial do LAB-007.
