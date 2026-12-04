# LOT-04B — DEC-017, morte e recuperação

**Checkpoint:** `CP-LOT-04B-2026-12-03`  
**Estado do lote:** PARTIAL — proposta, estados, fórmulas, tabelas e valores renderizados foram lidos diretamente; não foram recuperados uma escolha do responsável, uma resposta formal de aprovação, transcrição bruta, anexos, arquivos visuais ou código-fonte.  
**Fonte primária:** SRC-005 — conversa original em sessão autenticada do responsável, consultada em 03/12/2026.  
**Fontes preservadas a reconciliar:** SRC-001 — documento mestre mecânico; SRC-004 — conversa relacionada de instruções, sem sequência decisória original.

## Método e limite

O trecho de DEC-017 foi lido na interface autenticada e a continuação foi levada até a mensagem mais recente. Os identificadores `LOT4B-M…` são locais e não são IDs da plataforma. Não foram alterados controles do componente original, copiadas imagens, baixados arquivos ou inferidos algoritmos não renderizados.

O botão da opção D estava marcado como **recomendado** na proposta. Isso não é uma seleção do responsável: o formulário ainda exibia `Confirmar decisão`, o painel de acompanhamento indicava `DEC-017 — Em discussão` e a continuidade cronológica seguia para a pergunta do responsável sobre exportar o histórico. Portanto, não há escolha ou aprovação formal recuperada para DEC-017 nesta fonte.

## Inventário de mensagens e estados visíveis

| ID local | Posição / autor | Classificação | Conteúdo recuperado e vínculo |
|---|---|---|---|
| LOT4B-M042 | DEC-017 — assistente | RECOVERED_ORIGINAL para proposta/estado | Proposta de sistema de incapacitação, assistência, recuperação e retorno operacional; opções A–D; tabelas, fórmulas e laboratórios renderizados. |
| LOT4B-M043 | Painel de acompanhamento — assistente | RECOVERED_ORIGINAL | Mostrava `16/20` aprovadas; DEC-017 `Em discussão`; DEC-018, DEC-019 e DEC-020 `Pendente`. |
| LOT4B-M044 | Continuidade cronológica — responsável/assistente | RECOVERED_ORIGINAL para sequência | Após a proposta, o responsável perguntou “Como eu exporto o histórico?” e a resposta tratou de exportação/consolidação. Não há mensagem de escolha de DEC-017 entre esses pontos visíveis. |

## Reconciliação de estado decisório

| Decisão | Evidência primária SRC-005 | Texto preservado SRC-001 | Estado consolidado atual |
|---|---|---|---|
| DEC-017 — morte e recuperação | `Em discussão`; formulário ainda aguardava confirmação; nenhuma escolha do responsável visível | Declara “Status: Aprovada” e opção D | `PENDING`; a alegação de aprovação em SRC-001 permanece preservada, mas `UNVERIFIED` por conflito com a cronologia primária. |
| DEC-018 — grupos e guildas | Painel: `Pendente` | Declara aprovação no texto preservado | `PENDING`; conteúdo decisório não recuperado diretamente. |
| DEC-019 — PvE e PvP | Painel: `Pendente` | Declara aprovação no texto preservado | `PENDING`; conteúdo decisório não recuperado diretamente. |
| DEC-020 — montarias, voo e transporte | Painel: `Pendente` | Declara aprovação no texto preservado | `PENDING`; conteúdo decisório não recuperado diretamente. |

Esta reconciliação não apaga nem reescreve SRC-001. Ela registra a precedência de uma observação cronológica primária sobre a afirmação conflitante, até que uma exportação sanitizada permita verificar o conjunto integral.

## Proposta observada para DEC-017

**Título da proposta:** Sistema híbrido modular de derrota e recuperação (opção D, recomendada pelo assistente; não aprovada).  
**Estados propostos:** operacional, incapacitado, em recuperação e retorno operacional; a proposta explicitava a ausência de explicações religiosas, mitológicas ou sobrenaturais.

**Proteções e condições propostas, ainda não aprovadas:**

- não regredir níveis em atividades comuns;
- não perder equipamentos permanentes em combates comuns;
- não aplicar perda de experiência em treinamento ou duelo amistoso;
- informar previamente atividades de alto risco e impedir cobranças duplicadas;
- preservar estado de recuperação ao salvar/carregar e oferecer recuperação básica a personagens sem recursos;
- aplicar regras fundamentais equivalentes a personagens humanos e artificiais.

Os perfis de penalidade renderizados eram exemplos `EXPERIMENTAL`: treinamento e duelo amistoso 0%/0%; exploração comum 1% XP e 3% de durabilidade; criaturas 2%/5%; expedição 3%/8%; alto risco 5%/12% e possível perda opcional de itens; arena competitiva 0%/0%.

## Fórmulas recuperadas

As FML-071 a FML-078 foram acrescentadas ao [catálogo matemático](../../mathematics/FORMULA_CATALOG.md). Todas são `EXPERIMENTAL`, pertencem a uma proposta de decisão `PENDING` e não aprovam percentuais, coeficientes ou regras de produção.

| Faixa | Fórmula / finalidade | Estado |
|---|---|---|
| FML-071–072 | perda limitada de XP no nível atual e XP restante | EXPERIMENTAL / proposta DEC-017 |
| FML-073 | janela de incapacitação com vitalidade e retorno decrescente | EXPERIMENTAL / proposta DEC-017 |
| FML-074–075 | recuperação de HP e EP por fatores configuráveis | EXPERIMENTAL / proposta DEC-017 |
| FML-076–077 | durabilidade após derrota e custo de reparação | EXPERIMENTAL / proposta DEC-017 |
| FML-078 | utilidade de atividade de jogador artificial com risco de derrota | EXPERIMENTAL / proposta DEC-017 |

## Componentes e estados observáveis

| Componente / material | Estado recuperado | Classificação e limite |
|---|---|---|
| SIM-DEFEAT-BALANCE-001 | Nível 100; 45% para o próximo nível; combate contra criaturas; durabilidade 90%; sem assistência; XP perdida 3.991; XP restante 85.796; nível 100; durabilidade 85%. O texto do componente dizia que assistência reduz a penalidade de XP em 50% naquele exemplo. | RECOVERED_ORIGINAL para estado visível; fórmula, limites, incrementos e código completos ausentes. |
| SIM-INCAPACITATION-001 | Vitalidade 200; tempo-base 30 s; bônus máximo teórico 100%; limite teórico 60 s. | RECOVERED_ORIGINAL para estado visível; o valor de `K`, o resultado dinâmico completo e o código não foram recuperados. |
| UI-INCAPACITATED-CHARACTER-001 | Mockup: contador 00:38; 2 aliados próximos; 3.990 XP e 5% de durabilidade em risco; alternativas para aguardar/solicitar assistência ou retornar a posto/centro. | METADATA_ONLY para layout e opções; o próprio texto informava que nenhuma ação era executada em jogo real. |
| SIM-EQUIPMENT-REPAIR-001 | Espada de Liga Azul; valor 50.000; durabilidade 75%; coeficiente 10%; desconto profissional 0%; custo 1.250; durabilidade a restaurar 25%. | RECOVERED_ORIGINAL para estado visível; o algoritmo de desconto e o código não foram recuperados. |
| UI-RECOVERY-STUDIO-001 | Mockup com estados, penalidades, assistência, ferimentos, locais seguros, XP, durabilidade, custos, temporizadores, bots, edições e simulação; indicadores fictícios 0,8 derrotas/h, 42% recuperações por aliados, 48 s e custo médio 1.250. | METADATA_ONLY; conceito, não implementação. |

Foi criado o [laboratório independente de recuperação](../../simulations/SIM-RECOVERY-BALANCE-001.md), classificado `RECONSTRUCTED_PARTIAL`. Ele reproduz somente relações explícitas e valores observados; parâmetros adicionais são locais e identificados como tais.

## Tabelas, visuais e elementos não recuperados

As tabelas de recuperação de recursos mostravam, como exemplos, assistência básica 25% HP/15% EP/0% IP, assistência especializada 50%/35%/0%, posto de campanha 70%/50%/0% e centro de recuperação 100%/100%/0%. A comparação de edições e os valores de Recovery Studio eram igualmente propostos, não aprovados.

Imagens de personagens feridos, postos, hospitais, itens médicos, espadas e mockups foram renderizadas como contexto. Nenhum arquivo, URL, autor, licença ou autorização de redistribuição foi recuperado; consulte [RECOVERY_REGISTER.md](../../visual_references/RECOVERY_REGISTER.md).

## Lacunas e próxima retomada

1. A escolha do responsável e a resposta formal de DEC-017 não foram encontradas na continuidade cronológica acessível; o painel mostrava `Em discussão`.
2. DEC-018–DEC-020 foram vistos apenas como rótulos `Pendente`; corpo, alternativas, escolhas, respostas e artefatos permanecem ausentes.
3. A alegação conflitante de aprovação de DEC-017–DEC-020 preservada em SRC-001 exige exportação sanitizada para reconciliação literal.
4. Código, limites, incrementos, persistência, dados de gráfico, anexos e ativos/licenças dos componentes continuam indisponíveis.
5. DEC-021–DEC-026 e GOV-001/GOV-002 não são reclassificados por este lote; quaisquer alegações anteriores de consulta permanecem separadas e exigem evidência preservável.

**Próximo ponto de retomada:** obter exportação sanitizada ou outra janela cronológica comprovável para reconciliar DEC-017–DEC-026; não converter o texto de SRC-001 em aprovação sem essa cobertura.
