extends RefCounted
# LOTE061, D61-02 revisado (EXPERIMENTAL): o clique num personagem distante leva o herói até o alcance dele e abre a conversa.
# Aqui só fica a intenção, no cliente e fora do save: quem traça a rota, anda, confere o alcance e abre a conversa é o Core.
#
# A intenção vale enquanto a viagem for exatamente a que ela pediu: outro destino, cancelamento, ataque, movimento, carga ou
# derrota a descartam. Pausa e perda de foco preservam a de uma viagem já confirmada pelo Core; o pedido de conversa espera o jogo
# voltar e é conferido de novo. O que ainda não foi confirmado segue a regra de sempre e é descartado; nada é reenviado.

const UNIT := 1_000_000
const STAND := 1.8                 # m do personagem onde parar; o alcance da conversa é do Core (3 m no Vale)
const TURNS := [0.0, PI / 2.0, -PI / 2.0]   # o lado de quem chega e, se recusado, os dois vizinhos: três pontos ao todo
const RETRY := ["DESTINATION_BLOCKED", "NO_ROUTE"]   # só recusas confirmadas sobre o ponto
const ENDS := ["arrived", "unreachable", "exhausted"]   # fins em que ainda se confere o alcance; "cancelled" é outra ordem

var scene: Node3D                  # region.gd
var intent := {}                   # {"npc", "points": [Vector2i], "at", "confirmed", "ended"} ou {}
var stats := {"started": 0, "retried": 0, "asked": 0, "dropped": 0}

# Os três pontos de parada em volta do personagem, a começar pelo lado de onde o herói vem.
func points(id: String) -> Array:
	var spec: Dictionary = scene.quest_layer.npcs[id]["spec"]
	var npc := Vector2(float(spec["x"]), float(spec["y"]))
	var hero: Dictionary = scene.entity(scene.hero_id)
	var side := Vector2(float(hero["x"]), float(hero["y"])) - npc
	side = Vector2(0, 1) if side.is_zero_approx() else side.normalized()
	var world: Dictionary = scene.state["world"]
	return TURNS.map(func(turn: float) -> Vector2i:
		var at := npc + side.rotated(turn) * STAND * UNIT
		return Vector2i(clampi(roundi(at.x), 0, int(world["width"]) * UNIT), clampi(roundi(at.y), 0, int(world["height"]) * UNIT)))

func start(id: String) -> void:
	if intent.get("npc") == id:
		return   # já indo até lá
	drop()
	intent = {"npc": id, "points": points(id), "at": 0, "confirmed": false, "ended": false}
	stats["started"] += 1
	_go()

func drop() -> void:
	if not intent.is_empty():
		intent = {}
		stats["dropped"] += 1

func _go() -> void:
	var point: Vector2i = intent["points"][intent["at"]]
	scene.travel.go_units(point.x, point.y)

func _mine(data: Dictionary) -> bool:
	return data.has("x") and data.has("y") and Vector2i(int(data["x"]), int(data["y"])) == intent["points"][intent["at"]]

# Todo pedido de viagem passa por aqui antes de sair: um que não seja o desta intenção a encerra.
func ordered(order: Dictionary) -> void:
	if not intent.is_empty() and (order["type"] != "move-to" or not _mine(order)):
		drop()

# Recusa do pedido de viagem. Verdadeiro: outro ponto foi pedido e a recusa não precisa ser mostrada.
func refused(command: Dictionary, code: String) -> bool:
	if intent.is_empty() or intent["confirmed"] or command.get("type") != "move-to" or not _mine(command):
		return false
	if code in RETRY and intent["at"] + 1 < intent["points"].size():
		intent["at"] += 1
		stats["retried"] += 1
		_go()
		return true
	drop()
	return false

func event(incoming: Dictionary) -> void:
	if intent.is_empty() or incoming["entity"] != scene.hero_id:
		return
	match incoming["type"]:
		"talked":
			drop()   # uma conversa aberta ou continuada no caminho (T, escolha) vence
		"travelstarted":
			if _mine(incoming):
				intent["confirmed"] = true
			elif intent["confirmed"]:
				drop()
		"travelended":
			if _mine(incoming) and intent["confirmed"]:
				if incoming["reason"] in ENDS:
					intent["ended"] = true
				else:
					drop()
		"travelheld":
			drop()

# Pausa, perda de foco ou host incerto: a viagem ainda não confirmada não vale mais.
func interrupted() -> void:
	if not intent.is_empty() and not intent["confirmed"]:
		drop()

# A cada tick. Só pede a conversa com o jogo em primeiro plano, e uma vez.
func step() -> void:
	if intent.is_empty():
		return
	if not scene.entity(scene.hero_id).get("alive", false):
		drop()
		return
	if not intent["confirmed"]:
		if scene.travel.pending():
			return
		var current: Variant = scene.travel._road()
		if current != null and not bool(current["held"]) and _mine(current):
			intent["confirmed"] = true   # pedir o destino para onde já se vai não gera evento: vale o estado
		else:
			drop()   # o pedido se perdeu ou foi substituído: não se reenvia
		return
	if not intent["ended"]:
		var road: Variant = scene.travel._road()
		if road == null or bool(road["held"]) or not _mine(road):
			drop()
		return
	if scene.broken or scene.paused or scene.background or scene.restart_pending or not scene.active or not scene.bridge.ready():
		return   # espera o jogo voltar
	var id: String = intent["npc"]
	intent = {}
	if not scene.quest_layer.npcs.has(id):
		return
	var talk: Variant = scene.quest_layer.lore.get("talk")
	if talk is Dictionary and talk["npc"] == id:
		return
	if scene.quest_layer.is_near(id):
		stats["asked"] += 1
		scene.quest_layer.talk_to(id)
	else:
		scene.travel.near_hint(scene.quest_layer.npcs[id]["spec"]["name"])
