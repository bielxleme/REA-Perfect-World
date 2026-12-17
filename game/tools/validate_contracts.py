"""Validação independente dos contratos com a biblioteca Python `jsonschema` (MIT).

Não usa nada do código C#: confere os schemas, o veredito de cada fixture e, para os resultados
passados como argumento, o schema e o hash canônico.
"""
import hashlib
import json
import os
import sys
from pathlib import Path

# Dependências instaladas com `pip --target` (um venv do Python da Store escapa do Job Object).
if os.environ.get("REA_PYDEPS"):
    sys.path.insert(0, os.environ["REA_PYDEPS"])

from jsonschema import Draft202012Validator  # noqa: E402
from referencing import Registry  # noqa: E402
from referencing.exceptions import NoSuchResource  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent


def no_remote(uri):
    raise NoSuchResource(ref=uri)


def reject_duplicates(pairs):
    document = dict(pairs)
    if len(document) != len(pairs):
        raise ValueError("duplicate key")
    return document


def reject_constant(name):
    raise ValueError(f"non-standard constant {name}")


def load(path):
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=reject_duplicates, parse_constant=reject_constant)


def validator(name):
    schema = load(ROOT / "contracts" / name)
    Draft202012Validator.check_schema(schema)
    return Draft202012Validator(schema, registry=Registry(retrieve=no_remote))


def main(results):
    scenario, result = validator("scenario-0.1.schema.json"), validator("result-0.1.schema.json")
    failures, checks = [], 2
    for fixture in load(ROOT / "fixtures" / "index.json")["fixtures"]:
        checks += 1
        try:
            verdict = "accepted" if scenario.is_valid(load(ROOT / "fixtures" / fixture["file"])) else "schema"
        except ValueError:
            verdict = "syntax"
        layer = fixture.get("layer")
        expected = layer if layer in ("schema", "syntax") else "accepted"  # semântica é do Core
        if verdict != expected:
            failures.append(f"{fixture['file']}: expected {expected}, got {verdict}")

    for path in [ROOT / "fixtures" / "valid" / "walk.result.json", *map(Path, results)]:
        document = load(path)
        checks += 1
        if not result.is_valid(document):
            failures.append(f"{path.name}: result does not match the schema")
        elif document["status"] == "ok":
            checks += 1
            body = {key: document[key] for key in ("tick", "entities", "events")}
            canonical = json.dumps(body, separators=(",", ":")).encode("utf-8")
            if hashlib.sha256(canonical).hexdigest() != document["sha256"]:
                failures.append(f"{path.name}: sha256 differs from the independent computation")

    for failure in failures:
        print(f"FAIL {failure}")
    print(f"independent contract validation: {checks - len(failures)}/{checks} checks passed")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
