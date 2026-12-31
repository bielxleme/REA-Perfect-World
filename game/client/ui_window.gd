extends PanelContainer
# Janela da interface (LOTE054, EXPERIMENTAL): moldura, barra de título, restaurar posição, fechar e um corpo que rola quando não cabe.
# Só desenho e avisos: lugar, ordem e limites são do gerenciador (ui_windows.gd), e quem a usa decide o que fechar significa.
#
# Uso: título e conteúdo em `body`; `placement` (tamanho -> posição padrão) e `room` (-> tamanho máximo) são opcionais.

signal close_requested
signal dragged(to: Vector2)        # o canto superior esquerdo pedido pelo arraste
signal reset_requested

var body: VBoxContainer
var title_label: Label
var reset_button: Button
var close_button: Button
var placement := Callable()
var room := Callable()
var dragging := false
var _header: PanelContainer
var _area: ScrollContainer
var _frame: VBoxContainer
var _grab := Vector2.ZERO

func _init() -> void:
	mouse_filter = Control.MOUSE_FILTER_STOP          # nada atrás da janela recebe o clique
	mouse_force_pass_scroll_events = false            # nem a roda, que o Godot passaria adiante
	_frame = VBoxContainer.new()
	add_child(_frame)
	_header = PanelContainer.new()
	_header.name = "TitleBar"
	_header.theme_type_variation = "WindowBar"
	_header.mouse_default_cursor_shape = Control.CURSOR_MOVE
	_header.gui_input.connect(_bar_input)
	_frame.add_child(_header)
	var row := HBoxContainer.new()
	row.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_header.add_child(row)
	title_label = Label.new()
	title_label.theme_type_variation = "WindowTitleLabel"
	title_label.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	title_label.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
	title_label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	row.add_child(title_label)
	reset_button = _tool(row, "Restaurar a posição padrão (ou clique duplo no título)", _draw_reset)
	reset_button.disabled = true
	reset_button.pressed.connect(func() -> void: reset_requested.emit())
	close_button = _tool(row, "Fechar (Esc)", _draw_close)
	close_button.pressed.connect(func() -> void: close_requested.emit())
	_area = ScrollContainer.new()
	_area.size_flags_vertical = Control.SIZE_EXPAND_FILL
	_frame.add_child(_area)
	body = VBoxContainer.new()
	body.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	body.size_flags_vertical = Control.SIZE_EXPAND_FILL
	_area.add_child(body)
	visibility_changed.connect(cancel_drag)

# Tira um controle do corpo e o fixa abaixo dele, onde nunca rola (LOTE062: o aviso do inventário, lido inteiro).
func pin(control: Control) -> void:
	control.reparent(_frame, false)

# Um botão a mais na barra de título, antes de restaurar e fechar (LOTE057: abrir o mapa regional pelo minimapa).
func add_tool(hint: String, icon: Callable) -> Button:
	var row := reset_button.get_parent()
	row.add_theme_constant_override("separation", 1)   # o título continua inteiro numa janela estreita como o minimapa
	var button := _tool(row, hint, icon)
	row.move_child(button, reset_button.get_index())
	return button

# Sem foco de teclado: espaço e setas continuam sendo do jogo. Os ícones são desenhados: não dependem dos glifos da fonte.
func _tool(row: HBoxContainer, hint: String, icon: Callable) -> Button:
	var button := Button.new()
	button.custom_minimum_size = Vector2(24, 24)
	button.focus_mode = Control.FOCUS_NONE
	button.tooltip_text = hint
	button.accessibility_name = hint
	button.draw.connect(icon.bind(button))
	row.add_child(button)
	return button

func _ink(button: Button) -> Color:
	return button.get_theme_color("font_disabled_color" if button.disabled else "font_color")

func _draw_close(button: Button) -> void:
	var c := button.size / 2.0
	for way: Vector2 in [Vector2(5, 5), Vector2(5, -5)]:
		button.draw_line(c - way, c + way, _ink(button), 2.0, true)

func _draw_reset(button: Button) -> void:
	var c := button.size / 2.0
	button.draw_arc(c, 5.5, -PI * 0.25, PI * 1.35, 20, _ink(button), 2.0, true)
	button.draw_colored_polygon(PackedVector2Array([c + Vector2(0, -9), c + Vector2(0, -2), c + Vector2(-6, -5.5)]), _ink(button))

func _bar_input(event: InputEvent) -> void:
	if event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_LEFT:
		dragging = event.pressed and not event.double_click
		_grab = event.global_position - global_position
		if event.pressed and event.double_click:
			reset_requested.emit()
	elif event is InputEventMouseMotion and dragging:
		if event.button_mask & MOUSE_BUTTON_MASK_LEFT:
			dragged.emit(event.global_position - _grab)
		else:
			cancel_drag()   # o botão foi solto onde a janela não viu

func cancel_drag() -> void:
	dragging = false

# O que a janela ocupa além do corpo.
func _chrome() -> Vector2:
	var sep := float(_frame.get_theme_constant("separation"))
	var tall := _header.get_combined_minimum_size().y + sep
	for part: Control in _frame.get_children():
		if part != _header and part != _area and part.visible:
			tall += part.get_combined_minimum_size().y + sep
	return get_theme_stylebox("panel").get_minimum_size() + Vector2(0, tall)

func natural_size() -> Vector2:
	var need := body.get_combined_minimum_size()
	return _chrome() + Vector2(maxf(need.x, _header.get_combined_minimum_size().x), need.y)

# O tamanho do conteúdo, ou `limit`: o que passar dele rola.
func fit_into(limit: Vector2) -> void:
	var need := body.get_combined_minimum_size()
	var space := (limit - _chrome()).max(Vector2.ONE)
	if need.y > space.y:
		need.x += _area.get_v_scroll_bar().get_combined_minimum_size().x
	_area.custom_minimum_size = need.min(space)
	reset_size()
