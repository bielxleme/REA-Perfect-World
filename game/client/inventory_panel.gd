extends "res://ui_window.gd"
# Inventário e equipamentos (LOTE-048-A, EXPERIMENTAL, sem acabamento). Só apresentação: desenha o estado que o Core entregou e
# avisa o que o mouse pediu. Nenhuma regra mora aqui: compatibilidade, nível, quantidade e intervalo são sempre do Core, e o que
# ele recusar aparece na linha de aviso.
#
# Contrato (qualquer outro painel pode substituir este; ver region.gd `panel_script`):
#   signal ordered(type: String, extra: Dictionary)       comando pedido: equip, unequip, use, move-item, split-item ou auto-pickup
#   var rarities (opcional)                               preenchido antes do setup (LOTE-048-B)
#   signal closed()                                       clique no X
#   setup(catalog: Dictionary, looks: Dictionary) -> void o bloco `items` do estado e o item-looks.json
#   refresh(hero: Dictionary, tick: float) -> void        a cada estado novo
#   say(text: String, ok: bool) -> void                   resultado de uma operação
#
# LOTE054: é uma janela da fundação compartilhada (ui_window.gd), com o tema dela. Um painel substituto que não seja uma janela
# continua aceito, no lugar fixo de antes.

signal ordered(type: String, extra: Dictionary)
signal closed

const UiTheme := preload("res://ui_theme.gd")
const COLUMNS := 5
const CELL := Vector2(46, 46)
const RATE := 30.0
const NAMES := {"attack": "Ataque", "defense": "Defesa", "strength": "Força", "vitality": "Vitalidade", "agility": "Agilidade", "intellect": "Intelecto"}
const CATEGORIES := {"weapon": "Arma", "armor": "Armadura", "accessory": "Acessório", "consumable": "Consumível", "material": "Material"}
const GOOD := UiTheme.SUCCESS
const BAD := UiTheme.ERROR

var slots: Array = []
var types := {}               # id -> definição do catálogo
var looks := {}
var spaces: Array[Button] = []
var gear := {}                # id do lugar -> botão
var chosen := ""              # uid selecionado
var mode := ""                # "", "move" ou "split": o próximo clique num espaço é o destino
var amount := 1               # quanto dividir
var rarities := {}            # id -> {"name", "color"}, do item-looks.json (LOTE-048-B): só rótulo
var wallet: Label             # o Ouro, quando o cenário tem recompensas
var auto: CheckBox
var detail: Label
var sheet: Label
var notice: Label
var act: Button
var move: Button
var split: Button
var less: Button
var more: Button
var bag: Label                # "Mochila 9/20": espaços ocupados e capacidade
var _grid: GridContainer
var _hero := {}
var _shown := {}              # botão -> item desenhado nele, ou {}

func setup(catalog: Dictionary, style: Dictionary) -> void:
	slots = catalog["slots"]
	looks = style
	for entry in catalog["entries"]:
		types[entry["id"]] = entry
	title_label.text = "Inventário e equipamentos"
	close_requested.connect(func() -> void: closed.emit())
	var halves := HBoxContainer.new()
	halves.add_theme_constant_override("separation", 12)
	body.add_child(halves)

	var left := VBoxContainer.new()
	halves.add_child(left)
	_label("HeadingLabel", left).text = "Equipamentos"
	var worn := GridContainer.new()
	worn.columns = 4
	left.add_child(worn)
	for slot in slots:
		var button := _cell(Vector2(58, 50))
		button.pressed.connect(_slot_clicked.bind(slot["id"]))
		button.gui_input.connect(_twice.bind("slot", slot["id"]))
		button.get_node("Text").autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		worn.add_child(button)
		gear[slot["id"]] = button
	var holding := HBoxContainer.new()
	left.add_child(holding)
	bag = _label("HeadingLabel", holding)
	bag.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	wallet = _label("HeadingLabel", holding)
	wallet.visible = false
	var scroll := ScrollContainer.new()              # a capacidade é configurável: o que não couber rola
	scroll.custom_minimum_size = Vector2(COLUMNS * (CELL.x + 4) + 10, 4 * (CELL.y + 4))
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	left.add_child(scroll)
	_grid = GridContainer.new()
	_grid.columns = COLUMNS
	scroll.add_child(_grid)

	var right := VBoxContainer.new()
	right.custom_minimum_size = Vector2(196, 0)
	halves.add_child(right)
	_label("HeadingLabel", right).text = "Item selecionado"
	var page := ScrollContainer.new()
	page.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	page.custom_minimum_size = Vector2(196, 136)
	right.add_child(page)
	detail = _label("SmallLabel", page)
	detail.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	detail.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	var first := HBoxContainer.new()
	right.add_child(first)
	act = _button("Equipar")
	act.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	act.pressed.connect(_use_chosen)
	first.add_child(act)
	move = _button("Mover")
	move.toggle_mode = true
	move.pressed.connect(_arm.bind("move"))
	first.add_child(move)
	var second := HBoxContainer.new()
	right.add_child(second)
	split = _button("Dividir")
	split.toggle_mode = true
	split.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	split.pressed.connect(_arm.bind("split"))
	less = _button("−")
	less.pressed.connect(_resize.bind(-1))
	more = _button("+")
	more.pressed.connect(_resize.bind(1))
	for button in [split, less, more]:
		second.add_child(button)
	_label("HeadingLabel", right).text = "Atributos"
	sheet = _label("SmallLabel", right)
	auto = CheckBox.new()
	auto.text = "Coleta automática"
	auto.focus_mode = Control.FOCUS_NONE
	auto.add_theme_font_size_override("font_size", UiTheme.SMALL)
	auto.visible = false
	auto.toggled.connect(func(on: bool) -> void: ordered.emit("auto-pickup", {"enabled": on}))
	right.add_child(auto)
	notice = _label("TextLabel", body)
	notice.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART   # um aviso longo quebra em linhas: não alarga a janela nem é cortado
	notice.custom_minimum_size.x = 200.0
	pin(notice)                                             # fora da área que rola: a recusa fica sempre à vista
	notice.text = "Clique seleciona; clique duplo equipa, tira ou usa."

func _label(look: String, parent: Node) -> Label:
	var label := Label.new()
	label.theme_type_variation = look
	label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	parent.add_child(label)
	return label

# Sem foco de teclado: espaço e setas continuam sendo do jogo.
func _button(text: String) -> Button:
	var button := Button.new()
	button.text = text
	button.focus_mode = Control.FOCUS_NONE
	button.add_theme_font_size_override("font_size", UiTheme.SMALL)
	return button

func _cell(size_px: Vector2) -> Button:
	var button := _button("")
	button.custom_minimum_size = size_px
	button.clip_contents = true
	button.theme_type_variation = "Cell"              # a borda mostra também os espaços vazios
	var icon := Control.new()
	icon.name = "Icon"
	icon.mouse_filter = Control.MOUSE_FILTER_IGNORE
	icon.set_anchors_preset(Control.PRESET_FULL_RECT)
	icon.draw.connect(func() -> void: _draw_icon(icon, _shown.get(button, {})))
	button.add_child(icon)
	var text := _label("SmallLabel", button)
	text.name = "Text"
	text.add_theme_constant_override("outline_size", 4)
	text.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.9))
	text.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT, Control.PRESET_MODE_MINSIZE, 3)
	text.vertical_alignment = VERTICAL_ALIGNMENT_BOTTOM
	text.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	text.clip_text = true
	return button

func _piece(uid: String) -> Dictionary:
	for item in _hero.get("inventory", {}).get("items", []):
		if item["uid"] == uid:
			return item
	return {}

func _at(key: String, where: Variant) -> Dictionary:
	for item in _hero.get("inventory", {}).get("items", []):
		if item[key] != null and (str(item[key]) == where if where is String else int(item[key]) == where):
			return item
	return {}

# --- O que o mouse pede ---

func _space_clicked(index: int) -> void:
	var there := _at("space", index)
	if not mode.is_empty():
		var armed := mode
		_arm("")
		if armed == "move":
			ordered.emit("move-item", {"uid": chosen, "space": index})
		else:
			ordered.emit("split-item", {"uid": chosen, "quantity": amount, "space": index})
		return
	choose(there.get("uid", ""))

func _slot_clicked(id: String) -> void:
	if mode == "move":
		_arm("")
		ordered.emit("equip", {"uid": chosen, "slot": id})
		return
	_arm("")
	choose(_at("slot", id).get("uid", ""))

# O clique duplo vale para o item sob o mouse, não para o que estava selecionado antes.
func _twice(event: InputEvent, key: String, where: Variant) -> void:
	if event is InputEventMouseButton and event.double_click and event.button_index == MOUSE_BUTTON_LEFT and mode.is_empty():
		choose(_at(key, where).get("uid", ""))
		_use_chosen()

func choose(uid: String) -> void:
	chosen = uid
	amount = maxi(1, int(_piece(uid).get("quantity", 1)) / 2)
	_arm("")

# Equipar, tirar ou usar o selecionado, conforme o que ele é.
func _use_chosen() -> void:
	var item := _piece(chosen)
	if item.is_empty():
		return
	if item["slot"] != null:
		ordered.emit("unequip", {"slot": item["slot"]})
	elif types[item["item"]]["category"] == "consumable":
		ordered.emit("use", {"uid": chosen})
	elif not place_for(item).is_empty():
		ordered.emit("equip", {"uid": chosen, "slot": place_for(item)})

# O lugar sugerido: o primeiro compatível livre; todos ocupados, o primeiro compatível (substitui).
func place_for(item: Dictionary) -> String:
	var first := ""
	for slot in slots:
		if slot["accepts"] == types[item["item"]]["fits"]:
			if _at("slot", slot["id"]).is_empty():
				return slot["id"]
			if first.is_empty():
				first = slot["id"]
	return first

func _arm(wanted: String) -> void:
	mode = "" if wanted == mode else wanted
	if mode == "move":
		say("Clique no espaço de destino (item igual junta, outro troca).", true)
	elif mode == "split":
		say("Clique num espaço vazio para pôr %d." % amount, true)
	_paint()

func _resize(by: int) -> void:
	amount = clampi(amount + by, 1, maxi(1, int(_piece(chosen).get("quantity", 1)) - 1))
	_paint()

func say(text: String, ok: bool) -> void:
	notice.text = text if ok else "× " + text   # a recusa não depende só da cor
	notice.tooltip_text = text
	notice.modulate = GOOD if ok else BAD

# --- O que o Core disse ---

func refresh(hero: Dictionary, _tick: float) -> void:
	_hero = hero
	wallet.visible = hero.has("gold")
	auto.visible = wallet.visible
	if wallet.visible:
		wallet.text = "Ouro: %s" % hero["gold"]
		auto.set_pressed_no_signal(bool(hero["autoCollect"]))
	var capacity := int(hero["inventory"]["capacity"])
	while spaces.size() < capacity:
		var button := _cell(CELL)
		button.pressed.connect(_space_clicked.bind(spaces.size()))
		button.gui_input.connect(_twice.bind("space", spaces.size()))
		_grid.add_child(button)
		spaces.append(button)
	while spaces.size() > capacity:
		var gone: Button = spaces.pop_back()
		_shown.erase(gone)
		gone.queue_free()
	if _piece(chosen).is_empty():
		chosen = ""
		mode = ""
	_paint()

func _paint() -> void:
	if _hero.is_empty():
		return
	for index in spaces.size():
		_fill(spaces[index], _at("space", index), "")
	for slot in slots:
		_fill(gear[slot["id"]], _at("slot", slot["id"]), slot["name"])
	bag.text = "Mochila %d/%d" % [_hero["inventory"]["items"].filter(func(i: Dictionary) -> bool: return i["slot"] == null).size(), spaces.size()]
	var item := _piece(chosen)
	detail.text = describe(item) if not item.is_empty() else "Nada selecionado."
	var stored: bool = not item.is_empty() and item["slot"] == null
	var type: Dictionary = types[item["item"]] if not item.is_empty() else {}
	act.text = "Tirar" if not stored and not item.is_empty() else ("Usar" if type.get("category") == "consumable" else "Equipar")
	act.disabled = item.is_empty() or (type["category"] == "material")
	move.disabled = not stored
	move.set_pressed_no_signal(mode == "move")
	var divisible: bool = stored and int(item["quantity"]) > 1
	if divisible:
		amount = clampi(amount, 1, int(item["quantity"]) - 1)
	for button in [split, less, more]:
		button.disabled = not divisible
	split.set_pressed_no_signal(mode == "split")
	split.text = "Dividir %d" % amount if divisible else "Dividir"
	sheet.text = sheet_text()

func _fill(button: Button, item: Dictionary, empty: String) -> void:
	var text: Label = button.get_node("Text")
	text.text = empty if item.is_empty() else ("" if int(item["quantity"]) == 1 else "×%d" % int(item["quantity"]))
	text.theme_type_variation = "HintLabel" if item.is_empty() else "SmallLabel"
	text.add_theme_font_size_override("font_size", UiTheme.SMALL - 2 if item.is_empty() else UiTheme.SMALL)   # "Acessório 1" cabe
	button.tooltip_text = empty if item.is_empty() else describe(item)
	button.theme_type_variation = "ChosenCell" if not item.is_empty() and item["uid"] == chosen else "Cell"
	if _shown.get(button, {}).get("item") != item.get("item"):
		button.get_node("Icon").queue_redraw()
	_shown[button] = item

func describe(item: Dictionary) -> String:
	var type: Dictionary = types[item["item"]]
	var lines := ["%s%s" % [type["name"], " ×%d" % int(item["quantity"]) if int(item["quantity"]) > 1 else ""],
		"%s · %s" % [CATEGORIES.get(type["category"], type["category"]), "equipado" if item["slot"] != null else "guardado"], type["description"]]
	var rarity: String = looks.get(type["visual"], {}).get("rarity", "")
	if wallet.visible and rarities.has(rarity):
		lines.append("Raridade: %s" % rarities[rarity]["name"])
	for key in type["bonus"]:
		lines.append("+%d %s" % [int(type["bonus"][key]), NAMES.get(key, key)])
	for effect in type["effects"]:
		lines.append(_effect(effect))
	if int(type["level"]) > 1:
		lines.append("Requer nível %d%s" % [int(type["level"]), "" if int(_hero["level"]) >= int(type["level"]) else " (você tem %d)" % int(_hero["level"])])
	if int(type["stack"]) > 1:
		lines.append("Pilha de até %d" % int(type["stack"]))
	return "\n".join(lines)

func _effect(effect: Dictionary) -> String:
	match effect["kind"]:
		"health":
			return "Recupera %d de vida" % int(effect["amount"])
		"energy":
			return "Recupera %d de energia" % int(effect["amount"])
		"buff":
			return "+%d%% de %s por %d s" % [int(effect["power"]), NAMES.get(effect["stat"], effect["stat"]).to_lower(), roundi(int(effect["duration"]) / RATE)]
	return "Cura (poder %d)" % int(effect.get("power", 0))

# Os valores atuais, como o Core os derivou; entre parênteses, o que vem do equipamento.
func sheet_text() -> String:
	var lines := ["Nível %s" % _hero["level"], "Ataque %s · Defesa %s" % [_hero["attack"], _hero["defense"]],
		"Vida %s/%s · Energia %s/%s" % [_hero["health"], _hero["maxHealth"], _hero["energy"], _hero["maxEnergy"]]]
	var parts: Array[String] = []
	for key in ["strength", "vitality", "agility", "intellect"]:
		var extra := int(_hero["attributes"][key]) - int(_hero["base"][key])
		parts.append("%s %s%s" % [NAMES[key], _hero["attributes"][key], " (+%d)" % extra if extra > 0 else ""])
	lines.append(" · ".join(parts.slice(0, 2)))
	lines.append(" · ".join(parts.slice(2)))
	return "\n".join(lines)

# Ícones de linhas e formas simples, escolhidos pelo `visual` do item em item-looks.json; um desconhecido vira um quadrado.
func _draw_icon(on: Control, item: Dictionary) -> void:
	if item.is_empty():
		return
	var look: Dictionary = looks.get(types[item["item"]]["visual"], {"shape": "box", "color": [0.8, 0.8, 0.8]})
	var color := Color(look["color"][0], look["color"][1], look["color"][2])
	var c := on.size / 2.0
	var r := minf(on.size.x, on.size.y) * 0.34
	match look["shape"]:
		"blade":
			var long := r * float(look.get("length", 1.0))
			on.draw_line(c + Vector2(-long, long), c + Vector2(long, -long), color, 5.0, true)
			on.draw_line(c + Vector2(-long * 0.8, long * 0.1), c + Vector2(-long * 0.1, long * 0.8), Color(0.7, 0.55, 0.3), 4.0, true)
		"staff":
			on.draw_line(c + Vector2(-r, r), c + Vector2(r * 0.6, -r * 0.6), Color(0.55, 0.4, 0.25), 4.0, true)
			on.draw_circle(c + Vector2(r * 0.7, -r * 0.7), r * 0.35, color)
		"vest":
			on.draw_colored_polygon(PackedVector2Array([c + Vector2(-r, -r), c + Vector2(-r * 0.4, -r), c + Vector2(0, -r * 0.5), c + Vector2(r * 0.4, -r),
				c + Vector2(r, -r), c + Vector2(r * 0.7, r), c + Vector2(-r * 0.7, r)]), color)
		"charm":
			on.draw_arc(c + Vector2(0, -r * 0.3), r * 0.7, PI, TAU, 16, Color(0.8, 0.8, 0.8), 2.0, true)
			on.draw_circle(c + Vector2(0, r * 0.4), r * 0.5, color)
		"bottle":
			on.draw_rect(Rect2(c + Vector2(-r * 0.25, -r), Vector2(r * 0.5, r * 0.7)), Color(0.8, 0.85, 0.9))
			on.draw_circle(c + Vector2(0, r * 0.35), r * 0.68, color)
		"blob":
			on.draw_circle(c + Vector2(-r * 0.3, r * 0.2), r * 0.6, color)
			on.draw_circle(c + Vector2(r * 0.35, r * 0.3), r * 0.5, color.darkened(0.15))
		_:
			on.draw_rect(Rect2(c - Vector2(r, r), Vector2(r, r) * 2.0), color)
