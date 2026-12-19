extends "res://creature_base.gd"
# Categoria humanoide (LOTE-046-B): reaproveita a arquitetura do personagem do LOTE-046-A (`humanoid.gd`: a mesma hierarquia de
# juntas, os mesmos pontos de associação e a mesma locomoção) e acrescenta, por cima, as reações de criatura: ataque (golpe de
# cima para baixo), dano (recuo) e derrota (tomba de costas). Variações: `look.scale`, `look.palette` e
# `look.params` = {"head": proporção da cabeça (1), "arms": proporção dos braços (1)}.

const Humanoid := preload("res://humanoid.gd")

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
	if d > 0.0:   # tomba de costas: o corpo deita e o quadril chega perto do chão
		j["hips"].rotation.x = lerpf(j["hips"].rotation.x, -1.5, d)
		j["hips"].position.y = lerpf(j["hips"].position.y, 0.2, d)
		for side in ["l", "r"]:
			j["knee_" + side].rotation.x = lerpf(j["knee_" + side].rotation.x, 0.3, d)

func lowest() -> float:
	var low := 99.0
	for side in ["l", "r"]:
		low = minf(low, root.to_local(inner.joints["ankle_" + side].global_position).y - Humanoid.ANKLE)
	return low

func pose_vector() -> PackedFloat32Array:
	return inner.pose_vector()
