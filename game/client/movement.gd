extends RefCounted
# LOTE-044 (M01): cadência do movimento contínuo, sem regra de jogo. O Core continua recebendo passos de uma
# célula (move dx,dy) e é a autoridade da posição; aqui só se decide QUANDO pedir o próximo passo.
# Lógica pura (sem nós, sem relógio): o chamador informa o tempo decorrido, o que a torna testável com
# qualquer FPS simulado. Mesma sequência de passos => mesmo resultado do Core, seja qual for o FPS.

const SQRT2 := 1.41421356237

var step_ms := 180.0   # tempo de um passo ortogonal (controls.json)
var charge := 0.0      # tempo acumulado desde o último passo
var fresh := true      # nenhuma tecla ativa: o próximo passo sai na hora (um toque = um passo)

# Direção em células (8 vias) a partir das teclas seguradas e do giro da câmera.
# input: x = direita(+)/esquerda(-), y = trás(+)/frente(-). Teclas opostas se anulam.
static func direction(input: Vector2i, yaw: float) -> Vector2i:
	if input == Vector2i.ZERO:
		return Vector2i.ZERO
	# Gira a entrada pela câmera (mesma rotação aplicada ao deslocamento da câmera) e encaixa em 8 vias.
	var world := Vector3(input.x, 0.0, input.y).rotated(Vector3.UP, yaw)
	var sector := roundi(atan2(world.z, world.x) / (PI / 4.0))
	return Vector2i(roundi(cos(sector * PI / 4.0)), roundi(sin(sector * PI / 4.0)))

# Custo em tempo de um passo: o diagonal custa √2 vezes, para não haver vantagem de velocidade.
func cost(dir: Vector2i) -> float:
	return step_ms * (SQRT2 if dir.x != 0 and dir.y != 0 else 1.0)

func release() -> void:
	charge = 0.0
	fresh = true

# Chamado a cada quadro. Devolve true quando um passo deve ser pedido agora.
# can_send=false (host ocupado, incerto ou indisponível): nada é gerado nem acumulado além de um passo.
func tick(delta: float, dir: Vector2i, can_send: bool) -> bool:
	if dir == Vector2i.ZERO:
		release()
		return false
	var limit := cost(dir)
	if not can_send:
		charge = minf(charge + delta * 1000.0, limit)
		return false
	if fresh:
		fresh = false
		charge = 0.0
		return true
	charge += delta * 1000.0
	if charge >= limit:
		charge = minf(charge - limit, limit * 0.5)  # uma parada longa não gera rajada de passos
		return true
	return false
