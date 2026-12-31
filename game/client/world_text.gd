extends Node
# Tamanho dos textos do mundo (LOTE062, revisão visual, EXPERIMENTAL). Só apresentação: os nomes, itens e números que entram no
# grupo ficam em uma altura de fonte em px da janela, sem depender da escala da interface nem crescer junto com a resolução.
# Quem cria o rótulo o põe no grupo; sem este nó na cena (cenários anteriores), o grupo não muda nada.

const GROUP := "world_text"
const ITEM_SHARE := 0.019                # nomes de itens, saque e viagem: parte da altura da janela, entre os limites
const ITEM_PX := Vector2(14.0, 20.0)
const NAME_SHARE := 0.022                # nomes de personagens: teto; longe da câmera continuam encolhendo
const NAME_PX := Vector2(15.0, 22.0)     # vale para nomes, marcadores e números, como na maquete aprovada
const LOWEST := 576.0                    # abaixo da altura mínima apoiada a conta é a dela

static func item_px(high: float) -> float:
	return clampf(high * ITEM_SHARE, ITEM_PX.x, ITEM_PX.y)

static func name_px(high: float, ratio := 1.0) -> float:
	return clampf(high * NAME_SHARE, NAME_PX.x, NAME_PX.y) * ratio

# Metros por px da janela a um metro da câmera (perspectiva com o campo na vertical).
static func focal(view: Camera3D, high: float) -> float:
	return high / (2.0 * tan(deg_to_rad(view.fov) / 2.0))

# A altura da fonte do rótulo na janela, em px.
static func screen_px(label: Label3D, view: Camera3D, high: float) -> float:
	var px := label.font_size * label.pixel_size * focal(view, high)
	return px if label.fixed_size else px / maxf(view.global_position.distance_to(label.global_position), 0.1)

func _ready() -> void:
	process_priority = 100   # depois de quem ajusta o rótulo no quadro (o terreno encolhe os nomes perto da câmera)

func _process(_delta: float) -> void:
	var camera := get_viewport().get_camera_3d()   # a cena cria a câmera depois do HUD
	if camera == null:
		return
	var high := maxf(float(get_tree().root.size.y), LOWEST)
	var scale := focal(camera, high)
	for label: Label3D in get_tree().get_nodes_in_group(GROUP):
		if label.font_size <= 0:
			continue
		if label.fixed_size:
			label.pixel_size = item_px(high) / (label.font_size * scale)
			continue
		# O tamanho de projeto é o que outro código escreveu; o nosso não vira base, senão o nome só encolheria.
		var written: float = label.get_meta("world_written", -1.0)
		var base: float = label.get_meta("world_base", label.pixel_size)
		if absf(label.pixel_size - written) > 0.0000001:
			base = label.pixel_size
			label.set_meta("world_base", base)
		var away := maxf(camera.global_position.distance_to(label.global_position), 0.1)
		var out := minf(base, name_px(high, label.get_meta("world_ratio", 1.0)) * away / (label.font_size * scale))
		label.pixel_size = out
		label.set_meta("world_written", label.pixel_size)
