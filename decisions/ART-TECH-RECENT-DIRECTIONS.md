# Direções artísticas e tecnológicas recentes

**Fonte:** `SRC-122`, síntese aprovada do proprietário em 27/12/2026; não é transcrição literal nem substitui arquivos de vídeo ausentes do repositório.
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

## Duplicidades evitadas e pendências

- Clima, estações e ciclo dia/noite continuam exclusivamente em GD32; ATD-04 não cria outro sistema climático.
- ATD-06 não substitui SND-12: amplia a mesma disciplina de proveniência para receitas e variantes artísticas; política sonora permanece intacta.
- VFX-01–12, CHR-01–12 e laboratórios associados não foram recriados sem seus registros-fonte consolidados. Quando disponíveis, deverão ser conciliados sem renumerar ATD-01–07.
- Nenhum exemplo de efeito, elemento, equipamento, portal, valor de orçamento ou protótipo visual é especificação final.
- POCs de ferramentas externas devem testar Godot 4.7.2, Windows, renderer Compatibility, supervisor e limites de recursos antes de qualquer integração.
- ATD-08/09 não autorizam IA externa em jogo, seleção oculta de dados, conjuração automática, automação em segundo plano, parâmetros de balanceamento ou alteração de contratos/saves. Exemplos visuais, nomes, custos e limiares são ilustrativos.

## Publicação do LOTE056

`SRC-122` confirma a publicação efetiva em `aa693507c0f60554ebba73bfe210e4a2ffc19820`, tag `v0.1.84-lot056`. O encerramento local anterior continua histórico; D56-01–D56-07 permanecem `PROPOSED` e não são promovidas por esta publicação.
