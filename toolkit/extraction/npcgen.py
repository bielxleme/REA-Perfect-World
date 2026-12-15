"""Evidence-bound, read-only structural extraction for ``npcgen.data`` v10.

Preserves both the original explicit-region contract (0.1.0) and the statically
and empirically verified PW 1.2.6 ``CNPCGenMan::Load`` version-10 binary layout
(R1-B05 / R1-V).  No external references, character encodings, or game units are
inferred; all discarded-in-RAM fields and raw binary bit patterns are preserved.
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
from toolkit.extraction.elements import ElementsSafetyError, PrivateRecordStore, _is_reparse

EXTRACTOR_ID = "tk03.npcgen-selective"
EXTRACTOR_VERSION = "0.2.0"
NPCGEN_SOURCE_BYTES = 2_217_119
NPCGEN_SOURCE_SHA256 = "4217fc2e3a584dddfa1eedeb66b89ba32bb6d4d16c74176ddf8b5fc7243670c4"
NPCGEN_HEADER_BYTES = 20
NPCGEN_VERSION = 10

NPCGEN_AREA7_BYTES = 71
NPCGEN_AIGEN_BYTES = 60
NPCGEN_RESAREA7_BYTES = 42
NPCGEN_RES_BYTES = 20
NPCGEN_DYNOBJ10_BYTES = 24
NPCGEN_CTRL8_BYTES = 199

V10_STRUCT_SIZES: dict[str, int] = {
    "HEADER_V10": NPCGEN_HEADER_BYTES,
    "NPCGENFILEAREA7": NPCGEN_AREA7_BYTES,
    "NPCGENFILEAIGEN": NPCGEN_AIGEN_BYTES,
    "NPCGENFILERESAREA7": NPCGEN_RESAREA7_BYTES,
    "NPCGENFILERES": NPCGEN_RES_BYTES,
    "NPCGENFILEDYNOBJ10": NPCGEN_DYNOBJ10_BYTES,
    "NPCGENFILECTRL8": NPCGEN_CTRL8_BYTES,
}

V10_REGION_KIND_MAP: dict[str, str] = {
    "NPCGENFILEAREA7": "region1_creature_area",
    "NPCGENFILEAIGEN": "region1_creature_gen",
    "NPCGENFILERESAREA7": "region2_resource_area",
    "NPCGENFILERES": "region2_resource_entry",
    "NPCGENFILEDYNOBJ10": "region3_dynamic_object",
    "NPCGENFILECTRL8": "region4_controller",
}

HISTORICAL_COUNTS = {
    "creature_sets": 12_972,
    "resource_sets": 2_237,
    "dynamics": 1_157,
    "controllers_triggers": 455,
}

V10_LIMITATIONS = [
    "external references (dwID, idTemplate, dwDynObjID, iPathID, idCtrl, idController, faction IDs) remain NOT_DECODED; numeric equality is not used",
    "MONSTER_TYPE <-> MONSTER_ESSENCE relation remains NOT_DECODED",
    "szName[128] character encoding remains UNKNOWN; raw 128-byte buffer including NUL and trailing bytes is preserved",
    "temporal, angular, coordinate, and scale units remain UNPROVEN_RAW_STORED_VALUE",
    "fields discarded in RAM by gs (bInitGen, bValidOnce, dwGenID) are preserved raw from disk without functional runtime claim",
    "segment/converted binary reconstruction does not claim semantic IR serialization or game spawn fidelity",
]


class NpcgenFormatError(RuntimeError):
    """The source or an asserted layout cannot be structurally justified."""


class NpcgenSafetyError(NpcgenFormatError):
    """The allow-listed source or private store is unsafe or differs from authorization."""


def _digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _safe_regular(path: Path) -> Path:
    candidate = path.absolute()
    for component in (candidate.parent, *candidate.parents):
        if _is_reparse(component):
            raise NpcgenSafetyError("source path contains a link or reparse point")
    if _is_reparse(candidate) or not candidate.is_file():
        raise NpcgenSafetyError("source must be a regular non-link file")
    return candidate


def _ensure_safe_store_dir(root: Path) -> Path:
    resolved = Path(root).absolute()
    resolved.mkdir(parents=True, exist_ok=True)
    for item in (resolved, *resolved.parents):
        if item.exists() and _is_reparse(item):
            raise NpcgenSafetyError("private destination contains a link or reparse point")
    return resolved


def _atomic_write_bytes(destination: Path, payload: bytes) -> None:
    _ensure_safe_store_dir(destination.parent)
    temporary = destination.with_name(f".{destination.name}.{uuid.uuid4().hex}.tmp")
    with temporary.open("xb") as stream:
        stream.write(payload)
        stream.flush()
        os.fsync(stream.fileno())
    os.replace(temporary, destination)


def _decode_f32(raw: bytes, offset: int) -> dict[str, Any]:
    bits = struct.unpack_from("<I", raw, offset)[0]
    val = struct.unpack_from("<f", raw, offset)[0]
    if math.isnan(val):
        cls = "nan"
        fval = None
    elif math.isinf(val):
        cls = "pos_inf" if val > 0 else "neg_inf"
        fval = None
    else:
        cls = "neg_zero" if bits == 0x80000000 else "finite"
        fval = val
    return {"bits_u32": bits, "finite_value": fval, "ieee754_class": cls}


def _pack_f32(desc: Any) -> bytes:
    if not isinstance(desc, dict) or not isinstance(desc.get("bits_u32"), int):
        raise NpcgenFormatError("float32 descriptor requires integer bits_u32")
    bits = desc["bits_u32"]
    if not 0 <= bits <= 0xFFFFFFFF:
        raise NpcgenFormatError("float32 bits_u32 out of uint32 range")
    packed = struct.pack("<I", bits)
    val = struct.unpack("<f", packed)[0]
    fval = desc.get("finite_value")
    cls = desc.get("ieee754_class")
    if math.isnan(val):
        if fval is not None or cls != "nan":
            raise NpcgenFormatError("inconsistent NaN float32 descriptor")
    elif math.isinf(val):
        expected_cls = "pos_inf" if val > 0 else "neg_inf"
        if fval is not None or cls != expected_cls:
            raise NpcgenFormatError("inconsistent Inf float32 descriptor")
    else:
        expected_cls = "neg_zero" if bits == 0x80000000 else "finite"
        if cls != expected_cls or not isinstance(fval, (int, float)) or not math.isfinite(fval):
            raise NpcgenFormatError("inconsistent finite float32 descriptor")
        # Allow float JSON roundtrip precision check within 0 ULP via float32 cast
        repacked_val = struct.unpack("<f", struct.pack("<f", float(fval)))[0]
        if repacked_val != val:
            raise NpcgenFormatError("float32 finite_value disagrees with bits_u32")
    return packed


def _req_int(mapping: dict[str, Any], key: str, lo: int, hi: int) -> int:
    val = mapping.get(key)
    if isinstance(val, bool) or not isinstance(val, int) or not lo <= val <= hi:
        raise NpcgenFormatError(f"invalid integer field {key}")
    return val


def decode_v10_record_fields(structural_type: str, raw: bytes) -> dict[str, Any]:
    expected_len = V10_STRUCT_SIZES.get(structural_type)
    if expected_len is None or structural_type == "HEADER_V10" or len(raw) != expected_len:
        raise NpcgenFormatError(f"invalid byte length for {structural_type}")

    if structural_type == "NPCGENFILEAREA7":
        i_type, i_num_gen = struct.unpack_from("<ii", raw, 0)
        i_npc_type, i_group_type = struct.unpack_from("<ii", raw, 44)
        dw_gen_id, id_ctrl, i_life_time, i_max_num = struct.unpack_from("<Iiii", raw, 55)
        return {
            "iType": i_type,
            "iNumGen": i_num_gen,
            "vPos": [_decode_f32(raw, 8), _decode_f32(raw, 12), _decode_f32(raw, 16)],
            "vDir": [_decode_f32(raw, 20), _decode_f32(raw, 24), _decode_f32(raw, 28)],
            "vExts": [_decode_f32(raw, 32), _decode_f32(raw, 36), _decode_f32(raw, 40)],
            "iNPCType": i_npc_type,
            "iGroupType": i_group_type,
            "bAutoRevive_raw_u8": raw[53],
            "idCtrl_raw_i32": id_ctrl,
            "iLifeTime_raw_i32": i_life_time,
            "iMaxNum": i_max_num,
            "file_only_discarded_by_gs": {
                "bInitGen_raw_u8": raw[52],
                "bValidOnce_raw_u8": raw[54],
                "dwGenID_raw_u32": dw_gen_id,
            },
            "units_state": "UNPROVEN_RAW_STORED_VALUE",
        }

    if structural_type == "NPCGENFILEAIGEN":
        dw_id, dw_num, dw_refresh, dw_died, dw_aggr = struct.unpack_from("<IIIII", raw, 0)
        dw_fac, dw_fac_help, dw_fac_acc = struct.unpack_from("<III", raw, 28)
        i_path, i_loop, i_speed, i_dead = struct.unpack_from("<iiii", raw, 44)
        return {
            "dwID_raw_u32": dw_id,
            "dwNum": dw_num,
            "dwRefresh_raw_u32": dw_refresh,
            "dwDiedTimes": dw_died,
            "dwAggressive": dw_aggr,
            "fOffsetWater": _decode_f32(raw, 20),
            "fOffsetTrn": _decode_f32(raw, 24),
            "dwFaction_raw_u32": dw_fac,
            "dwFacHelper_raw_u32": dw_fac_help,
            "dwFacAccept_raw_u32": dw_fac_acc,
            "bNeedHelp_raw_u8": raw[40],
            "bDefFaction_raw_u8": raw[41],
            "bDefFacHelper_raw_u8": raw[42],
            "bDefFacAccept_raw_u8": raw[43],
            "iPathID_raw_i32": i_path,
            "iLoopType": i_loop,
            "iSpeedFlag": i_speed,
            "iDeadTime_raw_i32": i_dead,
            "units_state": "UNPROVEN_RAW_STORED_VALUE",
        }

    if structural_type == "NPCGENFILERESAREA7":
        i_num_res = struct.unpack_from("<i", raw, 20)[0]
        dw_gen_id = struct.unpack_from("<I", raw, 27)[0]
        id_ctrl, i_max_num = struct.unpack_from("<ii", raw, 34)
        return {
            "vPos": [_decode_f32(raw, 0), _decode_f32(raw, 4), _decode_f32(raw, 8)],
            "fExtX": _decode_f32(raw, 12),
            "fExtZ": _decode_f32(raw, 16),
            "iNumRes": i_num_res,
            "bAutoRevive_raw_u8": raw[25],
            "dir_raw_u8_pair": [raw[31], raw[32]],
            "rad_raw_u8": raw[33],
            "idCtrl_raw_i32": id_ctrl,
            "iMaxNum": i_max_num,
            "file_only_discarded_by_gs": {
                "bInitGen_raw_u8": raw[24],
                "bValidOnce_raw_u8": raw[26],
                "dwGenID_raw_u32": dw_gen_id,
            },
            "units_state": "UNPROVEN_RAW_STORED_VALUE",
        }

    if structural_type == "NPCGENFILERES":
        i_res_type, id_tmpl, dw_ref_time, dw_num = struct.unpack_from("<iiII", raw, 0)
        return {
            "iResType": i_res_type,
            "idTemplate_raw_i32": id_tmpl,
            "dwRefreshTime_raw_u32": dw_ref_time,
            "dwNumber": dw_num,
            "fHeiOff": _decode_f32(raw, 16),
            "units_state": "UNPROVEN_RAW_STORED_VALUE",
        }

    if structural_type == "NPCGENFILEDYNOBJ10":
        dw_dyn_id = struct.unpack_from("<I", raw, 0)[0]
        id_ctrl = struct.unpack_from("<I", raw, 19)[0]
        return {
            "dwDynObjID_raw_u32": dw_dyn_id,
            "vPos": [_decode_f32(raw, 4), _decode_f32(raw, 8), _decode_f32(raw, 12)],
            "dir_raw_u8_pair": [raw[16], raw[17]],
            "rad_raw_u8": raw[18],
            "idController_raw_u32": id_ctrl,
            "scale_raw_u8": raw[23],
            "units_state": "UNPROVEN_RAW_STORED_VALUE",
        }

    if structural_type == "NPCGENFILECTRL8":
        uid, i_ctrl_id = struct.unpack_from("<Ii", raw, 0)
        sz_raw = raw[8:136]
        nul_pos = sz_raw.find(b"\x00")
        i_wait, i_stop = struct.unpack_from("<ii", raw, 137)
        act_vals = struct.unpack_from("<6i", raw, 147)
        stp_vals = struct.unpack_from("<6i", raw, 171)
        i_range = struct.unpack_from("<i", raw, 195)[0]
        keys_time = ("iYear", "iMouth", "iWeek", "iDay", "iHours", "iMinutes")
        return {
            "id_raw_u32": uid,
            "iControllerID_raw_i32": i_ctrl_id,
            "szName": {
                "raw_bytes_hex": sz_raw.hex(),
                "byte_length": 128,
                "first_nul_offset": None if nul_pos == -1 else nul_pos,
                "encoding": "UNKNOWN",
            },
            "bActived_raw_u8": raw[136],
            "iWaitTime_raw_i32": i_wait,
            "iStopTime_raw_i32": i_stop,
            "bActiveTimeInvalid_raw_u8": raw[145],
            "bStopTimeInvalid_raw_u8": raw[146],
            "ActiveTime": dict(zip(keys_time, act_vals)),
            "StopTime": dict(zip(keys_time, stp_vals)),
            "iActiveTimeRange_raw_i32": i_range,
            "units_state": "UNPROVEN_RAW_STORED_VALUE",
        }

    raise NpcgenFormatError(f"unsupported structural type {structural_type}")


def pack_v10_record_fields(structural_type: str, fields: dict[str, Any]) -> bytes:
    if not isinstance(fields, dict):
        raise NpcgenFormatError("record fields must be an object")
    I32_MIN, I32_MAX = -0x80000000, 0x7FFFFFFF
    U32_MAX = 0xFFFFFFFF

    def _vec3(key: str) -> bytes:
        arr = fields.get(key)
        if not isinstance(arr, list) or len(arr) != 3:
            raise NpcgenFormatError(f"{key} requires 3 float32 descriptors")
        return b"".join(_pack_f32(x) for x in arr)

    if structural_type == "NPCGENFILEAREA7":
        disc = fields.get("file_only_discarded_by_gs")
        if not isinstance(disc, dict):
            raise NpcgenFormatError("AREA7 requires file_only_discarded_by_gs")
        out = bytearray(71)
        struct.pack_into(
            "<ii",
            out,
            0,
            _req_int(fields, "iType", I32_MIN, I32_MAX),
            _req_int(fields, "iNumGen", 0, I32_MAX),
        )
        out[8:20] = _vec3("vPos")
        out[20:32] = _vec3("vDir")
        out[32:44] = _vec3("vExts")
        struct.pack_into(
            "<ii",
            out,
            44,
            _req_int(fields, "iNPCType", I32_MIN, I32_MAX),
            _req_int(fields, "iGroupType", I32_MIN, I32_MAX),
        )
        out[52] = _req_int(disc, "bInitGen_raw_u8", 0, 255)
        out[53] = _req_int(fields, "bAutoRevive_raw_u8", 0, 255)
        out[54] = _req_int(disc, "bValidOnce_raw_u8", 0, 255)
        struct.pack_into(
            "<Iiii",
            out,
            55,
            _req_int(disc, "dwGenID_raw_u32", 0, U32_MAX),
            _req_int(fields, "idCtrl_raw_i32", I32_MIN, I32_MAX),
            _req_int(fields, "iLifeTime_raw_i32", I32_MIN, I32_MAX),
            _req_int(fields, "iMaxNum", I32_MIN, I32_MAX),
        )
        return bytes(out)

    if structural_type == "NPCGENFILEAIGEN":
        out = bytearray(60)
        struct.pack_into(
            "<IIIII",
            out,
            0,
            _req_int(fields, "dwID_raw_u32", 0, U32_MAX),
            _req_int(fields, "dwNum", 0, U32_MAX),
            _req_int(fields, "dwRefresh_raw_u32", 0, U32_MAX),
            _req_int(fields, "dwDiedTimes", 0, U32_MAX),
            _req_int(fields, "dwAggressive", 0, U32_MAX),
        )
        out[20:24] = _pack_f32(fields.get("fOffsetWater"))
        out[24:28] = _pack_f32(fields.get("fOffsetTrn"))
        struct.pack_into(
            "<III",
            out,
            28,
            _req_int(fields, "dwFaction_raw_u32", 0, U32_MAX),
            _req_int(fields, "dwFacHelper_raw_u32", 0, U32_MAX),
            _req_int(fields, "dwFacAccept_raw_u32", 0, U32_MAX),
        )
        out[40] = _req_int(fields, "bNeedHelp_raw_u8", 0, 255)
        out[41] = _req_int(fields, "bDefFaction_raw_u8", 0, 255)
        out[42] = _req_int(fields, "bDefFacHelper_raw_u8", 0, 255)
        out[43] = _req_int(fields, "bDefFacAccept_raw_u8", 0, 255)
        struct.pack_into(
            "<iiii",
            out,
            44,
            _req_int(fields, "iPathID_raw_i32", I32_MIN, I32_MAX),
            _req_int(fields, "iLoopType", I32_MIN, I32_MAX),
            _req_int(fields, "iSpeedFlag", I32_MIN, I32_MAX),
            _req_int(fields, "iDeadTime_raw_i32", I32_MIN, I32_MAX),
        )
        return bytes(out)

    if structural_type == "NPCGENFILERESAREA7":
        disc = fields.get("file_only_discarded_by_gs")
        dpair = fields.get("dir_raw_u8_pair")
        if not isinstance(disc, dict) or not isinstance(dpair, list) or len(dpair) != 2:
            raise NpcgenFormatError("RESAREA7 requires discarded fields and dir_raw_u8_pair")
        if any(isinstance(v, bool) or not isinstance(v, int) or not 0 <= v <= 255 for v in dpair):
            raise NpcgenFormatError("invalid dir_raw_u8_pair")
        out = bytearray(42)
        out[0:12] = _vec3("vPos")
        out[12:16] = _pack_f32(fields.get("fExtX"))
        out[16:20] = _pack_f32(fields.get("fExtZ"))
        struct.pack_into("<i", out, 20, _req_int(fields, "iNumRes", 0, I32_MAX))
        out[24] = _req_int(disc, "bInitGen_raw_u8", 0, 255)
        out[25] = _req_int(fields, "bAutoRevive_raw_u8", 0, 255)
        out[26] = _req_int(disc, "bValidOnce_raw_u8", 0, 255)
        struct.pack_into("<I", out, 27, _req_int(disc, "dwGenID_raw_u32", 0, U32_MAX))
        out[31], out[32] = dpair[0], dpair[1]
        out[33] = _req_int(fields, "rad_raw_u8", 0, 255)
        struct.pack_into(
            "<ii",
            out,
            34,
            _req_int(fields, "idCtrl_raw_i32", I32_MIN, I32_MAX),
            _req_int(fields, "iMaxNum", I32_MIN, I32_MAX),
        )
        return bytes(out)

    if structural_type == "NPCGENFILERES":
        out = bytearray(20)
        struct.pack_into(
            "<iiII",
            out,
            0,
            _req_int(fields, "iResType", I32_MIN, I32_MAX),
            _req_int(fields, "idTemplate_raw_i32", I32_MIN, I32_MAX),
            _req_int(fields, "dwRefreshTime_raw_u32", 0, U32_MAX),
            _req_int(fields, "dwNumber", 0, U32_MAX),
        )
        out[16:20] = _pack_f32(fields.get("fHeiOff"))
        return bytes(out)

    if structural_type == "NPCGENFILEDYNOBJ10":
        dpair = fields.get("dir_raw_u8_pair")
        if not isinstance(dpair, list) or len(dpair) != 2 or any(isinstance(v, bool) or not isinstance(v, int) or not 0 <= v <= 255 for v in dpair):
            raise NpcgenFormatError("DYNOBJ10 requires valid dir_raw_u8_pair")
        out = bytearray(24)
        struct.pack_into("<I", out, 0, _req_int(fields, "dwDynObjID_raw_u32", 0, U32_MAX))
        out[4:16] = _vec3("vPos")
        out[16], out[17] = dpair[0], dpair[1]
        out[18] = _req_int(fields, "rad_raw_u8", 0, 255)
        struct.pack_into("<I", out, 19, _req_int(fields, "idController_raw_u32", 0, U32_MAX))
        out[23] = _req_int(fields, "scale_raw_u8", 0, 255)
        return bytes(out)

    if structural_type == "NPCGENFILECTRL8":
        sz_obj = fields.get("szName")
        if not isinstance(sz_obj, dict) or sz_obj.get("encoding") != "UNKNOWN" or sz_obj.get("byte_length") != 128:
            raise NpcgenFormatError("CTRL8 szName requires encoding=UNKNOWN and byte_length=128")
        hex_str = sz_obj.get("raw_bytes_hex")
        if not isinstance(hex_str, str) or len(hex_str) != 256:
            raise NpcgenFormatError("CTRL8 szName raw_bytes_hex must be 256 hex characters")
        try:
            sz_bytes = bytes.fromhex(hex_str)
        except ValueError as error:
            raise NpcgenFormatError("CTRL8 szName raw_bytes_hex is not valid hex") from error
        expected_nul = None if sz_bytes.find(b"\x00") == -1 else sz_bytes.find(b"\x00")
        if sz_obj.get("first_nul_offset") != expected_nul:
            raise NpcgenFormatError("CTRL8 szName first_nul_offset disagrees with raw_bytes_hex")
        keys_time = ("iYear", "iMouth", "iWeek", "iDay", "iHours", "iMinutes")
        act_t = fields.get("ActiveTime")
        stp_t = fields.get("StopTime")
        if not isinstance(act_t, dict) or not isinstance(stp_t, dict):
            raise NpcgenFormatError("CTRL8 requires ActiveTime and StopTime objects")
        out = bytearray(199)
        struct.pack_into(
            "<Ii",
            out,
            0,
            _req_int(fields, "id_raw_u32", 0, U32_MAX),
            _req_int(fields, "iControllerID_raw_i32", I32_MIN, I32_MAX),
        )
        out[8:136] = sz_bytes
        out[136] = _req_int(fields, "bActived_raw_u8", 0, 255)
        struct.pack_into(
            "<ii",
            out,
            137,
            _req_int(fields, "iWaitTime_raw_i32", I32_MIN, I32_MAX),
            _req_int(fields, "iStopTime_raw_i32", I32_MIN, I32_MAX),
        )
        out[145] = _req_int(fields, "bActiveTimeInvalid_raw_u8", 0, 255)
        out[146] = _req_int(fields, "bStopTimeInvalid_raw_u8", 0, 255)
        struct.pack_into("<6i", out, 147, *(_req_int(act_t, k, I32_MIN, I32_MAX) for k in keys_time))
        struct.pack_into("<6i", out, 171, *(_req_int(stp_t, k, I32_MIN, I32_MAX) for k in keys_time))
        struct.pack_into("<i", out, 195, _req_int(fields, "iActiveTimeRange_raw_i32", I32_MIN, I32_MAX))
        return bytes(out)

    raise NpcgenFormatError(f"unsupported structural type {structural_type}")


def validate_npcgen_schema(document: dict[str, Any], schema_path: Path | None = None) -> None:
    """Validate an extraction or converted IR document against npcgen-catalog-0.1.json."""
    if schema_path is None:
        schema_path = Path(__file__).resolve().parents[1] / "schemas" / "npcgen-catalog-0.1.json"
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    if schema.get("type") != "object" or not isinstance(document, dict):
        raise NpcgenFormatError("document must be a JSON object")

    is_extraction = all(k in document for k in ("source_scope", "format", "category", "classification", "records"))
    is_converted = all(
        k in document
        for k in ("contract_version", "schema_version", "ir_type", "records", "provenance", "classification", "limitations", "result_hash")
    )
    if is_extraction == is_converted:
        raise NpcgenFormatError("document must match exactly one npcgen-catalog-0.1 envelope variant")

    if is_extraction:
        if document["source_scope"] not in {"synthetic", "investigative_ir"}:
            raise NpcgenFormatError("invalid source_scope")
        if document["format"] != "json-ir" or document["category"] != "npcgen_catalog":
            raise NpcgenFormatError("invalid extraction format or category")
        if not isinstance(document["classification"], str) or not document["classification"]:
            raise NpcgenFormatError("invalid extraction classification")
    else:
        if document["contract_version"] != "0.1" or document["schema_version"] != "0.1" or document["ir_type"] != "npcgen_catalog":
            raise NpcgenFormatError("invalid converted envelope header")
        if document["classification"] not in {"PARTIAL", "UNVERIFIED", "BLOCKED"}:
            raise NpcgenFormatError("invalid converted classification")
        if not isinstance(document["provenance"], dict) or not isinstance(document["limitations"], list):
            raise NpcgenFormatError("invalid provenance or limitations")
        if not isinstance(document["result_hash"], str) or not re.fullmatch(r"[0-9a-f]{64}", document["result_hash"]):
            raise NpcgenFormatError("invalid result_hash")
        if not document["records"]:
            raise NpcgenFormatError("converted IR requires at least one record")

    records = document["records"]
    if not isinstance(records, list):
        raise NpcgenFormatError("records must be a list")
    for rec in records:
        if not isinstance(rec, dict) or not all(k in rec for k in ("original_id", "known", "unknown")):
            raise NpcgenFormatError("record missing required top-level keys")
        if not isinstance(rec["original_id"], str) or not rec["original_id"]:
            raise NpcgenFormatError("invalid original_id")
        if "index" in rec and rec["index"] is not None and (isinstance(rec["index"], bool) or not isinstance(rec["index"], int) or rec["index"] < 0):
            raise NpcgenFormatError("invalid record index")
        known = rec["known"]
        if not isinstance(known, dict) or not all(k in known for k in ("source_index", "region_kind", "source_offset", "source_size", "references")):
            raise NpcgenFormatError("record.known missing required provenance keys")
        if isinstance(known["source_index"], bool) or not isinstance(known["source_index"], int) or known["source_index"] < 0:
            raise NpcgenFormatError("invalid source_index")
        if not isinstance(known["region_kind"], str) or not known["region_kind"]:
            raise NpcgenFormatError("invalid region_kind")
        if any(isinstance(known[f], bool) or not isinstance(known[f], int) for f in ("source_offset", "source_size")) or known["source_offset"] < 0 or known["source_size"] < 1:
            raise NpcgenFormatError("invalid source_offset or source_size")
        refs = known["references"]
        if not isinstance(refs, dict) or refs.get("state") != "NOT_DECODED":
            raise NpcgenFormatError("references.state must be NOT_DECODED")
        if not isinstance(rec["unknown"], dict):
            raise NpcgenFormatError("record.unknown must be an object")
        if is_converted and rec.get("unknown_available") is not True:
            raise NpcgenFormatError("converted record requires unknown_available == True")


@dataclass(frozen=True)
class NpcgenSourceAuthorization:
    authorization_id: str
    path: str
    expected_sha256: str = NPCGEN_SOURCE_SHA256
    expected_size: int = NPCGEN_SOURCE_BYTES
    purpose: str = "TK-03-E06 NPCGen structural extraction and conversion"
    operations: tuple[str, ...] = ("read", "integrity-check", "structural-probe", "opaque-preservation", "convert")

    def validate(self) -> None:
        if not self.authorization_id or not Path(self.path).is_absolute():
            raise ValueError("authorization id and absolute source path are required")
        if self.expected_size != NPCGEN_SOURCE_BYTES or self.expected_sha256.casefold() != NPCGEN_SOURCE_SHA256:
            raise ValueError("authorization must retain the exact NPCGen source identity")
        required = {"read", "integrity-check", "structural-probe", "opaque-preservation", "convert"}
        if not required <= set(self.operations):
            raise ValueError("authorization must explicitly allow every E06 operation")

    def read_verified(self) -> bytes:
        self.validate()
        source = _safe_regular(Path(self.path))
        descriptor = os.open(source, os.O_RDONLY | getattr(os, "O_BINARY", 0))
        try:
            before = os.fstat(descriptor)
            if not stat.S_ISREG(before.st_mode) or before.st_size != self.expected_size:
                raise NpcgenSafetyError("source is not the expected regular file size")
            chunks: list[bytes] = []
            while True:
                chunk = os.read(descriptor, 1024 * 1024)
                if not chunk:
                    break
                chunks.append(chunk)
            data = b"".join(chunks)
            after = os.fstat(descriptor)
            if (before.st_ino, before.st_size) != (after.st_ino, after.st_size):
                raise NpcgenSafetyError("source changed while being read")
        finally:
            os.close(descriptor)
        _safe_regular(source)
        if _digest(data).casefold() != self.expected_sha256.casefold():
            raise NpcgenSafetyError("source hash does not match authorization")
        return data


@dataclass(frozen=True)
class NpcgenRegion:
    """A byte range whose boundary has separate structural evidence."""

    kind: str
    offset: int
    size: int
    index: int | None = None
    individually_delimited: bool = False
    evidence_state: str = "PROVEN"

    def as_dict(self) -> dict[str, Any]:
        return {
            "kind": self.kind,
            "offset": self.offset,
            "size": self.size,
            "index": self.index,
            "individually_delimited": self.individually_delimited,
            "evidence_state": self.evidence_state,
        }


class NpcgenExtractor:
    """Header probe, explicit-layout handler, and verified NPCGen v10 extractor."""

    @staticmethod
    def probe(data: bytes, authorization: NpcgenSourceAuthorization) -> dict[str, Any]:
        authorization.validate()
        if len(data) != NPCGEN_SOURCE_BYTES:
            raise NpcgenFormatError("unexpected npcgen.data byte length")
        values = struct.unpack_from("<IIIII", data, 0)
        if values[0] != NPCGEN_VERSION:
            raise NpcgenFormatError("unexpected npcgen.data version")
        observed = dict(zip(("version", *HISTORICAL_COUNTS.keys()), values))
        if {key: observed[key] for key in HISTORICAL_COUNTS} != HISTORICAL_COUNTS:
            raise NpcgenFormatError("header aggregate counts differ from the evidenced variant")
        return {
            "format": "npcgen.data",
            "format_variant": "PW-1.2.6-world-v10",
            "extractor_id": EXTRACTOR_ID,
            "extractor_version": EXTRACTOR_VERSION,
            "source_size": len(data),
            "source_sha256": _digest(data),
            "header": observed,
            "header_evidence": "PROVEN_DIRECT_LITTLE_ENDIAN_UINT32",
            "entry_layout": "V10_VERIFIED_CNPCGENMAN_LOAD",
            "limitations": list(V10_LIMITATIONS),
        }

    @staticmethod
    def coverage_map(source_size: int, regions: list[NpcgenRegion]) -> dict[str, Any]:
        if source_size <= 0 or not regions:
            raise NpcgenFormatError("a non-empty explicit layout is required")
        ordered = sorted(regions, key=lambda item: (item.offset, item.size, item.kind))
        cursor = 0
        map_regions: list[dict[str, Any]] = []
        for region in ordered:
            if not region.kind or region.offset < 0 or region.size <= 0 or region.offset + region.size > source_size:
                raise NpcgenFormatError("region is outside the source")
            if region.offset != cursor:
                raise NpcgenFormatError("layout has a gap or overlap; opaque bytes must be explicitly represented")
            if region.individually_delimited and region.index is None:
                raise NpcgenFormatError("individually delimited entry requires an index")
            map_regions.append(region.as_dict())
            cursor += region.size
        if cursor != source_size:
            raise NpcgenFormatError("layout does not cover every source byte")
        return {
            "source_size": source_size,
            "covered": cursor,
            "uncovered": 0,
            "overlaps": 0,
            "regions": map_regions,
            "classification": "STRUCTURAL_ONLY",
        }

    def extract(
        self,
        authorization: NpcgenSourceAuthorization,
        store: PrivateRecordStore,
        regions: list[NpcgenRegion],
        *,
        record_indices: list[int] | None = None,
    ) -> dict[str, Any]:
        data = authorization.read_verified()
        identity = self.probe(data, authorization)
        coverage = self.coverage_map(len(data), regions)
        selected = None if record_indices is None else set(record_indices)
        records: list[dict[str, Any]] = []
        opaque: list[dict[str, Any]] = []
        for region in regions:
            raw = data[region.offset : region.offset + region.size]
            category = "npcgen_entry" if region.individually_delimited else "npcgen_opaque"
            index = region.index if region.index is not None else region.offset
            private = store.write_record(category, index, raw)
            descriptor = {
                "kind": region.kind,
                "source_offset": region.offset,
                "source_size": region.size,
                "bytes": private,
                "evidence_state": region.evidence_state,
            }
            if region.individually_delimited and (selected is None or region.index in selected):
                records.append(
                    {
                        "original_id": f"npcgen:{region.kind}:{region.index}",
                        "index": region.index,
                        "known": {
                            "source_index": region.index,
                            "region_kind": region.kind,
                            "source_offset": region.offset,
                            "source_size": region.size,
                            "references": {"state": "NOT_DECODED", "reason": "no proven target representation"},
                        },
                        "unknown": {"opaque_record": private, "record_bytes_preserved": True},
                    }
                )
            else:
                opaque.append(descriptor)
        result = {
            "source_scope": "investigative_ir",
            "format": "json-ir",
            "category": "npcgen_catalog",
            "classification": "PARTIAL",
            "source_identity": identity,
            "byte_coverage": coverage,
            "opaque_regions": opaque,
            "records": records,
            "limitations": identity["limitations"],
        }
        result["result_hash"] = sha256(result)
        return result

    @staticmethod
    def segment_v10_bytes(data: bytes) -> dict[str, Any]:
        """Strictly segment an NPCGen v10 buffer without reproducing gs loader fragilities."""
        total_size = len(data)
        if total_size < NPCGEN_HEADER_BYTES:
            raise NpcgenFormatError(f"truncated header: {total_size} < {NPCGEN_HEADER_BYTES}")

        dw_version, n_aigen, n_resarea, n_dyn, n_ctrl = struct.unpack_from("<Iiiii", data, 0)
        if dw_version != NPCGEN_VERSION:
            raise NpcgenFormatError(f"unsupported npcgen.data version {dw_version} != {NPCGEN_VERSION}")
        if n_aigen < 0 or n_resarea < 0 or n_dyn < 0 or n_ctrl < 0:
            raise NpcgenFormatError("negative main counter in header")

        min_floor = (
            NPCGEN_HEADER_BYTES
            + n_aigen * NPCGEN_AREA7_BYTES
            + n_resarea * NPCGEN_RESAREA7_BYTES
            + n_dyn * NPCGEN_DYNOBJ10_BYTES
            + n_ctrl * NPCGEN_CTRL8_BYTES
        )
        if min_floor > total_size:
            raise NpcgenFormatError(f"header counters require at least {min_floor} bytes > {total_size}")

        mv = memoryview(data)
        segments: list[dict[str, Any]] = [
            {
                "segment_type": "HEADER_V10",
                "deterministic_index": 0,
                "start_offset": 0,
                "size": NPCGEN_HEADER_BYTES,
                "end_offset": NPCGEN_HEADER_BYTES,
                "parent_index": None,
                "child_local_index": None,
                "sha256": _digest(bytes(mv[0:NPCGEN_HEADER_BYTES])),
            }
        ]

        pos = NPCGEN_HEADER_BYTES
        r1_start = pos
        fixed_after_r1 = (
            n_resarea * NPCGEN_RESAREA7_BYTES + n_dyn * NPCGEN_DYNOBJ10_BYTES + n_ctrl * NPCGEN_CTRL8_BYTES
        )
        total_g = 0
        g_min: int | None = None
        g_max: int | None = None
        r1_zero = 0

        for ai in range(n_aigen):
            rem_areas = (n_aigen - 1 - ai) * NPCGEN_AREA7_BYTES
            if pos + NPCGEN_AREA7_BYTES + rem_areas + fixed_after_r1 > total_size:
                raise NpcgenFormatError(f"truncated or extrapolated NPCGENFILEAREA7 at index {ai}")
            a_raw = bytes(mv[pos : pos + NPCGEN_AREA7_BYTES])
            num_gen = struct.unpack_from("<i", a_raw, 4)[0]
            if num_gen < 0:
                raise NpcgenFormatError(f"negative internal counter iNumGen={num_gen} at area {ai}")
            if pos + NPCGEN_AREA7_BYTES + num_gen * NPCGEN_AIGEN_BYTES + rem_areas + fixed_after_r1 > total_size:
                raise NpcgenFormatError(f"iNumGen={num_gen} at area {ai} exceeds remaining source capacity")
            area_seg_idx = len(segments)
            segments.append(
                {
                    "segment_type": "NPCGENFILEAREA7",
                    "deterministic_index": area_seg_idx,
                    "start_offset": pos,
                    "size": NPCGEN_AREA7_BYTES,
                    "end_offset": pos + NPCGEN_AREA7_BYTES,
                    "parent_index": None,
                    "child_local_index": None,
                    "sha256": _digest(a_raw),
                }
            )
            pos += NPCGEN_AREA7_BYTES
            total_g += num_gen
            if num_gen == 0:
                r1_zero += 1
            g_min = num_gen if g_min is None else min(g_min, num_gen)
            g_max = num_gen if g_max is None else max(g_max, num_gen)

            for cj in range(num_gen):
                c_raw = bytes(mv[pos : pos + NPCGEN_AIGEN_BYTES])
                segments.append(
                    {
                        "segment_type": "NPCGENFILEAIGEN",
                        "deterministic_index": len(segments),
                        "start_offset": pos,
                        "size": NPCGEN_AIGEN_BYTES,
                        "end_offset": pos + NPCGEN_AIGEN_BYTES,
                        "parent_index": area_seg_idx,
                        "child_local_index": cj,
                        "sha256": _digest(c_raw),
                    }
                )
                pos += NPCGEN_AIGEN_BYTES
        r1_end = pos

        r2_start = pos
        fixed_after_r2 = n_dyn * NPCGEN_DYNOBJ10_BYTES + n_ctrl * NPCGEN_CTRL8_BYTES
        total_r = 0
        r_min: int | None = None
        r_max: int | None = None
        r2_zero = 0

        for ri in range(n_resarea):
            rem_ra = (n_resarea - 1 - ri) * NPCGEN_RESAREA7_BYTES
            if pos + NPCGEN_RESAREA7_BYTES + rem_ra + fixed_after_r2 > total_size:
                raise NpcgenFormatError(f"truncated or extrapolated NPCGENFILERESAREA7 at index {ri}")
            ra_raw = bytes(mv[pos : pos + NPCGEN_RESAREA7_BYTES])
            num_res = struct.unpack_from("<i", ra_raw, 20)[0]
            if num_res < 0:
                raise NpcgenFormatError(f"negative internal counter iNumRes={num_res} at res_area {ri}")
            if pos + NPCGEN_RESAREA7_BYTES + num_res * NPCGEN_RES_BYTES + rem_ra + fixed_after_r2 > total_size:
                raise NpcgenFormatError(f"iNumRes={num_res} at res_area {ri} exceeds remaining source capacity")
            ra_seg_idx = len(segments)
            segments.append(
                {
                    "segment_type": "NPCGENFILERESAREA7",
                    "deterministic_index": ra_seg_idx,
                    "start_offset": pos,
                    "size": NPCGEN_RESAREA7_BYTES,
                    "end_offset": pos + NPCGEN_RESAREA7_BYTES,
                    "parent_index": None,
                    "child_local_index": None,
                    "sha256": _digest(ra_raw),
                }
            )
            pos += NPCGEN_RESAREA7_BYTES
            total_r += num_res
            if num_res == 0:
                r2_zero += 1
            r_min = num_res if r_min is None else min(r_min, num_res)
            r_max = num_res if r_max is None else max(r_max, num_res)

            for cj in range(num_res):
                rc_raw = bytes(mv[pos : pos + NPCGEN_RES_BYTES])
                segments.append(
                    {
                        "segment_type": "NPCGENFILERES",
                        "deterministic_index": len(segments),
                        "start_offset": pos,
                        "size": NPCGEN_RES_BYTES,
                        "end_offset": pos + NPCGEN_RES_BYTES,
                        "parent_index": ra_seg_idx,
                        "child_local_index": cj,
                        "sha256": _digest(rc_raw),
                    }
                )
                pos += NPCGEN_RES_BYTES
        r2_end = pos

        r3_start = pos
        fixed_after_r3 = n_ctrl * NPCGEN_CTRL8_BYTES
        for di in range(n_dyn):
            rem_d = (n_dyn - 1 - di) * NPCGEN_DYNOBJ10_BYTES
            if pos + NPCGEN_DYNOBJ10_BYTES + rem_d + fixed_after_r3 > total_size:
                raise NpcgenFormatError(f"truncated NPCGENFILEDYNOBJ10 at index {di}")
            d_raw = bytes(mv[pos : pos + NPCGEN_DYNOBJ10_BYTES])
            segments.append(
                {
                    "segment_type": "NPCGENFILEDYNOBJ10",
                    "deterministic_index": len(segments),
                    "start_offset": pos,
                    "size": NPCGEN_DYNOBJ10_BYTES,
                    "end_offset": pos + NPCGEN_DYNOBJ10_BYTES,
                    "parent_index": None,
                    "child_local_index": None,
                    "sha256": _digest(d_raw),
                }
            )
            pos += NPCGEN_DYNOBJ10_BYTES
        r3_end = pos

        r4_start = pos
        for ci in range(n_ctrl):
            rem_c = (n_ctrl - 1 - ci) * NPCGEN_CTRL8_BYTES
            if pos + NPCGEN_CTRL8_BYTES + rem_c > total_size:
                raise NpcgenFormatError(f"truncated NPCGENFILECTRL8 at index {ci}")
            ct_raw = bytes(mv[pos : pos + NPCGEN_CTRL8_BYTES])
            segments.append(
                {
                    "segment_type": "NPCGENFILECTRL8",
                    "deterministic_index": len(segments),
                    "start_offset": pos,
                    "size": NPCGEN_CTRL8_BYTES,
                    "end_offset": pos + NPCGEN_CTRL8_BYTES,
                    "parent_index": None,
                    "child_local_index": None,
                    "sha256": _digest(ct_raw),
                }
            )
            pos += NPCGEN_CTRL8_BYTES
        r4_end = pos

        residual = total_size - pos
        if residual != 0:
            raise NpcgenFormatError(f"residual trailing bytes after Region 4: {residual}")

        summary = {
            "header": {
                "dwVersion": dw_version,
                "iNumAIGen": n_aigen,
                "iNumResArea": n_resarea,
                "iNumDynObj": n_dyn,
                "iNumNPCCtrl": n_ctrl,
            },
            "counts_by_type": {
                "HEADER_V10": 1,
                "NPCGENFILEAREA7": n_aigen,
                "NPCGENFILEAIGEN": total_g,
                "NPCGENFILERESAREA7": n_resarea,
                "NPCGENFILERES": total_r,
                "NPCGENFILEDYNOBJ10": n_dyn,
                "NPCGENFILECTRL8": n_ctrl,
                "total_segments": len(segments),
            },
            "child_stats": {
                "G_sum_iNumGen": total_g,
                "iNumGen_min": g_min,
                "iNumGen_max": g_max,
                "creature_areas_with_zero_children": r1_zero,
                "R_sum_iNumRes": total_r,
                "iNumRes_min": r_min,
                "iNumRes_max": r_max,
                "resource_areas_with_zero_children": r2_zero,
            },
            "regions": {
                "header": {"start": 0, "end": NPCGEN_HEADER_BYTES, "size": NPCGEN_HEADER_BYTES},
                "region1_creatures": {"start": r1_start, "end": r1_end, "size": r1_end - r1_start},
                "region2_resources": {"start": r2_start, "end": r2_end, "size": r2_end - r2_start},
                "region3_dynamics": {"start": r3_start, "end": r3_end, "size": r3_end - r3_start},
                "region4_controllers": {"start": r4_start, "end": r4_end, "size": r4_end - r4_start},
            },
            "final_cursor": pos,
            "total_size": total_size,
            "residual_bytes": residual,
        }
        r1v_canonical = json.dumps({"summary": summary, "segments": segments}, sort_keys=True, separators=(",", ":")).encode("utf-8")
        return {
            "summary": summary,
            "segments": segments,
            "r1v_manifest_sha256": _digest(r1v_canonical),
        }

    def probe_v10(self, authorization: NpcgenSourceAuthorization) -> dict[str, Any]:
        """Official E06-P2 structural revalidation on the allow-listed source."""
        data = authorization.read_verified()
        identity = self.probe(data, authorization)
        seg = self.segment_v10_bytes(data)
        return {
            "source_identity": identity,
            "summary": seg["summary"],
            "r1v_manifest_sha256": seg["r1v_manifest_sha256"],
        }

    @staticmethod
    def select_pilot_indices_v10(segments: list[dict[str, Any]], max_records: int = 10) -> dict[str, Any]:
        """Select deterministic <= max_records pilot covering all 4 regions, 0-child and multi-child areas with full hierarchies."""
        children_by_parent: dict[int, list[int]] = {}
        for s in segments:
            p = s["parent_index"]
            if p is not None:
                children_by_parent.setdefault(p, []).append(s["deterministic_index"])

        r1_zero: int | None = None
        r1_one: int | None = None
        r1_multi_candidates: list[tuple[int, int]] = []  # (child_count, seg_idx)
        r2_zero: int | None = None
        r2_one: int | None = None
        r2_multi_candidates: list[tuple[int, int]] = []
        r3_first: int | None = None
        r4_first: int | None = None

        for s in segments:
            idx = s["deterministic_index"]
            st = s["segment_type"]
            if st == "NPCGENFILEAREA7":
                ch = children_by_parent.get(idx, [])
                if len(ch) == 0 and r1_zero is None:
                    r1_zero = idx
                elif len(ch) == 1 and r1_one is None:
                    r1_one = idx
                elif len(ch) >= 2:
                    r1_multi_candidates.append((len(ch), idx))
            elif st == "NPCGENFILERESAREA7":
                ch = children_by_parent.get(idx, [])
                if len(ch) == 0 and r2_zero is None:
                    r2_zero = idx
                elif len(ch) == 1 and r2_one is None:
                    r2_one = idx
                elif len(ch) >= 2:
                    r2_multi_candidates.append((len(ch), idx))
            elif st == "NPCGENFILEDYNOBJ10" and r3_first is None:
                r3_first = idx
            elif st == "NPCGENFILECTRL8" and r4_first is None:
                r4_first = idx

        if r3_first is None or r4_first is None:
            raise NpcgenFormatError("source lacks dynamic object or controller regions required for pilot")
        if (r1_zero is None and r1_one is None and not r1_multi_candidates) or (
            r2_zero is None and r2_one is None and not r2_multi_candidates
        ):
            raise NpcgenFormatError("source lacks creature or resource region areas required for pilot")
        if (r1_zero is None and r2_zero is None) or (not r1_multi_candidates and not r2_multi_candidates):
            raise NpcgenFormatError("source lacks zero-child or multi-child areas required for pilot")

        r1_multi_candidates.sort()
        r2_multi_candidates.sort()
        r1_cnt, r1_multi = r1_multi_candidates[0] if r1_multi_candidates else (None, None)
        r2_cnt, r2_multi = r2_multi_candidates[0] if r2_multi_candidates else (None, None)

        def _area_with_children(area_idx: int | None) -> list[int]:
            if area_idx is None:
                return []
            return [area_idx, *children_by_parent.get(area_idx, [])]

        p1_min_records: int | None = None
        p1_reason: str | None = None
        candidates: list[tuple[str, list[int], dict[str, Any]]] = []

        # Priority 1: Both creature & resource zero-child AND multi-child areas + R3 + R4
        if r1_zero is not None and r1_multi is not None and r2_zero is not None and r2_multi is not None:
            p1_list = sorted(
                set(
                    [r1_zero, *_area_with_children(r1_multi), r2_zero, *_area_with_children(r2_multi), r3_first, r4_first]
                )
            )
            p1_min_records = len(p1_list)
            if p1_min_records <= max_records:
                candidates.append(
                    (
                        "priority_1_full_4_areas",
                        p1_list,
                        {
                            "r1_zero_child_area": r1_zero,
                            "r1_multi_child_area": r1_multi,
                            "r1_multi_children": children_by_parent[r1_multi],
                            "r2_zero_child_area": r2_zero,
                            "r2_multi_child_area": r2_multi,
                            "r2_multi_children": children_by_parent[r2_multi],
                            "r3_first_dynobj": r3_first,
                            "r4_first_controller": r4_first,
                        },
                    )
                )
            else:
                p1_reason = (
                    f"simultaneous R1(0)+R1(>={r1_cnt})+R2(0)+R2(>={r2_cnt})+R3+R4 requires "
                    f"{p1_min_records} records > limit {max_records} "
                    f"(min R1 multi-child={r1_cnt}, min R2 multi-child={r2_cnt})"
                )
        else:
            p1_reason = "not all four of R1(0), R1(>=2), R2(0), R2(>=2) exist simultaneously"

        # Priority 2: Multi-child hierarchies in BOTH R1 and R2 + zero-child area + R3 + R4 (covers all 6 structural types)
        if r1_multi is not None and r2_multi is not None:
            if r1_zero is not None:
                p2a = sorted(
                    set([r1_zero, *_area_with_children(r1_multi), *_area_with_children(r2_multi), r3_first, r4_first])
                )
                if len(p2a) <= max_records:
                    candidates.append(
                        (
                            "priority_2_both_multi_plus_r1_zero",
                            p2a,
                            {
                                "r1_zero_child_area": r1_zero,
                                "r1_multi_child_area": r1_multi,
                                "r1_multi_children": children_by_parent[r1_multi],
                                "r2_zero_child_area": None,
                                "r2_multi_child_area": r2_multi,
                                "r2_multi_children": children_by_parent[r2_multi],
                                "r3_first_dynobj": r3_first,
                                "r4_first_controller": r4_first,
                            },
                        )
                    )
            if r2_zero is not None:
                p2b = sorted(
                    set([*_area_with_children(r1_multi), r2_zero, *_area_with_children(r2_multi), r3_first, r4_first])
                )
                if len(p2b) <= max_records:
                    candidates.append(
                        (
                            "priority_2_both_multi_plus_r2_zero",
                            p2b,
                            {
                                "r1_zero_child_area": None,
                                "r1_multi_child_area": r1_multi,
                                "r1_multi_children": children_by_parent[r1_multi],
                                "r2_zero_child_area": r2_zero,
                                "r2_multi_child_area": r2_multi,
                                "r2_multi_children": children_by_parent[r2_multi],
                                "r3_first_dynobj": r3_first,
                                "r4_first_controller": r4_first,
                            },
                        )
                    )

        # Priority 3: Zero-child in BOTH R1 and R2 + multi-child in one + 1-child in other + R3 + R4 (covers all 6 structural types)
        if r1_zero is not None and r2_zero is not None:
            if r1_multi is not None and r2_one is not None:
                p3a = sorted(
                    set([r1_zero, *_area_with_children(r1_multi), r2_zero, *_area_with_children(r2_one), r3_first, r4_first])
                )
                if len(p3a) <= max_records:
                    candidates.append(
                        (
                            "priority_3_both_zero_r1_multi_r2_single",
                            p3a,
                            {
                                "r1_zero_child_area": r1_zero,
                                "r1_multi_child_area": r1_multi,
                                "r1_multi_children": children_by_parent[r1_multi],
                                "r2_zero_child_area": r2_zero,
                                "r2_single_child_area": r2_one,
                                "r2_single_children": children_by_parent[r2_one],
                                "r3_first_dynobj": r3_first,
                                "r4_first_controller": r4_first,
                            },
                        )
                    )
            if r2_multi is not None and r1_one is not None:
                p3b = sorted(
                    set([r1_zero, *_area_with_children(r1_one), r2_zero, *_area_with_children(r2_multi), r3_first, r4_first])
                )
                if len(p3b) <= max_records:
                    candidates.append(
                        (
                            "priority_3_both_zero_r2_multi_r1_single",
                            p3b,
                            {
                                "r1_zero_child_area": r1_zero,
                                "r1_single_child_area": r1_one,
                                "r1_single_children": children_by_parent[r1_one],
                                "r2_zero_child_area": r2_zero,
                                "r2_multi_child_area": r2_multi,
                                "r2_multi_children": children_by_parent[r2_multi],
                                "r3_first_dynobj": r3_first,
                                "r4_first_controller": r4_first,
                            },
                        )
                    )

        # Priority 4: Minimal mandatory coverage across all 4 regions (1 multi-child region + 1 zero-child other region + R3 + R4)
        if r1_multi is not None and r2_zero is not None:
            p4a = sorted(set([*_area_with_children(r1_multi), r2_zero, r3_first, r4_first]))
            if len(p4a) <= max_records:
                candidates.append(
                    (
                        "priority_4_r1_multi_r2_zero",
                        p4a,
                        {
                            "r1_zero_child_area": None,
                            "r1_multi_child_area": r1_multi,
                            "r1_multi_children": children_by_parent[r1_multi],
                            "r2_zero_child_area": r2_zero,
                            "r2_multi_child_area": None,
                            "r2_multi_children": [],
                            "r3_first_dynobj": r3_first,
                            "r4_first_controller": r4_first,
                        },
                    )
                )
        if r1_zero is not None and r2_multi is not None:
            p4b = sorted(set([r1_zero, *_area_with_children(r2_multi), r3_first, r4_first]))
            if len(p4b) <= max_records:
                candidates.append(
                    (
                        "priority_4_r1_zero_r2_multi",
                        p4b,
                        {
                            "r1_zero_child_area": r1_zero,
                            "r1_multi_child_area": None,
                            "r1_multi_children": [],
                            "r2_zero_child_area": None,
                            "r2_multi_child_area": r2_multi,
                            "r2_multi_children": children_by_parent[r2_multi],
                            "r3_first_dynobj": r3_first,
                            "r4_first_controller": r4_first,
                        },
                    )
                )

        if not candidates:
            raise NpcgenFormatError(
                f"no compatible complete-hierarchy pilot combination fits within limit {max_records} "
                f"(priority_1_min_records={p1_min_records})"
            )

        tier, chosen_sorted, role_map = candidates[0]
        return {
            "selected_segment_indices": chosen_sorted,
            "selected_count": len(chosen_sorted),
            "criteria": {
                "selected_tier": tier,
                "priority_1_full_4_areas_feasible": tier == "priority_1_full_4_areas",
                "priority_1_min_records": p1_min_records,
                "priority_1_infeasibility_reason": None if tier == "priority_1_full_4_areas" else p1_reason,
                **role_map,
            },
        }

    @staticmethod
    def _validate_selected_hierarchy(segments: list[dict[str, Any]], selected: set[int]) -> None:
        if not selected:
            raise ValueError("selected_segment_indices must be non-empty")
        max_idx = len(segments) - 1
        if 0 in selected or any(not isinstance(i, int) or isinstance(i, bool) or i < 1 or i > max_idx for i in selected):
            raise ValueError("selected_segment_indices must reference structural records 1..N only")
        children_by_parent: dict[int, list[int]] = {}
        for s in segments:
            if s["parent_index"] is not None:
                children_by_parent.setdefault(s["parent_index"], []).append(s["deterministic_index"])
        for idx in selected:
            seg = segments[idx]
            st = seg["segment_type"]
            if st in {"NPCGENFILEAREA7", "NPCGENFILERESAREA7"}:
                missing = [c for c in children_by_parent.get(idx, []) if c not in selected]
                if missing:
                    raise NpcgenFormatError(f"partial child selection forbidden for parent segment {idx}")
            elif st in {"NPCGENFILEAIGEN", "NPCGENFILERES"}:
                parent = seg["parent_index"]
                if parent is None or parent not in selected:
                    raise NpcgenFormatError(f"orphan child selection forbidden for segment {idx}")
                missing = [c for c in children_by_parent.get(parent, []) if c not in selected]
                if missing:
                    raise NpcgenFormatError(f"partial sibling selection forbidden under parent {parent}")

    def extract_v10_bytes(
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
        seg_result = self.segment_v10_bytes(data)
        segments = seg_result["segments"]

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

        children_by_parent: dict[int, list[int]] = {}
        for s in segments:
            if s["parent_index"] is not None:
                children_by_parent.setdefault(s["parent_index"], []).append(s["deterministic_index"])

        mv = memoryview(data)
        seg_dir = store_root / "segments"
        _ensure_safe_store_dir(seg_dir)

        # Persist 20-byte header privately
        hdr_bytes = bytes(mv[0:NPCGEN_HEADER_BYTES])
        hdr_rel = "segments/header_v10.bin"
        _atomic_write_bytes(store_root / hdr_rel, hdr_bytes)
        header_artifact = {
            "private_reference": hdr_rel,
            "record_sha256": segments[0]["sha256"],
            "record_size": NPCGEN_HEADER_BYTES,
            "source_offset": 0,
            "end_offset": NPCGEN_HEADER_BYTES,
        }

        # Persist selected structural record bytes in an atomic indexed private pack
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

                fields = decode_v10_record_fields(st_type, raw)
                child_indices = children_by_parent.get(seg_idx, [])
                hierarchy = {
                    "role": "parent" if st_type in {"NPCGENFILEAREA7", "NPCGENFILERESAREA7"} else ("child" if seg["parent_index"] is not None else "standalone"),
                    "parent_segment_index": seg["parent_index"],
                    "child_local_index": seg["child_local_index"],
                    "expected_child_count": len(child_indices) if st_type in {"NPCGENFILEAREA7", "NPCGENFILERESAREA7"} else 0,
                }
                orig_id = f"npcgen:{st_type}:{seg_idx:06d}"
                records.append(
                    {
                        "original_id": orig_id,
                        "index": seg_idx,
                        "known": {
                            "layout_version": NPCGEN_VERSION,
                            "structural_type": st_type,
                            "segment_index": seg_idx,
                            "source_index": seg_idx,
                            "region_kind": V10_REGION_KIND_MAP[st_type],
                            "source_offset": st_off,
                            "source_size": st_sz,
                            "end_offset": st_end,
                            "segment_sha256": seg["sha256"],
                            "hierarchy": hierarchy,
                            "fields": fields,
                            "references": {
                                "state": "NOT_DECODED",
                                "reason": "numeric equality is not a proven external reference; MONSTER_TYPE <-> MONSTER_ESSENCE remains NOT_DECODED",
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
            "category": "npcgen_catalog",
            "classification": "PARTIAL",
            "extractor_id": EXTRACTOR_ID,
            "extractor_version": EXTRACTOR_VERSION,
            "full_expansion": is_full,
            "source_sha256": _digest(data),
            "source_size": len(data),
            "summary": seg_result["summary"],
            "r1v_manifest_sha256": seg_result["r1v_manifest_sha256"],
            "header_segment": header_artifact,
            "records": records,
            "limitations": list(V10_LIMITATIONS),
        }
        extraction["result_hash"] = sha256(extraction)
        validate_npcgen_schema(extraction)
        return extraction

    def extract_v10(
        self,
        authorization: NpcgenSourceAuthorization,
        store: PrivateRecordStore,
        *,
        selected_segment_indices: list[int] | None = None,
    ) -> dict[str, Any]:
        data = authorization.read_verified()
        self.probe(data, authorization)
        return self.extract_v10_bytes(
            data,
            store,
            selected_segment_indices=selected_segment_indices,
            source_scope="investigative_ir",
        )

    @staticmethod
    def reconstruct_from_extracted(extraction: dict[str, Any], store: PrivateRecordStore) -> bytes:
        """Mechanism A: reconstruct bytes purely from extracted raw segments without reading original source."""
        store_root = _ensure_safe_store_dir(store.root)
        hdr = extraction.get("header_segment")
        if not isinstance(hdr, dict):
            raise NpcgenFormatError("missing header_segment metadata")
        hdr_path = store_root / hdr["private_reference"]
        if not hdr_path.is_file():
            raise NpcgenFormatError("missing private header binary")
        hdr_bytes = hdr_path.read_bytes()
        if len(hdr_bytes) != hdr["record_size"] or _digest(hdr_bytes) != hdr["record_sha256"]:
            raise NpcgenFormatError("corrupted private header binary")

        records = extraction.get("records")
        if not isinstance(records, list):
            raise NpcgenFormatError("missing extracted records")

        pack_cache: dict[str, bytes] = {}
        chunks: list[bytes] = []
        is_full = bool(extraction.get("full_expansion"))
        if is_full:
            chunks.append(hdr_bytes)
            expected_cursor = NPCGEN_HEADER_BYTES
        else:
            expected_cursor = -1

        for rec in records:
            known = rec["known"]
            opaque = rec["unknown"]["opaque_record"]
            pack_rel = opaque["pack_reference"]
            if pack_rel not in pack_cache:
                pp = store_root / pack_rel
                if not pp.is_file():
                    raise NpcgenFormatError(f"missing private segment pack {pack_rel}")
                pack_cache[pack_rel] = pp.read_bytes()
            pbuf = pack_cache[pack_rel]
            poff = opaque["pack_offset"]
            psz = opaque["record_size"]
            if poff < 0 or psz <= 0 or poff + psz > len(pbuf):
                raise NpcgenFormatError("out-of-bounds pack slice in extracted record")
            piece = pbuf[poff : poff + psz]
            if _digest(piece) != opaque["record_sha256"] or _digest(piece) != known["segment_sha256"]:
                raise NpcgenFormatError("corrupted segment bytes detected during Reconstruction A")
            if is_full:
                if known["source_offset"] != expected_cursor or known["source_size"] != psz:
                    raise NpcgenFormatError("gap or overlap detected during full Reconstruction A")
                expected_cursor += psz
            chunks.append(piece)

        rebuilt = b"".join(chunks)
        if is_full:
            if len(rebuilt) != extraction["source_size"] or _digest(rebuilt) != extraction["source_sha256"]:
                raise NpcgenFormatError("full Reconstruction A size or SHA-256 mismatch")
        return rebuilt

    @staticmethod
    def conversion_source(extraction: dict[str, Any]) -> dict[str, Any]:
        return {key: extraction[key] for key in ("source_scope", "format", "category", "classification", "limitations", "records")}
