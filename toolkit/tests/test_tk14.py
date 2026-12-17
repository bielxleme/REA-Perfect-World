"""LOTE-034-R2: worker containment, profile, versions, cache identity and preserved restrictions.

Synthetic data only.  The venv scenarios create an empty environment (no pip, nothing installed).
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
import venv
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

from toolkit.batch import processor as processor_module
from toolkit.batch.processor import BatchProcessor, BatchTask, ResourceEnforcementUnavailable, WindowsJob
from toolkit.conversion import data_converter
from toolkit.core.foundation import CONTRACT_VERSION, PROFILES, SCHEMA_VERSION, TOOLKIT_VERSION, Config
from toolkit.extraction import aipolicy, domains, elements, extradrops, gshop, npcgen, paths, tasks, territories
from toolkit.tests.test_tk01_control import ProcessHandle, descendants, wait_for
from toolkit.tests.test_tk13 import CATALOGS, catalog_document
from toolkit.validation.resource_validator import ResourceValidator

REPOSITORY = Path(__file__).resolve().parents[2]

# Runs inside the interpreter under test.  argv: scenario, workspace root.
DRIVER = r"""
import json, os, sys, time
sys.path.insert(0, os.getcwd())
from toolkit.batch import processor as module
from toolkit.core.foundation import Config

scenario, root = sys.argv[1], sys.argv[2]
report = {"coordinator_pid": os.getpid()}
config = Config.from_mapping({"workspace_root": root + "/workspace", "original_source_roots": [root + "/sources"],
                              "private_record_roots": [root + "/records"], "allow_workspace_creation": True})
assign, ready, ids, launched = module.WindowsJob.assign, module._ready_process_id, module.WindowsJob.process_ids, []

def slow_assign(job, process):
    if scenario == "window":  # stay between creation and assignment until the test ends this process
        print(json.dumps({**report, "suspended_pid": process.pid}), flush=True)
        time.sleep(60.0)
    time.sleep(1.0)  # ample time for an unsuspended worker to run outside the job
    launched.append(process.pid)
    assign(job, process)

def recorded_ready(process):
    report["interpreter_pid"] = ready(process)
    return report["interpreter_pid"]

def recorded_ids(job):
    found = ids(job)
    report["job_pids"] = sorted(found)
    return found

module.WindowsJob.assign, module._ready_process_id = slow_assign, recorded_ready
module.WindowsJob.process_ids = recorded_ids

batch = module.BatchProcessor(config, timeout_seconds_override=4.0 if scenario == "timeout" else None)
batch.submit(module.BatchTask("one", operation="sleep", payload={"seconds": 0.0 if scenario == "run" else 30.0}))
if scenario == "hold":
    print(json.dumps(report), flush=True)
report["state"] = batch.run_ready()["one"]
report["error"] = batch.store.row("one")["error"]
report["launched_pid"] = launched[0] if launched else None
print(json.dumps(report), flush=True)
"""

# A process inside a job starts a grandchild and reports whether that was possible.
SPAWNER = r"""
import json, subprocess, sys
sys.stdin.readline()
try:
    child = subprocess.Popen([sys._base_executable, "-B", "-c", "import os,sys; print(os.getpid(), flush=True); sys.stdin.readline()"],
                             stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
    line = child.stdout.readline()
    print(json.dumps({"grandchild": int(line)} if line.strip() else {"refused": "no output"}), flush=True)
except OSError as error:
    print(json.dumps({"refused": type(error).__name__}), flush=True)
sys.stdin.readline()
"""


@unittest.skipUnless(os.name == "nt", "TK-01 enforcement requires Windows Job Objects")
class Containment(unittest.TestCase):
    def setUp(self) -> None:
        folder = tempfile.TemporaryDirectory(); self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)

    def processor(self, name: str = "main") -> BatchProcessor:
        root = self.root / name
        root.mkdir(exist_ok=True)
        return BatchProcessor(Config.from_mapping({
            "workspace_root": str(root / "workspace"), "original_source_roots": [str(root / "sources")],
            "private_record_roots": [str(root / "records")], "allow_workspace_creation": True}))

    def assert_blocked(self, message: str, name: str = "main") -> None:
        processor = self.processor(name)
        processor.submit(BatchTask("blocked", payload={"value": 1}))
        self.assertEqual(processor.run_ready()["blocked"], "BLOCKED")
        self.assertIn(message, processor.store.row("blocked")["error"])
        self.assertFalse((self.root / name / "workspace" / "converted" / "results" / "blocked.json").exists())

    def test_worker_is_assigned_while_suspended_and_resumed_only_afterwards(self) -> None:
        order: list[str] = []
        assign, resume = WindowsJob.assign, processor_module._resume_suspended

        def recorded_assign(job, process):
            order.append("assign"); assign(job, process)

        def recorded_resume(pid):
            order.append("resume"); resume(pid)

        processor = self.processor(); processor.submit(BatchTask("ordered", payload={"value": 1}))
        with patch.object(WindowsJob, "assign", recorded_assign), \
                patch.object(processor_module, "_resume_suspended", recorded_resume):
            self.assertEqual(processor.run_ready()["ordered"], "COMPLETED")
        self.assertEqual(order, ["assign", "resume"])

    def test_unproven_containment_blocks_before_any_work(self) -> None:
        def refuse(*_):
            raise ResourceEnforcementUnavailable("synthetic refusal")

        cases = (("assignment", patch.object(WindowsJob, "assign", refuse), "synthetic refusal"),
                 ("membership", patch.object(WindowsJob, "holds", lambda *_: False), "not inside"),
                 ("resume", patch.object(processor_module, "_resume_suspended", refuse), "synthetic refusal"),
                 ("readiness", patch.object(processor_module, "_ready_process_id", lambda *_: None), "did not report"),
                 ("interpreter", patch.object(WindowsJob, "process_ids", lambda *_: set()), "interpreter is not inside"))
        for name, broken, message in cases:
            with self.subTest(name), broken:
                self.assert_blocked(message, name)

    def test_limits_that_differ_from_the_request_are_refused(self) -> None:
        original = WindowsJob._query

        def tampered(job, kind, structure):
            original(job, kind, structure)
            if kind == WindowsJob.JOB_OBJECT_EXTENDED_LIMIT_INFORMATION:
                structure.JobMemoryLimit += 4096

        with patch.object(WindowsJob, "_query", tampered), self.assertRaises(ResourceEnforcementUnavailable):
            WindowsJob(25, 512, 1)

    def test_process_ceiling_is_enforced(self) -> None:
        processor = self.processor()
        processor.config = replace(processor.config, profile=replace(processor.config.profile, max_tasks=9))
        processor.submit(BatchTask("blocked", payload={"value": 1}))
        self.assertEqual(processor.run_ready()["blocked"], "BLOCKED")
        self.assertIn("profile allows 8", processor.store.row("blocked")["error"])

    def test_a_coordinator_ending_before_assignment_leaves_no_suspended_worker(self) -> None:
        coordinator = subprocess.Popen([sys.executable, "-B", "-c", DRIVER, "window", str(self.root)], cwd=REPOSITORY,
                                       stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
        self.addCleanup(coordinator.communicate, None, 30)
        self.addCleanup(coordinator.kill)
        report = json.loads(coordinator.stdout.readline())
        worker = ProcessHandle(report["suspended_pid"]); self.addCleanup(worker.close)
        self.assertFalse(worker.exited_within(0.5))
        coordinator.kill()
        self.assertTrue(worker.exited_within(5), "suspended worker was orphaned")

    def test_memory_floor_blocks_the_start(self) -> None:
        with patch.object(processor_module, "available_memory_mb", lambda: 2047.0):
            self.assert_blocked("start floor")

    def test_memory_floor_ends_a_running_worker(self) -> None:
        processor = self.processor(); processor.submit(BatchTask("low", operation="sleep", payload={"seconds": 30.0}))
        running = []
        launch = BatchProcessor._launch_contained

        def recorded_launch(*arguments):
            process = launch(*arguments)
            running.append(process)
            return process

        with patch.object(BatchProcessor, "_launch_contained", recorded_launch), \
                patch.object(processor_module, "available_memory_mb", lambda: 100.0 if running else 4096.0):
            self.assertEqual(processor.run_ready()["low"], "FAILED")
        self.assertIn("run floor", processor.store.row("low")["error"])

    def spawn_inside_job(self, limit: int) -> tuple[WindowsJob, dict]:
        job = WindowsJob(25, 512, limit)
        process = subprocess.Popen([sys._base_executable, "-B", "-c", SPAWNER], stdin=subprocess.PIPE,
                                   stdout=subprocess.PIPE, text=True, creationflags=processor_module.CREATE_SUSPENDED)
        self.addCleanup(process.communicate, None, 30)
        self.addCleanup(job.close)
        job.assign(process)
        processor_module._resume_suspended(process.pid)
        process.stdin.write("go\n"); process.stdin.flush()
        return job, json.loads(process.stdout.readline())

    def test_a_subprocess_beyond_the_wave_allowance_is_refused(self) -> None:
        _, answer = self.spawn_inside_job(1)
        self.assertIn("refused", answer)

    def test_a_permitted_subprocess_stays_in_the_job_and_ends_with_it(self) -> None:
        job, answer = self.spawn_inside_job(2)
        self.assertIn(answer["grandchild"], job.process_ids())
        grandchild = ProcessHandle(answer["grandchild"]); self.addCleanup(grandchild.close)
        job.close()
        self.assertTrue(grandchild.exited_within(5), "subprocess outlived the job")


@unittest.skipUnless(os.name == "nt", "venv launcher behaviour is specific to Windows")
class VenvCoordinator(unittest.TestCase):
    """The coordinator runs under a venv, where ``sys.executable`` is a launcher."""

    @classmethod
    def setUpClass(cls) -> None:
        folder = tempfile.TemporaryDirectory(); cls.addClassCleanup(folder.cleanup)
        venv.EnvBuilder(with_pip=False).create(folder.name)
        cls.python = str(Path(folder.name) / "Scripts" / "python.exe")

    def setUp(self) -> None:
        folder = tempfile.TemporaryDirectory(); self.addCleanup(folder.cleanup)
        self.root = folder.name

    def command(self, scenario: str) -> list[str]:
        return [self.python, "-B", "-c", DRIVER, scenario, self.root]

    def report(self, scenario: str) -> dict:
        completed = subprocess.run(self.command(scenario), cwd=REPOSITORY, capture_output=True, text=True, timeout=90)
        self.assertEqual(completed.returncode, 0, completed.stderr[-600:])
        return json.loads(completed.stdout.splitlines()[-1])

    def test_interpreter_is_contained_before_work(self) -> None:
        report = self.report("run")
        self.assertEqual(report["state"], "COMPLETED", report["error"])
        self.assertEqual(report["interpreter_pid"], report["launched_pid"], "the worker must not go through a launcher")
        self.assertEqual(report["job_pids"], [report["interpreter_pid"]])

    def test_timeout_leaves_no_interpreter_behind(self) -> None:
        report = self.report("timeout")
        self.assertEqual(report["state"], "FAILED", report["error"])
        self.assertIn("timeout", report["error"])
        survivor = ProcessHandle(report["interpreter_pid"]); self.addCleanup(survivor.close)
        self.assertTrue(survivor.exited_within(5), "worker interpreter outlived its timeout")

    def test_killed_coordinator_interpreter_leaves_no_worker(self) -> None:
        launcher = subprocess.Popen(self.command("hold"), cwd=REPOSITORY, stdout=subprocess.PIPE,
                                    stderr=subprocess.DEVNULL, text=True)
        self.addCleanup(launcher.communicate, None, 30)
        self.addCleanup(launcher.kill)
        pid = json.loads(launcher.stdout.readline())["coordinator_pid"]
        self.assertNotEqual(pid, launcher.pid)
        coordinator = ProcessHandle(pid); self.addCleanup(coordinator.close)
        try:
            wait_for(lambda: bool(descendants(pid)), "worker never started")
        except AssertionError:  # show why: a refused wave reports its state and reason before exiting
            self.fail("worker never started; coordinator reported: " + launcher.communicate(timeout=60)[0])
        workers = [ProcessHandle(child) for child in descendants(pid)]
        for worker in workers:
            self.addCleanup(worker.close)
        coordinator.close()  # terminates the coordinator interpreter itself, not only its launcher
        for worker in workers:
            self.assertTrue(worker.exited_within(5), "worker outlived its coordinator")


class ProfileVersionsAndCache(unittest.TestCase):
    def test_economic_profile(self) -> None:
        profile = PROFILES["economic"]
        self.assertEqual((profile.cpu_percent, profile.worker_memory_mb, profile.timeout_minutes * 60, profile.max_tasks,
                          profile.max_processes, profile.min_free_start_mb, profile.min_free_run_mb),
                         (25, 512, 900, 1, 8, 2048, 1024))

    def test_component_versions_and_unchanged_contracts(self) -> None:
        self.assertEqual((TOOLKIT_VERSION, processor_module.PROCESSOR_VERSION, data_converter.CONVERTER_VERSION,
                          ResourceValidator.implementation_version), ("0.1.0", "0.2.0", "0.12.0", "0.2.0"))
        extractors = (elements, gshop, npcgen, aipolicy, tasks, extradrops, paths, territories, domains)
        self.assertEqual([module.EXTRACTOR_VERSION for module in extractors],
                         ["0.5.0", "0.1.0", "0.3.0", "0.2.0", "0.2.0", "0.2.0", "0.2.0", "0.2.0", "0.2.0"])
        self.assertEqual((CONTRACT_VERSION, SCHEMA_VERSION), ("0.1", "0.1"))

    @unittest.skipUnless(os.name == "nt", "TK-01 enforcement requires Windows Job Objects")
    def test_cached_result_of_another_converter_version_is_not_reused(self) -> None:
        payload = {"configuration": {}, "source": {
            "source_scope": "synthetic", "format": "json-ir", "category": "experience_progression",
            "classification": "PARTIAL",
            "records": [{"original_id": "level:1", "index": 1, "known": {"experience": 1}, "unknown": {}}]}}
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            processor = BatchProcessor(Config.from_mapping({
                "workspace_root": str(root / "workspace"), "original_source_roots": [str(root / "sources")],
                "private_record_roots": [str(root / "records")], "allow_workspace_creation": True}))

            def run(name: str) -> str:
                processor.submit(BatchTask(name, operation="data_convert", payload=payload, write_key=name))
                return processor.run_ready()[name]

            self.assertEqual((run("first"), run("same")), ("COMPLETED", "CACHED"))
            with patch.object(data_converter, "CONVERTER_VERSION", "0.11.0"):
                self.assertEqual(run("older"), "COMPLETED")
            self.assertEqual(processor.store.row("first")["status"], "COMPLETED")


def _set(path: tuple, value: object):
    def mutate(document: dict) -> None:
        target = document
        for key in path[:-1]:
            target = target[key]
        target[path[-1]] = value
    return mutate


def _drop(path: tuple):
    def mutate(document: dict) -> None:
        target = document
        for key in path[:-1]:
            target = target[key]
        del target[path[-1]]
    return mutate


class RestrictionsOfTheRemovedValidators(unittest.TestCase):
    """Every rule the hand-written checks enforced before R1 is still enforced by the schemas."""

    RECORD = ("records", 0)

    def test_converted_envelope_and_records(self) -> None:
        known = self.RECORD + ("known",)
        shared = [_set(("contract_version",), "0.2"), _set(("schema_version",), "0.2"), _set(("ir_type",), "other"),
                  _set(("classification",), "EXPERIMENTAL"), _set(("result_hash",), "x"), _set(("result_hash",), None),
                  _set(("records",), []), _set(("records",), {}), _drop(self.RECORD + ("original_id",)),
                  _drop(self.RECORD + ("known",)), _drop(self.RECORD + ("unknown",)),
                  _set(self.RECORD + ("original_id",), ""), _set(self.RECORD + ("index",), True),
                  _set(known + ("references", "state"), "RESOLVED"), _drop(self.RECORD + ("unknown_available",)),
                  _set(self.RECORD + ("unknown_available",), 1)]
        segmented = [_set(self.RECORD + ("original_id",), "x:1"), _set(self.RECORD + ("index",), 0),
                     _set(known + ("layout_version",), 999), _set(known + ("structural_type",), "OTHER")]
        region = [_set(known + ("source_index",), -1), _set(known + ("region_kind",), ""),
                  _set(known + ("source_offset",), -1), _set(known + ("source_size",), 0),
                  _set(known + ("source_size",), True), _set(self.RECORD + ("unknown",), []),
                  _set(("provenance",), []), _set(("limitations",), {})]
        for name, (validator, error) in CATALOGS.items():
            validator(catalog_document(name))
            for number, mutate in enumerate(shared + (region if name == "npcgen" else segmented)):
                document = catalog_document(name)
                mutate(document)
                with self.subTest(name=name, case=number), self.assertRaises(error):
                    validator(document)

    def test_extraction_envelope_header(self) -> None:
        for name, (validator, error) in CATALOGS.items():
            record = catalog_document(name)["records"][0]
            envelope = {"source_scope": "synthetic", "format": "json-ir", "category": f"{name}_catalog",
                        "classification": "EXPERIMENTAL", "records": [record]}
            validator(envelope)
            for key, value in (("source_scope", "private"), ("format", "xml"), ("category", "other"),
                               ("classification", ""), ("records", {})):
                with self.subTest(name=name, key=key), self.assertRaises(error):
                    validator({**envelope, key: value})
            with self.subTest(name=name, key="neither envelope"), self.assertRaises(error):
                validator({"records": [record]})

    def test_converter_still_requires_real_integers_for_binary_fields(self) -> None:
        for known in ({"original_id": 1.0, "type_or_parameter_metadata": 1, "arguments": [1, 2, 3]},
                      {"original_id": 1, "type_or_parameter_metadata": 1, "arguments": [1.0, 2, 3]}):
            raw = {"source_scope": "synthetic", "format": "json-ir", "category": "equipment_addon",
                   "classification": "PARTIAL",
                   "records": [{"original_id": "equipment_addon:1", "index": 1, "known": known, "unknown": {}}]}
            with self.subTest(known=known), self.assertRaises(data_converter.ConversionError):
                data_converter.DataConverter().convert(raw, source_hash="a" * 64)


if __name__ == "__main__":
    unittest.main()
