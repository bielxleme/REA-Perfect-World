extends "res://hud_autoplay.gd"
# --suite observability (LOTE062-B; cenário padrão da região; requer --saves, --obs on e --obs-dir): o registro local de ponta
# a ponta. Confere o que foi gravado contra uma contagem feita aqui, à parte, sobre as mesmas respostas do Core; provoca as
# sete falhas do host, marcações, recusas, foco, falta de entrada, dados falsos, rotação, saturação e falha de escrita.
# Cada parte grava em uma subpasta própria de --obs-dir; a sessão principal é copiada para <relatório>.obs.jsonl.

const ObsLog := preload("res://obs_log.gd")
const CANARIES := ["fulano", "example.com", "Users", "segredo"]

var obs_extra := {}
var _obs_seen := {}    # "tipo" ou "others:tipo" -> quantos vieram nas respostas
var _obs_refused: Array = []
var _obs_moves := {}    # pedido só de direção na fila -> quantos comandos
var _obs_moves_sent := 0
# Cada execução grava em pastas novas: uma repetição sobre os mesmos artefatos não enxerga as sessões da anterior.
var _run_id := "r%d-%d" % [int(Time.get_unix_time_from_system()), OS.get_process_id()]

func _extra() -> Dictionary:
	var base := super()
	base["observability"] = obs_extra
	return base

func _suite(suite: String) -> void:
	match suite:
		"observability":
			await _obs_suite()
		"observability-kill":
			await _obs_kill()
		"observability-bench":
			await _obs_bench()
		"observability-blocked":
			await _obs_blocked()
		_:
			await super(suite)

func _obs() -> Node:
	return main.obs

func _folder(name: String) -> String:
	var run := str(main.options["obs-dir"]).path_join(_run_id)
	DirAccess.make_dir_recursive_absolute(run)
	return run.path_join(name)

# Aberto com uma pasta de registro impossível (--obs-dir é um arquivo): o jogo abre, avisa na tela e segue (OBS-B08).
func _obs_blocked() -> void:
	await _sync()
	await _frames(5)
	_expect(_obs() != null and _obs().writer == null, "registro desligado desde a abertura")
	_expect(main.messages.count("Registro desligado: falha de escrita") == 1, "um aviso na tela: %s" % [main.messages])
	_tap(KEY_F10)
	await _frames(3)
	_expect(main.messages.has("Registro indisponível: marca não gravada") and _obs()._toast.visible, "F10 avisa que está indisponível")
	await _act("target-nearest")
	_expect(main.bridge.ready() and main.entity(main.hero_id)["target"] != null, "o jogo segue")

# Medição, não teste (OBS-B07): o mesmo roteiro com o registro ligado (--obs on) ou sem ele; o relatório guarda memória estática,
# tempo de processamento e resposta do Core. Com --walk-seconds, mede antes os registros de uma caminhada reta (CA06).
func _obs_bench() -> void:
	await _sync()
	var out := {"on": _obs() != null and _obs().writer != null}
	var seconds := int(main.options.get("walk-seconds", "0"))
	if seconds > 0 and out["on"]:
		await _frames(3)
		var before: int = _obs().writer.count
		var started := Time.get_ticks_msec()
		_key(KEY_W, true)
		await _frames(2)
		while Time.get_ticks_msec() - started < seconds * 1000:
			await _ticks(1)
		_key(KEY_W, false)
		await _frames(2)
		await _ticks(1)
		await _sync()
		out["walk"] = {"seconds": seconds, "records": _obs().writer.count - before}
	var memory: Array[float] = []
	var process: Array[float] = []
	main.advance_ms.clear()
	var began := Time.get_ticks_msec()
	for turn in 12:
		for key in [KEY_D, KEY_A]:
			await _hold([key], 60)
			memory.append(Performance.get_monitor(Performance.MEMORY_STATIC) / 1048576.0)
			process.append(Performance.get_monitor(Performance.TIME_PROCESS) * 1000.0)
		await _act("target-nearest")
		await _act("attack")
	out["script_ms"] = Time.get_ticks_msec() - began
	out["memory_mib"] = main.ObsSession.stats(memory)
	out["process_ms"] = main.ObsSession.stats(process)
	out["ipc_ms"] = main.ObsSession.stats(main.advance_ms)
	obs_extra["bench"] = out

# Joga e grava até ser encerrado de fora (test_obs_report.py mata o processo): o registro tem de continuar legível.
func _obs_kill() -> void:
	print("observability-kill: gravando")
	for i in 600:
		await _act("attack")
		if i % 10 == 0:
			_tap(KEY_F10)
	_expect(false, "ninguém encerrou o processo")

func _text() -> String:
	_obs().writer.flush()
	return FileAccess.get_file_as_string(_obs().writer.path())

func _records(path := "") -> Array:
	var text := _text() if path.is_empty() else FileAccess.get_file_as_string(path)
	var out: Array = []
	for line in text.split("\n", false):
		var parsed: Variant = JSON.parse_string(line)
		_expect(parsed is Dictionary and parsed.has("k"), "linha JSON válida")
		if parsed is Dictionary:
			out.append(parsed)
	return out

func _of(records: Array, kind: String) -> Array:
	return records.filter(func(r): return r["k"] == kind)

# Contagem independente: olha as respostas antes de repassá-las ao registro.
func _counter(what: String, data: Dictionary) -> void:
	if what == "queued" and data["message"].get("op") == "advance":
		var cmds: Array = data["message"].get("commands", [])
		if not cmds.is_empty() and cmds.all(func(c): return c["type"] in ["steer", "stop"]):
			_obs_moves[data["ref"]] = cmds.size()
	elif what == "sent":
		_obs_moves_sent += int(_obs_moves.get(data["ref"], 0))
	elif what == "reply" and data["reply"].get("ok", false):
		for event in data["reply"].get("events", []):
			var mine: bool = main.hero_id in [event.get("entity"), event.get("target"), event.get("by")]
			var key: String = event["type"] if mine else "others:" + event["type"]
			_obs_seen[key] = int(_obs_seen.get(key, 0)) + 1
		for item in data["reply"].get("rejected", []):
			_obs_refused.append(item["code"])
	if _obs() != null:
		_obs().on_bridge(what, data)

func _begin(name: String) -> void:
	await _sync()
	_expect(_obs().start(_folder(name)), "sessão de registro em " + name)
	_obs_seen = {}
	_obs_refused = []
	_obs_moves_sent = 0

func _act(type: String, extra := {}) -> void:
	main.command(type, extra)
	await _ticks(1)
	await _sync()

func _obs_suite() -> void:
	print("observability: início")
	_expect(_obs() != null and _obs().writer != null and _obs().is_inside_tree(), "registro montado com --obs on")
	if _obs() == null or _obs().writer == null:
		return
	await _until(_idle)
	await _sync()
	_writer_units()
	main.bridge.observer = _counter
	await _obs_main()
	await _obs_privacy()
	_obs_folders()
	await _obs_faults()
	await _obs_independence()
	await _obs_limits()
	_obs_marks()
	_obs_error_counts()
	await _obs_saturation()
	await _obs_confirmation()
	await _sync()
	_obs_bundle()
	print("observability: ", JSON.stringify(obs_extra))

# Os registros do jogo que test_obs_report.py confere vão num só arquivo, declarado como saída da etapa: o checkpoint da CI
# o sela, e a conferência não lê nada solto na pasta. As pastas excluídas são montagens da suíte, não sessões do jogo.
func _obs_bundle() -> void:
	var run := str(main.options["obs-dir"]).path_join(_run_id)
	var sessions := {}
	for folder in DirAccess.get_directories_at(run):
		if folder in ["rotacao", "unidade", "alheia", "pastas"]:
			continue
		for file in DirAccess.get_files_at(run.path_join(folder)):
			if file.ends_with(".jsonl"):
				sessions["%s/%s" % [folder, file]] = FileAccess.get_file_as_string(run.path_join(folder).path_join(file))
	obs_extra["bundled_sessions"] = sessions.size()
	var out := FileAccess.open(str(main.options["report"]) + ".logs.json", FileAccess.WRITE)
	_expect(out != null and sessions.size() >= 6, "pacote dos registros: %d sessões" % sessions.size())
	if out != null:
		out.store_string(JSON.stringify({"schema": ObsLog.SCHEMA, "sessions": sessions}))
		out.close()

# ---------------------------------------------------------------- pastas: o registro nunca entra no repositório

# Junção no Windows (não pede privilégio); link simbólico nos demais sistemas.
func _link(link: String, target: String) -> bool:
	if OS.get_name() == "Windows":
		return OS.execute("cmd.exe", ["/c", "mklink", "/J", link.replace("/", "\\"), target.replace("/", "\\")]) == 0
	return DirAccess.open(target).create_link(target, link) == OK

# --obs-dir chega com o separador de quem chamou (a CI usa "\"); o registro devolve sempre "/". Só o separador se equipara.
func _same(a: String, b: String) -> bool:
	return a.replace("\\", "/").to_lower().trim_suffix("/") == b.replace("\\", "/").to_lower().trim_suffix("/")

func _obs_folders() -> void:
	print("observability: pastas recusadas")
	var obs := _obs()
	var base := _folder("pastas")
	var repo := base.path_join("repositorio")   # cópia de trabalho de mentira, reconhecida pela marca
	var outside := base.path_join("fora")
	for folder in [repo.path_join("game"), repo.path_join("history"), outside]:
		DirAccess.make_dir_recursive_absolute(folder)
	FileAccess.open(repo.path_join("game/Rea.slnx"), FileAccess.WRITE).close()
	var links := {
		base.path_join("para-dentro"): repo.path_join("history"),
		base.path_join("em-cadeia"): base.path_join("para-dentro"),
		repo.path_join("para-fora"): outside,
		base.path_join("legitimo"): outside,
	}
	for link in links:
		_expect(_link(link, links[link]), "link criado: " + link.get_file())
	var refused: Array[String] = [
		"", "relativa", "res://obs", ProjectSettings.globalize_path("res://x/y"), "//localhost/c$/obs", "\\\\?\\" + base,
		repo, repo + "/", repo.to_upper(), repo.path_join("history/nova/mais"), repo.path_join("./history"),
		outside.path_join("../repositorio/history"), repo.path_join("history."), repo.path_join("history::$INDEX_ALLOCATION"),
		base.path_join("para-dentro"), base.path_join("para-dentro/sub"), base.path_join("em-cadeia/sub"), repo.path_join("para-fora"),
	]
	if FileAccess.file_exists(ProjectSettings.globalize_path("res://").path_join("../Rea.slnx")):   # no repositório de verdade
		refused.append_array(["res://..", "res://../../history", ProjectSettings.globalize_path("res://").path_join("../..")])
	for folder in refused:
		_expect(obs.safe_folder(folder).is_empty(), "pasta recusada: \"%s\" -> \"%s\"" % [folder, obs.safe_folder(folder)])
	obs_extra["refused_folders"] = refused.size()
	_expect(_same(obs.safe_folder(outside), outside) and _same(obs.safe_folder(outside.path_join("nova")), outside.path_join("nova")),
		"pasta de fora aceita: \"%s\"" % obs.safe_folder(outside))
	_expect(_same(obs.safe_folder(base.path_join("legitimo/nova")), outside.path_join("nova")),
		"um link legítimo vale o destino físico: \"%s\"" % obs.safe_folder(base.path_join("legitimo/nova")))
	for folder in [repo.path_join("history"), base.path_join("para-dentro"), ProjectSettings.globalize_path("res://obs-proibido")]:
		_expect(not obs.start(folder) and obs.writer == null, "registro não abre em " + folder)
	_expect(DirAccess.get_files_at(repo.path_join("history")).is_empty()
		and not DirAccess.dir_exists_absolute(ProjectSettings.globalize_path("res://obs-proibido")), "nada é gravado no repositório")
	_expect(obs.start(base.path_join("legitimo")) and _same(obs.writer.directory, outside), "grava no destino conferido")
	obs.close()
	_expect(DirAccess.get_files_at(outside).size() >= 1, "o registro foi para fora")
	for link in links:
		_expect(DirAccess.remove_absolute(link) == OK, "link removido: " + link.get_file())
	_expect(DirAccess.dir_exists_absolute(outside) and DirAccess.dir_exists_absolute(repo.path_join("history")), "os destinos ficam")

# ---------------------------------------------------------------- fila e catálogo de erros cheios

# Entrega ao coletor como o motor faz; a mensagem falsa não pode aparecer em lugar nenhum.
func _error(line: int) -> void:
	_obs()._logger._log_error("segredo", "res://region.gd", line, "segredo", "fulano@example.com", false, 1, [] as Array[ScriptBacktrace])

func _lost(records: Array, reason: String) -> int:
	var total := 0
	for record in _of(records, "loss"):
		if record["category"] == "err" and record["reason"] == reason:
			total += int(record["dropped"])
	return total

func _occurrences(records: Array, line: int) -> int:
	var total := 0
	for record in _of(records, "err"):
		if int(record["line"]) == line:
			total += int(record["repeat"])
	return total

func _obs_saturation() -> void:
	print("observability: fila e catálogo de erros")
	_obs().limits = {}
	_expect(_obs().start(_folder("erros")), "registro para a saturação dos erros")
	await _sync()
	var obs := _obs()
	# Fila: 150 ocorrências antes de uma retirada. Tudo aqui é síncrono, sem quadro no meio.
	for i in 150:
		_error(10)
	_expect(obs._logger._pending.size() == obs._logger.MAX_PENDING, "a fila não passa do teto: %d" % obs._logger._pending.size())
	obs._errors()
	obs._write_agg()
	obs._write_loss(ObsLog.Level.IMPORTANT)
	var records := _records()
	_expect(_occurrences(records, 10) == 100 and _lost(records, "queue_full") == 50,
		"registradas mais perdidas na fila: %d + %d de 150" % [_occurrences(records, 10), _lost(records, "queue_full")])
	_expect(_lost(records, "catalog_full") == 0, "catálogo ainda com espaço")
	# Catálogo: mais 250 erros diferentes, em retiradas que cabem na fila. Entram 199; 51 ficam de fora.
	for i in 250:
		_error(1000 + i)
		if i % 50 == 49:
			obs._errors()
	_error(10)     # um já acompanhado continua contado
	_error(1249)   # um de fora é contado de novo como perdido
	obs._errors()
	obs._write_agg()
	obs._write_loss(ObsLog.Level.IMPORTANT)
	records = _records()
	_expect(obs._repeats.size() == obs.CATALOG_MAX and obs.errors == obs.CATALOG_MAX, "o catálogo não passa do teto: %d" % obs._repeats.size())
	_expect(_lost(records, "catalog_full") == 52, "perdidas no catálogo: %d" % _lost(records, "catalog_full"))
	_expect(_lost(records, "queue_full") == 50 and _occurrences(records, 10) == 101, "nada informado duas vezes")
	_expect(not _text().contains("segredo") and not _text().contains("fulano"), "a perda é só um número")
	obs_extra["errors_lost"] = {"queue_full": _lost(records, "queue_full"), "catalog_full": _lost(records, "catalog_full")}
	# O que se perde no último instante também é informado no encerramento.
	for i in 103:
		_error(10)
	var path: String = obs.writer.path()
	obs.close()
	_expect(_lost(_records(path), "queue_full") == 53, "perdas do último instante no encerramento")
	_expect(int(_records(path)[-1]["errors"]) == obs.CATALOG_MAX, "o encerramento não conta repetições nem perdas como erros")

# ---------------------------------------------------------------- confirmação do F10 (GOV-062B-01) e ajuda

func _toast_is(text: String) -> bool:
	var obs := _obs()
	return obs._toast != null and obs._toast.visible and obs._toast_label.text == text

func _f10(expected: String, label: String) -> void:
	await _wait_ms(1100)   # marcas a menos de 1 s são ignoradas
	_tap(KEY_F10)
	await _frames(3)
	_expect(_toast_is(expected), "%s: aviso \"%s\", veio \"%s\"" % [label, expected, _obs()._toast_label.text if _obs()._toast != null else ""])

func _obs_confirmation() -> void:
	print("observability: confirmação do F10")
	var history: Node = _hud().history
	var original: Vector2i = main.get_tree().root.size
	_obs().limits = {}
	_expect(_obs().start(_folder("aviso")), "registro para a confirmação")
	await _sync()
	# Mínimo e área útil maximizada comum: o aviso cabe e não cobre o estado do herói, o minimapa nem o alvo.
	for size: Vector2i in [Vector2i(800, 576), Vector2i(1920, 991)]:
		await _at_size(size)
		await _act("target-nearest")
		await _wait_ms(1100)
		_tap(KEY_F10)
		await _frames(4)
		_expect(_obs()._toast != null and _obs()._toast.visible, "%s: o F10 mostra o aviso próprio" % size)
		if _obs()._toast == null:   # sem o aviso não há o que medir: reprova acima em vez de parar num erro de script
			await _at_size(original)
			return
		var area: Rect2 = _obs()._toast.get_global_rect()
		_expect(main.get_viewport().get_visible_rect().encloses(area), "%s: o aviso cabe na tela: %s" % [size, area])
		var parts_near: Array = [_hud().vitals, main.minimap.window if main.minimap != null else null, main.target_panel].filter(func(p): return p != null and p.is_visible_in_tree())
		_expect(not parts_near.is_empty(), "%s: há painéis para comparar" % size)
		for part in parts_near:
			_expect(not area.intersects(part.get_global_rect()), "%s: o aviso não cobre %s: %s / %s" % [size, part.name, area, part.get_global_rect()])
	await _at_size(original)
	_expect(_obs().start(_folder("aviso-estados")), "sessão nova para os estados")

	history.fold(false)
	await _f10("Marca 1 registrada", "histórico aberto")
	history.fold(true)
	var criticals: Array = _hud().criticals.duplicate()
	var refusals: Array = _hud().refusals.duplicate(true)
	await _f10("Marca 2 registrada", "histórico recolhido")
	_expect(history.collapsed and not history.body.visible, "o histórico continua recolhido")
	_expect(_hud().criticals == criticals and _hud().refusals == refusals, "nada nos alertas")
	var parts: Array = [_obs()._toast] + _obs()._toast.find_children("*", "Control", true, false)
	_expect(parts.all(func(c: Control): return c.mouse_filter == Control.MOUSE_FILTER_IGNORE and c.focus_mode == Control.FOCUS_NONE),
		"o aviso ignora mouse e foco")
	await _act("target-nearest")
	await _act("attack")
	_expect(main.bridge.ready() and main.entity(main.hero_id)["target"] != null, "combate e controles seguem com o aviso na tela")
	await _wait_ms(_obs().TOAST_MS + 200)
	_expect(not _obs()._toast.visible, "o aviso some sozinho")
	history.fold(false)

	_obs().limits = {"session": 900, "reserve": 100, "tail": 600}
	_expect(_obs().start(_folder("aviso-cheio")), "registro sem espaço para marcas")
	await _f10("Registro cheio: marca não gravada", "saturado")
	_obs().limits = {}
	_expect(_obs().start(_folder("aviso-quebra")), "registro para a falha na marca")
	await _wait_ms(1100)
	_obs().writer.fail_next = true   # falha exatamente na linha da marca
	_tap(KEY_F10)
	await _frames(3)
	_expect(_toast_is("Falha de escrita: marca não gravada"), "falha de escrita: %s" % _obs()._toast_label.text)
	var blocked := _folder("aviso-bloqueado")
	FileAccess.open(blocked, FileAccess.WRITE).store_line("x")
	_obs().start(blocked)
	await _f10("Registro indisponível: marca não gravada", "indisponível")
	_expect(_obs().help_text().contains("indisponível"), "a ajuda diz que está indisponível")
	_obs().close()
	var chosen: String = main.options["obs"]
	main.options["obs"] = "off"
	await _f10("Registro desativado: marca não gravada", "desligado")
	_expect(_obs().help_text().contains("desativado"), "a ajuda diz que está desativado")
	main.options["obs"] = chosen

	var help: String = _obs().help_text()
	_expect(help.contains("F10 marca um problema") and help.contains("só neste computador") and help.contains("--obs off"), "ajuda: %s" % help)
	var folder: String = main.options["obs-dir"]
	main.options.erase("obs-dir")
	help = _obs().help_text()
	_expect(help.contains("%APPDATA%/") and help.contains("/obs.") and not help.contains("/Users/"), "a pasta padrão sem o nome do usuário: %s" % help)
	main.options["obs-dir"] = folder

# ---------------------------------------------------------------- sessão principal: correlação, agregação, marcas, estado

func _obs_main() -> void:
	print("observability: sessão principal")
	await _begin("principal")
	var first := _records()
	_expect(first[0]["k"] == "session.start" and first[0]["schema"] == "rea.obs/1" and first[0]["n"] == 1, "cabeçalho primeiro")
	_expect(first[0]["scenario"] == "region-crafting-scenario.json" and first[0]["contract"] == "0.18.0", "cenário distribuído reconhecido")

	# Andar em linha reta não gera registro por tique: só o começo e o fim, cada um com a resposta.
	await _frames(3)   # os estados iniciais já gravados
	var before: int = _obs().writer.count
	await _hold([KEY_W], 150)
	var walked: int = _obs().writer.count - before
	obs_extra["records_walking_150_ticks"] = walked
	_expect(walked <= 6, "andando 150 ticks: %d registros" % walked)
	var moves := _of(_records(), "req").filter(func(r): return r.has("cmds") and r["cmds"].any(func(c): return c["type"] == "steer"))
	_expect(not moves.is_empty() and moves[0]["q"] > 0 and moves[0]["cmds"][0].has("heading"), "a direção é registrada uma vez")

	# Direções trocadas em rajada são fundidas: contadas, no contexto, e a última gravada com a resposta.
	_key(KEY_W, true)
	await _frames(2)
	await _ticks(2)
	for key in [KEY_D, KEY_A, KEY_S, KEY_D, KEY_A, KEY_D]:
		_key(key, true)
		await _frames(2)   # a tecla só vale depois de um quadro; o tique leva a nova direção ao Core
		await _ticks(1)
		_key(key, false)
		await _frames(2)
		await _ticks(1)
	_key(KEY_W, false)
	await _frames(2)
	await _ticks(1)
	await _sync()
	await _wait_ms(400)
	_obs()._write_agg()
	var burst := _records()
	var merged := 0
	for record in _of(burst, "agg"):
		merged += int(record["moves_merged"])
	obs_extra["moves_merged"] = merged
	_expect(merged > 0, "rajada de direções: %d fundidas" % merged)
	var written := 0
	for record in _of(burst, "req"):
		if record.has("cmds") and record["cmds"].all(func(c): return c["type"] in ["steer", "stop"]):
			written += record["cmds"].size()
	_expect(written + merged == _obs_moves_sent, "direção gravada ou fundida, nunca as duas: %d + %d de %d" % [written, merged, _obs_moves_sent])
	var steered := _of(burst, "req").filter(func(r): return r.has("cmds") and r["cmds"].any(func(c): return c["type"] in ["steer", "stop"]))
	var answered := _of(burst, "res").map(func(r): return int(r["r"]))
	_expect(steered.all(func(r): return int(r["r"]) in answered), "toda direção gravada tem resposta")

	# Recusas do Core, com o índice e o tipo do comando.
	await _act("attack")
	await _act("use", {"uid": "nada"})
	await _act("equip", {"uid": "nada", "slot": "weapon"})
	await _act("collect", {"drop": "nada"})
	await _act("talk", {"npc": "nada"})
	await _act("abandon", {"quest": "nada"})
	await _act("cancel")
	await _act("learn", {"offer": "nada"})
	await _act("buy", {"offer": "nada", "quantity": 1, "request": 1})
	await _act("craft", {"recipe": "nada", "quantity": 1, "request": 1})
	await _act("cast", {"skill": "nada"})
	var logged: Array = []
	for record in _of(_records(), "res"):
		for item in record.get("rejected", []):
			logged.append(item["code"])
			_expect(item.has("i") and item["type"] != "other", "recusa com índice e tipo")
	var distinct := {}
	for code in _obs_refused:
		distinct[code] = true
	obs_extra["refusal_codes"] = distinct.keys()
	_expect(distinct.size() >= 5, "recusas provocadas: %s" % [distinct.keys()])
	_expect(logged == _obs_refused, "toda recusa do Core está no registro: %s / %s" % [logged, _obs_refused])

	# Alvo, ataque e criaturas: acontecimentos individuais do herói, contagem para os demais.
	await _act("target-nearest")
	for i in 6:
		await _act("attack")
		await _ticks(20)
		await _sync()

	# Salvar e carregar: sem nome de slot no registro.
	_tap(KEY_F5, true)
	await _sync()
	_tap(KEY_F9)
	await _sync()
	await _frames(3)
	var saved := _of(_records(), "res").filter(func(r): return r["op"] in ["save", "load"])
	_expect(saved.size() == 2 and saved.all(func(r): return r["status"] == "accepted"), "salvar e carregar confirmados: %s" % [saved])
	_expect(not _text().contains("\"slot\""), "nenhum campo de slot")

	# F10: jogando, pausado e com janela aberta.
	_tap(KEY_F10)
	await _frames(3)
	# Lido sem descarregar: a marca tem de chegar ao disco na hora, não na descarga periódica (processo morto não perde).
	_expect(FileAccess.get_file_as_string(_obs().writer.path()).contains("\"k\":\"mark\""), "a marca já está no disco")
	_tap(KEY_F10)   # segunda no mesmo segundo: ignorada
	await _frames(3)
	await _wait_ms(1100)
	_tap(KEY_P)
	await _frames(3)
	_tap(KEY_F10)
	await _frames(3)
	_tap(KEY_P)
	await _frames(3)
	await _wait_ms(1100)
	_tap(KEY_I)
	await _frames(3)
	_tap(KEY_F10)
	await _frames(3)
	_tap(KEY_I)
	await _frames(3)
	var marks := _of(_records(), "mark")
	_expect(marks.size() == 3, "três marcas: %d" % marks.size())
	if marks.size() == 3:
		_expect(int(marks[0]["id"]) == 1 and marks[0]["hp"] > 0 and marks[0]["tick"] >= 0 and marks[0]["window"] == "none", "marca jogando: %s" % marks[0])
		_expect("paused" in marks[1]["flags"], "marca pausado: %s" % [marks[1]["flags"]])
		_expect(marks[2]["window"] == "inventory", "marca com o inventário: %s" % marks[2]["window"])
		_expect(int(marks[0]["context"]) > 0, "a primeira marca leva o contexto agregado")
	var context := _of(_records(), "ctx")
	_expect(not context.is_empty() and context[0]["for"] == "mark" and not context[0]["items"].is_empty(), "contexto da marca")
	for i in range(1, context.size()):
		var previous: int = int(context[i - 1]["t"])
		_expect(context[i]["items"].all(func(item): return int(item["t"]) >= previous), "item do contexto não se repete")
	_expect(marks.all(func(m): return m["cut"] == false), "contexto sem corte")
	_expect(FileAccess.file_exists(_obs().writer.path("keep")), "sessão marcada entra na cota própria")
	_expect(main.messages.any(func(m): return m.begins_with("Marca 3")), "confirmação na tela")
	_expect(main.paused == false, "o jogo voltou da pausa")

	# Recusa no próprio cliente (jogo pausado): o pedido não chega à ponte e mesmo assim fica registrado.
	_tap(KEY_P)
	await _frames(3)
	_expect(not main.command("attack"), "pausado: o cliente recusa o pedido")
	_tap(KEY_P)
	await _frames(3)
	var local := _of(_records(), "res").filter(func(r): return r["status"] == "not_sent")
	_expect(local.size() == 1 and local[0]["code"] == "BUSY", "recusa local registrada: %s" % [local])
	if local.size() == 1:
		var asked := _of(_records(), "req").filter(func(r): return r["r"] == local[0]["r"])
		_expect(asked.size() == 1 and asked[0]["cmds"][0]["type"] == "attack" and int(asked[0]["q"]) == 0, "com o pedido, sem número no Core")

	# Foco, minimização e falta de entrada (30 s no jogo; 1 s aqui).
	await _obs_focus()
	_tap(KEY_SHIFT)   # o passo de foco pode passar de 1 s: o prazo curto conta a partir de uma entrada recente
	await _frames(3)
	_obs().idle_ms = 1000
	var pressed: int = _obs()._last_input
	await _wait_ms(1500)
	var idle := _of(_records(), "input.idle")
	_expect(not idle.is_empty() and idle[-1]["value"] and int(idle[-1]["since"]) >= pressed and int(idle[-1]["t"]) - int(idle[-1]["since"]) < 2000,
		"sem entrada depois do prazo: %s" % [idle])
	_tap(KEY_F6)
	await _frames(3)
	idle = _of(_records(), "input.idle")
	_expect(not idle.is_empty() and not idle[-1]["value"], "a entrada encerra o intervalo")
	_obs().idle_ms = 30000

	# Erro do motor: tipo, arquivo e linha; nunca a mensagem.
	push_error("segredo fulano@example.com C:/Users/fulano")
	push_error("segredo fulano@example.com C:/Users/fulano")
	await _frames(3)
	var errors := _of(_records(), "err")
	_expect(errors.size() >= 1 and errors[0]["type"] == "error" and errors[0]["file"] == "engine", "erro registrado sem mensagem: %s" % [errors])

	# Reconciliação: individuais + agregados == o que as respostas trouxeram.
	await _sync()
	_obs()._write_agg()
	_obs()._write_perf()
	var records := _records()
	var hero: String = main.hero_id
	var counted := {}
	for record in _of(records, "evt"):
		var mine: bool = hero in [record["entity"], record.get("target"), record.get("by")]
		var key: String = record["type"] if mine else "others:" + record["type"]
		counted[key] = int(counted.get(key, 0)) + 1
	for record in _of(records, "agg"):
		for key in record["counts"]:
			counted[key] = int(counted.get(key, 0)) + int(record["counts"][key])
	var total := 0
	for key in _obs_seen:
		total += _obs_seen[key]
		_expect(int(counted.get(key, 0)) == _obs_seen[key], "reconciliação %s: %d no registro, %d nas respostas" % [key, int(counted.get(key, 0)), _obs_seen[key]])
	_expect(counted.size() == _obs_seen.size() and total > 0, "nenhum acontecimento a mais nem a menos (%d)" % total)
	obs_extra["events_observed"] = total
	obs_extra["event_types"] = _obs_seen.keys()
	_expect(_of(records, "evt").all(func(r): return r["type"] != "other"), "nenhum acontecimento fora da lista")
	_expect(_of(records, "loss").is_empty(), "sem perdas na sessão principal")
	var perf := _of(records, "perf")
	_expect(not perf.is_empty() and perf[-1]["frame_ms"]["n"] > 0 and perf[-1]["ipc_ms"]["n"] > 0 and perf[-1].has("self_ms"), "resumo de desempenho")
	_expect(records.map(func(r): return int(r["n"])) == range(1, records.size() + 1), "linhas numeradas sem buraco")
	obs_extra["main_session_records"] = records.size()

	_tap(KEY_F1)
	await _frames(3)
	_expect(_hud()._help_label.text.contains("F10 marca um problema"), "a ajuda mostra o atalho")
	_tap(KEY_F1)
	await _frames(3)

	# Encerra e guarda uma cópia com nome fixo para o verificador em Python.
	var log_path: String = _obs().writer.path()
	_obs().close()
	_expect(not FileAccess.file_exists(log_path.get_basename() + ".live"), "sinal de vida removido no fim")
	var closed := _records(log_path)
	_expect(closed[-1]["k"] == "session.end" and closed[-1]["end"] == "normal" and int(closed[-1]["marks"]) == 3, "encerramento normal")
	_expect(DirAccess.copy_absolute(log_path, str(main.options["report"]) + ".obs.jsonl") == OK, "cópia da sessão principal")

# ---------------------------------------------------------------- privacidade

func _obs_privacy() -> void:
	print("observability: privacidade")
	await _begin("privacidade")
	var obs := _obs()
	# Passa no padrão de caracteres, mas não é do cenário distribuído: sai como apelido.
	_expect(obs.ident("fulano-segredo").begins_with("id#") and obs.ident("fulano-segredo") == obs.ident("fulano-segredo"), "apelido estável")
	_expect(obs.ident(main.hero_id) == main.hero_id, "identificador do cenário distribuído como está")
	var message := {"op": "command", "slot": "slot-fulano", "command": {"type": "fulano@example.com", "entity": "hero",
		"target": "C:/Users/fulano", "item": "fulano-segredo", "x": "fulano"}, "extra": "segredo"}
	obs.on_bridge("queued", {"ref": 900001, "message": message})
	obs.on_bridge("sent", {"ref": 900001, "seq": 1})
	obs.on_bridge("reply", {"ref": 900001, "late": false, "reply": {"ok": false, "error": {"code": "fulano@example.com", "path": "C:/Users/fulano"}}})
	obs.on_bridge("queued", {"ref": 900002, "message": {"op": "fulano"}})
	obs.on_bridge("sent", {"ref": 900002, "seq": 2})
	obs.on_bridge("reply", {"ref": 900002, "late": false, "reply": {"ok": true, "events": [{"type": "fulano", "entity": "hero", "tick": "1",
		"reason": "C:\\Users\\fulano", "stage": "segredo", "target": "fulano@example.com", "item": "segredo"}]}})
	obs.on_bridge("failed", {"code": "C:/Users/fulano"})
	obs._put("state", {"flag": "focus", "value": true, "usuario": "fulano"}, ObsLog.Level.NORMAL, "state")
	var text := _text()
	for canary in CANARIES:
		_expect(not text.contains(canary), "dado falso ausente: " + canary)
	_expect(obs.rejected_fields == 1, "campo fora da lista rejeitado e contado")
	var records := _records()
	_expect(_of(records, "res")[0]["code"] == "OTHER" and _of(records, "evt")[0]["type"] == "other" and _of(records, "req")[1]["op"] == "other",
		"valores fora da lista viram outro")

# ---------------------------------------------------------------- as sete falhas simuladas pelo host

func _obs_faults() -> void:
	print("observability: falhas do host")
	await _until(_idle)
	_expect(_obs().start(_folder("falhas")), "sessão de registro em falhas")
	var seen := {}
	for fault in ["delay@2:1200", "latency@2:80", "hang@2", "exit@2", "partial@2", "garbage@2", "exit-after@2"]:
		var from := _records().size()
		main.bridge.timeout_ms = 20000   # a subida do host não é a falha sob teste
		main.reconnect(fault)
		_expect(await _until(func(): return main.bridge.idle() and main.bridge.sent == 1, 30000), "conectado para " + fault)
		main.bridge.timeout_ms = 800
		main.bridge.grace_ms = 1500
		main.send({"op": "state"}, "connect")
		match fault.get_slice("@", 0):
			"delay":
				_expect(await _until(func(): return main.bridge.late == 1, 15000), "resposta tardia")
			"latency":
				_expect(await _until(func(): return main.bridge.idle(), 15000), "latência")
			_:
				_expect(await _until(_status(Bridge.Status.UNAVAILABLE), 20000), "indisponível: " + fault)
		await _frames(4)
		var records := _records().slice(from)
		var statuses := _of(records, "res").map(func(r): return r["status"] + ("/late" if r.get("late", false) else ""))
		var lost := _of(records, "conn").filter(func(r): return r["status"] == "unavailable").map(func(r): return r["code"])
		seen[fault] = {"statuses": statuses, "conn": lost}
	var expected := {
		"delay@2:1200": [["accepted", "uncertain", "accepted/late"], []],
		"latency@2:80": [["accepted", "accepted"], []],
		"hang@2": [["accepted", "uncertain"], ["no_reply"]],
		"exit@2": [["accepted", "uncertain"], ["ended_during_request"]],
		"partial@2": [["accepted", "uncertain"], ["protocol"]],
		"garbage@2": [["accepted", "uncertain"], ["protocol"]],
		"exit-after@2": [["accepted", "accepted"], ["ended"]],
	}
	for fault in expected:
		var got: Dictionary = seen[fault]
		var statuses: Array = got["statuses"]
		var codes: Array = got["conn"]
		_expect(statuses == expected[fault][0], "%s: estados %s" % [fault, statuses])
		# Resposta parcial chega como fim do processo ou fora do protocolo, conforme o instante.
		var allowed: Array = expected[fault][1]
		if fault == "partial@2":
			_expect(codes == ["protocol"] or codes == ["ended_during_request"], "%s: conexão %s" % [fault, codes])
		else:
			_expect(codes == allowed, "%s: conexão %s" % [fault, codes])
	obs_extra["faults"] = seen
	_expect(FileAccess.file_exists(_obs().writer.path("keep")), "sessão com falha entra na cota própria")
	main.bridge.timeout_ms = 5000
	main.bridge.grace_ms = 10000
	await _connect("")
	_verify()

# ---------------------------------------------------------------- independência: o mesmo resultado do Core

func _script_run() -> String:
	await _connect("")
	await _hold([KEY_D], 40)
	await _act("target-nearest")
	await _act("attack")
	await _ticks(40)
	await _sync()
	_tap(KEY_F10)
	await _frames(3)
	await _act("attack")
	await _ticks(20)
	await _sync()
	main.result_line = ""
	main.send({"op": "result"}, "result")
	_expect(await _until(func(): return not main.result_line.is_empty()), "resultado do Core")
	var reply: Variant = JSON.parse_string(main.result_line)
	reply.erase("seq")
	return JSON.stringify(reply)

func _obs_independence() -> void:
	print("observability: independência")
	_expect(_obs().start(_folder("ligado")), "registro ligado")
	var with_log := await _script_run()
	_obs().close()
	var without := await _script_run()
	_expect(main.messages.any(func(m): return m == "Registro indisponível: marca não gravada"), "F10 sem registro aberto avisa")
	_expect(with_log == without, "ligado e desligado dão o mesmo resultado do Core")
	_expect(_obs().start(_folder("quebra")), "registro para a falha de escrita")
	var failing: RefCounted = _obs().writer
	failing.fail_next = true
	var broken := await _script_run()
	_expect(failing.failed and FileAccess.file_exists(failing.path("failed")), "falha de escrita marcada")
	_expect(main.messages.any(func(m): return m == "Registro desligado: falha de escrita") or _obs()._warned, "o jogador é avisado uma vez")
	_expect(broken == without, "falha de escrita não muda o resultado")
	_obs().limits = {"session": 1500, "reserve": 700, "tail": 200}
	_expect(_obs().start(_folder("saturada")), "registro que enche logo no começo")
	var filled: RefCounted = _obs().writer
	var full := await _script_run()
	_expect(filled.saturated or not filled.dropped.is_empty(), "o teto foi atingido: %s" % [filled.dropped])
	_expect(full == without, "registro saturado não muda o resultado")
	_obs().limits = {}
	var blocked := _folder("bloqueada")
	FileAccess.open(blocked, FileAccess.WRITE).store_line("x")
	_expect(not _obs().start(blocked) and _obs().writer == null, "pasta impossível não derruba o jogo")
	_expect(await _script_run() == without, "sem pasta, mesmo resultado")
	obs_extra["same_core_result"] = with_log == without

# ---------------------------------------------------------------- teto da sessão: perdas contadas e encerramento "saturated"

func _obs_limits() -> void:
	print("observability: saturação")
	_obs().limits = {"session": 6000, "reserve": 2500, "tail": 600}
	_expect(_obs().start(_folder("teto")), "registro com teto reduzido")
	var path: String = _obs().writer.path()
	await _connect("")
	for i in 30:
		await _act("attack")
	_tap(KEY_F10)
	await _frames(3)
	_obs()._write_agg()
	var writer: RefCounted = _obs().writer
	var dropped: Dictionary = writer.dropped.duplicate()
	_obs().close()
	var records := _records(path)
	var size := FileAccess.get_file_as_bytes(path).size()
	obs_extra["saturated"] = {"bytes": size, "dropped": dropped}
	_expect(size <= 6000, "teto respeitado: %d" % size)
	_expect(records[-1]["k"] == "session.end" and records[-1]["end"] == "saturated", "encerramento saturado")
	_expect(not _of(records, "loss").is_empty() and int(dropped.get("req", 0)) + int(dropped.get("res", 0)) > 0, "perdas informadas: %s" % dropped)
	_expect(_of(records, "mark").size() == 1 and not dropped.has("mark"), "a marca usa a reserva e sobrevive à saturação: %s" % dropped)
	_obs().limits = {}

# O encerramento declara só as marcas gravadas; as recusadas ficam nas perdas.
func _obs_marks() -> void:
	print("observability: marcas recusadas")
	var obs := _obs()
	# Limite de marcas por sessão.
	_expect(obs.start(_folder("marcas")), "registro para o limite de marcas")
	var path: String = obs.writer.path()
	var confirmed := 0
	for i in obs.MARK_MAX + 3:
		obs._last_mark = -1000
		if obs.mark():
			confirmed += 1
	obs.close()
	var records := _records(path)
	var lost := _of(records, "loss").filter(func(r): return r["category"] == "mark" and r["reason"] == "mark_limit")
	_expect(confirmed == obs.MARK_MAX and _of(records, "mark").size() == obs.MARK_MAX and int(records[-1]["marks"]) == obs.MARK_MAX,
		"limite: confirmadas %d, gravadas %d, declaradas %d" % [confirmed, _of(records, "mark").size(), int(records[-1]["marks"])])
	_expect(lost.size() == 3, "limite: recusas informadas %d" % lost.size())
	# Teto da sessão: a marca não cabe nem na reserva.
	obs.limits = {"session": 1500, "reserve": 600, "tail": 500}
	_expect(obs.start(_folder("marcas-cheias")), "registro sem espaço para todas as marcas")
	path = obs.writer.path()
	confirmed = 0
	for i in 8:
		obs._last_mark = -1000
		if obs.mark():
			confirmed += 1
	obs.close()
	obs.limits = {}
	records = _records(path)
	var written := _of(records, "mark").size()
	var refused := 0
	for record in _of(records, "loss"):
		if record["category"] == "mark" and record["reason"] == "session_cap":
			refused += int(record["dropped"])
	obs_extra["marks_refused"] = {"requested": 8, "written": written, "refused": refused}
	_expect(written > 0 and written < 8 and confirmed == written, "teto: confirmadas %d, gravadas %d" % [confirmed, written])
	_expect(records[-1]["k"] == "session.end" and int(records[-1]["marks"]) == written,
		"teto: declaradas %d, gravadas %d" % [int(records[-1].get("marks", -1)), written])
	_expect(refused == 8 - written, "teto: recusadas informadas %d" % refused)
	_expect(_of(records, "mark").map(func(m): return int(m["id"])) == range(1, written + 1), "identificadores sem buraco")

func _flag_values(flag: String) -> Array:
	return _of(_records(), "state").filter(func(r): return r["flag"] == flag).map(func(r): return r["value"])

# Sem janela não há foco nem minimização do sistema: as notificações são simuladas. Com janela, o estímulo é real (outra janela
# nativa toma o foco; a do jogo é minimizada e restaurada) e o registro tem de refletir o que o sistema fez. O modo usado vai
# para o relatório da suíte: o que não se verifica sem janela é dito, não omitido.
func _obs_focus() -> void:
	var window := main.get_window()
	var real := DisplayServer.get_name() != "headless"
	obs_extra["focus_stimulus"] = "real" if real else "simulado"
	if not real:
		print("observability: sem janela, foco simulado; perda de foco real e minimização não verificadas nesta execução")
		main.notification(NOTIFICATION_APPLICATION_FOCUS_OUT)
		await _frames(4)
		main.notification(NOTIFICATION_APPLICATION_FOCUS_IN)
		await _frames(4)
	else:
		_expect(window.has_focus(), "precondição: a janela do jogo tem o foco do sistema")
		# Tem de ser uma janela do sistema: embutida na do jogo, a troca de foco é interna ao motor e o Windows não a vê.
		var embedded := get_tree().root.gui_embed_subwindows
		get_tree().root.gui_embed_subwindows = false
		var other := Window.new()
		other.title = "estímulo de foco da suíte"
		other.size = Vector2i(320, 200)
		other.position = window.position + Vector2i(40, 40)
		other.visible = false
		add_child(other)
		other.show()
		other.grab_focus()
		await _wait_ms(800)
		_expect(not other.is_embedded(), "o estímulo é uma janela do sistema")
		_expect(other.has_focus() and not window.has_focus(), "a outra janela tomou o foco")
		_expect(bool(main.get("_focus_lost")), "o jogo recebeu a perda de foco do sistema")
		other.hide()
		window.grab_focus()
		await _wait_ms(800)
		other.queue_free()
		get_tree().root.gui_embed_subwindows = embedded
		_expect(window.has_focus() and not bool(main.get("_focus_lost")), "o jogo recuperou o foco")
	var focus := _flag_values("focus")
	_expect(focus == [true, false, true], "foco: %s" % [focus])
	if not real:
		return
	var mode := window.mode
	window.mode = Window.MODE_MINIMIZED
	await _wait_ms(1200)
	_expect(window.mode == Window.MODE_MINIMIZED, "a janela foi minimizada pelo sistema")
	# Minimizar por programa não garante a perda de foco no Godot (já registrado na validação): é informado, não exigido.
	obs_extra["focus_while_minimized"] = window.has_focus()
	print("observability: janela minimizada, has_focus=%s" % window.has_focus())
	window.mode = mode
	window.grab_focus()
	await _wait_ms(1200)
	var minimized := _flag_values("minimized")
	_expect(minimized == [false, true, false], "minimização: %s" % [minimized])
	var after := _flag_values("focus")
	_expect(not after.is_empty() and bool(after[-1]) and window.has_focus(), "foco depois de restaurar: %s" % [after])
	obs_extra["focus_records"] = {"focus": after, "minimized": minimized}
	await _sync()

# O encerramento declara só os erros distintos gravados; ocorrências ficam nas linhas "err" e o recusado, nas perdas.
func _obs_error_counts() -> void:
	print("observability: contagem de erros")
	var obs := _obs()
	# Com espaço: dois erros diferentes, um deles repetido. Contam dois; as cinco ocorrências estão no "repeat".
	_expect(obs.start(_folder("erros-contados")), "registro para a contagem de erros")
	var path: String = obs.writer.path()
	for i in 5:
		_error(10)
	_error(11)
	obs._errors()
	obs.close()
	var records := _records(path)
	_expect(int(records[-1]["errors"]) == 2 and _occurrences(records, 10) == 5 and _occurrences(records, 11) == 1
		and _of(records, "loss").is_empty(), "contagem: declarados %d, ocorrências %d e %d" % [int(records[-1]["errors"]),
		_occurrences(records, 10), _occurrences(records, 11)])
	# Teto da sessão: nem todo erro cabe.
	obs.limits = {"session": 1500, "reserve": 600, "tail": 500}
	_expect(obs.start(_folder("erros-cheios")), "registro sem espaço para todos os erros")
	path = obs.writer.path()
	for i in 12:
		_error(100 + i)
	obs._errors()
	obs.close()
	obs.limits = {}
	records = _records(path)
	var written := _of(records, "err").size()
	var refused := 0
	for record in _of(records, "loss"):
		if record["category"] == "err" and record["reason"] == "session_cap":
			refused += int(record["dropped"])
	obs_extra["errors_refused"] = {"requested": 12, "written": written, "refused": refused}
	_expect(written > 0 and written < 12 and records[-1]["k"] == "session.end" and int(records[-1]["errors"]) == written,
		"teto: erros declarados %d, gravados %d" % [int(records[-1].get("errors", -1)), written])
	_expect(refused == 12 - written, "teto: erros recusados informados %d" % refused)
	_expect(_of(records, "ctx").all(func(r): return r["for"] != "error" or int(r["id"]) <= written), "contexto só de erro gravado")

# ---------------------------------------------------------------- gravação e rotação, sem o jogo

func _file(path: String, text: String) -> void:
	var file := FileAccess.open(path, FileAccess.WRITE)
	file.store_string(text)
	file.close()

func _session(folder: String, name: String, ended: bool, marker: String, header := true, sid := "") -> void:
	var file := FileAccess.open(folder.path_join(name + ".jsonl"), FileAccess.WRITE)
	file.store_line("{\"n\":1,\"t\":0,\"k\":\"session.start\",\"schema\":\"rea.obs/1\",\"sid\":\"%s\"}" % (name.right(8) if sid.is_empty() else sid)
		if header else "outra coisa")
	file.store_line("{\"pad\":\"%s\"}" % "x".repeat(100))
	if ended:
		file.store_line("{\"n\":3,\"k\":\"session.end\",\"end\":\"normal\"}")
	file.close()
	if not marker.is_empty():
		_file(folder.path_join("%s.%s" % [name, marker]), ObsLog.SCHEMA)

func _writer_units() -> void:
	print("observability: gravação e rotação")
	var folder := _folder("unidade")
	var writer := ObsLog.new()
	writer.limits.merge({"session": 4000, "reserve": 1000, "tail": 200}, true)
	_expect(writer.open(folder, "0000000a", "20260101-000000"), "abre")
	writer.write({"n": 0, "k": "session.start", "schema": "rea.obs/1", "sid": "0000000a"}, ObsLog.Level.IMPORTANT, "session")
	var levels := [ObsLog.Level.LOW, ObsLog.Level.EVENT, ObsLog.Level.NORMAL, ObsLog.Level.REFUSED, ObsLog.Level.IMPORTANT]
	var reached: Array[int] = []
	var written: Array[int] = []
	for level in levels:
		var accepted := 0
		for i in 100:
			if writer.write({"n": 0, "k": "x", "pad": "x".repeat(50)}, level, str(level)):
				accepted += 1
		written.append(accepted)
		reached.append(writer.bytes)
	_expect(reached[0] <= 2100 and reached[1] <= 2550 and reached[2] <= 2850 and reached[3] <= 3000 and reached[4] <= 3800,
		"limiares por prioridade: %s" % [reached])
	_expect(written.all(func(c): return c > 0), "cada prioridade tem o seu espaço: %s" % [written])
	for i in levels.size():
		_expect(int(writer.dropped[str(levels[i])]) == 100 - written[i], "perdas exatas")
	_expect(writer.write({"n": 0, "k": "session.end", "end": "saturated"}, ObsLog.Level.END, "session"), "o encerramento cabe")
	writer.close()
	_expect(FileAccess.get_file_as_bytes(writer.path()).size() == writer.bytes and ObsLog._ended(writer.path()), "bytes e fim conferidos")

	var rotation := _folder("rotacao")
	DirAccess.make_dir_recursive_absolute(rotation)
	for i in 6:
		_session(rotation, "s-2026010%d-000000-0000000%d" % [i + 1, i + 1], true, "")
	_session(rotation, "s-20250101-000000-aaaaaaaa", true, "keep")
	_session(rotation, "s-20250102-000000-bbbbbbbb", false, "")
	_session(rotation, "s-20240101-000000-cccccccc", true, "live")
	_session(rotation, "s-20240101-000000-dddddddd", true, "", false)
	for alien in ["saves.db", "notas.txt", "s-qualquer.jsonl"]:
		FileAccess.open(rotation.path_join(alien), FileAccess.WRITE).store_line("não é do registro")
	# Com o nome no padrão, mas de origem desconhecida: vazios, marcador com outro conteúdo e cópia renomeada.
	_file(rotation.path_join("s-20230101-000000-000000e1.jsonl"), "")
	_file(rotation.path_join("s-20230102-000000-000000e2.keep"), "")
	_file(rotation.path_join("s-20230103-000000-000000e3.failed"), "anotação")
	_session(rotation, "s-20230105-000000-000000e5", true, "", true, "00000099")
	_file(rotation.path_join("s-20250101-000000-aaaaaaaa.failed"), "")   # companheiro vazio de uma sessão própria
	_file(rotation.path_join("s-20230104-000000-000000e4.keep"), ObsLog.SCHEMA)   # marcador próprio, órfão
	var unknown := ["s-20230101-000000-000000e1.jsonl", "s-20230102-000000-000000e2.keep", "s-20230103-000000-000000e3.failed",
		"s-20230105-000000-000000e5.jsonl"]
	# Um link com nome de registro, apontando para um registro de verdade em outra pasta (só onde o sistema deixa criar).
	var elsewhere := _folder("alheia")
	DirAccess.make_dir_recursive_absolute(elsewhere)
	_session(elsewhere, "s-20230106-000000-000000e6", true, "")
	var link := rotation.path_join("s-20230106-000000-000000e6.jsonl")
	var linked: bool = DirAccess.open(rotation).create_link(elsewhere.path_join("s-20230106-000000-000000e6.jsonl"), link) == OK \
		and FileAccess.file_exists(link)
	obs_extra["file_link_tested"] = linked
	if linked:
		unknown.append("s-20230106-000000-000000e6.jsonl")
	var cap := ObsLog.LIMITS.duplicate()
	cap.merge({"common_count": 4, "common_bytes": 100000, "kept_bytes": 100000, "session": 100}, true)
	var done := ObsLog.prune(rotation, cap, Time.get_unix_time_from_system())
	var files := DirAccess.get_files_at(rotation)
	_expect(done["removed"] == 3 and done["removed_kept"] == 0, "sobram três comuns: %s" % done)
	_expect(done["active"] == 1 and done["foreign"] == (4 if linked else 3) and done["unfinished"] == 1, "ativa, alheia e sem fim: %s" % done)
	for name in unknown:
		_expect(files.has(name), "origem desconhecida preservada: " + name)
	_expect(not files.has("s-20230104-000000-000000e4.keep"), "o marcador órfão reconhecido sai")
	_expect(not files.has("s-20260101-000000-00000001.jsonl") and files.has("s-20260106-000000-00000006.jsonl"), "saem as mais antigas")
	for name in ["s-20240101-000000-cccccccc", "s-20240101-000000-dddddddd", "s-20250101-000000-aaaaaaaa", "s-20250102-000000-bbbbbbbb"]:
		_expect(files.has(name + ".jsonl"), "preservada " + name)
	_expect(files.has("saves.db") and files.has("notas.txt") and files.has("s-qualquer.jsonl"), "arquivos alheios intactos")
	_expect(files.has("s-20250102-000000-bbbbbbbb.keep"), "sessão sem fim preservada")
	cap["kept_bytes"] = 350
	done = ObsLog.prune(rotation, cap, Time.get_unix_time_from_system())
	files = DirAccess.get_files_at(rotation)
	_expect(done["removed_kept"] == 1 and not files.has("s-20250101-000000-aaaaaaaa.jsonl") and not files.has("s-20250101-000000-aaaaaaaa.keep"),
		"cota das preservadas: %s" % done)
	_expect(files.has("s-20250101-000000-aaaaaaaa.failed"), "o companheiro desconhecido fica quando a sessão sai")
	var other := ObsLog.new()   # outra instância com o sinal de vida velho: o arquivo aberto não é apagado
	other.open(rotation, "eeeeeeee", "20200101-000000")
	other.write({"n": 0, "k": "session.start", "schema": "rea.obs/1", "sid": "eeeeeeee"}, ObsLog.Level.IMPORTANT, "session")
	other.flush()
	cap["kept_bytes"] = 100
	ObsLog.prune(rotation, cap, Time.get_unix_time_from_system() + 3600.0)
	_expect(FileAccess.file_exists(other.path()) and FileAccess.file_exists(rotation.path_join("saves.db")), "arquivo em uso e saves sobrevivem")
	_expect(FileAccess.file_exists(other.path("live")), "o sinal de vida de uma sessão aberta não é apagado")
	for name in unknown:
		_expect(FileAccess.file_exists(rotation.path_join(name)), "segue preservado: " + name)
	if linked:
		DirAccess.remove_absolute(link)
	other.close()
