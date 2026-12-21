extends Node
# NPCs, conversa e diário de missões no cliente (LOTE-049-A, EXPERIMENTAL). Só apresentação e pedidos: quem decide se a
# conversa abre, se a opção vale, se a missão foi aceita, cumprida ou paga é o Core. O que chega de lá (state.lore) é
# desenhado como veio; o que o jogador faz vira um comando (talk, choose, leave, abandon, claim) pelo sinal `ordered`.
#
# Contrato com a cena (region.gd): setup(model_script, looks), com os NPCs sob a própria camada (liberá-la os leva junto); show_lore(lore, hero_at) a cada estado;
# handle_key(event) -> bool; on_event(event) -> String (texto para a nota, ou ""); animate(delta). `avoid` (opcional) é o
# controle que o aviso e a conversa não podem cobrir (a barra de habilidades); eles ficam logo acima dele.
#
# LOTE-049-A-R1: os painéis param o clique (nada atrás deles recebe o mouse) e só são refeitos quando o que mostram muda;
# antes, cada estado do Core recriava os botões e o clique se perdia entre o pressionar e o soltar.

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
const GAP := 8.0                   # px entre o aviso (ou a conversa) e o controle evitado
const EDGE := 12.0                 # px mínimos até a borda da janela
const FLOOR_LIFT := 120.0          # px do fundo quando não há controle a evitar
const MIN_SCROLL := 60.0           # px mínimos da lista do diário numa janela muito baixa

var talk_key: Key = KEY_T
var journal_key: Key = KEY_J
var npcs := {}                     # id -> {"spec", "node", "model", "name", "mark"}
var lore := {}                     # o último state.lore
var stats := {"talked": 0, "chose": 0, "ended": 0, "accepted": 0, "progressed": 0, "delivered": 0, "rewarded": 0, "withheld": 0, "abandoned": 0,
	"options": 0, "journal": 0, "clicked": 0}
var avoid: Control                 # region.gd: a barra de habilidades
var dialogue: PanelContainer
var journal: PanelContainer
var prompt: Label
var nearest := ""                  # o NPC ao alcance mais perto do herói, segundo o Core ("near") e a distância desenhada
var _speaker: Label
var _line: Label
var _choices: VBoxContainer
var _entries: VBoxContainer
var _scroll: ScrollContainer
var _shown_talk := ""              # assinatura da conversa desenhada: refaz os botões só quando ela muda
var _shown_journal := ""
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
	dialogue = _panel(layer, 10)   # o lugar vem de _place()
	dialogue.name = "Dialogue"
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
	journal = _panel(layer, 10)
	journal.name = "Journal"
	journal.position.y = 150
	var page := VBoxContainer.new()
	page.custom_minimum_size = Vector2(360, 0)
	journal.add_child(page)
	var title := Label.new()
	title.text = "Missões (%s fecha)" % OS.get_keycode_string(journal_key)
	title.add_theme_font_size_override("font_size", 18)
	page.add_child(title)
	_scroll = ScrollContainer.new()   # muitas missões ou janela baixa: o diário rola em vez de descer sobre a barra
	_scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	page.add_child(_scroll)
	_entries = VBoxContainer.new()
	_entries.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_scroll.add_child(_entries)
	journal.visible = false
	prompt = Label.new()
	prompt.name = "Prompt"
	prompt.add_theme_font_size_override("font_size", 18)
	prompt.add_theme_color_override("font_outline_color", Color.BLACK)
	prompt.add_theme_constant_override("outline_size", 6)
	prompt.mouse_filter = Control.MOUSE_FILTER_IGNORE
	layer.add_child(prompt)
	prompt.visible = false

func _panel(layer: CanvasLayer, margin: int) -> PanelContainer:
	var panel := PanelContainer.new()
	var style := StyleBoxFlat.new()
	style.bg_color = Color(0.08, 0.09, 0.12, 0.88)
	style.border_color = Color(0.75, 0.62, 0.32, 0.9)
	style.set_border_width_all(2)
	style.set_corner_radius_all(6)
	style.set_content_margin_all(10)
	panel.add_theme_stylebox_override("panel", style)
	panel.mouse_filter = Control.MOUSE_FILTER_STOP   # um clique no painel não escolhe alvo, não ataca nem coleta atrás dele
	layer.add_child(panel)
	panel.position = Vector2(margin, margin)
	return panel

# O aviso e a conversa ficam centrados logo acima do controle evitado; o diário rola antes de chegar lá. Chamado a cada
# quadro (a barra muda de altura com a barra de conjuração) e depois de cada estado.
func _place() -> void:
	if dialogue == null:
		return
	var view := get_viewport().get_visible_rect().size
	var floor_y := view.y - FLOOR_LIFT
	if avoid != null and is_instance_valid(avoid) and avoid.is_visible_in_tree():
		floor_y = avoid.get_global_rect().position.y - GAP
	for item: Control in [prompt, dialogue]:
		if item.visible:
			item.reset_size()
			item.position = Vector2(roundf((view.x - item.size.x) / 2.0), maxf(EDGE, floor_y - item.size.y))
	if journal.visible:   # termina acima da barra e do aviso ou da conversa que dividam a mesma faixa horizontal
		var bottom := floor_y
		var span := journal.get_global_rect()
		for item: Control in [prompt, dialogue]:
			var rect := item.get_global_rect()
			if item.visible and rect.position.x < span.end.x and rect.end.x > span.position.x:
				bottom = minf(bottom, rect.position.y - GAP)
		var chrome := journal.get_combined_minimum_size().y - _scroll.custom_minimum_size.y
		var room := maxf(bottom - journal.position.y - chrome, MIN_SCROLL)
		_scroll.custom_minimum_size.y = clampf(_entries.get_combined_minimum_size().y, 0.0, room)
		journal.reset_size()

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
	_place()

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
	_place()

func _show_dialogue(talk: Variant) -> void:
	dialogue.visible = talk is Dictionary
	if not dialogue.visible:
		_shown_talk = ""
		return
	var signature := JSON.stringify([talk["npc"], talk["name"], talk["text"], talk["options"]])
	if signature == _shown_talk:
		return   # o mesmo nó: os botões ficam, e um clique em andamento chega ao botão que foi pressionado
	_shown_talk = signature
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
		button.pressed.connect(func() -> void: _clicked(id))
		_choices.add_child(button)
		index += 1

func choose(option: String) -> void:
	stats["options"] += 1
	ordered.emit("choose", {"option": option})

func _clicked(option: String) -> void:
	stats["clicked"] += 1
	choose(option)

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
	_place()

func _fill_journal() -> void:
	var signature := JSON.stringify(lore.get("quests", []))
	if signature == _shown_journal and _entries.get_child_count() > 0:
		return   # nada mudou: os botões ficam, e o clique em "Abandonar" ou "Resgatar" não se perde
	_shown_journal = signature
	for child in _entries.get_children():
		_entries.remove_child(child)
		child.queue_free()
	var listed := 0
	for quest in lore.get("quests", []):
		listed += 1
		if quest["status"] == "done":   # LOTE-049-A-R1: concluída numa linha, para o que ainda pede ação caber sem rolar
			var line := Label.new()
			line.text = "%s — %s" % [quest["name"], STATUS_NAMES["done"]]
			line.modulate = Color(1, 1, 1, 0.7)
			_entries.add_child(line)
			continue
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
			_entries.add_child(_action("Abandonar", "abandon", id))
		elif quest["status"] == "pending":
			_entries.add_child(_action("Resgatar recompensa", "claim", id))
	if listed == 0:
		var empty := Label.new()
		empty.text = "Nenhuma missão por enquanto."
		_entries.add_child(empty)

func _action(text: String, type: String, quest: String) -> Button:
	var button := Button.new()
	button.text = text
	button.name = "%s-%s" % [type, quest]
	button.focus_mode = Control.FOCUS_NONE
	button.pressed.connect(func() -> void:
		stats["clicked"] += 1
		ordered.emit(type, {"quest": quest}))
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
