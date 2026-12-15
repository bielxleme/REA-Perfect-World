from __future__ import annotations

import hashlib
import struct
import tempfile
import unittest
from pathlib import Path

from toolkit.extraction.elements import PrivateRecordStore
from toolkit.extraction.npcgen import (HISTORICAL_COUNTS, NPCGEN_HEADER_BYTES, NPCGEN_SOURCE_BYTES, NpcgenExtractor,
    NpcgenFormatError, NpcgenRegion, NpcgenSourceAuthorization)
from toolkit.conversion.data_converter import ConversionError, DataConverter


def fixture() -> bytes:
    data = bytearray(100)
    struct.pack_into("<IIIII", data, 0, 10, *HISTORICAL_COUNTS.values())
    data[NPCGEN_HEADER_BYTES:] = bytes(range(80))
    return bytes(data)


class TestTk06SyntheticContracts(unittest.TestCase):
    def setUp(self) -> None:
        self.data = fixture()

    def auth(self, path: Path) -> NpcgenSourceAuthorization:
        return NpcgenSourceAuthorization("synthetic-npcgen", str(path), hashlib.sha256(self.data).hexdigest(), len(self.data))

    def test_01_probe_accepts_only_evidenced_header_values(self) -> None:
        # No source is opened: production identity is carried by authorization
        # and this synthetic byte sequence exercises only the fixed header.
        data = bytearray(NPCGEN_SOURCE_BYTES)
        struct.pack_into("<IIIII", data, 0, 10, *HISTORICAL_COUNTS.values())
        authorization = NpcgenSourceAuthorization("synthetic-header", r"C:\\synthetic\\npcgen.data")
        identity = NpcgenExtractor.probe(bytes(data), authorization)
        self.assertEqual(identity["header"]["version"], 10)
        data[0] = 9
        with self.assertRaises(NpcgenFormatError): NpcgenExtractor.probe(bytes(data), authorization)

    def test_02_coverage_accepts_explicit_header_entry_and_opaque_regions(self) -> None:
        regions = [NpcgenRegion("header", 0, 20), NpcgenRegion("entry", 20, 16, 0, True), NpcgenRegion("opaque", 36, 64)]
        result = NpcgenExtractor.coverage_map(100, regions)
        self.assertEqual((result["covered"], result["uncovered"], result["overlaps"]), (100, 0, 0))

    def test_03_rejects_gap_overlap_and_invalid_entry_index(self) -> None:
        extractor = NpcgenExtractor()
        with self.assertRaises(NpcgenFormatError): extractor.coverage_map(100, [NpcgenRegion("header", 0, 20), NpcgenRegion("opaque", 21, 79)])
        with self.assertRaises(NpcgenFormatError): extractor.coverage_map(100, [NpcgenRegion("header", 0, 21), NpcgenRegion("opaque", 20, 80)])
        with self.assertRaises(NpcgenFormatError): extractor.coverage_map(100, [NpcgenRegion("entry", 0, 100, None, True)])

    def test_04_source_authorization_is_exact_not_generic(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "npcgen.data"; path.write_bytes(self.data)
            with self.assertRaises(ValueError): self.auth(path).validate()

    def test_05_layout_is_deterministic_and_preserves_opaque_bytes(self) -> None:
        regions = [NpcgenRegion("header", 0, 20), NpcgenRegion("entry", 20, 16, 0, True), NpcgenRegion("opaque", 36, 64)]
        one = NpcgenExtractor.coverage_map(100, regions)
        two = NpcgenExtractor.coverage_map(100, list(reversed(regions)))
        self.assertEqual(one, two)

    def test_06_converter_accepts_only_proven_structural_fields(self) -> None:
        raw = {"source_scope": "synthetic", "format": "json-ir", "category": "npcgen_catalog", "classification": "PARTIAL", "records": [{"original_id": "npcgen:entry:0", "index": 0, "known": {"source_index": 0, "region_kind": "synthetic_entry", "source_offset": 20, "source_size": 16, "references": {"state": "NOT_DECODED"}}, "unknown": {"opaque_record": {"private": True}}}]}
        one = DataConverter().convert(raw, source_hash="a" * 64)
        two = DataConverter().convert(raw, source_hash="a" * 64)
        self.assertEqual(one, two)
        raw["records"][0]["known"]["references"]["state"] = "RESOLVED"
        with self.assertRaises(ConversionError):
            DataConverter().convert(raw, source_hash="a" * 64)


if __name__ == "__main__":
    unittest.main()
