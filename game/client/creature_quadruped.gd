extends "res://creature_base.gd"
# Categoria quadrúpede (LOTE-046-B): corpo articulado, pescoço, cabeça, cauda e quatro patas de duas juntas.
# Repouso respira e abana a cauda; locomoção é um trote (pares diagonais); ataque ergue a cabeça e dá o bote; dano recua;
# derrota dobra as patas e tomba de lado. O corpo desce para a pata mais estendida tocar o chão.
# Parâmetros (`look.params`): "leg" (comprimento das patas, 1), "body" (comprimento do corpo, 1), "head" (1), "tail" (1).

const UPPER := 0.24
const LOWER := 0.24
const PAW := 0.04                          # altura da junta da pata acima da sola
const HIP_DROP := 0.1                      # junta da pata abaixo do centro do corpo
const LEG_NAMES := ["fl", "fr", "bl", "br"]

var body: Node3D
var neck: Node3D
var head: Node3D
var tail: Node3D
var hips := {}                             # nome -> junta do quadril
var knees := {}
var paws := {}
var upper := UPPER
var lower := LOWER

func _palette() -> Dictionary:
	return {"fur": [0.62, 0.45, 0.30], "belly": [0.82, 0.70, 0.52], "dark": [0.25, 0.18, 0.12], "eye": [0.05, 0.05, 0.05]}

func _build() -> void:
	var leg_k := float(params.get("leg", 1.0))
	var len_k := float(params.get("body", 1.0))
	upper = UPPER * leg_k
	lower = LOWER * leg_k
	tag_height = upper + lower + PAW + HIP_DROP + 0.45
	body = _joint("body", root, Vector3(0, upper + lower + PAW + HIP_DROP, 0))
	_box(body, Vector3(0.30, 0.26, 0.62 * len_k), "fur", Vector3.ZERO)
	_box(body, Vector3(0.24, 0.08, 0.5 * len_k), "belly", Vector3(0, -0.12, 0))
	neck = _joint("neck", body, Vector3(0, 0.08, 0.28 * len_k))
	_box(neck, Vector3(0.14, 0.14, 0.22), "fur", Vector3(0, 0.03, 0.1))
	head = _joint("head", neck, Vector3(0, 0.06, 0.2))
	head.scale = Vector3.ONE * float(params.get("head", 1.0))
	_box(head, Vector3(0.2, 0.18, 0.22), "fur", Vector3(0, 0.02, 0.08))
	_box(head, Vector3(0.12, 0.09, 0.14), "belly", Vector3(0, -0.03, 0.22))
	_box(head, Vector3(0.05, 0.04, 0.04), "dark", Vector3(0, 0.0, 0.3))
	for side in [-1.0, 1.0]:
		_box(head, Vector3(0.05, 0.1, 0.04), "dark", Vector3(0.07 * side, 0.13, 0.02))
		_box(head, Vector3(0.035, 0.035, 0.03), "eye", Vector3(0.08 * side, 0.05, 0.19))
	tail = _joint("tail", body, Vector3(0, 0.08, -0.3 * len_k))
	tail.scale = Vector3.ONE * float(params.get("tail", 1.0))
	var tail_mesh := _capsule(tail, 0.04, 0.3, "fur", Vector3(0, 0.1, -0.06))
	tail_mesh.rotation.x = -0.5
	for spec in [["fl", 0.13, 0.22], ["fr", -0.13, 0.22], ["bl", 0.13, -0.22], ["br", -0.13, -0.22]]:
		var n: String = spec[0]
		var hip := _joint("hip_" + n, body, Vector3(spec[1], -HIP_DROP, spec[2] * len_k))
		_capsule(hip, 0.055, upper, "fur", Vector3(0, -upper / 2.0, 0))
		var knee := _joint("knee_" + n, hip, Vector3(0, -upper, 0))
		_capsule(knee, 0.045, lower, "dark", Vector3(0, -lower / 2.0, 0))
		var paw := _joint("paw_" + n, knee, Vector3(0, -lower, 0))
		_box(paw, Vector3(0.09, 0.06, 0.13), "dark", Vector3(0, -0.01, 0.025))
		hips[n] = hip
		knees[n] = knee
		paws[n] = paw
	_attach("back", body, Vector3(0, 0.14, 0))
	_attach("head_top", head, Vector3(0, 0.12, 0.05))
	_attach("mouth", head, Vector3(0, -0.03, 0.3))
	_attach("tail_tip", tail, Vector3(0, 0.2, -0.16))

func _stride() -> float:
	return 0.9 * (upper + lower) / (UPPER + LOWER)

func _step(_delta: float) -> void:
	var mv: float = weights["move"]
	var idle: float = weights["idle"]
	var d := smoothstep(0.0, 1.0, defeat)
	var sp := sin(phase)
	var cp := cos(phase)
	var drop := 0.0
	for n in LEG_NAMES:
		var diagonal := 1.0 if n == "fl" or n == "br" else -1.0
		var front: bool = n == "fl" or n == "fr"
		var hip: float = -0.5 * mv * sp * diagonal
		var knee: float = 0.06 + 0.75 * mv * maxf(0.0, cp * diagonal)
		if front:
			hip += -0.7 * maxf(attack, 0.0) - 0.4 * minf(attack, 0.0)
		else:
			hip += 0.15 * hurt
		knee += 0.35 * hurt
		hip = lerpf(hip, -0.9, d)
		knee = lerpf(knee, 1.2, d)
		hips[n].rotation = Vector3(hip, 0, 0)
		knees[n].rotation = Vector3(knee, 0, 0)
		drop = maxf(drop, upper * cos(hip) + lower * cos(hip + knee))
	var fit := drop + PAW + HIP_DROP
	body.position.y = lerpf(fit + 0.012 * sin(phase * 2.0) * mv, 0.15, d)
	var pitch := 0.3 * absf(attack) - 0.3 * hurt + 0.03 * sin(clock * 1.8) * idle
	body.rotation = Vector3(pitch * (1.0 - d), 0, 1.5 * d)
	neck.rotation = Vector3(0.8 * attack - 0.5 * hurt + 0.1 * sin(clock * 1.3) * idle + 0.4 * d, 0, 0)
	head.rotation = Vector3(-0.15 * d + 0.06 * sin(clock * 1.7 + 1.0) * idle, 0.1 * sin(clock * 0.9) * idle, 0)
	tail.rotation = Vector3(-0.6 * hurt + 0.6 * d, 0.35 * sin(clock * 6.0) * idle * (1.0 - d) + 0.2 * sin(phase * 2.0) * mv, 0)

func lowest() -> float:
	var low := 99.0
	for n in LEG_NAMES:
		low = minf(low, root.to_local(paws[n].global_position).y - PAW)
	return low

func pose_vector() -> PackedFloat32Array:
	var out := PackedFloat32Array()
	for n in LEG_NAMES:
		out.append_array([hips[n].rotation.x, knees[n].rotation.x])
	out.append_array([body.position.y, body.rotation.x, body.rotation.z, neck.rotation.x, head.rotation.x, head.rotation.y, tail.rotation.x, tail.rotation.y])
	return out
