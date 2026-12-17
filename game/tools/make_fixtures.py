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

    (ROOT / "index.json").write_text(json.dumps({"fixtures": index}, indent=2) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
