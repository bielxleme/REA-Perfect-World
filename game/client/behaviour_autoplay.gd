extends "res://creature_autoplay.gd"
# Verificação do comportamento das criaturas no cliente (LOTE-046-C). Os ticks são chamados aqui (main.manual), sem relógio.
#
# --suite behaviour (cenário padrão da região, 0.5.0; requer --saves): o contrato e o slot novos; perfil e estado na linha
#   sob o nome; o golem percebe, persegue, ataca (animação e orientação), é salvo e carregado no meio do combate, desiste e
#   volta; um slime cai, ressurge na origem com um modelo novo e sem deslizar. O cliente não decide nada disso.

const ROUTE_TO_GOLEM := [Vector2(9, 35), Vector2(10.5, 28), Vector2(14, 22), Vector2(16, 17.5)]
const ROUTE_AWAY := [Vector2(14, 22), Vector2(10.5, 28), Vector2(9, 35)]
const ROUTE_TO_SLIME := [Vector2(12.5, 40.2), Vector2(17, 39.2), Vector2(23, 37.5), Vector2(29, 35)]
const UNIT := 1_000_000.0

var behaviour_extra := {}
var _held: Array = []

func _extra() -> Dictionary:
	var base := super()
	base["behaviour"] = behaviour_extra
	return base

func _suite(suite: String) -> void:
	match suite:
		"behaviour":
			await _behaviour()
		_:
			await super(suite)

func _mode(id: String) -> String:
	return main.entity(id)["mind"]["mode"]

func _mood(id: String) -> String:
	var mood: Variant = main.views[id].get("mood")
	return "" if mood == null else mood.text

func _at(e: Dictionary) -> Vector2:
	return Vector2(float(e["x"]), float(e["y"])) / UNIT

func _release() -> void:
	for key in _held:
		_key(key, false)
	_held = []

# Segura as teclas que apontam para `to` (câmera sem giro: D = +x, S = +y do Core) e roda alguns ticks.
func _head_to(to: Vector2, ticks := 3) -> void:
	var away := to - _at(_hero())
	var wanted: Array = []
	if absf(away.x) > 0.3:
		wanted.append(KEY_D if away.x > 0 else KEY_A)
	if absf(away.y) > 0.3:
		wanted.append(KEY_S if away.y > 0 else KEY_W)
	if wanted != _held:
		_release()
		for key in wanted:
			_key(key, true)
		_held = wanted
		await _frames(1)
	await _ticks(ticks)
	await _until(_idle)

func _stop() -> void:
	_release()
	await _frames(1)
	await _ticks(2)
	await _sync()

func _go(point: Vector2) -> void:
	for i in 200:
		if _at(_hero()).distance_to(point) < 0.5 or not _hero()["alive"]:
			break
		await _head_to(point)

# Ticks até a condição valer (ou o limite); devolve se valeu.
func _wait_for(condition: Callable, limit: int) -> bool:
	var spent := 0
	while not condition.call() and spent < limit:
		await _ticks(3)
		await _until(_idle)
		spent += 3
	return condition.call()

func _behaviour() -> void:
	await _until(_idle)
	await _sync()
	main.yaw = 0.0
	_expect(main.bridge.version == "0.5.0", "o cliente fala rea.client 0.5.0")
	_expect(main.slot == "valley" and main.legacy_slot == "region", "slot %s, migra de %s" % [main.slot, main.legacy_slot])
	await _ticks(2)
	await _sync()
	await _frames(3)
	for pair in [["slime-a", "passiva"], ["slime-b", "reativa"], ["golem", "agressiva"]]:
		_expect(_mood(pair[0]).begins_with(pair[1] + " · "), "%s: linha de estado '%s'" % [pair[0], _mood(pair[0])])
	await _golem()
	await _respawn()
	_expect(main.uncertain.is_empty() and main.bridge.ready(), "o Core ficou disponível até o fim")
	behaviour_extra["stats"] = main.creature_stats
	behaviour_extra["ticks"] = int(main.state["tick"])

func _golem() -> void:
	var golem := "golem"
	for point in ROUTE_TO_GOLEM:
		await _go(point)
	for i in 200:
		if main.entity(golem)["target"] == main.hero_id:
			break
		await _head_to(_at(main.entity(golem)))
	await _stop()
	_expect(main.entity(golem)["target"] == main.hero_id and _mode(golem) in ["chase", "attack"], "o golem percebeu o herói: " + _mode(golem))
	var attacks: int = main.creature_stats["attack"]
	var health: int = int(_hero()["health"])
	_expect(await _wait_for(func() -> bool: return int(_hero()["health"]) < health, 300), "o golem alcançou e golpeou")
	await _frames(20)
	_expect(main.creature_stats["attack"] > attacks, "o golpe do Core disparou a animação de ataque")
	_expect(_mode(golem) == "attack" and _mood(golem) == "agressiva · ataque", "em ataque, a linha diz '%s'" % _mood(golem))
	var view: Dictionary = main.views[golem]
	var to: Vector3 = main.views[main.hero_id]["node"].position - view["node"].position
	_expect(absf(angle_difference(view["model_yaw"], atan2(to.x, to.z))) < 0.4, "o golem encara o herói")
	# Salvar no meio do combate, seguir e carregar: o mesmo estado, inclusive o comportamento.
	_tap(KEY_F5)
	await _frames(2)
	await _sync()
	_expect(main.last_error.is_empty(), "salvar no combate: " + main.last_error)
	var saved := _core()
	var mind: Dictionary = main.entity(golem)["mind"].duplicate()
	await _ticks(20)
	await _sync()
	_tap(KEY_F9)
	await _frames(2)
	await _sync()
	_expect(_core() == saved and main.entity(golem)["mind"] == mind, "carregar devolve a perseguição como estava")
	for point in ROUTE_AWAY:
		await _go(point)
	await _stop()
	_expect(await _wait_for(func() -> bool: return _mode(golem) in ["idle", "patrol"], 900), "o golem desistiu e voltou: " + _mode(golem))
	await _sync()
	await _frames(3)
	_expect(main.entity(golem)["target"] == null and _mood(golem).begins_with("agressiva · "), "sem alvo, '%s'" % _mood(golem))

func _respawn() -> void:
	var slime := "slime-a"
	for point in ROUTE_TO_SLIME:
		await _go(point)
	for i in 100:
		if _at(_hero()).distance_to(_at(main.entity(slime))) < 1.3:
			break
		await _head_to(_at(main.entity(slime)))
	await _stop()
	main.command("target", {"target": slime})
	await _ticks(2)
	await _sync()
	for i in 40:
		if not main.entity(slime)["alive"] or not _hero()["alive"]:
			break
		if _at(_hero()).distance_to(_at(main.entity(slime))) > 1.4:
			await _head_to(_at(main.entity(slime)))
			await _stop()
		await _wait_for(func() -> bool: return int(main.state["tick"]) >= int(_hero()["readyAt"]), 60)
		main.command("attack")
		await _ticks(2)
		await _sync()
	_expect(not main.entity(slime)["alive"], "o slime passivo caiu")
	await _frames(3)
	var view: Dictionary = main.views[slime]
	_expect(not view["node"].visible and main.creature_stats["defeat"] >= 1, "o corpo caiu e a vista some")
	var revived: int = main.creature_stats["revived"]
	_expect(await _wait_for(func() -> bool: return main.entity(slime)["alive"], 600), "o slime ressurgiu no tempo configurado")
	await _until(_idle)
	await _frames(3)
	var e: Dictionary = main.entity(slime)
	_expect(main.creature_stats["respawned"] >= 1 and main.creature_stats["revived"] > revived and view["model"] != null, "com um modelo novo")
	_expect(view["node"].visible and e["health"] == e["maxHealth"], "vivo e com a vida cheia")
	_expect(view["node"].position.distance_to(view["goal"]) < 0.3, "no lugar, sem deslizar do ponto da derrota")
	_expect(_mood(slime) == "passiva · repouso" or _mood(slime) == "passiva · patrulha", "linha depois de ressurgir: " + _mood(slime))
