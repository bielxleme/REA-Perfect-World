from __future__ import annotations

import json
import io
import os
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from toolkit.core.foundation import Config, IREnvelope, ModuleManifest, Provenance, Registry, Task, demo, file_hash, sha256, verify_file_hash
from toolkit.interfaces.cli import main as cli_main


class TK00Tests(unittest.TestCase):
    def test_config_profiles_and_protected_sources(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            config = Config.from_mapping({"workspace_root": str(root / "workspace"), "original_source_roots": [str(root / "original")], "private_record_roots": [str(root / "records")]})
            self.assertEqual(config.profile.name, "economic")
            self.assertFalse(config.profile.enforced)
            self.assertEqual(config.output("cache", "x.json"), root / "workspace" / "cache" / "x.json")
            with self.assertRaises(ValueError): Config.from_mapping({"workspace_root": str(root / "original" / "bad"), "original_source_roots": [str(root / "original")]})
            with self.assertRaises(ValueError): Config.from_mapping({"workspace_root": "relative-workspace"})
            with self.assertRaises(ValueError): config.output("cache", "..\\outside.json")

    def test_config_rejects_resolved_redirection_to_protected_root(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); workspace = root / "workspace"; source = root / "original"; workspace.mkdir(); source.mkdir()
            try:
                os.symlink(source, workspace / "cache", target_is_directory=True)
            except OSError as error:
                self.skipTest(f"directory redirection unavailable in this session: {error}")
            config = Config.from_mapping({"workspace_root": str(workspace), "original_source_roots": [str(source)]})
            with self.assertRaises(ValueError): config.output("cache", "attempt.json")

    def test_registry_rejects_duplicate_and_missing_dependency(self) -> None:
        registry = Registry(); validator = ModuleManifest("validator", "0.1.0", ("validate",), ("json",), ("report",)); registry.register(validator)
        registry.register(ModuleManifest("batch", "0.1.0", ("batch",), ("json",), ("report",), dependencies=("validator",)))
        with self.assertRaises(ValueError): registry.register(validator)
        with self.assertRaises(ValueError): Registry().register(ModuleManifest("missing", "0.1.0", (), (), (), dependencies=("none",)))
        with self.assertRaises(ValueError): Registry().register(ModuleManifest("self-cycle", "0.1.0", (), (), (), dependencies=("self-cycle",)))
        with self.assertRaises(ValueError): Registry().register(ModuleManifest("cycle-a", "0.1.0", (), (), (), dependencies=("cycle-b",)))

    def test_ir_unknown_values_and_integrity(self) -> None:
        ir = IREnvelope("ir:1", "old:1", "synthetic", "0.1", Provenance("synthetic://fixture", "a" * 64, "fixture", "0.1", "b" * 64), {"known": 7}, {"opaque": "synthetic://raw"}).as_dict()
        self.assertIn("opaque", ir["unknown"])
        self.assertEqual(ir["classifications"]["evidence"], "EXPERIMENTAL")
        digest = sha256(ir); changed = dict(ir); changed["payload"] = {"known": 8}
        self.assertNotEqual(digest, sha256(changed))
        with self.assertRaises(ValueError): Provenance("synthetic://fixture", "z" * 64, "fixture", "0.1", "b" * 64).validate()

    def test_file_hash_detects_corruption(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            artifact = Path(folder) / "fixture.bin"; artifact.write_bytes(b"synthetic-original")
            digest = file_hash(artifact)
            self.assertTrue(verify_file_hash(artifact, digest))
            artifact.write_bytes(b"synthetic-corrupted")
            self.assertFalse(verify_file_hash(artifact, digest))
            with self.assertRaises(ValueError): verify_file_hash(artifact, "not-a-sha256")

    def test_determinism_two_independent_runs(self) -> None:
        self.assertEqual(sha256(demo()), sha256(demo()))

    def test_states_checkpoint_and_cancellation(self) -> None:
        task = Task("synthetic"); task.transition("RUNNING"); task.checkpoint("a" * 64); task.cancel(); task.transition("CANCELLED")
        self.assertTrue(task.cancellation_requested)
        with self.assertRaises(ValueError): task.transition("RUNNING")

    def test_fixtures_and_no_ai_dependency(self) -> None:
        root = Path(__file__).parents[1]
        valid = json.loads((root / "fixtures" / "synthetic-module-manifest.json").read_text(encoding="utf-8")); ModuleManifest(**valid).validate()
        invalid = json.loads((root / "fixtures" / "invalid-module-manifest.json").read_text(encoding="utf-8"))
        with self.assertRaises(ValueError): ModuleManifest(**invalid).validate()
        self.assertIn("dependencies = []", (root / "pyproject.toml").read_text(encoding="utf-8"))

    def test_cli_returns_structured_error_for_invalid_manifest(self) -> None:
        root = Path(__file__).parents[1]
        stream = io.StringIO()
        with patch("sys.argv", ["rea-toolkit", "validate-manifest", str(root / "fixtures" / "invalid-module-manifest.json")]), redirect_stdout(stream):
            self.assertEqual(cli_main(), 2)
        result = json.loads(stream.getvalue())
        self.assertFalse(result["valid"])
        self.assertEqual(result["error_type"], "ValueError")


if __name__ == "__main__": unittest.main()
