extends Node
# NPCs, conversa e diário de missões no cliente (LOTE-049-A, EXPERIMENTAL). Só apresentação e pedidos: quem decide se a
# conversa abre, se a opção vale, se a missão foi aceita, cumprida ou paga é o Core. O que chega de lá (state.lore) é
# desenhado como veio; o que o jogador faz vira um comando (talk, choose, leave, abandon, claim) pelo sinal `ordered`.
#
# Contrato com a cena (region.gd): setup(model_script, looks), com os NPCs sob a própria camada (liberá-la os leva junto); show_lore(lore, hero_at) a cada estado;
# handle_key(event) -> bool; on_event(event) -> String (texto para a nota, ou ""); animate(delta). `avoid` (opcional) é o
# controle que o aviso e a conversa não podem cobrir (a barra de habilidades); eles ficam logo acima dele. `hud` (LOTE062,
# hud_layout.gd, dado antes do setup) diz onde a conversa e o diário nascem e quando a tela é compacta.
#
# LOTE-049-A-R1: os painéis param o clique (nada atrás deles recebe o mouse) e só são refeitos quando o que mostram muda;
# antes, cada estado do Core recriava os botões e o clique se perdia entre o pressionar e o soltar.
# LOTE054: a conversa, com a loja dentro, é uma janela do gerenciador (`windows`, dado por region.gd antes do setup): arrasta, vem para a
# frente e guarda o lugar na sessão. O diário, o aviso e o rastreador continuam como eram.
# LOTE060-B: com um artesão, a oficina (workshop_panel.gd) aparece na mesma conversa; o pedido em andamento é `craft`, dado por region.gd.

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
	"NO_PENDING_REWARD": "nenhuma recompensa guardada", "UNKNOWN_OFFER": "isso não é oferecido aqui", "ALREADY_LEARNED": "habilidade já aprendida",
	"ABILITY_LIMIT": "limite de habilidades atingido", "NOT_ENOUGH_GOLD": "Ouro insuficiente", "NOT_ENOUGH_ITEMS": "faltam itens",
	"STALE_REQUEST": "pedido repetido: já tinha sido atendido", "ITEM_IS_EQUIPPED": "está equipado", "ITEM_BOUND": "vinculado a você",
	"QUEST_ITEM": "reservado para uma missão", "ITEM_NOT_ACCEPTED": "não é comprado aqui"}
const SHOP_REASONS := {"INVENTORY_FULL": "inventário cheio", "GOLD_LIMIT": "Ouro no limite"}   # os que a barra de itens já tinha
const LORE_EVENTS := ["talked", "chose", "talkended", "questaccepted", "questprogressed", "questdelivered", "questrewarded",
	"rewardwithheld", "questabandoned", "abilitylearned", "itembought", "itemsold", "itemcrafted"]
const MAX_KEYS := 9                # teclas 1-9 na conversa: primeiro as opções, depois as lições, as mercadorias ou as receitas
const ShopPanel := preload("res://shop_panel.gd")
const WorkshopPanel := preload("res://workshop_panel.gd")
const CraftOrder := preload("res://craft_order.gd")
const UiWindows := preload("res://ui_windows.gd")
const UiWindow := preload("res://ui_window.gd")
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
	"options": 0, "journal": 0, "clicked": 0, "learned": 0, "tips": 0, "bought": 0, "sold": 0, "crafted": 0}
# LOTE052 (EXPERIMENTAL): o que os instrutores ensinam (state.trainer), com o preço, o que falta e o motivo da recusa, tudo do Core.
# As lições aparecem na conversa com quem as dá; pedir uma é o comando learn. A dica (GD63) só orienta: H a dispensa ou a traz de volta.
var tip_key: Key = KEY_H
var training := {}
var ability_names := {}            # id -> entrada do catálogo de habilidades (region.gd)
var item_names := {}               # id -> definição do item (region.gd)
var tip_dismissed := false
var lessons: VBoxContainer
# LOTE053 (EXPERIMENTAL): o comércio (state.merchant) e o Ouro do herói, do Core. A loja aparece na conversa com um mercador.
var commerce := {}
var gold := 0
var shop: ShopPanel
# LOTE060-B (EXPERIMENTAL): as receitas (state.crafting), do Core. A oficina aparece na conversa com quem as fabrica.
var crafting := {}
var craft: CraftOrder              # region.gd, antes do setup
var workshop: WorkshopPanel
var _keys_hint: Label
var avoid: Control                 # region.gd: a barra de habilidades
var windows: UiWindows             # region.gd: o gerenciador de janelas
var hud: Node                      # region.gd: hud_layout.gd (LOTE062)
var _fold: Button                  # recolher o rastreador, no modo compacto
var _folded := false
var _fold_choice := -1             # -1: automático (só quando não cabe); 0: aberto; 1: recolhido
var dialogue: UiWindow
var journal_stamp := 0             # quando o diário foi aberto, na ordem das janelas
var journal: PanelContainer
var tracker: PanelContainer
var prompt: Label
var nearest := ""                  # o NPC ao alcance mais perto do herói, segundo o Core ("near") e a distância desenhada
var _line: Label
var _choices: VBoxContainer
var _entries: VBoxContainer
var _scroll: ScrollContainer
var _tracker_title: Label
var _tracker_body: Label
var _hint_label: Label
var _shown_talk := ""              # assinatura da conversa desenhada: refaz os botões só quando ela muda
var _shown_journal := ""
var _shown_tracker := ""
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
	dialogue = UiWindow.new()
	dialogue.name = "Dialogue"
	dialogue.placement = _dialogue_spot
	dialogue.room = func() -> Vector2: return Vector2(INF, _floor_y() - _ceiling())
	dialogue.close_requested.connect(func() -> void: ordered.emit("leave", {}))   # quem encerra a conversa é o Core
	var box := dialogue.body
	_line = Label.new()
	_line.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_line.custom_minimum_size = Vector2(ShopPanel.WIDTH, 0)
	box.add_child(_line)
	_choices = VBoxContainer.new()
	box.add_child(_choices)
	lessons = VBoxContainer.new()
	lessons.name = "Lessons"
	box.add_child(lessons)
	shop = ShopPanel.new()
	shop.reasons = CODE_NAMES.merged(SHOP_REASONS)
	shop.asked.connect(func(type: String, extra: Dictionary) -> void: ordered.emit(type, extra))
	shop.pressed_button.connect(func() -> void: stats["clicked"] += 1)
	box.add_child(shop)
	workshop = WorkshopPanel.new()
	workshop.order = craft
	workshop.asked.connect(func(type: String, extra: Dictionary) -> void: ordered.emit(type, extra))
	workshop.pressed_button.connect(func() -> void: stats["clicked"] += 1)
	if craft != null:
		craft.changed.connect(workshop.paint_order)
	box.add_child(workshop)
	_keys_hint = Label.new()
	_keys_hint.text = "1-6 escolhe · Esc encerra"
	_keys_hint.theme_type_variation = "HintLabel"
	box.add_child(_keys_hint)
	dialogue.visible = false
	windows.add("dialogue", dialogue)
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
	tracker = _panel(layer, 10)
	tracker.name = "Tracker"
	var tbox := VBoxContainer.new()
	tbox.custom_minimum_size = Vector2(300, 0)
	tbox.mouse_filter = Control.MOUSE_FILTER_IGNORE
	tracker.add_child(tbox)
	var head := HBoxContainer.new()
	head.mouse_filter = Control.MOUSE_FILTER_IGNORE
	tbox.add_child(head)
	_tracker_title = Label.new()
	_tracker_title.add_theme_font_size_override("font_size", 15)
	_tracker_title.add_theme_color_override("font_color", Color(1.0, 0.86, 0.5))
	_tracker_title.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_tracker_title.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_tracker_title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	head.add_child(_tracker_title)
	_fold = Button.new()
	_fold.name = "Fold"
	_fold.custom_minimum_size = Vector2(24, 20)
	_fold.focus_mode = Control.FOCUS_NONE
	_fold.visible = false
	_fold.pressed.connect(func() -> void:
		_fold_choice = 0 if _folded else 1
		_place())
	head.add_child(_fold)
	_tracker_body = Label.new()
	_tracker_body.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_tracker_body.custom_minimum_size = Vector2(290, 0)
	_tracker_body.mouse_filter = Control.MOUSE_FILTER_IGNORE
	tbox.add_child(_tracker_body)
	_hint_label = Label.new()
	_hint_label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_hint_label.custom_minimum_size = Vector2(290, 0)
	_hint_label.add_theme_color_override("font_color", Color(0.72, 0.9, 1.0))
	_hint_label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	tbox.add_child(_hint_label)
	tracker.visible = false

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
	panel.mouse_force_pass_scroll_events = false     # nem a roda muda o zoom através dele (LOTE062)
	layer.add_child(panel)
	panel.position = Vector2(margin, margin)
	return panel

func _exit_tree() -> void:
	if is_instance_valid(windows) and is_instance_valid(dialogue):   # a janela mora no gerenciador, mas vai embora com a camada
		windows.remove(dialogue)

# O fundo livre: logo acima do controle evitado.
func _floor_y() -> float:
	if avoid != null and is_instance_valid(avoid) and avoid.is_visible_in_tree():
		return avoid.get_global_rect().position.y - GAP
	return get_viewport().get_visible_rect().size.y - FLOOR_LIFT

# O lugar padrão da conversa: centrada acima da barra, à direita das barras do herói (hud_layout.gd).
func _dialogue_spot(size: Vector2) -> Vector2:
	return hud.dialogue_spot(size)

# Até onde a conversa pode subir. Arrastada, o lugar é do jogador e o limite é a tela.
func _ceiling() -> float:
	return EDGE if windows.moved.has("dialogue") else hud.ceiling_for(dialogue.natural_size().x)

# O aviso fica centrado logo acima do controle evitado; o diário rola antes de chegar lá. Chamado a cada quadro (a barra muda de
# altura com a barra de conjuração) e depois de cada estado.
func _place() -> void:
	if dialogue == null:
		return
	var view := get_viewport().get_visible_rect().size
	var floor_y := _floor_y()
	var top := _ceiling()
	if shop.visible:   # a lista da loja rola antes de a conversa sair da janela ou chegar à barra
		shop.fit(floor_y - top - (dialogue.natural_size().y - shop.list_height()))
	if workshop.visible:
		workshop.fit(floor_y - top - (dialogue.natural_size().y - workshop.list_height()))
	windows.arrange()
	if prompt.visible:
		prompt.reset_size()
		prompt.position = hud.prompt_spot(prompt.size, floor_y)   # LOTE062: nunca sobre o histórico
	if journal.visible:   # termina acima da barra e do aviso ou da conversa que dividam a mesma faixa horizontal
		var area: Rect2 = hud.journal_area()
		journal.position = area.position
		_journal_width(area.size.x - journal.get_theme_stylebox("panel").get_minimum_size().x)
		var bottom := floor_y
		var span := journal.get_global_rect()
		for item: Control in [prompt, dialogue]:
			if item == dialogue and windows.moved.has("dialogue"):
				continue   # o jogador escolheu o lugar da conversa: o diário não encolhe por ela
			var rect := item.get_global_rect()
			if item.visible and rect.position.x < span.end.x and rect.end.x > span.position.x:
				bottom = minf(bottom, rect.position.y - GAP)
		var chrome := journal.get_combined_minimum_size().y - _scroll.custom_minimum_size.y
		var room := maxf(bottom - journal.position.y - chrome, MIN_SCROLL)
		_scroll.custom_minimum_size.y = clampf(_entries.get_combined_minimum_size().y, 0.0, room)
		journal.reset_size()
	if tracker != null and _shown_tracker != "":
		tracker.visible = true
		var at := Vector2(maxf(EDGE, view.x - tracker.size.x - EDGE), EDGE)
		# LOTE056: o minimapa fica no canto; o rastreador desce para baixo dele enquanto dividirem o lugar.
		var corner: Control = windows.windows.get("minimap")
		if corner != null and corner.visible and corner.get_global_rect().intersects(Rect2(at, tracker.size)):
			at.y = corner.get_global_rect().end.y + GAP
		_fold_tracker(floor_y - at.y)
		tracker.reset_size()
		tracker.position = Vector2(maxf(EDGE, view.x - tracker.size.x - EDGE), at.y)
		# LOTE062: o diário aberto já mostra as missões; numa tela estreita o rastreador cede o lugar a ele.
		if journal.visible and journal.get_global_rect().intersects(tracker.get_global_rect()):
			tracker.visible = false

# No compacto, o que não cabe acima da barra se recolhe: primeiro a dica, depois os objetivos. O botão manda no automático.
func _fold_tracker(room: float) -> void:
	var head: Control = _tracker_title.get_parent()
	var short := tracker.get_theme_stylebox("panel").get_minimum_size().y + head.get_combined_minimum_size().y \
		+ _tracker_body.get_combined_minimum_size().y + GAP
	var full := short + _hint_label.get_combined_minimum_size().y + GAP
	var compact: bool = hud.compact
	_folded = compact and (_fold_choice == 1 or (_fold_choice == -1 and short > room))
	_fold.visible = compact
	_fold.text = "+" if _folded else "−"
	_fold.tooltip_text = "Mostrar a missão" if _folded else "Recolher a missão"
	_fold.accessibility_name = _fold.tooltip_text
	_tracker_body.visible = not _folded
	_hint_label.visible = not _folded and not (compact and _fold_choice == -1 and full > room)

func _journal_width(free: float) -> void:
	var page: Control = journal.get_child(0)
	var wide := clampf(free, 220.0, 360.0)
	if page.custom_minimum_size.x == wide:
		return
	page.custom_minimum_size.x = wide
	for child in _entries.get_children():
		if child is Label:
			child.custom_minimum_size.x = wide - 20.0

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
		prompt.text = "%s ou clique — falar com %s" % [OS.get_keycode_string(talk_key), npcs[nearest]["spec"]["name"]]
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
	for role in spec.get("roles", []):   # LOTE061: um papel pode ter aparência própria, sem mudar o cenário
		look = _looks.get("roles", {}).get(role, look)
	var model: Variant = _model_script.new()
	model.build(node, look)
	if look.has("apron"):
		_apron(model, look["apron"])
	var name_tag := _tag(spec["name"], NAME_HEIGHT, 40, Color(0.95, 0.92, 0.8))
	node.add_child(name_tag)
	var mark := _tag("", MARK_HEIGHT, 96, Color.WHITE)
	node.add_child(mark)
	npcs[spec["id"]] = {"spec": spec, "node": node, "model": model, "name": name_tag, "mark": mark}

# LOTE061: o avental do artesão, uma forma além da cor. Vai no ponto "chest_front" do modelo; um modelo sem esse ponto fica sem ele.
func _apron(model: Variant, color: Array) -> void:
	var attachments: Variant = model.get("attachments")
	if not (attachments is Dictionary and attachments.has("chest_front")):
		return
	var paint := StandardMaterial3D.new()
	paint.albedo_color = Color(color[0], color[1], color[2])
	paint.roughness = 0.9
	for piece in [["bib", Vector3(0.24, 0.26, 0.02), Vector3(0.0, -0.05, 0.005)], ["skirt", Vector3(0.36, 0.46, 0.02), Vector3(0.0, -0.41, 0.005)]]:
		var box := BoxMesh.new()
		box.size = piece[1]
		var part := MeshInstance3D.new()
		part.name = "Apron_" + piece[0]
		part.mesh = box
		part.material_override = paint
		part.position = piece[2]
		attachments["chest_front"].add_child(part)

func _tag(text: String, height: float, size: int, color: Color) -> Label3D:
	var tag := Label3D.new()
	tag.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	tag.no_depth_test = true
	tag.text = text
	tag.font_size = size
	tag.pixel_size = 0.005
	tag.outline_size = 10
	tag.modulate = color
	tag.add_to_group("world_text")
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
		shop.close()
		workshop.close()
		return
	if trades_with(talk["npc"]):
		shop.item_names = item_names
		shop.show_shop(commerce, gold, talk["options"].size() + 1)
	else:
		shop.close()
	if works_with(talk["npc"]):
		workshop.item_names = item_names
		workshop.show_workshop(crafting, talk["npc"], talk["options"].size() + 1)
	else:
		workshop.close()
	var offers := offers_of(talk["npc"])
	var signature := JSON.stringify([talk["npc"], talk["name"], talk["text"], talk["options"], offers])
	if signature == _shown_talk:
		return   # o mesmo nó: os botões ficam, e um clique em andamento chega ao botão que foi pressionado
	_shown_talk = signature
	dialogue.title_label.text = talk["name"]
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
	for child in lessons.get_children():
		lessons.remove_child(child)
		child.queue_free()
	for offer in offers:
		var button := Button.new()
		button.name = "learn-" + offer["id"]
		button.text = "%d. %s" % [index, lesson_text(offer)]
		button.alignment = HORIZONTAL_ALIGNMENT_LEFT
		button.focus_mode = Control.FOCUS_NONE
		button.tooltip_text = ability_names.get(offer["ability"], {}).get("description", "")
		if offer["refusal"] != "":   # em tom secundário, mas legível e ainda clicável: quem recusa, e diz por quê, é o Core
			button.add_theme_color_override("font_color", UiWindows.UiTheme.MUTED)
		var id: String = offer["id"]
		button.pressed.connect(func() -> void:
			stats["clicked"] += 1
			learn(id))
		lessons.add_child(button)
		index += 1
	_keys_hint.text = "1-%d escolhe · Esc encerra" % (clampi(index - 1, 1, MAX_KEYS) if not offers.is_empty() else 6)
	if shop.visible:
		_keys_hint.text = "1-9 escolhe · V compra/venda · +/− e M quantidade · Enter negocia · Esc encerra"
	elif workshop.visible:
		_keys_hint.text = "1-9 escolhe · Enter fabrica uma vez · Esc encerra"

# O balcão está aberto com este NPC (só o Core o abre, com a conversa).
func trades_with(npc: String) -> bool:
	return commerce.get("counter") != null and commerce["counter"]["npc"] == npc

# Este NPC tem receitas no cenário (quem pode fabricar, e quando, é do Core).
func works_with(npc: String) -> bool:
	return crafting.get("recipes", []).any(func(r: Dictionary) -> bool: return r["npc"] == npc)

func offers_of(npc: String) -> Array:
	return training.get("offers", []).filter(func(o: Dictionary) -> bool: return o["npc"] == npc)

func _ability_name(id: String) -> String:
	return ability_names.get(id, {}).get("name", id)

# "Aprender Fortificação — 10 Ouro · nível 2 · Ouro insuficiente": o preço e o que falta, como o Core mandou.
func lesson_text(offer: Dictionary) -> String:
	if offer["refusal"] == "ALREADY_LEARNED":
		return "%s — já aprendida" % _ability_name(offer["ability"])
	var price: Array[String] = []
	if int(offer["gold"]) > 0:
		price.append("%d Ouro" % int(offer["gold"]))
	for item in offer["items"]:
		price.append("%s %d/%d" % [item_names.get(item["item"], {}).get("name", item["item"]), mini(int(item["held"]), int(item["quantity"])), int(item["quantity"])])
	var text := "Aprender %s — %s" % [_ability_name(offer["ability"]), " + ".join(price) if not price.is_empty() else "sem custo"]
	if int(offer["level"]) > 1:
		text += " · nível %d" % int(offer["level"])
	match offer["refusal"]:
		"":
			pass
		"LEVEL_TOO_LOW":
			text += " · nível insuficiente"
		_:
			text += " · " + CODE_NAMES.get(offer["refusal"], offer["refusal"])
	return text

func learn(offer: String) -> void:
	ordered.emit("learn", {"offer": offer})

func toggle_tip() -> void:
	tip_dismissed = not tip_dismissed
	if not tip_dismissed:
		stats["tips"] += 1

# A dica do instrutor: ao lado de um que ainda tenha o que ensinar, ou de longe quando já dá para aprender algo. "" sem dica.
func _tip() -> String:
	if tip_dismissed:
		return ""
	var dismiss := " (%s dispensa a dica)" % OS.get_keycode_string(tip_key)
	if nearest != "" and offers_of(nearest).any(func(o: Dictionary) -> bool: return o["refusal"] != "ALREADY_LEARNED"):
		return "%s ensina habilidades: %s para ver preços e requisitos.%s" % [_npc_name(nearest), OS.get_keycode_string(talk_key), dismiss]
	for offer in training.get("offers", []):
		if offer["refusal"] == "":
			return "Você já pode aprender %s com %s.%s" % [_ability_name(offer["ability"]), _npc_name(offer["npc"]), dismiss]
	return ""

func choose(option: String) -> void:
	stats["options"] += 1
	ordered.emit("choose", {"option": option})

func _clicked(option: String) -> void:
	stats["clicked"] += 1
	choose(option)

func talk_to_nearest() -> bool:
	if nearest == "":
		return false
	talk_to(nearest)
	return true

# LOTE061: o clique pede a conversa com o personagem escolhido; quem confere o alcance e a abre é o Core.
func talk_to(id: String) -> void:
	ordered.emit("talk", {"npc": id})

# Ao alcance, segundo o Core (state.lore.markers).
func is_near(id: String) -> bool:
	return bool(lore.get("markers", {}).get(id, {}).get("near", false))

func toggle_journal() -> void:
	journal.visible = not journal.visible
	if journal.visible:
		stats["journal"] += 1
		journal_stamp = windows.touch()
		_fill_journal()
	_place()

func _fill_journal() -> void:
	var signature := JSON.stringify([lore.get("quests", []), item_names.size()])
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
			line.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
			line.custom_minimum_size = Vector2(journal.get_child(0).custom_minimum_size.x - 20.0, 0)
			_entries.add_child(line)
			continue
		var text := "%s — %s\n%s\nDe %s · entregar a %s" % [quest["name"], STATUS_NAMES[quest["status"]], quest["summary"], quest["giver"], quest["receiver"]]
		for objective in quest["objectives"]:
			var check := "✔" if int(objective["current"]) >= int(objective["count"]) else "·"
			text += "\n  %s %s (%s) %d/%d" % [check, objective["text"], KIND_NAMES[objective["kind"]], int(objective["current"]), int(objective["count"])]
		var reward: Dictionary = quest["reward"]
		var parts: Array[String] = ["%s XP" % reward["experience"], "%d Ouro" % int(reward["gold"])]
		for item in reward["items"]:
			parts.append("%s ×%d" % [item_names.get(item["item"], {}).get("name", item["item"]), int(item["quantity"])])
		text += "\n  Recompensa: " + ", ".join(parts)
		var entry := Label.new()
		entry.text = text
		entry.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		entry.custom_minimum_size = Vector2(journal.get_child(0).custom_minimum_size.x - 20.0, 0)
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
		var offers := offers_of(lore["talk"]["npc"])
		if shop.visible and shop.handle_key(event):
			return true
		if workshop.visible and workshop.handle_key(event):
			return true
		if event.keycode >= KEY_1 and event.keycode <= (KEY_6 if offers.is_empty() and not shop.visible and not workshop.visible else KEY_9):
			var options: Array = lore["talk"]["options"]
			var index: int = event.keycode - KEY_1
			var goods := shop.listed() if shop.visible else []
			var recipes := workshop.listed() if workshop.visible else []
			if index < options.size():
				choose(options[index]["id"])
			elif index - options.size() < goods.size():
				shop.pick(shop.key_of(goods[index - options.size()]))
			elif index - options.size() < recipes.size():
				workshop.pick(recipes[index - options.size()]["id"])
			elif index - options.size() < offers.size():
				learn(offers[index - options.size()]["id"])
			return true
		if event.keycode == KEY_ESCAPE:
			ordered.emit("leave", {})
			return true
	if event.keycode == talk_key:
		talk_to_nearest()
		return true
	if event.keycode == tip_key and not training.is_empty():
		toggle_tip()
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

func _npc_name(id: String) -> String:
	if npcs.has(id):
		return npcs[id]["spec"]["name"]
	return id

func _has_weapon(hero: Dictionary) -> bool:
	for item in hero.get("inventory", {}).get("items", []):
		if item.get("slot") == "weapon":
			return true
	return false

func _has_item(hero: Dictionary, item_id: String) -> bool:
	for item in hero.get("inventory", {}).get("items", []):
		if item.get("item") == item_id:
			return true
	return false

func tracker_text() -> String:
	return "" if tracker == null else "%s\n%s" % [_tracker_title.text, _tracker_body.text]

func hint_text() -> String:
	return "" if _hint_label == null else _hint_label.text

# Rastreador da missão ativa e dica contextual (LOTE-050-B): apenas leitura do estado do Core.
func update_guidance(hero: Dictionary, ground_count: int, revival_ticks: int) -> void:
	if tracker == null:
		return
	var quests: Array = lore.get("quests", [])
	var tracked: Variant = null
	for target_status in ["ready", "pending", "active"]:
		for q in quests:
			if q["status"] == target_status:
				tracked = q
				break
		if tracked != null:
			break
	var available: Variant = null
	var done_count := 0
	for q in quests:
		if q["status"] == "done":
			done_count += 1
		elif available == null and q["status"] == "available":
			available = q
	var title := "Missão ativa"
	var body := ""
	if tracked != null:
		title = "%s (%s)" % [tracked["name"], STATUS_NAMES[tracked["status"]]]
		var lines: Array[String] = []
		for obj in tracked["objectives"]:
			var cur := int(obj["current"])
			var cnt := int(obj["count"])
			var mark := "✔" if cur >= cnt else "·"
			lines.append("%s %s (%d/%d)" % [mark, obj["text"], mini(cur, cnt), cnt])
		if tracked["status"] == "ready":
			lines.append("Entregar a: %s" % _npc_name(tracked["receiver"]))
		elif tracked["status"] == "pending":
			lines.append("Recompensa guardada: resgate no diário (%s)" % OS.get_keycode_string(journal_key))
		else:
			lines.append("Entrega: %s" % _npc_name(tracked["receiver"]))
		body = "\n".join(lines)
	elif available != null:
		title = "Próxima missão: %s" % available["name"]
		body = "Fale com %s (%s) para aceitar." % [_npc_name(available["giver"]), OS.get_keycode_string(talk_key)]
	elif not quests.is_empty() and done_count == quests.size():
		title = "Jornada do Vale concluída!"
		body = "Missões concluídas: %d/%d" % [done_count, quests.size()]
	else:
		title = "Vale dos Primeiros Passos"
		body = "Explore o acampamento e fale com %s (%s)." % [_npc_name("ilda"), OS.get_keycode_string(talk_key)]

	var hint := ""
	if revival_ticks > 0:
		hint = "Caído: aguarde a volta ao ponto seguro."
	elif dialogue.visible:
		hint = "Escolha o item e a quantidade; V troca entre comprar e vender · Esc fecha." if shop.visible \
			else "Confira os materiais e use Fabricar (ou Enter) · Esc fecha." if workshop.visible else "Escolha uma opção (1-6 ou clique) · Esc fecha."
	elif nearest != "" and lore.get("markers", {}).get(nearest, {}).get("marker", "") in ["available", "ready"]:
		hint = "Perto de %s: pressione %s para falar." % [_npc_name(nearest), OS.get_keycode_string(talk_key)]
	elif not _has_weapon(hero) and _has_item(hero, "short-blade"):
		hint = "Dica: pressione F para equipar sua arma (ou I para inventário)."
	elif _tip() != "":
		hint = _tip()
	elif tracked != null and tracked["status"] == "ready":
		hint = "Missão pronta! Volte até %s (%s)." % [_npc_name(tracked["receiver"]), OS.get_keycode_string(talk_key)]
	elif tracked != null and tracked["status"] == "pending":
		hint = "Libere espaço no inventário (I) e resgate no diário (%s)." % OS.get_keycode_string(journal_key)
	elif tracked != null and tracked["status"] == "active" and ground_count > 0:
		var needs_collect := false
		for obj in tracked["objectives"]:
			if obj["kind"] == "collect" and int(obj["current"]) < int(obj["count"]):
				needs_collect = true
				break
		hint = "Dica: clique no item no chão ou pressione Z para coletar." if needs_collect else "WASD move · Tab/clique alvo · Espaço/Q/1-7 ataca."
	elif str(hero.get("level", "1")) == "1" and done_count >= 1 and done_count < quests.size():
		hint = "Dica: alcance o nível 2 derrotando slimes no prado."
	elif nearest != "" and commerce.get("offers", []).any(func(o: Dictionary) -> bool: return o["npc"] == nearest):
		hint = "%s compra e vende: %s para negociar." % [_npc_name(nearest), OS.get_keycode_string(talk_key)]
	elif nearest != "" and works_with(nearest):
		hint = "%s fabrica itens: %s para abrir a oficina." % [_npc_name(nearest), OS.get_keycode_string(talk_key)]
	elif nearest != "":
		hint = "Pressione %s para falar com %s." % [OS.get_keycode_string(talk_key), _npc_name(nearest)]
	else:
		hint = "WASD move · Tab/clique alvo · Espaço/Q/1-7 ataca · I inventário."

	var signature := JSON.stringify([title, body, hint])
	if signature != _shown_tracker:
		_shown_tracker = signature
		_tracker_title.text = title
		_tracker_body.text = body
		_hint_label.text = hint
	_place()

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
		"abilitylearned":
			stats["learned"] += 1
			return "Habilidade aprendida: %s (Ouro: %s)" % [_ability_name(event["ability"]), event["gold"]]
		"itembought":
			stats["bought"] += 1
			return "Compra: %s ×%d por %d Ouro (saldo: %s)" % [shop.item_name(event["item"]), int(event["quantity"]), int(event["total"]), event["gold"]]
		"itemsold":
			stats["sold"] += 1
			return "Venda: %s ×%d por %d Ouro (saldo: %s)" % [shop.item_name(event["item"]), int(event["quantity"]), int(event["total"]), event["gold"]]
		"itemcrafted":
			stats["crafted"] += 1
			workshop.item_names = item_names
			return "Fabricado: %s ×%d" % [workshop.item_name(event["item"]), int(event["quantity"])]
	return ""
