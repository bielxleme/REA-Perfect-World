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
# LOTE-050-A: no 0.13.0 o Core devolve o caído ao ponto seguro; o salto da volta também é imprevisível e contado à parte.
var returns := 0
var _down := false
# LOTE-045-B: terreno e física do cenário 0.4.0, os mesmos números do Core (Rea.Core/Spatial/Ground.cs). Vazios no 0.3.0.
var terrain := {}
var physics := {}
var others: Array = []    # outras entidades vivas, onde o Core as confirmou: {x, y}; a previsão as trata como paradas
const SUB_STEP := 250_000
# LOTE-047-A: com uma ordem de ataque (fighter.order), quem conduz o personagem é o Core. A previsão só repete o último rumo
# confirmado e para perto do alvo (`goal` = {x, y, z, close}); a diferença é corrigida e contada à parte (`driven_fixes`).
var driven := false
var goal := {}
var driven_fixes := 0
var _ordered_at_confirm := false
var _loose := false       # a posição prevista depende de uma condução do Core ainda não confirmada
var _loose_at := {}       # tick -> `_loose` naquele tick
# LOTE055-B: a viagem ativa que o Core confirmou: {x, y} é o destino e {wayX, wayY} o próximo ponto da rota dele (-1: sem rota).
# A previsão não procura caminho: só repete, a cada tick, o rumo que o Core toma até esse ponto. Vazio: sem viagem andando.
var route := {}
var _overridden := 0      # último tick previsto com uma ordem que substitui a viagem; até o Core confirmá-lo, a rota não vale
var _passed := false      # o ponto da rota foi alcançado na previsão: o seguinte é só do Core, o rumo se mantém
const OVERRIDES := ["stop", "steer", "jump", "cancel", "attack", "ability", "fetch"]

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
	_down = not hero.get("alive", true)
	sent_tick = at
	tick = at
	route = route_of(hero)
	_overridden = at
	_passed = false
	driven = _ordered(hero)
	_ordered_at_confirm = driven
	_loose = driven
	intent = body["heading"] if body["moving"] and not driven else STOPPED   # andar por ordem não é intenção do jogador
	sent_intent = intent
	unsent.clear()
	history.clear()
	_loose_at.clear()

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

# O Core conduz agora, ou vai conduzir assim que as ações dadas (ou já previstas) chegarem a ele.
func driven_or_pending(actions: Array) -> bool:
	return driven or actions.any(func(c): return c["type"] in ["attack", "ability", "fetch"])

static func _ordered(hero: Dictionary) -> bool:
	return hero.get("fighter") is Dictionary and (hero["fighter"]["order"] != null or hero["fighter"].get("fetch") != null or not route_of(hero).is_empty())

# A viagem que está andando; suspensa (veio de um save) não conduz nada.
static func route_of(hero: Dictionary) -> Dictionary:
	var fighter: Variant = hero.get("fighter")
	if not fighter is Dictionary or fighter.get("travel") == null or bool(fighter["travel"]["held"]):
		return {}
	var travel: Dictionary = fighter["travel"]
	return {"x": int(travel["x"]), "y": int(travel["y"]), "wayX": int(travel["wayX"]), "wayY": int(travel["wayY"])}

# A direção, das 256, que mais aponta para (dx, dy); empate, a menor. A mesma conta do Core (Behaviours.Toward).
static func toward(dx: int, dy: int) -> int:
	var best := 0
	var most := -(1 << 62)
	for heading_now in HEADINGS:
		var dot := dx * sine(heading_now + 64) + dy * sine(heading_now)
		if dot > most:
			best = heading_now
			most = dot
	return best

# A três quartos de um passo (no mínimo 6 cm) do ponto, em cada eixo, como o Core (Travel.Reached).
static func _reached(b: Dictionary, x: int, y: int) -> bool:
	@warning_ignore("integer_division")
	var near := maxi(60_000, int(b["speed"]) / RATE * 3 / 4)
	return absi(int(b["x"]) - x) <= near and absi(int(b["y"]) - y) <= near

# Como o Core, depois dos comandos e antes do movimento, só com os pés no chão.
func _follow(next: Dictionary) -> void:
	if route.is_empty() or _overridden > confirmed_tick or not next["grounded"]:
		return
	if route["wayX"] < 0 or _reached(next, route["x"], route["y"]):
		next["moving"] = false
		return
	if not _passed and _reached(next, route["wayX"], route["wayY"]):
		_passed = true
	next["moving"] = true
	if not _passed:
		next["heading"] = toward(route["wayX"] - int(next["x"]), route["wayY"] - int(next["y"]))

# Uma ordem do jogador passa a condução ao Core; mover, parar, saltar ou cancelar a devolve.
func _hand_over(entry: Dictionary, next: Dictionary) -> void:
	for c in entry["commands"]:
		if c["type"] == "attack" and c.has("attack"):
			driven = true
			_loose = true
			next["moving"] = false
		elif c["type"] in ["ability", "fetch"]:   # LOTE-047-B e 048-B-R1: anda, para ou só age, como o Core decidir
			driven = true
			_loose = true
		elif c["type"] in ["stop", "steer", "jump", "cancel"]:
			if driven and c["type"] != "steer":
				next["moving"] = false
			driven = false
	if driven and next["moving"] and not goal.is_empty():
		var away := Vector3(float(goal["x"]) - next["x"], float(goal["y"]) - next["y"], float(goal["z"]) - next["z"]).length()
		next["moving"] = away > float(goal["close"])

func _play(entry: Dictionary) -> void:
	var next := body.duplicate()
	if entry["commands"].any(func(c): return c["type"] in OVERRIDES):
		_overridden = tick + 1
	if not physics.is_empty():
		_hand_over(entry, next)
	if entry["steered"]:
		next["moving"] = entry["intent"] != STOPPED
		if next["moving"]:
			next["heading"] = entry["intent"]
	if physics.is_empty():
		body = advance(next, width, height)
	else:
		# Mesma ordem do Core: comandos do tick (aqui, o salto) e depois o movimento.
		if next["grounded"] and entry["commands"].any(func(c): return c["type"] == "jump"):
			next["vz"] = physics["jumpSpeed"]
			next["grounded"] = false
		_follow(next)
		body = step_physics(next)
	tick += 1
	history[tick] = body
	_loose_at[tick] = _loose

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
			_loose_at.erase(at)
	driven = _ordered_at_confirm
	body = history.get(sent_tick, confirmed)
	tick = sent_tick
	_overridden = mini(_overridden, sent_tick)
	_passed = false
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
	var loose: bool = _loose_at.get(at, false) or _ordered_at_confirm or _ordered(hero)
	_ordered_at_confirm = _ordered(hero)
	var had_route := not route.is_empty()
	var rerouted := route != route_of(hero)
	if rerouted:
		route = route_of(hero)
		_passed = false
	# LOTE055-B: viagem aceita. Andar passou a ser do Core, não uma intenção do jogador: a falta de tecla não vira `stop`.
	if not route.is_empty() and not unsent.any(func(e): return e["commands"].any(func(c): return c["type"] in ["stop", "steer"])):
		intent = STOPPED
		sent_intent = STOPPED
		for entry in unsent:
			entry["intent"] = STOPPED
	for old in history.keys():
		if old <= at:
			history.erase(old)
			_loose_at.erase(old)
	var matches: bool = expected != null and expected == confirmed
	var back: bool = _down and hero.get("alive", true)
	_down = not hero.get("alive", true)
	if back:
		# De pé de novo, onde o Core o pôs: a posição é a dele, como na queda.
		if not matches:
			returns += 1
		matches = true
		body = confirmed
	elif not hero.get("alive", true):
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
	elif not matches and loose:
		driven_fixes += 1
	elif not matches:
		divergences += 1
	if not matches or back or rerouted or unsent.is_empty() or not hero.get("alive", true):
		body = confirmed
		tick = at
		driven = _ordered(hero)
		_loose = driven
		_passed = false
		_overridden = at
		for entry in unsent:
			_play(entry)
	elif had_route or not route.is_empty():   # a viagem começou ou acabou sem diferença na posição
		driven = _ordered(hero) or unsent.any(func(e): return e["commands"].any(func(c): return c["type"] in ["attack", "ability", "fetch"]))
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
		"heading": int(e["heading"]), "moving": bool(e["moving"]), "speed": int(e["speed"]),
		"vz": int(e.get("vz", 0)), "grounded": bool(e.get("grounded", true))}

# --- Terreno e física (LOTE-045-B): a mesma geometria e os mesmos inteiros do Core. ---

# Divisão que arredonda para -infinito (divisor positivo).
static func floor_div(a: int, b: int) -> int:
	@warning_ignore("integer_division")
	var q := a / b
	if a % b != 0 and a < 0:
		q -= 1
	return q

func _height_at(s: Dictionary, c: int) -> int:
	var low: int = int(s["x0"]) if s["axis"] == "x" else int(s["y0"])
	var high: int = int(s["x1"]) if s["axis"] == "x" else int(s["y1"])
	return int(s["h0"]) + floor_div((int(s["h1"]) - int(s["h0"])) * (c - low), high - low)

# Altura da superfície sob a base de meia-largura r em (x, y), ou null se só se tocam.
func _top(s: Dictionary, x: int, y: int) -> Variant:
	var r: int = physics["radius"]
	var xa := maxi(x - r, int(s["x0"]))
	var xb := mini(x + r, int(s["x1"]))
	var ya := maxi(y - r, int(s["y0"]))
	var yb := mini(y + r, int(s["y1"]))
	if xa >= xb or ya >= yb:
		return null
	if s["axis"] == "x":
		return maxi(_height_at(s, xa), _height_at(s, xb))
	if s["axis"] == "y":
		return maxi(_height_at(s, ya), _height_at(s, yb))
	return int(s["h0"])

func support(x: int, y: int) -> int:
	var best: int = terrain["base"]
	for s in terrain["surfaces"]:
		var top: Variant = _top(s, x, y)
		if top != null:
			best = maxi(best, top)
	return best

func steep(s: Dictionary) -> bool:
	if s["axis"] == "none":
		return false
	var length: int = (int(s["x1"]) - int(s["x0"])) if s["axis"] == "x" else (int(s["y1"]) - int(s["y0"]))
	return absi(int(s["h1"]) - int(s["h0"])) * 1000 > int(physics["maxGradient"]) * length

func blocked(x: int, y: int, z: int) -> bool:
	if int(terrain["base"]) - z > int(physics["stepUp"]):
		return true
	for s in terrain["surfaces"]:
		var top: Variant = _top(s, x, y)
		if top != null and top - z > (0 if steep(s) else int(physics["stepUp"])):
			return true
	return false

func is_free(x: int, y: int, z: int) -> bool:
	if x < EDGE or x > width * UNIT - EDGE or y < EDGE or y > height * UNIT - EDGE or blocked(x, y, z):
		return false
	var r: int = physics["radius"]
	for o in others:
		if absi(int(o["x"]) - x) < 2 * r and absi(int(o["y"]) - y) < 2 * r:
			return false
	return true

# O ponto livre mais distante de `from` rumo a `to` em um eixo (bisseção inteira).
func _reach(from: int, to: int, along_x: bool, other: int, z: int) -> int:
	var at_to := is_free(to, other, z) if along_x else is_free(other, to, z)
	if at_to:
		return to
	var sign := 1 if to > from else -1
	var low := 0
	var high := absi(to - from)
	while high - low > 1:
		@warning_ignore("integer_division")
		var middle := (low + high) / 2
		var at := from + sign * middle
		if (is_free(at, other, z) if along_x else is_free(other, at, z)):
			low = middle
		else:
			high = middle
	return from + sign * low

# Um tick do corpo: andar em sub-passos e depois a gravidade (Ground.Step).
func step_physics(b: Dictionary) -> Dictionary:
	if b["moving"] and b["speed"] != 0:
		var push_x: int = b["speed"] * sine(b["heading"] + 64)
		var push_y: int = b["speed"] * sine(b["heading"])
		var total_x: int = b["restX"] + push_x
		var total_y: int = b["restY"] + push_y
		var dx := floor_div(total_x, DIVISOR)
		var dy := floor_div(total_y, DIVISOR)
		var left_x := total_x - dx * DIVISOR
		var left_y := total_y - dy * DIVISOR
		@warning_ignore("integer_division")
		var steps := maxi(1, (maxi(absi(dx), absi(dy)) + SUB_STEP - 1) / SUB_STEP)
		var x: int = b["x"]
		var y: int = b["y"]
		var z: int = b["z"]
		var vz: int = b["vz"]
		var grounded: bool = b["grounded"]
		var stuck_x := false
		var stuck_y := false
		var k := 1
		while k <= steps and not (stuck_x and stuck_y):
			var goal_x: int = int(b["x"]) + floor_div(dx * k, steps)
			var goal_y: int = int(b["y"]) + floor_div(dy * k, steps)
			if not stuck_x and goal_x != x:
				var reached := _reach(x, goal_x, true, y, z)
				stuck_x = reached != goal_x
				x = reached
			if not stuck_y and goal_y != y:
				var reached := _reach(y, goal_y, false, x, z)
				stuck_y = reached != goal_y
				y = reached
			var under := support(x, y)
			if grounded:
				if under >= z - int(physics["stepDown"]):
					z = under
				else:
					grounded = false
					vz = 0
			elif under > z:
				z = under
			k += 1
		b["x"] = x
		b["y"] = y
		b["z"] = z
		b["vz"] = vz
		b["grounded"] = grounded
		b["restX"] = 0 if stuck_x else left_x
		b["restY"] = 0 if stuck_y else left_y
	if not b["grounded"]:
		var fall := maxi(int(b["vz"]) - int(physics["gravity"]), -int(physics["maxFall"]))
		var next: int = int(b["z"]) + fall
		var under := support(b["x"], b["y"])
		if next <= under and fall <= 0:
			b["z"] = under
			b["vz"] = 0
			b["grounded"] = true
		else:
			b["z"] = maxi(next, under)
			b["vz"] = fall
	return b
