"""TK-01 cross-process control, recovery and diagnostics, with synthetic fixtures only."""

from __future__ import annotations

import ctypes
import hashlib
import json
import os
import sqlite3
import subprocess
import sys
import time
import unittest
from ctypes import wintypes
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from toolkit.batch.processor import BatchError, BatchProcessor, BatchTask, WindowsJob
from toolkit.core.foundation import Config, ResourceProfile

REPOSITORY = Path(__file__).resolve().parents[2]
WAIT_SECONDS = 40
# Long enough that only a delivered control can end the worker before it completes.
ACTIVE_SECONDS = 6.0


def wait_for(predicate, message: str) -> None:
    deadline = time.monotonic() + WAIT_SECONDS
    while not predicate():
        if time.monotonic() > deadline:
            raise AssertionError(message)
        time.sleep(0.02)


def descendants(root: int) -> list[int]:
    """Return the live process ids below ``root`` using the Windows process snapshot."""
    class ENTRY(ctypes.Structure):
        _fields_ = [("dwSize", wintypes.DWORD), ("cntUsage", wintypes.DWORD), ("th32ProcessID", wintypes.DWORD), ("th32DefaultHeapID", ctypes.c_size_t), ("th32ModuleID", wintypes.DWORD), ("cntThreads", wintypes.DWORD), ("th32ParentProcessID", wintypes.DWORD), ("pcPriClassBase", wintypes.LONG), ("dwFlags", wintypes.DWORD), ("szExeFile", wintypes.WCHAR * 260)]
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.CreateToolhelp32Snapshot.restype = wintypes.HANDLE
    kernel32.Process32FirstW.argtypes = kernel32.Process32NextW.argtypes = (wintypes.HANDLE, ctypes.POINTER(ENTRY))
    kernel32.CloseHandle.argtypes = (wintypes.HANDLE,)
    snapshot = kernel32.CreateToolhelp32Snapshot(0x2, 0)
    entry = ENTRY(); entry.dwSize = ctypes.sizeof(ENTRY); children: dict[int, list[int]] = {}
    found = kernel32.Process32FirstW(snapshot, ctypes.byref(entry))
    while found:
        if not entry.szExeFile.lower().startswith("conhost"):
            children.setdefault(entry.th32ParentProcessID, []).append(entry.th32ProcessID)
        found = kernel32.Process32NextW(snapshot, ctypes.byref(entry))
    kernel32.CloseHandle(snapshot)
    result: list[int] = []; queue = [root]
    while queue:
        for child in children.get(queue.pop(), []):
            if child not in result:
                result.append(child); queue.append(child)
    return result


class ProcessHandle:
    """A handle opened while the process is alive, so a reused pid cannot be confused with it."""

    def __init__(self, pid: int) -> None:
        self.kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        self.kernel32.OpenProcess.restype = wintypes.HANDLE
        self.kernel32.WaitForSingleObject.argtypes = (wintypes.HANDLE, wintypes.DWORD)
        self.kernel32.TerminateProcess.argtypes = (wintypes.HANDLE, wintypes.UINT)
        self.kernel32.CloseHandle.argtypes = (wintypes.HANDLE,)
        self.handle = self.kernel32.OpenProcess(0x00100001, False, pid)

    def exited_within(self, seconds: float) -> bool:
        return not self.handle or self.kernel32.WaitForSingleObject(self.handle, int(seconds * 1000)) == 0

    def close(self) -> None:
        if self.handle:
            if not self.exited_within(0):
                self.kernel32.TerminateProcess(self.handle, 1)
            self.kernel32.CloseHandle(self.handle); self.handle = None


class FakeProcess:
    def __init__(self, returncode: int, stdout: str, stderr: str) -> None:
        self.returncode, self.stdout_text, self.stderr_text = returncode, stdout, stderr

    def communicate(self, input: str | None = None, timeout: float | None = None) -> tuple[str, str]:
        return self.stdout_text, self.stderr_text

    def poll(self) -> int:
        return self.returncode


@unittest.skipUnless(os.name == "nt", "TK-01 enforcement requires Windows Job Objects")
class TK01ControlTests(unittest.TestCase):
    def setUp(self) -> None:
        folder = TemporaryDirectory(); self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.settings = {"workspace_root": str(self.root / "workspace"), "original_source_roots": [str(self.root / "sources")], "private_record_roots": [str(self.root / "records")], "allow_workspace_creation": True}
        self.config_path = self.root / "config.json"
        self.config_path.write_text(json.dumps(self.settings), encoding="utf-8")

    def processor(self) -> BatchProcessor:
        return BatchProcessor(Config.from_mapping(self.settings))

    @staticmethod
    def task(identifier: str, **changes: object) -> BatchTask:
        values: dict[str, object] = {"task_id": identifier, "source_hash": "a" * 64, "configuration_hash": "b" * 64, "write_key": identifier, "payload": {"value": 7}}
        values.update(changes)
        return BatchTask(**values)  # type: ignore[arg-type]

    def sleeper(self, identifier: str, seconds: float = ACTIVE_SECONDS) -> BatchTask:
        return self.task(identifier, operation="sleep", payload={"seconds": seconds})

    def query(self, sql: str, *parameters: object) -> list[sqlite3.Row]:
        """Read the store directly: opening a processor is itself one of the behaviours under test."""
        connection = sqlite3.connect(self.root / "workspace" / "cache" / "batch-processor.sqlite3", timeout=30)
        try:
            connection.row_factory = sqlite3.Row
            return connection.execute(sql, parameters).fetchall()
        finally:
            connection.close()

    def status(self, task_id: str) -> str:
        return self.query("SELECT status FROM tasks WHERE task_id=?", task_id)[0]["status"]

    def command(self, name: str, *arguments: str) -> list[str]:
        return [sys.executable, "-B", "-m", "toolkit.interfaces.cli", name, "--config", str(self.config_path), *arguments]

    def cli(self, name: str, *arguments: str) -> tuple[int, dict]:
        completed = subprocess.run(self.command(name, *arguments), cwd=REPOSITORY, capture_output=True, text=True, timeout=WAIT_SECONDS)
        return completed.returncode, json.loads(completed.stdout) if completed.stdout.strip() else {}

    def start_coordinator(self, task_id: str) -> subprocess.Popen:
        coordinator = subprocess.Popen(self.command("batch-run"), cwd=REPOSITORY, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)

        def stop_tree() -> None:
            handles = [ProcessHandle(pid) for pid in descendants(coordinator.pid)] if coordinator.poll() is None else []
            if coordinator.poll() is None:
                coordinator.kill()
            coordinator.communicate(timeout=WAIT_SECONDS)
            for handle in handles:
                handle.close()

        self.addCleanup(stop_tree)
        wait_for(lambda: self.status(task_id) == "RUNNING", "coordinator never claimed the task")
        return coordinator

    def finish(self, coordinator: subprocess.Popen) -> None:
        _, errors = coordinator.communicate(timeout=WAIT_SECONDS)
        self.assertEqual(coordinator.returncode, 0, errors[-600:])

    def assert_checkpoint(self, task_id: str, seconds: float) -> None:
        rows = self.query("SELECT checkpoint_json,checkpoint_hash FROM checkpoints WHERE task_id=?", task_id)
        self.assertEqual(len(rows), 1)
        self.assertEqual(hashlib.sha256(rows[0]["checkpoint_json"].encode("utf-8")).hexdigest(), rows[0]["checkpoint_hash"])
        checkpoint = json.loads(rows[0]["checkpoint_json"])
        self.assertEqual(checkpoint["task_id"], task_id)
        self.assertLess(checkpoint["elapsed_seconds"], seconds)

    def test_status_and_new_instances_do_not_alter_an_active_task(self) -> None:
        self.processor().submit(self.sleeper("live", 30.0))
        coordinator = self.start_coordinator("live")
        code, report = self.cli("batch-status")
        self.assertEqual((code, report["tasks"][0]["status"]), (0, "RUNNING"))
        self.assertEqual(self.processor().store.row("live")["status"], "RUNNING")
        self.assertNotEqual(self.cli("batch-run")[0], 0)
        code, refused = self.cli("batch-unlock")
        self.assertEqual((code, refused.get("error_type")), (2, "BatchError"))
        self.assertEqual(self.status("live"), "RUNNING")
        self.assertNotIn("PARTIAL", [row["new_status"] for row in self.query("SELECT new_status FROM task_history")])
        self.assertEqual(self.cli("batch-cancel", "--id", "live")[0], 0)
        self.finish(coordinator)
        self.assertEqual(self.status("live"), "CANCELLED")

    def test_pause_from_another_process_checkpoints_and_resumes(self) -> None:
        self.processor().submit(self.sleeper("paused"))
        coordinator = self.start_coordinator("paused")
        self.assertEqual(self.cli("batch-pause", "--id", "paused")[0], 0)
        self.finish(coordinator)
        self.assertEqual(self.status("paused"), "PAUSED")
        self.assert_checkpoint("paused", ACTIVE_SECONDS)
        self.assertEqual(self.cli("batch-resume", "--id", "paused")[0], 0)
        self.assertEqual(self.cli("batch-run")[1]["tasks"]["paused"], "COMPLETED")
        self.assert_checkpoint("paused", ACTIVE_SECONDS)

    def test_cancel_from_another_process_checkpoints_and_stops_the_worker(self) -> None:
        self.processor().submit(self.sleeper("cancelled"))
        coordinator = self.start_coordinator("cancelled")
        self.assertEqual(self.cli("batch-cancel", "--id", "cancelled")[0], 0)
        self.finish(coordinator)
        self.assertEqual(self.status("cancelled"), "CANCELLED")
        self.assert_checkpoint("cancelled", ACTIVE_SECONDS)
        self.assertEqual(self.query("SELECT COUNT(*) AS total FROM cache_entries")[0]["total"], 0)

    def test_stop_from_another_process_blocks_until_explicit_resume(self) -> None:
        self.processor().submit(self.sleeper("stopped"))
        coordinator = self.start_coordinator("stopped")
        self.assertEqual(self.cli("batch-stop")[0], 0)
        self.finish(coordinator)
        self.assertEqual(self.status("stopped"), "BLOCKED")
        self.assert_checkpoint("stopped", ACTIVE_SECONDS)
        code, refused = self.cli("batch-run")
        self.assertEqual((code, refused.get("error_type")), (2, "StopRequired"))
        self.assertEqual(self.cli("batch-resume")[0], 0)
        self.assertEqual(self.cli("batch-resume", "--id", "stopped")[0], 0)
        self.assertEqual(self.cli("batch-run")[1]["tasks"]["stopped"], "COMPLETED")

    def test_killed_coordinator_leaves_no_worker_and_needs_explicit_recovery(self) -> None:
        seconds = 12.0
        self.processor().submit(self.sleeper("interrupted", seconds))
        coordinator = self.start_coordinator("interrupted")
        wait_for(lambda: bool(descendants(coordinator.pid)), "worker never started")
        workers = [ProcessHandle(pid) for pid in descendants(coordinator.pid)]
        for worker in workers:
            self.addCleanup(worker.close)
        coordinator.kill(); coordinator.communicate(timeout=WAIT_SECONDS)
        for worker in workers:
            self.assertTrue(worker.exited_within(5), "worker outlived its coordinator")
        wait_for(lambda: self.processor().store.row("interrupted")["status"] == "PARTIAL", "interruption was not recovered")
        recovered = self.processor()
        with self.assertRaises(BatchError):
            recovered.run_ready()
        recovered.unlock_stale_execution()
        self.assertEqual(recovered.run_ready()["interrupted"], "PARTIAL")
        recovered.resume("interrupted")
        self.assertEqual(recovered.run_ready()["interrupted"], "COMPLETED")

    def test_stale_control_does_not_affect_a_later_attempt(self) -> None:
        processor = self.processor(); processor.submit(self.sleeper("stale", 0.3))
        processor.workspace.atomic_json("checkpoints", "controls/stale.json", {"action": "pause", "task_id": "stale"})
        self.assertEqual(processor.run_ready()["stale"], "COMPLETED")

    def test_stop_arriving_while_a_wave_is_claimed_prevents_the_worker(self) -> None:
        processor = self.processor(); processor.submit(self.task("late-stop"))
        original = processor._start_row

        def stop_first(row):
            self.processor().stop()
            return original(row)

        with patch.object(processor, "_start_row", stop_first):
            self.assertEqual(processor.run_ready()["late-stop"], "BLOCKED")
        self.assertFalse((self.root / "workspace" / "converted" / "results" / "late-stop.json").exists())

    def test_cancel_between_eligibility_and_claim_wins(self) -> None:
        processor = self.processor(); processor.submit(self.task("late-cancel"))
        original = processor.store.eligible

        def cancel_after_selection():
            rows = original()
            self.processor().cancel("late-cancel")
            return rows

        with patch.object(processor.store, "eligible", cancel_after_selection):
            self.assertEqual(processor.run_ready()["late-cancel"], "CANCELLED")
        self.assertFalse((self.root / "workspace" / "converted" / "results" / "late-cancel.json").exists())

    def test_failure_cause_is_persisted_and_recovery_is_explicit(self) -> None:
        normal = self.processor()
        limited = BatchProcessor(replace(normal.config, profile=ResourceProfile("synthetic-memory", 25, 64, 1, 1)))
        limited.submit(self.task("memory", operation="allocate_memory", payload={"bytes": 96 * 1024 * 1024, "seconds": 0.05}))
        self.assertEqual(limited.run_until_idle()["memory"], "FAILED")
        error = limited.store.row("memory")["error"]
        self.assertIn("MemoryError", error or "")
        self.assertNotIn(str(self.root).lower(), error.lower())
        self.assertNotIn(str(REPOSITORY).lower(), error.lower())
        self.assertEqual(normal.run_ready()["memory"], "FAILED")
        self.assertEqual(normal.store.row("memory")["attempt"], 1)
        self.assertEqual(self.query("SELECT COUNT(*) AS total FROM cache_entries")[0]["total"], 0)
        self.assertEqual(self.cli("batch-resume", "--id", "memory")[0], 0)
        self.assertEqual(self.status("memory"), "PENDING")
        self.assertEqual(normal.run_ready()["memory"], "COMPLETED")
        self.assertEqual(normal.store.row("memory")["attempt"], 2)
        self.assertIsNone(normal.store.row("memory")["error"])
        self.assertTrue(any("MemoryError" in row["detail"] for row in self.query("SELECT detail FROM task_history")))

    def run_fake_worker(self, process: FakeProcess, task_id: str) -> tuple[BatchProcessor, str]:
        processor = self.processor(); processor.submit(self.task(task_id))
        with patch("toolkit.batch.processor.subprocess.Popen", return_value=process), patch.object(WindowsJob, "assign"):
            return processor, processor.run_ready()[task_id]

    def test_long_traceback_keeps_the_final_cause_without_private_paths(self) -> None:
        private = self.root / "private folder" / "payload.json"
        frames = "".join(f'  File "{private.parent / f"module_{index}.py"}", line {index}, in step_{index}\n    call()\n' for index in range(1, 30))
        stderr = f"Traceback (most recent call last):\n{frames}PermissionError: [WinError 5] Access is denied: {str(private)!r} -> {private}\n"
        processor, state = self.run_fake_worker(FakeProcess(1, "", stderr), "long-trace")
        self.assertEqual(state, "FAILED")
        error = processor.store.row("long-trace")["error"] or ""
        self.assertIn("exit=1", error)
        self.assertIn("PermissionError: [WinError 5] Access is denied", error)
        for private_text in (str(self.root), "private folder", "payload.json"):
            self.assertNotIn(private_text.lower(), error.lower())

    def test_unreadable_or_unverifiable_worker_results_are_rejected(self) -> None:
        processor, state = self.run_fake_worker(FakeProcess(0, "not json", ""), "garbled")
        self.assertEqual(state, "FAILED")
        stale = processor.workspace.child("converted", "results/unverified.json")
        stale.parent.mkdir(parents=True, exist_ok=True); stale.write_text("{}", encoding="utf-8")
        processor, state = self.run_fake_worker(FakeProcess(0, json.dumps({"state": "COMPLETED", "result_hash": "0" * 64}), ""), "unverified")
        self.assertEqual(state, "FAILED")
        self.assertEqual(self.query("SELECT COUNT(*) AS total FROM cache_entries")[0]["total"], 0)

    def test_two_coordinators_started_together_run_the_task_once(self) -> None:
        self.processor().submit(self.sleeper("contended", 2.0))
        options = {"cwd": REPOSITORY, "stdout": subprocess.PIPE, "stderr": subprocess.PIPE, "text": True}
        coordinators = [subprocess.Popen(self.command("batch-run"), **options) for _ in range(2)]
        readers = [subprocess.Popen(self.command("batch-status"), **options) for _ in range(2)]
        for process in coordinators + readers:
            process.communicate(timeout=WAIT_SECONDS)
        self.assertEqual([reader.returncode for reader in readers], [0, 0])
        self.assertIn(0, [process.returncode for process in coordinators])
        self.assertTrue({process.returncode for process in coordinators} <= {0, 2})
        self.assertEqual(self.status("contended"), "COMPLETED")
        transitions = [row["new_status"] for row in self.query("SELECT new_status FROM task_history ORDER BY sequence")]
        self.assertEqual(transitions, ["RUNNING", "COMPLETED"])

    def test_closing_the_job_ends_the_processes_inside_it(self) -> None:
        job = WindowsJob(25, 256, 1)
        process = subprocess.Popen([sys.executable, "-B", "-c", "import time; time.sleep(30)"])
        self.addCleanup(process.wait, WAIT_SECONDS)
        self.addCleanup(process.kill)
        job.assign(process); job.close()
        process.wait(timeout=5)

    def test_worker_does_nothing_without_the_coordinator_start_signal(self) -> None:
        output = self.root / "output.json"
        spec = self.root / "spec.json"
        spec.write_text(json.dumps({"task": {"task_id": "orphan", "module_id": "synthetic", "source_hash": "", "operation": "identity"}, "output": str(output), "control": str(self.root / "control.json")}), encoding="utf-8")
        completed = subprocess.run([sys.executable, "-B", "-m", "toolkit.batch.processor", "--worker", str(spec)], cwd=REPOSITORY, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=WAIT_SECONDS)
        self.assertEqual(completed.returncode, 4)
        self.assertFalse(output.exists())

    def test_recovery_is_refused_for_finished_tasks(self) -> None:
        processor = self.processor(); processor.submit(self.task("done")); processor.run_ready()
        processor.submit(self.task("dropped", payload={"value": 8})); processor.cancel("dropped")
        for task_id in ("done", "dropped"):
            with self.assertRaises(ValueError):
                processor.resume(task_id)


if __name__ == "__main__":
    unittest.main()
