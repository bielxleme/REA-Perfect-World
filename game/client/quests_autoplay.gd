extends "res://gear_autoplay.gd"
# Verificação do LOTE-049-A no cliente (NPCs, conversa e diário). Os ticks são chamados aqui (main.manual), sem relógio. Só
# apresentação e pedidos: quem aceita, conta e paga é o Core; aqui se confere que a tela mostra o que ele disse.
#
# --suite quests (cenário padrão da região, 0.12.0; requer --saves): os dois NPCs desenhados com nome e sinal; T longe não
#   faz nada; perto, o aviso aparece e T abre a conversa; 1-6 escolhem sem disparar habilidades; aceitar a primeira missão;
#   o diário (J) a mostra em andamento; falar com o batedor a cumpre e entrega uma vez; Esc encerra; salvar, reiniciar e
#   carregar trazem o diário de volta; F7 sem save anterior tenta o "world" e os outros, um de cada vez.
# LOTE-049-A-R1: o aviso e a conversa ficam acima da barra de habilidades e dentro da janela em cinco tamanhos; as opções e o
#   "Abandonar" do diário respondem ao clique pelo viewport (pressionar, estados do Core chegando, soltar), e um clique num
#   painel não pede alvo, ataque, habilidade nem coleta; 1-6 e Esc seguem valendo.

const ILDA_SIDE := Vector2(10.6, 42.2)
const BENTO_SIDE := Vector2(17.7, 36.8)
const SIZES := [Vector2i(1152, 648), Vector2i(1920, 1080), Vector2i(1280, 720), Vector2i(1024, 576), Vector2i(800, 600)]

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

# Um clique de verdade, pelo viewport: pressiona, deixa o Core mandar estados com o botão segurado e solta.
func _viewport_click(at: Vector2, pressed: bool) -> void:
	var event := InputEventMouseButton.new()
	event.button_index = MOUSE_BUTTON_LEFT
	event.pressed = pressed
	event.position = at
	event.global_position = at
	main.get_viewport().push_input(event, true)

func _click_at(at: Vector2) -> void:
	_viewport_click(at, true)
	await _frames(1)
	await _settled_tick()
	_viewport_click(at, false)
	await _frames(1)
	await _settled_tick()
	await _sync()
	await _frames(2)

# Clica numa coisa do painel e confere que só o pedido esperado saiu: nada de alvo, ataque, habilidade ou coleta atrás dele.
func _click_only(at: Vector2, wanted: String, label: String) -> void:
	var before: Dictionary = main.asked.duplicate()
	var pressed: int = main.ability_stats["pressed"]
	var target: Variant = _hero()["target"]
	await _click_at(at)
	var extra := {}
	for type in main.asked:
		var grown: int = int(main.asked[type]) - int(before.get(type, 0))
		if grown != (1 if type == wanted else 0):
			extra[type] = grown
	if wanted != "" and not main.asked.has(wanted):
		extra[wanted] = 0
	_expect(extra.is_empty() and main.ability_stats["pressed"] == pressed and _hero()["target"] == target,
		"%s: só %s pelo mouse (diferenças %s)" % [label, wanted if wanted != "" else "nada", extra])

func _click_option(option: String) -> void:
	var shown: Array = _lore()["talk"]["options"].map(func(o: Dictionary) -> String: return o["id"])
	_expect(option in shown, "a opção %s está na tela: %s" % [option, shown])
	var button: Button = _layer()._choices.get_child(shown.find(option))
	await _click_only(button.get_global_rect().get_center(), "choose", "clique em %s" % option)

# O aviso, a conversa e o diário dentro da janela, sem cobrir a barra de habilidades nem uns aos outros.
func _clear(label: String) -> void:
	var layer := _layer()
	var screen: Rect2 = main.get_viewport().get_visible_rect()
	var bar: Rect2 = main.ability_bar.get_global_rect()
	var shown: Array = [layer.prompt, layer.dialogue, layer.journal].filter(func(c: Control) -> bool: return c.visible)
	for i in shown.size():
		var rect: Rect2 = shown[i].get_global_rect()
		_expect(screen.encloses(rect) and not rect.intersects(bar), "%s, %s: %s dentro da janela e fora da barra %s" % [label, shown[i].name, rect, bar])
		for other in shown.slice(i + 1):
			_expect(not rect.intersects(other.get_global_rect()), "%s: %s e %s não se cobrem" % [label, shown[i].name, other.name])
	if layer.prompt.visible:
		_expect(layer.prompt.get_theme_font_size("font_size") >= 16 and not layer.prompt.text.is_empty(), "%s: aviso legível" % label)

func _sizes(label: String) -> void:
	for size in SIZES:
		main.get_tree().root.size = size
		await _frames(3)
		_clear("%s em %dx%d" % [label, size.x, size.y])
	main.get_tree().root.size = SIZES[0]
	await _frames(3)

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
	await _sizes("aviso")
	await _key_once(KEY_T)
	_expect(layer.dialogue.visible and _lore()["talk"] != null and _lore()["talk"]["npc"] == "ilda", "T abre a conversa")
	if _lore()["talk"] == null:
		return
	_expect(layer._choices.get_child_count() == _lore()["talk"]["options"].size(), "uma linha por opção")
	await _sizes("conversa")
	var drawn: Node = layer._choices.get_child(0)
	await _settled_tick()
	_expect(layer._choices.get_child(0) == drawn, "um estado igual não refaz os botões da conversa")
	var box: Rect2 = layer.dialogue.get_global_rect()
	await _click_only(box.position + Vector2(box.size.x - 6, 6), "", "clique no fundo da conversa")
	_expect(layer.dialogue.visible and _lore()["talk"] != null, "o fundo da conversa não a fecha")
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
	await _click_option("report")
	_expect(_quest_status("first-steps") == "done" and int(_hero()["gold"]) == gold + 15 and _said("Recompensa: 40 XP e 15 Ouro"), "entregue uma vez, pelo mouse: %d Ouro" % int(_hero()["gold"]))
	await _key_once(KEY_ESCAPE)
	_expect(not layer.dialogue.visible and _lore()["talk"] == null, "Esc encerra")
	await _key_once(KEY_T)
	var offered: Array = _lore()["talk"]["options"].map(func(o: Dictionary) -> String: return o["id"])
	_expect(not "report" in offered and "ask-slimes" in offered, "não se entrega de novo: %s" % [offered])
	await _click_option("ask-slimes")
	await _click_option("accept-slimes")
	_expect(_quest_status("slime-trouble") == "active" and _said("Missão aceita: Gosma no Prado"), "aceita pelo mouse: %s" % _quest_status("slime-trouble"))
	await _pick("ok")
	_expect(not layer.dialogue.visible, "1 fecha depois dos cliques")

	# O diário pelo mouse: "Abandonar" responde ao clique mesmo com estados chegando entre o pressionar e o soltar.
	await _key_once(KEY_J)
	await _sizes("diário")
	var quit: Button = layer._entries.get_node_or_null("abandon-slime-trouble")
	_expect(quit != null and quit.is_visible_in_tree(), "o diário mostra Abandonar")
	if quit != null:
		await _settled_tick()
		_expect(layer._entries.get_node_or_null("abandon-slime-trouble") == quit, "um estado igual não refaz o diário")
		layer._scroll.ensure_control_visible(quit)   # numa janela baixa o diário rola; o jogador rolaria até o botão
		await _frames(2)
		var at: Vector2 = quit.get_global_rect().get_center()
		var motion := InputEventMouseMotion.new()
		motion.position = at
		motion.global_position = at
		main.get_viewport().push_input(motion, true)
		await _frames(1)
		var hovered: Control = main.get_viewport().gui_get_hovered_control()
		_expect(hovered == quit, "o mouse sobre Abandonar acerta o botão: %s em %s" % [hovered, at])
		await _click_only(at, "abandon", "clique em Abandonar")
	_expect(_quest_status("slime-trouble") == "available" and _said("Missão abandonada: Gosma no Prado"), "abandonada pelo mouse: %s" % _quest_status("slime-trouble"))
	_expect("Notícias do Batedor — concluída" in _journal_text(), "concluída numa linha: " + _journal_text())
	var page: Rect2 = layer.journal.get_global_rect()
	await _click_only(page.position + Vector2(page.size.x - 6, 6), "", "clique no fundo do diário")
	await _key_once(KEY_ESCAPE)
	_expect(not layer.journal.visible, "Esc fecha o diário")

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
