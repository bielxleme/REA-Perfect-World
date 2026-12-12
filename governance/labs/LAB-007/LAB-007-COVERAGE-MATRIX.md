# LAB-007 — Matriz sanitizada de cobertura e fidelidade

**Estado:** `PARTIAL / CONSOLIDATED`
**Lote de preparação:** LOTE-010 — aprovado para publicação
**Proveniência:** índice privado de 257 artefatos, SHA-256 `73287F87669087FCFEECC08CE34081AED8ADA3D7BA0968FC6E2C1613058E1D22`; catálogo sanitizado [LAB-007-CONSOLIDATION-CATALOG.md](LAB-007-CONSOLIDATION-CATALOG.md).

Esta matriz distingue cobertura investigativa de fidelidade. Nenhuma linha é uma declaração de fidelidade ao Perfect World original: não há uma implementação PW Reference contra a qual comparar o resultado.

| Dimensão aprovada no LOTE-009 | Cobertura investigativa consolidada | Evidência predominante | Fidelidade demonstrada ao PW Reference | Limitação principal |
|---|---|---|---|---|
| Matemática | `PARTIAL / VALIDATED_SUBSET` | Oráculos offline, catálogo de fórmulas, IRs e testes determinísticos | `NOT_DEMONSTRATED` | Autoridade/origem de regras e casos de runtime ainda incompletos |
| Funcional | `PARTIAL / STATIC_VALIDATED_SUBSET` | Dados, fluxos estáticos, relações e testes offline | `NOT_DEMONSTRATED` | Sem comparação ponta a ponta com referência executável |
| Visual | `PARTIAL / STATIC_CATALOGED` | Catálogos de modelos, texturas, GFX, UI e recursos | `NOT_DEMONSTRATED` | Formatos e composição visual parcialmente conhecidos |
| Espacial | `PARTIAL / DYNAMICALLY_CORROBORATED_WITH_LIMITATIONS` | Catálogo territorial, transformação cartográfica experimental e pares dinâmicos | `NOT_DEMONSTRATED` | `_ftol`, coordenadas negativas, X0/Z0 e identidade do objeto permanecem pendentes |
| Movimentação | `PARTIAL / STATIC_CATALOGED` | Estruturas de mapas, colisão e planejamento de sessão | `NOT_DEMONSTRATED` | Física, colisões, voo, água e navegação requerem evidência adicional |
| Temporal | `PARTIAL / STATIC_CATALOGED` | Estados, intervalos, duração de efeitos e metadados temporais | `NOT_DEMONSTRATED` | Ordem e sincronização em runtime não comparadas |
| Animações | `PARTIAL / STATIC_CATALOGED` | Animações, transições, keyframes, eventos e vínculos visuais | `NOT_DEMONSTRATED` | Reprodução e sincronização com efeitos não comparadas |
| Comportamental | `PARTIAL / STATIC_VALIDATED_SUBSET` | `aipolicy`, `npcgen`, tarefas, criaturas e hipóteses do servidor | `NOT_DEMONSTRATED` | `SRV-13`, `PW-H03`, `libtask.so` e validação de IA/combate pendentes |
| Econômica | `PARTIAL / STATIC_VALIDATED_SUBSET` | Lojas, itens, receitas, missões e oráculos limitados | `NOT_DEMONSTRATED` | Operações autoritativas, persistência e prevenção de duplicação sem validação funcional |
| Interface | `PARTIAL / STATIC_VALIDATED_SUBSET` | DTF, HUD, minimapa, mapa-múndi, handlers e IRs | `NOT_DEMONSTRATED` | Eventos e comportamento em runtime ainda parcialmente desconhecidos |

## Reconciliação de nomenclatura

O planejamento aprovado do LOTE-009 lista **dez** dimensões: matemática, funcional, visual, espacial, movimentação, temporal, animações, comportamental, econômica e interface. A preparação inicial do LOTE-010 havia agrupado temporalidade e animações em uma linha, resultando incorretamente em nove dimensões. Esta correção restaura as duas linhas independentes, sem remover critérios ou alterar suas classificações. A antiga formulação é preservada no histórico de preparação como divergência corrigida, não como interpretação do LOTE-009.

## Regras de interpretação

- `PARTIAL` descreve o alcance da investigação e não a qualidade de uma reconstrução.
- `VALIDATED_SUBSET` significa que testes controlados validaram somente o subconjunto descrito na evidência.
- `NOT_DEMONSTRATED` é obrigatório enquanto não houver comparação efetiva com uma PW Reference autorizada.
- Hipóteses, expressões `EXPERIMENTAL` e resultados de engenharia reversa não são promovidos a regras oficiais por esta matriz.
