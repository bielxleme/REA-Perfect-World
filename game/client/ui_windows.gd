extends CanvasLayer
# Gerenciador de janelas da interface (LOTE054, EXPERIMENTAL): tema, foco, ordem, arraste, limites da tela e prioridade das confirmações.
# Só apresentação e entrada: não conhece o Core, não envia comandos e não guarda nada em disco. A posição vale durante a sessão, por
# identificador, e resiste a fechar, reabrir e recriar a janela. O lugar escolhido não é alterado quando a tela encolhe: a janela é
# contida ali e volta a ele quando couber.
#
# Contrato: add(id, window, modal) registra uma ui_window.gd; remove(window) a libera. A janela aberta ou clicada por último é a da
# frente; close_front() pede que ela feche. Uma modal aberta cobre as outras e bloqueia o mouse; o teclado é com a cena (modal_open()).

const UiTheme := preload("res://ui_theme.gd")
const UiWindow := preload("res://ui_window.gd")
const MARGIN := 8.0                # px mínimos até a borda da tela

var windows := {}                  # id -> janela
var pinned := {}                   # id -> true: o Esc não a fecha nem a conta como a da frente (o minimapa, LOTE056)
var moved := {}                    # id -> posição escolhida pelo jogador, nesta sessão
var touched := 0                   # conta aberturas e cliques; ver touch()
var stamps := {}                   # id -> quando esteve na frente pela última vez
var root: Control
var _desk: Control
var _modals: Control
var _shade: ColorRect

func _init() -> void:
	layer = 2                      # acima do HUD, que fica na camada 1
	root = _sheet(self)
	root.theme = UiTheme.build()
	_desk = _sheet(root)
	_shade = ColorRect.new()
	_shade.color = Color(0, 0, 0, 0.5)
	_shade.mouse_force_pass_scroll_events = false
	_shade.set_anchors_preset(Control.PRESET_FULL_RECT)
	_shade.visible = false
	root.add_child(_shade)
	_modals = _sheet(root)

func _sheet(parent: Node) -> Control:
	var sheet := Control.new()
	sheet.mouse_filter = Control.MOUSE_FILTER_IGNORE
	sheet.set_anchors_preset(Control.PRESET_FULL_RECT)
	parent.add_child(sheet)
	return sheet

func add(id: String, window: UiWindow, modal := false, escapable := true) -> void:
	windows[id] = window
	if not escapable:
		pinned[id] = true
	(_modals if modal else _desk).add_child(window)
	window.dragged.connect(func(to: Vector2) -> void:
		moved[id] = _inside(to, window.size)
		_arrange(id))
	window.reset_requested.connect(restore.bind(id))
	window.visibility_changed.connect(_shown.bind(id))
	_shown(id)

func remove(window: UiWindow) -> void:
	var id: Variant = windows.find_key(window)
	if id == null:
		return
	windows.erase(id)
	stamps.erase(id)
	pinned.erase(id)
	window.queue_free()
	_shade.visible = modal_open()

func restore(id: String) -> void:
	moved.erase(id)
	_arrange(id)

func restore_all() -> void:
	moved.clear()

# O número de ordem de agora: quem fica fora do gerenciador (o diário) o usa para saber se foi aberto depois da janela da frente.
func touch() -> int:
	touched += 1
	return touched

func raise(id: String) -> void:
	stamps[id] = touch()
	windows[id].move_to_front()
	for other: String in windows:
		windows[other].theme_type_variation = "ActiveWindow" if other == id else ""

func _shown(id: String) -> void:
	if not windows.has(id):
		return
	if windows[id].visible:
		raise(id)
		_arrange(id)
	elif front() != "":
		raise(front())
	_shade.visible = modal_open()

func modal_open() -> bool:
	return _modals.get_children().any(func(w: Control) -> bool: return w.visible)

# A janela comum visível que está na frente e que o Esc fecha, ou "".
func front() -> String:
	var best := ""
	for id: String in windows:
		if windows[id].visible and windows[id].get_parent() == _desk and not pinned.has(id) and (best == "" or stamps.get(id, 0) > stamps[best]):
			best = id
	return best

func front_stamp() -> int:
	return stamps.get(front(), 0)

func close_front() -> bool:
	var id := front()
	if id == "":
		return false
	windows[id].close_requested.emit()
	return true

# Um campo de texto está sendo editado: as teclas são dele, não do jogo.
func typing() -> bool:
	var owner_now := get_viewport().gui_get_focus_owner()
	return owner_now is TextEdit or (owner_now is LineEdit and owner_now.is_editing())

func _input(event: InputEvent) -> void:
	var field := get_viewport().gui_get_focus_owner()
	if event is InputEventMouseButton and event.pressed:
		if field != null and not field.get_global_rect().has_point(event.position):
			field.release_focus()   # clicar fora do campo devolve o teclado ao jogo
		if modal_open():
			return
		var best := ""
		for id: String in windows:
			if windows[id].visible and windows[id].get_global_rect().has_point(event.position) and (best == "" or stamps[id] > stamps[best]):
				best = id
		if best != "" and best != front():
			raise(best)
	elif event is InputEventKey and event.pressed and (field is LineEdit or field is TextEdit):
		if event.keycode == KEY_ESCAPE:   # sai do campo, sem fechar a janela
			field.release_focus()
			get_viewport().set_input_as_handled()
		elif not typing():                # o texto já foi confirmado: o campo não fica com as teclas
			field.release_focus()

func _notification(what: int) -> void:
	if what == NOTIFICATION_APPLICATION_FOCUS_OUT or what == NOTIFICATION_WM_WINDOW_FOCUS_OUT:
		for window: UiWindow in windows.values():
			window.cancel_drag()

func _process(_delta: float) -> void:
	arrange()

# A cada quadro: o conteúdo e a resolução mudam sem aviso, e nenhuma janela pode ficar fora da tela.
func arrange() -> void:
	for id: String in windows:
		if windows[id].visible:
			_arrange(id)

func _arrange(id: String) -> void:
	var window: UiWindow = windows[id]
	if not window.is_inside_tree():
		return
	var most := _view() - Vector2(MARGIN, MARGIN) * 2.0
	window.fit_into(most.min(window.room.call()) if window.room.is_valid() else most)
	var at: Vector2 = (_view() - window.size) / 2.0
	if moved.has(id):
		at = moved[id]
	elif window.placement.is_valid():
		at = window.placement.call(window.size)
	window.position = _inside(at, window.size)
	window.reset_button.disabled = not moved.has(id)

func _view() -> Vector2:
	return get_viewport().get_visible_rect().size

func _inside(at: Vector2, size: Vector2) -> Vector2:
	var edge := Vector2(MARGIN, MARGIN)
	return at.clamp(edge, (_view() - size - edge).max(edge)).round()
