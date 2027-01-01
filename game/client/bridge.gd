extends RefCounted
# Canal com o Rea.ClientHost (rea.client 0.2.0), sem bloquear a interface (LOTE-041-R4, P04).
# O cliente não aplica regras: tudo o que mostra vem daqui.
#
# Uma thread por conexão escreve a requisição e espera a linha de resposta; o quadro só consulta filas
# (poll). Uma requisição por vez, na ordem; a fila de espera é limitada (MAX_QUEUE). Cada requisição
# tem prazo: sem resposta, ela fica "incerta" (o Core pode tê-la aplicado). Requisição incerta nunca
# é reenviada; as que esperavam na fila são descartadas sem envio e novas são recusadas. Resposta que
# chega na tolerância (grace_ms) é aplicada como tardia (o Core é a autoridade); passada a tolerância,
# o host é encerrado e fica indisponível até uma reconexão explícita. Resposta fora do protocolo,
# fora de sequência, parcial ou fim do processo também deixam o host indisponível.

const PROTOCOL := "rea.client"
const VERSION := "0.2.0"
const MAX_QUEUE := 4
const ALIVE_CHECK_MS := 250

enum Status { STOPPED, READY, BUSY, UNCERTAIN, UNAVAILABLE }

# Estado de uma conexão; a thread só enxerga o seu. Respostas de um host antigo nunca se misturam.
class Channel:
	extends RefCounted
	var pipe: FileAccess
	var mutex := Mutex.new()
	var wake := Semaphore.new()
	var outbox: Array[String] = []
	var inbox: Array[String] = []
	var closing := false

var version := VERSION  # o cliente do espaço contínuo usa 0.3.0
var status := Status.STOPPED
var reason := ""
var last_line := ""
var timeout_ms := 5000
var grace_ms := 10000
# Contadores da conexão atual (evidência dos testes).
var sent := 0
var dropped := 0
var refused := 0
var late := 0
var last_pid := -1
# LOTE062-B: quem observa os pedidos (registro de observabilidade). Só recebe avisos; nada do que faça muda o canal.
var observer := Callable()
var _refs := 0

var _channel: Channel
var _thread: Thread
var _pid := -1
var _queue: Array[Dictionary] = []
var _current := {}
var _last_check := 0
var _reaping: Array[Dictionary] = []

func start(dotnet: String, args: PackedStringArray, fault := "") -> bool:
	_retire()
	# REA_CLIENT_FAULT só existe nos testes; vale apenas para o host criado aqui.
	if fault.is_empty():
		OS.unset_environment("REA_CLIENT_FAULT")
	else:
		OS.set_environment("REA_CLIENT_FAULT", fault)
	var process := OS.execute_with_pipe(dotnet, args)
	OS.unset_environment("REA_CLIENT_FAULT")
	sent = 0
	dropped = 0
	refused = 0
	late = 0
	if not _current.is_empty():
		_tell("abandoned", {"ref": _current["ref"], "sent": true})
	for waiting in _queue:
		_tell("abandoned", {"ref": waiting["ref"], "sent": false})
	_queue.clear()
	_current = {}
	if process.is_empty():
		status = Status.UNAVAILABLE
		reason = "o host não iniciou"
		_tell("failed", {"code": "no_start"})
		return false
	_channel = Channel.new()
	_channel.pipe = process["stdio"]
	_pid = process["pid"]
	last_pid = _pid
	_thread = Thread.new()
	_thread.start(_work.bind(_channel))
	status = Status.READY
	reason = ""
	_last_check = Time.get_ticks_msec()
	_tell("started", {})
	return true

func next_ref() -> int:
	_refs += 1
	return _refs

func _tell(what: String, data: Dictionary) -> void:
	if observer.is_valid():
		observer.call(what, data)

static func _work(channel: Channel) -> void:
	while true:
		channel.wake.wait()
		channel.mutex.lock()
		var closing := channel.closing
		var line: String = "" if channel.outbox.is_empty() else channel.outbox.pop_front()
		channel.mutex.unlock()
		if closing:
			return
		if line.is_empty():
			continue
		channel.pipe.store_line(line)
		channel.pipe.flush()
		var reply := channel.pipe.get_line()  # "" no fim do processo
		channel.mutex.lock()
		channel.inbox.append(reply)
		channel.mutex.unlock()

func ready() -> bool:
	return status == Status.READY or status == Status.BUSY

func idle() -> bool:
	return status == Status.READY and _current.is_empty() and _queue.is_empty()

func pending() -> int:
	return _queue.size() + (0 if _current.is_empty() else 1)

# Enfileira; false se recusada (host incerto ou indisponível, ou fila cheia). Nunca bloqueia.
func submit(message: Dictionary, tag: String, timeout := -1) -> bool:
	var ref := next_ref()
	if not ready() or _queue.size() >= MAX_QUEUE:
		refused += 1
		_tell("refused", {"ref": ref, "message": message})
		return false
	_queue.append({"line": JSON.stringify(message), "tag": tag, "timeout": timeout if timeout > 0 else timeout_ms, "ref": ref})
	_tell("queued", {"ref": ref, "message": message})
	_dispatch()
	return true

func _dispatch() -> void:
	if status != Status.READY or not _current.is_empty() or _queue.is_empty():
		return
	var next: Dictionary = _queue.pop_front()
	sent += 1
	_current = {"tag": next["tag"], "seq": sent, "deadline": Time.get_ticks_msec() + int(next["timeout"]), "uncertain": false, "ref": next["ref"]}
	status = Status.BUSY
	_channel.mutex.lock()
	_channel.outbox.append(next["line"])
	_channel.mutex.unlock()
	_channel.wake.post()
	_tell("sent", {"ref": next["ref"], "seq": sent})

# Chamado a cada quadro. Devolve o que aconteceu:
# {kind: reply, tag, reply, late} | {kind: uncertain, tag} | {kind: dropped, tag} | {kind: unavailable, reason}
func poll() -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	_reap()
	if _channel == null or status == Status.UNAVAILABLE or status == Status.STOPPED:
		return out
	_channel.mutex.lock()
	var lines := _channel.inbox.duplicate()
	_channel.inbox.clear()
	_channel.mutex.unlock()
	for line: String in lines:
		var reply := _parse(line)
		if not reply.is_empty() and reply["seq"] == 0 and not reply["ok"]:  # cenário recusado na partida
			_fail(out, "o Core recusou o cenário: %s" % reply.get("error", {}).get("code", "?"), "scenario_refused")
			return out
		if _current.is_empty() or reply.is_empty() or reply["seq"] != _current["seq"]:
			_fail(out, "o Core encerrou durante a requisição" if line.is_empty() else "resposta fora do protocolo",
				"ended_during_request" if line.is_empty() else "protocol")
			return out
		last_line = line
		var was_late: bool = _current["uncertain"]
		if was_late:
			late += 1
		out.append({"kind": "reply", "tag": _current["tag"], "reply": reply, "late": was_late})
		_tell("reply", {"ref": _current["ref"], "reply": reply, "late": was_late})
		_current = {}
		status = Status.READY
	var now := Time.get_ticks_msec()
	if status == Status.BUSY and now >= int(_current["deadline"]):
		_current["uncertain"] = true
		status = Status.UNCERTAIN
		reason = "sem resposta no prazo; resultado incerto"
		_drop(out)
		out.append({"kind": "uncertain", "tag": _current["tag"]})
		_tell("uncertain", {"ref": _current["ref"]})
	elif status == Status.UNCERTAIN and now >= int(_current["deadline"]) + grace_ms:
		_fail(out, "o Core não respondeu na tolerância", "no_reply")
		return out
	if status == Status.READY and now - _last_check >= ALIVE_CHECK_MS:
		_last_check = now
		if not OS.is_process_running(_pid):
			_fail(out, "o Core encerrou", "ended")
			return out
	_dispatch()
	return out

func _parse(line: String) -> Dictionary:
	var json := JSON.new()  # instância: linha inválida não vai para o log de erros
	if json.parse(line) != OK:
		return {}
	var reply: Variant = json.data
	if reply is Dictionary and reply.get("protocol") == PROTOCOL and reply.get("version") == version \
			and reply.get("seq") is float and reply.get("ok") is bool:
		reply["seq"] = int(reply["seq"])
		return reply
	return {}

func _drop(out: Array[Dictionary]) -> void:
	for waiting in _queue:
		dropped += 1
		out.append({"kind": "dropped", "tag": waiting["tag"]})
		_tell("dropped", {"ref": waiting["ref"]})
	_queue.clear()

func _fail(out: Array[Dictionary], why: String, code := "other") -> void:
	if not _current.is_empty() and not _current["uncertain"]:
		out.append({"kind": "uncertain", "tag": _current["tag"]})
		_tell("uncertain", {"ref": _current["ref"]})
	_current = {}
	_drop(out)
	status = Status.UNAVAILABLE
	reason = why
	out.append({"kind": "unavailable", "reason": why})
	_tell("failed", {"code": code})
	_retire()

# Encerra o processo e solta a thread sem esperar por ela: a coleta é feita em _reap().
func _retire() -> void:
	if _pid > 0 and OS.is_process_running(_pid):
		OS.kill(_pid)
	if _channel != null:
		_channel.mutex.lock()
		_channel.closing = true
		_channel.mutex.unlock()
		_channel.wake.post()
		_reaping.append({"thread": _thread, "channel": _channel})
	_channel = null
	_thread = null
	_pid = -1

func _reap() -> void:
	for entry in _reaping.duplicate():
		var thread: Thread = entry["thread"]
		if not thread.is_alive():
			thread.wait_to_finish()
			entry["channel"].pipe.close()
			_reaping.erase(entry)

func reaping() -> int:
	return _reaping.size()

# Saída do jogo: pede "quit" se o host está livre (até 500 ms) e encerra. Espera a thread no máximo
# 2 s; é o único ponto em que o quadro pode parar, e só ao fechar.
func stop() -> void:
	if idle():
		submit({"op": "quit"}, "quit", 500)
		var until := Time.get_ticks_msec() + 500
		while status == Status.BUSY and Time.get_ticks_msec() < until:
			OS.delay_msec(5)
			poll()
	_retire()
	var limit := Time.get_ticks_msec() + 2000
	while not _reaping.is_empty() and Time.get_ticks_msec() < limit:
		OS.delay_msec(5)
		_reap()
	status = Status.STOPPED
