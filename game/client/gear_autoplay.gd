extends "res://world_autoplay.gd"
# Verificação do LOTE-048-C no cliente (equipamentos visíveis, origem do tiro e painel do alvo). Os ticks são chamados aqui
# (main.manual), sem relógio. Só apresentação: nada aqui muda regra do Core.
#
# --suite gear (cenário de itens da região, 0.8.0; requer --saves): sem equipamento nada é desenhado; equipar a arma, a armadura
#   e o acessório os põe nas mãos, no corpo e no quadril; trocar substitui sem sobrar o anterior; tirar apaga; salvar, carregar e
#   reiniciar refazem o desenho a partir do Core; a transparência do personagem alcança os equipamentos; o tiro sai da ponta do
#   cajado ou da mão, nunca do peito, no quadro do impacto do Core; o golpe move a lâmina; o painel do alvo mostra o que o Core
#   disse, acompanha a vida, seleciona por clique e por Tab, e some quando o alvo deixa de valer; um visual sem entrada usa a
#   forma provisória e o montador é trocável.
#   Com --shots <pasta> e janela, grava imagens para conferência humana.

var gear_extra := {}

func _extra() -> Dictionary:
	var base := super()
	base["gear"] = gear_extra
	return base

func _suite(suite: String) -> void:
	match suite:
		"gear":
			await _equipment()
		_:
			await super(suite)

func _uid_of(item: String) -> String:
	for entry in _hero()["inventory"]["items"]:
		if entry["item"] == item:
			return entry["uid"]
	return ""

func _gear_view() -> Dictionary:
	return main.views[main.hero_id]

# O que o montador desenhou no ponto: só os suportes dele (Equip_*).
func _drawn(point: String) -> Array:
	var found := []
	var node: Node3D = _gear_view()["model"].attachment(point)
	if node == null:
		node = _gear_view()["model"].joints.get(point)
	for child in node.get_children():
		if String(child.name).begins_with("Equip_"):
			found.append(String(child.name))
	return found

func _put_on(item: String, slot: String) -> void:
	await _item_ready()
	main.command("equip", {"uid": _uid_of(item), "slot": slot})
	await _settled_tick()

func _take_off(slot: String) -> void:
	await _item_ready()
	main.command("unequip", {"slot": slot})
	await _settled_tick()

func _worn_now() -> Dictionary:
	return _gear_view()["gear"].report.duplicate()

func _equipment_alpha_ok(model: Variant, wanted: float) -> bool:
	var ok := true
	var count := 0
	var stack: Array[Node] = [model.root]
	while not stack.is_empty():
		var node: Node = stack.pop_back()
		stack.append_array(node.get_children())
		if node is MeshInstance3D and String(node.get_parent().name).begins_with("Equip_"):
			count += 1
			var material: StandardMaterial3D = node.material_override
			ok = ok and absf(material.albedo_color.a - wanted) < 0.01
			ok = ok and (material.transparency != BaseMaterial3D.TRANSPARENCY_DISABLED) == (wanted < 0.999)
	return ok and count > 0

func _equipment() -> void:
	main.get_tree().root.size = Vector2i(1152, 648)
	await _until(_idle)
	await _sync()
	await _frames(3)
	main.yaw = 0.0
	_expect(main.bridge.version == "0.8.0" and main.stocked, "cenário de itens: contrato %s" % main.bridge.version)
	_expect(main.target_panel != null and not main.target_panel.visible, "o painel do alvo existe e começa escondido")
	var hero_model: Variant = _gear_view()["model"]
	_expect(hero_model.has_method("emitter_point") and hero_model.has_method("adopt"), "o humanoide aceita os pontos opcionais dos equipamentos")
	_expect(_gear_view()["gear"] != null and _gear_view()["gear"].report.is_empty(), "sem equipamento nada é desenhado")
	_expect(_drawn("hand_r").is_empty() and _drawn("chest").is_empty() and hero_model.grip == "none", "mãos e corpo limpos, desarmado")
	var bare: int = hero_model.triangles()
	await _shoot("gear-0-desarmado")

	await _wear_each(bare)
	await _swap_and_remove()
	await _fire()
	await _target_panel()
	await _strike_with_blade()
	await _fade_with_camera()
	await _persistence_of_looks()
	await _replaceable()
	_expect(main.uncertain.is_empty() and main.bridge.ready() and main.predictor.divergences == 0, "Core disponível e previsão sem divergência")
	gear_extra["stats"] = main.gear_stats
	gear_extra["ticks"] = int(main.state["tick"])

# Cada slot no seu lugar, e o orçamento do modelo continua folgado.
func _wear_each(bare: int) -> void:
	await _put_on("short-blade", "weapon")
	var hero_model: Variant = _gear_view()["model"]
	_expect(_worn_now().get("weapon") == "short-blade" and _drawn("hand_r") == ["Equip_weapon_short-blade"], "lâmina na mão direita: %s" % [_drawn("hand_r")])
	_expect(hero_model.grip == "blade" and hero_model.weapon_tip != null, "empunhadura de lâmina e ponta conhecida")
	var blade_up: float = hero_model.weapon_tip.global_position.y
	_expect(blade_up > hero_model.attachment("hand_r").global_position.y - 0.9, "a ponta não atravessa o chão: y=%.2f" % blade_up)
	await _put_on("padded-vest", "armor")
	_expect(_drawn("chest") == ["Equip_armor_padded-vest"] and _drawn("spine") == ["Equip_armor_padded-vest"], "colete no tronco: %s %s" % [_drawn("chest"), _drawn("spine")])
	_expect(_drawn("shoulder_l") == ["Equip_armor_padded-vest"] and _drawn("shoulder_r") == ["Equip_armor_padded-vest"], "ombreiras seguem os ombros")
	# O amuleto pede nível 2: quem recusa é o Core, e então nada é desenhado (o desenho nunca adianta o Core).
	await _put_on("lucky-charm", "accessory-1")
	_expect(_drawn("hip_l").is_empty() and not _worn_now().has("accessory-1"), "o Core recusou o amuleto de nível 2: nada desenhado")
	var dressed: int = hero_model.triangles()
	var stats := {"bare": bare, "dressed": dressed}
	_expect(dressed > bare and dressed <= 2500 + 1500, "triângulos: %d sem equipamento, %d vestido" % [bare, dressed])
	gear_extra["triangles"] = stats
	_expect(_hero()["inventory"]["items"].filter(func(i: Dictionary) -> bool: return i["slot"] != null).size() == 2, "o Core também diz dois equipados")
	await _shoot("gear-1-vestido")

# Trocar substitui o desenho; tirar o apaga; nada sobra pendurado.
func _swap_and_remove() -> void:
	var hero_model: Variant = _gear_view()["model"]
	await _put_on("training-staff", "weapon")
	_expect(_drawn("hand_r") == ["Equip_weapon_training-staff"], "o cajado substituiu a lâmina: %s" % [_drawn("hand_r")])
	_expect(hero_model.grip == "staff" and _worn_now()["weapon"] == "training-staff", "empunhadura de cajado")
	var syncs: int = main.gear_stats["syncs"]
	await _frames(5)
	_expect(main.gear_stats["syncs"] == syncs, "sem mudança, o desenho não é refeito")
	await _take_off("weapon")
	_expect(_drawn("hand_r").is_empty() and hero_model.grip == "none" and not _worn_now().has("weapon"), "arma retirada: mão vazia")
	_expect(_drawn("chest") == ["Equip_armor_padded-vest"], "a armadura continua")
	await _take_off("armor")
	_expect(_worn_now().is_empty() and _drawn("chest").is_empty() and _drawn("hip_l").is_empty() and _drawn("shoulder_l").is_empty(), "tudo retirado")
	var leftover := 0
	var stack: Array[Node] = [hero_model.root]
	while not stack.is_empty():
		var node: Node = stack.pop_back()
		stack.append_array(node.get_children())
		leftover += 1 if String(node.name).begins_with("Equip_") else 0
	_expect(leftover == 0, "nenhum suporte esquecido no modelo")
	var kept := 0
	for key in hero_model.materials:
		kept += 1 if String(key).begins_with("eq") else 0
	_expect(kept == 0, "os materiais de equipamento saem junto: %d" % kept)

func _aimed(label: String, expect_tip: bool) -> void:
	var hero: String = main.hero_id
	var before: int = main.combat_stats["tracers"]
	var tip_before: int = main.gear_stats["tracers_from_tip"]
	var hand_before: int = main.gear_stats["tracers_from_hand"]
	await _ready_again()
	await _item_ready()
	_tap(KEY_Q)
	await _frames(1)
	_expect(await _fine(func() -> bool: return main.combat_stats["tracers"] > before, 600), "%s: o tiro saiu" % label)
	var model: Variant = main.views[hero]["model"]
	var start: Vector3 = main.gear_stats["last"]
	var chest: Vector3 = main.views[hero]["node"].position + Vector3(0, 1.25, 0)
	var forward: Vector3 = model.root.global_transform.basis.z
	_expect(model.attack_style == "ranged", "%s: pose de tiro" % label)
	_expect(start.distance_to(chest) >= 0.3 and (start - chest).dot(forward) > 0.2, "%s: o feixe sai à frente do peito: %.2f m" % [label, start.distance_to(chest)])
	_expect((main.gear_stats["tracers_from_tip"] > tip_before) == expect_tip and (main.gear_stats["tracers_from_hand"] > hand_before) == not expect_tip, "%s: origem %s" % [label, "ponta do cajado" if expect_tip else "mão"])
	if expect_tip:
		_expect(start.distance_to(model.weapon_tip.global_position) < 0.01, "o feixe começa exatamente na ponta do cajado")
	else:
		_expect(start.distance_to(model.attachment("hand_l").global_position) < 0.01, "o feixe começa na mão que aponta")
	_tap(KEY_X)
	await _frames(1)
	await _ticks(2)
	await _sync()

# O feixe, armado e desarmado: no quadro do impacto que o Core informou.
func _fire() -> void:
	await _target("slime-a")
	await _aimed("desarmado", false)
	await _put_on("training-staff", "weapon")
	await _aimed("com cajado", true)
	await _shoot("gear-2-cajado-mirando")
	await _put_on("short-blade", "weapon")
	await _aimed("com lâmina", false)

var _tip_low := 99.0
var _tip_high := -99.0

# Amostra a altura da ponta da lâmina em relação ao pé enquanto o Core mantém o golpe (preparação ou recuperação).
func _sample_tip() -> void:
	var hero: String = main.hero_id
	if _stage(hero) != "none":
		var y: float = main.views[hero]["model"].weapon_tip.global_position.y - main.views[hero]["node"].position.y
		_tip_low = minf(_tip_low, y)
		_tip_high = maxf(_tip_high, y)

func _sample_until_recovery() -> bool:
	_sample_tip()
	return _stage(main.hero_id) == "recovery"

func _sample_until_done() -> bool:
	_sample_tip()
	return _stage(main.hero_id) == "none"

# O golpe de lâmina move a ponta: ela acompanha o braço, não fica parada na mão.
func _strike_with_blade() -> void:
	var hero: String = main.hero_id
	await _ready_again()
	await _item_ready()
	var model: Variant = main.views[hero]["model"]
	_tip_low = 99.0
	_tip_high = -99.0
	_tap(KEY_SPACE)
	await _frames(1)
	var struck: bool = await _fine(_sample_until_recovery, 600)
	_expect(struck, "o golpe de lâmina chegou ao impacto")
	await _fine(_sample_until_done, 200)
	_expect(model.attack_style == "melee" and _tip_high - _tip_low > 0.4, "a ponta da lâmina percorreu %.2f m na altura durante o golpe" % (_tip_high - _tip_low))
	gear_extra["blade_travel"] = _tip_high - _tip_low
	await _shoot("gear-3-golpe")
	_tap(KEY_X)
	await _frames(1)
	await _ticks(2)
	await _sync()

# O painel acompanha o Core e some quando o alvo deixa de valer.
func _target_panel() -> void:
	var panel: Control = main.target_panel
	var hero: String = main.hero_id
	var slime: String = _hero()["target"]
	_expect(slime == "slime-a" and panel.visible and panel.shown_id == slime, "o painel mostra o alvo: %s" % panel.shown_id)
	var core: Dictionary = main.entity(slime)
	_expect(panel.title_label.text == "Slime A", "nome: " + panel.title_label.text)
	_expect(panel.health_label.text == "Vida %s / %s" % [core["health"], core["maxHealth"]], "vida atual e máxima: " + panel.health_label.text)
	_expect(int(panel.health_bar.value) == int(core["healthPermille"]), "a barra segue a vida do Core")
	_expect("amorfa" in panel.meta_label.text, "categoria: " + panel.meta_label.text)
	_expect(panel.state_label.text.begins_with("Estado: ") and panel.state_label.text.length() > 8, "estado: " + panel.state_label.text)
	_expect(not panel.level_label.visible, "criaturas não têm nível autoral: nada de nível inventado")
	gear_extra["panel"] = {"title": panel.title_label.text, "health": panel.health_label.text, "meta": panel.meta_label.text, "state": panel.state_label.text}
	await _shoot("gear-4-painel")
	# Em tempo real: o dano do Core muda o painel sem outra ação.
	await _ready_again()
	await _item_ready()
	var health := int(core["health"])
	_tap(KEY_Q)
	await _frames(1)
	_expect(await _fine(func() -> bool: return int(main.entity(slime)["health"]) < health, 600), "o tiro feriu")
	await _frames(2)
	core = main.entity(slime)
	if core["alive"]:
		_expect(panel.health_label.text == "Vida %s / %s" % [core["health"], core["maxHealth"]] and int(panel.health_bar.value) == int(core["healthPermille"]), "a vida caiu no painel: " + panel.health_label.text)
	else:   # o último tiro o derrotou: o painel some sozinho, sem ação do jogador
		_expect(not panel.visible and panel.shown_id == "", "alvo derrotado de verdade: painel escondido (alvo no Core: %s)" % [_hero()["target"]])
	gear_extra["panel_defeat"] = not core["alive"]
	_tap(KEY_X)
	await _frames(1)
	await _ticks(2)
	await _sync()
	# Efeitos ativos: lê o que o Core informar (a habilidade tem nome, o tempo restante vem do Core).
	var effects: Array = core["effects"]
	var shown: int = panel.effects_label.text.split("\n", false).size() if panel.effects_label.visible else 0
	_expect(shown == mini(effects.size(), 6) + (1 if effects.size() > 6 else 0), "efeitos no painel: %d de %d" % [shown, effects.size()])
	# Um alvo derrotado, ausente ou não criatura esconde o painel.
	var dead: Dictionary = core.duplicate(true)
	dead["alive"] = false
	panel.refresh(dead, main.look_for(slime, "creature"), 0.0, {})
	_expect(not panel.visible and panel.shown_id == "", "alvo derrotado: painel escondido")
	panel.refresh({}, {}, 0.0, {})
	_expect(not panel.visible, "sem alvo: painel escondido")
	# Seleção por Tab (o mais próximo) e por clique: o painel segue o alvo do Core.
	_tap(KEY_TAB)
	await _frames(1)
	await _ticks(2)
	await _sync()
	await _frames(2)
	_expect(_hero()["target"] != null and panel.shown_id == _hero()["target"], "Tab: o painel mostra %s" % [_hero()["target"]])
	var other := "slime-b" if _hero()["target"] != "slime-b" else "golem"
	await _target(other)
	await _frames(2)
	_expect(panel.shown_id == other and panel.title_label.text == other.replace("-", " ").capitalize(), "outro alvo: o painel troca para %s" % other)
	gear_extra["panel_shows"] = panel.shown_id
	_expect(main.entity(hero)["alive"], "o personagem segue vivo")

# A transparência da câmera alcança o personagem e os equipamentos.
func _fade_with_camera() -> void:
	await _put_on("padded-vest", "armor")
	var model: Variant = _gear_view()["model"]
	model.set_alpha(0.4)
	_expect(_equipment_alpha_ok(model, 0.4), "equipamentos com o mesmo alfa do personagem (0,4)")
	model.set_alpha(1.0)
	_expect(_equipment_alpha_ok(model, 1.0), "e opacos de volta")
	# A câmera encosta no personagem: o mesmo caminho do cliente (_fade_views) que o próprio modelo já seguia.
	var pivot: Vector3 = main.views[main.hero_id]["node"].position + Vector3(0, 1.0, 0)
	for i in 30:
		main._fade_views(pivot + Vector3(0, 0.1, 0.3), pivot, 0.05)
	var near_alpha: float = main.hero_alpha
	_expect(near_alpha < 0.3 and absf(model.alpha - near_alpha) < 0.01 and _equipment_alpha_ok(model, model.alpha), "câmera encostada: personagem %.2f, equipamentos acompanham" % near_alpha)
	gear_extra["near_alpha"] = near_alpha
	await _shoot("gear-5-camera-perto")
	for i in 30:
		main._fade_views(pivot + Vector3(0, 3.0, 5.0), pivot, 0.05)
	_expect(model.alpha > 0.99 and _equipment_alpha_ok(model, model.alpha), "câmera longe: opacos de novo (%.2f)" % model.alpha)
	var flash_before: Color = model.materials[model.materials.keys()[model.materials.size() - 1]].albedo_color
	model.flash(Color.RED, 0.2)
	model.drive({"grounded": true, "speed": 0.0, "vz": 0.0}, 0.016)
	_expect(model.materials[model.materials.keys()[model.materials.size() - 1]].albedo_color != flash_before, "o realce de dano também alcança os equipamentos")

# Salvar, carregar e reiniciar refazem o desenho a partir do Core.
func _persistence_of_looks() -> void:
	await _put_on("short-blade", "weapon")
	_expect(_worn_now().get("weapon") == "short-blade" and _worn_now().get("armor") == "padded-vest", "antes de salvar: %s" % [_worn_now()])
	await _ready_again()
	main.last_error = ""
	_tap(KEY_F5)
	await _frames(2)
	await _sync()
	_expect(main.last_error.is_empty(), "salvar: " + main.last_error)
	await _take_off("weapon")
	await _take_off("armor")
	_expect(_worn_now().is_empty(), "retirados depois de salvar")
	_tap(KEY_F9)
	await _frames(2)
	await _sync()
	await _frames(3)
	_expect(_worn_now().get("weapon") == "short-blade" and _worn_now().get("armor") == "padded-vest", "carregar refaz o que estava vestido: %s" % [_worn_now()])
	_expect(_drawn("hand_r") == ["Equip_weapon_short-blade"] and _drawn("chest") == ["Equip_armor_padded-vest"], "e nas mãos e no corpo")
	var cores: Array = _hero()["inventory"]["items"].filter(func(i: Dictionary) -> bool: return i["slot"] != null).map(func(i: Dictionary) -> String: return i["item"])
	cores.sort()
	_expect(cores == ["padded-vest", "short-blade"], "o Core confirma: %s" % [cores])
	_tap(KEY_R)
	await _frames(2)
	await _sync()
	await _frames(3)
	_expect(_worn_now().is_empty() and _drawn("hand_r").is_empty() and _drawn("chest").is_empty(), "reiniciar: sem equipamento desenhado")
	_expect(not main.target_panel.visible, "reiniciar: o alvo some e o painel também")
	_expect(_gear_view()["model"].grip == "none", "e sem empunhadura")

# O visual sem entrada usa a forma provisória; o montador e o arquivo de aparência são trocáveis sem tocar nos itens.
func _replaceable() -> void:
	var model: Variant = _gear_view()["model"]
	var maker: RefCounted = main.gear_script.new(main.gear_looks)
	maker.sync(model, {"weapon": "item-ainda-sem-modelo", "armor": "outra-armadura"})
	_expect(maker.report.get("weapon") == "item-ainda-sem-modelo" and not _drawn("hand_r").is_empty() and not _drawn("chest").is_empty(), "visual sem entrada: forma provisória")
	maker.clear(model)
	_expect(_drawn("hand_r").is_empty() and _drawn("chest").is_empty(), "e sai limpo")
	var swapped := {"equipment": {"short-blade": {"slot": "weapon", "point": "hand_r", "grip": "blade", "tip": [0, 0.5, 0],
		"parts": [{"shape": "box", "size": [0.1, 0.5, 0.02], "offset": [0, 0.25, 0], "color": [1, 0, 1]}]}}, "fallback": {}}
	var other: RefCounted = main.gear_script.new(swapped)
	other.sync(model, {"weapon": "short-blade"})
	_expect(_drawn("hand_r") == ["Equip_weapon_short-blade"] and model.weapon_tip != null, "outro arquivo de aparência, outro desenho")
	other.clear(model)
	# Os dois lugares de acessório do Core (accessory-1, accessory-2) usam a aparência do tipo, cada um num quadril.
	var mannequin_root := Node3D.new()
	main.add_child(mannequin_root)
	var mannequin: Variant = main.model_script.new()
	mannequin.build(mannequin_root, {})
	var jewels: RefCounted = main.gear_script.new(main.gear_looks)
	jewels.sync(mannequin, {"accessory-1": "lucky-charm", "accessory-2": "lucky-charm", "armor": "padded-vest", "weapon": "training-staff"})
	var left: Array = mannequin.attachment("hip_l").get_children().filter(func(c: Node) -> bool: return String(c.name).begins_with("Equip_"))
	var right: Array = mannequin.attachment("hip_r").get_children().filter(func(c: Node) -> bool: return String(c.name).begins_with("Equip_"))
	_expect(left.size() == 1 and right.size() == 1 and mannequin.grip == "staff" and jewels.report.size() == 4, "amuletos nos dois quadris, cajado na mão: %s" % [jewels.report])
	_expect(_gear_view()["model"].grip == "none", "e o modelo do jogo não foi tocado")
	jewels.clear(mannequin)
	mannequin_root.queue_free()
	# Todo equipamento do catálogo tem desenho próprio (nenhum cai na forma provisória), inclusive os que o nível 1 ainda não veste.
	var catalog_drawn := 0
	for item in main.goods.values():
		if item["category"] in ["weapon", "armor", "accessory"]:
			var slot: String = {"weapon": "weapon", "armor": "armor", "accessory": "accessory-1"}[item["category"]]
			_expect(main.gear_looks["equipment"].has(item["visual"]), "%s tem aparência própria" % item["id"])
			var piece: RefCounted = main.gear_script.new(main.gear_looks)
			piece.sync(mannequin, {slot: item["visual"]})
			_expect(piece.report.get(slot) == item["visual"] and not piece.holders.is_empty(), "%s é desenhado no manequim" % item["id"])
			piece.clear(mannequin)
			catalog_drawn += 1
	gear_extra["catalog_drawn"] = catalog_drawn
	# Um modelo sem os pontos opcionais continua funcionando: só fica sem equipamento desenhado.
	var plain := Node3D.new()
	main.add_child(plain)
	var stub := _PlainModel.new()
	stub.attach_to(plain)
	var again: RefCounted = main.gear_script.new(main.gear_looks)
	again.sync(stub, {"weapon": "short-blade"})
	_expect(again.report.get("weapon") == "short-blade", "um modelo sem adopt() recebe as formas com materiais próprios")
	again.clear(stub)
	plain.queue_free()
	await _frames(1)
	var worn_core: Array = _hero()["inventory"]["items"].filter(func(i: Dictionary) -> bool: return i["slot"] != null)
	_expect(worn_core.is_empty(), "o Core nunca soube de nada disso")

# Um modelo mínimo: só attachment().
class _PlainModel:
	extends RefCounted
	var hand: Node3D
	func attach_to(parent: Node3D) -> void:
		hand = Node3D.new()
		parent.add_child(hand)
	func attachment(_name: String) -> Node3D:
		return hand
