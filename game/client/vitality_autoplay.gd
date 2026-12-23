extends "res://quests_autoplay.gd"
# Verificação do LOTE-050-A no cliente (derrota e volta ao ponto seguro). Os ticks são chamados aqui (main.manual), sem
# relógio. Só apresentação: quem regenera, derruba, marca a hora e escolhe o ponto é o Core; aqui se confere que a tela
# mostra o que ele disse.
#
# --suite vitality (cenário padrão da região, 0.13.0; requer --saves): o contrato e o slot novos; o herói vai até o golem e
#   fica parado até cair; caído, a contagem até a volta e o nome do acampamento aparecem e o corpo permanece visível no chão;
#   na volta, o corpo é removido e a vista aparece no ponto seguro de uma vez, sem deslizar do lugar da queda; salvar,
#   reiniciar e carregar trazem a vitalidade de volta.

var vitality_extra := {}

func _extra() -> Dictionary:
	var base := super()
	base["vitality"] = vitality_extra
	return base

func _suite(suite: String) -> void:
	match suite:
		"vitality":
			await _vitality()
		_:
			await super(suite)

func _vitality() -> void:
	main.get_tree().root.size = Vector2i(1152, 648)
	await _until(_idle)
	await _sync()
	await _frames(3)
	main.yaw = 0.0
	_expect(main.bridge.version == "0.13.0" and main.vital and main.questing and main.slot == "vitality" and main.legacy_slot == "quests",
		"contrato %s, slot %s, migra de %s" % [main.bridge.version, main.slot, main.legacy_slot])
	_expect(main.havens.has("ilda-camp") and main.havens["ilda-camp"]["name"] == "Acampamento da Ilda", "o ponto seguro veio do Core: %s" % [main.havens.keys()])
	var vitals: Dictionary = _hero()["vitals"]
	_expect(int(vitals["revive"]) == 0 and vitals["havens"] == ["ilda-camp"] and main.revival_left(_hero()) == -1, "de pé: %s" % [vitals])
	await _selected_shock_wave()
	var energy := int(_hero()["energy"])

	for point in [Vector2(11, 40.2)] + ROUTE_TO_GOLEM:
		await _go(point)
	for i in 120:
		if main.entity("golem")["target"] == main.hero_id or not _hero()["alive"]:
			break
		await _head_to(_at(main.entity("golem")))
	await _stop()
	_expect(main.entity("golem")["target"] == main.hero_id, "o golem percebeu o herói")
	_expect(await _wait_for(func() -> bool: return not _hero()["alive"], 3000), "o golem derrubou o herói parado")
	await _sync()
	await _frames(2)
	var fallen: Vector3 = main.views[main.hero_id]["node"].position
	var left: int = main.revival_left(_hero())
	_expect(left > 0 and left <= int(main.state["vitality"]["delay"]), "a volta está marcada: faltam %d ticks" % left)
	_expect("volta em" in main.title.text and "Derrotado: volta em" in main.info.text and "Acampamento da Ilda" in main.info.text,
		"caído, a tela diz quando e onde volta: %s / %s" % [main.title.text, main.info.text])
	await _frames(24)
	var body: Dictionary = main.hero_corpse
	_expect(_said("Você caiu"), "o aviso da queda")
	_expect(not main.views[main.hero_id]["node"].visible, "a vista lógica está oculta")
	_expect(body.has("model") and body.has("holder"), "o corpo foi separado do herói: " + str(body.keys()))
	_expect(body["holder"].visible, "o corpo no chão continua visível")
	_expect(body["model"].state_name() == "defeat", "o humanoide caiu: " + body["model"].state_name())
	var at_fall := int(_hero()["energy"])
	_expect(at_fall >= energy or at_fall < int(_hero()["maxEnergy"]), "a energia caída é a da luta: %d" % at_fall)

	_expect(await _wait_for(func() -> bool: return _hero()["alive"], int(main.state["vitality"]["delay"]) + 30), "o herói voltou")
	await _sync()
	await _frames(1)
	var hero := _hero()
	var haven: Dictionary = main.havens["ilda-camp"]
	var view: Node3D = main.views[main.hero_id]["node"]
	var spot := Vector2(float(haven["x"]), float(haven["y"])) / UNIT
	_expect(_at(hero).distance_to(spot) < 0.001, "o Core pôs o herói no acampamento: %s" % _at(hero))
	_expect(view.visible and Vector2(view.position.x, view.position.z).distance_to(spot) < 0.6 and view.position.distance_to(fallen) > 5.0,
		"a vista está no acampamento, não deslizando da queda: %s (caiu em %s)" % [view.position, fallen])
	_expect(main.hero_corpse.is_empty() and main.views[main.hero_id]["model"] != null, "o corpo ficou na queda e o herói voltou com o modelo")
	_expect(main.vitality_stats["snapped"] == 1 and main.vitality_stats["returns"] == 1 and main.vitality_stats["defeats"] == 1,
		"uma queda, uma volta, um salto da vista: %s" % [main.vitality_stats])
	var half := maxi(1, (int(hero["maxHealth"]) * int(main.state["vitality"]["returnLife"]) * 2 + 1000) / 2000)
	_expect(int(hero["health"]) >= half and _said("Você voltou ao Acampamento da Ilda com %d de vida" % half), "metade da vida: %s" % hero["health"])
	_expect(int(hero["energy"]) >= at_fall and int(hero["energy"]) <= at_fall + 2 * 4, "a energia é a de antes da queda: %s" % hero["energy"])
	_expect(not "volta em" in main.title.text and main.revival_left(hero) == -1, "de pé, a contagem some")
	_expect(main.predictor.divergences == 0 and main.predictor.returns == 1, "a volta é contada à parte, sem divergência da previsão: %d divergências, %d voltas" % [main.predictor.divergences, main.predictor.returns])
	await _go(spot + Vector2(1.5, 0))
	await _stop()
	_expect(main.predictor.divergences == 0, "andar depois da volta: previsão = Core (%d)" % main.predictor.divergences)

	# Salvar, reiniciar e carregar: a vitalidade volta do save.
	main.last_error = ""
	_tap(KEY_F5)
	await _frames(2)
	await _sync()
	_expect(main.last_error.is_empty(), "salvar: " + main.last_error)
	var saved_tick := int(main.state["tick"])
	_tap(KEY_R)
	await _frames(1)
	_tap(KEY_R)
	await _frames(2)
	await _sync()
	await _frames(3)
	_expect(int(main.state["tick"]) == 0 and main.vitality_stats["returns"] == 1, "reiniciar")
	_tap(KEY_F9)
	await _frames(2)
	await _sync()
	await _frames(3)
	_expect(int(main.state["tick"]) == saved_tick and _hero()["vitals"]["havens"] == ["ilda-camp"] and _hero()["alive"], "carregar traz o herói de volta")
	vitality_extra = main.vitality_stats.duplicate()

# Fluxo integral cliente → host → Core: a tecla 3 preserva a seleção existente e o Core mantém
# a ordem até alcançar o raio da Onda de Impacto. Não invoca APIs internas do Core diretamente.
func _selected_shock_wave() -> void:
	var hero: String = main.hero_id
	var slime := "slime-a"
	# Sem seleção, a Onda é autocentrada. O fluxo ainda passa pela tecla real e pelo host: nenhum atalho do Core.
	_expect(_hero()["target"] == null, "a Onda começa sem alvo selecionado")
	var local_energy := _energy()
	var local_impacts: int = main.ability_stats["impact"]
	_tap(KEY_3)
	_expect(await _fine(func() -> bool: return main.ability_stats["impact"] > local_impacts, 80),
		"a Onda sem alvo conjura no local pelo cliente e host")
	_expect(main.last_error != "INVALID_TARGET" and _energy() == local_energy - 5,
		"sem alvo não produz ALVO_INVALIDO e cobra uma vez: %s" % main.last_error)
	await _ready_again()
	await _ticks(240)   # a recarga original termina antes da mesma habilidade ser usada contra alvo móvel
	await _sync()

	# A seleção também passa pela entrada do cliente, como na sessão humana; a tecla 3 só lê essa seleção já autoritativa.
	await _click(slime)
	var start := _at(_hero())
	var health := _health(slime)
	var energy := _energy()
	var impacts: int = main.ability_stats["impact"]
	var misses: int = main.ability_stats["miss"]
	_expect(_hero()["target"] == slime and start.distance_to(_at(main.entity(slime))) > 3.5,
		"alvo selecionado e fora do raio da Onda de Impacto")
	_expect(await _fine(func() -> bool: return bool(main.entity(slime).get("moving", false)), 360),
		"Slime A está em movimento antes da aproximação")
	_tap(KEY_3)
	await _frames(1)
	await _ticks(2)
	await _sync()
	var order: Variant = _hero()["fighter"].get("order")
	_expect(order is Dictionary and order.get("ability") == "shock-wave" and order.get("target") == slime,
		"a tecla 3 enviou a habilidade com a seleção preservada: %s" % [order])
	_expect(await _fine(func() -> bool: return _stage(hero) == "windup", 500),
		"o Core aproximou antes da conjuração")
	_expect(_at(_hero()).distance_to(start) > 0.5 and _health(slime) == health,
		"aproxima sem dano antecipado: %.2f m" % [_at(_hero()).distance_to(start)])
	_expect(await _fine(func() -> bool: return main.ability_stats["impact"] > impacts, 80),
		"a Onda de Impacto alcançou o impacto após aproximar")
	_expect(_health(slime) < health and _energy() == energy - 5,
		"dano e custo únicos após o impacto: %d → %d" % [energy, _energy()])
	_expect(main.ability_stats["miss"] == misses, "a margem evitou reinícios de conjuração contra o alvo em movimento")
	await _ready_again()
