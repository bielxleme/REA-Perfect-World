extends "res://gear_autoplay.gd"
# Verificação do LOTE-049-A no cliente (NPCs, conversa e diário). Os ticks são chamados aqui (main.manual), sem relógio. Só
# apresentação e pedidos: quem aceita, conta e paga é o Core; aqui se confere que a tela mostra o que ele disse.
#
# --suite quests (cenário padrão da região, 0.12.0; requer --saves): os dois NPCs desenhados com nome e sinal; T longe não
#   faz nada; perto, o aviso aparece e T abre a conversa; 1-6 escolhem sem disparar habilidades; aceitar a primeira missão;
#   o diário (J) a mostra em andamento; falar com o batedor a cumpre e entrega uma vez; Esc encerra; salvar, reiniciar e
#   carregar trazem o diário de volta; F7 sem save anterior tenta o "world" e os outros, um de cada vez.

const ILDA_SIDE := Vector2(10.6, 42.2)
const BENTO_SIDE := Vector2(17.7, 36.8)

var quest_extra := {}

func _extra() -> Dictionary:
	var base := super()
	base["quests"] = quest_extra
	return base

func _suite(suite: String) -> void:
	match suite:
		"quests":
			await _quests()
		_:
			await super(suite)

func _layer() -> Node:
	return main.quest_layer

func _lore() -> Dictionary:
	return main.state["lore"]

func _quest_status(quest: String) -> String:
	for entry in _lore()["quests"]:
		if entry["id"] == quest:
			return entry["status"]
	return "locked"

func _key_once(key: Key) -> void:
	_tap(key)
	await _frames(1)
	await _settled_tick()
	await _sync()
	await _frames(2)

# A tecla da opção, pela posição em que a tela a mostra.
func _pick(option: String) -> void:
	var shown: Array = _lore()["talk"]["options"].map(func(o: Dictionary) -> String: return o["id"])
	_expect(option in shown, "a opção %s está na tela: %s" % [option, shown])
	await _key_once(KEY_1 + shown.find(option))

func _journal_text() -> String:
	var labels: Array = _layer()._entries.get_children().filter(func(c: Node) -> bool: return c is Label)
	return "\n".join(labels.map(func(c: Label) -> String: return c.text))

func _quests() -> void:
	main.get_tree().root.size = Vector2i(1152, 648)
	await _until(_idle)
	await _sync()
	await _frames(3)
	main.yaw = 0.0
	_expect(main.bridge.version == "0.12.0" and main.slot == "quests" and main.legacy_slot == "world", "contrato %s, slot %s, migra de %s" % [main.bridge.version, main.slot, main.legacy_slot])
	_expect("T falar" in main._help_text() and "J missões" in main._help_text(), "ajuda: " + main._help_text())
	var layer := _layer()
	_expect(layer != null and layer.npcs.size() == 2, "dois NPCs desenhados")
	if layer == null:
		return
	for id in layer.npcs:
		var view: Dictionary = layer.npcs[id]
		_expect(view["model"].root != null and view["name"].text == view["spec"]["name"], "%s: modelo e nome (%s)" % [id, view["name"].text])
		var spec: Dictionary = view["spec"]
		var at: Vector3 = view["node"].global_position
		_expect(absf(at.x - float(spec["x"]) / 1e6) < 0.001 and absf(at.z - float(spec["y"]) / 1e6) < 0.001, "%s no lugar do Core" % id)
	_expect(layer.npcs["ilda"]["mark"].text == "!" and layer.npcs["bento"]["mark"].text == "", "sinais no começo: ! e nada")
	_expect(not layer.prompt.visible and not layer.dialogue.visible, "longe: sem aviso e sem conversa")
	var refused: int = main.rejections.size()
	await _key_once(KEY_T)
	_expect(_lore()["talk"] == null and main.rejections.size() == refused, "T longe não pede nada")

	# F7 sem save anterior: tenta o "world" e, sem ele, os anteriores, um de cada vez.
	_tap(KEY_F7)
	for i in 4:
		await _frames(2)
		await _sync()
	_expect(_said("F7 tenta o save \"drops\"") and _said("não há save em \"items\""), "F7 sem save: %s" % [main.messages.slice(-4)])

	await _go(ILDA_SIDE)
	await _stop()
	_expect(layer.prompt.visible and "Guardiã Ilda" in layer.prompt.text, "perto: o aviso diz com quem falar (%s)" % layer.prompt.text)
	await _key_once(KEY_T)
	_expect(layer.dialogue.visible and _lore()["talk"] != null and _lore()["talk"]["npc"] == "ilda", "T abre a conversa")
	if _lore()["talk"] == null:
		return
	_expect(layer._choices.get_child_count() == _lore()["talk"]["options"].size(), "uma linha por opção")
	var pressed: int = main.ability_stats["pressed"]
	await _pick("ask-first")
	await _pick("accept-first")
	_expect(_quest_status("first-steps") == "active" and _said("Missão aceita: Notícias do Batedor"), "aceita: %s" % _quest_status("first-steps"))
	_expect(layer.npcs["ilda"]["mark"].text == "…" and layer.npcs["bento"]["mark"].text == "…", "sinais depois de aceitar: quem deu e quem recebe mostram a missão em andamento (%s, %s)" % [layer.npcs["ilda"]["mark"].text, layer.npcs["bento"]["mark"].text])
	await _pick("ok")
	_expect(not layer.dialogue.visible and _lore()["talk"] == null, "a última opção fecha a conversa")
	_expect(main.ability_stats["pressed"] == pressed, "1-6 na conversa não disparam habilidades")

	await _key_once(KEY_J)
	var text := _journal_text()
	_expect(layer.journal.visible and "Notícias do Batedor — em andamento" in text and "0/1" in text, "diário: " + text)
	await _key_once(KEY_J)
	_expect(not layer.journal.visible, "J fecha o diário")

	var gold := int(_hero()["gold"])
	await _go(BENTO_SIDE)
	await _stop()
	_expect(layer.prompt.visible and "Batedor Bento" in layer.prompt.text, "perto do batedor: " + layer.prompt.text)
	await _key_once(KEY_T)
	_expect(_quest_status("first-steps") == "ready" and layer.npcs["bento"]["mark"].text == "?", "falar cumpre o objetivo")
	await _pick("report")
	_expect(_quest_status("first-steps") == "done" and int(_hero()["gold"]) == gold + 15 and _said("Recompensa: 40 XP e 15 Ouro"), "entregue uma vez: %d Ouro" % int(_hero()["gold"]))
	await _key_once(KEY_ESCAPE)
	_expect(not layer.dialogue.visible and _lore()["talk"] == null, "Esc encerra")
	await _key_once(KEY_T)
	var offered: Array = _lore()["talk"]["options"].map(func(o: Dictionary) -> String: return o["id"])
	_expect(not "report" in offered and "ask-slimes" in offered, "não se entrega de novo: %s" % [offered])
	await _key_once(KEY_ESCAPE)

	# Salvar, reiniciar e carregar: o diário volta do save.
	main.last_error = ""
	_tap(KEY_F5)
	await _frames(2)
	await _sync()
	_expect(main.last_error.is_empty(), "salvar: " + main.last_error)
	_tap(KEY_R)
	await _frames(2)
	await _sync()
	await _frames(3)
	_expect(_quest_status("first-steps") == "available" and _layer() != null and _layer().npcs["ilda"]["mark"].text == "!", "reiniciar: diário vazio")
	_tap(KEY_F9)
	await _frames(2)
	await _sync()
	await _frames(3)
	_expect(_quest_status("first-steps") == "done" and int(_hero()["gold"]) == gold + 15, "carregar traz o diário: %s" % _quest_status("first-steps"))
	_expect(_layer() != null and _layer().npcs.size() == 2 and main.find_children("Npc_*", "", true, false).size() == 2, "sem NPCs duplicados")
	if _layer() != null:
		quest_extra = _layer().stats.duplicate()
