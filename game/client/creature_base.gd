extends RefCounted
# Base visual das criaturas (LOTE-046-B, EXPERIMENTAL). Só apresentação: nada aqui move, colide, causa dano ou decide combate.
#
# Toda criatura tem os mesmos estados e a mesma lógica de animação (esta classe); cada categoria (amorfa, quadrúpede, humanoide)
# só desenha o corpo (`_build`) e dá a pose de cada estado (`_step`). Variações de escala, cor e proporção vêm da configuração
# (`look`), nunca de código novo. Contrato do modelo (o mesmo do humanoide do LOTE-046-A, mais `trigger`):
#   build(parent, look) -> Node3D        monta o modelo sob `parent` e devolve a raiz
#   drive(input, delta)                  input = {speed: m/s}; chamado por quadro. LOTE-047-A: `attack_u` (0..1, 0,5 = impacto;
#                                        -1 = sem ataque) vem do ciclo autoritativo do Core e substitui o relógio próprio do ataque
#   trigger(kind)                        "attack" | "hurt" | "defeat": reação a um evento autoritativo (nunca o contrário)
#   attachment(name) -> Node3D           ponto de associação (ou null)
#   set_alpha(a), flash(color, seconds), state_name()
# `look` = {"category": ..., "scale": [x, y, z], "palette": {nome: [r, g, b]}, "params": {...}} (ver creature-looks.json).

const STATES := ["idle", "move", "attack", "hurt", "defeat"]
const ATTACK_SECONDS := 0.5
const HURT_SECONDS := 0.35
const DEFEAT_SECONDS := 0.7
const MOVE_FROM := 0.15                   # m/s: abaixo disso, repouso
const MOVE_FULL := 0.6
const BLEND_RATE := 12.0
const CATEGORY := "base"

var root: Node3D
var look := {}
var params := {}
var materials := {}                       # categoria de cor -> StandardMaterial3D
var colors := {}
var attachments := {}
var weights := {"idle": 1.0, "move": 0.0}
var attack := 0.0                         # envelope do ataque: < 0 na preparação, até 1 no golpe
var attack_u := -1.0                      # 0..1 durante o ataque, -1 fora dele
var hurt := 0.0                           # envelope da reação ao dano (0..1)
var hurt_u := -1.0
var defeat := 0.0                         # 0..1, trava em 1 depois da derrota
var defeating := false
var phase := 0.0
var clock := 0.0
var speed_now := 0.0
var tag_height := 1.2                     # m, sem a escala: onde o nome fica
var alpha := 1.0
var ground_slope := 0.0                   # subida do terreno (m por m) atrás da criatura; só para apoiar o desenho da queda
var flash_color := Color.WHITE
var flash_amount := 0.0
var _mesh_cache := {}

# --- A categoria preenche estes ---

func _palette() -> Dictionary:
	return {}

func _build() -> void:
	pass

func _stride() -> float:
	return 1.0

func _step(_delta: float) -> void:
	pass

func _refresh_extra() -> void:
	pass

func pose_vector() -> PackedFloat32Array:
	return PackedFloat32Array()

# A altura da parte mais baixa do corpo acima da sola (m, sem a escala); só vale de pé (repouso e locomoção).
func lowest() -> float:
	return 0.0

# --- Comum ---

func build(parent: Node3D, look_in: Dictionary = {}) -> Node3D:
	look = look_in
	params = look.get("params", {})
	var palette: Dictionary = _palette().duplicate(true)
	palette.merge(look.get("palette", {}), true)
	for key in palette:
		var c: Array = palette[key]
		colors[key] = Color(c[0], c[1], c[2])
		var material := StandardMaterial3D.new()
		material.albedo_color = colors[key]
		material.roughness = 0.85
		materials[key] = material
	root = Node3D.new()
	root.name = "Creature"
	var s: Array = look.get("scale", [1.0, 1.0, 1.0])
	root.scale = Vector3(s[0], s[1], s[2])
	parent.add_child(root)
	_build()
	_refresh_colors()
	_step(0.0)
	return root

func trigger(kind: String) -> void:
	match kind:
		"attack":
			if not defeating:
				attack_u = 0.0
		"hurt":
			if not defeating:
				hurt_u = 0.0
				_on_hurt()
		"defeat":
			defeating = true

func _on_hurt() -> void:
	pass

func drive(input: Dictionary, delta: float) -> void:
	delta = clampf(delta, 0.0, 0.1)
	speed_now = maxf(0.0, float(input.get("speed", 0.0)))
	ground_slope = float(input.get("ground_slope", ground_slope))
	var ease := 1.0 - exp(-BLEND_RATE * delta)
	weights["move"] = lerpf(weights["move"], smoothstep(MOVE_FROM, MOVE_FULL, speed_now), ease)
	weights["idle"] = 1.0 - weights["move"]
	attack = 0.0
	if input.has("attack_u"):   # a fase vem do Core
		attack_u = -1.0 if defeating else clampf(float(input["attack_u"]), -1.0, 0.999)
	elif attack_u >= 0.0:
		attack_u += delta / ATTACK_SECONDS
		if attack_u >= 1.0:
			attack_u = -1.0
	if attack_u >= 0.0:   # preparação (negativa) e golpe
		attack = -0.35 * sin(PI * attack_u / 0.3) if attack_u < 0.3 else sin(PI * (attack_u - 0.3) / 0.7)
	hurt = 0.0
	if hurt_u >= 0.0:
		hurt_u += delta / HURT_SECONDS
		if hurt_u >= 1.0:
			hurt_u = -1.0
		else:
			hurt = sin(PI * hurt_u)
	defeat = move_toward(defeat, 1.0 if defeating else 0.0, delta / DEFEAT_SECONDS)
	clock += delta
	phase = fmod(phase + TAU * minf(speed_now, 6.0) / _stride() * delta, TAU * 8.0)
	_step(delta)

# Verdadeiro se a pose de ataque já contém o avanço: o cliente então não soma o avanço genérico (main.gd, `_lunge`).
func own_lunge() -> bool:
	return false

func state_name() -> String:
	if defeat > 0.5:
		return "defeat"
	if attack_u >= 0.0:
		return "attack"
	if hurt_u >= 0.0:
		return "hurt"
	return "move" if weights["move"] > 0.5 else "idle"

func defeat_done() -> bool:
	return defeating and defeat >= 1.0

func attachment(point: String) -> Node3D:
	return attachments.get(point)

# Interpolação suave entre pontos [u, valor] (u crescente de 0 a 1).
static func curve(u: float, points: Array) -> float:
	for i in range(1, points.size()):
		if u <= points[i][0]:
			var a: Array = points[i - 1]
			var b: Array = points[i]
			return lerpf(a[1], b[1], smoothstep(0.0, 1.0, inverse_lerp(a[0], b[0], u)))
	return points[points.size() - 1][1]

# --- Cor, transparência, realce ---

func set_alpha(value: float) -> void:
	alpha = clampf(value, 0.0, 1.0)
	_refresh_colors()

func flash(color: Color, seconds: float) -> void:
	flash_color = color
	flash_amount = 1.0
	_refresh_colors()
	if root != null and root.is_inside_tree():
		root.create_tween().tween_method(_set_flash, 1.0, 0.0, seconds)

func _set_flash(amount: float) -> void:
	flash_amount = amount
	_refresh_colors()

func _refresh_colors() -> void:
	for key in materials:
		var c: Color = colors[key].lerp(flash_color, flash_amount * 0.8)
		var material: StandardMaterial3D = materials[key]
		material.albedo_color = Color(c, alpha)
		material.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA if alpha < 0.999 else BaseMaterial3D.TRANSPARENCY_DISABLED
	_refresh_extra()

# --- Montagem ---

func _joint(joint_name: String, parent: Node3D, at: Vector3) -> Node3D:
	var node := Node3D.new()
	node.name = joint_name
	node.position = at
	parent.add_child(node)
	return node

func _attach(point: String, parent: Node3D, at: Vector3) -> void:
	var node := _joint("Attach_" + point, parent, at)
	attachments[point] = node

func _mesh_of(key: String, make: Callable) -> Mesh:
	if not _mesh_cache.has(key):
		_mesh_cache[key] = make.call()
	return _mesh_cache[key]

func _put(parent: Node3D, mesh: Mesh, category: String, at: Vector3) -> MeshInstance3D:
	var node := MeshInstance3D.new()
	node.mesh = mesh
	node.material_override = materials[category]
	node.position = at
	parent.add_child(node)
	return node

func _box(parent: Node3D, size: Vector3, category: String, at: Vector3) -> MeshInstance3D:
	return _put(parent, _mesh_of("box%s" % size, func() -> Mesh:
		var m := BoxMesh.new()
		m.size = size
		return m), category, at)

func _capsule(parent: Node3D, radius: float, height: float, category: String, at: Vector3) -> MeshInstance3D:
	return _put(parent, _mesh_of("cap%s%s" % [radius, height], func() -> Mesh:
		var m := CapsuleMesh.new()
		m.radius = radius
		m.height = maxf(height, radius * 2.0)
		m.radial_segments = 8
		m.rings = 2
		return m), category, at)

func _sphere(parent: Node3D, radius: float, height: float, category: String, at: Vector3) -> MeshInstance3D:
	return _put(parent, _mesh_of("sph%s%s" % [radius, height], func() -> Mesh:
		var m := SphereMesh.new()
		m.radius = radius
		m.height = height
		m.radial_segments = 12
		m.rings = 6
		return m), category, at)

# Triângulos do modelo (contagem do motor).
func triangles() -> int:
	var total := 0
	var stack: Array[Node] = [root]
	while not stack.is_empty():
		var node: Node = stack.pop_back()
		if node is MeshInstance3D and node.mesh != null:
			total += int(node.mesh.get_faces().size() / 3)
		stack.append_array(node.get_children())
	return total
