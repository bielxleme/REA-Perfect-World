"""Ciclo de ataque (LOTE-047-A), reescrito a partir da especificação, sem usar o código C#.

Estende o replay do comportamento: refaz preparação, impacto, recuperação, ordens, aproximação e cancelamento tick a tick
e compara todas as fases gravadas. Como em validate_behaviour, só o valor do dano e quem caiu vêm dos eventos.
Parâmetros EXPERIMENTAIS.
"""
import validate_contracts as contracts
from validate_behaviour import ARRIVE, RATE, RETURN_LIMIT, STALL_DISTANCE, STALLS, THINK, Autonomy, far, line_of_sight, squared, toward  # noqa: F401

PURSUIT, SLACK = 30 * contracts.UNIT, contracts.UNIT // 2


def fresh_fighter(life=0, order=None):
    return {"life": life, "stage": "none", "attack": None, "target": None, "targetLife": 0, "until": 0, "order": order}


class Fighting(Autonomy):
    """Fases e ordens de todas as entidades, sobre os mesmos corpos e o mesmo gerador do comportamento."""

    def __init__(self, scenario, bodies, alive, random, minds=None, targets=None, fighters=None):
        super().__init__(scenario, bodies, alive, random, minds, targets)
        self.profiles = {a["id"]: a for a in scenario["attacks"]}
        self.armed = {e["id"]: e["attacks"] for e in scenario["entities"]}
        self.fighters = {name: self.blank() for name in self.ids} if fighters is None else {
            name: dict(f, order=None if f["order"] is None else dict(f["order"])) for name, f in fighters.items()}
        self.swings, self.struck = [], []

    # Pontos que validate_abilities (LOTE-047-B) troca.

    def blank(self, life=0, order=None, old=None):
        return fresh_fighter(life, order)

    def record(self, *stage):
        self.swings.append(stage)

    def basic_hit(self, tick, name, target):
        self.random.below(1)  # a variação do dano do rea.synthetic.basic tem um só valor
        if self.config[name]:
            self.events.append((tick + 1, "damaged", name, target))
        else:
            self.struck.append((tick + 1, name, target))
        self.after_hit(tick, name, target)

    def swing(self, tick, name, stage, until, reason):
        f = self.fighters[name]
        self.record(tick + 1, "swung", name, f["target"], f["attack"], stage, until, reason)

    def kill(self, tick, by):
        fallen = super().kill(tick, by)
        for name in fallen:
            self.fighters[name] = self.blank(self.fighters[name]["life"])
        return fallen

    def rise(self, tick, name):
        super().rise(tick, name)
        if name in self.alive:
            self.fighters[name] = self.blank(self.fighters[name]["life"] + 1)

    def act(self, tick, index, name):
        if name not in self.alive or self.fighters[name]["stage"] == "none":
            super().act(tick, index, name)

    def strike(self, tick, name):
        self.begin(tick, name, self.armed[name][0], self.targets[name])

    def begin(self, tick, name, attack, target):
        profile, body, prey = self.profiles[attack], self.bodies[name], self.bodies[target]
        self.fighters[name].update(stage="windup", attack=attack, target=target, targetLife=self.fighters[target]["life"],
                                   until=tick + profile["windup"])
        body.update(moving=False, heading=toward(prey["x"] - body["x"], prey["y"] - body["y"]), readyAt=tick + profile["interval"])
        self.swing(tick, name, "windup", tick + profile["windup"], None)

    def can_hit(self, a, b, distance):
        return squared(a, b) <= distance ** 2 and line_of_sight(self.terrain, a, b)

    def miss(self, name, target, life, distance):
        body, prey = self.bodies[name], self.bodies[target]
        return ("respawned" if self.fighters[target]["life"] != life
                else "defeated" if target not in self.alive or self.kind[target] == self.kind[name]
                else "range" if squared(body, prey) > distance ** 2
                else "sight" if not line_of_sight(self.terrain, body, prey) else None)

    def resolve(self, tick):
        for name in self.ids:
            f = self.fighters[name]
            if f["stage"] == "none" or tick < f["until"]:
                continue
            if f["stage"] == "recovery":
                self.fighters[name] = self.blank(f["life"], f["order"], f)
                continue
            if f.get("ability"):
                self.land(tick, name)
                continue
            profile, target = self.profiles[f["attack"]], f["target"]
            miss = self.miss(name, target, f["targetLife"], profile["range"])
            until = tick + profile["recovery"]
            self.swing(tick, name, "miss" if miss else "impact", until, miss)
            f.update(stage="recovery", until=until)
            if miss is None:
                self.basic_hit(tick, name, target)

    # --- ordens do jogador ---

    def order(self, tick, name, attack):
        target, body = self.targets[name], self.bodies[name]
        problems = []
        if (attack not in self.armed[name] or target not in self.alive or self.kind[target] == self.kind[name]
                or squared(body, self.bodies[target]) > PURSUIT ** 2):
            problems.append(f"{name} accepted an invalid order at {tick}")
        life, old = self.fighters[target]["life"], self.fighters[name]["order"]
        if not (old and (old["attack"], old["target"], old["life"]) == (attack, target, life)):
            self.fighters[name]["order"] = {"attack": attack, "target": target, "life": life, "wayX": -1, "wayY": -1,
                                            "lastX": body["x"], "lastY": body["y"], "stalls": 0}
        return problems

    def release(self, tick, name, reason):
        self.record(tick + 1, "disengaged", name, self.fighters[name]["order"]["target"], None, None, None, reason)
        self.fighters[name]["order"] = None
        self.bodies[name]["moving"] = False

    def interrupt(self, tick, name, reason):
        f = self.fighters[name]
        if f["stage"] == "windup":
            self.swing(tick, name, "cancelled", tick, reason)
            self.fighters[name] = self.blank(f["life"], f["order"], f)
        if self.fighters[name]["order"]:
            self.release(tick, name, reason)

    def retarget(self, tick, name, target):
        changed, self.targets[name] = self.targets[name] != target, target
        if changed:
            self.interrupt(tick, name, "retargeted")

    def pursue(self, tick):
        for index, name in enumerate(self.ids):
            if self.fighters[name]["order"]:
                self.follow(tick, index, name)

    def distance(self, order):
        return self.profiles[order["attack"]]["range"]

    def closing_margin(self, order, distance):
        return min(distance // 3, SLACK)

    def approach(self, name, target, prey, accept):
        """O próximo ponto até poder golpear, ou None."""
        return self.route(name, target, prey["x"], prey["y"], accept, 0, RETURN_LIMIT)

    def follow(self, tick, index, name):
        f, body = self.fighters[name], self.bodies[name]
        order, target = f["order"], f["order"]["target"]
        if self.fighters[target]["life"] != order["life"] or target not in self.alive:
            self.release(tick, name, "defeated")
            return
        prey = self.bodies[target]
        if squared(body, prey) > PURSUIT ** 2:
            self.release(tick, name, "unreachable")
            return
        if not body["grounded"]:
            return
        if f["stage"] != "none":
            body["moving"] = False
            return
        distance = self.distance(order)
        limit = max(0, distance - self.closing_margin(order, distance))
        closing = (body["moving"] or prey["moving"]) and order["stalls"] == 0 and squared(body, prey) > limit ** 2
        if not closing and self.can_hit(body, prey, distance):
            if order.get("ability"):  # LOTE-047-B
                self.start(tick, name, target)
                return
            order.update(wayX=-1, wayY=-1, lastX=body["x"], lastY=body["y"], stalls=0)
            body.update(moving=False, heading=toward(prey["x"] - body["x"], prey["y"] - body["y"]))
            if tick >= body["readyAt"]:
                self.begin(tick, name, order["attack"], target)
            return
        think = (tick + index) % THINK == 0
        if think:
            still = body["moving"] and abs(body["x"] - order["lastX"]) + abs(body["y"] - order["lastY"]) < STALL_DISTANCE
            order.update(stalls=order["stalls"] + 1 if still else 0, lastX=body["x"], lastY=body["y"])
            if order["stalls"] >= STALLS:
                self.release(tick, name, "unreachable")
                return
        if think or order["wayX"] < 0 or self.arrived(name, order["wayX"], order["wayY"]):
            def accept(x, y):
                return self.can_hit(dict(body, x=x, y=y, z=contracts.support(self.terrain, self.physics, x, y)), prey, distance)

            way = self.approach(name, target, prey, accept)
            if way is None:
                self.release(tick, name, "unreachable")
                return
            order.update(wayX=way[0], wayY=way[1])
        body.update(moving=True, heading=toward(order["wayX"] - body["x"], order["wayY"] - body["y"]))

    def compare(self, state, events):
        problems = super().compare(state, events)
        for entity in state["entities"]:
            if entity["fighter"] != self.fighters[entity["id"]]:
                problems.append(f"{entity['id']}: fighter {entity['fighter']} differs from the independent replay {self.fighters[entity['id']]}")
        recorded = [(e["tick"], e["type"], e["entity"], e["target"], e.get("attack"), e.get("stage"), e.get("until"), e["reason"])
                    for e in events if e["type"] in ("swung", "disengaged")]
        if recorded != self.swings:
            first = next((i for i, pair in enumerate(zip(recorded, self.swings)) if pair[0] != pair[1]), min(len(recorded), len(self.swings)))
            problems.append(f"attack stages differ from the independent replay at {first}: {recorded[first:first + 2]} x {self.swings[first:first + 2]}")
        hits = [(e["tick"], e["entity"], e["target"]) for e in events if e["type"] == "damaged" and e["skill"] is None and not self.config[e["entity"]]]
        if hits != self.struck:
            problems.append(f"basic hits {hits[:3]} differ from the impacts of the independent replay {self.struck[:3]}")
        return problems
