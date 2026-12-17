"""Simulation Lab de ponta a ponta, com processos reais (LOTE-040).

Uso: python -I -B tools/test_simlab.py <dotnet> <pasta-de-saída>
Deixa em <pasta-de-saída>: report.json, replay-0-3.json e headless-0-3.json (para o validador independente).

1. Dois processos produzem o mesmo relatório byte a byte; `verify` reproduz todas as rodadas.
2. Execução incremental (orçamento de 7 rodadas por processo) e processos mortos logo após um
   checkpoint, depois retomados: o relatório final é o mesmo da execução contínua.
3. Checkpoint adulterado, de outro experimento ou truncado é recusado.
4. Replay e exportação: o cenário exportado roda no Rea.Headless com o mesmo resultado.
5. O validador independente detecta adulterações coerentes (SHA-256 recalculado) do relatório.
"""
import copy
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import validate_simlab  # noqa: E402

GAME = Path(__file__).resolve().parent.parent
TOOL = GAME / "src" / "Rea.SimTool" / "bin" / "Release" / "net10.0" / "Rea.SimTool.dll"
HEADLESS = GAME / "src" / "Rea.Headless" / "bin" / "Release" / "net10.0" / "Rea.Headless.dll"
EXPERIMENT = GAME / "simlab" / "duel-basic.json"
checks = 0


def check(condition, message):
    global checks
    checks += 1
    if not condition:
        raise SystemExit(f"FAIL {message}")


def tool(dotnet, *arguments, crash=None, program=TOOL):
    environment = {k: v for k, v in os.environ.items() if not k.startswith("REA_SIMLAB")}
    if crash:
        environment["REA_SIMLAB_CRASH_AFTER"] = str(crash)
    return subprocess.run([dotnet, str(program), *map(str, arguments)], capture_output=True, env=environment, timeout=300)


def resign(report):
    """Recalcula o SHA-256 do relatório: só a recomputação semântica pode acusar a adulteração."""
    body = {k: v for k, v in report.items() if k not in ("contract", "version", "status", "sha256")}
    report["sha256"] = hashlib.sha256(json.dumps(body, separators=(",", ":"), ensure_ascii=True).encode()).hexdigest()
    return report


def arithmetic():
    check(validate_simlab.half_up(5, 10) == 1 and validate_simlab.half_up(-5, 10) == -1 and validate_simlab.half_up(4, 10) == 0, "half_up")
    check(validate_simlab.decimal(validate_simlab.Fraction(2, 3)) == "0.666667", "decimal")
    check(all(validate_simlab.iroot(n ** 3 + d, 3) == n for n in (1, 2, 10 ** 40) for d in (0, 1)) and validate_simlab.iroot(0, 3) == 0, "iroot")
    # Vetor publicado do SplitMix64 (semente 0): 0xE220A8397B1DCDAF.
    check(validate_simlab.splitmix(0, 1) == [0xE220A8397B1DCDAF], "splitmix64 reference value")


def main(dotnet, output):
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    arithmetic()
    report = output / "report.json"
    first = tool(dotnet, "run", EXPERIMENT, report)
    check(first.returncode == 0, f"run exit {first.returncode} {first.stderr!r}")
    expected = report.read_bytes()
    again = tool(dotnet, "run", EXPERIMENT, output / "again.json")
    check(again.returncode == 0 and (output / "again.json").read_bytes() == expected, "second process differs")
    check(tool(dotnet, "verify", EXPERIMENT, report).returncode == 0, "verify")

    checkpoint, incremental = output / "lab.ckpt", output / "incremental.json"
    invocations = 0
    while True:
        invocations += 1
        step = tool(dotnet, "run", EXPERIMENT, incremental, "--checkpoint", checkpoint, "--budget", 7)
        if step.returncode == 0:
            break
        check(step.returncode == 3 and invocations < 100, f"incremental exit {step.returncode} {step.stderr!r}")
    check(invocations == 29 and incremental.read_bytes() == expected, f"incremental run differs after {invocations} invocations")
    check(not Path(f"{checkpoint}.tmp").exists() and not Path(f"{checkpoint}.lock").exists(), "temporary or lock file left behind")

    for crash in (1, 3, 7, 19):
        killed, resumed = output / f"killed-{crash}.ckpt", output / f"killed-{crash}.json"
        died = tool(dotnet, "run", EXPERIMENT, resumed, "--checkpoint", killed, crash=crash)
        check(died.returncode not in (0, 2, 3) and killed.exists() and not resumed.exists(), f"crash {crash}: exit {died.returncode}")
        saved = json.loads(killed.read_bytes())["next"]
        check(saved == crash * 10, f"crash {crash}: checkpoint holds {saved} runs")
        finished = tool(dotnet, "run", EXPERIMENT, resumed, "--checkpoint", killed)
        check(finished.returncode == 0 and resumed.read_bytes() == expected, f"crash {crash}: resumed report differs")

    good = (output / "killed-1.ckpt").read_bytes()
    damaged = output / "damaged.ckpt"
    for label, content in (("truncated", good[:-20]), ("edited", good.replace(b'"ticks":', b'"ticks": ', 1)),
                           ("garbage", b"\x00" * 64)):
        damaged.write_bytes(content)
        result = tool(dotnet, "run", EXPERIMENT, output / "x.json", "--checkpoint", damaged)
        check(result.returncode == 2 and b"CORRUPTED" in result.stderr, f"{label} checkpoint accepted: {result.stderr!r}")
    foreign = output / "foreign.json"
    document = json.loads(EXPERIMENT.read_bytes())
    document["seed"] = 1
    foreign.write_text(json.dumps(document), encoding="utf-8")
    damaged.write_bytes(good)
    result = tool(dotnet, "run", foreign, output / "x.json", "--checkpoint", damaged)
    check(result.returncode == 2 and b"MISMATCH" in result.stderr, "foreign checkpoint accepted")
    document["runs"] = 0
    foreign.write_text(json.dumps(document), encoding="utf-8")
    check(tool(dotnet, "run", foreign, output / "x.json").returncode == 2, "invalid experiment accepted")

    replay = tool(dotnet, "replay", EXPERIMENT, 0, 3)
    check(replay.returncode == 0, "replay")
    (output / "replay-0-3.json").write_bytes(replay.stdout)
    scenario = output / "scenario-0-3.json"
    check(tool(dotnet, "export", EXPERIMENT, 0, 3, scenario).returncode == 0, "export")
    headless = tool(dotnet, scenario, program=HEADLESS)
    check(headless.returncode == 0 and headless.stdout == replay.stdout, "Rea.Headless does not reproduce the exported run")
    (output / "headless-0-3.json").write_bytes(headless.stdout)
    record = json.loads(expected)["runs"][3]
    check(json.loads(replay.stdout)["sha256"] == record["result"], "replay hash differs from the recorded result")
    parametric = output / "scenario-1-3.json"
    check(tool(dotnet, "export", EXPERIMENT, 1, 3, parametric).returncode == 0, "export parametric")
    rejected = tool(dotnet, parametric, program=HEADLESS)
    check(rejected.returncode == 2 and b"UNKNOWN_FORMULAS" in rejected.stdout, "Headless must refuse lab-only formula sets")

    original = json.loads(expected)
    failures, _ = validate_simlab.validate(EXPERIMENT, report)
    check(not failures, f"validator rejects the genuine report: {failures}")
    tampered = output / "tampered.json"
    mutations = {
        "outcome": lambda r: r["runs"][0].update(outcome="creature" if r["runs"][0]["outcome"] != "creature" else "character"),
        "win rate": lambda r: r["metrics"][0].update(characterWinPermille=r["metrics"][0]["characterWinPermille"] + 1),
        "indicator": lambda r: r["indicators"][0].update(state="OK" if r["indicators"][0]["state"] == "FLAGGED" else "FLAGGED"),
        "seed": lambda r: r["runs"][1].update(seed=r["runs"][1]["seed"] + 1),
        "experience": lambda r: r["analysis"][0]["levels"][2].update(experience="1"),
        "limit": lambda r: r["analysis"][0]["limits"].update(maxLevelInt64="1"),
        "mean": lambda r: r["metrics"][1]["ticks"]["mean"].update(decimal="0.000000"),
        "divergence": lambda r: r["divergences"][0].update(outcomeDiffers=99),
        "parameters": lambda r: r["variants"][2]["parameters"].update(damageBase=91),
        "verification": lambda r: r["verification"].update(mismatches=1),
    }
    for name, mutate in mutations.items():
        changed = copy.deepcopy(original)
        mutate(changed)
        tampered.write_text(json.dumps(resign(changed), separators=(",", ":")), encoding="utf-8")
        failures, _ = validate_simlab.validate(EXPERIMENT, tampered)
        check(failures, f"validator missed a tampered {name}")
    unsigned = copy.deepcopy(original)
    unsigned["runs"][0]["ticks"] += 0 if unsigned["runs"][0]["ticks"] else 1
    unsigned["notice"] = unsigned["notice"] + " "
    tampered.write_text(json.dumps(unsigned, separators=(",", ":")), encoding="utf-8")
    check(any("sha256" in f for f in validate_simlab.validate(EXPERIMENT, tampered)[0]), "validator missed a stale sha256")

    print(f"simlab end-to-end: {checks}/{checks} checks passed; {invocations} incremental invocations")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
