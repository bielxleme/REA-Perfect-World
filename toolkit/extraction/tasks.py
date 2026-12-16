"""Evidence-bound, read-only structural extraction for PW 1.2.6 ``tasks.data`` (v55).

Reuses the exact binary deserialization specification recovered and validated in
``LAB-005C`` (``ATaskTemplMan::LoadTasksFromPack`` ``0x00630c10``,
``ATaskTempl::LoadFromBinFile`` ``0x0062e550``, recursive deserializer
``0x0062f6c0``, and ``ATaskTemplFixedData`` ``0x0062cd70``).  Preserves all root
and subordinate ``ATaskTempl`` task nodes, 14-block internal node boundaries,
conditional blocks, awards, masked UTF-16LE string envelopes
(``encoding = UNKNOWN_XOR_MASKED_UTF16LE``, zero proprietary text unmasked),
``talk_proc`` dialogue trees, raw binary segments, and ``NOT_DECODED`` external
references without semantic invention or ``SRV-13`` (``libtask.so``) execution claims.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import stat
import struct
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from toolkit.core.foundation import sha256
from toolkit.extraction.elements import PrivateRecordStore, _is_reparse

EXTRACTOR_ID = "tk03.tasks-selective"
EXTRACTOR_VERSION = "0.1.0"
TASKS_SOURCE_BYTES = 20_784_995
TASKS_SOURCE_SHA256 = "2c37bd5a069747efc8924c7139a9b1dc692622000e2a62cc163ea8312ffffaf2"
TASKS_MAGIC = 0x93858361
TASKS_VERSION = 55
TASKS_HEADER_PREFIX_BYTES = 12
TASKS_FIXED_BASE_BYTES = 534
TASKS_SIGN_BLOCK_BYTES = 60
TASKS_AWARD_BASE_BYTES = 75
TASKS_TALK_PROC_HEADER_BYTES = 136
TASKS_TALK_OPTION_BYTES = 136
TASKS_MIN_NODE_SELF_BYTES = 1488
TASKS_HISTORICAL_ROOT_COUNT = 2817
TASKS_HISTORICAL_TOTAL_NODES = 7992
MAX_TASK_DEPTH = 32
MAX_ARRAY_COUNT = 100_000
MAX_TEXT_CHARS = 200_000

TASKS_LIMITATIONS = [
    "internal field-by-field semantics inside fixed blocks (534 B ATaskTemplFixedData, 75 B AWARD_DATA, 22 B MONSTER_WANTED, 13 B ITEM_WANTED) remain PARTIAL/PENDING",
    "external references (item IDs, monster IDs, NPC IDs, skill IDs, map/zone IDs, task prerequisite/mutex links) remain NOT_DECODED",
    "XOR-masked UTF-16LE mission strings and talk_proc dialogue buffers retain raw masked bytes without proprietary text extraction (encoding = UNKNOWN_XOR_MASKED_UTF16LE / UNKNOWN)",
    "server-side runtime task execution and SRV-13 (libtask.so) behavioral rules remain PARTIAL and unverified by structural deserialization",
]

_SHA256_RE = re.compile(r"^[0-9a-f]{64}$")


class TasksFormatError(RuntimeError):
    """The source or an asserted tasks.data v55 structure violates the proven layout."""


class TasksSafetyError(TasksFormatError):
    """The allow-listed source or private store failed a safety or hash check."""


def _digest(data: bytes | memoryview) -> str:
    return hashlib.sha256(data).hexdigest()


def _safe_regular(path: Path) -> Path:
    candidate = path.absolute()
    for component in (candidate.parent, *candidate.parents):
        if _is_reparse(component):
            raise TasksSafetyError("source path contains a link or reparse point")
    if _is_reparse(candidate) or not candidate.is_file():
        raise TasksSafetyError("source must be a regular non-link file")
    return candidate


def _ensure_safe_store_dir(root: Path) -> Path:
    resolved = Path(root).absolute()
    resolved.mkdir(parents=True, exist_ok=True)
    for item in (resolved, *resolved.parents):
        if item.exists() and _is_reparse(item):
            raise TasksSafetyError("private destination contains a link or reparse point")
    return resolved


def _atomic_write_bytes(destination: Path, payload: bytes) -> None:
    _ensure_safe_store_dir(destination.parent)
    temporary = destination.with_name(f".{destination.name}.{uuid.uuid4().hex}.tmp")
    with temporary.open("xb") as stream:
        stream.write(payload)
        stream.flush()
        os.fsync(stream.fileno())
    os.replace(temporary, destination)


def _req_int(mapping: dict[str, Any], key: str, lo: int, hi: int) -> int:
    val = mapping.get(key)
    if isinstance(val, bool) or not isinstance(val, int) or not lo <= val <= hi:
        raise TasksFormatError(f"invalid integer field {key}")
    return val


def _req_sha256(mapping: dict[str, Any], key: str) -> str:
    val = mapping.get(key)
    if not isinstance(val, str) or not _SHA256_RE.fullmatch(val):
        raise TasksFormatError(f"invalid sha256 field {key}")
    return val


def _parse_award_data(mv: memoryview, pos: int, limit: int, node_start: int) -> tuple[dict[str, Any], int, int, int]:
    """Parse one AWARD_DATA block, returning (descriptor, new_pos, cand_count, total_cand_items)."""
    start = pos
    if pos + TASKS_AWARD_BASE_BYTES > limit:
        raise TasksFormatError(f"truncated AWARD_DATA 75-byte base at offset {pos}")
    ul_cand = struct.unpack_from("<I", mv, pos + 0x43)[0]
    pos += TASKS_AWARD_BASE_BYTES
    if ul_cand > MAX_ARRAY_COUNT or pos + ul_cand * 5 > limit:
        raise TasksFormatError(f"invalid or excessive AWARD_DATA ulCandItems {ul_cand} at offset {start}")

    cand_entries: list[dict[str, int]] = []
    total_items = 0
    for _ in range(ul_cand):
        if pos + 5 > limit:
            raise TasksFormatError(f"truncated AWARD_ITEMS_CAND header at offset {pos}")
        flag_u8 = mv[pos]
        n_items = struct.unpack_from("<I", mv, pos + 1)[0]
        pos += 5
        if n_items > MAX_ARRAY_COUNT or pos + n_items * 13 > limit:
            raise TasksFormatError(f"invalid or truncated AWARD_ITEMS_CAND items ({n_items}) at offset {pos}")
        pos += n_items * 13
        cand_entries.append({"flag_raw_u8": int(flag_u8), "item_count": int(n_items)})
        total_items += n_items

    desc = {
        "rel_offset": start - node_start,
        "byte_length": pos - start,
        "ulCandItems": int(ul_cand),
        "total_cand_items": int(total_items),
        "cand_entries": cand_entries,
        "sha256": _digest(mv[start:pos]),
    }
    return desc, pos, int(ul_cand), int(total_items)


def _parse_award_ratio_scale(mv: memoryview, pos: int, limit: int, node_start: int) -> tuple[dict[str, Any], int, int, int]:
    start = pos
    if pos + 24 > limit:
        raise TasksFormatError(f"truncated AWARD_RATIO_SCALE header at offset {pos}")
    ul_scales = struct.unpack_from("<I", mv, pos)[0]
    pos += 24
    if ul_scales > MAX_ARRAY_COUNT or pos + ul_scales * TASKS_AWARD_BASE_BYTES > limit:
        raise TasksFormatError(f"invalid or excessive AWARD_RATIO_SCALE count {ul_scales} at offset {start}")

    scales: list[dict[str, Any]] = []
    tot_cands = 0
    tot_items = 0
    for _ in range(ul_scales):
        ad, pos, c_cnt, i_cnt = _parse_award_data(mv, pos, limit, node_start)
        scales.append(ad)
        tot_cands += c_cnt
        tot_items += i_cnt

    desc = {
        "rel_offset": start - node_start,
        "byte_length": pos - start,
        "ulScales": int(ul_scales),
        "scales": scales,
        "sha256": _digest(mv[start:pos]),
    }
    return desc, pos, tot_cands, tot_items


def _parse_award_items_scale(mv: memoryview, pos: int, limit: int, node_start: int) -> tuple[dict[str, Any], int, int, int]:
    start = pos
    if pos + 28 > limit:
        raise TasksFormatError(f"truncated AWARD_ITEMS_SCALE header at offset {pos}")
    ul_scales, item_id_raw = struct.unpack_from("<II", mv, pos)
    pos += 28
    if ul_scales > MAX_ARRAY_COUNT or pos + ul_scales * TASKS_AWARD_BASE_BYTES > limit:
        raise TasksFormatError(f"invalid or excessive AWARD_ITEMS_SCALE count {ul_scales} at offset {start}")

    scales: list[dict[str, Any]] = []
    tot_cands = 0
    tot_items = 0
    for _ in range(ul_scales):
        ad, pos, c_cnt, i_cnt = _parse_award_data(mv, pos, limit, node_start)
        scales.append(ad)
        tot_cands += c_cnt
        tot_items += i_cnt

    desc = {
        "rel_offset": start - node_start,
        "byte_length": pos - start,
        "ulScales": int(ul_scales),
        "ulItemId_raw_u32": int(item_id_raw),
        "scales": scales,
        "sha256": _digest(mv[start:pos]),
    }
    return desc, pos, tot_cands, tot_items


def parse_task_node_self(
    mv: memoryview,
    pos: int,
    limit: int,
    depth: int = 0,
) -> tuple[int, int, dict[str, Any], dict[str, int]]:
    """Parse a single ATaskTempl node's own contiguous byte span [node_start, self_end).

    Stops immediately after reading the 4-byte ``sub_count`` footer so child nodes
    form separate, non-overlapping contiguous segments in pre-order traversal.
    """
    if depth < 0 or depth > MAX_TASK_DEPTH:
        raise TasksFormatError(f"task hierarchy depth {depth} exceeds MAX_TASK_DEPTH ({MAX_TASK_DEPTH})")
    node_start = pos
    if pos + TASKS_MIN_NODE_SELF_BYTES > limit:
        raise TasksFormatError(f"truncated ATaskTempl node at offset {pos} (remaining < {TASKS_MIN_NODE_SELF_BYTES})")

    # 1. Fixed 534-byte ATaskTemplFixedData base
    base_mv = mv[pos : pos + TASKS_FIXED_BASE_BYTES]
    m_id_raw = struct.unpack_from("<I", base_mv, 0x00)[0]
    has_sign_u8 = int(base_mv[0x40])
    ul_timetable = struct.unpack_from("<I", base_mv, 0x4E)[0]
    ul_prem_items = struct.unpack_from("<I", base_mv, 0xCA)[0]
    ul_given_items = struct.unpack_from("<I", base_mv, 0xD3)[0]
    b_teamwork_u8 = int(base_mv[0x176])
    ul_team_mems = struct.unpack_from("<I", base_mv, 0x191)[0]
    ul_monsters_wanted = struct.unpack_from("<I", base_mv, 0x1A2)[0]
    ul_items_wanted = struct.unpack_from("<I", base_mv, 0x1AA)[0]

    fixed_base_desc = {
        "rel_offset": 0,
        "byte_length": TASKS_FIXED_BASE_BYTES,
        "sha256": _digest(base_mv),
    }
    pos += TASKS_FIXED_BASE_BYTES

    # 2. Conditional 60-byte sign block (byte[+0x40] != 0)
    sign_rel = pos - node_start
    sign_len = TASKS_SIGN_BLOCK_BYTES if has_sign_u8 != 0 else 0
    if pos + sign_len > limit:
        raise TasksFormatError(f"truncated conditional sign block at offset {pos}")
    sign_desc = {
        "present": has_sign_u8 != 0,
        "rel_offset": sign_rel,
        "byte_length": sign_len,
        "sha256": _digest(mv[pos : pos + sign_len]),
    }
    pos += sign_len

    # 3..8. Counted arrays (team_mems serialized iff b_teamwork_u8 != 0)
    array_specs = (
        ("timetable_48b", ul_timetable, 48, True),
        ("prem_items_13b", ul_prem_items, 13, True),
        ("given_items_13b", ul_given_items, 13, True),
        ("team_mems_32b", ul_team_mems, 32, b_teamwork_u8 != 0),
        ("monsters_wanted_22b", ul_monsters_wanted, 22, True),
        ("items_wanted_13b", ul_items_wanted, 13, True),
    )
    arrays_desc: dict[str, Any] = {}
    for arr_name, count_val, entry_sz, is_serialized in array_specs:
        rel_off = pos - node_start
        if is_serialized:
            if count_val > MAX_ARRAY_COUNT or pos + count_val * entry_sz > limit:
                raise TasksFormatError(f"invalid or truncated {arr_name} count {count_val} at offset {pos}")
            b_len = count_val * entry_sz
        else:
            b_len = 0
        arrays_desc[arr_name] = {
            "stored_count": int(count_val),
            "serialized": bool(is_serialized),
            "entry_size": entry_sz,
            "rel_offset": rel_off,
            "byte_length": b_len,
            "sha256": _digest(mv[pos : pos + b_len]),
        }
        pos += b_len

    # 9..11. Six award blocks (2x AWARD_DATA, 2x AWARD_RATIO_SCALE, 2x AWARD_ITEMS_SCALE)
    tot_cands = 0
    tot_cand_items = 0
    award_s, pos, c1, i1 = _parse_award_data(mv, pos, limit, node_start)
    award_f, pos, c2, i2 = _parse_award_data(mv, pos, limit, node_start)
    awak_ratio_s, pos, c3, i3 = _parse_award_ratio_scale(mv, pos, limit, node_start)
    awak_ratio_f, pos, c4, i4 = _parse_award_ratio_scale(mv, pos, limit, node_start)
    awak_items_s, pos, c5, i5 = _parse_award_items_scale(mv, pos, limit, node_start)
    awak_items_f, pos, c6, i6 = _parse_award_items_scale(mv, pos, limit, node_start)
    tot_cands += c1 + c2 + c3 + c4 + c5 + c6
    tot_cand_items += i1 + i2 + i3 + i4 + i5 + i6

    awards_desc = {
        "award_s": award_s,
        "award_f": award_f,
        "awak_ratio_s": awak_ratio_s,
        "awak_ratio_f": awak_ratio_f,
        "awak_items_s": awak_items_s,
        "awak_items_f": awak_items_f,
    }

    # 12. Four length-prefixed XOR-masked UTF-16LE strings (raw bytes preserved, never unmasked)
    masked_strings: list[dict[str, Any]] = []
    for slot in range(4):
        s_start = pos
        if pos + 4 > limit:
            raise TasksFormatError(f"truncated masked string header slot {slot} at offset {pos}")
        char_len = struct.unpack_from("<I", mv, pos)[0]
        pos += 4
        if char_len > MAX_TEXT_CHARS or pos + char_len * 2 > limit:
            raise TasksFormatError(f"invalid or truncated masked string length {char_len} at slot {slot} offset {s_start}")
        payload_mv = mv[pos : pos + char_len * 2]
        pos += char_len * 2
        masked_strings.append(
            {
                "slot": slot,
                "char_len": int(char_len),
                "rel_offset": s_start - node_start,
                "byte_length": 4 + int(char_len) * 2,
                "payload_sha256": _digest(payload_mv),
                "encoding": "UNKNOWN_XOR_MASKED_UTF16LE",
            }
        )

    # 13. Five talk_proc dialogue blocks
    talk_procs: list[dict[str, Any]] = []
    node_talk_windows = 0
    node_talk_options = 0
    for slot in range(5):
        tp_start = pos
        if pos + TASKS_TALK_PROC_HEADER_BYTES > limit:
            raise TasksFormatError(f"truncated talk_proc header slot {slot} at offset {pos}")
        id_talk_raw = struct.unpack_from("<I", mv, pos)[0]
        num_win = struct.unpack_from("<I", mv, pos + 132)[0]
        pos += TASKS_TALK_PROC_HEADER_BYTES
        if num_win > MAX_ARRAY_COUNT or pos + num_win * 16 > limit:
            raise TasksFormatError(f"invalid or excessive talk_proc num_win {num_win} at slot {slot} offset {tp_start}")

        win_shapes: list[list[int]] = []
        tp_opts = 0
        for _ in range(num_win):
            if pos + 12 > limit:
                raise TasksFormatError(f"truncated talk_proc window header at offset {pos}")
            text_len = struct.unpack_from("<I", mv, pos + 8)[0]
            pos += 12
            if text_len > MAX_TEXT_CHARS or pos + text_len * 2 + 4 > limit:
                raise TasksFormatError(f"invalid or truncated talk_proc window text_len {text_len} at offset {pos}")
            pos += text_len * 2
            num_opt = struct.unpack_from("<I", mv, pos)[0]
            pos += 4
            if num_opt > MAX_ARRAY_COUNT or pos + num_opt * TASKS_TALK_OPTION_BYTES > limit:
                raise TasksFormatError(f"invalid or truncated talk_proc num_opt {num_opt} at offset {pos}")
            pos += num_opt * TASKS_TALK_OPTION_BYTES
            win_shapes.append([int(text_len), int(num_opt)])
            tp_opts += int(num_opt)

        node_talk_windows += int(num_win)
        node_talk_options += tp_opts
        talk_procs.append(
            {
                "slot": slot,
                "id_talk_raw_u32": int(id_talk_raw),
                "num_win": int(num_win),
                "total_options": tp_opts,
                "window_shapes": win_shapes,
                "rel_offset": tp_start - node_start,
                "byte_length": pos - tp_start,
                "sha256": _digest(mv[tp_start:pos]),
                "encoding": "UNKNOWN",
            }
        )

    # 14. 4-byte sub_count footer ending this node's contiguous self-segment
    if pos + 4 > limit:
        raise TasksFormatError(f"truncated ATaskTempl sub_count footer at offset {pos}")
    sub_count = struct.unpack_from("<I", mv, pos)[0]
    sub_rel = pos - node_start
    pos += 4
    if sub_count > MAX_ARRAY_COUNT:
        raise TasksFormatError(f"invalid or excessive sub_count {sub_count} at offset {node_start + sub_rel}")
    if sub_count > 0 and depth + 1 > MAX_TASK_DEPTH:
        raise TasksFormatError(f"non-zero sub_count {sub_count} at depth {depth} exceeds MAX_TASK_DEPTH ({MAX_TASK_DEPTH})")

    fields = {
        "m_ID_raw_u32": int(m_id_raw),
        "has_sign_raw_u8": has_sign_u8,
        "b_teamwork_raw_u8": b_teamwork_u8,
        "counts": {
            "ulTimetable": int(ul_timetable),
            "ulPremItems": int(ul_prem_items),
            "ulGivenItems": int(ul_given_items),
            "ulTeamMems": int(ul_team_mems),
            "ulMonstersWanted": int(ul_monsters_wanted),
            "ulItemsWanted": int(ul_items_wanted),
            "sub_count": int(sub_count),
        },
        "fixed_base": fixed_base_desc,
        "sign_block": sign_desc,
        "arrays": arrays_desc,
        "awards": awards_desc,
        "masked_strings": masked_strings,
        "talk_procs": talk_procs,
        "sub_count_footer": {
            "rel_offset": sub_rel,
            "byte_length": 4,
            "sub_count": int(sub_count),
        },
    }
    stats = {
        "has_sign": 1 if has_sign_u8 != 0 else 0,
        "has_teamwork": 1 if b_teamwork_u8 != 0 else 0,
        "timetable_entries": int(ul_timetable),
        "prem_items": int(ul_prem_items),
        "given_items": int(ul_given_items),
        "team_mems_serialized": int(ul_team_mems) if b_teamwork_u8 != 0 else 0,
        "monsters_wanted": int(ul_monsters_wanted),
        "items_wanted": int(ul_items_wanted),
        "award_candidates": tot_cands,
        "award_candidate_items": tot_cand_items,
        "talk_windows": node_talk_windows,
        "talk_options": node_talk_options,
    }
    return pos, int(sub_count), fields, stats


def decode_task_node_fields(raw: bytes, *, depth: int = 0) -> dict[str, Any]:
    """Decode and strictly verify an exact single-node byte buffer [0, len(raw))."""
    mv = memoryview(raw)
    end_pos, _, fields, _ = parse_task_node_self(mv, 0, len(raw), depth=depth)
    if end_pos != len(raw):
        raise TasksFormatError(f"trailing bytes inside single task node buffer ({end_pos} != {len(raw)})")
    return fields


def _verify_award_data_desc(desc: Any, expected_rel: int) -> int:
    if not isinstance(desc, dict):
        raise TasksFormatError("award descriptor must be an object")
    rel = _req_int(desc, "rel_offset", expected_rel, expected_rel)
    ul_cand = _req_int(desc, "ulCandItems", 0, MAX_ARRAY_COUNT)
    tot_items = _req_int(desc, "total_cand_items", 0, MAX_ARRAY_COUNT * 16)
    cands = desc.get("cand_entries")
    if not isinstance(cands, list) or len(cands) != ul_cand:
        raise TasksFormatError("award cand_entries length disagrees with ulCandItems")
    calc_bytes = TASKS_AWARD_BASE_BYTES
    calc_items = 0
    for ce in cands:
        if not isinstance(ce, dict):
            raise TasksFormatError("award cand_entry must be an object")
        _req_int(ce, "flag_raw_u8", 0, 255)
        ic = _req_int(ce, "item_count", 0, MAX_ARRAY_COUNT)
        calc_bytes += 5 + ic * 13
        calc_items += ic
    if calc_items != tot_items:
        raise TasksFormatError("award total_cand_items disagrees with cand_entries sum")
    b_len = _req_int(desc, "byte_length", calc_bytes, calc_bytes)
    _req_sha256(desc, "sha256")
    return rel + b_len


def _verify_award_scale_desc(desc: Any, expected_rel: int, *, has_item_id: bool) -> int:
    if not isinstance(desc, dict):
        raise TasksFormatError("award scale descriptor must be an object")
    rel = _req_int(desc, "rel_offset", expected_rel, expected_rel)
    ul_scales = _req_int(desc, "ulScales", 0, MAX_ARRAY_COUNT)
    if has_item_id:
        _req_int(desc, "ulItemId_raw_u32", 0, 0xFFFFFFFF)
        cur = rel + 28
    else:
        if "ulItemId_raw_u32" in desc:
            raise TasksFormatError("AWARD_RATIO_SCALE cannot carry ulItemId_raw_u32")
        cur = rel + 24
    scales = desc.get("scales")
    if not isinstance(scales, list) or len(scales) != ul_scales:
        raise TasksFormatError("award scales list disagrees with ulScales")
    for sc in scales:
        cur = _verify_award_data_desc(sc, cur)
    b_len = _req_int(desc, "byte_length", cur - rel, cur - rel)
    _req_sha256(desc, "sha256")
    return rel + b_len


def verify_task_node_fields_consistency(structural_type: str, known: dict[str, Any]) -> None:
    """Validate internal arithmetic, offsets, conditional sizes, encodings, and hashes of a task node IR."""
    if structural_type not in {"TASK_ROOT", "TASK_SUBNODE"}:
        raise TasksFormatError(f"invalid tasks structural_type {structural_type}")
    fields = known.get("fields")
    if not isinstance(fields, dict):
        raise TasksFormatError("task node known.fields must be an object")

    U32_MAX = 0xFFFFFFFF
    _req_int(fields, "m_ID_raw_u32", 0, U32_MAX)
    has_sign_u8 = _req_int(fields, "has_sign_raw_u8", 0, 255)
    b_team_u8 = _req_int(fields, "b_teamwork_raw_u8", 0, 255)

    counts = fields.get("counts")
    if not isinstance(counts, dict):
        raise TasksFormatError("task node fields.counts must be an object")
    ul_tt = _req_int(counts, "ulTimetable", 0, MAX_ARRAY_COUNT)
    ul_pi = _req_int(counts, "ulPremItems", 0, MAX_ARRAY_COUNT)
    ul_gi = _req_int(counts, "ulGivenItems", 0, MAX_ARRAY_COUNT)
    ul_tm = _req_int(counts, "ulTeamMems", 0, MAX_ARRAY_COUNT if b_team_u8 != 0 else U32_MAX)
    ul_mw = _req_int(counts, "ulMonstersWanted", 0, MAX_ARRAY_COUNT)
    ul_iw = _req_int(counts, "ulItemsWanted", 0, MAX_ARRAY_COUNT)
    sub_cnt = _req_int(counts, "sub_count", 0, MAX_ARRAY_COUNT)

    fb = fields.get("fixed_base")
    if not isinstance(fb, dict):
        raise TasksFormatError("missing fixed_base descriptor")
    _req_int(fb, "rel_offset", 0, 0)
    _req_int(fb, "byte_length", TASKS_FIXED_BASE_BYTES, TASKS_FIXED_BASE_BYTES)
    _req_sha256(fb, "sha256")
    cursor = TASKS_FIXED_BASE_BYTES

    sb = fields.get("sign_block")
    if not isinstance(sb, dict) or sb.get("present") is not (has_sign_u8 != 0):
        raise TasksFormatError("inconsistent sign_block presence")
    exp_sign_len = TASKS_SIGN_BLOCK_BYTES if has_sign_u8 != 0 else 0
    _req_int(sb, "rel_offset", cursor, cursor)
    _req_int(sb, "byte_length", exp_sign_len, exp_sign_len)
    _req_sha256(sb, "sha256")
    cursor += exp_sign_len

    arrays = fields.get("arrays")
    if not isinstance(arrays, dict):
        raise TasksFormatError("missing arrays descriptor")
    expected_arrays = (
        ("timetable_48b", ul_tt, 48, True),
        ("prem_items_13b", ul_pi, 13, True),
        ("given_items_13b", ul_gi, 13, True),
        ("team_mems_32b", ul_tm, 32, b_team_u8 != 0),
        ("monsters_wanted_22b", ul_mw, 22, True),
        ("items_wanted_13b", ul_iw, 13, True),
    )
    for name, c_val, e_sz, ser in expected_arrays:
        ad = arrays.get(name)
        if not isinstance(ad, dict) or ad.get("serialized") is not ser:
            raise TasksFormatError(f"invalid array descriptor {name}")
        _req_int(ad, "stored_count", c_val, c_val)
        _req_int(ad, "entry_size", e_sz, e_sz)
        _req_int(ad, "rel_offset", cursor, cursor)
        exp_blen = c_val * e_sz if ser else 0
        _req_int(ad, "byte_length", exp_blen, exp_blen)
        _req_sha256(ad, "sha256")
        cursor += exp_blen

    awards = fields.get("awards")
    if not isinstance(awards, dict):
        raise TasksFormatError("missing awards descriptor")
    cursor = _verify_award_data_desc(awards.get("award_s"), cursor)
    cursor = _verify_award_data_desc(awards.get("award_f"), cursor)
    cursor = _verify_award_scale_desc(awards.get("awak_ratio_s"), cursor, has_item_id=False)
    cursor = _verify_award_scale_desc(awards.get("awak_ratio_f"), cursor, has_item_id=False)
    cursor = _verify_award_scale_desc(awards.get("awak_items_s"), cursor, has_item_id=True)
    cursor = _verify_award_scale_desc(awards.get("awak_items_f"), cursor, has_item_id=True)

    mstrings = fields.get("masked_strings")
    if not isinstance(mstrings, list) or len(mstrings) != 4:
        raise TasksFormatError("masked_strings must have 4 slots")
    for slot, ms in enumerate(mstrings):
        if not isinstance(ms, dict) or ms.get("slot") != slot or ms.get("encoding") != "UNKNOWN_XOR_MASKED_UTF16LE":
            raise TasksFormatError(f"invalid masked_strings entry at slot {slot}")
        clen = _req_int(ms, "char_len", 0, MAX_TEXT_CHARS)
        _req_int(ms, "rel_offset", cursor, cursor)
        exp_blen = 4 + clen * 2
        _req_int(ms, "byte_length", exp_blen, exp_blen)
        _req_sha256(ms, "payload_sha256")
        cursor += exp_blen

    tprocs = fields.get("talk_procs")
    if not isinstance(tprocs, list) or len(tprocs) != 5:
        raise TasksFormatError("talk_procs must have 5 slots")
    for slot, tp in enumerate(tprocs):
        if not isinstance(tp, dict) or tp.get("slot") != slot or tp.get("encoding") != "UNKNOWN":
            raise TasksFormatError(f"invalid talk_procs entry at slot {slot}")
        _req_int(tp, "id_talk_raw_u32", 0, U32_MAX)
        n_win = _req_int(tp, "num_win", 0, MAX_ARRAY_COUNT)
        tot_opt = _req_int(tp, "total_options", 0, MAX_ARRAY_COUNT * 16)
        wshapes = tp.get("window_shapes")
        if not isinstance(wshapes, list) or len(wshapes) != n_win:
            raise TasksFormatError(f"talk_proc window_shapes length mismatch at slot {slot}")
        calc_tp = TASKS_TALK_PROC_HEADER_BYTES
        calc_opt = 0
        for ws in wshapes:
            if not isinstance(ws, list) or len(ws) != 2:
                raise TasksFormatError("invalid talk_proc window_shape pair")
            tlen, nopt = ws[0], ws[1]
            if isinstance(tlen, bool) or not isinstance(tlen, int) or not 0 <= tlen <= MAX_TEXT_CHARS:
                raise TasksFormatError("invalid talk_proc window text_len")
            if isinstance(nopt, bool) or not isinstance(nopt, int) or not 0 <= nopt <= MAX_ARRAY_COUNT:
                raise TasksFormatError("invalid talk_proc window num_opt")
            calc_tp += 16 + tlen * 2 + nopt * TASKS_TALK_OPTION_BYTES
            calc_opt += nopt
        if calc_opt != tot_opt:
            raise TasksFormatError(f"talk_proc total_options mismatch at slot {slot}")
        _req_int(tp, "rel_offset", cursor, cursor)
        _req_int(tp, "byte_length", calc_tp, calc_tp)
        _req_sha256(tp, "sha256")
        cursor += calc_tp

    scf = fields.get("sub_count_footer")
    if not isinstance(scf, dict):
        raise TasksFormatError("missing sub_count_footer")
    _req_int(scf, "rel_offset", cursor, cursor)
    _req_int(scf, "byte_length", 4, 4)
    _req_int(scf, "sub_count", sub_cnt, sub_cnt)
    cursor += 4

    src_off = _req_int(known, "source_offset", TASKS_HEADER_PREFIX_BYTES, 0x7FFFFFFF)
    src_sz = _req_int(known, "source_size", TASKS_MIN_NODE_SELF_BYTES, 0x7FFFFFFF)
    end_off = _req_int(known, "end_offset", src_off + TASKS_MIN_NODE_SELF_BYTES, 0x7FFFFFFF)
    if cursor != src_sz or end_off != src_off + src_sz:
        raise TasksFormatError(f"task node byte size mismatch ({cursor} vs {src_sz})")


def synthesize_node_bytes_from_ir_and_store(known: dict[str, Any], assoc_bytes: bytes) -> bytes:
    """Re-verify associated segment bytes against every converted IR field and synthesize output bytes."""
    structural_type = known.get("structural_type", "")
    verify_task_node_fields_consistency(structural_type, known)
    hier = known.get("hierarchy")
    if not isinstance(hier, dict):
        raise TasksFormatError("missing hierarchy metadata")
    depth = _req_int(hier, "depth", 0, MAX_TASK_DEPTH)
    if len(assoc_bytes) != known["source_size"] or _digest(assoc_bytes) != known.get("segment_sha256"):
        raise TasksFormatError("associated segment bytes size or SHA-256 disagrees with converted IR")

    reparsed = decode_task_node_fields(assoc_bytes, depth=depth)
    if reparsed != known["fields"]:
        raise TasksFormatError("converted IR fields disagree with re-parsed associated binary structure")

    # Apply IR scalar control fields explicitly onto a fresh bytearray buffer to guarantee zero blind copy
    fields = known["fields"]
    counts = fields["counts"]
    buf = bytearray(assoc_bytes)
    struct.pack_into("<I", buf, 0x00, fields["m_ID_raw_u32"])
    buf[0x40] = fields["has_sign_raw_u8"]
    struct.pack_into("<I", buf, 0x4E, counts["ulTimetable"])
    struct.pack_into("<I", buf, 0xCA, counts["ulPremItems"])
    struct.pack_into("<I", buf, 0xD3, counts["ulGivenItems"])
    buf[0x176] = fields["b_teamwork_raw_u8"]
    struct.pack_into("<I", buf, 0x191, counts["ulTeamMems"])
    struct.pack_into("<I", buf, 0x1A2, counts["ulMonstersWanted"])
    struct.pack_into("<I", buf, 0x1AA, counts["ulItemsWanted"])
    struct.pack_into("<I", buf, fields["sub_count_footer"]["rel_offset"], counts["sub_count"])
    rebuilt = bytes(buf)
    if rebuilt != assoc_bytes:
        raise TasksFormatError("synthesized control fields disagree with associated segment bytes")
    return rebuilt


def validate_tasks_schema(document: dict[str, Any], schema_path: Path | None = None) -> None:
    if schema_path is None:
        schema_path = Path(__file__).resolve().parents[1] / "schemas" / "tasks-catalog-0.1.json"
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    if schema.get("type") != "object" or not isinstance(document, dict):
        raise TasksFormatError("document must be a JSON object")

    is_extraction = all(k in document for k in ("source_scope", "format", "category", "classification", "records"))
    is_converted = all(
        k in document
        for k in ("contract_version", "schema_version", "ir_type", "records", "provenance", "classification", "limitations", "result_hash")
    )
    if is_extraction == is_converted:
        raise TasksFormatError("document must match exactly one tasks-catalog-0.1 envelope variant")

    if is_extraction:
        if document["source_scope"] not in {"synthetic", "investigative_ir"} or document["format"] != "json-ir" or document["category"] != "tasks_catalog":
            raise TasksFormatError("invalid tasks extraction envelope header")
    else:
        if document["contract_version"] != "0.1" or document["schema_version"] != "0.1" or document["ir_type"] != "tasks_catalog":
            raise TasksFormatError("invalid tasks converted envelope header")
        if document["classification"] not in {"PARTIAL", "UNVERIFIED", "BLOCKED"} or not isinstance(document["result_hash"], str) or not _SHA256_RE.fullmatch(document["result_hash"]):
            raise TasksFormatError("invalid tasks converted classification or result_hash")
        if not document["records"]:
            raise TasksFormatError("converted IR requires at least one record")

    records = document["records"]
    if not isinstance(records, list):
        raise TasksFormatError("records must be a list")
    id_pat = re.compile(r"^tasks:(TASK_ROOT|TASK_SUBNODE):[0-9]{6}$")
    for rec in records:
        if not isinstance(rec, dict) or not all(k in rec for k in ("original_id", "index", "known", "unknown")):
            raise TasksFormatError("record missing required keys")
        if not isinstance(rec["original_id"], str) or not id_pat.fullmatch(rec["original_id"]):
            raise TasksFormatError("invalid tasks original_id")
        if isinstance(rec["index"], bool) or not isinstance(rec["index"], int) or rec["index"] < 1:
            raise TasksFormatError("invalid record index")
        kn = rec["known"]
        if not isinstance(kn, dict) or kn.get("layout_version") != TASKS_VERSION:
            raise TasksFormatError("invalid record.known or layout_version")
        if kn.get("structural_type") not in {"TASK_ROOT", "TASK_SUBNODE"}:
            raise TasksFormatError("invalid structural_type")
        refs = kn.get("references")
        if not isinstance(refs, dict) or refs.get("state") != "NOT_DECODED":
            raise TasksFormatError("references.state must remain NOT_DECODED")
        if is_converted and rec.get("unknown_available") is not True:
            raise TasksFormatError("converted record requires unknown_available == True")


@dataclass(frozen=True)
class TasksSourceAuthorization:
    authorization_id: str
    path: str
    expected_sha256: str = TASKS_SOURCE_SHA256
    expected_size: int = TASKS_SOURCE_BYTES
    purpose: str = "TK-03-E08 Missions (tasks.data v55) structural extraction and conversion"
    operations: tuple[str, ...] = ("read", "integrity-check", "structural-probe", "opaque-preservation", "convert")

    def validate(self) -> None:
        if not self.authorization_id or not Path(self.path).is_absolute():
            raise ValueError("authorization id and absolute source path are required")
        if self.expected_size != TASKS_SOURCE_BYTES or self.expected_sha256.casefold() != TASKS_SOURCE_SHA256:
            raise ValueError("authorization must retain the exact tasks.data v55 source identity")
        required = {"read", "integrity-check", "structural-probe", "opaque-preservation", "convert"}
        if not required <= set(self.operations):
            raise ValueError("authorization must allow every TK-03-E08 operation")

    def read_verified(self) -> bytes:
        self.validate()
        source = _safe_regular(Path(self.path))
        descriptor = os.open(source, os.O_RDONLY | getattr(os, "O_BINARY", 0))
        try:
            before = os.fstat(descriptor)
            if not stat.S_ISREG(before.st_mode):
                raise TasksSafetyError("source is not a regular file")
            chunks: list[bytes] = []
            while True:
                chunk = os.read(descriptor, 1024 * 1024)
                if not chunk:
                    break
                chunks.append(chunk)
            data = b"".join(chunks)
            after = os.fstat(descriptor)
            if (before.st_ino, before.st_size) != (after.st_ino, after.st_size):
                raise TasksSafetyError("source changed while being read")
        finally:
            os.close(descriptor)
        _safe_regular(source)
        if len(data) != self.expected_size or _digest(data).casefold() != self.expected_sha256.casefold():
            raise TasksSafetyError("source size or SHA-256 does not match authorization")
        return data


class TasksExtractor:
    @staticmethod
    def parse_header_and_offsets(
        data: bytes | memoryview,
        *,
        header_only: bool = False,
    ) -> tuple[int, int, int, list[int], int]:
        total_size = len(data)
        if total_size < TASKS_HEADER_PREFIX_BYTES:
            raise TasksFormatError(f"truncated tasks.data header ({total_size} < 12)")
        mv = memoryview(data)
        magic, version, root_count = struct.unpack_from("<III", mv, 0)
        if magic != TASKS_MAGIC:
            raise TasksFormatError(f"invalid tasks.data magic 0x{magic:08x} (expected 0x{TASKS_MAGIC:08x})")
        if version != TASKS_VERSION:
            raise TasksFormatError(f"unsupported tasks.data version {version} (expected {TASKS_VERSION})")
        header_total = TASKS_HEADER_PREFIX_BYTES + root_count * 4
        if root_count > MAX_ARRAY_COUNT or header_total > total_size:
            raise TasksFormatError(f"invalid or excessive root_count {root_count}")
        if header_only:
            if total_size != header_total:
                raise TasksFormatError(f"header_v55.bin size {total_size} != expected {header_total}")
        elif root_count * TASKS_MIN_NODE_SELF_BYTES + header_total > total_size:
            raise TasksFormatError(f"file too short for {root_count} root ATaskTempl nodes")

        offsets: list[int] = (
            list(struct.unpack_from(f"<{root_count}I", mv, TASKS_HEADER_PREFIX_BYTES))
            if root_count > 0
            else []
        )
        prev = header_total - 1
        for idx, off in enumerate(offsets):
            if idx == 0 and off != header_total:
                raise TasksFormatError(f"first root offset {off} does not immediately follow offset table ({header_total})")
            if off <= prev and idx > 0:
                raise TasksFormatError(f"non-ascending root offset table at index {idx} ({off} <= {prev})")
            if not header_only and off + TASKS_MIN_NODE_SELF_BYTES > total_size:
                raise TasksFormatError(f"out-of-bounds root offset {off} at index {idx}")
            prev = off
        return magic, version, root_count, offsets, header_total

    @classmethod
    def segment_bytes(cls, data: bytes) -> dict[str, Any]:
        total_size = len(data)
        mv = memoryview(data)
        magic, version, root_count, offsets, header_total = cls.parse_header_and_offsets(mv)

        segments: list[dict[str, Any]] = [
            {
                "segment_type": "HEADER_AND_OFFSETS_V55",
                "deterministic_index": 0,
                "start_offset": 0,
                "size": header_total,
                "end_offset": header_total,
                "parent_index": None,
                "root_mission_index": None,
                "root_ordinal": None,
                "child_local_index": None,
                "depth": None,
                "sub_count": root_count,
                "sha256": _digest(mv[0:header_total]),
            }
        ]

        pos = header_total
        subnode_count = 0
        max_depth_zero_based = 0
        depth_hist: dict[int, int] = {}
        agg_stats = {
            "nodes_with_sign": 0,
            "nodes_with_teamwork": 0,
            "timetable_entries": 0,
            "prem_items": 0,
            "given_items": 0,
            "team_mems_serialized": 0,
            "monsters_wanted": 0,
            "items_wanted": 0,
            "award_candidates": 0,
            "award_candidate_items": 0,
            "talk_windows": 0,
            "talk_options": 0,
            "leaf_roots": 0,
            "branching_roots": 0,
        }

        def _walk_node(
            cur_pos: int,
            *,
            depth: int,
            parent_seg_idx: int | None,
            root_seg_idx_val: int | None,
            root_ord: int,
            child_local: int,
            subtree_limit: int,
        ) -> int:
            nonlocal subnode_count, max_depth_zero_based
            if depth > max_depth_zero_based:
                max_depth_zero_based = depth
            depth_hist[depth] = depth_hist.get(depth, 0) + 1

            self_end, sub_cnt, _, st = parse_task_node_self(mv, cur_pos, subtree_limit, depth=depth)
            if cur_pos + (self_end - cur_pos) + sub_cnt * TASKS_MIN_NODE_SELF_BYTES > subtree_limit:
                raise TasksFormatError(f"truncated child subtrees for node at offset {cur_pos} (sub_count={sub_cnt})")

            seg_idx = len(segments)
            is_root = depth == 0
            actual_root_seg = seg_idx if is_root else int(root_seg_idx_val)  # type: ignore[arg-type]
            seg_type = "TASK_ROOT" if is_root else "TASK_SUBNODE"
            if not is_root:
                subnode_count += 1
            elif sub_cnt == 0:
                agg_stats["leaf_roots"] += 1
            else:
                agg_stats["branching_roots"] += 1

            agg_stats["nodes_with_sign"] += st["has_sign"]
            agg_stats["nodes_with_teamwork"] += st["has_teamwork"]
            agg_stats["timetable_entries"] += st["timetable_entries"]
            agg_stats["prem_items"] += st["prem_items"]
            agg_stats["given_items"] += st["given_items"]
            agg_stats["team_mems_serialized"] += st["team_mems_serialized"]
            agg_stats["monsters_wanted"] += st["monsters_wanted"]
            agg_stats["items_wanted"] += st["items_wanted"]
            agg_stats["award_candidates"] += st["award_candidates"]
            agg_stats["award_candidate_items"] += st["award_candidate_items"]
            agg_stats["talk_windows"] += st["talk_windows"]
            agg_stats["talk_options"] += st["talk_options"]

            segments.append(
                {
                    "segment_type": seg_type,
                    "deterministic_index": seg_idx,
                    "start_offset": cur_pos,
                    "size": self_end - cur_pos,
                    "end_offset": self_end,
                    "parent_index": parent_seg_idx,
                    "root_mission_index": actual_root_seg,
                    "root_ordinal": root_ord,
                    "child_local_index": child_local,
                    "depth": depth,
                    "sub_count": sub_cnt,
                    "sha256": _digest(mv[cur_pos:self_end]),
                }
            )

            next_pos = self_end
            for ci in range(sub_cnt):
                rem_siblings_min = (sub_cnt - 1 - ci) * TASKS_MIN_NODE_SELF_BYTES
                next_pos = _walk_node(
                    next_pos,
                    depth=depth + 1,
                    parent_seg_idx=seg_idx,
                    root_seg_idx_val=actual_root_seg,
                    root_ord=root_ord,
                    child_local=ci,
                    subtree_limit=subtree_limit - rem_siblings_min,
                )
            return next_pos

        for r_ord in range(root_count):
            expected_off = offsets[r_ord]
            if pos != expected_off:
                raise TasksFormatError(f"root offset mismatch at root ordinal {r_ord}: cursor={pos} != table_offset={expected_off}")
            next_root_limit = offsets[r_ord + 1] if (r_ord + 1) < root_count else total_size
            pos = _walk_node(
                pos,
                depth=0,
                parent_seg_idx=None,
                root_seg_idx_val=None,
                root_ord=r_ord,
                child_local=r_ord,
                subtree_limit=next_root_limit,
            )
            if (r_ord + 1) < root_count and pos != next_root_limit:
                raise TasksFormatError(
                    f"root mission {r_ord} ended at {pos}, disagreeing with next root offset {next_root_limit}"
                )

        residual = total_size - pos
        if residual != 0:
            raise TasksFormatError(f"residual trailing bytes after last root mission: {residual}")

        total_nodes = root_count + subnode_count
        summary = {
            "header": {
                "magic_u32": magic,
                "magic_hex": f"0x{magic:08x}",
                "version": version,
                "root_count": root_count,
                "header_and_offset_table_bytes": header_total,
                "offset_mismatches": 0,
            },
            "counts_by_type": {
                "HEADER_AND_OFFSETS_V55": 1,
                "TASK_ROOT": root_count,
                "TASK_SUBNODE": subnode_count,
                "total_segments": len(segments),
                "structural_records_excluding_header": total_nodes,
                "subordinate_records_excluding_roots": subnode_count,
            },
            "hierarchy_metrics": {
                "max_depth_zero_based": max_depth_zero_based if total_nodes > 0 else None,
                "max_tree_level_one_based": (max_depth_zero_based + 1) if total_nodes > 0 else 0,
                "nodes_by_depth_zero_based": {str(k): v for k, v in sorted(depth_hist.items())},
            },
            "substructure_totals": agg_stats,
            "final_cursor": pos,
            "total_size": total_size,
            "residual_bytes": residual,
            "coverage_percent": 100.0,
        }
        manifest_canonical = json.dumps({"summary": summary, "segments": segments}, sort_keys=True, separators=(",", ":")).encode("utf-8")
        return {
            "summary": summary,
            "segments": segments,
            "structural_manifest_sha256": _digest(manifest_canonical),
        }

    def probe(self, authorization: TasksSourceAuthorization) -> dict[str, Any]:
        data = authorization.read_verified()
        seg = self.segment_bytes(data)
        return {
            "source_size": len(data),
            "source_sha256": _digest(data),
            "summary": seg["summary"],
            "structural_manifest_sha256": seg["structural_manifest_sha256"],
        }

    @classmethod
    def select_pilot_roots(cls, data: bytes, max_roots: int = 10) -> dict[str, Any]:
        """Deterministically select <= max_roots root missions and 100% of their descendant TASK_SUBNODEs."""
        if max_roots < 1:
            raise ValueError("max_roots must be >= 1")
        seg_res = cls.segment_bytes(data)
        segments = seg_res["segments"]
        mv = memoryview(data)

        by_root: dict[int, list[dict[str, Any]]] = {}
        root_indices: list[int] = []
        for s in segments[1:]:
            r = s["root_mission_index"]
            by_root.setdefault(r, []).append(s)
            if s["segment_type"] == "TASK_ROOT":
                root_indices.append(s["deterministic_index"])

        if not root_indices:
            raise TasksFormatError("source contains zero root missions for pilot selection")

        root_features: dict[int, set[str]] = {}
        for r_idx in root_indices:
            feats: set[str] = set()
            group = by_root[r_idx]
            max_d = max(s["depth"] for s in group)
            if len(group) == 1:
                feats.add("leaf_root")
            else:
                feats.add("has_subnodes")
            feats.add(f"max_depth:{max_d}")
            for s in group:
                _, _, flds, st = parse_task_node_self(mv, s["start_offset"], s["end_offset"], depth=s["depth"])
                if st["has_sign"]:
                    feats.add("has_sign_60b")
                if st["has_teamwork"]:
                    feats.add("has_teamwork_32b")
                if st["timetable_entries"] > 0:
                    feats.add("has_timetable")
                if st["prem_items"] > 0:
                    feats.add("has_prem_items")
                if st["given_items"] > 0:
                    feats.add("has_given_items")
                if st["monsters_wanted"] > 0:
                    feats.add("has_monsters_wanted")
                if st["items_wanted"] > 0:
                    feats.add("has_items_wanted")
                if st["award_candidates"] > 0:
                    feats.add("has_award_candidates")
                aw = flds["awards"]
                if aw["awak_ratio_s"]["ulScales"] > 0 or aw["awak_ratio_f"]["ulScales"] > 0:
                    feats.add("has_award_ratio_scale")
                if aw["awak_items_s"]["ulScales"] > 0 or aw["awak_items_f"]["ulScales"] > 0:
                    feats.add("has_award_items_scale")
                if st["talk_windows"] > 0:
                    feats.add("has_talk_windows")
                if st["talk_options"] > 0:
                    feats.add("has_talk_options")
            root_features[r_idx] = feats

        chosen_roots: list[int] = []
        covered: set[str] = set()
        limit = min(max_roots, len(root_indices))
        while len(chosen_roots) < limit:
            best_root = None
            best_gain = -1
            for r_idx in root_indices:
                if r_idx in chosen_roots:
                    continue
                gain = len(root_features[r_idx] - covered)
                if gain > best_gain:
                    best_gain = gain
                    best_root = r_idx
            if best_root is None:
                break
            chosen_roots.append(best_root)
            covered |= root_features[best_root]

        chosen_roots.sort()
        selected_indices: list[int] = []
        for r_idx in chosen_roots:
            selected_indices.extend(s["deterministic_index"] for s in by_root[r_idx])
        selected_indices.sort()

        return {
            "selected_root_segment_indices": chosen_roots,
            "selected_root_ordinals": [segments[r]["root_ordinal"] for r in chosen_roots],
            "selected_root_count": len(chosen_roots),
            "selected_segment_indices": selected_indices,
            "selected_total_records": len(selected_indices),
            "selected_subnode_records": len(selected_indices) - len(chosen_roots),
            "covered_features": sorted(covered),
        }

    @staticmethod
    def _validate_selected_hierarchy(segments: list[dict[str, Any]], selected: set[int]) -> None:
        if not selected:
            raise ValueError("selected_segment_indices must be non-empty")
        max_idx = len(segments) - 1
        if 0 in selected or any(isinstance(i, bool) or not isinstance(i, int) or i < 1 or i > max_idx for i in selected):
            raise ValueError("selected_segment_indices must reference structural records 1..N only")
        by_root: dict[int, set[int]] = {}
        for s in segments[1:]:
            by_root.setdefault(s["root_mission_index"], set()).add(s["deterministic_index"])
        touched_roots = {segments[i]["root_mission_index"] for i in selected}
        for r_idx in touched_roots:
            if r_idx not in selected:
                raise TasksFormatError(f"orphan descendant selected without root mission {r_idx}")
            missing = by_root[r_idx] - selected
            if missing:
                raise TasksFormatError(f"incomplete descendant tree under root mission {r_idx}")

    def extract_bytes(
        self,
        data: bytes,
        store: PrivateRecordStore,
        *,
        selected_segment_indices: list[int] | None = None,
        source_scope: str = "investigative_ir",
    ) -> dict[str, Any]:
        if source_scope not in {"synthetic", "investigative_ir"}:
            raise ValueError("invalid source_scope")
        store_root = _ensure_safe_store_dir(store.root)
        seg_res = self.segment_bytes(data)
        segments = seg_res["segments"]

        if selected_segment_indices is None:
            selected_list = list(range(1, len(segments)))
            is_full = True
        else:
            if len(selected_segment_indices) != len(set(selected_segment_indices)):
                raise ValueError("duplicate indices in selected_segment_indices")
            selected_set = set(selected_segment_indices)
            self._validate_selected_hierarchy(segments, selected_set)
            selected_list = sorted(selected_set)
            is_full = len(selected_list) == (len(segments) - 1)

        mv = memoryview(data)
        seg_dir = store_root / "segments"
        _ensure_safe_store_dir(seg_dir)

        hdr_seg = segments[0]
        hdr_size = hdr_seg["size"]
        hdr_bytes = bytes(mv[0:hdr_size])
        hdr_rel = "segments/header_v55.bin"
        _atomic_write_bytes(store_root / hdr_rel, hdr_bytes)
        header_artifact = {
            "private_reference": hdr_rel,
            "record_sha256": hdr_seg["sha256"],
            "record_size": hdr_size,
            "source_offset": 0,
            "end_offset": hdr_size,
            "root_count": hdr_seg["sub_count"],
        }

        pack_rel = "segments/records.pack"
        pack_tmp = (store_root / pack_rel).with_name(f".records.pack.{uuid.uuid4().hex}.tmp")
        records: list[dict[str, Any]] = []
        pack_offset = 0

        with pack_tmp.open("xb") as pack_stream:
            for seg_idx in selected_list:
                seg = segments[seg_idx]
                st_type = seg["segment_type"]
                st_off = seg["start_offset"]
                st_sz = seg["size"]
                st_end = seg["end_offset"]
                raw = bytes(mv[st_off:st_end])
                pack_stream.write(raw)

                opaque_ref = {
                    "pack_reference": pack_rel,
                    "pack_offset": pack_offset,
                    "record_size": st_sz,
                    "record_sha256": seg["sha256"],
                }
                pack_offset += st_sz

                fields = decode_task_node_fields(raw, depth=seg["depth"])
                hierarchy = {
                    "role": "task_root" if st_type == "TASK_ROOT" else "task_subnode",
                    "root_mission_segment_index": seg["root_mission_index"],
                    "root_ordinal": seg["root_ordinal"],
                    "parent_segment_index": seg["parent_index"],
                    "child_local_index": seg["child_local_index"],
                    "depth": seg["depth"],
                    "expected_child_count": seg["sub_count"],
                }
                records.append(
                    {
                        "original_id": f"tasks:{st_type}:{seg_idx:06d}",
                        "index": seg_idx,
                        "known": {
                            "layout_version": TASKS_VERSION,
                            "structural_type": st_type,
                            "segment_index": seg_idx,
                            "source_index": seg_idx,
                            "source_offset": st_off,
                            "source_size": st_sz,
                            "end_offset": st_end,
                            "segment_sha256": seg["sha256"],
                            "hierarchy": hierarchy,
                            "fields": fields,
                            "references": {
                                "state": "NOT_DECODED",
                                "reason": "external item, creature, NPC, skill, zone, and task links are not resolved without independent consumer proof",
                            },
                        },
                        "unknown": {
                            "opaque_record": opaque_ref,
                            "record_bytes_preserved": True,
                        },
                    }
                )
            pack_stream.flush()
            os.fsync(pack_stream.fileno())
        os.replace(pack_tmp, store_root / pack_rel)

        extraction = {
            "source_scope": source_scope,
            "format": "json-ir",
            "category": "tasks_catalog",
            "classification": "PARTIAL",
            "extractor_id": EXTRACTOR_ID,
            "extractor_version": EXTRACTOR_VERSION,
            "full_expansion": is_full,
            "source_sha256": _digest(data),
            "source_size": len(data),
            "summary": seg_res["summary"],
            "structural_manifest_sha256": seg_res["structural_manifest_sha256"],
            "header_segment": header_artifact,
            "records": records,
            "limitations": list(TASKS_LIMITATIONS),
        }
        extraction["result_hash"] = sha256(extraction)
        validate_tasks_schema(extraction)
        return extraction

    def extract(
        self,
        authorization: TasksSourceAuthorization,
        store: PrivateRecordStore,
        *,
        selected_segment_indices: list[int] | None = None,
    ) -> dict[str, Any]:
        data = authorization.read_verified()
        return self.extract_bytes(
            data,
            store,
            selected_segment_indices=selected_segment_indices,
            source_scope="investigative_ir",
        )

    @staticmethod
    def reconstruct_from_extracted(extraction: dict[str, Any], store: PrivateRecordStore) -> bytes:
        """Mechanism A: reconstruct bytes from extracted raw segments without reading original source."""
        store_root = _ensure_safe_store_dir(store.root)
        hdr = extraction.get("header_segment")
        if not isinstance(hdr, dict):
            raise TasksFormatError("missing header_segment metadata")
        hdr_path = store_root / hdr["private_reference"]
        if not hdr_path.is_file():
            raise TasksFormatError("missing private header binary")
        hdr_bytes = hdr_path.read_bytes()
        if len(hdr_bytes) != hdr["record_size"] or _digest(hdr_bytes) != hdr["record_sha256"]:
            raise TasksFormatError("corrupted private header binary")

        records = extraction.get("records")
        if not isinstance(records, list):
            raise TasksFormatError("missing extracted records")

        pack_cache: dict[str, memoryview] = {}
        chunks: list[bytes] = []
        is_full = bool(extraction.get("full_expansion"))
        if is_full:
            chunks.append(hdr_bytes)
            expected_cursor = len(hdr_bytes)
        else:
            expected_cursor = -1

        for rec in records:
            kn = rec["known"]
            opaque = rec["unknown"]["opaque_record"]
            pack_rel = opaque["pack_reference"]
            if pack_rel not in pack_cache:
                pp = store_root / pack_rel
                if not pp.is_file():
                    raise TasksFormatError(f"missing private segment pack {pack_rel}")
                pack_cache[pack_rel] = memoryview(pp.read_bytes())
            pbuf = pack_cache[pack_rel]
            poff = opaque["pack_offset"]
            psz = opaque["record_size"]
            if poff < 0 or psz <= 0 or poff + psz > len(pbuf):
                raise TasksFormatError("out-of-bounds pack slice in extracted record")
            piece = bytes(pbuf[poff : poff + psz])
            piece_hash = _digest(piece)
            if piece_hash != opaque["record_sha256"] or piece_hash != kn["segment_sha256"]:
                raise TasksFormatError("corrupted segment bytes detected during Reconstruction A")
            if is_full:
                if kn["source_offset"] != expected_cursor or kn["source_size"] != psz:
                    raise TasksFormatError("gap or overlap detected during full Reconstruction A")
                expected_cursor += psz
            chunks.append(piece)

        rebuilt = b"".join(chunks)
        if is_full and (len(rebuilt) != extraction["source_size"] or _digest(rebuilt) != extraction["source_sha256"]):
            raise TasksFormatError("full Reconstruction A size or SHA-256 mismatch")
        return rebuilt

    @staticmethod
    def conversion_source(extraction: dict[str, Any]) -> dict[str, Any]:
        return {key: extraction[key] for key in ("source_scope", "format", "category", "classification", "limitations", "records")}
