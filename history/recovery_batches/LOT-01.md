# LOT-01 — Mensagens iniciais e DEC-001 a DEC-005

**Checkpoint:** `CP-LOT-01-2026-12-03`  
**Estado do lote:** PARTIAL — elementos diretamente visíveis foram recuperados de fonte primária, mas não há exportação cronológica, anexos ou código-fonte original.  
**Fonte primária:** SRC-005 — conversa original em sessão autenticada do responsável, consultada em 03/12/2026.  
**Fonte de preservação anterior:** SRC-001 — `REA_PERFECT_WORLD.md`.

## Método e limites

O histórico foi percorrido pela interface autenticada, que virtualiza mensagens antigas. Foram confirmadas as mensagens iniciais, o cartão do documento mestre e as escolhas/respostas de DEC-001 a DEC-005. Este arquivo é um inventário normalizado daquilo que ficou visível; não é uma cópia literal da conversa nem substitui a exportação sanitizada.

Nenhuma credencial, URL privada, imagem externa, anexo ou código de componente foi persistido.

## Inventário por mensagem visível

| ID | Posição / autor | Classificação | Conteúdo recuperado e vínculo |
|---|---|---|---|
| LOT1-M001 | abertura, segunda-feira 09:32 — responsável | RECOVERED_ORIGINAL | Ideia de um RPG 3D de mundo aberto inspirado na experiência clássica de Perfect World; estudo inicial de comportamento, substituição progressiva de conteúdo proprietário, níveis sem teto, mundo offline habitado por jogadores artificiais e independência dos demais projetos. |
| LOT1-M002 | resposta à abertura — assistente | RECOVERED_ORIGINAL | Documento mestre “Projeto REA — Perfect World”, com visão, pilares, metodologia, sistemas a estudar, roadmap, regras REA-01 a REA-13, tecnologias candidatas e artefatos interativos iniciais. Os detalhes estão inventariados abaixo. |
| LOT1-M003 | pedido de exportação documental — responsável | RECOVERED_ORIGINAL | Solicitou um `.md` que registrasse o discutido e fosse atualizado quando decisões mudassem. |
| LOT1-M004 | resposta documental — assistente | METADATA_ONLY | Cartão visível de `REA_PERFECT_WORLD.md`, Markdown, 26 KB, versão 0.1.0, “30/11/2026 — Documentação inicial”. O botão de download não produziu arquivo local verificável. |
| LOT1-M005 | pré-decisões, segunda-feira 17:58 — responsável | RECOVERED_ORIGINAL | Pediu preservação das fórmulas e perguntou o que poderia ser decidido enquanto o Work estivesse indisponível. |
| LOT1-M006 | pré-decisões — assistente | RECOVERED_ORIGINAL | Propôs preservar fórmulas sem descarte silencioso, apresentou a primeira matriz de decisões e o protótipo de DEC-001. |
| LOT1-M007 | DEC-001 — responsável | RECOVERED_ORIGINAL | “Sobre a decisão DEC-001, escolho a opção C.” |
| LOT1-M008 | DEC-001 — assistente | RECOVERED_ORIGINAL | Aprovou C — Liberdade com afinidades; confirmou as 18 combinações iniciais e apresentou DEC-002. |
| LOT1-M009 | DEC-002 — responsável | RECOVERED_ORIGINAL | “Sobre a decisão DEC-002, escolho a opção D.” |
| LOT1-M010 | DEC-002 — assistente | RECOVERED_ORIGINAL | Aprovou D — Sistema híbrido de afinidades; exibiu a tabela experimental e o simulador de evolução das espécies; apresentou DEC-003. |
| LOT1-M011 | DEC-003 — responsável | RECOVERED_ORIGINAL | “Sobre a decisão DEC-003, escolho a opção B.” |
| LOT1-M012 | DEC-003 — assistente | RECOVERED_ORIGINAL | Aprovou B — três arquétipos com nomes e identidades originais; apresentou DEC-004. |
| LOT1-M013 | DEC-004 — responsável | RECOVERED_ORIGINAL | “Sobre a decisão DEC-004, escolho a opção C.” |
| LOT1-M014 | DEC-004 — assistente | RECOVERED_ORIGINAL | Aprovou C — seis classes iniciais com expansão planejada; exibiu o simulador de expansão e apresentou DEC-005. |
| LOT1-M015 | DEC-005 — responsável | RECOVERED_ORIGINAL | “Sobre a decisão DEC-005, escolho a opção D.” |
| LOT1-M016 | DEC-005 — assistente | RECOVERED_ORIGINAL | Aprovou D — sistema híbrido extensível de atributos; introduziu apenas como proposta EXPERIMENTAL a futura DEC-006 e seus modelos de progressão. |

As respostas completas ficaram visíveis na interface, mas não foram salvas como transcrição bruta neste diretório. Os registros individuais preservam o texto mecânico de SRC-001 e apontam para esta evidência primária complementar: [DEC-001](../../decisions/DEC-001.md), [DEC-002](../../decisions/DEC-002.md), [DEC-003](../../decisions/DEC-003.md), [DEC-004](../../decisions/DEC-004.md) e [DEC-005](../../decisions/DEC-005.md).

## Decisões recuperadas

| Decisão | Escolha original observada | Conteúdo confirmado | Estado documental |
|---|---|---|---|
| DEC-001 | C — Liberdade com afinidades | Toda espécie poderá acessar toda classe; características naturais preservam identidade; três espécies e seis classes formam 18 combinações iniciais. | APPROVED; registro PARTIAL; escolha/resposta RECOVERED_ORIGINAL |
| DEC-002 | D — Sistema híbrido | Atributos iniciais diferenciados, bônus naturais permanentes controlados e capacidades biológicas exclusivas. | APPROVED; registro PARTIAL; escolha/resposta RECOVERED_ORIGINAL |
| DEC-003 | B — Três arquétipos com nomes e identidades originais | Arquétipos humano, alado e selvagem permanecem somente como referência interna; identidade, aparência, origem e cultura devem ser próprias, seculares e expansíveis. | APPROVED; registro PARTIAL; escolha/resposta RECOVERED_ORIGINAL |
| DEC-004 | C — Seis classes iniciais com expansão planejada | Combatente, Manipulador, Atirador, Restaurador, Colosso e Domador são nomes/arquétipos provisórios; novas classes precisam passar pelo Balance Engine e pelo Simulation Lab. | APPROVED; registro PARTIAL; escolha/resposta RECOVERED_ORIGINAL |
| DEC-005 | D — Sistema híbrido extensível | Quatro atributos fundamentais (STR, AGI, INT, VIT) alimentam o Balance Engine; atributos secundários, competências, proficiências, profissões e habilidades podem evoluir separadamente. | APPROVED; registro PARTIAL; escolha/resposta RECOVERED_ORIGINAL |

## Fórmulas e propostas observadas

As fórmulas abaixo apareceram na continuação da resposta de DEC-005 como preparação de DEC-006. Portanto, **não são fórmulas aprovadas de produção**; continuam `EXPERIMENTAL` no [catálogo matemático](../../mathematics/FORMULA_CATALOG.md).

| ID existente | Expressão observada | Situação |
|---|---|---|
| FML-001 | `XP(L) = 100 × L^1,65`, generalizada como `XP(L) = a × L^b`; no exemplo visível, `L=100`, `a=100`, `b=1,65` produzia cerca de `199.526 XP`. | EXPERIMENTAL; proposta para DEC-006 |
| FML-002 | `P(L) = 100 + 180 × ln(1 + L/10)`. | EXPERIMENTAL; proposta de crescimento logarítmico |

Nenhuma fórmula de DEC-005 foi alterada, substituída ou promovida durante esta recuperação.

## Componentes interativos e artefatos observados

| ID | Elemento observado | Dados recuperados | Classificação | Lacuna / ação |
|---|---|---|---|---|
| SIM-INIT-PROG-001 | Simulação de progressão ilimitada do documento mestre | nível visível 100; XP 199.526; índice de poder base 532. | METADATA_ONLY | Limites, passos, fórmula, código e dados-fonte não recuperados. |
| SIM-INIT-SCHEDULE-001 | Simulador de prazo de desenvolvimento | seletores 4/8/12/24 h/dia; 8 h/dia selecionado; 4,6 e 12,5 meses; 137/256/374 dias. | RECOVERED_ORIGINAL para os valores exibidos | Lógica e código não expostos; estimativas são preliminares. |
| SIM-SPECIES-001 | Simulador de evolução das espécies, DEC-002 | nível inicial visível 1; escala mostrada até 1.000; distribuição equilibrada de cinco pontos por nível; tabela inicial 5/5/5/5, 3/9/5/3 e 7/3/3/7. | RECOVERED_ORIGINAL para valores/descrição visíveis | Passo real, todos os estados e código permanecem PENDING_EXPORT. |
| SIM-CLASS-EXPANSION-001 | Simulador de expansão, DEC-004 | padrão: 3 espécies, 6 classes, 18 combinações e +0%; botão “Restaurar configuração inicial”. | RECOVERED_ORIGINAL para estado visível | A [reconstrução independente](../../simulations/SIM-CLASS-EXPANSION-001.md) é RECONSTRUCTED_PARTIAL; não é o código original. |
| SIM-ATTRIBUTE-SPECIALIZATION-001 | Simulador de especialização, proposta em DEC-004 | nível 100; 495 pontos conquistados; total 515; distribuição equilibrada 129/129/129/128; competências ilustrativas 20/20/30/35. | METADATA_ONLY | Outros objetivos automáticos, limites e cálculo completo não foram recuperados. |

## Referências visuais, tabelas e diagramas

- O documento mestre exibiu imagens de referência de Perfect World e diagramas de arquitetura, população artificial e prazo; nenhum arquivo, URL, autoria ou licença foi preservado.
- DEC-003 exibiu cartões visuais de referência para os três arquétipos de espécies. DEC-004 exibiu seis cartões de referência de classes. Foram usados somente como referência visual; os modelos finais permanecem pendentes.
- As tabelas textuais de atributos iniciais, arquétipos, alternativas e status ficaram visíveis. Seus valores aprovados e experimentais foram separados neste lote; arquivos editáveis originais de tabela não foram recuperados.
- Todo material visual permanece `METADATA_ONLY` ou `PENDING_EXPORT`; consulte [RECOVERY_REGISTER.md](../../visual_references/RECOVERY_REGISTER.md).

## Lacunas registradas para este lote

1. Transcrição bruta, identificação cronológica exata e anexos de LOT1-M001 a LOT1-M016.
2. Download verificável do `REA_PERFECT_WORLD.md` histórico, apesar de seu cartão de metadados estar visível.
3. Código, limites, incrementos, persistência e estados completos dos cinco componentes interativos inventariados.
4. Arquivos de imagens, URLs, autores, contexto e licenças das referências visuais.
5. Valores definitivos de afinidades, atributos, coeficientes e relações matemáticas; os exemplos permanecem EXPERIMENTAL ou PROPOSED.

Essas lacunas correspondem aos acréscimos em [RECOVERY_GAPS.md](../RECOVERY_GAPS.md) e não devem ser preenchidas por inferência.

## Próximo ponto de retomada

**Lote seguinte:** LOT-02 — DEC-006 a DEC-010.  
**Primeiro alvo:** resposta de DEC-006 e seus laboratórios de progressão, preservando as distinções entre fórmulas EXPERIMENTAL, controles visíveis e decisão APPROVED.
