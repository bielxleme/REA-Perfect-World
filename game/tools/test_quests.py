"""NPCs, diálogos e missões no Vale, de ponta a ponta, com processos reais (LOTE-049-A).

Uso: python -I -B tools/test_quests.py <dotnet> <pasta-de-saída>
Deixa em <pasta-de-saída> quests-result.json, quests-saves.db e quests-migration.db para o validador independente. Só dados
sintéticos e tempo simulado.
"""
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_world as world  # noqa: E402  (ajusta os módulos anteriores; o que segue os ajusta de novo)
import test_behaviour as behaviour  # noqa: E402
import test_client as base  # noqa: E402
import test_spatial as flat  # noqa: E402
import validate_contracts as contracts  # noqa: E402
from test_client import STATE, check, decoded, rows  # noqa: E402

OLD = world.SCENARIO  # o 0.11.0 do LOTE-048-B-R2
SCENARIO = base.GAME / "client" / "region-quests-scenario.json"
VALIDATOR = contracts.validator("client-response-0.12.schema.json", ("scenario-0.12.schema.json",))
RESULT, act = behaviour.RESULT, behaviour.act
START = json.loads(SCENARIO.read_text(encoding="utf-8"))
NPCS = {n["id"]: n for n in START["lore"]["npcs"]}
QUESTS = {q["id"]: q for q in START["lore"]["quests"]}
M = 1_000_000
LORE = ("talked", "chose", "talkended", "questaccepted", "questprogressed", "questdelivered", "questrewarded", "rewardwithheld",
        "questabandoned")


class Session(world.Session):
    def lore(self):
        return self.state["lore"]

    def quest(self, name):
        return next((q for q in self.lore()["quests"] if q["id"] == name), None)

    def say(self, kind, **fields):
        """Um comando de conversa aceito, num tick: devolve os eventos de missão dele."""
        reply = self.step(act(0, kind, **fields), ticks=1)
        check(not reply["rejected"], f"{kind} {fields} refused: {reply['rejected']}")
        return [e for e in reply["events"] if e["type"] in LORE]

    def near(self, npc):
        """Anda até o NPC pelo lado do herói, sem entrar na caixa que ele ocupa."""
        spec = NPCS[npc]
        hero = self.hero()
        dx, dy = hero["x"] - spec["x"], hero["y"] - spec["y"]
        length = max(1, (dx * dx + dy * dy) ** 0.5)
        self.go((spec["x"] / M + 1.6 * dx / length, spec["y"] / M + 1.6 * dy / length))
        check(self.lore()["markers"][npc]["near"], f"not near {npc}: {self.distance(spec['x'] / M, spec['y'] / M):.2f} m")

    def talk(self, npc, *options):
        events = self.say("talk", npc=npc)
        for option in options:
            offered = [o["id"] for o in self.lore()["talk"]["options"]]
            check(option in offered, f"{option} not offered by {npc}: {offered}")
            events += self.say("choose", option=option)
        return events


def journey(dotnet):
    """A primeira missão inteira, a segunda aceita e adiantada, a recusa do que a regra não deixa."""
    session, marks = Session(dotnet, SCENARIO), {}
    lore = session.lore()
    check(sorted(n["id"] for n in lore["npcs"]) == sorted(NPCS) and lore["talk"] is None, f"npcs: {lore['npcs']}")
    check(lore["markers"]["ilda"]["marker"] == "available" and lore["markers"]["bento"]["marker"] == "", f"markers: {lore['markers']}")
    check([q["id"] for q in lore["quests"]] == ["first-steps"], "only the first quest is offered at the start")

    check(session.refused(act(0, "talk", npc="bento")) == ["OUT_OF_RANGE"], "talking from afar")
    check(session.refused(act(0, "choose", option="bye")) == ["NO_CONVERSATION"], "choosing without talking")
    for uid, slot in (("hero:1", "weapon"), ("hero:2", "armor")):
        session.gear("equip", uid=uid, slot=slot)

    session.near("ilda")
    accepted = session.talk("ilda", "ask-first", "accept-first", "ok")
    check([e["type"] for e in accepted if e["type"] == "questaccepted"] == ["questaccepted"], f"accept: {accepted}")
    check(session.lore()["talk"] is None and session.quest("first-steps")["status"] == "active", "the first quest is not active")
    check(session.refused(act(0, "claim", quest="first-steps")) == ["NO_PENDING_REWARD"], "claiming an active quest")
    marks["accepted"] = session.tick

    gold, experience, owned = int(session.hero()["gold"]), int(session.hero()["experience"]), session.owned()
    session.near("bento")
    check(session.quest("first-steps")["status"] == "active", "walking past the scout is not talking to him")
    reported = session.say("talk", npc="bento")
    check(session.quest("first-steps")["status"] == "ready", "talking to the scout must complete the interaction")
    reported += session.say("choose", option="report")
    reward = QUESTS["first-steps"]["reward"]
    paid = [e for e in reported if e["type"] == "questrewarded"]
    check(len(paid) == 1 and int(session.hero()["gold"]) == gold + reward["gold"]
          and int(session.hero()["experience"]) == experience + reward["experience"]
          and session.owned()["tonic"] == owned["tonic"] + reward["items"][0]["quantity"], f"first reward: {reported}")
    check(session.quest("first-steps")["status"] == "done", "the first quest is not done")
    session.say("choose", option="accept-slimes")
    session.say("choose", option="ok")
    check(session.refused(act(0, "choose", option="report")) == ["NO_CONVERSATION"], "the talk did not close")
    session.say("talk", npc="bento")
    check(session.refused(act(0, "choose", option="report")) == ["CONDITION_NOT_MET"], "a second report")
    session.say("leave")
    check(int(session.hero()["gold"]) == gold + reward["gold"], "a repeated reward")
    marks["slimes"] = session.tick

    session.order("sword", "slime-a")
    check(session.until(lambda: not session.entity("slime-a")["alive"], 1800), "slime-a survived")
    progress = session.quest("slime-trouble")["objectives"][0]
    check(progress["current"] == 1 and progress["count"] == 2, f"defeat progress: {progress}")
    session.say("abandon", quest="slime-trouble")
    check(session.quest("slime-trouble")["status"] == "available", "abandoned but still active")
    marks["abandoned"] = session.tick
    session.close()
    print(f"quests journey: {session.tick} ticks, first quest delivered once, second accepted, advanced and abandoned")
    return session, marks


def determinism(dotnet, out, session):
    results, outcome = [], None
    for size in (1, 8, 8):
        outcome = behaviour.run_host(dotnet, [*flat.advances(session.script, session.tick, size), RESULT], SCENARIO)[-1]
        results.append(base.without_seq(outcome))
    check(results[0] == results[1] == results[2], "batches or processes diverged")
    document = flat.replay(dotnet, outcome, out, "quests-run", SCENARIO)
    (out / "quests-result.json").write_bytes(document)
    played = json.loads((out / "quests-run-scenario.json").read_text(encoding="utf-8"))
    problems = contracts.check_field(played, json.loads(document))
    check(not problems, f"the independent replay disagrees: {problems[:1]}")


def saves(dotnet, out, session, marks):
    """Salvar com a missão aceita, recompensada ou abandonada: carregar dá o mesmo que seguir."""
    for stale in out.glob("quests-saves.db*"):
        stale.unlink()
    db = out / "quests-saves.db"
    for label, mark in marks.items():
        head = flat.advances(session.script, mark, 1)
        tail = flat.advances(session.script, min(session.tick, mark + 120), 1, start=mark)
        whole = decoded(behaviour.run_host(dotnet, [*head, {"op": "save", "slot": label}, *tail, STATE], SCENARIO, db))
        check(whole[len(head)]["save"]["slot"] == label, f"{label}: no save: {whole[len(head)]}")
        resumed = decoded(behaviour.run_host(dotnet, [{"op": "load", "slot": label}, *tail, STATE], SCENARIO, db))
        check(resumed[0]["state"]["tick"] == mark and resumed[-1]["state"] == whole[-1]["state"], f"{label}: the resumed run diverged")


def migration(dotnet, out):
    """Um save do mundo persistente só entra por pedido explícito, com backup, com tudo igual e o diário vazio."""
    for stale in out.glob("quests-migration.db*"):
        stale.unlink()
    db = out / "quests-migration.db"
    world.use(OLD, world.VALIDATOR)
    old = world.Session(dotnet, OLD)
    for uid, slot in (("hero:1", "weapon"), ("hero:2", "armor")):
        old.gear("equip", uid=uid, slot=slot)
    old.close()
    saved = decoded(behaviour.run_host(dotnet, [*flat.advances(old.script, old.tick, 8), {"op": "save", "slot": "world"}, STATE], OLD, db))[-1]
    world.use(SCENARIO, VALIDATOR)
    before = rows(db)

    replies = decoded(behaviour.run_host(dotnet, [STATE, {"op": "load", "slot": "world"}], SCENARIO, db))
    check(replies[1]["error"]["code"] == "SAVE_NEEDS_MIGRATION" and rows(db) == before, f"an old save was touched: {replies[1]}")
    moved = decoded(behaviour.run_host(dotnet, [{"op": "migrate", "from": "world", "slot": "quests"},
                                                {"op": "migrate", "from": "world", "slot": "quests"}], SCENARIO, db))
    check(moved[0].get("save") == {"slot": "quests", "revision": 1, "migratedFrom": "world"}, f"migration {moved[0].get('error')}")
    check(moved[1]["error"]["code"] == "SAVE_CONFLICT", "a second migration must not overwrite")
    was, now = saved["state"], moved[0]["state"]
    for key in ("drops", "dropped", "ground"):
        check(was[key] == now[key], f"{key} changed")
    for a, b in zip(was["entities"], now["entities"]):
        bag = [{k: v for k, v in (e["inventory"] or {}).items() if k != "readyAt"} for e in (a, b)]  # o tempo recomeça em 0
        check((a["gold"], a["experience"], bag[0]) == (b["gold"], b["experience"], bag[1]), f"{a['id']} changed")
    check([q["id"] for q in now["lore"]["quests"]] == ["first-steps"] and now["lore"]["quests"][0]["status"] == "available"
          and now["lore"]["talk"] is None, "the journal must start empty")
    check([r for r in rows(db) if r[0] == "world"] == [r for r in before if r[0] == "world"]
          and len(list(out.glob("quests-migration.db.pre-quests*.bak"))) == 1, "original or backup")
    print("quests migration: world save moved with backup, journal empty")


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
    print("quests: all checks passed")


if __name__ == "__main__":
    main()
