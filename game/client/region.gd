extends "res://terrain.gd"
# Cliente da região explorável (LOTE-045-C, EXPERIMENTAL): o mesmo cliente do terreno (previsão, câmera, salto, combate,
# saves) sobre o cenário "Vale dos Primeiros Passos". LOTE-046-C: por padrão region-behavior-scenario.json (0.5.0, com o
# comportamento das criaturas decidido no Core); region-scenario.json (0.4.0) continua para as suítes anteriores. Só muda a
# apresentação: o tema gráfico (region_art.gd) desenha o terreno que o Core entregou, mais os props do manifesto
# (region-art.json). Nenhuma regra mora aqui. O cenário do 045-B continua em terrain.tscn, para testes e regressões.

const RegionArt := preload("res://region_art.gd")
const RegionAutoplay := preload("res://behaviour_autoplay.gd")   # estende creature, humanoid e region_autoplay; acrescenta behaviour
const PROFILE_NAMES := {"passive": "passiva", "reactive": "reativa", "aggressive": "agressiva"}
const MODE_NAMES := {"idle": "repouso", "patrol": "patrulha", "chase": "perseguição", "attack": "ataque", "return": "retorno",
	"defeated": "derrotada", "respawn": "ressurgindo"}
const MOOD_DROP := 0.22            # m: a linha de perfil e estado, logo abaixo do nome
const Humanoid := preload("res://humanoid.gd")
const TICKS_PER_SECOND := 30.0     # a mesma cadência do Core, para converter vz (unidades por tick) em m/s
const MODEL_TAG_HEIGHT := 2.05     # o nome fica acima da cabeça do humanoide
const SPEED_SMOOTHING := 18.0      # 1/s: suavização da velocidade visual medida

# LOTE-046-A (EXPERIMENTAL): o personagem é um modelo trocável (ver o contrato em humanoid.gd). Ele só lê o estado que o
# Core entregou (chão, velocidade vertical) e o quanto o personagem desenhado andou; não move nada, não colide e não decide combate.
var model_script: Script = Humanoid
var model_stats := {"frames": 0, "states": {}, "min_clearance": 99.0, "max_speed": 0.0, "swaps": 0}

# LOTE-046-B (EXPERIMENTAL): as criaturas ganham modelos por categoria (amorfa, quadrúpede, humanoide), escolhidos e variados só
# por creature-looks.json (por id). Reagem aos eventos do Core (ataque, dano, derrota) e à velocidade visual; nada além disso.
const CREATURE_CATEGORIES := {
	"amorph": preload("res://creature_amorph.gd"),
	"quadruped": preload("res://creature_quadruped.gd"),
	"humanoid": preload("res://creature_humanoid.gd"),
}
const CORPSE_HOLD := 1.6           # s: o corpo derrotado fica no chão antes de sumir
const CORPSE_FADE := 0.6           # s: e some em transparência
const SLOPE_SAMPLES := [0.8, 1.6, 2.4]   # m atrás do corpo derrotado onde se mede a altura do terreno
const SLOPE_LIMIT := 0.35

var creature_scripts: Dictionary = CREATURE_CATEGORIES.duplicate()   # categoria -> script; substituível
var creature_looks := {}
var corpses: Array = []
var creature_stats := {"installed": 0, "attack": 0, "hurt": 0, "defeat": 0, "corpses": 0, "revived": 0, "respawned": 0}
var _looks_loaded := false

var art: RefCounted                # o tema em uso; trocá-lo não afeta o Core
var art_manifest := {}
var art_report := {}
var framed := false

func _init() -> void:
	default_scenario = "res://region-behavior-scenario.json"
	slot = "region"
	legacy_slot = "field"
	bridge.version = "0.4.0"

# O cenário decide o contrato. Com comportamento (0.5.0) o save vai para "valley" e F7 migra o de "region" (LOTE-046-C).
func reconnect(fault := "") -> bool:
	bridge.version = String(_read_json(scenario).get("version", "0.4.0"))
	if bridge.version == "0.5.0":
		if not options.has("slot"):
			slot = "valley"
		if not options.has("legacy-slot"):
			legacy_slot = "region"
	return super(fault)

# No Vale o save que o F7 converte não é o da grade: o texto herdado diz só "anterior".
func _help_text() -> String:
	return super().replace("save do espaço plano (slot field)", "o save anterior")

func _note(text: String) -> void:
	super(text.replace("save da grade", "save anterior"))

# O céu, a luz e o piso vêm do tema, depois que o terreno chega (ver _build_terrain).
func _build_scenery(_width: int, _height: int) -> void:
	pass

func _build_terrain() -> void:
	art_manifest = _read_json(str(options.get("art", ProjectSettings.globalize_path("res://region-art.json"))))
	art = RegionArt.new()
	art_report = art.build(self, terrain, art_manifest, TERRAIN_LAYER, {"shadows": not options.has("no-shadows")})

# Na primeira vez, a câmera já começa em volta do personagem (e não varre o mundo a partir da origem).
func _move_camera(delta: float) -> void:
	if not framed and not hero_id.is_empty() and views.has(hero_id):
		framed = true
		focus_view = views[hero_id]["node"].position + Vector3(0.0, CAMERA_LIFT, 0.0)
		seen_y = views[hero_id]["node"].position.y
	super(delta)

func _make_autoplay() -> Node:
	return RegionAutoplay.new()

# --- O personagem humanoide (LOTE-046-A) ---

func _dress(view: Dictionary, e: Dictionary) -> void:
	if e["kind"] == "character":
		_install_model(view)
	elif e["kind"] == "creature":
		_install_creature(view, e)

# Monta (ou refaz) o modelo de uma vista. As formas sintéticas ficam escondidas, não removidas: o resto do cliente as usa.
func _install_model(view: Dictionary) -> void:
	var old: Variant = view.get("model")
	if old != null and old.root != null:
		old.root.get_parent().remove_child(old.root)
		old.root.queue_free()
	var color: Color = view["color"]
	var model: Variant = model_script.new()
	model.build(view["node"], {"palette": {"tunic": [color.r * 0.9, color.g * 0.9, color.b * 0.9]}})
	view["model"] = model
	view["model_last"] = null
	view["model_speed"] = 0.0
	view["body"].visible = false
	if view["pivot"] != null:
		view["pivot"].visible = false
	view["tag"].position.y = MODEL_TAG_HEIGHT

# Troca o modelo de todos os personagens sem tocar em nenhuma regra: o Core, a previsão e a câmera não sabem dele.
func swap_model(script: Script) -> void:
	model_script = script
	model_stats["swaps"] += 1
	for view in views.values():
		if view.get("model") != null and not view.has("creature"):
			_install_model(view)

func _move_views(delta: float) -> void:
	super(delta)
	_animate(delta)
	_update_corpses(delta)

# Entrada da animação: o que o Core disse (chão, velocidade vertical) e a velocidade visual atual do personagem desenhado.
func _animate(delta: float) -> void:
	for id in views:
		var view: Dictionary = views[id]
		if view.has("creature"):
			_animate_creature(id, view, delta)
			continue
		var model: Variant = view.get("model")
		if model == null:
			continue
		var at: Vector3 = view["node"].position
		var last: Variant = view.get("model_last")
		var raw := 0.0
		if last != null and delta > 0.0:
			var step := Vector2(at.x - last.x, at.z - last.z).length()
			raw = step / delta if step < 1.5 else 0.0   # um salto de posição (carregar um save) não é velocidade
		view["model_last"] = at
		view["model_speed"] = lerpf(view["model_speed"], raw, 1.0 - exp(-SPEED_SMOOTHING * delta))
		var grounded := true
		var vz := 0.0
		if id == hero_id and not predictor.body.is_empty():
			grounded = bool(predictor.body["grounded"])
			vz = float(predictor.body["vz"]) * TICKS_PER_SECOND / Prediction.UNIT
		else:
			var e := entity(id)
			if not e.is_empty():
				grounded = bool(e.get("grounded", true))
				vz = float(e.get("vz", 0)) * TICKS_PER_SECOND / Prediction.UNIT
		model.drive({"grounded": grounded, "speed": view["model_speed"], "vz": vz}, delta)
		if view["pivot"] != null:
			model.root.rotation.y = view["pivot"].rotation.y
		if id == hero_id:
			_record(model, view)

# --- As criaturas (LOTE-046-B) ---

func _looks() -> Dictionary:
	if not _looks_loaded:
		_looks_loaded = true
		creature_looks = _read_json(str(options.get("looks", ProjectSettings.globalize_path("res://creature-looks.json"))))
	return creature_looks

# A aparência de uma criatura: por id, senão pela espécie, senão amorfa. Só dados; nenhuma regra.
func look_for(id: String, kind: String) -> Dictionary:
	var looks := _looks()
	return looks.get("by_id", {}).get(id, looks.get("by_kind", {}).get(kind, {"category": "amorph"}))

func _install_creature(view: Dictionary, e: Dictionary) -> void:
	var look := look_for(e["id"], e["kind"])
	var category: String = look.get("category", "amorph")
	var script: Script = creature_scripts.get(category, creature_scripts["amorph"])
	var old: Variant = view.get("model")
	if old != null and old.root != null and old.root.get_parent() != null:
		old.root.get_parent().remove_child(old.root)
		old.root.queue_free()
	var model: Variant = script.new()
	model.build(view["node"], look)
	view["model"] = model
	view["creature"] = category
	view["model_last"] = null
	view["model_speed"] = 0.0
	var toward := Vector3.ZERO
	if views.has(hero_id):
		toward = views[hero_id]["node"].position - view["node"].position
	view["model_yaw"] = atan2(toward.x, toward.z) if toward.length() > 0.1 else PI
	view["model_yaw_goal"] = view["model_yaw"]
	model.root.rotation.y = view["model_yaw"]
	view["body"].visible = false
	var height: Variant = model.get("tag_height")
	view["tag"].position.y = (float(height) if height != null else 1.2) * model.root.scale.y
	creature_stats["installed"] += 1

# Muda a aparência de uma criatura em tempo de execução, só por configuração (o modelo é refeito; o Core nem fica sabendo).
func set_creature_look(id: String, look: Dictionary) -> void:
	_looks()
	if not creature_looks.has("by_id"):
		creature_looks["by_id"] = {}
	creature_looks["by_id"][id] = look
	if views.has(id):
		_install_creature(views[id], entity(id))

func _animate_creature(id: String, view: Dictionary, delta: float) -> void:
	var model: Variant = view.get("model")
	var e := entity(id)
	if model == null:   # depois de uma derrota, quando o Core a devolve viva (reiniciar), volta com um modelo novo
		if not e.is_empty() and e["alive"]:
			_install_creature(view, e)
			creature_stats["revived"] += 1
		return
	var at: Vector3 = view["node"].position
	var last: Variant = view.get("model_last")
	var raw := 0.0
	if last != null and delta > 0.0:
		var moved := Vector2(at.x - last.x, at.z - last.z)
		raw = moved.length() / delta if moved.length() < 1.5 else 0.0
		if moved.length() > 0.004 and moved.length() < 1.5:
			view["model_yaw_goal"] = atan2(moved.x, moved.y)
	var mind: Variant = e.get("mind")
	if mind is Dictionary:
		if mind["mode"] == "attack":   # parada, golpeando: encara o alvo como o Core a orientou
			var angle := Prediction.angle_of(int(e["heading"]))
			view["model_yaw_goal"] = atan2(cos(angle), sin(angle))
		_show_mood(view, mind)
	view["model_last"] = at
	view["model_speed"] = lerpf(view["model_speed"], raw, 1.0 - exp(-SPEED_SMOOTHING * delta))
	view["model_yaw"] = lerp_angle(view["model_yaw"], view["model_yaw_goal"], 1.0 - exp(-10.0 * delta))
	model.root.rotation.y = view["model_yaw"]
	model.drive({"speed": view["model_speed"]}, delta)

# Perfil e estado que o Core informou, numa linha sob o nome (o texto do nome não muda). Só mostra; nenhuma regra.
func _show_mood(view: Dictionary, mind: Dictionary) -> void:
	var tag: Label3D = view["tag"]
	var mood: Label3D = view.get("mood")
	if mood == null:
		mood = tag.duplicate() as Label3D
		mood.position = Vector3(0.0, -MOOD_DROP, 0.0)
		tag.add_child(mood)
		view["mood"] = mood
	mood.text = "%s · %s" % [PROFILE_NAMES.get(mind["profile"], mind["profile"]), MODE_NAMES.get(mind["mode"], mind["mode"])]
	mood.pixel_size = tag.pixel_size * 0.8
	mood.modulate.a = tag.modulate.a

# Cada evento do Core, antes do tratamento de sempre: as criaturas reagem; nada do que acontece aqui volta para o Core.
func _event(event: Dictionary) -> void:
	match event["type"]:
		"damaged":
			var attacker: Variant = views.get(event["entity"])
			var target: Variant = views.get(event["target"])
			if attacker != null and attacker.has("creature") and attacker.get("model") != null:
				attacker["model"].trigger("attack")
				creature_stats["attack"] += 1
				if target != null:
					var to: Vector3 = target["goal"] - attacker["goal"]
					if to.length() > 0.01:
						attacker["model_yaw_goal"] = atan2(to.x, to.z)
			if target != null and target.has("creature") and target.get("model") != null:
				target["model"].trigger("hurt")
				creature_stats["hurt"] += 1
		"defeated":
			var view: Variant = views.get(event["entity"])
			if view != null and view.has("creature"):
				_spawn_corpse(view)
		"respawned":   # ressurge já na origem: a vista não desliza do lugar da derrota até lá
			var view: Variant = views.get(event["entity"])
			if view != null:
				view["node"].position = view["goal"]
				view["model_last"] = null
				creature_stats["respawned"] += 1
				_note("%s ressurgiu" % event["entity"])

# A derrota: o nó da criatura some (o Core a deu como morta), mas o modelo continua numa peça à parte até terminar de cair.
func _spawn_corpse(view: Dictionary) -> void:
	var model: Variant = view.get("model")
	if model == null:
		return
	var holder := Node3D.new()
	holder.name = "Fallen"
	add_child(holder)
	holder.position = view["node"].position
	model.root.reparent(holder, true)
	model.trigger("defeat")
	view["model"] = null
	corpses.append({"model": model, "holder": holder, "age": 0.0, "slope": ground_slope_behind(holder.position, model.root.rotation.y)})
	creature_stats["defeat"] += 1
	creature_stats["corpses"] += 1

# Inclinação do terreno desenhado atrás de quem olha para `yaw` (a maior das amostras, para o corpo não atravessar o chão).
# Só lê a altura; não move nem decide nada.
func ground_slope_behind(at: Vector3, yaw: float) -> float:
	var back := Vector2(-sin(yaw), -cos(yaw))
	var here: float = art.height(at.x, at.z, false)
	var slope := -INF
	for distance: float in SLOPE_SAMPLES:
		var p := Vector2(at.x, at.z) + back * distance
		slope = maxf(slope, (art.height(p.x, p.y, false) - here) / distance)
	return clampf(slope, -SLOPE_LIMIT, SLOPE_LIMIT)

func _update_corpses(delta: float) -> void:
	for i in range(corpses.size() - 1, -1, -1):
		var c: Dictionary = corpses[i]
		c["age"] += delta
		c["model"].drive({"speed": 0.0, "ground_slope": c["slope"]}, delta)
		if c["age"] > CORPSE_HOLD:
			c["model"].set_alpha(clampf(1.0 - (c["age"] - CORPSE_HOLD) / CORPSE_FADE, 0.0, 1.0))
		if c["age"] > CORPSE_HOLD + CORPSE_FADE:
			c["holder"].queue_free()
			corpses.remove_at(i)

func _record(model: Variant, view: Dictionary) -> void:
	model_stats["frames"] += 1
	var name: String = model.state_name()
	model_stats["states"][name] = int(model_stats["states"].get(name, 0)) + 1
	model_stats["max_speed"] = maxf(model_stats["max_speed"], view["model_speed"])
	if model is Humanoid and model.grounded_weight > 0.98 and model.landing <= 0.0:
		model_stats["min_clearance"] = minf(model_stats["min_clearance"], model.lowest_ankle() - Humanoid.ANKLE)
