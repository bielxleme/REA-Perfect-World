extends "res://merchant_autoplay.gd"
# Verificação do LOTE054 no cliente (fundação de interface: tema, janelas e entrada). Os ticks são chamados aqui (main.manual), sem relógio.
# Os eventos de mouse e teclado passam pelo viewport, como os de quem joga.
#
# --suite ui-foundation (cenário padrão da região, 0.15.0; requer --saves): contraste e caracteres do tema; arrastar, fechar e reabrir;
#   limites e volta em cinco resoluções e com a interface ampliada; restaurar; foco, ordem e Esc; nada da interface chega ao mundo; campo
#   de texto, confirmação modal, teclas e arraste que não ficam presos; preços, abas e indisponíveis da loja; a sessão nova mantém o lugar.
#   Com --shots <pasta> e janela, grava imagens para conferência humana.

const LETTERS := "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789áâãàéêíóôõúüçÁÂÃÀÉÊÍÓÔÕÚÜÇ.,;:!?()'\"-–—…%+×−·/"

var ui_extra := {}

func _extra() -> Dictionary:
	var base := super()
	base["ui"] = ui_extra
	return base

func _suite(suite: String) -> void:
	match suite:
		"ui-foundation":
			await _ui()
		_:
			await super(suite)

func _pointer(at: Vector2, button := MOUSE_BUTTON_LEFT, pressed := true, double := false) -> void:
	var event := InputEventMouseButton.new()
	event.button_index = button
	event.pressed = pressed
	event.double_click = double
	event.position = at
	event.global_position = at
	main.get_viewport().push_input(event, true)

func _slide(from: Vector2, to: Vector2, mask := MOUSE_BUTTON_MASK_LEFT) -> void:
	var event := InputEventMouseMotion.new()
	event.position = to
	event.global_position = to
	event.relative = to - from
	event.button_mask = mask
	main.get_viewport().push_input(event, true)

func _type(key: Key, letter := "", pressed := true) -> void:
	var event := InputEventKey.new()
	event.keycode = key
	event.pressed = pressed
	event.unicode = letter.unicode_at(0) if letter != "" else 0
	main.get_viewport().push_input(event, true)

func _bar_of(window: Control) -> Vector2:
	return window.title_label.get_global_rect().get_center()

func _drag(window: Control, by: Vector2) -> void:
	var from := _bar_of(window)
	_pointer(from)
	for part in 4:
		_slide(from + by * part / 4.0, from + by * (part + 1) / 4.0)
		await _frames(1)
	_pointer(from + by, MOUSE_BUTTON_LEFT, false)
	await _frames(2)

func _resize(size: Vector2i) -> void:
	main.get_tree().root.size = size
	await _frames(4)

func _contained(label: String) -> void:
	var screen: Rect2 = main.get_viewport().get_visible_rect()
	for id: String in main.windows.windows:
		var window: Control = main.windows.windows[id]
		if window.visible:
			_expect(screen.encloses(window.get_global_rect()), "%s: %s dentro da tela (%s em %s)" % [label, id, window.get_global_rect(), screen])

# O que a interface não pode mudar sozinha: pedidos, câmera, teclas, alvo e posição.
func _world_mark() -> String:
	return JSON.stringify([main.asked, main.yaw, main.zoom, main.rotating, main.held.size(), _hero()["target"], _hero()["x"], _hero()["y"], main.ability_stats["pressed"]])

func _ui() -> void:
	# Com janela real, o mouse físico de quem está ao computador entraria no meio dos cliques sintéticos.
	DisplayServer.window_set_flag(DisplayServer.WINDOW_FLAG_MOUSE_PASSTHROUGH, true)
	await _resize(SIZES[0])
	await _until(_idle)
	await _sync()
	await _frames(3)
	main.yaw = 0.0
	_theme_checks()
	await _drag_checks()
	await _key_checks()
	await _modal_checks()
	await _order_checks()
	await _shop_checks()
	await _session_checks()
	_expect(main.uncertain.is_empty() and main.bridge.ready() and main.predictor.divergences == 0, "Core disponível e previsão sem divergência")

func _theme_checks() -> void:
	print("ui: tema")
	var look: Script = main.windows.UiTheme
	var worst := 21.0
	for role: String in look.TEXT_COLORS:
		for surface: String in look.SURFACES:
			var ratio: float = look.contrast(look.TEXT_COLORS[role], look.SURFACES[surface])
			worst = minf(worst, ratio)
			_expect(ratio >= 4.5, "contraste de %s em %s: %.2f" % [role, surface, ratio])
	_expect(look.contrast(look.BACKGROUND, look.TITLE) >= 4.5, "o botão principal é legível")
	_expect(absf(look.contrast(Color.WHITE, Color.BLACK) - 21.0) < 0.01, "a medida de contraste vai a 21")
	ui_extra["worst_contrast"] = snappedf(worst, 0.01)
	for type: String in ["Label", "WindowTitleLabel", "PrimaryButton"]:
		var font: Font = main.windows.root.get_theme_font("font", type)
		var missing := ""
		for letter in LETTERS:
			if not font.has_char(letter.unicode_at(0)):
				missing += letter
		_expect(missing == "", "caracteres PT-BR e EN em %s: faltam '%s'" % [type, missing])

func _drag_checks() -> void:
	print("ui: arraste")
	var panel: Control = main.inventory_panel
	_tap(KEY_I)
	await _frames(3)
	var home := panel.global_position
	_expect(panel.visible and panel.reset_button.disabled, "aberto no lugar padrão")
	await _shoot("ui-1-inventario")
	var mark := _world_mark()
	await _drag(panel, Vector2(-300, 90))
	await _settled_tick()
	_expect(panel.global_position.distance_to(home + Vector2(-300, 90)) < 1.5, "a barra de título arrasta: %s -> %s" % [home, panel.global_position])
	_expect(_world_mark() == mark, "arrastar não pede nada, não gira a câmera e não move o personagem")
	var body_at: Vector2 = panel.sheet.get_global_rect().get_center()
	var placed := panel.global_position
	_pointer(body_at)
	_slide(body_at, body_at + Vector2(80, 40))
	_pointer(body_at + Vector2(80, 40), MOUSE_BUTTON_LEFT, false)
	await _frames(2)
	_expect(panel.global_position == placed, "o corpo da janela não arrasta")
	for way in ["tecla I", "botão fechar"]:
		if way == "tecla I":
			_tap(KEY_I)
		else:
			await _hit(panel.close_button)
		await _frames(2)
		_expect(not panel.visible, "%s fecha" % way)
		_tap(KEY_I)
		await _frames(3)
		_expect(panel.visible and panel.global_position == placed, "%s: reabre onde estava" % way)

	# Muito além de cada canto, em todas as resoluções; na maior outra vez, volta ao lugar escolhido.
	for corner: Vector2 in [Vector2(-5000, -5000), Vector2(5000, 5000), Vector2(5000, -5000), Vector2(-5000, 5000)]:
		await _drag(panel, corner)
		_contained("arrastada para %s" % corner)
	await _resize(SIZES[1])
	await _drag(panel, Vector2(5000, 5000))
	var far := panel.global_position
	for size: Vector2i in SIZES + [Vector2i(640, 360)]:
		await _resize(size)
		_contained("resolução %s" % size)
		_expect(main.get_viewport().get_visible_rect().encloses(panel._header.get_global_rect()), "título ao alcance em %s" % size)
	_expect(panel._area.get_v_scroll_bar().visible, "numa tela muito baixa o conteúdo rola")
	await _resize(SIZES[1])
	_expect(panel.global_position == far, "a tela voltou, a janela também: %s" % panel.global_position)
	await _resize(SIZES[0])
	main.get_tree().root.content_scale_factor = 1.25
	await _frames(4)
	_contained("interface ampliada em 125 %")
	main.get_tree().root.content_scale_factor = 1.0
	main.windows.root.theme = main.windows.UiTheme.build(1.3)
	await _frames(4)
	_contained("texto em 130 %")
	main.windows.root.theme = main.windows.UiTheme.build()
	await _frames(4)

	# Restaurar: pelo botão e pelo clique duplo.
	await _hit(panel.reset_button)
	await _frames(2)
	_expect(panel.global_position == home and panel.reset_button.disabled, "o botão restaura o lugar padrão: %s" % panel.global_position)
	await _drag(panel, Vector2(-200, 60))
	_expect(panel.global_position != home, "saiu do lugar outra vez")
	_pointer(_bar_of(panel), MOUSE_BUTTON_LEFT, true, true)
	_pointer(_bar_of(panel), MOUSE_BUTTON_LEFT, false)
	await _frames(2)
	_expect(panel.global_position == home, "clique duplo no título restaura")

	# Um arraste interrompido não fica preso: fechar no meio, perder o foco da janela do sistema e soltar onde ninguém viu.
	for way in ["fechar", "foco", "soltar"]:
		var from := _bar_of(panel)
		_pointer(from)
		_slide(from, from + Vector2(-20, 0))
		if way == "fechar":
			_tap(KEY_I)
			_tap(KEY_I)
		elif way == "foco":
			main.windows.notification(NOTIFICATION_WM_WINDOW_FOCUS_OUT)
		await _frames(2)
		var stays := panel.global_position
		_slide(from, from + Vector2(-150, 50), MOUSE_BUTTON_MASK_LEFT if way != "soltar" else 0)
		await _frames(2)
		_expect(panel.global_position == stays and not panel.dragging, "arraste interrompido (%s) não continua" % way)
		_pointer(from, MOUSE_BUTTON_LEFT, false)
	main.windows.restore_all()
	await _frames(2)

	# Roda e botão direito sobre a janela não chegam à câmera; fora dela, chegam.
	mark = _world_mark()
	var inside := _bar_of(panel)
	for button: MouseButton in [MOUSE_BUTTON_WHEEL_UP, MOUSE_BUTTON_WHEEL_DOWN, MOUSE_BUTTON_WHEEL_DOWN, MOUSE_BUTTON_RIGHT]:
		for at: Vector2 in [inside, panel.sheet.get_global_rect().get_center(), panel.spaces[0].get_global_rect().get_center()]:
			_pointer(at, button)
			if button == MOUSE_BUTTON_RIGHT:
				_slide(at, at + Vector2(30, 0), MOUSE_BUTTON_MASK_RIGHT)
			_pointer(at, button, false)
	await _settled_tick()
	_expect(_world_mark() == mark, "roda e botão direito na janela não mexem na câmera: %s" % _world_mark())
	var outside := Vector2(panel.global_position.x - 60, 330)
	var zoom: float = main.zoom
	_pointer(outside, MOUSE_BUTTON_WHEEL_UP)
	_expect(main.zoom < zoom, "fora da janela a roda aproxima")
	_pointer(outside, MOUSE_BUTTON_WHEEL_DOWN)
	_pointer(outside, MOUSE_BUTTON_RIGHT)
	_slide(outside, outside + Vector2(20, 0), MOUSE_BUTTON_MASK_RIGHT)
	_expect(main.rotating and main.yaw != 0.0, "fora da janela o botão direito gira")
	_pointer(inside, MOUSE_BUTTON_RIGHT, false)
	_expect(not main.rotating, "soltar sobre a janela encerra o giro")
	main.yaw = 0.0

# Um campo de texto dentro da janela (a fundação o prevê; nenhum painel tem um ainda).
func _key_checks() -> void:
	print("ui: teclado")
	var panel: Control = main.inventory_panel
	var start := _at(_hero())
	_type(KEY_D)
	await _frames(1)
	await _ticks(8)
	_expect(main.held.size() == 1, "com a janela aberta a tecla de movimento vale")
	var field := LineEdit.new()
	panel.body.add_child(field)
	await _frames(2)
	await _hit(field)
	_expect(main.windows.typing(), "o clique põe o campo em edição")
	_type(KEY_D, "", false)
	await _stop()
	_expect(main.held.is_empty() and _at(_hero()).distance_to(start) > 0.3, "soltar a tecla durante a edição para o personagem")
	var mark := _world_mark()
	for letter in "1q r5wv":
		_type(OS.find_keycode_from_string(letter.to_upper()) if letter != " " else KEY_SPACE, letter)
	for key: Key in [KEY_TAB, KEY_F5]:
		if key == KEY_F5:
			_type(key)
	await _settled_tick()
	_expect(field.text == "1q r5wv" and _world_mark() == mark and not main.restart_pending and main.bridge.idle(), "digitar não aciona atalhos: '%s'" % field.text)
	_type(KEY_ESCAPE)
	await _frames(1)
	_expect(not main.windows.typing() and panel.visible, "Esc sai do campo sem fechar a janela")
	await _hit(field)
	_pointer(Vector2(panel.global_position.x - 60, 330))
	_pointer(Vector2(panel.global_position.x - 60, 330), MOUSE_BUTTON_LEFT, false)
	_expect(main.get_viewport().gui_get_focus_owner() == null, "clicar no mundo devolve o teclado ao jogo")
	field.queue_free()
	await _settled_tick()

func _modal_checks() -> void:
	print("ui: confirmação")
	var panel: Control = main.inventory_panel
	_type(KEY_W)
	main.rotating = true
	_tap(KEY_R)
	await _frames(3)
	_expect(main.restart_pending and main.windows.modal_open() and main.windows._shade.visible, "a confirmação cobre as janelas")
	_expect(main.held.is_empty() and not main.rotating, "abrir a confirmação solta movimento e câmera")
	await _shoot("ui-2-confirmacao")
	var mark := _world_mark()
	await _hit(panel.close_button)
	_pointer(Vector2(500, 300), MOUSE_BUTTON_WHEEL_UP)
	_pointer(Vector2(500, 420), MOUSE_BUTTON_RIGHT)
	_pointer(Vector2(500, 420), MOUSE_BUTTON_RIGHT, false)
	for key: Key in [KEY_1, KEY_SPACE, KEY_I, KEY_D, KEY_Z]:
		_type(key)
		_type(key, "", false)
	_type(KEY_W, "", false)
	await _settled_tick()
	_expect(panel.visible and _world_mark() == mark, "nada atrás da confirmação responde ao mouse ou às teclas")
	_contained("confirmação")
	_type(KEY_ESCAPE)
	await _frames(2)
	_expect(not main.restart_pending and not main.windows.modal_open() and not main.windows._shade.visible and panel.visible, "Esc cancela só a confirmação")
	_tap(KEY_R)
	await _frames(3)
	await _hit(main._confirm_restart.close_button)
	await _frames(1)
	_expect(not main.restart_pending and not main._confirm_restart.visible, "o X da confirmação cancela")

func _order_checks() -> void:
	print("ui: foco e ordem")
	var panel: Control = main.inventory_panel
	_tap(KEY_I)
	await _key_once(KEY_F)
	await _key_once(KEY_F)
	await _talk_at(TESSA_SIDE, "tessa")
	var talk: Control = _layer().dialogue
	_expect(talk.title_label.text == "Mercadora Tessa", "o título diz com quem se fala")
	_expect(not talk.get_global_rect().intersects(_layer().tracker.get_global_rect()), "a loja não cobre o rastreador de missões: %s x %s" % [talk.get_global_rect(), _layer().tracker.get_global_rect()])
	await _shoot("ui-3-loja")
	_tap(KEY_I)
	await _frames(3)
	_expect(main.windows.front() == "inventory" and panel.get_index() > talk.get_index(), "a última aberta fica na frente")
	await _drag(talk, Vector2(120, 0))
	_expect(main.windows.front() == "dialogue" and talk.get_index() > panel.get_index(), "clicar numa janela a traz para a frente")
	_expect(talk.theme_type_variation == "ActiveWindow" and panel.theme_type_variation == "", "a moldura mostra a ativa")
	var both: Rect2 = talk.get_global_rect().intersection(panel.get_global_rect())
	_expect(both.has_area(), "as duas se sobrepõem")
	await _shoot("ui-4-sobreposicao")
	var mark := _world_mark()
	var chosen: String = panel.chosen
	await _click_at(both.get_center())
	_expect(main.windows.front() == "dialogue" and panel.chosen == chosen and _world_mark() == mark, "o clique na sobreposição é só da janela da frente")
	_tap(KEY_I)
	_tap(KEY_I)
	await _frames(2)
	_expect(main.windows.front() == "inventory", "reabrir traz para a frente")
	var left := int(main.asked.get("leave", 0))
	await _key_once(KEY_ESCAPE)
	_expect(not panel.visible and talk.visible and int(main.asked.get("leave", 0)) == left, "Esc fecha a da frente e a conversa continua")
	var placed: Vector2 = main.windows.moved["dialogue"]
	await _key_once(KEY_ESCAPE)
	_expect(not talk.visible and int(main.asked["leave"]) == left + 1, "o segundo Esc encerra a conversa")
	await _key_once(KEY_T)
	_expect(talk.visible and talk.position == placed, "a conversa reabre onde foi deixada: %s" % talk.position)
	await _hit(talk.close_button)
	await _settled_tick()
	await _sync()
	_expect(not talk.visible and _lore()["talk"] == null and int(main.asked["leave"]) == left + 2, "o X também encerra pelo Core")
	# O diário não é uma janela do gerenciador, mas o Esc respeita a ordem em que foi aberto.
	for first in [KEY_J, KEY_I]:
		_tap(first)
		_tap(KEY_I if first == KEY_J else KEY_J)
		await _frames(2)
		_tap(KEY_ESCAPE)
		await _frames(1)
		_expect(panel.visible == (first == KEY_I) and _layer().journal.visible == (first == KEY_J), "Esc fecha o último aberto")
		_tap(KEY_ESCAPE)
		await _frames(1)
		_expect(not panel.visible and not _layer().journal.visible, "e depois o outro")
	main.windows.restore_all()

func _shop_checks() -> void:
	print("ui: loja")
	await _key_once(KEY_T)
	var shop := _shop()
	var talk: Control = _layer().dialogue
	_expect(shop.tab_buy.button_pressed and not shop.tab_sell.button_pressed, "a aba aberta é Comprar")
	_expect(shop.total.theme_type_variation == "ErrorLabel" and "Total: 4 Ouro" == shop.total.text, "sem Ouro, o total sai em vermelho: %s" % shop.total.text)
	for row: Button in shop.rows.get_children():
		_expect(row.modulate == Color.WHITE and row.accessibility_name != "", "a mercadoria indisponível não fica apagada: %s" % row.accessibility_name)
		var labels := row.find_children("*", "Label", true, false)
		_expect(labels.size() == 3 and labels[1].text.begins_with("× ") and labels[2].theme_type_variation == "ErrorLabel", "o motivo está escrito, não só na cor")
	await _click_shop(shop.rows.get_child(0), "a linha já escolhida")
	_expect(shop.rows.get_child(0).button_pressed, "clicar na linha escolhida não a desmarca")
	await _click_shop(shop.tab_sell, "aba de venda")
	_expect(shop.tab_sell.button_pressed and not shop.tab_buy.button_pressed, "a aba aberta é Vender")
	await _click_shop(shop.tab_sell, "a aba já aberta")
	_expect(shop.selling and shop.tab_sell.button_pressed, "clicar na aba aberta não a fecha")
	await _click_shop(_row(_uid("tonic")), "linha do tônico")
	_expect(shop.total.theme_type_variation == "SuccessLabel" and shop.summary.theme_type_variation == "TextLabel", "o que pode ser vendido sai em verde")
	await _shoot("ui-5-venda")
	for turn in 4:
		await _confirm("sell", "vender o tônico %d" % (turn + 1))
	await _click_shop(shop.tab_buy, "aba de compra")
	var tonic: Array = _row("sell-tonic").find_children("*", "Label", true, false)
	_expect(int(_hero()["gold"]) == 4 and tonic.size() == 2 and tonic[1].theme_type_variation == "SuccessLabel", "com 4 de Ouro, o tônico fica em verde e sem motivo")
	await _click_shop(shop.more, "mais uma")
	_expect(shop.total.theme_type_variation == "ErrorLabel" and shop.summary.theme_type_variation == "WarningLabel" and "!" in shop.summary.text, "além do saldo: %s" % shop.summary.text)
	await _shoot("ui-6-compra")
	for size: Vector2i in SIZES:
		await _resize(size)
		_contained("loja em %s" % size)
		_expect(talk.get_global_rect().encloses(shop.confirm.get_global_rect()), "o botão de negociar está à vista em %s" % size)
		if size == SIZES[-1]:
			await _shoot("ui-7-loja-800x600")
	await _resize(SIZES[0])
	await _key_once(KEY_ESCAPE)

# F2 refaz a camada de missões; as janelas são as mesmas e o lugar escolhido fica. O save não sabe de nada disso.
func _session_checks() -> void:
	print("ui: sessão")
	_tap(KEY_I)
	await _frames(2)
	await _drag(main.inventory_panel, Vector2(-150, 40))
	main.last_error = ""
	_tap(KEY_F5)
	await _frames(2)
	await _sync()
	_expect(main.last_error.is_empty(), "salvar: " + main.last_error)
	main.windows.moved["dialogue"] = Vector2(40, 60)
	var places: Dictionary = main.windows.moved.duplicate()
	_tap(KEY_F2)
	await _until(func() -> bool: return main.quest_layer != null and _idle())
	await _sync()
	await _frames(3)
	var ids: Array = main.windows.windows.keys()
	ids.sort()
	_expect(ids == ["dialogue", "inventory", "restart"] and main.windows._desk.get_child_count() == 2, "sem janelas duplicadas: %s" % [ids])
	_expect(main.windows.moved == places and main.inventory_panel.position == places["inventory"], "a sessão nova do Core mantém os lugares")
	ui_extra["windows"] = ids
	ui_extra["touched"] = main.windows.touched
