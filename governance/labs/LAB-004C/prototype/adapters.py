"""LAB-004C adapters. No provider is contacted during discovery.

The only command that can submit a prompt is run_controlled(), called explicitly by
the CLI.  One child process is managed at a time and receives Windows Job Object
CPU/RAM limits when running on Windows.
"""
from __future__ import annotations

import ctypes
import hashlib
import json
import os
import shutil
import socket
import subprocess
import sys
import time
import urllib.request
from dataclasses import asdict, dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "LAB-004B"))
from coordinator import Coordinator, EXECUTORS, now  # noqa: E402


@dataclass
class Probe:
    executor: str
    installed: bool
    authorized: bool
    runnable: bool
    model: str | None
    detail: str


class WindowsJob:
    """Hard-cap one child with Job Object CPU and process-memory limits."""
    def __init__(self, cpu: float, memory_mb: int):
        self.handle = None
        self.applied = False
        if os.name != "nt":
            return
        k32 = ctypes.WinDLL("kernel32", use_last_error=True)
        self.handle = k32.CreateJobObjectW(None, None)
        if not self.handle:
            raise OSError(ctypes.get_last_error(), "CreateJobObjectW")

        ULONG_PTR = ctypes.c_size_t
        class BASIC(ctypes.Structure):
            _fields_ = [("PerProcessUserTimeLimit", ctypes.c_longlong), ("PerJobUserTimeLimit", ctypes.c_longlong),
                        ("LimitFlags", ctypes.c_uint32), ("MinimumWorkingSetSize", ULONG_PTR),
                        ("MaximumWorkingSetSize", ULONG_PTR), ("ActiveProcessLimit", ctypes.c_uint32),
                        ("Affinity", ULONG_PTR), ("PriorityClass", ctypes.c_uint32), ("SchedulingClass", ctypes.c_uint32)]
        class IO(ctypes.Structure):
            _fields_ = [(name, ctypes.c_uint64) for name in ("ReadOperationCount", "WriteOperationCount", "OtherOperationCount", "ReadTransferCount", "WriteTransferCount", "OtherTransferCount")]
        class EXTENDED(ctypes.Structure):
            _fields_ = [("BasicLimitInformation", BASIC), ("IoInfo", IO), ("ProcessMemoryLimit", ULONG_PTR),
                        ("JobMemoryLimit", ULONG_PTR), ("PeakProcessMemoryUsed", ULONG_PTR), ("PeakJobMemoryUsed", ULONG_PTR)]
        class CPU(ctypes.Structure):
            _fields_ = [("ControlFlags", ctypes.c_uint32), ("CpuRate", ctypes.c_uint32)]
        limits = EXTENDED()
        limits.BasicLimitInformation.LimitFlags = 0x100  # JOB_OBJECT_LIMIT_PROCESS_MEMORY
        limits.ProcessMemoryLimit = memory_mb * 1024 * 1024
        if not k32.SetInformationJobObject(self.handle, 9, ctypes.byref(limits), ctypes.sizeof(limits)):
            raise OSError(ctypes.get_last_error(), "SetInformationJobObject(memory)")
        rate = max(1, min(10000, int(cpu * 10000)))
        control = CPU(0x1 | 0x4, rate)  # enable + hard cap
        if not k32.SetInformationJobObject(self.handle, 15, ctypes.byref(control), ctypes.sizeof(control)):
            raise OSError(ctypes.get_last_error(), "SetInformationJobObject(cpu)")
        self.k32 = k32
        self.applied = True

    def assign(self, process: subprocess.Popen) -> None:
        if self.handle and not self.k32.AssignProcessToJobObject(self.handle, process._handle):
            raise OSError(ctypes.get_last_error(), "AssignProcessToJobObject")

    def close(self) -> None:
        if self.handle:
            self.k32.CloseHandle(self.handle)
            self.handle = None


def _process_control(pid: int, operation: str) -> None:
    """Pause/resume/stop a child on Windows; never used for a provider test here."""
    if os.name != "nt":
        raise RuntimeError("Windows process control unavailable")
    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    handle = k32.OpenProcess(0x0800 | 0x0001, False, pid)  # suspend/resume + terminate
    if not handle:
        raise OSError(ctypes.get_last_error(), "OpenProcess")
    try:
        if operation == "stop":
            if not k32.TerminateProcess(handle, 1):
                raise OSError(ctypes.get_last_error(), "TerminateProcess")
            return
        ntdll = ctypes.WinDLL("ntdll")
        fn = ntdll.NtSuspendProcess if operation == "pause" else ntdll.NtResumeProcess
        if fn(handle) != 0:
            raise OSError(f"Nt{operation.title()}Process")
    finally:
        k32.CloseHandle(handle)


def validate_process_controls() -> dict:
    """Validate pause/resume/stop on a harmless local child under a Job Object."""
    job = WindowsJob(0.10, 128)
    child = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(20)"])
    try:
        job.assign(child)
        _process_control(child.pid, "pause")
        paused_alive = child.poll() is None
        _process_control(child.pid, "resume")
        resumed_alive = child.poll() is None
        _process_control(child.pid, "stop")
        child.wait(timeout=5)
        return {"paused_alive": paused_alive, "resumed_alive": resumed_alive,
                "stopped": child.returncode is not None, "resource_limits_applied": job.applied}
    finally:
        if child.poll() is None:
            child.terminate()
            child.wait(timeout=5)
        job.close()


class Adapter:
    def __init__(self, name: str, executable: str, command_builder):
        self.name, self.executable, self.command_builder = name, executable, command_builder

    def probe(self) -> Probe:
        path = shutil.which(self.executable)
        if not path:
            return Probe(self.name, False, False, False, None, "CLI not found")
        try:
            version = subprocess.run([path, "--version"], text=True, capture_output=True, timeout=5).stdout.strip()
        except Exception as exc:
            return Probe(self.name, True, False, False, None, f"version probe failed: {type(exc).__name__}")
        return Probe(self.name, True, True, True, None, version.splitlines()[0] if version else "installed")

    def command(self, prompt: str) -> list[str]:
        return self.command_builder(shutil.which(self.executable) or self.executable, prompt)


class OllamaAdapter(Adapter):
    def probe(self) -> Probe:
        if not shutil.which("ollama"):
            return Probe("local", False, False, False, None, "CLI not found")
        try:
            with socket.create_connection(("127.0.0.1", 11434), timeout=0.5):
                pass
            with urllib.request.urlopen("http://127.0.0.1:11434/api/tags", timeout=1) as response:
                payload = json.load(response)
            models = [item.get("name") for item in payload.get("models", []) if item.get("name")]
            if not models:
                return Probe("local", True, False, False, None, "Ollama daemon reachable; no local model")
            return Probe("local", True, True, True, models[0], f"local model: {models[0]}")
        except Exception:
            return Probe("local", True, False, False, None, "Ollama daemon unavailable")

    def command(self, prompt: str) -> list[str]:
        probe = self.probe()
        if not probe.model:
            raise RuntimeError(probe.detail)
        return [shutil.which("ollama") or "ollama", "run", probe.model, prompt]


ADAPTERS = {
    "claude": Adapter("claude", "claude", lambda exe, p: [exe, "--print", p]),
    "codex": Adapter("codex", "codex", lambda exe, p: [exe, "exec", "--json", "--sandbox", "read-only", "--skip-git-repo-check", p]),
    "gemini": Adapter("gemini", "gemini", lambda exe, p: [exe, "-p", p]),
    "local": OllamaAdapter("local", "ollama", lambda exe, p: [exe, "run", "", p]),
}


def discover() -> dict[str, Probe]:
    probes = {name: adapter.probe() for name, adapter in ADAPTERS.items()}
    # Claude is installed but is deliberately disabled for this lab: weekly limit reported by user.
    if probes["claude"].installed:
        probes["claude"] = Probe("claude", True, False, False, None, "weekly limit reported exhausted; real validation deferred")
    # Codex needs the local CLI to report product authentication; no secret is read.
    if probes["codex"].installed:
        status = subprocess.run([shutil.which("codex") or "codex", "login", "status"], text=True, capture_output=True, timeout=5)
        logged = "logged in" in (status.stdout + status.stderr).lower()
        detail = (status.stdout + status.stderr).strip().splitlines()[0] if (status.stdout + status.stderr).strip() else "not logged in"
        probes["codex"] = Probe("codex", True, logged, logged, None, detail)
    return probes


def configure(coordinator: Coordinator, probes: dict[str, Probe]) -> None:
    for name in EXECUTORS:
        probe = probes[name]
        coordinator.set_executor_limit(name, probe.runnable, probe.detail)


def run_controlled(coordinator: Coordinator, executor: str, prompt: str, timeout=90, trust_project=False) -> dict:
    """Run exactly one short prompt and persist a safe output checkpoint."""
    probe = discover()[executor]
    if not probe.runnable:
        raise RuntimeError(f"{executor} unavailable: {probe.detail}")
    task = coordinator.enqueue(f"LAB-004C controlled {executor}", priority=(executor,), resources=(0.25, 512, 64))
    if coordinator.start(task) != executor:
        raise RuntimeError("executor not selected")
    job = WindowsJob(0.25, 512)
    command = ADAPTERS[executor].command(prompt)
    if trust_project:
        if executor != "codex":
            raise ValueError("project trust is supported only for the Codex adapter")
        command.insert(2, "--trust")
    started = time.monotonic()
    timed_out = False
    error = None
    try:
        process = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=False, cwd=str(Path(__file__).parent))
        job.assign(process)
        try:
            out, err = process.communicate(timeout=timeout)
        except subprocess.TimeoutExpired:
            timed_out = True
            process.terminate()
            out, err = process.communicate(timeout=10)
            error = "controlled execution timed out"
    finally:
        job.close()
    duration = round(time.monotonic() - started, 3)
    out = (out or b"").decode("utf-8", "replace")
    err = (err or b"").decode("utf-8", "replace")
    payload = (out + "\n" + err).encode("utf-8", "replace")
    digest = hashlib.sha256(payload).hexdigest()
    result = {"task_id": task, "executor": executor, "model": probe.model, "returncode": process.returncode,
              "seconds": duration, "stdout": out[-4000:], "stderr": err[-4000:],
              "output_sha256": digest, "resource_limits_applied": job.applied, "timed_out": timed_out, "error": error}
    coordinator.checkpoint(task, "controlled-result", digest, safe=not timed_out)
    state = "FAILED" if timed_out or process.returncode else "COMPLETED"
    coordinator.db.execute("UPDATE tasks SET state=?,updated_at=? WHERE id=?", (state, now(), task))
    coordinator.log(task, state, json.dumps({k: result[k] for k in ("executor", "returncode", "seconds", "output_sha256", "resource_limits_applied", "timed_out", "error")}))
    coordinator.db.commit()
    return result

