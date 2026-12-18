# LOTE-043 — Estratégia híbrida D por componente

**Estado:** `APPROVED / DOCUMENTATION_ONLY / NOT_AUTHORIZED_TO_IMPLEMENT`
**Fonte:** `SRC-053` — autorização explícita do proprietário para a estratégia híbrida D.
**Base decisória:** DEC-024, DEC-025, DEC-026, DEC-027, D35-01–D35-07, GOV-004, GOV-005, [roadmap e gates](ROADMAP-AND-GATES.md) e [REQ-MONETIZATION](../../decisions/REQ-MONETIZATION.md).

## Regra de escolha

Para cada componente, avaliar nesta ordem: **A** reutilizar componente próprio/autorizado; **B** adaptar componente legitimamente reutilizável; **C** converter formato/recurso autorizado quando necessário; **D** desenvolver componente original se as alternativas anteriores não forem adequadas. A escolha não é automática: exige compatibilidade, procedência, licença, segurança, desempenho, manutenção, custo e integração comprovados. Dados, código, assets e regras proprietárias de jogos de referência não são recriados ou incorporados sem autorização e compatibilidade demonstrada.

## Matriz prática

| Sistema | Estratégia recomendada | Reaproveitamento comprovado | Dependências e investigação | Decisão prática |
|---|---|---|---|---|
| Contratos, CI e contenção | A | B1, `rea.*`, CI local e perfil Econômico; correções LOTE-041 | Manter validação independente e rotas de processo autorizadas | Reutilizar sem ampliar a garantia de contenção. |
| Game Core, entidades, combate e XP | A + D | B2 sintético, inteiros exatos, fórmulas plugáveis `EXPERIMENTAL` | Fórmulas autoritativas do servidor e fidelidade PW são parciais | Reutilizar a arquitetura/testes; desenvolver regras próprias até validação do PW Reference. |
| Persistência local | A | B3, SQLite WAL, `rea.save`, migração e recuperação | Direitos comerciais e sincronização futura não fazem parte do save atual | Reutilizar para jogo local; separar qualquer serviço comercial futuro. |
| Simulation Lab | A | B4, sementes, relatório, replay e checkpoint | Modelo econômico/comercial ainda inexistente | Reutilizar apenas para hipóteses e testes futuros autorizados. |
| Cliente, HUD e interação | A + D | B5, cliente Godot, host separado, protocolo e testes; P06 aceito com ressalvas | Conteúdo, UX final, acessibilidade e arte final requerem trabalho próprio | Reutilizar infraestrutura; criar UI/arte original. |
| Editor/Studio (B6) | D, posteriormente | DEC-024 e contratos conceituais; nenhuma implementação B6 | Necessidade do primeiro marco não demonstrada | Não iniciar nem tratar como pré-requisito da demonstração jogável. |
| Dados estruturais autorizados | A + B + C, condicionado | TK-00–04 e TK-03 E01–E12 privados, com IRs e proveniência | Uso depende de fonte, hash, licença e autorização por conjunto | Reutilizar somente ferramentas/IR autorizadas; converter apenas o recorte do caminho crítico. |
| Região, spawns e placements do PW Reference | C, condicionado | A1 selecionou região/classe; E06 estrutural existe privadamente | T1–T4, especialmente spawn confirmável, continuam parciais | Próximo passo da Frente A: A1-R, em leitura privada autorizada. |
| Habilidades e regras autoritativas | C + D | Catálogos estáticos e B2 reutilizáveis | H1 e F2 continuam `PENDING/PARTIAL`; servidor é autoridade | Investigar uma habilidade mínima só com autorização; implementar oráculo/regras próprias até evidência suficiente. |
| Terreno, colisão, modelos, GFX e áudio | D no marco inicial; C futuro | Catálogos e formatos parciais; nenhum asset redistribuível | TK-06–10, colisão e fidelidade visual permanecem parciais | Usar marcadores e recursos originais; conversão futura somente se necessária e autorizada. |
| Economia, monetização e direitos | D, futuro condicionado | REQ-MON-001..014 documental; B3 separa persistência | Juridicidade, provedores, segurança, parâmetros e serviços pendentes | Não integrar ao marco inicial; não alterar fórmulas, saves ou gates. |
| Multiplayer, migração e sincronização | D, futuro | Contratos e arquitetura local são reutilizáveis como base | Política de confiança, conflitos, custos e capacidade não definidos | Manter fora do caminho crítico e não migrar progresso local automaticamente. |

## Evidência e limites

- **Comprovado:** infraestrutura sintética B1–B5, persistência local, Simulation Lab, cliente gráfico experimental, Toolkit estrutural e seus limites publicados.
- **Parcial:** IRs privadas, fórmulas/autoridade de servidor, território, spawn, habilidade, arma e relações entre conjuntos.
- **Não comprovado:** fidelidade a PW Reference, licenças de terceiros, conversão de assets, economia comercial, sincronização, migração e multiplayer.
- **Proibido por esta estratégia:** usar equivalência numérica de IDs como prova de relação, tratar exemplos/expressões experimentais como regras oficiais, ou criar conteúdo proprietário de referência.

## Ordem mínima e segura até a versão própria

1. **A1-R:** localizar a IR privada E06 já produzida, confirmar ou substituir a criatura do recorte e registrar a lacuna da arma, sem nova extração.
2. **A2:** somente após autorização, investigar uma habilidade inicial e registrar evidência/limite.
3. **A3–A4:** converter o recorte autorizado e especificar os seis comportamentos por dimensão de fidelidade.
4. **A5:** reconstruir o PW Reference inicial separado do REA e preparar o dossiê para `GATE-001`.
5. Após aprovação humana do `GATE-001`, adaptar rastreadamente o recorte à infraestrutura B1–B5 (`0.0.1-G`), então submeter `GATE-002`.

B1–B5 reduzem custo e risco, mas não atravessam o `GATE-001` enquanto usam dados sintéticos. B6, monetização, conversores não críticos, assets, multiplayer e serviços comerciais permanecem fora dessa rota.

## Critérios para cada escolha futura

Toda adoção A/B/C/D deve registrar: origem e licença; hash/procedência quando houver fonte; compatibilidade de contrato; superfície de segurança; medição de recursos dentro do perfil autorizado; manutenção/saída; testes determinísticos; campos desconhecidos; e impacto nos gates. Se um desses pontos for desconhecido e for material ao consumidor do componente, a decisão fica `PENDING` e aplica-se D com conteúdo próprio ou o componente é adiado.
