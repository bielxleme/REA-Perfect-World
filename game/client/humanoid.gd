extends RefCounted
# Humanoide original e animado (LOTE-046-A, EXPERIMENTAL). Só apresentação: nada aqui move, colide ou decide combate.
#
# Contrato do modelo (qualquer outro modelo pode substituir este sem tocar nas mecânicas; ver region.gd `model_script`):
#   build(parent: Node3D, look: Dictionary) -> Node3D     monta o modelo sob `parent` e devolve a raiz (`root`)
#   drive(input: Dictionary, delta: float) -> void        input = {grounded: bool, speed: m/s, vz: m/s}; chamado por quadro
#       LOTE-047-A, opcionais: attack_u (0..1, 0,5 = impacto; -1 = sem ataque) e attack_style ("melee" | "ranged";
#       LOTE-047-B: "cast" | "slam" | "channel")
#   react() -> void                                        opcional: recuo ao sofrer dano (LOTE-047-A)
#   attachment(name: String) -> Node3D                     ponto de associação (arma, equipamento, cosmético) ou null
#       LOTE-048-C, opcionais (equipment_visuals.gd os usa se existirem): adopt(key, color) -> StandardMaterial3D e release(prefix)
#       põem materiais de equipamento sob a mesma transparência e realce do corpo; set_equipment(grip, tip) diz a empunhadura
#       ("none" | "blade" | "staff") e o ponto da ponta da arma; emitter_point() -> Vector3 (global) é de onde sai o feixe do tiro
#   set_alpha(alpha: float) -> void                        transparência (a câmera encosta no personagem)
#   flash(color: Color, seconds: float) -> void            realce de dano/nível
#   state_name() -> String                                 estado dominante da animação (diagnóstico)
#
# Esqueleto: hierarquia de Node3D articulados (quadril, coluna, peito, pescoço, cabeça, ombros, cotovelos, punhos,
# quadris, joelhos, tornozelos). As animações são poses sobre essa hierarquia, misturadas por pesos que mudam
# suavemente. Outro modelo pode usar Skeleton3D e clipes importados atrás do mesmo contrato.
#
# O personagem olha para +Z local; a raiz é girada de fora (o rumo vem do Core). A sola fica em y = 0 da raiz.

const THIGH := 0.45
const SHIN := 0.43
const ANKLE := 0.07                       # altura do tornozelo acima da sola
const HIP_DROP := 0.03                    # quadril (junta da perna) abaixo do centro da pelve
const HIPS_STAND := THIGH + SHIN + ANKLE + HIP_DROP
const HIPS_AIR := HIPS_STAND - 0.04
const HEIGHT := 1.78                      # m, com o cabelo
const BLEND_RATE := 12.0                  # 1/s: rapidez da troca entre estados
const GROUND_RATE := 14.0
const WALK_FROM := 0.15                   # m/s: abaixo disso, repouso
const WALK_FULL := 0.7
const RUN_FROM := 2.4                     # m/s: a corrida é só a representação visual de uma velocidade alta
const RUN_FULL := 3.8
const STRIDE_WALK := 1.35                 # m por ciclo (dois passos) na caminhada
const STRIDE_RUN := 2.4
const LANDING_SECONDS := 0.28
const HURT_SECONDS := 0.35
const STATES := ["idle", "walk", "run", "jump", "fall", "defeat"]
const ATTACHMENT_POINTS := ["hand_r", "hand_l", "back", "hip_r", "hip_l", "head_top", "chest_front", "foot_r", "foot_l"]
const JOINTS := ["hips", "spine", "chest", "neck", "head", "shoulder_l", "elbow_l", "wrist_l", "shoulder_r", "elbow_r", "wrist_r",
	"hip_l", "knee_l", "ankle_l", "hip_r", "knee_r", "ankle_r"]
const PALETTE := {
	"skin": [0.87, 0.70, 0.56], "hair": [0.24, 0.16, 0.10], "tunic": [0.22, 0.42, 0.72],
	"trousers": [0.34, 0.29, 0.23], "boots": [0.20, 0.14, 0.10], "belt": [0.46, 0.31, 0.16],
}

var root: Node3D
var joints := {}                          # nome -> Node3D
var attachments := {}                     # nome -> Node3D
var materials := {}                       # categoria -> StandardMaterial3D
var colors := {}                          # categoria -> Color (sem transparência nem realce)
var weights := {"idle": 1.0, "walk": 0.0, "run": 0.0, "jump": 0.0, "fall": 0.0, "defeat": 0.0}
var grounded_weight := 1.0
var phase := 0.0                          # fase do passo (rad)
var clock := 0.0                          # relógio da respiração
var landing := 0.0                        # agachamento do pouso agora (0 a 1): sobe e desce suave em LANDING_SECONDS
var land_strength := 0.0
var land_time := -1.0                     # < 0: sem pouso em andamento
var air_time := 0.0
var attack_u := -1.0                      # fase do ataque que o Core informou (o modelo não a decide)
var attack_style := "melee"
var hurt_time := -1.0
var in_air := false
var alpha := 1.0
var flash_color := Color.WHITE
var flash_amount := 0.0
var _mesh_cache := {}
var grip := "none"                        # empunhadura (LOTE-048-C): só desenho; o Core não a conhece
var weapon_tip: Node3D                    # ponta da arma empunhada, se houver
var weapon_pivot: Node3D                  # o suporte da arma na mão: a animação o vira ao mirar com o cajado
var _weapon_base := Vector3.ZERO
var defeat := 0.0                         # LOTE-050-A-R1: só apresentação; o Core já decidiu a queda

func build(parent: Node3D, look: Dictionary = {}) -> Node3D:
	var palette: Dictionary = PALETTE.duplicate(true)
	palette.merge(look.get("palette", {}), true)
	for key in palette:
		var c: Array = palette[key]
		colors[key] = Color(c[0], c[1], c[2])
		var material := StandardMaterial3D.new()
		material.albedo_color = colors[key]
		material.roughness = 0.9
		materials[key] = material
	root = Node3D.new()
	root.name = "Humanoid"
	parent.add_child(root)
	var hips := _joint("hips", root, Vector3(0, HIPS_STAND, 0))
	_box(hips, Vector3(0.32, 0.16, 0.2), "trousers", Vector3(0, 0.0, 0))
	var spine := _joint("spine", hips, Vector3(0, 0.06, 0))
	_box(spine, Vector3(0.32, 0.14, 0.2), "tunic", Vector3(0, 0.05, 0))
	_box(spine, Vector3(0.345, 0.05, 0.215), "belt", Vector3(0, -0.01, 0))
	var chest := _joint("chest", spine, Vector3(0, 0.12, 0))
	_box(chest, Vector3(0.38, 0.28, 0.22), "tunic", Vector3(0, 0.12, 0))
	var neck := _joint("neck", chest, Vector3(0, 0.28, 0))
	_capsule(neck, 0.05, 0.12, "skin", Vector3(0, 0.03, 0))
	var head := _joint("head", neck, Vector3(0, 0.08, 0))
	_sphere(head, 0.115, 0.23, "skin", Vector3(0, 0.1, 0))
	_sphere(head, 0.122, 0.15, "hair", Vector3(0, 0.15, -0.012))
	_box(head, Vector3(0.03, 0.04, 0.04), "skin", Vector3(0, 0.095, 0.118))   # nariz: mostra para onde olha
	for side in [["l", 1.0], ["r", -1.0]]:
		var s: String = side[0]
		var sign: float = side[1]
		var shoulder := _joint("shoulder_" + s, chest, Vector3(0.22 * sign, 0.24, 0))
		_sphere(shoulder, 0.065, 0.13, "tunic", Vector3.ZERO)
		var elbow := _joint("elbow_" + s, shoulder, Vector3(0, -0.28, 0))
		_capsule(shoulder, 0.052, 0.30, "tunic", Vector3(0, -0.14, 0))
		var wrist := _joint("wrist_" + s, elbow, Vector3(0, -0.26, 0))
		_capsule(elbow, 0.042, 0.28, "skin", Vector3(0, -0.13, 0))
		_sphere(wrist, 0.05, 0.10, "skin", Vector3(0, -0.04, 0))
		var hip := _joint("hip_" + s, hips, Vector3(0.1 * sign, -HIP_DROP, 0))
		_capsule(hip, 0.078, THIGH, "trousers", Vector3(0, -THIGH / 2.0, 0))
		var knee := _joint("knee_" + s, hip, Vector3(0, -THIGH, 0))
		_capsule(knee, 0.062, SHIN, "trousers", Vector3(0, -SHIN / 2.0, 0))
		var ankle := _joint("ankle_" + s, knee, Vector3(0, -SHIN, 0))
		_box(ankle, Vector3(0.11, 0.09, 0.27), "boots", Vector3(0, -0.025, 0.05))
		_attach("hand_" + s, wrist, Vector3(0, -0.09, 0))
		_attach("foot_" + s, ankle, Vector3(0, -ANKLE, 0))
		_attach("hip_" + s, hips, Vector3(0.2 * sign, 0.0, 0))
	_attach("back", chest, Vector3(0, 0.14, -0.14))
	_attach("chest_front", chest, Vector3(0, 0.14, 0.12))
	_attach("head_top", head, Vector3(0, 0.25, 0))
	_apply_pose(0.0)
	_refresh_colors()
	return root

func _joint(joint_name: String, parent: Node3D, at: Vector3) -> Node3D:
	var node := Node3D.new()
	node.name = joint_name
	node.position = at
	parent.add_child(node)
	joints[joint_name] = node
	return node

func _attach(point: String, parent: Node3D, at: Vector3) -> void:
	var node := Node3D.new()
	node.name = "Attach_" + point
	node.position = at
	parent.add_child(node)
	attachments[point] = node

func _mesh_of(key: String, make: Callable) -> Mesh:
	if not _mesh_cache.has(key):
		_mesh_cache[key] = make.call()
	return _mesh_cache[key]

func _put(parent: Node3D, mesh: Mesh, category: String, at: Vector3) -> void:
	var node := MeshInstance3D.new()
	node.mesh = mesh
	node.material_override = materials[category]
	node.position = at
	parent.add_child(node)

func _box(parent: Node3D, size: Vector3, category: String, at: Vector3) -> void:
	_put(parent, _mesh_of("box%s" % size, func() -> Mesh:
		var m := BoxMesh.new()
		m.size = size
		return m), category, at)

func _capsule(parent: Node3D, radius: float, height: float, category: String, at: Vector3) -> void:
	_put(parent, _mesh_of("cap%s%s" % [radius, height], func() -> Mesh:
		var m := CapsuleMesh.new()
		m.radius = radius
		m.height = maxf(height, radius * 2.0)
		m.radial_segments = 8
		m.rings = 2
		return m), category, at)

func _sphere(parent: Node3D, radius: float, height: float, category: String, at: Vector3) -> void:
	_put(parent, _mesh_of("sph%s%s" % [radius, height], func() -> Mesh:
		var m := SphereMesh.new()
		m.radius = radius
		m.height = height
		m.radial_segments = 10
		m.rings = 5
		return m), category, at)

func attachment(point: String) -> Node3D:
	return attachments.get(point)

# --- Equipamentos (LOTE-048-C) ---

# Um material de equipamento passa a seguir a transparência e o realce do corpo.
func adopt(key: String, color: Color) -> StandardMaterial3D:
	var material := StandardMaterial3D.new()
	material.roughness = 0.85
	materials[key] = material
	colors[key] = color
	_refresh_colors()
	return material

func release(prefix: String) -> void:
	for key in materials.keys():
		if String(key).begins_with(prefix):
			materials.erase(key)
			colors.erase(key)

func set_equipment(new_grip: String, tip: Node3D, pivot: Node3D = null) -> void:
	grip = new_grip
	weapon_tip = tip
	weapon_pivot = pivot
	_weapon_base = pivot.rotation if pivot != null else Vector3.ZERO

# De onde sai o feixe do tiro: a ponta do cajado empunhado ou a mão que aponta (nunca o peito).
func emitter_point() -> Vector3:
	if grip == "staff" and weapon_tip != null and weapon_tip.is_inside_tree():
		return weapon_tip.global_position
	return attachments["hand_l"].global_position

func state_name() -> String:
	if defeat > 0.5:
		return "defeat"
	var best := "idle"
	for key in STATES:
		if weights[key] > weights[best]:
			best = key
	return best

# --- Animação: pesos por estado, suavizados, sobre a pose das juntas ---

# Alvos de peso a partir do que o Core diz (chão, velocidade vertical) e da velocidade visual atual.
static func targets(grounded: bool, speed: float, vz: float) -> Dictionary:
	var g := 1.0 if grounded else 0.0
	var walking := smoothstep(WALK_FROM, WALK_FULL, speed)
	var running := smoothstep(RUN_FROM, RUN_FULL, speed)
	var rising := smoothstep(-1.5, 1.5, vz)
	return {"idle": g * (1.0 - walking), "walk": g * walking * (1.0 - running), "run": g * running,
		"jump": (1.0 - g) * rising, "fall": (1.0 - g) * (1.0 - rising), "defeat": 0.0}

func drive(input: Dictionary, delta: float) -> void:
	delta = clampf(delta, 0.0, 0.1)
	var grounded := bool(input.get("grounded", true))
	var speed := maxf(0.0, float(input.get("speed", 0.0)))
	var vz := float(input.get("vz", 0.0))
	var ease := 1.0 - exp(-BLEND_RATE * delta)
	var fallen := bool(input.get("defeated", false))
	var want := {"idle": 0.0, "walk": 0.0, "run": 0.0, "jump": 0.0, "fall": 0.0, "defeat": 1.0} if fallen else targets(grounded, speed, vz)
	var total := 0.0
	for key in STATES:
		weights[key] = lerpf(weights[key], want[key], ease)
		total += weights[key]
	for key in STATES:
		weights[key] /= maxf(total, 0.0001)
	defeat = move_toward(defeat, 1.0 if fallen else 0.0, delta / 0.55)
	root.rotation.x = -(PI / 2.0) * smoothstep(0.0, 1.0, defeat)
	grounded_weight = lerpf(grounded_weight, 1.0 if grounded else 0.0, 1.0 - exp(-GROUND_RATE * delta))
	if not grounded:
		air_time += delta
		in_air = true
	elif in_air:
		in_air = false
		land_strength = clampf(air_time / 0.5, 0.0, 1.0) if air_time > 0.18 else 0.0
		land_time = 0.0 if land_strength > 0.0 else -1.0
		air_time = 0.0
	landing = 0.0
	if land_time >= 0.0:
		land_time += delta
		if land_time >= LANDING_SECONDS:
			land_time = -1.0
		else:
			landing = land_strength * sin(PI * land_time / LANDING_SECONDS)
	attack_u = -1.0 if fallen else clampf(float(input.get("attack_u", -1.0)), -1.0, 1.0)
	attack_style = String(input.get("attack_style", attack_style))
	if hurt_time >= 0.0:
		hurt_time += delta
		if hurt_time >= HURT_SECONDS:
			hurt_time = -1.0
	clock += delta
	var moving: float = weights["walk"] + weights["run"]
	var stride := lerpf(STRIDE_WALK, STRIDE_RUN, weights["run"] / maxf(moving, 0.001))
	phase = fmod(phase + TAU * minf(speed, 9.0) / stride * delta, TAU * 8.0)
	_apply_pose(delta)

func _pose(state: String) -> Dictionary:
	var s := sin(phase)
	var c := cos(phase)
	var breath := sin(clock * 1.7)
	match state:
		"idle":
			return {"spine": Vector3(0.012 * breath, 0, 0), "chest": Vector3(0.02 * breath, 0, 0), "head": Vector3(-0.012 * breath, 0, 0),
				"shoulder_l": Vector3(0.01 * breath, 0, 0.07), "shoulder_r": Vector3(0.01 * breath, 0, -0.07),
				"elbow_l": Vector3(-0.12, 0, 0), "elbow_r": Vector3(-0.12, 0, 0),
				"knee_l": Vector3(0.03, 0, 0), "knee_r": Vector3(0.03, 0, 0)}
		"walk":
			return {"spine": Vector3(0.04, 0.08 * s, 0), "chest": Vector3(0.0, -0.1 * s, 0), "head": Vector3(-0.03, 0.02 * s, 0),
				"hips": Vector3(0, 0.07 * s, 0.03 * c),
				"hip_l": Vector3(-0.45 * s, 0, 0), "hip_r": Vector3(0.45 * s, 0, 0),
				"knee_l": Vector3(0.08 + 0.75 * maxf(0.0, c), 0, 0), "knee_r": Vector3(0.08 + 0.75 * maxf(0.0, -c), 0, 0),
				"shoulder_l": Vector3(0.5 * s, 0, 0.06), "shoulder_r": Vector3(-0.5 * s, 0, -0.06),
				"elbow_l": Vector3(-(0.35 - 0.2 * s), 0, 0), "elbow_r": Vector3(-(0.35 + 0.2 * s), 0, 0)}
		"run":
			return {"spine": Vector3(0.2, 0.2 * s, 0), "chest": Vector3(0.08, -0.22 * s, 0), "head": Vector3(-0.2, 0.05 * s, 0),
				"hips": Vector3(0, 0.14 * s, 0.05 * c),
				"hip_l": Vector3(-0.85 * s, 0, 0), "hip_r": Vector3(0.85 * s, 0, 0),
				"knee_l": Vector3(0.15 + 1.3 * maxf(0.0, c), 0, 0), "knee_r": Vector3(0.15 + 1.3 * maxf(0.0, -c), 0, 0),
				"shoulder_l": Vector3(0.95 * s, 0, 0.1), "shoulder_r": Vector3(-0.95 * s, 0, -0.1),
				"elbow_l": Vector3(-(1.25 - 0.35 * s), 0, 0), "elbow_r": Vector3(-(1.25 + 0.35 * s), 0, 0)}
		"jump":
			return {"spine": Vector3(0.06, 0, 0), "head": Vector3(-0.08, 0, 0),
				"hip_l": Vector3(-0.75, 0, 0.06), "knee_l": Vector3(1.05, 0, 0), "hip_r": Vector3(0.12, 0, -0.06), "knee_r": Vector3(0.5, 0, 0),
				"shoulder_l": Vector3(-1.1, 0, 0.3), "shoulder_r": Vector3(-1.1, 0, -0.3),
				"elbow_l": Vector3(-0.5, 0, 0), "elbow_r": Vector3(-0.5, 0, 0)}
		"fall":
			return {"spine": Vector3(-0.02, 0, 0), "head": Vector3(0.05, 0, 0),
				"hip_l": Vector3(-0.28, 0, 0.1), "knee_l": Vector3(0.38, 0, 0), "hip_r": Vector3(-0.12, 0, -0.1), "knee_r": Vector3(0.22, 0, 0),
				"shoulder_l": Vector3(-0.25, 0, 0.95), "shoulder_r": Vector3(-0.25, 0, -0.95),
				"elbow_l": Vector3(-0.3, 0, 0), "elbow_r": Vector3(-0.3, 0, 0)}
		"defeat":
			return {"spine": Vector3(0.3, 0, 0), "chest": Vector3(0.2, 0, 0), "head": Vector3(-0.1, 0, 0),
				"hip_l": Vector3(-0.45, 0, 0.15), "knee_l": Vector3(0.8, 0, 0), "hip_r": Vector3(0.1, 0, -0.15), "knee_r": Vector3(0.55, 0, 0),
				"shoulder_l": Vector3(-0.8, 0, 0.7), "shoulder_r": Vector3(-0.55, 0, -0.7),
				"elbow_l": Vector3(-0.45, 0, 0), "elbow_r": Vector3(-0.45, 0, 0)}
	return {}

func react() -> void:
	hurt_time = 0.0

# Interpolação suave entre pontos [u, valor].
static func curve(u: float, points: Array) -> float:
	for i in range(1, points.size()):
		if u <= points[i][0]:
			var a: Array = points[i - 1]
			var b: Array = points[i]
			return lerpf(a[1], b[1], smoothstep(0.0, 1.0, inverse_lerp(a[0], b[0], u)))
	return points[points.size() - 1][1]

# Ataque articulado do tronco para cima, sobre a pose das pernas (LOTE-047-A). Corpo a corpo: arma o braço direito atrás com o
# tronco torcido e corta na diagonal. À distância: o braço esquerdo aponta, o direito puxa e solta. Começa e termina na pose normal.
func _attack(blended: Dictionary) -> void:
	var hold := curve(attack_u, [[0.0, 0.0], [0.2, 1.0], [0.65, 1.0], [1.0, 0.0]])
	if attack_style in ["cast", "slam", "channel"]:
		_gesture(blended, hold)
		return
	if attack_style == "ranged" and grip == "staff":   # o cajado aponta com a mão direita, a esquerda o apoia
		blended["shoulder_r"] = blended["shoulder_r"].lerp(Vector3(-1.45, 0.0, -0.08), hold)
		blended["elbow_r"] = blended["elbow_r"].lerp(Vector3(-0.08, 0, 0), hold)
		blended["shoulder_l"] = blended["shoulder_l"].lerp(Vector3(-1.05, 0.0, -0.3), hold)
		blended["elbow_l"] = blended["elbow_l"].lerp(Vector3(-0.7, 0, 0), hold)
		blended["spine"] += Vector3(0.0, -0.15 * hold, 0.0)
		return
	if attack_style == "ranged":
		var pull := curve(attack_u, [[0.0, 0.0], [0.15, 0.0], [0.45, 1.0], [0.52, 0.0], [1.0, 0.0]])
		blended["shoulder_l"] = blended["shoulder_l"].lerp(Vector3(-1.5, 0.0, 0.05), hold)
		blended["elbow_l"] = blended["elbow_l"].lerp(Vector3(-0.05, 0, 0), hold)
		blended["shoulder_r"] = blended["shoulder_r"].lerp(Vector3(-1.35 + 0.5 * pull, 0.0, -0.25 - 0.5 * pull), hold)
		blended["elbow_r"] = blended["elbow_r"].lerp(Vector3(-0.9 - 1.1 * pull, 0, 0), hold)
		blended["spine"] += Vector3(0.0, -0.35 * hold, 0.0)
		blended["head"] += Vector3(0.0, 0.3 * hold, 0.0)
		return
	var lift := curve(attack_u, [[0.0, 0.0], [0.3, -2.5], [0.5, -0.9], [0.7, -0.2], [1.0, 0.0]])
	var across := curve(attack_u, [[0.0, 0.0], [0.3, -0.7], [0.5, 0.35], [0.7, 0.5], [1.0, 0.0]])
	blended["shoulder_r"] = blended["shoulder_r"].lerp(Vector3(lift, 0.0, across), hold)
	blended["elbow_r"] = blended["elbow_r"].lerp(Vector3(curve(attack_u, [[0.0, -0.1], [0.3, -1.2], [0.5, -0.15], [1.0, -0.1]]), 0, 0), hold)
	blended["shoulder_l"] += Vector3(0.35, 0.0, 0.25) * hold
	if grip == "staff":   # as duas mãos no cajado: a esquerda acompanha a direita
		blended["shoulder_l"] = blended["shoulder_r"] * Vector3(1.0, 1.0, -1.0) + Vector3(0.0, 0.0, 0.2) * hold
		blended["elbow_l"] = blended["elbow_r"]
	blended["spine"] += Vector3(curve(attack_u, [[0.0, 0.0], [0.3, -0.12], [0.5, 0.3], [1.0, 0.0]]),
		curve(attack_u, [[0.0, 0.0], [0.3, -0.5], [0.5, 0.45], [1.0, 0.0]]), 0.0)

# Gestos das habilidades (LOTE-047-B), provisórios. cast: junta as mãos e as estende no impacto. slam: ergue os braços e desce
# agachando. channel: braços abertos, erguidos até o impacto.
func _gesture(blended: Dictionary, hold: float) -> void:
	var strike := curve(attack_u, [[0.0, 0.0], [0.42, 0.0], [0.5, 1.0], [0.7, 1.0], [1.0, 0.0]])
	for side in ["l", "r"]:
		var out := 1.0 if side == "l" else -1.0
		var arm := Vector3(-0.9 - 0.65 * strike, 0.0, -0.25 * out)
		var bend := -1.5 * (1.0 - strike) - 0.1
		if attack_style == "slam":
			arm = Vector3(-2.7 + 1.9 * strike, 0.0, 0.2 * out)
			bend = -0.5 * (1.0 - strike) - 0.1
			blended["hip_" + side] += Vector3(-0.7 * strike, 0, 0)
			blended["knee_" + side] += Vector3(1.2 * strike, 0, 0)
		elif attack_style == "channel":
			arm = Vector3(-0.5 - 0.5 * strike, 0.0, (0.9 + 0.9 * strike) * out)
			bend = -0.7 * (1.0 - strike) - 0.15
		blended["shoulder_" + side] = blended["shoulder_" + side].lerp(arm, hold)
		blended["elbow_" + side] = blended["elbow_" + side].lerp(Vector3(bend, 0, 0), hold)
	var lean := 0.35 if attack_style == "slam" else 0.12 if attack_style == "cast" else -0.1
	blended["spine"] += Vector3(lean * strike, 0, 0)

# Mistura as poses pelos pesos e aplica nas juntas; o quadril desce para a perna mais estendida tocar o chão.
func _apply_pose(_delta: float) -> void:
	var blended := {}
	for joint in JOINTS:
		blended[joint] = Vector3.ZERO
	for key in STATES:
		var w: float = weights[key]
		if w < 0.0005:
			continue
		var pose := _pose(key)
		for joint in pose:
			blended[joint] += pose[joint] * w
	if landing > 0.0:   # agachamento do pouso, aditivo
		var l := landing
		for side in ["l", "r"]:
			blended["hip_" + side] += Vector3(-0.55 * l, 0, 0)
			blended["knee_" + side] += Vector3(1.05 * l, 0, 0)
		blended["spine"] += Vector3(0.22 * l, 0, 0)
		blended["shoulder_l"] += Vector3(-0.2 * l, 0, 0)
		blended["shoulder_r"] += Vector3(-0.2 * l, 0, 0)
	if attack_u >= 0.0:
		_attack(blended)
	if hurt_time >= 0.0:
		var hurt := sin(PI * hurt_time / HURT_SECONDS)
		blended["spine"] += Vector3(-0.35 * hurt, 0, 0)
		blended["head"] += Vector3(-0.25 * hurt, 0, 0)
	for side in ["l", "r"]:   # o pé acompanha o chão em vez de pender
		var leg: float = blended["hip_" + side].x + blended["knee_" + side].x
		blended["ankle_" + side] = Vector3(-0.9 * leg, 0, 0)
	for joint in JOINTS:
		joints[joint].rotation = blended[joint]
	if weapon_pivot != null and is_instance_valid(weapon_pivot):
		# Mirando com o cajado, ele gira meia volta na mão: a ponta passa a seguir o braço, para longe do corpo.
		var aim := curve(attack_u, [[0.0, 0.0], [0.2, 1.0], [0.65, 1.0], [1.0, 0.0]]) if attack_u >= 0.0 and attack_style == "ranged" and grip == "staff" else 0.0
		weapon_pivot.rotation = _weapon_base + Vector3(PI * aim, 0.0, 0.0)
	var drop := 0.0
	for side in ["l", "r"]:
		var h: float = blended["hip_" + side].x
		var k: float = blended["knee_" + side].x
		drop = maxf(drop, THIGH * cos(h) + SHIN * cos(h + k))
	var fit := drop + ANKLE + HIP_DROP
	joints["hips"].position.y = lerpf(HIPS_AIR, fit, grounded_weight)

# A altura do tornozelo mais baixo acima da sola (m); no chão fica em ANKLE ou mais.
func lowest_ankle() -> float:
	var low := 99.0
	for side in ["l", "r"]:
		low = minf(low, joints["ankle_" + side].global_position.y - root.global_position.y)
	return low

# A pose inteira em números (para medir o tamanho do salto entre quadros).
func pose_vector() -> PackedFloat32Array:
	var out := PackedFloat32Array()
	for joint in JOINTS:
		var r: Vector3 = joints[joint].rotation
		out.append_array([r.x, r.y, r.z])
	out.append(joints["hips"].position.y)
	return out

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
		var material: StandardMaterial3D = materials[key]
		var c: Color = colors[key].lerp(flash_color, flash_amount * 0.8)
		material.albedo_color = Color(c, alpha)
		material.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA if alpha < 0.999 else BaseMaterial3D.TRANSPARENCY_DISABLED

# Triângulos do modelo (contagem do motor), para o orçamento.
func triangles() -> int:
	var total := 0
	var stack: Array[Node] = [root]
	while not stack.is_empty():
		var node: Node = stack.pop_back()
		if node is MeshInstance3D and node.mesh != null:
			total += int(node.mesh.get_faces().size() / 3)
		stack.append_array(node.get_children())
	return total
