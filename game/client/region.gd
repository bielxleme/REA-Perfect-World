extends "res://terrain.gd"
# Cliente da região explorável (LOTE-045-C, EXPERIMENTAL): o mesmo cliente do terreno (previsão, câmera, salto, combate,
# saves) sobre o cenário "Vale dos Primeiros Passos". LOTE-046-C: por padrão region-behavior-scenario.json (0.5.0, com o
# comportamento das criaturas decidido no Core); LOTE-047-A: o padrão passou a region-combat-scenario.json (0.6.0, ciclo de
# ataque); LOTE-047-B: region-abilities-scenario.json (0.7.0, habilidades);
# LOTE-048-A: region-items-scenario.json (0.8.0, itens por instância); LOTE-050-A: region-vitality-scenario.json (0.13.0,
# regeneração, derrota e volta ao ponto seguro); LOTE052: o padrão passou a region-trainer-scenario.json (0.14.0, instrutora);
# LOTE053: o padrão passou a region-merchant-scenario.json (0.15.0, mercadora); LOTE055-B: region-travel-scenario.json (0.16.0,
# clique no chão anda até lá); LOTE058-B: region-long-travel-scenario.json (0.17.0, destinos de longa distância; o 0.16.0 segue
# aceito); LOTE060-B: region-crafting-scenario.json (0.18.0, a oficina do Artesão Caio; o 0.17.0 segue aceito). Os cenários
# 0.4.0 a 0.7.0 continuam aceitos, com a apresentação que tinham (--scenario). Só muda a
# apresentação: o tema gráfico (region_art.gd) desenha o terreno que o Core entregou, mais os props do manifesto
# (region-art.json). Nenhuma regra mora aqui. O cenário do 045-B continua em terrain.tscn, para testes e regressões.

const RegionArt := preload("res://region_art.gd")
const RegionAutoplay := preload("res://obs_autoplay.gd")   # LOTE062-B; estende o hud_autoplay.gd (LOTE062)
const HudLayout := preload("res://hud_layout.gd")   # LOTE062: zonas do HUD, modo compacto, ajuda, painel técnico e avisos
const WorldText := preload("res://world_text.gd")   # LOTE062: nomes, itens e números do mundo em altura controlada
const NpcPicker := preload("res://npc_picker.gd")   # LOTE061: o alvo sob o cursor, o mesmo para o destaque e o clique
const NpcApproach := preload("res://npc_approach.gd")   # LOTE061: ir até um personagem distante e abrir a conversa
const CraftOrder := preload("res://craft_order.gd")   # LOTE060-B: o pedido de fabricação em andamento
const TravelLayer := preload("res://travel_layer.gd")   # LOTE055-B: clique no chão, marcadores e confirmação da retomada
const Minimap := preload("res://minimap.gd")   # LOTE056: o minimapa dos cenários com viagem
const RegionMap := preload("res://region_map.gd")   # LOTE057: o mapa regional, sobre a mesma imagem do minimapa
const UiWindows := preload("res://ui_windows.gd")   # LOTE054: tema, janelas e prioridade de entrada da interface
const LootFx := preload("res://loot_fx.gd")
const QuestLayer := preload("res://quest_layer.gd")   # LOTE-049-A: NPCs, conversa e diário
const PROFILE_NAMES := {"passive": "passiva", "reactive": "reativa", "aggressive": "agressiva"}
const MODE_NAMES := {"idle": "repouso", "patrol": "patrulha", "chase": "perseguição", "attack": "ataque", "return": "retorno",
	"defeated": "derrotada", "respawn": "ressurgindo"}
const MOOD_DROP := 0.22            # m: a linha de perfil e estado, logo abaixo do nome
const Humanoid := preload("res://humanoid.gd")
const TICKS_PER_SECOND := 30.0     # a mesma cadência do Core, para converter vz (unidades por tick) em m/s
const MODEL_TAG_HEIGHT := 2.05     # o nome fica acima da cabeça do humanoide
const SPEED_SMOOTHING := 18.0      # 1/s: suavização da velocidade visual medida

# LOTE-046-A (EXPERIMENTAL): o personagem é um modelo trocável (ver o contrato em humanoid.gd). Ele só lê o estado que o
# Core entregou (chão, velocidade vertical) e o quanto o personagem desenhado andou; não move nada, não colide e não decide combate.
var model_script: Script = Humanoid
var model_stats := {"frames": 0, "states": {}, "min_clearance": 99.0, "max_speed": 0.0, "swaps": 0}

# LOTE-046-B (EXPERIMENTAL): as criaturas ganham modelos por categoria (amorfa, quadrúpede, humanoide), escolhidos e variados só
# por creature-looks.json (por id). Reagem aos eventos do Core (ataque, dano, derrota) e à velocidade visual; nada além disso.
const CREATURE_CATEGORIES := {
	"amorph": preload("res://creature_amorph.gd"),
	"quadruped": preload("res://creature_quadruped.gd"),
	"humanoid": preload("res://creature_humanoid.gd"),
}
const CORPSE_HOLD := 1.6           # s: o corpo derrotado fica no chão antes de sumir
const CORPSE_FADE := 0.6           # s: e some em transparência
const SLOPE_SAMPLES := [0.8, 1.6, 2.4]   # m atrás do corpo derrotado onde se mede a altura do terreno
const SLOPE_LIMIT := 0.35

var creature_scripts: Dictionary = CREATURE_CATEGORIES.duplicate()   # categoria -> script; substituível
var creature_looks := {}
var corpses: Array = []
var hero_corpse := {}                  # LOTE-050-A-R1: o modelo do jogador permanece no lugar da queda até a volta
var creature_stats := {"installed": 0, "attack": 0, "hurt": 0, "defeat": 0, "corpses": 0, "revived": 0, "respawned": 0}
var _looks_loaded := false

# LOTE-047-A (EXPERIMENTAL): o ciclo de ataque desenhado. A fase (0..1, 0,5 = impacto) sai do estado e dos eventos do Core; o
# cliente só interpola entre ticks e nunca adianta um impacto. Dano, acerto e erro são sempre do Core.
const STRIKE_U := 0.5
const RELEASE_RATE := 4.0          # 1/s: um ataque cancelado volta à pose normal
const SETTLE_RATE := 2.5
const CAST_SECONDS := 0.5          # habilidades não têm fases no Core: o gesto é só um relógio local
const MAX_AHEAD := 4.0             # ticks que o desenho pode interpolar além do último estado confirmado
const TRACER_SECONDS := 0.16
const ORDER_SLACK := 500_000       # a mesma folga do Core (Combat.Slack)
const STAGE_NAMES := {"windup": "preparando", "recovery": "recuperando"}
const END_NAMES := {"unreachable": "alvo inalcançável: ordem encerrada", "cancelled": "ataque cancelado"}

var combat := false                # o cenário tem ciclo de ataque (0.6.0 em diante)
var profiles := {}                 # id -> perfil do catálogo
var since_reply := 0.0             # s desde a última resposta, para interpolar a fase
var latched := Vector2i.ZERO       # teclas que já estavam seguradas ao ordenar: esperam a ordem acabar ou uma mudança
var ranged_key: Key = KEY_Q
var cancel_key: Key = KEY_X
var combat_stats := {"windup": 0, "impact": 0, "miss": 0, "cancelled": 0, "tracers": 0, "reactions": 0, "late_max": 0.0}

# LOTE-047-B (EXPERIMENTAL): barra, gestos e efeitos das habilidades. O catálogo e os prazos vêm do Core; os identificadores
# `visual` e `animation` viram formas e poses por ability-looks.json. Barra e efeitos são trocáveis.
const CODE_NAMES := {"ON_COOLDOWN": "em recarga", "NOT_ENOUGH_ENERGY": "sem energia", "LEVEL_TOO_LOW": "nível insuficiente",
	"ABILITY_NOT_KNOWN": "habilidade não aprendida", "NO_TARGET": "sem alvo", "INVALID_TARGET": "alvo inválido", "OUT_OF_RANGE": "alvo longe demais", "NOT_READY": "ainda não",
	"ITEM_NOT_IN_INVENTORY": "o item não está no inventário", "WRONG_SLOT": "lugar incompatível", "SLOT_EMPTY": "nada equipado ali", "INVENTORY_FULL": "inventário cheio",
	"INVALID_QUANTITY": "quantidade inválida", "INVALID_SPACE": "espaço inválido", "SPACE_OCCUPIED": "espaço ocupado", "STACK_FULL": "pilha cheia",
	"NOT_CONSUMABLE": "não é consumível", "NO_EFFECT": "não faria efeito agora", "ENTITY_DEFEATED": "derrotado",
	"UNKNOWN_DROP": "não está mais no chão", "DROP_UNREACHABLE": "sem caminho até lá", "NOTHING_TO_COLLECT": "nada para coletar por perto", "GOLD_LIMIT": "Ouro no limite"}
const FAIL_NAMES := {"range": "fora do alcance", "sight": "sem visão", "defeated": "alvo caído", "respawned": "alvo ressurgido",
	"energy": "sem energia", "cooldown": "em recarga", "level": "nível insuficiente", "learning": "não aprendida"}
const BAR_KEYS := 7

var bar_script: Script = preload("res://ability_bar.gd")
var fx_script: Script = preload("res://ability_fx.gd")
var gifted := false                # o cenário tem habilidades (0.7.0)
var gifts := {}                    # id -> entrada do catálogo
var gestures := {}                 # `animation` -> pose do modelo
var ability_bar: Control
var fx: RefCounted
var ability_stats := {"windup": 0, "impact": 0, "miss": 0, "cancelled": 0, "affected": 0, "faded": 0, "pressed": 0, "late_max": 0.0}

# LOTE-048-A (EXPERIMENTAL): inventário e equipamentos. O painel só desenha o estado e pede; é trocável.

var panel_script: Script = preload("res://inventory_panel.gd")

# LOTE-048-C (EXPERIMENTAL): equipamentos visíveis no corpo, origem coerente do tiro e painel do alvo. Só apresentação: o
# que está vestido vem do estado do Core (inventory.items[].slot) e a aparência de equipment-looks.json (substituível).
const GearVisuals := preload("res://equipment_visuals.gd")
const TargetPanel := preload("res://target_panel.gd")
var gear_script: Script = GearVisuals      # o montador de equipamentos; substituível sem tocar nos itens
var gear_looks := {}
var target_panel: Control
var gear_stats := {"syncs": 0, "tracers_from_hand": 0, "tracers_from_tip": 0, "tracers_fallback": 0, "panel_updates": 0}
var stocked := false              # o cenário tem itens por instância (0.8.0)
var goods := {}                    # id -> definição do item
var places: Array = []             # os lugares de equipamento do catálogo
var inventory_panel: Control
var inventory_key: Key = KEY_I
var item_stats := {"equipped": 0, "unequipped": 0, "used": 0, "moved": 0, "merged": 0, "divided": 0}

# LOTE-048-B (EXPERIMENTAL): o que está no chão vem do Core; aqui só se desenha e se pede a coleta. A raridade é só rótulo e cor
# (item-looks.json): nenhuma regra a conhece.
const PICK_PIXELS := 34.0          # px: folga do clique sobre um drop
const DROP_LIFT := 0.18            # m acima do chão
const NAME_CROWD := 2.5             # metros: abaixo disso os nomes se empilham
const NAME_STEP := 34.0             # altura de um nome, em pontos da fonte
var looted := false                # o cenário tem recompensas (0.9.0)
var loot_rules := {}               # alcance e permanência, do Core (só vêm nos estados completos)
var ground := {}                   # id do drop -> {"node", "label", "drop"}
var item_looks := {}               # item-looks.json inteiro
var pickup_key: Key = KEY_Z
var auto_key: Key = KEY_V
var loot_stats := {"dropped": 0, "collected": 0, "expired": 0, "released": 0, "withheld": 0}

# LOTE-048-B-R1 (EXPERIMENTAL): no 0.10.0 o clique vai até o item; a animação (loot_fx.gd) é só desenho e não atrasa nada.
const NAMED_LIMIT := 24            # só os drops mais próximos da câmera mostram o nome: um chão cheio não vira uma parede de texto
const NAME_STACK := 6              # nomes um sobre o outro, no máximo
const CROWDED := 200               # a partir daqui o HUD mostra quantos há no chão
const RELEASE_NAMES := {"gone": "o item sumiu do chão", "unreachable": "sem caminho até o item", "full": "inventário cheio",
	"limit": "Ouro no limite", "cancelled": "cancelada"}
var roaming := false               # o cenário aceita ir até um drop (0.10.0 e 0.11.0)
# LOTE-048-B-R2 (EXPERIMENTAL): no 0.11.0 o chão é persistente; o Core diz quantos há, o teto e quem espera espaço para voltar.
const NEAR_FULL := 0.8             # a partir daqui o jogador é avisado
var _near_full := false
var _held_back := 0                # criaturas cujo ressurgimento espera espaço, no último estado visto
var loot_fx: Node3D
var _born := {}                    # id -> evento "dropped" deste estado
var _auto_seen: Variant = null     # a última opção de coleta automática vista, para avisar só quando muda
var _asking := ""                  # a operação que está sendo respondida, para explicar uma recusa de save
var _shapes := {}                  # malhas e tintas compartilhadas entre os drops
var _paints := {}

# LOTE-049-A (EXPERIMENTAL): no 0.12.0 há NPCs, conversas e missões; quem decide tudo é o Core (state.lore). A camada só
# desenha e pede (quest_layer.gd); a aparência dos NPCs vem de npc-looks.json.
var questing := false
var quest_layer: Node
var _npc_positions: Array = []
# LOTE-050-A (EXPERIMENTAL): no 0.13.0 a regeneração, a derrota e a volta ao ponto seguro são do Core (vitals de cada
# personagem e state.vitality). A cena só mostra a contagem até a volta e põe a vista no ponto quando o Core a anuncia.
var vital := false
var taught := false                # LOTE052 (EXPERIMENTAL): no 0.14.0 há instrutores (state.trainer); a barra só muda pelo estado
var trading := false               # LOTE053 (EXPERIMENTAL): no 0.15.0 há também mercadores (state.merchant); Ouro e itens só mudam pelo estado
var travelling := false            # LOTE055-B (EXPERIMENTAL): no 0.16.0 e no 0.17.0 (LOTE058-B) o personagem vai sozinho até o ponto clicado
var craft := CraftOrder.new()      # LOTE060-B (EXPERIMENTAL): no 0.18.0 há artesãos (state.crafting); um pedido por vez
var travel: TravelLayer
var approach := NpcApproach.new()   # LOTE061: a intenção de conversar ao chegar; do cliente, fora do save
var resume_key: Key = KEY_Y
var minimap: Minimap
var map_key: Key = KEY_N
var region_map: RegionMap
var region_map_key: Key = KEY_M    # LOTE057; na loja a tecla continua sendo "quantidade máxima"
var havens := {}                   # id -> nome do ponto seguro, do primeiro estado completo
var vitality_stats := {"defeats": 0, "returns": 0, "snapped": 0}
# LOTE-050-B (EXPERIMENTAL): autosave em pontos seguros (slot dedicado, preservando saves manuais), continuar (F6) e confirmação do R.
const HAVEN_RADIUS := 3_000_000.0  # 3 m ao redor do ponto seguro para autosave ao chegar/progredir
var autosave_slot := "autosave"
var continue_key: Key = KEY_F6
var restart_pending := false
var _confirm_restart: UiWindows.UiWindow
var windows: UiWindows                 # LOTE054: as janelas; o lugar de cada uma dura a sessão do jogo e não vai para saves
var hud: HudLayout                     # LOTE062: só arruma a tela; nada dele vai para o Core nem para saves
var _autosave_dirty := false
var _was_at_haven := false
var _autosave_pending := false
var autosave_stats := {"saved": 0, "continued": 0, "confirm_shown": 0, "confirm_cancelled": 0}
var asked := {}                    # tipo de comando -> quantos a cena pediu nesta execução (só contagem)

# LOTE061 (EXPERIMENTAL): o destaque do que o clique vai pegar: um anel no chão (forma, além da cor) e o cursor de mão.
const AIM_SIZES := {"drop": 0.55, "npc": 1.0, "creature": 1.2}
const AIM_CROWDED_FRAMES := 6      # com o chão cheio o destaque é recalculado a cada tantos quadros; o clique calcula na hora
var aimed := {}                    # {"kind", "id"} destacado agora, ou {}
var aim_ring: MeshInstance3D
var _pointer_at := Vector2(-1, -1) # a última posição do cursor na janela; (-1, -1) fora dela
var _aim_wait := 0

var art: RefCounted                # o tema em uso; trocá-lo não afeta o Core
var art_manifest := {}
var art_report := {}
var framed := false

func _init() -> void:
	default_scenario = "res://region-crafting-scenario.json"
	slot = "region"
	legacy_slot = "field"
	bridge.version = "0.4.0"

# O cenário decide o contrato. Com comportamento (0.5.0) o save vai para "valley" e F7 migra o de "region" (LOTE-046-C).
func reconnect(fault := "") -> bool:
	craft.session_lost()   # LOTE060-B: o host novo não responde pelo pedido do anterior; nada é reenviado
	bridge.version = String(_read_json(scenario).get("version", "0.4.0"))
	if bridge.version == "0.5.0":
		if not options.has("slot"):
			slot = "valley"
		if not options.has("legacy-slot"):
			legacy_slot = "region"
	var crafting := bridge.version == "0.18.0"   # LOTE060-B: a oficina; o resto é o do 0.17.0
	var far := crafting or bridge.version == "0.17.0"   # LOTE058-B: navegação de longa distância
	travelling = far or bridge.version == "0.16.0"
	trading = travelling or bridge.version == "0.15.0"
	taught = trading or bridge.version == "0.14.0"
	vital = taught or bridge.version == "0.13.0"
	# Um autosave por contrato: o "autosave" guarda sessões do 0.13.0 e o "trainer-autosave" as do 0.14.0; nenhum é sobrescrito por outro.
	autosave_slot = "crafting-autosave" if crafting else "long-travel-autosave" if far else "travel-autosave" if travelling else "merchant-autosave" if trading else "trainer-autosave" if taught else "autosave"
	if travel != null:
		travel.reset()
	if minimap != null:
		minimap.reset()
	if region_map != null:
		region_map.reset()
	havens = {}
	questing = vital or bridge.version == "0.12.0"
	_npc_positions.clear()
	if quest_layer != null:   # outra sessão: os NPCs voltam com o primeiro estado completo dela
		quest_layer.queue_free()
		quest_layer = null
	var persistent: bool = questing or bridge.version == "0.11.0"
	roaming = persistent or bridge.version == "0.10.0"
	looted = roaming or bridge.version == "0.9.0"
	_near_full = false
	_held_back = 0
	_auto_seen = null
	stocked = looted or bridge.version == "0.8.0"
	gifted = stocked or bridge.version == "0.7.0"
	combat = gifted or bridge.version == "0.6.0"
	if crafting:   # LOTE060-B: save próprio; F7 migra o "long-travel" e, sem ele, o "long-travel-autosave" (só saves 0.17.0)
		if not options.has("slot"):
			slot = "crafting"
		if not options.has("legacy-slot"):
			legacy_slot = "long-travel"
	elif far:   # LOTE058-B: save próprio; F7 migra o "travel" e, sem ele, o "travel-autosave", o "merchant" e o "merchant-autosave"
		if not options.has("slot"):
			slot = "long-travel"
		if not options.has("legacy-slot"):
			legacy_slot = "travel"
	elif travelling:   # LOTE055-B: save próprio; F7 migra o "merchant" e, sem ele, o "merchant-autosave"
		if not options.has("slot"):
			slot = "travel"
		if not options.has("legacy-slot"):
			legacy_slot = "merchant"
	elif trading:   # LOTE053: save próprio; F7 migra o "trainer" e, sem ele, o "trainer-autosave", o "vitality" e o "autosave"
		if not options.has("slot"):
			slot = "merchant"
		if not options.has("legacy-slot"):
			legacy_slot = "trainer"
	elif taught:   # LOTE052: save próprio; F7 migra o "vitality" e, sem ele, o "autosave" da jornada
		if not options.has("slot"):
			slot = "trainer"
		if not options.has("legacy-slot"):
			legacy_slot = "vitality"
	elif vital:   # LOTE-050-A: save próprio; F7 migra o "quests" e, sem ele, os anteriores, um de cada vez
		if not options.has("slot"):
			slot = "vitality"
		if not options.has("legacy-slot"):
			legacy_slot = "quests"
	elif questing:   # LOTE-049-A: save próprio; F7 migra o "world" e, sem ele, os anteriores, um de cada vez
		if not options.has("slot"):
			slot = "quests"
		if not options.has("legacy-slot"):
			legacy_slot = "world"
	elif persistent:   # LOTE-048-B-R2: save próprio; F7 migra o "drops" e, sem ele, o "loot" e o "items"
		if not options.has("slot"):
			slot = "world"
		if not options.has("legacy-slot"):
			legacy_slot = "drops"
	elif roaming:   # LOTE-048-B-R1: save próprio; F7 migra o "loot" e, sem ele, o "items"
		if not options.has("slot"):
			slot = "drops"
		if not options.has("legacy-slot"):
			legacy_slot = "loot"
	elif looted:   # LOTE-048-B: save próprio; F7 migra o "items"
		if not options.has("slot"):
			slot = "loot"
		if not options.has("legacy-slot"):
			legacy_slot = "items"
	elif stocked:   # LOTE-048-A: save próprio; F7 migra o "abilities"
		if not options.has("slot"):
			slot = "items"
		if not options.has("legacy-slot"):
			legacy_slot = "abilities"
	elif gifted:   # LOTE-047-B: save próprio; F7 migra o "combat"
		if not options.has("slot"):
			slot = "abilities"
		if not options.has("legacy-slot"):
			legacy_slot = "combat"
	elif combat:   # LOTE-047-A: save próprio; F7 migra o "valley"
		if not options.has("slot"):
			slot = "combat"
		if not options.has("legacy-slot"):
			legacy_slot = "valley"
	latched = Vector2i.ZERO
	restart_pending = false
	_autosave_dirty = false
	_was_at_haven = false
	_autosave_pending = false
	if _confirm_restart != null:
		_confirm_restart.visible = false
	return super(fault)

func _others(snapshot: Dictionary) -> Array:
	var list: Array = super(snapshot)
	if questing and snapshot.has("lore") and snapshot["lore"].has("npcs"):
		_npc_positions.clear()
		for npc in snapshot["lore"]["npcs"]:
			_npc_positions.append({"x": int(npc["x"]), "y": int(npc["y"])})
	for pos in _npc_positions:
		list.append(pos)
	return list

func _ready() -> void:
	approach.scene = self
	super()
	ranged_key = OS.find_keycode_from_string(str(_cfg("keys", "ranged", "Q")))
	cancel_key = OS.find_keycode_from_string(str(_cfg("keys", "cancel", "X")))
	inventory_key = OS.find_keycode_from_string(str(_cfg("keys", "inventory", "I")))
	loot_fx = LootFx.new()
	add_child(loot_fx)
	gear_looks = _read_json(str(options.get("equipment-looks", ProjectSettings.globalize_path("res://equipment-looks.json"))))
	var target_layer := CanvasLayer.new()
	add_child(target_layer)
	target_panel = TargetPanel.new()
	target_layer.add_child(target_panel)
	target_panel.set_anchors_and_offsets_preset(Control.PRESET_CENTER_TOP, Control.PRESET_MODE_MINSIZE, 12)
	target_panel.grow_horizontal = Control.GROW_DIRECTION_BOTH
	windows = UiWindows.new()
	add_child(windows)
	_build_confirm_restart()
	resume_key = OS.find_keycode_from_string(str(_cfg("keys", "resume", "Y")))
	travel = TravelLayer.new()
	add_child(travel)
	travel.setup(self)
	map_key = OS.find_keycode_from_string(str(_cfg("keys", "map", "N")))
	minimap = Minimap.new()
	add_child(minimap)
	minimap.setup(self)
	region_map_key = OS.find_keycode_from_string(str(_cfg("keys", "region_map", "M")))
	region_map = RegionMap.new()
	add_child(region_map)
	region_map.setup(self)
	hud = HudLayout.new()
	add_child(hud)
	hud.setup(self)
	add_child(WorldText.new())
	craft.changed.connect(_craft_changed)
	_build_aim_ring()

# A ajuda em três linhas sai da tela fixa: ela fica em F1 (hud_layout.gd), com o mesmo texto de _help_text().
func _build_hud() -> void:
	super()
	for child in title.get_parent().get_parent().get_children():
		if child is Label:
			child.visible = false

# LOTE062: sobre cada entidade, o nome que o jogador lê; o identificador continua no painel técnico (F3).
func tag_name(e: Dictionary) -> String:
	if hud == null:
		return super(e)
	return "Herói" if e["id"] == hero_id else target_panel._title(e["id"], look_for(e["id"], e["kind"]))

# --- Alvo sob o cursor (LOTE061): destaque e clique usam a mesma conta; quem decide conversa e alcance é o Core ---

# O que um clique em `screen` pega, na ordem que já valia: interface, item no chão e então personagem ou criatura, o mais próximo
# do cursor (npc_picker.gd). {"kind": "hud"|"drop"|"creature"|"npc", "id"}; {} se é o chão.
func aim_at(screen: Vector2) -> Dictionary:
	if (travel != null and travel._over_hud(screen)) or _over_window(screen):
		return {"kind": "hud", "id": ""}
	if looted and inventory_panel != null:
		var drop := _drop_at(screen)
		if not drop.is_empty():
			return {"kind": "drop", "id": drop}
	var candidates: Array = []
	for e in state.get("entities", []):
		if e["kind"] == "creature" and e["alive"] and views.has(e["id"]):
			candidates.append(NpcPicker.creature(e["id"], views[e["id"]]["node"].position))
	if quest_layer != null:
		for id in quest_layer.npcs:
			candidates.append(NpcPicker.npc(id, quest_layer.npcs[id]["node"].position))
	return NpcPicker.pick(camera, screen, candidates)

# Janelas e diário, que o mouse não atravessa, pelo retângulo: o registro de cursor do Godot não muda quando uma janela abre
# sob o cursor parado, e não existe nas execuções sem janela do sistema.
func _over_window(screen: Vector2) -> bool:
	var parts: Array = windows.windows.values() if windows != null else []
	if quest_layer != null:
		parts = parts + [quest_layer.journal]
	return parts.any(func(part: Control) -> bool: return part != null and part.is_visible_in_tree() and part.get_global_rect().has_point(screen))

func _build_aim_ring() -> void:
	var torus := TorusMesh.new()
	torus.inner_radius = 0.46
	torus.outer_radius = 0.56
	var paint := StandardMaterial3D.new()
	paint.albedo_color = Color(1.0, 0.95, 0.65)
	paint.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	aim_ring = MeshInstance3D.new()
	aim_ring.name = "Aim"
	aim_ring.mesh = torus
	aim_ring.material_override = paint
	aim_ring.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	aim_ring.visible = false
	add_child(aim_ring)

# Só há destaque onde o clique esquerdo ou direito escolheria alguma coisa, e nunca sobre a interface.
func _can_aim() -> bool:
	if _pointer_at.x < 0.0 or broken or paused or background or not active or rotating or restart_pending or views.is_empty():
		return false
	if not travelling and _cfg("camera", "rotate_button", "right") == "left":
		return false
	return entity(hero_id).get("alive", false) and get_viewport().gui_get_hovered_control() == null

func _update_aim() -> void:
	if aim_ring == null:
		return
	if ground.size() > CROWDED:
		_aim_wait = (_aim_wait + 1) % AIM_CROWDED_FRAMES
		if _aim_wait != 0:
			return
	var found: Dictionary = aim_at(_pointer_at) if _can_aim() else {}
	var node: Node3D = null
	match found.get("kind", ""):
		"drop":
			node = ground[found["id"]]["node"]
		"creature":
			node = views[found["id"]]["node"]
		"npc":
			node = quest_layer.npcs[found["id"]]["node"]
	var next: Dictionary = {} if node == null else found
	if next.is_empty() != aimed.is_empty():
		Input.set_default_cursor_shape(Input.CURSOR_ARROW if next.is_empty() else Input.CURSOR_POINTING_HAND)
	aimed = next
	aim_ring.visible = node != null
	if node == null:
		return
	var lift := 0.06 - (DROP_LIFT if found["kind"] == "drop" else 0.0)
	aim_ring.position = node.position + Vector3(0, lift, 0)
	aim_ring.scale = Vector3.ONE * float(AIM_SIZES[found["kind"]])

func _process(delta: float) -> void:
	super(delta)
	_update_aim()

func _input(event: InputEvent) -> void:
	if event is InputEventMouse:
		_pointer_at = event.position
	super(event)

func _notification(what: int) -> void:   # o Godot chama também o de field.gd e o de main.gd
	if what == NOTIFICATION_WM_MOUSE_EXIT:
		_pointer_at = Vector2(-1, -1)

# --- Fabricação (LOTE060-B): a oficina pede; o Core decide ---

# O que a camada da conversa pede. A fabricação passa antes pelo acompanhamento: um pedido sem resposta por vez.
func _ordered(type: String, extra: Dictionary) -> void:
	if type != "craft":
		command(type, extra)
	elif craft.pending():
		craft.stats["blocked"] += 1
	elif command(type, extra):
		craft.begin(extra["recipe"], int(extra["request"]))

# Depois de cada envio, onde o comando está.
func _pump() -> void:
	super()
	craft.track(actions, predictor.unsent, sent_commands)

# A recusa e o sucesso têm a própria mensagem (a da resposta); aqui, só o que não teve resposta.
func _craft_changed() -> void:
	if craft.status == "unsent":
		_note("Fabricação: pedido não enviado; nada mudou")
	elif craft.status == "unknown":
		_note("Fabricação sem confirmação do Core: nada será reenviado")

# --- Viagem até um ponto (LOTE055-B): a camada pede; o Core decide ---

func tick() -> bool:
	if travelling and travel != null:
		travel.flush()
		approach.step()   # LOTE061: antes de enviar o tick, para a conversa ir nele
	return super()

# Perda de foco ou host incerto: o que se clicou e ainda não saiu não vale mais. Não se pede `stop`: a viagem é do Core.
func stop_movement() -> void:
	super()
	craft.track(actions, predictor.unsent, sent_commands)   # LOTE060-B: o que estava na fila foi descartado com ela
	if travel != null:
		travel.supersede()
	approach.interrupted()   # LOTE061: só a viagem já confirmada guarda a intenção

# Resposta perdida ou host fora: nada é reenviado, e a intenção de conversar não sobrevive (LOTE061).
func _on_outcome(outcome: Dictionary) -> void:
	super(outcome)
	craft.lost(outcome["kind"], str(outcome.get("tag", "")))
	if outcome["kind"] in ["dropped", "unavailable"]:
		approach.drop()

# A prioridade do clique: janelas e modais já ficaram com ele; drops antes (_loot_input); depois o alvo de aim_at (LOTE061:
# personagem ou criatura, o mais próximo do cursor) e, sem alvo, o chão.
func _pick(screen: Vector2) -> void:
	var found := aim_at(screen)
	match found.get("kind", ""):
		"creature":
			command("target", {"target": found["id"]})   # escolher não ataca nem interrompe a viagem (NAV-03)
		"npc":
			_click_npc(found["id"])
		_:
			if travelling:
				travel.click(screen)   # o chão; sobre a interface, travel_layer.gd conta e não pede nada

# LOTE061: ao alcance, o clique abre a conversa com aquele personagem; longe, vai até o alcance e então a abre
# (npc_approach.gd). Sem viagem (até o 0.15.0), longe só avisa.
func _click_npc(id: String) -> void:
	if broken or paused or background or restart_pending or not entity(hero_id).get("alive", false):
		return
	var talk: Variant = quest_layer.lore.get("talk")
	if talk is Dictionary and talk["npc"] == id:
		return   # já é a conversa aberta: clicar de novo não a recomeça
	if not quest_layer.is_near(id):
		if travelling and bool(_cfg("movement", "click_to_move", true)):
			approach.start(id)
		else:
			travel.near_hint(quest_layer.npcs[id]["spec"]["name"])
		return
	approach.drop()
	if travelling:   # D61-01: a viagem em curso é interrompida antes de falar; a suspensa por um save continua esperando
		if travel.held():
			travel.supersede()
		elif travel._road() != null or travel.pending():
			command("cancel")
	quest_layer.talk_to(id)

func _refusal(sent: Dictionary, code: String) -> void:
	if travelling and sent.get("type") in travel.ORDERS:
		if not approach.refused(sent, code):   # LOTE061: com outro ponto a tentar, não há X nem mensagem
			travel.refused(sent, code)
	elif sent.get("type") == "craft":
		_note("Fabricação recusada: %s (%s)" % [CraftOrder.reason(code), code])
	else:
		super(sent, code)

# --- Ordens de ataque (LOTE-047-A) ---

# O primeiro ataque do personagem com o estilo pedido; sem ele, "".
func attack_of(style: String) -> String:
	for id in entity(hero_id).get("attacks", []):
		if profiles.get(id, {}).get("style") == style:
			return id
	return ""

func command(type: String, extra := {}) -> bool:
	asked[type] = int(asked.get(type, 0)) + 1   # LOTE-049-A-R1: as suítes conferem que um clique num painel não pediu outra coisa
	if combat and type == "attack" and not extra.has("attack"):
		extra = {"attack": attack_of("melee")}
	if travel != null and type in ["attack", "ability", "fetch", "cancel", "jump"]:
		travel.supersede()   # um destino clicado antes e ainda não enviado não passa à frente desta ordem
	var taken := super(type, extra)
	if taken and combat and (type == "attack" or type == "fetch" or (type == "ability" and _seems_ready(extra["ability"]))):
		latched = _held_input()
	return taken

# As teclas 1 a 7, e o clique no botão, pedem a habilidade; aceitar, aproximar e conjurar é com o Core.
func use_ability(id: String) -> bool:
	ability_stats["pressed"] += 1
	return command("ability", {"ability": id})

# Só decide se a tecla de movimento segurada cede a vez: um pedido que o Core deve recusar não interrompe a caminhada.
func _seems_ready(id: String) -> bool:
	if ability_bar == null or not gifts.has(id) or (gifts[id]["target"] == "enemy" and entity(hero_id)["target"] == null):
		return false
	return ability_bar.blocked(id, entity(hero_id), _now()).is_empty()

# O tick a desenhar agora, interpolado entre os estados confirmados.
func _now() -> float:
	return float(state["tick"]) + minf(since_reply * TICKS_PER_SECOND, MAX_AHEAD)

func _casting() -> bool:
	var fighter: Variant = entity(hero_id).get("fighter")
	return fighter is Dictionary and fighter["stage"] == "windup" and fighter.get("ability") != null

# Manual vence automático: qualquer tecla de movimento nova interrompe a ordem. As que já estavam seguradas voltam a valer
# quando a ordem termina.
func _heading() -> int:
	if latched != Vector2i.ZERO:
		var now := _held_input()
		if travel != null and travel.pending():
			# LOTE055-B: até o Core responder, as teclas já seguradas (ou soltas agora) não mudam nada: recusado o destino,
			# a caminhada manual segue; aceito, soltá-las não cancela a viagem.
			if now == latched or now == Vector2i.ZERO:
				return predictor.intent
		elif now == latched and (predictor.driven_or_pending(actions) or _casting()):
			return Prediction.STOPPED
		latched = Vector2i.ZERO
	return super()

# --- Itens (LOTE-048-A) ---

func _toggle_panel() -> void:
	inventory_panel.visible = not inventory_panel.visible
	if inventory_panel.visible:
		inventory_panel.refresh(entity(hero_id), _now())

# F, G e C continuam valendo, agora por instância: o primeiro equipamento que cabe num lugar livre, tirar a arma, o primeiro consumível.
func _item_key(key: Key) -> bool:
	var held_items: Array = entity(hero_id)["inventory"]["items"]
	if key == KEY_G:
		for item in held_items:
			if item["slot"] != null and goods[item["item"]]["category"] == "weapon":
				return command("unequip", {"slot": item["slot"]})
		return command("unequip", {"slot": "weapon"})   # nada ali: quem diz é o Core
	for item in held_items:
		var type: Dictionary = goods[item["item"]]
		if item["slot"] != null:
			continue
		if key == KEY_C and type["category"] == "consumable":
			return command("use", {"uid": item["uid"]})
		if key == KEY_F and type["fits"] != null and int(type["level"]) <= int(entity(hero_id)["level"]):
			for place in places:
				if place["accepts"] == type["fits"] and not held_items.any(func(i): return i["slot"] == place["id"]):
					return command("equip", {"uid": item["uid"], "slot": place["id"]})
	_note("nada para %s" % ("consumir" if key == KEY_C else "equipar"))
	return false

func _install_items(catalog: Dictionary) -> void:
	places = catalog["slots"]
	for key in bars:   # os nomes dos itens alargam a coluna do HUD; as barras ficam do mesmo tamanho
		bars[key]["bar"].size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
	for entry in catalog["entries"]:
		goods[entry["id"]] = entry
	if ability_bar.has_method("also"):
		ability_bar.also(catalog["entries"])
	inventory_panel = panel_script.new()
	item_looks = _read_json(ProjectSettings.globalize_path("res://item-looks.json"))
	if "rarities" in inventory_panel:   # um painel substituto pode ignorar a raridade
		inventory_panel.rarities = item_looks.get("rarities", {})
	inventory_panel.setup(catalog, item_looks.get("icons", {}))
	inventory_panel.ordered.connect(func(type: String, extra: Dictionary) -> void: command(type, extra))
	inventory_panel.closed.connect(func() -> void: inventory_panel.visible = false)
	inventory_panel.visible = false
	if inventory_panel is UiWindows.UiWindow:
		inventory_panel.placement = hud.inventory_spot
		inventory_panel.room = hud.inventory_room
		windows.add("inventory", inventory_panel)
		return
	var layer := CanvasLayer.new()   # um painel substituto que não é janela: fixo no canto, como antes do LOTE054
	add_child(layer)
	layer.add_child(inventory_panel)
	inventory_panel.set_anchors_and_offsets_preset(Control.PRESET_TOP_RIGHT, Control.PRESET_MODE_MINSIZE, 10)
	inventory_panel.grow_horizontal = Control.GROW_DIRECTION_BEGIN

func _item_event(event: Dictionary) -> void:
	var kind: String = event["type"].trim_prefix("item")
	item_stats[kind] += 1
	var name_of: String = goods[event["item"]]["name"]
	var text: String = {"equipped": "equipou %s", "unequipped": "guardou %s", "used": "usou %s", "moved": "moveu %s", "merged": "juntou %s", "divided": "dividiu %s"}[kind] % name_of
	if kind == "used":
		var view: Dictionary = views[event["entity"]]
		fx.play(goods[event["item"]]["visual"], view["node"].position, view["node"].position, 0.0, true)
	if kind in ["equipped", "unequipped", "used"]:
		_note("%s %s" % [event["entity"], text])
	if event["entity"] == hero_id:
		inventory_panel.say(text.left(1).to_upper() + text.substr(1), true)

# A habilidade ou o item de onde vem um efeito.
func _source(id: String) -> Dictionary:
	return gifts[id] if gifts.has(id) else goods[id]

func _gear_names(hero: Dictionary) -> Array[String]:
	if not stocked:
		return super(hero)
	var gear: Array[String] = []
	for item in hero["inventory"]["items"]:
		if item["slot"] != null:
			gear.append(goods[item["item"]]["name"])
	return gear

# --- Recompensas no chão (LOTE-048-B) ---

# Nome, cor e quantidade de um drop. Só apresentação.
func _drop_text(drop: Dictionary) -> String:
	if drop["item"] == null:
		return "%d de Ouro" % int(drop["quantity"])
	var name_of: String = goods[drop["item"]]["name"] if goods.has(drop["item"]) else str(drop["item"])
	return name_of if int(drop["quantity"]) == 1 else "%s ×%d" % [name_of, int(drop["quantity"])]

func _drop_color(drop: Dictionary) -> Color:
	var rgb: Array = item_looks.get("gold", {}).get("color", [1.0, 0.82, 0.2])
	if drop["item"] != null:
		var visual: String = goods[drop["item"]]["visual"] if goods.has(drop["item"]) else ""
		var rarity: String = item_looks.get("icons", {}).get(visual, {}).get("rarity", "common")
		rgb = item_looks.get("rarities", {}).get(rarity, {}).get("color", [0.85, 0.85, 0.85])
	return Color(rgb[0], rgb[1], rgb[2])

func _drop_mesh(item: Variant) -> Mesh:
	var shape := "coin" if item == null else "box"
	if not _shapes.has(shape):
		if shape == "coin":
			var coin := CylinderMesh.new()
			coin.top_radius = 0.16
			coin.bottom_radius = 0.16
			coin.height = 0.07
			_shapes[shape] = coin
		else:
			var box := BoxMesh.new()
			box.size = Vector3(0.22, 0.22, 0.22)
			_shapes[shape] = box
	return _shapes[shape]

func _drop_paint(color: Color) -> StandardMaterial3D:
	if not _paints.has(color):
		var paint := _material(color)
		paint.emission_enabled = true
		paint.emission = color * 0.35
		_paints[color] = paint
	return _paints[color]

func _spot(drop: Dictionary) -> Vector3:
	return Vector3(float(drop["x"]) / Prediction.UNIT, float(drop["z"]) / Prediction.UNIT + DROP_LIFT, float(drop["y"]) / Prediction.UNIT)

func _make_drop(drop: Dictionary) -> Dictionary:
	var node := Node3D.new()
	var body := MeshInstance3D.new()
	body.mesh = _drop_mesh(drop["item"])
	if drop["item"] != null:
		body.rotation.y = PI / 4.0
	body.material_override = _drop_paint(_drop_color(drop))
	node.add_child(body)
	var label := Label3D.new()
	label.text = _drop_text(drop)
	label.modulate = _drop_color(drop)
	label.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	label.no_depth_test = true
	label.fixed_size = true
	label.pixel_size = 0.0011
	label.font_size = 26
	label.outline_size = 8
	label.position = Vector3(0, 0.42, 0)
	label.add_to_group(WorldText.GROUP)
	node.add_child(label)
	node.position = _spot(drop)
	add_child(node)
	return {"node": node, "label": label, "drop": drop}

# O desenho segue a lista do estado: o que sumiu dela sai da tela (coletado, expirado ou trocado por um save).
func _draw_drops() -> void:
	var there := {}
	for drop in state.get("drops", []):
		var id: String = drop["id"]
		there[id] = true
		if ground.has(id) and ground[id]["drop"] != drop:
			var old: Dictionary = ground[id]["drop"]
			if old["item"] == drop["item"] and old["x"] == drop["x"] and old["y"] == drop["y"]:   # pilha juntada: só o nome muda
				ground[id]["drop"] = drop
				ground[id]["label"].text = _drop_text(drop)
			else:   # outro save pode reusar o número
				ground[id]["node"].queue_free()
				ground.erase(id)
		if not ground.has(id):
			ground[id] = _make_drop(drop)
	for id in ground.keys():
		if not there.has(id):
			ground[id]["node"].queue_free()
			ground.erase(id)
	_stack_labels()

# Nomes de drops próximos ficam um acima do outro; o mais perto da câmera fica embaixo.
func _stack_labels() -> void:
	var here := camera.position
	var order := []   # [distância, id]
	for id in ground:
		order.append([here.distance_squared_to(ground[id]["node"].position), id])
	order.sort_custom(func(a, b) -> bool: return a[0] < b[0])
	var placed := []   # [posição, andar]
	for index in order.size():
		var id: String = order[index][1]
		ground[id]["label"].visible = index < NAMED_LIMIT
		if index >= NAMED_LIMIT:
			continue
		var at: Vector3 = ground[id]["node"].position
		var level := 0
		for other in placed:
			if Vector2(other[0].x - at.x, other[0].z - at.z).length() < NAME_CROWD:
				level = maxi(level, other[1] + 1)
		ground[id]["label"].offset = Vector2(0, NAME_STEP * level)
		ground[id]["label"].visible = level < NAME_STACK   # um monte no mesmo ponto não vira uma coluna que sai da tela
		placed.append([at, level])

func _drop_at(screen: Vector2) -> String:
	var best := ""
	var nearest := PICK_PIXELS
	for id in ground:
		var at: Vector3 = ground[id]["node"].position
		if camera.is_position_behind(at):
			continue
		var gap := screen.distance_to(camera.unproject_position(at))
		if gap < nearest:
			nearest = gap
			best = id
	return best

# Z, V e o clique sobre um drop: só pedidos; quem coleta (ou recusa) é o Core.
func _loot_input(event: InputEvent) -> bool:
	if event is InputEventKey and event.pressed and not event.echo:
		if event.keycode == pickup_key:
			command("collect-nearby")
			return true
		if event.keycode == auto_key:
			command("auto-pickup", {"enabled": not bool(entity(hero_id).get("autoCollect", false))})
			return true
	if event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT and _cfg("camera", "rotate_button", "right") != "left":
		var id := "" if travel._over_hud(event.position) else _drop_at(event.position)   # LOTE061: nada através da interface
		if not id.is_empty():
			command("fetch" if roaming else "collect", {"drop": id})   # no 0.10.0 o Core leva o personagem até lá
			return true
	return false

func _loot_event(event: Dictionary) -> void:
	var kind: String = event["type"]
	loot_stats[kind] += 1
	if kind == "released":   # LOTE-048-B-R1: a ida até um item acabou sem coleta
		if event["entity"] == hero_id:
			var why := "Coleta interrompida: %s" % RELEASE_NAMES.get(event["reason"], event["reason"])
			_note(why, "loot")
			inventory_panel.say(why, false)
		return
	var what := _drop_text({"item": event.get("item"), "quantity": event["quantity"]})
	if kind == "dropped":
		_born[event["drop"]] = event
		_note("%s deixou %s" % [event["entity"], what], "loot")
	elif kind == "expired":
		_note("%s sumiu do chão" % what, "loot")
	elif kind == "withheld":
		_note("chão cheio e inventário sem espaço: %s de %s não pôde cair" % [what, event["entity"]], "loot")
		inventory_panel.say("Chão cheio: %s não pôde cair" % what, false)
	else:
		_animate_pickup(event)
		if event["entity"] == hero_id:
			_note("%s coletou %s" % [event["entity"], what], "loot")
			inventory_panel.say("Coletou " + what, true)

# Só desenho: o item voa de onde estava até quem coletou. Se nasceu e foi coletado no mesmo estado, aparece um instante antes.
func _animate_pickup(event: Dictionary) -> void:
	var view: Variant = views.get(event["entity"])
	if view == null or loot_fx == null:
		return
	var id: String = event["drop"]
	var from: Vector3
	if ground.has(id):
		from = ground[id]["node"].position
	elif _born.has(id):
		from = _spot(_born[id])
	else:
		return
	var color := _drop_color(event)
	loot_fx.fly(_drop_mesh(event.get("item")), _drop_paint(color), from, view["node"], _born.has(id))
	if event["entity"] == hero_id:
		loot_fx.say("+ " + _drop_text({"item": event.get("item"), "quantity": event["quantity"]}), color, view["node"])

func _apply(events: Array) -> void:
	_born.clear()
	if loot_fx != null:
		loot_fx.begin()
	super(events)
	if looted:
		_draw_drops()
		for id in _born:
			if ground.has(id) and loot_fx != null:
				loot_fx.pop(ground[id]["node"])
	_born.clear()

# LOTE054: quem fica com uma tecla antes do jogo. Só as que descem: soltar sempre chega ao movimento, para nada ficar preso.
func _interface_key(event: InputEventKey) -> bool:
	if windows.typing():
		return true
	if restart_pending:   # a confirmação vale sozinha: o resto espera a resposta
		if not event.echo and event.keycode in [KEY_R, KEY_ENTER, KEY_KP_ENTER]:
			_do_restart()
		elif not event.echo and event.keycode == KEY_ESCAPE:
			_cancel_restart()
		return true
	if event.keycode != KEY_ESCAPE or event.echo or broken or paused or views.is_empty():
		return false
	if quest_layer != null and quest_layer.journal.visible and quest_layer.journal_stamp > windows.front_stamp():
		return false      # o diário, fora do gerenciador, foi aberto por último: quest_layer.gd o fecha
	return windows.close_front()

# As teclas e o giro da câmera em curso param quando algo toma a entrada; o resto do estado do cliente não muda.
func _release_input() -> void:
	held.clear()
	tap_pending = false
	rotating = false

func _unhandled_input(event: InputEvent) -> void:
	if background or paused:
		return
	if event is InputEventKey and event.pressed and _interface_key(event):
		return
	if hud != null and event is InputEventKey and event.pressed and not event.echo and hud.handle_key(event):
		return   # F1 e F3 (LOTE062): só interface; valem também com o Core indisponível
	if travelling and not broken and not paused and not views.is_empty() and _travel_input(event):
		return
	if vital and event is InputEventKey and event.pressed and not event.echo and not broken:
		if event.keycode == KEY_R:
			_ask_restart()
			return
		if event.keycode == continue_key:
			continue_autosave()
			return
	if questing and quest_layer != null and not broken and not paused and not views.is_empty() and quest_layer.handle_key(event):
		return
	# LOTE057: depois da conversa, porque na loja esta tecla é "quantidade máxima".
	if travelling and not broken and not paused and not views.is_empty() and event is InputEventKey and event.pressed and not event.echo \
			and event.keycode == region_map_key:
		region_map.toggle()
		return
	if looted and inventory_panel != null and not broken and not paused and not views.is_empty() and _loot_input(event):
		return
	if stocked and inventory_panel != null and event is InputEventKey and event.pressed and not event.echo and not broken and not paused:
		if event.keycode == inventory_key or (event.keycode == KEY_ESCAPE and inventory_panel.visible):
			_toggle_panel()
			return
		if event.keycode in [KEY_F, KEY_G, KEY_C]:
			_item_key(event.keycode)
			return
	if combat and event is InputEventKey and event.pressed and not event.echo and not broken and not views.is_empty() and not paused:
		if event.keycode == ranged_key:
			command("attack", {"attack": attack_of("ranged")})
			return
		if event.keycode == cancel_key:
			command("cancel")
			return
		if gifted and event.keycode >= KEY_1 and event.keycode <= KEY_9:
			var index: int = event.keycode - KEY_1
			if index < gifts.size() and index < BAR_KEYS:
				use_ability(gifts.keys()[index])
			return
	super(event)

func _travel_input(event: InputEvent) -> bool:
	if event is InputEventKey and event.pressed and not event.echo:
		if MOVES.has(event.keycode):   # uma tecla de movimento nova vence o destino ainda sem resposta; segue para o movimento
			travel.supersede()
			if travel.pending():
				latched = Vector2i.ZERO
		elif event.keycode == resume_key:
			travel.resume()
			return true
		elif event.keycode == map_key:
			minimap.toggle()
			return true
	# Com a câmera no botão esquerdo, o direito é o de escolher e andar (ainda não há clique curto x arraste: NAV-12).
	if event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_RIGHT and _cfg("camera", "rotate_button", "right") == "left":
		var id := "" if travel._over_hud(event.position) else _drop_at(event.position)
		if id.is_empty():
			_pick(event.position)
		else:
			command("fetch", {"drop": id})
		return true
	return false

func _on_reply(tag: String, reply: Dictionary, late: bool) -> void:
	_asking = tag
	if hud != null and reply["ok"]:
		hud.resolved(tag)
	craft.answered(tag, reply, late, hero_id)   # LOTE060-B: antes de o estado novo redesenhar a oficina
	if tag != "advance" and reply["ok"] and reply.has("state"):
		craft.replaced(tag)
	if tag != "advance" and travel != null and reply["ok"] and reply.has("state"):
		travel.reset()   # carregar, reiniciar ou reconectar: o marcador e os pedidos eram da sessão anterior
		approach.drop()
	if tag != "advance" and loot_fx != null and reply["ok"] and reply.has("state"):
		loot_fx.clear()   # carregar, reiniciar ou reconectar: nada do que voava pertence à sessão nova
	if combat and reply["ok"] and reply.has("state"):
		since_reply = 0.0
		for profile in reply["state"].get("attacks", []):
			profiles[profile["id"]] = profile
		if gifted and gifts.is_empty() and reply["state"].has("abilities"):
			_install_abilities(reply["state"]["abilities"])
		if stocked and goods.is_empty() and reply["state"].has("items"):
			_install_items(reply["state"]["items"])
		if looted and reply["state"].has("loot"):
			loot_rules = reply["state"]["loot"]
		predictor.goal = _order_goal(reply["state"])
		if tag != "advance":
			latched = Vector2i.ZERO
			for view in views.values():
				view.erase("swing_u")
				view.erase("cast_u")
	super(tag, reply, late)
	if travelling and travel != null and reply["ok"] and reply.has("state") and not views.is_empty():
		travel.apply()
	if looted and reply["ok"] and reply.has("state"):
		_watch_auto(tag)
		_watch_ground(tag)
	# LOTE-048-B-R1/R2: sem o save mais novo para converter, o F7 tenta o da versão anterior, um de cada vez.
	if questing and reply["ok"] and reply.has("state") and reply["state"].has("lore"):
		_show_lore(reply["state"]["lore"])
	if vital and reply["ok"] and reply.has("state"):
		_watch_vitality(reply)
	if questing and quest_layer != null and reply["ok"] and reply.has("state") and not views.is_empty():
		quest_layer.update_guidance(entity(hero_id), ground.size(), revival_left(entity(hero_id)))
	if vital and reply["ok"] and reply.has("state"):
		_check_autosave(tag, reply)
	if travelling and minimap != null and reply["ok"] and reply.has("state") and reply["state"].has("terrain") and not views.is_empty():
		minimap.load_map()   # depois dos NPCs e dos pontos seguros deste estado
	if tag == "autosave":
		_autosave_pending = false
		if reply["ok"]:
			autosave_stats["saved"] += 1
			_autosave_dirty = false
			_note("Progresso salvo automaticamente (%s)" % _haven_name(entity(hero_id)))
	elif tag == "continue" and reply["ok"]:
		autosave_stats["continued"] += 1
		_autosave_dirty = false
		_note("Autosave carregado de \"%s\"" % autosave_slot)
	# LOTE058-B: o F7 diz de qual save saiu a cópia (o que o Core informa ter convertido).
	if bridge.version in ["0.17.0", "0.18.0"] and tag == "migrate" and reply["ok"] and reply.has("save"):
		_note("F7 converteu uma cópia do save \"%s\" para \"%s\"; o original continua lá" % [reply["save"].get("migratedFrom", legacy_slot), reply["save"]["slot"]])
	var older: String = {"long-travel": "long-travel-autosave", "travel": "travel-autosave","travel-autosave": "merchant", "merchant": "merchant-autosave","trainer": "trainer-autosave","trainer-autosave": "vitality", "vitality": "autosave", "quests": "world", "world": "drops", "drops": "loot", "loot": "items"}.get(legacy_slot, "")
	if roaming and tag == "migrate" and not reply["ok"] and last_error == "SAVE_NOT_FOUND" and older != "" and not options.has("legacy-slot"):
		legacy_slot = older
		_note("F7 tenta o save \"%s\"" % older)
		migrate()

# LOTE-050-A: a volta é um salto do Core para o ponto seguro. A previsão recomeça dali e a vista vai direto, sem deslizar
# do lugar da queda; a vida, a energia e a posição são as do estado que o Core mandou.
func _watch_vitality(reply: Dictionary) -> void:
	for haven in reply["state"].get("vitality", {}).get("havens", []):
		havens[haven["id"]] = haven
	for event in reply.get("events", []):
		if event["entity"] != hero_id:
			continue
		if event["type"] == "defeated":
			vitality_stats["defeats"] += 1
			_note("Você caiu. Volta em %d s no %s" % [ceili(float(state["vitality"]["delay"]) / 30.0), _haven_name(entity(hero_id))], "combat")
		elif event["type"] == "revived":
			vitality_stats["returns"] += 1
			_note("Você voltou ao %s com %d de vida" % [havens.get(event["haven"], {}).get("name", event["haven"]), int(event["health"])], "combat")
			actions.clear()
			predictor.reset(entity(hero_id), int(state["tick"]), state["world"])
			before = predictor.position()
			error = Vector3.ZERO
			var view: Variant = views.get(hero_id)
			if view != null:
				view["node"].position = before
				view["model_last"] = null
				vitality_stats["snapped"] += 1

# Ticks até a volta marcada pelo Core; -1 de pé (ou sem vitalidade).
func revival_left(hero: Dictionary) -> int:
	var vitals: Variant = hero.get("vitals")
	if hero.get("alive", true) or not vitals is Dictionary or int(vitals["revive"]) == 0:
		return -1
	return maxi(0, int(vitals["revive"]) - int(state["tick"]))

func _build_confirm_restart() -> void:
	_confirm_restart = UiWindows.UiWindow.new()
	_confirm_restart.name = "ConfirmRestart"
	_confirm_restart.title_label.text = "Reiniciar a sessão"
	_confirm_restart.close_requested.connect(_cancel_restart)
	var box := _confirm_restart.body
	var label := Label.new()
	label.text = "Reiniciar a sessão do início?\nPressione R novamente (ou Enter) para confirmar · Esc cancela."
	label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	label.custom_minimum_size = Vector2(340, 0)
	box.add_child(label)
	var row := HBoxContainer.new()
	box.add_child(row)
	var yes := Button.new()
	yes.text = "Confirmar (R)"
	yes.focus_mode = Control.FOCUS_NONE
	yes.pressed.connect(_do_restart)
	row.add_child(yes)
	var no := Button.new()
	no.text = "Cancelar (Esc)"
	no.focus_mode = Control.FOCUS_NONE
	no.pressed.connect(_cancel_restart)
	row.add_child(no)
	_confirm_restart.visible = false
	windows.add("restart", _confirm_restart, true)

func _ask_restart() -> void:
	restart_pending = true
	autosave_stats["confirm_shown"] += 1
	_release_input()
	if _confirm_restart != null:
		_confirm_restart.visible = true

func _cancel_restart() -> void:
	restart_pending = false
	autosave_stats["confirm_cancelled"] += 1
	if _confirm_restart != null:
		_confirm_restart.visible = false

func _do_restart() -> void:
	restart_pending = false
	if _confirm_restart != null:
		_confirm_restart.visible = false
	_forget_notes()
	send({"op": "restart"}, "restart")

func _forget_notes() -> void:
	super()
	if hud != null:
		hud.clear_history()

func continue_autosave() -> bool:
	return send({"op": "load", "slot": autosave_slot}, "continue", bridge.timeout_ms * 4)

func _at_unlocked_haven(hero: Dictionary) -> bool:
	if hero.is_empty() or not hero.get("alive", false):
		return false
	var vitals: Variant = hero.get("vitals")
	if not (vitals is Dictionary):
		return false
	for id in vitals.get("havens", []):
		if not havens.has(id):
			continue
		var haven: Dictionary = havens[id]
		var d := Vector2(float(haven["x"]) - float(hero["x"]), float(haven["y"]) - float(hero["y"])).length()
		if d <= HAVEN_RADIUS:
			return true
	return false

func _check_autosave(tag: String, reply: Dictionary) -> void:
	if tag in ["autosave", "save", "load", "recover", "migrate", "continue", "restart"]:
		if tag == "restart":
			_autosave_dirty = false
			_was_at_haven = false
		return
	var hero := entity(hero_id)
	if hero.is_empty() or not hero.get("alive", false):
		return
	for event in reply.get("events", []):
		if event.get("entity") == hero_id and event["type"] in ["collected", "questaccepted", "questprogressed", "questdelivered", "questrewarded", "questabandoned", "abilitylearned", "itembought", "itemsold", "itemcrafted"]:
			_autosave_dirty = true
	var revived := false
	for event in reply.get("events", []):
		if event.get("entity") == hero_id and event["type"] == "revived":
			revived = true
			break
	var at_haven := _at_unlocked_haven(hero)
	var entered_haven := at_haven and not _was_at_haven
	_was_at_haven = at_haven
	if (revived or (at_haven and _autosave_dirty and (entered_haven or tag == "advance"))) and not _autosave_pending and bridge.idle():
		_autosave_pending = true
		send({"op": "save", "slot": autosave_slot, "replace": true}, "autosave", bridge.timeout_ms * 4)

# O ponto desbloqueado mais próximo do corpo, como o Core escolhe (empate pelo id); só para o aviso.
func _haven_name(hero: Dictionary) -> String:
	var best := ""
	var gap := INF
	var vitals: Variant = hero.get("vitals")
	if not vitals is Dictionary:
		return "ponto seguro"
	for haven in havens.values():
		if not haven["id"] in vitals["havens"]:
			continue
		var d := Vector2(float(haven["x"]) - float(hero["x"]), float(haven["y"]) - float(hero["y"])).length_squared()
		if d < gap or (d == gap and String(haven["id"]) < best):
			best = haven["id"]
			gap = d
	return havens.get(best, {}).get("name", "ponto seguro")

# LOTE-049-A: a camada nasce com o primeiro estado que traz os NPCs e é atualizada a cada estado.
func _show_lore(lore: Dictionary) -> void:
	if quest_layer == null:
		if not lore.has("npcs"):
			return
		quest_layer = QuestLayer.new()
		quest_layer.windows = windows
		quest_layer.hud = hud
		add_child(quest_layer)
		var looks := _read_json(str(options.get("npc-looks", ProjectSettings.globalize_path("res://npc-looks.json"))))
		quest_layer.craft = craft
		quest_layer.setup(model_script, looks)
		quest_layer.ordered.connect(_ordered)
	quest_layer.training = state.get("trainer", {})   # LOTE052: as ofertas e as recusas são do Core
	quest_layer.crafting = state.get("crafting", {})   # LOTE060-B: receitas, materiais, reservas e o número do próximo pedido
	quest_layer.commerce = state.get("merchant", {})   # LOTE053: preços, máximo, recusas e o número do próximo pedido também
	quest_layer.gold = int(entity(hero_id).get("gold", 0))
	quest_layer.ability_names = gifts
	quest_layer.item_names = goods
	quest_layer.avoid = ability_bar   # LOTE-049-A-R1: o aviso e a conversa ficam acima da barra, sem cobri-la
	var hero: Variant = views.get(hero_id)
	quest_layer.show_lore(lore, hero["node"].position if hero != null else Vector3.ZERO)

func _quest_event(event: Dictionary) -> void:
	if quest_layer == null:
		return
	if event.get("entity") == hero_id and event["type"] in ["questaccepted", "questprogressed", "questdelivered", "questrewarded", "questabandoned", "abilitylearned", "itembought", "itemsold", "itemcrafted"]:
		_autosave_dirty = true
	var text: String = quest_layer.on_event(event)
	if text != "" and event["entity"] == hero_id:
		_note(text)
		if inventory_panel != null:
			inventory_panel.say(text, event["type"] != "rewardwithheld")

# LOTE-048-B-R2: os avisos do chão persistente, só quando a situação muda.
func _watch_ground(tag: String) -> void:
	var lying: Dictionary = state.get("ground", {})
	if lying.is_empty():
		return
	var near: bool = int(lying["total"]) >= NEAR_FULL * int(lying["capacity"])
	var held := int(lying["held"])
	if near and not _near_full:
		_ground_notice("O chão está quase cheio (%d de %d): colete para os ressurgimentos não pararem" % [int(lying["total"]), int(lying["capacity"])], false)
	if held > 0 and _held_back == 0:
		_ground_notice("Ressurgimento suspenso: falta espaço no chão. Nada foi perdido; colete itens para retomar", false)
	elif held == 0 and _held_back > 0 and tag == "advance":
		_ground_notice("Ressurgimento retomado", true)
	_near_full = near
	_held_back = held

func _ground_notice(text: String, good: bool) -> void:
	_note(text)
	inventory_panel.say(text, good)

# A opção é do Core; a tela só avisa quando ela muda durante o jogo (V ou a caixa do inventário).
func _watch_auto(tag: String) -> void:
	var on := bool(entity(hero_id).get("autoCollect", false))
	if tag == "advance" and _auto_seen != null and on != _auto_seen:
		var text := "Coleta automática %s" % ("ATIVADA" if on else "DESATIVADA")
		_note(text)
		inventory_panel.say(text, true)
	_auto_seen = on

func _install_abilities(list: Array) -> void:
	for entry in list:
		gifts[entry["id"]] = entry
	var looks := _read_json(str(options.get("ability-looks", ProjectSettings.globalize_path("res://ability-looks.json"))))
	gestures = looks.get("animations", {})
	fx = fx_script.new()
	fx.build(self, looks.get("visuals", {}))
	var layer := CanvasLayer.new()
	add_child(layer)
	ability_bar = bar_script.new()
	ability_bar.setup(list.slice(0, BAR_KEYS))
	ability_bar.chosen.connect(use_ability)
	layer.add_child(ability_bar)
	ability_bar.set_anchors_and_offsets_preset(Control.PRESET_CENTER_BOTTOM, Control.PRESET_MODE_MINSIZE)
	ability_bar.grow_horizontal = Control.GROW_DIRECTION_BOTH
	ability_bar.grow_vertical = Control.GROW_DIRECTION_BEGIN
	ability_bar.offset_left = 0.0   # sem largura fixa: a barra acompanha os botões, que mudam com a tela (LOTE062)
	ability_bar.offset_right = 0.0
	ability_bar.offset_top = -HudLayout.EDGE
	ability_bar.offset_bottom = -HudLayout.EDGE

# Onde a aproximação do Core deve parar: só para a previsão não passar do ponto.
func _order_goal(snapshot: Dictionary) -> Dictionary:
	for e in snapshot["entities"]:   # LOTE-048-B-R1: indo até um drop, a previsão para no alcance de coleta
		if e["id"] != hero_id or not (e.get("fighter") is Dictionary) or e["fighter"].get("fetch") == null:
			continue
		for drop in snapshot.get("drops", []):
			if drop["id"] == e["fighter"]["fetch"]["drop"]:
				return {"x": int(drop["x"]), "y": int(drop["y"]), "z": int(drop["z"]), "close": int(loot_rules.get("range", 0))}
	for e in snapshot["entities"]:
		if e["kind"] != "character" or e["fighter"]["order"] == null:
			continue
		var order: Dictionary = e["fighter"]["order"]
		if order["target"] == e["id"]:
			continue   # uma habilidade em si: não anda
		# Uma área autocentrada explicitamente configurada pode ter alvo e continuar centrada no personagem. Nesse caso o Core
		# aproxima pelo raio, não pelo alcance-base zero da habilidade autocentrada.
		var reach: int
		if order.get("ability") != null:
			var entry: Dictionary = gifts[order["ability"]]
			reach = int(entry["radius"] if entry.get("approachSelectedTarget", false) else entry["range"])
		else:
			reach = int(profiles[order["attack"]]["range"])
		for prey in snapshot["entities"]:
			if prey["id"] == e["fighter"]["order"]["target"]:
				@warning_ignore("integer_division")
				return {"x": int(prey["x"]), "y": int(prey["y"]), "z": int(prey["z"]), "close": reach - mini(reach / 3, ORDER_SLACK)}
	return {}

# A fase do ataque a desenhar agora (-1 = nenhuma), a partir do estágio autoritativo.
func _swing(view: Dictionary, e: Dictionary, delta: float) -> float:
	var u: float = view.get("swing_u", -1.0)
	var fighter: Dictionary = e["fighter"]
	if e["alive"] and fighter["stage"] != "none":
		var profile: Dictionary = profiles[fighter["attack"]] if fighter.get("ability") == null else _gesture(gifts[fighter["ability"]])
		var span := maxf(float(profile[fighter["stage"]]), 1.0)
		var now := _now()
		var part := clampf(1.0 - (float(fighter["until"]) - now) / span, 0.0, 1.0)
		view["swing_style"] = profile["style"]
		view.erase("cast_u")
		if fighter["stage"] == "windup":
			u = 0.0 if u < 0.0 or u > STRIKE_U else u
			u = move_toward(u, STRIKE_U * minf(part, 0.98), delta * 6.0)   # o gesto do impacto espera o impacto
		else:
			u = maxf(maxf(u, STRIKE_U), lerpf(STRIKE_U, 1.0, part))
	elif u >= STRIKE_U:
		u += delta * SETTLE_RATE
	elif u >= 0.0:
		u = -1.0 if u - delta * RELEASE_RATE <= 0.0 else u - delta * RELEASE_RATE
	view["swing_u"] = -1.0 if u >= 1.0 and fighter["stage"] == "none" else u
	if view.has("cast_u"):
		view["cast_u"] += delta / CAST_SECONDS
		if view["cast_u"] < 1.0:
			return view["cast_u"]
		view.erase("cast_u")
	return view["swing_u"]

# Uma habilidade no formato que o gesto do ataque usa.
func _gesture(entry: Dictionary) -> Dictionary:
	return {"windup": entry["cast"], "recovery": entry["recovery"], "style": gestures.get(entry["animation"], "cast")}

# Eventos das habilidades (LOTE-047-B): o desenho do impacto sai no quadro em que o Core o informou, nunca antes.
func _ability_event(event: Dictionary) -> void:
	var entry: Dictionary = _source(event["ability"])
	match event["type"]:
		"invoked":
			ability_stats[event["stage"]] += 1
			var view: Dictionary = views[event["entity"]]
			if event["stage"] in ["impact", "miss"]:
				if int(entry["cast"]) > 0:
					ability_stats["late_max"] = maxf(ability_stats["late_max"], STRIKE_U - view.get("swing_u", 0.0))
				view["swing_u"] = STRIKE_U
				view["swing_style"] = _gesture(entry)["style"]
				fx.play(entry["visual"], view["node"].position, views[event["target"]]["node"].position,
					float(entry["radius"]) / Prediction.UNIT, event["stage"] == "impact")
			if event["stage"] == "impact":
				_note("%s usa %s" % [event["entity"], entry["name"]], "combat")
			elif event["stage"] == "miss":
				_note("%s falhou (%s): sem custo" % [entry["name"], FAIL_NAMES.get(event["reason"], event["reason"])], "combat")
			elif event["stage"] == "cancelled":
				_note("%s interrompida: sem custo" % entry["name"], "combat")
		"affected":
			ability_stats["affected"] += 1
			_float(event["target"], entry["name"] + (" ×%d" % int(event["stacks"]) if int(event["stacks"]) > 1 else ""), Color(0.85, 0.8, 1.0))
		"faded":
			ability_stats["faded"] += 1
			_note("%s: acaba %s" % [event["entity"], entry["name"]], "combat")

# O que acompanha o estado a cada quadro: barra, brilho da conjuração e efeitos ativos.
func _draw_abilities() -> void:
	if ability_bar == null or state.is_empty():
		return
	var hero := entity(hero_id)
	if hero.is_empty():
		return
	if hud != null and "names" in ability_bar:   # LOTE062: nomes, não identificadores, nos efeitos
		ability_bar.names = {hero_id: "Você"}
		if hero["target"] != null:
			ability_bar.names[hero["target"]] = hud.display_name(hero["target"])
	ability_bar.refresh(hero, entity(hero["target"]) if hero["target"] != null else {}, _now())
	for e in state["entities"]:
		var view: Dictionary = views[e["id"]]
		var active := {}
		for effect in e["effects"]:
			active[effect["ability"]] = _source(effect["ability"])["visual"]
		fx.auras(view, active)
		var fighter: Dictionary = e["fighter"]
		if fighter["stage"] == "windup" and fighter["ability"] != null:
			fx.charge(view, gifts[fighter["ability"]]["visual"], clampf(view.get("swing_u", 0.0) / STRIKE_U, 0.0, 1.0))
		else:
			fx.charge(view, "", -1.0)

# Eventos do ciclo: rumo, traço do tiro, erro e fim da ordem. Só apresentação.
func _combat_event(event: Dictionary) -> void:
	var view: Dictionary = views[event["entity"]]
	if event["type"] == "disengaged":
		if event["entity"] == hero_id and END_NAMES.has(event["reason"]):
			_note(END_NAMES[event["reason"]], "combat")
		return
	combat_stats[event["stage"]] += 1
	if event["stage"] == "windup" and view.has("creature"):
		creature_stats["attack"] += 1
	if event["stage"] in ["impact", "miss"]:
		combat_stats["late_max"] = maxf(combat_stats["late_max"], STRIKE_U - view.get("swing_u", 0.0))
		view["swing_u"] = STRIKE_U
		if profiles[event["attack"]]["style"] == "ranged":
			_tracer(view, views[event["target"]], event["stage"] == "impact")
	if event["stage"] == "miss":
		_float(event["target"], "errou", Color.LIGHT_GRAY)
		_note("%s erra %s" % [event["entity"], event["target"]], "combat")

# O tiro é um traço que some: desenha um resultado já decidido, não é um projétil.
func _tracer(from: Dictionary, to: Dictionary, landed: bool) -> void:
	var start: Vector3 = _emitter(from)
	var end: Vector3 = to["node"].position + Vector3(0, 0.6, 0)
	if not landed:
		end += (end - start).normalized() * 1.5
	var length := start.distance_to(end)
	if length < 0.1:
		return
	var line := MeshInstance3D.new()
	var box := BoxMesh.new()
	box.size = Vector3(0.05, 0.05, length)
	line.mesh = box
	var material := _material(Color(1.0, 0.85, 0.4))
	material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	material.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	line.material_override = material
	add_child(line)
	line.look_at_from_position((start + end) / 2.0, end, Vector3.RIGHT if absf((end - start).normalized().y) > 0.99 else Vector3.UP)
	var tween := line.create_tween()
	tween.tween_property(material, "albedo_color:a", 0.0, TRACER_SECONDS)
	tween.tween_callback(line.queue_free)
	combat_stats["tracers"] += 1

# De onde sai o tiro (LOTE-048-C, BACKLOG-047A-RANGED-VISUAL-001): a ponta do cajado empunhado ou a mão que aponta, no
# quadro do impacto que o Core informou. Um modelo sem ponto de emissão (criaturas) mantém a origem provisória no tronco.
func _emitter(view: Dictionary) -> Vector3:
	var model: Variant = view.get("model")
	if model != null and model.has_method("emitter_point"):
		if model.grip == "staff":
			gear_stats["tracers_from_tip"] += 1
		else:
			gear_stats["tracers_from_hand"] += 1
		gear_stats["last"] = to_local(model.emitter_point())
		return gear_stats["last"]
	gear_stats["tracers_fallback"] += 1
	return view["node"].position + Vector3(0, 1.25, 0)

# Mantém o desenho dos equipamentos igual ao que o Core diz estar equipado: refaz só quando muda (equipar, trocar, retirar,
# reiniciar, carregar um save ou trocar de modelo). O modelo sem as pontas opcionais de humanoid.gd fica sem equipamentos.
func _dress_gear(view: Dictionary, model: Variant, e: Dictionary) -> void:
	if e.is_empty() or not model.has_method("attachment") or not stocked:
		return
	var worn: Dictionary = gear_script.worn(e, goods)
	var sig: String = gear_script.signature(worn)
	if view.get("gear") == null:
		view["gear"] = gear_script.new(gear_looks)
	elif view.get("gear_sig") == sig:
		return
	view["gear_sig"] = sig
	view["gear"].sync(model, worn)
	gear_stats["syncs"] += 1

# O painel do alvo segue o estado a cada quadro e some quando o alvo deixa de valer (derrotado, sumiu, outro estado carregado).
func _draw_target() -> void:
	if target_panel == null:
		return
	var hero := entity(hero_id)
	var marked: Dictionary = entity(hero["target"]) if not hero.is_empty() and hero.get("target") != null else {}   # sem ciclo de ataque (cenários antigos) não há alvo
	if marked.is_empty() or not views.has(marked["id"]):
		target_panel.clear()
		return
	var names := {}
	for id in gifts:
		names[id] = gifts[id]["name"]
	target_panel.refresh(marked, look_for(marked["id"], marked["kind"]), _now(), names)
	gear_stats["panel_updates"] += 1

# Com ciclo de ataque, o gesto já é do modelo: o deslocamento provisório (main.gd) só resta nos cenários anteriores.
func _lunge(from: String, to: String) -> void:
	if not combat:
		super(from, to)

func _update_hud() -> void:
	super()
	var me := entity(hero_id)
	if not me.is_empty():   # LOTE062: o jogador lê nomes; os identificadores ficam no painel técnico
		title.text = title.text.replace("%s — " % hero_id, "Herói — ")
		if me.get("target") != null and hud != null:
			info.text = info.text.replace("Alvo: %s" % me["target"], "Alvo: %s" % hud.display_name(me["target"]))
	if inventory_panel != null and inventory_panel.visible and not entity(hero_id).is_empty():
		inventory_panel.refresh(entity(hero_id), _now())
	if looted and not entity(hero_id).is_empty():
		_loot_hud(entity(hero_id))
	if travelling and travel != null and not entity(hero_id).is_empty():
		info.text += travel.hud_line()
	if vital and not entity(hero_id).is_empty():
		var left := revival_left(entity(hero_id))
		if left >= 0:   # caído: a volta é automática; o R continua reiniciando a sessão inteira
			title.text = title.text.replace("  (derrotado: R)", "  (derrotado: volta em %d s)" % ceili(left / 30.0))
			info.text += "\nDerrotado: volta em %d s no %s, com metade da vida" % [ceili(left / 30.0), _haven_name(entity(hero_id))]
			return
	var fighter: Variant = entity(hero_id).get("fighter")
	if fighter is Dictionary:
		if fighter["stage"] != "none" and fighter.get("ability") != null:
			info.text += "\nHabilidade: %s (%s)" % [gifts[fighter["ability"]]["name"], STAGE_NAMES[fighter["stage"]]]
			return
		var text: String = STAGE_NAMES.get(fighter["stage"], "aproximando ou esperando" if fighter["order"] != null else "parado")
		info.text += "\nAtaque: " + text

# LOTE-048-B-R1: a coleta automática sempre à vista, o chão quando está perto do teto e o item que se está buscando.
func _loot_hud(hero: Dictionary) -> void:
	info.text += "\nColeta automática (%s): %s" % [OS.get_keycode_string(auto_key), "ATIVADA" if hero.get("autoCollect", false) else "DESATIVADA"]
	var ground_now: Dictionary = state.get("ground", {})
	var lying: int = int(ground_now.get("total", state.get("drops", []).size()))
	if lying >= CROWDED:
		info.text += " · chão: %d/%d" % [lying, int(ground_now.get("capacity", 256))]
	if not ground_now.is_empty() and lying >= NEAR_FULL * int(ground_now["capacity"]):
		info.text += "\nChão quase cheio: %d de %d — colete para não parar os ressurgimentos" % [lying, int(ground_now["capacity"])]
	if int(ground_now.get("held", 0)) > 0:
		info.text += "\nRessurgimento suspenso (%d): o chão está cheio; colete itens para retomar" % int(ground_now["held"])
	var fighter: Variant = hero.get("fighter")
	if fighter is Dictionary and fighter.get("fetch") != null and ground.has(fighter["fetch"]["drop"]):
		info.text += "\nIndo coletar: %s (%s cancela)" % [_drop_text(ground[fighter["fetch"]["drop"]]["drop"]), OS.get_keycode_string(cancel_key)]

# Uma recusa de save explicada para quem joga; o código segue entre parênteses.
func _save_refusal(code: String) -> String:
	var why := ""
	match [_asking, code]:
		["migrate", "SAVE_CONFLICT"]:
			why = "o slot \"%s\" já tem um save e o F7 nunca sobrescreve: nada mudou. F9 carrega esse save; o \"%s\" continua intacto" % [slot, legacy_slot]
		["migrate", "SAVE_NOT_FOUND"]:
			why = "não há save em \"%s\" para o F7 converter" % legacy_slot
			if bridge.version == "0.18.0":
				why += ". O F7 daqui converte saves do 0.17.0; um mais antigo passa antes por ele (--scenario)"
		["migrate", "SAVE_OTHER_SCENARIO"] when bridge.version == "0.18.0":
			why = "o save de \"%s\" não é do 0.17.0 deste cenário: nada mudou. Um mais antigo passa antes por ele (--scenario)" % legacy_slot
		["save", "SAVE_CONFLICT"]:
			why = "o slot \"%s\" tem um save que esta sessão não carregou: F9 carrega · Shift+F5 substitui" % slot
		["continue", "SAVE_NOT_FOUND"]:
			why = "nenhum autosave encontrado em \"%s\"" % autosave_slot
		_:
			why = {"SAVE_NEEDS_MIGRATION": "esse save é de uma versão anterior: F7 converte uma cópia, sem alterar o original",
				"SAVE_ALREADY_DROPS": "esse save já está no formato novo", "SAVE_ALREADY_LOOT": "esse save já está no formato novo",
				"SAVE_ALREADY_WORLD": "esse save já está no formato novo", "SAVE_ALREADY_QUESTS": "esse save já está no formato novo",
				"SAVE_ALREADY_VITALITY": "esse save já está no formato novo", "SAVE_ALREADY_TRAINER": "esse save já está no formato novo",
				"SAVE_ALREADY_MERCHANT": "esse save já está no formato novo", "SAVE_ALREADY_TRAVEL": "esse save já está no formato novo",
				"SAVE_ALREADY_LONG_TRAVEL": "esse save já está no formato novo", "SAVE_ALREADY_CRAFTING": "esse save já está no formato novo",
				"SAVE_PLACE_TAKEN": "não há lugar livre perto de onde o personagem estava: nada mudou",
				"SAVE_GROUND_FULL": "o chão desse save não cabe na capacidade do cenário: nada mudou e nada foi descartado",
				"SAVE_OTHER_SCENARIO": "o save é de outro cenário: nada mudou", "SAVE_NOT_FOUND": "não há save em \"%s\"" % slot}.get(code, "")
	return code if why.is_empty() else "%s (%s)" % [why, code]

# No Vale o save que o F7 converte não é o da grade: o texto herdado diz só "anterior".
func _help_text() -> String:
	var text := super().replace("save do espaço plano (slot field)", "o save anterior")
	var version := String(_read_json(options.get("scenario", ProjectSettings.globalize_path(default_scenario))).get("version", ""))
	if version in ["0.6.0", "0.7.0", "0.8.0", "0.9.0", "0.10.0", "0.11.0", "0.12.0", "0.13.0", "0.14.0", "0.15.0", "0.16.0", "0.17.0", "0.18.0"]:
		if version != "0.6.0":
			text = text.replace("1-3 habilidades", "1-7 habilidades")
		if version in ["0.16.0", "0.17.0", "0.18.0"]:   # na terceira linha, a única com folga em 1152 px
			text = text.replace("F2 reconectar", "F2 reconectar · clique anda")
		if version in ["0.8.0", "0.9.0", "0.10.0", "0.11.0", "0.12.0", "0.13.0", "0.14.0", "0.15.0", "0.16.0", "0.17.0", "0.18.0"]:
			text = text.replace("roda zoom", "roda zoom · %s inventário" % str(_cfg("keys", "inventory", "I")))
		if version == "0.9.0":
			# Na primeira linha: a terceira já ocupa a largura da janela.
			text = text.replace(" inventário", " inventário · clique no item ou Z coleta · V coleta automática")
		if version in ["0.10.0", "0.11.0", "0.12.0", "0.13.0", "0.14.0", "0.15.0", "0.16.0", "0.17.0", "0.18.0"]:
			text = text.replace(" inventário", " inventário · clique busca o item · Z coleta perto · V automática")
		if version in ["0.12.0", "0.13.0", "0.14.0", "0.15.0", "0.16.0", "0.17.0", "0.18.0"]:
			text = text.replace(" inventário ·", " inventário · T falar · J missões ·")
		if version in ["0.13.0", "0.14.0", "0.15.0", "0.16.0", "0.17.0", "0.18.0"]:
			text = text.replace("F9 carrega", "F6 continuar · F9 carrega")
		text = text.replace("Espaço atacar (1 por segundo)", "Espaço golpe · %s tiro (aproxima sozinho) · %s cancela"
			% [str(_cfg("keys", "ranged", "Q")), str(_cfg("keys", "cancel", "X"))])
	return text

func _note(text: String, kind := "system") -> void:
	if looted and text.begins_with("recusado: SAVE_"):
		text = "recusado: " + _save_refusal(text.trim_prefix("recusado: "))
	elif gifted and text.begins_with("recusado: "):
		var code := text.trim_prefix("recusado: ")
		text = "recusado: " + CODE_NAMES.get(code, QuestLayer.CODE_NAMES.get(code, code))
	if inventory_panel != null and (text.begins_with("recusado: ") or text.begins_with("Core ") or text.begins_with("nada para ")):
		inventory_panel.say(hud.human(text) if hud != null else text.left(1).to_upper() + text.substr(1), false)
	super(text.replace("save da grade", "save anterior"), kind)
	if hud != null:   # LOTE062: messages guarda o texto inteiro; o que aparece é montado aqui
		hud.note(messages[-1], kind)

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

# --- O personagem humanoide (LOTE-046-A) ---

func _dress(view: Dictionary, e: Dictionary) -> void:
	if e["kind"] == "character":
		_install_model(view)
	elif e["kind"] == "creature":
		_install_creature(view, e)

# Monta (ou refaz) o modelo de uma vista. As formas sintéticas ficam escondidas, não removidas: o resto do cliente as usa.
func _install_model(view: Dictionary) -> void:
	var old: Variant = view.get("model")
	if old != null and old.root != null:
		old.root.get_parent().remove_child(old.root)
		old.root.queue_free()
	var color: Color = view["color"]
	var model: Variant = model_script.new()
	model.build(view["node"], {"palette": {"tunic": [color.r * 0.9, color.g * 0.9, color.b * 0.9]}})
	view["model"] = model
	view["gear"] = null                # LOTE-048-C: o modelo novo ainda está sem equipamentos desenhados
	view["gear_sig"] = null
	view["model_last"] = null
	view["model_speed"] = 0.0
	view["body"].visible = false
	if view["pivot"] != null:
		view["pivot"].visible = false
	view["tag"].position.y = MODEL_TAG_HEIGHT

# Troca o modelo de todos os personagens sem tocar em nenhuma regra: o Core, a previsão e a câmera não sabem dele.
func swap_model(script: Script) -> void:
	model_script = script
	model_stats["swaps"] += 1
	for view in views.values():
		if view.get("model") != null and not view.has("creature"):
			_install_model(view)

func _move_views(delta: float) -> void:
	since_reply += delta
	if combat and not predictor.body.is_empty() and entity(hero_id)["fighter"]["stage"] != "none" and not predictor.body["moving"]:
		var angle := Prediction.angle_of(int(entity(hero_id)["heading"]))   # golpeando, encara o alvo como o Core o orientou
		views[hero_id]["heading"] = atan2(cos(angle), sin(angle))
	super(delta)
	_animate(delta)
	_draw_abilities()
	_draw_target()
	_update_corpses(delta)
	if quest_layer != null:
		quest_layer.animate(delta)

# Entrada da animação: o que o Core disse (chão, velocidade vertical) e a velocidade visual atual do personagem desenhado.
func _animate(delta: float) -> void:
	for id in views:
		var view: Dictionary = views[id]
		if view.has("creature"):
			_animate_creature(id, view, delta)
			continue
		var model: Variant = view.get("model")
		if model == null:
			continue
		var at: Vector3 = view["node"].position
		var last: Variant = view.get("model_last")
		var raw := 0.0
		if last != null and delta > 0.0:
			var step := Vector2(at.x - last.x, at.z - last.z).length()
			raw = step / delta if step < 1.5 else 0.0   # um salto de posição (carregar um save) não é velocidade
		view["model_last"] = at
		view["model_speed"] = lerpf(view["model_speed"], raw, 1.0 - exp(-SPEED_SMOOTHING * delta))
		var grounded := true
		var vz := 0.0
		if id == hero_id and not predictor.body.is_empty():
			grounded = bool(predictor.body["grounded"])
			vz = float(predictor.body["vz"]) * TICKS_PER_SECOND / Prediction.UNIT
		else:
			var e := entity(id)
			if not e.is_empty():
				grounded = bool(e.get("grounded", true))
				vz = float(e.get("vz", 0)) * TICKS_PER_SECOND / Prediction.UNIT
		_dress_gear(view, model, entity(id))
		var input := {"grounded": grounded, "speed": view["model_speed"], "vz": vz}
		if combat:
			input["attack_u"] = _swing(view, entity(id), delta)
			input["attack_style"] = view.get("swing_style", "melee")
		model.drive(input, delta)
		if view["pivot"] != null:
			model.root.rotation.y = view["pivot"].rotation.y
		if id == hero_id:
			_record(model, view)

# --- As criaturas (LOTE-046-B) ---

func _looks() -> Dictionary:
	if not _looks_loaded:
		_looks_loaded = true
		creature_looks = _read_json(str(options.get("looks", ProjectSettings.globalize_path("res://creature-looks.json"))))
	return creature_looks

# A aparência de uma criatura: por id, senão pela espécie, senão amorfa. Só dados; nenhuma regra.
func look_for(id: String, kind: String) -> Dictionary:
	var looks := _looks()
	return looks.get("by_id", {}).get(id, looks.get("by_kind", {}).get(kind, {"category": "amorph"}))

func _install_creature(view: Dictionary, e: Dictionary) -> void:
	var look := look_for(e["id"], e["kind"])
	var category: String = look.get("category", "amorph")
	var script: Script = creature_scripts.get(category, creature_scripts["amorph"])
	var old: Variant = view.get("model")
	if old != null and old.root != null and old.root.get_parent() != null:
		old.root.get_parent().remove_child(old.root)
		old.root.queue_free()
	var model: Variant = script.new()
	model.build(view["node"], look)
	view["model"] = model
	view["creature"] = category
	view["model_last"] = null
	view["model_speed"] = 0.0
	var toward := Vector3.ZERO
	if views.has(hero_id):
		toward = views[hero_id]["node"].position - view["node"].position
	view["model_yaw"] = atan2(toward.x, toward.z) if toward.length() > 0.1 else PI
	view["model_yaw_goal"] = view["model_yaw"]
	model.root.rotation.y = view["model_yaw"]
	view["body"].visible = false
	var height: Variant = model.get("tag_height")
	view["tag"].position.y = (float(height) if height != null else 1.2) * model.root.scale.y
	creature_stats["installed"] += 1

# Muda a aparência de uma criatura em tempo de execução, só por configuração (o modelo é refeito; o Core nem fica sabendo).
func set_creature_look(id: String, look: Dictionary) -> void:
	_looks()
	if not creature_looks.has("by_id"):
		creature_looks["by_id"] = {}
	creature_looks["by_id"][id] = look
	if views.has(id):
		_install_creature(views[id], entity(id))

func _animate_creature(id: String, view: Dictionary, delta: float) -> void:
	var model: Variant = view.get("model")
	var e := entity(id)
	if model == null:   # depois de uma derrota, quando o Core a devolve viva (reiniciar), volta com um modelo novo
		if not e.is_empty() and e["alive"]:
			_install_creature(view, e)
			creature_stats["revived"] += 1
		return
	var at: Vector3 = view["node"].position
	var last: Variant = view.get("model_last")
	var raw := 0.0
	if last != null and delta > 0.0:
		var moved := Vector2(at.x - last.x, at.z - last.z)
		raw = moved.length() / delta if moved.length() < 1.5 else 0.0
		if moved.length() > 0.004 and moved.length() < 1.5:
			view["model_yaw_goal"] = atan2(moved.x, moved.y)
	var mind: Variant = e.get("mind")
	if mind is Dictionary:
		if mind["mode"] == "attack":   # parada, golpeando: encara o alvo como o Core a orientou
			var angle := Prediction.angle_of(int(e["heading"]))
			view["model_yaw_goal"] = atan2(cos(angle), sin(angle))
		_show_mood(view, mind)
	view["model_last"] = at
	view["model_speed"] = lerpf(view["model_speed"], raw, 1.0 - exp(-SPEED_SMOOTHING * delta))
	view["model_yaw"] = lerp_angle(view["model_yaw"], view["model_yaw_goal"], 1.0 - exp(-10.0 * delta))
	model.root.rotation.y = view["model_yaw"]
	var input := {"speed": view["model_speed"]}
	if combat:
		input["attack_u"] = _swing(view, e, delta)
	model.drive(input, delta)

# Perfil e estado que o Core informou, numa linha sob o nome (o texto do nome não muda). Só mostra; nenhuma regra.
func _show_mood(view: Dictionary, mind: Dictionary) -> void:
	var tag: Label3D = view["tag"]
	var mood: Label3D = view.get("mood")
	if mood == null:
		mood = tag.duplicate() as Label3D
		mood.set_meta("world_ratio", 0.8)   # sempre menor que o nome, também quando a altura em px é limitada
		mood.position = Vector3(0.0, -MOOD_DROP, 0.0)
		tag.add_child(mood)
		view["mood"] = mood
	mood.text = "%s · %s" % [PROFILE_NAMES.get(mind["profile"], mind["profile"]), MODE_NAMES.get(mind["mode"], mind["mode"])]
	mood.pixel_size = tag.pixel_size * 0.8
	mood.modulate.a = tag.modulate.a

# Cada evento do Core, antes do tratamento de sempre: as criaturas reagem; nada do que acontece aqui volta para o Core.
func _event(event: Dictionary) -> void:
	match event["type"]:
		"swung", "disengaged":
			_combat_event(event)
		"invoked", "affected", "faded":
			_ability_event(event)
		"itemequipped", "itemunequipped", "itemused", "itemmoved", "itemmerged", "itemdivided":
			_item_event(event)
		"dropped", "collected", "expired", "released", "withheld":
			_loot_event(event)
		"talked", "chose", "talkended", "questaccepted", "questprogressed", "questdelivered", "questrewarded", "rewardwithheld", "questabandoned", "abilitylearned", "itembought", "itemsold", "itemcrafted":
			_quest_event(event)
			if event["type"] == "talked":
				approach.event(event)
		"travelstarted", "travelended", "travelheld":
			travel.event(event)
			approach.event(event)
		"damaged":
			var attacker: Variant = views.get(event["entity"])
			var target: Variant = views.get(event["target"])
			if combat and event["skill"] != null and not gifts.has(event["skill"]) and not goods.has(event["skill"]) and attacker != null:   # habilidade: imediata no Core, só um gesto aqui
				attacker["cast_u"] = 0.3
				attacker["swing_style"] = "melee" if attacker["goal"].distance_to(target["goal"]) < 2.5 else "ranged"
			if not combat and attacker != null and attacker.has("creature") and attacker.get("model") != null:
				attacker["model"].trigger("attack")
				creature_stats["attack"] += 1
				if target != null:
					var to: Vector3 = target["goal"] - attacker["goal"]
					if to.length() > 0.01:
						attacker["model_yaw_goal"] = atan2(to.x, to.z)
			if target != null and target.has("creature") and target.get("model") != null:
				target["model"].trigger("hurt")
				creature_stats["hurt"] += 1
			elif combat and target != null and target.get("model") != null and target["model"].has_method("react"):
				target["model"].react()
				combat_stats["reactions"] += 1
		"defeated":
			var view: Variant = views.get(event["entity"])
			if event["entity"] == hero_id and travel != null:
				travel.supersede()   # derrotado: nada do que se clicou antes sai depois da volta
			if event["entity"] == hero_id and vital and view != null:
				_fall_hero(view)
			elif view != null and view.has("creature"):
				_spawn_corpse(view)
		"revived":
			if event["entity"] == hero_id and vital:
				_remove_hero_corpse()
				var view: Variant = views.get(hero_id)
				if view != null:
					_install_model(view)   # aparência e equipamento são relidos do estado autoritativo atual
		"respawned":   # ressurge já na origem: a vista não desliza do lugar da derrota até lá
			var view: Variant = views.get(event["entity"])
			if view != null:
				view["node"].position = view["goal"]
				view["model_last"] = null
				creature_stats["respawned"] += 1
				_note("%s ressurgiu" % event["entity"], "combat")

# A derrota: o nó da criatura some (o Core a deu como morta), mas o modelo continua numa peça à parte até terminar de cair.
func _spawn_corpse(view: Dictionary) -> void:
	var model: Variant = view.get("model")
	if model == null:
		return
	var holder := Node3D.new()
	holder.name = "Fallen"
	add_child(holder)
	holder.position = view["node"].position
	model.root.reparent(holder, true)
	model.trigger("defeat")
	view["model"] = null
	corpses.append({"model": model, "holder": holder, "age": 0.0, "slope": ground_slope_behind(holder.position, model.root.rotation.y)})
	creature_stats["defeat"] += 1
	creature_stats["corpses"] += 1

# O corpo do jogador é o próprio modelo, sem cópia: conserva aparência, equipamento e transparência no local onde o Core o derrubou.
# Nada aqui altera o estado, a contagem ou as regras de volta; na volta o modelo é refeito a partir do estado do Core.
func _fall_hero(view: Dictionary) -> void:
	if not hero_corpse.is_empty():
		return
	var model: Variant = view.get("model")
	if model == null:
		return
	var holder := Node3D.new()
	holder.name = "HeroFallen"
	add_child(holder)
	holder.position = view["node"].position
	model.root.reparent(holder, true)
	view["model"] = null
	view["model_last"] = null
	hero_corpse = {"model": model, "holder": holder}

func _remove_hero_corpse() -> void:
	if hero_corpse.is_empty():
		return
	var holder: Variant = hero_corpse.get("holder")
	if holder != null and is_instance_valid(holder):
		holder.queue_free()
	hero_corpse = {}

# Inclinação do terreno desenhado atrás de quem olha para `yaw` (a maior das amostras, para o corpo não atravessar o chão).
# Só lê a altura; não move nem decide nada.
func ground_slope_behind(at: Vector3, yaw: float) -> float:
	var back := Vector2(-sin(yaw), -cos(yaw))
	var here: float = art.height(at.x, at.z, false)
	var slope := -INF
	for distance: float in SLOPE_SAMPLES:
		var p := Vector2(at.x, at.z) + back * distance
		slope = maxf(slope, (art.height(p.x, p.y, false) - here) / distance)
	return clampf(slope, -SLOPE_LIMIT, SLOPE_LIMIT)

func _update_corpses(delta: float) -> void:
	if not hero_corpse.is_empty():
		var hero_model: Variant = hero_corpse.get("model")
		if hero_model != null:
			hero_model.drive({"grounded": true, "speed": 0.0, "vz": 0.0, "defeated": true}, delta)
	for i in range(corpses.size() - 1, -1, -1):
		var c: Dictionary = corpses[i]
		c["age"] += delta
		c["model"].drive({"speed": 0.0, "ground_slope": c["slope"]}, delta)
		if c["age"] > CORPSE_HOLD:
			c["model"].set_alpha(clampf(1.0 - (c["age"] - CORPSE_HOLD) / CORPSE_FADE, 0.0, 1.0))
		if c["age"] > CORPSE_HOLD + CORPSE_FADE:
			c["holder"].queue_free()
			corpses.remove_at(i)

func _record(model: Variant, view: Dictionary) -> void:
	model_stats["frames"] += 1
	var name: String = model.state_name()
	model_stats["states"][name] = int(model_stats["states"].get(name, 0)) + 1
	model_stats["max_speed"] = maxf(model_stats["max_speed"], view["model_speed"])
	if model is Humanoid and model.grounded_weight > 0.98 and model.landing <= 0.0:
		model_stats["min_clearance"] = minf(model_stats["min_clearance"], model.lowest_ankle() - Humanoid.ANKLE)
