extends "res://abilities_autoplay.gd"
# Verificação do inventário no cliente (LOTE-048-A). Os ticks são chamados aqui (main.manual), sem relógio.
#
# --suite items (cenário padrão da região, 0.8.0; requer --saves): tecla I, espaços e quantidades iguais aos do Core, seleção e
#   descrição, equipar/substituir/tirar/usar pelo mouse, mover, juntar e dividir, recusas com aviso e sem mudança, atributos
#   na tela, F/G/C, barra de habilidades e controles preservados, salvar e carregar, painel trocável.
# Com --shots <pasta> e janela, grava imagens do painel para conferência humana.

func _suite(suite: String) -> void:
	match suite:
		"items":
			await _items()
		_:
			await super(suite)

func _stock() -> Dictionary:
	return _hero()["inventory"]

func _holding(uid: String) -> Dictionary:
	return main.inventory_panel._piece(uid)

func _hit(button: Control, double := false) -> void:
	var at := button.get_global_rect().get_center()
	for pressed in [true, false]:
		var event := InputEventMouseButton.new()
		event.button_index = MOUSE_BUTTON_LEFT
		event.pressed = pressed
		event.double_click = double and pressed
		event.position = at
		event.global_position = at
		main.get_viewport().push_input(event, true)
	await _frames(1)

func _space(index: int) -> Button:
	return main.inventory_panel.spaces[index]

func _settled_tick() -> void:
	await _ticks(2)
	await _sync()
	await _frames(1)

# O intervalo entre equipar, tirar e usar.
func _item_ready() -> void:
	await _wait_for(func() -> bool: return int(main.state["tick"]) >= int(_stock()["readyAt"]) and _stage(main.hero_id) != "windup", 400)
	await _sync()
	await _frames(1)

# Cada espaço desenhado é o do Core: o item, a quantidade e os vazios.
func _same_as_core(label: String) -> void:
	var panel: Control = main.inventory_panel
	var ok: bool = panel.spaces.size() == int(_stock()["capacity"])
	var seen := 0
	for index in panel.spaces.size():
		var item: Dictionary = panel._at("space", index)
		var text: String = panel.spaces[index].get_node("Text").text
		ok = ok and text == ("" if item.is_empty() or int(item["quantity"]) == 1 else "×%d" % int(item["quantity"]))
		ok = ok and panel._shown[panel.spaces[index]].get("uid") == item.get("uid")
		seen += 0 if item.is_empty() else 1
	for slot in panel.gear:
		var worn: Dictionary = panel._at("slot", slot)
		ok = ok and panel._shown[panel.gear[slot]].get("uid") == worn.get("uid")
		seen += 0 if worn.is_empty() else 1
	_expect(ok and seen == _stock()["items"].size(), "%s: o painel mostra o inventário do Core" % label)

func _refusal(code: String, label: String) -> void:
	var before := JSON.stringify(_stock()["items"])
	var count: int = main.rejections.size()
	await _settled_tick()
	_expect(main.rejections.size() == count + 1 and main.rejections[-1] == code, "%s: %s" % [label, main.rejections.slice(count)])
	_expect(JSON.stringify(_stock()["items"]) == before, "%s: nada mudou" % label)
	_expect(main.CODE_NAMES[code] in main.inventory_panel.notice.text and main.inventory_panel.notice.modulate == main.inventory_panel.BAD,
		"%s: aviso no painel: %s" % [label, main.inventory_panel.notice.text])

func _shoot(name: String) -> void:
	if main.options.has("shots") and DisplayServer.get_name() != "headless":
		await _frames(3)
		await RenderingServer.frame_post_draw
		main.get_viewport().get_texture().get_image().save_png(str(main.options["shots"]).path_join(name + ".png"))

func _items() -> void:
	main.get_tree().root.size = Vector2i(1152, 648)
	await _until(_idle)
	await _sync()
	await _frames(3)
	main.yaw = 0.0
	var panel: Control = main.inventory_panel
	_expect(main.bridge.version == "0.8.0" and main.slot == "items" and main.legacy_slot == "abilities", "contrato %s, slot %s, migra de %s" % [main.bridge.version, main.slot, main.legacy_slot])
	_expect("I inventário" in main._help_text() and "1-7" in main._help_text() and "cancela" in main._help_text(), "ajuda: " + main._help_text())
	_expect(not panel.visible, "começa fechado")
	_tap(KEY_I)
	await _frames(2)
	_expect(panel.visible, "I abre")
	_same_as_core("ao abrir")
	var screen: Rect2 = main.get_viewport().get_visible_rect()
	var box: Rect2 = panel.get_global_rect()
	_expect(screen.encloses(box), "o painel cabe na tela: %s em %s" % [box, screen])
	_expect(not box.intersects(main.ability_bar._row.get_global_rect()), "e não cobre a barra de habilidades: %s x %s" % [box, main.ability_bar._row.get_global_rect()])
	_expect(not box.intersects(main.bars["health"]["bar"].get_global_rect()), "nem as barras de vida e energia")
	_expect(not box.has_point(main.camera.unproject_position(main.views[main.hero_id]["node"].position + Vector3(0, 1, 0))), "nem o personagem")
	await _wear()
	await _arrange()
	await _consume()
	await _keys_still_work()
	await _item_save()
	await _swap_panel()
	_expect(main.uncertain.is_empty() and main.bridge.ready() and main.predictor.divergences == 0, "Core disponível e previsão sem divergência")
	combat_extra["items"] = main.item_stats
	combat_extra["ticks"] = int(main.state["tick"])

func _wear() -> void:
	var panel: Control = main.inventory_panel
	await _hit(_space(0))
	_expect(panel.chosen == "hero:1" and "Lâmina Curta" in panel.detail.text and "+6 Ataque" in panel.detail.text and panel.act.text == "Equipar", "seleção e descrição: " + panel.detail.text)
	var attack := int(_hero()["attack"])
	await _hit(panel.act)
	await _settled_tick()
	_expect(_holding("hero:1")["slot"] == "weapon" and int(_hero()["attack"]) == attack + 8, "equipou pelo botão: ataque %d" % int(_hero()["attack"]))
	_expect("Ataque %d" % (attack + 8) in panel.sheet.text and "Força 6 (+1)" in panel.sheet.text, "atributos na tela: " + panel.sheet.text)
	_expect("Lâmina Curta" in main.info.text and panel.act.text == "Tirar", "HUD: " + main.info.text)
	_same_as_core("equipado")
	await _shoot("items-1-equipado")
	await _hit(_space(1))
	await _hit(panel.act)
	await _refusal("NOT_READY", "cedo demais")
	await _item_ready()
	await _hit(_space(1), true)   # clique duplo
	await _settled_tick()
	_expect(_holding("hero:2")["slot"] == "armor" and int(_hero()["health"]) == int(_hero()["maxHealth"]) - 20, "clique duplo equipa; o máximo maior não cura")
	await _item_ready()
	await _hit(_space(4))
	_expect("Requer nível 3 (você tem 1)" in panel.detail.text, "requisito: " + panel.detail.text)
	await _hit(panel.act)
	await _refusal("LEVEL_TOO_LOW", "nível")
	await _shoot("items-2-recusa")
	await _hit(_space(3))   # o cajado substitui a lâmina, que fica no espaço dele
	await _hit(panel.act)
	await _settled_tick()
	_expect(_holding("hero:4")["slot"] == "weapon" and int(_holding("hero:1")["space"]) == 3, "substituição")
	await _item_ready()
	await _hit(_space(3))
	await _hit(panel.move)
	await _hit(panel.gear["armor"])   # mover para um lugar de equipamento é equipar ali
	await _refusal("WRONG_SLOT", "lugar incompatível")
	await _item_ready()
	await _hit(panel.gear["weapon"], true)
	await _settled_tick()
	_expect(_holding("hero:4")["slot"] == null and int(_hero()["attack"]) == attack, "tirou, e o bônus saiu")
	_same_as_core("depois de tirar")

func _arrange() -> void:
	var panel: Control = main.inventory_panel
	await _hit(_space(8))
	_expect(panel.split.text == "Dividir 6" and panel.act.disabled, "material não se usa; metade sugerida: " + panel.split.text)
	await _hit(panel.less)
	await _hit(panel.split)
	await _hit(_space(1))   # vazio desde que o colete foi vestido
	await _settled_tick()
	var part: Dictionary = panel._at("space", 1)
	_expect(part.get("uid") == "hero:10" and int(part["quantity"]) == 5 and int(_holding("hero:9")["quantity"]) == 7, "dividiu 5: %s" % [part])
	await _hit(_space(8))
	await _hit(panel.split)
	await _hit(_space(5))
	await _refusal("SPACE_OCCUPIED", "dividir sobre outro")
	await _hit(_space(1))
	await _hit(panel.move)
	await _hit(_space(8))
	await _settled_tick()
	_expect(_holding("hero:10").is_empty() and int(_holding("hero:9")["quantity"]) == 12, "juntou de volta")
	await _hit(_space(8))
	await _hit(panel.move)
	await _hit(_space(19))
	await _settled_tick()
	_expect(int(_holding("hero:9")["space"]) == 19, "moveu para o último espaço")
	await _hit(_space(6))
	await _hit(panel.move)
	await _hit(_space(5))
	await _settled_tick()
	_expect(int(_holding("hero:6")["quantity"]) == 9 and _holding("hero:7").is_empty(), "nove tônicos numa pilha")
	_same_as_core("arrumado")

func _consume() -> void:
	var panel: Control = main.inventory_panel
	await _item_ready()
	await _hit(_space(1))
	_expect(panel.chosen.is_empty() and panel.detail.text == "Nada selecionado." and panel.act.disabled, "espaço vazio não faz nada")
	await _hit(_space(5))
	_expect(panel.act.text == "Usar" and "Recupera 40 de vida" in panel.detail.text, "descrição do tônico: " + panel.detail.text)
	var health := int(_hero()["health"])
	await _hit(panel.act)
	await _settled_tick()
	_expect(int(_hero()["health"]) == health + 20 and int(_holding("hero:6")["quantity"]) == 8, "usou um: vida %d" % int(_hero()["health"]))
	_expect(_played("tonic") == 1, "e foi desenhado")
	await _item_ready()
	await _hit(panel.act)
	await _refusal("NO_EFFECT", "vida e energia cheias")
	var attack := int(_hero()["attack"])
	await _hit(_space(7), true)
	await _settled_tick()
	_expect(int(_hero()["attack"]) == int((attack * 140 + 50) / 100.0), "a fúria aumenta o ataque: %d" % int(_hero()["attack"]))
	_expect("Poção de Fúria" in main.ability_bar.effects.text and main.views[main.hero_id]["auras"].has("fury-draught"), "efeito na tela: " + main.ability_bar.effects.text)
	await _shoot("items-3-consumivel")

func _keys_still_work() -> void:
	var panel: Control = main.inventory_panel
	# Com o painel aberto: andar, saltar, habilidade e seleção de alvo continuam; a barra de espaço não aciona botão.
	var start := _at(_hero())
	_key(KEY_D, true)
	await _frames(1)
	await _ticks(10)
	_key(KEY_D, false)
	await _stop()
	_expect(_at(_hero()).distance_to(start) > 0.5, "anda com o painel aberto")
	var before := JSON.stringify(_stock()["items"])
	_tap(KEY_SPACE)
	await _frames(1)
	await _settled_tick()
	_expect(main.rejections[-1] == "NO_TARGET" and JSON.stringify(_stock()["items"]) == before, "espaço é o golpe, não um botão")
	await _use("fortify")
	_expect(panel.visible, "a habilidade não fecha o painel")
	_tap(KEY_I)
	await _frames(1)
	_expect(not panel.visible, "I fecha")
	await _item_ready()
	_tap(KEY_F)
	await _frames(1)
	await _settled_tick()
	_expect(panel._hero["id"] == main.hero_id and main.item_stats["equipped"] == 4, "F equipa: %s" % [main.item_stats])
	await _item_ready()
	_tap(KEY_G)
	await _frames(1)
	await _settled_tick()
	_expect(_stock()["items"].all(func(i): return i["slot"] != "weapon"), "G tira a arma")
	_tap(KEY_I)
	await _frames(1)
	_tap(KEY_ESCAPE)
	await _frames(1)
	_expect(not panel.visible, "Esc fecha só o painel")
	_tap(KEY_I)
	await _frames(1)
	_same_as_core("reaberto")

func _item_save() -> void:
	await _ready_again()
	main.last_error = ""
	_tap(KEY_F5)
	await _frames(2)
	await _sync()
	_expect(main.last_error.is_empty(), "salvar: " + main.last_error)
	var saved := _core()
	await _item_ready()
	await _hit(_space(19))
	await _hit(main.inventory_panel.split)
	await _hit(_space(18))
	await _settled_tick()
	_expect(_core() != saved and not main.inventory_panel._at("space", 18).is_empty(), "mudou depois de salvar")
	_tap(KEY_F9)
	await _frames(2)
	await _sync()
	_expect(_core() == saved, "carregar devolve identidades, quantidades, lugares e atributos")
	await _frames(1)
	_same_as_core("carregado")

# Os ícones são só aparência: sem eles, o painel continua mostrando o mesmo.
func _swap_panel() -> void:
	var before := _core()
	main.inventory_panel.looks = {}
	for index in main.inventory_panel.spaces.size():
		main.inventory_panel.spaces[index].get_node("Icon").queue_redraw()
	await _frames(2)
	_same_as_core("sem ícones")
	_expect(_core() == before, "trocar o visual não muda o Core")
