extends "res://npc_autoplay.gd"
# Verificação do LOTE062 no cliente (HUD responsivo). Os ticks são chamados aqui (main.manual), sem relógio. Só apresentação:
# confere retângulos, cliques e texto na tela pelo viewport. Sem janela, o desenho, a fonte na tela e a escala do sistema não
# são conferidos, e o tamanho mínimo é conferido pela conta e pelo limite do próprio motor, não arrastando a borda.
#
# --suite hud (cenário padrão da região, 0.18.0; requer --saves): montagem e referências; a regra do tamanho mínimo e a da escala
#   (com a passagem perto de 900 px); sete tamanhos com HUD fixo dentro da tela e sem sobreposição; volta entre compacto e normal;
#   conversa, oficina, inventário, diário, mapa regional, ajuda e painel técnico fora das barras; arraste livre; cliques que não
#   atravessam; F1, F3 e F4; alertas que o espaço não esconde; histórico por categoria e recolhível; textos do mundo em altura
#   controlada; contraste da barra de habilidades; rastreador recolhível.
# Últimas correções (SRC-195): leitura do histórico preservada, histórico vazio só com o cabeçalho, escolha de recolhê-lo, alertas
#   no histórico na chegada e marcados quando se resolvem, recusas de save sem identificadores e com o risco no F4, dica de
#   interação fora do histórico e número do atalho separado do nome da habilidade.

const HudLayoutScript := preload("res://hud_layout.gd")
const HudHistoryScript := preload("res://hud_history.gd")
const WorldTextScript := preload("res://world_text.gd")
const HUD_SIZES := [Vector2i(800, 576), Vector2i(800, 600), Vector2i(1024, 576), Vector2i(1152, 648), Vector2i(1280, 720),
	Vector2i(1920, 1080), Vector2i(2560, 1080)]
const PROMPT_SIZES := [Vector2i(800, 576), Vector2i(1024, 576), Vector2i(1280, 720), Vector2i(1920, 1080)]
const SCALE_SIZES := [[Vector2i(1599, 900), 1.0], [Vector2i(1600, 896), 1.0], [Vector2i(1600, 899), 1.0], [Vector2i(1600, 900), 1.25],
	[Vector2i(1600, 904), 1.25], [Vector2i(1440, 900), 1.0], [Vector2i(1920, 1080), 1.25], [Vector2i(2560, 1440), 1.25], [Vector2i(3840, 2160), 1.25]]

var hud_extra := {"sizes": {}}

func _extra() -> Dictionary:
	var base := super()
	base["hud"] = hud_extra
	return base

func _suite(suite: String) -> void:
	match suite:
		"hud":
			await _hud_suite()
		_:
			await super(suite)

func _hud() -> Node:
	return main.hud

func _screen_rect() -> Rect2:
	return main.get_viewport().get_visible_rect()

func _at_size(size: Vector2i) -> void:
	await _resize(size)
	await _frames(4)

func _hud_suite() -> void:
	DisplayServer.window_set_flag(DisplayServer.WINDOW_FLAG_MOUSE_PASSTHROUGH, true)
	await _at_size(SIZES[0])
	await _until(_idle)
	await _sync()
	await _frames(3)
	main.yaw = 0.0
	_hud_built()
	await _hud_minimum()
	await _hud_scale()
	await _hud_zones()
	_hud_names()
	await _hud_modes()
	await _hud_keys()
	await _hud_notices()
	await _hud_resolution()
	await _hud_bar()
	await _hud_world_text()
	await _hud_windows()
	await _hud_clicks()
	await _hud_prompt()
	await _hud_save_texts()
	await _hud_real_uncertain()
	await _hud_history()
	await _hud_reading()
	_expect(main.uncertain.is_empty() and main.bridge.ready() and main.predictor.divergences == 0, "Core disponível e previsão sem divergência")
	print("hud: ", JSON.stringify(hud_extra))

func _hud_built() -> void:
	print("hud: montagem")
	var vitals: Control = _hud().vitals
	_expect(main.title.is_visible_in_tree() and vitals.is_ancestor_of(main.title) and vitals.is_ancestor_of(main.info)
		and vitals.is_ancestor_of(main.log_label), "título no painel do estado; o estado completo e os avisos seguem mantidos nele")
	_expect(not main.info.is_visible_in_tree() and not main.log_label.is_visible_in_tree(), "o texto corrido e os avisos saem do painel do estado")
	_expect(_hud().alarm.is_ancestor_of(_hud().alerts) and _hud().alarm.is_ancestor_of(_hud().core_alert) and not vitals.is_ancestor_of(_hud().alerts),
		"os alertas têm área própria")
	_expect(_hud().history.is_visible_in_tree() and not _hud().history.collapsed, "o histórico aparece, aberto")
	for key in main.bars:
		_expect(vitals.is_ancestor_of(main.bars[key]["bar"]), "barra de %s no painel" % key)
	_expect(not main.status_label.is_visible_in_tree(), "o estado do Core sai da tela do jogador")
	_expect(_hud().help_window == null and _hud().tech_window == null and not main.windows.windows.has("help") and not main.windows.windows.has("technical"),
		"ajuda e painel técnico só existem depois do primeiro uso")
	_expect(_hud().help_button.is_visible_in_tree() and "F1" in _hud().help_button.text and _hud().help_button.accessibility_name != "", "indicação de F1 à vista")
	_expect(main.title.text.begins_with("Herói — Nível ") and not main.hero_id in main.info.text, "sem identificadores: %s / %s" % [main.title.text, main.info.text])
	_expect(_hud().minimum == Vector2i.ZERO and main.options.has("report"), "execução automática: o mínimo não é aplicado sozinho")

# A conta do mínimo, com a moldura e a área útil, e o limite que ele impõe à área interna.
func _hud_minimum() -> void:
	print("hud: tamanho mínimo")
	var rule := func(usable: Vector2i, chrome: Vector2i) -> Vector2i: return HudLayoutScript.minimum_for(usable, chrome)
	_expect(rule.call(Vector2i(1920, 1040), Vector2i(16, 39)) == Vector2i(800, 576), "tela comum: 800×576 internos")
	_expect(rule.call(Vector2i(1366, 728), Vector2i(16, 39)) == Vector2i(800, 576), "1366×768: cabe com a moldura")
	_expect(rule.call(Vector2i(1024, 560), Vector2i(16, 39)) == Vector2i(800, 521), "área útil baixa: o que cabe")
	_expect(rule.call(Vector2i(800, 600), Vector2i(16, 39)) == Vector2i(784, 561), "área útil estreita: o que cabe")
	_expect(rule.call(Vector2i.ZERO, Vector2i.ZERO) == Vector2i(800, 576), "sem informação da área útil: 800×576")
	var root := main.get_tree().root
	var before := root.min_size
	_hud().apply_minimum()
	hud_extra["minimum_applied"] = [_hud().minimum.x, _hud().minimum.y]
	await _resize(Vector2i(640, 360))
	_expect(root.size.x >= _hud().minimum.x and root.size.y >= _hud().minimum.y and _hud().minimum.x > 0,
		"com o mínimo aplicado a área interna não passa dele: %s de %s" % [root.size, _hud().minimum])
	root.min_size = before
	_hud().minimum = Vector2i.ZERO
	await _at_size(SIZES[0])

# A escala é escolhida pelo tamanho da janela, inteira em 1,0 ou em 1,25; nunca 1,5 sem avaliação.
func _hud_scale() -> void:
	print("hud: escala")
	var root := main.get_tree().root
	for case in SCALE_SIZES:
		_expect(HudLayoutScript.scale_for(case[0]) == case[1], "%s: escala %.2f" % [case[0], case[1]])
	for case in SCALE_SIZES.slice(0, 7):
		var size: Vector2i = case[0]
		await _at_size(size)
		var logical := _screen_rect().size
		_expect(root.content_scale_factor == case[1] and logical.distance_to(Vector2(size) / float(case[1])) <= 1.0,
			"%s: escala %.2f, área lógica %s" % [size, root.content_scale_factor, logical])
		_zones("escala em %dx%d" % [size.x, size.y])
		_ability_names("escala em %dx%d" % [size.x, size.y])
		# O que se vê e onde se clica continuam no mesmo lugar: um movimento em px da janela chega em px lógicos.
		var target := logical * 0.5 + Vector2(60, -40)
		var motion := InputEventMouseMotion.new()
		motion.position = target * root.content_scale_factor
		motion.global_position = motion.position
		main.get_viewport().push_input(motion, false)
		await _frames(2)
		_expect(main._pointer_at.distance_to(target) <= 1.0, "%s: o ponteiro chega onde se vê: %s em vez de %s" % [size, main._pointer_at, target])
		var hero: Vector2 = main.camera.unproject_position(main.views[main.hero_id]["node"].position)
		_expect(_screen_rect().has_point(hero), "%s: o herói projetado cai dentro da área lógica: %s" % [size, hero])
	await _at_size(SIZES[0])

# O HUD fixo: tudo dentro da tela e nenhum par sobreposto.
func _fixed() -> Dictionary:
	var parts := {"vitals": _hud().vitals, "alarm": _hud().alarm, "history": _hud().history, "bar": main.ability_bar._row,
		"tracker": _layer().tracker, "target": main.target_panel, "minimap": main.windows.windows.get("minimap")}
	var rects := {}
	for name in parts:
		var part: Control = parts[name]
		if part != null and part.is_visible_in_tree():
			rects[name] = part.get_global_rect()
	return rects

func _zones(label: String) -> void:
	var screen := _screen_rect()
	var rects := _fixed()
	var names: Array = rects.keys()
	for i in names.size():
		var rect: Rect2 = rects[names[i]]
		_expect(screen.encloses(rect), "%s: %s dentro da tela (%s em %s)" % [label, names[i], rect, screen.size])
		for k in i:
			_expect(not rect.intersects(rects[names[k]]), "%s: %s e %s não se cobrem (%s, %s)" % [label, names[i], names[k], rect, rects[names[k]]])

func _with_target() -> void:
	main.command("target-nearest")
	await _settled_tick()
	await _frames(2)

func _hud_zones() -> void:
	print("hud: zonas")
	await _with_target()
	for size: Vector2i in HUD_SIZES:
		await _at_size(size)
		_zones("%dx%d" % [size.x, size.y])
		_ability_names("%dx%d" % [size.x, size.y])
		var rects := _fixed()
		var measured := {}
		for name in rects:
			var r: Rect2 = rects[name]
			measured[name] = [r.position.x, r.position.y, r.size.x, r.size.y]
		hud_extra["sizes"]["%dx%d" % [size.x, size.y]] = measured
		await _shoot("hud-%dx%d" % [size.x, size.y])
	hud_extra["target_shown"] = main.target_panel.visible
	await _at_size(SIZES[0])

# Nos botões de habilidade nenhuma palavra é partida, o nome cabe na altura, a fonte não muda e a dica traz o nome inteiro.
func _ability_names(label: String) -> void:
	var bar: Control = main.ability_bar
	for id: String in bar.order:
		var name_label: Label = bar.slots[id]["name"]
		var font := name_label.get_theme_font("font")
		var size := name_label.get_theme_font_size("font_size")
		for word in name_label.text.split(" "):
			var wide := font.get_string_size(word, HORIZONTAL_ALIGNMENT_LEFT, -1, size).x
			_expect(wide <= name_label.size.x, "%s: a palavra \"%s\" cabe no botão (%.0f em %.0f px)" % [label, word, wide, name_label.size.x])
		_expect(size == bar.NAME_SIZE and name_label.get_visible_line_count() == name_label.get_line_count(), "%s: %s inteiro, fonte %d" % [label, name_label.text, size])
		_expect(bar.entries[id]["name"] in bar.slots[id]["button"].tooltip_text, "%s: a dica traz o nome inteiro" % label)
		# O atalho tem a própria faixa: não se confunde com o nome nem encosta no custo.
		var key: Label = bar.slots[id]["key"]
		var plate := key.get_global_rect()
		_expect(key.text == str(bar.order.find(id) + 1) and name_label.text == bar.entries[id]["name"], "%s: atalho %s fora do nome \"%s\"" % [label, key.text, name_label.text])
		_expect(key.is_visible_in_tree() and bar.slots[id]["button"].get_global_rect().encloses(plate) and not plate.intersects(name_label.get_global_rect())
			and not plate.intersects(bar.slots[id]["cost"].get_global_rect()), "%s: atalho %s em %s, nome em %s" % [label, key.text, plate, name_label.get_global_rect()])
		_expect(not name_label.get_global_rect().intersects(bar.slots[id]["cost"].get_global_rect().grow(-2.0)), "%s: nome e custo de %s separados" % [label, id])

static func _contrast(a: Color, b: Color) -> float:
	var light := maxf(a.get_luminance(), b.get_luminance())
	var dark := minf(a.get_luminance(), b.get_luminance())
	return (light + 0.05) / (dark + 0.05)

# Nome e custo legíveis sobre o fundo do botão (luminância linear), conhecidos ou não.
func _bar_contrast() -> void:
	var bar: Control = main.ability_bar
	var badge := _contrast(bar.KEY_COLOR.srgb_to_linear(), bar.KEY_PLATE.srgb_to_linear())
	_expect(badge >= 4.5, "número do atalho sobre a plaqueta: %.1f:1" % badge)
	for unknown: bool in [false, true]:
		var fill: Color = (bar.UNKNOWN if unknown else bar.KNOWN)[0]
		for text: Color in [bar.NAME_COLOR[unknown], bar.COST_COLOR[unknown], bar.COST_BLOCKED]:
			var ratio := _contrast(text.srgb_to_linear(), fill.srgb_to_linear())
			var lit := _contrast(text.srgb_to_linear(), fill.lightened(0.08).srgb_to_linear())
			_expect(ratio >= 4.5 and lit >= 4.5, "texto %s sobre %s: %.1f:1 e %.1f:1 sob o mouse" % [text.to_html(false), fill.to_html(false), ratio, lit])
	for id: String in bar.order:
		var why: String = bar.blocked(id, main.entity(main.hero_id), float(main.state["tick"]))
		var unknown := why == "learning" or why == "level"
		var style := bar.slots[id]["button"].get_theme_stylebox("normal") as StyleBoxFlat
		_expect(style.bg_color == (bar.UNKNOWN if unknown else bar.KNOWN)[0] and bar.slots[id]["name"].get_theme_color("font_color") == bar.NAME_COLOR[unknown],
			"%s: o botão mostra o estado recebido (%s)" % [id, why if why != "" else "disponível"])

# Na apresentação, nomes; os identificadores continuam no painel técnico.
func _hud_names() -> void:
	print("hud: nomes")
	for e: Dictionary in main.state["entities"]:
		var tag: String = main.views[e["id"]]["tag"].text
		_expect(not e["id"] in tag and tag.begins_with("Herói" if e["id"] == main.hero_id else _hud().display_name(e["id"])), "rótulo com nome: %s (%s)" % [tag, e["id"]])

func _hud_modes() -> void:
	print("hud: compacto e normal")
	var bar: Control = main.ability_bar
	var health: Control = main.bars["health"]["bar"]
	for turn in 2:
		await _at_size(Vector2i(1920, 1080))
		_expect(not _hud().compact and health.size.x == 232.0 and bar.slots[bar.order[0]]["button"].size.x == 112.0 and not _layer()._fold.visible,
			"normal (volta %d): barras de 232, botões de 112, rastreador sem botão: %s" % [turn, [health.size.x, bar.slots[bar.order[0]]["button"].size]])
		_expect(_hud().vitals.size.x <= 252.0 and _hud().vitals.size.y <= 140.0, "normal (volta %d): estado compacto: %s" % [turn, _hud().vitals.size])
		await _at_size(Vector2i(800, 576))
		_expect(_hud().compact and health.size.x == 232.0 and bar.slots[bar.order[0]]["button"].size.x == 108.0 and _layer()._fold.visible,
			"compacto (volta %d): barras de 232, botões de 108, rastreador recolhível: %s" % [turn, [health.size.x, bar.slots[bar.order[0]]["button"].size]])
		_expect(_hud().vitals.size.x <= 252.0 and _hud().vitals.size.y <= 140.0, "compacto (volta %d): estado compacto: %s" % [turn, _hud().vitals.size])
	# O rastreador recolhe e reabre pelo botão, sem pedir nada ao Core.
	var tracker: Control = _layer().tracker
	var before: Dictionary = main.asked.duplicate()
	var folded: bool = _layer()._folded
	await _hit(_layer()._fold)
	await _frames(3)
	_expect(_layer()._folded != folded and main.asked == before, "o botão alterna o rastreador sem pedir nada")
	await _hit(_layer()._fold)
	await _frames(3)
	_expect(_layer()._folded == folded and tracker.visible and _layer().tracker_text() != "\n", "e volta, com o texto")
	_layer()._fold_choice = -1
	await _at_size(SIZES[0])

func _hud_keys() -> void:
	print("hud: F1 e F3")
	var keys: Dictionary = main.controls.get("keys", {})
	var used: Array = keys.values()
	for value in used:
		_expect(used.count(value) == 1, "tecla usada uma vez: %s" % value)
	for fixed: Key in [KEY_F2, KEY_F5, KEY_F6, KEY_F7, KEY_F8, KEY_F9, KEY_T, KEY_J, KEY_H, KEY_P, KEY_F, KEY_G, KEY_C, KEY_R, KEY_Z, KEY_V]:
		_expect(fixed != _hud().help_key and fixed != _hud().tech_key and fixed != _hud().alerts_key, "F1, F3 e F4 não repetem %s" % OS.get_keycode_string(fixed))
	for size: Vector2i in [Vector2i(800, 576), SIZES[0]]:
		await _at_size(size)
		var before: Dictionary = main.asked.duplicate()
		await _key_once(_hud().help_key)
		var help: Control = _hud().help_window
		_expect(help.visible and "WASD" in _hud()._help_label.text and not "sintéticos" in _hud()._help_label.text, "F1 mostra os controles em %s" % size)
		_expect(_screen_rect().encloses(help.get_global_rect()) and not help.get_global_rect().intersects(main.ability_bar._row.get_global_rect())
			and not help.get_global_rect().intersects(main.bars["health"]["bar"].get_global_rect()), "a ajuda não cobre barras em %s: %s" % [size, help.get_global_rect()])
		await _key_once(KEY_ESCAPE)
		_expect(not help.visible, "Esc fecha a ajuda, sem sair do jogo")
		await _key_once(_hud().tech_key)
		var tech: Control = _hud().tech_window
		_expect(tech.visible and tech.is_ancestor_of(main.status_label) and main.status_label.is_visible_in_tree() and "slot" in main.status_label.text and "sintéticos" in _hud()._tech_label.text,
			"F3 mostra o painel técnico: " + main.status_label.text)
		_expect(_screen_rect().encloses(tech.get_global_rect()) and not tech.get_global_rect().intersects(main.ability_bar._row.get_global_rect())
			and not tech.get_global_rect().intersects(main.bars["health"]["bar"].get_global_rect()), "o painel técnico não cobre barras: %s" % tech.get_global_rect())
		await _key_once(_hud().tech_key)
		_expect(not tech.visible and main.asked == before, "F3 fecha; nada foi pedido ao Core")
	await _hit(_hud().help_button)
	await _frames(2)
	_expect(_hud().help_window.visible, "o indicador de F1 também abre pelo mouse")
	await _key_once(_hud().help_key)
	_expect(not _hud().help_window.visible, "e F1 fecha")

func _alert_text() -> String:
	return "\n".join(_hud().active)

# Todas as linhas de um rótulo estão desenhadas e dentro de quem o contém.
func _whole(label: Label, holder: Control, what: String) -> void:
	_expect(label.get_visible_line_count() == label.get_line_count() and holder.get_global_rect().grow(0.5).encloses(label.get_global_rect()),
		"%s inteiro: %d de %d linhas, %s em %s" % [what, label.get_visible_line_count(), label.get_line_count(), label.get_global_rect(), holder.get_global_rect()])

# Os alertas no painel próprio: os que aparecem estão inteiros; os que não cabem são contados à vista.
func _alert_column(label: String) -> void:
	var hud: Node = _hud()
	var shown := 0
	for text: String in hud.active:
		if text in hud.alerts.text:
			shown += 1
	_expect(shown + hud.hidden_alerts == hud.active.size(), "%s: nenhum alerta some sem conta: %d + %d de %d" % [label, shown, hud.hidden_alerts, hud.active.size()])
	_expect(hud.alarm.visible and hud.alarm.get_global_rect().position.y >= hud.vitals.get_global_rect().end.y, "%s: os alertas ficam abaixo do estado" % label)
	if shown > 0:
		_whole(hud.alerts, hud.alarm, label + ": alertas")
	_expect(hud.more_button.visible == (hud.hidden_alerts > 0), "%s: o botão dos que faltam aparece quando faltam" % label)
	if hud.hidden_alerts > 0:
		_expect("%d alerta" % hud.hidden_alerts in hud.more_button.text and "F4" in hud.more_button.text and hud.more_button.accessibility_name != ""
			and hud.alarm.get_global_rect().grow(0.5).encloses(hud.more_button.get_global_rect()), "%s: a contagem está à vista: %s" % [label, hud.more_button.text])
	var body: Control = hud.history.body
	var lines := 4 if hud.compact else 7
	_expect(body.size.y <= lines * HudHistoryScript.LINE + 1.0, "%s: histórico com altura limitada: %s" % [label, body.size])
	_expect(hud.alarm.get_global_rect().end.y <= main.ability_bar.get_global_rect().position.y
		and not hud.alarm.get_global_rect().intersects(hud.history.get_global_rect()), "%s: os alertas acabam antes do histórico e da barra" % label)

# A lista completa, pelo botão e pela tecla: cada alerta por extenso, numa janela dentro da tela.
func _full_list(label: String) -> void:
	var hud: Node = _hud()
	for way in ["botão", "tecla"]:
		if way == "botão" and hud.more_button.visible:
			await _hit(hud.more_button)
			await _frames(3)
		else:
			await _key_once(hud.alerts_key)
		var window: Control = hud.alerts_window
		_expect(window.visible, "%s: a lista abre por %s" % [label, way])
		var places: Array = []
		for i in hud.active.size():
			var more: String = hud.advice(hud._raw[i], hud._origin.get(hud._raw[i], ["", ""])[0])
			var block: String = hud.active[i] if more == "" else hud.active[i] + "\n" + more
			places.append(hud._alerts_label.text.find(block))
			_expect(places[-1] >= 0, "%s: a lista tem o alerta e o que fazer: %s" % [label, block])
		var sorted := places.duplicate()
		sorted.sort()
		_expect(places == sorted, "%s: a lista segue a ordem do HUD: %s" % [label, places])
		var unsure: bool = hud._raw.any(func(raw: String) -> bool: return raw.begins_with("Core sem resposta") or raw.begins_with("Fabricação sem confirmação"))
		_expect(hud._alerts_label.text.count("Nada é repetido sozinho") == (1 if unsure else 0), "%s: o aviso comum aparece uma vez só" % label)
		_expect(not _technical(hud._alerts_label.text), "%s: a lista não tem termos técnicos: %s" % [label, hud._alerts_label.text])
		_expect(hud._alerts_label.get_visible_line_count() == hud._alerts_label.get_line_count() and _screen_rect().encloses(window.get_global_rect()),
			"%s: lista por extenso e dentro da tela: %s" % [label, window.get_global_rect()])
		if way == "tecla":
			await _shoot("hud-alertas-%dx%d" % [int(_screen_rect().size.x), int(_screen_rect().size.y)])
		await _key_once(KEY_ESCAPE)
		_expect(not window.visible, "%s: Esc fecha a lista" % label)

# Nomes de slot, códigos e termos da ligação com o Core não são texto de jogador.
func _technical(text: String) -> bool:
	return ["SAVE_", "incerto", "Core ", "slot", "\"", "--", "crafting", "long-travel", "travel-autosave", "0.1"].any(func(term: String) -> bool: return term in text)

# A linha do histórico que tem `part`, ou vazio.
func _past_line(part: String) -> String:
	for line: String in _hud().history.body.get_parsed_text().split("\n"):
		if part in line:
			return line
	return ""

# A altura limitada é dos avisos comuns; recusas e resultados incertos ficam à parte, inteiros ou contados.
func _hud_notices() -> void:
	print("hud: avisos")
	await _at_size(Vector2i(800, 576))
	main.messages.clear()
	main._note("Core sem resposta: resultado de move incerto; não será reenviado")
	main._asking = "save"   # como numa resposta de salvar: a recusa sai explicada
	main._note("recusado: SAVE_CONFLICT")
	main._note("recusado: ON_COOLDOWN")
	for i in 8:
		main._note("aviso comum %d, com texto bastante longo para quebrar em mais de uma linha da coluna" % i)
	await _frames(3)
	var shown := _alert_text()
	_expect("Não sabemos se o último movimento foi concluído" in shown and not "incerto" in shown, "o resultado incerto continua nos alertas, em linguagem comum: " + shown)
	_expect("não carregou" in shown and "Shift+F5 substitui" in shown and not _technical(shown), "a recusa de save continua nos alertas, sem slot nem código: " + shown)
	_expect("em recarga" in shown, "a recusa recente continua nos alertas")
	var past: String = _hud().history.body.get_parsed_text()
	_expect("Aviso comum 7" in past and "Aviso comum 0" in past and _hud().history.body.get_v_scroll_bar().value > 0.0, "os comuns vão para o histórico, no mais novo: " + past)
	_expect(past.count("Não sabemos se o último movimento") == 1 and past.count("não carregou") == 1 and past.count("em recarga") == 1,
		"os alertas entram no histórico na chegada, uma vez: " + past)
	_expect(not "resolvido" in past, "nenhum ainda está resolvido")
	_expect(_hud().alerts.text != "" and _hud().alerts.text == _alert_text().left(_hud().alerts.text.length()), "o mais importante que cabe está no painel: " + _hud().alerts.text)
	_zones("com muitos avisos em 800x576")
	_expect(_hud().vitals.get_global_rect().size.x < 300.0 and _hud().alarm.get_global_rect().size.x < 300.0, "um aviso longo não alarga os painéis: %s %s" % [_hud().vitals.size, _hud().alarm.size])
	await _key_once(_hud().tech_key)
	var tech: String = _hud()._tech_label.text
	var places: Array = _hud()._raw.map(func(raw: String) -> int: return tech.find(") " + raw))
	var sorted := places.duplicate()
	sorted.sort()
	_expect(places.size() == _hud().active.size() and not -1 in places and places == sorted, "o F3 guarda o texto técnico de cada alerta, na ordem do F4: %s" % [places])
	await _key_once(_hud().tech_key)
	_alert_column("três alertas em 800x576")
	await _shoot("hud-avisos-800x576")
	await _full_list("três alertas em 800x576")
	# Muitos alertas críticos: os que não cabem são contados e todos se leem na lista.
	var others := ["save", "load", "craft", "cast", "attack", "stop"]
	for op: String in others:
		main._note(_uncertain_text(op))
	await _frames(3)
	_expect(_hud().criticals.size() == 8 and _hud().hidden_alerts > 0, "com oito críticos há alertas além do espaço: %d" % _hud().hidden_alerts)
	_alert_column("muitos alertas em 800x576")
	await _shoot("hud-muitos-alertas-800x576")
	await _full_list("muitos alertas em 800x576")
	await _at_size(Vector2i(1920, 1080))
	_alert_column("muitos alertas em 1920x1080")
	_expect(_hud().hidden_alerts == 0, "na tela alta todos cabem na coluna: %d de fora" % _hud().hidden_alerts)
	await _at_size(Vector2i(800, 576))
	_hud().criticals = _hud().criticals.filter(func(c: String) -> bool: return not others.any(func(op: String) -> bool: return c == _uncertain_text(op)))
	_hud().refusals.clear()
	_hud().compose()
	_expect("Não sabemos se" in _alert_text() and "não carregou" in _alert_text() and not "em recarga" in _alert_text(), "vencida a recusa, o que é sério fica")
	_expect(_hud().history.body.get_parsed_text().count("em recarga") == 1, "a recusa vencida não se repete no histórico")
	await _frames(3)
	_alert_column("dois críticos em 800x576")
	await _shoot("hud-criticos-800x576")
	main._note("resposta tardia do Core aplicada (move)")
	_expect(not "Não sabemos se" in _alert_text(), "a resposta tardia encerra o aviso de incerto")
	_expect("resolvido" in _past_line("Não sabemos se o último movimento"), "a linha do resultado incerto fica marcada: " + _past_line("Não sabemos se o último movimento"))
	_expect(not "resolvido" in _past_line("não carregou"), "e a recusa, ainda de pé, não")
	_hud().resolved("load")
	_expect(not "não carregou" in _alert_text() and _hud().criticals.is_empty(), "carregar resolve a recusa de save")
	_expect("resolvido" in _past_line("não carregou") and _hud().history.body.get_parsed_text().count("não carregou") == 1, "marcada, sem outra linha")
	_hud().refusals.clear()
	main.messages.clear()
	_hud().compose()
	await _frames(2)
	_expect(not _hud().alarm.visible and not _hud().alerts.visible and not _hud().more_button.visible, "sem alertas, nada fica na área deles")
	# Com pedidos de verdade ao Core: a segunda gravação é recusada e continua à vista; carregar a encerra.
	_tap(KEY_F5)
	await _frames(2)
	await _sync()
	_expect(main.last_error.is_empty() and _hud().criticals.is_empty(), "a primeira gravação passa: " + main.last_error)
	_tap(KEY_F2)   # sessão nova do Core: ela não conhece o save e não o sobrescreve
	await _until(func() -> bool: return main.quest_layer != null and _idle())
	await _sync()
	await _frames(6)
	_tap(KEY_F5)
	await _frames(2)
	await _sync()
	_expect(_hud().criticals.size() == 1 and _hud().alarm.visible and "não carregou" in _hud().alerts.text and not _technical(_hud().alerts.text),
		"a gravação recusada pelo Core fica em destaque: " + _hud().alerts.text)
	_tap(KEY_F9)
	await _frames(2)
	await _sync()
	await _frames(6)
	_expect(main.last_error.is_empty() and _hud().criticals.is_empty(), "carregar encerra o alerta: " + _alert_text())
	await _at_size(SIZES[0])

func _uncertain_text(op: String) -> String:
	return "Core sem resposta: resultado de %s incerto; não será reenviado" % op

# Deixa só o alerta de `text` e o devolve como ficou guardado.
func _only(text: String) -> String:
	_hud().criticals.clear()
	_hud().refusals.clear()
	main.messages.clear()
	main._note(text)
	return "" if _hud().criticals.is_empty() else _hud().criticals[-1]

# `kept` atendidos não encerram o alerta; `ending` encerra.
func _settled_by(text: String, kept: Array, ending: String) -> void:
	var stored := _only(text)
	_expect(stored != "", "é alerta crítico: " + text)
	for tag: String in kept:
		_hud().resolved(tag)
		_expect(stored in _hud().criticals, "\"%s\" não encerra: %s" % [tag, stored])
	_hud().resolved(ending)
	_expect(_hud().criticals.is_empty(), "\"%s\" encerra: %s" % [ending, stored])

# Cada alerta crítico sai só pelo que lhe diz respeito ou por uma sessão nova confirmada pelo Core.
func _hud_resolution() -> void:
	print("hud: o que encerra cada alerta")
	_only(_uncertain_text("move"))
	_tap(KEY_F5)   # um salvar de verdade não diz o que houve com um movimento
	await _frames(2)
	await _sync()
	await _frames(3)
	_expect(main.last_error.is_empty() and _hud().criticals.size() == 1, "salvar atendido não apaga o resultado incerto de outra ação: %s %s" % [main.last_error, _alert_text()])
	for ending: String in ["connect", "restart", "load", "recover", "continue", "migrate"]:
		_settled_by(_uncertain_text("move"), ["save", "autosave", "advance", "move"], ending)
	var stored := _only(_uncertain_text("move"))
	main._note("resposta tardia do Core aplicada (save)")
	_expect(stored in _hud().criticals, "a resposta tardia de outro pedido não o encerra")
	main._note("resposta tardia do Core aplicada (move)")
	_expect(_hud().criticals.is_empty(), "a resposta tardia do próprio pedido encerra")
	_settled_by("descartado sem envio: save", ["autosave", "advance"], "save")
	for case in [["save", "SAVE_CONFLICT", ["autosave", "advance"], "save"], ["autosave", "SAVE_CONFLICT", ["save", "advance"], "autosave"],
			["load", "SAVE_NOT_FOUND", ["autosave", "advance"], "save"], ["continue", "SAVE_NOT_FOUND", ["save", "advance"], "autosave"]]:
		main._asking = case[0]
		_settled_by("recusado: " + case[1], case[2], case[3])
	_settled_by("Fabricação sem confirmação do Core: nada será reenviado", ["connect", "save", "advance"], "load")
	stored = _only(_uncertain_text("advance"))
	main._note("Core indisponível: pedido recusado (F2 reconecta)")
	_hud().resolved("advance")
	_expect(_hud().criticals == [stored], "o Core voltar a responder encerra só a indisponibilidade: " + _alert_text())
	stored = _only(_uncertain_text("move"))
	main._note("reconectando: sessão nova no estado inicial")
	_expect(stored in _hud().criticals, "tentar reconectar, sem confirmação, não encerra")
	_hud().resolved("connect")
	_hud().refusals.clear()
	main.messages.clear()
	_hud().compose()

# Os nomes do mundo não atravessam a barra: fundos opacos e, com janela, conferidos na imagem.
func _hud_bar() -> void:
	print("hud: barra opaca")
	_bar_contrast()
	var bar: Control = main.ability_bar
	for id: String in bar.order:
		var button: Button = bar.slots[id]["button"]
		for state: String in ["normal", "hover", "pressed", "hover_pressed", "disabled"]:
			var style := button.get_theme_stylebox(state) as StyleBoxFlat
			_expect(style != null and style.draw_center and style.bg_color.a == 1.0, "%s: fundo opaco em %s" % [id, state])
		_expect(button.modulate.a == 1.0 and button.self_modulate.a == 1.0, "%s: botão sem transparência" % id)
	var cast := bar.cast_bar.get_theme_stylebox("background") as StyleBoxFlat
	var effects := bar.effects.get_theme_stylebox("normal") as StyleBoxFlat
	_expect(cast != null and cast.bg_color.a == 1.0 and effects != null and effects.bg_color.a == 1.0, "conjuração e efeitos com fundo opaco")
	_expect(bar.modulate.a == 1.0 and bar._row.modulate.a == 1.0, "a barra inteira sem transparência")
	if DisplayServer.get_name() == "headless":
		_skip("nomes do mundo atrás da barra: a comparação de imagem precisa de janela")
		return
	await _at_size(Vector2i(800, 576))
	var behind: Array[Label3D] = []
	for id: String in bar.order:
		var label := Label3D.new()
		label.text = "MMMM"
		label.font_size = 96
		label.pixel_size = 0.004
		label.billboard = BaseMaterial3D.BILLBOARD_ENABLED
		label.no_depth_test = true
		main.add_child(label)
		label.global_position = main.camera.project_position(bar.slots[id]["button"].get_global_rect().get_center(), 3.0)
		behind.append(label)
	bar.visible = false   # sem a barra, os rótulos aparecem onde os botões ficam
	var open: Array = await _changes(behind)
	bar.visible = true    # com ela, não mudam um pixel dos botões
	var covered: Array = await _changes(behind)
	for i in bar.order.size():
		_expect(open[i] and not covered[i], "%s: nada atravessa o botão (atrás: %s, sobre: %s)" % [bar.order[i], open[i], covered[i]])
	for label in behind:
		label.queue_free()
	await _at_size(SIZES[0])

# Por botão: a imagem onde ele fica muda quando os rótulos de `behind` aparecem ou somem?
func _changes(behind: Array[Label3D]) -> Array:
	var images: Array[Image] = []
	for shown in [true, false]:
		for label in behind:
			label.visible = shown
		await _frames(3)
		await RenderingServer.frame_post_draw
		images.append(main.get_viewport().get_texture().get_image())
	var changed: Array = []
	for id: String in main.ability_bar.order:
		var area := Rect2i(main.ability_bar.slots[id]["button"].get_global_rect().grow(-6.0))
		changed.append(images[0].get_region(area).get_data() != images[1].get_region(area).get_data())
	return changed

# O caminho real, com um host que demora 250 ms: tentativa de reconectar, tick sem resposta no prazo, F5 recusado pelo canal e resposta tardia.
func _hud_real_uncertain() -> void:
	print("hud: resultado incerto de verdade")
	var stored := _only(_uncertain_text("move"))
	main._note("reconectando: sessão nova no estado inicial")
	main.reconnect(TEMP_DELAY)
	_expect(stored in _hud().criticals, "antes de o Core confirmar a sessão nova, o alerta continua")
	_expect(await _until(func() -> bool: return _idle() and not main.views.is_empty(), 30000), "host lento")
	await _sync()
	await _frames(6)
	_expect(_hud().criticals.is_empty(), "a sessão nova confirmada o encerra: " + _alert_text())
	main.bridge.timeout_ms = 100
	await _ticks(1)
	_expect(await _until(_status(Bridge.Status.UNCERTAIN), 5000), "o tick passa do prazo")
	_tap(KEY_F5)   # o canal recusa: nada é salvo enquanto há resultado incerto
	await _frames(2)
	var raised := "\n".join(_hud().criticals)
	_expect("resultado de advance incerto" in raised and "pedido recusado" in raised, "os dois alertas: " + raised)
	_expect(await _until(_idle, 8000), "a resposta tardia chega")
	main.bridge.timeout_ms = 5000
	await _sync()
	await _frames(3)
	_expect(_hud().criticals.is_empty(), "a resposta tardia encerra os dois: " + _alert_text())
	main.uncertain.clear()
	await _rehost_fault("")

# Nomes, itens e números do mundo em uma altura de fonte limitada, a mesma com a interface em 1,0 ou 1,25.
func _hud_world_text() -> void:
	print("hud: textos do mundo")
	for size: Vector2i in [Vector2i(800, 576), Vector2i(1600, 896), Vector2i(1920, 1080), Vector2i(2560, 1440)]:
		await _at_size(size)
		main.loot_fx.say("Teste de saque", Color.WHITE, main.views[main.hero_id]["node"])
		await _frames(3)
		var high := float(size.y)
		var counted := {true: 0, false: 0}
		var over: Array[String] = []
		var widest := {true: 0.0, false: 0.0}
		for label: Label3D in main.get_tree().get_nodes_in_group(WorldTextScript.GROUP):
			if not label.is_visible_in_tree():
				continue
			var px := WorldTextScript.screen_px(label, main.camera, high)
			counted[label.fixed_size] += 1
			widest[label.fixed_size] = maxf(widest[label.fixed_size], px)
			var most := WorldTextScript.item_px(high) if label.fixed_size else WorldTextScript.name_px(high, label.get_meta("world_ratio", 1.0))
			if px > most * 1.02 or (label.fixed_size and px < most * 0.98):
				over.append("%s %.1f de %.1f" % [label.text, px, most])
		_expect(counted[true] > 0 and counted[false] > 0 and over.is_empty(), "%s: %d itens e %d nomes na altura (maiores: %.1f e %.1f px) %s"
			% [size, counted[true], counted[false], widest[true], widest[false], over])
		hud_extra["world_%dx%d" % [size.x, size.y]] = [widest[true], widest[false]]
	var missing: Array[String] = []
	for node in main.find_children("*", "Label3D", true, false):
		if not node.is_in_group(WorldTextScript.GROUP):
			missing.append((node as Label3D).text)
	_expect(missing.is_empty(), "todo rótulo do mundo segue a regra: %s" % [missing])
	await _at_size(SIZES[0])

# O histórico guarda o que o cliente recebeu, por categoria, com limite; recolhido, desce até a borda livre.
func _hud_history() -> void:
	print("hud: histórico")
	var history: Node = _hud().history
	_hud().criticals.clear()
	_hud().refusals.clear()
	main._forget_notes()
	_hud().compose()
	_expect(history.entries.is_empty() and main.messages.is_empty() and history.body.get_parsed_text() == "", "sessão nova: o histórico começa vazio")
	await _at_size(Vector2i(800, 576))
	var empty: Vector2 = history.size
	_expect(not history.body.visible and empty.y < 45.0 and empty.x < 200.0, "vazio, só o cabeçalho: %s" % empty)
	_zones("histórico vazio")
	main._note("primeira linha")
	await _frames(3)
	_expect(history.body.visible and history.size.y > empty.y and history.size.y < empty.y + 2.0 * HudHistoryScript.LINE + 4.0, "uma mensagem, uma linha: %s" % history.size)
	# Recolhido por escolha do jogador: nada o reabre.
	await _hit(history.toggle)
	await _frames(3)
	main._note("aviso com o histórico recolhido")
	main._note("recusado: ON_COOLDOWN")
	main._note("Core sem resposta: resultado de move incerto; não será reenviado")
	await _frames(3)
	_expect(history.collapsed and not history.body.visible and history.size.y < 45.0, "mensagens e alertas não o reabrem: %s" % history.size)
	main._forget_notes()
	main._note("sessão nova")
	await _frames(3)
	_expect(history.collapsed and not history.body.visible, "nem a sessão nova")
	await _hit(history.toggle)
	await _frames(3)
	_expect(not history.collapsed and "Sessão nova" in history.body.get_parsed_text(), "quem abre é o jogador")
	_hud().criticals.clear()
	_hud().refusals.clear()
	main._forget_notes()
	_hud().compose()
	await _at_size(SIZES[0])
	# Um ataque de verdade: a categoria vem de quem anota o acontecimento do Core.
	await _with_target()
	_tap(KEY_SPACE)
	var fought := func() -> bool: return history.entries.any(func(e: Array) -> bool: return e[0] == "combat")
	_expect(await _wait_for(fought, 900), "o ataque entra como combate: %s" % [history.entries.slice(-3)])
	_tap(main.cancel_key)
	await _settled_tick()
	_expect(history.entries.all(func(e: Array) -> bool: return HudHistoryScript.KINDS.has(e[0]) and e[0] != "chat"), "nada é inventado como conversa")
	main._note("coleta de teste", "loot")
	main._note("aviso de teste")
	_expect(history.entries[-2][0] == "loot" and history.entries[-1][0] == "system", "a categoria informada é guardada; sem ela, sistema")
	_expect("▌Coleta  Coleta de teste" in history.body.get_parsed_text() and "▌Sistema  Aviso de teste" in history.body.get_parsed_text(), "a linha diz a categoria por extenso")
	for i in HudHistoryScript.LIMIT + 50:
		main._note("enchimento %d [b]" % i)
	_expect(history.entries.size() == HudHistoryScript.LIMIT and "Enchimento 249 [b]" in history.body.get_parsed_text(), "limite de %d em memória, marcação mostrada como texto" % HudHistoryScript.LIMIT)
	for size: Vector2i in HUD_SIZES:
		await _at_size(size)
		var open: Rect2 = history.get_global_rect()
		await _hit(history.toggle)
		await _frames(3)
		var tab: Rect2 = history.get_global_rect()
		var label := "%dx%d" % [size.x, size.y]
		_expect(history.collapsed and tab.size.y < 45.0 and tab.size.y < open.size.y and _screen_rect().encloses(tab), "%s: recolhe: %s de %s" % [label, tab, open])
		var free := _screen_rect().end.y - tab.end.y
		var row: Rect2 = main.ability_bar._row.get_global_rect()
		_expect(free <= HudLayoutScript.EDGE + 0.5 or (row.position.y - tab.end.y >= 0.0 and row.position.y - tab.end.y <= 6.0),
			"%s: recolhido, encosta na borda ou logo acima dos botões: %s, botões em %s" % [label, tab, row])
		_zones(label + " recolhido")
		hud_extra["history_tab_" + label] = [tab.position.x, tab.position.y, tab.size.x, tab.size.y]
		await _hit(history.toggle)
		await _frames(3)
		_expect(not history.collapsed and history.get_global_rect().is_equal_approx(open), "%s: e reabre no lugar" % label)
	_expect(main.get_viewport().gui_get_focus_owner() == null, "o botão do histórico não toma o teclado")
	await _at_size(SIZES[0])

# A linha no alto da leitura e quanto dela já passou.
func _reading_at() -> Array:
	var history: Node = _hud().history
	var value: float = history.body.get_v_scroll_bar().value
	var top := 0
	while top + 1 < history.entries.size() and history.body.get_paragraph_offset(top + 1) <= value:
		top += 1
	return [history.entries[top][2], roundf(value - history.body.get_paragraph_offset(top))]

func _roll(at: Vector2, button: MouseButton, times: int) -> void:
	for i in times:
		_pointer(at, button)
		_pointer(at, button, false)
	await _frames(3)

# Quem está no fim acompanha; quem subiu para ler continua na mesma linha, com mensagens novas, corte do limite, marca de
# resolvido e histórico recolhido.
func _hud_reading() -> void:
	print("hud: leitura do histórico")
	var history: Node = _hud().history
	var bar: VScrollBar = history.body.get_v_scroll_bar()
	await _at_size(Vector2i(800, 576))
	_hud().criticals.clear()
	_hud().refusals.clear()
	main._forget_notes()
	_hud().compose()
	for i in 40:
		main._note("linha %d, longa o bastante para ocupar mais de uma linha desenhada do painel em tela estreita" % i)
	await _frames(3)
	var at_end := func() -> bool: return bar.value >= bar.max_value - bar.page - 1.0
	_expect(not history.reading() and at_end.call(), "no fim depois de encher: %s de %s" % [bar.value, bar.max_value - bar.page])
	main._note("nova no fim")
	await _frames(3)
	_expect(not history.reading() and at_end.call(), "quem está no fim acompanha: %s de %s" % [bar.value, bar.max_value - bar.page])
	var at: Vector2 = history.body.get_global_rect().get_center()
	await _roll(at, MOUSE_BUTTON_WHEEL_UP, 5)
	var kept := _reading_at()
	_expect(history.reading(), "a roda sobe a leitura: %s de %s" % [bar.value, bar.max_value - bar.page])
	main._note("chegou enquanto lia")
	main._note("Core sem resposta: resultado de move incerto; não será reenviado")
	await _frames(3)
	_expect(_reading_at() == kept and history.reading(), "mensagem e alerta novos não movem a leitura: %s em vez de %s" % [_reading_at(), kept])
	main._note("resposta tardia do Core aplicada (move)")
	await _frames(3)
	_expect(_reading_at() == kept and "resolvido" in _past_line("Não sabemos se"), "a marca de resolvido não move a leitura: %s" % [_reading_at()])
	await _hit(history.toggle)
	await _frames(3)
	for i in 3:
		main._note("chegou recolhido %d" % i)
	await _frames(3)
	await _hit(history.toggle)
	await _frames(3)
	_expect(_reading_at() == kept, "recolhido e reaberto, a leitura continua: %s em vez de %s" % [_reading_at(), kept])
	# No limite de entradas, as antigas saem de cima: a linha que se lê continua a mesma.
	for i in HudHistoryScript.LIMIT - history.entries.size():
		main._note("completa %d" % i)
	await _frames(3)
	kept = _reading_at()
	var first: int = history.entries[0][4]
	for i in 5:
		main._note("corta %d" % i)
	await _frames(3)
	_expect(history.entries.size() == HudHistoryScript.LIMIT and history.entries[0][4] == first + 5 and _reading_at() == kept,
		"o corte do limite não move a leitura: %s em vez de %s" % [_reading_at(), kept])
	await _roll(at, MOUSE_BUTTON_WHEEL_DOWN, 400)
	_expect(not history.reading() and at_end.call(), "a roda volta ao fim: %s de %s" % [bar.value, bar.max_value - bar.page])
	await _hit(history.toggle)
	await _frames(3)
	for i in 3:
		main._note("recolhido no fim %d" % i)
	await _frames(3)
	await _hit(history.toggle)
	await _frames(3)
	_expect(at_end.call() and not history.reading(), "recolhido no fim, reabre no fim: %s de %s" % [bar.value, bar.max_value - bar.page])
	main._forget_notes()
	_hud().criticals.clear()
	_hud().compose()
	await _at_size(SIZES[0])

# A dica de interação nunca fica sobre o histórico, aberto ou recolhido, e continua dentro da tela e fora das outras partes.
func _hud_prompt() -> void:
	print("hud: dica de interação")
	var history: Node = _hud().history
	var moved := {}
	for i in 12:
		main._note("linha para encher o histórico %d" % i)
	for npc in ["caio", "tessa"]:
		await _stand(SPOTS[npc], "dica junto a " + npc)
		var prompt: Control = _layer().prompt
		for folded: bool in [false, true]:
			history.fold(folded)
			for size: Vector2i in PROMPT_SIZES:
				await _at_size(size)
				var label := "%s em %dx%d, histórico %s" % [npc, size.x, size.y, "recolhido" if folded else "aberto"]
				var rect := prompt.get_global_rect()
				_expect(prompt.is_visible_in_tree() and _screen_rect().encloses(rect), "%s: dica na tela: %s" % [label, rect])
				_expect(not rect.intersects(history.get_global_rect()), "%s: dica %s fora do histórico %s" % [label, rect, history.get_global_rect()])
				_expect(not rect.intersects(_hud().vitals.get_global_rect()) and not (_hud().alarm.visible and rect.intersects(_hud().alarm.get_global_rect()))
					and not rect.intersects(main.ability_bar._row.get_global_rect()), "%s: dica fora do estado, dos alertas e da barra: %s" % [label, rect])
				var centre := Rect2(Vector2(roundf((_screen_rect().size.x - rect.size.x) / 2.0), rect.position.y), rect.size)
				if centre.intersects(history.get_global_rect()):
					moved[label] = [rect.position.x, rect.position.y]
				if size == PROMPT_SIZES[0]:   # poucas imagens: a memória da execução em janela é apertada
					await _shoot("hud-dica-%s-%dx%d-%s" % [npc, size.x, size.y, "recolhido" if folded else "aberto"])
		history.fold(false)
	hud_extra["prompt_moved"] = moved
	_expect(not moved.is_empty(), "há tamanho em que a dica centrada cairia sobre o histórico e foi desviada")
	await _at_size(SIZES[0])

# Cada recusa de save em linguagem de jogador: sem slot nem código, com o que fazer e o que se arrisca no F4; o F3 guarda o original.
func _hud_save_texts() -> void:
	print("hud: recusas de save")
	for case in [["save", "SAVE_CONFLICT", "Shift+F5 grava"], ["migrate", "SAVE_CONFLICT", "continua intacto"], ["migrate", "SAVE_NOT_FOUND", "versão imediatamente anterior"],
			["migrate", "SAVE_OTHER_SCENARIO", "versão imediatamente anterior"], ["continue", "SAVE_NOT_FOUND", "F9 carrega"], ["load", "SAVE_NOT_FOUND", "F5 salva"],
			["load", "SAVE_NEEDS_MIGRATION", "original não é alterado"], ["load", "SAVE_CORRUPTED", "depende de existir uma cópia íntegra"], ["continue", "SAVE_CORRUPTED", "gravação manual, não do autosave"],
			["load", "SAVE_BUSY", ""]]:
		main._asking = case[0]
		var stored := _only("recusado: " + case[1])
		var shown := _alert_text()
		var more: String = _hud().advice(stored, case[0])
		_expect(shown != "" and not _technical(shown), "%s/%s no alerta: %s" % [case[0], case[1], shown])
		_expect((more == "" if case[2] == "" else case[2] in more) and not _technical(more), "%s/%s no F4: %s" % [case[0], case[1], more])
		_expect(shown in _hud().history.body.get_parsed_text(), "%s/%s: o histórico usa a mesma frase" % [case[0], case[1]])
		_expect(case[1] in stored, "%s/%s: o original guarda o código para o F3: %s" % [case[0], case[1], stored])
		if case[1] == "SAVE_CORRUPTED":   # SRC-197: a recuperação é uma tentativa, nunca uma garantia
			_expect(shown == "A gravação está danificada. Pressione F8 para tentar recuperar uma cópia anterior.", "texto aprovado: " + shown)
			_expect("pode se perder" in more, "o F4 avisa o que se pode perder: " + more)
			_expect("gravação manual, não do autosave" in more, "o F4 diz o que o F8 recupera: " + more)   # SRC-198
	for text: String in ["Autosave carregado de \"crafting-autosave\"", "F7 converteu uma cópia do save \"long-travel\" para \"crafting\"; o original continua lá",
			"F7 tenta o save \"travel-autosave\"", "Fabricação recusada: UNKNOWN_REASON (UNKNOWN_REASON)"]:
		_expect(not _technical(_hud().human(text)) and not "_" in _hud().human(text), "sem identificadores: " + _hud().human(text))
	_hud().criticals.clear()
	_hud().refusals.clear()
	main._forget_notes()
	_hud().compose()
	await _frames(2)

# Posição automática: nunca sobre o estado, os alertas nem a barra de habilidades.
func _window_clear(window: Control, label: String) -> void:
	var rect := window.get_global_rect()
	_expect(_screen_rect().encloses(rect), "%s dentro da tela: %s" % [label, rect])
	_expect(not rect.intersects(_hud().vitals.get_global_rect()), "%s fora das barras do herói: %s x %s" % [label, rect, _hud().vitals.get_global_rect()])
	_expect(not _hud().alarm.visible or not rect.intersects(_hud().alarm.get_global_rect()), "%s fora dos alertas: %s x %s" % [label, rect, _hud().alarm.get_global_rect()])
	_expect(not rect.intersects(main.ability_bar._row.get_global_rect()), "%s fora da barra de habilidades: %s x %s" % [label, rect, main.ability_bar._row.get_global_rect()])

func _hud_windows() -> void:
	print("hud: janelas")
	main.windows.restore_all()
	for npc in ["caio", "tessa"]:
		await _stand(SPOTS[npc], "janelas junto a " + npc)
		await _key_once(KEY_T)
		_expect(_talking() == npc, "conversa com %s: %s" % [npc, _talking()])
		var talk: Control = _layer().dialogue
		for size: Vector2i in HUD_SIZES:
			await _at_size(size)
			_window_clear(talk, "conversa de %s em %dx%d" % [npc, size.x, size.y])
			await _shoot("hud-%s-%dx%d" % [npc, size.x, size.y])
		await _at_size(SIZES[0])
		await _key_once(KEY_ESCAPE)
	await _stand(SPOTS["caio"], "inventário, diário e mapa")
	for case in [["inventory", KEY_I], ["region_map", KEY_M]]:
		await _key_once(case[1])
		var window: Control = main.windows.windows[case[0]]
		if case[0] == "inventory":
			main._asking = "save"
			main._note("recusado: SAVE_CONFLICT")
		for size: Vector2i in HUD_SIZES:
			await _at_size(size)
			_expect(window.visible, "%s aberta" % case[0])
			_window_clear(window, "%s em %dx%d" % [case[0], size.x, size.y])
			if case[0] == "inventory":
				await _refusal_whole(window, size)
			await _shoot("hud-%s-%dx%d" % [case[0], size.x, size.y])
		if case[0] == "inventory":
			_hud().resolved("load")
			_hud().refusals.clear()
			_hud().compose()
		await _at_size(Vector2i(800, 576))
		var home := window.global_position
		await _drag(window, Vector2(-500, 0))
		_expect(window.global_position.x < home.x - 100.0, "%s: arrastar continua livre, até sobre as barras: %s" % [case[0], window.global_position])
		await _hit(window.reset_button)
		await _frames(3)
		_expect(window.global_position == home, "%s: restaurar volta ao lugar automático" % case[0])
		await _at_size(SIZES[0])
		await _key_once(KEY_ESCAPE)
	await _key_once(KEY_J)
	for size: Vector2i in HUD_SIZES:
		await _at_size(size)
		var journal: Control = _layer().journal
		_window_clear(journal, "diário em %dx%d" % [size.x, size.y])
		_expect(main.target_panel.visible and not journal.get_global_rect().intersects(main.target_panel.get_global_rect()),
			"o alvo não cobre o diário em %s: %s x %s" % [size, main.target_panel.get_global_rect(), journal.get_global_rect()])
		var text := "\n".join(_layer()._entries.get_children().filter(func(c: Node) -> bool: return c is Label).map(func(c: Label) -> String: return c.text))
		_expect("Tônico ×" in text and not "tonic" in text, "a recompensa do diário usa o nome do item: " + text)
		if _layer().tracker.visible:
			_expect(not journal.get_global_rect().intersects(_layer().tracker.get_global_rect()), "diário e rastreador não se cobrem em %s" % size)
		var map: Control = main.windows.windows["minimap"]
		_expect(not journal.get_global_rect().intersects(map.get_global_rect()), "diário e minimapa não se cobrem em %s" % size)
		await _shoot("hud-diario-%dx%d" % [size.x, size.y])
	await _at_size(SIZES[0])
	await _key_once(KEY_J)
	await _frames(2)
	_expect(_layer().tracker.visible, "fechado o diário, o rastreador volta")

# A recusa longa no inventário quebra em linhas, inteira e fora da área que rola.
func _refusal_whole(window: Control, size: Vector2i) -> void:
	var notice: Label = main.inventory_panel.notice
	await _frames(3)
	_expect("Shift+F5 substitui" in notice.text and notice.text_overrun_behavior == TextServer.OVERRUN_NO_TRIMMING and not window._area.is_ancestor_of(notice),
		"inventário em %s: aviso sem reticências e fora da rolagem: %s" % [size, notice.text])
	_whole(notice, window, "inventário em %s: aviso" % size)

# Painéis com fundo consomem o clique; o que é transparente não.
func _hud_clicks() -> void:
	print("hud: cliques")
	await _stand(SPOTS["caio"], "cliques")
	await _with_target()
	main._note("Core sem resposta: resultado de move incerto; não será reenviado")   # os alertas também são painel
	for size: Vector2i in [Vector2i(800, 576), Vector2i(1920, 1080)]:
		await _at_size(size)
		var vitals: Rect2 = _hud().vitals.get_global_rect()
		var solid := {"nas barras": main.bars["health"]["bar"].get_global_rect().get_center(), "no título": main.title.get_global_rect().get_center(),
			"nas informações": _hud().chips.get_global_rect().get_center() if _hud().chips.visible else vitals.get_center(),
			"no canto do painel": vitals.position + Vector2(3, 3), "nos alertas": _hud().alarm.get_global_rect().position + Vector2(5, 5),
			"no histórico": _hud().history.body.get_global_rect().get_center(),
			"no rastreador": _layer().tracker.get_global_rect().position + Vector2(5, 5)}
		if main.target_panel.visible:
			solid["no painel do alvo"] = main.target_panel.get_global_rect().get_center()
		for name in solid:
			var at: Vector2 = solid[name]
			var before: Dictionary = main.asked.duplicate()
			var zoom: float = main.zoom
			_expect(main.aim_at(at).get("kind") == "hud", "%s %s: é interface" % [name, size])
			for button in [MOUSE_BUTTON_LEFT, MOUSE_BUTTON_RIGHT, MOUSE_BUTTON_WHEEL_UP]:
				_pointer(at, button)
				_pointer(at, button, false)
			await _settled_tick()
			_expect(main.asked == before and main.zoom == zoom and not main.travel.pending(), "%s %s: nada atravessa (%s)" % [name, size, main.asked])
		# Acima dos botões, sem efeito e sem conjuração, não há nada desenhado: o mundo recebe o clique.
		var row: Rect2 = main.ability_bar._row.get_global_rect()
		var above := Vector2(row.position.x + 40.0, row.position.y - 12.0)
		_expect(main.ability_bar.effects.text != "" or main.aim_at(above).get("kind", "") != "hud", "acima dos botões o clique passa em %s" % size)
	_hud().criticals.clear()
	_hud().compose()
	await _at_size(SIZES[0])
