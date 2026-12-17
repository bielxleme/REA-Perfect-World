"""Gera as fixtures sintéticas. Rode só para mudar o conjunto; os arquivos são versionados."""
import copy
import json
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


if __name__ == "__main__":
    main()
