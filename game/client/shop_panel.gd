extends VBoxContainer
# Compra e venda com um mercador, dentro da conversa (LOTE053, EXPERIMENTAL). Só apresentação e pedidos: preços, máximo, saldo e motivo de
# recusa vêm prontos do Core (state.merchant); aqui só se escolhe a linha e a quantidade e se mostra o total. Nada muda na tela antes de o
# Core responder com um estado novo. Cada pedido leva o número `next` do último estado: se o mesmo clique chegar duas vezes, o Core recusa
# o segundo; comprar outra vez de propósito usa o número seguinte.
#
# Contrato com quest_layer.gd: show_shop(commerce, gold, first_key) a cada estado, com o balcão aberto; close() sem ele; fit(room) limita
# a altura da lista; handle_key(event) -> bool. As linhas são refeitas só quando o que mostram muda, para um clique em curso não se perder.

signal asked(type: String, extra: Dictionary)
signal pressed_button

const LIMIT_TEXT := "acima do que você pode agora"
const MIN_LIST := 54.0             # px mínimos da lista numa janela muito baixa

var item_names := {}               # id -> definição do item (region.gd)
var reasons := {}                  # código do Core -> texto (quest_layer.gd)
var selling := false
var selected := ""                 # id da oferta (compra) ou uid da pilha (venda)
var quantity := 1
var commerce := {}
var gold := 0
var tab_buy: Button
var tab_sell: Button
var rows: VBoxContainer
var less: Button
var more: Button
var most: Button
var confirm: Button
var amount: Label
var summary: Label
var balance: Label
var _scroll: ScrollContainer
var _first_key := 1
var _shown := ""

func _init() -> void:
	name = "Shop"
	var head := HBoxContainer.new()
	add_child(head)
	tab_buy = _button(head, "Comprar", func() -> void: switch(false))
	tab_sell = _button(head, "Vender", func() -> void: switch(true))
	balance = Label.new()
	balance.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	balance.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	balance.add_theme_color_override("font_color", Color(1.0, 0.86, 0.5))
	head.add_child(balance)
	_scroll = ScrollContainer.new()
	_scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	add_child(_scroll)
	rows = VBoxContainer.new()
	rows.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_scroll.add_child(rows)
	var deal := HBoxContainer.new()
	add_child(deal)
	less = _button(deal, "−", func() -> void: change(-1))
	amount = Label.new()
	amount.custom_minimum_size = Vector2(44, 0)
	amount.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	deal.add_child(amount)
	more = _button(deal, "+", func() -> void: change(1))
	most = _button(deal, "Máx.", take_most)
	confirm = _button(deal, "Comprar", ask)
	confirm.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	summary = Label.new()
	summary.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	summary.custom_minimum_size = Vector2(440, 0)
	add_child(summary)
	visible = false

func _button(parent: Control, text: String, action: Callable) -> Button:
	var button := Button.new()
	button.text = text
	button.focus_mode = Control.FOCUS_NONE
	button.pressed.connect(func() -> void:
		pressed_button.emit()
		action.call())
	parent.add_child(button)
	return button

func close() -> void:
	visible = false
	_shown = ""
	selling = false
	selected = ""
	quantity = 1

func show_shop(incoming: Dictionary, balance_now: int, first_key: int) -> void:
	# Um negócio concluído (o Core já contou): volta a uma unidade, para a próxima ser escolhida de novo.
	if visible and int(incoming["next"]) != int(commerce.get("next", 0)):
		quantity = 1
	visible = true
	commerce = incoming
	gold = balance_now
	_first_key = first_key
	_refresh()

# O que está à venda por este mercador, ou o que o personagem tem, como o Core mandou.
func listed() -> Array:
	if commerce.get("counter") == null:
		return []
	if selling:
		return commerce["counter"]["items"]
	return commerce["offers"].filter(func(o: Dictionary) -> bool: return o["npc"] == commerce["counter"]["npc"])

func key_of(line: Dictionary) -> String:
	return line["uid"] if selling else line["id"]

func current() -> Dictionary:
	for line: Dictionary in listed():
		if key_of(line) == selected:
			return line
	return {}

func item_name(id: String) -> String:
	return item_names.get(id, {}).get("name", id)

func switch(to_sell: bool) -> void:
	selling = to_sell
	selected = ""
	quantity = 1
	_refresh()

func pick(key: String) -> void:
	if selected != key:
		selected = key
		quantity = 1
	_refresh()

func change(by: int) -> void:
	quantity = clampi(quantity + by, 1, int(commerce.get("limit", 1)))
	_refresh()

func take_most() -> void:
	quantity = maxi(1, int(current().get("most", 1)))
	_refresh()

# O pedido como está na tela, mesmo que pareça impossível: quem recusa, e diz por quê, é o Core.
func ask() -> void:
	var line := current()
	if line.is_empty():
		return
	var extra := {"quantity": quantity, "request": int(commerce["next"])}
	extra["uid" if selling else "offer"] = selected
	asked.emit("sell" if selling else "buy", extra)

func row_text(line: Dictionary) -> String:
	var text := item_name(line["item"])
	if selling:
		text += " ×%d" % int(line["quantity"])
	if int(line["price"]) > 0:
		text += " — %d Ouro%s" % [int(line["price"]), " cada" if selling and int(line["quantity"]) > 1 else ""]
	if line["refusal"] != "":
		text += " · " + str(reasons.get(line["refusal"], line["refusal"]))
	return text

func _refresh() -> void:
	var lines := listed()
	if current().is_empty():   # a pilha acabou ou a aba mudou
		selected = key_of(lines[0]) if not lines.is_empty() else ""
		quantity = 1
	var signature := JSON.stringify([selling, selected, lines, _first_key])
	if signature != _shown:
		_shown = signature
		for child in rows.get_children():
			rows.remove_child(child)
			child.queue_free()
		var index := _first_key
		for line: Dictionary in lines:
			var key := key_of(line)
			var row := _button(rows, "%s%s" % ["%d. " % index if index <= 9 else "", row_text(line)], func() -> void: pick(key))
			row.name = ("sell-" if selling else "buy-") + key.replace(":", "-")
			row.alignment = HORIZONTAL_ALIGNMENT_LEFT
			row.toggle_mode = true
			row.set_pressed_no_signal(key == selected)
			row.tooltip_text = item_names.get(line["item"], {}).get("description", "")
			if line["refusal"] != "":
				row.modulate = Color(1, 1, 1, 0.6)
			index += 1
	tab_buy.disabled = not selling
	tab_sell.disabled = selling
	balance.text = "Saldo: %d Ouro" % gold
	var line := current()
	for control: Button in [less, more, most, confirm]:
		control.disabled = line.is_empty()
	amount.text = str(quantity)
	confirm.text = "Vender" if selling else "Comprar"
	if line.is_empty():
		summary.text = "Você não tem nada para vender." if selling else "Nada à venda."
		return
	summary.text = "%s ×%d: %d Ouro cada, total %d Ouro" % [item_name(line["item"]), quantity, int(line["price"]), int(line["price"]) * quantity]
	if line["refusal"] != "":
		summary.text += " · " + str(reasons.get(line["refusal"], line["refusal"]))
	elif quantity > int(line["most"]):
		summary.text += " · %s (até %d)" % [LIMIT_TEXT, int(line["most"])]

# A lista fica na altura que sobra; o resto rola.
func fit(room: float) -> void:
	_scroll.custom_minimum_size.y = clampf(rows.get_combined_minimum_size().y, 0.0, maxf(room, MIN_LIST))

func list_height() -> float:
	return _scroll.custom_minimum_size.y

func handle_key(event: InputEventKey) -> bool:
	match event.keycode:
		KEY_V:
			switch(not selling)
		KEY_EQUAL, KEY_PLUS, KEY_KP_ADD:
			change(1)
		KEY_MINUS, KEY_KP_SUBTRACT:
			change(-1)
		KEY_M:
			take_most()
		KEY_ENTER, KEY_KP_ENTER:
			ask()
		_:
			return false
	return true
