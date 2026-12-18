extends "res://autoplay.gd"
# Verificação do cliente do espaço contínuo (LOTE-045-A). Os ticks são chamados aqui (main.manual), sem relógio, para
# o resultado do Core ser o mesmo em qualquer máquina; só as medidas de tempo usam o relógio do motor.
#
# --suite play (padrão): a demonstração, do início à última criatura.
# --suite spatial: previsão contra o Core, resposta visual e do Core com o IPC atrasado, foco, host travado, rajadas.
# --suite persistence: salvar, carregar e migrar pela interface. Requer --saves e --expected (tools/test_client.py).

const Prediction := preload("res://prediction.gd")
const RANDOM_TICKS := 10000
const IPC_MS: Array[int] = [0, 10, 40, 70]
const VISUAL_P95_MS := 50.0
const VISUAL_MAX_MS := 67.0

var latency := {}
var extra := {}

func _extra() -> Dictionary:
	return {"latency": latency, "spatial": extra, "divergences": main.predictor.divergences, "compared": main.predictor.compared}

func _suite(suite: String) -> void:
	match suite:
		"spatial":
			await _spatial()
		"persistence":
			await _persistence()
		_:
			await _demonstration()

func _hero() -> Dictionary:
	return main.entity(main.hero_id)

# Chama ticks; no limite da previsão, espera a resposta do Core.
func _ticks(count: int) -> void:
	for i in count:
		if not await _until(main.tick, 10000):
			_expect(false, "o tick não avançou")
			return

func _sync() -> void:
	_expect(await _until(_idle), "o Core não respondeu")
	await _frames(1)
	await _wait_settled()

func _send_input(event: InputEvent, after: InputEvent = null) -> void:
	actions += 1
	Input.parse_input_event(event)
	if after != null:
		Input.parse_input_event(after)
	await _frames(2)
	if main.active:
		await _ticks(1)
	await _sync()
	_verify()

func _hold(keys: Array, count: int) -> void:
	for key in keys:
		_key(key, true)
	await _frames(2)
	await _ticks(count)
	for key in keys:
		_key(key, false)
	await _frames(2)
	await _ticks(1)
	await _sync()

func _gap(hero: Dictionary, target: Dictionary) -> float:
	return main.cell_position(hero).distance_to(main.cell_position(target))

func _demonstration() -> void:
	await _press(KEY_SPACE)
	_expect(main.last_error == "NO_TARGET", "atacar sem alvo é recusado")
	await _press(KEY_F)
	await _press(KEY_F)
	_expect(main.last_error == "NOT_READY" and _hero()["weapon"] != null and _hero()["armor"] == null, "a segunda ação espera o intervalo")
	await _ticks(30)
	await _press(KEY_F)
	_expect(main.last_error.is_empty() and _hero()["armor"] != null, "depois do intervalo, a ação vale")
	var first: String = _living()[0]["id"]
	await _click(first)
	_expect(_hero()["target"] == first, "alvo por clique")
	var shot := false
	var ranged := false
	while actions < MAX_ACTIONS and not _living().is_empty() and _hero()["alive"] and main.bridge.ready():
		var hero := _hero()
		var target: Dictionary = main.entity(hero["target"])
		if target.is_empty() or not target["alive"]:
			await _press(KEY_TAB)
			continue
		var gap := _gap(hero, target)
		var wait := int(hero["readyAt"]) - int(main.state["tick"])
		if gap > (4.2 if not ranged else 1.4):
			actions += 1
			await _hold(_keys(hero, target), 6)
			continue
		if wait > 0:
			await _ticks(wait)
			await _sync()
			continue
		if int(hero["healthPermille"]) < 600 and int(hero["energyPermille"]) > 250:
			await _press(KEY_3)
		elif int(hero["healthPermille"]) < 450 and hero["inventory"].any(func(i): return i["slot"] == "consumable"):
			await _press(KEY_C)
		elif not ranged:
			await _press(KEY_2)
			ranged = main.last_error.is_empty()
		else:
			await _press(KEY_SPACE)
			if not shot and main.options.has("screenshot") and main.last_error.is_empty():
				shot = true
				await _screenshot()
	_expect(ranged, "habilidade de dano usada")
	_expect(main.uncertain.is_empty() and main.bridge.ready(), "o Core ficou indisponível durante a demonstração")
	_expect(main.predictor.divergences == 0, "previsão diferente do Core: %d" % main.predictor.divergences)

func _keys(hero: Dictionary, target: Dictionary) -> Array:
	var to: Vector3 = main.cell_position(target) - main.cell_position(hero)
	var keys := []
	if absf(to.x) > 0.5:
		keys.append(KEY_D if to.x > 0 else KEY_A)
	if absf(to.z) > 0.5:
		keys.append(KEY_S if to.z > 0 else KEY_W)
	return keys

# --- Suíte spatial ---

func _spatial() -> void:
	_pure()
	await _against_core()
	for ms in IPC_MS:
		await _response(ms)
	await _last_key_wins()
	await _focus()
	await _stall()
	await _late()
	await _hung()

func _body(heading := 0, moving := true) -> Dictionary:
	return {"x": 5_000_000, "y": 5_000_000, "z": 0, "restX": 0, "restY": 0, "heading": heading, "moving": moving, "speed": 5_555_556}

func _pure() -> void:
	for case in [[Vector2i(1, 0), 0.0, 0], [Vector2i(0, 1), 0.0, 64], [Vector2i(-1, 0), 0.0, 128], [Vector2i(0, -1), 0.0, 192],
			[Vector2i(1, 1), 0.0, 32], [Vector2i(0, -1), PI / 2, 128], [Vector2i(1, 0), -0.3, 12], [Vector2i.ZERO, 1.0, -1]]:
		_expect(Prediction.heading(case[0], case[1]) == case[2], "direção %s com giro %.2f: %d" % [case[0], case[1], Prediction.heading(case[0], case[1])])
	for heading in Prediction.HEADINGS:
		var there := _body(heading)
		for i in 20:
			there = Prediction.advance(there, 10, 10)
		there["heading"] = (heading + 128) % Prediction.HEADINGS
		for i in 20:
			there = Prediction.advance(there, 10, 10)
		_expect(there["x"] == 5_000_000 and there["y"] == 5_000_000 and there["restX"] == 0 and there["restY"] == 0, "ida e volta exata na direção %d" % heading)

	# As mesmas intenções por tick dão o mesmo resultado em qualquer FPS; o motor só decide em que quadro o tick cai.
	var reference := ""
	for fps in [20, 30, 60, 144, 240]:
		var p := Prediction.new()
		p.reset(_body(0, false), 0, {"width": 10, "height": 10})
		var clock := 0.0
		var done := 0
		for frame in fps * 12:
			clock += 1.0 / fps
			var due := mini(main.MAX_STEPS, int(clock * Prediction.RATE + 1e-6) - done)
			for i in due:
				if done < 300:
					var none: Array[Dictionary] = []
					p.step((done * 37) % 256 if done % 5 else Prediction.STOPPED, none, "hero")
					p.take()
					p.confirm(p.body, p.tick)
				done += 1
		var result := "%d %s" % [p.tick, JSON.stringify(p.body)]
		if reference.is_empty():
			reference = result
		_expect(p.tick == 300 and result == reference and p.divergences == 0, "resultado a %d FPS: %s" % [fps, result])

	# Limites: no máximo MAX_LEAD ticks à frente; cada tick sai uma vez; a intenção mais recente vale.
	var q := Prediction.new()
	q.reset(_body(0, false), 100, {"width": 10, "height": 10})
	var none: Array[Dictionary] = []
	for i in 50:
		q.step(i % 256, none, "hero")
	_expect(q.lead() == Prediction.MAX_LEAD and q.unsent.size() == Prediction.MAX_LEAD, "a previsão para em %d ticks" % q.lead())
	var request := q.take()
	_expect(request["from"] == 100 and request["ticks"] == 8 and request["commands"].size() == 8 and q.unsent.is_empty(), "um lote com todos os ticks")
	_expect(not q.step(200, none, "hero") and q.in_flight() == 8, "sem resposta, nada é acumulado")
	q.confirm(q.body, 108)
	q.step(200, none, "hero")
	request = q.take()
	_expect(request["from"] == 108 and request["ticks"] == 1 and request["commands"] == [{"type": "steer", "entity": "hero", "heading": 200, "at": 0}],
		"depois da resposta, só a intenção atual")
	q.step(7, none, "hero")
	q.discard()
	_expect(q.tick == 109 and q.unsent.is_empty() and q.intent == 200, "descartar volta ao último tick pedido")

# 10.000 ticks com entradas aleatórias: a previsão é igual ao Core em todos.
func _against_core() -> void:
	var random := RandomNumberGenerator.new()
	random.seed = 45
	var fps := Engine.max_fps
	Engine.max_fps = 240
	var start: int = main.predictor.tick
	var keys := [KEY_W, KEY_A, KEY_S, KEY_D]
	while main.predictor.tick - start < RANDOM_TICKS and _hero()["alive"] and main.bridge.ready():
		if random.randf() < 0.3:
			var key: Key = keys[random.randi() % 4]
			if main.held.has(key):
				main.held.erase(key)
			else:
				main.held[key] = true
		main.yaw = wrapf(main.yaw + random.randf_range(-0.2, 0.2), -PI, PI)
		await _ticks(1)
		if not _hero()["alive"]:  # derrotado pelas criaturas: recomeça e continua contando
			await _sync()
			var done: int = main.predictor.tick - start
			main.send({"op": "restart"}, "restart")
			await _sync()
			start = main.predictor.tick - done
	main.held.clear()
	await _ticks(1)
	await _sync()
	Engine.max_fps = fps
	main.yaw = 0.0
	extra["random_ticks"] = main.predictor.tick - start
	extra["random_compared"] = main.predictor.compared
	extra["random_divergences"] = main.predictor.divergences
	extra["random_defeats"] = main.predictor.defeats
	_expect(extra["random_ticks"] >= RANDOM_TICKS, "ticks aleatórios: %d" % extra["random_ticks"])
	_verify()

func _stats(samples: Array[float]) -> Dictionary:
	var sorted := samples.duplicate()
	sorted.sort()
	if sorted.is_empty():
		return {"count": 0, "median": 0.0, "p95": 0.0, "max": 0.0}
	return {"count": sorted.size(), "median": snappedf(sorted[sorted.size() / 2], 0.1),
		"p95": snappedf(sorted[mini(sorted.size() - 1, int(sorted.size() * 0.95))], 0.1), "max": snappedf(sorted[-1], 0.1)}

# WASD alternado com o IPC atrasado: a tela responde sem esperar o Core; o Core confirma depois, medido à parte.
func _response(ms: int) -> void:
	await _connect("latency@1:%d" % ms if ms > 0 else "")
	main.visual_ms.clear()
	main.core_ms.clear()
	main.frozen_ticks = 0
	var sent: int = main.bridge.sent
	var from_tick: int = main.predictor.tick
	var started := Time.get_ticks_msec()
	var mark := frames.size()
	main.manual = false
	var keys := [KEY_D, KEY_S, KEY_A, KEY_W]
	for i in 32:
		main.pressed_usec = Time.get_ticks_usec()
		_key(keys[i % 4], true)
		await _wait_ms(95 + (i * 37) % 60)
		main.pressed_usec = Time.get_ticks_usec()
		_key(keys[i % 4], false)
		if i % 3 == 0:
			await _wait_ms(45)
	await _wait_ms(200)
	main.manual = true
	var elapsed := Time.get_ticks_msec() - started
	var ticks: int = main.predictor.tick - from_tick
	await _until(_idle)
	var window := frames.slice(mark)
	window.sort()
	var measured := {"visual_ms": _stats(main.visual_ms), "core_ms": _stats(main.core_ms), "requests_per_s": snappedf((main.bridge.sent - sent) * 1000.0 / elapsed, 0.1),
		"ticks_per_s": snappedf(ticks * 1000.0 / elapsed, 0.1), "frozen_ticks": main.frozen_ticks, "frame_ms_p95": snappedf(window[int(window.size() * 0.95)], 0.1)}
	latency["ipc%d" % ms] = measured
	_expect(measured["visual_ms"]["count"] >= 25, "amostras visuais com IPC de %d ms: %s" % [ms, measured])
	_expect(measured["visual_ms"]["p95"] <= VISUAL_P95_MS and measured["visual_ms"]["max"] <= VISUAL_MAX_MS, "resposta visual com IPC de %d ms: %s" % [ms, measured])
	_expect(measured["core_ms"]["count"] >= 25 and measured["core_ms"]["median"] >= ms, "confirmação do Core com IPC de %d ms: %s" % [ms, measured])
	_expect(measured["requests_per_s"] <= 30.5, "pedidos por segundo: %s" % measured)
	_expect(main.predictor.divergences == 0 and main.bridge.refused == 0 and main.bridge.dropped == 0, "sem divergência nem recusa com IPC de %d ms" % ms)
	await _sync()

func _last_key_wins() -> void:
	await _connect("")
	_key(KEY_D, true)
	await _frames(2)
	await _ticks(5)
	_key(KEY_A, true)  # sem soltar D
	await _frames(2)
	var x: int = main.predictor.body["x"]
	await _ticks(1)
	_expect(main.predictor.body["x"] < x, "a tecla mais nova inverte o sentido no tick seguinte")
	_key(KEY_A, false)
	await _frames(2)
	x = main.predictor.body["x"]
	await _ticks(1)
	_expect(main.predictor.body["x"] > x, "ao soltá-la, vale a que continua segurada")
	_key(KEY_D, false)
	await _frames(2)
	await _ticks(1)
	await _sync()
	x = int(_hero()["x"])
	await _ticks(10)
	await _sync()
	_expect(int(_hero()["x"]) == x and not _hero()["moving"], "soltar para o personagem")

# Perda de foco: a tela para na hora; o Core só termina o pedido que já estava em trânsito.
func _focus() -> void:
	var residuals := []
	for turn in 6:
		await _connect("latency@1:70")
		_key(KEY_D if turn % 2 == 0 else KEY_S, true)
		await _frames(2)
		main.manual = false
		await _wait_ms(260 + turn * 17)
		var node: Node3D = main.views[main.hero_id]["node"]
		var shown: Vector3 = node.position
		var confirmed: int = main.predictor.confirmed_tick
		var sent: int = main.bridge.sent
		main.notification(NOTIFICATION_APPLICATION_FOCUS_OUT)
		var residual: int = main.residual_ticks
		residuals.append(residual)
		_expect(main.held.is_empty() and main.predictor.unsent.is_empty(), "foco perdido: nada por enviar")
		_expect(residual <= Prediction.MAX_BATCH, "foco perdido: %d ticks em trânsito" % residual)
		var ahead := 0.0
		for i in 30:
			await get_tree().process_frame
			ahead = maxf(ahead, node.position.x - shown.x + node.position.z - shown.z)
		# O quadro em que o foco cai ainda pode completar o deslocamento do tick já desenhado pela metade.
		_expect(ahead <= 0.19, "foco perdido: a tela ainda andou %.3f m" % ahead)
		_expect(await _until(_idle), "foco perdido: o pedido em trânsito terminou")
		await _wait_ms(150)
		_expect(int(main.state["tick"]) == confirmed + residual and main.bridge.sent == sent, "foco perdido: o Core andou só os %d ticks já pedidos" % residual)
		_expect(node.position.distance_to(main.cell_position(_hero())) < 0.01, "foco perdido: a tela assenta na posição confirmada")
		var at := Vector2i(int(_hero()["x"]), int(_hero()["y"]))
		main.notification(NOTIFICATION_APPLICATION_FOCUS_IN)
		await _wait_ms(300)
		main.manual = true
		await _until(_idle)
		_expect(Vector2i(int(_hero()["x"]), int(_hero()["y"])) == at and not _hero()["moving"], "ao voltar, o personagem continua parado")
		_expect(int(main.state["tick"]) > confirmed + residual and main.predictor.divergences == 0, "ao voltar, o mundo continua")
		_key(KEY_D, false)
		_key(KEY_S, false)
		await _frames(2)
	extra["focus_residual_ticks"] = residuals

# Um engasgo do quadro não vira rajada: no máximo MAX_STEPS ticks por quadro, e o resto do tempo é descartado.
func _stall() -> void:
	await _connect("")
	_key(KEY_D, true)
	await _frames(2)
	main.manual = false
	await _wait_ms(200)
	var tick: int = main.predictor.tick
	OS.delay_msec(700)
	await _frames(2)
	extra["stall_ticks"] = main.predictor.tick - tick
	_expect(extra["stall_ticks"] <= 2 * main.MAX_STEPS, "engasgo de 700 ms: %d ticks" % extra["stall_ticks"])
	main.manual = true
	_key(KEY_D, false)
	await _frames(2)
	await _ticks(1)
	await _sync()
	_expect(main.predictor.divergences == 0, "engasgo: sem divergência")

# Resposta tardia: incerto, tela no estado confirmado, nada reenviado; a resposta é aplicada e o jogo segue.
func _late() -> void:
	main.bridge.timeout_ms = 1500
	main.bridge.grace_ms = 4000
	await _connect("delay@4:3000")
	_key(KEY_D, true)
	await _frames(2)
	main.manual = false
	_expect(await _until(_status(Bridge.Status.UNCERTAIN), 6000), "resposta tardia: incerto no prazo")
	var sent: int = main.bridge.sent
	var mark := frames.size()
	_expect(sent == 4 and main.held.is_empty(), "resposta tardia: %d pedidos" % sent)
	await _wait_ms(500)
	_expect(main.bridge.sent == 4 and main.predictor.position().is_equal_approx(main.cell_position(_hero())), "incerto: só o estado confirmado na tela")
	_expect(await _until(func(): return main.bridge.late == 1, 8000), "a resposta tardia chegou")
	_window("spatial-late", mark)
	await _wait_ms(300)
	main.manual = true
	await _until(_idle)
	_expect(main.bridge.sent > 4 and main.bridge.ready() and main.predictor.divergences == 0, "depois da resposta tardia o jogo segue sem reenvio")
	_key(KEY_D, false)
	await _frames(2)

func _hung() -> void:
	await _connect("hang@4")
	_key(KEY_D, true)
	await _frames(2)
	main.manual = false
	_expect(await _until(func(): return main.bridge.sent == 4, 5000), "o host travou com um pedido em trânsito")
	var mark := frames.size()
	var confirmed: int = main.predictor.confirmed_tick
	await _wait_ms(800)
	_expect(main.predictor.tick - confirmed <= Prediction.MAX_LEAD and main.predictor.frozen(), "host travado: %d ticks à frente" % (main.predictor.tick - confirmed))
	_expect(main.bridge.pending() == 1 and main.bridge.sent == 4 and main.bridge.refused == 0, "host travado: um pedido, nenhuma fila")
	_expect(await _until(_status(Bridge.Status.UNAVAILABLE), 10000), "host travado: indisponível")
	_window("spatial-hung", mark)
	await _wait_ms(400)
	_expect(main.views[main.hero_id]["node"].position.distance_to(main.cell_position(_hero())) < 0.01 and int(main.state["tick"]) == confirmed,
		"indisponível: a tela mostra a última posição confirmada")
	_key(KEY_S, true)
	await _wait_ms(300)
	_expect(main.bridge.sent == 4 and not main.active, "indisponível: nada é gerado")
	main.manual = true
	for key in [KEY_D, KEY_S]:
		_key(key, false)
	main.bridge.timeout_ms = 5000
	main.bridge.grace_ms = 10000
	await _connect("")
	_verify()

# --- Suíte persistence ---

func _persistence() -> void:
	var expected: Dictionary = main._read_json(main.options["expected"])
	var kept := ["id", "health", "energy", "experience", "level", "target", "weapon", "armor", "accessory", "inventory", "alive"]
	var initial := _state()
	main.load_slot()
	await _until(_idle)
	_expect(main.last_error == "SAVE_NOT_FOUND" and _state() == initial, "sem save espacial, nada muda")
	main.slot = "quick"
	main.load_slot()
	await _until(_idle)
	_expect(main.last_error == "SAVE_NEEDS_MIGRATION" and _state() == initial, "o save da grade pede migração explícita")
	main.slot = "field"
	_tap(KEY_F7)
	await _frames(2)
	await _sync()
	_expect(main.last_error.is_empty() and _revision() == 1 and main.last_save.get("migratedFrom") == "quick", "F7 migra para outro slot")
	for old in expected["entities"]:
		var now: Dictionary = main.entity(old["id"])
		for key in kept:
			_expect(now[key] == old[key], "migração preserva %s de %s" % [key, old["id"]])
		_expect(int(now["x"]) == int(old["x"]) * Prediction.UNIT + Prediction.EDGE and int(now["y"]) == int(old["y"]) * Prediction.UNIT + Prediction.EDGE, "posição de " + old["id"])
	_verify()
	_tap(KEY_F7)
	await _frames(2)
	await _until(_idle)
	_expect(main.last_error == "SAVE_CONFLICT", "migrar de novo não sobrescreve")
	await _hold([KEY_D, KEY_S], 7)
	_tap(KEY_F5)
	await _frames(2)
	await _sync()
	_expect(main.last_error.is_empty() and _revision() == 2, "salvar depois de migrar: revisão 2")
	var saved := _state()
	await _hold([KEY_A], 9)
	_expect(_state() != saved, "o jogo avançou depois de salvar")
	_tap(KEY_F9)
	await _frames(2)
	await _sync()
	_expect(main.last_error.is_empty() and _state() == saved, "carregar restaura exatamente o estado salvo")
	await _hold([KEY_W], 5)
	_expect(main.predictor.divergences == 0, "a previsão continua igual ao Core depois de carregar")
