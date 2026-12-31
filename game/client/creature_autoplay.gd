extends "res://humanoid_autoplay.gd"
# Verificação das criaturas (LOTE-046-B). Os ticks são chamados aqui (main.manual), sem relógio.
#
# --suite creatures: configuração por id (categorias, variações); isolamento do Core; estados de cada categoria (repouso,
#   locomoção, ataque, dano, derrota) e transições sem estalo; sola no chão; variações sem código novo; muitas criaturas ao
#   mesmo tempo (tempo por quadro); eventos do Core nas criaturas do Vale; troca de aparência só por configuração e substituição
#   do modelo; com --fight: seleção, dano e derrota reais contra o Core (a criatura cai e some, a recompensa chega); com --saves:
#   salvar a criatura derrotada, reiniciar e carregar.
# --suite humanoid e --suite region: as de sempre, agora com as criaturas vestidas.

const CreatureBase := preload("res://creature_base.gd")
const Amorph := preload("res://creature_amorph.gd")
const Quadruped := preload("res://creature_quadruped.gd")
const CreatureHumanoid := preload("res://creature_humanoid.gd")
const CREATURE_STEP := 0.6         # maior passo entre quadros a 60 FPS (rad, m ou proporção)
const CREATURE_TRIANGLES := 2500
const CROWD := 48                  # criaturas ao mesmo tempo
const CROWD_FRAME_MS := 12.0       # tempo médio de animação por quadro com todas (perfil Econômico, CPU contada pelo motor)
const FORBIDDEN_CREATURE := ["bridge", "predictor", "Prediction", "command(", "send(", "state[", "entity(", "views["]
const EXPECTED := {"slime-a": "amorph", "slime-b": "amorph", "golem": "humanoid"}
const CATEGORY_POINTS := {"amorph": ["top", "front", "center"], "quadruped": ["back", "head_top", "mouth", "tail_tip"],
	"humanoid": ["hand_r", "hand_l", "back", "hip_r", "hip_l", "head_top", "chest_front", "foot_r", "foot_l"]}
const OWN_METHODS := ["drive", "trigger", "state_name", "set_alpha", "flash", "build", "defeat_done"]   # a lógica comum, que as categorias não reescrevem

var creature_extra := {}

# Substituto mínimo de criatura: cumpre o contrato e nada mais.
class StubCreature extends RefCounted:
	var root: Node3D
	var tag_height := 1.0
	var driven := 0
	var triggers: Array = []
	func build(parent: Node3D, _look := {}) -> Node3D:
		root = Node3D.new()
		parent.add_child(root)
		return root
	func drive(_input: Dictionary, _delta: float) -> void:
		driven += 1
	func trigger(kind: String) -> void:
		triggers.append(kind)
	func attachment(_point: String) -> Node3D:
		return null
	func set_alpha(_value: float) -> void:
		pass
	func flash(_color: Color, _seconds: float) -> void:
		pass
	func state_name() -> String:
		return "stub"

func _extra() -> Dictionary:
	var base := super()
	base["creatures"] = creature_extra
	return base

func _suite(suite: String) -> void:
	match suite:
		"creatures":
			await _creatures()
		"creature-shots":
			await _creature_shots()
		_:
			await super(suite)

func _creatures() -> void:
	await _until(_idle)
	_config()
	_creature_isolation()
	_categories()
	_amorph_attack_and_hurt()
	_golem_fall()
	_variations()
	_crowd()
	await _in_vale()
	if main.options.has("fight"):
		await _fight()
	await _terrain_against_core()
	_creature_report()

# --- Configuração: cada criatura do Vale tem o modelo que o arquivo de aparência manda ---

func _config() -> void:
	var scenario: Dictionary = main._read_json(str(main.options.get("scenario", main.default_scenario)))
	var ids := {}
	for e in scenario["entities"]:
		ids[e["id"]] = e["kind"]
	for id in EXPECTED:
		_expect(ids.get(id) == "creature", "o cenário ainda tem a criatura " + id)
		var view: Dictionary = main.views[id]
		var model: Variant = view["model"]
		_expect(model != null and view["creature"] == EXPECTED[id], "%s: categoria %s" % [id, EXPECTED[id]])
		_expect(not view["body"].visible, id + ": as formas sintéticas ficam escondidas")
		_expect(model.root.get_parent() == view["node"], id + ": o modelo é filho da vista")
		_expect(model.get_script().get_base_script() == CreatureBase, id + ": herda a base comum")
		_expect(main.entity(id)["kind"] == "creature" and main.entity(id)["alive"], id + ": o Core a vê como antes")
	_expect(main.views["slime-a"]["model"].root.scale != main.views["slime-b"]["model"].root.scale, "variação de escala por id")
	_expect(main.views["slime-a"]["model"].colors["body"] != main.views["slime-b"]["model"].colors["body"], "variação de cor por id")
	creature_extra["categories"] = EXPECTED

# --- O modelo não conhece o Core ---

func _creature_isolation() -> void:
	for path in ["res://creature_base.gd", "res://creature_amorph.gd", "res://creature_quadruped.gd", "res://creature_humanoid.gd"]:
		var file := FileAccess.open(path, FileAccess.READ)
		var code := ""
		for line in file.get_as_text().split("\n"):
			code += line.split("#")[0] + "\n"
		file.close()
		for word in FORBIDDEN_CREATURE:
			_expect(not code.contains(word), "%s não usa %s" % [path, word])
	for script in [Amorph, Quadruped, CreatureHumanoid]:   # a animação comum mora só na base
		for name in OWN_METHODS:
			_expect(not script.source_code.contains("func %s(" % name), "%s não reescreve %s" % [script.resource_path, name])

# --- Categorias avulsas ---

func _make(script: Script, look: Dictionary) -> Array:
	var holder := Node3D.new()
	main.add_child(holder)
	var model: Variant = script.new()
	model.build(holder, look)
	return [holder, model]

func _categories() -> void:
	var cases := {"amorph": Amorph, "quadruped": Quadruped, "humanoid": CreatureHumanoid}
	var triangles := {}
	var steps := {}
	for category in cases:
		var made := _make(cases[category], {"category": category})
		var model: Variant = made[1]
		for point in CATEGORY_POINTS[category]:
			_expect(model.attachment(point) != null and model.root.is_ancestor_of(model.attachment(point)), "%s: ponto %s" % [category, point])
		var tris: int = model.triangles()
		triangles[category] = tris
		_expect(tris <= CREATURE_TRIANGLES, "%s: %d triângulos" % [category, tris])
		pose_step_worst = 0.0
		_last_pose = PackedFloat32Array()
		var worst := 99.0
		_hsettle(model, {"speed": 0.0}, 60)
		_expect(model.state_name() == "idle", category + ": repouso")
		for i in 120:
			model.drive({"speed": 0.0}, FRAME)
			worst = minf(worst, model.lowest())
			_note_step(model)
		_hsettle(model, {"speed": 1.5}, 60)
		_expect(model.state_name() == "move", category + ": locomoção")
		for i in 120:
			model.drive({"speed": 1.5}, FRAME)
			worst = minf(worst, model.lowest())
			_note_step(model)
		_expect(worst >= -0.02, "%s: o corpo não entra no chão: %.3f" % [category, worst])
		model.trigger("attack")
		model.drive({"speed": 1.5}, FRAME)
		_expect(model.state_name() == "attack", category + ": ataque")
		_hsettle(model, {"speed": 1.5}, 40)
		_expect(model.state_name() == "move" and model.attack_u < 0.0, category + ": o ataque termina sozinho")
		model.trigger("hurt")
		model.drive({"speed": 1.5}, FRAME)
		_expect(model.state_name() == "hurt", category + ": dano")
		_hsettle(model, {"speed": 0.0}, 40)
		_expect(model.state_name() == "idle", category + ": volta ao repouso depois do dano")
		model.trigger("defeat")
		_hsettle(model, {"speed": 0.0}, 60)
		_expect(model.state_name() == "defeat" and model.defeat_done(), category + ": derrota")
		model.trigger("attack")
		_hsettle(model, {"speed": 0.0}, 10)
		_expect(model.state_name() == "defeat" and model.attack_u < 0.0, category + ": derrotada não ataca nem reage")
		_expect(pose_step_worst <= CREATURE_STEP, "%s: transições suaves, maior passo %.3f" % [category, pose_step_worst])
		steps[category] = pose_step_worst
		# Transparência e realce chegam ao desenho.
		var mesh: MeshInstance3D = _first_mesh(model.root)
		model.set_alpha(0.4)
		_expect(is_equal_approx(mesh.material_override.albedo_color.a, 0.4), category + ": transparência")
		model.set_alpha(1.0)
		var before: float = mesh.material_override.albedo_color.r
		model.flash(Color(1, 0, 0), 0.2)
		_expect(mesh.material_override.albedo_color.r > before or before > 0.95, category + ": realce")
		made[0].queue_free()
	creature_extra["triangles"] = triangles
	creature_extra["pose_step_worst"] = steps

func _first_mesh(node: Node) -> MeshInstance3D:
	var stack: Array[Node] = [node]
	while not stack.is_empty():
		var n: Node = stack.pop_back()
		if n is MeshInstance3D:
			return n
		stack.append_array(n.get_children())
	return null

# --- Refinamento do LOTE-046-B: ataque e dano do slime, queda do golem ---

func _amorph_attack_and_hurt() -> void:
	var made := _make(Amorph, {})
	var model: Variant = made[1]
	_hsettle(model, {"speed": 0.0}, 60)
	var rest_z: float = model.blob.position.z
	var rest_stretch: float = model.blob.scale.z
	model.trigger("attack")
	var advance: Array = []
	var stretch: Array = []
	for i in 40:
		model.drive({"speed": 0.0}, FRAME)
		advance.append(model.blob.position.z - rest_z)
		stretch.append(model.blob.scale.z - rest_stretch)
	var peak: float = advance.max()
	var at := advance.find(peak)
	_expect(peak > 0.25 and absi(stretch.find(stretch.max()) - at) <= 1, "slime: avanço e alongamento chegam ao auge juntos (quadros %d e %d)" % [at, stretch.find(stretch.max())])
	var single := true
	for i in range(1, advance.size()):
		single = single and (advance[i] >= advance[i - 1] - 0.001 if i <= at else advance[i] <= advance[i - 1] + 0.001)
	_expect(single and absf(advance[advance.size() - 1]) < 0.01, "slime: um só avanço, seguido de recuperação até o lugar")
	_hsettle(model, {"speed": 0.0}, 60)
	model.trigger("hurt")
	var squash := 0.0
	var recoil := 0.0
	for i in 30:
		model.drive({"speed": 0.0}, FRAME)
		squash = minf(squash, model.s)
		recoil = minf(recoil, model.blob.position.z - rest_z)
	_expect(squash < -0.25 and squash > -0.55, "slime: achata de forma perceptível e discreta: %.3f" % squash)
	_expect(recoil < -0.15 and recoil > -0.25, "slime: recua um pouco: %.3f" % recoil)
	creature_extra["amorph"] = {"attack_advance": peak, "hurt_squash": squash, "hurt_recoil": recoil}
	made[0].queue_free()

func _golem_fall() -> void:
	var look: Dictionary = main._read_json("res://creature-looks.json")["by_id"]["golem"]
	var report := {}
	for slope in [0.0, 0.14, -0.12]:
		var made := _make(CreatureHumanoid, look)
		var model: Variant = made[1]
		var input := {"speed": 0.0, "ground_slope": slope}
		_hsettle(model, input, 60)
		var feet: Vector3 = _local(model, "ankle_l")
		model.trigger("defeat")
		var forward := 0.0
		var slide := 0.0
		var buried := 0.0
		var local_slope: float = slope * model.root.scale.z / model.root.scale.y
		for i in 60:
			model.drive(input, FRAME)
			var now: Vector3 = _local(model, "ankle_l")
			forward = maxf(forward, now.z - feet.z)
			slide = maxf(slide, Vector2(now.x - feet.x, now.z - feet.z).length())
			buried = maxf(buried, model.sink(local_slope))
		var head: Vector3 = _local(model, "head")
		var clearance: float = head.y + local_slope * head.z
		_expect(forward <= 0.02 and slide <= 0.2, "golem (inclinação %.2f): os pés ficam onde estavam (à frente %.3f, desvio %.3f)" % [slope, forward, slide])
		_expect(head.z < -1.2 and clearance >= 0.0 and clearance < 0.45, "golem (inclinação %.2f): deita para trás sobre o terreno (cabeça %.2f atrás, %.2f acima)" % [slope, -head.z, clearance])
		_expect(buried <= 0.06, "golem (inclinação %.2f): não atravessa o chão: %.3f" % [slope, buried])
		var ankle: Vector3 = _local(model, "ankle_l")
		var heel: float = ankle.y + local_slope * ankle.z
		_expect(heel > 0.04 and heel < 0.13, "golem (inclinação %.2f): os calcanhares terminam apoiados (tornozelo a %.3f do chão)" % [slope, heel])
		report[str(slope)] = {"feet_slide": slide, "head_clearance": clearance, "buried": buried, "ankle_height": heel}
		made[0].queue_free()
	creature_extra["golem_fall"] = report

func _local(model: Variant, joint: String) -> Vector3:
	return model.root.to_local(model.inner.joints[joint].global_position)

# --- Variações por configuração, sem código novo ---

func _variations() -> void:
	var small := _make(Amorph, {"scale": [0.5, 0.5, 0.5], "palette": {"body": [1.0, 0.0, 0.0]}})
	var big := _make(Amorph, {"scale": [2.0, 2.0, 2.0], "params": {"hop": 2.0}})
	_expect(small[1].root.scale == Vector3(0.5, 0.5, 0.5) and big[1].root.scale == Vector3(2, 2, 2), "escala por configuração")
	_expect(small[1].colors["body"] == Color(1, 0, 0) and big[1].colors["body"] != Color(1, 0, 0), "cor por configuração")
	var short := _make(Quadruped, {"params": {"leg": 0.6}})
	var tall := _make(Quadruped, {"params": {"leg": 1.4, "body": 1.3, "head": 1.4, "tail": 0.5}})
	short[1].drive({"speed": 0.0}, FRAME)
	tall[1].drive({"speed": 0.0}, FRAME)
	_expect(tall[1].body.position.y > short[1].body.position.y + 0.2, "proporção das patas por configuração")
	for variant in [short, tall, small, big]:
		var worst := 99.0
		for i in 120:
			variant[1].drive({"speed": 1.5}, FRAME)
			worst = minf(worst, variant[1].lowest())
		_expect(worst >= -0.02, "variação: o corpo não entra no chão: %.3f" % worst)
	var brute := _make(CreatureHumanoid, {"scale": [1.4, 1.4, 1.4], "params": {"head": 1.5, "arms": 1.4}})
	_expect(brute[1].inner.joints["head"].scale == Vector3.ONE * 1.5 and brute[1].inner.joints["shoulder_l"].scale == Vector3.ONE * 1.4, "proporção do humanoide por configuração")
	for pair in [small, big, short, tall, brute]:
		pair[0].queue_free()

# --- Muitas criaturas ao mesmo tempo ---

func _crowd() -> void:
	var random := RandomNumberGenerator.new()
	random.seed = 47
	var scripts := [Amorph, Quadruped, CreatureHumanoid]
	var models: Array = []
	var holders: Array = []
	var triangles := 0
	for i in CROWD:
		var s := random.randf_range(0.7, 1.4)
		var made := _make(scripts[i % 3], {"scale": [s, s, s], "palette": {}})
		made[0].position = Vector3(float(i % 8) * 2.0, 0.0, float(i / 8) * 2.0)
		models.append(made[1])
		holders.append(made[0])
		triangles += made[1].triangles()
	var start := Time.get_ticks_usec()
	var frames := 180
	var finite := true
	for f in frames:
		for i in CROWD:
			if random.randf() < 0.01:
				models[i].trigger(["attack", "hurt"][random.randi() % 2])
			models[i].drive({"speed": 1.5 if (i + f / 60) % 2 == 0 else 0.0}, FRAME)
	var ms := float(Time.get_ticks_usec() - start) / 1000.0 / frames
	for m in models:
		for v in m.pose_vector():
			finite = finite and is_finite(v)
	_expect(finite, "muitas criaturas: nenhuma pose inválida")
	_expect(ms <= CROWD_FRAME_MS, "%d criaturas: %.2f ms por quadro" % [CROWD, ms])
	creature_extra["crowd"] = {"count": CROWD, "triangles": triangles, "ms_per_frame": ms}
	for h in holders:
		h.queue_free()

# --- No Vale: eventos do Core, troca de aparência, substituição do modelo ---

func _in_vale() -> void:
	await _until(_idle)
	var before := JSON.stringify(main.state["entities"]) + JSON.stringify(main.predictor.body)
	var golem: Variant = main.views["golem"]["model"]
	var slime: Variant = main.views["slime-a"]["model"]
	main._event({"type": "damaged", "entity": "golem", "target": main.hero_id, "amount": "1"})
	_expect(golem.attack_u >= 0.0 and golem.state_name() == "attack", "o golem ataca quando o Core diz que atacou")
	for id in ["slime-a", "golem"]:
		var drawn: Node3D = main.views[id]["model"].root
		main._lunge(id, main.hero_id)
		await _frames(5)
		_expect((drawn.position.length() < 0.001) == (id == "slime-a"), id + ": avanço genérico só onde o modelo não tem o próprio")
		await _frames(20)
	main._event({"type": "damaged", "entity": main.hero_id, "target": "slime-a", "amount": "1"})
	_expect(slime.hurt_u >= 0.0 and slime.state_name() == "hurt", "o slime reage quando o Core diz que levou dano")
	main._event({"type": "damaged", "entity": main.hero_id, "target": "golem", "amount": "1"})
	await _frames(4)
	_expect(golem.hurt_u >= 0.0 or golem.state_name() in ["attack", "hurt"], "o golem reage ao dano")
	var slope: float = main.ground_slope_behind(main.views["golem"]["node"].position, golem.root.rotation.y)
	_expect(is_finite(slope) and absf(slope) <= main.SLOPE_LIMIT, "inclinação do terreno atrás do golem: %.3f" % slope)
	var corpses: int = main.creature_stats["corpses"]
	main._event({"type": "defeated", "entity": "slime-b"})
	_expect(main.corpses.size() == 1 and main.views["slime-b"]["model"] == null, "a derrota separa o corpo da criatura")
	var fallen: Variant = main.corpses[0]["model"]
	_expect(fallen.defeating, "o corpo começa a cair")
	await _frames(3)
	_expect(main.views["slime-b"]["model"] != null and main.creature_stats["revived"] >= 1, "o Core a mantém viva: um modelo novo volta")
	_expect(await _until(func() -> bool: return main.corpses.is_empty(), 8000) and fallen.defeat_done(), "o corpo cai e some")
	_expect(main.creature_stats["corpses"] == corpses + 1, "um corpo contado")
	_expect(before == JSON.stringify(main.state["entities"]) + JSON.stringify(main.predictor.body), "os eventos de apresentação não mudam o Core nem a previsão")
	# Troca de aparência só por configuração: outra categoria no lugar do slime-b, ids e Core iguais.
	var original: Dictionary = main.look_for("slime-b", "creature").duplicate(true)
	main.set_creature_look("slime-b", {"category": "quadruped", "scale": [1.0, 1.0, 1.0], "params": {"leg": 1.2}})
	_expect(main.views["slime-b"]["creature"] == "quadruped" and main.views["slime-b"]["model"] is Quadruped, "slime-b agora é quadrúpede, só por configuração")
	await _frames(3)
	main.creature_scripts["stub"] = StubCreature
	main.set_creature_look("slime-b", {"category": "stub"})
	await _frames(3)
	var stub: Variant = main.views["slime-b"]["model"]
	_expect(stub is StubCreature and stub.driven >= 2, "um modelo substituto recebe o mesmo contrato por quadro")
	main._event({"type": "damaged", "entity": main.hero_id, "target": "slime-b", "amount": "1"})
	_expect(stub.triggers == ["hurt"], "o substituto recebe os eventos")
	main._flash("slime-b", "x", Color.RED)
	main._lunge("slime-b", main.hero_id)   # o avanço do ataque usa a raiz do modelo; não pode falhar
	main.set_creature_look("slime-b", original)
	await _frames(3)
	_expect(main.views["slime-b"]["creature"] == "amorph" and main.views["slime-b"]["model"] is Amorph, "de volta à aparência original")
	_expect(before == JSON.stringify(main.state["entities"]) + JSON.stringify(main.predictor.body), "trocar de aparência não muda o Core nem a previsão")
	# O protagonista segue o mesmo, com todas as criaturas vestidas.
	_expect(main.views[main.hero_id]["model"] is Humanoid and main.predictor.divergences == 0, "o protagonista continua com o humanoide do 046-A")
	_verify()

# --- Combate de verdade (cenário de teste com a slime-a ao lado do herói) ---

func _fight() -> void:
	await _until(_idle)
	await _sync()
	var slime := "slime-a"
	var view: Dictionary = main.views[slime]
	main.yaw = 0.0
	_camera_frames(90)
	# Seleção: clicar onde a criatura é desenhada escolhe a criatura. Sem janela a tela tem 64×64, abaixo do mínimo suportado
	# (LOTE062): o painel das barras a cobriria inteira, então o clique é feito no tamanho de referência.
	var unsized: Vector2i = main.get_tree().root.size
	main.get_tree().root.size = Vector2i(1152, 648)
	await _frames(4)
	await _click(slime)
	await _until(_idle)
	await _sync()
	_expect(_hero()["target"] == slime, "seleção por clique na criatura desenhada: alvo %s, erro %s" % [str(_hero()["target"]), main.last_error])
	main.get_tree().root.size = unsized
	var xp0 := int(str(_hero()["experience"]))
	var hurts: int = main.creature_stats["hurt"]
	var tries := 0
	while main.entity(slime)["alive"] and tries < 60 and _hero()["alive"]:
		tries += 1
		var wait: int = int(_hero()["readyAt"]) - int(main.state["tick"])
		if wait > 0:
			await _ticks(wait)
			await _sync()
		await _press(KEY_SPACE)
	_expect(not main.entity(slime)["alive"], "a criatura foi derrotada pelo Core em %d ataques" % tries)
	await _frames(3)
	_expect(not view["node"].visible, "o nó da criatura derrotada some, como antes")
	_expect(main.creature_stats["hurt"] > hurts and main.creature_stats["defeat"] >= 1, "a criatura reagiu ao dano e à derrota")
	_expect(not main.corpses.is_empty() or main.creature_stats["corpses"] >= 1, "o corpo caiu")
	_expect(int(str(_hero()["experience"])) > xp0, "a recompensa chegou")
	_expect(not main.ring.visible, "a marca de seleção some com a criatura")
	_expect(main.predictor.divergences == 0, "previsão = Core no combate")
	creature_extra["fight_attacks"] = tries
	_verify()
	if main.options.has("saves"):
		await _fight_persistence(slime)

func _fight_persistence(slime: String) -> void:
	_tap(KEY_F5)
	await _frames(2)
	await _sync()
	_expect(main.last_error.is_empty(), "salvar com a criatura derrotada: %s" % main.last_error)
	var saved := _core()
	main.send({"op": "restart"}, "restart")
	await _sync()
	_expect(main.entity(slime)["alive"], "reiniciar devolve a criatura viva")
	_expect(await _until(func() -> bool: return main.views[slime]["model"] != null and main.views[slime]["node"].visible, 4000), "a criatura volta com um modelo novo")
	_tap(KEY_F9)
	await _frames(2)
	await _sync()
	_expect(_core() == saved and not main.entity(slime)["alive"], "carregar traz a criatura derrotada de volta")
	_expect(not main.views[slime]["node"].visible, "e ela continua fora de cena")
	_expect(main.predictor.divergences == 0, "previsão = Core depois de carregar")
	_verify()

func _creature_report() -> void:
	creature_extra["stats"] = main.creature_stats
	_expect(main.creature_stats["installed"] >= 3, "as criaturas do Vale foram vestidas")

# Capturas para a aceitação humana (precisa de janela: sem --headless; --shots <pasta>). Não entram na CI nem no repositório.
func _creature_shots() -> void:
	await _until(_idle)
	main.set_process(false)
	var folder := str(main.options.get("shots", "."))
	_place_hero(Vector3(12.0, main.art.height(12.0, 41.4), 41.4))
	main.zoom = 5.5
	main.zoom_view = 5.5
	var looks: Dictionary = main._read_json("res://creature-looks.json")["by_id"]
	var line := [["slime", Amorph, looks["slime-a"]], ["slime-azul", Amorph, looks["slime-b"]], ["quadrupede", Quadruped, {"scale": [1.0, 1.0, 1.0]}], ["golem", CreatureHumanoid, looks["golem"]]]
	var poses := [["repouso", "", 0.0, 60], ["locomocao", "", 1.5, 70], ["ataque", "attack", 0.0, 14], ["dano", "hurt", 0.0, 9], ["derrota", "defeat", 0.0, 60]]
	var models: Array = []
	var holders: Array = []
	for i in line.size():
		var made := _make(line[i][1], line[i][2])
		made[0].position = Vector3(10.4 + 1.5 * i, main.art.height(12.0, 43.0), 43.0)
		made[1].root.rotation.y = PI
		holders.append(made[0])
		models.append(made[1])
	for pose in poses:
		for model in models:
			model.defeating = false
			model.defeat = 0.0
			model.attack_u = -1.0
			model.hurt_u = -1.0
			for i in 30:
				model.drive({"speed": pose[2]}, FRAME)
			if pose[1] != "":
				model.trigger(pose[1])
			for i in pose[3]:
				model.drive({"speed": pose[2]}, FRAME)
		main.yaw = 0.0
		_camera_frames(120)
		await RenderingServer.frame_post_draw
		await RenderingServer.frame_post_draw
		main.get_viewport().get_texture().get_image().save_png("%s/creatures-%s.png" % [folder, pose[0]])
	for h in holders:
		h.queue_free()
	main.set_process(true)
