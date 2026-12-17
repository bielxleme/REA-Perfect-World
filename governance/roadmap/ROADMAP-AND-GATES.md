# Roadmap do jogo, gates e frentes paralelas (LOTE-035)

**Estado:** roadmap e gates `APPROVED` por [D35-01–D35-07](../../decisions/LOT-035-DECISIONS.md). Proposta do recorte inicial, antecipação e lotes: `PROPOSED`. Nenhum lote abaixo está autorizado; a numeração oficial é atribuída na autorização.
**Base preservada:** sequência do LOTE-009 ([DEC-027](../../decisions/DEC-027.md)): `LAB-007 → conversores → PW Reference → GATE-001 → 0.0.1 → GATE-002 → 0.1.0 → GATE-003`.

## 1. Sequência após o LOTE-035

```
Frente A (dados reais, rota direta controlada)            Frente B (REA experimental, dados sintéticos)
A1 → A2 → A3 → A4 → A5 → A6 ──► GATE-001                   B1 → B2 → {B3, B4, B6} → B5
                                   │                                         │
                                   └────────► 0.0.1-G Integração ◄───────────┘
                                                   │
                                   0.0.1 demonstração jogável ──► GATE-002 ──► 0.1.0 (primeira oficial) ──► GATE-003
```

Conversores: somente os do caminho crítico (D35-06). TK-01: sem processamento real; a Frente A usa a rota direta controlada (D35-07).

## 2. Gates (preservados, com o recorte do LOTE-035)

| Gate | Condição | Quem aprova | Mudança no LOTE-035 |
|---|---|---|---|
| `GATE-001` | `PW Reference` inicial reconstruído, comparado por dimensão de fidelidade, lacunas registradas | proprietário | O `PW Reference` submetido é o recorte da D35-03 |
| Integração (`0.0.1-G`) | `GATE-001` aprovado; componentes B com testes verdes; adaptação PW→REA rastreada | proprietário | Ponto onde dados sintéticos são substituídos; nenhum componente B o atravessa antes |
| `GATE-002` | `0.0.1` demonstração jogável aceita (seis comportamentos, critérios do LOTE-009) | proprietário | `0.0.1` passa a ser demonstração jogável (D35-01) |
| `GATE-003` | `0.1.0` primeira versão jogável oficial aceita | proprietário | inalterado |

Regra de elegibilidade preservada (LOTE-009): autorizado AND dependências AND (etapa < REA 0.0.1 OR `GATE-001`) AND (etapa < REA 0.1.0 OR `GATE-002`). Componentes B são elegíveis antes do `GATE-001` só enquanto usam dados sintéticos (D35-02).

## 3. Recorte inicial do PW Reference (`PROPOSED`, D35-03)

| Elemento | Proposta | Evidência | Lacuna |
|---|---|---|---|
| Região | Cidade das Espadas / Estalagem Pengcheng, limitada aos setores contíguos já catalogados | [LAB-006](../labs/LAB-006/LAB-006-CONSOLIDATION-CATALOG.md) (candidata tecnicamente viável); [LAB-007](../labs/LAB-007/LAB-007-CONSOLIDATION-CATALOG.md) L07-04 `STATIC_CATALOGED`; zona segura `precinct.sev` (E11) | colisão, placements e fidelidade visual `PARTIAL`; terreno com marcadores (D35-06) |
| Classe | Guerreiro (espécie humana) | DEC-027 (`0.1.0`); [LAB-005D](../labs/LAB-005D/LAB-005D-relatorio.md) `cls = 0` (crítico base 1%, fórmulas F1–F4); estrutura de classes e experiência confirmada no E01 | atributos por nível fora das fórmulas do cliente dependem do servidor |
| Criatura | Uma criatura comum de nível inicial com spawn na região, escolhida por cruzamento E06 (`npcgen`) × E04 (criaturas) | E04/E06 extraídos estruturalmente; `MONSTER_ESSENCE` validada no LAB-005D | identidade `PENDING`. *Vespão Pequeno* (L~10, comum) é a única comum já nomeada; serve só de reserva, com spawn na região `UNVERIFIED` |
| Habilidade | Uma habilidade de ataque (`GetType = 1`) que o Guerreiro aprende no início | LAB-005D: `ElementSkill.dll` define parâmetros, o dano real é do servidor (`gs`) | **maior lacuna**: habilidades não extraídas (E07-P6 depende delas); identidade e parâmetros `PENDING` |
| Equipamento | Uma arma corpo a corpo de nível inicial usável pelo Guerreiro | E01/TK-04-R1: `1.489` armas convertidas de forma privada | registro `PENDING`; requisitos e addons com limitações semânticas preservadas |

## 4. Etapas da `0.0.1` que podem ser antecipadas (Frente B)

| Etapa | Antecipação | Condição |
|---|---|---|
| `0.0.1-A` Fundação | **Sim** | dados sintéticos; GOV-005 para bibliotecas; auditoria `NU1903` antes de dependências .NET |
| `0.0.1-B` Entidades e regras | **Sim**, com valores sintéticos e fórmulas plugáveis `EXPERIMENTAL` | nenhuma constante do PW; Core sem renderização |
| `0.0.1-C` Persistência | **Sim** | SQLite WAL/migrações conforme PROTO-02; saves sintéticos |
| `0.0.1-D` Simulation Lab | **Sim**, headless com sementes | mesmo Core da B2 |
| `0.0.1-E` Cliente gráfico | **Parcial**: cliente com marcadores | sem asset, GFX ou áudio do PW (D35-06) |
| `0.0.1-F` REA Studio | **Parcial**: editor mínimo de dados sintéticos | GOV-005 antes, por ser editor |
| `0.0.1-G` Integração e aceite | **Não** | exige `GATE-001` |

## 5. Lotes propostos

Cada lote termina em commit e tag locais, com validadores aprovados e registro em `history/`. Sem push automático.

### Frente A — PW Reference inicial

| Lote | Escopo | Depende de | Aceitação |
|---|---|---|---|
| A1 | Selecionar os registros concretos (setor, Guerreiro, arma, criatura) a partir das IRs privadas **já existentes**, somente leitura; confirmar as divergências `PENDING` da D35-04/06 | LOTE-035 | cada elemento com `original_id`, fonte, hash e estado de evidência; nenhuma nova extração; hashes das fontes inalterados |
| A2 | Investigação estática de **uma** habilidade (`ElementSkill.dll`/`gs`) | A1; autorização de extração | parâmetros com estado `OBSERVED/HYPOTHESIS`; fonte inalterada |
| A3 | Converter os cinco elementos para JSON-IR pela rota direta controlada (conversores TK-03 existentes) | A1, A2 | AC essenciais aplicáveis (03, 04, 05, 11, 12) verificados nesses registros |
| A4 | Especificação comportamental do recorte (mover, alvo, dano, habilidade, equipar, XP) com estado por dimensão de fidelidade | A3 | cada requisito com evidência e estado (`EXACT`…`NOT_TESTED`); lacunas registradas |
| A5 | Reconstrução executável do PW Reference inicial (regras headless + oráculo), separada do REA | A4, B2 (infraestrutura de testes reutilizável) | comparações registradas; nenhuma melhoria REA incorporada |
| A6 | Dossiê do `GATE-001` | A5 | proprietário decide |

### Frente B — REA experimental (dados sintéticos)

| Lote | Etapa | Depende de | Aceitação |
|---|---|---|---|
| B1 | `0.0.1-A`: estrutura do repositório do jogo, contratos versionados, Core C#/.NET mínimo, testes e CI locais; pesquisa GOV-005 registrada antes | LOTE-035 | build reproduzível; testes verdes; zero dados PW; zero dependência de IA generativa |
| B2 | `0.0.1-B`: personagem, criatura, habilidade, item, XP sintéticos | B1 | testes determinísticos; `Int64` verificado/`BigInteger`; fórmulas versionadas `EXPERIMENTAL` |
| B3 | `0.0.1-C`: salvar/carregar | B2 | migração e rollback testados; nenhuma perda silenciosa |
| B4 | `0.0.1-D`: Simulation Lab headless | B2 | sementes reproduzíveis; relatório consolidado |
| B6 | `0.0.1-F` parcial: editor mínimo de dados sintéticos | B2; GOV-005 | exporta JSON validado pelo contrato |
| B5 | `0.0.1-E` parcial: cliente Godot com marcadores executando os seis comportamentos | B2, B3 | demonstração local jogável com dados sintéticos, Core independente do cliente |

## 6. Pontos seguros de alternância entre IAs

Prioridade preservada do LOTE-009: Claude → ChatGPT/Codex → Gemini/Antigravity → alternativas locais.

1. **Fim de lote:** commit e tag locais, árvore limpa, validadores aprovados, registro com fontes, arquivos, testes e lacunas (AGENTS.md).
2. **Dentro de um lote B:** somente em subcheckpoint com testes verdes e contrato inalterado desde o último checkpoint.
3. **Frente A:** não alternar durante operação sobre fonte privada; só depois de conferir o hash da fonte e registrar a evidência sanitizada.
4. **Entre frentes:** A e B podem ter executores diferentes. Arquivos compartilhados (`MANIFEST.json`, `CHANGELOG.md`, índices, validador) são consolidados em série, um lote por vez.
5. **Entrega:** o executor seguinte relê o registro do último lote e não reconstrói identificadores sem definição no repositório.
