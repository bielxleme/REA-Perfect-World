extends RefCounted
# Gravação do registro de observabilidade (LOTE062-B, EXPERIMENTAL): um arquivo JSON Lines por sessão, com teto, descarte por
# prioridade, perdas contadas e rotação que só apaga o que é do próprio registro: o arquivo com o cabeçalho da sessão que o nome
# indica e o marcador cujo conteúdo é o esquema. Vazio, link ou desconhecido fica onde está. Não conhece o jogo.
# Falha de escrita desliga o registro e deixa um marcador; nada aqui interrompe o jogo (OBS-B08).

const SCHEMA := "rea.obs/1"
const LIMITS := {
	"session": 5 * 1024 * 1024,        # bytes por sessão (OBS-B05)
	"reserve": 1024 * 1024,            # só para erros, marcas, perdas e encerramento
	"tail": 8 * 1024,                  # o fim da reserva: a saturação e o encerramento sempre cabem
	"common_bytes": 50 * 1024 * 1024,  # sessões comuns
	"common_count": 20,
	"kept_bytes": 100 * 1024 * 1024,   # sessões com falha, marca ou sem encerramento
	"live_s": 60,                      # sinal de vida mais novo que isto: outra instância está usando a sessão
}
const NAME := "^s-[0-9]{8}-[0-9]{6}-[0-9a-f]{8}\\.(jsonl|keep|failed|live)$"
enum Level { LOW, EVENT, NORMAL, REFUSED, IMPORTANT, END }
# Parte do espaço comum que cada nível alcança. A reserva fica só para erros, marcas, incertezas, perdas e o fim (IMPORTANT, END):
# nem as recusas comuns do jogo entram nela.
const SHARE := {Level.LOW: 0.70, Level.EVENT: 0.85, Level.NORMAL: 0.95, Level.REFUSED: 1.0}

var limits := LIMITS.duplicate()
var directory := ""
var base := ""             # nome da sessão, sem extensão
var bytes := 0
var count := 0             # linhas gravadas
var dropped := {}          # categoria -> linhas descartadas pelo teto
var saturated := false
var failed := false
var dirty := false
var fail_next := false     # só para os testes: a próxima gravação falha
var _file: FileAccess

func path(extension := "jsonl") -> String:
	return directory.path_join("%s.%s" % [base, extension])

func open(folder: String, sid: String, stamp: String) -> bool:
	directory = folder
	base = "s-%s-%s" % [stamp, sid]
	if DirAccess.make_dir_recursive_absolute(folder) != OK:
		failed = true
		return false
	beat()   # o sinal de vida vem antes do arquivo: outra instância não o apaga no meio
	_file = FileAccess.open(path(), FileAccess.WRITE)
	if _file == null:
		failed = true
		DirAccess.remove_absolute(path("live"))
		return false
	return true

func room(level: int) -> int:
	if level == Level.END:
		return limits["session"]
	if level == Level.IMPORTANT:
		return limits["session"] - limits["tail"]
	return int((limits["session"] - limits["reserve"]) * SHARE[level])

# O número de ordem é do arquivo: só as linhas gravadas o consomem.
func write(record: Dictionary, level: int, category: String) -> bool:
	if failed or _file == null:
		return false
	record["n"] = count + 1
	var line := JSON.stringify(record, "", false)
	var size := line.to_utf8_buffer().size() + 1
	if bytes + size > room(level):
		dropped[category] = int(dropped.get(category, 0)) + 1
		saturated = true
		return false
	if fail_next or not _file.store_line(line):
		_break()
		return false
	bytes += size
	count += 1
	dirty = true
	return true

func flush() -> void:
	if failed or _file == null or not dirty:
		return
	_file.flush()
	dirty = false
	if _file.get_error() != OK:
		_break()

func beat() -> void:
	var live := FileAccess.open(path("live"), FileAccess.WRITE)
	if live != null:
		live.store_string(SCHEMA)
		live.close()

# Sessão com falha ou marca: entra na cota própria.
func keep() -> void:
	if not base.is_empty() and not FileAccess.file_exists(path("keep")):
		_touch(path("keep"))

func close() -> void:
	flush()
	if _file != null:
		_file.close()
		_file = null
	if not base.is_empty():
		DirAccess.remove_absolute(path("live"))

func _break() -> void:
	failed = true
	if _file != null:
		_file.close()
		_file = null
	_touch(path("failed"))
	DirAccess.remove_absolute(path("live"))

static func _touch(file_path: String) -> void:
	if FileAccess.file_exists(file_path):
		return   # o que já está lá não é sobrescrito
	var file := FileAccess.open(file_path, FileAccess.WRITE)
	if file != null:
		file.store_string(SCHEMA)
		file.close()

# Registro próprio: a primeira linha, completa, é o cabeçalho rea.obs/1 da sessão que o nome do arquivo indica.
static func _own(file_path: String, sid: String) -> bool:
	var file := FileAccess.open(file_path, FileAccess.READ)
	if file == null:
		return false
	var head := file.get_buffer(mini(int(file.get_length()), 4096)).get_string_from_ascii()
	var end := head.find("\n")
	if end <= 0:
		return false
	head = head.left(end)
	return head.begins_with("{\"n\":1,") and head.ends_with("}") and head.contains("\"k\":\"session.start\"") \
		and head.contains("\"schema\":\"%s\"" % SCHEMA) and head.contains("\"sid\":\"%s\"" % sid)

# Marcador próprio: o conteúdo é o esquema e nada mais. Vazio ou diferente é de origem desconhecida e fica.
static func _signed(file_path: String) -> bool:
	var file := FileAccess.open(file_path, FileAccess.READ)
	return file != null and file.get_length() == SCHEMA.length() \
		and file.get_buffer(SCHEMA.length()).get_string_from_ascii() == SCHEMA

static func _ended(file_path: String) -> bool:
	var file := FileAccess.open(file_path, FileAccess.READ)
	if file == null:
		return false
	var size := mini(int(file.get_length()), 4096)
	file.seek(file.get_length() - size)
	var lines := file.get_buffer(size).get_string_from_ascii().split("\n", false)
	return not lines.is_empty() and lines[-1].contains("\"k\":\"session.end\"") and lines[-1].ends_with("}")

static func _remove(folder: String, name_base: String) -> bool:
	var log_path := folder.path_join(name_base + ".jsonl")
	if FileAccess.file_exists(log_path) and DirAccess.remove_absolute(log_path) != OK:
		return false   # aberto por outra instância: fica como está
	for extension in ["keep", "failed", "live"]:
		var other := folder.path_join("%s.%s" % [name_base, extension])
		if _signed(other):
			DirAccess.remove_absolute(other)
	return true

# Antes de criar a sessão nova: aplica as cotas, das mais antigas para as mais novas. Devolve o que fez.
static func prune(folder: String, cap: Dictionary, now: float) -> Dictionary:
	var result := {"removed": 0, "removed_kept": 0, "active": 0, "foreign": 0, "unfinished": 0}
	if not DirAccess.dir_exists_absolute(folder):
		return result
	var pattern := RegEx.create_from_string(NAME)
	var probe := DirAccess.open(folder)
	if probe == null:
		return result
	var found := {}
	var linked := {}   # sessão com algum link: não é nossa, e nada dela é apagado
	for file in probe.get_files():
		if pattern.search(file) == null:
			continue
		var name_base := file.get_basename()
		if not found.has(name_base):
			found[name_base] = {}
		found[name_base][file.get_extension()] = true
		if probe.is_link(folder.path_join(file)):
			linked[name_base] = true
	var names := found.keys()
	names.sort()   # o nome começa pela data e hora
	var common: Array = []
	var kept: Array = []
	for name_base in names:
		var has: Dictionary = found[name_base]
		var live := folder.path_join(name_base + ".live")
		if has.has("live") and now - FileAccess.get_modified_time(live) < cap["live_s"]:
			result["active"] += 1
			continue
		if linked.has(name_base):
			result["foreign"] += 1
			continue
		var log_path := folder.path_join(name_base + ".jsonl")
		if not has.has("jsonl"):
			_remove(folder, name_base)   # marcador órfão e velho: só sai o que é reconhecido
			continue
		if not _own(log_path, name_base.right(8)):
			result["foreign"] += 1
			continue
		var ended := _ended(log_path)
		if not ended:   # o sinal de vida velho fica: a sessão pode estar suspensa, e ele sai junto com ela
			result["unfinished"] += 1
			_touch(folder.path_join(name_base + ".keep"))
		var reader := FileAccess.open(log_path, FileAccess.READ)
		var entry := {"base": name_base, "bytes": 0 if reader == null else int(reader.get_length())}
		reader = null
		if not ended or has.has("keep") or has.has("failed"):
			kept.append(entry)
		else:
			common.append(entry)
	# Sobra lugar para a sessão que vai começar, em número e em bytes.
	result["removed"] = _trim(folder, common, int(cap["common_count"]) - 1, int(cap["common_bytes"]) - int(cap["session"]))
	result["removed_kept"] = _trim(folder, kept, -1, int(cap["kept_bytes"]) - int(cap["session"]))
	return result

static func _trim(folder: String, entries: Array, most: int, budget: int) -> int:
	var total := 0
	for entry in entries:
		total += entry["bytes"]
	var left := entries.size()
	var removed := 0
	for entry in entries:
		if not (total > budget or (most >= 0 and left > most)):
			break
		if _remove(folder, entry["base"]):
			total -= entry["bytes"]
			left -= 1
			removed += 1
	return removed
