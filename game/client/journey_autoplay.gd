extends "res://vitality_autoplay.gd"
# Validação integrada do LOTE-050-B (--suite journey): primeira jornada jogável completa no Vale.
# Cobre: kit básico, orientação inicial, rastreador e dicas contextuais, as três missões em cadeia,
# confirmação do R (cancelar e confirmar), derrota e retorno ao ponto seguro, autosave dedicado,
# continuar (F6) e preservação do save manual (F5/F9).

var journey_extra := {}

func _extra() -> Dictionary:
	var base := super()
	base["journey"] = journey_extra
	return base

func _suite(suite: String) -> void:
	match suite:
		"journey":
			await _journey()
		_:
			await super(suite)

func _talk_at(pos: Vector2, npc_id: String) -> void:
	await _go(pos)
	await _stop()
	await _key_once(KEY_T)
	_expect(_layer().dialogue.visible and _lore()["talk"] != null and _lore()["talk"]["npc"] == npc_id, "conversa aberta com " + npc_id)

func _fight_until_down(target_id: String) -> void:
	await _target(target_id)
	_tap(KEY_SPACE)
	for _step in 35:
		var target: Dictionary = main.entity(target_id)
		var hero := _hero()
		if not target["alive"] or not hero["alive"]:
			break
		if int(hero["health"]) <= int(hero["maxHealth"]) / 2:
			_tap(KEY_C)
		if _step % 2 == 0:
			main.command("ability", {"ability": "power-strike"})
		else:
			main.command("ability", {"ability": "energy-burst"})
		await _ticks(6)
		await _until(_idle)
	await _sync()
	await _stop()

func _journey() -> void:
	main.get_tree().root.size = Vector2i(1152, 648)
	await _until(_idle)
	await _sync()
	await _frames(3)
	main.yaw = 0.0

	# 1. Kit básico, orientação e rastreador inicial.
	print("journey: step 1")
	_expect(main.bridge.version == "0.13.0" and main.vital and main.questing, "contrato 0.13.0 ativo")
	var inv_items: Array = _hero()["inventory"]["items"]
	var item_ids := inv_items.map(func(i: Dictionary) -> String: return i["item"])
	_expect("short-blade" in item_ids and "padded-vest" in item_ids and "tonic" in item_ids, "kit básico presente: " + str(item_ids))
	_expect(not ("slime-gel" in item_ids) and not ("lucky-charm" in item_ids), "sem itens pré-carregados da demonstração")
	_expect(_layer().tracker.visible and "Notícias do Batedor" in _layer().tracker_text(), "rastreador inicial visível")
	_expect("equipar" in _layer().hint_text(), "dica contextual inicial para equipar arma")

	# Equipar arma e armadura do kit básico.
	await _key_once(KEY_F)
	await _key_once(KEY_F)
	journey_extra["equipped_hint"] = _layer().hint_text()

	# 2. Aceitar first-steps com Ilda e entregar a Bento.
	print("journey: step 2")
	await _talk_at(ILDA_SIDE, "ilda")
	await _pick("ask-first")
	await _pick("accept-first")
	await _pick("ok")
	_expect(_quest_status("first-steps") == "active", "first-steps aceita")
	_expect("Notícias do Batedor" in _layer().tracker_text(), "rastreador mostra missão ativa")

	await _talk_at(BENTO_SIDE, "bento")
	await _pick("report")
	await _pick("accept-slimes")
	await _pick("ok")
	_expect(_quest_status("first-steps") == "done" and _quest_status("slime-trouble") == "active", "first-steps entregue e slime-trouble aceita")

	# 3. Confirmação do R: cancelar com Esc preserva o progresso.
	print("journey: step 3")
	var tick_before_r := int(main.state["tick"])
	await _key_once(KEY_R)
	_expect(main.restart_pending and main._confirm_restart.visible, "confirmação do R exibida")
	_expect(int(main.state["tick"]) >= tick_before_r, "não reiniciou antes da confirmação")
	await _key_once(KEY_ESCAPE)
	_expect(not main.restart_pending and not main._confirm_restart.visible, "Esc cancela reinício")
	_expect(_quest_status("slime-trouble") == "active", "progresso preservado após cancelar R")

	# Save manual antes de ir ao prado, para comprovar preservação pelo autosave.
	main.last_error = ""
	_tap(KEY_F5)
	await _frames(2)
	await _sync()
	_expect(main.last_error.is_empty(), "save manual F5 gravado: " + main.last_error)

	# 4. Combate e coleta para slime-trouble (slime-a no prado, perto do Bento).
	print("journey: step 4")
	for _attempt in 4:
		if _quest_status("slime-trouble") == "ready":
			break
		if not main.entity("slime-a")["alive"]:
			for _w in 25:
				await _ticks(20)
				await _until(_idle)
				await _sync()
				if main.entity("slime-a")["alive"]:
					break
		await _fight_until_down("slime-a")
		_expect(not main.entity("slime-a")["alive"], "slime-a derrotado")
		await _key_once(KEY_Z)
	_expect(_quest_status("slime-trouble") == "ready", "slime-trouble pronta para entrega")
	_expect(int(_hero()["level"]) >= 2, "personagem atingiu nível 2+: " + str(_hero()["level"]))

	# 5. Retorno à Ilda pela trilha do prado, autosave em ponto seguro e entrega de slime-trouble.
	print("journey: step 5")
	await _go(BENTO_SIDE)
	await _talk_at(ILDA_SIDE, "ilda")
	await _pick("deliver-gel")
	await _pick("ok")
	_expect(_quest_status("slime-trouble") == "done", "slime-trouble entregue")
	_expect(main.autosave_stats["saved"] >= 1, "autosave gravado no ponto seguro")

	# 6. Aceitar golem-watch, cair para o golem e voltar ao ponto seguro.
	print("journey: step 6")
	await _talk_at(BENTO_SIDE, "bento")
	await _pick("ask-golem")
	await _pick("accept-golem")
	await _pick("ok")
	_expect(_quest_status("golem-watch") == "active", "golem-watch aceita")

	for point in ROUTE_TO_GOLEM:
		await _go(point)
	for _i in 120:
		if main.entity("golem")["target"] == main.hero_id or not _hero()["alive"]:
			break
		await _head_to(_at(main.entity("golem")))
	await _stop()
	_expect(await _wait_for(func() -> bool: return not _hero()["alive"], 3000), "golem derrubou o herói")
	_expect(await _wait_for(func() -> bool: return _hero()["alive"], 260), "herói voltou ao Acampamento da Ilda")
	await _sync()
	await _frames(3)
	_expect(_quest_status("golem-watch") == "active", "missão preservada após derrota e volta")
	var saved_autosaves := int(main.autosave_stats["saved"])

	# 7. Reiniciar confirmado (R+R), testar Continuar (F6) e preservação do save manual (F9).
	print("journey: step 7")
	await _key_once(KEY_R)
	_tap(KEY_R)
	await _frames(2)
	await _sync()
	await _frames(3)
	_expect(int(main.state["tick"]) == 0 and _quest_status("first-steps") == "available" and _quest_status("golem-watch") == "locked", "reinício confirmado zerou sessão")

	_tap(KEY_F6)
	await _frames(2)
	await _sync()
	_expect(main.last_error.is_empty(), "F6 carregou autosave: " + main.last_error)
	_expect(_quest_status("golem-watch") == "active", "F6 restaurou golem-watch ativa")

	_tap(KEY_F9)
	await _frames(2)
	await _sync()
	_expect(main.last_error.is_empty(), "F9 carregou save manual: " + main.last_error)
	_expect(_quest_status("slime-trouble") == "active", "save manual preservado intacto")

	_tap(KEY_F6)
	await _frames(2)
	await _sync()
	_expect(_quest_status("golem-watch") == "active", "F6 retomou autosave novamente")

	# 8. Derrotar o golem e entregar golem-watch.
	print("journey: step 8")
	main.command("ability", {"ability": "fortify"})
	for point in ROUTE_TO_GOLEM:
		await _go(point)
	if not main.entity("golem")["alive"]:
		for _w in 50:
			await _ticks(20)
			await _until(_idle)
			await _sync()
			if main.entity("golem")["alive"]:
				break
	await _fight_until_down("golem")
	_expect(not main.entity("golem")["alive"], "golem derrotado")
	for point in [Vector2(16, 17.5), Vector2(14, 22), Vector2(10.5, 28), Vector2(9, 35)]:
		await _go(point)
	await _talk_at(ILDA_SIDE, "ilda")
	await _pick("deliver-golem")
	await _pick("ok")
	_expect(_quest_status("golem-watch") == "done", "golem-watch entregue")
	_expect("concluída" in _layer().tracker_text(), "rastreador mostra jornada concluída")

	journey_extra["autosaves"] = saved_autosaves
	journey_extra["confirm_shown"] = main.autosave_stats["confirm_shown"]
	journey_extra["confirm_cancelled"] = main.autosave_stats["confirm_cancelled"]
	journey_extra["continued"] = main.autosave_stats["continued"]
