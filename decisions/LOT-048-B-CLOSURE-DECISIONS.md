# Decisões do proprietário — Encerramento do LOTE-048-B (R1 e R2) e diretrizes de gameplay futuras

**Fonte:** `SRC-071`, autorização do proprietário (20/12/2026), sobre o commit `0bd93a8`.
**Estado do encerramento:** `HUMAN_ACCEPTANCE_RECORDED / VERIFIED_WITH_CAVEATS`.
**Estado das diretrizes de gameplay:** `APPROVED` no escopo conceitual, **exclusivamente como diretrizes para implementação futura**. Nada da parte 3 está implementado.

Este registro complementa [LOTE-048-B](LOT-048-B-DECISIONS.md), [R1](LOT-048-B-R1-DECISIONS.md) e [R2](LOT-048-B-R2-DECISIONS.md) sem apagá-los.

## 1. Aceite humano

O parecer humano geral sobre o 048-B, o R1 e o R2 foi satisfatório, com evidências visuais apresentadas pelo proprietário. É um parecer geral: **nenhum resultado individual é inferido** para `LO01`–`LO14`, `PD01`–`PD13` ou `PW01`–`PW10`. As evidências automatizadas, as limitações conhecidas e as ocorrências registradas nos três lotes permanecem como estavam.

## 2. Decisão final sobre drops persistentes

| # | Decisão | Estado |
|---|---|---|
| F1 | Permanência indefinida por padrão no modo offline; expiração configurável por conteúdo | `APPROVED` (D5 do R1, preservado) |
| F2 | A recompensa fica onde caiu: localização preservada, também depois de salvar e carregar | `APPROVED`, implementado |
| F3 | Agrupamento só entre itens compatíveis e próximos (até 2 m, caminho reto, limite da pilha); equipamentos mantêm identidade própria | `APPROVED`, implementado |
| F4 | Sem coleta forçada, sem perda de recompensa e sem depósito portátil de excedentes | `APPROVED`, implementado e testado |
| F5 | Limite de 10.000 drops, raio de transmissão de 40 m, transmissão de 128 drops e reserva pelo pior caso | `EXPERIMENTAL` |
| F6 | Suspensão excepcional do ressurgimento e retomada automática quando houver espaço | `APPROVED` como proteção excepcional; o incômodo ao jogador segue em avaliação |
| F7 | Particionamento regional do chão | `PENDING / NOT_AUTHORIZED_TO_IMPLEMENT` (avaliação futura) |

### Medido e estimado

| Grandeza | Natureza | Valor |
|---|---|---|
| Carga, pedido do host, salvar e carregar um segmento cheio, memória do host, tamanho do documento e do banco com 9.989 drops | **medido** (CI e execuções diretas, dados sintéticos, desta máquina) | ver [registro do R2](../history/LOT-048-B-R2-CONSOLIDATION.md) |
| Redesenho de 128 drops no cliente sem janela | **medido** | 0,27 ms (mediana) |
| Salvar 1,1 s e carregar 1,8 s jogando 27.000 ticks com o chão cheio, depois do ajuste do segmento | **medido** uma vez, fora do CI | — |
| Documento do save no pior caso de comandos e eventos (menos de 7 MiB de 8 MiB) | **estimado** por cálculo | não medido |
| Comportamento com mais criaturas, mundo maior, outra máquina ou GPU sob carga | **não medido** | pede nova medição |
| Histórico reproduzível de cerca de 90 s com o chão no teto | **derivado da regra** (`27.000.000 / drops` ticks) | — |

### Ocorrências preservadas

- **GateGuard:** no LOTE-048-B (20/12/2026, 06:13:53Z), `TerrainTests.cs` foi alterado com `sed -i` pelo shell, sem a verificação de primeiro contato; o diff commitado é de uma linha (registro no R1). No R1 e no R2 os arquivos-fonte foram alterados somente pelas ferramentas de edição, com o GateGuard ativo, que recusou a primeira edição de cada arquivo até a apresentação dos fatos; ele não foi desativado. Arquivos gerados saíram dos geradores do projeto.
- **CI:** no R1, a primeira execução foi encerrada pelo ambiente por falta de memória do sistema e a segunda falhou por um nome de método repetido (`_crowd`), corrigido; no R2, a primeira foi encerrada pelo ambiente por falta de memória, sem falha de teste. As execuções registradas são as completas posteriores (100 etapas no R1, 105 no R2).
- **Captura em janela do R2:** o supervisor do perfil Econômico bloqueou a captura por tamanho de saída; a execução direta passou, fora do job.

## 3. Diretrizes de gameplay para implementação futura

Todas `APPROVED` no escopo conceitual e `NOT_IMPLEMENTED`. Valores, fórmulas e parâmetros: `EXPERIMENTAL` quando surgirem. Cada item exige lote próprio, autorização e validação.

| # | Tema | Diretriz |
|---|---|---|
| G1 | Regeneração natural | Vida e energia com a mesma taxa-base dentro e fora do combate; sem redução automática por estar em combate. Reduções ou interrupções só por efeitos específicos (debuffs, encantamentos). Modificadores configuráveis por atributos, classes, equipamentos e habilidades |
| G2 | Derrota do jogador | Penalidades contextuais, respawn em local seguro, checkpoints, sem perda permanente de equipamentos ou níveis. Tutorial sem penalidades; regras especiais para desafios e PvP futuro. Prevenir o uso da derrota para recuperar recursos ou recargas. Sem vantagens pagas. **Resolvido em 20/12/2026 (`SRC-072`, sobre `e9d1b41`), `APPROVED / NOT_IMPLEMENTED`:** sem perda de XP por padrão nem na exploração normal; sem regressão de nível nem perda permanente de equipamentos; penalidades específicas só em desafios opcionais, informadas antes e sujeitas a avaliação e aprovação futuras; nenhum mecanismo pago para evitá-las. A hipótese anterior de perda limitada de XP deixa de ser pendência |
| G3 | Habilidades | Modelo híbrido: básicas automáticas, treinadores, missões, requisitos, pré-requisitos, pontos e evolução configurável. Builds distintas, redistribuição com alternativa gratuita, compatível com progressão ilimitada. Sem habilidades de combate pagas |
| G4 | NPCs e missões | Modelo híbrido: principais, secundárias, de classe, exploração, combate, coleta, repetíveis e dinâmicas. NPCs com funções combináveis. Rastreamento, abandono, persistência e integridade das recompensas. Sem atividades diárias obrigatórias nem punições por ausência. **Recompensas diárias resolvidas em 20/12/2026 (`SRC-072`), `APPROVED / NOT_IMPLEMENTED`:** calendário opcional, flexível e recuperável; nenhuma recompensa perdida por ausência ou quebra de sequência; progressão normal nunca condicionada ao acesso diário; offline-first e sem vantagens pagas. Compatível com `REQ-LOTE007-DAILY-REWARDS`, que segue válido |
| G5 | Progressão do mundo | Regiões com dificuldades próprias, preservando a sensação de evolução. Escalonamento configurável só em conteúdos específicos e opcionais. Materiais de regiões anteriores continuam relevantes. Balanceamento futuro pelo SimLab |
| G6 | Economia | Ouro como moeda de gameplay. Comércio com NPCs, estoques e preços configuráveis, recompra, fontes e sumidouros. Comércio entre jogadores reservado ao multiplayer futuro. Offline-first, no máximo duas moedas principais, nenhuma conversão de dinheiro real em poder |
| G7 | Coleta e fabricação | Recursos no mundo, receitas, profissões progressivas e múltiplas, especializações opcionais, fabricação por NPCs, desmontagem com recuperação parcial. Equipamentos fabricados competitivos. Sem novas moedas ou materiais premium que concedam poder |

Preservadas, e **não confundidas com raridade cosmética** (`REQ-MON-005`): raridade natural independente do refinamento (D2.2), atributos individuais por item e refinamento seguro (D3, nada implementado).

## 4. Verificação de compatibilidade

Feita por busca nos registros `DEC-*`, `REQ-*` e `LOT-*` do repositório; **não é leitura integral** de todos eles. Nenhum conflito direto foi encontrado. Nada foi resolvido unilateralmente.

| Diretriz | Registros consultados | Resultado |
|---|---|---|
| G1 | `DEC-010` (regenerações configuráveis, Balance Engine) | compatível; nenhum registro impõe regeneração menor em combate |
| G2 | `DEC-017` (penalidades configuráveis, sem regressão de nível nem perda de equipamentos permanentes em atividades comuns) | compatível; ponto da perda de XP resolvido por `SRC-072` (sem perda de XP por padrão) |
| G3 | `DEC-009` (evolução, árvores, raridade e desbloqueio, Opção D), `REQ-MONETIZATION` | compatível; “sem habilidades pagas” coincide com a fronteira cosmética |
| G4 | `REQ-LOTE007-NPC-INTELLIGENCE`, `REQ-LOTE007-DAILY-REWARDS` | compatível com ressalva: o registro de recompensas diárias aprova calendário, ausências e recuperação. ponto das recompensas diárias resolvido por `SRC-072` (opcionais, sem punição por ausência) |
| G5 | `REQ-LOTE007-WORLD-MAP` e registros do SimLab | nenhum conflito encontrado |
| G6 | `REQ-MONETIZATION` (`REQ-MON-002`/`003`: duas moedas, Ouro por jogo e comércio legítimo, sem conversão), `DEC-015` | compatível; comércio entre jogadores continua adiado |
| G7 | `REQ-LOTE008-ITEM-CRAFTING` (profissões multidimensionais, fabricação manual, em lote, assistida ou automatizada) | compatível; desmontagem com recuperação parcial e equipamento fabricado competitivo **acrescentam** requisitos que o registro não detalha; materiais e recuperação não podem criar moeda (`REQ-MON-003`) |

## 5. Implementado e aprovado apenas para o futuro

| Implementado e validado automaticamente | Aprovado só como diretriz futura |
|---|---|
| Drops, Ouro e coleta (048-B); clique, `Z`, `V`, animações e drops sem prazo (R1); chão de até 10.000 drops, reserva, suspensão e retomada, 128 transmitidos, avisos (R2) | G1 a G7 acima; particionamento regional (avaliação futura); G2 e G4 com as resoluções de `SRC-072` |

## 6. Planejado para o LOTE-048-C (não iniciado)

- Representação visual de armas e equipamentos.
- Refinamento visual dos ataques correspondentes.
- Painel de informações do inimigo selecionado.

## 7. Confronto com a documentação existente

Sem alteração de decisão `APPROVED` anterior. Os dois pontos abertos (perda de XP em G2 e recompensas diárias em G4) foram resolvidos por `SRC-072`, preservando `DEC-017` e `REQ-LOTE007-DAILY-REWARDS`; nada foi implementado. Comércio, refinamento, raridade avançada e monetização seguem como estavam e não foram implementados.
