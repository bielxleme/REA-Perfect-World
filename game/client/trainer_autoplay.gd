extends "res://journey_autoplay.gd"
# Verificação do LOTE052 no cliente (aprender com a Instrutora Dalva). Os ticks são chamados aqui (main.manual), sem relógio. Só
# apresentação e pedidos: quem cobra, ensina ou recusa é o Core; aqui se confere que a tela mostra o que ele disse.
#
# --suite trainer (cenário padrão da região, 0.14.0; requer --saves): contrato, slot e autosave próprios; a dica do instrutor, que H
#   dispensa e traz de volta; as lições na conversa, com preço e motivo; recusas por nível, requisito e Ouro, pelo clique, pela tecla e
#   pela opção, sem mudar nada; um pedido direto sem conversa também é recusado; depois da primeira missão, aprender pela opção da
#   conversa, a barra liberada e a habilidade usada; no nível 2, primeiro sem Ouro e depois com ele, aprender e usar em combate;
#   salvar, reiniciar e carregar trazem o aprendido de volta.

const DALVA_SIDE := Vector2(14.6, 42.2)

var trainer_extra := {}

func _extra() -> Dictionary:
	var base := super()
	base["trainer"] = trainer_extra
	return base

func _suite(suite: String) -> void:
	match suite:
		"trainer":
			await _trainer()
		_:
			await super(suite)

func _offer(id: String) -> Dictionary:
	for offer in main.state["trainer"]["offers"]:
		if offer["id"] == id:
			return offer
	return {}

func _lesson(id: String) -> Button:
	return _layer().lessons.get_node("learn-" + id)

# O que uma recusa não pode mudar. O tempo de uso dos itens fica de fora: não é posse.
func _purse() -> String:
	var hero := _hero()
	return JSON.stringify([hero["gold"], hero["inventory"]["items"], hero["abilities"], hero["experience"]])

func _denied(ask: Callable, code: String, label: String) -> void:
	var before := _purse()
	var learned: int = _layer().stats["learned"]
	main.rejections.clear()
	await ask.call()
	_expect(main.rejections == [code], "%s: recusado com %s (%s)" % [label, code, main.rejections])
	_expect(_purse() == before and _layer().stats["learned"] == learned, "%s: Ouro, itens e habilidades iguais" % label)

func _click_lesson(id: String) -> void:
	await _click_only(_lesson(id).get_global_rect().get_center(), "learn", "clique em " + id)

func _key_lesson(id: String) -> void:
	var offers: Array = _layer().offers_of("dalva").map(func(o: Dictionary) -> String: return o["id"])
	await _key_once(KEY_1 + _lore()["talk"]["options"].size() + offers.find(id))

func _trainer() -> void:
	main.get_tree().root.size = Vector2i(1152, 648)
	await _until(_idle)
	await _sync()
	await _frames(3)
	main.yaw = 0.0
	_expect(main.bridge.version == "0.14.0" and main.taught and main.vital and main.slot == "trainer" and main.legacy_slot == "vitality"
		and main.autosave_slot == "trainer-autosave", "contrato %s, slot %s, migra de %s, autosave %s" % [main.bridge.version, main.slot, main.legacy_slot, main.autosave_slot])
	_expect(_hero()["abilities"] == ["power-strike", "energy-burst", "shock-wave", "recovery"], "quatro habilidades no começo: %s" % [_hero()["abilities"]])
	_expect(_bar_text("fortify", "cost") == "não aprendida" and _bar_text("lasting-wound", "cost") == "não aprendida", "a barra mostra o que falta aprender")
	_expect(_layer().npcs.has("dalva"), "a instrutora está na cena")
	await _key_once(KEY_F)
	await _key_once(KEY_F)

	# 1. A dica, a conversa e as recusas.
	print("trainer: step 1")
	await _denied(func() -> void:
		main.command("learn", {"offer": "teach-fortify"})
		await _settled_tick()
		await _sync(), "NO_CONVERSATION", "pedido direto sem conversa")
	await _go(DALVA_SIDE)
	await _stop()
	await _sync()
	await _frames(2)
	_expect("Instrutora Dalva ensina habilidades" in _layer().hint_text(), "a dica do instrutor aparece perto dele: " + _layer().hint_text())
	var asked: Dictionary = main.asked.duplicate()
	await _key_once(KEY_H)
	_expect(not "ensina habilidades" in _layer().hint_text(), "H dispensa a dica: " + _layer().hint_text())
	await _key_once(KEY_H)
	_expect("ensina habilidades" in _layer().hint_text() and main.asked == asked, "H traz a dica de volta e não pede nada ao Core")
	await _talk_at(DALVA_SIDE, "dalva")
	_expect(_layer().lessons.get_child_count() == 3, "três lições na conversa")
	_expect("10 Ouro" in _lesson("teach-fortify").text and "nível 2" in _lesson("teach-wound").text and "Gel de Slime 0/2" in _lesson("teach-weaken").text,
		"preço e requisito na tela: %s / %s / %s" % [_lesson("teach-fortify").text, _lesson("teach-weaken").text, _lesson("teach-wound").text])
	for size in SIZES:
		main.get_tree().root.size = size
		await _frames(4)
		_clear("lições em %s" % size)
	main.get_tree().root.size = SIZES[0]
	await _frames(4)
	await _denied(_click_lesson.bind("teach-wound"), "LEVEL_TOO_LOW", "clique sem nível")
	await _denied(_click_lesson.bind("teach-weaken"), "CONDITION_NOT_MET", "clique sem a missão")
	await _denied(_click_lesson.bind("teach-fortify"), "NOT_ENOUGH_GOLD", "clique sem Ouro")
	_expect(_said("Ouro insuficiente"), "a recusa é explicada")
	await _denied(_key_lesson.bind("teach-fortify"), "NOT_ENOUGH_GOLD", "tecla sem Ouro")
	await _denied(_pick.bind("learn-fortify"), "NOT_ENOUGH_GOLD", "opção sem Ouro")
	_expect(_lore()["talk"] != null and _lore()["talk"]["node"] == "start", "a conversa continua onde estava")
	await _key_once(KEY_ESCAPE)

	# 2. A primeira missão paga a primeira lição, aprendida pela opção da conversa.
	print("trainer: step 2")
	await _talk_at(ILDA_SIDE, "ilda")
	_expect(_layer().lessons.get_child_count() == 0, "quem não é instrutor não mostra lições")
	await _pick("ask-first")
	await _pick("accept-first")
	await _pick("ok")
	await _talk_at(BENTO_SIDE, "bento")
	await _pick("report")
	await _pick("accept-slimes")
	await _pick("ok")
	var gold := int(_hero()["gold"])
	_expect(gold >= 10 and "Você já pode aprender" in _layer().hint_text(), "com %d de Ouro, a dica avisa de longe: %s" % [gold, _layer().hint_text()])
	await _talk_at(DALVA_SIDE, "dalva")
	await _pick("learn-fortify")
	_expect(int(_hero()["gold"]) == gold - 10 and _hero()["abilities"].back() == "fortify", "Fortificação aprendida por 10 de Ouro: %s" % _hero()["gold"])
	_expect(_said("Habilidade aprendida: Fortificação") and _bar_text("fortify", "cost") != "não aprendida", "a barra mudou pelo estado do Core")
	await _denied(_key_lesson.bind("teach-fortify"), "ALREADY_LEARNED", "a mesma lição outra vez")
	_expect("já aprendida" in _lesson("teach-fortify").text, "a lição aparece como aprendida")
	await _key_once(KEY_ESCAPE)
	var impacts: int = main.ability_stats["impact"]
	_tap(KEY_5)
	_expect(await _fine(func() -> bool: return main.ability_stats["impact"] > impacts, 80), "a tecla 5 usa a habilidade aprendida")
	_expect(_hero()["effects"].any(func(e: Dictionary) -> bool: return e["ability"] == "fortify"), "o fortalecimento está ativo")

	# 3. No nível 2, a Ferida falta só Ouro; a segunda missão a paga.
	print("trainer: step 3")
	await _go(BENTO_SIDE)
	for _attempt in 5:
		if _quest_status("slime-trouble") == "ready":
			break
		if not main.entity("slime-a")["alive"]:
			await _wait_for(func() -> bool: return main.entity("slime-a")["alive"], 600)
		await _fight_until_down("slime-a")
		await _key_once(KEY_Z)
	_expect(_quest_status("slime-trouble") == "ready" and int(_hero()["level"]) >= 2, "missão pronta no nível %s" % _hero()["level"])
	await _go(BENTO_SIDE)
	await _talk_at(DALVA_SIDE, "dalva")
	_expect(int(_hero()["gold"]) < 40, "ainda falta Ouro: %s" % _hero()["gold"])
	await _denied(_click_lesson.bind("teach-wound"), "NOT_ENOUGH_GOLD", "com nível, sem Ouro")
	await _key_once(KEY_ESCAPE)
	await _talk_at(ILDA_SIDE, "ilda")
	await _pick("deliver-gel")
	await _pick("ok")
	await _talk_at(DALVA_SIDE, "dalva")
	gold = int(_hero()["gold"])
	await _click_lesson("teach-wound")
	_expect(int(_hero()["gold"]) == gold - 40 and _hero()["abilities"].back() == "lasting-wound", "Ferida aprendida por 40 de Ouro: %d → %s" % [gold, _hero()["gold"]])
	await _key_once(KEY_ESCAPE)

	# 4. A Ferida em combate.
	print("trainer: step 4")
	await _go(BENTO_SIDE)
	if not main.entity("slime-a")["alive"]:
		await _wait_for(func() -> bool: return main.entity("slime-a")["alive"], 600)
	await _target("slime-a")
	_tap(KEY_7)
	_expect(await _fine(func() -> bool: return main.entity("slime-a")["effects"].any(func(e: Dictionary) -> bool: return e["ability"] == "lasting-wound"), 600),
		"a tecla 7 deixou a Ferida no slime")
	await _stop()

	# 5. Salvar, reiniciar e carregar.
	print("trainer: step 5")
	var known: Array = _hero()["abilities"].duplicate()
	main.last_error = ""
	_tap(KEY_F5)
	await _frames(2)
	await _sync()
	_expect(main.last_error.is_empty(), "salvar: " + main.last_error)
	await _key_once(KEY_R)
	_tap(KEY_R)
	await _frames(2)
	await _sync()
	await _frames(3)
	_expect(_hero()["abilities"].size() == 4 and _bar_text("fortify", "cost") == "não aprendida", "reiniciar volta às quatro habilidades")
	_tap(KEY_F9)
	await _frames(2)
	await _sync()
	await _frames(3)
	_expect(_hero()["abilities"] == known and int(_hero()["gold"]) == gold - 40, "carregar traz habilidades e Ouro: %s, %s" % [_hero()["abilities"], _hero()["gold"]])
	_expect(_offer("teach-wound")["refusal"] == "ALREADY_LEARNED" and _bar_text("fortify", "cost") != "não aprendida", "a barra e as lições seguem o save")
	trainer_extra = {"learned": _layer().stats["learned"], "tips": _layer().stats["tips"], "autosaves": main.autosave_stats["saved"], "gold": _hero()["gold"]}
