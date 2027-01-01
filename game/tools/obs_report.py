"""Verificador e resumo de uma sessão do registro de observabilidade rea.obs/1 (LOTE062-B, EXPERIMENTAL).

Uso: python obs_report.py [arquivo.jsonl | pasta] [--json]
Sem argumento, resume a sessão mais recente da pasta padrão do jogo. Só lê; não usa rede nem dependências.
Saída: 0 registro válido; 2 há violações do esquema (listadas); 66 não foi possível ler.

O resumo descreve o que foi gravado. Ele não infere causa: um acontecimento "visto na resposta" não foi necessariamente
causado por aquele pedido, e um registro sem a linha de encerramento é "indeterminado", não uma queda comprovada.

O marcador .failed ao lado do arquivo prevalece sobre a linha de encerramento: a gravação do registro falhou (a descarga
final pode falhar depois de escrita a linha) e o arquivo pode estar incompleto. Isso é falha do registro, não do jogo; o
encerramento que chegou a ser gravado é informado à parte (end_recorded).

Pedidos e comandos são contagens diferentes. Um pedido é uma mensagem do cliente ao Core pelo IPC, e cada resultado
gravado (aceito, integralmente recusado, incerto, não enviado) é do pedido inteiro. Um pedido aceito pode levar vários
comandos, e o Core recusar só alguns: esses contam à parte, como comandos, e o pedido continua contando como aceito.
Um pedido com resposta tardia conta como incerto e de novo no resultado que chegou depois. Avanços sem comando aceitos
sem recusa e direções substituídas antes de gravar não aparecem como pedidos: só como totais agregados.

Nas perdas, a unidade depende do motivo (UNITS): erros descartados pela fila ou pelo catálogo cheio são ocorrências,
sem tipo nem local; o teto da sessão conta linhas do registro.
"""
import json
import os
import re
import sys
from collections import Counter
from pathlib import Path

SCHEMA_PATH = Path(__file__).resolve().parent.parent / "client" / "obs_schema.json"
NAME = re.compile(r"^s-\d{8}-\d{6}-[0-9a-f]{8}\.jsonl$")
IDENT = re.compile(r"^(?:[A-Za-z0-9_.:-]{1,48}|id#(?:\d{1,6}|x))$")
SCRIPT = re.compile(r"^(?:engine|[A-Za-z0-9_]{1,48}\.gd)$")
TEXT = re.compile(r"^[A-Za-z0-9 _.:()\[\]+-]{0,80}$")   # versões e nomes de arquivo distribuídos
MAX_FILE = 20 * 1024 * 1024
CONTEXT_MS = 30000   # o contexto aprovado de uma marca (D62B-05, EXPERIMENTAL)
CONTEXT_KINDS = {"req": "pedidos", "res": "respostas", "evt": "acontecimentos", "err": "erros", "conn": "conexão", "state": "estados",
                 "input.idle": "entrada"}
UNITS = {"session_cap": "registros", "queue_full": "ocorrências", "catalog_full": "ocorrências", "rejected_field": "campos",
         "pruned": "sessões antigas", "mark_limit": "marcas"}
UNRECORDED = {"queue_full": "com a fila cheia", "catalog_full": "com o catálogo de erros diferentes cheio"}


def load_schema():
    return json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))


def _is_int(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and value == int(value)


def _values(schema, kind, record):
    """As chaves cujo valor tem de estar em lista fechada ou em formato conhecido."""
    one = lambda *names: (lambda v: any(v in (schema["errors"][n[7:]] if n.startswith("errors.") else schema[n]) for n in names))
    ident = lambda v: isinstance(v, str) and bool(IDENT.match(v))
    text = lambda v: isinstance(v, str) and bool(TEXT.match(v))
    rules = {
        "op": one("ops"),
        "status": one("statuses"),
        "stage": one("stages"),
        "flag": one("flags"),
        "window": one("windows"),
        "conn": one("bridge"),
        "mode": one("modes"),
        "end": one("ends"),
        "source": one("errors.sources"),
        "category": one("categories"),
        "entity": ident, "target": ident, "by": ident, "ref": ident,
        "file": lambda v: isinstance(v, str) and bool(SCRIPT.match(v)),
        "for": lambda v: v in ("mark", "error"),
        "flags": lambda v: isinstance(v, list) and all(f in schema["flags"] for f in v),
        "sid": lambda v: isinstance(v, str) and bool(re.match(r"^[0-9a-f]{8}$", v)),
        "utc": lambda v: isinstance(v, str) and bool(re.match(r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$", v)),
        "client": text, "godot": text, "scenario": text, "contract": text,
        "scenario_sha": lambda v: isinstance(v, str) and bool(re.match(r"^(?:[0-9a-f]{8})?$", v)),
        "schema": lambda v: v == "rea.obs/1",
    }
    if kind == "conn":
        rules["code"] = one("conn_codes")
    elif kind == "res":
        rules["code"] = lambda v: v == "OTHER" or v in schema["core_codes"] or v in schema["client_codes"]
    if kind == "evt":
        rules["type"] = one("event_types")
        rules["reason"] = one("reasons")
    elif kind == "err":
        rules["type"] = one("errors.types")
    elif kind == "loss":
        rules["reason"] = one("loss_reasons")
    if kind == "state":
        rules["value"] = one("windows") if record.get("flag") == "window" else (lambda v: isinstance(v, bool))
    return rules


def _check_nested(schema, name, items, where, problems):
    allowed = set(schema["nested"][name])
    types = set(schema["command_types"])
    if name == "items":
        types = set(schema["event_types"]) | {"move"}
    for item in items if isinstance(items, list) else [None]:
        if not isinstance(item, dict):
            problems.append(f"{where}: {name} não é uma lista de objetos")
            return
        for key, value in item.items():
            if key not in allowed:
                problems.append(f"{where}: campo fora da lista em {name}: {key[:24]}")
            elif key == "type" and value not in types:
                problems.append(f"{where}: tipo fora da lista em {name}")
            elif key == "cmd" and value not in schema["command_types"]:
                problems.append(f"{where}: comando fora da lista em {name}")
            elif key == "code" and value != "OTHER" and value not in schema["core_codes"]:
                problems.append(f"{where}: código fora da lista em {name}")
            elif key in ("target", "ref", "entity", "by") and not (isinstance(value, str) and IDENT.match(value)):
                problems.append(f"{where}: identificador inválido em {name}")
            elif key in ("i", "t", "at", "heading", "x", "y", "space", "quantity") and not _is_int(value):
                problems.append(f"{where}: número inválido em {name}: {key}")
            elif key == "enabled" and not isinstance(value, bool):
                problems.append(f"{where}: lógico inválido em {name}: {key}")


def check_record(schema, record, where, problems):
    kind = record.get("k")
    if kind not in schema["kinds"]:
        problems.append(f"{where}: tipo de registro desconhecido")
        return
    allowed = set(schema["common"]) | set(schema["kinds"][kind])
    for key in schema["common"]:
        if key not in record:
            problems.append(f"{where}: falta o campo {key}")
    rules = _values(schema, kind, record)
    for key, value in record.items():
        if key not in allowed:
            problems.append(f"{where}: campo fora da lista: {key[:24]}")
        elif key in ("cmds", "rejected", "items"):
            _check_nested(schema, key, value, where, problems)
        elif key == "counts":
            for name, count in value.items() if isinstance(value, dict) else [("?", None)]:
                if name.removeprefix("others:") not in schema["event_types"] or not _is_int(count):
                    problems.append(f"{where}: contagem inválida")
        elif key in rules and not rules[key](value):
            # o valor recusado não é repetido na mensagem: pode ser justamente o dado que não deveria estar ali
            problems.append(f"{where}: valor fora do permitido em {key}")
        elif key in ("frame_ms", "process_ms", "ipc_ms", "self_ms"):
            if not (isinstance(value, dict) and set(value) <= {"n", "avg", "p50", "p95", "p99", "max"}
                    and all(isinstance(v, (int, float)) for v in value.values())):
                problems.append(f"{where}: estatística inválida em {key}")
        elif key not in rules and key != "k" and isinstance(value, (str, dict, list)):
            problems.append(f"{where}: conteúdo não esperado em {key}")


def read(path):
    """Lê o arquivo: (registros, violações, última linha incompleta)."""
    path = Path(path)
    if path.stat().st_size > MAX_FILE:
        raise ValueError("arquivo maior que o de uma sessão")
    data = path.read_bytes()
    lines = data.split(b"\n")
    partial = lines.pop() != b""
    schema = load_schema()
    records, problems = [], []
    for number, line in enumerate(lines, 1):
        try:
            record = json.loads(line.decode("utf-8"))
            if not isinstance(record, dict):
                raise ValueError
        except (ValueError, UnicodeDecodeError):
            problems.append(f"linha {number}: não é um objeto JSON em UTF-8")
            continue
        check_record(schema, record, f"linha {number}", problems)
        records.append(record)
    if not records or records[0].get("k") != "session.start" or records[0].get("schema") != "rea.obs/1":
        problems.insert(0, "linha 1: não começa com o cabeçalho rea.obs/1")
    numbers = [r.get("n") for r in records]
    if not problems and numbers != list(range(1, len(records) + 1)):
        problems.append("numeração das linhas com buraco ou repetição")
    return records, problems, partial


def _intervals(records, last):
    """Períodos de cada situação. Um período sem fim vai até o último registro."""
    found = {"paused": [], "unfocused": [], "minimized": [], "no_input": [], "simulating": []}
    opened = {}

    def change(name, active, at):
        if active and name not in opened:
            opened[name] = at
        elif not active and name in opened:
            found[name].append([opened.pop(name), at])

    for r in records:
        if r["k"] == "state":
            if r["flag"] == "paused":
                change("paused", r["value"], r["t"])
            elif r["flag"] == "focus":
                change("unfocused", not r["value"], r["t"])
            elif r["flag"] == "minimized":
                change("minimized", r["value"], r["t"])
            elif r["flag"] == "sim":
                change("simulating", r["value"], r["t"])
        elif r["k"] == "input.idle":
            change("no_input", r["value"], r.get("since", r["t"]) if r["value"] else r["t"])
    for name, at in opened.items():
        found[name].append([at, last])
    return found


def summarize(path):
    path = Path(path)
    records, problems, partial = read(path)
    usable = [r for r in records if r.get("k") and _is_int(r.get("t"))]
    of = lambda kind: [r for r in usable if r["k"] == kind]
    head = usable[0] if usable and usable[0]["k"] == "session.start" else {}
    end = of("session.end")
    last = max((r["t"] for r in usable), default=0)
    end_recorded = ("saturada" if end[-1].get("end") == "saturated" else "normal") if end else None
    # Só a existência do marcador: numa falha de disco ele pode ficar vazio.
    write_failed = path.with_suffix(".failed").exists()
    status = "falha de escrita" if write_failed else end_recorded or "indeterminado"

    actions, rejected = Counter(), Counter()
    codes = {"refused": Counter(), "uncertain": Counter(), "not_sent": Counter()}   # código do pedido inteiro, por resultado
    results = Counter(accepted=0, refused=0, uncertain=0, not_sent=0, late=0)
    with_refused_commands = 0
    for r in of("req"):
        for command in r.get("cmds", []):
            actions[command.get("type", "other")] += 1
        if not r.get("cmds") and r.get("op") not in ("advance", "command"):
            actions[r.get("op", "other")] += 1
    answered = set()
    for r in of("res"):
        answered.add(r.get("r"))
        status_of = r.get("status", "other")
        results[status_of] += 1
        results["late"] += bool(r.get("late"))
        if "code" in r:
            codes.setdefault(status_of, Counter())[r["code"]] += 1
        # O Core só lista comandos recusados na resposta de um avanço aceito.
        with_refused_commands += bool(r.get("rejected"))
        for item in r.get("rejected", []):
            rejected[f"{item.get('type', 'other')}:{item.get('code', 'OTHER')}"] += 1
    unanswered = sum(1 for r in of("req") if r.get("r") not in answered)

    individual = Counter(r.get("type", "other") for r in of("evt"))
    aggregated, empty, merged = Counter(), 0, 0
    for r in of("agg"):
        aggregated.update({k: int(v) for k, v in r.get("counts", {}).items()})
        empty += int(r.get("advance_empty", 0))
        merged += int(r.get("moves_merged", 0))

    errors = {}
    for r in of("err"):
        key = (r.get("type"), r.get("file"), r.get("line"))
        errors[key] = errors.get(key, 0) + int(r.get("repeat", 1))

    losses = Counter()
    for r in of("loss"):
        losses[f"{r.get('category')}:{r.get('reason')}"] += int(r.get("dropped", 0))

    # Contexto de uma marca: as linhas dos 30 s anteriores, por referência, mais o que só existe nos registros "ctx" (cada item uma vez).
    unwritten = [item for r in of("ctx") for item in r.get("items", []) if _is_int(item.get("t"))]
    own = {r.get("id"): len(r.get("items", [])) for r in of("ctx") if r.get("for") == "mark"}
    marks = []
    for r in of("mark"):
        start = max(0, r["t"] - CONTEXT_MS)
        before = [x for x in usable if start <= x["t"] and x["n"] < r["n"] and x["k"] in CONTEXT_KINDS]
        missing = []
        if r.get("context", 0) > own.get(r.get("id"), 0):
            missing.append("itens do contexto não gravados")
        if r.get("cut"):
            missing.append("truncado pelo limite do buffer")
        capped = sorted(name for name in losses if name.endswith(":session_cap"))
        if capped:
            missing.append("a sessão descartou registros por teto: " + ", ".join(capped))
        unrecorded = sorted(name for name in losses if name.split(":")[-1] in UNRECORDED)
        if unrecorded:
            missing.append("erros sem registro nesta sessão: " + ", ".join(unrecorded))
        marks.append({key: r.get(key) for key in ("id", "t", "tick", "hp", "energy", "window", "conn", "flags")}
                     | {"context": {"from": start, "to": r["t"], "session_shorter": r["t"] < CONTEXT_MS,
                                    "lines": [x["n"] for x in before], "records": dict(Counter(x["k"] for x in before)),
                                    "only_in_context": [i for i in unwritten if start <= i["t"] <= r["t"]],
                                    "missing": missing}})

    perf = of("perf")
    performance = None
    if perf:
        worst = lambda key, field: max((p[key][field] for p in perf if isinstance(p.get(key), dict) and field in p[key]), default=None)
        memory = [p["mem_static_mib"] for p in perf if isinstance(p.get("mem_static_mib"), (int, float))]
        performance = {"samples": len(perf), "frames": sum(int(p.get("frames", 0)) for p in perf),
                       "frame_ms_p95_worst": worst("frame_ms", "p95"), "frame_ms_max": worst("frame_ms", "max"),
                       "ipc_ms_p95_worst": worst("ipc_ms", "p95"), "self_ms_p99_worst": worst("self_ms", "p99"),
                       "mem_static_mib_max": max(memory) if memory else None}

    lost = Counter()
    for name, count in losses.items():
        lost[name.split(":")[0]] += count
    coverage = {}
    for label, kind, extra in (("ações", "req", None), ("resultados", "res", None), ("acontecimentos", "evt", "agg"),
                               ("erros", "err", None), ("marcas", "mark", None), ("conexão", "conn", None),
                               ("estado", "state", None), ("inatividade", "input.idle", None), ("desempenho", "perf", None)):
        if lost[kind]:
            coverage[label] = f"descartado ({lost[kind]})"
        elif of(kind):
            coverage[label] = "observado"
        elif extra and any(r.get("counts") for r in of(extra)):
            coverage[label] = "agregado"
        else:
            coverage[label] = "não observado"
    coverage["memória"] = "observado" if performance and performance["mem_static_mib_max"] is not None else "indisponível"

    return {"file": path.name, "status": status, "write_failed": write_failed, "end_recorded": end_recorded,
            "duration_ms": last, "duration_is_lower_bound": not end,
            "records": len(usable), "partial_last_line": partial,
            "session": {k: head.get(k) for k in ("sid", "utc", "client", "godot", "scenario", "contract", "scenario_sha", "mode")},
            "intervals": _intervals(usable, last), "actions": dict(actions),
            "results": dict(results) | {"without_response": unanswered, "codes": {k: dict(v) for k, v in codes.items()},
                                        "rejected_commands": dict(rejected), "refused_commands": sum(rejected.values()),
                                        "accepted_with_refused_commands": with_refused_commands},
            "events": {"individual": dict(individual), "aggregated": dict(aggregated)},
            "advance_without_command": empty, "moves_merged": merged,
            # "ended" depois de um "quit" aceito é a saída do jogo encerrando o host, não uma perda.
            "connection": [{k: r.get(k) for k in ("t", "c", "status", "code") if k in r}
                           | ({"after_quit": True} if r.get("code") == "ended" and r.get("c") in {
                               x.get("c") for x in of("res") if x.get("op") == "quit" and x.get("status") == "accepted"} else {})
                           for r in of("conn")],
            "errors": [{"type": t, "file": f, "line": l, "count": c} for (t, f, l), c in errors.items()],
            "errors_not_recorded": {reason: losses.get(f"err:{reason}", 0) for reason in UNRECORDED},
            "marks": marks, "performance": performance, "losses": dict(losses), "coverage": coverage,
            "violations": problems[:50], "violation_count": len(problems)}


def _clock(ms):
    return f"{int(ms) // 60000:02d}:{int(ms) // 1000 % 60:02d}"


def _counts(values):
    return ", ".join(f"{k} {v}" for k, v in sorted(values.items(), key=lambda item: -item[1])) or "nenhum"


def text(summary):
    s = summary["session"]
    lines = [f"Sessão {s['sid']} de {s['utc']} — {summary['status']}",
             f"Duração: {'ao menos ' if summary['duration_is_lower_bound'] else ''}{_clock(summary['duration_ms'])} · "
             f"{summary['records']} registros · cliente {s['client']} · cenário {s['scenario']} {s['contract']}"]
    if summary["write_failed"]:
        lines.append("A gravação do registro falhou e ele pode estar incompleto. "
                     + (f"O encerramento do jogo chegou a ser gravado ({summary['end_recorded']}): a falha é do registro, não do jogo."
                        if summary["end_recorded"] else
                        "Não há encerramento gravado: o registro não diz como o jogo terminou, nem prova que ele caiu."))
    if summary["partial_last_line"]:
        lines.append("A última linha está incompleta e foi ignorada.")
    names = {"simulating": "simulação avançando", "paused": "pausado", "unfocused": "sem foco", "minimized": "minimizado",
             "no_input": "sem entrada"}
    lines.append("Períodos: " + "; ".join(
        f"{label} {_clock(sum(b - a for a, b in summary['intervals'][key]))} ({len(summary['intervals'][key])}x)"
        for key, label in names.items()))
    lines.append("Ações pedidas: " + _counts(summary["actions"]))
    r = summary["results"]
    lines.append(f"Pedidos ao Core (um resultado por pedido inteiro): aceitos {r['accepted']}, integralmente recusados {r['refused']}, "
                 f"incertos {r['uncertain']}, sem resposta gravada {r['without_response']}")
    if r["late"]:
        lines.append(f"  Respostas tardias: {r['late']} (contam como incertas e de novo no resultado que chegou)")
    for status, label in (("refused", "integralmente recusados"), ("uncertain", "incertos")):
        if r["codes"].get(status):
            lines.append(f"  Códigos dos pedidos {label}: " + _counts(r["codes"][status]))
    lines.append(f"Pedidos não enviados (parados no cliente): {r['not_sent']}"
                 + (" — " + _counts(r["codes"]["not_sent"]) if r["codes"].get("not_sent") else ""))
    lines.append(f"Comandos recusados dentro de pedidos aceitos: {r['refused_commands']}"
                 + (f" em {r['accepted_with_refused_commands']} pedido(s) — " + _counts(r["rejected_commands"])
                    if r["refused_commands"] else ""))
    if summary["advance_without_command"] or summary["moves_merged"]:
        lines.append(f"Só agregados: {summary['advance_without_command']} avanços sem comando (contados no envio) e "
                     f"{summary['moves_merged']} comandos de direção substituídos antes de gravar; os aceitos sem recusa "
                     "não entram nas contagens de pedidos acima")
    lines.append("Acontecimentos: " + _counts(summary["events"]["individual"]))
    if summary["events"]["aggregated"]:
        lines.append("  Só contados: " + _counts(summary["events"]["aggregated"]))
    lost = [c for c in summary["connection"] if c.get("status") == "unavailable" and not c.get("after_quit")]
    if lost:
        lines.append("Conexão perdida: " + ", ".join(f"{_clock(c['t'])} {c.get('code')}" for c in lost))
    lines.append("Erros: " + (", ".join(f"{e['type']} em {e['file']}:{e['line']} ({e['count']}x)" for e in summary["errors"]) or "nenhum"))
    unrecorded = [f"{count} {UNRECORDED[reason]}" for reason, count in summary["errors_not_recorded"].items() if count]
    if unrecorded:
        lines.append("  Ocorrências de erro sem registro, de tipo e local desconhecidos: " + ", ".join(unrecorded))
    lines.append(f"Marcas: {len(summary['marks'])}")
    for m in summary["marks"]:
        c = m["context"]
        lines.append(f"  {m['id']}. {_clock(m['t'])} tique {m['tick']}, vida {m['hp']}, energia {m['energy']}, janela {m['window']}, "
                     f"conexão {m['conn']}")
        span = f"{_clock(c['from'])}–{_clock(c['to'])}" + (" (a sessão tinha menos de 30 s)" if c["session_shorter"] else "")
        where = f"linhas {c['lines'][0]}–{c['lines'][-1]}" if c["lines"] else "nenhuma linha"
        lines.append(f"     30 s anteriores, {span}: {where} — " + _counts({CONTEXT_KINDS[k]: v for k, v in c["records"].items()}))
        lines.append(f"     Só no contexto (contados ou fundidos, não repetidos): {len(c['only_in_context'])}"
                     + " · indisponível ou perdido: " + ("; ".join(c["missing"]) or "nada"))
    p = summary["performance"]
    if p:
        lines.append(f"Desempenho: quadro p95 {p['frame_ms_p95_worst']} ms, máximo {p['frame_ms_max']} ms; resposta do Core p95 "
                     f"{p['ipc_ms_p95_worst']} ms; custo do registro p99 {p['self_ms_p99_worst']} ms; memória estática "
                     f"{p['mem_static_mib_max'] if p['mem_static_mib_max'] is not None else 'indisponível'} MiB")
    lines.append("Perdas: " + (", ".join(f"{name} {count} {UNITS.get(name.split(':')[-1], '')}".rstrip()
                                         for name, count in sorted(summary["losses"].items())) or "nenhum"))
    lines.append("Cobertura: " + ", ".join(f"{k}: {v}" for k, v in summary["coverage"].items()))
    if summary["violation_count"]:
        lines.append(f"VIOLAÇÕES ({summary['violation_count']}): " + " | ".join(summary["violations"][:10]))
    return "\n".join(lines)


def default_folder():
    """A pasta user://obs do cliente, no lugar padrão do Godot em cada sistema."""
    if sys.platform == "win32":
        base = Path(os.environ.get("APPDATA", "")) / "Godot"
    elif sys.platform == "darwin":
        base = Path.home() / "Library" / "Application Support" / "Godot"
    else:
        base = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local" / "share") / "godot"
    return base / "app_userdata" / "REA synthetic client" / "obs"


def pick(target):
    target = Path(target)
    if not target.is_dir():
        return target
    sessions = sorted(p for p in target.iterdir() if NAME.match(p.name))
    if not sessions:
        raise FileNotFoundError("nenhuma sessão na pasta")
    return sessions[-1]


def main(argv):
    arguments = [a for a in argv if a != "--json"]
    if len(arguments) > 1 or any(a.startswith("--") for a in arguments):
        print(__doc__)
        return 66
    try:
        summary = summarize(pick(arguments[0] if arguments else default_folder()))
    except (OSError, ValueError, KeyError, TypeError) as error:
        print(f"não foi possível ler o registro: {type(error).__name__}", file=sys.stderr)
        return 66
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    print(json.dumps(summary, ensure_ascii=False, indent=2) if "--json" in argv else text(summary))
    return 2 if summary["violation_count"] else 0


if __name__ == "__main__":
    sys.dont_write_bytecode = True
    sys.exit(main(sys.argv[1:]))
