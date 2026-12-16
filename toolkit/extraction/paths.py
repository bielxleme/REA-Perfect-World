"""Evidence-bound, read-only structural extraction for PW 1.2.6 ``path.sev`` (Bezier set v1).

The serialized order was recovered statically from ``CSevBezierMan::Load`` and
``CSevBezier::Load`` (``sevbezier.cpp``), never by executing the server.  Each
trajectory is one serialized Bezier with control points and segments.  Units,
axes, interpolation and any relation with NPCGen are not inferred.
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

EXTRACTOR_ID = "tk03.paths-selective"
EXTRACTOR_VERSION = "0.1.0"
PATHS_SOURCE_BYTES = 200_384
PATHS_SOURCE_SHA256 = "64f4c519a3e78978db0c6d222c3ce85c5fec624e7203cd14e2c29e91a89e77a4"
PATHS_FILE_VERSION = 1
HEADER_BYTES = 8
POINT_BYTES = 24
SEGMENT_BYTES = 36

PATHS_LIMITATIONS = [
    "coordinates are raw float32 bits; spatial units, axis orientation and interpolation are not asserted",
    "object_id, global_id and next_global_id are raw values; chaining and NPCGen iPathID relations are NOT_DECODED",
    "segment head and tail point indices are preserved and not used to reorder or validate geometry",
    "server waypoint sampling and movement behaviour are not implemented or tested",
]


class PathFormatError(RuntimeError):
    """The source or an asserted path.sev structure violates the recovered layout."""


class PathSafetyError(PathFormatError):
    """The allow-listed source or private store failed a safety or hash check."""


def _u32(data: bytes, position: int) -> int:
    if position + 4 > len(data):
        raise PathFormatError(f"truncated integer at offset {position}")
    return struct.unpack_from("<I", data, position)[0]


def parse_path(data: bytes, position: int) -> dict[str, Any]:
    """Return the layout of one serialized Bezier starting at ``position``."""
    start = position
    bezier_version = _u32(data, position)
    head = 16 if bezier_version > 1 else 8  # version, object id[, global id, next global id]
    point_count = _u32(data, start + head)
    points_at = start + head + 4
    segments_count_at = points_at + point_count * POINT_BYTES
    if segments_count_at > len(data):
        raise PathFormatError(f"truncated control points at offset {points_at} (count {point_count})")
    segment_count = _u32(data, segments_count_at)
    end = segments_count_at + 4 + segment_count * SEGMENT_BYTES
    if end > len(data):
        raise PathFormatError(f"truncated segments at offset {segments_count_at} (count {segment_count})")
    return {"offset": start, "size": end - start, "head_size": head, "bezier_version": bezier_version,
            "point_count": point_count, "segment_count": segment_count,
            "points_offset": points_at, "segments_offset": segments_count_at + 4,
            "sha256": _digest(data[start:end])}


def segment_bytes(data: bytes) -> dict[str, Any]:
    """Split the whole file into header and trajectories, requiring exact EOF."""
    if len(data) < HEADER_BYTES:
        raise PathFormatError("truncated header")
    version, count = struct.unpack_from("<iI", data, 0)
    if version != PATHS_FILE_VERSION:
        raise PathFormatError(f"unsupported file version {version}")
    if count > (len(data) - HEADER_BYTES) // 16:
        raise PathFormatError(f"trajectory count {count} exceeds the source size")
    position, paths = HEADER_BYTES, []
    for ordinal in range(count):
        layout = parse_path(data, position)
        layout["ordinal"] = ordinal
        paths.append(layout)
        position += layout["size"]
    if position != len(data):
        raise PathFormatError(f"residual bytes after last trajectory: {len(data) - position}")
    return {"version": version, "path_count": count, "paths": paths,
            "residual_bytes": 0, "covered_bytes": position}


def _vector(raw: bytes, at: int) -> list[dict[str, Any]]:
    return [float32_field(raw[at + 4 * axis:at + 4 * axis + 4]) for axis in range(3)]


def decode_path(raw: bytes) -> dict[str, Any]:
    """Decode one trajectory; points and segments stay nested in serialized order."""
    layout = parse_path(raw, 0)
    if layout["size"] != len(raw):
        raise PathFormatError("trajectory size disagrees with its counts")
    extended = layout["head_size"] == 16
    fields = {
        "bezier_version_raw_u32": layout["bezier_version"],
        "object_id_raw_i32": struct.unpack_from("<i", raw, 4)[0],
        "global_id_raw_i32": struct.unpack_from("<i", raw, 8)[0] if extended else None,
        "next_global_id_raw_i32": struct.unpack_from("<i", raw, 12)[0] if extended else None,
        "point_count": layout["point_count"],
        "segment_count": layout["segment_count"],
    }
    points = []
    for index in range(layout["point_count"]):
        at = layout["points_offset"] + index * POINT_BYTES
        points.append({"point_index": index, "position": _vector(raw, at), "direction": _vector(raw, at + 12)})
    segments = []
    for index in range(layout["segment_count"]):
        at = layout["segments_offset"] + index * SEGMENT_BYTES
        head, tail = struct.unpack_from("<ii", raw, at + 24)
        segments.append({"segment_index": index, "anchor_head": _vector(raw, at),
                         "anchor_tail": _vector(raw, at + 12), "head_point_raw_i32": head,
                         "tail_point_raw_i32": tail, "length": float32_field(raw[at + 32:at + 36])})
    return {**fields, "points": points, "segments": segments}


def _raw_vector(vector: list[dict[str, Any]]) -> bytes:
    if len(vector) != 3:
        raise PathFormatError("a vector requires three components")
    return b"".join(bytes.fromhex(component["raw_hex"]) for component in vector)


def encode_path(fields: dict[str, Any]) -> bytes:
    """Synthesize one trajectory exclusively from decoded IR fields."""
    try:
        points, segments = fields["points"], fields["segments"]
        if len(points) != fields["point_count"] or len(segments) != fields["segment_count"]:
            raise PathFormatError("child count disagrees with the trajectory")
        if [p["point_index"] for p in points] != list(range(len(points))):
            raise PathFormatError("control points must be complete and ordered")
        if [s["segment_index"] for s in segments] != list(range(len(segments))):
            raise PathFormatError("segments must be complete and ordered")
        version = fields["bezier_version_raw_u32"]
        parts = [struct.pack("<Ii", version, fields["object_id_raw_i32"])]
        if version > 1:
            parts.append(struct.pack("<ii", fields["global_id_raw_i32"], fields["next_global_id_raw_i32"]))
        parts.append(struct.pack("<I", len(points)))
        parts += [_raw_vector(p["position"]) + _raw_vector(p["direction"]) for p in points]
        parts.append(struct.pack("<I", len(segments)))
        parts += [_raw_vector(s["anchor_head"]) + _raw_vector(s["anchor_tail"])
                  + struct.pack("<ii", s["head_point_raw_i32"], s["tail_point_raw_i32"])
                  + bytes.fromhex(s["length"]["raw_hex"]) for s in segments]
        return b"".join(parts)
    except (KeyError, TypeError, ValueError, struct.error) as error:
        raise PathFormatError(f"invalid trajectory fields: {error}") from error


def select_pilot_paths(data: bytes, limit: int = 10) -> list[int]:
    """Deterministic coverage: endpoints, extremes, versions, chaining, then file order."""
    paths = segment_bytes(data)["paths"]
    if not paths:
        return []
    order = range(len(paths))
    chain = [decode_path(data[p["offset"]:p["offset"] + p["size"]])["next_global_id_raw_i32"] for p in paths]
    picks = [0, len(paths) - 1]
    for key in ("point_count", "segment_count"):
        picks += [min(order, key=lambda i: (paths[i][key], i)), max(order, key=lambda i: (paths[i][key], -i))]
    for version in sorted({p["bezier_version"] for p in paths}):
        picks.append(next(i for i in order if paths[i]["bezier_version"] == version))
    for chained in (True, False):
        picks += [i for i in order if (chain[i] is not None and chain[i] >= 0) == chained][:1]
    picks += list(order)
    return sorted(list(dict.fromkeys(picks))[:limit])


def schema_path() -> Path:
    return Path(__file__).resolve().parents[1] / "schemas" / "path-catalog-0.1.json"


def validate_path_schema(document: dict[str, Any]) -> None:
    schema = json.loads(schema_path().read_text(encoding="utf-8"))
    try:
        _check(document, schema, schema, "document")
    except ExtraDropsFormatError as error:
        raise PathFormatError(str(error)) from error


@dataclass(frozen=True)
class PathSourceAuthorization:
    authorization_id: str
    path: str
    expected_size: int = PATHS_SOURCE_BYTES
    expected_sha256: str = PATHS_SOURCE_SHA256

    def read_verified(self) -> bytes:
        if not self.authorization_id or not Path(self.path).is_absolute():
            raise ValueError("authorization id and absolute source path are required")
        if self.expected_size != PATHS_SOURCE_BYTES or self.expected_sha256.casefold() != PATHS_SOURCE_SHA256:
            raise ValueError("authorization must retain the exact path.sev source identity")
        source = Path(self.path).absolute()
        if any(_is_reparse(item) for item in (source, *source.parents)) or not source.is_file():
            raise PathSafetyError("source must be a regular file without links or reparse points")
        descriptor = os.open(source, os.O_RDONLY | getattr(os, "O_BINARY", 0))
        try:
            if not stat.S_ISREG(os.fstat(descriptor).st_mode):
                raise PathSafetyError("source is not a regular file")
            data = os.read(descriptor, self.expected_size + 1)
        finally:
            os.close(descriptor)
        if len(data) != self.expected_size or _digest(data) != self.expected_sha256.casefold():
            raise PathSafetyError("source size or SHA-256 does not match authorization")
        return data


class PathExtractor:
    @staticmethod
    def extract_bytes(data: bytes, store: PrivateRecordStore, *, source_scope: str = "synthetic",
                      paths: list[int] | None = None) -> dict[str, Any]:
        layout = segment_bytes(data)
        chosen = list(range(layout["path_count"])) if paths is None else list(paths)
        if chosen != sorted(set(chosen)) or any(not 0 <= i < layout["path_count"] for i in chosen):
            raise PathFormatError("trajectory selection must be unique, ordered and in range")
        records: list[dict[str, Any]] = []
        pack = bytearray()

        for ordinal in chosen:
            item = layout["paths"][ordinal]
            offset, size = item["offset"], item["size"]
            raw = data[offset:offset + size]
            at = len(pack)
            pack += raw
            records.append({
                "original_id": f"paths:PATH:{ordinal:04d}", "index": len(records) + 1,
                "known": {"layout_version": PATHS_FILE_VERSION, "structural_type": "PATH", "path_ordinal": ordinal,
                          "source_offset": offset, "source_size": size, "end_offset": offset + size,
                          "segment_sha256": item["sha256"], "references": {"state": "NOT_DECODED"},
                          "fields": decode_path(raw)},
                "unknown": {"record_bytes_preserved": True,
                            "opaque_record": {"pack_reference": "paths.pack", "pack_offset": at,
                                              "record_size": size, "record_sha256": item["sha256"]}},
            })
        _write_private(store.root, "header.bin", data[:HEADER_BYTES])
        _write_private(store.root, "paths.pack", bytes(pack))
        return {"source_scope": source_scope, "format": "json-ir", "category": "path_catalog",
                "classification": "PARTIAL", "limitations": list(PATHS_LIMITATIONS),
                "source": {"size": len(data), "sha256": _digest(data), "path_count": layout["path_count"],
                           "selected_paths": chosen},
                "records": records}

    @staticmethod
    def reconstruct_from_extracted(extraction: dict[str, Any], store: PrivateRecordStore) -> bytes:
        """Mechanism A: header (full runs only) followed by the preserved trajectory spans."""
        pack = (store.root / "paths.pack").read_bytes()
        source = extraction["source"]
        full = source["selected_paths"] == list(range(source["path_count"]))
        chunks = [(store.root / "header.bin").read_bytes()] if full else []
        for record in extraction["records"]:
            opaque = record["unknown"]["opaque_record"]
            chunk = pack[opaque["pack_offset"]:opaque["pack_offset"] + opaque["record_size"]]
            if _digest(chunk) != opaque["record_sha256"]:
                raise PathSafetyError("preserved trajectory failed its hash")
            chunks.append(chunk)
        rebuilt = b"".join(chunks)
        if full and (len(rebuilt) != source["size"] or _digest(rebuilt) != source["sha256"]):
            raise PathSafetyError("full reconstruction A differs from the source identity")
        return rebuilt

    @staticmethod
    def conversion_source(extraction: dict[str, Any]) -> dict[str, Any]:
        return {key: extraction[key] for key in
                ("source_scope", "format", "category", "classification", "limitations", "records")}
