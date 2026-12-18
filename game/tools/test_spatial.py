"""Protocolo rea.client 0.3.0 e saves espaciais de ponta a ponta, com processos reais (LOTE-045-A).

Uso: python -I -B tools/test_spatial.py <dotnet> <pasta-de-saída> [--godot]
Deixa em <pasta-de-saída> o banco e o estado esperado da execução persistence do Godot e, para o validador
independente, field-result.json e field-saves.db. A sessão de 15 minutos usa só tempo simulado.
"""
import json
import sqlite3
import subprocess
import sys
import time
from contextlib import closing
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_client as base  # noqa: E402
from test_client import STATE, check, decoded, flip, raw_result, rewrite, rows, savetool  # noqa: E402

GAME = base.GAME
SCENARIO = GAME / "client" / "field-scenario.json"
SCHEMA = GAME / "contracts" / "client-response-0.3.schema.json"
VALIDATOR = base.Draft202012Validator(json.loads(SCHEMA.read_text(encoding="utf-8")))
RESULT = {"op": "result"}


def host(dotnet, lines, scenario=SCENARIO, expected=0, saves=None, fault=None, sampled=1):
    """Respostas de um host novo; com ``sampled`` > 1, só uma em cada tantas passa pelo schema (sessões longas)."""
    command = [dotnet, str(base.HOST), str(scenario)] + ([str(saves)] if saves else [])
    done = subprocess.run(command, input=base.encode(lines), capture_output=True, timeout=600, env=base.environment(fault))
    check(done.returncode == expected, f"host exit {done.returncode}: {done.stderr[-300:]!r}")
    replies = done.stdout.splitlines()
    for raw in replies[::sampled]:
        errors = [e.message for e in VALIDATOR.iter_errors(json.loads(raw))]
        check(not errors, f"schema: {errors[:2]} in {raw[:300]!r}")
    return replies


def act(at, kind, entity="hero", **extra):
    return {"at": at, "type": kind, "entity": entity, **extra}


def advances(script, total, size, start=0):
    """Parte um roteiro {tick: [comandos]} em pedidos de ``size`` ticks."""
    lines = []
    for begin in range(start, total, size):
        count = min(size, total - begin)
        commands = [dict(c, at=k) for k in range(count) for c in script.get(begin + k, [])]
        lines.append({"op": "advance", "from": begin, "ticks": count, "commands": commands})
    return lines


def replay(dotnet, reply, out, name, scenario=SCENARIO):
    """Os comandos aceitos, como cenário 0.3.0 no Rea.Headless, dão o mesmo resultado byte a byte."""
    outcome = json.loads(reply)
    check(outcome["segment"] == 0, "only the first segment starts at the scenario")
    document = json.loads(Path(scenario).read_text(encoding="utf-8"))
    document.update(commands=outcome["commands"], ticks=outcome["result"]["tick"])
    path = out / f"{name}-scenario.json"
    path.write_text(json.dumps(document), encoding="utf-8")
    done = subprocess.run([dotnet, str(base.HEADLESS), str(path)], capture_output=True, timeout=120)
    check(done.returncode == 0 and done.stdout == raw_result(reply), f"replay of {name} differs: {done.stdout[:300]!r}")
    return done.stdout


SCRIPT = {0: [act(0, "equip", item="short-blade"), act(0, "steer", heading=20)], 9: [act(0, "steer", heading=77)], 13: [act(0, "stop")],
          30: [act(0, "equip", item="padded-vest"), act(0, "target-nearest")], 61: [act(0, "cast", skill="bolt")], 70: [act(0, "steer", heading=250)],
          95: [act(0, "stop"), act(0, "attack")], 130: [act(0, "use", item="tonic")], 170: [act(0, "steer", heading=33)], 220: [act(0, "stop")]}


def protocol(dotnet, out):
    advance = {"op": "advance", "from": 0, "ticks": 1, "commands": []}
    invalid = [
        b"not json", b"[]", b"{}", b'{"op":"fly"}', b'{"op":"state","x":1}', b"x" * 100_000, {"op": "command", "command": act(0, "attack")},
        {**advance, "from": 1}, {**advance, "from": -1}, {**advance, "ticks": 0}, {**advance, "ticks": 9}, {**advance, "ticks": 1.5}, {**advance, "x": 1},
        {**advance, "commands": [act(1, "stop")]}, {**advance, "commands": [act(0, "stop", entity="golem")]},
        {**advance, "ticks": 2, "commands": [act(1, "stop"), act(0, "stop")]}, {**advance, "commands": [act(0, "steer", heading=256)]},
        {**advance, "commands": [act(0, "steer")]}, {**advance, "commands": [act(0, "move", dx=1, dy=0)]}, {**advance, "commands": [act(0, "stop")] * 33},
        {"op": "migrate", "slot": "field"}, {"op": "migrate", "slot": "field", "from": "field"}, {"op": "save", "slot": "field"},
    ]
    replies = decoded(host(dotnet, [STATE, *invalid, STATE, {"op": "quit"}, STATE]))
    check(len(replies) == len(invalid) + 3, f"{len(replies)} replies: quit must end the host")
    for request, reply in zip(invalid, replies[1:]):
        check(reply["ok"] is False, f"accepted invalid input {request!r:.90}")
    check(replies[-2]["state"] == replies[0]["state"] and replies[0]["state"]["tick"] == 0, "invalid input changed the state")
    codes = {r["error"]["code"] for r in replies[1:-2]}
    check({"OUT_OF_SYNC", "NOT_CONTROLLABLE", "SAVES_UNAVAILABLE", "INVALID_SLOT", "SCHEMA"} <= codes, f"codes {sorted(codes)}")

    # O tamanho do lote não muda a simulação; dois processos dão as mesmas respostas; o Headless reproduz.
    total, results = 400, []
    for size in (1, 3, 8):
        lines = [*advances(SCRIPT, total, size), RESULT, {"op": "restart"}, STATE]
        first = host(dotnet, lines)
        check(size != 8 or first == host(dotnet, lines), "two processes gave different replies")
        check(all(json.loads(r)["ok"] for r in first), "an advance was refused")
        check(json.loads(first[-1])["state"] == replies[0]["state"], "restart did not restore the initial state")
        results.append(base.without_seq(first[-3]))
        outcome = first[-3]
    check(results[0] == results[1] == results[2], "the batch size changed the simulation")
    check(any(c["entity"] != "hero" for c in results[0]["commands"]), "creatures never acted")
    (out / "field-result.json").write_bytes(replay(dotnet, outcome, out, "field-session"))

    # Um pedido repetido não é aplicado de novo; um comando recusado não derruba o lote.
    first = {"op": "advance", "from": 0, "ticks": 4, "commands": [act(0, "attack"), act(0, "steer", heading=0), act(1, "equip", item="short-blade"),
                                                                act(2, "equip", item="padded-vest"), act(3, "stop")]}
    replies = decoded(host(dotnet, [first, first, STATE]))
    check([(r["index"], r["code"]) for r in replies[0]["rejected"]] == [(0, "NO_TARGET"), (3, "NOT_READY")], f"rejected {replies[0]['rejected']}")
    hero = replies[0]["state"]["entities"][1]
    check(hero["id"] == "hero" and hero["x"] == 1_500_000 + 3 * 5_555_556 // 30 and not hero["moving"] and hero["weapon"] == "short-blade", f"hero {hero}")
    check(replies[1]["error"]["code"] == "OUT_OF_SYNC" and replies[2]["state"] == replies[0]["state"], "a repeated request was applied")

    # Falhas simuladas: a latência de teste só atrasa; o conteúdo é o mesmo.
    lines = advances(SCRIPT, 16, 8)
    started = time.monotonic()
    check(host(dotnet, lines, fault="latency@1:200") == host(dotnet, lines) and time.monotonic() - started >= 0.4, "latency fault")


def long_session(dotnet, out):
    """Mais de 15 minutos simulados, direção nova a cada tick: o segmento vira sem recusa, e o save fica nos limites."""
    document = json.loads(SCENARIO.read_text(encoding="utf-8"))
    document["entities"][0]["attributes"]["vitality"] = 10_000_000  # o herói sobrevive a 15 minutos parado entre criaturas
    scenario = out / "long-scenario.json"
    scenario.write_text(json.dumps(document), encoding="utf-8")
    total, before_roll = 27_600, 26_400
    script = {tick: [act(0, "steer", heading=tick * 97 % 256)] for tick in range(total)}
    db = out / "field-saves.db"
    lines = advances(script, total, 8)
    cut = before_roll // 8
    lines[cut:cut] = [{"op": "save", "slot": "full"}, RESULT]
    lines += [{"op": "save", "slot": "rolled"}, RESULT]
    started = time.monotonic()
    raws = host(dotnet, lines, scenario, saves=db, sampled=200)
    elapsed = time.monotonic() - started
    check(all(b'"ok":true' in raw[:80] for raw in raws), "a long session was refused")
    check(not any(json.loads(raw)["rejected"] for raw in raws[:cut]), "a movement command was rejected")
    full, last = json.loads(raws[cut + 1]), json.loads(raws[-1])
    check(full["segment"] == 0 and full["result"]["tick"] == before_roll and len(full["commands"]) > before_roll, "full segment")
    check(last["segment"] == 1 and last["result"]["tick"] == total and len(last["commands"]) < 2000, "the segment did not roll")
    replay(dotnet, raws[cut + 1], out, "full-segment", scenario)
    with closing(sqlite3.connect(db)) as connection:
        sizes = [size for size, in connection.execute("SELECT length(payload) FROM saves ORDER BY slot")]
    check(max(sizes) < 4 * 1024 * 1024, f"save sizes {sizes}")

    # Carregar os dois e terminar a mesma sessão: o mesmo estado, tenha o segmento virado antes ou depois do save.
    tail = advances(script, total, 8, start=before_roll)
    started = time.monotonic()
    again = host(dotnet, [{"op": "load", "slot": "full"}, *tail, RESULT], scenario, saves=db, sampled=50)
    check(base.without_seq(again[-1]) == base.without_seq(raws[-1]), "continuing from the save gave another session")
    rolled = host(dotnet, [{"op": "load", "slot": "rolled"}, RESULT], scenario, saves=db)
    check(base.without_seq(rolled[-1]) == base.without_seq(raws[-1]), "the rolled segment did not survive the save")
    print(json.dumps({"simulated_seconds": total // 30, "requests": len(lines), "seconds": round(elapsed, 1), "save_bytes": sizes,
                      "load_and_finish_seconds": round(time.monotonic() - started, 1)}))


def persistence(dotnet, out):
    db = out / "field-migration.db"
    old_play = base.session()
    old = decoded(base.host(dotnet, [*old_play, {"op": "save", "slot": "quick"}, STATE, RESULT], saves=db))
    legacy = old[-2]["state"]
    before = rows(db)

    replies = decoded(host(dotnet, [STATE, {"op": "load", "slot": "field"}, {"op": "load", "slot": "quick"}, {"op": "recover", "slot": "quick"},
                                    {"op": "save", "slot": "quick", "replace": True}, STATE], saves=db))
    check([r["error"]["code"] for r in replies[1:5]] == ["SAVE_NOT_FOUND", "SAVE_NEEDS_MIGRATION", "SAVE_NEEDS_MIGRATION", "SAVE_INCOMPATIBLE"]
          and replies[5]["state"] == replies[0]["state"] and rows(db) == before, "a grid save was touched without an explicit migration")

    walk = advances({0: [act(0, "steer", heading=90)]}, 16, 8)
    raws = host(dotnet, [{"op": "migrate", "from": "quick", "slot": "field"}, *walk, {"op": "save", "slot": "field"}, RESULT,
                         {"op": "migrate", "from": "quick", "slot": "field"}], saves=db)
    replies = decoded(raws)
    check(replies[0]["save"] == {"slot": "field", "revision": 1, "migratedFrom": "quick"} and replies[0]["state"]["tick"] == 0, "migration")
    kept = ("id", "health", "energy", "experience", "level", "target", "weapon", "armor", "accessory", "inventory", "alive")
    check([[e[k] for k in kept] for e in replies[0]["state"]["entities"]] == [[e[k] for k in kept] for e in legacy["entities"]], "the migration lost something")
    check(replies[3]["save"] == {"slot": "field", "revision": 2} and replies[5]["error"]["code"] == "SAVE_CONFLICT", "save after the migration")
    check([r for r in rows(db) if r[0] == "quick"] == before, "the original save changed")
    check(len(list(out.glob("field-migration.db.pre-spatial*.bak"))) == 1 and rows(out / "field-migration.db.pre-spatial.bak") == before, "backup")
    # O cliente de grade continua abrindo o original, e recusa o novo sem estragá-lo.
    grid = base.host(dotnet, [{"op": "load", "slot": "quick"}, RESULT, {"op": "load", "slot": "field"}, {"op": "save", "slot": "field", "replace": True}], saves=db)
    check(base.without_seq(grid[1]) == {k: v for k, v in old[-1].items() if k != "seq"}, "the grid client no longer reads its save")
    check([json.loads(r)["error"]["code"] for r in grid[2:]] == ["SAVE_INCOMPATIBLE"] * 2, "the grid client accepted a spatial save")
    again = host(dotnet, [{"op": "load", "slot": "field"}, RESULT], saves=db)
    check(raw_result(again[1]) == raw_result(raws[4]), "loading gave another session")

    # Revisão estragada, outro cenário e save pendente: recusas sem efeito.
    rewrite(db, "field", 2, flip)
    replies = decoded(host(dotnet, [STATE, {"op": "load", "slot": "field"}, STATE, {"op": "recover", "slot": "field"}, {"op": "save", "slot": "field"}], saves=db))
    check(replies[1]["error"]["code"] == "SAVE_CORRUPTED" and replies[2]["state"] == replies[0]["state"], "a damaged revision was loaded")
    check(replies[3]["save"] == {"slot": "field", "revision": 1, "damaged": [2]} and replies[4]["save"]["revision"] == 3, "explicit recovery")
    rewrite(db, "field", 3, lambda p: p.replace(b'"heading":0', b'"heading":1', 1), keep_hash=False)
    check(decoded(host(dotnet, [{"op": "load", "slot": "field"}], saves=db))[0]["error"]["code"] == "SAVE_CORRUPTED", "a tampered save was loaded")
    other = out / "field-other.db"
    battle = GAME / "fixtures" / "valid" / "battle.json"
    savetool(dotnet, "save", other, "pending", battle, 2)
    savetool(dotnet, "save", other, "other", battle, 1000)
    savetool(dotnet, "migrate", other, "other", "moved")
    before = rows(other)
    replies = decoded(host(dotnet, [{"op": "migrate", "from": "pending", "slot": "a"}, {"op": "migrate", "from": "other", "slot": "a"},
                                    {"op": "migrate", "from": "none", "slot": "a"}, {"op": "load", "slot": "moved"}], saves=other))
    check([r["error"]["code"] for r in replies] == ["SAVE_OTHER_SCENARIO", "SAVE_OTHER_SCENARIO", "SAVE_NOT_FOUND", "SAVE_OTHER_SCENARIO"]
          and rows(other) == before, f"migration refusals {replies}")

    # Para a execução persistence do Godot.
    gui = out / "field-gui.db"
    base.host(dotnet, [*old_play, {"op": "save", "slot": "quick"}], saves=gui)
    (out / "field-gui-expected.json").write_text(json.dumps(legacy), encoding="utf-8")


def godot(dotnet, out):
    results = []
    for name in ("first", "second", "spatial", "persistence"):
        report = out / f"godot-field-{name}.json"
        summary = json.loads(report.read_text(encoding="utf-8"))
        print("godot field", name, json.dumps(summary))
        check(summary["mismatches"] == [] and summary["checks"] > 60, f"{name}: the client differs from the Core")
        check(summary["divergences"] == 0 and summary["compared"] > 0, f"{name}: prediction differs from the Core")
        reply = Path(f"{report}.result").read_bytes().strip()
        check(not list(VALIDATOR.iter_errors(json.loads(reply))), f"{name}: result schema")
        if name in ("first", "second"):
            check(summary["creatures_left"] == 0 and summary["hero_alive"] and int(summary["hero_level"]) > 1, "demo not completed")
            replay(dotnet, reply, out, f"field-{name}")
            results.append(reply)
        elif name == "spatial":
            check(summary["spatial"]["random_ticks"] >= 10_000 and summary["spatial"]["random_divergences"] == 0, "random inputs")
            check(all(0 <= r <= 8 for r in summary["spatial"]["focus_residual_ticks"]), "residual after losing focus")
            for window in ("spatial-late", "spatial-hung"):
                check(summary["waits"][window]["frame_ms_max"] < 250, f"interface blocked during {window}")
        else:
            gui = rows(out / "field-gui.db")
            check([r[:2] for r in gui] == [("field", 1), ("field", 2), ("quick", 1)], f"gui revisions {gui}")
    check(raw_result(results[0]) == raw_result(results[1]), "appearance or a second run changed the Core result")


def main():
    dotnet, out = sys.argv[1], Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    if "--godot" in sys.argv:
        godot(dotnet, out)
    else:
        protocol(dotnet, out)
        long_session(dotnet, out)
        persistence(dotnet, out)
    print(f"spatial{' godot' if '--godot' in sys.argv else ' protocol'}: {base.checks} checks passed")


if __name__ == "__main__":
    main()
