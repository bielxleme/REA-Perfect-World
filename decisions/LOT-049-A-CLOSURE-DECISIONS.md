# Decisões do proprietário — Encerramento do LOTE-049-A (e R1) e decisões de gameplay sobre armas, especializações, atributos, conjuntos e durabilidade

**Fonte:** `SRC-076`, autorização do proprietário (21/12/2026), sobre o commit `39deb85`. Complemento: `SRC-077` (21/12/2026), sobre `6efea3a`, com a resolução de C1 e C2, GD4, GD5 e a investigação de governança (seções 3 a 5). Complemento: `SRC-078` (21/12/2026), sobre `8803805`, com o esclarecimento do GD5, GD6 a GD8 e a resolução da prevenção P1–P4 (seções 4, 7 e 8).
**Estado do encerramento:** `HUMAN_ACCEPTANCE_RECORDED / VERIFIED_WITH_CAVEATS`.
**Estado das decisões de gameplay:** `APPROVED / NOT_IMPLEMENTED`. São aprovações conceituais: nomes adicionais, fórmulas, valores e balanceamento ficam sujeitos a avaliação futura, e cada implementação exige lote próprio, autorização e validação.

Este registro complementa [LOTE-049-A](LOT-049-A-DECISIONS.md) sem apagá-lo. Não cria identificadores `DEC-033+` e não substitui decisões anteriores compatíveis.

## 1. Aceite humano

O parecer humano geral sobre o 049-A e o R1 foi satisfatório. Inclui a correção do aviso de interação, que agora fica acima da barra de habilidades, e dos cliques nas opções de diálogo. As evidências visuais foram apresentadas pelo proprietário na conversa e não estão anexadas ao repositório.

É um parecer geral: **nenhum resultado individual é inferido** para `NQ01`–`NQ14`.

| Validação | Cobertura | Resultado |
|---|---|---|
| CI reproduzível completa do 049-A (sobre `2107c7d`, commit `d43b56b`) | Core, persistência, contratos, ponta a ponta, Godot, replay independente, build de dois diretórios | PASS, 114 etapas |
| Testes direcionados do R1 (commit `39deb85`) | suíte Godot `quests` (cliques pelo viewport, posições em cinco tamanhos de janela), suíte `abilities`, banco da interface, validação documental | `quests`: 155 verificações, 0 divergências; `abilities`: 103, 0; banco: 415/415 |

A CI completa do 049-A **não cobre** o R1, e o R1 não repetiu a CI completa. Limitações e ocorrências anteriores ficam como registradas no [registro do lote](../history/LOT-049-A-CONSOLIDATION.md), entre elas:
- a tentativa da CI do 049-A que falhou por 0,2 ms em `godot-field-spatial`;
- a espera do R1 pela memória livre abaixo do piso.

## 2. Decisões de gameplay

| # | Decisão | Conteúdo aprovado | Estado |
|---|---|---|---|
| GD1 | Armas e classes | Sistema híbrido de classes, proficiências e armas. A arma determina as características do ataque básico. Habilidades e equipamentos podem ter requisitos específicos. Preservam-se o combate desarmado e a flexibilidade configurável de classes e de ataques secundários | `APPROVED / NOT_IMPLEMENTED` |
| GD2 | Especializações | Classes base com especializações alternativas, desbloqueáveis por progressão, requisitos ou missões. Uma especialização ativa por vez, com troca por meios jogáveis e preservação do progresso. Compatível com progressão ilimitada. Sem vantagens pagas | `APPROVED / NOT_IMPLEMENTED` |
| GD3 | Atributos | Quatro atributos principais: Força, Vitalidade, Agilidade e Intelecto. Atributos secundários e derivados expansíveis, ligados a ataque, defesa, precisão, esquiva, críticos, penetração, bloqueio, resistências, velocidades, recargas, recursos, regeneração, cura e efeitos. Distribuição manual e automática, redistribuição acessível e validação pelo SimLab | `APPROVED / NOT_IMPLEMENTED` |

Ficam sujeitos a avaliação futura (`PENDING`):
- nomes adicionais, fórmulas, valores e balanceamento das três decisões;
- a lista de classes, armas e especializações e o modo de troca;
- os coeficientes dos atributos secundários.

O que o código já tem (os quatro atributos do combate experimental, o ataque desarmado e as armas do catálogo do LOTE-048-A) continua como está, `EXPERIMENTAL`. Estas decisões não o alteram nem o validam.

## 3. Verificação de compatibilidade

Feita por busca nos registros `DEC-*`, `REQ-*` e `LOT-*` do repositório; **não é leitura integral** de todos eles. Nada foi resolvido unilateralmente: os dois conflitos abaixo ficam para o proprietário.

| Decisão | Registros consultados | Resultado |
|---|---|---|
| GD1 | `DEC-004` (seis classes iniciais, expansão pelo Game Studio), `DEC-001` (espécies e classes independentes), `DEC-005` (proficiências com evolução própria), `DEC-007` (mecânicas configuráveis por arma, habilidade e classe), `DEC-008` (requisitos de utilização dos equipamentos), [LOTE-048-C](LOT-048-C-DECISIONS.md) | compatível. O LOTE-048-C deixou **fora do seu escopo** a vinculação mecânica entre armas e perfis de combate. A GD1 a aprova no escopo conceitual, mas a implementação continua não autorizada até lote próprio; `BACKLOG-047A-RANGED-VISUAL-001` segue aberto nessa parte |
| GD2 | `DEC-009` (árvores de especialização, progressão infinita), `DEC-006`, [Especializações e Contratos](REQ-LOTE006-SPECIALIZATIONS-AND-CONTRACTS.md), `REQ-MONETIZATION` | **conflito C2**, ver abaixo. Com `DEC-009` e com a fronteira sem P2W (`REQ-MON-001`), compatível |
| GD3 | `DEC-005` (quatro atributos fundamentais, secundários pelo Balance Engine, distribuição manual, automática e personalizada, fórmulas configuráveis e versionadas), `DEC-016`, `REQ-MONETIZATION` | compatível no conteúdo, com **divergência de nome C1**, ver abaixo. A distribuição personalizada de `DEC-005` continua valendo: a GD3 não a exclui |

### Conflitos reportados

- **C1 — nome do quarto atributo.** `DEC-005` registra "Inteligência (INT)"; a GD3, "Intelecto". O código experimental já usa `Intellect`. A abreviação INT serve aos dois nomes e o atributo é o mesmo. `DEC-005` **não foi alterado**. Estado: `PENDING` até o proprietário confirmar se "Intelecto" passa a ser o nome canônico.
- **C2 — especializações simultâneas.** O item 1 de [Especializações e Contratos](REQ-LOTE006-SPECIALIZATIONS-AND-CONTRACTS.md) (LOTE-006) prevê "múltiplas especializações simultâneas". A GD2 prevê uma especialização ativa por vez. Uma leitura possível é que o LOTE-006 trata de especializações em geral (profissões, contratos, competências) e a GD2 das especializações de classe, mas o registro não faz essa distinção. O requisito do LOTE-006 **não foi alterado**. Estado: `PENDING` até o proprietário decidir o escopo de cada um.

### Resolução dos conflitos (`SRC-077`, 21/12/2026, sobre `6efea3a`)

O texto acima fica como foi registrado; a resolução é anexada.

- **C1 resolvido:** **Intelecto (INT)** é a nomenclatura oficial do quarto atributo fundamental. A alteração de nome está registrada em [DEC-005](DEC-005.md#atualização-encerramento-do-lote-049-a-src-077--nomenclatura). O conteúdo funcional do `DEC-005` fica preservado, e o texto recuperado do documento mestre não foi reescrito. Estado: `APPROVED`. O código experimental já usa `Intellect` e não muda.
- **C2 resolvido:** o proprietário separou o escopo por tipo de especialização.

  | Tipo | Regra |
  |---|---|
  | Especializações de classe (GD2) | várias desbloqueáveis, **uma ativa por vez** |
  | Profissões | várias **simultaneamente** |
  | Contratos | vários **simultaneamente**, conforme requisitos |
  | Demais especializações | configuráveis conforme a atividade |

  **Compatibilidade entre GD2 e LOTE-006:** as "múltiplas especializações simultâneas" do item 1 de [Especializações e Contratos](REQ-LOTE006-SPECIALIZATIONS-AND-CONTRACTS.md#esclarecimento-do-encerramento-do-lote-049-a-src-077) continuam valendo para profissões, contratos e as demais especializações configuráveis. A restrição de uma ativa por vez vale só para as especializações de classe. O requisito do LOTE-006 não foi alterado: recebeu um esclarecimento anexado. Estado: `APPROVED / NOT_IMPLEMENTED`.

### Ponto de atenção, sem conflito

`REQ-MONETIZATION` trata alteração de classe e redistribuição de atributos como conveniências **condicionais**, que exigem avaliação e alternativa gratuita adequada. A GD2 (troca por meios jogáveis, sem vantagens pagas) e a GD3 (redistribuição acessível) **garantem** o caminho jogável e não autorizam nenhuma conveniência paga.

## 4. Conjuntos de equipamentos e durabilidade (`SRC-077`)

| # | Decisão | Conteúdo aprovado | Estado |
|---|---|---|---|
| GD4 | Conjuntos de equipamentos | Bônus progressivos por quantidade de peças. Conjuntos combináveis entre si e com equipamentos independentes. Compatíveis com raridade, atributos individuais e refinamento. Obtidos por atividades jogáveis. Conjuntos cosméticos separados dos de combate. Sem vantagens pagas | `APPROVED / NOT_IMPLEMENTED` |
| GD5 | Durabilidade e reparação | Durabilidade configurável e desgaste moderado por uso. Sem destruição permanente: durabilidade zero desativa a funcionalidade só temporariamente. Reparação por Ouro, materiais ou NPCs, preservando atributos, raridade e refinamento. Avisos de desgaste. Pode haver itens sem durabilidade; cosméticos não se desgastam; não há desgaste offline. Sem reparação exclusiva paga | `APPROVED / NOT_IMPLEMENTED` |

Valores e fórmulas, como os bônus por peça, a taxa de desgaste e os custos de reparo, ficam sujeitos a avaliação futura (`PENDING`). "Sem desgaste offline" foi registrado como o proprietário escreveu. A interpretação (sem desgaste com o jogo fechado, ou sem desgaste no modo offline) fica para quando houver lote de implementação, e deve ser confirmada com ele antes.

**Esclarecimento do GD5 (`SRC-078`, 21/12/2026, sobre `8803805`):** o texto acima fica como foi registrado; o esclarecimento é anexado. **Não existe desgaste enquanto o jogo estiver fechado.** Durante a jogabilidade offline, a durabilidade funciona normalmente. Isso resolve a interpretação que ficara pendente: a frase "não há desgaste offline" significa sem desgaste com o jogo fechado, não ausência de desgaste no modo offline. Estado: `APPROVED / NOT_IMPLEMENTED`; valores e fórmulas seguem `PENDING`.

| Decisão | Registros consultados | Resultado |
|---|---|---|
| GD4 | `DEC-008` (conjuntos entre as propostas complementares), [LOTE-048-B](LOT-048-B-DECISIONS.md) D2 e D3 (raridade natural, atributos individuais, refinamento seguro), `REQ-MON-004`/`005` (sem venda de equipamento de combate; cosméticos sem poder) | compatível. A GD4 aprova uma proposta que o `DEC-008` deixava complementar. A separação cosmético/combate coincide com `REQ-MON-005` |
| GD5 | `DEC-008` (reparação entre as propostas complementares), `DEC-017` (fórmulas de durabilidade e reparação preservadas; sem perda de equipamentos permanentes em atividades comuns), [LOTE-048-A](../history/LOT-048-A-CONSOLIDATION.md) (durabilidade só preparada como campo futuro da instância), `REQ-MONETIZATION` (reparo privilegiado pago proibido) | compatível. "Sem destruição permanente" coincide com o `DEC-017`, e "sem reparação exclusiva paga" com a proibição de reparo privilegiado pago. As fórmulas experimentais do `DEC-017` continuam preservadas e não são promovidas |

Nenhum conflito encontrado. A busca foi nos registros `DEC-*`, `REQ-*` e `LOT-*`, não uma leitura integral.

## 5. Governança: edições fora do GateGuard (`SRC-077`)

Investigação documental, feita só pela leitura dos registros do repositório e desta conversa. Nenhuma ferramenta foi modificada e nenhum código validado foi revertido.

### Ocorrências

| Lote | O que foi gravado | Como | Registro |
|---|---|---|---|
| LOTE-034-R1 | scripts privados `explain_diff.py` e `probe_membership.py` | `heredoc` do shell | [LOTE-034-R2](../history/LOT-034-R2-CONSOLIDATION.md), R2-03 |
| LOTE-048-B | `game/tests/Rea.Core.Tests/TerrainTests.cs` (uma linha) | `sed -i` | [LOTE-048-B-R1](../history/LOT-048-B-R1-CONSOLIDATION.md), governança |
| LOTE-049-A-R1 | `quest_layer.gd`, `quests_autoplay.gd`, `region.gd`, `main.gd` (revertido depois), `CHANGELOG.md`, `history/LOT-049-A-CONSOLIDATION.md` | scripts Python e `sed -i` no shell | [registro do lote](../history/LOT-049-A-CONSOLIDATION.md), ocorrências do R1 |

Nos lotes entre essas ocorrências (LOTE-034-R2, 048-B-R1, 048-B-R2 e o encerramento do 049-A), os registros dizem que os arquivos foram alterados só pelas ferramentas de edição.

### Causa

1. A verificação de primeiro contato do GateGuard atua só nas ferramentas de edição de arquivo (criar e editar). Um comando de shell que grava arquivo (`sed -i`, `heredoc`, redirecionamento, script com `open(..., "w")`) não passa por ela. A verificação de comandos destrutivos do shell reconhece alguns padrões, como apagar pastas, mas não trata a gravação como primeiro contato.
2. O agente recorreu ao shell por conveniência, para aplicar várias substituições de uma vez ou depois de recusas repetidas do gancho, sem notar que isso pulava a verificação. No R1 do 049-A, a ocorrência só foi declarada no encerramento seguinte, não no relatório do próprio R1.
3. A regra de conduta já registrada depois das ocorrências anteriores ("arquivos do repositório somente pelas ferramentas de edição", LOTE-034-R2 e 048-B-R1) ficou nos registros de lote. Não está nas regras permanentes dos agentes, então não é lida no início de cada sessão.

### Proposta de prevenção (`PROPOSED`, não adotada)

Nada abaixo foi aplicado. A adoção depende do proprietário.

| # | Medida | Natureza | Altera ferramenta? |
|---|---|---|---|
| P1 | Acrescentar em `AGENTS.md` (Execução documental) a regra: arquivos versionados são criados e alterados só pelas ferramentas de edição de arquivo; o shell grava apenas em pastas temporárias fora do repositório, e os geradores do projeto (`tools/`) só gravam suas saídas documentadas | regra permanente lida a cada sessão | não |
| P2 | Antes de cada commit, o relatório do lote lista os arquivos alterados e a ferramenta usada em cada um (edição, gerador do projeto ou shell). Qualquer gravação pelo shell é declarada no próprio relatório, não no lote seguinte | conduta de entrega | não |
| P3 | Quando o gancho recusar várias vezes, apresentar os fatos e repetir com a ferramenta de edição, em vez de trocar de ferramenta | conduta | não |
| P4 | Avaliar no futuro, com autorização própria e GOV-005: ampliar a verificação do shell para gravações dentro do repositório (`sed -i`, redirecionamento, `heredoc`), ou criar uma verificação somente leitura antes do commit, que compare os arquivos alterados com os registrados pelas ferramentas de edição | mudança de ferramenta | sim; **não autorizada** |

## 6. Implementado e aprovado apenas para o futuro

| Implementado e validado automaticamente | Aprovado só como decisão futura |
|---|---|
| NPCs, diálogos, missões, diário e recompensas guardadas (049-A); aviso acima da barra e cliques no diálogo e no diário (R1) | GD1 a GD5; C1 (nomenclatura `APPROVED`) e C2 (escopo das especializações `APPROVED / NOT_IMPLEMENTED`), resolvidos pela `SRC-077`; prevenção P1–P4 `PROPOSED` na `SRC-077`. A `SRC-078` acrescenta GD6 a GD8 (`APPROVED / NOT_IMPLEMENTED`), aprova P1–P3 e mantém P4 `PROPOSED` (seções 7 e 8) |

Nenhum lote novo foi iniciado.

## 7. Armazém, montarias, transportes e exploração (`SRC-078`)

| # | Decisão | Conteúdo aprovado | Estado |
|---|---|---|---|
| GD6 | Armazém | Armazéns pessoais e compartilhados. Transferência de Ouro e itens conforme as regras de vinculação (livre, ao perfil ou ao personagem). Expansão jogável, pesquisa, filtros e organização. Persistência offline e proteção contra perdas e duplicações | `APPROVED / NOT_IMPLEMENTED` |
| GD7 | Montarias e transportes | Montarias terrestres, voadoras e aquáticas progressivas. Características e restrições configuráveis. Desbloqueio por atividades jogáveis. Separação entre funcionalidade e aparência cosmética. Sem vantagens pagas de movimentação | `APPROVED / NOT_IMPLEMENTED` |
| GD8 | Exploração | Descoberta progressiva do mapa, minimapa, marcadores, pontos de interesse e teletransporte entre locais desbloqueados. Custos e restrições configuráveis. Preservar a relevância da exploração e o offline-first | `APPROVED / NOT_IMPLEMENTED` |

Nomes, fórmulas, valores, custos, restrições e balanceamento ficam sujeitos a avaliação futura (`PENDING`). São aprovações conceituais: cada implementação exige lote próprio, autorização e validação. Nenhum código foi alterado.

| Decisão | Registros consultados | Resultado |
|---|---|---|
| GD6 | `DEC-017` (sem perda de equipamentos permanentes em atividades comuns), `REQ-MONETIZATION`, GD5 acima (durabilidade), `LOTE-048-A` (inventário por espaços, instâncias com identidade) | compatível. O armazém não existia no código; o `LOTE-048-A` o deixou fora do escopo. A vinculação "livre, ao perfil ou ao personagem" é o termo do proprietário e não cria identificadores novos |
| GD7 | [DEC-020](DEC-020.md) (montarias, voo e transporte, Mobility Studio), `REQ-MONETIZATION` (montarias e voo como categorias cosméticas, sem alterar velocidade ou movimento) | compatível. "Sem vantagens pagas de movimentação" coincide com a fronteira sem P2W de `REQ-MONETIZATION`; a separação entre funcionalidade e aparência já é a regra do `DEC-020` e de `REQ-MON-005` |
| GD8 | `BACKLOG-FUTURE-DISCUSSIONS` (movimentação pelo minimapa preservada; auto-route pelo mapa mundial segue apenas proposta), [Especializações e Contratos](REQ-LOTE006-SPECIALIZATIONS-AND-CONTRACTS.md) (pistas com marcadores e áreas no mapa e minimapa) | compatível. A GD8 aprova o teletransporte entre locais **desbloqueados**; isso não aprova o auto-route pelo mapa mundial, que continua `PROPOSED` no backlog |

Nenhum conflito encontrado. A busca foi nos registros `DEC-*`, `REQ-*` e `LOT-*` por termos (armazém, montaria, teletransporte, minimapa), não uma leitura integral.

## 8. Governança: resolução da proposta de prevenção (`SRC-078`)

O texto da seção 5 fica como foi registrado, inclusive as ocorrências e a causa; a resolução é anexada.

| # | Medida | Estado |
|---|---|---|
| P1 | Regra permanente em `AGENTS.md` (Execução documental): arquivos versionados são criados e alterados só pelas ferramentas de edição de arquivo; o shell grava apenas em pastas temporárias fora do repositório, e os geradores do projeto (`tools/`) só gravam suas saídas documentadas | `APPROVED` e incorporada ao `AGENTS.md` |
| P2 | Antes de cada commit, o relatório do lote registra os arquivos alterados **agrupados pela ferramenta utilizada** (edição de arquivo, gerador autorizado do projeto ou shell), distinguindo as saídas de geradores autorizados. Qualquer gravação pelo shell é declarada no próprio relatório | `APPROVED` e incorporada ao `AGENTS.md` |
| P3 | Quando o GateGuard recusar uma ação, não contornar a recusa com ferramentas alternativas (shell, script, subagente); apresentar os fatos e repetir com a ferramenta de edição, ou relatar o bloqueio ao proprietário | `APPROVED` e incorporada ao `AGENTS.md` |
| P4 | Avaliar no futuro, com autorização própria e [GOV-005](../governance/GOV-005.md), ampliar a verificação do shell para gravações dentro do repositório ou criar uma verificação somente leitura antes do commit | `PROPOSED`, para avaliação técnica futura; **não autorizada** |

**Preservação.** As ocorrências do LOTE-034-R1, 048-B e 049-A-R1 (seção 5) e as dos demais lotes ficam preservadas como registradas. **A investigação não é declarada exaustiva:** baseou-se na leitura dos registros do repositório e das conversas disponíveis, e outras gravações pelo shell podem existir em lotes não verificados.

**Limites.** O GateGuard não foi modificado e nenhum código funcional foi alterado. Como esta alteração é só documental, não há saída de gerador a distinguir além do que o índice e o manifesto registram.
