"""Regeneração, derrota e volta ao ponto seguro no Vale, de ponta a ponta, com processos reais (LOTE-050-A).

Uso: python -I -B tools/test_vitality.py <dotnet> <pasta-de-saída>
Deixa em <pasta-de-saída> vitality-result.json, vitality-saves.db e vitality-migration.db para o validador independente. Só dados
sintéticos e tempo simulado.
"""
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_quests as quests  # noqa: E402  (ajusta os módulos anteriores; o que segue os ajusta de novo)
import test_world as world  # noqa: E402
import test_behaviour as behaviour  # noqa: E402
import test_client as base  # noqa: E402
import test_spatial as flat  # noqa: E402
import validate_contracts as contracts  # noqa: E402
from test_client import STATE, check, decoded, rows  # noqa: E402

OLD = quests.SCENARIO  # o 0.12.0 do LOTE-049-A
SCENARIO = base.GAME / "client" / "region-vitality-scenario.json"
VALIDATOR = contracts.validator("client-response-0.13.schema.json", ("scenario-0.13.schema.json",))
RESULT, act = behaviour.RESULT, behaviour.act
START = json.loads(SCENARIO.read_text(encoding="utf-8"))
RULES = START["vitality"]
HAVEN = RULES["havens"][0]
M = 1_000_000


def half_up(numerator, denominator):
    return (2 * numerator + denominator) // (2 * denominator)


class Session(quests.Session):
    def vitals(self):
        return self.hero()["vitals"]

    def wait(self, ticks):
        """Avança sem comandos, em blocos de até 8 ticks (o máximo de um pedido)."""
        while ticks > 0:
            self.step(ticks=min(8, ticks))
            ticks -= min(8, ticks)

    def snapshot(self):
        """O que a derrota não pode mudar: energia, Ouro, experiência, nível, itens e diário."""
        hero = self.hero()
        return (hero["energy"], hero["gold"], hero["experience"], hero["level"], self.owned(), self.lore()["quests"])


def journey(dotnet):
    """Aceita a primeira missão, vai até o golem, cai, espera sem agir e volta no acampamento com metade da vida e nada mais."""
    session, marks = Session(dotnet, SCENARIO), {}
    vitality = session.state["vitality"]
    check((vitality["interval"], vitality["life"], vitality["energy"], vitality["delay"], vitality["returnLife"])
          == (RULES["regeneration"]["interval"], RULES["regeneration"]["life"], RULES["regeneration"]["energy"],
              RULES["revival"]["delay"], RULES["revival"]["life"]), f"rules: {vitality}")
    check([h["id"] for h in vitality["havens"]] == ["ilda-camp"], f"havens: {vitality['havens']}")
    check(session.vitals() == {"revive": 0, "havens": ["ilda-camp"]}, f"vitals: {session.vitals()}")
    check(all(e["vitals"] is None for e in session.state["entities"] if e["kind"] == "creature"), "a creature has vitals")
    for uid, slot in (("hero:1", "weapon"), ("hero:2", "armor")):
        session.gear("equip", uid=uid, slot=slot)
    session.near("ilda")
    session.talk("ilda", "ask-first", "accept-first", "ok")
    check(session.quest("first-steps")["status"] == "active", "the first quest is not active")

    # Até o golem pela trilha; parado ao lado dele, sem revidar, até cair.
    session.go((11, 40.2), (9, 35), (10.5, 28), (14, 22), (16, 17.5))
    session.approach("golem", 1.2)
    check(session.until(lambda: session.entity("golem")["target"] == "hero", 600), "the golem never noticed the hero")
    marks["fighting"] = session.tick
    hurt = None
    for _ in range(900):
        if not session.hero()["alive"]:
            break
        hero = session.hero()
        if hurt is None and int(hero["health"]) < int(hero["maxHealth"]):
            hurt = (session.tick, hero["health"])
        session.step(ticks=4)
    check(not session.hero()["alive"], f"the golem never defeated the hero: {session.hero()['health']}")
    fell = next(e for e in session.events if e["type"] == "defeated" and e["entity"] == "hero")
    before, place = session.snapshot(), (session.hero()["x"], session.hero()["y"])
    check(session.vitals()["revive"] == int(fell["tick"]) + RULES["revival"]["delay"], f"return tick: {session.vitals()} after {fell}")
    check(session.refused(act(0, "steer", heading=0)) == ["ENTITY_DEFEATED"], "a fallen hero moved")
    marks["fallen"] = session.tick

    check(session.until(lambda: session.hero()["alive"], RULES["revival"]["delay"] + 10), "the hero never returned")
    back = next(e for e in session.events if e["type"] == "revived")
    hero = session.hero()
    expected = max(1, half_up(int(hero["maxHealth"]) * RULES["revival"]["life"], 1000))
    check(int(back["tick"]) == int(fell["tick"]) + RULES["revival"]["delay"] and back["haven"] == "ilda-camp"
          and int(back["health"]) == expected == int(hero["health"]), f"return: {back}, hero {hero['health']}/{hero['maxHealth']}")
    check((hero["x"], hero["y"]) == (HAVEN["x"], HAVEN["y"]) and (hero["x"], hero["y"]) != place, "not at the camp")
    check(session.snapshot() == before, "the defeat changed energy, gold, experience, level, items or the journal")
    check(session.entity("golem")["target"] != "hero", "the golem still targets the returned hero")
    check(session.vitals() == {"revive": 0, "havens": ["ilda-camp"]}, f"vitals after the return: {session.vitals()}")
    marks["returned"] = session.tick

    # Fora de combate, a mesma taxa: pulsos inteiros a cada intervalo.
    session.wait((-session.tick) % RULES["regeneration"]["interval"] or RULES["regeneration"]["interval"])
    resting = int(session.hero()["health"])
    session.wait(3 * RULES["regeneration"]["interval"])
    check(int(session.hero()["health"]) == min(int(session.hero()["maxHealth"]), resting + 3 * RULES["regeneration"]["life"]),
          f"regeneration at rest: {resting} -> {session.hero()['health']}")
    check(not any(e["type"] == "revived" for e in session.events if int(e["tick"]) > int(back["tick"])), "a second return")
    session.close()
    print(f"vitality journey: {session.tick} ticks, hurt at {hurt}, fell at {fell['tick']}, back at {back['tick']} with {back['health']}")
    return session, marks


def determinism(dotnet, out, session):
    results, outcome = [], None
    for size in (1, 8, 8):
        outcome = behaviour.run_host(dotnet, [*flat.advances(session.script, session.tick, size), RESULT], SCENARIO)[-1]
        results.append(base.without_seq(outcome))
    check(results[0] == results[1] == results[2], "batches or processes diverged")
    document = flat.replay(dotnet, outcome, out, "vitality-run", SCENARIO)
    (out / "vitality-result.json").write_bytes(document)
    played = json.loads((out / "vitality-run-scenario.json").read_text(encoding="utf-8"))
    problems = contracts.check_field(played, json.loads(document))
    check(not problems, f"the independent replay disagrees: {problems[:1]}")


def saves(dotnet, out, session, marks):
    """Salvar em combate, caído à espera da volta ou logo depois: carregar dá o mesmo que seguir."""
    for stale in out.glob("vitality-saves.db*"):
        stale.unlink()
    db = out / "vitality-saves.db"
    for label, mark in marks.items():
        head = flat.advances(session.script, mark, 1)
        tail = flat.advances(session.script, min(session.tick, mark + 240), 1, start=mark)
        whole = decoded(behaviour.run_host(dotnet, [*head, {"op": "save", "slot": label}, *tail, STATE], SCENARIO, db))
        check(whole[len(head)]["save"]["slot"] == label, f"{label}: no save: {whole[len(head)]}")
        resumed = decoded(behaviour.run_host(dotnet, [{"op": "load", "slot": label}, *tail, STATE], SCENARIO, db))
        check(resumed[0]["state"]["tick"] == mark and resumed[-1]["state"] == whole[-1]["state"], f"{label}: the resumed run diverged")


def migration(dotnet, out):
    """Um save das missões só entra por pedido explícito, com backup, com tudo igual e os pontos desbloqueados do catálogo."""
    for stale in out.glob("vitality-migration.db*"):
        stale.unlink()
    db = out / "vitality-migration.db"
    world.use(OLD, quests.VALIDATOR)
    old = quests.Session(dotnet, OLD)
    for uid, slot in (("hero:1", "weapon"), ("hero:2", "armor")):
        old.gear("equip", uid=uid, slot=slot)
    old.near("ilda")
    old.talk("ilda", "ask-first", "accept-first", "ok")
    old.close()
    saved = decoded(behaviour.run_host(dotnet, [*flat.advances(old.script, old.tick, 8), {"op": "save", "slot": "quests"}, STATE], OLD, db))[-1]
    world.use(SCENARIO, VALIDATOR)
    before = rows(db)

    replies = decoded(behaviour.run_host(dotnet, [STATE, {"op": "load", "slot": "quests"}], SCENARIO, db))
    check(replies[1]["error"]["code"] == "SAVE_NEEDS_MIGRATION" and rows(db) == before, f"an old save was touched: {replies[1]}")
    moved = decoded(behaviour.run_host(dotnet, [{"op": "migrate", "from": "quests", "slot": "vitality"},
                                                {"op": "migrate", "from": "quests", "slot": "vitality"}], SCENARIO, db))
    check(moved[0].get("save") == {"slot": "vitality", "revision": 1, "migratedFrom": "quests"}, f"migration {moved[0].get('error')}")
    check(moved[1]["error"]["code"] == "SAVE_CONFLICT", "a second migration must not overwrite")
    was, now = saved["state"], moved[0]["state"]
    for key in ("drops", "dropped", "ground"):
        check(was[key] == now[key], f"{key} changed")
    check(was["lore"]["quests"] == now["lore"]["quests"], "the journal changed")
    for a, b in zip(was["entities"], now["entities"]):
        bag = [{k: v for k, v in (e["inventory"] or {}).items() if k != "readyAt"} for e in (a, b)]  # o tempo recomeça em 0
        check((a["gold"], a["experience"], a["health"], a["energy"], bag[0]) == (b["gold"], b["experience"], b["health"], b["energy"], bag[1]),
              f"{a['id']} changed")
        check(b["vitals"] == ({"revive": 0, "havens": ["ilda-camp"]} if b["kind"] == "character" else None), f"{b['id']} vitals {b['vitals']}")
    check([r for r in rows(db) if r[0] == "quests"] == [r for r in before if r[0] == "quests"]
          and len(list(out.glob("vitality-migration.db.pre-vitality*.bak"))) == 1, "original or backup")
    print("vitality migration: quests save moved with backup, journal kept, unlocked havens set")


def held(dotnet, out):
    session, marks = journey(dotnet)
    determinism(dotnet, out, session)
    saves(dotnet, out, session, marks)


def main():
    """Sem partes nomeadas, todas, em ordem; nomeadas, só elas."""
    dotnet, out = sys.argv[1], Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    parts = {"held": held, "migration": migration}
    for name in sys.argv[3:] or parts:
        world.use(SCENARIO, VALIDATOR)
        parts[name](dotnet, out)
    print("vitality: all checks passed")


if __name__ == "__main__":
    main()
