extends RefCounted
# LOTE061 (EXPERIMENTAL): quem está sob o cursor, entre personagens e criaturas. Só apresentação: a mesma conta serve o destaque e
# o clique, para o que está marcado ser o que o clique pede. Alcance, conversa e combate continuam sendo do Core.
#
# Usa a projeção na tela que o cliente já usava para itens do chão e criaturas. Os colisores com raio do Godot (Area3D e
# intersect_ray) foram avaliados (GOV-005) e não usados: pediriam um corpo por alvo, mais uma camada de física e uma segunda regra
# de disputa ao lado da que já existe, presa ao quadro de física.

const NPC_PIXELS := 34.0                     # px de folga em volta de cada ponto de um personagem
const CREATURE_PIXELS := 70.0                # px: a folga de terrain.gd
const NPC_HEIGHTS := [0.3, 0.9, 1.5, 2.05]   # m acima do chão: pés, corpo, cabeça e nome
const CREATURE_HEIGHTS := [0.9]

# Os itens do chão não passam por aqui: continuam com a prioridade que tinham (region.gd os olha antes).
static func npc(id: String, at: Vector3) -> Dictionary:
	return {"kind": "npc", "id": id, "at": at, "heights": NPC_HEIGHTS, "reach": NPC_PIXELS}

static func creature(id: String, at: Vector3) -> Dictionary:
	return {"kind": "creature", "id": id, "at": at, "heights": CREATURE_HEIGHTS, "reach": CREATURE_PIXELS}

# {"kind", "id"} do alvo, ou {}. Disputa: vale o ponto mais próximo do cursor, em pixels inteiros; no empate, o que está mais perto
# da câmera (o que aparece na frente); ainda empatado, o identificador. A ordem da lista não muda o resultado.
static func pick(camera: Camera3D, screen: Vector2, candidates: Array) -> Dictionary:
	var best := {}
	var best_gap := 0
	var best_depth := 0.0
	var best_name := ""
	for entry: Dictionary in candidates:
		var gap := INF
		for height: float in entry["heights"]:
			var point: Vector3 = entry["at"] + Vector3(0, height, 0)
			if not camera.is_position_behind(point):
				gap = minf(gap, screen.distance_to(camera.unproject_position(point)))
		if gap >= float(entry["reach"]):
			continue
		var pixels := roundi(gap)
		var depth := camera.global_position.distance_squared_to(entry["at"])
		var name := "%s:%s" % [entry["kind"], entry["id"]]
		if best.is_empty() or pixels < best_gap or (pixels == best_gap and (depth < best_depth or (depth == best_depth and name < best_name))):
			best = {"kind": entry["kind"], "id": entry["id"]}
			best_gap = pixels
			best_depth = depth
			best_name = name
	return best
