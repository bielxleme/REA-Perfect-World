extends "res://creature_base.gd"
# Categoria humanoide (LOTE-046-B): reaproveita a arquitetura do personagem do LOTE-046-A (`humanoid.gd`: a mesma hierarquia de
# juntas, os mesmos pontos de associação e a mesma locomoção) e acrescenta, por cima, as reações de criatura: ataque (golpe de
# cima para baixo), dano (recuo) e derrota (tomba para trás, girando
# sobre os calcanhares, até apoiar as costas no terreno). Variações: `look.scale`, `look.palette` e
# `look.params` = {"head": proporção da cabeça (1), "arms": proporção dos braços (1)}.

const Humanoid := preload("res://humanoid.gd")
const HEEL := Vector3(0.0, 0.0, -0.085)   # borda de trás da sola: o eixo da queda
const HEAD_BACK := 0.135                  # m, com `head` 1: quanto a nuca vai para trás do centro da cabeça
const HEAD_REACH := 1.72                  # m: distância dos calcanhares até a nuca, deitado

var inner: RefCounted                      # o Humanoid; o que ele sabe do Core continua sendo nada

func _build() -> void:
	tag_height = Humanoid.HEIGHT + 0.3
	inner = Humanoid.new()
	inner.build(root, {"palette": look.get("palette", {})})
	inner.joints["head"].scale = Vector3.ONE * float(params.get("head", 1.0))
	for side in ["l", "r"]:
		inner.joints["shoulder_" + side].scale = Vector3.ONE * float(params.get("arms", 1.0))
	for point in Humanoid.ATTACHMENT_POINTS:
		attachments[point] = inner.attachment(point)

func _refresh_extra() -> void:
	if inner != null:
		inner.flash_color = flash_color
		inner.flash_amount = flash_amount
		inner.set_alpha(alpha)

func _step(delta: float) -> void:
	inner.drive({"grounded": true, "speed": speed_now, "vz": 0.0}, delta)
	var j: Dictionary = inner.joints
	var d := smoothstep(0.0, 1.0, defeat)
	if attack_u >= 0.0:   # levanta o braço, golpeia, volta
		var arm := curve(attack_u, [[0.0, 0.0], [0.3, -2.7], [0.5, -0.6], [0.75, -0.3], [1.0, 0.0]])
		var k := clampf(absf(arm) / 0.5, 0.0, 1.0)
		j["shoulder_r"].rotation.x = lerpf(j["shoulder_r"].rotation.x, arm, k)
		j["elbow_r"].rotation.x = lerpf(j["elbow_r"].rotation.x, -0.5, k)
		j["spine"].rotation.x += curve(attack_u, [[0.0, 0.0], [0.3, -0.2], [0.5, 0.45], [1.0, 0.0]])
	j["spine"].rotation.x -= 0.5 * hurt
	j["head"].rotation.x -= 0.4 * hurt
	for side in ["l", "r"]:
		j["shoulder_" + side].rotation.x += 0.4 * hurt
	if d > 0.0:   # o corpo desarma a pose e fica quase reto; os braços abrem no meio da queda e assentam
		for joint in ["hips", "spine", "chest", "neck", "head", "hip_l", "hip_r", "knee_l", "knee_r", "ankle_l", "ankle_r", "elbow_l", "elbow_r"]:
			j[joint].rotation = j[joint].rotation.lerp(Vector3.ZERO, d)
		for side in [["l", 1.0], ["r", -1.0]]:
			var rest := Vector3(-0.6 * sin(PI * defeat), 0.0, 0.25 * side[1])
			j["shoulder_" + side[0]].rotation = j["shoulder_" + side[0]].rotation.lerp(rest, d)
	_fall()

# A queda gira o modelo inteiro sobre os calcanhares, acelerando como um corpo que tomba. O ângulo final acompanha a
# inclinação do terreno atrás e para onde a nuca encosta (cabeça grande sobressai mais que os calcanhares), para os dois
# apoiarem juntos; o que ainda entraria no chão levanta o modelo só o necessário.
func _fall() -> void:
	var t := defeat * defeat
	if t <= 0.0:
		inner.root.transform = Transform3D.IDENTITY
		return
	var slope := ground_slope * root.scale.z / root.scale.y   # a inclinação vista de dentro da escala da criatura
	var overhang := maxf(0.0, HEAD_BACK * float(params.get("head", 1.0)) + HEEL.z)
	var basis := Basis(Vector3.RIGHT, -(PI / 2.0 - atan(slope) - atan(overhang / HEAD_REACH)) * t)
	inner.root.transform = Transform3D(basis, HEEL - basis * HEEL)
	inner.root.position.y += sink(slope) * t

# Quanto a parte mais enterrada do corpo está abaixo do terreno (m, sem a escala; 0 se nada está).
func sink(slope: float) -> float:
	var to_root := root.global_transform.affine_inverse()
	var worst := 0.0
	for mesh in inner.root.find_children("*", "MeshInstance3D", true, false):
		var xf: Transform3D = to_root * mesh.global_transform
		var box: AABB = mesh.mesh.get_aabb()
		for i in 8:
			var p := xf * box.get_endpoint(i)
			worst = maxf(worst, -slope * p.z - p.y)
	return worst

func lowest() -> float:
	var low := 99.0
	for side in ["l", "r"]:
		low = minf(low, root.to_local(inner.joints["ankle_" + side].global_position).y - Humanoid.ANKLE)
	return low

func pose_vector() -> PackedFloat32Array:
	var out: PackedFloat32Array = inner.pose_vector()
	out.append_array([inner.root.rotation.x, inner.root.position.y, inner.root.position.z])
	return out
