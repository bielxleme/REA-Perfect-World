"""Validação independente dos contratos com a biblioteca Python `jsonschema` (MIT).

Não usa nada do código C#: confere os schemas 0.1.0 e 0.2.0, o veredito de cada fixture e, para os
resultados passados como argumento, o schema, o hash canônico e (0.2.0) as fórmulas EXPERIMENTAL de
nível e recursos, recalculadas aqui.

LOTE-038: números são lidos do texto JSON, sem passar por float. Um valor integral (1.0, 10e-1)
vira int; um não integral (1.5, 1e-400, 1.0000000000000000000000000001) vira Fraction e falha no
tipo "integer"; um valor gigantesco vira ±inf e falha no tipo e nos limites. Nada é arredondado.
"""
import hashlib
import json
import math
import os
import re
import sqlite3
import sys
from fractions import Fraction
from pathlib import Path

# Dependências instaladas com `pip --target` (um venv do Python da Store escapa do Job Object).
if os.environ.get("REA_PYDEPS"):
    sys.path.insert(0, os.environ["REA_PYDEPS"])

from jsonschema import Draft202012Validator  # noqa: E402
from referencing import Registry, Resource  # noqa: E402
from referencing.exceptions import NoSuchResource  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
NUMBER = re.compile(r"(-?)([0-9]+)(?:\.([0-9]+))?(?:[eE]([+-]?)([0-9]+))?")
MAX_DIGITS = 400  # muito além de Int64 (19 dígitos); acima disso o valor só precisa ser "grande demais"
SCHEMAS = {"0.1.0": ("scenario-0.1.schema.json", "result-0.1.schema.json"),
           "0.2.0": ("scenario-0.2.schema.json", "result-0.2.schema.json"),
           "0.3.0": ("scenario-0.3.schema.json", "result-0.3.schema.json"),
           "0.4.0": ("scenario-0.4.schema.json", "result-0.4.schema.json"),
           "0.5.0": ("scenario-0.5.schema.json", "result-0.5.schema.json"),
           "0.6.0": ("scenario-0.6.schema.json", "result-0.6.schema.json"),
           "0.7.0": ("scenario-0.7.schema.json", "result-0.7.schema.json"),
           "0.8.0": ("scenario-0.8.schema.json", "result-0.8.schema.json"),
           "0.9.0": ("scenario-0.9.schema.json", "result-0.9.schema.json"),
           "0.10.0": ("scenario-0.10.schema.json", "result-0.10.schema.json"),
           "0.11.0": ("scenario-0.11.schema.json", "result-0.11.schema.json"),
           "0.12.0": ("scenario-0.12.schema.json", "result-0.12.schema.json"),
           "0.13.0": ("scenario-0.13.schema.json", "result-0.13.schema.json"),
           "0.14.0": ("scenario-0.14.schema.json", "result-0.14.schema.json"),
           "0.15.0": ("scenario-0.15.schema.json", "result-0.15.schema.json"),
           "0.16.0": ("scenario-0.16.schema.json", "result-0.16.schema.json"),
           "0.17.0": ("scenario-0.17.schema.json", "result-0.17.schema.json"),
           "0.18.0": ("scenario-0.18.schema.json", "result-0.18.schema.json")}


def no_remote(uri):
    raise NoSuchResource(ref=uri)


def reject_duplicates(pairs):
    document = dict(pairs)
    if len(document) != len(pairs):
        raise ValueError("duplicate key")
    return document


def reject_constant(name):
    raise ValueError(f"non-standard constant {name}")


def exact_number(text):
    """Valor exato de um número JSON: int se integral, Fraction se não, ±inf se grande demais."""
    match = NUMBER.fullmatch(text)
    if not match:
        raise ValueError(f"invalid number {text!r}")
    sign, whole, fraction, exponent_sign, exponent = match.groups()
    fraction = fraction or ""
    digits = (whole + fraction).lstrip("0")
    if not digits:
        return 0
    trimmed = digits.rstrip("0")
    exponent = (exponent or "0").lstrip("0") or "0"
    negative = sign == "-"
    if len(exponent) > 15:  # |expoente| >= 10^15: nenhum documento de 1 MiB o compensa
        if exponent_sign == "-":
            return Fraction(-1 if negative else 1, 10 ** 30)  # não integral; magnitude irrelevante
        return float("-inf") if negative else float("inf")
    shift = int(exponent) * (-1 if exponent_sign == "-" else 1) - len(fraction) + (len(digits) - len(trimmed))
    if shift >= 0:
        if len(trimmed) + shift > MAX_DIGITS:
            return float("-inf") if negative else float("inf")
        value = int(trimmed) * 10 ** shift
    else:
        if len(trimmed) > MAX_DIGITS + 10 or -shift > MAX_DIGITS + 10:
            return Fraction(-1 if negative else 1, 10 ** 30)  # não integral e fora de qualquer limite
        value = Fraction(int(trimmed), 10 ** -shift)
    return -value if negative else value


def exact_integer(text):
    return exact_number(text)


def loads(text):
    return json.loads(text, object_pairs_hook=reject_duplicates, parse_constant=reject_constant,
                      parse_float=exact_number, parse_int=exact_integer)


def load(path):
    return loads(path.read_text(encoding="utf-8"))


def validator(name, references=()):
    """Valida um contrato; ``references`` são outros schemas locais citados por $ref (nada é baixado)."""
    schema = load(ROOT / "contracts" / name)
    Draft202012Validator.check_schema(schema)
    registry = Registry(retrieve=no_remote)
    for other in references:
        document = load(ROOT / "contracts" / other)
        registry = registry.with_resource(document["$id"], Resource.from_contents(document))
    return Draft202012Validator(schema, registry=registry)


def save_validator():
    """Validador de cada versão de rea.save."""
    return {"0.1.0": validator("save-0.1.schema.json", ("scenario-0.2.schema.json", "result-0.2.schema.json")),
            "0.2.0": validator("save-0.2.schema.json", ("scenario-0.3.schema.json", "result-0.3.schema.json")),
            "0.3.0": validator("save-0.3.schema.json", ("scenario-0.4.schema.json", "result-0.4.schema.json")),
            "0.4.0": validator("save-0.4.schema.json", ("scenario-0.5.schema.json", "result-0.5.schema.json")),
            "0.5.0": validator("save-0.5.schema.json", ("scenario-0.6.schema.json", "result-0.6.schema.json")),
            "0.6.0": validator("save-0.6.schema.json", ("scenario-0.7.schema.json", "result-0.7.schema.json")),
            "0.7.0": validator("save-0.7.schema.json", ("scenario-0.8.schema.json", "result-0.8.schema.json")),
            "0.8.0": validator("save-0.8.schema.json", ("scenario-0.9.schema.json", "result-0.9.schema.json")),
            "0.9.0": validator("save-0.9.schema.json", ("scenario-0.10.schema.json", "result-0.10.schema.json")),
            "0.10.0": validator("save-0.10.schema.json", ("scenario-0.11.schema.json", "result-0.11.schema.json")),
            "0.11.0": validator("save-0.11.schema.json", ("scenario-0.12.schema.json", "result-0.12.schema.json")),
            "0.12.0": validator("save-0.12.schema.json", ("scenario-0.13.schema.json", "result-0.13.schema.json")),
            "0.13.0": validator("save-0.13.schema.json", ("scenario-0.14.schema.json", "result-0.14.schema.json")),
            "0.14.0": validator("save-0.14.schema.json", ("scenario-0.15.schema.json", "result-0.15.schema.json")),
            "0.15.0": validator("save-0.15.schema.json", ("scenario-0.16.schema.json", "result-0.16.schema.json")),
            "0.16.0": validator("save-0.16.schema.json", ("scenario-0.17.schema.json", "result-0.17.schema.json")),
            "0.17.0": validator("save-0.17.schema.json", ("scenario-0.18.schema.json", "result-0.18.schema.json"))}


# --- Persistência (B3): lê o arquivo SQLite sem o código C#. ---

APPLICATION_ID = 0x52454153


def check_save_file(path, schema):
    """Identidade, esquema, integridade, SHA-256, contrato e fórmulas de cada revisão gravada."""
    failures, checks = [], 1
    connection = sqlite3.connect(f"{path.resolve().as_uri()}?mode=ro", uri=True)
    try:
        identity = tuple(connection.execute(f"PRAGMA {name}").fetchone()[0]
                         for name in ("application_id", "user_version", "integrity_check"))
        if identity != (APPLICATION_ID, 2, "ok"):
            return [f"{path.name}: unexpected identity or integrity {identity}"], checks
        rows = connection.execute("SELECT slot, revision, payload, sha256 FROM saves ORDER BY slot, revision").fetchall()
    finally:
        connection.close()
    checks += 1
    if not rows:
        failures.append(f"{path.name}: no revisions")
    for slot, revision, payload, digest in rows:
        label = f"{path.name}[{slot}@{revision}]"
        checks += 3
        if hashlib.sha256(payload).hexdigest() != digest:
            failures.append(f"{label}: sha256 differs")
            continue
        document = loads(payload.decode("utf-8"))
        version = document.get("version") if isinstance(document, dict) else None
        if version not in schema or not schema[version].is_valid(document):
            failures.append(f"{label}: does not match rea.save {version}")
            continue
        if version in ("0.2.0", "0.3.0", "0.4.0", "0.5.0", "0.6.0", "0.7.0", "0.8.0", "0.9.0", "0.10.0", "0.11.0", "0.12.0", "0.13.0", "0.14.0", "0.15.0", "0.16.0", "0.17.0"):
            found, counted, historical = check_spatial_save(document)
            failures += [f"{label}: {problem}" for problem in found]
            if historical:
                print(f"HISTORICAL {label}: accepted only by the LOTE055-A rules (no edge recovery)")
            checks += counted
            continue
        state = document["state"]
        ticks = [event["tick"] for event in document["events"]]
        if ticks != sorted(ticks) or (ticks and ticks[-1] > state["tick"]) or state["tick"] > len(document["scenario"]["commands"]):
            failures.append(f"{label}: tick or event order")
        if document["formulas"]["formulas"] == "rea.synthetic.basic":
            for entity in state["entities"]:
                checks += 1
                failures += [f"{label}: {problem}" for problem in check_basic(entity)]
    return failures, checks


# --- Fórmulas rea.synthetic.basic 1.0.0, reescritas aqui a partir da especificação (não do C#). ---

def icbrt(n):
    """Maior r com r**3 <= n, por Newton inteiro."""
    if n < 2:
        return n
    r = 1 << ((n.bit_length() + 2) // 3)
    while True:
        s = (2 * r + n // (r * r)) // 3
        if s >= r:
            break
        r = s
    while r ** 3 > n:
        r -= 1
    while (r + 1) ** 3 <= n:
        r += 1
    return r


def basic_level(experience):
    return icbrt(experience // 100) + 1


def check_basic(entity):
    """Nível, XP e recursos de uma entidade conforme rea.synthetic.basic 1.0.0."""
    problems = []
    level, experience = int(entity["level"]), int(entity["experience"])
    if level != basic_level(experience):
        problems.append(f"{entity['id']}: level {level} differs from {basic_level(experience)} for XP {experience}")
    if not 100 * (level - 1) ** 3 <= experience < 100 * level ** 3:
        problems.append(f"{entity['id']}: XP {experience} outside the thresholds of level {level}")
    a = entity["attributes"]
    if entity["maxHealth"] != 50 + 10 * a["vitality"] + 5 * (level - 1):
        problems.append(f"{entity['id']}: maxHealth differs from 50 + 10*VIT + 5*(L-1)")
    if entity["maxEnergy"] != 20 + 5 * a["intellect"] + 2 * (level - 1):
        problems.append(f"{entity['id']}: maxEnergy differs from 20 + 5*INT + 2*(L-1)")
    base_attack = 2 * a["strength"] + a["agility"] + (level - 1)
    # Com efeitos temporários (LOTE-047-B), quem confere ataque e defesa é o replay de validate_abilities.
    if not entity.get("effects") and (entity["attack"] < base_attack or entity["defense"] < a["vitality"] + a["agility"]):
        problems.append(f"{entity['id']}: attack or defense below the formula without equipment")
    if not 0 <= entity["health"] <= entity["maxHealth"] or not 0 <= entity["energy"] <= entity["maxEnergy"]:
        problems.append(f"{entity['id']}: resource outside [0, max]")
    if entity["alive"] != (entity["health"] > 0):
        problems.append(f"{entity['id']}: alive flag disagrees with health")
    return problems


# --- Movimento 0.3.0 (LOTE-045-A), reescrito aqui a partir da especificação (não do C#). ---

UNIT, RATE, MASK = 1_000_000, 30, 2 ** 64 - 1
# A tabela é recalculada com seno em ponto flutuante: o erro (1e-16) não alcança o arredondamento em 10^6.
QUARTER = [round(math.sin(math.pi * k / 128) * UNIT) for k in range(65)]
PLACE = ("x", "y", "z", "restX", "restY", "heading", "moving", "speed", "readyAt")
PLACE_PHYSICS = (*PLACE, "vz", "grounded")
SUB_STEP = 250_000  # LOTE-045-B: maior avanço horizontal avaliado de uma vez
# LOTE-047-A: o que interrompe uma ordem de ataque, e o motivo que fica no evento.
MANUAL = {"steer": "moved", "wander": "moved", "stop": "stopped", "jump": "jumped", "cancel": "cancelled"}


def sine(angle):
    angle %= 256
    half = QUARTER[angle % 128] if angle % 128 <= 64 else QUARTER[128 - angle % 128]
    return half if angle < 128 else -half


class Random:
    """SplitMix64 com rejeição."""

    def __init__(self, state):
        self.state = state

    def below(self, bound):
        while True:
            self.state = (self.state + 0x9E3779B97F4A7C15) & MASK
            z = self.state
            z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & MASK
            z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & MASK
            z ^= z >> 31
            if z < MASK - MASK % bound:
                return z % bound


def start_bodies(scenario):
    physics = scenario.get("physics")
    bodies = {e["id"]: dict(x=e["x"], y=e["y"], z=0, restX=0, restY=0, heading=0, moving=False, speed=e["speed"], readyAt=0)
              for e in sorted(scenario["entities"], key=lambda e: e["id"])}  # o Core ordena por id
    if physics:
        for body in bodies.values():
            body.update(z=support(scenario["terrain"], physics, body["x"], body["y"]), vz=0, grounded=True)
    return bodies


# --- Terreno e física 0.4.0 (LOTE-045-B), reescritos aqui a partir da especificação (não do C#). ---

def height_at(surface, c):
    low, high = (surface["x0"], surface["x1"]) if surface["axis"] == "x" else (surface["y0"], surface["y1"])
    return surface["h0"] + (surface["h1"] - surface["h0"]) * (c - low) // (high - low)


def covers(surface, physics, x, y):
    """O retângulo da superfície sob a base do corpo, ou None se só se tocam."""
    r = physics["radius"]
    xa, xb = max(x - r, surface["x0"]), min(x + r, surface["x1"])
    ya, yb = max(y - r, surface["y0"]), min(y + r, surface["y1"])
    return None if xa >= xb or ya >= yb else (xa, xb, ya, yb)


def surface_top(surface, area):
    xa, xb, ya, yb = area
    if surface["axis"] == "x":
        return max(height_at(surface, xa), height_at(surface, xb))
    if surface["axis"] == "y":
        return max(height_at(surface, ya), height_at(surface, yb))
    return surface["h0"]


def support(terrain, physics, x, y):
    best = terrain["base"]
    for surface in terrain["surfaces"]:
        area = covers(surface, physics, x, y)
        if area:
            best = max(best, surface_top(surface, area))
    return best


def steep(surface, physics):
    if surface["axis"] == "none":
        return False
    length = surface["x1"] - surface["x0"] if surface["axis"] == "x" else surface["y1"] - surface["y0"]
    return abs(surface["h1"] - surface["h0"]) * 1000 > physics["maxGradient"] * length


def blocked(terrain, physics, x, y, z):
    if terrain["base"] - z > physics["stepUp"]:
        return True
    for surface in terrain["surfaces"]:
        area = covers(surface, physics, x, y)
        if area and surface_top(surface, area) - z > (0 if steep(surface, physics) else physics["stepUp"]):
            return True
    return False


def is_free(scenario, bodies, alive, name, x, y, z):
    world, physics = scenario["world"], scenario["physics"]
    if not (UNIT // 2 <= x <= world["width"] * UNIT - UNIT // 2 and UNIT // 2 <= y <= world["height"] * UNIT - UNIT // 2):
        return False
    if blocked(scenario["terrain"], physics, x, y, z):
        return False
    r = physics["radius"]
    # LOTE-049-A (0.12.0): o corpo de um NPC bloqueia como o de uma entidade viva
    if any(abs(n["x"] - x) < 2 * r and abs(n["y"] - y) < 2 * r for n in scenario.get("lore", {}).get("npcs", ())):
        return False
    return not any(other != name and other in alive and abs(b["x"] - x) < 2 * r and abs(b["y"] - y) < 2 * r
                   for other, b in bodies.items())


def reach(scenario, bodies, alive, name, start, goal, along_x, other, z):
    """O ponto livre mais distante de ``start`` rumo a ``goal`` (bisseção inteira, como na especificação)."""
    def free(at):
        return is_free(scenario, bodies, alive, name, *((at, other) if along_x else (other, at)), z)
    if free(goal):
        return goal
    sign = 1 if goal > start else -1
    low, high = 0, abs(goal - start)
    while high - low > 1:
        middle = (low + high) // 2
        if free(start + sign * middle):
            low = middle
        else:
            high = middle
    return start + sign * low


def step_physics(scenario, bodies, alive, name):
    """Um tick de um corpo: andar em sub-passos (terreno, entidades, bordas), depois a gravidade."""
    physics, terrain = scenario["physics"], scenario["terrain"]
    body = bodies[name]
    if body["moving"] and body["speed"]:
        ux, uy = sine(body["heading"] + 64), sine(body["heading"])
        moves, rests = {}, {}
        for axis, rest, push in (("x", "restX", body["speed"] * ux), ("y", "restY", body["speed"] * uy)):
            moves[axis], rests[rest] = divmod(body[rest] + push, RATE * UNIT)
        steps = max(1, -(-max(abs(moves["x"]), abs(moves["y"])) // SUB_STEP))
        x, y, z, vz, grounded = body["x"], body["y"], body["z"], body["vz"], body["grounded"]
        stuck = {"x": False, "y": False}
        k = 1
        while k <= steps and not (stuck["x"] and stuck["y"]):
            goal_x, goal_y = body["x"] + moves["x"] * k // steps, body["y"] + moves["y"] * k // steps
            if not stuck["x"] and goal_x != x:
                reached = reach(scenario, bodies, alive, name, x, goal_x, True, y, z)
                stuck["x"], x = reached != goal_x, reached
            if not stuck["y"] and goal_y != y:
                reached = reach(scenario, bodies, alive, name, y, goal_y, False, x, z)
                stuck["y"], y = reached != goal_y, reached
            under = support(terrain, physics, x, y)
            if grounded:
                if under >= z - physics["stepDown"]:
                    z = under
                else:
                    grounded, vz = False, 0
            elif under > z:
                z = under
            k += 1
        body.update(x=x, y=y, z=z, vz=vz, grounded=grounded,
                    restX=0 if stuck["x"] else rests["restX"], restY=0 if stuck["y"] else rests["restY"])
    if not body["grounded"]:
        vz = max(body["vz"] - physics["gravity"], -physics["maxFall"])
        target = body["z"] + vz
        under = support(terrain, physics, body["x"], body["y"])
        if target <= under and vz <= 0:
            body.update(z=under, vz=0, grounded=True)
        else:
            body.update(z=max(target, under), vz=vz)


def autonomy_of(scenario, bodies, random, state=None):
    """LOTE-046-C: o comportamento das criaturas de um cenário 0.5.0 ou 0.6.0, do início ou de uma origem gravada; senão, None.
    LOTE-047-A: no 0.6.0 (``attacks``), com as fases de ataque e as ordens. LOTE-047-B: no 0.7.0 (``abilities``), tudo."""
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    if "abilities" in scenario:
        import validate_abilities
        import validate_items
        alive = set(bodies) if state is None else {e["id"] for e in state["entities"] if e["alive"]}
        replay = validate_abilities.Casting if isinstance(scenario["items"], list) else validate_items.Carrying  # LOTE-048-A: 0.8.0
        if "loot" in scenario:  # LOTE-048-B: 0.9.0
            import validate_loot
            replay = validate_loot.Looting
        if "lore" in scenario:  # LOTE-049-A: 0.12.0
            import validate_quests
            replay = validate_quests.Questing
        if "vitality" in scenario:  # LOTE-050-A: 0.13.0
            import validate_vitality
            replay = validate_vitality.Reviving
        if "trainer" in scenario:  # LOTE052: 0.14.0
            import validate_trainer
            replay = validate_trainer.Teaching
        if "merchant" in scenario:  # LOTE053: 0.15.0
            import validate_merchant
            replay = validate_merchant.Trading
        if "travel" in scenario:  # LOTE055-A: 0.16.0; LOTE058-A: 0.17.0
            import validate_travel
            replay = validate_travel.Travelling
        if "crafting" in scenario:  # LOTE060-A: 0.18.0
            import validate_crafting
            replay = validate_crafting.Crafting
        return replay(scenario, bodies, alive, Random(random), state)
    if "attacks" in scenario:
        import validate_combat
        if state is None:
            return validate_combat.Fighting(scenario, bodies, set(bodies), Random(random))
        return validate_combat.Fighting(scenario, bodies, {e["id"] for e in state["entities"] if e["alive"]}, Random(random),
                                        *({e["id"]: e[key] for e in state["entities"]} for key in ("mind", "target", "fighter")))
    if not any("behavior" in e for e in scenario["entities"]):
        return None
    import validate_behaviour
    if state is None:
        return validate_behaviour.Autonomy(scenario, bodies, set(bodies), Random(random))
    return validate_behaviour.Autonomy(scenario, bodies, {e["id"] for e in state["entities"] if e["alive"]}, Random(random),
                                       {e["id"]: e["mind"] for e in state["entities"]}, {e["id"]: e["target"] for e in state["entities"]})


def replay_motion(scenario, bodies, tick, random, commands, until, events, alive=None, auto=None):
    """Posições, direções, intervalos e gerador no tick ``until``; as mortes vêm dos eventos do resultado."""
    problems, random = [], Random(random)
    chosen = {(e["tick"], e["entity"]): e["target"] for e in events if e["type"] == "targeted"}
    if auto:
        auto.random, alive = random, auto.alive
        auto.load(events)
    settings, world = scenario["simulation"], scenario["world"]
    ranges = {s["id"]: s["range"] for s in scenario["skills"] if s["kind"] == "damage"}
    deaths, hits = {}, {}
    for event in events:
        if event["type"] == "defeated":
            deaths.setdefault(event["tick"], set()).add(event["entity"])
        elif event["type"] == "damaged":
            hits[event["tick"], event["entity"]] = event["target"]
    pending = list(reversed(commands))
    physics = scenario.get("physics")
    alive = set(bodies) if alive is None else alive
    combat = auto if "attacks" in scenario else None
    while tick < until:
        while pending and pending[-1]["tick"] == tick:
            command = pending.pop()
            if hasattr(auto, "command"):  # LOTE-047-B
                problems += auto.command(tick, command)
                continue
            kind, name = command["type"], command["entity"]
            body = bodies[name]
            if combat and kind in MANUAL:
                combat.interrupt(tick, name, MANUAL[kind])
            if combat and kind == "attack":
                problems += combat.order(tick, name, command["attack"])
            elif combat and kind == "cancel":
                pass  # já interrompido acima
            elif combat and kind in ("target", "target-nearest"):
                combat.retarget(tick, name, command.get("target") or (chosen.get((tick + 1, name)) or combat.targets[name]))
            elif kind == "steer":
                body.update(heading=command["heading"], moving=True)
            elif kind == "stop":
                body["moving"] = False
            elif kind == "jump":
                if not body["grounded"]:
                    problems.append(f"{name} jumped in the air at {tick}")
                body.update(vz=physics["jumpSpeed"], grounded=False)
            elif kind == "wander":
                body.update(heading=random.below(256), moving=True)
            elif kind in ("target", "target-nearest"):
                if auto:
                    auto.targets[name] = command.get("target") or chosen[tick + 1, name]
            else:
                if tick < body["readyAt"]:
                    problems.append(f"{name} acted at {tick}, before {body['readyAt']}")
                body["readyAt"] = tick + settings["recovery"]
                reach = 1 if kind == "attack" else ranges.get(command.get("skill"))
                if reach is not None:
                    random.below(1)  # a variação do dano do rea.synthetic.basic tem um só valor
                    target = bodies[hits[tick + 1, name]]
                    limit = reach * UNIT + settings["reach"]
                    if sum((body[axis] - target[axis]) ** 2 for axis in "xyz") > limit ** 2:
                        problems.append(f"{name} hit out of range at {tick}")
                    if combat and not combat.can_hit(body, target, limit):
                        problems.append(f"{name} cast without sight at {tick}")
                    if auto:
                        auto.after_hit(tick, name, hits[tick + 1, name])
                    else:
                        for dead in deaths.get(tick + 1, ()):
                            bodies[dead]["moving"] = False
                            alive.discard(dead)
        if hasattr(auto, "expire"):
            auto.expire(tick)
        if combat:
            combat.resolve(tick)
        if auto:
            auto.think(tick)
        if combat:
            combat.pursue(tick)
        if physics:
            for name in bodies:
                step_physics(scenario, bodies, alive, name)
            bodies_to_move = ()
        else:
            bodies_to_move = bodies.values()
        for body in bodies_to_move:
            if body["moving"] and body["speed"]:
                for axis, rest, angle, side in (("x", "restX", body["heading"] + 64, "width"), ("y", "restY", body["heading"], "height")):
                    total = body[axis] * RATE * UNIT + body[rest] + body["speed"] * sine(angle)
                    body[axis], body[rest] = divmod(total, RATE * UNIT)
                    last = world[side] * UNIT - UNIT // 2
                    if body[axis] < UNIT // 2 or body[axis] >= last:
                        body[axis], body[rest] = (UNIT // 2 if body[axis] < last else last), 0
        tick += 1
        if hasattr(auto, "close"):  # LOTE-048-B: expiração e coleta automática no fim do tick
            auto.close(tick)
    if pending:
        problems.append(f"{len(pending)} commands out of order")
    return problems, random.state


def compare_motion(bodies, random, state, keys=PLACE):
    problems = [] if str(random) == state["random"] else ["random state differs from the independent replay"]
    for entity in state["entities"]:
        found = {key: entity[key] for key in keys}
        if found != bodies[entity["id"]]:
            problems.append(f"{entity['id']}: {found} differs from the independent replay {bodies[entity['id']]}")
    return problems


def check_field(scenario, result):
    """Refaz o movimento de um resultado 0.3.0 a partir do cenário."""
    bodies = start_bodies(scenario)
    auto = autonomy_of(scenario, bodies, scenario["seed"])
    problems, random = replay_motion(scenario, bodies, 0, scenario["seed"], scenario["commands"], scenario["ticks"], result["events"], auto=auto)
    if result["tick"] != scenario["ticks"]:
        problems.append("the result stops at another tick")
    if auto:
        problems += auto.compare(result, result["events"])
    return problems + compare_motion(bodies, random, result, PLACE_PHYSICS if scenario.get("physics") else PLACE)


def check_spatial_save(document):
    """Origem, comandos e estado de um save 0.2.0: a origem reproduzida precisa dar o estado.
    LOTE055-B-R3: se só isso falha num save 0.15.0, refaz uma vez pelas regras do LOTE055-A; o terceiro valor diz se foi assim que passou."""
    problems, checks = check_origin(document)
    found = check_replay(document)
    historical = bool(found) and not problems and document["version"] == "0.15.0" and not check_replay(document, without_recovery=True)
    return problems + ([] if historical else found), checks, historical


def check_origin(document):
    """O que não depende da reprodução."""
    origin, state = document["origin"], document["state"]
    problems, checks = [], 2
    keys = PLACE_PHYSICS if document["scenario"].get("physics") else PLACE
    bodies = {e["id"]: {key: e[key] for key in keys} for e in origin["entities"]}
    if document["segment"] == 0 and (origin["tick"] != 0 or (document["migratedFrom"] is None and bodies != start_bodies(document["scenario"]))):
        problems.append("the first segment does not start at the scenario")
    auto = autonomy_of(document["scenario"], bodies, int(origin["random"]), origin)
    if auto and document["segment"] == 0 and document["migratedFrom"] is None:
        initial = autonomy_of(document["scenario"], start_bodies(document["scenario"]), int(origin["random"]))
        if initial.minds != auto.minds:
            problems.append("the first segment does not start with the initial minds")
        if getattr(initial, "fighters", None) != getattr(auto, "fighters", None):
            problems.append("the first segment does not start without attacks")
        if getattr(initial, "sheet", None) != getattr(auto, "sheet", None):
            problems.append("the first segment does not start with the initial resources and abilities")
    for entity in [*origin["entities"], *state["entities"]]:
        checks += 1
        problems += check_basic(entity)
    return problems, checks


def check_replay(document, without_recovery=False):
    """Os comandos refeitos a partir da origem, contra o estado e os eventos gravados."""
    origin, state = document["origin"], document["state"]
    keys = PLACE_PHYSICS if document["scenario"].get("physics") else PLACE
    bodies = {e["id"]: {key: e[key] for key in keys} for e in origin["entities"]}
    auto = autonomy_of(document["scenario"], bodies, int(origin["random"]), origin)
    if without_recovery:
        auto.without_recovery = True
    try:
        problems, random = replay_motion(document["scenario"], bodies, origin["tick"], int(origin["random"]),
                                         document["commands"], state["tick"], document["events"],
                                         {e["id"] for e in origin["entities"] if e["alive"]}, auto)
    except LookupError as error:
        return [f"the replay looked for something that the save does not have: {error!r}"]
    problems += compare_motion(bodies, random, state, keys)
    if auto:
        problems += auto.compare(state, document["events"])
    return problems


def check_result(path, document, results):
    failures, checks = [], 1
    version = document.get("version") if isinstance(document, dict) else None
    if version not in results or not results[version].is_valid(document):
        return [f"{path.name}: result does not match the schema"], checks
    if document["status"] != "ok":
        return failures, checks
    checks += 1
    keys = ("tick", "entities", "events") if version == "0.1.0" else ("tick", "rules", "random", "entities", "events")
    if "drops" in document:  # LOTE-048-B: o chão faz parte do resultado, entre as entidades e os eventos
        keys = (*keys[:-1], "drops", "dropped", keys[-1])
    body = {key: document[key] for key in keys}
    canonical = json.dumps(body, separators=(",", ":"), ensure_ascii=True).encode("utf-8")
    if hashlib.sha256(canonical).hexdigest() != document["sha256"]:
        failures.append(f"{path.name}: sha256 differs from the independent computation")
    if version != "0.1.0":
        rules = document["rules"]
        if (rules["formulas"], rules["version"]) == ("rea.synthetic.basic", "1.0.0"):
            for entity in document["entities"]:
                checks += 1
                failures += [f"{path.name}: {problem}" for problem in check_basic(entity)]
        ticks = [event["tick"] for event in document["events"]]
        checks += 1
        if ticks != sorted(ticks) or (ticks and ticks[-1] > document["tick"]):
            failures.append(f"{path.name}: event ticks out of order")
    return failures, checks


def main(arguments):
    saves = [Path(a) for a in arguments if a.endswith(".db")]
    arguments = [a for a in arguments if not a.endswith(".db")]
    scenarios = {version: validator(names[0]) for version, names in SCHEMAS.items()}
    results = {version: validator(names[1]) for version, names in SCHEMAS.items()}
    failures, checks = [], 2 * len(SCHEMAS)
    for fixture in load(ROOT / "fixtures" / "index.json")["fixtures"]:
        checks += 1
        try:
            document = load(ROOT / "fixtures" / fixture["file"])
            version = document.get("version") if isinstance(document, dict) else None
            schema = scenarios.get(version, scenarios["0.1.0"])  # versão desconhecida: a 0.1.0 recusa
            verdict = "accepted" if schema.is_valid(document) else "schema"
        except ValueError:
            verdict = "syntax"
        layer = fixture.get("layer")
        expected = layer if layer in ("schema", "syntax") else "accepted"  # semântica é do Core
        if verdict != expected:
            failures.append(f"{fixture['file']}: expected {expected}, got {verdict}")

    goldens = sorted((ROOT / "fixtures" / "valid").glob("*.result.json"))
    for path in [*goldens, *map(Path, arguments)]:
        found, counted = check_result(path, load(path), results)
        failures += found
        checks += counted
        if path in goldens and not found and load(path).get("version") in ("0.3.0", "0.4.0", "0.5.0", "0.6.0", "0.7.0", "0.8.0", "0.9.0", "0.10.0", "0.11.0", "0.12.0", "0.13.0", "0.14.0", "0.15.0", "0.16.0", "0.17.0", "0.18.0"):
            checks += 1
            scenario = load(path.with_name(path.name.replace(".result.json", ".json")))
            failures += [f"{path.name}: {problem}" for problem in check_field(scenario, load(path))]
            if "crafting" in scenario:  # LOTE060-A: a regra anti-arbitragem, refeita à parte
                import validate_crafting
                checks += 1
                failures += [f"{path.name}: {problem}" for problem in validate_crafting.economy(scenario)]

    schema = save_validator()
    checks += len(schema)
    for path in saves:
        found, counted = check_save_file(path, schema)
        failures += found
        checks += counted

    for failure in failures:
        print(f"FAIL {failure}")
    print(f"independent contract validation: {checks - len(failures)}/{checks} checks passed")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
