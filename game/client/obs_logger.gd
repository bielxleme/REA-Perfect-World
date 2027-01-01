extends Logger
# Erros do motor e de script (LOTE062-B). Só o tipo, o arquivo e a linha saem daqui: mensagem, expressão e pilha nunca
# (OBS-B06). O motor chama isto de qualquer thread; a lista é protegida e tem teto.

const MAX_PENDING := 100

var _mutex := Mutex.new()
var _pending: Array = []
var _dropped := 0   # ocorrências que não couberam na fila desde a última retirada: só o número

func _log_error(_function: String, file: String, line: int, _code: String, _rationale: String, _editor_notify: bool,
		error_type: int, _script_backtraces: Array[ScriptBacktrace]) -> void:
	_mutex.lock()
	if _pending.size() < MAX_PENDING:
		_pending.append([error_type, file, line])
	else:
		_dropped += 1
	_mutex.unlock()

# Devolve e zera a contagem do que a fila cheia descartou.
func take_dropped() -> int:
	_mutex.lock()
	var out := _dropped
	_dropped = 0
	_mutex.unlock()
	return out

func take() -> Array:
	_mutex.lock()
	var out := _pending.duplicate()
	_pending.clear()
	_mutex.unlock()
	return out
