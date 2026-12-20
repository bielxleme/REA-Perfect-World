"""Recompensas, Ouro e coleta no Vale, de ponta a ponta, com processos reais (LOTE-048-B).

Uso: python -I -B tools/test_loot.py <dotnet> <pasta-de-saída>
Deixa em <pasta-de-saída> loot-result.json, loot-saves.db e loot-migration.db para o validador independente.
Reaproveita a sessão, a carga e os utilitários dos testes anteriores. Só dados sintéticos e tempo simulado.
"""
import json
import random
import sys
from collections import Counter
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_abilities as abilities  # noqa: E402, F401  (ajusta test_behaviour; o que segue o ajusta de novo)
import test_behaviour as behaviour  # noqa: E402
import test_client as base  # noqa: E402
import test_combat as combat  # noqa: E402
import test_spatial as flat  # noqa: E402
import validate_contracts as contracts  # noqa: E402
from test_client import STATE, check, decoded, rows  # noqa: E402

PLAIN = base.GAME / "client" / "region-items-scenario.json"  # o 0.8.0 do LOTE-048-A
SCENARIO = base.GAME / "client" / "region-loot-scenario.json"
behaviour.SCENARIO = SCENARIO
behaviour.VALIDATOR = contracts.validator("client-response-0.9.schema.json", ("scenario-0.9.schema.json",))
RESULT, act = behaviour.RESULT, behaviour.act
START = json.loads(SCENARIO.read_text(encoding="utf-8"))
LIFETIME, RANGE = START["loot"]["lifetime"], START["loot"]["range"]
LOOT = ("dropped", "collected", "expired")


class Session(combat.Session):
    def __init__(self, dotnet):
        super().__init__(dotnet, SCENARIO)

    def hero(self):
        return self.entity("hero")

    def drops(self):
        return self.state["drops"]

    def owned(self):
        total = Counter()
        for i in self.hero()["inventory"]["items"]:
            total[i["item"]] += i["quantity"]
        return total

    def do(self, kind, **fields):
        """Um comando aceito, num tick: devolve os eventos de recompensa dele."""
        reply = self.step(act(0, kind, **fields), ticks=1)
        check(not reply["rejected"], f"{kind} {fields} refused: {reply['rejected']}")
        return [e for e in reply["events"] if e["type"] in LOOT]

    def gear(self, kind, **fields):
        self.until(lambda: self.tick >= self.hero()["inventory"]["readyAt"] and self.hero()["fighter"]["stage"] != "windup")
        self.do(kind, **fields)

    def untouched(self, code, command):
        """Recusado com o código certo, sem mudar o chão, o Ouro nem o inventário."""
        def view():
            return json.dumps([self.hero()[k] for k in ("inventory", "gold", "autoCollect", "experience")] + [self.drops()])
        before = view()
        check(self.refused(command) == [code] and view() == before, f"{code}: {command}")

    def fell(self, name):
        """Luta até a criatura cair e devolve o que ela deixou."""
        before = self.state["dropped"]
        self.order("sword", name)
        check(self.until(lambda: not self.entity(name)["alive"], 1800), f"{name} survived")
        return [d for d in self.drops() if int(d["id"].split(":")[1]) > before]

    def walk_to(self, drop):
        self.go((drop["x"] / 1e6, drop["y"] / 1e6))


def far(session, drop):
    hero = session.hero()
    return sum((hero[axis] - drop[axis]) ** 2 for axis in "xyz") > RANGE ** 2


def journey(dotnet):
    session, marks = Session(dotnet), {}
    check(session.state["loot"] == {"lifetime": LIFETIME, "range": RANGE}, "loot rules in the state")
    check((session.drops(), session.state["dropped"], session.hero()["gold"], session.hero()["autoCollect"]) == ([], 0, "0", False), "a clean start")
    for code, command in (("UNKNOWN_DROP", act(0, "collect", drop="drop:1")), ("NOTHING_TO_COLLECT", act(0, "collect-nearby"))):
        session.untouched(code, command)
    for command in (act(0, "collect", drop="drop:0"), act(0, "collect-nearby", entity="slime-a")):  # drop impossível; criatura não coleta
        broken = session.ask({"op": "advance", "from": session.tick, "ticks": 1, "commands": [command]})
        check(not broken["ok"], f"accepted: {command}")
    for uid, slot in (("hero:1", "weapon"), ("hero:2", "armor")):  # o amuleto pede o nível 2
        session.gear("equip", uid=uid, slot=slot)

    # A primeira queda: a experiência entra sozinha, o resto fica no chão, e nada vai para o bolso sem pedido.
    session.go((12.5, 40.2), (17, 39.2))
    owned = session.owned()
    first = session.fell("slime-a")
    check(session.hero()["experience"] != "0" and session.hero()["gold"] == "0" and session.owned() == owned, "experience and pockets")
    check(all(d["source"] == "slime-a" and d["until"] > session.tick for d in first), f"drops: {first}")

    # A segunda, do outro lado do vale: Ouro e gel são garantidos, e o que ficou longe não vem.
    session.go((30, 41), (38, 42))
    second = session.fell("slime-b")
    check({None, "slime-gel"} <= {d["item"] for d in second}, f"guaranteed reward missing: {second}")
    marks["ground"] = session.tick
    for drop in first:
        session.untouched("OUT_OF_RANGE", act(0, "collect", drop=drop["id"]))

    # Um a um: o Ouro entra uma vez só.
    coin = next(d for d in second if d["item"] is None)
    if far(session, coin):
        session.walk_to(coin)
    collected = session.do("collect", drop=coin["id"])[0]
    check((collected["type"], collected["gold"], session.hero()["gold"]) == ("collected", str(coin["quantity"]), str(coin["quantity"])), "gold")
    session.untouched("UNKNOWN_DROP", act(0, "collect", drop=coin["id"]))

    # O que está perto, de uma vez: cada item entra com a quantidade do chão.
    rest = [d for d in second if d["item"]]
    for drop in rest:
        if far(session, drop):
            session.walk_to(drop)
    near = [d for d in session.drops() if not far(session, d)]
    owned = session.owned()
    events = session.do("collect-nearby")
    check(sorted(e["drop"] for e in events) == sorted(d["id"] for d in near) and near, f"nearby: {events} x {near}")
    for drop in near:
        owned[drop["item"]] += drop["quantity"]
    check(session.owned() == owned, f"collected quantities: {session.owned()} x {owned}")
    marks["collected"] = session.tick

    # Coleta automática: opcional, gratuita; recolhe o que estiver ao alcance ao passar.
    session.do("auto-pickup", enabled=True)
    check(session.hero()["autoCollect"], "auto pickup off")
    balance = int(session.hero()["gold"])
    for drop in first:
        session.walk_to(drop)
    check(all(d["id"] not in [e["id"] for e in session.drops()] for d in first), "the automatic collection left the first drops")
    check(int(session.hero()["gold"]) == balance + sum(d["quantity"] for d in first if d["item"] is None), "automatic gold")
    marks["auto"] = session.tick
    session.do("auto-pickup", enabled=False)

    # Ressurgimento: uma nova queda dá uma nova recompensa; longe e sem coleta, ela expira no prazo.
    check(session.until(lambda: session.entity("slime-b")["alive"], 900), "no respawn")
    session.go((30, 41), (38, 42))
    dropped = session.state["dropped"]
    again = session.fell("slime-b")
    check(again and session.state["dropped"] == dropped + len(again), "a new life gave no new reward")
    deadline = max(d["until"] for d in again)
    session.go((30, 41))
    marks["waiting"] = session.tick
    check(session.tick < deadline, "expired too early")
    while session.tick + 8 < deadline:
        session.step(ticks=8)
    session.until(lambda: session.tick >= deadline, 16)
    gone = {e["drop"]: int(e["tick"]) for e in session.events if e["type"] == "expired"}
    check(all(gone.get(d["id"]) == d["until"] for d in again) and not session.drops(), f"expiry: {gone} x {again}")
    session.untouched("UNKNOWN_DROP", act(0, "collect", drop=again[0]["id"]))
    ids = [e["drop"] for e in session.events if e["type"] == "dropped"]
    taken = [e["drop"] for e in session.events if e["type"] == "collected"]
    check(len(set(ids)) == len(ids) == session.state["dropped"] and len(set(taken)) == len(taken), "a drop was repeated")
    check(sorted(taken + list(gone)) == sorted(ids), "a drop vanished without being collected or expiring")
    session.process.stdin.close()
    session.process.wait(timeout=30)
    print(f"loot journey: {session.tick} ticks, {len(ids)} drops, {len(taken)} collected, {len(gone)} expired")
    return session, marks


def determinism(dotnet, out, session):
    """O roteiro gravado, em lotes de 1 e de 8 ticks e em dois processos, dá o mesmo; o Headless reproduz."""
    results, outcome = [], None
    for size in (1, 8, 8):
        outcome = behaviour.run_host(dotnet, [*flat.advances(session.script, session.tick, size), RESULT], SCENARIO)[-1]
        results.append(base.without_seq(outcome))
    check(results[0] == results[1] == results[2], "the batch size or the process changed the simulation")
    check(results[0]["result"]["version"] == "0.9.0", "result version")
    (out / "loot-result.json").write_bytes(flat.replay(dotnet, outcome, out, "loot-session", SCENARIO))


def saves(dotnet, out, session, marks):
    """Salvar com drops no chão, depois de coletar, com a coleta automática e à espera do prazo; carregar dá o mesmo que seguir."""
    for stale in out.glob("loot-saves.db*"):
        stale.unlink()
    db = out / "loot-saves.db"
    for label, mark in marks.items():
        head = flat.advances(session.script, mark, 1)
        tail = flat.advances(session.script, min(session.tick, mark + 300), 1, start=mark)
        whole = decoded(behaviour.run_host(dotnet, [*head, {"op": "save", "slot": label}, *tail, STATE], SCENARIO, db))
        check(whole[len(head)]["save"]["slot"] == label, f"{label}: no save: {whole[len(head)]}")
        resumed = decoded(behaviour.run_host(dotnet, [{"op": "load", "slot": label}, *tail, STATE], SCENARIO, db))
        check(resumed[0]["state"]["tick"] == mark and resumed[-1]["state"] == whole[-1]["state"], f"{label}: the resumed run diverged")
        events = [[e for r in replies for e in r["events"]] for replies in (whole[len(head) + 1:-1], resumed[1:-1])]
        check(events[0] == events[1], f"{label}: the events changed after loading")


def migration(dotnet, out):
    """Um save 0.7.0 do Vale (LOTE-048-A) entra só pelo pedido explícito, com backup, todos os itens e Ouro zero."""
    for stale in out.glob("loot-migration.db*"):
        stale.unlink()
    db = out / "loot-migration.db"
    script = {0: [act(0, "equip", uid="hero:1", slot="weapon")], 40: [act(0, "use", uid="hero:8")], 80: [act(0, "equip", uid="hero:2", slot="armor")]}
    items = contracts.validator("client-response-0.8.schema.json", ("scenario-0.8.schema.json",))
    loot, behaviour.VALIDATOR = behaviour.VALIDATOR, items
    old = decoded(behaviour.run_host(dotnet, [*flat.advances(script, 120, 8), {"op": "save", "slot": "items"}, STATE], PLAIN, db))
    behaviour.VALIDATOR, before = loot, rows(db)
    replies = decoded(behaviour.run_host(dotnet, [STATE, {"op": "load", "slot": "items"}, {"op": "save", "slot": "items", "replace": True}, STATE], SCENARIO, db))
    check(replies[1]["error"]["code"] == "SAVE_NEEDS_MIGRATION" and replies[2]["error"]["code"] == "SAVE_INCOMPATIBLE"
          and replies[-1]["state"] == replies[0]["state"] and rows(db) == before, f"an old save was touched: {[r.get('error') for r in replies]}")
    moved = decoded(behaviour.run_host(dotnet, [{"op": "migrate", "from": "items", "slot": "loot"}, {"op": "migrate", "from": "items", "slot": "loot"},
                                                {"op": "advance", "from": 0, "ticks": 8, "commands": [act(0, "auto-pickup", enabled=True)]},
                                                {"op": "save", "slot": "loot"}], SCENARIO, db))
    check(moved[0].get("save") == {"slot": "loot", "revision": 1, "migratedFrom": "items"}, f"migration {moved[0].get('error')}")
    check(moved[1]["error"]["code"] == "SAVE_CONFLICT" and moved[2]["rejected"] == [] and moved[3]["save"]["revision"] == 2, "refusals")
    was, now = (next(e for e in reply["state"]["entities"] if e["id"] == "hero") for reply in (old[-1], moved[0]))
    same = ("health", "maxHealth", "energy", "maxEnergy", "level", "experience", "x", "y", "target", "abilities", "attack", "defense")
    check({k: was[k] for k in same} == {k: now[k] for k in same} and moved[0]["state"]["tick"] == 0, "the migration changed something")
    check(was["inventory"]["items"] == now["inventory"]["items"], f"items changed: {now['inventory']}")
    check((now["gold"], now["autoCollect"], moved[0]["state"]["drops"], moved[0]["state"]["dropped"]) == ("0", False, [], 0), "invented loot")
    check([r for r in rows(db) if r[0] == "items"] == before and len(list(out.glob("loot-migration.db.pre-loot*.bak"))) == 1, "original or backup")


def chance(dotnet, out, seeds=range(8), ticks=1500):
    """Comandos aleatórios de coleta, itens e combate: o Core e o replay de validate_loot dão o mesmo chão, Ouro e eventos."""
    plain = json.loads((base.GAME / "fixtures" / "valid" / "loot-fight.json").read_text(encoding="utf-8"))
    kinds = {"collect": 8, "collect-nearby": 8, "auto-pickup": 2, "equip": 2, "unequip": 2, "use": 3, "split-item": 3, "ability": 6, "target": 5,
             "attack": 6, "steer": 3, "stop": 2}
    seen, refusals = Counter(), Counter()
    for seed in seeds:
        dice = random.Random(seed)
        document = {**json.loads(json.dumps(plain)), "seed": seed, "commands": [], "ticks": 0}
        document["loot"].update(lifetime=dice.choice((40, 200, 900)), range=dice.choice((700_000, 2_000_000, 6_000_000)))
        for e in document["entities"]:
            if e["kind"] == "creature":
                e["attributes"].update(vitality=dice.choice((0, 2, 6)), strength=dice.choice((5, 40)))
                e["behavior"]["respawn"] = dice.choice((1, 30, 90))
        document["entities"][0]["inventory"]["capacity"] = dice.choice((9, 10, 14))
        path = out / "loot-chance.json"
        path.write_text(json.dumps(document), encoding="utf-8")
        slots = [s["id"] for s in document["items"]["slots"]]
        script = {}
        for tick in range(ticks):
            for _ in range(dice.choice((0, 0, 0, 1, 2))):
                kind, number = dice.choices(list(kinds), list(kinds.values()))[0], dice.choice((1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11))
                field = {"collect": lambda: {"drop": f"drop:{dice.randrange(1, 5 + tick // 60)}"}, "auto-pickup": lambda: {"enabled": dice.random() < 0.5},
                         "equip": lambda: {"uid": f"hero:{number}", "slot": dice.choice(slots)}, "unequip": lambda: {"slot": dice.choice(slots)},
                         "use": lambda: {"uid": f"hero:{number}"}, "split-item": lambda: {"uid": f"hero:{number}", "quantity": dice.randrange(1, 6), "space": dice.randrange(14)},
                         "ability": lambda: {"ability": dice.choice(document["abilities"]["entries"])["id"]}, "attack": lambda: {"attack": dice.choice(("slash", "shot"))},
                         "target": lambda: {"target": dice.choice(("slime-a", "slime-b"))}, "steer": lambda: {"heading": dice.randrange(256)}}.get(kind, dict)()
                script.setdefault(tick, []).append(act(0, kind, **field))
        replies = behaviour.run_host(dotnet, [*flat.advances(script, ticks, 8), RESULT], path)
        refusals.update(r["code"] for reply in replies[:-1] for r in json.loads(reply)["rejected"])
        result = json.loads(flat.replay(dotnet, replies[-1], out, "loot-chance-run", path))
        played = json.loads((out / "loot-chance-run-scenario.json").read_text(encoding="utf-8"))
        problems = contracts.check_field(played, result)
        check(not problems, f"seed {seed}: {problems[:1]}")
        seen.update(e["type"] for e in result["events"])
    check(all(seen[kind] for kind in LOOT) and all(refusals[c] for c in ("UNKNOWN_DROP", "NOTHING_TO_COLLECT", "INVENTORY_FULL", "OUT_OF_RANGE")),
          f"dull dice: {dict(seen)} {dict(refusals)}")
    print(f"loot chance: {len(seeds)} sessions of {ticks} ticks, {json.dumps({k: seen[k] for k in LOOT})}, refused {json.dumps(dict(refusals))}")


def main():
    dotnet, out = sys.argv[1], Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    session, marks = journey(dotnet)
    determinism(dotnet, out, session)
    saves(dotnet, out, session, marks)
    migration(dotnet, out)
    chance(dotnet, out)
    behaviour.load(dotnet, out)
    print(f"loot: {base.checks} checks passed")


if __name__ == "__main__":
    main()
