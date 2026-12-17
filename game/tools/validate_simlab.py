"""Validação independente do Simulation Lab (LOTE-040). Não usa nada do código C#.

Uso: python -I -B tools/validate_simlab.py <experimento.json> <relatorio.json> [--replay <variante> <rodada> <resultado.json>]...

Confere os schemas, o SHA-256 do experimento e do relatório, recalcula as sementes (SplitMix64), as
variantes, todas as métricas, distribuições, divergências e indicadores a partir dos registros das
rodadas e refaz as análises exatas (níveis, progressão, limites, dano esperado) com as fórmulas
reescritas aqui a partir da especificação. `--replay` confere o SHA-256 de um resultado produzido por
outro executável (Rea.Headless ou Rea.SimTool replay) contra o registro da rodada. Inteiros sem float.
"""
import hashlib
import json
import sys
from fractions import Fraction
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import validate_contracts as contracts  # noqa: E402  (mesmo leitor exato de números e o jsonschema local)

MASK = (1 << 64) - 1
GAMMA = 0x9E3779B97F4A7C15
INT64_MAX = (1 << 63) - 1
SEARCH_BITS = 4096
MAX_CONTRACT_XP = 10 ** 1000 - 1
BINS = 10
DEFAULTS = {
    "xpScale": 100, "xpExponent": 3, "healthBase": 50, "healthPerVitality": 10, "healthPerLevel": 5,
    "energyBase": 20, "energyPerIntellect": 5, "energyPerLevel": 2, "attackPerStrength": 2,
    "attackPerAgility": 1, "attackPerLevel": 1, "defensePerVitality": 1, "defensePerAgility": 1,
    "damageBase": 90, "rollRange": 21, "mitigation": 100, "healPerIntellect": 2, "healPerLevel": 1,
    "rewardPercent": 100,
}
NOTICE = ("EXPERIMENTAL. Synthetic data only. No fidelity to Perfect World is claimed; indicators flag cases "
          "to investigate and are not a balance verdict.")


# --- aritmética ---

def splitmix(seed, count):
    """Os `count` primeiros valores do SplitMix64 (domínio público), escritos de novo aqui."""
    state, values = seed & MASK, []
    for _ in range(count):
        state = (state + GAMMA) & MASK
        z = state
        z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & MASK
        z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & MASK
        values.append(z ^ (z >> 31))
    return values


def half_up(numerator, denominator):
    magnitude = (2 * abs(numerator) + denominator) // (2 * denominator)
    return -magnitude if numerator < 0 else magnitude


def decimal(value, places=6):
    scaled = half_up(value.numerator * 10 ** places, value.denominator)
    digits = str(abs(scaled)).rjust(places + 1, "0")
    text = f"{digits[:-places]}.{digits[-places:]}" if places else digits
    return f"-{text}" if scaled < 0 else text


def rational(value):
    value = Fraction(value)
    return {"numerator": str(value.numerator), "denominator": str(value.denominator), "decimal": decimal(value)}


def iroot(n, k):
    if n < 2 or k == 1:
        return n
    r = 1 << (n.bit_length() // k + 1)
    while True:  # Newton inteiro decrescente
        s = ((k - 1) * r + n // r ** (k - 1)) // k
        if s >= r:
            break
        r = s
    while r ** k > n:
        r -= 1
    while (r + 1) ** k <= n:
        r += 1
    return r


def permille(count, total):
    return 0 if total == 0 else half_up(count * 1000, total)


def summary(values):
    values = sorted(values)
    if not values:
        return None
    n, total = len(values), sum(values)

    def rank(p):
        return values[-(-p * n // 100) - 1]

    return {"count": n, "min": str(values[0]), "p50": str(rank(50)), "p90": str(rank(90)), "max": str(values[-1]),
            "sum": str(total), "mean": rational(Fraction(total, n)),
            "variance": rational(Fraction(n * sum(v * v for v in values) - total * total, n * n))}


# --- fórmulas (especificação de rea.synthetic.basic 1.0.0 e rea.simlab.parametric 0.1.0) ---

class Formulas:
    def __init__(self, parameters):
        self.p = dict(DEFAULTS, **parameters)

    def xp(self, level):
        return self.p["xpScale"] * (level - 1) ** self.p["xpExponent"]

    def level(self, experience):
        return iroot(experience // self.p["xpScale"], self.p["xpExponent"]) + 1

    def stats(self, level, a, weapon, armor):
        p, s, v, g, i = self.p, a["strength"], a["vitality"], a["agility"], a["intellect"]
        return {"maxHealth": p["healthBase"] + p["healthPerVitality"] * v + p["healthPerLevel"] * (level - 1),
                "maxEnergy": p["energyBase"] + p["energyPerIntellect"] * i + p["energyPerLevel"] * (level - 1),
                "attack": p["attackPerStrength"] * s + p["attackPerAgility"] * g + p["attackPerLevel"] * (level - 1) + weapon,
                "defense": p["defensePerVitality"] * v + p["defensePerAgility"] * g + armor}

    def damage(self, attack, defense, power, roll):
        return max(1, half_up(attack * power * (self.p["damageBase"] + roll), 100 * (self.p["mitigation"] + defense)))

    def reward(self, base):
        return half_up(base * self.p["rewardPercent"], 100)


def variants_of(experiment):
    """Variantes esperadas: os conjuntos em ordem, depois cada valor de cada varredura."""
    found, sets = [], {}
    for item in experiment["formulaSets"]:
        parameters = dict(item.get("parameters", {}))
        found.append((item["label"], item["formulas"], item["version"], parameters))
        sets[item["label"]] = (item["formulas"], item["version"], parameters)
    for sweep in experiment["sweeps"]:
        formulas, version, parameters = sets[sweep["set"]]
        for value in sweep["values"]:
            found.append((f"{sweep['set']}.{sweep['parameter'].lower()}.{value}", formulas, version,
                          dict(parameters, **{sweep["parameter"]: value})))
    return found


def loadout(entity, items, level, equipped):
    attributes = dict(entity["attributes"])
    weapon = armor = 0
    chosen = []
    if equipped:
        for slot in ("weapon", "armor", "accessory"):
            item = next((items[i] for i in entity["inventory"] if items[i]["slot"] == slot and level >= items[i]["level"]), None)
            if item is None:
                continue
            chosen.append(item["id"])
            effects = item["effects"]
            for name in attributes:
                attributes[name] += effects.get(name, 0)
            weapon += effects.get("attack", 0)
            armor += effects.get("defense", 0)
    return attributes, weapon, armor, chosen


def stats_of(f, entity, items, level, equipped):
    attributes, weapon, armor, chosen = loadout(entity, items, level, equipped)
    values = f.stats(level, attributes, weapon, armor)
    overflow = any(v > INT64_MAX for v in [*attributes.values(), weapon, armor])
    fits = not overflow and all(-INT64_MAX - 1 <= v <= INT64_MAX for v in values.values())
    return values, chosen, fits


def largest(holds):
    """Maior L em [1, 2^SEARCH_BITS] com holds(L) (monótona); None se vale em 2^SEARCH_BITS; 0 se nem em 1."""
    if not holds(1):
        return 0
    if holds(1 << SEARCH_BITS):
        return None
    low, high = 1, 1 << SEARCH_BITS
    while high - low > 1:
        middle = (low + high) // 2
        low, high = (middle, high) if holds(middle) else (low, middle)
    return low


def expected_analysis(experiment, index, f):
    scenario, spec = experiment["scenario"], experiment["analysis"]
    items = {item["id"]: item for item in scenario["items"]}
    skills = {skill["id"]: skill for skill in scenario["skills"]}
    entities = {entity["id"]: entity for entity in scenario["entities"]}
    attacker, defender = entities[spec["attacker"]], entities[spec["defender"]]
    a_level, d_level = f.level(int(attacker["experience"])), f.level(int(defender["experience"]))

    levels = []
    for text in spec["levels"]:
        level = int(text)
        row = {"level": text, "experience": str(f.xp(level))}
        for name, equipped in (("bare", False), ("equipped", True)):
            values, chosen, fits = stats_of(f, attacker, items, level, equipped)
            row[name] = {"items": chosen, **{k: str(v) for k, v in values.items()}, "fitsInt64": fits}
        levels.append(row)

    progression = []
    reward_base = int(defender.get("reward", "0"))
    for level in range(1, spec["progressionMaxLevel"] + 1):
        nxt, reward = f.xp(level + 1) - f.xp(level), f.reward(reward_base)
        progression.append({"level": str(level), "experience": str(f.xp(level)), "next": str(nxt), "reward": str(reward),
                            "kills": str(-(-nxt // reward)) if reward > 0 else None})

    max_int64 = largest(lambda level: stats_of(f, attacker, items, level, True)[2])
    root = iroot(MAX_CONTRACT_XP // f.p["xpScale"], f.p["xpExponent"]) + 1
    max_digits = None if root >= 1 << SEARCH_BITS else root
    checked = {int(t) for t in spec["levels"]} | set(range(1, spec["progressionMaxLevel"] + 2))
    for limit in (max_int64, max_digits):
        if limit:
            checked |= {limit, limit + 1}
    failures = sum(1 for level in checked
                   if f.level(f.xp(level)) != level or (level > 1 and f.level(f.xp(level) - 1) != level - 1))

    def row(source, target, skill, power, source_level, target_level):
        a, _, _ = stats_of(f, source, items, source_level, True)
        d, _, _ = stats_of(f, target, items, target_level, True)
        amounts = [f.damage(a["attack"], d["defense"], power, r) for r in range(f.p["rollRange"])]
        return {"from": source["id"], "to": target["id"], "skill": skill, "power": power, "min": str(min(amounts)),
                "max": str(max(amounts)), "mean": rational(Fraction(sum(amounts), len(amounts))),
                "targetHealth": str(d["maxHealth"]), "hitsMin": str(-(-d["maxHealth"] // max(amounts))),
                "hitsMax": str(-(-d["maxHealth"] // min(amounts)))}

    damage = [row(attacker, defender, None, 100, a_level, d_level)]
    damage += [row(attacker, defender, s, skills[s]["power"], a_level, d_level)
               for s in attacker["skills"] if skills[s]["kind"] == "damage"]
    damage.append(row(defender, attacker, None, 100, d_level, a_level))
    return {"variant": index, "attacker": attacker["id"], "defender": defender["id"], "levels": levels,
            "progression": progression,
            "limits": {"maxLevelInt64": None if max_int64 is None else str(max_int64),
                       "maxLevelContractExperience": None if max_digits is None else str(max_digits),
                       "searchBits": SEARCH_BITS, "roundTripChecked": len(checked), "roundTripFailures": failures},
            "expectedDamage": damage}


def expected_metrics(experiment, index, runs, buckets):
    count = len(runs)
    outcomes = {name: sum(1 for r in runs if r["outcome"] == name) for name in ("character", "creature", "timeout", "rejected")}
    hits = sum(r["hits"] for r in runs)
    with_hits = [r for r in runs if r["hits"] > 0]
    min_hit = min((r["minHit"] for r in with_hits), default=0)
    max_hit = max((r["maxHit"] for r in runs), default=0)
    defeats, one_shots = sum(r["defeats"] for r in runs), sum(r["oneShots"] for r in runs)
    damage = sum(int(r["damage"]) for r in runs)
    max_value = max((int(r["maxValue"]) for r in runs), default=0)
    width = -(-(experiment["maxTicks"] + 1) // BINS)
    histogram = [0] * BINS
    for r in runs:
        histogram[min(BINS - 1, r["ticks"] // width)] += 1
    return {
        "variant": index, "runs": count, "outcomes": outcomes,
        "characterWinPermille": permille(outcomes["character"], count),
        "timeoutPermille": permille(outcomes["timeout"], count),
        "ticks": summary([r["ticks"] for r in runs]),
        "tickHistogram": {"width": width, "counts": histogram},
        "damage": summary([int(r["damage"]) for r in runs]),
        "hits": hits, "hitMean": rational(Fraction(damage, hits)) if hits else None,
        "minHit": min_hit, "maxHit": max_hit, "hitSpread": max_hit // min_hit if min_hit else 0,
        "hitBuckets": buckets,
        "defeats": defeats, "oneShots": one_shots, "oneShotPermille": permille(one_shots, defeats),
        "casts": sum(r["casts"] for r in runs), "healed": str(sum(int(r["healed"]) for r in runs)),
        "experience": summary([int(r["experience"]) for r in runs]),
        "levels": summary([int(r["levels"]) for r in runs]),
        "firstLevelTick": summary([r["firstLevelTick"] for r in runs if r["firstLevelTick"] is not None]),
        "maxValue": str(max_value), "headroomBits": 63 - abs(max_value).bit_length(),
    }


def fraction_of(value):
    return Fraction(int(value["numerator"]), int(value["denominator"]))


def validate(experiment_path, report_path, replays=()):
    failures, checks = [], 0

    def check(condition, message):
        nonlocal checks
        checks += 1
        if not condition:
            failures.append(message)
        return condition

    raw = Path(experiment_path).read_bytes()
    experiment, report = contracts.loads(raw.decode("utf-8")), contracts.load(Path(report_path))
    for document, schema in ((experiment, "simlab-experiment-0.1.schema.json"), (report, "simlab-report-0.1.schema.json")):
        validator = contracts.validator(schema, ("scenario-0.2.schema.json",))
        if not check(validator.is_valid(document), f"{schema}: {next(iter(validator.iter_errors(document)), None)}"):
            return failures, checks
    check(report["experiment"]["sha256"] == hashlib.sha256(raw).hexdigest(), "experiment sha256")
    body = {k: v for k, v in report.items() if k not in ("contract", "version", "status", "sha256")}
    canonical = json.dumps(body, separators=(",", ":"), ensure_ascii=True).encode("utf-8")
    check(hashlib.sha256(canonical).hexdigest() == report["sha256"], "report sha256")
    check(report["notice"] == NOTICE and report["synthetic"] is True, "notice")
    check(report["verification"]["mismatches"] == 0, "replay mismatches reported by the lab")

    expected_variants = variants_of(experiment)
    check(len(report["variants"]) == len(expected_variants), "variant count")
    formulas = []
    for index, (variant, (label, formula_id, version, parameters)) in enumerate(zip(report["variants"], expected_variants)):
        parametric = formula_id == "rea.simlab.parametric"
        full = dict(DEFAULTS, **parameters) if parametric else {}
        fingerprint = hashlib.sha256("".join(f"{k}={full[k]}\n" for k in DEFAULTS).encode()).hexdigest() if parametric else None
        check((variant["index"], variant["label"], variant["formulas"], variant["version"], variant["status"],
               variant["parameters"], variant["parametersSha256"])
              == (index, label, formula_id, version, "EXPERIMENTAL", full, fingerprint), f"variant {index}")
        formulas.append(Formulas(parameters if parametric else {}))

    runs, total = experiment["runs"], experiment["runs"] * len(expected_variants)
    records = report["runs"]
    if not check(len(records) == total, "run count"):
        return failures, checks
    seeds = [value >> 1 for value in splitmix(experiment["seed"], runs)]
    for index, record in enumerate(records):
        check((record["variant"], record["run"], record["seed"]) == (index // runs, index % runs, seeds[index % runs]),
              f"run {index}: order or seed")
        check((record["result"] is None) == (record["outcome"] == "rejected") == (record["error"] is not None),
              f"run {index}: result, outcome and error disagree")
        check(record["ticks"] <= experiment["maxTicks"] and (record["outcome"] != "timeout" or record["ticks"] == experiment["maxTicks"]),
              f"run {index}: ticks")

    metrics = []
    for index, metric in enumerate(report["metrics"]):
        mine = [r for r in records if r["variant"] == index]
        expected = expected_metrics(experiment, index, mine, metric["hitBuckets"])
        check(sum(metric["hitBuckets"]) == expected["hits"] and len(metric["hitBuckets"]) == 64, f"metrics {index}: hit buckets")
        check(metric == expected, f"metrics {index}: differ from the recomputation "
              f"{[k for k in expected if metric.get(k) != expected[k]]}")
        metrics.append(expected)

    analyses = []
    for index, analysis in enumerate(report["analysis"]):
        expected = expected_analysis(experiment, index, formulas[index])
        check(analysis == expected, f"analysis {index}: differs {[k for k in expected if analysis.get(k) != expected[k]]}")
        analyses.append(expected)

    divergences = []
    for index in range(1, len(metrics)):
        differs = sum(1 for run in range(runs) if records[run]["outcome"] != records[index * runs + run]["outcome"])
        delta = fraction_of(analyses[index]["expectedDamage"][0]["mean"]) - fraction_of(analyses[0]["expectedDamage"][0]["mean"])
        ticks = fraction_of(metrics[index]["ticks"]["mean"]) - fraction_of(metrics[0]["ticks"]["mean"])
        divergences.append({"variant": index, "baseline": 0, "outcomeDiffers": differs,
                            "outcomeDiffersPermille": permille(differs, runs),
                            "characterWinPermilleDelta": metrics[index]["characterWinPermille"] - metrics[0]["characterWinPermille"],
                            "meanTicksDelta": rational(ticks), "expectedAttackDelta": rational(delta)})
    check(report["divergences"] == divergences, "divergences")

    limits = experiment["indicators"]
    flags = []
    for index, m in enumerate(metrics):
        rows = [("characterWinPermille", m["characterWinPermille"], limits["characterWinPermille"]["min"], limits["characterWinPermille"]["max"]),
                ("timeoutPermille", m["timeoutPermille"], None, limits["timeoutPermilleMax"]),
                ("oneShotPermille", m["oneShotPermille"], None, limits["oneShotPermilleMax"]),
                ("hitSpread", m["hitSpread"], None, limits["hitSpreadMax"]),
                ("headroomBits", m["headroomBits"], limits["headroomBitsMin"], None),
                ("rejected", m["outcomes"]["rejected"], None, limits["rejectedMax"])]
        if index > 0:
            rows.append(("divergencePermille", divergences[index - 1]["outcomeDiffersPermille"], None, limits["divergencePermilleMax"]))
        for name, value, low, high in rows:
            flagged = (low is not None and value < low) or (high is not None and value > high)
            flags.append({"indicator": name, "variant": index, "value": value, "min": low, "max": high,
                          "state": "FLAGGED" if flagged else "OK"})
    check(report["indicators"] == flags, "indicators")

    for variant, run, path in replays:
        document = contracts.load(Path(path))
        record = records[int(variant) * runs + int(run)]
        check(document.get("status") == "ok" and document.get("sha256") == record["result"],
              f"replay {variant}/{run}: {Path(path).name} does not match the recorded result")
        found, counted = contracts.check_result(Path(path), document, {"0.2.0": contracts.validator("result-0.2.schema.json")})
        failures += found
        checks += counted
    return failures, checks


def main(arguments):
    if len(arguments) < 2:
        print(__doc__)
        return 64
    replays, rest = [], arguments[2:]
    while rest:
        if rest[0] != "--replay" or len(rest) < 4:
            print(__doc__)
            return 64
        replays.append(tuple(rest[1:4]))
        rest = rest[4:]
    failures, checks = validate(arguments[0], arguments[1], replays)
    for failure in failures:
        print(f"FAIL {failure}")
    print(f"independent simlab validation: {checks - len(failures)}/{checks} checks passed")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
