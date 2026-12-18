# LOTE-045-A — Movimentação espacial livre (Frente B)

**Estado:** `LOCAL_CONSOLIDATED / HUMAN_ACCEPTANCE_RECORDED / AUTOMATED_VALIDATION_PASSED`
**Versão:** `v0.1.63-lot045a`
**Base:** `v0.1.62-lot044`, commit `dbfc312e15d83a23a862d8d98f6d18b3ebf11b4d`.
**Fonte:** `SRC-056`, aprovação explícita das decisões 1–5 com oito ajustes obrigatórios (18/12/2026). Conteúdo original e sintético; nada aqui é dado, regra ou constante do Perfect World.

## Decisões aprovadas

- **D45A-01 — Arquitetura.** Core autoritativo em ticks fixos e sem relógio, avançado só a pedido do cliente; previsão visual apenas da posição do próprio personagem.
- **D45A-02 — Números.** Inteiros de 64 bits: 1 célula = 1 m = 1.000.000 unidades; 30 ticks/s; 256 direções; três eixos (altura sempre 0 neste lote).
- **D45A-03 — Intervalo entre ações** de 30 ticks (1 s) por entidade, imposto pelo Core. `EXPERIMENTAL`.
- **D45A-04 — Alcance euclidiano** de N + 0,5 m. `EXPERIMENTAL`.
- **D45A-05 — Saves.** Migração explícita com backup; segmentos de até 27.000 ticks (15 min).

As fórmulas oficiais não mudaram: o combate continua sendo o do B2 (`Battle`), com as mesmas fórmulas; mudam só a distância e o intervalo.

## Implementação

| Parte | Onde | Resumo |
|---|---|---|
| Movimento | `game/src/Rea.Core/Spatial` | Posição + resto + velocidade × vetor unitário, divididos com arredondamento para −∞; o resto é guardado, então não há deriva e ir e voltar dá o mesmo ponto. Borda a 0,5 m, com deslizamento. Estouro lança exceção. |
| Ordem do tick | `Field` | Comandos na ordem recebida; depois, o movimento de todos. Dirigir, parar, vagar e mirar são livres; atacar, habilidade, equipar e usar esperam o intervalo, sem prender o movimento. |
| Contratos | `game/contracts` | Novos: `rea.scenario 0.3.0`, `rea.result 0.3.0`, `rea.save 0.2.0`, `rea.client 0.3.0`. Os anteriores não foram alterados. |
| Sessão | `SpatialSession`, `SaveCodecV2` | Origem do segmento + comandos + estado; ler um save o reproduz e exige igualdade byte a byte. |
| Migração | `SpatialMigration`, `SaveStore.Migrate` | Grade → centro da célula, em **outro** slot. Valida e reproduz o original pelas regras antigas, copia o banco pela API de backup do SQLite (inclui o WAL), confere a cópia e grava em uma transação. Interface (F7) ou `Rea.SaveTool migrate`. |
| Host | `SpatialHost`, `CreaturePolicy` | `advance` com até 8 ticks e 32 comandos; `from` precisa ser o tick atual, então um pedido repetido é recusado (`OUT_OF_SYNC`). Comando recusado volta em `rejected` sem derrubar o lote. Criaturas decidem a cada 0,5 s, vagam em ciclos de 2 s e atacam no intervalo do Core: cadências independentes, sem perseguição. |
| Cliente | `prediction.gd`, `field.gd`, `field.tscn` | Um pedido em trânsito; no máximo 8 ticks (267 ms) à frente; intenção mais recente por tick; nada é reenviado. O cliente de grade continua em `main.tscn`. |

## GOV-005 — recursos existentes

Nenhuma dependência nova; Godot `4.7.2` padrão, sem Godot .NET.

- **Usados e confirmados em execução:** tick físico do motor (`Engine.physics_ticks_per_second = 30`: medidos 30,0 ticks/s), limite de ticks por quadro (`max_physics_steps_per_frame = 4`: um engasgo de 700 ms gerou 4 ticks, sem rajada), `physics_jitter_fix = 0` e `Engine.get_physics_interpolation_fraction()` para desenhar entre dois ticks.
- **Avaliados e não usados:** a interpolação física automática do motor, porque o cliente existente move os nós em `_process` e a correção visual é própria; `CharacterBody3D` e o motor de física, porque usam ponto flutuante e a autoridade é do Core. Colisão e terreno são assunto do 045-B.
- **SQLite:** API de backup já disponível em `Microsoft.Data.Sqlite`.

## Evidência (local, perfil Econômico, contenção inalterada)

`python -B game/tools/ci.py --reproducible`: `PASS`. Testes C#: 196 + 50 + 53; supervisor 48; validador 13. As suítes anteriores do cliente de grade passaram sem mudança de expectativa.

**Latência, da tecla ao efeito** (32 trocas de direção por linha; em ms). "Visual" não depende do Core; "Core" é a confirmação autoritativa daquele tick.

| IPC simulado | Visual p95 / máx. | Core mediana / p95 / máx. | Pedidos/s |
|---|---|---|---|
| 0 | 33,5 / 33,5 | 33,6 / 50,4 / 50,5 | 17,4 |
| 10 | 33,4 / 33,7 | 50,2 / 66,9 / 67,0 | 17,5 |
| 40 | 33,7 / 33,8 | 83,7 / 117,0 / 117,2 | 16,4 |
| 70 | 33,4 / 33,4 | 133,9 / 183,8 / 200,2 | 11,4 |

| Critério | Resultado |
|---|---|
| Visual p95 ≤ 50 ms e máx. ≤ 67 ms | 33,7 / 33,8 ms no pior caso; com janela e placa de vídeo, 33,7 / 34,0 ms |
| Mesmo resultado de 20 a 240 FPS | Idêntico |
| Velocidade igual nas 256 direções; ida e volta exata | Testado no Core, no cliente e no validador Python |
| Previsão × Core em 10.000 ticks aleatórios | 10.001 ticks, 0 divergências; 5 derrotas do personagem contadas à parte |
| Dois processos e Headless idênticos; validador independente | Byte a byte; 257/257 verificações |
| Perda de foco | Resíduo do Core de 2 a 3 ticks (limite 8), verificado; nada mais é enviado |
| Host travado | No máximo 8 ticks à frente, um pedido, nada reenviado |
| Migração | Vida, XP, itens e alvo iguais; original e cópia intactos; processo encerrado à força em 5 pontos sem perda |
| Contratos, saves e relatórios antigos | Resultados de referência 0.1.0/0.2.0 e SimLab inalterados |
| 15 min sem `TOO_MANY_COMMANDS` | 920 s **simulados** em 1,4 s reais, uma direção nova por tick, virada de segmento incluída; nenhuma sessão real longa |
| Save de segmento quase cheio (14,7 min, pior caso) | 1,81 MiB (limite 4); carregar e concluir a sessão: menos de 1 s |
| Econômico | 291 MiB com janela, 91 MiB sem; quadro p95 de 16,8 ms |
| Alternância rápida de WASD percebida por pessoa | `PENDING` |

## Limitações

- A latência visual é medida da tecla até o quadro em que o personagem desenhado anda ao menos 1 mm na direção pedida. Não inclui teclado, sistema operacional nem monitor, e foi medida a 60 FPS com teclas simuladas.
- A previsão cobre só o movimento. Quando uma criatura derrota o personagem, o Core o para e a tela corrige; esses casos são contados à parte das divergências.
- Ao perder o foco, o Core ainda conclui o pedido em trânsito (no máximo 8 ticks); a tela desliza até essa posição. Com a janela sem foco, o mundo espera.
- Cada save guarda só o segmento atual. A origem dos segmentos seguintes é protegida por SHA-256 e invariantes, não por reprodução desde o início.
- A migração recusa um slot cuja revisão mais nova está estragada: recupere-o antes no cliente de grade (F8, F5). O histórico antigo fica só no save original.
- Altura, terreno, colisão entre corpos, perseguição e cenário novo não fazem parte deste lote (045-B e 045-C, `NOT_AUTHORIZED_TO_IMPLEMENT`).

## Validação humana geral registrada

O proprietário declarou: **“Agora ficou excelente, sem observações adicionais”.** O aceite é geral para o LOTE-045-A e encerra a pendência humana deste lote.

Não foram fornecidos resultados individuais, medições novas ou evidências por item para MA01–MA09. Portanto, este registro não atribui aprovação, valores ou comportamento específico a cada etapa do roteiro; as evidências automatizadas e suas limitações permanecem as já documentadas acima.

## Roteiro de validação humana (histórico concluído)

Abrir como em `game/README.md`. O perfil Econômico encerra o jogo em 900 s; salve (F5) antes.

1. **MA01 — Alternância.** Alterne W/A/S/D o mais rápido que conseguir por 30 s. A direção deve mudar na hora, sem passo atrasado. É a ressalva aberta do LOTE-044.
2. **MA02 — Inversão.** Segure D e, sem soltar, aperte A: inverte na hora. Solte A: volta para a direita.
3. **MA03 — Direção livre.** Segure W e gire a câmera com o botão direito: a trajetória curva de forma contínua, fora da grade. Na diagonal, a velocidade é a mesma.
4. **MA04 — Parada.** Solte as teclas: para em qualquer ponto, sem terminar a célula.
5. **MA05 — Borda.** Ande contra a borda em diagonal: desliza ao longo dela.
6. **MA06 — Foco.** Segure D e use Alt+Tab: para e mostra "Pausado". Ao voltar, continua parado até nova tecla.
7. **MA07 — Combate.** Tab ou clique escolhe o alvo. Espaço perto: ataca e pode andar enquanto espera; apertar de novo em menos de 1 s mostra `NOT_READY`.
8. **MA08 — Saves.** F5, ande, F9: volta ao ponto salvo. Com um save antigo em `quick` e o slot `field` ainda vazio, F7 o converte; o original continua abrindo no cliente de grade.
9. **MA09 — Latência.** Compare os dois números da linha de estado: "resposta visual" e "Core".
10. Registrar a impressão de cada item como aceite ou ajuste, quando houver evidência individual disponível.

## Preservações

Contratos e saves anteriores, fórmulas, DEC-024–027, GOV-004/005, `GATE-001/002/003`, B6, monetização, Frente A e `contained.py` inalterados. Sem push.
