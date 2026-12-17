"""Cliente experimental 0.0.1-E de ponta a ponta, com processos reais (LOTE-041).

Uso: python -I -B tools/test_client.py <dotnet> <pasta-de-saída> [--godot]
Deixa em <pasta-de-saída>: client-result.json (rea.result 0.2.0) para o validador independente.

1. Protocolo rea.client 0.1.0: toda resposta segue o schema; entradas inválidas são recusadas sem
   mudar o estado e sem derrubar o host.
2. Determinismo entre processos, reinício e reprodução da sessão no Rea.Headless byte a byte.
3. Teto de comandos da sessão.
4. `--godot`: o cliente jogou (headless) duas vezes, a segunda com outra aparência; a tela confere com
   o estado e o resultado do Core é idêntico. Quem executa o Godot é a CI, direto no Job Object: um
   programa iniciado pelo Python da Store sai do job (LOTE-041).
"""
import json
import os
import subprocess
import sys
from pathlib import Path

if os.environ.get("REA_PYDEPS"):
    sys.path.insert(0, os.environ["REA_PYDEPS"])

from jsonschema import Draft202012Validator  # noqa: E402

GAME = Path(__file__).resolve().parent.parent
HOST = GAME / "src" / "Rea.ClientHost" / "bin" / "Release" / "net10.0" / "Rea.ClientHost.dll"
HEADLESS = GAME / "src" / "Rea.Headless" / "bin" / "Release" / "net10.0" / "Rea.Headless.dll"
SCENARIO = GAME / "client" / "demo-scenario.json"
VALIDATOR = Draft202012Validator(json.loads((GAME / "contracts" / "client-response-0.1.schema.json").read_text(encoding="utf-8")))
checks = 0


def check(condition, message):
    global checks
    checks += 1
    if not condition:
        raise SystemExit(f"FAIL {message}")


def host(dotnet, lines, scenario=SCENARIO, expected=0):
    """Manda as linhas a um host novo; devolve as respostas (bytes), já conferidas contra o schema."""
    data = b"".join((line if isinstance(line, bytes) else json.dumps(line).encode()) + b"\n" for line in lines)
    done = subprocess.run([dotnet, str(HOST), str(scenario)], input=data, capture_output=True, timeout=120)
    check(done.returncode == expected, f"host exit {done.returncode}: {done.stderr[-300:]!r}")
    replies = done.stdout.splitlines()
    for raw in replies:
        errors = [e.message for e in VALIDATOR.iter_errors(json.loads(raw))]
        check(not errors, f"schema: {errors[:2]} in {raw[:300]!r}")
    return replies


def command(kind, entity="hero", **extra):
    return {"op": "command", "command": {"type": kind, "entity": entity, **extra}}


def session():
    script = [command("equip", item="short-blade"), command("equip", item="padded-vest"), command("target-nearest")]
    script += [command("move", dx=1, dy=0), command("move", dx=1, dy=1)] + [command("attack")] * 6
    script += [command("cast", skill="bolt"), command("cast", skill="mend"), command("use", item="tonic"),
               command("unequip", slot="weapon"), command("target", target="golem")]
    return script


def raw_result(reply):
    marker = b'"result":'
    return reply[reply.index(marker) + len(marker):-1]


def replay(dotnet, reply, out, name):
    """Os comandos aceitos, como cenário 0.2.0 no Rea.Headless, dão o mesmo resultado byte a byte."""
    scenario = json.loads(SCENARIO.read_text(encoding="utf-8"))
    scenario["commands"] = json.loads(reply)["commands"]
    path = out / f"{name}-scenario.json"
    path.write_text(json.dumps(scenario), encoding="utf-8")
    done = subprocess.run([dotnet, str(HEADLESS), str(path)], capture_output=True, timeout=120)
    check(done.returncode == 0 and done.stdout == raw_result(reply), f"replay of {name} differs: {done.stdout[:300]!r}")
    return done.stdout


def protocol(dotnet, out):
    invalid = [
        b"not json", b"[]", b"{}", b'{"op":1}', b'{"op":"fly"}', b'{"op":"state","x":1}', b'{"op":"command"}',
        b'{"op":"state","op":"state"}', b'{"op":"command","command":[[[[[1]]]]]}', b"x" * 100_000, b"\xff\xfe",
        command("teleport"), command("attack", extra=1), command("move", dx=2, dy=0), command("move", dx=0.5, dy=0),
        command("move", dx="1", dy=0), command("attack", entity=7), command("attack", entity="nobody"),
        command("attack", entity="golem"), command("attack"), command("cast", skill="nothing"),
        command("equip", item="nothing"), command("unequip", slot="weapon"), command("target", target="hero"),
    ]
    replies = host(dotnet, [{"op": "state"}, *invalid, {"op": "state"}, {"op": "quit"}, {"op": "state"}])
    check(len(replies) == len(invalid) + 3, f"{len(replies)} replies: quit must end the host")
    decoded = [json.loads(r) for r in replies]
    for request, reply in zip(invalid, decoded[1:]):
        check(reply["ok"] is False, f"accepted invalid input {request!r:.80}")
    check(decoded[-2]["state"] == decoded[0]["state"] and decoded[0]["state"]["tick"] == "0", "invalid input changed the state")
    codes = {r["error"]["code"] for r in decoded[1:-2]}
    check({"NOT_CONTROLLABLE", "NO_TARGET", "UNKNOWN_ENTITY"} <= codes, f"codes {sorted(codes)}")

    lines = [{"op": "state"}, *session(), {"op": "result"}, {"op": "restart"}, {"op": "state"}]
    first = host(dotnet, lines)
    check(first == host(dotnet, lines), "two processes gave different replies")
    check(json.loads(first[-1])["state"] == json.loads(first[0])["state"], "restart did not restore the initial state")
    outcome = first[-3]
    accepted = json.loads(outcome)["commands"]
    check(any(c["entity"] != "hero" for c in accepted), "creatures never acted")
    (out / "client-result.json").write_bytes(replay(dotnet, outcome, out, "session"))

    # Cenário com comandos, ilegível ou ausente: recusado sem iniciar sessão.
    scenario = json.loads(SCENARIO.read_text(encoding="utf-8"))
    scenario["commands"] = [{"type": "wander", "entity": "hero"}]
    busy = out / "with-commands.json"
    busy.write_text(json.dumps(scenario), encoding="utf-8")
    check(json.loads(host(dotnet, [], busy, expected=2)[0])["error"]["code"] == "SCENARIO_HAS_COMMANDS", "commands accepted")
    broken = out / "broken.json"
    broken.write_bytes(b"{")
    host(dotnet, [], broken, expected=2)
    check(host(dotnet, [], out / "missing.json", expected=66) == [], "missing file produced output")

    # Teto: sem criaturas, o herói anda até a sessão encher o cenário.
    scenario["commands"] = []
    scenario["entities"] = scenario["entities"][:1]
    alone = out / "alone.json"
    alone.write_text(json.dumps(scenario), encoding="utf-8")
    steps = [command("move", dx=1 if i % 2 == 0 else -1, dy=0) for i in range(1001)]
    replies = [json.loads(r) for r in host(dotnet, [*steps, {"op": "result"}], alone)]
    check(all(r["ok"] for r in replies[:1000]), "a command below the limit was refused")
    check(replies[1000]["error"]["code"] == "TOO_MANY_COMMANDS" and len(replies[-1]["commands"]) == 1000, "limit")


def godot(dotnet, out):
    """Confere os relatórios das duas execuções do Godot, feitas pela CI direto no Job Object."""
    results = []
    for name in ("first", "second"):
        report = out / f"godot-{name}.json"
        summary = json.loads(report.read_text(encoding="utf-8"))
        print("godot", name, json.dumps(summary))
        check(summary["mismatches"] == [] and summary["checks"] > 100, "screen differs from the Core state")
        check(summary["creatures_left"] == 0 and summary["hero_alive"] and int(summary["hero_level"]) > 1, "demo not completed")
        reply = Path(str(report) + ".result").read_bytes().strip()
        check(not list(VALIDATOR.iter_errors(json.loads(reply))), "godot result schema")
        replay(dotnet, reply, out, name)
        results.append(reply)
    check(raw_result(results[0]) == raw_result(results[1]), "appearance or a second run changed the Core result")


def main():
    """`--godot` confere as execuções do cliente; sem ele, roda o protocolo do host."""
    dotnet, out = sys.argv[1], Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    if "--godot" in sys.argv:
        godot(dotnet, out)
    else:
        protocol(dotnet, out)
        look = {"shape": "box", "color": [1, 0, 0], "scale": 0.5}
        (out / "other-appearance.json").write_text(json.dumps({"by_kind": {"character": look, "creature": look}}), encoding="utf-8")
    print(f"client{' godot' if '--godot' in sys.argv else ' protocol'}: {checks} checks passed")


if __name__ == "__main__":
    main()
