# Decisões do proprietário — Encerramento do LOTE-050-A (R1 e R2), decisões conceituais GD9–GD29 e prioridade técnica de CI retomável

**Fonte:** `SRC-088`, autorização do proprietário (22/12/2026), sobre o commit `94439326dcdaa6f71615f535442b44201f61633b`.
**Estado do encerramento:** `HUMAN_ACCEPTANCE_RECORDED / REPRODUCIBLE_CI_PASSED / VERIFIED_WITH_CAVEATS`.
**Estado das decisões de gameplay (`GD9`–`GD29`):** `APPROVED / NOT_IMPLEMENTED`. São aprovações conceituais: valores, fórmulas, coeficientes, nomes adicionais e balanceamento permanecem `PENDING`, e cada eventual implementação exige lote próprio, autorização explícita e validação.
**Estado das propostas operacionais (CI retomável e recomendações multi-IA):** `PROPOSED`, distintas das decisões aprovadas e sem autorização automática de implementação.

Este registro complementa [LOTE-050-A](LOT-050-A-DECISIONS.md) e [seu registro de consolidação](../history/LOT-050-A-CONSOLIDATION.md) sem apagá-los. Não cria identificadores `DEC-033+` e não modifica nem sobrescreve decisões anteriores.

## 1. Encerramento documental do LOTE-050-A, R1 e R2

### 1.1. Aceite humano geral

O proprietário registrou aceite humano geral satisfatório para o `LOTE-050-A`, o `R1` (apresentação visual da derrota no cliente) e o `R2` (aproximação determinística para habilidades dependentes de alvo e modo híbrido opcional da Onda de Impacto com margem experimental e execução sem alvo).

Trata-se de parecer humano geral (`HUMAN_ACCEPTANCE_RECORDED / VERIFIED_WITH_CAVEATS`): **nenhum resultado individual é inferido** para os itens `NV01`–`NV10` do roteiro manual nem para medições não relatadas.

### 1.2. CI reproduzível completa manual sobre `94439326dcdaa6f71615f535442b44201f61633b`

A CI reproduzível completa foi executada manualmente pelo proprietário sobre o commit `94439326dcdaa6f71615f535442b44201f61633b`, cobrindo integralmente `050-A`, `R1` e `R2`:

| Indicador | Resultado reportado pelo proprietário |
|---|---|
| Veredito geral | **PASS em 121 etapas** |
| Core (`Rea.Core.Tests`) | **565/565** |
| Persistência (`Rea.Persistence.Tests`) | **146/146** |
| SimLab (`Rea.SimLab.Tests`) | **53/53** |
| Validação independente (`validate_contracts.py`) | **1.809/1.809** |
| SimLab independente (`validate_simlab.py`) | **644/644** |
| Godot Vitality (`godot-vitality`) | **71 verificações, 0 divergências** |
| Build reproduzível | **PASS, 0 avisos e 0 erros** |
| Tempo acumulado das etapas | **1.794,7 segundos** |
| Memória livre mínima reportada | **3.292 MiB** |
| Pico de memória por job | **398,9 MiB** |
| Processos remanescentes ao término | **0** |
| Pacotes vulneráveis detectados | **0 (nenhum)** |

### 1.3. Histórico preservado de falhas, correções, checkpoints, trocas de executores e processos órfãos

Todo o histórico técnico e operacional do lote permanece integralmente preservado em [history/LOT-050-A-CONSOLIDATION.md](../history/LOT-050-A-CONSOLIDATION.md) e [SOURCE_INVENTORY.md](../SOURCE_INVENTORY.md) (`SRC-079` a `SRC-088`), sem reescrita retroativa:

- **Execuções iniciais do 050-A (`SRC-079`):** bloqueio inicial da linha de base por memória livre insuficiente (`1.304 MiB`), interrupção da 1ª execução do lote pelo executor na etapa `loot-end-to-end` por memória baixa do sistema (após 82 etapas aprovadas), detecção de 1 divergência de previsão no salto da volta na 2ª execução e correção em `client/prediction.gd` validada na 3ª execução (`121` etapas).
- **Iterações e correções do R2 (`SRC-080`–`SRC-086`):** rejeição humana inicial por `Rea.Core.dll` desatualizado no host carregado pelo Godot e previsão com `range = 0` (`SRC-081`); duas falhas de build manual por `CS8602` corrigidas com guarda explícita e introdução do campo opcional `EXPERIMENTAL` `approachSelectedTarget` restrito à Onda de Impacto (`SRC-082`); refinamento pós-ressalvas com `approachMargin` `EXPERIMENTAL` de `1 m` contra alvo móvel e queda para conjuração local quando a seleção existente já é inelegível (`SRC-083`, aceito em `SRC-084`); regressão no golden `abilities-fight` (`LEVEL_TOO_LOW` no comando 23 causado no tick 169 por limpeza incondicional de ordem substituta em `Abilities.Land`, corrigida em `SRC-085`); reconciliação de downgrade de contratos, validadores independentes e geradores (`make_region.py --check`) retomada sob `SRC-086`.
- **Correção `godot-humanoid` (`SRC-087`):** após 101 etapas aprovadas sobre `cdf1e6e`, a suíte `godot-humanoid` exigia que o percurso normal de locomoção passasse pelo estado exclusivamente visual `defeat` introduzido pelo R1; o percurso original foi preservado e a derrota visual passou a ter verificação isolada pelo contrato público (`159` verificações, `0` divergências).
- **Checkpoints locais preservados:** `refs/checkpoints/lot-050-a-r2-migration-validator` (`126ac46f9736fe1d104c115e0acf22fd7abdea13`) e `refs/checkpoints/lot-050-a-godot-humanoid-defeat-coverage` (`0c1d3442539976b8b8aec9a89732d330b5f2ebe3`).
- **Trocas de executores e continuidade multi-IA:** transições supervisionadas entre executores (`Claude Code`, `Codex/Work` e `Antigravity`, sob gestão do `ChatGPT` e aprovação do proprietário) motivadas por limites de cota/sessão e interrupções externas, preservando alterações pendentes em checkpoints antes de prosseguir.
- **Processos órfãos:** quatro processos `godot.exe --headless --suite vitality` antigos (de 21/12/2026) foram identificados durante `SRC-087`, reportados ao proprietário e encerrados somente após reconfirmação explícita; na CI reproduzível final sobre `9443932`, o número de processos remanescentes foi `0`.

### 1.4. Parâmetros `EXPERIMENTAL` e decisões pendentes preservadas

- Permanecem `EXPERIMENTAL` todos os parâmetros do `050-A`, `R1` e `R2`, incluindo: taxas e intervalo de regeneração (`3` de vida e `2` de energia a cada `90` ticks / `3 s`), atraso de volta (`150` ticks / `5 s`), fração de vida no retorno (`revival.life = 500`, `50%`), modificador `recovery`, coordenadas do *Acampamento da Ilda*, `approachSelectedTarget` e a margem `approachMargin` de **1 m** da Onda de Impacto.
- Permanece aberto para avaliação futura do proprietário (`PENDING`) o ponto registrado na limitação #1 de [LOT-050-A-DECISIONS.md](LOT-050-A-DECISIONS.md#limitações-conhecidas): cair com menos de `50%` da vida devolve `50%` após a espera e o retorno ao ponto seguro.
- As demais limitações conhecidas do `050-A` (pontos apenas do catálogo, espera com ponto ocupado, vitalidade exibida para o primeiro personagem, regeneração ainda sem atributos/classes/equipamentos, ausência de animação específica de ressurgimento e homonímia entre o atributo `recovery` e a habilidade `recovery`), a proposta de governança `P4` (`PROPOSED`) e o sublote `LOTE-050-B` (**não iniciado**) permanecem inalterados.

## 2. Decisões conceituais de gameplay (`GD9`–`GD29`)

Todas as decisões abaixo são registradas como **`APPROVED / NOT_IMPLEMENTED`** no escopo conceitual.

**Invariantes obrigatórias transversais (`GD9`–`GD29`):**
1. **Offline-first:** funcionamento local completo no modo individual sem exigir conta online ou conexão permanente (`REQ-MON-013`).
2. **Ausência de Pay-to-Win:** separação rígida entre economia jogável (Ouro) e cosmética, sem venda de poder, progressão, equipamentos de combate, vantagens de refinamento, automação privilegiada ou conveniência exclusiva paga (`REQ-MON-001` a `REQ-MON-009`).
3. **Ausência de punições por inatividade:** sem perda de progresso, penalidade ou regressão por ficar ausente do jogo (`SRC-072`).
4. **Independência da progressão principal:** sistemas opcionais, sociais, competitivos, cosméticos, de habitação, eventos ou automação não bloqueiam nem substituem a progressão principal jogável solo/offline.
5. **Parametrização pendente:** valores numéricos, fórmulas, coeficientes, probabilidades, limites, catálogos e balanceamento permanecem **`PENDING`** (e, quando prototipados no futuro, `EXPERIMENTAL` até validação pelo Balance Engine / Simulation Lab e aprovação humana).

| ID | Tema | Conteúdo conceitual aprovado | Estado |
|---|---|---|---|
| GD9 | Masmorras e chefes | Masmorras fixas e escaláveis, chefes com fases e mecânicas estratégicas, desafios opcionais e recompensas proporcionais | `APPROVED / NOT_IMPLEMENTED` |
| GD10 | Personalização e aparência | Personalização física e cosmética, presets salvos e aparência visual independente dos equipamentos equipados | `APPROVED / NOT_IMPLEMENTED` |
| GD11 | Mascotes, companheiros e invocações | Mascotes cosméticos, companheiros funcionais e invocações de classe, com progressão e comandos próprios conforme a categoria | `APPROVED / NOT_IMPLEMENTED` |
| GD12 | Automação nativa opcional | Automação nativa, opcional e gratuita, com filtros, limites, salvaguardas e sem ganhos com o jogo fechado | `APPROVED / NOT_IMPLEMENTED` |
| GD13 | Conquistas, títulos e coleções | Conquistas, títulos, coleções e recompensas permanentes, sem penalidade por ausência | `APPROVED / NOT_IMPLEMENTED` |
| GD14 | Tipos de dano, resistências e penetração | Dano físico, mágico e elemental, resistências, penetração e combinações configuráveis | `APPROVED / NOT_IMPLEMENTED` |
| GD15 | Controle de combate e imunidades | Controle de combate, imunidades específicas, resistências, dissipação e retornos decrescentes configuráveis | `APPROVED / NOT_IMPLEMENTED` |
| GD16 | Conjuração, canalização e custos | Habilidades instantâneas, conjuradas e canalizadas; interrupções específicas, conjuração móvel quando autorizada, aproximação e custos cobrados sem duplicidade | `APPROVED / NOT_IMPLEMENTED` |
| GD17 | Evolução e refinamento seguro | Evolução, refinamento, reaproveitamento e eventual transferência de refinamento, sem destruição ou rebaixamento pelo refinamento | `APPROVED / NOT_IMPLEMENTED` |
| GD18 | Controles e acessibilidade | Controles personalizáveis, suporte a múltiplos dispositivos, recursos de acessibilidade e configurações independentes do save | `APPROVED / NOT_IMPLEMENTED` |
| GD19 | Eventos dinâmicos | Eventos dinâmicos opcionais, sem penalização por ausência e compatíveis com o modo offline | `APPROVED / NOT_IMPLEMENTED` |
| GD20 | Cooperação e companheiros offline | Cooperação futura e companheiros NPCs no modo offline, funções complementares, contribuição diversificada e recompensas individuais por padrão | `APPROVED / NOT_IMPLEMENTED` |
| GD21 | Reputação | Reputação com facções, regiões e NPCs, consequências recuperáveis e benefícios jogáveis | `APPROVED / NOT_IMPLEMENTED` |
| GD22 | Interface modular | Interface modular com painéis móveis e redimensionáveis, presets, importação, exportação e acessibilidade | `APPROVED / NOT_IMPLEMENTED` |
| GD23 | Criação comunitária e mods | Ferramentas de criação comunitária, mods isolados, formatos versionados, validação, autoria e segurança | `APPROVED / NOT_IMPLEMENTED` |
| GD24 | Profissões e fabricação | Múltiplas profissões independentes e fabricação por receitas, estações, desmontagem e progressão própria | `APPROVED / NOT_IMPLEMENTED` |
| GD25 | Comércio e mercado | Comércio com NPCs e, no futuro multiplayer, trocas diretas, lojas particulares e mercado centralizado, usando Ouro e mecanismos de proteção econômica | `APPROVED / NOT_IMPLEMENTED` |
| GD26 | Vinculação de itens | Vinculação configurável por item e origem, contemplando personagem, perfil, aquisição, equipamento e condições temporárias | `APPROVED / NOT_IMPLEMENTED` |
| GD27 | PvP híbrido | PvP híbrido, voluntário como regra geral, abrangendo duelos, arenas, regiões específicas, campos de batalha e guerras territoriais | `APPROVED / NOT_IMPLEMENTED` |
| GD28 | Guildas e organizações | Guildas sociais, econômicas, exploratórias e militares, com organizações de NPCs no modo offline | `APPROVED / NOT_IMPLEMENTED` |
| GD29 | Habitação individual | Habitação individual opcional, construção, decoração, cultivo, fabricação, armazenamento, mascotes, montarias e troféus | `APPROVED / NOT_IMPLEMENTED` |

## 3. Verificação de compatibilidade documental (`GD9`–`GD29`)

Verificação realizada sobre os registros `DEC-001` a `DEC-032`, `REQ-*` e decisões `LOT-*` vigentes no repositório. Nenhum registro anterior foi alterado para forçar alinhamento, e nenhum ponto de atenção foi resolvido unilateralmente.

| Decisão | Registros correlatos verificados | Resultado da verificação |
|---|---|---|
| GD9 | `DEC-006` (regiões fixas, variáveis e expedições escaláveis), `DEC-012` (instâncias especializadas), `DEC-013` (chefes com múltiplas fases e mecânicas estratégicas), `DEC-027` (`0.1.0` com chefe e masmorra), `G5` (`LOT-048-B-CLOSURE`) | **Compatível.** Consolida masmorras fixas/escaláveis, desafios opcionais e recompensas proporcionais sem escalonamento global forçado |
| GD10 | `DEC-001`, `DEC-003`, `DEC-008` (transmogrificação complementar), `DEC-021`, `REQ-LOTE008-CHARACTER-CREATION` (presets exportáveis, guarda-roupa, separação equipamento/aparência; janela de 7 dias para edição física em `SRC-014`), `REQ-MON-005` | **Compatível com ponto de atenção `PA-GD10` (abaixo)** sobre regras futuras de reedição física versus `SRC-014` |
| GD11 | `DEC-004` (arquétipo Domador), `DEC-009`, `DEC-011`, `DEC-013`, `REQ-MON-005` (mascotes na direção cosmética sem poder) | **Compatível.** Separa explicitamente mascotes cosméticos (sem poder, `REQ-MON-005`) de companheiros funcionais e invocações de classe obtidos por jogabilidade |
| GD12 | `DEC-011` (evolução de bots com jogo fechado estava `PENDING`), `DEC-016`, `REQ-LOTE006-REA-BOT-LEARNING`, `REQ-LOTE008-ITEM-CRAFTING` (#6 fabricação assistida/automatizada), `REQ-MON-009` (automação permitida pelas mesmas regras gratuita; automação exclusiva paga proibida), `REQ-REA-FUTURE-BACKGROUND-001` (`PROPOSED`), `LOT-048-B` (`D1.4` coleta automática opcional gratuita) | **Compatível com ponto de atenção `PA-GD12` (abaixo)** quanto à distinção entre automação do personagem do jogador e simulação de jogadores artificiais (`DEC-011`) |
| GD13 | `DEC-014`, `REQ-LOTE006-CUSTOM-TITLES` (títulos comportamentais, profissionais, humorísticos, secretos, históricos e extraordinários), `REQ-LOTE007-DAILY-REWARDS`, `REQ-MON-004`/`005`/`007` (títulos de assinatura/cosméticos sem poder; conquistas de jogo exclusivas), `SRC-072` | **Compatível com ponto de atenção `PA-GD13` (abaixo)** sobre a natureza das recompensas permanentes face à fronteira cosmética |
| GD14 | `DEC-005`, `DEC-007` (expansão de tipos de dano e resistências sem referências religiosas/mitológicas), `DEC-009`, `GD3` (`LOT-049-A-CLOSURE`) | **Compatível.** Tipos elementais deverão respeitar a diretriz secular de `DEC-007`/`DEC-022` |
| GD15 | `DEC-007`, `DEC-009` (Subdivisão 6 — equilíbrio PvE/PvP), `DEC-013`, `GD3` (`LOT-049-A-CLOSURE`) | **Compatível.** Explicita retornos decrescentes, imunidades específicas e dissipação configuráveis |
| GD16 | `DEC-007`, `DEC-009`, `DEC-010`, `LOTE-047-B` (cobrança única no impacto), `LOTE-050-A-R2` (aproximação determinística sem custo nem recarga antes do impacto aceito) | **Compatível.** Estende conceitualmente o modelo atual para incluir habilidades canalizadas e conjuração móvel autorizada, mantendo cobrança sem duplicidade |
| GD17 | `DEC-008` (evolução contínua e reforja/desmontagem complementares), `LOT-048-B-DECISIONS` (`D3`: refinamento sem destruição ou rebaixamento, progresso na instância, custos em Ouro e materiais jogáveis, sem vantagens pagas), `REQ-MON-003`/`004` | **Compatível.** Preserva integralmente `D3` e acrescenta reaproveitamento e eventual transferência de refinamento (regras e custos `PENDING`) |
| GD18 | `DEC-023` (personalização de atalhos, adaptação a dispositivos e acessibilidade), `REQ-MON-009` (atalhos e acessibilidade como QoL gratuita), `LOTE-044` (`controls.json` fora do save) | **Compatível.** Consolida a independência entre configurações de controle/acessibilidade e arquivos de save |
| GD19 | `DEC-012`, `DEC-014` (eventos dinâmicos sem religião/mitologia), `REQ-MON-003` (sem moedas próprias de eventos), `REQ-MON-013` (offline-first), `SRC-072` (sem punição por ausência) | **Compatível.** |
| GD20 | `DEC-011`, `DEC-018` (contribuição diversificada: combate, proteção, recuperação, controle e objetivos), `LOT-048-B-R1` e `LOT-048-B-CLOSURE` (`F1`–`F4`), `G6` | **Compatível.** Garante equivalência funcional offline via companheiros NPCs e recompensas individuais por padrão |
| GD21 | `DEC-014`, `DEC-015` (reputação em negociações elegíveis), `DEC-018`, `DEC-022`, `REQ-LOTE006-SPECIALIZATIONS-AND-CONTRACTS` (#8), `REQ-LOTE007-NPC-INTELLIGENCE` (#4 relacionamentos multidimensionais e memória) | **Compatível.** Explicita que consequências negativas de reputação são recuperáveis por meios jogáveis |
| GD22 | `DEC-023` (`UI Engine`, `Layout Engine`, `UI Theme Engine`, personalização de componentes e layouts), `REQ-MON-005`/`009` | **Compatível.** Detalha painéis móveis/redimensionáveis e importação/exportação de layouts e presets |
| GD23 | `DEC-009` (Subdivisão 9 — pacotes versionados, validação de dependências e aprovação humana), `DEC-024` (`SRC-052` Studio comunitário), `DEC-030`, `REQ-MON-010`/`011` (triagem técnica/segurança/PI; conteúdo não validado não executa no cliente oficial) | **Compatível com ponto de atenção `PA-GD23` (abaixo)** sobre o escopo de mods isolados locais versus conteúdo aceito no cliente oficial/multiplayer |
| GD24 | `DEC-016` (evolução profissional independente do nível de combate), `REQ-LOTE008-ITEM-CRAFTING`, `G7` (`LOT-048-B-CLOSURE`), `C2` (`SRC-077`: múltiplas profissões simultâneas) | **Compatível.** |
| GD25 | `DEC-015`, `REQ-MON-002`/`003`/`004` (Ouro obtido jogando, sem conversão com moeda cosmética), `G6` (`LOT-048-B-CLOSURE`) | **Compatível.** Mantém comércio entre jogadores (trocas diretas, lojas particulares e mercado centralizado) reservado ao multiplayer futuro e operando em Ouro |
| GD26 | `DEC-008`, `DEC-015`, `REQ-LOTE006-SPECIALIZATIONS-AND-CONTRACTS` (#8), `GD6` (`SRC-078`: vinculação livre, ao perfil ou ao personagem) | **Compatível.** Expande de forma compatível a taxonomia de `GD6` com gatilhos por origem, aquisição, equipamento e condições temporárias |
| GD27 | `DEC-019` (modalidades PvE, PvP, GvG e PvPvE, aviso prévio de segurança/risco, disputas territoriais sem monopólio permanente sobre conteúdos fundamentais) | **Compatível com ponto de atenção `PA-GD27` (abaixo)** sobre participação voluntária e regiões específicas/guerras territoriais sem bloquear progressão principal |
| GD28 | `DEC-011`, `DEC-018` (jogadores humanos e artificiais criando e integrando guildas e organizações especializadas), `REQ-LOTE007-NPC-INTELLIGENCE` (#6 sociedades e organizações evolutivas) | **Compatível.** Explicita organizações de NPCs como contraparte offline-first das guildas |
| GD29 | `DEC-032` (`DEC-032.1`: aquisição territorial livre, preço fixo por m², compra imediata, avisos sobre criaturas hostis), `REQ-LOTE007-NPC-INTELLIGENCE` (#5 cultivo), `REQ-LOTE008-ITEM-CRAFTING` (#2 agricultura), `REQ-MON-005` (habitação na direção cosmética sem vantagem P2W), `GD6` e `GD7` | **Compatível com ponto de atenção `PA-GD29` (abaixo)** sobre modalidades de habitação (terreno no mundo de `DEC-032.1` e/ou instância residencial) e fronteira entre utilidade jogável e itens cosméticos |

### Pontos de atenção registrados (sem conflito bloqueante e sem resolução unilateral)

Nenhum conflito direto anulou decisões anteriores. Os seis pontos de delimitação abaixo permanecem **`PENDING`** para definição específica quando os respectivos lotes forem planejados:

- **`PA-GD10` (reedição física em `GD10` vs. complemento `SRC-014` do `LOTE-008`):** `REQ-LOTE008-CHARACTER-CREATION` registra, no item 6, remodelagem persistente de aparência e, no complemento `SRC-014`, edição livre de atributos físicos até sete dias após a criação (e cabelos, pelos faciais e tatuagens posteriormente). `GD10` aprova personalização física e cosmética, presets e aparência independente do equipamento; os requisitos exatos de remodelagem física após os sete dias iniciais (meio jogável, custo em Ouro/item ou liberdade offline) permanecem `PENDING`, sem alterar `SRC-014`.
- **`PA-GD12` (escopo de "sem ganhos com o jogo fechado" em `GD12` vs. `DEC-011`):** `GD12` estabelece que a automação nativa opcional do jogador não gera ganhos com o jogo fechado (alinhado ao esclarecimento de `GD5` em `SRC-078` e distinto de `REQ-REA-FUTURE-BACKGROUND-001`, que trata apenas de janela aberta sem foco). Em `DEC-011`, a questão específica sobre eventual evolução autônoma dos *jogadores artificiais (bots do mundo)* com o jogo fechado continua registrada como `PENDING`, não sendo inferida nem alterada por `GD12`.
- **`PA-GD13` (recompensas permanentes em `GD13` vs. `REQ-MON-005`/`007` e `REQ-LOTE006-CUSTOM-TITLES`):** `GD13` aprova conquistas, títulos, coleções e recompensas permanentes obtidas jogando. Permanece vigente a fronteira de `REQ-MON-005` e `REQ-MON-007`: títulos, coleções ou itens de origem comercial/assinatura/passe são estritamente visuais e sem poder, enquanto eventual recompensa permanente funcional (ou exclusivamente cosmética/conveniência) proveniente de conquistas jogáveis deverá ter seu escopo e balanceamento definidos em lote próprio (`PENDING`).
- **`PA-GD23` (mods isolados em `GD23` vs. cliente oficial em `DEC-024` / `REQ-MON-010`):** `REQ-MON-010` e `DEC-024` determinam que conteúdo comunitário não validado pela triagem oficial não executa no cliente oficial/comercial. `GD23` aprova ferramentas de criação e **mods isolados** com formatos versionados, validação e segurança: o mecanismo técnico de isolamento (perfis/saves offline sandboxes separados da progressão oficial e do futuro multiplayer) permanece `PENDING` para especificação arquitetural antes de qualquer implementação.
- **`PA-GD27` (PvP voluntário como regra geral e regiões específicas/guerras territoriais em `GD27` vs. `DEC-019`):** `GD27` define o PvP como voluntário por regra geral e inclui regiões específicas e guerras territoriais. Em consonância com `DEC-019` (aviso prévio de risco e vedação de monopólio permanente sobre conteúdos fundamentais) e com a invariante de independência da progressão principal, a entrada em regiões PvP ou disputas territoriais exige sinalização/adesão explícita e nunca poderá bloquear missões, recursos ou progressão principal de quem optar por não participar (`PENDING` de detalhamento por modalidade).
- **`PA-GD29` (habitação individual opcional em `GD29` vs. aquisição territorial livre em `DEC-032.1` e `REQ-MON-005`):** `DEC-032.1` prevê aquisição territorial aberta com preço fixo por m² e aviso de criaturas hostis, enquanto `GD29` consolida habitação individual opcional com cultivo, fabricação, armazenamento, mascotes, montarias e troféus. A relação arquitetural entre terrenos abertos no mundo e eventuais espaços residenciais instanciados, bem como a regra de que decorações cosméticas pagas (`REQ-MON-005`) jamais ampliem capacidade funcional de armazenamento, cultivo ou fabricação, permanece preservada e `PENDING` de especificação técnica.

## 4. Próxima prioridade técnica (`PROPOSED` — pendente de proposta técnica e autorização)

Fica registrada como **próxima prioridade técnica recomendada** — ainda **`PROPOSED` e não autorizada para implementação imediata sem aprovação da respectiva proposta técnica** — a elaboração de uma **proposta técnica de CI manual retomável** (*resumable manual CI*), contemplando obrigatoriamente:

1. **Checkpoints verificáveis por etapa:** persistência estruturada do estado de aprovação por etapa vinculada ao hash exato da árvore/commit e dos artefatos de entrada, permitindo retomar uma execução manual interrompida sem perder rastreabilidade nem aceitar resultados de outro commit.
2. **Perfil Econômico preservado:** manutenção integral dos limites de CPU, memória, contenção de árvore de processos (`WindowsJob`) e piso de memória livre do hospedeiro.
3. **Proteção de artefatos:** verificação de integridade (hashes/timestamps/manifesto da execução) dos binários compilados e artefatos intermediários entre a interrupção e a retomada, recusando retomada (`fail-closed`) se qualquer arquivo versionado ou artefato compilado divergir.
4. **Limpeza segura de processos órfãos:** detecção explícita de processos remanescentes de execuções anteriores antes de iniciar ou retomar etapas, sem encerrar aplicativos do usuário e respeitando confirmação/escopo seguro.
5. **Preservação integral dos critérios atuais:** manutenção de todas as `121` etapas vigentes, build reproduzível a partir de diretórios independentes, `0` avisos/`0` erros, validadores independentes e suítes Godot, sem flexibilizar pisos, tempos ou asserções.

## 5. Recomendações operacionais de economia de cotas e prevenção de retrabalho multi-IA (`PROPOSED` vs. regras `APPROVED`)

Para reduzir desperdício de franquia e retrabalho nas transições entre `ChatGPT`, `Claude Code`, `Codex/Work` e `Antigravity`, ficam registradas as distinções abaixo entre regras já vigentes e recomendações operacionais complementares:

### 5.1. Regras de governança já `APPROVED` e vigentes (leitura obrigatória)

- **`DEC-028` e `DEC-029` (`SRC-007`, `SRC-014`, `SRC-015`, `SRC-046`, `SRC-047`):** roteamento por complexidade e economia de cotas, preferência por scripts determinísticos locais, e persistência obrigatória de checkpoint seguro antes de pausa ou troca de executor.
- **`GOV-003`:** eficiência adaptativa de planejamento e leitura seletiva proporcional ao escopo.
- **`GateGuard` `P1`–`P3` (`SRC-078`, em [AGENTS.md](../AGENTS.md)):**
  - `P1` (`APPROVED`): criação e edição de arquivos versionados exclusivamente pelas ferramentas de edição de arquivo; zero escrita pelo shell na árvore do repositório.
  - `P2` (`APPROVED`): relatório pré-commit agrupando arquivos alterados pela ferramenta utilizada (edição de arquivo, gerador autorizado do projeto ou shell).
  - `P3` (`APPROVED`): proibição de contornar recusas do `GateGuard` com ferramentas alternativas.

### 5.2. Recomendações e propostas operacionais (`PROPOSED`, não alteram `AGENTS.md` nem ferramentas sem autorização)

| # | Recomendação / proposta | Classificação | Finalidade |
|---|---|---|---|
| R-OP-01 | **Checkpoints Git locais nomeados antes de handoff:** ao atingir limite de cota ou interrupção, registrar `refs/checkpoints/<lote>-<etapa>` e resumo curto das validações já aprovadas no estado exato | `PROPOSED` (prática recomendada, já exercitada em `SRC-086`/`SRC-087`) | Evitar perda ou redescoberta de alterações parciais na troca de IA |
| R-OP-02 | **Reaproveitamento de evidências para o mesmo hash/árvore:** não reexecutar suítes pesadas ou geradores (`--check`) já comprovados para o mesmo estado binário/fonte; executar apenas validações direcionadas aos módulos tocados e reservar a CI reproduzível completa ao marco final | `PROPOSED` (recomendação operacional) | Economizar tempo de CPU, RAM e janela de contexto/cota |
| R-OP-03 | **Verificação prévia de frescor de binários em testes integrados Godot → Host → Core:** antes de depurar suposta falha lógica no cliente/host, conferir timestamps/compilação de `Rea.ClientHost` e `Rea.Core.dll` e o caminho `--path game/client` exato da CI | `PROPOSED` (recomendação operacional derivada de `SRC-081` e `SRC-087`) | Prevenir ciclos de diagnóstico falso e reexecuções desnecessárias |
| R-OP-04 | **Leitura seletiva guiada por índices e checkpoints:** iniciar sessões de continuidade pelos documentos de consolidação, decisões do lote e `PROJECT_STATUS.md`, evitando varreduras integrais do repositório | `PROPOSED` (recomendação operacional alinhada a `GOV-003`) | Reduzir consumo de tokens por turno em múltiplos executores |
| P4 | **Ampliação técnica do `GateGuard`** para detectar gravações pelo shell dentro do repositório ou validar em modo somente leitura antes do commit | `PROPOSED` (mantida de `SRC-077`/`SRC-078`; **não autorizada**) | Reforço técnico futuro das regras `P1`–`P3`, sujeito a `GOV-005` e autorização própria |
| CI-RES-01 | **Proposta técnica de CI manual retomável** (seção 4 acima) | `PROPOSED` (próxima prioridade técnica; **aguarda proposta e autorização**) | Impedir repetição das etapas iniciais da CI reproduzível quando ocorrer falha tardia ou pressão de memória |

## 6. Fronteira entre o implementado, o aprovado conceitualmente e o proposto

| Implementado e validado na CI reproduzível (`9443932`, 121 etapas PASS) | Aprovado apenas conceitualmente (`APPROVED / NOT_IMPLEMENTED`) | Proposto / pendente (`PROPOSED` ou `PENDING`) |
|---|---|---|
| Regeneração natural dentro e fora do combate, modificador `recovery`, derrota com retorno cronometrado ao ponto seguro desbloqueado mais próximo com 50% da vida e preservação de energia/recargas/efeitos/XP/nível/itens/Ouro/missões (`050-A`); queda visual e corpo do humanoide durante a contagem (`R1`); aproximação determinística de habilidades dependentes de alvo e modo híbrido opcional da Onda de Impacto com `approachMargin` experimental de 1 m e queda para modo local sem alvo elegível (`R2`) | `GD9` a `GD29` neste registro; `GD1` a `GD8` ([encerramento do 049-A](LOT-049-A-CLOSURE-DECISIONS.md)); `G3` e `G5`–`G7`, restante de `G1`/`G2` e recompensas diárias de `G4` ([encerramento do 048-B](LOT-048-B-CLOSURE-DECISIONS.md)); escopo funcional do `LOTE-050-B` (**não iniciado**) | Proposta técnica de CI manual retomável (`CI-RES-01`, próxima prioridade `PROPOSED`); recomendações operacionais multi-IA `R-OP-01`–`R-OP-04` (`PROPOSED`); medida `P4` do GateGuard (`PROPOSED`); limitação #1 do `050-A` (`< 50%` de vida voltando com `50%`, `PENDING`); pontos de atenção `PA-GD10`, `PA-GD12`, `PA-GD13`, `PA-GD23`, `PA-GD27`, `PA-GD29` e todos os valores, fórmulas e parâmetros de `GD9`–`GD29` (`PENDING`) |
