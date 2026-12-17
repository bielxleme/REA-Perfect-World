from __future__ import annotations

import hashlib
import json
import os
import threading
import time
import subprocess
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from toolkit.batch.processor import BatchProcessor, BatchTask
from toolkit.conversion.data_converter import (
    AggregateExecutionLock, AggregateLimitError, AuthorizedSource, ConversionError, ConverterManifest, ConverterRegistry,
    DataConverter, SourceRegistry, SourceSafetyError,
)
from toolkit.core.foundation import Config, canonical, sha256


def source(category: str = "experience_progression", records: list[dict] | None = None, **changes: object) -> dict:
    raw = {"source_scope": "synthetic", "format": "json-ir", "category": category, "classification": "EXPERIMENTAL", "limitations": ["synthetic fixture"], "records": records or [{"original_id": "level:1", "index": 1, "known": {"experience": 100}, "unknown": {"opaque": ["preserved"]}}]}
    raw.update(changes); return raw


class TK03Tests(unittest.TestCase):
    def test_01_authorized_source_identification_and_integrity(self) -> None:
        with TemporaryDirectory() as folder:
            path = Path(folder) / "source.json"; raw = source(source_scope="investigative_ir"); data = canonical(raw); path.write_bytes(data)
            registry = SourceRegistry(); registry.register(AuthorizedSource("one", str(path), "experience_progression", "conversion", ("convert",), sha256(data)))
            self.assertEqual(registry.read_verified("one"), data)

    def test_02_rejects_unauthorized_and_hash_changed_source(self) -> None:
        registry = SourceRegistry()
        with self.assertRaises(SourceSafetyError): registry.read_verified("missing")
        with TemporaryDirectory() as folder:
            path = Path(folder) / "source.json"; path.write_bytes(b"one"); registry.register(AuthorizedSource("one", str(path), "experience_progression", "conversion", ("convert",), sha256(b"one"))); path.write_bytes(b"two")
            with self.assertRaises(SourceSafetyError): registry.read_verified("one")

    def test_03_rejects_incompatible_format_and_category(self) -> None:
        with self.assertRaises(ConversionError): DataConverter().convert(source(format="binary"), source_hash="a" * 64)
        with self.assertRaises(ConversionError): DataConverter().convert(source(category="unknown"), source_hash="a" * 64)

    def test_04_source_destination_and_path_protection(self) -> None:
        with TemporaryDirectory() as folder:
            root = Path(folder); path = root / "source.json"; path.write_bytes(b"x")
            registry = SourceRegistry()
            with self.assertRaises(ValueError): registry.register(AuthorizedSource("bad", "relative.json", "experience_progression", "conversion", ("convert",), sha256(b"x")))
            registry.register(AuthorizedSource("one", str(path), "experience_progression", "conversion", ("convert",), sha256(b"x")))
            with self.assertRaises(ValueError): registry.register(AuthorizedSource("two", str(path), "experience_progression", "conversion", ("convert",), sha256(b"x")))

    def test_05_redirection_protection_when_available(self) -> None:
        with TemporaryDirectory() as folder:
            root = Path(folder); target = root / "target.json"; target.write_bytes(b"x"); link = root / "link.json"
            try: os.symlink(target, link)
            except OSError as error: self.skipTest(f"symlink fixture unavailable: {error}")
            registry = SourceRegistry(); registry.register(AuthorizedSource("link", str(link), "experience_progression", "conversion", ("convert",), sha256(b"x")))
            with self.assertRaises(SourceSafetyError): registry.read_verified("link")

    def test_elevated_symlink_fixtures_when_provided(self) -> None:
        root_text = os.environ.get("REA_TK03_ELEVATED_FIXTURES")
        if not root_text: self.skipTest("elevated synthetic fixtures not supplied")
        root = Path(root_text); registry = SourceRegistry()
        registry.register(AuthorizedSource("file-link", str(root / "file-link.txt"), "experience_progression", "conversion", ("convert",), sha256(b"synthetic-only")))
        registry.register(AuthorizedSource("directory-link", str(root / "directory-link" / "nested.txt"), "experience_progression", "conversion", ("convert",), sha256(b"synthetic-nested")))
        with self.assertRaises(SourceSafetyError): registry.read_verified("file-link")
        with self.assertRaises(SourceSafetyError): registry.read_verified("directory-link")

    def test_p0_junction_and_aggregate_gate_when_available(self) -> None:
        with TemporaryDirectory() as folder:
            root = Path(folder); target = root / "target"; target.mkdir(); (target / "source.json").write_bytes(b"x"); junction = root / "junction"
            created = subprocess.run(["cmd", "/c", "mklink", "/J", str(junction), str(target)], capture_output=True).returncode == 0
            if not created: self.skipTest("junction fixture unavailable in this session")
            registry = SourceRegistry(); registry.register(AuthorizedSource("junction", str(junction / "source.json"), "experience_progression", "conversion", ("convert",), sha256(b"x")))
            with self.assertRaises(SourceSafetyError): registry.read_verified("junction")
        with AggregateExecutionLock():
            with self.assertRaises(AggregateLimitError):
                with AggregateExecutionLock(): pass

    def test_06_converter_registry(self) -> None:
        registry = ConverterRegistry(); manifest = ConverterManifest("synthetic", "1", ("experience_progression",)); registry.register(manifest)
        with self.assertRaises(ValueError): registry.register(manifest)

    def test_07_08_synthetic_experience_and_classes(self) -> None:
        converter = DataConverter(); xp = converter.convert(source(), source_hash="a" * 64)
        classes = converter.convert(source("class_configuration", [{"original_id": "class:1", "index": 1, "known": {"name": "synthetic"}, "unknown": {"field": 9}}]), source_hash="b" * 64)
        self.assertEqual(xp["records"][0]["known"]["experience"], 100); self.assertEqual(classes["ir_type"], "class_configuration")

    def test_synthetic_weapon_armor_accessory_schemas(self) -> None:
        converter = DataConverter()
        for category in ("weapon", "armor", "accessory"):
            converted = converter.convert(source(category, [{"original_id": category+":1", "index": 1, "known": {"category": category, "level_required": 1}, "unknown": {"opaque": True}}]), source_hash="a" * 64)
            self.assertEqual(converted["ir_type"], category); self.assertEqual(converted["records"][0]["unknown"], {"opaque": True})

    def test_monster_type_and_definition_conversion_preserve_direct_values(self) -> None:
        converter = DataConverter()
        monster_type = {"original_id": "monster_type:14", "index": 0, "known": {"original_id": 14}, "unknown": {"opaque_record": {"record_sha256": "a" * 64}}}
        essence = {"original_id": "monster_essence:3619", "index": 0, "known": {
            "original_id": 3619, "display_name": "synthetic", "property_text": "", "description_text": "", "size": 1.25,
            "level": 8, "strategy_id": 77, "hp": 465, "physical_defense": 159, "walk_speed": 2.0,
            "run_speed": 3.3, "sight_range": 32.0, "aggro_range": 15.0, "selectable_role_flag": 0,
        }, "unknown": {"opaque_record": {"record_sha256": "b" * 64}}}
        self.assertEqual(converter.convert(source("monster_type", [monster_type], classification="PARTIAL"), source_hash="a" * 64)["records"][0]["known"]["original_id"], 14)
        converted = converter.convert(source("monster_essence", [essence], classification="PARTIAL"), source_hash="b" * 64)
        self.assertEqual(converted["records"][0]["known"]["hp"], 465)
        self.assertEqual(converted["records"][0]["unknown"], essence["unknown"])

    def test_monster_definition_rejects_missing_or_nonfinite_direct_fields(self) -> None:
        record = {"original_id": "monster_essence:1", "known": {"original_id": 1}, "unknown": {}}
        with self.assertRaisesRegex(ConversionError, "uint32"):
            DataConverter().convert(source("monster_essence", [record], classification="PARTIAL"), source_hash="a" * 64)
        record["known"] = {"original_id": 1, "level": 1, "strategy_id": 0, "hp": 1, "physical_defense": 1, "selectable_role_flag": 0, "size": float("nan"), "walk_speed": 1.0, "run_speed": 1.0, "sight_range": 1.0, "aggro_range": 1.0}
        with self.assertRaisesRegex(ConversionError, "finite"):
            DataConverter().convert(source("monster_essence", [record], classification="PARTIAL"), source_hash="a" * 64)

    def test_monster_type_reference_states_require_proven_representation(self) -> None:
        resolver = DataConverter.resolve_monster_type_reference
        self.assertEqual(resolver({"representation": "unknown"}, {})["state"], "NOT_DECODED")
        self.assertEqual(resolver({"representation": "proven-monster-type-id", "original_id": 14}, {14: ["monster_type:14"]})["state"], "RESOLVED")
        self.assertEqual(resolver({"representation": "proven-monster-type-id", "original_id": 14}, {14: ["a", "b"]})["state"], "AMBIGUOUS")
        self.assertEqual(resolver({"representation": "proven-monster-type-id", "original_id": -1}, {})["state"], "INVALID")

    def test_addon_conversion_preserves_structural_values(self) -> None:
        raw = source("equipment_addon", [{"original_id": "equipment_addon:7", "index": 0, "known": {"original_id": 7, "type_or_parameter_metadata": 3, "argument_words": [4, 9, 0xfffffffc]}, "unknown": {"opaque_record": {"record_sha256": "a" * 64}}}], classification="PARTIAL")
        converted = DataConverter().convert(raw, source_hash="a" * 64)
        self.assertEqual(converted["ir_type"], "equipment_addon")
        self.assertEqual(converted["records"][0]["known"]["argument_words"], [4, 9, 0xfffffffc])

    def test_addon_header_and_progressive_reference_states(self) -> None:
        header = DataConverter.decode_runtime_addon_header((2 << 13) | (1 << 15) | 17)
        self.assertEqual((header["property_id"], header["parameter_count"], header["embedded"]), (17, 2, True))
        resolved = DataConverter.resolve_addon_reference({"representation": "proven-addon-id", "addon_id": 7}, {7: ["equipment_addon:7"]})
        self.assertEqual((resolved["state"], resolved["effect_classification"]), ("RESOLVED", "NOT_DECODED"))
        self.assertEqual(DataConverter.resolve_addon_reference({"representation": "unknown"}, {})["state"], "NOT_DECODED")
        self.assertEqual(DataConverter.resolve_addon_reference({"representation": "proven-addon-id", "addon_id": 8}, {})["state"], "UNRESOLVED")
        self.assertEqual(DataConverter.resolve_addon_reference({"representation": "proven-addon-id", "addon_id": 7}, {7: ["a", "b"]})["state"], "AMBIGUOUS")
        self.assertEqual(DataConverter.resolve_addon_reference({"representation": "proven-addon-id", "addon_id": -1}, {})["state"], "INVALID")

    def test_recipe_conversion_and_progressive_reference_states(self) -> None:
        recipe = {"original_id": "recipe_essence:70", "index": 0, "known": {
            "original_id": 70, "major_type_id": 1, "sub_type_id": 2, "recipe_level": 3,
            "profession_id": 4, "profession_level": 5, "products": [
                {"slot": 0, "original_id": 99, "probability": 1.0},
                {"slot": 1, "original_id": 0, "probability": 0.0},
                {"slot": 2, "original_id": 0, "probability": 0.0},
                {"slot": 3, "original_id": 0, "probability": 0.0},
            ], "failure_probability": 0.0, "produced_quantity": 1, "stored_cost": 0,
            "crafting_duration": 3.0, "experience": 0, "skill_point": 0,
            "ingredients": [{"slot": slot, "original_id": 10 if slot == 0 else 0, "quantity": 2 if slot == 0 else 0} for slot in range(32)],
        }, "unknown": {"opaque_record": {"record_sha256": "b" * 64}}}
        converted = DataConverter().convert(source("recipe_essence", [recipe], classification="PARTIAL"), source_hash="a" * 64)
        self.assertEqual(converted["records"][0]["known"]["ingredients"][31], {"slot": 31, "original_id": 0, "quantity": 0})
        self.assertEqual({row["level"]: row["state"] for row in DataConverter.validation_report(converted)["results"]}["V05"], "NOT_TESTED")
        resolver = DataConverter.resolve_recipe_reference
        self.assertEqual(resolver({"representation": "unknown"}, {})["state"], "NOT_DECODED")
        self.assertEqual(resolver({"representation": "proven-category-id", "category": "material", "original_id": 10}, {})["state"], "UNRESOLVED")
        self.assertEqual(resolver({"representation": "proven-category-id", "category": "material", "original_id": 10}, {"material": {10: ["material:10"]}})["state"], "RESOLVED")
        self.assertEqual(resolver({"representation": "proven-category-id", "category": "material", "original_id": 10}, {"material": {10: ["a", "b"]}})["state"], "AMBIGUOUS")
        self.assertEqual(resolver({"representation": "proven-category-id", "category": "material", "original_id": -1}, {})["state"], "INVALID")

    def test_recipe_rejects_incomplete_or_nonfinite_direct_fields(self) -> None:
        recipe = {"original_id": "recipe_essence:1", "known": {"original_id": 1}, "unknown": {}}
        with self.assertRaisesRegex(ConversionError, "uint32"):
            DataConverter().convert(source("recipe_essence", [recipe], classification="PARTIAL"), source_hash="a" * 64)

    def test_09_10_identifiers_unknown_and_normalization(self) -> None:
        records = [{"original_id": "level:2", "index": 2, "known": {"experience": 200}, "unknown": {"x": 7}}, {"original_id": "level:1", "index": 1, "known": {"experience": 100}, "unknown": {"x": 8}}]
        output = DataConverter().convert(source(records=records), source_hash="c" * 64)
        self.assertEqual([item["original_id"] for item in output["records"]], ["level:1", "level:2"]); self.assertEqual(output["records"][0]["unknown"], {"x": 8})

    def test_11_reference_and_duplicate_identifiers_rejected(self) -> None:
        records = [{"original_id": "same", "known": {"experience": 1}}, {"original_id": "same", "known": {"experience": 2}}]
        with self.assertRaises(ConversionError): DataConverter().convert(source(records=records), source_hash="d" * 64)

    def test_12_13_provenance_classification_and_determinism(self) -> None:
        raw = source(); converter = DataConverter(); first = converter.convert(raw, source_hash="e" * 64); second = converter.convert(raw, source_hash="e" * 64)
        self.assertEqual(first, second); self.assertEqual(first["classification"], "EXPERIMENTAL")

    def test_14_validator_integration_and_divergence_safe_state(self) -> None:
        report = DataConverter.validation_report(DataConverter().convert(source(), source_hash="f" * 64))
        self.assertEqual({row["level"]: row["state"] for row in report["results"]}["V01"], "PASS")

    def test_15_16_batch_cache_and_selective_invalidation(self) -> None:
        with TemporaryDirectory() as folder:
            root = Path(folder); config = Config.from_mapping({"workspace_root": str(root / "workspace"), "original_source_roots": [str(root / "sources")], "private_record_roots": [str(root / "records")], "allow_workspace_creation": True}); batch = BatchProcessor(config)
            payload = {"source": source(), "configuration": {"schema": "0.1"}}
            for ident, config_hash in (("first", "b" * 64), ("cached", "b" * 64), ("changed", "c" * 64)):
                batch.submit(BatchTask(ident, module_id="tk03.data-converter", module_version="0.1.0", source_hash="a" * 64, configuration_hash=config_hash, write_key=ident, operation="data_convert", payload=payload))
                states = batch.run_until_idle()
            self.assertEqual(states["cached"], "CACHED"); self.assertEqual(states["changed"], "COMPLETED")

    def test_17_18_worker_output_and_validator_protection(self) -> None:
        raw = source(); result = DataConverter().convert(raw, source_hash=sha256(raw)); self.assertIn("result_hash", result)
        report = DataConverter.validation_report(result); self.assertEqual(report["limitations"], ["synthetic sources only", "no fidelity claim to PW original"])

    def test_19_20_recoverable_batch_controls_and_source_scope(self) -> None:
        with TemporaryDirectory() as folder:
            root = Path(folder); config = Config.from_mapping({"workspace_root": str(root / "workspace"), "original_source_roots": [str(root / "sources")], "private_record_roots": [str(root / "records")], "allow_workspace_creation": True}); batch = BatchProcessor(config)
            batch.submit(BatchTask("held", source_hash="a" * 64, configuration_hash="b" * 64, write_key="held", operation="data_convert", payload={"source": source()})); batch.pause("held"); batch.resume("held"); self.assertEqual(batch.run_until_idle()["held"], "COMPLETED")
        with self.assertRaises(ConversionError): DataConverter().convert(source(source_scope="original"), source_hash="a" * 64)


if __name__ == "__main__": unittest.main()
