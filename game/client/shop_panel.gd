extends VBoxContainer
# Compra e venda com um mercador, dentro da conversa (LOTE053, EXPERIMENTAL). Só apresentação e pedidos: preços, máximo, saldo e motivo de
# recusa vêm prontos do Core (state.merchant); aqui só se escolhe a linha e a quantidade e se mostra o total. Nada muda na tela antes de o
# Core responder com um estado novo. Cada pedido leva o número `next` do último estado: se o mesmo clique chegar duas vezes, o Core recusa
# o segundo; comprar outra vez de propósito usa o número seguinte.
# LOTE054: aparência pelo tema compartilhado (ui_theme.gd). Preço ao alcance em verde e fora dele em vermelho, sempre com o motivo escrito;
# a mercadoria indisponível fica tão legível quanto as outras.
#
# Contrato com quest_layer.gd: show_shop(commerce, gold, first_key) a cada estado, com o balcão aberto; close() sem ele; fit(room) limita
# a altura da lista; handle_key(event) -> bool. As linhas são refeitas só quando o que mostram muda, para um clique em curso não se perder.

signal asked(type: String, extra: Dictionary)
signal pressed_button

const LIMIT_TEXT := "acima do que você pode agora"
const MIN_LIST := 54.0             # px mínimos da lista numa janela muito baixa
const WIDTH := 470.0
const ROW_HEIGHT := 28.0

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
var total: Label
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
	for tab: Button in [tab_buy, tab_sell]:
		tab.theme_type_variation = "TabButton"
		tab.toggle_mode = true
		tab.custom_minimum_size = Vector2(96, 0)
	balance = _text(head, "HeadingLabel")
	balance.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	balance.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	_scroll = ScrollContainer.new()
	_scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	add_child(_scroll)
	rows = VBoxContainer.new()
	rows.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_scroll.add_child(rows)
	var deal := HBoxContainer.new()
	add_child(deal)
	less = _button(deal, "−", func() -> void: change(-1))
	amount = _text(deal, "HeadingLabel")
	amount.custom_minimum_size = Vector2(44, 0)
	amount.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	more = _button(deal, "+", func() -> void: change(1))
	most = _button(deal, "Máx.", take_most)
	for step: Button in [less, more]:
		step.custom_minimum_size = Vector2(30, 0)
	total = _text(deal, "HeadingLabel")
	total.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	total.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	confirm = _button(deal, "Comprar", ask)
	confirm.theme_type_variation = "PrimaryButton"
	confirm.custom_minimum_size = Vector2(110, 0)
	summary = _text(self, "TextLabel")
	summary.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	summary.custom_minimum_size = Vector2(WIDTH, 0)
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

func _text(parent: Control, look: String, text := "") -> Label:
	var label := Label.new()
	label.theme_type_variation = look
	label.text = text
	label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	parent.add_child(label)
	return label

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
	if selling != to_sell:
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

func reason_of(line: Dictionary) -> String:
	return "" if line["refusal"] == "" else str(reasons.get(line["refusal"], line["refusal"]))

func price_text(line: Dictionary) -> String:
	if int(line["price"]) <= 0:
		return ""
	return "%d Ouro%s" % [int(line["price"]), " cada" if selling and int(line["quantity"]) > 1 else ""]

# A cor do preço: na compra, se o saldo mostrado paga; na venda, se o mercador aceita agora.
func price_look(line: Dictionary, units := 1) -> String:
	if selling:
		return "SuccessLabel" if line["refusal"] == "" and units <= int(line["most"]) else "ErrorLabel"
	return "SuccessLabel" if int(line["price"]) * units <= gold else "ErrorLabel"

# A linha em colunas: tecla e nome, motivo da recusa, preço. O botão leva o texto inteiro para leitores de tela.
func _fill_row(row: Button, line: Dictionary, index: int) -> void:
	var cells := HBoxContainer.new()
	cells.mouse_filter = Control.MOUSE_FILTER_IGNORE
	cells.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT, Control.PRESET_MODE_MINSIZE, 6)
	row.add_child(cells)
	var title := "%s%s%s" % ["%d. " % index if index <= 9 else "", item_name(line["item"]), " ×%d" % int(line["quantity"]) if selling else ""]
	var label := _text(cells, "TextLabel", title)
	label.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	label.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
	var reason := reason_of(line)
	if reason != "":
		_text(cells, "ErrorLabel", "× " + reason)
	var price := _text(cells, price_look(line), price_text(line))
	price.custom_minimum_size = Vector2(84, 0)
	price.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	row.accessibility_name = " · ".join([title, price.text, reason].filter(func(part: String) -> bool: return part != ""))

func _refresh() -> void:
	var lines := listed()
	if current().is_empty():   # a pilha acabou ou a aba mudou
		selected = key_of(lines[0]) if not lines.is_empty() else ""
		quantity = 1
	var signature := JSON.stringify([selling, lines, _first_key, gold])
	if signature != _shown:
		_shown = signature
		for child in rows.get_children():
			rows.remove_child(child)
			child.queue_free()
		var index := _first_key
		for line: Dictionary in lines:
			var key := key_of(line)
			var row := _button(rows, "", func() -> void: pick(key))
			row.name = ("sell-" if selling else "buy-") + key.replace(":", "-")
			row.custom_minimum_size = Vector2(0, ROW_HEIGHT)
			row.toggle_mode = true
			row.tooltip_text = item_names.get(line["item"], {}).get("description", "")
			_fill_row(row, line, index)
			index += 1
	for at in lines.size():   # sempre: clicar na linha já escolhida não a desmarca
		rows.get_child(at).set_pressed_no_signal(key_of(lines[at]) == selected)
	tab_buy.set_pressed_no_signal(not selling)
	tab_sell.set_pressed_no_signal(selling)
	balance.text = "Saldo: %d Ouro" % gold
	var line := current()
	for control: Button in [less, more, most, confirm]:
		control.disabled = line.is_empty()
	amount.text = str(quantity)
	confirm.text = "Vender" if selling else "Comprar"
	total.text = ""
	summary.theme_type_variation = "TextLabel"
	if line.is_empty():
		summary.text = "Você não tem nada para vender." if selling else "Nada à venda."
		return
	total.text = "Total: %d Ouro" % (int(line["price"]) * quantity)
	total.theme_type_variation = price_look(line, quantity)
	summary.text = "%s ×%d: %d Ouro cada, total %d Ouro" % [item_name(line["item"]), quantity, int(line["price"]), int(line["price"]) * quantity]
	if line["refusal"] != "":
		summary.theme_type_variation = "ErrorLabel"
		summary.text += " · × " + reason_of(line)
	elif quantity > int(line["most"]):
		summary.theme_type_variation = "WarningLabel"
		summary.text += " · ! %s (até %d)" % [LIMIT_TEXT, int(line["most"])]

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
