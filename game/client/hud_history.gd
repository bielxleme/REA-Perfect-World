extends PanelContainer
# Histórico do jogador (LOTE062, revisão visual, EXPERIMENTAL): os acontecimentos que o cliente recebeu, com a categoria informada
# por quem anota. Só memória: nada é gravado nem volta na sessão seguinte. "Conversa" está reservada; nada a produz ainda.
# Cada acontecimento entra quando chega, alertas inclusive, uma vez só; um alerta que se resolve é marcado na própria linha.
# Quem está no fim acompanha as mensagens novas; quem está lendo as antigas continua na mesma linha. Vazio, é só o cabeçalho.

const LIMIT := 200
const KINDS := {"system": ["Sistema", "#a7b4c8"], "combat": ["Combate", "#fca5a5"], "loot": ["Coleta", "#6ee7a8"], "chat": ["Conversa", "#d8b4fe"]}
const TITLE := Color("eac47c")
const LINE := 19.0                    # px lógicos por linha
const SOLVED := "  [color=#94a3b8]· resolvido[/color]"

var entries: Array = []               # [categoria, texto guardado, texto mostrado, resolvido, número]
var collapsed := false                # escolha do jogador: nenhuma mensagem a desfaz
var toggle: Button
var body: RichTextLabel
var _painted: Array = []
var _drawn := 0                       # número da entrada na primeira linha desenhada
var _serial := 0

func _init() -> void:
	name = "History"
	var style := StyleBoxFlat.new()
	style.bg_color = Color(0.078, 0.11, 0.16, 0.92)
	style.border_color = Color("52647d")
	style.set_border_width_all(1)
	style.set_corner_radius_all(6)
	style.set_content_margin_all(6)
	add_theme_stylebox_override("panel", style)
	mouse_filter = Control.MOUSE_FILTER_STOP    # painel com fundo consome o clique e a roda
	mouse_force_pass_scroll_events = false
	var column := VBoxContainer.new()
	column.add_theme_constant_override("separation", 2)
	add_child(column)
	var head := HBoxContainer.new()
	column.add_child(head)
	var title := Label.new()
	title.text = "Histórico"
	title.add_theme_color_override("font_color", TITLE)
	title.add_theme_font_size_override("font_size", 13)
	title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	head.add_child(title)
	toggle = Button.new()
	toggle.focus_mode = Control.FOCUS_NONE      # o teclado continua sendo do jogo
	toggle.custom_minimum_size = Vector2(26, 20)
	toggle.add_theme_font_size_override("font_size", 13)
	toggle.pressed.connect(func() -> void: fold(not collapsed))
	head.add_child(toggle)
	body = RichTextLabel.new()
	body.bbcode_enabled = true
	body.scroll_following = true
	body.focus_mode = Control.FOCUS_NONE
	body.add_theme_font_size_override("normal_font_size", 13)
	body.add_theme_color_override("default_color", Color("f1f5f9"))
	column.add_child(body)
	fold(false)

func fold(value: bool) -> void:
	collapsed = value
	_show_body()
	toggle.text = "+" if value else "–"
	toggle.tooltip_text = "Abrir o histórico" if value else "Recolher o histórico"
	toggle.accessibility_name = toggle.tooltip_text
	reset_size()

func _show_body() -> void:
	body.visible = not collapsed and not entries.is_empty()

func add(kind: String, raw: String, shown: String) -> void:
	entries.append([kind if KINDS.has(kind) else "system", raw, shown, false, _serial])
	_serial += 1
	if entries.size() > LIMIT:
		entries = entries.slice(-LIMIT)
	paint()

# Os alertas que se resolveram: a linha que já está aqui é marcada; nada é anotado de novo.
func settle(raws: Array) -> void:
	for entry: Array in entries:
		if entry[1] in raws:
			entry[3] = true
	paint()

func clear() -> void:
	entries.clear()
	paint()

# O jogador subiu para ler o que já passou.
func reading() -> bool:
	var bar := body.get_v_scroll_bar()
	return not entries.is_empty() and bar.value < bar.max_value - bar.page - 1.0

func paint() -> void:
	var lines: Array = []
	for entry: Array in entries:
		var kind: Array = KINDS[entry[0]]
		lines.append("[color=%s]▌%s[/color]  %s%s" % [kind[1], kind[0], str(entry[2]).replace("[", "[lb]"), SOLVED if entry[3] else ""])
	_show_body()
	if lines == _painted:
		return
	var bar := body.get_v_scroll_bar()
	var kept := -1          # a entrada no alto da leitura e quanto dela já passou
	var past := 0.0
	if reading() and not _painted.is_empty():
		var top := 0
		while top + 1 < _painted.size() and body.get_paragraph_offset(top + 1) <= bar.value:
			top += 1
		kept = _drawn + top
		past = bar.value - body.get_paragraph_offset(top)
	_painted = lines
	_drawn = _serial if entries.is_empty() else int(entries[0][4])
	body.clear()
	body.append_text("\n".join(lines))
	if kept >= 0 and not lines.is_empty():
		body.get_content_height()   # as linhas novas têm lugar antes de a leitura voltar ao dela
		bar.value = body.get_paragraph_offset(clampi(kept - _drawn, 0, lines.size() - 1)) + past

# Largura do painel e linhas visíveis no máximo; com menos conteúdo, o painel fica menor.
func resize_to(width: float, lines: int) -> void:
	var most := lines * LINE
	var high := most
	if body.visible and body.size.x > 0.0:
		high = clampf(ceilf(body.get_content_height()), LINE, most)
	var size_wanted := Vector2(width - 12.0, high)
	if body.custom_minimum_size != size_wanted:
		body.custom_minimum_size = size_wanted
		reset_size()
