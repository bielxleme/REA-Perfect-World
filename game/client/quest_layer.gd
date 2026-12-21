extends Node
# NPCs, conversa e diário de missões no cliente (LOTE-049-A, EXPERIMENTAL). Só apresentação e pedidos: quem decide se a
# conversa abre, se a opção vale, se a missão foi aceita, cumprida ou paga é o Core. O que chega de lá (state.lore) é
# desenhado como veio; o que o jogador faz vira um comando (talk, choose, leave, abandon, claim) pelo sinal `ordered`.
#
# Contrato com a cena (region.gd): setup(model_script, looks), com os NPCs sob a própria camada (liberá-la os leva junto); show_lore(lore, hero_at) a cada estado;
# handle_key(event) -> bool; on_event(event) -> String (texto para a nota, ou ""); animate(delta).

signal ordered(type: String, extra: Dictionary)

const MARKS := {"available": "!", "ready": "?", "active": "…", "": ""}
const MARK_COLORS := {"available": Color(1.0, 0.85, 0.25), "ready": Color(0.45, 0.95, 0.45), "active": Color(0.75, 0.75, 0.8)}
const STATUS_NAMES := {"available": "disponível", "active": "em andamento", "ready": "pronta para entregar",
	"pending": "recompensa guardada", "done": "concluída"}
const KIND_NAMES := {"defeat": "derrotar", "collect": "coletar", "interact": "falar"}
const ENDED := {"closed": "", "left": "", "away": "a conversa terminou: você se afastou", "defeated": "a conversa terminou: você caiu"}
const WITHHELD := {"full": "inventário cheio", "limit": "Ouro no limite"}
const CODE_NAMES := {"UNKNOWN_NPC": "ninguém com esse nome", "NO_CONVERSATION": "nenhuma conversa aberta", "UNKNOWN_OPTION": "opção indisponível",
	"CONDITION_NOT_MET": "requisito não cumprido", "UNKNOWN_QUEST": "missão desconhecida", "QUEST_UNAVAILABLE": "missão indisponível",
	"QUEST_NOT_ACTIVE": "a missão não está em andamento", "QUEST_INCOMPLETE": "os objetivos ainda não foram cumpridos",
	"NO_PENDING_REWARD": "nenhuma recompensa guardada"}
const LORE_EVENTS := ["talked", "chose", "talkended", "questaccepted", "questprogressed", "questdelivered", "questrewarded",
	"rewardwithheld", "questabandoned"]
const NAME_HEIGHT := 2.05
const MARK_HEIGHT := 2.45

var talk_key: Key = KEY_T
var journal_key: Key = KEY_J
var npcs := {}                     # id -> {"spec", "node", "model", "name", "mark"}
var lore := {}                     # o último state.lore
var stats := {"talked": 0, "chose": 0, "ended": 0, "accepted": 0, "progressed": 0, "delivered": 0, "rewarded": 0, "withheld": 0, "abandoned": 0,
	"options": 0, "journal": 0}
var dialogue: PanelContainer
var journal: PanelContainer
var prompt: Label
var nearest := ""                  # o NPC ao alcance mais perto do herói, segundo o Core ("near") e a distância desenhada
var _speaker: Label
var _line: Label
var _choices: VBoxContainer
var _entries: VBoxContainer
var _world: Node3D
var _model_script: Script
var _looks := {}

func setup(model_script: Script, looks: Dictionary) -> void:
	_world = Node3D.new()   # filho de um Node: as posições são as do mundo
	_world.name = "Npcs"
	add_child(_world)
	_model_script = model_script
	_looks = looks
	var layer := CanvasLayer.new()
	add_child(layer)
	dialogue = _panel(layer, Control.PRESET_CENTER_BOTTOM, 150)
	var box := VBoxContainer.new()
	box.custom_minimum_size = Vector2(460, 0)
	dialogue.add_child(box)
	_speaker = Label.new()
	_speaker.add_theme_font_size_override("font_size", 18)
	_speaker.add_theme_color_override("font_color", Color(1.0, 0.86, 0.5))
	box.add_child(_speaker)
	_line = Label.new()
	_line.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_line.custom_minimum_size = Vector2(440, 0)
	box.add_child(_line)
	_choices = VBoxContainer.new()
	box.add_child(_choices)
	var hint := Label.new()
	hint.text = "1-6 escolhe · Esc encerra"
	hint.modulate = Color(1, 1, 1, 0.6)
	box.add_child(hint)
	dialogue.visible = false
	journal = _panel(layer, Control.PRESET_TOP_LEFT, 10)
	journal.position.y = 150
	var page := VBoxContainer.new()
	page.custom_minimum_size = Vector2(360, 0)
	journal.add_child(page)
	var title := Label.new()
	title.text = "Missões (%s fecha)" % OS.get_keycode_string(journal_key)
	title.add_theme_font_size_override("font_size", 18)
	page.add_child(title)
	_entries = VBoxContainer.new()
	page.add_child(_entries)
	journal.visible = false
	prompt = Label.new()
	prompt.add_theme_font_size_override("font_size", 18)
	prompt.add_theme_color_override("font_outline_color", Color.BLACK)
	prompt.add_theme_constant_override("outline_size", 6)
	layer.add_child(prompt)
	prompt.set_anchors_and_offsets_preset(Control.PRESET_CENTER_BOTTOM, Control.PRESET_MODE_MINSIZE, 120)
	prompt.grow_horizontal = Control.GROW_DIRECTION_BOTH
	prompt.grow_vertical = Control.GROW_DIRECTION_BEGIN
	prompt.visible = false

func _panel(layer: CanvasLayer, preset: Control.LayoutPreset, margin: int) -> PanelContainer:
	var panel := PanelContainer.new()
	var style := StyleBoxFlat.new()
	style.bg_color = Color(0.08, 0.09, 0.12, 0.88)
	style.border_color = Color(0.75, 0.62, 0.32, 0.9)
	style.set_border_width_all(2)
	style.set_corner_radius_all(6)
	style.set_content_margin_all(10)
	panel.add_theme_stylebox_override("panel", style)
	layer.add_child(panel)
	panel.set_anchors_and_offsets_preset(preset, Control.PRESET_MODE_MINSIZE, margin)
	var centered := preset == Control.PRESET_CENTER_BOTTOM
	panel.grow_horizontal = Control.GROW_DIRECTION_BOTH if centered else Control.GROW_DIRECTION_END
	panel.grow_vertical = Control.GROW_DIRECTION_BEGIN if centered else Control.GROW_DIRECTION_END
	return panel

# Um estado do Core: NPCs (só nos completos), sinais, conversa aberta e diário.
func show_lore(incoming: Dictionary, hero_at: Vector3) -> void:
	lore = incoming
	for spec in incoming.get("npcs", []):
		if not npcs.has(spec["id"]):
			_make_npc(spec)
	nearest = ""
	var best := INF
	for id in npcs:
		var mark: Dictionary = incoming["markers"].get(id, {"marker": "", "near": false})
		var view: Dictionary = npcs[id]
		view["mark"].text = MARKS[mark["marker"]]
		view["mark"].modulate = MARK_COLORS.get(mark["marker"], Color.WHITE)
		var distance: float = view["node"].position.distance_to(hero_at)
		if mark["near"] and distance < best:
			best = distance
			nearest = id
	_show_dialogue(incoming.get("talk"))
	prompt.visible = nearest != "" and incoming.get("talk") == null
	if prompt.visible:
		prompt.text = "%s — falar com %s" % [OS.get_keycode_string(talk_key), npcs[nearest]["spec"]["name"]]
	if journal.visible:
		_fill_journal()

func _make_npc(spec: Dictionary) -> void:
	var node := Node3D.new()
	node.name = "Npc_" + spec["id"]
	node.position = Vector3(float(spec["x"]), float(spec["z"]), float(spec["y"])) / 1_000_000.0
	var angle := float(spec["heading"]) / 256.0 * TAU   # 0 = +x, 64 = +y do Core; o modelo olha para +Z local
	node.rotation.y = atan2(cos(angle), sin(angle))
	_world.add_child(node)
	var look: Dictionary = _looks.get(spec["visual"], _looks.get("default", {}))
	var model: Variant = _model_script.new()
	model.build(node, look)
	var name_tag := _tag(spec["name"], NAME_HEIGHT, 40, Color(0.95, 0.92, 0.8))
	node.add_child(name_tag)
	var mark := _tag("", MARK_HEIGHT, 96, Color.WHITE)
	node.add_child(mark)
	npcs[spec["id"]] = {"spec": spec, "node": node, "model": model, "name": name_tag, "mark": mark}

func _tag(text: String, height: float, size: int, color: Color) -> Label3D:
	var tag := Label3D.new()
	tag.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	tag.no_depth_test = true
	tag.text = text
	tag.font_size = size
	tag.pixel_size = 0.005
	tag.outline_size = 10
	tag.modulate = color
	tag.position.y = height
	return tag

func animate(delta: float) -> void:
	for view in npcs.values():
		view["model"].drive({"grounded": true, "speed": 0.0, "vz": 0.0}, delta)

func _show_dialogue(talk: Variant) -> void:
	dialogue.visible = talk is Dictionary
	if not dialogue.visible:
		return
	_speaker.text = talk["name"]
	_line.text = talk["text"]
	for child in _choices.get_children():
		_choices.remove_child(child)
		child.queue_free()
	var index := 1
	for option in talk["options"]:
		var button := Button.new()
		button.text = "%d. %s%s" % [index, option["text"], "  ✕" if option["ends"] else ""]
		button.alignment = HORIZONTAL_ALIGNMENT_LEFT
		button.focus_mode = Control.FOCUS_NONE
		var id: String = option["id"]
		button.pressed.connect(func() -> void: choose(id))
		_choices.add_child(button)
		index += 1

func choose(option: String) -> void:
	stats["options"] += 1
	ordered.emit("choose", {"option": option})

func talk_to_nearest() -> bool:
	if nearest == "":
		return false
	ordered.emit("talk", {"npc": nearest})
	return true

func toggle_journal() -> void:
	journal.visible = not journal.visible
	if journal.visible:
		stats["journal"] += 1
		_fill_journal()

func _fill_journal() -> void:
	for child in _entries.get_children():
		_entries.remove_child(child)
		child.queue_free()
	var listed := 0
	for quest in lore.get("quests", []):
		listed += 1
		var text := "%s — %s\n%s\nDe %s · entregar a %s" % [quest["name"], STATUS_NAMES[quest["status"]], quest["summary"], quest["giver"], quest["receiver"]]
		for objective in quest["objectives"]:
			var check := "✔" if int(objective["current"]) >= int(objective["count"]) else "·"
			text += "\n  %s %s (%s) %d/%d" % [check, objective["text"], KIND_NAMES[objective["kind"]], int(objective["current"]), int(objective["count"])]
		var reward: Dictionary = quest["reward"]
		var parts: Array[String] = ["%s XP" % reward["experience"], "%d Ouro" % int(reward["gold"])]
		for item in reward["items"]:
			parts.append("%s ×%d" % [item["item"], int(item["quantity"])])
		text += "\n  Recompensa: " + ", ".join(parts)
		var entry := Label.new()
		entry.text = text
		entry.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		entry.custom_minimum_size = Vector2(340, 0)
		_entries.add_child(entry)
		var id: String = quest["id"]
		if quest["status"] in ["active", "ready"]:
			_entries.add_child(_action("Abandonar", func() -> void: ordered.emit("abandon", {"quest": id})))
		elif quest["status"] == "pending":
			_entries.add_child(_action("Resgatar recompensa", func() -> void: ordered.emit("claim", {"quest": id})))
	if listed == 0:
		var empty := Label.new()
		empty.text = "Nenhuma missão por enquanto."
		_entries.add_child(empty)

func _action(text: String, act: Callable) -> Button:
	var button := Button.new()
	button.text = text
	button.focus_mode = Control.FOCUS_NONE
	button.pressed.connect(act)
	return button

# Teclas: T fala com o NPC mais próximo ao alcance, J abre o diário; com a conversa aberta, 1-6 escolhe e Esc encerra.
func handle_key(event: InputEvent) -> bool:
	if not (event is InputEventKey and event.pressed and not event.echo):
		return false
	if dialogue.visible:
		if event.keycode >= KEY_1 and event.keycode <= KEY_6:
			var options: Array = lore["talk"]["options"]
			var index: int = event.keycode - KEY_1
			if index < options.size():
				choose(options[index]["id"])
			return true
		if event.keycode == KEY_ESCAPE:
			ordered.emit("leave", {})
			return true
	if event.keycode == talk_key:
		talk_to_nearest()
		return true
	if event.keycode == journal_key or (event.keycode == KEY_ESCAPE and journal.visible):
		toggle_journal()
		return true
	return false

func _quest_name(id: String) -> String:
	for quest in lore.get("quests", []):
		if quest["id"] == id:
			return quest["name"]
	return id

# Um evento do Core: conta e devolve o texto da nota (vazio quando não há o que dizer).
func on_event(event: Dictionary) -> String:
	match event["type"]:
		"talked":
			stats["talked"] += 1
		"chose":
			stats["chose"] += 1
		"talkended":
			stats["ended"] += 1
			return ENDED[event["reason"]]
		"questaccepted":
			stats["accepted"] += 1
			return "Missão aceita: %s" % _quest_name(event["quest"])
		"questprogressed":
			stats["progressed"] += 1
			return "Missão %s: objetivo %d em %d" % [_quest_name(event["quest"]), int(event["objective"]) + 1, int(event["value"])]
		"questdelivered":
			stats["delivered"] += 1
			return "Missão entregue: %s" % _quest_name(event["quest"])
		"questrewarded":
			stats["rewarded"] += 1
			return "Recompensa: %s XP e %d Ouro" % [event["experience"], int(event["earned"])]
		"rewardwithheld":
			stats["withheld"] += 1
			return "Recompensa guardada (%s): nada foi perdido; resgate no diário (%s)" % [WITHHELD[event["reason"]], OS.get_keycode_string(journal_key)]
		"questabandoned":
			stats["abandoned"] += 1
			return "Missão abandonada: %s" % _quest_name(event["quest"])
	return ""
