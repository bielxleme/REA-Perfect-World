extends RefCounted
# LOTE060-B (EXPERIMENTAL): o acompanhamento de um pedido de fabricação, do clique à resposta. Não aplica regra: só diz onde o
# pedido está (na fila do jogo, enviado, sem resposta) e o que o Core respondeu. Um pedido por vez, e nenhum é reenviado. Mora na
# cena (region.gd), não na janela: fechar a oficina, afastar-se, pausar ou perder o foco não o esquece.
#
# "confirmed" só com o evento itemcrafted do Core na resposta do mesmo pedido; "refused" com o código que ele mandou. Sem resposta
# que prove uma coisa ou outra, o estado é "unknown". "unsent": saiu da fila antes de chegar ao host.

signal changed

const PENDING := ["queued", "sent", "uncertain"]
const REASONS := {"NO_CONVERSATION": "a conversa com o artesão terminou", "UNKNOWN_RECIPE": "receita desconhecida",
	"STALE_REQUEST": "pedido repetido: já tinha sido atendido", "LEVEL_TOO_LOW": "nível insuficiente",
	"CONDITION_NOT_MET": "requisito não cumprido", "NOT_ENOUGH_ITEMS": "faltam materiais",
	"QUEST_ITEM": "material reservado para uma missão", "INVENTORY_FULL": "inventário cheio",
	"ENTITY_DEFEATED": "o personagem está derrotado", "OUT_OF_SYNC": "o jogo estava fora de sincronia"}

var status := ""                   # "", um de PENDING, "confirmed", "refused", "unsent" ou "unknown"
var recipe := ""
var request := 0
var code := ""                     # o motivo da recusa, como o Core mandou
var late := false                  # a resposta chegou depois do prazo
var stats := {"asked": 0, "blocked": 0, "sent": 0, "confirmed": 0, "refused": 0, "unsent": 0, "unknown": 0, "uncertain": 0, "late": 0}
var answer_ms: Array[float] = []   # do clique à resposta do Core
var _asked_usec := 0
var _at := -1                      # posição do comando no pedido enviado: é por ela que o Core diz o que recusou

func pending() -> bool:
	return status in PENDING

static func reason(of: String) -> String:
	return REASONS.get(of, of)

# O comando acabou de entrar na fila da cena.
func begin(recipe_id: String, number: int) -> void:
	recipe = recipe_id
	request = number
	code = ""
	late = false
	_at = -1
	_asked_usec = Time.get_ticks_usec()
	stats["asked"] += 1
	_move("queued")

# Onde o comando está: `actions` (ainda sem tick), `unsent` (previsto, não enviado) ou `sent` (no pedido em trânsito). Sumiu dos
# três antes de ser enviado (pausa, perda de foco, derrota, carregar um save): não saiu, e não vai sozinho depois.
func track(actions: Array, unsent: Array, sent: Array) -> void:
	if status != "queued":
		return
	for i in sent.size():
		if _mine(sent[i]):
			_at = i
			stats["sent"] += 1
			_move("sent")
			return
	if not actions.any(_mine) and not unsent.any(func(entry: Dictionary) -> bool: return entry["commands"].any(_mine)):
		_finish("unsent")

# A resposta do pedido que levou o comando (também a tardia).
func answered(tag: String, reply: Dictionary, was_late: bool, hero: String) -> void:
	if tag != "advance" or not status in ["sent", "uncertain"]:
		return
	late = was_late
	if late:
		stats["late"] += 1
	if answer_ms.size() < 200:
		answer_ms.append((Time.get_ticks_usec() - _asked_usec) / 1000.0)
	if not reply["ok"]:
		code = reply["error"]["code"]
		_finish("refused")
		return
	for refused in reply.get("rejected", []):
		if int(refused.get("index", -1)) == _at:
			code = refused["code"]
			_finish("refused")
			return
	for event in reply.get("events", []):
		if event["type"] == "itemcrafted" and event["entity"] == hero and event["recipe"] == recipe:
			_finish("confirmed")
			return
	_finish("unknown")

# O canal ficou sem resposta ("uncertain") ou o host caiu ("unavailable"). Nada é reenviado.
func lost(kind: String, tag: String) -> void:
	if kind == "uncertain" and tag == "advance" and status == "sent":
		stats["uncertain"] += 1
		_move("uncertain")
	elif kind == "unavailable":
		session_lost()

# A sessão do host vai ser trocada (F2) ou acabou: o que estava pendente nunca mais terá resposta.
func session_lost() -> void:
	if status == "queued":
		_finish("unsent")
	elif status in ["sent", "uncertain"]:
		_finish("unknown")

# Chegou o estado de outra sessão (carregar, reiniciar, migrar, conectar): o aviso do pedido anterior deixa de valer. Ao conectar,
# "sem confirmação" continua à vista, porque o host novo não tem como responder por ele.
func replaced(tag: String) -> void:
	if status == "queued":
		_finish("unsent")
	elif status != "" and not (tag == "connect" and status in ["unsent", "unknown"]):
		_move("")

func _mine(command: Dictionary) -> bool:
	return command.get("type") == "craft" and command.get("recipe") == recipe and int(command.get("request", 0)) == request

func _finish(result: String) -> void:
	stats[result] += 1
	_move(result)

func _move(to: String) -> void:
	if status != to:
		status = to
		changed.emit()
