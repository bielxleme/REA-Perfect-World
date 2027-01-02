# Proposta — próximos lotes e uso da CI seletiva

**Estado atual (`SRC-218`, 02/01/2027):** a **sequência** P-0, LOTE063 e P-1 a P-5 está `APPROVED`, condicionada aos gates e dependências existentes, com os ajustes da [seção 7](#7-aprovação-da-sequência-e-ensaio-da-ci-seletiva-src-218). Aprovar a ordem **não autoriza implementar** nenhum lote. A parte de CI seletiva continua `PROPOSED`.

**Estado no primeiro registro (histórico):** `PROPOSED` (`SRC-217`, 02/01/2027). Nada aqui estava autorizado nem aprovado. Não altera [roadmap e gates](ROADMAP-AND-GATES.md), critérios de aceite, [CI-RES-01-B](../../decisions/CI-RES-01-B.md), GD97 ou a numeração de lotes. Base das diretrizes: [VIS-01–08](../../decisions/VISUAL-QUALITY-DIRECTIONS.md).

## 1. Ponto de partida (conferido em 02/01/2027, por leitura)

| Fato | Evidência |
| --- | --- |
| O cliente não tem áudio nem partículas e não versiona imagens, sons, modelos ou fontes | busca em `game/client` |
| Aparências já são dados: `region-art.json`, `creature-looks.json`, `equipment-looks.json`, `ability-looks.json`, `npc-looks.json`, `appearance.json` | arquivos do cliente |
| A CI roda o Godot sem janela: aparência, legibilidade e som **não são verificados** por ela | registros dos lotes 061 e 062 |
| Memória em janela já perto do teto: 959,2 MiB de 1024 na suíte `hud` (LOTE062) | [validação do LOTE062](../../history/LOT-062-VALIDATION.md) |
| Memória sob a CI: pico do job 396,2 MiB de 480 | execução `20270101T214351Z-b3c25fcf` |
| O registro de observabilidade já mede quadro p95 e máximo e o pico do job | [LOTE062-B](../../history/LOT-062-B-VALIDATION.md) |

A memória é o primeiro risco de qualquer evolução visual: por isso a proposta começa medindo.

## 2. Sequência proposta

Os rótulos `P-` são da proposta. O número oficial é atribuído na autorização; o **LOTE063 continua sendo o sistema inicial de coleta** e não muda de escopo.

| Ordem | Rótulo | Entrega perceptível | Escopo |
| --- | --- | --- | --- |
| 1 | `P-0` Linha de base visual (curto, sem código de jogo) | Capturas do estado atual, sugestões GOV-006 numeradas e orçamento | Capturas com autorização própria; medição de memória e quadro; guia visual do Vale; pesquisa GOV-005 de assets, áudio, partículas e licenças |
| 2 | LOTE063 — coleta inicial | Coletar recursos no Vale, com retorno visual simples | Core, contratos, save e cliente, conforme pedido próprio |
| 3 | `P-1` Câmera | Acompanhamento configurável, visão elevada, sensibilidade, tratamento de obstáculos | Só cliente; primeira pessoa como experimento em exploração, fora do combate |
| 4 | `P-2` Ambiente do Vale | Terreno, vegetação, arquitetura, iluminação e dois perfis gráficos | Conteúdo original sobre `make_region.py` e `region-art.json` |
| 5 | `P-3` Personagem e interface | Modelo e animações do herói, equipamentos visíveis, acabamento da interface | Sobre `humanoid.gd`, `equipment_visuals.gd` e `ui_theme.gd` |
| 6 | `P-4` Combate audiovisual | Uma habilidade completa em quatro fases (RV-04) com os primeiros sons | Sobre `ability_fx.gd`; eventos confirmados pelo Core |
| 7 | `P-5` Aceite integrado do piloto | Vale como referência artística (VIS-07) | Avaliação especializada de UI/UX, aceite humano, orçamento confirmado |

`P-0` é documental e de medição e pode ocorrer antes ou em paralelo ao LOTE063 sem lhe ampliar o escopo. A câmera vem antes do ambiente porque define distâncias e ângulos, e com eles o detalhe que vale produzir. Se o proprietário preferir o impacto de combate mais cedo, `P-4` pode vir antes de `P-2`, ao custo de refazer ajustes quando o cenário mudar.

### Dependências, riscos e aceite

| Rótulo | Depende de | Riscos principais | Critérios de aceite |
| --- | --- | --- | --- |
| `P-0` | Autorização de janela e de pesquisa | Orçamento definido sem hardware de referência | Capturas identificadas; memória e quadro medidos; sugestões priorizadas; origens e licenças listadas; orçamento aprovado pelo proprietário |
| LOTE063 | Pedido próprio | Absorver ecossistemas ou o piloto | Coleta confiável e expansível, independente dos sistemas `EXPERIMENTAL`; evidência visual anexada |
| `P-1` | `P-0` | Enjoo, câmera dentro de geometria (`BACKLOG-045B-CAM-001`), clique para andar afetado | Controles clássicos preservados; regras do Core idênticas; sensibilidade configurável; aceite humano de conforto |
| `P-2` | `P-0`, `P-1`, assets com licença | Memória; importação de arquivos binários pela CI sem janela (não verificada); tamanho do repositório | Dentro do orçamento nos dois perfis; mesma colisão, regras e informação; proveniência por asset |
| `P-3` | `P-2` | Animação fora de sincronia; interface a cobrir o combate | Equipamentos visíveis; nível e poder sem efeito na aparência; GOV-006 especializada |
| `P-4` | `P-3`; formato dos eventos do Core (LAC-STU-04) | Efeito ocultar perigo; flashes e tremor; ampliar contrato do Core | Efeito segue só o evento confirmado; indicadores essenciais visíveis; controles de intensidade; mesmo resultado no Core com efeitos ligados e desligados |
| `P-5` | `P-1` a `P-4` | Aceite só funcional | Os cinco elementos juntos no Vale, aceite humano e orçamento cumprido |

Gates: tudo é conteúdo original com dados sintéticos na Frente B (D35-02), sem asset, GFX ou áudio do PW (D35-06). Não cruza `GATE-001` nem `0.0.1-G`.

## 3. Ferramentas e REA Studio, na medida do uso

- Reaproveitar primeiro: os arquivos de aparência, `make_region.py`, o supervisor, `play.py`, o registro de observabilidade e o SimLab para conferir eventos e tempos (PA-RV-01).
- Não criar editor antes da necessidade: quando a mesma edição manual de um arquivo de aparência se repetir em três entregas, avaliar (GOV-005) uma pré-visualização ou um validador desse arquivo. O número três é sugestão.
- Ferramentas externas de arte e som: só com licença conhecida e autorização própria.

## 4. Menos repetição e menos rodadas

| Proposta | Efeito | Limite |
| --- | --- | --- |
| Durante o desenvolvimento, só as suítes que leem o que mudou | Resposta em minutos | Não é CI |
| Uma CI integral por lote, depois da auditoria e das correções | Evita repetir uma execução de cerca de 41 min | Critério de aceite atual preservado |
| Reunir num pedido a implementação, os testes dirigidos e a evidência visual | Menos idas e vindas | Publicação, CI e referência continuam com autorização própria |
| Um registro de decisões e um de validação por lote, com o estado atual no topo | Menos documentos a sincronizar | GOV-003 |
| CI longa em terminal independente, com o comando ensaiado | Evita a interrupção e a falha das duas primeiras tentativas do LOTE062-B | — |

## 5. Avaliação da CI seletiva

A referência `20270101T214351Z-b3c25fcf` é reconhecida pela busca da CI seletiva, mas **nenhuma execução seletiva real foi feita** com ela nem com o plano de 180 etapas. Não foi localizada execução seletiva real registrada depois do plano de 124 etapas (`SRC-101`).

### O que os registros da referência mostram

| Grupo de etapas (180) | Quantidade | Tempo na referência |
| --- | --- | --- |
| Sempre executadas | 14 | 56 s |
| Nunca reaproveitadas (reprodutibilidade) | 2 | 25 s |
| Dependem do domínio `client` (suítes Godot e `obs-godot-check`) | 38 | 1511 s |
| Dependem de `data` + `client-data` | 26 | 739 s |
| Dependem só de `data` | 97 | 46 s |
| Compilação e autotestes da CI | 3 | 65 s |

As 164 etapas com política de reuso têm registro marcado como reaproveitável. Soma das etapas: 2443 s.

### Economia esperada (estimativa por domínio, não medida)

| Mudança | Executa no mínimo | Economia máxima sobre a soma |
| --- | --- | --- |
| Só documentação | nada precisa rodar: a documentação não entra nos domínios nem no `source_tree_hash` | — |
| Um script `.gd` do cliente | 14 sempre + 38 do cliente (cerca de 1567 s) | cerca de 36% |
| Um `.json` do cliente (inclui aparências) | as anteriores + 26 (cerca de 2306 s) | cerca de 6% |
| Core, contratos ou dados | quase tudo | pequena |

Etapas que leem artefatos de etapas reexecutadas podem rodar também, o que reduz a economia. **Conclusão:** para o trabalho visual que vem, a seletiva ganha pouco. O ganho maior está em suítes dirigidas durante o desenvolvimento.

### Condições de uso seguro (propostas)

1. Só como verificação intermediária; **nunca** como aceite de lote, publicação ou promoção de referência.
2. Referência integral, reprodutível e `PASSED` do mesmo lote publicado, com o estado isolado dela preservado.
3. Mesmo computador e mesmo tipo de terminal: `PATH`, variáveis, versão do Windows, Python, SDK e Godot entram na impressão, e diferença neles anula o reuso.
4. Conferir depois a lista do que foi executado e do que foi reaproveitado, com o motivo.
5. Não encadear: uma execução seletiva aprovada passa a ser a referência; antes de confiar em outra, renovar com uma integral ou restaurar o ponteiro.
6. Antes do primeiro uso no plano de 180: ensaio em estado isolado com sonda reversível, como em `SRC-101`.

### Critérios de invalidação (já implementados; a proposta não os muda)

Reexecuta quando muda o comando, as saídas declaradas ou as seeds; os arquivos dos domínios da etapa; os arquivos citados nos argumentos; as importações Python; a árvore `bin/Release`; os artefatos lidos; o motor da CI; ferramentas, dependências, SDK ou ambiente. Também reexecuta sem política, com selo ou objeto que não confere, com insumo não comprovável ou com referência não aprovada. `sdk`, `restore`, vulnerabilidades e `contained-tests` rodam sempre.

### Situações que continuam exigindo CI integral

- Aceite de lote, publicação e nova referência.
- Mudança no motor da CI, no supervisor, em `toolkit/` ou no próprio mapa de insumos.
- Troca de SDK, Godot, Python, dependências ou versão do Windows.
- Mudança de contrato, save, persistência ou Core.
- Arquivos binários novos no cliente, até se comprovar o tratamento pela CI.
- Mudança sensível a desempenho: etapa reaproveitada não mede de novo.
- Depois de falha, bloqueio ou dúvida sobre uma dependência não declarada (leitura de um grupo sem citá-lo nos argumentos escapa da prova).

### Melhoria possível, com autorização própria

Mapear insumos por suíte e separar os arquivos só de aparência dos cenários no domínio `client-data`. Reduziria a reexecução no trabalho visual, mas mexe no mapa que garante a segurança do reuso: exige contraprovas e uma CI integral. Aceite sugerido: sonda em um arquivo de aparência reexecuta apenas quem o lê, e cada contraprova de dependência reprova.

## 6. Decisões pedidas ao proprietário

1. Aceitar, ajustar ou rejeitar a ordem da seção 2, em especial `P-0` antes do LOTE063 e `P-1` antes de `P-2`.
2. Confirmar a leitura dos pontos PA-VIS-01 a PA-VIS-06.
3. Decidir se a CI seletiva pode ser ensaiada (condição 6) ou fica sem uso por ora.

Os três itens foram respondidos em `SRC-218` (seção 7).

## 7. Aprovação da sequência e ensaio da CI seletiva (`SRC-218`)

### Ajustes aprovados à sequência

- **P-0 reduzido:** avaliação curta que aproveita primeiro as capturas e medições existentes; sem ferramenta nova, sem novo teste humano e sem prolongar a preparação do LOTE063. Substitui, no que for mais amplo, o escopo de `P-0` das tabelas acima. Se faltar evidência para algum item, ele fica registrado como lacuna em vez de adiar o LOTE063.
- **P-1:** a primeira pessoa permanece no planejamento da câmera (em combate, depende de validação).
- **P-3:** pode ser dividido (por exemplo, personagem e interface) se ficar amplo demais.

### Ensaio controlado (executado em 02/01/2027)

Estado isolado, com **cópia** da execução de referência; `APPDATA` próprio. A execução real foi feita sobre a árvore **sem mudança**; as invalidações foram **planejadas** com o código real de invalidação sobre uma cópia temporária de `game/` e `toolkit/`, sem executar etapas.

| Execução real | Resultado |
| --- | --- |
| Identificador | `20270102T040518Z-7cae34a2` |
| Etapas | `PASSED` 178/178: 14 executadas, 164 reaproveitadas de `20270101T214351Z-b3c25fcf` |
| Duração | 58,7 s informados pela CI; 109 s no comando inteiro |
| Pico do job | 397,1 MiB |
| Preservação | `HEAD`, referências, staging, `status`, arquivos de `game/` e `toolkit/`, as 9 pastas de estado anteriores e o save real iguais por SHA-256 antes e depois |
| Registro do supervisor | 1, do autoteste `contained-tests`, que provoca uma queda de propósito; terminou `COMPLETED` |

### 178 etapas na seletiva, 180 na integral reproduzível

A diferença são exatamente `clean-restore` (3,2 s) e `clean-build` (21,9 s na referência), que restauram e compilam numa cópia limpa para provar a reprodutibilidade. Elas só entram no plano com `--reproducible` (`build_step_plan`, em `ci_resume.py`), opção incompatível com `--selective`. Conferido comparando os registros de `20270101T214351Z-b3c25fcf` (180) e `20270102T040518Z-7cae34a2` (178): nenhuma outra etapa falta ou sobra. Consequência: a seletiva **não verifica reprodutibilidade**. Na seção 5, as duas aparecem como "nunca reaproveitadas" porque descrevem o plano de 180.

| Mudança simulada | Executa | Reaproveita | Soma estimada (de 2443 s) |
| --- | --- | --- | --- |
| Nenhuma | 14 | 164 | 56 s (2%) |
| Um `.gd` do cliente | 52 | 126 | 1568 s (64%) |
| Um `.json` de aparência do cliente | 78 | 100 | 2307 s (94%) |
| Um `.cs` do Core, com DLL diferente | 173 | 5 | 2185 s (89%) |
| Motor da CI (`ci_resume.py`) | 178 | 0 | 2418 s (99%) |

As somas usam os tempos de cada etapa na referência e supõem saídas iguais nas etapas reexecutadas; são estimativas, não medições.

### O que o ensaio permite concluir

- O mecanismo reconhece a referência no mesmo computador e tipo de terminal e reaproveita com a árvore inalterada.
- A economia estimada da seção 5 se confirma no planejamento: pequena para o trabalho visual.
- A condição 6 foi cumprida **em parte**: houve ensaio isolado, mas a sonda de invalidação foi simulada, não executada.
- **Não** autoriza substituir a CI integral nem muda critério de aceite.
