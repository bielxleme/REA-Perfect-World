extends "res://region_autoplay.gd"
# Verificação do personagem humanoide (LOTE-046-A). Os ticks são chamados aqui (main.manual), sem relógio.
#
# --suite humanoid: esqueleto e pontos de associação; estados (repouso, caminhada, corrida, salto, queda) a partir só de
#   chão, velocidade vertical e velocidade visual; transições sem saltos; sola sempre no chão; isolamento (o modelo não lê nem
#   altera o Core, a previsão ou os comandos); jogo de verdade no Vale (andar, saltar, pousar, parar); troca de modelo sem tocar
#   nas mecânicas; ticks aleatórios contra o Core com o modelo ativo.
# --suite region: a de sempre, mais o relatório do modelo durante a caminhada, os saltos e os ticks aleatórios.

const Humanoid := preload("res://humanoid.gd")
const FRAME := 1.0 / 60.0
const MAX_POSE_STEP := 0.5         # rad (ou m do quadril) entre dois quadros a 60 FPS: acima disso é um estalo, não uma transição
const TRIANGLE_BUDGET := 2500
const NODE_BUDGET := 40            # nós que desenham no personagem
const FORBIDDEN := ["bridge", "predictor", "Prediction", "command(", "send(", "state[", "entity(", "views["]

var pose_step_worst := 0.0
var humanoid_extra := {}

# Substituto mínimo: cumpre o contrato do modelo e nada mais. Prova que as mecânicas não dependem do humanoide.
class StubModel extends RefCounted:
	var root: Node3D
	var driven := 0
	var last := {}
	var alpha := 1.0
	var flashed := 0
	func build(parent: Node3D, _look := {}) -> Node3D:
		root = Node3D.new()
		parent.add_child(root)
		return root
	func drive(input: Dictionary, _delta: float) -> void:
		driven += 1
		last = input
	func attachment(_point: String) -> Node3D:
		return null
	func set_alpha(value: float) -> void:
		alpha = value
	func flash(_color: Color, _seconds: float) -> void:
		flashed += 1
	func state_name() -> String:
		return "stub"

func _extra() -> Dictionary:
	var base := super()
	base["humanoid"] = humanoid_extra
	return base

func _suite(suite: String) -> void:
	match suite:
		"humanoid":
			await _humanoid()
		"humanoid-shots":
			await _humanoid_shots()
		"region":
			await super(suite)
			_humanoid_report()
		_:
			await super(suite)

func _humanoid() -> void:
	_rig()
	_isolation()
	_states()
	_transitions()
	await _in_game()
	await _swap()
	await _terrain_against_core()
	_humanoid_report()

# Um modelo avulso, fora do jogo, sob um nó da cena.
func _loose() -> Array:
	var holder := Node3D.new()
	main.add_child(holder)
	var model := Humanoid.new()
	model.build(holder, {})
	return [holder, model]

func _hsettle(model: Variant, input: Dictionary, frames: int) -> void:
	for i in frames:
		model.drive(input, FRAME)
		_note_step(model)

var _last_pose := PackedFloat32Array()

func _note_step(model: Variant) -> void:
	var now: PackedFloat32Array = model.pose_vector()
	if _last_pose.size() == now.size():
		for i in now.size():
			pose_step_worst = maxf(pose_step_worst, absf(now[i] - _last_pose[i]))
	_last_pose = now

# --- Esqueleto, proporções, pontos de associação ---

func _rig() -> void:
	var made := _loose()
	var holder: Node3D = made[0]
	var model: Variant = made[1]
	var parents := {"ankle_l": "knee_l", "knee_l": "hip_l", "hip_l": "hips", "ankle_r": "knee_r", "knee_r": "hip_r", "hip_r": "hips",
		"wrist_l": "elbow_l", "elbow_l": "shoulder_l", "shoulder_l": "chest", "wrist_r": "elbow_r", "elbow_r": "shoulder_r",
		"shoulder_r": "chest", "chest": "spine", "spine": "hips", "head": "neck", "neck": "chest"}
	for joint in Humanoid.JOINTS:
		_expect(model.joints.has(joint) and model.joints[joint] is Node3D, "junta " + joint)
	for child in parents:
		_expect(model.joints[child].get_parent() == model.joints[parents[child]], "%s sob %s" % [child, parents[child]])
	_expect(model.joints["hips"].get_parent() == model.root and model.root.get_parent() == holder, "a raiz é um só nó sob o personagem")
	for point in Humanoid.ATTACHMENT_POINTS:
		var node: Variant = model.attachment(point)
		_expect(node != null and model.root.is_ancestor_of(node), "ponto de associação " + point)
	_expect(model.attachment("inexistente") == null, "ponto desconhecido devolve null")
	# Proporções: cabem no raio do Core (0,3 m) e têm altura humana; a sola está em y = 0.
	var radius: float = float(main.physics["radius"]) / 1e6
	var top: float = model.attachment("head_top").global_position.y - holder.global_position.y
	_expect(top > 1.6 and top <= Humanoid.HEIGHT + 0.1, "altura do humanoide: %.2f m" % top)
	for hand in ["hand_l", "hand_r"]:
		_expect(absf(model.attachment(hand).global_position.x - holder.global_position.x) <= radius, "%s dentro do raio do corpo" % hand)
	_expect(absf(model.lowest_ankle() - Humanoid.ANKLE) < 0.01, "repouso: o tornozelo está a ANKLE da sola: %.3f" % model.lowest_ankle())
	var triangles: int = model.triangles()
	var draw_nodes := 0
	var stack: Array[Node] = [model.root]
	while not stack.is_empty():
		var node: Node = stack.pop_back()
		draw_nodes += 1 if node is MeshInstance3D else 0
		stack.append_array(node.get_children())
	_expect(triangles <= TRIANGLE_BUDGET and draw_nodes <= NODE_BUDGET, "orçamento do humanoide: %d triângulos, %d nós" % [triangles, draw_nodes])
	humanoid_extra["triangles"] = triangles
	humanoid_extra["draw_nodes"] = draw_nodes
	humanoid_extra["height"] = top
	# Um ponto de associação acompanha a animação (a arma vai junto com a mão).
	var rest: Vector3 = model.attachment("hand_r").global_position - holder.global_position
	_hsettle(model, {"grounded": true, "speed": 5.5, "vz": 0.0}, 90)
	var moved: float = (model.attachment("hand_r").global_position - holder.global_position).distance_to(rest)
	_expect(moved > 0.1, "a mão acompanha a corrida: %.2f m" % moved)
	holder.queue_free()

# --- O modelo não conhece o Core: sem leitura, sem comando, sem efeito ---

func _isolation() -> void:
	var file := FileAccess.open("res://humanoid.gd", FileAccess.READ)
	var source := file.get_as_text()
	file.close()
	var code := ""
	for line in source.split("\n"):   # os comentários não contam
		code += line.split("#")[0] + "\n"
	for word in FORBIDDEN:
		_expect(not code.contains(word), "humanoid.gd não usa " + word)
	var before := JSON.stringify(main.predictor.body) + JSON.stringify(main.state["entities"])
	var made := _loose()
	_hsettle(made[1], {"grounded": false, "speed": 9.0, "vz": 7.0}, 120)
	_hsettle(made[1], {"grounded": true, "speed": 0.0, "vz": 0.0}, 120)
	made[0].queue_free()
	_expect(before == JSON.stringify(main.predictor.body) + JSON.stringify(main.state["entities"]), "animar não altera o estado do Core nem a previsão")
	# A corrida depende só da velocidade visual, nunca de um comando ou de uma tecla.
	_expect(Humanoid.targets(true, 5.5, 0.0)["run"] > 0.99 and Humanoid.targets(true, 0.0, 0.0)["idle"] > 0.99, "pesos pela velocidade")
	_expect(Humanoid.targets(true, 1.4, 0.0)["walk"] > 0.99, "pesos: caminhada")
	_expect(Humanoid.targets(false, 3.0, 7.0)["jump"] > 0.98 and Humanoid.targets(false, 3.0, -6.0)["fall"] > 0.98, "pesos: salto e queda")

# --- Estados e sola no chão ---

func _states() -> void:
	var made := _loose()
	var model: Variant = made[1]
	var worst := 99.0
	var cases := [["idle", true, 0.0, 0.0], ["walk", true, 1.5, 0.0], ["run", true, 5.5, 0.0], ["jump", false, 3.0, 7.0], ["fall", false, 3.0, -6.0]]
	for c in cases:
		_hsettle(model, {"grounded": c[1], "speed": c[2], "vz": c[3]}, 90)
		_expect(model.state_name() == c[0], "estado %s, achou %s" % [c[0], model.state_name()])
		_expect(model.weights[c[0]] > 0.9, "peso de %s: %.2f" % [c[0], model.weights[c[0]]])
		if c[1]:
			for i in 120:   # um ciclo e meio: a sola não entra no chão em nenhuma fase
				model.drive({"grounded": true, "speed": c[2], "vz": 0.0}, FRAME)
				worst = minf(worst, model.lowest_ankle() - Humanoid.ANKLE)
	_expect(worst >= -0.015, "sola no chão em repouso, caminhada e corrida: pior %.3f m" % worst)
	humanoid_extra["worst_clearance"] = worst
	# Volta ao repouso depois de pousar, com o agachamento do pouso decaindo.
	_hsettle(model, {"grounded": true, "speed": 0.0, "vz": 0.0}, 4)
	_expect(model.landing > 0.0, "o pouso de um salto longo agacha")
	_hsettle(model, {"grounded": true, "speed": 0.0, "vz": 0.0}, 60)
	_expect(model.landing == 0.0 and model.state_name() == "idle", "volta ao repouso")
	made[0].queue_free()

# --- Transições: nada estala entre um quadro e o seguinte ---

func _transitions() -> void:
	var made := _loose()
	var model: Variant = made[1]
	pose_step_worst = 0.0
	_last_pose = PackedFloat32Array()
	var script := [[true, 0.0, 0.0, 60], [true, 1.5, 0.0, 90], [true, 5.5, 0.0, 120], [false, 5.5, 7.0, 40], [false, 5.5, -2.0, 20],
		[false, 5.5, -7.0, 40], [true, 5.5, 0.0, 30], [true, 0.0, 0.0, 90], [false, 0.0, 7.0, 30], [false, 0.0, -6.0, 40], [true, 0.0, 0.0, 60]]
	var seen := {}
	for step in script:
		for i in step[3]:
			model.drive({"grounded": step[0], "speed": step[1], "vz": step[2]}, FRAME)
			_note_step(model)
			seen[model.state_name()] = true
	# A derrota não pertence ao percurso de locomoção acima: ela só vem do estado autoritativo
	# de vitalidade. Exercitamos o mesmo contrato público do modelo separadamente, para que o
	# estado visual introduzido no LOTE-050-A-R1 continue coberto sem alterar a rota normal.
	_hsettle(model, {"grounded": true, "speed": 0.0, "vz": 0.0, "defeated": true}, 45)
	seen[model.state_name()] = true
	_expect(model.state_name() == "defeat" and model.weights["defeat"] > 0.9, "derrota visual pelo estado autoritativo")
	_expect(model.root.rotation.x < -1.5, "o humanoide cai visualmente")
	_expect(pose_step_worst <= MAX_POSE_STEP, "transição suave: o maior passo entre quadros foi %.3f" % pose_step_worst)
	_expect(pose_step_worst > 0.001, "a pose se mexe")
	for state in Humanoid.STATES:
		_expect(seen.has(state), "o percurso passou por " + state)
	humanoid_extra["pose_step_worst"] = pose_step_worst
	made[0].queue_free()

# --- Jogo de verdade, no Vale: andar, saltar, cair, pousar, parar ---

func _view() -> Dictionary:
	return main.views[main.hero_id]

func _in_game() -> void:
	await _until(_idle)
	var view := _view()
	var model: Variant = view["model"]
	_expect(model != null and view["model"] is Humanoid, "o herói usa o humanoide")
	_expect(not view["body"].visible and not view["pivot"].visible, "as formas sintéticas ficam escondidas")
	_expect(model.root.get_parent() == view["node"], "o modelo é filho da vista, que o Core e a previsão posicionam")
	_expect(await _until(func() -> bool: return model.state_name() == "idle", 4000), "começa em repouso")
	var start := Vector3(view["node"].position)
	main.held[KEY_W] = true
	await _ticks(40)
	_expect(await _until(func() -> bool: return model.state_name() == "run", 4000), "andando a toda velocidade: corrida (%s)" % model.state_name())
	_expect(view["node"].position.distance_to(start) > 1.0, "o personagem de fato andou")
	main.held.clear()
	await _ticks(2)
	await _sync()
	_expect(await _until(func() -> bool: return model.state_name() == "idle", 4000), "parou: repouso (%s)" % model.state_name())
	# Salto: sobe, cai e pousa; o chão e a velocidade vertical vêm do Core (previsão), não da animação.
	var floor_z := int(_hero()["z"])
	_key(main.jump_key, true)
	_key(main.jump_key, false)
	await _frames(2)
	await _ticks(4)
	_expect(not main.predictor.body["grounded"] and main.predictor.body["vz"] > 0, "subindo no Core")
	_expect(await _until(func() -> bool: return model.state_name() == "jump", 4000), "subida: salto (%s)" % model.state_name())
	await _ticks(10)
	_expect(main.predictor.body["vz"] < 0, "descendo no Core")
	_expect(await _until(func() -> bool: return model.state_name() == "fall", 4000), "descida: queda (%s)" % model.state_name())
	await _ticks(30)
	await _sync()
	_expect(_hero()["grounded"] and int(_hero()["z"]) == floor_z, "pousou onde saltou (o Core decide, não a animação)")
	_expect(await _until(func() -> bool: return model.state_name() == "idle" and model.landing == 0.0, 4000), "de volta ao repouso (%s)" % model.state_name())
	_expect(main.predictor.divergences == 0, "previsão = Core com o modelo ativo")
	_verify()

# --- Troca de modelo: nenhuma mecânica é refeita ---

func _swap() -> void:
	await _until(_idle)
	var before := JSON.stringify(main.state["entities"]) + JSON.stringify(main.predictor.body)
	var old_root: Node3D = _view()["model"].root
	main.swap_model(StubModel)
	await _frames(3)
	var stub: Variant = _view()["model"]
	_expect(stub is StubModel and stub.driven >= 2 and stub.last.has("grounded") and stub.last.has("speed") and stub.last.has("vz"), "o substituto recebe o mesmo contrato por quadro")
	_expect(not is_instance_valid(old_root) or old_root.is_queued_for_deletion() or old_root.get_parent() == null, "o modelo antigo saiu")
	main._flash(main.hero_id, "x", Color.RED)
	_expect(stub.flashed == 1, "o realce vai para o modelo atual")
	main.hero_alpha = 0.4
	main._fade_views(main.camera.global_position, _view()["node"].position, 0.0)
	_expect(is_equal_approx(stub.alpha, main.hero_alpha), "a transparência da câmera vai para o modelo atual")
	main.hero_alpha = 1.0
	_expect(before == JSON.stringify(main.state["entities"]) + JSON.stringify(main.predictor.body), "trocar de modelo não muda o Core nem a previsão")
	# Andar com o substituto: as mecânicas são as mesmas.
	var at := Vector3(_view()["node"].position)
	main.held[KEY_D] = true
	await _ticks(20)
	main.held.clear()
	await _ticks(2)
	await _sync()
	_expect(_view()["node"].position.distance_to(at) > 0.5 and main.predictor.divergences == 0, "andar com o substituto: previsão = Core")
	main.swap_model(Humanoid)
	await _frames(3)
	_expect(_view()["model"] is Humanoid and main.model_stats["swaps"] == 2, "de volta ao humanoide")
	main._lunge(main.hero_id, main.hero_id)   # o avanço do ataque usa a raiz do modelo; não pode falhar
	_verify()

func _humanoid_report() -> void:
	var stats: Dictionary = main.model_stats
	humanoid_extra["frames"] = stats["frames"]
	humanoid_extra["states_seen"] = stats["states"]
	humanoid_extra["min_clearance"] = stats["min_clearance"]
	humanoid_extra["swaps"] = stats["swaps"]
	_expect(stats["frames"] > 0, "o modelo foi animado durante o jogo")
	_expect(stats["min_clearance"] >= -0.02, "sola no chão durante todo o jogo: %.3f m" % stats["min_clearance"])

# Capturas de perto para a aceitação humana (precisa de janela: sem --headless; --shots <pasta>). Não entram na CI nem no repositório.
func _humanoid_shots() -> void:
	await _until(_idle)
	main.set_process(false)
	var folder := str(main.options.get("shots", "."))
	var model: Variant = _view()["model"]
	_place_hero(Vector3(12.0, main.art.height(12.0, 41.4), 41.4))
	main.zoom = 4.2
	main.zoom_view = 4.2
	var poses := [["repouso", true, 0.0, 0.0, 0.0, 200.0], ["caminhada", true, 1.5, 0.0, 0.0, 120.0], ["corrida", true, 5.5, 0.0, 0.0, 90.0],
		["salto", false, 3.0, 7.0, 0.35, 120.0], ["queda", false, 3.0, -6.0, 0.35, 120.0]]
	for p in poses:
		model.weights = {"idle": 0.0, "walk": 0.0, "run": 0.0, "jump": 0.0, "fall": 0.0}
		model.weights["idle"] = 1.0
		_hsettle(model, {"grounded": p[1], "speed": p[2], "vz": p[3]}, 80 if p[0] != "corrida" else 83)
		model.root.rotation.y = deg_to_rad(p[5])
		model.root.position.y = p[4]
		main.yaw = 0.0
		_camera_frames(120)
		await RenderingServer.frame_post_draw
		await RenderingServer.frame_post_draw
		main.get_viewport().get_texture().get_image().save_png("%s/humanoid-%s.png" % [folder, p[0]])
	main.set_process(true)
