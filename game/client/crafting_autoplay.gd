extends "res://long_travel_autoplay.gd"
# Verificação do LOTE060-B no cliente (a oficina do Artesão Caio, 0.18.0). Os ticks são chamados aqui (main.manual), sem relógio,
# menos na medição de latência. Só apresentação e pedidos: quem consome, fabrica ou recusa é o Core; aqui se confere que a tela
# mostra o que ele disse e que um pedido sem resposta não se repete.
#
# --suite crafting (cenário padrão da região, 0.18.0; requer --saves): contrato e slots; a oficina na conversa, com materiais
#   guardados, reservados e disponíveis, em cinco tamanhos, arrastada e sem deixar passar nada ao mundo; recusa sem materiais;
#   coleta de gel, fabricação, salvar, carregar, consumir o tônico e conferir depois de nova carga; pedido na fila, enviado, sem
#   resposta, tardio, perdido e reconectado; pausa, perda de foco, fechar e afastar-se; materiais reservados e inventário cheio
#   (cenários temporários, só a mochila muda); latência, custo de redesenho e memória.
#   Com --legacy-save 1 o banco é uma cópia do que a suíte "long-travel" deixou: começa pelo F7 sobre o save 0.17.0.
#   Os arquivos temporários (<report>.<nome>.json e .db) ficam ao lado do relatório.

const CAIO_SIDE := Vector2(14.2, 46.3)    # a oeste da bancada, com folga mais perto do Caio que da Tessa, para o T abrir a conversa certa
const HUNT := {"slime-b": Vector2(41.0, 37.0), "slime-a": Vector2(26.0, 34.0)}
const TEMP_DELAY := "latency@1:250"       # o host temporário demora 250 ms em cada resposta

var craft_extra := {}
var not_run: Array = []                    # verificações que este modo não executa; não contam como aprovadas

func _skip(what: String) -> void:
	not_run.append(what)
	print("crafting NÃO EXECUTADO: ", what)

func _extra() -> Dictionary:
	var base := super()
	base["crafting"] = craft_extra
	return base

func _suite(suite: String) -> void:
	match suite:
		"crafting":
			await _crafting_suite()
		_:
			await super(suite)

func _crafting_suite() -> void:
	DisplayServer.window_set_flag(DisplayServer.WINDOW_FLAG_MOUSE_PASSTHROUGH, true)
	await _resize(SIZES[0])
	await _until(_idle)
	await _sync()
	await _frames(3)
	main.yaw = 0.0
	_craft_opening()
	if main.options.has("legacy-save"):
		await _craft_migration()
	await _craft_screen()
	await _craft_journey()
	var scenario: String = main.scenario
	var saves: String = main.saves
	await _craft_waiting()
	await _craft_lost()
	await _craft_limits()
	await _craft_costs()
	await _rehost(scenario, saves)
	_expect(main.bridge.version == "0.18.0" and main.slot == "crafting" and main.bridge.ready(), "de volta ao cenário, com o Core disponível")
	_expect(main.predictor.divergences == 0, "nenhuma divergência sem condução do Core: %d" % main.predictor.divergences)
	craft_extra["orders"] = main.craft.stats
	craft_extra["not_run"] = not_run
	print("crafting: ", JSON.stringify(craft_extra))

# --- Apoio ---

# A falha sai na hora, além de ir para o resumo: um erro adiante não a esconde.
func _expect(ok: bool, what: String) -> void:
	super(ok, what)
	if not ok:
		print("crafting FALHA: ", what)

func _bench() -> Control:
	return _layer().workshop

func _gel() -> int:
	return _stored("slime-gel")

func _tonics() -> int:
	return _stored("tonic")

func _next() -> int:
	return int(main.state["crafting"]["next"])

# O que uma recusa não muda, agora também a contagem de fabricações.
func _purse() -> String:
	return super() + str(main.state.get("crafting", {}).get("next", 0))

func _cells() -> Array:
	return _bench().materials.get_children().slice(5).map(func(c: Label) -> String: return c.text)

func _make_at() -> Vector2:
	return _bench().confirm.get_global_rect().get_center()

# Um clique de verdade sem tick entre apertar e soltar: o pedido fica na fila.
func _press_make() -> void:
	_pointer(_make_at())
	_pointer(_make_at(), MOUSE_BUTTON_LEFT, false)
	await _frames(1)

# Um clique e a resposta, conferindo que só o pedido de fabricação saiu.
func _click_make(label: String) -> void:
	await _click_only(_make_at(), "craft", label)

func _answer(label: String) -> void:
	_expect(await _until(func() -> bool: return not main.craft.pending() or _idle(), 20000), label + ": o canal ficou livre")
	_expect(await _wait_for(func() -> bool: return not main.craft.pending(), 60), label + ": o pedido teve resposta")
	await _settled_tick()
	await _frames(2)

# Esc só com a conversa aberta: sem janela nenhuma ele encerra o jogo.
func _leave() -> void:
	if main.state["lore"]["talk"] != null:
		await _key_once(KEY_ESCAPE)

func _at_caio() -> void:
	if _at(_hero()).distance_to(CAIO_SIDE) > 0.6:
		await _leave()
		await _journey_to(CAIO_SIDE, "até o Artesão Caio")
	if main.state["lore"]["talk"] == null:
		await _key_once(KEY_T)
	var talk: Variant = main.state["lore"]["talk"]
	_expect(talk != null and talk["npc"] == "caio" and _bench().visible, "a oficina abre na conversa com o Caio: %s" % [talk])
	await _frames(3)

func _restart_session() -> void:
	await _key_once(KEY_R)
	_tap(KEY_R)
	await _frames(2)
	await _sync()
	await _frames(3)

func _rehost_fault(fault: String) -> void:
	_expect(await _until(_idle), "o Core não respondeu antes de reconectar")
	main.reconnect(fault)
	_expect(await _until(func() -> bool: return _idle() and main.quest_layer != null and not main.views.is_empty(), 30000), "host novo (%s)" % fault)
	await _sync()
	await _frames(6)

# O cenário do Vale com outra mochila para o herói (só ela muda; a receita é a mesma). Cópia temporária, ao lado do relatório.
func _variant(name: String, gel: Array, tonics: int, capacity: int) -> String:
	var text := FileAccess.get_file_as_string(ProjectSettings.globalize_path("res://region-crafting-scenario.json")).replace("\r\n", "\n")
	var tonic := "\"item\": \"tonic\",\n            \"quantity\": 5\n          }"
	var bag := "\"item\": \"tonic\",\n            \"quantity\": %d\n          }" % tonics
	for quantity: int in gel:
		bag += ",\n          {\n            \"item\": \"slime-gel\",\n            \"quantity\": %d\n          }" % quantity
	_expect(tonic in text and "\"capacity\": 20," in text, name + ": a mochila do herói está onde se espera")
	text = text.replace(tonic, bag).replace("\"capacity\": 20,", "\"capacity\": %d," % capacity)
	var path := "%s.%s.json" % [main.options["report"], name]
	var file := FileAccess.open(path, FileAccess.WRITE)
	file.store_string(text)
	file.close()
	return path

func _fresh_db(name: String) -> String:
	return _fresh("%s.%s.db" % [main.options["report"], name])

# --- Contrato e slots ---

func _craft_opening() -> void:
	print("crafting: abertura")
	_expect(main.bridge.version == "0.18.0" and main.travelling and main.trading and main.slot == "crafting" and main.legacy_slot == "long-travel"
		and main.autosave_slot == "crafting-autosave", "contrato %s, slot %s, migra de %s, autosave %s" % [main.bridge.version, main.slot, main.legacy_slot, main.autosave_slot])
	_expect("clique anda" in main._help_text() and "T falar" in main._help_text(), "ajuda: " + main._help_text())
	_expect(_layer().npcs.has("caio") and _layer().npcs.size() == 5, "o artesão está na cena, com os outros quatro")
	_expect(_map().window != null and _map().window.visible, "o minimapa continua")
	_expect(not _bench().visible and main.state["crafting"]["recipes"].size() == 1, "uma receita, oficina fechada")

# --- Migração do 0.17.0 ---

func _backups(db: String) -> Array:
	var prefix := db.get_file() + ".pre-crafting"
	return Array(DirAccess.get_files_at(db.get_base_dir())).filter(func(f: String) -> bool: return f.begins_with(prefix) and f.ends_with(".bak"))

func _craft_migration() -> void:
	print("crafting: migração")
	await _file_key(KEY_F9)
	_expect(main.last_error == "SAVE_NOT_FOUND" and not _said("F7 converteu"), "o F9 não migra sozinho: %s" % [main.messages.slice(-3)])
	var before := _backups(main.saves).size()
	await _file_key(KEY_F7)
	_expect(main.last_error.is_empty() and main.last_save.get("migratedFrom", "") == "long-travel" and main.last_save.get("slot", "") == "crafting",
		"F7 converte o save de \"long-travel\": %s %s" % [main.last_error, main.last_save])
	_expect(_said("F7 converteu uma cópia do save \"long-travel\" para \"crafting\""), "e diz de onde saiu: %s" % [main.messages.slice(-3)])
	_expect(_backups(main.saves).size() == before + 1, "com cópia de segurança: %s" % [_backups(main.saves)])
	_expect(_next() == 1, "nenhuma fabricação ainda")
	var tick := int(main.state["tick"])
	var at := _at(_hero())
	var held := _road() != null and bool(_road()["held"])
	await _file_key(KEY_F7)
	_expect(main.last_error == "SAVE_CONFLICT" and _said("nunca sobrescreve"), "o segundo F7 não sobrescreve: %s" % [main.messages.slice(-3)])
	await _file_key(KEY_F9)
	_expect(main.last_error.is_empty() and int(main.state["tick"]) == tick and _at(_hero()) == at, "o save convertido carrega: " + main.last_error)

	var scenario: String = main.scenario
	var saves: String = main.saves
	await _rehost(ProjectSettings.globalize_path("res://region-long-travel-scenario.json"), saves)
	await _file_key(KEY_F9)
	_expect(main.bridge.version == "0.17.0" and main.slot == "long-travel" and main.last_error.is_empty()
		and _at(_hero()) == at, "o original continua carregando no 0.17.0: %s %s %s/%s" % [main.slot, main.last_error, _at(_hero()), at])
	var old_tick := int(main.state["tick"])   # o convertido recomeça a contagem de ticks; o original guarda a dele
	await _rehost(scenario, saves)

	main.slot = "long-travel"
	await _file_key(KEY_F9)
	_expect(main.last_error == "SAVE_NEEDS_MIGRATION" and _said("F7 converte uma cópia"), "o 0.17.0 não carrega direto no 0.18.0: %s" % main.last_error)
	main.options["legacy-slot"] = "travel"   # save 0.16.0 deixado pela mesma suíte: não entra direto
	main.legacy_slot = "travel"
	main.slot = "outro"
	await _file_key(KEY_F7)
	_expect(not main.last_error.is_empty() and main.last_save.get("slot", "") != "outro" and _said("0.17.0"), "um save mais antigo não pula versão: %s %s" % [main.last_error, main.messages.slice(-2)])
	craft_extra["older_save_refusal"] = main.last_error
	main.options.erase("legacy-slot")
	main.legacy_slot = "long-travel"
	main.slot = "crafting"
	await _file_key(KEY_F9)
	_expect(main.last_error.is_empty() and (_road() != null and bool(_road()["held"])) == held, "o save convertido como estava")
	if held:
		await _key_once(KEY_X)
	craft_extra["migrated"] = {"tick": tick, "original_tick": old_tick, "travel_suspended": held}
	await _restart_session()
	_expect(_at(_hero()).distance_to(Vector2(12.0, 41.4)) < 0.1 and _next() == 1, "sessão nova para o resto: %s" % _at(_hero()))

# --- A janela: o que mostra, tamanhos, arraste e o que não passa ---

func _smallest_font() -> int:
	var least := 1000
	for node: Node in _bench().find_children("*", "Control", true, false):
		if node is Label or node is Button:
			least = mini(least, (node as Control).get_theme_font_size("font_size"))
	return least

func _readable(label: String) -> void:
	var bench := _bench()
	var window: Control = _layer().dialogue
	var frame := window.get_global_rect()
	for control: Control in [bench.rows, bench.materials, bench.product, bench.confirm, bench.summary, bench.notice]:
		_expect(frame.encloses(control.get_global_rect()), "%s: %s dentro da conversa (%s em %s)" % [label, control.get_class(), control.get_global_rect(), frame])
	_expect(not window._area.get_v_scroll_bar().visible, label + ": sem precisar rolar")

func _craft_screen() -> void:
	print("crafting: oficina")
	await _key_once(KEY_F)
	await _key_once(KEY_F)
	await _at_caio()
	var bench := _bench()
	_expect("Confira os materiais" in _layer().hint_text(), "dica da oficina: " + _layer().hint_text())
	_expect(bench.current()["id"] == "brew-tonic" and bench.product.text == "Produz: Tônico ×1", "receita e produto: " + bench.product.text)
	_expect(_cells() == ["Gel de Slime", "3", "0", "0", "0"], "precisa, guardado, reservado e disponível: %s" % [_cells()])
	_expect(bench.summary.text == "× faltam materiais" and not bench.confirm.disabled, "o motivo é do Core; o botão continua pedindo")
	await _denied(_click_make.bind("clique sem materiais"), "NOT_ENOUGH_ITEMS", "clique sem materiais")
	_expect(main.craft.status == "refused" and "recusou — faltam materiais" in bench.notice.text and not bench.confirm.disabled,
		"respondido e recusado: %s %s" % [main.craft.status, bench.notice.text])
	_expect(_said("Fabricação recusada: faltam materiais"), "a recusa é explicada: %s" % [main.messages.slice(-2)])
	await _denied(_key_once.bind(KEY_ENTER), "NOT_ENOUGH_ITEMS", "Enter sem materiais")
	var asked := _count("craft")
	var options: int = _lore()["talk"]["options"].size()
	await _key_once(KEY_1 + options)
	_expect(_count("craft") == asked and bench.selected == "brew-tonic", "escolher a receita não pede nada")

	for size: Vector2i in SIZES:
		await _resize(size)
		await _frames(3)
		_clear("oficina em %s" % size)
		_readable("oficina em %s" % size)
		await _shoot("crafting-%dx%d" % [size.x, size.y])
	craft_extra["smallest_font_px"] = _smallest_font()
	_expect(_smallest_font() >= 13, "texto legível: %d px" % _smallest_font())

	await _resize(Vector2i(800, 600))
	await _frames(3)
	var window: Control = _layer().dialogue
	var home := window.global_position
	var mark := _world_mark()
	await _drag(window, Vector2(-40, -60))
	_expect(window.global_position != home and _world_mark() == mark and main.windows.front() == "dialogue",
		"arrastar move a janela e nada no mundo: %s -> %s" % [home, window.global_position])
	_readable("oficina arrastada")
	await _denied(_click_make.bind("clique depois de arrastar"), "NOT_ENOUGH_ITEMS", "depois de arrastar")
	mark = _world_mark()
	var zoom: float = main.zoom
	for button in [MOUSE_BUTTON_LEFT, MOUSE_BUTTON_RIGHT, MOUSE_BUTTON_WHEEL_UP, MOUSE_BUTTON_WHEEL_DOWN]:
		_pointer(bench.materials.get_global_rect().get_center(), button)
		_pointer(bench.materials.get_global_rect().get_center(), button, false)
	await _frames(3)
	_expect(_world_mark() == mark and main.zoom == zoom, "clique e roda sobre a oficina não chegam ao mundo")
	_expect(main.get_viewport().gui_get_focus_owner() == null, "os botões não seguram o teclado")
	_pointer(window.reset_button.get_global_rect().get_center())
	_pointer(window.reset_button.get_global_rect().get_center(), MOUSE_BUTTON_LEFT, false)
	await _frames(3)
	_expect(window.global_position == home, "restaurar volta ao lugar")
	await _resize(SIZES[0])
	await _frames(3)

# --- Coletar, fabricar, salvar, carregar e consumir ---

func _hunt() -> void:
	var fights := 0
	for attempt in 8:
		if _gel() >= 3:
			break
		var id := "slime-b" if attempt % 2 == 0 else "slime-a"
		if not main.entity(id)["alive"]:
			continue
		await _send(HUNT[id])
		await _wait_for(func() -> bool: return _road() == null, 1200)
		await _sync()
		await _fight_until_down(id)
		if not main.entity(id)["alive"]:
			fights += 1
			await _key_once(KEY_Z)
			await _ticks(10)
			await _sync()
	craft_extra["fights"] = fights

func _craft_journey() -> void:
	print("crafting: coleta e fabricação")
	await _leave()
	_expect(not _bench().visible and _lore()["talk"] == null, "Esc fecha a conversa e a oficina")
	await _hunt()
	_expect(_gel() >= 3, "gel coletado no Vale: %d" % _gel())
	craft_extra["gel_collected"] = _gel()
	await _at_caio()
	var bench := _bench()
	var gel := _gel()
	var tonics := _tonics()
	var next := _next()
	var gold := int(_hero()["gold"])
	_expect(_cells() == ["Gel de Slime", "3", str(gel), "0", str(gel)] and bench.summary.text == "Pronto para fabricar.", "%s %s" % [_cells(), bench.summary.text])

	# Na fila: o segundo clique e o Enter não pedem de novo.
	var asked := _count("craft")
	await _press_make()
	_expect(main.craft.status == "queued" and bench.confirm.disabled and bench.confirm.text == "Aguardando…" and "fila" in bench.notice.text,
		"na fila: %s / %s" % [main.craft.status, bench.notice.text])
	var blocked: int = main.craft.stats["blocked"]
	await _press_make()
	_tap(KEY_ENTER)
	await _frames(1)
	_expect(_count("craft") == asked + 1 and main.actions.size() == 1 and main.craft.stats["blocked"] > blocked,
		"um pedido só: %d, %s, bloqueados %d" % [_count("craft") - asked, main.actions, main.craft.stats["blocked"]])
	_expect(_tonics() == tonics and _gel() == gel, "nada muda antes da resposta")
	await _ticks(1)
	_expect(main.craft.status == "sent" and bench.confirm.disabled and "enviado" in bench.notice.text, "enviado: %s / %s" % [main.craft.status, bench.notice.text])
	await _answer("fabricação")
	_expect(main.craft.status == "confirmed" and "o Core fabricou Tônico ×1" in bench.notice.text and not bench.confirm.disabled,
		"respondido: %s / %s" % [main.craft.status, bench.notice.text])
	_expect(_tonics() == tonics + 1 and _gel() == gel - 3 and _next() == next + 1 and int(_hero()["gold"]) == gold,
		"um tônico por três géis, sem taxa: %d, %d, %d" % [_tonics(), _gel(), _next()])
	_expect(_said("Fabricado: Tônico ×1") and _layer().stats["crafted"] == 1, "anunciado uma vez")

	# Salvar, reiniciar, carregar.
	await _leave()
	var bag := _purse()
	await _file_key(KEY_F5)
	_expect(main.last_error.is_empty(), "salvar: " + main.last_error)
	await _restart_session()
	_expect(_next() == 1 and _tonics() == 5 and main.craft.status == "", "reiniciar volta ao começo, sem aviso antigo")
	await _file_key(KEY_F9)
	_expect(main.last_error.is_empty() and _purse() == bag, "carregar traz o tônico, o gel e a contagem: " + main.last_error)

	# Consumir o tônico e conferir depois de uma nova carga, num host novo.
	if int(_hero()["health"]) == int(_hero()["maxHealth"]) and int(_hero()["energy"]) == int(_hero()["maxEnergy"]):
		main.command("ability", {"ability": "shock-wave"})
		await _ticks(30)
		await _sync()
	await _item_ready()
	tonics = _tonics()
	var used: int = main.item_stats["used"]
	main.command("use", {"uid": _uid("tonic")})
	await _settled_tick()
	_expect(_tonics() == tonics - 1 and main.item_stats["used"] == used + 1, "tônico consumido: %d, %s" % [_tonics(), main.rejections.slice(-1)])
	bag = _purse()
	await _file_key(KEY_F5)
	_expect(main.last_error.is_empty(), "salvar depois de consumir: " + main.last_error)
	_tap(KEY_F2)
	_expect(await _until(func() -> bool: return _idle() and main.quest_layer != null, 30000), "host novo")
	await _sync()
	await _frames(6)
	_expect(_next() == 1 and _tonics() == 5, "sessão nova começa do zero")
	await _file_key(KEY_F9)
	_expect(main.last_error.is_empty() and _purse() == bag and _tonics() == tonics - 1, "o consumo persiste na nova carga: %d, %s" % [_tonics(), main.last_error])
	craft_extra["tonics_after_reload"] = _tonics()

# --- Pedido em andamento ---

func _craft_waiting() -> void:
	print("crafting: pedido em andamento")
	await _rehost(_variant("stocked", [20, 20], 5, 20), _fresh_db("stocked"))
	_expect(_gel() == 40 and _next() == 1, "mochila de teste: %d géis" % _gel())
	await _at_caio()
	var bench := _bench()

	# Pausa antes do envio: o pedido é descartado e não vai depois sozinho.
	await _press_make()
	_tap(KEY_P)
	await _frames(2)
	_expect(main.paused and main.craft.status == "unsent" and main.actions.is_empty(), "pausa descarta o que não saiu: %s" % main.craft.status)
	_expect("não enviado" in bench.notice.text and _said("pedido não enviado"), "e a tela diz: " + bench.notice.text)
	_tap(KEY_P)
	await _ticks(20)
	await _sync()
	_expect(not main.paused and _next() == 1 and _gel() == 40, "retomado, nada foi fabricado")

	# Perda de foco antes do envio. A notificação simulada só vale sem janela: com ela, field.gd lê o foco real a cada quadro.
	if DisplayServer.get_name() == "headless":
		await _press_make()
		main.notification(NOTIFICATION_APPLICATION_FOCUS_OUT)
		await _frames(2)
		_expect(main.background and main.craft.status == "unsent" and main.actions.is_empty(), "perda de foco: %s" % main.craft.status)
		_expect(not main.command("craft", {"recipe": "brew-tonic", "request": _next()}), "sem foco, nenhum pedido")
		main.notification(NOTIFICATION_APPLICATION_FOCUS_IN)
		await _frames(2)
		await _ticks(20)
		await _sync()
		_expect(not main.background and _next() == 1 and _gel() == 40, "com o foco de volta, nada foi fabricado")
		_skip("foco real com o pedido na fila: não há janela nativa")
	else:
		for label: String in ["pedido descartado", "nenhum pedido sem foco", "nada fabricado na volta"]:
			_skip("foco simulado, %s: a janela real desfaz a notificação" % label)
		await _real_focus_queued()

	# Fechar com o pedido na fila: os dois vão juntos, na ordem.
	await _press_make()
	_tap(KEY_ESCAPE)
	await _frames(1)
	await _answer("fechar com o pedido na fila")
	_expect(main.craft.status == "confirmed" and not bench.visible and _next() == 2 and _gel() == 37, "fabricado e fechado: %s %d" % [main.craft.status, _next()])

	# Longe: a conversa acaba, a oficina some e o Core recusa um pedido direto.
	await _journey_to(Vector2(20.0, 40.0), "para longe do Caio")
	_expect(_lore()["talk"] == null and not bench.visible, "afastar fecha a oficina")
	await _denied(func() -> void:
		main.command("craft", {"recipe": "brew-tonic", "request": _next()})
		await _settled_tick()
		await _sync(), "NO_CONVERSATION", "pedido sem conversa")
	await _at_caio()
	bench = _bench()

	# Repetições: o mesmo número não fabrica duas vezes, nem em dois pedidos no mesmo lote.
	await _denied(func() -> void:
		main.command("craft", {"recipe": "brew-tonic", "request": _next() - 1})
		await _settled_tick()
		await _sync(), "STALE_REQUEST", "o mesmo pedido outra vez")
	var gel := _gel()
	var next := _next()
	main.rejections.clear()
	for i in 2:
		main.command("craft", {"recipe": "brew-tonic", "request": next})
	await _settled_tick()
	await _sync()
	_expect(_gel() == gel - 3 and _next() == next + 1 and main.rejections == ["STALE_REQUEST"], "dois iguais no mesmo lote: um só: %s" % [main.rejections])

# --- Perda de foco real (só com janela), como na suíte "background-window": outra janela nativa toma o foco ---

func _take_focus() -> Window:
	var root := main.get_window() as Window
	root.grab_focus()
	_expect(await _until(func() -> bool: return root.has_focus() and not main.background, 5000), "janela do jogo em foco")
	root.gui_embed_subwindows = false
	var other := Window.new()
	other.title = "REA focus probe"
	other.size = Vector2i(300, 120)
	root.add_child(other)
	other.show()
	other.grab_focus()
	_expect(await _until(func() -> bool: return not root.has_focus() and main.background, 5000), "perda de foco real")
	return other

func _return_focus(other: Window, embed: bool) -> void:
	var root := main.get_window() as Window
	other.hide()
	other.queue_free()
	root.grab_focus()
	_expect(await _until(func() -> bool: return root.has_focus() and not main.background, 5000), "foco real restaurado")
	root.gui_embed_subwindows = embed

func _real_focus_queued() -> void:
	var embed := (main.get_window() as Window).gui_embed_subwindows
	await _press_make()
	_expect(main.craft.status == "queued", "foco real: na fila antes de perder o foco: %s" % main.craft.status)
	var other := await _take_focus()
	_expect(main.craft.status == "unsent" and main.actions.is_empty(), "foco real: pedido na fila descartado: %s" % main.craft.status)
	_expect(not main.command("craft", {"recipe": "brew-tonic", "request": _next()}), "foco real: nenhum pedido sem foco")
	await _return_focus(other, embed)
	await _ticks(20)
	await _sync()
	_expect(_next() == 1 and _gel() == 40, "foco real: nada fabricado na volta")
	craft_extra["real_focus_queued"] = true

func _real_focus_sent() -> void:
	var embed := (main.get_window() as Window).gui_embed_subwindows
	var gel := _gel()
	var next := _next()
	await _press_make()
	await _ticks(1)
	var other := await _take_focus()
	if main.craft.status == "sent":
		_expect(await _until(func() -> bool: return not main.craft.pending(), 10000), "foco real: a resposta chega sem foco")
		_expect(main.background and main.craft.status == "confirmed" and _next() == next + 1 and _gel() == gel - 3,
			"foco real: reconciliado sem foco: %s" % main.craft.status)
		craft_extra["real_focus_sent"] = true
	else:
		_skip("foco real com o pedido enviado: a resposta chegou antes da troca de foco")
	await _return_focus(other, embed)
	await _sync()

func _craft_lost() -> void:
	print("crafting: respostas lentas e perdidas")
	# Perto do Caio, salvo, para não andar com o host lento.
	await _file_key(KEY_F5)
	_expect(main.last_error.is_empty(), "salvar antes: " + main.last_error)
	await _rehost_fault(TEMP_DELAY)
	await _file_key(KEY_F9)
	await _at_caio()
	var bench := _bench()

	# Enviado e ainda sem resposta: o botão fica desligado e nada é reenviado.
	var gel := _gel()
	var next := _next()
	await _press_make()
	await _ticks(1)
	var sent: int = main.bridge.sent
	_expect(main.craft.status == "sent" and bench.confirm.disabled, "enviado: %s" % main.craft.status)
	await _press_make()
	_tap(KEY_ENTER)
	await _frames(1)
	_expect(main.bridge.sent == sent and main.actions.is_empty(), "nada além do pedido: %d %s" % [main.bridge.sent - sent, main.actions])
	_tap(KEY_P)   # pausado depois do envio: a resposta ainda é aplicada
	_expect(await _until(func() -> bool: return not main.craft.pending(), 10000), "a resposta chega na pausa")
	_expect(main.paused and main.craft.status == "confirmed" and _next() == next + 1 and _gel() == gel - 3, "reconciliado na pausa: %s" % main.craft.status)
	_tap(KEY_P)
	await _sync()

	if DisplayServer.get_name() == "headless":
		_skip("foco real com o pedido enviado: não há janela nativa")
	else:
		await _real_focus_sent()

	# Fechar a oficina com o pedido enviado.
	gel = _gel()
	next = _next()
	await _press_make()
	await _ticks(1)
	_tap(KEY_ESCAPE)
	await _answer("fechar com o pedido enviado")
	_expect(main.craft.status == "confirmed" and not bench.visible and _next() == next + 1 and _gel() == gel - 3, "respondido com a oficina fechada")
	await _at_caio()
	bench = _bench()

	# Prazo estourado: incerto, sem reenvio; a resposta tardia reconcilia.
	gel = _gel()
	next = _next()
	await _sync()
	main.bridge.timeout_ms = 100
	await _press_make()
	await _ticks(1)
	sent = main.bridge.sent
	_expect(await _until(func() -> bool: return main.craft.status == "uncertain", 5000), "incerto: %s" % main.craft.status)
	_expect(bench.confirm.disabled and "resultado incerto" in bench.notice.text, "a tela diz que é incerto: " + bench.notice.text)
	_expect(_next() == next and _gel() == gel, "sem resposta, nada é dado como feito")
	await _press_make()
	_expect(not main.command("craft", {"recipe": "brew-tonic", "request": next}) and main.bridge.sent == sent, "incerto não aceita nem reenvia")
	_expect(await _until(func() -> bool: return main.craft.status == "confirmed", 10000), "a resposta tardia chega: %s" % main.craft.status)
	main.bridge.timeout_ms = 5000
	await _sync()
	_expect(main.craft.late and "resposta tardia" in bench.notice.text and _next() == next + 1 and _gel() == gel - 3, "reconciliado uma vez: %s" % bench.notice.text)

	# Passada a tolerância, o host é encerrado: resultado desconhecido até carregar.
	await _file_key(KEY_F5)
	var saved := _purse()
	await _at_caio()
	await _sync()
	main.bridge.timeout_ms = 100
	main.bridge.grace_ms = 100
	await _press_make()
	await _ticks(1)
	_expect(await _until(func() -> bool: return main.craft.status == "unknown", 5000), "perdido: %s" % main.craft.status)
	_expect("Sem confirmação" in _bench().notice.text and not main.bridge.ready(), "a tela não afirma sucesso: " + _bench().notice.text)
	_expect(not main.command("craft", {"recipe": "brew-tonic", "request": next + 1}), "host indisponível: nenhum pedido")
	main.bridge.timeout_ms = 5000
	main.bridge.grace_ms = 10000
	await _reconnected(saved)

	# F2 com o pedido enviado: o host novo não responde por ele.
	await _rehost_fault(TEMP_DELAY)
	await _file_key(KEY_F9)
	await _at_caio()
	await _sync()
	await _press_make()
	await _ticks(1)
	_expect(main.craft.status == "sent", "enviado antes do F2: %s" % main.craft.status)
	await _reconnected(saved)
	main.uncertain.clear()
	craft_extra["answer_ms_with_250ms_host"] = main.craft.answer_ms.filter(func(ms: float) -> bool: return ms >= 250.0).size()

# F2: sessão nova, aviso mantido, nada reenviado; o save mostra o que de fato ficou gravado.
func _reconnected(saved: String) -> void:
	_tap(KEY_F2)
	_expect(await _until(func() -> bool: return _idle() and main.quest_layer != null and main.bridge.ready(), 30000), "host novo")
	await _sync()
	await _frames(6)
	_expect(main.craft.status == "unknown" and _next() == 1, "reconectado: sem confirmação e sessão nova (%s, %d)" % [main.craft.status, _next()])
	await _ticks(30)
	await _sync()
	_expect(_next() == 1 and _gel() == 40, "nada é reenviado ao host novo")
	await _file_key(KEY_F9)
	_expect(main.last_error.is_empty() and _purse() == saved and main.craft.status == "", "carregado: vale o que está no save (%s)" % main.last_error)

# --- Reserva e capacidade (cenários temporários) ---

func _craft_limits() -> void:
	print("crafting: reserva e capacidade")
	await _rehost(_variant("reserved", [5], 5, 20), _fresh_db("reserved"))
	await _key_once(KEY_F)
	await _key_once(KEY_F)
	await _talk_at(ILDA_SIDE, "ilda")
	await _pick("ask-first")
	await _pick("accept-first")
	await _pick("ok")
	await _talk_at(BENTO_SIDE, "bento")
	await _pick("report")
	await _pick("accept-slimes")
	await _pick("ok")
	_expect(_quest_status("slime-trouble") == "active", "a missão que pede gel está em andamento")
	await _at_caio()
	_expect(_cells() == ["Gel de Slime", "3", "5", "4", "1"], "guardado, reservado e disponível: %s" % [_cells()])
	_expect(_bench().summary.text == "× material reservado para uma missão", _bench().summary.text)
	await _shoot("crafting-reservado")
	await _denied(_click_make.bind("com material reservado"), "QUEST_ITEM", "material reservado")

	await _rehost(_variant("full", [4], 10, 4), _fresh_db("full"))
	await _at_caio()
	_expect(_bench().summary.text == "× inventário cheio", "inventário cheio antes de pedir: " + _bench().summary.text)
	await _denied(_click_make.bind("com o inventário cheio"), "INVENTORY_FULL", "inventário cheio")
	_expect(_gel() == 4 and _tonics() == 10, "nada consumido")

	await _rehost(_variant("exact", [3], 10, 4), _fresh_db("exact"))
	await _at_caio()
	_expect(_bench().summary.text == "Pronto para fabricar.", "o lugar do gel consumido serve ao tônico: " + _bench().summary.text)
	await _click_make("com o lugar contado depois do consumo")
	_expect(main.craft.status == "confirmed" and _gel() == 0 and _tonics() == 11, "fabricado: %d, %d" % [_gel(), _tonics()])

# --- Custos ---

func _middle_ms(values: Array) -> float:
	var sorted := values.duplicate()
	sorted.sort()
	return 0.0 if sorted.is_empty() else snappedf(sorted[sorted.size() >> 1], 0.01)

func _craft_costs() -> void:
	print("crafting: custos")
	await _rehost(_variant("costs", [20, 20], 5, 20), _fresh_db("costs"))
	await _at_caio()
	await _sync()

	# Do clique à resposta, com o relógio do motor.
	var from: int = main.craft.answer_ms.size()
	main.manual = false
	for i in 8:
		var next := _next()
		await _press_make()
		_expect(await _until(func() -> bool: return not main.craft.pending() and _next() == next + 1, 10000), "relógio real: fabricação %d" % i)
	main.manual = true
	await _sync()
	var taken: Array = main.craft.answer_ms.slice(from)
	craft_extra["click_to_answer_ms"] = {"samples": taken.size(), "median": _middle_ms(taken), "max": snappedf(taken.max(), 0.01)}
	_expect(taken.size() == 8 and taken.max() < 1000.0, "resposta em menos de 1 s: %s" % [taken])

	# Redesenhar a oficina inteira.
	var bench := _bench()
	var began := Time.get_ticks_usec()
	for i in 200:
		bench._shown = ""
		bench._refresh()
	var each := (Time.get_ticks_usec() - began) / 200.0 / 1000.0
	craft_extra["rebuild_ms"] = snappedf(each, 0.001)
	_expect(each < 8.0, "redesenho completo em %.2f ms" % each)
	await _frames(5)

	# Abrir e fechar muitas vezes não acumula nós.
	await _leave()
	await _frames(10)
	var nodes :=int(Performance.get_monitor(Performance.OBJECT_NODE_COUNT))
	var memory := Performance.get_monitor(Performance.MEMORY_STATIC)
	for i in 20:
		await _key_once(KEY_T)
		await _key_once(KEY_ESCAPE)
	await _frames(10)
	var grown := int(Performance.get_monitor(Performance.OBJECT_NODE_COUNT)) - nodes
	craft_extra["memory"] = {"static_mib": snappedf(Performance.get_monitor(Performance.MEMORY_STATIC) / 1048576.0, 0.1),
		"grown_kib_after_20_openings": snappedf((Performance.get_monitor(Performance.MEMORY_STATIC) - memory) / 1024.0, 0.1), "nodes_grown": grown}
	_expect(grown <= 8, "20 aberturas não acumulam nós: %d" % grown)
