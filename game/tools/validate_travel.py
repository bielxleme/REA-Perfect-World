"""Viagem até um ponto do terreno (LOTE055-A), reescrita a partir da especificação, sem usar o código C#.

Estende o replay dos mercadores. Um destino só é aceito dentro do mundo, ao alcance, livre de terreno, de entidade viva e de NPC, e com
rota dentro do limite de busca do cenário; recusado, nada muda. Aceito, substitui o destino anterior, o ataque, a habilidade pendente e a
coleta. O movimento manual, o cancelamento, o salto, o ataque, a habilidade e a coleta desistem da viagem; selecionar um alvo e ser
atingido, não. Travada, ela tem um número limitado de tentativas. Uma viagem suspensa (carregada) só anda depois de resume-travel.
Parâmetros EXPERIMENTAIS.
"""
import validate_contracts as contracts
from validate_behaviour import CELL, STALL_DISTANCE, STALLS, THINK, squared, toward
from validate_merchant import Trading

UNIT = contracts.UNIT
NEAR = 60_000


class Travelling(Trading):
    def __init__(self, scenario, bodies, alive, random, state=None):
        super().__init__(scenario, bodies, alive, random, state)
        self.far_limit, self.search_limit = scenario["travel"]["range"], scenario["travel"]["search"]

    def blank(self, life=0, order=None, old=None):
        fighter = super().blank(life, order, old)
        fighter["travel"] = old["travel"] if old else None
        return fighter

    # --- destino ---

    def road(self, name, x, y):
        """O próximo ponto até (x, y), ou None: a linha reta, a grade, ou primeiro o centro da própria célula."""
        body = self.bodies[name]
        others = [(b["x"], b["y"]) for other, b in self.bodies.items() if other != name and other in self.alive]

        def route(start):
            if self.straight(others, start, (x, y)):
                return (x, y)
            path = self.search(others, start, (x, y), None, (0, 0), 0, self.search_limit)
            if path is None:
                return None
            if not path:
                return (x, y)
            for i in range(min(8, len(path)) - 1, 0, -1):
                if self.straight(others, start, path[i]):
                    return path[i]
            return path[0]

        here = (body["x"], body["y"])
        found = route(here)
        if found is not None:
            return found
        center = (body["x"] // CELL * CELL + CELL // 2, body["y"] // CELL * CELL + CELL // 2)
        return center if center != here and self.straight(others, here, center) and route(center) is not None else None

    def problem(self, name, x, y):
        """Por que (x, y) não serve de destino agora, ou None."""
        world, radius = self.world, self.physics["radius"]
        if not (UNIT // 2 <= x <= world["width"] * UNIT - UNIT // 2 and UNIT // 2 <= y <= world["height"] * UNIT - UNIT // 2):
            return "DESTINATION_BLOCKED"
        z = contracts.support(self.terrain, self.physics, x, y)
        if squared(self.bodies[name], {"x": x, "y": y, "z": z}) > self.far_limit ** 2:
            return "OUT_OF_RANGE"
        others = [(b["x"], b["y"]) for other, b in self.bodies.items() if other != name and other in self.alive]
        if contracts.blocked(self.terrain, self.physics, x, y, z) or self.taken(others, x, y):
            return "DESTINATION_BLOCKED"
        return None if self.road(name, x, y) is not None else "NO_ROUTE"

    # --- comandos ---

    def command(self, tick, c):
        kind, name = c["type"], c["entity"]
        if kind == "move-to":
            return self.move_to(tick, name, c["x"], c["y"])
        if kind == "resume-travel":
            return self.resume(tick, name)
        problems = super().command(tick, c)
        if kind in ("attack", "ability") and self.fighters[name]["travel"]:  # a ordem aceita substitui a viagem
            self.end(tick, name, "cancelled")
        return problems

    def move_to(self, tick, name, x, y):
        if name not in self.alive or self.kind[name] != "character":
            return [f"{name} travelled at {tick} without being able to"]
        travel = self.fighters[name]["travel"]
        if travel and not travel["held"] and (travel["x"], travel["y"]) == (x, y):
            return []
        problem = self.problem(name, x, y)
        if problem:
            return [f"{name} accepted a {problem} destination at {tick}"]
        self.fighters[name]["travel"] = None  # substituída, sem fim anotado
        self.interrupt(tick, name, "cancelled")
        self.note(tick + 1, "travel-started", name, x=x, y=y)
        self.fighters[name]["travel"] = {"x": x, "y": y, "wayX": -1, "wayY": -1, "lastX": -1, "lastY": -1, "stalls": 0, "held": False}
        return []

    def resume(self, tick, name):
        travel = self.fighters[name]["travel"] if name in self.alive else None
        if not travel or not travel["held"]:
            return [f"{name} resumed nothing at {tick}"]
        problem = self.problem(name, travel["x"], travel["y"])
        if problem:
            return [f"{name} resumed a {problem} destination at {tick}"]
        self.fighters[name]["travel"] = dict(travel, held=False)
        self.note(tick + 1, "travel-started", name, x=travel["x"], y=travel["y"])
        return []

    def interrupt(self, tick, name, reason):
        if reason != "retargeted":
            if self.fighters[name].get("fetch"):  # o Core larga a coleta antes da viagem
                self.release_fetch(tick, name, "cancelled")
            if self.fighters[name].get("travel"):
                self.end(tick, name, "cancelled")
        super().interrupt(tick, name, reason)

    def end(self, tick, name, reason):
        travel = self.fighters[name]["travel"]
        self.note(tick + 1, "travel-ended", name, x=travel["x"], y=travel["y"], reason=reason)
        self.fighters[name]["travel"] = None
        self.bodies[name]["moving"] = False

    # --- um tick ---

    def pursue(self, tick):
        super().pursue(tick)
        for index, name in enumerate(self.ids):
            travel = self.fighters[name]["travel"]
            if travel and not travel["held"] and name in self.alive and self.bodies[name]["grounded"]:
                self.travel_step(tick, index, name)

    def travel_step(self, tick, index, name):
        travel, body = dict(self.fighters[name]["travel"]), self.bodies[name]
        near = max(NEAR, body["speed"] // contracts.RATE * 3 // 4)

        def reached(x, y):
            return abs(body["x"] - x) <= near and abs(body["y"] - y) <= near

        if reached(travel["x"], travel["y"]):
            self.end(tick, name, "arrived")
            return
        think = (tick + index) % THINK == 0
        if think:
            stuck = (body["moving"] or travel["wayX"] < 0) and abs(body["x"] - travel["lastX"]) + abs(body["y"] - travel["lastY"]) < STALL_DISTANCE
            travel.update(lastX=body["x"], lastY=body["y"], stalls=travel["stalls"] + 1 if stuck else 0)
            if travel["stalls"] >= STALLS:
                self.end(tick, name, "unreachable")
                return
            if travel["stalls"] > 1:
                travel.update(wayX=-1, wayY=-1)
        due = (think or travel["lastX"] < 0) if travel["wayX"] < 0 else reached(travel["wayX"], travel["wayY"])
        if due:
            way = self.road(name, travel["x"], travel["y"])
            travel.update(wayX=way[0] if way else -1, wayY=way[1] if way else -1)
        self.fighters[name]["travel"] = travel
        if travel["wayX"] < 0:
            body["moving"] = False
        else:
            body.update(moving=True, heading=toward(travel["wayX"] - body["x"], travel["wayY"] - body["y"]))
