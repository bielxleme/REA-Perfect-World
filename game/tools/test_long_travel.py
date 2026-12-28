"""Navegação autoritativa de longa distância no Vale, de ponta a ponta, com processos reais (LOTE058-A).

Uso: python -I -B tools/test_long_travel.py <dotnet> <pasta-de-saída>
Deixa em <pasta-de-saída> long-travel-result.json, long-travel-saves.db e long-travel-migration.db para o validador independente. O
cenário é o dos mercadores no 0.17.0, escrito na pasta de saída; não há interface gráfica (LOTE058-B). Só dados sintéticos e tempo
simulado.
"""
import json
import math
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_world as world  # noqa: E402
import test_behaviour as behaviour  # noqa: E402
import test_client as base  # noqa: E402
import test_spatial as flat  # noqa: E402
import test_travel as travel  # noqa: E402
import validate_contracts as contracts  # noqa: E402
from test_client import STATE, check, decoded, rows  # noqa: E402

VALIDATOR = contracts.validator("client-response-0.17.schema.json", ("scenario-0.17.schema.json",))
RESULT, act, point = behaviour.RESULT, behaviour.act, travel.point
M = travel.M
RULES = {"id": "valley-travel", "version": "0.1.0", "range": 80 * M, "search": 8000}  # limites EXPERIMENTAIS
CAMP, NORTH, EAST, SOUTH, TESSA = (12.0, 40.0), travel.NORTH, travel.EAST, travel.SOUTH, travel.TESSA
OUTSIDE = (0.75, 0.75)  # a borda atrás do paredão: ninguém chega andando
BEYOND = ((48.0, 40.0), (50.0, 50.0), (46.0, 12.0), (44.0, 20.0), (50.0, 30.0), (30.0, 8.0), (40.0, 8.0), (50.0, 8.0))


def prepare(out, name="long-travel-region", version="0.17.0", rules=RULES):
    """O Vale dos mercadores com o bloco da viagem."""
    document = json.loads(travel.OLD.read_text(encoding="utf-8"))
    document.update(version=version, travel=rules)
    path = out / f"{name}.json"
    path.write_text(json.dumps(document), encoding="utf-8")
    return path


def codes(reply):
    return [(r["index"], r["code"]) for r in reply["rejected"]]


def journey(dotnet, scenario):
    """Recusas, destinos além de 30 m, substituição e desistência."""
    session = travel.Session(dotnet, scenario)
    session.denied("DESTINATION_BLOCKED", **point(TESSA))
    session.denied("NO_ROUTE", **point(OUTSIDE))
    session.denied("NOTHING_TO_RESUME", "resume-travel")

    far = []
    for spot in BEYOND:
        if len(far) == 2:
            break
        if math.dist(spot, CAMP) <= 30:
            continue
        session.step(ticks=2)
        reply = session.step(act(0, "move-to", **point(spot)), ticks=1)
        if reply["rejected"]:
            check(reply["rejected"][0]["code"] in ("NO_ROUTE", "DESTINATION_BLOCKED"), f"{spot}: {reply['rejected']}")
            continue
        far.append(spot)
        session.do("cancel")
    check(len(far) == 2, f"only {far} accepted beyond 30 m")

    lasted = []
    for spot in far:
        started = session.tick
        session.go_to(spot)
        session.arrive(spot, most=2400)
        lasted.append((spot, session.tick - started))
    session.go_to(CAMP)
    session.step(ticks=8)
    session.go_to(SOUTH)
    session.arrive(SOUTH, most=2400)
    session.close()
    print(f"long travel journey: beyond 30 m {lasted}")
    return session, far


def budget(dotnet, out, scenario, far):
    """ROUTE_BUDGET: um pedido por personagem por tick e quatro por advance; o que passa não chega ao Core. Cancelar nunca conta."""
    spots = [point(s) for s in (NORTH, EAST, SOUTH, NORTH, EAST, SOUTH)]

    def move(at, n):
        return act(at, "move-to", **spots[n])

    def ask(commands, ticks=8, start=0):
        return {"op": "advance", "from": start, "ticks": ticks, "commands": commands}

    def hero(reply):
        return next(e for e in reply["state"]["entities"] if e["id"] == "hero")

    def destination(reply):
        road = hero(reply)["fighter"]["travel"]
        return road and {"x": road["x"], "y": road["y"]}

    same_tick = ask([move(0, 0), move(0, 1), act(0, "resume-travel")])
    first = decoded(behaviour.run_host(dotnet, [same_tick], scenario))[0]
    check(codes(first) == [(1, "ROUTE_BUDGET"), (2, "ROUTE_BUDGET")] and destination(first) == spots[0], f"same tick: {codes(first)}")

    spread = ask([move(at, at) for at in range(6)] + [act(6, "cancel")])
    lines = [spread, ask([move(0, 1)], start=8), RESULT]
    replies = decoded(behaviour.run_host(dotnet, lines, scenario))
    check(codes(replies[0]) == [(4, "ROUTE_BUDGET"), (5, "ROUTE_BUDGET")], f"four per advance: {codes(replies[0])}")
    check(destination(replies[0]) is None, "cancel was held back by the protection")
    check(not replies[1]["rejected"] and destination(replies[1]) == spots[1], f"the next advance starts over: {codes(replies[1])}")
    moves = [c for c in replies[2]["commands"] if c["type"] == "move-to"]
    check(len(moves) == 5, f"a budgeted request was recorded: {len(moves)}")

    refused = ask([act(at, "move-to", **point(OUTSIDE)) for at in range(4)] + [move(4, 0), act(4, "stop"), act(4, "cancel")])
    reply = decoded(behaviour.run_host(dotnet, [refused], scenario))[0]
    check(codes(reply) == [(n, "NO_ROUTE") for n in range(4)] + [(4, "ROUTE_BUDGET")], f"refusals also cost a search: {codes(reply)}")

    together = ask([move(0, 0), act(0, "cancel")])
    reply = decoded(behaviour.run_host(dotnet, [together], scenario))[0]
    check(not reply["rejected"] and destination(reply) is None, f"move and cancel in one tick: {codes(reply)}")

    again = [behaviour.run_host(dotnet, lines, scenario) for _ in range(2)]
    check([base.without_seq(r) for r in again[0]] == [base.without_seq(r) for r in again[1]], "the protection is not deterministic")

    old = prepare(out, "long-travel-previous", "0.16.0", travel.RULES)
    world.use(old, travel.VALIDATOR)
    reply = decoded(behaviour.run_host(dotnet, [spread], old))[0]
    check(not reply["rejected"], f"0.16.0 is limited now: {codes(reply)}")
    reply = decoded(behaviour.run_host(dotnet, [ask([act(0, "move-to", **point(far[0]))])], old))[0]
    check(codes(reply) == [(0, "OUT_OF_RANGE")], f"0.16.0 accepted a destination beyond 30 m: {codes(reply)}")
    world.use(scenario, VALIDATOR)
    print("long travel budget: 1 per character per tick, 4 per advance, cancel always taken")


def exhaustion(dotnet, out, scenario):
    """Busca esgotada não é falta de rota: no pedido (SEARCH_EXHAUSTED) e no caminho (travel-ended exhausted)."""
    tight = prepare(out, "long-travel-tight", rules={**RULES, "search": 64})
    asked = {"op": "advance", "from": 0, "ticks": 1, "commands": []}
    for spot in (NORTH, *BEYOND):  # o primeiro cujo caminho não é uma reta: com 64 células a busca não o alcança
        asked["commands"] = [act(0, "move-to", **point(spot))]
        reply = decoded(behaviour.run_host(dotnet, [asked], tight))[0]
        if reply["rejected"] and reply["rejected"][0]["code"] == "SEARCH_EXHAUSTED":
            break
    else:
        check(False, "no destination exhausts a budget of 64 cells")
    full = decoded(behaviour.run_host(dotnet, [asked], scenario))[0]
    check(not full["rejected"], f"{spot}: refused with the whole budget too: {full['rejected']}")
    world.use(tight, VALIDATOR)
    session = travel.Session(dotnet, tight)
    session.denied("SEARCH_EXHAUSTED", **point(spot))
    session.close()
    world.use(scenario, VALIDATOR)
    print(f"long travel exhaustion: {spot} is reachable, and refused as SEARCH_EXHAUSTED with 64 cells")

    def doors(document):
        document["version"] = "0.17.0"
        document["travel"] = {"id": "yard-travel", "version": "0.1.0", "range": 80 * M, "search": 64}
        document["terrain"]["surfaces"] = [{"x0": 4 * M, "y0": y0, "x1": 4_500_000, "y1": y1, "axis": "none", "h0": 3 * M, "h1": 3 * M}
                                           for y0, y1 in ((0, 3 * M), (4_250_000, 6_750_000))]
        spots = {"hero": (500_000, 3_750_000), "friend": (5_250_000, 2_250_000), "slime-a": (7_500_000, 5_500_000)}  # fora da reta do herói
        for entity in document["entities"]:
            if entity["id"] in spots:
                entity["x"], entity["y"] = spots[entity["id"]]
            if entity.get("behavior"):
                entity["behavior"].update(profile="passive", patrol=0)
        document["commands"] = [{"tick": 0, "type": "move-to", "entity": "hero", "x": 6_500_000, "y": 3_750_000},
                                {"tick": 0, "type": "move-to", "entity": "friend", "x": 4_250_000, "y": 3_750_000}]
        document["ticks"] = 300

    result = travel.yard(dotnet, out, "doors", doors)
    ends = {e["entity"]: e["reason"] for e in result["events"] if e["type"] == "travel-ended"}
    check(ends == {"friend": "arrived", "hero": "exhausted"}, f"two doors: {ends}")
    print("long travel exhaustion: refused and given up as exhausted, not as unreachable")


def determinism(dotnet, out, scenario, session):
    results, outcome = [], None
    for size in (1, 1, 2):  # até duas rotas por advance: a proteção do host não interfere
        outcome = behaviour.run_host(dotnet, [*flat.advances(session.script, session.tick, size), RESULT], scenario)[-1]
        results.append(base.without_seq(outcome))
    check(results[0] == results[1] == results[2], "batches or processes diverged")
    document = flat.replay(dotnet, outcome, out, "long-travel-run", scenario)
    (out / "long-travel-result.json").write_bytes(document)
    played = json.loads((out / "long-travel-run-scenario.json").read_text(encoding="utf-8"))
    problems = contracts.check_field(played, json.loads(document))
    check(not problems, f"the independent replay disagrees: {problems[:1]}")


def hero_of(reply):
    return next(e for e in reply["state"]["entities"] if e["id"] == "hero")


def wait(start, ticks):
    return [{"op": "advance", "from": k, "ticks": 8, "commands": []} for k in range(start, start + ticks, 8)]


def reached(replies, spot):
    ended = [e["reason"] for r in replies for e in r.get("events", []) if e["type"] == "travelended" and e["entity"] == "hero"]
    final = hero_of(replies[-1])
    gap = math.hypot(final["x"] / M - spot[0], final["y"] / M - spot[1])
    check(ended == ["arrived"] and final["fighter"]["travel"] is None and gap < travel.NEAR, f"{spot}: {ended} {gap:.2f} m")


def saves(dotnet, out, scenario, spot):
    """Salvar no meio de um percurso longo: carregado, ele espera o resume-travel e chega."""
    for stale in out.glob("long-travel-saves.db*"):
        stale.unlink()
    db = out / "long-travel-saves.db"
    ask = {"op": "advance", "from": 0, "ticks": 1, "commands": [act(0, "move-to", **point(spot))]}
    saved = decoded(behaviour.run_host(dotnet, [ask, *wait(1, 96), {"op": "save", "slot": "road"}, STATE], scenario, db))
    before = hero_of(saved[-1])
    check(saved[-2]["save"]["slot"] == "road" and before["fighter"]["travel"] and before["moving"], f"not saved on the way: {saved[-2]}")

    lines = [{"op": "load", "slot": "road"}, *wait(97, 48), {"op": "save", "slot": "held"}]
    held = decoded(behaviour.run_host(dotnet, lines, scenario, db))
    road = hero_of(held[0])["fighter"]["travel"]
    check([e["type"] for e in held[0]["events"]] == ["travelheld"] and road["held"] and road["x"] == point(spot)["x"], f"not held: {road}")
    check((hero_of(held[-2])["x"], hero_of(held[-2])["y"]) == (before["x"], before["y"]), "a held travel moved")

    resume = {"op": "advance", "from": 145, "ticks": 1, "commands": [act(0, "resume-travel")]}
    going = decoded(behaviour.run_host(dotnet, [{"op": "load", "slot": "held"}, resume, *wait(146, 1600), STATE], scenario, db))
    check(not going[1]["rejected"], f"resume: {going[1]['rejected']}")
    reached(going, spot)

    old = out / "long-travel-previous.json"
    refused = decoded(behaviour.run_host(dotnet, [{"op": "load", "slot": "road"}], old, db))
    check(refused[0]["error"]["code"] == "SAVE_OTHER_SCENARIO", f"0.16.0 took a long travel save: {refused[0]}")
    print(f"long travel saves: held, resumed and arrived at {spot}")


def migration(dotnet, out, scenario):
    """Saves 0.14.0 e 0.15.0 (este com a viagem em andamento) só entram por pedido explícito, com backup e o original intacto."""
    for stale in out.glob("long-travel-migration.db*"):
        stale.unlink()
    db = out / "long-travel-migration.db"
    previous = out / "long-travel-previous.json"

    world.use(travel.OLD, travel.OLD_VALIDATOR)
    walk = [{"op": "advance", "from": k, "ticks": 8, "commands": [act(0, "steer", heading=192)] if k == 0 else []} for k in range(0, 48, 8)]
    merchant = decoded(behaviour.run_host(dotnet, [*walk, {"op": "save", "slot": "merchant"}, STATE], travel.OLD, db))[-1]["state"]

    world.use(previous, travel.VALIDATOR)
    ask = {"op": "advance", "from": 0, "ticks": 1, "commands": [act(0, "move-to", **point(NORTH))]}
    walking = decoded(behaviour.run_host(dotnet, [ask, *wait(1, 24), {"op": "save", "slot": "walking"}, STATE], previous, db))[-1]["state"]
    road = next(e for e in walking["entities"] if e["id"] == "hero")["fighter"]["travel"]
    check(road and not road["held"], f"the 0.16.0 save is not on the way: {road}")

    world.use(scenario, VALIDATOR)
    for slot, saved, target in (("merchant", merchant, "from-merchant"), ("walking", walking, "from-travel")):
        before = rows(db)
        refused = decoded(behaviour.run_host(dotnet, [{"op": "load", "slot": slot}], scenario, db))[0]
        check(refused["error"]["code"] == "SAVE_NEEDS_MIGRATION" and rows(db) == before, f"{slot}: {refused}")
        order = {"op": "migrate", "from": slot, "slot": target}
        moved = decoded(behaviour.run_host(dotnet, [order, order], scenario, db))
        check(moved[0].get("save") == {"slot": target, "revision": 1, "migratedFrom": slot}, f"{slot}: {moved[0].get('error')}")
        check(moved[1]["error"]["code"] == "SAVE_CONFLICT", f"{slot}: a second migration must not overwrite")
        now = moved[0]["state"]
        for key in ("drops", "dropped", "ground"):
            check(saved[key] == now[key], f"{slot}: {key} changed")
        check(saved["lore"]["quests"] == now["lore"]["quests"], f"{slot}: the journal changed")
        for a, b in zip(saved["entities"], now["entities"]):
            check(all(a[k] == b[k] for k in ("x", "y", "gold", "experience", "health", "energy", "abilities", "vitals")), f"{slot}: {a['id']} changed")
        check([r for r in rows(db) if r[0] == slot] == [r for r in before if r[0] == slot], f"{slot}: the original changed")

        journey_now = hero_of(moved[0])["fighter"]["travel"]
        if slot == "merchant":
            check(journey_now is None, "a merchant save came travelling")
            continue
        check(journey_now["held"] and (journey_now["x"], journey_now["y"]) == (road["x"], road["y"]) and not hero_of(moved[0])["moving"],
              f"the migrated travel is not held: {journey_now}")
        check([e["type"] for e in moved[0]["events"]] == ["travelheld"], f"no notice of the held travel: {moved[0]['events']}")
        resume = {"op": "advance", "from": 0, "ticks": 1, "commands": [act(0, "resume-travel")]}
        going = decoded(behaviour.run_host(dotnet, [{"op": "load", "slot": target}, resume, *wait(1, 1200), STATE], scenario, db))
        check(not going[1]["rejected"], f"resume after migration: {going[1]['rejected']}")
        reached(going, NORTH)

    check(len(list(out.glob("long-travel-migration.db.pre-long-travel*.bak"))) == 2, "backups")
    for slot, saved, path, validator in (("merchant", merchant, travel.OLD, travel.OLD_VALIDATOR),
                                         ("walking", walking, previous, travel.VALIDATOR)):
        world.use(path, validator)
        again = decoded(behaviour.run_host(dotnet, [{"op": "load", "slot": slot}, STATE], path, db))[1]["state"]
        check((again["tick"], again["drops"]) == (saved["tick"], saved["drops"]), f"{slot}: no longer loads in its own scenario")
    world.use(scenario, VALIDATOR)
    print("long travel migration: the 0.14.0 and 0.15.0 saves moved with backup, the journey held")


def main():
    dotnet, out = sys.argv[1], Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    scenario = prepare(out)
    client = travel.OLD.with_name("region-long-travel-scenario.json")  # LOTE058-B: o cliente joga o cenário que se testa aqui
    check(json.loads(client.read_text(encoding="utf-8")) == json.loads(scenario.read_text(encoding="utf-8")),
          "the client scenario differs from the tested one")
    world.use(scenario, VALIDATOR)
    session, far = journey(dotnet, scenario)
    determinism(dotnet, out, scenario, session)
    budget(dotnet, out, scenario, far)
    exhaustion(dotnet, out, scenario)
    saves(dotnet, out, scenario, far[0])
    migration(dotnet, out, scenario)
    print("long travel: all checks passed")


if __name__ == "__main__":
    main()
