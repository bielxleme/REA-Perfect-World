extends Node3D
# Ir até onde se clica (LOTE055-B, EXPERIMENTAL). Só apresentação e pedidos: o clique vira um ponto do terreno que o Core
# entregou e um comando move-to; quem aceita, traça a rota, anda, encerra e suspende é o Core. Aqui não há busca de caminho.
#
# Cliques seguidos não viram uma fila de buscas: há no máximo um pedido de rota a caminho do Core e, entre dois, um intervalo
# em ticks (movement.click_spacing_ticks); vale o último destino clicado. Uma ordem posterior (ataque, habilidade, coleta,
# salto, cancelar ou tecla de movimento) descarta o que ainda não saiu, para nada antigo passar à frente dela.

const UiWindow := preload("res://ui_window.gd")
const UNIT := 1_000_000
const ORDERS := ["move-to", "resume-travel"]
const REFUSAL_SECONDS := 1.5
const LIFT := 0.08                 # m acima do chão
const GOING := Color(0.35, 0.85, 1.0)
const HELD := Color(1.0, 0.75, 0.2)
const REFUSED := Color(1.0, 0.35, 0.3)
const REASONS := {"DESTINATION_BLOCKED": "destino ocupado ou intransitável", "OUT_OF_RANGE": "destino longe demais",
	"NO_ROUTE": "sem caminho até o destino", "NOTHING_TO_RESUME": "nenhuma viagem suspensa",
	"SEARCH_EXHAUSTED": "busca no limite: caminho não achado (pode existir)",   # LOTE058-B: o Core não provou que não há
	"ROUTE_BUDGET": "muitos pedidos de rota: peça de novo", "ENTITY_DEFEATED": "o personagem está derrotado"}
const SHORT := {"SEARCH_EXHAUSTED": "busca no limite"}   # no X e nos mapas (o minimapa tem 192 px); o texto inteiro vai na mensagem
const NOT_THE_PLACE := ["ROUTE_BUDGET", "ENTITY_DEFEATED"]   # recusas que não são sobre o ponto clicado: sem X nele
const ENDED := {"arrived": "Chegou ao destino", "cancelled": "Viagem cancelada", "unreachable": "Destino inalcançável: viagem encerrada",
	"exhausted": "Viagem encerrada: busca no limite"}

var scene: Node3D                  # region.gd
var spacing := 6
var queued := {}                   # o pedido que ainda não foi entregue ao próximo tick
var sent_tick := -1000             # tick previsto em que saiu o último pedido de rota
var marker: Node3D                 # o destino que o Core confirmou
var marked := {}                   # {x, y, held} do marcador desenhado
var cross: Node3D                  # a última recusa
var rejected := {}                 # {x, y, reason} enquanto o X estiver na tela (o minimapa também o desenha)
var window: UiWindow               # viagem suspensa
var stats := {"clicks": 0, "sent": 0, "refused": 0, "accepted": 0, "arrived": 0, "cancelled": 0, "unreachable": 0, "exhausted": 0,
	"held": 0, "npc": 0, "hud": 0, "crosses": 0}
var _dismissed := false            # a janela da viagem suspensa foi fechada: continuam Y, X e o texto do HUD

func setup(owner_scene: Node3D) -> void:
	scene = owner_scene
	spacing = clampi(int(scene._cfg("movement", "click_spacing_ticks", 6)), 1, 30)

# Outra sessão do Core (carregar, reiniciar, reconectar): nada do que se pediu na anterior vale.
func reset() -> void:
	queued = {}
	sent_tick = -1000
	_dismissed = false
	marked = {}
	rejected = {}
	if marker != null:
		marker.queue_free()
		marker = null
	if cross != null:
		cross.queue_free()
		cross = null
	if window != null:
		window.visible = false

func _allowed() -> bool:
	return scene.travelling and scene.active and not scene.broken and not scene.paused and not scene.background and not scene.restart_pending \
		and not scene.views.is_empty() and scene.entity(scene.hero_id).get("alive", false)

# --- Do clique ao pedido ---

func click(screen: Vector2) -> void:
	if not _allowed() or not bool(scene._cfg("movement", "click_to_move", true)):
		return
	if _over_hud(screen):
		stats["hud"] += 1
		return
	var hit: Variant = ground_at(screen)   # LOTE061: personagens e criaturas já foram descartados por region.gd (aim_at)
	if hit == null:
		return
	stats["clicks"] += 1
	go(hit)

func near_hint(npc: String) -> void:
	stats["npc"] += 1
	scene._note("%s: chegue perto e clique no personagem ou aperte %s" % [npc, OS.get_keycode_string(scene.quest_layer.talk_key)])

# LOTE056: um destino escolhido fora da cena 3D (metros do Core), com as mesmas condições do clique no chão.
func order_at(spot: Vector2) -> bool:
	if not _allowed() or not bool(scene._cfg("movement", "click_to_move", true)):
		return false
	stats["clicks"] += 1
	go(Vector3(spot.x, 0.0, spot.y))
	return true

func go(point: Vector3) -> void:
	var world: Dictionary = scene.state["world"]
	go_units(clampi(roundi(point.x * UNIT), 0, int(world["width"]) * UNIT), clampi(roundi(point.z * UNIT), 0, int(world["height"]) * UNIT))

# Em unidades do Core, sem passar por Vector3: a aproximação a um personagem confere o destino pelo valor exato (LOTE061).
func go_units(x: int, y: int) -> void:
	_ask({"type": "move-to", "x": x, "y": y})

func resume() -> void:
	if held() and _allowed():
		_ask({"type": "resume-travel"})

func _ask(order: Dictionary) -> void:
	scene.approach.ordered(order)
	queued = order
	scene.latched = scene._held_input()   # as teclas já seguradas esperam: não cancelam o que se acabou de pedir
	flush()

# Chamado antes de cada tick: entrega o pedido quando não há outro a caminho e o intervalo passou.
func flush() -> void:
	if queued.is_empty() or _in_core() or scene.predictor.tick - sent_tick < spacing or not _allowed():
		return
	var extra := queued.duplicate()
	extra.erase("type")
	if scene.command(queued["type"], extra):
		sent_tick = scene.predictor.tick
		stats["sent"] += 1
		queued = {}

# Há um destino esperando a resposta do Core (ou a vez de sair).
func pending() -> bool:
	return not queued.is_empty() or _in_core()

func _in_core() -> bool:
	var travel := func(c: Dictionary) -> bool: return c["type"] in ORDERS
	return scene.actions.any(travel) or scene.sent_commands.any(travel) \
		or scene.predictor.unsent.any(func(entry: Dictionary) -> bool: return entry["commands"].any(travel))

func supersede() -> void:
	queued = {}

# --- Terreno ---

# O primeiro ponto do terreno do Core que o raio da câmera atravessa (topo ou lado de uma superfície, ou o piso do mundo);
# null se o clique é no céu. Exato e sem física do Godot: a altura de cada superfície é linear ao longo do eixo dela.
func ground_at(screen: Vector2) -> Variant:
	var from: Vector3 = scene.camera.project_ray_origin(screen)
	var way: Vector3 = scene.camera.project_ray_normal(screen)
	var best := INF
	var floor_at := float(scene.terrain["base"]) / UNIT
	if way.y < -0.000001:
		best = (floor_at - from.y) / way.y
	for s in scene.terrain["surfaces"]:
		var near := 0.0
		var far := best
		for side in [[from.x, way.x, float(s["x0"]) / UNIT, float(s["x1"]) / UNIT], [from.z, way.z, float(s["y0"]) / UNIT, float(s["y1"]) / UNIT]]:
			if absf(side[1]) < 0.000001:
				if side[0] < side[2] or side[0] > side[3]:
					far = -1.0
				continue
			var one: float = (side[2] - side[0]) / side[1]
			var two: float = (side[3] - side[0]) / side[1]
			near = maxf(near, minf(one, two))
			far = minf(far, maxf(one, two))
		if far < near or far == INF:
			continue
		var over_near := from.y + way.y * near - _top(s, from + way * near)
		var over_far := from.y + way.y * far - _top(s, from + way * far)
		if over_near <= 0.0:
			best = near
		elif over_far <= 0.0:
			best = near + (far - near) * over_near / (over_near - over_far)
	if best == INF or best < 0.0:
		return null
	return from + way * best

func _top(s: Dictionary, at: Vector3) -> float:
	var low := float(s["h0"]) / UNIT
	if s["axis"] == "none":
		return low
	var start := float(s["x0"] if s["axis"] == "x" else s["y0"]) / UNIT
	var end := float(s["x1"] if s["axis"] == "x" else s["y1"]) / UNIT
	var along := clampf(((at.x if s["axis"] == "x" else at.z) - start) / (end - start), 0.0, 1.0)
	return low + (float(s["h1"]) / UNIT - low) * along

# A altura em que um corpo pousa naquele ponto, a do Core.
func _spot(x: int, y: int) -> Vector3:
	return Vector3(float(x) / UNIT, float(scene.predictor.support(x, y)) / UNIT + LIFT, float(y) / UNIT)

# --- O que o clique não atravessa ---

# Janelas e modais param o clique sozinhos; isto cobre o que é desenhado sem parar o mouse.
func _over_hud(screen: Vector2) -> bool:
	var parts: Array = [scene.target_panel]
	if scene.ability_bar != null:   # só o que está desenhado: a sobra transparente da barra deixa o clique passar (LOTE062)
		parts.append_array(scene.ability_bar.solid_parts() if scene.ability_bar.has_method("solid_parts") else [scene.ability_bar])
	if scene.hud != null:
		parts.append_array(scene.hud.solid_parts())   # estado, alertas e histórico
	for key in scene.bars:
		parts.append(scene.bars[key]["bar"])
	if scene.quest_layer != null:
		parts.append_array([scene.quest_layer.tracker, scene.quest_layer.prompt])
	return parts.any(func(part: Control) -> bool: return part != null and part.is_visible_in_tree() and part.get_global_rect().has_point(screen))

# --- O que o Core respondeu ---

func _road() -> Variant:
	var fighter: Variant = scene.entity(scene.hero_id).get("fighter")
	return fighter.get("travel") if fighter is Dictionary else null

func held() -> bool:
	var road: Variant = _road()
	return road != null and bool(road["held"])

# O marcador segue o estado: aparece com a viagem confirmada, muda com o destino e some com ela.
func apply() -> void:
	var road: Variant = _road()
	var now := {} if road == null else {"x": int(road["x"]), "y": int(road["y"]), "held": bool(road["held"])}
	if now != marked:
		marked = now
		if marker != null:
			marker.queue_free()
			marker = null
		if not now.is_empty():
			marker = _make_marker(now["held"])
			add_child(marker)
			marker.position = _spot(now["x"], now["y"])
			rejected = {}
			if cross != null:
				cross.queue_free()
				cross = null
		if not bool(now.get("held", false)):
			_dismissed = false
	_show_window(bool(now.get("held", false)) and not _dismissed)

func event(incoming: Dictionary) -> void:
	if incoming["entity"] != scene.hero_id:
		return
	match incoming["type"]:
		"travelstarted":
			stats["accepted"] += 1
			scene._note("Indo até o destino")
		"travelended":
			stats[incoming["reason"]] += 1
			scene._note(ENDED.get(incoming["reason"], incoming["reason"]))
		"travelheld":
			stats["held"] += 1
			var problem: Variant = incoming.get("problem")
			scene._note("Viagem carregada e suspensa%s" % ("" if problem == null else " (%s)" % REASONS.get(problem, problem)))

# Um pedido de rota recusado: forma própria (um X) e texto no lugar clicado, além da cor. A viagem anterior não muda e nada
# é reenviado sozinho.
func refused(command: Dictionary, code: String) -> void:
	stats["refused"] += 1
	var reason: String = REASONS.get(code, code)
	if command.get("type") != "move-to":
		scene._note("recusado: retomada, " + reason)
		return
	scene._note("recusado: " + reason)
	if code in NOT_THE_PLACE:
		return
	var mark: String = SHORT.get(code, reason)
	if cross != null:
		cross.queue_free()
	cross = Node3D.new()
	cross.name = "Refused"
	for turn in [PI / 4.0, -PI / 4.0]:
		var bar := _part(_box(Vector3(0.9, 0.07, 0.13)), REFUSED)
		bar.rotation.y = turn
		cross.add_child(bar)
	cross.add_child(_label(mark, REFUSED, 0.55))
	add_child(cross)
	cross.position = _spot(int(command["x"]), int(command["y"]))
	rejected = {"x": int(command["x"]), "y": int(command["y"]), "reason": mark}
	stats["crosses"] += 1
	var mine := cross
	var tween := mine.create_tween()
	tween.tween_interval(REFUSAL_SECONDS)
	tween.tween_callback(func() -> void:
		if cross == mine:
			cross = null
			rejected = {}
		mine.queue_free())

func hud_line() -> String:
	var road: Variant = _road()
	if road == null:
		return ""
	var cancel := OS.get_keycode_string(scene.cancel_key)
	if bool(road["held"]):
		return "\nViagem suspensa: %s retoma · %s descarta" % [OS.get_keycode_string(scene.resume_key), cancel]
	return "\nIndo até o destino (%s ou mover cancela)" % cancel

# --- Desenho ---

func _box(size: Vector3) -> BoxMesh:
	var box := BoxMesh.new()
	box.size = size
	return box

func _part(mesh: Mesh, color: Color) -> MeshInstance3D:
	var part := MeshInstance3D.new()
	part.mesh = mesh
	var paint := StandardMaterial3D.new()
	paint.albedo_color = color
	paint.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	part.material_override = paint
	part.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return part

func _label(text: String, color: Color, height: float) -> Label3D:
	var label := Label3D.new()
	label.text = text
	label.modulate = color
	label.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	label.no_depth_test = true
	label.fixed_size = true
	label.pixel_size = 0.0011
	label.font_size = 24
	label.outline_size = 8
	label.add_to_group("world_text")
	label.position.y = height
	return label

# Andando: anel e seta que aponta para baixo. Suspensa: anel, duas barras de pausa e o texto.
func _make_marker(suspended: bool) -> Node3D:
	var node := Node3D.new()
	node.name = "Destination"
	var color := HELD if suspended else GOING
	var ring_mesh := TorusMesh.new()
	ring_mesh.inner_radius = 0.34
	ring_mesh.outer_radius = 0.46
	node.add_child(_part(ring_mesh, color))
	if suspended:
		for side in [-0.13, 0.13]:
			var bar := _part(_box(Vector3(0.1, 0.42, 0.1)), color)
			bar.position = Vector3(side, 0.55, 0)
			node.add_child(bar)
		node.add_child(_label("suspensa", color, 1.0))
	else:
		var tip := CylinderMesh.new()
		tip.top_radius = 0.18
		tip.bottom_radius = 0.0
		tip.height = 0.4
		var arrow := _part(tip, color)
		arrow.position.y = 0.7
		node.add_child(arrow)
	return node

# A confirmação da retomada (NAV-11), numa janela da fundação de interface. Fechar só a esconde: não descarta a viagem.
func _show_window(wanted: bool) -> void:
	if window == null:
		if not wanted:
			return
		window = UiWindow.new()
		window.name = "Travel"
		window.title_label.text = "Viagem suspensa"
		window.placement = scene.hud.above_bar   # acima da barra e à direita das barras do herói (LOTE062)
		window.close_requested.connect(func() -> void:
			_dismissed = true
			window.visible = false)
		var text := Label.new()
		text.text = "Este jogo foi salvo durante uma viagem.\nRetomar o caminho até o destino?"
		window.body.add_child(text)
		var row := HBoxContainer.new()
		window.body.add_child(row)
		for choice in [["Retomar (%s)" % OS.get_keycode_string(scene.resume_key), resume],
				["Descartar (%s)" % OS.get_keycode_string(scene.cancel_key), func() -> void: scene.command("cancel")]]:
			var button := Button.new()
			button.text = choice[0]
			button.focus_mode = Control.FOCUS_NONE
			button.pressed.connect(choice[1])
			row.add_child(button)
		window.visible = false
		scene.windows.add("travel", window)
	if window.visible != wanted:
		window.visible = wanted
