"""Coleta individual e drops sem prazo no Vale, de ponta a ponta, com processos reais (LOTE-048-B-R1).

Uso: python -I -B tools/test_drops.py <dotnet> <pasta-de-saída>
Deixa em <pasta-de-saída> drops-result.json, drops-saves.db e drops-migration.db para o validador independente, e
drops-crowd-scenario.json (chão cheio), usado também pela medição do cliente. Só dados sintéticos e tempo simulado.
"""
import json
import random
import sys
import time
from collections import Counter
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_loot as loot  # noqa: E402  (ajusta os módulos anteriores; o que segue os ajusta de novo)
import test_behaviour as behaviour  # noqa: E402
import test_client as base  # noqa: E402
import test_spatial as flat  # noqa: E402
import validate_contracts as contracts  # noqa: E402
from test_client import STATE, check, decoded, rows  # noqa: E402

OLD = base.GAME / "client" / "region-loot-scenario.json"    # o 0.9.0 do LOTE-048-B
SCENARIO = base.GAME / "client" / "region-drops-scenario.json"
OLD_VALIDATOR = behaviour.VALIDATOR
VALIDATOR = contracts.validator("client-response-0.10.schema.json", ("scenario-0.10.schema.json",))
loot.SCENARIO = behaviour.SCENARIO = SCENARIO
behaviour.VALIDATOR = VALIDATOR
RESULT, act = behaviour.RESULT, behaviour.act
START = json.loads(SCENARIO.read_text(encoding="utf-8"))
RANGE, CAP = START["loot"]["range"], 256
EVENTS = ("dropped", "collected", "expired", "released", "withheld")
M = 1_000_000


class Session(loot.Session):
    def do(self, kind, **fields):
        reply = self.step(act(0, kind, **fields), ticks=1)
        check(not reply["rejected"], f"{kind} {fields} refused: {reply['rejected']}")
        return [e for e in reply["events"] if e["type"] in EVENTS]

    def fetching(self):
        order = self.hero()["fighter"]["fetch"]
        return order and order["drop"]

    def released(self):
        return [e["reason"] for e in self.events if e["type"] == "released"]

    def far_drop(self):
        return next(d for d in self.drops() if loot.far(self, d))


def journey(dotnet):
    session, marks = Session(dotnet), {}
    check(session.state["loot"] == {"lifetime": 0, "range": RANGE}, "drops must be permanent by default")
    check(session.drops() == [] and session.fetching() is None, "a clean start")
    session.untouched("UNKNOWN_DROP", act(0, "fetch", drop="drop:1"))
    for uid, slot in (("hero:1", "weapon"), ("hero:2", "armor")):
        session.gear("equip", uid=uid, slot=slot)

    session.go((30, 41), (38, 42))
    fallen = session.fell("slime-b")
    check({None, "slime-gel"} <= {d["item"] for d in fallen} and all(d["until"] == 0 for d in fallen), f"permanent drops: {fallen}")

    # Permanência: mais que o prazo do 0.9.0 (3600 ticks) longe dali, e nada some.
    session.go((34.5, 42), (30, 41))
    lying = session.drops()
    for _ in range(500):
        session.step(ticks=8)
    check(session.drops() == lying and not [e for e in session.events if e["type"] == "expired"], "a permanent drop vanished")
    marks["ground"] = session.tick

    # Ir buscar, desistir de três jeitos, e ir de novo.
    goal = session.far_drop()
    start = (session.hero()["x"], session.hero()["y"])
    for way, fields in (("cancel", {}), ("stop", {}), ("steer", {"heading": 128})):
        session.do("fetch", drop=goal["id"])
        check(session.fetching() == goal["id"], f"not fetching: {session.hero()['fighter']}")
        session.step(ticks=4)
        session.do(way, **fields)
        check(session.fetching() is None and goal["id"] in [d["id"] for d in session.drops()], f"{way} did not cancel")
    check(session.released() == ["cancelled"] * 3, f"releases: {session.released()}")
    session.do("stop")
    gold, owned = int(session.hero()["gold"]), session.owned()
    session.do("fetch", drop=goal["id"])
    session.step(ticks=4)
    marks["fetching"] = session.tick
    check(session.fetching() == goal["id"], "the fetch ended too early for the save")
    check(session.until(lambda: session.fetching() is None, 900), "the hero never arrived")
    check(goal["id"] not in [d["id"] for d in session.drops()] and (session.hero()["x"], session.hero()["y"]) != start, "not collected")
    if goal["item"] is None:
        gold += goal["quantity"]
    else:
        owned[goal["item"]] += goal["quantity"]
    check((int(session.hero()["gold"]), session.owned()) == (gold, owned), "the reward was not exactly the drop")
    session.untouched("UNKNOWN_DROP", act(0, "fetch", drop=goal["id"]))
    marks["fetched"] = session.tick

    # Ao alcance, o pedido coleta no mesmo tick, sem andar.
    for drop in session.drops():
        if loot.far(session, drop):
            session.walk_to(drop)
        here = (session.hero()["x"], session.hero()["y"])
        events = session.do("fetch", drop=drop["id"])
        check([e["type"] for e in events] == ["collected"] and session.fetching() is None
              and (session.hero()["x"], session.hero()["y"]) == here, f"immediate: {events}")
    check(session.drops() == [], "something stayed behind")

    # Coleta automática: recolhe ao alcance e não move ninguém sozinha.
    session.do("auto-pickup", enabled=True)
    check(session.until(lambda: session.entity("slime-b")["alive"], 900), "no respawn")
    session.go((38, 42))
    session.fell("slime-b")
    here = (session.hero()["x"], session.hero()["y"])
    left = session.drops()
    session.step(ticks=8)
    check((session.hero()["x"], session.hero()["y"]) == here and session.fetching() is None and session.drops() == left
          and all(loot.far(session, d) for d in left), "the automatic collection moved the hero or skipped a near drop")
    marks["auto"] = session.tick
    ids = [e["drop"] for e in session.events if e["type"] == "dropped"]
    taken = [e["drop"] for e in session.events if e["type"] == "collected"]
    check(len(set(ids)) == len(ids) == session.state["dropped"] and len(set(taken)) == len(taken), "a drop was repeated")
    check(sorted(taken + [d["id"] for d in session.drops()]) == sorted(ids), "a drop vanished without being collected")
    session.process.stdin.close()
    session.process.wait(timeout=30)
    print(f"drops journey: {session.tick} ticks, {len(ids)} drops, {len(taken)} collected, {len(session.released())} fetches cancelled")
    return session, marks


def determinism(dotnet, out, session):
    """O roteiro gravado, em lotes de 1 e de 8 ticks e em dois processos, dá o mesmo; o Headless reproduz."""
    results, outcome = [], None
    for size in (1, 8, 8):
        outcome = behaviour.run_host(dotnet, [*flat.advances(session.script, session.tick, size), RESULT], SCENARIO)[-1]
        results.append(base.without_seq(outcome))
    check(results[0] == results[1] == results[2], "the batch size or the process changed the simulation")
    check(results[0]["result"]["version"] == "0.10.0", "result version")
    (out / "drops-result.json").write_bytes(flat.replay(dotnet, outcome, out, "drops-session", SCENARIO))


def saves(dotnet, out, session, marks):
    """Salvar com drops no chão, no meio da ida até um item e depois de coletar; carregar dá o mesmo que seguir."""
    for stale in out.glob("drops-saves.db*"):
        stale.unlink()
    db = out / "drops-saves.db"
    for label, mark in marks.items():
        head = flat.advances(session.script, mark, 1)
        tail = flat.advances(session.script, min(session.tick, mark + 200), 1, start=mark)
        whole = decoded(behaviour.run_host(dotnet, [*head, {"op": "save", "slot": label}, *tail, STATE], SCENARIO, db))
        check(whole[len(head)]["save"]["slot"] == label, f"{label}: no save: {whole[len(head)]}")
        resumed = decoded(behaviour.run_host(dotnet, [{"op": "load", "slot": label}, *tail, STATE], SCENARIO, db))
        check(resumed[0]["state"]["tick"] == mark and resumed[-1]["state"] == whole[-1]["state"], f"{label}: the resumed run diverged")
        events = [[e for r in replies for e in r["events"]] for replies in (whole[len(head) + 1:-1], resumed[1:-1])]
        check(events[0] == events[1], f"{label}: the events changed after loading")


def migration(dotnet, out):
    """Saves do 048-B (com chão) e do 048-A só entram por pedido explícito, com backup, sem tocar no original."""
    for stale in out.glob("drops-migration.db*"):
        stale.unlink()
    db = out / "drops-migration.db"

    # Um save 0.9.0 com recompensas no chão.
    loot.SCENARIO = behaviour.SCENARIO = OLD
    behaviour.VALIDATOR = OLD_VALIDATOR
    old = loot.Session(dotnet)
    for uid, slot in (("hero:1", "weapon"), ("hero:2", "armor")):
        old.gear("equip", uid=uid, slot=slot)
    old.go((30, 41), (38, 42))
    old.fell("slime-b")
    old.process.stdin.close()
    old.process.wait(timeout=30)
    saved = decoded(behaviour.run_host(dotnet, [*flat.advances(old.script, old.tick, 8), {"op": "save", "slot": "loot"}, STATE], OLD, db))[-1]
    loot.SCENARIO = behaviour.SCENARIO = SCENARIO
    behaviour.VALIDATOR = VALIDATOR
    before = rows(db)

    replies = decoded(behaviour.run_host(dotnet, [STATE, {"op": "load", "slot": "loot"}, {"op": "save", "slot": "loot", "replace": True}, STATE], SCENARIO, db))
    check(replies[1]["error"]["code"] == "SAVE_NEEDS_MIGRATION" and replies[2]["error"]["code"] == "SAVE_INCOMPATIBLE"
          and replies[-1]["state"] == replies[0]["state"] and rows(db) == before, f"an old save was touched: {[r.get('error') for r in replies]}")
    moved = decoded(behaviour.run_host(dotnet, [{"op": "migrate", "from": "loot", "slot": "drops"}, {"op": "migrate", "from": "loot", "slot": "drops"},
                                                {"op": "save", "slot": "drops"}], SCENARIO, db))
    check(moved[0].get("save") == {"slot": "drops", "revision": 1, "migratedFrom": "loot"}, f"migration {moved[0].get('error')}")
    check(moved[1]["error"]["code"] == "SAVE_CONFLICT" and moved[2]["save"]["revision"] == 2, "a second migration must not overwrite")
    was, now = saved["state"], moved[0]["state"]
    strip = lambda state: [{k: v for k, v in d.items() if k != "until"} for d in state["drops"]]  # noqa: E731
    check(was["drops"] and strip(was) == strip(now) and all(d["until"] == 0 for d in now["drops"]) and was["dropped"] == now["dropped"],
          f"the ground changed: {was['drops']} -> {now['drops']}")
    hero = lambda state: next(e for e in state["entities"] if e["id"] == "hero")  # noqa: E731
    same = ("health", "energy", "level", "experience", "x", "y", "gold", "autoCollect")
    check(now["tick"] == 0 and {k: hero(was)[k] for k in same} == {k: hero(now)[k] for k in same}, "the migration changed the character")
    check(hero(was)["inventory"]["items"] == hero(now)["inventory"]["items"], "items changed")  # só o relógio de uso recomeça
    check([r for r in rows(db) if r[0] == "loot"] == [r for r in before if r[0] == "loot"]
          and len(list(out.glob("drops-migration.db.pre-drops*.bak"))) == 1, "original or backup")


def chance(dotnet, out, seeds=range(8), ticks=1500, fixture="drops-fight", tune=lambda document, dice: None, watch=lambda reply: None):
    """Comandos aleatórios, com idas até drops e desistências: o Core e o replay de validate_loot dão o mesmo, evento a evento."""
    plain = json.loads((base.GAME / "fixtures" / "valid" / f"{fixture}.json").read_text(encoding="utf-8"))
    kinds = {"fetch": 14, "collect": 3, "collect-nearby": 4, "auto-pickup": 2, "equip": 2, "unequip": 2, "use": 3, "ability": 5, "target": 5,
             "attack": 7, "steer": 4, "stop": 2, "cancel": 1, "jump": 1}
    seen, refusals, reasons = Counter(), Counter(), Counter()
    for seed in seeds:
        dice = random.Random(seed)
        document = {**json.loads(json.dumps(plain)), "seed": seed, "commands": [], "ticks": 0}
        document["loot"].update(lifetime=dice.choice((0, 0, 200, 900)), range=dice.choice((700_000, 2_000_000)))
        for table in document["loot"]["tables"]:
            if "lifetime" in table:
                table["lifetime"] = dice.choice((0, 90, 400))
        for e in document["entities"]:
            if e["kind"] == "creature":
                e["attributes"].update(vitality=dice.choice((0, 2)), strength=dice.choice((5, 30)))
                e["behavior"]["respawn"] = dice.choice((1, 30, 90))
        document["entities"][0]["inventory"]["capacity"] = dice.choice((9, 10, 14))
        tune(document, dice)
        path = out / "drops-chance.json"
        path.write_text(json.dumps(document), encoding="utf-8")
        slots = [s["id"] for s in document["items"]["slots"]]
        session = behaviour.Session(dotnet, path)
        while session.tick < ticks:
            commands, walking = [], session.entity("hero")["fighter"]["fetch"] is not None
            if walking and dice.random() < 0.25:  # no meio do caminho, às vezes desiste
                way = dice.choice(("cancel", "stop", "steer", "jump"))
                commands.append(act(0, way, **({"heading": dice.randrange(256)} if way == "steer" else {})))
            for _ in range(0 if walking else dice.choice((0, 0, 1, 1, 2))):
                kind, number = dice.choices(list(kinds), list(kinds.values()))[0], dice.choice(range(1, 12))

                def some():  # quase sempre um drop que está no chão; às vezes um que não existe
                    lying = [d["id"] for d in session.state["drops"]]
                    return {"drop": dice.choice(lying) if lying and dice.random() < 0.9 else f"drop:{dice.randrange(1, 40)}"}

                field = {"fetch": some, "collect": some, "auto-pickup": lambda: {"enabled": dice.random() < 0.3},
                         "equip": lambda: {"uid": f"hero:{number}", "slot": dice.choice(slots)}, "unequip": lambda: {"slot": dice.choice(slots)},
                         "use": lambda: {"uid": f"hero:{number}"},
                         "ability": lambda: {"ability": dice.choice(document["abilities"]["entries"])["id"]},
                         "attack": lambda: {"attack": dice.choice(("slash", "shot"))},
                         "target": lambda: {"target": dice.choice(("slime-a", "slime-b"))},
                         "steer": lambda: {"heading": dice.randrange(256)}}.get(kind, dict)()
                commands.append(act(0, kind, **field))
            reply = session.step(*commands, ticks=4)
            watch(reply)
            refusals.update(r["code"] for r in reply["rejected"])
        session.process.stdin.close()
        session.process.wait(timeout=30)
        replies = behaviour.run_host(dotnet, [*flat.advances(session.script, session.tick, 8), RESULT], path)
        result = json.loads(flat.replay(dotnet, replies[-1], out, "drops-chance-run", path))
        played = json.loads((out / "drops-chance-run-scenario.json").read_text(encoding="utf-8"))
        problems = contracts.check_field(played, result)
        check(not problems, f"seed {seed}: {problems[:1]}")
        seen.update(e["type"] for e in result["events"])
        reasons.update(e["reason"] for e in result["events"] if e["type"] == "released")
    print(f"drops chance: {len(seeds)} sessions of {ticks} ticks, {json.dumps({k: seen[k] for k in EVENTS})}, "
          f"released {json.dumps(dict(reasons))}, refused {json.dumps(dict(refusals))}")
    # "gone" e "full" no meio do caminho são raros ao acaso; os testes do Core os provocam de propósito.
    check(all(seen[kind] for kind in ("dropped", "collected", "expired", "released")) and reasons["cancelled"]
          and all(refusals[c] for c in ("UNKNOWN_DROP", "INVENTORY_FULL", "OUT_OF_RANGE")), f"dull dice: {dict(seen)} {dict(reasons)} {dict(refusals)}")


def crowded():
    """O Vale com um slime que cai num golpe, volta em seguida e deixa oito equipamentos (que nunca se juntam)."""
    document = json.loads(SCENARIO.read_text(encoding="utf-8"))
    entities = {e["id"]: e for e in document["entities"]}
    prey, hero = entities["slime-b"], entities["hero"]
    prey["attributes"].update(vitality=0, strength=0)
    prey["behavior"].update(profile="passive", respawn=1, patrol=0)
    hero["attributes"].update(strength=100_000, vitality=100_000)
    hero.update(x=prey["x"] - 3 * M // 2, y=prey["y"])
    pieces = ("padded-vest", "long-blade", "lucky-charm", "short-blade")
    table = next(t for t in document["loot"]["tables"] if t["entity"] == "slime-b")
    table.update(gold={"min": 1, "max": 1}, items=[{"item": pieces[i % 4], "chance": 1000, "min": 1, "max": 1} for i in range(8)])
    return document


def figures(session, label):
    """O custo de um pedido de 8 ticks parado, o tamanho do estado e a memória do host."""
    times, sizes = [], []
    for _ in range(120):
        session.step(ticks=8)
        times.append(session.elapsed)
        sizes.append(len(session.last))
    ordered = sorted(times)
    return {"label": label, "drops": len(session.state["drops"]), "replyKiB": round(max(sizes) / 1024, 1),
            "requestOf8TicksMs": {"mean": round(1000 * sum(times) / len(times), 1), "p95": round(1000 * ordered[len(ordered) * 95 // 100], 1)},
            "hostPeakMiB": behaviour.peak_memory(session.process)}


def load(dotnet, out):
    """Chão até o teto: nada é apagado; o excedente vai para quem venceu ou é declarado; custo medido; o replay confere."""
    path = out / "drops-crowd-scenario.json"
    path.write_text(json.dumps(crowded()), encoding="utf-8")
    session = behaviour.Session(dotnet, path)
    before = figures(session, "empty ground")
    session.step(act(0, "equip", uid="hero:1", slot="weapon"), ticks=8)
    events, kills, first = [], 0, None
    while kills < 40:
        if session.entity("slime-b")["alive"]:
            reply = session.step(act(0, "target", target="slime-b"), act(0, "attack", attack="sword"), ticks=8)
        else:
            reply = session.step(ticks=2)
        events += reply["events"]
        kills += sum(1 for e in reply["events"] if e["type"] == "defeated")
        if first is None and session.state["drops"]:
            first = session.state["drops"][0]
        check(session.tick < 12_000, f"only {kills} kills")
    lying = session.state["drops"]
    types = Counter(e["type"] for e in events)
    kept = first["id"] in [d["id"] for d in lying]  # o mais antigo (a pilha de Ouro, que cresce) não saiu do chão
    check(len(lying) == CAP and kept and not types["expired"], f"ground {len(lying)}, kept {kept}, {dict(types)}")
    check(types["collected"] > 0 and types["withheld"] > 0, f"the overflow went nowhere: {dict(types)}")
    # Cada queda (nove por vitória) está no chão, numa pilha, com quem venceu ou declarada como retida: nada some calado.
    amount = lambda kind: sum(e["quantity"] for e in events if e["type"] == kind)  # noqa: E731
    check(amount("dropped") + amount("withheld") == 9 * kills
          and amount("dropped") == sum(d["quantity"] for d in lying) + amount("collected"), f"a reward was lost: {dict(types)}, {len(lying)} lying")
    full = figures(session, "full ground")
    session.process.stdin.close()
    session.process.wait(timeout=60)

    outcome = behaviour.run_host(dotnet, [*flat.advances(session.script, session.tick, 8), RESULT], path)[-1]
    result = json.loads(flat.replay(dotnet, outcome, out, "drops-crowd-run", path))
    played = json.loads((out / "drops-crowd-run-scenario.json").read_text(encoding="utf-8"))
    problems = contracts.check_field(played, result)
    check(not problems, f"crowd: {problems[:1]}")

    for stale in out.glob("drops-crowd.db*"):
        stale.unlink()
    db = out / "drops-crowd.db"
    moves = flat.advances(session.script, session.tick, 8)
    start = time.perf_counter()
    behaviour.run_host(dotnet, moves, path, db)
    played_s = time.perf_counter() - start
    start = time.perf_counter()
    saved = decoded(behaviour.run_host(dotnet, [*moves, {"op": "save", "slot": "full"}], path, db))[-1]
    saved_s = time.perf_counter() - start
    start = time.perf_counter()
    loaded = decoded(behaviour.run_host(dotnet, [{"op": "load", "slot": "full"}], path, db))[-1]
    loaded_s = time.perf_counter() - start
    check(saved["save"]["revision"] == 1 and loaded["state"]["drops"] == lying, "the full ground did not come back")
    cost = {"kills": kills, "given": types["collected"], "withheld": types["withheld"], "before": before, "full": full,
            "saveDbKiB": round(db.stat().st_size / 1024, 1), "saveExtraS": round(saved_s - played_s, 2), "loadProcessS": round(loaded_s, 2)}
    print("drops load:", json.dumps(cost))
    check(full["requestOf8TicksMs"]["mean"] < 8000 / 30, "slower than real time")


def main():
    dotnet, out = sys.argv[1], Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    session, marks = journey(dotnet)
    determinism(dotnet, out, session)
    saves(dotnet, out, session, marks)
    migration(dotnet, out)
    chance(dotnet, out)
    load(dotnet, out)
    print(f"drops: {base.checks} checks passed")


if __name__ == "__main__":
    main()
