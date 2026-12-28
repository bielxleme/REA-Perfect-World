"""Comportamento das criaturas (LOTE-046-C), reescrito a partir da especificação, sem usar o código C#.

Refaz percepção, linha de visão, rota, estados e ressurgimento tick a tick. O que depende das fórmulas de combate (dano
e quem caiu) vem dos eventos do resultado; quando, quem e em quem a criatura golpeia é recalculado aqui e comparado.
Parâmetros EXPERIMENTAIS.
"""
import heapq
from fractions import Fraction

import validate_contracts as contracts

UNIT, RATE = contracts.UNIT, contracts.RATE
CELL, SAMPLE, EYES, AHEAD = 500_000, 250_000, 700_000, 8
AROUND = ((1, 0), (0, 1), (-1, 0), (0, -1), (1, 1), (-1, 1), (-1, -1), (1, -1))
THINK, IDLE, STAGGER, PATROL, LOST, CALM, STALLS = 6, 60, 7, 300, 90, 90, 5
STALL_DISTANCE, ARRIVE, SLACK, LIMIT, RETURN_LIMIT, MARGIN = 50_000, 250_000, UNIT, 1500, 4000, 2 * UNIT


def far(x, y, fx, fy, distance):
    return (x - fx) ** 2 + (y - fy) ** 2 > distance ** 2


def squared(a, b):
    return sum((a[axis] - b[axis]) ** 2 for axis in "xyz")


def toward(dx, dy):
    return max(range(256), key=lambda h: (dx * contracts.sine(h + 64) + dy * contracts.sine(h), -h))


def line_of_sight(terrain, a, b):
    ax, ay, az = a["x"], a["y"], a["z"] + EYES
    dx, dy, dz = b["x"] - ax, b["y"] - ay, b["z"] + EYES - az
    for s in terrain["surfaces"]:
        low, high = Fraction(0), Fraction(1)
        inside = True
        for start, step, first, last in ((ax, dx, s["x0"], s["x1"]), (ay, dy, s["y0"], s["y1"])):
            if step == 0:
                inside = inside and first < start < last
            else:
                enter, leave = sorted((Fraction(first - start, step), Fraction(last - start, step)))
                low, high = max(low, enter), min(high, leave)
        if not inside or not low < high:
            continue
        for t in (low, high):
            height = s["h0"]
            if s["axis"] != "none":
                start, step, first, last = (ax, dx, s["x0"], s["x1"]) if s["axis"] == "x" else (ay, dy, s["y0"], s["y1"])
                height = s["h0"] + (s["h1"] - s["h0"]) * (start - first + step * t) / (last - first)
            if height > az + dz * t:
                return False
    return True


class Autonomy:
    """Estado das criaturas com comportamento, sobre os mesmos corpos que o replay do movimento usa."""

    def __init__(self, scenario, bodies, alive, random, minds=None, targets=None):
        self.scenario, self.bodies, self.alive, self.random = scenario, bodies, alive, random
        self.terrain, self.physics, self.world = scenario["terrain"], scenario["physics"], scenario["world"]
        self.recovery = scenario["simulation"]["recovery"]
        specs = {e["id"]: e for e in scenario["entities"]}
        self.ids = sorted(specs)
        self.kind = {name: specs[name]["kind"] for name in self.ids}
        self.config = {name: specs[name].get("behavior") for name in self.ids}
        self.home = {name: (specs[name]["x"], specs[name]["y"]) for name in self.ids}
        self.targets = dict(targets) if targets is not None else {name: None for name in self.ids}
        if minds is None:
            minds = {name: self.fresh(name, IDLE + STAGGER * i) if self.config[name] else None for i, name in enumerate(self.ids)}
        self.minds = {name: None if mind is None else dict(mind) for name, mind in minds.items()}
        self.events, self.edges, self.deaths, self.hits = [], {}, {}, {}
        self.npc_blocks = []

    def fresh(self, name, until):
        body = self.bodies[name]
        return {"profile": self.config[name]["profile"], "mode": "idle", "until": until, "goalX": 0, "goalY": 0, "wayX": -1,
                "wayY": -1, "seen": 0, "calm": 0, "lastX": body["x"], "lastY": body["y"], "stalls": 0}

    def load(self, events):
        for event in events:
            if event["type"] == "defeated":
                self.deaths.setdefault((event["tick"], event["by"]), []).append(event["entity"])
            elif event["type"] == "damaged":
                self.hits[event["tick"], event["entity"]] = event["target"]

    def kill(self, tick, by):
        fallen = self.deaths.get((tick + 1, by), [])
        for name in fallen:
            self.bodies[name]["moving"] = False
            self.alive.discard(name)
        return fallen

    # --- reação ao comando de um personagem ---

    def after_hit(self, tick, actor, target):
        fallen = self.kill(tick, actor)
        config, mind = self.config[target], self.minds[target]
        if (config and config["profile"] != "passive" and target in self.alive and self.kind[actor] == "character"
                and actor in self.alive and mind["mode"] not in ("chase", "attack")):
            body = self.bodies[actor]
            if not far(body["x"], body["y"], *self.home[target], config["leash"]):
                self.engage(tick, target, actor)
        for name in fallen:
            if self.config[name]:
                self.fall(tick, name)

    def fall(self, tick, name):
        respawn = self.config[name]["respawn"]
        self.targets[name] = None
        self.bodies[name]["moving"] = False
        self.minds[name] = self.fresh(name, tick + respawn if respawn > 0 else 0)
        self.minds[name]["mode"] = "defeated"

    # --- decisões do tick ---

    def think(self, tick):
        for index, name in enumerate(self.ids):
            if self.config[name]:
                self.act(tick, index, name)

    def act(self, tick, index, name):
        mind, config = self.minds[name], self.config[name]
        if name not in self.alive:
            if mind["mode"] == "defeated" and config["respawn"] > 0 and tick >= mind["until"]:
                mind["mode"] = "respawn"
            if mind["mode"] == "respawn":
                self.rise(tick, name)
            return
        think = (tick + index) % THINK == 0
        body = self.bodies[name]
        if think:
            still = body["moving"] and abs(body["x"] - mind["lastX"]) + abs(body["y"] - mind["lastY"]) < STALL_DISTANCE
            mind.update(stalls=mind["stalls"] + 1 if still else 0, lastX=body["x"], lastY=body["y"])
        mode = mind["mode"]
        if mode == "idle":
            self.idle(tick, name, think)
        elif mode == "patrol":
            self.patrol(tick, name, think)
        elif mode in ("chase", "attack"):
            self.chase(tick, name, think)
        elif mode == "return":
            self.go_home(tick, name, think)
        mind = self.minds[name]
        if mind["mode"] in ("patrol", "chase", "return"):
            if mind["wayX"] < 0:
                body["moving"] = False
            else:
                body.update(moving=True, heading=toward(mind["wayX"] - body["x"], mind["wayY"] - body["y"]))

    def idle(self, tick, name, think):
        config = self.config[name]
        if (think and self.acquire(tick, name)) or config["patrol"] == 0 or tick < self.minds[name]["until"]:
            return
        heading, distance = self.random.below(256), self.random.below(config["patrol"])
        home = self.home[name]
        x = home[0] + contracts.sine(heading + 64) * distance // UNIT
        y = home[1] + contracts.sine(heading) * distance // UNIT
        way = self.route(name, None, x, y, None, config["leash"] + MARGIN, LIMIT)
        if way:
            self.minds[name].update(mode="patrol", until=tick + PATROL, goalX=x, goalY=y, wayX=way[0], wayY=way[1], stalls=0)
        else:
            self.minds[name]["until"] = tick + IDLE

    def patrol(self, tick, name, think):
        if think and self.acquire(tick, name):
            return
        mind = self.minds[name]
        if self.arrived(name, mind["goalX"], mind["goalY"]) or tick >= mind["until"] or mind["stalls"] >= STALLS:
            self.rest(tick, name)
        elif self.due(name, think):
            way = self.route(name, None, mind["goalX"], mind["goalY"], None, self.config[name]["leash"] + MARGIN, LIMIT)
            if way:
                mind.update(wayX=way[0], wayY=way[1])
            else:
                self.rest(tick, name)

    def chase(self, tick, name, think):
        config, mind, target = self.config[name], self.minds[name], self.targets[name]
        if target is None or target not in self.alive:
            self.give_up(tick, name)
            return
        body, prey, home = self.bodies[name], self.bodies[target], self.home[name]
        limit = config["leash"] + SLACK
        if far(body["x"], body["y"], *home, limit) or far(prey["x"], prey["y"], *home, limit):
            self.give_up(tick, name)
            return
        close = squared(body, prey) <= config["attackRange"] ** 2
        visible = line_of_sight(self.terrain, body, prey)
        if visible:
            mind.update(seen=tick, goalX=prey["x"], goalY=prey["y"])
        if close and visible:
            mind.update(mode="attack", wayX=-1, wayY=-1, stalls=0)
            body.update(moving=False, heading=toward(prey["x"] - body["x"], prey["y"] - body["y"]))
            if tick >= body["readyAt"]:
                self.strike(tick, name)
            return
        mind["mode"] = "chase"
        if tick - mind["seen"] >= LOST or (not visible and self.arrived(name, mind["goalX"], mind["goalY"])) or mind["stalls"] >= STALLS:
            self.give_up(tick, name)
            return
        if self.due(name, think):
            def strikes(x, y):
                here = dict(prey, x=x, y=y, z=contracts.support(self.terrain, self.physics, x, y))
                return squared(here, prey) <= config["attackRange"] ** 2 and line_of_sight(self.terrain, here, prey)

            way = self.route(name, target, mind["goalX"], mind["goalY"], strikes if visible else None, config["leash"] + MARGIN, LIMIT)
            if way:
                mind.update(wayX=way[0], wayY=way[1])
            else:
                self.give_up(tick, name)

    def go_home(self, tick, name, think):
        home = self.home[name]
        if self.arrived(name, *home):
            self.rest(tick, name)
        elif self.due(name, think):
            way = self.route(name, None, *home, None, 0, RETURN_LIMIT) or (-1, -1)
            self.minds[name].update(wayX=way[0], wayY=way[1])

    def due(self, name, think):
        mind = self.minds[name]
        return think or (mind["wayX"] >= 0 and self.arrived(name, mind["wayX"], mind["wayY"]))

    def arrived(self, name, x, y):
        body = self.bodies[name]
        near = max(ARRIVE, body["speed"] // RATE)
        return abs(body["x"] - x) <= near and abs(body["y"] - y) <= near

    def acquire(self, tick, name):
        config, mind, body = self.config[name], self.minds[name], self.bodies[name]
        if config["profile"] != "aggressive" or tick < mind["calm"]:
            return False
        best, nearest = None, 0
        for other in self.ids:
            if self.kind[other] != "character" or other not in self.alive:
                continue
            prey = self.bodies[other]
            gap = squared(body, prey)
            if (gap <= config["perception"] ** 2 and (best is None or gap < nearest)
                    and not far(prey["x"], prey["y"], *self.home[name], config["leash"]) and line_of_sight(self.terrain, body, prey)):
                best, nearest = other, gap
        if best is None:
            return False
        self.engage(tick, name, best)
        return True

    def engage(self, tick, name, target):
        if self.targets[name] != target:
            self.targets[name] = target
            self.events.append((tick + 1, "targeted", name, target))
        prey = self.bodies[target]
        self.minds[name].update(mode="chase", goalX=prey["x"], goalY=prey["y"], wayX=-1, wayY=-1, seen=tick, stalls=0)

    def rest(self, tick, name):
        self.minds[name].update(mode="idle", until=tick + IDLE, wayX=-1, wayY=-1, stalls=0)
        self.bodies[name]["moving"] = False

    def give_up(self, tick, name):
        home = self.home[name]
        self.targets[name] = None
        self.minds[name].update(mode="return", goalX=home[0], goalY=home[1], wayX=-1, wayY=-1, calm=tick + CALM, stalls=0)
        self.bodies[name]["moving"] = False

    def strike(self, tick, name):
        self.random.below(1)  # a variação do dano do rea.synthetic.basic tem um só valor
        self.events.append((tick + 1, "damaged", name, self.targets[name]))
        self.kill(tick, name)
        self.bodies[name]["readyAt"] = tick + self.recovery

    def rise(self, tick, name):
        home, r = self.home[name], self.physics["radius"]
        if any(other != name and other in self.alive and abs(b["x"] - home[0]) < 2 * r and abs(b["y"] - home[1]) < 2 * r
               for other, b in self.bodies.items()):
            return
        self.bodies[name].update(x=home[0], y=home[1], z=contracts.support(self.terrain, self.physics, *home), restX=0, restY=0,
                                 heading=0, moving=False, readyAt=tick, vz=0, grounded=True)
        self.alive.add(name)
        self.targets[name] = None
        self.minds[name] = self.fresh(name, tick + IDLE)
        for other in self.ids:
            if self.targets[other] == name:
                self.targets[other] = None
        self.events.append((tick + 1, "respawned", name, None))

    # --- rota ---

    def route(self, name, target, x, y, accept, bound, limit):
        others = [(b["x"], b["y"]) for other, b in self.bodies.items() if other not in (name, target) and other in self.alive]
        body = self.bodies[name]
        start = (body["x"], body["y"])
        if self.straight(others, start, (x, y)):
            return (x, y)
        path = self.search(others, start, (x, y), accept, self.home[name], bound, limit)
        if path is None:
            return None
        if not path:
            return (x, y)
        for i in range(min(AHEAD, len(path)) - 1, 0, -1):
            if self.straight(others, start, path[i]):
                return path[i]
        return path[0]

    def taken(self, others, x, y):
        r = self.physics["radius"]
        return any(abs(ox - x) < 2 * r and abs(oy - y) < 2 * r for ox, oy in others) or any(abs(nx - x) < 2 * r and abs(ny - y) < 2 * r for nx, ny in self.npc_blocks)

    def straight(self, others, start, end, leaning=False):
        """`leaning` (só a viagem, validate_travel.py): quem parte encostado numa beira pode descer dela uma vez."""
        dx, dy = end[0] - start[0], end[1] - start[1]
        steps = max(1, (max(abs(dx), abs(dy)) + SAMPLE - 1) // SAMPLE)
        z = contracts.support(self.terrain, self.physics, *start)
        floor = self.brink(*start) if leaning else None
        for k in range(1, steps + 1):
            x, y = start[0] + dx * k // steps, start[1] + dy * k // steps
            if not (UNIT // 2 <= x <= self.world["width"] * UNIT - UNIT // 2 and UNIT // 2 <= y <= self.world["height"] * UNIT - UNIT // 2):
                return False
            if contracts.blocked(self.terrain, self.physics, x, y, z) or self.taken(others, x, y):
                return False
            under = contracts.support(self.terrain, self.physics, x, y)
            falls = under < z - self.physics["stepDown"]
            if falls and (floor is None or under < floor - self.physics["stepDown"]):
                return False
            if floor is not None:
                floor = None if falls else self.brink(x, y)
            z = under
        return True

    def search(self, others, start_at, goal_at, accept, center, bound, limit, leaning=False, report=None):
        """`report` (LOTE058-A): recebe True quando a busca para no limite ainda tendo célula por abrir."""
        width, height = self.world["width"] * UNIT // CELL, self.world["height"] * UNIT // CELL

        def index(x, y):
            return min(max(y // CELL, 0), height - 1) * width + min(max(x // CELL, 0), width - 1)

        def middle(i, j):
            return (i * CELL + CELL // 2, j * CELL + CELL // 2)

        goal, start = index(*goal_at), index(*start_at)

        def guess(node):
            ex, ey = abs(node % width - goal % width), abs(node // width - goal // width)
            return 10 * max(ex, ey) + 4 * min(ex, ey)

        def walkable(node, direction, a, b):
            if node == start:
                return self.straight([], a, b, leaning)
            key = node * 8 + direction
            if key not in self.edges:
                self.edges[key] = self.straight([], a, b)
            return self.edges[key]

        came, cost, closed, order = {start: None}, {start: 0}, set(), 0
        cells = [(guess(start), guess(start), 0, start)]
        while len(closed) < limit and cells:
            node = heapq.heappop(cells)[3]
            if node in closed:
                continue
            closed.add(node)
            i, j = node % width, node // width
            here = start_at if node == start else middle(i, j)
            beside = abs(here[0] - goal_at[0]) <= CELL and abs(here[1] - goal_at[1]) <= CELL and self.straight([], here, goal_at, leaning and node == start)
            if node == goal or (accept is not None and node != start and accept(*here)) or beside:
                path = []
                while node != start:
                    path.append(middle(node % width, node // width))
                    node = came[node]
                return path[::-1]
            for direction, (sx, sy) in enumerate(AROUND):
                ni, nj = i + sx, j + sy
                if not (0 <= ni < width and 0 <= nj < height):
                    continue
                following, there = nj * width + ni, middle(ni, nj)
                if (following in closed or self.taken(others, *there) or (bound > 0 and far(*there, *center, bound))
                        or not walkable(node, direction, here, there)):
                    continue
                if sx and sy and not (walkable(node, 0 if sx > 0 else 2, here, middle(ni, j))
                                      and walkable(node, 1 if sy > 0 else 3, here, middle(i, nj))):
                    continue
                spent = cost[node] + (14 if sx and sy else 10)
                if following not in cost or spent < cost[following]:
                    cost[following], came[following] = spent, node
                    order += 1
                    h = guess(following)
                    heapq.heappush(cells, (spent + h, h, order, following))
        if report is not None and any(cell[3] not in closed for cell in cells):
            report.append(True)
        return None

    def compare(self, state, events):
        """Problemas entre o que foi refeito aqui e o estado e os eventos gravados."""
        problems = []
        for entity in state["entities"]:
            name = entity["id"]
            for key, found in (("mind", self.minds[name]), ("target", self.targets[name]), ("alive", name in self.alive)):
                if entity[key] != found:
                    problems.append(f"{name}: {key} {entity[key]} differs from the independent replay {found}")
        recorded = [(e["tick"], e["type"], e["entity"], e.get("target")) for e in events
                    if e["type"] in ("targeted", "damaged", "respawned") and self.config[e["entity"]]]
        if recorded != self.events:
            first = next((i for i, pair in enumerate(zip(recorded, self.events)) if pair[0] != pair[1]), min(len(recorded), len(self.events)))
            problems.append(f"creature events differ from the independent replay at {first}: "
                            f"{recorded[first:first + 2]} x {self.events[first:first + 2]}")
        return problems
