"""Testes do supervisor contido (LOTE-038). Uso: python -I -B game/tools/test_contained.py

Cada caso roda filhos reais em um Job Object com um perfil reduzido (64 MiB, 2 processos, 20 s),
mais apertado que o Econômico, e confere que o fim de cada processo foi comprovado.

LOTE-041-R1 (`TreeTests`): descendentes que não são Python (cmd, PowerShell, dotnet, Godot), venv e
fuga deliberada. `REA_DOTNET` e `REA_GODOT` habilitam os casos de dotnet e Godot; sem eles, SKIP.
LOTE-041-R3: nenhuma fuga proposital real é executada (o processo fugido ficaria sem controle de
recursos independente); fugas, falhas e encerramentos são exercitados com um sistema simulado.

LOTE-041-R2: rode com um interpretador convencional (python.org); o da Store é recusado como raiz.
`PidTests`, `FailClosedTests` e `EndingTests` exercitam o observador com um sistema simulado.
LOTE060-B (`EvidenceTests`): o registro de falhas. Os testes gravam numa pasta temporária, nunca na pasta
privada do usuário; o erro de acesso é simulado em `_open`, sem mexer em processo alheio.
"""
import json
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

# Muitos casos provocam BLOCKED de propósito: os registros deles não vão para a pasta privada.
os.environ[contained.LOG_DIR_VARIABLE] = tempfile.mkdtemp(prefix="rea-supervisor-test-")

PYTHON =os.environ.get("REA_PYTHON") or getattr(sys, "_base_executable", None) or sys.executable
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
            # LOTE-041-R3: o motivo original (tempo) é preservado; a falha de encerramento vem como nota.
            with self.assertRaisesRegex(contained.Blocked, "exceeded 1 s") as blocked:
                run("import time; time.sleep(30)", changed(seconds=1))
        self.assertIn("termination not confirmed", contained.describe(blocked.exception))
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
if contained.packaged_path(PYTHON):
    raise SystemExit(f"BLOCKED: {PYTHON} is a packaged (Store) interpreter; use a conventional one (REA_PYTHON)")
STORE = Path(os.environ.get("LOCALAPPDATA", "")) / "Microsoft" / "WindowsApps" / "python.exe"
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
time.sleep(2)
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


def blocked_pid(blocked):
    return int(str(blocked.exception).rsplit("(", 1)[1].split(")")[0])


def spawn(command, then="p.wait()"):
    return f"import subprocess, sys, time\np = subprocess.Popen({command}, stdin=subprocess.DEVNULL)\n{then}"


class TreeTests(unittest.TestCase):
    """Toda a árvore fica no job; rotas que não podem ser garantidas são recusadas antes de rodar."""

    def test_non_python_grandchildren_stay_in_the_job(self):
        code, _, _, measures = run(spawn(PING), TREE)
        self.assertEqual(code, 0)
        self.assertGreaterEqual(measures["job_processes"], 3)  # python, cmd, ping
        self.assertEqual(measures["descendants_seen"], measures["job_processes"])

    def test_memory_ceiling_covers_non_python_descendants(self):
        script = "try {{ $b = New-Object byte[] ({0}MB); $b[-1] = 1; 'allocated' }} catch {{ 'refused' }}"
        # 300 MB é recusado pelo job de 200 MiB; o pedido recusado entra no pico (LOTE-038), então
        # ele não pode passar do teto do perfil da etapa que roda estes testes.
        for size, expected in ((20, b"allocated"), (300, b"refused")):
            command = f"['powershell.exe', '-NoProfile', '-NonInteractive', '-Command', {script.format(size)!r}]"
            code, out, _, measures = run(f"import subprocess\nsubprocess.run({command})", TREE)
            self.assertEqual(out.strip().splitlines()[-1], expected, (out, measures))
            self.assertGreater(measures["peak_job_mib"], 40)  # o PowerShell conta no job

    @unittest.skipUnless(STORE.exists(), "no Store python alias on this host")
    def test_a_packaged_root_is_refused_before_any_process_exists(self):
        before = set(contained.processes())
        with self.assertRaisesRegex(contained.Blocked, "packaged app as root"):
            contained.run([str(STORE), "-c", "print(1)"], os.getcwd(), TREE)
        started = {pid for pid, (_, exe) in contained.processes().items() if pid not in before and exe.lower().startswith("python")}
        self.assertEqual(started, set())

    def test_the_tree_path_does_not_reach_windowsapps_aliases(self):
        _, out, _, _ = run("import os; print(os.environ['PATH'])", TREE)
        self.assertNotIn(b"windowsapps", out.lower())

    def test_an_explicit_breakaway_request_stays_in_the_job(self):
        # Fora de um app empacotado, pedir a política de fuga não tira o processo do job.
        pid_file = Path(tempfile.mkdtemp()) / "pid"
        code, _, _, measures = contained.run([PYTHON, "-I", "-B", "-c", BREAKAWAY, str(GAME.parent), str(pid_file)], os.getcwd(), TREE)
        self.assertEqual(code, 0)
        self.assertGreaterEqual(measures["leftover_processes"], 1)  # o cmd ficou no job e foi encerrado com ele
        self.assertFalse(alive(int(pid_file.read_text())))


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

    def test_venv_at_the_root_and_inside_the_tree_stays_in_the_job(self):
        folder = tempfile.mkdtemp()
        venv.EnvBuilder(with_pip=False).create(folder)
        launcher = str(Path(folder) / "Scripts" / "python.exe")
        inner = "import sys; print(sys.prefix); " + spawn(PING).replace("\n", "; ").replace("import subprocess, sys, time; ", "import subprocess, time; ")
        code, out, _, measures = contained.run([launcher, "-I", "-B", "-c", inner], os.getcwd(), TREE)
        self.assertEqual(code, 0)
        self.assertEqual(Path(out.decode().splitlines()[0]).resolve(), Path(folder).resolve())  # o venv vale
        self.assertGreaterEqual(measures["job_processes"], 3)  # interpretador, cmd, ping
        code, out, _, measures = run(f"import subprocess\nsubprocess.run([{launcher!r}, '-I', '-c', {inner!r}])", TREE)
        self.assertEqual(code, 0)
        self.assertEqual(measures["descendants_seen"], measures["job_processes"])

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


SLEEPER = ("import subprocess, sys, time; subprocess.Popen([sys.executable, '-I', '-c', 'import time; time.sleep(30)'],"
           " stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(30)")


class EvidenceTests(unittest.TestCase):
    """LOTE060-B: o que a limpeza descartaria fica gravado, sem mudar o que o supervisor faz."""

    def setUp(self):
        self.folder = Path(tempfile.mkdtemp(prefix="rea-evidence-"))
        patch = mock.patch.dict(os.environ, {contained.LOG_DIR_VARIABLE: str(self.folder)})
        patch.start()
        self.addCleanup(patch.stop)

    def records(self):
        return [(path.parent, json.loads(path.read_text(encoding="utf-8"))) for path in sorted(self.folder.glob("*/record.json"))]

    def record(self):
        found = self.records()
        self.assertEqual(len(found), 1, found)
        return found[0]

    def test_a_normal_end_leaves_no_record(self):
        self.assertEqual(run("print(1)")[0], 0)
        self.assertEqual(list(self.folder.iterdir()), [])

    def test_a_block_keeps_the_output_the_reason_and_who_was_still_running(self):
        with self.assertRaisesRegex(contained.Blocked, "exceeded 1 s"):
            run("import sys, time; print('antes do bloqueio', flush=True); print('erro', file=sys.stderr, flush=True); time.sleep(30)",
                changed(seconds=1))
        folder, record = self.record()
        self.assertEqual((record["outcome"], record["triggers"]), ("BLOCKED", ["BLOCKED"]))
        self.assertIn("exceeded 1 s", record["reason"])
        self.assertIn(b"antes do bloqueio", (folder / "stdout.log").read_bytes())
        self.assertIn(b"erro", (folder / "stderr.log").read_bytes())
        self.assertEqual(record["profile"]["job_memory_mb"], 64)
        self.assertEqual([(p["at_failure"], p["final"]) for p in record["processes"]], [("running", "0x00000001")])
        self.assertFalse(alive(record["processes"][0]["pid"]))

    def test_a_failed_process_is_recorded_with_its_exit_code(self):
        code, _, err, _ = run("import sys; sys.stderr.write('falhou'); raise SystemExit(3)")
        self.assertEqual((code, err), (3, b"falhou"))
        folder, record = self.record()
        self.assertEqual((record["outcome"], record["triggers"], record["root_exit"]), ("COMPLETED", ["EXIT"], "0x00000003"))
        self.assertEqual((folder / "stderr.log").read_bytes(), b"falhou")

    def test_a_crashed_child_is_recorded_even_when_the_root_succeeds(self):
        crash = "import ctypes, time; time.sleep(1); ctypes.windll.kernel32.ExitProcess(0xC0000005)"
        code, _, _, _ = run(f"import subprocess, sys\nsubprocess.run([sys.executable, '-I', '-c', {crash!r}])")
        self.assertEqual(code, 0)
        _, record = self.record()
        self.assertEqual(record["triggers"], ["PROCESS_CRASH"])
        self.assertIn("0xc0000005", [p["final"] for p in record["processes"]])

    def test_a_denied_allocation_is_recorded_even_with_exit_zero(self):
        code, _, _, measures = run("try: bytearray(100 * 1024 * 1024)\nexcept MemoryError: pass")
        self.assertEqual(code, 0)
        _, record = self.record()
        self.assertEqual(record["triggers"], ["MEMORY_DENIED"])
        self.assertTrue(record["memory_denied"])
        self.assertGreater(record["peak_job_mib"], 64)
        self.assertEqual(record["peak_job_mib"], measures["peak_job_mib"])

    def access_refused(self, only_descendants):
        """Roda uma raiz com um filho que o supervisor "não consegue abrir" (erro 5, simulado)."""
        opened = contained.Tree._open

        def refuse(tree, pid):
            return opened(tree, pid) if pid == tree.root else (None, 5)

        patches = [mock.patch.object(contained.Tree, "_open", refuse)]
        if only_descendants:  # fora da lista do job, o filho só aparece no instantâneo
            patches.append(mock.patch.object(contained.Tree, "_job_ids", lambda tree: {tree.root}))
        else:  # o filho só é visto pela lista do job: o instantâneo mostra o que ela já devolveu
            # sem isto, um filho nascido entre as duas leituras sai como "descendant" (LOTE061)
            listed, job_ids, snapshot = set(), contained.Tree._job_ids, contained.Tree._snapshot

            def job_members(tree):
                found = job_ids(tree)
                listed.update(found)
                return found

            patches.append(mock.patch.object(contained.Tree, "_job_ids", job_members))
            patches.append(mock.patch.object(contained.Tree, "_snapshot",
                                             lambda tree: {pid: v for pid, v in snapshot(tree).items() if pid in listed}))
        for patch in patches:
            patch.start()
            self.addCleanup(patch.stop)
        expected = r"descendant \S+ \(\d+\)" if only_descendants else r"job member \d+"
        with self.assertRaisesRegex(contained.Blocked, expected + r" could not be opened \(5\)"):
            run(SLEEPER)
        _, record = self.record()
        failure = record["open_failures"][0]
        root = next(p for p in record["processes"] if p["pid"] == failure["parent"])
        self.assertEqual((failure["error"], failure["parent_state"]), (5, "running"))
        self.assertTrue(failure["exe"].lower().startswith("python"), failure)
        self.assertEqual(root["at_failure"], "running")
        self.assertFalse(alive(failure["pid"]))  # o filho fica no job e é encerrado com ele, como antes

    def test_an_access_error_on_a_job_member_is_recorded_with_the_process_data(self):
        self.access_refused(only_descendants=False)

    def test_an_access_error_on_a_descendant_is_recorded_with_the_process_data(self):
        self.access_refused(only_descendants=True)

    def test_the_record_hides_the_user_and_the_machine(self):
        secret = [str(Path.home()), str(Path.home()).replace("\\", "/"), os.environ["USERNAME"], os.environ["COMPUTERNAME"]]
        with mock.patch.dict(os.environ, {"REA_TEST_SECRET": "nao-gravar-ambiente"}):
            run(f"print({' '.join(secret)!r}); raise SystemExit(2)")
        folder, _ = self.record()
        written = b"".join(path.read_bytes() for path in folder.iterdir()).lower()
        for value in secret:
            self.assertNotIn(value.lower().encode(), written)
        self.assertNotIn(b"nao-gravar-ambiente", written)
        self.assertIn(b"%userprofile%", (folder / "stdout.log").read_bytes().lower())

    def git_setup(self, global_config):
        """Repositório e configurações de Git falsos numa pasta temporária; o Git real não é consultado."""
        root = Path(tempfile.mkdtemp(prefix="rea-git-"))
        (root / "repo" / ".git").mkdir(parents=True)
        (root / "global").write_text(global_config, encoding="utf-8")
        patch = mock.patch.dict(os.environ, {"GIT_CONFIG_GLOBAL": str(root / "global"),
                                             "GIT_CONFIG_SYSTEM": str(root / "sem-sistema")})
        patch.start()
        self.addCleanup(patch.stop)
        return root

    def test_the_record_hides_the_configured_git_emails(self):
        # o primeiro contém o nome do usuário: a troca do e-mail tem de vir antes da troca do nome
        emails = [f"{os.environ['USERNAME']}.falso@exemplo.invalid", "local@exemplo.invalid",
                  "incluido@exemplo.invalid", "ambiente@exemplo.invalid"]
        root = self.git_setup(f'[user]\n\temail = "{emails[0]}" # comentário\n[include]\n\tpath = extra\n')
        (root / "repo" / ".git" / "config").write_text(f"[user] email = {emails[1]}\n", encoding="utf-8")
        (root / "extra").write_text(f"[user]\n email = {emails[2]} ; outro\n", encoding="utf-8")
        printed = " <" + "> <".join([*emails, emails[0].upper()]) + ">"
        code = "import sys; print(sys.argv[1]); print(sys.argv[1], file=sys.stderr); raise SystemExit(2)"
        with mock.patch.dict(os.environ, {"GIT_COMMITTER_EMAIL": emails[3]}):
            _, out, _, _ = contained.run([*child(code), printed], str(root / "repo"), SMALL)
        self.assertIn(emails[0].encode(), out)  # quem chamou recebe a saída sem alteração
        folder, record = self.record()
        written = b"".join(path.read_bytes() for path in folder.iterdir()).lower()
        for email in emails:
            self.assertNotIn(email.split("@")[0].lower().encode() + b"@", written)
        self.assertEqual((folder / "stdout.log").read_bytes().count(b"%GIT_EMAIL%"), 5)
        self.assertEqual(record["command"][-1].count("%GIT_EMAIL%"), 5)
        self.assertEqual(record["git_config_unreadable"], 0)

    def test_reading_git_emails_starts_no_process_and_reaches_no_network_path(self):
        root = self.git_setup('[include]\n\tpath = //servidor.invalid/pasta/config\n[user]\n\temail = a@exemplo.invalid\n')
        read, real = [], Path.read_text

        def spy(path, *args, **kwargs):
            read.append(str(path))
            return real(path, *args, **kwargs)

        with mock.patch.object(Path, "read_text", spy), \
                mock.patch.object(contained.subprocess, "Popen", side_effect=AssertionError("process started")):
            emails, unreadable = contained.git_emails(root / "repo")
        self.assertIn("a@exemplo.invalid", emails)
        self.assertEqual(unreadable, 0)
        self.assertEqual([path for path in read if path.startswith(("\\\\", "//"))], [])

    def test_an_unreadable_git_config_is_declared_in_the_record(self):
        root = self.git_setup("")
        (root / "repo" / ".git" / "config").mkdir()  # uma pasta no lugar do arquivo: a leitura é negada
        self.assertEqual(contained.run(child("raise SystemExit(2)"), str(root / "repo"), SMALL)[0], 2)
        self.assertEqual(self.record()[1]["git_config_unreadable"], 1)

    def test_a_record_is_never_written_inside_the_repository(self):
        inside = contained.REPOSITORY / "game" / "tools" / "nunca-criar"
        with mock.patch.dict(os.environ, {contained.LOG_DIR_VARIABLE: str(inside)}):
            self.assertEqual(run("raise SystemExit(4)")[0], 4)
        self.assertFalse(inside.exists())

    def test_a_record_that_cannot_be_written_does_not_change_the_result(self):
        blocker = self.folder / "arquivo"
        blocker.write_text("x", encoding="utf-8")
        with mock.patch.dict(os.environ, {contained.LOG_DIR_VARIABLE: str(blocker)}):
            self.assertEqual(run("raise SystemExit(4)")[0], 4)
            with self.assertRaisesRegex(contained.Blocked, "exceeded 1 s"):
                run("import time; time.sleep(30)", changed(seconds=1))
        with mock.patch.object(contained.Evidence, "_members", side_effect=RuntimeError("leitura")):
            with self.assertRaisesRegex(contained.Blocked, "exceeded 1 s"):
                run("import time; time.sleep(30)", changed(seconds=1))


class World(contained.Tree):
    """Observador sobre um sistema simulado: pid -> dados do processo; o handle é o próprio pid."""

    def __init__(self, members, procs):
        self.job, self.k = None, None
        self.known, self.problems, self.ended, self.root = {}, [], 0, min(members)
        self.members, self.procs, self.closed, self.on_end = set(members), procs, [], {}

    def _snapshot(self):
        return {pid: (p["parent"], p["exe"]) for pid, p in self.procs.items()}

    def _job_ids(self):
        return set(self.members)

    def _open(self, pid):
        p = self.procs.get(pid)
        if p is None or p.get("error"):
            return None, (p or {}).get("error", contained.ERROR_INVALID_PARAMETER)
        return (pid, p["created"]), 0

    def _parent(self, handle):
        return self.procs[handle].get("real_parent", self.procs[handle]["parent"])

    def _inside(self, handle):
        return self.procs[handle].get("inside", True)

    def _packaged(self, handle):
        return self.procs[handle].get("packaged", False)

    def _alive(self, handle):
        return self.procs[handle].get("alive", True)

    def _end(self, member, pid):
        if self.procs[pid].get("unkillable"):
            raise contained.Blocked(f"BLOCKED: process {member.exe} ({pid}) did not end")
        self.procs[pid]["alive"] = False
        self.procs.update(self.on_end.pop(pid, {}))  # filho criado enquanto era encerrado

    def _close(self, handle):
        self.closed.append(handle)


def proc(parent, created, exe="cmd.exe", **extra):
    return {"parent": parent, "created": created, "exe": exe, **extra}


ROOT = {1: proc(0, 10, "python.exe")}


class PidTests(unittest.TestCase):
    """P07: pid reaproveitado ou pai antigo nunca fazem um processo alheio passar por descendente."""

    def test_a_stale_snapshot_entry_is_not_taken_for_a_descendant(self):
        tree = World({1}, {**ROOT, 7: proc(1, 20, inside=False, real_parent=99)})
        tree.scan()  # o pid 7 já é de outro processo: não é acusado nem encerrado
        self.assertNotIn(7, tree.known)
        self.assertIn(7, tree.closed)
        self.assertTrue(tree.procs[7].get("alive", True))

    def test_a_process_older_than_its_supposed_parent_is_ignored(self):
        tree = World({1}, {**ROOT, 7: proc(1, 5, inside=False)})
        tree.scan()
        self.assertNotIn(7, tree.known)

    def test_a_listed_job_member_whose_pid_was_reused_is_ignored(self):
        tree = World({1, 7}, {**ROOT, 7: proc(0, 20, inside=False)})
        tree.scan()
        self.assertNotIn(7, tree.known)
        self.assertIn(7, tree.closed)


class FailClosedTests(unittest.TestCase):
    """P08: falha de enumeração, abertura ou verificação vira BLOCKED."""

    def test_a_descendant_that_ends_before_it_is_opened_blocks(self):
        with self.assertRaisesRegex(contained.Blocked, "ended before it could be verified"):
            World({1}, {**ROOT, 7: proc(1, 20, error=contained.ERROR_INVALID_PARAMETER)}).scan()

    def test_a_descendant_that_cannot_be_opened_blocks(self):
        with self.assertRaisesRegex(contained.Blocked, r"could not be opened \(5\)"):
            World({1}, {**ROOT, 7: proc(1, 20, error=5)}).scan()

    def test_a_job_member_that_cannot_be_opened_blocks(self):
        with self.assertRaisesRegex(contained.Blocked, r"job member 7 could not be opened \(5\)"):
            World({1, 7}, {**ROOT, 7: proc(1, 20, error=5)}).scan()

    def test_failed_verifications_block(self):
        for method in ("_inside", "_packaged", "_parent", "_snapshot", "_job_ids"):
            with self.subTest(method), mock.patch.object(World, method, side_effect=contained.Blocked(f"BLOCKED: {method}")):
                with self.assertRaisesRegex(contained.Blocked, method):
                    World({1}, {**ROOT, 7: proc(1, 20)}).scan()

    def test_real_primitives_fail_closed(self):
        k = mock.Mock()
        k.CreateToolhelp32Snapshot.return_value = None
        with mock.patch.object(contained, "_api", return_value=k), self.assertRaisesRegex(contained.Blocked, "snapshot failed"):
            contained.processes()
        k.CreateToolhelp32Snapshot.return_value = 5
        k.Process32FirstW.return_value = 0
        with mock.patch.object(contained, "_api", return_value=k), self.assertRaisesRegex(contained.Blocked, "could not be read"):
            contained.processes()
        tree = World({1}, dict(ROOT))
        tree.k = mock.Mock()
        tree.k.GetPackageFullName.return_value = 5
        with self.assertRaisesRegex(contained.Blocked, "package identity"):
            contained.Tree._packaged(tree, 1)
        tree.k.WaitForSingleObject.return_value = 0xFFFFFFFF
        with self.assertRaisesRegex(contained.Blocked, "state could not be read"):
            contained.Tree._alive(tree, 1)

    def test_a_job_member_that_already_ended_is_not_a_failure(self):
        World({1, 7}, {**ROOT, 7: proc(1, 20, error=contained.ERROR_INVALID_PARAMETER)}).scan()


class EndingTests(unittest.TestCase):
    """P09: tudo o que não pode ser garantido é encerrado e o fim comprovado, inclusive fugas concorrentes."""

    def test_an_escape_and_the_child_it_creates_while_ending_are_both_ended(self):
        tree = World({1}, {**ROOT, 7: proc(1, 20, inside=False)})
        tree.on_end = {7: {8: proc(7, 30, "ping.exe", inside=False)}}
        with self.assertRaisesRegex(contained.Blocked, r"escaped the Job Object: cmd.exe \(7\)"):
            tree.scan()
        self.assertFalse(tree.procs[7]["alive"])
        self.assertFalse(tree.procs[8]["alive"])
        self.assertEqual(tree.ended, 2)

    def test_a_packaged_descendant_inside_the_job_is_ended(self):
        tree = World({1, 7}, {**ROOT, 7: proc(1, 20, "python3.13.exe", packaged=True)})
        with self.assertRaisesRegex(contained.Blocked, "packaged app in the tree"):
            tree.scan()
        self.assertFalse(tree.procs[7]["alive"])

    def test_finish_reports_an_escape_found_only_at_the_end(self):
        tree = World({1}, dict(ROOT))
        tree.scan()
        tree.procs[9] = proc(1, 40, inside=False)
        with self.assertRaisesRegex(contained.Blocked, r"\(9\)"):
            tree.finish()
        self.assertFalse(tree.procs[9]["alive"])

    def test_escapes_that_keep_appearing_block(self):
        tree = World({1}, {**ROOT, 100: proc(1, 20, inside=False)})
        tree.on_end = {pid: {pid + 1: proc(pid, 20 + pid, inside=False)} for pid in range(100, 200)}
        with self.assertRaisesRegex(contained.Blocked, "kept appearing"):
            tree.scan()

    def test_an_end_that_is_not_confirmed_blocks(self):
        tree = World({1}, dict(ROOT))
        tree.k = mock.Mock()
        tree.k.WaitForSingleObject.return_value = contained.WAIT_TIMEOUT
        with self.assertRaisesRegex(contained.Blocked, "did not end"):
            contained.Tree._end(tree, contained.Member(7, 20, "cmd.exe", False, False), 7)

    def test_one_end_that_fails_does_not_stop_the_others(self):
        tree = World({1}, {**ROOT, 7: proc(1, 20, inside=False, unkillable=True), 8: proc(1, 21, inside=False)})
        with self.assertRaisesRegex(contained.Blocked, r"\(7\) did not end"):
            tree.scan()
        self.assertFalse(tree.procs[8]["alive"])

    def test_a_failed_discovery_still_ends_what_is_known(self):
        tree = World({1}, {**ROOT, 7: proc(1, 20, inside=False)})
        real = World._discover
        calls = []
        def discover(self):
            calls.append(1)
            if len(calls) > 1:
                raise contained.Blocked("BLOCKED: snapshot failed (5)")
            real(self)
        with mock.patch.object(World, "_discover", discover), self.assertRaisesRegex(contained.Blocked, "snapshot failed"):
            tree.scan()
        self.assertFalse(tree.procs[7]["alive"])

    def test_handles_are_closed_when_a_verification_fails(self):
        with mock.patch.object(World, "_parent", side_effect=contained.Blocked("BLOCKED: parent")):
            tree = World({1}, {**ROOT, 7: proc(1, 20)})
            with self.assertRaises(contained.Blocked):
                tree.scan()
        self.assertIn(7, tree.closed)
        with mock.patch.object(World, "_inside", side_effect=contained.Blocked("BLOCKED: inside")):
            tree = World({1}, dict(ROOT))
            with self.assertRaises(contained.Blocked):
                tree.scan()
        self.assertIn(1, tree.closed)


class CleanupTests(unittest.TestCase):
    """P08/P09: a limpeza roda inteira e não troca o erro original."""

    def test_every_action_runs_and_the_original_error_is_kept(self):
        done = []
        original = contained.Blocked("BLOCKED: exceeded 2 s")
        def broken():
            raise contained.Blocked("BLOCKED: job could not be closed")
        contained.cleanup(original, [broken, lambda: done.append(1)])
        self.assertEqual(done, [1])
        self.assertEqual(str(original), "BLOCKED: exceeded 2 s")
        self.assertIn("job could not be closed", original.__notes__[0])

    def test_without_an_original_error_a_cleanup_failure_blocks(self):
        done = []
        with self.assertRaisesRegex(contained.Blocked, "cleanup failed: BLOCKED: x"):
            contained.cleanup(None, [lambda: (_ for _ in ()).throw(contained.Blocked("BLOCKED: x")), lambda: done.append(1)])
        self.assertEqual(done, [1])


class RouteTests(unittest.TestCase):
    """P10/item 1: só ferramentas conhecidas e validadas viram raiz; nada é criado antes da recusa."""

    def test_an_unknown_tool_is_refused_as_root(self):
        cmd = os.path.join(os.environ["SystemRoot"], "System32", "cmd.exe")
        with self.assertRaisesRegex(contained.Blocked, "not a known, validated tool"):
            contained.resolve_root([cmd, "/c", "echo"], contained.tree_environment({}))

    def test_the_conventional_interpreter_is_a_known_root(self):
        self.assertEqual(contained.resolve_root([PYTHON, "-c", "1"], contained.tree_environment({}))[0], os.path.abspath(PYTHON))

    def test_a_packaged_path_is_refused_as_root(self):
        with mock.patch("os.path.isfile", return_value=True):
            with self.assertRaisesRegex(contained.Blocked, "packaged app as root"):
                contained.resolve_root([r"C:\Program Files\WindowsApps\Some.App_1.0_x64__abc\app.exe"], {})


if __name__ == "__main__":
    unittest.main(verbosity=2)
