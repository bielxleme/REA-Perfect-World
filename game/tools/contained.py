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

LOTE060-B (registro de falhas): quando há BLOCKED, erro, saída diferente de zero, processo da árvore
encerrado por exceção ou pico acima do limite do job (houve alocação negada: o pico inclui o pedido
recusado), o que a limpeza descartaria é gravado fora do repositório, em `REA_SUPERVISOR_LOGS` ou em
`~/REA-private/supervisor-logs`: saídas capturadas, motivo, processos e códigos de saída (antes e
depois da limpeza) e os processos que não puderam ser abertos. A pasta e o nome do usuário, o nome do
computador e os e-mails configurados no Git (lidos dos arquivos de configuração locais, sem processo nem
rede) são trocados por marcadores; o ambiente não é gravado. Registrar só observa: não muda
limites, encerramentos, BLOCKED nem o retorno, e uma falha ao gravar vira aviso em stderr.
"""
import ctypes
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
import uuid
from ctypes import wintypes
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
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
LOG_DIR_VARIABLE = "REA_SUPERVISOR_LOGS"
REPOSITORY = Path(__file__).resolve().parents[2]
CRASH_CODE = 0x80000000  # NTSTATUS e exceções (0xC0000005, 0xE0434352); saídas pequenas não contam
EVIDENCE_JOIN_SECONDS = 2.0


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
    k.GetExitCodeProcess.argtypes = (ctypes.c_void_p, ctypes.POINTER(wintypes.DWORD))
    k.QueryFullProcessImageNameW.argtypes = (ctypes.c_void_p, wintypes.DWORD, ctypes.c_wchar_p, ctypes.POINTER(wintypes.DWORD))
    return k


def exit_state(k, handle):
    """"running", o código de saída em hexadecimal ou "unknown"; só para o registro, nunca decide nada."""
    try:
        if k.WaitForSingleObject(handle, 0) != WAIT_OBJECT_0:
            return "running"
        code = wintypes.DWORD()
        return f"{code.value:#010x}" if k.GetExitCodeProcess(handle, ctypes.byref(code)) else "unknown"
    except Exception:  # noqa: BLE001 — uma leitura que falha não pode mudar o resultado
        return "unknown"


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
    name: str = ""  # nome do executável lido do processo (o da lista do job vem como "?"); só para o registro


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
                self._refused(pid, None, error)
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
                    self._refused(pid, (parent, exe), error)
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

    failures = ()  # processos que não puderam ser abertos, para o registro

    def _name(self, handle):
        try:
            size = wintypes.DWORD(520)
            buffer = ctypes.create_unicode_buffer(520)
            return os.path.basename(buffer.value) if self.k.QueryFullProcessImageNameW(handle, 0, buffer, ctypes.byref(size)) else ""
        except Exception:  # noqa: BLE001 — só o registro usa o nome
            return ""

    def _refused(self, pid, seen, error):
        """Anota o que se sabe de um processo que não pôde ser aberto; o BLOCKED segue igual."""
        if any(entry["pid"] == pid for entry in self.failures):
            return
        entry = {"pid": pid, "error": error}
        try:
            parent, exe = seen if seen else self._snapshot().get(pid, (None, ""))
            member = self.known.get(parent)
            entry.update(exe=exe, parent=parent, parent_exe=(member.name or member.exe) if member else "",
                         parent_state=exit_state(self.k, member.handle) if member else "unknown")
        except Exception as failure:  # noqa: BLE001
            entry["detail"] = repr(failure)
        self.failures = (*self.failures, entry)

    def _add(self, pid, handle, created, exe, inside):
        member = Member(handle, created, exe, inside, False, self._name(handle))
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


def git_config_files(cwd):
    """Configurações de Git que podem valer aqui: sistema, usuário e as do repositório de `cwd` e do REA."""
    home = Path.home()
    system = os.environ.get("GIT_CONFIG_SYSTEM")
    files = [Path(system)] if system else [Path(os.environ.get("ProgramData", r"C:\ProgramData")) / "Git" / "config"]
    git = None if system else shutil.which("git")
    if git:
        files += [folder / "etc" / "gitconfig" for folder in list(Path(git).resolve().parents)[1:3]]
    chosen = os.environ.get("GIT_CONFIG_GLOBAL")
    files += [Path(chosen)] if chosen else [home / ".gitconfig",
                                            Path(os.environ.get("XDG_CONFIG_HOME") or home / ".config") / "git" / "config"]
    for start in (Path(cwd).resolve(), REPOSITORY):
        marker = next((folder / ".git" for folder in (start, *start.parents) if (folder / ".git").exists()), None)
        if marker is None:
            continue
        try:
            if marker.is_file():  # worktree ou submódulo: "gitdir: <pasta>"
                marker = (marker.parent / marker.read_text(encoding="utf-8").partition(":")[2].strip()).resolve()
            common = marker / "commondir"
            shared = (marker / common.read_text(encoding="utf-8").strip()).resolve() if common.is_file() else marker
        except OSError:
            shared = marker
        files += [shared / "config", marker / "config.worktree"]
    return files


def git_emails(cwd):
    """(e-mails configurados no Git, quantos arquivos não puderam ser lidos). Não chama o Git nem usa rede."""
    found = {os.environ.get(key, "") for key in ("GIT_AUTHOR_EMAIL", "GIT_COMMITTER_EMAIL", "EMAIL")}
    pending, seen, unreadable = git_config_files(cwd), set(), 0
    while pending and len(seen) < 64:
        path = pending.pop(0)
        if str(path).startswith(("\\\\", "//")) or path in seen:  # caminho de rede não é consultado
            continue
        seen.add(path)
        try:
            lines = path.read_text(encoding="utf-8-sig", errors="replace").splitlines()
        except (FileNotFoundError, NotADirectoryError):
            continue
        except OSError:
            unreadable += 1
            continue
        section = ""
        for line in lines:
            header = re.match(r"\s*\[([^\]]*)\](.*)", line)
            if header:
                section, line = header.group(1).lower(), header.group(2)
            setting = re.match(r"\s*(email|path)\s*=\s*(.*)", line, re.IGNORECASE)
            if not setting:
                continue
            key, value = setting.group(1).lower(), setting.group(2).strip()
            value = value[1:].split('"')[0] if value.startswith('"') else re.split(r"[#;]", value)[0].strip()
            if key == "email":
                found.add(value)
            elif section.startswith("include"):  # condicionais também: trocar a mais não expõe nada
                pending.append(path.parent / os.path.expanduser(value.replace("\\\\", "\\")))
    return tuple(sorted((v for v in found if "@" in v), key=len, reverse=True)), unreadable


def private(data, emails=()):
    """Troca e-mails do Git, pasta do usuário, nome dele e o do computador por marcadores (str ou bytes)."""
    home = str(Path.home())
    swaps = [(email, "%GIT_EMAIL%") for email in emails]  # antes dos nomes, que podem fazer parte do e-mail
    swaps += [(form, "%USERPROFILE%") for form in (home.replace("\\", "\\\\"), home, home.replace("\\", "/"))]
    swaps += [(os.environ.get(key, ""), f"%{key}%") for key in ("USERNAME", "COMPUTERNAME")]
    for found, marker in swaps:
        if len(found) < 3:
            continue
        if isinstance(data, bytes):
            for encoded in {found.encode("utf-8"), found.encode("mbcs", "replace")}:
                data = re.sub(rb"(?<![0-9A-Za-z_])" + re.escape(encoded) + rb"(?![0-9A-Za-z_])",
                              lambda _, mark=marker: mark.encode(), data, flags=re.IGNORECASE)
        else:
            data = re.sub(r"(?<![0-9A-Za-z_])" + re.escape(found) + r"(?![0-9A-Za-z_])",
                          lambda _, mark=marker: mark, data, flags=re.IGNORECASE)
    return data


def log_directory():
    configured = os.environ.get(LOG_DIR_VARIABLE)
    return Path(configured) if configured else Path.home() / "REA-private" / "supervisor-logs"


class Evidence:
    """Guarda o que a limpeza descartaria. Só observa: nenhuma falha daqui muda o resultado da execução."""

    def __init__(self, args, cwd, profile):
        self.args, self.cwd, self.profile = [str(a) for a in args], cwd, profile
        self.job = self.tree = self.process = None
        self.captures = []
        self.free = None
        self.started = time.monotonic()
        self.data = {"processes": {}, "open_failures": []}

    def _members(self, column):
        for pid, member in list(self.tree.known.items()):
            entry = self.data["processes"].setdefault(pid, {"pid": pid, "exe": member.name or member.exe,
                                                            "inside_job": member.inside, "packaged": member.packaged})
            entry[column] = exit_state(self.tree.k, member.handle)

    def moment(self):
        """No instante da falha, antes da limpeza: distingue quem já tinha saído de quem o supervisor encerrou."""
        try:
            if self.tree is not None:
                self._members("at_failure")
        except Exception as failure:  # noqa: BLE001
            self.data["moment_error"] = repr(failure)

    def collect(self):
        """Depois da limpeza do job e antes de fechar handles e job."""
        try:
            for capture in self.captures:
                capture.thread.join(EVIDENCE_JOIN_SECONDS)
            if self.tree is not None:
                self._members("final")
                self.data["open_failures"] = list(self.tree.failures)
            if self.job is not None:
                peak = peak_job_mb(self.job)
                cpu, count = job_accounting(self.job)
                self.data.update(peak_job_mib=round(peak, 1), memory_denied=peak > self.profile.job_memory_mb,
                                 cpu_seconds=round(cpu, 2), job_processes=count)
            if self.process is not None:
                code = self.process.poll()
                self.data["root_exit"] = None if code is None else f"{code & 0xFFFFFFFF:#010x}"
            self.data["supervisor_peak_mib"] = round(supervisor_peak_mb(), 1)
        except Exception as failure:  # noqa: BLE001 — o registro nunca interrompe a limpeza
            self.data["collect_error"] = repr(failure)

    def triggers(self, outcome):
        found = [] if outcome == "COMPLETED" else [outcome]
        if outcome == "COMPLETED" and self.data.get("root_exit") not in (None, "0x00000000"):
            found.append("EXIT")
        for entry in self.data["processes"].values():
            final = entry.get("final", "")
            if final.startswith("0x") and int(final, 16) >= CRASH_CODE:
                found.append("PROCESS_CRASH")
                break
        if self.data.get("memory_denied"):
            found.append("MEMORY_DENIED")
        return found

    def save(self, outcome, reason=""):
        """Grava o registro, se houver o que registrar. Devolve a pasta ou None."""
        emails = ()
        try:
            triggers = self.triggers(outcome)
            if not triggers:
                return None
            emails, unreadable = git_emails(self.cwd)  # se a leitura falhar de todo, nada é gravado
            folder =log_directory().resolve() / f"{datetime.now(timezone.utc):%Y%m%d-%H%M%S}-{os.getpid()}-{uuid.uuid4().hex[:6]}"
            if folder == REPOSITORY or REPOSITORY in folder.parents:
                raise OSError("the log directory must stay outside the repository")
            folder.mkdir(parents=True)
            output = {}
            for name, capture in zip(("stdout", "stderr"), self.captures):
                data = capture.data()
                (folder / f"{name}.log").write_bytes(private(data, emails))
                output[name] = {"bytes": len(data), "truncated": capture.overflow}
            free = self.free or (None, None)
            record = {
                "schema": "rea.supervisor-evidence/1", "at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "outcome": outcome, "triggers": triggers, "reason": private(reason, emails),
                "command": [private(a, emails) for a in self.args], "profile": asdict(self.profile),
                "git_config_unreadable": unreadable,
                "elapsed_seconds": round(time.monotonic() - self.started, 1),
                "free_mib_start": free[0], "free_mib_lowest": free[1], "output": output,
                **{key: value for key, value in self.data.items() if key != "processes"},
                "processes": list(self.data["processes"].values()),
                "peak_note": "peak_job_mib inclui pedidos de memória negados; acima do limite, não é consumo",
            }
            (folder / "record.json").write_text(private(json.dumps(record, indent=2, ensure_ascii=False, default=repr), emails),
                                                encoding="utf-8")
            if unreadable:
                print(f"supervisor: {unreadable} arquivo(s) de configuração do Git ilegível(is); um e-mail pode não ter sido trocado",
                      file=sys.stderr)
            print(f"supervisor: registro da falha em {private(str(folder), emails)}", file=sys.stderr, flush=True)
            return folder
        except Exception as failure:  # noqa: BLE001 — registrar nunca troca o erro nem o retorno
            try:
                print(f"supervisor: o registro da falha não foi gravado ({type(failure).__name__}: {private(str(failure), emails)})", file=sys.stderr)
            except Exception:  # noqa: BLE001
                pass
            return None


def run(args, cwd, profile=ECONOMIC):
    """Devolve (código, stdout, stderr, medidas), saídas em bytes. Bloqueia abaixo dos pisos e limites."""
    evidence = Evidence(args, cwd, profile)
    try:
        result = _run(args, cwd, profile, evidence)
    except Exception as error:
        evidence.save("BLOCKED" if isinstance(error, Blocked) else "ERROR", describe(error))
        raise
    evidence.save("COMPLETED")
    return result


def _run(args, cwd, profile, evidence):
    free = free_mb()
    if free < profile.start_free_mb:
        name = "Economic" if profile == ECONOMIC else "selected"
        raise Blocked(f"BLOCKED: {free:.0f} MiB free, the {name} profile needs {profile.start_free_mb} MiB to start")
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
    evidence.job, evidence.tree = job, tree
    try:
        command, extra = resolve_venv([str(a) for a in args])
        environment = tree_environment(extra)
        command = resolve_root(command, environment)
        process = TreeProcess(command, cwd=cwd, job_handles=(job.handle,), environment=environment)
        process.stdin.close()
        captures = [Capture(process.stdout, profile.output_limit_bytes), Capture(process.stderr, profile.output_limit_bytes)]
        evidence.process, evidence.captures = process, captures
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
        evidence.moment()
        raise
    finally:
        evidence.free = (round(free), round(lowest))
        actions = []
        if process is not None:
            actions.append(process.release_thread)
            if not finished:
                actions.append(lambda: confirm_end(job, "aborted"))  # comprova o fim do job
        # descendentes fora do job: encerrados e comprovados também nos abortos; depois os handles
        actions += [tree.finish, evidence.collect, tree.close, job.close]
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
