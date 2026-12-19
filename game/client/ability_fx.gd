extends RefCounted
# Efeitos visuais das habilidades (LOTE-047-B, EXPERIMENTAL): formas simples, provisórias. Só apresentação: tudo aqui desenha um
# resultado que o Core já decidiu (evento `invoked`) ou um efeito que o estado diz estar ativo.
#
# Contrato (substituível; ver region.gd `fx_script`). O `visual` de cada habilidade escolhe a entrada em ability-looks.json:
#   build(parent: Node3D, looks: Dictionary) -> void
#   play(visual, from: Vector3, to: Vector3, radius: float, landed: bool) -> void     no impacto ou no erro
#   charge(view: Dictionary, visual, u: float) -> void                                na preparação, 0..1; u < 0 apaga
#   auras(view: Dictionary, active: Dictionary) -> void                               {habilidade: visual} dos efeitos ativos

const FALLBACK := {"shape": "burst", "color": [1.0, 1.0, 1.0]}
const CHEST := Vector3(0, 1.0, 0)

var parent: Node3D
var looks := {}
var stats := {"played": {}, "auras": 0, "charges": 0}
var _meshes := {}

func build(holder: Node3D, config: Dictionary) -> void:
	parent = holder
	looks = config

func look(visual: String) -> Dictionary:
	return looks.get(visual, FALLBACK)

func _paint(color: Array, alpha: float) -> StandardMaterial3D:
	var material := StandardMaterial3D.new()
	material.albedo_color = Color(color[0], color[1], color[2], alpha)
	material.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	material.cull_mode = BaseMaterial3D.CULL_DISABLED
	return material

func _mesh(kind: String) -> Mesh:
	if not _meshes.has(kind):
		match kind:
			"ring":
				var torus := TorusMesh.new()
				torus.inner_radius = 0.86
				torus.outer_radius = 1.0
				torus.rings = 40
				torus.ring_segments = 6
				_meshes[kind] = torus
			"spike":
				var cone := CylinderMesh.new()
				cone.top_radius = 0.0
				cone.bottom_radius = 0.09
				cone.height = 0.28
				cone.radial_segments = 6
				_meshes[kind] = cone
			_:
				var sphere := SphereMesh.new()
				sphere.radius = 1.0
				sphere.height = 2.0
				sphere.radial_segments = 16
				sphere.rings = 8
				_meshes[kind] = sphere
	return _meshes[kind]

func _piece(holder: Node3D, kind: String, color: Array, alpha: float, size: float, at: Vector3) -> MeshInstance3D:
	var piece := MeshInstance3D.new()
	piece.mesh = _mesh(kind)
	piece.material_override = _paint(color, alpha)
	piece.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	piece.scale = Vector3.ONE * size
	piece.position = at
	holder.add_child(piece)
	return piece

# Cresce (ou sobe) e some; a peça se apaga sozinha.
func _fade(piece: MeshInstance3D, size: Vector3, time: float, wait := 0.0, rise := 0.0) -> void:
	var tween := piece.create_tween()
	tween.tween_interval(maxf(wait, 0.001))
	tween.tween_property(piece, "scale", size, time)
	tween.parallel().tween_property(piece.material_override, "albedo_color:a", 0.0, time)
	if rise != 0.0:
		tween.parallel().tween_property(piece, "position:y", piece.position.y + rise, time)
	tween.tween_callback(piece.queue_free)

func play(visual: String, from: Vector3, to: Vector3, radius: float, landed: bool) -> void:
	var style := look(visual)
	var color: Array = style["color"]
	stats["played"][visual] = int(stats["played"].get(visual, 0)) + 1
	if not landed:
		_fade(_piece(parent, "ball", [0.7, 0.7, 0.7], 0.4, 0.1, to + CHEST), Vector3.ONE * 0.35, 0.25)
		return
	match style["shape"]:
		"bolt":
			var ball := _piece(parent, "ball", color, 0.95, 0.2, from + CHEST)
			var tween := ball.create_tween()
			tween.tween_property(ball, "position", to + CHEST * 0.6, 0.1)
			tween.tween_callback(ball.queue_free)
			_fade(_piece(parent, "ball", color, 0.7, 0.05, to + CHEST * 0.6), Vector3.ONE * 0.75, 0.3, 0.1)
		"ring":
			var wide := maxf(radius, 1.0)
			for i in 2:
				_fade(_piece(parent, "ring", color, 0.8, 0.3, from + Vector3(0, 0.15 + 0.2 * i, 0)), Vector3(wide, 1.0, wide), 0.4, 0.08 * i)
		"rise":
			for i in 10:
				var angle := TAU * i / 10.0
				var at := from + Vector3(cos(angle), 0, sin(angle)) * 0.55 + Vector3(0, 0.15 * (i % 3), 0)
				_fade(_piece(parent, "ball", color, 0.9, 0.08, at), Vector3.ONE * 0.05, 0.8, 0.03 * i, 1.8)
		"shell":
			_fade(_piece(parent, "ball", color, 0.5, 0.4, from + CHEST), Vector3.ONE * 1.3, 0.4)
		"hex":
			_fade(_piece(parent, "ring", color, 0.9, 0.9, to + Vector3(0, 1.9, 0)), Vector3.ONE * 0.3, 0.45, 0.0, -1.5)
		"drip":
			for i in 3:
				var cut := _piece(parent, "spike", color, 0.95, 1.6, to + Vector3(0.2 * (i - 1), 0.7 + 0.12 * i, 0))
				cut.rotation.z = 1.1
				_fade(cut, Vector3(1.0, 4.0, 1.0), 0.3, 0.05 * i)
		_:
			_fade(_piece(parent, "ball", color, 0.85, 0.15, to + CHEST * 0.7), Vector3.ONE * 0.8, 0.22)
			_fade(_piece(parent, "ring", color, 0.9, 0.2, to + CHEST * 0.7), Vector3.ONE, 0.28)

func charge(view: Dictionary, visual: String, u: float) -> void:
	var glow: Variant = view.get("glow")
	if u < 0.0:
		if glow != null:
			glow.queue_free()
			view.erase("glow")
		return
	if glow == null:
		glow = _piece(view["node"], "ball", look(visual)["color"], 0.75, 0.05, Vector3(0, 1.35, 0))
		view["glow"] = glow
		stats["charges"] += 1
	glow.scale = Vector3.ONE * (0.05 + 0.12 * u)
	var model: Variant = view.get("model")
	if model != null and model.has_method("attachment") and model.attachment("hand_r") != null:
		glow.global_position = model.attachment("hand_r").global_position

func auras(view: Dictionary, active: Dictionary) -> void:
	var shown: Dictionary = view.get_or_add("auras", {})
	for ability in shown.keys():
		if not active.has(ability):
			shown[ability].queue_free()
			shown.erase(ability)
	for ability in active:
		if not shown.has(ability):
			shown[ability] = _aura(view["node"], look(active[ability]))
			stats["auras"] += 1
		shown[ability].rotation.y = fmod(Time.get_ticks_msec() / 1000.0 * 1.6, TAU)

func _aura(node: Node3D, style: Dictionary) -> Node3D:
	var holder := Node3D.new()
	node.add_child(holder)
	var color: Array = style["color"]
	match style["shape"]:
		"shell":
			_piece(holder, "ball", color, 0.16, 1.05, CHEST * 0.95)
			_piece(holder, "ring", color, 0.5, 0.75, Vector3(0, 0.12, 0))
		"hex":
			for i in 3:
				var angle := TAU * i / 3.0
				_piece(holder, "spike", color, 0.9, 1.0, Vector3(cos(angle) * 0.45, 1.35, sin(angle) * 0.45)).rotation.x = PI
		"drip":
			for i in 4:
				var angle := TAU * i / 4.0
				_piece(holder, "ball", color, 0.9, 0.07, Vector3(cos(angle) * 0.5, 0.35 + 0.15 * (i % 2), sin(angle) * 0.5))
		_:
			_piece(holder, "ring", color, 0.6, 0.6, Vector3(0, 0.1, 0))
	return holder
