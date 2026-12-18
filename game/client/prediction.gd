extends RefCounted
# LOTE-045-A: previsão só da posição do próprio personagem. Repete, com os mesmos inteiros, o integrador do Core
# (Rea.Core/Spatial/Field.cs, Motion); qualquer diferença é contada e corrigida pelo estado confirmado.
# Lógica pura: sem nós, sem relógio. O chamador decide quando um tick acontece.
#
# Linha do tempo:  confirmed_tick <= sent_tick <= tick
#   confirmado pelo Core | pedido em trânsito (no máximo um) | previsto e ainda não enviado
# tick - confirmed_tick nunca passa de MAX_LEAD: com o host lento a previsão para e o tempo é descartado.

const UNIT := 1_000_000
const RATE := 30
const DIVISOR := RATE * UNIT
const HEADINGS := 256
const EDGE := 500_000
const MAX_BATCH := 8     # ticks por pedido (limite do contrato)
const MAX_LEAD := 8      # 267 ms
const MAX_COMMANDS := 32
const STOPPED := -1
# ROUND(sen(k*PI/128) * 10^6), k = 0..64: a mesma tabela do Core.
const QUARTER: Array[int] = [
	0, 24541, 49068, 73565, 98017, 122411, 146730, 170962, 195090, 219101, 242980, 266713, 290285,
	313682, 336890, 359895, 382683, 405241, 427555, 449611, 471397, 492898, 514103, 534998, 555570, 575808,
	595699, 615232, 634393, 653173, 671559, 689541, 707107, 724247, 740951, 757209, 773010, 788346, 803208,
	817585, 831470, 844854, 857729, 870087, 881921, 893224, 903989, 914210, 923880, 932993, 941544, 949528,
	956940, 963776, 970031, 975702, 980785, 985278, 989177, 992480, 995185, 997290, 998795, 999699, 1000000]

var width := 1
var height := 1
var body := {}            # posição prevista em `tick`
var confirmed := {}       # última posição confirmada pelo Core
var confirmed_tick := 0
var sent_tick := 0
var tick := 0
var intent := STOPPED     # direção em vigor depois do último tick previsto
var sent_intent := STOPPED
var unsent: Array[Dictionary] = []
var history := {}         # tick -> posição prevista, para conferir com o Core
var compared := 0
var divergences := 0
var defeats := 0           # o Core parou o personagem porque ele caiu: imprevisível aqui, contado à parte

static func sine(angle: int) -> int:
	angle = posmod(angle, HEADINGS)
	if angle <= 64:
		return QUARTER[angle]
	if angle <= 128:
		return QUARTER[128 - angle]
	if angle <= 192:
		return -QUARTER[angle - 128]
	return -QUARTER[256 - angle]

# Direção em 1/256 de volta (0 = +x, 64 = +y do Core = +z do Godot) da entrada relativa à câmera.
static func heading(input: Vector2i, yaw: float) -> int:
	if input == Vector2i.ZERO:
		return STOPPED
	var world := Vector3(input.x, 0.0, input.y).rotated(Vector3.UP, yaw)
	return posmod(roundi(atan2(world.z, world.x) / TAU * HEADINGS), HEADINGS)

static func angle_of(value: int) -> float:
	return value * TAU / HEADINGS

func reset(hero: Dictionary, at: int, world: Dictionary) -> void:
	width = int(world["width"])
	height = int(world["height"])
	confirmed = _body(hero)
	body = confirmed
	confirmed_tick = at
	sent_tick = at
	tick = at
	intent = body["heading"] if body["moving"] else STOPPED
	sent_intent = intent
	unsent.clear()
	history.clear()

func lead() -> int:
	return tick - confirmed_tick

func in_flight() -> int:
	return sent_tick - confirmed_tick

func frozen() -> bool:
	return lead() >= MAX_LEAD

# Um tick com a intenção mais recente. Só uma mudança de direção gera comando. Devolve false se parado no limite.
func step(wanted: int, actions: Array[Dictionary], id: String) -> bool:
	if frozen():
		return false
	var commands: Array[Dictionary] = []
	if wanted != intent:
		intent = wanted
		commands.append({"type": "stop", "entity": id} if wanted == STOPPED else {"type": "steer", "entity": id, "heading": wanted})
	commands.append_array(actions)
	unsent.append({"intent": intent, "steered": not commands.is_empty() and commands[0]["type"] in ["stop", "steer"], "commands": commands})
	_play(unsent[-1])
	return true

func _play(entry: Dictionary) -> void:
	var next := body.duplicate()
	if entry["steered"]:
		next["moving"] = entry["intent"] != STOPPED
		if next["moving"]:
			next["heading"] = entry["intent"]
	body = advance(next, width, height)
	tick += 1
	history[tick] = body

# O próximo pedido: todos os ticks ainda não enviados, até os limites. Cada tick sai daqui uma única vez.
func take() -> Dictionary:
	var commands: Array[Dictionary] = []
	var count := 0
	for entry in unsent:
		if count == MAX_BATCH or commands.size() + entry["commands"].size() > MAX_COMMANDS:
			break
		for command in entry["commands"]:
			var timed: Dictionary = command.duplicate()
			timed["at"] = count
			commands.append(timed)
		sent_intent = entry["intent"]
		count += 1
	var request := {"op": "advance", "from": sent_tick, "ticks": count, "commands": commands}
	unsent = unsent.slice(count)
	sent_tick += count
	return request

func urgent() -> bool:
	return unsent.any(func(entry): return not entry["commands"].is_empty())

# Esquece o que foi previsto e não enviado. O pedido em trânsito continua valendo: é o único avanço residual.
func discard() -> void:
	unsent.clear()
	for at in history.keys():
		if at > sent_tick:
			history.erase(at)
	body = history.get(sent_tick, confirmed)
	tick = sent_tick
	intent = sent_intent

# Host incerto ou indisponível: além de descartar, mostra só o que o Core confirmou.
func hold_confirmed() -> void:
	discard()
	body = confirmed

# Estado confirmado depois de um pedido. Devolve false se ele diferia do previsto.
func confirm(hero: Dictionary, at: int) -> bool:
	var expected: Variant = history.get(at)
	confirmed = _body(hero)
	confirmed_tick = at
	compared += 1
	for old in history.keys():
		if old <= at:
			history.erase(old)
	var matches: bool = expected != null and expected == confirmed
	if not hero.get("alive", true):
		# Caído, não há o que prever: os ticks seguem sem comandos e a posição é a do Core.
		if not matches:
			defeats += 1
		intent = STOPPED
		sent_intent = STOPPED
		for entry in unsent:
			entry["intent"] = STOPPED
			entry["steered"] = false
			entry["commands"] = [] as Array[Dictionary]
		matches = true
		body = confirmed
	elif not matches:
		divergences += 1
	if not matches or unsent.is_empty() or not hero.get("alive", true):
		body = confirmed
		tick = at
		for entry in unsent:
			_play(entry)
	return matches

func position() -> Vector3:
	return to_world(body)

static func to_world(b: Dictionary) -> Vector3:
	return Vector3(float(b["x"]) / UNIT, float(b["z"]) / UNIT, float(b["y"]) / UNIT)

static func advance(b: Dictionary, world_width: int, world_height: int) -> Dictionary:
	if b["moving"] and b["speed"] != 0:
		_axis(b, "x", "restX", b["speed"] * sine(b["heading"] + 64), world_width)
		_axis(b, "y", "restY", b["speed"] * sine(b["heading"]), world_height)
	return b

static func _axis(b: Dictionary, axis: String, rest: String, push: int, side: int) -> void:
	var total: int = b[rest] + push
	@warning_ignore("integer_division")
	var whole := total / DIVISOR
	var left := total % DIVISOR
	if left < 0:
		left += DIVISOR
		whole -= 1
	var place: int = b[axis] + whole
	var last := side * UNIT - EDGE
	if place < EDGE:
		b[axis] = EDGE
		b[rest] = 0
	elif place >= last:
		b[axis] = last
		b[rest] = 0
	else:
		b[axis] = place
		b[rest] = left

# JSON do Godot traz números como float; os valores do contrato cabem exatos em 53 bits.
static func _body(e: Dictionary) -> Dictionary:
	return {"x": int(e["x"]), "y": int(e["y"]), "z": int(e["z"]), "restX": int(e["restX"]), "restY": int(e["restY"]),
		"heading": int(e["heading"]), "moving": bool(e["moving"]), "speed": int(e["speed"])}
