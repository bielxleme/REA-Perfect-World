extends RefCounted
# Canal com o Rea.ClientHost (protocolo rea.client 0.1.0): uma linha JSON vai, uma volta.
# O cliente não aplica regras: tudo o que mostra vem daqui.

var last_line := ""
var _pipe: FileAccess
var _pid := -1

func start(dotnet: String, host: String, scenario: String) -> bool:
	var process := OS.execute_with_pipe(dotnet, [host, scenario])
	if process.is_empty():
		return false
	_pipe = process["stdio"]
	_pid = process["pid"]
	return true

# Devolve {} se o processo não respondeu com um objeto JSON do protocolo.
func request(message: Dictionary) -> Dictionary:
	if _pipe == null:
		return {}
	_pipe.store_line(JSON.stringify(message))
	_pipe.flush()
	last_line = _pipe.get_line()
	var reply: Variant = JSON.parse_string(last_line)
	if reply is Dictionary and reply.get("protocol") == "rea.client" and reply.get("version") == "0.1.0":
		return reply
	return {}

func stop() -> void:
	if _pipe == null:
		return
	request({"op": "quit"})
	_pipe.close()
	_pipe = null
	if _pid > 0 and OS.is_process_running(_pid):
		OS.delay_msec(200)
		if OS.is_process_running(_pid):
			OS.kill(_pid)
