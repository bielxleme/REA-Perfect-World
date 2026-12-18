# LOTE-044 — Movimento contínuo e câmera (Frente B)

**Estado:** `HUMAN_ACCEPTANCE_RECORDED / VERIFIED_WITH_CAVEATS`
**Versão:** `v0.1.62-lot044`
**Base:** `v0.1.61-lot043`, commit `dc03f5f85f159460ce9f7e4c3c48fba65312a2c7`.
**Fonte:** `SRC-054`, autorização explícita do proprietário. Primeira evolução jogável da Frente B (DEC-026/027; estratégia do LOTE-043), com conteúdo original/sintético.

## Decisões

- **D44-01 — Grade e Core inalterados.** Core, contratos, `rea.client 0.2.0` e `Rea.ClientHost` não mudaram. O movimento continua em passos de uma célula; a continuidade vem do cliente.
- **D44-02 — Lógica pura e testável** em `game/client/movement.gd`: cadência por tempo decorrido (não por quadro), direção em 8 vias relativa à câmera, passo diagonal com custo √2 vezes o ortogonal (sem vantagem de velocidade), primeiro passo imediato (um toque = um passo), sem rajada após bloqueio.
- **D44-03 — Sem fila.** Só se gera um passo quando o canal está livre (`bridge.idle()`); nada é enfileirado nem reenviado. Passo recusado pelo Core não se repete até a direção mudar.
- **D44-04 — Descarte seguro.** Perda de foco, resultado incerto, requisição descartada, host indisponível e F2 chamam `stop_movement()`.
- **D44-05 — Câmera** em terceira pessoa com seguimento suave, giro pelo botão direito, zoom pela roda com limites; personagem gira para a direção do passo. Tudo em `game/client/controls.json` (`--controls <arquivo>`), separado de `appearance.json`.
- **D44-06 — GOV-005.** Só recursos nativos do Godot; nenhuma dependência nova.

## Evidência (local, perfil Econômico, sem flexibilizar contenção)

- `--suite movement`: 232 verificações, 0 divergências; cadência idêntica de 20 a 240 FPS (56 passos ortogonais e 40 diagonais em 10 s); toque = 1 passo; segurar 800 ms = 5 passos e para ao soltar; D+S diagonal; A+D se anulam; yaw ≈ π/2 pelo botão direito; zoom nos limites; W com yaw π/2 vai para −x; foco perdido limpa as teclas; host `hang@3`: uma requisição em voo, nenhuma recusada, nada reenviado, depois indisponível; passo recusado (`MOVE_OUT_OF_BOUNDS`) não é repetido. Quadros: média 16,7 ms, máximo 20,3 ms.
- `python -B game/tools/ci.py --reproducible`: `PASS`, incluindo `godot-first`, `godot-second`, `godot-robustness` (F5/F8/F9, saves, recuperação, IPC) e o novo `godot-movement`, mais `client-godot-check` (resultado do movimento válido no esquema e reproduzido no Headless).
- `tools/documentation/validate-docs.mjs`: 868 verificações aprovadas.
- Os testes de robustez antigos passaram a usar toques (pressionar e soltar) e Tab para a fila, pois o movimento deixou de inundar o canal; a cobertura anterior foi mantida.

## Limitações

- Movimento ainda em grade (10×10, sem terreno, colisão avançada ou rampas); a suavidade é visual (interpolação).
- A cadência é de 180 ms por passo ortogonal; ajuste fino depende da validação humana.
- Orientação visual é um marcador simples; sem animação ou modelo definitivo.
- Não testado em máquina com tela, gamepad ou taxa de quadros variável real; o teste de FPS usa limite de taxa no próprio cliente.
- Fora do escopo: terreno definitivo, colisão avançada, B6, monetização, multiplayer, Frente A.

## Aceitação humana final registrada

O proprietário confirmou MH01–MH09 e aprovou a fluidez visual resultante do R1. A revalidação reproduzível do R1 passou, e a suíte `movement` registrou **2.399 verificações, 0 divergências**. Esta é evidência de aceite humano e de execução previamente realizada; esta consolidação não reexecuta a CI.

Permanece uma ressalva explícita: a alternância rápida entre direções WASD ainda é percebida como um pouco lenta. Portanto, a responsividade estrutural **não** é declarada plenamente resolvida.

## Roteiro curto de validação humana (histórico concluído)

1. Abrir o jogo com o comando de `game/README.md` (perfil Econômico).
2. Segurar **D**: o herói anda de forma contínua; soltar: para na célula atual.
3. Tocar **W** uma vez: exatamente um passo. Segurar **W+D**: anda na diagonal, sem ficar mais rápido.
4. Segurar o botão direito e arrastar: a câmera gira; **W** passa a ir para a nova "frente".
5. Roda do mouse: aproxima e afasta, parando nos limites.
6. Trocar de janela (Alt+Tab) segurando uma tecla: o herói para.
7. Conferir que Tab/clique (alvo), Espaço (ataque), F5/F9/F8 e Esc continuam funcionando.
8. Registrar a impressão (cadência, câmera, conforto) como aceite ou ajustes em `client/controls.json`.

O roteiro acima foi concluído nas etapas MH01–MH09; não constitui autorização para nova alteração funcional.

## Continuidade aprovada: LOTE-045

`LOTE-045` fica registrado como `PLANNED / NOT_AUTHORIZED_TO_IMPLEMENT`, destinado a tratar a responsividade estrutural sem reabrir o aceite do LOTE-044. O escopo aprovado é dividido em:

1. **A — Movimentação espacial livre.**
2. **B — Terreno, gravidade e colisões.**
3. **C — Primeiro cenário experimental original.**

As três frentes exigem autorização própria de implementação. O LOTE-044/R1 não antecipa terreno, colisões, cenário, B6, monetização, multiplayer, Frente A ou gates.

## Preservações

DEC-024–027, GOV-004/005, `GATE-001/002/003`, B6, monetização `REQ-MON-001..014`, fórmulas, contratos e estados de evidência permanecem inalterados. Sem push.
