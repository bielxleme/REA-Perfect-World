extends RefCounted
# A imagem do relevo (LOTE056, EXPERIMENTAL), gerada só a partir do terreno e da física que o Core entregou, com inteiros: o
# mesmo estado dá sempre os mesmos bytes. Mostra alturas, não "onde se pode andar": quem decide se há caminho é o Core, com o
# raio do corpo, os personagens e a busca dele. Os caminhos do tema não entram aqui (são enfeite, desenhados por cima).

const UNIT := 1_000_000
const PER_METRE := 4                      # pixels por metro
const CELL := 250_000                     # µm por pixel
const WALL_HEIGHT := 2_500_000            # µm: a partir daqui é parede, como na cena 3D
const SHADE_TOP := 2_000_000              # µm: onde o degradê do chão acaba
const PIT := Color(0.05, 0.06, 0.09)      # nenhuma superfície: o piso do mundo
const LOW := Color(0.22, 0.29, 0.22)
const HIGH := Color(0.66, 0.58, 0.40)
const WALL := Color(0.46, 0.50, 0.64)
const STEEP := Color(0.64, 0.32, 0.27)    # rampa que o Core trata como parede: cor e hachura
const RIM := Color(0.07, 0.08, 0.10)      # borda de um degrau mais alto que o passo do corpo

# Alturas (µm) e marca de rampa íngreme de cada pixel, linha a linha. O ponto medido é o centro do pixel.
static func sample(terrain: Dictionary, world: Vector2i, physics: Dictionary) -> Dictionary:
	var wide := world.x * PER_METRE
	var tall := world.y * PER_METRE
	var heights := PackedInt32Array()
	heights.resize(wide * tall)
	heights.fill(int(terrain["base"]))
	var steep := PackedByteArray()
	steep.resize(wide * tall)
	for s: Dictionary in terrain["surfaces"]:
		var axis: String = s["axis"]
		var x0 := int(s["x0"])
		var x1 := int(s["x1"])
		var y0 := int(s["y0"])
		var y1 := int(s["y1"])
		var h0 := int(s["h0"])
		var rise := int(s["h1"]) - h0
		var length := (x1 - x0) if axis == "x" else (y1 - y0)
		var sharp := 1 if axis != "none" and absi(rise) * 1000 > int(physics["maxGradient"]) * length else 0
		var from_x := maxi(0, _first(x0))
		var to_x := mini(wide - 1, _last(x1))
		for row in range(maxi(0, _first(y0)), mini(tall - 1, _last(y1)) + 1):
			var z := h0
			if axis == "y":
				z = h0 + _floor_div(rise * (row * CELL + CELL / 2 - y0), length)
			for column in range(from_x, to_x + 1):
				if axis == "x":
					z = h0 + _floor_div(rise * (column * CELL + CELL / 2 - x0), length)
				var at := row * wide + column
				if z > heights[at]:
					heights[at] = z
					steep[at] = sharp
	return {"width": wide, "height": tall, "heights": heights, "steep": steep}

static func build(terrain: Dictionary, world: Vector2i, physics: Dictionary) -> Image:
	var grid := sample(terrain, world, physics)
	var wide: int = grid["width"]
	var tall: int = grid["height"]
	var heights: PackedInt32Array = grid["heights"]
	var steep: PackedByteArray = grid["steep"]
	var base := int(terrain["base"])
	var step := int(physics["stepUp"])
	var bytes := PackedByteArray()
	bytes.resize(wide * tall * 3)
	for row in tall:
		for column in wide:
			var at := row * wide + column
			var z := heights[at]
			var color := PIT
			if z > base:
				if steep[at] == 1:
					color = STEEP.darkened(0.45) if (column + row) % 4 < 2 else STEEP
				elif z >= WALL_HEIGHT:
					color = WALL
				else:
					color = LOW.lerp(HIGH, clampf(float(z) / SHADE_TOP, 0.0, 1.0))
			# Na rampa íngreme a hachura já diz que não se sobe: a borda a cobriria inteira (cada pixel dela é um degrau).
			if steep[at] == 0 and ((column > 0 and z - heights[at - 1] > step) or (column < wide - 1 and z - heights[at + 1] > step) \
					or (row > 0 and z - heights[at - wide] > step) or (row < tall - 1 and z - heights[at + wide] > step)):
				color = RIM
			bytes[at * 3] = color.r8
			bytes[at * 3 + 1] = color.g8
			bytes[at * 3 + 2] = color.b8
	return Image.create_from_data(wide, tall, false, Image.FORMAT_RGB8, bytes)

# Primeiro e último pixel cujo centro está em [low, high].
static func _first(low: int) -> int:
	return -_floor_div(CELL / 2 - low, CELL)

static func _last(high: int) -> int:
	return _floor_div(high - CELL / 2, CELL)

static func _floor_div(a: int, b: int) -> int:
	@warning_ignore("integer_division")
	var q := a / b
	if a % b != 0 and a < 0:
		q -= 1
	return q
