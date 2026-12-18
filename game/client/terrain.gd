extends "res://field.gd"
# Cliente do terreno (LOTE-045-B, EXPERIMENTAL). Mesmo cliente do espaço contínuo (field.gd) sobre o cenário 0.4.0: o Core
# continua a autoridade, com ticks fixos e inteiros; a tela só prevê a posição do próprio personagem, agora com altura.
# A geometria vem do Core (state.terrain, a mesma do cenário): este script a desenha e a repete na previsão
# (prediction.gd), sem usar a física do Godot para decidir nada. Os corpos de colisão abaixo existem só para a câmera
# (SpringArm3D, recurso nativo) não atravessar o terreno.

const TerrainAutoplay := preload("res://terrain_autoplay.gd")
const TERRAIN_LAYER := 2           # camada 2: só a câmera a consulta
const CAMERA_LIFT := 0.7           # a câmera mira o tronco, não os pés
const FOLLOW_Y := 25.0             # suavização visual dos degraus (m/s de constante de tempo inversa)

var terrain := {}
var physics := {}
var arm: SpringArm3D
var jump_key: Key = KEY_E
var focus_view := Vector3.ZERO
var seen_y := 0.0

func _init() -> void:
	default_scenario = "res://terrain-scenario.json"
	slot = "terrain"
	legacy_slot = "field"
	bridge.version = "0.4.0"

func _ready() -> void:
	super()
	jump_key = OS.find_keycode_from_string(str(_cfg("keys", "jump", "E")))

# O JSON do Godot traz números como float; o Core só usa inteiros, e a previsão também.
static func ints(value: Variant) -> Variant:
	if value is Dictionary:
		var copy := {}
		for key in value:
			copy[key] = ints(value[key])
		return copy
	if value is Array:
		return value.map(func(item): return ints(item))
	if value is float:
		return int(value)
	return value

func _on_reply(tag: String, reply: Dictionary, late: bool) -> void:
	if reply["ok"] and reply.has("state"):
		var snapshot: Dictionary = reply["state"]
		if snapshot.has("terrain"):
			terrain = ints(snapshot["terrain"])
			physics = ints(snapshot["physics"])
			predictor.terrain = terrain
			predictor.physics = physics
		predictor.others = _others(snapshot)
	super(tag, reply, late)

# As outras entidades vivas, onde o Core as confirmou. A previsão as trata como paradas até a próxima resposta.
func _others(snapshot: Dictionary) -> Array:
	var list: Array = []
	var skipped := false
	for e in snapshot["entities"]:
		if e["kind"] == "character" and not skipped and (hero_id.is_empty() or e["id"] == hero_id):
			skipped = true
		elif e["alive"]:
			list.append({"x": int(e["x"]), "y": int(e["y"])})
	return list

func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and not event.echo and event.keycode == jump_key and not broken and not views.is_empty() and not paused:
		command("jump")
		return
	super(event)

func _build_world(width: int, height: int) -> void:
	super(width, height)
	_build_terrain()
	arm = SpringArm3D.new()
	arm.collision_mask = TERRAIN_LAYER
	var probe := SphereShape3D.new()
	probe.radius = 0.35
	arm.shape = probe
	arm.margin = 0.05
	add_child(arm)
	remove_child(camera)
	arm.add_child(camera)
	camera.position = Vector3.ZERO
	focus_view = Vector3(1.5, CAMERA_LIFT, 1.5)

# --- Desenho do terreno: a mesma lista de superfícies do Core. x do Core = x, y do Core = z, altura = y do Godot. ---

func _build_terrain() -> void:
	var holder := Node3D.new()
	holder.name = "Terrain"
	add_child(holder)
	var ground := float(terrain["base"]) / Prediction.UNIT
	for s in terrain["surfaces"]:
		var x0 := float(s["x0"]) / Prediction.UNIT
		var x1 := float(s["x1"]) / Prediction.UNIT
		var y0 := float(s["y0"]) / Prediction.UNIT
		var y1 := float(s["y1"]) / Prediction.UNIT
		var low := float(mini(s["h0"], s["h1"])) / Prediction.UNIT
		var high := float(maxi(s["h0"], s["h1"])) / Prediction.UNIT
		var color := _terrain_color(s, high)
		if low > ground:
			_block(holder, Vector3((x0 + x1) / 2.0, (ground + low) / 2.0, (y0 + y1) / 2.0), Vector3(x1 - x0, low - ground, y1 - y0), color)
		if s["axis"] == "none":
			continue
		var length := (x1 - x0) if s["axis"] == "x" else (y1 - y0)
		var width := (y1 - y0) if s["axis"] == "x" else (x1 - x0)
		var wedge := Vector3(length, high - low, width)
		var lean := 1.0 if s["h1"] > s["h0"] else 0.0
		var piece := StaticBody3D.new()
		piece.collision_layer = TERRAIN_LAYER
		piece.collision_mask = 0
		piece.position = Vector3((x0 + x1) / 2.0, low + (high - low) / 2.0, (y0 + y1) / 2.0)
		piece.rotation.y = 0.0 if s["axis"] == "x" else -PI / 2.0
		var prism := PrismMesh.new()
		prism.size = wedge
		prism.left_to_right = lean
		var shown := MeshInstance3D.new()
		shown.mesh = prism
		shown.material_override = _material(color)
		piece.add_child(shown)
		var hull := ConvexPolygonShape3D.new()
		var apex := -length / 2.0 + length * lean
		var points := PackedVector3Array()
		for side in [-width / 2.0, width / 2.0]:
			points.append(Vector3(-length / 2.0, -wedge.y / 2.0, side))
			points.append(Vector3(length / 2.0, -wedge.y / 2.0, side))
			points.append(Vector3(apex, wedge.y / 2.0, side))
		hull.points = points
		var shape := CollisionShape3D.new()
		shape.shape = hull
		piece.add_child(shape)
		holder.add_child(piece)

func _block(holder: Node3D, center: Vector3, size: Vector3, color: Color) -> void:
	var piece := StaticBody3D.new()
	piece.collision_layer = TERRAIN_LAYER
	piece.collision_mask = 0
	piece.position = center
	var box := BoxMesh.new()
	box.size = size
	var shown := MeshInstance3D.new()
	shown.mesh = box
	shown.material_override = _material(color)
	piece.add_child(shown)
	var shape := CollisionShape3D.new()
	var hull := BoxShape3D.new()
	hull.size = size
	shape.shape = hull
	piece.add_child(shape)
	holder.add_child(piece)

# Rampas íngremes demais (que o Core trata como parede) saem avermelhadas; paredes altas, azuladas.
func _terrain_color(s: Dictionary, high: float) -> Color:
	if not predictor.physics.is_empty() and predictor.steep(s):
		return Color(0.62, 0.3, 0.26)
	if high >= 2.5:
		return Color(0.36, 0.4, 0.5)
	return Color(0.42 + 0.07 * high, 0.4 + 0.05 * high, 0.3 + 0.03 * high)

# --- Câmera: acompanha suavemente, gira e dá zoom como antes; o SpringArm3D a puxa para perto se algo ficar no caminho. ---

func _move_camera(delta: float) -> void:
	zoom_view = lerpf(zoom_view, zoom, minf(1.0, float(_cfg("camera", "zoom_smoothing", 10.0)) * delta))
	var offset := _camera_offset()
	var focus: Vector3 = views[hero_id]["node"].position + Vector3(0.0, CAMERA_LIFT, 0.0)
	focus_view = focus_view.lerp(focus, minf(1.0, float(_cfg("camera", "follow_smoothing", 8.0)) * delta))
	arm.spring_length = offset.length()
	arm.look_at_from_position(focus_view, focus_view - offset)
	var target: Variant = entity(hero_id).get("target")
	var marked := entity(target)
	ring.visible = not marked.is_empty() and marked["alive"]
	if ring.visible:
		ring.position = views[target]["node"].position + Vector3(0, 0.05, 0)

# O degrau de até 0,3 m aparece como subida suave, não como salto; no ar, a trajetória é desenhada como é.
func _move_views(delta: float) -> void:
	super(delta)
	if not views.has(hero_id) or predictor.body.is_empty():
		return
	var node: Node3D = views[hero_id]["node"]
	if predictor.body["grounded"] and absf(seen_y - node.position.y) < 0.6:
		seen_y = lerpf(seen_y, node.position.y, 1.0 - exp(-FOLLOW_Y * delta))
		node.position.y = seen_y
	else:
		seen_y = node.position.y

# Escolhe a criatura viva mais próxima do clique, pela posição desenhada (o terreno tem alturas diferentes).
func _pick(screen: Vector2) -> void:
	var best := ""
	var nearest := 70.0
	for e in state["entities"]:
		if e["kind"] != "creature" or not e["alive"]:
			continue
		var at: Vector3 = views[e["id"]]["node"].position + Vector3(0, 0.9, 0)
		if camera.is_position_behind(at):
			continue
		var gap := screen.distance_to(camera.unproject_position(at))
		if gap < nearest:
			nearest = gap
			best = e["id"]
	if not best.is_empty():
		command("target", {"target": best})

func _update_hud() -> void:
	super()
	var hero := entity(hero_id)
	if not hero.is_empty():
		info.text += "\nAltura: %.2f m · %s" % [float(hero["z"]) / Prediction.UNIT, "no chão" if hero.get("grounded", true) else "no ar"]

func _make_autoplay() -> Node:
	return TerrainAutoplay.new()

func _help_text() -> String:
	return "WASD/setas mover · %s saltar · botão direito+mouse gira · roda zoom\nTab/clique alvo · Espaço atacar (1 por segundo) · 1-3 habilidades · F equipar · G tirar arma · C consumir · R reiniciar · Esc sair\nF5 salvar (Shift+F5 substitui) · F9 carregar · F8 recuperar · F7 migrar save do espaço plano (slot field) · F2 reconectar   [dados sintéticos]" % OS.get_keycode_string(jump_key)
