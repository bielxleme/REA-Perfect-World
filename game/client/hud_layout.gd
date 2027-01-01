extends Node
# Layout responsivo do HUD da região (LOTE062, EXPERIMENTAL). Só apresentação: arruma os controles que já existem em zonas, escolhe
# entre o modo normal e o compacto e a escala da interface, diz às janelas onde nascer e separa o que é do jogador do que é
# técnico. Não envia comando, não lê o Core além do que a cena já recebeu e não guarda nada em disco. A fundação é a do LOTE054
# (ui_theme.gd, ui_window.gd, ui_windows.gd); não há editor nem personalização de HUD.
#
# Zonas (revisão visual): estado do herói compacto no alto à esquerda e, abaixo dele, os alertas; histórico no canto inferior
# esquerdo (hud_history.gd); alvo no alto ao centro; minimapa e rastreador à direita; barra embaixo.
# Janelas: a posição automática nunca cobre o estado, os alertas nem a barra de habilidades; arrastar continua livre; o histórico
# fica por baixo delas. Abaixo do tamanho mínimo (só possível numa área útil pequena ou nas execuções automáticas) vale caber na tela.

const UiWindow := preload("res://ui_window.gd")
const HudHistory := preload("res://hud_history.gd")

const MIN_CLIENT := Vector2i(800, 576)         # área interna da janela; a moldura do sistema fica por fora
const COMPACT_BELOW := Vector2(1280, 720)
const EDGE := 8.0
const GAP := 8.0
# Escala da interface (content_scale_factor): 1,25 só quando a janela dá 1280×720 lógicos com folga de modo normal (1600×900 em
# diante); nunca mais que isso sem avaliação em tela maior. Os textos do mundo não dependem dela (world_text.gd).
const SCALE_FROM := Vector2i(1600, 900)
const SCALE_UP := 1.25
const STATUS_WIDTH := 232.0                    # px das barras de vida, energia e XP
const BAR_HEIGHT := {"health": 17.0, "energy": 17.0, "experience": 14.0}
const BAR_COLOR := {"health": Color("b4303a"), "energy": Color("2f66c4"), "experience": Color("6e5c34")}
const ALERT_TEXT := 266.0                      # px do texto dos alertas
const ALERT_PANEL := ALERT_TEXT + 14.0
const HISTORY_BESIDE := 300.0                  # ao lado da barra quando sobra isto; senão, acima dela
const HISTORY_WIDEST := 440.0
const HISTORY_ABOVE := 360.0
const SLOT := {false: Vector2(112, 66), true: Vector2(108, 66)}   # a mesma altura: o atalho tem a própria faixa
const SLOT_FLOOR := 72.0                       # px: o botão de habilidade mais estreito
const SLOT_GAP := 4.0
const BREAKS := TextServer.BREAK_MANDATORY | TextServer.BREAK_WORD_BOUND | TextServer.BREAK_ADAPTIVE   # como o AUTOWRAP_WORD_SMART
const REFUSAL_MS := 10000                      # quanto uma recusa fica em destaque, mesmo que outros avisos cheguem
# Pedidos que, atendidos pelo Core, trocam a sessão: encerram os alertas críticos. Fora isso, cada um sai só pela própria operação.
const RENEWS := ["connect", "restart", "load", "recover", "continue", "migrate"]
const ALSO := {"load": ["save"], "recover": ["save"], "continue": ["autosave"]}   # gravar no lugar também acaba com "não há save"
# O pedido, como quem joga o entende (só a apresentação; o texto técnico fica no F3). Todos no masculino, pela frase que os usa.
const ACTIONS := {"move": "o último movimento", "advance": "o avanço do mundo", "save": "o salvamento", "autosave": "o salvamento automático",
	"load": "o carregamento", "recover": "o carregamento de recuperação", "continue": "o carregamento do autosave",
	"migrate": "o pedido de conversão do save", "restart": "o reinício", "connect": "o início do jogo", "craft": "o pedido de fabricação",
	"cast": "o uso da habilidade", "attack": "o ataque", "stop": "o pedido de parar", "buy": "o pedido de compra", "sell": "o pedido de venda"}
const SAVED := {"salvo": "Jogo salvo.", "carregado": "Jogo carregado.", "recuperado": "Save recuperado.", "autosave": "Progresso salvo.",
	"continue": "Autosave carregado.", "migrate": "Save convertido."}
# Recusas de save sem nomes de slot nem códigos (esses ficam no F3): [frase do alerta, o que fazer e o que se arrisca, no F4].
# A chave é "operação/código"; "/código" vale para as demais operações.
const OVERWRITE := ["Não foi salvo: há um save que esta sessão não carregou. F9 carrega · Shift+F5 substitui.",
	"F9 carrega o save que já existe: o que não foi salvo nesta sessão se perde.\nShift+F5 grava esta sessão por cima: o jogo passa a carregar a nova gravação, e o save anterior não volta pelo jogo."]
const OLDER_ONLY := "O F7 converte só saves da versão imediatamente anterior; um mais antigo precisa ser convertido nela primeiro."
const SAVE_REFUSALS := {
	"/SAVE_CONFLICT": OVERWRITE,
	"migrate/SAVE_CONFLICT": ["Nada foi convertido: já há um save no destino. F9 carrega esse save.",
		"O F7 nunca sobrescreve. F9 carrega o save do destino: o que não foi salvo nesta sessão se perde. O save antigo continua intacto."],
	"migrate/SAVE_NOT_FOUND": ["Não há save antigo para o F7 converter.", ""],
	"migrate/SAVE_OTHER_SCENARIO": ["Nada foi convertido: o save antigo é de outro cenário ou de uma versão que o F7 não converte.", ""],
	"continue/SAVE_NOT_FOUND": ["Nenhum autosave encontrado.", "F9 carrega o que foi salvo com F5, se houver: o que não foi salvo nesta sessão se perde."],
	"/SAVE_NOT_FOUND": ["Não há jogo salvo para carregar.", "F5 salva o jogo como ele está agora."],
	"/SAVE_NEEDS_MIGRATION": ["Esse save é de uma versão anterior. F7 converte uma cópia.", "O save original não é alterado."],
	"/SAVE_CORRUPTED": ["A gravação está danificada. Pressione F8 para tentar recuperar uma cópia anterior.",
		"O F8 tenta recuperar uma cópia íntegra da gravação manual, não do autosave.\nA recuperação depende de existir uma cópia íntegra. O que foi alterado depois da gravação recuperada pode se perder."]}
const NO_REPEAT := "Nada é repetido sozinho: confira o que aconteceu antes de tentar de novo."

var scene: Node3D                    # region.gd
var compact := false
var vitals: PanelContainer           # o estado do herói
var alarm: PanelContainer            # os alertas, à parte
var history: HudHistory
var help_button: Button
var chips: Label                     # só o estado que importa agora
var core_alert: Label
var alerts: Label                    # os alertas que cabem, sempre inteiros
var more_button: Button              # quantos não couberam; abre a lista completa
var help_window: UiWindow
var tech_window: UiWindow
var alerts_window: UiWindow
var help_key: Key = KEY_F1
var tech_key: Key = KEY_F3
var alerts_key: Key = KEY_F4
var refusal_ms := REFUSAL_MS
var criticals: Array[String] = []    # ficam até a situação se resolver (ver resolved)
var _origin := {}                    # texto do alerta crítico -> [operação, natureza]
var refusals: Array = []             # [texto, prazo em ms]
var active: Array[String] = []       # os alertas como o jogador os lê, críticos primeiro e os mais novos antes
var _raw: Array[String] = []         # os mesmos, como foram anotados, na mesma ordem (painel técnico)
var hidden_alerts := 0               # quantos de `active` estão só na lista completa
var minimum := Vector2i.ZERO         # o mínimo aplicado; zero nas execuções automáticas
var _column: VBoxContainer
var _alert_column: VBoxContainer
var _help_label: Label
var _tech_label: Label
var _alerts_label: Label
var _sized := false
var _slot := Vector2.ZERO
var _scaled_for := Vector2i(-1, -1)  # o tamanho de janela para o qual a escala foi escolhida
var _codes := RegEx.create_from_string("\\s*\\(([A-Z]+_)+[A-Z0-9_]+\\)$")
var _bare_code := RegEx.create_from_string("^[A-Z0-9_]*$")
var _any_code := RegEx.create_from_string("\\b[A-Z]{2,}(_[A-Z0-9]+)+\\b")
var _save_code := RegEx.create_from_string("^recusado: (?:.*\\()?(SAVE_[A-Z_]+)\\)?$")
var _saved := RegEx.create_from_string("^(salvo|carregado|recuperado|autosave|continue|migrate): .*, revisão \\d+( \\(estragadas: .*\\))?$")

func setup(owner_scene: Node3D) -> void:
	scene = owner_scene
	process_priority = -1   # antes da cena e das janelas, que usam as zonas do mesmo quadro
	help_key = OS.find_keycode_from_string(str(scene._cfg("keys", "help", "F1")))
	tech_key = OS.find_keycode_from_string(str(scene._cfg("keys", "technical", "F3")))
	alerts_key = OS.find_keycode_from_string(str(scene._cfg("keys", "alerts", "F4")))
	_build_vitals()
	scene.status_label.visible = false   # estado do Core: só no painel técnico (F3); as falhas aparecem nos alertas
	scene.target_panel.set_anchors_preset(Control.PRESET_TOP_LEFT)
	scene.target_panel.mouse_filter = Control.MOUSE_FILTER_STOP   # tem fundo: consome o clique e a roda
	scene.target_panel.mouse_force_pass_scroll_events = false
	# Exceção explícita nas execuções automáticas (--report): elas impõem tamanhos abaixo do mínimo de propósito, para conferir
	# que nada se perde fora dele. A regra do mínimo é conferida à parte pela suíte "hud".
	if not scene.options.has("report"):
		apply_minimum()
	_apply_scale()
	update()

func _exit_tree() -> void:
	get_tree().root.content_scale_factor = 1.0

# --- Tamanho mínimo e escala ---

# O mínimo é da área interna. Numa área útil do sistema menor que ele mais a moldura, vale o que cabe.
static func minimum_for(usable: Vector2i, chrome: Vector2i) -> Vector2i:
	if usable.x <= 0 or usable.y <= 0:
		return MIN_CLIENT   # o sistema não informou a área útil
	return MIN_CLIENT.min((usable - chrome.max(Vector2i.ZERO)).max(Vector2i.ONE))

func apply_minimum() -> void:
	var screen := DisplayServer.window_get_current_screen()
	var chrome := DisplayServer.window_get_size_with_decorations() - DisplayServer.window_get_size()
	minimum = minimum_for(DisplayServer.screen_get_usable_rect(screen).size, chrome)
	get_tree().root.min_size = minimum

static func scale_for(window: Vector2i) -> float:
	return SCALE_UP if window.x >= SCALE_FROM.x and window.y >= SCALE_FROM.y else 1.0

# Só quando o tamanho da janela muda: entre uma mudança e outra o fator não é reescrito.
func _apply_scale() -> void:
	var root := get_tree().root
	if root.size != _scaled_for:
		_scaled_for = root.size
		root.content_scale_factor = scale_for(root.size)

# --- Montagem ---

static func _box(fill: Color, border: Color, width: int, padding: float) -> StyleBoxFlat:
	var style := StyleBoxFlat.new()
	style.bg_color = fill
	style.border_color = border
	style.set_border_width_all(width)
	style.set_corner_radius_all(6)
	style.set_content_margin_all(padding)
	return style

func _panel(layer: Node, part_name: String, style: StyleBoxFlat) -> PanelContainer:
	var panel := PanelContainer.new()
	panel.name = part_name
	panel.add_theme_stylebox_override("panel", style)
	panel.mouse_filter = Control.MOUSE_FILTER_STOP     # painel com fundo consome o clique e a roda
	panel.mouse_force_pass_scroll_events = false
	layer.add_child(panel)
	return panel

func _text(label: Label, size: int, color: Color) -> Label:
	label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	label.add_theme_font_size_override("font_size", size)
	label.add_theme_color_override("font_color", color)
	return label

# A coluna do main.gd é remontada em dois painéis; os mesmos nós seguem em scene.title, bars, info, status_label e log_label.
func _build_vitals() -> void:
	var box: Control = scene.title.get_parent()
	var layer := box.get_parent()
	vitals = _panel(layer, "Vitals", _box(Color(0.078, 0.11, 0.16, 0.94), Color("a3895b"), 2, 7))
	vitals.position = Vector2(EDGE, EDGE)
	_column = VBoxContainer.new()
	_column.add_theme_constant_override("separation", 3)
	_column.custom_minimum_size.x = STATUS_WIDTH
	vitals.add_child(_column)
	var head := HBoxContainer.new()
	head.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_column.add_child(head)
	scene.title.reparent(head, false)
	_text(scene.title, 15, Color("eac47c")).size_flags_horizontal = Control.SIZE_EXPAND_FILL
	help_button = Button.new()
	help_button.name = "Help"
	help_button.text = "%s ajuda" % OS.get_keycode_string(help_key)
	help_button.flat = true
	help_button.focus_mode = Control.FOCUS_NONE         # o teclado continua sendo do jogo
	help_button.tooltip_text = "Mostrar os controles (%s)" % OS.get_keycode_string(help_key)
	help_button.accessibility_name = help_button.tooltip_text
	help_button.add_theme_font_size_override("font_size", 11)
	help_button.add_theme_color_override("font_color", Color("94a3b8"))
	help_button.size_flags_vertical = Control.SIZE_SHRINK_BEGIN
	help_button.pressed.connect(toggle_help)
	head.add_child(help_button)
	for key in scene.bars:
		var bar: ProgressBar = scene.bars[key]["bar"]
		bar.reparent(_column, false)
		bar.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
		bar.custom_minimum_size = Vector2(STATUS_WIDTH, BAR_HEIGHT.get(key, 17.0))
		var color: Color = BAR_COLOR.get(key, Color("2f66c4"))
		bar.add_theme_stylebox_override("background", _box(Color("10151f"), Color("52647d"), 1, 0))
		bar.add_theme_stylebox_override("fill", _box(color, color.lightened(0.25), 1, 0))
		var caption: Label = scene.bars[key]["text"]
		caption.add_theme_font_size_override("font_size", 12)
		caption.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.85))
		caption.add_theme_constant_override("outline_size", 4)
	chips = _text(Label.new(), 12, Color("cbd5e1"))
	chips.name = "State"
	chips.custom_minimum_size.x = STATUS_WIDTH
	chips.visible = false
	_column.add_child(chips)
	# O texto completo do estado e os avisos corridos continuam mantidos pela cena, para o painel técnico; não são desenhados aqui.
	scene.info.reparent(_column, false)
	scene.info.visible = false
	scene.log_label.reparent(_column, false)
	scene.log_label.visible = false
	box.visible = false

	alarm = _panel(layer, "Alarm", _box(Color(0.25, 0.07, 0.07, 0.96), Color("f87171"), 2, 7))
	alarm.visible = false
	_alert_column = VBoxContainer.new()
	_alert_column.add_theme_constant_override("separation", 3)
	_alert_column.custom_minimum_size.x = ALERT_TEXT
	alarm.add_child(_alert_column)
	var warning := _text(Label.new(), 13, Color("fca5a5"))
	warning.text = "!  ATENÇÃO"
	_alert_column.add_child(warning)
	core_alert = _text(Label.new(), 13, Color("fde68a"))
	core_alert.name = "CoreAlert"
	core_alert.custom_minimum_size.x = ALERT_TEXT
	core_alert.visible = false
	_alert_column.add_child(core_alert)
	alerts = _text(Label.new(), 13, Color("f1f5f9"))    # nunca rola: o que está aqui nunca é cortado
	alerts.name = "Alerts"
	alerts.custom_minimum_size.x = ALERT_TEXT
	alerts.visible = false
	_alert_column.add_child(alerts)
	more_button = Button.new()
	more_button.name = "MoreAlerts"
	more_button.focus_mode = Control.FOCUS_NONE
	more_button.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
	more_button.tooltip_text = "Ler todos os alertas (%s)" % OS.get_keycode_string(alerts_key)
	more_button.accessibility_name = more_button.tooltip_text
	more_button.add_theme_font_size_override("font_size", 13)
	more_button.add_theme_color_override("font_color", Color("fde68a"))
	more_button.visible = false
	more_button.pressed.connect(toggle_alerts)
	_alert_column.add_child(more_button)
	var hint := _text(Label.new(), 12, Color("fecaca"))
	hint.text = "Explicação: %s · técnico: %s" % [OS.get_keycode_string(alerts_key), OS.get_keycode_string(tech_key)]
	_alert_column.add_child(hint)

	history = HudHistory.new()
	layer.add_child(history)

# O que a barra ou a camada da conversa não desenham e o clique não atravessa.
func solid_parts() -> Array:
	return [vitals, alarm, history]

func _window(id: String, title: String) -> UiWindow:
	var window := UiWindow.new()
	window.name = id.capitalize()
	window.title_label.text = title
	window.visible = false
	window.close_requested.connect(func() -> void: window.visible = false)
	window.room = func() -> Vector2: return free_area().size
	scene.windows.add(id, window)
	return window

# Ajuda e painel técnico só nascem no primeiro uso: fechados, não entram no gerenciador de janelas nem custam nada.
func _build_help() -> void:
	help_window = _window("help", "Controles (%s)" % OS.get_keycode_string(help_key))
	help_window.placement = centered
	_help_label = Label.new()
	_help_label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	help_window.body.add_child(_help_label)

func _build_tech() -> void:
	tech_window = _window("technical", "Painel técnico (%s)" % OS.get_keycode_string(tech_key))
	tech_window.placement = func(size: Vector2) -> Vector2: return Vector2(_view().x - size.x - EDGE, floor_y() - size.y)
	scene.status_label.reparent(tech_window.body, false)
	scene.status_label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	scene.status_label.visible = true
	_tech_label = Label.new()
	_tech_label.theme_type_variation = "SmallLabel"
	_tech_label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	tech_window.body.add_child(_tech_label)

func _build_alerts() -> void:
	alerts_window = _window("alerts", "Alertas ativos (%s)" % OS.get_keycode_string(alerts_key))
	alerts_window.placement = centered
	_alerts_label = Label.new()
	_alerts_label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	alerts_window.body.add_child(_alerts_label)

# --- Teclas ---

func handle_key(event: InputEventKey) -> bool:
	if event.keycode == help_key:
		toggle_help()
		return true
	if event.keycode == tech_key:
		toggle_tech()
		return true
	if event.keycode == alerts_key and not event.alt_pressed:   # Alt+F4 é do sistema
		toggle_alerts()
		return true
	return false

func toggle_alerts() -> void:
	if alerts_window == null:
		_build_alerts()
	if not alerts_window.visible:
		_paint_alerts()
	alerts_window.visible = not alerts_window.visible

# Os mesmos textos do HUD, na mesma ordem, cada um com o que fazer e o que se arrisca.
func _paint_alerts() -> void:
	_alerts_label.custom_minimum_size.x = clampf(free_area().size.x - 48.0, 240.0, 460.0)
	var parts: Array[String] = []
	var unsure := false
	for i in active.size():
		var more := advice(_raw[i], _origin.get(_raw[i], ["", ""])[0])
		parts.append(active[i] if more == "" else active[i] + "\n" + more)
		unsure = unsure or _raw[i].begins_with("Core sem resposta") or _raw[i].begins_with("Fabricação sem confirmação")
	if unsure:
		parts.append(NO_REPEAT)
	var text := "Nenhum alerta ativo." if parts.is_empty() else "\n\n".join(parts)
	if _alerts_label.text != text:
		_alerts_label.text = text

# A entrada de SAVE_REFUSALS para uma recusa de save, ou vazio.
func _save_refusal(text: String, op: String) -> Array:
	var found := _save_code.search(text)
	if found == null:
		return []
	var code := found.get_string(1)
	return SAVE_REFUSALS.get(op + "/" + code, SAVE_REFUSALS.get("/" + code, []))

# O que fazer e o que se arrisca; vazio quando a frase do alerta já diz tudo.
func advice(text: String, op: String) -> String:
	var save := _save_refusal(text, op)
	if not save.is_empty():   # o limite do F7 só onde o texto original o traz (0.18.0: "passa antes por ele (--scenario)")
		return OLDER_ONLY if save[1] == "" and "--scenario" in text else save[1]
	if text.begins_with("Core indisponível"):
		return "F2 recomeça do estado inicial: o que não foi salvo se perde."
	return ""

func toggle_tech() -> void:
	if tech_window == null:
		_build_tech()
	tech_window.visible = not tech_window.visible
	if tech_window.visible:
		_paint_tech()

func toggle_help() -> void:
	if help_window == null:
		_build_help()
	if not help_window.visible:
		var text: String = scene._help_text().replace("   [dados sintéticos]", "")
		_help_label.text = "%s\n%s abre e fecha esta ajuda · %s painel técnico · %s alertas ativos" % [text, OS.get_keycode_string(help_key),
			OS.get_keycode_string(tech_key), OS.get_keycode_string(alerts_key)]
		if scene.obs != null:   # LOTE062-B: só quando o registro foi montado (jogando em janela ou com --obs)
			_help_label.text += "\n" + scene.obs.help_text()
		_fit_labels()
	help_window.visible = not help_window.visible

# --- Zonas ---

func _view() -> Vector2:
	return scene.get_viewport().get_visible_rect().size

func supported() -> bool:
	var view := _view()
	return view.x >= MIN_CLIENT.x and view.y >= MIN_CLIENT.y

# O fundo livre: logo acima da barra de habilidades.
func floor_y() -> float:
	var bar: Control = scene.ability_bar
	if bar != null and bar.is_visible_in_tree():
		return bar.get_global_rect().position.y - GAP
	return _view().y - EDGE

# Onde começa o espaço à direita da coluna do estado e dos alertas; a largura não muda quando um alerta chega.
func free_left() -> float:
	return EDGE + maxf(vitals.size.x, ALERT_PANEL) + GAP if supported() else EDGE

func free_area() -> Rect2:
	var view := _view()
	if not supported():
		return Rect2(Vector2(EDGE, EDGE), view - Vector2(EDGE, EDGE) * 2.0)
	var left := free_left()
	return Rect2(left, EDGE, view.x - EDGE - left, maxf(floor_y() - EDGE, 1.0))

# No centro da tela quando isso não cobre a coluna; senão, o mais perto do centro no espaço livre.
func centered(size: Vector2) -> Vector2:
	var area := free_area()
	return ((_view() - size) / 2.0).clamp(area.position, (area.end - size).max(area.position))

func _shown_rect(part: Control) -> Rect2:
	return part.get_global_rect() if part != null and part.is_visible_in_tree() else Rect2()

func _minimap() -> Rect2:
	return _shown_rect(scene.windows.windows.get("minimap"))

func _tracker() -> Rect2:
	return _shown_rect(null if scene.quest_layer == null else scene.quest_layer.tracker)

# A conversa nasce acima da barra, à direita da coluna; desvia do rastreador e do minimapa quando há espaço.
func dialogue_spot(size: Vector2) -> Vector2:
	var left := free_left()
	var at := Vector2(clampf((_view().x - size.x) / 2.0, left, maxf(left, _view().x - EDGE - size.x)), maxf(EDGE, floor_y() - size.y))
	for other: Rect2 in [_tracker(), _minimap()]:
		if other.has_area() and other.intersects(Rect2(at, size)) and other.position.x - GAP - size.x >= left:
			at.x = other.position.x - GAP - size.x
	return at

# No modo normal a conversa também não cobre o painel do alvo: a lista dela rola.
func ceiling_for(width: float) -> float:
	var target := _shown_rect(scene.target_panel)
	if compact or not target.has_area():
		return EDGE
	var left := free_left()
	var x := clampf((_view().x - width) / 2.0, left, maxf(left, _view().x - EDGE - width))
	return target.end.y + GAP if x < target.end.x and x + width > target.position.x else EDGE

func journal_area() -> Rect2:
	var left := free_left()
	var right := _view().x - EDGE
	var map := _minimap()
	if map.has_area() and map.position.x > left:
		right = map.position.x - GAP
	var top := EDGE
	var target := _shown_rect(scene.target_panel)   # o painel do alvo é desenhado por cima: o diário começa abaixo dele
	if target.has_area() and target.position.x < right and target.end.x > left:
		top = target.end.y + GAP
	return Rect2(left, top, maxf(right - left, 1.0), maxf(floor_y() - top, 1.0))

# Compacto: no canto, como sempre, podendo cobrir minimapa e rastreador. Normal: à esquerda deles e abaixo do painel do alvo.
func inventory_spot(size: Vector2) -> Vector2:
	if compact:
		return Vector2(_view().x - size.x, 0.0)
	var right := _view().x
	for other: Rect2 in [_minimap(), _tracker()]:
		if other.has_area():
			right = minf(right, other.position.x - GAP)
	var at := Vector2(right - size.x, EDGE)
	var target := _shown_rect(scene.target_panel)
	if target.has_area() and target.intersects(Rect2(at, size)):
		at.y = target.end.y + GAP
	return at

func inventory_room() -> Vector2:
	if not supported():
		return Vector2(INF, INF)
	var target := _shown_rect(scene.target_panel)
	var top := target.end.y + GAP if not compact and target.has_area() else EDGE
	return Vector2(INF, maxf(floor_y() - top, 1.0))

# A dica de interação fica centrada logo acima de `bottom`. Se cairia sobre o histórico, passa para a direita dele; sem largura
# para isso, para cima dele.
func prompt_spot(size: Vector2, bottom: float) -> Vector2:
	var view := _view()
	var at := Vector2(roundf((view.x - size.x) / 2.0), maxf(EDGE, bottom - size.y))
	var past := _shown_rect(history)
	if not past.has_area() or not past.grow(GAP / 2.0).intersects(Rect2(at, size)):
		return at
	var beside := past.end.x + GAP
	if beside + size.x <= view.x - EDGE:
		return Vector2(beside, at.y)
	var left := free_left()
	return Vector2(clampf(at.x, left, maxf(left, view.x - EDGE - size.x)), maxf(EDGE, past.position.y - GAP - size.y))

func above_bar(size: Vector2) -> Vector2:
	var left := free_left()
	return Vector2(clampf((_view().x - size.x) / 2.0, left, maxf(left, _view().x - EDGE - size.x)), floor_y() - size.y)

# --- A cada quadro ---

func _process(_delta: float) -> void:
	_apply_scale()
	update()

func update() -> void:
	if scene == null or vitals == null:
		return
	var view := _view()
	var small := view.x < COMPACT_BELOW.x or view.y < COMPACT_BELOW.y
	if small != compact or not _sized:
		compact = small
		_sized = true
		compose()
	_size_bar(view)
	_paint_state()
	_paint_core_alert()
	_place_history(view)
	_size_alarm()
	_place_target(view)
	var now := Time.get_ticks_msec()
	if refusals.any(func(r: Array) -> bool: return r[1] <= now):
		compose()
	if tech_window != null and tech_window.visible:
		_paint_tech()
	if help_window != null and help_window.visible:
		_fit_labels()
	if alerts_window != null and alerts_window.visible:
		_paint_alerts()

# Os botões encolhem com a tela; abaixo do compacto, até caber.
func _size_bar(view: Vector2) -> void:
	var bar: Control = scene.ability_bar
	if bar == null or not bar.has_method("slot_size"):
		return
	var count: int = maxi(1, bar.order.size())
	var most: Vector2 = SLOT[compact]
	var wide := clampf(floorf((view.x - 2.0 * EDGE - (count - 1) * SLOT_GAP) / count), SLOT_FLOOR, most.x)
	if _slot != Vector2(wide, most.y):
		_slot = Vector2(wide, most.y)
		bar.slot_size(_slot)

# Do estado completo, só o que pede atenção agora: fora o equipado, o alvo, a altura e o que está apenas parado ou pronto.
static func state_lines(info_text: String) -> String:
	var out: Array[String] = []
	for line: String in info_text.split("\n", false):
		if line == "Ataque: parado" or ["Equipado:", "Alvo:", "Ação:", "Altura:"].any(func(start: String) -> bool: return line.begins_with(start)):
			continue
		if line.begins_with("Coleta automática"):
			var parts: Array[String] = []
			if ": ATIVADA" in line:
				parts.append("● Coleta automática")
			var ground := line.find("chão: ")
			if ground >= 0:
				parts.append(line.substr(ground))
			if not parts.is_empty():
				out.append(" · ".join(parts))
			continue
		out.append(line)
	return "\n".join(out)

func _paint_state() -> void:
	var text := "" if scene.broken else state_lines(scene.info.text)
	if chips.text != text:
		chips.text = text
	chips.visible = text != ""
	vitals.reset_size()

# Ao lado da barra quando cabe; acima dela quando não. Recolhido, desce até a borda que estiver livre.
func _place_history(view: Vector2) -> void:
	var bar: Control = scene.ability_bar
	var shown := bar != null and bar.is_visible_in_tree()
	var row := Rect2()
	if shown:
		row = bar.get_global_rect()
		if bar.has_method("slot_size") and not bar.order.is_empty():
			row = bar.slots[bar.order[0]]["button"].get_global_rect()
	var side := row.position.x - 2.0 * EDGE if shown else 0.0
	var beside := side >= HISTORY_BESIDE
	var width := minf(side, HISTORY_WIDEST) if beside else minf(HISTORY_ABOVE, view.x - 2.0 * EDGE)
	history.resize_to(width, 4 if view.y < COMPACT_BELOW.y else 7)
	history.reset_size()
	var bottom := view.y - EDGE
	if shown and not beside:
		bottom = bar.get_global_rect().position.y - 4.0
		if history.collapsed:
			bottom = view.y - EDGE if history.size.x <= side else _above_row(bar, row)
	history.position = Vector2(EDGE, bottom - history.size.y)

# Logo acima dos botões; se a conjuração ou os efeitos chegarem até o canto, acima deles.
func _above_row(bar: Control, row: Rect2) -> float:
	var bottom := row.position.y - 4.0
	var tab := Rect2(Vector2(EDGE, bottom - history.size.y), history.size)
	for part: Control in bar.solid_parts() if bar.has_method("solid_parts") else []:
		if part.get_global_rect().position.y < row.position.y and part.get_global_rect().intersects(tab):
			return bar.get_global_rect().position.y - 4.0
	return bottom

# Os alertas ficam logo abaixo do estado e acabam antes do histórico: os que cabem inteiros; o resto é contado.
func _size_alarm() -> void:
	alarm.visible = core_alert.visible or not active.is_empty()
	if not alarm.visible:
		hidden_alerts = 0
		alerts.text = ""
		alerts.visible = false
		more_button.visible = false
		return
	alarm.position = Vector2(EDGE, vitals.position.y + vitals.size.y + 6.0)
	var sep := float(_alert_column.get_theme_constant("separation"))
	var used := 14.0
	for child: Control in _alert_column.get_children():
		if child.visible and child != alerts and child != more_button:
			used += child.get_combined_minimum_size().y + sep
	var bottom := history.position.y - GAP if history.position.y > alarm.position.y else floor_y()
	_fit_alerts(bottom - alarm.position.y - used, sep)
	alarm.reset_size()

# Mostra os alertas que cabem inteiros, na ordem de prioridade; os demais são contados num botão, que abre a lista completa.
func _fit_alerts(room: float, sep: float) -> void:
	var line := float(alerts.get_line_height())
	var gap := float(alerts.get_theme_constant("line_spacing"))
	var costs: Array[float] = []
	var total := 0.0
	for text in active:
		costs.append(_lines_of(text) * (line + gap))
		total += costs[-1]
	var shown: Array[String] = []
	var spent := 0.0
	var over := total - gap > room
	if over and more_button.text == "":
		more_button.text = "alertas"   # a altura do botão é medida antes do texto final
	var budget := room - (more_button.get_combined_minimum_size().y + sep if over else 0.0)
	for i in active.size():
		if spent + costs[i] - gap <= budget:
			shown.append(active[i])
			spent += costs[i]
	hidden_alerts = active.size() - shown.size()
	var text := "\n".join(shown)
	if alerts.text != text:
		alerts.text = text
	alerts.visible = text != ""
	more_button.visible = hidden_alerts > 0
	if hidden_alerts > 0:
		var count := "%s%d alerta%s" % ["+" if not shown.is_empty() else "", hidden_alerts, "s" if hidden_alerts > 1 else ""]
		var label := "%s · ver todos (%s)" % [count, OS.get_keycode_string(alerts_key)]
		if more_button.text != label:
			more_button.text = label

func _place_target(view: Vector2) -> void:
	var panel: Control = scene.target_panel
	if not panel.visible:
		return
	panel.reset_size()
	var left := free_left()
	var right := view.x - EDGE - panel.size.x
	var map := _minimap()
	if map.has_area() and map.position.x > view.x / 2.0:
		right = minf(right, map.position.x - GAP - panel.size.x)
	panel.position = Vector2(roundf(clampf((view.x - panel.size.x) / 2.0, left, maxf(left, right))), 12.0)

func _fit_labels() -> void:
	_help_label.custom_minimum_size.x = clampf(free_area().size.x - 48.0, 260.0, 520.0)

func _paint_core_alert() -> void:
	var text := ""
	if scene.broken:
		text = "O jogo não pôde continuar. O motivo está no %s." % OS.get_keycode_string(tech_key)
	elif scene.bridge.status == scene.Bridge.Status.UNCERTAIN:
		text = "Sem resposta do jogo."
	elif scene.bridge.status == scene.Bridge.Status.UNAVAILABLE:
		text = "Sem ligação com o jogo. F2 reconecta."
	core_alert.text = text
	core_alert.visible = text != ""

# Tudo o que é técnico: o estado completo da cena, os alertas como foram anotados, na ordem do F4, e os avisos corridos.
func _paint_tech() -> void:
	var tech: Array[String] = []
	var hero: Dictionary = scene.entity(scene.hero_id)
	tech.append("dados sintéticos · tick %s · %s · escala %.2f" % [int(scene.state.get("tick", 0)), "compacto" if compact else "normal",
		get_tree().root.content_scale_factor])
	if not hero.is_empty():
		tech.append("herói %s · alvo %s" % [scene.hero_id, hero["target"] if hero.get("target") != null else "-"])
	if not scene.last_error.is_empty():
		tech.append("último código: " + scene.last_error)
	if not _raw.is_empty():
		tech.append("Alertas (texto técnico, na ordem do %s):" % OS.get_keycode_string(alerts_key))
		for i in _raw.size():
			var origin: Array = _origin.get(_raw[i], [])
			tech.append("%d) %s%s" % [i + 1, _raw[i], "" if origin.is_empty() else "  [%s · %s]" % [origin[0] if origin[0] != "" else "-", origin[1]]])
	tech.append("Estado:\n" + scene.info.text)
	tech.append("Avisos:")
	for message: String in scene.messages:
		tech.append(message)
	_tech_label.custom_minimum_size.x = clampf(free_area().size.x - 48.0, 240.0, 380.0)
	var text := "\n".join(tech)
	if _tech_label.text != text:
		_tech_label.text = text

# --- Avisos ---

# 2: fica até se resolver; 1: recusa, em destaque por um tempo; 0: aviso comum.
static func weight(text: String) -> int:
	for start in ["Core sem resposta", "Core indisponível", "descartado sem envio", "recusado: SAVE_"]:
		if text.begins_with(start):
			return 2
	if "(SAVE_" in text or "incerto" in text or "sem confirmação" in text:
		return 2
	for start in ["resposta tardia", "recusado: ", "Core ocupado", "nada para ", "Coleta interrompida", "chão cheio", "Fabricação recusada", "Fabricação: pedido não enviado", "sem save em"]:
		if text.begins_with(start):
			return 1
	return 1 if " falhou (" in text else 0

# `kind` é a categoria informada por quem anota ("system", "combat", "loot" ou "chat").
func note(text: String, kind := "system") -> void:
	if text.begins_with("reconectando"):
		refusals.clear()   # os críticos só saem quando o Core confirma a sessão nova
	elif text.begins_with("resposta tardia"):   # chegou a resposta daquele pedido: só o resultado dele deixa de ser incerto
		var late := text.get_slice("(", 1).get_slice(")", 0)
		_keep(criticals.filter(func(c: String) -> bool: return _origin.get(c, []) != [late, "incerto"]))
	match weight(text):
		2:
			criticals.erase(text)
			criticals.append(text)
			_origin[text] = _origin_of(text)
		1:
			refusals = refusals.filter(func(r: Array) -> bool: return r[0] != text)
			refusals.append([text, Time.get_ticks_msec() + refusal_ms])
	history.add(kind, text, human(text))   # na chegada, mesmo que também fique nos alertas
	compose()

func clear_history() -> void:
	history.clear()

func _origin_of(text: String) -> Array:
	if text.begins_with("Core sem resposta: resultado de "):
		return [text.get_slice("resultado de ", 1).get_slice(" incerto", 0), "incerto"]
	if text.begins_with("descartado sem envio: "):
		return [text.trim_prefix("descartado sem envio: "), "descartado"]
	if text.begins_with("Fabricação sem confirmação"):
		return ["craft", "sem confirmação"]
	if text.begins_with("Core indisponível"):
		return ["", "canal"]
	if "SAVE_" in text:
		return [scene._asking, "recusa"]   # a operação de arquivo que o Core acabou de recusar
	return ["", "sessão"]

# O Core atendeu o pedido `tag`. Um salvar, por exemplo, não diz o que houve com outro pedido e não apaga o alerta dele.
func resolved(tag: String) -> void:
	var left: Array[String] = criticals.filter(func(c: String) -> bool: return not _settles(tag, _origin.get(c, ["", "sessão"])))
	if left.size() != criticals.size():
		_keep(left)
		compose()

# Ficam os críticos de `left`; os demais se resolveram e são marcados no histórico.
func _keep(left: Array[String]) -> void:
	var gone := criticals.filter(func(c: String) -> bool: return not c in left)
	criticals = left
	if not gone.is_empty():
		history.settle(gone)

func _settles(tag: String, origin: Array) -> bool:
	if tag in RENEWS:   # como na oficina, conectar não responde pelo pedido de fabricação sem confirmação
		return not (tag == "connect" and origin[1] == "sem confirmação")
	match origin[1]:
		"canal":
			return true   # o Core voltou a responder
		"descartado", "recusa":
			return tag == origin[0] or tag in ALSO.get(origin[0], [])
	return false

# A frase de quem joga para os textos da ligação com o Core; os demais já são do jogo e passam como estão.
func plain(text: String) -> String:
	if text.begins_with("Core sem resposta: resultado de "):
		var op := text.get_slice("resultado de ", 1).get_slice(" incerto", 0)
		return "Não sabemos se %s foi concluído." % ACTIONS.get(op, "o último pedido")
	if text.begins_with("descartado sem envio: "):
		var op: String = ACTIONS.get(text.trim_prefix("descartado sem envio: "), "o último pedido")
		return "%s não chegou a ser enviado." % (op.left(1).to_upper() + op.substr(1))
	if text.begins_with("Core indisponível"):
		return "O jogo não está respondendo. Aperte F2 para reconectar."
	if text.begins_with("Core ocupado ou indisponível"):
		return "O jogo não pôde atender agora. Tente de novo."
	if text.begins_with("Core ocupado"):
		return "O jogo está ocupado. Tente de novo em instantes."
	if text.begins_with("Fabricação sem confirmação"):
		return "A fabricação não foi confirmada."
	if text.begins_with("resposta tardia"):
		return "Chegou uma resposta atrasada do jogo."
	if text.begins_with("reconectando"):
		return "Reconectando: o jogo recomeça do estado inicial."
	if text.begins_with("recusado: "):
		var why := text.trim_prefix("recusado: ")
		return "A ação foi recusada." if _bare_code.search(why) != null else "Não foi possível: " + why
	if text.begins_with("Autosave carregado"):
		return "Autosave carregado."
	if text.begins_with("F7 converteu"):
		return "F7 converteu uma cópia do save antigo; o original continua lá."
	if text.begins_with("F7 tenta"):
		return "F7 procura um save mais antigo."
	var saved := _saved.search(text)
	if saved != null:
		return SAVED[saved.get_string(1)] + (" Havia cópias estragadas: detalhes no F3." if saved.get_string(2) != "" else "")
	return text

# O texto para quem joga: sem códigos nem nomes de slot, em linguagem comum e com nomes no lugar de identificadores. `op` é a
# operação de arquivo recusada; sem ela, a da resposta em curso.
func human(text: String, op := "") -> String:
	var save := _save_refusal(text, op if op != "" else str(scene._asking))
	var shown: String = save[0] if not save.is_empty() else plain(_codes.sub(text, ""))
	shown = _any_code.sub(shown, "motivo no %s" % OS.get_keycode_string(tech_key), true)
	for e: Dictionary in scene.state.get("entities", []):
		var id: String = e["id"]
		if not id in shown:
			continue
		var whole := RegEx.create_from_string("(?<![\\w-])%s(?![\\w-])" % id)
		shown = whole.sub(shown, display_name(id), true)
	return shown.left(1).to_upper() + shown.substr(1)

func display_name(id: String) -> String:
	if id == scene.hero_id:
		return "você"
	var e: Dictionary = scene.entity(id)
	if e.is_empty():
		return id
	return scene.target_panel._title(id, scene.look_for(id, e["kind"]))

# Os alertas (críticos e recusas em destaque); o histórico mostra o resto.
func compose() -> void:
	var now := Time.get_ticks_msec()
	refusals = refusals.filter(func(r: Array) -> bool: return r[1] > now)
	_raw.clear()
	for i in range(criticals.size() - 1, -1, -1):
		_raw.append(criticals[i])
	for i in range(refusals.size() - 1, -1, -1):
		_raw.append(refusals[i][0])
	active.clear()
	for text in _raw:
		active.append(human(text, _origin.get(text, ["", ""])[0]))
	_size_alarm()

func _lines_of(text: String) -> int:
	var font: Font = alerts.get_theme_font("font")
	var size: int = alerts.get_theme_font_size("font_size")
	var tall := font.get_multiline_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, ALERT_TEXT, size, -1, BREAKS).y
	return maxi(1, roundi(tall / font.get_height(size)))
