"""Gravações interrompidas de verdade: o processo do Rea.SaveTool é morto e o save é relido.

Uso: python -I -B tools/test_interruption.py <dotnet> <pasta-de-saída>
Deixa em <pasta-de-saída>: resume.json, interrupted.db, migrated.db e converted.db (para o validador independente).
"""
import hashlib
import json
import os
import sqlite3
import subprocess
import sys
import time
from pathlib import Path

GAME = Path(__file__).resolve().parent.parent
TOOL = GAME / "src" / "Rea.SaveTool" / "bin" / "Release" / "net10.0" / "Rea.SaveTool.dll"
SCENARIO = GAME / "fixtures" / "valid" / "battle.json"
GOLDEN = (GAME / "fixtures" / "valid" / "battle.result.json").read_bytes()
APPLICATION_ID = 1380270419
checks = 0


def check(condition, message):
    global checks
    checks += 1
    if not condition:
        raise SystemExit(f"FAIL {message}")


def tool(dotnet, *arguments, crash=None):
    environment = {k: v for k, v in os.environ.items() if not k.startswith("REA_CRASH")}
    if crash:
        environment["REA_CRASH_AT"] = crash
    return subprocess.run([dotnet, str(TOOL), *map(str, arguments)], capture_output=True, env=environment, timeout=120)


def query(db, sql, *values):
    connection = sqlite3.connect(db)
    try:
        return connection.execute(sql, values).fetchone()[0]
    finally:
        connection.close()


def revision(db):
    return query(db, "SELECT IFNULL(MAX(revision), 0) FROM saves WHERE slot = 'a'")


def resume(dotnet, db, label):
    result = tool(dotnet, "resume", db, "a")
    check(result.returncode == 0, f"{label}: resume exit {result.returncode} {result.stderr!r}")
    check(result.stdout == GOLDEN, f"{label}: resumed result differs from the uninterrupted one")
    return result.stdout


def main(dotnet, output):
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    db = output / "interrupted.db"

    check(tool(dotnet, "save", db, "a", SCENARIO, 4).returncode == 0, "first save")
    resume(dotnet, db, "first save")

    # Morte em cada ponto da transação: antes do commit nada muda; depois, a revisão existe.
    for point, committed in (("save:after-insert", False), ("save:before-commit", False), ("save:after-commit", True)):
        before = revision(db)
        killed = tool(dotnet, "advance", db, "a", 1, crash=point)
        check(killed.returncode != 0 and not killed.stdout, f"{point}: the process was not killed")
        check(revision(db) == before + committed, f"{point}: revision {revision(db)} after {before}")
        resume(dotnet, db, point)

    # Morte em momentos arbitrários, por fora, enquanto grava sem parar.
    confirmed_total = 0
    for number in range(8):
        process = subprocess.Popen([dotnet, str(TOOL), "churn", str(db), "a", str(SCENARIO)],
                                   stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        first = process.stdout.readline()
        check(first.strip().isdigit(), f"round {number}: churn did not start")
        time.sleep(0.03 * number)
        process.kill()
        rest, _ = process.communicate(timeout=60)
        confirmed = [int(line) for line in (first + rest).split(b"\n")[:-1]]
        confirmed_total += len(confirmed)
        check(revision(db) >= max(confirmed), f"round {number}: a confirmed revision was lost")
        resume(dotnet, db, f"round {number}")

    # Migração interrompida por morte do processo e refeita.
    payload = query(db, "SELECT payload FROM saves WHERE slot = 'a' ORDER BY revision DESC LIMIT 1")
    old = output / "migrated.db"
    legacy = sqlite3.connect(old)
    legacy.executescript("CREATE TABLE saves(slot TEXT PRIMARY KEY, payload BLOB NOT NULL, sha256 TEXT NOT NULL);"
                         f"PRAGMA application_id = {APPLICATION_ID}; PRAGMA user_version = 1;")
    legacy.execute("INSERT INTO saves VALUES('a', ?, ?)", (payload, hashlib.sha256(payload).hexdigest()))
    legacy.commit()
    legacy.close()
    for point in ("migrate:after-copy", "migrate:before-commit"):
        check(tool(dotnet, "resume", old, "a", crash=point).returncode != 0, f"{point}: the process was not killed")
        check(query(old, "PRAGMA user_version") == 1, f"{point}: schema changed despite the crash")
    resume(dotnet, old, "migration")
    check(query(old, "PRAGMA user_version") == 2, "migration: schema was not upgraded")

    # LOTE-045-A: conversão de um save de grade para o espaço contínuo, morta em cada ponto e refeita.
    converted = output / "converted.db"
    check(tool(dotnet, "save", converted, "grid", SCENARIO, 15).returncode == 0, "grid save")
    original = query(converted, "SELECT sha256 FROM saves WHERE slot = 'grid'")
    for point in ("convert:before-backup", "convert:backup-unnamed", "convert:after-backup", "save:after-insert", "save:before-commit"):
        check(tool(dotnet, "migrate", converted, "grid", "field", crash=point).returncode != 0, f"{point}: the process was not killed")
        check(query(converted, "SELECT COUNT(*) FROM saves WHERE slot = 'field'") == 0, f"{point}: half a migration was stored")
        check(query(converted, "SELECT sha256 FROM saves WHERE slot = 'grid'") == original, f"{point}: the original changed")
    done = tool(dotnet, "migrate", converted, "grid", "field")
    check(done.returncode == 0 and done.stdout.startswith(b"field@1 converted.db.pre-spatial"), f"convert: {done.returncode} {done.stdout!r} {done.stderr!r}")
    backup = output / done.stdout.decode().split()[1]
    check(query(backup, "SELECT sha256 FROM saves WHERE slot = 'grid'") == original, "convert: the backup lacks the original")
    check(query(converted, "SELECT sha256 FROM saves WHERE slot = 'grid'") == original, "convert: the original changed")
    check(tool(dotnet, "show", converted, "grid").stdout == GOLDEN, "convert: the original no longer opens")
    old, new = (json.loads(tool(dotnet, "show", converted, slot).stdout) for slot in ("grid", "field"))
    kept = ("id", "health", "energy", "experience", "level", "target", "equipment", "inventory")
    check([[e[k] for k in kept] for e in old["entities"]] == [[e[k] for k in kept] for e in new["entities"]], "convert: something was lost")
    check([(e["x"] * 10 ** 6 + 500_000, e["y"] * 10 ** 6 + 500_000) for e in old["entities"]] == [(e["x"], e["y"]) for e in new["entities"]],
          "convert: positions are not the cell centres")
    again = tool(dotnet, "migrate", converted, "grid", "field")
    check(again.returncode == 2 and b"Conflict" in again.stderr, "convert: a second migration overwrote the first")

    # Arquivo que não é banco: recusado sem alteração.
    garbage = output / "garbage.bin"
    content = bytes(range(256)) * 16
    garbage.write_bytes(content)
    refused = tool(dotnet, "resume", garbage, "a")
    check(refused.returncode == 2 and b"NotASaveFile" in refused.stderr, f"garbage: {refused.returncode} {refused.stderr!r}")
    check(garbage.read_bytes() == content, "garbage file was modified")

    (output / "resume.json").write_bytes(resume(dotnet, db, "final"))
    print(f"interruption: {checks} checks passed; {confirmed_total} confirmed churn writes")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
