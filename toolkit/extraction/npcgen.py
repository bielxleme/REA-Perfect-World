"""Evidence-bound, read-only structural handling for ``npcgen.data``.

This module deliberately does *not* guess the variable entry layout.  A layout
must be independently supplied as contiguous byte ranges before an entry can
be emitted.  This makes a verified header useful while preventing counts or
identifier coincidences from becoming an invented parser.
"""
from __future__ import annotations

import hashlib
import os
import stat
import struct
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from toolkit.core.foundation import sha256
from toolkit.extraction.elements import PrivateRecordStore, _is_reparse

EXTRACTOR_ID = "tk03.npcgen-selective"
EXTRACTOR_VERSION = "0.1.0"
NPCGEN_SOURCE_BYTES = 2_217_119
NPCGEN_SOURCE_SHA256 = "4217fc2e3a584dddfa1eedeb66b89ba32bb6d4d16c74176ddf8b5fc7243670c4"
NPCGEN_HEADER_BYTES = 20
NPCGEN_VERSION = 10
HISTORICAL_COUNTS = {
    "creature_sets": 12_972,
    "resource_sets": 2_237,
    "dynamics": 1_157,
    "controllers_triggers": 455,
}


class NpcgenFormatError(RuntimeError):
    """The source or an asserted layout cannot be structurally justified."""


class NpcgenSafetyError(NpcgenFormatError):
    """The allow-listed source is unsafe or differs from its authorization."""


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
        return {"kind": self.kind, "offset": self.offset, "size": self.size,
                "index": self.index, "individually_delimited": self.individually_delimited,
                "evidence_state": self.evidence_state}


class NpcgenExtractor:
    """Header probe plus explicit-layout extractor; no heuristic record splitting."""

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
            "format": "npcgen.data", "format_variant": "PW-1.2.6-world-v10",
            "extractor_id": EXTRACTOR_ID, "extractor_version": EXTRACTOR_VERSION,
            "source_size": len(data), "source_sha256": _digest(data),
            "header": observed,
            "header_evidence": "PROVEN_DIRECT_LITTLE_ENDIAN_UINT32",
            "entry_layout": "NOT_DECODED",
            "limitations": [
                "the four aggregate header counts do not delimit individual entries",
                "no coordinate, orientation, amount, respawn, controller, map, NPC or creature field semantics are inferred",
                "references remain NOT_DECODED without an independently proven representation and namespace",
            ],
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
        return {"source_size": source_size, "covered": cursor, "uncovered": 0, "overlaps": 0,
                "regions": map_regions,
                "classification": "STRUCTURAL_ONLY"}

    def extract(self, authorization: NpcgenSourceAuthorization, store: PrivateRecordStore,
                regions: list[NpcgenRegion], *, record_indices: list[int] | None = None) -> dict[str, Any]:
        data = authorization.read_verified()
        identity = self.probe(data, authorization)
        coverage = self.coverage_map(len(data), regions)
        selected = None if record_indices is None else set(record_indices)
        records: list[dict[str, Any]] = []
        opaque: list[dict[str, Any]] = []
        for region in regions:
            raw = data[region.offset:region.offset + region.size]
            category = "npcgen_entry" if region.individually_delimited else "npcgen_opaque"
            index = region.index if region.index is not None else region.offset
            private = store.write_record(category, index, raw)
            descriptor = {"kind": region.kind, "source_offset": region.offset, "source_size": region.size,
                          "bytes": private, "evidence_state": region.evidence_state}
            if region.individually_delimited and (selected is None or region.index in selected):
                records.append({"original_id": f"npcgen:{region.kind}:{region.index}", "index": region.index,
                                "known": {"source_index": region.index, "region_kind": region.kind,
                                          "source_offset": region.offset, "source_size": region.size,
                                          "references": {"state": "NOT_DECODED", "reason": "no proven target representation"}},
                                "unknown": {"opaque_record": private, "record_bytes_preserved": True}})
            else:
                opaque.append(descriptor)
        result = {"source_scope": "investigative_ir", "format": "json-ir", "category": "npcgen_catalog",
                  "classification": "PARTIAL", "source_identity": identity, "byte_coverage": coverage,
                  "opaque_regions": opaque, "records": records,
                  "limitations": identity["limitations"]}
        result["result_hash"] = sha256(result)
        return result

    @staticmethod
    def conversion_source(extraction: dict[str, Any]) -> dict[str, Any]:
        return {key: extraction[key] for key in ("source_scope", "format", "category", "classification", "limitations", "records")}
