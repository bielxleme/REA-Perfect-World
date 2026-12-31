extends "res://combat_autoplay.gd"
# Verificação das habilidades no cliente (LOTE-047-B). Os ticks são chamados aqui (main.manual), sem relógio.
#
# --suite abilities (cenário padrão da região, 0.7.0; requer --saves): barra (teclas 1 a 7 e clique), disponibilidade, custo e
#   recarga, progresso da conjuração, efeitos ativos, um desenho por habilidade no quadro do impacto, interrupção sem custo,
#   tecla de movimento segurada, salvar e carregar durante a conjuração.

const IDS := ["power-strike", "energy-burst", "shock-wave", "recovery", "fortify", "weaken", "lasting-wound"]

func _suite(suite: String) -> void:
	match suite:
		"abilities":
			await _abilities()
		_:
			await super(suite)

func _energy() -> int:
	return int(_hero()["energy"])

func _bar_text(id: String, part: String) -> String:
	return main.ability_bar.slots[id][part].text

func _played(id: String) -> int:
	return int(main.fx.stats["played"].get(id, 0))

func _cooling(id: String) -> bool:
	return _hero()["fighter"]["cooldowns"].any(func(c): return c["ability"] == id)

# Uma tecla (ou um clique), até o impacto. Confere custo único, recarga e desenho no mesmo quadro do evento.
func _use(id: String, by_click := false) -> void:
	await _wait_for(func() -> bool: return _stage(main.hero_id) == "none" and not _cooling(id), 800)
	await _sync()
	await _frames(1)
	var entry: Dictionary = main.gifts[id]
	var energy := _energy()
	var impacts: int = main.ability_stats["impact"]
	var drawn := _played(id)
	if by_click:
		await _press_button(id)
	else:
		_tap((KEY_1 + IDS.find(id)) as Key)
		await _frames(1)
	var landed := await _fine(func() -> bool: return main.ability_stats["impact"] > impacts, 400)
	_expect(landed, "%s: impacto" % id)
	_expect(_energy() == energy - int(entry["cost"]), "%s: custo único (%d → %d)" % [id, energy, _energy()])
	_expect(_played(id) == drawn + 1, "%s: um desenho no impacto" % id)
	await _frames(1)
	_expect(main.ability_bar.slots[id]["shade"].visible and " s" in _bar_text(id, "left"), "%s: recarga na barra: %s" % [id, _bar_text(id, "left")])

func _press_button(id: String) -> void:
	var at: Vector2 = main.ability_bar.slots[id]["button"].get_global_rect().get_center()
	for pressed in [true, false]:
		var event := InputEventMouseButton.new()
		event.button_index = MOUSE_BUTTON_LEFT
		event.pressed = pressed
		event.position = at
		event.global_position = at
		main.get_viewport().push_input(event, true)
	await _frames(1)

func _abilities() -> void:
	main.get_tree().root.size = Vector2i(1152, 648)   # sem janela, o padrão do motor é 64 × 64
	await _until(_idle)
	await _sync()
	await _frames(3)
	main.yaw = 0.0
	var hero: String = main.hero_id
	_expect(main.bridge.version == "0.7.0" and main.slot == "abilities" and main.legacy_slot == "combat", "contrato %s, slot %s, migra de %s" % [main.bridge.version, main.slot, main.legacy_slot])
	_expect("1-7" in main._help_text() and "cancela" in main._help_text(), "ajuda")
	_expect(main.ability_bar.order == IDS, "sete botões: %s" % [main.ability_bar.order])
	var screen: Rect2 = main.get_viewport().get_visible_rect()
	var bar: Rect2 = main.ability_bar.get_global_rect()
	_expect(screen.encloses(bar) and bar.size.x > 600.0, "a barra cabe na tela: %s em %s" % [bar, screen])
	_expect("nível 2" in _bar_text("lasting-wound", "cost") and "energia" in _bar_text("recovery", "cost"), "requisito e custo na barra")
	var visuals := {}
	for id in IDS:
		visuals[str(main.fx.look(main.gifts[id]["visual"])["shape"])] = true
	_expect(visuals.size() == 7, "um visual por habilidade: %s" % [visuals.keys()])
	_tap(KEY_1)
	_tap(KEY_7)
	await _frames(1)
	await _ticks(2)
	await _sync()
	_expect(main.rejections == ["NO_TARGET", "LEVEL_TOO_LOW"] and _stage(hero) == "none", "recusas do Core: %s" % [main.rejections])
	await _buff()
	for point in ROUTE_TO_SLIME.slice(0, 2):
		await _go(point)
	await _stop()
	await _cast_and_cut()
	await _held_key_while_casting()
	await _middle_save()
	await _offensive()
	await _swap_looks()
	_expect(main.predictor.divergences == 0, "previsão: %d divergências fora das ordens" % main.predictor.divergences)
	_expect(main.uncertain.is_empty() and main.bridge.ready(), "o Core ficou disponível até o fim")
	_expect(main.ability_stats["late_max"] < 0.2, "o gesto chega ao impacto junto com o Core: %.2f" % main.ability_stats["late_max"])
	combat_extra["abilities"] = main.ability_stats
	combat_extra["fx"] = main.fx.stats
	combat_extra["compared"] = main.predictor.compared
	combat_extra["driven_fixes"] = main.predictor.driven_fixes
	combat_extra["ticks"] = int(main.state["tick"])

func _buff() -> void:
	await _use("fortify")
	_expect(_hero()["effects"].size() == 2, "a fortificação vale no Core")
	_expect(main.views[main.hero_id]["auras"].has("fortify") and "Fortificação" in main.ability_bar.effects.text, "efeito ativo na tela: " + main.ability_bar.effects.text)
	await _ready_again()
	var energy := _energy()
	_tap(KEY_5)
	await _frames(1)
	await _ticks(2)
	await _sync()
	var hud: Variant = main.get("hud")   # LOTE062: com o HUD da região, a recusa é um alerta, fora dos avisos comuns
	var seen: String = main.log_label.text if hud == null else "\n".join(hud.active)
	_expect(main.rejections[-1] == "ON_COOLDOWN" and _energy() == energy and "em recarga" in seen, "em recarga, sem cobrança")
	await _wait_for(func() -> bool: return _hero()["effects"].is_empty(), 600)
	await _frames(2)
	_expect(main.views[main.hero_id]["auras"].is_empty() and not "Fortificação" in main.ability_bar.effects.text, "e some no prazo")

# De longe: aproxima, mostra a conjuração e X a interrompe sem custo. Depois, pelo clique, vai até o fim.
func _cast_and_cut() -> void:
	var hero: String = main.hero_id
	var slime := "slime-a"
	await _target(slime)
	var start := _at(_hero())
	var health := _health(slime)
	var energy := _energy()
	_tap(KEY_2)
	await _frames(1)
	_expect(await _fine(func() -> bool: return _stage(hero) == "windup", 300), "aproximou e conjura")
	_expect(_at(_hero()).distance_to(start) > 0.5, "andou sozinho até o alcance")
	var values: Array[float] = []
	var model: Variant = main.views[hero]["model"]
	for i in 20:
		await _ticks(1)
		await _until(_idle)
		await _frames(1)
		values.append(main.ability_bar.cast_bar.value)
	_expect(main.ability_bar.cast_bar.modulate.a > 0.9 and values[-1] > values[0] + 0.3 and values[-1] < 1.0, "progresso da conjuração: %.2f a %.2f" % [values[0], values[-1]])
	_expect(main.views[hero].has("glow") and model.attack_u > 0.0 and model.attack_u < 0.5 and model.attack_style == "cast", "brilho e gesto (%.2f)" % model.attack_u)
	_tap(KEY_X)
	await _frames(1)
	await _ticks(60)
	await _sync()
	await _frames(2)
	_expect(_health(slime) == health and _energy() == energy and not _cooling("energy-burst"), "interrompida: sem dano, custo nem recarga")
	_expect(not main.views[hero].has("glow") and main.ability_bar.cast_bar.modulate.a < 0.1 and _played("energy-burst") == 0, "e nada foi desenhado")
	await _use("energy-burst", true)
	_expect(_health(slime) < health, "pelo clique, feriu")

# Andando com a tecla segurada: a conjuração a faz esperar; acabada, ela volta a valer. Uma tecla nova interrompe.
func _held_key_while_casting() -> void:
	await _ready_again()
	_key(KEY_A, true)
	await _frames(1)
	await _ticks(6)
	var impacts: int = main.ability_stats["impact"]
	_tap(KEY_4)
	await _frames(1)
	_expect(await _fine(func() -> bool: return main.ability_stats["impact"] > impacts, 60), "conjura com a tecla já segurada")
	await _ticks(6)
	await _sync()
	_expect(_hero()["moving"], "depois, a tecla segurada volta a andar")
	_key(KEY_A, false)
	await _stop()
	await _ready_again()
	await _target("slime-a")
	var energy := _energy()
	var cut: int = main.ability_stats["cancelled"]
	_tap(KEY_6)
	await _frames(1)
	await _fine(func() -> bool: return _stage(main.hero_id) == "windup", 300)
	_key(KEY_D, true)
	await _frames(1)
	await _ticks(4)
	await _sync()
	_key(KEY_D, false)
	await _stop()
	_expect(main.ability_stats["cancelled"] == cut + 1 and _energy() == energy and not _cooling("weaken"), "andar interrompe sem custo")

func _middle_save() -> void:
	var hero: String = main.hero_id
	var slime := "slime-a"
	await _ready_again()
	main.last_error = ""
	_tap(KEY_6)
	await _frames(1)
	await _fine(func() -> bool: return _stage(hero) == "windup", 300)
	await _ticks(3)
	await _sync()
	_tap(KEY_F5)
	await _frames(2)
	await _sync()
	_expect(main.last_error.is_empty(), "salvar conjurando: " + main.last_error)
	var saved := _core()
	var first := {}
	for time in 2:
		if time == 1:
			_tap(KEY_F9)
			await _frames(2)
			await _sync()
			_expect(_core() == saved and _stage(hero) == "windup", "carregar devolve a conjuração no mesmo ponto")
		await _fine(func() -> bool: return _stage(hero) == "recovery", 60)
		await _sync()
		var now := {"energy": _energy(), "effects": main.entity(slime)["effects"].duplicate(true), "cooldowns": _hero()["fighter"]["cooldowns"].duplicate(true)}
		_expect(now["effects"].size() == 1 and int(now["effects"][0]["stacks"]) == 1, "um enfraquecimento: %s" % [now["effects"]])
		if time == 0:
			first = now
		else:
			_expect(now == first, "o mesmo resultado, cobrado uma vez")
	await _frames(1)
	_expect(main.views[slime]["auras"].has("weaken") and "Enfraquecimento" in main.ability_bar.effects.text, "efeito no alvo: " + main.ability_bar.effects.text)

func _offensive() -> void:
	var slime := "slime-a"
	await _use("power-strike")
	_expect(main.views[main.hero_id]["model"].attack_style == "melee", "gesto do golpe")
	await _ready_again()
	_tap(KEY_SPACE)
	await _frames(1)
	_expect(await _wait_for(func() -> bool: return not main.entity(slime)["alive"], 1800), "o golpe básico termina a luta")
	await _sync()
	await _frames(2)
	_expect(int(_hero()["level"]) == 2 and main.views[slime]["auras"].is_empty(), "nível 2, e o caído não guarda efeitos")
	_expect("energia" in _bar_text("lasting-wound", "cost"), "a sétima foi liberada")
	for point in [Vector2(30, 41), Vector2(38, 42)]:
		await _go(point)
	await _stop()
	await _target("slime-b")
	await _use("lasting-wound")
	var health := _health("slime-b")
	_expect(main.views["slime-b"]["auras"].has("lasting-wound"), "ferida aberta na tela")
	await _ticks(64)
	await _sync()
	_expect(_health("slime-b") < health, "os pulsos ferem sozinhos")
	await _use("shock-wave")
	_expect(main.views[main.hero_id]["model"].attack_style == "slam", "gesto da onda")
	_tap(KEY_X)
	await _frames(1)
	await _ticks(2)
	await _sync()
	for id in IDS:
		_expect(_played(id) >= 1, "%s foi desenhada" % id)

# Tudo é trocável: um visual desconhecido usa a forma neutra; outras cores e outro modelo não tocam no Core.
func _swap_looks() -> void:
	var before := _core()
	main.fx.looks = {"weaken": {"shape": "burst", "color": [0.0, 1.0, 1.0]}}
	main.fx.play("unknown", Vector3.ZERO, Vector3.ONE, 0.0, true)
	main.fx.play("weaken", Vector3.ZERO, Vector3.ONE, 0.0, true)
	main.swap_model(main.model_script)
	await _frames(3)
	_expect(_core() == before and main.views[main.hero_id]["model"] != null, "trocar o visual não muda o Core")
