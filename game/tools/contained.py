"""Executa um comando no perfil Econômico, reutilizando o Job Object do toolkit (só importação).

O processo nasce dentro do job. O job recebe 480 MiB para que, somado a este supervisor, o total
fique nos 512 MiB do perfil; o total é medido e conferido no fim de cada execução.

LOTE-041-R1: o Python da Microsoft Store é um app empacotado, e o Windows cria os filhos de um app
empacotado fora de qualquer Job Object (política de app desktop padrão), mesmo sem BREAKAWAY_OK no
job. A raiz nasce agora com PROCESS_CREATION_DESKTOP_APP_BREAKAWAY_DISABLE_PROCESS_TREE, herdada
por toda a árvore, e um observador confere a árvore durante a execução: descendente fora do job é
fuga, encerrada e reportada como BLOCKED.

LOTE-041-R2: prevenção antes de detecção. A causa é eliminada usando um interpretador convencional
(python.org): processo não empacotado não sai do job sem BREAKAWAY_OK, que é recusado. Rotas que não
podem ser garantidas são bloqueadas: app empacotado como raiz (antes de criar o processo) ou na árvore
(ao ser visto), e o PATH da árvore não alcança os aliases de `WindowsApps`. A raiz nasce suspensa e só
roda depois de conferida. O observador continua como proteção complementar: pid fixado por handle,
pai lido do próprio processo, toda falha de enumeração, abertura ou verificação vira BLOCKED, e o
encerramento dos descendentes fora do job é repetido até nada novo aparecer.

LOTE-041-R3: a garantia vale só para rotas conhecidas, autorizadas e validadas; o supervisor não é
uma sandbox universal. A raiz precisa ser uma ferramenta conhecida (interpretador convencional,
REA_DOTNET, REA_GODOT). A limpeza executa todas as etapas mesmo quando uma falha, fecha todos os
handles e não substitui o erro original (as falhas de limpeza viram notas nele). Rotas não garantidas
(app empacotado chamado por caminho absoluto, processos criados por serviços) só são detectadas, e
o PATH filtrado reduz o alcance dos aliases, mas não é garantia.

Revisão do LOTE-038: nenhuma falha é silenciosa. O encerramento do job é sempre comprovado, uma
falha ao ler stdout/stderr bloqueia a etapa, a saída capturada tem teto (a memória do supervisor
conta para o perfil) e a saída é devolvida em bytes, sem substituição de caracteres.
"""
import ctypes
import os
import shutil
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
ERROR_INSUFFICIENT_BUFFER = 122  # GetPackageFullName: o processo tem pacote
APPMODEL_ERROR_NO_PACKAGE = 15700
CREATE_SUSPENDED = 0x00000004
WAIT_OBJECT_0, WAIT_TIMEOUT = 0, 0x102
END_ROUNDS = 20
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


def packaged_path(path):
    """Aliases e pacotes da Store moram em pastas `WindowsApps`."""
    return "\\windowsapps\\" in str(path).lower().replace("/", "\\")


def tree_environment(extra):
    """Ambiente da árvore: o do supervisor, mais `extra`, com o PATH sem pastas `WindowsApps`."""
    environment = {**os.environ, **extra}
    key = next((name for name in environment if name.upper() == "PATH"), "PATH")
    entries = environment.get(key, "").split(os.pathsep)
    environment[key] = os.pathsep.join(entry for entry in entries if entry and not packaged_path(entry + "\\"))
    return environment


def resolve_root(args, environment):
    """Caminho absoluto do executável raiz; app empacotado é recusado antes de qualquer processo existir."""
    name = str(args[0])
    path = name if os.path.isabs(name) else shutil.which(name, path=next(
        (value for key, value in environment.items() if key.upper() == "PATH"), ""))
    if not path or not os.path.isfile(path):
        raise Blocked(f"BLOCKED: executable not found: {name}")
    if packaged_path(path):
        raise Blocked(f"BLOCKED: packaged app as root, containment cannot be guaranteed: {path}; use a conventional interpreter (REA_PYTHON)")
    if same_file(path) not in known_roots():
        raise Blocked(f"BLOCKED: root is not a known, validated tool: {path} (allowed: conventional python, REA_DOTNET, REA_GODOT)")
    return [os.path.abspath(path), *args[1:]]


def same_file(path):
    return os.path.normcase(os.path.realpath(str(path)))


def known_roots():
    """Raízes validadas: o interpretador convencional, o dotnet e o Godot configurados."""
    candidates = [os.environ.get("REA_PYTHON"), getattr(sys, "_base_executable", None), sys.executable,
                  os.environ.get("REA_DOTNET"), os.environ.get("REA_GODOT")]
    return {same_file(c) for c in candidates if c and not packaged_path(c) and os.path.isfile(c)}


class TreeProcess(ContainedProcess):
    """Nasce suspensa, no job e com a política que mantém dentro dele toda a árvore de descendentes."""

    def __init__(self, args, *, cwd, job_handles, environment):
        self._environment = ctypes.create_unicode_buffer(
            "".join(f"{k}={v}\0" for k, v in sorted(environment.items(), key=lambda item: item[0].upper())) + "\0")
        self._thread = None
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
            flags = base.EXTENDED_STARTUPINFO_PRESENT | base.CREATE_UNICODE_ENVIRONMENT | CREATE_SUSPENDED
            if not kernel32.CreateProcessW(None, command, None, None, True, flags, ctypes.addressof(self._environment), cwd, ctypes.byref(startup), ctypes.byref(information)):
                raise ctypes.WinError(ctypes.get_last_error())
        finally:
            kernel32.DeleteProcThreadAttributeList(attributes)
        self._thread = information.hThread
        return information.hProcess, information.dwProcessId

    def resume(self):
        k = _api()
        try:
            if k.ResumeThread(self._thread) == 0xFFFFFFFF:
                raise Blocked(f"BLOCKED: the root could not be resumed ({ctypes.get_last_error()})")
        finally:
            self.release_thread()

    def release_thread(self):
        if self._thread:
            _api().CloseHandle(self._thread)
            self._thread = None


class PROCESSENTRY32W(ctypes.Structure):
    _fields_ = [("dwSize", wintypes.DWORD), ("cntUsage", wintypes.DWORD), ("th32ProcessID", wintypes.DWORD),
                ("th32DefaultHeapID", ctypes.c_size_t), ("th32ModuleID", wintypes.DWORD), ("cntThreads", wintypes.DWORD),
                ("th32ParentProcessID", wintypes.DWORD), ("pcPriClassBase", ctypes.c_long), ("dwFlags", wintypes.DWORD),
                ("szExeFile", ctypes.c_wchar * 260)]


class PROCESS_BASIC_INFORMATION(ctypes.Structure):
    _fields_ = [("ExitStatus", ctypes.c_long), ("PebBaseAddress", ctypes.c_void_p), ("AffinityMask", ctypes.c_size_t),
                ("BasePriority", ctypes.c_long), ("UniqueProcessId", ctypes.c_size_t),
                ("InheritedFromUniqueProcessId", ctypes.c_size_t)]


def _api():
    k = ctypes.WinDLL("kernel32", use_last_error=True)
    k.CreateToolhelp32Snapshot.restype = ctypes.c_void_p
    k.CreateToolhelp32Snapshot.argtypes = (wintypes.DWORD, wintypes.DWORD)
    k.Process32FirstW.argtypes = k.Process32NextW.argtypes = (ctypes.c_void_p, ctypes.POINTER(PROCESSENTRY32W))
    k.OpenProcess.restype = ctypes.c_void_p
    k.OpenProcess.argtypes = (wintypes.DWORD, wintypes.BOOL, wintypes.DWORD)
    k.GetProcessTimes.argtypes = (ctypes.c_void_p,) + (ctypes.POINTER(ctypes.c_ulonglong),) * 4
    k.IsProcessInJob.argtypes = (ctypes.c_void_p, ctypes.c_void_p, ctypes.POINTER(wintypes.BOOL))
    k.GetPackageFullName.argtypes = (ctypes.c_void_p, ctypes.POINTER(ctypes.c_uint32), ctypes.c_void_p)
    k.GetPackageFullName.restype = ctypes.c_long
    k.TerminateProcess.argtypes = (ctypes.c_void_p, wintypes.UINT)
    k.WaitForSingleObject.argtypes = (ctypes.c_void_p, wintypes.DWORD)
    k.WaitForSingleObject.restype = wintypes.DWORD
    k.ResumeThread.argtypes = (ctypes.c_void_p,)
    k.ResumeThread.restype = wintypes.DWORD
    k.CloseHandle.argtypes = (ctypes.c_void_p,)
    return k


def processes():
    """{pid: (pid do pai, executável)} de um instantâneo do sistema; falha vira BLOCKED."""
    k = _api()
    snapshot = k.CreateToolhelp32Snapshot(0x2, 0)
    if not snapshot or snapshot == ctypes.c_void_p(-1).value:
        raise Blocked(f"BLOCKED: process snapshot failed ({ctypes.get_last_error()})")
    entry = PROCESSENTRY32W()
    entry.dwSize = ctypes.sizeof(entry)
    found = {}
    try:
        if not k.Process32FirstW(snapshot, ctypes.byref(entry)):
            raise Blocked(f"BLOCKED: process snapshot could not be read ({ctypes.get_last_error()})")
        while True:
            found[entry.th32ProcessID] = (entry.th32ParentProcessID, entry.szExeFile)
            if not k.Process32NextW(snapshot, ctypes.byref(entry)):
                if ctypes.get_last_error() != 18:  # ERROR_NO_MORE_FILES
                    raise Blocked(f"BLOCKED: process snapshot read was interrupted ({ctypes.get_last_error()})")
                break
    finally:
        k.CloseHandle(snapshot)
    return found


@dataclass
class Member:
    handle: int
    created: int
    exe: str
    inside: bool
    packaged: bool


class Tree:
    """Toda a descendência da raiz, conferida contra o job (proteção complementar à prevenção).

    Cada processo visto fica com um handle aberto: o pid dele não é reutilizado enquanto o handle
    existir. Um candidato a descendente só é aceito se o pai lido do próprio processo (com o pid já
    fixado) for o do instantâneo e se ele tiver nascido depois desse pai. Toda falha de enumeração,
    abertura ou verificação vira BLOCKED, inclusive o descendente que termina antes de ser aberto. Um
    processo que nasce e termina entre duas varreduras não é visto: por isso a prevenção vem antes.
    """

    def __init__(self, job):
        self.job, self.k = job, _api()
        self.known = {}  # pid -> Member
        self.problems = []
        self.ended = 0  # fora do job ou empacotados, encerrados e comprovados

    # Primitivas do sistema, isoladas para os testes de falha.
    def _snapshot(self):
        return processes()

    def _job_ids(self):
        try:
            return self.job.process_ids()
        except (ContainmentFailure, ResourceEnforcementUnavailable, OSError) as error:
            raise Blocked(f"BLOCKED: job members could not be listed ({error})") from error

    def _open(self, pid):
        """(handle, criação) ou (None, erro)."""
        handle = self.k.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION | SYNCHRONIZE | PROCESS_TERMINATE, False, pid)
        if not handle:
            return None, ctypes.get_last_error()
        times = [ctypes.c_ulonglong() for _ in range(4)]
        if not self.k.GetProcessTimes(handle, *map(ctypes.byref, times)):
            error = ctypes.get_last_error()
            self.k.CloseHandle(handle)
            raise Blocked(f"BLOCKED: creation time of process {pid} could not be read ({error})")
        return (handle, times[0].value), 0

    def _parent(self, handle):
        info = PROCESS_BASIC_INFORMATION()
        ntdll = ctypes.WinDLL("ntdll")
        ntdll.NtQueryInformationProcess.argtypes = (ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p, ctypes.c_ulong, ctypes.c_void_p)
        status = ntdll.NtQueryInformationProcess(handle, 0, ctypes.byref(info), ctypes.sizeof(info), None)
        if status != 0:
            raise Blocked(f"BLOCKED: parent process could not be read (status {status & 0xFFFFFFFF:#x})")
        return info.InheritedFromUniqueProcessId

    def _inside(self, handle):
        result = wintypes.BOOL()
        if not self.k.IsProcessInJob(handle, self.job.handle, ctypes.byref(result)):
            raise Blocked(f"BLOCKED: job membership could not be read ({ctypes.get_last_error()})")
        return bool(result.value)

    def _packaged(self, handle):
        length = ctypes.c_uint32(0)
        result = self.k.GetPackageFullName(handle, ctypes.byref(length), None)
        if result == APPMODEL_ERROR_NO_PACKAGE:
            return False
        if result in (0, ERROR_INSUFFICIENT_BUFFER):
            return True
        raise Blocked(f"BLOCKED: package identity could not be read ({result})")

    def _alive(self, handle):
        state = self.k.WaitForSingleObject(handle, 0)
        if state not in (WAIT_OBJECT_0, WAIT_TIMEOUT):
            raise Blocked(f"BLOCKED: process state could not be read ({ctypes.get_last_error()})")
        return state == WAIT_TIMEOUT

    def _end(self, member, pid):
        self.k.TerminateProcess(member.handle, 1)  # a espera é o que comprova o fim
        if self.k.WaitForSingleObject(member.handle, 10_000) != WAIT_OBJECT_0:
            raise Blocked(f"BLOCKED: process {member.exe} ({pid}) did not end")

    def _close(self, handle):
        self.k.CloseHandle(handle)

    def _discover(self):
        ended_members = set()  # listados pelo kernel como membros do job, já terminados (só nesta varredura)
        for pid in self._job_ids():
            if pid in self.known:
                continue
            opened, error = self._open(pid)
            if opened is None:
                if error == ERROR_INVALID_PARAMETER:
                    ended_members.add(pid)  # membro do job que já terminou: estava dentro
                    continue
                raise Blocked(f"BLOCKED: job member {pid} could not be opened ({error})")
            handle, created = opened
            try:
                inside = self._inside(handle)
            except BaseException:
                self._close(handle)
                raise
            if not inside:  # pid reaproveitado entre a lista e a abertura
                self._close(handle)
                continue
            self._add(pid, handle, created, "?", True)
        snapshot = self._snapshot()
        grew = True
        while grew:
            grew = False
            for pid, (parent, exe) in snapshot.items():
                if pid in self.known or parent not in self.known or pid == parent or pid in ended_members:
                    continue
                opened, error = self._open(pid)
                if opened is None:
                    reason = "ended before it could be verified" if error == ERROR_INVALID_PARAMETER else f"could not be opened ({error})"
                    raise Blocked(f"BLOCKED: descendant {exe} ({pid}) {reason}")
                handle, created = opened
                try:
                    ours = self._parent(handle) == parent and created >= self.known[parent].created
                    inside = self._inside(handle) if ours else None
                except BaseException:
                    self._close(handle)
                    raise
                if not ours:
                    self._close(handle)  # o pid do instantâneo já é de outro processo
                    continue
                self._add(pid, handle, created, exe, inside)
                grew = True

    def _add(self, pid, handle, created, exe, inside):
        member = Member(handle, created, exe, inside, False)
        self.known[pid] = member  # a partir daqui o handle é fechado por close()
        member.packaged = self._packaged(handle)
        if not inside:
            self.problems.append(f"process escaped the Job Object: {exe} ({pid})")
        elif member.packaged and pid != self.root:
            self.problems.append(f"packaged app in the tree, containment cannot be guaranteed: {exe} ({pid})")

    root = None  # pid da raiz: empacotada, ela é recusada em run() antes de rodar

    def _end_unsafe(self):
        """Encerra os vivos fora do job ou empacotados; devolve quantos."""
        count, failures = 0, []
        for pid, member in list(self.known.items()):
            try:  # uma falha não interrompe o encerramento dos demais
                if (not member.inside or (member.packaged and pid != self.root)) and self._alive(member.handle):
                    self._end(member, pid)
                    count += 1
            except Blocked as failure:
                failures.append(str(failure))
        self.ended += count
        if failures:
            raise Blocked("; ".join(failures))
        return count

    def scan(self):
        """Inclui os novos descendentes; encerra e acusa os que não podem ser garantidos."""
        self._discover()
        if self.problems:
            self.settle()
            self._report()

    def settle(self):
        """Repete descoberta e encerramento até nada novo aparecer (fugas concorrentes)."""
        for _ in range(END_ROUNDS):
            before = len(self.known)
            ended = self._end_unsafe()
            try:
                self._discover()
            except Blocked:
                self._end_unsafe()  # a descoberta falhou: encerra o que já se conhece antes de propagar
                raise
            if not ended and len(self.known) == before:
                return
        raise Blocked("BLOCKED: processes outside the job kept appearing")

    def _report(self):
        problems, self.problems = self.problems, []
        if problems:
            raise Blocked("BLOCKED: " + "; ".join(problems))

    def finish(self):
        """No fim e em abortos: encerra e comprova toda a descendência insegura, depois acusa o que for novo."""
        self.settle()
        self._report()

    def close(self):
        for member in self.known.values():
            self._close(member.handle)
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


def cleanup(original, actions):
    """Executa todas as ações; falhas viram notas do erro original ou, sem ele, um BLOCKED."""
    failures = []
    for action in actions:
        try:
            action()
        except Exception as failure:  # noqa: BLE001 — registrado, nunca ignorado
            failures.append(failure)
    if not failures:
        return
    if original is not None:
        for failure in failures:
            original.add_note(f"cleanup also failed: {failure}")
        return
    raise Blocked("BLOCKED: cleanup failed: " + "; ".join(map(str, failures))) from failures[0]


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
    original = None
    try:
        command, extra = resolve_venv([str(a) for a in args])
        environment = tree_environment(extra)
        command = resolve_root(command, environment)
        process = TreeProcess(command, cwd=cwd, job_handles=(job.handle,), environment=environment)
        process.stdin.close()
        captures = [Capture(process.stdout, profile.output_limit_bytes), Capture(process.stderr, profile.output_limit_bytes)]
        for capture in captures:
            capture.thread.start()
        if not job.holds(process):
            raise Blocked("BLOCKED: the process is not inside the Job Object")
        tree.root = process.pid
        tree.scan()
        if tree.known[process.pid].packaged:
            raise Blocked(f"BLOCKED: packaged app as root, containment cannot be guaranteed: {command[0]}")
        process.resume()  # nada roda antes de a raiz estar conferida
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
        tree.finish()  # nada pode ter escapado enquanto o job era encerrado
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
                    "descendants_seen": len(tree.known)}
        if termination:
            measures["termination"] = termination
        finished = True
        return process.returncode, captures[0].data(), captures[1].data(), measures
    except BaseException as error:
        original = error
        raise
    finally:
        actions = []
        if process is not None:
            actions.append(process.release_thread)
            if not finished:
                actions.append(lambda: confirm_end(job, "aborted"))  # comprova o fim do job
        # descendentes fora do job: encerrados e comprovados também nos abortos; depois os handles
        actions += [tree.finish, tree.close, job.close]
        cleanup(original, actions)


def describe(error):
    """O erro original seguido das falhas de limpeza anotadas nele."""
    return "\n".join([str(error), *getattr(error, "__notes__", [])])


def text(data):
    """Decodifica saída de ferramentas para exibição; nunca usado para comparar resultados."""
    return data.decode("utf-8", errors="backslashreplace")


if __name__ == "__main__":
    try:
        code, out, err, measures = run(sys.argv[1:], os.getcwd())
    except Blocked as blocked:
        print(describe(blocked))
        sys.exit(75)
    sys.stdout.buffer.write(out)
    sys.stderr.buffer.write(err)
    print(measures)
    sys.exit(code)
