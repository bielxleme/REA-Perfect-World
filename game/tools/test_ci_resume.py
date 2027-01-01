"""Autotestes da infraestrutura de CI retomavel (CI-RES-01-A).

Uso: python -I -B game/tools/test_ci_resume.py
"""
from __future__ import annotations

import json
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
import contained  # noqa: E402


def _synthetic_plan(art: Path, fail_on_s2: list[bool]) -> list[ci_resume.StepSpec]:
    s1_out = art / "s1" / "data.json"
    s2_out = art / "s2" / "state.db"
    s3_out = art / "s3" / "final.txt"

    def _run_step(step_id: str):
        if step_id == "s1":
            s1_out.parent.mkdir(parents=True, exist_ok=True)
            s1_out.write_text('{"ok":1}', encoding="utf-8")
            return 0, b"sdk 10.0.405\n", b""
        if step_id == "s2":
            s2_out.parent.mkdir(parents=True, exist_ok=True)
            s2_out.write_bytes(b"partial-db")
            Path(str(s2_out) + "-wal").write_bytes(b"stale-wal")
            if fail_on_s2[0]:
                return 1, b"", b"simulated failure in s2\n"
            return 0, b"s2 ok\n", b""
        if step_id == "s3":
            assert s1_out.is_file() and s2_out.is_file()
            s3_out.parent.mkdir(parents=True, exist_ok=True)
            s3_out.write_text("done", encoding="utf-8")
            return 0, b"s3 ok\n", b""
        raise AssertionError(step_id)

    return [
        ci_resume.StepSpec(1, "s1", lambda: ["s1"], declared_outputs=(s1_out,)),
        ci_resume.StepSpec(2, "s2", lambda: ["s2"], declared_outputs=(s2_out,)),
        ci_resume.StepSpec(3, "s3", lambda: ["s3"], declared_outputs=(s3_out,)),
    ]


class CiResumeTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp(prefix="rea-ci-resume-test-"))

    def tearDown(self) -> None:
        import shutil

        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_state_dir_inside_repo_is_refused(self) -> None:
        inside = ci_resume.REPO_ROOT / "game" / "artifacts-bad"
        with self.assertRaisesRegex(contained.Blocked, "outside repository"):
            ci_resume.ensure_outside_repo(inside)

    def test_resume_after_failure_skips_completed_and_cleans_partial_artifacts(self) -> None:
        executed: list[str] = []
        fail_flag = [True]

        def runner(args, cwd):
            step_id = args[0]
            executed.append(step_id)
            if step_id == "s1":
                p = self.state_art / "s1" / "data.json"
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text('{"ok":1}', encoding="utf-8")
                return 0, b"10.0.405\n", b"", {"seconds": 0.1, "cpu_seconds": 0.05, "free_mib_lowest": 4000, "peak_job_mib": 10.0, "peak_supervisor_mib": 8.0, "leftover_processes": 0}
            if step_id == "s2":
                p = self.state_art / "s2" / "state.db"
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_bytes(b"db-bytes")
                Path(str(p) + "-wal").write_bytes(b"wal-bytes")
                if fail_flag[0]:
                    return 2, b"", b"boom\n", {"seconds": 0.1}
                return 0, b"s2-ok\n", b"", {"seconds": 0.2, "cpu_seconds": 0.1, "free_mib_lowest": 3900, "peak_job_mib": 12.0, "peak_supervisor_mib": 8.0, "leftover_processes": 0}
            p = self.state_art / "s3" / "final.txt"
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text("ok", encoding="utf-8")
            return 0, b"s3-ok\n", b"", {"seconds": 0.1, "cpu_seconds": 0.05, "free_mib_lowest": 3950, "peak_job_mib": 11.0, "peak_supervisor_mib": 8.0, "leftover_processes": 0}

        def builder(tools, art, rep, repro):
            self.state_art = art
            return _synthetic_plan(art, fail_flag)

        with mock.patch.object(ci_resume, "compute_source_tree_hash", return_value="src-1"), \
             mock.patch.object(ci_resume, "compute_deps_fingerprint", return_value="deps-1"), \
             mock.patch.object(ci_resume, "available_memory_mb", create=True):
            code, summary = ci_resume.run_ci(mode="start", state_dir=self.tmp, step_runner=runner, plan_builder=builder)
            self.assertEqual(code, ci_resume.EXIT_FAIL)
            self.assertEqual(summary["status"], "FAILED")
            self.assertEqual(executed, ["s1", "s2"])
            self.assertFalse((self.state_art / "s2" / "state.db").exists())
            self.assertFalse((self.state_art / "s2" / "state.db-wal").exists())

            fail_flag[0] = False
            executed.clear()
            code2, summary2 = ci_resume.run_ci(mode="resume", state_dir=self.tmp, step_runner=runner, plan_builder=builder)
            self.assertEqual(code2, ci_resume.EXIT_PASS)
            self.assertEqual(executed, ["s2", "s3"])
            self.assertEqual((summary2["cached"], summary2["ran"], summary2["done"]), (1, 2, 3))

            run_dir = self.tmp / "runs" / summary2["run_id"]
            self.assertLess(len((run_dir / "summary.compact.json").read_bytes()), 2048)
            self.assertTrue((run_dir / "report-full.json").is_file())
            self.assertTrue((run_dir / "logs" / "002-s2.out").is_file())

    def test_fail_closed_when_source_or_artifact_changes(self) -> None:
        def runner(args, cwd):
            step_id = args[0]
            if step_id == "s1":
                p = self.state_art / "s1" / "data.json"
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text('{"ok":1}', encoding="utf-8")
                return 0, b"ok", b"", {"seconds": 0.1}
            return 1, b"", b"stop", {"seconds": 0.1}

        def builder(tools, art, rep, repro):
            self.state_art = art
            return _synthetic_plan(art, [True])

        with mock.patch.object(ci_resume, "compute_source_tree_hash", return_value="hash-A"), \
             mock.patch.object(ci_resume, "compute_deps_fingerprint", return_value="deps-1"):
            code, _ = ci_resume.run_ci(mode="start", state_dir=self.tmp, step_runner=runner, plan_builder=builder)
            self.assertEqual(code, ci_resume.EXIT_FAIL)

        # Mudanca no hash de codigo bloqueia retomada
        with mock.patch.object(ci_resume, "compute_source_tree_hash", return_value="hash-B"), \
             mock.patch.object(ci_resume, "compute_deps_fingerprint", return_value="deps-1"):
            code_mismatch, summary_mismatch = ci_resume.run_ci(mode="resume", state_dir=self.tmp, step_runner=runner, plan_builder=builder)
            self.assertEqual(code_mismatch, ci_resume.EXIT_BLOCKED)
            self.assertEqual(summary_mismatch["status"], "BLOCKED")
            self.assertIn("source_tree_hash", summary_mismatch["reason"])

        # Adulteracao de artefato de checkpoint anterior bloqueia retomada e atualiza status para BLOCKED
        (self.state_art / "s1" / "data.json").write_text('{"tampered":1}', encoding="utf-8")
        with mock.patch.object(ci_resume, "compute_source_tree_hash", return_value="hash-A"), \
             mock.patch.object(ci_resume, "compute_deps_fingerprint", return_value="deps-1"):
            code_b, summary_b = ci_resume.run_ci(mode="resume", state_dir=self.tmp, step_runner=runner, plan_builder=builder)
            self.assertEqual(code_b, ci_resume.EXIT_BLOCKED)
            self.assertEqual(summary_b["status"], "BLOCKED")
            self.assertEqual(summary_b["failed_step"]["step_index"], 1)
            self.assertEqual(ci_resume.query_status(self.tmp)["status"], "BLOCKED")

    def test_low_memory_pre_step_and_during_step_pause_safely(self) -> None:
        def runner(args, cwd):
            step_id = args[0]
            if step_id == "s1":
                p = self.state_art / "s1" / "data.json"
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text("1", encoding="utf-8")
                return 0, b"ok", b"", {"seconds": 0.1}
            raise contained.Blocked("BLOCKED: free memory fell to 900 MiB (floor 1024)")

        def builder(tools, art, rep, repro):
            self.state_art = art
            return _synthetic_plan(art, [False])

        # Queda durante s2 pausa com EXIT_PAUSED (76) e preserva s1
        with mock.patch.object(ci_resume, "compute_source_tree_hash", return_value="h1"), \
             mock.patch.object(ci_resume, "compute_deps_fingerprint", return_value="d1"), \
             mock.patch.object(contained, "free_mb", return_value=4096.0):
            code, summary = ci_resume.run_ci(mode="start", state_dir=self.tmp, memory_wait_seconds=0, step_runner=runner, plan_builder=builder)
            self.assertEqual(code, ci_resume.EXIT_PAUSED)
            self.assertEqual(summary["status"], "PAUSED")
            self.assertEqual(summary["reason"], "LOW_MEMORY_DURING_STEP")
            self.assertEqual(summary["done"], 1)

        # Memoria insuficiente antes de retomar s2 pausa sem perder s1
        with mock.patch.object(ci_resume, "compute_source_tree_hash", return_value="h1"), \
             mock.patch.object(ci_resume, "compute_deps_fingerprint", return_value="d1"), \
             mock.patch.object(contained, "free_mb", return_value=1500.0):
            code2, summary2 = ci_resume.run_ci(mode="resume", state_dir=self.tmp, memory_wait_seconds=0, step_runner=runner, plan_builder=builder)
            self.assertEqual(code2, ci_resume.EXIT_PAUSED)
            self.assertIn("LOW_MEMORY_PRE_STEP", summary2["reason"])
            self.assertEqual(summary2["done"], 1)

    def test_cooperative_pause_and_concurrency_lock(self) -> None:
        with ci_resume.StateLock(self.tmp):
            with self.assertRaisesRegex(contained.Blocked, "already running"):
                with ci_resume.StateLock(self.tmp):
                    pass

        def runner(args, cwd):
            step_id = args[0]
            if step_id == "s1":
                p = self.state_art / "s1" / "data.json"
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text("1", encoding="utf-8")
                ci_resume.request_pause(self.tmp, immediate=False)
                return 0, b"ok", b"", {"seconds": 0.1}
            return 0, b"ok", b"", {"seconds": 0.1}

        def builder(tools, art, rep, repro):
            self.state_art = art
            return _synthetic_plan(art, [False])

        with mock.patch.object(ci_resume, "compute_source_tree_hash", return_value="h1"), \
             mock.patch.object(ci_resume, "compute_deps_fingerprint", return_value="d1"), \
             mock.patch.object(contained, "free_mb", return_value=4096.0):
            code, summary = ci_resume.run_ci(mode="start", state_dir=self.tmp, step_runner=runner, plan_builder=builder)
            self.assertEqual(code, ci_resume.EXIT_PAUSED)
            self.assertEqual(summary["done"], 1)

    def test_full_plan_preserves_123_steps_and_adds_ci_selective_tests(self) -> None:
        tools = {"python": "python.exe", "dotnet": "dotnet.exe", "godot": "godot.exe", "pydeps": None}
        specs = ci_resume.build_step_plan(tools, self.tmp / "art", self.tmp / "repro", reproducible=True)
        # 124 do LOTE051, 9 do LOTE052 (2 headless, 5 recusas, trainer-end-to-end, godot-trainer), 10 do LOTE053 (2, 6, merchant-end-to-end, godot-merchant)
        # e 1 do LOTE054 (godot-ui-foundation) e 11 do LOTE055-A (2 headless, 8 recusas, travel-end-to-end) e 1 do LOTE055-B (godot-travel)
        # e 1 do LOTE056 (godot-minimap) e 1 do LOTE057 (godot-region-map) e 8 do LOTE058-A (2 headless, 5 recusas, long-travel-end-to-end)
        # e 1 do LOTE058-B (godot-long-travel) e 8 do LOTE060-A (2 headless, 5 recusas, crafting-end-to-end)
        # e 1 do LOTE060-B (godot-crafting) e 1 do LOTE061 (godot-npc) e 1 do LOTE062 (godot-hud) e 2 do LOTE062-B (godot-obs, obs-godot-check)
        self.assertEqual(len(specs), 180)
        by_id = {s.step_id: s for s in specs}
        self.assertEqual(len(by_id), len(specs), "step ids must stay unique (selective reuse matches by id)")
        self.assertIn("ci-resume-tests", by_id)
        self.assertEqual(by_id["ci-selective-tests"].index, by_id["ci-resume-tests"].index + 1)
        self.assertEqual(specs[0].step_id, "sdk")
        self.assertEqual([s.step_id for s in specs[-2:]], ["clean-restore", "clean-build"])
        for step_id in ("godot-robustness", "client-godot-check", "godot-field-persistence", "godot-terrain-persistence"):
            self.assertTrue(by_id[step_id].seeded_inputs, f"{step_id} must preserve pre-seeded db")
        client_db = self.tmp / "art" / "client" / "gui-saves.db"
        robustness = by_id["godot-robustness"]
        client_check = by_id["client-godot-check"]
        self.assertIn(ci_resume._seed_path(client_db), by_id["client-end-to-end"].declared_outputs)
        self.assertNotIn(ci_resume._seed_path(client_db), robustness.declared_outputs)
        self.assertIn(self.tmp / "art" / "client" / "gui-saves.robustness.db.seed", robustness.declared_outputs)
        self.assertEqual(
            client_check.seed_sources,
            ((client_db, self.tmp / "art" / "client" / "gui-saves.robustness.db.seed"),),
        )
        world_db = self.tmp / "art" / "world" / "world-gui.db"
        world_step = by_id["world-end-to-end"]
        godot_world = by_id["godot-world"]
        self.assertIn(ci_resume._seed_path(world_db), world_step.declared_outputs)
        self.assertEqual(godot_world.seeded_inputs, (world_db,))
        self.assertEqual(godot_world.seed_sources, ((world_db, ci_resume._seed_path(world_db)),))
        self.assertIn(world_db, godot_world.declared_outputs)
        # Quests, vitality, journey, trainer, merchant e ui-foundation não produzem bancos GUI pré-populados: seus jobs
        # Godot continuam donos das próprias saídas, sem seed de entrada.
        self.assertEqual({p.name for p in by_id["travel-end-to-end"].declared_outputs}, {"travel-result.json", "travel-saves.db", "travel-migration.db"})
        long_travel = by_id["long-travel-end-to-end"]  # LOTE058-A: sem banco semeado, cria e apaga os próprios
        self.assertEqual({p.name for p in long_travel.declared_outputs}, {"long-travel-result.json", "long-travel-saves.db", "long-travel-migration.db"})
        self.assertEqual((long_travel.seeded_inputs, long_travel.seed_sources), ((), ()))
        self.assertTrue(set(str(p) for p in long_travel.declared_outputs) <= {str(part) for part in by_id["independent-validation"].args_fn()})
        crafting = by_id["crafting-end-to-end"]  # LOTE060-A: também sem banco semeado
        self.assertEqual({p.name for p in crafting.declared_outputs}, {"crafting-result.json", "crafting-saves.db", "crafting-migration.db"})
        self.assertEqual((crafting.seeded_inputs, crafting.seed_sources), ((), ()))
        self.assertTrue(set(str(p) for p in crafting.declared_outputs) <= {str(part) for part in by_id["independent-validation"].args_fn()})
        merchant = self.tmp / "art" / "merchant"
        self.assertEqual({p.name for p in by_id["merchant-end-to-end"].declared_outputs}, {"merchant-result.json", "merchant-saves.db", "merchant-migration.db"})
        self.assertEqual(set(by_id["godot-merchant"].declared_outputs), {merchant / "godot-merchant.json", merchant / "merchant-gui.db"})
        ui = self.tmp / "art" / "ui"
        self.assertEqual(set(by_id["godot-ui-foundation"].declared_outputs), {ui / "godot-ui-foundation.json", ui / "ui-gui.db"})
        self.assertIn(str(ui / "ui-gui.db"), [str(part) for part in by_id["independent-validation"].args_fn()])
        for step_id in ("godot-quests", "godot-vitality", "godot-journey", "godot-trainer", "godot-merchant", "godot-ui-foundation"):
            self.assertIn(step_id, by_id)
            self.assertEqual(by_id[step_id].seeded_inputs, ())
            self.assertEqual(by_id[step_id].seed_sources, ())
        # LOTE055-B: a suíte da viagem começa do banco da mercadora e o devolve como saída própria, conferida pelo validador.
        travel_db = self.tmp / "art" / "travel" / "travel-gui.db"
        godot_travel = by_id["godot-travel"]
        self.assertEqual(godot_travel.seeded_inputs, (travel_db,))
        self.assertEqual(godot_travel.seed_sources, ((travel_db, merchant / "merchant-gui.db"),))
        self.assertIn(travel_db, godot_travel.declared_outputs)
        self.assertGreater(godot_travel.index, by_id["godot-merchant"].index)
        self.assertIn(str(travel_db), [str(part) for part in by_id["independent-validation"].args_fn()])
        # LOTE058-B: a suíte longa parte de uma cópia do banco da viagem, sem tocar nele, e devolve a própria saída ao validador.
        long_db = self.tmp / "art" / "long-travel" / "long-travel-gui.db"
        godot_long = by_id["godot-long-travel"]
        self.assertEqual(godot_long.seeded_inputs, (long_db,))
        self.assertEqual(godot_long.seed_sources, ((long_db, travel_db),))
        self.assertEqual(set(godot_long.declared_outputs), {long_db.parent / "godot-long-travel.json", long_db})
        self.assertNotIn(travel_db, godot_long.declared_outputs)
        self.assertGreater(godot_long.index, godot_travel.index)
        self.assertIn(str(long_db), [str(part) for part in by_id["independent-validation"].args_fn()])
        self.assertIn(str(ci_resume.GAME_ROOT / "client" / "region-long-travel-scenario.json"), [str(part) for part in godot_long.args_fn()])
        # LOTE060-B: a oficina parte de uma cópia do banco da suíte longa, sem tocar nele, e devolve a própria saída ao validador.
        craft_db = self.tmp / "art" / "crafting" / "crafting-gui.db"
        godot_craft = by_id["godot-crafting"]
        self.assertEqual(godot_craft.seeded_inputs, (craft_db,))
        self.assertEqual(godot_craft.seed_sources, ((craft_db, long_db),))
        self.assertEqual(set(godot_craft.declared_outputs), {craft_db.parent / "godot-crafting.json", craft_db})
        self.assertNotIn(long_db, godot_craft.declared_outputs)
        self.assertGreater(godot_craft.index, godot_long.index)
        self.assertIn(str(craft_db), [str(part) for part in by_id["independent-validation"].args_fn()])
        self.assertIn(str(ci_resume.GAME_ROOT / "client" / "region-crafting-scenario.json"), [str(part) for part in godot_craft.args_fn()])
        # LOTE061: a suíte dos personagens tem banco próprio, sem semente, sobre o cenário 0.18.0, também conferido pelo validador.
        npc_db = self.tmp / "art" / "npc" / "npc-gui.db"
        godot_npc = by_id["godot-npc"]
        self.assertEqual(set(godot_npc.declared_outputs), {npc_db.parent / "godot-npc.json", npc_db})
        self.assertEqual((godot_npc.seeded_inputs, godot_npc.seed_sources), ((), ()))
        self.assertIn(str(npc_db), [str(part) for part in by_id["independent-validation"].args_fn()])
        self.assertIn(str(ci_resume.GAME_ROOT / "client" / "region-crafting-scenario.json"), [str(part) for part in godot_npc.args_fn()])
        # LOTE062: a suíte do HUD segue o mesmo desenho: banco próprio, sem semente, cenário 0.18.0 e conferido pelo validador.
        hud_db = self.tmp / "art" / "hud" / "hud-gui.db"
        godot_hud = by_id["godot-hud"]
        self.assertEqual(set(godot_hud.declared_outputs), {hud_db.parent / "godot-hud.json", hud_db})
        self.assertEqual((godot_hud.seeded_inputs, godot_hud.seed_sources), ((), ()))
        self.assertIn(str(hud_db), [str(part) for part in by_id["independent-validation"].args_fn()])
        self.assertIn(str(ci_resume.GAME_ROOT / "client" / "region-crafting-scenario.json"), [str(part) for part in godot_hud.args_fn()])
        # LOTE062-B: a observabilidade tem banco e pasta de registro próprios; a conferência em Python vem logo depois da suíte.
        obs_dir = self.tmp / "art" / "obs"
        godot_obs = by_id["godot-obs"]
        self.assertEqual(set(godot_obs.declared_outputs),
                         {obs_dir / "godot-observability.json", obs_dir / "godot-observability.json.obs.jsonl",
                          obs_dir / "godot-observability.json.logs.json", obs_dir / "obs-gui.db"})
        self.assertEqual((godot_obs.seeded_inputs, godot_obs.seed_sources), ((), ()))
        self.assertIn(str(obs_dir / "obs-gui.db"), [str(part) for part in by_id["independent-validation"].args_fn()])
        self.assertIn(str(obs_dir / "logs"), [str(part) for part in godot_obs.args_fn()])
        self.assertEqual(by_id["obs-godot-check"].index, godot_obs.index + 1)
        # LOTE056: o minimapa tem banco próprio, sem semente, também conferido pelo validador.
        minimap_db = self.tmp / "art" / "minimap" / "minimap-gui.db"
        self.assertEqual(set(by_id["godot-minimap"].declared_outputs), {minimap_db.parent / "godot-minimap.json", minimap_db})
        self.assertEqual(by_id["godot-minimap"].seeded_inputs, ())
        self.assertIn(str(minimap_db), [str(part) for part in by_id["independent-validation"].args_fn()])
        # LOTE057: o mapa regional também.
        region_map_db = self.tmp / "art" / "region-map" / "region-map-gui.db"
        self.assertEqual(set(by_id["godot-region-map"].declared_outputs), {region_map_db.parent / "godot-region-map.json", region_map_db})
        self.assertEqual(by_id["godot-region-map"].seeded_inputs, ())
        self.assertIn(str(region_map_db), [str(part) for part in by_id["independent-validation"].args_fn()])
        drops_crowd_outs = [p.name for p in by_id["godot-drops-crowd"].declared_outputs]
        self.assertEqual(drops_crowd_outs, ["godot-drops-crowd.json"])

    def test_observability_records_are_sealed_by_the_checkpoint(self) -> None:
        # LOTE062-B: tudo o que obs-godot-check lê de godot-obs é saída declarada; mexido, o checkpoint bloqueia a retomada.
        import ci_selective
        import test_obs_report

        tools = {"dotnet": "dotnet", "python": "python", "godot": "godot"}
        specs = ci_resume.build_step_plan(tools, self.tmp / "art", self.tmp / "repro", reproducible=False)
        step = {s.step_id: s for s in specs}["godot-obs"]
        consumed = ["godot-observability.json", "godot-observability.json.obs.jsonl", test_obs_report.BUNDLE]
        paths = {p.name: p for p in step.declared_outputs}
        self.assertLessEqual(set(consumed), set(paths))
        for path in step.declared_outputs:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(b'{"evidencia":"' + path.name.encode() + b'"}')
        checkpoint = self.tmp / ci_resume.checkpoint_filename(step)
        record = {"step_index": step.index, "step_id": step.step_id,
                  "output_digests": {str(p): ci_resume.file_hash(p) for p in step.declared_outputs}}
        checkpoint.write_text(json.dumps(ci_selective.seal(record)), encoding="utf-8")
        self.assertEqual(ci_resume.verify_checkpoint(checkpoint, step)["step_id"], "godot-obs")
        damages = {"alterado": lambda p: p.write_bytes(p.read_bytes() + b" "), "apagado": Path.unlink,
                   "cortado": lambda p: p.write_bytes(p.read_bytes()[:5])}
        for name in consumed:
            for label, damage in damages.items():
                with self.subTest(file=name, damage=label):
                    original = paths[name].read_bytes()
                    damage(paths[name])
                    with self.assertRaisesRegex(contained.Blocked, "missing or altered artifact"):
                        ci_resume.verify_checkpoint(checkpoint, step)
                    paths[name].write_bytes(original)
        self.assertEqual(ci_resume.verify_checkpoint(checkpoint, step)["step_id"], "godot-obs")

    def test_missing_seed_before_step_persists_blocked_status(self) -> None:
        def builder(tools, art, rep, repro):
            db = art / "client" / "gui-saves.db"
            return [
                ci_resume.StepSpec(
                    1,
                    "needs-seed",
                    lambda: ["must-not-run"],
                    declared_outputs=(art / "client" / "report.json",),
                    seeded_inputs=(db,),
                )
            ]

        def runner(args, cwd):
            self.fail("runner must not execute without its required seed")

        with mock.patch.object(ci_resume, "compute_source_tree_hash", return_value="h1"), \
             mock.patch.object(ci_resume, "compute_deps_fingerprint", return_value="d1"), \
             mock.patch.object(contained, "free_mb", return_value=4096.0):
            code, summary = ci_resume.run_ci(mode="start", state_dir=self.tmp, step_runner=runner, plan_builder=builder)
        self.assertEqual(code, ci_resume.EXIT_BLOCKED)
        self.assertEqual(summary["status"], "BLOCKED")
        self.assertEqual(summary["done"], 0)
        self.assertEqual(ci_resume.query_status(self.tmp)["status"], "BLOCKED")

    def test_interrupt_and_checkpoint_write_failure_persist_terminal_state(self) -> None:
        def builder(tools, art, rep, repro):
            output = art / "result.json"
            self.terminal_output = output
            return [ci_resume.StepSpec(1, "s1", lambda: ["s1"], declared_outputs=(output,))]

        def interrupted(args, cwd):
            raise KeyboardInterrupt

        with mock.patch.object(ci_resume, "compute_source_tree_hash", return_value="h1"), \
             mock.patch.object(ci_resume, "compute_deps_fingerprint", return_value="d1"), \
             mock.patch.object(contained, "free_mb", return_value=4096.0):
            code, summary = ci_resume.run_ci(mode="start", state_dir=self.tmp, step_runner=interrupted, plan_builder=builder)
        self.assertEqual((code, summary["status"], summary["reason"]), (ci_resume.EXIT_PAUSED, "PAUSED", "COORDINATOR_INTERRUPTED"))

        # Start a separate run: its command succeeds, but atomic checkpoint
        # persistence fails after execution and must not leave RUNNING.
        second = Path(tempfile.mkdtemp(prefix="rea-ci-checkpoint-write-test-"))
        self.addCleanup(lambda: __import__("shutil").rmtree(second, ignore_errors=True))

        def runner(args, cwd):
            self.terminal_output.parent.mkdir(parents=True, exist_ok=True)
            self.terminal_output.write_text("ok", encoding="utf-8")
            return 0, b"ok", b"", {"seconds": 0.1}

        original_write = ci_resume.atomic_write_json

        def fail_checkpoint(destination, value):
            if destination.name == "001-s1.json":
                raise OSError("simulated checkpoint disk error")
            return original_write(destination, value)

        with mock.patch.object(ci_resume, "compute_source_tree_hash", return_value="h1"), \
             mock.patch.object(ci_resume, "compute_deps_fingerprint", return_value="d1"), \
             mock.patch.object(contained, "free_mb", return_value=4096.0), \
             mock.patch.object(ci_resume, "atomic_write_json", side_effect=fail_checkpoint):
            code2, summary2 = ci_resume.run_ci(mode="start", state_dir=second, step_runner=runner, plan_builder=builder)
        self.assertEqual((code2, summary2["status"]), (ci_resume.EXIT_FAIL, "FAILED"))

    def test_versioned_seed_snapshots_survive_later_resume(self) -> None:
        fail_tail = [True]
        executed: list[str] = []

        def builder(tools, art, rep, repro):
            db = art / "client" / "gui-saves.db"
            base = ci_resume._seed_path(db)
            robust = art / "client" / "gui-saves.robustness.db.seed"
            self.snapshot_db = db
            return [
                ci_resume.StepSpec(1, "producer", lambda: ["producer"], declared_outputs=(base,), post_hook=lambda _, __: ci_resume._save_seed(db, base)),
                ci_resume.StepSpec(2, "robust", lambda: ["robust"], declared_outputs=(robust,), seeded_inputs=(db,), post_hook=lambda _, __: ci_resume._save_seed(db, robust)),
                ci_resume.StepSpec(3, "consumer", lambda: ["consumer"], declared_outputs=(art / "consumer.json",), seeded_inputs=(db,), seed_sources=((db, robust),)),
                ci_resume.StepSpec(4, "tail", lambda: ["tail"], declared_outputs=(art / "tail.json",)),
            ]

        def runner(args, cwd):
            step = args[0]
            executed.append(step)
            if step == "producer":
                self.snapshot_db.parent.mkdir(parents=True, exist_ok=True)
                self.snapshot_db.write_bytes(b"BASE")
            elif step == "robust":
                self.assertEqual(self.snapshot_db.read_bytes(), b"BASE")
                self.snapshot_db.write_bytes(b"ROBUST")
            elif step == "consumer":
                self.assertEqual(self.snapshot_db.read_bytes(), b"ROBUST")
                (self.snapshot_db.parent.parent / "consumer.json").write_text("ok", encoding="utf-8")
            elif step == "tail":
                if fail_tail[0]:
                    return 1, b"", b"tail fail", {"seconds": 0.1}
                (self.snapshot_db.parent.parent / "tail.json").write_text("ok", encoding="utf-8")
            return 0, b"ok", b"", {"seconds": 0.1}

        with mock.patch.object(ci_resume, "compute_source_tree_hash", return_value="h1"), \
             mock.patch.object(ci_resume, "compute_deps_fingerprint", return_value="d1"), \
             mock.patch.object(contained, "free_mb", return_value=4096.0):
            first, _ = ci_resume.run_ci(mode="start", state_dir=self.tmp, step_runner=runner, plan_builder=builder)
            self.assertEqual(first, ci_resume.EXIT_FAIL)
            fail_tail[0] = False
            second, summary = ci_resume.run_ci(mode="resume", state_dir=self.tmp, step_runner=runner, plan_builder=builder)
        self.assertEqual(second, ci_resume.EXIT_PASS)
        self.assertEqual(executed, ["producer", "robust", "consumer", "tail", "tail"])
        self.assertEqual(summary["done"], 4)

    def test_missing_declared_output_updates_status_after_previous_failure(self) -> None:
        fail_s2 = [True]

        def builder(tools, art, rep, repro):
            s1 = art / "s1.json"
            s2 = art / "s2.json"
            return [
                ci_resume.StepSpec(1, "s1", lambda: ["s1"], declared_outputs=(s1,)),
                ci_resume.StepSpec(2, "s2", lambda: ["s2"], declared_outputs=(s2,)),
            ]

        def runner(args, cwd):
            if args[0] == "s1":
                self.art_s1.parent.mkdir(parents=True, exist_ok=True)
                self.art_s1.write_text("1", encoding="utf-8")
                return 0, b"ok", b"", {"seconds": 0.1}
            if fail_s2[0]:
                return 1, b"", b"s2-failed", {"seconds": 0.1}
            # Retorna 0 sem criar declared_output s2.json
            return 0, b"ok-without-output", b"", {"seconds": 0.1}

        def wrapped(tools, art, rep, repro):
            self.art_s1 = art / "s1.json"
            return builder(tools, art, rep, repro)

        with mock.patch.object(ci_resume, "compute_source_tree_hash", return_value="h1"), \
             mock.patch.object(ci_resume, "compute_deps_fingerprint", return_value="d1"), \
             mock.patch.object(contained, "free_mb", return_value=4096.0):
            c1, s1 = ci_resume.run_ci(mode="start", state_dir=self.tmp, step_runner=runner, plan_builder=wrapped)
            self.assertEqual((c1, s1["status"], s1["failed_step"]["step_id"]), (ci_resume.EXIT_FAIL, "FAILED", "s2"))
            fail_s2[0] = False
            c2, s2 = ci_resume.run_ci(mode="resume", state_dir=self.tmp, step_runner=runner, plan_builder=wrapped)
            self.assertEqual(c2, ci_resume.EXIT_BLOCKED)
            self.assertEqual(s2["status"], "BLOCKED")
            self.assertIn("declared output missing", s2["reason"])
            self.assertEqual(ci_resume.query_status(self.tmp)["status"], "BLOCKED")

    def test_seeded_db_input_is_preserved_and_restored_across_resume(self) -> None:
        fail_once = [True]

        def builder(tools, art, rep, repro):
            db = art / "client" / "gui-saves.db"
            report = art / "client" / "godot-robustness.json"
            return [
                ci_resume.StepSpec(
                    1,
                    "e2e",
                    lambda: ["e2e"],
                    declared_outputs=(ci_resume._seed_path(db),),
                    post_hook=lambda _, __: ci_resume._save_seeds((db,)),
                ),
                ci_resume.StepSpec(
                    2,
                    "godot-robustness",
                    lambda: ["godot-robustness"],
                    declared_outputs=(report, db),
                    seeded_inputs=(db,),
                ),
            ]

        def runner(args, cwd):
            db = self.tmp_db
            if args[0] == "e2e":
                db.parent.mkdir(parents=True, exist_ok=True)
                db.write_bytes(b"SEED-REV1-REV2")
                return 0, b"ok", b"", {"seconds": 0.1}
            self.assertEqual(db.read_bytes(), b"SEED-REV1-REV2")
            db.write_bytes(b"MUTATED-BY-GODOT")
            Path(str(db) + "-wal").write_bytes(b"wal")
            if fail_once[0]:
                return 1, b"", b"transient", {"seconds": 0.1}
            (db.parent / "godot-robustness.json").write_text('{"checks": 506}', encoding="utf-8")
            return 0, b"ok", b"", {"seconds": 0.1}

        def wrapped_builder(tools, art, rep, repro):
            self.tmp_db = art / "client" / "gui-saves.db"
            return builder(tools, art, rep, repro)

        with mock.patch.object(ci_resume, "compute_source_tree_hash", return_value="h1"), \
             mock.patch.object(ci_resume, "compute_deps_fingerprint", return_value="d1"), \
             mock.patch.object(contained, "free_mb", return_value=4096.0):
            c1, s1 = ci_resume.run_ci(mode="start", state_dir=self.tmp, step_runner=runner, plan_builder=wrapped_builder)
            self.assertEqual(c1, ci_resume.EXIT_FAIL)
            self.assertEqual(s1["done"], 1)
            fail_once[0] = False
            c2, s2 = ci_resume.run_ci(mode="resume", state_dir=self.tmp, step_runner=runner, plan_builder=wrapped_builder)
            self.assertEqual(c2, ci_resume.EXIT_PASS)
            self.assertEqual((s2["cached"], s2["ran"], s2["done"]), (1, 1, 2))
            self.assertEqual(self.tmp_db.read_bytes(), b"MUTATED-BY-GODOT")


class GitIdentityTests(unittest.TestCase):
    def test_legacy_resume_status_and_written_reports_keep_original_head(self):
        manifest = {"run_id": "legacy", "status": "FAILED", "profile": "economic",
                    "reproducible": True, "git_head": "ref: refs/he", "total_steps": 0,
                    "source_tree_hash": "source", "env_fingerprint": "env",
                    "tools_fingerprint": {}, "deps_fingerprint": "deps"}
        ci_resume._validate_manifest_for_resume(
            manifest, source_hash="source", env_fp="env", tools_fp={}, deps_fp="deps", reproducible=True,
        )
        with tempfile.TemporaryDirectory(prefix="rea-legacy-identity-") as folder:
            root = Path(folder)
            run = root / "runs" / "legacy"
            run.mkdir(parents=True)
            ci_resume.atomic_write_json(root / "current-run.json", {"run_id": "legacy"})
            ci_resume.atomic_write_json(run / "manifest.json", manifest)
            ci_resume._write_reports(run, manifest, [], 0, 0)
            status = ci_resume.query_status(root)
            self.assertEqual(status["git_head"], "ref: refs/he")
            self.assertEqual(status["git_head_status"], "UNVERIFIED")
            self.assertEqual(status["git_head_reason"], "legacy_manifest_without_resolution_metadata")
            for name in ("manifest.json", "summary.compact.json", "report-full.json"):
                data = ci_resume.read_json(run / name)
                if name == "report-full.json":
                    data = data["manifest"]
                self.assertEqual(data["git_head"], "ref: refs/he")

    def test_real_git_loose_packed_and_detached(self):
        with tempfile.TemporaryDirectory(prefix="rea-git-identity-") as folder:
            root = Path(folder)

            def git(*args):
                return ci_resume.subprocess.run(
                    ["git", "-c", "user.name=REA test", "-c", "user.email=test@example.invalid",
                     "-c", "commit.gpgsign=false", *args], cwd=root, check=True,
                    capture_output=True, text=True,
                ).stdout.strip()

            git("init")
            git("commit", "--allow-empty", "-m", "identity fixture")
            expected = git("rev-parse", "HEAD")
            for mode in ("loose", "packed", "detached"):
                if mode == "packed":
                    git("pack-refs", "--all", "--prune")
                elif mode == "detached":
                    git("checkout", "--detach", expected)
                with self.subTest(mode=mode):
                    identity = ci_resume.read_git_identity(root)
                    self.assertEqual(identity, {"git_head": expected, "git_head_status": "VERIFIED", "git_head_reason": ""})
                    self.assertEqual(ci_resume.read_git_head(root), expected)

    def test_resolution_failures_are_explicit(self):
        cases = [
            (FileNotFoundError(), "git_unavailable_or_unreadable_repository"),
            (ci_resume.subprocess.TimeoutExpired("git", 5), "git_resolution_timeout"),
            (ci_resume.subprocess.CompletedProcess([], 128, "", "private details"), "git_resolution_failed_exit_128"),
            (ci_resume.subprocess.CompletedProcess([], 0, "ref: refs/he", ""), "invalid_git_object_id"),
            (ci_resume.subprocess.CompletedProcess([], 0, "a" * 40 + "\nextra", ""), "invalid_git_object_id"),
        ]
        for value, reason in cases:
            kwargs = {"side_effect": value} if isinstance(value, Exception) else {"return_value": value}
            with self.subTest(reason=reason), mock.patch.object(ci_resume.subprocess, "run", **kwargs):
                self.assertEqual(ci_resume.read_git_identity(), {
                    "git_head": "UNVERIFIED", "git_head_status": "UNVERIFIED", "git_head_reason": reason,
                })

    def test_json_and_compact_preserve_legacy_and_full_identity(self):
        legacy = {"run_id": "fixture", "status": "PASSED", "profile": "economic",
                  "reproducible": True, "git_head": "ref: refs/he", "total_steps": 0}
        for identity in ({}, {"git_head": "a" * 40, "git_head_status": "VERIFIED", "git_head_reason": ""},
                         {"git_head": "UNVERIFIED", "git_head_status": "UNVERIFIED", "git_head_reason": "git_resolution_timeout"}):
            manifest = {**legacy, **identity}
            summary = ci_resume._build_compact_summary(manifest, [], 0, 0)
            self.assertEqual(json.loads(json.dumps(summary))["git_head"], manifest["git_head"])
            line = ci_resume._format_compact_line(summary)
            expected = "a" * 12 if identity.get("git_head_status") == "VERIFIED" else manifest["git_head"]
            self.assertIn("head=" + expected, line)
            self.assertEqual(legacy["git_head"], "ref: refs/he")


if __name__ == "__main__":
    unittest.main(verbosity=2)
