"""Executa um comando no perfil Econômico, reutilizando o Job Object do toolkit (só importação).

O processo nasce dentro do job. O job recebe 480 MiB para que, somado a este supervisor, o total
fique nos 512 MiB do perfil; o total é medido e conferido no fim de cada execução.

Revisão do LOTE-038: nenhuma falha é silenciosa. O encerramento do job é sempre comprovado, uma
falha ao ler stdout/stderr bloqueia a etapa, a saída capturada tem teto (a memória do supervisor
conta para o perfil) e a saída é devolvida em bytes, sem substituição de caracteres.
"""
import ctypes
import os
import sys
import threading
import time
from ctypes import wintypes
from dataclasses import dataclass
from pathlib import Path

sys.dont_write_bytecode = True  # nada de __pycache__ novo no toolkit
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from toolkit.batch.contained_process import ContainedProcess  # noqa: E402
from toolkit.batch.processor import (  # noqa: E402
    ContainmentFailure, ResourceEnforcementUnavailable, WindowsJob, available_memory_mb)

BELOW_NORMAL_PRIORITY_CLASS = 0x4000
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
    started = time.monotonic()
    lowest = free
    process = None
    finished = False
    try:
        process = ContainedProcess([str(a) for a in args], cwd=cwd, job_handles=(job.handle,))
        process.stdin.close()
        captures = [Capture(process.stdout, profile.output_limit_bytes), Capture(process.stderr, profile.output_limit_bytes)]
        for capture in captures:
            capture.thread.start()
        if not job.holds(process):
            raise Blocked("BLOCKED: the process is not inside the Job Object")
        while process.poll() is None:
            lowest = min(lowest, free_mb())
            if lowest < profile.run_free_mb:
                raise Blocked(f"BLOCKED: free memory fell to {lowest:.0f} MiB (floor {profile.run_free_mb})")
            if time.monotonic() - started > profile.seconds:
                raise Blocked(f"BLOCKED: exceeded {profile.seconds} s")
            if any(capture.overflow for capture in captures):
                raise Blocked(f"BLOCKED: output exceeded {profile.output_limit_bytes} bytes")
            time.sleep(0.05)
        peak = peak_job_mb(job)
        leftovers = len(job.process_ids())  # netos que sobreviveram ao processo principal
        termination = confirm_end(job, "after exit") if leftovers else None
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
                    "free_mib_lowest": round(lowest), "leftover_processes": leftovers}
        if termination:
            measures["termination"] = termination
        finished = True
        return process.returncode, captures[0].data(), captures[1].data(), measures
    finally:
        try:
            if not finished and process is not None:
                confirm_end(job, "aborted")  # comprova o fim antes de propagar o motivo original
        finally:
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
