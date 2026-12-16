from __future__ import annotations

import copy
import struct
import tempfile
import unittest
from pathlib import Path

from toolkit.conversion.data_converter import ConversionError, DataConverter
from toolkit.extraction.aipolicy import (
    AipolicyExtractor,
    AipolicyFormatError,
    AipolicySourceAuthorization,
    validate_aipolicy_schema,
)
from toolkit.extraction.elements import PrivateRecordStore


def make_cond_leaf(c_type: int, param: bytes = b"") -> bytes:
    return struct.pack("<ii", c_type, len(param)) + param + struct.pack("<i", 3)


def make_cond_unary(c_type: int, child: bytes, branch_tag: int = 2) -> bytes:
    return struct.pack("<ii", c_type, 0) + struct.pack("<i", branch_tag) + child + struct.pack("<i", 4)


def make_cond_binary(c_type: int, left: bytes, right: bytes) -> bytes:
    return (
        struct.pack("<ii", c_type, 0)
        + struct.pack("<i", 1)
        + left
        + struct.pack("<i", 2)
        + right
        + struct.pack("<i", 4)
    )


def make_op(op_type: int, op_param: bytes, target_type: int = 0, occ_bits: int | None = None) -> bytes:
    t_bytes = struct.pack("<iI", target_type, occ_bits or 0) if target_type == 6 else struct.pack("<i", target_type)
    return struct.pack("<i", op_type) + op_param + t_bytes


def make_trigger(
    ver: int = 1,
    uid: int = 10,
    flags: tuple[int, int, int] = (1, 0, 1),
    name_bytes: bytes = b"trig_default\x00",
    cond_bytes: bytes | None = None,
    ops: list[bytes] | None = None,
) -> bytes:
    sz = (name_bytes + b"\x00" * 128)[:128]
    c_raw = cond_bytes if cond_bytes is not None else make_cond_leaf(2)
    op_list = ops if ops is not None else []
    return (
        struct.pack("<IIBBB", ver, uid, *flags)
        + sz
        + c_raw
        + struct.pack("<i", len(op_list))
        + b"".join(op_list)
    )


def make_policy(uid: int, triggers: list[bytes], p_ver: int = 0) -> bytes:
    return struct.pack("<IIi", p_ver, uid, len(triggers)) + b"".join(triggers)


def make_aipolicy_file(policies: list[bytes], f_ver: int = 0) -> bytes:
    return struct.pack("<Ii", f_ver, len(policies)) + b"".join(policies)


class TestTk07SyntheticContracts(unittest.TestCase):
    def test_01_wrong_versions_and_authorization_identity(self) -> None:
        for bad_fver in (1, 2, 0xFFFFFFFF):
            with self.assertRaises(AipolicyFormatError):
                AipolicyExtractor.segment_bytes(make_aipolicy_file([], f_ver=bad_fver))
        with self.assertRaises(AipolicyFormatError):
            AipolicyExtractor.segment_bytes(make_aipolicy_file([make_policy(1, [], p_ver=1)]))
        with self.assertRaises(AipolicyFormatError):
            AipolicyExtractor.segment_bytes(make_aipolicy_file([make_policy(1, [make_trigger(ver=2)])]))
        with self.assertRaises(ValueError):
            AipolicySourceAuthorization("bad", r"C:\synthetic\aipolicy.data", "a" * 64, 100).validate()

    def test_02_truncations_negative_excessive_counters_and_residual_bytes(self) -> None:
        for ln in (0, 3, 7):
            with self.assertRaises(AipolicyFormatError):
                AipolicyExtractor.segment_bytes(b"\x00" * ln)
        with self.assertRaises(AipolicyFormatError):
            AipolicyExtractor.segment_bytes(struct.pack("<Ii", 0, -1))
        with self.assertRaises(AipolicyFormatError):
            AipolicyExtractor.segment_bytes(struct.pack("<Ii", 0, 5_000_000))
        with self.assertRaises(AipolicyFormatError):
            AipolicyExtractor.segment_bytes(struct.pack("<Ii", 0, 1) + struct.pack("<IIi", 0, 1, -2))

        valid = make_aipolicy_file([make_policy(1, [make_trigger(ops=[make_op(0, struct.pack("<I", 1))])])])
        for cut in (12, 50, len(valid) - 5, len(valid) - 1):
            with self.assertRaises(AipolicyFormatError):
                AipolicyExtractor.segment_bytes(valid[:cut])
        with self.assertRaises(AipolicyFormatError):
            AipolicyExtractor.segment_bytes(valid + b"\x00")

    def test_03_condition_tree_validation_and_malformed_tags(self) -> None:
        # Invalid condition iType 9
        bad_cond = struct.pack("<iii", 9, 0, 3)
        with self.assertRaises(AipolicyFormatError):
            AipolicyExtractor.segment_bytes(make_aipolicy_file([make_policy(1, [make_trigger(cond_bytes=bad_cond)])]))
        # Wrong param_size for c_hp_less (expected 4, given 0)
        bad_psz = struct.pack("<iii", 1, 0, 3)
        with self.assertRaises(AipolicyFormatError):
            AipolicyExtractor.segment_bytes(make_aipolicy_file([make_policy(1, [make_trigger(cond_bytes=bad_psz)])]))
        # Invalid subnode tag 99 (prevents original loader infinite loop)
        bad_tag = struct.pack("<iii", 2, 0, 99)
        with self.assertRaises(AipolicyFormatError):
            AipolicyExtractor.segment_bytes(make_aipolicy_file([make_policy(1, [make_trigger(cond_bytes=bad_tag)])]))
        # Duplicate left branch tag 1
        leaf = make_cond_leaf(2)
        dup_left = struct.pack("<iii", 7, 0, 1) + leaf + struct.pack("<i", 1) + leaf + struct.pack("<i", 4)
        with self.assertRaises(AipolicyFormatError):
            AipolicyExtractor.segment_bytes(make_aipolicy_file([make_policy(1, [make_trigger(cond_bytes=dup_left)])]))

    def test_04_v0_vs_v1_triggers_special_floats_raw_strings_and_all_ops(self) -> None:
        # Special IEEE-754 float32s: -0.0 (0x80000000) in c_hp_less, custom sNaN (0x7F800001) in c_random
        c_tree = make_cond_binary(
            7,
            make_cond_leaf(1, struct.pack("<I", 0x80000000)),
            make_cond_unary(5, make_cond_leaf(3, struct.pack("<I", 0x7F800001)), branch_tag=2),
        )
        no_nul_name = b"X" * 128
        post_nul_name = b"boss\x00\xff\xfe\x80" + bytes(range(120))
        talk_raw = b"\x60\x4f\x7d\x59\x00\xff\xfe"  # odd 7-byte arbitrary buffer preserved raw

        t_v0 = make_trigger(
            ver=0,
            uid=101,
            flags=(0x02, 0xFF, 0x7F),
            name_bytes=no_nul_name,
            cond_bytes=c_tree,
            ops=[
                make_op(1, struct.pack("<II", 500, 3), target_type=6, occ_bits=0xAB),
                make_op(2, struct.pack("<I", len(talk_raw)) + talk_raw, target_type=0),
                make_op(7, struct.pack("<III", 1, 20, 5), target_type=7),
                make_op(14, struct.pack("<I", 4001), target_type=0),  # v0: 4-byte O_ACTIVE_CONTROLLER
            ],
        )
        t_v1 = make_trigger(
            ver=1,
            uid=102,
            flags=(1, 1, 0),
            name_bytes=post_nul_name,
            cond_bytes=make_cond_leaf(0, struct.pack("<I", 1)),
            ops=[
                make_op(3, b"", target_type=1),
                make_op(14, struct.pack("<IB", 4002, 0x05) + b"\xde\xad\xbe", target_type=7),  # v1: 8B with 3B padding
            ],
        )
        raw = make_aipolicy_file([make_policy(1, []), make_policy(2, [t_v0, t_v1])])
        extractor = AipolicyExtractor()

        with tempfile.TemporaryDirectory() as folder:
            store = PrivateRecordStore(Path(folder) / "store")
            ext = extractor.extract_bytes(raw, store, source_scope="synthetic")
            conv = DataConverter().convert(extractor.conversion_source(ext), source_hash=ext["source_sha256"])

            validate_aipolicy_schema(ext)
            validate_aipolicy_schema(conv)
            rep = DataConverter.validation_report(conv)
            by_lvl = {r["level"]: r["state"] for r in rep["results"]}
            self.assertEqual(by_lvl["V01"], "PASS")
            self.assertEqual(by_lvl["V02"], "PASS")
            self.assertEqual(by_lvl["V05"], "NOT_TESTED")

            # Verify special float bits, flags, talk bytes, and v1 padding preserved
            trig0_fields = conv["records"][2]["known"]["fields"]
            self.assertEqual(trig0_fields["bActive_raw_u8"], 0x02)
            self.assertEqual(trig0_fields["bRun_raw_u8"], 0xFF)
            self.assertIsNone(trig0_fields["szName"]["first_nul_offset"])
            left_hp = trig0_fields["condition_tree"]["branches"][0]["node"]["decoded_param"]["fPercent"]
            right_rnd = trig0_fields["condition_tree"]["branches"][1]["node"]["branches"][0]["node"]["decoded_param"]["fProbability"]
            self.assertEqual(left_hp["bits_u32"], 0x80000000)
            self.assertEqual(right_rnd["bits_u32"], 0x7F800001)
            self.assertEqual(right_rnd["ieee754_class"], "nan")

            v1_ctrl_op = conv["records"][-1]["known"]["fields"]["operation_param"]
            self.assertEqual(v1_ctrl_op["bStop_raw_u8"], 0x05)
            self.assertEqual(v1_ctrl_op["padding_3b_hex"], "deadbe")

            rebuilt_a = extractor.reconstruct_from_extracted(ext, store)
            rebuilt_b = DataConverter.reconstruct_aipolicy(
                conv,
                store,
                header_segment=ext["header_segment"],
                full_source_size=len(raw),
                full_source_sha256=ext["source_sha256"],
            )
            self.assertEqual(rebuilt_a, raw)
            self.assertEqual(rebuilt_b, raw)

    def test_05_hierarchy_integrity_pilot_stability_and_corruption_detection(self) -> None:
        policies = [
            make_policy(10 + i, [] if i == 0 else [make_trigger(ver=i % 2, uid=100 + i, ops=[make_op(0, struct.pack("<I", i))])])
            for i in range(4)
        ]
        raw = make_aipolicy_file(policies)
        extractor = AipolicyExtractor()
        pilot = extractor.select_pilot_policies(raw, max_policies=2)
        self.assertEqual(pilot["selected_policy_count"], 2)

        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            # Partial descendant selection must fail
            with self.assertRaises(AipolicyFormatError):
                extractor.extract_bytes(raw, PrivateRecordStore(root / "bad1"), selected_segment_indices=[2, 3], source_scope="synthetic")
            with self.assertRaises(AipolicyFormatError):
                extractor.extract_bytes(raw, PrivateRecordStore(root / "bad2"), selected_segment_indices=[3, 4], source_scope="synthetic")

            p_store = PrivateRecordStore(root / "pilot")
            f_store = PrivateRecordStore(root / "full")
            p_ext = extractor.extract_bytes(raw, p_store, selected_segment_indices=pilot["selected_segment_indices"], source_scope="synthetic")
            f_ext = extractor.extract_bytes(raw, f_store, source_scope="synthetic")
            p_conv = DataConverter().convert(extractor.conversion_source(p_ext), source_hash=p_ext["source_sha256"])
            f_conv = DataConverter().convert(extractor.conversion_source(f_ext), source_hash=f_ext["source_sha256"])

            # ID & content stability between pilot and full expansion
            full_map = {r["original_id"]: r for r in f_conv["records"]}
            for prec in p_conv["records"]:
                frec = full_map[prec["original_id"]]
                self.assertEqual(prec["index"], frec["index"])
                self.assertEqual(prec["known"], frec["known"])

            # Converter rejects incomplete hierarchy if an operation is dropped
            broken = extractor.conversion_source(copy.deepcopy(f_ext))
            broken["records"] = [r for r in broken["records"] if r["known"]["structural_type"] != "AIPOLICY_OPERATION"]
            with self.assertRaises(ConversionError):
                DataConverter().convert(broken, source_hash=f_ext["source_sha256"])

            # Tampering with converted IR field detected by Reconstruction B
            tampered = copy.deepcopy(f_conv)
            tampered["records"][0]["known"]["fields"]["uID_raw_u32"] += 99
            with self.assertRaises(ConversionError):
                DataConverter.reconstruct_aipolicy(tampered, f_store, header_segment=f_ext["header_segment"])

            # Corrupting binary pack on disk detected by both A and B
            pack_file = root / "full" / "segments" / "records.pack"
            b_arr = bytearray(pack_file.read_bytes())
            b_arr[0] ^= 0xFF
            pack_file.write_bytes(bytes(b_arr))
            with self.assertRaises(AipolicyFormatError):
                extractor.reconstruct_from_extracted(f_ext, f_store)
            with self.assertRaises(ConversionError):
                DataConverter.reconstruct_aipolicy(f_conv, f_store, header_segment=f_ext["header_segment"])


if __name__ == "__main__":
    unittest.main()
