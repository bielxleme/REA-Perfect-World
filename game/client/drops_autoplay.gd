extends "res://loot_autoplay.gd"
# Verificação do LOTE-048-B-R1 no cliente. Os ticks são chamados aqui (main.manual), sem relógio.
#
# --suite drops (cenário padrão da região, 0.10.0; requer --saves vazio): HUD da coleta automática; clique que vai até o item,
#   cancelado por X e por movimento; V com aviso; coleta no mesmo tick da queda com animação; drops sem prazo; salvar, carregar e
#   mensagens de recusa do F5 e do F7. Com --shots <pasta> e janela, grava imagens para conferência humana.

const AWAY := Vector2(34.5, 42)    # longe o bastante do que o slime-b deixa

func _suite(suite: String) -> void:
	match suite:
		"drops":
			await _permanent_drops()
		"drops-crowd":
			await _full_ground()
		_:
			await super(suite)

# O chão no teto (cenário drops-crowd-scenario.json, de tools/test_drops.py): o desenho segue a lista, só os nomes mais
# próximos aparecem, e o custo de redesenhar e de um quadro fica registrado.
func _full_ground() -> void:   # não "_crowd": a suíte creatures, herdada, já tem um
	main.get_tree().root.size = Vector2i(1152, 648)
	await _until(_idle)
	await _sync()
	await _frames(3)
	main.yaw = 0.0
	await _item_ready()
	await _strike(KEY_F)
	for i in 60:
		if _drops().size() >= 256:
			break
		await _wait_for(func() -> bool: return main.entity("slime-b")["alive"], 120)
		await _fell("slime-b")
	_expect(_drops().size() == 256, "chão no teto: %d" % _drops().size())
	_same_ground("chão cheio")
	await _frames(90)
	var named: int = main.ground.values().filter(func(v): return v["label"].visible).size()
	_expect(named > 0 and named <= main.NAMED_LIMIT and main.ground.values().all(func(v): return not v["label"].visible or v["label"].offset.y < main.NAME_STEP * main.NAME_STACK),
		"só alguns têm nome, sem coluna sem fim: %d" % named)
	_expect("chão: 256/256" in main.info.text, "o HUD avisa: " + main.info.text)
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
	combat_extra["crowd"] = {"drops": _drops().size(), "redrawMsMedian": costs[20], "redrawMsMax": costs[-1],
		"frameMsMedian": frames[120], "frameMsP95": frames[228], "nodes": Performance.get_monitor(Performance.OBJECT_NODE_COUNT),
		"staticMemoryMiB": Performance.get_monitor(Performance.MEMORY_STATIC) / 1048576.0}
	print("drops crowd: ", JSON.stringify(combat_extra["crowd"]))
	await _shoot("drops-3-chao-cheio")
	_expect(main.uncertain.is_empty() and main.bridge.ready() and main.predictor.divergences == 0, "Core disponível e previsão sem divergência")

func _fetching() -> Variant:
	return _hero()["fighter"]["fetch"]

func _said(part: String) -> bool:
	return part in "\n".join(main.messages)

func _step_back() -> void:
	await _go(AWAY)
	await _stop()
	await _settled_tick()
	await _frames(20)   # a câmera alcança o personagem

func _permanent_drops() -> void:
	main.get_tree().root.size = Vector2i(1152, 648)
	await _until(_idle)
	await _sync()
	await _frames(3)
	main.yaw = 0.0
	var panel: Control = main.inventory_panel
	var fx: Node3D = main.loot_fx
	_expect(main.bridge.version == "0.10.0" and main.slot == "drops" and main.legacy_slot == "loot", "contrato %s, slot %s, migra de %s" % [main.bridge.version, main.slot, main.legacy_slot])
	_expect("clique busca o item" in main._help_text() and "V automática" in main._help_text(), "ajuda: " + main._help_text())
	_expect("Coleta automática (V): DESATIVADA" in main.info.text, "HUD: " + main.info.text)
	_expect(int(main.loot_rules["lifetime"]) == 0, "drops sem prazo: %s" % [main.loot_rules])

	# F7 sem nada salvo: tenta o "loot", depois o "items", e explica.
	_tap(KEY_F7)
	await _frames(2)
	await _sync()
	await _frames(2)
	await _sync()
	_expect(_said("F7 tenta o save \"items\"") and _said("não há save em \"items\""), "F7 sem save: %s" % [main.messages])

	for i in 2:   # lâmina e colete
		await _item_ready()
		await _strike(KEY_F)
	await _go(Vector2(30, 41))
	await _go(Vector2(38, 42))
	var pops: int = fx.stats["pops"]
	await _fell("slime-b")
	_expect(not _drop(null).is_empty() and not _drop("slime-gel").is_empty() and _drops().all(func(d): return int(d["until"]) == 0),
		"recompensa sem prazo no chão: %s" % [_drops()])
	_expect(fx.stats["pops"] > pops, "a queda é apresentada: %s" % [fx.stats])
	_same_ground("ao cair")

	# Clique longe: o Core leva o personagem até o item.
	await _step_back()
	var coins := _drop(null)
	_expect(_out_of_reach(coins), "o Ouro está fora do alcance")
	var flights: int = fx.stats["flights"]
	var start := _spot(_hero())
	await _click_drop(coins)
	_expect(_fetching() != null and "Indo coletar" in main.info.text, "indo coletar: %s | %s" % [_hero()["fighter"], main.info.text])
	await _shoot("drops-1-indo")
	_expect(await _wait_for(func() -> bool: return _drop(null).is_empty(), 300), "o Ouro não foi coletado")
	await _sync()
	await _frames(2)
	_expect(_hero()["gold"] == str(int(coins["quantity"])) and _fetching() == null, "coletado uma vez: %s" % _hero()["gold"])
	_expect(_spot(_hero()).distance_to(_spot(coins)) < start.distance_to(_spot(coins)), "o personagem se aproximou")
	_expect(fx.stats["flights"] > flights, "o item voou até o personagem: %s" % [fx.stats])
	_same_ground("depois de buscar")

	# Desistir: X e movimento manual.
	await _step_back()
	var gel := _drop("slime-gel")
	var owned := _owned("slime-gel")
	_expect(_out_of_reach(gel), "o material está fora do alcance")
	await _click_drop(gel)
	_expect(_fetching() != null, "indo coletar o material")
	await _strike(KEY_X)
	_expect(_fetching() == null and not _drop("slime-gel").is_empty() and _said("Coleta interrompida: cancelada"), "X cancela: %s" % [main.messages])
	await _click_drop(gel)
	await _hold([KEY_A], 4)
	await _stop()
	_expect(_fetching() == null and not _drop("slime-gel").is_empty() and _owned("slime-gel") == owned, "andar cancela: %s" % [_hero()["fighter"]])
	await _step_back()
	await _click_drop(gel)
	_expect(await _wait_for(func() -> bool: return _drop("slime-gel").is_empty(), 300), "o material não foi coletado")
	await _sync()
	_expect(_owned("slime-gel") == owned + int(gel["quantity"]), "material no inventário: %d" % _owned("slime-gel"))

	# V: estado no HUD, aviso e caixa do inventário.
	await _strike(KEY_V)
	await _frames(2)
	_expect(_hero()["autoCollect"] and "Coleta automática (V): ATIVADA" in main.info.text and _said("Coleta automática ATIVADA"), "V liga: %s" % main.info.text)
	await _strike(KEY_I)
	_expect(panel.auto.button_pressed, "a caixa acompanha")
	await _strike(KEY_I)
	await _strike(KEY_V)
	await _frames(2)
	_expect(not _hero()["autoCollect"] and "(V): DESATIVADA" in main.info.text and _said("Coleta automática DESATIVADA"), "V desliga")
	await _strike(KEY_V)

	# Queda e coleta no mesmo tick: ainda dá para ver.
	await _go(Vector2(35, 42))
	await _stop()
	_expect(await _wait_for(func() -> bool: return main.entity("slime-b")["alive"], 900), "o slime não ressurgiu")
	await _sync()
	await _go(Vector2(38, 42))
	var hovered: int = fx.stats["hovered"]
	var taken: int = main.loot_stats["collected"]
	await _fell("slime-b")
	await _shoot("drops-2-recolhendo")
	_expect(main.loot_stats["collected"] > taken and fx.stats["hovered"] > hovered, "coleta imediata com animação: %s, %s" % [main.loot_stats, fx.stats])
	_expect(await _until(func() -> bool: return fx.get_child_count() == 0, 5000), "as animações terminam: %d" % fx.get_child_count())
	_same_ground("sem itens fantasmas")

	# Sem a automática, o que cai fica: salvar, carregar e as recusas explicadas.
	await _strike(KEY_V)
	await _go(Vector2(35, 42))
	await _stop()
	_expect(await _wait_for(func() -> bool: return main.entity("slime-b")["alive"], 900), "o slime não ressurgiu de novo")
	await _sync()
	await _go(Vector2(38, 42))
	await _fell("slime-b")
	_expect(not _drops().is_empty(), "há drops para guardar")
	var lying := _drops().duplicate(true)
	_tap(KEY_F5)
	await _frames(2)
	await _sync()
	_tap(KEY_F2)
	await _frames(2)
	await _sync()
	await _frames(3)
	_expect(_drops().is_empty() and main.ground.is_empty() and fx.get_child_count() == 0, "sessão nova sem drops")
	_tap(KEY_F5)
	await _frames(2)
	await _sync()
	_expect(_said("Shift+F5 substitui"), "F5 sobre save não carregado: %s" % [main.messages])
	_tap(KEY_F9)
	await _frames(2)
	await _sync()
	await _frames(20)
	_expect(_drops() == lying, "carregar devolve o chão: %s" % [_drops()])
	_same_ground("carregado")
	main._asking = "migrate"
	_expect("nunca sobrescreve" in main._save_refusal("SAVE_CONFLICT"), "F7 com destino ocupado: " + main._save_refusal("SAVE_CONFLICT"))
	_expect(main.uncertain.is_empty() and main.bridge.ready() and main.predictor.divergences == 0, "Core disponível e previsão sem divergência")
	combat_extra["loot"] = main.loot_stats
	combat_extra["fx"] = fx.stats
	combat_extra["ticks"] = int(main.state["tick"])
