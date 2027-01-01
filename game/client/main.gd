extends Node3D
# Cliente experimental 0.0.1-E. Envia comandos ao Core (via bridge.gd) e desenha o estado devolvido.
# Nenhuma fórmula aqui: vida, energia, XP, nível e proporções chegam prontos.
# A aparência (appearance.json) é só visual e nunca é enviada ao Core.
# LOTE-041-R4: a comunicação não bloqueia o quadro (P04); salvar, carregar e recuperar são pedidos
# ao host, dono da persistência (P05). O cliente nunca abre o banco de saves.

const Bridge := preload("res://bridge.gd")
const Autoplay := preload("res://autoplay.gd")
const Movement := preload("res://movement.gd")
const ObsSession := preload("res://obs_session.gd")   # LOTE062-B: registro local de observabilidade
# Teclas de movimento -> entrada (x direita, y trás), relativa à câmera (LOTE-044). Ajustes em controls.json.
const MOVES := {
	KEY_W: Vector2i(0, -1), KEY_UP: Vector2i(0, -1), KEY_S: Vector2i(0, 1), KEY_DOWN: Vector2i(0, 1),
	KEY_A: Vector2i(-1, 0), KEY_LEFT: Vector2i(-1, 0), KEY_D: Vector2i(1, 0), KEY_RIGHT: Vector2i(1, 0),
}

var options := {}
var state := {}
var views := {}
var hero_id := ""
var last_error := ""
var rejections: Array[String] = []
var broken := false
var bridge := Bridge.new()
var camera: Camera3D
var ring: MeshInstance3D
var bars := {}
var title: Label
var info: Label
var log_label: Label
var messages: Array[String] = []
var appearance := {}
var zoom := 9.0          # alvo do zoom; zoom_view o alcança suavemente
var zoom_view := 9.0
var yaw := 0.0           # giro da câmera em torno do personagem (rad)
var rotating := false
var controls := {}
var mover := Movement.new()
var held := {}           # teclas de movimento seguradas
var tap_input := Vector2i.ZERO
var move_sent_ms := 0   # instante do último passo pedido (mede a latência do IPC)
var tap_pending := false  # toque rápido: um passo mesmo que a tecla seja solta antes do próximo quadro
var blocked := Vector2i.ZERO  # direção recusada pelo Core: não é repetida enquanto a direção não mudar
var last_step := Vector2i.ZERO
var steps := 0           # passos pedidos ao Core pelo movimento contínuo (evidência dos testes)
var status_label: Label
var dotnet := ""
var host := ""
var scenario := ""
var saves := ""
var slot := "quick"
var default_scenario := "res://demo-scenario.json"
var last_save := {}
var result_line := ""
var uncertain: Array[String] = []
var obs: ObsSession   # nulo nas suítes e sem janela, salvo com --obs

func _ready() -> void:
	var args := OS.get_cmdline_user_args()
	for i in range(0, args.size() - 1, 2):
		options[args[i].trim_prefix("--")] = args[i + 1]
	_build_hud()
	appearance = _read_json(options.get("appearance", "res://appearance.json"))
	controls = _read_json(options.get("controls", "res://controls.json"))
	mover.step_ms = float(_cfg("movement", "step_ms", 180.0))
	mover.max_lead = float(_cfg("movement", "max_lead", 0.35))
	zoom = float(_cfg("camera", "zoom", zoom))
	zoom_view = zoom
	dotnet = options.get("dotnet", OS.get_environment("REA_DOTNET"))
	host = options.get("host", ProjectSettings.globalize_path("res://").path_join("../src/Rea.ClientHost/bin/Release/net10.0/Rea.ClientHost.dll"))
	scenario = options.get("scenario", ProjectSettings.globalize_path(default_scenario))
	saves = options.get("saves", OS.get_user_data_dir().path_join("saves.db"))
	slot = options.get("slot", slot)
	bridge.timeout_ms = int(options.get("timeout-ms", "5000"))
	bridge.grace_ms = int(options.get("grace-ms", "10000"))
	if ObsSession.wanted(options):   # antes do primeiro pedido; na raiz, recebe a entrada antes da cena
		obs = ObsSession.new()
		obs.setup(self)
		bridge.observer = obs.on_bridge
		get_tree().root.add_child.call_deferred(obs)
	if dotnet.is_empty() or not FileAccess.file_exists(host) or not reconnect():
		_fail("Core indisponível: defina REA_DOTNET e compile a solução (game/README.md).")
		return
	if options.has("report"):
		add_child(_make_autoplay())

func _make_autoplay() -> Node:
	return Autoplay.new()

func _exit_tree() -> void:
	bridge.stop()
	if obs != null and is_instance_valid(obs):
		obs.close()
		obs.queue_free()

# Inicia um host novo (sessão no estado inicial) e pede o estado. Usado no início e pela tecla F2.
func reconnect(fault := "") -> bool:
	uncertain.clear()
	stop_movement()
	if not bridge.start(dotnet, PackedStringArray([host, scenario, saves]), fault):
		return false
	return send({"op": "state"}, "connect")

func idle() -> bool:
	return bridge.idle()

func _cfg(section: String, key: String, fallback: Variant) -> Variant:
	return controls.get(section, {}).get(key, fallback)

# Para de gerar passos e descarta o que ainda não foi enviado (foco perdido, host incerto ou indisponível).
func stop_movement() -> void:
	held.clear()
	tap_pending = false
	blocked = Vector2i.ZERO
	mover.release()
	rotating = false

func _notification(what: int) -> void:
	if what == NOTIFICATION_APPLICATION_FOCUS_OUT or what == NOTIFICATION_WM_WINDOW_FOCUS_OUT:
		stop_movement()

func _on_outcome(outcome: Dictionary) -> void:
	match outcome["kind"]:
		"reply":
			_on_reply(outcome["tag"], outcome["reply"], outcome["late"])
		"uncertain":
			stop_movement()
			last_error = "UNCERTAIN"
			uncertain.append(outcome["tag"])
			_note("Core sem resposta: resultado de %s incerto; não será reenviado" % outcome["tag"])
		"dropped":
			stop_movement()
			_note("descartado sem envio: " + outcome["tag"])
		"unavailable":
			stop_movement()
			_note("Core indisponível: %s (F2 reconecta)" % outcome["reason"])
			if views.is_empty():
				_fail("Core indisponível: " + outcome["reason"])

func _on_reply(tag: String, reply: Dictionary, late: bool) -> void:
	if tag == "move" and not late and move_sent_ms > 0:
		mover.note_latency(float(Time.get_ticks_msec() - move_sent_ms))  # mede o IPC para antecipar o próximo pedido
		move_sent_ms = 0
	if late:
		_note("resposta tardia do Core aplicada (%s)" % tag)
	if not reply["ok"]:
		last_error = reply["error"]["code"]
		if tag == "move":
			blocked = last_step  # o Core recusou: a mesma direção não é repetida a cada passo
		rejections.append(last_error)
		_note("recusado: " + last_error)
		if views.is_empty():
			_fail("Core recusou o cenário: %s" % last_error)
		return
	last_error = ""
	if reply.has("save"):
		last_save = reply["save"]
		var damaged: Array = last_save.get("damaged", [])
		_note("%s: %s, revisão %d%s" % [{"save": "salvo", "load": "carregado", "recover": "recuperado"}.get(tag, tag), last_save["slot"],
			int(last_save["revision"]), "" if damaged.is_empty() else " (estragadas: %s)" % str(damaged)])
	if tag == "result":
		result_line = bridge.last_line
	if reply.has("state"):
		state = reply["state"]
		if views.is_empty():
			_build_world(int(state["world"]["width"]), int(state["world"]["height"]))
		_apply(reply["events"])
		if tag in ["connect", "restart", "load", "recover"]:
			_snap()

func save(replace := false) -> bool:
	var message := {"op": "save", "slot": slot}
	if replace:
		message["replace"] = true
	return send(message, "save", bridge.timeout_ms * 4)

func load_slot(recover := false) -> bool:
	return send({"op": "recover" if recover else "load", "slot": slot}, "recover" if recover else "load", bridge.timeout_ms * 4)

func _fail(text: String) -> void:
	broken = true
	info.text = text
	printerr(text)
	if options.has("report"):
		get_tree().quit(1)

func _read_json(path: String) -> Dictionary:
	var parsed: Variant = JSON.parse_string(FileAccess.get_file_as_string(path))
	return parsed if parsed is Dictionary else {}

# Enfileira uma requisição sem esperar; a resposta chega por _on_reply. Devolve false se o pedido foi
# recusado aqui (fila cheia, resultado incerto pendente ou host indisponível): nada é enviado.
func send(message: Dictionary, tag: String, timeout := -1) -> bool:
	if broken:
		if obs != null:
			obs.local_refusal(tag, "BROKEN")
		return false
	if bridge.submit(message, tag, timeout):
		return true
	_note("Core ocupado: pedido recusado" if bridge.ready() else "Core indisponível: pedido recusado (F2 reconecta)")
	return false

func command(type: String, extra := {}) -> bool:
	if broken or hero_id.is_empty():
		if obs != null:
			obs.local_refusal(type, "BROKEN")
		return false
	var body := {"type": type, "entity": hero_id}
	body.merge(extra)
	return send({"op": "command", "command": body}, type)

func entity(id: Variant) -> Dictionary:
	for e in state.get("entities", []):
		if e["id"] == id:
			return e
	return {}

func _unhandled_input(event: InputEvent) -> void:
	if broken or views.is_empty():
		return
	# Câmera (M02): botão de rotação segurado gira em torno do personagem; a roda aproxima e afasta.
	var rotate_button := MOUSE_BUTTON_LEFT if _cfg("camera", "rotate_button", "right") == "left" else MOUSE_BUTTON_RIGHT
	if event is InputEventMouseButton:
		if event.button_index == rotate_button:
			rotating = event.pressed
		elif event.pressed and event.button_index == MOUSE_BUTTON_LEFT:
			_pick(event.position)
		elif event.pressed and event.button_index in [MOUSE_BUTTON_WHEEL_UP, MOUSE_BUTTON_WHEEL_DOWN]:
			zoom = clampf(zoom + float(_cfg("camera", "zoom_step", 1.0)) * (-1.0 if event.button_index == MOUSE_BUTTON_WHEEL_UP else 1.0),
				float(_cfg("camera", "zoom_min", 5.0)), float(_cfg("camera", "zoom_max", 16.0)))
		return
	if event is InputEventMouseMotion:
		if rotating:
			yaw = wrapf(yaw - event.relative.x * float(_cfg("camera", "yaw_per_pixel", 0.008)), -PI, PI)
		return
	# Movimento (M01): segurar a tecla repete o passo; soltar interrompe. Nada é enfileirado aqui.
	if event is InputEventKey and MOVES.has(event.keycode) and not event.echo:
		if event.pressed:
			held[event.keycode] = true
			tap_input = _held_input()
			tap_pending = true
		else:
			held.erase(event.keycode)
		return
	if not (event is InputEventKey and event.pressed and not event.echo):
		return
	var key: Key = event.keycode
	var hero := entity(hero_id)
	if key == KEY_F2:
		_note("reconectando: sessão nova no estado inicial")
		reconnect()
	elif key == KEY_F5:
		save(event.shift_pressed)
	elif key == KEY_F9:
		load_slot()
	elif key == KEY_F8:
		load_slot(true)
	elif key == KEY_TAB:
		command("target-nearest")
	elif key == KEY_SPACE:
		command("attack")
	elif key >= KEY_1 and key <= KEY_9:
		var index: int = key - KEY_1
		if index < hero["skills"].size():
			command("cast", {"skill": hero["skills"][index]})
	elif key == KEY_F or key == KEY_C:
		for item in hero["inventory"]:
			if (item["slot"] == "consumable") == (key == KEY_C):
				command("use" if key == KEY_C else "equip", {"item": item["id"]})
				break
	elif key == KEY_G:
		command("unequip", {"slot": "weapon"})
	elif key == KEY_R:
		_forget_notes()
		send({"op": "restart"}, "restart")
	elif key == KEY_ESCAPE:
		get_tree().quit()

func _held_input() -> Vector2i:
	var input := Vector2i.ZERO
	for key in held:
		input += MOVES[key]
	return Vector2i(clampi(input.x, -1, 1), clampi(input.y, -1, 1))

# Gera, no máximo, um passo por vez: só com o host livre. Sem fila de movimentos a descartar.
func _drive_movement(delta: float) -> void:
	var input := _held_input()
	if input == Vector2i.ZERO and tap_pending:
		input = tap_input
	var dir := Movement.direction(input, yaw)
	if dir != blocked:
		blocked = Vector2i.ZERO
	var hero := entity(hero_id)
	var can_send: bool = not broken and not hero_id.is_empty() and bridge.idle() and not hero.is_empty() and hero["alive"] and dir != blocked
	if mover.tick(delta, dir, can_send):
		tap_pending = false
		last_step = dir
		if command("move", {"dx": dir.x, "dy": dir.y}):
			steps += 1
			move_sent_ms = Time.get_ticks_msec()
		else:
			stop_movement()
	elif dir == Vector2i.ZERO:
		tap_pending = false

func _pick(screen: Vector2) -> void:
	var hit: Variant = Plane(Vector3.UP, 0.5).intersects_ray(camera.project_ray_origin(screen), camera.project_ray_normal(screen))
	if hit == null:
		return
	for e in state["entities"]:
		if e["id"] != hero_id and e["alive"] and int(e["x"]) == floori(hit.x) and int(e["y"]) == floori(hit.z):
			command("target", {"target": e["id"]})
			return

func cell_position(e: Dictionary) -> Vector3:
	return Vector3(int(e["x"]) + 0.5, 0.0, int(e["y"]) + 0.5)

func _look(e: Dictionary) -> Dictionary:
	var fallback := {"shape": "box", "color": [1.0, 0.0, 1.0], "scale": 1.0}
	return appearance.get("by_id", {}).get(e["id"], appearance.get("by_kind", {}).get(e["kind"], fallback))

func _material(color: Color) -> StandardMaterial3D:
	var material := StandardMaterial3D.new()
	material.albedo_color = color
	return material

func _mesh(shape: String) -> Mesh:
	match shape:
		"capsule":
			var capsule := CapsuleMesh.new()
			capsule.radius = 0.28
			capsule.height = 1.1
			return capsule
		"sphere":
			var sphere := SphereMesh.new()
			sphere.radius = 0.38
			sphere.height = 0.6
			return sphere
		"cylinder":
			var cylinder := CylinderMesh.new()
			cylinder.top_radius = 0.15
			cylinder.bottom_radius = 0.38
			cylinder.height = 0.8
			return cylinder
	var box := BoxMesh.new()
	box.size = Vector3(0.6, 0.6, 0.6)
	return box

func _make_view(e: Dictionary) -> Dictionary:
	var look := _look(e)
	var node := Node3D.new()
	var body := MeshInstance3D.new()
	body.mesh = _mesh(look["shape"])
	var size := float(look["scale"])
	body.scale = Vector3.ONE * size
	body.position.y = body.mesh.get_aabb().size.y * size / 2.0
	var color := Color(look["color"][0], look["color"][1], look["color"][2])
	body.material_override = _material(color)
	node.add_child(body)
	var tag := Label3D.new()
	tag.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	tag.position.y = 1.55
	tag.font_size = 40
	tag.pixel_size = 0.006
	tag.add_to_group("world_text")
	node.add_child(tag)
	# Orientação (M01): só o personagem tem pivô com um "nariz" que aponta para onde ele anda.
	var pivot: Node3D = null
	if e["kind"] == "character":
		pivot = Node3D.new()
		var nose := MeshInstance3D.new()
		var nose_mesh := BoxMesh.new()
		nose_mesh.size = Vector3(0.16, 0.16, 0.3)
		nose.mesh = nose_mesh
		nose.material_override = _material(color.lightened(0.6))
		nose.position = Vector3(0, body.position.y + 0.15, 0.34)
		pivot.add_child(nose)
		pivot.rotation.y = PI
		node.add_child(pivot)
	add_child(node)
	var view := {"node": node, "body": body, "tag": tag, "color": color, "rest": body.position, "goal": cell_position(e),
		"pivot": pivot, "heading": PI}
	_dress(view, e)
	return view

# Gancho de apresentação (LOTE062): o nome sobre a entidade. Aqui, o identificador.
func tag_name(e: Dictionary) -> String:
	return e["id"]

# Gancho de apresentação (LOTE-046-A): uma cena pode trocar as formas sintéticas por outro modelo. Aqui, nada muda.
func _dress(_view: Dictionary, _e: Dictionary) -> void:
	pass

func _apply(events: Array) -> void:
	for e in state["entities"]:
		if not views.has(e["id"]):
			views[e["id"]] = _make_view(e)
		if e["kind"] == "character" and hero_id.is_empty():
			hero_id = e["id"]
		var view: Dictionary = views[e["id"]]
		var moved: Vector3 = cell_position(e) - view["goal"]
		if view["pivot"] != null and moved.length() > 0.1 and moved.length() < 1.6:  # um passo; carregar um save não gira
			view["heading"] = atan2(moved.x, moved.z)
		view["goal"] = cell_position(e)
		view["node"].visible = e["alive"]
		view["tag"].text = "%s  %s/%s" % [tag_name(e), e["health"], e["maxHealth"]]
	for event in events:
		_event(event)
		match event["type"]:
			"damaged":
				_flash(event["target"], "-" + event["amount"], Color.ORANGE_RED)
				_lunge(event["entity"], event["target"])
				_note("%s atinge %s: %s" % [event["entity"], event["target"], event["amount"]], "combat")
			"healed":
				_flash(event["entity"], "+" + event["amount"], Color.LIME_GREEN)
				_note("%s cura %s" % [event["entity"], event["amount"]], "combat")
			"defeated":
				_note("%s foi derrotado" % event["entity"], "combat")
			"gained":
				_note("%s ganha %s XP" % [event["entity"], event["amount"]], "combat")
			"leveledup":
				_flash(event["entity"], "NÍVEL " + event["level"], Color.GOLD)
				_note("%s chega ao nível %s" % [event["entity"], event["level"]], "combat")
	_update_hud()

# Gancho de apresentação (LOTE-046-B): cada evento do Core, antes do resto do tratamento. Aqui, nada muda.
func _event(_incoming: Dictionary) -> void:
	pass

# Texto que sobe e some acima de uma entidade.
func _float(id: String, text: String, color: Color) -> void:
	var view: Dictionary = views[id]
	var number := Label3D.new()
	number.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	number.text = text
	number.modulate = color
	number.font_size = 64
	number.pixel_size = 0.006
	number.add_to_group("world_text")
	number.position = view["goal"] + Vector3(0, 1.9, 0)
	add_child(number)
	var tween := number.create_tween()
	tween.tween_property(number, "position:y", number.position.y + 0.8, 0.6)
	tween.tween_callback(number.queue_free)

func _flash(id: String, text: String, color: Color) -> void:
	var view: Dictionary = views[id]
	_float(id, text, color)
	if view.get("model") != null:
		view["model"].flash(color, 0.35)
		return
	var material: StandardMaterial3D = view["body"].material_override
	material.albedo_color = color
	create_tween().tween_property(material, "albedo_color", view["color"], 0.35)

func _lunge(from: String, to: String) -> void:
	var body: Node3D = views[from]["body"]
	var rest: Vector3 = views[from]["rest"]
	var model: Variant = views[from].get("model")
	if model != null and model.has_method("own_lunge") and model.own_lunge():
		return   # o avanço já faz parte da pose de ataque do modelo (slimes)
	if model != null:   # o modelo substitui o corpo sintético; o avanço é o mesmo
		body = model.root
		rest = Vector3.ZERO
	var direction: Vector3 = (views[to]["goal"] - views[from]["goal"]).limit_length(0.35)
	var tween := body.create_tween()
	tween.tween_property(body, "position", rest + direction, 0.08)
	tween.tween_property(body, "position", rest, 0.12)

# `kind` é a categoria de quem anota ("system", "combat" ou "loot"), para o histórico do HUD (LOTE062).
func _note(text: String, _kind := "system") -> void:
	messages.append(text)
	messages = messages.slice(-6)
	log_label.text = "\n".join(messages)

# Sessão nova: os avisos corridos da anterior saem.
func _forget_notes() -> void:
	messages.clear()

func _snap() -> void:
	for view in views.values():
		view["node"].position = view["goal"]

func settled() -> bool:
	for view in views.values():
		if not view["node"].position.is_equal_approx(view["goal"]):
			return false
	return true

func _process(delta: float) -> void:
	for outcome in bridge.poll():
		_on_outcome(outcome)
	if status_label != null:
		status_label.text = status_text()
	if views.is_empty():
		return
	_drive_movement(delta)
	_move_views(delta)
	_move_camera(delta)

func _move_views(delta: float) -> void:
	var cruise := mover.cells_per_second()  # LOTE-044-R1: velocidade visual = cadência, sem folga que cause para-e-anda
	var turn := minf(1.0, float(_cfg("movement", "turn_speed", 14.0)) * delta)
	for view in views.values():
		view["node"].position = Movement.follow(view["node"].position, view["goal"], cruise, delta)
		if view["pivot"] != null:
			view["pivot"].rotation.y = lerp_angle(view["pivot"].rotation.y, view["heading"], turn)

func _move_camera(delta: float) -> void:
	zoom_view = lerpf(zoom_view, zoom, minf(1.0, float(_cfg("camera", "zoom_smoothing", 10.0)) * delta))
	var offset := _camera_offset()
	var focus: Vector3 = views[hero_id]["node"].position
	camera.position = camera.position.lerp(focus + offset, minf(1.0, float(_cfg("camera", "follow_smoothing", 8.0)) * delta))
	camera.look_at(camera.position - offset)
	var target: Variant = entity(hero_id).get("target")
	var marked := entity(target)
	ring.visible = not marked.is_empty() and marked["alive"]
	if ring.visible:
		ring.position = views[target]["node"].position + Vector3(0, 0.05, 0)

func _camera_offset() -> Vector3:
	return Vector3(0, zoom_view * float(_cfg("camera", "height_ratio", 0.85)), zoom_view * float(_cfg("camera", "distance_ratio", 0.7))).rotated(Vector3.UP, yaw)

func _build_world(width: int, height: int) -> void:
	_build_scenery(width, height)
	ring = MeshInstance3D.new()
	var torus := TorusMesh.new()
	torus.inner_radius = 0.42
	torus.outer_radius = 0.5
	ring.mesh = torus
	ring.material_override = _material(Color.YELLOW)
	ring.visible = false
	add_child(ring)
	camera = Camera3D.new()
	camera.fov = 50.0
	add_child(camera)
	camera.current = true
	camera.position = Vector3(1.5, 0.0, 1.5) + _camera_offset()

# Luz, céu e piso. Um cenário (LOTE-045-C) o substitui sem tocar no resto: o Core não sabe nada disto.
func _build_scenery(width: int, height: int) -> void:
	var light := DirectionalLight3D.new()
	light.rotation_degrees = Vector3(-55, 35, 0)
	add_child(light)
	var sky := WorldEnvironment.new()
	sky.environment = Environment.new()
	sky.environment.background_mode = Environment.BG_COLOR
	sky.environment.background_color = Color(0.09, 0.11, 0.16)
	sky.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	sky.environment.ambient_light_color = Color(0.55, 0.57, 0.65)
	add_child(sky)
	var tile := BoxMesh.new()
	tile.size = Vector3(0.96, 0.1, 0.96)
	var shades := [_material(Color(0.24, 0.34, 0.26)), _material(Color(0.28, 0.39, 0.3))]
	for x in width:
		for y in height:
			var cell := MeshInstance3D.new()
			cell.mesh = tile
			cell.material_override = shades[(x + y) % 2]
			cell.position = Vector3(x + 0.5, -0.05, y + 0.5)
			add_child(cell)

func _build_hud() -> void:
	var layer := CanvasLayer.new()
	add_child(layer)
	var box := VBoxContainer.new()
	box.position = Vector2(12, 12)
	box.custom_minimum_size = Vector2(280, 0)
	box.mouse_filter = Control.MOUSE_FILTER_IGNORE
	layer.add_child(box)
	title = Label.new()
	box.add_child(title)
	for row in [["health", Color(0.8, 0.2, 0.2)], ["energy", Color(0.2, 0.45, 0.85)], ["experience", Color(0.65, 0.5, 0.1)]]:
		var bar := ProgressBar.new()
		bar.max_value = 1000
		bar.show_percentage = false
		bar.mouse_filter = Control.MOUSE_FILTER_IGNORE
		bar.custom_minimum_size = Vector2(280, 22)
		var fill := StyleBoxFlat.new()
		fill.bg_color = row[1]
		bar.add_theme_stylebox_override("fill", fill)
		var text := Label.new()
		text.set_anchors_preset(Control.PRESET_FULL_RECT)
		text.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		text.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
		bar.add_child(text)
		box.add_child(bar)
		bars[row[0]] = {"bar": bar, "text": text}
	info = Label.new()
	box.add_child(info)
	status_label = Label.new()
	status_label.modulate = Color(0.95, 0.85, 0.4)
	box.add_child(status_label)
	log_label = Label.new()
	log_label.modulate = Color(0.85, 0.85, 0.85)
	box.add_child(log_label)
	var help := Label.new()
	help.text = _help_text()
	layer.add_child(help)
	help.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_LEFT, Control.PRESET_MODE_MINSIZE, 10)

func _help_text() -> String:
	return "WASD/setas mover (segure para andar) · botão direito+mouse gira a câmera · roda zoom\nTab/clique alvo · Espaço atacar · 1-3 habilidades · F equipar · G tirar arma · C consumir · R reiniciar · Esc sair\nF5 salvar (Shift+F5 substitui) · F9 carregar · F8 recuperar · F2 reconectar   [dados sintéticos]"

func status_text() -> String:
	match bridge.status:
		Bridge.Status.READY:
			return "Core: pronto · slot %s" % slot
		Bridge.Status.BUSY:
			return "Core: processando (%d pendente(s))" % bridge.pending()
		Bridge.Status.UNCERTAIN:
			return "Core: sem resposta, resultado incerto (não reenviado); aguardando"
		Bridge.Status.UNAVAILABLE:
			return "Core indisponível: %s · F2 reconecta" % bridge.reason
	return "Core: parado"

# Textos das barras para uma entidade; o Autoplay compara com o que está na tela.
func hud_texts(hero: Dictionary) -> Dictionary:
	return {
		"health": "Vida %s / %s" % [hero["health"], hero["maxHealth"]],
		"energy": "Energia %s / %s" % [hero["energy"], hero["maxEnergy"]],
		"experience": "XP %s / %s" % [hero["experience"], hero["levelNext"]],
	}

# O que está equipado, para o texto do HUD.
func _gear_names(hero: Dictionary) -> Array[String]:
	var gear: Array[String] = []
	for slot_name in ["weapon", "armor", "accessory"]:
		if hero[slot_name] != null:
			gear.append(hero[slot_name])
	return gear

func _update_hud() -> void:
	var hero := entity(hero_id)
	if hero.is_empty():
		return
	title.text = "%s — Nível %s%s" % [hero_id, hero["level"], "" if hero["alive"] else "  (derrotado: R)"]
	var texts := hud_texts(hero)
	for key in bars:
		bars[key]["bar"].value = hero[key + "Permille"]
		bars[key]["text"].text = texts[key]
	var gear := _gear_names(hero)
	info.text = "Equipado: %s\nAlvo: %s" % [", ".join(gear) if gear else "-", hero["target"] if hero["target"] != null else "-"]
