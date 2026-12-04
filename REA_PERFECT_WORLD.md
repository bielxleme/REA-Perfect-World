# REA — Perfect World | Documento mestre do projeto

**Versão:** 0.1.0 — 30/11/2026  
**Estado:** concepção, anterior à implementação  
**Nome interno provisório:** Reverse Engineering and Adaptation (REA) — Perfect World

## 1. Visão e escopo

Criar um RPG 3D de mundo aberto independente, inspirado na experiência clássica de Perfect World de 2008–2009, anterior aos Abissais, com Humanos, Alados e Selvagens como referências iniciais. Estudar profundamente a jogabilidade original e reconstruir suas mecânicas, modificando, removendo e acrescentando sistemas até obter identidade própria. O desenvolvimento será predominantemente realizado por agentes de IA, sob supervisão e aprovação do proprietário. Inicialmente offline, sem multijogador humano, mas com uma população de jogadores artificiais persistentes. O projeto não depende de App Factory, Web Factory, UGUI, Grand Chase ou outros projetos.

A intenção original de estudar o jogo integralmente não implica autorização para copiar código ou recursos proprietários. A abordagem técnica recomendada é reconstrução independente, estudo de comportamentos observáveis e materiais autorizados, com código e recursos próprios ou licenciados desde o protótipo. Registrar proveniência e licenças. Não distribuir material proprietário sem autorização. A versão exata do cliente e a viabilidade do estudo ainda não foram verificadas.

## 2. Diretrizes temáticas obrigatórias

Nenhuma referência religiosa ou mitológica, em qualquer edição. Revisar nomes, símbolos, arquitetura, vestimentas, criaturas, habilidades, efeitos, missões, diálogos, áudio, história e interfaces. Criar espécies, classes, mapas, personagens e narrativas originais. A fantasia pode ter explicações naturais, biológicas ou tecnológicas fictícias, sem associação religiosa ou mitológica.

Alternativas conceituais (não aprovadas individualmente): alados como espécie biológica voadora; selvagens como humanoides com características animais; sociedades baseadas em natureza, ciência, comércio e exploração; energia natural em vez de poder divino; manipulação energética em vez de magia espiritual; recuperação biológica em vez de ressurreição; especialistas em recuperação em vez de sacerdotes; criaturas mutantes em vez de demônios; centros de pesquisa em vez de templos; equipamentos experimentais em vez de artefatos sagrados; amplificações temporárias e efeitos debilitantes em vez de bênçãos e maldições; desenvolvimento de capacidades em vez de cultivação espiritual; dispositivos ou criaturas controladas em vez de invocação espiritual. Não utilizar almas como elemento de jogo. Validar também associações indiretas, com revisão humana de ambiguidades.

## 3. Edições oficiais

Primeiro lançar a edição clássica; futuramente lançar uma edição oficial acelerada pela mesma empresa, como produto paralelo, sem substituir a clássica. Ambas com progressão sem teto fixo e mesmas diretrizes temáticas. A acelerada deve oferecer evolução, fortalecimento, ataques e obtenção de recursos mais rápidos. Nomes Classic Edition e Accelerated Edition são provisórios.

Proposta arquitetural: um código-fonte compartilhado, perfis versionados de regras, conteúdo compartilhável ou exclusivo, balanceamento independente, personagens, economia e salvamentos separados. Edition Manager e Edition Studio configuram modalidades; launcher oficial futuro compartilha recursos instalados quando possível. Possibilidade de outras modalidades futuramente, sem compromisso.

| Parâmetro | Clássica | Acelerada (experimental) |
|---|---:|---:|
| XP | 1x | 10x |
| Velocidade de ataque | 1x | 2x |
| Dano base | 1x | 3x |
| Movimento | 1x | 1,3x |
| Moedas | 1x | 5x |
| Frequência de itens | 1x | 5x |
| Evolução de habilidades | 1x | 5x |
| Recarga | 100% | 60% |
| Fabricação | Normal | Acelerada |

Multiplicadores não aprovados; interações entre dano, velocidade, recarga, economia e classes exigem simulação própria. A edição acelerada não deve ser apenas multiplicação indiscriminada de números.

## 4. Sistemas a pesquisar e implementar

Criação e aparência de personagens, espécies, classes e especializações; câmera em terceira pessoa; caminhada, corrida, salto, natação, voo e teletransporte; seleção de alvo, combate em tempo real, dano, defesa, efeitos, habilidades e chefes; experiência, atributos, maestrias; armas, armaduras, acessórios, refinamento, inventário e consumíveis; terrenos, cidades, regiões, navegação e carregamento; criaturas e respawn; missões, campanhas e recompensas; moedas, lojas, comércio e mercado; coleta, mineração, fabricação e profissões; grupos, guildas, amizades, comunicação e duelos; dungeons e instâncias; HUD, minimapa, menus e atalhos; áudio, música e efeitos; persistência e salvamento; agentes e simulação de mundo.

Para cada sistema: registrar comportamento observado, especificação independente, alternativas, implementação, testes e decisões. Preservar sensação clássica de exploração e jogabilidade sem copiar expressão proprietária.

## 5. Progressão ilimitada e itemização

Nível sem teto fixo de design, respeitando limites técnicos de representação. Crescimento contínuo sem tornar a progressão impossível nem destruir o balanceamento. Separar nível do personagem, atributos, maestrias, profissões, equipamentos e conteúdo disponível. O jogador pode ultrapassar o nível máximo de equipamentos publicados. Exemplo do usuário: equipamentos inicialmente até 100, novos itens em atualizações sucessivas.

Proposta: equipamentos exclusivos de autoria técnica e, opcionalmente, equipamentos procedurais baseados em componentes e regras aprovados para níveis além do catálogo. A geração procedural não foi confirmada e não deve substituir o controle técnico desejado. Aprimoramento de itens antigos, maestria de armas e fabricação, progressão horizontal (exploração, reputação, descobertas, profissões) são propostas.

Modelo experimental anterior: XP para próximo nível = 100 × nível^1,65; índice de poder = 100 + 180 × ln(1 + nível/10). Comparar curvas lineares, polinomiais e exponenciais; calibrar recompensas junto com requisitos. O indicador principal é tempo médio por nível, não XP isolada. Metas ilustrativas: níveis 1–10: 3–10 min; 11–30: 10–25 min; 31–60: 25–50 min; 61–100: 50–90 min; 101–200: 1,5–3 h; 201–500: 3–5 h; 501–1000: 5–8 h; acima disso, crescimento controlado, possivelmente convergindo para faixa sustentável. Nenhuma curva ou meta é definitiva.

Regiões fixas preservam sensação de poder conquistado; regiões variáveis oferecem faixas de dificuldade; expedições escaláveis podem fornecer desafios ilimitados. Não escalar automaticamente todos os monstros ao nível do jogador.

## 6. Atributos e central de evolução

Requisito: distribuição manual livre e automática orientada por objetivos, com opções predefinidas, vantagens e desvantagens claras. Proposta adicional: modo híbrido/personalizado com pesos e prioridades principal, secundária e terciária; automação proporcional ou adaptativa, considerando classe, equipamento, requisitos e objetivos autorizados. Alterar modo afeta pontos futuros; redistribuição retroativa é proposta pendente. Explicar decisões automáticas e permitir pré-visualização.

| Atributo | Benefícios propostos | Contrapartida de especialização |
|---|---|---|
| Força | Dano físico, impacto, carga, armas pesadas, penetração | Menor investimento em vida, mobilidade e energia |
| Agilidade | Esquiva, precisão, movimento, velocidade de ataque, crítico | Menor dano por golpe ou resistência |
| Inteligência | Ataque e reserva energética, eficiência de habilidades, negociação, fabricação | Menor força física ou resistência |
| Vitalidade | Vida, defesa física e energética, regeneração, resistência a efeitos | Menor velocidade e capacidade ofensiva |

Atributos secundários podem combinar atributos fundamentais. Profissões e negociação podem ter maestrias independentes para evitar que inteligência de combate domine automaticamente a economia. Nenhuma fórmula definitiva.

### Builds experimentais (Força/Agilidade/Inteligência/Vitalidade, %)

| Categoria | Build | Distribuição | Vantagem / desvantagem |
|---|---|---|---|
| Combate | Força máxima | 75/10/5/10 | Impacto / resistência e mobilidade menores |
| Combate | Velocidade máxima | 10/75/5/10 | Esquiva e velocidade / dano por golpe e vida menores |
| Combate | Energia máxima | 5/10/75/10 | Habilidades energéticas / força e resistência menores |
| Combate | Tanque | 15/5/5/75 | Sobrevivência / velocidade e ataque menores |
| Combate | Equilibrado | 25/25/25/25 | Versatilidade / sem especialidade dominante |
| Combate | Ataque crítico | 40/50/5/5 | Eliminação rápida / sobrevivência baixa |
| Combate | Defensor ofensivo | 45/5/5/45 | Força e defesa / mobilidade reduzida |
| Combate | Combatente energético | 40/10/40/10 | Versatilidade ofensiva / defesa menor |
| Exploração | Explorador | 10/50/15/25 | Mobilidade e resistência / dano moderado |
| Exploração | Sobrevivente | 15/25/10/50 | Autonomia / ataque menor |
| Profissões | Comerciante | 5/15/65/15 | Negociação / combate físico baixo |
| Profissões | Artesão | 30/5/55/10 | Fabricação e carga / mobilidade baixa |
| Profissões | Coletor | 30/35/10/25 | Coleta e transporte / energia baixa |
| Suporte | Especialista em recuperação | 5/10/50/35 | Recuperação / dano físico menor |
| Suporte | Protetor de grupo | 10/10/30/50 | Defesa coletiva / ataque menor |

Outros exemplos discutidos: guerreiro 45/20/5/30; arqueiro 20/55/5/20; manipulador de energia 5/15/60/20; recuperação 5/10/50/35; defensor 30/10/5/55. Guerreiro ofensivo 60/20/5/15, defensivo 30/10/5/55, veloz 35/45/5/15, equilibrado 40/25/5/30. Combinações de prioridades devem permitir especializações adicionais, incluindo evasão, defensor móvel e especialista técnico veloz. Todos são exemplos, não classes ou builds aprovadas.

Protótipos de interface apresentados: seletor de nível, modos manual/automático/personalizado, abas Combate/Exploração/Profissões/Suporte, cartões com benefícios e desvantagens, gráfico radar, barras, pontos disponíveis e exportação JSON. Exemplo de cálculo: cinco pontos iniciais por atributo e cinco por nível após o primeiro; arredondamento preservando orçamento. A automação pode explicar uma alocação de +2 força, +1 agilidade e +2 vitalidade por requisito de equipamento. Protótipos não são código de jogo validado.

## 7. Balance Engine e Simulation Lab

Motor centralizado, determinístico, versionado e parametrizável por edição. Integrar personagens, equipamentos, habilidades, criaturas, XP e economia. Evitar fórmulas espalhadas. IA de desenvolvimento pode sugerir ajustes; publicação exige testes e aprovação, sem alteração silenciosa.

Medir DPS, tempo para derrotar criaturas, sobrevivência, eficiência de habilidades, diferenças entre equipamentos, taxas de vitória, tempo por nível, builds dominantes, inflação e desvalorização. Simular níveis extremos e combinações de atributos. Retornos decrescentes e limites efetivos para esquiva, crítico, redução de dano, descontos, regeneração, velocidade de movimento e intervalos mínimos de ataque e recarga. Exemplo experimental de esquiva: 80 × agilidade/(agilidade+300), aproxima-se de 80% sem alcançá-lo. Controlar inflação numérica sem impor teto de nível. Verificar precisão, overflow e persistência de números grandes.

Laboratório sem gráficos para criar personagens de qualquer nível e acelerar testes: 100 personagens nos níveis 1, 100, 1.000 e 10.000; 1.000 comerciantes; 10.000 combates; 365 dias virtuais. Metas ilustrativas, não benchmarks realizados.

## 8. Jogadores artificiais e mundo persistente

Requisito: simular outros jogadores offline, com personagens próprios, missões, evolução e objetivos. Preferência mais recente: bots leves para não sobrecarregar o sistema. Distinguir IA usada para desenvolver o jogo de IA executada dentro dele. Não exigir um LLM por personagem. IA generativa em runtime é opcional e ainda não aprovada como necessária.

Proposta de arquitetura: máquinas de estados para ações básicas; Behavior Trees para comportamentos; Utility AI para seleção de objetivos; GOAP para planejamento; simulação estatística para agentes distantes; IA generativa opcional para diálogos ou decisões especiais. Diretor de população controla eventos e recursos. Compartilhar regras fundamentais e sistema de evolução com o humano.

Cada bot pode ter identidade, inventário, equipamentos, histórico, personalidade, classe, build, profissão, tolerância a risco, sociabilidade, frequência de atividade e preferências financeiras. Perfis: competitivo, casual, comerciante, explorador, colecionador, social, PvE, PvP, artesão e líder. Atividades: missões, combate, coleta, fabricação, compras, vendas, grupos, guildas, convites, conversas, duelos e competição por recursos. Exemplos fictícios anteriores: Kael guerreiro, Lyanna arqueira, Tharion manipulador energético, Seraphine especialista em recuperação; nomes não aprovados.

Simulação por detalhe: próximos com movimentação e combate completos; regionais simplificados; distantes estatísticos e sem renderização; atualizações periódicas; progresso com jogo fechado opcional, calculado ao retornar. Preservar estado ao mudar de camada. Exemplo de 1.000 bots: 30 próximos, 170 regionais, 800 distantes. Metas de testes: 10 no protótipo, 50/100 em alpha, 500 beta, 1.000 versão oficial, 5.000+ expansão, condicionadas a benchmarks.

Mundo dinâmico proposto: guildas e conflitos, cidades que prosperam ou decaem, invasões, descobertas de chefes, oferta e demanda, missões e eventos dinâmicos, regiões progressivas. O mundo não existe apenas em função do protagonista.

## 9. REA Game Studio — ferramentas técnicas

Aplicativo administrativo independente do cliente, integrado aos dados do jogo. A equipe técnica cria equipamentos e conteúdos; não confundir com fabricação realizada por personagens dentro do jogo. Objetivo: adicionar conteúdo sem editar diretamente o código-fonte, com interface simples, visual e assistida por IA.

Módulos propostos: Equipment Studio, Character Studio, Skill Studio, Creature Studio, World Studio, Quest Studio, Class Studio, Balance Studio, Agent Studio, Economy Studio, Edition Studio, Content Validator e Release Manager. Priorizar equipamentos e balanceamento. Editor de personagens pode apoiar espécies, aparência, classes e animações.

Modelador modular especializado, não concorrente completo do Blender: combinar lâmina, guarda e empunhadura; aplicar princípio a arcos, machados, armas energéticas, armaduras, capacetes, botas e acessórios. Ajustar materiais, dimensões, cores, texturas, partículas e efeitos; pré-visualizar e exportar modelos. Equipe técnica define nome, categoria, nível, raridade, qualidade, atributos e requisitos. Balance Engine propõe valores; equipe aceita ou ajusta. Raridades ilustrativas: comum, incomum, raro, épico, excepcional.

Protótipo Equipment Studio: espada de titânio nível 120; seleção de tipo, raridade e qualidade; ataque mínimo/máximo, durabilidade e índice de poder; exportação JSON. Fórmula ilustrativa: dano = 15 × nível^0,85 × multiplicador de raridade × qualidade/100; mínimo/máximo 85%/115%; multiplicadores 1, 1,08, 1,18, 1,30, 1,45. Não é modelador funcional nem balanceamento aprovado.

## 10. Atualizações e publicação

Pacotes de conteúdo versionados, compatibilidade, migrações, backups e rollback; preservar personagens, inventários, histórico de bots e progresso. Fluxo: criar conteúdo → gerar modelos e atributos → validar tema e licenças → simular balanceamento → testar compatibilidade → aprovação técnica → empacotar → publicar.

Exemplo de expansão, não cronograma aprovado: 1.0 itens 1–100 e regiões iniciais; 1.1 itens 101–150 e nova região/habilidades; 1.2 itens 151–200 e regiões/profissões; 1.3 itens 201–250 e dungeons/especializações; 2.0 itens 251–400 e continente/classes. Nível do personagem permanece ilimitado. Monetização e distribuição comercial não definidas.

## 11. Arquitetura e tecnologias preliminares

Game Core/cliente gráfico separado logicamente do núcleo autoritativo de simulação; módulos de combate, progressão, missões, economia, personagens, equipamentos, mundo e agentes; persistência e motor de IA. Preparar possibilidade futura de multijogador real sem prometer sua implementação. Oito produtos internos: Game Core, World Simulator, Game Studio, Balance Engine, Simulation Lab, Edition Studio, Release Manager e Game Launcher. Launcher futuro apresenta edições oficiais e compartilha recursos quando possível.

Tecnologias candidatas: Godot 4 (GDScript, C# quando necessário), Blender, Python para pesquisa e automação, SQLite, Git, glTF/GLB, Windows inicialmente, Codex e outros agentes para desenvolvimento, Ollama opcional. Escolha do motor depende de provas de conceito. Hardware de referência informado anteriormente: Acer Nitro, i5-13420H, aproximadamente 24 GB RAM, RTX 2050 4 GB; medir desempenho real, memória, CPU, GPU e população antes de fixar metas. Serviços pagos não devem ser obrigatórios.

## 12. Organização do desenvolvimento

Conversa 00 — Principal Architect coordena arquitetura, aprovações e encaminhamentos. Conversas especializadas propostas: 01 Reverse Engineering; 02 Game Engine; 03 World and Environment; 04 Character and Movement; 05 Combat and Skills; 06 Progression and Balance; 07 Autonomous Players; 08 Economy and Items; 09 Quests and Events; 10 UI and UX; 11 Art and Assets; 12 Lore and Identity; 13 Testing and Performance; 14 Build and Release. Ativar conforme necessidade; incluir responsabilidades de Studio e edições na arquitetura antes de implementar.

Repositório sugerido: `D:\Claude\REA-Perfect-World\` (ainda não criado nesta conversa).

```text
research/{classic-reference,mechanics,formats,experiments}/
game/{client,simulation,characters,combat,progression,world,economy,quests,agents,ui}/
assets/{models,textures,animations,audio,maps}/
tools/  database/  tests/  builds/  docs/  checkpoints/
AGENTS.md  PROJECT_STATE.md  TASK_QUEUE.md  DECISIONS.md
CHANGELOG.md  HANDOFF.md  KNOWN_ISSUES.md  README.md
```

Registrar checkpoints, alterações, testes, decisões e pendências para permitir alternância de agentes sem perder contexto. Nenhuma execução ou criação de repositório foi realizada nesta conversa.

## 13. Roadmap consolidado (proposta)

| Fase | Entrega |
|---|---|
| 00 | Fundação, escopo, diretrizes, ambiente e repositório |
| 01 | Estudo autorizado do Perfect World 2008–2009 |
| 02 | Arquitetura parametrizável por edição e prova de conceito 3D |
| 03 | Motor matemático de progressão e balanceamento |
| 04 | Movimentação, câmera, voo e exploração |
| 05 | Personagens, classes, atributos e central de evolução |
| 06 | Combate, habilidades e criaturas |
| 07 | Equipment Studio e Balance Studio |
| 08 | Inventário, equipamentos e fabricação |
| 09 | Mapas, cidades e mundo aberto |
| 10 | Missões e eventos |
| 11 | Bots autônomos |
| 12 | Economia e sociedade |
| 13 | Expansão dos módulos do Game Studio |
| 14 | Conteúdo procedural, se aprovado |
| 15 | Simulation Lab e testes de escala |
| 16 | Release Manager e atualizações |
| 17 | Alpha clássico |
| 18 | Beta e otimização |
| 19 | Lançamento clássico |
| 20 | Edição acelerada: configuração, conteúdo, testes e lançamento |
| 21 | Launcher oficial unificado |

Balanceamento e testes começam cedo e continuam em todas as fases; não esperar fase 15. A edição acelerada deve ser prevista desde o núcleo, mas desenvolvida integralmente após a clássica.

Primeira fatia jogável sugerida: uma cidade e região, um personagem, uma classe, movimento/salto/natação/voo, cinco habilidades, dez tipos de monstros, um chefe, dez missões, inventário/equipamentos, progressão ilimitada, dez bots e salvamento local. Quantidades não aprovadas.

## 14. Estimativas históricas e limitações

Estimativa inicial (antes de Studio e segunda edição): planejamento 15–30 h; pesquisa 60–150 h; motor 80–180 h; movimento/combate 80–180 h; RPG 100–250 h; mundo 120–350 h; bots 150–400 h; economia 80–200 h; progressão 60–150 h; conteúdo original 250–800 h; testes 100–300 h. Total 1.095–2.990 h. Simulação anterior a 8 h produtivas/dia: aproximadamente 4,6–12,5 meses de 30 dias. Não inclui interrupções, limites de IA, revisões ou dependências. Estimativa superada pela ampliação de escopo; recalcular após especificações e provas de conceito. Não representa paridade integral com MMORPG comercial. Comparativamente ao Grand Chase, o mundo 3D, economia, persistência e população tornam o projeto mais complexo.

## 15. Registro de requisitos e decisões

| ID | Requisito / proposta | Estado |
|---|---|---|
| REA-01 | Independência de outros projetos | Confirmado |
| REA-02 | Desenvolvimento predominantemente por IA | Confirmado |
| REA-03 | Referência clássica 2008–2009 | Confirmado |
| REA-04 | Arquitetura modular e expansível | Proposto |
| REA-05 | Níveis sem teto fixo | Confirmado |
| REA-06 | Jogadores artificiais persistentes | Confirmado |
| REA-07 | Offline inicialmente | Confirmado |
| REA-08 | Serviços pagos não obrigatórios | Proposto |
| REA-09 | Recursos próprios ou licenciados | Diretriz técnica |
| REA-10 | Desempenho adequado ao hardware | Confirmado como objetivo |
| REA-11 | Testes e documentação por entrega | Proposto |
| REA-12 | Preparar multijogador futuro | Proposto |
| REA-13 | Alternância de agentes de desenvolvimento | Proposto |
| REA-14 | Múltiplas edições oficiais | Confirmado |
| REA-15 | Código compartilhado | Proposto |
| REA-16 | Balanceamento por edição | Proposto |
| REA-17 | Progresso e economia separados | Proposto |
| REA-18 | Evolução orientada por objetivos | Confirmado |
| REA-19 | Especializações automáticas predefinidas | Confirmado |
| REA-20 | Explicar vantagens e desvantagens | Confirmado |
| REA-21 | Especializações combinadas | Proposto |
| REA-22 | Automação adaptativa | Proposto |
| REA-23 | Progressão profissional independente | Proposto |
| REA-24 | Bots leves | Preferência confirmada |
| REA-25 | Simulação distante sem renderização | Proposto |
| REA-26 | Regras de evolução compartilhadas | Proposto |
| REA-27 | Configuração visual de edições | Proposto |
| REA-28 | Launcher oficial | Proposto |
| REA-29 | Ausência de religião e mitologia em todas as edições | Confirmado |
| REA-30 | Ferramenta técnica simples para criar equipamentos e itemização | Confirmado |
| REA-31 | Atualizações progressivas de equipamentos | Confirmado |
| REA-32 | Distribuição manual e automática de atributos | Confirmado |
| REA-33 | Manutenção contínua deste documento e avisos de alteração | Confirmado |

## 16. Protocolo obrigatório de documentação contínua

Este documento é a referência mestre de concepção. Toda discussão relevante ao projeto deve ser registrada, incluindo sugestões, decisões, mudanças, rejeições e pendências. Diferenciar requisito confirmado de proposta, hipótese experimental e implementação verificada. Não tratar sugestão como aprovação. Se houver contradição, a decisão explícita mais recente prevalece, mantendo histórico.

A cada discussão futura, o assistente deverá identificar impacto documental e avisar explicitamente o usuário, mesmo quando a alteração for pequena. Indicar seção e requisito afetados, texto anterior, novo texto proposto, motivo, status e impacto em outros módulos. Quando não houver alteração, indicar que não houve impacto documental relevante. Se houver decisão ainda pendente, registrar como proposta, sem substituir regra confirmada. Quando o usuário solicitar exportação, gerar versão consolidada atualizada; não alegar que o arquivo local foi alterado automaticamente. O usuário pode manter a cópia mestre no repositório e anexá-la novamente para revisão. Não é necessário repetir o documento inteiro em cada resposta.

Formato de aviso:

```text
IMPACTO NA DOCUMENTAÇÃO — [novo requisito / alteração / proposta / sem impacto]
Seção e ID: ...
Antes: ...
Depois: ...
Motivo: ...
Status: confirmado / pendente / rejeitado
Impactos relacionados: ...
```

Exemplo: seção 8, REA-24. Antes: agentes de IA generativa individuais como possibilidade de controle. Depois: bots leves baseados em algoritmos tradicionais como preferência; IA generativa opcional, não obrigatória. Motivo: reduzir processamento. Status: preferência confirmada; algoritmos específicos pendentes. Não confundir com IA responsável pelo desenvolvimento.

Versionamento sugerido: incrementar versão a cada consolidação, registrar data e resumo no histórico; mudanças estruturais podem elevar versão menor ou maior. Manter decisões anteriores rastreáveis.

## 17. Histórico inicial

- 30/11/2026 — concepção: jogo independente inspirado no Perfect World clássico, offline, níveis ilimitados e jogadores artificiais; estudo e reconstrução progressiva.
- 30/11/2026 — referência 2008–2009 confirmada; exclusão de religião e mitologia; editor técnico de equipamentos, itemização por atualizações e distribuição manual/automática.
- 30/11/2026 — futura edição acelerada oficial; automação orientada por objetivos com benefícios e contrapartidas; preferência por bots leves; propostas de Edition Studio e launcher.
- 30/11/2026 — versão 0.1.0: consolidação documental e protocolo de atualização contínua.

## 18. Pendências antes da implementação

Confirmar versão exata de referência e materiais autorizados; identidade comercial e nomes originais; motor gráfico após testes; especificação temática detalhada; classes e atributos definitivos; fórmulas de XP, combate e economia; limites técnicos de números; política de equipamentos procedurais; regras de redistribuição; multiplicadores e isolamento de edições; arquitetura concreta de bots e população suportada; progresso com jogo fechado; escopo de Studio e modelador; orçamento, prazos, monetização e distribuição. Nenhum teste técnico, análise de arquivos do jogo ou benchmark foi executado nesta etapa.


### DEC-001 — Associação entre espécies e classes

- **Data:** 30/11/2026
- **Status:** Aprovada
- **Decisão:** Opção C — Liberdade com afinidades.

Todas as espécies poderão escolher qualquer classe disponível, preservando suas características biológicas e afinidades naturais.

Espécies e classes deverão ser entidades independentes na arquitetura do jogo, permitindo sua criação, configuração e expansão por meio do Game Studio.

As afinidades naturais deverão oferecer vantagens situacionais, sem tornar determinada combinação obrigatoriamente superior às demais.

O motor de balanceamento deverá considerar todas as combinações possíveis entre espécies, classes, atributos, habilidades e equipamentos.

Esta decisão será válida para todas as edições oficiais do jogo.

Os nomes, características específicas e valores matemáticos das afinidades permanecem pendentes de definição.

Nenhuma fórmula matemática anteriormente documentada foi alterada por esta decisão.


### DEC-002 — Funcionamento das afinidades naturais

- **Data:** 30/11/2026
- **Status:** Aprovada
- **Decisão:** Opção D — Sistema híbrido.

Cada espécie possuirá três mecanismos de diferenciação:

1. Distribuição diferenciada de atributos iniciais.
2. Bônus naturais permanentes e matematicamente controlados.
3. Capacidades biológicas exclusivas.

O sistema deverá preservar a identidade das espécies independentemente do nível alcançado pelo personagem.

As afinidades deverão ser configuráveis pelo Game Studio e validadas pelo Balance Engine, considerando todas as combinações de espécies, classes, especializações e equipamentos.

A distribuição específica de atributos, os valores dos bônus e as capacidades individuais permanecem pendentes de definição.

O sistema deverá respeitar integralmente a proibição de referências religiosas e mitológicas.

Esta decisão será aplicada a todas as edições oficiais do jogo.

Nenhuma fórmula matemática anteriormente documentada foi substituída ou modificada.


### DEC-003 — Definição das espécies iniciais

- **Data:** 30/11/2026
- **Status:** Aprovada
- **Decisão:** Opção B — Três arquétipos clássicos com nomes e identidades originais.

O jogo possuirá inicialmente três espécies inspiradas nos arquétipos humano, alado e selvagem do Perfect World de 2008–2009.

Todas deverão possuir nomes, aparências, origens, culturas e identidades próprias, sem referências religiosas, mitológicas ou sobrenaturais.

As espécies seguirão as decisões DEC-001 e DEC-002, garantindo liberdade de escolha de classes e um sistema híbrido de afinidades naturais.

A arquitetura deverá permitir a introdução de novas espécies por meio do Game Studio em futuras atualizações.

Os nomes oficiais, características biológicas, modelos tridimensionais, culturas e valores de balanceamento permanecem pendentes de definição.

Esta decisão será válida para todas as edições oficiais do jogo.

Nenhuma fórmula matemática anteriormente documentada foi modificada.


### DEC-004 — Definição das classes iniciais

- **Data:** 30/11/2026
- **Status:** Aprovada
- **Decisão:** Opção C — Seis classes iniciais com expansão planejada.

O jogo possuirá inicialmente seis classes inspiradas nos arquétipos clássicos do Perfect World de 2008–2009, com identidades, nomes, habilidades e aparências originais.

Os arquétipos iniciais serão:

- Combatente.
- Manipulador.
- Atirador.
- Restaurador.
- Colosso.
- Domador.

Os nomes são provisórios.

A arquitetura deverá permitir a criação e introdução contínua de novas classes por meio do Game Studio, sem exigir alterações estruturais no núcleo do jogo.

Todas as classes estarão disponíveis para todas as espécies, respeitando as decisões DEC-001, DEC-002 e DEC-003.

Novas classes deverão ser submetidas ao Balance Engine e ao Simulation Lab antes de sua publicação.

Engenheiro, Infiltrador, Estrategista e Químico ficam registrados como propostas de classes para futuras expansões, sem compromisso de implementação.

Nenhuma fórmula matemática anteriormente documentada foi modificada.


### DEC-005 — Sistema de atributos fundamentais e secundários

- **Data:** 30/11/2026
- **Status:** Aprovada
- **Decisão:** Opção D — Sistema híbrido extensível.

O jogo possuirá inicialmente quatro atributos fundamentais:

- Força (STR).
- Agilidade (AGI).
- Inteligência (INT).
- Vitalidade (VIT).

Os atributos fundamentais alimentarão o Balance Engine, responsável pelo cálculo dos atributos secundários em conjunto com espécie, classe, equipamentos, habilidades e demais modificadores.

Competências, proficiências, profissões e habilidades poderão possuir mecanismos de evolução independentes do nível geral do personagem.

O Game Studio deverá permitir a criação e configuração de novos atributos fundamentais e secundários, respeitando as regras de compatibilidade, migração de dados e balanceamento.

A distribuição de atributos continuará disponível nos modos manual, automático e personalizado, considerando os objetivos escolhidos pelo jogador.

As fórmulas deverão ser configuráveis e versionadas, permitindo parâmetros específicos para cada edição oficial.

Os valores iniciais, coeficientes matemáticos, limites e relações específicas entre atributos permanecem pendentes de aprovação.

Nenhuma fórmula anteriormente documentada foi descartada ou substituída.


### DEC-006 — Sistema de progressão infinita

- **Data:** 30/11/2026
- **Status:** Aprovada
- **Decisão:** Opção D — Sistema híbrido adaptável e configurável.

O jogo possuirá um sistema de progressão sem limite de nível definido pelo design, combinando progressão vertical e horizontal.

O crescimento do personagem poderá utilizar retornos marginais decrescentes, evitando inflação excessiva de poder e preservando a relevância dos sistemas de combate.

A progressão será composta por níveis, atributos, equipamentos, habilidades, especializações, competências e profissões.

O mundo possuirá regiões de dificuldade fixa, regiões de dificuldade variável e expedições escaláveis.

As fórmulas matemáticas deverão ser configuráveis, versionadas e submetidas ao Balance Engine e ao Simulation Lab antes de sua publicação.

Cada edição oficial poderá possuir parâmetros independentes de experiência, crescimento de poder, dificuldade e recompensas.

O Game Studio deverá permitir a configuração desses parâmetros, mediante validação e aprovação técnica.

As fórmulas anteriormente discutidas deverão permanecer documentadas, incluindo os modelos polinomial de experiência, logarítmico, linear e de raiz quadrada para crescimento de poder.

Os coeficientes matemáticos, tempos de evolução e limites de atributos secundários permanecem experimentais até sua validação.

A implementação deverá considerar precisão numérica, armazenamento, desempenho e compatibilidade de dados em níveis extremamente elevados.

Nenhuma fórmula anteriormente documentada foi descartada.


### DEC-007 — Sistema de combate

- **Status:** Aprovada
- **Decisão:** Opção D — Combate híbrido modular e configurável.

O jogo utilizará um motor de combate híbrido, combinando seleção de alvos, ataques automáticos, ataques manuais, habilidades direcionais, movimentação ativa e demais mecanismos de combate tradicional e de ação.

O Combat Engine deverá permitir a configuração individual das mecânicas de armas, habilidades, classes, criaturas e edições oficiais.

O combate será integrado ao Balance Engine e ao Simulation Lab.

Jogadores humanos e bots deverão utilizar as mesmas regras fundamentais de combate.

Os bots deverão executar decisões rotineiras por algoritmos leves, sem dependência obrigatória de modelos generativos.

O sistema deverá permitir a expansão dos tipos de dano, resistências, efeitos temporários e mecânicas de combate por meio do Game Studio.

Os tipos de dano deverão respeitar as diretrizes de ausência de religião e mitologia.

As fórmulas experimentais de redução de dano, dano final, crítico, esquiva e velocidade de ataque deverão ser preservadas na documentação.

Recomenda-se priorizar a implementação do combate tradicional e introduzir gradualmente as mecânicas avançadas.

Os coeficientes matemáticos, tipos específicos de dano e detalhes individuais das mecânicas permanecem pendentes de validação.

Nenhuma fórmula anteriormente documentada foi descartada.


### DEC-008 — Sistema de equipamentos e itemização

- **Data:** 30/11/2026
- **Status:** Aprovada
- **Decisão:** Opção D — Sistema híbrido de itemização.

O jogo utilizará três mecanismos complementares de itemização:

1. Equipamentos oficiais desenvolvidos pela equipe técnica.
2. Equipamentos gerados proceduralmente dentro das regras de balanceamento.
3. Equipamentos existentes que poderão evoluir continuamente.

A ausência de equipamentos oficiais para níveis elevados não deverá impedir a progressão dos jogadores.

O Equipment Studio deverá permitir a criação visual e modular de equipamentos, incluindo modelos tridimensionais, componentes, materiais, texturas, cores, dimensões, efeitos, atributos e requisitos de utilização.

O sistema deverá permitir a expansão das categorias de equipamentos e propriedades sem exigir a reconstrução do núcleo do jogo.

Os equipamentos deverão ser integrados ao Balance Engine, Simulation Lab, economia, profissões e sistema de progressão infinita.

As fórmulas experimentais de orçamento de poder, qualidade, aprimoramento e distribuição de propriedades deverão permanecer documentadas.

A geração procedural deverá respeitar restrições de compatibilidade, identidade visual, equilíbrio matemático e diretrizes temáticas.

Os sistemas de fabricação, desmontagem, reparação, reforja, personalização, conjuntos, transmogrificação e histórico permanecem registrados como propostas complementares.

Os coeficientes matemáticos, raridades, limites de aprimoramento e regras específicas de evolução permanecem pendentes de validação.

Nenhuma fórmula anteriormente documentada foi descartada.


### DEC-009 — Sistema de habilidades e especializações

- **Data:** 30/11/2026
- **Status:** Aprovada
- **Decisão:** Opção D — Sistema híbrido modular de habilidades.

O jogo utilizará um sistema de habilidades que combina desbloqueio por nível, proficiência por utilização, aprimoramento, árvores de especialização, modificadores e maestria contínua.

As habilidades deverão permanecer compatíveis com a progressão infinita dos personagens.

O Skill Engine deverá permitir a criação de novas habilidades e especializações sem exigir alterações estruturais no núcleo do jogo.

O Skill Studio deverá permitir a configuração visual de animações, efeitos, fórmulas, alcance, recursos, requisitos e comportamentos.

Os bots deverão interpretar as propriedades das habilidades através de metadados estruturados, sem depender obrigatoriamente de modelos generativos.

As habilidades deverão respeitar as diretrizes de ausência de religião e mitologia.

O Balance Engine e o Simulation Lab deverão validar novas habilidades e alterações de balanceamento.

As fórmulas experimentais de maestria, dano, recarga e consumo energético deverão ser preservadas.

A progressão por utilização deverá possuir mecanismos contra exploração repetitiva artificial.

Os coeficientes, requisitos, limites e regras individuais de especialização permanecem pendentes de validação.

Nenhuma fórmula anteriormente documentada foi descartada.


### DEC-010 — Sistema de recursos de combate

- **Data:** 30/11/2026
- **Status:** Aprovada
- **Decisão:** Opção A — Sistema clássico.

O jogo utilizará inicialmente três recursos fundamentais compartilhados pelas classes e espécies:

1. Vida (HP).
2. Energia (EP).
3. Impulso (IP).

O sistema deverá preservar a simplicidade do combate clássico, evitando a necessidade de administrar uma quantidade excessiva de recursos.

A barra independente de resistência (SP) e os recursos exclusivos por classe ou espécie não serão adotados no escopo aprovado.

As capacidades, regenerações, custos e regras de geração dos recursos deverão ser configuráveis e integradas ao Balance Engine.

Cada edição oficial poderá possuir parâmetros independentes de balanceamento.

Os jogadores humanos e artificiais deverão respeitar as mesmas regras fundamentais de utilização e recuperação dos recursos.

As nomenclaturas definitivas deverão respeitar as diretrizes de ausência de religião e mitologia.

As fórmulas anteriormente discutidas deverão ser preservadas, inclusive aquelas relacionadas às alternativas não escolhidas, identificando-as como propostas arquivadas.

Os coeficientes matemáticos, capacidades máximas e regras específicas de recuperação permanecem pendentes de validação.


### DEC-011 — Sistema de jogadores artificiais

- **Data:** 01/12/2026
- **Status:** Aprovada
- **Decisão:** Opção D — Sistema híbrido de autonomia e simulação adaptativa.

O jogo possuirá jogadores artificiais autônomos, persistentes e capazes de perseguir objetivos individuais e coletivos.

As atividades rotineiras deverão utilizar algoritmos tradicionais de inteligência artificial, sem dependência obrigatória de modelos generativos.

O Agent Engine deverá implementar níveis adaptativos de simulação, considerando distância, relevância, interação e orçamento computacional.

Os jogadores artificiais deverão possuir identidade, personalidade, objetivos, inventário, equipamentos, recursos financeiros, progressão e histórico persistentes.

As regras fundamentais de combate, economia e progressão deverão ser compartilhadas entre jogadores humanos e artificiais.

A simulação simplificada deverá preservar a consistência dos resultados e evitar geração descontrolada de experiência, itens ou riqueza.

O uso de inteligência generativa será opcional e destinado a situações nas quais sua utilização apresente benefícios relevantes.

O Agent Studio deverá permitir a configuração de perfis comportamentais, objetivos, prioridades e parâmetros de simulação.

As fórmulas experimentais de Utility AI, custo computacional, redução de custo e orçamento de processamento deverão permanecer documentadas.

As metas populacionais de 10, 50, 100, 500, 1.000 e 5.000 bots permanecem experimentais e dependentes de benchmarks.

A evolução dos bots enquanto o jogo estiver fechado permanece pendente de decisão.

Nenhuma fórmula anteriormente documentada foi descartada.


### DEC-012 — Sistema de mapas e mundo aberto

- **Data:** 01/12/2026
- **Status:** Aprovada
- **Decisão:** Opção D — Mundo híbrido expansível.

O jogo utilizará uma arquitetura de mundo aberto híbrida, combinando regiões oficiais desenvolvidas manualmente, geração procedural controlada, carregamento contínuo e instâncias especializadas.

O mundo deverá permitir expansão territorial sem exigir a reconstrução dos mapas existentes.

Serão preservadas as categorias de regiões fixas, regiões variáveis e expedições escaláveis aprovadas na DEC-006.

O World Engine deverá integrar o carregamento espacial à simulação adaptativa dos jogadores artificiais.

O World Studio deverá permitir a criação, configuração, importação, validação e expansão de mapas.

As regiões deverão possuir identidade visual própria e respeitar as diretrizes de ausência de religião e mitologia.

A arquitetura deverá contemplar exploração terrestre, aérea, aquática e subterrânea, respeitando as futuras decisões de movimentação e transporte.

As expansões deverão preservar personagens, inventários, progressão e estados persistentes.

As fórmulas experimentais de carregamento por setores, área, memória e dificuldade regional deverão permanecer documentadas.

Os sistemas de clima, ecossistemas, transformações regionais e desenvolvimento de assentamentos permanecem como propostas complementares.

As dimensões do mundo, quantidade de regiões, parâmetros de geração procedural e limites de desempenho permanecem pendentes de validação.

Nenhuma fórmula anteriormente documentada foi descartada.


### DEC-013 — Sistema de inimigos e chefes

- **Data:** 01/12/2026
- **Status:** Aprovada
- **Decisão:** Opção D — Sistema híbrido modular de inimigos e chefes.

O jogo utilizará um sistema híbrido de criaturas oficiais, variantes procedurais, comportamentos adaptativos, chefes personalizados e escalabilidade controlada.

O Creature Engine deverá permitir a criação de novas famílias de criaturas, categorias de dificuldade, comportamentos, habilidades e recompensas sem exigir alterações estruturais no núcleo do jogo.

O sistema deverá reutilizar componentes de inteligência artificial do Agent Engine quando tecnicamente apropriado.

As criaturas deverão respeitar as categorias de dificuldade regional estabelecidas na DEC-006 e a arquitetura de mundo aberto aprovada na DEC-012.

A geração procedural deverá respeitar compatibilidade anatômica, animações, colisões, locomoção, identidade visual e balanceamento.

Os chefes poderão possuir múltiplas fases, comportamentos específicos e mecânicas estratégicas.

O Creature Studio deverá permitir a criação, configuração, validação e publicação de novas criaturas pela equipe técnica.

As criaturas deverão possuir identidade própria, sem referências religiosas ou mitológicas.

O Balance Engine e o Simulation Lab deverão validar atributos, dificuldade, recompensas e comportamentos.

As fórmulas experimentais de poder, vida, dano, defesa, tempo de combate, recuperação populacional e experiência deverão permanecer documentadas.

As categorias específicas de inimigos, multiplicadores, ecossistemas, migração e reprodução permanecem como propostas pendentes de validação.

Nenhuma fórmula anteriormente documentada foi descartada.



### DEC-014 — Sistema de missões e eventos

- **Data:** 01/12/2026
- **Status:** Aprovada
- **Decisão:** Opção D — Sistema híbrido modular de missões e eventos.

O jogo utilizará missões oficiais, procedurais, emergentes, recorrentes e eventos dinâmicos.

O Quest Engine e o Event Engine deverão permitir a criação e expansão de conteúdo sem exigir alterações estruturais no núcleo do jogo.

As missões emergentes poderão ser originadas por acontecimentos econômicos, ambientais, sociais e comportamentais do mundo persistente.

Os jogadores humanos e artificiais deverão compartilhar as regras fundamentais de participação, conclusão e obtenção de recompensas.

O sistema deverá distinguir missões pessoais de contratos compartilhados, preservando o acesso do jogador às missões essenciais.

O Quest & Event Studio deverá permitir a criação visual de objetivos, condições, diálogos, etapas, caminhos alternativos, recompensas e consequências.

A geração automática de missões deverá funcionar sem dependência obrigatória de inteligência generativa.

As missões e eventos deverão respeitar as diretrizes de ausência de religião e mitologia.

O sistema deverá preservar missões em andamento durante atualizações e impedir objetivos impossíveis ou duplicação indevida de recompensas.

O Balance Engine e o Simulation Lab deverão validar dificuldade, recompensas e eficiência das atividades.

As fórmulas experimentais de prioridade, experiência, recompensas monetárias, repetição e eficiência temporal deverão permanecer documentadas.

Os parâmetros matemáticos, categorias específicas, frequência dos eventos e regras de repetição permanecem pendentes de validação.

Nenhuma fórmula anteriormente documentada foi descartada.


### DEC-015 — Sistema de economia e comércio

- **Data:** 01/12/2026
- **Status:** Aprovada
- **Decisão:** Opção D — Economia híbrida modular autorregulada.

O jogo utilizará um sistema econômico híbrido, combinando comércio tradicional, mercado livre, economias regionais, produção, consumo e mecanismos de estabilidade monetária.

O Economy Engine deverá controlar a circulação monetária, transações, estoques, formação de preços e indicadores econômicos.

Os jogadores humanos e artificiais deverão respeitar as mesmas regras fundamentais de propriedade, comércio e disponibilidade de recursos.

As transações deverão preservar a consistência dos saldos e inventários, impedindo duplicações indevidas de moedas e mercadorias.

Os mecanismos de autorregulação deverão ser transparentes, configuráveis e submetidos à validação técnica.

As edições clássica e acelerada deverão possuir economias independentes.

A arquitetura deverá permitir a utilização de atributos, competências comerciais e reputação em negociações elegíveis.

Os materiais de níveis anteriores poderão permanecer economicamente relevantes através de cadeias produtivas, fabricação e evolução de equipamentos.

O Economy Studio deverá permitir configurar e monitorar mercados, moedas, preços, produção, consumo, taxas e comportamento comercial dos jogadores artificiais.

O Simulation Lab deverá permitir simulações econômicas aceleradas para identificar inflação, escassez, concentração de riqueza e desequilíbrios.

As fórmulas experimentais de formação de preços, circulação monetária, inflação, negociação, lucro e avaliação de oportunidades deverão permanecer documentadas.

As taxas, multiplicadores, limites de preços, quantidade de moedas e mecanismos específicos de autorregulação permanecem pendentes de validação.

Nenhuma fórmula anteriormente documentada foi descartada.


### DEC-016 — Sistema de profissões e fabricação

- **Data:** 01/12/2026
- **Status:** Aprovada
- **Decisão:** Opção D — Sistema híbrido modular de profissões e fabricação.

O jogo utilizará um sistema híbrido de profissões, combinando receitas tradicionais, progressão profissional independente, especializações, fabricação modular, pesquisa e experimentação controlada.

A evolução profissional deverá ser independente do nível de combate do personagem e não possuir limite máximo definitivo por design.

Os atributos primários poderão influenciar a eficiência profissional, mas não substituirão as competências e os requisitos específicos de cada profissão.

O Profession Engine deverá integrar-se aos sistemas de equipamentos, economia, progressão e jogadores artificiais.

A fabricação modular deverá respeitar os orçamentos de poder e as regras de compatibilidade definidos pelo Balance Engine.

Os jogadores artificiais deverão utilizar as mesmas regras fundamentais de coleta, fabricação e consumo de recursos dos jogadores humanos.

O Profession Studio deverá permitir a criação e configuração de novas profissões, receitas, materiais, componentes, ferramentas e especializações.

A descoberta de receitas deverá respeitar propriedades e combinações autorizadas pela equipe técnica.

As fórmulas experimentais de experiência profissional, qualidade, custos, rentabilidade e eficiência deverão permanecer documentadas.

A lista definitiva de profissões, os requisitos de especialização, os modos de automação, os coeficientes matemáticos e as regras de qualidade permanecem pendentes de validação.

Nenhuma fórmula anteriormente documentada foi descartada.



### DEC-017 — Sistema de morte e recuperação

- **Data:** 01/12/2026
- **Status:** Aprovada
- **Decisão:** Opção D — Sistema híbrido modular de derrota e recuperação.

O jogo utilizará um sistema de incapacitação, assistência de aliados, recuperação em locais seguros e penalidades configuráveis conforme o contexto da atividade.

O Recovery Engine deverá integrar-se aos sistemas de combate, progressão, equipamentos, economia e jogadores artificiais.

O sistema deverá proteger o progresso acumulado, evitando regressão de níveis e perda de equipamentos permanentes em atividades comuns.

Atividades especiais de alto risco poderão possuir consequências diferenciadas, previamente informadas aos participantes.

Os personagens deverão possuir uma alternativa básica de recuperação mesmo quando não dispuserem de recursos financeiros.

Os jogadores artificiais deverão respeitar as mesmas regras fundamentais de derrota e recuperação dos jogadores humanos.

Os estados de incapacitação e recuperação deverão ser preservados durante operações de salvamento e carregamento.

As edições clássica e acelerada poderão possuir parâmetros independentes de recuperação e penalidades.

O Recovery Studio deverá permitir configurar estados, penalidades, assistência, locais seguros, ferimentos, custos e temporizadores.

O sistema deverá respeitar integralmente as diretrizes de ausência de religião e mitologia.

As fórmulas experimentais de perda de experiência, incapacitação, recuperação, durabilidade, reparação e avaliação de riscos deverão permanecer documentadas.

Os percentuais de penalidade, tempos, custos, ferimentos temporários e demais regras específicas permanecem pendentes de validação.

Nenhuma fórmula anteriormente documentada foi descartada.


### DEC-018 — Sistema de grupos e guildas

- **Data:** 01/12/2026
- **Status:** Aprovada
- **Decisão:** Opção D — Sistema social híbrido modular.

O jogo utilizará um sistema social híbrido, combinando grupos tradicionais, relacionamentos persistentes, guildas autônomas, organizações especializadas, alianças e objetivos coletivos.

Os jogadores humanos e artificiais poderão criar, administrar e integrar grupos e guildas.

Os jogadores artificiais deverão possuir autonomia para aceitar ou recusar convites, desenvolver relacionamentos, estabelecer objetivos coletivos e participar de organizações.

As guildas poderão possuir progressão independente, patrimônio coletivo, cargos, permissões, instalações e especializações.

A progressão das guildas não deverá possuir limite máximo definitivo por design, mas seus benefícios deverão respeitar mecanismos de balanceamento e retornos decrescentes.

O Social Engine deverá integrar-se aos sistemas de jogadores artificiais, economia, combate, progressão e mundo persistente.

O Guild Controller deverá permitir a administração simplificada de objetivos organizacionais, preservando a autonomia individual dos integrantes.

As recompensas coletivas deverão considerar diferentes formas de contribuição, incluindo combate, proteção, recuperação, controle e cumprimento de objetivos.

Os recursos coletivos deverão possuir controle de propriedade, permissões e registro de transações.

O Social Studio deverá permitir configurar grupos, guildas, relacionamentos, cargos, permissões, alianças, recrutamento, objetivos, instalações e comportamento organizacional.

O Simulation Lab deverá permitir avaliar concentração de poder, estabilidade econômica, comportamento social e custo computacional.

As fórmulas experimentais de compatibilidade, relacionamentos, progressão coletiva, distribuição de recompensas, tesouraria e desempenho deverão permanecer documentadas.

Os limites de integrantes, cargos, benefícios, instalações, pesos matemáticos e mecanismos diplomáticos específicos permanecem pendentes de validação.

Nenhuma fórmula anteriormente documentada foi descartada.


### DEC-019 — Sistema de PvE e PvP

- **Data:** 01/12/2026
- **Status:** Aprovada
- **Decisão:** Opção D — Sistema híbrido modular de PvE e PvP.

O jogo utilizará um sistema modular de atividades PvE, PvP, GvG e PvPvE.

O Activity Engine deverá permitir cadastrar modalidades, objetivos, requisitos, participantes, recompensas, condições de vitória e regras de balanceamento.

As modalidades poderão utilizar poder real, normalizado ou padronizado, sem modificar permanentemente os atributos dos personagens.

O sistema competitivo deverá possuir mecanismos de classificação independentes do nível do personagem.

Os jogadores artificiais poderão participar de atividades cooperativas e competitivas, respeitando as mesmas regras fundamentais dos jogadores humanos.

Os bots deverão possuir competências competitivas configuráveis, sem acesso injustificado a informações ocultas.

As regiões e atividades deverão apresentar previamente suas condições de segurança, competição e risco.

As disputas territoriais poderão integrar objetivos estratégicos, econômicos e coletivos, evitando monopólios permanentes sobre conteúdos fundamentais.

As temporadas competitivas não deverão remover a progressão permanente dos personagens.

As edições clássica e acelerada deverão possuir parâmetros competitivos independentes.

O Activity Studio deverá permitir configurar modalidades, arenas, territórios, classificações, temporadas, recompensas, segurança e normalização.

O Simulation Lab deverá permitir simulações competitivas aceleradas, complementadas por testes reais do Combat Engine.

As fórmulas experimentais de normalização, classificação, pontuação territorial, temporadas, reação artificial e modificadores deverão permanecer documentadas.

As modalidades específicas, quantidades de participantes, categorias competitivas, multiplicadores, recompensas e parâmetros matemáticos permanecem pendentes de validação.

Nenhuma fórmula anteriormente documentada foi descartada.


### DEC-020 — Montarias, voo e transporte

- **Data:** 01/12/2026
- **Status:** Aprovada
- **Decisão:** Opção D — Sistema híbrido modular de transporte.

O jogo utilizará um sistema modular de locomoção terrestre, aérea, aquática e coletiva.

As espécies poderão possuir capacidades biológicas distintas de locomoção, preservando o acesso das demais espécies aos conteúdos fundamentais do mundo.

As montarias biológicas poderão possuir treinamento, desenvolvimento, equipamentos e especializações.

Os veículos tecnológicos poderão possuir componentes, melhorias estruturais, calibração e especializações.

A evolução dos transportes deverá respeitar mecanismos de retornos decrescentes e limites técnicos de desempenho.

O Mobility Engine deverá permitir cadastrar novas modalidades de transporte sem alterações estruturais no núcleo do jogo.

O transporte deverá integrar-se aos sistemas de economia, profissões, comércio regional, guildas e exploração.

Os jogadores humanos e artificiais poderão utilizar serviços de transporte, respeitando custos, requisitos, riscos e tempos de deslocamento.

A simulação dos deslocamentos dos jogadores artificiais deverá utilizar níveis adaptativos de detalhamento.

O sistema de transporte deverá respeitar os recursos fundamentais aprovados na DEC-010, sem introduzir uma quarta barra universal de resistência.

O combate durante o deslocamento deverá possuir regras configuráveis por modalidade.

As edições clássica e acelerada deverão possuir parâmetros independentes de mobilidade e progressão.

O Mobility Studio deverá permitir criar e configurar montarias, veículos, componentes, animações, rotas, serviços, atributos e regras de desenvolvimento.

O World Engine deverá considerar a velocidade de deslocamento no planejamento do carregamento espacial.

As fórmulas experimentais de velocidade, progressão, tarifas, negociação, seleção de rotas e pré-carregamento deverão permanecer documentadas.

Os valores de velocidade, limites técnicos, custos, componentes, condições ambientais e regras específicas de transporte permanecem pendentes de validação.

Nenhuma fórmula anteriormente documentada foi descartada.


### DEC-021 — Identidade visual e direção artística

- **Data:** 01/12/2026
- **Status:** Aprovada
- **Decisão:** Opção E — Sistema modular de temas gráficos intercambiáveis com estilo clássico remasterizado inicial.

O jogo deverá utilizar inicialmente uma direção artística clássica remasterizada, inspirada na experiência visual dos MMORPGs de 2008–2009, com identidade e recursos originais ou devidamente licenciados.

A arquitetura deverá separar a lógica do jogo de sua representação visual.

O jogador poderá selecionar diferentes temas gráficos sem perder personagens, equipamentos, atributos, inventário ou progresso.

Os temas gráficos serão independentes das edições clássica e acelerada.

A arquitetura deverá permitir a introdução futura de temas artísticos, semirrealistas, realistas e outras direções visuais.

Cada tema poderá possuir configurações independentes de qualidade gráfica.

O Visual Theme Engine deverá resolver as representações visuais associadas aos elementos do jogo.

A mudança de tema não deverá alterar atributos, regras de combate, economia, colisões fundamentais ou progressão, nem conceder vantagens competitivas indevidas.

Os pacotes gráficos opcionais poderão ser distribuídos independentemente pelo launcher.

O sistema deverá possuir mecanismos de compatibilidade e fallback para recursos visuais indisponíveis.

O Art Studio deverá possuir ferramentas de administração, criação, validação e publicação de temas gráficos.

O desenvolvimento inicial deverá priorizar computadores de menor capacidade, considerando a possibilidade de adaptação futura para dispositivos móveis.

A versão mobile não será requisito obrigatório da primeira versão jogável.

Todas as diretrizes de ausência de referências religiosas e mitológicas deverão ser respeitadas em todos os temas.

As fórmulas anteriormente discutidas sobre desempenho, intensidade visual, geometria e consumo de memória deverão permanecer documentadas.

Os nomes dos temas, requisitos mínimos, tamanhos de pacotes, parâmetros gráficos, mecanismos de distribuição e cronograma de lançamento permanecem pendentes de validação.

Nenhuma fórmula anteriormente documentada foi descartada.


### DEC-022 — Universo, história e identidade narrativa

- **Data:** 02/12/2026
- **Status:** Aprovada
- **Decisão:** Opção D — Universo híbrido secular e expansível.

O jogo deverá possuir um universo original que combine civilizações, desenvolvimento tecnológico, diversidade biológica, exploração, comércio, conflitos territoriais e descobertas científicas.

O universo não deverá utilizar referências religiosas ou mitológicas.

As capacidades extraordinárias dos personagens e criaturas deverão possuir explicações coerentes com as regras naturais, biológicas, energéticas ou tecnológicas fictícias do universo.

A narrativa deverá permitir a introdução contínua de novas regiões, espécies, classes, criaturas, tecnologias, civilizações e acontecimentos.

A história deverá integrar-se aos sistemas de missões, eventos, economia, exploração e jogadores artificiais.

Os elementos narrativos deverão respeitar a independência entre espécies e classes.

As edições clássica e acelerada poderão compartilhar o mesmo universo narrativo.

Os temas gráficos deverão representar o mesmo universo, preservando sua identidade e coerência.

O projeto deverá possuir documentação centralizada sobre a história, cronologia, civilizações, espécies, terminologia e regras do universo.

Os nomes definitivos, acontecimentos históricos, características culturais, origens específicas e explicações científicas fictícias permanecem pendentes de elaboração e aprovação.

Nenhuma fórmula ou decisão anteriormente aprovada foi descartada.


### DEC-023 — Interface e experiência do usuário

- **Data:** 02/12/2026
- **Status:** Aprovada
- **Decisão:** Opção D — Interface híbrida modular e intercambiável.

O jogo deverá utilizar inicialmente uma interface clássica remasterizada, com identidade visual original.

A arquitetura deverá permitir a criação de interfaces modernas, minimalistas, personalizadas e adaptadas a diferentes dispositivos.

A interface deverá ser independente da edição do jogo e do tema gráfico selecionado.

O UI Engine deverá administrar componentes reutilizáveis, apresentação de informações e encaminhamento de ações autorizadas.

O Layout Engine deverá permitir organizar componentes e adaptar a interface a diferentes resoluções e dispositivos.

O UI Theme Engine deverá administrar estilos, cores, fontes, ícones e demais propriedades visuais.

A interface não deverá ser responsável pela execução das regras fundamentais do jogo.

O jogador poderá personalizar componentes, atalhos, layouts e configurações de acessibilidade, respeitando as restrições de integridade e equilíbrio competitivo.

A representação de valores numéricos deverá ser independente da precisão utilizada pelos sistemas internos.

A interface deverá respeitar os três recursos fundamentais aprovados na DEC-010: HP, EP e IP.

O REA Game Studio deverá possuir um módulo UI Studio para criação, administração, validação e publicação de interfaces.

A arquitetura deverá considerar a possibilidade de adaptação futura para dispositivos móveis, sem tornar essa plataforma obrigatória na primeira versão.

Os layouts definitivos, atalhos, componentes específicos, parâmetros de acessibilidade e cronograma de implementação permanecem sujeitos à validação.

Todas as fórmulas e decisões anteriores deverão permanecer preservadas.

### DEC-027 — Escopo da primeira versão jogável

- **Status:** Aprovada — Opção D, desenvolvimento híbrido e incremental.

A primeira versão jogável deverá evoluir da preparação segura e investigação autorizada para fundação técnica própria, experiência clássica jogável, expansão progressiva e evolução independente. O vertical slice proposto inclui uma espécie/classe, uma cidade/região, aproximadamente dez criaturas, cinco habilidades, dez missões, dez bots, trinta itens e níveis iniciais 1–10, sem converter essas quantidades em metas validadas. Deve operar offline, com HP/EP/IP, STR/AGI/INT/VIT, movimentação terrestre/voo/natação, combate por alvo, persistência local e interface clássica remasterizada. A arquitetura permanece preparada para as três espécies e seis classes aprovadas.

### DEC-028 — Desenvolvimento com múltiplas IAs

- **Status:** Aprovada — Opção D, metodologia híbrida e adaptativa.

O trabalho poderá distribuir papéis entre ferramentas e agentes, preservando independência de fornecedor, conhecimento persistente, checkpoints, evidências reutilizáveis, isolamento de alterações e revisão proporcional ao risco. Funções são conceituais e não exigem simultaneidade, modelo exclusivo, gasto automático ou API gratuita. A distribuição experimental de carga não é medição de consumo real.

### DEC-029 — Execução autônoma supervisionada

- **Status:** Aprovada — Opção D, autonomia híbrida, progressiva e supervisionada.

A operação começa supervisionada e só avança após validação. Pausa e STOP devem ser persistentes, confirmando checkpoint e permitindo retomada segura. Na prioridade fixa entre executores elegíveis: Claude, ChatGPT, Gemini e plataformas gratuitas. Limites não verificáveis devem ser informados como desconhecidos. Modelos de roteamento, orçamento e recuperação permanecem experimentais; nenhuma automação foi implementada.

### DEC-030 — Testes, distribuição e atualizações

- **Status:** Aprovada — Opção D, sistema híbrido, modular e progressivo.

Test Studio, Simulation Lab, Content Validator, Performance Lab, Release Manager, Save Manager e Launcher compõem a arquitetura conceitual. O produto deve separar ambientes, versões de software/conteúdo/balanceamento/temas/saves, canais e rollback; preservar backups, migrações isoladas e ausência de perda silenciosa de progresso. Fórmulas de atualização e simulação são experimentais. Nenhum teste do jogo, launcher ou publicação foi realizado.



