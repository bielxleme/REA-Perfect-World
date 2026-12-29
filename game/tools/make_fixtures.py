"""Gera as fixtures sintéticas. Rode só para mudar o conjunto; os arquivos são versionados.

Sem argumentos, regrava os cenários e index.json. `--golden <dotnet> <nome>...` grava valid/<nome>.result.json com a saída do
Rea.Headless já compilado (LOTE058-A).
"""
import copy
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent / "fixtures"
BASE = {
    "contract": "rea.scenario", "version": "0.1.0", "synthetic": True, "seed": 20261217,
    "world": {"width": 5, "height": 5},
    "entities": [{"id": "hero", "x": 0, "y": 0}, {"id": "dummy", "x": 4, "y": 4}],
    "commands": [
        {"type": "move", "entity": "hero", "dx": 1, "dy": 1},
        {"type": "wander", "entity": "dummy"},
        {"type": "move", "entity": "hero", "dx": 0, "dy": 0},
        {"type": "wander", "entity": "dummy"},
        {"type": "wander", "entity": "hero"},
    ],
}


def changed(edit):
    document = copy.deepcopy(BASE)
    edit(document)
    return json.dumps(document, indent=2) + "\n"


def main():
    for folder in ("valid", "invalid"):
        (ROOT / folder).mkdir(parents=True, exist_ok=True)
    index = []

    def add(name, text, code=None, layer=None):
        file = f"{'invalid' if code else 'valid'}/{name}.json"
        (ROOT / file).write_text(text, encoding="utf-8", newline="\n")
        index.append({"file": file, **({"code": code, "layer": layer} if code else {})})

    add("walk", changed(lambda d: None))
    add("no-commands", changed(lambda d: d.update(commands=[])))
    add("integral-float", changed(lambda d: d["world"].update(width=5.0)))

    for name, edit in {
        "not-synthetic": lambda d: d.update(synthetic=False),
        "wrong-version": lambda d: d.update(version="0.2.0"),
        "unknown-field": lambda d: d.update(extra=1),
        "missing-seed": lambda d: d.pop("seed"),
        "negative-seed": lambda d: d.update(seed=-1),
        "seed-above-int64": lambda d: d.update(seed=2 ** 63),
        "fractional-x": lambda d: d["entities"][0].update(x=0.5),
        "string-width": lambda d: d["world"].update(width="5"),
        "bad-id": lambda d: d["entities"][0].update(id="Hero"),
        "id-trailing-newline": lambda d: d["entities"][0].update(id="hero\n"),
        "no-entities": lambda d: d.update(entities=[]),
        "step-too-long": lambda d: d["commands"][0].update(dx=2),
        "unknown-command": lambda d: d["commands"][0].update(type="teleport"),
        "wander-with-step": lambda d: d["commands"][1].update(dx=1),
    }.items():
        add(name, changed(edit), "SCHEMA", "schema")

    for name, code, edit in (
        ("duplicate-entity", "DUPLICATE_ENTITY", lambda d: d["entities"][1].update(id="hero")),
        ("entity-outside-world", "ENTITY_OUT_OF_BOUNDS", lambda d: d["entities"][1].update(x=5)),
        ("unknown-entity", "UNKNOWN_ENTITY", lambda d: d["commands"][0].update(entity="ghost")),
        ("leaves-world", "MOVE_OUT_OF_BOUNDS", lambda d: d["commands"][0].update(dx=-1)),
    ):
        add(name, changed(edit), code, "semantic")

    base = changed(lambda d: None)
    add("duplicate-key", base.replace('"seed": 20261217,', '"seed": 1,\n  "seed": 20261217,'), "MALFORMED_JSON", "syntax")
    add("cut-short", base[:40], "MALFORMED_JSON", "syntax")
    add("nan", base.replace('"seed": 20261217', '"seed": NaN'), "MALFORMED_JSON", "syntax")
    add("trailing-comma", base.replace('"height": 5', '"height": 5,'), "MALFORMED_JSON", "syntax")

    # LOTE-038: inteiros exatos. O texto do número é escrito à mão; nenhum float participa.
    def number(field, text):
        old = '"seed": 20261217' if field == "seed" else '"width": 5'
        return base.replace(old, f'"{field}": {text}', 1)

    add("seed-int64-max", number("seed", "9223372036854775807"))
    add("seed-int64-max-integral-fraction", number("seed", "9223372036854775807.000"))
    add("integral-exponent", number("width", "50e-1"))
    add("integral-exponent-upper", number("width", "0.5E1"))
    for name, field, text in (
        ("high-precision-fraction", "width", "5.0000000000000000000000000001"),
        ("very-high-precision-fraction", "width", "5.00000000000000000000000000000000000000000000000001"),
        ("tiny-exponent", "width", "1e-400"),
        ("huge-exponent", "seed", "1e400"),
        ("giant-exponent", "seed", "1e99999999999999999999"),
        ("seed-int64-max-plus-half", "seed", "9223372036854775807.5"),
        ("seed-int64-max-plus-one", "seed", "9223372036854775808"),
        ("seed-int64-max-plus-one-exponent", "seed", "9.223372036854775808e18"),
        ("seed-many-digits", "seed", "1" + "0" * 5000),
    ):
        add(name, number(field, text), "SCHEMA", "schema")

    v2(add)
    v3(add)
    v4(add)
    v5(add)
    v6(add)
    v7(add)
    v8(add)
    v9(add)
    v10(add)
    v11(add)
    v12(add)
    v13(add)
    v14(add)
    v15(add)
    v16(add)
    v17(add)
    v18(add)
    demo()

    (ROOT / "index.json").write_text(json.dumps({"fixtures": index}, indent=2) + "\n", encoding="utf-8", newline="\n")


# --- Contrato 0.2.0 (B2). Valores sintéticos; nenhum nome, número ou regra do PW. ---

BASE2 = {
    "contract": "rea.scenario", "version": "0.2.0", "synthetic": True, "seed": 20261217,
    "world": {"width": 8, "height": 8},
    "rules": {"formulas": "rea.synthetic.basic", "version": "1.0.0"},
    "skills": [
        {"id": "strike", "kind": "damage", "power": 150, "cost": 5, "range": 1},
        {"id": "bolt", "kind": "damage", "power": 900, "cost": 8, "range": 4},
        {"id": "mend", "kind": "heal", "power": 100, "cost": 6, "range": 0},
    ],
    "items": [
        {"id": "short-blade", "slot": "weapon", "level": 1, "effects": {"attack": 6, "strength": 1}},
        {"id": "padded-vest", "slot": "armor", "level": 1, "effects": {"defense": 4, "vitality": 2}},
        {"id": "lucky-charm", "slot": "accessory", "level": 2, "effects": {"agility": 2, "intellect": 2}},
        {"id": "tonic", "slot": "consumable", "level": 1, "effects": {"health": 40, "energy": 10}},
    ],
    "entities": [
        {"id": "hero", "kind": "character", "x": 1, "y": 1, "experience": "0",
         "attributes": {"strength": 5, "vitality": 4, "agility": 3, "intellect": 3},
         "skills": ["strike", "bolt", "mend"], "inventory": ["short-blade", "padded-vest", "lucky-charm", "tonic", "tonic"]},
        {"id": "slime-a", "kind": "creature", "x": 2, "y": 2, "experience": "0",
         "attributes": {"strength": 2, "vitality": 1, "agility": 1, "intellect": 0},
         "skills": [], "inventory": [], "reward": "120"},
        {"id": "slime-b", "kind": "creature", "x": 6, "y": 6, "experience": "0",
         "attributes": {"strength": 3, "vitality": 2, "agility": 1, "intellect": 0},
         "skills": [], "inventory": [], "reward": "700"},
    ],
    # Roteiro: equipa, mira, troca golpes, cura, derrota slime-a com "bolt" (nível 2), equipa o
    # amuleto, usa tônico, tira a arma, mira slime-b, aproxima-se e o derrota (nível 3), vaga.
    "commands": [
        {"type": "equip", "entity": "hero", "item": "short-blade"},
        {"type": "equip", "entity": "hero", "item": "padded-vest"},
        {"type": "target-nearest", "entity": "hero"},
        {"type": "attack", "entity": "hero"},
        {"type": "target", "entity": "slime-a", "target": "hero"},
        {"type": "attack", "entity": "slime-a"},
        {"type": "cast", "entity": "hero", "skill": "mend"},
        {"type": "cast", "entity": "hero", "skill": "bolt"},
        {"type": "equip", "entity": "hero", "item": "lucky-charm"},
        {"type": "use", "entity": "hero", "item": "tonic"},
        {"type": "unequip", "entity": "hero", "slot": "weapon"},
        {"type": "target-nearest", "entity": "hero"},
        {"type": "move", "entity": "hero", "dx": 1, "dy": 1},
        {"type": "cast", "entity": "hero", "skill": "bolt"},
        {"type": "wander", "entity": "hero"},
    ],
}


def changed2(edit):
    document = copy.deepcopy(BASE2)
    edit(document)
    return json.dumps(document, indent=2) + "\n"


def hero(document):
    return document["entities"][0]


def insert(*commands):
    return lambda d: d.update(commands=[*commands, *d["commands"]])


def huge_experience(document):
    hero(document).update(experience="1" + "0" * 30)
    document["commands"] = [
        {"type": "equip", "entity": "hero", "item": "lucky-charm"},
        {"type": "target-nearest", "entity": "hero"},
        {"type": "attack", "entity": "hero"},
    ]


def int64_boundaries(document):
    document["items"][3]["effects"].update(health=2 ** 63 - 1, energy=2 ** 63 - 1)
    document["skills"].append({"id": "costly", "kind": "damage", "power": 1, "cost": 2 ** 63 - 1, "range": 0})


def v2(add):
    add("battle", changed2(lambda d: None))
    add("battle-integral-power", changed2(lambda d: None).replace('"power": 900', '"power": 9e2', 1))
    add("battle-huge-experience", changed2(huge_experience))
    add("battle-int64-boundaries", changed2(int64_boundaries))

    for name, edit in {
        "v2-character-with-reward": lambda d: hero(d).update(reward="5"),
        "v2-creature-without-reward": lambda d: d["entities"][1].pop("reward"),
        "v2-experience-number": lambda d: hero(d).update(experience=0),
        "v2-experience-leading-zero": lambda d: hero(d).update(experience="01"),
        "v2-experience-too-long": lambda d: hero(d).update(experience="1" * 1001),
        "v2-attribute-above-int64": lambda d: hero(d)["attributes"].update(strength=2 ** 63),
        "v2-attribute-negative": lambda d: hero(d)["attributes"].update(vitality=-1),
        "v2-fractional-power": lambda d: d["skills"][0].update(power=150.5),
        "v2-unknown-command": lambda d: d["commands"][0].update(type="teleport"),
        "v2-unequip-consumable": lambda d: d["commands"][10].update(slot="consumable"),
        "v2-unknown-effect": lambda d: d["items"][0]["effects"].update(mana=1),
        "v2-bad-formula-version": lambda d: d["rules"].update(version="1.0"),
        "v2-missing-rules": lambda d: d.pop("rules"),
    }.items():
        add(name, changed2(edit), "SCHEMA", "schema")

    base = changed2(lambda d: None)
    add("v2-high-precision-power", base.replace('"power": 900', '"power": 900.0000000000000000000000000001', 1), "SCHEMA", "schema")
    add("v2-tiny-exponent-cost", base.replace('"cost": 5', '"cost": 5e-400', 1), "SCHEMA", "schema")
    add("v2-duplicate-key", base.replace('"seed": 20261217,', '"seed": 1,\n  "seed": 20261217,'), "MALFORMED_JSON", "syntax")

    use_tonic = {"type": "use", "entity": "hero", "item": "tonic"}
    for name, code, edit in (
        ("v2-unknown-formulas", "UNKNOWN_FORMULAS", lambda d: d["rules"].update(formulas="rea.synthetic.other")),
        ("v2-unknown-formula-version", "UNKNOWN_FORMULAS", lambda d: d["rules"].update(version="9.0.0")),
        ("v2-duplicate-skill", "DUPLICATE_SKILL", lambda d: d["skills"][1].update(id="strike")),
        ("v2-duplicate-item", "DUPLICATE_ITEM", lambda d: d["items"][1].update(id="short-blade")),
        ("v2-unknown-skill", "UNKNOWN_SKILL", lambda d: hero(d)["skills"].append("fireball")),
        ("v2-unknown-item", "UNKNOWN_ITEM", lambda d: hero(d)["inventory"].append("ghost-item")),
        ("v2-duplicate-entity", "DUPLICATE_ENTITY", lambda d: d["entities"][2].update(id="slime-a")),
        ("v2-level-too-low", "LEVEL_TOO_LOW", insert({"type": "equip", "entity": "hero", "item": "lucky-charm"})),
        ("v2-wrong-slot-equip", "WRONG_SLOT", insert({"type": "equip", "entity": "hero", "item": "tonic"})),
        ("v2-wrong-slot-use", "WRONG_SLOT", insert({"type": "use", "entity": "hero", "item": "short-blade"})),
        ("v2-no-target", "NO_TARGET", insert({"type": "attack", "entity": "hero"})),
        ("v2-out-of-range", "OUT_OF_RANGE", lambda d: d["commands"].__setitem__(2, {"type": "target", "entity": "hero", "target": "slime-b"})),
        ("v2-self-target", "INVALID_TARGET", insert({"type": "target", "entity": "hero", "target": "hero"})),
        ("v2-target-unknown", "UNKNOWN_ENTITY", insert({"type": "target", "entity": "hero", "target": "ghost"})),
        ("v2-skill-not-known", "SKILL_NOT_KNOWN", insert({"type": "cast", "entity": "slime-a", "skill": "strike"})),
        ("v2-not-enough-energy", "NOT_ENOUGH_ENERGY", lambda d: d["skills"][1].update(cost=1000)),
        ("v2-defeated-actor", "ENTITY_DEFEATED", lambda d: d["commands"].append({"type": "wander", "entity": "slime-a"})),
        ("v2-defeated-target", "INVALID_TARGET", lambda d: d["commands"].append({"type": "target", "entity": "hero", "target": "slime-a"})),
        ("v2-item-not-in-inventory", "ITEM_NOT_IN_INVENTORY", lambda d: d["commands"].extend([use_tonic, use_tonic])),
        ("v2-slot-empty", "SLOT_EMPTY", insert({"type": "unequip", "entity": "hero", "slot": "accessory"})),
        ("v2-leaves-world", "MOVE_OUT_OF_BOUNDS", insert({"type": "move", "entity": "hero", "dx": -1, "dy": -1},
                                                         {"type": "move", "entity": "hero", "dx": -1, "dy": 0})),
        ("v2-attribute-overflow", "NUMERIC_OVERFLOW", lambda d: hero(d)["attributes"].update(strength=2 ** 63 - 1)),
        ("v2-level-overflow", "NUMERIC_OVERFLOW", lambda d: hero(d).update(experience="1" + "0" * 60)),
        ("v2-equipment-overflow", "NUMERIC_OVERFLOW", lambda d: d["items"][0]["effects"].update(strength=2 ** 63 - 1)),
    ):
        add(name, changed2(edit), code, "semantic")



# --- Contrato 0.3.0 (LOTE-045-A): espaço contínuo. O mesmo catálogo, com posições em unidades e ticks. ---

def at(tick, kind, entity="hero", **fields):
    return {"tick": tick, "type": kind, "entity": entity, **fields}


def field(edit=lambda d: None):
    document = copy.deepcopy(BASE2)
    entities = document.pop("entities")
    document.pop("commands")
    for entity in entities:
        entity.update(x=entity["x"] * 1_000_000 + 500_000, y=entity["y"] * 1_000_000 + 500_000,
                      speed=5_555_556 if entity["kind"] == "character" else 1_500_000)
    document.update(
        version="0.3.0",
        simulation={"tickRate": 30, "unit": 1_000_000, "recovery": 30, "reach": 500_000},
        entities=entities,
        ticks=400,
        # O roteiro de BASE2 no tempo: combate parado e andando, slime-a morre enquanto vaga, o herói anda até
        # slime-b, o derrota, vaga e termina deslizando na borda.
        commands=[
            at(0, "equip", item="short-blade"), at(30, "equip", item="padded-vest"), at(30, "target-nearest"),
            at(60, "attack"), at(60, "target", "slime-a", target="hero"), at(61, "attack", "slime-a"),
            at(70, "wander", "slime-a"), at(90, "cast", skill="mend"), at(95, "steer", heading=5),
            at(97, "steer", heading=133), at(99, "stop"), at(120, "cast", skill="bolt"),
            at(150, "equip", item="lucky-charm"), at(180, "use", item="tonic"), at(210, "unequip", slot="weapon"),
            at(210, "target-nearest"), at(215, "steer", heading=32), at(235, "stop"), at(240, "cast", skill="bolt"),
            at(250, "wander"), at(300, "steer", heading=11),
        ])
    edit(document)
    return json.dumps(document, indent=2) + "\n"


def duel(distance, *commands, ticks=60):
    """Herói e slime-a separados por ``distance`` unidades no eixo x."""
    def edit(document):
        document["entities"][0].update(x=500_000, y=500_000)
        document["entities"][1].update(x=500_000 + distance, y=500_000)
        document.update(ticks=ticks, commands=[at(0, "target", target="slime-a"), *commands])
    return edit


def v3(add):
    add("field", field())
    add("field-idle", field(lambda d: d.update(ticks=0, commands=[])))
    add("field-integral-ticks", field().replace('"ticks": 400', '"ticks": 4e2', 1))
    add("field-longest-segment", field(lambda d: d.update(ticks=27_000, commands=[at(0, "wander", "slime-b"), at(26_999, "steer", heading=200)])))
    add("field-reach-limit", field(duel(1_500_000, at(0, "attack"), at(30, "attack"))))
    add("field-moving-attack", field(duel(1_000_000, at(0, "steer", heading=64), at(1, "attack"), at(2, "steer", heading=192), at(31, "attack"))))

    for name, edit in {
        "v3-fractional-x": lambda d: hero(d).update(x=1.5),
        "v3-grid-step": lambda d: d["commands"].__setitem__(0, at(0, "move", dx=1, dy=0)),
        "v3-heading-too-big": lambda d: d["commands"][8].update(heading=256),
        "v3-heading-missing": lambda d: d["commands"][8].pop("heading"),
        "v3-tick-missing": lambda d: d["commands"][0].pop("tick"),
        "v3-other-tick-rate": lambda d: d["simulation"].update(tickRate=60),
        "v3-missing-simulation": lambda d: d.pop("simulation"),
        "v3-too-many-ticks": lambda d: d.update(ticks=27_001),
        "v3-missing-speed": lambda d: hero(d).pop("speed"),
        "v3-speed-above-limit": lambda d: hero(d).update(speed=100_000_001),
    }.items():
        add(name, field(edit), "SCHEMA", "schema")

    for name, code, edit in (
        ("v3-closer-than-the-edge", "ENTITY_OUT_OF_BOUNDS", lambda d: hero(d).update(x=499_999)),
        ("v3-outside-world", "ENTITY_OUT_OF_BOUNDS", lambda d: hero(d).update(y=7_500_001)),
        ("v3-ticks-go-back", "INVALID_TICK", lambda d: d["commands"][1].update(tick=61)),
        ("v3-command-at-the-end", "INVALID_TICK", lambda d: d.update(ticks=300)),
        ("v3-one-unit-out-of-range", "OUT_OF_RANGE", duel(1_500_001, at(0, "attack"))),
        ("v3-attack-too-soon", "NOT_READY", duel(1_500_000, at(0, "attack"), at(29, "attack"))),
        ("v3-item-too-soon", "NOT_READY", lambda d: d["commands"][1].update(tick=29)),
        ("v3-defeated-steers", "ENTITY_DEFEATED", lambda d: d["commands"].append(at(301, "steer", "slime-a", heading=0))),
        ("v3-unknown-entity", "UNKNOWN_ENTITY", lambda d: d["commands"][0].update(entity="ghost")),
        ("v3-unknown-formulas", "UNKNOWN_FORMULAS", lambda d: d["rules"].update(version="9.0.0")),
    ):
        add(name, field(edit), code, "semantic")


# --- Contrato 0.4.0 (LOTE-045-B): terreno, gravidade e colisões. Parâmetros EXPERIMENTAIS, dados sintéticos. ---

M = 1_000_000
PHYSICS = {"gravity": 27_778, "jumpSpeed": 247_000, "maxFall": 400_000, "stepUp": 300_000, "stepDown": 300_000, "radius": 300_000, "maxGradient": 1000}


def surface(x0, y0, x1, y1, h0, h1=None, axis="none"):
    """Em metros, convertidos para unidades."""
    return {"x0": round(x0 * M), "y0": round(y0 * M), "x1": round(x1 * M), "y1": round(y1 * M), "axis": axis,
            "h0": round(h0 * M), "h1": round((h0 if h1 is None else h1) * M)}


# Mundo de 8 x 8 m: degrau, caixa que se pula, rampa que sobe a um patamar, parede alta e uma rampa íngreme demais.
FIXTURE_TERRAIN = {
    "id": "fixture-yard", "version": "0.1.0", "base": 0,
    "surfaces": [
        surface(1, 5, 2, 6, 0.25),                 # degrau: sobe andando
        surface(0, 6.5, 1, 7.5, 0.8),              # caixa: precisa saltar
        surface(3, 0, 5, 3, 0, 0.6, "x"),          # rampa suave
        surface(5, 0, 8, 3, 0.6),                  # patamar
        surface(3, 4, 3.5, 8, 3.0),                # parede
        surface(6, 4, 7.5, 5, 0, 3, "y"),          # íngreme demais: vira parede
    ],
}


def terrained(edit=lambda d: None, commands=None):
    """O cenário 0.3.0 do LOTE-045-A, no mundo com terreno."""
    document = json.loads(field())
    document.update(version="0.4.0", terrain=copy.deepcopy(FIXTURE_TERRAIN), physics=dict(PHYSICS))
    if commands is not None:
        document["commands"] = commands
    edit(document)
    return json.dumps(document, indent=2) + "\n"


def alone(x, y, commands, ticks, **more):
    """Só o herói (e os outros longe), em (x, y) metros, com os comandos dados."""
    def edit(document):
        document["entities"][0].update(x=round(x * M), y=round(y * M))
        document["entities"][1].update(x=round(2.5 * M), y=round(7.5 * M))
        document["entities"][2].update(x=round(7.5 * M), y=round(7.5 * M))
        document.update(ticks=ticks, commands=commands)
        for key, value in more.items():
            document[key].update(value)
    return edit


def walk(add):
    """LOTE-045-C: um percurso a pé pela região (241 superfícies), conferido pelo validador independente."""
    import make_region
    document = json.loads((ROOT.parent / "client" / "region-scenario.json").read_text(encoding="utf-8"))
    commands, ticks = make_region.walk_commands(document)
    document.update(commands=commands, ticks=ticks)
    add("region-walk", json.dumps(document, indent=2) + "\n")


def v4(add):
    base = json.loads(field())["commands"]
    jumps = [at(100, "jump"), at(140, "jump"), at(262, "jump")]
    add("terrain-field", terrained(commands=sorted([*base, *jumps], key=lambda c: c["tick"])))
    add("terrain-idle", terrained(lambda d: d.update(ticks=0, commands=[])))
    add("terrain-ramp", terrained(alone(3.0, 1.5, [at(0, "steer", heading=0)], 120)))
    add("terrain-jump-box", terrained(alone(0.5, 5.5, [at(0, "steer", heading=64), at(2, "jump")], 60)))
    walk(add)
    add("terrain-fast", terrained(alone(1.5, 6.0, [at(0, "steer", heading=0)], 30)).replace('"speed": 5555556', '"speed": 100000000', 1))

    for name, edit in {
        "v4-no-terrain": lambda d: d.pop("terrain"),
        "v4-no-physics": lambda d: d.pop("physics"),
        "v4-surface-axis-unknown": lambda d: d["terrain"]["surfaces"][0].update(axis="z"),
        "v4-surface-missing-height": lambda d: d["terrain"]["surfaces"][0].pop("h0"),
        "v4-terrain-version": lambda d: d["terrain"].update(version="0.2.0"),
        "v4-gravity-zero": lambda d: d["physics"].update(gravity=0),
        "v4-radius-too-small": lambda d: d["physics"].update(radius=149_999),
        "v4-radius-too-big": lambda d: d["physics"].update(radius=500_001),
        "v4-physics-unknown-field": lambda d: d["physics"].update(wings=1),
        "v4-fractional-height": lambda d: d["terrain"].update(base=0.5),
    }.items():
        add(name, terrained(edit), "SCHEMA", "schema")

    for name, code, edit in (
        ("v4-surface-flat-with-slope", "SCHEMA", lambda d: d["terrain"]["surfaces"][0].update(h1=1)),
        ("v4-gradient-above-the-step", "SCHEMA", lambda d: d["physics"].update(maxGradient=2000)),
        ("v4-surface-inverted", "SCHEMA", lambda d: d["terrain"]["surfaces"][0].update(x0=2_000_000, x1=1_000_000)),
        ("v4-surface-outside-world", "SCHEMA", lambda d: d["terrain"]["surfaces"][0].update(x1=9_000_000)),
        ("v4-jump-in-the-air", "NOT_GROUNDED", alone(3.0, 1.5, [at(0, "jump"), at(5, "jump")], 20)),
        ("v4-overlapping-entities", "ENTITY_OVERLAP", lambda d: d["entities"][1].update(x=1_700_000, y=1_500_000)),
    ):
        add(name, terrained(edit), code, "semantic")
    # jump no 0.3.0 não existe
    add("v3-jump-is-not-there", field(lambda d: d["commands"].append(at(399, "jump"))), "SCHEMA", "schema")


def behaving(edit=lambda d: None):
    """LOTE-046-C: o pátio do 0.4.0 com slime-a agressivo e slime-b reativo (e mais resistente, para sobreviver ao raio)."""
    def change(document):
        document["version"] = "0.5.0"
        for index, profile in ((1, "aggressive"), (2, "reactive")):
            document["entities"][index]["behavior"] = {"profile": profile, "perception": 6 * M, "attackRange": 1_500_000,
                                                       "patrol": 1 * M, "leash": 8 * M, "respawn": 150}
        document["entities"][2]["attributes"]["vitality"] = 30
        edit(document)

    fight = [at(0, "target", target="slime-a"), at(45, "cast", skill="bolt"), at(60, "steer", heading=0), at(90, "stop"),
             at(300, "target", target="slime-a"), at(301, "cast", skill="bolt"), at(330, "steer", heading=64), at(360, "stop"),
             at(420, "target", target="slime-b"), at(421, "cast", skill="bolt"), at(430, "steer", heading=128), at(520, "stop")]

    def both(document):
        document.update(ticks=900, commands=fight)
        change(document)

    return terrained(both)


def v5(add):
    add("behaviour-fight", behaving())
    add("v5-behaviour-on-a-character", behaving(lambda d: d["entities"][0].update(behavior=dict(d["entities"][1]["behavior"]))), "SCHEMA", "schema")
    add("v5-attack-range-too-small", behaving(lambda d: d["entities"][1]["behavior"].update(attackRange=899_999)), "SCHEMA", "schema")
    add("v5-patrol-beyond-the-leash", behaving(lambda d: d["entities"][1]["behavior"].update(patrol=9 * M)), "SCHEMA", "semantic")
    add("v5-command-to-a-creature", behaving(lambda d: d.update(ticks=1, commands=[{"tick": 0, "type": "stop", "entity": "slime-a"}])),
        "INVALID_DEFINITION", "semantic")


def fighting(edit=lambda d: None, commands=None, ticks=900):
    """LOTE-047-A: o mesmo pátio com ciclo de ataque. O herói tem um golpe e um tiro; as criaturas, uma pancada."""
    def change(document):
        document["version"] = "0.6.0"
        document["attacks"] = [
            {"id": "slash", "style": "melee", "windup": 8, "recovery": 10, "interval": 30, "range": 1_600_000},
            {"id": "shot", "style": "ranged", "windup": 14, "recovery": 12, "interval": 36, "range": 8 * M},
            {"id": "bump", "style": "melee", "windup": 12, "recovery": 12, "interval": 30, "range": 1_800_000}]
        for index, entity in enumerate(document["entities"]):
            entity["attacks"] = ["slash", "shot"] if index == 0 else ["bump"]
        document.update(ticks=ticks, commands=script)
        document["entities"][1]["attributes"]["vitality"] = 20  # aguenta até a segunda ordem
        document["entities"][0]["attributes"]["vitality"] = 120  # e o herói, até o fim do roteiro
        edit(document)

    # Aproximação com golpe, cancelamento, tiro, movimento manual por cima da ordem, troca de alvo e habilidade.
    script = commands if commands is not None else [
        at(0, "target", target="slime-a"), at(0, "attack", attack="slash"), at(40, "cancel"), at(75, "cast", skill="bolt"), at(110, "attack", attack="shot"),
        at(150, "steer", heading=0), at(170, "attack", attack="slash"), at(230, "target", target="slime-b"), at(231, "attack", attack="shot"),
        at(300, "jump"), at(331, "attack", attack="slash"), at(340, "target", target="slime-a"), at(341, "attack", attack="slash")]
    return behaving(change)


def v6(add):
    add("combat-fight", fighting())
    for name, edit in {
        "v6-no-attacks": lambda d: d.pop("attacks"),
        "v6-entity-without-attacks": lambda d: d["entities"][0].pop("attacks"),
        "v6-windup-zero": lambda d: d["attacks"][0].update(windup=0),
        "v6-unknown-style": lambda d: d["attacks"][0].update(style="magic"),
        "v6-attack-without-a-profile": lambda d: d["commands"][1].pop("attack"),
    }.items():
        add(name, fighting(edit), "SCHEMA", "schema")
    for name, code, edit in (
        ("v6-interval-shorter-than-the-attack", "SCHEMA", lambda d: d["attacks"][0].update(interval=17)),
        ("v6-unknown-attack", "UNKNOWN_ATTACK", lambda d: d["entities"][0].update(attacks=["kick"])),
        ("v6-duplicate-attack", "INVALID_DEFINITION", lambda d: d["attacks"][1].update(id="slash")),
        ("v6-creature-range-beyond-its-attack", "INVALID_DEFINITION", lambda d: d["entities"][1]["behavior"].update(attackRange=1_900_000)),
    ):
        add(name, fighting(edit), code, "semantic")
    wall = {"surfaces": [surface(3, 0, 3.4, 8, 3.0)], "id": "fixture-wall", "version": "0.1.0", "base": 0}

    def walled(document):
        document["terrain"] = wall
        document["entities"][0].update(x=round(2.6 * M), y=4 * M)
        document["entities"][1].update(x=round(3.8 * M), y=4 * M)
        document["entities"][2].update(x=7 * M, y=7 * M)

    add("v6-cast-through-a-wall", fighting(walled, [at(0, "target", target="slime-a"), at(1, "cast", skill="bolt")], 10), "NO_LINE_OF_SIGHT", "semantic")
    add("v6-attack-not-known", fighting(commands=[at(0, "target", target="slime-a"), at(1, "attack", attack="bump")], ticks=10),
        "ATTACK_NOT_KNOWN", "semantic")


def casting(edit=lambda d: None, commands=None, ticks=900):
    """LOTE-047-B: o pátio do 0.6.0 com habilidades, e um companheiro ao lado do herói (para as áreas benéficas)."""
    import make_region
    extra = [  # combinações que o Vale não usa: área em volta do alvo, dois efeitos, área benéfica e uso sem aprender
        make_region.ability("rime", "Geada", "Área em volta do alvo, com enfraquecimento de defesa.", 2, 9, 6, 60,
                            [{"kind": "damage", "power": 60}, {"kind": "debuff", "stat": "defense", "power": 50, "duration": 90, "stacks": 3}], reach=8.0, radius=4.0),
        make_region.ability("rally", "Brado", "Cura e fortalece quem está perto.", 1, 0, 6, 0,
                            [{"kind": "heal", "power": 100}, {"kind": "buff", "stat": "attack", "power": 10, "duration": 60, "stacks": 10}],
                            "self", radius=15.0, learned=False)]

    def change(document):
        document["version"] = "0.7.0"
        document["abilities"] = make_region.catalog(make_region.ABILITIES + extra)
        hero = document["entities"][0]
        friend = json.loads(json.dumps(hero))
        friend.update(id="friend", x=hero["x"], y=hero["y"] + M)
        hero["attributes"].update(intellect=60)  # energia para o roteiro inteiro
        document["entities"].append(friend)
        for entity in document["entities"]:
            entity["abilities"] = []
        hero["abilities"] = [a["id"] for a in make_region.ABILITIES] + ["rime"]
        document.update(ticks=ticks, commands=script)
        edit(document)

    def use(tick, ability, **more):
        return at(tick, "ability", ability=ability, **more)

    script = commands if commands is not None else [
        at(0, "equip", item="short-blade"), use(0, "fortify"), use(0, "rally", entity="friend"), at(5, "target", target="slime-a"), use(5, "energy-burst"), at(5, "attack", attack="slash"),
        use(70, "weaken"), use(100, "rally"), use(130, "power-strike"), use(150, "rime"), use(200, "shock-wave"), use(250, "weaken"),
        use(280, "recovery"), at(290, "steer", heading=0), at(298, "stop"), use(299, "recovery"), at(335, "cancel"), use(336, "rally", entity="friend"),
        at(340, "target", target="slime-b"), use(341, "energy-burst"), use(420, "rime"), at(430, "attack", attack="shot"), at(479, "target", target="slime-a"), use(480, "lasting-wound"),
        use(600, "lasting-wound"), at(601, "attack", attack="slash"), at(700, "cancel"), at(715, "cast", skill="mend"), at(734, "target", target="slime-b"), use(735, "rime"), use(800, "fortify"), use(801, "shock-wave"), at(805, "jump")]
    return fighting(change)


def v7(add):
    import make_region
    add("abilities-fight", casting())

    def entry(index, **values):
        return lambda d: d["abilities"]["entries"][index].update(values)

    def effect(index, **values):
        return lambda d: d["abilities"]["entries"][index]["effects"][0].update(values)

    for name, edit in {
        "v7-no-abilities": lambda d: d.pop("abilities"),
        "v7-entity-without-abilities": lambda d: d["entities"][1].pop("abilities"),
        "v7-catalog-version": lambda d: d["abilities"].update(version="0.2.0"),
        "v7-unknown-effect": effect(0, kind="script"),
        "v7-effect-with-code": effect(0, run="print(1)"),
        "v7-dot-without-period": lambda d: d["abilities"]["entries"][6]["effects"][0].pop("period"),
        "v7-too-many-stacks": effect(6, stacks=11),
        "v7-recovery-zero": entry(0, recovery=0),
        "v7-enemy-without-range": entry(0, range=0),
        "v7-self-with-range": entry(3, range=1_000_000),
        "v7-harmful-on-self": entry(2, radius=0),
        "v7-name-with-control-character": entry(0, name="a\nb"),
        "v7-ability-without-id": lambda d: d["commands"][1].pop("ability"),
    }.items():
        add(name, casting(edit), "SCHEMA", "schema")
    add("v7-uneven-period", casting(effect(6, period=35)), "SCHEMA", "semantic")
    add("v7-duplicate-ability", casting(entry(1, id="power-strike")), "INVALID_DEFINITION", "semantic")
    add("v7-unknown-learned", casting(lambda d: d["entities"][0].update(abilities=["fireball"])), "UNKNOWN_ABILITY", "semantic")
    first = [at(0, "target", target="slime-a")]
    for name, code, script, edit in (
        ("v7-not-learned", "ABILITY_NOT_KNOWN", [*first, at(1, "ability", ability="rime")], lambda d: d["entities"][0].update(abilities=["weaken"])),
        ("v7-level-too-low", "LEVEL_TOO_LOW", [*first, at(1, "ability", ability="lasting-wound")], lambda d: None),
        ("v7-not-enough-energy", "NOT_ENOUGH_ENERGY", [at(0, "ability", ability="recovery")], lambda d: d["abilities"]["entries"][3].update(cost=10_000)),
        ("v7-on-cooldown", "ON_COOLDOWN", [at(0, "ability", ability="fortify"), at(20, "ability", ability="fortify")], lambda d: None),
        ("v7-no-target", "NO_TARGET", [at(0, "ability", ability="weaken")], lambda d: None),
        ("v7-same-ability-while-casting", "NOT_READY", [at(0, "ability", ability="recovery"), at(5, "ability", ability="recovery")], lambda d: None),
    ):
        add(name, casting(edit, script, 30), code, "semantic")


def carrying(edit=lambda d: None, commands=None, ticks=900):
    """LOTE-048-A: o pátio do 0.7.0 com itens por instância. O herói começa com o inventário cheio; o companheiro, sem espaço nenhum."""
    import make_region
    table = json.loads(json.dumps(make_region.ITEMS))
    for entry in table:
        entry["attack"] = entry["attack"] and "slash"
    # Combinação que o Vale não usa: cura percentual e fortalecimento acumulável no mesmo item.
    table.append(make_region.item("field-ration", "Ração", "Cura e protege.", "consumable", "food", stack=4, effects=[
        {"kind": "heal", "power": 150}, {"kind": "buff", "stat": "defense", "power": 20, "duration": 90, "stacks": 3}]))

    def change(document):
        document["version"] = "0.8.0"
        document["items"] = make_region.wares(table)
        for entity in document["entities"]:
            entity["inventory"] = make_region.stock()
        document["entities"][0]["inventory"] = make_region.stock(9, [
            ("short-blade", 1), ("training-staff", 1), ("padded-vest", 1), ("lucky-charm", 1), ("tonic", 8), ("tonic", 4), ("fury-draught", 2), ("field-ration", 4), ("slime-gel", 5)])
        document["entities"][1]["attributes"]["vitality"] = 6  # cai antes: o amuleto pede nível 2
        document.update(ticks=ticks, commands=sorted(script, key=lambda c: c["tick"]))
        edit(document)

    script = commands if commands is not None else [
        at(0, "equip", uid="hero:1", slot="weapon"), at(1, "move-item", uid="hero:6", space=4), at(1, "split-item", uid="hero:6", quantity=1, space=0),
        at(5, "target", target="slime-a"), at(5, "ability", ability="energy-burst"), at(5, "attack", attack="slash"),
        at(62, "equip", uid="hero:3", slot="armor"), at(61, "move-item", uid="hero:9", space=3), at(62, "split-item", uid="hero:9", quantity=2, space=2),
        at(95, "use", uid="hero:10"), at(130, "use", uid="hero:7"), at(165, "equip", uid="hero:2", slot="weapon"), at(425, "ability", ability="weaken"),
        at(240, "use", uid="hero:8"), at(275, "use", uid="hero:8"), at(300, "ability", ability="fortify"), at(321, "unequip", slot="armor"),
        at(400, "target", target="slime-b"), at(401, "attack", attack="shot"), at(536, "use", uid="hero:7"), at(600, "ability", ability="lasting-wound"),
        at(660, "equip", uid="hero:4", slot="accessory-2"), at(700, "cancel"), at(720, "use", uid="hero:5"), at(760, "unequip", slot="weapon")]
    return casting(change)


def v8(add):
    add("items-fight", carrying())

    def entry(index, **values):
        return lambda d: d["items"]["entries"][index].update(values)

    for name, edit in {
        "v8-items-as-a-list": lambda d: d.update(items=[]),
        "v8-catalog-version": lambda d: d["items"].update(version="0.2.0"),
        "v8-weapon-that-stacks": entry(0, stack=2),
        "v8-armor-without-a-place": entry(1, fits=None),
        "v8-armor-with-an-attack": entry(1, attack="slash"),
        "v8-consumable-without-effect": entry(3, effects=[]),
        "v8-consumable-that-harms": entry(3, effects=[{"kind": "damage", "power": 10}]),
        "v8-material-with-bonus": entry(7, bonus={"attack": 1}),
        "v8-stack-zero": entry(3, stack=0),
        "v8-inventory-as-a-list": lambda d: d["entities"][0].update(inventory=["tonic"]),
        "v8-quantity-zero": lambda d: d["entities"][0]["inventory"]["items"][4].update(quantity=0),
        "v8-equip-by-definition": lambda d: d["commands"].__setitem__(0, at(0, "equip", item="short-blade")),
        "v8-bad-uid": lambda d: d["commands"][0].update(uid="hero:01"),
    }.items():
        add(name, carrying(edit), "SCHEMA", "schema")
    for name, code, edit in (
        ("v8-duplicate-item", "DUPLICATE_ITEM", entry(1, id="short-blade")),
        ("v8-item-named-as-an-ability", "INVALID_DEFINITION", entry(7, id="fortify")),
        ("v8-no-slot-accepts-it", "INVALID_DEFINITION", entry(1, fits="cape")),
        ("v8-unknown-attack", "UNKNOWN_ATTACK", entry(0, attack="kick")),
        ("v8-unknown-item", "UNKNOWN_ITEM", lambda d: d["entities"][0]["inventory"]["items"][0].update(item="crown")),
        ("v8-pile-above-the-limit", "INVALID_QUANTITY", lambda d: d["entities"][0]["inventory"]["items"][4].update(quantity=11)),
        ("v8-more-than-fits", "INVENTORY_FULL", lambda d: d["entities"][0]["inventory"].update(capacity=8)),
    ):
        add(name, carrying(edit), code, "semantic")
    wear = at(0, "equip", uid="hero:1", slot="weapon")
    for name, code, script in (
        ("v8-item-of-another", "ITEM_NOT_IN_INVENTORY", [at(0, "use", entity="friend", uid="hero:5")]),
        ("v8-wrong-slot", "WRONG_SLOT", [at(0, "equip", uid="hero:1", slot="armor")]),
        ("v8-level-too-low", "LEVEL_TOO_LOW", [at(0, "equip", uid="hero:4", slot="accessory-1")]),
        ("v8-equip-twice", "ITEM_NOT_IN_INVENTORY", [wear, at(40, "equip", uid="hero:1", slot="weapon")]),
        ("v8-too-soon", "NOT_READY", [wear, at(10, "equip", uid="hero:3", slot="armor")]),
        ("v8-nothing-worn", "SLOT_EMPTY", [at(0, "unequip", slot="weapon")]),
        ("v8-no-room-to-unequip", "INVENTORY_FULL", [wear, at(1, "split-item", uid="hero:5", quantity=1, space=0), at(40, "unequip", slot="weapon")]),
        ("v8-split-everything", "INVALID_QUANTITY", [wear, at(1, "split-item", uid="hero:5", quantity=8, space=0)]),
        ("v8-split-over-another", "SPACE_OCCUPIED", [at(0, "split-item", uid="hero:5", quantity=1, space=1)]),
        ("v8-space-outside", "INVALID_SPACE", [at(0, "move-item", uid="hero:5", space=9)]),
        ("v8-full-pile", "STACK_FULL", [at(0, "move-item", uid="hero:6", space=4), at(1, "move-item", uid="hero:6", space=4)]),
        ("v8-use-a-weapon", "NOT_CONSUMABLE", [at(0, "use", uid="hero:1")]),
        ("v8-nothing-to-restore", "NO_EFFECT", [at(0, "use", uid="hero:5")]),
    ):
        add(name, carrying(commands=script, ticks=50), code, "semantic")


def looting(edit=lambda d: None, commands=None, ticks=900):
    """LOTE-048-B: o pátio do 0.8.0 com tabelas de recompensa. O slime-a deixa Ouro, material, equipamento e às vezes tônico."""
    import make_region

    def change(document):
        document["version"] = "0.9.0"
        document["loot"] = make_region.loot([
            ("slime-a", (1, 5), [("slime-gel", 1000, 1, 3), ("short-blade", 1000, 1, 1), ("tonic", 500, 1, 2)]),
            ("slime-b", (10, 10), [("long-blade", 1000, 1, 1), ("field-ration", 300, 1, 4)])], 240, 2_000_000)
        document["entities"][2]["attributes"]["vitality"] = 6  # cai também, para haver o que expirar longe
        document["entities"][0]["inventory"]["capacity"] = 11  # dois espaços a mais que no 0.8.0: nem tudo o que cai cabe
        if commands is None:
            document["commands"] = sorted(document["commands"] + extra, key=lambda c: c["tick"])
        edit(document)

    # O companheiro não tem espaço nenhum: a coleta automática dele só leva o Ouro. O herói pega um a um, por perto e por fim
    # liga a própria; os drops longe (slime-b) expiram.
    extra = [at(0, "auto-pickup", entity="friend", enabled=True), at(160, "collect", drop="drop:2"), at(161, "collect", drop="drop:3"),
             at(162, "collect-nearby"), at(200, "auto-pickup", enabled=True), at(500, "auto-pickup", entity="friend", enabled=False)]
    return carrying(change, commands, ticks)


def v9(add):
    add("loot-fight", looting())

    def then(*more):
        return lambda d: d.update(commands=sorted(d["commands"] + list(more), key=lambda c: c["tick"]))

    def table(index, **values):
        return lambda d: d["loot"]["tables"][index].update(values)

    def entry(**values):
        return lambda d: d["loot"]["tables"][0]["items"][0].update(values)

    for name, edit in {
        "v9-no-loot-block": lambda d: d.pop("loot"),
        "v9-lifetime-zero": lambda d: d["loot"].update(lifetime=0),
        "v9-chance-zero": entry(chance=0),
        "v9-chance-above-certain": entry(chance=1001),
        "v9-negative-gold": table(0, gold={"min": -1, "max": 3}),
        "v9-bad-drop-id": then(at(10, "collect", drop="drop:01")),
        "v9-auto-pickup-without-flag": then(at(10, "auto-pickup")),
    }.items():
        add(name, looting(edit), "SCHEMA", "schema")
    for name, code, edit in (
        ("v9-table-of-a-stranger", "UNKNOWN_ENTITY", table(0, entity="dragon")),
        ("v9-table-of-a-character", "INVALID_DEFINITION", table(0, entity="friend")),
        ("v9-two-tables", "INVALID_DEFINITION", table(1, entity="slime-a")),
        ("v9-gold-reversed", "INVALID_DEFINITION", table(0, gold={"min": 5, "max": 1})),
        ("v9-unknown-item", "UNKNOWN_ITEM", entry(item="crown")),
        ("v9-more-than-a-pile", "INVALID_QUANTITY", entry(max=21)),
    ):
        add(name, looting(edit), code, "semantic")
    for name, code, script in (
        ("v9-unknown-drop", "UNKNOWN_DROP", [at(0, "collect", drop="drop:1")]),
        ("v9-nothing-to-collect", "NOTHING_TO_COLLECT", [at(0, "collect-nearby")]),
    ):
        add(name, looting(commands=script, ticks=50), code, "semantic")
    add("v9-drop-out-of-reach", looting(then(at(610, "collect", drop="drop:5"))), "OUT_OF_RANGE", "semantic")

    add("v9-inventory-full", looting(then(at(159, "collect", entity="friend", drop="drop:3"))), "INVENTORY_FULL", "semantic")


def dropping(edit=lambda d: None, commands=None, ticks=900, extra=()):
    """LOTE-048-B-R1: o pátio do 0.9.0 no 0.10.0. Sem prazo por padrão; só o slime-b tem prazo próprio."""

    def change(document):
        document["version"] = "0.10.0"
        document["loot"].update(lifetime=0)
        document["loot"]["tables"][1]["lifetime"] = 240
        # um segundo lote do mesmo material na mesma queda: as duas partes viram uma pilha só
        document["loot"]["tables"][0]["items"].append({"item": "slime-gel", "chance": 1000, "min": 2, "max": 2})
        # sem a coleta por perto nem a automática do herói: sobra algo no chão, sem prazo, para ele ir buscar no fim
        kept = [c for c in document["commands"] if c["type"] != "collect-nearby" and not (c["type"] == "auto-pickup" and c["entity"] == "hero")]
        document["commands"] = sorted(kept + list(extra), key=lambda c: c["tick"])
        edit(document)

    return looting(change, commands, ticks)


def v10(add):
    # no fim o herói se afasta, pede o que ficou no chão, desiste uma vez parando e insiste até chegar
    add("drops-fight", dropping(extra=[at(750, "steer", heading=160), at(790, "stop"), at(791, "fetch", drop="drop:4"),
                                       at(794, "stop"), at(796, "fetch", drop="drop:4")]))

    def then(*more):
        return lambda d: d.update(commands=sorted(d["commands"] + list(more), key=lambda c: c["tick"]))

    for name, edit in {
        "v10-negative-lifetime": lambda d: d["loot"].update(lifetime=-1),
        "v10-table-lifetime-beyond-limit": lambda d: d["loot"]["tables"][1].update(lifetime=27001),
        "v10-fetch-without-drop": then(at(10, "fetch")),
    }.items():
        add(name, dropping(edit), "SCHEMA", "schema")
    add("v9-fetch-is-not-a-command", looting(then(at(10, "fetch", drop="drop:1"))), "SCHEMA", "schema")
    add("v10-unknown-drop", dropping(commands=[at(0, "fetch", drop="drop:1")], ticks=50), "UNKNOWN_DROP", "semantic")
    add("v10-fetch-without-room", dropping(then(at(159, "fetch", entity="friend", drop="drop:3"))), "INVENTORY_FULL", "semantic")


def persisting(edit=lambda d: None, commands=None, ticks=900, capacity=9, extra=()):
    """LOTE-048-B-R2: o pátio do 0.10.0 no 0.11.0, com o chão tão pequeno que o ressurgimento precisa esperar a coleta."""

    def change(document):
        document["version"] = "0.11.0"
        document["loot"]["capacity"] = capacity
        edit(document)

    return dropping(change, commands, ticks, extra)


def v11(add):
    add("world-fight", persisting(extra=[at(750, "steer", heading=160), at(790, "stop"), at(791, "fetch", drop="drop:4")]))
    for name, edit in {
        "v11-no-capacity": lambda d: d["loot"].pop("capacity"),
        "v11-capacity-beyond-limit": lambda d: d["loot"].update(capacity=10_001),
    }.items():
        add(name, persisting(edit), "SCHEMA", "schema")
    add("v11-capacity-below-reservation", persisting(capacity=7), "INVALID_DEFINITION", "semantic")
    add("v10-capacity-is-not-a-field", dropping(lambda d: d["loot"].update(capacity=100)), "SCHEMA", "schema")


def lore_block():
    """LOTE-049-A: a guardiã do pátio, perto do herói, e um batedor longe. Uma missão de derrota e coleta e outra, depois, de derrota."""
    def option(name, when=(), then=(), next_node=None):
        return {"id": name, "text": f"Opção {name}.", "when": list(when), "then": list(then), "next": next_node}

    def status(quest, *states):
        return {"kind": "quest", "quest": quest, "is": list(states)}

    def quest(name, objectives, experience, gold, items=(), requires=()):
        return {"id": name, "name": f"Missão {name}", "summary": "Missão de teste.", "giver": "warden", "receiver": "warden", "level": 1,
                "requires": list(requires), "objectives": [{"kind": k, "text": f"{k} {c}", "targets": t, "count": c} for k, t, c in objectives],
                "reward": {"experience": experience, "gold": gold, "items": [{"item": i, "quantity": q} for i, q in items]}}

    return {"id": "yard-lore", "version": "0.1.0", "range": 2_500_000, "npcs": [
        {"id": "warden", "name": "Guardiã", "roles": ["dialogue", "quests"], "x": 3_000_000, "y": 1_000_000, "heading": 128, "dialogue": "dlg-warden", "visual": "villager-warden"},
        {"id": "scout", "name": "Batedor", "roles": ["dialogue"], "x": 7_000_000, "y": 1_000_000, "heading": 64, "dialogue": "dlg-scout", "visual": "villager-scout"}],
        "dialogues": [
            {"id": "dlg-warden", "nodes": [
                {"id": "start", "text": "Olá.", "options": [
                    option("take-cleanup", [status("cleanup", "available")], [{"kind": "accept", "quest": "cleanup"}], "after"),
                    option("give-cleanup", [status("cleanup", "ready")], [{"kind": "deliver", "quest": "cleanup"}]),
                    option("take-patrol", [status("patrol", "available")], [{"kind": "accept", "quest": "patrol"}]),
                    option("veteran", [{"kind": "level", "min": 50}]),
                    option("bye")]},
                {"id": "after", "text": "Boa sorte.", "options": [option("ok")]}]},
            {"id": "dlg-scout", "nodes": [{"id": "start", "text": "Psiu.", "options": [option("bye")]}]}],
        "quests": [quest("cleanup", [("defeat", ["slime-a"], 1), ("collect", ["slime-gel"], 2)], 30, 7, [("tonic", 1)]),
                   quest("patrol", [("defeat", ["slime-b"], 1)], 20, 3, requires=["cleanup"])]}


def questing(edit=lambda d: None, commands=None, ticks=900, extra=()):
    """LOTE-049-A: o pátio do 0.11.0 no 0.12.0, com a guardiã. O herói aceita, cumpre e entrega a primeira missão, aceita a segunda,
    abandona, aceita de novo e a cumpre sem entregar; abre e fecha uma conversa."""

    def change(document):
        document["version"] = "0.12.0"
        document["lore"] = lore_block()
        edit(document)

    talk = [at(2, "talk", npc="warden"), at(3, "choose", option="take-cleanup"), at(4, "choose", option="ok"),
            at(300, "talk", npc="warden"), at(301, "choose", option="give-cleanup"), at(302, "talk", npc="warden"),
            at(303, "choose", option="take-patrol"), at(320, "abandon", quest="patrol"), at(330, "talk", npc="warden"),
            at(331, "choose", option="take-patrol"), at(340, "talk", npc="warden"), at(341, "leave")]
    return persisting(change, commands, ticks, extra=[*extra, *talk] if commands is None else extra)


def v12(add):
    add("quests-fight", questing())

    def then(*more):
        return lambda d: d.update(commands=sorted(d["commands"] + list(more), key=lambda c: c["tick"]))

    for name, edit in {
        "v12-no-lore": lambda d: d.pop("lore"),
        "v12-talk-without-npc": then(at(10, "talk")),
        "v12-unknown-status": lambda d: d["lore"]["dialogues"][0]["nodes"][0]["options"][0]["when"][0].update({"is": ["finished"]}),
        "v12-unknown-role": lambda d: d["lore"]["npcs"][0].update(roles=["dialogue", "trade"]),
        "v12-five-objectives": lambda d: d["lore"]["quests"][0]["objectives"].extend([d["lore"]["quests"][0]["objectives"][0]] * 3),
    }.items():
        add(name, questing(edit), "SCHEMA", "schema")
    add("v11-talk-is-not-a-command", persisting(then(at(10, "talk", npc="warden"))), "SCHEMA", "schema")
    for name, code, edit in (
        ("v12-npc-on-an-entity", "ENTITY_OVERLAP", lambda d: d["lore"]["npcs"][0].update(x=1_500_000, y=1_600_000)),
        ("v12-npc-named-like-an-entity", "INVALID_DEFINITION", lambda d: d["lore"]["npcs"][1].update(id="friend")),
        ("v12-accept-by-another-npc", "INVALID_DEFINITION", lambda d: d["lore"]["quests"][0].update(giver="scout")),
        ("v12-unknown-requirement", "UNKNOWN_QUEST", lambda d: d["lore"]["quests"][0].update(requires=["patrol"])),
    ):
        add(name, questing(edit), code, "semantic")
    for name, code, script in (
        ("v12-unknown-npc", "UNKNOWN_NPC", [at(0, "talk", npc="nobody")]),
        ("v12-talk-out-of-reach", "OUT_OF_RANGE", [at(0, "talk", npc="scout")]),
        ("v12-choose-without-talk", "NO_CONVERSATION", [at(0, "choose", option="bye")]),
        ("v12-condition-not-met", "CONDITION_NOT_MET", [at(0, "talk", npc="warden"), at(1, "choose", option="veteran")]),
        ("v12-abandon-not-active", "QUEST_NOT_ACTIVE", [at(0, "abandon", quest="cleanup")]),
        ("v12-claim-nothing-pending", "NO_PENDING_REWARD", [at(0, "claim", quest="cleanup")]),
    ):
        add(name, questing(commands=script, ticks=50), code, "semantic")


def vitality_block():
    """LOTE-050-A: regeneração rápida para caber na fixture, volta em 2 s com metade da vida e dois pontos seguros: o desbloqueado ao
    oeste e um trancado perto do herói, que nunca é usado."""
    return {"id": "yard-vitality", "version": "0.1.0", "regeneration": {"interval": 30, "life": 4, "energy": 2},
            "revival": {"delay": 60, "life": 500},
            "havens": [{"id": "yard-camp", "name": "Acampamento", "x": 1_000_000, "y": 3_500_000, "heading": 0, "unlocked": True},
                       {"id": "yard-gate", "name": "Portão", "x": 1_500_000, "y": 700_000, "heading": 64, "unlocked": False}]}


SECOND_WIND = {"id": "second-wind", "name": "Fôlego", "description": "Regenera mais rápido por um tempo.", "level": 1, "learned": True, "cost": 2,
               "cast": 0, "recovery": 8, "cooldown": 450, "target": "self", "range": 0, "radius": 0,
               "effects": [{"kind": "buff", "stat": "recovery", "power": 100, "duration": 300, "stacks": 1}], "animation": "channel", "visual": "second-wind"}


def vitalizing(edit=lambda d: None, commands=None, ticks=600):
    """LOTE-050-A: o pátio do 0.12.0 no 0.13.0. O slime-a, forte e reativo, derruba o herói que o ataca; o herói volta no acampamento
    com metade da vida, a energia, a recarga e o reforço de antes, e com o Fôlego regenera o dobro."""

    def change(document):
        document["version"] = "0.13.0"
        document["vitality"] = vitality_block()
        document["abilities"]["entries"].append(copy.deepcopy(SECOND_WIND))
        document["entities"][0]["abilities"].append("second-wind")
        document["entities"][1]["attributes"]["strength"] = 5000
        document["entities"][1]["behavior"]["profile"] = "reactive"
        edit(document)

    script = [at(0, "talk", npc="warden"), at(1, "choose", option="take-cleanup"), at(2, "choose", option="ok"),
              at(3, "ability", ability="fortify"), at(12, "target", target="slime-a"), at(13, "attack", attack="slash"),
              at(260, "ability", ability="second-wind"), at(300, "steer", heading=0), at(330, "stop")]
    return questing(change, script if commands is None else commands, ticks)


def v13(add):
    add("vitality-fight", vitalizing())

    def then(*more):
        return lambda d: d.update(commands=sorted(d["commands"] + list(more), key=lambda c: c["tick"]))

    def haven(index, **values):
        return lambda d: d["vitality"]["havens"][index].update(values)

    for name, edit in {
        "v13-no-vitality": lambda d: d.pop("vitality"),
        "v13-interval-zero": lambda d: d["vitality"]["regeneration"].update(interval=0),
        "v13-return-without-life": lambda d: d["vitality"]["revival"].update(life=0),
        "v13-return-above-full": lambda d: d["vitality"]["revival"].update(life=1001),
        "v13-no-havens": lambda d: d["vitality"].update(havens=[]),
    }.items():
        add(name, vitalizing(edit), "SCHEMA", "schema")

    def recovering(document):
        document["abilities"]["entries"].append(copy.deepcopy(SECOND_WIND))
        document["entities"][0]["abilities"].append("second-wind")

    add("v12-recovery-is-not-a-stat", questing(recovering), "SCHEMA", "schema")
    add("v12-vitality-is-not-a-field", questing(lambda d: d.update(vitality=vitality_block())), "SCHEMA", "schema")
    for name, code, edit in (
        ("v13-no-unlocked-haven", "INVALID_DEFINITION", haven(0, unlocked=False)),
        ("v13-duplicate-haven", "INVALID_DEFINITION", haven(1, id="yard-camp")),
        ("v13-haven-on-an-npc", "ENTITY_OVERLAP", haven(0, x=3_000_000, y=1_200_000)),
        ("v13-haven-outside", "ENTITY_OUT_OF_BOUNDS", haven(0, x=7_900_000)),
    ):
        add(name, vitalizing(edit), code, "semantic")
    add("v13-defeated-hero-acts", vitalizing(then(at(DEFEAT + 5, "stop"))), "ENTITY_DEFEATED", "semantic")


# O tick em que o slime-a derruba o herói na fixture vitality-fight (conferido no golden): antes da volta, ele não age.
DEFEAT = 34


def trainer_block():
    """LOTE052: o que a instrutora do pátio ensina. As duas primeiras cabem no roteiro; cada uma das outras tem um impedimento próprio."""
    def offer(name, ability, gold=0, items=(), when=()):
        return {"id": name, "npc": "teacher", "ability": ability, "when": list(when), "gold": gold,
                "items": [{"item": item, "quantity": quantity} for item, quantity in items]}

    return {"id": "yard-trainer", "version": "0.1.0", "offers": [
        offer("teach-weaken", "weaken", 4, [("slime-gel", 1)]),
        offer("teach-wound", "lasting-wound", 3, when=[{"kind": "level", "min": 2}]),
        offer("teach-rime", "rime", 500),
        offer("teach-recovery", "recovery", 0, [("long-blade", 1)]),
        offer("teach-wave", "shock-wave", when=[{"kind": "quest", "quest": "patrol", "is": ["done"]}]),
        offer("teach-strike", "power-strike")]}


def training(edit=lambda d: None, commands=None, ticks=210):
    """LOTE052: o pátio das missões no 0.14.0, com uma instrutora ao lado do herói. Com o Ouro da primeira missão e gel de slime, ele
    aprende o Enfraquecimento por uma opção da conversa e a Ferida pelo pedido direto, e usa o primeiro. Sem regeneração no roteiro."""

    def change(document):
        document["version"] = "0.14.0"
        document["vitality"] = vitality_block()
        document["vitality"]["regeneration"]["interval"] = 3000
        document["lore"]["npcs"].append({"id": "teacher", "name": "Instrutora", "roles": ["dialogue", "trainer"], "x": 700_000, "y": 700_000, "heading": 32,
                                         "dialogue": "dlg-teacher", "visual": "villager-trainer"})
        document["lore"]["dialogues"].append({"id": "dlg-teacher", "nodes": [{"id": "start", "text": "Quer aprender?", "options": [
            {"id": "learn-weaken", "text": "Opção learn-weaken.", "when": [], "then": [{"kind": "learn", "offer": "teach-weaken"}], "next": "start"},
            {"id": "bye", "text": "Opção bye.", "when": [], "then": [], "next": None}]}]})
        document["entities"][0]["abilities"] = ["power-strike", "energy-burst", "fortify"]
        document["trainer"] = trainer_block()
        edit(document)

    script = [at(0, "talk", npc="warden"), at(1, "choose", option="take-cleanup"), at(2, "choose", option="ok"), at(3, "equip", uid="hero:1", slot="weapon"),
              at(5, "target", target="slime-a"), at(6, "ability", ability="energy-burst"), at(7, "attack", attack="slash"),
              at(170, "collect-nearby"), at(172, "talk", npc="warden"), at(173, "choose", option="give-cleanup"),
              at(180, "talk", npc="teacher"), at(181, "choose", option="learn-weaken"), at(182, "learn", offer="teach-wound"), at(183, "choose", option="bye"),
              at(190, "target", target="slime-b"), at(191, "ability", ability="weaken")]
    return questing(change, script if commands is None else commands, ticks)


def v14(add):
    add("trainer-fight", training())

    def then(*more):
        return lambda d: d.update(commands=sorted(d["commands"] + list(more), key=lambda c: c["tick"]))

    def offer(**values):
        return lambda d: d["trainer"]["offers"][0].update(values)

    for name, edit in {
        "v14-no-trainer": lambda d: d.pop("trainer"),
        "v14-no-offers": lambda d: d["trainer"].update(offers=[]),
        "v14-negative-price": offer(gold=-1),
        "v14-offer-without-price": lambda d: d["trainer"]["offers"][0].pop("gold"),
        "v14-learn-without-offer": then(at(10, "learn")),
        "v14-learn-names-a-quest": lambda d: d["lore"]["dialogues"][2]["nodes"][0]["options"][0].update(then=[{"kind": "learn", "quest": "cleanup"}]),
    }.items():
        add(name, training(edit), "SCHEMA", "schema")
    add("v13-trainer-is-not-a-field", vitalizing(lambda d: d.update(trainer=trainer_block())), "SCHEMA", "schema")
    add("v13-trainer-is-not-a-role", vitalizing(lambda d: d["lore"]["npcs"][0].update(roles=["dialogue", "trainer"])), "SCHEMA", "schema")
    add("v13-learn-is-not-a-command", vitalizing(then(at(10, "learn", offer="teach-weaken"))), "SCHEMA", "schema")
    for name, code, edit in (
        ("v14-offer-by-a-quest-giver", "INVALID_DEFINITION", offer(npc="warden")),
        ("v14-offer-of-an-unknown-ability", "UNKNOWN_ABILITY", offer(ability="flight")),
        ("v14-offer-of-a-free-ability", "INVALID_DEFINITION", offer(ability="rally")),
        ("v14-offer-for-an-unknown-item", "UNKNOWN_ITEM", offer(items=[{"item": "diamond", "quantity": 1}])),
        ("v14-duplicate-offer", "INVALID_DEFINITION", lambda d: d["trainer"]["offers"][1].update(id="teach-weaken")),
        ("v14-dialogue-teaches-an-unknown-offer", "UNKNOWN_OFFER",
         lambda d: d["lore"]["dialogues"][2]["nodes"][0]["options"][0].update(then=[{"kind": "learn", "offer": "nothing"}])),
        ("v14-dialogue-teaches-by-another-npc", "INVALID_DEFINITION", lambda d: d["lore"]["npcs"][0].update(dialogue="dlg-teacher")),
    ):
        add(name, training(edit), code, "semantic")
    lesson = at(0, "talk", npc="teacher")
    for name, code, script in (
        ("v14-learn-without-talk", "NO_CONVERSATION", [at(0, "learn", offer="teach-strike")]),
        ("v14-learn-from-another-npc", "UNKNOWN_OFFER", [at(0, "talk", npc="warden"), at(1, "learn", offer="teach-weaken")]),
        ("v14-learn-unknown-offer", "UNKNOWN_OFFER", [lesson, at(1, "learn", offer="nothing")]),
        ("v14-learn-again", "ALREADY_LEARNED", [lesson, at(1, "learn", offer="teach-strike")]),
        ("v14-learn-below-level", "LEVEL_TOO_LOW", [lesson, at(1, "learn", offer="teach-wound")]),
        ("v14-learn-without-the-quest", "CONDITION_NOT_MET", [lesson, at(1, "learn", offer="teach-wave")]),
        ("v14-learn-without-gold", "NOT_ENOUGH_GOLD", [lesson, at(1, "learn", offer="teach-rime")]),
        ("v14-learn-without-items", "NOT_ENOUGH_ITEMS", [lesson, at(1, "learn", offer="teach-recovery")]),
        ("v14-choose-without-gold", "NOT_ENOUGH_GOLD", [lesson, at(1, "choose", option="learn-weaken")]),
        ("v14-use-before-learning", "ABILITY_NOT_KNOWN", [at(0, "target", target="slime-a"), at(1, "ability", ability="weaken")]),
    ):
        add(name, training(commands=script, ticks=50), code, "semantic")


def merchant_block():
    """LOTE053: o que o mercador do pátio compra e vende. Toda venda paga menos que toda compra do mesmo item."""
    def offer(name, item, buy=None, sell=None):
        return {"id": name, "npc": "peddler", "item": item, "buy": buy, "sell": sell}

    return {"id": "yard-merchant", "version": "0.1.0", "offers": [
        offer("wares-tonic", "tonic", 5, 2), offer("wares-ration", "field-ration", 3), offer("wares-draught", "fury-draught", 12, 4),
        offer("wares-long-blade", "long-blade", 400, 90), offer("wares-vest", "padded-vest", 20, 6), offer("wares-blade", "short-blade", 15, 5),
        offer("wares-gel", "slime-gel", sell=1)],
        "locked": [{"item": "lucky-charm", "reason": "bound"}, {"item": "training-staff", "reason": "quest"}]}


def trading(edit=lambda d: None, commands=None, ticks=240):
    """LOTE053: o pátio da instrutora no 0.15.0, com um mercador ao lado do herói. Depois das lições ele vende parte de uma pilha e uma
    peça inteira, e com esse Ouro compra o que completa uma pilha e abre outra."""

    def change(document):
        document["version"] = "0.15.0"
        document["lore"]["npcs"].append({"id": "peddler", "name": "Mercador", "roles": ["dialogue", "merchant"], "x": 700_000, "y": 2_000_000, "heading": 0,
                                         "dialogue": "dlg-peddler", "visual": "villager-merchant"})
        document["lore"]["dialogues"].append({"id": "dlg-peddler", "nodes": [{"id": "start", "text": "Quer negociar?", "options": [
            {"id": "bye", "text": "Opção bye.", "when": [], "then": [], "next": None}]}]})
        document["merchant"] = merchant_block()
        if commands is None:
            document["commands"] += [
                at(220, "talk", npc="peddler"), at(221, "sell", uid="hero:6", quantity=3, request=1), at(222, "sell", uid="hero:3", quantity=1, request=2),
                at(223, "sell", uid="hero:7", quantity=2, request=3), at(224, "buy", offer="wares-tonic", quantity=1, request=4),
                at(225, "buy", offer="wares-ration", quantity=5, request=5), at(226, "choose", option="bye")]
        edit(document)

    return training(change, commands, ticks)


def v15(add):
    add("merchant-fight", trading())
    market, sale = at(0, "talk", npc="peddler"), at(1, "sell", uid="hero:5", quantity=2, request=1)

    def then(*more):
        return lambda d: d.update(commands=sorted(d["commands"] + list(more), key=lambda c: c["tick"]))

    def offer(index=0, **values):
        return lambda d: d["merchant"]["offers"][index].update(values)

    for name, edit in {
        "v15-no-merchant": lambda d: d.pop("merchant"),
        "v15-no-offers": lambda d: d["merchant"].update(offers=[]),
        "v15-price-zero": offer(buy=0),
        "v15-price-beyond-limit": offer(buy=1_000_001),
        "v15-fractional-price": offer(buy=2.5),
        "v15-unknown-lock": lambda d: d["merchant"]["locked"][0].update(reason="soulbound"),
        "v15-stock-is-not-a-field": offer(stock=5),
        "v15-buy-nothing": then(at(10, "buy", offer="wares-tonic", quantity=0, request=1)),
        "v15-buy-negative": then(at(10, "buy", offer="wares-tonic", quantity=-1, request=1)),
        "v15-buy-a-fraction": then(at(10, "buy", offer="wares-tonic", quantity=1.5, request=1)),
        "v15-buy-beyond-limit": then(at(10, "buy", offer="wares-tonic", quantity=1000, request=1)),
        "v15-sell-beyond-int64": then(at(10, "sell", uid="hero:5", quantity=2**63, request=1)),
        "v15-buy-without-request": then(at(10, "buy", offer="wares-tonic", quantity=1)),
        "v15-sell-by-item": then(at(10, "sell", item="tonic", quantity=1, request=1)),
    }.items():
        add(name, trading(edit), "SCHEMA", "schema")
    add("v14-merchant-is-not-a-field", training(lambda d: d.update(merchant=merchant_block())), "SCHEMA", "schema")
    add("v14-merchant-is-not-a-role", training(lambda d: d["lore"]["npcs"][0].update(roles=["dialogue", "merchant"])), "SCHEMA", "schema")
    add("v14-buy-is-not-a-command", training(then(at(10, "buy", offer="wares-tonic", quantity=1, request=1))), "SCHEMA", "schema")
    for name, code, edit in (
        ("v15-offer-by-a-trainer", "INVALID_DEFINITION", offer(npc="teacher")),
        ("v15-offer-by-an-unknown-npc", "UNKNOWN_NPC", offer(npc="nobody")),
        ("v15-offer-of-an-unknown-item", "UNKNOWN_ITEM", offer(item="diamond")),
        ("v15-duplicate-offer", "INVALID_DEFINITION", offer(1, id="wares-tonic")),
        ("v15-same-item-twice", "INVALID_DEFINITION", offer(1, item="tonic")),
        ("v15-offer-without-any-price", "INVALID_DEFINITION", offer(6, sell=None)),
        ("v15-resale-at-the-same-price", "INVALID_DEFINITION", offer(sell=5)),
        ("v15-resale-at-a-profit", "INVALID_DEFINITION", offer(sell=9)),
        ("v15-price-for-a-locked-item", "INVALID_DEFINITION", lambda d: d["merchant"]["locked"][0].update(item="tonic")),
        ("v15-lock-of-an-unknown-item", "UNKNOWN_ITEM", lambda d: d["merchant"]["locked"][0].update(item="diamond")),
        ("v15-item-locked-twice", "INVALID_DEFINITION", lambda d: d["merchant"]["locked"][1].update(item="lucky-charm")),
    ):
        add(name, trading(edit), code, "semantic")
    for name, code, script in (
        ("v15-buy-without-talk", "NO_CONVERSATION", [at(0, "buy", offer="wares-tonic", quantity=1, request=1)]),
        ("v15-buy-from-another-npc", "UNKNOWN_OFFER", [at(0, "talk", npc="teacher"), at(1, "buy", offer="wares-tonic", quantity=1, request=1)]),
        ("v15-sell-to-a-trainer", "ITEM_NOT_ACCEPTED", [at(0, "talk", npc="teacher"), at(1, "sell", uid="hero:5", quantity=1, request=1)]),
        ("v15-buy-unknown-offer", "UNKNOWN_OFFER", [market, at(1, "buy", offer="nothing", quantity=1, request=1)]),
        ("v15-buy-what-is-only-bought", "UNKNOWN_OFFER", [market, at(1, "buy", offer="wares-gel", quantity=1, request=1)]),
        ("v15-buy-without-gold", "NOT_ENOUGH_GOLD", [market, at(1, "buy", offer="wares-tonic", quantity=1, request=1)]),
        ("v15-buy-one-too-many", "NOT_ENOUGH_GOLD", [market, sale, at(2, "buy", offer="wares-ration", quantity=2, request=2)]),
        ("v15-sell-unknown-item", "ITEM_NOT_IN_INVENTORY", [market, at(1, "sell", uid="hero:99", quantity=1, request=1)]),
        ("v15-sell-more-than-held", "NOT_ENOUGH_ITEMS", [market, at(1, "sell", uid="hero:5", quantity=9, request=1)]),
        ("v15-sell-equipped", "ITEM_IS_EQUIPPED", [market, at(1, "equip", uid="hero:1", slot="weapon"), at(2, "sell", uid="hero:1", quantity=1, request=1)]),
        ("v15-sell-bound", "ITEM_BOUND", [market, at(1, "sell", uid="hero:4", quantity=1, request=1)]),
        ("v15-sell-quest-item", "QUEST_ITEM", [market, at(1, "sell", uid="hero:2", quantity=1, request=1)]),
        ("v15-sell-not-accepted", "ITEM_NOT_ACCEPTED", [market, at(1, "sell", uid="hero:8", quantity=1, request=1)]),
        ("v15-sell-what-a-quest-needs", "QUEST_ITEM", [at(0, "talk", npc="warden"), at(1, "choose", option="take-cleanup"), at(2, "leave"),
                                                       at(3, "talk", npc="peddler"), at(4, "sell", uid="hero:9", quantity=4, request=1)]),
        ("v15-repeated-request", "STALE_REQUEST", [market, sale, at(2, "sell", uid="hero:5", quantity=2, request=1)]),
        ("v15-skipped-request", "STALE_REQUEST", [market, at(1, "sell", uid="hero:5", quantity=2, request=2)]),
    ):
        add(name, trading(commands=script, ticks=50), code, "semantic")
    add("v15-buy-without-room", trading(lambda d: d["entities"][0]["inventory"].update(capacity=9), [
        market, at(1, "sell", uid="hero:5", quantity=2, request=1), at(2, "buy", offer="wares-ration", quantity=1, request=2)], 50), "INVENTORY_FULL", "semantic")


def travelling(edit=lambda d: None, commands=None, ticks=450):
    """LOTE055-A: o pátio dos mercadores no 0.16.0. Depois das compras o herói contorna o companheiro, contorna o Vigia e sobe a rampa,
    troca de destino no meio do caminho, desiste com o movimento manual, o cancelamento e o salto, seleciona sem atacar e, com o slime
    agressivo de volta (tick 303), substitui a viagem por uma habilidade e por um ataque e volta para casa sendo atingido."""

    def change(document):
        document["version"] = "0.16.0"
        document["travel"] = {"id": "yard-travel", "version": "0.1.0", "range": 30_000_000, "search": 4000}
        if commands is None:
            document["commands"] += [
                at(228, "collect-nearby"),  # libera o chão para o slime agressivo voltar
                at(230, "move-to", x=1_500_000, y=3_500_000),
                at(250, "move-to", x=6_000_000, y=1_500_000),
                at(262, "move-to", x=1_500_000, y=6_000_000),
                at(300, "move-to", x=1_500_000, y=1_500_000), at(306, "steer", heading=64), at(309, "stop"),
                at(312, "move-to", x=2_500_000, y=6_500_000), at(318, "cancel"),
                at(321, "move-to", x=1_500_000, y=1_500_000), at(327, "jump"),
                at(345, "move-to", x=2_000_000, y=3_500_000), at(347, "target", target="slime-a"),
                at(365, "move-to", x=1_500_000, y=6_000_000), at(367, "ability", ability="fortify"),
                at(380, "move-to", x=1_500_000, y=6_000_000), at(382, "attack", attack="slash"),
                at(420, "move-to", x=1_500_000, y=6_000_000)]
        edit(document)

    return trading(change, None if commands is None else commands, ticks)


def v16(add):
    add("travel-fight", travelling())
    home = at(230, "move-to", x=1_500_000, y=1_500_000)

    def block(**values):
        return lambda d: d["travel"].update(values)

    def then(*more):
        return lambda d: d.update(commands=sorted(d["commands"] + list(more), key=lambda c: c["tick"]))

    for name, edit in {
        "v16-no-travel": lambda d: d.pop("travel"),
        "v16-range-zero": block(range=0),
        "v16-range-beyond-limit": block(range=30_000_001),
        "v16-search-too-small": block(search=63),
        "v16-search-beyond-limit": block(search=4001),
        "v16-speed-is-not-a-field": block(speed=1),
        "v16-move-without-y": then({"tick": 700, "type": "move-to", "entity": "hero", "x": 1_500_000}),
        "v16-move-a-fraction": then(at(700, "move-to", x=1_500_000.5, y=1_500_000)),
        "v16-move-negative": then(at(700, "move-to", x=-1, y=1_500_000)),
        "v16-resume-with-destination": then(at(700, "resume-travel", x=1_500_000, y=1_500_000)),
    }.items():
        add(name, travelling(edit), "SCHEMA", "schema")
    add("v15-travel-is-not-a-field", trading(lambda d: d.update(travel={"id": "yard-travel", "version": "0.1.0", "range": 30_000_000, "search": 4000})),
        "SCHEMA", "schema")
    add("v15-move-is-not-a-command", trading(lambda d: d["commands"].append(home)), "SCHEMA", "schema")

    for name, code, script in (
        ("v16-move-onto-a-body", "DESTINATION_BLOCKED", [at(0, "move-to", x=1_500_000, y=2_500_000)]),
        ("v16-move-onto-an-npc", "DESTINATION_BLOCKED", [at(0, "move-to", x=3_000_000, y=1_000_000)]),
        ("v16-move-outside-the-world", "DESTINATION_BLOCKED", [at(0, "move-to", x=8_500_000, y=1_500_000)]),
        ("v16-move-onto-the-wall", "NO_ROUTE", [at(0, "move-to", x=3_250_000, y=6_000_000)]),
        ("v16-move-by-a-creature", "INVALID_DEFINITION", [at(0, "move-to", "slime-b", x=5_000_000, y=6_000_000)]),
        ("v16-resume-nothing", "NOTHING_TO_RESUME", [at(0, "resume-travel")]),
        ("v16-resume-a-walking-travel", "NOTHING_TO_RESUME", [at(0, "move-to", x=1_500_000, y=6_000_000), at(1, "resume-travel")]),
    ):
        add(name, travelling(commands=script, ticks=50), code, "semantic")
    add("v16-move-too-far", travelling(block(range=2_000_000), [at(0, "move-to", x=1_500_000, y=6_000_000)], 50), "OUT_OF_RANGE", "semantic")


def far_travelling(edit=lambda d: None, commands=(), ticks=50, version="0.17.0"):
    """LOTE058-A: o pátio da viagem alargado para 48 m e plano, com uma parede a 10 m que deixa 2 m de passagem, no 0.17.0.
    Os relevos do pátio de 8 m saem: eles fecham o caminho para leste."""

    def change(document):
        document["world"]["width"] = 48
        document["terrain"]["surfaces"] = [
            {"x0": 10_000_000, "y0": 0, "x1": 10_500_000, "y1": 6_000_000, "axis": "none", "h0": 3_000_000, "h1": 3_000_000}]
        document["version"] = version
        if version == "0.17.0":
            document["travel"] = {"id": "yard-travel", "version": "0.1.0", "range": 80_000_000, "search": 8000}
        edit(document)

    return travelling(change, list(commands), ticks)


def v17(add):
    beyond = at(0, "move-to", x=45_000_000, y=1_500_000)  # 43,5 m do herói: além do teto do 0.16.0
    add("long-travel", far_travelling(commands=[
        beyond, at(420, "move-to", x=1_500_000, y=6_000_000), at(500, "cancel"), at(510, "move-to", x=45_000_000, y=1_500_000),
        at(560, "move-to", x=46_000_000, y=7_000_000)], ticks=900))

    def block(**values):
        return lambda d: d["travel"].update(values)

    for name, edit in {"v17-range-beyond-limit": block(range=80_000_001), "v17-search-beyond-limit": block(search=8001)}.items():
        add(name, far_travelling(edit, [beyond]), "SCHEMA", "schema")
    add("v17-move-onto-the-wall", far_travelling(commands=[at(0, "move-to", x=10_250_000, y=3_000_000)]), "NO_ROUTE", "semantic")
    add("v17-move-exhausted", far_travelling(block(search=64), [beyond]), "SEARCH_EXHAUSTED", "semantic")
    add("v16-move-beyond-thirty", far_travelling(commands=[beyond], version="0.16.0"), "OUT_OF_RANGE", "semantic")


def crafting_block():
    """LOTE060-A: as duas receitas do pátio. A do colete é sintética, restrita aos testes: o catálogo não tem tecido nem couro."""
    def recipe(name, inputs, output):
        return {"id": name, "npc": "artisan", "when": [], "inputs": [{"item": i, "quantity": n} for i, n in inputs],
                "output": {"item": output[0], "quantity": output[1]}}

    return {"id": "yard-crafting", "version": "0.1.0", "recipes": [
        recipe("brew-tonic", [("slime-gel", 3)], ("tonic", 1)),
        recipe("synthetic-vest", [("slime-gel", 2), ("field-ration", 2)], ("padded-vest", 1))]}


def crafting(edit=lambda d: None, commands=None, ticks=50):
    """LOTE060-A: o pátio da viagem longa no 0.18.0, com uma artesã ao lado do herói. Ele fabrica o colete sintético e o tônico."""
    def change(document):
        document["version"] = "0.18.0"
        document["lore"]["npcs"].append({"id": "artisan", "name": "Artesã", "roles": ["dialogue", "crafter"], "x": 700_000, "y": 2_800_000, "heading": 0,
                                         "dialogue": "dlg-artisan", "visual": "villager-artisan"})
        document["lore"]["dialogues"].append({"id": "dlg-artisan", "nodes": [{"id": "start", "text": "Quer fabricar?", "options": [
            {"id": "bye", "text": "Opção bye.", "when": [], "then": [], "next": None}]}]})
        document["crafting"] = crafting_block()
        edit(document)

    script = [at(0, "talk", npc="artisan"), at(1, "craft", recipe="synthetic-vest", request=1), at(2, "craft", recipe="brew-tonic", request=2),
              at(3, "choose", option="bye")]
    return far_travelling(change, script if commands is None else commands, ticks)


def v18(add):
    add("crafting-fight", crafting())
    bench, brew = at(0, "talk", npc="artisan"), at(1, "craft", recipe="brew-tonic", request=1)

    def recipe(index=0, **values):
        return lambda d: d["crafting"]["recipes"][index].update(values)

    def pile(item, quantity=1):
        return {"item": item, "quantity": quantity}

    def chain(*recipes):
        return lambda d: d["crafting"].update(recipes=[
            {"id": f"step-{k}", "npc": "artisan", "when": [], "inputs": [pile(*taken)], "output": pile(*made)}
            for k, (taken, made) in enumerate(recipes)])

    def then(*more):
        return lambda d: d.update(commands=sorted(d["commands"] + list(more), key=lambda c: c["tick"]))

    for name, edit in {
        "v18-no-crafting": lambda d: d.pop("crafting"),
        "v18-no-recipes": lambda d: d["crafting"].update(recipes=[]),
        "v18-recipe-without-inputs": recipe(inputs=[]),
        "v18-input-quantity-zero": recipe(inputs=[pile("slime-gel", 0)]),
        "v18-output-beyond-limit": recipe(output=pile("tonic", 1000)),
        "v18-recipe-has-no-fee": recipe(gold=5),
        "v18-craft-without-request": then(at(10, "craft", recipe="brew-tonic")),
        "v18-craft-has-no-quantity": then(at(10, "craft", recipe="brew-tonic", request=3, quantity=2)),
    }.items():
        add(name, crafting(edit), "SCHEMA", "schema")
    add("v17-crafting-is-not-a-field", far_travelling(lambda d: d.update(crafting=crafting_block())), "SCHEMA", "schema")
    add("v17-crafter-is-not-a-role", far_travelling(lambda d: d["lore"]["npcs"][0].update(roles=["dialogue", "crafter"])), "SCHEMA", "schema")
    add("v17-craft-is-not-a-command", far_travelling(commands=[at(0, "craft", recipe="brew-tonic", request=1)]), "SCHEMA", "schema")

    for name, code, edit in (
        ("v18-recipe-by-a-merchant", "INVALID_DEFINITION", recipe(npc="peddler")),
        ("v18-recipe-by-an-unknown-npc", "UNKNOWN_NPC", recipe(npc="nobody")),
        ("v18-recipe-of-an-unknown-input", "UNKNOWN_ITEM", recipe(inputs=[pile("diamond")])),
        ("v18-recipe-of-an-unknown-output", "UNKNOWN_ITEM", recipe(output=pile("diamond"))),
        ("v18-duplicate-recipe", "INVALID_DEFINITION", recipe(1, id="brew-tonic")),
        ("v18-same-input-twice", "INVALID_DEFINITION", recipe(inputs=[pile("slime-gel"), pile("slime-gel")])),
        ("v18-equipment-two-at-once", "INVALID_QUANTITY", recipe(1, output=pile("padded-vest", 2))),
        ("v18-recipe-consumes-a-bound-item", "INVALID_DEFINITION", recipe(inputs=[pile("lucky-charm")])),
        ("v18-recipe-makes-a-quest-item", "INVALID_DEFINITION", recipe(output=pile("training-staff"))),
        ("v18-recipe-feeds-itself", "INVALID_DEFINITION", recipe(inputs=[pile("tonic")])),
        ("v18-recipes-in-a-circle", "INVALID_DEFINITION", chain((("tonic",), ("field-ration",)), (("field-ration",), ("tonic",)))),
        ("v18-craft-bought-to-sell-at-a-profit", "INVALID_DEFINITION", chain((("field-ration",), ("tonic", 2)))),
        ("v18-craft-bought-to-sell-even", "INVALID_DEFINITION", chain((("field-ration", 2), ("padded-vest",)))),
        ("v18-craft-chain-to-sell-at-a-profit", "INVALID_DEFINITION", chain((("field-ration",), ("slime-gel",)), (("slime-gel",), ("tonic", 2)))),
    ):
        add(name, crafting(edit), code, "semantic")

    accept = [at(0, "talk", npc="warden"), at(1, "choose", option="take-cleanup"), at(2, "leave"), at(3, "talk", npc="artisan")]
    for name, code, script in (
        ("v18-craft-without-talk", "NO_CONVERSATION", [at(0, "craft", recipe="brew-tonic", request=1)]),
        ("v18-craft-with-another-npc", "UNKNOWN_RECIPE", [at(0, "talk", npc="peddler"), brew]),
        ("v18-craft-unknown-recipe", "UNKNOWN_RECIPE", [bench, at(1, "craft", recipe="nothing", request=1)]),
        ("v18-craft-repeated-request", "STALE_REQUEST", [bench, brew, at(2, "craft", recipe="brew-tonic", request=1)]),
        ("v18-craft-skipped-request", "STALE_REQUEST", [bench, at(1, "craft", recipe="brew-tonic", request=2)]),
        ("v18-craft-without-materials", "NOT_ENOUGH_ITEMS", [bench, brew, at(2, "craft", recipe="brew-tonic", request=2)]),
        ("v18-craft-what-a-quest-needs", "QUEST_ITEM", accept + [at(4, "craft", recipe="synthetic-vest", request=1), at(5, "craft", recipe="brew-tonic", request=2)]),
    ):
        add(name, crafting(commands=script), code, "semantic")
    for name, code, edit in (
        ("v18-craft-below-level", "LEVEL_TOO_LOW", recipe(when=[{"kind": "level", "min": 2}])),
        ("v18-craft-without-the-quest", "CONDITION_NOT_MET", recipe(when=[{"kind": "quest", "quest": "patrol", "is": ["done"]}])),
    ):
        add(name, crafting(edit, [bench, brew]), code, "semantic")
    add("v18-craft-without-room", crafting(lambda d: d["entities"][0]["inventory"].update(capacity=9),
                                           [bench, at(1, "craft", recipe="synthetic-vest", request=1)]), "INVENTORY_FULL", "semantic")


def golden(dotnet, names):
    """Grava o resultado de cada cenário válido pedido, depois de dois processos darem os mesmos bytes."""
    headless = ROOT.parent / "src" / "Rea.Headless" / "bin" / "Release" / "net10.0" / "Rea.Headless.dll"
    for name in names:
        command = [dotnet, str(headless), str(ROOT / "valid" / f"{name}.json")]
        first, second = (subprocess.run(command, capture_output=True, timeout=300, check=True).stdout for _ in range(2))
        if first != second:
            raise SystemExit(f"two processes gave different results for {name}")
        (ROOT / "valid" / f"{name}.result.json").write_bytes(first)
        print(f"wrote valid/{name}.result.json ({len(first)} bytes)")


def demo():
    """client/field-scenario.json é a conversão de demo-scenario.json: os saves antigos do cliente migram para ela."""
    client = ROOT.parent / "client"
    old = json.loads((client / "demo-scenario.json").read_text(encoding="utf-8"))
    new = {}
    for key, value in old.items():
        new[key] = value
        if key == "rules":
            new["simulation"] = {"tickRate": 30, "unit": 1_000_000, "recovery": 30, "reach": 500_000}
    for entity in new["entities"]:
        entity.update(x=entity["x"] * 1_000_000 + 500_000, y=entity["y"] * 1_000_000 + 500_000,
                      speed=5_555_556 if entity["kind"] == "character" else 1_500_000)
    del new["commands"]
    new.update(version="0.3.0", ticks=0, commands=[])
    (client / "field-scenario.json").write_text(json.dumps(new, indent=2) + "\n", encoding="utf-8", newline="\n")
    terrain(client, new)


# Área experimental original (LOTE-045-B), no mundo de 10 x 10 m do cliente do LOTE-045-A (um save de lá migra para cá):
# escada, rampa suave e íngreme, caixas, parede e plataforma. Dados sintéticos; nada aqui é do Perfect World.
PROVING_GROUND = [
    surface(2.5, 0.5, 3.25, 2.5, 0.25), surface(3.25, 0.5, 4, 2.5, 0.5), surface(4, 0.5, 4.75, 2.5, 0.75),
    surface(4.75, 0.5, 5.5, 2.5, 1.0), surface(5.5, 0.5, 8.5, 2.5, 1.0),        # escada que sobe andando e seu patamar
    surface(1, 4, 5, 6, 0, 1.0, "x"), surface(5, 4, 8.5, 6.5, 1.0),             # rampa suave e patamar
    surface(0.5, 7, 2.5, 9, 0, 2.5, "y"),                                        # íngreme demais: vale como parede
    surface(3, 7, 4, 8, 0.8), surface(4.5, 7, 5.5, 8, 2.0),                      # caixa que se pula e caixa que não
    surface(8, 6.5, 8.3, 9.5, 3.0), surface(6, 8, 7, 9, 1.0),                    # parede e plataforma
]


def terrain(client, flat):
    document = copy.deepcopy(flat)
    document.update(version="0.4.0", terrain={"id": "proving-ground", "version": "0.1.0", "base": 0, "surfaces": PROVING_GROUND},
                    physics=dict(PHYSICS))
    ordered = {key: document[key] for key in ("contract", "version", "synthetic", "seed", "world", "rules", "simulation", "terrain", "physics",
                                              "skills", "items", "entities", "ticks", "commands")}
    (client / "terrain-scenario.json").write_text(json.dumps(ordered, indent=2) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    if sys.argv[1:2] == ["--golden"]:
        golden(sys.argv[2], sys.argv[3:])
    else:
        main()
