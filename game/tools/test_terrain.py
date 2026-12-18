"""Protocolo rea.client 0.4.0, saves 0.3.0 e migração para o terreno de ponta a ponta, com processos reais (LOTE-045-B).

Uso: python -I -B tools/test_terrain.py <dotnet> <pasta-de-saída> [--godot]
Deixa em <pasta-de-saída> terrain-result.json e terrain-saves.db para o validador independente e, para o Godot, o banco e
o estado esperado da execução terrain-persistence.
"""
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_client as base  # noqa: E402
import test_spatial as flat  # noqa: E402
import validate_contracts as contracts  # noqa: E402
from test_client import STATE, check, decoded, raw_result, rows  # noqa: E402

GAME = base.GAME
SCENARIO = GAME / "client" / "terrain-scenario.json"
VALIDATOR = contracts.validator("client-response-0.4.schema.json", ("scenario-0.4.schema.json",))
RESULT = {"op": "result"}
act = flat.act


def host(dotnet, lines, scenario=SCENARIO, expected=0, saves=None, fault=None):
    """Como test_spatial.host, com o schema 0.4.0 de cada resposta."""
    import subprocess
    command = [dotnet, str(base.HOST), str(scenario)] + ([str(saves)] if saves else [])
    done = subprocess.run(command, input=base.encode(lines), capture_output=True, timeout=600, env=base.environment(fault))
    check(done.returncode == expected, f"host exit {done.returncode}: {done.stderr[-300:]!r}")
    replies = done.stdout.splitlines()
    for raw in replies:
        errors = [e.message for e in VALIDATOR.iter_errors(json.loads(raw))]
        check(not errors, f"schema: {errors[:2]} in {raw[:300]!r}")
    return replies


def hero(reply):
    return next(e for e in reply["state"]["entities"] if e["id"] == "hero")


# Anda, salta duas vezes (a segunda no ar, recusada), sobe a rampa suave, desce e pára.
SCRIPT = {0: [act(0, "equip", item="short-blade"), act(0, "steer", heading=64)], 20: [act(0, "stop")], 21: [act(0, "jump")],
          25: [act(0, "jump")], 60: [act(0, "steer", heading=0)], 140: [act(0, "stop")], 150: [act(0, "steer", heading=160)],
          200: [act(0, "stop"), act(0, "jump")], 230: [act(0, "target-nearest")]}


def protocol(dotnet, out):
    first = decoded(host(dotnet, [STATE]))[0]["state"]
    check(first["terrain"]["id"] == "proving-ground" and first["physics"]["radius"] == 300_000 and first["tick"] == 0, "the first state lacks the geometry")
    check(all(e["z"] == 0 and e["grounded"] and e["vz"] == 0 for e in first["entities"] if e["id"] in ("hero", "golem")), "start heights")
    plateau = next(e for e in first["entities"] if e["id"] == "slime-b")
    check(plateau["z"] == 1_000_000, f"slime-b should start on the plateau: {plateau['z']}")

    advance = {"op": "advance", "from": 0, "ticks": 1, "commands": []}
    invalid = [{**advance, "commands": [act(0, "jump", entity="golem")]}, {**advance, "commands": [act(0, "jump", x=1)]},
               {**advance, "commands": [act(0, "fly")]}, {**advance, "from": 1}]
    replies = decoded(host(dotnet, [STATE, *invalid, STATE]))
    check([r["ok"] for r in replies[1:-1]] == [False] * 4 and replies[-1]["state"] == replies[0]["state"], "invalid input changed the state")
    check(replies[1]["error"]["code"] == "NOT_CONTROLLABLE", "jumping with a creature")

    # O mesmo comando num host plano (0.3.0) é recusado.
    plain = decoded(flat.host(dotnet, [{**advance, "commands": [act(0, "jump")]}, STATE]))
    check(plain[0]["ok"] is False and plain[1]["ok"], "the flat host accepted a jump")

    # Salto: sobe, fica no ar, o segundo é recusado, pousa no mesmo ponto; o intervalo do combate não muda.
    one = decoded(host(dotnet, [{**advance, "ticks": 5, "commands": [act(0, "jump"), act(3, "jump")]}, *flat.advances({}, 45, 8, start=5)]))
    air, down = hero(one[0]), hero(one[-1])
    check(one[0]["rejected"] == [{"index": 1, "code": "NOT_GROUNDED"}], f"rejected {one[0]['rejected']}")
    check(air["z"] == 818_330 and air["vz"] == 247_000 - 5 * 27_778 and not air["grounded"], f"in the air: {air}")
    check(down["z"] == 0 and down["vz"] == 0 and down["grounded"] and down["readyAt"] == air["readyAt"] == 0, f"landed: {down}")

    # O tamanho do lote não muda a simulação; dois processos dão as mesmas respostas; o Headless reproduz.
    total, results = 260, []
    for size in (1, 3, 8):
        lines = [*flat.advances(SCRIPT, total, size), RESULT, {"op": "restart"}, STATE]
        run = host(dotnet, lines)
        check(size != 8 or run == host(dotnet, lines), "two processes gave different replies")
        check(all(json.loads(r)["ok"] for r in run), "an advance was refused")
        check(json.loads(run[-1])["state"] == first, "restart did not restore the initial state")
        results.append(base.without_seq(run[-3]))
        outcome = run[-3]
    check(results[0] == results[1] == results[2], "the batch size changed the simulation")
    check(any(c["type"] == "jump" for c in results[0]["commands"]) and results[0]["result"]["version"] == "0.4.0", "no jump was recorded")
    (out / "terrain-result.json").write_bytes(flat.replay(dotnet, outcome, out, "terrain-session", SCENARIO))


def persistence(dotnet, out):
    """Salvar no ar e retomar; migrar um save do espaço plano (0.2.0) para o terreno, sem tocar no original."""
    for stale in out.glob("terrain*.db*"):
        stale.unlink()
    db = out / "terrain-saves.db"
    up = [*flat.advances({0: [act(0, "steer", heading=64)], 20: [act(0, "stop")], 21: [act(0, "jump")]}, 25, 5)]
    run = decoded(host(dotnet, [*up, STATE, {"op": "save", "slot": "terrain"}, RESULT, *flat.advances({}, 40, 8, start=25), STATE], saves=db))
    midair = hero(run[len(up)])
    check(not midair["grounded"] and midair["vz"] != 0 and midair["z"] > 0, f"not in the air: {midair}")
    saved = [r for r in run if r.get("save", {}).get("revision") == 1]
    check(saved and saved[0]["save"]["slot"] == "terrain", "no save")
    ended = hero(run[-1])
    check(ended["grounded"] and ended["vz"] == 0 and ended["z"] < midair["z"], "the uninterrupted run did not land")
    resumed = decoded(host(dotnet, [{"op": "load", "slot": "terrain"}, *flat.advances({}, 40, 8, start=25), STATE], saves=db))
    check(hero(resumed[0]) == midair, "loading did not restore the vertical state")
    check(hero(resumed[-1]) == ended and resumed[-1]["state"] == run[-1]["state"], "the resumed run ended elsewhere")
    check(rows(db) == rows(db), "rows")

    # Migração: um save 0.2.0 no slot "field", feito pelo cliente do LOTE-045-A.
    legacy = out / "terrain-migration.db"
    old = decoded(flat.host(dotnet, [*flat.advances({0: [act(0, "steer", heading=64)], 10: [act(0, "stop")]}, 40, 8),
                                     {"op": "save", "slot": "field"}, STATE], saves=legacy))
    before = rows(legacy)
    old_hero = hero(old[-1])
    replies = decoded(host(dotnet, [STATE, {"op": "load", "slot": "field"}, {"op": "recover", "slot": "field"},
                                    {"op": "save", "slot": "field", "replace": True}, STATE], saves=legacy))
    check(replies[1]["error"]["code"] == "SAVE_NEEDS_MIGRATION" and replies[3]["error"]["code"] == "SAVE_INCOMPATIBLE" and replies[-1]["state"] == replies[0]["state"] and rows(legacy) == before,
          f"a flat save was touched without an explicit migration: {[r.get('error') for r in replies]}")
    moved = decoded(host(dotnet, [{"op": "migrate", "from": "field", "slot": "terrain"}, {"op": "migrate", "from": "field", "slot": "terrain"},
                                  {"op": "migrate", "from": "none", "slot": "x"}, {"op": "save", "slot": "terrain"}], saves=legacy))
    check(moved[0]["save"] == {"slot": "terrain", "revision": 1, "migratedFrom": "field"} and moved[0]["state"]["tick"] == 0, f"migration {moved[0].get('error')}")
    new_hero = hero(moved[0])
    check((new_hero["x"], new_hero["y"], new_hero["health"]) == (old_hero["x"], old_hero["y"], old_hero["health"]) and new_hero["grounded"], "the migration lost something")
    check(moved[1]["error"]["code"] == "SAVE_CONFLICT" and moved[2]["error"]["code"] == "SAVE_NOT_FOUND" and moved[3]["save"]["revision"] == 2, "refusals")
    check([r for r in rows(legacy) if r[0] == "field"] == before and len(list(out.glob("terrain-migration.db.pre-terrain*.bak"))) == 1, "original or backup")
    # O cliente plano continua lendo o próprio slot e recusa o do terreno, sem estragá-lo.
    again = flat.host(dotnet, [{"op": "load", "slot": "field"}, {"op": "load", "slot": "terrain"}], saves=legacy)
    check(json.loads(again[0])["ok"] and json.loads(again[1])["error"]["code"] == "SAVE_OTHER_SCENARIO", "the flat client and the terrain slot")

    # Para a execução terrain-persistence do Godot: um save do espaço plano em "field".
    gui = out / "terrain-gui.db"
    flat.host(dotnet, [*flat.advances({0: [act(0, "steer", heading=64)], 10: [act(0, "stop")]}, 40, 8), {"op": "save", "slot": "field"}], saves=gui)
    (out / "terrain-gui-expected.json").write_text(json.dumps(old[-1]["state"]), encoding="utf-8")


def static_scenario(out):
    """O cenário do cliente com as criaturas paradas: a previsão do Godot pode ser igual ao Core em todos os ticks."""
    document = json.loads(SCENARIO.read_text(encoding="utf-8"))
    for entity in document["entities"]:
        if entity["kind"] == "creature":
            entity["speed"] = 0
    path = out / "terrain-static-scenario.json"
    path.write_text(json.dumps(document), encoding="utf-8")
    return path


def godot(dotnet, out):
    for name in ("terrain", "terrain-persistence"):
        report = out / f"godot-{name}.json"
        summary = json.loads(report.read_text(encoding="utf-8"))
        print("godot", name, json.dumps(summary)[:600])
        check(summary["mismatches"] == [] and summary["checks"] > 40, f"{name}: the client differs from the Core")
        check(summary["divergences"] == 0 and summary["compared"] > 0, f"{name}: prediction differs from the Core")
        reply = Path(f"{report}.result").read_bytes().strip()
        check(not list(VALIDATOR.iter_errors(json.loads(reply))), f"{name}: result schema")
        if name == "terrain":
            check(summary["terrain"]["random_ticks"] >= 10_000 and summary["terrain"]["random_divergences"] == 0, "random inputs")
            check(summary["terrain"]["jumps"] > 100, "the random run did not jump")


def main():
    dotnet, out = sys.argv[1], Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    static_scenario(out)
    if "--godot" in sys.argv:
        godot(dotnet, out)
    else:
        protocol(dotnet, out)
        persistence(dotnet, out)
    print(f"terrain{' godot' if '--godot' in sys.argv else ' protocol'}: {base.checks} checks passed")


if __name__ == "__main__":
    main()
