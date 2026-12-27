extends "res://travel_autoplay.gd"
# Verificação do LOTE056 no cliente (minimapa). Os ticks são chamados aqui (main.manual), sem relógio, menos na medição final.
# Os cliques passam pelo viewport, como os de quem joga; quem aceita ou recusa o destino é o Core.
#
# --suite minimap (cenário padrão da região, 0.16.0; requer --saves): janela no canto e rastreador abaixo; ida e volta das
#   coordenadas e orientação pela câmera; imagem do relevo (idêntica em duas gerações e conferida contra as alturas do Core);
#   clique aceito e recusado em todos os zooms; NPC; nada atravessa o mapa; arraste, N, X, Esc, modal e resoluções; cliques
#   seguidos; viagem suspensa e F2; custos de geração, redesenho e memória. Com janela, compara o quadro com e sem o mapa;
#   --shots <pasta> grava imagens para conferência humana.

const MapRaster := preload("res://map_raster.gd")
const MapProjection := preload("res://map_projection.gd")

var map_extra := {}

func _extra() -> Dictionary:
	var base := super()
	base["minimap"] = map_extra
	return base

func _suite(suite: String) -> void:
	match suite:
		"minimap":
			await _minimap_suite()
		_:
			await super(suite)

func _minimap_suite() -> void:
	DisplayServer.window_set_flag(DisplayServer.WINDOW_FLAG_MOUSE_PASSTHROUGH, true)
	await _resize(SIZES[0])
	await _until(_idle)
	await _sync()
	await _frames(3)
	main.yaw = 0.0
	await _opening()
	await _projection_checks()
	_raster_checks()
	await _map_clicks()
	await _map_refusals()
	await _map_characters()
	await _nothing_passes()
	await _map_window()
	await _map_burst()
	await _map_sessions()
	await _map_costs()
	_expect(main.uncertain.is_empty() and main.bridge.ready(), "o Core ficou disponível até o fim")
	_expect(main.predictor.divergences == 0, "nenhuma divergência sem condução do Core: %d" % main.predictor.divergences)
	print("minimap: ", JSON.stringify(map_extra))

func _map() -> Node:
	return main.minimap

func _screen(local: Vector2) -> Vector2:
	return _map().view.global_position + local

func _on_map(spot: Vector2) -> Vector2:
	_map()._update_projection()
	return _map().projection.to_map(spot)

# Clica no mapa sobre `spot` (metros do Core), que precisa estar na vista.
func _click_map(spot: Vector2, button := MOUSE_BUTTON_LEFT) -> void:
	var at := _on_map(spot)
	_expect(Rect2(0, 0, _map().SIDE, _map().SIDE).grow(-2).has_point(at), "o ponto %s está no mapa: %s" % [spot, at])
	_click_screen(_screen(at), button)

func _map_order(spot: Vector2) -> void:
	await _settle_camera()
	_click_map(spot)
	await _answered()

func _level(level: int) -> void:
	_map().zoom_by(level - int(_map().level))
	await _frames(3)

func _tracker_clear(label: String) -> void:
	var tracker: Control = _layer().tracker
	_expect(not tracker.visible or not tracker.get_global_rect().intersects(_map().window.get_global_rect()),
		"%s: o mapa e o rastreador não se cobrem: %s x %s" % [label, _map().window.get_global_rect(), tracker.get_global_rect()])

# --- A janela ---

func _opening() -> void:
	print("minimap: abertura")
	var map := _map()
	_expect(main.travelling and map.window != null and map.window.visible and map.live, "no 0.16.0 o mapa começa à vista")
	_expect(main.windows.windows.get("minimap") == map.window and main.windows.pinned.has("minimap") and main.windows.front() != "minimap",
		"é uma janela da fundação que o Esc não fecha")
	var screen: Rect2 = main.get_viewport().get_visible_rect()
	var rect: Rect2 = map.window.get_global_rect()
	_expect(screen.encloses(rect) and absf(rect.end.x - (screen.size.x - 8.0)) < 1.5 and absf(rect.position.y - 8.0) < 1.5, "no canto superior direito: %s" % rect)
	_expect(map.level == 1 and map.orientation == "north" and not map.legend.visible and map.window.title_label.text == "Mapa · 24 m",
		"padrões de controls.json: %s %s %s" % [map.level, map.orientation, map.window.title_label.text])
	_expect(map.stats["builds"] == 1 and map.stats["draws"] > 0 and map.image != null, "uma imagem gerada e já desenhada: %s" % map.stats)
	_tracker_clear("na abertura")
	var places: Array = map.places()
	var kinds := {}
	for place in places:
		kinds[place["id"]] = place["kind"]
	_expect(kinds == {"ilda": "talk", "bento": "talk", "dalva": "trainer", "tessa": "merchant", "ilda-camp": "haven"}, "personagens e serviços do estado: %s" % kinds)
	_expect(map.shown_markers.size() == places.size() and not map.shown_labels.is_empty(), "no raio de 24 m todos aparecem, com nomes: %d marcadores, %d nomes" % [map.shown_markers.size(), map.shown_labels.size()])
	for i in map.shown_labels.size():
		for k in i:
			_expect(not map.shown_labels[i].intersects(map.shown_labels[k]), "nomes não se cobrem: %s %s" % [map.shown_labels[i], map.shown_labels[k]])
	map_extra["window"] = [rect.position.x, rect.position.y, rect.size.x, rect.size.y]
	map_extra["labels"] = map.shown_labels.size()
	await _shoot("minimap-1-abertura")
	await _hit(map.window.body.get_child(1).get_child(3))
	await _frames(3)
	_expect(map.legend.visible and map.window.get_global_rect() == rect and map.view.get_global_rect().encloses(map.legend.get_global_rect()),
		"a legenda abre sobre o mapa, sem mudar o tamanho da janela: %s" % map.legend.get_global_rect())
	await _shoot("minimap-2-legenda")
	await _hit(map.window.body.get_child(1).get_child(3))
	await _frames(3)
	_expect(not map.legend.visible, "e o mesmo botão a fecha")

# --- Coordenadas ---

func _projection_checks() -> void:
	print("minimap: coordenadas")
	var projection := MapProjection.new()
	projection.size = Vector2(192, 192)
	projection.center = Vector2(20.5, 33.25)
	var worst := 0.0
	for turn in [0.0, 0.7, PI / 2.0, PI, -2.1]:
		for scale in [2.0, 3.4, 4.0, 8.0]:
			projection.heading = turn
			projection.scale = scale
			for spot in [projection.center, Vector2(0, 0), Vector2(56, 56), Vector2(12.34, 41.0)]:
				var drawn := projection.to_map(spot)
				worst = maxf(worst, projection.to_world(drawn).distance_to(spot))
				worst = maxf(worst, (projection.transform() * spot).distance_to(drawn) / scale)
	_expect(worst < 0.001, "ida e volta e a transformação da imagem concordam: %.6f m" % worst)
	projection.heading = 0.0
	var mid := projection.to_map(projection.center)
	var east := projection.to_map(projection.center + Vector2(3, 0)) - mid
	var south := projection.to_map(projection.center + Vector2(0, 3)) - mid
	_expect(east.x > 0 and absf(east.y) < 0.001 and south.y > 0 and absf(south.x) < 0.001, "norte no topo: %s %s" % [east, south])

	await _journey_to(Vector2(12.0, 38.0), "para conferir a orientação")
	var map := _map()
	map.turn()
	_expect(map.orientation == "camera" and map.window.body.get_child(1).get_child(2).text == "Câmera", "orientação pela câmera")
	for turn in [0.0, 1.2, -2.4, PI]:
		main.yaw = turn
		await _frames(90)
		var right: Vector3 = main.camera.global_transform.basis.x
		var forward: Vector3 = -main.camera.global_transform.basis.z
		var aside: float = main.camera_report["turn"]   # a câmera pode desviar de um obstáculo; o mapa segue o giro do jogador
		var one := _on_map(map._hero_spot() + Vector2(right.x, right.z).normalized().rotated(aside) * 4.0) - _on_map(map._hero_spot())
		var two := _on_map(map._hero_spot() + Vector2(forward.x, forward.z).normalized().rotated(aside) * 4.0) - _on_map(map._hero_spot())
		_expect(one.x > 0 and absf(one.y) < 0.1 * one.x and two.y < 0 and absf(two.x) < 0.1 * -two.y,
			"giro %.1f: direita da câmera à direita e frente no topo: %s %s" % [turn, one, two])
	await _shoot("minimap-3-camera")
	map.turn()
	main.yaw = 0.0
	await _frames(60)

# --- A imagem ---

func _raster_checks() -> void:
	print("minimap: imagem")
	var map := _map()
	var world := Vector2i(int(main.state["world"]["width"]), int(main.state["world"]["height"]))
	var costs: Array[float] = []
	var first: Image = null
	for i in 5:
		var started := Time.get_ticks_usec()
		var built: Image = MapRaster.build(main.terrain, world, main.physics)
		costs.append((Time.get_ticks_usec() - started) / 1000.0)
		if first == null:
			first = built
		else:
			_expect(built.get_data() == first.get_data(), "a mesma entrada dá os mesmos bytes")
	_expect(first.get_data() == map.image.get_data() and first.get_size() == world * MapRaster.PER_METRE, "é a imagem desenhada, %s" % first.get_size())
	costs.sort()
	map_extra["build_ms"] = {"first": map.stats["build_ms"], "min": costs[0], "median": costs[2], "max": costs[4]}
	map_extra["image_bytes"] = first.get_data().size()
	map_extra["image_sha256"] = first.get_data().hex_encode().sha256_text()

	# As alturas da imagem contra a conta do preditor, que é a do Core, num ponto de cada 97.
	var grid := MapRaster.sample(main.terrain, world, main.physics)
	var wrong := 0
	var tested := 0
	var sharp := 0
	for at in range(0, grid["width"] * grid["height"], 97):
		var x: int = (at % int(grid["width"])) * MapRaster.CELL + MapRaster.CELL / 2
		var y: int = (at / int(grid["width"])) * MapRaster.CELL + MapRaster.CELL / 2
		var best := int(main.terrain["base"])
		for s in main.terrain["surfaces"]:
			if x >= int(s["x0"]) and x <= int(s["x1"]) and y >= int(s["y0"]) and y <= int(s["y1"]):
				best = maxi(best, int(s["h0"]) if s["axis"] == "none" else main.predictor._height_at(s, x if s["axis"] == "x" else y))
		tested += 1
		wrong += int(best != int(grid["heights"][at]))
	_expect(wrong == 0, "alturas iguais às do Core em %d pontos: %d diferentes" % [tested, wrong])
	for flag in grid["steep"]:
		sharp += int(flag)
	var steep_surfaces: int = main.terrain["surfaces"].filter(func(s: Dictionary) -> bool: return main.predictor.steep(s)).size()
	_expect((sharp > 0) == (steep_surfaces > 0), "rampas íngremes: %d superfícies, %d pixels" % [steep_surfaces, sharp])
	map_extra["steep"] = {"surfaces": steep_surfaces, "pixels": sharp}
	var pixel := func(spot: Vector2) -> Color: return first.get_pixel(int(spot.x * MapRaster.PER_METRE), int(spot.y * MapRaster.PER_METRE))
	var rock: Color = pixel.call(ROCK.get_center())
	var ground: Color = pixel.call(Vector2(12.0, 38.0))
	var rim := 0
	for step in 16:
		var across: Color = pixel.call(Vector2(ROCK.position.x - 0.6 + step * 0.125, ROCK.get_center().y))
		rim += int(across.to_html(false) == MapRaster.RIM.to_html(false))
	_expect(rock.to_html() != ground.to_html() and rim > 0, "a pedra se distingue do chão e tem borda: %s %s, %d" % [rock.to_html(false), ground.to_html(false), rim])
	_expect(map.entries.size() == map.LEGEND.size() + int(steep_surfaces > 0), "a legenda lista o que este terreno tem")
	_synthetic_terrain()

# Um terreno de 8 x 2 m com o que o vale não tem: rampa íngreme (hachurada), rampa suave sem borda, parede e o piso nu.
func _synthetic_terrain() -> void:
	var box := func(x0: int, x1: int, h0: int, h1: int, axis: String) -> Dictionary:
		return {"x0": x0 * 1_000_000, "x1": x1 * 1_000_000, "y0": 0, "y1": 2_000_000, "h0": h0, "h1": h1, "axis": axis}
	var made: Image = MapRaster.build({"base": -2_000_000, "surfaces": [box.call(0, 2, 0, 0, "none"), box.call(2, 3, 0, 500_000, "x"),
		box.call(3, 4, 500_000, 2_000_000, "x"), box.call(4, 5, 3_000_000, 3_000_000, "none"), box.call(6, 8, 0, 0, "none")]},
		Vector2i(8, 2), {"maxGradient": 1000, "stepUp": 300_000})
	var at := func(x: float) -> String: return made.get_pixel(int(x * MapRaster.PER_METRE), 4).to_html(false)
	var hatch := {}
	for row in made.get_height():
		hatch[made.get_pixel(int(3.5 * MapRaster.PER_METRE), row).to_html(false)] = true
	var rim := MapRaster.RIM.to_html(false)
	_expect(made.get_size() == Vector2i(32, 8), "um pixel a cada 25 cm: %s" % made.get_size())
	_expect(at.call(1.0) == MapRaster.LOW.to_html(false) and at.call(2.5) != rim and at.call(2.5) != at.call(1.0), "chão baixo e rampa suave sem borda: %s %s" % [at.call(1.0), at.call(2.5)])
	_expect(hatch.has(MapRaster.STEEP.to_html(false)) and hatch.size() >= 2, "a rampa íngreme é hachurada: %s" % [hatch.keys()])
	_expect(at.call(4.5) == MapRaster.WALL.to_html(false) and at.call(4.1) == rim and at.call(5.5) == MapRaster.PIT.to_html(false),
		"parede com borda e piso nu: %s %s %s" % [at.call(4.5), at.call(4.1), at.call(5.5)])

# --- Do clique ao Core ---

func _accepted(spot: Vector2, label: String) -> void:
	var sent := _count("move-to")
	var builds: int = _map().stats["builds"]
	await _map_order(spot)
	var miss := _goal().distance_to(spot)
	var allowed: float = 1.5 / _map().projection.scale + 0.05
	_expect(_count("move-to") == sent + 1 and _road() != null and miss <= allowed, "%s: destino a %.3f m do pedido (%.3f): %s" % [label, miss, allowed, main.rejections.slice(-1)])
	_expect(main.travel.marker != null and not main.travel.marked.is_empty() and _map().stats["builds"] == builds, "%s: marcado no mundo e no mapa" % label)
	if not map_extra.has("click_error_m"):
		map_extra["click_error_m"] = []
	map_extra["click_error_m"].append(snappedf(miss, 0.001))

func _map_clicks() -> void:
	print("minimap: cliques")
	var map := _map()
	for case in [[0, Vector2(15.0, 39.0), "raio 12 m"], [1, Vector2(18.0, 39.0), "raio 24 m"], [2, Vector2(12.0, 40.0), "região"]]:
		await _level(case[0])
		await _accepted(case[1], case[2])
		await _frames(3)
		if case[0] == 1:
			await _shoot("minimap-4-destino")
		await _arrive(case[2])
		_expect(_at(_hero()).distance_to(case[1]) < 1.0 and map.shown_markers.size() > 0, "%s: chegou a %.2f m" % [case[2], _at(_hero()).distance_to(case[1])])
	_expect(map.window.title_label.text == "Mapa · região", "o título diz o zoom: " + map.window.title_label.text)
	await _shoot("minimap-5-regiao")
	await _level(1)
	map.turn()
	main.yaw = 2.0
	await _frames(90)
	await _accepted(Vector2(16.0, 38.5), "orientação pela câmera, girada")
	await _arrive("girado")
	map.turn()
	main.yaw = 0.0
	await _frames(60)

	# Antes de o Core responder não há destino no mapa nem previsão.
	await _settle_camera()
	var body: Dictionary = main.predictor.body.duplicate()
	_click_map(Vector2(12.0, 38.0))
	_expect(main.travel.pending() and main.travel.marked.is_empty() and main.predictor.body == body, "o mapa não adianta nada")
	await _answered()
	await _arrive("de volta")

func _map_refusals() -> void:
	print("minimap: recusas")
	await _journey_to(Vector2(15.6, 34.4), "ao sul da pedra")
	await _level(0)
	await _map_order(ROCK.get_center())
	_refused_with(["NO_ROUTE", "DESTINATION_BLOCKED"], "clique em cima da pedra, no mapa")
	await _frames(3)
	var rejected: Dictionary = main.travel.rejected.duplicate()
	_expect(_road() == null and not rejected.is_empty() and rejected["reason"] in main.travel.REASONS.values()
		and Vector2(rejected["x"], rejected["y"]).distance_to(ROCK.get_center() * UNIT) < 0.4 * UNIT, "o X e o motivo estão no mapa: %s" % rejected)
	_expect(_map()._seen.has(rejected), "o desenho atual inclui a recusa")
	await _shoot("minimap-6-recusa")
	_expect(await _until(func() -> bool: return main.travel.rejected.is_empty(), 5000), "a recusa sai do mapa com o X")

	await _level(2)
	await _map_order(Vector2(50.0, 50.0))
	_refused_with(["OUT_OF_RANGE"], "destino a mais de 30 m, pelo mapa")
	var home := Vector2(15.6, 36.8)
	await _send(home)
	await _map_order(Vector2(50.0, 50.0))
	_expect(_goal().distance_to(home) < 0.01, "recusado, a viagem anterior continua: %s" % _goal())
	await _arrive("depois da recusa")

	# Fora do mundo não há pedido.
	await _journey_to(Vector2(12.0, 41.0), "perto da borda oeste")
	await _level(1)
	await _settle_camera()
	var sent := _count("move-to")
	var outside: int = _map().stats["outside"]
	_click_map(Vector2(-5.0, 40.0))
	await _settled_tick()
	_expect(_count("move-to") == sent and _map().stats["outside"] == outside + 1 and not main.travel.pending(), "fora do mundo o clique não pede nada")

func _marker(name: String) -> Dictionary:
	for marker: Dictionary in _map().shown_markers:
		if marker["name"] == name:
			return marker
	return {}

func _map_characters() -> void:
	print("minimap: personagens")
	await _journey_to(Vector2(12.0, 38.0), "longe dos personagens")
	await _level(1)
	await _settle_camera()
	var bento := _marker("Batedor Bento")
	_expect(not bento.is_empty(), "Bento está no mapa")
	if bento.is_empty():
		return
	var sent := _count("move-to")
	var npc: int = _map().stats["npc"]
	_slide(_screen(bento["at"]), _screen(bento["at"]), 0)
	_expect(_map().view.tooltip_text == "Batedor Bento — conversa e missões", "a dica diz quem é: " + _map().view.tooltip_text)
	_click_screen(_screen(bento["at"]))
	await _settled_tick()
	_expect(_count("move-to") == sent and _map().stats["npc"] == npc + 1 and _said("chegue perto"), "clicar num personagem não manda andar")
	var haven := _marker("Acampamento da Ilda")
	_click_screen(_screen(haven["at"]))
	await _answered()
	_expect(_count("move-to") == sent + 1 and _road() != null, "o ponto seguro é um lugar: anda até ele %s" % main.rejections.slice(-1))
	await _key_once(KEY_X)
	_expect(_road() == null, "X cancela a viagem pedida no mapa")

# --- O que o mapa não deixa passar ---

func _wheel(at: Vector2) -> void:
	for button in [MOUSE_BUTTON_WHEEL_UP, MOUSE_BUTTON_WHEEL_DOWN]:
		_pointer(at, button)
		_pointer(at, button, false)

func _nothing_passes() -> void:
	print("minimap: nada atravessa")
	await _journey_to(Vector2(12.0, 41.0), "no acampamento")
	await _settle_camera()
	var map := _map()
	await _level(1)
	var mark := _world_mark()
	var centre := _screen(Vector2(96, 96))
	_click_screen(centre, MOUSE_BUTTON_WHEEL_UP)
	_expect(map.level == 0, "roda para cima aproxima o mapa")
	_click_screen(centre, MOUSE_BUTTON_WHEEL_UP)
	_expect(map.level == 0, "e para no menor raio")
	for i in 3:
		_click_screen(centre, MOUSE_BUTTON_WHEEL_DOWN)
	_expect(map.level == 2, "roda para baixo afasta até a região")
	await _level(1)
	var row: Node = map.window.body.get_child(1)
	await _hit(row.get_child(3))
	await _frames(3)
	for part: Control in [map.window.title_label, row.get_child(2), map.legend]:
		_wheel(part.get_global_rect().get_center())
	_wheel(map.window.global_position + Vector2(4, map.window.size.y - 4))   # a moldura
	_expect(map.level == 1, "a roda sobre a legenda, o título e a moldura não muda o zoom do mapa")
	_click_screen(map.legend.get_global_rect().get_center())
	_expect(not map.legend.visible, "um clique na legenda a fecha")
	_click_screen(_bar_of(map.window))
	# Com um botão preso no mapa, um clique dado fora dele não vira destino.
	_pointer(centre, MOUSE_BUTTON_RIGHT)
	_click_screen(Vector2(map.window.global_position.x - 60, 200))
	_pointer(centre, MOUSE_BUTTON_RIGHT, false)
	_pointer(centre, MOUSE_BUTTON_RIGHT)
	_slide(centre, centre + Vector2(40, 0), MOUSE_BUTTON_MASK_RIGHT)
	_pointer(centre + Vector2(40, 0), MOUSE_BUTTON_RIGHT, false)
	await _settled_tick()
	_expect(_world_mark() == mark, "roda, botão direito e cliques na janela não chegam ao mundo: %s" % _world_mark())

	await _hit(row.get_child(0))
	_expect(map.level == 2 and row.get_child(0).disabled, "o botão − afasta")
	await _hit(row.get_child(1))
	_expect(map.level == 1, "o botão + aproxima")
	await _hit(row.get_child(2))
	_expect(map.orientation == "camera", "o botão de orientação troca")
	await _hit(row.get_child(2))
	await _settled_tick()
	_expect(map.orientation == "north" and _world_mark() == mark, "os botões não pedem nada ao mundo")

	# Um giro começado no mundo passa pelo mapa e termina em cima dele.
	var outside := Vector2(map.window.global_position.x - 60, 200)
	_pointer(outside, MOUSE_BUTTON_RIGHT)
	_slide(outside, outside + Vector2(20, 0), MOUSE_BUTTON_MASK_RIGHT)
	var turned: float = main.yaw
	_slide(centre, centre + Vector2(30, 0), MOUSE_BUTTON_MASK_RIGHT)
	_expect(main.rotating and turned != 0.0 and main.yaw != turned, "o giro continua sobre o mapa: %.3f %.3f" % [turned, main.yaw])
	_pointer(centre, MOUSE_BUTTON_RIGHT, false)
	_expect(not main.rotating, "soltar sobre o mapa encerra o giro")
	var still: float = main.yaw
	_slide(centre, centre + Vector2(30, 0), 0)
	_expect(main.yaw == still, "depois de solto o mouse não gira")
	main.yaw = 0.0

	# Com a câmera no botão esquerdo, o direito também escolhe no mapa, como no chão.
	var camera: Dictionary = main.controls["camera"]
	await _settle_camera()
	var sent := _count("move-to")
	camera["rotate_button"] = "left"
	_click_map(Vector2(15.0, 39.0), MOUSE_BUTTON_RIGHT)
	await _answered()
	_expect(_count("move-to") == sent + 1 and _road() != null and not main.rotating, "direito no mapa anda quando o esquerdo gira")
	camera["rotate_button"] = "right"
	await _arrive("pelo botão direito no mapa")

	var movement: Dictionary = main.controls["movement"]
	movement["click_to_move"] = false
	sent = _count("move-to")
	await _settle_camera()
	_click_map(Vector2(12.0, 38.0))
	await _settled_tick()
	_expect(_count("move-to") == sent and not main.travel.pending(), "com click_to_move desligado o mapa também não anda")
	movement["click_to_move"] = true

# --- A janela entre as outras ---

func _map_window() -> void:
	print("minimap: janela")
	var map := _map()
	var panel: Control = main.inventory_panel
	var window: Control = map.window
	var home := window.global_position
	var mark := _world_mark()
	await _drag(window, Vector2(-420, 120))
	await _settled_tick()
	_expect(window.global_position.distance_to(home + Vector2(-420, 120)) < 1.5 and _world_mark() == mark, "arrasta pelo título sem pedir nada: %s" % window.global_position)
	await _frames(3)
	_expect(_layer().tracker.position.y < 20.0, "fora do canto, o rastreador volta ao topo: %s" % _layer().tracker.position)
	var from := _screen(Vector2(96, 96))
	_pointer(from)
	_slide(from, from + Vector2(-200, 100))
	_pointer(from + Vector2(-200, 100), MOUSE_BUTTON_LEFT, false)
	await _answered()
	_expect(window.global_position.distance_to(home + Vector2(-420, 120)) < 1.5 and not main.rotating, "arrastar sobre o mapa não move a janela nem o mundo")
	await _key_once(KEY_X)
	for corner: Vector2 in [Vector2(-5000, -5000), Vector2(5000, 5000)]:
		await _drag(window, corner)
		_contained("mapa arrastado para %s" % corner)
	await _hit(window.reset_button)
	await _frames(3)
	_expect(window.global_position == home, "restaurar volta ao canto")

	await _key_once(KEY_N)
	_expect(not window.visible and not map.shown and _said("Mapa escondido: N mostra"), "N esconde")
	_expect(_layer().tracker.position.y < 20.0, "escondido, o rastreador sobe")
	await _key_once(KEY_N)
	_expect(window.visible and window.global_position == home, "N mostra no mesmo lugar")
	await _hit(window.close_button)
	await _frames(2)
	_expect(not window.visible and not map.shown, "o X esconde")
	await _key_once(KEY_N)
	_expect(window.visible, "e N traz de volta")
	_tracker_clear("reaberto")

	_expect(main.windows.front() == "" and not main.windows.close_front() and window.visible, "sozinho, o mapa não é do Esc")
	await _key_once(KEY_I)
	_expect(panel.visible and main.windows.front() == "inventory", "o inventário abre por cima")
	_expect(panel.get_index() > window.get_index() and panel.get_global_rect().intersects(window.get_global_rect()), "e cobre o mapa")
	var sent := _count("move-to")
	_click_screen(panel.get_global_rect().intersection(window.get_global_rect()).get_center())
	await _settled_tick()
	_expect(_count("move-to") == sent and not main.travel.pending(), "o clique na sobreposição é da janela da frente")
	await _key_once(KEY_N)
	await _key_once(KEY_N)   # reaberto: agora é o mapa a janela mexida por último
	_expect(window.visible and window.get_index() > panel.get_index(), "o mapa reaberto fica por cima")
	await _key_once(KEY_ESCAPE)
	_expect(not panel.visible and window.visible, "Esc fecha o inventário e deixa o mapa, mesmo tocado por último")
	await _key_once(KEY_J)
	await _key_once(KEY_ESCAPE)
	_expect(not _layer().journal.visible and window.visible, "Esc fecha o diário")

	await _key_once(KEY_R)
	_expect(main.restart_pending, "confirmação aberta")
	sent = _count("move-to")
	_click_screen(_screen(Vector2(96, 96)))
	_wheel(_screen(Vector2(96, 96)))
	await _key_once(KEY_N)
	_expect(_count("move-to") == sent and window.visible and map.level == 1, "atrás da confirmação o mapa não responde")
	await _key_once(KEY_ESCAPE)

	for size: Vector2i in SIZES + [Vector2i(640, 360)]:
		await _resize(size)
		await _frames(3)
		_contained("mapa em %s" % size)
		_expect(main.get_viewport().get_visible_rect().encloses(window._header.get_global_rect()), "título ao alcance em %s" % size)
		if size == SIZES[-1]:
			_tracker_clear("800x600")
			await _shoot("minimap-7-800x600")
	await _resize(SIZES[0])
	main.get_tree().root.content_scale_factor = 1.25
	await _frames(4)
	_contained("interface em 125 %")
	main.get_tree().root.content_scale_factor = 1.0
	await _frames(4)
	_expect(window.global_position == home, "a tela voltou, o mapa também: %s" % window.global_position)

func _map_burst() -> void:
	print("minimap: cliques seguidos")
	await _journey_to(Vector2(12.0, 38.0), "antes da rajada")
	await _ticks(main.travel.spacing)
	await _settle_camera()
	var one := Vector2(15.0, 39.0)
	var two := Vector2(12.0, 40.5)
	var sent := _count("move-to")
	for i in 20:
		_click_map(one if i % 2 == 0 else two)
	await _ticks(main.travel.spacing * 3)
	await _sync_walk()
	_expect(_count("move-to") - sent == 2 and _goal().distance_to(two) < 0.2, "vinte cliques viram dois pedidos, vale o último: %d %s" % [_count("move-to") - sent, _goal()])
	map_extra["burst_20_clicks_requests"] = _count("move-to") - sent
	await _key_once(KEY_X)

# --- Viagem suspensa e sessão nova ---

func _map_sessions() -> void:
	print("minimap: sessões")
	var map := _map()
	await _journey_to(Vector2(19.0, 39.0), "longe de onde se vai")
	await _send(Vector2(12.0, 38.0))
	await _ticks(20)
	await _sync_walk()
	main.last_error = ""
	_tap(KEY_F5, true)
	await _ticks(2)
	await _sync_walk()
	_expect(main.last_error.is_empty(), "salvo em viagem: " + main.last_error)
	await _arrive("primeira ida")
	_tap(KEY_F9)
	await _frames(2)
	await _sync()
	await _frames(3)
	_expect(not main.travel.marked.is_empty() and bool(main.travel.marked["held"]) and map._seen.has(main.travel.marked), "carregado, o mapa mostra o destino suspenso: %s" % main.travel.marked)
	await _shoot("minimap-8-suspensa")
	await _key_once(KEY_Y)
	await _sync_walk()
	await _arrive("retomada")

	await _level(0)
	map.turn()
	map.legend.visible = true
	var bytes: PackedByteArray = map.image.get_data()
	var builds: int = map.stats["builds"]
	_tap(KEY_F2)
	await _until(func() -> bool: return main.quest_layer != null and map.live and _idle())
	await _sync()
	await _frames(3)
	_expect(map.window.visible and map.level == 0 and map.orientation == "camera" and map.legend.visible, "F2: as preferências ficam na sessão do jogo")
	_expect(map.stats["builds"] == builds and map.image.get_data() == bytes and main.windows.windows.keys().count("minimap") == 1,
		"mesmo terreno, mesma imagem e uma só janela")
	_expect(main.travel.marked.is_empty() and map.places().size() == 5, "sessão nova, sem destino e com os mesmos personagens")
	map.turn()
	map.legend.visible = false
	await _level(1)

# --- Custos ---

func _average(total: float, count: int) -> float:
	return snappedf(total / maxi(1, count), 0.001)

func _frame_costs(label: String) -> void:
	var viewport: RID = main.get_viewport().get_viewport_rid()
	RenderingServer.viewport_set_measure_render_time(viewport, true)
	var results := {}
	for round in 3:
		for with_map in [true, false]:
			if _map().shown != with_map:
				_map().toggle()
			await _frames(30)
			var key := "with" if with_map else "without"
			if not results.has(key):
				results[key] = {"frame_ms": [], "render_cpu_ms": [], "render_gpu_ms": [], "draw_calls": 0, "video_mb": 0.0}
			for i in 120:
				var started := Time.get_ticks_usec()
				await _frames(1)
				results[key]["frame_ms"].append((Time.get_ticks_usec() - started) / 1000.0)
				results[key]["render_cpu_ms"].append(RenderingServer.viewport_get_measured_render_time_cpu(viewport))
				results[key]["render_gpu_ms"].append(RenderingServer.viewport_get_measured_render_time_gpu(viewport))
			results[key]["draw_calls"] = int(Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME))
			results[key]["video_mb"] = snappedf(Performance.get_monitor(Performance.RENDER_VIDEO_MEM_USED) / 1048576.0, 0.01)
	if not _map().shown:
		_map().toggle()
	for key in results:
		for measure in ["frame_ms", "render_cpu_ms", "render_gpu_ms"]:
			var values: Array = results[key][measure]
			values.sort()
			results[key][measure] = {"median": snappedf(values[values.size() / 2], 0.001), "p95": snappedf(values[int(values.size() * 0.95)], 0.001)}
	map_extra[label] = results

func _map_costs() -> void:
	print("minimap: custos")
	var map := _map()
	await _journey_to(Vector2(12.0, 38.0), "antes da medição")
	await _frames(120)
	var draws: int = map.stats["draws"]
	await _frames(120)
	_expect(map.stats["draws"] == draws, "parado, o mapa não se redesenha: %d em 120 quadros" % (map.stats["draws"] - draws))

	draws = map.stats["draws"]
	var spent: float = map.stats["draw_ms"]
	map.stats["draw_ms_max"] = 0.0
	var frames := Engine.get_process_frames()
	var asked: Dictionary = main.asked.duplicate()
	var began := Time.get_ticks_msec()
	main.manual = false
	for spot in [Vector2(15.6, 34.4), Vector2(12.0, 38.0)]:
		main.travel.go(Vector3(spot.x, 0.0, spot.y))
		_expect(await _until(func() -> bool: return _road() != null and _goal().distance_to(spot) < 0.01, 10000), "relógio real: viajando para %s" % spot)
		_expect(await _until(func() -> bool: return _road() == null, 30000), "relógio real: chegou a %s" % spot)
	var seconds := (Time.get_ticks_msec() - began) / 1000.0
	main.manual = true
	await _sync()
	draws = map.stats["draws"] - draws
	map_extra["travelling"] = {"seconds": snappedf(seconds, 0.1), "frames": Engine.get_process_frames() - frames, "redraws": draws,
		"draw_ms_average": _average(map.stats["draw_ms"] - spent, draws), "draw_ms_max": snappedf(map.stats["draw_ms_max"], 0.001)}
	_expect(draws > 0 and int(main.asked.get("move-to", 0)) == int(asked.get("move-to", 0)) + 2, "o mapa acompanha a viagem e não pede nada ao Core")

	var before := Performance.get_monitor(Performance.MEMORY_STATIC)
	var copies: Array = []
	for i in 8:
		copies.append(MapRaster.build(main.terrain, Vector2i(int(main.state["world"]["width"]), int(main.state["world"]["height"])), main.physics))
	map_extra["static_bytes_per_image"] = int((Performance.get_monitor(Performance.MEMORY_STATIC) - before) / copies.size())
	copies.clear()
	map_extra["stats"] = map.stats
	map_extra["display"] = DisplayServer.get_name()

	if DisplayServer.get_name() != "headless":
		var limit := Engine.max_fps
		var sync := DisplayServer.window_get_vsync_mode()
		DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
		Engine.max_fps = 0
		await _frame_costs("window_idle")
		main.manual = false
		main.travel.go(Vector3(15.6, 0.0, 29.4))
		await _frame_costs("window_travelling")
		main.manual = true
		Engine.max_fps = limit
		DisplayServer.window_set_vsync_mode(sync)
		await _sync()
