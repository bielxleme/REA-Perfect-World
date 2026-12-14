from __future__ import annotations

import hashlib
import tempfile
import unittest
from pathlib import Path

from toolkit.extraction.elements import ElementsExtractor, ElementsFormatError, ElementsListSpec, ElementsSourceAuthorization, PrivateRecordStore


def fixture_bytes(specifications: tuple[ElementsListSpec, ...]) -> bytes:
    size = max(item.records_end for item in specifications)
    data = bytearray(size)
    data[:4] = (0x30000007).to_bytes(4, "little")
    for spec in specifications:
        data[spec.header_offset:spec.header_offset + 4] = spec.count.to_bytes(4, "little")
        for index in range(spec.count):
            start = spec.records_offset + index * spec.record_size
            data[start:start + 4] = (1000 + spec.list_number * 100 + index).to_bytes(4, "little")
            if spec.category in {"weapon", "armor"}:
                name = (f"N{index}".encode("utf-16-le") + b"\0\0").ljust(8, b"\0")
                data[start + 0x0c:start + 0x0c + 8] = name
    return bytes(data)


class TK04Tests(unittest.TestCase):
    def setUp(self) -> None:
        self.specs = (
            ElementsListSpec(3, "weapon", 16, 2, 32, ("original_id:uint32@0x00",), ("synthetic",)),
            ElementsListSpec(6, "armor", 128, 2, 32, ("original_id:uint32@0x00",), ("synthetic",)),
            ElementsListSpec(9, "accessory", 256, 2, 32, ("original_id:uint32@0x00",), ("synthetic",)),
        )
        self.data = fixture_bytes(self.specs); self.digest = hashlib.sha256(self.data).hexdigest()

    def authorized(self, path: Path) -> ElementsSourceAuthorization:
        return ElementsSourceAuthorization("synthetic-elements", str(path), self.digest)

    def test_01_identifies_evidenced_fixed_lists(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "elements.data"; path.write_bytes(self.data)
            manifest = ElementsExtractor(self.specs).identify(self.data, self.authorized(path))
            self.assertEqual([item["observed_count"] for item in manifest["lists"]], [2, 2, 2])
            self.assertEqual(manifest["list_numbering"], "zero-based historical logical list numbers")

    def test_02_rejects_hash_version_count_and_bounds_failures(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "elements.data"; path.write_bytes(self.data)
            extractor = ElementsExtractor(self.specs)
            bad_hash = ElementsSourceAuthorization("bad", str(path), "0" * 64)
            with self.assertRaises(ElementsFormatError): extractor.extract(bad_hash, PrivateRecordStore(Path(folder) / "private"), per_category_limit=1)
            changed = bytearray(self.data); changed[16:20] = (99).to_bytes(4, "little")
            with self.assertRaises(ElementsFormatError): extractor.identify(bytes(changed), self.authorized(path))
            with self.assertRaises(ElementsFormatError): extractor.identify(self.data[:-1], self.authorized(path))

    def test_03_selective_private_extraction_preserves_records(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); path = root / "elements.data"; path.write_bytes(self.data)
            result = ElementsExtractor(self.specs).extract(self.authorized(path), PrivateRecordStore(root / "private"), per_category_limit=1)
            self.assertEqual([entry["extracted_records"] for entry in result["categories"]], [1, 1, 1])
            raw = root / "private" / "records" / "weapon" / "000000.bin"
            self.assertEqual(len(raw.read_bytes()), 32)
            self.assertEqual(result["categories"][0]["records"][0]["known"]["original_id"], 1300)

    def test_04_deterministic_manifest_and_conversion_source(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); path = root / "elements.data"; path.write_bytes(self.data)
            extractor = ElementsExtractor(self.specs)
            first = extractor.extract(self.authorized(path), PrivateRecordStore(root / "one"), per_category_limit=1)
            second = extractor.extract(self.authorized(path), PrivateRecordStore(root / "two"), per_category_limit=1)
            self.assertEqual(first["result_hash"], second["result_hash"])
            payload = extractor.conversion_source(first["categories"][0], first)
            self.assertEqual(payload["category"], "weapon")

    def test_05_rejects_unauthorized_category_before_source_read(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "elements.data"; path.write_bytes(self.data)
            authorization = ElementsSourceAuthorization("bad-list", str(path), self.digest, allowed_lists=(0,))
            with self.assertRaises(ElementsFormatError):
                ElementsExtractor(self.specs).identify(self.data, authorization)

    def test_06_rejects_pilot_limit_outside_authorized_range(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); path = root / "elements.data"; path.write_bytes(self.data)
            with self.assertRaises(ValueError):
                ElementsExtractor(self.specs).extract(self.authorized(path), PrivateRecordStore(root / "private"), per_category_limit=11)

    def test_07_rejects_overlapping_authorized_ranges(self) -> None:
        overlapping = (
            ElementsListSpec(3, "weapon", 16, 2, 32, ("original_id:uint32@0x00",), ("synthetic",)),
            ElementsListSpec(6, "armor", 64, 2, 32, ("original_id:uint32@0x00",), ("synthetic",)),
            ElementsListSpec(9, "accessory", 256, 2, 32, ("original_id:uint32@0x00",), ("synthetic",)),
        )
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "elements.data"; path.write_bytes(fixture_bytes(overlapping))
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            with self.assertRaises(ElementsFormatError):
                ElementsExtractor(overlapping).identify(path.read_bytes(), ElementsSourceAuthorization("overlap", str(path), digest))

    def test_08_private_store_rejects_traversal(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            with self.assertRaises(ElementsFormatError):
                PrivateRecordStore(Path(folder) / "private").write_json("../escape.json", {"synthetic": True})

    def test_09_extracts_only_authorized_addon_table_fields(self) -> None:
        addon = ElementsListSpec(0, "equipment_addon", 4, 2, 84, ("synthetic",), ("synthetic",))
        data = bytearray(fixture_bytes((addon,)))
        first = addon.records_offset
        data[first + 4:first + 12] = ("A".encode("utf-16-le") + b"\0\0").ljust(8, b"\0")
        data[first + 0x44:first + 0x48] = (7).to_bytes(4, "little")
        data[first + 0x48:first + 0x4c] = (2).to_bytes(4, "little")
        data[first + 0x4c:first + 0x50] = (0xfffffffd).to_bytes(4, "little")
        data[first + 0x50:first + 0x54] = (9).to_bytes(4, "little")
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); path = root / "elements.data"; path.write_bytes(data)
            auth = ElementsSourceAuthorization("addons", str(path), hashlib.sha256(data).hexdigest(), allowed_lists=(0,))
            result = ElementsExtractor((addon,)).extract(auth, PrivateRecordStore(root / "private"), per_category_limit=2)
            record = result["categories"][0]["records"][0]
            self.assertEqual(record["known"]["argument_words"], [2, 0xfffffffd, 9])
            self.assertEqual(record["known"]["type_or_parameter_metadata"], 7)
            self.assertTrue(record["unknown"]["uninterpreted_bytes"])

    def test_10_addon_count_mismatch_is_rejected_before_private_write(self) -> None:
        addon = ElementsListSpec(0, "equipment_addon", 4, 2, 84, ("synthetic",), ("synthetic",))
        data = bytearray(fixture_bytes((addon,))); data[4:8] = (3).to_bytes(4, "little")
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); path = root / "elements.data"; path.write_bytes(data)
            auth = ElementsSourceAuthorization("addons", str(path), hashlib.sha256(data).hexdigest(), allowed_lists=(0,))
            with self.assertRaises(ElementsFormatError):
                ElementsExtractor((addon,)).extract(auth, PrivateRecordStore(root / "private"), per_category_limit=1)
            self.assertFalse((root / "private" / "records").exists())

    def test_recipe_specs_preserve_slots_without_semantic_inference(self) -> None:
        major = ElementsListSpec(67, "recipe_major_type", 4, 1, 68, ("synthetic",), ("synthetic",))
        sub = ElementsListSpec(68, "recipe_sub_type", 100, 1, 68, ("synthetic",), ("synthetic",))
        recipe = ElementsListSpec(69, "recipe_essence", 200, 1, 400, ("synthetic",), ("synthetic",))
        data = bytearray(fixture_bytes((major, sub, recipe))); start = recipe.records_offset
        data[start + 0x04:start + 0x08] = (7).to_bytes(4, "little")
        data[start + 0x58:start + 0x5c] = (42).to_bytes(4, "little")
        data[start + 0x5c:start + 0x60] = __import__("struct").pack("<f", 0.25)
        data[start + 0x90:start + 0x94] = (9).to_bytes(4, "little")
        data[start + 0x94:start + 0x98] = (3).to_bytes(4, "little")
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); path = root / "elements.data"; path.write_bytes(data)
            auth = ElementsSourceAuthorization("recipes", str(path), hashlib.sha256(data).hexdigest(), allowed_lists=(67, 68, 69))
            result = ElementsExtractor((major, sub, recipe)).extract(auth, PrivateRecordStore(root / "private"), per_category_limit=1)
            known = result["categories"][2]["records"][0]["known"]
            self.assertEqual(known["products"][0], {"slot": 0, "original_id": 42, "probability": 0.25})
            self.assertEqual(known["ingredients"][0], {"slot": 0, "original_id": 9, "quantity": 3})
            self.assertEqual(known["ingredients"][31], {"slot": 31, "original_id": 0, "quantity": 0})

    def test_monster_specs_preserve_evidenced_fields_and_opaque_record(self) -> None:
        monster_type = ElementsListSpec(37, "monster_type", 4, 1, 196, ("synthetic",), ("synthetic",))
        monster = ElementsListSpec(38, "monster_essence", 400, 1, 1500, ("synthetic",), ("synthetic",))
        data = bytearray(fixture_bytes((monster_type, monster))); start = monster.records_offset
        data[start + 0x08:start + 0x0c] = "M".encode("utf-16-le") + b"\0\0"
        data[start + 0x210:start + 0x214] = __import__("struct").pack("<f", 1.5)
        for offset, value in ((0x220, 12), (0x228, 77), (0x22c, 955), (0x230, 177), (0x2d4, 0)):
            data[start + offset:start + offset + 4] = value.to_bytes(4, "little")
        for offset, value in ((0x29c, 2.0), (0x2a0, 3.3), (0x2c4, 36.0), (0x2c8, 15.0)):
            data[start + offset:start + offset + 4] = __import__("struct").pack("<f", value)
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); path = root / "elements.data"; path.write_bytes(data)
            auth = ElementsSourceAuthorization("monsters", str(path), hashlib.sha256(data).hexdigest(), allowed_lists=(37, 38))
            result = ElementsExtractor((monster_type, monster)).extract(auth, PrivateRecordStore(root / "private"), per_category_limit=1)
            known = result["categories"][1]["records"][0]["known"]
            self.assertEqual((known["level"], known["hp"], known["physical_defense"], known["strategy_id"]), (12, 955, 177, 77))
            self.assertEqual(known["walk_speed"], 2.0)
            self.assertTrue(result["categories"][1]["records"][0]["unknown"]["uninterpreted_bytes"])

    def test_monster_structural_count_and_bounds_fail_before_private_write(self) -> None:
        monster = ElementsListSpec(38, "monster_essence", 4, 1, 1500, ("synthetic",), ("synthetic",))
        data = bytearray(fixture_bytes((monster,))); data[4:8] = (2).to_bytes(4, "little")
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); path = root / "elements.data"; path.write_bytes(data)
            auth = ElementsSourceAuthorization("monster-count", str(path), hashlib.sha256(data).hexdigest(), allowed_lists=(38,))
            with self.assertRaises(ElementsFormatError):
                ElementsExtractor((monster,)).extract(auth, PrivateRecordStore(root / "private"), per_category_limit=1)
            self.assertFalse((root / "private" / "records").exists())


if __name__ == "__main__":
    unittest.main()
