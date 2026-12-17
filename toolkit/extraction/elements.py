"""TK-04 selective, read-only extractor for the evidenced PW 1.2.6 elements variant.

The module intentionally knows only individually authorized fixed-size tables.
It records entire records privately, while exposing only fields proven by the
structural investigation. It is not a PCK extractor.
"""
from __future__ import annotations

import hashlib
import math
import os
import stat
import struct
import uuid
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Iterable

from toolkit.core.foundation import canonical, sha256

EXTRACTOR_ID = "tk04.elements-selective"
EXTRACTOR_VERSION = "0.4.0"
ELEMENTS_VERSION = 0x30000007


class ElementsFormatError(RuntimeError):
    """The authorized file does not match its evidenced structure."""


class ElementsSafetyError(ElementsFormatError):
    """A source or private-destination safety check failed."""


@dataclass(frozen=True)
class ElementsListSpec:
    """A direct, fixed-size table evidenced for the authorized file variant."""
    list_number: int
    category: str
    header_offset: int
    count: int
    record_size: int
    known_fields: tuple[str, ...]
    evidence: tuple[str, ...]

    @property
    def records_offset(self) -> int:
        return self.header_offset + 4

    @property
    def records_end(self) -> int:
        return self.records_offset + self.count * self.record_size


# Historical reports use zero-based logical list names. The header offsets,
# counts, and record sizes were independently observed by LAB-005D scripts.
ELEMENTS_126_SPECS = (
    ElementsListSpec(0, "equipment_addon", 4, 1649, 84,
        ("original_id:uint32@0x00", "display_name:utf16le@0x04", "type_or_parameter_metadata:uint32@0x44", "argument_words:uint32[3]@0x48"),
        ("LAB-005C elementdataman loader", "LAB-005D D04 equipment/addon catalog", "PW-T01")),
    ElementsListSpec(3, "weapon", 147196, 1489, 1404,
        ("original_id:uint32@0x00", "display_name:utf16le@0x0c"),
        ("LAB-005D Lab005DD08ElementsDeepSample.java", "PW-T05")),
    ElementsListSpec(6, "armor", 2239252, 1036, 1104,
        ("original_id:uint32@0x00", "display_name:utf16le@0x0c"),
        ("LAB-005D Lab005DD08RefineAndDropStats.java", "PW-T05")),
    ElementsListSpec(9, "accessory", 3383788, 561, 1156,
        ("original_id:uint32@0x00",),
        ("LAB-005D structural catalog / PW-T05",)),
    # These offsets were revalidated against the individually authorized
    # elements.data hash for TK-03-E04.  They are fixed-size tables only;
    # unknown record bytes remain private and opaque.
    ElementsListSpec(37, "monster_type", 5059936, 99, 196,
        ("original_id:uint32@0x00",),
        ("LAB-005D D06 monster catalog", "L07-08 structural catalog", "TK-03-E04 structural revalidation")),
    ElementsListSpec(38, "monster_essence", 5079344, 2550, 1500,
        ("original_id:uint32@0x00", "display_name:utf16le@0x08", "property_text:utf16le@0x48", "description_text:utf16le@0x68", "size:float32@0x210", "level:uint32@0x220", "strategy_id:uint32@0x228", "hp:uint32@0x22c", "physical_defense:uint32@0x230", "walk_speed:float32@0x29c", "run_speed:float32@0x2a0", "sight_range:float32@0x2c4", "aggro_range:float32@0x2c8", "selectable_role_flag:uint32@0x2d4"),
        ("LAB-005D D06 client consumers", "LAB-005D D06 representative samples", "TK-03-E04 structural revalidation")),
    ElementsListSpec(67, "recipe_major_type", 14407118, 16, 68,
        ("original_id:uint32@0x00", "display_name:utf16le@0x04"),
        ("LAB-005D PW-T08", "Lab005DD08ElementsSample.java")),
    ElementsListSpec(68, "recipe_sub_type", 14408210, 55, 68,
        ("original_id:uint32@0x00", "display_name:utf16le@0x04"),
        ("LAB-005D PW-T08", "Lab005DD08ElementsSample.java")),
    ElementsListSpec(69, "recipe_essence", 14411954, 1879, 400,
        ("original_id:uint32@0x00", "major_type_id:uint32@0x04", "sub_type_id:uint32@0x08", "display_name:utf16le@0x0c", "recipe_level:uint32@0x4c", "profession_id:uint32@0x50", "profession_level:uint32@0x54", "products:(uint32,float32)[4]@0x58", "failure_probability:float32@0x78", "produced_quantity:uint32@0x7c", "stored_cost:uint32@0x80", "crafting_duration:float32@0x84", "experience:uint32@0x88", "skill_point:uint32@0x8c", "ingredient_slots:(uint32,uint32)[32]@0x90"),
        ("LAB-005D PW-T08", "Lab005DD08ElementsDeepSample.java")),
)


def _hash(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _is_reparse(path: Path) -> bool:
    try:
        details = path.lstat()
    except FileNotFoundError:
        return False
    return path.is_symlink() or bool(getattr(details, "st_file_attributes", 0) & 0x0400)


def _safe_regular(path: Path) -> Path:
    absolute = path.absolute()
    for component in (absolute.parent, *absolute.parents):
        if _is_reparse(component):
            raise ElementsSafetyError("path contains a link or reparse point")
    if _is_reparse(absolute) or not absolute.is_file():
        raise ElementsSafetyError("source must be a regular non-link file")
    return absolute


@dataclass(frozen=True)
class ElementsSourceAuthorization:
    authorization_id: str
    path: str
    expected_sha256: str
    allowed_lists: tuple[int, ...] = (3, 6, 9)
    purpose: str = "TK-04 selective equipment extraction"
    operations: tuple[str, ...] = ("read", "extract")

    def validate(self) -> None:
        if not self.authorization_id or not Path(self.path).is_absolute():
            raise ValueError("authorization id and absolute source path are required")
        if tuple(sorted(set(self.allowed_lists))) != tuple(sorted(self.allowed_lists)):
            raise ValueError("authorized lists must be unique and sorted")
        known = {item.list_number for item in ELEMENTS_126_SPECS}
        if not set(self.allowed_lists) <= known:
            raise ValueError("authorization names an unsupported elements list")
        if len(self.expected_sha256) != 64 or any(c not in "0123456789abcdefABCDEF" for c in self.expected_sha256):
            raise ValueError("expected SHA-256 is required")

    def read_verified(self) -> bytes:
        self.validate()
        path = _safe_regular(Path(self.path))
        descriptor = os.open(path, os.O_RDONLY | getattr(os, "O_BINARY", 0))
        try:
            initial = os.fstat(descriptor)
            if not stat.S_ISREG(initial.st_mode):
                raise ElementsSafetyError("source is not a regular file")
            chunks: list[bytes] = []
            while True:
                chunk = os.read(descriptor, 1024 * 1024)
                if not chunk:
                    break
                chunks.append(chunk)
            data = b"".join(chunks)
            final = os.fstat(descriptor)
            if (initial.st_ino, initial.st_size) != (final.st_ino, final.st_size):
                raise ElementsSafetyError("source changed while being read")
        finally:
            os.close(descriptor)
        _safe_regular(path)
        if _hash(data).casefold() != self.expected_sha256.casefold():
            raise ElementsSafetyError("source hash does not match authorization")
        return data


class PrivateRecordStore:
    """Atomic storage for authorized opaque records, outside the Git workspace."""
    def __init__(self, root: Path) -> None:
        self.root = Path(root).absolute()

    def _target(self, relative: str) -> Path:
        child = Path(relative)
        if child.is_absolute() or ".." in child.parts:
            raise ElementsSafetyError("private record name must be relative")
        target = self.root / child
        try:
            target.relative_to(self.root)
        except ValueError as error:
            raise ElementsSafetyError("private record escapes its store") from error
        return target

    def write_record(self, category: str, index: int, record: bytes) -> dict[str, Any]:
        relative = f"records/{category}/{index:06d}.bin"
        destination = self._target(relative)
        destination.parent.mkdir(parents=True, exist_ok=True)
        if any(_is_reparse(item) for item in (destination.parent, *destination.parent.parents) if item.exists()):
            raise ElementsSafetyError("private destination contains a link or reparse point")
        temporary = destination.with_name(f".{destination.name}.{uuid.uuid4().hex}.tmp")
        with temporary.open("xb") as stream:
            stream.write(record); stream.flush(); os.fsync(stream.fileno())
        os.replace(temporary, destination)
        return {"private_reference": relative.replace("\\", "/"), "record_sha256": _hash(record), "record_size": len(record)}

    def write_json(self, relative: str, value: dict[str, Any]) -> Path:
        destination = self._target(relative)
        destination.parent.mkdir(parents=True, exist_ok=True)
        if any(_is_reparse(item) for item in (destination.parent, *destination.parent.parents) if item.exists()):
            raise ElementsSafetyError("private destination contains a link or reparse point")
        temporary = destination.with_name(f".{destination.name}.{uuid.uuid4().hex}.tmp")
        with temporary.open("xb") as stream:
            stream.write(canonical(value)); stream.flush(); os.fsync(stream.fileno())
        os.replace(temporary, destination)
        return destination


class ElementsExtractor:
    def __init__(self, specifications: Iterable[ElementsListSpec] = ELEMENTS_126_SPECS) -> None:
        values = tuple(specifications)
        self.specifications = {item.list_number: item for item in values}
        if len(self.specifications) != len(values):
            raise ValueError("duplicate elements list specification")

    @staticmethod
    def _u32(data: bytes, offset: int) -> int:
        if offset < 0 or offset + 4 > len(data):
            raise ElementsFormatError("truncated uint32")
        return int.from_bytes(data[offset:offset + 4], "little")

    @staticmethod
    def _i32(data: bytes, offset: int) -> int:
        if offset < 0 or offset + 4 > len(data):
            raise ElementsFormatError("truncated int32")
        return int.from_bytes(data[offset:offset + 4], "little", signed=True)

    @staticmethod
    def _f32(data: bytes, offset: int) -> float:
        if offset < 0 or offset + 4 > len(data):
            raise ElementsFormatError("truncated float32")
        value = struct.unpack_from("<f", data, offset)[0]
        if not math.isfinite(value):
            raise ElementsFormatError(f"non-finite float32 at offset {offset} has no JSON representation")
        return value

    def identify(self, data: bytes, authorization: ElementsSourceAuthorization) -> dict[str, Any]:
        authorization.validate()
        if len(data) < 4 or self._u32(data, 0) != ELEMENTS_VERSION:
            raise ElementsFormatError("unsupported elements.data version")
        verified: list[dict[str, Any]] = []
        ranges: list[tuple[int, int, int]] = []
        for list_number in authorization.allowed_lists:
            if list_number not in self.specifications:
                raise ElementsFormatError(f"extractor has no approved specification for list {list_number}")
            spec = self.specifications[list_number]
            if spec.records_end > len(data):
                raise ElementsFormatError(f"list {list_number} exceeds source bounds")
            observed = self._u32(data, spec.header_offset)
            if observed != spec.count:
                raise ElementsFormatError(f"list {list_number} count mismatch: {observed} != {spec.count}")
            ranges.append((spec.records_offset, spec.records_end, list_number))
            verified.append({**asdict(spec), "records_offset": spec.records_offset, "records_end": spec.records_end, "observed_count": observed})
        for start, end, number in ranges:
            for other_start, other_end, other_number in ranges:
                if number != other_number and start < other_end and other_start < end:
                    raise ElementsFormatError("authorized list ranges overlap")
        return {"format": "elements.data", "format_version": f"0x{ELEMENTS_VERSION:08x}", "source_size": len(data), "source_sha256": _hash(data), "list_numbering": "zero-based historical logical list numbers", "lists": sorted(verified, key=lambda item: item["list_number"])}

    @staticmethod
    def _decode_utf16(record: bytes, offset: int, maximum_bytes: int) -> str:
        raw = record[offset:offset + maximum_bytes]
        terminator = raw.find(b"\x00\x00")
        if terminator >= 0:
            raw = raw[:terminator + (terminator % 2)]
        return raw.decode("utf-16-le", errors="replace").rstrip("\x00")

    def extract(self, authorization: ElementsSourceAuthorization, store: PrivateRecordStore, *, per_category_limit: int | None = None) -> dict[str, Any]:
        if per_category_limit is not None and (per_category_limit < 1 or per_category_limit > 10):
            raise ValueError("private pilot extraction limit is 1..10 records per category")
        data = authorization.read_verified()
        identity = self.identify(data, authorization)
        categories: list[dict[str, Any]] = []
        for list_number in authorization.allowed_lists:
            spec = self.specifications[list_number]
            take = spec.count if per_category_limit is None else min(spec.count, per_category_limit)
            records: list[dict[str, Any]] = []
            for index in range(take):
                offset = spec.records_offset + index * spec.record_size
                record = data[offset:offset + spec.record_size]
                if len(record) != spec.record_size:
                    raise ElementsFormatError("truncated fixed record")
                stored = store.write_record(spec.category, index, record)
                known: dict[str, Any] = {"category": spec.category, "original_id": self._u32(record, 0), "list_number": spec.list_number, "record_offset": offset, "record_size": spec.record_size}
                if spec.category in {"weapon", "armor"}:
                    known["display_name"] = self._decode_utf16(record, 0x0c, 128)
                if spec.category == "equipment_addon":
                    # These fields are directly stored in the fixed table.  The
                    # meaning of addon_type and of each argument is deliberately
                    # not inferred here; packed runtime properties are a distinct
                    # representation evidenced in LAB-005D.
                    known.update({
                        "display_name": self._decode_utf16(record, 0x04, 64),
                        "type_or_parameter_metadata": self._u32(record, 0x44),
                        "argument_words": [self._u32(record, 0x48), self._u32(record, 0x4c), self._u32(record, 0x50)],
                        "arguments_representation": "three directly stored uint32 words; signedness, numeric type, cardinality and semantics remain unverified",
                    })
                if spec.category in {"recipe_major_type", "recipe_sub_type"}:
                    known["display_name"] = self._decode_utf16(record, 0x04, 64)
                if spec.category == "recipe_essence":
                    # Offsets are structurally evidenced by the historical
                    # read-only recipe inspection.  Zero-valued slots remain
                    # represented: zero has not been promoted to "absent".
                    known.update({
                        "major_type_id": self._u32(record, 0x04),
                        "sub_type_id": self._u32(record, 0x08),
                        "display_name": self._decode_utf16(record, 0x0c, 64),
                        "recipe_level": self._u32(record, 0x4c),
                        "profession_id": self._u32(record, 0x50),
                        "profession_level": self._u32(record, 0x54),
                        "products": [{"slot": slot, "original_id": self._u32(record, 0x58 + slot * 8), "probability": self._f32(record, 0x5c + slot * 8)} for slot in range(4)],
                        "failure_probability": self._f32(record, 0x78),
                        "produced_quantity": self._u32(record, 0x7c),
                        "stored_cost": self._u32(record, 0x80),
                        "crafting_duration": self._f32(record, 0x84),
                        "experience": self._u32(record, 0x88),
                        "skill_point": self._u32(record, 0x8c),
                        "ingredients": [{"slot": slot, "original_id": self._u32(record, 0x90 + slot * 8), "quantity": self._u32(record, 0x94 + slot * 8)} for slot in range(32)],
                        "reference_limitations": "Product and ingredient IDs are preserved without category/namespace inference or destination resolution.",
                    })
                if spec.category == "monster_essence":
                    # All offsets below are fields observed by the client in
                    # LAB-005D D06.  Strategy is an identifier only: no AI
                    # policy is opened or interpreted here.  The string
                    # spans are bounded by the following evidenced offsets.
                    known.update({
                        "display_name": self._decode_utf16(record, 0x08, 0x40),
                        "property_text": self._decode_utf16(record, 0x48, 0x20),
                        "description_text": self._decode_utf16(record, 0x68, 0x40),
                        "size": self._f32(record, 0x210),
                        "level": self._u32(record, 0x220),
                        "strategy_id": self._u32(record, 0x228),
                        "hp": self._u32(record, 0x22c),
                        "physical_defense": self._u32(record, 0x230),
                        "walk_speed": self._f32(record, 0x29c),
                        "run_speed": self._f32(record, 0x2a0),
                        "sight_range": self._f32(record, 0x2c4),
                        "aggro_range": self._f32(record, 0x2c8),
                        "selectable_role_flag": self._u32(record, 0x2d4),
                        "reference_limitations": "No MONSTER_TYPE, AI, skill, drop, NPCGen, model or equipment link is inferred from stored bytes.",
                    })
                records.append({"original_id": f"{spec.category}:{known['original_id']}", "index": index, "known": known, "unknown": {"opaque_record": stored, "uninterpreted_bytes": True, "unknown_fields": ["all record bytes outside structurally evidenced fields"]}})
            categories.append({"category": spec.category, "list_number": spec.list_number, "available_records": spec.count, "extracted_records": len(records), "records": records, "classification": "PARTIAL", "limitations": ["Only fields listed in known are semantically evidenced.", "Opaque bytes are preserved privately and not published."]})
        manifest = {"contract_version": "0.1", "extractor_id": EXTRACTOR_ID, "extractor_version": EXTRACTOR_VERSION, "source": identity, "authorization": {"authorization_id": authorization.authorization_id, "purpose": authorization.purpose, "allowed_lists": list(authorization.allowed_lists), "operations": list(authorization.operations)}, "categories": categories, "classification": "PARTIAL", "limitations": ["No combat, economy, requirement, durability, addon effect, or reference semantics are inferred.", "Static addon table fields and packed runtime addon-property headers are distinct representations.", "This is structural extraction, not a fidelity claim."], "result_hash": ""}
        manifest["result_hash"] = sha256({key: value for key, value in manifest.items() if key != "result_hash"})
        store.write_json("manifests/tk04-elements-extraction.json", manifest)
        return manifest

    @staticmethod
    def conversion_source(category: dict[str, Any], source_manifest: dict[str, Any]) -> dict[str, Any]:
        return {"source_scope": "investigative_ir", "format": "json-ir", "category": category["category"], "classification": category["classification"], "limitations": category["limitations"] + ["Derived from private TK-04 selective extraction."], "records": category["records"], "provenance": {"extractor_id": source_manifest["extractor_id"], "source_sha256": source_manifest["source"]["source_sha256"], "manifest_hash": source_manifest["result_hash"]}}
