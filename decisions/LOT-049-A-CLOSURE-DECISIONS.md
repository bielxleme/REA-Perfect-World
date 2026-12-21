# Decisões do proprietário — Encerramento do LOTE-049-A (e R1) e decisões de gameplay sobre armas, especializações e atributos

**Fonte:** `SRC-076`, autorização do proprietário (21/12/2026), sobre o commit `39deb85`.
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

### Ponto de atenção, sem conflito

`REQ-MONETIZATION` trata alteração de classe e redistribuição de atributos como conveniências **condicionais**, que exigem avaliação e alternativa gratuita adequada. A GD2 (troca por meios jogáveis, sem vantagens pagas) e a GD3 (redistribuição acessível) **garantem** o caminho jogável e não autorizam nenhuma conveniência paga.

## 4. Implementado e aprovado apenas para o futuro

| Implementado e validado automaticamente | Aprovado só como decisão futura |
|---|---|
| NPCs, diálogos, missões, diário e recompensas guardadas (049-A); aviso acima da barra e cliques no diálogo e no diário (R1) | GD1 a GD3 acima; C1 e C2 pendentes de decisão do proprietário |

Nenhum lote novo foi iniciado.
