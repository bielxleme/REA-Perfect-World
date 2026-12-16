"""Evidence-bound, read-only structural extraction for PW 1.2.6 ``aipolicy.data``.

Implements the exact binary serialization recovered statically from ``gs``
(``policy.cpp``: ``CPolicyDataManager::Load``, ``CPolicyData::Load``,
``CTriggerData::Load``, and ``CTriggerData::ReadConditonTree``).  Preserves all
policies, triggers, recursive condition trees, operations, targets, raw IEEE-754
float32 bits, raw flag bytes, raw string/talk buffers (``encoding = UNKNOWN``),
and struct padding without semantic invention or external reference resolution.
"""
from __future__ import annotations

import hashlib
import json
import math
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

EXTRACTOR_ID = "tk03.aipolicy-selective"
EXTRACTOR_VERSION = "0.1.0"
AIPOLICY_SOURCE_BYTES = 231_898
AIPOLICY_SOURCE_SHA256 = "e4a0d4eabf6a9b02dfae1567978d37562d62ebc2055a5f36047989d7b487d3d6"
AIPOLICY_HEADER_BYTES = 8
AIPOLICY_POLICY_HEADER_BYTES = 12
AIPOLICY_TRIGGER_FIXED_PREFIX_BYTES = 139
AIPOLICY_FILE_VERSION = 0
AIPOLICY_HISTORICAL_POLICY_COUNT = 293
MAX_CONDITION_TREE_DEPTH = 256

CONDITION_TYPES: dict[int, tuple[str, int]] = {
    0: ("c_time_come", 4),
    1: ("c_hp_less", 4),
    2: ("c_start_attack", 0),
    3: ("c_random", 4),
    4: ("c_kill_player", 0),
    5: ("c_not", 0),
    6: ("c_or", 0),
    7: ("c_and", 0),
    8: ("c_died", 0),
}

OPERATION_TYPES: dict[int, str] = {
    0: "o_attact",
    1: "o_use_skill",
    2: "o_talk",
    3: "o_reset_hate_list",
    4: "o_run_trigger",
    5: "o_stop_trigger",
    6: "o_active_trigger",
    7: "o_create_timer",
    8: "o_kill_timer",
    9: "o_flee",
    10: "o_set_hate_to_first",
    11: "o_set_hate_to_last",
    12: "o_set_hate_fifty_percent",
    13: "o_skip_operation",
    14: "o_active_controller",
}

TARGET_TYPES: dict[int, str] = {
    0: "t_hate_first",
    1: "t_hate_second",
    2: "t_hate_others",
    3: "t_most_hp",
    4: "t_most_mp",
    5: "t_least_hp",
    6: "t_occupation_list",
    7: "t_self",
}

AIPOLICY_LIMITATIONS = [
    "external references (policy uID <-> MONSTER_ESSENCE, uSkill, O_ACTIVE_CONTROLLER.uID <-> npcgen controllers) remain NOT_DECODED",
    "trigger szName[128] and O_TALK_TEXT buffers retain encoding = UNKNOWN with raw bytes preserved",
    "timer periods, counters, probabilities, HP thresholds, and attack/occupation flags remain raw stored values without runtime AI claim",
    "binary reconstruction from segments or converted IR does not claim functional game AI implementation",
]


class AipolicyFormatError(RuntimeError):
    """The source or an asserted AI policy structure violates the proven layout."""


class AipolicySafetyError(AipolicyFormatError):
    """The allow-listed source or private store failed a safety or hash check."""


def _digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _safe_regular(path: Path) -> Path:
    candidate = path.absolute()
    for component in (candidate.parent, *candidate.parents):
        if _is_reparse(component):
            raise AipolicySafetyError("source path contains a link or reparse point")
    if _is_reparse(candidate) or not candidate.is_file():
        raise AipolicySafetyError("source must be a regular non-link file")
    return candidate


def _ensure_safe_store_dir(root: Path) -> Path:
    resolved = Path(root).absolute()
    resolved.mkdir(parents=True, exist_ok=True)
    for item in (resolved, *resolved.parents):
        if item.exists() and _is_reparse(item):
            raise AipolicySafetyError("private destination contains a link or reparse point")
    return resolved


def _atomic_write_bytes(destination: Path, payload: bytes) -> None:
    _ensure_safe_store_dir(destination.parent)
    temporary = destination.with_name(f".{destination.name}.{uuid.uuid4().hex}.tmp")
    with temporary.open("xb") as stream:
        stream.write(payload)
        stream.flush()
        os.fsync(stream.fileno())
    os.replace(temporary, destination)


def _decode_f32(raw: bytes, offset: int = 0) -> dict[str, Any]:
    bits = struct.unpack_from("<I", raw, offset)[0]
    val = struct.unpack_from("<f", raw, offset)[0]
    if math.isnan(val):
        return {"bits_u32": bits, "finite_value": None, "ieee754_class": "nan"}
    if math.isinf(val):
        return {"bits_u32": bits, "finite_value": None, "ieee754_class": "pos_inf" if val > 0 else "neg_inf"}
    return {
        "bits_u32": bits,
        "finite_value": val,
        "ieee754_class": "neg_zero" if bits == 0x80000000 else "finite",
    }


def _pack_f32(desc: Any) -> bytes:
    if not isinstance(desc, dict) or isinstance(desc.get("bits_u32"), bool) or not isinstance(desc.get("bits_u32"), int):
        raise AipolicyFormatError("float32 descriptor requires integer bits_u32")
    bits = desc["bits_u32"]
    if not 0 <= bits <= 0xFFFFFFFF:
        raise AipolicyFormatError("float32 bits_u32 out of uint32 range")
    packed = struct.pack("<I", bits)
    val = struct.unpack("<f", packed)[0]
    fval = desc.get("finite_value")
    cls = desc.get("ieee754_class")
    if math.isnan(val):
        if fval is not None or cls != "nan":
            raise AipolicyFormatError("inconsistent NaN float32 descriptor")
    elif math.isinf(val):
        if fval is not None or cls != ("pos_inf" if val > 0 else "neg_inf"):
            raise AipolicyFormatError("inconsistent Inf float32 descriptor")
    else:
        if cls != ("neg_zero" if bits == 0x80000000 else "finite") or isinstance(fval, bool) or not isinstance(fval, (int, float)) or not math.isfinite(fval):
            raise AipolicyFormatError("inconsistent finite float32 descriptor")
        if struct.unpack("<f", struct.pack("<f", float(fval)))[0] != val:
            raise AipolicyFormatError("float32 finite_value disagrees with bits_u32")
    return packed


def _req_int(mapping: dict[str, Any], key: str, lo: int, hi: int) -> int:
    val = mapping.get(key)
    if isinstance(val, bool) or not isinstance(val, int) or not lo <= val <= hi:
        raise AipolicyFormatError(f"invalid integer field {key}")
    return val


def parse_condition_tree(mv: memoryview, pos: int, limit: int, depth: int = 0) -> tuple[dict[str, Any], int, int]:
    """Parse recursive CTriggerData::_s_tree_item binary tree, returning (tree_dict, new_pos, node_count)."""
    if depth > MAX_CONDITION_TREE_DEPTH:
        raise AipolicyFormatError("condition tree exceeds maximum recursion depth")
    if pos + 8 > limit:
        raise AipolicyFormatError(f"truncated condition node header at offset {pos}")
    i_type, param_size = struct.unpack_from("<ii", mv, pos)
    pos += 8
    if i_type not in CONDITION_TYPES:
        raise AipolicyFormatError(f"unsupported condition iType {i_type}")
    if param_size < 0 or pos + param_size + 4 > limit:
        raise AipolicyFormatError(f"invalid or truncated condition param_size {param_size}")
    cond_name, expected_param_sz = CONDITION_TYPES[i_type]
    if param_size != expected_param_sz:
        raise AipolicyFormatError(f"condition {cond_name} requires param_size={expected_param_sz}, found {param_size}")
    param_bytes = bytes(mv[pos : pos + param_size])
    pos += param_size

    decoded_param: dict[str, Any] = {}
    if i_type == 0:
        decoded_param = {"uID_raw_u32": struct.unpack("<I", param_bytes)[0]}
    elif i_type == 1:
        decoded_param = {"fPercent": _decode_f32(param_bytes, 0)}
    elif i_type == 3:
        decoded_param = {"fProbability": _decode_f32(param_bytes, 0)}

    branches: list[dict[str, Any]] = []
    seen_branch_tags: set[int] = set()
    total_nodes = 1
    closing_tag: int | None = None

    while True:
        if pos + 4 > limit:
            raise AipolicyFormatError("truncated condition tree subnode tag")
        tag = struct.unpack_from("<i", mv, pos)[0]
        pos += 4
        if tag == 3:
            if branches:
                raise AipolicyFormatError("leaf tag 3 encountered after child branches")
            closing_tag = 3
            break
        if tag == 4:
            closing_tag = 4
            break
        if tag in (1, 2):
            if tag in seen_branch_tags:
                raise AipolicyFormatError(f"duplicate child branch tag {tag} in condition node")
            seen_branch_tags.add(tag)
            child_node, pos, child_cnt = parse_condition_tree(mv, pos, limit, depth + 1)
            total_nodes += child_cnt
            branches.append({"branch_tag": tag, "side": "left" if tag == 1 else "right", "node": child_node})
        else:
            raise AipolicyFormatError(f"invalid condition tree tag {tag}")

    node = {
        "iType": i_type,
        "condition_name": cond_name,
        "iParamSize": param_size,
        "param_raw_hex": param_bytes.hex(),
        "decoded_param": decoded_param,
        "branches": branches,
        "closing_tag": closing_tag,
    }
    return node, pos, total_nodes


def pack_condition_tree(node: Any, depth: int = 0) -> bytes:
    if depth > MAX_CONDITION_TREE_DEPTH or not isinstance(node, dict):
        raise AipolicyFormatError("invalid or overly deep condition tree object")
    i_type = _req_int(node, "iType", 0, 8)
    cond_name, expected_param_sz = CONDITION_TYPES[i_type]
    if node.get("condition_name") != cond_name:
        raise AipolicyFormatError("condition_name disagrees with iType")
    param_size = _req_int(node, "iParamSize", expected_param_sz, expected_param_sz)
    hex_str = node.get("param_raw_hex")
    if not isinstance(hex_str, str) or len(hex_str) != param_size * 2:
        raise AipolicyFormatError("condition param_raw_hex length mismatch")
    try:
        raw_param = bytes.fromhex(hex_str)
    except ValueError as error:
        raise AipolicyFormatError("condition param_raw_hex is not valid hex") from error

    dec = node.get("decoded_param")
    if not isinstance(dec, dict):
        raise AipolicyFormatError("condition decoded_param must be an object")
    if i_type == 0:
        repacked_p = struct.pack("<I", _req_int(dec, "uID_raw_u32", 0, 0xFFFFFFFF))
    elif i_type == 1:
        repacked_p = _pack_f32(dec.get("fPercent"))
    elif i_type == 3:
        repacked_p = _pack_f32(dec.get("fProbability"))
    else:
        if dec:
            raise AipolicyFormatError("zero-parameter condition must have empty decoded_param")
        repacked_p = b""
    if repacked_p != raw_param:
        raise AipolicyFormatError("condition decoded_param disagrees with param_raw_hex")

    branches = node.get("branches")
    closing_tag = node.get("closing_tag")
    if not isinstance(branches, list) or len(branches) > 2:
        raise AipolicyFormatError("invalid condition branches list")
    if not branches and closing_tag not in (3, 4):
        raise AipolicyFormatError("leaf condition closing_tag must be 3 or 4")
    if branches and closing_tag != 4:
        raise AipolicyFormatError("non-leaf condition closing_tag must be 4")

    parts = [struct.pack("<ii", i_type, param_size), repacked_p]
    seen: set[int] = set()
    for br in branches:
        if not isinstance(br, dict):
            raise AipolicyFormatError("invalid condition branch entry")
        btag = _req_int(br, "branch_tag", 1, 2)
        if btag in seen or br.get("side") != ("left" if btag == 1 else "right"):
            raise AipolicyFormatError("duplicate or inconsistent condition branch tag")
        seen.add(btag)
        parts.append(struct.pack("<i", btag))
        parts.append(pack_condition_tree(br.get("node"), depth + 1))
    parts.append(struct.pack("<i", closing_tag))
    return b"".join(parts)


def decode_aipolicy_record_fields(structural_type: str, raw: bytes, *, trigger_version_ctx: int | None = None) -> dict[str, Any]:
    I32_MAX = 0x7FFFFFFF
    if structural_type == "AIPOLICY_POLICY":
        if len(raw) != AIPOLICY_POLICY_HEADER_BYTES:
            raise AipolicyFormatError("AIPOLICY_POLICY must be 12 bytes")
        u_ver, u_id, n_trig = struct.unpack("<IIi", raw)
        if u_ver != 0 or n_trig < 0 or n_trig > I32_MAX:
            raise AipolicyFormatError("invalid AIPOLICY_POLICY version or trigger count")
        return {
            "uVersion": u_ver,
            "uID_raw_u32": u_id,
            "iNumTrigger": n_trig,
        }

    if structural_type == "AIPOLICY_TRIGGER":
        if len(raw) < AIPOLICY_TRIGGER_FIXED_PREFIX_BYTES + 12 + 4:
            raise AipolicyFormatError("AIPOLICY_TRIGGER buffer too short")
        u_ver, u_id = struct.unpack_from("<II", raw, 0)
        if u_ver not in (0, 1):
            raise AipolicyFormatError(f"unsupported trigger uVersion {u_ver}")
        b_active, b_run, b_atk_valid = raw[8], raw[9], raw[10]
        sz_bytes = raw[11:139]
        nul_pos = sz_bytes.find(b"\x00")
        mv = memoryview(raw)
        cond_tree, after_tree, cond_nodes = parse_condition_tree(mv, 139, len(raw) - 4)
        if after_tree + 4 != len(raw):
            raise AipolicyFormatError("AIPOLICY_TRIGGER byte length disagrees with condition tree end")
        n_ops = struct.unpack_from("<i", raw, after_tree)[0]
        if n_ops < 0:
            raise AipolicyFormatError("negative iNumOperation in AIPOLICY_TRIGGER")
        return {
            "uVersion": u_ver,
            "uID_raw_u32": u_id,
            "bActive_raw_u8": b_active,
            "bRun_raw_u8": b_run,
            "bAttackValid_raw_u8": b_atk_valid,
            "szName": {
                "raw_bytes_hex": sz_bytes.hex(),
                "byte_length": 128,
                "first_nul_offset": None if nul_pos == -1 else nul_pos,
                "encoding": "UNKNOWN",
            },
            "condition_node_count": cond_nodes,
            "condition_tree": cond_tree,
            "iNumOperation": n_ops,
        }

    if structural_type == "AIPOLICY_OPERATION":
        if trigger_version_ctx not in (0, 1):
            raise AipolicyFormatError("AIPOLICY_OPERATION decode requires trigger_version_ctx in {0, 1}")
        if len(raw) < 8:
            raise AipolicyFormatError("AIPOLICY_OPERATION buffer too short")
        i_type = struct.unpack_from("<i", raw, 0)[0]
        if i_type not in OPERATION_TYPES:
            raise AipolicyFormatError(f"unsupported operation iType {i_type}")
        op_name = OPERATION_TYPES[i_type]
        pos = 4
        op_param: dict[str, Any]
        if i_type == 0:
            op_param = {"uType_raw_u32": struct.unpack_from("<I", raw, pos)[0]}
            pos += 4
        elif i_type == 1:
            sk, lv = struct.unpack_from("<II", raw, pos)
            op_param = {"uSkill_raw_u32": sk, "uLevel_raw_u32": lv}
            pos += 8
        elif i_type == 2:
            u_sz = struct.unpack_from("<I", raw, pos)[0]
            pos += 4
            if pos + u_sz > len(raw) - 4:
                raise AipolicyFormatError("truncated O_TALK_TEXT payload")
            talk_raw = raw[pos : pos + u_sz]
            pos += u_sz
            op_param = {
                "uSize": u_sz,
                "szData_raw_hex": talk_raw.hex(),
                "encoding": "UNKNOWN",
            }
        elif i_type in (4, 5, 6, 8):
            op_param = {"uID_raw_u32": struct.unpack_from("<I", raw, pos)[0]}
            pos += 4
        elif i_type == 7:
            tid, per, cnt = struct.unpack_from("<III", raw, pos)
            op_param = {"uID_raw_u32": tid, "uPeriod_raw_u32": per, "uCounter_raw_u32": cnt, "units_state": "UNPROVEN_RAW_STORED_VALUE"}
            pos += 12
        elif i_type == 14:
            if trigger_version_ctx == 0:
                op_param = {"uID_raw_u32": struct.unpack_from("<I", raw, pos)[0], "serialized_stop_field_present": False}
                pos += 4
            else:
                cid = struct.unpack_from("<I", raw, pos)[0]
                b_stop = raw[pos + 4]
                pad3 = raw[pos + 5 : pos + 8]
                op_param = {
                    "uID_raw_u32": cid,
                    "bStop_raw_u8": b_stop,
                    "padding_3b_hex": pad3.hex(),
                    "serialized_stop_field_present": True,
                }
                pos += 8
        else:
            op_param = {}

        if pos + 4 > len(raw):
            raise AipolicyFormatError("truncated operation target header")
        t_type = struct.unpack_from("<i", raw, pos)[0]
        pos += 4
        if t_type not in TARGET_TYPES:
            raise AipolicyFormatError(f"unsupported target iType {t_type}")
        target_obj: dict[str, Any] = {"iType": t_type, "target_name": TARGET_TYPES[t_type]}
        if t_type == 6:
            if pos + 4 != len(raw):
                raise AipolicyFormatError("t_occupation_list target requires 4-byte bitmask")
            target_obj["uOccupationBitmask_raw_u32"] = struct.unpack_from("<I", raw, pos)[0]
            pos += 4
        if pos != len(raw):
            raise AipolicyFormatError("trailing bytes inside AIPOLICY_OPERATION")
        return {
            "iType": i_type,
            "operation_name": op_name,
            "trigger_version_context": trigger_version_ctx,
            "operation_param": op_param,
            "target": target_obj,
        }

    raise AipolicyFormatError(f"unsupported structural_type {structural_type}")


def pack_aipolicy_record_fields(structural_type: str, fields: dict[str, Any]) -> bytes:
    if not isinstance(fields, dict):
        raise AipolicyFormatError("fields must be an object")
    U32_MAX = 0xFFFFFFFF
    I32_MAX = 0x7FFFFFFF

    if structural_type == "AIPOLICY_POLICY":
        u_ver = _req_int(fields, "uVersion", 0, 0)
        u_id = _req_int(fields, "uID_raw_u32", 0, U32_MAX)
        n_trig = _req_int(fields, "iNumTrigger", 0, I32_MAX)
        return struct.pack("<IIi", u_ver, u_id, n_trig)

    if structural_type == "AIPOLICY_TRIGGER":
        u_ver = _req_int(fields, "uVersion", 0, 1)
        u_id = _req_int(fields, "uID_raw_u32", 0, U32_MAX)
        b_act = _req_int(fields, "bActive_raw_u8", 0, 255)
        b_run = _req_int(fields, "bRun_raw_u8", 0, 255)
        b_atk = _req_int(fields, "bAttackValid_raw_u8", 0, 255)
        sz_obj = fields.get("szName")
        if not isinstance(sz_obj, dict) or sz_obj.get("encoding") != "UNKNOWN" or sz_obj.get("byte_length") != 128:
            raise AipolicyFormatError("trigger szName requires encoding=UNKNOWN and byte_length=128")
        hex_s = sz_obj.get("raw_bytes_hex")
        if not isinstance(hex_s, str) or len(hex_s) != 256:
            raise AipolicyFormatError("trigger szName raw_bytes_hex must be 256 hex chars")
        try:
            sz_bytes = bytes.fromhex(hex_s)
        except ValueError as error:
            raise AipolicyFormatError("invalid hex in trigger szName") from error
        exp_nul = None if sz_bytes.find(b"\x00") == -1 else sz_bytes.find(b"\x00")
        if sz_obj.get("first_nul_offset") != exp_nul:
            raise AipolicyFormatError("trigger szName first_nul_offset mismatch")
        tree_bytes = pack_condition_tree(fields.get("condition_tree"))
        n_ops = _req_int(fields, "iNumOperation", 0, I32_MAX)
        return b"".join([struct.pack("<IIBBB", u_ver, u_id, b_act, b_run, b_atk), sz_bytes, tree_bytes, struct.pack("<i", n_ops)])

    if structural_type == "AIPOLICY_OPERATION":
        i_type = _req_int(fields, "iType", 0, 14)
        if fields.get("operation_name") != OPERATION_TYPES[i_type]:
            raise AipolicyFormatError("operation_name disagrees with iType")
        trig_ver = _req_int(fields, "trigger_version_context", 0, 1)
        op_param = fields.get("operation_param")
        if not isinstance(op_param, dict):
            raise AipolicyFormatError("operation_param must be an object")

        parts = [struct.pack("<i", i_type)]
        if i_type == 0:
            parts.append(struct.pack("<I", _req_int(op_param, "uType_raw_u32", 0, U32_MAX)))
        elif i_type == 1:
            parts.append(struct.pack("<II", _req_int(op_param, "uSkill_raw_u32", 0, U32_MAX), _req_int(op_param, "uLevel_raw_u32", 0, U32_MAX)))
        elif i_type == 2:
            if op_param.get("encoding") != "UNKNOWN":
                raise AipolicyFormatError("O_TALK_TEXT requires encoding=UNKNOWN")
            u_sz = _req_int(op_param, "uSize", 0, U32_MAX)
            hex_t = op_param.get("szData_raw_hex")
            if not isinstance(hex_t, str) or len(hex_t) != u_sz * 2:
                raise AipolicyFormatError("O_TALK_TEXT szData_raw_hex length mismatch")
            try:
                talk_b = bytes.fromhex(hex_t)
            except ValueError as error:
                raise AipolicyFormatError("invalid hex in O_TALK_TEXT") from error
            parts.append(struct.pack("<I", u_sz))
            parts.append(talk_b)
        elif i_type in (4, 5, 6, 8):
            parts.append(struct.pack("<I", _req_int(op_param, "uID_raw_u32", 0, U32_MAX)))
        elif i_type == 7:
            if op_param.get("units_state") != "UNPROVEN_RAW_STORED_VALUE":
                raise AipolicyFormatError("O_CREATE_TIMER units_state must be UNPROVEN_RAW_STORED_VALUE")
            parts.append(
                struct.pack(
                    "<III",
                    _req_int(op_param, "uID_raw_u32", 0, U32_MAX),
                    _req_int(op_param, "uPeriod_raw_u32", 0, U32_MAX),
                    _req_int(op_param, "uCounter_raw_u32", 0, U32_MAX),
                )
            )
        elif i_type == 14:
            uid = _req_int(op_param, "uID_raw_u32", 0, U32_MAX)
            if trig_ver == 0:
                if op_param.get("serialized_stop_field_present") is not False:
                    raise AipolicyFormatError("v0 O_ACTIVE_CONTROLLER must mark serialized_stop_field_present=False")
                parts.append(struct.pack("<I", uid))
            else:
                if op_param.get("serialized_stop_field_present") is not True:
                    raise AipolicyFormatError("v1 O_ACTIVE_CONTROLLER must mark serialized_stop_field_present=True")
                b_stop = _req_int(op_param, "bStop_raw_u8", 0, 255)
                pad_hex = op_param.get("padding_3b_hex")
                if not isinstance(pad_hex, str) or len(pad_hex) != 6:
                    raise AipolicyFormatError("v1 O_ACTIVE_CONTROLLER requires 3-byte padding hex")
                try:
                    pad_b = bytes.fromhex(pad_hex)
                except ValueError as error:
                    raise AipolicyFormatError("invalid hex in O_ACTIVE_CONTROLLER padding") from error
                parts.append(struct.pack("<IB", uid, b_stop) + pad_b)
        else:
            if op_param:
                raise AipolicyFormatError("zero-parameter operation must have empty operation_param")

        target = fields.get("target")
        if not isinstance(target, dict):
            raise AipolicyFormatError("target must be an object")
        t_type = _req_int(target, "iType", 0, 7)
        if target.get("target_name") != TARGET_TYPES[t_type]:
            raise AipolicyFormatError("target_name disagrees with target iType")
        parts.append(struct.pack("<i", t_type))
        if t_type == 6:
            parts.append(struct.pack("<I", _req_int(target, "uOccupationBitmask_raw_u32", 0, U32_MAX)))
        elif "uOccupationBitmask_raw_u32" in target:
            raise AipolicyFormatError("non-occupation target cannot carry uOccupationBitmask_raw_u32")
        return b"".join(parts)

    raise AipolicyFormatError(f"unsupported structural_type {structural_type}")


def validate_aipolicy_schema(document: dict[str, Any], schema_path: Path | None = None) -> None:
    if schema_path is None:
        schema_path = Path(__file__).resolve().parents[1] / "schemas" / "aipolicy-catalog-0.1.json"
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    if schema.get("type") != "object" or not isinstance(document, dict):
        raise AipolicyFormatError("document must be a JSON object")

    is_extraction = all(k in document for k in ("source_scope", "format", "category", "classification", "records"))
    is_converted = all(
        k in document
        for k in ("contract_version", "schema_version", "ir_type", "records", "provenance", "classification", "limitations", "result_hash")
    )
    if is_extraction == is_converted:
        raise AipolicyFormatError("document must match exactly one aipolicy-catalog-0.1 envelope variant")

    if is_extraction:
        if document["source_scope"] not in {"synthetic", "investigative_ir"} or document["format"] != "json-ir" or document["category"] != "aipolicy_catalog":
            raise AipolicyFormatError("invalid extraction envelope header")
    else:
        if document["contract_version"] != "0.1" or document["schema_version"] != "0.1" or document["ir_type"] != "aipolicy_catalog":
            raise AipolicyFormatError("invalid converted envelope header")
        if document["classification"] not in {"PARTIAL", "UNVERIFIED", "BLOCKED"} or not isinstance(document["result_hash"], str) or not re.fullmatch(r"[0-9a-f]{64}", document["result_hash"]):
            raise AipolicyFormatError("invalid converted classification or result_hash")
        if not document["records"]:
            raise AipolicyFormatError("converted IR requires at least one record")

    records = document["records"]
    if not isinstance(records, list):
        raise AipolicyFormatError("records must be a list")
    id_pat = re.compile(r"^aipolicy:(AIPOLICY_POLICY|AIPOLICY_TRIGGER|AIPOLICY_OPERATION):[0-9]{6}$")
    for rec in records:
        if not isinstance(rec, dict) or not all(k in rec for k in ("original_id", "index", "known", "unknown")):
            raise AipolicyFormatError("record missing required keys")
        if not isinstance(rec["original_id"], str) or not id_pat.fullmatch(rec["original_id"]):
            raise AipolicyFormatError("invalid aipolicy original_id")
        if isinstance(rec["index"], bool) or not isinstance(rec["index"], int) or rec["index"] < 1:
            raise AipolicyFormatError("invalid record index")
        kn = rec["known"]
        if not isinstance(kn, dict) or kn.get("layout_version") != 0:
            raise AipolicyFormatError("invalid record.known or layout_version")
        if kn.get("structural_type") not in {"AIPOLICY_POLICY", "AIPOLICY_TRIGGER", "AIPOLICY_OPERATION"}:
            raise AipolicyFormatError("invalid structural_type")
        refs = kn.get("references")
        if not isinstance(refs, dict) or refs.get("state") != "NOT_DECODED":
            raise AipolicyFormatError("references.state must remain NOT_DECODED")
        if is_converted and rec.get("unknown_available") is not True:
            raise AipolicyFormatError("converted record requires unknown_available == True")


@dataclass(frozen=True)
class AipolicySourceAuthorization:
    authorization_id: str
    path: str
    expected_sha256: str = AIPOLICY_SOURCE_SHA256
    expected_size: int = AIPOLICY_SOURCE_BYTES
    purpose: str = "TK-03-E07 AI Policy structural extraction and conversion"
    operations: tuple[str, ...] = ("read", "integrity-check", "structural-probe", "opaque-preservation", "convert")

    def validate(self) -> None:
        if not self.authorization_id or not Path(self.path).is_absolute():
            raise ValueError("authorization id and absolute source path are required")
        if self.expected_size != AIPOLICY_SOURCE_BYTES or self.expected_sha256.casefold() != AIPOLICY_SOURCE_SHA256:
            raise ValueError("authorization must retain the exact AI Policy source identity")
        required = {"read", "integrity-check", "structural-probe", "opaque-preservation", "convert"}
        if not required <= set(self.operations):
            raise ValueError("authorization must allow every TK-03-E07 operation")

    def read_verified(self) -> bytes:
        self.validate()
        source = _safe_regular(Path(self.path))
        descriptor = os.open(source, os.O_RDONLY | getattr(os, "O_BINARY", 0))
        try:
            before = os.fstat(descriptor)
            if not stat.S_ISREG(before.st_mode):
                raise AipolicySafetyError("source is not a regular file")
            chunks: list[bytes] = []
            while True:
                chunk = os.read(descriptor, 1024 * 1024)
                if not chunk:
                    break
                chunks.append(chunk)
            data = b"".join(chunks)
            after = os.fstat(descriptor)
            if (before.st_ino, before.st_size) != (after.st_ino, after.st_size):
                raise AipolicySafetyError("source changed while being read")
        finally:
            os.close(descriptor)
        _safe_regular(source)
        if len(data) != self.expected_size or _digest(data).casefold() != self.expected_sha256.casefold():
            raise AipolicySafetyError("source size or SHA-256 does not match authorization")
        return data


class AipolicyExtractor:
    @staticmethod
    def segment_bytes(data: bytes) -> dict[str, Any]:
        total_size = len(data)
        if total_size < AIPOLICY_HEADER_BYTES:
            raise AipolicyFormatError(f"truncated file header ({total_size} < 8)")
        mv = memoryview(data)
        u_ver, n_pol = struct.unpack_from("<Ii", mv, 0)
        if u_ver != AIPOLICY_FILE_VERSION:
            raise AipolicyFormatError(f"unsupported aipolicy file version {u_ver} (expected 0)")
        if n_pol < 0 or AIPOLICY_HEADER_BYTES + n_pol * AIPOLICY_POLICY_HEADER_BYTES > total_size:
            raise AipolicyFormatError(f"invalid or excessive iNumPolicy {n_pol}")

        segments: list[dict[str, Any]] = [
            {
                "segment_type": "HEADER_V0",
                "deterministic_index": 0,
                "start_offset": 0,
                "size": AIPOLICY_HEADER_BYTES,
                "end_offset": AIPOLICY_HEADER_BYTES,
                "parent_index": None,
                "policy_root_index": None,
                "child_local_index": None,
                "trigger_version_ctx": None,
                "sha256": _digest(bytes(mv[0:AIPOLICY_HEADER_BYTES])),
            }
        ]

        pos = AIPOLICY_HEADER_BYTES
        total_triggers = 0
        total_cond_nodes = 0
        total_operations = 0
        zero_trigger_policies = 0
        trigger_ver_hist: dict[int, int] = {0: 0, 1: 0}
        cond_type_hist: dict[str, int] = {}
        op_type_hist: dict[str, int] = {}
        target_type_hist: dict[str, int] = {}

        def _acc_cond(node: dict[str, Any]) -> None:
            nm = node["condition_name"]
            cond_type_hist[nm] = cond_type_hist.get(nm, 0) + 1
            for br in node["branches"]:
                _acc_cond(br["node"])

        for pi in range(n_pol):
            rem_pol_min = (n_pol - 1 - pi) * AIPOLICY_POLICY_HEADER_BYTES
            if pos + AIPOLICY_POLICY_HEADER_BYTES + rem_pol_min > total_size:
                raise AipolicyFormatError(f"truncated AIPOLICY_POLICY at ordinal {pi}")
            p_ver, p_uid, n_trig = struct.unpack_from("<IIi", mv, pos)
            if p_ver != 0:
                raise AipolicyFormatError(f"unsupported policy uVersion {p_ver} at ordinal {pi}")
            if n_trig < 0 or pos + AIPOLICY_POLICY_HEADER_BYTES + n_trig * (139 + 12 + 4) + rem_pol_min > total_size:
                raise AipolicyFormatError(f"invalid or excessive iNumTrigger {n_trig} at policy ordinal {pi}")
            if n_trig == 0:
                zero_trigger_policies += 1

            pol_seg_idx = len(segments)
            p_raw = bytes(mv[pos : pos + AIPOLICY_POLICY_HEADER_BYTES])
            segments.append(
                {
                    "segment_type": "AIPOLICY_POLICY",
                    "deterministic_index": pol_seg_idx,
                    "start_offset": pos,
                    "size": AIPOLICY_POLICY_HEADER_BYTES,
                    "end_offset": pos + AIPOLICY_POLICY_HEADER_BYTES,
                    "parent_index": None,
                    "policy_root_index": pol_seg_idx,
                    "child_local_index": pi,
                    "trigger_version_ctx": None,
                    "sha256": _digest(p_raw),
                }
            )
            pos += AIPOLICY_POLICY_HEADER_BYTES
            total_triggers += n_trig

            for ti in range(n_trig):
                rem_trig_min = (n_trig - 1 - ti) * (139 + 12 + 4) + rem_pol_min
                if pos + 139 + 12 + 4 + rem_trig_min > total_size:
                    raise AipolicyFormatError(f"truncated AIPOLICY_TRIGGER at policy {pi} trigger {ti}")
                t_start = pos
                t_ver = struct.unpack_from("<I", mv, pos)[0]
                if t_ver not in (0, 1):
                    raise AipolicyFormatError(f"unsupported trigger uVersion {t_ver} at policy {pi} trigger {ti}")
                trigger_ver_hist[t_ver] += 1

                cond_tree, after_tree, c_nodes = parse_condition_tree(mv, pos + 139, total_size - 4 - rem_trig_min)
                _acc_cond(cond_tree)
                total_cond_nodes += c_nodes

                if after_tree + 4 + rem_trig_min > total_size:
                    raise AipolicyFormatError(f"truncated iNumOperation at policy {pi} trigger {ti}")
                n_ops = struct.unpack_from("<i", mv, after_tree)[0]
                t_end = after_tree + 4
                if n_ops < 0 or t_end + n_ops * 8 + rem_trig_min > total_size:
                    raise AipolicyFormatError(f"invalid or excessive iNumOperation {n_ops} at policy {pi} trigger {ti}")

                trig_seg_idx = len(segments)
                t_raw = bytes(mv[t_start:t_end])
                segments.append(
                    {
                        "segment_type": "AIPOLICY_TRIGGER",
                        "deterministic_index": trig_seg_idx,
                        "start_offset": t_start,
                        "size": t_end - t_start,
                        "end_offset": t_end,
                        "parent_index": pol_seg_idx,
                        "policy_root_index": pol_seg_idx,
                        "child_local_index": ti,
                        "trigger_version_ctx": t_ver,
                        "sha256": _digest(t_raw),
                    }
                )
                pos = t_end
                total_operations += n_ops

                for oi in range(n_ops):
                    rem_op_min = (n_ops - 1 - oi) * 8 + rem_trig_min
                    if pos + 8 + rem_op_min > total_size:
                        raise AipolicyFormatError(f"truncated AIPOLICY_OPERATION at policy {pi} trigger {ti} op {oi}")
                    op_start = pos
                    op_type = struct.unpack_from("<i", mv, pos)[0]
                    if op_type not in OPERATION_TYPES:
                        raise AipolicyFormatError(f"unsupported operation iType {op_type}")
                    op_name = OPERATION_TYPES[op_type]
                    op_type_hist[op_name] = op_type_hist.get(op_name, 0) + 1
                    pos += 4

                    if op_type in (0, 4, 5, 6, 8):
                        param_len = 4
                    elif op_type == 1:
                        param_len = 8
                    elif op_type == 7:
                        param_len = 12
                    elif op_type == 14:
                        param_len = 4 if t_ver == 0 else 8
                    elif op_type == 2:
                        if pos + 4 + 4 + rem_op_min > total_size:
                            raise AipolicyFormatError("truncated O_TALK_TEXT uSize")
                        u_sz = struct.unpack_from("<I", mv, pos)[0]
                        param_len = 4 + u_sz
                    else:
                        param_len = 0

                    if pos + param_len + 4 + rem_op_min > total_size:
                        raise AipolicyFormatError(f"truncated operation payload for {op_name}")
                    pos += param_len

                    tgt_type = struct.unpack_from("<i", mv, pos)[0]
                    if tgt_type not in TARGET_TYPES:
                        raise AipolicyFormatError(f"unsupported target iType {tgt_type}")
                    tgt_name = TARGET_TYPES[tgt_type]
                    target_type_hist[tgt_name] = target_type_hist.get(tgt_name, 0) + 1
                    pos += 4
                    if tgt_type == 6:
                        if pos + 4 + rem_op_min > total_size:
                            raise AipolicyFormatError("truncated t_occupation_list bitmask")
                        pos += 4

                    op_end = pos
                    op_raw = bytes(mv[op_start:op_end])
                    segments.append(
                        {
                            "segment_type": "AIPOLICY_OPERATION",
                            "deterministic_index": len(segments),
                            "start_offset": op_start,
                            "size": op_end - op_start,
                            "end_offset": op_end,
                            "parent_index": trig_seg_idx,
                            "policy_root_index": pol_seg_idx,
                            "child_local_index": oi,
                            "trigger_version_ctx": t_ver,
                            "sha256": _digest(op_raw),
                        }
                    )

        residual = total_size - pos
        if residual != 0:
            raise AipolicyFormatError(f"residual trailing bytes after last policy: {residual}")

        summary = {
            "header": {"uVersion": u_ver, "iNumPolicy": n_pol},
            "counts_by_type": {
                "HEADER_V0": 1,
                "AIPOLICY_POLICY": n_pol,
                "AIPOLICY_TRIGGER": total_triggers,
                "AIPOLICY_OPERATION": total_operations,
                "total_segments": len(segments),
                "structural_records_excluding_header": len(segments) - 1,
                "subordinate_records_excluding_policies": total_triggers + total_operations,
                "embedded_condition_tree_nodes": total_cond_nodes,
            },
            "distributions": {
                "zero_trigger_policies": zero_trigger_policies,
                "trigger_versions": {str(k): v for k, v in sorted(trigger_ver_hist.items())},
                "condition_types": dict(sorted(cond_type_hist.items())),
                "operation_types": dict(sorted(op_type_hist.items())),
                "target_types": dict(sorted(target_type_hist.items())),
            },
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

    def probe(self, authorization: AipolicySourceAuthorization) -> dict[str, Any]:
        data = authorization.read_verified()
        seg = self.segment_bytes(data)
        return {
            "source_size": len(data),
            "source_sha256": _digest(data),
            "summary": seg["summary"],
            "structural_manifest_sha256": seg["structural_manifest_sha256"],
        }

    @staticmethod
    def select_pilot_policies(data: bytes, max_policies: int = 10) -> dict[str, Any]:
        """Deterministically select <= max_policies root policies and 100% of their descendant records."""
        if max_policies < 1:
            raise ValueError("max_policies must be >= 1")
        seg_res = AipolicyExtractor.segment_bytes(data)
        segments = seg_res["segments"]
        mv = memoryview(data)

        by_root: dict[int, list[dict[str, Any]]] = {}
        policy_roots: list[int] = []
        for s in segments[1:]:
            r = s["policy_root_index"]
            by_root.setdefault(r, []).append(s)
            if s["segment_type"] == "AIPOLICY_POLICY":
                policy_roots.append(s["deterministic_index"])

        if not policy_roots:
            raise AipolicyFormatError("source contains zero policies for pilot selection")

        # Feature tags per root policy to maximize deterministic coverage within <= max_policies
        root_features: dict[int, set[str]] = {}
        for r_idx in policy_roots:
            feats: set[str] = set()
            group = by_root[r_idx]
            trigs = [x for x in group if x["segment_type"] == "AIPOLICY_TRIGGER"]
            ops = [x for x in group if x["segment_type"] == "AIPOLICY_OPERATION"]
            if len(trigs) == 0:
                feats.add("zero_triggers")
            elif len(trigs) == 1:
                feats.add("single_trigger")
            else:
                feats.add("multi_triggers")
            for tr in trigs:
                tf = decode_aipolicy_record_fields("AIPOLICY_TRIGGER", bytes(mv[tr["start_offset"] : tr["end_offset"]]))
                feats.add(f"trig_v{tf['uVersion']}")
                if tf["condition_node_count"] > 1:
                    feats.add("compound_condition_tree")
                feats.add(f"cond:{tf['condition_tree']['condition_name']}")
            for op in ops:
                of = decode_aipolicy_record_fields(
                    "AIPOLICY_OPERATION",
                    bytes(mv[op["start_offset"] : op["end_offset"]]),
                    trigger_version_ctx=op["trigger_version_ctx"],
                )
                feats.add(f"op:{of['operation_name']}")
                feats.add(f"tgt:{of['target']['target_name']}")
            root_features[r_idx] = feats

        chosen_roots: list[int] = []
        covered: set[str] = set()
        limit = min(max_policies, len(policy_roots))
        while len(chosen_roots) < limit:
            best_root = None
            best_gain = -1
            for r_idx in policy_roots:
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
            "selected_policy_root_indices": chosen_roots,
            "selected_policy_count": len(chosen_roots),
            "selected_segment_indices": selected_indices,
            "selected_total_records": len(selected_indices),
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
            by_root.setdefault(s["policy_root_index"], set()).add(s["deterministic_index"])
        touched_roots = {segments[i]["policy_root_index"] for i in selected}
        for r_idx in touched_roots:
            if r_idx not in selected:
                raise AipolicyFormatError(f"orphan descendant selected without root policy {r_idx}")
            missing = by_root[r_idx] - selected
            if missing:
                raise AipolicyFormatError(f"incomplete descendant set under policy root {r_idx}")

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

        children_count: dict[int, int] = {}
        for s in segments[1:]:
            if s["parent_index"] is not None:
                children_count[s["parent_index"]] = children_count.get(s["parent_index"], 0) + 1

        mv = memoryview(data)
        seg_dir = store_root / "segments"
        _ensure_safe_store_dir(seg_dir)

        hdr_bytes = bytes(mv[0:AIPOLICY_HEADER_BYTES])
        hdr_rel = "segments/header_v0.bin"
        _atomic_write_bytes(store_root / hdr_rel, hdr_bytes)
        header_artifact = {
            "private_reference": hdr_rel,
            "record_sha256": segments[0]["sha256"],
            "record_size": AIPOLICY_HEADER_BYTES,
            "source_offset": 0,
            "end_offset": AIPOLICY_HEADER_BYTES,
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

                fields = decode_aipolicy_record_fields(st_type, raw, trigger_version_ctx=seg["trigger_version_ctx"])
                role = (
                    "policy_root"
                    if st_type == "AIPOLICY_POLICY"
                    else ("trigger" if st_type == "AIPOLICY_TRIGGER" else "operation")
                )
                hierarchy = {
                    "role": role,
                    "policy_root_segment_index": seg["policy_root_index"],
                    "parent_segment_index": seg["parent_index"],
                    "child_local_index": seg["child_local_index"],
                    "expected_child_count": children_count.get(seg_idx, 0),
                }
                records.append(
                    {
                        "original_id": f"aipolicy:{st_type}:{seg_idx:06d}",
                        "index": seg_idx,
                        "known": {
                            "layout_version": AIPOLICY_FILE_VERSION,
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
                                "reason": "external creature, skill, and spawn-controller links are not resolved without independent consumer proof",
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
            "category": "aipolicy_catalog",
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
            "limitations": list(AIPOLICY_LIMITATIONS),
        }
        extraction["result_hash"] = sha256(extraction)
        validate_aipolicy_schema(extraction)
        return extraction

    def extract(
        self,
        authorization: AipolicySourceAuthorization,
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
            raise AipolicyFormatError("missing header_segment metadata")
        hdr_path = store_root / hdr["private_reference"]
        if not hdr_path.is_file():
            raise AipolicyFormatError("missing private header binary")
        hdr_bytes = hdr_path.read_bytes()
        if len(hdr_bytes) != hdr["record_size"] or _digest(hdr_bytes) != hdr["record_sha256"]:
            raise AipolicyFormatError("corrupted private header binary")

        records = extraction.get("records")
        if not isinstance(records, list):
            raise AipolicyFormatError("missing extracted records")

        pack_cache: dict[str, bytes] = {}
        chunks: list[bytes] = []
        is_full = bool(extraction.get("full_expansion"))
        if is_full:
            chunks.append(hdr_bytes)
            expected_cursor = AIPOLICY_HEADER_BYTES
        else:
            expected_cursor = -1

        for rec in records:
            kn = rec["known"]
            opaque = rec["unknown"]["opaque_record"]
            pack_rel = opaque["pack_reference"]
            if pack_rel not in pack_cache:
                pp = store_root / pack_rel
                if not pp.is_file():
                    raise AipolicyFormatError(f"missing private segment pack {pack_rel}")
                pack_cache[pack_rel] = pp.read_bytes()
            pbuf = pack_cache[pack_rel]
            poff = opaque["pack_offset"]
            psz = opaque["record_size"]
            if poff < 0 or psz <= 0 or poff + psz > len(pbuf):
                raise AipolicyFormatError("out-of-bounds pack slice in extracted record")
            piece = pbuf[poff : poff + psz]
            if _digest(piece) != opaque["record_sha256"] or _digest(piece) != kn["segment_sha256"]:
                raise AipolicyFormatError("corrupted segment bytes detected during Reconstruction A")
            if is_full:
                if kn["source_offset"] != expected_cursor or kn["source_size"] != psz:
                    raise AipolicyFormatError("gap or overlap detected during full Reconstruction A")
                expected_cursor += psz
            chunks.append(piece)

        rebuilt = b"".join(chunks)
        if is_full and (len(rebuilt) != extraction["source_size"] or _digest(rebuilt) != extraction["source_sha256"]):
            raise AipolicyFormatError("full Reconstruction A size or SHA-256 mismatch")
        return rebuilt

    @staticmethod
    def conversion_source(extraction: dict[str, Any]) -> dict[str, Any]:
        return {key: extraction[key] for key in ("source_scope", "format", "category", "classification", "limitations", "records")}
