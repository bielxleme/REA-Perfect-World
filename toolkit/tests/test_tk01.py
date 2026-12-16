from __future__ import annotations

import json
import os
import io
from dataclasses import replace
import threading
import time
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from contextlib import redirect_stdout
from unittest.mock import patch

from toolkit.batch.processor import BatchError, BatchProcessor, BatchTask, PathSafetyError, ResourceEnforcementUnavailable, StopRequired
from toolkit.core.foundation import Config, ResourceProfile
from toolkit.interfaces.cli import main as cli_main

ACTIVE_WORKER_JOIN_TIMEOUT_SECONDS = 30


def digest(letter: str) -> str:
    return letter * 64


class TK01Tests(unittest.TestCase):
    def make(self, root: Path, profile: str = "economic", timeout: float | None = None) -> BatchProcessor:
        config = Config.from_mapping({"workspace_root": str(root / "workspace"), "original_source_roots": [str(root / "protected")], "private_record_roots": [str(root / "records")], "resource_profile": profile, "allow_workspace_creation": True})
        return BatchProcessor(config, timeout_seconds_override=timeout)

    @staticmethod
    def task(identifier: str, **changes: object) -> BatchTask:
        values: dict[str, object] = {"task_id": identifier, "source_hash": digest("a"), "configuration_hash": digest("b"), "write_key": identifier, "payload": {"value": 7}}
        values.update(changes)
        return BatchTask(**values)  # type: ignore[arg-type]

    def wait_until_running(self, processor: BatchProcessor, task_id: str) -> None:
        """Synchronize on the persisted state instead of assuming how long a claim takes."""
        deadline = time.monotonic() + ACTIVE_WORKER_JOIN_TIMEOUT_SECONDS
        while processor.store.row(task_id)["status"] != "RUNNING":
            self.assertLess(time.monotonic(), deadline, f"{task_id} never became RUNNING")
            time.sleep(0.01)

    def test_persistence_and_atomic_first_run_then_cache_reuse(self) -> None:
        with TemporaryDirectory() as folder:
            first = self.make(Path(folder)); first.submit(self.task("first")); self.assertEqual(first.run_ready()["first"], "COMPLETED")
            reopened = self.make(Path(folder)); self.assertEqual(reopened.store.row("first")["status"], "COMPLETED")
            reopened.submit(self.task("repeat")); self.assertEqual(reopened.run_ready()["repeat"], "CACHED")

    def test_incremental_changes_and_transitive_invalidation(self) -> None:
        with TemporaryDirectory() as folder:
            processor = self.make(Path(folder))
            processor.submit(self.task("base")); processor.run_ready()
            processor.submit(self.task("dependent", dependencies=("base",))); processor.run_ready()
            self.assertEqual(processor.invalidate("base"), ("base", "dependent"))
            self.assertEqual(processor.store.row("dependent")["status"], "PENDING")
            processor.submit(self.task("changed-source", source_hash=digest("c"))); self.assertEqual(processor.run_until_idle()["changed-source"], "COMPLETED")
            processor.submit(self.task("changed-config", configuration_hash=digest("d"))); self.assertEqual(processor.run_until_idle()["changed-config"], "COMPLETED")
            processor.submit(self.task("changed-module", module_version="0.1.1")); self.assertEqual(processor.run_until_idle()["changed-module"], "COMPLETED")

    def test_missing_and_circular_dependencies_block_safely(self) -> None:
        with TemporaryDirectory() as folder:
            processor = self.make(Path(folder)); processor.submit(self.task("missing", dependencies=("absent",)))
            self.assertEqual(processor.run_ready()["missing"], "BLOCKED")
            processor.submit(self.task("a", dependencies=("b",)))
            with self.assertRaises(ValueError): processor.submit(self.task("b", dependencies=("a",)))

    def test_corrupt_cache_is_not_reused(self) -> None:
        with TemporaryDirectory() as folder:
            processor = self.make(Path(folder)); processor.submit(self.task("good")); processor.run_ready()
            output = Path(processor.store.row("good")["output_path"]); output.write_text("corrupted", encoding="utf-8")
            processor.submit(self.task("after-corruption")); self.assertEqual(processor.run_ready()["after-corruption"], "COMPLETED")

    def test_worker_failure_timeout_and_atomic_rejection(self) -> None:
        with TemporaryDirectory() as folder:
            first = self.make(Path(folder)); first.submit(self.task("failure", operation="fail")); self.assertEqual(first.run_ready()["failure"], "FAILED"); self.assertIn("synthetic isolated failure", first.store.row("failure")["error"])
            processor = self.make(Path(folder), timeout=0.10); processor.submit(self.task("timeout", operation="sleep", payload={"seconds": 30}))
            results = processor.run_until_idle(); self.assertEqual(results["failure"], "FAILED"); self.assertEqual(results["timeout"], "FAILED")
            self.assertFalse((processor.workspace.area("converted") / "results" / "failure.json").exists())
            self.assertFalse((processor.workspace.area("converted") / "results" / "timeout.json").exists())

    def test_pause_cancel_stop_and_explicit_resume(self) -> None:
        with TemporaryDirectory() as folder:
            processor = self.make(Path(folder)); processor.submit(self.task("paused")); processor.pause("paused"); self.assertEqual(processor.store.row("paused")["status"], "PAUSED")
            processor.resume("paused"); self.assertEqual(processor.run_ready()["paused"], "COMPLETED")
            processor.submit(self.task("cancelled")); processor.cancel("cancelled"); self.assertEqual(processor.store.row("cancelled")["status"], "CANCELLED")
            processor.submit(self.task("stopped", payload={"value": 99})); processor.stop()
            with self.assertRaises(StopRequired): processor.run_ready()
            processor.resume(); self.assertEqual(processor.run_ready()["stopped"], "COMPLETED")

    def test_safe_active_pause_and_recovery_requires_explicit_resume(self) -> None:
        with TemporaryDirectory() as folder:
            processor = self.make(Path(folder)); processor.submit(self.task("active", operation="sleep", payload={"seconds": 5.0}))
            runner = threading.Thread(target=processor.run_ready); runner.start(); self.wait_until_running(processor, "active"); processor.pause("active"); runner.join(timeout=ACTIVE_WORKER_JOIN_TIMEOUT_SECONDS); self.assertFalse(runner.is_alive(), "active worker did not finish before workspace cleanup")
            self.assertEqual(processor.store.row("active")["status"], "PAUSED")
            processor.resume("active"); self.assertEqual(processor.run_ready()["active"], "COMPLETED")
            processor.submit(self.task("interrupted")); processor.store.transition("interrupted", "RUNNING", "synthetic coordinator interruption")
            reopened = self.make(Path(folder)); self.assertEqual(reopened.store.row("interrupted")["status"], "PARTIAL")
            self.assertEqual(reopened.run_ready()["interrupted"], "PARTIAL")
            reopened.resume("interrupted"); state = reopened.run_ready()["interrupted"]; self.assertEqual(state, "COMPLETED", reopened.store.row("interrupted")["error"])

    def test_concurrency_write_conflict_and_priority(self) -> None:
        with TemporaryDirectory() as folder:
            processor = self.make(Path(folder), profile="balanced")
            processor.submit(self.task("high", priority=10, operation="sleep", payload={"seconds": 0.1}, write_key="shared"))
            processor.submit(self.task("conflict", priority=1, operation="sleep", payload={"seconds": 0.1, "value": 8}, write_key="shared"))
            first = processor.run_ready(); self.assertEqual(first["high"], "COMPLETED"); self.assertEqual(first["conflict"], "PENDING")
            second = processor.run_ready(); self.assertEqual(second["conflict"], "COMPLETED")

    def test_output_protection_and_deterministic_results(self) -> None:
        with TemporaryDirectory() as folder:
            first = self.make(Path(folder) / "one"); second = self.make(Path(folder) / "two")
            first.submit(self.task("one")); second.submit(self.task("two")); first.run_ready(); second.run_ready()
            one = json.loads(Path(first.store.row("one")["output_path"]).read_text(encoding="utf-8")); two = json.loads(Path(second.store.row("two")["output_path"]).read_text(encoding="utf-8"))
            one["task_id"] = "same"; two["task_id"] = "same"; self.assertEqual(one, two)
            with self.assertRaises(PathSafetyError): first.workspace.child("converted", "../escape.json")

    def test_workspace_rejects_link_or_reparse_component_when_available(self) -> None:
        with TemporaryDirectory() as folder:
            root = Path(folder); processor = self.make(root); target = root / "link-target"; target.mkdir()
            link = processor.config.workspace_root / "converted"
            try:
                os.symlink(target, link, target_is_directory=True)
            except OSError as error:
                self.skipTest(f"link/reparse fixture unavailable in this session: {error}")
            with self.assertRaises(PathSafetyError): processor.workspace.child("converted", "result.json")

    def test_native_cpu_and_memory_limits_on_synthetic_workers(self) -> None:
        with TemporaryDirectory() as folder:
            root = Path(folder); configured = self.make(root)
            cpu_limited = BatchProcessor(replace(configured.config, profile=ResourceProfile("synthetic-cpu", 25, 256, 4, 1)))
            for number in range(4):
                cpu_limited.submit(self.task(f"cpu-{number}", operation="busy_cpu", payload={"seconds": 2.0}, write_key=f"cpu-{number}"))
            states = cpu_limited.run_until_idle()
            self.assertTrue(all(states[f"cpu-{number}"] == "COMPLETED" for number in range(4)))
            observed_cpu = sum(json.loads(Path(cpu_limited.store.row(f"cpu-{number}")["output_path"]).read_text(encoding="utf-8"))["worker_cpu_seconds"] for number in range(4))
            aggregate_budget = 2.0 * max(1, os.cpu_count() or 1) * 0.25
            self.assertLess(observed_cpu, aggregate_budget * 1.35)
            memory_limited = BatchProcessor(replace(configured.config, profile=ResourceProfile("synthetic-memory", 25, 64, 1, 1)))
            memory_limited.submit(self.task("memory", payload={"bytes": 96 * 1024 * 1024, "seconds": 0.05}, operation="allocate_memory"))
            self.assertEqual(memory_limited.run_until_idle()["memory"], "FAILED")

    def test_cli_batch_controls_and_profile_change(self) -> None:
        with TemporaryDirectory() as folder:
            root = Path(folder); config = root / "config.json"
            config.write_text(json.dumps({"workspace_root": str(root / "workspace"), "original_source_roots": [str(root / "sources")], "private_record_roots": [str(root / "records")], "allow_workspace_creation": True}), encoding="utf-8")
            def invoke(*arguments: str) -> tuple[int, dict]:
                stream = io.StringIO()
                with patch("sys.argv", ["rea-toolkit", *arguments]), redirect_stdout(stream): code = cli_main()
                return code, json.loads(stream.getvalue())
            code, _ = invoke("batch-submit", "--config", str(config), "--id", "cli", "--source-hash", digest("a"), "--configuration-hash", digest("b")); self.assertEqual(code, 0)
            self.assertEqual(invoke("batch-status", "--config", str(config))[1]["tasks"][0]["status"], "PENDING")
            code, run = invoke("batch-run", "--config", str(config), "--until-idle"); self.assertEqual(code, 0); self.assertEqual(run["tasks"]["cli"], "COMPLETED")
            code, cache = invoke("batch-cache", "--config", str(config)); self.assertEqual(code, 0); self.assertEqual(len(cache["entries"]), 1)
            code, _ = invoke("batch-submit", "--config", str(config), "--id", "held", "--source-hash", digest("c"), "--configuration-hash", digest("b")); self.assertEqual(code, 0)
            self.assertEqual(invoke("batch-pause", "--config", str(config), "--id", "held")[0], 0); self.assertEqual(invoke("batch-resume", "--config", str(config), "--id", "held")[0], 0)
            code, _ = invoke("batch-submit", "--config", str(config), "--id", "cancel", "--source-hash", digest("d"), "--configuration-hash", digest("b")); self.assertEqual(code, 0)
            self.assertEqual(invoke("batch-cancel", "--config", str(config), "--id", "cancel")[0], 0)
            self.assertEqual(invoke("batch-checkpoints", "--config", str(config), "--id", "held")[0], 0); self.assertEqual(invoke("batch-recover", "--config", str(config))[0], 0)
            self.assertEqual(invoke("batch-stop", "--config", str(config))[0], 0); self.assertEqual(invoke("batch-resume", "--config", str(config))[0], 0)
            self.assertEqual(invoke("batch-unlock", "--config", str(config))[0], 0)
            code, profile = invoke("batch-set-profile", "--config", str(config), "--profile", "balanced"); self.assertEqual(code, 0); self.assertEqual(profile["profile"], "balanced")
            self.assertEqual(invoke("batch-profiles", "--config", str(config))[1]["active"], "balanced")
            self.assertTrue(invoke("batch-demo")[1]["synthetic_only"])

    def test_workspace_execution_lock_blocks_second_coordinator(self) -> None:
        with TemporaryDirectory() as folder:
            first = self.make(Path(folder)); second = self.make(Path(folder)); first.submit(self.task("long", operation="sleep", payload={"seconds": 3.0}))
            runner = threading.Thread(target=first.run_ready); runner.start(); self.wait_until_running(first, "long")
            with self.assertRaises(BatchError): second.run_ready()
            runner.join(timeout=ACTIVE_WORKER_JOIN_TIMEOUT_SECONDS); self.assertFalse(runner.is_alive(), "worker did not finish before workspace cleanup"); self.assertEqual(first.store.row("long")["status"], "COMPLETED")
            self.assertFalse(first.workspace.execution_lock_path().exists())

    def test_stop_persists_and_active_cancel_leaves_checkpoint(self) -> None:
        with TemporaryDirectory() as folder:
            processor = self.make(Path(folder)); processor.submit(self.task("active-cancel", operation="sleep", payload={"seconds": 30.0}))
            runner = threading.Thread(target=processor.run_ready); runner.start(); self.wait_until_running(processor, "active-cancel"); processor.cancel("active-cancel"); runner.join(timeout=ACTIVE_WORKER_JOIN_TIMEOUT_SECONDS); self.assertFalse(runner.is_alive(), "active worker did not finish before workspace cleanup")
            self.assertEqual(processor.store.row("active-cancel")["status"], "CANCELLED")
            with processor.store.connect() as db: self.assertEqual(db.execute("SELECT COUNT(*) AS count FROM checkpoints WHERE task_id='active-cancel'").fetchone()["count"], 1)
            processor.stop(); reopened = self.make(Path(folder)); self.assertTrue(reopened.store.stopped())
            with self.assertRaises(StopRequired): reopened.run_ready()
            reopened.resume(); self.assertFalse(reopened.store.stopped())

    def test_job_object_failure_blocks_affected_wave(self) -> None:
        with TemporaryDirectory() as folder:
            processor = self.make(Path(folder)); processor.submit(self.task("blocked-job"))
            with patch("toolkit.batch.processor.WindowsJob", side_effect=ResourceEnforcementUnavailable("synthetic unavailable")):
                self.assertEqual(processor.run_ready()["blocked-job"], "BLOCKED")


if __name__ == "__main__":
    unittest.main()
