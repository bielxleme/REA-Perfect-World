extends "res://terrain.gd"
# Cliente da região explorável (LOTE-045-C, EXPERIMENTAL): o mesmo cliente do terreno (previsão, câmera, salto, combate,
# saves) sobre o cenário "Vale dos Primeiros Passos" (region-scenario.json, contrato 0.4.0 sem alteração). Só muda a
# apresentação: o tema gráfico (region_art.gd) desenha o terreno que o Core entregou, mais os props do manifesto
# (region-art.json). Nenhuma regra mora aqui. O cenário do 045-B continua em terrain.tscn, para testes e regressões.

const RegionArt := preload("res://region_art.gd")
const RegionAutoplay := preload("res://humanoid_autoplay.gd")   # estende region_autoplay.gd (suítes region*) e acrescenta humanoid
const Humanoid := preload("res://humanoid.gd")
const TICKS_PER_SECOND := 30.0     # a mesma cadência do Core, para converter vz (unidades por tick) em m/s
const MODEL_TAG_HEIGHT := 2.05     # o nome fica acima da cabeça do humanoide
const SPEED_SMOOTHING := 18.0      # 1/s: suavização da velocidade visual medida

# LOTE-046-A (EXPERIMENTAL): o personagem é um modelo trocável (ver o contrato em humanoid.gd). Ele só lê o estado que o
# Core entregou (chão, velocidade vertical) e o quanto o personagem desenhado andou; não move nada, não colide e não decide combate.
var model_script: Script = Humanoid
var model_stats := {"frames": 0, "states": {}, "min_clearance": 99.0, "max_speed": 0.0, "swaps": 0}

var art: RefCounted                # o tema em uso; trocá-lo não afeta o Core
var art_manifest := {}
var art_report := {}
var framed := false

func _init() -> void:
	default_scenario = "res://region-scenario.json"
	slot = "region"
	legacy_slot = "field"
	bridge.version = "0.4.0"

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
		if view.get("model") != null:
			_install_model(view)

func _move_views(delta: float) -> void:
	super(delta)
	_animate(delta)

# Entrada da animação: o que o Core disse (chão, velocidade vertical) e a velocidade visual atual do personagem desenhado.
func _animate(delta: float) -> void:
	for id in views:
		var view: Dictionary = views[id]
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

func _record(model: Variant, view: Dictionary) -> void:
	model_stats["frames"] += 1
	var name: String = model.state_name()
	model_stats["states"][name] = int(model_stats["states"].get(name, 0)) + 1
	model_stats["max_speed"] = maxf(model_stats["max_speed"], view["model_speed"])
	if model is Humanoid and model.grounded_weight > 0.98 and model.landing <= 0.0:
		model_stats["min_clearance"] = minf(model_stats["min_clearance"], model.lowest_ankle() - Humanoid.ANKLE)
