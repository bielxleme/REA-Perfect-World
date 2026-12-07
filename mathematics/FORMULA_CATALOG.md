# Catálogo matemático recuperado

**Cobertura:** cento e onze entradas de catálogo; FML-001–FML-104 recuperadas de SRC-001/SRC-005/SRC-006 e FML-105–FML-111 documentadas de SRC-007.
**Limite:** uma fonte interativa não equivale a exportação matemática original. Todas as expressões abaixo são EXPERIMENTAL; nenhuma é fórmula de produção, medição de desempenho ou parâmetro definitivamente aprovado.

## FML-001 — Experiência para o próximo nível

**Estado:** EXPERIMENTAL.  
**Decisão relacionada:** DEC-006.  
**Fonte:** SRC-001, seção 5; parâmetros também visíveis em SRC-005, inclusive na preparação de DEC-006 ao fim da resposta de DEC-005 no Lote 1.

\[
XP_{next}(n) = 100 \times n^{1.65}
\]

| Campo | Definição |
|---|---|
| Objetivo | Modelo experimental anterior para a experiência necessária ao próximo nível |
| Variável | `n`: nível do personagem, adimensional |
| Domínio conhecido | `n > 0`; nenhum teto definitivo de nível foi aprovado |
| Parâmetros | multiplicador `100`; expoente `1.65` |
| Exemplo | `n = 10` resulta em aproximadamente `4 466,84` unidades de XP |
| Casos extremos | cresce sem limite conforme `n` aumenta; requer avaliação de precisão, armazenamento e tempo médio por nível |
| Limitação | não aprovada como curva definitiva; metas de tempo também são ilustrativas |

**Observação do Lote 1:** a interface exibiu `L=100`, `a=100`, `b=1,65` e aproximadamente `199.526 XP`. O contexto era uma proposta para DEC-006, portanto o estado permanece EXPERIMENTAL.

### Convenção de conversão inteira — ROUND_HALF_UP

**Estado:** `VALIDATED_PROTOTYPE`, restrito à representação inteira usada em `PROTO-01` e `PROTO-01C`; **não** aprova `FML-001` como curva de produção.
**Fonte:** `SRC-010`, catálogo sanitizado de protótipos.
**Regra:** quando uma instância racional/decimal de XP precisa ser convertida para inteiro não negativo, os protótipos usaram `ROUND_HALF_UP` — metade sobe, formalmente `floor(x + 0,5)` para `x >= 0`. Para a escala de meio inteiro usada na validação: `(floor(2 × XP) + 1) >> 1`.

O ensaio cruzado Node.js/C# produziu `6309573444801932494344` para `L=10^12`. Esta convenção resolve apenas a conversão de representação nos protótipos; escolha de escala, domínio negativo, ponto fixo definitivo e parâmetros da curva continuam `PENDING` para a implementação autorizada.

## FML-002 — Índice de poder logarítmico

**Estado:** EXPERIMENTAL.  
**Decisão relacionada:** DEC-006.  
**Fonte:** SRC-001, seção 5; curva também visível em SRC-005, inclusive na preparação de DEC-006 ao fim da resposta de DEC-005 no Lote 1.

\[
P(n) = 100 + 180 \times \ln\left(1 + \frac{n}{10}\right)
\]

| Campo | Definição |
|---|---|
| Objetivo | Indicador experimental de crescimento de poder com retornos decrescentes |
| Variável | `n`: nível, adimensional |
| Domínio conhecido | `n > -10`; para uso no jogo, `n >= 0` |
| Parâmetros | base `100`, escala `180`, divisor `10` |
| Exemplo | `n = 10` resulta em aproximadamente `224,77` |
| Casos extremos | aumenta sem limite, mas a taxa de crescimento diminui; não representa dano nem poder de combate validado |
| Limitação | alternativas lineares, polinomiais e de raiz quadrada também devem ser preservadas quando forem recuperadas |

**Observação do Lote 1:** a expressão foi exibida como candidata ao crescimento de poder de referência, não como fórmula única de dano ou balanceamento aprovado.

## FML-003 — Esquiva com assíntota

**Estado:** EXPERIMENTAL.  
**Decisões relacionadas:** DEC-005, DEC-007.  
**Fonte:** SRC-001, seção 7.

\[
E(a) = 80 \times \frac{a}{a + 300}
\]

| Campo | Definição |
|---|---|
| Objetivo | Exemplo de retorno decrescente para esquiva |
| Variável | `a`: agilidade, unidade de atributo |
| Domínio conhecido | `a >= 0`; `a = -300` é inválido |
| Parâmetros | teto assintótico `80` (% sugerido) e escala `300` pontos |
| Exemplo | `a = 300` resulta em `40`; `a = 0` resulta em `0` |
| Casos extremos | aproxima-se de `80` sem alcançá-lo quando `a` cresce |
| Limitação | o texto não confirma unidade final, integração com precisão nem fórmula definitiva de esquiva |

## FML-004 — Dano ilustrativo de equipamento

**Estado:** EXPERIMENTAL.  
**Decisão relacionada:** DEC-008.  
**Fonte:** SRC-001, seção 9.

\[
D(L, r, q) = 15 \times L^{0.85} \times r \times \frac{q}{100}
\]

| Campo | Definição |
|---|---|
| Objetivo | Protótipo ilustrativo do Equipment Studio para dano base de equipamento |
| Variáveis | `L`: nível; `r`: multiplicador de raridade; `q`: qualidade em percentagem |
| Domínio conhecido | `L >= 0`, `q >= 0`; limites efetivos não recuperados |
| Parâmetros | base `15`, expoente `0.85`; raridades ilustrativas `1`, `1,08`, `1,18`, `1,30`, `1,45` |
| Faixa ilustrativa | dano mínimo/máximo: `85%` / `115%` do valor calculado |
| Exemplo | `L = 120`, `r = 1,18`, `q = 100` resulta em aproximadamente `1 035,80` |
| Limitação | não é um modelador funcional nem balanceamento aprovado; sem orçamento de poder recuperável |

## Testes

Os cálculos e propriedades básicas acima são verificados por `node tools/documentation/test-formulas.mjs`. Esse teste confirma somente a transcrição numérica das expressões recuperadas, não sua adequação de design.

## FML-005 — Indicador linear de poder

**Estado:** EXPERIMENTAL.  
**Decisão relacionada:** DEC-006.  
**Fonte:** SRC-005, componente/gráfico de progressão renderizado.

\[
P_1(L) = 100 + 18L
\]

| Campo | Definição |
|---|---|
| Objetivo | Alternativa linear visualizada ao comparar curvas de poder/progressão |
| Variável | `L`: nível, adimensional |
| Limitação | A tabela renderizada mostra `1500` para `L = 75`, enquanto a expressão resulta em `1450`; a discrepância está preservada em vez de corrigida por inferência |
| Dados relacionados | [GRAPH-PROG-001](../charts/GRAPH-PROG-001.md) |

## FML-006 — Indicador de poder por raiz quadrada

**Estado:** EXPERIMENTAL.  
**Decisão relacionada:** DEC-006.  
**Fonte:** SRC-005, componente/gráfico de progressão renderizado.

\[
P_2(L) = 100 + 180\sqrt{\frac{L}{10}}
\]

| Campo | Definição |
|---|---|
| Objetivo | Alternativa com retornos decrescentes para comparação de curvas |
| Variável | `L`: nível, com uso observado em `L > 0` |
| Exemplo | `L = 100` resulta em aproximadamente `669,21` |
| Dados relacionados | [GRAPH-PROG-001](../charts/GRAPH-PROG-001.md) |

## FML-007 — Custo relativo de bots por nível de detalhe

**Estado:** EXPERIMENTAL.  
**Decisão relacionada:** DEC-025.  
**Fonte:** SRC-005.

\[
C_{bots} = N_0c_0 + N_1c_1 + N_2c_2
\]

| Campo | Definição |
|---|---|
| Objetivo | Modelo conceitual de custo relativo de bots por LOD |
| Variáveis | `N_i`: quantidade de bots no nível `i`; `c_i`: custo relativo por bot no nível `i` |
| Limitação | Não informa unidade de CPU/GPU, medição, frequência de atualização ou hardware; os números 30/170/800 são apenas exemplo de distribuição |

## FML-008 — Orçamento total de execução

**Estado:** EXPERIMENTAL.  
**Decisão relacionada:** DEC-025.  
**Fonte:** SRC-005.

\[
C_{total} = C_{core} + C_{bots} + C_{render} + C_{IO}
\]

| Campo | Definição |
|---|---|
| Objetivo | Decomposição conceitual de custo de execução |
| Limitação | Não constitui modelo de desempenho validado nem permite prever FPS sem medições reais |

## FML-009 — Orçamento ideal de quadro

**Estado:** EXPERIMENTAL.  
**Decisão relacionada:** DEC-025.  
**Fonte:** SRC-005.

\[
T_{frame} = \frac{1000}{FPS}
\]

| Campo | Definição |
|---|---|
| Objetivo | Conversão idealizada de meta de FPS em milissegundos por quadro |
| Exemplo | `60 FPS` corresponde a aproximadamente `16,67 ms` |
| Limitação | O próprio contexto ressalta a diferença entre orçamento sequencial idealizado e execução real com CPU/GPU/IO concorrentes |

## FML-010 — Experiência parametrizada por nível

**Estado:** EXPERIMENTAL.  
**Decisão relacionada:** DEC-006.  
**Fonte:** SRC-005, proposta e laboratório de progressão visíveis no Lote 2.

`XP(L) = a × L^b`

| Campo | Definição |
|---|---|
| Objetivo | Forma parametrizável da curva de experiência; preserva a alternativa fixa de FML-001 sem substituí-la |
| Variáveis | `L`: nível; `a`: coeficiente; `b`: expoente |
| Exemplo visível | `a=100`, `b=1,65`, `L=100` resultavam em aproximadamente `199.526 XP` |
| Limitação | Coeficientes, metas de tempo e limites operacionais não foram aprovados |

## FML-011 — Razão de mitigação por defesa

**Estado:** EXPERIMENTAL.  
**Decisão relacionada:** DEC-007.  
**Fonte:** SRC-005, proposta de combate visível no Lote 2.

`R(D) = D / (D + K)`

| Campo | Definição |
|---|---|
| Objetivo | Modelo de retorno decrescente para mitigação por defesa |
| Variáveis | `D`: defesa; `K`: escala de defesa |
| Limitação | Não foram recuperados valores de `K`, unidades ou integração final com acerto/crítico |

## FML-012 — Dano após mitigação

**Estado:** EXPERIMENTAL.  
**Decisão relacionada:** DEC-007.  
**Fonte:** SRC-005, proposta de combate visível no Lote 2.

`Df = Db × (1 − R)`

| Campo | Definição |
|---|---|
| Objetivo | Aplicar uma razão de mitigação ao dano-base |
| Variáveis | `Db`: dano-base; `R`: razão de mitigação; `Df`: dano final |
| Limitação | Não define ordem final de resistências, crítico, escudo ou efeitos temporários |

## FML-013 — Chance de crítico com assíntota

**Estado:** EXPERIMENTAL.  
**Decisão relacionada:** DEC-007.  
**Fonte:** SRC-005, proposta de combate visível no Lote 2.

`C(A) = Cmax × A / (A + Kc)`

| Campo | Definição |
|---|---|
| Objetivo | Curva candidata de chance crítica por atributo |
| Variáveis | `A`: atributo; `Cmax`: teto; `Kc`: escala |
| Limitação | Sem teto, escala, unidade ou aprovação de produção |

## FML-014 — Esquiva parametrizada com assíntota

**Estado:** EXPERIMENTAL.  
**Decisão relacionada:** DEC-007.  
**Fonte:** SRC-005, proposta de combate visível no Lote 2.

`E(A) = Emax × A / (A + Ke)`

| Campo | Definição |
|---|---|
| Objetivo | Curva candidata de esquiva por atributo, complementar ao exemplo específico FML-003 |
| Variáveis | `A`: atributo; `Emax`: teto; `Ke`: escala |
| Limitação | A expressão não aprova os parâmetros do exemplo prévio nem uma chance final de esquiva |

## FML-015 — Velocidade com bônus limitado

**Estado:** EXPERIMENTAL.  
**Decisão relacionada:** DEC-007.  
**Fonte:** SRC-005, proposta de combate visível no Lote 2.

`V(A) = Vb × (1 + Bmax × A / (A + Kv))`

| Campo | Definição |
|---|---|
| Objetivo | Curva candidata para bônus de velocidade com retorno decrescente |
| Variáveis | `Vb`: velocidade-base; `Bmax`: bônus máximo; `A`: atributo; `Kv`: escala |
| Limitação | Não define velocidade de movimento, ataque ou conjuração nem seus limites |

## FML-016 — Poder-base de equipamento por nível

**Estado:** EXPERIMENTAL.  
**Decisão relacionada:** DEC-008.  
**Fonte:** SRC-005, Equipment Balance Lab visível no Lote 2.

`P(L) = B × (1 + L / S)^e`

| Campo | Definição |
|---|---|
| Objetivo | Base escalável de poder de equipamento |
| Variáveis | `B`: base; `L`: nível; `S`: escala; `e`: expoente |
| Limitação | Não fixa valores de base, escala ou expoente para produção |

## FML-017 — Poder final de equipamento

**Estado:** EXPERIMENTAL.  
**Decisão relacionada:** DEC-008.  
**Fonte:** SRC-005, Equipment Balance Lab visível no Lote 2.

`Pf = P(L) × Q × M`

| Campo | Definição |
|---|---|
| Objetivo | Combinar poder-base, qualidade/raridade e aprimoramento |
| Variáveis | `Pf`: poder final; `P(L)`: poder-base; `Q`: qualidade/raridade; `M`: aprimoramento |
| Limitação | As categorias e pesos permanecem propostas, não uma taxonomia final |

## FML-018 — Multiplicador de aprimoramento

**Estado:** EXPERIMENTAL.  
**Decisão relacionada:** DEC-008.  
**Fonte:** SRC-005, Equipment Balance Lab visível no Lote 2.

`M(u) = 1 + 0,05u`

| Campo | Definição |
|---|---|
| Objetivo | Exemplo linear para multiplicador por nível de aprimoramento |
| Variáveis | `u`: nível de aprimoramento |
| Exemplo visível | `u=7` corresponde a `1,35` no estado mostrado |
| Limitação | Limites, falhas, custos e regras de evolução não foram aprovados |

## FML-019 — Distribuição ponderada de poder de item

**Estado:** EXPERIMENTAL.  
**Decisão relacionada:** DEC-008.  
**Fonte:** SRC-005, Equipment Balance Lab visível no Lote 2.

`Pi = Pf × wi`, com `Σwi = 1`

| Campo | Definição |
|---|---|
| Objetivo | Repartir poder final entre atributos de item |
| Variáveis | `Pi`: parcela do atributo `i`; `Pf`: poder final; `wi`: peso |
| Exemplo visível | O estado demonstrado repartia aproximadamente 70% em ofensiva e 30% em atributos complementares |
| Limitação | Pesos e categorias não foram aprovados |

## FML-020 — Multiplicador de domínio de habilidade

**Estado:** EXPERIMENTAL.  
**Decisão relacionada:** DEC-009.  
**Fonte:** SRC-005, Skill Balance Lab visível no Lote 2.

`M(s) = 1 + B × s / (s + K)`

| Campo | Definição |
|---|---|
| Objetivo | Crescimento contínuo de domínio com retorno decrescente |
| Variáveis | `s`: domínio; `B`: bônus; `K`: escala |
| Limitação | Bônus, escala e teto efetivo não foram aprovados |

## FML-021 — Dano de habilidade

**Estado:** EXPERIMENTAL.  
**Decisão relacionada:** DEC-009.  
**Fonte:** SRC-005, Skill Balance Lab visível no Lote 2.

`Dh = (Db + cA) × M(s) × Q`

| Campo | Definição |
|---|---|
| Objetivo | Modelo de dano de habilidade com atributo, domínio e qualidade/especialização |
| Variáveis | `Db`: base; `c`: coeficiente; `A`: atributo; `M(s)`: domínio; `Q`: qualidade |
| Limitação | O estado mostrado não incluía defesa, crítico, conjuração, regeneração ou interrupção |

## FML-022 — Recarga de habilidade

**Estado:** EXPERIMENTAL.  
**Decisão relacionada:** DEC-009.  
**Fonte:** SRC-005, Skill Balance Lab visível no Lote 2.

`Tf = Tb × (1 − Rmax × H / (H + Kr))`

| Campo | Definição |
|---|---|
| Objetivo | Recarga com redução de retorno decrescente |
| Variáveis | `Tb`: recarga-base; `H`: atributo/domínio; `Rmax`: redução máxima; `Kr`: escala |
| Limitação | O vínculo exato de `H` e os coeficientes não foram aprovados |

## FML-023 — Custo de energia de habilidade

**Estado:** EXPERIMENTAL.  
**Decisão relacionada:** DEC-009.  
**Fonte:** SRC-005, Skill Balance Lab visível no Lote 2.

`Ef = Eb × (1 − Emax × I / (I + Ke))`

| Campo | Definição |
|---|---|
| Objetivo | Custo de energia com redução por atributo/inteligência |
| Variáveis | `Eb`: custo-base; `I`: inteligência/atributo; `Emax`: redução máxima; `Ke`: escala |
| Limitação | Não define custo mínimo, classe nem economia final de recursos |

## FML-024 — Vida máxima

**Estado:** EXPERIMENTAL.  
**Decisão relacionada:** DEC-010.  
**Fonte:** SRC-005, proposta de recursos de combate visível no Lote 2.

`HPmax = Hb + cv × VIT`

| Campo | Definição |
|---|---|
| Objetivo | Modelo proposto para vida máxima por vitalidade |
| Variáveis | `Hb`: vida-base; `cv`: coeficiente; `VIT`: vitalidade |
| Limitação | Coeficientes e valores não foram aprovados |

## FML-025 — Energia máxima

**Estado:** EXPERIMENTAL.  
**Decisão relacionada:** DEC-010.  
**Fonte:** SRC-005, proposta de recursos de combate visível no Lote 2.

`EPmax = Eb + ci × INT`

| Campo | Definição |
|---|---|
| Objetivo | Modelo proposto para energia máxima por inteligência |
| Variáveis | `Eb`: energia-base; `ci`: coeficiente; `INT`: inteligência |
| Limitação | Coeficientes e valores não foram aprovados |

## FML-026 — Vigor máximo

**Estado:** EXPERIMENTAL.  
**Decisão relacionada:** DEC-010.  
**Fonte:** SRC-005, proposta de recursos de combate visível no Lote 2.

`SPmax = Sb + cf × STR + cv × VIT`

| Campo | Definição |
|---|---|
| Objetivo | Modelo proposto para vigor físico por força e vitalidade |
| Variáveis | `Sb`: vigor-base; `cf` e `cv`: coeficientes; `STR`: força; `VIT`: vitalidade |
| Limitação | DEC-010 aprova a opção clássica HP/EP/IP; SP continua fora do núcleo escolhido e a expressão permanece preservada apenas como proposta |

## FML-027 — Regeneração por atributo

**Estado:** EXPERIMENTAL.  
**Decisão relacionada:** DEC-010.  
**Fonte:** SRC-005, proposta de recursos de combate visível no Lote 2.

`R(A) = Rb + Rbonus × A / (A + K)`

| Campo | Definição |
|---|---|
| Objetivo | Modelo de regeneração com bônus de retorno decrescente |
| Variáveis | `Rb`: regeneração-base; `Rbonus`: bônus; `A`: atributo; `K`: escala |
| Limitação | O laboratório exibido era simplificado e não incluía poções, interrupções ou regras finais de combate |

## FML-028 — Consumo efetivo de recurso

**Estado:** EXPERIMENTAL.  
**Decisão relacionada:** DEC-010.  
**Fonte:** SRC-005, proposta de recursos de combate visível no Lote 2.

`Cf = Cb × (1 − Cmax × A / (A + Kc))`

| Campo | Definição |
|---|---|
| Objetivo | Modelo de custo efetivo com redução por atributo |
| Variáveis | `Cb`: custo-base; `Cmax`: redução máxima; `A`: atributo; `Kc`: escala |
| Limitação | Não confirma qual atributo, teto, recurso ou habilidade usam a expressão |

## FML-029 — Atualização de insight

**Estado:** EXPERIMENTAL.  
**Decisão relacionada:** DEC-010.  
**Fonte:** SRC-005, proposta de recursos de combate visível no Lote 2.

`IPnovo = min(IPmax, IPatual + G − C)`

| Campo | Definição |
|---|---|
| Objetivo | Atualização limitada de um recurso especial acumulável |
| Variáveis | `IPmax`: teto; `IPatual`: valor atual; `G`: ganho; `C`: custo |
| Limitação | Regras de ganho, custo, persistência e uso de IP permanecem pendentes |

## FML-030 — Atualização de insight com limites inferior e superior

**Estado:** EXPERIMENTAL.  
**Decisão relacionada:** DEC-010.  
**Fonte:** SRC-005, resposta formal da DEC-010 visível no Lote 3.

`IPnovo = max(0, min(IPmax, IPatual + G − C))`

| Campo | Definição |
|---|---|
| Objetivo | Preservar a variante observada que impede também valores negativos de IP |
| Relação com FML-029 | Correção anexada; não substitui a expressão anteriormente recuperada |
| Limitação | Ganhos, custos, persistência, limites e uso final do recurso não foram aprovados |

## FML-031 — Utilidade de ação de agente

**Estado:** EXPERIMENTAL.  
**Decisão relacionada:** DEC-011.  
**Fonte:** SRC-005, Agent Decision Lab visível no Lote 3.

`U(a) = Σ(i=1..n) wi × fi(a)`

| Campo | Definição |
|---|---|
| Objetivo | Agregar fatores ponderados para ordenar ações candidatas de um agente |
| Variáveis | `wi`: peso do fator `i`; `fi(a)`: avaliação do fator para a ação `a` |
| Limitação | Pesos, normalização, desempate e execução real não foram recuperados |

## FML-032 — Redução relativa de custo de agentes

**Estado:** EXPERIMENTAL.  
**Decisão relacionada:** DEC-011.  
**Fonte:** SRC-005, Agent Performance Lab visível no Lote 3.

`R = 1 − C / (N × c0)`

| Campo | Definição |
|---|---|
| Objetivo | Comparar o custo relativo de uma distribuição de detalhes com o custo hipotético de todos os agentes em nível 0 |
| Variáveis | `C`: custo relativo agregado; `N`: população; `c0`: custo relativo de nível 0 |
| Limitação | Não mede CPU, GPU, memória, rede, FPS ou hardware real |

## FML-033 — Restrição de orçamento de simulação

**Estado:** EXPERIMENTAL.  
**Decisão relacionada:** DEC-011.  
**Fonte:** SRC-005, proposta de Agent Engine no Lote 3.

`Σ(i=0..n) Ni × ci ≤ B`

| Campo | Definição |
|---|---|
| Objetivo | Expressar que a soma de custos por nível de detalhe deve caber em um orçamento conceitual |
| Variáveis | `Ni`: população no nível `i`; `ci`: custo relativo; `B`: orçamento |
| Limitação | Unidade, taxa de atualização e política de degradação não foram aprovadas |

## FML-034 — Quantidade de setores carregados

**Estado:** EXPERIMENTAL.  
**Decisão relacionada:** DEC-012.  
**Fonte:** SRC-005, World Streaming Lab visível no Lote 3.

`N = (2r + 1)^2`

| Campo | Definição |
|---|---|
| Objetivo | Contar uma grade quadrada de setores 2D dentro do raio `r` |
| Limitação | Não representa streaming 3D, obstáculos, prioridade ou carregamento real |

## FML-035 — Área carregada por setores

**Estado:** EXPERIMENTAL.  
**Decisão relacionada:** DEC-012.  
**Fonte:** SRC-005, World Streaming Lab visível no Lote 3.

`A = N × s²`

| Campo | Definição |
|---|---|
| Objetivo | Calcular a área de uma grade de `N` setores quadrados de lado `s` |
| Limitação | Não inclui sobreposição, geometria, altura, ativos nem visibilidade |

## FML-036 — Memória conceitual de setores

**Estado:** EXPERIMENTAL.  
**Decisão relacionada:** DEC-012.  
**Fonte:** SRC-005, proposta de World Engine no Lote 3.

`M = Mb + Σ(i=1..N) mi`

| Campo | Definição |
|---|---|
| Objetivo | Decompor memória conceitual em base e contribuições por setor |
| Limitação | Não há unidade, perfil de ativos ou medição recuperada |

## FML-037 — Razão de poder regional

**Estado:** EXPERIMENTAL.  
**Decisão relacionada:** DEC-012.  
**Fonte:** SRC-005, World Difficulty Lab visível no Lote 3.

`R = P(Linimigo) / P(Ljogador)`

| Campo | Definição |
|---|---|
| Objetivo | Comparar índices de poder de inimigo e jogador por nível |
| Limitação | Não estima vitória, tempo, grupo, habilidade ou dificuldade final |

## FML-038 — Poder de criatura

**Estado:** EXPERIMENTAL.  
**Decisão relacionada:** DEC-013.  
**Fonte:** SRC-005, Creature Balance Lab visível no Lote 3.

`Pe = P(L) × Mc × Md`

| Campo | Definição |
|---|---|
| Objetivo | Escalar poder-base por categoria e dificuldade |
| Variáveis | `Mc`: multiplicador de categoria; `Md`: multiplicador de dificuldade |
| Valores renderizados | Comum `1/1/1`; veterana `1,5/1,15/1,1`; elite `3/1,4/1,3`; mini-chefe `8/1,8/1,5`; chefe `25/2,5/1,8`; chefe mundial `100/3,5/2` para HP/dano/defesa |
| Limitação | Categorias e multiplicadores observados são exemplos, não uma tabela aprovada |

## FML-039 — Recuperação de população de criaturas

**Estado:** EXPERIMENTAL.  
**Decisão relacionada:** DEC-013.  
**Fonte:** SRC-005, Ecossystem Lab visível no Lote 3.

`N(t+1) = clamp(Nt + Gt − Dt, 0, K)`

| Campo | Definição |
|---|---|
| Objetivo | Atualizar população conceitual sob ganho, mortes e capacidade máxima |
| Limitação | Não modela migração, reprodução, ecologia ou dados de servidor |

## FML-040 — XP de criatura

**Estado:** EXPERIMENTAL.  
**Decisão relacionada:** DEC-013.  
**Fonte:** SRC-005, proposta de balanceamento de criaturas no Lote 3.

`XPe = XPb(L) × Mc × Md × Fp`

| Campo | Definição |
|---|---|
| Objetivo | Modelar XP-base por nível, categoria, dificuldade e fator de participação |
| Limitação | Nenhuma curva, fator ou regra anti-exploração foi aprovada |

## FML-041 — HP de criatura

**Estado:** EXPERIMENTAL.  
**Decisão relacionada:** DEC-013.  
**Fonte:** SRC-005, Creature Balance Lab visível no Lote 3.

`HPe = 10 × P(L) × MHP × Md`

| Campo | Definição |
|---|---|
| Objetivo | Derivar vida conceitual de poder, categoria e dificuldade |
| Limitação | O fator `10` e multiplicadores são demonstrativos |

## FML-042 — Dano de criatura

**Estado:** EXPERIMENTAL.  
**Decisão relacionada:** DEC-013.  
**Fonte:** SRC-005, Creature Balance Lab visível no Lote 3.

`De = 0,5 × P(L) × MD × Md`

| Campo | Definição |
|---|---|
| Objetivo | Derivar dano conceitual por nível, categoria e dificuldade |
| Limitação | Não incorpora acerto, defesa, grupo, fases ou rotação de habilidades |

## FML-043 — Defesa de criatura

**Estado:** EXPERIMENTAL.  
**Decisão relacionada:** DEC-013.  
**Fonte:** SRC-005, Creature Balance Lab visível no Lote 3.

`DEFe = 0,4 × P(L) × MDEF × Md`

| Campo | Definição |
|---|---|
| Objetivo | Derivar defesa conceitual por nível, categoria e dificuldade |
| Limitação | Não fixa integração com o modelo de mitigação da DEC-007 |

## FML-044 — Tempo para derrota

**Estado:** EXPERIMENTAL.  
**Decisão relacionada:** DEC-013.  
**Fonte:** SRC-005, Creature Balance Lab visível no Lote 3.

`TTK = HPe / Σ(i=1..n) DPSi × (1 − Ri)`

| Campo | Definição |
|---|---|
| Objetivo | Estimar, de forma simplificada, tempo para derrotar uma criatura |
| Limitação | Depende de DPS sustentado e redução; ignora mortes, mecânicas, movimento e variação de dano |

## FML-045 — Prioridade de missão

**Estado:** EXPERIMENTAL.  
**Decisão relacionada:** DEC-014.  
**Fonte:** SRC-005, Dynamic Quest Lab visível no Lote 3.

`Uq = Σ wi × fi`

| Campo | Definição |
|---|---|
| Objetivo | Agregar sinais do mundo para ordenar contratos/missões |
| Limitação | Sinais, pesos e limiares não foram recuperados como regras de produção |

## FML-046 — XP de missão

**Estado:** EXPERIMENTAL.  
**Decisão relacionada:** DEC-014.  
**Fonte:** SRC-005, Quest Balance Lab visível no Lote 3.

`XPq = XPb(L) × Md × Mt × Fp`

| Campo | Definição |
|---|---|
| Objetivo | Estimar recompensa de XP por nível, dificuldade, tipo e participação |
| Limitação | Curvas, fatores e limites anti-repetição não foram aprovados |

## FML-047 — Moeda de missão

**Estado:** EXPERIMENTAL.  
**Decisão relacionada:** DEC-014.  
**Fonte:** SRC-005, Quest Balance Lab visível no Lote 3.

`Gq = Gb(L) × Md × Mu`

| Campo | Definição |
|---|---|
| Objetivo | Estimar recompensa monetária por nível, dificuldade e urgência |
| Limitação | Não há tabela aprovada de moeda, urgência ou equilíbrio econômico |

## FML-048 — Fator de repetição

**Estado:** EXPERIMENTAL.  
**Decisão relacionada:** DEC-014.  
**Fonte:** SRC-005, proposta de missões no Lote 3.

`Fr(n) = Fmin + (1 − Fmin) / (1 + k × n)`

| Campo | Definição |
|---|---|
| Objetivo | Reduzir conceitualmente retorno de repetições por contagem `n` |
| Limitação | `Fmin`, `k`, janela temporal e regra de reset não foram aprovados |

## FML-049 — XP por hora de missão

**Estado:** EXPERIMENTAL.  
**Decisão relacionada:** DEC-014.  
**Fonte:** SRC-005, Quest Balance Lab visível no Lote 3.

`XPh = 60 × XPq / Tmin`

| Campo | Definição |
|---|---|
| Objetivo | Converter uma recompensa individual em taxa ilustrativa por hora |
| Limitação | Pressupõe repetição estável e ignora filas, falhas, viagem e competição |

## FML-050 — Moeda por hora de missão

**Estado:** EXPERIMENTAL.  
**Decisão relacionada:** DEC-014.  
**Fonte:** SRC-005, Quest Balance Lab visível no Lote 3.

`Gh = 60 × Gq / Tmin`

| Campo | Definição |
|---|---|
| Objetivo | Converter moeda individual em taxa ilustrativa por hora |
| Limitação | Não é previsão econômica nem meta aprovada |

## FML-051 — Preço de mercado por oferta e demanda

**Estado:** EXPERIMENTAL.  
**Decisão relacionada:** DEC-015.  
**Fonte:** SRC-005, Market Balance Lab visível no Lote 3.

`P = Pb × ((D + ε) / (S + ε))^α`

| Campo | Definição |
|---|---|
| Objetivo | Propor preço por oferta, demanda e sensibilidade |
| Limitação | A tela observada mostrou 1.350 no exemplo 1.000/100/150/0,8; a diferença frente à aplicação direta permanece registrada, sem ajuste por inferência |

## FML-052 — Preço limitado

**Estado:** EXPERIMENTAL.  
**Decisão relacionada:** DEC-015.  
**Fonte:** SRC-005, proposta de Economy Engine no Lote 3.

`Pf = clamp(P, Pmin, Pmax)`

| Campo | Definição |
|---|---|
| Objetivo | Restringir preço conceitual a uma faixa configurável |
| Limitação | Os limites e a política de intervenção não foram aprovados |

## FML-053 — Atualização da moeda em circulação

**Estado:** EXPERIMENTAL.  
**Decisão relacionada:** DEC-015.  
**Fonte:** SRC-005, Economy Stability Lab visível no Lote 3.

`M(t+1) = Mt + Ft − St`

| Campo | Definição |
|---|---|
| Objetivo | Atualizar moeda por fontes e sumidouros em uma etapa |
| Limitação | Não inclui velocidade da moeda, estoque, contas, fraude ou regras finais de emissão |

## FML-054 — Crescimento monetário relativo

**Estado:** EXPERIMENTAL.  
**Decisão relacionada:** DEC-015.  
**Fonte:** SRC-005, proposta de estabilidade no Lote 3.

`gt = (Ft − St) / Mt`

| Campo | Definição |
|---|---|
| Objetivo | Expressar a variação líquida em relação à moeda corrente |
| Limitação | `Mt = 0` é inválido; nenhuma meta de crescimento foi aprovada |

## FML-055 — Inflação por índice de preços

**Estado:** EXPERIMENTAL.  
**Decisão relacionada:** DEC-015.  
**Fonte:** SRC-005, proposta de estabilidade no Lote 3.

`πt = (It − I(t−1)) / I(t−1)`

| Campo | Definição |
|---|---|
| Objetivo | Calcular variação relativa de um índice de preços |
| Limitação | Não existe cesta, frequência, método estatístico ou gatilho recuperado |

## FML-056 — Benefício de negociação

**Estado:** EXPERIMENTAL.  
**Decisão relacionada:** DEC-015.  
**Fonte:** SRC-005, Trade Negotiation Lab visível no Lote 3.

`B(I) = Bmax × I / (I + K)`

| Campo | Definição |
|---|---|
| Objetivo | Modelar benefício com retorno decrescente por atributo/competência `I` |
| Limitação | Fonte exata de `I`, teto e escala não foram aprovados |

## FML-057 — Preço de compra negociado

**Estado:** EXPERIMENTAL.  
**Decisão relacionada:** DEC-015.  
**Fonte:** SRC-005, Trade Negotiation Lab visível no Lote 3.

`Pc = Pm × (1 − B(I))`

| Campo | Definição |
|---|---|
| Objetivo | Aplicar benefício conceitual ao preço de mercado de compra |
| Limitação | Não define piso, impostos, reputação, quantidade ou exploração de mercado |

## FML-058 — Utilidade comercial

**Estado:** EXPERIMENTAL.  
**Decisão relacionada:** DEC-015.  
**Fonte:** SRC-005, proposta econômica no Lote 3.

`Uc = E[L] − λR − Co`

| Campo | Definição |
|---|---|
| Objetivo | Comparar valor esperado, risco ponderado e custo de oportunidade |
| Limitação | Modelo de risco, esperança e coeficiente `λ` não foram recuperados |

## FML-059 — Custo de transação

**Estado:** EXPERIMENTAL.  
**Decisão relacionada:** DEC-015.  
**Fonte:** SRC-005, Trade Negotiation Lab visível no Lote 3.

`C = Q × Pc + Ct`

| Campo | Definição |
|---|---|
| Objetivo | Somar aquisição negociada e custo adicional de transação/transporte |
| Limitação | Não define taxas, armazenamento, falhas ou limites de volume |

## FML-060 — Receita de transação

**Estado:** EXPERIMENTAL.  
**Decisão relacionada:** DEC-015.  
**Fonte:** SRC-005, Trade Negotiation Lab visível no Lote 3.

`R = Q × Pv × (1 − T)`

| Campo | Definição |
|---|---|
| Objetivo | Aplicar imposto à receita de venda de quantidade `Q` |
| Limitação | Regra de imposto, preço de venda e liquidez não foram aprovados |

## FML-061 — Lucro de transação

**Estado:** EXPERIMENTAL.  
**Decisão relacionada:** DEC-015.  
**Fonte:** SRC-005, Trade Negotiation Lab visível no Lote 3.

`L = R − C`

| Campo | Definição |
|---|---|
| Objetivo | Diferença simples entre receita e custo |
| Limitação | Não representa lucro real sem regras de preço, imposto, risco e tempo |

## FML-062 — Retorno sobre investimento

**Estado:** EXPERIMENTAL.  
**Decisão relacionada:** DEC-015.  
**Fonte:** SRC-005, Trade Negotiation Lab visível no Lote 3.

`ROI = L / C × 100`

| Campo | Definição |
|---|---|
| Objetivo | Expressar lucro relativo ao custo de uma transação conceitual |
| Limitação | Requer `C > 0`; arredondamentos exibidos no laboratório não foram reconciliados por inferência |

## FML-063 — Experiência profissional parametrizada

**Estado:** EXPERIMENTAL.  
**Decisão relacionada:** DEC-016.  
**Fonte:** SRC-005, resposta formal da DEC-016 visível no Lote 4A.

`XPprof(L) = ap × L^bp`

| Campo | Definição |
|---|---|
| Objetivo | Representar uma curva de experiência independente para uma profissão |
| Variáveis | `L`: nível profissional; `ap`: coeficiente; `bp`: expoente |
| Limitação | Coeficientes, teto, metas temporais e relação com o nível de personagem permanecem pendentes |

## FML-064 — Qualidade ponderada de fabricação

**Estado:** EXPERIMENTAL.  
**Decisão relacionada:** DEC-016.  
**Fonte:** SRC-005, Crafting Balance Lab visível no Lote 4A.

`Q = wpFp + waFa + wmFm + wfFf`

| Campo | Definição |
|---|---|
| Objetivo | Combinar competência profissional, atributos, materiais e ferramentas em uma qualidade ilustrativa |
| Valores renderizados | Pesos máximos mostrados: profissional 45%, materiais 25%, atributos 15%, ferramentas 15% |
| Limitação | Escalas de cada fator, arredondamento e vínculo com raridade não foram aprovados |

## FML-065 — Normalização de pesos de fabricação

**Estado:** EXPERIMENTAL.  
**Decisão relacionada:** DEC-016.  
**Fonte:** SRC-005, Crafting Balance Lab visível no Lote 4A.

`Σ wi = 1`

| Campo | Definição |
|---|---|
| Objetivo | Restringir a soma dos pesos do modelo de qualidade |
| Limitação | Não define os pesos finais nem exige que os fatores usem a mesma escala de produção |

## FML-066 — Custo de fabricação

**Estado:** EXPERIMENTAL.  
**Decisão relacionada:** DEC-016.  
**Fonte:** SRC-005, Profession Profit Lab visível no Lote 4A.

`Cf = Σ(i=1..n) qi × pi + Cs`

| Campo | Definição |
|---|---|
| Objetivo | Somar materiais/quantidades e custo adicional de fabricação |
| Variáveis | `qi`: quantidade do insumo; `pi`: preço; `Cs`: custo complementar |
| Exemplo visível | Dez unidades com 2.500 de materiais e 300 de outros custos por unidade resultavam em 28.000 |
| Limitação | Não inclui disponibilidade, falha, tempo de espera ou todos os custos econômicos |

## FML-067 — Lucro unitário de fabricação

**Estado:** EXPERIMENTAL.  
**Decisão relacionada:** DEC-016.  
**Fonte:** SRC-005, Profession Profit Lab visível no Lote 4A.

`Lu = Pv × (1 − T) − Cf`

| Campo | Definição |
|---|---|
| Objetivo | Estimar lucro unitário após taxa comercial e custo |
| Limitação | Taxa, liquidez, impostos adicionais, riscos e preços finais não foram aprovados |

## FML-068 — Preço de equilíbrio de fabricação

**Estado:** EXPERIMENTAL.  
**Decisão relacionada:** DEC-016.  
**Fonte:** SRC-005, Profession Profit Lab visível no Lote 4A.

`Peq = Cf / (1 − T)`

| Campo | Definição |
|---|---|
| Objetivo | Encontrar preço unitário que cobre custo sob uma taxa `T` |
| Limitação | Requer `T < 1`; não inclui margem, risco, estoque ou demanda |

## FML-069 — Lucro por hora de fabricação

**Estado:** EXPERIMENTAL.  
**Decisão relacionada:** DEC-016.  
**Fonte:** SRC-005, Profession Profit Lab visível no Lote 4A.

`Lh = 60 × Lu / tf`

| Campo | Definição |
|---|---|
| Objetivo | Converter lucro por unidade em taxa teórica por hora |
| Limitação | Pressupõe produção e venda contínuas; não representa rendimento real de mercado |

## FML-070 — Tempo de fabricação com redução limitada

**Estado:** EXPERIMENTAL.  
**Decisão relacionada:** DEC-016.  
**Fonte:** SRC-005, Professional Mastery Lab visível no Lote 4A.

`Tf = Tb × (1 − Rmax × Lp / (Lp + K))`

| Campo | Definição |
|---|---|
| Objetivo | Reduzir tempo-base por nível profissional com retorno decrescente |
| Variáveis | `Tb`: tempo-base; `Rmax`: redução máxima; `Lp`: nível profissional; `K`: escala |
| Exemplo visível | Nível 500, tempo-base 30 min e redução máxima 70% mostravam 19,5 min e 35% de redução |
| Limitação | O valor de `K`, limites operacionais e relação com automação permanecem pendentes |

## FML-071 — Perda limitada de experiência por derrota

**Estado:** EXPERIMENTAL — proposta observada antes da aprovação posterior da DEC-017; a fórmula não foi validada.
**Fonte:** SRC-005, proposta e Defeat Balance Lab visíveis no Lote 4B.

`XPperdida = min(XPatual, p × XPnecessária)`

| Campo | Definição |
|---|---|
| Objetivo | Limitar a perda à experiência do nível atual e a uma fração `p` da experiência necessária |
| Variáveis | `XPatual`: experiência acumulada no nível; `p`: penalidade da atividade; `XPnecessária`: referência do nível atual |
| Limitação | Percentuais, fonte de `XPnecessária` e regra contra regressão são propostas, não parâmetros aprovados |

## FML-072 — Experiência restante após derrota

**Estado:** EXPERIMENTAL — proposta observada antes da aprovação posterior da DEC-017; a fórmula não foi validada.
**Fonte:** SRC-005, proposta e Defeat Balance Lab visíveis no Lote 4B.

`XPnovo = XPatual − XPperdida`

| Campo | Definição |
|---|---|
| Objetivo | Atualizar a experiência corrente depois da penalidade limitada |
| Limitação | Não define progressão de nível, arredondamento ou tratamento de estados especiais |

## FML-073 — Janela de incapacitação por vitalidade

**Estado:** EXPERIMENTAL — proposta observada antes da aprovação posterior da DEC-017; a fórmula não foi validada.
**Fonte:** SRC-005, Incapacitation Lab visível no Lote 4B.

`Ti = Tb × (1 + Bmax × VIT / (VIT + K))`

| Campo | Definição |
|---|---|
| Objetivo | Ampliar a janela de assistência com retorno decrescente por vitalidade |
| Variáveis | `Tb`: tempo-base; `Bmax`: bônus máximo; `VIT`: vitalidade; `K`: escala |
| Limitação | `K`, temporizadores, limites de atividade e comportamento de desconexão não foram recuperados |

## FML-074 — Recuperação de HP

**Estado:** EXPERIMENTAL — proposta observada antes da aprovação posterior da DEC-017; a fórmula não foi validada.
**Fonte:** SRC-005, tabela de recuperação de recursos visível no Lote 4B.

`HPr = HPmax × FHP`

| Campo | Definição |
|---|---|
| Objetivo | Calcular HP restaurado por um fator configurável |
| Limitação | Os fatores mostrados são exemplos de interface, não valores aprovados |

## FML-075 — Recuperação de EP

**Estado:** EXPERIMENTAL — proposta observada antes da aprovação posterior da DEC-017; a fórmula não foi validada.
**Fonte:** SRC-005, tabela de recuperação de recursos visível no Lote 4B.

`EPr = EPmax × FEP`

| Campo | Definição |
|---|---|
| Objetivo | Calcular EP restaurado por um fator configurável |
| Limitação | Não define recuperação de IP, custo, duração ou interação com habilidades |

## FML-076 — Durabilidade após derrota

**Estado:** EXPERIMENTAL — proposta observada antes da aprovação posterior da DEC-017; a fórmula não foi validada.
**Fonte:** SRC-005, proposta e Defeat Balance Lab visíveis no Lote 4B.

`Df = max(0, Da − Dmax × pd)`

| Campo | Definição |
|---|---|
| Objetivo | Impedir durabilidade negativa após aplicar uma penalidade contextual |
| Variáveis | `Da`: durabilidade atual; `Dmax`: durabilidade máxima; `pd`: penalidade de durabilidade |
| Limitação | Perfil de atividade, reparabilidade e unidades de durabilidade permanecem pendentes |

## FML-077 — Custo de reparação

**Estado:** EXPERIMENTAL — proposta observada antes da aprovação posterior da DEC-017; a fórmula não foi validada.
**Fonte:** SRC-005, Equipment Repair Lab visível no Lote 4B.

`Cr = Ve × kr × (Dmax − Da) / Dmax`

| Campo | Definição |
|---|---|
| Objetivo | Vincular o custo de reparação ao valor de referência e ao desgaste relativo |
| Variáveis | `Ve`: valor de referência; `kr`: coeficiente; `Da`: durabilidade atual; `Dmax`: durabilidade máxima |
| Limitação | Desconto profissional, transferência entre jogadores e destino monetário não foram especificados pela fórmula renderizada |

## FML-078 — Utilidade de atividade com risco de derrota

**Estado:** EXPERIMENTAL — proposta observada antes da aprovação posterior da DEC-017; a fórmula não foi validada.
**Fonte:** SRC-005, proposta sobre comportamento de jogadores artificiais visível no Lote 4B.

`Ua = E[R] − Pd × Cd − Ca`

| Campo | Definição |
|---|---|
| Objetivo | Comparar recompensa esperada, risco econômico de derrota e custo de execução |
| Variáveis | `E[R]`: recompensa esperada; `Pd`: probabilidade de derrota; `Cd`: custo da derrota; `Ca`: custo da atividade |
| Limitação | Unidades, estimadores, comportamento de bot e limites de exploração continuam indefinidos |

## FML-079 — Compatibilidade social
**Estado:** EXPERIMENTAL. **Decisão:** DEC-018. **Fonte:** SRC-006.  
`Cij = Σk wkFk(i,j)` — combinação ponderada de fatores sociais; pesos e fatores finais pendentes.

## FML-080 — Normalização social de pesos
**Estado:** EXPERIMENTAL. **Decisão:** DEC-018. **Fonte:** SRC-006.  
`Σk wk = 1` — restringe o conjunto de pesos da compatibilidade social.

## FML-081 — Evolução de relacionamento
**Estado:** EXPERIMENTAL. **Decisão:** DEC-018. **Fonte:** SRC-006.  
`Rf = clamp(Ra + weVe, -100, 100)` — atualiza relacionamento dentro de uma faixa ilustrativa.

## FML-082 — Inatividade social
**Estado:** EXPERIMENTAL. **Decisão:** DEC-018. **Fonte:** SRC-006.  
`R(t) = R0e^(-λt)` — decaimento temporal proposto para relacionamento inativo.

## FML-083 — Experiência de guilda
**Estado:** EXPERIMENTAL. **Decisão:** DEC-018. **Fonte:** SRC-006.  
`XPg(L) = agL^bg` — curva parametrizada de progressão coletiva.

## FML-084 — Experiência por atividade de guilda
**Estado:** EXPERIMENTAL. **Decisão:** DEC-018. **Fonte:** SRC-006.  
`XPga = XPbMdMcFr` — aplica multiplicadores de dificuldade, contexto e recompensa.

## FML-085 — Benefício coletivo limitado
**Estado:** EXPERIMENTAL. **Decisão:** DEC-018. **Fonte:** SRC-006.  
`Bg(L) = Bmax × L / (L + K)` — retorno decrescente para benefício organizacional.

## FML-086 — Tesouraria coletiva
**Estado:** EXPERIMENTAL. **Decisão:** DEC-018. **Fonte:** SRC-006.  
`S(t+1) = St + Rt − Dt` — saldo após receitas e despesas.

## FML-087 — Custo computacional social
**Estado:** EXPERIMENTAL. **Decisão:** DEC-018. **Fonte:** SRC-006.  
`Cs = Ngcg + Σ(i=0..2) Nici` — estimativa proposta de custo por grupos e camadas de interação.

## FML-088 — Recompensa coletiva híbrida
**Estado:** EXPERIMENTAL. **Decisão:** DEC-018. **Fonte:** SRC-006.  
`Ri = RT(α / N + (1 − α) × Ci / ΣCj)` — combina parcela igualitária e contribuição.

## FML-089 — Poder de referência competitivo
**Estado:** EXPERIMENTAL. **Decisão:** DEC-019. **Fonte:** SRC-006.  
`P(L) = 100 + 180 ln(1 + L / 10)` — referência de poder para normalização.

## FML-090 — Normalização competitiva
**Estado:** EXPERIMENTAL. **Decisão:** DEC-019. **Fonte:** SRC-006.  
`Pn = Pref(P / Pref)^β` — controla preservação de diferenças de poder por β.

## FML-091 — Resultado esperado Elo
**Estado:** EXPERIMENTAL. **Decisão:** DEC-019. **Fonte:** SRC-006.  
`EA = 1 / (1 + 10^((RB − RA) / 400))` — expectativa competitiva proposta.

## FML-092 — Atualização competitiva
**Estado:** EXPERIMENTAL. **Decisão:** DEC-019. **Fonte:** SRC-006.  
`R'A = RA + K(SA − EA)` — atualização proposta de classificação.

## FML-093 — Pontuação territorial
**Estado:** EXPERIMENTAL. **Decisão:** DEC-019. **Fonte:** SRC-006.  
`ST = wcC + woO + wdD + wsS` — soma ponderada de critérios territoriais.

## FML-094 — Redefinição sazonal
**Estado:** EXPERIMENTAL. **Decisão:** DEC-019. **Fonte:** SRC-006.  
`Rn = Rb + γ(Ra − Rb)` — aproxima classificação anterior de uma base sazonal.

## FML-095 — Reação de jogadores artificiais
**Estado:** EXPERIMENTAL. **Decisão:** DEC-019. **Fonte:** SRC-006.  
`Tr = Tmin + (Tmax − Tmin)(1 − S)^η` — tempo de reação configurável por situação.

## FML-096 — Modificadores de atividade
**Estado:** EXPERIMENTAL. **Decisão:** DEC-019. **Fonte:** SRC-006.  
`Vf = VbMaMe` — valor-base afetado por modificadores de atividade e edição.

## FML-097 — Bônus de agilidade
**Estado:** EXPERIMENTAL. **Decisão:** DEC-020. **Fonte:** SRC-006.  
`BA = Bmax × AGI / (AGI + K)` — bônus limitado de mobilidade.

## FML-098 — Velocidade efetiva
**Estado:** EXPERIMENTAL. **Decisão:** DEC-020. **Fonte:** SRC-006.  
`Vf = Vb(1 + BA)MtMcMe` — velocidade-base com bônus e modificadores.

## FML-099 — Limite técnico de velocidade
**Estado:** EXPERIMENTAL. **Decisão:** DEC-020. **Fonte:** SRC-006.  
`Vreal = min(Vf, Vlim)` — aplica teto técnico proposto.

## FML-100 — Evolução de montaria
**Estado:** EXPERIMENTAL. **Decisão:** DEC-020. **Fonte:** SRC-006.  
`Bm(L) = Bmax × L / (L + Km)` — retorno decrescente em progressão de transporte.

## FML-101 — Custo de viagem
**Estado:** EXPERIMENTAL. **Decisão:** DEC-020. **Fonte:** SRC-006.  
`Cv = (Cb + kdD)MrMe(1 − Bn)` — custo por distância, risco, edição e negociação.

## FML-102 — Desconto de negociação
**Estado:** EXPERIMENTAL. **Decisão:** DEC-020. **Fonte:** SRC-006.  
`Bn = Bmax × INT / (INT + Kn)` — benefício limitado por inteligência.

## FML-103 — Custo de rota
**Estado:** EXPERIMENTAL. **Decisão:** DEC-020. **Fonte:** SRC-006.  
`Cr = wtTn + wmMn + wrRn + weEn` — combinação ponderada de tempo, moeda, risco e energia.

## FML-104 — Pré-carregamento espacial
**Estado:** EXPERIMENTAL. **Decisão:** DEC-020. **Fonte:** SRC-006.  
`Dp = VTc + Ds` — distância de pré-carregamento proposta para mobilidade.

## FML-105 — Custo relativo restante de planejamento
**Estado:** EXPERIMENTAL. **Governança:** GOV-003. **Fonte:** SRC-007.
`R = Σ ci(1 − ri)` — custo relativo remanescente após reduções hipotéticas. Com `c = [30,25,25,15,5]` e `r = [0,90; 0,70; 0,60; 0,40; 0,20]`, resulta em `33,5` e redução teórica de `66,5%`. Não mede economia real.

## FML-106 — Pontuação de seleção de executor
**Estado:** EXPERIMENTAL. **Decisão:** DEC-029. **Fonte:** SRC-007.
`S = 0,40Q + 0,25A + 0,20E + 0,15C` — combinação de qualidade, disponibilidade, eficiência e compatibilidade, cada uma na escala 0–100. Permissões, orçamento e compatibilidade obrigatória são filtros eliminatórios, não pesos compensáveis.

## FML-107 — Orçamento de RAM de agentes
**Estado:** EXPERIMENTAL. **Decisão:** DEC-029. **Fonte:** SRC-007.
`RAMtotal = RAMbase + RAMvm + RAMmodelo + Nagentes × RAMporAgente` — exemplo: `5 + 4 + 6 + 2 × 1,5 = 18 GB`; capacidade nominal ilustrativa de 24 GB não é benchmark.

## FML-108 — Tamanho completo de atualização
**Estado:** EXPERIMENTAL. **Decisão:** DEC-030. **Fonte:** SRC-007.
`Dfull = S × 1000 MB` — usa unidades decimais e não considera compressão ou overhead.

## FML-109 — Patch, economia e tempo de download
**Estado:** EXPERIMENTAL. **Decisão:** DEC-030. **Fonte:** SRC-007.
`Dpatch = Dfull × p/100`; `economia = 100 − p`; `t = D × 8/v`, com `D` em MB e `v` em Mbps. Exemplo ilustrativo: 10 GB, 2% e 100 Mbps.

## FML-110 — Tempo real de simulação acelerada
**Estado:** EXPERIMENTAL. **Decisão:** DEC-030. **Fonte:** SRC-007.
`Treal = Tvirtual/Fsim` — traduz período virtual por fator hipotético de aceleração.

## FML-111 — Volume de simulação em bot-dias
**Estado:** EXPERIMENTAL. **Decisão:** DEC-030. **Fonte:** SRC-007.
`V = quantidadeDeBots × diasVirtuais` — métrica de volume conceitual, não de desempenho.
