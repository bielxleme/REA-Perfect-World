extends "res://crafting_autoplay.gd"
# Verificação do LOTE061 no cliente: clique, seleção e identidade dos personagens. Os ticks são chamados aqui (main.manual), sem
# relógio. Só apresentação e pedidos: quem abre a conversa e confere o alcance é o Core. Os cliques e o cursor são de verdade,
# pelo viewport; sem janela, o desenho do destaque e da aparência não é conferido com os olhos.
#
# --suite npc (cenário padrão da região, 0.18.0; requer --saves): o avental do artesão sem mudar o cenário; o símbolo próprio nos
#   mapas e no filtro; o destaque igual ao clique nos cinco personagens (corpo e nome); Tessa e Caio, vizinhos, de vários lados;
#   longe, a ida até o alcance e a conversa na chegada, com troca de alvo, cancelamento, T, pausa, foco, derrota, resposta perdida,
#   save e recusas de destino (D61-02 revisado); só o aviso com o clique para andar desligado; o fim sem caminho ou com a busca
#   no limite; item e criatura sob o HUD; nada através da conversa, do aviso e do rastreador; item no chão antes de personagem; a disputa determinística; a viagem
#   interrompida pelo clique ao alcance (D61-01) e a suspensa preservada; pausa, segundo plano, confirmação e câmera girando; e o
#   0.12.0, sem viagem. Os arquivos temporários (<report>.<nome>.db) ficam ao lado do relatório.

const NpcPickerScript := preload("res://npc_picker.gd")
const MapCanvasScript := preload("res://map_canvas.gd")
const SPOTS := {"ilda": Vector2(10.6, 42.2), "bento": Vector2(17.7, 36.8), "dalva": Vector2(15.4, 42.4), "tessa": Vector2(12.0, 45.0),
	"caio": Vector2(14.2, 46.3)}
const BETWEEN := [Vector2(14.2, 46.3), Vector2(13.9, 44.9), Vector2(13.6, 46.9)]   # ao alcance da Tessa e do Caio
const ROAD_END := Vector2(24.0, 38.0)                                              # destino de viagem fora do povoado
const HALFWAY := Vector2(14.5, 39.5)                                               # à vista do batedor e fora do alcance dele
const BEYOND := Vector2(19.0, 48.3)                                                # além do artesão, em linha com a mercadora
const ASIDE := Vector2(8.0, 170.0)                                                 # a conversa fora do caminho dos cliques

var npc_extra := {"clicks": 0, "hovers": 0}

func _extra() -> Dictionary:
	var base := super()
	npc_extra["approach"] = main.approach.stats
	base["npc"] = npc_extra
	return base

func _suite(suite: String) -> void:
	match suite:
		"npc":
			await _npc_suite()
		_:
			await super(suite)

func _npc_suite() -> void:
	DisplayServer.window_set_flag(DisplayServer.WINDOW_FLAG_MOUSE_PASSTHROUGH, true)
	await _resize(SIZES[0])
	await _until(_idle)
	await _sync()
	await _frames(3)
	main.yaw = 0.0
	if main.hud != null:   # LOTE062: aberto, o histórico cobre pontos do canto que esta suíte clica no mundo (a "hud" o confere)
		main.hud.history.fold(true)
	_expect(main.bridge.version == "0.18.0" and _layer() != null and _layer().npcs.size() == 5, "0.18.0 com os cinco personagens")
	_npc_looks()
	await _npc_maps()
	_npc_dispute()
	await _npc_each()
	await _npc_between()
	await _npc_approach()
	await _npc_click_off()
	await _npc_ends()
	await _npc_through_interface()
	await _npc_hud_targets()
	await _npc_states()
	await _npc_travel()
	await _npc_without_travel()
	_expect(main.predictor.divergences == 0, "nenhuma divergência sem condução do Core: %d" % main.predictor.divergences)
	print("npc: ", JSON.stringify(npc_extra))

# --- Apoio ---

func _npc_at_screen(id: String, height := 0.9) -> Vector2:
	return main.camera.unproject_position(_layer().npcs[id]["node"].position + Vector3(0, height, 0))

func _talking() -> String:
	var talk: Variant = main.state["lore"]["talk"]
	return "" if talk == null else String(talk["npc"])

func _hover(at: Vector2) -> void:
	_slide(at, at, 0)
	await _frames(3)

func _aimed_at(kind: String, id: String) -> bool:
	return main.aimed.get("kind") == kind and main.aimed.get("id") == id and main.aim_ring.visible

# À vista, fora da interface e sem janela por cima: o clique chega ao mundo.
func _reachable(at: Vector2, label: String) -> void:
	await _hover(at)
	_expect(_free(at), label + ": o ponto %s está à vista e livre" % at)

func _free(at: Vector2) -> bool:
	return main.get_viewport().get_visible_rect().grow(-4).has_point(at) and main.aim_at(at).get("kind") != "hud"

func _click_quiet(at: Vector2) -> void:
	_pointer(at)
	_pointer(at, MOUSE_BUTTON_LEFT, false)

# Para onde os pedidos não podem mudar: o clique não pede nada.
func _nothing(at: Vector2, label: String) -> void:
	var before: Dictionary = main.asked.duplicate()
	_click_quiet(at)
	_expect(main.asked == before, "%s: nada é pedido (%s -> %s)" % [label, before, main.asked])
	await _frames(2)

# O destaque e o clique, no mesmo ponto, apontam o mesmo personagem.
func _talk_by_click(id: String, height: float, label: String) -> void:
	var at := _npc_at_screen(id, height)
	await _reachable(at, label)
	_expect(_aimed_at("npc", id), "%s: destaque em %s: %s" % [label, id, main.aimed])
	npc_extra["hovers"] += 1
	await _click_only(at, "talk", label)
	npc_extra["clicks"] += 1
	_expect(_talking() == id, "%s: conversa com %s (%s)" % [label, id, _talking()])

func _stand(spot: Vector2, label: String) -> void:
	await _leave()
	if _at(_hero()).distance_to(spot) > 0.3:   # um trecho curto pode terminar antes da resposta: não se confere o destino no caminho
		await _send(spot)
		await _arrive(label)
		_expect(_at(_hero()).distance_to(spot) < 0.3, "%s: parou a %.2f m" % [label, _at(_hero()).distance_to(spot)])
	await _settle_camera()

# --- Identidade ---

func _npc_looks() -> void:
	print("npc: aparência")
	var layer := _layer()
	for id in layer.npcs:
		var pieces: Array = layer.npcs[id]["node"].find_children("Apron_*", "", true, false)
		_expect(pieces.size() == (2 if id == "caio" else 0), "%s: avental só no artesão (%d peças)" % [id, pieces.size()])
	_expect(layer.npcs["caio"]["spec"]["visual"] == "villager-trainer", "o cenário não mudou: o visual do Caio continua o mesmo")
	_expect(layer.npcs["caio"]["model"].colors["tunic"] != layer.npcs["dalva"]["model"].colors["tunic"], "Caio e Dalva têm cores diferentes")

func _npc_maps() -> void:
	print("npc: mapas")
	var kinds := {}
	for place: Dictionary in main.minimap.view.places():
		kinds[place["id"]] = place["kind"]
	_expect(kinds.get("caio") == "crafter" and kinds.get("tessa") == "merchant" and kinds.get("dalva") == "trainer" and kinds.get("ilda") == "talk",
		"cada papel no seu símbolo: %s" % kinds)
	_expect(MapCanvasScript.LEGEND.any(func(e: Array) -> bool: return e == ["crafter", "Artesão"]) and MapCanvasScript.ROLES["crafter"] == "artesão",
		"a legenda e a dica do mapa dizem artesão")
	await _show_big()
	var box: CheckBox = _column("show-crafter") as CheckBox
	_expect(box != null and _kinds(_big().view.shown_markers).has("caio"), "o mapa regional mostra o artesão e o filtro dele")
	if box != null:
		await _choose(box)
		_expect(not _kinds(_big().view.shown_markers).has("caio") and _kinds(_big().view.shown_markers).has("dalva"), "o filtro tira só o artesão")
		await _choose(_column("show-crafter"))
		_expect(_kinds(_big().view.shown_markers).has("caio"), "e o traz de volta")
	await _close_big()

# --- A disputa, com alvos sintéticos pela câmera de verdade ---

func _npc_dispute() -> void:
	print("npc: disputa")
	var camera: Camera3D = main.camera
	var base: Vector3 = main.views[main.hero_id]["node"].position
	var near := NpcPickerScript.npc("b", base + Vector3(2, 0, 0))
	var away := NpcPickerScript.creature("a", base + Vector3(-2, 0, 0))
	var on_near := camera.unproject_position(near["at"] + Vector3(0, 0.9, 0))
	var on_away := camera.unproject_position(away["at"] + Vector3(0, 0.9, 0))
	_expect(NpcPickerScript.pick(camera, on_near, [near, away]) == {"kind": "npc", "id": "b"}, "o mais próximo do cursor: o personagem")
	_expect(NpcPickerScript.pick(camera, on_away, [near, away]) == {"kind": "creature", "id": "a"}, "o mais próximo do cursor: a criatura")
	var twin := NpcPickerScript.creature("b", near["at"])
	_expect(NpcPickerScript.pick(camera, on_near, [near, twin]) == NpcPickerScript.pick(camera, on_near, [twin, near])
		and NpcPickerScript.pick(camera, on_near, [near, twin])["kind"] == "creature", "empate no mesmo lugar: decide o nome, em qualquer ordem")
	var point: Vector3 = near["at"] + Vector3(0, 0.9, 0)
	var behind := NpcPickerScript.npc("a", point + (point - camera.global_position).normalized() * 3.0 - Vector3(0, 0.9, 0))
	_expect(NpcPickerScript.pick(camera, on_near, [behind, near])["id"] == "b" and NpcPickerScript.pick(camera, on_near, [near, behind])["id"] == "b",
		"empate na tela: vale o da frente")
	_expect(NpcPickerScript.pick(camera, on_near + Vector2(0, 400), [near]).is_empty() and NpcPickerScript.pick(camera, on_near, []).is_empty(),
		"fora da folga, ninguém")

# --- Cada personagem, pelo corpo e pelo nome ---

func _npc_each() -> void:
	print("npc: os cinco")
	for id in SPOTS:
		await _stand(SPOTS[id], "perto de " + id)
		_expect(_layer().is_near(id), "%s ao alcance, segundo o Core" % id)
		await _talk_by_click(id, 0.9, "corpo de " + id)
		await _leave()
		await _talk_by_click(id, 2.05, "nome de " + id)
		await _leave()
	await _stand(SPOTS["ilda"], "de volta à guardiã")
	await _key_once(KEY_T)
	_expect(_talking() == "ilda", "T continua abrindo a conversa com o mais próximo")
	await _leave()

# Tessa e Caio a 2,19 m um do outro: de cada lado, cada um é escolhido pelo próprio desenho; com a conversa aberta, troca.
func _npc_between() -> void:
	print("npc: vizinhos")
	await _resize(SIZES[1])   # em 1152×648 a oficina aberta cobre a Tessa, e o clique fica nela, como deve
	for spot: Vector2 in BETWEEN:
		await _stand(spot, "entre os vizinhos")
		_expect(_layer().is_near("tessa") and _layer().is_near("caio"), "%s alcança os dois" % spot)
		main.windows.moved["dialogue"] = ASIDE
		await _talk_by_click("tessa", 0.9, "Tessa de %s" % spot)
		await _talk_by_click("caio", 0.9, "troca para o Caio de %s" % spot)
		var at := _npc_at_screen("caio")
		await _nothing(at, "clicar de novo em quem já está na conversa")
		await _talk_by_click("tessa", 0.9, "e de volta para a Tessa de %s" % spot)
		await _leave()
	main.windows.moved.erase("dialogue")
	await _resize(SIZES[0])

# --- Longe: ir até o alcance e conversar (D61-02 revisado) ---

func _going_to() -> String:
	return str(main.approach.intent.get("npc", ""))

# LOTE062: o painel das barras consome o clique, e um personagem pode cair atrás dele. A câmera gira até ele ficar à vista
# (os pontos de aproximação saem da posição do herói, não da câmera). Quem chama devolve a câmera a zero.
func _in_sight(id: String) -> void:
	for yaw in [0.0, -0.6, 0.6, -1.2, 1.2]:
		main.yaw = yaw
		await _settle_camera()
		if _free(_npc_at_screen(id)):
			return

func _npc_place(id: String) -> Vector2:
	var spec: Dictionary = _layer().npcs[id]["spec"]
	return Vector2(float(spec["x"]), float(spec["y"])) / UNIT

# Clique de verdade num personagem fora do alcance, e a resposta do Core ao pedido de destino.
func _click_far(id: String) -> void:
	var at := _npc_at_screen(id)
	await _reachable(at, id + " ao longe")
	_expect(not _layer().is_near(id) and _aimed_at("npc", id), "%s: destacado e fora do alcance" % id)
	_click_quiet(at)
	await _answered()

# Até a viagem acabar e alguns ticks depois: tempo de sobra para um pedido de conversa sair.
func _walk_out(label: String) -> void:
	await _arrive(label)
	await _settled_tick()
	await _settled_tick()
	await _frames(2)

func _opens(id: String, talks: int, label: String) -> void:
	await _walk_out(label)
	_expect(_talking() == id and _count("talk") == talks + 1 and _going_to() == "" and _at(_hero()).distance_to(_npc_place(id)) <= 3.0,
		"%s: conversa com %s, pedida uma vez (%s, %d, a %.2f m)" % [label, id, _talking(), _count("talk") - talks, _at(_hero()).distance_to(_npc_place(id))])

func _stays_quiet(talks: int, label: String) -> void:
	await _walk_out(label)
	_expect(_talking() == "" and _count("talk") == talks and _going_to() == "", "%s: nenhuma conversa se abre sozinha (%s)" % [label, _talking()])

func _set_focus(lost: bool) -> void:
	main._focus_lost = lost
	await _frames(3)
	_expect(main.background == lost, "foco %s" % ("perdido" if lost else "de volta"))

func _npc_approach() -> void:
	print("npc: aproximação")
	await _stand(HALFWAY, "no meio do caminho")
	var moves := _count("move-to")
	var talks := _count("talk")
	await _click_far("ilda")
	_expect(_count("move-to") == moves + 1 and _count("talk") == talks and _going_to() == "ilda" and main.approach.intent["confirmed"],
		"um pedido de viagem, confirmado, e nenhuma conversa ainda (%s)" % main.approach.intent)
	_expect(absf(_goal().distance_to(_npc_place("ilda")) - 1.8) < 0.01 and _goal().distance_to(_at(_hero())) < _npc_place("ilda").distance_to(_at(_hero())),
		"para a 1,8 m dela, do lado de quem chega: %s" % _goal())
	_click_quiet(_npc_at_screen("ilda"))
	_expect(_count("move-to") == moves + 1, "clicar de novo no mesmo não pede outra viagem")
	await _opens("ilda", talks, "chegada")

	# Destino igual ao da viagem em curso: o Core não emite evento, e o estado confirma (montado aqui).
	await _stand(HALFWAY, "mesmo destino")
	talks = _count("talk")
	await _click_far("ilda")
	main.approach.intent["confirmed"] = false
	main.approach.step()
	_expect(_going_to() == "ilda" and main.approach.intent["confirmed"], "confirmada pelo estado: %s" % main.approach.intent)
	await _opens("ilda", talks, "mesmo destino")

	await _stand(HALFWAY, "troca de alvo")
	talks = _count("talk")
	await _click_far("ilda")
	await _click_far("bento")
	_expect(_going_to() == "bento" and _goal().distance_to(_npc_place("bento")) < 1.9, "o segundo clique troca o alvo e o destino")
	await _opens("bento", talks, "troca de alvo")

	for way in ["cancelar", "outro destino", "tecla de movimento"]:
		await _stand(HALFWAY, way)
		talks = _count("talk")
		await _click_far("ilda")
		match way:
			"cancelar":
				await _key_once(KEY_X)
			"outro destino":
				await _send(HALFWAY + Vector2(1.5, 0))
			"tecla de movimento":
				_key(KEY_W, true)
				await _frames(1)
				await _ticks(3)
				_key(KEY_W, false)
				await _frames(1)
				await _ticks(2)
				await _sync()
		_expect(_going_to() == "", way + ": a intenção é descartada")
		await _stays_quiet(talks, way)

	await _stand(SPOTS["caio"], "T no caminho")
	await _click_far("ilda")
	await _key_once(KEY_T)
	var other := _talking()
	_expect(other in ["caio", "tessa"] and _going_to() == "", "T fala com quem está perto e descarta a intenção (%s)" % other)
	await _walk_out("T no caminho")
	_expect(_talking() != "ilda", "a guardiã não se abre depois")
	await _leave()

	await _stand(SPOTS["caio"], "com uma conversa aberta")
	await _talk_by_click("tessa", 0.9, "antes de ir até a guardiã")
	talks = _count("talk")
	main._click_npc("ilda")
	await _answered()
	_expect(_going_to() == "ilda", "a conversa que já estava aberta não descarta a intenção")
	await _opens("ilda", talks, "da mercadora à guardiã")

	await _stand(HALFWAY, "janelas no caminho")
	talks = _count("talk")
	await _click_far("ilda")
	await _key_once(KEY_I)
	await _key_once(KEY_I)
	_expect(_going_to() == "ilda", "abrir e fechar o inventário não descarta")
	await _opens("ilda", talks, "janelas no caminho")

	await _stand(HALFWAY, "pausa no caminho")
	talks = _count("talk")
	await _click_far("ilda")
	_tap(KEY_P)
	await _frames(3)
	_expect(main.paused and _going_to() == "ilda", "a pausa preserva a viagem confirmada")
	_tap(KEY_P)
	await _frames(3)
	await _opens("ilda", talks, "depois da pausa")

	await _stand(HALFWAY, "sem foco no caminho")
	talks = _count("talk")
	await _click_far("ilda")
	await _set_focus(true)
	_expect(_going_to() == "ilda", "sem foco, a viagem confirmada guarda a intenção")
	await _walk_out("chegada sem foco")
	_expect(_road() == null and _talking() == "" and _count("talk") == talks and main.approach.intent.get("ended", false),
		"chegou sem foco: nada é pedido (%s)" % main.approach.intent)
	await _set_focus(false)
	await _opens("ilda", talks, "de volta ao foco")

	await _stand(HALFWAY, "sem foco antes da confirmação")
	talks = _count("talk")
	moves = _count("move-to")
	var at := _npc_at_screen("ilda")
	await _reachable(at, "guardiã antes de perder o foco")
	_click_quiet(at)
	main._focus_lost = true
	await _frames(3)
	_expect(_going_to() == "", "o que o Core ainda não confirmou é descartado")
	await _set_focus(false)
	await _stays_quiet(talks, "perda antes da confirmação")
	_expect(_count("move-to") <= moves + 1, "e nada é reenviado")

	# Na volta o alcance é conferido de novo: intenção dada como chegada, com o herói longe (montada aqui).
	await _stand(HALFWAY, "alcance conferido na volta")
	talks = _count("talk")
	var warned: int = main.travel.stats["npc"]
	main.approach.intent = {"npc": "ilda", "points": main.approach.points("ilda"), "at": 0, "confirmed": true, "ended": true}
	await _settled_tick()
	_expect(_count("talk") == talks and main.travel.stats["npc"] == warned + 1 and _going_to() == "", "longe na conferência: avisa e não pede")

	# Derrota (o estado é alterado só neste quadro) e resposta perdida (resultado sintético): descartam, e nada é pedido depois.
	for way in ["derrota", "resposta perdida"]:
		await _stand(HALFWAY, way)
		talks = _count("talk")
		await _click_far("ilda")
		if way == "derrota":
			var hero: Dictionary = main.entity(main.hero_id)
			hero["alive"] = false
			main.approach.step()
			hero["alive"] = true
		else:
			main._on_outcome({"kind": "dropped", "tag": "advance"})
		_expect(_going_to() == "", way + ": a intenção é descartada")
		await _stays_quiet(talks, way)

	# D61-08: o save guarda só a viagem. Salvar não descarta; carregar e retomar anda sem abrir a conversa.
	await _stand(HALFWAY, "salvar no caminho")
	talks = _count("talk")
	await _click_far("ilda")
	_tap(KEY_F5)
	await _frames(2)
	await _sync()
	_expect(_going_to() == "ilda", "salvar não descarta a intenção")
	_tap(KEY_F9)
	await _frames(2)
	await _sync()
	await _frames(6)
	_expect(main.travel.held() and _going_to() == "", "carregada: viagem suspensa e sem intenção")
	_tap(KEY_Y)
	await _answered()
	await _stays_quiet(talks, "viagem retomada")

	# Uma viagem suspensa é substituída pelo clique distante, como pelo clique no chão.
	await _stand(HALFWAY, "suspensa antes do clique distante")
	await _send(ROAD_END)
	_tap(KEY_F5)
	await _frames(2)
	await _sync()
	_tap(KEY_F9)
	await _frames(2)
	await _sync()
	await _frames(6)
	await _settle_camera()
	_expect(main.travel.held(), "suspensa")
	talks = _count("talk")
	await _click_far("ilda")
	_expect(not main.travel.held() and _going_to() == "ilda", "o clique distante troca a viagem suspensa")
	await _opens("ilda", talks, "no lugar da suspensa")

	# Ponto ocupado de verdade: vindo de além do Caio, o primeiro ponto junto à Tessa cai dentro dele.
	await _stand(BEYOND, "além do artesão")
	await _in_sight("tessa")
	talks = _count("talk")
	var retried: int = main.approach.stats["retried"]
	await _click_far("tessa")
	_expect(main.approach.stats["retried"] > retried and _going_to() == "tessa", "recusado o primeiro ponto, outro é pedido")
	await _opens("tessa", talks, "ponto alternativo")
	main.yaw = 0.0

	# No máximo três pontos, e só depois de recusa de destino ocupado ou sem rota (recusas sintéticas, sem nada enviado).
	await _stand(HALFWAY, "recusas")
	main.restart_pending = true   # nada sai enquanto isto está ligado
	var tried: Array = main.approach.points("ilda")
	_expect(tried.size() == 3 and tried[0] != tried[1] and tried[1] != tried[2] and tried[0] != tried[2], "três pontos distintos: %s" % [tried])
	main.approach.start("ilda")
	for code in ["DESTINATION_BLOCKED", "NO_ROUTE"]:
		var point: Vector2i = main.approach.intent["points"][main.approach.intent["at"]]
		_expect(main.approach.refused({"type": "move-to", "x": point.x, "y": point.y}, code), code + ": tenta outro ponto")
	var last: Vector2i = main.approach.intent["points"][2]
	_expect(main.travel.queued == {"type": "move-to", "x": last.x, "y": last.y}, "o terceiro na vez: %s" % main.travel.queued)
	_expect(not main.approach.refused({"type": "move-to", "x": last.x, "y": last.y}, "DESTINATION_BLOCKED") and _going_to() == "", "não há quarto ponto")
	for code in ["SEARCH_EXHAUSTED", "ROUTE_BUDGET", "OUT_OF_RANGE"]:
		main.approach.start("ilda")
		var point: Vector2i = main.approach.intent["points"][0]
		_expect(not main.approach.refused({"type": "move-to", "x": point.x, "y": point.y}, code) and _going_to() == "", code + ": não insiste")
	main.travel.supersede()
	main.restart_pending = false

# --- Clique para andar desligado (P61-02) ---

func _npc_click_off() -> void:
	print("npc: clique para andar desligado")
	await _stand(HALFWAY, "clique para andar desligado")
	var movement: Dictionary = main.controls["movement"]
	movement["click_to_move"] = false
	var at := _npc_at_screen("ilda")
	await _reachable(at, "guardiã ao longe")
	_expect(not _layer().is_near("ilda"), "fora do alcance")
	var warned: int = main.travel.stats["npc"]
	var talks := _count("talk")
	await _nothing(at, "clique longe com o clique para andar desligado")
	await _settled_tick()
	_expect(main.travel.stats["npc"] == warned + 1 and _said("Guardiã Ilda: chegue perto"), "avisa uma vez (%d)" % (main.travel.stats["npc"] - warned))
	_expect(_going_to() == "" and _road() == null and not main.travel.pending() and _talking() == "" and _count("talk") == talks,
		"sem intenção, sem viagem e sem conversa")
	movement["click_to_move"] = true

# --- A viagem acaba sem chegar (P61-07): o fim é montado aqui e passa pelo tratamento de eventos da cena ---

func _npc_ends() -> void:
	print("npc: fim sem chegada")
	for place in [[SPOTS["ilda"], true], [HALFWAY, false]]:
		var near: bool = place[1]
		for reason in ["unreachable", "exhausted"]:
			var label: String = "%s %s" % [reason, "ao alcance" if near else "longe"]
			await _stand(place[0], label)
			_expect(_layer().is_near("ilda") == near and _talking() == "" and _road() == null, label + ": partida")
			var talks := _count("talk")
			var warned: int = main.travel.stats["npc"]
			var points: Array = main.approach.points("ilda")
			main.approach.intent = {"npc": "ilda", "points": points, "at": 0, "confirmed": true, "ended": false}
			main._event({"type": "travelended", "entity": main.hero_id, "x": points[0].x, "y": points[0].y, "reason": reason})
			_expect(_going_to() == "ilda" and main.approach.intent.get("ended", false), "%s: o fim vale para a intenção (%s)" % [label, main.approach.intent])
			await _settled_tick()
			await _settled_tick()
			await _frames(2)
			if near:
				_expect(_talking() == "ilda" and _count("talk") == talks + 1 and main.travel.stats["npc"] == warned,
					"%s: conversa pedida uma vez, sem aviso (%s, %d)" % [label, _talking(), _count("talk") - talks])
			else:
				_expect(_talking() == "" and _count("talk") == talks and main.travel.stats["npc"] == warned + 1,
					"%s: só o aviso (%s, %d)" % [label, _talking(), main.travel.stats["npc"] - warned])
			_expect(_going_to() == "", label + ": a intenção acaba")
	await _leave()

# --- Item e criatura sob o HUD (P61-04) ---

# Um alvo posto e retirado aqui, sem quadro no meio: nada dele chega a ser desenhado nem a entrar num passo do Core.
func _plant(kind: String, at: Vector3) -> Dictionary:
	var fake := Node3D.new()
	if kind == "item":
		fake.position = at
		main.ground["npc-test-drop"] = {"node": fake}
		return {"node": fake, "entry": {}}
	fake.position = at - Vector3(0, 0.9, 0)
	var entry := {"id": "npc-test-creature", "kind": "creature", "alive": true}
	main.state["entities"].append(entry)
	main.views["npc-test-creature"] = {"node": fake}
	return {"node": fake, "entry": entry}

func _unplant(kind: String, planted: Dictionary) -> void:
	if kind == "item":
		main.ground.erase("npc-test-drop")
	else:
		main.state["entities"].erase(planted["entry"])
		main.views.erase("npc-test-creature")
	planted["node"].free()

func _npc_hud_targets() -> void:
	print("npc: item e criatura sob o HUD")
	await _stand(SPOTS["caio"], "item e criatura sob o HUD")
	var camera: Dictionary = main.controls["camera"]
	var tracker: Control = main.quest_layer.tracker
	var prompt: Control = main.quest_layer.prompt
	var point: Vector3 = main.views[main.hero_id]["node"].position + Vector3(2.5, 0.9, -2.5)
	for kind in ["item", "creature"]:
		var aim: String = "drop" if kind == "item" else "creature"
		var order: String = "fetch" if kind == "item" else "target"
		for button in [MOUSE_BUTTON_LEFT, MOUSE_BUTTON_RIGHT]:
			camera["rotate_button"] = "left" if button == MOUSE_BUTTON_RIGHT else "right"
			for part: Control in [null, tracker, prompt]:   # null: sem HUD por cima, o controle
				await _frames(3)
				var at: Vector2 = main.camera.unproject_position(point)
				var label: String = "%s, botão %d, %s" % [kind, button, "sem HUD" if part == null else "sob " + part.name]
				var planted := _plant(kind, point)
				if part != null:
					_expect(part.visible, label + ": à vista")
					part.position = at - part.size / 2.0
				var found: String = main.aim_at(at).get("kind", "")
				var before: Dictionary = main.asked.duplicate()
				_pointer(at, button)
				_pointer(at, button, false)
				var after: Dictionary = main.asked.duplicate()
				_unplant(kind, planted)
				if part == null:
					var expected: Dictionary = before.duplicate()
					expected[order] = int(before.get(order, 0)) + 1
					_expect(found == aim and after == expected, "%s: o clique pede %s (%s, %s -> %s)" % [label, order, found, before, after])
				else:
					_expect(found == "hud" and after == before and not main.travel.pending(), "%s: nada é pedido (%s, %s -> %s)" % [label, found, before, after])
				await _settled_tick()
	camera["rotate_button"] = "right"

# --- Nada através da interface; o item no chão continua na frente ---

func _npc_through_interface() -> void:
	print("npc: interface")
	await _stand(SPOTS["caio"], "junto ao artesão")
	var at := _npc_at_screen("caio")
	var tracker: Control = main.quest_layer.tracker
	var prompt: Control = main.quest_layer.prompt
	for part: Control in [tracker, prompt]:
		_expect(part.visible, "%s à vista" % part.name)
		part.position = at - part.size / 2.0   # a camada o repõe no quadro seguinte: o clique vem antes disso
		_expect(main.aim_at(at).get("kind") == "hud", "%s por cima: nenhum alvo (%s)" % [part.name, main.aim_at(at)])
		var before: Dictionary = main.asked.duplicate()
		_click_quiet(at)
		_expect(main.asked == before, "%s por cima do artesão: nada é pedido" % part.name)
		await _frames(2)
	_expect(_talking() == "", "nenhuma conversa aberta através do HUD")

	await _talk_by_click("tessa", 0.9, "antes da janela")
	main.windows.moved["dialogue"] = at - Vector2(4, 40)   # LOTE062: na margem da moldura, onde não há opção para escolher sem querer
	await _frames(3)
	_expect(main.quest_layer.dialogue.get_global_rect().has_point(at), "a conversa cobre o artesão")
	await _hover(at)
	_expect(main.aim_at(at).get("kind") == "hud" and main.aimed.is_empty() and not main.aim_ring.visible,
		"sobre a janela não há destaque: %s" % main.aimed)
	var pressed: Dictionary = main.asked.duplicate()
	_pointer(at)
	await _frames(1)
	_pointer(at, MOUSE_BUTTON_LEFT, false)
	await _settled_tick()
	_expect(_talking() == "tessa" and int(main.asked.get("talk", 0)) == int(pressed.get("talk", 0)), "o clique na janela não fala com quem está atrás")
	main.windows.moved.erase("dialogue")
	await _leave()

	# Um item no chão no mesmo lugar (posto e retirado aqui, sem quadro no meio): ele continua na frente.
	await _settle_camera()
	var spot: Vector3 = _layer().npcs["caio"]["node"].position + Vector3(0, 0.9, 0)
	var at_item: Vector2 = main.camera.unproject_position(spot)
	var fake := Node3D.new()
	fake.position = spot
	main.ground["npc-test-drop"] = {"node": fake}
	_expect(main.aim_at(at_item) == {"kind": "drop", "id": "npc-test-drop"}, "o item vem antes do personagem: %s" % main.aim_at(at_item))
	var had: Dictionary = main.asked.duplicate()
	_click_quiet(at_item)
	main.ground.erase("npc-test-drop")
	fake.free()
	_expect(int(main.asked.get("fetch", 0)) == int(had.get("fetch", 0)) + 1 and int(main.asked.get("talk", 0)) == int(had.get("talk", 0)),
		"o clique pede o item, não a conversa")
	await _settled_tick()

# --- Estados em que o clique não vale ---

func _npc_states() -> void:
	print("npc: estados")
	await _stand(SPOTS["ilda"], "junto à guardiã")
	var at := _npc_at_screen("ilda")

	_tap(KEY_P)
	await _frames(3)
	_expect(main.paused and main.aimed.is_empty(), "em pausa não há destaque")
	await _nothing(at, "em pausa")
	_tap(KEY_P)
	await _frames(3)

	main._focus_lost = true
	await _frames(3)
	_expect(main.background and main.aimed.is_empty(), "em segundo plano não há destaque")
	await _nothing(at, "em segundo plano")
	main._focus_lost = false
	await _frames(3)

	await _key_once(KEY_R)
	_expect(main.restart_pending, "a confirmação de reinício está aberta")
	await _hover(at)
	_expect(main.aimed.is_empty(), "com a confirmação não há destaque")
	await _nothing(at, "com a confirmação aberta")
	await _key_once(KEY_ESCAPE)
	_expect(not main.restart_pending and _talking() == "", "cancelada, sem conversa")

	await _hover(at)
	_expect(_aimed_at("npc", "ilda"), "o destaque volta")
	_pointer(Vector2(500, 90), MOUSE_BUTTON_RIGHT)
	_slide(Vector2(500, 90), at, MOUSE_BUTTON_MASK_RIGHT)
	main.yaw = 0.0
	await _frames(3)
	_expect(main.rotating and main.aimed.is_empty(), "girando a câmera não há destaque")
	_pointer(at, MOUSE_BUTTON_RIGHT, false)
	await _settle_camera()

# --- Durante a viagem (D61-01) ---

func _npc_travel() -> void:
	print("npc: viagem")
	await _stand(SPOTS["ilda"], "partida")
	await _send(ROAD_END)
	_expect(_road() != null, "em viagem")
	var before: Dictionary = main.asked.duplicate()
	var at := _npc_at_screen("ilda")
	_expect(_layer().is_near("ilda"), "ainda ao alcance")
	_click_quiet(at)
	_expect(int(main.asked.get("cancel", 0)) == int(before.get("cancel", 0)) + 1 and int(main.asked.get("talk", 0)) == int(before.get("talk", 0)) + 1
		and _count("move-to") == int(before.get("move-to", 0)), "interrompe e fala: %s -> %s" % [before, main.asked])
	await _settled_tick()
	await _frames(2)
	_expect(_road() == null and _talking() == "ilda", "parou e conversa (%s, %s)" % [_road(), _talking()])
	var stopped := _at(_hero())
	await _ticks(20)
	await _sync()
	_expect(_at(_hero()).distance_to(stopped) < 0.05 and _talking() == "ilda", "continua parado e conversando")
	await _leave()

	await _stand(SPOTS["caio"], "partida para o clique ao longe")
	await _send(ROAD_END)
	await _in_sight("ilda")
	var goal := _goal()
	var far := _npc_at_screen("ilda")
	if not _layer().is_near("ilda") and _free(far):
		var talks := _count("talk")
		_click_quiet(far)
		await _answered()
		_expect(_goal() != goal and _going_to() == "ilda", "longe, em viagem: o destino passa a ser ela (%s)" % _goal())
		await _opens("ilda", talks, "no meio de outra viagem")
		await _leave()
	else:
		_skip("clique em personagem longe durante a viagem: fora da vista neste ponto")
		await _arrive("fim da viagem")
	main.yaw = 0.0
	await _settle_camera()

	# Suspensa por um save carregado: falar não a descarta nem a retoma.
	await _stand(SPOTS["ilda"], "partida para salvar andando")
	await _send(ROAD_END)
	_tap(KEY_F5)
	await _frames(2)
	await _sync()
	_tap(KEY_F9)
	await _frames(2)
	await _sync()
	await _frames(6)
	await _settle_camera()
	_expect(main.travel.held() and _layer().is_near("ilda"), "carregada, a viagem está suspensa ao lado da guardiã")
	main.windows.moved["dialogue"] = ASIDE
	var kept := _count("cancel")
	await _talk_by_click("ilda", 0.9, "com a viagem suspensa")
	_expect(main.travel.held() and _count("cancel") == kept, "a suspensa continua esperando")
	await _leave()
	main.windows.moved.erase("dialogue")
	main.command("cancel")
	await _settled_tick()

# --- Sem viagem (0.12.0): o clique fala de perto e só avisa de longe ---

func _npc_without_travel() -> void:
	print("npc: sem viagem")
	var scenario: String = main.scenario
	var saves: String = main.saves
	await _rehost(ProjectSettings.globalize_path("res://region-quests-scenario.json"), _fresh_db("npc-quests"))
	main.yaw = 0.0
	_expect(main.bridge.version == "0.12.0" and not main.travelling and _layer().npcs.size() == 2, "0.12.0, sem viagem")
	await _go(HALFWAY)
	await _stop()
	await _settle_camera()
	var far := _npc_at_screen("bento")
	await _reachable(far, "batedor ao longe")
	_expect(not _layer().is_near("bento"), "e fora do alcance")
	var warned: int = main.travel.stats["npc"]
	await _nothing(far, "longe, sem viagem")
	_expect(main.travel.stats["npc"] == warned + 1 and _said("Batedor Bento: chegue perto"), "avisa")
	await _go(SPOTS["ilda"])
	await _stop()
	await _settle_camera()
	_expect("clique" in _layer().prompt.text and "Guardiã Ilda" in _layer().prompt.text, "o aviso diz como falar: " + _layer().prompt.text)
	await _talk_by_click("ilda", 0.9, "perto, sem viagem")
	await _leave()
	await _rehost(scenario, saves)
	_expect(main.bridge.version == "0.18.0" and main.bridge.ready(), "de volta ao 0.18.0")
