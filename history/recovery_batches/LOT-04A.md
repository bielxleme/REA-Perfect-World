# LOT-04A — DEC-016, profissões e fabricação

**Checkpoint:** `CP-LOT-04A-2026-12-03`  
**Estado do lote:** PARTIAL — escolha, resposta formal, fórmulas e estados legíveis foram recuperados diretamente; não há transcrição cronológica exportada, anexos, arquivos de imagem ou código-fonte dos componentes.  
**Fonte primária:** SRC-005 — conversa original em sessão autenticada do responsável, consultada em 03/12/2026.  
**Fontes complementares:** SRC-001 — preservação textual mecânica; SRC-004 — conversa relacionada de instruções, sem a sequência decisória original.

## Método e limite

O lote foi recuperado por busca e janelas virtualizadas da conversa autenticada. Os IDs `LOT4A-M…` abaixo são identificadores locais de auditoria, não IDs de mensagens da plataforma. Texto, fórmulas, tabelas e valores foram normalizados somente quando se tornaram legíveis na interface. Nenhuma interação foi feita com os controles dos componentes originais, e nenhum ativo, URL privada, código ou anexo foi copiado.

## Inventário de mensagens visíveis

| ID local | Posição / autor | Classificação | Conteúdo recuperado e vínculo |
|---|---|---|---|
| LOT4A-M039 | DEC-016 — responsável | RECOVERED_ORIGINAL | “Sobre a decisão DEC-016, escolho a opção D.” |
| LOT4A-M040 | DEC-016 — assistente | RECOVERED_ORIGINAL | “DEC-016 — Sistema de profissões e fabricação — Aprovada — Opção D”, com fórmulas, laboratórios e mockups de profissões/fabricação. |
| LOT4A-M041 | DEC-017 — assistente | UNVERIFIED para aprovação | A proposta de DEC-017 e suas alternativas apareceram após DEC-016; nesta janela não foi recuperada a escolha do responsável nem uma resposta formal de aprovação. |

## DEC-016 recuperada

**Escolha observada:** D — **Sistema híbrido modular de profissões e fabricação**.  
**Estado da decisão:** `APPROVED`; registro documental `PARTIAL`; elementos observados `RECOVERED_ORIGINAL`.

O escopo formal visível confirma:

- receitas tradicionais, progressão profissional independente, especializações, fabricação modular, pesquisa e experimentação controlada;
- progressão profissional independente do nível de combate e sem teto máximo definitivo por desenho;
- atributos como influência de eficiência, sem substituírem competências/requisitos profissionais;
- integração do Profession Engine com equipamentos, economia, progressão e jogadores artificiais;
- fabricação modular sujeita ao orçamento de poder e à compatibilidade do Balance Engine;
- regras fundamentais compartilhadas de coleta, fabricação e consumo para humanos e jogadores artificiais;
- Profession Studio para configurar profissões, receitas, materiais, componentes, ferramentas e especializações;
- descoberta de receitas limitada a propriedades e combinações autorizadas;
- fórmulas de experiência, qualidade, custos, rentabilidade e eficiência mantidas como `EXPERIMENTAL`.

**Ainda pendente:** lista definitiva de profissões, requisitos de especialização, modos de automação, coeficientes matemáticos, regras de qualidade e todos os parâmetros de produção.

## Fórmulas e valores observáveis

As FML-063 a FML-070 foram adicionadas ao [catálogo matemático](../../mathematics/FORMULA_CATALOG.md), com estado `EXPERIMENTAL`:

| Faixa | Fórmula / finalidade | Estado |
|---|---|---|
| FML-063 | `XPprof(L) = ap × L^bp` — experiência profissional | EXPERIMENTAL |
| FML-064–065 | qualidade ponderada e normalização de pesos | EXPERIMENTAL |
| FML-066–069 | custo, lucro unitário, equilíbrio e lucro/hora de fabricação | EXPERIMENTAL |
| FML-070 | redução limitada do tempo de fabricação por nível profissional | EXPERIMENTAL |

| Estado visível | Valores recuperados | Limite |
|---|---|---|
| Crafting Balance Lab | Espada de Liga Azul; receita nível 100; profissional 150; INT 200; materiais 75; ferramentas 60; qualidade 78,8/100; categoria “Excepcional”; pesos mostrados 45% profissional, 25% materiais, 15% atributos, 15% ferramentas. | Todos os fatores, escalas e a associação qualidade/raridade são experimentais. |
| Profession Profit Lab | Quantidade 10; materiais/unidade 2.500; outros custos/unidade 300; venda 4.500; taxa 5%; 10 min/unidade; custo 28.000; receita 42.750; lucro 14.750; lucro/hora 8.850; retorno 52,7%; equilíbrio 2.948. | Pressupõe fabricação e venda completas; não considera espera de mercado. |
| Professional Mastery Lab | Nível profissional 500; tempo-base 30 min; redução máxima teórica 70%; tempo efetivo 19,5 min; redução 35%. | Curva e coeficientes são exemplos; benefícios não autorizam fabricação instantânea, custos negativos ou poder ilimitado. |

## Componentes, tabelas e mockups legíveis

| Componente / material | Estado recuperado | Classificação e limite |
|---|---|---|
| SIM-CRAFTING-BALANCE-001 | Valores do Crafting Balance Lab descritos acima. | RECOVERED_ORIGINAL para o estado visível; código e controles completos ausentes. |
| SIM-PROFESSION-PROFIT-001 | Valores do Profession Profit Lab descritos acima. | RECOVERED_ORIGINAL para o estado visível; não é previsão econômica real. |
| SIM-PROFESSIONAL-MASTERY-001 | Valores do Professional Mastery Lab descritos acima. | RECOVERED_ORIGINAL para o estado visível; sem algoritmo/código original. |
| UI-PROFESSION-CENTER-001 | Exemplo fictício “Adrian”, nível de personagem 120; Ferreiro 350/85%, Mineração 280/62%, Comerciante 175/45%, Engenheiro 90/70%, Botânica 25/30%, Pesca 12/15%; a aba de ferreiro mostrava 128 receitas e competências. | METADATA_ONLY; sem perfil persistente, dados reais ou interface-fonte. |
| UI-PROFESSION-STUDIO-001 | Conceito de editor para profissões, receitas, materiais, componentes, ferramentas, especializações, qualidade, produção, experiência, economia, fórmulas e testes. | METADATA_ONLY; não é implementação. |
| Categorias propostas | Coleta: mineração, extração vegetal, botânica, pesca, caça, prospecção; fabricação: ferreiro, armeiro, alfaiate, joalheiro, químico, engenheiro; serviços: comerciante, transportador, pesquisador. | PROPOSED; não é lista final aprovada. |
| Cadeia conceitual | Mineração → metalurgia → componentes → artesanato → montagem/acabamento → comércio. | METADATA_ONLY; fluxo de exemplo, não processo de produção aprovado. |

Foi criado o [laboratório independente de fabricação](../../simulations/SIM-CRAFTING-BALANCE-001.md), classificado `RECONSTRUCTED_PARTIAL`. Ele transpõe relações explícitas de custo/lucro, qualidade ponderada e tempo limitado, mas não reproduz o código da conversa original.

## Referências visuais

Imagens de profissões, armas, materiais, interfaces e estúdios foram renderizadas na conversa como contexto. URLs, autores, licenças, arquivos e autorização de redistribuição não foram recuperados. Nenhum bitmap ou asset de terceiros foi incluído; consulte [RECOVERY_REGISTER.md](../../visual_references/RECOVERY_REGISTER.md).

## Lacunas e próxima retomada

1. A escolha/resposta formal de DEC-016 foi recuperada, mas mensagens brutas, IDs originais, anexos e código continuam ausentes.
2. DEC-017 apareceu nesta janela apenas como proposta/em discussão; este lote não confirma sua escolha nem aprovação formal.
3. DEC-018–DEC-020 não foram recuperadas diretamente neste lote.
4. Fórmulas, pesos, percentuais e resultados de laboratório continuam `EXPERIMENTAL`.
5. Os componentes, gráficos e visuais continuam sem código, dados-fonte, autores, licenças ou ativos recuperáveis.

**Próximo ponto de retomada:** continuar Lote 4 em DEC-017, sem converter a proposta atualmente visível em decisão aprovada.
