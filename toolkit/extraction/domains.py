"""Evidence-bound, read-only structural extraction for PW 1.2.6 ``domain.data`` and ``domain.sev``.

No loader for either file was found in ``gamed/gs`` (static inspection only), so
both layouts are EMPIRICAL: they were inferred from the authorized bytes and are
accepted only because every declared and nested count closes at exact EOF.  The
two sources are parsed independently.  No functional meaning of any value and no
relation between sources is asserted; field names describe position and shape.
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
from toolkit.extraction.extradrops import ExtraDropsFormatError, _check, _digest, _write_private

EXTRACTOR_VERSION = "0.1.0"
LAYOUT_BASIS = "EMPIRICAL_BYTE_ANALYSIS"
DATA_MAGIC = b"MOXB"
NAME_BYTES = 32  # fixed buffer observed as zero-terminated UTF-16LE
WORDS = ("word_1_raw_i32", "word_2_raw_i32", "word_3_raw_i32")


@dataclass(frozen=True)
class SourceSpec:
    category: str
    file_name: str
    size: int
    sha256: str
    magic: bytes
    record_type: str
    minimum_record_bytes: int

    @property
    def header_bytes(self) -> int:
        return len(self.magic) + 4


SPECS = {
    "domain_data": SourceSpec("domain_data_catalog", "domain.data", 30_760,
                              "b58885a60dbda91e87d0c4fcb57b2a8a61b0516c6af262a43b5ec35b102a67df",
                              DATA_MAGIC, "DOMAIN_DATA_ENTRY", 64),
    "domain_sev": SourceSpec("domain_sev_catalog", "domain.sev", 1_904,
                             "139532f38e50c4d54b6318aabf68aab06847cc362a8a57f45ecc0d1d0cf77c25",
                             b"", "DOMAIN_SEV_ENTRY", 16),
}

LIMITATIONS = [
    "layout inferred empirically from the authorized bytes; no loader code was found for either file",
    "field meanings are not asserted; identifiers, lists, triples and the footer word are raw values",
    "relations between domain.data, domain.sev and other files are NOT_DECODED",
    "neither file carries a version field; support is pinned to the authorized size and SHA-256",
]


class DomainFormatError(RuntimeError):
    """The source or an asserted structure violates the inferred layout."""


class DomainSafetyError(DomainFormatError):
    """The allow-listed source or private store failed a safety or hash check."""


def _count(data: bytes, position: int, item_bytes: int) -> int:
    """Read a u32 count at ``position`` and check that its items fit in the data."""
    if position + 4 > len(data):
        raise DomainFormatError(f"truncated count at offset {position}")
    count = struct.unpack_from("<I", data, position)[0]
    if position + 4 + item_bytes * count > len(data):
        raise DomainFormatError(f"truncated items at offset {position} (count {count})")
    return count


def parse_record(kind: str, data: bytes, position: int) -> tuple[int, dict[str, int]]:
    """Return (serialized size, nested counts) of the record starting at ``position``."""
    if kind == "domain_sev":
        items = _count(data, position + 12, 4)
        return 16 + 4 * items, {"list": items}
    at = position + NAME_BYTES + 20
    points = _count(data, at, 8)
    at += 4 + 8 * points
    triples = _count(data, at, 12)
    at += 4 + 12 * triples
    items = _count(data, at, 4)
    return at + 4 + 4 * items - position, {"points": points, "index_triples": triples, "list": items}


def segment_bytes(kind: str, data: bytes) -> dict[str, Any]:
    """Split a whole file into header, records and trailing block, requiring exact EOF."""
    spec = SPECS[kind]
    if len(data) < spec.header_bytes or data[:len(spec.magic)] != spec.magic:
        raise DomainFormatError(f"{kind} header is truncated or has the wrong signature")
    total = struct.unpack_from("<I", data, len(spec.magic))[0]
    if total > (len(data) - spec.header_bytes) // spec.minimum_record_bytes:
        raise DomainFormatError(f"record count {total} exceeds the source size")
    position, records = spec.header_bytes, []
    for ordinal in range(total):
        size, counts = parse_record(kind, data, position)
        records.append({"ordinal": ordinal, "offset": position, "size": size, "counts": counts,
                        "sha256": _digest(data[position:position + size])})
        position += size
    triples = _count(data, position, 12)
    size = 8 + 12 * triples  # count, triples, footer word
    if position + size != len(data):
        raise DomainFormatError(f"trailing block does not end at EOF: {len(data) - position - size} bytes")
    block = {"offset": position, "size": size, "triple_count": triples,
             "sha256": _digest(data[position:position + size])}
    return {"kind": kind, "record_count": total, "header_bytes": spec.header_bytes, "records": records,
            "block": block, "residual_bytes": 0, "covered_bytes": position + size}


def decode_name(raw: bytes) -> dict[str, Any]:
    """Keep the whole buffer; expose text only for a terminated, zero-padded UTF-16LE value."""
    text = None
    try:
        head, terminator, tail = raw.decode("utf-16-le").partition("\0")
        if terminator and not tail.strip("\0"):
            text = head
    except UnicodeDecodeError:
        pass
    return {"encoding": "UTF-16LE", "byte_length": len(raw), "raw_hex": raw.hex(), "text": text}


def decode_record(kind: str, raw: bytes) -> dict[str, Any]:
    size, counts = parse_record(kind, raw, 0)
    if size != len(raw):
        raise DomainFormatError("record size disagrees with its counts")
    fields: dict[str, Any] = {}
    at = 0
    if kind == "domain_data":
        fields["name"] = decode_name(raw[:NAME_BYTES])
        at = NAME_BYTES
    fields.update(zip(WORDS, struct.unpack_from("<3i", raw, at)))
    at += 12
    if kind == "domain_data":
        fields["pair_raw_i32"] = list(struct.unpack_from("<2i", raw, at))
        at += 12  # pair and point count
        fields["point_count"] = counts["points"]
        fields["points"] = [list(struct.unpack_from("<2i", raw, at + 8 * i)) for i in range(counts["points"])]
        at += 8 * counts["points"] + 4
        fields["index_triple_count"] = counts["index_triples"]
        fields["index_triples"] = [list(struct.unpack_from("<3i", raw, at + 12 * i))
                                   for i in range(counts["index_triples"])]
        at += 12 * counts["index_triples"]
    fields["list_count"] = counts["list"]
    fields["list_raw_i32"] = list(struct.unpack_from(f"<{counts['list']}i", raw, at + 4))
    return fields


def _items(fields: dict[str, Any], name: str, count_name: str, width: int) -> bytes:
    items = fields[name]
    if len(items) != fields[count_name] or any(len(item) != width for item in items):
        raise DomainFormatError(f"{name} disagrees with its count or width")
    return b"".join(struct.pack(f"<{width}i", *item) for item in items)


def encode_record(kind: str, fields: dict[str, Any]) -> bytes:
    """Synthesize one record exclusively from decoded IR fields."""
    try:
        words = struct.pack("<3i", *(fields[name] for name in WORDS))
        if len(fields["list_raw_i32"]) != fields["list_count"]:
            raise DomainFormatError("list disagrees with its count")
        tail = struct.pack(f"<I{fields['list_count']}i", fields["list_count"], *fields["list_raw_i32"])
        if kind == "domain_sev":
            return words + tail
        name = bytes.fromhex(fields["name"]["raw_hex"])
        if len(name) != NAME_BYTES:
            raise DomainFormatError("name buffer must keep its full length")
        return (name + words + struct.pack("<2i", *fields["pair_raw_i32"])
                + struct.pack("<I", fields["point_count"]) + _items(fields, "points", "point_count", 2)
                + struct.pack("<I", fields["index_triple_count"])
                + _items(fields, "index_triples", "index_triple_count", 3) + tail)
    except (KeyError, TypeError, ValueError, struct.error) as error:
        raise DomainFormatError(f"invalid record fields: {error}") from error


def decode_block(raw: bytes) -> dict[str, Any]:
    count = _count(raw, 0, 12)
    if len(raw) != 8 + 12 * count:
        raise DomainFormatError("trailing block size disagrees with its count")
    return {"triple_count": count,
            "triples": [list(struct.unpack_from("<3i", raw, 4 + 12 * i)) for i in range(count)],
            "footer_raw_i32": struct.unpack_from("<i", raw, len(raw) - 4)[0]}


def encode_block(block: dict[str, Any]) -> bytes:
    try:
        return (struct.pack("<I", block["triple_count"]) + _items(block, "triples", "triple_count", 3)
                + struct.pack("<i", block["footer_raw_i32"]))
    except (KeyError, TypeError, ValueError, struct.error) as error:
        raise DomainFormatError(f"invalid trailing block: {error}") from error


def encode_header(kind: str, record_count: int) -> bytes:
    return SPECS[kind].magic + struct.pack("<I", record_count)


def select_pilot_records(kind: str, data: bytes, limit: int = 10) -> list[int]:
    """Deterministic coverage: endpoints, size extremes, then file order."""
    records = segment_bytes(kind, data)["records"]
    if not records:
        return []
    picks = [0, len(records) - 1,
             min(records, key=lambda r: (r["size"], r["ordinal"]))["ordinal"],
             max(records, key=lambda r: (r["size"], -r["ordinal"]))["ordinal"],
             *range(len(records))]
    return sorted(list(dict.fromkeys(picks))[:limit])


def schema_path(kind: str) -> Path:
    return Path(__file__).resolve().parents[1] / "schemas" / f"{kind.replace('_', '-')}-catalog-0.1.json"


def validate_domain_schema(kind: str, document: dict[str, Any]) -> None:
    schema = json.loads(schema_path(kind).read_text(encoding="utf-8"))
    try:
        _check(document, schema, schema, "document")
    except ExtraDropsFormatError as error:
        raise DomainFormatError(str(error)) from error


@dataclass(frozen=True)
class DomainSourceAuthorization:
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
            raise DomainSafetyError("source must be a regular file without links or reparse points")
        descriptor = os.open(source, os.O_RDONLY | getattr(os, "O_BINARY", 0))
        try:
            if not stat.S_ISREG(os.fstat(descriptor).st_mode):
                raise DomainSafetyError("source is not a regular file")
            data = os.read(descriptor, spec.size + 1)
        finally:
            os.close(descriptor)
        if len(data) != spec.size or _digest(data) != spec.sha256:
            raise DomainSafetyError("source size or SHA-256 does not match authorization")
        return data


class DomainExtractor:
    @staticmethod
    def extract_bytes(kind: str, data: bytes, store: PrivateRecordStore, *, source_scope: str = "synthetic",
                      records: list[int] | None = None) -> dict[str, Any]:
        spec = SPECS[kind]
        layout = segment_bytes(kind, data)
        total = layout["record_count"]
        chosen = list(range(total)) if records is None else list(records)
        if chosen != sorted(set(chosen)) or any(not 0 <= i < total for i in chosen):
            raise DomainFormatError("record selection must be unique, ordered and in range")
        output: list[dict[str, Any]] = []
        pack = bytearray()
        for ordinal in chosen:
            item = layout["records"][ordinal]
            offset, size = item["offset"], item["size"]
            raw = data[offset:offset + size]
            output.append({
                "original_id": f"{kind}:{spec.record_type}:{ordinal:04d}", "index": len(output) + 1,
                "known": {"layout_basis": LAYOUT_BASIS, "structural_type": spec.record_type,
                          "record_ordinal": ordinal, "source_offset": offset, "source_size": size,
                          "end_offset": offset + size, "segment_sha256": item["sha256"],
                          "references": {"state": "NOT_DECODED"}, "fields": decode_record(kind, raw)},
                "unknown": {"record_bytes_preserved": True,
                            "opaque_record": {"pack_reference": f"{kind}.pack", "pack_offset": len(pack),
                                              "record_size": size, "record_sha256": item["sha256"]}},
            })
            pack += raw
        block = layout["block"]
        raw_block = data[block["offset"]:]
        _write_private(store.root, "header.bin", data[:spec.header_bytes])
        _write_private(store.root, f"{kind}.pack", bytes(pack))
        _write_private(store.root, "block.bin", raw_block)
        return {"source_scope": source_scope, "format": "json-ir", "category": spec.category,
                "classification": "PARTIAL", "limitations": list(LIMITATIONS),
                "source": {"kind": kind, "size": len(data), "sha256": _digest(data), "record_count": total,
                           "selected_records": chosen},
                "file_block": {"source_offset": block["offset"], "source_size": block["size"],
                               "segment_sha256": block["sha256"], "fields": decode_block(raw_block)},
                "records": output}

    @staticmethod
    def reconstruct_from_extracted(extraction: dict[str, Any], store: PrivateRecordStore) -> bytes:
        """Mechanism A: preserved record spans, framed by header and block on full runs."""
        source = extraction["source"]
        pack = (store.root / f"{source['kind']}.pack").read_bytes()
        full = source["selected_records"] == list(range(source["record_count"]))
        chunks = []
        for record in extraction["records"]:
            opaque = record["unknown"]["opaque_record"]
            chunk = pack[opaque["pack_offset"]:opaque["pack_offset"] + opaque["record_size"]]
            if _digest(chunk) != opaque["record_sha256"]:
                raise DomainSafetyError("preserved record failed its hash")
            chunks.append(chunk)
        if not full:
            return b"".join(chunks)
        block = (store.root / "block.bin").read_bytes()
        if _digest(block) != extraction["file_block"]["segment_sha256"]:
            raise DomainSafetyError("preserved trailing block failed its hash")
        rebuilt = (store.root / "header.bin").read_bytes() + b"".join(chunks) + block
        if len(rebuilt) != source["size"] or _digest(rebuilt) != source["sha256"]:
            raise DomainSafetyError("full reconstruction A differs from the source identity")
        return rebuilt

    @staticmethod
    def conversion_source(extraction: dict[str, Any]) -> dict[str, Any]:
        return {key: extraction[key] for key in
                ("source_scope", "format", "category", "classification", "limitations", "records")}
