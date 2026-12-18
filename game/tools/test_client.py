"""Cliente experimental 0.0.1-E de ponta a ponta, com processos reais (LOTE-041 e LOTE-041-R4).

Uso: python -I -B tools/test_client.py <dotnet> <pasta-de-saída> [--godot]
Deixa em <pasta-de-saída>: client-result.json (rea.result 0.2.0) para o validador independente e, para
a execução robustness do Godot, gui-saves.db e gui-recover-expected.json.

1. Protocolo rea.client 0.2.0: toda resposta segue o schema; entradas inválidas são recusadas sem
   mudar o estado e sem derrubar o host.
2. Determinismo entre processos, reinício e reprodução da sessão no Rea.Headless byte a byte.
3. Teto de comandos da sessão.
4. P05 (R4): salvar, carregar e recuperar pelo host com a persistência B3: revisões, conflito, troca
   explícita, revisão estragada, recuperação explícita, save adulterado com hash válido, arquivos
   alheios ou mais novos intactos, banco ocupado, saves do Rea.SaveTool e retomada pelo SaveTool.
5. P04 (R4): falhas simuladas do host (REA_CLIENT_FAULT) no nível do protocolo.
6. `--godot`: o cliente jogou (headless) duas vezes, a segunda com outra aparência; a tela confere com
   o estado e o resultado do Core é idêntico. A execução robustness confere salvar/carregar pela
   interface e as falhas do host sem quadro bloqueado. Quem executa o Godot é a CI, direto no Job
   Object: um programa iniciado pelo Python da Store sai do job (LOTE-041).
"""
import hashlib
import json
import os
import sqlite3
import subprocess
import sys
from contextlib import closing
from pathlib import Path

if os.environ.get("REA_PYDEPS"):
    sys.path.insert(0, os.environ["REA_PYDEPS"])

from jsonschema import Draft202012Validator  # noqa: E402

GAME = Path(__file__).resolve().parent.parent
HOST = GAME / "src" / "Rea.ClientHost" / "bin" / "Release" / "net10.0" / "Rea.ClientHost.dll"
HEADLESS = GAME / "src" / "Rea.Headless" / "bin" / "Release" / "net10.0" / "Rea.Headless.dll"
SAVETOOL = GAME / "src" / "Rea.SaveTool" / "bin" / "Release" / "net10.0" / "Rea.SaveTool.dll"
SCENARIO = GAME / "client" / "demo-scenario.json"
VALIDATOR = Draft202012Validator(json.loads((GAME / "contracts" / "client-response-0.2.schema.json").read_text(encoding="utf-8")))
STATE = {"op": "state"}
checks = 0


def check(condition, message):
    global checks
    checks += 1
    if not condition:
        raise SystemExit(f"FAIL {message}")


def environment(fault=None):
    env = {k: v for k, v in os.environ.items() if k != "REA_CLIENT_FAULT"}
    if fault:
        env["REA_CLIENT_FAULT"] = fault
    return env


def encode(lines):
    return b"".join((line if isinstance(line, bytes) else json.dumps(line).encode()) + b"\n" for line in lines)


def host(dotnet, lines, scenario=SCENARIO, expected=0, saves=None, fault=None):
    """Manda as linhas a um host novo; devolve as respostas (bytes), já conferidas contra o schema."""
    data = encode(lines)
    command_line = [dotnet, str(HOST), str(scenario)] + ([str(saves)] if saves else [])
    done = subprocess.run(command_line, input=data, capture_output=True, timeout=120, env=environment(fault))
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


def decoded(replies):
    return [json.loads(r) for r in replies]


def without_seq(raw):
    reply = json.loads(raw)
    reply.pop("seq")
    return reply


def rows(db):
    """Conteúdo lógico do banco: (slot, revisão, sha256 do payload, sha256 gravado)."""
    with closing(sqlite3.connect(f"file:{db}?mode=ro", uri=True)) as connection:
        return [(slot, revision, hashlib.sha256(payload).hexdigest(), digest) for slot, revision, payload, digest in
                connection.execute("SELECT slot, revision, payload, sha256 FROM saves ORDER BY slot, revision")]


def revisions(db, slot):
    return [revision for name, revision, _, _ in rows(db) if name == slot]


def rewrite(db, slot, revision, change, keep_hash=True):
    """Altera o payload de uma revisão: com o hash antigo (estrago) ou recalculado (adulteração)."""
    with closing(sqlite3.connect(db)) as connection:
        payload = connection.execute("SELECT payload FROM saves WHERE slot = ? AND revision = ?", (slot, revision)).fetchone()[0]
        changed = change(payload)
        digest = None if keep_hash else hashlib.sha256(changed).hexdigest()
        if digest:
            connection.execute("UPDATE saves SET payload = ?, sha256 = ? WHERE slot = ? AND revision = ?", (changed, digest, slot, revision))
        else:
            connection.execute("UPDATE saves SET payload = ? WHERE slot = ? AND revision = ?", (changed, slot, revision))
        connection.commit()


def flip(payload):
    changed = bytearray(payload)
    changed[len(changed) // 2] ^= 0x01
    return bytes(changed)


def savetool(dotnet, *args, expected=0):
    done = subprocess.run([dotnet, str(SAVETOOL), *map(str, args)], capture_output=True, timeout=120)
    check(done.returncode == expected, f"SaveTool {args[0]} exit {done.returncode}: {done.stderr[-300:]!r}")
    return done.stdout


def persistence(dotnet, out):
    """P05: o host salva, carrega e recupera pela persistência B3; falhas nunca mudam a sessão nem os dados."""
    db = out / "client-saves.db"
    replies = decoded(host(dotnet, [STATE, {"op": "save", "slot": "alpha"}, {"op": "load", "slot": "alpha"}, STATE]))
    check([r["error"]["code"] for r in replies[1:3]] == ["SAVES_UNAVAILABLE"] * 2 and replies[3]["state"] == replies[0]["state"],
          "host without a save file")
    replies = decoded(host(dotnet, [{"op": "load", "slot": "alpha"}, {"op": "recover", "slot": "alpha"}], saves=db))
    check(all(r["error"]["code"] == "SAVE_NOT_FOUND" for r in replies) and not db.exists(), "loading must not create the file")
    invalid = [{"op": "save"}, {"op": "save", "slot": 7}, {"op": "save", "slot": "Bad"}, {"op": "save", "slot": "a" * 33},
               {"op": "save", "slot": "alpha", "x": 1}, {"op": "save", "slot": "alpha", "replace": False},
               {"op": "load", "slot": "alpha", "replace": True}, {"op": "recover"}, {"op": "load", "slot": ""}]
    replies = decoded(host(dotnet, [STATE, *invalid, STATE], saves=db))
    check(all(r["ok"] is False and r["error"]["code"] in ("INVALID_REQUEST", "INVALID_SLOT") for r in replies[1:-1])
          and replies[-1]["state"] == replies[0]["state"] and not db.exists(), "invalid persistence requests")

    # Salvar numa sessão e carregar em outro processo: mesmo estado, mesmos comandos, mesmo resultado.
    play = session()
    first = host(dotnet, [*play, {"op": "save", "slot": "alpha"}, {"op": "result"}, STATE], saves=db)
    check(json.loads(first[len(play)])["save"] == {"slot": "alpha", "revision": 1}, "first save")
    saved_state = json.loads(first[-1])["state"]
    second = host(dotnet, [{"op": "load", "slot": "alpha"}, {"op": "result"}, command("move", dx=-1, dy=0),
                           {"op": "save", "slot": "alpha"}, {"op": "result"}], saves=db)
    loaded = decoded(second)
    check(loaded[0]["state"] == saved_state and loaded[0]["save"] == {"slot": "alpha", "revision": 1} and loaded[0]["events"] == [],
          "load restores the saved session")
    check(without_seq(second[1]) == without_seq(first[-2]), "loaded session differs from the saved one (commands or result)")
    check(loaded[2]["ok"] and loaded[3]["save"] == {"slot": "alpha", "revision": 2}, "save after load continues the revisions")
    replay(dotnet, second[4], out, "loaded")
    # Interoperabilidade B3: o Rea.SaveTool retoma o save feito pelo cliente com o mesmo resultado.
    check(savetool(dotnet, "resume", db, "alpha") == raw_result(second[4]), "SaveTool resume differs from the client")

    # Sessão que não leu o slot não o sobrescreve; a troca é pedido explícito e preserva as anteriores.
    before = rows(db)
    replies = decoded(host(dotnet, [{"op": "save", "slot": "alpha"}], saves=db))
    check(replies[0]["error"]["code"] == "SAVE_CONFLICT" and rows(db) == before, "conflict must not write")
    replies = decoded(host(dotnet, [{"op": "save", "slot": "alpha", "replace": True}, {"op": "load", "slot": "alpha"}], saves=db))
    check(replies[0]["save"]["revision"] == 3 and replies[1]["state"]["tick"] == "0" and revisions(db, "alpha") == [1, 2, 3],
          "explicit replacement")

    # Revisão mais nova estragada: carregar recusa sem mudar a sessão; recuperar é explícito e a estragada fica.
    rewrite(db, "alpha", 3, flip)
    replies = decoded(host(dotnet, [STATE, {"op": "load", "slot": "alpha"}, STATE, {"op": "recover", "slot": "alpha"},
                                    {"op": "save", "slot": "alpha"}], saves=db))
    check(replies[1]["error"]["code"] == "SAVE_CORRUPTED" and replies[2]["state"] == replies[0]["state"], "corrupted revision refused")
    check(replies[3]["save"] == {"slot": "alpha", "revision": 2, "damaged": [3]} and replies[3]["state"] == loaded[2]["state"],
          "explicit recovery uses the newest intact revision")
    check(replies[4]["save"]["revision"] == 4 and revisions(db, "alpha") == [1, 2, 3, 4], "damaged revision kept as evidence")

    # Save adulterado com hash válido: a reprodução pelo Core denuncia; nada muda.
    def move_hero(payload):
        document = json.loads(payload)
        hero = document["state"]["entities"][0]
        hero["x"] = 1 if hero["x"] != 1 else 2
        return json.dumps(document, separators=(",", ":")).encode()
    with closing(sqlite3.connect(db)) as connection:
        connection.execute("INSERT INTO saves(slot, revision, payload, sha256) SELECT 'tampered', 1, payload, sha256 FROM saves "
                           "WHERE slot = 'alpha' AND revision = 4")
        connection.commit()
    rewrite(db, "tampered", 1, move_hero, keep_hash=False)
    replies = decoded(host(dotnet, [STATE, {"op": "load", "slot": "tampered"}, {"op": "recover", "slot": "tampered"}, STATE], saves=db))
    check([r["error"]["code"] for r in replies[1:3]] == ["SAVE_REPLAY_MISMATCH"] * 2 and replies[3]["state"] == replies[0]["state"],
          "tampered save must be refused by the Core replay")

    # Arquivos alheios ou mais novos: recusados sem nenhuma escrita.
    alien = out / "notes.db"
    alien.write_bytes(b"not a database " * 64)
    other = out / "other-app.db"
    newer = out / "newer.db"
    for path, pragmas in ((other, []), (newer, [f"PRAGMA application_id = {0x52454153}", "PRAGMA user_version = 99"])):
        with closing(sqlite3.connect(path)) as connection:
            for pragma in pragmas:
                connection.execute(pragma)
            connection.execute("CREATE TABLE t(x)")
            connection.commit()
    for path, code in ((alien, "SAVE_NOT_A_SAVE_FILE"), (other, "SAVE_NOT_A_SAVE_FILE"), (newer, "SAVE_INCOMPATIBLE")):
        before = path.read_bytes()
        replies = decoded(host(dotnet, [{"op": "save", "slot": "alpha"}, {"op": "load", "slot": "alpha"}, {"op": "recover", "slot": "alpha"}],
                               saves=path))
        check(all(r["error"]["code"] == code for r in replies) and path.read_bytes() == before, f"{path.name} refused without writing")

    # Banco ocupado por outro processo: a gravação desiste (SAVE_BUSY) e nada muda.
    before = rows(db)
    with closing(sqlite3.connect(db, timeout=0)) as lock:
        lock.execute("BEGIN IMMEDIATE")
        replies = decoded(host(dotnet, [STATE, {"op": "save", "slot": "alpha"}, STATE], saves=db))
        lock.rollback()
    check(replies[1]["error"]["code"] == "SAVE_BUSY" and replies[2]["state"] == replies[0]["state"] and rows(db) == before, "busy")

    # Saves existentes do Rea.SaveTool (B3): de outro cenário ou com comandos por executar são recusados
    # sem escrita e continuam legíveis; um save do cenário do cliente, completo, é adotado.
    b3 = out / "b3-saves.db"
    savetool(dotnet, "save", b3, "pending", GAME / "fixtures" / "valid" / "battle.json", 2)
    savetool(dotnet, "save", b3, "other", GAME / "fixtures" / "valid" / "battle.json", 1000)
    savetool(dotnet, "save", b3, "own", out / "session-scenario.json", 1000)
    before = rows(b3)
    raws = host(dotnet, [STATE, {"op": "load", "slot": "pending"}, {"op": "recover", "slot": "pending"},
                         {"op": "load", "slot": "other"}, STATE, {"op": "load", "slot": "own"}, {"op": "result"}], saves=b3)
    replies = decoded(raws)
    check([r["error"]["code"] for r in replies[1:4]] == ["SAVE_PENDING_COMMANDS"] * 2 + ["SAVE_OTHER_SCENARIO"]
          and replies[4]["state"] == replies[0]["state"], "B3 saves of other sessions refused")
    check(replies[5]["save"] == {"slot": "own", "revision": 1} and rows(b3) == before, "B3 save of this scenario adopted without writing")
    check(raw_result(raws[6]) == (out / "client-result.json").read_bytes(), "adopted B3 save gives the client session result")
    savetool(dotnet, "resume", b3, "pending")

    # Banco para a execução robustness do Godot: "quick" com a revisão 2 estragada e a 1 íntegra.
    gui = out / "gui-saves.db"
    lines = [command("equip", item="short-blade"), command("target-nearest"), command("move", dx=1, dy=0),
             {"op": "save", "slot": "quick"}, STATE, command("attack"), {"op": "save", "slot": "quick"}]
    replies = decoded(host(dotnet, lines, saves=gui))
    check(replies[3]["save"]["revision"] == 1 and replies[6]["save"]["revision"] == 2, "gui save file")
    (out / "gui-recover-expected.json").write_text(json.dumps(replies[4]["state"]), encoding="utf-8")
    rewrite(gui, "quick", 2, flip)


def faults(dotnet):
    """P04 no nível do protocolo: as falhas simuladas que o cliente precisa tratar."""
    lines = [STATE, command("move", dx=1, dy=0), STATE]
    normal = host(dotnet, lines)
    check(host(dotnet, lines, fault="delay@2:300") == normal, "a delayed reply must be the same reply")

    def raw(fault):
        return subprocess.run([dotnet, str(HOST), str(SCENARIO)], input=encode(lines), capture_output=True, timeout=120,
                              env=environment(fault))
    done = raw("exit@2")
    check(done.returncode == 3 and done.stdout == normal[0] + b"\n", "exit before replying")
    done = raw("exit-after@2")
    check(done.returncode == 3 and done.stdout == normal[0] + b"\n" + normal[1] + b"\n", "exit after replying")
    done = raw("partial@2")
    check(done.returncode == 3 and done.stdout == normal[0] + b"\n" + normal[1][:len(normal[1]) // 2], "partial reply")
    done = raw("garbage@2")
    check(done.returncode == 0 and done.stdout.splitlines() == [normal[0], b"not a protocol line", normal[2]], "garbage line")
    try:
        subprocess.run([dotnet, str(HOST), str(SCENARIO)], input=encode(lines), capture_output=True, timeout=5, env=environment("hang@2"))
        check(False, "a hung host must not finish")
    except subprocess.TimeoutExpired as hung:
        check((hung.stdout or b"") == normal[0] + b"\n", "hung host answered only the first request")
    for spec in ("boom@1", "delay@0", "delay@x", "delay@1:2:3", "hang", "@1", "delay@1:-5"):
        done = raw(spec)
        check(done.returncode == 64 and done.stdout == b"", f"invalid fault {spec!r} accepted")


def robustness(dotnet, out):
    """Execução robustness do Godot: P05 pela interface e P04 sem quadro bloqueado."""
    report = out / "godot-robustness.json"
    summary = json.loads(report.read_text(encoding="utf-8"))
    print("godot robustness", json.dumps(summary))
    check(summary["suite"] == "robustness" and summary["mismatches"] == [] and summary["checks"] > 100, "robustness run failed")
    # Esperas temporizadas (atraso, host travado): a interface desenha durante segundos; falhas imediatas
    # (fim do processo, resposta parcial, linha fora do protocolo) são detectadas sem quadro longo.
    for name, minimum in (("late-reply", 20), ("hung-host", 20), ("exit@2", 1), ("partial@2", 1), ("garbage@2", 1)):
        wait = summary["waits"][name]
        check(wait["frames"] >= minimum and wait["frame_ms_max"] < 250, f"interface blocked during {name}: {wait}")
    check(summary["waits"]["stop-with-pending"]["ms"] < 2500, "exit with a pending request took too long")
    reply = Path(str(report) + ".result").read_bytes().strip()
    check(not list(VALIDATOR.iter_errors(json.loads(reply))), "robustness result schema")
    gui = out / "gui-saves.db"
    check(revisions(gui, "quick") == [1, 2, 3] and revisions(gui, "fresh") == [1, 2], f"gui revisions {rows(gui)}")
    damaged = [r for r in rows(gui) if r[0] == "quick" and r[1] == 2][0]
    check(damaged[2] != damaged[3], "the damaged revision must stay as evidence")
    savetool(dotnet, "resume", gui, "quick")
    savetool(dotnet, "resume", gui, "fresh")


def movement(dotnet, out):
    """Execução movement do Godot (LOTE-044): cadência, câmera, foco e host indisponível, sem quadro bloqueado."""
    report = out / "godot-movement.json"
    summary = json.loads(report.read_text(encoding="utf-8"))
    print("godot movement", json.dumps(summary))
    check(summary["suite"] == "movement" and summary["mismatches"] == [] and summary["checks"] > 40, "movement run failed")
    check(3 <= summary["hold_steps"] <= 7, f"held key gave {summary['hold_steps']} steps in 800 ms")
    check(summary["ipc"]["refused"] == 0 and summary["ipc"]["late"] == 0, "movement flooded or mistimed the IPC")
    reply = Path(str(report) + ".result").read_bytes().strip()
    check(not list(VALIDATOR.iter_errors(json.loads(reply))), "movement result schema")
    replay(dotnet, reply, out, "movement")


def godot(dotnet, out):
    """Confere os relatórios das execuções do Godot, feitas pela CI direto no Job Object."""
    results = []
    for name in ("first", "second"):
        report = out / f"godot-{name}.json"
        summary = json.loads(report.read_text(encoding="utf-8"))
        print("godot", name, json.dumps(summary))
        check(summary["mismatches"] == [] and summary["checks"] > 100, "screen differs from the Core state")
        check(summary["creatures_left"] == 0 and summary["hero_alive"] and int(summary["hero_level"]) > 1, "demo not completed")
        check(summary["ipc"]["refused"] == 0 and summary["ipc"]["dropped"] == 0 and summary["ipc"]["late"] == 0, "demo had IPC failures")
        reply = Path(str(report) + ".result").read_bytes().strip()
        check(not list(VALIDATOR.iter_errors(json.loads(reply))), "godot result schema")
        replay(dotnet, reply, out, name)
        results.append(reply)
    check(raw_result(results[0]) == raw_result(results[1]), "appearance or a second run changed the Core result")
    robustness(dotnet, out)
    movement(dotnet, out)


def main():
    """`--godot` confere as execuções do cliente; sem ele, roda o protocolo do host."""
    dotnet, out = sys.argv[1], Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    if "--godot" in sys.argv:
        godot(dotnet, out)
    else:
        protocol(dotnet, out)
        persistence(dotnet, out)
        faults(dotnet)
        look = {"shape": "box", "color": [1, 0, 0], "scale": 0.5}
        (out / "other-appearance.json").write_text(json.dumps({"by_kind": {"character": look, "creature": look}}), encoding="utf-8")
    print(f"client{' godot' if '--godot' in sys.argv else ' protocol'}: {checks} checks passed")


if __name__ == "__main__":
    main()
