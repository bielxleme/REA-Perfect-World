"""Recompensas, drops, Ouro e coleta (LOTE-048-B), reescritos a partir da especificação, sem usar o código C#.

Estende o replay dos itens: cada derrota legítima é sorteada de novo com o mesmo gerador, cada drop ganha identidade, lugar e prazo,
e cada coleta (manual, por perto ou automática) é refeita. Um comando de coleta que o Core não devia ter aceitado é acusado, e os
eventos, o Ouro, o inventário e o chão precisam ser os mesmos do resultado. Parâmetros EXPERIMENTAIS.

LOTE-048-B-R1 (0.10.0): drops sem prazo, pilhas juntadas, chão cheio sem apagar o que não tem prazo e a ida até um drop.
LOTE-048-B-R2 (0.11.0): chão persistente com capacidade; o espaço dos vivos é reservado e quem não cabe espera para ressurgir.
"""
import copy

import validate_contracts as contracts
from validate_behaviour import CELL, RETURN_LIMIT, STALL_DISTANCE, STALLS, THINK, squared, toward
from validate_combat import PURSUIT
from validate_items import Carrying

ORDERS = ("collect", "collect-nearby", "auto-pickup", "fetch")
SPREAD = 600_000
SPOTS = [(0, 0), (SPREAD, 0), (-SPREAD, 0), (0, SPREAD), (0, -SPREAD), (SPREAD, SPREAD), (-SPREAD, SPREAD), (SPREAD, -SPREAD), (-SPREAD, -SPREAD)]
MAX_GOLD = 999_999_999_999
MAX_GOLD_DROP = 1_000_000
MAX_DROPS = 256
MERGE = 2 * contracts.UNIT


class Looting(Carrying):
    def __init__(self, scenario, bodies, alive, random, state=None):
        self.fetching = scenario["version"] in ("0.10.0", "0.11.0", "0.12.0", "0.13.0", "0.14.0", "0.15.0", "0.16.0", "0.17.0", "0.18.0")  # antes: o combate já cria os estados ao ser construído
        self.capacity = scenario["loot"].get("capacity", 0)  # 0: a regra anterior, com MAX_DROPS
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

    def blank(self, life=0, order=None, old=None):
        fighter = super().blank(life, order, old)
        if self.fetching:
            fighter["fetch"] = old["fetch"] if old else None
        return fighter

    # --- derrota: um sorteio por queda ---

    def hit(self, tick, name, target, power, skill, attack=None):
        standing = self.sheet[target]["health"] > 0
        super().hit(tick, name, target, power, skill, attack)
        # o sorteio vem depois de tudo o que o golpe provoca; a criatura ferida e de pé não deixa nada
        if standing and self.sheet[target]["health"] == 0 and self.kind[name] == "character" and target in self.tables:
            self.reward(tick, name, target)

    def reward(self, tick, killer, victim):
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
        lifetime = table.get("lifetime", self.lifetime)
        for k, (item, quantity) in enumerate(won):
            x, y = free[k % len(free)]
            z = contracts.support(self.terrain, self.physics, x, y)
            held = self.pile(item, quantity, x, y, z) if lifetime == 0 else None
            if held:
                held["quantity"] += quantity
                self.fell(tick, victim, held, item, quantity)
                continue
            drop = {"id": f"drop:{self.dropped + 1}", "source": victim, "item": item, "quantity": quantity, "x": x, "y": y, "z": z,
                    "until": 0 if lifetime == 0 else tick + lifetime}
            if not self.capacity and len(self.drops) >= MAX_DROPS and all(d["until"] == 0 for d in self.drops):
                if not self.give(killer, item, quantity):
                    self.note(tick + 1, "withheld", victim, item=item, quantity=quantity)
                    continue
                self.dropped += 1
                self.fell(tick, victim, drop, item, quantity)
                self.note(tick + 1, "collected", killer, drop=drop["id"], item=item, quantity=quantity, gold=str(self.sheet[killer]["gold"]))
                continue
            self.dropped += 1
            self.drops.append(drop)
            self.fell(tick, victim, drop, item, quantity)
        while not self.capacity and len(self.drops) > MAX_DROPS:
            self.forget(tick + 1, next(d for d in self.drops if d["until"]))

    # --- ressurgimento: só com espaço reservado no chão (0.11.0) ---

    def yields(self, name):
        table = self.tables.get(name)
        return 0 if table is None else (1 if table["gold"]["max"] > 0 else 0) + len(table["items"])

    def rise(self, tick, name):
        own = self.yields(name)
        if self.capacity and own and len(self.drops) + sum(self.yields(n) for n in self.alive) + own > self.capacity:
            return
        super().rise(tick, name)

    def fell(self, tick, victim, drop, item, quantity):
        self.note(tick + 1, "dropped", victim, drop=drop["id"], item=item, quantity=quantity, x=drop["x"], y=drop["y"], z=drop["z"],
                  until=drop["until"])

    def pile(self, item, quantity, x, y, z):
        """A pilha sem prazo que recebe o que caiu: mesmo item, com folga, perto e com caminho reto (chão cheio: em qualquer lugar)."""
        limit = MAX_GOLD_DROP if item is None else self.items[item]["stack"]
        if limit <= 1:
            return None
        for d in self.drops:
            if d["until"] == 0 and d["item"] == item and d["quantity"] <= limit - quantity and (
                    (not self.capacity and len(self.drops) >= MAX_DROPS) or (
                    (d["x"] - x) ** 2 + (d["y"] - y) ** 2 + (d["z"] - z) ** 2 <= MERGE ** 2 and self.straight([], (d["x"], d["y"]), (x, y)))):
                return d
        return None

    def forget(self, tick, drop):
        self.drops.remove(drop)
        self.note(tick, "expired", drop["source"], drop=drop["id"], item=drop["item"], quantity=drop["quantity"])

    # --- coleta ---

    def near(self, name, drop, body=None):
        body = body or self.bodies[name]
        return sum((body[axis] - drop[axis]) ** 2 for axis in "xyz") <= self.range ** 2

    def walkable(self, name, drop, body=None):
        body = body or self.bodies[name]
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

    def give(self, name, item, quantity):
        sheet = self.sheet[name]
        if item is None:
            if sheet["gold"] > MAX_GOLD - quantity:
                return False
            sheet["gold"] += quantity
            return True
        return self.fit(name, sheet["stock"], item, quantity)

    def room(self, name, item, quantity):
        """O mesmo que give, sem mudar nada."""
        if item is None:
            return self.sheet[name]["gold"] <= MAX_GOLD - quantity
        return self.fit(name, copy.deepcopy(self.sheet[name]["stock"]), item, quantity)

    def take(self, tick, name, drop):
        if not self.give(name, drop["item"], drop["quantity"]):
            return False
        self.drops.remove(drop)
        self.note(tick, "collected", name, drop=drop["id"], item=drop["item"], quantity=drop["quantity"], gold=str(self.sheet[name]["gold"]))
        fetch = self.fighters[name].get("fetch")
        if fetch and fetch["drop"] == drop["id"]:
            self.halt(name)
        return True

    def command(self, tick, c):
        if c["type"] not in ORDERS:
            problems = super().command(tick, c)
            if c["type"] in ("attack", "ability"):  # uma ordem nova substitui a ida até um drop
                self.halt(c["entity"])
            return problems
        kind, name = c["type"], c["entity"]
        if name not in self.alive or self.kind[name] != "character":
            return [f"{name} collected at {tick} without being able to"]
        if kind == "auto-pickup":
            self.sheet[name]["auto"] = c["enabled"]
            return []
        if kind == "fetch":
            return self.order_fetch(tick, name, c["drop"])
        if kind == "collect":
            drop = next((d for d in self.drops if d["id"] == c["drop"]), None)
            if drop is None or not self.near(name, drop) or not self.walkable(name, drop) or not self.take(tick + 1, name, drop):
                return [f"{name} accepted the collection of {c['drop']} at {tick}"]
            return []
        taken = [self.take(tick + 1, name, drop) for drop in self.reachable(name)]
        return [] if any(taken) else [f"{name} accepted an empty collection at {tick}"]

    # --- ida até um drop (0.10.0) ---

    def halt(self, name):
        if self.fighters[name].get("fetch"):
            self.fighters[name]["fetch"] = None
            self.bodies[name]["moving"] = False

    def interrupt(self, tick, name, reason):
        if reason != "retargeted" and self.fighters[name].get("fetch"):
            self.release_fetch(tick, name, "cancelled")
        super().interrupt(tick, name, reason)

    def release_fetch(self, tick, name, reason):
        self.note(tick + 1, "released", name, drop=self.fighters[name]["fetch"]["drop"], reason=reason)
        self.halt(name)

    def order_fetch(self, tick, name, wanted):
        refused = [f"{name} accepted the fetch of {wanted} at {tick}"]
        drop = next((d for d in self.drops if d["id"] == wanted), None)
        if not self.fetching or drop is None:
            return refused
        self.halt(name)
        body = self.bodies[name]
        if self.near(name, drop) and self.walkable(name, drop):
            return [] if self.take(tick + 1, name, drop) else refused
        if squared(body, drop) > PURSUIT ** 2 or not self.room(name, drop["item"], drop["quantity"]) or self.way(name, drop) is None:
            return refused
        self.interrupt(tick, name, "cancelled")
        self.fighters[name]["fetch"] = {"drop": wanted, "wayX": -1, "wayY": -1, "lastX": body["x"], "lastY": body["y"], "stalls": 0}
        return []

    def collects(self, name, drop):
        """A conferência de uma célula da rota: dali dá para coletar o drop?"""
        body = self.bodies[name]

        def accept(x, y):
            there = dict(body, x=x, y=y, z=contracts.support(self.terrain, self.physics, x, y))
            return self.near(name, drop, there) and self.walkable(name, drop, there)

        return accept

    def way(self, name, drop):
        body = self.bodies[name]
        others = [(b["x"], b["y"]) for other, b in self.bodies.items() if other != name and other in self.alive]
        accept = self.collects(name, drop)

        def route(start):
            goal = (drop["x"], drop["y"])
            if self.straight(others, start, goal):
                return goal
            path = self.search(others, start, goal, accept, (0, 0), 0, RETURN_LIMIT)
            if path is None:
                return None
            if not path:
                return goal
            for i in range(min(8, len(path)) - 1, 0, -1):
                if self.straight(others, start, path[i]):
                    return path[i]
            return path[0]

        here = (body["x"], body["y"])
        found = route(here)
        if found is not None:
            return found
        # a grade não volta pela célula de onde sai: num canto apertado, primeiro vai ao centro dela
        center = (body["x"] // CELL * CELL + CELL // 2, body["y"] // CELL * CELL + CELL // 2)
        return center if center != here and self.straight(others, here, center) and route(center) is not None else None

    def pursue(self, tick):
        super().pursue(tick)
        if not self.fetching:
            return
        for index, name in enumerate(self.ids):
            if self.fighters[name]["fetch"]:
                self.follow_fetch(tick, index, name)

    def follow_fetch(self, tick, index, name):
        fetch, body = self.fighters[name]["fetch"], self.bodies[name]
        drop = next((d for d in self.drops if d["id"] == fetch["drop"]), None)
        if drop is None:
            return self.release_fetch(tick, name, "gone")
        if not body["grounded"]:
            return None
        if self.near(name, drop) and self.walkable(name, drop):
            if not self.take(tick + 1, name, drop):
                limited = drop["item"] is None and self.sheet[name]["gold"] > MAX_GOLD - drop["quantity"]
                self.release_fetch(tick, name, "limit" if limited else "full")
            return None
        if squared(body, drop) > PURSUIT ** 2:
            return self.release_fetch(tick, name, "unreachable")
        fetch = dict(fetch)
        if (tick + index) % THINK == 0:
            stuck = body["moving"] and abs(body["x"] - fetch["lastX"]) + abs(body["y"] - fetch["lastY"]) < STALL_DISTANCE
            fetch.update(lastX=body["x"], lastY=body["y"], stalls=fetch["stalls"] + 1 if stuck else 0)
            if fetch["stalls"] >= STALLS:
                return self.release_fetch(tick, name, "unreachable")
            if stuck and fetch["stalls"] > 1:
                fetch["wayX"] = -1
        reach = max(60_000, body["speed"] // contracts.RATE * 3 // 4)
        if fetch["wayX"] < 0 or (abs(body["x"] - fetch["wayX"]) <= reach and abs(body["y"] - fetch["wayY"]) <= reach):
            way = self.way(name, drop)
            if way is None:
                return self.release_fetch(tick, name, "unreachable")
            fetch.update(wayX=way[0], wayY=way[1])
        self.fighters[name]["fetch"] = fetch
        body.update(moving=True, heading=toward(fetch["wayX"] - body["x"], fetch["wayY"] - body["y"]))
        return None

    def close(self, tick):
        """Fim do tick, depois do movimento: o que venceu sai; a coleta automática recolhe o que está ao alcance e cabe."""
        for drop in [d for d in self.drops if d["until"] and d["until"] <= tick]:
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
