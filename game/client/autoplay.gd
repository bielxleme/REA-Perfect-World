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
# --suite movement (LOTE-044): movimento contínuo (M01), câmera (M02) e robustez (M03): cadência igual em
#   qualquer FPS, teclas simultâneas, perda de foco, host incerto/indisponível sem fila nem reenvio.

const Bridge := preload("res://bridge.gd")
const Movement := preload("res://movement.gd")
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

func _send_input(event: InputEvent, after: InputEvent = null) -> void:
	actions += 1
	Input.parse_input_event(event)
	if after != null:
		Input.parse_input_event(after)  # toque: solta a tecla no mesmo quadro (um passo, LOTE-044)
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
	if main.MOVES.has(key):  # tecla de movimento: toque = pressionar e soltar
		var release := InputEventKey.new()
		release.keycode = key
		release.pressed = false
		await _send_input(event, release)
		return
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
		_expect(view["tag"].text == "%s  %s/%s" % [main.tag_name(e), e["health"], e["maxHealth"]], "rótulo de " + e["id"])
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
	await _suite(main.options.get("suite", "play"))
	_finish()

func _suite(suite: String) -> void:
	match suite:
		"robustness":
			await _robustness()
		"movement":
			await _movement()
		_:
			await _play()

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
	_tap(KEY_TAB)  # pedidos diretos: o movimento contínuo nunca enfileira (testado na suíte movement)
	for i in Bridge.MAX_QUEUE + 2:
		_tap(KEY_TAB)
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
	# Sem esperar o canal ficar livre: o fim do processo pode ser visto no mesmo quadro da resposta.
	shown = _state()
	_tap(KEY_RIGHT)
	_key(KEY_RIGHT, false)  # toque: um passo só
	_expect(await _until(_status(Bridge.Status.UNAVAILABLE), 5000) and main.uncertain.is_empty(), "encerramento ocioso detectado")
	await _wait_settled()
	_verify()
	_expect(_state() != shown, "a resposta anterior ao encerramento foi aplicada")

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

var hold_steps := 0

func _key(key: Key, pressed: bool) -> void:
	var event := InputEventKey.new()
	event.keycode = key
	event.pressed = pressed
	Input.parse_input_event(event)

func _mouse(button: MouseButton, pressed := true) -> void:
	var event := InputEventMouseButton.new()
	event.button_index = button
	event.pressed = pressed
	Input.parse_input_event(event)

func _wait_ms(ms: int) -> void:
	var until := Time.get_ticks_msec() + ms
	while Time.get_ticks_msec() < until:
		await get_tree().process_frame

func _cell() -> Vector2i:
	var hero: Dictionary = main.entity(main.hero_id)
	return Vector2i(int(hero["x"]), int(hero["y"]))

# Solta todas as teclas e espera o host e a animação assentarem.
func _settle() -> void:
	for key in main.held.keys():
		_key(key, false)
	await _frames(2)
	_expect(await _until(_idle), "o Core não respondeu")
	await _wait_settled()

func _movement() -> void:
	var step_ms: float = main.mover.step_ms
	# Lógica pura (sem host): direção relativa à câmera, 8 vias, e cadência independente do FPS.
	var cases := [[Vector2i(0, -1), 0.0, Vector2i(0, -1)], [Vector2i(0, 1), 0.0, Vector2i(0, 1)], [Vector2i(-1, 0), 0.0, Vector2i(-1, 0)],
		[Vector2i(1, 0), 0.0, Vector2i(1, 0)], [Vector2i(1, -1), 0.0, Vector2i(1, -1)], [Vector2i(0, -1), PI / 2, Vector2i(-1, 0)],
		[Vector2i(0, -1), PI / 4, Vector2i(-1, -1)], [Vector2i(0, -1), PI, Vector2i(0, 1)], [Vector2i.ZERO, 1.0, Vector2i.ZERO]]
	for c in cases:
		_expect(Movement.direction(c[0], c[1]) == c[2], "direção %s com giro %.2f" % [c[0], c[1]])
	var counts := {}
	for dir in [Vector2i(1, 0), Vector2i(1, 1)]:
		var expected := 10000.0 / step_ms  # células em 10 s, igual para qualquer direção
		for fps in [20, 30, 60, 144, 240]:
			var m := Movement.new()
			m.step_ms = step_ms
			var n := 0
			for i in fps * 10:
				if m.tick(1.0 / fps, dir, true):
					n += 1
			var distance := n * Vector2(dir).length()
			counts["%s@%d" % [dir, fps]] = n
			_expect(absf(distance - expected) <= 2.5, "cadência %s a %d FPS: %.1f células, esperado %.1f" % [dir, fps, distance, expected])
	var blocked := Movement.new()
	blocked.step_ms = step_ms
	for i in 300:
		blocked.tick(1.0 / 60.0, Vector2i(1, 0), false)
	var burst := 0
	for i in 30:
		if blocked.tick(1.0 / 60.0, Vector2i(1, 0), true):
			burst += 1
	_expect(burst <= 4, "depois de bloqueado não há rajada: %d passos em 0,5 s" % burst)
	var tap := Movement.new()
	tap.step_ms = step_ms
	_expect(tap.tick(0.016, Vector2i(1, 0), true) and not tap.tick(0.016, Vector2i(1, 0), true), "um toque gera um passo na hora")
	tap.tick(0.016, Vector2i.ZERO, true)
	_expect(not tap.tick(0.016, Vector2i(1, 0), true), "soltar não perdoa a dívida: toques rápidos não vencem a cadência")
	for i in 20:
		tap.tick(0.016, Vector2i.ZERO, true)  # 320 ms soltado > um passo
	_expect(tap.tick(0.016, Vector2i(1, 0), true), "passada a cadência, o próximo toque sai na hora")

	# LOTE-044-R1: fluidez. Simula o IPC (resposta após `latency` ms) e o seguidor visual a 60 FPS.
	var flow := {}
	for latency in [10.0, 40.0, 70.0]:
		var m := Movement.new()
		m.step_ms = step_ms
		m.latency_ms = latency
		var pos := Vector3(0.5, 0, 0.5)
		var goal := pos
		var reply_at := -1.0
		var busy := false
		var idle_frames := 0
		var frames := 0
		var cells := 0
		var changes := []  # espera até o primeiro passo na nova direção
		var dirs := [Vector2i(1, 0), Vector2i(1, 1), Vector2i(0, 1), Vector2i(-1, 1)]
		var now := 0.0
		var dir_index := 0
		var change_at := -1.0
		for f in 60 * 12:
			now += 1000.0 / 60.0
			if f > 0 and f % 120 == 0:  # troca de direção a cada 2 s, no meio do movimento
				dir_index = (dir_index + 1) % dirs.size()
				change_at = now
			var dir: Vector2i = dirs[dir_index]
			if busy and now >= reply_at:
				busy = false
			if m.tick(1.0 / 60.0, dir, not busy):
				busy = true
				reply_at = now + latency
				goal += Vector3(dir.x, 0, dir.y)
				cells += 1
				if change_at >= 0.0:
					changes.append(now - change_at)
					change_at = -1.0
			var before := pos
			pos = Movement.follow(pos, goal, m.cells_per_second(), 1.0 / 60.0)
			_expect(pos.distance_to(goal) <= before.distance_to(goal) + 0.0001, "o seguidor nunca se afasta nem ultrapassa o destino")
			if f > 30:
				frames += 1
				if pos.is_equal_approx(goal):
					idle_frames += 1
		var worst := 0.0
		for c in changes:
			worst = maxf(worst, c)
		var rest := float(idle_frames) / frames
		flow["lat%d" % int(latency)] = {"idle_ratio": snappedf(rest, 0.001), "worst_turn_ms": snappedf(worst, 0.1), "cells": cells}
		_expect(rest <= 0.06, "fluidez com IPC de %d ms: parado em %.1f%% dos quadros" % [latency, rest * 100.0])
		_expect(worst <= step_ms * 1.5 + 20.0, "resposta à troca de direção com IPC de %d ms: %.0f ms" % [latency, worst])
	counts["flow"] = flow

	# Com o host: tocar, segurar, soltar.
	await _press(KEY_R)
	var base := _cell()
	var s0: int = main.steps
	await _press(KEY_RIGHT)
	_expect(_cell() == base + Vector2i(1, 0) and main.steps == s0 + 1, "um toque = um passo")
	base = _cell()
	s0 = main.steps
	_key(KEY_RIGHT, true)
	await _wait_ms(800)
	var during: int = main.steps - s0
	_key(KEY_RIGHT, false)
	await _settle()
	hold_steps = main.steps - s0
	_expect(hold_steps >= 3 and hold_steps <= 7 and _cell() == base + Vector2i(hold_steps, 0), "segurar repete o passo (%d passos)" % hold_steps)
	_expect(during <= hold_steps and main.bridge.refused == 0 and main.bridge.dropped == 0, "sem fila nem recusas durante o movimento")
	await _wait_ms(400)
	_expect(main.steps - s0 == hold_steps and main.bridge.idle(), "soltar a tecla interrompe o movimento")

	# Teclas simultâneas: diagonal; opostas se anulam; sem vantagem de velocidade.
	await _press(KEY_R)
	base = _cell()
	_key(KEY_D, true)
	_key(KEY_S, true)
	await _wait_ms(450)
	await _settle()
	var moved := _cell() - base
	_expect(moved.x == moved.y and moved.x >= 1 and moved.x <= 3, "D+S anda na diagonal: %s" % moved)
	await _press(KEY_R)
	s0 = main.steps
	_key(KEY_A, true)
	_key(KEY_D, true)
	await _wait_ms(300)
	await _settle()
	_expect(main.steps == s0, "teclas opostas se anulam")

	# Câmera: giro pelo botão direito, zoom limitado e movimento relativo à câmera.
	await _press(KEY_R)
	var before: float = main.yaw
	var motion := InputEventMouseMotion.new()
	motion.relative = Vector2(-196.35, 0.0)
	Input.parse_input_event(motion)
	await _frames(2)
	_expect(is_equal_approx(main.yaw, before), "sem o botão de giro, o mouse não gira a câmera")
	_mouse(MOUSE_BUTTON_RIGHT)
	Input.parse_input_event(motion)
	_mouse(MOUSE_BUTTON_RIGHT, false)
	await _frames(2)
	_expect(absf(main.yaw - PI / 2) < 0.02, "botão direito + mouse gira a câmera: %.3f" % main.yaw)
	var low: float = main._cfg("camera", "zoom_min", 5.0)
	var high: float = main._cfg("camera", "zoom_max", 16.0)
	for i in 40:
		_mouse(MOUSE_BUTTON_WHEEL_UP)
	await _frames(2)
	_expect(is_equal_approx(main.zoom, low), "zoom mínimo respeitado")
	for i in 40:
		_mouse(MOUSE_BUTTON_WHEEL_DOWN)
	await _frames(2)
	_expect(is_equal_approx(main.zoom, high), "zoom máximo respeitado")
	base = _cell()
	await _press(KEY_UP)  # "frente" com a câmera girada 90°: o personagem anda para -x
	_expect(_cell() == base + Vector2i(-1, 0), "movimento coerente com a câmera: %s" % (_cell() - base))
	var hero_node: Node3D = main.views[main.hero_id]["node"]
	_expect(await _until(func(): return main.camera.position.distance_to(hero_node.position + main._camera_offset()) < 0.1, 8000), "a câmera acompanha o personagem")
	_expect(main.camera.position.x > hero_node.position.x + 3.0, "a câmera ficou do lado girado")
	main.yaw = 0.0

	# Perda de foco: nada mais é gerado, mesmo sem o evento de soltar a tecla.
	await _press(KEY_R)
	s0 = main.steps
	_key(KEY_RIGHT, true)
	await _wait_ms(300)
	main.notification(NOTIFICATION_APPLICATION_FOCUS_OUT)
	_expect(main.held.is_empty(), "perda de foco solta as teclas")
	await _settle()
	var after: int = main.steps
	await _wait_ms(400)
	_expect(main.steps == after and after > s0, "perda de foco interrompe a geração de passos")

	# Host que trava no meio do movimento: um pedido em voo, nada na fila, nada reenviado, teclas soltas.
	main.bridge.timeout_ms = 1500
	main.bridge.grace_ms = 4000
	await _connect("hang@3")
	s0 = main.steps
	_key(KEY_RIGHT, true)
	_expect(await _until(func(): return main.bridge.sent == 3, 5000), "o terceiro passo chegou ao host")
	await _wait_ms(300)
	_expect(main.bridge.pending() == 1 and main.bridge.refused == 0, "host travado: um pedido em voo e nenhuma fila")
	_expect(await _until(_status(Bridge.Status.UNCERTAIN), 5000), "host travado: resultado incerto")
	_expect(main.held.is_empty() and main.steps == s0 + 2, "incerto: movimento interrompido")
	await _wait_ms(500)
	_expect(main.bridge.sent == 3 and main.bridge.refused == 0 and main.bridge.dropped == 0, "incerto: nada enviado nem reenviado")
	_expect(await _until(_status(Bridge.Status.UNAVAILABLE), 10000), "host travado: indisponível")
	_key(KEY_DOWN, true)  # com o host indisponível, segurar a tecla não gera nada
	await _wait_ms(400)
	_key(KEY_DOWN, false)
	_expect(main.bridge.sent == 3 and main.bridge.refused == 0, "indisponível: nenhum pedido gerado")
	main.bridge.timeout_ms = 5000
	main.bridge.grace_ms = 10000
	await _connect("")

	# Um passo recusado pelo Core (fora do mundo) não é repetido a cada intervalo.
	await _press(KEY_R)
	var r0: int = main.rejections.size()
	_key(KEY_LEFT, true)
	await _wait_ms(900)
	await _settle()
	_expect(main.rejections.size() == r0 + 1 and _cell().x == 0, "passo recusado não é repetido: %d recusas" % (main.rejections.size() - r0))
	counts["hold_steps"] = hold_steps
	waits["movement"] = counts

# Campos próprios de outra suíte no relatório.
func _extra() -> Dictionary:
	return {}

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
		"waits": waits, "steps": main.steps, "hold_steps": hold_steps,
		"ipc": {"sent": main.bridge.sent, "refused": main.bridge.refused, "dropped": main.bridge.dropped, "late": main.bridge.late},
		"video_adapter": RenderingServer.get_video_adapter_name(), "godot": Engine.get_version_info()["string"],
	}
	report.merge(_extra())
	var file := FileAccess.open(main.options["report"], FileAccess.WRITE)
	file.store_line(JSON.stringify(report))
	file.close()
	print("autoplay: %d ações, %d verificações, %d divergências" % [actions, checks, mismatches.size()])
	for line in mismatches:
		print("  divergência ", line)
	get_tree().quit(0 if mismatches.is_empty() else 1)
