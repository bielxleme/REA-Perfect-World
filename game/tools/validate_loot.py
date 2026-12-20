"""Recompensas, drops, Ouro e coleta (LOTE-048-B), reescritos a partir da especificação, sem usar o código C#.

Estende o replay dos itens: cada derrota legítima é sorteada de novo com o mesmo gerador, cada drop ganha identidade, lugar e prazo,
e cada coleta (manual, por perto ou automática) é refeita. Um comando de coleta que o Core não devia ter aceitado é acusado, e os
eventos, o Ouro, o inventário e o chão precisam ser os mesmos do resultado. Parâmetros EXPERIMENTAIS.
"""
import validate_contracts as contracts
from validate_items import Carrying

ORDERS = ("collect", "collect-nearby", "auto-pickup")
SPREAD = 600_000
SPOTS = [(0, 0), (SPREAD, 0), (-SPREAD, 0), (0, SPREAD), (0, -SPREAD), (SPREAD, SPREAD), (-SPREAD, SPREAD), (SPREAD, -SPREAD), (-SPREAD, -SPREAD)]
MAX_GOLD = 999_999_999_999
MAX_DROPS = 256


class Looting(Carrying):
    def __init__(self, scenario, bodies, alive, random, state=None):
        super().__init__(scenario, bodies, alive, random, state)
        loot = scenario["loot"]
        self.lifetime, self.range = loot["lifetime"], loot["range"]
        self.tables = {t["entity"]: t for t in loot["tables"]}
        saved = {} if state is None else {e["id"]: e for e in state["entities"]}
        for name, sheet in self.sheet.items():
            old = saved.get(name)
            sheet.update(gold=int(old["gold"]) if old else 0, auto=bool(old and old["autoCollect"]))
        self.drops = [dict(d) for d in state["drops"]] if state else []
        self.dropped = state["dropped"] if state else 0

    def shown(self, sheet):
        return {**super().shown(sheet), "gold": str(sheet["gold"]), "autoCollect": sheet["auto"]}

    # --- derrota: um sorteio por queda ---

    def hit(self, tick, name, target, power, skill, attack=None):
        standing = self.sheet[target]["health"] > 0
        super().hit(tick, name, target, power, skill, attack)
        # o sorteio vem depois de tudo o que o golpe provoca; a criatura ferida e de pé não deixa nada
        if standing and self.sheet[target]["health"] == 0 and self.kind[name] == "character" and target in self.tables:
            self.reward(tick, target)

    def reward(self, tick, victim):
        table, won = self.tables[victim], []
        low, high = table["gold"]["min"], table["gold"]["max"]
        if high > 0:
            gold = low + self.random.below(high - low + 1)
            if gold > 0:
                won.append((None, gold))
        for entry in table["items"]:
            if self.random.below(1000) < entry["chance"]:
                won.append((entry["item"], entry["min"] + self.random.below(entry["max"] - entry["min"] + 1)))
        if not won:
            return
        body = self.bodies[victim]
        start = (body["x"], body["y"])
        spots = [(body["x"] + dx, body["y"] + dy) for dx, dy in SPOTS]
        free = [p for p in spots if self.straight([], start, p)] or [start]
        for k, (item, quantity) in enumerate(won):
            x, y = free[k % len(free)]
            self.dropped += 1
            drop = {"id": f"drop:{self.dropped}", "source": victim, "item": item, "quantity": quantity, "x": x, "y": y,
                    "z": contracts.support(self.terrain, self.physics, x, y), "until": tick + self.lifetime}
            self.drops.append(drop)
            self.note(tick + 1, "dropped", victim, drop=drop["id"], **{key: drop[key] for key in ("item", "quantity", "x", "y", "z", "until")})
        while len(self.drops) > MAX_DROPS:
            self.forget(tick + 1, self.drops[0])

    def forget(self, tick, drop):
        self.drops.remove(drop)
        self.note(tick, "expired", drop["source"], drop=drop["id"], item=drop["item"], quantity=drop["quantity"])

    # --- coleta ---

    def near(self, name, drop):
        return sum((self.bodies[name][axis] - drop[axis]) ** 2 for axis in "xyz") <= self.range ** 2

    def walkable(self, name, drop):
        body = self.bodies[name]
        return self.straight([], (body["x"], body["y"]), (drop["x"], drop["y"]))

    def reachable(self, name):
        return [d for d in self.drops if self.near(name, d) and self.walkable(name, d)]

    def fit(self, name, stock, item, quantity):
        """A pilha inteira no inventário (completa as do mesmo item e abre uma nova com o resto), ou nada."""
        limit, plan = self.items[item]["stack"], []
        for piece in stock["items"]:
            if quantity and piece["slot"] is None and piece["item"] == item and piece["quantity"] < limit:
                moved = min(quantity, limit - piece["quantity"])
                plan.append((piece, moved))
                quantity -= moved
        space = None
        if quantity:
            taken = {p["space"] for p in stock["items"] if p["slot"] is None}
            space = next((n for n in range(stock["capacity"]) if n not in taken), None)
            if space is None:
                return False
        for piece, moved in plan:
            piece["quantity"] += moved
        if quantity:
            stock["minted"] += 1
            stock["items"].append({"uid": f"{name}:{stock['minted']}", "item": item, "quantity": quantity, "slot": None, "space": space})
            stock["items"].sort(key=lambda i: (i["slot"] is not None, -1 if i["space"] is None else i["space"], i["slot"] or ""))
        return True

    def take(self, tick, name, drop):
        sheet = self.sheet[name]
        if drop["item"] is None:
            if sheet["gold"] > MAX_GOLD - drop["quantity"]:
                return False
            sheet["gold"] += drop["quantity"]
        elif not self.fit(name, sheet["stock"], drop["item"], drop["quantity"]):
            return False
        self.drops.remove(drop)
        self.note(tick, "collected", name, drop=drop["id"], item=drop["item"], quantity=drop["quantity"], gold=str(sheet["gold"]))
        return True

    def command(self, tick, c):
        if c["type"] not in ORDERS:
            return super().command(tick, c)
        kind, name = c["type"], c["entity"]
        if name not in self.alive or self.kind[name] != "character":
            return [f"{name} collected at {tick} without being able to"]
        if kind == "auto-pickup":
            self.sheet[name]["auto"] = c["enabled"]
            return []
        if kind == "collect":
            drop = next((d for d in self.drops if d["id"] == c["drop"]), None)
            if drop is None or not self.near(name, drop) or not self.walkable(name, drop) or not self.take(tick + 1, name, drop):
                return [f"{name} accepted the collection of {c['drop']} at {tick}"]
            return []
        taken = [self.take(tick + 1, name, drop) for drop in self.reachable(name)]
        return [] if any(taken) else [f"{name} accepted an empty collection at {tick}"]

    def close(self, tick):
        """Fim do tick, depois do movimento: o que venceu sai; a coleta automática recolhe o que está ao alcance e cabe."""
        for drop in [d for d in self.drops if d["until"] <= tick]:
            self.forget(tick, drop)
        for name in self.sheet:
            if name in self.alive and self.sheet[name]["auto"]:
                for drop in self.reachable(name):
                    self.take(tick, name, drop)

    def compare(self, state, events):
        problems = super().compare(state, events)
        for key, value in (("drops", self.drops), ("dropped", self.dropped)):
            if state[key] != value:
                problems.append(f"{key} {state[key]} differs from the independent replay {value}")
        return problems
