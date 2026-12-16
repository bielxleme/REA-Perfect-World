"""Evidence-bound, read-only structural extraction for PW 1.2.6 ``extra_drops.sev`` (v1).

The serialized order was recovered statically from ``load_extra_drop_tables``
(``extra_drop_table.cpp``; DWARF2 ``EXTRADROPTABLE``), never by executing the
server.  Probabilities stay as raw little-endian float32 bits, names stay opaque
and no monster or item relation is inferred.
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

from toolkit.extraction.elements import PrivateRecordStore, _is_reparse

EXTRACTOR_ID = "tk03.extradrops-selective"
EXTRACTOR_VERSION = "0.1.0"
EXTRADROPS_SOURCE_BYTES = 39_352
EXTRADROPS_SOURCE_SHA256 = "d1035f273e6f1998d96a1fb131ee12c7ed63f3c9cda57c055d0cbff5a063a768"
EXTRADROPS_VERSION = 1
EXTRADROPS_HISTORICAL_TABLES = 15
HEADER_BYTES = 8
DROP_SLOTS = 256
SLOT_BYTES = 8
NAME_BYTES = 128
NUM_PROBABILITIES = 8
TABLE_FIXED_BYTES = 4 + DROP_SLOTS * SLOT_BYTES + NAME_BYTES + 4 + NUM_PROBABILITIES * 4  # 2216
TYPE_LABELS = {1: "EDT_TYPE_REPLACE", 2: "EDT_TYPE_ADDON"}

EXTRADROPS_LIMITATIONS = [
    "monster and item identifiers are raw values; external references remain NOT_DECODED",
    "table names are opaque 128-byte buffers (encoding = UNKNOWN); no text is extracted",
    "probabilities are preserved as raw float32 bits and are never normalized or renormalized",
    "runtime drop behaviour (REPLACE/ADDON application, random selection) is not implemented or tested",
]


class ExtraDropsFormatError(RuntimeError):
    """The source or an asserted extra_drops.sev v1 structure violates the recovered layout."""


class ExtraDropsSafetyError(ExtraDropsFormatError):
    """The allow-listed source or private store failed a safety or hash check."""


def _digest(data: bytes | memoryview) -> str:
    return hashlib.sha256(data).hexdigest()


def float32_field(raw: bytes) -> dict[str, Any]:
    """Raw bits are authoritative; ``value`` is null for NaN and infinities."""
    value = struct.unpack("<f", raw)[0]
    return {"raw_hex": raw.hex(), "value": value if math.isfinite(value) else None}


def segment_bytes(data: bytes) -> dict[str, Any]:
    """Split the whole file into header and table segments, requiring exact EOF."""
    if len(data) < HEADER_BYTES:
        raise ExtraDropsFormatError("truncated header")
    version, count = struct.unpack_from("<II", data, 0)
    if version != EXTRADROPS_VERSION:
        raise ExtraDropsFormatError(f"unsupported version {version}")
    if count > (len(data) - HEADER_BYTES) // TABLE_FIXED_BYTES:
        raise ExtraDropsFormatError(f"table count {count} exceeds the source size")
    position, tables = HEADER_BYTES, []
    for ordinal in range(count):
        if position + 4 > len(data):
            raise ExtraDropsFormatError(f"truncated table {ordinal}")
        monsters = struct.unpack_from("<I", data, position)[0]
        size = TABLE_FIXED_BYTES + 4 * monsters
        if position + size > len(data):
            raise ExtraDropsFormatError(f"truncated table {ordinal} (monster count {monsters})")
        drops = 4 + 4 * monsters
        name = drops + DROP_SLOTS * SLOT_BYTES
        spans = [("monster_count", 0, 4), ("monster_ids", 4, 4 * monsters),
                 ("drop_items", drops, DROP_SLOTS * SLOT_BYTES), ("name", name, NAME_BYTES),
                 ("type", name + NAME_BYTES, 4),
                 ("drop_num_probability", name + NAME_BYTES + 4, 4 * NUM_PROBABILITIES)]
        tables.append({"ordinal": ordinal, "offset": position, "size": size, "monster_count": monsters,
                       "sha256": _digest(data[position:position + size]),
                       "spans": [{"name": n, "rel_offset": o, "byte_length": s} for n, o, s in spans]})
        position += size
    if position != len(data):
        raise ExtraDropsFormatError(f"residual bytes after last table: {len(data) - position}")
    return {"version": version, "table_count": count, "tables": tables,
            "header_size": HEADER_BYTES, "residual_bytes": 0, "covered_bytes": position}


def decode_table(raw: bytes) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Decode one table segment into its fields and its populated drop slots."""
    monsters = struct.unpack_from("<I", raw, 0)[0]
    if len(raw) != TABLE_FIXED_BYTES + 4 * monsters:
        raise ExtraDropsFormatError("table segment size disagrees with its monster count")
    drops = 4 + 4 * monsters
    entries = []
    for slot in range(DROP_SLOTS):
        cell = raw[drops + slot * SLOT_BYTES:drops + (slot + 1) * SLOT_BYTES]
        if cell != bytes(SLOT_BYTES):  # an all-zero slot is unused capacity, not a record
            entries.append({"slot": slot, "item_id_raw_u32": struct.unpack_from("<I", cell)[0],
                            "probability": float32_field(cell[4:])})
    name_at = drops + DROP_SLOTS * SLOT_BYTES
    kind = struct.unpack_from("<I", raw, name_at + NAME_BYTES)[0]
    tail = name_at + NAME_BYTES + 4
    fields = {
        "monster_count": monsters,
        "monster_ids_raw_u32": list(struct.unpack_from(f"<{monsters}I", raw, 4)),
        "name": {"encoding": "UNKNOWN", "byte_length": NAME_BYTES,
                 "sha256": _digest(raw[name_at:name_at + NAME_BYTES])},
        "type_raw_u32": kind,
        "type_label": TYPE_LABELS.get(kind),
        "drop_num_probability": [float32_field(raw[tail + 4 * i:tail + 4 * i + 4])
                                 for i in range(NUM_PROBABILITIES)],
        "populated_drop_slots": len(entries),
        "empty_drop_slots": DROP_SLOTS - len(entries),
    }
    return fields, entries


def encode_table(fields: dict[str, Any], entries: list[dict[str, Any]], name: bytes) -> bytes:
    """Rebuild a table from decoded IR fields plus the opaque name bytes."""
    try:
        monsters = fields["monster_ids_raw_u32"]
        if len(monsters) != fields["monster_count"] or _digest(name) != fields["name"]["sha256"]:
            raise ExtraDropsFormatError("monster count or opaque name disagrees with the IR")
        slots = bytearray(DROP_SLOTS * SLOT_BYTES)
        previous = -1
        for entry in entries:
            slot = entry["slot"]
            if not previous < slot < DROP_SLOTS:
                raise ExtraDropsFormatError("drop slots must be unique, ordered and in range")
            previous = slot
            cell = struct.pack("<I", entry["item_id_raw_u32"]) + bytes.fromhex(entry["probability"]["raw_hex"])
            slots[slot * SLOT_BYTES:(slot + 1) * SLOT_BYTES] = cell
        probabilities = b"".join(bytes.fromhex(p["raw_hex"]) for p in fields["drop_num_probability"])
        rebuilt = b"".join((struct.pack(f"<I{len(monsters)}I", len(monsters), *monsters), bytes(slots), name,
                            struct.pack("<I", fields["type_raw_u32"]), probabilities))
    except (KeyError, TypeError, ValueError, struct.error) as error:
        raise ExtraDropsFormatError(f"invalid table fields: {error}") from error
    if len(rebuilt) != TABLE_FIXED_BYTES + 4 * len(monsters):
        raise ExtraDropsFormatError("rebuilt table has an unexpected size")
    return rebuilt


def select_pilot_tables(data: bytes, limit: int = 10) -> list[int]:
    """Deterministic coverage: endpoints, extremes, each type, then file order."""
    tables = segment_bytes(data)["tables"]
    if not tables:
        return []
    decoded = [decode_table(data[t["offset"]:t["offset"] + t["size"]])[0] for t in tables]
    order = range(len(tables))
    picks = [0, len(tables) - 1]
    for key in ("monster_count", "populated_drop_slots"):
        picks += [min(order, key=lambda i: (decoded[i][key], i)), max(order, key=lambda i: (decoded[i][key], -i))]
    picks += [next(i for i in order if decoded[i]["type_raw_u32"] == kind)
              for kind in sorted({d["type_raw_u32"] for d in decoded})]
    picks += list(order)
    return sorted(list(dict.fromkeys(picks))[:limit])


_TYPES = {"object": dict, "array": list, "string": str, "integer": int, "number": (int, float), "null": type(None)}


def _check(value: Any, rule: dict[str, Any], root: dict[str, Any], where: str) -> None:
    """Interpreter for the JSON Schema subset used by the catalog (not an independent validator)."""
    if "$ref" in rule:
        _check(value, root["$defs"][rule["$ref"].rsplit("/", 1)[-1]], root, where)
        return
    if "oneOf" in rule:
        matches = 0
        for option in rule["oneOf"]:
            try:
                _check(value, option, root, where)
                matches += 1
            except ExtraDropsFormatError:
                pass
        if matches != 1:
            raise ExtraDropsFormatError(f"schema: {where} matches {matches} variants")
    kinds = rule.get("type")
    if kinds is not None:
        kinds = [kinds] if isinstance(kinds, str) else kinds
        if isinstance(value, bool) or not any(isinstance(value, _TYPES[k]) for k in kinds):
            raise ExtraDropsFormatError(f"schema: {where} has the wrong type")
    if "const" in rule and value != rule["const"]:
        raise ExtraDropsFormatError(f"schema: {where} differs from its constant")
    if "enum" in rule and value not in rule["enum"]:
        raise ExtraDropsFormatError(f"schema: {where} is outside its enumeration")
    if "pattern" in rule and isinstance(value, str) and not re.search(rule["pattern"], value):
        raise ExtraDropsFormatError(f"schema: {where} does not match its pattern")
    if isinstance(value, (int, float)):
        if value < rule.get("minimum", value) or value > rule.get("maximum", value):
            raise ExtraDropsFormatError(f"schema: {where} is out of range")
    if isinstance(value, dict):
        missing = [key for key in rule.get("required", []) if key not in value]
        if missing:
            raise ExtraDropsFormatError(f"schema: {where} is missing {missing}")
        for key, child in rule.get("properties", {}).items():
            if key in value:
                _check(value[key], child, root, f"{where}.{key}")
    if isinstance(value, list):
        if len(value) < rule.get("minItems", 0) or len(value) > rule.get("maxItems", len(value)):
            raise ExtraDropsFormatError(f"schema: {where} has the wrong length")
        if "items" in rule:
            for index, item in enumerate(value):
                _check(item, rule["items"], root, f"{where}[{index}]")


def schema_path() -> Path:
    return Path(__file__).resolve().parents[1] / "schemas" / "extra-drops-catalog-0.1.json"


def validate_extradrops_schema(document: dict[str, Any]) -> None:
    schema = json.loads(schema_path().read_text(encoding="utf-8"))
    _check(document, schema, schema, "document")


@dataclass(frozen=True)
class ExtraDropsSourceAuthorization:
    authorization_id: str
    path: str
    expected_size: int = EXTRADROPS_SOURCE_BYTES
    expected_sha256: str = EXTRADROPS_SOURCE_SHA256
    operations: tuple[str, ...] = ("read", "integrity-check", "structural-probe", "opaque-preservation", "convert")

    def read_verified(self) -> bytes:
        if not self.authorization_id or not Path(self.path).is_absolute():
            raise ValueError("authorization id and absolute source path are required")
        if self.expected_size != EXTRADROPS_SOURCE_BYTES or self.expected_sha256.casefold() != EXTRADROPS_SOURCE_SHA256:
            raise ValueError("authorization must retain the exact extra_drops.sev source identity")
        source = Path(self.path).absolute()
        if any(_is_reparse(item) for item in (source, *source.parents)) or not source.is_file():
            raise ExtraDropsSafetyError("source must be a regular file without links or reparse points")
        descriptor = os.open(source, os.O_RDONLY | getattr(os, "O_BINARY", 0))
        try:
            if not stat.S_ISREG(os.fstat(descriptor).st_mode):
                raise ExtraDropsSafetyError("source is not a regular file")
            data = os.read(descriptor, self.expected_size + 1)
        finally:
            os.close(descriptor)
        if len(data) != self.expected_size or _digest(data) != self.expected_sha256.casefold():
            raise ExtraDropsSafetyError("source size or SHA-256 does not match authorization")
        return data


def _write_private(root: Path, name: str, payload: bytes) -> None:
    root.mkdir(parents=True, exist_ok=True)
    if any(_is_reparse(item) for item in (root, *root.parents) if item.exists()):
        raise ExtraDropsSafetyError("private destination contains a link or reparse point")
    temporary = root / f".{name}.{uuid.uuid4().hex}.tmp"
    with temporary.open("xb") as stream:
        stream.write(payload)
        stream.flush()
        os.fsync(stream.fileno())
    os.replace(temporary, root / name)


class ExtraDropsExtractor:
    @staticmethod
    def extract_bytes(data: bytes, store: PrivateRecordStore, *, source_scope: str = "synthetic",
                      tables: list[int] | None = None) -> dict[str, Any]:
        layout = segment_bytes(data)
        chosen = list(range(layout["table_count"])) if tables is None else list(tables)
        if chosen != sorted(set(chosen)) or any(not 0 <= i < layout["table_count"] for i in chosen):
            raise ExtraDropsFormatError("table selection must be unique, ordered and in range")
        records: list[dict[str, Any]] = []
        pack = bytearray()

        def add(structural_type: str, original_id: str, ordinal: int, offset: int, size: int,
                pack_at: int, fields: dict[str, Any]) -> None:
            chunk_hash = _digest(bytes(pack[pack_at:pack_at + size]))
            records.append({
                "original_id": original_id, "index": len(records) + 1,
                "known": {"layout_version": EXTRADROPS_VERSION, "structural_type": structural_type,
                          "table_ordinal": ordinal, "source_offset": offset, "source_size": size,
                          "end_offset": offset + size, "segment_sha256": chunk_hash,
                          "references": {"state": "NOT_DECODED"}, "fields": fields},
                "unknown": {"record_bytes_preserved": True,
                            "opaque_record": {"pack_reference": "tables.pack", "pack_offset": pack_at,
                                              "record_size": size, "record_sha256": chunk_hash}},
            })

        for ordinal in chosen:
            segment = layout["tables"][ordinal]
            offset = segment["offset"]
            raw = data[offset:offset + segment["size"]]
            fields, entries = decode_table(raw)
            at = len(pack)
            pack += raw
            add("DROP_TABLE", f"extradrops:DROP_TABLE:{ordinal:04d}", ordinal, offset, segment["size"], at, fields)
            start = 4 + 4 * segment["monster_count"]
            for entry in entries:
                relative = start + entry["slot"] * SLOT_BYTES
                add("DROP_ENTRY", f"extradrops:DROP_ENTRY:{ordinal:04d}:{entry['slot']:03d}", ordinal,
                    offset + relative, SLOT_BYTES, at + relative, entry)
        _write_private(store.root, "header.bin", data[:HEADER_BYTES])
        _write_private(store.root, "tables.pack", bytes(pack))
        return {"source_scope": source_scope, "format": "json-ir", "category": "extra_drops_catalog",
                "classification": "PARTIAL", "limitations": list(EXTRADROPS_LIMITATIONS),
                "source": {"size": len(data), "sha256": _digest(data), "table_count": layout["table_count"],
                           "selected_tables": chosen},
                "records": records}

    @staticmethod
    def reconstruct_from_extracted(extraction: dict[str, Any], store: PrivateRecordStore) -> bytes:
        """Mechanism A: header (full runs only) followed by the preserved table segments."""
        pack = (store.root / "tables.pack").read_bytes()
        source = extraction["source"]
        full = source["selected_tables"] == list(range(source["table_count"]))
        chunks = [(store.root / "header.bin").read_bytes()] if full else []
        for record in extraction["records"]:
            if record["known"]["structural_type"] == "DROP_TABLE":
                opaque = record["unknown"]["opaque_record"]
                chunk = pack[opaque["pack_offset"]:opaque["pack_offset"] + opaque["record_size"]]
                if _digest(chunk) != opaque["record_sha256"]:
                    raise ExtraDropsSafetyError("preserved table segment failed its hash")
                chunks.append(chunk)
        rebuilt = b"".join(chunks)
        if full and (len(rebuilt) != source["size"] or _digest(rebuilt) != source["sha256"]):
            raise ExtraDropsSafetyError("full reconstruction A differs from the source identity")
        return rebuilt

    @staticmethod
    def conversion_source(extraction: dict[str, Any]) -> dict[str, Any]:
        return {key: extraction[key] for key in
                ("source_scope", "format", "category", "classification", "limitations", "records")}
