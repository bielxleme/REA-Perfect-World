"""LOTE-034-R1: regressions D01-D07 and producer conformance, synthetic data only."""
from __future__ import annotations

import copy
import hashlib
import struct
import tempfile
import unittest
from pathlib import Path

from toolkit.batch.processor import BatchProcessor, BatchTask
from toolkit.conversion.data_converter import (
    CATALOG_CLASSIFICATIONS, CLASSIFICATIONS, CLOSED_CLASSIFICATION_CATEGORIES, ConversionError, DataConverter,
)
from toolkit.core.foundation import Config, IREnvelope, ModuleManifest, Provenance, canonical, load_json, sha256
from toolkit.extraction.aipolicy import AipolicyFormatError, validate_aipolicy_schema
from toolkit.extraction.elements import (
    ElementsExtractor, ElementsFormatError, ElementsListSpec, ElementsSourceAuthorization, PrivateRecordStore,
)
from toolkit.extraction.gshop import GShopExtractor, GShopSourceAuthorization
from toolkit.extraction.npcgen import NpcgenFormatError, validate_npcgen_schema
from toolkit.extraction.tasks import TasksFormatError, validate_tasks_schema
from toolkit.tests.test_tk04 import fixture_bytes
from toolkit.tests.test_tk05 import fixture as gshop_fixture
from toolkit.validation import schema_check
from toolkit.validation.resource_validator import CATEGORY_POLICIES, ResourceValidator

SCHEMAS = Path(__file__).resolve().parents[1] / "schemas"
HASH = "a" * 64


def schema(name: str) -> dict:
    return load_json((SCHEMAS / f"{name}-0.1.json").read_text(encoding="utf-8-sig"))


def walk(node):
    if isinstance(node, dict):
        yield node
        for child in node.values():
            yield from walk(child)
    elif isinstance(node, list):
        for child in node:
            yield from walk(child)


def catalog_record(name: str) -> dict:
    """Smallest record the catalog schema accepts."""
    if name == "npcgen":
        return {"original_id": "npcgen:1", "index": 1, "unknown": {},
                "known": {"source_index": 1, "region_kind": "x", "source_offset": 0, "source_size": 1,
                          "references": {"state": "NOT_DECODED"}}}
    version, kind, offset, size = {"aipolicy": (0, "AIPOLICY_POLICY", 8, 8), "tasks": (55, "TASK_ROOT", 12, 1396)}[name]
    return {"original_id": f"{name}:{kind}:000001", "index": 1, "unknown": {},
            "known": {"layout_version": version, "structural_type": kind, "segment_index": 1, "source_index": 1,
                      "source_offset": offset, "source_size": size, "end_offset": offset + size,
                      "segment_sha256": HASH, "hierarchy": {}, "fields": {}, "references": {"state": "NOT_DECODED"}}}


def catalog_document(name: str) -> dict:
    record = {**catalog_record(name), "unknown_available": True}
    return {"contract_version": "0.1", "schema_version": "0.1", "ir_type": f"{name}_catalog", "records": [record],
            "provenance": {}, "classification": "PARTIAL", "limitations": ["synthetic"], "result_hash": HASH}


CATALOGS = {"aipolicy": (validate_aipolicy_schema, AipolicyFormatError),
            "npcgen": (validate_npcgen_schema, NpcgenFormatError),
            "tasks": (validate_tasks_schema, TasksFormatError)}


class D01ClassificationContract(unittest.TestCase):
    def test_converter_table_matches_every_closed_schema(self) -> None:
        closed = {}
        for path in SCHEMAS.glob("*.json"):
            for node in walk(load_json(path.read_text(encoding="utf-8-sig"))):
                properties = node.get("properties", {})
                if "const" in properties.get("ir_type", {}) and "enum" in properties.get("classification", {}):
                    closed[properties["ir_type"]["const"]] = set(properties["classification"]["enum"])
        self.assertEqual(set(closed), CLOSED_CLASSIFICATION_CATEGORIES)
        self.assertTrue(all(values == CATALOG_CLASSIFICATIONS for values in closed.values()))

    def test_closed_categories_refuse_before_emitting_and_never_reclassify(self) -> None:
        for category in sorted(CLOSED_CLASSIFICATION_CATEGORIES):
            for classification in sorted(CLASSIFICATIONS - CATALOG_CLASSIFICATIONS):
                raw = {"source_scope": "synthetic", "format": "json-ir", "category": category,
                       "classification": classification, "records": [{"original_id": "x:1"}]}
                before = copy.deepcopy(raw)
                with self.subTest(category=category, classification=classification):
                    with self.assertRaisesRegex(ConversionError, "admits only"):
                        DataConverter().convert(raw, source_hash=HASH)
                    self.assertEqual(raw, before)


class D02ToD05CentralInterpreter(unittest.TestCase):
    def accepts(self, value, rule) -> bool:
        try:
            schema_check.validate(value, rule)
        except schema_check.SchemaViolation:
            return False
        return True

    def test_every_published_schema_uses_only_implemented_keywords(self) -> None:
        paths = sorted(SCHEMAS.glob("*.json"))
        self.assertEqual(len(paths), 19)
        for path in paths:
            with self.subTest(path.name):
                schema_check._audit(load_json(path.read_text(encoding="utf-8-sig")))

    def test_unknown_keyword_fails_even_in_an_unvisited_branch(self) -> None:
        rule = {"type": "object", "properties": {"absent": {"format": "uri"}}}
        with self.assertRaisesRegex(schema_check.SchemaViolation, "unsupported keyword"):
            schema_check.validate({}, rule)

    def test_catalog_documents_keep_their_contract(self) -> None:
        def known_of(document):
            return document["records"][0]["known"]

        common = [("classification empty", lambda d: d.__setitem__("classification", "")),
                  ("classification number", lambda d: d.__setitem__("classification", 1)),
                  ("limitations item", lambda d: d.__setitem__("limitations", [1])),
                  ("index negative", lambda d: d["records"][0].__setitem__("index", -1))]
        # npcgen does not publish segment_index or segment_sha256
        segmented = [("segment_index absent", lambda d: known_of(d).pop("segment_index")),
                     ("segment_index negative", lambda d: known_of(d).__setitem__("segment_index", -1)),
                     ("segment_index text", lambda d: known_of(d).__setitem__("segment_index", "1")),
                     ("segment_sha256", lambda d: known_of(d).__setitem__("segment_sha256", "Z"))]

        for name, (validator, error) in CATALOGS.items():
            validator(catalog_document(name))
            for label, mutate in common + ([] if name == "npcgen" else segmented):
                document = catalog_document(name)
                mutate(document)
                with self.subTest(name=name, case=label), self.assertRaises(error):
                    validator(document)

    def test_both_envelopes_stay_rejected(self) -> None:
        for name, (validator, error) in CATALOGS.items():
            document = {**catalog_document(name), "source_scope": "synthetic", "format": "json-ir",
                        "category": f"{name}_catalog"}
            with self.subTest(name), self.assertRaisesRegex(error, "exactly one"):
                validator(document)

    def test_integral_float_is_an_integer_without_conversion(self) -> None:
        document = catalog_document("aipolicy")
        document["records"][0]["index"] = 1.0
        before = canonical(document)
        validate_aipolicy_schema(document)
        self.assertEqual(canonical(document), before)
        self.assertIsInstance(document["records"][0]["index"], float)
        self.assertFalse(self.accepts(1.5, {"type": "integer"}))
        self.assertFalse(self.accepts(True, {"type": "integer"}))

    def test_binary_requirements_stay_stricter_than_the_schema_layer(self) -> None:
        raw = {"source_scope": "synthetic", "format": "json-ir", "category": "experience_progression",
               "classification": "PARTIAL",
               "records": [{"original_id": "level:1", "index": 1, "known": {"experience": 100.0}, "unknown": {}}]}
        with self.assertRaises(ConversionError):
            DataConverter().convert(raw, source_hash=HASH)

    def test_const_and_enum_separate_booleans_from_numbers(self) -> None:
        self.assertFalse(self.accepts(False, {"const": 0}))
        self.assertFalse(self.accepts(True, {"enum": [1]}))
        self.assertFalse(self.accepts({"a": [False]}, {"const": {"a": [0]}}))
        self.assertFalse(self.accepts(0, {"const": False}))
        self.assertTrue(self.accepts(1.0, {"const": 1}))
        document = catalog_document("aipolicy")
        document["records"][0]["known"]["layout_version"] = False
        with self.assertRaises(AipolicyFormatError):
            validate_aipolicy_schema(document)

    def test_every_published_pattern_rejects_a_trailing_newline(self) -> None:
        samples = {"^[0-9a-f]{64}$": HASH, "^[0-9a-f]{8}$": "a" * 8}
        for kind in ("monster_type", "monster_essence", "equipment_addon", "recipe_essence"):
            samples[f"^{kind}:[0-9]+$"] = f"{kind}:1"
        samples.update({
            "^aipolicy:(AIPOLICY_POLICY|AIPOLICY_TRIGGER|AIPOLICY_OPERATION):[0-9]{6}$": "aipolicy:AIPOLICY_POLICY:000001",
            "^tasks:(TASK_ROOT|TASK_SUBNODE):[0-9]{6}$": "tasks:TASK_ROOT:000001",
            "^domain_data:DOMAIN_DATA_ENTRY:[0-9]{4}$": "domain_data:DOMAIN_DATA_ENTRY:0001",
            "^domain_sev:DOMAIN_SEV_ENTRY:[0-9]{4}$": "domain_sev:DOMAIN_SEV_ENTRY:0001",
            "^extradrops:(DROP_TABLE:[0-9]{4}|DROP_ENTRY:[0-9]{4}:[0-9]{3})$": "extradrops:DROP_TABLE:0001",
            "^paths:PATH:[0-9]{4}$": "paths:PATH:0001",
            "^precincts:PRECINCT:[0-9]{4}$": "precincts:PRECINCT:0001",
            "^regions:(REGION|TRANSBOX):[0-9]{4}$": "regions:REGION:0001"})
        published = {node["pattern"] for path in SCHEMAS.glob("*.json")
                     for node in walk(load_json(path.read_text(encoding="utf-8-sig")))
                     if isinstance(node.get("pattern"), str)}
        self.assertEqual({pattern for pattern in published if pattern.endswith("$")}, set(samples))
        for pattern, sample in samples.items():
            with self.subTest(pattern):
                self.assertTrue(self.accepts(sample, {"pattern": pattern}))
                self.assertFalse(self.accepts(sample + "\n", {"pattern": pattern}))

    def test_literal_dollar_keeps_its_meaning(self) -> None:
        self.assertTrue(self.accepts("a$b", {"pattern": r"^a\$b$"}))
        self.assertTrue(self.accepts("$", {"pattern": "^[$]$"}))


class D06NonFiniteNumbers(unittest.TestCase):
    TEXTS = ("NaN", "Infinity", "-Infinity", "1e999", "-1e999", '{"a":[1e400]}')

    def test_reading_validation_and_serialization_refuse(self) -> None:
        for text in self.TEXTS:
            with self.subTest(text), self.assertRaises(ValueError):
                load_json(text)
        for value in (float("nan"), float("inf"), float("-inf")):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    canonical({"a": [value]})
                with self.assertRaisesRegex(schema_check.SchemaViolation, "finite"):
                    schema_check.validate({"undeclared": [value]}, {"type": "object"})
        self.assertEqual(load_json('{"a":1.5,"b":10}'), {"a": 1.5, "b": 10})

    def test_coordinator_refuses_at_submission(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            processor = BatchProcessor(Config.from_mapping({
                "workspace_root": str(root / "workspace"), "original_source_roots": [str(root / "sources")],
                "private_record_roots": [str(root / "records")], "allow_workspace_creation": True}))
            with self.assertRaises(ValueError):
                processor.submit(BatchTask("nan", payload={"seconds": float("nan")}))
            self.assertEqual(processor.store.list(), [])

    def test_extractor_and_converter_fail_with_their_own_error(self) -> None:
        for value in (float("nan"), float("inf")):
            with self.subTest(value=value), self.assertRaises(ElementsFormatError):
                ElementsExtractor._f32(struct.pack("<f", value), 0)
        raw = {"source_scope": "synthetic", "format": "json-ir", "category": "class_configuration",
               "classification": "PARTIAL", "records": [{"original_id": "class:1", "known": {"speed": float("nan")}}]}
        with self.assertRaisesRegex(ConversionError, "not valid JSON"):
            DataConverter().convert(raw, source_hash=HASH)


class D07ProducerConformance(unittest.TestCase):
    """The ten schemas that had no consumer, each checked against real producer output."""

    def conforms(self, name: str, document: dict) -> None:
        schema_check.validate(load_json(canonical(document).decode("utf-8")), schema(name))

    def test_data_converter(self) -> None:
        for category, known in (("experience_progression", {"experience": 1}), ("class_configuration", {"id": 1})):
            raw = {"source_scope": "synthetic", "format": "json-ir", "category": category,
                   "classification": "EXPERIMENTAL", "records": [{"original_id": "a:1", "index": 1, "known": known}]}
            with self.subTest(category):
                self.conforms("data-converter", DataConverter().convert(raw, source_hash=HASH))

    def test_elements_extraction_and_its_four_conversions(self) -> None:
        specs = tuple(ElementsListSpec(number, kind, header, 1, size, ("synthetic",), ("synthetic",))
                      for number, kind, header, size in ((0, "equipment_addon", 4, 84), (37, "monster_type", 400, 196),
                                                         (38, "monster_essence", 700, 1500),
                                                         (69, "recipe_essence", 2300, 400)))
        data = fixture_bytes(specs)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "elements.data"
            path.write_bytes(data)
            authorization = ElementsSourceAuthorization(
                "synthetic", str(path), hashlib.sha256(data).hexdigest(), allowed_lists=(0, 37, 38, 69))
            extractor = ElementsExtractor(specs)
            manifest = extractor.extract(authorization, PrivateRecordStore(Path(folder) / "private"))
        self.conforms("elements-extraction", manifest)
        for category in manifest["categories"]:
            name = category["category"]
            with self.subTest(name):
                source = extractor.conversion_source(category, manifest)
                converted = DataConverter().convert(source, source_hash=sha256(source))
                self.assertEqual(converted["classification"], category["classification"])
                self.conforms(name.replace("_", "-"), converted)

    def test_premium_shop_catalog(self) -> None:
        data = gshop_fixture()
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "gshop.data"
            path.write_bytes(data)
            authorization = GShopSourceAuthorization("synthetic", str(path), hashlib.sha256(data).hexdigest())
            extraction = GShopExtractor().extract(authorization, PrivateRecordStore(Path(folder) / "private"))
        source = GShopExtractor.conversion_source(extraction)
        self.conforms("premium-shop-catalog", DataConverter().convert(source, source_hash=sha256(source)))

    def test_ir_envelope_and_module_manifest(self) -> None:
        envelope = IREnvelope("ir:1", "a:1", "synthetic", "0.1",
                              Provenance("synthetic://x", HASH, "synthetic", "0.1.0", HASH), {}, {"opaque": 1})
        self.conforms("ir-envelope", envelope.as_dict())
        manifest = ModuleManifest("synthetic.module", "0.1.0", ("validate",), ("json",), ("report",))
        self.conforms("module-manifest", manifest.as_dict())

    def test_resource_validation(self) -> None:
        content = {"id": "a", "amount": 1}
        resource = {"source_scope": "synthetic", "content": content, "sha256": sha256(content),
                    "size": len(canonical(content)), "evidence_class": "PARTIAL"}
        self.conforms("resource-validation", ResourceValidator().validate(resource, CATEGORY_POLICIES["formulas"]))


if __name__ == "__main__":
    unittest.main()
