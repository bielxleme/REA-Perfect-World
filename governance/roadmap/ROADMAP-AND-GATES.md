# Roadmap do jogo, gates e frentes paralelas (LOTE-035)

**Estado:** roadmap e gates `APPROVED` por [D35-01–D35-07](../../decisions/LOT-035-DECISIONS.md). Proposta do recorte inicial, antecipação e lotes: `PROPOSED`. Nenhum lote abaixo está autorizado; a numeração oficial é atribuída na autorização.
**Base preservada:** sequência do LOTE-009 ([DEC-027](../../decisions/DEC-027.md)): `LAB-007 → conversores → PW Reference → GATE-001 → 0.0.1 → GATE-002 → 0.1.0 → GATE-003`.

> **Atualização LOTE-042 (`SRC-052`, documental):** a direção offline-first e a separação entre jogo local e futuros serviços comerciais foram formalizadas em [REQ-MONETIZATION](../../decisions/REQ-MONETIZATION.md). Não alteram esta sequência, os gates, a Frente A/B, B6 ou os critérios de aceite; monetização, sincronização e multiplayer continuam dependentes de autorização específica.

> **Atualização LOTE-043 (`SRC-053`, documental):** a Frente A trata de investigação, referências e validação autorizada; a Frente B constrói progressivamente um RPG próprio sobre B1–B5. A reconstrução do jogo de referência não é pré-requisito para mecânicas originais. `GATE-001` permanece obrigatório para integrações de referência e PW Reference, mas não bloqueia a construção original. B6 segue conforme necessidade prática e autorização.

**Ordem recomendada da Frente B:** movimento/câmera → terreno/colisão/cenário original → personagens/criaturas/combate → habilidades/equipamentos/progressão → NPCs/missões/drops → primeira região jogável completa.

> **Atualização LOTE-044-R1 (`SRC-055`, documental):** MH01–MH09 e a fluidez visual foram aceitas; CI reproduzível e suíte `movement` foram aprovadas, com a ressalva de alternância rápida WASD ainda um pouco lenta. A responsividade estrutural não é declarada resolvida. O `LOTE-045` permanece `PLANNED / NOT_AUTHORIZED_TO_IMPLEMENT`: A movimento espacial livre; B terreno, gravidade e colisões; C primeiro cenário experimental original. Não altera gates, Frente A, B6 ou autorização de implementação.

> **Atualização LOTE-045-A (`SRC-056`):** a movimentação espacial livre foi autorizada e implementada com dados sintéticos; aceite humano geral registrado, sem resultados individuais adicionais de MA01–MA09. Regras e limites `EXPERIMENTAL` permanecem. `LOTE-045-B` (terreno, gravidade e colisões) e `LOTE-045-C` (primeiro cenário original) seguem `PLANNED / NOT_AUTHORIZED_TO_IMPLEMENT`. Gates, Frente A e B6 inalterados. [Registro](../../history/LOT-045-A-CONSOLIDATION.md).

> **Atualização LOTE-045-B-R2 (`SRC-059`):** refinamento visual da câmera concluído só no cliente; transparência aprovada. A aproximação ainda excessiva em certas geometrias foi aceita como limitação visual, sem novo refinamento autorizado agora; `BACKLOG-045B-CAM-001` é baixa prioridade. `LOTE-045-C` segue `PLANNED / NOT_AUTHORIZED_TO_IMPLEMENT`.

> **Atualização LOTE-045-B-R1 (`SRC-058`):** aceite humano do 045-B registrado com ressalva de câmera; refinamento só de cliente concluído. A limitação residual foi aceita após R2; `LOTE-045-C` continua `PLANNED / NOT_AUTHORIZED_TO_IMPLEMENT`.

> **Atualização LOTE-045-B (`SRC-057`):** terreno, gravidade, salto, colisões e movimentação foram aceitos com ressalva visual de câmera, em dados sintéticos e parâmetros `EXPERIMENTAL`. `LOTE-045-C` (primeiro cenário original) segue `PLANNED / NOT_AUTHORIZED_TO_IMPLEMENT`; pontes, cavernas e sobreposições verticais ficam adiadas. Gates, Frente A e B6 inalterados. [Registro](../../history/LOT-045-B-CONSOLIDATION.md).

> **Atualização LOTE-050-A (`SRC-079`):** consolidação da primeira região jogável, em dois sublotes: 050-A (regeneração e derrota) e 050-B, que une o 050-B e o 050-C propostos (integração, rastreador de missões, kit mínimo, salvamento automático que preserva os saves manuais e a validação integrada `journey`). Só o 050-A foi implementado (contratos `0.13.0`, save `0.12.0`; parte das diretrizes G1 e G2, `EXPERIMENTAL`), com aceite humano pendente. O 050-B está aprovado no escopo e não foi iniciado. Checkpoints e desbloqueio de pontos seguros, tutorial sem penalidades e regras de desafios e PvP seguem sem autorização de implementação; gates, Frente A e B6 inalterados. [Decisões](../../decisions/LOT-050-A-DECISIONS.md).

> **Atualização GD55–GD100 (`SRC-098`, documental):** 46 decisões são `APPROVED / NOT_IMPLEMENTED`. GD95 mantém somente a versão clássica remasterizada no escopo atual; a modalidade acelerada é possibilidade futura `PENDING`, sem sistemas antecipados. GD97 contém somente P0–P4 e não reordena esta sequência, os gates, a Frente A/B ou a próxima etapa. GD98–GD100 não reclassificam lotes, checkpoints ou versões; seus vocabulários propostos dependem de conciliação futura. [Registro](../../decisions/LOT-050-B-GD55-GD100-DECISIONS.md).

> **Atualização LOTE052 (`SRC-102`/`SRC-103`):** aprendizado sintético por NPC instrutor foi auditado e aceito com ressalvas; não altera a sequência, gates, Frente A/B nem autoriza próximo lote. É recorte de GD43: talentos, maestrias, ramificações e especializações continuam `PENDING`; parâmetros permanecem `EXPERIMENTAL`. [Registro](../../history/LOT-052-CONSOLIDATION.md).

> **Atualização LOTE053 (`SRC-105`/`SRC-106`):** comércio básico com NPCs mercadores foi auditado, teve aceite humano geral com ressalvas visuais e CI reproduzível `143/143`; é recorte de G6 e GD25, com preços `EXPERIMENTAL`. As cinco interpretações e a fundação transversal de UI/UX Godot seguem `PROPOSED`. Não altera a sequência, gates, Frente A/B nem autoriza próximo lote. [Auditoria](../../history/LOT-053-CONSOLIDATION.md).

> **Consolidação LOTE053 (`SRC-107`):** economia, demonstração e UI/UX foram registradas conceitualmente. Metas ilustrativas e candidaturas continuam `PROPOSED`/`PENDING`; GD95 e GD97 preservam escopo e ordem. Não inicia lote, não altera gates, Frente A/B ou próxima etapa. [Registro](../../decisions/LOT-053-CONSOLIDATED-DECISIONS.md).

> **Atualização EVO-01–EVO-21 (`SRC-104`, documental):** planejamento de fases até versão oficial é `APPROVED / NOT_IMPLEMENTED`. Não altera esta sequência, os gates, a Frente A/B ou a próxima etapa. As referências a demonstração, pré-alfa, alfa, beta e RC são critérios conceituais futuros, não cronograma, autorização de implementação ou promoção automática. [Registro](../../decisions/EVOLUTION-TO-OFFICIAL-DECISIONS.md).

> **Atualização encerramento do LOTE-049-A e R1 (`SRC-076`):** aceite humano geral registrado com ressalvas (`HUMAN_ACCEPTANCE_RECORDED / VERIFIED_WITH_CAVEATS`), sem resultados individuais inferidos. Três decisões de gameplay `APPROVED / NOT_IMPLEMENTED`: armas e classes, especializações e atributos. Dois conflitos (nome do quarto atributo e especializações simultâneas) aguardam o proprietário; resolvidos pela `SRC-077`, que acrescenta conjuntos de equipamentos (GD4) e durabilidade e reparação (GD5), também `APPROVED / NOT_IMPLEMENTED`; a `SRC-078` acrescenta armazém, montarias e transportes, e exploração (GD6–GD8, mesmo estado). Nada implementado; gates, Frente A e B6 inalterados; nenhum lote novo. [Decisões](../../decisions/LOT-049-A-CLOSURE-DECISIONS.md).

> **Atualização LOTE-049-A (`SRC-075`):** NPCs por configuração, diálogos por dados e missões com estados, objetivos de interação, combate e coleta, e recompensas pelos sistemas existentes, decididos no Game Core (contratos `0.12.0`, save `0.11.0`); parte da diretriz G4 implementada, `EXPERIMENTAL`, aceite humano pendente. O LOTE-049 não tinha divisão registrada: o proprietário escolheu um sublote único (049-A). Seguem sem autorização de implementação: cadeias, repetíveis, missões de classe e dinâmicas, funções de NPC além de diálogo e missões, comércio, fabricação, profissões, recompensas diárias e novas classes; gates, Frente A e B6 inalterados. [Decisões](../../decisions/LOT-049-A-DECISIONS.md).

> **Atualização LOTE-048-C (`SRC-073`):** equipamentos visíveis no humanoide, feixe do tiro saindo da mão ou da ponta do cajado e painel do alvo, só no cliente e `EXPERIMENTAL`; aceite humano pendente. Sem autorização de implementação: vínculo mecânico entre armas e perfis de combate, refinamento, raridade avançada, durabilidade, novas classes e monetização. O painel não mostra nível porque não há nível autoral das criaturas.

> **Atualização encerramento do LOTE-048-B (`SRC-071`):** aceite humano geral registrado com ressalvas para o 048-B, R1 e R2, sem resultados individuais. Diretrizes de gameplay aprovadas só para implementação futura, sem autorização de implementação: regeneração natural, derrota do jogador, aprendizado de habilidades, NPCs e missões, progressão do mundo, economia, coleta e fabricação. Planejado para o LOTE-048-C, não iniciado: visual de armas e equipamentos, refinamento visual dos ataques e painel do inimigo selecionado; gates, Frente A e B6 inalterados. [Registro](../../decisions/LOT-048-B-CLOSURE-DECISIONS.md).

> **Atualização LOTE-048-B-R2 (`SRC-070`):** chão persistente com teto experimental de 10.000 drops e pausa de ressurgimento como proteção; aceite humano geral registrado com ressalvas. Pontos de avaliação futura, sem autorização de implementação: a própria pausa e o particionamento do chão por região; gates, Frente A e B6 inalterados. [Registro](../../history/LOT-048-B-R2-CONSOLIDATION.md).

> **Atualização LOTE-048-B-R1 (`SRC-069`):** coleta individual com aproximação, drops sem prazo no offline e animação de recolhimento; aceite humano geral registrado com ressalvas. Registrados sem autorização de implementação: painel de informações do alvo (048-C), filtros avançados de coleta, efeitos sonoros e efeitos visuais de raridade; gates, Frente A e B6 inalterados. [Registro](../../history/LOT-048-B-R1-CONSOLIDATION.md).

> **Atualização LOTE-048-B (`SRC-068`):** recompensas por criatura configuráveis no Game Core, drops no chão com prazo, Ouro e coleta manual, próxima e automática opcional, com save `0.8.0`; parâmetros `EXPERIMENTAL`; aceite humano geral registrado com ressalvas. Raridade avançada, atributos aleatórios, refinamento (decisões registradas, sem implementação), fabricação, comércio, monetização, multiplayer e visual de equipamentos (048-C) seguem fora de escopo; gates, Frente A e B6 inalterados. [Registro](../../history/LOT-048-B-CONSOLIDATION.md).

> **Atualização LOTE-048-A (`SRC-067`):** itens por configuração no Game Core, com instâncias identificadas, inventário por espaços, equipamentos e consumíveis, e oito itens de demonstração no Vale; aceite humano geral registrado com ressalvas, sem resultados individuais IT01–IT14. A ausência de armas equipadas nas mãos é comportamento esperado neste escopo: a representação visual pertence ao LOTE-048-C, ainda não iniciado. Parâmetros `EXPERIMENTAL` permanecem. Drops, coleta e Ouro (048-B), modelos visuais (048-C), comércio, armazém, refinamento, durabilidade, fabricação, multiplayer e monetização seguem fora de escopo; gates, Frente A e B6 inalterados. [Registro](../../history/LOT-048-A-CONSOLIDATION.md).

> **Atualização LOTE-047-B (`SRC-066`):** sistema de habilidades por configuração no Game Core (dano, área, cura, buff, debuff e dano periódico), com sete habilidades de demonstração no Vale; aceite humano geral registrado com ressalvas: habilidades excelentes e movimentação, cancelamento e responsividade aprovados, sem resultados individuais HB01–HB14. Parâmetros `EXPERIMENTAL` permanecem. A causa de `godot-robustness` foi identificada como corrida no teste; a correção alterou somente o teste, não o jogo, e passou 25 execuções consecutivas. Classes, árvores e pontos de habilidade, drops, equipamentos novos, missões, multiplayer, monetização e Studio seguem fora de escopo; gates, Frente A e B6 inalterados. [Registro](../../history/LOT-047-B-CONSOLIDATION.md).

> **Atualização LOTE-047-A (`SRC-065`):** arquitetura de combate determinística no Game Core aceita com ressalvas: corpo a corpo, ataque contínuo, cancelamento por movimento e reposicionamento por linha de visão aprovados. O ataque à distância permanece visualmente provisório (feixe no peito e mãos simples), destinado a futuro trabalho de armas/animações. O sistema de habilidades (047-B), drops, equipamentos, classes, missões, multiplayer, monetização e Studio seguem fora de escopo; `godot-robustness` continua `UNVERIFIED / CAUSE_UNKNOWN`; gates, Frente A e B6 inalterados. [Registro](../../history/LOT-047-A-CONSOLIDATION.md).

> **Atualização LOTE-046-C (`SRC-064`):** comportamento autônomo, determinístico e configurável das criaturas no Game Core aceito com ressalvas. A derrota concede somente XP, sem drops visíveis, conforme o escopo sem sistema de drops implementado. Parâmetros `EXPERIMENTAL`, limitações e pendências anteriores permanecem; habilidades novas, drops, missões, multiplayer, monetização e Studio seguem fora de escopo; gates, Frente A e B6 inalterados. [Registro](../../history/LOT-046-C-CONSOLIDATION.md).

> **Atualização LOTE-046-B (`SRC-062`):** arquitetura visual reutilizável de criaturas integrada ao Vale, só de apresentação, aceita com ressalvas após R1. Permanecem pendentes sincronização entre animação/dano, queda do golem em terreno irregular e falha intermitente de comunicação Core em `godot-robustness` (`UNVERIFIED / CAUSE_UNKNOWN`, não resolvida). Percepção, perseguição, patrulha, retorno e respawn continuam fora do escopo; LOTE-046-C não foi iniciado. Registro: [LOT-046-B](../../history/LOT-046-B-CONSOLIDATION.md).

> **Atualização LOTE-046-A (`SRC-061`):** personagem humanoide original e animado aceito para a fase experimental com ressalvas: caminhada satisfatória, colisões em movimento e salto aprovados; ataques/habilidades continuam com deslocamento visual provisório. Quaternius permanece candidato recomendado sem download/autorização de adoção. Equipamentos, cosméticos, personalização, classes, criaturas, monetização e multiplayer seguem fora de escopo. [Registro](../../history/LOT-046-A-CONSOLIDATION.md).

> **Atualização LOTE-045-C (`SRC-060`):** primeira região explorável original aceita com ressalvas; o parecer humano geral não fornece resultados individualizados para RA01–RA10. Limitações de água, cavernas, pontes, sobreposição vertical, parâmetros `EXPERIMENTAL`, acabamento artístico e GPU em CI permanecem. Não foram autorizados refinamentos visuais adicionais, sistemas novos ou outro lote por esta atualização.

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

### 3.1 Situação após o A1 (LOTE-036)

Região e classe: `APPROVED` (proprietário). Criatura e arma: selecionadas como `HYPOTHESIS`, não confirmadas. Habilidade: sem candidato. Detalhes e evidências no [registro do LOTE-036](../../history/LOT-036-CONSOLIDATION.md).

| Elemento | Resultado do A1 | Estado | Falta para confirmar |
|---|---|---|---|
| Região | Cidade das Espadas / Estalagem Pengcheng | `APPROVED` | delimitação do setor (ver T1–T3) |
| Classe | Guerreiro: registro `list 71`, `record_id 2`, `class_id 0` | `APPROVED`; campos `PARTIAL` | semântica dos atributos (C1–C3) |
| Criatura | Provisória `original_id 16`; lista curta `16`, `1000`, `1001` (nível 1, HP 29) | `HYPOTHESIS` | spawn na região: E06 convertido não está disponível no host; nenhuma equivalência de ID presumida |
| Arma | Provisória `original_id 19` | `HYPOTHESIS` | nível exigido, tipo e restrição de classe não decodificados no TK-04-R1 |
| Habilidade | nenhuma | `PENDING` | A2 (extração autorizada) |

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
| A1-R | Complemento do A1 (LOTE-036 concluído com lacunas): localizar a IR E06 já convertida e confirmar o spawn da criatura (T4); propor a decodificação mínima dos campos da arma (F3), sem executá-la | A1; localização autorizada da IR E06 | criatura confirmada ou substituída com evidência; plano F3 registrado |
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

### Dependências técnicas explícitas (LOTE-036)

Cada item indica o que bloqueia, a evidência existente e o lote que o resolve. Nenhum item autoriza extração.

| ID | Dependência | Evidência atual | Estado | Resolve | Bloqueia |
|---|---|---|---|---|---|
| T1 | Delimitação do setor da região no mapa `world` (blocos `.t2bk/.t2mk/.t2lm`) | LAB-006/LAB-007 L07-04 `STATIC_CATALOGED` | `PARTIAL` | A1-R (documental) ou A4 | A4 (movimento), A5 |
| T2 | Altura e colisão do terreno (`.trn2`, `.cld`) | catalogadas; colisão `BLOCKED` em TK-07 | `PARTIAL / BLOCKED` | TK-07 mínimo, se o A4 exigir | fidelidade espacial e de movimento; a `0.0.1` usa marcadores |
| T3 | Zona segura e regiões (`precinct.sev`/`region.sev`) | E11 extraído estruturalmente; relações `NOT_DECODED` | `PARTIAL` | E11-P6 (autorização própria) | regra de zona segura no A4 |
| T4 | Spawn das criaturas na região | E06 extraído estruturalmente (não disponível no host); `npcgen` do L07-02 `BLOCKED` | `PENDING` | A1-R com a IR E06 convertida | confirmação da criatura |
| C1 | Atributos-base e crescimento por nível do Guerreiro | `list 71` `PARTIAL` (campos brutos sem semântica comprovada) | `PARTIAL` | A4 | HP/EP, ataque e defesa do personagem |
| C2 | Tabela de XP por nível | `list 77` `VALIDATED` (níveis 1–150) | `VALIDATED` | — | — |
| C3 | Derivação de atributos (pontos → status) | LAB-005D F4 (prévia no cliente); cálculo autoritativo no servidor | `PARTIAL` | A4 | comparação no A5 |
| H1 | Identidade e parâmetros de uma habilidade de ataque | LAB-005D: parâmetros em `ElementSkill.dll`, dano em `gs` | `PENDING` | A2 | A3–A6 |
| H2 | Vínculo criatura ↔ política de IA (`strategy_id` ↔ E07) | E07 extraído; vínculo não inferido | `NOT_DECODED` | E07-P6 (autorização própria) | comportamento da criatura no A4 |
| F1 | Fórmulas do cliente: crítico, velocidade de ataque, redução por defesa, prévia de pontos | [LAB-005D](../labs/LAB-005D/LAB-005D-relatorio.md) e [catálogo PW126](../labs/LAB-005D/PW126-CATALOGO-FORMULAS.md) | `VALIDATED` no escopo estático | — | — |
| F2 | Dano e mitigação autoritativos (servidor) | `SRV-03` `GetDamageReduce`; forma `D/(D+K(L))` observada | `PARTIAL` | A4 (especificação) e A5 (oráculo) | `GATE-001` |
| F3 | Nível exigido, tipo e restrição de classe da arma | não decodificados no TK-04-R1 | `PENDING` | decodificação autorizada da `list 3` | confirmação da arma |

Ordem mínima: T4 e F3 (confirmar criatura e arma) → H1 (A2) → A3 → C1, C3, F2, T1–T3 no A4 → A5. A Frente B não depende de nenhum item.

## 6. Pontos seguros de alternância entre IAs

Prioridade preservada do LOTE-009: Claude → ChatGPT/Codex → Gemini/Antigravity → alternativas locais.

1. **Fim de lote:** commit e tag locais, árvore limpa, validadores aprovados, registro com fontes, arquivos, testes e lacunas (AGENTS.md).
2. **Dentro de um lote B:** somente em subcheckpoint com testes verdes e contrato inalterado desde o último checkpoint.
3. **Frente A:** não alternar durante operação sobre fonte privada; só depois de conferir o hash da fonte e registrar a evidência sanitizada.
4. **Entre frentes:** A e B podem ter executores diferentes. Arquivos compartilhados (`MANIFEST.json`, `CHANGELOG.md`, índices, validador) são consolidados em série, um lote por vez.
5. **Entrega:** o executor seguinte relê o registro do último lote e não reconstrói identificadores sem definição no repositório.

## 7. Condições para iniciar o B1 (LOTE-037) — `PROPOSED`, não implementado

**Atualização (LOTE-037, 17/12/2026, `SRC-042`):** o B1 foi autorizado e executado somente com dados sintéticos; as condições abaixo ficam como histórico. B2 e demais lotes seguem `PROPOSED`. [Registro](../../history/LOT-037-CONSOLIDATION.md).

**Atualização (LOTE-038, 17/12/2026, `SRC-043`):** o B2 foi autorizado e executado somente com dados sintéticos (contratos `0.2.0`, fórmulas `EXPERIMENTAL`). B3, B4, B5 e B6 seguem `PROPOSED`. [Registro](../../history/LOT-038-CONSOLIDATION.md).

**Atualização (LOTE-039, 17/12/2026, `SRC-044`):** o B3 foi autorizado e executado somente com dados sintéticos (SQLite WAL, `rea.save 0.1.0`). B4, B5 e B6 seguem `PROPOSED`. [Registro](../../history/LOT-039-CONSOLIDATION.md).

**Atualização (LOTE-040, 17/12/2026, `SRC-045`):** o B4 foi autorizado e executado somente com dados sintéticos (Simulation Lab headless `0.0.1-D`, `rea.simlab` `0.1.0`). B5 e B6 seguem `PROPOSED`. [Registro](../../history/LOT-040-CONSOLIDATION.md).

1. Autorização explícita do proprietário para o B1, com escopo limitado a `0.0.1-A` e dados sintéticos.
2. Instalação do .NET SDK autorizada. No host existe apenas o runtime `10.0.16`; nenhum SDK foi encontrado. Godot `4.7.2` está presente, mas não é necessário no B1.
3. Local do código decidido pelo proprietário: diretório do jogo neste repositório ou repositório separado.
4. Pesquisa GOV-005 registrada antes de escolher bibliotecas (testes, serialização, validação de schema). Avaliação isolada, sem código GPL (D35-05).
5. Auditoria do alerta `NU1903` concluída antes de adotar qualquer dependência .NET.
6. Critérios de aceite do B1 conforme a seção 5, com os TK-AC essenciais aplicáveis: AC01 (contratos versionados e validação independente), AC02/15 (SKIP só justificado), AC03, AC12 e AC14.
7. Nenhuma dependência do A1/A2: o B1 não lê dados do PW. Pode correr em paralelo ao A1-R.

**Atualização (LOTE051, 25/12/2026, `SRC-101`, infraestrutura de CI, fora das frentes A/B):** a invalidação seletiva da `CI-RES-01-B` está validada localmente (reproduzível `124/124`; sem alterações `ran=14`/`reused=108`, economia de tempo real `95,4%`–`95,5%`; sonda `ran=18`). Permanecem `PLANNED / NOT_STARTED`: limpeza avançada de órfãos e perfil `ultra-economic`; `PENDING`: avaliação técnica da possível reutilização de PID em `contained.py`. Não altera gates nem a sequência de lotes. [Registro](../../decisions/CI-RES-01-B.md#8-encerramento-documental-da-invalidação-seletiva-src-101-25122026).

**Atualização (LOTE-041, 17/12/2026, `SRC-046`):** o B5 foi autorizado e executado somente com dados sintéticos (cliente Godot `0.0.1-E`); aceite jogável `PENDING`. O B6 segue `PROPOSED`. [Registro](../../history/LOT-041-CONSOLIDATION.md).

**Encerramento (LOTE055-A, `SRC-111`/`SRC-112`, sobre `9754b6e`):** recorte de Core, contratos e persistência da navegação concluído localmente com CI reproduzível `155/155`; aceite humano visual permanece `PENDING` e `LOTE055-B` não iniciou. Limites/grade/predição, supervisor e evolução multinível da CI permanecem `PENDING / NOT_AUTHORIZED_TO_IMPLEMENT`. Não altera gates ou sequência. [Registro](../../decisions/LOT-055-DECISIONS.md).

**Atualização (LOTE055-B, `SRC-114`, sobre `be95d5b`):** o `LOTE055-A` foi publicado (`v0.1.82-lot055a`) e o `LOTE055-B` (clique para andar no cliente Godot) está implementado localmente com testes dirigidos; CI integral e aceite humano `PENDING`. Minimapa, mapa, planejador, bot e limite de rota por tick seguem `PENDING`. Não altera gates ou sequência. [Registro](../../decisions/LOT-055-DECISIONS.md).

**Atualização (LOTE055-B-R1, `SRC-115`):** a viagem depois da derrota está corrigida localmente, com testes dirigidos; CI integral e aceite humano `PENDING`. Orçamento de buscas, processamento assíncrono e reformulação da navegação seguem `PENDING / NOT_AUTHORIZED_TO_IMPLEMENT`. Não altera gates ou sequência. [Registro](../../decisions/LOT-055-DECISIONS.md).

**Atualização (LOTE055-B-R2, `SRC-116`):** ataque e coleta passaram a usar a recuperação na borda da viagem, com testes dirigidos; CI integral, aceite humano e decisão sobre saves locais `0.15.0` `PENDING`. Não altera gates ou sequência. [Registro](../../decisions/LOT-055-DECISIONS.md).

**Atualização (LOTE055-B-R3, `SRC-118`):** a decisão sobre os saves `0.15.0` está encerrada: os do `LOTE055-A` publicado voltam a carregar, com equivalência conferida; CI integral e aceite humano `PENDING`. Não altera gates ou sequência. [Registro](../../decisions/LOT-055-DECISIONS.md).

**Consolidação ART/SND/ANI (`SRC-113`):** 36 decisões conceituais não autorizam implementação, assets, parâmetros, integração externa ou mudança de gates. GD95/GD97 e a ordem existente prevalecem. [Registro](../../decisions/ART-SND-ANI-DECISIONS.md).

**Encerramento LOTE055-B/R1–R3 (`SRC-119`):** navegação autoritativa no cliente foi aceita com ressalvas e CI `156/156`; não altera gates, sequência ou autoriza próximos sistemas. Pendências e evolução de CI seguem `PENDING`. [Registro](../../history/LOT-055-B-CONSOLIDATION.md).

**Encerramento LOTE056 (`SRC-120`/`SRC-121`, sobre `d6770a4`):** o `LOTE055-B` foi publicado (`v0.1.83-lot055b`). Fundação cartográfica e minimapa receberam CI economic reproduzível `PASSED 157/157` e aceite funcional geral, com ressalvas; não alteram gates ou sequência. Mapa regional/mundial, exploração progressiva, rotas regionais, novas perspectivas de câmera e refinamentos visuais seguem `PENDING / NOT_AUTHORIZED_TO_IMPLEMENT`. [Encerramento](../../history/LOT-056-CONSOLIDATION.md).

**Encerramento LOTE057 (`SRC-128`/`SRC-129`, sobre `582274b`):** mapa regional interativo no cliente Godot recebeu CI economic reproduzível `PASSED 158/158` e aceite geral, com ressalvas; não altera gates nem sequência. Mapa mundial, rotas regionais, exploração e refinamentos visuais seguem `PENDING / NOT_AUTHORIZED_TO_IMPLEMENT`. [Encerramento](../../history/LOT-057-CONSOLIDATION.md).

**LOTE058 candidato (`SRC-129`):** navegação de longa distância, compatibilidade histórica, migração explícita e distinção entre inacessibilidade/orçamento são `APPROVED_CONCEPTUALLY / NOT_AUTHORIZED_TO_IMPLEMENT`. Não inicia lote, não reordena gates e não altera o limite atual. [Registro](../../decisions/LOT-058-CANDIDATE.md).

**Encerramento LOTE058-A (`SRC-131`–`SRC-133`, sobre `d78d04c`):** navegação autoritativa de longa distância no Core, contratos `0.17.0`, save `0.16.0` e host recebeu CI economic reproduzível `PASSED 166/166`, sem leftovers, e está `LOCAL_CONSOLIDATED / REPRODUCIBLE_CI_PASSED / VERIFIED_WITH_CAVEATS / NOT_COMMITTED`. Não reordena gates. D58-01–D58-04 estão `APPROVED`; D58-04 preserva derrota e regras de renascimento, confirmadas em código/teste. O cenário `0.16.0` conserva `30 m`/`4.000` células e o cliente não muda; `LOTE058-B`, regiões maiores, rotas regionais, otimização de persistência e aceite da interface seguem `PENDING / NOT_AUTHORIZED_TO_IMPLEMENT`. [Encerramento](../../history/LOT-058-CONSOLIDATION.md).

**LOTE058-B (`SRC-135`, sobre `e9617ec`):** integração do cliente Godot à navegação `0.17.0`, autorizada pelo proprietário e `IMPLEMENTED_LOCAL / FULL_CI_PENDING / HUMAN_ACCEPTANCE_PENDING / NOT_COMMITTED`. Não reordena gates nem autoriza próximos sistemas. [Registro](../../decisions/LOT-058-DECISIONS.md).

**Encerramento posterior LOTE058-B (`SRC-136`):** CI `167/167` e aceite geral relatados; estado anterior é histórico. A associação do run ao HEAD externo é `UNVERIFIED` porque a CI registrou `ref: refs/he`. Execução em segundo plano configurável e correção do registro de `git_head` são melhorias distintas `PENDING / NOT_AUTHORIZED_TO_IMPLEMENT`; a causa da primeira não foi investigada. [Registro](../../history/LOT-058-CONSOLIDATION.md).

**Aprovação final LOTE058-B (`SRC-137`):** D58-05–07 `APPROVED`; proprietário aceita a ressalva de associação histórica do HEAD `UNVERIFIED`, sem nova CI. Melhorias futuras permanecem não autorizadas; gates inalterados. [Decisão](../../decisions/LOT-058-DECISIONS.md).

**Publicação e direções conceituais (`SRC-138`):** LOTE058-B publicado em `f6d1ceb` / `v0.1.87-lot058b`; evidências e ressalvas históricas preservadas. HOU-01–10, IDN-01–03 e GLD-01–10 são `APPROVED_CONCEPTUALLY / NOT_AUTHORIZED_TO_IMPLEMENT`, sem novo lote ou alteração de gates. Execução em segundo plano e correção de `git_head` permanecem `PENDING / NOT_AUTHORIZED_TO_IMPLEMENT`. [Moradia](../../decisions/HOUSING-PROPERTIES-DIRECTIONS.md) · [identidade](../../decisions/CHARACTER-IDENTITY-DIRECTIONS.md) · [guildas](../../decisions/GUILDS-ORGANIZATIONS-DIRECTIONS.md).

**Combate avançado (`SRC-139`):** SRC-138 publicado em `4eee626`. ACB-01–09 são conceituais, `NOT_AUTHORIZED_TO_IMPLEMENT`; dificuldade reafirma GD31/GD51 sem novo ID. Precedência da ameaça entre ACB-08 e GD45 `PENDING`; nenhum gate ou próxima etapa é alterado. [Decisões](../../decisions/ADVANCED-COMBAT-DIRECTIONS.md).

**Resolução posterior (`SRC-140`):** a precedência histórica de GD45/ACB-08 foi conciliada conceitualmente por comportamento. Proprietário aprovou a ordem LOTE059-B → LOTE059-A, mantendo numeração; ambos os planos `PROPOSED / NOT_AUTHORIZED_TO_IMPLEMENT`. Nenhum gate é alterado. [Decisão](../../decisions/ADVANCED-COMBAT-DIRECTIONS.md).

**Complementos (`SRC-141`):** SRC-139/140 publicados em `48308cd`; CCX-01–07 `APPROVED_CONCEPTUALLY / NOT_AUTHORIZED_TO_IMPLEMENT`, sem alteração de gates ou ordem 059-B → 059-A. [Decisões](../../decisions/COMPLEMENTARY-SYSTEMS-DIRECTIONS.md).

**REA Studio (`SRC-160`):** STU-01–15 são conceituais, `NOT_AUTHORIZED_TO_IMPLEMENT` (STU-06 também `EXPERIMENTAL`). Não criam lote nem antecipam a etapa `0.0.1-F`, que segue parcial e condicionada à GOV-005; gates, sequência, Frentes A/B e LOTE060-B inalterados. [Direções](../../decisions/REA-STUDIO-DIRECTIONS.md).

**LOTE059-B (`SRC-142`):** autorizado e implementado localmente sobre `3291c79` (publicação SRC-141), com testes direcionados e CI integral pendente. Ordem 059-B → 059-A preservada; 059-A permanece `PROPOSED / NOT_AUTHORIZED_TO_IMPLEMENT`. [Registro](../../decisions/LOT-059-B-DECISIONS.md).

**Encerramento posterior (`SRC-143`):** LOTE059-B recebeu CI reproduzível `167/167` e aceite técnico, com correspondência de HEAD e fontes atuais. A menção anterior a CI pendente é histórica; LOTE059-A permanece `PROPOSED / NOT_AUTHORIZED_TO_IMPLEMENT`. [Evidência](../../history/LOT-059-B-VALIDATION.md).

**LOTE059-A (`SRC-144`):** 059-B publicado em `f432baa` / `v0.1.88-lot059b`; proprietário autorizou continuidade em segundo plano no cliente, com prova real aprovada e aceite humano e CI integral pendentes. Estado anterior de 059-A não autorizado é histórico. [Registro](../../decisions/LOT-059-A-DECISIONS.md).

**Aceite parcial (`SRC-145`):** seis de oito testes humanos aprovados; dois de pausa pendentes e atalho `P` alternativo autorizado. CI integral continua pendente; gates inalterados. [Registro](../../decisions/LOT-059-A-DECISIONS.md).

**Confirmação posterior (`SRC-146`):** proprietário confirmou os dois testes de pausa com `P`; a pendência anterior é histórica. Indicação visual acrescentada, revisão visual humana e CI integral pendentes. Pico em janela acima do limite nominal do job registrado. [Evidências](../../history/LOT-059-A-VALIDATION.md).

**Encerramento posterior (`SRC-147`):** aceite humano 8/8 e visual registrado, CI reproduzível 167/167 e fontes abrangidas verificadas. Pendências de aceite e CI acima são históricas; ressalvas e limites de cobertura permanecem. Nenhum novo lote ou gate é autorizado. [Evidências](../../history/LOT-059-A-VALIDATION.md).

**LOTE060-A (`SRC-148`):** 059-A publicado em `3e7dc46` / `v0.1.89-lot059a`; proprietário autorizou somente o backend de fabricação, implementado localmente com testes dirigidos e CI integral pendente. LOTE060-B não é autorizado; gates inalterados. [Registro](../../decisions/LOT-060-A-DECISIONS.md).

**Encerramento posterior (`SRC-151`):** aceite técnico do núcleo e CI reproduzível 175/175 registrados, com ressalvas; pendência de CI acima é histórica. Aceite humano da oficina permanece para LOTE060-B, ainda não autorizado. Gates inalterados. [Evidências](../../history/LOT-060-A-VALIDATION.md).

**Aprovação posterior (`SRC-149`):** D60-01–D60-06 aprovadas com ressalvas e verificações adicionais autorizadas; gates inalterados. [Registro](../../decisions/LOT-060-A-DECISIONS.md).

**LOTE060-B (`SRC-152`–`SRC-169`):** oficina no cliente implementada localmente, D60-07–D60-12 aprovadas, aceite humano geral registrado e CI reproduzível 176/176 conferida, em `VERIFIED_WITH_CAVEATS`; o "não autorizado" acima é histórico. Commit e tag pendentes; nenhum novo lote ou gate é autorizado. [Registro](../../decisions/LOT-060-B-DECISIONS.md).

**Publicação do LOTE060-B e LOTE061 (`SRC-170`):** LOTE060-B publicado em `1a1dcc1` (`v0.1.91-lot060b`); o "commit e tag pendentes" acima é histórico. LOTE061 autorizado só no cliente (clique, seleção e identidade dos personagens), implementado localmente, com testes dirigidos aprovados, aceite geral registrado e D61-02 revisada (`SRC-171`) aceita em `SRC-172`; CI reproduzível 177/177 aprovada (`SRC-177`), publicação pendente. HUD responsivo (LOTE062) e coleta (LOTE063) são candidatos `PROPOSED`, sem autorização; gates inalterados. [Registro](../../decisions/LOT-061-DECISIONS.md).

**Publicação do LOTE061 e direções `SRC-179`:** LOTE061 publicado em `fcd0103` (`v0.1.92-lot061`); o "publicação pendente" acima é histórico. EXL-01–10 e EVD-01–10 (expansões, longevidade e eventos dinâmicos) são `APPROVED_CONCEPTUALLY / NOT_AUTHORIZED_TO_IMPLEMENT`; não criam lote nem alteram gates ou a ordem. [Direções](../../decisions/EXPANSIONS-AND-DYNAMIC-EVENTS-DIRECTIONS.md).

**Direções `SRC-180` e resoluções `SRC-181`:** CIV-01–10 (identidade regional, culturas e civilizações) são `APPROVED_CONCEPTUALLY / NOT_AUTHORIZED_TO_IMPLEMENT`; as seis pendências de EXL, EVD e CIV foram resolvidas conceitualmente. Sem lote, sem mudança de gates ou de ordem. [Direções](../../decisions/REGIONAL-IDENTITY-AND-CIVILIZATIONS-DIRECTIONS.md).

**Publicação do LOTE062 e direções `SRC-202` a `SRC-204`:** LOTE062 publicado em `6b30152` (`v0.1.93-lot062`), com a referência da CI promovida. RV-01–12 e ECO-01–10 são `APPROVED_CONCEPTUALLY / NOT_AUTHORIZED_TO_IMPLEMENT`; o LOTE063 não está autorizado. Sem lote, sem mudança de gates ou de ordem. [Audiovisual](../../decisions/AUDIOVISUAL-REFERENCE-DIRECTIONS.md) · [ecossistemas](../../decisions/ECOSYSTEMS-DIRECTIONS.md).

**Publicação do LOTE062-B e direções `SRC-217`:** LOTE062-B publicado em `5ab60fc` (`v0.1.94-lot062b`), com a referência da CI promovida. VIS-01–08 são `APPROVED_CONCEPTUALLY / NOT_AUTHORIZED_TO_IMPLEMENT`. Há uma [proposta](NEXT-LOTS-AND-SELECTIVE-CI-PROPOSAL.md) de próximos lotes e de uso da CI seletiva, `PROPOSED`: não altera esta sequência, os gates, os critérios de aceite nem o LOTE063, que não está autorizado. [Diretrizes](../../decisions/VISUAL-QUALITY-DIRECTIONS.md).

**Sequência aprovada (`SRC-218`):** P-0 (avaliação reduzida), LOTE063 (coleta inicial) e P-1 a P-5 (câmera, ambiente do Vale, personagem e interface, combate, aceite integrado), **condicionada aos gates e dependências existentes**; na nota anterior, o estado `PROPOSED` da sequência é histórico, e a CI seletiva continua `PROPOSED`. Os gates não mudam e cada lote exige autorização própria. [Detalhes](NEXT-LOTS-AND-SELECTIVE-CI-PROPOSAL.md#7-aprovação-da-sequência-e-ensaio-da-ci-seletiva-src-218).

**Publicação e direções conceituais (`SRC-134`):** LOTE058-A foi publicado em `2ec6db15` (`v0.1.86-lot058a`); o encerramento, CI `166/166`, `leftovers=0`, 1086 checks e ressalvas são históricos. DCH-01–10, WLI-01–10 e CMP-01–10 são `APPROVED_CONCEPTUALLY / NOT_AUTHORIZED_TO_IMPLEMENT`; WLI-P01 é `PROPOSED`. Não iniciam LOTE058-B, não reordenam gates e não autorizam implementação, assets, contratos, saves, multiplayer ou ferramentas. [Registros](../../decisions/DUNGEONS-CHIEFS-CHALLENGES-DIRECTIONS.md).

**Profissões, fabricação, recursos e armazenamento (`SRC-130`):** PCR-01–PCR-11 são complementos conceituais `APPROVED_CONCEPTUALLY / NOT_AUTHORIZED_TO_IMPLEMENT`. Reutilizam a direção de GD65–GD68, GD59/GD61, EVO, economia, assistentes e UI/UX sem iniciar lote, reordenar gates ou autorizar contratos, schemas, saves, receitas, valores, probabilidades, armazenamento remoto, renovação offline ou multiplayer. O LOTE057 foi publicado em `4d1b364` (`v0.1.85-lot057`); seu encerramento permanece histórico em `SRC-129`. [Registro](../../decisions/PROFESSIONS-CRAFTING-RESOURCES-DIRECTIONS.md).

**Publicação e direções complementares (`SRC-122`):** LOTE056 foi publicado em `aa693507` (`v0.1.84-lot056`). ATD-01–ATD-07 são conceituais e não autorizam implementação, reordenação de gates, lote, dependência ou mudança de renderer. Pesquisa/POC de VFX e laboratórios artísticos pesados permanecem separadas da CI funcional e dependem de autorização. [Registro](../../decisions/ART-TECH-RECENT-DIRECTIONS.md).

**Assistência e macros (`SRC-124`):** ATD-08/09 são conceituais; recomendação não conjura, macros começam manualmente e cada ação passa pelo Core. Automação autônoma, repetição contínua, PvP, contratos/saves, parâmetros e próximo lote permanecem `PENDING / NOT_AUTHORIZED_TO_IMPLEMENT`. Não altera gates ou sequência. [Registro](../../decisions/ART-TECH-RECENT-DIRECTIONS.md).

**Habilidades e audiovisual (`SRC-125`):** ATD-10–19 são conceituais e complementam ART/SND/ANI, GD, UI/UX, assistente de builds e ATD-01–09. Laboratório de treino avalia reaproveitamento do SimLab, sem duplicá-lo nem autorizá-lo para o jogador. SFX Designer (`SRC-126`) exige POC isolada e aprovação. Não altera gates, sequência, CI funcional ou próximo lote. [Registro](../../decisions/ART-TECH-RECENT-DIRECTIONS.md).
