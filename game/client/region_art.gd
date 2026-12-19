extends RefCounted
# Tema gráfico "Prado" da região (LOTE-045-C, EXPERIMENTAL). Apresentação procedural ORIGINAL: nada de modelo, textura ou
# som externo. Só lê (1) as superfícies do terreno que o Core entregou e (2) o manifesto de apresentação (region-art.json).
# O Core nunca lê o manifesto e não sabe que este tema existe: trocar este arquivo por outro tema, ou por modelos de verdade,
# não mexe em regra, contrato, save nem física. Uma superfície que um prop "reivindica" (árvore, pedra, acampamento) é
# substituída pelo desenho do prop; as demais viram malha de terreno. Sem manifesto, tudo vira malha de terreno.
#
# Orçamento (perfil Econômico): uma malha de terreno, uma malha de colisão (só para a câmera), ~12 MultiMesh (instâncias
# em lote), uma luz com sombra, um céu procedural. Sem textura, sem arquivo binário.

const UNIT := 1_000_000.0
const CELL := 4.0                 # m: lado das células do índice espacial de alturas
const EDGE_STEP := 1.0            # m: passo das saias (paredes verticais entre alturas diferentes)
const SKIRT_TUCK := 0.04          # a saia entra um pouco no chão vizinho: nenhuma fresta
const TOP_FLAT := 0.002           # m: diferença menor que isto não gera saia

var sx0 := PackedFloat64Array()
var sy0 := PackedFloat64Array()
var sx1 := PackedFloat64Array()
var sy1 := PackedFloat64Array()
var sh0 := PackedFloat64Array()
var sh1 := PackedFloat64Array()
var saxis := PackedInt32Array()   # 0 plana, 1 ao longo de x, 2 ao longo de y
var claimed := {}                 # índice da superfície -> prop que a substitui
var grid := {}                    # Vector2i -> Array de índices de superfícies
var base := 0.0
var world := Vector2(1, 1)
var outer_height := 0.0
var manifest := {}
var report := {}
var visible_mesh: ArrayMesh
var collision_body: StaticBody3D
var root: Node3D
var _tris := 0

# Constrói tudo sob `host`. `layer` é a camada de colisão que só a câmera consulta. Devolve um relatório (contagens e tempo).
func build(host: Node3D, terrain: Dictionary, art: Dictionary, layer: int, options := {}) -> Dictionary:
	var began := Time.get_ticks_usec()
	manifest = art
	base = float(terrain["base"]) / UNIT
	outer_height = float(art.get("outer", {}).get("height", base))
	_index(terrain["surfaces"])
	for p in art.get("props", []):
		if p.has("surface") and int(p["surface"]) >= 0 and int(p["surface"]) < saxis.size():
			claimed[int(p["surface"])] = p
	root = Node3D.new()
	root.name = "Region"
	host.add_child(root)
	_environment(bool(options.get("shadows", true)))
	_terrain(layer)
	_outer_plane()
	_props()
	_decor()
	_backdrop()
	report = {
		"surfaces": saxis.size(), "claimed": claimed.size(), "terrain_triangles": _tris,
		"collision_triangles": int(collision_body.get_child(0).shape.get_faces().size() / 3),
		"multimeshes": root.get_children().filter(func(n): return n is MultiMeshInstance3D).size(),
		"instances": _instances(), "nodes": _count(root), "build_ms": (Time.get_ticks_usec() - began) / 1000.0,
	}
	return report

func _count(node: Node) -> int:
	var n := 1
	for child in node.get_children():
		n += _count(child)
	return n

func _instances() -> int:
	var total := 0
	for node in root.get_children():
		if node is MultiMeshInstance3D:
			total += node.multimesh.instance_count
	return total

# --- Alturas: a mesma regra do Core (a mais alta das superfícies; a base onde nenhuma cobre) ---

func _index(surfaces: Array) -> void:
	for s in surfaces:
		sx0.append(float(s["x0"]) / UNIT)
		sy0.append(float(s["y0"]) / UNIT)
		sx1.append(float(s["x1"]) / UNIT)
		sy1.append(float(s["y1"]) / UNIT)
		sh0.append(float(s["h0"]) / UNIT)
		sh1.append(float(s["h1"]) / UNIT)
		saxis.append({"none": 0, "x": 1, "y": 2}[s["axis"]])
	var far := Vector2.ZERO
	for i in saxis.size():
		far = Vector2(maxf(far.x, sx1[i]), maxf(far.y, sy1[i]))
		for cx in range(int(sx0[i] / CELL), int(sx1[i] / CELL) + 1):
			for cy in range(int(sy0[i] / CELL), int(sy1[i] / CELL) + 1):
				var key := Vector2i(cx, cy)
				if not grid.has(key):
					grid[key] = []
				grid[key].append(i)
	world = far

func plane(i: int, x: float, y: float) -> float:
	match saxis[i]:
		1:
			return sh0[i] + (sh1[i] - sh0[i]) * (x - sx0[i]) / (sx1[i] - sx0[i])
		2:
			return sh0[i] + (sh1[i] - sh0[i]) * (y - sy0[i]) / (sy1[i] - sy0[i])
	return sh0[i]

# Altura do terreno em (x, y), em metros. Com `props` falso, ignora as superfícies de obstáculo (o chão sob árvores e pedras).
func height(x: float, y: float, props := true) -> float:
	var best := base
	var list: Array = grid.get(Vector2i(int(floorf(x / CELL)), int(floorf(y / CELL))), [])
	for i in list:
		if x >= sx0[i] - 1e-9 and x <= sx1[i] + 1e-9 and y >= sy0[i] - 1e-9 and y <= sy1[i] + 1e-9 and (props or not claimed.has(i)):
			best = maxf(best, plane(i, x, y))
	return best

# Para a vista: fora do mundo vale o planalto que cerca o vale.
func visual_height(x: float, y: float, props := true) -> float:
	if x < 0.0 or y < 0.0 or x > world.x or y > world.y:
		return outer_height
	return height(x, y, props)

func ground_min(cx: float, cy: float, hx: float, hy: float) -> float:
	var low := 1e9
	for dx in [-hx, 0.0, hx]:
		for dy in [-hy, 0.0, hy]:
			low = minf(low, height(cx + dx, cy + dy, false))
	return low

func _smooth_normal(x: float, y: float) -> Vector3:
	var gx := (visual_height(x + 1.0, y, false) - visual_height(x - 1.0, y, false)) / 2.0
	var gy := (visual_height(x, y + 1.0, false) - visual_height(x, y - 1.0, false)) / 2.0
	return Vector3(-clampf(gx, -1.2, 1.2), 1.0, -clampf(gy, -1.2, 1.2)).normalized()

# --- Ambiente: céu, luz, sombras e névoa leve ---

func _environment(shadows: bool) -> void:
	var sun := DirectionalLight3D.new()
	sun.name = "Sun"
	sun.rotation_degrees = Vector3(-46.0, -38.0, 0.0)
	sun.light_color = Color(1.0, 0.94, 0.82)
	sun.light_energy = 0.95
	sun.shadow_enabled = shadows
	sun.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_2_SPLITS
	sun.directional_shadow_max_distance = 48.0
	sun.shadow_bias = 0.06
	sun.shadow_normal_bias = 1.4
	sun.shadow_blur = 1.4
	root.add_child(sun)
	if shadows:
		RenderingServer.directional_shadow_atlas_set_size(2048, true)
	var sky_material := ProceduralSkyMaterial.new()
	sky_material.sky_top_color = Color(0.27, 0.50, 0.84)
	sky_material.sky_horizon_color = Color(0.74, 0.85, 0.93)
	sky_material.ground_horizon_color = Color(0.74, 0.85, 0.93)
	sky_material.ground_bottom_color = Color(0.40, 0.46, 0.46)
	sky_material.sky_curve = 0.18
	sky_material.sun_angle_max = 28.0
	var sky := Sky.new()
	sky.sky_material = sky_material
	sky.radiance_size = Sky.RADIANCE_SIZE_32
	var env := Environment.new()
	env.background_mode = Environment.BG_SKY
	env.sky = sky
	env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	env.ambient_light_energy = 0.5
	env.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	env.tonemap_exposure = 0.85
	env.fog_enabled = true
	env.fog_light_color = Color(0.72, 0.83, 0.92)
	env.fog_density = 0.0065
	env.fog_sky_affect = 0.25
	var holder := WorldEnvironment.new()
	holder.name = "Sky"
	holder.environment = env
	root.add_child(holder)

# --- Terreno: uma malha visível (sem as superfícies reivindicadas) e uma de colisão (só para a câmera, com tudo) ---

func _terrain(layer: int) -> void:
	var seen := PackedVector3Array()
	var seen_normals := PackedVector3Array()
	var seen_colors := PackedColorArray()
	var solid := PackedVector3Array()
	for i in saxis.size():
		_surface(i, claimed.has(i), _tint(i), seen, seen_normals, seen_colors, solid)
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = seen
	arrays[Mesh.ARRAY_NORMAL] = seen_normals
	arrays[Mesh.ARRAY_COLOR] = seen_colors
	visible_mesh = ArrayMesh.new()
	visible_mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	_tris = int(seen.size() / 3)
	var shown := MeshInstance3D.new()
	shown.name = "Ground"
	shown.mesh = visible_mesh
	shown.material_override = _ground_material()
	root.add_child(shown)
	collision_body = StaticBody3D.new()
	collision_body.name = "GroundCollision"
	collision_body.collision_layer = layer
	collision_body.collision_mask = 0
	var shape := ConcavePolygonShape3D.new()
	shape.backface_collision = true
	shape.set_faces(solid)
	var piece := CollisionShape3D.new()
	piece.shape = shape
	collision_body.add_child(piece)
	root.add_child(collision_body)

# Matiz por superfície: R = pedra, G = chão de floresta (o topo do penhasco). O manifesto diz quais são; sem ele, nenhuma.
func _tint(i: int) -> Color:
	if _listed("stone", i):
		return Color(1, 0, 0)
	if _listed("rim", i):
		return Color(0, 1, 0)
	return Color(0, 0, 0)

# O JSON entrega números como decimais: compara como inteiros.
func _listed(name: String, i: int) -> bool:
	for v in manifest.get(name, []):
		if int(v) == i:
			return true
	return false

func _surface(i: int, hidden: bool, tint: Color, seen: PackedVector3Array, seen_normals: PackedVector3Array, seen_colors: PackedColorArray, solid: PackedVector3Array) -> void:
	var corners := [Vector2(sx0[i], sy0[i]), Vector2(sx1[i], sy0[i]), Vector2(sx1[i], sy1[i]), Vector2(sx0[i], sy1[i])]
	var top: Array[Vector3] = []
	for c in corners:
		top.append(Vector3(c.x, plane(i, c.x, c.y), c.y))
	var own := (top[1] - top[0]).cross(top[3] - top[0]).normalized()
	if own.y < 0.0:
		own = -own
	for tri in [[0, 1, 2], [0, 2, 3]]:
		var a: Vector3 = top[tri[0]]
		var b: Vector3 = top[tri[1]]
		var c: Vector3 = top[tri[2]]
		_push(solid, a, b, c, Vector3.UP)
		if not hidden:
			_push_lit(seen, seen_normals, seen_colors, a, b, c, own, tint, true)
	# Saias: nas quatro bordas, onde o vizinho (sem contar os props) é mais baixo.
	for edge in 4:
		var p: Vector2 = corners[edge]
		var q: Vector2 = corners[(edge + 1) % 4]
		var outward := Vector2(q.y - p.y, -(q.x - p.x)).normalized()
		var steps := maxi(1, ceili(p.distance_to(q) / EDGE_STEP))
		for k in steps:
			var a2 := p.lerp(q, float(k) / steps)
			var b2 := p.lerp(q, float(k + 1) / steps)
			var ta := plane(i, a2.x, a2.y)
			var tb := plane(i, b2.x, b2.y)
			var na := visual_height(a2.x + outward.x * 0.03, a2.y + outward.y * 0.03, false)
			var nb := visual_height(b2.x + outward.x * 0.03, b2.y + outward.y * 0.03, false)
			if ta - na < TOP_FLAT and tb - nb < TOP_FLAT:
				continue
			var n3 := Vector3(outward.x, 0.0, outward.y)
			var ua := Vector3(a2.x, ta, a2.y)
			var ub := Vector3(b2.x, tb, b2.y)
			var da := Vector3(a2.x, minf(ta, na) - SKIRT_TUCK, a2.y)
			var db := Vector3(b2.x, minf(tb, nb) - SKIRT_TUCK, b2.y)
			_push(solid, ua, ub, db, n3)
			_push(solid, ua, db, da, n3)
			if not hidden:
				_push_lit(seen, seen_normals, seen_colors, ua, ub, db, n3, tint, false)
				_push_lit(seen, seen_normals, seen_colors, ua, db, da, n3, tint, false)

# Triângulo com a frente voltada para `facing` (o Godot desenha a face no sentido horário).
func _push(into: PackedVector3Array, a: Vector3, b: Vector3, c: Vector3, facing: Vector3) -> void:
	if (b - a).cross(c - a).dot(facing) > 0.0:
		var swap := b
		b = c
		c = swap
	into.append(a)
	into.append(b)
	into.append(c)

func _push_lit(into: PackedVector3Array, normals: PackedVector3Array, colors: PackedColorArray, a: Vector3, b: Vector3, c: Vector3, facing: Vector3, tint: Color, smooth: bool) -> void:
	_push(into, a, b, c, facing)
	# Topo: normal suavizada pela altura vizinha (sem facetas entre trechos); parede: a própria.
	for k in 3:
		var v: Vector3 = into[into.size() - 3 + k]
		normals.append(((facing + _smooth_normal(v.x, v.z)) * 0.5).normalized() if smooth else facing)
		colors.append(tint)

func _ground_material() -> ShaderMaterial:
	var shader := Shader.new()
	shader.code = """
shader_type spatial;
uniform sampler2D mask : filter_linear, repeat_disable;
uniform vec2 world_size = vec2(56.0, 56.0);
uniform vec3 grass_a = vec3(0.19, 0.37, 0.12);
uniform vec3 grass_b = vec3(0.32, 0.50, 0.17);
uniform vec3 dirt = vec3(0.45, 0.33, 0.19);
uniform vec3 plaza = vec3(0.52, 0.45, 0.32);
uniform vec3 stone = vec3(0.42, 0.42, 0.40);
uniform vec3 forest = vec3(0.10, 0.23, 0.09);
uniform vec3 cliff = vec3(0.38, 0.33, 0.28);
varying vec3 wpos;
varying vec3 wnor;
float h21(vec2 p) { p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
float vnoise(vec2 p) {
	vec2 i = floor(p); vec2 f = fract(p); f = f * f * (3.0 - 2.0 * f);
	return mix(mix(h21(i), h21(i + vec2(1.0, 0.0)), f.x), mix(h21(i + vec2(0.0, 1.0)), h21(i + vec2(1.0, 1.0)), f.x), f.y);
}
void vertex() { wpos = VERTEX; wnor = NORMAL; }
void fragment() {
	vec4 m = texture(mask, wpos.xz / world_size);
	float n1 = vnoise(wpos.xz * 0.30);
	float n2 = vnoise(wpos.xz * 1.60);
	float n3 = vnoise(wpos.xz * 6.50);
	vec3 col = mix(grass_a, grass_b, smoothstep(0.25, 0.75, n1));
	col *= 0.88 + 0.24 * n2;
	col = mix(col, forest * (0.85 + 0.3 * n2), COLOR.g);
	col = mix(col, stone * (0.82 + 0.3 * n2 + 0.1 * n3), COLOR.r);
	col = mix(col, plaza * (0.9 + 0.2 * n3), smoothstep(0.40, 0.70, m.g + (n2 - 0.5) * 0.30));
	col = mix(col, dirt * (0.90 + 0.18 * n3), smoothstep(0.38, 0.62, m.r + (n2 - 0.5) * 0.34));
	float steep = 1.0 - normalize(wnor).y;
	col = mix(col, cliff * (0.78 + 0.34 * n2 + 0.18 * n3), smoothstep(0.30, 0.55, steep));
	ALBEDO = col;
	ROUGHNESS = 0.96;
	SPECULAR = 0.08;
}
"""
	var material := ShaderMaterial.new()
	material.shader = shader
	material.set_shader_parameter("world_size", world)
	material.set_shader_parameter("mask", _mask())
	return material

# Máscara dos caminhos (R) e da clareira do acolhimento (G), 128 x 128 sobre o mundo, desenhada em código a partir do manifesto.
func _mask() -> ImageTexture:
	var size := 128
	var image := Image.create(size, size, false, Image.FORMAT_RG8)
	var cell := world / float(size)
	for path in manifest.get("paths", []):
		var points: Array = path["points"]
		var half: float = float(path.get("width", 2.4)) / 2.0
		for k in points.size() - 1:
			var a := Vector2(points[k][0], points[k][1])
			var b := Vector2(points[k + 1][0], points[k + 1][1])
			var count := maxi(1, ceili(a.distance_to(b) / 0.3))
			for step in count + 1:
				_stamp(image, a.lerp(b, float(step) / count), half + 0.5, half, cell, 0)
	var camp: Dictionary = manifest.get("camp", {})
	if not camp.is_empty():
		_stamp(image, Vector2(camp["x"], camp["y"]), float(camp["radius"]) + 1.5, float(camp["radius"]) - 0.5, cell, 1)
	return ImageTexture.create_from_image(image)

func _stamp(image: Image, at: Vector2, outer: float, inner: float, cell: Vector2, channel: int) -> void:
	var size := image.get_width()
	for px in range(maxi(0, int((at.x - outer) / cell.x)), mini(size, int((at.x + outer) / cell.x) + 2)):
		for py in range(maxi(0, int((at.y - outer) / cell.y)), mini(size, int((at.y + outer) / cell.y) + 2)):
			var d := Vector2((px + 0.5) * cell.x, (py + 0.5) * cell.y).distance_to(at)
			var v := 1.0 - smoothstep(inner, outer, d)
			if v > 0.0:
				var old := image.get_pixel(px, py)
				image.set_pixel(px, py, Color(maxf(old.r, v) if channel == 0 else old.r, maxf(old.g, v) if channel == 1 else old.g, 0.0))

# O planalto que cerca o vale, só visual, na altura do topo do penhasco (sem colisão: fica atrás dele).
func _outer_plane() -> void:
	var e: float = float(manifest.get("outer", {}).get("extent", 200.0))
	var h := outer_height
	if h == base:
		return
	var verts := PackedVector3Array()
	var normals := PackedVector3Array()
	var colors := PackedColorArray()
	for r in [[-e, -e, 0.0, world.y + e], [world.x, -e, world.x + e, world.y + e], [0.0, -e, world.x, 0.0], [0.0, world.y, world.x, world.y + e]]:
		var a := Vector3(r[0], h, r[1])
		var b := Vector3(r[2], h, r[1])
		var c := Vector3(r[2], h, r[3])
		var d := Vector3(r[0], h, r[3])
		for tri in [[a, b, c], [a, c, d]]:
			_push_lit(verts, normals, colors, tri[0], tri[1], tri[2], Vector3.UP, Color(0, 1, 0), false)
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = verts
	arrays[Mesh.ARRAY_NORMAL] = normals
	arrays[Mesh.ARRAY_COLOR] = colors
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	var shown := MeshInstance3D.new()
	shown.name = "Plateau"
	shown.mesh = mesh
	shown.material_override = _ground_material()
	shown.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	root.add_child(shown)

# --- Materiais e malhas primitivas dos props (tudo gerado em código) ---

func _paint() -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.vertex_color_use_as_albedo = true
	m.roughness = 1.0
	return m

func _flat(color: Color, emission := Color.BLACK, energy := 0.0) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = color
	m.roughness = 0.95
	if energy > 0.0:
		m.emission_enabled = true
		m.emission = emission
		m.emission_energy_multiplier = energy
	return m

func _cylinder(top: float, bottom: float, tall: float, sides: int, caps := true) -> CylinderMesh:
	var m := CylinderMesh.new()
	m.cap_top = caps
	m.cap_bottom = caps
	m.top_radius = top
	m.bottom_radius = bottom
	m.height = tall
	m.radial_segments = sides
	m.rings = 1
	return m

func _sphere(rings: int) -> SphereMesh:
	var m := SphereMesh.new()
	m.radius = 1.0
	m.height = 2.0
	m.radial_segments = rings + 3
	m.rings = rings
	return m

# Uma pedra de topo plano e lados irregulares: pegada na caixa [-1, 1]^2 (superelipse), y de -0,2 a 1. Escalada pela instância.
func _rock_mesh(variant: int) -> ArrayMesh:
	var tool := SurfaceTool.new()
	tool.begin(Mesh.PRIMITIVE_TRIANGLES)
	var levels := [[-0.2, 1.0], [0.0, 1.0], [0.55, 0.985], [0.92, 0.95], [1.0, 0.9]]
	var sides := 12
	var rings: Array = []
	for li in levels.size():
		var ring: Array[Vector3] = []
		for k in sides:
			var angle := TAU * k / sides
			var c := cos(angle)
			var s := sin(angle)
			var wobble := 1.0 + (0.07 if li > 0 and li < levels.size() - 1 else 0.0) * sin(float(k * 7 + li * 3 + variant * 11) * 1.7)
			var r: float = levels[li][1] * wobble
			ring.append(Vector3(signf(c) * sqrt(absf(c)) * r, levels[li][0], signf(s) * sqrt(absf(s)) * r))
		rings.append(ring)
	for li in levels.size() - 1:
		for k in sides:
			var k2 := (k + 1) % sides
			var a: Vector3 = rings[li][k]
			var b: Vector3 = rings[li][k2]
			var c2: Vector3 = rings[li + 1][k2]
			var d: Vector3 = rings[li + 1][k]
			var out := Vector3(a.x + b.x, 0.0, a.z + b.z)
			_tool_tri(tool, a, b, c2, out)
			_tool_tri(tool, a, c2, d, out)
	var cap: Array = rings[levels.size() - 1]
	for k in sides:
		_tool_tri(tool, Vector3(0.0, 1.0, 0.0), cap[k], cap[(k + 1) % sides], Vector3.UP)
	tool.generate_normals()
	return tool.commit()

func _tool_tri(tool: SurfaceTool, a: Vector3, b: Vector3, c: Vector3, facing: Vector3) -> void:
	if (b - a).cross(c - a).dot(facing) > 0.0:
		var swap := b
		b = c
		c = swap
	for v in [a, b, c]:
		tool.add_vertex(v)

func _blades() -> ArrayMesh:
	var tool := SurfaceTool.new()
	tool.begin(Mesh.PRIMITIVE_TRIANGLES)
	for k in 5:
		var angle := TAU * k / 5.0 + 0.4
		var lean := Vector3(cos(angle), 0.0, sin(angle)) * 0.07
		var side := Vector3(-sin(angle), 0.0, cos(angle)) * 0.045
		var tall := 0.34 + 0.07 * float(k % 3)
		for v in [-side, side, Vector3(0, tall, 0) + lean]:
			tool.add_vertex(v)
	tool.generate_normals()
	return tool.commit()

func _multi(label: String, mesh: Mesh, material: Material, transforms: Array[Transform3D], colors: Array[Color], shadows: bool) -> void:
	if transforms.is_empty():
		return
	var multi := MultiMesh.new()
	multi.transform_format = MultiMesh.TRANSFORM_3D
	multi.use_colors = true
	multi.mesh = mesh
	multi.instance_count = transforms.size()
	for i in transforms.size():
		multi.set_instance_transform(i, transforms[i])
		multi.set_instance_color(i, colors[i])
	var node := MultiMeshInstance3D.new()
	node.name = label
	node.multimesh = multi
	node.material_override = material
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if shadows else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	root.add_child(node)

# Transformação: escala (por eixo), giro em torno de y (graus) e um deslocamento em unidades do mundo, girado junto.
func _at(origin: Vector3, scale: Vector3, yaw_degrees := 0.0, offset := Vector3.ZERO) -> Transform3D:
	var turn := Basis(Vector3.UP, deg_to_rad(yaw_degrees))
	return Transform3D(turn.scaled(scale), origin + turn * offset)

func _t(list: Array) -> Array[Transform3D]:
	var out: Array[Transform3D] = []
	out.assign(list)
	return out

func _c(list: Array) -> Array[Color]:
	var out: Array[Color] = []
	out.assign(list)
	return out

# --- Props: árvores e pedras (em lote), acampamento (nós avulsos) ---

func _props() -> void:
	var trunks: Array[Transform3D] = []
	var trunk_colors: Array[Color] = []
	var cones: Array = [[], [], []]
	var cone_colors: Array = [[], [], []]
	var domes: Array[Transform3D] = []
	var dome_colors: Array[Color] = []
	var rocks: Array = [[], [], []]
	var rock_colors: Array = [[], [], []]
	var greens := {
		"pine": [Color(0.15, 0.37, 0.21), Color(0.19, 0.42, 0.23), Color(0.13, 0.32, 0.19)],
		"oak": [Color(0.30, 0.50, 0.17), Color(0.36, 0.56, 0.20), Color(0.25, 0.44, 0.16)],
		"birch": [Color(0.52, 0.68, 0.24), Color(0.58, 0.72, 0.28), Color(0.46, 0.62, 0.22)],
	}
	var grays := [Color(0.40, 0.38, 0.35), Color(0.45, 0.42, 0.38), Color(0.36, 0.35, 0.33)]
	var wood := _flat(Color(0.40, 0.29, 0.19))
	var stone := _flat(Color(0.52, 0.51, 0.48))
	for p in manifest.get("props", []):
		var cx: float = p["x"]
		var cy: float = p["y"]
		var kind: String = p["kind"]
		var v: int = int(p.get("variant", 0)) % 3
		var yaw: float = float(p.get("yaw", 0))
		var scale: float = float(p.get("scale", 1.0))
		var s: int = int(p["surface"])
		match kind:
			"pine", "oak", "birch":
				_tree(kind, Vector3(cx, ground_min(cx, cy, 0.3, 0.3) - 0.08, cy), scale, yaw, greens[kind][v], trunks, trunk_colors, cones, cone_colors, domes, dome_colors)
			"rock":
				var low := ground_min((sx0[s] + sx1[s]) / 2.0, (sy0[s] + sy1[s]) / 2.0, (sx1[s] - sx0[s]) / 2.0, (sy1[s] - sy0[s]) / 2.0)
				rocks[v].append(_at(Vector3(cx, low, cy), Vector3((sx1[s] - sx0[s]) / 2.0, sh0[s] - low, (sy1[s] - sy0[s]) / 2.0), yaw))
				rock_colors[v].append(grays[(v + int(cx * 3.0)) % 3])
			"campfire":
				_campfire(s, stone)
			"lantern":
				_lantern(s, wood)
			"sign":
				_sign(s, wood, yaw)
			"tent":
				_tent(s)
			"bench", "wall":
				_block(s, Color(0.46, 0.33, 0.21) if kind == "bench" else Color(0.55, 0.54, 0.50))
	# Árvores do planalto e pedras do topo do penhasco: só visuais, nas mesmas malhas.
	for t in manifest.get("rimTrees", []):
		var kind2: String = t[3]
		var gx: float = t[0]
		var gy: float = t[1]
		_tree(kind2, Vector3(gx, visual_height(gx, gy) - 0.1, gy), float(t[2]), fmod(gx * 37.0 + gy * 11.0, 360.0), greens[kind2][int(absf(gx + gy)) % 3], trunks, trunk_colors, cones, cone_colors, domes, dome_colors)
	for r in manifest.get("rimRocks", []):
		var rv: int = int(r[4]) % 3
		rocks[rv].append(_at(Vector3(r[0], visual_height(r[0], r[1]) - 0.05, r[1]), Vector3(float(r[2]) * 0.6, r[3], float(r[2]) * 0.6)))
		rock_colors[rv].append(grays[rv])
	var paint := _paint()
	_multi("Trunks", _cylinder(0.12, 0.2, 1.0, 6, false), paint, trunks, trunk_colors, true)
	for k in 3:
		_multi("Cone%d" % k, _cylinder(0.0, 1.0, 1.0, 8, false), paint, _t(cones[k]), _c(cone_colors[k]), true)
	_multi("Domes", _sphere(3), paint, domes, dome_colors, true)
	for k in 3:
		_multi("Rocks%d" % k, _rock_mesh(k + 1), paint, _t(rocks[k]), _c(rock_colors[k]), true)

func _tree(kind: String, at: Vector3, scale: float, yaw: float, leaf: Color, trunks: Array[Transform3D], trunk_colors: Array[Color], cones: Array, cone_colors: Array, domes: Array[Transform3D], dome_colors: Array[Color]) -> void:
	var bark := Color(0.85, 0.84, 0.78) if kind == "birch" else Color(0.36, 0.26, 0.17)
	match kind:
		"pine":
			trunks.append(_at(at, Vector3(1.0, 1.7, 1.0) * scale, yaw, Vector3(0, 0.85, 0) * scale))
			trunk_colors.append(bark)
			for k in 3:
				var radius: float = [1.45, 1.1, 0.75][k]
				var tall: float = [1.8, 1.6, 1.5][k]
				var rise: float = [1.0, 2.0, 2.95][k]
				cones[k].append(_at(at, Vector3(radius, tall, radius) * scale, yaw, Vector3(0, rise + tall / 2.0, 0) * scale))
				cone_colors[k].append(leaf.lightened(0.05 * k))
		"oak":
			trunks.append(_at(at, Vector3(1.3, 1.9, 1.3) * scale, yaw, Vector3(0, 0.95, 0) * scale))
			trunk_colors.append(bark)
			domes.append(_at(at, Vector3(1.55, 1.25, 1.55) * scale, yaw, Vector3(0, 2.3, 0) * scale))
			dome_colors.append(leaf)
			domes.append(_at(at, Vector3(1.0, 0.8, 1.0) * scale, yaw, Vector3(0.7, 2.9, 0.3) * scale))
			dome_colors.append(leaf.lightened(0.08))
		"birch":
			trunks.append(_at(at, Vector3(0.8, 2.3, 0.8) * scale, yaw, Vector3(0, 1.15, 0) * scale))
			trunk_colors.append(bark)
			domes.append(_at(at, Vector3(0.95, 1.5, 0.95) * scale, yaw, Vector3(0, 2.9, 0) * scale))
			dome_colors.append(leaf)

func _middle(s: int) -> Vector2:
	return Vector2((sx0[s] + sx1[s]) / 2.0, (sy0[s] + sy1[s]) / 2.0)

func _low(s: int) -> float:
	var c := _middle(s)
	return ground_min(c.x, c.y, (sx1[s] - sx0[s]) / 2.0, (sy1[s] - sy0[s]) / 2.0)

func _box(label: String, s: int, color: Color, top: float) -> void:
	var low := _low(s) - 0.05
	var c := _middle(s)
	var mesh := BoxMesh.new()
	mesh.size = Vector3(sx1[s] - sx0[s], top - low, sy1[s] - sy0[s])
	var node := MeshInstance3D.new()
	node.name = label
	node.mesh = mesh
	node.material_override = _flat(color)
	node.position = Vector3(c.x, (top + low) / 2.0, c.y)
	root.add_child(node)

func _block(s: int, color: Color) -> void:
	_box("Block", s, color, sh0[s])

# Fogueira: pedras em volta de brasas que brilham, chamas de luz quente e uma luz fraca (sem sombra).
func _campfire(s: int, stone: Material) -> void:
	var c := _middle(s)
	var low := _low(s) - 0.2
	var top := sh0[s]
	var hearth := MeshInstance3D.new()
	hearth.name = "Campfire"
	hearth.mesh = _cylinder(0.6, 0.66, top - low, 10)
	hearth.material_override = stone
	hearth.position = Vector3(c.x, (top + low) / 2.0, c.y)
	root.add_child(hearth)
	var embers := MeshInstance3D.new()
	embers.mesh = _cylinder(0.46, 0.46, 0.04, 10)
	embers.material_override = _flat(Color(0.25, 0.1, 0.05), Color(1.0, 0.35, 0.1), 2.2)
	embers.position = Vector3(c.x, top + 0.01, c.y)
	root.add_child(embers)
	for k in 2:
		var flame := MeshInstance3D.new()
		flame.mesh = _cylinder(0.0, 0.26 - 0.07 * k, 0.7 - 0.2 * k, 6)
		flame.material_override = _flat(Color(1.0, 0.6, 0.1), Color(1.0, 0.55, 0.12), 3.0)
		flame.position = Vector3(c.x, top + 0.38 - 0.1 * k, c.y)
		flame.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		root.add_child(flame)
	var glow := OmniLight3D.new()
	glow.light_color = Color(1.0, 0.62, 0.28)
	glow.light_energy = 1.3
	glow.omni_range = 7.0
	glow.position = Vector3(c.x, top + 0.9, c.y)
	root.add_child(glow)

func _lantern(s: int, wood: Material) -> void:
	var c := _middle(s)
	var low := _low(s)
	var top := sh0[s]
	var post := MeshInstance3D.new()
	post.name = "Lantern"
	post.mesh = _cylinder(0.07, 0.1, top - low, 6)
	post.material_override = wood
	post.position = Vector3(c.x, (top + low) / 2.0, c.y)
	root.add_child(post)
	var lamp := MeshInstance3D.new()
	lamp.mesh = _sphere(3)
	lamp.scale = Vector3(0.14, 0.17, 0.14)
	lamp.material_override = _flat(Color(1.0, 0.85, 0.5), Color(1.0, 0.78, 0.4), 2.4)
	lamp.position = Vector3(c.x, top - 0.12, c.y)
	lamp.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	root.add_child(lamp)

func _sign(s: int, wood: Material, yaw: float) -> void:
	var c := _middle(s)
	var low := _low(s)
	var post := MeshInstance3D.new()
	post.name = "Sign"
	post.mesh = _cylinder(0.05, 0.06, sh0[s] - low, 6)
	post.material_override = wood
	post.position = Vector3(c.x, (sh0[s] + low) / 2.0, c.y)
	root.add_child(post)
	var board := MeshInstance3D.new()
	var box := BoxMesh.new()
	box.size = Vector3(0.8, 0.34, 0.06)
	board.mesh = box
	board.material_override = _flat(Color(0.55, 0.40, 0.24))
	board.position = Vector3(c.x, sh0[s] - 0.3, c.y)
	board.rotation_degrees.y = yaw
	root.add_child(board)

# Barraca: um prisma triangular na pegada do obstáculo (o Core a trata como bloco de 1,6 m; o telhado sobe um pouco mais).
func _tent(s: int) -> void:
	var c := _middle(s)
	var low := _low(s)
	var prism := PrismMesh.new()
	prism.size = Vector3(sx1[s] - sx0[s], 1.9, sy1[s] - sy0[s])
	var tent := MeshInstance3D.new()
	tent.name = "Tent"
	tent.mesh = prism
	tent.material_override = _flat(Color(0.74, 0.62, 0.40))
	tent.position = Vector3(c.x, low + 0.93, c.y)
	root.add_child(tent)

# --- Decoração sem obstáculo (arbustos, grama, flores) e fundo (montanhas) ---

func _decor() -> void:
	var paint := _paint()
	var bushes: Array[Transform3D] = []
	var bush_colors: Array[Color] = []
	var shades := [Color(0.20, 0.40, 0.17), Color(0.26, 0.46, 0.18), Color(0.17, 0.35, 0.16)]
	for b in manifest.get("bushes", []):
		var s: float = b[2]
		bushes.append(_at(Vector3(b[0], height(b[0], b[1], false) + 0.12 * s, b[1]), Vector3(0.75, 0.55, 0.75) * s, fmod(float(b[0]) * 53.0, 360.0)))
		bush_colors.append(shades[int(b[3]) % 3])
	_multi("Bushes", _sphere(3), paint, bushes, bush_colors, true)
	var tufts: Array[Transform3D] = []
	var tuft_colors: Array[Color] = []
	for t in manifest.get("tufts", []):
		var s2: float = t[2]
		tufts.append(_at(Vector3(t[0], height(t[0], t[1], false) - 0.02, t[1]), Vector3(s2, s2, s2), float(t[3]) * 2.0))
		tuft_colors.append(Color(0.30, 0.52, 0.20).lerp(Color(0.52, 0.68, 0.28), fmod(float(t[0]) * 7.3 + float(t[1]) * 3.1, 1.0)))
	var blades := _paint()
	blades.cull_mode = BaseMaterial3D.CULL_DISABLED
	_multi("Grass", _blades(), blades, tufts, tuft_colors, false)
	var flowers: Array[Transform3D] = []
	var flower_colors: Array[Color] = []
	var palette := [Color(0.98, 0.86, 0.22), Color(0.96, 0.96, 0.92), Color(0.92, 0.46, 0.62), Color(0.45, 0.58, 0.95)]
	for f in manifest.get("flowers", []):
		flowers.append(_at(Vector3(f[0], height(f[0], f[1], false) + 0.2, f[1]), Vector3(0.07, 0.1, 0.07)))
		flower_colors.append(palette[int(f[2]) % 4])
	_multi("Flowers", _cylinder(0.0, 1.0, 1.0, 5, false), paint, flowers, flower_colors, false)

func _backdrop() -> void:
	var peaks: Array[Transform3D] = []
	var colors: Array[Color] = []
	for p in manifest.get("peaks", []):
		var radius: float = p[2]
		var tall: float = p[3]
		peaks.append(_at(Vector3(p[0], outer_height - 2.0 + tall / 2.0, p[1]), Vector3(radius, tall, radius), fmod(float(p[0]) * 29.0, 360.0)))
		colors.append(Color(0.36, 0.45, 0.45).lerp(Color(0.52, 0.58, 0.62), clampf((tall - 16.0) / 24.0, 0.0, 1.0)))
	_multi("Peaks", _cylinder(0.04, 1.0, 1.0, 7, false), _paint(), peaks, colors, false)
