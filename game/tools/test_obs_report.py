"""O registro de observabilidade (LOTE062-B): o verificador, a lista fechada e, com o Godot, a sessão real.

Uso: python -I -B tools/test_obs_report.py [<dotnet> <pasta-de-saída> --godot <motor>]
Sem argumentos:
1. O verificador sobre registros montados aqui: resumo exato, última linha incompleta, falha de escrita e cada violação.
2. A lista fechada (obs_schema.json) cobre os nomes que o host C# e o cliente usam de fato.
Com `--godot`, além disso:
3. O relatório da suíte `observability`, a cópia da sessão principal e o pacote dos registros, todos saídas declaradas da
   etapa godot-obs em <pasta-de-saída>.
4. O jogo aberto com uma pasta de registro impossível avisa e segue.
5. O jogo é encerrado à força no meio da gravação: o registro continua legível, no máximo a última linha se perde.
"""
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import obs_report  # noqa: E402

GAME = Path(__file__).resolve().parent.parent
CLIENT = GAME / "client"
SRC = GAME / "src"
CANARIES = ("fulano", "example.com", "users", "segredo")
BUNDLE = "godot-observability.json.logs.json"   # saída declarada da etapa godot-obs: o checkpoint da CI a sela
BUNDLED = re.compile(r"^([a-z-]+)/(s-\d{8}-\d{6}-[0-9a-f]{8}\.jsonl)$")
SUITE_SESSIONS = {"principal", "privacidade", "falhas", "ligado", "quebra", "teto", "erros", "erros-contados", "erros-cheios",
                  "marcas", "marcas-cheias"}
checks = 0


def check(condition, message):
    global checks
    checks += 1
    if not condition:
        raise AssertionError(message)


# ---------------------------------------------------------------- 1. o verificador

def sample():
    """Uma sessão curta e válida, com um exemplo de cada tipo de registro."""
    head = {"t": 0, "k": "session.start", "schema": "rea.obs/1", "sid": "0123abcd", "utc": "2026-12-31T10:00:00Z", "client": "0.0.1-e.1",
            "godot": "4.7.2-stable (official)", "scenario": "region-crafting-scenario.json", "contract": "0.18.0",
            "scenario_sha": "89abcdef", "mode": "normal"}
    rows = [
        head,
        {"t": 10, "k": "conn", "c": 1, "status": "started"},
        {"t": 20, "k": "state", "flag": "sim", "value": True},
        {"t": 30, "k": "req", "r": 1, "c": 1, "q": 1, "op": "advance", "cmds": [{"i": 0, "type": "attack", "ref": "sword", "at": 0}]},
        {"t": 50, "k": "res", "r": 1, "c": 1, "q": 1, "op": "advance", "status": "accepted", "ms": 20, "tick": 5,
         "rejected": [{"i": 0, "code": "NO_TARGET", "type": "attack"}]},
        {"t": 60, "k": "evt", "seen_in": 1, "tick": 5, "type": "defeated", "entity": "slime-a", "by": "hero"},
        {"t": 70, "k": "req", "r": 2, "c": 1, "q": 2, "op": "save"},
        {"t": 90, "k": "res", "r": 2, "c": 1, "q": 2, "op": "save", "status": "uncertain", "ms": 20},
        {"t": 100, "k": "state", "flag": "paused", "value": True},
        {"t": 400, "k": "state", "flag": "paused", "value": False},
        {"t": 500, "k": "input.idle", "value": True, "since": 450},
        {"t": 900, "k": "input.idle", "value": False},
        {"t": 950, "k": "err", "source": "engine", "type": "script", "file": "region.gd", "line": 12, "repeat": 1},
        {"t": 960, "k": "err", "source": "engine", "type": "script", "file": "region.gd", "line": 12, "repeat": 4},
        {"t": 1000, "k": "mark", "id": 1, "tick": 5, "hp": 80, "energy": 30, "window": "inventory", "conn": "ready", "flags": ["focus"],
         "context": 1},
        {"t": 1001, "k": "ctx", "for": "mark", "id": 1, "items": [{"t": 40, "type": "moved", "entity": "id#1"}]},
        {"t": 1100, "k": "agg", "from": 0, "counts": {"others:moved": 3, "moved": 2}, "advance_empty": 7, "moves_merged": 1},
        {"t": 1200, "k": "perf", "frames": 60, "frame_ms": {"n": 60, "p95": 16.7, "max": 20.0}, "process_ms": {"n": 60},
         "ipc_ms": {"n": 2, "p95": 20.0}, "mem_static_mib": None, "self_ms": {"n": 60, "p99": 0.1}},
        {"t": 1300, "k": "loss", "category": "evt", "dropped": 2, "reason": "session_cap"},
        {"t": 1400, "k": "session.end", "end": "normal", "marks": 1, "errors": 1},
    ]
    return [{"n": n, **row} for n, row in enumerate(rows, 1)]


def write(folder, rows, name="s-20261231-100000-0123abcd.jsonl", tail=""):
    path = Path(folder) / name
    path.write_bytes(("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows) + tail).encode("utf-8"))
    return path


def verifier():
    with tempfile.TemporaryDirectory() as folder:
        path = write(folder, sample())
        s = obs_report.summarize(path)
        check(s["violation_count"] == 0, f"sessão válida: {s['violations']}")
        check(s["status"] == "normal" and not s["duration_is_lower_bound"] and s["duration_ms"] == 1400, "encerramento normal")
        check(s["actions"] == {"attack": 1, "save": 1}, f"ações: {s['actions']}")
        r = s["results"]
        check((r["accepted"], r["refused"], r["uncertain"], r["not_sent"], r["without_response"]) == (1, 0, 1, 0, 0), f"resultados: {r}")
        check(r["rejected_commands"] == {"attack:NO_TARGET": 1}, "recusa por comando")
        check(s["events"] == {"individual": {"defeated": 1}, "aggregated": {"others:moved": 3, "moved": 2}}, "acontecimentos")
        check(s["intervals"]["paused"] == [[100, 400]] and s["intervals"]["no_input"] == [[450, 900]]
              and s["intervals"]["simulating"] == [[20, 1400]], f"períodos: {s['intervals']}")
        check(s["errors"] == [{"type": "script", "file": "region.gd", "line": 12, "count": 5}], f"erros: {s['errors']}")
        context = s["marks"][0]["context"]
        check(len(s["marks"]) == 1 and 5 in context["lines"] and context["session_shorter"] and context["from"] == 0, f"marca: {context}")
        check(len(context["only_in_context"]) == 1 and context["missing"] == ["a sessão descartou registros por teto: evt:session_cap"]
              or context["missing"] == [], f"contexto: {context['missing']}")
        late = sample()
        for row in late[3:]:
            row["t"] += 60000
        late[14]["cut"] = True
        late[15]["items"][0]["t"] = 60040
        context = obs_report.summarize(write(folder, late))["marks"][0]["context"]
        check((context["from"], context["to"], context["session_shorter"]) == (31000, 61000, False), f"janela de 30 s: {context}")
        check(3 not in context["lines"] and 4 in context["lines"] and 15 not in context["lines"], "só as linhas dos 30 s, sem a própria marca")
        check("truncado pelo limite do buffer" in context["missing"], "truncamento declarado")
        late.pop(15)
        for n, row in enumerate(late, 1):
            row["n"] = n
        context = obs_report.summarize(write(folder, late))["marks"][0]["context"]
        check("itens do contexto não gravados" in context["missing"] and context["only_in_context"] == [], "contexto perdido declarado")
        path = write(folder, sample())
        check(s["losses"] == {"evt:session_cap": 2} and s["coverage"]["acontecimentos"] == "descartado (2)", "perdas e cobertura")
        check(s["coverage"]["memória"] == "indisponível", "memória ausente nunca vira zero")
        check("Marcas: 1" in obs_report.text(s) and "indisponível" in obs_report.text(s), "resumo em texto")
        check(obs_report.main([str(path)]) == 0 and obs_report.main([folder, "--json"]) == 0, "saída 0")

        rows = sample()[:-1]
        path = write(folder, rows, tail='{"n":20,"t":15')
        s = obs_report.summarize(path)
        check(s["status"] == "indeterminado" and s["partial_last_line"] and s["duration_is_lower_bound"] and s["violation_count"] == 0,
              f"linha cortada: {s['status']} {s['violations']}")
        path.with_suffix(".failed").write_bytes(b"")
        s = obs_report.summarize(path)
        check(s["status"] == "falha de escrita" and s["write_failed"] and s["end_recorded"] is None,
              "falha de escrita distinta de fim indeterminado")
        check("não diz como o jogo terminou" in obs_report.text(s), "sem encerramento, a falha não vira queda")
        path.with_suffix(".failed").unlink()
        rows.append({"n": 20, "t": 1400, "k": "session.end", "end": "saturated", "marks": 1, "errors": 1})
        path = write(folder, rows)
        s = obs_report.summarize(path)
        check((s["status"], s["write_failed"], s["end_recorded"]) == ("saturada", False, "saturada")
              and "A gravação do registro falhou" not in obs_report.text(s), "sessão saturada")
        # o marcador prevalece sobre a linha de encerramento: a descarga final pode falhar depois de ela ser escrita
        for recorded, value in (("saturada", "saturated"), ("normal", "normal")):
            rows[-1]["end"] = value
            path = write(folder, rows)
            path.with_suffix(".failed").write_bytes(b"rea.obs/1" if value == "normal" else b"")
            s = obs_report.summarize(path)
            check((s["status"], s["write_failed"], s["end_recorded"]) == ("falha de escrita", True, recorded),
                  f"marcador .failed com encerramento {recorded}: {s['status']}")
            report = obs_report.text(s)
            check(f"encerramento do jogo chegou a ser gravado ({recorded}): a falha é do registro, não do jogo" in report
                  and "— falha de escrita" in report and s["violation_count"] == 0, f"falha do registro, não do jogo: {report}")
            path.with_suffix(".failed").unlink()

        def broken(change, expected):
            rows = sample()
            change(rows)
            s = obs_report.summarize(write(folder, rows))
            check(s["violation_count"] > 0 and any(expected in v for v in s["violations"]), f"{expected}: {s['violations']}")
            check(not any(c in v.lower() for v in s["violations"] for c in CANARIES), "a violação não repete o dado")

        broken(lambda r: r[3].update(usuario="fulano"), "campo fora da lista")
        broken(lambda r: r[3].update(op="C:/Users/fulano"), "valor fora do permitido em op")
        broken(lambda r: r[3]["cmds"][0].update(target="fulano@example.com"), "identificador inválido")
        broken(lambda r: r[3]["cmds"][0].update(type="segredo"), "tipo fora da lista")
        broken(lambda r: r[5].update(entity="C:\\Users\\fulano"), "valor fora do permitido em entity")
        broken(lambda r: r[12].update(file="C:/Users/fulano/x.gd"), "valor fora do permitido em file")
        broken(lambda r: r[12].update(message="segredo"), "campo fora da lista")
        broken(lambda r: r[4].update(code="segredo"), "valor fora do permitido em code")
        broken(lambda r: r[1].update(k="segredo"), "tipo de registro desconhecido")
        broken(lambda r: r.pop(4), "numeração")
        broken(lambda r: r.pop(0), "cabeçalho")
        broken(lambda r: r[16].update(counts={"fulano": 1}), "contagem inválida")
        broken(lambda r: r[17]["frame_ms"].update(fulano="segredo"), "estatística inválida")
        broken(lambda r: r[10].update(value={"nome": "fulano"}), "conteúdo não esperado em value")
        leaving = sample()[:3] + [{"t": 30, "k": "req", "r": 1, "c": 1, "q": 1, "op": "quit"},
                                  {"t": 40, "k": "res", "r": 1, "c": 1, "q": 1, "op": "quit", "status": "accepted", "ms": 5},
                                  {"t": 41, "k": "conn", "c": 1, "status": "unavailable", "code": "ended"}]
        for n, row in enumerate(leaving, 1):
            row["n"] = n
        check("Conexão perdida" not in obs_report.text(obs_report.summarize(write(folder, leaving))), "saída do jogo não é perda")
        leaving[4]["status"] = "refused"
        check("Conexão perdida" in obs_report.text(obs_report.summarize(write(folder, leaving))), "fim sem quit aceito é perda")
        path = write(folder, sample())
        path.write_bytes(path.read_bytes().replace(b'"k": "conn"', b'"k": conn'))
        check(obs_report.main([str(path)]) == 2, "linha que não é JSON: saída 2")
        check(obs_report.main([str(Path(folder) / "nada.jsonl")]) == 66, "arquivo ausente: saída 66")
        older = write(folder, sample(), "s-20260101-000000-00000000.jsonl")
        write(folder, sample(), "notas.jsonl")
        check(obs_report.pick(folder).name == "s-20261231-100000-0123abcd.jsonl" != older.name, "a sessão mais recente pelo nome")
        distinctions(folder)
        bundle(folder)


def distinctions(folder):
    """Pedido integralmente recusado, comandos recusados num pedido aceito, pedido que não saiu e erros sem registro."""
    rows = sample()[:-1] + [
        {"t": 1310, "k": "req", "r": 3, "c": 1, "q": 3, "op": "load"},
        {"t": 1320, "k": "res", "r": 3, "c": 1, "q": 3, "op": "load", "status": "refused", "code": "SLOT_EMPTY", "ms": 4},
        {"t": 1330, "k": "req", "r": 4, "c": 1, "q": 4, "op": "advance",
         "cmds": [{"i": 0, "type": "jump"}, {"i": 1, "type": "attack"}, {"i": 2, "type": "cast"}]},
        {"t": 1340, "k": "res", "r": 4, "c": 1, "q": 4, "op": "advance", "status": "accepted", "ms": 4,
         "rejected": [{"i": 0, "code": "NOT_GROUNDED", "type": "jump"}, {"i": 1, "code": "NO_TARGET", "type": "attack"}]},
        {"t": 1350, "k": "req", "r": 5, "c": 1, "q": 0, "op": "command", "cmds": [{"i": 0, "type": "jump"}]},
        {"t": 1360, "k": "res", "r": 5, "c": 1, "q": 0, "op": "command", "status": "not_sent", "code": "BUSY"},
        {"t": 1370, "k": "loss", "category": "err", "dropped": 50, "reason": "queue_full"},
        {"t": 1380, "k": "loss", "category": "err", "dropped": 52, "reason": "catalog_full"},
        sample()[-1]]
    for n, row in enumerate(rows, 1):
        row["n"] = n
    s = obs_report.summarize(write(folder, rows))
    r = s["results"]
    check(s["violation_count"] == 0, f"motivos novos na lista fechada: {s['violations']}")
    check((r["accepted"], r["refused"], r["uncertain"], r["not_sent"]) == (2, 1, 1, 1), f"pedidos por resultado: {r}")
    check((r["refused_commands"], r["accepted_with_refused_commands"]) == (3, 2), f"comandos recusados em pedidos aceitos: {r}")
    check(r["codes"] == {"refused": {"SLOT_EMPTY": 1}, "uncertain": {}, "not_sent": {"BUSY": 1}}, f"códigos do pedido: {r['codes']}")
    check(s["errors_not_recorded"] == {"queue_full": 50, "catalog_full": 52} and s["coverage"]["erros"] == "descartado (102)",
          f"erros sem registro: {s['errors_not_recorded']} {s['coverage']['erros']}")
    check(any("erros sem registro" in item for item in s["marks"][0]["context"]["missing"]), "a marca declara os erros que faltam")
    report = obs_report.text(s)
    for line in ("aceitos 2, integralmente recusados 1, incertos 1", "Códigos dos pedidos integralmente recusados: SLOT_EMPTY 1",
                 "Pedidos não enviados (parados no cliente): 1 — BUSY 1", "Comandos recusados dentro de pedidos aceitos: 3 em 2 pedido(s)",
                 "Só agregados: 7 avanços sem comando", "50 com a fila cheia, 52 com o catálogo de erros diferentes cheio",
                 "err:queue_full 50 ocorrências", "evt:session_cap 2 registros"):
        check(line in report, f"o resumo diz \"{line}\": {report}")


def bundle(folder):
    """A conferência dos registros do jogo lê só o pacote declarado, e o pacote mexido não passa."""
    out = Path(folder) / "pacote"
    out.mkdir()
    body = "".join(json.dumps(row) + "\n" for row in sample())
    sessions = {f"{name}/s-20261231-100000-0123abcd.jsonl": body for name in sorted(SUITE_SESSIONS)}

    def read_bundle(value):
        if value is None:
            (out / BUNDLE).unlink()
        else:
            (out / BUNDLE).write_text(value, encoding="utf-8")
        with tempfile.TemporaryDirectory() as work:
            return bundled_sessions(out, work, [])

    def rejected(label, value):
        try:
            read_bundle(value)
        except (AssertionError, OSError, ValueError):
            check(True, label)
        else:
            check(False, f"pacote aceito: {label}")

    whole = json.dumps({"schema": "rea.obs/1", "sessions": sessions})
    # solto na pasta, um registro inválido não muda nada: não é lido
    (out / "logs" / "principal").mkdir(parents=True)
    (out / "logs" / "principal" / "s-20261231-100000-0123abcd.jsonl").write_bytes(b"lixo\n")
    check(read_bundle(whole)[0] == len(SUITE_SESSIONS), "pacote íntegro")
    rejected("sessão retirada", json.dumps({"schema": "rea.obs/1", "sessions": dict(list(sessions.items())[1:])}))
    rejected("registro alterado", whole.replace("session.end", "session.fim", 1))
    rejected("pacote cortado", whole[:len(whole) // 2])
    rejected("nome fora do padrão", json.dumps({"schema": "rea.obs/1", "sessions": dict(sessions, **{"../x.jsonl": body})}))
    inflated = dict(sessions, **{"marcas/s-20261231-100000-0123abcd.jsonl": body.replace('"marks": 1', '"marks": 8')})
    rejected("marcas declaradas a mais", json.dumps({"schema": "rea.obs/1", "sessions": inflated}))
    inflated = dict(sessions, **{"erros/s-20261231-100000-0123abcd.jsonl": body.replace('"errors": 1', '"errors": 2')})
    rejected("erros declarados a mais", json.dumps({"schema": "rea.obs/1", "sessions": inflated}))
    rejected("pacote apagado", None)


# ---------------------------------------------------------------- 2. a lista fechada contra as fontes

def source(*parts):
    return SRC.joinpath(*parts).read_text(encoding="utf-8-sig")


def sources():
    return [p for p in SRC.rglob("*.cs") if not {"bin", "obj"} & set(p.parts) and "Tests" not in str(p.relative_to(SRC))]


def coverage():
    schema = obs_report.load_schema()
    codec = source("Rea.Contracts", "ResultCodecV2.cs")
    host = source("Rea.ClientHost", "Program.cs")

    wire = set(re.findall(r'Head\(writer,\s*"([a-z-]+)"', codec))
    lore = re.search(r"string LoreType\(RpgEvent item\).*?\};", codec, re.S).group(0)
    wire |= set(re.findall(r'=>\s*"([a-z-]+)"', lore))
    wire |= set(re.search(r'item is TravelStarted \? "([a-z-]+)" : "([a-z-]+)"', codec).groups())
    for names, replaced in ((re.search(r"case (ItemEquipped or [\w ]+):", codec).group(1), "item-"),
                            (re.search(r"case (Dropped or [\w ]+):", codec).group(1), None)):
        for name in names.split(" or "):
            wire.add((name.replace("Item", replaced) if replaced else name).lower())
    records = {m.lower() for p in sources() for m in re.findall(r"sealed record (\w+)\([^;{]*?\)\s*:\s*RpgEvent\(", p.read_text(encoding="utf-8-sig"))}
    check(len(wire) >= 40 and len(records) >= 40, f"extração dos acontecimentos: {len(wire)} e {len(records)}")
    missing = (wire | records) - set(schema["event_types"])
    check(not missing, f"acontecimentos fora da lista: {sorted(missing)}")

    codes = set()
    for p in sources():
        t = p.read_text(encoding="utf-8-sig")
        codes |= set(re.findall(r'(?:ContractViolation\(|Failure\([^,()]+,\s*|rejected\.Add\(\([^,]+,\s*)"([A-Z][A-Z0-9_]*)"', t))
        codes |= set(re.findall(r'=>\s*"([A-Z][A-Z0-9_]{2,})"', t))
        codes |= set(re.findall(r'const string \w+ = "([A-Z][A-Z0-9_]+)"', t))
    codes -= {"EXPERIMENTAL"}   # é o estado de um registro, não um código de erro
    check(len(codes) >= 50 and "SCHEMA" in codes, f"extração dos códigos: {len(codes)}")
    check(codes <= set(schema["core_codes"]), f"códigos fora da lista: {sorted(codes - set(schema['core_codes']))}")

    typed = re.search(r"string TypeOf\(RpgCommand[^{]*\{(.*?)\};", source("Rea.Contracts", "ScenarioCodecV3.cs"), re.S).group(1)
    commands = set(re.findall(r'=>\s*"([a-z-]+)"', typed)) - {"wander"}
    commands |= set(re.findall(r'=>\s*\("([a-z-]+)"', host)) - {"wander"}
    scripts = [p for p in CLIENT.glob("*.gd") if not p.name.endswith("autoplay.gd")]
    commands |= {m for p in scripts for m in re.findall(r'\bcommand\("([a-z-]+)"', p.read_text(encoding="utf-8"))}
    check(len(commands) >= 25, f"extração dos comandos: {len(commands)}")
    check(commands <= set(schema["command_types"]), f"comandos fora da lista: {sorted(commands - set(schema['command_types']))}")

    bridge = (CLIENT / "bridge.gd").read_text(encoding="utf-8")
    failed = set(re.findall(r'_tell\("failed", \{"code": "([a-z_]+)"\}\)', bridge))
    failed |= {c for line in re.findall(r"_fail\(out,.*", bridge) for c in re.findall(r'"([a-z_]+)"\)?$', line.rstrip())}
    failed |= set(re.findall(r'"([a-z_]+)" if line\.is_empty\(\) else "([a-z_]+)"', bridge).pop())
    check(failed <= set(schema["conn_codes"]) and len(failed) >= 6, f"códigos de conexão: {sorted(failed)}")
    keys = json.loads((CLIENT / "controls.json").read_text(encoding="utf-8"))["keys"]
    check(keys.get("mark") == "F10" and list(keys.values()).count("F10") == 1, "F10 livre e configurável")


# ---------------------------------------------------------------- 3 e 4. com o Godot

def forbidden_words():
    names = [os.environ.get(name, "") for name in ("USERNAME", "USER", "COMPUTERNAME")]
    return [*CANARIES, *(n.lower() for n in names if len(n) >= 4), str(Path.home()).lower().replace("\\", "/")]


def clean(path, words):
    text = path.read_bytes().decode("utf-8").lower().replace("\\\\", "/")
    check(not [w for w in words if w in text], f"dado pessoal ou falso em {path.name}")


def bundled_sessions(out, work, words):
    """Confere cada registro do pacote, escrito em `work`; a pasta solta de registros não é lida."""
    packed = json.loads((out / BUNDLE).read_text(encoding="utf-8"))
    check(packed.get("schema") == "rea.obs/1" and isinstance(packed.get("sessions"), dict), "pacote dos registros")
    summaries = {}
    for number, (name, content) in enumerate(sorted(packed["sessions"].items())):
        found = BUNDLED.match(name)
        check(found is not None and isinstance(content, str), "nome de sessão no pacote")
        path = Path(work) / str(number) / found[2]
        path.parent.mkdir()
        path.write_bytes(content.encode("utf-8"))
        summary = obs_report.summarize(path)
        check(summary["violation_count"] == 0, f"{found[1]}: {summary['violations'][:5]}")
        rows = [json.loads(line) for line in content.split("\n") if line.endswith("}")]
        declared = [row["marks"] for row in rows if row.get("k") == "session.end"]
        check(declared in ([], [len(summary["marks"])]), f"{found[1]}: encerramento declara {declared}, há {len(summary['marks'])} marcas")
        # "errors" são erros distintos gravados: repetições (no "repeat") e perdas (em "loss") não entram.
        declared = [row["errors"] for row in rows if row.get("k") == "session.end"]
        check(declared in ([], [len(summary["errors"])]), f"{found[1]}: encerramento declara {declared}, há {len(summary['errors'])} erros")
        clean(path, words)
        summaries[found[1]] = summary
    check(SUITE_SESSIONS <= set(summaries), f"faltam sessões no pacote: {sorted(SUITE_SESSIONS - set(summaries))}")
    return len(packed["sessions"]), summaries


def real_session(out):
    report = json.loads((out / "godot-observability.json").read_text(encoding="utf-8"))
    check(report["mismatches"] == [] and report["checks"] >= 500, f"suíte: {report['checks']} verificações, {report['mismatches'][:3]}")
    found = report["observability"]
    check(len(found["faults"]) == 7, "sete falhas simuladas")
    check(found["same_core_result"] is True, "mesmo resultado do Core com o registro ligado e desligado")
    check(len(found["refusal_codes"]) >= 5 and found["records_walking_150_ticks"] <= 6 and found["moves_merged"] > 0, "recusas e volume")

    copy = out / "godot-observability.json.obs.jsonl"
    summary = obs_report.summarize(copy)
    check(summary["violation_count"] == 0 and summary["status"] == "normal" and not summary["partial_last_line"],
          f"sessão principal: {summary['status']} {summary['violations'][:5]}")
    events = summary["events"]
    check(sum(events["individual"].values()) + sum(events["aggregated"].values()) == found["events_observed"],
          "o verificador conta os mesmos acontecimentos que a suíte viu nas respostas")
    check(len(summary["marks"]) == 3 and not summary["losses"], "três marcas, sem perdas")
    words = forbidden_words()
    clean(copy, words)
    check(found["refused_folders"] >= 18, f"pastas recusadas: {found.get('refused_folders')}")
    packed = json.loads((out / BUNDLE).read_text(encoding="utf-8"))["sessions"]
    check(copy.read_text(encoding="utf-8") in packed.values(), "a cópia da sessão principal é a do pacote")
    with tempfile.TemporaryDirectory() as work:
        count, summaries = bundled_sessions(out, work, words)
    lost = summaries["erros"]["errors_not_recorded"]
    check(lost == {"queue_full": 53, "catalog_full": 52}, f"erros descartados comunicados pelo resumo: {lost}")
    return count


def launch(folder, dotnet, engine, suite, obs_dir):
    """O comando e o ambiente de uma execução à parte do jogo, com banco e pasta de usuário próprios."""
    environment = dict(os.environ, APPDATA=str(folder / "appdata"), XDG_DATA_HOME=str(folder / "data"))
    command = [engine, "--headless", "--path", str(CLIENT), "res://region.tscn", "--", "--dotnet", dotnet,
               "--report", str(folder / "report.json"), "--suite", suite, "--saves", str(folder / "game.db"),
               "--scenario", str(CLIENT / "region-crafting-scenario.json"), "--obs", "on", "--obs-dir", str(obs_dir)]
    return command, environment


def blocked(dotnet, engine):
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        folder = Path(folder)
        (folder / "arquivo").write_text("no lugar da pasta", encoding="utf-8")
        command, environment = launch(folder, dotnet, engine, "observability-blocked", folder / "arquivo")
        done = subprocess.run(command, env=environment, stdin=subprocess.DEVNULL, capture_output=True, timeout=180)
        report = json.loads((folder / "report.json").read_text(encoding="utf-8"))
        check(done.returncode == 0 and report["mismatches"] == [] and report["checks"] >= 4,
              f"pasta impossível na abertura: {report['mismatches'][:3]}")
        check(b"SCRIPT ERROR" not in done.stdout + done.stderr, "sem erro de script")


def killed(dotnet, engine):
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        folder = Path(folder)
        command, environment = launch(folder, dotnet, engine, "observability-kill", folder / "logs")
        game = subprocess.Popen(command, env=environment, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        log = None
        try:
            limit = time.monotonic() + 120
            while time.monotonic() < limit and game.poll() is None:
                found = sorted((folder / "logs").glob("s-*.jsonl"))
                if found and found[-1].read_bytes().count(b'"k":"mark"') >= 2:
                    log = found[-1]
                    break
                time.sleep(0.2)
            check(log is not None, "o jogo gravou antes de ser encerrado")
        finally:
            game.kill()
            game.wait(timeout=60)
        summary = obs_report.summarize(log)
        check(summary["status"] == "indeterminado" and summary["duration_is_lower_bound"], f"sem encerramento: {summary['status']}")
        check(summary["violation_count"] == 0, f"registro legível: {summary['violations'][:5]}")
        check(len(summary["marks"]) >= 2 and log.with_suffix(".keep").exists(), "as marcas sobrevivem e a sessão é preservada")
        clean(log, forbidden_words())


def main(argv):
    verifier()
    coverage()
    if "--godot" in argv:
        dotnet, out, engine = argv[0], Path(argv[1]).resolve(), argv[argv.index("--godot") + 1]
        count = real_session(out)
        blocked(dotnet, engine)
        killed(dotnet, engine)
        print(f"observability godot: {checks} checks passed ({count} registros conferidos)")
    else:
        print(f"observability report: {checks} checks passed")


if __name__ == "__main__":
    main(sys.argv[1:])
