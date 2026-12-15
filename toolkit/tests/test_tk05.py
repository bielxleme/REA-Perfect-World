from __future__ import annotations

import hashlib
import struct
import tempfile
import unittest
from pathlib import Path

from toolkit.conversion.data_converter import ConversionError, DataConverter
from toolkit.extraction.elements import PrivateRecordStore
from toolkit.extraction.gshop import (
    GSHOP_CATEGORY_SLOT_BYTES, GSHOP_HEADER_BYTES, GSHOP_RECORD_BYTES,
    GSHOP_RECORD_COUNT, GSHOP_SOURCE_BYTES, GShopExtractor, GShopFormatError,
    GShopSourceAuthorization, HISTORICAL_CATEGORY_COUNTS,
)


def fixture() -> bytes:
    data = bytearray(GSHOP_SOURCE_BYTES)
    struct.pack_into("<II", data, 0, 1206433535, GSHOP_RECORD_COUNT)
    index = 0
    for category, count in enumerate(HISTORICAL_CATEGORY_COUNTS):
        for _ in range(count):
            offset = GSHOP_HEADER_BYTES + index * GSHOP_RECORD_BYTES
            struct.pack_into("<iii", data, offset, 1, category, 0)
            data[offset + 12:offset + 17] = b"icon\0"
            struct.pack_into("<II", data, offset + 140, 10000 + index, 1)
            for slot in range(4):
                struct.pack_into("<9I", data, offset + 148 + slot * 36, 3000 + index + slot, slot, 0, 10, 11, 12, 13, 14, 15)
            index += 1
    tail = GSHOP_HEADER_BYTES + GSHOP_RECORD_COUNT * GSHOP_RECORD_BYTES
    for slot in range(8):
        start = tail + slot * GSHOP_CATEGORY_SLOT_BYTES
        data[start:start + 4] = slot.to_bytes(4, "little")
    return bytes(data)


class TK05Tests(unittest.TestCase):
    def setUp(self) -> None:
        self.data = fixture()
        self.digest = hashlib.sha256(self.data).hexdigest()

    def auth(self, path: Path) -> GShopSourceAuthorization:
        return GShopSourceAuthorization("synthetic-gshop", str(path), self.digest)

    def test_01_identifies_covered_evidenced_layout(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "gshop.data"; path.write_bytes(self.data)
            identity = GShopExtractor().identify(self.data, self.auth(path))
            self.assertEqual(identity["category_record_distribution"], list(HISTORICAL_CATEGORY_COUNTS))
            self.assertEqual(identity["byte_coverage"]["uncovered"], 0)
            self.assertEqual(sum(region["size"] for region in identity["byte_coverage"]["regions"]), GSHOP_SOURCE_BYTES)

    def test_02_rejects_length_count_category_and_distribution(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "gshop.data"; path.write_bytes(self.data)
            parser = GShopExtractor()
            with self.assertRaises(GShopFormatError): parser.identify(self.data[:-1], self.auth(path))
            changed = bytearray(self.data); struct.pack_into("<I", changed, 4, 63)
            with self.assertRaises(GShopFormatError): parser.identify(bytes(changed), self.auth(path))
            changed = bytearray(self.data); struct.pack_into("<i", changed, GSHOP_HEADER_BYTES + 4, 9)
            with self.assertRaises(GShopFormatError): parser.identify(bytes(changed), self.auth(path))
            changed = bytearray(self.data); struct.pack_into("<i", changed, GSHOP_HEADER_BYTES + 4, 2)
            with self.assertRaises(GShopFormatError): parser.identify(bytes(changed), self.auth(path))

    def test_03_hash_protection_and_private_pilot(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); path = root / "gshop.data"; path.write_bytes(self.data)
            parser = GShopExtractor(); result = parser.extract(self.auth(path), PrivateRecordStore(root / "private"), record_indices=[0, 1])
            self.assertEqual(len(result["records"]), 2)
            self.assertEqual(len(result["auxiliary_regions"]["category_slots"]), 8)
            self.assertEqual(len(result["records"][0]["known"]["offer_slots"]), 4)
            self.assertEqual(result["records"][0]["known"]["item_reference"]["state"], "NOT_DECODED")
            path.write_bytes(self.data + b"x")
            with self.assertRaises(GShopFormatError): parser.extract(self.auth(path), PrivateRecordStore(root / "changed"), record_indices=[0])

    def test_04_full_private_reconstruction_is_byte_exact(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); path = root / "gshop.data"; path.write_bytes(self.data)
            parser = GShopExtractor(); result = parser.extract(self.auth(path), PrivateRecordStore(root / "private"))
            rebuilt = parser.reconstruct_private(root / "private")
            self.assertEqual(rebuilt, self.data)
            self.assertEqual(result["result_hash"], parser.extract(self.auth(path), PrivateRecordStore(root / "repeat"))["result_hash"])

    def test_05_converter_preserves_slots_and_exact_decimal(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); path = root / "gshop.data"; path.write_bytes(self.data)
            extraction = GShopExtractor().extract(self.auth(path), PrivateRecordStore(root / "private"), record_indices=[0])
            converted = DataConverter().convert(GShopExtractor.conversion_source(extraction), source_hash=self.digest, configuration={"schema": "premium-shop-catalog-0.1"})
            offer = converted["records"][0]["known"]["offer_slots"][3]
            self.assertEqual(offer["slot"], 3)
            self.assertEqual(offer["price_gold_decimal"], "30.03")
            self.assertEqual(converted["records"][0]["known"]["item_reference"]["state"], "NOT_DECODED")

    def test_06_converter_rejects_slot_loss_and_reference_inference(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); path = root / "gshop.data"; path.write_bytes(self.data)
            extraction = GShopExtractor().extract(self.auth(path), PrivateRecordStore(root / "private"), record_indices=[0])
            payload = GShopExtractor.conversion_source(extraction)
            payload["records"][0]["known"]["offer_slots"].pop()
            with self.assertRaises(ConversionError): DataConverter().convert(payload, source_hash=self.digest)
            payload = GShopExtractor.conversion_source(extraction)
            payload["records"][0]["known"]["item_reference"]["state"] = "RESOLVED"
            with self.assertRaises(ConversionError): DataConverter().convert(payload, source_hash=self.digest)

    def test_07_rejects_invalid_selection(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); path = root / "gshop.data"; path.write_bytes(self.data)
            with self.assertRaises(ValueError): GShopExtractor().extract(self.auth(path), PrivateRecordStore(root / "private"), record_indices=[])
            with self.assertRaises(ValueError): GShopExtractor().extract(self.auth(path), PrivateRecordStore(root / "private"), record_indices=[64])


if __name__ == "__main__":
    unittest.main()
