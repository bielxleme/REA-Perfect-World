# LOTE-045-B-R1 — Refinamento da câmera do terreno

**Estado:** `LOCAL_CONSOLIDATED / HUMAN_ACCEPTANCE_RECORDED / VERIFIED_WITH_CAVEATS`
**Base:** `v0.1.64-lot045b` (tag existente, **não movida**), commit `3503476`. Sem push.
**Fonte:** `SRC-058`, autorização do proprietário (18/12/2026), restrita ao refinamento da câmera.

## Aceitação humana registrada

O proprietário **aprovou** o terreno, a movimentação, a gravidade, o salto e as colisões do LOTE-045-B. **Ressalva:** próximo ou colado a paredes e objetos, a câmera se aproxima excessivamente, perde a visão do personagem e recupera a distância ao girar. A aprovação das cinco áreas não é alterada; a ressalva é o objeto deste R1. Nenhum resultado individual de roteiro foi informado além disso.

## Diagnóstico (leitura do código; não de medição em tela)

As imagens citadas na autorização **não estavam disponíveis a este agente** (não há imagens do R1 no repositório nem foram anexadas ao pedido). A causa abaixo vem do código e da geometria, e foi confirmada só pelos testes novos; a confirmação em tela é a nova validação humana.

1. **Esfera de prova maior que a folga do personagem.** O `SpringArm3D` usava `SphereShape3D` de raio 0,35 m, e o personagem encostado numa parede fica a 0,30 m dela (raio físico 0,3 m). O lançamento nascia em penetração: o braço colapsava para quase zero, com a câmera sobre o personagem (aproximação excessiva e perda de visão).
2. **Pivô com atraso.** O pivô (personagem + 0,7 m) é suavizado por `lerp`; a corda entre duas posições válidas pode cortar uma quina e pôr o pivô dentro de um obstáculo.
3. **Distância aplicada de uma vez e fora de passo.** O `hit_length` do `SpringArm3D` é atualizado no passo de física e aplicado integralmente nos dois sentidos: ao girar para fora da parede a câmera "pulava" de volta; ao girar para dentro, um quadro podia usar a medida do quadro anterior.
4. **Máscaras e exclusão do personagem: corretas.** O braço consulta só a camada 2 e só as peças do terreno estão nela; personagem e criaturas não são corpos de colisão, então não há o que excluir.

## Mudança (somente `game/client/terrain.gd` e `terrain_autoplay.gd`; Core, contratos, saves e física inalterados)

- **Esfera de prova de 0,2 m** (menor que o raio do personagem), com folga de 0,08 m: o lançamento nunca nasce em penetração.
- **Consulta direta no quadro atual** (`PhysicsDirectSpaceState3D.cast_motion`, o mesmo recurso nativo de forma esférica) no lugar do nó `SpringArm3D`, que só atualiza no passo de física e sobrescreve a posição da câmera. O resultado vale no mesmo quadro, mesmo num giro rápido. A camada de colisão e as peças do terreno são as mesmas.
- **Pivô varrido** a partir do personagem: o atraso do acompanhamento nunca o leva para dentro de uma quina.
- **Solução geométrica antes de encurtar.** Se o braço normal alcança menos de 85 % do pretendido, a câmera tenta inclinações maiores (+12°, +24° … +60°, até 80°) e usa a primeira livre; se nenhuma for, a de maior alcance. A inclinação sobe depressa (mais ainda quanto mais curto o braço) e volta devagar.
- **Encurtar é imediato; recuperar é suave** (constante de 8 /s, ~0,6 s até o braço inteiro, sem salto de quadro). Com o braço inteiro, o zoom é seguido exatamente como antes.
- **Sem distância mínima e sem desligar colisões.** Num beco sem saída (parede alta a 0,3 m, câmera atrás dela) não há distância que caiba: a câmera vai para cima do personagem (80°) e fica a cerca de 0,7 m, sem atravessar a parede.
- `look_at` passou a usar a direção do braço (com braço em zero, a forma anterior falhava por origem igual ao alvo).
- Rotação, zoom, acompanhamento e entrada: inalterados. Constantes novas em `terrain.gd` (cliente, não regra).

## Testes (perfil Econômico; RAM livre ≈ 5 GiB, acima do piso)

- `--suite terrain` (Godot headless, cenário estático): **276 verificações, 0 divergências** (109 antes; a suíte da câmera foi reescrita em passos fixos de 1/60 s, independentes do FPS): braço não colapsa atrás da parede; sobe; nunca dentro do terreno e sempre à vista em giros de ~9°/quadro encostado em paredes e caixas (menor distância transitória 0,16 m, no giro mais rápido); beco sem saída; recuperação sem salto e em 38–51 quadros; encurta no mesmo quadro; zoom e rotação preservados; previsão = Core em 10.001 ticks (0 divergências).
- `--suite terrain-persistence`: 83 verificações, 0 divergências. `tools/test_terrain.py` (protocolo): 528 verificações; verificação cruzada com o Godot: 8.
- **Não executado:** `CI --reproducible` completa, testes C# e as suítes `movement`/`spatial` (os arquivos que elas exercitam — `main.gd`, `field.gd`, `movement.gd`, `prediction.gd`, Core e contratos — não foram tocados).

## Para testar de novo

Comando em `game/README.md`: encostar em paredes, caixas e na plataforma e girar a câmera (botão direito) por todos os lados; sair de trás de uma parede girando; zoom mínimo e máximo.

## Limites

Com parede alta colada e a câmera atrás dela, a câmera fica muito perto por necessidade geométrica; se isso ainda incomodar, a opção seguinte é esmaecer o personagem sob uma distância mínima, que **não** foi feita aqui. `PROPOSED`, não autorizada.

## Encerramento documental após R2

O parecer humano final considera satisfatórios terreno, gravidade, salto, colisões e movimentação; confirma que a transparência do personagem funciona. A câmera ainda pode se aproximar excessivamente em determinadas geometrias. O proprietário aceita a limitação visual e não autoriza novo refinamento neste momento. Este resultado mantém a ressalva e não apresenta R1 como CI completa: suas verificações são direcionadas, conforme a seção **Testes**.
