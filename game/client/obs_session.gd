extends Node
# Observabilidade essencial (LOTE062-B, EXPERIMENTAL): transforma o que o cliente já vê (pedidos, respostas e eventos do
# Core, conexão, foco, pausa, janelas e entrada) em registros rea.obs/1. Só observa: não pede nada ao Core, não muda o jogo
# e não infere causa. Todo texto gravado vem de lista fechada (obs_schema.json), do cenário distribuído com o jogo ou de um
# apelido desta sessão; nada digitado, nenhuma mensagem, caminho, nome de slot ou dado da máquina (OBS-B06).

const ObsLog := preload("res://obs_log.gd")
const ObsLogger := preload("res://obs_logger.gd")
const SCHEMA_PATH := "res://obs_schema.json"
const CHECKOUT_MARKER := "game/Rea.slnx"   # existe na raiz de qualquer cópia de trabalho do repositório
const LINK_DEPTH := 16
const RING_MAX := 200
const ALIAS_MAX := 20000
const MARK_MAX := 100
const CATALOG_MAX := 200     # erros diferentes (tipo, arquivo, linha) que a sessão acompanha
const MOVE_MS := 250         # mudanças de direção mais juntas que isto são fundidas (até 4 por segundo)
const AGG_MS := 10000
const PERF_MS := 60000
const FLUSH_MS := 2000
const BEAT_MS := 5000
const SAFE := "^[A-Za-z0-9_.:-]{1,48}$"   # segunda barreira: o identificador do cenário distribuído também a atravessa
const REFS := ["skill", "ability", "attack", "item", "quest", "npc", "drop", "recipe", "offer", "option", "effect", "uid"]

var main: Node
var writer: ObsLog                 # nulo: registro desligado
var schema := {}
var detail := false
var idle_ms := 30000
var context_ms := 30000
var mark_key: Key = KEY_F10
var limits := {}                   # os testes reduzem os tetos; vazio usa os de ObsLog
var marks := 0
var errors := 0
var rejected_fields := 0

var _logger: ObsLogger
var _start := 0
var _allow := {}                   # identificadores do cenário distribuído
var _alias := {}                   # identificador fora dele -> apelido desta sessão
var _safe := RegEx.create_from_string(SAFE)
var _scripts := {}                 # nomes dos scripts do projeto, para os erros
var _connection := 0
var _ready_logged := 0
var _pending := {}                 # ref da ponte -> pedido
var _move_pending := {}
var _last_move := -MOVE_MS
var _ring: Array = []              # contexto recente que NÃO está no arquivo (contados e fundidos), ainda não gravado
var _ring_cut := -1                # instante do item mais novo que o limite empurrou para fora
var _counts := {}
var _advance_empty := 0
var _moves_merged := 0
var _agg_from := 0
var _repeats := {}                 # erro já gravado -> repetições ainda não informadas
var _lost_errors := {"queue_full": 0, "catalog_full": 0}   # ocorrências sem registro ainda não informadas: só números
var _last_context_error := -30000
var _last_mark := -1000
var _frame_ms: Array[float] = []
var _process_ms: Array[float] = []
var _ipc_ms: Array[float] = []
var _self_ms: Array[float] = []
var _self_usec := 0
var _flags := {}
var _tick := -1
var _tick_at := -100000
var _last_input := 0
var _idle := false
var _next := {}                    # tarefa periódica -> instante
var _reported := {}                # categoria -> descartes já informados
var _warned := false
const TOAST_MS := 2500            # quanto a confirmação fica na tela
const TOAST_TOP := 148.0          # px lógicos: abaixo do painel do alvo, entre o estado e o minimapa
var _toast_layer: CanvasLayer     # confirmação própria: não depende do histórico nem dos alertas (GOV-062B-01)
var _toast: PanelContainer
var _toast_label: Label
var _toast_until := 0

# Jogando em janela, ligado por padrão; nas suítes (--report) e sem janela, só com --obs (D62B-02).
static func wanted(options: Dictionary) -> bool:
	return options.has("obs") or (not options.has("report") and DisplayServer.get_name() != "headless")

static func enabled(options: Dictionary) -> bool:
	if options.has("obs"):
		return options["obs"] in ["on", "detail"]
	return wanted(options)

func setup(scene: Node) -> void:
	main = scene
	process_mode = Node.PROCESS_MODE_ALWAYS
	schema = JSON.parse_string(FileAccess.get_file_as_string(SCHEMA_PATH))
	mark_key = OS.find_keycode_from_string(str(scene._cfg("keys", "mark", "F10")))
	detail = scene.options.get("obs", "") == "detail"
	if enabled(scene.options):
		start(str(scene.options.get("obs-dir", OS.get_user_data_dir().path_join("obs"))))

# Pasta física onde o registro pode ser gravado, ou "" quando recusada: o registro nunca entra no repositório.
# Recusa caminho relativo, de rede ou de dispositivo, componente que o Windows lê de outro jeito (ponto ou espaço no fim,
# fluxo com ":") e destino que, com links e junções resolvidos, fica no projeto, no repositório ou em outra cópia dele.
# Quem grava usa o caminho devolvido, o mesmo que foi conferido.
static func safe_folder(folder: String) -> String:
	var asked := ProjectSettings.globalize_path(folder).replace("\\", "/")
	var target := _physical(asked, 0)
	if target.is_empty():
		return ""
	var project := ProjectSettings.globalize_path("res://").replace("\\", "/").simplify_path()   # vazio num jogo exportado
	var roots: Array[String] = []
	for form: String in [project, _physical(project, 0)]:
		if form.is_empty():
			continue
		roots.append(form)
		for parent in _ancestors(form):   # a raiz do repositório: o primeiro nível acima com ".git"
			if DirAccess.dir_exists_absolute(parent.path_join(".git")) or FileAccess.file_exists(parent.path_join(".git")):
				roots.append(parent)
				break
	# O caminho pedido e o físico: um link dentro do repositório para fora também deixaria o registro na árvore dele.
	for path: String in [asked.simplify_path(), target]:
		for root in roots:
			if _within(path, root):
				return ""
		# Reconhece o repositório pelo conteúdo: vale para outra cópia de trabalho e para outro nome do mesmo lugar.
		for parent in _ancestors(path):
			if FileAccess.file_exists(parent.path_join(CHECKOUT_MARKER)):
				return ""
	return target

# Caminho absoluto local com links e junções resolvidos, componente a componente. "" quando não dá para comprovar.
static func _physical(path: String, depth: int) -> String:
	var text := path.replace("\\", "/")
	var windows := OS.get_name() == "Windows"
	if depth > LINK_DEPTH or not text.is_absolute_path() or text.begins_with("//"):
		return ""
	var head := "/"
	if windows:
		if text.length() < 3 or text.substr(1, 2) != ":/":
			return ""
		text = text.simplify_path()   # no Windows o ".." vale antes dos links
		head = text.left(3)
	var probe := DirAccess.open(head)
	if probe == null:
		return ""
	var current := _followed(probe, head, windows, depth)   # a própria unidade pode ser um "subst"
	for name in text.substr(head.length()).split("/", false):
		if current.is_empty():
			return ""
		if name == ".":
			continue
		if name == "..":
			current = current.get_base_dir()
			continue
		if windows and (name.ends_with(".") or name.ends_with(" ") or name.contains(":")):
			return ""
		current = _followed(probe, current.path_join(name), windows, depth)
	return current

# Para onde um caminho leva. No Windows o motor devolve o nome final de qualquer caminho existente (junção, nome curto,
# maiúsculas e unidade "subst"), não só de links; nos demais sistemas só os links respondem.
static func _followed(probe: DirAccess, path: String, windows: bool, depth: int) -> String:
	var linked := probe.is_link(path)
	if not linked and not (windows and (DirAccess.dir_exists_absolute(path) or FileAccess.file_exists(path))):
		return path
	var to := probe.read_link(path).replace("\\", "/").trim_prefix("//?/")
	if to.is_empty():
		return "" if linked else path
	if to.ends_with(":"):
		to += "/"
	if to.trim_suffix("/").to_lower() == path.trim_suffix("/").to_lower():
		return path   # já é o nome final (ou ponto de reanálise que não redireciona, como arquivo de nuvem)
	# Um destino que não seja local (rede, volume sem letra) é recusado pela própria resolução.
	return _physical(to if to.is_absolute_path() else path.get_base_dir().path_join(to), depth + 1)

static func _ancestors(path: String) -> Array[String]:
	var out: Array[String] = [path]
	var parent := path.get_base_dir()
	while not parent.is_empty() and parent.length() < out[-1].length():
		out.append(parent)
		parent = parent.get_base_dir()
	return out

static func _within(path: String, root: String) -> bool:
	var inner := path.to_lower().trim_suffix("/")
	var outer := root.to_lower().trim_suffix("/")
	return inner == outer or inner.begins_with(outer + "/")

func start(folder: String) -> bool:
	close()
	_reset()
	var target := safe_folder(folder)
	if target.is_empty():
		return false
	var cap: Dictionary = ObsLog.LIMITS.duplicate()
	cap.merge(limits, true)
	var pruned := ObsLog.prune(target, cap, Time.get_unix_time_from_system())
	var sid := Crypto.new().generate_random_bytes(4).hex_encode()
	var stamp := Time.get_datetime_string_from_system(true).replace("-", "").replace(":", "").replace("T", "-")
	var opened := ObsLog.new()
	opened.limits = cap
	if not opened.open(target, sid, stamp):
		_warn()
		return false
	writer = opened
	_start = Time.get_ticks_msec()
	_last_input = 0
	for task in [["agg", AGG_MS], ["perf", PERF_MS], ["flush", FLUSH_MS], ["beat", BEAT_MS], ["loss", AGG_MS]]:
		_next[task[0]] = task[1]
	for file in DirAccess.get_files_at("res://"):
		if file.ends_with(".gd"):
			_scripts[file] = true
	var shipped := _scenario()
	_put("session.start", {"schema": ObsLog.SCHEMA, "sid": sid, "utc": Time.get_datetime_string_from_system(true) + "Z",
		"client": str(ProjectSettings.get_setting("application/config/version", "")), "godot": Engine.get_version_info()["string"],
		"scenario": shipped["name"], "contract": shipped["contract"], "scenario_sha": shipped["sha"], "mode": "detail" if detail else "normal"},
		ObsLog.Level.IMPORTANT, "session")
	var removed: int = pruned["removed"] + pruned["removed_kept"]
	if removed > 0:
		_put("loss", {"category": "session", "dropped": removed, "reason": "pruned"}, ObsLog.Level.IMPORTANT, "session")
	writer.flush()
	_logger = ObsLogger.new()
	OS.add_logger(_logger)
	return true

func _reset() -> void:
	marks = 0
	errors = 0
	rejected_fields = 0
	_alias = {}
	_allow = {}
	_pending = {}
	_move_pending = {}
	_last_move = -MOVE_MS
	_ring = []
	_ring_cut = -1
	_counts = {}
	_advance_empty = 0
	_moves_merged = 0
	_agg_from = 0
	_repeats = {}
	_lost_errors = {"queue_full": 0, "catalog_full": 0}
	_last_context_error = -30000
	_last_mark = -1000
	_flags = {}
	_idle = false
	_tick = -1
	_reported = {}

# Os identificadores só são gravados como estão se o cenário é um dos distribuídos com o jogo (D62B-08).
func _scenario() -> Dictionary:
	var out := {"name": "external", "contract": "", "sha": ""}
	var local := ProjectSettings.localize_path(str(main.scenario))
	if not (local.begins_with("res://") and local.get_base_dir() == "res://" and local.ends_with("-scenario.json")):
		return out
	var parsed: Variant = JSON.parse_string(FileAccess.get_file_as_string(local))
	if not parsed is Dictionary:
		return out
	_collect(parsed)
	return {"name": local.get_file(), "contract": str(parsed.get("version", "")), "sha": FileAccess.get_sha256(local).left(8)}

func _collect(value: Variant) -> void:
	if value is Dictionary:
		for key in value:
			if key == "id" and value[key] is String and _safe.search(value[key]) != null:
				_allow[value[key]] = true
			_collect(value[key])
	elif value is Array:
		for item in value:
			_collect(item)

func ident(value: Variant) -> String:
	var text := str(value)
	if _allow.has(text):
		return text
	if not _alias.has(text):
		if _alias.size() >= ALIAS_MAX:
			return "id#x"
		_alias[text] = "id#%d" % (_alias.size() + 1)
	return _alias[text]

func _closed(value: Variant, list: String, fallback := "other") -> String:
	var text := str(value)
	return text if text in schema[list] else fallback

func _now() -> int:
	return Time.get_ticks_msec() - _start

# Os números do protocolo chegam como texto ou como decimal do JSON; o que não for inteiro fica de fora.
static func _whole(value: Variant) -> Variant:
	if value is int or value is float:
		return int(value)
	return int(value) if value is String and value.is_valid_int() else null

# Só as chaves da lista fechada passam; o que sobra é contado.
func _clean(data: Dictionary, allowed: Array) -> Dictionary:
	var out := {}
	for key in data:
		if key in allowed:
			out[key] = data[key]
		else:
			rejected_fields += 1
	return out

func _put(kind: String, data: Dictionary, level: int, category: String) -> bool:
	if writer == null or writer.failed:
		return false
	var record := {"n": 0, "t": _now(), "k": kind}
	var body := _clean(data, schema["kinds"][kind])
	for key in ["cmds", "rejected", "items"]:
		if body.has(key):
			body[key] = body[key].map(func(item): return _clean(item, schema["nested"][key]))
	record.merge(body)
	var written := writer.write(record, level, category)
	if writer.failed:
		_warn()
	return written

func _warn() -> void:
	if not _warned:
		_warned = true
		_say("Registro desligado: falha de escrita")

func _say(text: String) -> void:
	if main != null:
		main._note(text)
		_show_toast(text)

# Só mostra: ignora o mouse e não recebe foco, para não interferir no jogo.
func _show_toast(text: String) -> void:
	if _toast == null:
		_toast_layer = CanvasLayer.new()
		_toast_layer.layer = 100   # acima do véu de pausa e das janelas
		add_child(_toast_layer)
		var style := StyleBoxFlat.new()
		style.bg_color = Color(0.078, 0.11, 0.16, 0.94)
		style.border_color = Color("a3895b")
		style.set_border_width_all(1)
		style.set_corner_radius_all(6)
		style.set_content_margin_all(8)
		_toast = PanelContainer.new()
		_toast.mouse_filter = Control.MOUSE_FILTER_IGNORE
		_toast.add_theme_stylebox_override("panel", style)
		_toast_label = Label.new()
		_toast_label.mouse_filter = Control.MOUSE_FILTER_IGNORE
		_toast_label.add_theme_font_size_override("font_size", 14)
		_toast.add_child(_toast_label)
		_toast_layer.add_child(_toast)
	_toast_label.text = text
	_toast.visible = true
	_toast_until = Time.get_ticks_msec() + TOAST_MS
	_place_toast()

func _place_toast() -> void:
	_toast.reset_size()
	var view: Vector2 = main.get_viewport().get_visible_rect().size
	_toast.position = Vector2(roundf((view.x - _toast.size.x) / 2.0), TOAST_TOP)

# A ajuda (F1) diz o que o F10 faz, onde o registro fica e como desligar. A pasta padrão sai sem o nome do usuário do sistema.
func help_text() -> String:
	var folder := "na pasta indicada por --obs-dir"
	if not main.options.has("obs-dir"):
		folder = "em " + ProjectSettings.globalize_path("user://obs")
		var base := OS.get_environment("APPDATA").replace("\\", "/")
		if not base.is_empty():
			folder = folder.replacen(base, "%APPDATA%")
	var text := "%s marca um problema no registro local\nO registro fica só neste computador, sem envio, %s.\nPara desligar, abra o jogo com o argumento --obs off." % [
		OS.get_keycode_string(mark_key), folder]
	if not enabled(main.options):
		text += "\nNesta execução o registro está desativado."
	elif writer == null or writer.failed:
		text += "\nNesta execução o registro está indisponível."
	return text

func _remember(item: Dictionary) -> void:
	item["t"] = _now()
	_ring.append(item)
	if _ring.size() > RING_MAX:
		_ring_cut = _ring.pop_front()["t"]

# ---------------------------------------------------------------- conexão e pedidos (chamado pela ponte)

func on_bridge(what: String, data: Dictionary) -> void:
	if writer == null or writer.failed:
		return
	var began := Time.get_ticks_usec()
	match what:
		"started":
			_connection += 1
			_put("conn", {"c": _connection, "status": "started"}, ObsLog.Level.NORMAL, "conn")
		"failed":
			_put("conn", {"c": _connection, "status": "unavailable", "code": _closed(data["code"], "conn_codes")}, ObsLog.Level.IMPORTANT, "conn")
			writer.keep()
		"queued":
			_pending[data["ref"]] = _request(data)
		"refused":
			_pending[data["ref"]] = _request(data)
			_finish(data["ref"], "not_sent", "BUSY")
		"sent":
			if _pending.has(data["ref"]):
				_sent(data["ref"], data["seq"])
		"reply":
			if _pending.has(data["ref"]):
				_reply(data["ref"], data["reply"], data["late"])
		"uncertain":
			if _pending.has(data["ref"]):
				_uncertain(data["ref"])
		"dropped":
			if _pending.has(data["ref"]):
				_finish(data["ref"], "not_sent", "DROPPED")
		"abandoned":
			if _pending.has(data["ref"]):
				_finish(data["ref"], "uncertain" if data["sent"] else "not_sent", "RECONNECT")
	_self_usec += Time.get_ticks_usec() - began

# Do pedido saem só a operação e, de cada comando, o tipo, os identificadores e os números.
func _request(data: Dictionary) -> Dictionary:
	var message: Dictionary = data["message"]
	var op := _closed(message.get("op", ""), "ops")
	var source: Array = message.get("commands", [message["command"]] if message.has("command") else [])
	var commands: Array = []
	for i in source.size():
		var command: Dictionary = source[i]
		var item := {"i": i, "type": _closed(command.get("type", ""), "command_types")}
		if command.has("target"):
			item["target"] = ident(command["target"])
		for key in REFS + ["slot"]:
			if command.get(key) != null:
				item["ref"] = ident(command[key])
				break
		for key in ["at", "heading", "x", "y", "space", "quantity"]:
			if command.get(key) is float or command.get(key) is int:
				item[key] = int(command[key])
		if command.get("enabled") is bool:
			item["enabled"] = command["enabled"]
		commands.append(item)
	return {"r": data["ref"], "c": _connection, "q": 0, "op": op, "cmds": commands, "sent": 0, "logged": false}

func _write_request(entry: Dictionary, level := ObsLog.Level.NORMAL) -> void:
	if entry["logged"]:
		return
	entry["logged"] = true
	var record := {"r": entry["r"], "c": entry["c"], "q": entry["q"], "op": entry["op"]}
	if not entry["cmds"].is_empty():
		record["cmds"] = entry["cmds"]
	_put("req", record, level, "req")

func _sent(ref: int, seq: int) -> void:
	var entry: Dictionary = _pending[ref]
	entry["q"] = seq
	entry["sent"] = Time.get_ticks_usec()
	if entry["op"] == "advance" and not detail:
		if entry["cmds"].is_empty():
			_advance_empty += 1
			return
		if entry["cmds"].all(func(c): return c["type"] in ["steer", "stop"]):
			if _now() - _last_move < MOVE_MS:
				_drop_move()   # a direção anterior foi substituída antes de ser gravada
				_move_pending = entry
				var item := {"type": "move", "cmd": entry["cmds"][-1]["type"], "heading": entry["cmds"][-1].get("heading", -1)}
				_remember(item)
				entry["item"] = item
				return
			_last_move = _now()
			_drop_move()
	_flush_move()   # outro pedido: a última direção fundida entra antes dele
	_write_request(entry)

func _drop_move() -> void:
	if not _move_pending.is_empty() and not _move_pending["logged"]:
		_moves_merged += _move_pending["cmds"].size()
	_move_pending = {}

func _milliseconds(entry: Dictionary) -> int:
	return int((Time.get_ticks_usec() - entry["sent"]) / 1000) if entry["sent"] > 0 else 0

func _reply(ref: int, reply: Dictionary, late: bool) -> void:
	var entry: Dictionary = _pending[ref]
	_pending.erase(ref)
	var ms := _milliseconds(entry)
	if _ipc_ms.size() < 4000:
		_ipc_ms.append(float(ms))
	if _ready_logged != _connection:
		_ready_logged = _connection
		_put("conn", {"c": _connection, "status": "ready"}, ObsLog.Level.NORMAL, "conn")
	var ok: bool = reply.get("ok", false)
	var refused: Array = []
	for item in reply.get("rejected", []):
		var index := int(item.get("index", -1))
		refused.append({"i": index, "code": _closed(item.get("code", ""), "core_codes", "OTHER"),
			"type": entry["cmds"][index]["type"] if index >= 0 and index < entry["cmds"].size() else "other"})
	var state: Dictionary = reply.get("state", {})
	var tick: Variant = _whole(state.get("tick"))
	if tick != null and tick != _tick:
		_tick = tick
		_tick_at = _now()
	var plain: bool = ok and refused.is_empty() and not late
	var level := ObsLog.Level.NORMAL if plain else (ObsLog.Level.IMPORTANT if late else ObsLog.Level.REFUSED)
	var record := {"r": ref, "c": entry["c"], "q": entry["q"], "op": entry["op"], "status": "accepted" if ok else "refused", "ms": ms}
	if not ok:
		record["code"] = _closed(reply.get("error", {}).get("code", ""), "core_codes", "OTHER")
	if late:
		record["late"] = true
	if not refused.is_empty():
		record["rejected"] = refused
	if tick != null:
		record["tick"] = tick
	# Avanço aceito sem nada a dizer não é gravado; se for a direção fundida ainda pendente, a resposta vai junto com ela.
	if plain and entry["op"] == "advance" and not entry["logged"]:
		entry["answer"] = record
	else:
		_write_request(entry, level)
		_put("res", record, level, "res")
	if ok:
		_events(ref, reply.get("events", []), state)

func _uncertain(ref: int) -> void:
	var entry: Dictionary = _pending[ref]   # continua pendente: a resposta tardia ainda pode chegar
	_write_request(entry, ObsLog.Level.IMPORTANT)
	_put("res", {"r": ref, "c": entry["c"], "q": entry["q"], "op": entry["op"], "status": "uncertain", "ms": _milliseconds(entry)},
		ObsLog.Level.IMPORTANT, "res")
	writer.keep()

func _finish(ref: int, status: String, code: String) -> void:
	var entry: Dictionary = _pending[ref]
	_pending.erase(ref)
	var level := ObsLog.Level.IMPORTANT if status == "uncertain" else ObsLog.Level.REFUSED
	_write_request(entry, level)
	_put("res", {"r": ref, "c": entry["c"], "q": entry["q"], "op": entry["op"], "status": status, "code": code}, level, "res")

# O cliente recusou antes de chegar à ponte (ocupado, pausado ou sem host).
func local_refusal(type: String, code := "BUSY") -> void:
	if writer == null or writer.failed:
		return
	var ref: int = main.bridge.next_ref()
	var op := "command" if type in schema["command_types"] else _closed(type, "ops")
	var entry := {"r": ref, "c": _connection, "q": 0, "op": op, "sent": 0, "logged": false,
		"cmds": [{"i": 0, "type": type}] if type in schema["command_types"] else []}
	_pending[ref] = entry
	_finish(ref, "not_sent", _closed(code, "client_codes", "OTHER"))

# ---------------------------------------------------------------- acontecimentos observados

# "seen_in" é a resposta em que o acontecimento chegou, não o comando que o causou.
func _events(ref: int, events: Array, state: Dictionary) -> void:
	var hero: String = main.hero_id
	if hero.is_empty():
		for entity in state.get("entities", []):
			if entity.get("kind") == "character":
				hero = entity["id"]
				break
	for event in events:
		var type := _closed(event.get("type", ""), "event_types")
		var mine: bool = hero in [event.get("entity"), event.get("target"), event.get("by")]   # "by": quem derrotou
		var at: Variant = _whole(event.get("tick"))
		var record := {"seen_in": ref, "tick": 0 if at == null else at, "type": type, "entity": ident(event.get("entity", ""))}
		for key in ["target", "by"]:
			if event.get(key) != null:
				record[key] = ident(event[key])
		if detail or (mine and not type in ["walked", "moved"]):   # o passo a passo é só contado
			for key in REFS:
				if event.get(key) != null:
					record["ref"] = ident(event[key])
					break
			for key in ["amount", "level", "stacks"]:
				if _whole(event.get(key)) != null:
					record[key] = _whole(event[key])
			if event.get("stage") != null:
				record["stage"] = _closed(event["stage"], "stages")
			if event.get("reason") != null:
				record["reason"] = _closed(event["reason"], "reasons")
			if not _put("evt", record, ObsLog.Level.EVENT, "evt"):   # só o que ficou de fora entra no contexto
				_remember({"type": type, "entity": record["entity"]})
		else:
			var key := type if mine else "others:" + type
			_counts[key] = int(_counts.get(key, 0)) + 1
			var item := {"type": type, "entity": record["entity"]}
			for who in ["target", "by"]:
				if record.has(who):
					item[who] = record[who]
			_remember(item)

# ---------------------------------------------------------------- marcação, erros e contexto

func _context() -> Array:
	var since := _now() - context_ms
	return _ring.filter(func(item): return item["t"] >= since)

# Gravados num "ctx", os itens saem do buffer: cada um aparece uma única vez no arquivo.
func _write_context(source: String, id: int, items: Array) -> void:
	if _put("ctx", {"for": source, "id": id, "items": items}, ObsLog.Level.IMPORTANT, "ctx"):
		_ring = _ring.filter(func(item): return not items.any(func(written): return is_same(item, written)))

func active_flags() -> Array:
	var active: Array = []
	for flag in ["focus", "minimized", "paused", "sim"]:
		if _flags.get(flag, false):
			active.append(flag)
	return active

# F10: "aconteceu aqui". Sem texto digitado e sem captura de tela (OBS-B02).
func mark() -> bool:
	if writer == null or writer.failed:
		if not enabled(main.options):
			_say("Registro desativado: marca não gravada")
		elif writer == null:
			_say("Registro indisponível: marca não gravada")
		else:
			_say("Falha de escrita: marca não gravada")
		return false
	if _now() - _last_mark < 1000:
		return false
	_last_mark = _now()
	if marks >= MARK_MAX:
		_put("loss", {"category": "mark", "dropped": 1, "reason": "mark_limit"}, ObsLog.Level.IMPORTANT, "mark")
		_say("Limite de marcas desta sessão atingido")
		return false
	var items := _context()
	var hero: Dictionary = main.entity(main.hero_id)
	var written := _put("mark", {"id": marks + 1, "tick": _tick,
		"hp": int(str(hero.get("health", "-1"))), "energy": int(str(hero.get("energy", "-1"))),
		"window": _flags.get("window", "none"), "conn": str(main.bridge.Status.keys()[main.bridge.status]).to_lower(),
		"flags": active_flags(), "context": items.size(), "cut": _ring_cut >= 0 and _ring_cut >= _now() - context_ms},
		ObsLog.Level.IMPORTANT, "mark")
	# Só conta a marca que entrou no arquivo; a recusada pelo teto fica em "loss" (writer.dropped).
	if written:
		marks += 1
		if not items.is_empty():
			_write_context("mark", marks, items)
	if writer != null and not writer.failed:
		writer.keep()
		writer.flush()
	# Só confirma o que chegou ao arquivo: a descarga também pode falhar.
	var saved: bool = written and writer != null and not writer.failed
	if saved:
		_say("Marca %d registrada" % marks)
	elif writer == null or writer.failed:
		_say("Falha de escrita: marca não gravada")
	else:
		_say("Registro cheio: marca não gravada")
	return saved

func _errors() -> void:
	if _logger == null:
		return
	var queued := _logger.take()
	_lost_errors["queue_full"] += _logger.take_dropped()
	for entry in queued:
		var types: Array = schema["errors"]["types"]
		var type: String = types[entry[0]] if entry[0] >= 0 and entry[0] < types.size() else types[0]
		var path: String = entry[1]
		var file := path.get_file() if path.begins_with("res://") and _scripts.has(path.get_file()) else "engine"
		var key := "%s|%s|%d" % [type, file, entry[2]]
		if _repeats.has(key):
			_repeats[key][0] += 1
			continue
		if _repeats.size() >= CATALOG_MAX:
			_lost_errors["catalog_full"] += 1
			continue
		_repeats[key] = [0, {"source": "engine", "type": type, "file": file, "line": int(entry[2])}]
		# Como nas marcas: só conta (session.end "errors", erros distintos) e só numera o erro cuja linha entrou no arquivo. As
		# ocorrências ficam no "repeat" das linhas "err"; o que o teto recusou, em "loss".
		var written := _put("err", _repeats[key][1].merged({"repeat": 1}), ObsLog.Level.IMPORTANT, "err")
		if written:
			errors += 1
		if type != "warning" and writer != null and not writer.failed:
			writer.keep()
			var items := _context()
			if written and not items.is_empty() and _now() - _last_context_error >= context_ms:
				_last_context_error = _now()
				_write_context("error", errors, items)
			if writer != null:
				writer.flush()

# ---------------------------------------------------------------- entrada, estado e tarefas periódicas

func _input(event: InputEvent) -> void:
	if not (event is InputEventKey or event is InputEventMouseButton or event is InputEventMouseMotion or event is InputEventJoypadButton):
		return
	_last_input = _now()
	if _idle:
		_idle = false
		_put("input.idle", {"value": false}, ObsLog.Level.NORMAL, "input.idle")
	if event is InputEventKey and event.pressed and not event.echo and event.keycode == mark_key \
			and not (event.ctrl_pressed or event.alt_pressed or event.shift_pressed or event.meta_pressed):
		mark()
		get_viewport().set_input_as_handled()

func _flag(flag: String, value: Variant) -> void:
	if not _flags.has(flag) or _flags[flag] != value:
		_flags[flag] = value
		_put("state", {"flag": flag, "value": value}, ObsLog.Level.NORMAL, "state")

func _states() -> void:
	var headless := DisplayServer.get_name() == "headless"
	var window := main.get_window()
	_flag("focus", not bool(main.get("_focus_lost")) if headless else window.has_focus())
	_flag("minimized", not headless and window.mode == Window.MODE_MINIMIZED)
	_flag("paused", bool(main.get("paused")))
	_flag("sim", _now() - _tick_at < 1000)
	var windows: Variant = main.get("windows")
	var front: String = "" if windows == null else windows.front()
	_flag("window", "none" if front.is_empty() else _closed(front, "windows"))
	if not _idle and _now() - _last_input >= idle_ms:
		_idle = true
		_put("input.idle", {"value": true, "since": _last_input}, ObsLog.Level.NORMAL, "input.idle")

static func stats(samples: Array[float]) -> Dictionary:
	if samples.is_empty():
		return {"n": 0}
	var sorted := samples.duplicate()
	sorted.sort()
	var total := 0.0
	for value in sorted:
		total += value
	var at := func(share: float) -> float: return snappedf(sorted[mini(int(sorted.size() * share), sorted.size() - 1)], 0.001)
	return {"n": sorted.size(), "avg": snappedf(total / sorted.size(), 0.001), "p50": at.call(0.5), "p95": at.call(0.95), "p99": at.call(0.99),
		"max": snappedf(sorted[-1], 0.001)}

func _flush_move() -> void:
	if not _move_pending.is_empty():
		var entry := _move_pending
		_move_pending = {}
		_ring = _ring.filter(func(item): return not is_same(item, entry.get("item")))   # vai para o arquivo: sai do contexto
		_write_request(entry)
		if entry.has("answer"):
			_put("res", entry["answer"], ObsLog.Level.NORMAL, "res")

func _write_agg() -> void:
	if not _counts.is_empty() or _advance_empty > 0 or _moves_merged > 0:
		_put("agg", {"from": _agg_from, "counts": _counts, "advance_empty": _advance_empty, "moves_merged": _moves_merged},
			ObsLog.Level.LOW, "agg")
		_counts = {}
		_advance_empty = 0
		_moves_merged = 0
	_agg_from = _now()
	for key in _repeats:
		if _repeats[key][0] > 0:
			_put("err", _repeats[key][1].merged({"repeat": _repeats[key][0]}), ObsLog.Level.IMPORTANT, "err")
			_repeats[key][0] = 0

func _write_perf() -> void:
	if _frame_ms.is_empty():
		return
	_put("perf", {"frames": _frame_ms.size(), "frame_ms": stats(_frame_ms), "process_ms": stats(_process_ms), "ipc_ms": stats(_ipc_ms),
		# O monitor de memória não existe em build release: fica nulo, nunca estimado.
		"mem_static_mib": snappedf(Performance.get_monitor(Performance.MEMORY_STATIC) / 1048576.0, 0.1) if OS.is_debug_build() else null,
		"self_ms": stats(_self_ms)}, ObsLog.Level.LOW, "perf")
	_frame_ms.clear()
	_process_ms.clear()
	_ipc_ms.clear()
	_self_ms.clear()

func _write_loss(level: int) -> void:
	for category in writer.dropped.keys():   # cópia: a própria linha de perda pode ser descartada e mexer no dicionário
		var fresh: int = writer.dropped[category] - int(_reported.get(category, 0))
		if fresh > 0 and _put("loss", {"category": category, "dropped": fresh, "reason": "session_cap"}, level, "session"):
			_reported[category] = int(_reported.get(category, 0)) + fresh
	# Aqui "dropped" são ocorrências de erro, não linhas: a fila ou o catálogo encheram antes de haver linha.
	for reason in _lost_errors:
		if _lost_errors[reason] > 0 and _put("loss", {"category": "err", "dropped": _lost_errors[reason], "reason": reason}, level, "session"):
			_lost_errors[reason] = 0
	if rejected_fields > 0 and _put("loss", {"category": "field", "dropped": rejected_fields, "reason": "rejected_field"}, level, "session"):
		rejected_fields = 0

func _due(task: String, every: int) -> bool:
	if _now() < _next[task]:
		return false
	_next[task] = _now() + every
	return true

func _process(delta: float) -> void:
	if _toast != null and _toast.visible and main != null and is_instance_valid(main):
		if Time.get_ticks_msec() >= _toast_until:
			_toast.visible = false
		else:
			_place_toast()   # a janela pode mudar de tamanho enquanto o aviso está na tela
	if writer == null or writer.failed or main == null or not is_instance_valid(main):
		return
	var began := Time.get_ticks_usec()
	if _frame_ms.size() < 4000:
		_frame_ms.append(delta * 1000.0)
		_process_ms.append(Performance.get_monitor(Performance.TIME_PROCESS) * 1000.0)
	_states()
	_errors()
	if not _move_pending.is_empty() and _now() - _last_move >= MOVE_MS:
		_last_move = _now()
		_flush_move()
	if _due("agg", AGG_MS):
		_write_agg()
	if _due("perf", PERF_MS):
		_write_perf()
	if writer != null and not writer.failed and _due("loss", AGG_MS):
		_write_loss(ObsLog.Level.IMPORTANT)
	if writer != null and _due("beat", BEAT_MS):
		writer.beat()
	if writer != null and _due("flush", FLUSH_MS):
		writer.flush()
		if writer.failed:
			_warn()
	_self_usec += Time.get_ticks_usec() - began
	if _self_ms.size() < 4000:
		_self_ms.append(_self_usec / 1000.0)
	_self_usec = 0

# Fim normal da sessão. Sem esta linha o verificador diz "indeterminado", não "o jogo caiu" (D62B-10).
func close() -> void:
	if _logger != null:
		OS.remove_logger(_logger)
	if writer != null and not writer.failed:
		_flush_move()
		_errors()
		_write_agg()
		_write_perf()
		if not writer.failed:
			_write_loss(ObsLog.Level.END)
			_put("session.end", {"end": "saturated" if writer.saturated else "normal", "marks": marks, "errors": errors},
				ObsLog.Level.END, "session")
			writer.close()
	_logger = null
	writer = null
