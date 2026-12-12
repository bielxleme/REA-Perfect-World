# LAB-007 — Catálogo consolidado sanitizado

**LOTE:** `LOTE-010` (aprovado para publicação)
**Estado do laboratório:** `PARTIAL / CONSOLIDATED`
**Fonte técnica privada:** índice criptográfico de 257 artefatos pré-L07-10, mantido fora do repositório.
**Limite de distribuição:** este catálogo preserva resultados, proveniência, hashes de referência, classificações e lacunas; não distribui binários, discos, bancos, fontes de jogo, ativos brutos, credenciais, dados pessoais ou fluxos operacionais privados.

## Metodologia e procedência

O LAB-007 reutilizou infraestrutura determinística, investigação estática, IRs e oráculos privados. Sessões dinâmicas ocorreram somente no ambiente isolado autorizado e seus resultados sanitizados foram consolidados como evidências limitadas. O índice privado `L07-10-source-index.json` contém **257** caminhos relativos, tamanhos e SHA-256 de registros pré-L07-10; seu SHA-256 é `73287F87669087FCFEECC08CE34081AED8ADA3D7BA0968FC6E2C1613058E1D22`.

O índice é referência de rastreabilidade, não conteúdo incorporado. Os registros detalhados permanecem privados, preservando checkpoints, extratores, IRs, fixtures, testes, manifestos e evidências sem redução ou substituição por este catálogo.

## Estado por procedimento

| Procedimento | Estado | Resultados preservados | Limites explícitos |
|---|---|---|---|
| L07-01 / R1 / R2 | `VALIDATED` | runner local por SHA-256, cache, invalidação seletiva, escrita atômica, cancelamento/retomada, manifestos e 10/10 testes R2 | MCP REA não interativo `BLOCKED`; runner não é conversor definitivo. |
| L07-02 / R1 / R2 | `PARTIAL / SOURCE_RECOVERED` | IRs de elements/tasks/gshop/aipolicy; 7.992 nós de tasks; `npcgen.data` recuperado estaticamente com hash histórico confirmado | parsers semânticos individuais de elements/aipolicy/npcgen incompletos. |
| L07-03 / R1 | `PARTIAL / VALIDATED_SUBSET` | 23 vetores determinísticos de oráculos; separação entre fórmulas PW, REA e experimentais | não é Game Core; regras autoritativas e fórmulas completas não foram demonstradas. |
| L07-04 | `PARTIAL / STATIC_CATALOGED` | território da região piloto, setores/tiles, ativos e dependências gráficas | colisões, placements completos, vegetação e fidelidade visual permanecem parciais. |
| L07-05 e DYN-WP-002 | `PARTIAL / STATIC_CATALOGED`; cartografia `PARTIAL / DYNAMICALLY_CORROBORATED_WITH_LIMITATIONS` | personagens, movimento, física, cinco pares positivos de worldpos/UI e oráculo experimental | `_ftol`, negativos, offsets definitivos, GRoleStatus, voo, mergulho, hulls e navegação permanecem abertos. |
| STABILITY-001 | `VALIDATED` no escopo documentado | clone isolado, telemetria e comunicação Host-Only TCP restaurada | não valida todo comportamento do servidor nem elimina monitoramento futuro. |
| L07-06 | `PARTIAL / STATIC_VALIDATED_SUBSET` | HUD, DTF, minimapa, mapa-múndi, IR cartográfica e validações offline | handlers, vínculos, semântica de UI e fidelidade visual não demonstrados. |
| L07-07 | `PARTIAL / STATIC_VALIDATED_SUBSET` | combate, SkillStubs, GFX, equipamentos e inventário estruturais | runtime de combate, efeitos, transações e prevenção de duplicação pendentes. |
| L07-08 | `PARTIAL / STATIC_VALIDATED_SUBSET` | criaturas, IA, NPCs, spawns e missões; S2 planejada | payloads de IA, spawns individuais, `libtask.so` e ciclo funcional pendentes. |
| L07-09 | `PARTIAL / STATIC_VALIDATED_SUBSET` | economia, persistência, áudio, fixture sintética e S3 planejada | concorrência, recuperação real, áudio runtime e transações autoritativas pendentes. |
| L07-10 | `PARTIAL / CONSOLIDATED` | matriz de cobertura, inventário de ferramentas, lacunas, otimização S2/S3 e prontidão | não é toolkit, PW Reference, GATE-001 ou implementação do REA. |

## Cobertura, fidelidade e fórmulas

As dez dimensões previstas no LOTE-009 permanecem distintas: matemática; funcional; visual; espacial; movimentação; temporal; animações; comportamental; econômica; interface. A preparação inicial do LOTE-010 agrupou temporalidade e animações de modo incorreto; a matriz final restaura as duas dimensões sem eliminar subcritérios de temporização, transições, keyframes ou sincronização de efeitos.

Todas as dimensões têm cobertura investigativa parcial. Nenhuma possui comparação contra um PW Reference implementado; portanto nenhuma é declarada fiel. Cobertura estrutural, consistência de parser e teste offline não equivalem a fidelidade demonstrada.

- Fórmulas oficiais do REA preservadas: **111** — não modificadas neste lote.
- Expressões experimentais LOTE-009 preservadas: **9** — continuam `EXPERIMENTAL`, sem promoção.
- Fórmulas do Perfect World usadas por oráculos: evidência investigativa separada; não são fórmulas aprovadas do REA.

## Lacunas críticas preservadas

- `SRV-13` permanece `PARTIAL`; `libtask.so` é a fronteira técnica associada e não é sinônimo do identificador.
- `PW-H03` permanece `HYPOTHESIS`; não é promovida por tendência, catálogo ou fixture.
- Movimento, física, colisão, voo, mergulho, navegação e arredondamento cartográfico continuam parciais.
- IA, spawn, NPC, missão, economia, persistência, áudio, GFX e inventário requerem validação funcional proporcional antes de alegações de fidelidade.
- S2 e S3 continuam `PLANNED / NOT_EXECUTED`. A otimização privada estima núcleo de 110 min para S2 e 75 min para S3; backup/recuperação continua separado e depende de autorização específica.
- A automação MCP REA não interativa permanece `BLOCKED`; o caminho supervisionado não é contornado por esta consolidação.

## Prontidão e sequência

O LAB-007 está pronto apenas para encerramento documental **com limitações**. O toolkit é `PARTIALLY_READY` para planejamento modular, com Batch Processor e Resource Validator reutilizáveis em contexto investigativo. Região piloto e PW Reference não estão prontos para reconstrução; `GATE-001` é `NOT_READY` e continua dependente de PW Reference, evidência comparativa e aprovação humana.

Sequência preservada: `LAB-007 → Toolkit de conversão → PW Reference → GATE-001 → REA 0.0.1 → GATE-002 → REA 0.1.0 → GATE-003`.

## Registros privados relacionados

Os hashes de referência, classificações e arquivos de catálogo sanitizado constam em [LAB-007-MANIFEST.json](LAB-007-MANIFEST.json). A preparação de LOTE-010 em [LOT-010](../../../history/recovery_batches/LOT-010.md) descreve a importação sem declarar recuperação integral de dados proprietários ou fontes históricas indisponíveis.
