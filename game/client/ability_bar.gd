extends VBoxContainer
# Barra de habilidades (LOTE-047-B, EXPERIMENTAL). Só apresentação: mostra o catálogo e o estado que o Core entregou e avisa qual
# botão foi usado. Disponibilidade, custo e recarga exibidos são uma leitura do estado; quem aceita ou recusa é sempre o Core.
#
# Contrato (qualquer outra barra pode substituir esta; ver region.gd `bar_script`):
#   signal chosen(ability: String)                        clique num botão
#   setup(list: Array) -> void                            entradas do catálogo, na ordem das teclas
#   also(list: Array) -> void                             outras origens de efeitos (itens), só para os nomes; opcional
#   refresh(hero, target, tick: float) -> void            personagem, alvo (ou {}) e o tick desenhado

signal chosen(ability: String)

const RATE := 30.0
const READY := Color(1, 1, 1)
const DIM := Color(0.5, 0.5, 0.55)

var slots := {}            # id -> {button, cost, shade, left}
var order: Array[String] = []
var entries := {}
var cast_bar: ProgressBar
var cast_text: Label
var effects: Label
var _row: HBoxContainer

func setup(list: Array) -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	alignment = BoxContainer.ALIGNMENT_END
	effects = _label(14, Color(0.9, 0.95, 1.0))
	add_child(effects)
	cast_bar = ProgressBar.new()
	cast_bar.max_value = 1.0
	cast_bar.step = 0.001
	cast_bar.show_percentage = false
	cast_bar.custom_minimum_size = Vector2(320, 20)
	cast_bar.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	cast_bar.mouse_filter = Control.MOUSE_FILTER_IGNORE
	cast_text = _label(13, Color.WHITE)
	cast_text.set_anchors_preset(Control.PRESET_FULL_RECT)
	cast_bar.add_child(cast_text)
	add_child(cast_bar)
	_row = HBoxContainer.new()
	_row.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_row.alignment = BoxContainer.ALIGNMENT_CENTER
	add_child(_row)
	for entry in list:
		entries[entry["id"]] = entry
		order.append(entry["id"])
		slots[entry["id"]] = _slot(entry, order.size())

func also(list: Array) -> void:
	for entry in list:
		entries[entry["id"]] = entry

func _label(size_px: int, color: Color) -> Label:
	var label := Label.new()
	label.add_theme_font_size_override("font_size", size_px)
	label.add_theme_color_override("font_color", color)
	label.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.8))
	label.add_theme_constant_override("outline_size", 4)
	label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	label.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return label

func _slot(entry: Dictionary, number: int) -> Dictionary:
	var button := Button.new()
	button.custom_minimum_size = Vector2(112, 66)
	button.focus_mode = Control.FOCUS_NONE        # senão a barra de espaço acionaria o botão em vez do golpe
	button.clip_contents = true
	button.tooltip_text = describe(entry)
	button.pressed.connect(func() -> void: chosen.emit(entry["id"]))
	var name_label := _label(11, Color.WHITE)
	name_label.text = "%d · %s" % [number, entry["name"]]
	name_label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	name_label.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT, Control.PRESET_MODE_MINSIZE, 3)
	name_label.offset_bottom = -20
	button.add_child(name_label)
	var cost := _label(12, Color(0.6, 0.8, 1.0))
	cost.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_WIDE)
	cost.offset_top = -20
	button.add_child(cost)
	var shade := ColorRect.new()                   # a recarga esvazia de baixo para cima
	shade.color = Color(0.05, 0.05, 0.1, 0.72)
	shade.mouse_filter = Control.MOUSE_FILTER_IGNORE
	shade.set_anchors_preset(Control.PRESET_FULL_RECT)
	button.add_child(shade)
	var wait := _label(20, Color(1.0, 0.9, 0.5))
	wait.set_anchors_preset(Control.PRESET_FULL_RECT)
	button.add_child(wait)
	_row.add_child(button)
	return {"button": button, "cost": cost, "shade": shade, "left": wait}

static func seconds(ticks: float) -> String:
	return ("%.1f s" % (ticks / RATE)).replace(".", ",")

static func describe(entry: Dictionary) -> String:
	var lines := [entry["name"], entry["description"], "Energia %d · nível %d" % [int(entry["cost"]), int(entry["level"])]]
	lines.append("Conjuração %s · recarga %s" % [seconds(float(entry["cast"])), seconds(float(entry["cooldown"]))])
	if int(entry["range"]) > 0:
		lines.append("Alcance %.1f m" % (float(entry["range"]) / 1_000_000.0))
	if int(entry["radius"]) > 0:
		lines.append("Área %.1f m" % (float(entry["radius"]) / 1_000_000.0))
	return "\n".join(lines)

# Por que o botão aparece apagado ("" = disponível), só pelo estado recebido: learning, level, cooldown ou energy.
func blocked(id: String, hero: Dictionary, tick: float) -> String:
	var entry: Dictionary = entries[id]
	if entry["learned"] and not hero["abilities"].has(id):
		return "learning"
	if int(hero["level"]) < int(entry["level"]):
		return "level"
	if left(id, hero, tick) > 0.0:
		return "cooldown"
	return "energy" if int(hero["energy"]) < int(entry["cost"]) else ""

func left(id: String, hero: Dictionary, tick: float) -> float:
	for cooldown in hero["fighter"]["cooldowns"]:
		if cooldown["ability"] == id:
			return maxf(0.0, float(cooldown["until"]) - tick)
	return 0.0

func refresh(hero: Dictionary, target: Dictionary, tick: float) -> void:
	for id in order:
		var slot: Dictionary = slots[id]
		var why := blocked(id, hero, tick)
		var wait := left(id, hero, tick)
		slot["button"].self_modulate = READY if why.is_empty() else DIM
		slot["shade"].visible = wait > 0.0
		slot["shade"].anchor_bottom = clampf(wait / maxf(float(entries[id]["cooldown"]), 1.0), 0.0, 1.0)
		slot["left"].text = seconds(wait) if wait > 0.0 else ""
		match why:
			"learning":
				slot["cost"].text = "não aprendida"
			"level":
				slot["cost"].text = "requer nível %d" % int(entries[id]["level"])
			"energy":
				slot["cost"].text = "sem energia (%d)" % int(entries[id]["cost"])
			_:
				slot["cost"].text = "%d energia" % int(entries[id]["cost"])
	var fighter: Dictionary = hero["fighter"]
	var casting: bool = fighter["stage"] == "windup" and fighter["ability"] != null
	cast_bar.modulate.a = 1.0 if casting else 0.0    # escondida, mas ocupa o lugar: a barra não pula
	if casting:
		var entry: Dictionary = entries[fighter["ability"]]
		cast_bar.value = clampf(1.0 - (float(fighter["until"]) - tick) / maxf(float(entry["cast"]), 1.0), 0.0, 1.0)
		cast_text.text = "%s (%s)" % [entry["name"], seconds(maxf(0.0, float(fighter["until"]) - tick))]
	var lines: Array[String] = []
	for who in [hero, target]:
		if not who.is_empty() and not who["effects"].is_empty():
			lines.append("%s: %s" % [who["id"], " · ".join(who["effects"].map(func(e): return _effect(e, tick)))])
	effects.text = "\n".join(lines)

func _effect(effect: Dictionary, tick: float) -> String:
	var spec: Dictionary = entries[effect["ability"]]["effects"][int(effect["index"])]
	var what: String = entries[effect["ability"]]["name"]
	if spec.has("stat"):
		what += " (%s%d%% %s)" % ["+" if spec["kind"] == "buff" else "−", int(spec["power"]) * int(effect["stacks"]), "ataque" if spec["stat"] == "attack" else "defesa"]
	if int(spec["stacks"]) > 1:
		what += " ×%d" % int(effect["stacks"])
	return "%s %s" % [what, seconds(maxf(0.0, float(effect["until"]) - tick))]
