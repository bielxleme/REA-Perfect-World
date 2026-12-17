from __future__ import annotations

import argparse
import ctypes
import json
import os
import re
import sqlite3
import subprocess
import sys
import tempfile
import threading
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass, field
from pathlib import Path, PureWindowsPath
from typing import Any

from toolkit.batch.contained_process import ContainedProcess
from toolkit.core.foundation import Config, PROFILES, ResourceProfile, TRANSITIONS, canonical, file_hash, sha256, verify_file_hash


PROCESSOR_VERSION = "0.3.0"
WORKER_STARTUP_SECONDS = 60.0
TERMINATION_SECONDS = 5.0


class BatchError(RuntimeError):
    pass


class PathSafetyError(BatchError):
    pass


class ResourceEnforcementUnavailable(BatchError):
    pass


class ContainmentFailure(ResourceEnforcementUnavailable):
    """The end of the processes in a job could not be proven."""


class StopRequired(BatchError):
    pass


class ClosingConnection(sqlite3.Connection):
    """sqlite3 closes transactions by default but not the Windows file handle."""
    def __exit__(self, *arguments: object) -> bool | None:
        try:
            return super().__exit__(*arguments)
        finally:
            self.close()


_QUOTED_PATH = re.compile(r"""(['"])(?:(?!\1)[^\r\n])*?[\\/](?:(?!\1)[^\r\n])*\1""")
# Unquoted paths may contain spaces, so redaction runs to the end of the line.
_BARE_PATH = re.compile(r"(?:\b[A-Za-z]:[\\/]|\\\\|(?<![\w.<])/(?=[\w.-]+/))[^\r\n]*")
_SECRET = re.compile(r"""(?i)\b(password|passwd|secret|token|api[_-]?key|authorization)\b(['"]?\s*[=:]\s*)(?:(?:bearer|basic)\s+)?(?:'[^']*'|"[^"]*"|[^\s,;}]+)""")
_BEARER = re.compile(r"(?i)\bbearer\s+[\w.~+/=-]+")
# A later, weaker request must not replace a stronger one that was already accepted.
_CONTROL_RANK = {"pause": 1, "stop": 2, "cancel": 3}
_EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
_FRAME = re.compile(r'File "([^"\r\n]+)", line (\d+), in (\S+)')
_EXCEPTION_LINE = re.compile(r"^(?:[\w.]+\.)?[A-Za-z_]\w*(?:Error|Exception|Interrupt|Exit)(?::|$)")


def sanitize_diagnostic(text: str, limit: int = 600) -> str:
    """Remove host paths, user names and obvious secrets before a diagnostic is persisted."""
    value = _QUOTED_PATH.sub("<path>", str(text)[-4000:])
    value = _BARE_PATH.sub("<path>", value)
    value = _SECRET.sub(r"\1\2<redacted>", value)
    value = _BEARER.sub("Bearer <redacted>", value)
    value = _EMAIL.sub("<email>", value)
    user = Path.home().name
    if len(user) >= 3:
        value = re.sub(re.escape(user), "<user>", value, flags=re.IGNORECASE)
    return " ".join(value.split())[:limit]


def failure_diagnostic(returncode: int, stdout: str, stderr: str) -> str:
    """Keep the original cause (the end of a traceback, not its start) plus the innermost frames."""
    cause = ""
    try:
        cause = str(json.loads(stdout)["error"])
    except (ValueError, KeyError, TypeError):
        pass
    if not cause:
        lines = [line.strip() for line in (stderr or stdout or "").splitlines() if line.strip()]
        start = next((index for index in range(len(lines) - 1, -1, -1) if _EXCEPTION_LINE.match(lines[index])), len(lines) - 1)
        cause = "\n".join(lines[start:]) if lines else "worker produced no diagnostic output"
    frames = [sanitize_diagnostic(f"{PureWindowsPath(name).name}:{line} {function}", 120) for name, line, function in _FRAME.findall(stderr or "")]
    trace = " at " + " > ".join(frames[-4:]) if frames else ""
    return f"exit={returncode} cause={sanitize_diagnostic(cause)}{trace}"[:1000]


@dataclass(frozen=True)
class BatchTask:
    task_id: str
    module_id: str = "synthetic.processor"
    module_version: str = "0.1.0"
    source_hash: str = ""
    configuration_hash: str = ""
    contract_version: str = "0.1"
    schema_version: str = "0.1"
    dependencies: tuple[str, ...] = ()
    priority: int = 0
    write_key: str = "default"
    operation: str = "identity"
    payload: dict[str, Any] = field(default_factory=dict)

    def validate(self) -> None:
        if not self.task_id or any(part in self.task_id for part in ("/", "\\", "..")):
            raise ValueError("task_id must be a simple identifier")
        if len(set(self.dependencies)) != len(self.dependencies):
            raise ValueError("duplicate task dependencies")
        if self.task_id in self.dependencies:
            raise ValueError("circular self-dependency")
        for digest in (self.source_hash, self.configuration_hash):
            if digest and (len(digest) != 64 or any(char not in "0123456789abcdefABCDEF" for char in digest)):
                raise ValueError("task hashes must be SHA-256 hexadecimal strings")
        if not self.contract_version.startswith("0.") or not self.schema_version.startswith("0."):
            raise ValueError("TK-01 accepts 0.x contracts and schemas")

    def base_cache_key(self) -> str:
        self.validate()
        return sha256({"module_id": self.module_id, "module_version": self.module_version, "source_hash": self.source_hash, "configuration_hash": self.configuration_hash, "contract_version": self.contract_version, "schema_version": self.schema_version, "operation": self.operation, "payload": self.payload})


class SafeWorkspace:
    """Conservative path checks. Any observed link/reparse point blocks the operation."""

    def __init__(self, config: Config) -> None:
        self.config = config
        self.root = config.workspace_root.resolve(strict=False)
        if not self.root.is_absolute():
            raise PathSafetyError("workspace root must be absolute")

    @staticmethod
    def _reparse(path: Path) -> bool:
        try:
            stat = path.lstat()
        except FileNotFoundError:
            return False
        if path.is_symlink():
            return True
        return bool(getattr(stat, "st_file_attributes", 0) & 0x0400)

    @staticmethod
    def _comparison_path(path: Path) -> Path:
        """Normalize Windows extended-length notation before containment comparisons."""
        text = os.path.normcase(os.path.normpath(str(path)))
        if text.startswith("\\\\?\\"):
            text = text[4:]
        return Path(text)

    def _check_chain(self, path: Path, allow_leaf_missing: bool = True) -> Path:
        raw = Path(path)
        if not raw.is_absolute(): raw = self.root / raw
        raw = raw.absolute()
        # pathlib may return an extended-length (\\?\\) path from a worker
        # thread while the configured root uses its ordinary spelling.  Compare
        # normalized spellings before containment, while retaining the actual
        # path for every filesystem operation below.
        raw_compare = self._comparison_path(raw)
        root_compare = self._comparison_path(self.root)
        try:
            raw_relative = raw_compare.relative_to(root_compare)
        except ValueError as error:
            raise PathSafetyError("path escapes private workspace") from error
        raw_cursor = root_compare
        if self._reparse(raw_cursor):
            raise PathSafetyError("workspace root is a link or reparse point")
        for part in raw_relative.parts:
            raw_cursor = raw_cursor / part
            if self._reparse(raw_cursor):
                raise PathSafetyError("link or reparse point in raw workspace path")
        candidate = raw.resolve(strict=False)
        candidate_compare = self._comparison_path(candidate)
        try:
            candidate_compare.relative_to(root_compare)
        except ValueError as error:
            raise PathSafetyError("path escapes private workspace") from error
        relative = candidate_compare.relative_to(root_compare)
        cursor = root_compare
        if self._reparse(cursor):
            raise PathSafetyError("workspace root is a link or reparse point")
        for index, part in enumerate(relative.parts):
            cursor = cursor / part
            if self._reparse(cursor):
                raise PathSafetyError("link or reparse point in workspace path")
            if not cursor.exists() and index < len(relative.parts) - 1 and not allow_leaf_missing:
                raise PathSafetyError("missing parent in workspace path")
        for protected in self.config.original_source_roots + self.config.private_record_roots:
            try:
                candidate_compare.relative_to(self._comparison_path(protected.resolve(strict=False)))
                raise PathSafetyError("workspace path overlaps a protected root")
            except ValueError:
                pass
        return candidate

    def area(self, area: str) -> Path:
        path = self.config.output(area)
        self._check_chain(path)
        path.mkdir(parents=True, exist_ok=True)
        return self._check_chain(path)

    def child(self, area: str, relative_name: str) -> Path:
        name = Path(relative_name)
        if name.is_absolute() or ".." in name.parts:
            raise PathSafetyError("relative output name required")
        return self._check_chain(self.area(area) / name)

    def atomic_json(self, area: str, relative_name: str, value: Any) -> Path:
        destination = self.child(area, relative_name)
        destination.parent.mkdir(parents=True, exist_ok=True)
        self._check_chain(destination.parent)
        temporary = destination.with_name(f".{destination.name}.{uuid.uuid4().hex}.tmp")
        with temporary.open("wb") as stream:
            stream.write(canonical(value)); stream.flush(); os.fsync(stream.fileno())
        self._check_chain(destination.parent)
        os.replace(temporary, destination)
        return self._check_chain(destination)

    def execution_lock_path(self) -> Path:
        return self.child("checkpoints", ".batch-processor.execution.lock")


class CoordinatorGuard:
    """Kernel lock held while a coordinator runs and released by the OS if that process dies.

    It tells a live coordinator from an interrupted one; the file itself is never removed.
    """
    def __init__(self, workspace: SafeWorkspace) -> None:
        self.path = workspace.child("checkpoints", ".batch-processor.coordinator.guard")
        self.handle: int | None = None

    @staticmethod
    def _lock(handle: int, acquire: bool) -> None:
        if os.name == "nt":
            import msvcrt
            msvcrt.locking(handle, msvcrt.LK_NBLCK if acquire else msvcrt.LK_UNLCK, 1)
        else:
            import fcntl
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB if acquire else fcntl.LOCK_UN)

    def acquire(self, wait_seconds: float = 0.0) -> bool:
        handle = os.open(self.path, os.O_CREAT | os.O_RDWR)
        deadline = time.monotonic() + wait_seconds
        while True:
            try:
                self._lock(handle, True)
            except OSError:
                if time.monotonic() >= deadline:
                    os.close(handle)
                    return False
                time.sleep(0.02)
            else:
                self.handle = handle
                return True

    def release(self) -> None:
        if self.handle is None:
            return
        try:
            self._lock(self.handle, False)
        finally:
            os.close(self.handle); self.handle = None


class WorkspaceExecutionLock:
    """Exclusive per-workspace run lock; stale locks require deliberate operator recovery."""
    def __init__(self, workspace: SafeWorkspace) -> None:
        self.path = workspace.execution_lock_path()
        self.handle: int | None = None
        self.guard = CoordinatorGuard(workspace)

    def __enter__(self) -> "WorkspaceExecutionLock":
        try:
            self.handle = os.open(self.path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        except FileExistsError as error:
            raise BatchError("another Batch Processor execution holds this workspace lock") from error
        # A concurrently opening instance may hold the guard for the instant its recovery takes.
        if not self.guard.acquire(wait_seconds=10.0):
            self._remove()
            raise BatchError("another coordinator is active in this workspace")
        payload = canonical({"pid": os.getpid(), "purpose": "batch-execution"})
        os.write(self.handle, payload); os.fsync(self.handle)
        return self

    def __exit__(self, *arguments: object) -> None:
        self._remove()
        self.guard.release()

    def _remove(self) -> None:
        if self.handle is not None:
            os.close(self.handle); self.handle = None
        try:
            self.path.unlink(missing_ok=True)
        except OSError:
            pass


class WindowsJob:
    """Native aggregate CPU and job-memory limits for a worker and its children."""

    JOB_OBJECT_LIMIT_JOB_MEMORY = 0x00000200
    JOB_OBJECT_LIMIT_ACTIVE_PROCESS = 0x00000008
    JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE = 0x00002000
    JOB_OBJECT_LIMIT_SILENT_BREAKAWAY_OK = 0x00001000
    JOB_OBJECT_CPU_RATE_CONTROL_ENABLE = 0x1
    JOB_OBJECT_CPU_RATE_CONTROL_HARD_CAP = 0x4
    JOB_OBJECT_EXTENDED_LIMIT_INFORMATION = 9
    JOB_OBJECT_CPU_RATE_CONTROL_INFORMATION = 15
    JOB_OBJECT_BASIC_PROCESS_ID_LIST = 3

    def __init__(self, cpu_percent: int | None, memory_mb: int, max_processes: int | None = None, *, kill_on_close: bool = True, silent_breakaway: bool = False) -> None:
        """``cpu_percent`` None means no rate of its own: a nested job's rate would be a share of its parent's."""
        if os.name != "nt":
            raise ResourceEnforcementUnavailable("Windows Job Objects are unavailable on this platform")
        self.kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        self.kernel32.CreateJobObjectW.argtypes = (ctypes.c_void_p, ctypes.c_wchar_p)
        self.kernel32.CreateJobObjectW.restype = ctypes.c_void_p
        self.kernel32.SetInformationJobObject.argtypes = (ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p, ctypes.c_ulong)
        self.kernel32.SetInformationJobObject.restype = ctypes.c_bool
        self.kernel32.AssignProcessToJobObject.argtypes = (ctypes.c_void_p, ctypes.c_void_p)
        self.kernel32.AssignProcessToJobObject.restype = ctypes.c_bool
        self.kernel32.CloseHandle.argtypes = (ctypes.c_void_p,)
        self.kernel32.CloseHandle.restype = ctypes.c_bool
        self.kernel32.TerminateJobObject.argtypes = (ctypes.c_void_p, ctypes.c_uint)
        self.kernel32.TerminateJobObject.restype = ctypes.c_bool
        self.kernel32.OpenProcess.argtypes = (ctypes.c_ulong, ctypes.c_int, ctypes.c_ulong)
        self.kernel32.OpenProcess.restype = ctypes.c_void_p
        self.kernel32.TerminateProcess.argtypes = (ctypes.c_void_p, ctypes.c_uint)
        self.kernel32.TerminateProcess.restype = ctypes.c_bool
        self.kernel32.WaitForSingleObject.argtypes = (ctypes.c_void_p, ctypes.c_ulong)
        self.kernel32.WaitForSingleObject.restype = ctypes.c_ulong
        self.kernel32.GetCurrentProcess.restype = ctypes.c_void_p
        self.kernel32.IsProcessInJob.argtypes = (ctypes.c_void_p, ctypes.c_void_p, ctypes.POINTER(ctypes.c_int))
        self.kernel32.IsProcessInJob.restype = ctypes.c_bool
        self.handle = self.kernel32.CreateJobObjectW(None, None)
        if not self.handle:
            raise ResourceEnforcementUnavailable(f"CreateJobObjectW failed: {ctypes.get_last_error()}")
        self._extra_flags = 0
        if kill_on_close: self._extra_flags |= self.JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
        if silent_breakaway: self._extra_flags |= self.JOB_OBJECT_LIMIT_SILENT_BREAKAWAY_OK
        try:
            self.set_limits(cpu_percent, memory_mb, max_processes)
        except ResourceEnforcementUnavailable:
            self.close()
            raise

    def set_limits(self, cpu_percent: int | None, memory_mb: int, max_processes: int | None) -> None:
        flags = self.JOB_OBJECT_LIMIT_JOB_MEMORY | self._extra_flags
        if max_processes is not None: flags |= self.JOB_OBJECT_LIMIT_ACTIVE_PROCESS
        cpu_flags = 0 if cpu_percent is None else self.JOB_OBJECT_CPU_RATE_CONTROL_ENABLE | self.JOB_OBJECT_CPU_RATE_CONTROL_HARD_CAP
        # What the kernel must report back: flags, process limit, job memory, CPU flags and rate.
        self._requested = (flags, max_processes or 0, memory_mb * 1024 * 1024, cpu_flags, (cpu_percent or 0) * 100)
        self._configure()

    def assign_current(self) -> None:
        if not self.kernel32.AssignProcessToJobObject(self._open_handle(), self.kernel32.GetCurrentProcess()):
            raise ResourceEnforcementUnavailable(f"AssignProcessToJobObject(coordinator) failed: {ctypes.get_last_error()}")

    def verify_current(self) -> None:
        """Prove that this process is inside the job and that the job still has the requested limits."""
        if not self._contains(self.kernel32.GetCurrentProcess()) or os.getpid() not in self.process_ids():
            raise ResourceEnforcementUnavailable("coordinator is not inside its Job Object")
        if self._applied_limits() != self._requested:
            raise ResourceEnforcementUnavailable("coordinator Job Object limits differ from the requested ones")

    def _open_handle(self) -> int:
        # A null job handle means "the caller's own job" to several of these calls, so never pass one.
        if not getattr(self, "handle", None):
            raise ResourceEnforcementUnavailable("Job Object is already closed")
        return self.handle

    def _configure(self) -> None:
        class LARGE_INTEGER(ctypes.Structure):
            _fields_ = [("QuadPart", ctypes.c_longlong)]
        class IO_COUNTERS(ctypes.Structure):
            _fields_ = [(name, ctypes.c_ulonglong) for name in ("ReadOperationCount", "WriteOperationCount", "OtherOperationCount", "ReadTransferCount", "WriteTransferCount", "OtherTransferCount")]
        class BASIC(ctypes.Structure):
            _fields_ = [("PerProcessUserTimeLimit", LARGE_INTEGER), ("PerJobUserTimeLimit", LARGE_INTEGER), ("LimitFlags", ctypes.c_ulong), ("MinimumWorkingSetSize", ctypes.c_size_t), ("MaximumWorkingSetSize", ctypes.c_size_t), ("ActiveProcessLimit", ctypes.c_ulong), ("Affinity", ctypes.c_size_t), ("PriorityClass", ctypes.c_ulong), ("SchedulingClass", ctypes.c_ulong)]
        class EXTENDED(ctypes.Structure):
            _fields_ = [("BasicLimitInformation", BASIC), ("IoInfo", IO_COUNTERS), ("ProcessMemoryLimit", ctypes.c_size_t), ("JobMemoryLimit", ctypes.c_size_t), ("PeakProcessMemoryUsed", ctypes.c_size_t), ("PeakJobMemoryUsed", ctypes.c_size_t)]
        class CPU(ctypes.Structure):
            _fields_ = [("ControlFlags", ctypes.c_ulong), ("CpuRate", ctypes.c_ulong)]
        self._extended_type, self._cpu_type = EXTENDED, CPU
        flags, processes, memory, cpu_flags, cpu_rate = self._requested
        extended = EXTENDED()
        extended.BasicLimitInformation.LimitFlags = flags
        extended.BasicLimitInformation.ActiveProcessLimit = processes
        extended.JobMemoryLimit = memory
        if not self.kernel32.SetInformationJobObject(self.handle, self.JOB_OBJECT_EXTENDED_LIMIT_INFORMATION, ctypes.byref(extended), ctypes.sizeof(extended)):
            raise ResourceEnforcementUnavailable(f"SetInformationJobObject(memory) failed: {ctypes.get_last_error()}")
        cpu = CPU(cpu_flags, cpu_rate)
        if cpu_flags and not self.kernel32.SetInformationJobObject(self.handle, self.JOB_OBJECT_CPU_RATE_CONTROL_INFORMATION, ctypes.byref(cpu), ctypes.sizeof(cpu)):
            raise ResourceEnforcementUnavailable(f"SetInformationJobObject(cpu) failed: {ctypes.get_last_error()}")
        # Read the limits back: a job is used only when the kernel reports exactly what was asked.
        if self._applied_limits() != self._requested:
            raise ResourceEnforcementUnavailable("Job Object limits differ from the requested ones")

    def _applied_limits(self) -> tuple[int, int, int, int, int]:
        applied, applied_cpu = self._extended_type(), self._cpu_type()
        self._query(self.JOB_OBJECT_EXTENDED_LIMIT_INFORMATION, applied)
        self._query(self.JOB_OBJECT_CPU_RATE_CONTROL_INFORMATION, applied_cpu)
        basic = applied.BasicLimitInformation
        return (basic.LimitFlags, basic.ActiveProcessLimit, applied.JobMemoryLimit, applied_cpu.ControlFlags, applied_cpu.CpuRate)

    def _query(self, kind: int, structure: ctypes.Structure) -> None:
        self.kernel32.QueryInformationJobObject.argtypes = (ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p, ctypes.c_ulong, ctypes.c_void_p)
        self.kernel32.QueryInformationJobObject.restype = ctypes.c_bool
        if not self.kernel32.QueryInformationJobObject(self._open_handle(), kind, ctypes.byref(structure), ctypes.sizeof(structure), None):
            raise ResourceEnforcementUnavailable(f"QueryInformationJobObject({kind}) failed: {ctypes.get_last_error()}")

    def process_ids(self) -> set[int]:
        """Processes the kernel currently counts in this job, including those of nested jobs."""
        class ID_LIST(ctypes.Structure):
            _fields_ = [("Assigned", ctypes.c_ulong), ("Listed", ctypes.c_ulong), ("Ids", ctypes.c_size_t * 64)]
        listed = ID_LIST()
        self._query(self.JOB_OBJECT_BASIC_PROCESS_ID_LIST, listed)
        return set(listed.Ids[:listed.Listed])

    def _contains(self, process_handle: int) -> bool:
        inside = ctypes.c_int()
        return bool(self.kernel32.IsProcessInJob(process_handle, self._open_handle(), ctypes.byref(inside))) and bool(inside.value)

    def holds(self, process: subprocess.Popen[str]) -> bool:
        handle = getattr(process, "_handle", None)
        return bool(handle) and self._contains(int(handle))

    def _terminate_job(self) -> bool:
        return bool(self.kernel32.TerminateJobObject(self._open_handle(), 1))

    def _terminate_member(self, process_handle: int) -> None:
        self.kernel32.TerminateProcess(process_handle, 1)  # the wait that follows is what proves the end

    def _open_members(self) -> list[int]:
        """Handles of the processes now in the job; holding them keeps their ids from being reused."""
        handles = []
        for process_id in self.process_ids():
            handle = self.kernel32.OpenProcess(0x00100000 | 0x0001 | 0x1000, False, process_id)
            if not handle:
                continue
            if self._contains(handle):
                handles.append(handle)
            else:
                self.kernel32.CloseHandle(handle)
        return handles

    def _ended_within(self, handles: list[int], seconds: float) -> bool:
        deadline = time.monotonic() + seconds
        while True:
            if all(self.kernel32.WaitForSingleObject(handle, 0) == 0 for handle in handles) and not self.process_ids():
                return True
            if time.monotonic() >= deadline:
                return False
            time.sleep(0.02)

    def terminate_and_confirm(self, timeout: float = TERMINATION_SECONDS) -> str | None:
        """End every process of this job and prove it.

        Returns None, or what went wrong when they ended only through the per-process fallback.
        Raises ContainmentFailure when their end cannot be proven.
        """
        handles: list[int] = []
        try:
            if os.getpid() in self.process_ids():
                raise ContainmentFailure("refusing to terminate the job that holds the coordinator")
            handles = self._open_members()
            problem = None if self._terminate_job() else f"TerminateJobObject failed: {ctypes.get_last_error()}"
            if problem is None and self._ended_within(handles, timeout):
                return None
            problem = problem or "processes survived TerminateJobObject"
            handles += self._open_members()
            for handle in handles:
                self._terminate_member(handle)
            if not self._ended_within(handles, timeout):
                raise ContainmentFailure(f"{problem}; processes still running")
            return problem
        except ContainmentFailure:
            raise
        except (ResourceEnforcementUnavailable, OSError) as error:
            raise ContainmentFailure(f"termination could not be verified: {error}") from error
        finally:
            for handle in handles:
                self.kernel32.CloseHandle(handle)

    def assign(self, process: subprocess.Popen[str]) -> None:
        process_handle = getattr(process, "_handle", None)
        if not process_handle or not self.kernel32.AssignProcessToJobObject(self._open_handle(), ctypes.c_void_p(int(process_handle))):
            raise ResourceEnforcementUnavailable(f"AssignProcessToJobObject failed: {ctypes.get_last_error()}")

    def close(self) -> None:
        if getattr(self, "handle", None):
            self.kernel32.CloseHandle(self.handle); self.handle = None


def worker_executable() -> str:
    """The base interpreter, never a venv launcher.

    A launcher runs the real interpreter as its child, and with the Microsoft Store runtime that
    child leaves the Job Object even when the launcher was assigned before running.  Workers use
    only the standard library, so they do not need the venv.
    """
    return getattr(sys, "_base_executable", None) or sys.executable


_COORDINATOR_JOB: WindowsJob | None = None
_COORDINATOR_LOCK = threading.Lock()


def contain_coordinator(profile: ResourceProfile = PROFILES["economic"]) -> WindowsJob:
    """Prove this process runs inside its own job holding the whole execution's ceiling.

    Every wave job is nested inside this one, so CPU and memory of coordinator and workers
    together stay within the profile (never set below the Economic one, which would starve the
    coordinator itself).  The limits stay on this process for as long as it lives, whatever
    started it, venv launcher included.  Its subprocesses break away silently, so unrelated
    ones are neither limited nor ended with it.
    """
    global _COORDINATOR_JOB
    floor = PROFILES["economic"]
    cpu = max(profile.cpu_percent, floor.cpu_percent)
    memory = max(profile.worker_memory_mb, floor.worker_memory_mb)
    with _COORDINATOR_LOCK:
        if _COORDINATOR_JOB is None:
            job = WindowsJob(cpu, memory, kill_on_close=False, silent_breakaway=True)
            try:
                job.assign_current()
            except ResourceEnforcementUnavailable:
                job.close()
                raise
            _COORDINATOR_JOB = job
        _COORDINATOR_JOB.set_limits(cpu, memory, None)
        _COORDINATOR_JOB.verify_current()
        return _COORDINATOR_JOB


def available_memory_mb() -> float:
    """Physical memory the host still has free; only Windows is supported, like the job limits."""
    class STATUS(ctypes.Structure):
        _fields_ = [("Length", ctypes.c_ulong), ("Load", ctypes.c_ulong)] + [(name, ctypes.c_ulonglong) for name in ("Total", "Available", "TotalPage", "AvailablePage", "TotalVirtual", "AvailableVirtual", "AvailableExtended")]
    try:
        status = STATUS(); status.Length = ctypes.sizeof(status)
        if not ctypes.WinDLL("kernel32", use_last_error=True).GlobalMemoryStatusEx(ctypes.byref(status)):
            raise OSError(f"GlobalMemoryStatusEx failed: {ctypes.get_last_error()}")
    except (OSError, AttributeError, ctypes.ArgumentError) as error:
        raise ResourceEnforcementUnavailable(f"free memory could not be read: {error}") from error
    return status.Available / (1024 * 1024)


def implementation_identity(operation: str) -> dict[str, str]:
    """Versions of the code that computes an operation; a cached result of another version is not reused."""
    identity = {"processor": PROCESSOR_VERSION}
    if operation in {"data_convert", "resource_validate"}:
        from toolkit.validation.resource_validator import ResourceValidator
        identity["resource_validator"] = ResourceValidator.implementation_version
    if operation == "data_convert":
        from toolkit.conversion.data_converter import CONVERTER_VERSION
        identity["data_converter"] = CONVERTER_VERSION
    return identity


def _ready_process_id(process: subprocess.Popen[str]) -> int | None:
    """The first line a worker writes names the interpreter process that will do the work."""
    line: list[str] = []
    reader = threading.Thread(target=lambda: line.append(process.stdout.readline()), daemon=True)
    reader.start(); reader.join(WORKER_STARTUP_SECONDS)
    if reader.is_alive():
        process.kill(); reader.join(10)
        return None
    try:
        return int(json.loads(line[0])["ready"])
    except (IndexError, ValueError, KeyError, TypeError):
        return None


def _held_open(path: Path) -> bool:
    """True while some process keeps ``path`` open, as a coordinator older than the guard does."""
    if os.name != "nt" or not path.exists():
        return False
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.CreateFileW.argtypes = (ctypes.c_wchar_p, ctypes.c_ulong, ctypes.c_ulong, ctypes.c_void_p, ctypes.c_ulong, ctypes.c_ulong, ctypes.c_void_p)
    kernel32.CreateFileW.restype = ctypes.c_void_p
    kernel32.CloseHandle.argtypes = (ctypes.c_void_p,)
    # Asking for DELETE access changes nothing and fails with a sharing violation on an open handle.
    handle = kernel32.CreateFileW(str(path), 0x00010000, 0x7, None, 3, 0, None)
    if handle == ctypes.c_void_p(-1).value:
        return ctypes.get_last_error() == 32
    kernel32.CloseHandle(handle)
    return False


class BatchStore:
    SCHEMA_VERSION = 1

    def __init__(self, workspace: SafeWorkspace) -> None:
        self.workspace = workspace
        self.path = workspace.child("cache", "batch-processor.sqlite3")
        self._initialize()
        self.recover_interrupted()

    def connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.path, timeout=30, isolation_level=None, factory=ClosingConnection)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA journal_mode=WAL")
        connection.execute("PRAGMA foreign_keys=ON")
        return connection

    def _initialize(self) -> None:
        with self.connect() as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS metadata (key TEXT PRIMARY KEY, value TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS tasks (task_id TEXT PRIMARY KEY, spec_json TEXT NOT NULL, status TEXT NOT NULL, priority INTEGER NOT NULL, cache_key TEXT NOT NULL, write_key TEXT NOT NULL, output_path TEXT, output_hash TEXT, error TEXT, resume_requested INTEGER NOT NULL DEFAULT 0, attempt INTEGER NOT NULL DEFAULT 0);
                CREATE TABLE IF NOT EXISTS task_dependencies (task_id TEXT NOT NULL, dependency_id TEXT NOT NULL, PRIMARY KEY(task_id, dependency_id), FOREIGN KEY(task_id) REFERENCES tasks(task_id));
                CREATE TABLE IF NOT EXISTS task_history (sequence INTEGER PRIMARY KEY AUTOINCREMENT, task_id TEXT NOT NULL, old_status TEXT, new_status TEXT NOT NULL, detail TEXT);
                CREATE TABLE IF NOT EXISTS cache_entries (cache_key TEXT PRIMARY KEY, output_path TEXT NOT NULL, output_hash TEXT NOT NULL, provenance_json TEXT NOT NULL, valid INTEGER NOT NULL);
                CREATE TABLE IF NOT EXISTS checkpoints (task_id TEXT NOT NULL, sequence INTEGER NOT NULL, checkpoint_json TEXT NOT NULL, checkpoint_hash TEXT NOT NULL, PRIMARY KEY(task_id, sequence));
            """)
            db.execute("INSERT OR IGNORE INTO metadata(key,value) VALUES('schema_version',?)", (str(self.SCHEMA_VERSION),))
            db.execute("INSERT OR IGNORE INTO metadata(key,value) VALUES('stopped','0')")

    def recover_interrupted(self) -> None:
        """Reclaim RUNNING rows only when no live coordinator owns the workspace."""
        guard = CoordinatorGuard(self.workspace)
        if not guard.acquire():
            return
        try:
            if not _held_open(self.workspace.execution_lock_path()):
                self.recover_unowned()
        finally:
            guard.release()

    def control_path(self, task_id: str) -> Path:
        return self.workspace.child("checkpoints", f"controls/{task_id}.json")

    def pending_action(self, task_id: str) -> str | None:
        path = self.control_path(task_id)
        for attempt in range(50):
            try:
                return json.loads(path.read_text(encoding="utf-8")).get("action")
            except (FileNotFoundError, ValueError, AttributeError):
                return None
            except PermissionError:  # briefly unavailable while another process replaces it
                if attempt == 49: raise
                time.sleep(0.02)
        return None

    def signal(self, task_id: str, action: str) -> None:
        """Call inside a write transaction, so acceptance cannot interleave with result confirmation."""
        if _CONTROL_RANK.get(self.pending_action(task_id), 0) > _CONTROL_RANK[action]:
            return
        for attempt in range(50):
            try:
                self.workspace.atomic_json("checkpoints", f"controls/{task_id}.json", {"action": action, "task_id": task_id})
                return
            except PermissionError:  # the worker is reading the current file
                if attempt == 49: raise
                time.sleep(0.02)

    def recover_unowned(self) -> None:
        """The caller must hold the coordinator guard."""
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            rows = db.execute("SELECT task_id FROM tasks WHERE status='RUNNING'").fetchall()
            for row in rows:
                if self.pending_action(row["task_id"]) == "cancel":
                    self._apply(db, row["task_id"], "RUNNING", "CANCELLED", "explicit cancellation accepted before the interruption")
                    continue
                db.execute("UPDATE tasks SET status='PARTIAL', resume_requested=0, error=? WHERE task_id=?", ("coordinator or worker interrupted; explicit resume required", row["task_id"]))
                db.execute("INSERT INTO task_history(task_id,old_status,new_status,detail) VALUES(?,?,?,?)", (row["task_id"], "RUNNING", "PARTIAL", "recovery"))

    def stopped(self) -> bool:
        with self.connect() as db:
            return db.execute("SELECT value FROM metadata WHERE key='stopped'").fetchone()["value"] == "1"

    def set_stopped(self, value: bool) -> None:
        with self.connect() as db:
            db.execute("UPDATE metadata SET value=? WHERE key='stopped'", ("1" if value else "0",))

    def add(self, task: BatchTask) -> None:
        task.validate()
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            try:
                db.execute("INSERT INTO tasks(task_id,spec_json,status,priority,cache_key,write_key) VALUES(?,?,?,?,?,?)", (task.task_id, json.dumps(asdict(task), sort_keys=True), "PENDING", task.priority, task.base_cache_key(), task.write_key))
                for dependency in task.dependencies:
                    db.execute("INSERT INTO task_dependencies(task_id,dependency_id) VALUES(?,?)", (task.task_id, dependency))
                self._assert_acyclic(db)
                db.execute("COMMIT")
            except Exception:
                db.execute("ROLLBACK"); raise

    def _assert_acyclic(self, db: sqlite3.Connection) -> None:
        graph: dict[str, tuple[str, ...]] = {}
        for row in db.execute("SELECT task_id,dependency_id FROM task_dependencies"):
            graph.setdefault(row["task_id"], tuple())
            graph[row["task_id"]] = graph[row["task_id"]] + (row["dependency_id"],)
        visited: set[str] = set(); active: set[str] = set()
        def visit(node: str) -> None:
            if node in active: raise ValueError("circular task dependency")
            if node in visited: return
            active.add(node)
            for child in graph.get(node, ()): visit(child)
            active.remove(node); visited.add(node)
        for node in graph: visit(node)

    def row(self, task_id: str) -> sqlite3.Row:
        with self.connect() as db:
            row = db.execute("SELECT * FROM tasks WHERE task_id=?", (task_id,)).fetchone()
            if row is None: raise KeyError(task_id)
            return row

    def list(self) -> list[sqlite3.Row]:
        with self.connect() as db:
            return list(db.execute("SELECT * FROM tasks ORDER BY priority DESC, task_id"))

    @staticmethod
    def _locked_row(db: sqlite3.Connection, task_id: str) -> sqlite3.Row:
        """Open a write transaction so a state read and its update cannot be split by another process."""
        db.execute("BEGIN IMMEDIATE")
        row = db.execute("SELECT status,resume_requested FROM tasks WHERE task_id=?", (task_id,)).fetchone()
        if row is None: raise KeyError(task_id)
        return row

    @staticmethod
    def _apply(db: sqlite3.Connection, task_id: str, current: str, target: str, detail: str) -> None:
        if target not in TRANSITIONS[current]: raise ValueError(f"invalid transition: {current}->{target}")
        db.execute("UPDATE tasks SET status=? WHERE task_id=?", (target, task_id))
        if target in {"FAILED", "BLOCKED"}: db.execute("UPDATE tasks SET error=? WHERE task_id=?", (detail, task_id))
        elif target == "RUNNING": db.execute("UPDATE tasks SET error=NULL WHERE task_id=?", (task_id,))
        db.execute("INSERT INTO task_history(task_id,old_status,new_status,detail) VALUES(?,?,?,?)", (task_id, current, target, detail))

    @staticmethod
    def is_ready(row: sqlite3.Row) -> bool:
        return row["status"] == "PENDING" or (row["status"] in {"PAUSED", "PARTIAL"} and bool(row["resume_requested"]))

    def _settle(self, db: sqlite3.Connection, task_id: str, current: str, target: str, detail: str) -> None:
        """Apply an outcome; a cancellation accepted while RUNNING prevails over it."""
        if current == "RUNNING" and target in {"PAUSED", "BLOCKED", "FAILED"} and self.pending_action(task_id) == "cancel":
            target, detail = "CANCELLED", f"explicit cancellation; {detail}"
        self._apply(db, task_id, current, target, detail)

    def transition(self, task_id: str, target: str, detail: str = "") -> None:
        with self.connect() as db:
            self._settle(db, task_id, self._locked_row(db, task_id)["status"], target, detail)

    def claim(self, task_id: str, cache_key: str) -> bool:
        """Mark RUNNING only if no other process changed the row since it was selected."""
        with self.connect() as db:
            row = self._locked_row(db, task_id)
            if not self.is_ready(row): return False
            self._apply(db, task_id, row["status"], "RUNNING", "scheduled")
            db.execute("UPDATE tasks SET cache_key=?, attempt=attempt+1, resume_requested=0 WHERE task_id=?", (cache_key, task_id))
            return True

    def claim_cached(self, task_id: str, cache_key: str, entry: sqlite3.Row) -> bool:
        with self.connect() as db:
            if not self.is_ready(self._locked_row(db, task_id)): return False
            db.execute("UPDATE tasks SET status='CACHED', output_path=?, output_hash=?, cache_key=?, error=NULL, resume_requested=0 WHERE task_id=?", (entry["output_path"], entry["output_hash"], cache_key, task_id))
            return True

    def request(self, task_id: str, target: str, detail: str, action: str) -> None:
        """Apply an operator request atomically, or signal the coordinator that owns the row."""
        with self.connect() as db:
            current = self._locked_row(db, task_id)["status"]
            if current == "RUNNING":
                self.signal(task_id, action)
            elif current == "PENDING" and target == "PAUSED":
                db.execute("UPDATE tasks SET status='PAUSED' WHERE task_id=?", (task_id,))
                db.execute("INSERT INTO task_history(task_id,old_status,new_status,detail) VALUES(?,?,?,?)", (task_id, "PENDING", "PAUSED", "explicit queued pause"))
            else:
                self._apply(db, task_id, current, target, detail)

    def signal_running(self, action: str) -> None:
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            for row in db.execute("SELECT task_id FROM tasks WHERE status='RUNNING'").fetchall():
                self.signal(row["task_id"], action)

    def fail_if_running(self, task_id: str, detail: str) -> None:
        with self.connect() as db:
            if self._locked_row(db, task_id)["status"] == "RUNNING": self._settle(db, task_id, "RUNNING", "FAILED", detail)

    def request_resume(self, task_id: str) -> None:
        with self.connect() as db:
            row = self._locked_row(db, task_id)
            if row["status"] == "FAILED":
                # Explicit recovery of one failed task: history keeps the cause, no result is carried over.
                self._apply(db, task_id, "FAILED", "PENDING", "explicit recovery of failed task")
                db.execute("UPDATE tasks SET resume_requested=0, error=NULL, output_path=NULL, output_hash=NULL WHERE task_id=?", (task_id,))
            elif row["status"] == "BLOCKED":
                db.execute("UPDATE tasks SET status='PENDING', resume_requested=0, error=NULL WHERE task_id=?", (task_id,))
                db.execute("INSERT INTO task_history(task_id,old_status,new_status,detail) VALUES(?,?,?,?)", (task_id, "BLOCKED", "PENDING", "explicit resume"))
            elif row["status"] in {"PAUSED", "PARTIAL"}:
                db.execute("UPDATE tasks SET resume_requested=1 WHERE task_id=?", (task_id,))
            else:
                raise ValueError("task is not resumable")

    def checkpoint(self, task_id: str, payload: dict[str, Any]) -> str:
        encoded = canonical(payload); digest = sha256(encoded)
        with self.connect() as db:
            sequence = db.execute("SELECT COALESCE(MAX(sequence),0)+1 AS next FROM checkpoints WHERE task_id=?", (task_id,)).fetchone()["next"]
            db.execute("INSERT INTO checkpoints(task_id,sequence,checkpoint_json,checkpoint_hash) VALUES(?,?,?,?)", (task_id, sequence, encoded.decode("utf-8"), digest))
        return digest

    def dependencies(self, task_id: str) -> tuple[str, ...]:
        with self.connect() as db:
            return tuple(row["dependency_id"] for row in db.execute("SELECT dependency_id FROM task_dependencies WHERE task_id=? ORDER BY dependency_id", (task_id,)))

    def eligible(self) -> list[sqlite3.Row]:
        rows = self.list(); statuses = {row["task_id"]: row["status"] for row in rows}; selected: list[sqlite3.Row] = []
        with self.connect() as db:
            for row in rows:
                if not self.is_ready(row): continue
                dependencies = self.dependencies(row["task_id"])
                missing = [item for item in dependencies if item not in statuses]
                failed = [item for item in dependencies if statuses.get(item) in {"FAILED", "BLOCKED", "CANCELLED"}]
                if missing or failed:
                    if row["status"] == "PENDING":
                        db.execute("UPDATE tasks SET status='BLOCKED', error=? WHERE task_id=? AND status='PENDING'", ("missing or blocked dependency: " + ",".join(missing + failed), row["task_id"]))
                    continue
                if all(statuses[item] in {"COMPLETED", "CACHED"} for item in dependencies): selected.append(row)
        return selected


class BatchProcessor:
    def __init__(self, config: Config, timeout_seconds_override: float | None = None) -> None:
        self.config = config
        self.workspace = SafeWorkspace(config)
        self.store = BatchStore(self.workspace)
        self._controls: dict[str, Path] = {}
        self._interrupted = threading.Event()
        self._interruption: str | None = None
        self._containment_lost: str | None = None
        self.timeout_seconds_override = timeout_seconds_override

    def submit(self, task: BatchTask) -> None:
        self.store.add(task)

    def _task(self, row: sqlite3.Row) -> BatchTask:
        raw = json.loads(row["spec_json"]); raw["dependencies"] = tuple(raw.get("dependencies", ()))
        return BatchTask(**raw)

    def _cache_key(self, task: BatchTask) -> str:
        dependency_hashes: dict[str, str | None] = {}
        for dependency in task.dependencies:
            row = self.store.row(dependency); dependency_hashes[dependency] = row["output_hash"]
        return sha256({"base": task.base_cache_key(), "dependencies": dependency_hashes, "implementation": implementation_identity(task.operation)})

    def _cache_valid(self, cache_key: str) -> tuple[bool, sqlite3.Row | None]:
        with self.store.connect() as db:
            entry = db.execute("SELECT * FROM cache_entries WHERE cache_key=? AND valid=1", (cache_key,)).fetchone()
        if not entry: return False, None
        path = Path(entry["output_path"])
        try:
            self.workspace._check_chain(path)
            if not path.exists() or not verify_file_hash(path, entry["output_hash"]): raise ValueError("corrupt cached result")
        except (OSError, ValueError, PathSafetyError):
            with self.store.connect() as db: db.execute("UPDATE cache_entries SET valid=0 WHERE cache_key=?", (cache_key,))
            return False, None
        return True, entry

    def _control_path(self, task_id: str) -> Path:
        return self.store.control_path(task_id)

    def pause(self, task_id: str) -> None:
        self.store.request(task_id, "PAUSED", "explicit pause", "pause")

    def cancel(self, task_id: str) -> None:
        self.store.request(task_id, "CANCELLED", "explicit cancellation", "cancel")

    def stop(self) -> None:
        self.store.set_stopped(True)  # committed first: STOP persists even if a signal cannot be written
        self.store.signal_running("stop")

    def resume(self, task_id: str | None = None) -> None:
        if task_id is None:
            self.store.set_stopped(False); return
        # Old controls are cleared when the next attempt is claimed; removing one here could drop a newer request.
        self.store.request_resume(task_id)

    def unlock_stale_execution(self) -> None:
        """Explicit recovery only; refuses to remove a lock while a coordinator is alive."""
        guard = CoordinatorGuard(self.workspace)
        if not guard.acquire():
            raise BatchError("cannot remove execution lock while a task is RUNNING or a coordinator is active")
        try:
            if _held_open(self.workspace.execution_lock_path()):
                raise BatchError("cannot remove execution lock while a coordinator is active")
            self.store.recover_unowned()
            self.workspace.execution_lock_path().unlink(missing_ok=True)
        finally:
            guard.release()

    def _start_row(self, row: sqlite3.Row) -> str:
        task = self._task(row); cache_key = self._cache_key(task)
        # Controls are written only for RUNNING rows, so any file present now belongs to an earlier attempt.
        self._control_path(task.task_id).unlink(missing_ok=True)
        valid, entry = self._cache_valid(cache_key)
        if valid and entry:
            return "CACHED" if self.store.claim_cached(task.task_id, cache_key, entry) else "CHANGED"
        return "RUNNING" if self.store.claim(task.task_id, cache_key) else "CHANGED"

    def _run_worker(self, row: sqlite3.Row, job: WindowsJob) -> str:
        try:
            return self._execute_worker(row, job)
        except Exception as error:
            self.store.fail_if_running(row["task_id"], "coordinator error: " + sanitize_diagnostic(f"{type(error).__name__}: {error}"))
            raise

    def _execute_worker(self, row: sqlite3.Row, job: WindowsJob) -> str:
        task = self._task(row); control = self._control_path(task.task_id); output = self.workspace.child("converted", f"results/{task.task_id}.json")
        spec = {"task": asdict(task), "output": str(output), "control": str(control)}
        spec_path = self.workspace.atomic_json("temporary", f"workers/{task.task_id}-{uuid.uuid4().hex}.json", spec)
        profile = self.config.profile
        timeout = self.timeout_seconds_override if self.timeout_seconds_override is not None else profile.timeout_minutes * 60
        started = time.monotonic()
        process = None
        try:
            try:
                process = self._launch_contained(spec_path, job)
            except ResourceEnforcementUnavailable as error:
                self.store.transition(task.task_id, "BLOCKED", str(error)); return "BLOCKED"
            try:
                # The worker waits for this line, so it does no work before its containment was proven.
                stdout, stderr = process.communicate(input="start\n", timeout=max(timeout - (time.monotonic() - started), 0))
            except subprocess.TimeoutExpired:
                problem = self._end_worker(process, job)
                self.store.transition(task.task_id, "FAILED", "timeout; incomplete result rejected" + (f"; {problem}" if problem else ""))
                return "FAILED_TIMEOUT"
        finally:
            if process is not None and process.poll() is None:
                self._end_worker(process, job)
            try: spec_path.unlink(missing_ok=True)
            except OSError: pass
        if self._interrupted.is_set():
            # Also after a clean exit: a result produced while the wave was being stopped is not accepted.
            self.store.transition(task.task_id, "FAILED", f"{self._interruption}; result rejected"); return "FAILED"
        if process.returncode != 0:
            self.store.transition(task.task_id, "FAILED", failure_diagnostic(process.returncode, stdout, stderr)); return "FAILED"
        try:
            result = json.loads(stdout)
            state = result.get("state")
        except (ValueError, AttributeError):
            self.store.transition(task.task_id, "FAILED", "worker returned unreadable output"); return "FAILED"
        if state == "PAUSED":
            self.store.checkpoint(task.task_id, result["checkpoint"]); self.store.transition(task.task_id, "PAUSED", "safe worker pause"); return "PAUSED"
        if state == "CANCELLED":
            self.store.checkpoint(task.task_id, result["checkpoint"]); self.store.transition(task.task_id, "CANCELLED", "safe worker cancellation"); return "CANCELLED"
        if state == "STOPPED":
            self.store.checkpoint(task.task_id, result["checkpoint"]); self.store.transition(task.task_id, "BLOCKED", "STOP requires explicit resume"); return "STOPPED"
        if state != "COMPLETED" or not output.exists():
            self.store.transition(task.task_id, "FAILED", "worker returned incomplete result"); return "FAILED"
        digest = file_hash(output)
        if digest != result.get("result_hash"):
            self.store.transition(task.task_id, "FAILED", "worker result failed integrity verification"); return "FAILED"
        self.workspace._check_chain(output)
        cache_key = self._cache_key(task)
        with self.store.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            # The write lock orders this against a cancellation: it is either seen here or rejected afterwards.
            cancelled = self.store.pending_action(task.task_id) == "cancel"
            if cancelled:
                self.store._settle(db, task.task_id, self.store.row(task.task_id)["status"], "CANCELLED", "explicit cancellation before result confirmation")
            published = 0 if cancelled else db.execute("UPDATE tasks SET status='COMPLETED', output_path=?, output_hash=?, cache_key=?, error=NULL WHERE task_id=? AND status='RUNNING'", (str(output), digest, cache_key, task.task_id)).rowcount
            if published:
                db.execute("INSERT OR REPLACE INTO cache_entries(cache_key,output_path,output_hash,provenance_json,valid) VALUES(?,?,?,?,1)", (cache_key, str(output), digest, json.dumps({"task_id": task.task_id, "module": task.module_id}, sort_keys=True)))
                db.execute("INSERT INTO task_history(task_id,old_status,new_status,detail) VALUES(?,?,?,?)", (task.task_id, "RUNNING", "COMPLETED", "atomic publication"))
        if cancelled:
            output.unlink(missing_ok=True)  # an unconfirmed result is not left behind
            return "CANCELLED"
        return "COMPLETED" if published else "CHANGED"

    def _launch_contained(self, spec_path: Path, job: WindowsJob) -> ContainedProcess:
        """Create the worker inside both jobs and prove it is there before it is told to start."""
        if _COORDINATOR_JOB is None:
            raise ResourceEnforcementUnavailable("the coordinator is not contained")
        jobs = (_COORDINATOR_JOB._open_handle(), job._open_handle())  # outermost first
        try:
            process = ContainedProcess([worker_executable(), "-m", "toolkit.batch.processor", "--worker", str(spec_path)], cwd=Path(__file__).parents[2], job_handles=jobs)
        except OSError as error:
            raise ResourceEnforcementUnavailable(f"worker could not be created inside the Job Object: {sanitize_diagnostic(str(error))}") from error
        try:
            if not job.holds(process):
                raise ResourceEnforcementUnavailable("worker process is not inside the Job Object")
            interpreter = _ready_process_id(process)
            if interpreter is None:
                raise ResourceEnforcementUnavailable("worker did not report readiness inside the Job Object limits")
            if interpreter not in job.process_ids():
                raise ResourceEnforcementUnavailable("worker interpreter is not inside the Job Object")
            if self._interrupted.is_set():
                raise ResourceEnforcementUnavailable(self._interruption)
        except BaseException:
            self._end_worker(process, job)
            raise
        return process

    def _terminate_wave(self, job: WindowsJob) -> str | None:
        """End the wave's processes; returns what went wrong, if anything."""
        try:
            return job.terminate_and_confirm()
        except Exception as error:
            # Nothing was proven: closing the job is the last resort, and no further wave may start.
            self._containment_lost = sanitize_diagnostic(f"{type(error).__name__}: {error}")
            job.close()
            return self._containment_lost

    def _end_worker(self, process: ContainedProcess, job: WindowsJob) -> str | None:
        try:
            process.kill(); process.communicate(timeout=10)
            return None
        except (OSError, subprocess.TimeoutExpired) as error:
            problem = f"worker could not be ended directly: {type(error).__name__}"
            outcome = self._terminate_wave(job)
            return f"{problem}; {outcome}" if outcome else problem

    def _interrupt(self, reason: str, job: WindowsJob) -> None:
        self._interruption = reason
        self._interrupted.set()  # before terminating, so a worker launched meanwhile is refused
        problem = self._terminate_wave(job)
        if problem:
            self._interruption = f"{reason}; {problem}"

    def _watch_memory(self, floor_mb: int, job: WindowsJob, finished: threading.Event) -> None:
        try:
            while not finished.wait(0.5):
                if available_memory_mb() < floor_mb:
                    self._interrupt("host free memory below the run floor", job)
                    return
        except BaseException as error:  # a blind monitor must stop the wave, never leave it running
            self._interrupt(sanitize_diagnostic(f"free-memory monitoring failed: {type(error).__name__}: {error}"), job)

    def _end_wave(self, job: WindowsJob) -> None:
        """Leave no process of the wave behind; kill-on-close covers what cannot be checked."""
        try:
            if job.handle and job.process_ids():
                self._terminate_wave(job)
        except ResourceEnforcementUnavailable as error:
            self._containment_lost = sanitize_diagnostic(str(error))
        finally:
            job.close()

    def run_ready(self) -> dict[str, str]:
        with WorkspaceExecutionLock(self.workspace):
            self.store.recover_unowned()
            return self._run_ready()

    def _run_ready(self) -> dict[str, str]:
        if self.store.stopped(): raise StopRequired("STOP is active; explicit resume is required")
        candidates = self.store.eligible(); selected: list[sqlite3.Row] = []; used_keys: set[str] = set()
        for row in candidates:
            if row["write_key"] in used_keys or len(selected) >= self.config.profile.max_tasks: continue
            state = self._start_row(row)
            if state == "RUNNING": selected.append(self.store.row(row["task_id"])); used_keys.add(row["write_key"])
        if not selected: return {row["task_id"]: row["status"] for row in self.store.list()}
        # A STOP that arrived before these rows were visible as RUNNING could not signal them.
        if self.store.stopped():
            for row in selected: self.store.transition(row["task_id"], "BLOCKED", "STOP requires explicit resume")
            return {row["task_id"]: row["status"] for row in self.store.list()}
        profile = self.config.profile
        try:
            if self._containment_lost:
                raise ResourceEnforcementUnavailable(f"an earlier wave was not proven ended: {self._containment_lost}")
            if profile.min_free_start_mb or profile.min_free_run_mb:
                # Read once here too: a floor that cannot be checked blocks the wave before it starts.
                free = available_memory_mb()
                if free < profile.min_free_start_mb:
                    raise ResourceEnforcementUnavailable(f"host free memory below the {profile.min_free_start_mb} MiB start floor")
                if free < profile.min_free_run_mb:
                    raise ResourceEnforcementUnavailable(f"host free memory below the {profile.min_free_run_mb} MiB run floor")
            if profile.max_tasks > profile.max_processes:  # one process per worker
                raise ResourceEnforcementUnavailable(f"wave needs {profile.max_tasks} processes; profile allows {profile.max_processes}")
            contain_coordinator(profile)
            job = WindowsJob(None, profile.worker_memory_mb, profile.max_tasks)
        except ResourceEnforcementUnavailable as error:
            for row in selected: self.store.transition(row["task_id"], "BLOCKED", str(error))
            return {row["task_id"]: row["status"] for row in self.store.list()}
        self._interrupted.clear()
        self._interruption = None
        finished = threading.Event()
        watcher = threading.Thread(target=self._watch_memory, args=(profile.min_free_run_mb, job, finished), daemon=True) if profile.min_free_run_mb else None
        try:
            if watcher: watcher.start()
            with ThreadPoolExecutor(max_workers=self.config.profile.max_tasks) as pool:
                futures = {pool.submit(self._run_worker, row, job): row["task_id"] for row in selected}
                for future in futures: future.result()
        finally:
            finished.set()
            if watcher: watcher.join(3 * TERMINATION_SECONDS)
            self._end_wave(job)
        return {row["task_id"]: row["status"] for row in self.store.list()}

    def run_until_idle(self) -> dict[str, str]:
        """Run successive eligible waves; blocked/paused work always needs an explicit action."""
        previous: dict[str, str] | None = None
        while True:
            current = self.run_ready()
            if current == previous:
                return current
            previous = current
            if not any(state == "PENDING" for state in current.values()):
                return current

    def invalidate(self, task_id: str) -> tuple[str, ...]:
        affected: set[str] = set(); queue = [task_id]
        with self.store.connect() as db:
            while queue:
                current = queue.pop()
                if current in affected: continue
                affected.add(current)
                queue.extend(row["task_id"] for row in db.execute("SELECT task_id FROM task_dependencies WHERE dependency_id=?", (current,)))
            for current in affected:
                row = db.execute("SELECT cache_key,status FROM tasks WHERE task_id=?", (current,)).fetchone()
                if row is None: continue
                db.execute("UPDATE cache_entries SET valid=0 WHERE cache_key=?", (row["cache_key"],))
                if row["status"] in {"COMPLETED", "CACHED", "FAILED", "BLOCKED", "PARTIAL"}: db.execute("UPDATE tasks SET status='PENDING', resume_requested=0, output_path=NULL, output_hash=NULL WHERE task_id=?", (current,))
        return tuple(sorted(affected))


def _atomic_worker_output(path: Path, value: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f".{path.name}.{uuid.uuid4().hex}.tmp")
    with temporary.open("wb") as stream:
        stream.write(canonical(value)); stream.flush(); os.fsync(stream.fileno())
    os.replace(temporary, path)


def _worker(spec_path: Path) -> int:
    spec = json.loads(spec_path.read_text(encoding="utf-8")); task = spec["task"]; control = Path(spec["control"]); operation = task["operation"]; payload = task.get("payload", {})
    started = time.monotonic(); process_started = time.process_time()
    if operation == "fail":
        print(json.dumps({"state": "FAILED", "error": "synthetic isolated failure"})); return 3
    if operation == "resource_validate":
        # TK-02 is deliberately a worker operation of this scheduler, not a
        # parallel coordinator.  The payload contains synthetic fixture data
        # only; the validation module rejects every other source scope.
        from toolkit.validation.resource_validator import CATEGORY_POLICIES, ResourceValidator
        category = payload["category"]
        report = ResourceValidator().validate(
            payload["resource"], CATEGORY_POLICIES[category],
            required_fields=tuple(payload.get("required_fields", ())),
            references={key: set(value) for key, value in payload.get("references", {}).items()} or None,
            mathematics=payload.get("mathematics"),
            regression_reference=payload.get("regression_reference"),
        )
        result = {"task_id": task["task_id"], "module_id": task["module_id"], "validation_report": report}
        _atomic_worker_output(Path(spec["output"]), result)
        print(json.dumps({"state": "COMPLETED", "result_hash": sha256(result)}, sort_keys=True)); return 0
    if operation == "data_convert":
        from toolkit.conversion.data_converter import convert_payload
        converted = convert_payload(payload)
        result = {"task_id": task["task_id"], "module_id": task["module_id"], **converted}
        _atomic_worker_output(Path(spec["output"]), result)
        print(json.dumps({"state": "COMPLETED", "result_hash": sha256(result)}, sort_keys=True)); return 0
    duration = float(payload.get("seconds", 0.0))
    if operation in {"sleep", "busy_cpu", "allocate_memory"}:
        allocation: bytearray | None = None
        if operation == "allocate_memory": allocation = bytearray(int(payload.get("bytes", 0)))
        while time.monotonic() - started < duration:
            if control.exists():
                try: action = json.loads(control.read_text(encoding="utf-8")).get("action")
                except (OSError, ValueError): action = None  # being replaced by another process; read it again
                checkpoint = {"task_id": task["task_id"], "elapsed_seconds": round(time.monotonic() - started, 6), "operation": operation}
                if action == "pause": print(json.dumps({"state": "PAUSED", "checkpoint": checkpoint})); return 0
                if action == "cancel": print(json.dumps({"state": "CANCELLED", "checkpoint": checkpoint})); return 0
                if action == "stop": print(json.dumps({"state": "STOPPED", "checkpoint": checkpoint})); return 0
            if operation == "busy_cpu":
                _ = sum(index * index for index in range(5000))
            else: time.sleep(0.02)
        del allocation
    result = {"task_id": task["task_id"], "module_id": task["module_id"], "source_hash": task["source_hash"], "payload": payload, "operation": operation, "worker_cpu_seconds": round(time.process_time() - process_started, 6)}
    _atomic_worker_output(Path(spec["output"]), result)
    print(json.dumps({"state": "COMPLETED", "result_hash": sha256(result)}, sort_keys=True)); return 0


def main() -> int:
    parser = argparse.ArgumentParser(); parser.add_argument("--worker", type=Path, required=True); args = parser.parse_args()
    print(json.dumps({"ready": os.getpid()}), flush=True)
    if sys.stdin.readline().strip() != "start": return 4  # the coordinator ended before containing this process
    return _worker(args.worker)


if __name__ == "__main__":
    raise SystemExit(main())
