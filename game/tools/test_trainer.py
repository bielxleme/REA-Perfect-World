"""Aprender com a Instrutora Dalva no Vale, de ponta a ponta, com processos reais (LOTE052).

Uso: python -I -B tools/test_trainer.py <dotnet> <pasta-de-saída>
Deixa em <pasta-de-saída> trainer-result.json, trainer-saves.db e trainer-migration.db para o validador independente. Só dados
sintéticos e tempo simulado.
"""
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_vitality as vitality  # noqa: E402  (ajusta os módulos anteriores; o que segue os ajusta de novo)
import test_quests as quests  # noqa: E402
import test_world as world  # noqa: E402
import test_behaviour as behaviour  # noqa: E402
import test_client as base  # noqa: E402
import test_spatial as flat  # noqa: E402
import validate_contracts as contracts  # noqa: E402
from test_client import STATE, check, decoded, rows  # noqa: E402

OLD = base.GAME / "client" / "region-journey-scenario.json"  # o 0.13.0 da jornada (LOTE-050-B)
SCENARIO = base.GAME / "client" / "region-trainer-scenario.json"
VALIDATOR = contracts.validator("client-response-0.14.schema.json", ("scenario-0.14.schema.json",))
RESULT, act = behaviour.RESULT, behaviour.act
START = json.loads(SCENARIO.read_text(encoding="utf-8"))
OFFERS = {o["id"]: o for o in START["trainer"]["offers"]}
DALVA = next(n for n in START["lore"]["npcs"] if n["id"] == "dalva")
KNOWN = START["entities"][0]["abilities"]
M = 1_000_000
quests.NPCS["dalva"] = DALVA
quests.LORE += ("abilitylearned",)


class Session(vitality.Session):
    def offers(self):
        return {o["id"]: o for o in self.state["trainer"]["offers"]}

    def purse(self):
        """O que uma recusa não pode mudar: Ouro, itens, habilidades, experiência e diário."""
        hero = self.hero()
        return json.dumps([hero["gold"], hero["inventory"]["items"], hero["abilities"], hero["experience"], self.lore()["quests"]])

    def denied(self, code, kind="learn", **fields):
        before = self.purse()
        check(self.refused(act(0, kind, **fields)) == [code], f"{kind} {fields} was not refused with {code}")
        check(self.purse() == before, f"{kind} {fields}: a refusal changed gold, items, abilities or the journal")

    def learn(self, offer, via=None):
        """Aprende (pelo pedido direto ou por uma opção) e confere o preço, os itens, o evento e a barra."""
        spec, gold, owned, known = OFFERS[offer], int(self.hero()["gold"]), self.owned(), list(self.hero()["abilities"])
        events = self.say("choose", option=via) if via else self.say("learn", offer=offer)
        learned = [e for e in events if e["type"] == "abilitylearned"]
        check(len(learned) == 1 and learned[0]["offer"] == offer and learned[0]["npc"] == "dalva" and learned[0]["paid"] == spec["gold"]
              and int(learned[0]["gold"]) == gold - spec["gold"] == int(self.hero()["gold"]), f"price of {offer}: {learned}")
        for item in spec["items"]:
            check(self.owned().get(item["item"], 0) == owned[item["item"]] - item["quantity"], f"{offer}: {item} not charged")
        check(self.hero()["abilities"] == [*known, spec["ability"]], f"abilities after {offer}: {self.hero()['abilities']}")
        check(self.offers()[offer]["refusal"] == "ALREADY_LEARNED", f"{offer} still offered")


def journey(dotnet):
    """Recusas por conversa, distância, nível, requisito, Ouro e oferta; duas lições pagas pelas missões; a aprendida em combate."""
    session, marks = Session(dotnet, SCENARIO), {}
    shown = session.state["trainer"]
    check(shown["limit"] == 16 and [o["id"] for o in shown["offers"]] == list(OFFERS), f"offers: {shown}")
    check(session.hero()["abilities"] == KNOWN and len(KNOWN) == 4, f"start: {session.hero()['abilities']}")
    check({k: o["refusal"] for k, o in session.offers().items()}
          == {"teach-fortify": "NOT_ENOUGH_GOLD", "teach-weaken": "CONDITION_NOT_MET", "teach-wound": "LEVEL_TOO_LOW"}, f"refusals: {shown}")
    for uid, slot in (("hero:1", "weapon"), ("hero:2", "armor")):
        session.gear("equip", uid=uid, slot=slot)
    session.denied("NO_CONVERSATION", offer="teach-fortify")
    session.near("dalva")
    session.denied("NO_CONVERSATION", offer="teach-fortify")
    session.say("talk", npc="dalva")
    session.denied("LEVEL_TOO_LOW", offer="teach-wound")
    session.denied("CONDITION_NOT_MET", offer="teach-weaken")
    session.denied("NOT_ENOUGH_GOLD", offer="teach-fortify")
    session.denied("NOT_ENOUGH_GOLD", "choose", option="learn-fortify")
    session.denied("UNKNOWN_OFFER", offer="teach-flight")
    check(session.lore()["talk"]["node"] == "start", "a refused option moved the talk")
    marks["refused"] = session.tick
    session.say("leave")

    session.near("ilda")
    session.talk("ilda", "ask-first", "accept-first", "ok")
    session.near("bento")
    session.talk("bento", "report", "accept-slimes", "ok")
    session.say("talk", npc="bento")
    session.denied("UNKNOWN_OFFER", offer="teach-fortify")  # com Ouro bastante, mas a conversa é com outro
    session.say("leave")
    session.near("dalva")
    session.say("talk", npc="dalva")
    session.learn("teach-fortify", via="learn-fortify")
    session.denied("ALREADY_LEARNED", offer="teach-fortify")
    session.denied("NOT_ENOUGH_GOLD", offer="teach-weaken")
    marks["first"] = session.tick
    session.say("leave")

    # Gel e nível no prado: o slime-a ressurge até a missão ficar pronta.
    for _ in range(12):
        if session.quest("slime-trouble")["status"] == "ready":
            break
        check(session.until(lambda: session.entity("slime-a")["alive"], 900), "slime-a never came back")
        session.order("sword", "slime-a")
        check(session.until(lambda: not session.entity("slime-a")["alive"], 1800), "slime-a survived")
        session.step(act(0, "cancel"), ticks=1)
        for drop in [d["id"] for d in session.state["drops"] if d["item"] == "slime-gel"]:
            session.step(act(0, "fetch", drop=drop), ticks=1)
            session.until(lambda: not any(d["id"] == drop for d in session.state["drops"]), 300)
    check(session.quest("slime-trouble")["status"] == "ready" and int(session.hero()["level"]) >= 2, "the second quest is not ready")
    session.near("dalva")
    session.say("talk", npc="dalva")
    if int(session.hero()["gold"]) < OFFERS["teach-wound"]["gold"]:
        session.denied("NOT_ENOUGH_GOLD", offer="teach-wound")
    session.say("leave")
    session.near("ilda")
    session.talk("ilda", "deliver-gel", "ok")
    session.near("dalva")
    session.say("talk", npc="dalva")
    session.learn("teach-wound")
    if session.owned().get("slime-gel", 0) >= 2 and int(session.hero()["gold"]) >= 20:
        session.learn("teach-weaken")
    marks["second"] = session.tick
    session.go((DALVA["x"] / M + 6, DALVA["y"] / M - 2))
    check(session.lore()["talk"] is None, "the talk survived the distance")
    session.denied("NO_CONVERSATION", offer="teach-weaken")

    check(session.until(lambda: session.entity("slime-a")["alive"], 900), "slime-a never came back")
    session.step(act(0, "target", target="slime-a"), ticks=1)
    check(not session.step(act(0, "ability", ability="lasting-wound"), ticks=1)["rejected"], "the learned ability was refused")
    check(session.until(lambda: any(e["ability"] == "lasting-wound" for e in session.entity("slime-a")["effects"]), 900), "no wound on the slime")
    marks["used"] = session.tick
    session.close()
    print(f"trainer journey: {session.tick} ticks, learned {session.hero()['abilities'][4:]}, {session.hero()['gold']} gold left")
    return session, marks


def determinism(dotnet, out, session):
    results, outcome = [], None
    for size in (1, 8, 8):
        outcome = behaviour.run_host(dotnet, [*flat.advances(session.script, session.tick, size), RESULT], SCENARIO)[-1]
        results.append(base.without_seq(outcome))
    check(results[0] == results[1] == results[2], "batches or processes diverged")
    document = flat.replay(dotnet, outcome, out, "trainer-run", SCENARIO)
    (out / "trainer-result.json").write_bytes(document)
    played = json.loads((out / "trainer-run-scenario.json").read_text(encoding="utf-8"))
    problems = contracts.check_field(played, json.loads(document))
    check(not problems, f"the independent replay disagrees: {problems[:1]}")


def saves(dotnet, out, session, marks):
    """Salvar depois das recusas, de cada lição ou com a aprendida em uso: carregar dá o mesmo que seguir."""
    for stale in out.glob("trainer-saves.db*"):
        stale.unlink()
    db = out / "trainer-saves.db"
    for label, mark in marks.items():
        head = flat.advances(session.script, mark, 1)
        tail = flat.advances(session.script, min(session.tick, mark + 120), 1, start=mark)
        whole = decoded(behaviour.run_host(dotnet, [*head, {"op": "save", "slot": label}, *tail, STATE], SCENARIO, db))
        check(whole[len(head)]["save"]["slot"] == label, f"{label}: no save: {whole[len(head)]}")
        resumed = decoded(behaviour.run_host(dotnet, [{"op": "load", "slot": label}, *tail, STATE], SCENARIO, db))
        check(resumed[0]["state"]["tick"] == mark and resumed[-1]["state"] == whole[-1]["state"], f"{label}: the resumed run diverged")


def migration(dotnet, out):
    """Um save da jornada só entra por pedido explícito, com backup e tudo igual, inclusive as sete habilidades; quem estava no lugar da
    instrutora vai para o lado. No cenário antigo, o save antigo continua carregando."""
    for stale in out.glob("trainer-migration.db*"):
        stale.unlink()
    db = out / "trainer-migration.db"
    world.use(OLD, vitality.VALIDATOR)
    old = vitality.Session(dotnet, OLD)
    for uid, slot in (("hero:1", "weapon"), ("hero:2", "armor")):
        old.gear("equip", uid=uid, slot=slot)
    old.near("ilda")
    old.talk("ilda", "ask-first", "accept-first", "ok")
    old.go((DALVA["x"] / M, DALVA["y"] / M))
    old.close()
    saved = decoded(behaviour.run_host(dotnet, [*flat.advances(old.script, old.tick, 8), {"op": "save", "slot": "vitality"}, STATE], OLD, db))[-1]
    world.use(SCENARIO, VALIDATOR)
    before = rows(db)

    replies = decoded(behaviour.run_host(dotnet, [STATE, {"op": "load", "slot": "vitality"}], SCENARIO, db))
    check(replies[1]["error"]["code"] == "SAVE_NEEDS_MIGRATION" and rows(db) == before, f"an old save was touched: {replies[1]}")
    ask = {"op": "migrate", "from": "vitality", "slot": "trainer"}
    moved = decoded(behaviour.run_host(dotnet, [ask, ask], SCENARIO, db))
    check(moved[0].get("save") == {"slot": "trainer", "revision": 1, "migratedFrom": "vitality"}, f"migration {moved[0].get('error')}")
    check(moved[1]["error"]["code"] == "SAVE_CONFLICT", "a second migration must not overwrite")
    was, now = saved["state"], moved[0]["state"]
    for key in ("drops", "dropped", "ground"):
        check(was[key] == now[key], f"{key} changed")
    check(was["lore"]["quests"] == now["lore"]["quests"], "the journal changed")
    for a, b in zip(was["entities"], now["entities"]):
        bag = [{k: v for k, v in (e["inventory"] or {}).items() if k != "readyAt"} for e in (a, b)]  # o tempo recomeça em 0
        check(all(a[k] == b[k] for k in ("gold", "experience", "health", "energy", "abilities", "vitals")) and bag[0] == bag[1], f"{a['id']} changed")
    hero = next(e for e in now["entities"] if e["kind"] == "character")
    check(len(hero["abilities"]) == 7 and all(o["refusal"] == "ALREADY_LEARNED" for o in now["trainer"]["offers"]), f"learned: {hero['abilities']}")
    gap = max(abs(hero["x"] - DALVA["x"]), abs(hero["y"] - DALVA["y"])) / M
    check(0.4 < gap < 2.0, f"the hero is {gap:.2f} m from the instructor's place")
    check([r for r in rows(db) if r[0] == "vitality"] == [r for r in before if r[0] == "vitality"]
          and len(list(out.glob("trainer-migration.db.pre-trainer*.bak"))) == 1, "original or backup")
    world.use(OLD, vitality.VALIDATOR)
    again = decoded(behaviour.run_host(dotnet, [{"op": "load", "slot": "vitality"}, STATE], OLD, db))
    check(again[1]["state"] == saved["state"], "the old save no longer loads in its own scenario")
    world.use(SCENARIO, VALIDATOR)
    print(f"trainer migration: journey save moved with backup, seven abilities kept, hero {gap:.2f} m from the instructor")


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
    print("trainer: all checks passed")


if __name__ == "__main__":
    main()
