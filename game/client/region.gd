extends "res://terrain.gd"
# Cliente da região explorável (LOTE-045-C, EXPERIMENTAL): o mesmo cliente do terreno (previsão, câmera, salto, combate,
# saves) sobre o cenário "Vale dos Primeiros Passos" (region-scenario.json, contrato 0.4.0 sem alteração). Só muda a
# apresentação: o tema gráfico (region_art.gd) desenha o terreno que o Core entregou, mais os props do manifesto
# (region-art.json). Nenhuma regra mora aqui. O cenário do 045-B continua em terrain.tscn, para testes e regressões.

const RegionArt := preload("res://region_art.gd")
const RegionAutoplay := preload("res://region_autoplay.gd")

var art: RefCounted                # o tema em uso; trocá-lo não afeta o Core
var art_manifest := {}
var art_report := {}
var framed := false

func _init() -> void:
	default_scenario = "res://region-scenario.json"
	slot = "region"
	legacy_slot = "field"
	bridge.version = "0.4.0"

# O céu, a luz e o piso vêm do tema, depois que o terreno chega (ver _build_terrain).
func _build_scenery(_width: int, _height: int) -> void:
	pass

func _build_terrain() -> void:
	art_manifest = _read_json(str(options.get("art", ProjectSettings.globalize_path("res://region-art.json"))))
	art = RegionArt.new()
	art_report = art.build(self, terrain, art_manifest, TERRAIN_LAYER, {"shadows": not options.has("no-shadows")})

# Na primeira vez, a câmera já começa em volta do personagem (e não varre o mundo a partir da origem).
func _move_camera(delta: float) -> void:
	if not framed and not hero_id.is_empty() and views.has(hero_id):
		framed = true
		focus_view = views[hero_id]["node"].position + Vector3(0.0, CAMERA_LIFT, 0.0)
		seen_y = views[hero_id]["node"].position.y
	super(delta)

func _make_autoplay() -> Node:
	return RegionAutoplay.new()
