# LOTE-046-B — Arquitetura visual de criaturas

**Estado:** `LOCAL_CONSOLIDATED / HUMAN_ACCEPTANCE_RECORDED / VERIFIED_WITH_CAVEATS`
**Base:** `v0.1.66-lot046a` (`d4a30a401579df609609d8921fe7d7d29fa6c3bf`). Tag desta entrega: `v0.1.67-lot046b`. Sem push.
**Fonte:** `SRC-062`, autorização do proprietário (19/12/2026).

## Escopo e resultado

Substituir as formas provisórias das criaturas do Vale dos Primeiros Passos por uma arquitetura visual reutilizável, só de apresentação.

- **Base comum** (`creature_base.gd`): estados repouso, locomoção, ataque, reação ao dano e derrota; transições por pesos suaves; envelopes de ataque e dano; derrota que trava; cor, transparência e realce; pontos de associação; montagem de malhas. **É onde mora toda a lógica de animação.**
- **Três categorias**, que só desenham o corpo e dão a pose dos estados (um teste confirma que nenhuma reescreve `drive`, `trigger`, `state_name`, `set_alpha`, `flash`, `build`, `defeat_done`):
  - **Amorfa** (`creature_amorph.gd`): corpo deformável de volume constante movido por molas — respira, salta e achata ao cair, se projeta no ataque, achata e balança ao levar dano, derrete numa poça ao ser derrotado. Parâmetros `hop` e `stiffness`.
  - **Quadrúpede** (`creature_quadruped.gd`): corpo, pescoço, cabeça, cauda e quatro patas de duas juntas; trote por pares diagonais; bote no ataque; recuo no dano; tomba de lado na derrota; o corpo desce até a pata mais estendida tocar o chão. Parâmetros `leg`, `body`, `head`, `tail`.
  - **Humanoide** (`creature_humanoid.gd`): **compõe o `humanoid.gd` do LOTE-046-A sem alterá-lo** (mesma hierarquia, pontos de associação e locomoção) e acrescenta golpe de cima para baixo, recuo e queda de costas. Parâmetros `head` e `arms`.
- **Variações por configuração** (`client/creature-looks.json`, por id; não é contrato do Core): categoria, escala `[x, y, z]`, paleta e parâmetros de proporção.
- **Integração no Vale** (`region.gd`): `slime-a` e `slime-b` amorfas (verde e azul, tamanhos e saltos diferentes); `golem` humanoide de pedra, maior, com cabeça e braços avantajados. IDs, atributos, recompensas, comportamento, colisões e regras de combate **inalterados**. Nenhuma criatura do Vale é quadrúpede: a categoria fica pronta e testada por configuração.
- **Reação a eventos**: `main.gd` ganhou o gancho `_event` (vazio por padrão). Um evento `damaged` dispara ataque em quem atacou (virando-o para o alvo) e dano em quem foi atingido; `defeated` separa o modelo do nó da criatura, que continua a cair numa peça própria (`Fallen`), some em transparência e é liberado. O nó da criatura continua oculto quando o Core a dá como morta, como antes.
- **Revivida pelo Core** (reiniciar): um modelo novo volta. **Carregada derrotada** (F9): fica fora de cena.
- **Protagonista** continua com o humanoide do 046-A; seleção por clique, marca de seleção, realce e avanço do ataque funcionam com os modelos novos.

## Separação entre apresentação e mecânicas

| Princípio | Como é garantido |
|---|---|
| Animações reagem ao estado e aos eventos autoritativos | Entram só a velocidade visual do nó (que o Core posiciona) e os eventos `damaged`/`defeated` do Core. |
| Nada da animação volta para o Core | Os quatro arquivos de criatura não referenciam ponte, previsão, comandos, estado, entidades ou vistas (o teste lê o código-fonte). Disparar eventos de apresentação e trocar de aparência deixa o estado do Core e da previsão idênticos (conferido por comparação). |
| Nenhuma mecânica nova | Sem percepção, perseguição, patrulha, retorno à origem ou respawn (LOTE-046-C). A derrota visual só encena o que o Core já decidiu. |
| Substituição do modelo | Contrato pequeno documentado em `creature_base.gd`; `set_creature_look` troca a aparência de uma criatura só por configuração; um modelo substituto mínimo (no teste) recebe o mesmo contrato, os eventos, o realce e o avanço do ataque. |

Core, contratos, saves, balanceamento, atributos, fórmulas, cenários anteriores, Toolkit e Frente A **não foram tocados**. `BACKLOG-045B-CAM-001` não foi implementado.

## GOV-005 (reaproveita a pesquisa do LOTE-046-A; nada baixado ou instalado)

Recursos nativos do Godot (malhas primitivas, `Node3D`, molas escritas em GDScript, `Tween`) e a arquitetura do humanoide já existente. Os candidatos externos avaliados no 046-A (Quaternius e KayKit, CC0; Mixamo, não recomendado) continuam sendo apenas candidatos para uma fase de arte, mediante autorização separada de download; nenhum modelo animal ou de criatura externo foi pesquisado ou adotado nesta etapa. **Decisão:** modelos procedurais originais atrás de contrato.

## Procedência dos recursos

Todo o conteúdo é original: formas primitivas do Godot montadas por código, paletas próprias, poses e molas escritas neste repositório. Sem texturas, modelos, animações, fontes ou sons de terceiros; sem binários novos; sem recriar criaturas de outros jogos (“golem” e “slime” são nomes genéricos já presentes no cenário sintético, com formas próprias).

## Validação automatizada (perfil Econômico)

Suíte nova `creatures` (Godot, no Vale): configuração por id; isolamento do código; estados e transições de cada categoria (maior passo entre quadros ≤ 0,6); sola no chão; variações por configuração; 48 criaturas simultâneas (tempo por quadro e triângulos); eventos nas criaturas reais do Vale; troca de aparência e substituto; **luta de verdade contra o Core** (seleção por clique, ataques do herói, reação ao dano, derrota, recompensa, marca de seleção, previsão = Core); **salvar com a criatura derrotada, reiniciar e carregar**; ticks aleatórios contra o Core com as criaturas vestidas. As suítes `humanoid`, `region`, `terrain`, `terrain-persistence` e as anteriores seguem na CI. Números finais no fechamento abaixo.

## Limitações conhecidas

1. Acabamento artístico não definitivo; formas primitivas; sem texturas, olhos animados ou boca.
2. A categoria quadrúpede não aparece em nenhuma criatura do Vale (só por configuração e nos testes).
3. A derrota visual dura cerca de 2,2 s numa peça à parte; se o Core devolve a criatura viva nesse intervalo (reiniciar), o modelo novo aparece enquanto o corpo antigo ainda some.
4. O golem humanoide, ampliado, ultrapassa levemente o raio de colisão do Core nos ombros; é só desenho.
5. O ataque da criatura é encenado quando o Core registra um `damaged` com ela como autora; sem evento, não há animação de ataque (não há mecânica nova de ataque).
6. Criatura parada fica virada para o herói no momento da montagem; depois a orientação vem do movimento e dos eventos.
7. Os tempos de quadro vêm do relógio do motor em modo headless; sem medição de GPU na CI. Capturas locais de revisão não são versionadas.
8. Copas das árvores seguem sem colisão de câmera (`BACKLOG-045B-CAM-001`).

## Aceitação humana final registrada

Após os ajustes do R1, o proprietário declarou: **“Agora sim ficou ótimo.”** O aceite final abrange a arquitetura visual e os refinamentos autorizados, preservando o parecer inicial e os ajustes descritos em **Refinamento R1**.

Não foram fornecidos resultados individuais, novas medições ou evidências específicas para CA01–CA12. Este encerramento não atribui aprovação individual ao roteiro e não transforma as limitações abaixo em itens resolvidos.

## Roteiro de aceitação humana (histórico concluído)

Execução: `godot --path game/client res://region.tscn`.

| ID | Verificação | Esperado |
|---|---|---|
| CA01 | Observar as criaturas paradas | Slimes verde e azul respirando; golem de pedra humanoide |
| CA02 | Ver as criaturas se moverem | Slimes saltam e achatam ao cair; golem anda; viram para onde vão |
| CA03 | Clicar numa criatura (ou Tab) | Seleção funciona e a marca aparece nela |
| CA04 | Atacar uma criatura (Espaço, 1–3) | Ela reage ao dano (achata ou recua); número de dano como antes |
| CA05 | Ser atacado por uma criatura | Ela faz o gesto de ataque (golem levanta o braço; slime se projeta) |
| CA06 | Derrotar uma criatura | Cai (poça ou tomba) e some; a recompensa e o XP chegam como antes |
| CA07 | Reiniciar (R) depois de derrotar | A criatura volta com a aparência normal |
| CA08 | Salvar (F5) com uma criatura derrotada e carregar (F9) | Continua derrotada e fora de cena |
| CA09 | Várias criaturas por perto | Sem queda perceptível de fluidez |
| CA10 | Protagonista e câmera | Humanoide do 046-A inalterado; transparência com a câmera perto |
| CA11 | Abrir `res://terrain.tscn` | Cenário anterior intacto, com as formas antigas |
| CA12 | Avaliação visual | Observações livres do proprietário |

O roteiro permanece como referência do aceite realizado, sem resultados individualizados registrados.

## Fechamento da validação

`python -B game/tools/ci.py --reproducible`: **PASS** (SDK 10.0.405, Godot 4.7.2, perfil Econômico, sem processos remanescentes). Testes do Core, protocolos e validadores independentes sem alteração (contratos 432/432, simlab 72/72 e 644/644).

| Suíte Godot | Verificações |
|---|---|
| `creatures` (nova) | 308 (789 comparações com o Core, 0 divergências; 5 ataques reais derrotam a slime; 48 criaturas simultâneas: ~0,6 ms por quadro, 73.152 triângulos no total) |
| `humanoid` (regressão do 046-A) | 156 |
| `region` | 2.147 |
| `region-persistence` | 44 |
| `terrain` / `terrain-persistence` | 3.341 / 83 |
| `region` protocolo Python | 1.578 |
| `validate-docs.mjs` | 884 |

Orçamentos por categoria: amorfa 1.008, quadrúpede 1.464, humanoide 2.100 triângulos (limite 2.500); maior passo de pose entre quadros a 60 FPS: amorfa 0,22, quadrúpede 0,26, humanoide 0,51 (limite 0,6). Capturas locais de revisão (repouso, locomoção, ataque, dano e derrota das quatro aparências) foram vistas e não são versionadas.

## Refinamento R1 — parecer humano e ajustes (19/12/2026)

**Fonte:** `SRC-063`. **Base:** `75a4523`. **Estado:** `AUTOMATED_VALIDATION_PASSED / HUMAN_ACCEPTANCE_PENDING` para os três ajustes. As seções acima descrevem a entrega original e ficam como registro.

### Parecer humano recebido sobre `75a4523`

| Item | Parecer |
|---|---|
| Movimentação e derrota dos slimes | Aprovadas |
| Ataque dos slimes | Avanço, retorno e alongamento separados; movimento pouco natural |
| Dano nos slimes | Realce vermelho funciona; reação corporal pouco perceptível |
| Movimentação, ataque e reação ao dano do golem | Aprovados |
| Derrota do golem | Parece girar sobre o próprio centro, com as pernas indo para a frente e escorregando |

### Ajustes

1. **Ataque do slime.** A causa era a soma de dois movimentos: o avanço genérico do cliente (`_lunge`, ida e volta em 0,2 s) terminava antes de o corpo esticar. Agora uma única curva move e estica o corpo (encolhe, avança esticando, volta suavemente). Um modelo cuja pose já contém o avanço declara `own_lunge()`, e o cliente não soma o genérico; o golem continua com o avanço de antes.
2. **Dano no slime.** Achatamento e impulso um pouco maiores e um recuo curto. O realce vermelho não mudou.
3. **Derrota do golem.** O modelo inteiro gira para trás sobre os calcanhares, acelerando. O ângulo final considera a inclinação do terreno atrás (lida da altura desenhada, limitada a 0,35) e o tamanho da cabeça, para cabeça e calcanhares apoiarem. O modelo só é levantado se algo entraria no chão.

A queda do golem vale para a categoria humanoide de criatura; o protagonista (`humanoid.gd`) não mudou. A categoria quadrúpede não mudou.

### Testes

- Suíte `creatures`: verificações novas para o auge simultâneo de avanço e alongamento, avanço único com recuperação, medida da reação ao dano, avanço genérico só no golem, e queda do golem no plano e em inclinações +0,14 e −0,12 (pés não deslizam para a frente, cabeça vai para trás, calcanhares apoiados, nada atravessa o chão).
- Capturas laterais quadro a quadro conferidas localmente, não versionadas; mostraram calcanhares suspensos na primeira versão, o que foi corrigido.
- A primeira execução da CI deste refinamento terminou em `BLOCKED` (900 s) por um erro de tipo introduzido em `region.gd`, que impedia o script de carregar; corrigido antes da execução final.

### Fechamento da validação do R1

`python -B game/tools/ci.py --reproducible` (perfil Econômico): **PASS** na terceira execução, com compilação idêntica em dois diretórios. Suítes Godot: `creatures` 327 (antes 308), `humanoid` 156, `region` 2.147, `region-persistence` 44, `terrain` / `terrain-persistence` 3.341 / 83, todas sem divergência; protocolo da região 1.578; contratos 432/432; simlab 72/72 e 644/644.

Execuções anteriores: a primeira, `BLOCKED` pelo erro de tipo descrito acima. A segunda falhou em `godot-robustness` com 1 divergência (“o Core não respondeu à ação”), numa suíte da cena `main.tscn`, sem modelos de criatura; a etapa passou na primeira e na terceira execuções sem mudança de código. Tratada como intermitência, com causa não investigada.

### Limitações

1. Sincronização entre animação e aplicação do dano permanece pendente: o auge do ataque do slime ocorre cerca de 0,25 s depois do número de dano (antes, o avanço chegava em 0,08 s).
2. No plano, o desvio dos tornozelos durante a queda fica em cerca de 0,14 m (o tornozelo gira em torno do calcanhar).
3. O apoio usa a inclinação média atrás do corpo, não o terreno ponto a ponto: em degraus, pedras ou objetos pode haver folga ou interpenetração. Os braços não são ajustados ao terreno.
4. A escala não uniforme do golem deforma levemente o corpo nos ângulos intermediários.
5. Se o golem cair de encosta acima ou contra um obstáculo, o desenho não considera o obstáculo.
6. A falha intermitente de comunicação com o Core em `godot-robustness` permanece `UNVERIFIED / CAUSE_UNKNOWN`: ocorreu uma vez na segunda execução do R1 e não reapareceu na primeira ou terceira, sem mudança de código. Não é declarada resolvida.

## Pendências futuras preservadas

- `BACKLOG-046B-ANIM-001` — sincronização entre animação e aplicação do dano. `PENDING / NOT_AUTHORIZED_TO_IMPLEMENT`.
- `BACKLOG-046B-GOLEM-001` — queda do golem em terreno irregular, degraus e obstáculos. `PENDING / NOT_AUTHORIZED_TO_IMPLEMENT`.
- `BACKLOG-046B-CORE-COMM-001` — investigar a falha intermitente de comunicação com o Core em `godot-robustness`; causa `UNKNOWN`, não resolvida. `UNVERIFIED / NOT_AUTHORIZED_TO_IMPLEMENT`.
