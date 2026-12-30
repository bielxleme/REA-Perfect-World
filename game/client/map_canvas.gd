extends Control
# Desenho cartográfico compartilhado pelo minimapa e pelo mapa regional (LOTE057, EXPERIMENTAL; extraído do minimap.gd do
# LOTE056). Só apresentação e o pedido de um destino: desenha a fonte pela projeção, os personagens e pontos seguros do estado, a
# viagem confirmada, a recusa e o personagem. Não procura caminho, não conhece limites de viagem e não decide nada.
#
# Quem o usa dá o tamanho (`extent`), a fonte ({key, size (m), texture, paths}), o centro, a escala e o rumo (`projection`), os
# filtros e o dicionário de contagens, e decide o que cada evento do mouse significa.

const UiTheme := preload("res://ui_theme.gd")
const MapProjection := preload("res://map_projection.gd")
const MapRaster := preload("res://map_raster.gd")

const UNIT := 1_000_000.0
const PICK := 7.0                      # px de folga sobre o marcador de um personagem
const LABEL_SIZE := 10
const INSET := 6.0                     # px da borda para o que está fora da vista (destino, recusa, personagem)
const OUTSIDE := Color(0.03, 0.04, 0.06)
const TRAIL := Color(0.95, 0.86, 0.62, 0.9)
const INK := Color(0.02, 0.02, 0.04)
const SELF := Color(1.0, 1.0, 1.0)
const GOING := Color(0.35, 0.85, 1.0)  # as mesmas cores do marcador 3D (travel_layer.gd)
const HELD := Color(1.0, 0.75, 0.2)
const REFUSED := Color(1.0, 0.35, 0.3)
const COLORS := {"talk": UiTheme.INFO, "trainer": UiTheme.SPECIAL, "merchant": UiTheme.TITLE, "crafter": Color("fb923c"),
	"haven": UiTheme.SUCCESS}
const ROLES := {"talk": "conversa e missões", "trainer": "instrutora", "merchant": "mercadora", "crafter": "artesão", "haven": "ponto seguro"}
const LEGEND := [["self", "Você"], ["talk", "Conversa"], ["trainer", "Instrutora"], ["merchant", "Mercadora"], ["crafter", "Artesão"],
	["haven", "Ponto seguro"], ["wall", "Parede"], ["trail", "Trilha"], ["going", "Destino"], ["held", "Suspenso"], ["refused", "Recusado"]]
const STEEP_ENTRY := ["steep", "Íngreme"]   # só quando o terreno tem rampa que o Core trata como parede

var scene: Node3D                      # region.gd
var source := {}                       # {key, size (m), texture, paths}; a mesma nos dois mapas
var extent := Vector2.ZERO:            # px desenhados
	set(value):
		extent = value
		custom_minimum_size = value
var projection := MapProjection.new()
var filtered := {}                     # tipo de marcador (ou "trail") -> true: não se desenha
var selected := ""                     # id do ponto destacado
var stats := {}                        # do dono: draws, draw_ms, draw_ms_max, orders, npc, outside
var shown_markers: Array = []          # o que o último desenho pôs no mapa: {id, kind, at (px), name, label, mark}
var shown_labels: Array = []           # os retângulos dos nomes escritos

func _init() -> void:
	clip_contents = true
	mouse_force_pass_scroll_events = false   # a roda aqui é do mapa, nunca da câmera

func _ready_to_draw() -> bool:
	return scene != null and not source.is_empty() and scene.views.has(scene.hero_id)

func hero_spot() -> Vector2:
	var node: Node3D = scene.views[scene.hero_id]["node"]
	return Vector2(node.position.x, node.position.z)

# Para onde o personagem desenhado está virado, como vetor do mundo.
func facing() -> Vector2:
	var pivot: Node3D = scene.views[scene.hero_id]["pivot"]
	var angle := 0.0 if pivot == null else pivot.rotation.y
	return Vector2(sin(angle), cos(angle))

# Os personagens e pontos seguros que o estado conhece, em metros. Os filtros não mudam esta lista.
func places() -> Array:
	var list: Array = []
	var layer: Node = scene.quest_layer
	if layer != null:
		var marks: Dictionary = layer.lore.get("markers", {})
		for id in layer.npcs:
			var spec: Dictionary = layer.npcs[id]["spec"]
			var roles: Array = spec.get("roles", [])
			var kind := "merchant" if "merchant" in roles else "trainer" if "trainer" in roles else "crafter" if "crafter" in roles else "talk"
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

# O que um clique no mapa pede: `under` é o marcador clicado e `spot`, o ponto do mundo (metros).
func order_place(under: Dictionary, spot: Vector2) -> void:
	if not under.is_empty() and under["kind"] != "haven":   # o clique é do personagem, como na cena 3D
		stats["npc"] += 1
		scene.travel.near_hint(under["name"])
		return
	if not Rect2(Vector2.ZERO, source["size"]).has_point(spot):
		stats["outside"] += 1
		return
	if scene.travel.order_at(spot):
		stats["orders"] += 1

# O que o desenho mostra; o dono só pede outro quando isto muda.
func signature() -> Array:
	if not _ready_to_draw():
		return []
	var marks := places().map(func(place: Dictionary) -> String: return place["id"] + place["mark"])
	return [projection.center, snappedf(projection.heading, 0.005), projection.scale, projection.to_map(hero_spot()).snapped(Vector2(0.5, 0.5)),
		snappedf(facing().angle(), 0.05), scene.travel.marked.duplicate(), scene.travel.rejected.duplicate(), marks,
		scene.entity(scene.hero_id).get("alive", false), extent, filtered.keys(), selected, source.get("key")]

# --- Desenho ---

func _draw() -> void:
	if not _ready_to_draw():
		return
	var started := Time.get_ticks_usec()
	var frame := Rect2(Vector2.ZERO, extent)
	var inset := Vector2(INSET, INSET)
	draw_rect(frame, OUTSIDE)
	draw_set_transform_matrix(projection.transform())
	draw_texture_rect(source["texture"], Rect2(Vector2.ZERO, source["size"]), false)
	draw_set_transform_matrix(Transform2D.IDENTITY)
	if not filtered.has("trail"):
		for trail: PackedVector2Array in source["paths"]:
			for dot in trail:
				var at := projection.to_map(dot)
				if frame.has_point(at):
					draw_rect(Rect2(at - Vector2.ONE, Vector2(2, 2)), TRAIL)   # retângulos o Godot agrupa numa chamada só

	shown_markers = []
	shown_labels = []
	for place: Dictionary in places():
		var at := projection.to_map(place["spot"])
		if not filtered.has(place["kind"]) and frame.has_point(at):
			shown_markers.append({"id": place["id"], "kind": place["kind"], "at": at, "name": place["name"], "label": place["label"], "mark": place["mark"]})
	var hero := projection.to_map(hero_spot())
	var taken: Array = shown_markers.map(func(m: Dictionary) -> Rect2: return Rect2(m["at"] - Vector2(5, 5), Vector2(10, 10)))
	taken.append(Rect2(hero - Vector2(6, 6), Vector2(12, 12)))   # nenhum nome cobre o personagem
	for marker: Dictionary in shown_markers:
		if marker["id"] == selected:
			draw_arc(marker["at"], 10.0, 0.0, TAU, 32, INK, 4.0)
			draw_arc(marker["at"], 10.0, 0.0, TAU, 32, SELF, 2.0)
		glyph(self, marker["kind"], marker["at"])
		if marker["mark"] != "":
			text(self, marker["at"] + Vector2(5, -3), marker["mark"], UiTheme.WARNING, 13)
	for marker: Dictionary in shown_markers:
		_label_marker(marker, frame, taken)

	var travel: Dictionary = scene.travel.marked
	if not travel.is_empty():
		var at := projection.to_map(Vector2(travel["x"], travel["y"]) / UNIT)
		var inside := frame.grow(-INSET).has_point(at)
		at = at.clamp(inset, extent - inset)   # fora da vista: na borda, na direção dele
		glyph(self, "held" if travel["held"] else "going", at, inside)
	var refusal: Dictionary = scene.travel.rejected
	if not refusal.is_empty():
		var at := projection.to_map(Vector2(refusal["x"], refusal["y"]) / UNIT).clamp(inset, extent - inset)
		glyph(self, "refused", at)
		var font := ThemeDB.fallback_font
		var width := font.get_string_size(refusal["reason"], HORIZONTAL_ALIGNMENT_LEFT, -1, LABEL_SIZE).x
		text(self, Vector2(clampf(at.x - width / 2.0, 2.0, maxf(2.0, extent.x - width - 2.0)), at.y + 17 if at.y < extent.y - 20 else at.y - 10),
			refusal["reason"], REFUSED, LABEL_SIZE)

	var alive: bool = scene.entity(scene.hero_id).get("alive", false)
	if frame.grow(0.5).has_point(hero):
		arrow(self, hero, facing().rotated(projection.heading), alive)
	else:   # fora da vista (mapa deslocado): na borda, só o contorno, apontando para onde ele está
		var edge := hero.clamp(inset, extent - inset)
		arrow(self, edge, edge.direction_to(hero), alive, false)
	var north := Vector2.UP.rotated(projection.heading)   # a bússola gira com o mapa
	var at_north := frame.get_center() + north * (minf(extent.x, extent.y) / 2.0 - 11.0) / maxf(absf(north.x), absf(north.y))
	draw_circle(at_north, 8.0, Color(INK, 0.75))
	text(self, at_north + Vector2(-4, 4), "N", SELF, 11)
	draw_rect(frame, UiTheme.EDGE, false, 1.0)
	var took := (Time.get_ticks_usec() - started) / 1000.0
	stats["draws"] += 1
	stats["draw_ms"] += took
	stats["draw_ms_max"] = maxf(stats["draw_ms_max"], took)

# O nome ao lado do marcador, onde não cobrir outro; sem lugar, fica só a dica do mouse.
func _label_marker(marker: Dictionary, frame: Rect2, taken: Array) -> void:
	var font := ThemeDB.fallback_font
	var space := font.get_string_size(marker["label"], HORIZONTAL_ALIGNMENT_LEFT, -1, LABEL_SIZE)
	var at: Vector2 = marker["at"]
	for offset in [Vector2(-space.x / 2.0, 6), Vector2(-space.x / 2.0, -6 - space.y), Vector2(8, -space.y / 2.0), Vector2(-8 - space.x, -space.y / 2.0)]:
		var box := Rect2(at + offset, space)
		if frame.encloses(box) and not taken.any(func(other: Rect2) -> bool: return other.intersects(box.grow_individual(2, 0, 2, 0))):
			text(self, box.position + Vector2(0, font.get_ascent(LABEL_SIZE)), marker["label"], SELF, LABEL_SIZE)
			taken.append(box)
			shown_labels.append(box)
			return

static func text(on: CanvasItem, at: Vector2, content: String, color: Color, font_size: int) -> void:
	var font := ThemeDB.fallback_font
	on.draw_string_outline(font, at, content, HORIZONTAL_ALIGNMENT_LEFT, -1, font_size, 4, INK)
	on.draw_string(font, at, content, HORIZONTAL_ALIGNMENT_LEFT, -1, font_size, color)

# Cada tipo tem uma forma própria, além da cor: círculo (conversa), losango (instrutora), quadrado (mercadora), martelo (artesão),
# casa (ponto seguro), anel com ponto (destino), anel com pausa (suspenso) e X (recusa).
static func glyph(on: CanvasItem, kind: String, at: Vector2, inside := true) -> void:
	match kind:
		"talk":
			on.draw_circle(at, 5.5, INK)
			on.draw_circle(at, 4.0, COLORS[kind])
		"trainer", "merchant", "crafter", "haven":
			var shape: PackedVector2Array
			if kind == "trainer":
				shape = PackedVector2Array([Vector2(0, -6), Vector2(6, 0), Vector2(0, 6), Vector2(-6, 0)])
			elif kind == "crafter":
				shape = PackedVector2Array([Vector2(-6, -6), Vector2(6, -6), Vector2(6, -1), Vector2(2, -1), Vector2(2, 7), Vector2(-2, 7),
					Vector2(-2, -1), Vector2(-6, -1)])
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
static func arrow(on: CanvasItem, at: Vector2, way: Vector2, alive: bool, filled := true) -> void:
	var side := way.orthogonal()
	var shape := PackedVector2Array([at + way * 8.0, at - way * 5.0 + side * 5.0, at - way * 2.0, at - way * 5.0 - side * 5.0])
	var color := SELF if alive else UiTheme.MUTED
	if filled:
		on.draw_colored_polygon(shape, color)
	shape.append(shape[0])
	if not filled:
		on.draw_polyline(shape, INK, 4.0)
	on.draw_polyline(shape, INK if filled else color, 1.5)

# A legenda em colunas, desenhada num controle do dono.
static func draw_legend(on: Control, entries: Array, columns := 2) -> void:
	var font := ThemeDB.fallback_font
	on.draw_rect(Rect2(Vector2.ZERO, on.size), Color(UiTheme.BACKGROUND, 0.94))
	for i in entries.size():
		var kind: String = entries[i][0]
		var at := Vector2(8 + (i % columns) * on.size.x / columns, 9 + floori(i / float(columns)) * 15)
		match kind:
			"self":
				arrow(on, at, Vector2.UP, true)
			"trail":
				for dx in [-5, 0, 5]:
					on.draw_rect(Rect2(at + Vector2(dx - 1, -1), Vector2(2, 2)), TRAIL)
			"wall":
				on.draw_rect(Rect2(at - Vector2(6, 5), Vector2(12, 10)), MapRaster.WALL)
				on.draw_rect(Rect2(at - Vector2(6, 5), Vector2(12, 10)), MapRaster.RIM, false, 2.0)
			"steep":
				on.draw_rect(Rect2(at - Vector2(6, 5), Vector2(12, 10)), MapRaster.STEEP)
				for dx in [-4, 1]:
					on.draw_line(at + Vector2(dx, 5), at + Vector2(dx + 4, -5), MapRaster.STEEP.darkened(0.55), 2.0)
			_:
				glyph(on, kind, at)
		on.draw_string(font, at + Vector2(12, 4), entries[i][1], HORIZONTAL_ALIGNMENT_LEFT, -1, LABEL_SIZE, UiTheme.TEXT)

static func legend_height(entries: Array, columns := 2) -> float:
	return ceili(entries.size() / float(columns)) * 15.0 + 4.0
