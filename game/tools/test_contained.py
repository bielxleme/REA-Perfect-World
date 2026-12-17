"""Testes do supervisor contido (LOTE-038). Uso: python -I -B game/tools/test_contained.py

Cada caso roda filhos reais em um Job Object com um perfil reduzido (64 MiB, 2 processos, 20 s),
mais apertado que o Econômico, e confere que o fim de cada processo foi comprovado.
"""
import os
import sys
import unittest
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
            _, processes, memory, _, rate = job._applied_limits()
            self.assertEqual((processes, memory, rate), (8, 480 * 1024 * 1024, 2500))
        finally:
            job.close()


if __name__ == "__main__":
    unittest.main(verbosity=2)
