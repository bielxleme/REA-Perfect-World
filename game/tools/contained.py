"""Executa um comando no perfil Econômico, reutilizando o Job Object do toolkit (só importação).

O processo nasce dentro do job. O job recebe 480 MiB para que, somado a este supervisor, o total
fique nos 512 MiB do perfil.
"""
import ctypes
import os
import sys
import threading
import time
from pathlib import Path

sys.dont_write_bytecode = True  # nada de __pycache__ novo no toolkit
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from toolkit.batch.contained_process import ContainedProcess  # noqa: E402
from toolkit.batch.processor import WindowsJob, available_memory_mb  # noqa: E402

CPU_PERCENT, JOB_MEMORY_MB, PROCESSES, SECONDS = 25, 480, 8, 900
START_FREE_MB, RUN_FREE_MB = 2048, 1024
BELOW_NORMAL_PRIORITY_CLASS = 0x4000


class Blocked(RuntimeError):
    pass


def peak_job_mb(job):
    extended = job._extended_type()
    job._query(job.JOB_OBJECT_EXTENDED_LIMIT_INFORMATION, extended)
    return extended.PeakJobMemoryUsed / (1024 * 1024)


def run(args, cwd):
    """Devolve (código, stdout, stderr, medidas). Bloqueia abaixo dos pisos de RAM."""
    free = available_memory_mb()
    if free < START_FREE_MB:
        raise Blocked(f"BLOCKED: {free:.0f} MiB free, the Economic profile needs {START_FREE_MB} MiB to start")
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.GetCurrentProcess.restype = ctypes.c_void_p
    kernel32.SetPriorityClass.argtypes = (ctypes.c_void_p, ctypes.c_ulong)
    if not kernel32.SetPriorityClass(kernel32.GetCurrentProcess(), BELOW_NORMAL_PRIORITY_CLASS):
        raise Blocked("BLOCKED: priority could not be lowered")  # os filhos herdam a classe
    job = WindowsJob(CPU_PERCENT, JOB_MEMORY_MB, PROCESSES)
    started = time.monotonic()
    lowest = free
    try:
        process = ContainedProcess([str(a) for a in args], cwd=cwd, job_handles=(job.handle,))
        process.stdin.close()
        output = {}
        readers = [threading.Thread(target=lambda n, s: output.__setitem__(n, s.read()), args=pair, daemon=True)
                   for pair in (("out", process.stdout), ("err", process.stderr))]
        for reader in readers:
            reader.start()
        while process.poll() is None:
            lowest = min(lowest, available_memory_mb())
            if lowest < RUN_FREE_MB:
                job.terminate_and_confirm()
                raise Blocked(f"BLOCKED: free memory fell to {lowest:.0f} MiB (floor {RUN_FREE_MB})")
            if time.monotonic() - started > SECONDS:
                job.terminate_and_confirm()
                raise Blocked(f"BLOCKED: exceeded {SECONDS} s")
            time.sleep(0.2)
        peak = peak_job_mb(job)
        if job.process_ids():
            job.terminate_and_confirm()
        for reader in readers:
            reader.join(10)
        measures = {"seconds": round(time.monotonic() - started, 1), "peak_job_mib": round(peak, 1),
                    "free_mib_start": round(free), "free_mib_lowest": round(lowest)}
        return process.returncode, output.get("out", ""), output.get("err", ""), measures
    finally:
        job.close()


if __name__ == "__main__":
    try:
        code, out, err, measures = run(sys.argv[1:], os.getcwd())
    except Blocked as blocked:
        print(blocked)
        sys.exit(75)
    sys.stdout.write(out)
    sys.stderr.write(err)
    print(measures)
    sys.exit(code)
