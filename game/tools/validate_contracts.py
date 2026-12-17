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
           "0.2.0": ("scenario-0.2.schema.json", "result-0.2.schema.json")}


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
    return validator("save-0.1.schema.json", ("scenario-0.2.schema.json", "result-0.2.schema.json"))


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
        if not schema.is_valid(document):
            failures.append(f"{label}: does not match rea.save 0.1.0")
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
    if entity["attack"] < base_attack or entity["defense"] < a["vitality"] + a["agility"]:
        problems.append(f"{entity['id']}: attack or defense below the formula without equipment")
    if not 0 <= entity["health"] <= entity["maxHealth"] or not 0 <= entity["energy"] <= entity["maxEnergy"]:
        problems.append(f"{entity['id']}: resource outside [0, max]")
    if entity["alive"] != (entity["health"] > 0):
        problems.append(f"{entity['id']}: alive flag disagrees with health")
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
    body = {key: document[key] for key in keys}
    canonical = json.dumps(body, separators=(",", ":"), ensure_ascii=True).encode("utf-8")
    if hashlib.sha256(canonical).hexdigest() != document["sha256"]:
        failures.append(f"{path.name}: sha256 differs from the independent computation")
    if version == "0.2.0":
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
    failures, checks = [], 4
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

    schema = save_validator()
    checks += 1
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
