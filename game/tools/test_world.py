"""Chão persistente no Vale, de ponta a ponta, com processos reais (LOTE-048-B-R2).

Uso: python -I -B tools/test_world.py <dotnet> <pasta-de-saída>
Deixa em <pasta-de-saída> world-result.json, world-saves.db e world-migration.db para o validador independente, e
world-gui.db (10.000 drops), usado pela suíte do cliente. Só dados sintéticos e tempo simulado.
"""
import hashlib
import json
import sqlite3
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_drops as drops  # noqa: E402  (ajusta os módulos anteriores; o que segue os ajusta de novo)
import test_loot as loot  # noqa: E402
import test_behaviour as behaviour  # noqa: E402
import test_client as base  # noqa: E402
import test_combat as combat  # noqa: E402
import test_spatial as flat  # noqa: E402
import validate_contracts as contracts  # noqa: E402
from test_client import STATE, check, decoded, rows  # noqa: E402

OLD = base.GAME / "client" / "region-drops-scenario.json"  # o 0.10.0 do LOTE-048-B-R1
SCENARIO = base.GAME / "client" / "region-world-scenario.json"
OLD_VALIDATOR = drops.VALIDATOR
VALIDATOR = contracts.validator("client-response-0.11.schema.json", ("scenario-0.11.schema.json",))
RESULT, act = behaviour.RESULT, behaviour.act
START = json.loads(SCENARIO.read_text(encoding="utf-8"))
CAPACITY = START["loot"]["capacity"]
SHOWN, M = 128, 1_000_000
RESERVED = sum((t["gold"]["max"] > 0) + len(t["items"]) for t in START["loot"]["tables"])  # todas as criaturas vivas


def use(scenario, validator):
    loot.SCENARIO = behaviour.SCENARIO = scenario
    behaviour.VALIDATOR = validator


class Session(loot.Session):
    def __init__(self, dotnet, scenario):
        combat.Session.__init__(self, dotnet, scenario)

    def ground(self):
        return self.state["ground"]

    def close(self):
        self.process.stdin.close()
        self.process.wait(timeout=60)


def tight(out):
    """O Vale com o menor chão que o cenário aceita: cabe só o que as três criaturas vivas podem deixar."""
    document = json.loads(SCENARIO.read_text(encoding="utf-8"))
    document["loot"]["capacity"] = RESERVED
    path = out / "world-tight-scenario.json"
    path.write_text(json.dumps(document), encoding="utf-8")
    return path


def journey(dotnet, path):
    """O slime cai, não cabe voltar, nada se perde; coletando, ele volta sozinho."""
    session, marks = Session(dotnet, path), {}
    check(session.ground() == {"total": 0, "capacity": RESERVED, "held": 0}, f"a clean start: {session.ground()}")
    for uid, slot in (("hero:1", "weapon"), ("hero:2", "armor")):
        session.gear("equip", uid=uid, slot=slot)
    session.go((30, 41), (38, 42))
    fallen = session.fell("slime-b")
    check(fallen and session.ground()["total"] == len(fallen), f"the reward did not fall: {session.ground()}")
    delay = next(e for e in START["entities"] if e["id"] == "slime-b")["behavior"]["respawn"]
    session.go((34.5, 42), (30, 41))
    lying = session.drops()
    for _ in range(delay // 8 + 30):
        session.step(ticks=8)
    check(not session.entity("slime-b")["alive"] and session.ground()["held"] == 1 and session.drops() == lying,
          f"it came back without room, or something moved: {session.ground()}")
    check(not [e for e in session.events if e["type"] in ("respawned", "expired", "withheld", "collected")], "the wait touched a reward")
    marks["held"] = session.tick

    gold, owned = int(session.hero()["gold"]), session.owned()
    for drop in lying:
        session.do("fetch", drop=drop["id"])
        check(session.until(lambda: session.hero()["fighter"]["fetch"] is None, 900), "never arrived")
        if drop["item"] is None:
            gold += drop["quantity"]
        else:
            owned[drop["item"]] += drop["quantity"]
    check((int(session.hero()["gold"]), session.owned()) == (gold, owned) and session.ground()["total"] == 0, "conservation")
    check(session.until(lambda: session.entity("slime-b")["alive"], 30) and session.ground()["held"] == 0, "no respawn after collecting")
    marks["back"] = session.tick
    session.close()
    print(f"world journey: {session.tick} ticks, {len(lying)} drops, respawn held and resumed")
    return session, marks


def determinism(dotnet, out, session, path):
    results, outcome = [], None
    for size in (1, 8, 8):
        outcome = behaviour.run_host(dotnet, [*flat.advances(session.script, session.tick, size), RESULT], path)[-1]
        results.append(base.without_seq(outcome))
    check(results[0] == results[1] == results[2], "batches or processes diverged")
    document = flat.replay(dotnet, outcome, out, "world-run", path)
    (out / "world-result.json").write_bytes(document)
    played = json.loads((out / "world-run-scenario.json").read_text(encoding="utf-8"))
    problems = contracts.check_field(played, json.loads(document))
    check(not problems, f"the independent replay disagrees: {problems[:1]}")


def saves(dotnet, out, session, marks, path):
    """Salvar com o ressurgimento parado e depois de retomar: carregar dá o mesmo que seguir."""
    for stale in out.glob("world-saves.db*"):
        stale.unlink()
    db = out / "world-saves.db"
    for label, mark in marks.items():
        head = flat.advances(session.script, mark, 1)
        tail = flat.advances(session.script, min(session.tick, mark + 200), 1, start=mark)
        whole = decoded(behaviour.run_host(dotnet, [*head, {"op": "save", "slot": label}, *tail, STATE], path, db))
        check(whole[len(head)]["save"]["slot"] == label, f"{label}: no save: {whole[len(head)]}")
        resumed = decoded(behaviour.run_host(dotnet, [{"op": "load", "slot": label}, *tail, STATE], path, db))
        check(resumed[0]["state"]["tick"] == mark and resumed[-1]["state"] == whole[-1]["state"], f"{label}: the resumed run diverged")


def migration(dotnet, out):
    """Um save do 048-B-R1 com drops só entra por pedido explícito, com backup, com cada drop no mesmo lugar."""
    for stale in out.glob("world-migration.db*"):
        stale.unlink()
    db = out / "world-migration.db"
    use(OLD, OLD_VALIDATOR)
    old = drops.Session(dotnet)
    for uid, slot in (("hero:1", "weapon"), ("hero:2", "armor")):
        old.gear("equip", uid=uid, slot=slot)
    old.go((30, 41), (38, 42))
    old.fell("slime-b")
    old.process.stdin.close()
    old.process.wait(timeout=30)
    saved = decoded(behaviour.run_host(dotnet, [*flat.advances(old.script, old.tick, 8), {"op": "save", "slot": "drops"}, STATE], OLD, db))[-1]
    use(SCENARIO, VALIDATOR)
    before = rows(db)

    replies = decoded(behaviour.run_host(dotnet, [STATE, {"op": "load", "slot": "drops"}], SCENARIO, db))
    check(replies[1]["error"]["code"] == "SAVE_NEEDS_MIGRATION" and rows(db) == before, f"an old save was touched: {replies[1]}")
    moved = decoded(behaviour.run_host(dotnet, [{"op": "migrate", "from": "drops", "slot": "world"},
                                                {"op": "migrate", "from": "drops", "slot": "world"}], SCENARIO, db))
    check(moved[0].get("save") == {"slot": "world", "revision": 1, "migratedFrom": "drops"}, f"migration {moved[0].get('error')}")
    check(moved[1]["error"]["code"] == "SAVE_CONFLICT", "a second migration must not overwrite")
    was, now = saved["state"], moved[0]["state"]
    check(was["drops"] and was["drops"] == now["drops"] and was["dropped"] == now["dropped"]
          and now["ground"] == {"total": len(was["drops"]), "capacity": CAPACITY, "held": 0}, f"the ground changed: {now['ground']}")
    check([r for r in rows(db) if r[0] == "drops"] == [r for r in before if r[0] == "drops"]
          and len(list(out.glob("world-migration.db.pre-world*.bak"))) == 1, "original or backup")


def compact(value):
    return json.dumps(value, separators=(",", ":"), ensure_ascii=False)


def payload(db, slot):
    connection = sqlite3.connect(db)
    (data,), = connection.execute("select payload from saves where slot=? order by revision desc limit 1", (slot,))
    connection.close()
    return bytes(data)


def laid(dotnet, out, name, spots):
    """Um save válido cujo chão é <paramref>spots</paramref> (x, y, z), em segmento novo; o host o confere ao carregar."""
    db = out / f"{name}.db"
    for stale in out.glob(f"{name}.db*"):
        stale.unlink()
    behaviour.run_host(dotnet, [*flat.advances({}, 8, 8), {"op": "save", "slot": "full"}], SCENARIO, db)
    data = payload(db, "full").decode()
    head, saved = data[:data.index(',"segment":')], json.loads(data)
    kinds = [("padded-vest", 1), ("long-blade", 1), ("lucky-charm", 1), ("short-blade", 1), ("slime-gel", 20), ("tonic", 10)]
    ground = dict(saved["state"], dropped=len(spots), drops=[
        {"id": f"drop:{n}", "source": "slime-b", "item": kinds[n % 6][0], "quantity": kinds[n % 6][1], "x": x, "y": y, "z": z, "until": 0}
        for n, (x, y, z) in enumerate(spots, 1)])
    data = f'{head},"segment":1,"origin":{compact(ground)},"commands":[],"state":{compact(ground)},"events":[]}}'.encode()
    connection = sqlite3.connect(db)
    connection.execute("delete from saves")
    connection.execute("insert into saves(slot, revision, payload, sha256) values('full', 1, ?, ?)", (data, hashlib.sha256(data).hexdigest()))
    connection.commit()
    connection.close()
    return db


def places(dotnet):
    """Onde há chão de verdade: a posição do herói e a das criaturas no começo (o apoio é o mesmo para corpo e drop)."""
    session = Session(dotnet, SCENARIO)
    spot = {e["id"]: (e["x"], e["y"], e["z"]) for e in session.state["entities"]}
    session.close()
    return spot


def nearby(dotnet, out):
    """A tela recebe os 128 mais próximos; os outros continuam no chão e ao alcance das regras."""
    spot = places(dotnet)
    hero = spot["hero"]
    width, height = START["world"]["width"] * M, START["world"]["height"] * M
    x, y = max(((a, b) for a in (M, width - M) for b in (M, height - M)), key=lambda c: (c[0] - hero[0]) ** 2 + (c[1] - hero[1]) ** 2)
    far = (x, y, contracts.support(START["terrain"], START["physics"], x, y))  # o canto do mundo mais distante do herói
    check((far[0] - hero[0]) ** 2 + (far[1] - hero[1]) ** 2 > (40 * M) ** 2, "no spot beyond the sight")
    db = laid(dotnet, out, "world-near", [far] * 40 + [hero] * 200)
    replies = decoded(behaviour.run_host(dotnet, [{"op": "load", "slot": "full"}, {"op": "advance", "from": 8, "ticks": 1,
                                                  "commands": [act(0, "collect", drop="drop:240")]}], SCENARIO, db))
    state = replies[0]["state"]
    numbers = [int(d["id"].split(":")[1]) for d in state["drops"]]
    check(state["ground"]["total"] == 240 and numbers == list(range(41, 41 + SHOWN)), f"not the nearest: {numbers[:3]}..{numbers[-3:]}")
    check(not replies[1]["rejected"] and replies[1]["state"]["ground"]["total"] == 239,
          f"a drop that is not drawn must still be collected: {replies[1]['rejected']}")
    print(f"world nearby: {len(numbers)} of {state['ground']['total']} sent; an unsent drop collected")


def timed(session, count, *first):
    times = []
    for i in range(count):
        session.step(*(first if i == 0 else ()), ticks=8)
        times.append(session.elapsed)
    ordered = sorted(times)
    return {"mean": round(1000 * sum(times) / count, 1), "p95": round(1000 * ordered[count * 95 // 100], 1)}


class Heavy(Session):
    """Sessão que carrega o chão cheio e mede; não guarda eventos nem roteiro."""

    def __init__(self, dotnet, db):
        self.process = base.subprocess.Popen([dotnet, str(base.HOST), str(SCENARIO), str(db)], stdin=base.subprocess.PIPE,
                                             stdout=base.subprocess.PIPE, stderr=base.subprocess.PIPE, env=base.environment())
        self.tick, self.last, self.script, self.events, self.seen = 0, None, {}, [], {}
        self.state = self.ask(STATE)["state"]

    def load(self):
        reply = self.ask({"op": "load", "slot": "full"})
        check(reply["ok"], f"load: {reply.get('error')}")
        self.state, self.tick = reply["state"], reply["state"]["tick"]
        return round(self.elapsed, 2)


def load(dotnet, out):
    """O teto de 10.000: tamanho do save, tempo de gravar e carregar, custo por pedido e memória, no pior arranjo."""
    spot = places(dotnet)
    count = CAPACITY - RESERVED
    pile = [spot["hero"]] * (count - 200) + [spot["slime-a"]] * 200
    laid(dotnet, out, "world-gui", pile)  # o mesmo chão, intocado, para a suíte do cliente
    db = laid(dotnet, out, "world-crowd", pile)
    seeded = len(payload(db, "full"))
    session = Heavy(dotnet, db)
    cost = {"drops": count, "freshLoadS": session.load(), "replyKiB": round(len(session.last) / 1024, 1)}
    check(session.ground() == {"total": count, "capacity": CAPACITY, "held": 0} and len(session.drops()) == SHOWN, f"{session.ground()}")
    cost["idleRequestMs"] = timed(session, 60)
    cost["autoRequestMs"] = timed(session, 60, act(0, "auto-pickup", enabled=True))
    taken = [e["drop"] for e in session.events if e["type"] == "collected"]
    check(taken and len(set(taken)) == len(taken) and session.ground()["total"] + len(taken) == count, "a drop was lost or repeated")
    # Um segmento cheio para 10.000 drops (27.000.000 / drops ticks), com o máximo de comandos por pedido, a partir da carga.
    session.load()
    stops = [act(0, "stop")] * 32
    origin, start = session.state["segment"], session.tick
    session.step(act(0, "auto-pickup", enabled=True), *stops[1:], ticks=8)  # o caso mais caro: recolhendo sobre a pilha
    while session.tick - start < 2600:
        session.step(*stops, ticks=8)
    check(session.state["segment"] == origin, "the segment closed before the measurement")
    saved = session.ask({"op": "save", "slot": "full", "replace": True})
    check(saved["ok"], f"save: {saved.get('error')}")
    cost.update(saveS=round(session.elapsed, 2), saveKiB=round(len(payload(db, "full")) / 1024), seedKiB=round(seeded / 1024),
                commands=len(json.loads(payload(db, "full"))["commands"]))
    ground = session.ground()
    session.step(ticks=8)
    session.step(ticks=8)
    for _ in range(40):
        session.step(ticks=8)
    check(session.state["segment"] > origin, "a crowded segment must close early")
    cost["hostPeakMiB"] = behaviour.peak_memory(session.process)
    session.close()
    fresh = Heavy(dotnet, db)
    cost["fullSegmentLoadS"] = fresh.load()
    check(fresh.ground() == ground, f"the ground came back different: {fresh.ground()}")
    cost["loadPeakMiB"] = behaviour.peak_memory(fresh.process)
    fresh.close()
    cost["dbKiB"] = round(db.stat().st_size / 1024)
    print("world load:", json.dumps(cost))
    # Margem de segurança: três quartos do limite do documento e tempos que o jogador tolera.
    check(cost["saveKiB"] < 6144 and cost["saveS"] < 10 and cost["fullSegmentLoadS"] < 10 and (cost["hostPeakMiB"] or 0) < 256
          and cost["autoRequestMs"]["mean"] < 8000 / 30, "10,000 drops are not sustainable on this machine")


def chance(dotnet, out):
    """Sessões aleatórias com o chão apertado: o validador independente concorda com a pausa e a retomada."""
    waits = []

    def tune(document, dice):
        document["loot"]["capacity"] = dice.choice((8, 9, 11, 30))

    drops.chance(dotnet, out, fixture="world-fight", tune=tune, watch=lambda reply: waits.append(reply["state"]["ground"]["held"]))
    print(f"world chance: {sum(1 for held in waits if held)} replies with a respawn waiting for room")
    check(any(waits), "no session ever ran out of room")


def held(dotnet, out):
    path = tight(out)
    use(path, VALIDATOR)
    session, marks = journey(dotnet, path)
    determinism(dotnet, out, session, path)
    saves(dotnet, out, session, marks, path)


def main():
    """Sem partes nomeadas, todas, em ordem; nomeadas, só elas (independentes: cada uma grava os próprios arquivos)."""
    dotnet, out = sys.argv[1], Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    parts = {"held": held, "migration": migration, "nearby": nearby, "chance": chance, "load": load}
    for name in sys.argv[3:] or parts:
        use(SCENARIO, VALIDATOR)
        parts[name](dotnet, out)
    print("world: all checks passed")


if __name__ == "__main__":
    main()
