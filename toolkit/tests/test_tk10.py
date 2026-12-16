"""Synthetic contracts for TK-03-E10 (path.sev Bezier set); no private bytes."""
from __future__ import annotations

import copy
import struct
import tempfile
import unittest
from pathlib import Path

from toolkit.conversion.data_converter import ConversionError, DataConverter
from toolkit.core.foundation import sha256
from toolkit.extraction.elements import PrivateRecordStore
from toolkit.extraction.paths import (
    PathExtractor,
    PathFormatError,
    PathSourceAuthorization,
    decode_path,
    encode_path,
    segment_bytes,
    select_pilot_paths,
    validate_path_schema,
)

NAN_BITS = bytes.fromhex("0100c07f")


def make_path(points: int = 2, segments: int = 1, version: int = 3, object_id: int = 7, chain: int = -1,
              first: bytes | None = None) -> bytes:
    head = struct.pack("<Ii", version, object_id) + (struct.pack("<ii", -1, chain) if version > 1 else b"")
    body = bytearray()
    for index in range(points):
        body += struct.pack("<6f", index, 1.0, 2.0, 0.0, 0.5, 0.0)
    if first is not None:
        body[:4] = first
    spans = b"".join(struct.pack("<6fiif", 0, 0, 0, 1, 1, 1, i, i + 1, 2.5) for i in range(segments))
    return head + struct.pack("<I", points) + bytes(body) + struct.pack("<I", segments) + spans


def make_file(*paths: bytes, version: int = 1, count: int | None = None) -> bytes:
    return struct.pack("<iI", version, len(paths) if count is None else count) + b"".join(paths)


def sample() -> bytes:
    return make_file(make_path(first=NAN_BITS, chain=5), make_path(points=0, segments=0),
                     make_path(points=3, segments=2, version=1))


class TestTk10SyntheticContracts(unittest.TestCase):
    def _convert(self, data: bytes, root: str):
        store = PrivateRecordStore(Path(root))
        extraction = PathExtractor.extract_bytes(data, store)
        source = PathExtractor.conversion_source(extraction)
        return store, extraction, DataConverter().convert(source, source_hash=sha256(source))

    def test_01_header_version_count_and_authorization_identity(self) -> None:
        for bad in (b"\x01\x00", make_file(make_path(), version=2), make_file(make_path(), count=2),
                    make_file(make_path(), count=0xFFFFFFFF)):
            with self.assertRaises(PathFormatError):
                segment_bytes(bad)
        with self.assertRaises(ValueError):
            PathSourceAuthorization("synthetic", str(Path(__file__).resolve()), expected_size=1).read_verified()

    def test_02_exact_eof_truncation_residual_and_counts(self) -> None:
        data = sample()
        layout = segment_bytes(data)
        self.assertEqual((layout["path_count"], layout["covered_bytes"]), (3, len(data)))
        self.assertEqual([p["head_size"] for p in layout["paths"]], [16, 16, 8])
        oversized = bytearray(data)
        struct.pack_into("<I", oversized, 24, 0x7FFFFFFF)
        for bad in (data[:-1], data + b"\x00", bytes(oversized)):
            with self.assertRaises(PathFormatError):
                segment_bytes(bad)

    def test_03_raw_values_preserved_and_reencoded(self) -> None:
        raw = make_path(first=NAN_BITS, chain=5)
        fields = decode_path(raw)
        self.assertEqual(fields["points"][0]["position"][0], {"raw_hex": NAN_BITS.hex(), "value": None})
        self.assertEqual((fields["global_id_raw_i32"], fields["next_global_id_raw_i32"]), (-1, 5))
        self.assertIsNone(decode_path(make_path(version=1))["global_id_raw_i32"])
        self.assertEqual(encode_path(fields), raw)
        many = make_file(*[make_path(points=i) for i in range(14)])
        self.assertEqual(len(select_pilot_paths(many)), 10)
        self.assertEqual(select_pilot_paths(sample()), [0, 1, 2])

    def test_04_conversion_schema_conformance_and_tamper_rejection(self) -> None:
        with tempfile.TemporaryDirectory() as root:
            _, extraction, converted = self._convert(sample(), root)
            validate_path_schema(extraction)
            validate_path_schema(converted)
            fields = [r["known"]["fields"] for r in converted["records"]]
            self.assertEqual((len(fields), sum(len(f["points"]) for f in fields), sum(len(f["segments"]) for f in fields)),
                             (3, 5, 3))
            self.assertIsNotNone(DataConverter.validation_report(converted))
            source = PathExtractor.conversion_source(extraction)
            for mutate in (lambda r: r[0]["known"]["fields"]["points"].pop(),  # missing control point
                           lambda r: r[0]["known"]["references"].update(state="RESOLVED"),
                           lambda r: r[1]["known"].update(source_offset=r[0]["known"]["source_offset"])):
                broken = copy.deepcopy(source)
                mutate(broken["records"])
                with self.assertRaises(ConversionError):
                    DataConverter().convert(broken, source_hash=sha256(broken))
            bad_schema = copy.deepcopy(converted)
            bad_schema["records"][0]["known"]["layout_version"] = 2
            with self.assertRaises(PathFormatError):
                validate_path_schema(bad_schema)

    def test_05_reconstruction_a_and_b_and_corruption_rejection(self) -> None:
        data = sample()
        with tempfile.TemporaryDirectory() as root:
            store, extraction, converted = self._convert(data, root)
            self.assertEqual(PathExtractor.reconstruct_from_extracted(extraction, store), data)
            identity = {"full_source_size": len(data), "full_source_sha256": extraction["source"]["sha256"]}
            self.assertEqual(DataConverter.reconstruct_paths(converted, **identity), data)
            tampered = copy.deepcopy(converted)
            tampered["records"][0]["known"]["fields"]["points"][0]["position"][1]["raw_hex"] = "00000000"
            tampered["result_hash"] = sha256({k: v for k, v in tampered.items() if k != "result_hash"})
            with self.assertRaises(ConversionError):
                DataConverter.reconstruct_paths(tampered)
            pack = bytearray((store.root / "paths.pack").read_bytes())
            pack[-1] ^= 0xFF
            (store.root / "paths.pack").write_bytes(bytes(pack))
            with self.assertRaises(PathFormatError):
                PathExtractor.reconstruct_from_extracted(extraction, store)


if __name__ == "__main__":
    unittest.main()
