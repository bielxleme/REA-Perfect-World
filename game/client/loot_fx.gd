extends Node3D
# LOTE-048-B-R1 (EXPERIMENTAL): a animação do recolhimento, só apresentação. Nada aqui está no chão: os "fantasmas" não entram na
# lista de drops, não recebem clique e somem sozinhos. O Core já entregou a recompensa quando a animação começa; ela não atrasa,
# não duplica e não toca no movimento nem no combate. Forma e texto originais, sem material de terceiros.

const FLIGHT := 0.45        # s de voo até quem coletou
const HOVER := 0.22         # s parado antes do voo, quando o drop nasceu e foi coletado no mesmo estado
const STAGGER := 0.07       # s entre um item e o seguinte, numa coleta em grupo
const ARC := 0.9            # m de altura do arco
const CHEST := 1.0          # m: onde o item entra no personagem
const TEXT_SECONDS := 1.1
const LIMIT := 24           # animações ao mesmo tempo; além disso o item some sem voar

var stats := {"flights": 0, "hovered": 0, "pops": 0, "texts": 0, "skipped": 0}
var _queued := 0            # quantos voos saíram neste estado, para escalonar

# Um estado novo começa: o próximo grupo volta a sair sem espera.
func begin() -> void:
	_queued = 0

# O drop que acabou de cair cresce até o tamanho normal.
func pop(node: Node3D) -> void:
	stats["pops"] += 1
	node.scale = Vector3.ONE * 0.2
	node.create_tween().tween_property(node, "scale", Vector3.ONE, 0.28).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)

# Um item voa de `from` até o personagem `to` (que pode estar andando). `fresh`: nasceu agora e é mostrado um instante antes.
func fly(mesh: Mesh, paint: Material, from: Vector3, to: Node3D, fresh: bool) -> void:
	if get_child_count() >= LIMIT:
		stats["skipped"] += 1
		return
	stats["flights"] += 1
	var ghost := MeshInstance3D.new()
	ghost.mesh = mesh
	ghost.material_override = paint
	ghost.position = from
	add_child(ghost)
	var delay := STAGGER * _queued
	_queued += 1
	var move := ghost.create_tween()
	if fresh:
		stats["hovered"] += 1
		move.tween_property(ghost, "position", from + Vector3(0, 0.45, 0), HOVER).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_OUT)
		from += Vector3(0, 0.45, 0)
	if delay > 0.0:
		move.tween_interval(delay)
	move.tween_method(_along.bind(ghost, from, to), 0.0, 1.0, FLIGHT).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
	move.tween_callback(ghost.queue_free)

func _along(t: float, ghost: Node3D, from: Vector3, to: Node3D) -> void:
	var end := from if not is_instance_valid(to) else to.position + Vector3(0, CHEST, 0)
	ghost.position = from.lerp(end, t) + Vector3(0, ARC * sin(PI * t) * 0.5, 0)
	ghost.scale = Vector3.ONE * (1.0 - 0.65 * t)
	ghost.rotate_y(0.25)

# O que entrou, subindo acima do personagem.
func say(text: String, color: Color, over: Node3D) -> void:
	if get_child_count() >= LIMIT or not is_instance_valid(over):
		stats["skipped"] += 1
		return
	stats["texts"] += 1
	var label := Label3D.new()
	label.text = text
	label.modulate = color
	label.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	label.no_depth_test = true
	label.fixed_size = true
	label.pixel_size = 0.0011
	label.font_size = 28
	label.outline_size = 9
	label.add_to_group("world_text")
	label.position = over.position + Vector3(0, 2.3 + 0.18 * (_queued % 5), 0)
	add_child(label)
	var rise := label.create_tween()
	rise.tween_property(label, "position", label.position + Vector3(0, 0.6, 0), TEXT_SECONDS)
	rise.parallel().tween_property(label, "modulate:a", 0.0, TEXT_SECONDS * 0.4).set_delay(TEXT_SECONDS * 0.6)
	rise.tween_callback(label.queue_free)

# Save carregado, reinício ou sessão nova: nada do que voava pertence a ela.
func clear() -> void:
	for child in get_children():
		child.free()
	_queued = 0
