extends Node
# Minimapa (LOTE056, EXPERIMENTAL). Só apresentação e pedidos: desenha o que o Core entregou (terreno, NPCs, pontos seguros,
# posição e a viagem confirmada) e transforma um clique no mesmo pedido move-to do clique no chão (travel_layer.gd). Não procura
# caminho, não conhece limites de viagem e não decide nada: recusa e aceite são do Core. Criaturas e itens no chão ficam de fora.
#
# A janela é da fundação de interface (ui_windows.gd): arrasta pelo título, some com N ou o X e não é fechada pelo Esc. Zoom,
# orientação, legenda e visibilidade valem na sessão do jogo; os padrões vêm de controls.json ("minimap"); nada vai para saves.
#
# O mapa desenhado é um dado (`source`: tamanho em metros, imagem e trilhas), gerado só aqui: o mapa regional (region_map.gd,
# LOTE057) usa o mesmo. O desenho é do map_canvas.gd, comum aos dois. A orientação é um rumo em radianos (heading()), não uma câmera.

const UiWindow := preload("res://ui_window.gd")
const MapCanvas := preload("res://map_canvas.gd")
const MapProjection := preload("res://map_projection.gd")
const MapRaster := preload("res://map_raster.gd")

const SIDE := 192.0                    # px do mapa, quadrado
const RADII := [12.0, 24.0, 0.0]       # m vistos do centro à borda; 0: a região inteira
const ORIENTATIONS := ["north", "camera"]
const PATH_GAP := 1.2                  # m entre os pontos de uma trilha
const LEGEND := MapCanvas.LEGEND

var scene: Node3D                      # region.gd
var window: UiWindow                   # nasce com o primeiro mapa: os contratos sem viagem não ganham janela
var view: MapCanvas
var legend: Control
var projection := MapProjection.new()
var source := {}                       # {key, size (m), texture, paths}
var image: Image
var live := false                      # há um estado desta sessão para mostrar
var shown := true
var level := 1
var orientation := "north"
var shown_markers: Array:              # o que o último desenho pôs no mapa (ver map_canvas.gd)
	get:
		return [] if view == null else view.shown_markers
var shown_labels: Array:
	get:
		return [] if view == null else view.shown_labels
var entries: Array = LEGEND            # o que a legenda deste mapa lista
var stats := {"builds": 0, "build_ms": 0.0, "draws": 0, "draw_ms": 0.0, "draw_ms_max": 0.0, "orders": 0, "npc": 0, "outside": 0}
var _seen: Array = []                  # o que o desenho atual mostra; só se redesenha quando muda
var _turn: Button
var _zoom_in: Button
var _zoom_out: Button

func setup(owner_scene: Node3D) -> void:
	scene = owner_scene
	shown = bool(scene._cfg("minimap", "show", true))
	level = clampi(int(scene._cfg("minimap", "zoom", 1)), 0, RADII.size() - 1)
	var wanted := str(scene._cfg("minimap", "orientation", "north"))
	orientation = wanted if wanted in ORIENTATIONS else "north"

# Outra sessão do Core: nada do que se desenhou vale até o estado dela chegar.
func reset() -> void:
	live = false
	_seen = []
	if window != null:
		window.visible = false

# A cada estado com terreno. A imagem só é refeita quando o terreno, o tamanho do mundo ou as trilhas mudam.
func load_map() -> void:
	var world := Vector2i(int(scene.state["world"]["width"]), int(scene.state["world"]["height"]))
	var trails: Array = scene.art_manifest.get("paths", [])
	var key := hash([scene.terrain, scene.physics, world, trails])
	if source.get("key") != key:
		var started := Time.get_ticks_usec()
		image = MapRaster.build(scene.terrain, world, scene.physics)
		source = {"key": key, "size": Vector2(world), "texture": ImageTexture.create_from_image(image), "paths": trails.map(_dotted)}
		stats["builds"] += 1
		stats["build_ms"] = (Time.get_ticks_usec() - started) / 1000.0
		var sharp: bool = scene.terrain["surfaces"].any(func(s: Dictionary) -> bool: return scene.predictor.steep(s))
		entries = LEGEND + [MapCanvas.STEEP_ENTRY] if sharp else LEGEND
		_seen = []
	if window == null:
		_build_window()
	view.source = source
	legend.size = Vector2(SIDE, MapCanvas.legend_height(entries))
	legend.position = Vector2(0, SIDE - legend.size.y)
	legend.queue_redraw()
	live = true
	_sync_window()

func toggle() -> void:
	shown = not shown
	_sync_window()
	if not shown:
		scene._note("Mapa escondido: %s mostra" % OS.get_keycode_string(scene.map_key))

func zoom_by(steps: int) -> void:
	level = clampi(level + steps, 0, RADII.size() - 1)
	_retitle()

func turn() -> void:
	orientation = ORIENTATIONS[(ORIENTATIONS.find(orientation) + 1) % ORIENTATIONS.size()]
	_retitle()

# O rumo que fica no topo do mapa.
func heading() -> float:
	return float(scene.yaw) if orientation == "camera" else 0.0

func _sync_window() -> void:
	if window == null:
		return
	var wanted := shown and live
	if wanted:
		_update_projection()
	if window.visible != wanted:
		window.visible = wanted

# --- A janela ---

func _build_window() -> void:
	window = UiWindow.new()
	window.name = "Minimap"
	window.placement = func(size: Vector2) -> Vector2: return Vector2(get_viewport().get_visible_rect().size.x - size.x, 0.0)
	window.close_requested.connect(toggle)
	view = MapCanvas.new()
	view.name = "Map"
	view.scene = scene
	view.projection = projection
	view.stats = stats
	view.extent = Vector2(SIDE, SIDE)
	view.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	view.gui_input.connect(_map_input)
	window.body.add_child(view)
	legend = Control.new()   # por cima do pé do mapa: a janela não muda de tamanho; um clique a fecha
	legend.name = "Legend"
	legend.visible = false
	legend.mouse_force_pass_scroll_events = false
	legend.draw.connect(func() -> void: MapCanvas.draw_legend(legend, entries))
	legend.gui_input.connect(_legend_input)
	view.add_child(legend)
	var row := HBoxContainer.new()
	window.body.add_child(row)
	_zoom_out = _button(row, "−", "Afastar o mapa (roda para baixo)", zoom_by.bind(1))
	_zoom_in = _button(row, "+", "Aproximar o mapa (roda para cima)", zoom_by.bind(-1))
	_turn = _button(row, "Norte", "", turn)
	_turn.custom_minimum_size.x = 66
	_button(row, "Legenda", "Mostrar ou esconder a legenda", func() -> void: legend.visible = not legend.visible)
	window.visible = false
	scene.windows.add("minimap", window, false, false)   # o Esc não a fecha
	window.close_button.tooltip_text = "Esconder o mapa (%s)" % OS.get_keycode_string(scene.map_key)
	window.close_button.accessibility_name = window.close_button.tooltip_text
	var expand := window.add_tool("Abrir o mapa regional (%s)" % OS.get_keycode_string(scene.region_map_key), _draw_expand)
	expand.name = "Expand"
	expand.pressed.connect(func() -> void: scene.region_map.toggle())
	_retitle()

# Um quadro com uma seta para fora: abre o mapa grande.
func _draw_expand(button: Button) -> void:
	var c := button.size / 2.0
	var ink := button.get_theme_color("font_color")
	button.draw_rect(Rect2(c - Vector2(6, 6), Vector2(12, 12)), ink, false, 1.5)
	button.draw_line(c + Vector2(-3, 3), c + Vector2(3, -3), ink, 2.0, true)
	button.draw_polyline(PackedVector2Array([c + Vector2(-1, -3), c + Vector2(3, -3), c + Vector2(3, 1)]), ink, 2.0)

func _button(row: HBoxContainer, text: String, hint: String, action: Callable) -> Button:
	var button := Button.new()
	button.text = text
	button.tooltip_text = hint
	button.accessibility_name = hint
	button.custom_minimum_size = Vector2(28, 0)
	button.focus_mode = Control.FOCUS_NONE
	button.pressed.connect(action)
	row.add_child(button)
	return button

func _retitle() -> void:
	if window == null:
		return
	var radius: float = RADII[level]
	window.title_label.text = "Mapa · região" if radius == 0.0 else "Mapa · %d m" % int(radius)
	_turn.text = "Norte" if orientation == "north" else "Câmera"
	_turn.tooltip_text = "Orientação: %s no topo" % ("o norte" if orientation == "north" else "a frente da câmera")
	_turn.accessibility_name = _turn.tooltip_text
	_zoom_in.disabled = level == 0
	_zoom_out.disabled = level == RADII.size() - 1

# --- Entrada ---

# Todo evento do mouse sobre o mapa é dele: nada chega ao terreno, ao combate, à coleta ou à câmera.
func _map_input(event: InputEvent) -> void:
	if event is InputEventMouseButton:
		view.accept_event()
		if not event.pressed:
			return
		if event.button_index == MOUSE_BUTTON_WHEEL_UP:
			zoom_by(-1)
		elif event.button_index == MOUSE_BUTTON_WHEEL_DOWN:
			zoom_by(1)
		elif event.button_index == MOUSE_BUTTON_LEFT or (event.button_index == MOUSE_BUTTON_RIGHT and scene._cfg("camera", "rotate_button", "right") == "left"):
			_order(event.position)
	elif event is InputEventMouseMotion:
		if scene.rotating:   # o giro começado no mundo continua ao passar por cima do mapa
			scene.yaw = wrapf(scene.yaw - event.relative.x * float(scene._cfg("camera", "yaw_per_pixel", 0.008)), -PI, PI)
		var under := view.marker_at(event.position)
		view.tooltip_text = "" if under.is_empty() else "%s — %s" % [under["name"], MapCanvas.ROLES[under["kind"]]]

func _legend_input(event: InputEvent) -> void:
	if event is InputEventMouseButton:
		legend.accept_event()
		if event.pressed and event.button_index == MOUSE_BUTTON_LEFT:
			legend.visible = false

func _order(at: Vector2) -> void:
	if not Rect2(Vector2.ZERO, view.size).has_point(at):
		return   # com outro botão ainda preso no mapa, o Godot entrega aqui cliques dados fora dele
	_update_projection()
	view.order_place(view.marker_at(at), projection.to_world(at))

# --- O que mostrar ---

func _process(_delta: float) -> void:
	if window == null or not window.visible:
		return
	_update_projection()
	var now := view.signature()
	if now != _seen:
		_seen = now
		view.queue_redraw()

func _hero_spot() -> Vector2:
	return view.hero_spot()

func places() -> Array:
	return view.places()

func _update_projection() -> void:
	if source.is_empty() or not scene.views.has(scene.hero_id):
		return
	var world: Vector2 = source["size"]
	projection.size = Vector2(SIDE, SIDE)
	projection.heading = heading()
	var radius: float = RADII[level]
	if radius == 0.0:   # a região inteira, também quando girada
		var c := absf(cos(projection.heading))
		var s := absf(sin(projection.heading))
		projection.scale = SIDE / maxf(world.x * c + world.y * s, world.x * s + world.y * c)
		projection.center = world / 2.0
	else:
		projection.scale = SIDE / (2.0 * radius)
		var step := 0.5 / projection.scale   # meio pixel: parado ou quase, nada se redesenha
		projection.center = _hero_spot().snapped(Vector2(step, step))

# Uma trilha do tema (metros, [x, y]) em pontos igualmente espaçados.
func _dotted(trail: Dictionary) -> PackedVector2Array:
	var dots := PackedVector2Array()
	var carry := 0.0
	var points: Array = trail["points"]
	for i in points.size() - 1:
		var from := Vector2(points[i][0], points[i][1])
		var to := Vector2(points[i + 1][0], points[i + 1][1])
		var length := from.distance_to(to)
		while carry < length:
			dots.append(from.move_toward(to, carry))
			carry += PATH_GAP
		carry -= length
	return dots
