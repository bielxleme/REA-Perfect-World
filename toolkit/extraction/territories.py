"""Evidence-bound, read-only structural extraction for PW 1.2.6 ``precinct.sev`` and ``region.sev``.

Serialized order was recovered statically from ``CELPrecinctSet::Load`` /
``CELPrecinct::Load`` (``el_precinct.cpp``) and ``CELRegionSet::Load`` /
``CELRegion::Load`` / ``CELTransportBox::Load`` (``el_region.cpp``), never by
executing the server.  Only the observed file versions (precinct 6, region 5)
are accepted.  Units, axes, territorial rules and relations between the two
files are not inferred.
"""
from __future__ import annotations

import json
import os
import stat
import struct
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from toolkit.extraction.elements import PrivateRecordStore, _is_reparse
from toolkit.extraction.extradrops import ExtraDropsFormatError, _check, _digest, _write_private, float32_field

EXTRACTOR_VERSION = "0.1.0"
# record layout: (leading int32 field names, vector field names); vertex records append count x vec3
PRECINCT_INTS = ("priority_raw_i32", "dst_instance_id_raw_i32", "src_instance_id_raw_i32", "domain_id_raw_i32")
BOX_INTS = ("instance_id_raw_i32", "src_instance_id_raw_i32", "level_limit_raw_i32")
BOX_VECTORS = ("position", "extents", "target")
REGION_TAG, BOX_TAG = 0, 1
BOX_BYTES = 4 + 4 * len(BOX_INTS) + 12 * len(BOX_VECTORS)


@dataclass(frozen=True)
class SourceSpec:
    category: str
    file_name: str
    size: int
    sha256: str
    version: int
    header_bytes: int
    count_names: tuple[str, ...]
    record_types: tuple[str, ...]


SPECS = {
    "precinct": SourceSpec("precinct_catalog", "precinct.sev", 82_120,
                           "1c79b1e3cd2d67d6dc6bdf7c0240188b142b6f772afb585ffd44801a95ee7590",
                           6, 12, ("precinct_count",), ("PRECINCT",)),
    "region": SourceSpec("region_catalog", "region.sev", 12_676,
                         "08929c036929ae48875963bd51dcdf77351fed4fa5b75af0f01992f1500b55e5",
                         5, 16, ("region_count", "transport_box_count"), ("REGION", "TRANSBOX")),
}
ID_PREFIX = {"precinct": "precincts", "region": "regions"}

LIMITATIONS = [
    "vertices and vectors are raw float32 bits; spatial units and axis orientation are not asserted",
    "identifiers, priority and level limit are raw values; territorial rules and cross-file relations are NOT_DECODED",
    "bounding boxes and transport box indices computed by the loader are not serialized and not reproduced",
    "only precinct version 6 and region version 5 are accepted",
]


class TerritoryFormatError(RuntimeError):
    """The source or an asserted structure violates the recovered layout."""


class TerritorySafetyError(TerritoryFormatError):
    """The allow-listed source or private store failed a safety or hash check."""


def _vertex_count(data: bytes, position: int, head: int) -> int:
    """Read the vertex count at ``position`` and check that ``head + 12 * count`` fits."""
    if position + 4 > len(data):
        raise TerritoryFormatError(f"truncated record at offset {position}")
    count = struct.unpack_from("<I", data, position)[0]
    if position + head + 12 * count > len(data):
        raise TerritoryFormatError(f"truncated vertices at offset {position} (count {count})")
    return count


def parse_record(kind: str, data: bytes, position: int) -> tuple[str, int]:
    """Return (record type, serialized size) of the record starting at ``position``."""
    if kind == "precinct":
        head = 4 + 4 * len(PRECINCT_INTS) + 12  # point count, ints, city position
        return "PRECINCT", head + 12 * _vertex_count(data, position, head)
    if position + 4 > len(data):
        raise TerritoryFormatError(f"truncated record tag at offset {position}")
    tag = struct.unpack_from("<i", data, position)[0]
    if tag == REGION_TAG:
        return "REGION", 8 + 12 * _vertex_count(data, position + 4, 4)
    if tag == BOX_TAG:
        if position + 4 + BOX_BYTES - 4 > len(data):
            raise TerritoryFormatError(f"truncated transport box at offset {position}")
        return "TRANSBOX", BOX_BYTES
    raise TerritoryFormatError(f"unknown record tag {tag} at offset {position}")


def segment_bytes(kind: str, data: bytes) -> dict[str, Any]:
    """Split a whole file into header and records, requiring declared counts and exact EOF."""
    spec = SPECS[kind]
    if len(data) < spec.header_bytes:
        raise TerritoryFormatError("truncated header")
    values = struct.unpack_from(f"<{spec.header_bytes // 4}I", data, 0)
    version, counts, timestamp = values[0], values[1:-1], values[-1]
    if version != spec.version:
        raise TerritoryFormatError(f"unsupported {kind} version {version}")
    total = sum(counts)
    if total > (len(data) - spec.header_bytes) // 8:
        raise TerritoryFormatError(f"record count {total} exceeds the source size")
    position, records, seen = spec.header_bytes, [], dict.fromkeys(spec.record_types, 0)
    for ordinal in range(total):
        record_type, size = parse_record(kind, data, position)
        seen[record_type] += 1
        records.append({"ordinal": ordinal, "offset": position, "size": size, "type": record_type,
                        "sha256": _digest(data[position:position + size])})
        position += size
    if tuple(seen.values()) != counts:
        raise TerritoryFormatError("record types disagree with the declared counts")
    if position != len(data):
        raise TerritoryFormatError(f"residual bytes after last record: {len(data) - position}")
    return {"kind": kind, "version": version, "timestamp": timestamp,
            "counts": dict(zip(spec.count_names, counts)), "records": records,
            "residual_bytes": 0, "covered_bytes": position}


def _vector(raw: bytes, at: int) -> list[dict[str, Any]]:
    return [float32_field(raw[at + 4 * axis:at + 4 * axis + 4]) for axis in range(3)]


def decode_record(kind: str, raw: bytes) -> dict[str, Any]:
    record_type, size = parse_record(kind, raw, 0)
    if size != len(raw):
        raise TerritoryFormatError("record size disagrees with its counts")
    if record_type == "TRANSBOX":
        fields = dict(zip(BOX_INTS, struct.unpack_from("<3i", raw, 4)))
        fields.update({name: _vector(raw, 16 + 12 * index) for index, name in enumerate(BOX_VECTORS)})
        return fields
    if record_type == "REGION":
        count, start, fields = struct.unpack_from("<I", raw, 4)[0], 8, {}
    else:
        count, start = struct.unpack_from("<I", raw, 0)[0], 32
        fields = dict(zip(PRECINCT_INTS, struct.unpack_from("<4i", raw, 4)))
        fields["city_position"] = _vector(raw, 20)
    fields["vertex_count"] = count
    fields["vertices"] = [{"vertex_index": i, "position": _vector(raw, start + 12 * i)} for i in range(count)]
    return fields


def _raw_vector(vector: list[dict[str, Any]]) -> bytes:
    if len(vector) != 3:
        raise TerritoryFormatError("a vector requires three components")
    return b"".join(bytes.fromhex(component["raw_hex"]) for component in vector)


def encode_record(record_type: str, fields: dict[str, Any]) -> bytes:
    """Synthesize one record exclusively from decoded IR fields."""
    try:
        if record_type == "TRANSBOX":
            return struct.pack("<4i", BOX_TAG, *(fields[n] for n in BOX_INTS)) \
                + b"".join(_raw_vector(fields[n]) for n in BOX_VECTORS)
        vertices = fields["vertices"]
        if [v["vertex_index"] for v in vertices] != list(range(fields["vertex_count"])):
            raise TerritoryFormatError("vertices must be complete and ordered")
        body = b"".join(_raw_vector(v["position"]) for v in vertices)
        if record_type == "REGION":
            return struct.pack("<iI", REGION_TAG, len(vertices)) + body
        if record_type != "PRECINCT":
            raise TerritoryFormatError(f"unknown record type {record_type}")
        return struct.pack("<I4i", len(vertices), *(fields[n] for n in PRECINCT_INTS)) \
            + _raw_vector(fields["city_position"]) + body
    except (KeyError, TypeError, ValueError, struct.error) as error:
        raise TerritoryFormatError(f"invalid record fields: {error}") from error


def encode_header(kind: str, type_counts: dict[str, int], timestamp: int) -> bytes:
    spec = SPECS[kind]
    return struct.pack(f"<{spec.header_bytes // 4}I", spec.version,
                       *(type_counts.get(t, 0) for t in spec.record_types), timestamp)


def select_pilot_records(kind: str, data: bytes, limit: int = 10) -> list[int]:
    """Deterministic coverage: endpoints, per-type extremes, then file order."""
    records = segment_bytes(kind, data)["records"]
    if not records:
        return []
    picks = [0, len(records) - 1]
    for record_type in SPECS[kind].record_types:
        same = [r for r in records if r["type"] == record_type]
        if same:
            picks += [min(same, key=lambda r: (r["size"], r["ordinal"]))["ordinal"],
                      max(same, key=lambda r: (r["size"], -r["ordinal"]))["ordinal"]]
    picks += range(len(records))
    return sorted(list(dict.fromkeys(picks))[:limit])


def schema_path(kind: str) -> Path:
    return Path(__file__).resolve().parents[1] / "schemas" / f"{kind}-catalog-0.1.json"


def validate_territory_schema(kind: str, document: dict[str, Any]) -> None:
    schema = json.loads(schema_path(kind).read_text(encoding="utf-8"))
    try:
        _check(document, schema, schema, "document")
    except ExtraDropsFormatError as error:
        raise TerritoryFormatError(str(error)) from error


@dataclass(frozen=True)
class TerritorySourceAuthorization:
    authorization_id: str
    path: str
    kind: str

    def read_verified(self) -> bytes:
        """Read one allow-listed source, pinning size and SHA-256 from its spec."""
        spec = SPECS.get(self.kind)
        if spec is None or not self.authorization_id or not Path(self.path).is_absolute():
            raise ValueError("authorization id, known kind and absolute source path are required")
        source = Path(self.path).absolute()
        if any(_is_reparse(item) for item in (source, *source.parents)) or not source.is_file():
            raise TerritorySafetyError("source must be a regular file without links or reparse points")
        descriptor = os.open(source, os.O_RDONLY | getattr(os, "O_BINARY", 0))
        try:
            if not stat.S_ISREG(os.fstat(descriptor).st_mode):
                raise TerritorySafetyError("source is not a regular file")
            data = os.read(descriptor, spec.size + 1)
        finally:
            os.close(descriptor)
        if len(data) != spec.size or _digest(data) != spec.sha256:
            raise TerritorySafetyError("source size or SHA-256 does not match authorization")
        return data


class TerritoryExtractor:
    @staticmethod
    def extract_bytes(kind: str, data: bytes, store: PrivateRecordStore, *, source_scope: str = "synthetic",
                      records: list[int] | None = None) -> dict[str, Any]:
        spec = SPECS[kind]
        layout = segment_bytes(kind, data)
        total = len(layout["records"])
        chosen = list(range(total)) if records is None else list(records)
        if chosen != sorted(set(chosen)) or any(not 0 <= i < total for i in chosen):
            raise TerritoryFormatError("record selection must be unique, ordered and in range")
        output: list[dict[str, Any]] = []
        pack = bytearray()
        for ordinal in chosen:
            item = layout["records"][ordinal]
            offset, size = item["offset"], item["size"]
            raw = data[offset:offset + size]
            output.append({
                "original_id": f"{ID_PREFIX[kind]}:{item['type']}:{ordinal:04d}", "index": len(output) + 1,
                "known": {"layout_version": spec.version, "structural_type": item["type"], "record_ordinal": ordinal,
                          "source_offset": offset, "source_size": size, "end_offset": offset + size,
                          "segment_sha256": item["sha256"], "references": {"state": "NOT_DECODED"},
                          "fields": decode_record(kind, raw)},
                "unknown": {"record_bytes_preserved": True,
                            "opaque_record": {"pack_reference": f"{kind}.pack", "pack_offset": len(pack),
                                              "record_size": size, "record_sha256": item["sha256"]}},
            })
            pack += raw
        _write_private(store.root, "header.bin", data[:spec.header_bytes])
        _write_private(store.root, f"{kind}.pack", bytes(pack))
        return {"source_scope": source_scope, "format": "json-ir", "category": spec.category,
                "classification": "PARTIAL", "limitations": list(LIMITATIONS),
                "source": {"kind": kind, "size": len(data), "sha256": _digest(data), "record_count": total,
                           "timestamp_raw_u32": layout["timestamp"], "selected_records": chosen},
                "records": output}

    @staticmethod
    def reconstruct_from_extracted(extraction: dict[str, Any], store: PrivateRecordStore) -> bytes:
        """Mechanism A: header (full runs only) followed by the preserved record spans."""
        source = extraction["source"]
        pack = (store.root / f"{source['kind']}.pack").read_bytes()
        full = source["selected_records"] == list(range(source["record_count"]))
        chunks = [(store.root / "header.bin").read_bytes()] if full else []
        for record in extraction["records"]:
            opaque = record["unknown"]["opaque_record"]
            chunk = pack[opaque["pack_offset"]:opaque["pack_offset"] + opaque["record_size"]]
            if _digest(chunk) != opaque["record_sha256"]:
                raise TerritorySafetyError("preserved record failed its hash")
            chunks.append(chunk)
        rebuilt = b"".join(chunks)
        if full and (len(rebuilt) != source["size"] or _digest(rebuilt) != source["sha256"]):
            raise TerritorySafetyError("full reconstruction A differs from the source identity")
        return rebuilt

    @staticmethod
    def conversion_source(extraction: dict[str, Any]) -> dict[str, Any]:
        return {key: extraction[key] for key in
                ("source_scope", "format", "category", "classification", "limitations", "records")}
