extends "res://ui_autoplay.gd"
# Verificação do LOTE055-B no cliente (ir até onde se clica). Os ticks são chamados aqui (main.manual), sem relógio, menos na
# medição final. Os cliques passam pelo viewport, como os de quem joga, e o destino sai do terreno que o Core entregou.
#
# --suite travel (cenário padrão da região, 0.16.0; requer --saves): contrato e slot; clique, confirmação, marcador e chegada;
#   contorno de um obstáculo; recusas com X e texto, sem perder a viagem nem a caminhada; troca de destino e cancelamentos;
#   NPC, criatura, ataque e drop; janelas, confirmação e HUD; câmera girada, zoom e desnível; dano, derrota e retorno; salvar,
#   carregar suspenso, retomar e descartar; cliques seguidos; e as correções da previsão, inclusive com o relógio do motor.
#   Com --legacy-save 1 o banco já traz o save da mercadora (0.15.0) no slot "merchant": começa por convertê-lo com F7.
#   Com --shots <pasta> e janela, grava imagens para conferência humana.

const ROCK := Rect2(14.525, 30.735, 2.2, 2.2)   # uma pedra do Vale (metros do Core), alta demais para subir

var travel_extra := {}

func _extra() -> Dictionary:
	var base := super()
	base["travel"] = travel_extra
	return base

func _suite(suite: String) -> void:
	match suite:
		"travel":
			await _travel()
		_:
			await super(suite)

func _road() -> Variant:
	return _hero()["fighter"]["travel"]

func _goal() -> Vector2:
	var road: Variant = _road()
	return Vector2(-1, -1) if road == null else Vector2(float(road["x"]), float(road["y"])) / UNIT

func _ground(spot: Vector2) -> Vector3:
	return Vector3(spot.x, float(main.predictor.support(roundi(spot.x * UNIT), roundi(spot.y * UNIT))) / UNIT, spot.y)

func _settle_camera() -> void:
	await _frames(50)

func _click_screen(at: Vector2, button := MOUSE_BUTTON_LEFT) -> void:
	_pointer(at, button)
	_pointer(at, button, false)

# Clica no chão em `spot` (metros do Core), que precisa estar à vista e fora da interface.
func _click_ground(spot: Vector2) -> void:
	var at: Vector2 = main.camera.unproject_position(_ground(spot))
	_expect(main.get_viewport().get_visible_rect().grow(-4).has_point(at) and not main.travel._over_hud(at), "o ponto %s está à vista, fora da interface: %s" % [spot, at])
	_click_screen(at)

# Um clique e a resposta do Core (o pedido pode esperar o intervalo entre rotas antes de sair).
func _order(spot: Vector2) -> void:
	await _settle_camera()
	_click_ground(spot)
	await _answered()

# Pede o destino sem depender de ele estar à vista (preparo dos passos, o mesmo caminho do clique).
func _send(spot: Vector2) -> void:
	main.travel.go(Vector3(spot.x, 0.0, spot.y))
	await _answered()

func _answered() -> void:
	_expect(await _wait_for(func() -> bool: return not main.travel.pending(), 60), "o Core respondeu ao pedido de destino")
	await _settled_tick()

func _arrive(label: String, limit := 900) -> void:
	_expect(await _wait_for(func() -> bool: return _road() == null, limit), label + ": a viagem terminou")
	await _sync()
	await _frames(2)

func _journey_to(spot: Vector2, label: String) -> void:
	await _send(spot)
	_expect(_goal().distance_to(spot) < 0.01, "%s: viajando de %s para %s (%s)" % [label, _at(_hero()), spot, main.rejections.slice(-1)])
	await _arrive(label)
	_expect(_at(_hero()).distance_to(spot) < 0.3, "%s: parou a %.2f m" % [label, _at(_hero()).distance_to(spot)])

func _count(type: String) -> int:
	return int(main.asked.get(type, 0))

func _refused_with(codes: Array, label: String) -> void:
	_expect(not main.rejections.is_empty() and main.rejections[-1] in codes, "%s: recusado (%s)" % [label, main.rejections.slice(-2)])

func _travel() -> void:
	DisplayServer.window_set_flag(DisplayServer.WINDOW_FLAG_MOUSE_PASSTHROUGH, true)
	await _resize(SIZES[0])
	await _until(_idle)
	await _sync()
	await _frames(3)
	main.yaw = 0.0
	_expect(main.bridge.version == "0.16.0" and main.travelling and main.trading and main.slot == "travel" and main.legacy_slot == "merchant"
		and main.autosave_slot == "travel-autosave", "contrato %s, slot %s, migra de %s, autosave %s" % [main.bridge.version, main.slot, main.legacy_slot, main.autosave_slot])
	_expect("clique anda" in main._help_text() and "I inventário" in main._help_text(), "ajuda: " + main._help_text())
	await _key_once(KEY_F)
	await _ticks(20)
	await _key_once(KEY_F)
	await _ticks(20)
	if main.options.has("legacy-save"):
		await _migration()
	await _click_and_arrive()
	await _around_the_rock()
	await _refusals()
	await _replace_and_cancel()
	await _characters_and_drops()
	await _interface()
	await _camera_and_slopes()
	await _damage_and_defeat()
	await _save_and_resume()
	await _many_clicks()
	await _real_clock()
	_expect(main.uncertain.is_empty() and main.bridge.ready(), "o Core ficou disponível até o fim")
	_expect(main.predictor.divergences == 0, "nenhuma divergência sem condução do Core: %d" % main.predictor.divergences)

# F5, F9 e F7 sem esperar mais que a resposta.
func _file_key(key: Key, shift := false) -> void:
	main.last_error = ""
	_tap(key, shift)
	for i in 2:
		await _frames(2)
		await _sync()

func _migration() -> void:
	print("travel: migração")
	await _file_key(KEY_F9)
	_expect(_said("não há save em \"travel\"") or _said("sem save em \"travel\""), "ainda não há save no slot travel: %s" % [main.messages.slice(-3)])
	await _file_key(KEY_F7)
	_expect(main.last_error.is_empty(), "F7 converte o save da mercadora: %s %s" % [main.last_error, main.messages.slice(-3)])
	await _file_key(KEY_F9)
	_expect(main.last_error.is_empty() and int(main.state["merchant"]["next"]) > 1 and _road() == null,
		"o save convertido carrega com a contagem de negócios e sem viagem: %s %s" % [main.last_error, main.state["merchant"]["next"]])
	_expect(main.travel.marker == null and not _hero()["moving"], "carregado, ninguém anda")
	await _key_once(KEY_R)
	await _file_key(KEY_R)
	_expect(int(main.state["merchant"]["next"]) == 1, "reiniciar volta ao começo")

func _send_any(center: Vector2, offsets: Array) -> bool:
	for offset in offsets:
		await _send(center + offset)
		if _goal().distance_to(center + offset) < 0.01:
			return true
	return false

func _click_and_arrive() -> void:
	print("travel: clique")
	var spot := Vector2(12.0, 38.0)
	await _settle_camera()
	_expect(main.travel.marker == null and _road() == null, "sem marcador antes de qualquer pedido")
	var body: Dictionary = main.predictor.body.duplicate()
	_click_ground(spot)
	_expect(main.travel.pending() and main.travel.marker == null and main.predictor.body == body, "antes de o Core responder não há marcador nem previsão")
	await _settled_tick()
	_expect(_count("move-to") == 1 and _goal().distance_to(spot) < 0.1, "o clique virou o destino %s (%s)" % [_goal(), spot])
	_expect(main.travel.marker != null and Vector2(main.travel.marker.position.x, main.travel.marker.position.z).distance_to(_goal()) < 0.001, "o marcador está no destino aceito")
	_expect("Indo até o destino" in main.info.text, "o HUD diz que está indo: " + main.info.text)
	await _shoot("travel-1-destino")
	await _arrive("chegada")
	_expect(_at(_hero()).distance_to(spot) < 0.3 and not _hero()["moving"], "chegou a %.2f m" % _at(_hero()).distance_to(spot))
	_expect(main.travel.marker == null and _said("Chegou ao destino"), "o marcador some na chegada")

func _around_the_rock() -> void:
	print("travel: obstáculo")
	var south := Vector2(15.6, 34.4)
	var north := Vector2(15.6, 29.4)
	await _journey_to(south, "até a pedra")
	await _send(north)   # pelo clique não: a pedra encobre o chão logo atrás dela, e o clique acertaria a pedra
	_expect(_goal().distance_to(north) < 0.1, "destino do outro lado da pedra: %s %s" % [_goal(), main.rejections.slice(-1)])
	main.corrections.clear()   # daqui em diante a viagem já está confirmada
	var detour := 0.0
	var inside := false
	var indirect := false
	var ways := []   # os pontos de rota que o Core foi publicando
	for i in 300:
		if _road() == null:
			break
		var way := Vector2i(int(_road()["wayX"]), int(_road()["wayY"]))
		if ways.is_empty() or ways[-1] != way:
			ways.append(way)
		indirect = indirect or way != Vector2i(int(_road()["x"]), int(_road()["y"]))
		await _ticks(2)
		await _until(_idle)
		detour = maxf(detour, absf(_at(_hero()).x - south.x))
		inside = inside or ROCK.has_point(_at(_hero()))
	await _arrive("do outro lado")
	_expect(_at(_hero()).distance_to(north) < 0.4 and indirect and detour > 1.0 and not inside, "contornou a pedra: desvio %.2f m, parou a %.2f m" % [detour, _at(_hero()).distance_to(north)])
	travel_extra["detour_m"] = snappedf(detour, 0.01)
	# Sem procurar caminho, a previsão só sabe do ponto de rota atual: pode corrigir onde o Core o troca, e na chegada.
	_expect(main.corrections.size() <= ways.size(), "correções depois de aceito (%d) só onde o Core troca o ponto de rota (%d pontos)" % [main.corrections.size(), ways.size()])
	travel_extra["corrections_after_accept"] = {"count": main.corrections.size(), "route_points": ways.size(), "max_m": 0.0 if main.corrections.is_empty() else main.corrections.max()}

func _refusals() -> void:
	print("travel: recusas")
	var rock := ROCK.get_center()
	await _journey_to(Vector2(15.6, 34.4), "ao sul da pedra")   # a pedra acima na tela, fora da barra de habilidades
	await _order(rock)
	_refused_with(["NO_ROUTE", "DESTINATION_BLOCKED"], "clique em cima da pedra")
	_expect(_road() == null and main.travel.marker == null, "recusado, não há viagem nem marcador")
	_expect(main.travel.cross != null and main.travel.cross.get_child_count() == 3 and main.travel.cross.get_child(2) is Label3D and "destino" in main.travel.cross.get_child(2).text,
		"a recusa tem forma própria e texto, além da cor")
	_expect(_said("destino ocupado ou intransitável") or _said("sem caminho até o destino"), "a recusa é explicada: %s" % [main.messages.slice(-2)])
	await _shoot("travel-2-recusa")
	await _send(Vector2(50.0, 50.0))
	_refused_with(["OUT_OF_RANGE"], "destino a mais de 30 m")

	# Recusado durante uma viagem: a anterior segue, com o mesmo marcador.
	var home := Vector2(15.6, 36.8)
	await _send(home)
	var marker: Node3D = main.travel.marker
	await _send(Vector2(50.0, 50.0))
	_expect(_goal().distance_to(home) < 0.01 and main.travel.marker == marker, "a ordem anterior continua: %s" % _goal())
	await _arrive("depois da recusa")

	# Recusado andando pelas teclas: a caminhada manual segue; soltar a tecla a encerra.
	var start := _at(_hero())
	_key(KEY_D, true)
	await _frames(1)
	await _ticks(4)
	await _sync_walk()
	main.travel.go(Vector3(50.0, 0.0, 50.0))
	await _ticks(3)
	await _sync_walk()
	var x := _at(_hero()).x
	await _ticks(6)
	await _sync_walk()
	_expect(_hero()["moving"] and _at(_hero()).x > x + 0.3 and _road() == null, "recusado, continua andando pela tecla: %.2f -> %.2f (de %.2f)" % [x, _at(_hero()).x, start.x])
	_key(KEY_D, false)
	await _frames(1)
	await _ticks(2)
	await _sync()
	_expect(not _hero()["moving"], "soltar a tecla para o personagem")

# Espera o Core sem exigir que o desenho assente (o personagem está andando).
func _sync_walk() -> void:
	_expect(await _until(_idle), "o Core não respondeu")
	await _frames(1)

func _replace_and_cancel() -> void:
	print("travel: troca e cancelamentos")
	var one := Vector2(12.0, 40.0)
	var two := Vector2(19.0, 39.0)
	await _send(one)
	var cancelled: int = main.travel.stats["cancelled"]
	await _send(two)
	_expect(_goal().distance_to(two) < 0.01 and Vector2(main.travel.marker.position.x, main.travel.marker.position.z).distance_to(two) < 0.001, "o marcador muda com o destino")
	_expect(main.travel.stats["cancelled"] == cancelled, "trocar de destino não encerra a viagem anterior")
	for way in [[KEY_W, "tecla de movimento"], [KEY_X, "X"], [KEY_E, "salto"]]:
		if _road() == null:
			await _send(one if _at(_hero()).distance_to(one) > 2.0 else two)
		_expect(_road() != null, "viajando antes de %s" % way[1])
		var before: int = main.travel.stats["cancelled"]
		_key(way[0], true)
		await _frames(1)
		await _ticks(3)
		_key(way[0], false)
		await _frames(1)
		await _ticks(2)
		await _sync()
		await _ticks(30)   # o salto termina no chão
		await _sync()
		_expect(_road() == null and main.travel.marker == null and main.travel.stats["cancelled"] == before + 1, "%s cancela a viagem" % way[1])

	# Teclas já seguradas quando se clica não cancelam, nem ao serem soltas.
	var far := Vector2(12.0, 37.0)
	_key(KEY_S, true)
	await _frames(1)
	await _ticks(3)
	await _sync_walk()
	main.travel.go(Vector3(far.x, 0.0, far.y))
	await _ticks(8)
	await _sync_walk()
	_expect(_goal().distance_to(far) < 0.01, "segurando S, o destino clicado vale: %s %s" % [_goal(), main.rejections.slice(-1)])
	_key(KEY_S, false)
	await _frames(1)
	await _ticks(6)
	await _sync_walk()
	_expect(_goal().distance_to(far) < 0.01, "soltar a tecla não manda parar: %s" % _goal())
	await _arrive("depois de soltar a tecla")
	_expect(_at(_hero()).distance_to(far) < 0.3, "chegou")

func _characters_and_drops() -> void:
	print("travel: personagens e drops")
	await _journey_to(Vector2(12.0, 41.0), "perto da guardiã")
	await _settle_camera()
	var sent := _count("move-to")
	var ilda: Node3D = main.quest_layer.npcs["ilda"]["node"]
	var home := Vector2(ilda.position.x, ilda.position.z)
	if main.hud != null:   # LOTE062: aberto, o histórico cobre este ponto do canto; recolhido, o mundo volta a receber o clique
		main.hud.history.fold(true)
		await _frames(2)
	_click_screen(main.camera.unproject_position(ilda.position + Vector3(0, 0.9, 0)))
	await _answered()
	if main.hud != null:
		main.hud.history.fold(false)
	# LOTE061: longe, vai até o alcance da guardiã (e não até o chão atrás dela) e abre a conversa na chegada.
	_expect(_count("move-to") == sent + 1 and main.travel.stats["npc"] == 0 and absf(_goal().distance_to(home) - 1.8) < 0.01,
		"clique num NPC distante anda até o alcance dele: %s" % _goal())
	await _arrive("até a guardiã")
	await _settled_tick()
	await _settled_tick()
	_expect(main.state["lore"]["talk"] != null and main.state["lore"]["talk"]["npc"] == "ilda", "a conversa com a guardiã se abre na chegada")
	await _key_once(KEY_ESCAPE)

	await _journey_to(Vector2(23.0, 33.5), "perto do slime")
	await _settle_camera()
	var slime: Dictionary = main.entity("slime-a")
	_expect(slime["alive"], "o slime está vivo")
	var on_it: Vector2 = main.camera.unproject_position(main.views["slime-a"]["node"].position + Vector3(0, 0.9, 0))
	await _send(Vector2(21.0, 36.0))
	await _settle_camera()
	sent = _count("move-to")
	on_it = main.camera.unproject_position(main.views["slime-a"]["node"].position + Vector3(0, 0.9, 0))
	_click_screen(on_it)
	await _settled_tick()
	_expect(_hero()["target"] == "slime-a" and _count("move-to") == sent and _count("attack") == 0, "clicar na criatura só a escolhe: %s" % [_hero()["target"]])
	_expect(_road() != null and _hero()["fighter"]["order"] == null, "escolher o alvo não interrompe a viagem nem ataca")
	_tap(KEY_SPACE)
	await _settled_tick()
	await _sync_walk()
	_expect(_road() == null and main.travel.marker == null and _hero()["fighter"]["order"] != null, "atacar substitui a viagem")

	_expect(await _wait_for(func() -> bool: return not main.entity("slime-a")["alive"], 900), "o slime caiu")
	await _sync()
	await _frames(3)
	_expect(not main.ground.is_empty(), "o slime deixou algo no chão")
	if main.ground.is_empty():
		return
	var id: String = main.ground.keys()[0]
	var drop: Vector3 = main.ground[id]["node"].position
	# Longe do item: ao alcance, a coleta é imediata e não interrompe a viagem. O drop cai onde o Core sorteia: há alternativas,
	# todas ao lado ou abaixo dele, para ele ficar na parte alta da tela, fora da barra de habilidades.
	var spot := Vector2(drop.x, drop.z)
	_expect(await _send_any(spot, [Vector2(-4, 1.5), Vector2(4, 1.5), Vector2(-3, 3), Vector2(0, 4)]), "há caminho para longe do item")
	await _arrive("longe do item")
	_expect(await _send_any(spot, [Vector2(-6, 3), Vector2(6, 3), Vector2(-4.5, 4.5), Vector2(0, 6), Vector2(-5, 1.5)]), "há um destino que passa longe do item")
	await _settle_camera()
	_expect(_road() != null and main.ground.has(id), "viajando, com o item no chão")
	sent = _count("move-to")
	var fetches := _count("fetch")
	_click_screen(main.camera.unproject_position(main.ground[id]["node"].position))
	await _settled_tick()
	_expect(_count("fetch") == fetches + 1 and _count("move-to") == sent, "clicar no item o busca, sem mandar andar até o chão")
	_expect(_road() == null, "a ida até o item substitui a viagem")
	_expect(await _wait_for(func() -> bool: return not main.ground.has(id), 900), "o item foi coletado")
	await _sync()

func _interface() -> void:
	print("travel: interface")
	await _journey_to(Vector2(12.0, 41.0), "de volta ao acampamento")
	await _settle_camera()
	var sent := _count("move-to")
	var panel: Control = main.inventory_panel
	_tap(KEY_I)
	await _frames(3)
	var zoom: float = main.zoom
	for at in [panel.get_global_rect().get_center(), _bar_of(panel)]:
		_click_screen(at)
		_click_screen(at, MOUSE_BUTTON_WHEEL_UP)
	await _settled_tick()
	_expect(_count("move-to") == sent and main.zoom == zoom and _road() == null, "o clique na janela não chega ao chão")
	_tap(KEY_I)
	_tap(KEY_R)
	await _frames(3)
	_expect(main.restart_pending, "confirmação aberta")
	_click_screen(Vector2(520, 250))
	await _settled_tick()
	_expect(_count("move-to") == sent and _road() == null, "atrás da confirmação o clique não anda")
	_tap(KEY_ESCAPE)
	await _frames(2)
	# LOTE062: o botão e o painel das barras consomem o clique na própria interface; ele nem chega à camada da viagem.
	var blocked := [main.ability_bar.get_global_rect().get_center(), main.bars["health"]["bar"].get_global_rect().get_center()]
	for at: Vector2 in blocked:
		_expect(main.aim_at(at).get("kind") == "hud", "é interface: %s" % at)
		_click_screen(at)
	await _settled_tick()
	_expect(_count("move-to") == sent and _road() == null and not main.travel.pending(), "a barra de habilidades e a de vida não deixam o clique passar")

	# Perder o foco solta as teclas; a viagem é do Core e continua.
	await _send(Vector2(19.0, 39.0))
	main.stop_movement()
	await _ticks(10)
	await _sync_walk()
	_expect(_road() != null and _hero()["moving"], "perder o foco não para a viagem")
	await _arrive("depois de perder o foco")

	# Controles configuráveis: sem clique para andar, o chão não responde; com a câmera no botão esquerdo, anda-se com o direito.
	var movement: Dictionary = main.controls["movement"]
	var camera: Dictionary = main.controls["camera"]
	await _settle_camera()
	sent = _count("move-to")
	movement["click_to_move"] = false
	_click_ground(_at(_hero()) + Vector2(-2.5, 0.0))
	await _settled_tick()
	_expect(_count("move-to") == sent, "com click_to_move desligado o clique não anda")
	movement["click_to_move"] = true
	camera["rotate_button"] = "left"
	var spot := _at(_hero()) + Vector2(-2.5, 0.0)
	_click_screen(main.camera.unproject_position(_ground(spot)))
	await _settled_tick()
	_expect(_count("move-to") == sent, "com a câmera no esquerdo, o esquerdo só gira")
	_click_screen(main.camera.unproject_position(_ground(spot)), MOUSE_BUTTON_RIGHT)
	await _answered()
	_expect(_count("move-to") == sent + 1 and _goal().distance_to(spot) < 0.1, "e o direito anda: %s" % _goal())
	camera["rotate_button"] = "right"
	await _arrive("pelo botão direito")

	await _talk_at(ILDA_SIDE, "ilda")
	sent = _count("move-to")
	_click_screen(_layer().dialogue.get_global_rect().get_center())
	await _settled_tick()
	_expect(_count("move-to") == sent and _layer().dialogue.visible, "o clique na conversa fica na conversa")
	await _key_once(KEY_ESCAPE)

func _camera_and_slopes() -> void:
	print("travel: câmera e desnível")
	await _journey_to(Vector2(17.0, 39.0), "para girar a câmera")
	var views := []
	var npc: int = main.travel.stats["npc"]
	for setup in [[2.2, 16.0, Vector2(-3.0, 2.0)], [-1.3, 5.0, Vector2(1.6, -0.6)], [PI, 9.0, Vector2(1.5, 2.0)]]:
		main.yaw = setup[0]
		main.zoom = setup[1]
		await _frames(90)
		var spot: Vector2 = _at(_hero()) + setup[2]
		await _order(spot)
		var miss := _goal().distance_to(spot)
		views.append(snappedf(miss, 0.001))
		_expect(miss < 0.1, "câmera a %.1f rad e zoom %.0f: o clique acerta o chão (%.3f m, %s)" % [setup[0], setup[1], miss, main.rejections.slice(-1)])
		await _arrive("com a câmera girada")
	_expect(main.travel.stats["npc"] == npc, "nenhum desses cliques caiu num NPC")
	travel_extra["click_error_m"] = views
	main.yaw = 0.0
	main.zoom = 9.0

	await _journey_to(Vector2(17.0, 29.0), "antes da encosta")
	var high := Vector2(16.0, 25.0)
	await _order(high)
	var lift := _ground(high).y
	_expect(lift > 0.3 and _goal().distance_to(high) < 0.1 and absf(main.travel.marker.position.y - lift) < 0.15, "no desnível: destino a %.2f m de altura, marcador a %.2f" % [lift, main.travel.marker.position.y])
	await _shoot("travel-3-encosta")
	await _arrive("na encosta")
	_expect(_at(_hero()).distance_to(high) < 0.3 and absf(float(_hero()["z"]) / UNIT - lift) < 0.1, "chegou lá em cima: altura %.2f" % (float(_hero()["z"]) / UNIT))

func _damage_and_defeat() -> void:
	print("travel: dano e derrota")
	await _journey_to(Vector2(16.0, 17.5), "a caminho do golem")
	var noticed := func() -> bool: return main.entity("golem")["target"] == main.hero_id
	for i in 40:
		if noticed.call():
			break
		await _send(_at(_hero()).move_toward(_at(main.entity("golem")), 2.0))
		await _wait_for(func() -> bool: return _road() == null or noticed.call(), 120)
		await _sync()
	_expect(noticed.call(), "o golem percebeu o herói")

	# Viagens curtas, uma atrás da outra, sem sair do alcance do golem: apanhar não as cancela; cair encerra a última.
	var turn := 1.0
	var health := int(_hero()["health"])
	var hits := 0
	var before: Dictionary = main.travel.stats.duplicate()
	for i in 3000:
		if not _hero()["alive"]:
			break
		if int(_hero()["health"]) < health and _road() != null:
			hits += 1
		health = int(_hero()["health"])
		if _road() == null and not main.travel.pending() and _at(_hero()).distance_to(_at(main.entity("golem"))) < 2.5:
			turn = -turn
			var near := _at(_hero()) + Vector2(0.7 * turn, 0.0)
			main.travel.go(Vector3(near.x, 0.0, near.y))
		await _ticks(2)
		await _until(_idle)
	await _sync()
	await _frames(3)
	_expect(hits > 0, "o herói apanhou em viagem e ela continuou")
	_expect(not _hero()["alive"], "o golem derrubou o herói")
	_expect(main.travel.stats["cancelled"] - before["cancelled"] <= 1, "só a queda encerrou uma viagem: %d" % (main.travel.stats["cancelled"] - before["cancelled"]))
	_expect(_road() == null and main.travel.marker == null and not main.travel.pending(), "derrotado, não há viagem, marcador nem pedido guardado")
	var sent := _count("move-to")
	_click_screen(main.get_viewport().get_visible_rect().size / 2.0)
	await _settled_tick()
	_expect(_count("move-to") == sent and not main.travel.pending(), "caído, o clique não pede viagem")
	_expect(await _wait_for(func() -> bool: return _hero()["alive"], int(main.state["vitality"]["delay"]) + 30), "o herói voltou")
	await _sync()
	await _frames(3)
	var home := _at(_hero())
	await _ticks(30)
	await _sync()
	_expect(_road() == null and _at(_hero()) == home and not _hero()["moving"], "de volta, não retoma o caminho sozinho")
	travel_extra["hits_while_travelling"] = hits
	# LOTE055-B-R1: o ponto de retorno encosta num objeto de 0,41 m e o herói volta à altura dele. O primeiro clique, sem nenhuma
	# tecla antes, já o leva; depois, o outro lado do objeto, contornando-o.
	var height := float(_hero()["z"]) / UNIT
	_expect(height > 0.4, "o herói volta encostado no objeto: altura %.3f" % height)
	var crosses: int = main.travel.stats["crosses"]
	await _order(home + Vector2(0.0, -2.0))
	travel_extra["from_revival_point"] = {"x": home.x, "y": home.y, "z": height, "accepted": _road() != null}
	_expect(_road() != null and _goal().distance_to(home + Vector2(0.0, -2.0)) < 0.1 and main.travel.stats["crosses"] == crosses,
		"o primeiro clique depois da volta é aceito: %s %s" % [_goal(), main.rejections.slice(-1)])
	_expect(main.travel.marker != null, "e o destino ganha marcador")
	await _arrive("saindo do ponto de retorno")
	_expect(_at(_hero()).distance_to(home + Vector2(0.0, -2.0)) < 0.3 and float(_hero()["z"]) / UNIT < 0.1,
		"chegou, já no chão: %s, altura %.3f" % [_at(_hero()), float(_hero()["z"]) / UNIT])
	await _journey_to(home + Vector2(0.0, 1.2), "atrás do objeto")
	await _journey_to(Vector2(12.0, 41.0), "de volta ao acampamento")

func _save_and_resume() -> void:
	print("travel: salvar e carregar")
	var home := Vector2(12.0, 38.0)
	await _journey_to(Vector2(19.0, 39.0), "longe de onde se vai")
	await _send(home)
	await _ticks(20)
	await _sync_walk()
	main.last_error = ""
	_tap(KEY_F5, true)   # o slot pode ter o save convertido desta mesma suíte
	await _ticks(2)
	await _sync_walk()
	_expect(main.last_error.is_empty() and _road() != null, "salvo durante a viagem: " + main.last_error)
	await _arrive("primeira ida")
	for way in ["descartar", "tecla", "botão"]:
		_tap(KEY_F9)
		await _frames(2)
		await _sync()
		await _frames(3)
		_expect(main.last_error.is_empty() and _road() != null and bool(_road()["held"]), "%s: carregado suspenso (%s)" % [way, main.last_error])
		var at := _at(_hero())
		await _ticks(30)
		await _sync()
		_expect(_at(_hero()) == at and not _hero()["moving"], "%s: suspensa, não anda" % way)
		_expect(main.travel.window.visible and main.travel.marker != null and main.travel.marker.get_child_count() == 4 and "Viagem suspensa" in main.info.text,
			"%s: janela, marcador de pausa e texto" % way)
		_expect(_said("Viagem carregada e suspensa"), "o carregamento é anunciado")
		var sent := _count("move-to")
		match way:
			"descartar":
				await _shoot("travel-4-suspensa")
				await _key_once(KEY_X)
				_expect(_road() == null and main.travel.marker == null and not main.travel.window.visible, "X descarta")
			"tecla":
				await _key_once(KEY_Y)
				await _sync_walk()
				_expect(_road() == null or not bool(_road()["held"]), "Y retoma")
				await _arrive("retomada pela tecla")
				_expect(_at(_hero()).distance_to(home) < 0.3 and not main.travel.window.visible, "chegou depois de retomar")
			"botão":
				var row: Node = main.travel.window.body.get_child(1)
				await _hit(row.get_child(0))
				await _settled_tick()
				_expect(_count("move-to") == sent, "o botão da janela não clica no chão atrás dele")
				await _arrive("retomada pelo botão")
				_expect(_at(_hero()).distance_to(home) < 0.3, "chegou pelo botão")

func _many_clicks() -> void:
	print("travel: cliques seguidos")
	await _ticks(main.travel.spacing)
	await _settle_camera()
	var one := _at(_hero()) + Vector2(3.0, 0.0)
	var two := _at(_hero()) + Vector2(1.5, -2.5)   # ao lado da árvore alta, não atrás dela: o clique acerta o que está à vista
	var sent := _count("move-to")
	for i in 20:
		_click_ground(one if i % 2 == 0 else two)
	await _ticks(main.travel.spacing * 3)
	await _sync_walk()
	_expect(_count("move-to") - sent == 2, "vinte cliques num instante viram dois pedidos: %d" % (_count("move-to") - sent))
	_expect(_goal().distance_to(two) < 0.1, "vale o último clique: %s" % _goal())
	travel_extra["burst_20_clicks_requests"] = _count("move-to") - sent

	sent = _count("move-to")
	var ticks := 90
	var home := _at(_hero())
	for i in ticks:
		main.travel.go(Vector3(home.x + (1.5 if i % 2 == 0 else -1.5), 0.0, home.y))
		await _ticks(1)
	await _ticks(main.travel.spacing * 2)
	await _sync_walk()
	var requests := _count("move-to") - sent
	_expect(requests <= ticks / main.travel.spacing + 2 and requests > 2, "um clique por tick durante %d ticks: %d pedidos" % [ticks, requests])
	travel_extra["storm_90_ticks_requests"] = requests

	# Uma ordem posterior descarta o destino que ainda não saiu.
	await _ticks(main.travel.spacing)
	await _sync_walk()
	sent = _count("move-to")
	main.travel.go(Vector3(home.x + 2.0, 0.0, home.y))
	main.travel.go(Vector3(home.x - 2.0, 0.0, home.y))
	_tap(KEY_X)
	await _ticks(main.travel.spacing * 3)
	await _sync()
	_expect(_count("move-to") - sent == 1 and _road() == null, "cancelar depois de clicar: o segundo destino não sai (%d)" % (_count("move-to") - sent))

# Com o relógio do motor, como no jogo: quantas correções a previsão faz numa viagem e quanto elas duram.
func _real_clock() -> void:
	print("travel: relógio real")
	await _journey_to(Vector2(12.0, 41.0), "antes da medição")
	var costs: Array[float] = []
	await _settle_camera()
	for offset in [Vector2(2, -3), Vector2(-3, -2), Vector2(4, 1), Vector2(-1, -5)]:
		var at: Vector2 = main.camera.unproject_position(_ground(_at(_hero()) + offset))
		var started := Time.get_ticks_usec()
		main.travel.ground_at(at)
		costs.append((Time.get_ticks_usec() - started) / 1000.0)
	main.corrections.clear()
	main.correction_ms.clear()
	var fixes: int = main.predictor.driven_fixes
	var compared: int = main.predictor.compared
	var began := Time.get_ticks_msec()
	main.manual = false
	for spot in [Vector2(15.6, 34.4), Vector2(15.6, 29.4), Vector2(12.0, 41.0)]:
		main.travel.go(Vector3(spot.x, 0.0, spot.y))
		_expect(await _until(func() -> bool: return _road() != null and _goal().distance_to(spot) < 0.01, 10000), "relógio real: viajando para %s" % spot)
		_expect(await _until(func() -> bool: return _road() == null, 30000), "relógio real: chegou a %s" % spot)
	await _frames(30)
	var seconds := (Time.get_ticks_msec() - began) / 1000.0
	main.manual = true
	await _sync()
	var sizes: Array = main.corrections.duplicate()
	var spans: Array = main.correction_ms.duplicate()
	sizes.sort()
	spans.sort()
	travel_extra["real_clock"] = {"seconds": snappedf(seconds, 0.1), "replies": main.predictor.compared - compared, "driven_fixes": main.predictor.driven_fixes - fixes,
		"corrections": sizes.size(), "correction_m_median": _middle(sizes), "correction_m_max": sizes[-1] if not sizes.is_empty() else 0.0,
		"correction_ms_median": _middle(spans), "correction_ms_max": spans[-1] if not spans.is_empty() else 0.0}
	travel_extra["ground_at_ms_max"] = costs.max()
	travel_extra["stats"] = main.travel.stats
	travel_extra["divergences"] = main.predictor.divergences
	print("travel: ", JSON.stringify(travel_extra))

func _middle(sorted: Array) -> float:
	return 0.0 if sorted.is_empty() else float(sorted[sorted.size() / 2])
