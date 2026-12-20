extends "res://items_autoplay.gd"
# Verificação das recompensas no cliente (LOTE-048-B). Os ticks são chamados aqui (main.manual), sem relógio.
#
# --suite loot (cenário padrão da região, 0.9.0; requer --saves): drops no chão iguais aos do Core, com nome e cor; clique coleta
#   um, Z os próximos, V e a caixa do inventário ligam a coleta automática; Ouro no inventário; salvar e carregar; recusas com
#   aviso. Com --shots <pasta> e janela, grava imagens para conferência humana.

func _suite(suite: String) -> void:
	match suite:
		"loot":
			await _loot()
		_:
			await super(suite)

func _drops() -> Array:
	return main.state["drops"]

func _drop(item: Variant) -> Dictionary:
	for drop in _drops():
		if drop["item"] == item:
			return drop
	return {}

func _owned(item: String) -> int:
	var total := 0
	for piece in _stock()["items"]:
		if piece["item"] == item:
			total += int(piece["quantity"])
	return total

func _spot(drop: Dictionary) -> Vector2:
	return Vector2(float(drop["x"]), float(drop["y"])) / 1000000.0

func _out_of_reach(drop: Dictionary) -> bool:
	var hero := _hero()
	var gap := Vector3(float(hero["x"]) - float(drop["x"]), float(hero["y"]) - float(drop["y"]), float(hero["z"]) - float(drop["z"]))
	return gap.length() > float(main.loot_rules["range"])

func _reach(drop: Dictionary) -> void:
	if _out_of_reach(drop):
		await _go(_spot(drop))
		await _stop()
	await _settled_tick()
	await _frames(20)   # a câmera alcança o personagem

# O desenho é a lista do Core: um nó por drop, no lugar dele, com o nome do que é.
func _same_ground(label: String) -> void:
	var ok: bool = main.ground.size() == _drops().size()
	for drop in _drops():
		var view: Dictionary = main.ground.get(drop["id"], {})
		ok = ok and not view.is_empty() and view["label"].text == main._drop_text(drop)
		ok = ok and Vector2(view["node"].position.x, view["node"].position.z).distance_to(_spot(drop)) < 0.01
	_expect(ok, "%s: o chão desenhado é o do Core (%d x %d)" % [label, main.ground.size(), _drops().size()])

func _click_drop(drop: Dictionary) -> void:
	var at: Vector2 = main.camera.unproject_position(main.ground[drop["id"]]["node"].position)
	for pressed in [true, false]:
		var event := InputEventMouseButton.new()
		event.button_index = MOUSE_BUTTON_LEFT
		event.pressed = pressed
		event.position = at
		event.global_position = at
		main.get_viewport().push_input(event, true)
	await _frames(1)
	await _settled_tick()

func _strike(key: Key) -> void:
	_tap(key)
	await _frames(1)
	await _settled_tick()

func _refused(code: String, label: String) -> void:
	_expect(not main.rejections.is_empty() and main.rejections[-1] == code, "%s: %s" % [label, main.rejections.slice(-2)])
	_expect(main.CODE_NAMES[code] in main.inventory_panel.notice.text, "%s: aviso: %s" % [label, main.inventory_panel.notice.text])

func _fell(id: String) -> void:
	await _ready_again()
	main.command("target", {"target": id})
	await _ticks(2)
	await _sync()
	main.command("attack")
	_expect(await _wait_for(func() -> bool: return not main.entity(id)["alive"], 2400), "%s não caiu" % id)
	await _sync()
	await _frames(2)

func _loot() -> void:
	main.get_tree().root.size = Vector2i(1152, 648)
	await _until(_idle)
	await _sync()
	await _frames(3)
	main.yaw = 0.0
	var panel: Control = main.inventory_panel
	_expect(main.bridge.version == "0.9.0" and main.slot == "loot" and main.legacy_slot == "items", "contrato %s, slot %s, migra de %s" % [main.bridge.version, main.slot, main.legacy_slot])
	_expect("Z coleta" in main._help_text() and "V coleta automática" in main._help_text() and "I inventário" in main._help_text(), "ajuda: " + main._help_text())
	_expect(_drops().is_empty() and main.ground.is_empty() and _hero()["gold"] == "0" and not _hero()["autoCollect"], "começa sem drops, sem Ouro e sem coleta automática")
	await _strike(KEY_I)
	_expect(panel.visible and panel.wallet.visible and panel.wallet.text == "Ouro: 0" and panel.auto.visible and not panel.auto.button_pressed, "saldo no inventário: " + panel.wallet.text)
	var screen: Rect2 = main.get_viewport().get_visible_rect()
	_expect(screen.encloses(panel.get_global_rect()), "o painel cabe na tela: %s em %s" % [panel.get_global_rect(), screen])
	await _strike(KEY_Z)
	_refused("NOTHING_TO_COLLECT", "Z sem nada no chão")
	await _strike(KEY_I)
	for i in 2:   # lâmina e colete
		await _item_ready()
		await _strike(KEY_F)
	_expect(_stock()["items"].filter(func(i): return i["slot"] != null).size() == 2, "equipado para a luta")

	await _go(Vector2(30, 41))
	await _go(Vector2(38, 42))
	await _fell("slime-b")
	_expect(not _drop(null).is_empty() and not _drop("slime-gel").is_empty(), "recompensa garantida: %s" % [_drops()])
	_same_ground("ao cair")
	_expect(main.ground[_drop(null)["id"]]["label"].modulate != main.ground[_drop("slime-gel")["id"]]["label"].modulate, "Ouro e item com cores diferentes")
	_expect(main.ground[_drop(null)["id"]]["label"].offset != main.ground[_drop("slime-gel")["id"]]["label"].offset, "nomes vizinhos empilhados, sem sobreposição")
	_expect(main.loot_stats["dropped"] == _drops().size(), "evento de queda: %s" % [main.loot_stats])
	var gold := int(_drop(null)["quantity"])
	await _reach(_drop(null))
	await _shoot("loot-1-no-chao")
	var lying := _drops().duplicate(true)
	_tap(KEY_F5)
	await _frames(2)
	await _sync()

	# Clique num drop: só ele.
	await _click_drop(_drop(null))
	_expect(_hero()["gold"] == str(gold) and _drop(null).is_empty(), "o clique coletou o Ouro: %s, %s" % [_hero()["gold"], main.rejections.slice(-2)])
	_same_ground("depois do clique")
	await _strike(KEY_I)
	_expect(panel.wallet.text == "Ouro: %d" % gold, "saldo: " + panel.wallet.text)
	await _strike(KEY_I)

	# Salvar e carregar: o que foi coletado depois do save volta ao chão, sem Ouro a mais.
	_tap(KEY_F9)
	await _frames(2)
	await _sync()
	await _frames(20)
	_expect(_drops() == lying and _hero()["gold"] == "0", "carregar devolve o chão e o saldo: %s, %s" % [_drops(), _hero()["gold"]])
	_same_ground("carregado")
	await _click_drop(_drop(null))
	_expect(_hero()["gold"] == str(gold), "coletou de novo, uma vez só: " + _hero()["gold"])

	# Z: o que está perto.
	var gel := _drop("slime-gel")
	var owned := _owned("slime-gel")
	await _reach(gel)
	await _strike(KEY_Z)
	_expect(_owned("slime-gel") == owned + int(gel["quantity"]) and _drop("slime-gel").is_empty(), "Z coletou o gel: %d" % _owned("slime-gel"))
	_same_ground("depois do Z")

	# Coleta automática, por tecla e pela caixa do inventário.
	await _strike(KEY_V)
	_expect(_hero()["autoCollect"], "V liga")
	await _strike(KEY_I)
	_expect(panel.auto.button_pressed, "a caixa acompanha")
	await _hit(panel.auto)
	await _settled_tick()
	_expect(not _hero()["autoCollect"], "a caixa desliga")
	await _hit(panel.auto)
	await _settled_tick()
	_expect(_hero()["autoCollect"], "a caixa liga")
	await _shoot("loot-2-inventario")
	await _strike(KEY_I)

	await _go(Vector2(35, 42))
	await _stop()
	_expect(await _wait_for(func() -> bool: return main.entity("slime-b")["alive"], 900), "o slime não ressurgiu")
	await _sync()
	var balance := int(_hero()["gold"])
	var taken: int = main.loot_stats["collected"]
	await _go(Vector2(38, 42))
	await _fell("slime-b")
	for drop in _drops().duplicate(true):
		if drop["source"] == "slime-b" and not _drops().filter(func(d): return d["id"] == drop["id"]).is_empty():
			await _go(_spot(drop))
	await _stop()
	await _frames(2)
	_expect(_drops().filter(func(d): return d["source"] == "slime-b").is_empty() and int(_hero()["gold"]) > balance and main.loot_stats["collected"] > taken,
		"a coleta automática recolheu: %s, Ouro %s" % [_drops(), _hero()["gold"]])
	_same_ground("no fim")
	_expect(main.uncertain.is_empty() and main.bridge.ready() and main.predictor.divergences == 0, "Core disponível e previsão sem divergência")
	combat_extra["loot"] = main.loot_stats
	combat_extra["ticks"] = int(main.state["tick"])
