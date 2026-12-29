"""Viagem até um ponto do terreno (LOTE055-A), reescrita a partir da especificação, sem usar o código C#.

Estende o replay dos mercadores. Um destino só é aceito dentro do mundo, ao alcance, livre de terreno, de entidade viva e de NPC, e com
rota dentro do limite de busca do cenário; recusado, nada muda. Aceito, substitui o destino anterior, o ataque, a habilidade pendente e a
coleta. O movimento manual, o cancelamento, o salto, o ataque, a habilidade e a coleta desistem da viagem; selecionar um alvo e ser
atingido, não. Travada, ela tem um número limitado de tentativas. Uma viagem suspensa (carregada) só anda depois de resume-travel.
No 0.17.0 (LOTE058-A), uma busca que para no limite de células não prova que não há caminho: a recusa é SEARCH_EXHAUSTED, e uma
viagem abandonada por isso acaba como exhausted. Parâmetros EXPERIMENTAIS.
"""
import validate_contracts as contracts
from validate_behaviour import CELL, STALL_DISTANCE, STALLS, THINK, squared, toward
from validate_combat import RETURN_LIMIT
from validate_merchant import Trading

UNIT = contracts.UNIT
NEAR = 60_000


class Travelling(Trading):
    without_recovery = False  # LOTE055-B-R3: só para refazer um save do LOTE055-A (validate_contracts.check_spatial_save)

    def __init__(self, scenario, bodies, alive, random, state=None):
        super().__init__(scenario, bodies, alive, random, state)
        self.far_limit, self.search_limit = scenario["travel"]["range"], scenario["travel"]["search"]
        self.extended = scenario["version"] in ("0.17.0", "0.18.0")  # LOTE058-A; o 0.18.0 (LOTE060-A) é o 0.17.0 com a fabricação

    def blank(self, life=0, order=None, old=None):
        fighter = super().blank(life, order, old)
        fighter["travel"] = old["travel"] if old else None
        return fighter

    # --- destino ---

    def brink(self, x, y):
        """LOTE055-B-R1: o chão sob o centro de quem só se encosta na beira de algo mais alto que o degrau de descida e que o salto
        alcança; None em qualquer outro apoio. Uma superfície está sob o centro se o contém, com as bordas."""
        floor = self.terrain["base"]
        for s in self.terrain["surfaces"]:
            if s["x0"] <= x <= s["x1"] and s["y0"] <= y <= s["y1"]:
                floor = max(floor, contracts.support(dict(self.terrain, surfaces=[s]), dict(self.physics, radius=1), x, y))
        apex, rise = 0, self.physics["jumpSpeed"] - self.physics["gravity"]
        while rise > 0:
            apex, rise = apex + rise, rise - self.physics["gravity"]
        drop = contracts.support(self.terrain, self.physics, x, y) - floor
        return floor if self.physics["stepDown"] < drop <= apex else None

    def road(self, name, x, y, report=None):
        """O próximo ponto da viagem até (x, y), ou None; `report` junta as buscas que pararam no limite."""
        found = self.leave(name, (x, y), None, self.search_limit, False, report=report)
        return found or self.recover(name, (x, y), None, self.search_limit, report=report)

    def way(self, name, drop):
        """A coleta: a busca de sempre e, só se ela falha, a saída da beira."""
        return super().way(name, drop) or self.recover(name, (drop["x"], drop["y"]), self.collects(name, drop), RETURN_LIMIT)

    def approach(self, name, target, prey, accept):
        """O ataque: a busca de sempre e, só se ela falha, a saída da beira (só personagens)."""
        found = super().approach(name, target, prey, accept)
        if found is None and self.kind[name] == "character":
            found = self.recover(name, (prey["x"], prey["y"]), accept, RETURN_LIMIT, target)
        return found

    def recover(self, name, goal, accept, limit, target=None, report=None):
        """Sem caminho, quem está só encostado numa beira tenta de novo podendo descer dela (viagem, ataque e coleta)."""
        if self.without_recovery or self.brink(self.bodies[name]["x"], self.bodies[name]["y"]) is None:
            return None
        return self.leave(name, goal, accept, limit, True, target, report)

    def leave(self, name, goal, accept, limit, leaning, target=None, report=None):
        """A linha reta, a grade, ou primeiro o centro da própria célula."""
        body = self.bodies[name]
        others = [(b["x"], b["y"]) for other, b in self.bodies.items() if other not in (name, target) and other in self.alive]

        def route(start):
            if self.straight(others, start, goal, leaning):
                return goal
            path = self.search(others, start, goal, accept, (0, 0), 0, limit, leaning, report)
            if path is None:
                return None
            if not path:
                return goal
            for i in range(min(8, len(path)) - 1, 0, -1):
                if self.straight(others, start, path[i], leaning):
                    return path[i]
            return path[0]

        here = (body["x"], body["y"])
        found = route(here)
        if found is not None:
            return found
        center = (body["x"] // CELL * CELL + CELL // 2, body["y"] // CELL * CELL + CELL // 2)
        return center if center != here and self.straight(others, here, center, leaning) and route(center) is not None else None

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
        report = []
        if self.road(name, x, y, report) is not None:
            return None
        return "SEARCH_EXHAUSTED" if self.extended and report else "NO_ROUTE"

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
                report = []
                spent = self.extended and travel["wayX"] < 0 and self.road(name, travel["x"], travel["y"], report) is None and bool(report)
                self.end(tick, name, "exhausted" if spent else "unreachable")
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
