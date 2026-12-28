# Direções artísticas e tecnológicas recentes

**Fontes:** `SRC-122`, `SRC-124` e `SRC-125`, sínteses aprovadas do proprietário em 27/12/2026; não são transcrições literais nem substituem arquivos de vídeo ausentes do repositório.
**Estado de cada item:** `APPROVED_CONCEPTUALLY / NOT_AUTHORIZED_TO_IMPLEMENT`.

Este registro complementa ART-01–12, SND-01–12, ANI-01–12, GD32, GD51, GD60, GD83–GD91, EVO-05/10/13–17, NAV-01–12 e UI/UX 07–10. Não cria requisitos numéricos, assets oficiais, regras autoritativas, dependências ou mudança de gates. Os registros CHR, VFX, WLD, ENV e ARC mencionados na solicitação não existem como decisões consolidadas nesta árvore; não foram reconstruídos por inferência.

| ID | Classificação | Diretriz aprovada e limites |
|---|---|---|
| ATD-01 | Complemento de ART-11, SND-09 e ANI-10–12 | Produção híbrida de VFX: componentes procedurais reutilizáveis, bibliotecas licenciadas, criação manual, automação por IA e editor visual. Toda ferramenta, asset, modelo e output permanece sujeito a licença, POC e autorização específica. |
| ATD-02 | Complemento de GD87, EVO-17, NAV e ANI | Perspectivas configuráveis: terceira pessoa padrão, primeira pessoa, ombro, elevada e foto, com conforto/acessibilidade. Personagens, equipamentos, animações e efeitos devem considerá-las; apresentação não altera regras autoritativas, movimento ou combate. |
| ATD-03 | Complemento de GD51, GD60, SND-10–11 e ART-10 | Predefinições gráficas, intensidade por categoria, ajuste de desempenho, redução de flashes e prioridade de efeitos relevantes, sem omitir indicadores essenciais de combate. Critérios, perfis e limites são `PENDING`. |
| ATD-04 | Novo complemento transversal de ART-06/09 e GD32 | Física ambiental híbrida para vegetação, água, poeira, pegadas, roupas, cabelos e objetos reativos. A física decorativa fica rigorosamente separada da física autoritativa. |
| ATD-05 | Nova decisão conceitual | Destruição ambiental seletiva: efeitos temporários, objetos pequenos e alterações estruturais específicas; deformação avançada é estudo futuro. Modelos fraturados e limites de desempenho exigem avaliação/POC. |
| ATD-06 | Complemento de ART-12, SND-12, GD81, GD91–93 | Pipeline artístico incremental: receitas versionadas, seeds quando suportadas, hashes, dependências, cache, checkpoints, invalidação seletiva, variantes, rastreabilidade e aprovação humana. Não altera a CI funcional nem promove uma receita a asset oficial. |
| ATD-07 | Complemento de ART-10/12, GD89–91 e EVO-10/13 | Qualidade artística com capturas de referência, regressão visual, cenas controladas, tolerâncias por renderer/hardware, orçamento por asset, revisão independente por IA e aceite humano. Suítes artísticas pesadas devem permanecer separadas da CI funcional quando possível. |
| ATD-08 | Nova decisão conceitual; complemento de GD15–16, GD41–43, GD50, NAV-06 e UI/UX 07-B | Assistente de conjuração contextual: identifica situações e recomenda somente habilidades aprendidas/aplicáveis, com nome, ícone, finalidade, justificativa e alternativas. Considera estados, aprisionamento/atordoamento, vida/energia, recarga, alcance, alvo, resistências/imunidades, restrições e preferências de build. Pode destacar a barra e oferecer atalho configurável, níveis de assistência, avisos e desativação total. Usa regras determinísticas locais, recomenda sem conjurar e preserva a autoridade do Core. |
| ATD-09 | Nova decisão conceitual; complemento de GD78, GD15–16, GD41–43, NAV-04 e ATD-08 | Sistema inteligente de macros: editor visual de sequências, arraste, salvamento, edição e atalhos; condições apenas sobre estados conhecidos. Políticas de pular/aguardar/interromper respeitam regras válidas. A ativação inicial é manual, o cancelamento é imediato e cada pedido continua sujeito a custo, recarga, conjuração, interrupção, estado, alvo e requisitos validados pelo Core. Automação autônoma, repetição contínua e políticas competitivas PvP seguem `PENDING` e exigem aprovação própria. |
| ATD-10 | Complemento de ART-11–12, SND-05/09/12, ANI-03–04/10–12 e ATD-01 | Produção híbrida integrada de animações, VFX e SFX, com laboratório de habilidades, cinematográficas em tempo real e batalhas de chefes multifásicas. Apresentação, laboratório e cinematográficas não substituem o Core, nem autorizam mecânicas, assets, ferramentas ou produção. |
| ATD-11 | Complemento de ART-01/10, SND-01–05, ANI-03–04 e ATD-01/03 | Identidade audiovisual por elemento, finalidade, classe, intensidade e evolução, combinando cores, formas, movimentos e sons. Catálogo de elementos, sons, valores e associações é `PENDING`; acessibilidade não pode depender só da cor. |
| ATD-12 | Complemento de ART-11, ANI-03–04/10–11, SND-05/09 e ATD-01 | Evolução audiovisual procedural das habilidades, com transformações especiais em marcos de maestria e limites de complexidade gráfica. Não cria maestria, fórmulas ou efeitos de gameplay; esses sistemas dependem de aprovação própria. |
| ATD-13 | Complemento de GD73–74, ANI-08 e ATD-11 | Personalização cosmética de habilidades, sem vantagem competitiva. Elegibilidade, aquisição, vínculo, licenças e separação visual/funcional permanecem `PENDING`. |
| ATD-14 | Complemento de ATD-04–05, ART-06/08–09, GD32 e GD44 | Interações ambientais visuais e funcionais seletivas. A consequência de gameplay é sempre autoritativa no Core; efeitos visuais não declaram estado, dano, navegação ou coleta. |
| ATD-15 | Complemento de GD44, GD48–49, GD53, ATD-08 e ATD-11 | Sinergias elementais, táticas, individuais e coletivas integradas à recomendação contextual. Fórmulas, gatilhos, prioridade, PvP e qualquer execução automática são `PENDING`; a recomendação não decide nem aplica sinergia. |
| ATD-16 | Complemento de GD52, GD76–77, UI/UX 07-B, ATD-08–09 e GD92–93 | Enciclopédia inteligente de habilidades integrada ao assistente de builds, recomendações e macros. Usa dados oficiais locais e evita spoilers; não cria dados autoritativos, sugestão obrigatória ou automação. |
| ATD-17 | Complemento de GD50, GD70, GD75–77, EVO-10 e ATD-06 | Campo de treinamento isolado da progressão oficial, simulador de builds e testes configuráveis. Avaliar reaproveitamento do SimLab sem confundir ferramenta do jogador, laboratório Studio e validação de CI; recompensas, importação, persistência e limites são `PENDING`. |
| ATD-18 | Complemento de GD80, GD90, UI/UX 08/10 e ATD-07 | Relatórios inteligentes pós-combate: estatísticas, histórico, pontos positivos, oportunidades de melhoria e comparações. Processamento local/determinístico, dados sanitizados e apresentação opcional; métricas, retenção e comparativos são `PENDING`. |
| ATD-19 | Complemento de GD56, GD80–81, UI/UX 08/09 e ATD-18 | Diário inteligente de evolução com indicadores históricos, conquistas, metas pessoais, comparativos e armazenamento otimizado. É opcional/offline; formatos, retenção, privacidade e sincronização são `PENDING`. |

## Duplicidades evitadas e pendências

- Clima, estações e ciclo dia/noite continuam exclusivamente em GD32; ATD-04 não cria outro sistema climático.
- ATD-06 não substitui SND-12: amplia a mesma disciplina de proveniência para receitas e variantes artísticas; política sonora permanece intacta.
- VFX-01–12, CHR-01–12 e laboratórios associados não foram recriados sem seus registros-fonte consolidados. Quando disponíveis, deverão ser conciliados sem renumerar ATD-01–07.
- Nenhum exemplo de efeito, elemento, equipamento, portal, valor de orçamento ou protótipo visual é especificação final.
- POCs de ferramentas externas devem testar Godot 4.7.2, Windows, renderer Compatibility, supervisor e limites de recursos antes de qualquer integração.
- ATD-08/09 não autorizam IA externa em jogo, seleção oculta de dados, conjuração automática, automação em segundo plano, parâmetros de balanceamento ou alteração de contratos/saves. Exemplos visuais, nomes, custos e limiares são ilustrativos.
- ATD-10–19 não autorizam progressão, recompensa, fórmula, estatística, persistência, integração com SimLab, cinematic/editor, macro ou mudança de combate. Prototipagem visual candidata — painel **Ruptura de Correntes**, relatório pós-combate e diário de evolução — não é asset, interface ou requisito aprovado.

## Publicação do LOTE056

`SRC-122` confirma a publicação efetiva em `aa693507c0f60554ebba73bfe210e4a2ffc19820`, tag `v0.1.84-lot056`. O encerramento local anterior continua histórico; D56-01–D56-07 permanecem `PROPOSED` e não são promovidas por esta publicação.

## Publicação das consolidações ATD-01–19 (`SRC-127`)

ATD-01–09 foram publicadas em `5e43ec76dd4a86f93a8706aac37fcf9d2a9106d3` e ATD-10–19 em `582274b73d6fdbfa1c7328b4fb104b253b7c7893` (27/12/2026), em `origin/main`, sem tag, somente documentação. Os estados não mudam: `APPROVED_CONCEPTUALLY / NOT_AUTHORIZED_TO_IMPLEMENT`; D56-01–D56-07 seguem `PROPOSED`. Registro feito junto do [LOTE057](LOT-057-DECISIONS.md), que não implementa nenhuma dessas direções.
