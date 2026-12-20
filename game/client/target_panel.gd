extends PanelContainer
# Painel de informações do alvo selecionado (LOTE-048-C, EXPERIMENTAL). Só leitura: mostra o que o Core informou sobre a criatura
# escolhida por clique ou Tab; não emite comando algum. Interface original, na mesma linguagem dos painéis do cliente.
#
# O nível só aparece para quem tem nível de verdade (personagens). As criaturas do cenário não trazem nível autoral: o campo
# `level` do estado delas é derivado de uma experiência que não usam, e mostrá-lo seria inventar um dado.

const CATEGORY_NAMES := {"amorph": "amorfa", "quadruped": "quadrúpede", "humanoid": "humanoide"}
const PROFILE_NAMES := {"passive": "passiva", "reactive": "reativa", "aggressive": "agressiva"}
const MODE_NAMES := {"idle": "parada", "patrol": "patrulhando", "chase": "perseguindo", "attack": "atacando", "return": "voltando",
	"defeated": "derrotada", "respawn": "ressurgindo"}
const STAGE_NAMES := {"windup": "preparando o golpe", "recovery": "recuperando"}
const TICKS_PER_SECOND := 30.0
const MAX_EFFECTS := 6

var title_label: Label
var level_label: Label
var meta_label: Label
var health_bar: ProgressBar
var health_label: Label
var state_label: Label
var effects_label: Label
var shown_id := ""                         # o alvo que o painel mostra agora ("" = escondido)

func _init() -> void:
	name = "TargetPanel"
	visible = false
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	var style := StyleBoxFlat.new()
	style.bg_color = Color(0.07, 0.08, 0.1, 0.82)
	style.border_color = Color(0.85, 0.35, 0.3, 0.95)
	style.set_border_width_all(2)
	style.set_corner_radius_all(6)
	style.set_content_margin_all(10)
	add_theme_stylebox_override("panel", style)
	custom_minimum_size = Vector2(250, 0)
	var box := VBoxContainer.new()
	box.add_theme_constant_override("separation", 3)
	box.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(box)
	var head := HBoxContainer.new()
	head.mouse_filter = Control.MOUSE_FILTER_IGNORE
	box.add_child(head)
	title_label = _label(head, 17, Color(1.0, 0.88, 0.75))
	title_label.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	level_label = _label(head, 14, Color(1.0, 0.85, 0.4))
	meta_label = _label(box, 13, Color(0.78, 0.82, 0.88))
	health_bar = ProgressBar.new()
	health_bar.min_value = 0.0
	health_bar.max_value = 1000.0
	health_bar.show_percentage = false
	health_bar.custom_minimum_size = Vector2(0, 16)
	health_bar.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var fill := StyleBoxFlat.new()
	fill.bg_color = Color(0.8, 0.2, 0.2)
	fill.set_corner_radius_all(3)
	var back := StyleBoxFlat.new()
	back.bg_color = Color(0.2, 0.08, 0.08, 0.9)
	back.set_corner_radius_all(3)
	health_bar.add_theme_stylebox_override("fill", fill)
	health_bar.add_theme_stylebox_override("background", back)
	box.add_child(health_bar)
	health_label = _label(box, 13, Color(1, 1, 1))
	health_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	state_label = _label(box, 13, Color(0.9, 0.9, 0.7))
	effects_label = _label(box, 12, Color(0.85, 0.8, 1.0))

func _label(parent: Node, size: int, color: Color) -> Label:
	var label := Label.new()
	label.add_theme_font_size_override("font_size", size)
	label.add_theme_color_override("font_color", color)
	label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	parent.add_child(label)
	return label

# `names`: identificador de habilidade ou item -> nome; `look`: a aparência da criatura (categoria).
func refresh(entity: Dictionary, look: Dictionary, now: float, names: Dictionary) -> void:
	if entity.is_empty() or not entity["alive"] or entity["kind"] != "creature":
		clear()
		return
	shown_id = entity["id"]
	visible = true
	title_label.text = _title(entity["id"], look)
	level_label.text = "Nível %s" % entity["level"] if entity["kind"] == "character" else ""
	level_label.visible = level_label.text != ""
	var meta := [CATEGORY_NAMES.get(look.get("category", "amorph"), "criatura")]
	var mind: Variant = entity.get("mind")
	if mind is Dictionary:
		meta.append("%s" % PROFILE_NAMES.get(mind["profile"], mind["profile"]))
	meta_label.text = " · ".join(meta)
	health_bar.value = float(entity["healthPermille"])
	health_label.text = "Vida %s / %s" % [entity["health"], entity["maxHealth"]]
	state_label.text = "Estado: " + _state(entity)
	effects_label.text = _effects(entity, now, names)
	effects_label.visible = effects_label.text != ""

func clear() -> void:
	shown_id = ""
	visible = false

func _title(id: String, look: Dictionary) -> String:
	return String(look.get("name", id.replace("-", " ").capitalize()))

func _state(entity: Dictionary) -> String:
	var mind: Variant = entity.get("mind")
	var text: String = MODE_NAMES.get(mind["mode"], mind["mode"]) if mind is Dictionary else "sem comportamento"
	var fighter: Dictionary = entity.get("fighter", {})
	if fighter.get("stage", "none") != "none":
		text = "%s (%s)" % [text, STAGE_NAMES[fighter["stage"]]]
	return text

func _effects(entity: Dictionary, now: float, names: Dictionary) -> String:
	var lines: Array[String] = []
	for effect in entity.get("effects", []):   # os contratos anteriores às habilidades não os têm
		if lines.size() >= MAX_EFFECTS:
			lines.append("…")
			break
		var seconds := maxf(0.0, (float(effect["until"]) - now) / TICKS_PER_SECOND)
		var stacks := int(effect["stacks"])
		lines.append("%s%s · %.1f s" % [names.get(effect["ability"], effect["ability"]), " ×%d" % stacks if stacks > 1 else "", seconds])
	return "\n".join(lines)
