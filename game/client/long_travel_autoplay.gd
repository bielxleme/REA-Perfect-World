extends "res://region_map_autoplay.gd"
# Verificação do LOTE058-B no cliente (navegação de longa distância, 0.17.0). Os ticks são chamados aqui (main.manual), sem
# relógio, menos na medição final. Quem aceita ou recusa o destino é o Core; aqui se confere o que o cliente mostra e pede.
#
# --suite long-travel (cenário padrão da região, 0.17.0; requer --saves): contrato e slots; recusas e encerramento "exhausted";
#   destinos além de 30 m pelo mapa regional e pelo minimapa; alcance real do clique no chão; troca e cancelamento; salvar e
#   retomar num percurso longo; limites menores (cenário temporário) para as recusas que o Vale não produz; ordem de busca do
#   F7 e --legacy-slot; e um percurso com o relógio do motor.
#   Com --legacy-save 1 o banco é uma cópia do que a suíte "travel" deixou: começa pelo F7 sobre o save 0.15.0 de "travel".
#   Os arquivos temporários (<report>.tight.json, .tight.db e .chain.db) ficam ao lado do relatório.

const CAMP := Vector2(12.0, 40.0)
const FAR := Vector2(48.0, 40.0)          # 36 m do acampamento: além dos 30 m do 0.16.0
const OUTSIDE := Vector2(0.75, 0.75)      # a borda atrás do paredão: ninguém chega andando
const DETOURS := [Vector2(15.6, 29.4), Vector2(16.0, 28.0), Vector2(14.0, 27.0), Vector2(18.0, 30.0), Vector2(20.0, 29.0)]

var long_extra := {}

func _extra() -> Dictionary:
	var base := super()
	base["long_travel"] = long_extra
	return base

func _suite(suite: String) -> void:
	match suite:
		"long-travel":
			await _long_suite()
		"background-window":
			await _background_window()
		_:
			await super(suite)

func _background_measure(label: String, duration: int) -> void:
	var start := Time.get_ticks_msec()
	var tick := int(main.state["tick"])
	var drawn := Engine.get_frames_drawn()
	var latency_start: int = main.advance_ms.size()
	var corrections_start: int = main.corrections.size()
	await _wait_ms(duration)
	var elapsed := Time.get_ticks_msec() - start
	var delta := int(main.state["tick"]) - tick
	long_extra[label] = {"seconds": elapsed / 1000.0, "ticks": delta,
		"ticks_per_second": delta * 1000.0 / maxf(elapsed, 1), "drawn": Engine.get_frames_drawn() - drawn,
		"host_ms": main.advance_ms.slice(latency_start), "corrections": main.corrections.slice(corrections_start),
		"mode": main.get_window().mode, "focused": main.get_window().has_focus(), "background": main.background,
		"rendering": RenderingServer.render_loop_enabled, "muted": AudioServer.is_bus_mute(0)}
	_expect(delta >= duration * 0.025 and delta <= elapsed * 0.031 + 4, label + ": cadência de ticks")

func _background_window() -> void:
	_expect(DisplayServer.get_name() != "headless", "janela real obrigatória")
	if DisplayServer.get_name() == "headless":
		return
	var root := main.get_window() as Window
	root.grab_focus()
	_expect(await _until(func(): return root.has_focus() and not main.background, 5000), "janela em foco")
	main.manual = false
	_expect(not main.pause_overlay.visible, "indicador oculto durante execução")
	await _background_measure("foreground", 3000)
	_expect(main.command("move-to", _order_of(FAR)), "viagem solicitada antes da minimização")
	_expect(await _until(func(): return not main.predictor.route.is_empty(), 5000), "viagem confirmada")
	# Outra janela nativa permite perda de foco real, independentemente de notificações sintéticas.
	root.gui_embed_subwindows = false
	var other := Window.new()
	other.title = "REA background probe"
	other.size = Vector2i(300, 120)
	root.add_child(other)
	other.show()
	other.grab_focus()
	_expect(await _until(func(): return not root.has_focus() and main.background, 5000), "perda de foco real")
	_expect(not main.pause_overlay.visible, "indicador oculto sem foco durante execução")
	_expect(not main.command("cancel"), "entrada bloqueada sem foco")
	await _background_measure("unfocused", 3000)
	_expect(not RenderingServer.render_loop_enabled and AudioServer.is_bus_mute(0), "renderização reduzida e áudio mudo")
	other.hide()
	other.queue_free()
	root.grab_focus()
	_expect(await _until(func(): return root.has_focus() and not main.background, 5000), "foco restaurado")
	root.mode = Window.MODE_MINIMIZED
	_expect(await _until(func(): return root.mode == Window.MODE_MINIMIZED and main.background, 5000), "minimização real")
	await _background_measure("minimized", 4000)
	root.mode = Window.MODE_WINDOWED
	await _wait_ms(700)
	root.grab_focus()
	_expect(await _until(func(): return root.has_focus() and not main.background, 5000), "janela restaurada")
	await _wait_ms(350)
	root.grab_focus()
	_expect(await _until(func(): return root.has_focus() and not main.background, 5000), "foco estabilizado")
	await _background_measure("restored", 3000)
	_expect(main.predictor.route.is_empty(), "viagem concluída durante a continuidade")
	_expect(RenderingServer.render_loop_enabled and not AudioServer.is_bus_mute(0), "renderização e áudio restaurados")
	_tap(KEY_PAUSE)
	await _wait_ms(350)
	var tick := int(main.state["tick"])
	await _wait_ms(350)
	_expect(main.paused and int(main.state["tick"]) == tick, "pausa voluntária")
	_tap(KEY_PAUSE)
	await _wait_ms(350)
	_expect(not main.paused and int(main.state["tick"]) > tick, "retomada voluntária")
	_tap(KEY_P)
	await _wait_ms(350)
	tick = int(main.state["tick"])
	await _wait_ms(350)
	_expect(main.paused and int(main.state["tick"]) == tick, "pausa voluntária com P")
	_expect(main.pause_overlay.visible, "indicador visível em pausa")
	for size in [Vector2i(800, 600), Vector2i(1152, 648), Vector2i(1920, 1080)]:
		root.size = size
		await _frames(3)
		var panel: Control = main.pause_overlay
		_expect(panel.visible and panel.size.x >= 1 and panel.size.y >= 1, "indicador em resolução %s" % size)
	root.mode = Window.MODE_MINIMIZED
	_expect(await _until(func(): return root.mode == Window.MODE_MINIMIZED and main.background, 5000), "pausa minimizada")
	_expect(main.paused and main.pause_overlay.visible, "pausa preservada minimizada")
	root.mode = Window.MODE_WINDOWED
	await _wait_ms(700)
	root.grab_focus()
	_expect(await _until(func(): return root.has_focus() and not main.background, 5000), "pausa restaurada")
	_expect(main.paused and main.pause_overlay.visible, "indicador preservado após restauração")
	_tap(KEY_P)
	await _wait_ms(350)
	_expect(not main.paused and not main.pause_overlay.visible and int(main.state["tick"]) > tick, "retomada voluntária com P")
	main.manual = true
	_expect(main.predictor.divergences == 0, "nenhuma divergência de previsão")
	print("background-window: ", JSON.stringify(long_extra))

func _long_suite() -> void:
	DisplayServer.window_set_flag(DisplayServer.WINDOW_FLAG_MOUSE_PASSTHROUGH, true)
	await _resize(SIZES[0])
	await _until(_idle)
	await _sync()
	await _frames(3)
	main.yaw = 0.0
	_long_opening()
	if main.options.has("legacy-save"):
		await _long_migration()
	await _long_refusals()
	await _long_destinations()
	await _long_reach()
	await _long_replace_and_cancel()
	await _long_saves()
	await _long_limits()
	await _long_chain()
	await _long_real_clock()
	_expect(main.uncertain.is_empty() and main.bridge.ready(), "o Core ficou disponível até o fim")
	_expect(main.predictor.divergences == 0, "nenhuma divergência sem condução do Core: %d" % main.predictor.divergences)
	long_extra["stats"] = main.travel.stats
	print("long-travel: ", JSON.stringify(long_extra))

# --- Apoio ---

func _order_of(spot: Vector2) -> Dictionary:
	return {"x": roundi(spot.x * UNIT), "y": roundi(spot.y * UNIT)}

func _long_arrive(label: String) -> void:
	await _arrive(label, 2400)

# Outro host, sobre outro cenário ou outro banco, pela própria reconexão do jogo (F2).
func _rehost(path: String, db: String) -> void:
	main.scenario = path
	main.saves = db
	_tap(KEY_F2)
	_expect(await _until(func() -> bool: return _idle() and main.quest_layer != null and not main.views.is_empty(), 30000), "host novo")
	await _sync()
	await _frames(6)

func _fresh(path: String) -> String:
	for suffix in ["", "-wal", "-shm", "-journal"]:
		if FileAccess.file_exists(path + suffix):
			DirAccess.remove_absolute(path + suffix)
	return path

# Nada é reenviado sozinho depois de uma resposta.
func _no_resend(label: String) -> void:
	var sent := _count("move-to") + _count("resume-travel")
	await _ticks(main.travel.spacing * 3)
	await _sync_walk()
	_expect(_count("move-to") + _count("resume-travel") == sent and not main.travel.pending(), label + ": nada é reenviado")

# Recusado sobre um lugar: o X com o motivo, a ordem anterior intacta e nenhum reenvio.
func _refused_place(spot: Vector2, code: String, label: String) -> void:
	var marker: Node3D = main.travel.marker
	var goal := _goal()
	await _send(spot)
	_refused_with([code], label)
	_expect(_goal() == goal and main.travel.marker == marker, "%s: a ordem anterior continua: %s -> %s" % [label, goal, _goal()])
	var mark: String = main.travel.SHORT.get(code, main.travel.REASONS[code])
	_expect(main.travel.rejected.get("reason", "") == mark and _said(main.travel.REASONS[code]), "%s: X e mensagem próprios: %s" % [label, main.travel.rejected])
	await _no_resend(label)

# --- Contrato e slots ---

func _long_opening() -> void:
	print("long-travel: abertura")
	_expect(main.bridge.version == "0.17.0" and main.travelling and main.trading and main.slot == "long-travel" and main.legacy_slot == "travel"
		and main.autosave_slot == "long-travel-autosave", "contrato %s, slot %s, migra de %s, autosave %s" % [main.bridge.version, main.slot, main.legacy_slot, main.autosave_slot])
	_expect("clique anda" in main._help_text() and "I inventário" in main._help_text(), "ajuda: " + main._help_text())
	var rules: Dictionary = main._read_json(main.scenario)["travel"]
	_expect(int(rules["range"]) == 80_000_000 and int(rules["search"]) == 8000, "limites do cenário: %s" % rules)
	_expect(_map().window != null and _map().window.visible, "o minimapa começa à vista")
	var font := ThemeDB.fallback_font
	for code: String in main.travel.REASONS:
		if code in main.travel.NOT_THE_PLACE or code == "NOTHING_TO_RESUME":
			continue
		var mark: String = main.travel.SHORT.get(code, main.travel.REASONS[code])
		var wide := font.get_string_size(mark, HORIZONTAL_ALIGNMENT_LEFT, -1, _map().view.LABEL_SIZE).x
		_expect(wide <= _map().SIDE - 4.0, "o motivo cabe no minimapa: %s (%.0f px)" % [mark, wide])

# --- F9 e F7 sobre o banco do 0.16.0 ---

func _long_migration() -> void:
	print("long-travel: migração")
	await _file_key(KEY_F9)
	_expect(main.last_error == "SAVE_NOT_FOUND" and _said("sem save em \"long-travel\"") and not _said("F7 converteu"), "o F9 não migra sozinho: %s" % [main.messages.slice(-3)])
	await _file_key(KEY_F7)
	_expect(main.last_error.is_empty() and main.last_save.get("migratedFrom", "") == "travel" and main.last_save.get("slot", "") == "long-travel",
		"F7 converte o save de \"travel\", que vem antes do da mercadora: %s %s" % [main.last_error, main.last_save])
	_expect(_said("F7 converteu uma cópia do save \"travel\" para \"long-travel\""), "e diz de onde saiu: %s" % [main.messages.slice(-3)])
	long_extra["migrated_from"] = main.last_save.get("migratedFrom", "")
	_expect(_road() != null and bool(_road()["held"]) and main.travel.window.visible, "a viagem em andamento chega suspensa")
	var goal := _goal()
	await _key_once(KEY_Y)
	await _sync_walk()
	await _long_arrive("retomada do save convertido")
	_expect(_at(_hero()).distance_to(goal) < 0.3, "chegou ao destino do save: %.2f m" % _at(_hero()).distance_to(goal))
	await _file_key(KEY_F7)
	_expect(main.last_error == "SAVE_CONFLICT" and _said("nunca sobrescreve"), "o segundo F7 não sobrescreve: %s" % [main.messages.slice(-3)])
	await _file_key(KEY_F9)
	_expect(main.last_error.is_empty() and _road() != null and bool(_road()["held"]) and _goal().distance_to(goal) < 0.01, "o save convertido continua como estava")
	await _key_once(KEY_X)
	await _key_once(KEY_R)
	await _file_key(KEY_R)
	_expect(_road() == null and main.travel.marker == null, "reiniciado, sem viagem")

# --- Recusas e encerramentos ---

func _long_refusals() -> void:
	print("long-travel: recusas")
	var tessa := Vector2.ZERO
	for npc: Dictionary in main.state["lore"]["npcs"]:
		if npc["id"] == "tessa":
			tessa = Vector2(float(npc["x"]), float(npc["y"])) / UNIT
	await _journey_to(Vector2(19.0, 39.0), "antes das recusas")
	await _send(FAR)   # uma viagem longa em andamento, que nenhuma recusa pode tocar
	await _refused_place(tessa, "DESTINATION_BLOCKED", "em cima da mercadora")
	await _refused_place(OUTSIDE, "NO_ROUTE", "atrás do paredão")
	await _long_arrive("depois das recusas")

	# Dois pedidos no mesmo tick: o host atende um. Sem X, sem reenvio, e a ordem atendida vale.
	await _until(func() -> bool: return main.travel.rejected.is_empty(), 5000)
	await _ticks(main.travel.spacing)
	await _sync_walk()
	var crosses: int = main.travel.stats["crosses"]
	var first := Vector2(19.0, 39.0)
	main.command("move-to", _order_of(first))
	main.command("move-to", _order_of(Vector2(20.0, 36.0)))
	await _settled_tick()
	_refused_with(["ROUTE_BUDGET"], "dois pedidos no mesmo tick")
	_expect(_goal().distance_to(first) < 0.01 and main.travel.marker != null, "vale o primeiro: %s" % _goal())
	_expect(main.travel.stats["crosses"] == crosses and main.travel.rejected.is_empty() and _said("muitos pedidos de rota"),
		"sem X no destino, com a mensagem: %s" % [main.messages.slice(-2)])
	await _no_resend("ROUTE_BUDGET")
	await _key_once(KEY_X)

	main.command("resume-travel")
	await _settled_tick()
	_refused_with(["NOTHING_TO_RESUME"], "retomar sem viagem suspensa")
	_expect(_said("recusado: retomada, nenhuma viagem suspensa") and main.travel.stats["crosses"] == crosses, "só a mensagem: %s" % [main.messages.slice(-2)])

	# ENTITY_DEFEATED (a queda entre o clique e o tick) e o fim "exhausted" não se provocam no Vale: a apresentação é
	# conferida com a resposta montada aqui; o Core e o host têm os próprios testes (tools/test_long_travel.py).
	main.travel.refused({"type": "move-to", "x": 0, "y": 0}, "ENTITY_DEFEATED")
	_expect(_said("o personagem está derrotado") and main.travel.stats["crosses"] == crosses, "derrotado: só a mensagem")
	var exhausted: int = main.travel.stats["exhausted"]
	main.travel.event({"type": "travelended", "entity": main.hero_id, "reason": "exhausted"})
	_expect(main.travel.stats["exhausted"] == exhausted + 1 and _said("Viagem encerrada: busca no limite"), "fim por busca no limite: %s" % [main.messages.slice(-1)])
	main.travel.event({"type": "travelheld", "entity": main.hero_id, "problem": "SEARCH_EXHAUSTED"})
	_expect(_said("Viagem carregada e suspensa (busca no limite"), "e o aviso da viagem suspensa: %s" % [main.messages.slice(-1)])
	long_extra["synthetic"] = ["ENTITY_DEFEATED", "travelended exhausted", "travelheld SEARCH_EXHAUSTED"]

# --- Além dos 30 m ---

func _long_destinations() -> void:
	print("long-travel: destinos longos")
	await _journey_to(CAMP, "no acampamento")
	await _show_big()
	await _zoom(0)
	await _settle_camera()
	var from := _at(_hero())
	_click_big(FAR)
	await _answered()
	_expect(_road() != null and _goal().distance_to(FAR) < 0.6 and from.distance_to(_goal()) > 30.0, "mapa regional: %.1f m, %s" % [from.distance_to(_goal()), main.rejections.slice(-1)])
	_expect(not main.travel.marked.is_empty() and _big()._seen.has(main.travel.marked), "marcado no mapa regional")
	long_extra["region_map_m"] = snappedf(from.distance_to(_goal()), 0.1)
	await _shoot("long-travel-1-mapa")
	await _close_big()
	await _long_arrive("pelo mapa regional")

	await _level(2)
	from = _at(_hero())
	await _map_order(CAMP)
	_expect(_road() != null and _goal().distance_to(CAMP) < 0.6 and from.distance_to(_goal()) > 30.0, "minimapa: %.1f m, %s" % [from.distance_to(_goal()), main.rejections.slice(-1)])
	long_extra["minimap_m"] = snappedf(from.distance_to(_goal()), 0.1)
	await _long_arrive("pelo minimapa")
	_expect(_at(_hero()).distance_to(CAMP) < 1.0, "de volta ao acampamento")
	await _level(1)

# --- Até onde o clique no chão alcança ---

# Um pixel em que o clique é do chão (e não de uma janela, do HUD, de um personagem ou de uma criatura).
func _open_ground(at: Vector2) -> bool:
	if main.travel._over_hud(at) or not main.aim_at(at).is_empty():   # LOTE061: nem item, criatura ou personagem sob o ponto
		return false
	for id: String in main.windows.windows:
		var window: Control = main.windows.windows[id]
		if window.visible and window.get_global_rect().has_point(at):
			return false
	return true

# Os pontos do terreno à vista, do mais distante do personagem ao mais próximo: [metros, pixel, ponto].
func _visible_ground() -> Array:
	var screen: Rect2 = main.get_viewport().get_visible_rect()
	var from := _at(_hero())
	var found := []
	for y in range(6, int(screen.size.y) - 6, 12):
		for x in range(6, int(screen.size.x) - 6, 12):
			var at := Vector2(x, y)
			if not _open_ground(at):
				continue
			var hit: Variant = main.travel.ground_at(at)
			if hit == null:
				continue
			var spot := Vector2(hit.x, hit.z)
			if Rect2(4.5, 4.5, 47.0, 47.0).has_point(spot):   # dentro do anel de penhasco
				found.append([from.distance_to(spot), at, spot])
	found.sort_custom(func(a: Array, b: Array) -> bool: return a[0] > b[0])
	return found

func _long_reach() -> void:
	print("long-travel: alcance do clique")
	await _journey_to(Vector2(24.0, 38.0), "no meio do vale")
	var reach := []
	for zoom in [9.0, 16.0]:
		for yaw in [0.0, PI / 2.0, PI, -PI / 2.0]:
			main.zoom = zoom
			main.yaw = yaw
			await _frames(90)
			var found := _visible_ground()
			var row := {"zoom": zoom, "yaw": snappedf(yaw, 0.01), "visible_m": 0.0, "accepted_m": 0.0, "refused": []}
			var tried := []
			for entry: Array in found:
				if tried.size() >= 8:
					break
				if tried.any(func(spot: Vector2) -> bool: return spot.distance_to(entry[2]) < 1.5):
					continue
				tried.append(entry[2])
				await _ticks(main.travel.spacing)
				var errors: int = main.rejections.size()
				_click_screen(entry[1])
				await _answered()
				if _road() != null and _goal().distance_to(entry[2]) < 0.1:
					row["accepted_m"] = snappedf(entry[0], 0.1)
					await _key_once(KEY_X)
					break
				row["refused"].append_array(main.rejections.slice(errors))
			row["visible_m"] = 0.0 if found.is_empty() else snappedf(found[0][0], 0.1)
			reach.append(row)
			_expect(row["accepted_m"] > 0.0, "zoom %.0f, câmera %.2f: algum ponto distante à vista é aceito: %s" % [zoom, yaw, row])
			_expect(not "OUT_OF_RANGE" in row["refused"], "no Vale o Core não recusa nada à vista por distância: %s" % [row["refused"]])
	long_extra["ground_click"] = reach
	main.zoom = 9.0
	main.yaw = 0.0
	await _frames(90)

# --- Troca e cancelamento num percurso longo ---

func _long_replace_and_cancel() -> void:
	print("long-travel: troca e cancelamento")
	await _journey_to(CAMP, "antes de trocar")
	await _send(FAR)
	await _ticks(20)
	await _sync_walk()
	var cancelled: int = main.travel.stats["cancelled"]
	var near := Vector2(20.0, 38.0)
	await _send(near)
	_expect(_goal().distance_to(near) < 0.01 and Vector2(main.travel.marker.position.x, main.travel.marker.position.z).distance_to(near) < 0.001, "o destino longo é trocado")
	_expect(main.travel.stats["cancelled"] == cancelled, "trocar não encerra a viagem")
	for way in [[KEY_X, "X"], [KEY_W, "tecla de movimento"]]:
		await _ticks(main.travel.spacing)
		await _send(FAR)
		await _ticks(10)
		await _sync_walk()
		_expect(_road() != null, "viajando antes de %s" % way[1])
		var before: int = main.travel.stats["cancelled"]
		_key(way[0], true)
		await _frames(1)
		await _ticks(3)
		_key(way[0], false)
		await _frames(1)
		await _ticks(4)
		await _sync()
		_expect(_road() == null and main.travel.marker == null and main.travel.stats["cancelled"] == before + 1, "%s cancela a viagem longa" % way[1])

# --- Salvar e carregar num percurso longo ---

# Do toque na tecla até a resposta do host, em milissegundos.
func _timed(key: Key, shift := false) -> int:
	_expect(await _until(_idle), "o Core não respondeu")
	main.last_error = ""
	var began := Time.get_ticks_msec()
	_tap(key, shift)
	_expect(await _until(_idle, 30000), "resposta do save")
	var spent := Time.get_ticks_msec() - began
	await _frames(2)
	await _sync_walk()
	await _frames(2)
	return spent

func _long_saves() -> void:
	print("long-travel: salvar e carregar")
	await _journey_to(CAMP, "antes de salvar")
	await _send(FAR)
	_expect(await _wait_for(func() -> bool: return _at(_hero()).x > 30.0, 900), "a meio caminho")
	await _sync_walk()
	var save_ms: int = await _timed(KEY_F5, true)
	_expect(main.last_error.is_empty() and _road() != null and main.last_save.get("slot", "") == "long-travel", "salvo a meio do percurso: " + main.last_error)
	var saved_at := _at(_hero())
	var saved_tick := int(main.state["tick"])
	await _long_arrive("primeira ida")
	var load_ms := []
	for way in ["descartar", "retomar"]:
		load_ms.append(await _timed(KEY_F9))
		_expect(main.last_error.is_empty() and _road() != null and bool(_road()["held"]) and _goal().distance_to(FAR) < 0.01, "%s: carregado suspenso (%s)" % [way, main.last_error])
		var at := _at(_hero())
		await _ticks(30)
		await _sync()
		_expect(_at(_hero()) == at and at.distance_to(saved_at) < 0.5 and main.travel.window.visible, "%s: suspensa, não anda: %s" % [way, at])
		if way == "descartar":
			await _key_once(KEY_X)
			_expect(_road() == null and main.travel.marker == null and not main.travel.window.visible, "X descarta")
		else:
			await _key_once(KEY_Y)
			await _sync_walk()
			await _long_arrive("retomada")
			_expect(_at(_hero()).distance_to(FAR) < 0.3, "chegou depois de retomar")
	long_extra["save"] = {"tick": saved_tick, "f5_ms": save_ms, "f9_ms": load_ms}
	await _file_key(KEY_F6)
	_expect(main.last_error == "SAVE_NOT_FOUND" and _said("nenhum autosave encontrado em \"long-travel-autosave\""), "F6 olha o autosave do 0.17.0: %s" % [main.messages.slice(-2)])

# --- Recusas que o Vale não produz com 80 m e 8000 ---

func _long_limits() -> void:
	print("long-travel: limites menores")
	var scenario: String = main.scenario
	var saves: String = main.saves
	var text := FileAccess.get_file_as_string(scenario)
	var tight := text.replace("\"range\": 80000000", "\"range\": 20000000").replace("\"search\": 8000", "\"search\": 64")
	_expect("\"range\": 20000000" in tight and "\"search\": 64" in tight, "cenário temporário com limites menores")
	var path := str(main.options["report"]) + ".tight.json"
	var file := FileAccess.open(path, FileAccess.WRITE)
	file.store_string(tight)
	file.close()
	await _rehost(path, _fresh(str(main.options["report"]) + ".tight.db"))

	var from := _at(_hero())
	var going := false
	for spot: Vector2 in [Vector2(24.0, 40.0), Vector2(24.0, 38.0), Vector2(12.0, 30.0), Vector2(20.0, 38.0)]:
		await _send(spot)
		going = _road() != null and _goal().distance_to(spot) < 0.01
		if going:
			break
		await _ticks(main.travel.spacing)
	_expect(going and _goal().distance_to(from) > 6.0, "uma viagem em andamento com os limites menores: %s" % _goal())
	await _refused_place(FAR, "OUT_OF_RANGE", "além de 20 m")
	var hard := Vector2.ZERO
	var goal := _goal()
	var marker: Node3D = main.travel.marker
	for spot: Vector2 in DETOURS:
		await _ticks(main.travel.spacing)
		await _send(spot)
		if main.rejections[-1] == "SEARCH_EXHAUSTED":
			hard = spot
			break
		goal = _goal()
		marker = main.travel.marker
	_expect(hard != Vector2.ZERO, "um destino com desvio esgota a busca de 64 células: %s" % [main.rejections.slice(-3)])
	_expect(_goal() == goal and main.travel.marker == marker, "a ordem anterior continua depois da busca no limite: %s" % _goal())
	_expect(main.travel.rejected.get("reason", "") == "busca no limite" and _said("busca no limite: caminho não achado (pode existir)"),
		"X curto e mensagem inteira: %s" % main.travel.rejected)
	await _shoot("long-travel-2-busca")
	await _no_resend("SEARCH_EXHAUSTED")
	long_extra["search_exhausted_at"] = [hard.x, hard.y]
	await _rehost(scenario, saves)
	_expect(main.bridge.version == "0.17.0" and main.slot == "long-travel", "de volta ao cenário: %s %s" % [main.bridge.version, main.slot])

# --- A ordem em que o F7 procura, e --legacy-slot ---

func _long_chain() -> void:
	print("long-travel: ordem do F7")
	var scenario: String = main.scenario
	var saves: String = main.saves
	var db := _fresh(str(main.options["report"]) + ".chain.db")
	await _rehost(ProjectSettings.globalize_path("res://region-merchant-scenario.json"), db)
	_expect(main.bridge.version == "0.15.0" and main.slot == "merchant", "um save só da mercadora: %s %s" % [main.bridge.version, main.slot])
	await _file_key(KEY_F5)
	_expect(main.last_error.is_empty() and main.last_save.get("slot", "") == "merchant", "salvo: " + main.last_error)
	await _rehost(scenario, db)
	_expect(main.slot == "long-travel" and main.legacy_slot == "travel", "de volta ao começo da busca")
	await _file_key(KEY_F7)
	_expect(main.last_save.get("migratedFrom", "") == "merchant" and main.legacy_slot == "merchant", "sem \"travel\" nem \"travel-autosave\", o F7 usa \"merchant\": %s %s" % [main.legacy_slot, main.last_save])
	_expect(_said("F7 tenta o save \"travel-autosave\"") and _said("F7 tenta o save \"merchant\"") and _said("F7 converteu uma cópia do save \"merchant\""),
		"a ordem aparece nas mensagens: %s" % [main.messages])

	# Com --legacy-slot, só ele: nada de procurar outro.
	main.options["legacy-slot"] = "vazio"
	main.legacy_slot = "vazio"
	main.slot = "outro"
	main.messages.clear()
	await _file_key(KEY_F7)
	_expect(main.legacy_slot == "vazio" and _said("não há save em \"vazio\"") and not _said("F7 tenta"), "--legacy-slot vazio: sem alternativas: %s" % [main.messages])
	main.legacy_slot = "merchant"
	main.options["legacy-slot"] = "merchant"
	await _file_key(KEY_F7)
	_expect(main.last_error.is_empty() and main.last_save.get("migratedFrom", "") == "merchant" and main.last_save.get("slot", "") == "outro", "--legacy-slot escolhe a origem: %s" % main.last_save)
	main.options.erase("legacy-slot")
	main.slot = "long-travel"
	await _rehost(scenario, saves)

# --- Com o relógio do motor ---

func _long_real_clock() -> void:
	print("long-travel: relógio real")
	await _journey_to(CAMP, "antes da medição")
	main.corrections.clear()
	main.correction_ms.clear()
	var compared: int = main.predictor.compared
	var began := Time.get_ticks_msec()
	var from := _at(_hero())
	main.manual = false
	main.travel.go(Vector3(FAR.x, 0.0, FAR.y))
	_expect(await _until(func() -> bool: return _road() != null and _goal().distance_to(FAR) < 0.01, 10000), "relógio real: viajando")
	_expect(await _until(func() -> bool: return _road() == null, 60000), "relógio real: chegou")
	await _frames(30)
	var seconds := (Time.get_ticks_msec() - began) / 1000.0
	main.manual = true
	await _sync()
	_expect(_at(_hero()).distance_to(FAR) < 0.3, "chegou a %.2f m" % _at(_hero()).distance_to(FAR))
	var sizes: Array = main.corrections.duplicate()
	sizes.sort()
	long_extra["real_clock"] = {"meters": snappedf(from.distance_to(FAR), 0.1), "seconds": snappedf(seconds, 0.1), "replies": main.predictor.compared - compared,
		"corrections": sizes.size(), "correction_m_max": sizes[-1] if not sizes.is_empty() else 0.0}
