"""LOTE-034-R2/R3: containment, termination, monitoring, profile, versions, cache and restrictions.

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
from toolkit.batch.contained_process import ContainedProcess
from toolkit.batch.processor import (BatchProcessor, BatchTask, ContainmentFailure, ResourceEnforcementUnavailable,
                                     WindowsJob, contain_coordinator)
from toolkit.conversion import data_converter
from toolkit.core.foundation import CONTRACT_VERSION, PROFILES, SCHEMA_VERSION, TOOLKIT_VERSION, Config
from toolkit.extraction import aipolicy, domains, elements, extradrops, gshop, npcgen, paths, tasks, territories
from toolkit.tests.test_tk01_control import ProcessHandle, descendants, wait_for
from toolkit.tests.test_tk13 import CATALOGS, catalog_document
from toolkit.validation.resource_validator import ResourceValidator

REPOSITORY = Path(__file__).resolve().parents[2]

# Runs inside the coordinator under test.  argv: scenario, workspace root.
DRIVER = r"""
import json, os, subprocess, sys, time
sys.path.insert(0, os.getcwd())
from toolkit.batch import processor as module
from toolkit.core.foundation import Config

scenario, root = sys.argv[1], sys.argv[2]
report = {"coordinator_pid": os.getpid()}
config = Config.from_mapping({"workspace_root": root + "/workspace", "original_source_roots": [root + "/sources"],
                              "private_record_roots": [root + "/records"], "allow_workspace_creation": True})
holds, ready, launch = module.WindowsJob.holds, module._ready_process_id, module.BatchProcessor._launch_contained

def paused_holds(job, process):
    if scenario == "window":  # the first thing after creation; stay there until the test ends this process
        print(json.dumps({**report, "created_pid": process.pid}), flush=True)
        time.sleep(60.0)
    return holds(job, process)

def recorded_ready(process):
    report["interpreter_pid"] = ready(process)
    return report["interpreter_pid"]

def recorded_launch(processor, spec_path, job):
    process = launch(processor, spec_path, job)
    coordinator = module.contain_coordinator()
    report["launched_pid"] = process.pid
    report["wave_pids"] = sorted(job.process_ids())
    report["coordinator_pids"] = sorted(coordinator.process_ids())
    report["coordinator_limits"] = list(coordinator._applied_limits())
    return process

module.WindowsJob.holds, module._ready_process_id = paused_holds, recorded_ready
module.BatchProcessor._launch_contained = recorded_launch

batch = module.BatchProcessor(config, timeout_seconds_override=4.0 if scenario == "timeout" else None)
quick = scenario in ("run", "unrelated")
batch.submit(module.BatchTask("one", operation="sleep", payload={"seconds": 0.0 if quick else 30.0}))
if scenario == "hold":
    print(json.dumps(report), flush=True)
report["state"] = batch.run_ready()["one"]
report["error"] = batch.store.row("one")["error"]
if scenario == "unrelated":  # a subprocess that has nothing to do with the toolkit, left running on exit
    quiet = {"stdin": subprocess.DEVNULL, "stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL}
    other = subprocess.Popen([sys._base_executable, "-B", "-c", "import time; time.sleep(30)"], **quiet)
    report["unrelated_pid"] = other.pid
    report["unrelated_in_coordinator_job"] = other.pid in module.contain_coordinator().process_ids()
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

ECONOMIC_LIMITS = (512 * 1024 * 1024, 5, 2500)  # job memory, CPU control flags, CPU rate


class WorkspaceCase(unittest.TestCase):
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

    def recording_workers(self) -> list[ProcessHandle]:
        """Keep a handle of every worker launched while the patch is active."""
        workers: list[ProcessHandle] = []
        launch = BatchProcessor._launch_contained

        def recorded(*arguments):
            process = launch(*arguments)
            workers.append(ProcessHandle(process.pid))
            self.addCleanup(workers[-1].close)
            return process

        patcher = patch.object(BatchProcessor, "_launch_contained", recorded)
        patcher.start(); self.addCleanup(patcher.stop)
        return workers

    def spawn_inside_job(self, limit: int) -> tuple[WindowsJob, ContainedProcess, dict]:
        job = WindowsJob(25, 512, limit)
        process = ContainedProcess([sys._base_executable, "-B", "-c", SPAWNER], cwd=REPOSITORY, job_handles=(job.handle,))
        self.addCleanup(process.communicate, None, 30)
        self.addCleanup(job.close)
        process.stdin.write("go\n"); process.stdin.flush()
        return job, process, json.loads(process.stdout.readline())


@unittest.skipUnless(os.name == "nt", "TK-01 enforcement requires Windows Job Objects")
class Containment(WorkspaceCase):
    def test_worker_is_born_inside_both_jobs(self) -> None:
        seen: list[tuple[bool, bool]] = []
        holds = WindowsJob.holds

        def checked(job, process):  # called right after creation, before anything is exchanged
            seen.append((process.pid in job.process_ids(), process.pid in contain_coordinator().process_ids()))
            return holds(job, process)

        processor = self.processor(); processor.submit(BatchTask("born", payload={"value": 1}))
        with patch.object(WindowsJob, "holds", checked):
            self.assertEqual(processor.run_ready()["born"], "COMPLETED")
        self.assertEqual(seen, [(True, True)])

    def test_the_wave_adds_no_cpu_rate_of_its_own_and_stays_under_the_coordinator(self) -> None:
        waves: list[tuple] = []
        launch = BatchProcessor._launch_contained

        def inspected(processor_, spec_path, job):
            process = launch(processor_, spec_path, job)
            waves.append((job._applied_limits()[2:], contain_coordinator()._applied_limits()[2:]))
            return process

        processor = self.processor(); processor.submit(BatchTask("ceiling", payload={"value": 1}))
        with patch.object(BatchProcessor, "_launch_contained", inspected):
            self.assertEqual(processor.run_ready()["ceiling"], "COMPLETED")
        self.assertEqual(waves, [((512 * 1024 * 1024, 0, 0), ECONOMIC_LIMITS)])

    def test_nested_jobs_share_the_outer_memory_limit(self) -> None:
        outer, inner = WindowsJob(None, 128), WindowsJob(None, 512, 1)
        self.addCleanup(outer.close); self.addCleanup(inner.close)
        code = "bytearray(200 * 1024 * 1024); print('allocated')"
        process = ContainedProcess([sys._base_executable, "-B", "-c", code], cwd=REPOSITORY,
                                   job_handles=(outer.handle, inner.handle))
        output, errors = process.communicate(timeout=30)
        self.assertNotIn("allocated", output)
        self.assertIn("MemoryError", errors)

    def test_unproven_containment_blocks_before_any_work(self) -> None:
        def refuse(*_, **__):
            raise ResourceEnforcementUnavailable("synthetic refusal")

        def cannot_create(*_, **__):
            raise OSError("synthetic creation failure")

        process_ids = WindowsJob.process_ids

        def empty_wave(job):
            breakaway = job._requested[0] & WindowsJob.JOB_OBJECT_LIMIT_SILENT_BREAKAWAY_OK
            return process_ids(job) if breakaway else set()

        cases = (("creation", patch.object(processor_module, "ContainedProcess", cannot_create), "could not be created"),
                 ("membership", patch.object(WindowsJob, "holds", lambda *_: False), "not inside"),
                 ("readiness", patch.object(processor_module, "_ready_process_id", lambda *_: None), "did not report"),
                 ("interpreter", patch.object(WindowsJob, "process_ids", empty_wave), "interpreter is not inside"),
                 ("coordinator", patch.object(WindowsJob, "verify_current", refuse), "synthetic refusal"))
        for name, broken, message in cases:
            with self.subTest(name), broken:
                self.assert_blocked(message, name)

    def test_coordinator_that_cannot_join_its_job_blocks(self) -> None:
        def refuse(*_):
            raise ResourceEnforcementUnavailable("synthetic refusal")

        with patch.object(processor_module, "_COORDINATOR_JOB", None), \
                patch.object(WindowsJob, "assign_current", refuse):
            self.assert_blocked("synthetic refusal")

    def test_coordinator_is_contained_with_the_economic_ceiling(self) -> None:
        job = contain_coordinator()
        self.assertIs(job, contain_coordinator())
        self.assertIn(os.getpid(), job.process_ids())
        flags, processes, *limits = job._applied_limits()
        self.assertEqual(tuple(limits), ECONOMIC_LIMITS)
        self.assertEqual(processes, 0)
        self.assertTrue(flags & WindowsJob.JOB_OBJECT_LIMIT_SILENT_BREAKAWAY_OK)
        self.assertFalse(flags & WindowsJob.JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE)

    def test_limits_that_differ_from_the_request_are_refused(self) -> None:
        original = WindowsJob._query
        coordinator = contain_coordinator()

        def tampered(job, kind, structure):
            original(job, kind, structure)
            if kind == WindowsJob.JOB_OBJECT_EXTENDED_LIMIT_INFORMATION:
                structure.JobMemoryLimit += 4096

        with patch.object(WindowsJob, "_query", tampered):
            with self.assertRaises(ResourceEnforcementUnavailable):
                WindowsJob(25, 512, 1)
            with self.assertRaises(ResourceEnforcementUnavailable):
                coordinator.verify_current()

    def test_a_closed_job_is_never_queried_as_the_callers_own(self) -> None:
        job = WindowsJob(25, 512, 1)
        job.close()
        for operation in (job.process_ids, lambda: job._contains(0), job._terminate_job):
            with self.assertRaises(ResourceEnforcementUnavailable):
                operation()

    def test_process_ceiling_is_enforced(self) -> None:
        processor = self.processor()
        processor.config = replace(processor.config, profile=replace(processor.config.profile, max_tasks=9))
        processor.submit(BatchTask("blocked", payload={"value": 1}))
        self.assertEqual(processor.run_ready()["blocked"], "BLOCKED")
        self.assertIn("profile allows 8", processor.store.row("blocked")["error"])

    def test_a_coordinator_ending_right_after_creation_leaves_no_worker(self) -> None:
        coordinator = subprocess.Popen([sys.executable, "-B", "-c", DRIVER, "window", str(self.root)], cwd=REPOSITORY,
                                       stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
        self.addCleanup(coordinator.communicate, None, 30)
        self.addCleanup(coordinator.kill)
        report = json.loads(coordinator.stdout.readline())
        worker = ProcessHandle(report["created_pid"]); self.addCleanup(worker.close)
        self.assertFalse(worker.exited_within(0.5))
        inner = ProcessHandle(report["coordinator_pid"]); self.addCleanup(inner.close)
        inner.close()  # ends the coordinating interpreter itself, not only a launcher above it
        self.assertTrue(worker.exited_within(5), "worker was orphaned")

    def test_a_subprocess_beyond_the_wave_allowance_is_refused(self) -> None:
        _, _, answer = self.spawn_inside_job(1)
        self.assertIn("refused", answer)

    def test_a_permitted_subprocess_stays_in_the_job_and_ends_with_it(self) -> None:
        job, _, answer = self.spawn_inside_job(2)
        self.assertIn(answer["grandchild"], job.process_ids())
        grandchild = ProcessHandle(answer["grandchild"]); self.addCleanup(grandchild.close)
        job.close()
        self.assertTrue(grandchild.exited_within(5), "subprocess outlived the job")


@unittest.skipUnless(os.name == "nt", "TK-01 enforcement requires Windows Job Objects")
class MemoryMonitoring(WorkspaceCase):
    """P01: a floor that cannot be checked stops the work; monitoring is never lost silently."""

    def test_memory_floor_blocks_the_start(self) -> None:
        with patch.object(processor_module, "available_memory_mb", lambda: 2047.0):
            self.assert_blocked("start floor")

    def test_unreadable_memory_blocks_the_start(self) -> None:
        with patch.object(processor_module.ctypes, "WinDLL", side_effect=OSError("synthetic")):
            with self.assertRaises(ResourceEnforcementUnavailable):
                processor_module.available_memory_mb()

        def unreadable():
            raise ResourceEnforcementUnavailable("free memory could not be read: synthetic")

        with patch.object(processor_module, "available_memory_mb", unreadable):
            self.assert_blocked("could not be read")

    def stop_while_running(self, reading, name: str = "main") -> tuple[BatchProcessor, list[ProcessHandle]]:
        processor = self.processor(name)
        processor.submit(BatchTask("low", operation="sleep", payload={"seconds": 30.0}))
        workers = self.recording_workers()
        launched = len(workers)
        with patch.object(processor_module, "available_memory_mb",
                          lambda: reading() if len(workers) > launched else 4096.0):
            self.assertEqual(processor.run_ready()["low"], "FAILED")
        self.assertTrue(workers[-1].exited_within(5), "worker survived the interruption")
        self.assertIsNone(processor.store.row("low")["output_path"])
        return processor, workers

    def test_memory_floor_ends_a_running_worker(self) -> None:
        processor, _ = self.stop_while_running(lambda: 100.0)
        self.assertIn("run floor", processor.store.row("low")["error"])

    def test_a_failing_query_while_running_ends_the_worker(self) -> None:
        for error in (ResourceEnforcementUnavailable("synthetic"), RuntimeError("synthetic")):
            with self.subTest(type(error).__name__):
                def fail(error=error):
                    raise error

                processor, _ = self.stop_while_running(fail, type(error).__name__)
                self.assertIn("monitoring failed", processor.store.row("low")["error"])

    def test_a_result_that_completes_during_an_interruption_is_rejected(self) -> None:
        processor = self.processor(); processor.submit(BatchTask("late", payload={"value": 1}))
        launch = BatchProcessor._launch_contained

        def interrupted_afterwards(self_, *arguments):
            process = launch(self_, *arguments)
            self_._interruption = "synthetic interruption"; self_._interrupted.set()
            return process

        with patch.object(BatchProcessor, "_launch_contained", interrupted_afterwards):
            self.assertEqual(processor.run_ready()["late"], "FAILED")
        self.assertIn("synthetic interruption", processor.store.row("late")["error"])
        self.assertIsNone(processor.store.row("late")["output_path"])


@unittest.skipUnless(os.name == "nt", "TK-01 enforcement requires Windows Job Objects")
class Termination(WorkspaceCase):
    """P02: termination is checked, proven, and safe when it fails."""

    def members(self, answer: dict, process: ContainedProcess) -> list[ProcessHandle]:
        handles = [ProcessHandle(process.pid), ProcessHandle(answer["grandchild"])]
        for handle in handles:
            self.addCleanup(handle.close)
        return handles

    def test_termination_is_proven(self) -> None:
        job, process, answer = self.spawn_inside_job(2)
        handles = self.members(answer, process)
        self.assertIsNone(job.terminate_and_confirm())
        self.assertEqual(job.process_ids(), set())
        self.assertTrue(all(handle.exited_within(0) for handle in handles))

    def test_a_refused_terminate_job_object_falls_back_and_is_reported(self) -> None:
        job, process, answer = self.spawn_inside_job(2)
        handles = self.members(answer, process)
        with patch.object(WindowsJob, "_terminate_job", lambda *_: False):
            self.assertIn("TerminateJobObject failed", job.terminate_and_confirm())
        self.assertTrue(all(handle.exited_within(0) for handle in handles))

    def test_processes_that_cannot_be_ended_raise_and_closing_the_job_ends_them(self) -> None:
        job, process, answer = self.spawn_inside_job(2)
        handles = self.members(answer, process)
        with patch.object(WindowsJob, "_terminate_job", lambda *_: False), \
                patch.object(WindowsJob, "_terminate_member", lambda *_: None):
            with self.assertRaisesRegex(ContainmentFailure, "still running"):
                job.terminate_and_confirm(0.3)
        self.assertFalse(handles[0].exited_within(0))
        job.close()
        self.assertTrue(all(handle.exited_within(5) for handle in handles))

    def test_the_coordinator_job_is_never_terminated(self) -> None:
        with patch.object(WindowsJob, "_terminate_job") as terminate, \
                self.assertRaisesRegex(ContainmentFailure, "coordinator"):
            contain_coordinator().terminate_and_confirm()
        terminate.assert_not_called()

    def test_an_unproven_end_fails_the_task_and_blocks_further_waves(self) -> None:
        processor = self.processor(); processor.submit(BatchTask("low", operation="sleep", payload={"seconds": 30.0}))
        workers = self.recording_workers()
        with patch.object(processor_module, "available_memory_mb", lambda: 100.0 if workers else 4096.0), \
                patch.object(WindowsJob, "_terminate_job", lambda *_: False), \
                patch.object(WindowsJob, "_terminate_member", lambda *_: None):
            self.assertEqual(processor.run_ready()["low"], "FAILED")
        self.assertIn("still running", processor.store.row("low")["error"])
        self.assertTrue(workers[0].exited_within(5), "closing the job did not end the worker")
        processor.submit(BatchTask("next", payload={"value": 1}))
        self.assertEqual(processor.run_ready()["next"], "BLOCKED")
        self.assertIn("not proven ended", processor.store.row("next")["error"])

    def test_a_worker_that_cannot_be_killed_is_ended_through_the_job(self) -> None:
        processor = self.processor(); processor.submit(BatchTask("slow", operation="sleep", payload={"seconds": 30.0}))
        processor.timeout_seconds_override = 2.0
        workers = self.recording_workers()

        def refuse(_):
            raise OSError("synthetic refusal")

        with patch.object(ContainedProcess, "kill", refuse):
            self.assertEqual(processor.run_ready()["slow"], "FAILED")
        self.assertIn("could not be ended directly", processor.store.row("slow")["error"])
        self.assertTrue(workers[0].exited_within(5), "worker survived")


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

    def test_coordinator_and_worker_are_contained_before_work(self) -> None:
        report = self.report("run")
        self.assertEqual(report["state"], "COMPLETED", report["error"])
        self.assertEqual(report["interpreter_pid"], report["launched_pid"], "the worker must not go through a launcher")
        self.assertEqual(report["wave_pids"], [report["interpreter_pid"]])
        self.assertEqual(report["coordinator_pids"], sorted([report["coordinator_pid"], report["interpreter_pid"]]))
        self.assertEqual(tuple(report["coordinator_limits"][2:]), ECONOMIC_LIMITS)

    def test_an_unrelated_subprocess_outlives_the_coordinator(self) -> None:
        report = self.report("unrelated")
        self.assertEqual(report["state"], "COMPLETED", report["error"])
        self.assertFalse(report["unrelated_in_coordinator_job"])
        other = ProcessHandle(report["unrelated_pid"]); self.addCleanup(other.close)
        self.assertFalse(other.exited_within(1), "the toolkit's job ended an unrelated subprocess")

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
                          ResourceValidator.implementation_version), ("0.2.0", "0.3.0", "0.12.0", "0.2.0"))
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
