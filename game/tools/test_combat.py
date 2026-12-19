"""Ciclo de ataque no Vale, de ponta a ponta, com processos reais (LOTE-047-A).

Uso: python -I -B tools/test_combat.py <dotnet> <pasta-de-saída>
Deixa em <pasta-de-saída> combat-result.json, combat-saves.db e combat-migration.db para o validador independente.
Reaproveita a sessão, a carga e os utilitários de test_behaviour.py. Só dados sintéticos e tempo simulado.
"""
import json
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_behaviour as behaviour  # noqa: E402
import test_client as base  # noqa: E402
import test_spatial as flat  # noqa: E402
import validate_contracts as contracts  # noqa: E402
from test_client import STATE, check, decoded, rows  # noqa: E402

PLAIN = behaviour.SCENARIO  # o 0.5.0 do LOTE-046-C
SCENARIO = base.GAME / "client" / "region-combat-scenario.json"
behaviour.SCENARIO = SCENARIO
behaviour.VALIDATOR = contracts.validator("client-response-0.6.schema.json", ("scenario-0.6.schema.json",))
RESULT, act, M = behaviour.RESULT, behaviour.act, behaviour.M
PROFILES = {a["id"]: a for a in json.loads(SCENARIO.read_text(encoding="utf-8"))["attacks"]}


class Session(behaviour.Session):
    def __init__(self, dotnet, scenario=SCENARIO):
        super().__init__(dotnet, scenario)

    def swings(self, name, stage=None, since=0):
        return [e for e in self.by("swung", name) if int(e["tick"]) > since and stage in (None, e["stage"])]

    def order(self, attack, target=None):
        wanted = [] if target is None else [act(0, "target", target=target)]
        reply = self.step(*wanted, act(0, "attack", attack=attack), ticks=1)
        check(not reply["rejected"], f"{attack} on {target} refused: {reply['rejected']}")

    def until(self, condition, limit=900):
        """Um tick por vez, até a condição valer."""
        for _ in range(limit):
            if condition():
                return True
            self.step(ticks=1)
        return condition()

    def refused(self, *commands):
        return [r["code"] for r in self.step(*commands, ticks=1)["rejected"]]


def phases(session):
    """Todo dano básico cai no tick de um impacto, um para um; todo impacto vem windup ticks depois da preparação."""
    hits = [(int(e["tick"]), e["entity"], e["target"]) for e in session.events if e["type"] == "damaged" and e["skill"] is None]
    impacts = [(int(e["tick"]), e["entity"], e["target"]) for e in session.events if e["type"] == "swung" and e["stage"] == "impact"]
    check(hits == impacts and len(set(hits)) == len(hits), "damage and impacts differ")
    pending = {}
    for e in session.events:
        if e["type"] != "swung":
            continue
        if e["stage"] == "windup":
            check(e["entity"] not in pending, "two attacks at once")
            pending[e["entity"]] = e
        else:
            begun = pending.pop(e["entity"])
            check((begun["target"], begun["attack"]) == (e["target"], e["attack"]), "the attack changed while pending")
            if e["stage"] != "cancelled":
                check(int(e["tick"]) - int(begun["tick"]) == PROFILES[e["attack"]]["windup"], f"impact off its tick: {begun} {e}")


def journey(dotnet):
    session, marks = Session(dotnet), {}
    unknown = session.ask({"op": "advance", "from": 0, "ticks": 1, "commands": [act(0, "attack")]})
    check(not unknown["ok"], "an attack without a profile was accepted")
    check(session.refused(act(0, "attack", attack="sword")) != [], "attack without a target")
    check(session.refused(act(0, "attack", attack="kick")) == ["ATTACK_NOT_KNOWN"], "unknown attack")
    check(session.refused(act(0, "target", target="slime-a"), act(0, "attack", attack="slam")) == ["ATTACK_NOT_KNOWN"], "attack of another")
    check(session.refused(act(0, "target", target="slime-b"), act(0, "attack", attack="sword")) == ["OUT_OF_RANGE"], "an order from the other side of the valley")
    check(not session.by("swung", "hero"), "the hero attacked alone")

    # Aproximação automática: de longe, uma ordem só; e ela não começa nada depois de cancelada.
    session.go((12.5, 40.2), (17, 39.2), (23, 37.5))
    full = session.entity("slime-a")["health"]
    start = (session.entity("hero")["x"], session.entity("hero")["y"])
    session.order("sword", "slime-a")
    for _ in range(20):
        session.step(ticks=1)
    marks["approach"] = session.tick
    check((session.entity("hero")["x"], session.entity("hero")["y"]) != start and session.entity("hero")["moving"], "no approach")
    session.step(act(0, "cancel"), ticks=1)
    stopped = (session.entity("hero")["x"], session.entity("hero")["y"])
    for _ in range(40):
        session.step(ticks=1)
    check((session.entity("hero")["x"], session.entity("hero")["y"]) == stopped and not session.by("swung", "hero"), "the cancel did not hold")

    # Preparação, cancelada pelo movimento manual: sem dano.
    session.order("sword")
    check(session.until(lambda: session.entity("hero")["fighter"]["stage"] == "windup"), "never in range")
    marks["windup"] = session.tick
    session.step(act(0, "steer", heading=128), ticks=1)
    session.step(act(0, "stop"), ticks=1)
    for _ in range(30):
        session.step(ticks=1)
    check(session.swings("hero")[-1]["reason"] == "moved" and session.entity("slime-a")["health"] == full, "a cancelled attack hurt")

    # À distância: golpeia de longe, sem andar.
    session.go((23, 37.5))
    session.approach("slime-a", 7.0)
    session.until(lambda: session.tick >= session.entity("hero")["readyAt"])
    since = session.tick
    session.order("shot")
    place = (session.entity("hero")["x"], session.entity("hero")["y"])
    check(session.until(lambda: session.swings("hero", "impact", since), 60), "the shot never landed")
    hero, slime = session.entity("hero"), session.entity("slime-a")
    gap = ((hero["x"] - slime["x"]) ** 2 + (hero["y"] - slime["y"]) ** 2) ** 0.5
    check(place == (hero["x"], hero["y"]) and gap > 3 * M and slime["health"] != full, f"shot from {gap}")
    marks["recovery"] = session.tick
    session.step(act(0, "cancel"), ticks=1)

    # Uma ordem só até a derrota; uma recompensa; a ordem acaba e o ressurgido não herda o ataque.
    session.until(lambda: session.entity("hero")["fighter"]["stage"] == "none")
    session.order("sword")
    check(session.until(lambda: not session.entity("slime-a")["alive"], 1800), "the slime survived")
    marks["defeated"] = session.tick
    check(session.by("disengaged", "hero")[-1]["reason"] == "defeated" and session.entity("hero")["fighter"]["order"] is None, "order after the defeat")
    check(len(session.by("gained", "hero")) == 1, "reward")
    strikes = len(session.swings("hero", "windup"))
    session.go((23, 37.5))  # a origem precisa estar livre para ele ressurgir (LOTE-046-C)
    check(session.until(lambda: session.entity("slime-a")["alive"], 1200), "no respawn")
    for _ in range(90):
        session.step(ticks=1)
    again = session.entity("slime-a")
    check(again["health"] == again["maxHealth"] and again["fighter"]["life"] == 1 and len(session.by("gained", "hero")) == 1
          and len(session.swings("hero", "windup")) == strikes, "the respawned creature was hit by an old order")

    # Trocas com o reativo: os dois golpeiam ao mesmo tempo, cada um no seu ciclo.
    session.go((30, 41), (38, 42))
    session.order("sword", "slime-b")
    check(session.until(lambda: len(session.swings("slime-b", "impact")) >= 3 or not session.entity("hero")["alive"], 900), "the reactive creature never landed")
    marks["exchange"] = session.tick
    check(session.entity("hero")["alive"], "the hero fell")
    session.step(act(0, "cancel"), ticks=1)
    phases(session)
    session.process.stdin.close()
    session.process.wait(timeout=30)
    stages = {}
    for e in session.events:
        if e["type"] == "swung":
            stages[e["stage"]] = stages.get(e["stage"], 0) + 1
    print(f"combat journey: {session.tick} ticks, stages {json.dumps(stages)}, shot from {gap / M:.2f} m")
    return session, marks


def determinism(dotnet, out, session):
    """O roteiro gravado, em lotes de 1 e de 8 ticks e em dois processos, dá o mesmo; o Headless reproduz."""
    results, outcome = [], None
    for size in (1, 8, 8):
        outcome = behaviour.run_host(dotnet, [*flat.advances(session.script, session.tick, size), RESULT], SCENARIO)[-1]
        results.append(base.without_seq(outcome))
    check(results[0] == results[1] == results[2], "the batch size or the process changed the simulation")
    check(results[0]["result"]["version"] == "0.6.0", "result version")
    (out / "combat-result.json").write_bytes(flat.replay(dotnet, outcome, out, "combat-session", SCENARIO))


def saves(dotnet, out, session, marks):
    """Salvar na aproximação, na preparação, na recuperação, na derrota e na troca de golpes; carregar dá o mesmo que seguir."""
    for stale in out.glob("combat-saves.db*"):
        stale.unlink()
    db = out / "combat-saves.db"
    for label, mark in marks.items():
        head = flat.advances(session.script, mark, 1)
        tail = flat.advances(session.script, min(session.tick, mark + 300), 1, start=mark)
        whole = decoded(behaviour.run_host(dotnet, [*head, {"op": "save", "slot": label}, *tail, STATE], SCENARIO, db))
        check(whole[len(head)]["save"]["slot"] == label, f"{label}: no save: {whole[len(head)]}")
        resumed = decoded(behaviour.run_host(dotnet, [{"op": "load", "slot": label}, *tail, STATE], SCENARIO, db))
        check(resumed[0]["state"]["tick"] == mark, f"{label}: loading moved the clock")
        check(resumed[-1]["state"] == whole[-1]["state"], f"{label}: the resumed run diverged")
        events = [[e for r in replies for e in r["events"]] for replies in (whole[len(head) + 1:-1], resumed[1:-1])]
        check(events[0] == events[1], f"{label}: damage, XP or stages changed after loading")


def migration(dotnet, out):
    """Um save 0.4.0 do Vale (LOTE-046-C) recomeça no tick 0, com os prazos ajustados; só entra pelo pedido explícito, com backup e sem tocar no original."""
    for stale in out.glob("combat-migration.db*"):
        stale.unlink()
    db = out / "combat-migration.db"
    script = {0: [act(0, "steer", heading=200)], 30: [act(0, "stop")]}
    done = subprocess.run([dotnet, str(base.HOST), str(PLAIN), str(db)],
                          input=base.encode([*flat.advances(script, 40, 8), {"op": "save", "slot": "valley"}, STATE]),
                          capture_output=True, timeout=600, env=base.environment())
    check(done.returncode == 0, f"host exit {done.returncode}")
    old, before = decoded(done.stdout.splitlines()), rows(db)
    replies = decoded(behaviour.run_host(dotnet, [STATE, {"op": "load", "slot": "valley"}, {"op": "save", "slot": "valley", "replace": True}, STATE], SCENARIO, db))
    check(replies[1]["error"]["code"] == "SAVE_NEEDS_MIGRATION" and replies[2]["error"]["code"] == "SAVE_INCOMPATIBLE"
          and replies[-1]["state"] == replies[0]["state"] and rows(db) == before, f"an old save was touched: {[r.get('error') for r in replies]}")
    moved = decoded(behaviour.run_host(dotnet, [{"op": "migrate", "from": "valley", "slot": "combat"}, {"op": "migrate", "from": "valley", "slot": "combat"},
                                                {"op": "advance", "from": 0, "ticks": 8, "commands": []}, {"op": "save", "slot": "combat"}], SCENARIO, db))
    check(moved[0].get("save") == {"slot": "combat", "revision": 1, "migratedFrom": "valley"}, f"migration {moved[0].get('error')}")
    check(moved[1]["error"]["code"] == "SAVE_CONFLICT" and moved[3]["save"]["revision"] == 2, "refusals")
    was, now = ({e["id"]: {k: v for k, v in e.items() if k not in ("fighter", "attacks", "mind", "readyAt")} for e in reply["state"]["entities"]} for reply in (old[-1], moved[0]))
    check(was == now and moved[0]["state"]["tick"] == 0, "the migration changed something")
    check([r for r in rows(db) if r[0] == "valley"] == before and len(list(out.glob("combat-migration.db.pre-combat*.bak"))) == 1,
          "original or backup")


def main():
    dotnet, out = sys.argv[1], Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    session, marks = journey(dotnet)
    determinism(dotnet, out, session)
    saves(dotnet, out, session, marks)
    migration(dotnet, out)
    behaviour.load(dotnet, out)
    print(f"combat: {base.checks} checks passed")


if __name__ == "__main__":
    main()
