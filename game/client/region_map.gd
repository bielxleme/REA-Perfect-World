extends Node
# Mapa regional (LOTE057, EXPERIMENTAL). Só apresentação e pedidos: a mesma imagem do minimapa (minimap.source, sem gerar de novo)
# numa janela grande, com zoom, deslocamento, filtros, legenda e a lista de pontos. Um clique sem arraste vira o mesmo move-to do
# clique no chão (travel_layer.gd); arrastar só desloca a vista. Não procura caminho, não conhece limites de viagem e não decide
# nada. As distâncias da lista são em linha reta: o caminho quem traça é o Core, e o cliente não o recebe.
#
# A janela é da fundação de interface (ui_windows.gd): não modal, o Esc a fecha, M abre e fecha. Norte fixo no topo. Zoom,
# filtros, legenda e visibilidade valem na sessão do jogo, separados dos do minimapa; nada vai para saves.

const UiWindow := preload("res://ui_window.gd")
const UiTheme := preload("res://ui_theme.gd")
const MapCanvas := preload("res://map_canvas.gd")
const MapProjection := preload("res://map_projection.gd")

const ZOOMS := [1.0, 2.0, 4.0]         # 1: a região inteira
const MIN_SIDE := 200.0                # px do mapa, quadrado: segue a janela do jogo entre estes dois
const MAX_SIDE := 512.0
const COLUMN := 208.0                  # px da coluna de filtros e lista
const WIDE_COLUMN := 288.0             # LOTE062: coluna larga quando o mapa fica baixo: cada ponto passa a ocupar 2 linhas
const NARROW_TALL := 470.0             # px: altura que a coluna estreita pede para aparecer sem rolar
const DRAG := 6.0                      # px: além disso é arraste, não clique
const FILTERS := [["talk", "Conversa"], ["trainer", "Instrutora"], ["merchant", "Mercadora"], ["crafter", "Artesão"],
	["haven", "Ponto seguro"], ["trail", "Trilhas"]]
const MISSIONS := {"!": "missão disponível", "?": "missão para entregar", "…": "missão em andamento"}
const STRAIGHT := "Distâncias em linha reta, não o caminho andado."

var scene: Node3D                      # region.gd
var window: UiWindow                   # nasce na primeira abertura: sem ela o mapa regional não custa nada
var view: MapCanvas
var legend: Control
var projection := MapProjection.new()
var shown := false
var level := 0
var follow := true                     # a vista acompanha o personagem até alguém a deslocar
var center := Vector2.ZERO             # metros do Core
var stats := {"opens": 0, "draws": 0, "draw_ms": 0.0, "draw_ms_max": 0.0, "orders": 0, "npc": 0, "outside": 0, "drags": 0}
var rows := {}                         # id -> {"button", "meters"}: a lista desenhada
var _seen: Array = []
var _press := {}                       # {button, at, center, spot, under, dragged}: o botão preso no mapa
var _listed: Array = []
var _list: VBoxContainer
var _scroll: ScrollContainer
var _column: VBoxContainer
var _note: Label
var _column_width := COLUMN
var _controls: HBoxContainer
var _legend_columns := 6
var _zoom_in: Button
var _zoom_out: Button

func setup(owner_scene: Node3D) -> void:
	scene = owner_scene

# Outra sessão do Core: a vista volta a acompanhar; aberto, o mapa reaparece com o primeiro estado dela.
func reset() -> void:
	_seen = []
	_press = {}
	follow = true
	if window != null:
		view.selected = ""
		window.visible = false

func toggle() -> void:
	if not shown and not scene.minimap.live:
		return   # ainda não há mapa desta sessão
	shown = not shown
	if shown:
		if window == null:
			_build_window()
		follow = true
		stats["opens"] += 1
	_sync_window()

func _sync_window() -> void:
	if window == null:
		return
	var wanted: bool = shown and scene.minimap.live
	if wanted:
		_refresh()
	if window.visible != wanted:
		window.visible = wanted

func _process(_delta: float) -> void:
	_sync_window()

func _notification(what: int) -> void:
	if what == NOTIFICATION_APPLICATION_FOCUS_OUT or what == NOTIFICATION_WM_WINDOW_FOCUS_OUT:
		_press = {}

# --- A janela ---

func _build_window() -> void:
	window = UiWindow.new()
	window.name = "RegionMap"
	window.close_requested.connect(toggle)
	window.visibility_changed.connect(func() -> void: _press = {})
	# LOTE062: centrado quando não cobre as barras nem a barra de habilidades; senão, no espaço que elas deixam.
	window.placement = scene.hud.centered
	window.room = func() -> Vector2: return scene.hud.free_area().size
	var halves := HBoxContainer.new()
	window.body.add_child(halves)
	view = MapCanvas.new()
	view.name = "Map"
	view.scene = scene
	view.projection = projection
	view.stats = stats
	view.extent = Vector2(MAX_SIDE, MAX_SIDE)
	view.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
	view.size_flags_vertical = Control.SIZE_SHRINK_BEGIN
	view.gui_input.connect(_map_input)
	halves.add_child(view)

	_scroll = ScrollContainer.new()   # a coluna tem a altura do mapa; o que passar dela rola
	_scroll.name = "Column"
	_scroll.custom_minimum_size = Vector2(COLUMN, 0)
	_scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	_scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	halves.add_child(_scroll)
	var column := VBoxContainer.new()
	_column = column
	column.custom_minimum_size = Vector2(COLUMN - 16.0, 0)
	_scroll.add_child(column)
	_title(column, "Mostrar")
	var grid := GridContainer.new()
	grid.columns = 2
	column.add_child(grid)
	for entry in FILTERS:
		var box := CheckBox.new()
		box.name = "show-" + entry[0]
		box.text = entry[1]
		box.button_pressed = true
		box.focus_mode = Control.FOCUS_NONE
		box.add_theme_font_size_override("font_size", UiTheme.SMALL)
		box.toggled.connect(set_filter.bind(entry[0]))
		grid.add_child(box)
	_title(column, "Pontos de interesse")
	_list = VBoxContainer.new()
	_list.name = "Places"
	column.add_child(_list)
	var note := Label.new()
	note.name = "Note"
	note.text = STRAIGHT
	note.theme_type_variation = "HintLabel"
	note.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	note.custom_minimum_size = Vector2(COLUMN - 16.0, 0)
	column.add_child(note)
	_note = note

	_controls = HBoxContainer.new()
	window.body.add_child(_controls)
	_zoom_out = _button("−", "Afastar o mapa (roda para baixo)", zoom_by.bind(-1))
	_zoom_in = _button("+", "Aproximar o mapa (roda para cima, no cursor)", zoom_by.bind(1))
	_button("Centralizar em mim", "Voltar a vista para o personagem e acompanhá-lo", recenter)
	_button("Legenda", "Mostrar ou esconder a legenda", toggle_legend)
	legend = Control.new()   # uma faixa embaixo, sempre à vista: não cobre o mapa nem rola com a coluna
	legend.name = "Legend"
	legend.mouse_filter = Control.MOUSE_FILTER_IGNORE
	legend.draw.connect(func() -> void: MapCanvas.draw_legend(legend, scene.minimap.entries, _legend_columns))
	window.body.add_child(legend)

	window.visible = false
	scene.windows.add("region_map", window)
	window.close_button.tooltip_text = "Fechar (Esc ou %s)" % OS.get_keycode_string(scene.region_map_key)
	window.close_button.accessibility_name = window.close_button.tooltip_text
	_retitle()

func _title(column: VBoxContainer, text: String) -> Label:
	var label := Label.new()
	label.text = text
	label.theme_type_variation = "HeadingLabel"
	column.add_child(label)
	return label

func _button(text: String, hint: String, action: Callable) -> Button:
	var button := Button.new()
	button.text = text
	button.tooltip_text = hint
	button.accessibility_name = hint
	button.custom_minimum_size = Vector2(28, 0)
	button.focus_mode = Control.FOCUS_NONE
	button.pressed.connect(action)
	_controls.add_child(button)
	return button

func _retitle() -> void:
	window.title_label.text = "Mapa regional · %d×" % int(ZOOMS[level])
	_zoom_out.disabled = level == 0
	_zoom_in.disabled = level == ZOOMS.size() - 1

# --- A vista ---

# `steps` positivo aproxima. Com `anchor` (px do mapa), o ponto sob ele fica no lugar e a vista deixa de acompanhar.
func zoom_by(steps: int, anchor: Variant = null) -> void:
	var wanted := clampi(level + steps, 0, ZOOMS.size() - 1)
	if wanted == level:
		return
	var spot := Vector2.ZERO
	if anchor != null:
		spot = projection.to_world(anchor)
	level = wanted
	_update_projection()
	if anchor != null:
		follow = false
		center = spot - (anchor - view.extent / 2.0) / projection.scale
		_update_projection()
	_retitle()

func recenter() -> void:
	follow = true
	_update_projection()

func toggle_legend() -> void:
	legend.visible = not legend.visible

func set_filter(on: bool, kind: String) -> void:
	if on:
		view.filtered.erase(kind)
		return
	view.filtered[kind] = true
	if view.places().any(func(p: Dictionary) -> bool: return p["id"] == view.selected and p["kind"] == kind):
		view.selected = ""

# Destaca um ponto da lista e leva a vista até ele (no 1× a região inteira já está à vista). Não pede nada ao mundo.
func select(id: String) -> void:
	for place: Dictionary in view.places():
		if place["id"] == id:
			view.selected = id
			follow = false
			center = place["spot"]
			_update_projection()

func _update_projection() -> void:
	if view.source.is_empty() or not scene.views.has(scene.hero_id):
		return
	var world: Vector2 = view.source["size"]
	projection.size = view.extent
	projection.heading = 0.0
	projection.scale = view.extent.x / maxf(world.x, world.y) * ZOOMS[level]
	if follow:
		var step := 0.5 / projection.scale   # meio pixel: parado ou quase, nada se redesenha
		center = view.hero_spot().snapped(Vector2(step, step))
	var half := view.extent / (2.0 * projection.scale)   # a vista não passa da borda do mundo
	center.x = world.x / 2.0 if 2.0 * half.x >= world.x - 0.001 else clampf(center.x, half.x, world.x - half.x)
	center.y = world.y / 2.0 if 2.0 * half.y >= world.y - 0.001 else clampf(center.y, half.y, world.y - half.y)
	projection.center = center

# O mapa toma o espaço livre do HUD (LOTE062) depois da moldura, da coluna, da linha de botões e da legenda (contada mesmo
# escondida: esconder não muda o tamanho do mapa).
func _fit() -> void:
	var space: Vector2 = scene.hud.free_area().size
	_legend_columns = 6 if space.x >= 720.0 else 4   # pelo espaço, não pelo mapa: um não muda o outro em círculo
	var tall := MapCanvas.legend_height(scene.minimap.entries, _legend_columns)
	if legend.custom_minimum_size.y != tall:
		legend.custom_minimum_size.y = tall
		legend.queue_redraw()
	var chrome := window.natural_size() - window.body.get_combined_minimum_size()
	var rest := chrome + Vector2(UiTheme.GAP, _controls.get_combined_minimum_size().y + tall + 2.0 * UiTheme.GAP)
	var room := space - rest
	# A coluna alarga quando a altura não comporta a lista estreita e há largura para isso sem encolher o mapa.
	var height := clampf(room.y, MIN_SIDE, MAX_SIDE)
	_widen(WIDE_COLUMN if height < NARROW_TALL and room.x - WIDE_COLUMN >= height else COLUMN)
	var side := floorf(clampf(minf(room.x - _column_width, room.y), MIN_SIDE, MAX_SIDE))
	if side != view.extent.x:
		view.extent = Vector2(side, side)

func _widen(width: float) -> void:
	if width == _column_width:
		return
	_column_width = width
	_scroll.custom_minimum_size.x = width
	_column.custom_minimum_size.x = width - 16.0
	_note.custom_minimum_size.x = width - 16.0
	for child: Control in _list.get_children():
		child.custom_minimum_size.x = width - 16.0
	for id in rows:
		rows[id]["meters"] = -1   # o texto muda de forma
	_seen = []

func _refresh() -> void:
	_fit()
	view.source = scene.minimap.source
	_update_projection()
	var now := view.signature()
	if now == _seen:
		return
	_seen = now
	view.queue_redraw()
	legend.queue_redraw()
	_fill_list()

# --- A lista de pontos ---

# Só refaz os botões quando o que há para listar muda: senão um clique se perderia entre o pressionar e o soltar.
func _fill_list() -> void:
	if not scene.views.has(scene.hero_id):
		return
	var places: Array = view.places().filter(func(p: Dictionary) -> bool: return not view.filtered.has(p["kind"]))
	var listed := places.map(func(p: Dictionary) -> String: return p["id"] + p["mark"])
	if listed != _listed or _list.get_child_count() == 0:
		_listed = listed
		rows = {}
		for child in _list.get_children():
			_list.remove_child(child)
			child.queue_free()
		for place: Dictionary in places:
			rows[place["id"]] = {"button": _place_button(place["id"]), "meters": -1}
		if places.is_empty():
			var empty := Label.new()
			empty.name = "Empty"
			empty.text = "Nenhum ponto com estes filtros."
			empty.theme_type_variation = "HintLabel"
			empty.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
			empty.custom_minimum_size = Vector2(_column_width - 16.0, 0)
			_list.add_child(empty)
	for place: Dictionary in places:
		var row: Dictionary = rows[place["id"]]
		var meters := roundi(view.hero_spot().distance_to(place["spot"]))
		if meters != row["meters"]:
			row["meters"] = meters
			var mark: String = place["mark"]
			# Com marca de missão, a função vai curta (o nome do filtro), para a linha não quebrar.
			var role: String = MapCanvas.ROLES[place["kind"]] if mark == "" else "%s · %s" % [_short_role(place["kind"]), MISSIONS.get(mark, "")]
			var title: String = place["name"] + ("" if mark == "" else "  " + mark)
			row["button"].text = "%s\n%s\n%d m em linha reta" % [title, role, meters] if _column_width == COLUMN else "%s · %d m em linha reta\n%s" % [title, meters, role]

func _short_role(kind: String) -> String:
	for entry in FILTERS:
		if entry[0] == kind:
			return entry[1].to_lower()
	return kind

func _place_button(id: String) -> Button:
	var button := Button.new()
	button.name = "place-" + id
	button.alignment = HORIZONTAL_ALIGNMENT_LEFT
	button.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	button.custom_minimum_size = Vector2(_column_width - 16.0, 0)
	button.focus_mode = Control.FOCUS_NONE
	button.add_theme_font_size_override("font_size", UiTheme.SMALL)
	button.tooltip_text = "Mostrar no mapa. " + STRAIGHT
	button.pressed.connect(select.bind(id))
	_list.add_child(button)
	return button

# --- Entrada ---

func _inside(at: Vector2) -> bool:
	return Rect2(Vector2.ZERO, view.extent).has_point(at)

# O botão que pede um destino: o esquerdo; o direito também, quando é o esquerdo que gira a câmera.
func _orders(button: int) -> bool:
	return button == MOUSE_BUTTON_LEFT or (button == MOUSE_BUTTON_RIGHT and scene._cfg("camera", "rotate_button", "right") == "left")

# Todo evento do mouse sobre o mapa é dele. O destino sai só ao soltar, e só se o botão não saiu do lugar: arrastar nunca pede.
func _map_input(event: InputEvent) -> void:
	if event is InputEventMouseButton:
		view.accept_event()
		var button: int = event.button_index
		if button == MOUSE_BUTTON_WHEEL_UP or button == MOUSE_BUTTON_WHEEL_DOWN:
			if event.pressed and _inside(event.position):
				_press = {}   # aproximar com o botão preso desfaz o clique
				zoom_by(1 if button == MOUSE_BUTTON_WHEEL_UP else -1, event.position)
		elif _orders(button):
			if event.pressed:
				if _press.is_empty() and _inside(event.position):
					_press = {"button": button, "at": event.position, "center": projection.center, "spot": projection.to_world(event.position),
						"under": view.marker_at(event.position), "dragged": false}
				else:
					_press = {}
			elif not _press.is_empty() and _press["button"] == button:
				var press := _press
				_press = {}
				if not press["dragged"] and _inside(event.position) and event.position.distance_to(press["at"]) <= DRAG:
					view.order_place(press["under"], press["spot"])
		elif event.pressed:
			_press = {}   # outro botão no meio: não é um clique
	elif event is InputEventMouseMotion:
		if not _press.is_empty():
			_drag(event)
		elif scene.rotating:   # o giro começado no mundo continua ao passar por cima do mapa
			scene.yaw = wrapf(scene.yaw - event.relative.x * float(scene._cfg("camera", "yaw_per_pixel", 0.008)), -PI, PI)
		var under := view.marker_at(event.position)
		view.tooltip_text = "" if under.is_empty() else "%s — %s" % [under["name"], MapCanvas.ROLES[under["kind"]]]

func _drag(event: InputEventMouseMotion) -> void:
	if not event.button_mask & (1 << (int(_press["button"]) - 1)):
		_press = {}   # o botão foi solto onde o mapa não viu
		return
	var moved: Vector2 = event.position - _press["at"]
	if not _press["dragged"] and moved.length() > DRAG:
		_press["dragged"] = true
		stats["drags"] += 1
	if _press["dragged"] and level > 0:   # no 1× a região inteira já está à vista
		follow = false
		center = _press["center"] - moved / projection.scale
		_update_projection()
