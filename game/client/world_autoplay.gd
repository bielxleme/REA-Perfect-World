extends "res://drops_autoplay.gd"
# Verificação do LOTE-048-B-R2 no cliente (chão persistente). Os ticks são chamados aqui (main.manual), sem relógio.
#
# --suite world (cenário padrão da região, 0.11.0; requer --saves com o world-crowd.db de tools/test_world.py e --slot full):
#   F7 sem save tenta drops, loot e items; carregar quase dez mil drops; só os mais próximos são desenhados; aviso de chão quase
#   cheio; queda com ressurgimento suspenso; coleta que o retoma; salvar e carregar; custo de redesenho e de quadro.
#   Com --shots <pasta> e janela, grava imagens para conferência humana.

const SHOWN := 128

func _suite(suite: String) -> void:
	match suite:
		"world":
			await _persistent_ground()
		_:
			await super(suite)

func _lying() -> Dictionary:
	return main.state["ground"]

func _persistent_ground() -> void:
	main.get_tree().root.size = Vector2i(1152, 648)
	await _until(_idle)
	await _sync()
	await _frames(3)
	main.yaw = 0.0
	var fx: Node3D = main.loot_fx
	_expect(main.bridge.version == "0.11.0" and main.slot == "full" and main.legacy_slot == "drops", "contrato %s, slot %s, migra de %s" % [main.bridge.version, main.slot, main.legacy_slot])
	_expect("clique busca o item" in main._help_text() and "V automática" in main._help_text(), "ajuda: " + main._help_text())
	_expect(int(_lying()["total"]) == 0 and int(_lying()["held"]) == 0 and not _said("quase cheio"), "começa vazio: %s" % [_lying()])

	# F7 sem save anterior: tenta o "drops", o "loot" e o "items", e explica.
	_tap(KEY_F7)
	for i in 3:
		await _frames(2)
		await _sync()
	_expect(_said("F7 tenta o save \"loot\"") and _said("F7 tenta o save \"items\"") and _said("não há save em \"items\""), "F7 sem save: %s" % [main.messages])

	_tap(KEY_F9)
	await _frames(2)
	await _sync()
	await _frames(20)
	var capacity := int(_lying()["capacity"])
	var total := int(_lying()["total"])
	_expect(capacity == 10000 and total > main.NEAR_FULL * capacity and int(_lying()["held"]) == 0, "chão carregado: %s" % [_lying()])
	_expect(_drops().size() == SHOWN and main.ground.size() == SHOWN, "só os mais próximos: %d desenhados" % main.ground.size())
	_same_ground("chão cheio")
	await _frames(60)
	var named: int = main.ground.values().filter(func(v): return v["label"].visible).size()
	_expect(named > 0 and named <= main.NAMED_LIMIT, "só alguns têm nome: %d" % named)
	_expect(_said("O chão está quase cheio") and "Chão quase cheio: %d de %d" % [total, capacity] in main.info.text, "aviso de 80%%: %s" % main.info.text)

	# Uma criatura cai: o que ela deixa fica no chão e ela espera espaço para voltar.
	await _item_ready()
	await _strike(KEY_F)
	await _go(Vector2(30, 41))
	await _go(Vector2(38, 42))
	await _fell("slime-b")
	var after := int(_lying()["total"])
	_expect(after > total, "a recompensa fica no chão: %s" % [_lying()])
	# A suspensão conta quando o prazo de ressurgir vence e não há espaço.
	_expect(await _wait_for(func() -> bool: return int(_lying()["held"]) == 1, 1500), "ressurgimento suspenso: %s" % [_lying()])
	await _sync()
	_expect(_said("Ressurgimento suspenso") and "Ressurgimento suspenso (1)" in main.info.text, "aviso de suspensão: %s" % main.info.text)
	await _shoot("world-1-suspenso")
	await _ticks(600)
	await _sync()
	_expect(not main.entity("slime-b")["alive"] and int(_lying()["total"]) == after, "nada voltou nem sumiu: %s" % [_lying()])

	# Coletar abre espaço e a criatura volta sozinha.
	await _go(Vector2(35, 42))
	await _stop()
	await _sync()
	var before := int(_lying()["total"])
	for i in 12:
		if int(_lying()["held"]) == 0:
			break
		var hero := Vector2(float(_hero()["x"]), float(_hero()["y"])) / 1000000.0
		var near: Array = _drops().duplicate()
		near.sort_custom(func(a, b) -> bool: return _spot(a).distance_squared_to(hero) < _spot(b).distance_squared_to(hero))
		main.command("fetch", {"drop": near[0]["id"]})
		await _ticks(2)
		_expect(await _wait_for(func() -> bool: return _fetching() == null, 900), "não chegou ao item")
		await _sync()
	_expect(await _wait_for(func() -> bool: return main.entity("slime-b")["alive"], 300), "o slime não ressurgiu")
	await _sync()
	await _frames(2)
	_expect(int(_lying()["total"]) < before and int(_lying()["held"]) == 0, "o espaço abriu: %s" % [_lying()])
	_expect(_said("Ressurgimento retomado") and not "Ressurgimento suspenso" in main.info.text, "aviso de retomada: %s" % [main.messages])
	_same_ground("depois de coletar")

	# Salvar e carregar o chão cheio.
	var lying := _lying().duplicate()
	var shown := _drops().duplicate(true)
	_tap(KEY_F5)
	await _frames(2)
	await _sync()
	_tap(KEY_F2)
	await _frames(2)
	await _sync()
	await _frames(3)
	_expect(int(_lying()["total"]) == 0 and main.ground.is_empty() and fx.get_child_count() == 0, "sessão nova sem drops: %s" % [_lying()])
	_expect(not "Chão quase cheio" in main.info.text, "o aviso some: %s" % main.info.text)
	_tap(KEY_F9)
	await _frames(2)
	await _sync()
	await _frames(20)
	_expect(_lying() == lying and _drops() == shown, "carregar devolve o chão: %s" % [_lying()])
	_same_ground("carregado")

	var costs := []
	for i in 40:
		var from := Time.get_ticks_usec()
		main._draw_drops()
		costs.append((Time.get_ticks_usec() - from) / 1000.0)
	costs.sort()
	var frames := []
	var last := Time.get_ticks_usec()
	for i in 240:
		await get_tree().process_frame
		var now := Time.get_ticks_usec()
		frames.append((now - last) / 1000.0)
		last = now
	frames.sort()
	combat_extra["crowd"] = {"drops": int(_lying()["total"]), "drawn": _drops().size(), "redrawMsMedian": costs[20], "redrawMsMax": costs[-1],
		"frameMsMedian": frames[120], "frameMsP95": frames[228], "nodes": Performance.get_monitor(Performance.OBJECT_NODE_COUNT),
		"staticMemoryMiB": Performance.get_monitor(Performance.MEMORY_STATIC) / 1048576.0}
	print("world crowd: ", JSON.stringify(combat_extra["crowd"]))
	await _shoot("world-2-chao-cheio")
	_expect(main.uncertain.is_empty() and main.bridge.ready() and main.predictor.divergences == 0, "Core disponível e previsão sem divergência")
	combat_extra["loot"] = main.loot_stats
	combat_extra["ticks"] = int(main.state["tick"])
