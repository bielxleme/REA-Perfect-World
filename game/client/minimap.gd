extends Node
# Minimapa (LOTE056, EXPERIMENTAL). Só apresentação e pedidos: desenha o que o Core entregou (terreno, NPCs, pontos seguros,
# posição e a viagem confirmada) e transforma um clique no mesmo pedido move-to do clique no chão (travel_layer.gd). Não procura
# caminho, não conhece limites de viagem e não decide nada: recusa e aceite são do Core. Criaturas e itens no chão ficam de fora.
#
# A janela é da fundação de interface (ui_windows.gd): arrasta pelo título, some com N ou o X e não é fechada pelo Esc. Zoom,
# orientação, legenda e visibilidade valem na sessão do jogo; os padrões vêm de controls.json ("minimap"); nada vai para saves.
#
# O mapa desenhado é um dado (`source`: tamanho em metros, imagem e trilhas), para um mapa regional ou mundial futuro trocar a
# fonte sem mudar a janela. A orientação é um rumo em radianos (heading()), não uma câmera.

const UiWindow := preload("res://ui_window.gd")
const UiTheme := preload("res://ui_theme.gd")
const MapProjection := preload("res://map_projection.gd")
const MapRaster := preload("res://map_raster.gd")

const UNIT := 1_000_000.0
const SIDE := 192.0                    # px do mapa, quadrado
const RADII := [12.0, 24.0, 0.0]       # m vistos do centro à borda; 0: a região inteira
const ORIENTATIONS := ["north", "camera"]
const PICK := 7.0                      # px de folga sobre o marcador de um personagem
const LABEL_SIZE := 10
const PATH_GAP := 1.2                  # m entre os pontos de uma trilha
const OUTSIDE := Color(0.03, 0.04, 0.06)
const TRAIL := Color(0.95, 0.86, 0.62, 0.9)
const INK := Color(0.02, 0.02, 0.04)
const SELF := Color(1.0, 1.0, 1.0)
const GOING := Color(0.35, 0.85, 1.0)  # as mesmas cores do marcador 3D (travel_layer.gd)
const HELD := Color(1.0, 0.75, 0.2)
const REFUSED := Color(1.0, 0.35, 0.3)
const COLORS := {"talk": UiTheme.INFO, "trainer": UiTheme.SPECIAL, "merchant": UiTheme.TITLE, "haven": UiTheme.SUCCESS}
const ROLES := {"talk": "conversa e missões", "trainer": "instrutora", "merchant": "mercadora", "haven": "ponto seguro"}
const LEGEND := [["self", "Você"], ["talk", "Conversa"], ["trainer", "Instrutora"], ["merchant", "Mercadora"],
	["haven", "Ponto seguro"], ["wall", "Parede"], ["trail", "Trilha"], ["going", "Destino"], ["held", "Suspenso"], ["refused", "Recusado"]]
const STEEP_ENTRY := ["steep", "Íngreme"]   # só quando o terreno tem rampa que o Core trata como parede

var scene: Node3D                      # region.gd
var window: UiWindow                   # nasce com o primeiro mapa: os contratos sem viagem não ganham janela
var view: Control
var legend: Control
var projection := MapProjection.new()
var source := {}                       # {key, size (m), texture, paths}
var image: Image
var live := false                      # há um estado desta sessão para mostrar
var shown := true
var level := 1
var orientation := "north"
var shown_markers: Array = []          # o que o último desenho pôs no mapa: {kind, at (px), name, label}
var shown_labels: Array = []           # os retângulos dos nomes escritos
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
		entries = LEGEND + [STEEP_ENTRY] if sharp else LEGEND
		_seen = []
	if window == null:
		_build_window()
	legend.size = Vector2(SIDE, ceili(entries.size() / 2.0) * 15.0 + 4.0)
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
	view = Control.new()
	view.name = "Map"
	view.custom_minimum_size = Vector2(SIDE, SIDE)
	view.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	view.clip_contents = true
	view.mouse_force_pass_scroll_events = false   # a roda aqui é do mapa, nunca da câmera
	view.draw.connect(_draw_map)
	view.gui_input.connect(_map_input)
	window.body.add_child(view)
	legend = Control.new()   # por cima do pé do mapa: a janela não muda de tamanho; um clique a fecha
	legend.name = "Legend"
	legend.visible = false
	legend.mouse_force_pass_scroll_events = false
	legend.draw.connect(_draw_legend)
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
	_retitle()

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
		var under := marker_at(event.position)
		view.tooltip_text = "" if under.is_empty() else "%s — %s" % [under["name"], ROLES[under["kind"]]]

func _legend_input(event: InputEvent) -> void:
	if event is InputEventMouseButton:
		legend.accept_event()
		if event.pressed and event.button_index == MOUSE_BUTTON_LEFT:
			legend.visible = false

# O marcador (personagem ou ponto seguro) sob o ponto, em pixels do mapa; {} se não há.
func marker_at(at: Vector2) -> Dictionary:
	var best := {}
	var near := PICK
	for marker: Dictionary in shown_markers:
		var gap: float = at.distance_to(marker["at"])
		if gap <= near:
			near = gap
			best = marker
	return best

func _order(at: Vector2) -> void:
	if not Rect2(Vector2.ZERO, view.size).has_point(at):
		return   # com outro botão ainda preso no mapa, o Godot entrega aqui cliques dados fora dele
	_update_projection()
	var under := marker_at(at)
	if not under.is_empty() and under["kind"] != "haven":   # o clique é do personagem, como na cena 3D
		stats["npc"] += 1
		scene.travel.near_hint(under["name"])
		return
	var spot := projection.to_world(at)
	if not Rect2(Vector2.ZERO, source["size"]).has_point(spot):
		stats["outside"] += 1
		return
	if scene.travel.order_at(spot):
		stats["orders"] += 1

# --- O que mostrar ---

func _process(_delta: float) -> void:
	if window == null or not window.visible:
		return
	_update_projection()
	var now := _signature()
	if now != _seen:
		_seen = now
		view.queue_redraw()

func _hero_spot() -> Vector2:
	var node: Node3D = scene.views[scene.hero_id]["node"]
	return Vector2(node.position.x, node.position.z)

# Para onde o personagem desenhado está virado, como vetor do mundo.
func _facing() -> Vector2:
	var pivot: Node3D = scene.views[scene.hero_id]["pivot"]
	var angle := 0.0 if pivot == null else pivot.rotation.y
	return Vector2(sin(angle), cos(angle))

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

# Os personagens e pontos seguros que o estado conhece, em metros.
func places() -> Array:
	var list: Array = []
	var layer: Node = scene.quest_layer
	if layer != null:
		var marks: Dictionary = layer.lore.get("markers", {})
		for id in layer.npcs:
			var spec: Dictionary = layer.npcs[id]["spec"]
			var roles: Array = spec.get("roles", [])
			var kind := "merchant" if "merchant" in roles else "trainer" if "trainer" in roles else "talk"
			var mark: String = marks.get(id, {}).get("marker", "")
			list.append({"kind": kind, "id": id, "spot": Vector2(float(spec["x"]), float(spec["y"])) / UNIT, "name": spec["name"],
				"label": String(spec["name"]).get_slice(" ", String(spec["name"]).get_slice_count(" ") - 1), "mark": layer.MARKS.get(mark, "")})
	var vitals: Variant = scene.entity(scene.hero_id).get("vitals")
	if vitals is Dictionary:
		for id in vitals.get("havens", []):
			if scene.havens.has(id):
				var haven: Dictionary = scene.havens[id]
				list.append({"kind": "haven", "id": id, "spot": Vector2(float(haven["x"]), float(haven["y"])) / UNIT, "name": haven["name"],
					"label": "seguro", "mark": ""})
	return list

func _signature() -> Array:
	if not scene.views.has(scene.hero_id):
		return []
	var marks := places().map(func(place: Dictionary) -> String: return place["id"] + place["mark"])
	return [projection.center, snappedf(projection.heading, 0.005), projection.scale, projection.to_map(_hero_spot()).snapped(Vector2(0.5, 0.5)),
		snappedf(_facing().angle(), 0.05), scene.travel.marked.duplicate(), scene.travel.rejected.duplicate(), marks,
		scene.entity(scene.hero_id).get("alive", false)]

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

# --- Desenho ---

func _draw_map() -> void:
	if source.is_empty() or not scene.views.has(scene.hero_id):
		return
	var started := Time.get_ticks_usec()
	var frame := Rect2(Vector2.ZERO, Vector2(SIDE, SIDE))
	view.draw_rect(frame, OUTSIDE)
	view.draw_set_transform_matrix(projection.transform())
	view.draw_texture_rect(source["texture"], Rect2(Vector2.ZERO, source["size"]), false)
	view.draw_set_transform_matrix(Transform2D.IDENTITY)
	for trail: PackedVector2Array in source["paths"]:
		for dot in trail:
			var at := projection.to_map(dot)
			if frame.has_point(at):
				view.draw_rect(Rect2(at - Vector2.ONE, Vector2(2, 2)), TRAIL)   # retângulos o Godot agrupa numa chamada só

	shown_markers = []
	shown_labels = []
	for place: Dictionary in places():
		var at := projection.to_map(place["spot"])
		if frame.has_point(at):
			shown_markers.append({"kind": place["kind"], "at": at, "name": place["name"], "label": place["label"], "mark": place["mark"]})
	var taken: Array = shown_markers.map(func(m: Dictionary) -> Rect2: return Rect2(m["at"] - Vector2(5, 5), Vector2(10, 10)))
	taken.append(Rect2(projection.to_map(_hero_spot()) - Vector2(6, 6), Vector2(12, 12)))   # nenhum nome cobre o personagem
	for marker: Dictionary in shown_markers:
		_glyph(view, marker["kind"], marker["at"])
		if marker["mark"] != "":
			_text(view, marker["at"] + Vector2(5, -3), marker["mark"], UiTheme.WARNING, 13)
	for marker: Dictionary in shown_markers:
		_name(marker, frame, taken)

	var travel: Dictionary = scene.travel.marked
	if not travel.is_empty():
		var at := projection.to_map(Vector2(travel["x"], travel["y"]) / UNIT)
		var inside := frame.grow(-6).has_point(at)
		at = at.clamp(Vector2(6, 6), Vector2(SIDE - 6, SIDE - 6))   # fora da vista: na borda, na direção dele
		_glyph(view, "held" if travel["held"] else "going", at, inside)
	var refusal: Dictionary = scene.travel.rejected
	if not refusal.is_empty():
		var at := projection.to_map(Vector2(refusal["x"], refusal["y"]) / UNIT).clamp(Vector2(6, 6), Vector2(SIDE - 6, SIDE - 6))
		_glyph(view, "refused", at)
		var font := ThemeDB.fallback_font
		var width := font.get_string_size(refusal["reason"], HORIZONTAL_ALIGNMENT_LEFT, -1, LABEL_SIZE).x
		_text(view, Vector2(clampf(at.x - width / 2.0, 2.0, maxf(2.0, SIDE - width - 2.0)), at.y + 17 if at.y < SIDE - 20 else at.y - 10),
			refusal["reason"], REFUSED, LABEL_SIZE)

	_arrow(view, projection.to_map(_hero_spot()), _facing().rotated(projection.heading), scene.entity(scene.hero_id).get("alive", false))
	var north := Vector2.UP.rotated(projection.heading)   # a bússola gira com o mapa
	var at_north := frame.get_center() + north * (SIDE / 2.0 - 11.0) / maxf(absf(north.x), absf(north.y))
	view.draw_circle(at_north, 8.0, Color(INK, 0.75))
	_text(view, at_north + Vector2(-4, 4), "N", SELF, 11)
	view.draw_rect(frame, UiTheme.EDGE, false, 1.0)
	var took := (Time.get_ticks_usec() - started) / 1000.0
	stats["draws"] += 1
	stats["draw_ms"] += took
	stats["draw_ms_max"] = maxf(stats["draw_ms_max"], took)

# O nome ao lado do marcador, onde não cobrir outro; sem lugar, fica só a dica do mouse.
func _name(marker: Dictionary, frame: Rect2, taken: Array) -> void:
	var font := ThemeDB.fallback_font
	var size := font.get_string_size(marker["label"], HORIZONTAL_ALIGNMENT_LEFT, -1, LABEL_SIZE)
	var at: Vector2 = marker["at"]
	for offset in [Vector2(-size.x / 2.0, 6), Vector2(-size.x / 2.0, -6 - size.y), Vector2(8, -size.y / 2.0), Vector2(-8 - size.x, -size.y / 2.0)]:
		var box := Rect2(at + offset, size)
		if frame.encloses(box) and not taken.any(func(other: Rect2) -> bool: return other.intersects(box.grow_individual(2, 0, 2, 0))):
			_text(view, box.position + Vector2(0, font.get_ascent(LABEL_SIZE)), marker["label"], SELF, LABEL_SIZE)
			taken.append(box)
			shown_labels.append(box)
			return

func _text(on: Control, at: Vector2, text: String, color: Color, size: int) -> void:
	var font := ThemeDB.fallback_font
	on.draw_string_outline(font, at, text, HORIZONTAL_ALIGNMENT_LEFT, -1, size, 4, INK)
	on.draw_string(font, at, text, HORIZONTAL_ALIGNMENT_LEFT, -1, size, color)

# Cada tipo tem uma forma própria, além da cor: círculo (conversa), losango (instrutora), quadrado (mercadora), casa (ponto
# seguro), anel com ponto (destino), anel com pausa (suspenso) e X (recusa).
func _glyph(on: Control, kind: String, at: Vector2, inside := true) -> void:
	match kind:
		"talk":
			on.draw_circle(at, 5.5, INK)
			on.draw_circle(at, 4.0, COLORS[kind])
		"trainer", "merchant", "haven":
			var shape: PackedVector2Array
			if kind == "trainer":
				shape = PackedVector2Array([Vector2(0, -6), Vector2(6, 0), Vector2(0, 6), Vector2(-6, 0)])
			elif kind == "merchant":
				shape = PackedVector2Array([Vector2(-4.5, -4.5), Vector2(4.5, -4.5), Vector2(4.5, 4.5), Vector2(-4.5, 4.5)])
			else:
				shape = PackedVector2Array([Vector2(0, -6.5), Vector2(6, -1), Vector2(4, -1), Vector2(4, 5), Vector2(-4, 5), Vector2(-4, -1), Vector2(-6, -1)])
			var placed := Transform2D(0.0, at) * shape
			on.draw_colored_polygon(placed, COLORS[kind])
			placed.append(placed[0])
			on.draw_polyline(placed, INK, 1.5)
		"going", "held":
			var color := GOING if kind == "going" else HELD
			on.draw_arc(at, 6.0, 0.0, TAU, 24, INK, 4.0)
			on.draw_arc(at, 6.0, 0.0, TAU, 24, color, 2.0)
			if kind == "held":
				for side in [-2.0, 2.0]:
					on.draw_rect(Rect2(at + Vector2(side - 1.0, -3.0), Vector2(2, 6)), color)
			elif inside:
				on.draw_circle(at, 2.0, color)
		"refused":
			for way: Vector2 in [Vector2(5, 5), Vector2(5, -5)]:
				on.draw_line(at - way, at + way, INK, 4.5)
				on.draw_line(at - way, at + way, REFUSED, 2.5)

# O personagem: uma seta na direção em que está virado.
func _arrow(on: Control, at: Vector2, way: Vector2, alive: bool) -> void:
	var side := way.orthogonal()
	var shape := PackedVector2Array([at + way * 8.0, at - way * 5.0 + side * 5.0, at - way * 2.0, at - way * 5.0 - side * 5.0])
	on.draw_colored_polygon(shape, SELF if alive else UiTheme.MUTED)
	shape.append(shape[0])
	on.draw_polyline(shape, INK, 1.5)

func _draw_legend() -> void:
	var font := ThemeDB.fallback_font
	legend.draw_rect(Rect2(Vector2.ZERO, legend.size), Color(UiTheme.BACKGROUND, 0.94))
	for i in entries.size():
		var kind: String = entries[i][0]
		var at := Vector2(8 + (i % 2) * SIDE / 2.0, 9 + floori(i / 2.0) * 15)
		match kind:
			"self":
				_arrow(legend, at, Vector2.UP, true)
			"trail":
				for dx in [-5, 0, 5]:
					legend.draw_rect(Rect2(at + Vector2(dx - 1, -1), Vector2(2, 2)), TRAIL)
			"wall":
				legend.draw_rect(Rect2(at - Vector2(6, 5), Vector2(12, 10)), MapRaster.WALL)
				legend.draw_rect(Rect2(at - Vector2(6, 5), Vector2(12, 10)), MapRaster.RIM, false, 2.0)
			"steep":
				legend.draw_rect(Rect2(at - Vector2(6, 5), Vector2(12, 10)), MapRaster.STEEP)
				for dx in [-4, 1]:
					legend.draw_line(at + Vector2(dx, 5), at + Vector2(dx + 4, -5), MapRaster.STEEP.darkened(0.55), 2.0)
			_:
				_glyph(legend, kind, at)
		legend.draw_string(font, at + Vector2(12, 4), entries[i][1], HORIZONTAL_ALIGNMENT_LEFT, -1, LABEL_SIZE, UiTheme.TEXT)
