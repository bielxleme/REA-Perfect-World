extends "res://terrain_autoplay.gd"
# Verificação do cliente da região (LOTE-045-C). Os ticks são chamados aqui (main.manual), sem relógio.
#
# --suite region: coerência entre o desenho, o terreno do Core e a colisão da câmera; orçamento visual; percurso a pé pelos
#   caminhos com a física do Core; câmera junto de árvores, pedras e penhascos; salto pela tecla; ticks aleatórios contra o Core.
# --suite region-persistence: salvar no ar e carregar no slot da região (precisa de --saves).
# As suites anteriores (terrain, terrain-persistence, spatial, ...) continuam valendo no terrain.tscn / field.tscn.

const BUDGET_TRIANGLES := 60000    # terreno + props + decoração, a olho do motor
const BUDGET_DRAW_NODES := 80      # nós que desenham (cada um é, no máximo, uma chamada de desenho)
const BUDGET_BUILD_MS := 4000.0    # montagem do cenário no perfil Econômico (CPU a 25 %)
const HEIGHT_TOLERANCE := 0.003    # m

func _suite(suite: String) -> void:
	match suite:
		"region":
			await _region()
		"region-persistence":
			await _region_persistence()
		"region-shots":
			await _region_shots()
		_:
			await super(suite)

func _region() -> void:
	_budget()
	_coherence()
	_props_fit()
	_walk_paths()
	await _region_camera()
	await _region_jump()
	await _terrain_against_core()

# Altura do Core num ponto (m), pela mesma regra e a mesma aritmética inteira do preditor: a mais alta das superfícies.
func _core_point(x: float, y: float) -> float:
	var p = main.predictor
	var ux := roundi(x * 1e6)
	var uy := roundi(y * 1e6)
	var best: int = p.terrain["base"]
	for s in p.terrain["surfaces"]:
		if ux >= int(s["x0"]) and ux <= int(s["x1"]) and uy >= int(s["y0"]) and uy <= int(s["y1"]):
			best = maxi(best, int(s["h0"]) if s["axis"] == "none" else p._height_at(s, ux if s["axis"] == "x" else uy))
	return float(best) / 1e6

# --- Orçamento: triângulos, nós que desenham, tempo de montagem (EXPERIMENTAL; contagem do motor, não medição de GPU) ---

func _budget() -> void:
	var art = main.art
	var triangles: int = art.report["terrain_triangles"]
	var draw_nodes := 0
	var multi_triangles := 0
	var breakdown := {}
	for node in art.root.get_children():
		if node is MultiMeshInstance3D:
			var per: int = int(node.multimesh.mesh.get_faces().size() / 3)
			multi_triangles += per * node.multimesh.instance_count
			breakdown[str(node.name)] = per * node.multimesh.instance_count
			draw_nodes += 1
		elif node is MeshInstance3D:
			draw_nodes += 1
			if node.name == "Plateau":
				triangles += int(node.mesh.get_faces().size() / 3)
			elif node.name != "Ground":
				triangles += 24
	var total := triangles + multi_triangles
	terrain_extra["region_triangles"] = total
	terrain_extra["region_breakdown"] = breakdown
	terrain_extra["region_terrain_triangles"] = art.report["terrain_triangles"]
	terrain_extra["region_collision_triangles"] = art.report["collision_triangles"]
	terrain_extra["region_draw_nodes"] = draw_nodes
	terrain_extra["region_multimeshes"] = art.report["multimeshes"]
	terrain_extra["region_instances"] = art.report["instances"]
	terrain_extra["region_surfaces"] = art.report["surfaces"]
	terrain_extra["region_claimed"] = art.report["claimed"]
	terrain_extra["region_build_ms"] = snappedf(art.report["build_ms"], 0.1)
	_expect(total <= BUDGET_TRIANGLES, "orçamento de triângulos: %d" % total)
	_expect(draw_nodes <= BUDGET_DRAW_NODES, "orçamento de nós que desenham: %d" % draw_nodes)
	_expect(art.report["build_ms"] <= BUDGET_BUILD_MS, "tempo de montagem: %.0f ms" % art.report["build_ms"])
	_expect(art.report["surfaces"] == main.terrain["surfaces"].size() and art.report["surfaces"] <= 256, "o tema recebeu todas as superfícies do Core")
	_expect(main.art_manifest["terrain"]["surfaces"] == art.report["surfaces"], "o manifesto é deste terreno")

# --- Coerência: o que se vê e o que a câmera consulta é o terreno do Core (geometria visual = autoritativa = colisão) ---

func _coherence() -> void:
	var art = main.art
	var tri: TriangleMesh = art.visible_mesh.generate_triangle_mesh()
	var space: PhysicsDirectSpaceState3D = main.get_world_3d().direct_space_state
	var random := RandomNumberGenerator.new()
	random.seed = 2045
	var worst_visible := 0.0
	var worst_collision := 0.0
	var worst_model := 0.0
	var missed := 0
	var width: float = main.state["world"]["width"]
	var depth: float = main.state["world"]["height"]
	for i in 3000:
		var x := random.randf_range(0.05, width - 0.05)
		var y := random.randf_range(0.05, depth - 0.05)
		var core := _core_point(x, y)
		worst_model = maxf(worst_model, absf(art.height(x, y) - core))
		# A malha que se vê, sem as superfícies que um prop substitui.
		var seen: Dictionary = tri.intersect_ray(Vector3(x, 40.0, y), Vector3.DOWN)
		if seen.is_empty():
			missed += 1
		else:
			var gap := absf(seen["position"].y - art.height(x, y, false))
			if gap > worst_visible:
				worst_visible = gap
				terrain_extra["region_worst_visible_at"] = [snappedf(x, 0.001), snappedf(y, 0.001), snappedf(seen["position"].y, 0.001), snappedf(art.height(x, y, false), 0.001), snappedf(core, 0.001)]
		# A colisão que só a câmera consulta, com tudo.
		var query := PhysicsRayQueryParameters3D.create(Vector3(x, 40.0, y), Vector3(x, -10.0, y), main.TERRAIN_LAYER)
		var hit := space.intersect_ray(query)
		if hit.is_empty():
			missed += 1
		else:
			worst_collision = maxf(worst_collision, absf(hit["position"].y - core))
	terrain_extra["region_worst_model"] = snappedf(worst_model, 0.0001)
	terrain_extra["region_worst_visible"] = snappedf(worst_visible, 0.0001)
	terrain_extra["region_worst_collision"] = snappedf(worst_collision, 0.0001)
	_expect(missed == 0, "pontos sem malha ou sem colisão: %d" % missed)
	_expect(worst_model <= 0.0001, "alturas do tema = Core: pior diferença %.5f m" % worst_model)
	_expect(worst_visible <= HEIGHT_TOLERANCE, "malha visível = terreno do Core: pior diferença %.4f m" % worst_visible)
	_expect(worst_collision <= HEIGHT_TOLERANCE, "colisão da câmera = Core: pior diferença %.4f m" % worst_collision)

# Cada prop com obstáculo no Core aponta para uma superfície que o contém, e nenhuma superfície é reivindicada duas vezes.
func _props_fit() -> void:
	var surfaces: Array = main.terrain["surfaces"]
	var checked := 0
	var seen := {}
	for p in main.art_manifest["props"]:
		var s: int = int(p["surface"])
		_expect(not seen.has(s), "superfície reivindicada duas vezes: %d" % s)
		seen[s] = true
		var x0 := float(surfaces[s]["x0"]) / 1e6
		var x1 := float(surfaces[s]["x1"]) / 1e6
		var y0 := float(surfaces[s]["y0"]) / 1e6
		var y1 := float(surfaces[s]["y1"]) / 1e6
		_expect(p["x"] >= x0 and p["x"] <= x1 and p["y"] >= y0 and p["y"] <= y1, "prop %s dentro da própria superfície" % str(p))
		if p["kind"] in ["pine", "oak", "birch"]:
			_expect(x1 - x0 <= 0.8 and y1 - y0 <= 0.8, "tronco fino: a pegada do Core cabe no tronco")
		checked += 1
	for list_name in ["stone", "rim"]:
		for i in main.art_manifest[list_name]:
			_expect(int(i) >= 0 and int(i) < surfaces.size() and not seen.has(int(i)), "%s aponta para uma superfície livre" % list_name)
	terrain_extra["region_props"] = checked

# --- Percurso a pé: a física do Core, passo a passo, sobre cada caminho; nada trava, nada atravessa ---

func _region_predictor(x: float, y: float) -> Prediction:
	var p := Prediction.new()
	p.terrain = main.terrain
	p.physics = main.physics.duplicate()
	var start := _core_point(x, y)
	var body := {"x": roundi(x * 1e6), "y": roundi(y * 1e6), "z": roundi(start * 1e6), "restX": 0, "restY": 0, "heading": 0, "moving": false, "speed": 5_555_556, "vz": 0, "grounded": true}
	p.reset(body, 0, main.state["world"])
	return p

func _walk_to(p: Prediction, goal: Vector2, limit: int) -> int:
	for i in limit:
		var here := Vector2(float(p.body["x"]) / 1e6, float(p.body["y"]) / 1e6)
		if here.distance_to(goal) < 0.45:
			return i
		var d := goal - here
		var heading := posmod(roundi(atan2(d.y, d.x) / TAU * 256.0), 256)
		var none: Array[Dictionary] = []
		p.step(heading, none, "hero")
		p.take()
		p.confirm(p.body, p.tick)
	return -1

func _walk_paths() -> void:
	var hero: Dictionary = main.entity(main.hero_id)
	var ticks := 0
	for path in main.art_manifest["paths"]:
		var points: Array = path["points"]
		var p := _region_predictor(float(points[0][0]), float(points[0][1]))
		var stuck := -1
		for k in range(1, points.size(), 2):
			var took := _walk_to(p, Vector2(points[k][0], points[k][1]), 120)
			if took < 0:
				stuck = k
				break
			ticks += took
		var last: Array = points[points.size() - 1]
		_expect(stuck < 0 and _walk_to(p, Vector2(last[0], last[1]), 120) >= 0, "caminho %s caminhável de ponta a ponta (travou no ponto %d)" % [path["id"], stuck])
		_expect(p.body["grounded"] and p.divergences == 0, "caminho %s: sempre no chão" % path["id"])
	# A partir de onde o herói nasce, as paradas do percurso se alcançam em sequência.
	var p2 := _region_predictor(float(hero["x"]) / 1e6, float(hero["y"]) / 1e6)
	for stop in main.art_manifest["tour"]:
		var took2 := _walk_to(p2, Vector2(stop["x"], stop["y"]), 900)
		_expect(took2 >= 0, "percurso: chega a %s" % stop["id"])
		ticks += maxi(took2, 0)
	terrain_extra["region_walk_ticks"] = ticks
	# Parede de penhasco: contra a borda do vale, o personagem encosta e não passa.
	var q := _region_predictor(8.0, 30.0)
	_walk_to(q, Vector2(0.0, 30.0), 120)
	_expect(q.body["x"] >= 4_300_000 and q.body["z"] < 3_000_000, "o penhasco da borda segura o personagem: x=%d z=%d" % [q.body["x"], q.body["z"]])

# --- Câmera junto de árvores, pedras e penhascos, em volta completa ---

func _region_camera() -> void:
	await _until(_idle)
	main.set_process(false)
	var art = main.art
	var spots: Array[Vector3] = []
	for p in main.art_manifest["props"]:
		if p["kind"] in ["pine", "oak", "rock"] and spots.size() < 10:
			spots.append(Vector3(p["x"] + 0.7, 0.0, p["y"]))
	spots.append(Vector3(6.0, 0.0, 30.0))     # junto do penhasco da borda
	spots.append(Vector3(40.6, 0.0, 12.0))    # junto da parede da mesa
	spots.append(Vector3(38.0, 0.0, 13.2))    # na rampa da mesa
	var worst := 99.0
	var checks := 0
	for spot in spots:
		spot.y = art.height(spot.x, spot.z)
		_place_hero(spot)
		for step in 36:
			main.yaw = wrapf(main.yaw + 0.18, -PI, PI)
			_camera_frames(2)
			_camera_ok("giro em %s" % str(spot), 0.05)
			_visual_ok("giro em %s" % str(spot))
			worst = minf(worst, main.camera.global_position.distance_to(main.predictor.position() + Vector3(0, main.CAMERA_LIFT, 0)))
			checks += 1
	terrain_extra["region_camera_checks"] = checks
	terrain_extra["region_camera_closest"] = snappedf(worst, 0.01)
	# Em campo aberto, a câmera fica no braço e no ângulo normais.
	var open := Vector3(26.0, 0.0, 36.0)
	open.y = art.height(open.x, open.z)
	_place_hero(open)
	main.yaw = 0.0
	_camera_frames(240)
	var report: Dictionary = main.camera_report
	_expect(absf(report["length"] - report["want"]) < 0.01 and absf(report["pitch"] - report["base"]) < 0.002, "no prado, o braço e o ângulo ficam normais: %s" % str(report))
	main.yaw = 0.0
	main.set_process(true)
	main.send({"op": "restart"}, "restart")
	await _sync()

# O mesmo teste do salto do 045-B, com o chão onde o herói nasce (a região tem relevo, o chão não é z = 0).
func _region_jump() -> void:
	await _sync()
	var floor_z := int(_hero()["z"])
	var before_ready := int(_hero()["readyAt"])
	var refused: int = main.rejections.size()
	_key(main.jump_key, true)
	_key(main.jump_key, false)
	await _frames(2)
	await _ticks(5)
	_expect(main.predictor.body["z"] > floor_z and not main.predictor.body["grounded"], "o salto começou na previsão: %s" % main.predictor.body)
	_key(main.jump_key, true)
	_key(main.jump_key, false)
	await _frames(2)
	await _ticks(3)
	await _sync()
	_expect(main.rejections.slice(refused) == ["NOT_GROUNDED"], "o salto no ar é recusado pelo Core: %s" % str(main.rejections.slice(refused)))
	await _ticks(30)
	await _sync()
	_expect(_hero()["grounded"] and int(_hero()["z"]) == floor_z and int(_hero()["vz"]) == 0, "pousou onde saltou: z=%s, chão %d" % [str(_hero()["z"]), floor_z])
	_expect(int(_hero()["readyAt"]) == before_ready, "o salto não mexe no intervalo do combate")
	_expect(main.predictor.divergences == 0, "previsão = Core no salto")
	_verify()

# --- Capturas para a aceitação humana (precisa de janela: sem --headless; --shots <pasta>). Não entram na CI nem no repositório. ---

func _region_shots() -> void:
	await _until(_idle)
	main.set_process(false)
	var art = main.art
	var folder := str(main.options.get("shots", "."))
	var views := [["acolhimento", 12.0, 41.4, 200.0, 7.0], ["prado", 27.0, 34.0, 130.0, 9.0], ["mirante", 16.0, 17.5, 40.0, 9.0],
		["mesa", 41.0, 13.2, 250.0, 9.0], ["bosque", 24.0, 10.0, 160.0, 8.0], ["penhasco", 8.0, 30.0, 270.0, 11.0], ["alto", 30.0, 28.0, 20.0, 16.0]]
	for v in views:
		var at := Vector3(v[1], 0.0, v[2])
		at.y = art.height(at.x, at.z)
		_place_hero(at)
		main.yaw = deg_to_rad(v[3])
		main.zoom = v[4]
		main.zoom_view = v[4]
		_camera_frames(180)
		await RenderingServer.frame_post_draw
		await RenderingServer.frame_post_draw
		var image := main.get_viewport().get_texture().get_image()
		image.save_png("%s/region-%s.png" % [folder, v[0]])
	main.set_process(true)

# --- Salvar no ar e carregar, no slot da região ---

func _region_persistence() -> void:
	main.slot = "region"
	main.load_slot()
	await _until(_idle)
	_expect(main.last_error == "SAVE_NOT_FOUND", "sem save da região, nada muda")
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
	_verify()
