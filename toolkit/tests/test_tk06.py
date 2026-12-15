from __future__ import annotations

import copy
import hashlib
import struct
import tempfile
import unittest
from pathlib import Path

from toolkit.conversion.data_converter import ConversionError, DataConverter
from toolkit.extraction.elements import PrivateRecordStore
from toolkit.extraction.npcgen import (
    HISTORICAL_COUNTS,
    NPCGEN_HEADER_BYTES,
    NPCGEN_SOURCE_BYTES,
    NpcgenExtractor,
    NpcgenFormatError,
    NpcgenRegion,
    NpcgenSourceAuthorization,
    validate_npcgen_schema,
)


def fixture() -> bytes:
    data = bytearray(100)
    struct.pack_into("<IIIII", data, 0, 10, *HISTORICAL_COUNTS.values())
    data[NPCGEN_HEADER_BYTES:] = bytes(range(80))
    return bytes(data)


def _make_area7(
    num_gen: int,
    flags: tuple[int, int, int] = (1, 1, 0),
    pos_words: tuple[int, int, int] = (0, 0, 0),
    gen_id: int = 777,
) -> bytes:
    buf = bytearray(71)
    struct.pack_into("<ii", buf, 0, 2, num_gen)
    struct.pack_into("<III", buf, 8, *pos_words)
    struct.pack_into("<ii", buf, 44, 1, 0)
    buf[52], buf[53], buf[54] = flags
    struct.pack_into("<Iiii", buf, 55, gen_id, 10, 60, 5)
    return bytes(buf)


def _make_aigen(mob_id: int = 1001, water_word: int = 0, flag_byte: int = 1) -> bytes:
    buf = bytearray(60)
    struct.pack_into("<IIIII", buf, 0, mob_id, 2, 30, 0, 1)
    struct.pack_into("<II", buf, 20, water_word, 0x3F800000)
    buf[40], buf[41], buf[42], buf[43] = flag_byte, flag_byte, 0, 1
    struct.pack_into("<iiii", buf, 44, 5, 1, 0, 15)
    return bytes(buf)


def _make_resarea7(num_res: int, flags: tuple[int, int, int] = (1, 0, 1), gen_id: int = 888) -> bytes:
    buf = bytearray(42)
    struct.pack_into("<i", buf, 20, num_res)
    buf[24], buf[25], buf[26] = flags
    struct.pack_into("<I", buf, 27, gen_id)
    buf[31], buf[32], buf[33] = 12, 34, 56
    struct.pack_into("<ii", buf, 34, 7, 3)
    return bytes(buf)


def _make_res(tmpl_id: int = 2001, heioff_word: int = 0) -> bytes:
    buf = bytearray(20)
    struct.pack_into("<iiIII", buf, 0, 1, tmpl_id, 60, 1, heioff_word)
    return bytes(buf)


def _make_dyn10(dyn_id: int = 3001, scale: int = 16, y_word: int = 0) -> bytes:
    buf = bytearray(24)
    struct.pack_into("<IIII", buf, 0, dyn_id, 0, y_word, 0)
    buf[16], buf[17], buf[18] = 1, 2, 3
    struct.pack_into("<IB", buf, 19, 99, scale)
    return bytes(buf)


def _make_ctrl8(ctrl_id: int = 4001, name_bytes: bytes = b"ctrl_default\x00", actived_byte: int = 1) -> bytes:
    buf = bytearray(199)
    struct.pack_into("<Ii", buf, 0, 1, ctrl_id)
    buf[8:136] = (name_bytes + b"\x00" * 128)[:128]
    buf[136] = actived_byte
    struct.pack_into("<ii", buf, 137, 10, 20)
    buf[145], buf[146] = 1, 1
    struct.pack_into("<6i", buf, 147, 2008, 1, 0, 1, 12, 0)
    struct.pack_into("<6i", buf, 171, 2008, 1, 0, 1, 14, 30)
    struct.pack_into("<i", buf, 195, 3600)
    return bytes(buf)


def build_v10_fixture(
    area_children: list[int] = [0, 2],
    res_children: list[int] = [0, 2],
    n_dyn: int = 2,
    n_ctrl: int = 2,
    area_flags: tuple[int, int, int] = (1, 1, 0),
    pos_words: tuple[int, int, int] = (0, 0, 0),
    water_word: int = 0,
    heioff_word: int = 0,
    dyn_y_word: int = 0,
    aigen_flag: int = 1,
    ctrl_name: bytes = b"test_ctrl\x00",
    ctrl_actived: int = 1,
) -> bytes:
    parts = [struct.pack("<Iiiii", 10, len(area_children), len(res_children), n_dyn, n_ctrl)]
    for idx, ng in enumerate(area_children):
        parts.append(_make_area7(ng, flags=area_flags, pos_words=pos_words, gen_id=900 + idx))
        for cj in range(ng):
            parts.append(_make_aigen(1000 + idx * 10 + cj, water_word=water_word, flag_byte=aigen_flag))
    for idx, nr in enumerate(res_children):
        parts.append(_make_resarea7(nr, flags=area_flags, gen_id=950 + idx))
        for cj in range(nr):
            parts.append(_make_res(2000 + idx * 10 + cj, heioff_word=heioff_word))
    for di in range(n_dyn):
        parts.append(_make_dyn10(3000 + di, scale=16 + di, y_word=dyn_y_word))
    for ci in range(n_ctrl):
        parts.append(_make_ctrl8(4000 + ci, name_bytes=ctrl_name, actived_byte=ctrl_actived))
    return b"".join(parts)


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
        with self.assertRaises(NpcgenFormatError):
            NpcgenExtractor.probe(bytes(data), authorization)

    def test_02_coverage_accepts_explicit_header_entry_and_opaque_regions(self) -> None:
        regions = [NpcgenRegion("header", 0, 20), NpcgenRegion("entry", 20, 16, 0, True), NpcgenRegion("opaque", 36, 64)]
        result = NpcgenExtractor.coverage_map(100, regions)
        self.assertEqual((result["covered"], result["uncovered"], result["overlaps"]), (100, 0, 0))

    def test_03_rejects_gap_overlap_and_invalid_entry_index(self) -> None:
        extractor = NpcgenExtractor()
        with self.assertRaises(NpcgenFormatError):
            extractor.coverage_map(100, [NpcgenRegion("header", 0, 20), NpcgenRegion("opaque", 21, 79)])
        with self.assertRaises(NpcgenFormatError):
            extractor.coverage_map(100, [NpcgenRegion("header", 0, 21), NpcgenRegion("opaque", 20, 80)])
        with self.assertRaises(NpcgenFormatError):
            extractor.coverage_map(100, [NpcgenRegion("entry", 0, 100, None, True)])

    def test_04_source_authorization_is_exact_not_generic(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "npcgen.data"
            path.write_bytes(self.data)
            with self.assertRaises(ValueError):
                self.auth(path).validate()

    def test_05_layout_is_deterministic_and_preserves_opaque_bytes(self) -> None:
        regions = [NpcgenRegion("header", 0, 20), NpcgenRegion("entry", 20, 16, 0, True), NpcgenRegion("opaque", 36, 64)]
        one = NpcgenExtractor.coverage_map(100, regions)
        two = NpcgenExtractor.coverage_map(100, list(reversed(regions)))
        self.assertEqual(one, two)

    def test_06_converter_accepts_only_proven_structural_fields(self) -> None:
        raw = {
            "source_scope": "synthetic",
            "format": "json-ir",
            "category": "npcgen_catalog",
            "classification": "PARTIAL",
            "records": [
                {
                    "original_id": "npcgen:entry:0",
                    "index": 0,
                    "known": {
                        "source_index": 0,
                        "region_kind": "synthetic_entry",
                        "source_offset": 20,
                        "source_size": 16,
                        "references": {"state": "NOT_DECODED"},
                    },
                    "unknown": {"opaque_record": {"private": True}},
                }
            ],
        }
        one = DataConverter().convert(raw, source_hash="a" * 64)
        two = DataConverter().convert(raw, source_hash="a" * 64)
        self.assertEqual(one, two)
        raw["records"][0]["known"]["references"]["state"] = "RESOLVED"
        with self.assertRaises(ConversionError):
            DataConverter().convert(raw, source_hash="a" * 64)


class TestTk06OfficialV10Contracts(unittest.TestCase):
    def test_v10_01_wrong_version(self) -> None:
        for bad in (0, 7, 9, 11, 0xFFFFFFFF):
            with self.assertRaises(NpcgenFormatError):
                NpcgenExtractor.segment_v10_bytes(struct.pack("<Iiiii", bad, 0, 0, 0, 0))

    def test_v10_02_truncated_header(self) -> None:
        for ln in (0, 4, 19):
            with self.assertRaises(NpcgenFormatError):
                NpcgenExtractor.segment_v10_bytes(b"\x00" * ln)

    def test_v10_03_negative_main_counters(self) -> None:
        for counts in ((-1, 0, 0, 0), (0, -1, 0, 0), (0, 0, -1, 0), (0, 0, 0, -1)):
            with self.assertRaises(NpcgenFormatError):
                NpcgenExtractor.segment_v10_bytes(struct.pack("<Iiiii", 10, *counts))

    def test_v10_04_negative_internal_counters(self) -> None:
        with self.assertRaises(NpcgenFormatError):
            NpcgenExtractor.segment_v10_bytes(struct.pack("<Iiiii", 10, 1, 0, 0, 0) + _make_area7(-1))
        with self.assertRaises(NpcgenFormatError):
            NpcgenExtractor.segment_v10_bytes(struct.pack("<Iiiii", 10, 0, 1, 0, 0) + _make_resarea7(-3))

    def test_v10_05_excessive_counters(self) -> None:
        with self.assertRaises(NpcgenFormatError):
            NpcgenExtractor.segment_v10_bytes(struct.pack("<Iiiii", 10, 20_000_000, 0, 0, 0))
        with self.assertRaises(NpcgenFormatError):
            NpcgenExtractor.segment_v10_bytes(struct.pack("<Iiiii", 10, 1, 0, 0, 0) + _make_area7(20_000_000))

    def test_v10_06_and_07_zero_and_multiple_children_areas(self) -> None:
        payload = build_v10_fixture(area_children=[0, 3, 0], res_children=[2, 0], n_dyn=1, n_ctrl=1)
        seg = NpcgenExtractor.segment_v10_bytes(payload)
        stats = seg["summary"]["child_stats"]
        self.assertEqual(stats["G_sum_iNumGen"], 3)
        self.assertEqual(stats["creature_areas_with_zero_children"], 2)
        self.assertEqual(stats["R_sum_iNumRes"], 2)
        self.assertEqual(stats["resource_areas_with_zero_children"], 1)

    def test_v10_08_truncations_in_all_regions(self) -> None:
        with self.assertRaises(NpcgenFormatError):
            NpcgenExtractor.segment_v10_bytes(struct.pack("<Iiiii", 10, 1, 0, 0, 0) + _make_area7(0)[:70])
        with self.assertRaises(NpcgenFormatError):
            NpcgenExtractor.segment_v10_bytes(struct.pack("<Iiiii", 10, 1, 0, 0, 0) + _make_area7(1) + _make_aigen()[:59])
        with self.assertRaises(NpcgenFormatError):
            NpcgenExtractor.segment_v10_bytes(struct.pack("<Iiiii", 10, 0, 1, 0, 0) + _make_resarea7(0)[:41])
        with self.assertRaises(NpcgenFormatError):
            NpcgenExtractor.segment_v10_bytes(struct.pack("<Iiiii", 10, 0, 1, 0, 0) + _make_resarea7(1) + _make_res()[:19])
        with self.assertRaises(NpcgenFormatError):
            NpcgenExtractor.segment_v10_bytes(struct.pack("<Iiiii", 10, 0, 0, 1, 0) + _make_dyn10()[:23])
        with self.assertRaises(NpcgenFormatError):
            NpcgenExtractor.segment_v10_bytes(struct.pack("<Iiiii", 10, 0, 0, 0, 1) + _make_ctrl8()[:198])

    def test_v10_09_boundary_extrapolation_and_10_residual_bytes(self) -> None:
        # Boundary extrapolation: 2 children consume bytes reserved for the trailing controller
        extrap = struct.pack("<Iiiii", 10, 1, 0, 0, 1) + _make_area7(2) + _make_aigen() + _make_aigen()
        with self.assertRaises(NpcgenFormatError):
            NpcgenExtractor.segment_v10_bytes(extrap)
        # Residual trailing bytes
        valid = build_v10_fixture([1], [1], 1, 1)
        with self.assertRaises(NpcgenFormatError):
            NpcgenExtractor.segment_v10_bytes(valid + b"\x00")
        with self.assertRaises(NpcgenFormatError):
            NpcgenExtractor.segment_v10_bytes(valid + b"\xff" * 16)

    def test_v10_11_invalid_hierarchies_rejected_in_extractor_and_converter(self) -> None:
        payload = build_v10_fixture(area_children=[0, 2], res_children=[0, 2], n_dyn=1, n_ctrl=1)
        extractor = NpcgenExtractor()
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            # Segment 2 is parent AREA7 with 2 children (segments 3 and 4)
            with self.assertRaises(NpcgenFormatError):
                extractor.extract_v10_bytes(payload, PrivateRecordStore(root / "p1"), selected_segment_indices=[2, 3], source_scope="synthetic")
            with self.assertRaises(NpcgenFormatError):
                extractor.extract_v10_bytes(payload, PrivateRecordStore(root / "p2"), selected_segment_indices=[3, 4], source_scope="synthetic")
            with self.assertRaises(ValueError):
                extractor.extract_v10_bytes(payload, PrivateRecordStore(root / "p3"), selected_segment_indices=[0, 1], source_scope="synthetic")

            full_ext = extractor.extract_v10_bytes(payload, PrivateRecordStore(root / "full"), source_scope="synthetic")
            conv_src = extractor.conversion_source(full_ext)
            # Drop one child record from conversion source -> converter must reject incomplete hierarchy
            broken_missing_child = copy.deepcopy(conv_src)
            broken_missing_child["records"] = [r for r in broken_missing_child["records"] if r["index"] != 3]
            with self.assertRaises(ConversionError):
                DataConverter().convert(broken_missing_child, source_hash=full_ext["source_sha256"])

            # Orphan child without parent
            broken_orphan = copy.deepcopy(conv_src)
            broken_orphan["records"] = [r for r in broken_orphan["records"] if r["index"] in (3, 4)]
            with self.assertRaises(ConversionError):
                DataConverter().convert(broken_orphan, source_hash=full_ext["source_sha256"])

    def test_v10_12_deterministic_ids_and_pilot_to_expansion_stability(self) -> None:
        payload = build_v10_fixture(area_children=[1, 0, 2], res_children=[1, 0, 2], n_dyn=2, n_ctrl=2)
        extractor = NpcgenExtractor()
        seg = extractor.segment_v10_bytes(payload)
        pilot_sel = extractor.select_pilot_indices_v10(seg["segments"], max_records=10)
        self.assertEqual(pilot_sel["selected_count"], 10)

        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            pilot_ext = extractor.extract_v10_bytes(
                payload,
                PrivateRecordStore(root / "pilot"),
                selected_segment_indices=pilot_sel["selected_segment_indices"],
                source_scope="synthetic",
            )
            full_ext = extractor.extract_v10_bytes(payload, PrivateRecordStore(root / "full"), source_scope="synthetic")

            pilot_conv = DataConverter().convert(extractor.conversion_source(pilot_ext), source_hash=pilot_ext["source_sha256"])
            full_conv = DataConverter().convert(extractor.conversion_source(full_ext), source_hash=full_ext["source_sha256"])

            full_by_id = {r["original_id"]: r for r in full_conv["records"]}
            for prec in pilot_conv["records"]:
                self.assertIn(prec["original_id"], full_by_id)
                frec = full_by_id[prec["original_id"]]
                self.assertEqual(prec["index"], frec["index"])
                self.assertEqual(prec["known"], frec["known"])
                self.assertEqual(
                    prec["unknown"]["opaque_record"]["record_sha256"],
                    frec["unknown"]["opaque_record"]["record_sha256"],
                )

    def test_v10_13_strings_flags_special_floats_and_opaque_fields_preserved(self) -> None:
        # String without NUL (128 'Z's) AND string with non-textual + post-NUL bytes
        no_nul = b"Z" * 128
        non_textual = b"ctrl\x00\xff\xfe\x80\x01\x7f" + bytes(((i * 13 + 7) & 0xFF) for i in range(118))
        raw = b"".join(
            [
                struct.pack("<Iiiii", 10, 1, 1, 1, 2),
                # non-0/1 flags (0x02, 0xFF, 0x7F) + special IEEE-754 floats (-0.0, sNaN, custom qNaN) + non-zero discarded dwGenID
                _make_area7(1, flags=(0x02, 0xFF, 0x7F), pos_words=(0x80000000, 0x7F800001, 0xFFC01234), gen_id=0xDEADBEEF),
                # +Inf water_word + non-0/1 flag 0xAA
                _make_aigen(1001, water_word=0x7F800000, flag_byte=0xAA),
                _make_resarea7(1, flags=(0x33, 0x44, 0x55), gen_id=0xCAFEBABE),
                # subnormal float32 0x00000001
                _make_res(2001, heioff_word=0x00000001),
                # -Inf float32 0xFF800000
                _make_dyn10(3001, scale=250, y_word=0xFF800000),
                _make_ctrl8(4001, name_bytes=no_nul, actived_byte=0x99),
                _make_ctrl8(4002, name_bytes=non_textual, actived_byte=0x00),
            ]
        )
        extractor = NpcgenExtractor()
        with tempfile.TemporaryDirectory() as folder:
            store = PrivateRecordStore(Path(folder) / "store")
            ext = extractor.extract_v10_bytes(raw, store, source_scope="synthetic")
            conv = DataConverter().convert(extractor.conversion_source(ext), source_hash=ext["source_sha256"])

            # Verify no silent normalization
            area_fields = conv["records"][0]["known"]["fields"]
            self.assertEqual(area_fields["bAutoRevive_raw_u8"], 0xFF)
            self.assertEqual(area_fields["file_only_discarded_by_gs"]["bInitGen_raw_u8"], 0x02)
            self.assertEqual(area_fields["file_only_discarded_by_gs"]["dwGenID_raw_u32"], 0xDEADBEEF)
            self.assertEqual(area_fields["vPos"][0]["bits_u32"], 0x80000000)
            self.assertEqual(area_fields["vPos"][1]["bits_u32"], 0x7F800001)
            self.assertEqual(area_fields["vPos"][2]["bits_u32"], 0xFFC01234)
            self.assertEqual(conv["records"][5]["known"]["fields"]["szName"]["first_nul_offset"], None)
            self.assertEqual(conv["records"][5]["known"]["fields"]["szName"]["encoding"], "UNKNOWN")

            # Reconstruct via Mechanism A and Mechanism B and verify bit-exact match
            rebuilt_a = extractor.reconstruct_from_extracted(ext, store)
            rebuilt_b = DataConverter.reconstruct_npcgen(
                conv,
                store,
                header_segment=ext["header_segment"],
                full_source_size=len(raw),
                full_source_sha256=ext["source_sha256"],
            )
            self.assertEqual(rebuilt_a, raw)
            self.assertEqual(rebuilt_b, raw)

    def test_v10_14_corruption_detection_and_schema_validation(self) -> None:
        raw = build_v10_fixture([0, 2], [0, 2], 1, 1)
        extractor = NpcgenExtractor()
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            store1 = PrivateRecordStore(root / "s1")
            store2 = PrivateRecordStore(root / "s2")
            ext1 = extractor.extract_v10_bytes(raw, store1, source_scope="synthetic")
            ext2 = extractor.extract_v10_bytes(raw, store2, source_scope="synthetic")
            self.assertEqual(ext1["result_hash"], ext2["result_hash"])

            conv1 = DataConverter().convert(extractor.conversion_source(ext1), source_hash=ext1["source_sha256"])
            conv2 = DataConverter().convert(extractor.conversion_source(ext2), source_hash=ext2["source_sha256"])
            self.assertEqual(conv1["result_hash"], conv2["result_hash"])

            validate_npcgen_schema(ext1)
            validate_npcgen_schema(conv1)

            # Corrupt converted IR field -> detected by Reconstruction B
            tampered_ir = copy.deepcopy(conv1)
            tampered_ir["records"][0]["known"]["fields"]["iMaxNum"] += 1
            with self.assertRaises(ConversionError):
                DataConverter.reconstruct_npcgen(tampered_ir, store1, header_segment=ext1["header_segment"])

            # Corrupt encoding claim != UNKNOWN -> rejected by converter
            bad_enc = extractor.conversion_source(copy.deepcopy(ext1))
            bad_enc["records"][-1]["known"]["fields"]["szName"]["encoding"] = "GBK"
            with self.assertRaises(ConversionError):
                DataConverter().convert(bad_enc, source_hash=ext1["source_sha256"])

            # Corrupt schema document -> rejected by validate_npcgen_schema
            bad_schema_doc = copy.deepcopy(conv1)
            bad_schema_doc["result_hash"] = "xyz"
            with self.assertRaises(NpcgenFormatError):
                validate_npcgen_schema(bad_schema_doc)

            # Corrupt associated binary pack on disk -> detected by both Mechanism A and Mechanism B
            pack_path = root / "s1" / "segments" / "records.pack"
            pack_bytes = bytearray(pack_path.read_bytes())
            pack_bytes[0] ^= 0xFF
            pack_path.write_bytes(bytes(pack_bytes))
            with self.assertRaises(NpcgenFormatError):
                extractor.reconstruct_from_extracted(ext1, store1)
            with self.assertRaises(ConversionError):
                DataConverter.reconstruct_npcgen(conv1, store1, header_segment=ext1["header_segment"])

            # Missing associated binary pack -> detected
            pack_path.unlink()
            with self.assertRaises(NpcgenFormatError):
                extractor.reconstruct_from_extracted(ext1, store1)
            with self.assertRaises(ConversionError):
                DataConverter.reconstruct_npcgen(conv1, store1, header_segment=ext1["header_segment"])

    def test_v10_15_pilot_selection_priorities_and_stop_without_enlargement(self) -> None:
        extractor = NpcgenExtractor()

        # Priority 1: k1=2, k2=2 -> all 4 area variants + R3 + R4 fit in 10 records
        p1_raw = build_v10_fixture([0, 2], [0, 2], 1, 1)
        p1_sel = extractor.select_pilot_indices_v10(extractor.segment_v10_bytes(p1_raw)["segments"], max_records=10)
        self.assertEqual(p1_sel["selected_count"], 10)
        self.assertEqual(p1_sel["criteria"]["selected_tier"], "priority_1_full_4_areas")
        self.assertTrue(p1_sel["criteria"]["priority_1_full_4_areas_feasible"])

        # Priority 2: iNumRes==2 absent (min>=2 is 3) -> 4-area needs 11 > 10, selects 10-record compatible combination covering all 6 types
        p2_raw = build_v10_fixture([1, 0, 2], [1, 0, 3], 1, 1)
        p2_sel = extractor.select_pilot_indices_v10(extractor.segment_v10_bytes(p2_raw)["segments"], max_records=10)
        self.assertEqual(p2_sel["selected_count"], 10)
        self.assertEqual(p2_sel["criteria"]["selected_tier"], "priority_2_both_multi_plus_r1_zero")
        self.assertFalse(p2_sel["criteria"]["priority_1_full_4_areas_feasible"])
        self.assertEqual(p2_sel["criteria"]["priority_1_min_records"], 11)

        # Incompatible within <= 10: smallest multi-child area has 7 children (1+7=8), so 8 + 1(zero in other region) + 1(R3) + 1(R4) = 11 > 10 -> must refuse without enlarging pilot
        unfit_raw = build_v10_fixture([0, 7], [0, 7], 1, 1)
        with self.assertRaises(NpcgenFormatError):
            extractor.select_pilot_indices_v10(extractor.segment_v10_bytes(unfit_raw)["segments"], max_records=10)


if __name__ == "__main__":
    unittest.main()
