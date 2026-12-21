# Requisitos Aprovados (LOTE-006) — Especializações e Contratos

- **Estado:** `APPROVED` (escopo conceitual; **sem criação de identificador `DEC-033+` arbitrário**, vinculado por referências cruzadas às decisões existentes).
- **Fonte:** `SRC-011` (`LOTE-006`, consolidado em `08/12/2026`).
- **Decisões relacionadas:** [DEC-009](DEC-009.md), [DEC-014](DEC-014.md), [DEC-015](DEC-015.md), [DEC-020](DEC-020.md), [DEC-031](DEC-031.md), [DEC-032](DEC-032.md).
- **Limite de implementação:** Nenhuma funcionalidade implementada neste lote; mantido estritamente fora do `PW Reference` (`DEC-026`).

## 1. Nove Subdivisões Aprovadas

1. **Identificação e evolução das especializações:** progressão ilimitada, múltiplas especializações simultâneas e alteração de objetivos sem perda injustificada de progresso.
2. **Atributos especializados:** atributos derivados e ajuda contextual clara na interface explicando efeitos e interações.
3. **Compartilhamento e combinação de benefícios:** sinergias controladas entre especializações e grupos/equipes.
4. **Habilidades especializadas:** desbloqueio, maestria e evolução integrados ao `Skill Engine` ([DEC-009](DEC-009.md)).
5. **Missões e desenvolvimento personalizado:** trilhas de evolução, pistas de localização com marcadores e áreas de investigação no mapa/minimapa.
6. **Sorte, drops e recompensas:** recompensas individuais, coletivas, contratuais e voluntárias com integridade auditável.
7. **Contratos e remuneração:** contratos formais entre jogadores e bots (e entre bots) com metas, prazos, termos e remuneração.
8. **Segurança, liquidação e reputação:** custódia de garantias (*escrow*), liquidação atômica no `Economy Ledger`, proteção de direitos adquiridos e separação estrita entre economias offline e online (`mode_id`).
9. **Integração com bots autônomos:** bots capazes de assumir especializações, ofertar/cumprir contratos e aprender com resultados ([REA Bot Learning](REQ-LOTE006-REA-BOT-LEARNING.md)).

## Esclarecimento do encerramento do LOTE-049-A (`SRC-077`)

Em 21/12/2026, o proprietário definiu o escopo da expressão "múltiplas especializações simultâneas" do item 1. O texto do item não foi alterado.

| Tipo | Regra |
|---|---|
| Especializações de classe | várias desbloqueáveis, uma ativa por vez (GD2) |
| Profissões | várias simultaneamente |
| Contratos | vários simultaneamente, conforme requisitos |
| Demais especializações | configuráveis conforme a atividade |

O item 1 continua valendo para profissões, contratos e demais especializações. A restrição de uma ativa por vez vale só para as de classe. Estado: `APPROVED / NOT_IMPLEMENTED`. [Registro](LOT-049-A-CLOSURE-DECISIONS.md).

## 2. Lacunas Documentais Preservadas
- Fórmulas definitivas de balanceamento de sorte, taxas contratuais e pesos de reputação permanecem pendentes de simulação no `Simulation Lab` após a aprovação do `PW Reference`.
