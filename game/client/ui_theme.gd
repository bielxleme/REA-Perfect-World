extends RefCounted
# Tema compartilhado da interface (LOTE054, EXPERIMENTAL): cores, tipografia, espaçamentos, molduras e estados num Theme nativo do Godot.
# As janelas do gerenciador (ui_windows.gd) o herdam; um painel escolhe uma variação (theme_type_variation) em vez de criar estilos.
#
# Paleta candidata aprovada no LOTE054. As superfícies onde há texto nunca são mais claras que PANEL: todas as cores de texto mantêm ali
# 4,5:1 ou mais (a suíte ui-foundation confere). O estado selecionado muda também a borda, para não depender só da cor.
# Fontes: Cinzel e Inter são candidatas; até a integração, vale a fonte embutida no Godot (Open Sans), com os títulos em peso maior.

const BACKGROUND := Color("141c29")
const PANEL := Color("263244")
const TITLE := Color("eac47c")
const TEXT := Color("f1f5f9")
const SUCCESS := Color("4ade80")
const ERROR := Color("f87171")
const WARNING := Color("fbbf24")
const INFO := Color("60a5fa")
const MUTED := Color("94a3b8")
const SPECIAL := Color("c084fc")

const SURFACE := Color("1c2738")   # linhas, botões e células: entre o fundo e o painel
const EDGE := Color("52647d")
const TEXT_COLORS := {"title": TITLE, "text": TEXT, "success": SUCCESS, "error": ERROR, "warning": WARNING, "info": INFO, "muted": MUTED, "special": SPECIAL}
const SURFACES := {"background": BACKGROUND, "panel": PANEL, "surface": SURFACE}

const SMALL := 12
const BODY := 14
const HEADING := 15
const WINDOW_TITLE := 17
const GAP := 4
const PADDING := 10

# `text_scale` prepara a preferência futura de tamanho de texto; nada a guarda ainda.
static func build(text_scale := 1.0) -> Theme:
	var theme := Theme.new()
	var bold := FontVariation.new()
	bold.base_font = ThemeDB.fallback_font
	bold.variation_embolden = 0.4
	theme.default_font = ThemeDB.fallback_font
	theme.default_font_size = roundi(BODY * text_scale)

	theme.set_color("font_color", "Label", TEXT)
	for role: String in TEXT_COLORS:   # SuccessLabel, ErrorLabel, MutedLabel...
		_label(theme, role.capitalize() + "Label", TEXT_COLORS[role], roundi(BODY * text_scale))
	_label(theme, "SmallLabel", TEXT, roundi(SMALL * text_scale))
	_label(theme, "HintLabel", MUTED, roundi(SMALL * text_scale))
	_label(theme, "HeadingLabel", TITLE, roundi(HEADING * text_scale))
	_label(theme, "WindowTitleLabel", TITLE, roundi(WINDOW_TITLE * text_scale))
	theme.set_font("font", "HeadingLabel", bold)
	theme.set_font("font", "WindowTitleLabel", bold)

	var frame := box(Color(PANEL, 0.98), TITLE.darkened(0.35), 2, PADDING)
	frame.shadow_color = Color(0, 0, 0, 0.45)
	frame.shadow_size = 6
	theme.set_stylebox("panel", "PanelContainer", frame)
	var front := frame.duplicate() as StyleBoxFlat
	front.border_color = TITLE
	_variation(theme, "ActiveWindow", "PanelContainer")
	theme.set_stylebox("panel", "ActiveWindow", front)
	_variation(theme, "WindowBar", "PanelContainer")
	theme.set_stylebox("panel", "WindowBar", box(BACKGROUND, BACKGROUND, 0, 4))

	_button(theme, "Button", SURFACE, EDGE, TEXT, 4)
	_variation(theme, "TabButton", "Button")
	for state: String in ["pressed", "hover_pressed"]:   # a aba aberta tem uma faixa embaixo, além da cor
		var tab := box(BACKGROUND, TITLE, 0, 4)
		tab.border_width_bottom = 3
		theme.set_stylebox(state, "TabButton", tab)
	_variation(theme, "PrimaryButton", "Button")
	_button(theme, "PrimaryButton", TITLE, TITLE, BACKGROUND, 5)
	theme.set_color("font_pressed_color", "PrimaryButton", TITLE)
	theme.set_font("font", "PrimaryButton", bold)
	_variation(theme, "Cell", "Button")
	_button(theme, "Cell", SURFACE, EDGE, TEXT, 0)
	_variation(theme, "ChosenCell", "Button")
	for state: String in ["normal", "hover", "pressed", "hover_pressed"]:
		theme.set_stylebox(state, "ChosenCell", box(BACKGROUND, TITLE, 3, 0))

	for color: String in ["font_color", "font_hover_color", "font_pressed_color", "font_hover_pressed_color"]:
		theme.set_color(color, "CheckBox", TEXT)
	for state: String in ["normal", "hover", "pressed", "hover_pressed", "disabled", "focus"]:
		theme.set_stylebox(state, "CheckBox", StyleBoxEmpty.new())
	theme.set_stylebox("normal", "LineEdit", box(BACKGROUND, EDGE, 1, 5))
	theme.set_stylebox("focus", "LineEdit", box(BACKGROUND, TITLE, 2, 5))
	theme.set_color("font_color", "LineEdit", TEXT)
	theme.set_stylebox("panel", "TooltipPanel", box(BACKGROUND, TITLE.darkened(0.35), 1, 8))
	theme.set_color("font_color", "TooltipLabel", TEXT)
	theme.set_constant("separation", "HBoxContainer", GAP)
	theme.set_constant("separation", "VBoxContainer", GAP)
	return theme

static func box(fill: Color, border: Color, width: int, padding: int) -> StyleBoxFlat:
	var style := StyleBoxFlat.new()
	style.bg_color = fill
	style.border_color = border
	style.set_border_width_all(width)
	style.set_corner_radius_all(4)
	style.set_content_margin_all(padding)
	return style

static func _variation(theme: Theme, variation: String, base: String) -> void:
	theme.set_type_variation(variation, base)

static func _label(theme: Theme, variation: String, color: Color, size: int) -> void:
	_variation(theme, variation, "Label")
	theme.set_color("font_color", variation, color)
	theme.set_font_size("font_size", variation, size)

static func _button(theme: Theme, type: String, fill: Color, border: Color, text: Color, padding: int) -> void:
	var hover := border.lightened(0.35)
	theme.set_stylebox("normal", type, box(fill, border, 1, padding))
	theme.set_stylebox("hover", type, box(fill, hover, 2, padding))
	for state: String in ["pressed", "hover_pressed"]:
		theme.set_stylebox(state, type, box(BACKGROUND, TITLE, 2, padding))
	theme.set_stylebox("disabled", type, box(BACKGROUND, EDGE.darkened(0.3), 1, padding))
	theme.set_stylebox("focus", type, box(Color.TRANSPARENT, INFO, 2, padding))
	for color: String in ["font_color", "font_hover_color", "font_focus_color"]:
		theme.set_color(color, type, text)
	for color: String in ["font_pressed_color", "font_hover_pressed_color"]:
		theme.set_color(color, type, TITLE)
	theme.set_color("font_disabled_color", type, MUTED)

# Contraste entre duas cores opacas (WCAG 2): 1 a 21.
static func contrast(a: Color, b: Color) -> float:
	var one := a.srgb_to_linear().get_luminance()
	var two := b.srgb_to_linear().get_luminance()
	return (maxf(one, two) + 0.05) / (minf(one, two) + 0.05)
