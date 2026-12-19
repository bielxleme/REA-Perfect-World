"""Comportamento das criaturas no Vale, de ponta a ponta, com processos reais (LOTE-046-C).

Uso: python -I -B tools/test_behaviour.py <dotnet> <pasta-de-saída>
Deixa em <pasta-de-saída> behaviour-result.json, behaviour-saves.db e behaviour-migration.db para o validador
independente. Só dados sintéticos e tempo simulado.
"""
import ctypes
import json
import math
import subprocess
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_client as base  # noqa: E402
import test_region as region  # noqa: E402
import test_spatial as flat  # noqa: E402
import validate_contracts as contracts  # noqa: E402
from test_client import STATE, check, decoded, rows  # noqa: E402

GAME = base.GAME
SCENARIO = GAME / "client" / "region-behavior-scenario.json"
PLAIN = GAME / "client" / "region-scenario.json"
VALIDATOR = contracts.validator("client-response-0.5.schema.json", ("scenario-0.5.schema.json",))
RESULT = {"op": "result"}
M = 1_000_000
act = flat.act


def heading(dx, dy):
    return round(math.atan2(dy, dx) / (2 * math.pi) * 256) % 256


def run_host(dotnet, lines, scenario=SCENARIO, saves=None):
    """Respostas de um host novo para uma lista de pedidos, cada uma conferida pelo esquema do protocolo."""
    command = [dotnet, str(base.HOST), str(scenario)] + ([str(saves)] if saves else [])
    done = subprocess.run(command, input=base.encode(lines), capture_output=True, timeout=600, env=base.environment())
    check(done.returncode == 0, f"host exit {done.returncode}: {done.stderr[-300:]!r}")
    return done.stdout.splitlines()


class Session(region.Session):
    """Host interativo com o esquema 0.5.0; guarda os comandos (em tick absoluto), os eventos e os modos vistos."""

    def __init__(self, dotnet, scenario=SCENARIO):
        self.process = subprocess.Popen([dotnet, str(base.HOST), str(scenario)], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                        stderr=subprocess.PIPE, env=base.environment())
        self.tick, self.last, self.script, self.events, self.seen = 0, None, {}, [], {}
        self.state = self.ask(STATE)["state"]

    def ask(self, message):
        line = json.dumps(message).encode() + b"\n"
        start = time.perf_counter()
        self.process.stdin.write(line)
        self.process.stdin.flush()
        self.last = self.process.stdout.readline()
        self.elapsed = time.perf_counter() - start  # só o host: a conferência do esquema fica de fora
        check(bool(self.last), "the host closed")
        reply = json.loads(self.last)
        errors = [e.message for e in VALIDATOR.iter_errors(reply)]
        check(not errors, f"schema: {errors[:2]}")
        return reply

    def step(self, *commands, ticks=3):
        for command in commands:
            self.script.setdefault(self.tick, []).append(command)
        reply = self.ask({"op": "advance", "from": self.tick, "ticks": ticks, "commands": list(commands)})
        check(reply["ok"], f"refused: {reply.get('error')}")
        self.tick += ticks
        self.state = reply["state"]
        self.events += reply["events"]
        for e in self.state["entities"]:
            if e["mind"]:
                self.seen.setdefault(e["id"], set()).add(e["mind"]["mode"])
        return reply

    def entity(self, name):
        return next(e for e in self.state["entities"] if e["id"] == name)

    def toward(self, x, y):
        hero = self.entity("hero")
        return act(0, "steer", heading=heading(x * M - hero["x"], y * M - hero["y"]))

    def distance(self, x, y):
        hero = self.entity("hero")
        return math.hypot(x - hero["x"] / M, y - hero["y"] / M)

    def go(self, *points):
        for x, y in points:
            for _ in range(200):
                if self.distance(x, y) < 0.45 or not self.entity("hero")["alive"]:
                    break
                self.step(self.toward(x, y))
        self.step(act(0, "stop"))

    def approach(self, name, within):
        for _ in range(200):
            creature = self.entity(name)
            x, y = creature["x"] / M, creature["y"] / M
            if self.distance(x, y) <= within:
                break
            self.step(self.toward(x, y))
        self.step(act(0, "stop"))

    def hit(self, name):
        """Espera o intervalo, escolhe o alvo e ataca uma vez."""
        while self.tick < self.entity("hero")["readyAt"]:
            self.step()
        reply = self.step(act(0, "target", target=name), act(0, "attack"))
        check(not reply["rejected"], f"hit on {name} refused: {reply['rejected']}")

    def by(self, kind, name):
        return [e for e in self.events if e["type"] == kind and e["entity"] == name]


def journey(dotnet):
    """O percurso: passivo (slime-a), reativo (slime-b) até cair e ressurgir, agressivo (golem) até desistir e voltar."""
    session = Session(dotnet)
    profiles = {e["id"]: e["mind"]["profile"] for e in session.state["entities"] if e["mind"]}
    check(profiles == {"slime-a": "passive", "slime-b": "reactive", "golem": "aggressive"}, f"profiles {profiles}")
    refused = session.ask({"op": "advance", "from": 0, "ticks": 1, "commands": [act(0, "stop", entity="golem")]})
    check(not refused["ok"] and refused["error"]["code"] == "NOT_CONTROLLABLE", "a creature accepted a command")

    session.go((12.5, 40.2), (17, 39.2), (23, 37.5), (29, 35))
    session.approach("slime-a", 1.3)
    session.hit("slime-a")
    for _ in range(60):
        session.step()
    check(not session.by("damaged", "slime-a") and not session.by("targeted", "slime-a"), "the passive creature answered")
    check(session.entity("slime-a")["health"] < session.entity("slime-a")["maxHealth"], "the passive creature was not hit")

    session.go((29, 35), (30, 41), (38, 42))
    check(not session.by("targeted", "slime-b"), "the reactive creature started the fight")
    session.approach("slime-b", 1.3)
    session.hit("slime-b")
    check(session.entity("slime-b")["target"] == "hero", "the reactive creature did not answer")
    fighting = session.tick
    for _ in range(40):
        if not session.entity("slime-b")["alive"] or not session.entity("hero")["alive"]:
            break
        session.approach("slime-b", 1.4)
        session.hit("slime-b")
    check(session.by("damaged", "slime-b"), "the reactive creature never struck")
    check(not session.entity("slime-b")["alive"] and len(session.by("gained", "hero")) == 1, "no single reward for the defeat")
    session.go((38, 42))
    respawning = session.tick
    for _ in range(200):
        if session.by("respawned", "slime-b"):
            break
        session.step(ticks=8)
    again = session.entity("slime-b")
    check(again["alive"] and again["health"] == again["maxHealth"] and again["target"] is None, f"respawn: {again}")
    check(len(session.by("gained", "hero")) == 1, "the respawn paid again")

    session.go((30, 41), (23, 37.5), (17, 39.2), (11, 40.2), (9, 35), (10.5, 28), (14, 22), (16, 17.5))
    check(session.entity("hero")["alive"], "the hero died on the way")
    for _ in range(200):
        if session.entity("golem")["target"] == "hero":
            break
        golem = session.entity("golem")
        session.step(session.toward(golem["x"] / M, golem["y"] / M))
    session.step(act(0, "stop"))
    check(session.entity("golem")["target"] == "hero", "the aggressive creature never noticed the hero")
    check(session.entity("golem")["health"] == session.entity("golem")["maxHealth"], "the golem was hit before noticing")
    chasing = session.tick
    session.go((14, 22), (10.5, 28), (9, 35))  # o herói foge pela trilha
    for _ in range(200):
        if session.entity("golem")["mind"]["mode"] in ("idle", "patrol"):
            break
        session.step(ticks=8)
    golem = session.entity("golem")
    check(golem["target"] is None and golem["mind"]["mode"] in ("idle", "patrol"), f"the golem did not give up: {golem['mind']}")
    check({"chase", "return"} <= session.seen["golem"], f"golem modes {session.seen['golem']}")
    session.process.stdin.close()
    session.process.wait(timeout=30)
    seen = {name: sorted(modes) for name, modes in session.seen.items()}
    print(f"behaviour journey: {session.tick} ticks, hero health {session.entity('hero')['health']}, modes {json.dumps(seen)}")
    return session, {"fight": fighting, "respawn": respawning, "chase": chasing}


def determinism(dotnet, out, session):
    """O roteiro gravado, em lotes de 1 e de 8 ticks e em dois processos, dá o mesmo; o Headless reproduz."""
    results, outcome = [], None
    for size in (1, 8, 8):
        outcome = run_host(dotnet, [*flat.advances(session.script, session.tick, size), RESULT])[-1]
        results.append(base.without_seq(outcome))
    check(results[0] == results[1] == results[2], "the batch size or the process changed the simulation")
    check(results[0]["result"]["version"] == "0.5.0", "result version")
    (out / "behaviour-result.json").write_bytes(flat.replay(dotnet, outcome, out, "behaviour-session", SCENARIO))


def saves(dotnet, out, session, marks):
    """Salvar no meio do combate, da contagem do ressurgimento e da perseguição; carregar dá o mesmo que seguir."""
    for stale in out.glob("behaviour-saves.db*"):
        stale.unlink()
    db = out / "behaviour-saves.db"
    for label, mark in marks.items():
        head = flat.advances(session.script, mark, 3)
        tail = flat.advances(session.script, min(session.tick, mark + 600), 3, start=mark)
        whole = decoded(run_host(dotnet, [*head, {"op": "save", "slot": label}, *tail, STATE], saves=db))
        check(whole[len(head)]["save"]["slot"] == label, f"{label}: no save: {whole[len(head)]}")
        resumed = decoded(run_host(dotnet, [{"op": "load", "slot": label}, *tail, STATE], saves=db))
        check(resumed[0]["state"]["tick"] == mark, f"{label}: loading moved the clock")
        check(resumed[-1]["state"] == whole[-1]["state"], f"{label}: the resumed run diverged")


def migration(dotnet, out):
    """Um save do Vale sem comportamento (0.3.0) só entra pelo pedido explícito, com backup e sem tocar no original."""
    for stale in out.glob("behaviour-migration.db*"):
        stale.unlink()
    db = out / "behaviour-migration.db"
    script = {0: [act(0, "steer", heading=200)], 30: [act(0, "stop")]}
    command = [dotnet, str(base.HOST), str(PLAIN), str(db)]
    done = subprocess.run(command, input=base.encode([*flat.advances(script, 40, 8), {"op": "save", "slot": "region"}, STATE]),
                          capture_output=True, timeout=600, env=base.environment())
    check(done.returncode == 0, f"host exit {done.returncode}")
    old = decoded(done.stdout.splitlines())
    before = rows(db)
    replies = decoded(run_host(dotnet, [STATE, {"op": "load", "slot": "region"}, {"op": "save", "slot": "region", "replace": True}, STATE], saves=db))
    check(replies[1]["error"]["code"] == "SAVE_NEEDS_MIGRATION" and replies[2]["error"]["code"] == "SAVE_INCOMPATIBLE"
          and replies[-1]["state"] == replies[0]["state"] and rows(db) == before, f"an old save was touched: {[r.get('error') for r in replies]}")
    moved = decoded(run_host(dotnet, [{"op": "migrate", "from": "region", "slot": "valley"}, {"op": "migrate", "from": "region", "slot": "valley"},
                                      {"op": "advance", "from": 0, "ticks": 8, "commands": []}, {"op": "save", "slot": "valley"}], saves=db))
    check(moved[0].get("save") == {"slot": "valley", "revision": 1, "migratedFrom": "region"}, f"migration {moved[0].get('error')}")
    was, now = ({e["id"]: (e["x"], e["y"], e["health"], e["experience"]) for e in reply["state"]["entities"]} for reply in (old[-1], moved[0]))
    check(was == now and moved[0]["state"]["tick"] == 0, "the migration lost something")
    check(moved[1]["error"]["code"] == "SAVE_CONFLICT" and moved[3]["save"]["revision"] == 2, "refusals")
    check([r for r in rows(db) if r[0] == "region"] == before and len(list(out.glob("behaviour-migration.db.pre-behavior*.bak"))) == 1,
          "original or backup")


def crowd(document, count):
    """Mais criaturas em chão livre em volta do trajeto da carga, com os três perfis alternados."""
    physics, terrain = document["physics"], document["terrain"]
    template = next(e for e in document["entities"] if e["id"] == "slime-a")
    next(e for e in document["entities"] if e["id"] == "hero")["attributes"]["vitality"] = 100_000  # aguenta o bando até o fim
    taken = [(e["x"], e["y"]) for e in document["entities"]]
    spots = sorted(((column * M, row * M) for row in range(8, 50, 2) for column in range(8, 50, 2)),
                   key=lambda spot: ((spot[0] - 22 * M) ** 2 + (spot[1] - 33 * M) ** 2, spot))
    added = 0
    for x, y in spots:
        if (added == count or any(abs(x - a) < 2 * M and abs(y - b) < 2 * M for a, b in taken)
                or contracts.blocked(terrain, physics, x, y, contracts.support(terrain, physics, x, y))):
            continue
        entity = json.loads(json.dumps(template))
        entity.update(id=f"extra-{added:02}", x=x, y=y)
        entity["behavior"].update(profile=("aggressive", "aggressive", "reactive", "passive")[added % 4], patrol=3 * M)
        document["entities"].append(entity)
        taken.append((x, y))
        added += 1
    check(added == count, f"only {added} free spots")
    return document


class Counters(ctypes.Structure):
    _fields_ = [("cb", ctypes.c_uint32), ("faults", ctypes.c_uint32), *[(n, ctypes.c_size_t) for n in (
        "peak", "working", "qpp", "qp", "qnp", "qn", "pagefile", "peak_pagefile")]]


def peak_memory(process):
    """Pico de memória residente do host, em MiB; None fora do Windows."""
    if sys.platform != "win32":
        return None
    counters = Counters(cb=ctypes.sizeof(Counters))
    query = ctypes.windll.psapi.GetProcessMemoryInfo
    query.argtypes = [ctypes.c_void_p, ctypes.POINTER(Counters), ctypes.c_uint32]
    return counters.peak // (1 << 20) if query(int(process._handle), ctypes.byref(counters), counters.cb) else None


def load(dotnet, out, count=60, ticks=2400):
    """60 criaturas ao mesmo tempo: sem sobreposição, sempre em chão livre, dentro do tempo real; custo registrado."""
    document = crowd(json.loads(SCENARIO.read_text(encoding="utf-8")), count - 3)
    path = out / "behaviour-crowd-scenario.json"
    path.write_text(json.dumps(document), encoding="utf-8")
    physics, terrain, radius = document["physics"], document["terrain"], document["physics"]["radius"]
    session = Session(dotnet, path)
    times, chasing, struck = [], 0, 0
    for step in range(ticks // 8):
        x, y = ((24, 30), (34, 30), (24, 40), (14, 30))[(step // 60) % 4]
        commands = [session.toward(x, y)] if session.entity("hero")["alive"] else []
        reply = session.step(*commands, ticks=8)
        times.append(session.elapsed)
        chasing = max(chasing, sum(1 for e in reply["state"]["entities"] if e["mind"] and e["mind"]["mode"] in ("chase", "attack")))
        struck += sum(1 for e in reply["events"] if e["type"] == "damaged" and e["entity"] != "hero")
        if step % 10 == 0:
            alive = [e for e in reply["state"]["entities"] if e["alive"]]
            check(not any(contracts.blocked(terrain, physics, e["x"], e["y"], e["z"]) for e in alive if e["kind"] == "creature"),
                  "a creature inside a wall")
            check(not any(abs(a["x"] - b["x"]) < 2 * radius and abs(a["y"] - b["y"]) < 2 * radius
                          for i, a in enumerate(alive) for b in alive[i + 1:]), "bodies overlap")
    memory = peak_memory(session.process)
    session.process.stdin.close()
    session.process.wait(timeout=60)
    ordered = sorted(times)
    figures = {"creatures": count, "ticks": ticks, "maxChasing": chasing, "creatureHits": struck,
               "requestOf8TicksMs": {"mean": round(1000 * sum(times) / len(times), 1),
                                     "p95": round(1000 * ordered[len(ordered) * 95 // 100], 1), "max": round(1000 * ordered[-1], 1)},
               "hostPeakMiB": memory}
    print("behaviour load:", json.dumps(figures))
    check(figures["requestOf8TicksMs"]["mean"] < 8000 / 30, "slower than real time")
    check(chasing >= 3 and struck > 0, "the crowd never engaged")


def main():
    dotnet, out = sys.argv[1], Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    session, marks = journey(dotnet)
    determinism(dotnet, out, session)
    saves(dotnet, out, session, marks)
    migration(dotnet, out)
    load(dotnet, out)
    print(f"behaviour: {base.checks} checks passed")


if __name__ == "__main__":
    main()
