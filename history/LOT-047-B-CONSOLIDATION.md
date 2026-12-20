# LOTE-047-B — Sistema de habilidades

**Estado:** `LOCAL_CONSOLIDATED / HUMAN_ACCEPTANCE_RECORDED / VERIFIED_WITH_CAVEATS`
**Base:** `v0.1.69-lot047a` (`fc35867dce3322ccfe494b53d6f737c600e74c6b`). Tag desta entrega: `v0.1.70-lot047b`. Sem push.
**Fonte:** `SRC-066`, autorização do proprietário (19/12/2026).
**Parâmetros, nomes e valores das habilidades:** `EXPERIMENTAL`. Não são balanceamento definitivo.

## Encerramento documental — aceite humano

O proprietário declarou que todas as habilidades estão excelentes e aprovou movimentação, cancelamento e responsividade; evidências visuais foram apresentadas pelo proprietário. O aceite é registrado como `HUMAN_ACCEPTANCE_RECORDED / VERIFIED_WITH_CAVEATS`.

Esse é um parecer geral: não atribui resultados individuais, medições ou observações específicas a `HB01`–`HB14`. A evidência automatizada, as limitações conhecidas e o caráter `EXPERIMENTAL` de parâmetros, nomes e valores permanecem inalterados.

## Escopo e resultado

Uma habilidade é uma entrada de catálogo, não código. O Game Core a executa no mesmo ciclo do ataque (preparação, impacto, recuperação) e aplica efeitos de uma lista fechada de tipos.

- **Regras** (`Rea.Core/Spatial/Abilities.cs`): pedido, execução, área, efeitos temporários e recargas. **Efeitos e modificadores** em `Rea.Core/Rpg/Effects.cs`. Dano, cura, XP e sorteio continuam no `Battle` do B2.
- **Apresentação** (`ability_bar.gd`, `ability_fx.gd`, `ability-looks.json`): barra, gestos e formas, ligados ao catálogo só pelos identificadores `visual` e `animation`.
- **Reaproveitado sem cópia:** ciclo, ordens, aproximação, cancelamento e conferência no impacto do 047-A; navegação, visão e reação das criaturas do 046-C.
- **Contratos novos:** cenário, resultado e protocolo do cliente `0.7.0`; save `0.6.0`; formato do catálogo `0.1.0`. O que é novo só vale nessas versões: os cenários anteriores dão os mesmos resultados, byte a byte, dos arquivos de referência.
- **Vale dos Primeiros Passos:** `region-abilities-scenario.json`, gerado por `make_region.py`, é o padrão de `region.tscn`. Os cenários `0.4.0` a `0.6.0` permanecem e são aceitos com `--scenario`.

## Habilidades do Vale (`EXPERIMENTAL`)

30 ticks = 1 segundo. Potência em porcentagem da fórmula que já existia.

| Tecla | Habilidade | Alvo | Alcance / área | Energia | Conjuração | Recuperação | Recarga | Efeito |
|---|---|---|---|---|---|---|---|---|
| 1 | Golpe potente | inimigo | 1,8 m | 3 | 12 | 12 | 120 | dano 220 |
| 2 | Rajada de energia | inimigo | 9 m | 4 | 36 | 12 | 90 | dano 180 |
| 3 | Onda de impacto | em volta de si | 3,5 m de raio | 5 | 15 | 15 | 240 | dano 130 em cada inimigo |
| 4 | Recuperação | si | — | 5 | 30 | 10 | 300 | cura 400 |
| 5 | Fortificação | si | — | 4 | instantânea | 8 | 600 | +25% de ataque e +200% de defesa por 450 ticks |
| 6 | Enfraquecimento | inimigo | 8 m | 3 | 12 | 10 | 150 | −30% de ataque por 360 ticks, até 2 vezes |
| 7 | Ferida persistente | inimigo | 1,8 m | 4 | 10 | 10 | 90 | dano 40 a cada 30 ticks por 180 ticks, até 3 vezes; requer nível 2 |

O herói começa com as sete aprendidas. As criaturas têm a lista vazia e não usam habilidades.

## Configuração

Cada entrada tem: `id`, `name`, `description`, `level`, `learned` (exige aprendizado), `cost`, `cast`, `recovery`, `cooldown`, `target` (`enemy` ou `self`), `range`, `radius`, `effects` (1 a 4), `animation`, `visual`. Cada entidade tem a lista `abilities` das que aprendeu.

| Efeito | Campos | O que faz |
|---|---|---|
| `damage` | `power` | dano direto; com `radius`, em área |
| `heal` | `power` | cura, até a vida máxima |
| `buff` / `debuff` | `stat` (`attack` ou `defense`), `power`, `duration`, `stacks` | porcentagem sobre o valor já calculado, nunca abaixo de zero |
| `dot` | `power`, `duration`, `period`, `stacks` | dano periódico; a duração é múltipla do período |

Limites: 64 habilidades no catálogo, 16 aprendidas por entidade, 4 efeitos por habilidade, 10 acumulações, modificador até 500%, raio até 15 m, recarga e duração até 27.000 ticks (15 minutos). Tipo ou campo desconhecido é recusado; não há campo que aceite código.

Uma habilidade nova, com combinações que o Vale não usa, foi criada só com dados em um teste (`A_new_ability_is_only_data…`) e em duas entradas do arquivo de referência `abilities-fight`.

## Decisões

1. **Custo e recarga no impacto, uma vez.** Só são cobrados se a habilidade sai. Interrompida ou falha, não custa nada e não entra em recarga. Uma área em volta de si sai mesmo sem ninguém dentro, e cobra.
2. **Uma execução por comando.** O pedido fica pendente até começar; repeti-lo nesse meio-tempo não muda nada, e um pedido diferente o substitui. Pedir de novo a mesma habilidade durante a conjuração é recusado (`NOT_READY`).
3. **Conferência no pedido:** aprendizado, nível, recarga, energia e alvo, nesta ordem. **No impacto** tudo é conferido de novo, e também a vida do alvo, o alcance e a linha de visão. O motivo da falha vai no evento.
4. **Aproximação automática** só para alvo inimigo, com a navegação e a folga do 047-A.
5. **O movimento manual vence:** andar, parar, saltar, `X` ou trocar de alvo interrompe. A recuperação já iniciada termina.
6. **Com uma ordem de ataque em curso,** a habilidade entra entre dois golpes e a ordem continua depois. Ela espera o golpe em andamento, mas não o intervalo entre golpes.
7. **Instantânea** (`cast: 0`): o impacto sai no tick do comando, se nada estiver em andamento.
8. **Área:** quem está dentro do raio e à vista do centro. Obstáculos protegem. Efeitos ruins só atingem inimigos; bons, só o próprio lado.
9. **Renovação:** reaplicar reinicia o prazo inteiro (não soma) e acrescenta uma acumulação até o limite. O próximo pulso do dano periódico não adianta nem atrasa.
10. **Dano periódico:** usa o ataque de quem aplicou no momento da aplicação e a defesa atual da vítima. Pulsa independentemente de distância e visão. O último pulso cai no tick em que o efeito acaba.
11. **Derrota** limpa efeitos e recargas de quem caiu e encerra os danos periódicos que ele aplicou. Quem ressurge volta sem efeitos, e uma conjuração contra a vida anterior falha (`respawned`).
12. **Ordem do tick:** comandos; pulsos, fins de efeito e de recarga; impactos; criaturas; aproximação; movimento.
13. **Debuff e dano periódico provocam** as criaturas como um golpe.
14. **Aprendizado** é estado do personagem e vai no save. Não há comando para aprender: o meio de aquisição fica para um lote futuro, já que pontos de habilidade estão fora do escopo.
15. **Habilidades anteriores** (`skills`, comando `cast`) continuam válidas no protocolo, com o comportamento que tinham. No cenário novo a barra ocupa as teclas `1` a `7`; nos cenários anteriores as teclas `1` a `3` seguem como eram.
16. **Saves:** o `0.6.0` guarda habilidades aprendidas, recargas, conjuração pendente e efeitos. Prazos são ticks do Core; com o jogo fechado, o tempo não passa. Campos incoerentes são recusados.
17. **Migração explícita:** um save `0.5.0` do mesmo cenário vira `0.6.0` por `migrate` (F7), com cópia `pre-abilities`; o original não muda. O relógio recomeça em 0 e os prazos são ajustados. Carregar direto é recusado.

## Cliente

- **Barra:** nome, tecla, custo, recarga em segundos com sombra, motivo quando indisponível (nível, energia, não aprendida) e descrição ao passar o mouse. O aviso é uma leitura do estado; quem aceita ou recusa é o Core.
- **Conjuração e efeitos:** barra de progresso; lista dos efeitos do herói e do alvo, com acumulação e tempo restante; formas persistentes enquanto o efeito existe no Core.
- **Visuais:** sete formas simples, geradas por código. O desenho do impacto só sai quando o Core informa o impacto.
- **Tecla de movimento já segurada ao pedir:** a habilidade é executada e a tecla volta a valer em seguida.
- **Troca:** `bar_script` e `fx_script` em `region.gd` e as entradas de `ability-looks.json` podem ser substituídos sem tocar no Core. Um `visual` desconhecido usa uma forma neutra.

## GOV-005

Avaliação com o que já está no repositório e o conhecimento geral das ferramentas, **sem pesquisa externa, download ou instalação**: addons de habilidades para Godot decidem no cliente, e sistemas equivalentes de outros motores não servem a um Core em C# autoritativo e inteiro. O ciclo de combate do 047-A e o `Battle` cobrem o necessário.

**Decisão:** implementação própria sobre o que existe, sem dependências novas.

## Validação

| Item autorizado | Onde |
|---|---|
| Cada habilidade e combinações | `AbilityTests`, `test_abilities.py`, Godot `abilities` |
| Energia, nível, aprendizado, recarga | `AbilityTests`, cenários `v7-*` recusados, `test_abilities.py` |
| Cancelamento e cobrança única | `AbilityTests`, `test_abilities.py`, Godot `abilities` |
| Obstáculos, alcance e vários alvos | `AbilityTests` |
| Acumulação, renovação e expiração | `AbilityTests`, `test_abilities.py` |
| Derrota e ressurgimento | `AbilityTests`, `test_abilities.py` |
| Persistência | `AbilitySaveTests` (a cada tick de uma luta, campos adulterados, migração), `test_abilities.py` (cinco momentos), Godot `abilities` |
| Regressões | arquivos de referência anteriores sem mudança, todas as suítes anteriores e o Simulation Lab |

O validador independente (`validate_abilities.py`) refaz tudo em Python, sem código C#: dano, cura, energia, XP, modificadores, pulsos, derrotas, recargas e a **lista inteira de eventos**. Ele acusa dez adulterações diferentes do arquivo de referência.

**Defeito encontrado e corrigido:** comparando Core e validador com comandos aleatórios, 2 de 300 sessões divergiram. Um personagem que caía parado e sem ordem guardava as recargas. Depois da correção, 400 sessões de 1.500 ticks (incluindo as duas) não divergiram. Há um teste de regressão, e oito sessões aleatórias ficaram na CI.

## Limitações conhecidas

1. A energia não se regenera: só volta com o tônico, ao subir de nível ou ao reiniciar. Os custos baixos contornam isso; a regra não foi alterada por estar fora do escopo.
2. As fórmulas existentes limitam alguns efeitos. Com o herói inicial, a Recuperação cura 28 de vida no nível 2, e um modificador de ataque muda poucos pontos.
3. As criaturas não usam habilidades.
4. Só o terreno bloqueia a visão, e o dano periódico ignora distância e visão.
5. Não há escudo, atordoamento, lentidão, empurrão nem área no chão. Modificadores valem apenas para ataque e defesa.
6. Não há conjuração em movimento nem fila de habilidades: vale o último pedido.
7. A barra mostra as sete primeiras do catálogo, sem reorganização pelo jogador.
8. O protocolo do cliente não mostra o ataque e a defesa derivados; a barra mostra a porcentagem dos efeitos.
9. Um save anterior ao `0.5.0` precisa passar pelas migrações intermediárias.
10. O Simulation Lab confirma que as fórmulas não mudaram, mas não simula as habilidades novas.
11. Os tempos medidos são desta máquina; sem medição de GPU.
12. Permanecem as limitações do 047-A não citadas aqui.

## Roteiro de aceitação humana

Execução: `godot --path game/client res://region.tscn` (com `REA_DOTNET` definido e a solução compilada, como em `game/README.md`).

| ID | Verificação | Esperado |
|---|---|---|
| HB01 | Observar a barra ao entrar | Sete habilidades com tecla e custo; a 7 mostra “requer nível 2” |
| HB02 | Pressionar `5` | Efeito imediato, esfera dourada, recarga contando e efeitos com tempo na tela |
| HB03 | Escolher o `slime-a` de longe e pressionar `2` | O herói se aproxima, conjura com barra de progresso e a rajada acerta |
| HB04 | Repetir e andar, ou pressionar `X`, durante a conjuração | Interrompe, sem gastar energia nem entrar em recarga |
| HB05 | Clicar nos botões em vez de usar as teclas | Mesmo resultado; o clique não muda o alvo |
| HB06 | Usar `6` e depois `1` | Roxo sobre o alvo e −30% na lista; golpe forte de perto |
| HB07 | Ordenar `Espaço` e usar uma habilidade no meio | Ela entra entre dois golpes e o ataque continua |
| HB08 | Usar `3` perto de um inimigo e atrás de uma rocha | Atinge quem está à vista no anel; a rocha protege |
| HB09 | Sofrer dano e usar `4` | Cura, sem passar da vida máxima |
| HB10 | Derrotar o `slime-a`, subir ao nível 2 e usar `7` no `slime-b` | A 7 é liberada; a ferida causa dano a cada segundo; reaplicar acumula até 3 |
| HB11 | Pedir uma habilidade em recarga ou sem energia | Recusa explicada no registro, sem custo |
| HB12 | Salvar (F5) conjurando ou com efeitos ativos, seguir e carregar (F9) | Volta ao mesmo ponto; custo, dano e tempos iguais |
| HB13 | Com um save do 047-A, pressionar F7 | Migra para o slot `abilities`; o save `combat` permanece |
| HB14 | Avaliação geral | Observações livres sobre ritmo, custos, legibilidade da barra e distinção dos efeitos |

## Pendências

- `BACKLOG-046B-GOLEM-001` — queda do golem em terreno irregular. `PENDING / NOT_AUTHORIZED_TO_IMPLEMENT`.
- `BACKLOG-046B-CORE-COMM-001` — intermitência em `godot-robustness`: reapareceu e foi investigada neste lote. `CAUSE_IDENTIFIED / TEST_CORRECTED`; não houve alteração no funcionamento do jogo (ver abaixo).
- `BACKLOG-045B-CAM-001` — não implementado.
- `BACKLOG-047A-RANGED-VISUAL-001` — origem do feixe e mãos do ataque à distância. `PENDING / NOT_AUTHORIZED_TO_IMPLEMENT`. O tiro `Q` não foi alterado; a Rajada de energia tem gesto e forma próprios, também provisórios.

## Investigação de `godot-robustness`

A primeira CI completa deste lote parou nessa etapa, com 1 divergência em 506: “o Core não respondeu à ação”, na ação 36. O proprietário havia pedido investigação se a falha voltasse.

**Causa: uma corrida no teste, não uma falha de comunicação.** A ação 36 usa a falha simulada `exit-after@2`: o host responde e encerra de propósito. O teste, depois de enviar a tecla, espera o canal ficar `READY`. O canal confere a cada 250 ms se o processo ainda vive. Quando essa conferência cai entre a resposta e a espera do teste, o canal passa direto a `UNAVAILABLE`, que é o comportamento correto, e a espera esgota os 20 s.

**Evidência,** em cópia fora do repositório:

| Cópia do cliente | Resultado |
|---|---|
| Sem mudança | falhou 1 de 3 |
| Conferência do processo a cada quadro | falhou 3 de 3, na mesma ação |
| O mesmo, com um quadro lento | falhou 2 de 2, na mesma ação |
| Teste corrigido | passou 25 de 25 |

**Correção, autorizada pelo proprietário em 19/12/2026 e aplicada:** nessa ação, `_robustness()` em `autoplay.gd` envia o toque e espera diretamente o estado `UNAVAILABLE`, conferindo depois que a resposta anterior ao encerramento foi aplicada. Uma primeira versão, que não soltava a tecla, falhou 1 de 8 e foi descartada. Só o teste mudou; `bridge.gd` e o Core, não. A correção do teste foi aprovada em 25 execuções consecutivas; ela não representa alteração no funcionamento do jogo.

A ocorrência do 046-B tinha a mesma mensagem, na mesma suíte; a ação não foi registrada, e por isso atribuí-la à mesma causa é uma inferência.

## Fechamento da validação

`python -B game/tools/ci.py --reproducible` (SDK 10.0.405, Godot 4.7.2, perfil Econômico): **PASS**, 78 etapas, sem processos remanescentes, com compilação idêntica em dois diretórios e sem avisos.

| Verificação | Resultado | No 047-A |
|---|---|---|
| Testes do Core / Persistência / SimLab | 362 / 90 / 53, sem falhas | 312 / 76 / 53 |
| Validador independente de contratos | 909/909 | 729/729 |
| Testes do validador | 21 | — |
| `test_abilities.py` (novo) | 4.469 | — |
| `test_combat.py` / `test_behaviour.py` | 4.017 / 2.227 | iguais |
| Protocolos cliente / espaço / terreno / região | 1.256 / 855 / 528 / 1.578 | iguais |
| Godot `abilities` (nova) | 103 | — |
| Godot `combat` / `behaviour` | 70 / 56 | iguais |
| Godot `region` / `humanoid` / `creatures` / `region-persistence` | 2.147 / 156 / 327 / 44 | iguais |
| Godot `terrain` / `terrain-persistence` | 3.341 / 83 | iguais |
| Godot `robustness` / `movement` | 506 / 2.399 | — |
| Simulation Lab: ponta a ponta / validador | 72/72 / 644/644 | — |

**Recursos:** menor memória livre 6.563 MiB (piso de 2.048); maior pico de uma etapa 398 MiB (testes contidos). Com 60 criaturas, um pedido de 8 ticks levou 8,9 ms em média, 26,0 ms no percentil 95 e 102,5 ms no máximo.

**Execuções anteriores, sem sucesso:**

1. Parou em `godot-robustness` (ver a investigação acima).
2. Interrompida pelo ambiente por falta de memória na máquina, causada por outro programa.
3. Interrompida de propósito, para aplicar a correção autorizada.
4. Parou em `region-godot-check`: uma função da suíte nova (`_swap`) substituía, por herança, a de mesmo nome da suíte `humanoid`, que ficava com 137 das 156 verificações. Erro deste lote, só no código de teste; renomeada.
5. **PASS.**

**Verificação visual:** uma execução em janela com capturas mostrou barra, conjuração, formas e efeitos funcionando. Ajustes posteriores de tamanho dos botões, texto de ajuda e brilho da conjuração não foram revistos em janela. Isso não substitui o aceite humano.
