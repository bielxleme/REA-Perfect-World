"""Synthetic contracts for TK-03-E12 (domain.data and domain.sev); no private bytes."""
from __future__ import annotations

import copy
import struct
import tempfile
import unittest
from pathlib import Path

from toolkit.conversion.data_converter import ConversionError, DataConverter
from toolkit.core.foundation import sha256
from toolkit.extraction.domains import (
    DomainExtractor,
    DomainFormatError,
    DomainSafetyError,
    DomainSourceAuthorization,
    decode_block,
    decode_record,
    encode_block,
    encode_record,
    segment_bytes,
    select_pilot_records,
    validate_domain_schema,
)
from toolkit.extraction.elements import PrivateRecordStore

NAME = "Teste".encode("utf-16-le").ljust(32, b"\x00")
DIRTY_NAME = "A\0B".encode("utf-16-le").ljust(32, b"\x00")


def data_record(points: int = 4, name: bytes = NAME, items: tuple[int, ...] = (2, -1)) -> bytes:
    triples = max(points - 2, 0)
    return (name + struct.pack("<5i", 7, 1, -9, 10, 20)
            + struct.pack("<I", points) + b"".join(struct.pack("<2i", i, -i) for i in range(points))
            + struct.pack("<I", triples) + b"".join(struct.pack("<3i", 0, i + 1, i + 2) for i in range(triples))
            + struct.pack(f"<I{len(items)}i", len(items), *items))


def sev_record(items: tuple[int, ...] = (2, 3)) -> bytes:
    return struct.pack(f"<3iI{len(items)}i", 7, 1, -9, len(items), *items)


def block(triples: int = 2, footer: int = 7) -> bytes:
    return struct.pack("<I", triples) + b"".join(struct.pack("<3i", i, 20, 0) for i in range(triples)) \
        + struct.pack("<i", footer)


def data_file(*records: bytes, magic: bytes = b"MOXB", count: int | None = None) -> bytes:
    return magic + struct.pack("<I", len(records) if count is None else count) + b"".join(records) + block()


def sev_file(*records: bytes, count: int | None = None) -> bytes:
    return struct.pack("<I", len(records) if count is None else count) + b"".join(records) + block()


SAMPLES = {"domain_data": data_file(data_record(), data_record(points=0, items=()), data_record(5, DIRTY_NAME)),
           "domain_sev": sev_file(sev_record(), sev_record(()), sev_record((1, 2, 3)))}


class TestTk12SyntheticContracts(unittest.TestCase):
    def _convert(self, kind: str, root: str):
        store = PrivateRecordStore(Path(root))
        extraction = DomainExtractor.extract_bytes(kind, SAMPLES[kind], store)
        source = DomainExtractor.conversion_source(extraction)
        return store, extraction, DataConverter().convert(source, source_hash=sha256(source))

    def test_01_signature_counts_and_authorization_identity(self) -> None:
        bad = {"domain_data": (b"MOXB", data_file(data_record(), magic=b"BXOM"),
                               data_file(data_record(), count=2), data_file(data_record(), count=0xFFFFFFFF)),
               "domain_sev": (b"\x01", sev_file(sev_record(), count=2), sev_file(sev_record(), count=0xFFFFFFFF))}
        for kind, cases in bad.items():
            for data in cases:
                with self.assertRaises(DomainFormatError):
                    segment_bytes(kind, data)
            with self.assertRaises(DomainSafetyError):
                DomainSourceAuthorization("synthetic", str(Path(__file__).resolve()), kind).read_verified()

    def test_02_exact_eof_truncation_residual_and_nested_counts(self) -> None:
        for kind, data in SAMPLES.items():
            layout = segment_bytes(kind, data)
            self.assertEqual((layout["covered_bytes"], layout["record_count"], layout["block"]["triple_count"]),
                             (len(data), 3, 2))
            spans = layout["header_bytes"] + sum(r["size"] for r in layout["records"]) + layout["block"]["size"]
            self.assertEqual(spans, len(data))
            for broken in (data[:-1], data + b"\x00", data + bytes(4)):
                with self.assertRaises(DomainFormatError):
                    segment_bytes(kind, broken)
        with self.assertRaises(DomainFormatError):
            segment_bytes("domain_sev", sev_file(struct.pack("<3iI", 1, 1, 1, 0x40000000)))

    def test_03_raw_values_preserved_reencoded_and_pilot(self) -> None:
        for kind, raw in (("domain_data", data_record()), ("domain_data", data_record(6, DIRTY_NAME)),
                          ("domain_sev", sev_record())):
            self.assertEqual(encode_record(kind, decode_record(kind, raw)), raw)
        self.assertEqual(decode_record("domain_data", data_record())["name"]["text"], "Teste")
        self.assertIsNone(decode_record("domain_data", data_record(name=DIRTY_NAME))["name"]["text"])
        self.assertEqual(decode_record("domain_sev", sev_record())["word_3_raw_i32"], -9)
        self.assertEqual(encode_block(decode_block(block(3, -1))), block(3, -1))
        many = sev_file(*[sev_record(tuple(range(i))) for i in range(14)])
        picked = select_pilot_records("domain_sev", many)
        self.assertEqual(len(picked), 10)
        self.assertIn(13, picked)

    def test_04_conversion_schema_conformance_and_tamper_rejection(self) -> None:
        for kind in SAMPLES:
            with tempfile.TemporaryDirectory() as root:
                _, extraction, converted = self._convert(kind, root)
                validate_domain_schema(kind, extraction)
                validate_domain_schema(kind, converted)
                self.assertIsNotNone(DataConverter.validation_report(converted))
                source = DomainExtractor.conversion_source(extraction)
                for mutate in (lambda r: r[0]["known"]["fields"]["list_raw_i32"].pop(),
                               lambda r: r[0]["known"]["fields"].update(word_1_raw_i32=8),
                               lambda r: r[0]["known"]["references"].update(state="RESOLVED"),
                               lambda r: r[1]["known"].update(source_offset=r[0]["known"]["source_offset"])):
                    broken = copy.deepcopy(source)
                    mutate(broken["records"])
                    with self.assertRaises(ConversionError):
                        DataConverter().convert(broken, source_hash=sha256(broken))
                bad = copy.deepcopy(converted)
                bad["records"][0]["known"]["layout_basis"] = "PROVEN"
                with self.assertRaises(DomainFormatError):
                    validate_domain_schema(kind, bad)

    def test_05_reconstruction_a_and_b_and_corruption_rejection(self) -> None:
        for kind, data in SAMPLES.items():
            with tempfile.TemporaryDirectory() as root:
                store, extraction, converted = self._convert(kind, root)
                self.assertEqual(DomainExtractor.reconstruct_from_extracted(extraction, store), data)
                tail = extraction["file_block"]["fields"]
                identity = {"file_block": tail, "full_source_size": len(data),
                            "full_source_sha256": extraction["source"]["sha256"]}
                self.assertEqual(DataConverter.reconstruct_domain(converted, **identity), data)
                with self.assertRaises(ConversionError):
                    DataConverter.reconstruct_domain(converted,
                                                     **{**identity, "file_block": {**tail, "footer_raw_i32": 8}})
                tampered = copy.deepcopy(converted)
                tampered["records"][0]["known"]["fields"]["word_2_raw_i32"] = 2
                tampered["result_hash"] = sha256({k: v for k, v in tampered.items() if k != "result_hash"})
                with self.assertRaises(ConversionError):
                    DataConverter.reconstruct_domain(tampered)
                for name in (f"{kind}.pack", "block.bin"):
                    original = (store.root / name).read_bytes()
                    (store.root / name).write_bytes(original[:-1] + bytes([original[-1] ^ 0xFF]))
                    with self.assertRaises(DomainSafetyError):
                        DomainExtractor.reconstruct_from_extracted(extraction, store)
                    (store.root / name).write_bytes(original)


if __name__ == "__main__":
    unittest.main()
