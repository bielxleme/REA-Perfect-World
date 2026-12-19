extends "res://creature_base.gd"
# Categoria amorfa (LOTE-046-B): um corpo deformável de volume constante, movido por molas (movimento elástico).
# Repouso respira; locomoção salta e achata ao cair; ataque se encolhe e então avança esticando, num só movimento, e volta
# suavemente; dano achata de golpe, recua e balança; derrota derrete numa poça. Parâmetros (`look.params`): "hop" (altura do salto, 1), "stiffness" (rigidez da mola, 140).

const RADIUS := 0.4
const SPRING_K := 140.0
const SPRING_C := 10.0
const MAX_SPREAD := 1.6                   # a poça nunca passa de 1,6 vezes a largura do corpo
const LUNGE := 0.3                        # m, sem a escala: avanço do corpo no auge do ataque
const LUNGE_STRETCH := 0.35               # alongamento para a frente no mesmo auge
const HURT_SQUASH := 0.3
const HURT_RECOIL := 0.18

var blob: Node3D
var s := 0.0                              # achatamento (negativo) ou esticamento (positivo), com sua velocidade
var sv := 0.0
var w := 0.0                              # balanço lateral
var wv := 0.0
var reach := 0.0                          # avanço do ataque (0..1): o mesmo número move e estica o corpo

func _palette() -> Dictionary:
	return {"body": [0.45, 0.85, 0.35], "spot": [0.28, 0.62, 0.24], "eye": [0.05, 0.08, 0.05], "shine": [0.85, 1.0, 0.8]}

func _build() -> void:
	tag_height = 1.0
	blob = _joint("blob", root, Vector3(0, RADIUS, 0))
	_sphere(blob, RADIUS, RADIUS * 2.0, "body", Vector3.ZERO)
	_sphere(blob, 0.08, 0.16, "spot", Vector3(-0.2, 0.16, 0.3))
	_sphere(blob, 0.065, 0.13, "spot", Vector3(0.24, -0.06, 0.29))
	for side in [-1.0, 1.0]:
		_sphere(blob, 0.06, 0.12, "eye", Vector3(0.14 * side, 0.1, 0.34))
	_sphere(blob, 0.06, 0.12, "shine", Vector3(-0.2, 0.28, 0.2))
	_attach("top", blob, Vector3(0, RADIUS, 0))
	_attach("front", blob, Vector3(0, 0, RADIUS))
	_attach("center", blob, Vector3.ZERO)

func _stride() -> float:
	return 0.9

func _on_hurt() -> void:
	sv -= 6.5
	wv += 9.0

func own_lunge() -> bool:
	return true

func _step(delta: float) -> void:
	var mv: float = weights["move"]
	var d := smoothstep(0.0, 1.0, defeat)
	var hop := float(params.get("hop", 1.0))
	var sp := sin(phase)
	var target_s: float = 0.035 * sin(clock * 2.0) * weights["idle"]
	target_s += mv * (0.16 * maxf(0.0, sp) * hop - 0.2 * maxf(0.0, -sp))   # estica no ar, achata ao cair
	target_s += 0.6 * minf(attack, 0.0) - HURT_SQUASH * hurt
	target_s = lerpf(target_s, -0.78, d)
	var target_w: float = (0.04 * sin(clock * 2.3) * weights["idle"] + 0.08 * mv * sp) * (1.0 - d)
	var k := float(params.get("stiffness", SPRING_K))
	var steps := maxi(1, ceili(delta * 120.0))
	var h := delta / float(steps)
	for i in steps:
		sv += (k * (target_s - s) - SPRING_C * sv) * h
		s += sv * h
		wv += (k * (target_w - w) - SPRING_C * wv) * h
		w += wv * h
	s = clampf(s, -0.85, 0.6)
	# Direto da curva do ataque (sem mola): avanço e alongamento começam, chegam ao auge e voltam juntos.
	reach = curve(attack_u, [[0.0, 0.0], [0.2, 0.0], [0.5, 1.0], [1.0, 0.0]]) * (1.0 - d) if attack_u >= 0.0 else 0.0
	var sy := 1.0 + s
	var sxz := minf(1.0 / sqrt(sy), MAX_SPREAD)
	var lift := mv * 0.14 * maxf(0.0, sp) * hop * (1.0 - d)
	sy *= 1.0 - 0.18 * reach
	blob.scale = Vector3(sxz * (1.0 - 0.06 * reach), sy, sxz * (1.0 + LUNGE_STRETCH * reach))
	blob.position = Vector3(0, RADIUS * sy + lift, LUNGE * reach - HURT_RECOIL * hurt)
	blob.rotation = Vector3(0, 0, w)

func lowest() -> float:
	return blob.position.y - RADIUS * blob.scale.y

func pose_vector() -> PackedFloat32Array:
	return PackedFloat32Array([s, w, reach, blob.position.y, blob.position.z, blob.scale.x, blob.scale.y, blob.scale.z])
