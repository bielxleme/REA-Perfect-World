extends "res://trainer_autoplay.gd"
# Verificação do LOTE053 no cliente (comprar e vender com a Mercadora Tessa). Os ticks são chamados aqui (main.manual), sem relógio. Só
# apresentação e pedidos: quem cobra, paga, guarda ou recusa é o Core; aqui se confere que a tela mostra o que ele disse.
#
# --suite merchant (cenário padrão da região, 0.15.0; requer --saves): contrato, slot e autosave próprios; a loja na conversa, com preço,
#   quantidade, total e saldo, dentro da janela em cinco tamanhos; escolher item e quantidade não pede nada ao Core nem muda o saldo;
#   recusas sem Ouro, de item equipado e de pedido repetido, sem mudar nada; vender uma e várias unidades pelo mouse e pelo teclado;
#   depois da primeira missão, aprender com a instrutora e comprar uma e várias unidades; salvar, reiniciar e carregar trazem tudo de volta.

const TESSA_SIDE := Vector2(12.6, 43.6)

var merchant_extra := {}

func _extra() -> Dictionary:
	var base := super()
	base["merchant"] = merchant_extra
	return base

func _suite(suite: String) -> void:
	match suite:
		"merchant":
			await _merchant()
		_:
			await super(suite)

func _shop() -> Node:
	return _layer().shop

# A contagem de negociações também não muda numa recusa.
func _purse() -> String:
	return super() + str(main.state.get("merchant", {}).get("next", 0))

func _stored(item: String) -> int:
	var total := 0
	for entry in _hero()["inventory"]["items"]:
		if entry["item"] == item and entry["slot"] == null:
			total += int(entry["quantity"])
	return total

func _uid(item: String) -> String:
	for entry in _hero()["inventory"]["items"]:
		if entry["item"] == item:
			return entry["uid"]
	return ""

# Um clique que só mexe na tela: nenhum pedido sai e o que é do personagem fica igual.
func _click_shop(control: Control, label: String) -> void:
	var before := _purse()
	await _click_only(control.get_global_rect().get_center(), "", label)
	_expect(_purse() == before, label + ": nada muda sem o Core")

func _row(key: String) -> Button:
	var row: Button = _shop().rows.get_node(("sell-" if _shop().selling else "buy-") + key.replace(":", "-"))
	_shop()._scroll.ensure_control_visible(row)   # numa lista longa o jogador rolaria até a linha
	return row

# O que a linha mostra: desde o LOTE054, em colunas (nome, motivo, preço).
func _row_text(key: String) -> String:
	return " ".join(_row(key).find_children("*", "Label", true, false).map(func(l: Label) -> String: return l.text))

func _confirm(kind: String, label: String) -> void:
	await _click_only(_shop().confirm.get_global_rect().get_center(), kind, label)

func _merchant() -> void:
	main.get_tree().root.size = Vector2i(1152, 648)
	await _until(_idle)
	await _sync()
	await _frames(3)
	main.yaw = 0.0
	_expect(main.bridge.version == "0.15.0" and main.trading and main.taught and main.vital and main.slot == "merchant" and main.legacy_slot == "trainer"
		and main.autosave_slot == "merchant-autosave", "contrato %s, slot %s, migra de %s, autosave %s" % [main.bridge.version, main.slot, main.legacy_slot, main.autosave_slot])
	_expect(_layer().npcs.has("tessa") and _layer().npcs.size() == 4, "a mercadora está na cena, com os outros três")
	await _key_once(KEY_F)
	await _key_once(KEY_F)

	# 1. A loja, os tamanhos e as recusas.
	print("merchant: step 1")
	await _denied(func() -> void:
		main.command("buy", {"offer": "sell-tonic", "quantity": 1, "request": 1})
		await _settled_tick()
		await _sync(), "NO_CONVERSATION", "pedido direto sem conversa")
	await _go(TESSA_SIDE)
	await _stop()
	await _sync()
	await _frames(2)
	_expect("Mercadora Tessa compra e vende" in _layer().hint_text(), "a dica diz o que ela faz: " + _layer().hint_text())
	await _talk_at(TESSA_SIDE, "tessa")
	var shop := _shop()
	_expect(shop.visible and shop.rows.get_child_count() == 6 and _layer().lessons.get_child_count() == 0, "seis mercadorias à venda e nenhuma lição")
	_expect("4 Ouro" in _row_text("sell-tonic") and "Ouro insuficiente" in _row_text("sell-tonic") and shop.balance.text == "Saldo: 0 Ouro",
		"preço, motivo e saldo na tela: %s / %s" % [_row_text("sell-tonic"), shop.balance.text])
	for selling in [false, true]:
		shop.switch(selling)
		for size in SIZES:
			main.get_tree().root.size = size
			await _frames(4)
			_clear("%s em %s" % ["venda" if selling else "compra", size])
			_expect(_layer().dialogue.get_global_rect().encloses(shop.confirm.get_global_rect()), "o botão de negociar cabe na conversa em %s" % size)
	shop.switch(false)
	main.get_tree().root.size = SIZES[0]
	await _frames(4)
	await _denied(_confirm.bind("buy", "comprar sem Ouro"), "NOT_ENOUGH_GOLD", "clique sem Ouro")
	_expect(_said("Ouro insuficiente"), "a recusa é explicada")
	await _denied(_key_once.bind(KEY_ENTER), "NOT_ENOUGH_GOLD", "tecla sem Ouro")

	# 2. Vender uma unidade pelo mouse e duas pelo teclado.
	print("merchant: step 2")
	await _click_shop(shop.tab_sell, "aba de venda")
	var tonic := _uid("tonic")
	var tonics := _stored("tonic")
	await _click_shop(_row(_uid("short-blade")), "linha da espada")
	await _denied(_confirm.bind("sell", "vender o que está equipado"), "ITEM_IS_EQUIPPED", "item equipado")
	_expect(_said("está equipado"), "a recusa do item equipado é explicada")
	await _click_shop(_row(tonic), "linha do tônico")
	await _confirm("sell", "vender uma unidade")
	_expect(int(_hero()["gold"]) == 1 and _stored("tonic") == tonics - 1 and shop.balance.text == "Saldo: 1 Ouro", "vendeu uma: %s, %d tônicos" % [shop.balance.text, _stored("tonic")])
	_expect(_said("Venda: ") and _layer().stats["sold"] == 1, "a venda é anunciada: %s" % [main.messages.slice(-2)])
	await _click_shop(shop.more, "mais uma unidade")
	_expect(shop.quantity == 2 and "total 2 Ouro" in shop.summary.text and shop.balance.text == "Saldo: 1 Ouro", "quantidade e total: %s" % shop.summary.text)
	await _key_once(KEY_ENTER)
	_expect(int(_hero()["gold"]) == 3 and _stored("tonic") == tonics - 3 and shop.quantity == 1, "vendeu duas pelo teclado: %s Ouro" % _hero()["gold"])
	await _denied(func() -> void:
		main.command("sell", {"uid": tonic, "quantity": 2, "request": int(main.state["merchant"]["next"]) - 1})
		await _settled_tick()
		await _sync(), "STALE_REQUEST", "o mesmo pedido outra vez")
	_expect(_said("pedido repetido"), "a repetição é explicada")
	await _key_once(KEY_ESCAPE)
	_expect(not shop.visible and main.state["merchant"]["counter"] == null, "encerrar a conversa fecha a loja")

	# 3. A primeira missão; a instrutora e a mercadora dividem o mesmo Ouro.
	print("merchant: step 3")
	await _talk_at(ILDA_SIDE, "ilda")
	_expect(not shop.visible, "quem não é mercador não mostra loja")
	await _pick("ask-first")
	await _pick("accept-first")
	await _pick("ok")
	await _talk_at(BENTO_SIDE, "bento")
	await _pick("report")
	await _pick("accept-slimes")
	await _pick("ok")
	await _talk_at(DALVA_SIDE, "dalva")
	_expect(not shop.visible and _layer().lessons.get_child_count() == 3, "a instrutora mostra lições, não loja")
	await _pick("learn-fortify")
	await _key_once(KEY_ESCAPE)
	_expect(int(_hero()["gold"]) == 8 and _hero()["abilities"].back() == "fortify", "a lição saiu do mesmo saldo: %s" % _hero()["gold"])

	# 4. Comprar uma unidade pelo mouse e outra pelo teclado; o máximo vem do Core.
	print("merchant: step 4")
	var saved: int = main.autosave_stats["saved"]
	await _talk_at(TESSA_SIDE, "tessa")
	tonics = _stored("tonic")
	_expect(shop.selected == "sell-tonic" and int(shop.current()["most"]) == 2, "com 8 de Ouro cabem 2 tônicos: %s" % [shop.current()])
	await _click_shop(shop.most, "quantidade máxima")
	_expect(shop.quantity == 2 and "total 8 Ouro" in shop.summary.text, "total da compra: " + shop.summary.text)
	await _click_shop(shop.more, "além do máximo")
	_expect("até 2" in shop.summary.text, "a tela avisa: " + shop.summary.text)
	await _denied(_confirm.bind("buy", "comprar além do Ouro"), "NOT_ENOUGH_GOLD", "além do Ouro")
	await _click_shop(shop.less, "uma a menos")
	await _confirm("buy", "comprar duas unidades")
	_expect(int(_hero()["gold"]) == 0 and _stored("tonic") == tonics + 2 and shop.quantity == 1 and shop.balance.text == "Saldo: 0 Ouro",
		"comprou duas: %s, %d tônicos" % [shop.balance.text, _stored("tonic")])
	_expect(_said("Compra: ") and _layer().stats["bought"] == 1, "a compra é anunciada")
	await _key_once(KEY_V)
	_expect(shop.selling, "V troca para a venda")
	var options: int = _lore()["talk"]["options"].size()
	var place: int = shop.listed().map(func(i: Dictionary) -> String: return i["uid"]).find(_uid("tonic"))
	await _key_once(KEY_1 + options + place)
	await _key_once(KEY_EQUAL)
	await _key_once(KEY_EQUAL)
	await _key_once(KEY_EQUAL)
	await _key_once(KEY_ENTER)
	_expect(int(_hero()["gold"]) == 4, "vendeu quatro só com o teclado: %s" % _hero()["gold"])
	await _key_once(KEY_V)
	await _key_once(KEY_ENTER)
	_expect(int(_hero()["gold"]) == 0 and _stored("tonic") == tonics - 1, "comprou uma só com o teclado: %s, %d" % [_hero()["gold"], _stored("tonic")])
	await _key_once(KEY_ESCAPE)

	# 5. O resto segue igual: a habilidade aprendida, e salvar, reiniciar e carregar.
	print("merchant: step 5")
	var impacts: int = main.ability_stats["impact"]
	_tap(KEY_5)
	_expect(await _fine(func() -> bool: return main.ability_stats["impact"] > impacts, 80), "a tecla 5 volta a ser da barra de habilidades")
	await _go(ILDA_SIDE)
	await _stop()
	# A mercadora fica no raio do ponto seguro: o autosave vem logo depois de cada negociação.
	_expect(await _fine(func() -> bool: return main.autosave_stats["saved"] > saved, 60), "autosave no ponto seguro, depois das compras")
	var bag := _purse()
	main.last_error = ""
	_tap(KEY_F5)
	await _frames(2)
	await _sync()
	_expect(main.last_error.is_empty(), "salvar: " + main.last_error)
	for key in [KEY_F9, KEY_F6]:   # o save manual e o automático, cada um a partir de uma sessão nova
		await _key_once(KEY_R)
		_tap(KEY_R)
		await _frames(2)
		await _sync()
		await _frames(3)
		_expect(int(main.state["merchant"]["next"]) == 1 and _stored("tonic") == 5, "reiniciar volta ao começo")
		_tap(key)
		await _frames(2)
		await _sync()
		await _frames(3)
		_expect(main.last_error.is_empty() and _purse() == bag, "%s traz Ouro, itens e a contagem: %s" % [OS.get_keycode_string(key), main.last_error])
	await _talk_at(TESSA_SIDE, "tessa")
	_expect(_shop().visible and int(main.state["merchant"]["next"]) == 6, "a contagem segue a do save: %s" % main.state["merchant"]["next"])
	merchant_extra = {"bought": _layer().stats["bought"], "sold": _layer().stats["sold"], "autosaves": main.autosave_stats["saved"], "deals": int(main.state["merchant"]["next"]) - 1,
		"gold": _hero()["gold"]}
