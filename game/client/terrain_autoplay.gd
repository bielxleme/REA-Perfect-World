extends "res://field_autoplay.gd"
# Verificação do cliente do terreno (LOTE-045-B). Como no 045-A, os ticks são chamados aqui (main.manual), sem relógio.
#
# --suite terrain: previsão pura contra números fixos, a mesma jogada em qualquer FPS, a geometria desenhada, a câmera,
#   o salto pela tecla e 10.000 ticks aleatórios contra o Core (com --static: criaturas paradas, previsão exata).
# --suite terrain-persistence: migrar um save do espaço plano (F7), salvar no ar (F5) e carregar (F9). Requer --saves e
#   --expected (tools/test_terrain.py).

var terrain_extra := {}

func _extra() -> Dictionary:
	var base := super()
	base["terrain"] = terrain_extra
	return base

func _suite(suite: String) -> void:
	match suite:
		"terrain":
			await _terrain()
		"terrain-persistence":
			await _terrain_persistence()
		_:
			await super(suite)

# A posição desenhada do personagem segue a previsão com a suavização dos degraus; o resto é como no 045-A.
func _verify() -> void:
	for e in main.state["entities"]:
		var view: Dictionary = main.views[e["id"]]
		if e["id"] != main.hero_id:
			_expect(view["node"].position.is_equal_approx(main.cell_position(e)), "posição de " + e["id"])
		_expect(view["node"].visible == e["alive"], "visibilidade de " + e["id"])
		_expect(view["tag"].text == "%s  %s/%s" % [main.tag_name(e), e["health"], e["maxHealth"]], "rótulo de " + e["id"])

func _terrain() -> void:
	_pure_terrain()
	_geometry()
	await _camera()
	await _jump_key()
	await _terrain_against_core()

# --- Previsão pura: os mesmos números dos testes do Core e do validador independente. ---

func _predictor(surfaces: Array, x := 1_500_000, y := 4_000_000) -> Prediction:
	var p := Prediction.new()
	p.terrain = {"id": "t", "version": "0.1.0", "base": 0, "surfaces": surfaces}
	p.physics = main.physics.duplicate()
	var body := {"x": x, "y": y, "z": 0, "restX": 0, "restY": 0, "heading": 0, "moving": false, "speed": 5_555_556, "vz": 0, "grounded": true}
	p.reset(body, 0, {"width": 8, "height": 8})
	return p

static func _flat(x0: float, y0: float, x1: float, y1: float, h: float) -> Dictionary:
	return {"x0": roundi(x0 * 1e6), "y0": roundi(y0 * 1e6), "x1": roundi(x1 * 1e6), "y1": roundi(y1 * 1e6), "axis": "none", "h0": roundi(h * 1e6), "h1": roundi(h * 1e6)}

func _drive(p: Prediction, heading: int, ticks: int, jumps: Array = []) -> void:
	for i in ticks:
		var acts: Array[Dictionary] = []
		if i in jumps:
			acts.append({"type": "jump", "entity": "hero"})
		p.step(heading if i == 0 else p.intent, acts, "hero")
		p.take()
		p.confirm(p.body, p.tick)

func _pure_terrain() -> void:
	# Parede: encosta rente e o outro eixo desliza.
	var p := _predictor([_flat(3.0, 0.0, 3.5, 8.0, 3.0)], 1_500_000, 2_000_000)
	_drive(p, 32, 60)
	_expect(p.body["x"] == 2_700_000 and p.body["restX"] == 0 and p.body["z"] == 0 and p.body["y"] > 4_000_000, "parede: %s" % p.body)
	# Salto: a trajetória é a do Core (5 ticks) e pousa no mesmo chão.
	p = _predictor([])
	_drive(p, -1, 5, [0])
	_expect(p.body["z"] == 818_330 and p.body["vz"] == 247_000 - 5 * 27_778 and not p.body["grounded"], "salto em 5 ticks: %s" % p.body)
	_drive(p, -1, 60)
	_expect(p.body["z"] == 0 and p.body["vz"] == 0 and p.body["grounded"], "pouso: %s" % p.body)
	# Degrau de 0,3 m sobe andando; rampa de 1,5 de inclinação é parede; a de 0,25 sobe.
	p = _predictor([_flat(3.0, 0.0, 8.0, 8.0, 0.3)])
	_drive(p, 0, 120)
	_expect(p.body["x"] == 7_500_000 and p.body["z"] == 300_000, "degrau: %s" % p.body)
	var ramp := {"x0": 3_000_000, "y0": 0, "x1": 5_000_000, "y1": 8_000_000, "axis": "x", "h0": 0, "h1": 3_000_000}
	p = _predictor([ramp])
	_drive(p, 0, 120)
	_expect(p.body["x"] == 2_700_000 and p.body["z"] == 0, "rampa íngreme demais: %s" % p.body)
	ramp["h1"] = 500_000
	p = _predictor([ramp])
	_drive(p, 0, 120)
	_expect(p.body["x"] == 7_500_000, "rampa suave: %s" % p.body)
	# Nada atravessa uma parede fina, nem a 100 m/s, em nenhuma direção.
	for heading in range(0, 256, 8):
		p = _predictor([_flat(4.0, 0.0, 4.05, 8.0, 3.0)], 1_000_000, 4_000_000)
		p.body["speed"] = 100_000_000
		p.confirmed["speed"] = 100_000_000
		_drive(p, heading, 20)
		_expect(p.body["x"] <= 3_700_000, "parede fina, direção %d: x=%d" % [heading, p.body["x"]])
	# Outra entidade viva bloqueia (pela coluna) e não serve de chão.
	p = _predictor([], 5_000_000, 7_500_000)
	p.others = [{"x": 7_500_000, "y": 7_500_000}]
	_drive(p, 0, 120, [])
	_expect(p.body["x"] == 7_500_000 - 600_000, "entidade bloqueia: %s" % p.body)
	# A mesma jogada em qualquer FPS: o motor só decide em que quadro cada tick cai.
	var reference := ""
	for fps in [20, 30, 60, 144, 240]:
		var q := _predictor([_flat(3.0, 0.0, 5.0, 8.0, 0.25), _flat(5.0, 0.0, 8.0, 8.0, 1.0)], 1_500_000, 3_000_000)
		var clock := 0.0
		var done := 0
		for frame in fps * 12:
			clock += 1.0 / fps
			var due := mini(main.MAX_STEPS, int(clock * Prediction.RATE + 1e-6) - done)
			for i in due:
				if done < 300:
					var acts: Array[Dictionary] = []
					if done % 37 == 5:
						acts.append({"type": "jump", "entity": "hero"})
					q.step((done * 29) % 256 if done % 7 else Prediction.STOPPED, acts, "hero")
					q.take()
					q.confirm(q.body, q.tick)
				done += 1
		var result := "%d %s" % [q.tick, JSON.stringify(q.body)]
		if reference.is_empty():
			reference = result
		_expect(q.tick == 300 and result == reference and q.divergences == 0, "resultado a %d FPS: %s" % [fps, result])

# A geometria desenhada é a do Core: uma peça por superfície, na camada que só a câmera consulta.
func _geometry() -> void:
	var holder: Node3D = main.get_node("Terrain")
	var surfaces: int = main.terrain["surfaces"].size()
	var ramps: int = main.terrain["surfaces"].filter(func(s): return s["axis"] != "none").size()
	var floors: int = main.terrain["surfaces"].filter(func(s): return int(minf(s["h0"], s["h1"])) > int(main.terrain["base"])).size()
	_expect(holder.get_child_count() == floors + ramps, "peças desenhadas: %d de %d" % [holder.get_child_count(), floors + ramps])
	_expect(holder.get_children().all(func(c): return c is StaticBody3D and c.collision_layer == main.TERRAIN_LAYER), "camadas")
	_expect(main.terrain["surfaces"].size() == surfaces and main.physics["radius"] == 300_000, "geometria recebida do Core")
	terrain_extra["surfaces"] = surfaces
	terrain_extra["pieces"] = holder.get_child_count()

# Câmera (LOTE-045-B-R1): o quadro da câmera é avançado aqui em passos fixos de 1/60 s (o _process fica desligado), então
# o resultado não depende do FPS da máquina.
const CAMERA_DT := 1.0 / 60.0

func _camera_frames(count: int) -> void:
	for i in count:
		main._move_camera(CAMERA_DT)

# O personagem fica mais transparente quanto mais perto a câmera, e o nome nunca aparece maior na tela do que à distância
# de referência (pixel_size / distância), nem a menos de TAG_HIDE.
func _visual_ok(label: String) -> void:
	var eye: Vector3 = main.camera.global_position
	var view: Dictionary = main.views[main.hero_id]
	var tag: Label3D = view["tag"]
	var d := eye.distance_to(tag.global_position)
	_expect(tag.pixel_size / maxf(d, 0.01) <= main.TAG_PIXEL / main.TAG_REF * 1.001 or d >= main.TAG_REF, "%s: nome ampliado (distância %.2f)" % [label, d])
	_expect(d >= main.TAG_HIDE or not tag.visible or tag.modulate.a < 0.02, "%s: nome visível a %.2f m" % [label, d])
	var close: float = eye.distance_to(main.camera_report["pivot"])
	_expect(close > main.FADE_FAR or main.hero_alpha <= 1.0 and view["body"].material_override.albedo_color.a <= 1.0, "%s: alfa" % label)

# A câmera está fora do terreno e o personagem está à vista, a mais de (near) metros.
func _camera_ok(label: String, near: float) -> bool:
	var at: Vector3 = main.camera.global_position
	var query := PhysicsShapeQueryParameters3D.new()
	var sphere := SphereShape3D.new()
	sphere.radius = 0.05
	query.shape = sphere
	query.collision_mask = main.TERRAIN_LAYER
	query.transform = Transform3D(Basis.IDENTITY, at)
	var inside: bool = not main.get_world_3d().direct_space_state.intersect_shape(query, 1).is_empty()
	var hero: Vector3 = main.predictor.position() + Vector3(0, main.CAMERA_LIFT, 0)
	var seen: bool = not main.camera.is_position_behind(hero) and main.get_viewport().get_visible_rect().has_point(main.camera.unproject_position(hero))
	var distance := at.distance_to(hero)
	var ok := not inside and seen and distance >= near
	_expect(ok, "%s: dentro=%s à vista=%s distância=%.2f (mín. %.2f) %s" % [label, str(inside), str(seen), distance, near, str(main.camera_report)])
	return ok

# A câmera não atravessa o terreno, não cola no personagem, sobe quando o braço normal fica curto, recupera a distância sem
# salto, e continua acompanhando, girando e dando zoom.
func _camera() -> void:
	await _until(_idle)
	main.set_process(false)
	_place_hero(Vector3(7.4, 0.0, 8.0))  # a 0,6 m da parede (x 8 a 8,3; y 6,5 a 9,5)
	main.yaw = PI / 2.0   # a câmera fica a leste do personagem, atrás da parede
	var open_hero := Vector3(9.0, 0.0, 3.0)
	await _frames(2)
	_camera_frames(90)
	var report: Dictionary = main.camera_report
	_expect(report["length"] >= 2.0, "atrás da parede o braço não colapsa: %.2f de %.2f" % [report["length"], report["want"]])
	_expect(report["pitch"] > report["base"] + deg_to_rad(10.0), "a câmera sobe para ver o personagem: %.1f° (normal %.1f°)" % [rad_to_deg(report["pitch"]), rad_to_deg(report["base"])])
	_camera_ok("atrás da parede", 2.0)
	# Encostado (0,3 m) em todas as paredes e caixas e girando a câmera em volta: nunca dentro do terreno, sempre à vista.
	var worst := 99.0
	var spots := [Vector3(7.7, 0.0, 8.0), Vector3(7.7, 0.0, 6.2), Vector3(2.0, 0.0, 2.0), Vector3(8.3, 0.0, 9.8)]
	for spot in spots:
		_place_hero(spot)
		for step in 40:
			main.yaw = wrapf(main.yaw + 0.16, -PI, PI)   # ~9° por quadro, mais rápido do que a mão gira
			_camera_frames(1)
			_camera_ok("giro em %s" % str(spot), 0.05)
			_visual_ok("giro em %s" % str(spot))
			worst = minf(worst, main.camera.global_position.distance_to(main.predictor.position() + Vector3(0, main.CAMERA_LIFT, 0)))
	terrain_extra["camera_closest"] = snappedf(worst, 0.01)
	# Beco sem saída: parede alta a 0,3 m e a câmera atrás dela. Não há distância que caiba; a câmera vai para cima do
	# personagem e para perto (sem atravessar), e o personagem segue à vista.
	_place_hero(Vector3(8.6, 0.0, 8.0))
	main.yaw = -PI / 2.0
	_camera_frames(120)
	report = main.camera_report
	_expect(rad_to_deg(report["pitch"]) > 70.0 and report["length"] > 0.4, "beco sem saída: sobe e se mantém à vista: %s" % str(report))
	_camera_ok("beco sem saída", 0.4)
	_expect(main.hero_alpha < 0.5 and main.views[main.hero_id]["body"].material_override.albedo_color.a < 0.5, "beco sem saída: personagem transparente: %.2f" % main.hero_alpha)
	_expect(not main.views[main.hero_id]["tag"].visible, "beco sem saída: nome oculto")
	_visual_ok("beco sem saída")
	# Oscilação: parado, a câmera não troca de posição nem treme; girando devagar em volta de quinas, troca pouco.
	var jitter := 0.0
	var spots2 := [Vector3(8.8, 0.0, 6.4), Vector3(7.7, 0.0, 9.6), Vector3(5.0, 0.0, 5.0), Vector3(8.6, 0.0, 8.0)]
	var lap_switches := 0
	for spot in spots2:
		_place_hero(spot)
		for k in 16:
			main.yaw = wrapf(k * TAU / 16.0, -PI, PI)
			_camera_frames(120)
			var low := 99.0
			var high := -99.0
			var before_switches: int = main.switches
			for i in 180:
				_camera_frames(1)
				low = minf(low, main.camera_report["length"])
				high = maxf(high, main.camera_report["length"])
			jitter = maxf(jitter, high - low)
			_expect(main.switches == before_switches, "parado, sem trocar de posição: %s giro %d" % [str(spot), k])
		_camera_frames(120)
		var before_lap: int = main.switches
		for i in 628:   # uma volta a 0,6 rad/s
			main.yaw = wrapf(main.yaw + 0.01, -PI, PI)
			_camera_frames(1)
			_camera_ok("volta lenta em %s" % str(spot), 0.05)
		lap_switches = maxi(lap_switches, main.switches - before_lap)
	_expect(jitter < 0.01, "parado, a distância não treme: %.4f" % jitter)
	_expect(lap_switches <= 16, "trocas em uma volta lenta: %d" % lap_switches)
	terrain_extra["camera_jitter"] = snappedf(jitter, 0.0001)
	terrain_extra["camera_lap_switches"] = lap_switches
	# Campo aberto, câmera a oeste: braço inteiro, ângulo normal, rotação preservada.
	_place_hero(open_hero)
	main.yaw = -PI / 2.0
	_camera_frames(240)
	report = main.camera_report
	_expect(absf(report["length"] - report["want"]) < 0.01 and absf(report["pitch"] - report["base"]) < 0.002 and absf(report["turn"]) < 0.002, "sem obstáculo, o braço e o ângulo ficam normais: %s" % str(report))
	_expect(main.hero_alpha > 0.999 and main.views[main.hero_id]["tag"].visible and is_equal_approx(main.views[main.hero_id]["tag"].pixel_size, main.TAG_PIXEL), "longe da parede, personagem opaco e nome normal")
	_expect(main.camera.global_position.x < 8.0 and main.camera.global_position.x > 2.0, "rotação preservada")
	# Recuperação: sai de trás da parede para o aberto, sem salto de um quadro e sem demora.
	_place_hero(Vector3(8.6, 0.0, 8.0))   # beco: parede alta a oeste
	main.yaw = -PI / 2.0
	_camera_frames(90)
	var shrunk: float = main.camera_report["length"]
	var shrunk_dead_end := shrunk
	_expect(shrunk < 2.0, "o braço está curto antes de recuperar: %.2f" % shrunk)
	main.yaw = PI / 2.0
	var before: float = shrunk
	var biggest := 0.0
	var frames := 0
	var back := false
	for i in 120:
		_camera_frames(1)
		var now: float = main.camera_report["length"]
		biggest = maxf(biggest, now - before)
		before = now
		if not back and now >= main.camera_report["want"] - 0.05:
			back = true
			frames = i + 1
	_expect(biggest < main.camera_report["want"] * 0.2, "recuperação suave: maior passo por quadro %.2f de %.2f" % [biggest, main.camera_report["want"]])
	_expect(back and frames <= 60, "recuperação sem atraso excessivo: %d quadros" % frames)
	# Sem a parede no caminho de novo: encurta na hora, nunca atravessa.
	main.yaw = -PI / 2.0
	_camera_frames(1)
	_expect(main.camera_report["length"] <= main.camera_report["reach"] + 0.0001, "encurta no mesmo quadro")
	_camera_ok("ao voltar para trás da parede", 0.02)
	# Zoom preservado.
	_place_hero(open_hero)
	main.yaw = -PI / 2.0
	var far: float = main.zoom
	main.zoom = main._cfg("camera", "zoom_min", 5.0)
	_camera_frames(120)
	_expect(main.camera_report["want"] < far * 1.2 and main.camera_report["length"] > 0.0 and absf(main.camera_report["length"] - main.camera_report["want"]) < 0.01, "zoom preservado")
	main.zoom = far
	main.yaw = 0.0
	main.set_process(true)
	terrain_extra["camera_hit"] = snappedf(shrunk_dead_end, 0.01)
	terrain_extra["camera_recovery_frames"] = frames
	main.send({"op": "restart"}, "restart")
	await _sync()

# Coloca o personagem desenhado e previsto num ponto (só para a câmera); o Core não participa.
func _place_hero(world: Vector3) -> void:
	main.predictor.body["x"] = int(world.x * 1e6)
	main.predictor.body["y"] = int(world.z * 1e6)
	main.predictor.body["z"] = int(world.y * 1e6)
	main.before = main.predictor.position()
	main.error = Vector3.ZERO
	main.views[main.hero_id]["node"].position = main.before
	main.seen_y = main.before.y
	main.focus_view = main.before + Vector3(0, main.CAMERA_LIFT, 0)

# A tecla de saltar (E) não é a do ataque (Espaço): o salto sobe, o segundo no ar é recusado pelo Core e o intervalo do combate fica.
func _jump_key() -> void:
	await _sync()
	var before_ready := int(_hero()["readyAt"])
	var refused: int = main.rejections.size()
	_key(main.jump_key, true)
	_key(main.jump_key, false)
	await _frames(2)
	await _ticks(5)
	_expect(main.predictor.body["z"] > 0 and not main.predictor.body["grounded"], "o salto começou na previsão: %s" % main.predictor.body)
	_key(main.jump_key, true)
	_key(main.jump_key, false)
	await _frames(2)
	await _ticks(3)
	await _sync()
	_expect(not _hero()["grounded"] or int(_hero()["z"]) > 0, "o Core confirma o salto")
	_expect(main.rejections.slice(refused) == ["NOT_GROUNDED"], "o salto no ar é recusado pelo Core: %s" % str(main.rejections.slice(refused)))
	await _ticks(30)
	await _sync()
	_expect(_hero()["grounded"] and int(_hero()["z"]) == 0 and int(_hero()["vz"]) == 0, "pousou")
	_expect(int(_hero()["readyAt"]) == before_ready, "o salto não mexe no intervalo do combate")
	_expect(main.predictor.divergences == 0, "previsão = Core no salto")
	_verify()

# 10.000 ticks de teclas e saltos aleatórios, cruzando escada, rampas, caixas e parede.
func _terrain_against_core() -> void:
	var random := RandomNumberGenerator.new()
	random.seed = 46
	var fps := Engine.max_fps
	Engine.max_fps = 240
	var start: int = main.predictor.tick
	var jumps := 0
	var keys := [KEY_W, KEY_A, KEY_S, KEY_D]
	var strict: bool = main.options.has("static")
	var wanted: int = int(main.options.get("random-ticks", RANDOM_TICKS))
	while main.predictor.tick - start < wanted and _hero()["alive"] and main.bridge.ready():
		if random.randf() < 0.3:
			var key: Key = keys[random.randi() % 4]
			if main.held.has(key):
				main.held.erase(key)
			else:
				main.held[key] = true
		if random.randf() < 0.04 and main.predictor.body["grounded"]:
			if main.command("jump"):
				jumps += 1
		main.yaw = wrapf(main.yaw + random.randf_range(-0.2, 0.2), -PI, PI)
		await _ticks(1)
		if not _hero()["alive"]:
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
	terrain_extra["random_ticks"] = main.predictor.tick - start
	terrain_extra["random_compared"] = main.predictor.compared
	terrain_extra["random_divergences"] = main.predictor.divergences
	terrain_extra["random_defeats"] = main.predictor.defeats
	terrain_extra["jumps"] = jumps
	_expect(terrain_extra["random_ticks"] >= wanted, "ticks aleatórios: %d" % terrain_extra["random_ticks"])
	_expect(not strict or main.predictor.divergences == 0, "previsão = Core em 10.000 ticks com terreno: %d divergências" % main.predictor.divergences)
	_verify()

# --- Salvar, carregar e migrar pela interface. ---

# O estado do Core sem a geometria, que só a resposta completa (carregar, migrar) traz.
func _core() -> String:
	return JSON.stringify({"tick": main.state["tick"], "entities": main.state["entities"]})

func _terrain_persistence() -> void:
	var legacy: Dictionary = main._read_json(main.options["expected"])
	var keep := ["x", "y", "health", "energy", "experience", "level", "alive", "target"]
	main.slot = "terrain"
	main.load_slot()
	await _until(_idle)
	_expect(main.last_error == "SAVE_NOT_FOUND", "sem save do terreno, nada muda")
	main.slot = "field"
	main.load_slot()
	await _until(_idle)
	_expect(main.last_error == "SAVE_NEEDS_MIGRATION", "o save do espaço plano pede migração explícita: %s" % main.last_error)
	main.slot = "terrain"
	_tap(KEY_F7)
	await _frames(2)
	await _sync()
	_expect(main.last_error.is_empty() and main.last_save.get("migratedFrom") == "field", "F7 migra para outro slot: %s" % main.last_error)
	for old in legacy["entities"]:
		var now: Dictionary = main.entity(old["id"])
		for key in keep:
			_expect(now[key] == old[key], "migração preserva %s de %s" % [key, old["id"]])
		_expect(now["grounded"] and int(now["vz"]) == 0, "%s pousado" % old["id"])
	_verify()
	# Salva no ar, anda e carrega: o estado vertical volta igual.
	_key(main.jump_key, true)
	_key(main.jump_key, false)
	await _frames(2)
	await _ticks(6)
	await _sync()
	_expect(not _hero()["grounded"], "no ar para salvar")
	_tap(KEY_F5)
	await _frames(2)
	await _sync()
	_expect(main.last_error.is_empty(), "salvar no ar: %s" % main.last_error)
	var saved := _core()
	var in_air := _hero().duplicate()
	await _hold([KEY_D], 12)
	_expect(_core() != saved, "o jogo avançou depois de salvar")
	_tap(KEY_F9)
	await _frames(2)
	await _sync()
	var back := _hero()
	for key in ["x", "y", "z", "vz", "grounded", "restX", "restY", "heading", "moving"]:
		_expect(back[key] == in_air[key], "carregar restaura %s: %s != %s" % [key, str(back[key]), str(in_air[key])])
	_expect(_core() == saved, "carregar restaura exatamente o estado salvo")
	await _ticks(30)
	await _sync()
	_expect(_hero()["grounded"] and int(_hero()["vz"]) == 0, "depois de carregar, o salto termina")
	_expect(main.predictor.divergences == 0, "a previsão continua igual ao Core depois de carregar")
