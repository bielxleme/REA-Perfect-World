extends "res://minimap_autoplay.gd"
# Verificação do LOTE057 no cliente (mapa regional). Os ticks são chamados aqui (main.manual), sem relógio, menos na medição final.
# Os cliques e arrastes passam pelo viewport, como os de quem joga; quem aceita ou recusa o destino é o Core.
#
# --suite region-map (cenário padrão da região, 0.16.0; requer --saves): abrir e fechar por M, pelo minimapa, pelo X e pelo Esc;
#   textura compartilhada; zoom no cursor, limites da vista e centralização; arrastar nunca pede destino; clique aceito e recusado
#   em todos os zooms; personagens, ponto seguro e lista (distância em linha reta); filtros e legenda, separados dos do minimapa;
#   M na loja; prioridade entre janelas, diário e confirmação; nada atravessa; resoluções; viagem suspensa e F2; custos.
#   Com janela, compara as chamadas de desenho com e sem o mapa; --shots <pasta> grava imagens para conferência humana.

var region_extra := {}

func _extra() -> Dictionary:
	var base := super()
	base["region_map"] = region_extra
	return base

func _suite(suite: String) -> void:
	match suite:
		"region-map":
			await _region_suite()
		_:
			await super(suite)

func _region_suite() -> void:
	DisplayServer.window_set_flag(DisplayServer.WINDOW_FLAG_MOUSE_PASSTHROUGH, true)
	await _resize(SIZES[0])
	await _until(_idle)
	await _sync()
	await _frames(3)
	main.yaw = 0.0
	await _big_opening()
	await _big_view()
	await _big_drags()
	await _big_clicks()
	await _big_places()
	await _big_filters()
	await _big_nothing_passes()
	await _big_priority()
	await _big_shop_key()
	await _big_sizes()
	await _big_sessions()
	await _big_costs()
	_expect(main.uncertain.is_empty() and main.bridge.ready(), "o Core ficou disponível até o fim")
	_expect(main.predictor.divergences == 0, "nenhuma divergência sem condução do Core: %d" % main.predictor.divergences)
	print("region-map: ", JSON.stringify(region_extra))

# --- Apoio ---

func _big() -> Node:
	return main.region_map

func _big_open() -> bool:
	return _big().window != null and _big().window.visible

func _show_big() -> void:
	if not _big_open():
		await _key_once(KEY_M)
	await _frames(3)

func _close_big() -> void:
	if _big_open():
		await _key_once(KEY_M)

# Ponto do mapa regional (px) para um ponto do Core (metros), e o mesmo na tela.
func _px(spot: Vector2) -> Vector2:
	_big()._update_projection()
	return _big().projection.to_map(spot)

func _at_px(local: Vector2) -> Vector2:
	return _big().view.global_position + local

func _click_big(spot: Vector2, button := MOUSE_BUTTON_LEFT) -> void:
	var local := _px(spot)
	_expect(Rect2(Vector2.ZERO, _big().view.extent).grow(-2).has_point(local), "o ponto %s está na vista: %s" % [spot, local])
	_click_screen(_at_px(local), button)

func _zoom(level: int) -> void:
	_big().zoom_by(level - int(_big().level))
	await _frames(3)

# Pressiona em `local`, passa pelos pontos (relativos ao primeiro) e solta no último.
func _pull(local: Vector2, path: Array, button := MOUSE_BUTTON_LEFT, mask := MOUSE_BUTTON_MASK_LEFT) -> void:
	var from := _at_px(local)
	var last := from
	_pointer(from, button)
	for offset: Vector2 in path:
		_slide(last, from + offset, mask)
		last = from + offset
	_pointer(last, button, false)

func _quiet(sent: int, label: String) -> void:
	await _settled_tick()
	_expect(_count("move-to") == sent and not main.travel.pending(), "%s: nenhum pedido (%d a mais)" % [label, _count("move-to") - sent])

func _title_fits(window: Control, label: String) -> void:
	var title: Label = window.title_label
	var wide := title.get_theme_font("font").get_string_size(title.text, HORIZONTAL_ALIGNMENT_LEFT, -1, title.get_theme_font_size("font_size")).x
	_expect(wide <= title.size.x + 0.5, "%s: o título cabe inteiro (%.0f em %.0f px): %s" % [label, wide, title.size.x, title.text])

func _row_of(id: String) -> Button:
	return _big().rows[id]["button"]

func _kinds(markers: Array) -> Array:
	var list: Array = markers.map(func(m: Dictionary) -> String: return m["id"])
	list.sort()
	return list

func _choose(control: Control) -> void:
	var scroll: ScrollContainer = _big().window.body.get_child(0).get_child(1)
	if scroll.is_ancestor_of(control):
		scroll.ensure_control_visible(control)
		await _frames(2)
	await _hit(control)
	await _frames(3)

func _column(name: String) -> Control:
	return _big().window.body.get_child(0).get_child(1).find_child(name, true, false)

func _bottom(index: int) -> Button:
	return _big().window.body.get_child(1).get_child(index)

# --- Abrir e fechar ---

func _big_opening() -> void:
	print("region-map: abertura")
	var big := _big()
	var map := _map()
	_expect(big.window == null and big.stats["opens"] == 0 and not main.windows.windows.has("region_map"), "fechado, o mapa regional não existe")
	for level in 3:
		await _level(level)
		_title_fits(map.window, "minimapa")
	await _level(1)
	var builds: int = map.stats["builds"]
	var before := Performance.get_monitor(Performance.MEMORY_STATIC)
	await _key_once(KEY_M)
	await _frames(3)
	_expect(_big_open() and big.shown and main.windows.front() == "region_map" and not main.windows.pinned.has("region_map"), "M abre uma janela comum, que o Esc fecha")
	region_extra["first_open_static_bytes"] = int(Performance.get_monitor(Performance.MEMORY_STATIC) - before)
	_expect(map.stats["builds"] == builds and big.view.source["texture"] == map.view.source["texture"], "a mesma textura do minimapa, sem gerar outra")
	var screen: Rect2 = main.get_viewport().get_visible_rect()
	var rect: Rect2 = big.window.get_global_rect()
	# LOTE062 (D62-05): no centro quando isso não cobre as barras; aqui o centro cobriria a coluna delas, e a janela fica ao lado.
	var free: Rect2 = main.hud.free_area()
	var meant: Vector2 = ((screen.size - rect.size) / 2.0).clamp(free.position, (free.end - rect.size).max(free.position))
	_expect(screen.encloses(rect) and rect.position.distance_to(meant) < 2.0 and not rect.intersects(main.hud.vitals.get_global_rect())
		and not rect.intersects(main.ability_bar._row.get_global_rect()), "o mais perto do centro sem cobrir as barras: %s" % rect)
	_expect(big.level == 0 and big.follow and big.window.title_label.text == "Mapa regional · 1×" and _bottom(0).disabled and not _bottom(1).disabled,
		"começa na região inteira: %s %s" % [big.level, big.window.title_label.text])
	_title_fits(big.window, "mapa regional")
	_expect(big.view.filtered.is_empty() and big.legend.visible and (_column("Note") as Label).text == big.STRAIGHT, "tudo à mostra, com legenda e a nota da distância")
	_expect(_kinds(big.view.shown_markers) == ["bento", "dalva", "ilda", "ilda-camp", "tessa"], "todos os pontos no mapa: %s" % [_kinds(big.view.shown_markers)])
	_expect(big.rows.size() == 5 and big.view.shown_labels.size() > 0, "e na lista: %s" % [big.rows.keys()])
	var scroll: ScrollContainer = big.window.body.get_child(0).get_child(1)
	_expect(scroll.get_child(0).size.y <= scroll.size.y + 0.5 and big.window.get_global_rect().encloses(big.legend.get_global_rect()),
		"a 1152×648, filtros, lista, nota e legenda à vista sem rolar: %s em %s" % [scroll.get_child(0).size.y, scroll.size.y])
	region_extra["window"] = [rect.position.x, rect.position.y, rect.size.x, rect.size.y]
	region_extra["side"] = big.view.extent.x
	await _shoot("region-map-1-abertura")

	await _key_once(KEY_M)
	_expect(not _big_open() and not big.shown, "M fecha")
	var minimap_rect: Rect2 = map.window.get_global_rect()
	await _hit(map.window.find_child("Expand", true, false))
	await _frames(3)
	_expect(_big_open() and main.windows.front() == "region_map" and map.window.get_global_rect() == minimap_rect, "o botão do minimapa abre")
	await _hit(big.window.close_button)
	await _frames(3)
	_expect(not _big_open() and not big.shown, "o X fecha")
	await _key_once(KEY_M)
	await _key_once(KEY_ESCAPE)
	_expect(not _big_open() and not big.shown and map.window.visible, "Esc fecha o mapa regional e deixa o minimapa")
	await _key_once(KEY_N)
	await _key_once(KEY_M)
	await _frames(3)
	_expect(_big_open() and not map.window.visible, "com o minimapa escondido o mapa regional abre igual")
	await _key_once(KEY_N)
	_expect(map.window.visible, "e o minimapa volta")
	await _close_big()
	var nodes := Performance.get_monitor(Performance.OBJECT_NODE_COUNT)
	for i in 20:
		await _key_once(KEY_M)
	await _frames(3)
	_expect(not _big_open() and Performance.get_monitor(Performance.OBJECT_NODE_COUNT) == nodes and main.windows.windows.keys().count("region_map") == 1,
		"vinte aberturas e fechamentos, uma só janela e os mesmos nós")

# --- A vista ---

func _covers_world(label: String) -> void:
	var big := _big()
	var world: Vector2 = big.view.source["size"]
	var low: Vector2 = big.projection.to_world(Vector2.ZERO)
	var high: Vector2 = big.projection.to_world(big.view.extent)
	_expect(low.x > -0.01 and low.y > -0.01 and high.x < world.x + 0.01 and high.y < world.y + 0.01, "%s: a vista não sai do mundo: %s %s" % [label, low, high])

func _big_view() -> void:
	print("region-map: vista")
	await _journey_to(Vector2(20.0, 36.0), "longe das bordas")
	await _show_big()
	var big := _big()
	var world: Vector2 = big.view.source["size"]
	for level in 3:
		await _zoom(level)
		_covers_world("zoom %d" % level)
		_expect(absf(big.projection.scale - big.view.extent.x / world.x * big.ZOOMS[level]) < 0.001 and big.follow, "escala do zoom %d: %f" % [level, big.projection.scale])
		for spot in [Vector2(20.0, 36.0), Vector2(24.0, 32.0)]:
			_expect(big.projection.to_world(big.projection.to_map(spot)).distance_to(spot) < 0.001, "ida e volta no zoom %d" % level)
		if level == 2:
			await _shoot("region-map-2-zoom")
	_expect(big.view.hero_spot().distance_to(big.center) < 1.0, "acompanha o personagem: %s %s" % [big.center, big.view.hero_spot()])

	# A roda aproxima no cursor: o ponto sob ele fica no lugar.
	await _zoom(0)
	var spot := Vector2(20.0, 36.0)
	for level in [1, 2]:
		var local := _px(spot)
		_click_screen(_at_px(local), MOUSE_BUTTON_WHEEL_UP)
		await _frames(3)
		_expect(big.level == level and not big.follow and big.projection.to_map(spot).distance_to(local) < 1.0,
			"roda no cursor, zoom %d: %s -> %s" % [level, local, big.projection.to_map(spot)])
		_covers_world("roda %d" % level)
	var held: Vector2 = big.center
	_click_screen(_at_px(Vector2(40, 40)), MOUSE_BUTTON_WHEEL_UP)
	await _frames(3)
	_expect(big.level == 2 and big.center == held and _bottom(1).disabled, "no maior zoom a roda não muda nada")

	await _choose(_bottom(0))
	_expect(big.level == 1 and not big.follow and big.center.distance_to(held) < 7.1, "o botão − afasta sem voltar a acompanhar: %s" % big.center)
	await _choose(_bottom(1))
	_expect(big.level == 2, "o botão + aproxima")
	await _choose(_bottom(2))
	_expect(big.follow and big.center.distance_to(big.view.hero_spot()) < 0.5, "Centralizar em mim: %s %s" % [big.center, big.view.hero_spot()])

	# Deslocado para longe, o personagem segue no desenho, pela borda.
	await _pull(big.view.extent / 2.0, [Vector2(-2000, 2000)])
	await _frames(3)
	_covers_world("arrastado ao extremo")
	_expect(not big.follow and not Rect2(Vector2.ZERO, big.view.extent).has_point(big.projection.to_map(big.view.hero_spot())),
		"o personagem ficou fora da vista: %s" % big.projection.to_map(big.view.hero_spot()))
	await _shoot("region-map-3-fora-da-vista")
	await _choose(_bottom(2))
	await _zoom(0)

# --- Arrastar nunca pede ---

func _big_drags() -> void:
	print("region-map: arrastes")
	await _journey_to(Vector2(22.0, 36.0), "antes de arrastar")
	var big := _big()
	var mid: Vector2 = big.view.extent / 2.0
	var sent := _count("move-to")
	var mark := _world_mark()
	var drags: int = big.stats["drags"]
	var tried := 0
	for level in 3:
		await _zoom(level)
		big.recenter()
		for way: Vector2 in [Vector2(80, 0), Vector2(0, -80), Vector2(-60, 45), Vector2(7, 0), Vector2(0, 7), Vector2(5, 5), Vector2(400, 400)]:
			big.recenter()
			var before: Vector2 = big.projection.center
			await _pull(mid, [way * 0.5, way])
			tried += 1
			var wanted: Vector2 = before - way / big.projection.scale
			if level == 0:
				_expect(big.projection.center == before and big.follow, "no 1× arrastar não move nada")
			elif way.length() < 100:
				_expect(big.projection.center.distance_to(wanted) < 0.05 and not big.follow, "zoom %d, arraste %s: centro %s, esperado %s" % [level, way, big.projection.center, wanted])
		# Vai longe e volta ao ponto de partida: continua sendo arraste.
		await _pull(mid, [Vector2(60, 60), Vector2.ZERO])
		tried += 1
	_expect(big.stats["drags"] - drags == tried, "todos contados como arraste: %d de %d" % [big.stats["drags"] - drags, tried])
	await _quiet(sent, "arrastes em todos os zooms")
	_expect(_world_mark() == mark, "arrastar não chega ao mundo: %s" % _world_mark())

	await _zoom(1)
	big.recenter()
	var here := _at_px(mid + Vector2(40, 0))
	# Soltar longe sem nenhum movimento entre os dois eventos.
	_pointer(here)
	_pointer(here + Vector2(50, 0), MOUSE_BUTTON_LEFT, false)
	await _quiet(sent, "solto longe sem movimento")
	# O botão solto onde o mapa não viu: o movimento seguinte vem sem ele.
	_pointer(here)
	_slide(here, here + Vector2(1, 0), 0)
	_pointer(here, MOUSE_BUTTON_LEFT, false)
	await _quiet(sent, "solta perdida")
	# Outro botão, ou a roda, no meio do clique.
	_pointer(here)
	_pointer(here, MOUSE_BUTTON_RIGHT)
	_pointer(here, MOUSE_BUTTON_RIGHT, false)
	_pointer(here, MOUSE_BUTTON_LEFT, false)
	await _quiet(sent, "direito no meio do clique")
	_pointer(here)
	_click_screen(here, MOUSE_BUTTON_WHEEL_UP)
	_pointer(here, MOUSE_BUTTON_LEFT, false)
	await _quiet(sent, "roda no meio do clique")
	await _zoom(1)
	big.recenter()
	# Pressionado na moldura (fora do mapa) e solto dentro; pressionado no mapa e solto sobre o mundo.
	_pointer(big.window.global_position + Vector2(4, big.window.size.y - 4))
	_pointer(here, MOUSE_BUTTON_LEFT, false)
	await _quiet(sent, "pressionado fora do mapa")
	_pointer(here)
	_pointer(Vector2(big.window.global_position.x - 40, here.y), MOUSE_BUTTON_LEFT, false)
	await _quiet(sent, "solto fora")
	# A janela some ou o jogo perde o foco com o botão preso.
	_pointer(here)
	await _key_once(KEY_ESCAPE)
	_expect(not _big_open(), "Esc com o botão preso fecha o mapa")
	await _key_once(KEY_M)
	await _frames(3)
	_pointer(here, MOUSE_BUTTON_LEFT, false)
	await _quiet(sent, "janela fechada no meio do clique")
	_pointer(here)
	big.notification(Node.NOTIFICATION_APPLICATION_FOCUS_OUT)
	_pointer(here, MOUSE_BUTTON_LEFT, false)
	await _quiet(sent, "foco perdido no meio do clique")
	# Com a câmera no esquerdo, arrastar com o direito também não pede.
	var camera: Dictionary = main.controls["camera"]
	camera["rotate_button"] = "left"
	big.recenter()
	await _pull(mid, [Vector2(40, 0), Vector2(70, 10)], MOUSE_BUTTON_RIGHT, MOUSE_BUTTON_MASK_RIGHT)
	await _quiet(sent, "arraste com o direito")
	camera["rotate_button"] = "right"
	_click_screen(here, MOUSE_BUTTON_RIGHT)
	await _quiet(sent, "com a câmera no direito, o direito não pede no mapa")
	big.recenter()
	await _zoom(0)

# --- Do clique ao Core ---

func _big_accepted(spot: Vector2, label: String) -> void:
	var sent := _count("move-to")
	await _settle_camera()
	_click_big(spot)
	await _answered()
	var allowed: float = 1.5 / _big().projection.scale + 0.05
	var miss := _goal().distance_to(spot)
	_expect(_count("move-to") == sent + 1 and _road() != null and miss <= allowed, "%s: destino a %.3f m do pedido (%.3f): %s" % [label, miss, allowed, main.rejections.slice(-1)])
	await _frames(3)
	_expect(not main.travel.marked.is_empty() and _big()._seen.has(main.travel.marked) and _map()._seen.has(main.travel.marked), "%s: marcado nos dois mapas" % label)
	if not region_extra.has("click_error_m"):
		region_extra["click_error_m"] = []
	region_extra["click_error_m"].append(snappedf(miss, 0.001))

func _big_clicks() -> void:
	print("region-map: cliques")
	var big := _big()
	for case in [[0, Vector2(15.0, 39.0)], [1, Vector2(19.0, 39.0)], [2, Vector2(14.0, 40.0)]]:
		await _zoom(case[0])
		big.recenter()
		await _big_accepted(case[1], "zoom %d" % case[0])
		if case[0] == 1:
			await _shoot("region-map-4-destino")
		await _arrive("zoom %d" % case[0])
		_expect(_at(_hero()).distance_to(case[1]) < 1.0, "chegou a %.2f m" % _at(_hero()).distance_to(case[1]))

	# Em viagem a vista acompanha e corre sob o cursor: vale o ponto em que o botão desceu.
	await _zoom(1)
	big.recenter()
	await _send(Vector2(28.0, 40.0))
	await _ticks(20)
	await _sync_walk()
	await _frames(3)
	big._update_projection()
	# Em metros, não em pixels: o lado do mapa muda com o espaço livre (LOTE062), e o ponto clicado não pode mudar junto.
	var local: Vector2 = big.view.extent / 2.0 + Vector2(0, -2.8 * big.projection.scale)
	var meant: Vector2 = big.projection.to_world(local)
	var before: Vector2 = big.projection.center
	_pointer(_at_px(local))
	await _ticks(20)
	await _sync_walk()
	await _frames(3)
	_expect(big.projection.center.distance_to(before) > 1.0, "a vista andou com o personagem: %s -> %s" % [before, big.projection.center])
	_pointer(_at_px(local), MOUSE_BUTTON_LEFT, false)
	await _answered()
	_expect(_goal().distance_to(meant) < 0.3, "o destino é o ponto apontado ao pressionar: %s, %s" % [_goal(), meant])
	await _arrive("clique em movimento")

	# Recusas: são do Core, e o cliente manda o pedido mesmo para longe (não tem o limite).
	await _journey_to(Vector2(15.6, 34.4), "ao sul da pedra")
	await _zoom(2)
	big.recenter()
	await _settle_camera()
	_click_big(ROCK.get_center())
	await _answered()
	_refused_with(["NO_ROUTE", "DESTINATION_BLOCKED"], "clique em cima da pedra")
	await _frames(3)
	_expect(_road() == null and not main.travel.rejected.is_empty() and big._seen.has(main.travel.rejected), "o X e o motivo estão no mapa")
	await _shoot("region-map-5-recusa")
	await _zoom(0)
	var sent := _count("move-to")
	await _settle_camera()
	_click_big(Vector2(50.0, 50.0))
	await _answered()
	_expect(_count("move-to") == sent + 1, "o pedido distante saiu do cliente")
	_refused_with(["OUT_OF_RANGE"], "destino distante, recusado pelo Core")

	# Vários cliques viram um pedido por vez, como no chão.
	await _journey_to(Vector2(12.0, 38.0), "antes da rajada")
	await _ticks(main.travel.spacing)
	await _settle_camera()
	sent = _count("move-to")
	for i in 20:
		_click_big(Vector2(15.0, 39.0) if i % 2 == 0 else Vector2(12.0, 40.5))
	await _ticks(main.travel.spacing * 3)
	await _sync_walk()
	_expect(_count("move-to") - sent == 2 and _goal().distance_to(Vector2(12.0, 40.5)) < 0.4, "vinte cliques viram dois pedidos, vale o último: %d %s" % [_count("move-to") - sent, _goal()])
	await _key_once(KEY_X)

	var movement: Dictionary = main.controls["movement"]
	movement["click_to_move"] = false
	sent = _count("move-to")
	await _settle_camera()
	_click_big(Vector2(15.0, 39.0))
	await _quiet(sent, "com click_to_move desligado")
	movement["click_to_move"] = true

	var camera: Dictionary = main.controls["camera"]
	camera["rotate_button"] = "left"
	await _settle_camera()
	sent = _count("move-to")
	_click_big(Vector2(15.0, 39.0), MOUSE_BUTTON_RIGHT)
	await _answered()
	_expect(_count("move-to") == sent + 1 and _road() != null, "direito no mapa anda quando o esquerdo gira")
	camera["rotate_button"] = "right"
	await _arrive("pelo botão direito")

# --- Personagens e lista ---

func _straight(label: String) -> void:
	var big := _big()
	var worst := 0
	for place: Dictionary in big.view.places():
		if not big.rows.has(place["id"]):
			continue
		var meters := roundi(big.view.hero_spot().distance_to(place["spot"]))
		worst = maxi(worst, absi(meters - int(big.rows[place["id"]]["meters"])))
		_expect(("%d m em linha reta" % big.rows[place["id"]]["meters"]) in _row_of(place["id"]).text, "%s: a linha diz o tipo de distância: %s" % [label, _row_of(place["id"]).text])
	_expect(worst == 0, "%s: distâncias da lista iguais às retas do personagem: diferença %d m" % [label, worst])

func _big_places() -> void:
	print("region-map: pontos")
	var big := _big()
	await _journey_to(Vector2(12.0, 38.0), "longe dos personagens")
	await _zoom(0)
	await _frames(3)
	_straight("parado")
	var ilda := _row_of("ilda").text
	_expect("Guardiã Ilda  !" in ilda and "conversa · missão disponível" in ilda, "nome, função e marca de missão: " + ilda)
	_expect("conversa e missões" in _row_of("bento").text, "sem marca, a função inteira: " + _row_of("bento").text)
	_expect("instrutora" in _row_of("dalva").text and "mercadora" in _row_of("tessa").text and "ponto seguro" in _row_of("ilda-camp").text, "funções na lista")
	await _journey_to(Vector2(24.0, 38.0), "mais longe")
	await _frames(3)
	_straight("depois de andar")
	_expect(_row_of("ilda").text != ilda, "a distância muda com o personagem: " + _row_of("ilda").text)

	await _journey_to(Vector2(12.0, 38.0), "de volta")
	await _frames(3)
	var bento: Dictionary = {}
	for marker: Dictionary in big.view.shown_markers:
		if marker["id"] == "bento":
			bento = marker
	_expect(not bento.is_empty(), "Bento está no mapa")
	if bento.is_empty():
		return
	var sent := _count("move-to")
	var npc: int = big.stats["npc"]
	_slide(_at_px(bento["at"]), _at_px(bento["at"]), 0)
	_expect(big.view.tooltip_text == "Batedor Bento — conversa e missões", "a dica diz quem é: " + big.view.tooltip_text)
	_click_screen(_at_px(bento["at"]))
	await _quiet(sent, "clique num personagem")
	_expect(big.stats["npc"] == npc + 1 and _said("chegue perto"), "e avisa para chegar perto")
	for marker: Dictionary in big.view.shown_markers:
		if marker["id"] == "ilda-camp":
			_click_screen(_at_px(marker["at"]))
	await _answered()
	_expect(_count("move-to") == sent + 1 and _road() != null, "o ponto seguro é um lugar: anda até ele %s" % main.rejections.slice(-1))
	await _key_once(KEY_X)

	# A lista só mostra: destaca e leva a vista, sem pedir nada.
	await _zoom(2)
	big.recenter()
	sent = _count("move-to")
	var mark := _world_mark()
	await _choose(_row_of("bento"))
	var spot := Vector2.ZERO
	for place: Dictionary in big.view.places():
		if place["id"] == "bento":
			spot = place["spot"]
	_expect(big.view.selected == "bento" and not big.follow and big.view.shown_markers.any(func(m: Dictionary) -> bool: return m["id"] == "bento"),
		"a lista destaca e mostra o ponto: %s" % big.view.selected)
	_expect(big.projection.center.distance_to(spot) < 14.1, "a vista foi até perto dele (contida no mundo): %s %s" % [big.projection.center, spot])
	await _quiet(sent, "clique na lista")
	_expect(_world_mark() == mark, "a lista não chega ao mundo")
	await _shoot("region-map-6-lista")
	big.recenter()
	await _zoom(0)

# --- Filtros e legenda ---

func _big_filters() -> void:
	print("region-map: filtros")
	var big := _big()
	var map := _map()
	await _zoom(0)
	await _level(2)
	var on_minimap := _kinds(map.shown_markers)
	var all := _kinds(big.view.shown_markers)
	await _choose(_row_of("tessa"))
	for entry in big.FILTERS:
		var kind: String = entry[0]
		var box: CheckBox = _column("show-" + kind)
		await _choose(box)
		_expect(not box.button_pressed and big.view.filtered.has(kind), "filtro %s desligado" % kind)
		if kind != "trail":
			var left: Array = big.view.places().filter(func(p: Dictionary) -> bool: return not big.view.filtered.has(p["kind"])).map(func(p: Dictionary) -> String: return p["id"])
			left.sort()
			_expect(_kinds(big.view.shown_markers) == left, "%s: fora do mapa: %s" % [kind, _kinds(big.view.shown_markers)])
			var listed: Array = big.rows.keys()
			listed.sort()
			_expect(listed == left, "%s: e da lista: %s" % [kind, listed])
	_expect(big.view.selected == "", "o ponto filtrado perde o destaque")
	_expect(big.view.shown_markers.is_empty() and big.rows.is_empty() and _column("Empty") != null, "sem categorias, a lista diz que não há o que mostrar")
	await _frames(3)
	_expect(_kinds(map.shown_markers) == on_minimap and map.view.filtered.is_empty(), "o minimapa não muda: %s" % [_kinds(map.shown_markers)])

	# Destino e personagem não são filtráveis.
	await _send(Vector2(15.0, 39.0))
	await _frames(3)
	_expect(not main.travel.marked.is_empty() and big._seen.has(main.travel.marked), "o destino continua no desenho")
	await _shoot("region-map-7-filtros")
	await _key_once(KEY_X)

	await _close_big()
	await _show_big()
	_expect(big.view.filtered.size() == big.FILTERS.size() and not (_column("show-talk") as CheckBox).button_pressed, "os filtros ficam na sessão")
	for entry in big.FILTERS:
		await _choose(_column("show-" + entry[0]))
	_expect(big.view.filtered.is_empty() and _kinds(big.view.shown_markers) == all and big.rows.size() == 5 and _column("Empty") == null, "de volta: %s" % [_kinds(big.view.shown_markers)])

	await _choose(_bottom(3))
	_expect(not big.legend.visible, "Legenda esconde")
	await _choose(_bottom(3))
	_expect(big.legend.visible and big.legend.custom_minimum_size.y == 34.0, "e mostra, em duas linhas: %s" % big.legend.custom_minimum_size)
	await _level(1)

# --- O que o mapa não deixa passar ---

func _big_nothing_passes() -> void:
	print("region-map: nada atravessa")
	await _journey_to(Vector2(12.0, 41.0), "no acampamento")
	await _settle_camera()
	var big := _big()
	await _zoom(0)
	var mark := _world_mark()
	var sent := _count("move-to")
	for part: Control in [big.window.title_label, _column("Note"), big.legend, _column("show-talk")]:
		var at := part.get_global_rect().get_center()
		if part.is_visible_in_tree() and big.window.get_global_rect().has_point(at):
			_wheel(at)
			_click_screen(at, MOUSE_BUTTON_RIGHT)
	_wheel(big.window.global_position + Vector2(4, big.window.size.y - 4))   # a moldura
	_wheel(_at_px(big.view.extent / 2.0))   # sobre o mapa a roda é o zoom do mapa: ida e volta
	await _quiet(sent, "roda e botão direito sobre a janela")
	_expect(_world_mark() == mark and big.level == 0, "nada chega ao mundo nem à câmera: %s" % _world_mark())

	# Um giro começado no mundo passa pelo mapa e termina em cima dele.
	var outside := Vector2(big.window.global_position.x - 40, main.hud.history.global_position.y - 20)   # acima do histórico e abaixo do estado (LOTE062): no mundo
	_expect(main.aim_at(outside).get("kind", "") != "hud", "o giro começa no mundo")
	var centre := _at_px(big.view.extent / 2.0)
	_pointer(outside, MOUSE_BUTTON_RIGHT)
	_slide(outside, outside + Vector2(10, 0), MOUSE_BUTTON_MASK_RIGHT)
	var turned: float = main.yaw
	_slide(centre, centre + Vector2(30, 0), MOUSE_BUTTON_MASK_RIGHT)
	_expect(main.rotating and turned != 0.0 and main.yaw != turned, "o giro continua sobre o mapa: %.3f %.3f" % [turned, main.yaw])
	_pointer(centre, MOUSE_BUTTON_RIGHT, false)
	_expect(not main.rotating, "soltar sobre o mapa encerra o giro")
	main.yaw = 0.0
	await _quiet(sent, "giro sobre o mapa")

	# Com o mapa aberto, o teclado continua do jogo (NAV-02).
	var from := _at(_hero())
	_key(KEY_D, true)
	await _ticks(20)
	_key(KEY_D, false)
	await _ticks(4)
	await _sync_walk()
	_expect(_big_open() and _at(_hero()).distance_to(from) > 0.3, "andar com o mapa aberto: %s -> %s" % [from, _at(_hero())])
	await _ticks(10)
	await _sync_walk()

# --- Entre as outras janelas ---

func _big_priority() -> void:
	print("region-map: prioridade")
	var big := _big()
	var panel: Control = main.inventory_panel
	await _close_big()
	await _show_big()
	var window: Control = big.window
	var home := window.global_position
	await _drag(window, Vector2(-60, 0))
	_expect(window.global_position.distance_to(home + Vector2(-60, 0)) < 1.5, "arrasta pelo título: %s" % window.global_position)
	await _key_once(KEY_M)
	await _key_once(KEY_M)
	await _frames(3)
	_expect(window.global_position.distance_to(home + Vector2(-60, 0)) < 1.5, "guarda o lugar na sessão")
	await _hit(window.reset_button)
	await _frames(3)
	_expect(window.global_position == home, "e restaura")

	await _key_once(KEY_I)
	_expect(panel.visible and main.windows.front() == "inventory" and panel.get_index() > window.get_index(), "o inventário abre por cima")
	var sent := _count("move-to")
	if panel.get_global_rect().intersects(window.get_global_rect()):
		_click_screen(panel.get_global_rect().intersection(window.get_global_rect()).get_center())
	await _quiet(sent, "clique na sobreposição é da janela da frente")
	await _key_once(KEY_ESCAPE)
	_expect(not panel.visible and _big_open(), "o primeiro Esc fecha o inventário")
	await _key_once(KEY_J)
	_expect(_layer().journal.visible, "diário aberto")
	await _key_once(KEY_ESCAPE)
	_expect(not _layer().journal.visible and _big_open(), "Esc fecha primeiro o diário, aberto por último")
	await _key_once(KEY_ESCAPE)
	_expect(not _big_open(), "e depois o mapa")

	await _show_big()
	await _key_once(KEY_R)
	_expect(main.restart_pending, "confirmação aberta")
	sent = _count("move-to")
	_click_screen(_at_px(big.view.extent / 2.0))
	_wheel(_at_px(big.view.extent / 2.0))
	await _key_once(KEY_M)
	await _quiet(sent, "atrás da confirmação")
	_expect(_big_open() and big.level == 0, "atrás da confirmação o mapa não responde")
	await _key_once(KEY_ESCAPE)
	_expect(not main.restart_pending and _big_open(), "Esc cancela só a confirmação")
	await _close_big()

# --- A tecla M na loja ---

func _big_shop_key() -> void:
	print("region-map: loja")
	var big := _big()
	await _journey_to(Vector2(12.6, 43.6), "ao lado da mercadora")
	for with_map in [false, true]:
		if with_map:
			await _show_big()
		var opens: int = big.stats["opens"]
		await _key_once(KEY_T)
		var shop := _shop()
		_expect(shop.visible, "a loja abriu: %s" % [main.messages.slice(-2)])
		if not shop.visible:
			return
		await _click_shop(shop.tab_sell, "aba de venda")
		await _click_shop(_row(_uid("tonic")), "linha do tônico")
		var most := int(shop.current().get("most", 1))
		_expect(most > 1 and shop.quantity == 1, "há mais de uma unidade para vender: %d" % most)
		await _key_once(KEY_M)
		_expect(shop.quantity == most and _big_open() == with_map and big.stats["opens"] == opens,
			"na loja M é a quantidade máxima e o mapa não muda (%s): %d" % [with_map, shop.quantity])
		await _key_once(KEY_ESCAPE)
		_expect(not shop.visible and _big_open() == with_map, "Esc encerra a conversa primeiro")
		await _key_once(KEY_M)
		_expect(_big_open() != with_map, "fora da loja M volta a ser o mapa")
		await _close_big()

# --- Resoluções ---

func _big_sizes() -> void:
	print("region-map: resoluções")
	var big := _big()
	await _show_big()
	var window: Control = big.window
	var home := window.global_position
	var sides := {}
	for size: Vector2i in SIZES + [Vector2i(640, 360)]:
		await _resize(size)
		await _frames(6)
		_contained("mapa regional em %s" % size)
		_expect(main.get_viewport().get_visible_rect().encloses(window._header.get_global_rect()), "título ao alcance em %s" % size)
		var side: float = big.view.extent.x
		_expect(side >= big.MIN_SIDE and side <= big.MAX_SIDE, "lado do mapa em %s: %f" % [size, side])
		if size.y >= 576:
			_expect(window.size.y >= window.natural_size().y - 0.5 and window.size.x >= window.natural_size().x - 0.5,
				"em %s a janela cabe sem rolar: %s de %s" % [size, window.size, window.natural_size()])
			_expect(window.get_global_rect().encloses(big.legend.get_global_rect()), "e a legenda fica à vista em %s" % size)
		sides["%dx%d" % [size.x, size.y]] = side
		_covers_world("em %s" % size)
		if size == SIZES[-1]:
			await _shoot("region-map-8-800x600")
	region_extra["sides"] = sides
	await _resize(SIZES[0])
	main.get_tree().root.content_scale_factor = 1.25
	await _frames(6)
	_contained("interface em 125 %")
	main.get_tree().root.content_scale_factor = 1.0
	await _frames(6)
	_expect(window.global_position == home, "a tela voltou, o mapa também: %s %s" % [window.global_position, home])
	await _close_big()

# --- Viagem suspensa e sessão nova ---

func _big_sessions() -> void:
	print("region-map: sessões")
	var big := _big()
	var map := _map()
	await _journey_to(Vector2(19.0, 39.0), "longe de onde se vai")
	await _show_big()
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
	_expect(_big_open() and not main.travel.marked.is_empty() and bool(main.travel.marked["held"]) and big._seen.has(main.travel.marked),
		"carregado, o mapa mostra o destino suspenso: %s" % main.travel.marked)
	await _shoot("region-map-9-suspensa")
	await _key_once(KEY_Y)
	await _sync_walk()
	await _arrive("retomada")

	await _zoom(2)
	await _choose(_column("show-trail"))
	await _choose(_bottom(3))
	await _pull(big.view.extent / 2.0, [Vector2(60, 0)])
	await _choose(_row_of("bento"))
	var texture: Texture2D = big.view.source["texture"]
	var builds: int = map.stats["builds"]
	_tap(KEY_F2)
	await _until(func() -> bool: return main.quest_layer != null and map.live and _idle())
	await _sync()
	await _frames(6)
	_expect(_big_open() and big.level == 2 and big.view.filtered.has("trail") and not big.legend.visible, "F2: zoom, filtros e legenda ficam")
	_expect(big.follow and big.view.selected == "", "e a vista volta a acompanhar, sem destaque")
	_expect(map.stats["builds"] == builds and big.view.source["texture"] == texture and main.windows.windows.keys().count("region_map") == 1,
		"mesmo terreno, mesma textura e uma só janela")
	_expect(main.travel.marked.is_empty() and big.rows.size() == 5, "sessão nova, sem destino e com os mesmos pontos")
	await _choose(_column("show-trail"))
	await _choose(_bottom(3))
	await _zoom(0)
	await _close_big()

# --- Custos ---

func _travel_costs(label: String) -> void:
	var big := _big()
	var draws: int = big.stats["draws"]
	var spent: float = big.stats["draw_ms"]
	big.stats["draw_ms_max"] = 0.0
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
	draws = big.stats["draws"] - draws
	region_extra[label] = {"seconds": snappedf(seconds, 0.1), "frames": Engine.get_process_frames() - frames, "redraws": draws,
		"draw_ms_average": _average(big.stats["draw_ms"] - spent, draws), "draw_ms_max": snappedf(big.stats["draw_ms_max"], 0.001)}
	_expect(int(main.asked.get("move-to", 0)) == int(asked.get("move-to", 0)) + 2, label + ": o mapa não pede nada ao Core")

func _big_costs() -> void:
	print("region-map: custos")
	var big := _big()
	await _journey_to(Vector2(12.0, 38.0), "antes da medição")
	await _close_big()
	var draws: int = big.stats["draws"]
	await _travel_costs("travelling_closed")
	_expect(big.stats["draws"] == draws, "fechado, nenhum redesenho em viagem: %d" % (big.stats["draws"] - draws))

	await _show_big()
	await _frames(120)
	draws = big.stats["draws"]
	await _frames(120)
	_expect(big.stats["draws"] == draws, "aberto e parado, nenhum redesenho: %d em 120 quadros" % (big.stats["draws"] - draws))
	await _travel_costs("travelling_1x")
	await _zoom(2)
	big.recenter()
	await _travel_costs("travelling_4x")
	await _zoom(0)
	region_extra["stats"] = big.stats
	region_extra["display"] = DisplayServer.get_name()

	if DisplayServer.get_name() != "headless":
		var calls := {}
		for open in [true, false]:
			if _big_open() != open:
				await _key_once(KEY_M)
			await _frames(30)
			calls["with" if open else "without"] = int(Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME))
		region_extra["draw_calls"] = calls
	await _close_big()
