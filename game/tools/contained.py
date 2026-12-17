"""Executa um comando no perfil Econômico, reutilizando o Job Object do toolkit (só importação).

O processo nasce dentro do job. O job recebe 480 MiB para que, somado a este supervisor, o total
fique nos 512 MiB do perfil; o total é medido e conferido no fim de cada execução.

LOTE-041-R1: o Python da Microsoft Store é um app empacotado, e o Windows cria os filhos de um app
empacotado fora de qualquer Job Object (política de app desktop padrão), mesmo sem BREAKAWAY_OK no
job. A raiz nasce agora com PROCESS_CREATION_DESKTOP_APP_BREAKAWAY_DISABLE_PROCESS_TREE, herdada
por toda a árvore, e um observador confere a árvore durante a execução: descendente fora do job é
fuga, encerrada e reportada como BLOCKED.

Revisão do LOTE-038: nenhuma falha é silenciosa. O encerramento do job é sempre comprovado, uma
falha ao ler stdout/stderr bloqueia a etapa, a saída capturada tem teto (a memória do supervisor
conta para o perfil) e a saída é devolvida em bytes, sem substituição de caracteres.
"""
import ctypes
import os
import subprocess
import sys
import threading
import time
from ctypes import wintypes
from dataclasses import dataclass
from pathlib import Path

sys.dont_write_bytecode = True  # nada de __pycache__ novo no toolkit
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from toolkit.batch import contained_process as base  # noqa: E402
from toolkit.batch.contained_process import ContainedProcess  # noqa: E402
from toolkit.batch.processor import (  # noqa: E402
    ContainmentFailure, ResourceEnforcementUnavailable, WindowsJob, available_memory_mb)

BELOW_NORMAL_PRIORITY_CLASS = 0x4000
PROC_THREAD_ATTRIBUTE_DESKTOP_APP_POLICY = 0x00020012
DESKTOP_APP_BREAKAWAY_DISABLE_PROCESS_TREE = 0x02
JOB_OBJECT_LIMIT_BREAKAWAY_OK = 0x00000800
JOB_OBJECT_LIMIT_SILENT_BREAKAWAY_OK = 0x00001000
JOB_OBJECT_BASIC_ACCOUNTING_INFORMATION = 1
PROCESS_TERMINATE = 0x0001
PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
SYNCHRONIZE = 0x00100000
ERROR_INVALID_PARAMETER = 87  # o processo já terminou
READER_JOIN_SECONDS = 10.0
CHUNK = 64 * 1024


@dataclass(frozen=True)
class Profile:
    cpu_percent: int = 25
    job_memory_mb: int = 480
    total_memory_mb: int = 512
    processes: int = 8
    seconds: float = 900
    start_free_mb: int = 2048
    run_free_mb: int = 1024
    output_limit_bytes: int = 8 * 1024 * 1024  # por fluxo; ultrapassar bloqueia a etapa


ECONOMIC = Profile()


class Blocked(RuntimeError):
    pass


class PROCESS_MEMORY_COUNTERS(ctypes.Structure):
    _fields_ = [("cb", wintypes.DWORD), ("PageFaultCount", wintypes.DWORD)] + [
        (name, ctypes.c_size_t) for name in (
            "PeakWorkingSetSize", "WorkingSetSize", "QuotaPeakPagedPoolUsage", "QuotaPagedPoolUsage",
            "QuotaPeakNonPagedPoolUsage", "QuotaNonPagedPoolUsage", "PagefileUsage", "PeakPagefileUsage")]


def supervisor_peak_mb():
    """Pico de memória comprometida (privada) deste supervisor: a mesma medida que o job limita."""
    counters = PROCESS_MEMORY_COUNTERS()
    counters.cb = ctypes.sizeof(counters)
    psapi = ctypes.WinDLL("psapi", use_last_error=True)
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.GetCurrentProcess.restype = ctypes.c_void_p
    psapi.GetProcessMemoryInfo.argtypes = (ctypes.c_void_p, ctypes.c_void_p, wintypes.DWORD)
    if not psapi.GetProcessMemoryInfo(kernel32.GetCurrentProcess(), ctypes.byref(counters), counters.cb):
        raise Blocked(f"BLOCKED: supervisor memory could not be read ({ctypes.get_last_error()})")
    return counters.PeakPagefileUsage / (1024 * 1024)


def resolve_venv(args):
    """Troca o lançador de um venv pelo interpretador base, como o próprio lançador faz.

    O lançador do venv inicia o Python da Store, que, como app empacotado, volta à política padrão e
    deixa os próprios filhos saírem do job. Iniciado direto com `__PYVENV_LAUNCHER__`, o interpretador
    usa o venv e herda a política da raiz. Devolve (argumentos, variáveis extras).
    """
    launcher = Path(str(args[0]))
    config = launcher.parent.parent / "pyvenv.cfg"
    if launcher.parent.name.lower() != "scripts" or launcher.name.lower() not in ("python.exe", "pythonw.exe") or not config.is_file():
        return list(args), {}
    values = dict(line.split("=", 1) for line in config.read_text(encoding="utf-8").splitlines() if "=" in line)
    values = {key.strip(): value.strip() for key, value in values.items()}
    executable = values.get("executable") or str(Path(values.get("home", "")) / "python.exe")
    if not Path(executable).is_file():
        raise Blocked(f"BLOCKED: venv base interpreter not found: {executable}")
    return [executable, *args[1:]], {"__PYVENV_LAUNCHER__": str(launcher)}


class TreeProcess(ContainedProcess):
    """Nasce no job e com a política que mantém dentro dele toda a árvore de descendentes."""

    def __init__(self, args, *, cwd, job_handles, environment=None):
        block = None
        if environment:
            merged = {**os.environ, **environment}
            block = ctypes.create_unicode_buffer("".join(f"{k}={v}\0" for k, v in sorted(merged.items())) + "\0")
        self._environment = block
        super().__init__(args, cwd=cwd, job_handles=job_handles)

    def _create(self, args, cwd, handles, jobs):
        kernel32 = self._kernel32
        policy = wintypes.DWORD(DESKTOP_APP_BREAKAWAY_DISABLE_PROCESS_TREE)
        size = ctypes.c_size_t()
        kernel32.InitializeProcThreadAttributeList(None, 3, 0, ctypes.byref(size))
        attributes = ctypes.create_string_buffer(size.value)
        if not kernel32.InitializeProcThreadAttributeList(attributes, 3, 0, ctypes.byref(size)):
            raise ctypes.WinError(ctypes.get_last_error())
        try:
            for attribute, value in ((base.PROC_THREAD_ATTRIBUTE_HANDLE_LIST, handles),
                                     (base.PROC_THREAD_ATTRIBUTE_JOB_LIST, jobs),
                                     (PROC_THREAD_ATTRIBUTE_DESKTOP_APP_POLICY, policy)):
                if not kernel32.UpdateProcThreadAttribute(attributes, 0, attribute, ctypes.byref(value), ctypes.sizeof(value), None, None):
                    raise ctypes.WinError(ctypes.get_last_error())
            startup = base.STARTUPINFOEXW()
            startup.StartupInfo.cb = ctypes.sizeof(startup)
            startup.StartupInfo.dwFlags = base.STARTF_USESTDHANDLES
            startup.StartupInfo.hStdInput, startup.StartupInfo.hStdOutput, startup.StartupInfo.hStdError = handles
            startup.lpAttributeList = ctypes.addressof(attributes)
            information = base.PROCESS_INFORMATION()
            command = ctypes.create_unicode_buffer(subprocess.list2cmdline(args))
            flags = base.EXTENDED_STARTUPINFO_PRESENT | base.CREATE_UNICODE_ENVIRONMENT
            environment = ctypes.addressof(self._environment) if self._environment is not None else None
            if not kernel32.CreateProcessW(None, command, None, None, True, flags, environment, cwd, ctypes.byref(startup), ctypes.byref(information)):
                raise ctypes.WinError(ctypes.get_last_error())
        finally:
            kernel32.DeleteProcThreadAttributeList(attributes)
        kernel32.CloseHandle(information.hThread)
        return information.hProcess, information.dwProcessId


class PROCESSENTRY32W(ctypes.Structure):
    _fields_ = [("dwSize", wintypes.DWORD), ("cntUsage", wintypes.DWORD), ("th32ProcessID", wintypes.DWORD),
                ("th32DefaultHeapID", ctypes.c_size_t), ("th32ModuleID", wintypes.DWORD), ("cntThreads", wintypes.DWORD),
                ("th32ParentProcessID", wintypes.DWORD), ("pcPriClassBase", ctypes.c_long), ("dwFlags", wintypes.DWORD),
                ("szExeFile", ctypes.c_wchar * 260)]


def _api():
    k = ctypes.WinDLL("kernel32", use_last_error=True)
    k.CreateToolhelp32Snapshot.restype = ctypes.c_void_p
    k.CreateToolhelp32Snapshot.argtypes = (wintypes.DWORD, wintypes.DWORD)
    k.Process32FirstW.argtypes = k.Process32NextW.argtypes = (ctypes.c_void_p, ctypes.POINTER(PROCESSENTRY32W))
    k.OpenProcess.restype = ctypes.c_void_p
    k.OpenProcess.argtypes = (wintypes.DWORD, wintypes.BOOL, wintypes.DWORD)
    k.GetProcessTimes.argtypes = (ctypes.c_void_p,) + (ctypes.POINTER(ctypes.c_ulonglong),) * 4
    k.IsProcessInJob.argtypes = (ctypes.c_void_p, ctypes.c_void_p, ctypes.POINTER(wintypes.BOOL))
    k.TerminateProcess.argtypes = (ctypes.c_void_p, wintypes.UINT)
    k.WaitForSingleObject.argtypes = (ctypes.c_void_p, wintypes.DWORD)
    k.CloseHandle.argtypes = (ctypes.c_void_p,)
    return k


def processes():
    """{pid: (pid do pai, executável)} de um instantâneo do sistema."""
    k = _api()
    snapshot = k.CreateToolhelp32Snapshot(0x2, 0)
    if not snapshot or snapshot == ctypes.c_void_p(-1).value:
        raise Blocked(f"BLOCKED: process snapshot failed ({ctypes.get_last_error()})")
    entry = PROCESSENTRY32W()
    entry.dwSize = ctypes.sizeof(entry)
    found = {}
    try:
        more = k.Process32FirstW(snapshot, ctypes.byref(entry))
        while more:
            found[entry.th32ProcessID] = (entry.th32ParentProcessID, entry.szExeFile)
            more = k.Process32NextW(snapshot, ctypes.byref(entry))
    finally:
        k.CloseHandle(snapshot)
    return found


class Tree:
    """Toda a descendência da raiz, conferida contra o job.

    Guarda um handle de cada processo visto: o pid não é reutilizado enquanto o handle existir, e o
    horário de criação descarta quem só herdou um pid antigo como "pai". Um processo que nasce e
    termina entre duas varreduras não é visto (contado em `unverified_exits` quando sumiu antes de
    ser aberto); por isso a raiz nasce com a política que impede a fuga, e o observador a confere.
    """

    def __init__(self, job):
        self.job, self.k = job, _api()
        self.known = {}  # pid -> (handle, criação, executável)
        self.escaped = []
        self.unverified_exits = 0

    def _open(self, pid):
        handle = self.k.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION | SYNCHRONIZE | PROCESS_TERMINATE, False, pid)
        if not handle:
            return None, ctypes.get_last_error()
        times = [ctypes.c_ulonglong() for _ in range(4)]
        if not self.k.GetProcessTimes(handle, *map(ctypes.byref, times)):
            error = ctypes.get_last_error()
            self.k.CloseHandle(handle)
            return None, error
        return (handle, times[0].value), 0

    def _inside(self, handle):
        result = wintypes.BOOL()
        if not self.k.IsProcessInJob(handle, self.job.handle, ctypes.byref(result)):
            raise Blocked(f"BLOCKED: job membership could not be read ({ctypes.get_last_error()})")
        return bool(result.value)

    def scan(self):
        """Inclui os novos descendentes; encerra e acusa os que estiverem fora do job."""
        for pid in self.job.process_ids():
            if pid not in self.known:
                opened, _ = self._open(pid)
                if opened:
                    self.known[pid] = (*opened, "?")
        snapshot = processes()
        grew = True
        while grew:
            grew = False
            for pid, (parent, exe) in snapshot.items():
                if pid in self.known or parent not in self.known:
                    continue
                opened, error = self._open(pid)
                if opened is None:
                    if error == ERROR_INVALID_PARAMETER:
                        self.unverified_exits += 1
                        self.known[pid] = (None, self.known[parent][1], exe)
                        grew = True
                        continue
                    raise Blocked(f"BLOCKED: descendant {exe} ({pid}) could not be inspected ({error})")
                handle, created = opened
                if created < self.known[parent][1]:
                    self.k.CloseHandle(handle)  # pid antigo reaproveitado: não é descendente
                    continue
                self.known[pid] = (handle, created, exe)
                grew = True
                if not self._inside(handle):
                    self.escaped.append(f"{exe} ({pid})")
        if self.escaped:
            self.end_escaped()
            raise Blocked(f"BLOCKED: process escaped the Job Object: {', '.join(self.escaped)}")

    def end_escaped(self):
        """Encerra e comprova o fim de todo descendente vivo fora do job."""
        for pid, (handle, _, exe) in self.known.items():
            if handle and self.k.WaitForSingleObject(handle, 0) != 0 and not self._inside(handle):
                self.k.TerminateProcess(handle, 1)
                if self.k.WaitForSingleObject(handle, 10_000) != 0:
                    raise Blocked(f"BLOCKED: escaped process {exe} ({pid}) did not end")

    def close(self):
        for handle, _, _ in self.known.values():
            if handle:
                self.k.CloseHandle(handle)
        self.known.clear()


def job_accounting(job):
    """(segundos de CPU, total de processos que já passaram pelo job)."""
    class ACCOUNTING(ctypes.Structure):
        _fields_ = [("TotalUserTime", ctypes.c_longlong), ("TotalKernelTime", ctypes.c_longlong),
                    ("ThisPeriodTotalUserTime", ctypes.c_longlong), ("ThisPeriodTotalKernelTime", ctypes.c_longlong),
                    ("TotalPageFaultCount", wintypes.DWORD), ("TotalProcesses", wintypes.DWORD),
                    ("ActiveProcesses", wintypes.DWORD), ("TotalTerminatedProcesses", wintypes.DWORD)]
    info = ACCOUNTING()
    job._query(JOB_OBJECT_BASIC_ACCOUNTING_INFORMATION, info)
    return (info.TotalUserTime + info.TotalKernelTime) / 1e7, info.TotalProcesses


def free_mb():
    try:
        return available_memory_mb()
    except ResourceEnforcementUnavailable as error:
        raise Blocked(f"BLOCKED: {error}") from error


def peak_job_mb(job):
    extended = job._extended_type()
    job._query(job.JOB_OBJECT_EXTENDED_LIMIT_INFORMATION, extended)
    return extended.PeakJobMemoryUsed / (1024 * 1024)


def read_chunk(stream):
    return stream.read1(CHUNK)


class Capture:
    """Lê um fluxo em bytes até o fim; guarda o erro em vez de engoli-lo."""

    def __init__(self, stream, limit):
        self.stream, self.limit = getattr(stream, "buffer", stream), limit
        self.chunks, self.size, self.error, self.overflow = [], 0, None, False
        self.thread = threading.Thread(target=self._run, daemon=True)

    def _run(self):
        try:
            while True:
                chunk = read_chunk(self.stream)
                if not chunk:
                    return
                self.size += len(chunk)
                if self.size > self.limit:
                    self.overflow = True  # continua drenando para o filho não travar no pipe
                else:
                    self.chunks.append(chunk)
        except BaseException as error:  # noqa: BLE001 — devolvido ao supervisor, nunca ignorado
            self.error = error
        finally:
            try:
                self.stream.close()
            except OSError as error:
                self.error = self.error or error

    def data(self):
        return b"".join(self.chunks)


def confirm_end(job, reason):
    """Encerra o que restar no job e comprova; qualquer dúvida vira BLOCKED."""
    try:
        problem = job.terminate_and_confirm()
        remaining = job.process_ids()
    except ContainmentFailure as error:
        raise Blocked(f"BLOCKED: {reason}; termination not confirmed: {error}") from error
    except ResourceEnforcementUnavailable as error:
        raise Blocked(f"BLOCKED: {reason}; job could not be inspected: {error}") from error
    if remaining:
        raise Blocked(f"BLOCKED: {reason}; {len(remaining)} process(es) still in the job")
    return problem


def run(args, cwd, profile=ECONOMIC):
    """Devolve (código, stdout, stderr, medidas), saídas em bytes. Bloqueia abaixo dos pisos e limites."""
    free = free_mb()
    if free < profile.start_free_mb:
        raise Blocked(f"BLOCKED: {free:.0f} MiB free, the Economic profile needs {profile.start_free_mb} MiB to start")
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.GetCurrentProcess.restype = ctypes.c_void_p
    kernel32.SetPriorityClass.argtypes = (ctypes.c_void_p, ctypes.c_ulong)
    if not kernel32.SetPriorityClass(kernel32.GetCurrentProcess(), BELOW_NORMAL_PRIORITY_CLASS):
        raise Blocked("BLOCKED: priority could not be lowered")  # os filhos herdam a classe
    try:
        # O construtor relê os limites do kernel e recusa o job se diferirem dos pedidos.
        job = WindowsJob(profile.cpu_percent, profile.job_memory_mb, profile.processes)
    except ResourceEnforcementUnavailable as error:
        raise Blocked(f"BLOCKED: Job Object unavailable: {error}") from error
    if job._applied_limits()[0] & (JOB_OBJECT_LIMIT_BREAKAWAY_OK | JOB_OBJECT_LIMIT_SILENT_BREAKAWAY_OK):
        job.close()
        raise Blocked("BLOCKED: the job allows breakaway")
    started = time.monotonic()
    lowest = free
    process = None
    tree = Tree(job)
    finished = False
    try:
        command, environment = resolve_venv([str(a) for a in args])
        process = TreeProcess(command, cwd=cwd, job_handles=(job.handle,), environment=environment)
        process.stdin.close()
        captures = [Capture(process.stdout, profile.output_limit_bytes), Capture(process.stderr, profile.output_limit_bytes)]
        for capture in captures:
            capture.thread.start()
        if not job.holds(process):
            raise Blocked("BLOCKED: the process is not inside the Job Object")
        tree.scan()
        while process.poll() is None:
            tree.scan()
            lowest = min(lowest, free_mb())
            if lowest < profile.run_free_mb:
                raise Blocked(f"BLOCKED: free memory fell to {lowest:.0f} MiB (floor {profile.run_free_mb})")
            if time.monotonic() - started > profile.seconds:
                raise Blocked(f"BLOCKED: exceeded {profile.seconds} s")
            if any(capture.overflow for capture in captures):
                raise Blocked(f"BLOCKED: output exceeded {profile.output_limit_bytes} bytes")
            time.sleep(0.05)
        tree.scan()
        peak = peak_job_mb(job)
        cpu_seconds, job_processes = job_accounting(job)
        leftovers = len(job.process_ids())  # netos que sobreviveram ao processo principal
        termination = confirm_end(job, "after exit") if leftovers else None
        tree.scan()  # nada pode ter escapado enquanto o job era encerrado
        for capture in captures:
            capture.thread.join(READER_JOIN_SECONDS)
            if capture.thread.is_alive():
                raise Blocked("BLOCKED: output pipe still open after the job ended")
            if capture.error is not None:
                raise Blocked(f"BLOCKED: output could not be read: {type(capture.error).__name__}: {capture.error}")
            if capture.overflow:
                raise Blocked(f"BLOCKED: output exceeded {profile.output_limit_bytes} bytes")
        supervisor = supervisor_peak_mb()
        if peak + supervisor > profile.total_memory_mb:
            raise Blocked(f"BLOCKED: job {peak:.0f} MiB + supervisor {supervisor:.0f} MiB exceed {profile.total_memory_mb} MiB")
        measures = {"seconds": round(time.monotonic() - started, 1), "peak_job_mib": round(peak, 1),
                    "peak_supervisor_mib": round(supervisor, 1), "free_mib_start": round(free),
                    "free_mib_lowest": round(lowest), "leftover_processes": leftovers,
                    "cpu_seconds": round(cpu_seconds, 2), "job_processes": job_processes,
                    "descendants_seen": len(tree.known), "unverified_exits": tree.unverified_exits}
        if termination:
            measures["termination"] = termination
        finished = True
        return process.returncode, captures[0].data(), captures[1].data(), measures
    finally:
        try:
            if not finished and process is not None:
                confirm_end(job, "aborted")  # comprova o fim antes de propagar o motivo original
        finally:
            try:
                tree.end_escaped()
            finally:
                tree.close()
                job.close()


def text(data):
    """Decodifica saída de ferramentas para exibição; nunca usado para comparar resultados."""
    return data.decode("utf-8", errors="backslashreplace")


if __name__ == "__main__":
    try:
        code, out, err, measures = run(sys.argv[1:], os.getcwd())
    except Blocked as blocked:
        print(blocked)
        sys.exit(75)
    sys.stdout.buffer.write(out)
    sys.stderr.buffer.write(err)
    print(measures)
    sys.exit(code)
