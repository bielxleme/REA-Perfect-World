"""Synthetic contracts for TK-03-E09 (extra_drops.sev v1); no private bytes."""
from __future__ import annotations

import copy
import struct
import tempfile
import unittest
from pathlib import Path

from toolkit.conversion.data_converter import ConversionError, DataConverter
from toolkit.core.foundation import sha256
from toolkit.extraction.elements import PrivateRecordStore
from toolkit.extraction.extradrops import (
    TABLE_FIXED_BYTES,
    ExtraDropsExtractor,
    ExtraDropsFormatError,
    ExtraDropsSourceAuthorization,
    decode_table,
    segment_bytes,
    select_pilot_tables,
    validate_extradrops_schema,
)

NAN_BITS = bytes.fromhex("0100c07f")


def make_table(monsters: tuple[int, ...] = (11, 12), slots: dict[int, tuple[int, bytes]] | None = None,
               kind: int = 1, fill: int = 0xAB) -> bytes:
    drops = bytearray(2048)
    for slot, (item, probability) in (slots if slots is not None else {0: (7, struct.pack("<f", 0.5))}).items():
        drops[slot * 8:slot * 8 + 8] = struct.pack("<I", item) + probability
    return b"".join((struct.pack(f"<I{len(monsters)}I", len(monsters), *monsters), bytes(drops),
                     bytes([fill]) * 128, struct.pack("<I", kind), struct.pack("<8f", 1.5, 0, 0, 0, 0, 0, 0, 0)))


def make_file(*tables: bytes, version: int = 1, count: int | None = None) -> bytes:
    return struct.pack("<II", version, len(tables) if count is None else count) + b"".join(tables)


def sample() -> bytes:
    return make_file(make_table(slots={0: (7, struct.pack("<f", 2.0)), 255: (0, NAN_BITS)}),
                     make_table(monsters=(), slots={}, kind=2),
                     make_table(monsters=(1, 2, 3), kind=9))


class TestTk09SyntheticContracts(unittest.TestCase):
    def _convert(self, data: bytes, root: str):
        store = PrivateRecordStore(Path(root))
        extraction = ExtraDropsExtractor.extract_bytes(data, store)
        source = ExtraDropsExtractor.conversion_source(extraction)
        converted = DataConverter().convert(source, source_hash=sha256(source))
        return store, extraction, converted

    def test_01_header_version_count_and_authorization_identity(self) -> None:
        for bad in (b"\x01\x00", make_file(make_table(), version=2), make_file(make_table(), count=2),
                    make_file(make_table(), count=0xFFFFFFFF)):
            with self.assertRaises(ExtraDropsFormatError):
                segment_bytes(bad)
        with self.assertRaises(ValueError):
            ExtraDropsSourceAuthorization("synthetic", str(Path(__file__).resolve()), expected_size=1).read_verified()

    def test_02_exact_eof_truncation_residual_and_monster_count(self) -> None:
        data = sample()
        layout = segment_bytes(data)
        self.assertEqual((layout["table_count"], layout["residual_bytes"], layout["covered_bytes"]), (3, 0, len(data)))
        self.assertEqual([t["size"] for t in layout["tables"]], [TABLE_FIXED_BYTES + n for n in (8, 0, 12)])
        oversized = bytearray(data)
        struct.pack_into("<I", oversized, 8, 0x7FFFFFFF)
        for bad in (data[:-1], data + b"\x00", bytes(oversized)):
            with self.assertRaises(ExtraDropsFormatError):
                segment_bytes(bad)

    def test_03_raw_values_preserved_without_normalization(self) -> None:
        data = sample()
        first = segment_bytes(data)["tables"][0]
        fields, entries = decode_table(data[8:8 + first["size"]])
        self.assertEqual([e["slot"] for e in entries], [0, 255])
        self.assertEqual(entries[0]["probability"]["value"], 2.0)
        self.assertEqual(entries[1]["probability"], {"raw_hex": NAN_BITS.hex(), "value": None})
        self.assertEqual((fields["populated_drop_slots"], fields["empty_drop_slots"]), (2, 254))
        self.assertEqual(fields["name"]["encoding"], "UNKNOWN")
        self.assertEqual(select_pilot_tables(data), [0, 1, 2])
        many = make_file(*[make_table(monsters=tuple(range(i))) for i in range(14)])
        self.assertEqual(len(select_pilot_tables(many)), 10)

    def test_04_conversion_schema_conformance_and_tamper_rejection(self) -> None:
        with tempfile.TemporaryDirectory() as root:
            _, extraction, converted = self._convert(sample(), root)
            validate_extradrops_schema(extraction)
            validate_extradrops_schema(converted)
            kinds = [r["known"]["structural_type"] for r in converted["records"]]
            self.assertEqual((kinds.count("DROP_TABLE"), kinds.count("DROP_ENTRY")), (3, 3))
            by_id = {r["original_id"]: r["known"]["fields"] for r in converted["records"]}
            self.assertIsNone(by_id["extradrops:DROP_TABLE:0002"]["type_label"])
            report = DataConverter.validation_report(converted)
            self.assertIsNotNone(report)
            source = ExtraDropsExtractor.conversion_source(extraction)
            for mutate in (lambda r: r.pop(1),  # missing entry
                           lambda r: r[0]["known"]["references"].update(state="RESOLVED"),
                           lambda r: r[1]["known"].update(source_offset=r[1]["known"]["source_offset"] + 8)):
                broken = copy.deepcopy(source)
                mutate(broken["records"])
                with self.assertRaises(ConversionError):
                    DataConverter().convert(broken, source_hash=sha256(broken))
            bad_schema = copy.deepcopy(converted)
            bad_schema["records"][0]["known"]["layout_version"] = 2
            with self.assertRaises(ExtraDropsFormatError):
                validate_extradrops_schema(bad_schema)

    def test_05_reconstruction_a_and_b_and_corruption_rejection(self) -> None:
        data = sample()
        with tempfile.TemporaryDirectory() as root:
            store, extraction, converted = self._convert(data, root)
            self.assertEqual(ExtraDropsExtractor.reconstruct_from_extracted(extraction, store), data)
            rebuilt = DataConverter.reconstruct_extradrops(converted, store, full_source_size=len(data),
                                                           full_source_sha256=extraction["source"]["sha256"])
            self.assertEqual(rebuilt, data)
            tampered = copy.deepcopy(converted)
            entry = next(r for r in tampered["records"] if r["known"]["structural_type"] == "DROP_ENTRY")
            entry["known"]["fields"]["probability"]["raw_hex"] = "00000000"
            with self.assertRaises(ConversionError):
                DataConverter.reconstruct_extradrops(tampered, store)
            pack = bytearray((store.root / "tables.pack").read_bytes())
            pack[-1] ^= 0xFF
            (store.root / "tables.pack").write_bytes(bytes(pack))
            with self.assertRaises(ConversionError):
                DataConverter.reconstruct_extradrops(converted, store)


if __name__ == "__main__":
    unittest.main()
