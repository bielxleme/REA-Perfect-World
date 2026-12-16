from __future__ import annotations

import copy
import struct
import tempfile
import unittest
from pathlib import Path

from toolkit.conversion.data_converter import ConversionError, DataConverter
from toolkit.core.foundation import sha256
from toolkit.extraction.elements import PrivateRecordStore
from toolkit.extraction.tasks import (
    MAX_TASK_DEPTH,
    TASKS_FIXED_BASE_BYTES,
    TASKS_MAGIC,
    TASKS_VERSION,
    TasksExtractor,
    TasksFormatError,
    TasksSourceAuthorization,
    validate_tasks_schema,
)


def make_award_data(cands: list[tuple[int, int]] | None = None, fill: int = 0x11) -> bytes:
    cand_list = cands or []
    base = bytearray([fill & 0xFF] * 75)
    struct.pack_into("<I", base, 0x43, len(cand_list))
    parts = [bytes(base)]
    for flag_u8, n_items in cand_list:
        parts.append(struct.pack("<BI", flag_u8 & 0xFF, n_items))
        parts.append(bytes([(fill + 3) & 0xFF]) * (n_items * 13))
    return b"".join(parts)


def make_award_ratio_scale(scales: list[bytes] | None = None) -> bytes:
    sc = scales or []
    return struct.pack("<I5f", len(sc), 0.1, 0.2, 0.3, 0.4, 0.5) + b"".join(sc)


def make_award_items_scale(item_id: int = 0, scales: list[bytes] | None = None) -> bytes:
    sc = scales or []
    return struct.pack("<II5I", len(sc), item_id, 1, 2, 3, 4, 5) + b"".join(sc)


def make_masked_string(char_count: int, mask_word: int = 0x249D) -> bytes:
    payload = b"".join(struct.pack("<H", (0x0041 + (i % 26)) ^ (mask_word & 0xFFFF)) for i in range(char_count))
    return struct.pack("<I", char_count) + payload


def make_talk_proc(id_talk: int = 0, windows: list[tuple[int, int]] | None = None) -> bytes:
    wins = windows or []
    name_128 = (b" synthetic_dlg\x00" + b"\xaa" * 128)[:128]
    parts = [struct.pack("<I", id_talk), name_128, struct.pack("<I", len(wins))]
    for idx, (text_chars, n_opts) in enumerate(wins):
        parts.append(struct.pack("<III", idx + 1, 0, text_chars))
        parts.append(b"\x55\x66" * text_chars)
        parts.append(struct.pack("<I", n_opts))
        parts.append(b"\x77" * (n_opts * 136))
    return b"".join(parts)


def make_task_node(
    task_id: int = 1001,
    *,
    has_sign: int = 0,
    n_timetable: int = 0,
    n_prem_items: int = 0,
    n_given_items: int = 0,
    b_teamwork: int = 0,
    n_team_mems: int = 0,
    n_monsters: int = 0,
    n_items_wanted: int = 0,
    award_s: bytes | None = None,
    award_f: bytes | None = None,
    awak_ratio_s: bytes | None = None,
    awak_ratio_f: bytes | None = None,
    awak_items_s: bytes | None = None,
    awak_items_f: bytes | None = None,
    string_lens: tuple[int, int, int, int] = (0, 0, 0, 0),
    talk_procs: list[bytes] | None = None,
    children: list[bytes] | None = None,
) -> bytes:
    base = bytearray(b"\x22" * TASKS_FIXED_BASE_BYTES)
    struct.pack_into("<I", base, 0x00, task_id)
    base[0x40] = has_sign & 0xFF
    struct.pack_into("<I", base, 0x4E, n_timetable)
    struct.pack_into("<I", base, 0xCA, n_prem_items)
    struct.pack_into("<I", base, 0xD3, n_given_items)
    base[0x176] = b_teamwork & 0xFF
    struct.pack_into("<I", base, 0x191, n_team_mems)
    struct.pack_into("<I", base, 0x1A2, n_monsters)
    struct.pack_into("<I", base, 0x1AA, n_items_wanted)

    parts: list[bytes] = [bytes(base)]
    if has_sign != 0:
        parts.append(b"\x33" * 60)
    parts.append(b"\x44" * (n_timetable * 48))
    parts.append(b"\x45" * (n_prem_items * 13))
    parts.append(b"\x46" * (n_given_items * 13))
    if b_teamwork != 0:
        parts.append(b"\x47" * (n_team_mems * 32))
    parts.append(b"\x48" * (n_monsters * 22))
    parts.append(b"\x49" * (n_items_wanted * 13))

    parts.append(award_s if award_s is not None else make_award_data())
    parts.append(award_f if award_f is not None else make_award_data())
    parts.append(awak_ratio_s if awak_ratio_s is not None else make_award_ratio_scale())
    parts.append(awak_ratio_f if awak_ratio_f is not None else make_award_ratio_scale())
    parts.append(awak_items_s if awak_items_s is not None else make_award_items_scale())
    parts.append(awak_items_f if awak_items_f is not None else make_award_items_scale())

    for clen in string_lens:
        parts.append(make_masked_string(clen, mask_word=task_id & 0xFFFF))

    tps = talk_procs if talk_procs is not None else [make_talk_proc() for _ in range(5)]
    assert len(tps) == 5
    parts.extend(tps)

    ch_list = children or []
    parts.append(struct.pack("<I", len(ch_list)))
    parts.extend(ch_list)
    return b"".join(parts)


def make_tasks_file(roots: list[bytes], *, magic: int = TASKS_MAGIC, version: int = TASKS_VERSION) -> bytes:
    header_size = 12 + 4 * len(roots)
    offsets: list[int] = []
    cur = header_size
    for r in roots:
        offsets.append(cur)
        cur += len(r)
    hdr = struct.pack("<III", magic, version, len(roots))
    off_tbl = struct.pack(f"<{len(offsets)}I", *offsets) if offsets else b""
    return hdr + off_tbl + b"".join(roots)


class TestTk08SyntheticContracts(unittest.TestCase):
    def test_01_magic_version_offset_table_and_authorization_identity(self) -> None:
        root = make_task_node(100)
        for bad_magic in (0x11223344, 0x00000000, 0xFFFFFFFF):
            with self.assertRaises(TasksFormatError):
                TasksExtractor.segment_bytes(make_tasks_file([root], magic=bad_magic))
        for bad_ver in (0, 54, 56, 999):
            with self.assertRaises(TasksFormatError):
                TasksExtractor.segment_bytes(make_tasks_file([root], version=bad_ver))

        # Mismatched root offset table (second root offset shifted by +4)
        valid_two = bytearray(make_tasks_file([make_task_node(1), make_task_node(2)]))
        second_off = struct.unpack_from("<I", valid_two, 16)[0]
        struct.pack_into("<I", valid_two, 16, second_off + 4)
        with self.assertRaises(TasksFormatError):
            TasksExtractor.segment_bytes(bytes(valid_two))

        with self.assertRaises(ValueError):
            TasksSourceAuthorization("bad", r"C:\synthetic\tasks.data", "b" * 64, 12345).validate()

    def test_02_truncations_excessive_counters_and_residual_bytes(self) -> None:
        for short_len in (0, 4, 11):
            with self.assertRaises(TasksFormatError):
                TasksExtractor.segment_bytes(b"\x00" * short_len)

        # Truncated root record (< 534 bytes)
        bad_short_root = struct.pack("<IIII", TASKS_MAGIC, TASKS_VERSION, 1, 16) + (b"\x00" * 100)
        with self.assertRaises(TasksFormatError):
            TasksExtractor.segment_bytes(bad_short_root)

        # Forged huge array count (0x7FFFFFFF) in ulPremItems (+0xCA of fixed base)
        valid_one = bytearray(make_tasks_file([make_task_node(10, string_lens=(4, 0, 2, 0))]))
        forged_arr = bytearray(valid_one)
        struct.pack_into("<I", forged_arr, 16 + 0xCA, 0x7FFFFFFF)
        with self.assertRaises(TasksFormatError):
            TasksExtractor.segment_bytes(bytes(forged_arr))

        # Forged signed-negative / uint32-max sub_count footer
        forged_sub = bytearray(valid_one)
        struct.pack_into("<I", forged_sub, len(forged_sub) - 4, 0xFFFFFFFF)
        with self.assertRaises(TasksFormatError):
            TasksExtractor.segment_bytes(bytes(forged_sub))

        # Mid-record truncations and trailing residual bytes
        for cut in (20, 600, len(valid_one) - 10, len(valid_one) - 1):
            with self.assertRaises(TasksFormatError):
                TasksExtractor.segment_bytes(bytes(valid_one[:cut]))
        with self.assertRaises(TasksFormatError):
            TasksExtractor.segment_bytes(bytes(valid_one) + b"\x00\x00\x00\x00")

    def test_03_excessive_recursion_depth_guard(self) -> None:
        # Build chain of depth MAX_TASK_DEPTH + 1 (34 levels, 0-based depth 33 > 32)
        deep_node = make_task_node(9000)
        for d in range(MAX_TASK_DEPTH + 1):
            deep_node = make_task_node(8000 + d, children=[deep_node])
        with self.assertRaises(TasksFormatError):
            TasksExtractor.segment_bytes(make_tasks_file([deep_node]))

        # Depth 3 (4 tree levels: 0 -> 1 -> 2 -> 3) is valid
        ok_node = make_task_node(1, children=[make_task_node(2, children=[make_task_node(3, children=[make_task_node(4)])])])
        seg = TasksExtractor.segment_bytes(make_tasks_file([ok_node]))
        self.assertEqual(seg["summary"]["hierarchy_metrics"]["max_depth_zero_based"], 3)
        self.assertEqual(seg["summary"]["counts_by_type"]["structural_records_excluding_header"], 4)

    def test_04_all_14_blocks_conditional_flags_masked_strings_and_dual_reconstruction(self) -> None:
        grandchild = make_task_node(301, n_monsters=2, string_lens=(5, 1, 0, 2))
        child = make_task_node(
            201,
            b_teamwork=0,
            n_team_mems=9,  # unserialized when b_teamwork == 0, raw count preserved
            n_items_wanted=3,
            children=[grandchild],
        )
        rich_root = make_task_node(
            101,
            has_sign=0x03,  # non-boolean nonzero raw flag preserved
            n_timetable=2,
            n_prem_items=1,
            n_given_items=2,
            b_teamwork=0x02,
            n_team_mems=2,
            n_monsters=1,
            n_items_wanted=1,
            award_s=make_award_data([(1, 2), (0, 1)]),
            awak_ratio_s=make_award_ratio_scale([make_award_data([(1, 1)])]),
            awak_items_f=make_award_items_scale(777, [make_award_data([(0, 3)])]),
            string_lens=(12, 4, 6, 3),
            talk_procs=[
                make_talk_proc(10, [(8, 2), (4, 0)]),
                make_talk_proc(0, []),
                make_talk_proc(20, [(3, 1)]),
                make_talk_proc(0, []),
                make_talk_proc(30, [(0, 1)]),
            ],
            children=[child],
        )
        leaf_root = make_task_node(102)
        raw = make_tasks_file([rich_root, leaf_root])
        extractor = TasksExtractor()

        with tempfile.TemporaryDirectory() as folder:
            store = PrivateRecordStore(Path(folder) / "store")
            ext = extractor.extract_bytes(raw, store, source_scope="synthetic")
            conv = DataConverter().convert(extractor.conversion_source(ext), source_hash=ext["source_sha256"])

            validate_tasks_schema(ext)
            validate_tasks_schema(conv)
            rep = DataConverter.validation_report(conv)
            by_lvl = {r["level"]: r["state"] for r in rep["results"]}
            self.assertEqual(by_lvl["V01"], "PASS")
            self.assertEqual(by_lvl["V02"], "PASS")
            self.assertEqual(by_lvl["V04"], "NOT_TESTED")
            self.assertEqual(by_lvl["V05"], "NOT_TESTED")

            r0_fields = conv["records"][0]["known"]["fields"]
            self.assertEqual(r0_fields["has_sign_raw_u8"], 0x03)
            self.assertEqual(r0_fields["sign_block"]["byte_length"], 60)
            self.assertEqual(r0_fields["b_teamwork_raw_u8"], 0x02)
            self.assertEqual(r0_fields["arrays"]["team_mems_32b"]["byte_length"], 64)
            self.assertEqual(r0_fields["masked_strings"][0]["encoding"], "UNKNOWN_XOR_MASKED_UTF16LE")

            c_fields = conv["records"][1]["known"]["fields"]
            self.assertEqual(c_fields["b_teamwork_raw_u8"], 0)
            self.assertEqual(c_fields["counts"]["ulTeamMems"], 9)
            self.assertEqual(c_fields["arrays"]["team_mems_32b"]["byte_length"], 0)

            rebuilt_a = extractor.reconstruct_from_extracted(ext, store)
            rebuilt_b = DataConverter.reconstruct_tasks(
                conv,
                store,
                header_segment=ext["header_segment"],
                full_source_size=len(raw),
                full_source_sha256=ext["source_sha256"],
            )
            self.assertEqual(rebuilt_a, raw)
            self.assertEqual(rebuilt_b, raw)

    def test_05_hierarchy_completeness_pilot_stability_and_ir_store_tampering(self) -> None:
        roots = [
            make_task_node(10, children=[make_task_node(11, children=[make_task_node(12)])]),
            make_task_node(20, has_sign=1),
            make_task_node(30, b_teamwork=1, n_team_mems=1, children=[make_task_node(31)]),
        ]
        raw = make_tasks_file(roots)
        extractor = TasksExtractor()
        pilot = extractor.select_pilot_roots(raw, max_roots=2)
        self.assertEqual(pilot["selected_root_count"], 2)

        with tempfile.TemporaryDirectory() as folder:
            root_dir = Path(folder)
            # Incomplete subtree (root 1 without child 2 and grandchild 3) rejected
            with self.assertRaises(TasksFormatError):
                extractor.extract_bytes(raw, PrivateRecordStore(root_dir / "bad1"), selected_segment_indices=[1, 2], source_scope="synthetic")
            # Orphan subnode without root rejected
            with self.assertRaises(TasksFormatError):
                extractor.extract_bytes(raw, PrivateRecordStore(root_dir / "bad2"), selected_segment_indices=[2, 3], source_scope="synthetic")

            p_store = PrivateRecordStore(root_dir / "pilot")
            f_store = PrivateRecordStore(root_dir / "full")
            p_ext = extractor.extract_bytes(raw, p_store, selected_segment_indices=pilot["selected_segment_indices"], source_scope="synthetic")
            f_ext = extractor.extract_bytes(raw, f_store, source_scope="synthetic")
            p_conv = DataConverter().convert(extractor.conversion_source(p_ext), source_hash=p_ext["source_sha256"])
            f_conv = DataConverter().convert(extractor.conversion_source(f_ext), source_hash=f_ext["source_sha256"])

            full_map = {r["original_id"]: r for r in f_conv["records"]}
            for prec in p_conv["records"]:
                frec = full_map[prec["original_id"]]
                self.assertEqual(prec["index"], frec["index"])
                self.assertEqual(prec["known"], frec["known"])

            # Converter rejects dropped subordinate node
            broken = extractor.conversion_source(copy.deepcopy(f_ext))
            broken["records"] = [r for r in broken["records"] if r["index"] != 3]
            with self.assertRaises(ConversionError):
                DataConverter().convert(broken, source_hash=f_ext["source_sha256"])

            # Tampering with converted IR field EVEN WITH recomputed result_hash is rejected by Mechanism B
            tampered = copy.deepcopy(f_conv)
            tampered["records"][0]["known"]["fields"]["m_ID_raw_u32"] = 999999
            del tampered["result_hash"]
            tampered["result_hash"] = sha256(tampered)
            with self.assertRaises(ConversionError):
                DataConverter.reconstruct_tasks(tampered, f_store, header_segment=f_ext["header_segment"])

            # Tampering with masked string hash EVEN WITH recomputed result_hash is rejected by Mechanism B
            tampered_str = copy.deepcopy(f_conv)
            tampered_str["records"][0]["known"]["fields"]["masked_strings"][0]["payload_sha256"] = "0" * 64
            del tampered_str["result_hash"]
            tampered_str["result_hash"] = sha256(tampered_str)
            with self.assertRaises(ConversionError):
                DataConverter.reconstruct_tasks(tampered_str, f_store, header_segment=f_ext["header_segment"])

            # Corrupting records.pack on disk is rejected by both Mechanism A and Mechanism B
            pack_file = root_dir / "full" / "segments" / "records.pack"
            arr = bytearray(pack_file.read_bytes())
            arr[10] ^= 0xFF
            pack_file.write_bytes(bytes(arr))
            with self.assertRaises(TasksFormatError):
                extractor.reconstruct_from_extracted(f_ext, f_store)
            with self.assertRaises(ConversionError):
                DataConverter.reconstruct_tasks(f_conv, f_store, header_segment=f_ext["header_segment"])


if __name__ == "__main__":
    unittest.main()
