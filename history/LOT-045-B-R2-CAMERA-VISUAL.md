# LOTE-045-B-R2 — Refinamento visual da câmera: transparência, nome e posições alternativas

**Estado:** `LOCAL_CONSOLIDATED / HUMAN_ACCEPTANCE_RECORDED / VERIFIED_WITH_CAVEATS`
**Base:** `v0.1.64-lot045b` (tag existente, **não movida**), sobre o R1 (`bfcfdb6`). Sem push.
**Fonte:** `SRC-059`, autorização do proprietário (18/12/2026), restrita a refinamento visual pontual.

## Aceite e observações do proprietário

A elevação automática da câmera (R1) foi **aprovada**. Dois problemas restantes: (1) muito perto de uma parede o próprio personagem ocupa quase toda a tela; (2) na aproximação momentânea de cerca de 0,3 s o nome do personagem fica excessivamente ampliado. Imagens não foram vistas pelo agente; a causa vem do código.

## Causa (código)

1. O corpo do personagem é opaco e fica a poucos decímetros da câmera quando o braço é curto.
2. O nome é um `Label3D` em escala de mundo (`pixel_size` constante): seu tamanho na tela é inversamente proporcional à distância, então cresce sem limite quando a câmera se aproxima.

## Mudança (somente `game/client/terrain.gd` e `terrain_autoplay.gd`; Core, contratos, saves e física inalterados)

- **Transparência progressiva do personagem** (corpo e “nariz”): opaco acima de 3,0 m da câmera, alfa mínimo 0,12 abaixo de 0,8 m, com `smoothstep` e suavização (20 /s). O terreno não é afetado; nada passa a ser visto através de paredes.
- **Nome limitado:** o `pixel_size` encolhe proporcionalmente à distância abaixo de 5 m (o tamanho na tela nunca passa o da distância de referência), com esmaecimento entre 3,2 m e 1,8 m e oculto abaixo disso. Vale para todas as entidades.
- **Posições alternativas seguras antes de encurtar:** além de mais inclinação (R1), a câmera avalia desvios laterais de ±15° e ±30°, ordenados por custo (1 por grau de inclinação extra, 0,8 por grau de desvio). Usa a mais barata com alcance ≥ 85 % do braço; se nenhuma, a de maior alcance. O desvio é temporário e suavizado; o giro do jogador (`yaw`) e, portanto, a direção do movimento, não mudam. Sem distância mínima e sem desligar colisões.
- **Sem oscilação:** o candidato escolhido é mantido enquanto serve (≥ 80 %); voltar a um mais barato exige alcance claramente livre (≥ 93 %) e 0,5 s de permanência; trocar para um melhor exige ganho de 0,25 m (ou o atual não servir).

## Testes (perfil Econômico, RAM livre acima do piso)

- `--suite terrain`: **3.341 verificações, 0 divergências** (276 no R1; a suíte da câmera ganhou os cenários abaixo): nome nunca ampliado na tela nem visível a menos de 1,8 m, em giros de ~9°/quadro encostado em paredes e caixas; personagem transparente no beco sem saída e opaco no campo aberto; parado, nenhuma troca de candidato e variação de distância 0,0000 m em 4 posições × 16 giros; volta lenta de 360° em 4 posições: no máximo 9 trocas por volta e câmera nunca dentro do terreno; recuperação em 40 quadros, sem salto; câmera em campo aberto idêntica à anterior (sem desvio, ângulo e braço normais); previsão = Core em 10.001 ticks.
- `terrain-persistence`: 83 verificações; protocolo `test_terrain.py` 528; verificação cruzada com o Godot 8.
- Correção de teste: uma posição de teste do R2 era inalcançável (a 0,1 m da plataforma, abaixo do raio de 0,3 m); foi trocada. Com o R2, a câmera atrás de uma parede alta a 0,6 m já acha caminho livre por inclinação e desvio, então a recuperação passou a ser testada no beco sem saída.
- **Não executado:** `CI --reproducible`, testes C# e suítes `movement`/`spatial` (arquivos exercitados por elas não foram tocados).

## Aceitação humana final

O proprietário confirmou que a transparência do personagem funciona. Terreno, gravidade, salto, colisões e movimentação permanecem satisfatórios. A câmera ainda se aproxima excessivamente em determinadas geometrias; a limitação visual foi aceita sem novo refinamento autorizado neste momento.

Não foram informadas medições novas ou resultados individuais do roteiro humano. Os resultados desta seção continuam limitados aos testes direcionados listados acima; `CI --reproducible` completa não foi repetida no R2.

## Limites

Constantes de transparência e nome são do cliente (não regra) e estão em `terrain.gd`. O desvio lateral de até 30° é temporário; se incomodar na prática, é a primeira coisa a reduzir. O refinamento futuro da aproximação da câmera fica em `BACKLOG-045B-CAM-001`, prioridade baixa, `PROPOSED / NOT_AUTHORIZED_TO_IMPLEMENT`.
