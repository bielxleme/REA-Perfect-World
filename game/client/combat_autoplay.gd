extends "res://behaviour_autoplay.gd"
# Verificação do ciclo de ataque no cliente (LOTE-047-A). Os ticks são chamados aqui (main.manual), sem relógio.
#
# --suite combat (--scenario region-combat-scenario.json, 0.6.0; requer --saves): ordem de golpe com aproximação conduzida pelo Core, pose
#   articulada no lugar do deslocamento provisório, dano no quadro do impacto, cancelamento por tecla e por movimento, tecla
#   segurada, tiro com traço, salvar e carregar durante a preparação, derrota e reação ao golpe de uma criatura.

var combat_extra := {}

func _extra() -> Dictionary:
	var base := super()
	base["combat"] = combat_extra
	return base

func _suite(suite: String) -> void:
	match suite:
		"combat":
			await _combat()
		_:
			await super(suite)

func _stage(id: String) -> String:
	return main.entity(id)["fighter"]["stage"]

func _health(id: String) -> int:
	return int(main.entity(id)["health"])

func _ready_again() -> void:
	await _wait_for(func() -> bool: return _stage(main.hero_id) == "none" and int(main.state["tick"]) >= int(_hero()["readyAt"]), 120)

func _target(id: String) -> void:
	main.command("target", {"target": id})
	await _ticks(2)
	await _sync()

# Um tick por pedido até a condição valer, desenhando um quadro a cada resposta.
func _fine(condition: Callable, limit: int) -> bool:
	for i in limit:
		if condition.call():
			return true
		await _ticks(1)
		await _until(_idle)
		await _frames(1)
	return condition.call()

func _combat() -> void:
	await _until(_idle)
	await _sync()
	main.yaw = 0.0
	_expect(main.bridge.version == "0.6.0", "o cliente fala rea.client 0.6.0")
	_expect(main.slot == "combat" and main.legacy_slot == "valley", "slot %s, migra de %s" % [main.slot, main.legacy_slot])
	_expect(main.attack_of("melee") == "sword" and main.attack_of("ranged") == "shot", "golpe e tiro do catálogo")
	_expect("cancela" in main._help_text() and "tiro" in main._help_text(), "ajuda: " + main._help_text())
	_tap(KEY_SPACE)   # sem alvo: o Core recusa e nada começa
	await _frames(1)
	await _ticks(2)
	await _sync()
	_expect(main.rejections == ["NO_TARGET"] and _stage(main.hero_id) == "none", "sem alvo: %s" % [main.rejections])
	for point in ROUTE_TO_SLIME.slice(0, 3):
		await _go(point)
	await _stop()
	await _approach()
	await _interruptions()
	await _shot()
	await _saved()
	await _fall()
	await _struck()
	_expect(main.predictor.divergences == 0, "previsão: %d divergências fora das ordens" % main.predictor.divergences)
	_expect(main.uncertain.is_empty() and main.bridge.ready(), "o Core ficou disponível até o fim")
	combat_extra["stats"] = main.combat_stats
	combat_extra["driven_fixes"] = main.predictor.driven_fixes
	combat_extra["compared"] = main.predictor.compared
	combat_extra["ticks"] = int(main.state["tick"])

# Longe do alvo, uma tecla só: o Core leva o personagem, prepara e acerta. O corpo não é deslocado pelo desenho.
func _approach() -> void:
	var slime := "slime-a"
	var model: Variant = main.views[main.hero_id]["model"]
	await _target(slime)
	var start := _at(_hero())
	var full := _health(slime)
	_expect(start.distance_to(_at(main.entity(slime))) > 2.0, "começa fora do alcance")
	_tap(KEY_SPACE)
	await _frames(1)
	await _fine(func() -> bool: return _stage(main.hero_id) == "windup", 200)
	_expect(_stage(main.hero_id) == "windup" and _at(_hero()).distance_to(start) > 1.0, "aproximou sozinho e preparou")
	_expect(_health(slime) == full, "na preparação ainda não há dano")
	var poses := {}
	var moved := 0.0
	var early := false
	for i in 12:
		await _frames(2)
		moved = maxf(moved, model.root.position.length())
		poses[roundi(model.joints["shoulder_r"].rotation.x * 10.0)] = true
		if _stage(main.hero_id) != "windup":
			break
		early = early or model.attack_u >= 0.5 or _health(slime) != full
		await _ticks(1)
		await _until(_idle)
	_expect(not early, "o desenho não chega ao impacto antes do Core")
	_expect(_health(slime) < full and _stage(main.hero_id) == "recovery", "o dano veio com o impacto")
	_expect(model.attack_u >= 0.5 and model.attack_style == "melee", "a pose está no impacto: %.2f %s" % [model.attack_u, model.attack_style])
	_expect(poses.size() >= 4 and moved < 0.001, "braço articulado (%d poses), corpo sem deslocamento (%.3f m)" % [poses.size(), moved])
	var view: Dictionary = main.views[main.hero_id]
	var to: Vector3 = main.views[slime]["goal"] - view["goal"]
	var off := absf(angle_difference(view["heading"], atan2(to.x, to.z)))
	_expect(off < 0.6, "o herói encara o alvo (que pode andar na preparação): %.2f rad" % off)
	_expect(main.creature_stats["hurt"] > 0, "o slime reagiu ao golpe")

func _interruptions() -> void:
	var hero: String = main.hero_id
	var slime := "slime-a"
	# A mesma ordem continua: cancela com a tecla, no meio da próxima preparação.
	await _fine(func() -> bool: return _stage(hero) == "windup", 200)
	var health := _health(slime)
	_tap(KEY_X)
	await _frames(1)
	await _ticks(2)
	await _sync()
	_expect(_stage(hero) == "none" and _hero()["fighter"]["order"] == null, "X cancela")
	await _ticks(40)
	await _sync()
	await _frames(60)
	_expect(_health(slime) == health and _stage(hero) == "none", "cancelado, não fere nem recomeça")
	_expect(main.views[hero]["model"].attack_u < 0.5, "e a pose volta ao normal")
	# Movimento manual por cima da ordem.
	_tap(KEY_SPACE)
	await _frames(1)
	await _fine(func() -> bool: return _stage(hero) == "windup", 200)
	health = _health(slime)
	_key(KEY_A, true)
	await _frames(1)
	await _ticks(6)
	await _sync()
	_expect(_hero()["fighter"]["order"] == null and _health(slime) == health and _hero()["moving"], "andar interrompe o ataque")
	# Com a tecla ainda segurada, uma ordem nova vale; acabada a ordem, a tecla volta a valer.
	_tap(KEY_SPACE)
	await _frames(1)
	await _ticks(2)
	await _sync()
	_expect(_hero()["fighter"]["order"] != null, "a ordem vale com a tecla já segurada")
	_tap(KEY_X)
	await _frames(1)
	await _ticks(4)
	await _sync()
	_expect(_hero()["moving"] and _hero()["fighter"]["order"] == null, "encerrada a ordem, a tecla segurada volta a andar")
	_key(KEY_A, false)
	await _stop()

func _shot() -> void:
	var hero: String = main.hero_id
	var slime := "slime-a"
	for i in 40:   # afasta para o tiro se distinguir do golpe
		var gap := _at(_hero()) - _at(main.entity(slime))
		if gap.length() > 4.0:
			break
		await _head_to(_at(_hero()) + Vector2(-3.0, 1.5))
	await _stop()
	await _ready_again()
	var place := _at(_hero())
	var health := _health(slime)
	_tap(KEY_Q)
	await _frames(1)
	_expect(await _fine(func() -> bool: return _stage(hero) == "recovery", 80), "o tiro saiu")
	_expect(main.views[hero]["model"].attack_style == "ranged" and main.combat_stats["tracers"] == 1, "pose e traço de tiro")
	_expect(_health(slime) < health and _at(_hero()).distance_to(place) < 0.01, "feriu de longe, sem andar: %.2f m" % place.distance_to(_at(main.entity(slime))))
	_tap(KEY_X)
	await _frames(1)
	await _ticks(2)
	await _sync()

# Salvar com o golpe armado, seguir até o impacto e carregar: volta armado e acerta uma única vez, com o mesmo dano.
func _saved() -> void:
	var hero: String = main.hero_id
	var slime := "slime-a"
	await _ready_again()
	_tap(KEY_SPACE)
	await _frames(1)
	await _fine(func() -> bool: return _stage(hero) == "windup", 200)
	_tap(KEY_F5)
	await _frames(2)
	await _sync()
	_expect(main.last_error.is_empty(), "salvar na preparação: " + main.last_error)
	var saved := _core()
	var fighter: Dictionary = _hero()["fighter"].duplicate(true)
	var health := _health(slime)
	await _fine(func() -> bool: return _stage(hero) == "recovery", 40)
	var after := _health(slime)
	_expect(after < health, "acertou depois de salvar")
	_tap(KEY_F9)
	await _frames(2)
	await _sync()
	_expect(_core() == saved and _hero()["fighter"] == fighter, "carregar devolve o golpe armado")
	await _ticks(1)
	await _sync()
	_expect(_hero()["fighter"]["order"] != null, "carregar não cancela a ordem")
	await _fine(func() -> bool: return _stage(hero) == "recovery", 40)
	_expect(_health(slime) == after, "o mesmo dano, uma vez só: %d e %d" % [_health(slime), after])

func _fall() -> void:
	var slime := "slime-a"
	var experience: int = int(_hero()["experience"])
	_expect(await _wait_for(func() -> bool: return not main.entity(slime)["alive"], 1800), "a mesma ordem vai até a derrota")
	await _sync()
	await _frames(2)
	_expect(int(_hero()["experience"]) == experience + 120 and _hero()["fighter"]["order"] == null, "uma recompensa e fim da ordem")
	_expect(main.creature_stats["defeat"] == 1 and not main.views[slime]["node"].visible, "o corpo caiu")
	var swings: int = main.combat_stats["windup"]
	await _ticks(40)
	await _sync()
	_expect(main.combat_stats["windup"] == swings, "o herói não procura outro alvo sozinho")

# O slime reativo responde: a preparação dele aparece antes do dano, e o herói reage ao impacto.
func _struck() -> void:
	var slime := "slime-b"
	for point in [Vector2(30, 41), Vector2(38, 42)]:
		await _go(point)
	await _stop()
	await _target(slime)
	_tap(KEY_SPACE)
	await _frames(1)
	_expect(await _fine(func() -> bool: return _stage(slime) == "windup", 400), "o slime prepara")
	var model: Variant = main.views[slime]["model"]
	var health := _health(main.hero_id)
	var reactions: int = main.combat_stats["reactions"]
	var peak := -1.0
	var early := false
	for i in 20:
		await _frames(2)
		if _stage(slime) != "windup":
			break
		peak = maxf(peak, model.attack_u)
		early = early or _health(main.hero_id) != health
		await _ticks(1)
		await _until(_idle)
	_expect(peak >= 0.0 and peak < 0.5 and not early, "a preparação do slime aparece e não fere (%.2f)" % peak)
	_expect(_health(main.hero_id) < health and model.attack_u >= 0.5, "o dano no herói vem com o impacto do slime (%.2f)" % model.attack_u)
	_expect(main.combat_stats["reactions"] > reactions, "o herói reage ao golpe")
	_tap(KEY_X)
	await _frames(1)
	await _ticks(2)
	await _sync()
