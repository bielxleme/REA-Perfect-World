extends Node
# Verificação do cliente (--report <arquivo>): joga por eventos de entrada, como o jogador,
# confere a tela contra o estado do Core depois de cada ação e mede o tempo de quadro.
# A escolha das teclas é do roteiro; quem decide o resultado é o Core.

const MAX_ACTIONS := 300

var main: Node3D
var checks := 0
var mismatches: Array[String] = []
var frames: Array[float] = []
var actions := 0

func _ready() -> void:
	main = get_parent()
	_run.call_deferred()

func _process(delta: float) -> void:
	frames.append(delta * 1000.0)

func _expect(ok: bool, what: String) -> void:
	checks += 1
	if not ok:
		mismatches.append("%d: %s" % [actions, what])

func _frames(count: int) -> void:
	for i in count:
		await get_tree().process_frame

func _wait_settled() -> void:
	for i in 600:
		if main.settled():
			return
		await get_tree().process_frame
	_expect(false, "a animação não assentou")

func _send_input(event: InputEvent) -> void:
	actions += 1
	Input.parse_input_event(event)
	await _frames(2)
	await _wait_settled()
	_verify()

func _press(key: Key) -> void:
	var event := InputEventKey.new()
	event.keycode = key
	event.pressed = true
	await _send_input(event)

func _click(id: String) -> void:
	await _frames(30)  # a câmera alcança o personagem antes de projetar
	var event := InputEventMouseButton.new()
	event.button_index = MOUSE_BUTTON_LEFT
	event.pressed = true
	var world: Vector3 = main.views[id]["node"].position + Vector3(0, 0.5, 0)
	event.position = get_viewport().get_final_transform() * main.camera.unproject_position(world)
	await _send_input(event)

func _verify() -> void:
	for e in main.state["entities"]:
		var view: Dictionary = main.views[e["id"]]
		_expect(view["node"].position.is_equal_approx(main.cell_position(e)), "posição de " + e["id"])
		_expect(view["node"].visible == e["alive"], "visibilidade de " + e["id"])
		_expect(view["tag"].text == "%s  %s/%s" % [e["id"], e["health"], e["maxHealth"]], "rótulo de " + e["id"])
	var hero: Dictionary = main.entity(main.hero_id)
	var texts: Dictionary = main.hud_texts(hero)
	for key in main.bars:
		_expect(int(main.bars[key]["bar"].value) == int(hero[key + "Permille"]), "barra " + key)
		_expect(main.bars[key]["text"].text == texts[key], "texto " + key)
	_expect(main.title.text.contains("Nível " + hero["level"]), "nível")

func _toward(hero: Dictionary, target: Dictionary) -> Key:
	var dx := int(target["x"]) - int(hero["x"])
	var dy := int(target["y"]) - int(hero["y"])
	if absi(dx) >= absi(dy):
		return KEY_RIGHT if dx > 0 else KEY_LEFT
	return KEY_DOWN if dy > 0 else KEY_UP

func _living() -> Array:
	return main.state["entities"].filter(func(e): return e["kind"] == "creature" and e["alive"])

func _run() -> void:
	await _frames(10)
	_verify()
	# Entradas inválidas (sem alvo; sem arma): o Core recusa e nada muda.
	for key in [KEY_SPACE, KEY_G]:
		var before := JSON.stringify(main.state)
		await _press(key)
		_expect(not main.last_error.is_empty() and JSON.stringify(main.state) == before, "recusa sem efeito")
	await _press(KEY_F)
	await _press(KEY_F)
	var first: String = _living()[0]["id"]
	await _click(first)
	_expect(main.entity(main.hero_id)["target"] == first, "alvo por clique")
	var shot := false
	var ranged := false
	while actions < MAX_ACTIONS and not _living().is_empty() and main.entity(main.hero_id)["alive"] and not main.broken:
		var hero: Dictionary = main.entity(main.hero_id)
		var target: Dictionary = main.entity(hero["target"])
		if target.is_empty() or not target["alive"]:
			await _press(KEY_TAB)
			continue
		if int(hero["healthPermille"]) < 500 and int(hero["energyPermille"]) > 250:
			await _press(KEY_3)
			continue
		if int(hero["healthPermille"]) < 400 and hero["inventory"].any(func(i): return i["slot"] == "consumable"):
			await _press(KEY_C)
			continue
		if not ranged:
			await _press(KEY_2)  # habilidade de dano à distância
			ranged = main.last_error.is_empty()
			if ranged:
				continue
		await _press(KEY_SPACE)
		if main.last_error == "OUT_OF_RANGE":
			await _press(_toward(hero, target))
		elif not shot and main.options.has("screenshot") and main.last_error.is_empty():
			shot = true
			await _screenshot()
	_expect(ranged, "habilidade de dano usada")
	_finish()

func _screenshot() -> void:
	await _frames(6)
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png(main.options["screenshot"])

func _finish() -> void:
	var hero: Dictionary = main.entity(main.hero_id)
	var reply: Dictionary = main.bridge.request({"op": "result"})
	_expect(not reply.is_empty() and reply.get("ok", false), "resultado do Core")
	var raw := FileAccess.open(main.options["report"] + ".result", FileAccess.WRITE)
	raw.store_line(main.bridge.last_line)
	raw.close()
	var sorted := frames.slice(10)
	sorted.sort()
	var total := 0.0
	for ms in sorted:
		total += ms
	var report := {
		"actions": actions, "checks": checks, "mismatches": mismatches, "rejections": main.rejections,
		"hero_alive": hero["alive"], "hero_level": hero["level"], "creatures_left": _living().size(),
		"frames": sorted.size(), "frame_ms_average": total / maxi(1, sorted.size()),
		"frame_ms_p95": sorted[int(sorted.size() * 0.95)] if not sorted.is_empty() else 0.0,
		"frame_ms_max": sorted[-1] if not sorted.is_empty() else 0.0,
		"video_adapter": RenderingServer.get_video_adapter_name(), "godot": Engine.get_version_info()["string"],
	}
	var file := FileAccess.open(main.options["report"], FileAccess.WRITE)
	file.store_line(JSON.stringify(report))
	file.close()
	print("autoplay: %d ações, %d verificações, %d divergências" % [actions, checks, mismatches.size()])
	get_tree().quit(0 if mismatches.is_empty() else 1)
