"""Testes do perfil interativo (play.py). Uso: python -I -B game/tools/test_play.py

Fora da CI de propósito: nenhum módulo dela pode referenciar o perfil interativo. Os filhos são reais e
contidos; a memória livre e o executável do Godot são simulados (um Python faz o papel do Godot) e os
registros e saves ficam em pastas temporárias. Os dois casos que pedem centenas de MiB são pulados quando o
próprio teste já roda num job menor (por exemplo, sob o supervisor Econômico).
"""
import ast
import contextlib
import ctypes
import io
import json
import os
import sqlite3
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from dataclasses import asdict, replace
from pathlib import Path
from unittest import mock

sys.dont_write_bytecode = True
TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))
import contained  # noqa: E402
import play  # noqa: E402

PYTHON = os.environ.get("REA_PYTHON") or getattr(sys, "_base_executable", None) or sys.executable
MiB = 1024 * 1024
GRANDCHILD = ("import os, pathlib, subprocess, sys, time\n"
              "p = subprocess.Popen([sys.executable, '-I', '-c', 'import time; time.sleep(60)'])\n"
              "pathlib.Path(sys.argv[1]).write_text(f'{os.getpid()} {p.pid}')\n"
              "time.sleep(60)")


def outer_job_limit_mb():
    """Limite de memória do job em que este teste já roda; None quando não há."""
    probe = contained.WindowsJob(25, 64, 1)
    info = probe._extended_type()
    probe.close()
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.QueryInformationJobObject.argtypes = (ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p, ctypes.c_ulong, ctypes.c_void_p)
    if not kernel32.QueryInformationJobObject(None, 9, ctypes.byref(info), ctypes.sizeof(info), None):
        return None
    return info.JobMemoryLimit // MiB if info.BasicLimitInformation.LimitFlags & 0x200 else None


OUTER_LIMIT = outer_job_limit_mb()
NEEDS_ROOM = unittest.skipIf(OUTER_LIMIT is not None and OUTER_LIMIT < 1024,
                             f"o teste já roda num job de {OUTER_LIMIT} MiB")


def alive(pid):
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.OpenProcess.restype = ctypes.c_void_p
    kernel32.WaitForSingleObject.argtypes = (ctypes.c_void_p, ctypes.c_ulong)
    kernel32.CloseHandle.argtypes = (ctypes.c_void_p,)
    handle = kernel32.OpenProcess(0x00100000, False, pid)
    if not handle:
        return False
    try:
        return kernel32.WaitForSingleObject(handle, 0) == 0x102
    finally:
        kernel32.CloseHandle(handle)


def child(code, *args):
    return [PYTHON, "-I", "-B", "-c", code, *map(str, args)]


def invoke(argv):
    """(código, stdout, stderr) de play.main, com as duas saídas capturadas em bytes."""
    out, err = (io.TextIOWrapper(io.BytesIO(), encoding="utf-8", errors="replace", write_through=True) for _ in range(2))
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = play.main([str(item) for item in argv])
    return code, out.buffer.getvalue().decode("utf-8", "replace"), err.buffer.getvalue().decode("utf-8", "replace")


class Case(unittest.TestCase):
    free = 8192.0

    def setUp(self):
        folder = tempfile.TemporaryDirectory(prefix="rea-play-test-", ignore_cleanup_errors=True)
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.logs = self.root / "logs"
        for patch in (mock.patch.dict(os.environ, {"REA_GODOT": PYTHON, contained.LOG_DIR_VARIABLE: str(self.logs)}),
                      mock.patch.object(contained, "available_memory_mb", lambda: self.free)):
            patch.start()
            self.addCleanup(patch.stop)

    def records(self):
        return [json.loads(path.read_text(encoding="utf-8")) for path in sorted(self.logs.glob("*/record.json"))]

    def short_deadlines(self):
        """Só nos testes: libera prazos de segundos para não esperar os 300 s mínimos."""
        patch = mock.patch.object(play, "SECONDS", (1, 3600, 7200))
        patch.start()
        self.addCleanup(patch.stop)

    def assert_ended(self, pids):
        deadline = time.monotonic() + 10
        while any(map(alive, pids)) and time.monotonic() < deadline:
            time.sleep(0.05)
        self.assertEqual([pid for pid in pids if alive(pid)], [])


class SeparationTests(Case):
    def test_economic_profile_is_untouched(self):
        self.assertEqual(asdict(contained.ECONOMIC), {
            "cpu_percent": 25, "job_memory_mb": 480, "total_memory_mb": 512, "processes": 8, "seconds": 900,
            "start_free_mb": 2048, "run_free_mb": 1024, "output_limit_bytes": 8 * MiB})

    def test_no_other_tool_references_the_interactive_profile(self):
        found = []
        for path in sorted(TOOLS.glob("*.py")):
            if path.name in ("play.py", "test_play.py"):
                continue
            for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
                names = [a.name for a in node.names] if isinstance(node, (ast.Import, ast.ImportFrom)) else []
                if isinstance(node, ast.ImportFrom):
                    names.append(node.module or "")
                if isinstance(node, ast.Constant) and isinstance(node.value, str) and node.value.endswith(".py"):
                    names.append(Path(node.value).stem)
                found += [(path.name, name) for name in names if name in ("play", "test_play")]
        self.assertEqual(found, [])

    def test_only_rea_godot_is_read_from_the_environment(self):
        source = (TOOLS / "play.py").read_text(encoding="utf-8")
        self.assertEqual((source.count("os.environ"), source.count('os.environ.get("REA_GODOT")'), "getenv" in source),
                         (1, 1, False))

    def test_economic_refusal_message_is_unchanged(self):
        self.free = 100.0
        with self.assertRaisesRegex(contained.Blocked, "100 MiB free, the Economic profile needs 2048 MiB to start"):
            contained.run(child("print(1)"), os.getcwd())


class ValueTests(Case):
    def test_default_values(self):
        self.assertEqual(asdict(play.profile()), {
            "cpu_percent": 25, "job_memory_mb": 1024, "total_memory_mb": 1088, "processes": 8, "seconds": 3600,
            "start_free_mb": 2560, "run_free_mb": 1024, "output_limit_bytes": 8 * MiB})

    def test_authorised_ranges_and_derived_values(self):
        for memory, total, start in ((640, 704, 2176), (768, 832, 2304), (1024, 1088, 2560)):
            chosen = play.profile(memory_mb=memory)
            self.assertEqual((chosen.job_memory_mb, chosen.total_memory_mb, chosen.start_free_mb), (memory, total, start))
        self.assertEqual([play.profile(seconds=s).seconds for s in (300, 7200)], [300, 7200])

    def test_values_outside_the_ranges_are_refused_not_adjusted(self):
        for bad in ({"memory_mb": 639}, {"memory_mb": 1025}, {"memory_mb": 480}, {"memory_mb": 768.0},
                    {"memory_mb": "768"}, {"seconds": 299}, {"seconds": 7201}, {"seconds": True}, {"seconds": None}):
            with self.subTest(bad), self.assertRaises(play.Refused):
                play.profile(**bad)


class ArgumentTests(Case):
    def refused(self, argv):
        with mock.patch.object(contained, "run", side_effect=AssertionError("nada podia ser executado")):
            code, out, err = invoke(argv)
        self.assertEqual((code, out), (2, ""), err)
        self.assertIn("recusado", err)
        return err

    def test_invalid_arguments_are_refused_before_anything_runs(self):
        for argv in ([], ["--memory-mb"], ["--memory-mb", "abc", PYTHON], ["--memory-mb", "-700", PYTHON],
                     ["--memory-mb", "7e2", PYTHON], ["--memory-mb", "700.5", PYTHON], ["--memory-mb", "²", PYTHON],
                     ["--memory-mb", "639", PYTHON], ["--memory-mb", "1025", PYTHON], ["--seconds", "0", PYTHON],
                     ["--seconds", "7201", PYTHON], ["--memory-mb", "700", "--memory-mb", "800", PYTHON],
                     ["--cpu", "50", PYTHON], ["--memory-mb=768", PYTHON], ["--", PYTHON], ["--memory-mb", "700"]):
            with self.subTest(argv):
                self.refused(argv)

    def test_only_the_configured_godot_is_started(self):
        for configured in ("", str(TOOLS / "play.py")):
            with self.subTest(configured), mock.patch.dict(os.environ, {"REA_GODOT": configured}):
                self.assertIn("REA_GODOT", self.refused([PYTHON, "-c", "print(1)"]))

    def test_what_follows_the_command_is_passed_untouched(self):
        chosen, command = play.parse([PYTHON, "--memory-mb", "1", "--seconds", "x"])
        self.assertEqual((chosen, command[1:]), (play.profile(), ["--memory-mb", "1", "--seconds", "x"]))
        self.assertEqual(play.parse(["--seconds", "600", "--memory-mb", "900", PYTHON])[0], play.profile(900, 600))

    def test_command_line_entry(self):
        for argv, code in ((["--help"], 0), (["--memory-mb", "1", PYTHON], 2)):
            result = subprocess.run([PYTHON, "-I", "-B", str(TOOLS / "play.py"), *argv], capture_output=True, timeout=60)
            self.assertEqual(result.returncode, code, result.stderr)


class MemoryTests(Case):
    def test_one_mib_below_the_floor_refuses_before_any_process(self):
        self.free = 2559.0
        with mock.patch.object(contained, "TreeProcess", side_effect=AssertionError("processo criado")):
            code, out, _ = invoke([*child("print(1)")])
        self.assertEqual(code, 75)
        self.assertIn("2559 MiB free, the selected profile needs 2560 MiB to start", out)
        record, = self.records()
        self.assertEqual((record["outcome"], record["profile"]["job_memory_mb"], record["processes"]), ("BLOCKED", 1024, []))

    def test_exactly_the_floor_starts(self):
        self.free = 2560.0
        code, out, _ = invoke(child("print('ok')"))
        self.assertEqual(code, 0, out)

    def test_kernel_applies_each_authorised_budget(self):
        for memory in play.MEMORY_MB:
            job = contained.WindowsJob(25, memory, 8)
            try:
                flags, processes, applied, _, rate = job._applied_limits()
                self.assertEqual((processes, applied, rate), (8, memory * MiB, 2500))
                self.assertEqual(flags & (contained.JOB_OBJECT_LIMIT_BREAKAWAY_OK | contained.JOB_OBJECT_LIMIT_SILENT_BREAKAWAY_OK), 0)
            finally:
                job.close()

    def test_the_chosen_budget_reaches_the_job(self):
        asked = []

        class Spy(contained.WindowsJob):
            def __init__(self, *args, **kwargs):
                asked.append(args)
                super().__init__(*args, **kwargs)

        with mock.patch.object(contained, "WindowsJob", Spy):
            for argv in ([], ["--memory-mb", "640"]):
                self.assertEqual(invoke([*argv, *child("print(1)")])[0], 0)
        self.assertEqual(asked, [(25, 1024, 8), (25, 640, 8)])

    @NEEDS_ROOM
    def test_what_the_economic_profile_denies_fits_the_interactive_one(self):
        command = child(f"print(len(bytearray(520 * {MiB})))")
        economic = replace(contained.ECONOMIC, start_free_mb=0, run_free_mb=0)
        with self.assertRaisesRegex(contained.Blocked, "exceed 512 MiB"):
            contained.run(command, os.getcwd(), economic)
        code, out, err = invoke(command)
        self.assertEqual(code, 0, out + err)
        self.assertIn(str(520 * MiB), out)
        self.assertNotIn("alocação negada", err)

    @NEEDS_ROOM
    def test_a_request_above_the_budget_is_denied_and_recorded(self):
        code, out, _ = invoke(child(f"bytearray(1100 * {MiB})"))
        self.assertEqual(code, 75)
        self.assertIn("exceed 1088 MiB", out)
        record, = self.records()
        self.assertTrue(record["memory_denied"])
        self.assertIn("MEMORY_DENIED", record["triggers"])
        self.assertEqual(record["profile"]["job_memory_mb"], 1024)

    def test_falling_below_the_running_floor_ends_the_game(self):
        pids = self.root / "pids"
        with mock.patch.object(contained, "available_memory_mb", lambda: 100.0 if pids.exists() and pids.read_text() else 8192.0):
            code, out, _ = invoke(child(GRANDCHILD, pids))
        self.assertEqual(code, 75)
        self.assertIn("free memory fell to 100 MiB (floor 1024)", out)
        self.assert_ended([int(pid) for pid in pids.read_text().split()])


class DurationTests(Case):
    def test_warning_is_scheduled_five_minutes_before_the_deadline(self):
        self.assertEqual([play.deadline_warning(s).interval for s in (3600, 7200, 300)], [3300, 6900, 2])

    def test_deadline_warns_ends_the_tree_and_keeps_the_record(self):
        self.short_deadlines()
        pids = self.root / "pids"
        with mock.patch.object(play, "WARNING_SECONDS", 2):
            code, out, err = invoke(["--seconds", "4", *child(GRANDCHILD, pids)])
        self.assertEqual(code, 75)
        self.assertIn("BLOCKED: exceeded 4 s", out)
        self.assertIn("faltam 2 s", err)
        self.assertIn("o prazo acabou", err)
        self.assert_ended([int(pid) for pid in pids.read_text().split()])
        record, = self.records()
        self.assertEqual((record["outcome"], record["reason"], record["profile"]["seconds"]), ("BLOCKED", "BLOCKED: exceeded 4 s", 4))

    def test_warning_is_cancelled_when_the_game_ends_first(self):
        timers, original = [], play.deadline_warning
        with mock.patch.object(play, "deadline_warning", lambda s: timers.append(original(s)) or timers[-1]):
            code, _, err = invoke(child("print(1)"))
        self.assertEqual(code, 0)
        timers[0].join(5)
        self.assertEqual((timers[0].is_alive(), "faltam" in err), (False, False))


class EndingTests(Case):
    def test_normal_exit_returns_output_and_margin_without_a_record(self):
        code, out, err = invoke(child("import sys; print('jogo'); print('aviso', file=sys.stderr)"))
        self.assertEqual(code, 0)
        self.assertIn("jogo", out)
        self.assertIn("'peak_job_mib'", out)
        self.assertIn("aviso", err)
        self.assertRegex(err, r"pico do job [\d.]+ MiB de 1024 MiB .*meta experimental: até 80%")
        self.assertEqual(self.records(), [])

    def test_margin_text(self):
        self.assertNotIn("Acima", play.margin({"peak_job_mib": 614.4}, 768))
        self.assertIn("Acima da meta", play.margin({"peak_job_mib": 614.5}, 768))
        self.assertIn("alocação negada", play.margin({"peak_job_mib": 800.0}, 768))

    def test_failure_exit_is_returned_and_recorded(self):
        self.assertEqual(invoke(child("raise SystemExit(3)"))[0], 3)
        record, = self.records()
        self.assertEqual((record["triggers"], record["profile"]["job_memory_mb"]), (["EXIT"], 1024))

    def test_ctrl_c_ends_the_tree(self):
        pids = self.root / "pids"

        def free():
            if pids.exists() and pids.read_text():
                raise KeyboardInterrupt
            return 8192.0

        with mock.patch.object(contained, "available_memory_mb", free):
            code, _, err = invoke(child(GRANDCHILD, pids))
        self.assertEqual(code, 130)
        self.assertIn("interrompido", err)
        self.assert_ended([int(pid) for pid in pids.read_text().split()])
        self.assertEqual([t for t in threading.enumerate() if isinstance(t, threading.Timer) and not t.finished.is_set()], [])

    def test_killing_the_supervisor_ends_the_tree(self):
        pids = self.root / "pids"
        bootstrap = (f"import sys; sys.path.insert(0, {str(TOOLS)!r}); import contained, play\n"
                     "contained.available_memory_mb = lambda: 8192.0\n"
                     "sys.exit(play.main(sys.argv[1:]))")
        supervisor = subprocess.Popen([PYTHON, "-I", "-B", "-c", bootstrap, *child(GRANDCHILD, pids)],
                                      stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            limit = time.monotonic() + 30
            while not (pids.exists() and pids.read_text()) and time.monotonic() < limit:
                time.sleep(0.05)
            running = [int(pid) for pid in pids.read_text().split()]
            self.assertTrue(all(map(alive, running)))
        finally:
            supervisor.kill()  # o processo que este teste iniciou
            supervisor.wait(10)
        self.assert_ended(running)


class SaveTests(Case):
    def test_existing_saves_survive_a_deadline_in_the_middle_of_a_write(self):
        self.short_deadlines()
        saves, ready = self.root / "saves", self.root / "ready"
        saves.mkdir()
        database = saves / "saves.db"
        with contextlib.closing(sqlite3.connect(database)) as connection, connection:
            connection.execute("create table revision(slot text, value integer)")
            connection.executemany("insert into revision values (?, ?)", [("crafting", 1), ("long-travel", 7)])
        backup, other = saves / "saves.db.pre-crafting.bak", saves / "outro.db"
        backup.write_bytes(database.read_bytes())
        other.write_bytes(database.read_bytes())
        untouched = {path: path.read_bytes() for path in (backup, other)}
        write = ("import pathlib, sqlite3, sys, time\n"
                 "c = sqlite3.connect(sys.argv[1], isolation_level=None)\n"
                 "c.execute('begin immediate'); c.execute(\"update revision set value = 999\")\n"
                 "pathlib.Path(sys.argv[2]).write_text('1'); time.sleep(60)")
        code, out, _ = invoke(["--seconds", "4", *child(write, database, ready)])
        self.assertEqual(code, 75, out)
        self.assertTrue(ready.exists(), "o filho não chegou a escrever antes do prazo")
        with contextlib.closing(sqlite3.connect(database)) as connection:
            self.assertEqual(connection.execute("pragma integrity_check").fetchone(), ("ok",))
            self.assertEqual(connection.execute("select slot, value from revision order by slot").fetchall(),
                             [("crafting", 1), ("long-travel", 7)])
        self.assertEqual({path: path.read_bytes() for path in untouched}, untouched)


if __name__ == "__main__":
    unittest.main()
