"""Habilidades (LOTE-047-B), reescritas a partir da especificação, sem usar o código C#.

Estende o replay do ciclo de ataque. Diferente dos anteriores, aqui nada vem dos eventos gravados: dano, cura, energia,
experiência, modificadores, pulsos, derrotas e recargas são recalculados com as fórmulas rea.synthetic.basic 1.0.0, e a lista
inteira de eventos precisa ser a mesma. Parâmetros EXPERIMENTAIS.
"""
import validate_contracts as contracts
from validate_behaviour import squared, toward
from validate_combat import PURSUIT, Fighting, fresh_fighter

ATTRIBUTES = ("strength", "vitality", "agility", "intellect")
HARMFUL = ("damage", "debuff", "dot")


def half_up(numerator, denominator):
    return (2 * numerator + denominator) // (2 * denominator)


class Notes(list):
    """Os eventos que o replay do comportamento anota (alvo e ressurgimento), no formato do resultado."""

    def append(self, item):
        tick, kind, name, target = item
        super().append({"tick": tick, "type": kind, "entity": name, **({"target": target} if target else {})})


class Casting(Fighting):
    def __init__(self, scenario, bodies, alive, random, state=None):
        saved = {} if state is None else {e["id"]: e for e in state["entities"]}

        def every(key):
            return {name: e[key] for name, e in saved.items()} if saved else None

        super().__init__(scenario, bodies, alive, random, every("mind"), every("target"), every("fighter"))
        self.events = Notes()
        self.catalog = {a["id"]: a for a in scenario["abilities"]["entries"]}
        self.items = self.definitions(scenario)
        self.skills = {s["id"]: s for s in scenario["skills"]}
        self.sheet = {}
        for e in scenario["entities"]:
            old = saved.get(e["id"])
            self.sheet[e["id"]] = sheet = {
                "base": e["attributes"], "reward": int(e.get("reward", "0")), "experience": int((old or e)["experience"]),
                "learned": list((old or e)["abilities"]), "effects": [dict(x) for x in old["effects"]] if old else [],
                **self.carried(e, old), "health": old and old["health"], "energy": old and old["energy"]}
            if not old:
                self.fill(sheet)

    def definitions(self, scenario):
        return {i["id"]: i for i in scenario["items"]}

    def carried(self, entity, old):
        return {"worn": dict(old["equipment"]) if old else {"weapon": None, "armor": None, "accessory": None}, "inventory": list((old or entity)["inventory"])}

    def bonuses(self, sheet):
        return [self.items[i]["effects"] for i in sheet["worn"].values() if i]

    def shown(self, sheet):
        return {"equipment": sheet["worn"], "inventory": sheet["inventory"]}

    def blank(self, life=0, order=None, old=None):
        return dict(fresh_fighter(life, order), ability=None, cooldowns=old["cooldowns"] if old else [])

    def record(self, tick, kind, name, target, attack, stage, until, reason):
        middle = {"attack": attack, "stage": stage, "until": until} if kind == "swung" else {}
        self.note(tick, kind, name, target=target, **middle, reason=reason)

    def note(self, tick, kind, name, **fields):
        list.append(self.events, {"tick": tick, "type": kind, "entity": name, **fields})

    # --- fórmulas ---

    def stats(self, sheet):
        worn = self.bonuses(sheet)
        a = {key: sheet["base"][key] + sum(e.get(key, 0) for e in worn) for key in ATTRIBUTES}
        level = contracts.basic_level(sheet["experience"])
        values = {"attack": 2 * a["strength"] + a["agility"] + level - 1 + sum(e.get("attack", 0) for e in worn),
                  "defense": a["vitality"] + a["agility"] + sum(e.get("defense", 0) for e in worn)}
        for stat, value in values.items():
            percent = 100
            for active in sheet["effects"]:
                spec = self.spec(active)
                if spec.get("stat") == stat:
                    percent += (1 if spec["kind"] == "buff" else -1) * spec["power"] * active["stacks"]
            values[stat] = half_up(value * max(percent, 0), 100)
        return {**values, "level": level, "intellect": a["intellect"], "maxHealth": 50 + 10 * a["vitality"] + 5 * (level - 1),
                "maxEnergy": 20 + 5 * a["intellect"] + 2 * (level - 1)}

    def fill(self, sheet):
        stats = self.stats(sheet)
        sheet.update(health=stats["maxHealth"], energy=stats["maxEnergy"])

    def hit(self, tick, name, target, power, skill, attack=None):
        actor, victim = self.sheet[name], self.sheet[target]
        attack = self.stats(actor)["attack"] if attack is None else attack
        roll = self.random.below(21)
        amount = max(1, half_up(attack * power * (90 + roll), 100 * (100 + self.stats(victim)["defense"])))
        victim["health"] = max(0, victim["health"] - amount)
        self.note(tick + 1, "damaged", name, target=target, skill=skill, amount=amount, health=victim["health"])
        if victim["health"] == 0:
            self.note(tick + 1, "defeated", target, by=name)
            if self.kind[name] == "character" and victim["reward"] > 0:
                level = self.stats(actor)["level"]
                actor["experience"] += victim["reward"]
                self.note(tick + 1, "gained", name, amount=str(victim["reward"]), total=str(actor["experience"]))
                if self.stats(actor)["level"] > level:
                    self.fill(actor)
                    self.note(tick + 1, "leveled", name, level=str(self.stats(actor)["level"]))
        self.after_hit(tick, name, target)
        self.settle()

    def heal(self, tick, name, target, power, skill):
        stats, patient = self.stats(self.sheet[name]), self.sheet[target]
        amount = half_up((2 * stats["intellect"] + stats["level"] - 1) * power, 100)
        patient["health"] = min(self.stats(patient)["maxHealth"], patient["health"] + amount)
        self.note(tick + 1, "healed", target, skill=skill, amount=amount, health=patient["health"])

    def spend(self, tick, name, skill, cost):
        self.sheet[name]["energy"] -= cost
        self.note(tick + 1, "spent", name, skill=skill, cost=cost, energy=self.sheet[name]["energy"])

    def basic_hit(self, tick, name, target):
        self.hit(tick, name, target, 100, None)

    def kill(self, tick, by):
        fallen = [name for name in self.ids if name in self.alive and self.sheet[name]["health"] == 0]
        for name in fallen:
            self.bodies[name]["moving"] = False
            self.alive.discard(name)
            self.fighters[name] = self.blank(self.fighters[name]["life"])
        return fallen

    def settle(self):
        for name, sheet in self.sheet.items():
            sheet["effects"] = [] if name not in self.alive else [
                e for e in sheet["effects"] if self.spec(e)["kind"] != "dot" or e["source"] in self.alive]

    def rise(self, tick, name):
        super().rise(tick, name)
        if name in self.alive:
            self.fill(self.sheet[name])

    def spec(self, active):
        return self.catalog[active["ability"]]["effects"][active["index"]]

    # --- comandos ---

    def command(self, tick, c):
        kind, name, problems = c["type"], c["entity"], []
        body, sheet = self.bodies[name], self.sheet[name]
        if name not in self.alive:
            return [f"{name} obeyed at {tick} after falling"]
        if kind in contracts.MANUAL:
            self.interrupt(tick, name, contracts.MANUAL[kind])
            if kind == "steer":
                body.update(heading=c["heading"], moving=True)
            elif kind == "stop":
                body["moving"] = False
            elif kind == "wander":
                body.update(heading=self.random.below(256), moving=True)
            elif kind == "jump":
                if not body["grounded"]:
                    problems.append(f"{name} jumped in the air at {tick}")
                body.update(vz=self.physics["jumpSpeed"], grounded=False)
        elif kind in ("target", "target-nearest"):
            foes = [n for n in self.ids if n in self.alive and self.kind[n] != self.kind[name]]
            target = c["target"] if kind == "target" else min(foes, key=lambda n: (squared(body, self.bodies[n]), n))
            if target not in foes:
                problems.append(f"{name} selected {target} at {tick}")
            self.retarget(tick, name, target)
            self.note(tick + 1, "targeted", name, target=target)
        elif kind == "attack":
            problems += self.order(tick, name, c["attack"])
        elif kind == "ability":
            problems += self.invoke(tick, name, c["ability"])
        else:
            f = self.fighters[name]
            if tick < body["readyAt"] or (f["stage"] == "windup" and f["ability"]):
                problems.append(f"{name} acted at {tick}, before {body['readyAt']}")
            body["readyAt"] = tick + self.recovery
            if kind == "cast":
                problems += self.legacy(tick, name, self.skills[c["skill"]])
            elif kind == "use":
                effects, stats = self.items[c["item"]]["effects"], self.stats(sheet)
                sheet["inventory"].remove(c["item"])
                sheet.update(health=min(stats["maxHealth"], sheet["health"] + effects.get("health", 0)),
                             energy=min(stats["maxEnergy"], sheet["energy"] + effects.get("energy", 0)))
                self.note(tick + 1, "used", name, item=c["item"], health=sheet["health"], energy=sheet["energy"])
            else:
                self.dress(tick, name, c)
        return problems

    def dress(self, tick, name, c):
        sheet = self.sheet[name]
        slot = self.items[c["item"]]["slot"] if c["type"] == "equip" else c["slot"]
        if c["type"] == "equip":
            sheet["inventory"].remove(c["item"])
        old = sheet["worn"][slot]
        if old:
            sheet["inventory"].append(old)
            self.note(tick + 1, "unequipped", name, item=old, slot=slot)
        sheet["worn"][slot] = c.get("item")
        if c["type"] == "equip":
            self.note(tick + 1, "equipped", name, item=c["item"], slot=slot)
        stats = self.stats(sheet)
        sheet.update(health=min(sheet["health"], stats["maxHealth"]), energy=min(sheet["energy"], stats["maxEnergy"]))

    def legacy(self, tick, name, skill):
        """As habilidades instantâneas do 0.2.0, que continuam valendo."""
        problems, target = [], self.targets[name]
        if self.sheet[name]["energy"] < skill["cost"]:
            problems.append(f"{name} cast without energy at {tick}")
        self.spend(tick, name, skill["id"], skill["cost"])
        if skill["kind"] == "heal":
            self.heal(tick, name, name, skill["power"], skill["id"])
            return problems
        if not self.can_hit(self.bodies[name], self.bodies[target], skill["range"] * contracts.UNIT + self.scenario["simulation"]["reach"]):
            problems.append(f"{name} cast out of range or sight at {tick}")
        self.hit(tick, name, target, skill["power"], skill["id"])
        return problems

    def valid_prey(self, tick, name):
        target = self.targets[name]
        ok = target in self.alive and self.kind[target] != self.kind[name] and squared(self.bodies[name], self.bodies[target]) <= PURSUIT ** 2
        return target, [] if ok else [f"{name} accepted an invalid order at {tick}"]

    @staticmethod
    def hybrid_ability(ability):
        return ability["target"] == "self" and bool(ability.get("approachSelectedTarget", False))

    @classmethod
    def ability_reach(cls, ability):
        return ability["radius"] if cls.hybrid_ability(ability) else ability["range"]

    @classmethod
    def ability_margin(cls, ability):
        return ability.get("approachMargin", 0) if cls.hybrid_ability(ability) else 0

    @classmethod
    def self_centred(cls, ability, target, owner):
        return ability["target"] == "self" and (not cls.hybrid_ability(ability) or target == owner)

    def fits(self, order, name, target):
        """A habilidade pendente de ``order`` ainda vale ao lado de um ataque a ``target``."""
        return self.self_centred(self.catalog[order["ability"]], order["target"], name) or (order["target"], order["life"]) == (target, self.fighters[target]["life"])

    def order(self, tick, name, attack):
        target, problems = self.valid_prey(tick, name)
        if attack not in self.armed[name]:
            problems.append(f"{name} used an unknown attack at {tick}")
        old = self.fighters[name]["order"]
        if not (old and (old["attack"], old["target"], old["life"]) == (attack, target, self.fighters[target]["life"])):
            pending = old["ability"] if old and old["ability"] and self.fits(old, name, target) else None
            self.fighters[name]["order"] = self.fresh_order(name, attack, target, pending)
        return problems

    def fresh_order(self, name, attack, target, ability):
        body = self.bodies[name]
        return {"attack": attack, "target": target, "life": self.fighters[target]["life"], "wayX": -1, "wayY": -1,
                "lastX": body["x"], "lastY": body["y"], "stalls": 0, "ability": ability}

    def refusal(self, tick, name, ability):
        sheet = self.sheet[name]
        if ability["learned"] and ability["id"] not in sheet["learned"]:
            return "learning"
        if contracts.basic_level(sheet["experience"]) < ability["level"]:
            return "level"
        if any(c["ability"] == ability["id"] and c["until"] > tick for c in self.fighters[name]["cooldowns"]):
            return "cooldown"
        return "energy" if sheet["energy"] < ability["cost"] else None

    def invoke(self, tick, name, wanted):
        ability, f = self.catalog[wanted], self.fighters[name]
        chosen = self.targets[name]
        guided = self.hybrid_ability(ability) and chosen in self.alive and self.kind[chosen] != self.kind[name]
        target, problems = self.valid_prey(tick, name) if (ability["target"] == "enemy" or guided) else (name, [])
        if self.refusal(tick, name, ability) or (f["stage"] == "windup" and f["ability"] == wanted):
            problems.append(f"{name} accepted {wanted} at {tick}: {self.refusal(tick, name, ability)}")
        old = f["order"]
        self_centred = target == name
        same = old and (self_centred or (old["target"], old["life"]) == (target, self.fighters[target]["life"]))
        if same and old["ability"] == wanted:
            return problems
        if same and old["attack"]:
            old.update(wayX=-1, wayY=-1, stalls=0, ability=wanted)
        else:
            f["order"] = self.fresh_order(name, None, target, wanted)
        return problems

    def interrupt(self, tick, name, reason):
        f = self.fighters[name]
        if f["stage"] == "windup" and f["ability"]:
            self.note(tick + 1, "ability", name, target=f["target"], ability=f["ability"], stage="cancelled", until=tick, reason=reason)
            self.fighters[name] = self.blank(f["life"], f["order"], f)
        super().interrupt(tick, name, reason)

    # --- ciclo da habilidade ---

    def follow(self, tick, index, name):
        order = self.fighters[name]["order"]
        if not (order["ability"] and self.self_centred(self.catalog[order["ability"]], order["target"], name)):
            super().follow(tick, index, name)
        elif self.bodies[name]["grounded"]:
            if self.fighters[name]["stage"] == "none":
                self.start(tick, name, name)
            else:
                self.bodies[name]["moving"] = False

    def distance(self, order):
        return self.ability_reach(self.catalog[order["ability"]]) if order["ability"] else super().distance(order)

    def closing_margin(self, order, distance):
        if order.get("ability"):
            configured = self.ability_margin(self.catalog[order["ability"]])
            if configured > 0:
                return configured
        return super().closing_margin(order, distance)

    def start(self, tick, name, target):
        f, body, prey = self.fighters[name], self.bodies[name], self.bodies[target]
        ability, pending_order = self.catalog[f["order"]["ability"]], f["order"]
        order = dict(pending_order, wayX=-1, wayY=-1)
        problem = self.refusal(tick, name, ability)
        if problem:
            self.note(tick + 1, "ability", name, target=target, ability=ability["id"], stage="cancelled", until=tick, reason=problem)
            f["order"] = dict(pending_order, wayX=-1, wayY=-1, ability=None) if pending_order["attack"] else None
            return
        f.update(stage="windup", attack=None, ability=ability["id"], target=target, targetLife=self.fighters[target]["life"],
                 until=tick + ability["cast"], order=order)
        body["moving"] = False
        if target != name:
            body["heading"] = toward(prey["x"] - body["x"], prey["y"] - body["y"])
        if ability["cast"] == 0:
            self.land(tick, name)
        else:
            self.note(tick + 1, "ability", name, target=target, ability=ability["id"], stage="windup", until=tick + ability["cast"], reason=None)

    def land(self, tick, name):
        f, body = self.fighters[name], self.bodies[name]
        ability, target = self.catalog[f["ability"]], f["target"]
        miss = self.refusal(tick, name, ability) or (None if target == name else self.miss(name, target, f["targetLife"], self.ability_reach(ability)))
        if miss in ("range", "sight") and f["order"] and f["order"]["ability"] == ability["id"]:
            self.note(tick + 1, "ability", name, target=target, ability=ability["id"], stage="miss", until=tick, reason=miss)
            retry_order = dict(f["order"], wayX=-1, wayY=-1, lastX=body["x"], lastY=body["y"], stalls=0)
            self.fighters[name] = self.blank(f["life"], retry_order, f)
            body["moving"] = False
            return
        until = tick + ability["recovery"]
        self.note(tick + 1, "ability", name, target=target, ability=ability["id"], stage="miss" if miss else "impact", until=until, reason=miss)
        pending = f["order"]
        order_after = (None if pending is None
                       else dict(pending, wayX=-1, wayY=-1) if pending["ability"] != ability["id"]
                       else (dict(pending, wayX=-1, wayY=-1, ability=None) if pending["attack"] else None))
        f.update(stage="recovery", until=until, order=order_after)
        body["readyAt"] = max(body["readyAt"], until)
        if miss:
            return
        if ability["cooldown"]:
            f["cooldowns"] = sorted([*f["cooldowns"], {"ability": ability["id"], "until": tick + ability["cooldown"]}], key=lambda c: c["ability"])
        self.spend(tick, name, ability["id"], ability["cost"])
        for index, effect in enumerate(ability["effects"]):
            for victim in self.reached(name, target, ability, effect["kind"] in HARMFUL):
                if effect["kind"] == "damage":
                    self.hit(tick, name, victim, effect["power"], ability["id"])
                elif effect["kind"] == "heal":
                    self.heal(tick, name, victim, effect["power"], ability["id"])
                else:
                    self.afflict(tick, name, victim, ability["id"], index, effect)

    def reached(self, name, target, ability, harmful):
        center = name if ability["target"] == "self" else (target if harmful else name)
        wide = ability["radius"] > 0 and (harmful or ability["target"] == "self")
        return [other for other in self.ids if other in self.alive and (self.kind[other] != self.kind[name]) == harmful
                and (other == center or (wide and self.can_hit(self.bodies[center], self.bodies[other], ability["radius"])))]

    def afflict(self, tick, name, victim, ability, index, spec):
        effects, dot = self.sheet[victim]["effects"], spec["kind"] == "dot"
        old = next((e for e in effects if (e["ability"], e["index"]) == (ability, index)), None)
        fresh = {"ability": ability, "index": index, "source": name, "stacks": min(spec["stacks"], (old["stacks"] if old else 0) + 1),
                 "attack": self.stats(self.sheet[name])["attack"] if dot else 0,
                 "next": (old["next"] if old else tick + spec["period"]) if dot else 0, "until": tick + spec["duration"]}
        self.sheet[victim]["effects"] = sorted([*(e for e in effects if e is not old), fresh], key=lambda e: (e["ability"], e["index"]))
        self.note(tick + 1, "affected", name, target=victim, ability=ability, index=index, effect=spec["kind"], stacks=fresh["stacks"], until=fresh["until"])
        if spec["kind"] != "buff":
            self.after_hit(tick, name, victim)  # provoca como um golpe; ninguém cai aqui

    def expire(self, tick):
        """Pulsos devidos, fins de prazo e recargas cumpridas, antes dos impactos."""
        for name in self.ids:
            sheet = self.sheet[name]
            for effect in list(sheet["effects"]):
                if not any(e is effect for e in sheet["effects"]):
                    continue
                spec = self.spec(effect)
                if spec["kind"] == "dot" and tick >= effect["next"]:
                    effect["next"] += spec["period"]
                    self.hit(tick, effect["source"], name, spec["power"] * effect["stacks"], effect["ability"], effect["attack"])
                if tick >= effect["until"] and any(e is effect for e in sheet["effects"]):
                    sheet["effects"] = [e for e in sheet["effects"] if e is not effect]
                    self.note(tick + 1, "faded", name, ability=effect["ability"], index=effect["index"])
            fighter = self.fighters[name]
            fighter["cooldowns"] = [c for c in fighter["cooldowns"] if tick < c["until"]]

    def compare(self, state, events):
        problems = []
        for entity in state["entities"]:
            name = entity["id"]
            sheet, stats = self.sheet[name], self.stats(self.sheet[name])
            mine = {"mind": self.minds[name], "target": self.targets[name], "alive": name in self.alive, "fighter": self.fighters[name],
                    "health": sheet["health"], "energy": sheet["energy"], "experience": str(sheet["experience"]), "abilities": sheet["learned"],
                    "effects": sheet["effects"], **self.shown(sheet), "attack": stats["attack"],
                    "defense": stats["defense"], "maxHealth": stats["maxHealth"], "maxEnergy": stats["maxEnergy"], "level": str(stats["level"])}
            problems += [f"{name}: {key} {entity[key]} differs from the independent replay {value}" for key, value in mine.items() if entity[key] != value]
        if list(self.events) != events:
            first = next((i for i, pair in enumerate(zip(events, self.events)) if pair[0] != pair[1]), min(len(events), len(self.events)))
            problems.append(f"events differ from the independent replay at {first}: {events[first:first + 2]} x {list(self.events[first:first + 2])}")
        return problems
