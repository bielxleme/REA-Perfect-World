"""Viajar até um ponto do Vale, de ponta a ponta, com processos reais (LOTE055-A).

Uso: python -I -B tools/test_travel.py <dotnet> <pasta-de-saída>
Deixa em <pasta-de-saída> travel-result.json, travel-saves.db e travel-migration.db para o validador independente. O cenário é o dos
mercadores no 0.16.0, escrito na pasta de saída; não há interface gráfica (LOTE055-B). Só dados sintéticos e tempo simulado.
"""
import json
import math
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_world as world  # noqa: E402
import test_behaviour as behaviour  # noqa: E402
import test_client as base  # noqa: E402
import test_spatial as flat  # noqa: E402
import validate_contracts as contracts  # noqa: E402
from test_client import STATE, check, decoded, rows  # noqa: E402

OLD = base.GAME / "client" / "region-merchant-scenario.json"
OLD_VALIDATOR = contracts.validator("client-response-0.15.schema.json", ("scenario-0.15.schema.json",))
VALIDATOR = contracts.validator("client-response-0.16.schema.json", ("scenario-0.16.schema.json",))
YARD = base.GAME / "fixtures" / "valid" / "travel-fight.json"
RESULT, act = behaviour.RESULT, behaviour.act
M = 1_000_000
RULES = {"id": "valley-travel", "version": "0.1.0", "range": 30 * M, "search": 4000}  # limites EXPERIMENTAIS
NORTH, CAMP, EAST, SOUTH = (10.5, 28.0), (12.0, 40.0), (20.0, 40.0), (11.0, 34.0)
TESSA, FAR = (13.0, 45.6), (50.0, 50.0)
NEAR = 0.3


def point(spot):
    return {"x": round(spot[0] * M), "y": round(spot[1] * M)}


def prepare(out):
    """O Vale dos mercadores com o bloco da viagem."""
    document = json.loads(OLD.read_text(encoding="utf-8"))
    document.update(version="0.16.0", travel=RULES)
    path = out / "travel-region.json"
    path.write_text(json.dumps(document), encoding="utf-8")
    return path


class Session(behaviour.Session):
    def hero(self):
        return self.entity("hero")

    def road(self):
        return self.hero()["fighter"]["travel"]

    def land(self):
        for _ in range(30):
            if self.hero()["grounded"]:
                return
            self.step(ticks=3)
        check(False, "the hero never landed")

    def seen_since(self, mark, kind):
        return [e for e in self.events[mark:] if e["type"] == kind and e["entity"] == "hero"]

    def do(self, kind, **fields):
        """Um comando aceito, num tick: devolve os eventos de viagem dele."""
        mark = len(self.events)
        reply = self.step(act(0, kind, **fields), ticks=1)
        check(not reply["rejected"], f"{kind} {fields} refused: {reply['rejected']}")
        return [e for e in self.events[mark:] if e["type"].startswith("travel") and e["entity"] == "hero"]

    def go_to(self, spot):
        events = self.do("move-to", **point(spot))
        started = [e for e in events if e["type"] == "travelstarted"]
        check(len(started) == 1 and (started[0]["x"], started[0]["y"]) == (point(spot)["x"], point(spot)["y"]), f"start to {spot}: {events}")
        check(self.road() and not self.road()["held"], f"not travelling to {spot}")

    def denied(self, code, kind="move-to", **fields):
        """Recusado: a viagem em andamento continua com o mesmo destino."""
        before = self.road() and (self.road()["x"], self.road()["y"])
        reply = self.step(act(0, kind, **fields), ticks=1)
        check([r["code"] for r in reply["rejected"]] == [code], f"{kind} {fields}: {reply['rejected']}")
        check((self.road() and (self.road()["x"], self.road()["y"])) == before, f"{kind} {fields}: a refusal changed the travel")

    def arrive(self, spot, most=900):
        mark = len(self.events)
        for _ in range(most // 4):
            if not self.road():
                break
            self.step(ticks=4)
        ended = self.seen_since(mark, "travelended")
        check(not self.road() and [e["reason"] for e in ended] == ["arrived"], f"did not arrive at {spot}: {ended}")
        check(self.distance(*spot) < NEAR and not self.hero()["moving"], f"stopped {self.distance(*spot):.2f} m from {spot}")


def journey(dotnet, scenario):
    """Recusas, chegada, substituição, desistências e seleção de alvo sem ataque."""
    session, marks = Session(dotnet, scenario), {}
    check(session.road() is None, "a travel before any order")
    session.denied("DESTINATION_BLOCKED", **point(TESSA))
    session.denied("OUT_OF_RANGE", **point(FAR))
    session.denied("DESTINATION_BLOCKED", x=0, y=0)
    session.denied("NOTHING_TO_RESUME", "resume-travel")
    marks["idle"] = session.tick

    session.go_to(NORTH)
    session.step(ticks=8)
    session.denied("DESTINATION_BLOCKED", **point(TESSA))
    session.denied("NOTHING_TO_RESUME", "resume-travel")
    check(not session.do("move-to", **point(NORTH)), "the same destination started over")
    session.step(act(0, "target-nearest"), ticks=1)
    check(session.road() and session.hero()["target"] and not session.hero()["fighter"]["order"], "selecting a creature changed the travel")
    marks["walking"] = session.tick
    session.arrive(NORTH)

    session.go_to(CAMP)
    session.step(ticks=8)
    session.go_to(EAST)  # substitui sem encerrar a anterior
    check(not session.seen_since(len(session.events) - 2, "travelended"), "a replaced destination was ended")
    for kind, fields in (("steer", {"heading": 64}), ("stop", {}), ("cancel", {}), ("jump", {})):
        if not session.road():
            session.go_to(EAST)
            session.step(ticks=4)
        session.land()
        events = session.do(kind, **fields)
        check([(e["type"], e["reason"]) for e in events] == [("travelended", "cancelled")] and session.road() is None, f"{kind}: {events}")
        if kind == "steer":
            session.do("stop")

    session.land()
    session.go_to(SOUTH)
    session.arrive(SOUTH)
    session.close()
    print(f"travel journey: {session.tick} ticks, arrived at {session.distance(*SOUTH):.2f} m from the last destination")
    return session, marks


def schema(dotnet, scenario):
    """Destino que não é um par de inteiros nem chega ao Core: o pedido é recusado e a sessão segue igual."""
    for bad in ({"x": -1, "y": 0}, {"x": 1.5, "y": 0}, {"x": "1", "y": 0}, {"x": 1}, {"x": 1, "y": 1, "z": 0}):
        asked = {"op": "advance", "ticks": 1, "commands": [act(0, "move-to", **bad)]}
        replies = decoded(behaviour.run_host(dotnet, [STATE, asked, STATE], scenario))
        check(replies[1]["error"]["code"] == "SCHEMA" and replies[2]["state"] == replies[0]["state"], f"{bad}: {replies[1]}")
    asked = {"op": "advance", "ticks": 1, "commands": [act(0, "move-to", **point(NORTH))]}
    reply = decoded(behaviour.run_host(dotnet, [asked], OLD))[0]
    check(reply["error"]["code"] == "SCHEMA", f"the merchant scenario accepted a travel: {reply}")


def determinism(dotnet, out, scenario, session):
    results, outcome = [], None
    for size in (1, 8, 8):
        outcome = behaviour.run_host(dotnet, [*flat.advances(session.script, session.tick, size), RESULT], scenario)[-1]
        results.append(base.without_seq(outcome))
    check(results[0] == results[1] == results[2], "batches or processes diverged")
    document = flat.replay(dotnet, outcome, out, "travel-run", scenario)
    (out / "travel-result.json").write_bytes(document)
    played = json.loads((out / "travel-run-scenario.json").read_text(encoding="utf-8"))
    problems = contracts.check_field(played, json.loads(document))
    check(not problems, f"the independent replay disagrees: {problems[:1]}")


def saves(dotnet, out, scenario, session, marks):
    """Carregar no meio do caminho: o destino volta, o personagem espera; resume-travel o leva até lá, cancel desiste."""
    for stale in out.glob("travel-saves.db*"):
        stale.unlink()
    db = out / "travel-saves.db"
    mark = marks["walking"]
    head = flat.advances(session.script, mark, 1)
    saved = decoded(behaviour.run_host(dotnet, [*head, {"op": "save", "slot": "road"}, STATE], scenario, db))
    was = saved[-1]["state"]
    before = next(e for e in was["entities"] if e["id"] == "hero")
    check(saved[-2]["save"]["slot"] == "road" and before["fighter"]["travel"] and before["moving"], f"not saved on the way: {saved[-2]}")

    def hero(reply):
        return next(e for e in reply["state"]["entities"] if e["id"] == "hero")

    def wait(start, ticks):
        return [{"op": "advance", "from": k, "ticks": 8, "commands": []} for k in range(start, start + ticks, 8)]

    held = decoded(behaviour.run_host(dotnet, [{"op": "load", "slot": "road"}, *wait(mark, 48), {"op": "save", "slot": "held"}], scenario, db))
    notices = [e for e in held[0]["events"] if e["type"] == "travelheld"]
    road = hero(held[0])["fighter"]["travel"]
    check(len(notices) == 1 and notices[0]["problem"] is None and road["held"] and not hero(held[0])["moving"], f"not held: {notices} {road}")
    check((road["x"], road["y"]) == (before["fighter"]["travel"]["x"], before["fighter"]["travel"]["y"]), "the destination changed")
    check(held[0]["state"]["tick"] == mark and (hero(held[-2])["x"], hero(held[-2])["y"]) == (before["x"], before["y"]), "a held travel moved")

    at = mark + 48
    resume = {"op": "advance", "from": at, "ticks": 1, "commands": [act(0, "resume-travel")]}
    going = decoded(behaviour.run_host(dotnet, [{"op": "load", "slot": "held"}, resume, *wait(at + 1, 400), STATE], scenario, db))
    check([e["type"] for e in going[0]["events"]] == ["travelheld"] and not going[1]["rejected"], f"resume: {going[1]}")
    ended = [e for r in going[1:-1] for e in r["events"] if e["type"] == "travelended"]
    final = hero(going[-1])
    gap = math.hypot(final["x"] / M - NORTH[0], final["y"] / M - NORTH[1])
    check([e["reason"] for e in ended] == ["arrived"] and final["fighter"]["travel"] is None and gap < NEAR, f"resumed: {ended} {gap:.2f} m")

    cancel = {"op": "advance", "from": mark, "ticks": 8, "commands": [act(0, "cancel")]}
    dropped = decoded(behaviour.run_host(dotnet, [{"op": "load", "slot": "road"}, cancel, STATE], scenario, db))
    check(hero(dropped[-1])["fighter"]["travel"] is None and (hero(dropped[-1])["x"], hero(dropped[-1])["y"]) == (before["x"], before["y"]),
          "cancel after loading did not discard the travel")
    print(f"travel saves: held at tick {mark}, resumed and arrived {gap:.2f} m from the destination")


def defeat(dotnet, out, scenario):
    """LOTE055-B-R1: o golem derruba o herói; ele volta encostado num objeto de 0,41 m, e a viagem sai dali sem passo manual, também
    depois de salvar e carregar nesse ponto. O replay independente confere tudo."""
    session = Session(dotnet, scenario)
    session.go((11, 40.2), (9, 35), (10.5, 28), (14, 22), (16, 17.5))
    session.approach("golem", 1.2)
    for _ in range(600):
        if not session.hero()["alive"]:
            break
        session.step(ticks=8)
    check(not session.hero()["alive"], f"the golem never defeated the hero: {session.hero()['health']}")
    for _ in range(200):
        if session.hero()["alive"]:
            break
        session.step(ticks=1)
    hero = session.hero()
    haven = json.loads(scenario.read_text(encoding="utf-8"))["vitality"]["havens"][0]
    check(hero["alive"] and (hero["x"], hero["y"]) == (haven["x"], haven["y"]) and hero["z"] > 400_000 and hero["grounded"], f"not back on the edge: {hero}")
    back = session.tick

    for spot in ((10.6, 40.4), (10.6, 44.6), SOUTH):  # para o lado livre; atrás do objeto; longe
        session.go_to(spot)
        started = session.tick
        for _ in range(900):
            if not session.road():
                break
            was = session.hero()
            session.step(ticks=1)
            now = session.hero()
            step = now["speed"] // 30 + 1
            check(max(abs(now["x"] - was["x"]), abs(now["y"] - was["y"])) <= step, f"{spot}: jumped from {was['x'], was['y']} to {now['x'], now['y']}")
            check(now["z"] <= was["z"] + 300_000, f"{spot}: climbed more than a step at {session.tick}")
        ended = [e["reason"] for e in session.events if e["type"] == "travelended" and e["entity"] == "hero"]
        check(not session.road() and ended[-1] == "arrived" and session.distance(*spot) < NEAR, f"{spot}: {ended[-1:]} at {session.distance(*spot):.2f} m")
        print(f"travel after defeat: {spot} reached in {session.tick - started} ticks")
    session.close()

    outcome = behaviour.run_host(dotnet, [*flat.advances(session.script, session.tick, 8), RESULT], scenario)[-1]
    document = flat.replay(dotnet, outcome, out, "travel-defeat", scenario)
    problems = contracts.check_field(json.loads((out / "travel-defeat-scenario.json").read_text(encoding="utf-8")), json.loads(document))
    check(not problems, f"defeat: the independent replay disagrees: {problems[:1]}")

    # LOTE055-B-R2: no mesmo ponto de retorno, atacar de longe, sem nenhum passo manual.
    charge = {"op": "advance", "from": back, "ticks": 1, "commands": [act(0, "target-nearest"), act(0, "attack", attack="sword")]}
    chase = [{"op": "advance", "from": k, "ticks": 8, "commands": []} for k in range(back + 1, back + 601, 8)]
    raw = behaviour.run_host(dotnet, [*flat.advances(session.script, back, 8), charge, *chase, RESULT], scenario)
    fought = decoded(raw)
    after = [e for r in fought[-len(chase) - 2:-1] for e in r["events"] if e["entity"] == "hero"]
    check(not fought[-len(chase) - 2]["rejected"], f"attack refused on the edge: {fought[-len(chase) - 2]['rejected']}")
    check(not [e for e in after if e["type"] == "disengaged" and e["reason"] == "unreachable"], f"the attack gave up on the edge: {after[:4]}")
    check([e for e in after if e["type"] == "swung" and e["stage"] == "impact"], f"the hero never struck after leaving the edge: {after[:4]}")
    document = flat.replay(dotnet, raw[-1], out, "travel-charge", scenario)
    problems = contracts.check_field(json.loads((out / "travel-charge-scenario.json").read_text(encoding="utf-8")), json.loads(document))
    check(not problems, f"charge: the independent replay disagrees: {problems[:1]}")
    print("travel after defeat: the attack left the edge and struck")

    # Pedir a viagem no ponto de retorno, salvar antes de sair dele, carregar e retomar.
    for stale in out.glob("travel-defeat.db*"):
        stale.unlink()
    db = out / "travel-defeat.db"
    head = flat.advances(session.script, back, 8)
    ask = {"op": "advance", "from": back, "ticks": 1, "commands": [act(0, "move-to", **point(SOUTH))]}
    saved = decoded(behaviour.run_host(dotnet, [*head, ask, {"op": "save", "slot": "edge"}], scenario, db))
    check(not saved[-2]["rejected"] and saved[-1]["save"]["slot"] == "edge", f"not saved on the edge: {saved[-2]['rejected']}")
    resume = {"op": "advance", "from": back + 1, "ticks": 1, "commands": [act(0, "resume-travel")]}
    wait = [{"op": "advance", "from": k, "ticks": 8, "commands": []} for k in range(back + 2, back + 402, 8)]
    going = decoded(behaviour.run_host(dotnet, [{"op": "load", "slot": "edge"}, resume, *wait], scenario, db))
    held = [e for e in going[0]["events"] if e["type"] == "travelheld"]
    check(len(held) == 1 and held[0]["problem"] is None and not going[1]["rejected"], f"held on the edge: {held} {going[1]['rejected']}")
    check([e["reason"] for r in going[1:] for e in r["events"] if e["type"] == "travelended"] == ["arrived"], "resumed on the edge, did not arrive")
    print("travel after defeat: saved, loaded and resumed on the edge")


def migration(dotnet, out, scenario):
    """Um save com mercadores (0.14.0) só entra por pedido explícito, com backup e tudo igual; no cenário antigo continua carregando."""
    for stale in out.glob("travel-migration.db*"):
        stale.unlink()
    db = out / "travel-migration.db"
    world.use(OLD, OLD_VALIDATOR)
    walk = [{"op": "advance", "from": k, "ticks": 8, "commands": [act(0, "steer", heading=192)] if k == 0 else []} for k in range(0, 48, 8)]
    saved = decoded(behaviour.run_host(dotnet, [*walk, {"op": "save", "slot": "before"}, STATE], OLD, db))[-1]["state"]
    world.use(scenario, VALIDATOR)
    before = rows(db)
    refused = decoded(behaviour.run_host(dotnet, [{"op": "load", "slot": "before"}], scenario, db))[0]
    check(refused["error"]["code"] == "SAVE_NEEDS_MIGRATION" and rows(db) == before, f"an old save was touched: {refused}")
    ask = {"op": "migrate", "from": "before", "slot": "travel"}
    moved = decoded(behaviour.run_host(dotnet, [ask, ask], scenario, db))
    check(moved[0].get("save") == {"slot": "travel", "revision": 1, "migratedFrom": "before"}, f"migration {moved[0].get('error')}")
    check(moved[1]["error"]["code"] == "SAVE_CONFLICT", "a second migration must not overwrite")
    now = moved[0]["state"]
    for key in ("drops", "dropped", "ground"):
        check(saved[key] == now[key], f"{key} changed")
    check(saved["lore"]["quests"] == now["lore"]["quests"], "the journal changed")
    for a, b in zip(saved["entities"], now["entities"]):
        check(all(a[k] == b[k] for k in ("x", "y", "gold", "experience", "health", "energy", "abilities", "vitals")), f"{a['id']} changed")
        check(b["fighter"]["travel"] is None, f"{b['id']} is travelling after the migration")
    check([r for r in rows(db) if r[0] == "before"] == [r for r in before if r[0] == "before"], "the original changed")
    check(len(list(out.glob("travel-migration.db.pre-travel*.bak"))) == 1, "backup")
    world.use(OLD, OLD_VALIDATOR)
    again = decoded(behaviour.run_host(dotnet, [{"op": "load", "slot": "before"}, STATE], OLD, db))
    check(again[1]["state"] == saved, "the old save no longer loads in its own scenario")
    world.use(scenario, VALIDATOR)
    print("travel migration: the merchant save moved with backup")


def yard(dotnet, out, name, edit):
    """Uma variação do pátio da fixture no Rea.Headless, conferida também pelo validador independente."""
    document = json.loads(YARD.read_text(encoding="utf-8"))
    edit(document)
    path = out / f"travel-{name}-scenario.json"
    while True:
        path.write_text(json.dumps(document), encoding="utf-8")
        done = subprocess.run([dotnet, str(base.HEADLESS), str(path)], capture_output=True, timeout=120)
        result = json.loads(done.stdout)
        error = result.get("error")
        if not error or error["code"] not in ("ENTITY_DEFEATED", "NO_ROUTE"):
            break
        refused = int(error["path"].split("/")[2])  # o Headless para no primeiro pedido recusado: sai do roteiro e refaz
        document["commands"] = (document["commands"][:refused] if error["code"] == "ENTITY_DEFEATED"  # nada mais a quem caiu
                                else document["commands"][:refused] + document["commands"][refused + 1:])  # um corpo fechou a passagem
    check(done.returncode == 0 and result["status"] == "ok", f"{name}: {error}")
    problems = contracts.check_field(document, result)
    check(not problems, f"{name}: the independent replay disagrees: {problems[:1]}")
    return result


def yards(dotnet, out):
    """Dano no caminho não cancela, a derrota encerra, e dois viajantes disputando o mesmo ponto: o segundo desiste."""
    def alone(document):
        document["entities"] = [e for e in document["entities"] if e["id"] != "friend"]
        next(e for e in document["entities"] if e["id"] == "hero")["attributes"]["vitality"] = 1
        next(e for e in document["entities"] if e["id"] == "slime-a")["attributes"]["strength"] = 40  # a regeneração não acompanha
        spots = ({"x": 1_500_000, "y": 6_000_000}, {"x": 1_500_000, "y": 1_500_000})
        document["commands"] = [{"tick": tick, "type": "move-to", "entity": "hero", **spots[n % 2]} for n, tick in enumerate(range(0, 3600, 40))]
        document["ticks"] = 3600

    result = yard(dotnet, out, "alone", alone)
    hero = next(e for e in result["entities"] if e["id"] == "hero")
    travelling, hits = False, 0
    for event in result["events"]:
        if event["entity"] == "hero" and event["type"].startswith("travel-"):
            travelling = event["type"] == "travel-started"
        hits += travelling and event["type"] == "damaged" and event["target"] == "hero"
    check(hits > 0, "the creature never hit the hero on the way")
    check(not hero["alive"] and hero["fighter"]["travel"] is None and not hero["moving"], f"the hero did not fall: {hero['health']}")

    def crowd(document):
        spot = {"x": 1_500_000, "y": 6_000_000}
        document["commands"] = [{"tick": 0, "type": "move-to", "entity": name, **spot} for name in ("friend", "hero")]
        document["ticks"] = 300

    result = yard(dotnet, out, "crowd", crowd)
    ends = {e["entity"]: e["reason"] for e in result["events"] if e["type"] == "travel-ended"}
    check(ends == {"friend": "arrived", "hero": "unreachable"}, f"two travellers: {ends}")
    print(f"travel yard: hit {hits} times on the way, defeat ended the travel, the second traveller gave up")


def edge(dotnet, out):
    """LOTE055-B-R2: no pátio, o herói começa encostado num objeto de 0,41 m; o ataque de perto e a coleta com caminhada descem dali.
    O slime-a cai pelo tiro, sem o herói sair do lugar, e o que ele deixa é buscado da própria beira."""
    def prepare_edge(document, attack):
        document["terrain"]["surfaces"].append({"x0": 500_000, "y0": 3_650_000, "x1": 1_900_000, "y1": 4_150_000, "axis": "none", "h0": 411_000, "h1": 411_000})
        spots = {"hero": (1_000_000, 3_500_000), "slime-a": (1_500_000, 800_000), "friend": (6_500_000, 2_300_000)}
        for entity in document["entities"]:
            if entity["id"] in spots:
                entity["x"], entity["y"] = spots[entity["id"]]
            if entity["id"] == "slime-a":
                entity["behavior"].update(profile="reactive", patrol=0)
            if entity["id"] == "hero":
                entity["attributes"]["strength"] = 60  # um golpe basta
        document["commands"] = [{"tick": 0, "type": "target", "entity": "hero", "target": "slime-a"},
                                {"tick": 1, "type": "attack", "entity": "hero", "attack": attack}]
        document["ticks"] = 300

    def fetch(document):
        prepare_edge(document, "shot")
        document["commands"].append({"tick": 60, "type": "fetch", "entity": "hero", "drop": "drop:1"})

    charged = yard(dotnet, out, "edge-attack", lambda document: prepare_edge(document, "slash"))
    reasons = [e["reason"] for e in charged["events"] if e["type"] == "disengaged"]
    check(reasons == ["defeated"], f"the attack from the edge: {reasons}")
    fetched = yard(dotnet, out, "edge-fetch", fetch)
    kinds = [e["type"] for e in fetched["events"] if e["entity"] == "hero" and e["type"] in ("collected", "released")]
    check(kinds == ["collected"], f"the fetch from the edge: {kinds}")
    print("travel edge: the attack and the fetch left the edge")


def main():
    dotnet, out = sys.argv[1], Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    scenario = prepare(out)
    world.use(scenario, VALIDATOR)
    session, marks = journey(dotnet, scenario)
    schema(dotnet, scenario)
    determinism(dotnet, out, scenario, session)
    saves(dotnet, out, scenario, session, marks)
    defeat(dotnet, out, scenario)
    migration(dotnet, out, scenario)
    yards(dotnet, out)
    edge(dotnet, out)
    print("travel: all checks passed")


if __name__ == "__main__":
    main()
