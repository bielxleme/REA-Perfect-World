extends Node
# Verificação do cliente (--report <arquivo>): joga por eventos de entrada, como o jogador,
# confere a tela contra o estado do Core depois de cada ação e mede o tempo de quadro.
# A escolha das teclas é do roteiro; quem decide o resultado é o Core.
#
# --suite play (padrão): a demonstração do LOTE-041.
# --suite robustness (LOTE-041-R4): salvar/carregar/recuperar pela interface (P05) e falhas do host
#   simuladas com REA_CLIENT_FAULT (P04): resposta tardia, host travado, fila limitada, fim do processo,
#   resposta parcial ou fora do protocolo, encerramento ocioso e saída com pedido pendente.
#   Requer --saves (preparado por tools/test_client.py) e --expected (estado da revisão íntegra).

const Bridge := preload("res://bridge.gd")
const MAX_ACTIONS := 300
const STALL_MS := 250.0  # um quadro acima disso conta como interface bloqueada

var main: Node3D
var checks := 0
var mismatches: Array[String] = []
var frames: Array[float] = []
var actions := 0
var waits := {}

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

# Espera, quadro a quadro, até a condição valer ou o prazo (ms) acabar.
func _until(condition: Callable, limit_ms := 20000) -> bool:
	var until := Time.get_ticks_msec() + limit_ms
	while not condition.call():
		if Time.get_ticks_msec() >= until:
			return false
		await get_tree().process_frame
	return true

func _wait_settled() -> void:
	for i in 600:
		if main.settled():
			return
		await get_tree().process_frame
	_expect(false, "a animação não assentou")

# Entrada sem esperar a resposta (testes de fila e de falha).
func _tap(key: Key, shift := false) -> void:
	actions += 1
	var event := InputEventKey.new()
	event.keycode = key
	event.pressed = true
	event.shift_pressed = shift
	Input.parse_input_event(event)
	Input.flush_buffered_events()

func _send_input(event: InputEvent) -> void:
	actions += 1
	Input.parse_input_event(event)
	await _frames(2)
	_expect(await _until(_idle), "o Core não respondeu à ação")
	await _frames(1)
	await _wait_settled()
	_verify()

func _press(key: Key, shift := false) -> void:
	var event := InputEventKey.new()
	event.keycode = key
	event.pressed = true
	event.shift_pressed = shift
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
	# O primeiro estado chega pela thread do canal, sem segurar o quadro.
	if not await _until(func(): return not main.views.is_empty() and main.idle()):
		_expect(false, "o estado inicial não chegou")
		_finish()
		return
	await _frames(10)
	_verify()
	if main.options.get("suite", "play") == "robustness":
		await _robustness()
	else:
		await _play()
	_finish()

func _play() -> void:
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
	while actions < MAX_ACTIONS and not _living().is_empty() and main.entity(main.hero_id)["alive"] and main.bridge.ready():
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
	_expect(main.uncertain.is_empty() and main.bridge.ready(), "o Core ficou indisponível durante a demonstração")

func _state() -> String:
	return JSON.stringify(main.state)

func _revision() -> int:
	return int(main.last_save.get("revision", -1))

func _connect(fault: String) -> void:
	actions += 1
	main.reconnect(fault)
	_expect(await _until(_idle, 20000), "reconexão (%s)" % fault)
	await _frames(1)
	await _wait_settled()

# Quadros durante uma espera do Core: a interface precisa continuar desenhando.
# Esperas temporizadas exigem muitos quadros; falhas detectadas na hora, ao menos um.
func _window(name: String, mark: int, minimum := 20) -> void:
	var slice := frames.slice(mark)
	var worst := 0.0
	for ms in slice:
		worst = maxf(worst, ms)
	waits[name] = {"frames": slice.size(), "frame_ms_max": worst}
	_expect(slice.size() >= minimum and worst < STALL_MS, "interface bloqueada durante " + name)

func _idle() -> bool:
	return main.idle()

func _status(wanted: int) -> Callable:
	return func(): return main.bridge.status == wanted

func _robustness() -> void:
	var initial := _state()
	var expected := JSON.stringify(main._read_json(main.options["expected"]))

	# P05 — o banco preparado tem "quick" na revisão 2, estragada; a 1 é íntegra.
	main.slot = "quick"
	await _press(KEY_F5)  # esta sessão não conhece a revisão gravada: nada é sobrescrito
	_expect(main.last_error == "SAVE_CONFLICT" and _state() == initial, "conflito recusado sem efeito")
	await _press(KEY_F9)
	_expect(main.last_error == "SAVE_CORRUPTED" and _state() == initial, "revisão estragada recusada sem efeito")
	await _press(KEY_F8)  # recuperação explícita
	var damaged: Array = main.last_save.get("damaged", []).map(func(r): return int(r))
	_expect(main.last_error.is_empty() and _state() == expected and _revision() == 1 and damaged == [2], "recuperação explícita da revisão 1")
	await _press(KEY_F)
	await _press(KEY_TAB)
	await _press(KEY_RIGHT)
	await _press(KEY_F5)  # depois da recuperação, grava por cima da mais nova (a 2 fica como evidência)
	_expect(main.last_error.is_empty() and _revision() == 3, "salvar depois da recuperação: revisão 3")
	var saved := _state()
	await _press(KEY_DOWN)
	await _press(KEY_LEFT)
	_expect(_state() != saved, "o jogo avançou depois de salvar")
	await _press(KEY_F9)
	_expect(main.last_error.is_empty() and _state() == saved and _revision() == 3, "carregar restaura a revisão 3")

	main.slot = "fresh"
	var before := _state()
	await _press(KEY_F9)
	_expect(main.last_error == "SAVE_NOT_FOUND" and _state() == before, "slot inexistente recusado sem efeito")
	await _press(KEY_F5)
	_expect(main.last_error.is_empty() and _revision() == 1, "slot novo: revisão 1")
	await _press(KEY_R)
	_expect(_state() == initial, "reiniciar volta ao estado inicial")
	await _press(KEY_F9)
	_expect(main.last_error.is_empty() and _state() == before, "carregar depois de reiniciar")

	# P04 — falhas do host. Prazo curto para os testes; tolerância maior que o atraso simulado.
	main.bridge.timeout_ms = 1500
	main.bridge.grace_ms = 4000

	# Resposta tardia: o pedido 3 é respondido depois do prazo, dentro da tolerância.
	await _connect("delay@3:3000")
	await _press(KEY_F)
	var shown := _state()
	var mark := frames.size()
	_tap(KEY_TAB)
	_expect(await _until(_status(Bridge.Status.UNCERTAIN), 5000), "atraso: prazo vencido vira incerto")
	_expect(_state() == shown, "atraso: a tela mantém o último estado confirmado")
	_tap(KEY_SPACE)  # recusado enquanto há resultado incerto: nada é enviado
	_expect(main.bridge.sent == 3 and main.bridge.refused == 1, "atraso: nada enviado enquanto incerto")
	_expect(await _until(_idle, 8000), "atraso: resposta tardia recebida")
	_window("late-reply", mark)
	_expect(main.bridge.late == 1 and main.entity(main.hero_id)["target"] != null, "atraso: resposta tardia aplicada")
	await _wait_settled()
	_verify()
	await _press(KEY_RIGHT)  # pedido 4: a sequência do host confere, logo nada foi reenviado
	_expect(main.bridge.sent == 4 and main.bridge.ready() and main.last_error != "UNCERTAIN", "atraso: sem reenvio")

	# Host travado: incerto no prazo, fila limitada e descartada sem envio, encerrado após a tolerância.
	await _connect("hang@2")
	shown = _state()
	mark = frames.size()
	_tap(KEY_RIGHT)
	for i in Bridge.MAX_QUEUE + 2:
		_tap(KEY_LEFT)
	_expect(main.bridge.pending() == 1 + Bridge.MAX_QUEUE and main.bridge.refused == 2, "fila limitada a %d" % Bridge.MAX_QUEUE)
	_expect(await _until(_status(Bridge.Status.UNCERTAIN), 5000), "travado: incerto no prazo")
	_expect(main.bridge.dropped == Bridge.MAX_QUEUE and main.bridge.sent == 2, "travado: fila descartada sem envio")
	var pid: int = main.bridge.last_pid
	_expect(await _until(_status(Bridge.Status.UNAVAILABLE), 10000), "travado: indisponível após a tolerância")
	_window("hung-host", mark)
	_expect(await _until(func(): return main.bridge.reaping() == 0 and not OS.is_process_running(pid), 5000), "travado: host encerrado e thread recolhida")
	_tap(KEY_RIGHT)
	_expect(main.bridge.sent == 2 and _state() == shown and main.uncertain.size() == 1, "travado: sem reenvio; tela no último estado confirmado")

	# Fim do processo, resposta parcial e linha fora do protocolo durante o pedido 2.
	for fault in ["exit@2", "partial@2", "garbage@2"]:
		await _connect(fault)
		shown = _state()
		mark = frames.size()
		_tap(KEY_RIGHT)
		_expect(await _until(_status(Bridge.Status.UNAVAILABLE), 5000), fault + ": indisponível")
		_window(fault, mark, 1)
		_expect(main.bridge.sent == 2 and main.uncertain.size() == 1 and main.uncertain[0] == "move" and _state() == shown, fault + ": incerto, sem reenvio, tela intacta")

	# Host encerra sem pedido pendente: detectado sem nada incerto.
	await _connect("exit-after@2")
	await _press(KEY_RIGHT)
	_expect(await _until(_status(Bridge.Status.UNAVAILABLE), 5000) and main.uncertain.is_empty(), "encerramento ocioso detectado")

	# F2: sessão nova no estado inicial; o slot "fresh" já existe e esta sessão não o conhece.
	main.bridge.timeout_ms = 5000
	await _press(KEY_F2)
	_expect(main.bridge.ready() and _state() == initial, "F2 reconecta no estado inicial")
	await _press(KEY_F5)
	_expect(main.last_error == "SAVE_CONFLICT", "sessão nova não sobrescreve sem pedido explícito")
	await _press(KEY_F5, true)
	_expect(main.last_error.is_empty() and _revision() == 2, "Shift+F5 substitui explicitamente: revisão 2")
	await _press(KEY_F9)
	_expect(main.last_error.is_empty() and _state() == initial and _revision() == 2, "carregar a revisão 2")

	# Saída do jogo com pedido pendente: o encerramento não espera o host travado.
	await _connect("hang@2")
	_tap(KEY_RIGHT)
	await _frames(2)
	pid = main.bridge.last_pid
	var started := Time.get_ticks_msec()
	main.bridge.stop()
	var stop_ms := Time.get_ticks_msec() - started
	waits["stop-with-pending"] = {"ms": stop_ms}
	_expect(stop_ms < 2500 and main.bridge.reaping() == 0 and not OS.is_process_running(pid), "saída com pedido pendente em %d ms" % stop_ms)
	main.bridge.timeout_ms = 5000
	await _connect("")

func _screenshot() -> void:
	await _frames(6)
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png(main.options["screenshot"])

func _finish() -> void:
	var hero: Dictionary = main.entity(main.hero_id)
	main.result_line = ""
	main.send({"op": "result"}, "result")
	_expect(await _until(func(): return not main.result_line.is_empty() or not main.bridge.ready()), "resultado do Core")
	var raw := FileAccess.open(main.options["report"] + ".result", FileAccess.WRITE)
	raw.store_line(main.result_line)
	raw.close()
	var sorted := frames.slice(10)
	sorted.sort()
	var total := 0.0
	for ms in sorted:
		total += ms
	var report := {
		"suite": main.options.get("suite", "play"),
		"actions": actions, "checks": checks, "mismatches": mismatches, "rejections": main.rejections,
		"hero_alive": hero.get("alive", false), "hero_level": hero.get("level", "0"), "creatures_left": _living().size(),
		"frames": sorted.size(), "frame_ms_average": total / maxi(1, sorted.size()),
		"frame_ms_p95": sorted[int(sorted.size() * 0.95)] if not sorted.is_empty() else 0.0,
		"frame_ms_max": sorted[-1] if not sorted.is_empty() else 0.0,
		"waits": waits,
		"ipc": {"sent": main.bridge.sent, "refused": main.bridge.refused, "dropped": main.bridge.dropped, "late": main.bridge.late},
		"video_adapter": RenderingServer.get_video_adapter_name(), "godot": Engine.get_version_info()["string"],
	}
	var file := FileAccess.open(main.options["report"], FileAccess.WRITE)
	file.store_line(JSON.stringify(report))
	file.close()
	print("autoplay: %d ações, %d verificações, %d divergências" % [actions, checks, mismatches.size()])
	for line in mismatches:
		print("  divergência ", line)
	get_tree().quit(0 if mismatches.is_empty() else 1)
