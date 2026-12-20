"""Itens no Vale, de ponta a ponta, com processos reais (LOTE-048-A).

Uso: python -I -B tools/test_items.py <dotnet> <pasta-de-saída>
Deixa em <pasta-de-saída> items-result.json, items-saves.db e items-migration.db para o validador independente.
Reaproveita a sessão, a carga e os utilitários de test_abilities.py. Só dados sintéticos e tempo simulado.
"""
import json
import random
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_abilities as abilities  # noqa: E402  (ajusta test_behaviour; o que segue o ajusta de novo)
import test_behaviour as behaviour  # noqa: E402
import test_client as base  # noqa: E402
import test_combat as combat  # noqa: E402
import test_spatial as flat  # noqa: E402
import validate_contracts as contracts  # noqa: E402
from test_client import STATE, check, decoded, rows  # noqa: E402

PLAIN = abilities.SCENARIO  # o 0.7.0 do LOTE-047-B
SCENARIO = base.GAME / "client" / "region-items-scenario.json"
behaviour.SCENARIO = SCENARIO
behaviour.VALIDATOR = contracts.validator("client-response-0.8.schema.json", ("scenario-0.8.schema.json",))
RESULT, act = behaviour.RESULT, behaviour.act
START = json.loads(SCENARIO.read_text(encoding="utf-8"))
INTERVAL = START["items"]["interval"]
KINDS = {i["id"]: i for i in START["items"]["entries"]}


class Session(combat.Session):
    def __init__(self, dotnet):
        super().__init__(dotnet, SCENARIO)

    def hero(self):
        return self.entity("hero")

    def bag(self):
        return {(i["slot"] or i["space"]): (i["uid"], i["item"], i["quantity"]) for i in self.hero()["inventory"]["items"]}

    def held(self, uid):
        return next((i for i in self.hero()["inventory"]["items"] if i["uid"] == uid), None)

    def do(self, kind, **fields):
        """Espera o intervalo e a preparação, dá o comando e devolve os eventos dele."""
        self.until(lambda: self.tick >= self.hero()["inventory"]["readyAt"] and self.hero()["fighter"]["stage"] != "windup")
        reply = self.step(act(0, kind, **fields), ticks=1)
        check(not reply["rejected"], f"{kind} {fields} refused: {reply['rejected']}")
        return [e for e in reply["events"] if e["type"].startswith("item")]

    def stats(self):
        e = self.hero()
        return {"attack": int(e["attack"]), "defense": int(e["defense"]), **{k: int(v) for k, v in e["attributes"].items()}}

    def untouched(self, code, command):
        """Recusado com o código certo, sem mudar inventário, vida, energia nem valores derivados."""
        def view():
            e = self.hero()
            return json.dumps([e[k] for k in ("inventory", "energy", "effects", "attributes", "attack", "defense", "maxHealth")])
        before = view()
        check(self.refused(command) == [code] and view() == before, f"{code}: {command}")


def journey(dotnet):
    session, marks = Session(dotnet), {}
    check(session.state["items"] == START["items"], "catalogue in the state")
    check({i["category"] for i in KINDS.values()} == {"weapon", "armor", "accessory", "consumable", "material"}, "categories")
    check([list(v[1:]) for v in session.bag().values()] == [[p["item"], p["quantity"]] for p in START["entities"][0]["inventory"]["items"]], "initial inventory")
    bare = session.stats()
    for code, command in (("SLOT_EMPTY", act(0, "unequip", slot="weapon")), ("WRONG_SLOT", act(0, "equip", uid="hero:1", slot="armor")),
                          ("LEVEL_TOO_LOW", act(0, "equip", uid="hero:5", slot="weapon")), ("ITEM_NOT_IN_INVENTORY", act(0, "use", uid="hero:99")),
                          ("NOT_CONSUMABLE", act(0, "use", uid="hero:9")), ("NO_EFFECT", act(0, "use", uid="hero:6")),
                          ("INVALID_SPACE", act(0, "move-item", uid="hero:6", space=20)), ("SPACE_OCCUPIED", act(0, "split-item", uid="hero:6", quantity=1, space=0)),
                          ("INVALID_QUANTITY", act(0, "split-item", uid="hero:6", quantity=6, space=15))):
        session.untouched(code, command)
    broken = session.ask({"op": "advance", "from": session.tick, "ticks": 1, "commands": [act(0, "equip", item="short-blade")]})
    check(not broken["ok"], "a command by definition was accepted")

    # Arrumar: mover, dividir, juntar; nada disso espera o intervalo.
    session.do("move-item", uid="hero:9", space=19)
    part = session.do("split-item", uid="hero:9", quantity=5, space=18)[0]
    check((part["uid"], part["from"], session.bag()[18], session.bag()[19]) == ("hero:10", "hero:9", ("hero:10", "slime-gel", 5), ("hero:9", "slime-gel", 7)), "split")
    marks["split"] = session.tick
    check(session.do("move-item", uid="hero:7", space=5)[0]["into"] == "hero:6" and session.bag()[5] == ("hero:6", "tonic", 9) and not session.held("hero:7"), "merge")
    session.do("move-item", uid="hero:10", space=19)
    check(session.bag()[19] == ("hero:9", "slime-gel", 12), "merge back")

    # Equipar, recusar cedo demais, substituir e tirar: os bônus entram e saem uma vez.
    session.do("equip", uid="hero:1", slot="weapon")
    session.untouched("NOT_READY", act(0, "equip", uid="hero:2", slot="armor"))
    check(session.stats() == {**bare, "attack": bare["attack"] + 8, "strength": bare["strength"] + 1}, "blade bonus")
    session.do("equip", uid="hero:2", slot="armor")
    worn = session.hero()
    check(int(worn["maxHealth"]) - int(worn["health"]) == 20, "a larger maximum healed")
    marks["worn"] = session.tick
    events = session.do("equip", uid="hero:4", slot="weapon")
    check([e["type"] for e in events] == ["itemunequipped", "itemequipped"] and session.held("hero:1")["space"] == 3, "replacement")
    session.do("equip", uid="hero:1", slot="weapon")

    # Nível 2 com a passiva. Depois, contra a reativa, bebe no meio da luta, com a ordem de pé.
    session.go((12.5, 40.2), (17, 39.2))
    session.order("sword", "slime-a")
    check(session.until(lambda: not session.entity("slime-a")["alive"], 1800), "the slime survived")
    check(session.hero()["level"] == "2", "level 2")
    session.do("equip", uid="hero:3", slot="accessory-2")
    session.do("unequip", slot="weapon")  # sem arma a luta dura
    session.go((30, 41), (38, 42))
    session.order("sword", "slime-b")
    check(session.until(lambda: any(e["type"] == "damaged" and e["target"] == "hero" for e in session.events), 600), "nobody hurt the hero")
    quantity = session.held("hero:6")["quantity"]
    used = session.do("use", uid="hero:6")[0]
    check((used["quantity"], session.held("hero:6")["quantity"]) == (quantity - 1, quantity - 1) and session.hero()["fighter"]["order"], "potion in combat")
    session.untouched("NOT_READY", act(0, "use", uid="hero:6"))
    marks["potion"] = session.tick
    attack = session.stats()["attack"]
    session.do("use", uid="hero:8")
    check(session.stats()["attack"] == (attack * 140 + 50) // 100 and session.hero()["effects"][0]["ability"] == "fury-draught", "fury")
    marks["fury"] = session.tick
    check(session.until(lambda: not session.entity("slime-b")["alive"], 1800), "the second slime survived")
    session.do("equip", uid="hero:1", slot="weapon")
    check(session.until(lambda: not session.hero()["effects"], 400), "the fury never ended")
    session.do("unequip", slot="armor")
    after = session.hero()
    check(int(after["health"]) <= int(after["maxHealth"]), "health above the maximum")
    for slot in ("weapon", "accessory-2"):
        session.do("unequip", slot=slot)
    check(session.stats() == {**bare, "attack": bare["attack"] + int(session.hero()["level"]) - 1},  # 1 de ataque por nível
          f"bonuses left behind: {session.stats()} x {bare}")
    piles = {}
    for i in session.hero()["inventory"]["items"]:
        piles[i["item"]] = piles.get(i["item"], 0) + i["quantity"]
    check(piles == {"short-blade": 1, "padded-vest": 1, "lucky-charm": 1, "training-staff": 1, "long-blade": 1, "tonic": 8, "fury-draught": 2, "slime-gel": 12},
          f"lost or created: {piles}")
    session.process.stdin.close()
    session.process.wait(timeout=30)
    print(f"items journey: {session.tick} ticks, {sum(e['type'].startswith('item') for e in session.events)} item events")
    return session, marks


def determinism(dotnet, out, session):
    """O roteiro gravado, em lotes de 1 e de 8 ticks e em dois processos, dá o mesmo; o Headless reproduz."""
    results, outcome = [], None
    for size in (1, 8, 8):
        outcome = behaviour.run_host(dotnet, [*flat.advances(session.script, session.tick, size), RESULT], SCENARIO)[-1]
        results.append(base.without_seq(outcome))
    check(results[0] == results[1] == results[2], "the batch size or the process changed the simulation")
    check(results[0]["result"]["version"] == "0.8.0", "result version")
    (out / "items-result.json").write_bytes(flat.replay(dotnet, outcome, out, "items-session", SCENARIO))


def saves(dotnet, out, session, marks):
    """Salvar depois de dividir, equipado, no intervalo da poção e com o efeito dela; carregar dá o mesmo que seguir."""
    for stale in out.glob("items-saves.db*"):
        stale.unlink()
    db = out / "items-saves.db"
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
    """Um save 0.6.0 do Vale (LOTE-047-B), com arma equipada e um tônico bebido, entra só pelo pedido explícito e leva todos os itens."""
    for stale in out.glob("items-migration.db*"):
        stale.unlink()
    db = out / "items-migration.db"
    script = {0: [act(0, "equip", item="short-blade")], 40: [act(0, "use", item="tonic")], 80: [act(0, "equip", item="padded-vest")], 115: [act(0, "ability", ability="fortify")]}
    done = subprocess.run([dotnet, str(base.HOST), str(PLAIN), str(db)],
                          input=base.encode([*flat.advances(script, 120, 8), {"op": "save", "slot": "abilities"}, STATE]),
                          capture_output=True, timeout=600, env=base.environment())
    check(done.returncode == 0, f"host exit {done.returncode}")
    old, before = decoded(done.stdout.splitlines()), rows(db)
    replies = decoded(behaviour.run_host(dotnet, [STATE, {"op": "load", "slot": "abilities"}, {"op": "save", "slot": "abilities", "replace": True}, STATE], SCENARIO, db))
    check(replies[1]["error"]["code"] == "SAVE_NEEDS_MIGRATION" and replies[2]["error"]["code"] == "SAVE_INCOMPATIBLE"
          and replies[-1]["state"] == replies[0]["state"] and rows(db) == before, f"an old save was touched: {[r.get('error') for r in replies]}")
    moved = decoded(behaviour.run_host(dotnet, [{"op": "migrate", "from": "abilities", "slot": "items"}, {"op": "migrate", "from": "abilities", "slot": "items"},
                                                {"op": "advance", "from": 0, "ticks": 8, "commands": [act(0, "unequip", slot="weapon")]},
                                                {"op": "save", "slot": "items"}], SCENARIO, db))
    check(moved[0].get("save") == {"slot": "items", "revision": 1, "migratedFrom": "abilities"}, f"migration {moved[0].get('error')}")
    check(moved[1]["error"]["code"] == "SAVE_CONFLICT" and moved[2]["rejected"] == [] and moved[3]["save"]["revision"] == 2, "refusals")
    was, now = (next(e for e in reply["state"]["entities"] if e["id"] == "hero") for reply in (old[-1], moved[0]))
    carried = [(i["item"], i["quantity"], i["slot"]) for i in now["inventory"]["items"]]
    check(sorted([i["id"] for i in was["inventory"]] + [was["weapon"], was["armor"]]) == sorted(n for n, q, _ in carried for _ in range(q))
          and {(n, s) for n, _, s in carried if s} == {("short-blade", "weapon"), ("padded-vest", "armor")}, f"items changed: {carried}")
    same = ("health", "maxHealth", "energy", "maxEnergy", "level", "experience", "x", "y", "target", "abilities")
    check({k: was[k] for k in same} == {k: now[k] for k in same} and moved[0]["state"]["tick"] == 0, "the migration changed something")
    check([r for r in rows(db) if r[0] == "abilities"] == before and len(list(out.glob("items-migration.db.pre-items*.bak"))) == 1, "original or backup")


def chance(dotnet, out, seeds=range(8), ticks=1500):
    """Comandos aleatórios de itens, combate e habilidades: o Core e o replay de validate_items dão o mesmo estado e os mesmos eventos."""
    plain = json.loads((base.GAME / "fixtures" / "valid" / "items-fight.json").read_text(encoding="utf-8"))
    kinds = {"equip": 8, "unequip": 3, "use": 8, "move-item": 6, "split-item": 5, "ability": 5, "target": 4, "attack": 4, "steer": 2, "stop": 1, "cancel": 1}
    seen = {}
    for seed in seeds:
        dice = random.Random(seed)
        document = {**json.loads(json.dumps(plain)), "seed": seed, "commands": [], "ticks": 0}
        document["items"]["interval"] = dice.choice((0, 10, 30))
        for e in document["entities"]:
            if e["kind"] == "creature":
                e["attributes"].update(vitality=dice.choice((1, 4, 10)), strength=dice.choice((5, 60, 200)))
                e["behavior"]["respawn"] = dice.choice((1, 30, 90))
        document["entities"][0]["attributes"]["vitality"] = dice.choice((10, 60))
        document["entities"][0]["inventory"]["capacity"] = dice.choice((9, 12, 20))
        path = out / "items-chance.json"
        path.write_text(json.dumps(document), encoding="utf-8")
        slots = [s["id"] for s in document["items"]["slots"]]
        fits = {1: "weapon", 2: "weapon", 3: "armor", 4: "accessory-1"}
        script = {}
        for tick in range(ticks):
            for _ in range(dice.choice((0, 0, 0, 0, 1, 2))):
                kind, number = dice.choices(list(kinds), list(kinds.values()))[0], dice.choice((1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 14, 17))
                uid = {"uid": f"hero:{number}"}
                field = {"equip": lambda: {**uid, "slot": fits.get(number, dice.choice(slots))}, "unequip": lambda: {"slot": dice.choice(slots)}, "use": lambda: uid,
                         "move-item": lambda: {**uid, "space": dice.randrange(12)}, "split-item": lambda: {**uid, "quantity": dice.randrange(1, 6), "space": dice.randrange(12)},
                         "ability": lambda: {"ability": dice.choice(document["abilities"]["entries"])["id"]}, "attack": lambda: {"attack": dice.choice(("slash", "shot"))},
                         "target": lambda: {"target": dice.choice(("slime-a", "slime-b"))}, "steer": lambda: {"heading": dice.randrange(256)}}.get(kind, dict)()
                script.setdefault(tick, []).append(act(0, kind, **field))
        outcome = behaviour.run_host(dotnet, [*flat.advances(script, ticks, 8), RESULT], path)[-1]
        result = json.loads(flat.replay(dotnet, outcome, out, "items-chance-run", path))
        played = json.loads((out / "items-chance-run-scenario.json").read_text(encoding="utf-8"))
        problems = contracts.check_field(played, result)
        check(not problems, f"seed {seed}: {problems[:1]}")
        for e in result["events"]:
            seen[e["type"]] = seen.get(e["type"], 0) + 1
    check(all(seen.get(f"item-{kind}") for kind in ("equipped", "unequipped", "used", "moved", "merged", "divided")) and seen.get("damaged"), f"dull dice: {seen}")
    print(f"items chance: {len(seeds)} sessions of {ticks} ticks, {json.dumps(seen)}")


def main():
    dotnet, out = sys.argv[1], Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    session, marks = journey(dotnet)
    determinism(dotnet, out, session)
    saves(dotnet, out, session, marks)
    migration(dotnet, out)
    chance(dotnet, out)
    behaviour.load(dotnet, out)
    print(f"items: {base.checks} checks passed")


if __name__ == "__main__":
    main()
