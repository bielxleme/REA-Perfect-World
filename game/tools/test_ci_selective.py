"""Autotestes da invalidacao seletiva da CI (CI-RES-01-B, LOTE051).

Uso: python -I -B game/tools/test_ci_selective.py

Usa um repositorio sintetico e um executor simulado: nada aqui compila, abre o Godot ou grava no repositorio.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.dont_write_bytecode = True
TOOLS_DIR = Path(__file__).resolve().parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

import ci_resume  # noqa: E402
import ci_selective  # noqa: E402
import contained  # noqa: E402

MEASURES = {"seconds": 0.01, "cpu_seconds": 0.0, "free_mib_lowest": 4096, "peak_job_mib": 1.0, "peak_supervisor_mib": 1.0, "leftover_processes": 0}
REUSE_STEPS = ("build", "headless-walk-1", "headless-battle-1", "world-end-to-end", "godot-world", "independent-validation")


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def make_repo(root: Path) -> Path:
    game = root / "game"
    for name in ("ci.py", "ci_selective.py", "contained.py"):
        _write(game / "tools" / name, f"# engine stub {name}\n")
    # como o motor real: importa um modulo, carrega outro dinamicamente por nome literal e cita scripts de etapa
    _write(
        game / "tools" / "ci_resume.py",
        'import importlib\nimport engine_helper\nPLUGIN = importlib.import_module("engine_plugin")\n'
        'STEPS = ["tools/step.py", "tools/client_step.py"]\n',
    )
    _write(root / "toolkit" / "__init__.py", "")
    _write(game / "tools" / "engine_helper.py", "LIMIT = 1\n")
    _write(game / "tools" / "engine_plugin.py", "NAME = 'p'\n")
    _write(game / "tools" / "step.py", "import helper\nprint(helper.VALUE)\n")
    _write(game / "tools" / "client_step.py", "import helper\nprint('client', helper.VALUE)\n")
    _write(game / "tools" / "helper.py", "VALUE = 1\n")
    _write(game / "src" / "Rea.Core" / "Core.cs", "class Core {}\n")
    _write(game / "tests" / "Rea.Core.Tests" / "Tests.cs", "class Tests {}\n")
    _write(game / "fixtures" / "valid" / "walk.json", '{"walk": 1}\n')
    _write(game / "fixtures" / "valid" / "battle.json", '{"battle": 1}\n')
    _write(game / "contracts" / "c.schema.json", "{}\n")
    _write(game / "simlab" / "duel.json", "{}\n")
    _write(game / "global.json", "{}\n")
    _write(game / "Directory.Build.props", "<Project />\n")
    _write(game / "Rea.slnx", "<Solution />\n")
    _write(game / "client" / "main.gd", "extends Node\n")
    _write(game / "client" / "region.json", "{}\n")
    return game


class World:
    """Executor simulado: cada etapa le seus insumos e grava saidas deterministicas."""

    def __init__(self, repo: Path) -> None:
        self.repo = repo
        self.game = repo / "game"
        self.art: Path | None = None
        self.executed: list[str] = []
        self.dll = self.game / "src" / "Rea.Core" / "bin" / "Release" / "net10.0" / "Rea.Core.dll"
        self.corrupt_db = False
        self.side_effect = False
        self.repo_write: str | None = None

    def plan(self, tools, art, repro, reproducible):
        self.art = art
        game, py = self.game, tools["python"]
        script = game / "tools" / "step.py"
        db = art / "world" / "world-gui.db"
        seed = ci_resume._seed_path(db)

        def spec(index, step_id, extra=(), script=script, **kw):
            return ci_resume.StepSpec(index, step_id, lambda: [py, script, "--id", step_id, *extra], cwd=game, **kw)

        return [
            ci_resume.StepSpec(1, "sdk", lambda: [tools["dotnet"], "--version"], cwd=game),
            spec(2, "build", declared_outputs=(self.dll,)),
            spec(3, "headless-walk-1", ("fixtures/valid/walk.json", art / "headless" / "walk-1.json"), declared_outputs=(art / "headless" / "walk-1.json",)),
            spec(4, "headless-battle-1", ("fixtures/valid/battle.json", art / "headless" / "battle-1.json"), declared_outputs=(art / "headless" / "battle-1.json",)),
            spec(5, "world-end-to-end", (art / "world",), declared_outputs=(art / "world" / "result.json", seed)),
            spec(6, "godot-world", (game / "client", art / "world" / "godot-world.json", db), script=game / "tools" / "client_step.py",
                 declared_outputs=(art / "world" / "godot-world.json", db), seeded_inputs=(db,), seed_sources=((db, seed),)),
            spec(7, "mystery", (art / "misc" / "m.json",), declared_outputs=(art / "misc" / "m.json",)),
            spec(8, "independent-validation", (art / "headless" / "walk-1.json", art / "world" / "result.json", art / "world" / "godot-world.json", art / "validation" / "ok.json"),
                 declared_outputs=(art / "validation" / "ok.json",)),
        ]

    def run(self, args, cwd):
        if args[1] == "--version":
            self.executed.append("sdk")
            return 0, b"10.0.405\n", b"", dict(MEASURES)
        step = args[3]
        self.executed.append(step)
        art = self.art
        assert art is not None
        if step == "build":
            self.dll.parent.mkdir(parents=True, exist_ok=True)
            self.dll.write_bytes(_sha((self.game / "src" / "Rea.Core" / "Core.cs").read_bytes()).encode())
        elif step.startswith("headless-"):
            fixture = (self.game / args[4]).read_bytes()
            _write(Path(args[5]), _sha(fixture + self.dll.read_bytes()))
        elif step == "world-end-to-end":
            folder = art / "world"
            folder.mkdir(parents=True, exist_ok=True)
            db = folder / "world-gui.db"
            if self.corrupt_db:
                db.write_bytes(ci_selective.SQLITE_MAGIC + b"\x00" * 200)
            else:
                with sqlite3.connect(db) as conn:
                    conn.execute("CREATE TABLE IF NOT EXISTS t (v TEXT)")
                    conn.execute("INSERT INTO t VALUES ('base')")
                conn.close()
            shutil.copyfile(db, ci_resume._seed_path(db))
            _write(folder / "result.json", _sha(self.dll.read_bytes() + (self.game / "client" / "region.json").read_bytes()))
            _write(folder / "undeclared-extra.json", "extra")
            if self.side_effect:
                _write(art / "misc" / "leak.json", "leak")
            if self.repo_write is not None:
                target = self.game / "client" / "notes.txt"
                _write(target, self.repo_write)
                os.utime(target, ns=(target.stat().st_atime_ns, target.stat().st_mtime_ns + 5_000_000_000))
        elif step == "godot-world":
            db = art / "world" / "world-gui.db"
            assert (art / "world" / "undeclared-extra.json").is_file(), "undeclared output of producer must be present"
            if not self.corrupt_db:
                with sqlite3.connect(db) as conn:
                    rows = conn.execute("SELECT v FROM t").fetchall()
                    assert rows == [("base",)], rows
                    conn.execute("INSERT INTO t VALUES ('godot')")
                conn.close()
            _write(art / "world" / "godot-world.json", _sha(db.read_bytes() + (self.game / "client" / "main.gd").read_bytes()))
        elif step == "mystery":
            _write(art / "misc" / "m.json", "m")
        elif step == "independent-validation":
            parts = b"".join(Path(p).read_bytes() for p in args[4:7])
            _write(Path(args[7]), _sha(parts))
        return 0, f"{step} ok\n".encode(), b"", dict(MEASURES)


class SelectiveTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp(prefix="rea-ci-selective-test-"))
        self.repo = self.tmp / "repo"
        make_repo(self.repo)
        self.state = self.tmp / "state"
        self.world = World(self.repo)
        patches = [
            mock.patch.object(ci_resume, "compute_source_tree_hash", return_value="src-1"),
            mock.patch.object(ci_resume, "compute_deps_fingerprint", return_value="deps-1"),
            mock.patch.object(contained, "free_mb", return_value=4096.0),
        ]
        for p in patches:
            p.start()
            self.addCleanup(p.stop)

    def tearDown(self) -> None:
        shutil.rmtree(self.tmp, ignore_errors=True)

    def run_ci(self, mode="start", selective=True, **kw):
        self.world.executed.clear()
        return ci_resume.run_ci(
            mode=mode,
            state_dir=self.state,
            step_runner=self.world.run,
            plan_builder=self.world.plan,
            selective=selective,
            selective_roots=(self.repo, self.repo / "game"),
            **kw,
        )

    def run_dir(self, summary) -> Path:
        return self.state / "runs" / summary["run_id"]

    def artifacts(self, summary) -> dict[str, str]:
        art = self.run_dir(summary) / "artifacts"
        return ci_selective.tree_content(art, art)

    def records(self, summary) -> dict[str, dict]:
        return {r["step_id"]: r for r in ci_resume._checkpoint_records(self.run_dir(summary))}

    def assert_reused(self, record, base_record):
        """Falha mostrando por que o reaproveitamento foi recusado, antes de o tearDown apagar os registros."""
        if record.get("reused"):
            return
        selective, base = record.get("selective") or {}, base_record.get("selective") or {}
        shown = {key: selective.get(key) for key in ("reuse_rejection", "reason", "changed_components")}
        shown["baseline"] = {key: base.get(key) for key in ("reusable", "reason")}
        self.fail(f"{record.get('step_id')} was not reused: {json.dumps(shown, default=str)}")

    def baseline(self):
        code, summary = self.run_ci(selective=False)
        self.assertEqual(code, ci_resume.EXIT_PASS, summary)
        self.assertEqual(summary["reused"], 0)
        return summary

    # --- mapa e politicas ---

    def test_real_plan_is_fully_mapped_and_reproducible_steps_never_reuse(self) -> None:
        tools = {"python": "python.exe", "dotnet": "dotnet.exe", "godot": "godot.exe", "pydeps": None}
        specs = ci_resume.build_step_plan(tools, self.tmp / "art", self.tmp / "repro", reproducible=True)
        unmapped = [s.step_id for s in specs if ci_selective.policy_for(s.step_id)[1] is None]
        self.assertEqual(unmapped, [])
        modes = {s.step_id: ci_selective.policy_for(s.step_id)[1].mode for s in specs}
        for step_id in ("clean-restore", "clean-build"):
            self.assertEqual(modes[step_id], ci_selective.NEVER)
        for step_id in ("sdk", "restore", "contained-tests", "vulnerabilities Rea.Core"):
            self.assertEqual(modes[step_id], ci_selective.ALWAYS)
        self.assertEqual(modes["godot-journey"], ci_selective.REUSE)
        for step_id in ("trainer-end-to-end", "godot-trainer", "headless-trainer-fight-1", "headless-rejects-v14-learn-without-gold"):  # LOTE052
            self.assertEqual(modes[step_id], ci_selective.REUSE)
        for step_id in ("merchant-end-to-end", "godot-merchant", "headless-merchant-fight-1", "headless-rejects-v15-repeated-request"):  # LOTE053
            self.assertEqual(modes[step_id], ci_selective.REUSE)
        self.assertEqual(modes["godot-ui-foundation"], ci_selective.REUSE)  # LOTE054
        self.assertEqual(modes["godot-travel"], ci_selective.REUSE)  # LOTE055-B
        self.assertEqual(modes["godot-long-travel"], ci_selective.REUSE)  # LOTE058-B
        self.assertEqual(modes["godot-crafting"], ci_selective.REUSE)  # LOTE060-B
        self.assertEqual(modes["godot-npc"], ci_selective.REUSE)  # LOTE061
        self.assertEqual(modes["godot-hud"], ci_selective.REUSE)  # LOTE062
        self.assertEqual((modes["godot-obs"], modes["obs-godot-check"]), (ci_selective.REUSE, ci_selective.REUSE))  # LOTE062-B
        for step_id in ("travel-end-to-end", "headless-travel-fight-1", "headless-rejects-v16-move-too-far"):  # LOTE055-A
            self.assertEqual(modes[step_id], ci_selective.REUSE)
        for step_id in ("long-travel-end-to-end", "headless-long-travel-1", "headless-rejects-v17-move-exhausted"):  # LOTE058-A
            self.assertEqual(modes[step_id], ci_selective.REUSE)
        for step_id in ("crafting-end-to-end", "headless-crafting-fight-1", "headless-rejects-v18-craft-without-room"):  # LOTE060-A
            self.assertEqual(modes[step_id], ci_selective.REUSE)
        self.assertEqual(ci_selective.IGNORED_TREE_DIRS, ci_resume.IGNORED_TREE_DIRS)
        report = ci_selective.input_map_report()
        self.assertEqual(len(report["policies"]), len(ci_selective.POLICY_TABLE))
        json.dumps(report)

    def test_python_closure_follows_imports_and_flags_dynamic_loading(self) -> None:
        tools = self.repo / "game" / "tools"
        _write(tools / "a.py", "import b\nfrom c import thing\nSCRIPT = 'd.py'\n")
        _write(tools / "b.py", "X = 1\n")
        _write(tools / "c.py", "thing = 2\n")
        _write(tools / "d.py", "Y = 3\n")
        _write(tools / "e.py", "import importlib\nimportlib.import_module('b')\n")
        files, dynamic = ci_selective.python_closure(tools / "a.py", self.repo, tools)
        self.assertEqual(sorted(files), ["game/tools/a.py", "game/tools/b.py", "game/tools/c.py", "game/tools/d.py"])
        self.assertFalse(dynamic)
        # carga dinamica com nome literal e rastreada; sem nome literal, o dominio python inteiro entra
        files_e, dynamic_e = ci_selective.python_closure(tools / "e.py", self.repo, tools)
        self.assertFalse(dynamic_e)
        self.assertIn("game/tools/b.py", files_e)
        _write(tools / "f.py", "import importlib, sys\nimportlib.import_module(sys.argv[1])\n")
        _, dynamic_f = ci_selective.python_closure(tools / "f.py", self.repo, tools)
        self.assertTrue(dynamic_f)

    def test_reproducible_cannot_be_selective(self) -> None:
        with self.assertRaisesRegex(contained.Blocked, "cannot be combined"):
            self.run_ci(reproducible=True)

    # --- reuso basico ---

    def test_unchanged_inputs_reuse_every_proven_step_with_identical_artifacts(self) -> None:
        base = self.baseline()
        code, summary = self.run_ci()
        self.assertEqual(code, ci_resume.EXIT_PASS, summary)
        self.assertEqual(summary["baseline"], base["run_id"])
        self.assertEqual(summary["reused"], len(REUSE_STEPS))
        self.assertEqual(self.world.executed, ["sdk", "mystery"], "ALWAYS and unmapped steps must execute")
        self.assertEqual(self.artifacts(summary), self.artifacts(base))
        recs = self.records(summary)
        for step_id in REUSE_STEPS:
            self.assertTrue(recs[step_id]["reused"], step_id)
            self.assertTrue(ci_selective.seal_ok(recs[step_id]))
            self.assertEqual(recs[step_id]["reused_from"]["run_id"], base["run_id"])
            self.assertTrue(Path(recs[step_id]["stdout_log"]).is_file())
        self.assertIn("UNMAPPED", recs["mystery"]["selective"]["reason"])
        self.assertFalse(recs["mystery"]["selective"]["reusable"])
        # a execucao seletiva aprovada passa a ser a nova referencia, autossuficiente
        shutil.rmtree(self.run_dir(base))
        code3, summary3 = self.run_ci()
        self.assertEqual((code3, summary3["reused"], summary3["baseline"]), (ci_resume.EXIT_PASS, len(REUSE_STEPS), summary["run_id"]))

    def test_isolated_client_script_change_reruns_only_godot_and_its_consumer(self) -> None:
        self.baseline()
        _write(self.repo / "game" / "client" / "main.gd", "extends Node2D\n")
        code, summary = self.run_ci()
        self.assertEqual(code, ci_resume.EXIT_PASS)
        reran = [s for s in self.world.executed if s in REUSE_STEPS]
        # main.gd so pertence ao dominio "client" (Godot); a validacao le o relatorio do Godot (grupo world)
        self.assertEqual(reran, ["godot-world", "independent-validation"])
        recs = self.records(summary)
        for step_id in ("build", "headless-walk-1", "headless-battle-1", "world-end-to-end"):
            self.assertTrue(recs[step_id]["reused"], step_id)

    def test_isolated_client_data_change_reruns_exactly_its_readers(self) -> None:
        self.baseline()
        _write(self.repo / "game" / "client" / "region.json", '{"changed": true}\n')
        code, summary = self.run_ci()
        self.assertEqual(code, ci_resume.EXIT_PASS)
        reran = [s for s in self.world.executed if s in REUSE_STEPS]
        self.assertEqual(reran, ["world-end-to-end", "godot-world", "independent-validation"])
        recs = self.records(summary)
        for step_id in ("build", "headless-walk-1", "headless-battle-1"):
            self.assertTrue(recs[step_id]["reused"], step_id)

    def test_python_dependency_change_invalidates_every_script_consumer(self) -> None:
        self.baseline()
        _write(self.repo / "game" / "tools" / "helper.py", "VALUE = 2\n")
        code2, summary2 = self.run_ci()
        self.assertEqual(code2, ci_resume.EXIT_PASS)
        self.assertEqual(summary2["reused"], 0, "helper.py is imported by every step script")
        self.assertIn("game/tools/helper.py", self.records(summary2)["headless-walk-1"]["selective"]["inputs"]["files"])

    def test_transitive_dependency_through_build_tree_and_artifact_groups(self) -> None:
        self.baseline()
        _write(self.repo / "game" / "src" / "Rea.Core" / "Core.cs", "class Core { int x; }\n")
        code, summary = self.run_ci()
        self.assertEqual(code, ci_resume.EXIT_PASS)
        self.assertEqual(summary["reused"], 0, "a new DLL invalidates every build consumer and their artifact consumers")
        self.assertEqual([s for s in self.world.executed if s in REUSE_STEPS], list(REUSE_STEPS))
        # mesma fonte de novo: a nova execucao aprovada vira referencia e tudo volta a ser reaproveitado
        code2, summary2 = self.run_ci()
        self.assertEqual((code2, summary2["reused"]), (ci_resume.EXIT_PASS, len(REUSE_STEPS)))

    def test_rebuild_with_identical_output_keeps_consumers_reusable(self) -> None:
        self.baseline()
        # comentario no props muda o dominio build, mas a DLL simulada depende so de Core.cs
        _write(self.repo / "game" / "Directory.Build.props", "<Project><!-- x --></Project>\n")
        code, summary = self.run_ci()
        self.assertEqual(code, ci_resume.EXIT_PASS)
        self.assertEqual([s for s in self.world.executed if s in REUSE_STEPS], ["build"])
        self.assertEqual(summary["reused"], len(REUSE_STEPS) - 1)

    def test_observability_check_declares_the_sources_it_reads(self) -> None:
        # LOTE062-B: obs-godot-check lê .cs de game/src; mudar a fonte invalida o reuso mesmo com a árvore de build igual.
        source = self.repo / "game" / "src" / "Rea.ClientHost" / "Program.cs"

        def fingerprint(text: str) -> str:
            _write(source, text)
            spec = self._spec("build")  # também repõe a DLL simulada, sempre com o mesmo conteúdo
            check = ci_resume.StepSpec(2, "obs-godot-check", spec.args_fn, cwd=spec.cwd)
            observation = self._ctx().begin_step(check, "10.0.405")
            self.assertIsNotNone(observation.fingerprint, observation.reason)
            return observation.fingerprint

        first = fingerprint("class Program {}\n")
        self.assertEqual(fingerprint("class Program {}\n"), first)
        self.assertNotEqual(fingerprint("class Program { /* tipo novo */ }\n"), first)

    # --- corrupcao e integridade ---

    def test_corrupted_or_missing_baseline_objects_are_not_reused(self) -> None:
        base = self.baseline()
        base_dir = self.run_dir(base)
        recs = self.records(base)
        walk_sha = recs["headless-walk-1"]["selective"]["observed_outputs"]["headless/walk-1.json"]
        ci_selective.object_path(base_dir, walk_sha).write_bytes(b"tampered")
        world_obj = recs["world-end-to-end"]["selective"]["observed_outputs"]["world/result.json"]
        ci_selective.object_path(base_dir, world_obj).unlink()
        code, summary = self.run_ci()
        self.assertEqual(code, ci_resume.EXIT_PASS)
        new = self.records(summary)
        self.assertFalse(new["headless-walk-1"].get("reused"))
        self.assertFalse(new["world-end-to-end"].get("reused"))
        self.assert_reused(new["headless-battle-1"], recs["headless-battle-1"])
        self.assertEqual(self.artifacts(summary), self.artifacts(base))

    def test_a_refused_reuse_shows_its_reason_in_the_failure(self) -> None:
        base = self.baseline()
        base_record = self.records(base)["headless-battle-1"]
        sha = base_record["selective"]["observed_outputs"]["headless/battle-1.json"]
        ci_selective.object_path(self.run_dir(base), sha).write_bytes(b"tampered")
        code, summary = self.run_ci()
        self.assertEqual(code, ci_resume.EXIT_PASS)
        with self.assertRaisesRegex(AssertionError, r"headless-battle-1 was not reused: .*baseline artifact invalid"):
            self.assert_reused(self.records(summary)["headless-battle-1"], base_record)

    def test_tampered_baseline_record_seal_is_not_reused(self) -> None:
        base = self.baseline()
        cp = next((self.run_dir(base) / "checkpoints").glob("003-*.json"))
        data = json.loads(cp.read_text(encoding="utf-8"))
        data["exit"] = 0
        data["measures"]["seconds"] = 999
        cp.write_text(json.dumps(data), encoding="utf-8")
        code, summary = self.run_ci()
        self.assertEqual(code, ci_resume.EXIT_PASS)
        self.assertFalse(self.records(summary)["headless-walk-1"].get("reused"))

    def test_sqlite_seed_and_database_must_pass_integrity_check(self) -> None:
        self.world.corrupt_db = True
        self.baseline()
        code, summary = self.run_ci()
        self.assertEqual(code, ci_resume.EXIT_PASS)
        recs = self.records(summary)
        self.assertFalse(recs["world-end-to-end"].get("reused"), "a corrupt SQLite seed must never be reused")
        problem = ci_selective.sqlite_problem(self.run_dir(summary) / "artifacts" / "world" / "world-gui.db.seed")
        self.assertIsNotNone(problem)
        good = self.tmp / "good.db"
        with sqlite3.connect(good) as conn:
            conn.execute("CREATE TABLE t (v)")
        conn.close()
        self.assertIsNone(ci_selective.sqlite_problem(good))

    def test_failed_run_is_never_a_baseline(self) -> None:
        base = self.baseline()
        original = self.world.run

        def failing(args, cwd):
            if len(args) > 3 and args[3] == "mystery":
                return 1, b"", b"boom", dict(MEASURES)
            return original(args, cwd)

        self.world.run = failing
        code, summary = self.run_ci(selective=False)
        self.assertEqual(code, ci_resume.EXIT_FAIL)
        self.assertEqual(ci_selective.find_baseline(self.state).name, base["run_id"])
        info = ci_resume.reset_state(self.state, keep_baseline=True)
        self.assertEqual(info["kept_baseline"], base["run_id"])
        self.world.run = original
        code2, summary2 = self.run_ci()
        self.assertEqual((code2, summary2["baseline"], summary2["reused"]), (ci_resume.EXIT_PASS, base["run_id"], len(REUSE_STEPS)))
        ci_resume.reset_state(self.state)
        self.assertIsNone(ci_selective.find_baseline(self.state))

    # --- ferramentas, ambiente e ausencias ---

    def test_tool_engine_and_environment_changes_invalidate_everything(self) -> None:
        self.baseline()
        with mock.patch.object(ci_resume, "compute_tools_fingerprint", return_value={"python": None, "dotnet": "other", "godot": None}):
            code, summary = self.run_ci()
        self.assertEqual((code, summary["reused"]), (ci_resume.EXIT_PASS, 0))
        with mock.patch.dict(os.environ, {"LANG": "xx_TEST.UTF-8"}):
            code2, summary2 = self.run_ci()
        self.assertEqual((code2, summary2["reused"]), (ci_resume.EXIT_PASS, 0))
        _write(self.repo / "game" / "tools" / "ci_resume.py", "# engine stub changed\n")
        code3, summary3 = self.run_ci()
        self.assertEqual((code3, summary3["reused"]), (ci_resume.EXIT_PASS, 0))
        code4, summary4 = self.run_ci()
        self.assertEqual((code4, summary4["reused"]), (ci_resume.EXIT_PASS, len(REUSE_STEPS)))

    # --- correcao LOTE051: fechamento do motor e motivos por componente ---

    def test_step_script_cited_by_the_engine_reruns_only_its_users(self) -> None:
        self.baseline()
        _write(self.repo / "game" / "tools" / "client_step.py", "import helper\nprint('client', helper.VALUE)\n# probe\n")
        code, summary = self.run_ci()
        self.assertEqual(code, ci_resume.EXIT_PASS)
        # a saida do godot-world nao muda, entao independent-validation (consumidor) e reaproveitada por conteudo;
        # `mystery` nao tem politica e sempre executa
        self.assertEqual(self.world.executed, ["sdk", "godot-world", "mystery"])
        self.assertEqual(summary["reused"], len(REUSE_STEPS) - 1)
        sel = self.records(summary)["godot-world"]["selective"]
        self.assertEqual(sel["changed_components"], ["file:game/tools/client_step.py"])
        self.assertIn("file:game/tools/client_step.py", sel["reuse_rejection"])
        self.assertTrue(sel["reusable"])
        self.assertEqual(sel["reason"], "approved and stored for future reuse")

    def test_real_engine_closure_follows_imports_not_step_script_citations(self) -> None:
        repo = Path(__file__).resolve().parents[2]
        tools_dir = repo / "game" / "tools"
        engine: dict[str, str] = {}
        dynamic = False
        for entry in ci_selective.ENGINE_ENTRIES:
            files, is_dynamic = ci_selective.python_closure(repo / entry, repo, tools_dir, follow_script_literals=False)
            engine.update(files)
            dynamic = dynamic or is_dynamic
        self.assertFalse(dynamic, "unresolvable dynamic load in the engine would include the whole python domain")
        # dependencias reais (diretas e transitivas) continuam no motor
        self.assertIn("game/tools/contained.py", engine)
        self.assertTrue(any(rel.startswith("toolkit/") for rel in engine), sorted(engine))
        # os scripts das etapas do plano real ficam fora do motor (sao insumos de cada etapa)
        fake = {"python": "python.exe", "dotnet": "dotnet.exe", "godot": "godot.exe", "pydeps": None}
        scripts = set()
        for spec in ci_resume.build_step_plan(fake, self.tmp / "art", self.tmp / "repro", reproducible=True):
            for arg in spec.args_fn():
                if str(arg).endswith(".py"):
                    path = Path(str(arg)) if Path(str(arg)).is_absolute() else Path(spec.cwd) / str(arg)
                    scripts.add(Path(os.path.abspath(path)).relative_to(repo).as_posix())
        self.assertGreater(len(scripts), 10)
        self.assertEqual(sorted(scripts & set(engine)), [])

    def test_real_engine_changes_still_invalidate_every_step(self) -> None:
        tools = self.repo / "game" / "tools"
        self.baseline()
        for module, text in (("engine_helper.py", "LIMIT = 2\n"), ("engine_plugin.py", "NAME = 'q'\n")):
            _write(tools / module, text)
            code, summary = self.run_ci()
            self.assertEqual((code, summary["reused"]), (ci_resume.EXIT_PASS, 0), module)
            sel = self.records(summary)["headless-walk-1"]["selective"]
            self.assertIn(f"engine:game/tools/{module}", sel["changed_components"])
            self.assertIn("engine", sel["changed_components"])
        code, summary = self.run_ci()
        self.assertEqual((code, summary["reused"]), (ci_resume.EXIT_PASS, len(REUSE_STEPS)))

    def test_unresolvable_dynamic_load_in_engine_ties_it_to_the_python_domain(self) -> None:
        tools = self.repo / "game" / "tools"
        _write(tools / "ci_resume.py", "import importlib, sys\nPLUGIN = importlib.import_module(sys.argv[0])\n")
        self.baseline()
        _write(tools / "unrelated.py", "X = 1\n")  # nao importado por ninguem: so o dominio python o alcanca
        code, summary = self.run_ci()
        self.assertEqual((code, summary["reused"]), (ci_resume.EXIT_PASS, 0))
        self.assertIn("engine:domain:python", self.records(summary)["headless-walk-1"]["selective"]["changed_components"])

    def test_dynamic_load_detection_is_structural(self) -> None:
        tools = self.repo / "game" / "tools"
        cases = {
            "literal.py": ('import importlib\nimportlib.import_module("helper")\n', False, True),
            "variable.py": ("import importlib, sys\nimportlib.import_module(sys.argv[1])\n", True, False),
            "runpath.py": ('import runpy\nrunpy.run_path("helper.py")\n', False, True),
            "execs.py": ("exec(open('x').read())\n", True, False),
            "regex.py": ("import re\nre.compile('a')\nNOTE = 'importlib in a comment-like string'\n", False, False),
        }
        for name, (text, dynamic, has_helper) in cases.items():
            _write(tools / name, text)
            files, is_dynamic = ci_selective.python_closure(tools / name, self.repo, tools, follow_script_literals=False)
            self.assertEqual(is_dynamic, dynamic, name)
            self.assertEqual("game/tools/helper.py" in files, has_helper, name)

    def test_missing_or_unknown_inputs_force_execution(self) -> None:
        self.baseline()
        shutil.rmtree(self.repo / "game" / "contracts")
        code, summary = self.run_ci()
        self.assertEqual(code, ci_resume.EXIT_PASS)
        recs = self.records(summary)
        for step_id in ("headless-walk-1", "godot-world", "independent-validation"):
            self.assertFalse(recs[step_id].get("reused"), step_id)
            self.assertIn("missing input domain entry", recs[step_id]["selective"]["reason"])
            self.assertFalse(recs[step_id]["selective"]["reusable"])
        make_repo(self.repo)
        (self.repo / "game" / "fixtures" / "valid" / "walk.json").unlink()
        obs = self._observe("headless-walk-1")
        self.assertIsNone(obs.fingerprint)
        self.assertIn("missing input", obs.reason)
        outside = ci_resume.StepSpec(9, "headless-x", lambda: ["python", self.tmp / "elsewhere.json"], cwd=self.repo / "game")
        obs2 = self._ctx().begin_step(outside, "10.0.405")
        self.assertIsNone(obs2.fingerprint)
        self.assertIn("outside repository", obs2.reason)
        obs3 = self._ctx().begin_step(self._spec("headless-battle-1"), "")
        self.assertIn("SDK version unknown", obs3.reason)

    def test_side_effects_outside_declared_groups_disable_reuse(self) -> None:
        self.world.side_effect = True
        self.baseline()
        code, summary = self.run_ci()
        self.assertEqual(code, ci_resume.EXIT_PASS)
        recs = self.records(summary)
        self.assertFalse(recs["world-end-to-end"].get("reused"))
        self.assertIn("side effects", recs["world-end-to-end"]["selective"]["reason"])

    def test_repository_rewrite_disables_reuse_only_when_content_changes(self) -> None:
        _write(self.repo / "game" / "client" / "notes.txt", "same")
        self.world.repo_write = "same"  # regrava com o mesmo conteudo: so o mtime muda
        self.baseline()
        code, summary = self.run_ci()
        self.assertEqual((code, summary["reused"]), (ci_resume.EXIT_PASS, len(REUSE_STEPS)))
        self.world.repo_write = "different"
        code2, summary2 = self.run_ci(selective=False)
        self.assertEqual(code2, ci_resume.EXIT_PASS)
        self.assertEqual(self.records(summary2)["world-end-to-end"]["selective"]["reason"], "repository changed while the step ran")

    # --- pausa, retomada e recuperacao ---

    def test_pause_and_resume_keep_reusing_in_selective_run(self) -> None:
        self.baseline()
        original = ci_selective.SelectiveContext.apply

        def pausing_apply(ctx, spec, record, logs_dir):
            result = original(ctx, spec, record, logs_dir)
            if spec.step_id == "headless-walk-1":
                ci_resume.request_pause(self.state)
            return result

        with mock.patch.object(ci_selective.SelectiveContext, "apply", pausing_apply):
            code, summary = self.run_ci()
        self.assertEqual((code, summary["status"], summary["done"]), (ci_resume.EXIT_PAUSED, "PAUSED", 3))
        code2, summary2 = self.run_ci(mode="resume", selective=False)
        self.assertEqual((code2, summary2["reused"], summary2["done"]), (ci_resume.EXIT_PASS, len(REUSE_STEPS), 8))

    def test_interrupted_reuse_rolls_forward_on_resume(self) -> None:
        base = self.baseline()
        original = ci_selective.SelectiveContext.apply
        armed = {"on": True}

        def flaky_apply(ctx, spec, record, logs_dir):
            if spec.step_id == "world-end-to-end" and armed["on"]:
                armed["on"] = False
                calls = {"n": 0}
                real = ci_selective._atomic_copy

                def copy_once(src, dst):
                    calls["n"] += 1
                    if calls["n"] == 2:
                        raise KeyboardInterrupt
                    real(src, dst)

                with mock.patch.object(ci_selective, "_atomic_copy", side_effect=copy_once):
                    return original(ctx, spec, record, logs_dir)
            return original(ctx, spec, record, logs_dir)

        with mock.patch.object(ci_selective.SelectiveContext, "apply", flaky_apply):
            code, summary = self.run_ci()
        self.assertEqual((code, summary["reason"]), (ci_resume.EXIT_PAUSED, "COORDINATOR_INTERRUPTED"))
        marker = json.loads((self.run_dir(summary) / "active-step.json").read_text(encoding="utf-8"))
        self.assertEqual((marker["mode"], marker["step_id"]), ("reuse", "world-end-to-end"))
        code2, summary2 = self.run_ci(mode="resume", selective=False)
        self.assertEqual(code2, ci_resume.EXIT_PASS, summary2)
        self.assertTrue(self.records(summary2)["world-end-to-end"]["recovered"])
        self.assertEqual(self.artifacts(summary2), self.artifacts(base))

    def test_interrupted_reuse_with_corrupted_staged_object_blocks(self) -> None:
        self.baseline()

        original = ci_selective.SelectiveContext.apply

        def interrupt(ctx, spec, record, logs_dir):
            if spec.step_id == "world-end-to-end":
                raise KeyboardInterrupt
            return original(ctx, spec, record, logs_dir)

        with mock.patch.object(ci_selective.SelectiveContext, "apply", interrupt):
            code, summary = self.run_ci()
        self.assertEqual(code, ci_resume.EXIT_PAUSED)
        marker = json.loads((self.run_dir(summary) / "active-step.json").read_text(encoding="utf-8"))
        sha = next(iter(marker["record"]["selective"]["observed_outputs"].values()))
        ci_selective.object_path(self.run_dir(summary), sha).write_bytes(b"broken")
        code2, summary2 = self.run_ci(mode="resume", selective=False)
        self.assertEqual((code2, summary2["status"]), (ci_resume.EXIT_BLOCKED, "BLOCKED"))
        self.assertIn("interrupted reuse", summary2["reason"])

    def test_tampered_checkpoint_seal_blocks_resume(self) -> None:
        def pause_after_two(args, cwd, _orig=self.world.run):
            result = _orig(args, cwd)
            if len(args) > 3 and args[3] == "build":
                ci_resume.request_pause(self.state)
            return result

        self.world.run = pause_after_two
        code, summary = self.run_ci(selective=False)
        self.assertEqual(code, ci_resume.EXIT_PAUSED)
        cp = next((self.run_dir(summary) / "checkpoints").glob("002-*.json"))
        data = json.loads(cp.read_text(encoding="utf-8"))
        data["exit"] = 7
        cp.write_text(json.dumps(data), encoding="utf-8")
        code2, summary2 = self.run_ci(mode="resume", selective=False)
        self.assertEqual(code2, ci_resume.EXIT_BLOCKED)
        self.assertIn("seal invalid", summary2["reason"])

    def test_baseline_pointer_rejects_unsafe_or_unapproved_runs(self) -> None:
        self.state.mkdir(parents=True)
        (self.state / "last-passed.json").write_text(json.dumps({"run_id": "../escape"}), encoding="utf-8")
        self.assertIsNone(ci_selective.find_baseline(self.state))
        (self.state / "runs" / "r1").mkdir(parents=True)
        (self.state / "runs" / "r1" / "manifest.json").write_text(json.dumps({"status": "FAILED", "selective_schema": ci_selective.SCHEMA}), encoding="utf-8")
        (self.state / "last-passed.json").write_text(json.dumps({"run_id": "r1"}), encoding="utf-8")
        self.assertIsNone(ci_selective.find_baseline(self.state))

    # --- auxiliares ---

    def _ctx(self) -> ci_selective.SelectiveContext:
        run = self.tmp / "ctx-run"
        (run / "artifacts").mkdir(parents=True, exist_ok=True)
        tools = ci_resume.resolve_tools()
        return ci_selective.SelectiveContext(
            run_dir=run, artifacts_dir=run / "artifacts", repro_dir=run / "repro", repo_root=self.repo,
            game_root=self.repo / "game", tools=tools, tools_fp={}, deps_fp="d", godot_enabled=False,
            profile_repr="economic", enabled=True, baseline_dir=None,
        )

    def _spec(self, step_id: str) -> ci_resume.StepSpec:
        self.world.dll.parent.mkdir(parents=True, exist_ok=True)
        self.world.dll.write_bytes(b"dll")
        art = self.tmp / "ctx-run" / "artifacts"
        specs = {s.step_id: s for s in self.world.plan(ci_resume.resolve_tools(), art, self.tmp / "repro", False)}
        return specs[step_id]

    def _observe(self, step_id: str) -> ci_selective.Observation:
        return self._ctx().begin_step(self._spec(step_id), "10.0.405")


if __name__ == "__main__":
    unittest.main(verbosity=2)
