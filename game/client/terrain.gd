extends "res://field.gd"
# Cliente do terreno (LOTE-045-B, EXPERIMENTAL). Mesmo cliente do espaço contínuo (field.gd) sobre o cenário 0.4.0: o Core
# continua a autoridade, com ticks fixos e inteiros; a tela só prevê a posição do próprio personagem, agora com altura.
# A geometria vem do Core (state.terrain, a mesma do cenário): este script a desenha e a repete na previsão
# (prediction.gd), sem usar a física do Godot para decidir nada. Os corpos de colisão abaixo existem só para a câmera
# (camada própria) não atravessar o terreno; o personagem e as criaturas não são corpos nessa camada, então nada precisa
# ser excluído da consulta.

const TerrainAutoplay := preload("res://terrain_autoplay.gd")
const TERRAIN_LAYER := 2           # camada 2: só a câmera a consulta
const CAMERA_LIFT := 0.7           # a câmera mira o tronco, não os pés
const FOLLOW_Y := 25.0             # suavização visual dos degraus (m/s de constante de tempo inversa)
# Câmera (LOTE-045-B-R1). A esfera de prova é menor que o raio do personagem (0,3 m): encostado numa parede, o pivô nunca
# nasce dentro do obstáculo (com 0,35 m o lançamento já começava em penetração e o braço colapsava sobre o personagem).
const PROBE_RADIUS := 0.2
const PROBE_MARGIN := 0.08         # folga que a câmera mantém do obstáculo
const COMFORT := 0.85              # fração do braço que já basta para o ângulo normal
const LIFTS := [0.0, 12.0, 24.0, 36.0, 48.0, 60.0]   # graus a mais de inclinação tentados, do menor para o maior
const MAX_PITCH := 80.0            # graus; acima disso a câmera ficaria sobre a cabeça do personagem
const PITCH_RISE := 12.0           # 1/s: subir sai do caminho depressa
const PITCH_FALL := 3.5            # 1/s: voltar ao ângulo normal é calmo
const YAWS := [0.0, 15.0, -15.0, 30.0, -30.0]   # graus de desvio lateral tentados (LOTE-045-B-R2); o movimento segue o giro do jogador
const COST_YAW := 0.8              # custo por grau de desvio, em relação a 1 por grau de inclinação extra
const DWELL := 0.5                 # s: tempo mínimo antes de voltar a um ângulo mais barato (evita oscilar)
const FADE_FAR := 3.0              # m: de câmera a personagem, opaco acima disso
const FADE_NEAR := 0.8             # m: transparência mínima abaixo disso
const FADE_MIN := 0.12
const FADE_RATE := 20.0            # 1/s
const TAG_PIXEL := 0.006           # tamanho do nome (m por pixel) à distância normal
const TAG_REF := 5.0               # m: abaixo disso o nome encolhe junto, e não cresce na tela
const TAG_SHOW := 3.2              # m: nome inteiro acima disso
const TAG_HIDE := 1.8              # m: nome oculto abaixo disso
const LENGTH_GROW := 8.0           # 1/s: recuperar a distância; encurtar é imediato, para nunca atravessar

var terrain := {}
var physics := {}
var probe := SphereShape3D.new()
var query := PhysicsShapeQueryParameters3D.new()
var pitch_view := 0.0              # inclinação desenhada (rad) e distância desenhada, suavizadas
var length_view := 0.0
var last_want := 0.0
var camera_report := {}            # último quadro da câmera, para os testes e o diagnóstico
var candidates: Array = []         # {lift (graus), yaw (graus), cost}, do mais barato ao mais caro
var chosen := 0
var dwell := 0.0
var switches := 0                  # trocas de candidato: o teste de oscilação conta
var yaw_view := 0.0                # desvio lateral desenhado (rad)
var hero_alpha := 1.0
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
	if background or paused:
		return
	if event is InputEventKey and event.pressed and not event.echo and event.keycode == jump_key and not broken and not views.is_empty() and not paused:
		command("jump")
		return
	super(event)

func _build_world(width: int, height: int) -> void:
	super(width, height)
	_build_terrain()
	probe.radius = PROBE_RADIUS
	query.shape = probe
	query.collision_mask = TERRAIN_LAYER
	query.collide_with_bodies = true
	query.collide_with_areas = false
	focus_view = Vector3(1.5, CAMERA_LIFT, 1.5)
	candidates.clear()
	for lift in LIFTS:
		for turn in YAWS:
			candidates.append({"lift": lift, "yaw": turn, "cost": lift + COST_YAW * absf(turn)})
	for i in candidates.size():
		candidates[i]["order"] = i
	candidates.sort_custom(func(a, b): return a["cost"] < b["cost"] or (a["cost"] == b["cost"] and a["order"] < b["order"]))
	chosen = 0
	var offset := _camera_offset()
	length_view = offset.length()
	last_want = length_view
	pitch_view = asin(offset.y / length_view)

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

# --- Câmera (LOTE-045-B-R1): acompanha suavemente, gira e dá zoom como antes. Contra obstáculos: ---
# 1. o pivô (personagem + CAMERA_LIFT, suavizado) é varrido a partir do personagem, para o atraso do acompanhamento
#    nunca o levar para dentro de uma quina;
# 2. a esfera de prova varre o braço no quadro atual (consulta direta, sem esperar o passo de física);
# 3. se o braço normal ficar curto, a câmera sobe (mais inclinação) até achar um ângulo livre, em vez de colar no personagem;
# 4. encurtar é imediato (nunca atravessa); recuperar a distância é suave. Sem distância mínima: se nada couber, encurta.

# Distância livre de (from) em (direction) até (length), com a folga; (length) inteiro se nada está no caminho.
func _reach(from: Vector3, direction: Vector3, length: float) -> float:
	if length <= 0.0001:
		return 0.0
	query.transform = Transform3D(Basis.IDENTITY, from)
	query.motion = direction * length
	var found := get_world_3d().direct_space_state.cast_motion(query)
	if found.size() < 2 or found[0] >= 1.0:
		return length
	return maxf(0.0, found[0] * length - PROBE_MARGIN)

# Direção do personagem para a câmera, na inclinação (pitch, rad) e no giro atuais.
func _arm_direction(pitch: float, turn := 0.0) -> Vector3:
	return Vector3(0.0, sin(pitch), cos(pitch)).rotated(Vector3.UP, yaw + turn)

func _candidate_pitch(base: float, c: Dictionary) -> float:
	return maxf(base, minf(base + deg_to_rad(c["lift"]), deg_to_rad(MAX_PITCH)))

func _move_camera(delta: float) -> void:
	zoom_view = lerpf(zoom_view, zoom, minf(1.0, float(_cfg("camera", "zoom_smoothing", 10.0)) * delta))
	var offset := _camera_offset()
	var want := offset.length()
	var base := asin(offset.y / want)
	var focus: Vector3 = views[hero_id]["node"].position + Vector3(0.0, CAMERA_LIFT, 0.0)
	focus_view = focus_view.lerp(focus, minf(1.0, float(_cfg("camera", "follow_smoothing", 8.0)) * delta))
	var lag := focus_view - focus
	var pivot := focus + lag.normalized() * _reach(focus, lag.normalized(), lag.length()) if lag.length() > 0.0001 else focus
	# Posições alternativas seguras, das mais baratas (o ângulo normal) às mais caras (mais inclinação e desvio lateral).
	# Fica no escolhido enquanto ele serve; só volta a um mais barato se este estiver claramente livre por DWELL segundos.
	dwell += delta
	var reaches: Array[float] = []
	var first_ok := -1
	var best_i := 0
	var best_reach := -1.0
	for i in candidates.size():
		var c: Dictionary = candidates[i]
		var r := _reach(pivot, _arm_direction(_candidate_pitch(base, c), deg_to_rad(c["yaw"])), want)
		reaches.append(r)
		if first_ok < 0 and r >= want * COMFORT:
			first_ok = i
		if r > best_reach + 0.01:
			best_i = i
			best_reach = r
	var wanted := first_ok if first_ok >= 0 else best_i
	if wanted != chosen:
		var gain := reaches[wanted] - reaches[chosen]
		var cheaper := wanted < chosen
		var stays := reaches[chosen] >= want * (COMFORT - 0.05)
		if gain > 0.25 or (cheaper and dwell >= DWELL and reaches[wanted] >= want * (COMFORT + 0.08)) or (not cheaper and not stays and gain > 0.05):
			chosen = wanted
			dwell = 0.0
			switches += 1
	var pick: Dictionary = candidates[chosen]
	var best := _candidate_pitch(base, pick)
	var best_turn := deg_to_rad(pick["yaw"])
	# Quanto mais curto o braço no quadro anterior, mais depressa a câmera sobe (um giro rápido não a deixa colada).
	var squeeze := 1.0 - clampf(length_view / want, 0.0, 1.0)
	var rise := 1.0 - exp(-PITCH_RISE * (1.0 + 3.0 * squeeze) * delta)
	var fall := 1.0 - exp(-PITCH_FALL * delta)
	pitch_view = lerpf(pitch_view, best, rise if best > pitch_view else fall)
	yaw_view = lerpf(yaw_view, best_turn, rise if absf(best_turn) > absf(yaw_view) else fall)
	var direction := _arm_direction(pitch_view, yaw_view)
	var reach_now := _reach(pivot, direction, want)
	if reach_now < length_view or length_view >= last_want - 0.02:
		length_view = reach_now   # encurta na hora, ou acompanha o zoom quando estava inteiro
	else:
		length_view = lerpf(length_view, reach_now, 1.0 - exp(-LENGTH_GROW * delta))
	last_want = want
	var at := pivot + direction * length_view
	camera.look_at_from_position(at, at - direction)   # olha na direção do pivô; não degenera com o braço em zero
	camera_report = {"pivot": pivot, "want": want, "reach": reach_now, "length": length_view, "pitch": pitch_view, "base": base, "target": best, "turn": yaw_view, "chosen": chosen}
	_fade_views(at, pivot, delta)
	var target: Variant = entity(hero_id).get("target")
	var marked := entity(target)
	ring.visible = not marked.is_empty() and marked["alive"]
	if ring.visible:
		ring.position = views[target]["node"].position + Vector3(0, 0.05, 0)

# Perto da câmera, o próprio personagem fica transparente (progressivamente) e os nomes encolhem junto com a distância e
# somem: nada disso mostra o que está atrás de uma parede, pois o terreno não é afetado.
func _fade_views(eye: Vector3, pivot: Vector3, delta: float) -> void:
	var near := smoothstep(FADE_NEAR, FADE_FAR, eye.distance_to(pivot))
	hero_alpha = lerpf(hero_alpha, lerpf(FADE_MIN, 1.0, near), 1.0 - exp(-FADE_RATE * delta))
	var hero: Dictionary = views[hero_id]
	_fade(hero["body"].material_override, hero["color"], hero_alpha)
	if hero["pivot"] != null:
		_fade(hero["pivot"].get_child(0).material_override, hero["color"].lightened(0.6), hero_alpha)
	if hero.get("model") != null:   # outro modelo (LOTE-046-A) acompanha a mesma transparência
		hero["model"].set_alpha(hero_alpha)
	for view in views.values():
		var tag: Label3D = view["tag"]
		var d := eye.distance_to(tag.global_position)
		tag.pixel_size = TAG_PIXEL * minf(1.0, d / TAG_REF)
		var shown := smoothstep(TAG_HIDE, TAG_SHOW, d)
		tag.modulate.a = shown
		tag.visible = shown > 0.02

func _fade(material: StandardMaterial3D, color: Color, alpha: float) -> void:
	material.albedo_color = Color(color, alpha)
	material.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA if alpha < 0.999 else BaseMaterial3D.TRANSPARENCY_DISABLED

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
	var best := _creature_at(screen)
	if not best.is_empty():
		command("target", {"target": best})

func _creature_at(screen: Vector2) -> String:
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
	return best

func _update_hud() -> void:
	super()
	var hero := entity(hero_id)
	if not hero.is_empty():
		info.text += "\nAltura: %.2f m · %s" % [float(hero["z"]) / Prediction.UNIT, "no chão" if hero.get("grounded", true) else "no ar"]

func _make_autoplay() -> Node:
	return TerrainAutoplay.new()

func _help_text() -> String:
	return "WASD/setas mover · %s saltar · botão direito+mouse gira · roda zoom\nTab/clique alvo · Espaço atacar (1 por segundo) · 1-3 habilidades · F equipar · G tirar arma · C consumir · R reiniciar · Esc sair\nF5 salvar (Shift+F5 substitui) · F9 carregar · F8 recuperar · F7 migrar save do espaço plano (slot field) · F2 reconectar · P/Pause pausar   [dados sintéticos]" % OS.get_keycode_string(jump_key)
