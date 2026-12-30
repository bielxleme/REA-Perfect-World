extends VBoxContainer
# A oficina de um artesão, dentro da conversa (LOTE060-B, EXPERIMENTAL). Só apresentação e pedidos: receitas, materiais guardados e
# reservados, motivo da recusa e o número do pedido vêm prontos do Core (state.crafting); aqui só se escolhe a receita e se pede uma
# unidade. Nada muda na tela antes de o Core responder com um estado novo. O botão fica desligado enquanto houver um pedido sem
# resposta (craft_order.gd); com um motivo de recusa ele continua ligado, porque quem recusa é o Core.
#
# Contrato com quest_layer.gd: show_workshop(crafting, npc, first_key) a cada estado, com a conversa com o artesão aberta; close()
# sem ela; paint_order() quando o pedido muda; fit(room) limita a altura da lista; handle_key(event) -> bool. As linhas são refeitas
# só quando o que mostram muda, para um clique em curso não se perder.

signal asked(type: String, extra: Dictionary)
signal pressed_button

const CraftOrder := preload("res://craft_order.gd")
const COLUMNS := ["Material", "Precisa", "Guardado", "Reservado", "Disponível"]
const WIDTH := 470.0
const MIN_LIST := 30.0             # px mínimos da lista numa janela muito baixa
const ROW_HEIGHT := 28.0
const STATUS_HEIGHT := 44.0        # duas linhas reservadas: o aviso do pedido não empurra os botões

var item_names := {}               # id -> definição do item (region.gd)
var order: CraftOrder              # region.gd: o pedido em andamento, que sobrevive a esta janela
var selected := ""
var crafting := {}
var rows: VBoxContainer
var materials: GridContainer
var product: Label
var confirm: Button
var summary: Label                 # o que impede fabricar agora, segundo o Core
var notice: Label                  # onde o pedido está e o que o Core respondeu
var _scroll: ScrollContainer
var _head: Label                   # o título da seção; some numa janela baixa, onde o nome do artesão já diz o que é
var _npc := ""
var _first_key := 1
var _shown := ""

func _init() -> void:
	name = "Workshop"
	_head = _text(self, "HeadingLabel", "Oficina")
	_scroll = ScrollContainer.new()
	_scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	add_child(_scroll)
	rows = VBoxContainer.new()
	rows.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_scroll.add_child(rows)
	materials = GridContainer.new()
	materials.columns = COLUMNS.size()
	materials.add_theme_constant_override("h_separation", 18)
	add_child(materials)
	var deal := HBoxContainer.new()
	add_child(deal)
	product = _text(deal, "HeadingLabel")
	product.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	confirm = _button(deal, "Fabricar", ask)
	confirm.theme_type_variation = "PrimaryButton"
	confirm.custom_minimum_size = Vector2(130, 0)
	summary = _text(self, "TextLabel")
	summary.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	summary.custom_minimum_size = Vector2(WIDTH, 0)
	notice = _text(self, "TextLabel")
	notice.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	notice.custom_minimum_size = Vector2(WIDTH, STATUS_HEIGHT)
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
	selected = ""

func show_workshop(incoming: Dictionary, npc: String, first_key: int) -> void:
	visible = true
	crafting = incoming
	_npc = npc
	_first_key = first_key
	_refresh()

# As receitas deste artesão, na ordem do Core.
func listed() -> Array:
	return crafting.get("recipes", []).filter(func(r: Dictionary) -> bool: return r["npc"] == _npc)

func current() -> Dictionary:
	for recipe: Dictionary in listed():
		if recipe["id"] == selected:
			return recipe
	return {}

func item_name(id: String) -> String:
	return item_names.get(id, {}).get("name", id)

func pick(id: String) -> void:
	selected = id
	_refresh()

# Uma unidade, sem outra janela: o pedido como está na tela. Com um pedido sem resposta, nada sai.
func ask() -> void:
	var recipe := current()
	if recipe.is_empty():
		return
	if order.pending():
		order.stats["blocked"] += 1
		return
	asked.emit("craft", {"recipe": selected, "request": int(crafting["next"])})

func _output_text(recipe: Dictionary) -> String:
	return "%s ×%d" % [item_name(recipe["output"]["item"]), int(recipe["output"]["quantity"])]

static func available(input: Dictionary) -> int:
	return maxi(0, int(input["held"]) - int(input["reserved"]))

# A linha em colunas: tecla e produto, motivo da recusa. O botão leva o texto inteiro para leitores de tela.
func _fill_row(row: Button, recipe: Dictionary, index: int) -> void:
	var cells := HBoxContainer.new()
	cells.mouse_filter = Control.MOUSE_FILTER_IGNORE
	cells.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT, Control.PRESET_MODE_MINSIZE, 6)
	row.add_child(cells)
	var title := "%sReceita: %s" % ["%d. " % index if index <= 9 else "", _output_text(recipe)]
	var label := _text(cells, "TextLabel", title)
	label.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	label.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
	var reason := "" if recipe["refusal"] == "" else CraftOrder.reason(recipe["refusal"])
	if reason != "":
		_text(cells, "ErrorLabel", "× " + reason)
	row.accessibility_name = " · ".join([title, reason].filter(func(part: String) -> bool: return part != ""))

func _refresh() -> void:
	var recipes := listed()
	if current().is_empty():
		selected = recipes[0]["id"] if not recipes.is_empty() else ""
	var signature := JSON.stringify([recipes, _first_key, selected, item_names.size()])
	if signature != _shown:
		_shown = signature
		_fill_rows(recipes)
		_fill_materials(current())
	for at in recipes.size():   # sempre: clicar na linha já escolhida não a desmarca
		rows.get_child(at).set_pressed_no_signal(recipes[at]["id"] == selected)
	paint_order()

func _fill_rows(recipes: Array) -> void:
	var ids: Array = recipes.map(func(r: Dictionary) -> String: return "recipe-" + r["id"])
	if ids != rows.get_children().map(func(c: Node) -> String: return String(c.name)):
		for child in rows.get_children():
			rows.remove_child(child)
			child.queue_free()
		for recipe: Dictionary in recipes:
			var id: String = recipe["id"]
			var row := _button(rows, "", func() -> void: pick(id))
			row.name = "recipe-" + id
			row.custom_minimum_size = Vector2(0, ROW_HEIGHT)
			row.toggle_mode = true
	for at in recipes.size():
		var row: Button = rows.get_child(at)
		for old in row.get_children():
			row.remove_child(old)
			old.queue_free()
		_fill_row(row, recipes[at], _first_key + at)

func _fill_materials(recipe: Dictionary) -> void:
	for child in materials.get_children():
		materials.remove_child(child)
		child.queue_free()
	product.text = ""
	summary.text = ""
	if recipe.is_empty():
		summary.theme_type_variation = "TextLabel"
		summary.text = "Nada para fabricar aqui."
		return
	for title: String in COLUMNS:
		_text(materials, "MutedLabel", title)
	for input: Dictionary in recipe["inputs"]:
		var have := available(input)
		_text(materials, "TextLabel", item_name(input["item"]))
		for value: int in [int(input["quantity"]), int(input["held"]), int(input["reserved"])]:
			_number(value, "TextLabel")
		_number(have, "SuccessLabel" if have >= int(input["quantity"]) else "ErrorLabel")
	product.text = "Produz: " + _output_text(recipe)
	if recipe["refusal"] == "":
		summary.theme_type_variation = "SuccessLabel"
		summary.text = "Pronto para fabricar."
	else:
		summary.theme_type_variation = "ErrorLabel"
		summary.text = "× " + CraftOrder.reason(recipe["refusal"])

func _number(value: int, look: String) -> void:
	_text(materials, look, str(value)).horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT

# Só o que depende do pedido: o botão e o aviso. Chamado também quando o Core não manda estado novo.
func paint_order() -> void:
	if order == null:
		return
	var waiting := order.pending()
	confirm.disabled = waiting or current().is_empty()
	confirm.text = "Aguardando…" if waiting else "Fabricar"
	var what := order.recipe
	for recipe: Dictionary in crafting.get("recipes", []):
		if recipe["id"] == order.recipe:
			what = _output_text(recipe)
	var look := "InfoLabel"
	var text := " "
	match order.status:
		"queued":
			text = "Pedido na fila do jogo (%s): ainda não foi enviado." % what
		"sent":
			text = "Pedido enviado (%s): aguardando a resposta do Core." % what
		"uncertain":
			look = "WarningLabel"
			text = "! Sem resposta no prazo: resultado incerto. Nada será reenviado."
		"confirmed":
			look = "SuccessLabel"
			text = "Respondido: o Core fabricou %s%s." % [what, " (resposta tardia)" if order.late else ""]
		"refused":
			look = "ErrorLabel"
			text = "× Respondido: o Core recusou — %s%s." % [CraftOrder.reason(order.code), " (resposta tardia)" if order.late else ""]
		"unsent":
			look = "WarningLabel"
			text = "! Pedido não enviado: nada foi fabricado nem consumido."
		"unknown":
			look = "WarningLabel"
			text = "! Sem confirmação do Core: nada será reenviado. Confira os materiais; F9 mostra o que foi salvo."
	notice.theme_type_variation = look
	notice.text = text

# A lista fica na altura que sobra; o resto rola. Sem altura para o título e a lista inteira, o título sai.
func fit(room: float) -> void:
	var wanted := rows.get_combined_minimum_size().y
	var head := _head.get_combined_minimum_size().y + get_theme_constant("separation")
	var free := room + (head if _head.visible else 0.0)   # o que sobra sem contar o título
	_head.visible = free >= maxf(wanted, MIN_LIST) + head
	_scroll.custom_minimum_size.y = clampf(wanted, 0.0, maxf(free - (head if _head.visible else 0.0), MIN_LIST))

func list_height() -> float:
	return _scroll.custom_minimum_size.y

func handle_key(event: InputEventKey) -> bool:
	if event.keycode in [KEY_ENTER, KEY_KP_ENTER]:
		ask()
		return true
	return false
