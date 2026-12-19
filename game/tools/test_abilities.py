"""Habilidades no Vale, de ponta a ponta, com processos reais (LOTE-047-B).

Uso: python -I -B tools/test_abilities.py <dotnet> <pasta-de-saída>
Deixa em <pasta-de-saída> abilities-result.json, abilities-saves.db e abilities-migration.db para o validador independente.
Reaproveita a sessão, a carga e os utilitários de test_combat.py. Só dados sintéticos e tempo simulado.
"""
import json
import random
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_combat as combat  # noqa: E402  (ajusta test_behaviour; o que segue o ajusta de novo)
import test_behaviour as behaviour  # noqa: E402
import test_client as base  # noqa: E402
import test_spatial as flat  # noqa: E402
import validate_contracts as contracts  # noqa: E402
from test_client import STATE, check, decoded, rows  # noqa: E402

PLAIN = combat.SCENARIO  # o 0.6.0 do LOTE-047-A
SCENARIO = base.GAME / "client" / "region-abilities-scenario.json"
behaviour.SCENARIO = SCENARIO
behaviour.VALIDATOR = contracts.validator("client-response-0.7.schema.json", ("scenario-0.7.schema.json",))
RESULT, act, M = behaviour.RESULT, behaviour.act, behaviour.M
CATALOG = {a["id"]: a for a in json.loads(SCENARIO.read_text(encoding="utf-8"))["abilities"]["entries"]}


class Session(combat.Session):
    def __init__(self, dotnet):
        super().__init__(dotnet, SCENARIO)

    def hero(self):
        return self.entity("hero")

    def steps(self, ability, stage, since=0):
        return [e for e in self.by("invoked", "hero") if e["ability"] == ability and e["stage"] == stage and int(e["tick"]) > since]

    def use(self, ability, target=None):
        """Espera a recarga, pede e espera o impacto, conferindo custo e recarga. Devolve os eventos desde o pedido."""
        self.until(lambda: self.hero()["fighter"]["stage"] == "none" and not self.waiting(ability))
        since, seen = self.tick, len(self.events)
        wanted = [] if target is None else [act(0, "target", target=target)]
        energy = int(self.hero()["energy"])
        reply = self.step(*wanted, act(0, "ability", ability=ability), ticks=1)
        check(not reply["rejected"], f"{ability} refused: {reply['rejected']}")
        check(self.until(lambda: self.steps(ability, "impact", since), 600), f"{ability} never landed: {self.hero()['fighter']}")
        events = self.events[seen:]
        paid = [e for e in events if e["type"] == "spent"]
        cost = int(CATALOG[ability]["cost"])
        refilled = any(e["type"] == "leveledup" for e in events)  # subir de nível recarrega a energia, como sempre
        check([int(e["amount"]) for e in paid] == [cost] and (refilled or energy - int(self.hero()["energy"]) == cost), f"{ability}: cost {paid}")
        check(self.waiting(ability) == CATALOG[ability]["cooldown"] - 1, f"{ability}: cooldown {self.waiting(ability)}")
        return events

    def waiting(self, ability):
        return next((int(c["until"]) - self.tick for c in self.hero()["fighter"]["cooldowns"] if c["ability"] == ability), 0)


def hits(events, skill):
    return [(e["target"], int(e["amount"])) for e in events if e["type"] == "damaged" and e["skill"] == skill]


def journey(dotnet):
    session, marks = Session(dotnet), {}
    check([a["id"] for a in session.state["abilities"]] == list(CATALOG) and len(CATALOG) == 7, "catalogue in the state")
    check(session.hero()["abilities"] == list(CATALOG) and all(e["abilities"] == [] for e in session.state["entities"] if e["kind"] == "creature"), "learned")
    for command, code in ((act(0, "ability", ability="power-strike"), "NO_TARGET"), (act(0, "ability", ability="lasting-wound"), "LEVEL_TOO_LOW"),
                          (act(0, "ability", ability="kick"), "ABILITY_NOT_KNOWN")):
        check(session.refused(command) == [code], code)
    check(session.refused(act(0, "target", target="slime-b"), act(0, "ability", ability="energy-burst")) == ["OUT_OF_RANGE"], "from the other side")
    unknown = session.ask({"op": "advance", "from": session.tick, "ticks": 1, "commands": [act(0, "ability")]})
    check(not unknown["ok"], "a command without the ability was accepted")

    # Instantânea: no mesmo tick; os dois modificadores e o prazo exato.
    session.use("fortify")
    strong = session.hero()
    check([(e["ability"], e["index"], e["stacks"]) for e in strong["effects"]] == [("fortify", 0, 1), ("fortify", 1, 1)], "buff")
    ends = session.tick - 1 + CATALOG["fortify"]["effects"][0]["duration"]
    check([int(e["until"]) for e in strong["effects"]] == [ends, ends], "buff deadline")
    marks["buff"] = session.tick
    check(session.refused(act(0, "ability", ability="fortify")) == ["ON_COOLDOWN"], "cooldown")
    session.until(lambda: session.tick > ends)
    check(session.hero()["effects"] == [] and [int(e["tick"]) for e in session.by("faded", "hero")] == [ends + 1, ends + 1], "buff expiry")

    # De longe: aproxima, conjura, e é interrompida pelo movimento e por X sem custo nem recarga.
    session.go((12.5, 40.2), (17, 39.2))
    full, energy = session.entity("slime-a")["health"], session.hero()["energy"]
    for number, (cut, reason) in enumerate(((act(0, "steer", heading=128), "moved"), (act(0, "cancel"), "cancelled"))):
        session.step(act(0, "target", target="slime-a"), act(0, "ability", ability="energy-burst"), ticks=1)
        check(session.until(lambda: session.hero()["fighter"]["stage"] == "windup"), "never cast")
        for _ in range(10):
            session.step(ticks=1)
        if number == 0:
            marks["casting"] = session.tick
        session.step(cut, ticks=1)
        session.step(act(0, "stop"), ticks=1)
        check(session.steps("energy-burst", "cancelled")[-1]["reason"] == reason, reason)
    for _ in range(50):
        session.step(ticks=1)
    waiting = [c for c in session.hero()["fighter"]["cooldowns"] if c["ability"] == "energy-burst"]
    check((session.entity("slime-a")["health"], session.hero()["energy"], waiting) == (full, energy, []), "a cut cast cost something")

    # As ofensivas, uma a uma, e combinadas com o golpe básico.
    check(len(hits(session.use("energy-burst", "slime-a"), "energy-burst")) == 1, "burst")
    marks["cooldown"] = session.tick
    session.use("weaken")
    check(session.entity("slime-a")["effects"][0]["stacks"] == 1, "debuff")
    check(len(hits(session.use("power-strike"), "power-strike")) == 1, "strike")
    session.use("weaken")
    check(session.entity("slime-a")["effects"][0]["stacks"] == 2, "stacks")
    session.order("sword")
    check(session.until(lambda: not session.entity("slime-a")["alive"], 1800), "the slime survived")
    marks["defeated"] = session.tick
    check(session.entity("slime-a")["effects"] == [] and session.hero()["level"] == "2" and len(session.by("gained", "hero")) == 1, "defeat and reward")

    # Nível 2: dano periódico, acumulado no reativo, que revida; e a cura, sem passar do máximo.
    session.go((30, 41), (38, 42))
    session.use("lasting-wound", "slime-b")
    check(session.until(lambda: session.entity("slime-b")["fighter"]["stage"] == "windup", 300), "the wound provoked nobody")
    session.use("lasting-wound")
    check(session.entity("slime-b")["effects"][0]["stacks"] == 2, "wound stacks")
    marks["wound"] = session.tick
    check(hits(session.use("shock-wave"), "shock-wave")[0][0] == "slime-b", "wave")
    session.order("sword")
    session.use("fortify")
    check(session.hero()["fighter"]["order"]["attack"] == "sword", "the order does not go on after an ability")
    check(session.until(lambda: int(session.hero()["health"]) < int(session.hero()["maxHealth"]), 300), "the reactive creature never landed")
    session.step(act(0, "cancel"), ticks=1)
    session.use("recovery")
    check(int(session.hero()["health"]) <= int(session.hero()["maxHealth"]) and int(session.by("healed", "hero")[-1]["amount"]) > 0, "heal")
    pulses = [e for e in session.events if e["type"] == "damaged" and e["skill"] == "lasting-wound"]
    check(len(pulses) >= 4 and int(pulses[-1]["amount"]) > int(pulses[0]["amount"]), "pulses")
    check(session.hero()["alive"], "the hero fell")
    session.process.stdin.close()
    session.process.wait(timeout=30)
    used = {a: len(session.steps(a, "impact")) for a in CATALOG}
    check(all(used.values()), f"unused: {used}")
    check(len(session.by("spent", "hero")) == sum(used.values()), "a cost without an impact")
    print(f"abilities journey: {session.tick} ticks, impacts {json.dumps(used)}, energy left {session.hero()['energy']}")
    return session, marks


def determinism(dotnet, out, session):
    """O roteiro gravado, em lotes de 1 e de 8 ticks e em dois processos, dá o mesmo; o Headless reproduz."""
    results, outcome = [], None
    for size in (1, 8, 8):
        outcome = behaviour.run_host(dotnet, [*flat.advances(session.script, session.tick, size), RESULT], SCENARIO)[-1]
        results.append(base.without_seq(outcome))
    check(results[0] == results[1] == results[2], "the batch size or the process changed the simulation")
    check(results[0]["result"]["version"] == "0.7.0", "result version")
    (out / "abilities-result.json").write_bytes(flat.replay(dotnet, outcome, out, "abilities-session", SCENARIO))


def saves(dotnet, out, session, marks):
    """Salvar com buff, conjurando, em recarga, na derrota e com ferida aberta; carregar dá o mesmo que seguir."""
    for stale in out.glob("abilities-saves.db*"):
        stale.unlink()
    db = out / "abilities-saves.db"
    for label, mark in marks.items():
        head = flat.advances(session.script, mark, 1)
        tail = flat.advances(session.script, min(session.tick, mark + 300), 1, start=mark)
        whole = decoded(behaviour.run_host(dotnet, [*head, {"op": "save", "slot": label}, *tail, STATE], SCENARIO, db))
        check(whole[len(head)]["save"]["slot"] == label, f"{label}: no save: {whole[len(head)]}")
        resumed = decoded(behaviour.run_host(dotnet, [{"op": "load", "slot": label}, *tail, STATE], SCENARIO, db))
        check(resumed[0]["state"]["tick"] == mark, f"{label}: loading moved the clock")
        check(resumed[-1]["state"] == whole[-1]["state"], f"{label}: the resumed run diverged")
        events = [[e for r in replies for e in r["events"]] for replies in (whole[len(head) + 1:-1], resumed[1:-1])]
        check(events[0] == events[1], f"{label}: costs, damage, healing or XP changed after loading")


def migration(dotnet, out):
    """Um save 0.5.0 do Vale (LOTE-047-A) recomeça no tick 0; só entra pelo pedido explícito, com backup e sem tocar no original."""
    for stale in out.glob("abilities-migration.db*"):
        stale.unlink()
    db = out / "abilities-migration.db"
    script = {0: [act(0, "steer", heading=200)], 30: [act(0, "stop")]}
    done = subprocess.run([dotnet, str(base.HOST), str(PLAIN), str(db)],
                          input=base.encode([*flat.advances(script, 40, 8), {"op": "save", "slot": "combat"}, STATE]),
                          capture_output=True, timeout=600, env=base.environment())
    check(done.returncode == 0, f"host exit {done.returncode}")
    old, before = decoded(done.stdout.splitlines()), rows(db)
    replies = decoded(behaviour.run_host(dotnet, [STATE, {"op": "load", "slot": "combat"}, {"op": "save", "slot": "combat", "replace": True}, STATE], SCENARIO, db))
    check(replies[1]["error"]["code"] == "SAVE_NEEDS_MIGRATION" and replies[2]["error"]["code"] == "SAVE_INCOMPATIBLE"
          and replies[-1]["state"] == replies[0]["state"] and rows(db) == before, f"an old save was touched: {[r.get('error') for r in replies]}")
    moved = decoded(behaviour.run_host(dotnet, [{"op": "migrate", "from": "combat", "slot": "abilities"}, {"op": "migrate", "from": "combat", "slot": "abilities"},
                                                {"op": "advance", "from": 0, "ticks": 8, "commands": [act(0, "ability", ability="fortify")]},
                                                {"op": "save", "slot": "abilities"}], SCENARIO, db))
    check(moved[0].get("save") == {"slot": "abilities", "revision": 1, "migratedFrom": "combat"}, f"migration {moved[0].get('error')}")
    check(moved[1]["error"]["code"] == "SAVE_CONFLICT" and moved[2]["rejected"] == [] and moved[3]["save"]["revision"] == 2, "refusals")
    fresh = ("fighter", "abilities", "effects", "mind", "readyAt")
    was, now = ({e["id"]: {k: v for k, v in e.items() if k not in fresh} for e in reply["state"]["entities"]} for reply in (old[-1], moved[0]))
    check(was == now and moved[0]["state"]["tick"] == 0, "the migration changed something")
    check([r for r in rows(db) if r[0] == "combat"] == before and len(list(out.glob("abilities-migration.db.pre-abilities*.bak"))) == 1,
          "original or backup")


def chance(dotnet, out, seeds=range(8), ticks=1500):
    """Comandos aleatórios (todos os tipos, todas as habilidades, criaturas frágeis e fortes): o Core e o replay independente
    de validate_abilities dão o mesmo estado e a mesma lista de eventos."""
    plain = json.loads((base.GAME / "fixtures" / "valid" / "abilities-fight.json").read_text(encoding="utf-8"))
    kinds = {"ability": 14, "target": 4, "attack": 4, "steer": 2, "target-nearest": 2, "cast": 2, "stop": 1, "jump": 1, "cancel": 1,
             "equip": 1, "unequip": 1, "use": 1}
    seen = {}
    for seed in seeds:
        dice = random.Random(seed)
        document = {**json.loads(json.dumps(plain)), "seed": seed, "commands": [], "ticks": 0}
        if seed % 2:
            for e in document["entities"]:
                if e["kind"] == "creature":
                    e["attributes"].update(vitality=dice.choice((1, 2, 10)), strength=dice.choice((5, 60, 300)))
                    e["behavior"]["respawn"] = dice.choice((1, 30, 90))
            document["entities"][0]["attributes"]["vitality"] = dice.choice((5, 60))
        path = out / "abilities-chance.json"
        path.write_text(json.dumps(document), encoding="utf-8")
        choices = {"ability": ("ability", [a["id"] for a in document["abilities"]["entries"]]), "attack": ("attack", [a["id"] for a in document["attacks"]]),
                   "target": ("target", [e["id"] for e in document["entities"] if e["kind"] == "creature"]), "steer": ("heading", range(256)),
                   "cast": ("skill", [k["id"] for k in document["skills"]]), "equip": ("item", [i["id"] for i in document["items"]]),
                   "use": ("item", [i["id"] for i in document["items"]]), "unequip": ("slot", ["weapon", "armor", "accessory"])}
        script = {}
        for tick in range(ticks):
            for _ in range(dice.choice((0, 0, 0, 0, 0, 0, 0, 0, 1, 2))):
                kind = dice.choices(list(kinds), list(kinds.values()))[0]
                field = {choices[kind][0]: dice.choice(choices[kind][1])} if kind in choices else {}
                script.setdefault(tick, []).append(act(0, kind, entity=dice.choice(("hero", "friend")), **field))
        outcome = behaviour.run_host(dotnet, [*flat.advances(script, ticks, 8), RESULT], path)[-1]
        result = json.loads(flat.replay(dotnet, outcome, out, "abilities-chance-run", path))
        played = json.loads((out / "abilities-chance-run-scenario.json").read_text(encoding="utf-8"))
        problems = contracts.check_field(played, result)
        check(not problems, f"seed {seed}: {problems[:1]}")
        for e in result["events"]:
            seen[e["type"]] = seen.get(e["type"], 0) + 1
    check(all(seen.get(kind) for kind in ("ability", "affected", "faded", "damaged", "healed", "defeated", "respawned", "swung")), f"dull dice: {seen}")
    print(f"abilities chance: {len(seeds)} sessions of {ticks} ticks, {json.dumps(seen)}")


def main():
    dotnet, out = sys.argv[1], Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    session, marks = journey(dotnet)
    determinism(dotnet, out, session)
    saves(dotnet, out, session, marks)
    migration(dotnet, out)
    chance(dotnet, out)
    behaviour.load(dotnet, out)
    print(f"abilities: {base.checks} checks passed")


if __name__ == "__main__":
    main()
