"""Testes do supervisor contido (LOTE-038). Uso: python -I -B game/tools/test_contained.py

Cada caso roda filhos reais em um Job Object com um perfil reduzido (64 MiB, 2 processos, 20 s),
mais apertado que o Econômico, e confere que o fim de cada processo foi comprovado.

LOTE-041-R1 (`TreeTests`): descendentes que não são Python (cmd, PowerShell, dotnet, Godot), venv e
fuga deliberada. `REA_DOTNET` e `REA_GODOT` habilitam os casos de dotnet e Godot; sem eles, SKIP.
`EscapeTests` criam de propósito um processo fora de qualquer job: dentro de uma etapa contida, o
observador da etapa o acusaria. Com `--no-escape` eles ficam como SKIP e a CI os roda pelo supervisor.
"""
import os
import sys
import tempfile
import time
import unittest
import venv
from pathlib import Path
from unittest import mock

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import contained  # noqa: E402

PYTHON = os.environ.get("REA_PYTHON") or getattr(sys, "_base_executable", None) or sys.executable
SMALL = contained.Profile(job_memory_mb=64, total_memory_mb=512, processes=2, seconds=20,
                          start_free_mb=0, run_free_mb=0, output_limit_bytes=64 * 1024)


def child(code):
    return [PYTHON, "-I", "-B", "-c", code]


def changed(**values):
    return contained.Profile(**{**SMALL.__dict__, **values})


def run(code, profile=SMALL):
    return contained.run(child(code), os.getcwd(), profile)


class ContainedTests(unittest.TestCase):
    def test_bytes_are_returned_unchanged(self):
        code, out, err, measures = run("import sys; sys.stdout.buffer.write(bytes(range(256))); sys.stderr.write('e')")
        self.assertEqual((code, out, err), (0, bytes(range(256)), b"e"))
        self.assertEqual(measures["leftover_processes"], 0)
        self.assertLessEqual(measures["peak_job_mib"], SMALL.job_memory_mb)

    def test_exit_code_is_preserved(self):
        self.assertEqual(run("raise SystemExit(3)")[0], 3)

    def test_output_over_the_limit_blocks(self):
        with self.assertRaisesRegex(contained.Blocked, "output exceeded"):
            run("import sys; sys.stdout.write('x' * 200000)")

    def test_timeout_blocks_and_ends_the_job(self):
        with self.assertRaisesRegex(contained.Blocked, "exceeded 1 s"):
            run("import time; time.sleep(30)", changed(seconds=1))

    def test_surviving_grandchild_is_terminated_and_confirmed(self):
        spawn = ("import subprocess, sys; subprocess.Popen([sys.executable, '-I', '-c', 'import time; time.sleep(60)'],"
                 " stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL)")
        code, _, _, measures = run(spawn)
        self.assertEqual(code, 0)
        self.assertEqual(measures["leftover_processes"], 1)

    def test_job_memory_limit_is_enforced(self):
        # Abaixo do limite a alocação passa; acima, o kernel a recusa (MemoryError no filho).
        self.assertEqual(run("b = bytearray(32 * 1024 * 1024); print(len(b))")[1].strip(), str(32 * 1024 * 1024).encode())
        code, _, err, measures = run("b = bytearray(200 * 1024 * 1024)")
        self.assertNotEqual(code, 0)
        self.assertIn(b"MemoryError", err)
        # Medido no LOTE-038: PeakJobMemoryUsed inclui o pedido recusado (~207 MiB aqui), então o
        # pico reportado é conservador (pode superar o limite) e não prova sozinho a contenção.
        self.assertGreater(measures["peak_job_mib"], 0)

    def test_process_limit_is_enforced(self):
        spawn = ("import subprocess, sys\n"
                 "ps = []\n"
                 "try:\n"
                 "    for _ in range(3): ps.append(subprocess.Popen([sys.executable, '-I', '-c', 'import time; time.sleep(5)']))\n"
                 "except OSError: print('refused')\n"
                 "for p in ps: p.kill()")
        _, out, _, _ = run(spawn)
        self.assertEqual(out.strip(), b"refused")

    def test_reader_failure_blocks(self):
        def broken(stream):
            raise OSError("synthetic read failure")
        with mock.patch.object(contained, "read_chunk", broken):
            with self.assertRaisesRegex(contained.Blocked, "output could not be read: OSError"):
                run("print('x')")

    def test_unconfirmed_termination_blocks(self):
        def refuse(self, timeout=None):
            raise contained.ContainmentFailure("synthetic")
        with mock.patch.object(contained.WindowsJob, "terminate_and_confirm", refuse):
            with self.assertRaisesRegex(contained.Blocked, "termination not confirmed"):
                run("import time; time.sleep(30)", changed(seconds=1))
        # O job é fechado com KILL_ON_JOB_CLOSE: o filho não sobrevive ao supervisor.

    def test_free_memory_floor_blocks_before_start(self):
        with mock.patch.object(contained, "available_memory_mb", return_value=100.0):
            with self.assertRaisesRegex(contained.Blocked, "needs 2048 MiB"):
                contained.run(child("print(1)"), os.getcwd())

    def test_free_memory_floor_blocks_during_run(self):
        values = iter([4096.0] + [100.0] * 100000)
        with mock.patch.object(contained, "available_memory_mb", lambda: next(values)):
            with self.assertRaisesRegex(contained.Blocked, "free memory fell"):
                run("import time; time.sleep(30)", changed(run_free_mb=1024))

    def test_total_memory_with_supervisor_is_checked(self):
        with mock.patch.object(contained, "supervisor_peak_mb", return_value=10_000.0):
            with self.assertRaisesRegex(contained.Blocked, "supervisor"):
                run("print(1)")

    def test_economic_profile_values(self):
        e = contained.ECONOMIC
        self.assertEqual((e.cpu_percent, e.job_memory_mb, e.total_memory_mb, e.processes, e.seconds,
                          e.start_free_mb, e.run_free_mb), (25, 480, 512, 8, 900, 2048, 1024))

    def test_applied_job_limits_match_the_profile(self):
        job = contained.WindowsJob(25, 480, 8)
        try:
            flags, processes, memory, _, rate = job._applied_limits()
            self.assertEqual((processes, memory, rate), (8, 480 * 1024 * 1024, 2500))
            self.assertEqual(flags & (contained.JOB_OBJECT_LIMIT_BREAKAWAY_OK | contained.JOB_OBJECT_LIMIT_SILENT_BREAKAWAY_OK), 0)
        finally:
            job.close()


GAME = Path(__file__).resolve().parent.parent
NO_ESCAPE = "--no-escape" in sys.argv
if NO_ESCAPE:
    sys.argv.remove("--no-escape")
TREE = contained.Profile(cpu_percent=25, job_memory_mb=200, total_memory_mb=512, processes=6, seconds=60,
                         start_free_mb=0, run_free_mb=0, output_limit_bytes=64 * 1024)
PING = "['cmd.exe', '/d', '/c', 'ping -n 3 127.0.0.1 >nul']"
BUSY = "['cmd.exe', '/d', '/c', 'for /l %i in (0,0,1) do @rem']"
# Cria um cmd com a política de app desktop que pede fuga da árvore (o padrão de um app empacotado).
BREAKAWAY = r"""
import ctypes, subprocess, sys, time
from ctypes import wintypes
sys.path[:0] = [sys.argv[1]]
from toolkit.batch import contained_process as cp
k = ctypes.WinDLL('kernel32', use_last_error=True)
size = ctypes.c_size_t(); k.InitializeProcThreadAttributeList(None, 1, 0, ctypes.byref(size))
attributes = ctypes.create_string_buffer(size.value); k.InitializeProcThreadAttributeList(attributes, 1, 0, ctypes.byref(size))
policy = wintypes.DWORD(1)
k.UpdateProcThreadAttribute.argtypes = (ctypes.c_void_p, wintypes.DWORD, ctypes.c_size_t, ctypes.c_void_p, ctypes.c_size_t, ctypes.c_void_p, ctypes.c_void_p)
assert k.UpdateProcThreadAttribute(attributes, 0, 0x00020012, ctypes.byref(policy), 4, None, None)
startup = cp.STARTUPINFOEXW(); startup.StartupInfo.cb = ctypes.sizeof(startup); startup.lpAttributeList = ctypes.addressof(attributes)
info = cp.PROCESS_INFORMATION(); command = ctypes.create_unicode_buffer('cmd.exe /d /c "for /l %i in (0,0,1) do @rem"')
k.CreateProcessW.argtypes = (wintypes.LPCWSTR, wintypes.LPWSTR, ctypes.c_void_p, ctypes.c_void_p, wintypes.BOOL, wintypes.DWORD, ctypes.c_void_p, wintypes.LPCWSTR, ctypes.c_void_p, ctypes.POINTER(cp.PROCESS_INFORMATION))
assert k.CreateProcessW(None, command, None, None, False, 0x00080000 | 0x08000000, None, None, ctypes.byref(startup), ctypes.byref(info))
open(sys.argv[2], 'w').write(str(info.dwProcessId))
time.sleep(30)
"""


def alive(pid):
    k = contained._api()
    handle = k.OpenProcess(contained.SYNCHRONIZE, False, pid)
    if not handle:
        return False
    try:
        return k.WaitForSingleObject(handle, 0) != 0
    finally:
        k.CloseHandle(handle)


def escaped_pid(blocked):
    return int(str(blocked.exception).rsplit("(", 1)[1].rstrip(")"))


def spawn(command, then="p.wait()"):
    return f"import subprocess, sys, time\np = subprocess.Popen({command}, stdin=subprocess.DEVNULL)\n{then}"


class TreeTests(unittest.TestCase):
    """Toda a árvore fica no job; o que escapar é encerrado e vira BLOCKED."""

    def test_non_python_grandchildren_stay_in_the_job(self):
        code, _, _, measures = run(spawn(PING), TREE)
        self.assertEqual(code, 0)
        self.assertGreaterEqual(measures["job_processes"], 3)  # python, cmd, ping
        self.assertEqual(measures["unverified_exits"], 0)

    def test_memory_ceiling_covers_non_python_descendants(self):
        script = "try {{ $b = New-Object byte[] ({0}MB); $b[-1] = 1; 'allocated' }} catch {{ 'refused' }}"
        # 300 MB é recusado pelo job de 200 MiB; o pedido recusado entra no pico (LOTE-038), então
        # ele não pode passar do teto do perfil da etapa que roda estes testes.
        for size, expected in ((20, b"allocated"), (300, b"refused")):
            command = f"['powershell.exe', '-NoProfile', '-NonInteractive', '-Command', {script.format(size)!r}]"
            code, out, _, measures = run(f"import subprocess\nsubprocess.run({command})", TREE)
            self.assertEqual(out.strip().splitlines()[-1], expected, (out, measures))
            self.assertGreater(measures["peak_job_mib"], 40)  # o PowerShell conta no job


@unittest.skipIf(NO_ESCAPE, "fuga proposital: a CI roda estes casos pelo supervisor, fora do job da etapa")
class EscapeTests(unittest.TestCase):
    """Processos que saem do job são encerrados e viram BLOCKED."""

    def test_without_the_policy_a_store_python_child_escapes_and_is_blocked(self):
        # Reproduz a causa: o filho criado como antes do R1 deixa o cmd sair do job; o observador o acusa.
        class Before(contained.ContainedProcess):
            def __init__(self, args, *, cwd, job_handles, environment=None):
                super().__init__(args, cwd=cwd, job_handles=job_handles)
        with mock.patch.object(contained, "TreeProcess", Before):
            with self.assertRaisesRegex(contained.Blocked, "escaped the Job Object: cmd.exe") as blocked:
                run(spawn(PING), TREE)
        self.assertFalse(alive(escaped_pid(blocked)))

    def test_explicit_breakaway_is_blocked_and_the_process_ended(self):
        pid_file = Path(tempfile.mkdtemp()) / "pid"
        with self.assertRaisesRegex(contained.Blocked, "escaped the Job Object") as blocked:
            contained.run([PYTHON, "-I", "-B", "-c", BREAKAWAY, str(GAME.parent), str(pid_file)], os.getcwd(), TREE)
        self.assertFalse(alive(escaped_pid(blocked)))

    def test_a_venv_started_inside_the_tree_is_blocked_when_its_children_escape(self):
        folder = tempfile.mkdtemp()
        venv.EnvBuilder(with_pip=False).create(folder)
        launcher = str(Path(folder) / "Scripts" / "python.exe")
        inner = spawn(PING).replace("\n", "; ").replace("import subprocess, sys, time; ", "import subprocess, time; ")
        with self.assertRaisesRegex(contained.Blocked, "escaped the Job Object: cmd.exe") as blocked:
            run(f"import subprocess\nsubprocess.run([{launcher!r}, '-I', '-c', {inner!r}])", TREE)
        self.assertFalse(alive(escaped_pid(blocked)))


class TreeLimitTests(unittest.TestCase):
    """Os tetos do job valem para descendentes que não são Python."""

    def test_cpu_ceiling_covers_non_python_descendants(self):
        count = os.cpu_count()
        self.assertGreater(min(count, 5) / count, 0.27, "sem o teto, a carga passaria de 25%")
        code, _, _, measures = run(f"import subprocess, time\nps = [subprocess.Popen({BUSY}) for _ in range({min(count, 5)})]\n"
                                   "time.sleep(4)\nfor p in ps: p.kill()", changed(processes=8, seconds=60))
        self.assertEqual(code, 0)
        share = measures["cpu_seconds"] / (measures["seconds"] * count)
        print(f"cpu share {share:.3f} of {count} CPUs, {measures}", file=sys.stderr)
        self.assertLessEqual(share, 0.27)
        self.assertGreaterEqual(measures["job_processes"], min(count, 5) + 1)

    def test_process_ceiling_covers_non_python_descendants(self):
        code = (f"import subprocess\nps = []\ntry:\n    for _ in range(2): ps.append(subprocess.Popen({PING}))\n"
                "except OSError: print('refused')\nfor p in ps: p.kill()")
        self.assertEqual(run(code)[1].strip(), b"refused")

    def test_timeout_ends_non_python_descendants(self):
        pid_file = Path(tempfile.mkdtemp()) / "pid"
        with self.assertRaisesRegex(contained.Blocked, "exceeded 2 s"):
            run(spawn(BUSY, f"open({str(pid_file)!r}, 'w').write(str(p.pid)); time.sleep(60)"), changed(seconds=2, processes=4))
        self.assertFalse(alive(int(pid_file.read_text())))

    def test_venv_launcher_and_its_children_stay_in_the_job(self):
        folder = tempfile.mkdtemp()
        venv.EnvBuilder(with_pip=False).create(folder)
        launcher = str(Path(folder) / "Scripts" / "python.exe")
        code, out, _, measures = contained.run([launcher, "-I", "-B", "-c", "import sys; print(sys.prefix); " + spawn(PING).replace("\n", "; ").replace("import subprocess, sys, time; ", "import subprocess, time; ")],
                                               os.getcwd(), TREE)
        self.assertEqual(code, 0)
        self.assertEqual(Path(out.decode().splitlines()[0]).resolve(), Path(folder).resolve())  # o venv vale
        self.assertGreaterEqual(measures["job_processes"], 3)  # interpretador, cmd, ping

    @unittest.skipUnless(os.environ.get("REA_DOTNET"), "REA_DOTNET is not set")
    def test_dotnet_grandchild_is_counted(self):
        host = GAME / "src" / "Rea.ClientHost" / "bin" / "Release" / "net10.0" / "Rea.ClientHost.dll"
        if not host.exists():
            self.skipTest("Rea.ClientHost is not built")
        command = [os.environ["REA_DOTNET"], str(host), str(GAME / "client" / "demo-scenario.json")]
        code, out, _, measures = run("import subprocess\n"
                                     f"print(subprocess.run({command!r}, input=b'{{\"op\":\"quit\"}}\\n', capture_output=True).stdout[:40])",
                                     changed(job_memory_mb=200, processes=4))
        self.assertIn(b"rea.client", out)
        self.assertGreaterEqual(measures["job_processes"], 2)
        self.assertEqual(measures["unverified_exits"], 0)

    @unittest.skipUnless(os.environ.get("REA_DOTNET") and os.environ.get("REA_GODOT"), "REA_DOTNET or REA_GODOT is not set")
    def test_godot_and_its_dotnet_host_are_counted(self):
        command = [os.environ["REA_GODOT"], "--headless", "--quit-after", "30", "--path", str(GAME / "client")]
        code, _, _, measures = run(f"import subprocess\nsubprocess.run({command!r}, capture_output=True)",
                                   changed(job_memory_mb=400, processes=6, seconds=120))
        self.assertEqual(code, 0)
        self.assertGreaterEqual(measures["job_processes"], 4)  # python, godot, dotnet, conhost
        self.assertGreater(measures["peak_job_mib"], 60)

    def test_a_job_that_allows_breakaway_is_refused(self):
        real = contained.WindowsJob
        with mock.patch.object(contained, "WindowsJob", lambda *a: real(*a, silent_breakaway=True)):
            with self.assertRaisesRegex(contained.Blocked, "allows breakaway"):
                run("print(1)")


if __name__ == "__main__":
    unittest.main(verbosity=2)
