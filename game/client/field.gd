extends "res://main.gd"
# Cliente do espaço contínuo (LOTE-045-A, EXPERIMENTAL). Reaproveita main.gd (cena, HUD, câmera, canal, saves) e troca
# o passo de grade por ticks fixos: o motor chama _physics_process 30 vezes por segundo, cada tick lê a intenção mais
# recente, prevê a posição do próprio personagem (prediction.gd) e entra no próximo pedido ao Core.
# O Core é a autoridade: criaturas, vida, alvo e combate só mudam com a resposta. O cliente de grade segue em main.tscn.

const Prediction := preload("res://prediction.gd")
const FieldAutoplay := preload("res://field_autoplay.gd")
const MAX_ACTIONS := 4      # ações guardadas para o próximo tick; a mais é recusada, não acumulada
const MIN_BATCH := 2        # sem comando novo, dois ticks por pedido bastam (15 pedidos/s)
const MAX_STEPS := 4        # ticks por quadro: um engasgo longo descarta tempo em vez de virar rajada
const PICK_RADIUS := 0.7
const SAMPLES := 2000
const SEEN := 0.001        # 1 mm na direção nova já conta como deslocamento na tela

var predictor := Prediction.new()
var actions: Array[Dictionary] = []
var manual := false         # os testes chamam tick() eles mesmos, sem relógio
var active := false         # há um estado confirmado a partir do qual avançar
var paused := false         # pausa voluntária offline
var pause_overlay: Control
var background := false     # entrada e apresentação, independentes dos ticks
var _focus_lost := false
var _background_render := true
var _background_audio_muted := false
var _background_audio_changed := false
var _background_ready := false
var legacy_slot := "quick"
var before := Vector3.ZERO  # posição prevista um tick atrás; o quadro desenha entre ela e a atual
var error := Vector3.ZERO   # diferença visual de uma correção, dissolvida em ~0,2 s
var residual_ticks := 0     # ticks já pedidos quando o foco foi perdido
var frozen_ticks := 0
# Latências medidas separadamente, da tecla até: o primeiro quadro que se move (visual) e a confirmação do Core.
var visual_ms: Array[float] = []
var core_ms: Array[float] = []
var pressed_usec := 0       # instante da tecla, dado pelos testes; sem ele, o da chegada do evento
var _probes: Array[Dictionary] = []
var _wanted := {}
var sent_commands: Array = []   # LOTE055-B: os comandos do pedido em trânsito, para saber qual deles o Core recusou
# LOTE055-B: cada correção da previsão: quanto a posição mudou (m) e, quando o desenho a alcança, em quanto tempo (ms).
var corrections: Array[float] = []
var advance_ms: Array[float] = []
var _advance_sent_usec := 0
var correction_ms: Array[float] = []
var _correcting := -1.0

func _init() -> void:
	default_scenario = "res://field-scenario.json"
	slot = "field"
	bridge.version = "0.3.0"

func _ready() -> void:
	Engine.physics_ticks_per_second = Prediction.RATE
	Engine.max_physics_steps_per_frame = MAX_STEPS
	Engine.physics_jitter_fix = 0.0
	super()
	_build_pause_overlay()
	legacy_slot = options.get("legacy-slot", legacy_slot)
	manual = options.has("report")
	# Headless não possui janela nativa; seu foco só muda por notificações dos testes após iniciar.
	if DisplayServer.get_name() == "headless":
		_focus_lost = false
	_background_ready = true

func _exit_tree() -> void:
	_set_background(false)
	super()

func reconnect(fault := "") -> bool:
	stop_movement()
	active = false  # até chegar o estado do host novo
	return super(fault)

func _make_autoplay() -> Node:
	return FieldAutoplay.new()

func _notification(what: int) -> void:
	if not _background_ready:
		return
	if what == NOTIFICATION_APPLICATION_FOCUS_OUT or what == NOTIFICATION_WM_WINDOW_FOCUS_OUT:
		_focus_lost = true
		_set_background(true)
	elif what == NOTIFICATION_APPLICATION_FOCUS_IN or what == NOTIFICATION_WM_WINDOW_FOCUS_IN:
		_focus_lost = false
		_set_background(DisplayServer.get_name() != "headless" and get_window().mode == Window.MODE_MINIMIZED)

func _set_background(value: bool) -> void:
	if not _background_ready or background == value:
		return
	background = value
	if background:
		residual_ticks = predictor.in_flight()
		stop_movement()
		_background_render = RenderingServer.render_loop_enabled
		RenderingServer.render_loop_enabled = false
		_background_audio_changed = not bool(_cfg("background", "audio", false))
		if _background_audio_changed:
			_background_audio_muted = AudioServer.is_bus_mute(0)
			AudioServer.set_bus_mute(0, true)
	else:
		RenderingServer.render_loop_enabled = _background_render
		if _background_audio_changed:
			AudioServer.set_bus_mute(0, _background_audio_muted)
		_background_audio_changed = false

func _process(delta: float) -> void:
	if DisplayServer.get_name() == "headless":
		_set_background(_focus_lost)
	else:
		_set_background(not get_window().has_focus() or get_window().mode == Window.MODE_MINIMIZED)
	super(delta)

func _input(event: InputEvent) -> void:
	var owner_now := get_viewport().gui_get_focus_owner()
	var typing := owner_now is LineEdit or owner_now is TextEdit
	if not background and not typing and event is InputEventKey and event.pressed and not event.echo and event.keycode in [KEY_PAUSE, KEY_P]:
		paused = not paused
		pause_overlay.visible = paused
		stop_movement()
		get_viewport().set_input_as_handled()
	elif background or paused:
		get_viewport().set_input_as_handled()

func _build_pause_overlay() -> void:
	var layer := CanvasLayer.new()
	layer.layer = 100
	add_child(layer)
	pause_overlay = Control.new()
	pause_overlay.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	pause_overlay.mouse_filter = Control.MOUSE_FILTER_IGNORE
	pause_overlay.visible = false
	layer.add_child(pause_overlay)
	var shade := ColorRect.new()
	shade.color = Color(0.01, 0.02, 0.04, 0.62)
	shade.mouse_filter = Control.MOUSE_FILTER_IGNORE
	shade.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	pause_overlay.add_child(shade)
	var box := VBoxContainer.new()
	box.set_anchors_and_offsets_preset(Control.PRESET_CENTER)
	box.grow_horizontal = Control.GROW_DIRECTION_BOTH
	box.grow_vertical = Control.GROW_DIRECTION_BOTH
	box.mouse_filter = Control.MOUSE_FILTER_IGNORE
	pause_overlay.add_child(box)
	for line in ["PAUSADO", "Pressione P para continuar"]:
		var label := Label.new()
		label.text = line
		label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		label.add_theme_font_size_override("font_size", 36 if line == "PAUSADO" else 20)
		box.add_child(label)

func _physics_process(_delta: float) -> void:
	if not manual:
		tick()

# Um tick do jogo. Sem host pronto, em pausa voluntária ou no limite da previsão, o tempo não é guardado.
func tick() -> bool:
	if not active or paused or not bridge.ready():
		return false
	if predictor.frozen():
		frozen_ticks += 1
		before = predictor.position()
		return false
	var alive: bool = entity(hero_id).get("alive", false)
	var none: Array[Dictionary] = []
	before = predictor.position()
	predictor.step(_heading() if alive else predictor.intent, actions if alive else none, hero_id)
	actions.clear()
	tap_pending = false
	if not _wanted.is_empty():
		if predictor.unsent[-1]["steered"]:
			_wanted["tick"] = predictor.tick
			_wanted["seen"] = predictor.intent == Prediction.STOPPED  # parar não tem "primeiro deslocamento"
			if not _wanted["seen"]:
				var angle := Prediction.angle_of(predictor.intent)
				_wanted["direction"] = Vector3(cos(angle), 0.0, sin(angle))
			_probes.append(_wanted)
		_wanted = {}
	_pump()
	return true

# Um pedido em trânsito por vez. O que ainda não saiu segue junto no próximo, na ordem, uma única vez.
func _pump() -> void:
	if not active or not bridge.idle() or predictor.unsent.is_empty():
		return
	if predictor.unsent.size() < MIN_BATCH and not predictor.urgent() and not manual:
		return
	var request := predictor.take()
	if send(request, "advance"):
		sent_commands = request["commands"]
		_advance_sent_usec = Time.get_ticks_usec()

func idle() -> bool:
	return bridge.idle() and predictor.unsent.is_empty()

func _heading() -> int:
	var input := _held_input()
	if input == Vector2i.ZERO and tap_pending:
		input = tap_input
	return Prediction.heading(input, yaw)

# Em cada eixo vale a última tecla pressionada: inverter o sentido responde antes de soltar a anterior.
func _held_input() -> Vector2i:
	var input := Vector2i.ZERO
	for key in held:
		if MOVES[key].x != 0:
			input.x = MOVES[key].x
		if MOVES[key].y != 0:
			input.y = MOVES[key].y
	return input

func _unhandled_input(event: InputEvent) -> void:
	if broken or views.is_empty() or paused or background:
		return
	if event is InputEventKey and event.pressed and not event.echo and event.keycode == KEY_F7:
		migrate()
		return
	var old := _heading()
	super(event)
	var now := _heading()
	if event is InputEventKey and now != old and active:
		_wanted = {"at": pressed_usec if pressed_usec > 0 else Time.get_ticks_usec()}
		pressed_usec = 0

func command(type: String, extra := {}) -> bool:
	if broken or paused or background or not active or not bridge.ready() or actions.size() >= MAX_ACTIONS:
		_note("Core ocupado ou indisponível: pedido recusado")
		if obs != null:
			obs.local_refusal(type)
		return false
	var body := {"type": type, "entity": hero_id}
	body.merge(extra)
	actions.append(body)
	return true

# Converte o save da grade em outro slot, pelo host; o original não é alterado.
func migrate() -> bool:
	return send({"op": "migrate", "from": legacy_slot, "slot": slot}, "migrate", bridge.timeout_ms * 4)

func stop_movement() -> void:
	super()
	actions.clear()
	_wanted = {}
	if active:
		_rest(predictor.discard)

func _on_outcome(outcome: Dictionary) -> void:
	super(outcome)
	if outcome["kind"] in ["dropped", "unavailable"]:
		sent_commands = []
	if outcome["kind"] in ["uncertain", "unavailable"] and active:
		_rest(predictor.hold_confirmed)
		_probes.clear()
		if outcome["kind"] == "unavailable":
			active = false

func _on_reply(tag: String, reply: Dictionary, late: bool) -> void:
	if tag == "advance" and _advance_sent_usec > 0:
		_sample(advance_ms, Time.get_ticks_usec() - _advance_sent_usec)
		_advance_sent_usec = 0
	var asked_now := sent_commands
	if tag != "move":
		sent_commands = []
	super(tag, reply, late)
	if not reply["ok"]:
		if tag == "advance":  # nunca esperado: o pedido foi recusado inteiro; volta ao estado do Core
			active = false
			send({"op": "state"}, "connect")
		elif last_error == "SAVE_NOT_FOUND" and tag == "load":
			_note("sem save em \"%s\"; F7 migra o save da grade (\"%s\"), sem alterá-lo" % [slot, legacy_slot])
		return
	if not reply.has("state"):
		return
	var at := int(state["tick"])
	if tag != "advance":
		actions.clear()
		_probes.clear()
		_wanted = {}
		predictor.reset(entity(hero_id), at, state["world"])
		before = predictor.position()
		error = Vector3.ZERO
		active = true
		_snap()
		return
	for refused in reply.get("rejected", []):
		last_error = refused["code"]
		rejections.append(last_error)
		var index := int(refused.get("index", -1))
		_refusal(asked_now[index] if index >= 0 and index < asked_now.size() else {}, last_error)
	_correct(func(): predictor.confirm(entity(hero_id), at))
	var now := Time.get_ticks_usec()
	for probe in _probes:
		if at >= probe["tick"] and not probe.has("core"):
			probe["core"] = true
			_sample(core_ms, now - probe["at"])
	_probes = _probes.filter(func(p): return not (p.has("core") and p["seen"]))

# Um comando do lote que o Core recusou. A cena pode explicá-lo de outro jeito.
func _refusal(_command: Dictionary, code: String) -> void:
	_note("recusado: " + code)

# Muda a previsão sem salto na tela: a diferença vira um deslocamento visual que some aos poucos.
func _correct(change: Callable) -> void:
	var old := predictor.position()
	change.call()
	if not predictor.position().is_equal_approx(old):
		before = predictor.position()
		error = (views[hero_id]["node"].position - before).limit_length(3.0)
		if corrections.size() < SAMPLES:
			corrections.append(old.distance_to(before))
		if _correcting < 0.0:
			_correcting = 0.0

# Para a previsão: a tela desliza do que mostrava até a posição que fica, sem passar dela.
func _rest(change: Callable) -> void:
	change.call()
	before = predictor.position()
	error = (views[hero_id]["node"].position - before).limit_length(3.0)

func _sample(into: Array[float], usec: int) -> void:
	if into.size() < SAMPLES:
		into.append(usec / 1000.0)

func _fraction() -> float:
	return 1.0 if manual or paused or predictor.frozen() else Engine.get_physics_interpolation_fraction()

func cell_position(e: Dictionary) -> Vector3:
	return Prediction.to_world(e)

func _drive_movement(_delta: float) -> void:
	_pump()

func _move_views(delta: float) -> void:
	var fraction := _fraction()
	error = Vector3.ZERO if error.length() < 0.002 else error * exp(-15.0 * delta)
	if _correcting >= 0.0:
		if error == Vector3.ZERO:
			_sample(correction_ms, _correcting * 1_000_000.0)
			_correcting = -1.0
		else:
			_correcting += delta
	var turn := 1.0 - exp(-float(_cfg("movement", "turn_speed", 14.0)) * delta)
	for id in views:
		var node: Node3D = views[id]["node"]
		if id == hero_id and not predictor.body.is_empty():
			var old := node.position
			node.position = before.lerp(predictor.position(), fraction) + error
			_see(node.position - old)
			if predictor.body["moving"]:
				var angle := Prediction.angle_of(predictor.body["heading"])
				views[id]["heading"] = atan2(cos(angle), sin(angle))
			views[id]["pivot"].rotation.y = lerp_angle(views[id]["pivot"].rotation.y, views[id]["heading"], turn)
			continue
		# Criaturas: só posições confirmadas, suavizadas.
		var gap := node.position.distance_to(views[id]["goal"])
		node.position = views[id]["goal"] if gap < 0.002 or gap > 3.0 else node.position.lerp(views[id]["goal"], 1.0 - exp(-12.0 * delta))

# Resposta visual: o primeiro quadro em que o personagem desenhado anda na direção pedida.
func _see(moved: Vector3) -> void:
	for probe in _probes:
		if not probe["seen"] and predictor.tick >= probe["tick"] and moved.dot(probe["direction"]) > SEEN:
			probe["seen"] = true
			_sample(visual_ms, Time.get_ticks_usec() - probe["at"])

# Escolhe a criatura viva mais próxima do ponto clicado, pela posição desenhada.
func _pick(screen: Vector2) -> void:
	var hit: Variant = Plane(Vector3.UP, 0.5).intersects_ray(camera.project_ray_origin(screen), camera.project_ray_normal(screen))
	if hit == null:
		return
	var best := ""
	var nearest := PICK_RADIUS
	for e in state["entities"]:
		var gap := Vector2(hit.x, hit.z).distance_to(Vector2(views[e["id"]]["node"].position.x, views[e["id"]]["node"].position.z))
		if e["kind"] == "creature" and e["alive"] and gap < nearest:
			nearest = gap
			best = e["id"]
	if not best.is_empty():
		command("target", {"target": best})

func _update_hud() -> void:
	super()
	var hero := entity(hero_id)
	if not hero.is_empty():
		var left: int = int(hero["readyAt"]) - int(state["tick"])
		info.text += "\nAção: %s" % ("pronta" if left <= 0 else "em %.1f s" % (float(left) / Prediction.RATE))

func status_text() -> String:
	if paused:
		return "Pausado (P ou Pause para continuar)"
	var text := "Core: pronto · slot %s" % slot if bridge.ready() else super()  # um pedido em trânsito é o normal aqui
	if not visual_ms.is_empty() and not core_ms.is_empty():
		text += " · resposta visual %d ms · Core %d ms" % [roundi(visual_ms[-1]), roundi(core_ms[-1])]
	return text

func _help_text() -> String:
	return "WASD/setas mover em qualquer direção da câmera · botão direito+mouse gira · roda zoom\nTab/clique alvo · Espaço atacar (1 por segundo) · 1-3 habilidades · F equipar · G tirar arma · C consumir · R reiniciar · Esc sair\nF5 salvar (Shift+F5 substitui) · F9 carregar · F8 recuperar · F7 migrar save da grade · F2 reconectar · Pause pausar/continuar   [dados sintéticos]"
