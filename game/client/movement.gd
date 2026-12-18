extends RefCounted
# LOTE-044 (M01): cadência do movimento contínuo, sem regra de jogo. O Core continua recebendo passos de uma
# célula (move dx,dy) e é a autoridade da posição; aqui só se decide QUANDO pedir o próximo passo.
# Lógica pura (sem nós, sem relógio): o chamador informa o tempo decorrido, o que a torna testável com
# qualquer FPS simulado. Mesma sequência de passos => mesmo resultado do Core, seja qual for o FPS.
#
# LOTE-044-R1 (fluidez): (1) a velocidade visual deriva da cadência (cells_per_second), sem folga que faça o
# personagem chegar e parar a cada passo; (2) o passo é pedido com antecedência (lead_ms, ~latência medida do
# IPC) para o destino seguinte chegar antes de o anterior ser alcançado; (3) o custo é cobrado no passo enviado
# (dívida de tempo), então trocar de direção não reprecifica nem atrasa o passo seguinte, e a média de passos
# continua sendo 1 por step_ms (diagonal: √2). follow() é o seguidor visual por velocidade em coordenadas livres:
# a célula do Core é só o destino atual, o que prepara terreno/colisão e posições espaciais futuras.

const SQRT2 := 1.41421356237

var step_ms := 180.0     # tempo de um passo ortogonal (controls.json)
var charge := 0.0        # tempo acumulado; negativo = dívida do último passo enviado
var fresh := true        # nenhuma tecla ativa e sem dívida: o próximo passo sai na hora
var latency_ms := 0.0    # média móvel da ida e volta de um passo pelo IPC
var max_lead := 0.35     # fração máxima de um passo que a antecedência pode ocupar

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

# Células por segundo da cadência ortogonal; é a velocidade visual de cruzeiro (e vale em linha reta no diagonal).
func cells_per_second() -> float:
	return 1000.0 / step_ms

# Antecedência do pedido: a latência medida, limitada a uma fração do passo.
func lead_ms() -> float:
	return clampf(latency_ms, 0.0, step_ms * max_lead)

func note_latency(ms: float) -> void:
	latency_ms = ms if latency_ms <= 0.0 else lerpf(latency_ms, ms, 0.25)

# Soltar as teclas não perdoa a dívida: tocar rápido ou alternar direções não vence a cadência.
func release() -> void:
	if charge >= 0.0:
		charge = 0.0
		fresh = true

# Chamado a cada quadro. Devolve true quando um passo deve ser pedido agora.
# can_send=false (host ocupado, incerto ou indisponível): nada é gerado nem acumulado além de meio passo.
func tick(delta: float, dir: Vector2i, can_send: bool) -> bool:
	var ms := delta * 1000.0
	if dir == Vector2i.ZERO:
		if charge < 0.0:
			charge = minf(charge + ms, 0.0)
		release()
		return false
	var limit := cost(dir)
	if fresh:
		if not can_send:
			return false
		fresh = false
		charge = -limit
		return true
	charge = minf(charge + ms, limit * 0.5)  # uma parada longa não gera rajada de passos
	if can_send and charge >= -lead_ms():
		charge -= limit
		return true
	return false

# Seguidor visual por velocidade (coordenadas livres): anda em linha reta até o destino na velocidade de
# cruzeiro e acelera de leve quando o atraso passa de uma célula, sem nunca ultrapassar o destino.
static func follow(position: Vector3, goal: Vector3, cruise: float, delta: float) -> Vector3:
	var gap := position.distance_to(goal)
	var speed := cruise * (1.0 + clampf(gap - 1.0, 0.0, 3.0) * 0.5)
	return position.move_toward(goal, speed * delta)
