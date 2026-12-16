"""Synthetic contracts for TK-03-E11 (precinct.sev v6 and region.sev v5); no private bytes."""
from __future__ import annotations

import copy
import struct
import tempfile
import unittest
from pathlib import Path

from toolkit.conversion.data_converter import ConversionError, DataConverter
from toolkit.core.foundation import sha256
from toolkit.extraction.elements import PrivateRecordStore
from toolkit.extraction.territories import (
    TerritoryExtractor,
    TerritoryFormatError,
    TerritorySafetyError,
    TerritorySourceAuthorization,
    decode_record,
    encode_record,
    segment_bytes,
    select_pilot_records,
    validate_territory_schema,
)

NAN_BITS = bytes.fromhex("0100c07f")
STAMP = 1_300_000_000


def precinct(vertices: int = 3, first: bytes | None = None) -> bytes:
    body = bytearray(b"".join(struct.pack("<3f", i, 0.1, -i) for i in range(vertices)))
    if first is not None:
        body[:4] = first
    return struct.pack("<I4i3f", vertices, 2, 1, 1, -5, 10.0, 20.0, 30.0) + bytes(body)


def region(vertices: int = 3) -> bytes:
    return struct.pack("<iI", 0, vertices) + b"".join(struct.pack("<3f", i, 1.0, i) for i in range(vertices))


def box() -> bytes:
    return struct.pack("<4i9f", 1, 7, 1, 0, *range(9))


def precinct_file(*records: bytes, version: int = 6, count: int | None = None) -> bytes:
    return struct.pack("<3I", version, len(records) if count is None else count, STAMP) + b"".join(records)


def region_file(*records: bytes, version: int = 5, boxes: int | None = None) -> bytes:
    found = sum(struct.unpack_from("<i", r)[0] == 1 for r in records)
    return struct.pack("<4I", version, len(records) - found, found if boxes is None else boxes, STAMP) \
        + b"".join(records)


SAMPLES = {"precinct": precinct_file(precinct(first=NAN_BITS), precinct(vertices=0), precinct(vertices=5)),
           "region": region_file(box(), region(), box(), region(vertices=0))}


class TestTk11SyntheticContracts(unittest.TestCase):
    def _convert(self, kind: str, root: str):
        store = PrivateRecordStore(Path(root))
        extraction = TerritoryExtractor.extract_bytes(kind, SAMPLES[kind], store)
        source = TerritoryExtractor.conversion_source(extraction)
        return store, extraction, DataConverter().convert(source, source_hash=sha256(source))

    def test_01_header_version_counts_and_authorization_identity(self) -> None:
        bad = {"precinct": (b"\x06", precinct_file(precinct(), version=5), precinct_file(precinct(), count=2),
                            precinct_file(precinct(), count=0xFFFFFFFF)),
               "region": (b"\x05", region_file(region(), version=4), region_file(region(), box(), boxes=2),
                          region_file(struct.pack("<iI", 2, 0)))}
        for kind, cases in bad.items():
            for data in cases:
                with self.assertRaises(TerritoryFormatError):
                    segment_bytes(kind, data)
            with self.assertRaises(TerritorySafetyError):
                TerritorySourceAuthorization("synthetic", str(Path(__file__).resolve()), kind).read_verified()

    def test_02_exact_eof_truncation_residual_and_order(self) -> None:
        for kind, data in SAMPLES.items():
            layout = segment_bytes(kind, data)
            self.assertEqual((layout["covered_bytes"], layout["timestamp"]), (len(data), STAMP))
            for broken in (data[:-1], data + b"\x00"):
                with self.assertRaises(TerritoryFormatError):
                    segment_bytes(kind, broken)
        self.assertEqual([r["type"] for r in segment_bytes("region", SAMPLES["region"])["records"]],
                         ["TRANSBOX", "REGION", "TRANSBOX", "REGION"])

    def test_03_raw_values_preserved_reencoded_and_pilot(self) -> None:
        for kind, record_type, raw in (("precinct", "PRECINCT", precinct(first=NAN_BITS)),
                                       ("region", "REGION", region()), ("region", "TRANSBOX", box())):
            self.assertEqual(encode_record(record_type, decode_record(kind, raw)), raw)
        fields = decode_record("precinct", precinct(first=NAN_BITS))
        self.assertEqual(fields["vertices"][0]["position"][0], {"raw_hex": NAN_BITS.hex(), "value": None})
        self.assertEqual(fields["domain_id_raw_i32"], -5)
        many = region_file(*[region(i) for i in range(12)], box(), box())
        picked = select_pilot_records("region", many)
        self.assertEqual(len(picked), 10)
        self.assertIn(12, picked)

    def test_04_conversion_schema_conformance_and_tamper_rejection(self) -> None:
        for kind in SAMPLES:
            with tempfile.TemporaryDirectory() as root:
                _, extraction, converted = self._convert(kind, root)
                validate_territory_schema(kind, extraction)
                validate_territory_schema(kind, converted)
                self.assertIsNotNone(DataConverter.validation_report(converted))
                source = TerritoryExtractor.conversion_source(extraction)
                vertex_owner = 0 if kind == "precinct" else 1
                for mutate in (lambda r: r[vertex_owner]["known"]["fields"]["vertices"].pop(),
                               lambda r: r[0]["known"]["references"].update(state="RESOLVED"),
                               lambda r: r[1]["known"].update(source_offset=r[0]["known"]["source_offset"])):
                    broken = copy.deepcopy(source)
                    mutate(broken["records"])
                    with self.assertRaises(ConversionError):
                        DataConverter().convert(broken, source_hash=sha256(broken))
                bad = copy.deepcopy(converted)
                bad["records"][0]["known"]["layout_version"] = 1
                with self.assertRaises(TerritoryFormatError):
                    validate_territory_schema(kind, bad)

    def test_05_reconstruction_a_and_b_and_corruption_rejection(self) -> None:
        for kind, data in SAMPLES.items():
            with tempfile.TemporaryDirectory() as root:
                store, extraction, converted = self._convert(kind, root)
                self.assertEqual(TerritoryExtractor.reconstruct_from_extracted(extraction, store), data)
                identity = {"timestamp": STAMP, "full_source_size": len(data),
                            "full_source_sha256": extraction["source"]["sha256"]}
                self.assertEqual(DataConverter.reconstruct_territory(converted, **identity), data)
                with self.assertRaises(ConversionError):
                    DataConverter.reconstruct_territory(converted, **{**identity, "timestamp": STAMP + 1})
                tampered = copy.deepcopy(converted)
                fields = tampered["records"][0]["known"]["fields"]
                target = fields["vertices"][0]["position"] if kind == "precinct" else fields["extents"]
                target[1]["raw_hex"] = "00000000"
                tampered["result_hash"] = sha256({k: v for k, v in tampered.items() if k != "result_hash"})
                with self.assertRaises(ConversionError):
                    DataConverter.reconstruct_territory(tampered)
                pack = bytearray((store.root / f"{kind}.pack").read_bytes())
                pack[-1] ^= 0xFF
                (store.root / f"{kind}.pack").write_bytes(bytes(pack))
                with self.assertRaises(TerritorySafetyError):
                    TerritoryExtractor.reconstruct_from_extracted(extraction, store)


if __name__ == "__main__":
    unittest.main()
