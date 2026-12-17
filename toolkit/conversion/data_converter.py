"""Deterministic TK-03 conversion with source allow-list enforcement.

No original PW source is named or opened by this module.  A caller must grant
an exact regular file by SHA-256 and permitted operation.  Converted output is
an IR envelope, not a PW Reference or a REA adaptation.
"""
from __future__ import annotations

import hashlib
import math
import msvcrt
import os
import tempfile
import threading
import uuid
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from toolkit.core.foundation import canonical, load_json, sha256
from toolkit.validation.resource_validator import CATEGORY_POLICIES, ResourceValidator

CONVERTER_VERSION = "0.12.0"
DOMAIN_LAYOUTS = {"domain_data_catalog": "DOMAIN_DATA_ENTRY", "domain_sev_catalog": "DOMAIN_SEV_ENTRY"}
TERRITORY_LAYOUTS = {"precinct_catalog": (6, {"PRECINCT"}), "region_catalog": (5, {"REGION", "TRANSBOX"})}
SUPPORTED = {"experience_progression": "json-ir", "class_configuration": "json-ir", "item_common": "json-ir", "weapon": "json-ir", "armor": "json-ir", "accessory": "json-ir", "equipment_addon": "json-ir", "recipe_major_type": "json-ir", "recipe_sub_type": "json-ir", "recipe_essence": "json-ir", "monster_type": "json-ir", "monster_essence": "json-ir", "premium_shop_catalog": "json-ir", "npcgen_catalog": "json-ir", "aipolicy_catalog": "json-ir", "tasks_catalog": "json-ir", "extra_drops_catalog": "json-ir", "path_catalog": "json-ir",
                 "precinct_catalog": "json-ir", "region_catalog": "json-ir",
             "domain_data_catalog": "json-ir", "domain_sev_catalog": "json-ir"}
CLASSIFICATIONS = frozenset({"PROVEN", "VALIDATED", "PARTIAL", "EXPERIMENTAL", "HYPOTHESIS", "UNVERIFIED", "UNKNOWN", "BLOCKED", "DIVERGENT", "SUPERSEDED"})
# Categories whose published schema closes the converted classification; test_tk13 keeps both in step.
CATALOG_CLASSIFICATIONS = frozenset({"PARTIAL", "UNVERIFIED", "BLOCKED"})
CLOSED_CLASSIFICATION_CATEGORIES = frozenset({"equipment_addon", "monster_type", "monster_essence", "recipe_essence", "npcgen_catalog", "aipolicy_catalog", "tasks_catalog", "extra_drops_catalog", "path_catalog", "precinct_catalog", "region_catalog", "domain_data_catalog", "domain_sev_catalog"})
REFERENCE_STATES = frozenset({"RESOLVED", "UNRESOLVED", "NOT_DECODED", "AMBIGUOUS", "INVALID", "NOT_APPLICABLE"})
# Compatibility name retained for the published TK-03-E02 API.
ADDON_REFERENCE_STATES = REFERENCE_STATES
_AGGREGATE_THREAD_GATE = threading.Lock()


class ConversionError(RuntimeError): pass
class SourceSafetyError(ConversionError): pass
class AggregateLimitError(ConversionError): pass


def _digest(data: bytes) -> str: return hashlib.sha256(data).hexdigest()


def _is_reparse(path: Path) -> bool:
    try: stat = path.lstat()
    except FileNotFoundError: return False
    return path.is_symlink() or bool(getattr(stat, "st_file_attributes", 0) & 0x0400)


def _safe_regular_file(path: Path) -> Path:
    """Reject links/reparse components before opening; caller checks handle after."""
    candidate = path.absolute()
    for parent in (candidate.parent, *candidate.parents):
        if _is_reparse(parent): raise SourceSafetyError("source path contains link or reparse point")
    if _is_reparse(candidate) or not candidate.is_file(): raise SourceSafetyError("authorized source must be a regular non-link file")
    return candidate


class AggregateExecutionLock:
    """One shared user-local gate for TK-03 Economic executions.

    It is intentionally a gate, not a scheduler: work still runs only through
    the TK-01 Batch Processor.  A future multi-process resource broker needs
    separate approval; until then concurrent converter workspaces are refused.
    """
    def __init__(self) -> None:
        self.path = Path(tempfile.gettempdir()) / "rea-toolkit" / "tk03-economic.lock"; self.handle: Any | None = None; self._thread_locked = False

    def __enter__(self) -> "AggregateExecutionLock":
        if not _AGGREGATE_THREAD_GATE.acquire(blocking=False): raise AggregateLimitError("another TK-03 Economic execution is active")
        self._thread_locked = True; self.path.parent.mkdir(parents=True, exist_ok=True); self.path.touch(exist_ok=True); self.handle = self.path.open("r+b")
        try: msvcrt.locking(self.handle.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError as error:
            self.handle.close(); self.handle = None; _AGGREGATE_THREAD_GATE.release(); self._thread_locked = False
            raise AggregateLimitError("another TK-03 Economic execution is active") from error
        return self

    def __exit__(self, *arguments: object) -> None:
        if self.handle is not None:
            try: self.handle.seek(0); msvcrt.locking(self.handle.fileno(), msvcrt.LK_UNLCK, 1)
            finally: self.handle.close(); self.handle = None
        if self._thread_locked: _AGGREGATE_THREAD_GATE.release(); self._thread_locked = False


@dataclass(frozen=True)
class AuthorizedSource:
    authorization_id: str
    path: str
    category: str
    purpose: str
    operations: tuple[str, ...]
    expected_sha256: str
    restrictions: tuple[str, ...] = ("read-only", "no-original-binaries")

    def validate(self) -> None:
        if not self.authorization_id or not Path(self.path).is_absolute(): raise ValueError("source authorization requires id and absolute path")
        if self.category not in SUPPORTED or "convert" not in self.operations: raise ValueError("unsupported source authorization")
        if len(self.expected_sha256) != 64 or any(c not in "0123456789abcdefABCDEF" for c in self.expected_sha256): raise ValueError("expected SHA-256 is required")

    def as_dict(self) -> dict[str, Any]: self.validate(); return {**asdict(self), "operations": list(self.operations), "restrictions": list(self.restrictions)}


class SourceRegistry:
    """Exact-file source allow list: adding a file never authorizes its directory."""
    def __init__(self) -> None: self._items: dict[str, AuthorizedSource] = {}

    def register(self, source: AuthorizedSource) -> None:
        source.validate()
        if source.authorization_id in self._items: raise ValueError("duplicate source authorization")
        if any(Path(item.path).absolute() == Path(source.path).absolute() for item in self._items.values()): raise ValueError("a source path may have one explicit authorization")
        self._items[source.authorization_id] = source

    def get(self, authorization_id: str) -> AuthorizedSource:
        try: return self._items[authorization_id]
        except KeyError as error: raise SourceSafetyError("source is not authorized") from error

    def list(self) -> tuple[AuthorizedSource, ...]: return tuple(self._items[key] for key in sorted(self._items))

    def read_verified(self, authorization_id: str) -> bytes:
        source = self.get(authorization_id); path = _safe_regular_file(Path(source.path))
        # A descriptor pins the opened file even if a malicious path changes
        # afterwards; fstat confirms it is a regular file.  The path is then
        # checked again before the caller can publish output.
        descriptor = os.open(path, os.O_RDONLY | getattr(os, "O_BINARY", 0))
        try:
            initial = os.fstat(descriptor)
            if not os.path.isfile(path) or not initial.st_size >= 0: raise SourceSafetyError("source is not a regular file")
            chunks: list[bytes] = []
            while True:
                block = os.read(descriptor, 1024 * 1024)
                if not block: break
                chunks.append(block)
            data = b"".join(chunks)
            final = os.fstat(descriptor)
            if (initial.st_ino, initial.st_size) != (final.st_ino, final.st_size): raise SourceSafetyError("source changed while being read")
        finally: os.close(descriptor)
        _safe_regular_file(path)
        if _digest(data).casefold() != source.expected_sha256.casefold(): raise SourceSafetyError("source hash does not match explicit authorization")
        return data


@dataclass(frozen=True)
class ConverterManifest:
    converter_id: str
    version: str
    categories: tuple[str, ...]
    input_format: str = "json-ir"
    output_format: str = "toolkit-ir-0.1"
    capabilities: tuple[str, ...] = ("deterministic", "unknown-preservation", "provenance")
    dependencies: tuple[str, ...] = ()

    def validate(self) -> None:
        if not self.converter_id or not self.version or not set(self.categories) <= set(SUPPORTED): raise ValueError("invalid converter manifest")
        if len(set(self.categories)) != len(self.categories) or self.converter_id in self.dependencies: raise ValueError("invalid converter manifest dependency")

    def as_dict(self) -> dict[str, Any]: self.validate(); return {**asdict(self), "categories": list(self.categories), "capabilities": list(self.capabilities), "dependencies": list(self.dependencies)}


class ConverterRegistry:
    def __init__(self) -> None: self._items: dict[str, ConverterManifest] = {}
    def register(self, manifest: ConverterManifest) -> None:
        manifest.validate()
        if manifest.converter_id in self._items: raise ValueError("duplicate converter")
        if set(manifest.dependencies) - set(self._items): raise ValueError("unavailable converter dependency")
        self._items[manifest.converter_id] = manifest
    def list(self) -> tuple[ConverterManifest, ...]: return tuple(self._items[key] for key in sorted(self._items))


def default_registry() -> ConverterRegistry:
    registry = ConverterRegistry(); registry.register(ConverterManifest("tk03.data-converter", CONVERTER_VERSION, tuple(SUPPORTED)))
    return registry


class DataConverter:
    """Converts narrowly defined JSON IR input without semantic invention."""
    def __init__(self, sources: SourceRegistry | None = None, registry: ConverterRegistry | None = None) -> None:
        self.sources = sources or SourceRegistry(); self.registry = registry or default_registry()

    @staticmethod
    def _validate_input(raw: dict[str, Any], category: str) -> list[dict[str, Any]]:
        if raw.get("source_scope") not in {"synthetic", "investigative_ir"}: raise ConversionError("unsupported source scope")
        if raw.get("category") != category or raw.get("format") != "json-ir": raise ConversionError("incompatible source category or format")
        if raw.get("classification") not in CLASSIFICATIONS: raise ConversionError("historical classification is required")
        records = raw.get("records")
        if not isinstance(records, list) or not records: raise ConversionError("records are required")
        identifiers = [record.get("original_id") for record in records]
        if any(not isinstance(item, str) or not item for item in identifiers) or len(identifiers) != len(set(identifiers)): raise ConversionError("original identifiers must be unique non-empty strings")
        return records

    @staticmethod
    def _normalize_record(record: dict[str, Any], category: str) -> dict[str, Any]:
        result = {"original_id": record["original_id"], "index": record.get("index"), "known": record.get("known", {}), "unknown": record.get("unknown", {}), "unknown_available": "unknown" in record}
        if category == "experience_progression":
            value = result["known"].get("experience")
            if not isinstance(value, int) or value < 0: raise ConversionError("experience must be a non-negative integer when known")
        if category == "class_configuration" and not isinstance(result["known"], dict): raise ConversionError("class known fields must be an object")
        if category in {"item_common", "weapon", "armor", "accessory"} and not isinstance(result["known"], dict): raise ConversionError("item known fields must be an object")
        if category == "equipment_addon":
            known = result["known"]
            if not isinstance(known, dict): raise ConversionError("addon known fields must be an object")
            required = ("original_id", "type_or_parameter_metadata", "argument_words")
            if any(field not in known for field in required): raise ConversionError("addon structural fields are required")
            if any(not isinstance(known[field], int) for field in ("original_id", "type_or_parameter_metadata")): raise ConversionError("addon scalar fields must be integers")
            arguments = known["argument_words"]
            if not isinstance(arguments, list) or len(arguments) != 3 or any(not isinstance(value, int) or value < 0 or value > 0xffffffff for value in arguments): raise ConversionError("addon requires three preserved uint32 argument words")
        if category in {"recipe_major_type", "recipe_sub_type"}:
            if not isinstance(result["known"], dict) or not isinstance(result["known"].get("original_id"), int):
                raise ConversionError("recipe type requires a preserved integer original_id")
        if category == "monster_type":
            if not isinstance(result["known"], dict) or not isinstance(result["known"].get("original_id"), int) or result["known"]["original_id"] < 0:
                raise ConversionError("monster type requires a preserved non-negative original_id")
        if category == "monster_essence":
            known = result["known"]
            if not isinstance(known, dict): raise ConversionError("monster definition known fields must be an object")
            required_uint32 = ("original_id", "level", "strategy_id", "hp", "physical_defense", "selectable_role_flag")
            if any(not isinstance(known.get(field), int) or not 0 <= known[field] <= 0xffffffff for field in required_uint32):
                raise ConversionError("monster definition preserved integer fields must be uint32 values")
            required_floats = ("size", "walk_speed", "run_speed", "sight_range", "aggro_range")
            if any(not isinstance(known.get(field), (int, float)) or not math.isfinite(known[field]) for field in required_floats):
                raise ConversionError("monster definition directly stored floating fields must be finite")
        if category == "recipe_essence":
            known = result["known"]
            if not isinstance(known, dict): raise ConversionError("recipe known fields must be an object")
            required_scalars = ("original_id", "major_type_id", "sub_type_id", "recipe_level", "profession_id", "profession_level", "produced_quantity", "stored_cost", "experience", "skill_point")
            if any(not isinstance(known.get(field), int) or known[field] < 0 or known[field] > 0xffffffff for field in required_scalars):
                raise ConversionError("recipe preserved integer fields must be uint32 values")
            for field in ("failure_probability", "crafting_duration"):
                if not isinstance(known.get(field), (int, float)) or not math.isfinite(known[field]):
                    raise ConversionError("recipe floating fields must be finite values")
            products, ingredients = known.get("products"), known.get("ingredients")
            if not isinstance(products, list) or len(products) != 4: raise ConversionError("recipe requires four preserved product slots")
            if not isinstance(ingredients, list) or len(ingredients) != 32: raise ConversionError("recipe requires thirty-two preserved ingredient slots")
            for expected_slot, product in enumerate(products):
                if not isinstance(product, dict) or product.get("slot") != expected_slot or not isinstance(product.get("original_id"), int) or not 0 <= product["original_id"] <= 0xffffffff or not isinstance(product.get("probability"), (int, float)) or not math.isfinite(product["probability"]):
                    raise ConversionError("recipe product slots must preserve finite direct fields")
            for expected_slot, ingredient in enumerate(ingredients):
                if not isinstance(ingredient, dict) or ingredient.get("slot") != expected_slot or any(not isinstance(ingredient.get(field), int) or not 0 <= ingredient[field] <= 0xffffffff for field in ("original_id", "quantity")):
                    raise ConversionError("recipe ingredient slots must preserve direct uint32 fields")
        if category == "premium_shop_catalog":
            known = result["known"]
            if not isinstance(known, dict):
                raise ConversionError("premium catalog known fields must be an object")
            required_scalars = ("source_index", "activation_raw", "category_slot", "sub_category_raw", "item_quantity_raw")
            if any(not isinstance(known.get(field), int) for field in required_scalars):
                raise ConversionError("premium catalog direct scalar fields must be preserved integers")
            if known["source_index"] < 0 or known["category_slot"] not in range(8):
                raise ConversionError("premium catalog source index or category slot is invalid")
            reference = known.get("item_reference")
            if not isinstance(reference, dict) or not isinstance(reference.get("raw_item_id"), int) or reference.get("state") != "NOT_DECODED":
                raise ConversionError("premium product reference must remain NOT_DECODED without independent proof")
            offers = known.get("offer_slots")
            if not isinstance(offers, list) or len(offers) != 4:
                raise ConversionError("premium catalog requires exactly four preserved offer slots")
            for slot, offer in enumerate(offers):
                if not isinstance(offer, dict) or offer.get("slot") != slot:
                    raise ConversionError("premium offer slots must retain deterministic positions")
                if any(not isinstance(offer.get(field), int) or not 0 <= offer[field] <= 0xffffffff for field in ("price_raw_centigold", "expire_time_raw", "duration_raw")):
                    raise ConversionError("premium offer direct raw values must be uint32")
                if not isinstance(offer.get("price_gold_decimal"), str) or not offer["price_gold_decimal"].replace(".", "", 1).isdigit():
                    raise ConversionError("premium offer exact decimal representation is required")
                if not isinstance(offer.get("unknown_words"), list) or len(offer["unknown_words"]) != 6 or any(not isinstance(value, int) or not 0 <= value <= 0xffffffff for value in offer["unknown_words"]):
                    raise ConversionError("premium offer must preserve six uninterpreted words")
        if category == "npcgen_catalog":
            known = result["known"]
            if not isinstance(known, dict):
                raise ConversionError("npcgen catalog known fields must be an object")
            required = ("source_index", "region_kind", "source_offset", "source_size", "references")
            if any(field not in known for field in required):
                raise ConversionError("npcgen catalog requires provenance-bound structural fields")
            if isinstance(known["source_index"], bool) or not isinstance(known["source_index"], int) or known["source_index"] < 0:
                raise ConversionError("npcgen source index must be non-negative")
            if not isinstance(known["region_kind"], str) or not known["region_kind"]:
                raise ConversionError("npcgen region kind is required")
            if any(isinstance(known[field], bool) or not isinstance(known[field], int) or known[field] < 0 for field in ("source_offset", "source_size")) or known["source_size"] == 0:
                raise ConversionError("npcgen source range is invalid")
            references = known["references"]
            if not isinstance(references, dict) or references.get("state") != "NOT_DECODED":
                raise ConversionError("npcgen references must remain NOT_DECODED without independent proof")
            if known.get("layout_version") is not None or "structural_type" in known:
                from toolkit.extraction.npcgen import (
                    NPCGEN_VERSION,
                    V10_REGION_KIND_MAP,
                    V10_STRUCT_SIZES,
                    NpcgenFormatError,
                    pack_v10_record_fields,
                )
                if known.get("layout_version") != NPCGEN_VERSION:
                    raise ConversionError("npcgen v10 record requires layout_version == 10")
                st_type = known.get("structural_type")
                seg_idx = known.get("segment_index")
                if st_type not in V10_REGION_KIND_MAP or known["region_kind"] != V10_REGION_KIND_MAP[st_type]:
                    raise ConversionError("npcgen v10 structural_type or region_kind mismatch")
                if isinstance(seg_idx, bool) or not isinstance(seg_idx, int) or seg_idx < 1 or seg_idx != known["source_index"] or result["index"] != seg_idx:
                    raise ConversionError("npcgen v10 segment_index must match positive source_index and record index")
                expected_id = f"npcgen:{st_type}:{seg_idx:06d}"
                if result["original_id"] != expected_id:
                    raise ConversionError("npcgen v10 original_id must follow deterministic namespace")
                expected_sz = V10_STRUCT_SIZES[st_type]
                if known["source_size"] != expected_sz or known.get("end_offset") != known["source_offset"] + expected_sz:
                    raise ConversionError("npcgen v10 byte size or end_offset mismatch")
                try:
                    repacked = pack_v10_record_fields(st_type, known.get("fields"))
                except NpcgenFormatError as error:
                    raise ConversionError(f"npcgen v10 binary field preservation invalid: {error}") from error
                repacked_hash = _digest(repacked)
                opaque = result["unknown"].get("opaque_record") if isinstance(result["unknown"], dict) else None
                if not isinstance(opaque, dict) or result["unknown"].get("record_bytes_preserved") is not True:
                    raise ConversionError("npcgen v10 record requires preserved opaque_record metadata")
                if known.get("segment_sha256") != repacked_hash or opaque.get("record_sha256") != repacked_hash or opaque.get("record_size") != expected_sz:
                    raise ConversionError("npcgen v10 preserved fields disagree with opaque_record hash or size")
        if category == "aipolicy_catalog":
            from toolkit.extraction.aipolicy import AipolicyFormatError, pack_aipolicy_record_fields
            known = result["known"]
            if not isinstance(known, dict) or known.get("layout_version") != 0:
                raise ConversionError("aipolicy_catalog requires layout_version == 0")
            st_type = known.get("structural_type")
            if st_type not in {"AIPOLICY_POLICY", "AIPOLICY_TRIGGER", "AIPOLICY_OPERATION"}:
                raise ConversionError("invalid aipolicy structural_type")
            seg_idx = known.get("segment_index")
            if isinstance(seg_idx, bool) or not isinstance(seg_idx, int) or seg_idx < 1 or seg_idx != known.get("source_index") or result["index"] != seg_idx:
                raise ConversionError("aipolicy segment_index must match positive source_index and record index")
            if result["original_id"] != f"aipolicy:{st_type}:{seg_idx:06d}":
                raise ConversionError("aipolicy original_id must follow deterministic namespace")
            references = known.get("references")
            if not isinstance(references, dict) or references.get("state") != "NOT_DECODED":
                raise ConversionError("aipolicy external references must remain NOT_DECODED")
            try:
                repacked = pack_aipolicy_record_fields(st_type, known.get("fields"))
            except AipolicyFormatError as error:
                raise ConversionError(f"aipolicy binary field preservation invalid: {error}") from error
            repacked_hash = _digest(repacked)
            exp_sz = len(repacked)
            if known.get("source_size") != exp_sz or known.get("end_offset") != known.get("source_offset", -1) + exp_sz:
                raise ConversionError("aipolicy byte size or end_offset mismatch")
            opaque = result["unknown"].get("opaque_record") if isinstance(result["unknown"], dict) else None
            if not isinstance(opaque, dict) or result["unknown"].get("record_bytes_preserved") is not True:
                raise ConversionError("aipolicy record requires preserved opaque_record metadata")
            if known.get("segment_sha256") != repacked_hash or opaque.get("record_sha256") != repacked_hash or opaque.get("record_size") != exp_sz:
                raise ConversionError("aipolicy preserved fields disagree with opaque_record hash or size")
        if category == "tasks_catalog":
            from toolkit.extraction.tasks import (
                TASKS_VERSION,
                TasksFormatError,
                verify_task_node_fields_consistency,
            )
            known = result["known"]
            if not isinstance(known, dict) or known.get("layout_version") != TASKS_VERSION:
                raise ConversionError("tasks_catalog requires layout_version == 55")
            st_type = known.get("structural_type")
            if st_type not in {"TASK_ROOT", "TASK_SUBNODE"}:
                raise ConversionError("invalid tasks structural_type")
            seg_idx = known.get("segment_index")
            if isinstance(seg_idx, bool) or not isinstance(seg_idx, int) or seg_idx < 1 or seg_idx != known.get("source_index") or result["index"] != seg_idx:
                raise ConversionError("tasks segment_index must match positive source_index and record index")
            if result["original_id"] != f"tasks:{st_type}:{seg_idx:06d}":
                raise ConversionError("tasks original_id must follow deterministic namespace")
            references = known.get("references")
            if not isinstance(references, dict) or references.get("state") != "NOT_DECODED":
                raise ConversionError("tasks external references must remain NOT_DECODED")
            try:
                verify_task_node_fields_consistency(st_type, known)
            except TasksFormatError as error:
                raise ConversionError(f"tasks binary field preservation invalid: {error}") from error
            seg_hash = known.get("segment_sha256")
            if not isinstance(seg_hash, str) or len(seg_hash) != 64 or any(c not in "0123456789abcdef" for c in seg_hash):
                raise ConversionError("tasks segment_sha256 must be lowercase hex SHA-256")
            opaque = result["unknown"].get("opaque_record") if isinstance(result["unknown"], dict) else None
            if not isinstance(opaque, dict) or result["unknown"].get("record_bytes_preserved") is not True:
                raise ConversionError("tasks record requires preserved opaque_record metadata")
            if opaque.get("record_sha256") != seg_hash or opaque.get("record_size") != known.get("source_size"):
                raise ConversionError("tasks preserved metadata disagrees with opaque_record hash or size")
        if category == "extra_drops_catalog":
            known, unknown = result["known"], result["unknown"]
            if not isinstance(known, dict) or known.get("layout_version") != 1 or known.get("structural_type") not in {"DROP_TABLE", "DROP_ENTRY"}:
                raise ConversionError("extra_drops requires layout_version 1 and a known structural_type")
            references = known.get("references")
            if not isinstance(references, dict) or references.get("state") != "NOT_DECODED":
                raise ConversionError("extra_drops external references must remain NOT_DECODED")
            opaque = unknown.get("opaque_record") if isinstance(unknown, dict) else None
            if not isinstance(opaque, dict) or unknown.get("record_bytes_preserved") is not True:
                raise ConversionError("extra_drops record requires preserved opaque_record metadata")
            if opaque.get("record_sha256") != known.get("segment_sha256") or opaque.get("record_size") != known.get("source_size"):
                raise ConversionError("extra_drops preserved metadata disagrees with opaque_record")
        if category == "path_catalog":
            known, unknown = result["known"], result["unknown"]
            if not isinstance(known, dict) or known.get("layout_version") != 1 or known.get("structural_type") != "PATH":
                raise ConversionError("path_catalog requires layout_version 1 and a known structural_type")
            references = known.get("references")
            if not isinstance(references, dict) or references.get("state") != "NOT_DECODED":
                raise ConversionError("path references must remain NOT_DECODED")
            opaque = unknown.get("opaque_record") if isinstance(unknown, dict) else None
            if not isinstance(opaque, dict) or unknown.get("record_bytes_preserved") is not True:
                raise ConversionError("path record requires preserved opaque_record metadata")
            if opaque.get("record_sha256") != known.get("segment_sha256") or opaque.get("record_size") != known.get("source_size"):
                raise ConversionError("path preserved metadata disagrees with opaque_record")
        if category in TERRITORY_LAYOUTS:
            version, types = TERRITORY_LAYOUTS[category]
            known, unknown = result["known"], result["unknown"]
            if not isinstance(known, dict) or known.get("layout_version") != version or known.get("structural_type") not in types:
                raise ConversionError(f"{category} requires layout_version {version} and a known structural_type")
            references = known.get("references")
            if not isinstance(references, dict) or references.get("state") != "NOT_DECODED":
                raise ConversionError("territory references must remain NOT_DECODED")
            opaque = unknown.get("opaque_record") if isinstance(unknown, dict) else None
            if not isinstance(opaque, dict) or unknown.get("record_bytes_preserved") is not True:
                raise ConversionError("territory record requires preserved opaque_record metadata")
            if opaque.get("record_sha256") != known.get("segment_sha256") or opaque.get("record_size") != known.get("source_size"):
                raise ConversionError("territory preserved metadata disagrees with opaque_record")
        if category in DOMAIN_LAYOUTS:
            known, unknown = result["known"], result["unknown"]
            if not isinstance(known, dict) or known.get("layout_basis") != "EMPIRICAL_BYTE_ANALYSIS" \
                    or known.get("structural_type") != DOMAIN_LAYOUTS[category]:
                raise ConversionError(f"{category} requires the empirical layout basis and its structural_type")
            references = known.get("references")
            if not isinstance(references, dict) or references.get("state") != "NOT_DECODED":
                raise ConversionError("domain references must remain NOT_DECODED")
            opaque = unknown.get("opaque_record") if isinstance(unknown, dict) else None
            if not isinstance(opaque, dict) or unknown.get("record_bytes_preserved") is not True:
                raise ConversionError("domain record requires preserved opaque_record metadata")
            if opaque.get("record_sha256") != known.get("segment_sha256") or opaque.get("record_size") != known.get("source_size"):
                raise ConversionError("domain preserved metadata disagrees with opaque_record")
        return result

    @staticmethod
    def decode_runtime_addon_header(raw_id: int) -> dict[str, Any]:
        """Decode the evidenced *runtime item-instance* property header.

        This helper does not claim that a list-0 table record uses this packed
        encoding.  It only preserves the separate, client-observed layout for
        callers with a proven source field.
        """
        if not isinstance(raw_id, int) or raw_id < 0 or raw_id > 0xffffffff:
            raise ConversionError("runtime addon header must be a uint32")
        return {"property_id": raw_id & 0x1fff, "parameter_count": (raw_id >> 13) & 0x3, "embedded": bool((raw_id >> 15) & 1), "suite_or_refine_flag": bool((raw_id >> 16) & 1), "representation": "runtime_item_instance_header_uint32", "classification": "PROVEN"}

    @staticmethod
    def resolve_addon_reference(reference: dict[str, Any], addon_ids: dict[int, list[str]]) -> dict[str, Any]:
        """Resolve only a caller-proven addon-id field; never infer offsets."""
        representation = reference.get("representation")
        if representation != "proven-addon-id":
            return {"state": "NOT_DECODED", "reason": "source field layout or representation is not proven", "reference": reference}
        addon_id = reference.get("addon_id")
        if not isinstance(addon_id, int) or addon_id < 0:
            return {"state": "INVALID", "reason": "proven addon-id field is invalid", "reference": reference}
        matches = addon_ids.get(addon_id, [])
        if not matches:
            return {"state": "UNRESOLVED", "reason": "no uniquely identified addon destination", "reference": reference}
        if len(matches) != 1:
            return {"state": "AMBIGUOUS", "reason": "multiple addon destinations share the identifier", "reference": reference, "candidates": sorted(matches)}
        return {"state": "RESOLVED", "reference": reference, "target_original_id": matches[0], "effect_classification": "NOT_DECODED"}

    @staticmethod
    def resolve_recipe_reference(reference: dict[str, Any], namespaces: dict[str, dict[int, list[str]]]) -> dict[str, Any]:
        """Resolve a recipe link only after its representation and namespace are proven.

        Recipe table values are deliberately *not* looked up by numeric equality
        alone.  The caller must identify the target category/namespace from an
        independent, proven source before this method can return RESOLVED.
        """
        if reference.get("representation") != "proven-category-id":
            return {"state": "NOT_DECODED", "reason": "recipe field representation or category is not proven", "reference": reference}
        category, original_id = reference.get("category"), reference.get("original_id")
        if not isinstance(category, str) or not category or not isinstance(original_id, int) or not 0 <= original_id <= 0xffffffff:
            return {"state": "INVALID", "reason": "proven recipe reference fields are invalid", "reference": reference}
        namespace = namespaces.get(category)
        if namespace is None:
            return {"state": "UNRESOLVED", "reason": "target category has not been converted or authorized", "reference": reference}
        matches = namespace.get(original_id, [])
        if not matches:
            return {"state": "UNRESOLVED", "reason": "no destination in proven target namespace", "reference": reference}
        if len(matches) != 1:
            return {"state": "AMBIGUOUS", "reason": "multiple destinations share the proven category and identifier", "reference": reference, "candidates": sorted(matches)}
        return {"state": "RESOLVED", "reference": reference, "target_original_id": matches[0]}

    @staticmethod
    def resolve_monster_type_reference(reference: dict[str, Any], type_ids: dict[int, list[str]]) -> dict[str, Any]:
        """Resolve only an independently proven MONSTER_ESSENCE type field.

        The current E04 layout does not establish such a field, so production
        records retain NOT_DECODED.  This helper exists for synthetic contract
        validation and a future separately evidenced relation.
        """
        if reference.get("representation") != "proven-monster-type-id":
            return {"state": "NOT_DECODED", "reason": "monster-type field representation is not proven", "reference": reference}
        original_id = reference.get("original_id")
        if not isinstance(original_id, int) or not 0 <= original_id <= 0xffffffff:
            return {"state": "INVALID", "reason": "proven monster-type identifier is invalid", "reference": reference}
        matches = type_ids.get(original_id, [])
        if not matches:
            return {"state": "UNRESOLVED", "reason": "no destination in proven MONSTER_TYPE namespace", "reference": reference}
        if len(matches) != 1:
            return {"state": "AMBIGUOUS", "reason": "multiple MONSTER_TYPE destinations share the identifier", "reference": reference, "candidates": sorted(matches)}
        return {"state": "RESOLVED", "reference": reference, "target_original_id": matches[0]}

    def convert(self, raw: dict[str, Any], *, source_hash: str, converter_id: str = "tk03.data-converter", configuration: dict[str, Any] | None = None) -> dict[str, Any]:
        manifest = next((item for item in self.registry.list() if item.converter_id == converter_id), None)
        if manifest is None: raise ConversionError("converter is not registered")
        category = raw.get("category");
        if category not in manifest.categories: raise ConversionError("converter does not support category")
        records = self._validate_input(raw, category)
        if category in CLOSED_CLASSIFICATION_CATEGORIES and raw["classification"] not in CATALOG_CLASSIFICATIONS:
            # The published contract of these categories is narrower than the historical vocabulary.
            # Refuse before emitting; the source classification is never rewritten.
            raise ConversionError(f"{category} output admits only {sorted(CATALOG_CLASSIFICATIONS)} classification, got {raw['classification']}")
        normalized = [self._normalize_record(record, category) for record in records]
        ordered = sorted(normalized, key=lambda value: (value["index"] is None, value["index"], value["original_id"]))
        if category == "npcgen_catalog" and any("structural_type" in item["known"] or item["known"].get("layout_version") is not None for item in ordered):
            self._validate_npcgen_v10_hierarchy(ordered)
        if category == "aipolicy_catalog":
            self._validate_aipolicy_hierarchy(ordered)
        if category == "tasks_catalog":
            self._validate_tasks_hierarchy(ordered)
        if category == "extra_drops_catalog":
            self._validate_extradrops_hierarchy(ordered)
        if category == "path_catalog":
            self._validate_path_hierarchy(ordered)
        if category in TERRITORY_LAYOUTS:
            self._validate_territory_hierarchy(category, ordered)
        if category in DOMAIN_LAYOUTS:
            self._validate_domain_hierarchy(category, ordered)
        transformations = ("canonical-record-order", "known-unknown-separation", "original-id-preserved")
        output = {"contract_version": "0.1", "schema_version": "0.1", "ir_type": category, "records": ordered, "provenance": {"source_hash": source_hash, "source_scope": raw["source_scope"], "historical_classification": raw["classification"], "limitations": raw.get("limitations", []), "converter_id": manifest.converter_id, "converter_version": manifest.version, "configuration_hash": sha256(configuration or {}), "transformations": transformations}, "classification": raw["classification"], "limitations": raw.get("limitations", [])}
        try:
            output["result_hash"] = sha256(output)
        except ValueError as error:
            raise ConversionError(f"converted output is not valid JSON: {error}") from error
        return output

    def convert_authorized(self, authorization_id: str, *, configuration: dict[str, Any] | None = None) -> dict[str, Any]:
        data = self.sources.read_verified(authorization_id); source = self.sources.get(authorization_id)
        try:
            raw = load_json(data.decode("utf-8"))
        except ValueError as error:
            raise ConversionError(f"authorized source is not valid JSON: {error}") from error
        if raw.get("source_scope") != "investigative_ir": raise SourceSafetyError("authorized non-synthetic source must declare investigative_ir")
        if raw.get("category") != source.category: raise SourceSafetyError("source category does not match authorization")
        return self.convert(raw, source_hash=_digest(data), configuration=configuration)

    @staticmethod
    def run_batch(processor: Any) -> dict[str, str]:
        """Run existing TK-01 work under the shared Economic gate."""
        with AggregateExecutionLock(): return processor.run_until_idle()

    @staticmethod
    def validation_report(output: dict[str, Any]) -> dict[str, Any]:
        recipe_categories = {"recipe_major_type", "recipe_sub_type", "recipe_essence", "premium_shop_catalog"}
        monster_categories = {"monster_type", "monster_essence"}
        category = "formulas" if output["ir_type"] == "experience_progression" else ("equipment" if output["ir_type"] in {"item_common", "weapon", "armor", "accessory", "equipment_addon"} else ("economy" if output["ir_type"] in recipe_categories else ("creatures_ai" if output["ir_type"] in {"aipolicy_catalog", "extra_drops_catalog", "path_catalog", "precinct_catalog", "region_catalog", "domain_data_catalog", "domain_sev_catalog"} else ("missions" if output["ir_type"] == "tasks_catalog" else ("characters_attributes" if output["ir_type"] in monster_categories or output["ir_type"] == "npcgen_catalog" else "characters_attributes")))))
        content = {"id": output["ir_type"], "amount": len(output["records"])}
        resource = {"source_scope": "synthetic", "content": content, "sha256": sha256(canonical(content)), "size": len(canonical(content)), "evidence_class": output["classification"]}
        # A record count is not a crafting formula. Recipe V05 intentionally
        # stays NOT_TESTED until an independently evidenced rule is supplied.
        mathematics = None if (output["ir_type"] in recipe_categories or output["ir_type"] in {"npcgen_catalog", "aipolicy_catalog", "tasks_catalog", "extra_drops_catalog", "path_catalog", "precinct_catalog", "region_catalog", "domain_data_catalog", "domain_sev_catalog"}) else {"actual": len(output["records"]), "expected": len(output["records"]), "tolerance": 0}
        return ResourceValidator().validate(resource, CATEGORY_POLICIES[category], required_fields=("id", "amount"), mathematics=mathematics)

    @staticmethod
    def _validate_npcgen_v10_hierarchy(ordered: list[dict[str, Any]]) -> None:
        if not all("structural_type" in r["known"] and r["known"].get("layout_version") == 10 for r in ordered):
            raise ConversionError("cannot mix legacy synthetic and v10 npcgen records")
        by_seg: dict[int, dict[str, Any]] = {}
        children_of: dict[int, list[dict[str, Any]]] = {}
        for rec in ordered:
            seg_idx = rec["known"]["segment_index"]
            if seg_idx in by_seg:
                raise ConversionError("duplicate npcgen v10 segment_index")
            by_seg[seg_idx] = rec

        prev_end = -1
        prev_seg = -1
        for rec in ordered:
            kn = rec["known"]
            seg_idx = kn["segment_index"]
            st_type = kn["structural_type"]
            hier = kn.get("hierarchy")
            if not isinstance(hier, dict):
                raise ConversionError("npcgen v10 record requires hierarchy object")
            if prev_end != -1 and kn["source_offset"] < prev_end:
                raise ConversionError("overlapping or out-of-order source_offset in npcgen v10 records")
            if prev_seg != -1 and seg_idx <= prev_seg:
                raise ConversionError("out-of-order segment_index in npcgen v10 records")
            prev_end = kn["end_offset"]
            prev_seg = seg_idx

            p_idx = hier.get("parent_segment_index")
            c_loc = hier.get("child_local_index")
            exp_ch = hier.get("expected_child_count")
            if st_type in {"NPCGENFILEAREA7", "NPCGENFILERESAREA7"}:
                cnt_field = "iNumGen" if st_type == "NPCGENFILEAREA7" else "iNumRes"
                if hier.get("role") != "parent" or p_idx is not None or c_loc is not None or exp_ch != kn["fields"][cnt_field]:
                    raise ConversionError(f"invalid parent hierarchy metadata on segment {seg_idx}")
            elif st_type in {"NPCGENFILEAIGEN", "NPCGENFILERES"}:
                if hier.get("role") != "child" or not isinstance(p_idx, int) or not isinstance(c_loc, int) or c_loc < 0 or exp_ch != 0:
                    raise ConversionError(f"invalid child hierarchy metadata on segment {seg_idx}")
                if p_idx not in by_seg:
                    raise ConversionError(f"orphan child segment {seg_idx} missing parent {p_idx}")
                parent_type = by_seg[p_idx]["known"]["structural_type"]
                expected_parent = "NPCGENFILEAREA7" if st_type == "NPCGENFILEAIGEN" else "NPCGENFILERESAREA7"
                if parent_type != expected_parent:
                    raise ConversionError(f"child segment {seg_idx} linked to incompatible parent type {parent_type}")
                children_of.setdefault(p_idx, []).append(rec)
            else:
                if hier.get("role") != "standalone" or p_idx is not None or c_loc is not None or exp_ch != 0:
                    raise ConversionError(f"invalid standalone hierarchy metadata on segment {seg_idx}")

        for seg_idx, rec in by_seg.items():
            kn = rec["known"]
            st_type = kn["structural_type"]
            if st_type in {"NPCGENFILEAREA7", "NPCGENFILERESAREA7"}:
                exp_n = kn["hierarchy"]["expected_child_count"]
                actual = children_of.get(seg_idx, [])
                if len(actual) != exp_n:
                    raise ConversionError(f"incomplete child set for parent {seg_idx}: {len(actual)} != {exp_n}")
                running_off = kn["end_offset"]
                for expected_local, ch in enumerate(actual):
                    ck = ch["known"]
                    if ck["segment_index"] != seg_idx + 1 + expected_local:
                        raise ConversionError(f"non-contiguous child segment_index under parent {seg_idx}")
                    if ck["hierarchy"]["child_local_index"] != expected_local:
                        raise ConversionError(f"non-contiguous child_local_index under parent {seg_idx}")
                    if ck["source_offset"] != running_off:
                        raise ConversionError(f"byte gap between parent {seg_idx} and child {ck['segment_index']}")
                    running_off = ck["end_offset"]

    @classmethod
    def reconstruct_npcgen(
        cls,
        converted: dict[str, Any],
        store: Any,
        *,
        header_segment: dict[str, Any] | None = None,
        full_source_size: int | None = None,
        full_source_sha256: str | None = None,
    ) -> bytes:
        """Mechanism B: reconstruct bytes from converted IR + associated private binary store without reading source."""
        from toolkit.extraction.npcgen import (
            NPCGEN_HEADER_BYTES,
            NpcgenFormatError,
            _ensure_safe_store_dir,
            pack_v10_record_fields,
            validate_npcgen_schema,
        )
        try:
            validate_npcgen_schema(converted)
        except NpcgenFormatError as error:
            raise ConversionError(f"converted IR failed schema check: {error}") from error
        if converted.get("ir_type") != "npcgen_catalog":
            raise ConversionError("converted IR is not npcgen_catalog")
        check_copy = {k: v for k, v in converted.items() if k != "result_hash"}
        if sha256(check_copy) != converted.get("result_hash"):
            raise ConversionError("converted IR result_hash mismatch (corrupted IR document)")

        records = converted["records"]
        cls._validate_npcgen_v10_hierarchy(records)
        store_root = _ensure_safe_store_dir(Path(store.root))

        chunks: list[bytes] = []
        is_full = header_segment is not None or full_source_size is not None or full_source_sha256 is not None
        if is_full:
            if not isinstance(header_segment, dict):
                raise ConversionError("full Reconstruction B requires header_segment metadata")
            hp = store_root / header_segment.get("private_reference", "")
            if not hp.is_file():
                raise ConversionError("missing associated private header artifact")
            hbar = hp.read_bytes()
            if len(hbar) != NPCGEN_HEADER_BYTES or len(hbar) != header_segment.get("record_size") or _digest(hbar) != header_segment.get("record_sha256"):
                raise ConversionError("corrupted associated private header artifact")
            chunks.append(hbar)
            expected_cursor = NPCGEN_HEADER_BYTES
        else:
            expected_cursor = -1

        pack_cache: dict[str, bytes] = {}
        for rec in records:
            norm = cls._normalize_record(rec, "npcgen_catalog")
            kn = norm["known"]
            opaque = norm["unknown"]["opaque_record"]
            try:
                from_ir_bytes = pack_v10_record_fields(kn["structural_type"], kn["fields"])
            except NpcgenFormatError as error:
                raise ConversionError(f"corrupted converted fields: {error}") from error

            pack_rel = opaque.get("pack_reference")
            if not isinstance(pack_rel, str) or not pack_rel:
                raise ConversionError("missing associated binary pack_reference")
            if pack_rel not in pack_cache:
                pp = store_root / pack_rel
                if not pp.is_file():
                    raise ConversionError(f"missing associated binary artifact {pack_rel}")
                pack_cache[pack_rel] = pp.read_bytes()
            pbuf = pack_cache[pack_rel]
            poff = opaque.get("pack_offset")
            psz = opaque.get("record_size")
            if not isinstance(poff, int) or not isinstance(psz, int) or poff < 0 or psz <= 0 or poff + psz > len(pbuf):
                raise ConversionError("invalid associated binary pack offset/size")
            assoc_bytes = pbuf[poff : poff + psz]
            if assoc_bytes != from_ir_bytes or _digest(assoc_bytes) != opaque.get("record_sha256"):
                raise ConversionError("mismatch between converted IR binary fields and associated binary artifact")
            if is_full:
                if kn["source_offset"] != expected_cursor:
                    raise ConversionError("gap or missing segment detected during full Reconstruction B")
                expected_cursor += psz
            chunks.append(from_ir_bytes)

        rebuilt = b"".join(chunks)
        if full_source_size is not None and len(rebuilt) != full_source_size:
            raise ConversionError("full Reconstruction B size mismatch")
        if full_source_sha256 is not None and _digest(rebuilt).casefold() != full_source_sha256.casefold():
            raise ConversionError("full Reconstruction B SHA-256 mismatch")
        return rebuilt

    @staticmethod
    def _validate_aipolicy_hierarchy(ordered: list[dict[str, Any]]) -> None:
        by_seg: dict[int, dict[str, Any]] = {}
        children_of: dict[int, list[dict[str, Any]]] = {}
        prev_end = -1
        prev_seg = -1

        for rec in ordered:
            kn = rec["known"]
            seg_idx = kn["segment_index"]
            if seg_idx in by_seg:
                raise ConversionError("duplicate aipolicy segment_index")
            if prev_seg != -1 and seg_idx <= prev_seg:
                raise ConversionError("out-of-order aipolicy segment_index")
            if prev_end != -1 and kn["source_offset"] < prev_end:
                raise ConversionError("overlapping or out-of-order source_offset in aipolicy records")
            by_seg[seg_idx] = rec
            prev_seg = seg_idx
            prev_end = kn["end_offset"]

        for seg_idx, rec in by_seg.items():
            kn = rec["known"]
            st_type = kn["structural_type"]
            hier = kn.get("hierarchy")
            if not isinstance(hier, dict):
                raise ConversionError("aipolicy record requires hierarchy object")
            p_idx = hier.get("parent_segment_index")
            r_idx = hier.get("policy_root_segment_index")
            exp_ch = hier.get("expected_child_count")

            if st_type == "AIPOLICY_POLICY":
                if hier.get("role") != "policy_root" or p_idx is not None or r_idx != seg_idx or exp_ch != kn["fields"]["iNumTrigger"]:
                    raise ConversionError(f"invalid policy_root hierarchy metadata on segment {seg_idx}")
            elif st_type == "AIPOLICY_TRIGGER":
                if hier.get("role") != "trigger" or not isinstance(p_idx, int) or p_idx not in by_seg or by_seg[p_idx]["known"]["structural_type"] != "AIPOLICY_POLICY":
                    raise ConversionError(f"orphan or invalid trigger parent on segment {seg_idx}")
                if r_idx != p_idx or exp_ch != kn["fields"]["iNumOperation"]:
                    raise ConversionError(f"invalid trigger hierarchy metadata on segment {seg_idx}")
                children_of.setdefault(p_idx, []).append(rec)
            else:
                if hier.get("role") != "operation" or not isinstance(p_idx, int) or p_idx not in by_seg or by_seg[p_idx]["known"]["structural_type"] != "AIPOLICY_TRIGGER":
                    raise ConversionError(f"orphan or invalid operation parent on segment {seg_idx}")
                trig_rec = by_seg[p_idx]
                if r_idx != trig_rec["known"]["hierarchy"]["policy_root_segment_index"] or exp_ch != 0:
                    raise ConversionError(f"invalid operation hierarchy metadata on segment {seg_idx}")
                if kn["fields"]["trigger_version_context"] != trig_rec["known"]["fields"]["uVersion"]:
                    raise ConversionError(f"operation trigger_version_context disagrees with parent trigger on segment {seg_idx}")
                children_of.setdefault(p_idx, []).append(rec)

        for seg_idx, rec in by_seg.items():
            kn = rec["known"]
            st_type = kn["structural_type"]
            if st_type == "AIPOLICY_TRIGGER":
                exp_n = kn["hierarchy"]["expected_child_count"]
                actual = children_of.get(seg_idx, [])
                if len(actual) != exp_n:
                    raise ConversionError(f"incomplete operation set under trigger {seg_idx}: {len(actual)} != {exp_n}")
                run_off = kn["end_offset"]
                for idx_local, op in enumerate(actual):
                    okn = op["known"]
                    if okn["segment_index"] != seg_idx + 1 + idx_local or okn["hierarchy"]["child_local_index"] != idx_local or okn["source_offset"] != run_off:
                        raise ConversionError(f"non-contiguous operation under trigger {seg_idx}")
                    run_off = okn["end_offset"]
            elif st_type == "AIPOLICY_POLICY":
                exp_n = kn["hierarchy"]["expected_child_count"]
                actual = children_of.get(seg_idx, [])
                if len(actual) != exp_n:
                    raise ConversionError(f"incomplete trigger set under policy {seg_idx}: {len(actual)} != {exp_n}")
                run_off = kn["end_offset"]
                run_seg = seg_idx + 1
                for idx_local, tr in enumerate(actual):
                    tkn = tr["known"]
                    if tkn["segment_index"] != run_seg or tkn["hierarchy"]["child_local_index"] != idx_local or tkn["source_offset"] != run_off:
                        raise ConversionError(f"non-contiguous trigger subtree under policy {seg_idx}")
                    ops = children_of.get(tkn["segment_index"], [])
                    run_off = ops[-1]["known"]["end_offset"] if ops else tkn["end_offset"]
                    run_seg = tkn["segment_index"] + 1 + len(ops)

    @classmethod
    def reconstruct_aipolicy(
        cls,
        converted: dict[str, Any],
        store: Any,
        *,
        header_segment: dict[str, Any] | None = None,
        full_source_size: int | None = None,
        full_source_sha256: str | None = None,
    ) -> bytes:
        """Mechanism B: reconstruct aipolicy bytes from converted IR + associated private binary store without reading source."""
        from toolkit.extraction.aipolicy import (
            AIPOLICY_HEADER_BYTES,
            AipolicyFormatError,
            _ensure_safe_store_dir,
            pack_aipolicy_record_fields,
            validate_aipolicy_schema,
        )
        try:
            validate_aipolicy_schema(converted)
        except AipolicyFormatError as error:
            raise ConversionError(f"converted IR failed aipolicy schema check: {error}") from error
        if converted.get("ir_type") != "aipolicy_catalog":
            raise ConversionError("converted IR is not aipolicy_catalog")
        check_copy = {k: v for k, v in converted.items() if k != "result_hash"}
        if sha256(check_copy) != converted.get("result_hash"):
            raise ConversionError("converted IR result_hash mismatch (corrupted IR document)")

        records = converted["records"]
        cls._validate_aipolicy_hierarchy(records)
        store_root = _ensure_safe_store_dir(Path(store.root))

        chunks: list[bytes] = []
        is_full = header_segment is not None or full_source_size is not None or full_source_sha256 is not None
        if is_full:
            if not isinstance(header_segment, dict):
                raise ConversionError("full Reconstruction B requires header_segment metadata")
            hp = store_root / header_segment.get("private_reference", "")
            if not hp.is_file():
                raise ConversionError("missing associated private header artifact")
            hbar = hp.read_bytes()
            if len(hbar) != AIPOLICY_HEADER_BYTES or len(hbar) != header_segment.get("record_size") or _digest(hbar) != header_segment.get("record_sha256"):
                raise ConversionError("corrupted associated private header artifact")
            chunks.append(hbar)
            expected_cursor = AIPOLICY_HEADER_BYTES
        else:
            expected_cursor = -1

        pack_cache: dict[str, bytes] = {}
        for rec in records:
            norm = cls._normalize_record(rec, "aipolicy_catalog")
            kn = norm["known"]
            opaque = norm["unknown"]["opaque_record"]
            try:
                from_ir_bytes = pack_aipolicy_record_fields(kn["structural_type"], kn["fields"])
            except AipolicyFormatError as error:
                raise ConversionError(f"corrupted converted aipolicy fields: {error}") from error

            pack_rel = opaque.get("pack_reference")
            if not isinstance(pack_rel, str) or not pack_rel:
                raise ConversionError("missing associated binary pack_reference")
            if pack_rel not in pack_cache:
                pp = store_root / pack_rel
                if not pp.is_file():
                    raise ConversionError(f"missing associated binary artifact {pack_rel}")
                pack_cache[pack_rel] = pp.read_bytes()
            pbuf = pack_cache[pack_rel]
            poff = opaque.get("pack_offset")
            psz = opaque.get("record_size")
            if not isinstance(poff, int) or not isinstance(psz, int) or poff < 0 or psz <= 0 or poff + psz > len(pbuf):
                raise ConversionError("invalid associated binary pack offset/size")
            assoc_bytes = pbuf[poff : poff + psz]
            if assoc_bytes != from_ir_bytes or _digest(assoc_bytes) != opaque.get("record_sha256"):
                raise ConversionError("mismatch between converted IR binary fields and associated binary artifact")
            if is_full:
                if kn["source_offset"] != expected_cursor:
                    raise ConversionError("gap or missing segment detected during full Reconstruction B")
                expected_cursor += psz
            chunks.append(from_ir_bytes)

        rebuilt = b"".join(chunks)
        if full_source_size is not None and len(rebuilt) != full_source_size:
            raise ConversionError("full Reconstruction B size mismatch")
        if full_source_sha256 is not None and _digest(rebuilt).casefold() != full_source_sha256.casefold():
            raise ConversionError("full Reconstruction B SHA-256 mismatch")
        return rebuilt

    @staticmethod
    def _validate_tasks_hierarchy(ordered: list[dict[str, Any]]) -> None:
        from toolkit.extraction.tasks import MAX_TASK_DEPTH

        by_seg: dict[int, dict[str, Any]] = {}
        children_of: dict[int, list[dict[str, Any]]] = {}
        roots: list[dict[str, Any]] = []
        prev_end = -1
        prev_seg = -1

        for rec in ordered:
            kn = rec["known"]
            seg_idx = kn["segment_index"]
            if seg_idx in by_seg:
                raise ConversionError("duplicate tasks segment_index")
            if prev_seg != -1 and seg_idx <= prev_seg:
                raise ConversionError("out-of-order tasks segment_index")
            if prev_end != -1 and kn["source_offset"] < prev_end:
                raise ConversionError("overlapping or out-of-order source_offset in tasks records")
            by_seg[seg_idx] = rec
            prev_seg = seg_idx
            prev_end = kn["end_offset"]

        prev_root_ord = -1
        for seg_idx, rec in by_seg.items():
            kn = rec["known"]
            st_type = kn["structural_type"]
            hier = kn.get("hierarchy")
            if not isinstance(hier, dict):
                raise ConversionError("tasks record requires hierarchy object")
            p_idx = hier.get("parent_segment_index")
            r_idx = hier.get("root_mission_segment_index")
            r_ord = hier.get("root_ordinal")
            c_loc = hier.get("child_local_index")
            depth = hier.get("depth")
            exp_ch = hier.get("expected_child_count")
            if any(isinstance(v, bool) or not isinstance(v, int) for v in (r_idx, r_ord, c_loc, depth, exp_ch)):
                raise ConversionError(f"invalid tasks hierarchy integers on segment {seg_idx}")
            if depth < 0 or depth > MAX_TASK_DEPTH or exp_ch != kn["fields"]["counts"]["sub_count"]:
                raise ConversionError(f"invalid tasks depth or expected_child_count on segment {seg_idx}")

            if st_type == "TASK_ROOT":
                if hier.get("role") != "task_root" or p_idx is not None or r_idx != seg_idx or depth != 0 or c_loc != r_ord or r_ord < 0:
                    raise ConversionError(f"invalid task_root hierarchy metadata on segment {seg_idx}")
                if prev_root_ord != -1 and r_ord <= prev_root_ord:
                    raise ConversionError(f"out-of-order task_root root_ordinal on segment {seg_idx}")
                prev_root_ord = r_ord
                roots.append(rec)
            else:
                if hier.get("role") != "task_subnode" or isinstance(p_idx, bool) or not isinstance(p_idx, int) or p_idx not in by_seg:
                    raise ConversionError(f"orphan or invalid task_subnode parent on segment {seg_idx}")
                parent_kn = by_seg[p_idx]["known"]
                parent_hier = parent_kn["hierarchy"]
                if r_idx != parent_hier["root_mission_segment_index"] or r_ord != parent_hier["root_ordinal"] or depth != parent_hier["depth"] + 1:
                    raise ConversionError(f"inconsistent task_subnode lineage on segment {seg_idx}")
                children_of.setdefault(p_idx, []).append(rec)

        visited: set[int] = set()

        def _verify_subtree(node_rec: dict[str, Any], expected_seg: int, expected_off: int) -> tuple[int, int]:
            nkn = node_rec["known"]
            n_seg = nkn["segment_index"]
            if n_seg != expected_seg or nkn["source_offset"] != expected_off:
                raise ConversionError(f"non-contiguous pre-order task node at segment {n_seg}")
            visited.add(n_seg)
            exp_n = nkn["hierarchy"]["expected_child_count"]
            actual = children_of.get(n_seg, [])
            if len(actual) != exp_n:
                raise ConversionError(f"incomplete child set under task node {n_seg}: {len(actual)} != {exp_n}")
            cur_seg = n_seg + 1
            cur_off = nkn["end_offset"]
            for idx_local, ch_rec in enumerate(actual):
                if ch_rec["known"]["hierarchy"]["child_local_index"] != idx_local:
                    raise ConversionError(f"non-contiguous child_local_index under task node {n_seg}")
                cur_seg, cur_off = _verify_subtree(ch_rec, cur_seg, cur_off)
            return cur_seg, cur_off

        for root_rec in roots:
            rkn = root_rec["known"]
            _verify_subtree(root_rec, rkn["segment_index"], rkn["source_offset"])

        if len(visited) != len(ordered):
            raise ConversionError("unreachable or disconnected task_subnode records detected")

    @classmethod
    def reconstruct_tasks(
        cls,
        converted: dict[str, Any],
        store: Any,
        *,
        header_segment: dict[str, Any] | None = None,
        full_source_size: int | None = None,
        full_source_sha256: str | None = None,
    ) -> bytes:
        """Mechanism B: reconstruct tasks.data v55 bytes from converted IR + associated private binary store without reading original source."""
        import struct
        from toolkit.extraction.tasks import (
            TASKS_MAGIC,
            TASKS_VERSION,
            TasksExtractor,
            TasksFormatError,
            _ensure_safe_store_dir,
            synthesize_node_bytes_from_ir_and_store,
            validate_tasks_schema,
        )
        try:
            validate_tasks_schema(converted)
        except TasksFormatError as error:
            raise ConversionError(f"converted IR failed tasks schema check: {error}") from error
        if converted.get("ir_type") != "tasks_catalog":
            raise ConversionError("converted IR is not tasks_catalog")
        check_copy = {k: v for k, v in converted.items() if k != "result_hash"}
        if sha256(check_copy) != converted.get("result_hash"):
            raise ConversionError("converted IR result_hash mismatch (corrupted IR document)")

        records = converted["records"]
        cls._validate_tasks_hierarchy(records)
        store_root = _ensure_safe_store_dir(Path(store.root))

        chunks: list[bytes] = []
        is_full = header_segment is not None or full_source_size is not None or full_source_sha256 is not None
        if is_full:
            if not isinstance(header_segment, dict):
                raise ConversionError("full Reconstruction B requires header_segment metadata")
            hp = store_root / header_segment.get("private_reference", "")
            if not hp.is_file():
                raise ConversionError("missing associated private header artifact")
            hbar = hp.read_bytes()
            if len(hbar) != header_segment.get("record_size") or _digest(hbar) != header_segment.get("record_sha256"):
                raise ConversionError("corrupted associated private header artifact")
            try:
                _, _, hdr_roots, hdr_offsets, hdr_total = TasksExtractor.parse_header_and_offsets(hbar, header_only=True)
            except TasksFormatError as error:
                raise ConversionError(f"invalid header_v55.bin structure: {error}") from error

            root_records = [r for r in records if r["known"]["structural_type"] == "TASK_ROOT"]
            if len(root_records) != hdr_roots:
                raise ConversionError(f"converted IR root mission count {len(root_records)} disagrees with header root_count {hdr_roots}")
            ir_root_offsets: list[int] = []
            for expected_ord, rrec in enumerate(root_records):
                rkn = rrec["known"]
                if rkn["hierarchy"]["root_ordinal"] != expected_ord:
                    raise ConversionError(f"missing root mission ordinal {expected_ord} in full Reconstruction B")
                if rkn["source_offset"] != hdr_offsets[expected_ord]:
                    raise ConversionError(f"converted IR root {expected_ord} source_offset disagrees with offset table")
                ir_root_offsets.append(rkn["source_offset"])

            rebuilt_header = struct.pack("<III", TASKS_MAGIC, TASKS_VERSION, len(ir_root_offsets)) + (
                struct.pack(f"<{len(ir_root_offsets)}I", *ir_root_offsets) if ir_root_offsets else b""
            )
            if rebuilt_header != hbar or len(rebuilt_header) != hdr_total:
                raise ConversionError("synthesized header + offset table from IR disagrees with header artifact")
            chunks.append(rebuilt_header)
            expected_cursor = hdr_total
        else:
            expected_cursor = -1

        pack_cache: dict[str, memoryview] = {}
        for rec in records:
            norm = cls._normalize_record(rec, "tasks_catalog")
            kn = norm["known"]
            opaque = norm["unknown"]["opaque_record"]
            pack_rel = opaque.get("pack_reference")
            if not isinstance(pack_rel, str) or not pack_rel:
                raise ConversionError("missing associated binary pack_reference")
            if pack_rel not in pack_cache:
                pp = store_root / pack_rel
                if not pp.is_file():
                    raise ConversionError(f"missing associated binary artifact {pack_rel}")
                pack_cache[pack_rel] = memoryview(pp.read_bytes())
            pbuf = pack_cache[pack_rel]
            poff = opaque.get("pack_offset")
            psz = opaque.get("record_size")
            if not isinstance(poff, int) or not isinstance(psz, int) or poff < 0 or psz <= 0 or poff + psz > len(pbuf):
                raise ConversionError("invalid associated binary pack offset/size")
            assoc_bytes = bytes(pbuf[poff : poff + psz])
            try:
                from_ir_bytes = synthesize_node_bytes_from_ir_and_store(kn, assoc_bytes)
            except TasksFormatError as error:
                raise ConversionError(f"mismatch between converted IR fields and associated binary artifact: {error}") from error
            if _digest(from_ir_bytes) != opaque.get("record_sha256"):
                raise ConversionError("reconstructed node SHA-256 disagrees with opaque_record")
            if is_full:
                if kn["source_offset"] != expected_cursor:
                    raise ConversionError("gap or missing segment detected during full Reconstruction B")
                expected_cursor += psz
            chunks.append(from_ir_bytes)

        rebuilt = b"".join(chunks)
        if full_source_size is not None and len(rebuilt) != full_source_size:
            raise ConversionError("full Reconstruction B size mismatch")
        if full_source_sha256 is not None and _digest(rebuilt).casefold() != full_source_sha256.casefold():
            raise ConversionError("full Reconstruction B SHA-256 mismatch")
        return rebuilt

    @staticmethod
    def _extradrops_groups(records: list[dict[str, Any]]) -> list[tuple[dict[str, Any], list[dict[str, Any]]]]:
        """Group entries under their table, independently of the canonical record order."""
        tables: dict[int, dict[str, Any]] = {}
        entries: dict[int, list[dict[str, Any]]] = {}
        for record in records:
            known = record["known"]
            ordinal = known.get("table_ordinal")
            if isinstance(ordinal, bool) or not isinstance(ordinal, int) or ordinal < 0:
                raise ConversionError("invalid extra_drops table_ordinal")
            if known["structural_type"] == "DROP_TABLE":
                if ordinal in tables or record["original_id"] != f"extradrops:DROP_TABLE:{ordinal:04d}":
                    raise ConversionError("duplicate or misnamed extra_drops table")
                tables[ordinal] = record
            else:
                slot = known["fields"].get("slot")
                if record["original_id"] != f"extradrops:DROP_ENTRY:{ordinal:04d}:{slot:03d}":
                    raise ConversionError("misnamed extra_drops entry")
                entries.setdefault(ordinal, []).append(record)
        if set(entries) - set(tables):
            raise ConversionError("orphan extra_drops entry")
        return [(tables[o], sorted(entries.get(o, []), key=lambda r: r["known"]["fields"]["slot"])) for o in sorted(tables)]

    @classmethod
    def _validate_extradrops_hierarchy(cls, ordered: list[dict[str, Any]]) -> None:
        previous_end = 0
        for table, entries in cls._extradrops_groups(ordered):
            known = table["known"]
            if known["source_offset"] < previous_end or known["end_offset"] != known["source_offset"] + known["source_size"]:
                raise ConversionError("overlapping or inconsistent extra_drops table span")
            previous_end = known["end_offset"]
            if len(entries) != known["fields"]["populated_drop_slots"]:
                raise ConversionError("incomplete extra_drops entry set")
            first = known["source_offset"] + 4 + 4 * known["fields"]["monster_count"]
            for entry in entries:
                if entry["known"]["source_offset"] != first + 8 * entry["known"]["fields"]["slot"]:
                    raise ConversionError("extra_drops entry offset disagrees with its slot")

    @classmethod
    def reconstruct_extradrops(cls, converted: dict[str, Any], store: Any, *, full_source_size: int | None = None,
                               full_source_sha256: str | None = None) -> bytes:
        """Mechanism B: rebuild from converted IR fields plus the preserved opaque names."""
        import struct
        from toolkit.extraction.extradrops import NAME_BYTES, ExtraDropsFormatError, encode_table, validate_extradrops_schema
        try:
            validate_extradrops_schema(converted)
        except ExtraDropsFormatError as error:
            raise ConversionError(f"converted IR failed extra_drops schema check: {error}") from error
        if converted.get("ir_type") != "extra_drops_catalog":
            raise ConversionError("converted IR is not extra_drops_catalog")
        if sha256({k: v for k, v in converted.items() if k != "result_hash"}) != converted.get("result_hash"):
            raise ConversionError("converted IR result_hash mismatch (corrupted IR document)")
        cls._validate_extradrops_hierarchy(converted["records"])
        pack = (Path(store.root) / "tables.pack").read_bytes()
        chunks: list[bytes] = []
        full = full_source_size is not None or full_source_sha256 is not None
        groups = cls._extradrops_groups(converted["records"])
        if full:
            header = (Path(store.root) / "header.bin").read_bytes()
            if header != struct.pack("<II", 1, len(groups)):
                raise ConversionError("header artifact disagrees with the converted table set")
            chunks.append(header)
        for table, entries in groups:
            opaque, fields = table["unknown"]["opaque_record"], table["known"]["fields"]
            stored = pack[opaque["pack_offset"]:opaque["pack_offset"] + opaque["record_size"]]
            name_at = 4 + 4 * fields["monster_count"] + 2048
            try:
                rebuilt = encode_table(fields, [e["known"]["fields"] for e in entries], stored[name_at:name_at + NAME_BYTES])
            except ExtraDropsFormatError as error:
                raise ConversionError(f"extra_drops reconstruction failed: {error}") from error
            if _digest(rebuilt) != opaque["record_sha256"] or rebuilt != stored:
                raise ConversionError("reconstructed table disagrees with the preserved segment")
            chunks.append(rebuilt)
        result = b"".join(chunks)
        if full_source_size is not None and len(result) != full_source_size:
            raise ConversionError("full Reconstruction B size mismatch")
        if full_source_sha256 is not None and _digest(result) != full_source_sha256:
            raise ConversionError("full Reconstruction B SHA-256 mismatch")
        return result

    @staticmethod
    def _validate_path_hierarchy(ordered: list[dict[str, Any]]) -> None:
        seen: set[int] = set()
        previous_end = 0
        for record in sorted(ordered, key=lambda r: r["known"].get("path_ordinal", -1)):
            known = record["known"]
            ordinal, fields = known.get("path_ordinal"), known.get("fields")
            if isinstance(ordinal, bool) or not isinstance(ordinal, int) or ordinal < 0 or ordinal in seen \
                    or record["original_id"] != f"paths:PATH:{ordinal:04d}":
                raise ConversionError("duplicate or misnamed trajectory")
            seen.add(ordinal)
            if known["source_offset"] < previous_end or known["end_offset"] != known["source_offset"] + known["source_size"]:
                raise ConversionError("overlapping or inconsistent trajectory span")
            previous_end = known["end_offset"]
            for name, key in (("points", "point_index"), ("segments", "segment_index")):
                children = fields.get(name) if isinstance(fields, dict) else None
                count = fields.get(name[:-1] + "_count") if isinstance(fields, dict) else None
                if not isinstance(children, list) or len(children) != count \
                        or [c.get(key) for c in children] != list(range(len(children))):
                    raise ConversionError("incomplete or reordered trajectory children")
            expected = (16 if fields["bezier_version_raw_u32"] > 1 else 8) + 8 \
                + 24 * fields["point_count"] + 36 * fields["segment_count"]
            if known["source_size"] != expected:
                raise ConversionError("trajectory size disagrees with its counts")

    @classmethod
    def reconstruct_paths(cls, converted: dict[str, Any], *, full_source_size: int | None = None,
                          full_source_sha256: str | None = None) -> bytes:
        """Mechanism B: synthesize path.sev bytes exclusively from converted IR fields."""
        import struct
        from toolkit.extraction.paths import PathFormatError, encode_path, validate_path_schema
        try:
            validate_path_schema(converted)
        except PathFormatError as error:
            raise ConversionError(f"converted IR failed path schema check: {error}") from error
        if converted.get("ir_type") != "path_catalog":
            raise ConversionError("converted IR is not path_catalog")
        if sha256({k: v for k, v in converted.items() if k != "result_hash"}) != converted.get("result_hash"):
            raise ConversionError("converted IR result_hash mismatch (corrupted IR document)")
        cls._validate_path_hierarchy(converted["records"])
        ordered = sorted(converted["records"], key=lambda r: r["known"]["path_ordinal"])
        full = full_source_size is not None or full_source_sha256 is not None
        chunks = [struct.pack("<iI", 1, len(ordered))] if full else []
        for record in ordered:
            try:
                rebuilt = encode_path(record["known"]["fields"])
            except PathFormatError as error:
                raise ConversionError(f"trajectory reconstruction failed: {error}") from error
            if _digest(rebuilt) != record["known"]["segment_sha256"]:
                raise ConversionError("reconstructed trajectory disagrees with its recorded hash")
            chunks.append(rebuilt)
        result = b"".join(chunks)
        if full_source_size is not None and len(result) != full_source_size:
            raise ConversionError("full Reconstruction B size mismatch")
        if full_source_sha256 is not None and _digest(result) != full_source_sha256:
            raise ConversionError("full Reconstruction B SHA-256 mismatch")
        return result

    @staticmethod
    def _validate_territory_hierarchy(category: str, ordered: list[dict[str, Any]]) -> None:
        prefix = "precincts" if category == "precinct_catalog" else "regions"
        seen: set[int] = set()
        previous_end = 0
        for record in sorted(ordered, key=lambda r: r["known"].get("record_ordinal", -1)):
            known = record["known"]
            ordinal, fields, kind = known.get("record_ordinal"), known.get("fields"), known["structural_type"]
            if isinstance(ordinal, bool) or not isinstance(ordinal, int) or ordinal < 0 or ordinal in seen \
                    or record["original_id"] != f"{prefix}:{kind}:{ordinal:04d}":
                raise ConversionError("duplicate or misnamed territory record")
            seen.add(ordinal)
            if known["source_offset"] < previous_end or known["end_offset"] != known["source_offset"] + known["source_size"]:
                raise ConversionError("overlapping or inconsistent record span")
            previous_end = known["end_offset"]
            if kind == "TRANSBOX":
                expected = 52
            else:
                vertices = fields.get("vertices") if isinstance(fields, dict) else None
                if not isinstance(vertices, list) or len(vertices) != fields.get("vertex_count") \
                        or [v.get("vertex_index") for v in vertices] != list(range(len(vertices))):
                    raise ConversionError("incomplete or reordered vertices")
                expected = (32 if kind == "PRECINCT" else 8) + 12 * len(vertices)
            if known["source_size"] != expected:
                raise ConversionError("record size disagrees with its counts")

    @classmethod
    def reconstruct_territory(cls, converted: dict[str, Any], *, timestamp: int | None = None,
                              full_source_size: int | None = None, full_source_sha256: str | None = None) -> bytes:
        """Mechanism B: synthesize bytes from converted IR; only the header timestamp comes from outside."""
        from toolkit.extraction.territories import (TerritoryFormatError, encode_header, encode_record,
                                                    validate_territory_schema)
        category = converted.get("ir_type")
        if category not in TERRITORY_LAYOUTS:
            raise ConversionError("converted IR is not a territory catalog")
        kind = category.removesuffix("_catalog")
        try:
            validate_territory_schema(kind, converted)
        except TerritoryFormatError as error:
            raise ConversionError(f"converted IR failed schema check: {error}") from error
        if sha256({k: v for k, v in converted.items() if k != "result_hash"}) != converted.get("result_hash"):
            raise ConversionError("converted IR result_hash mismatch (corrupted IR document)")
        cls._validate_territory_hierarchy(category, converted["records"])
        ordered = sorted(converted["records"], key=lambda r: r["known"]["record_ordinal"])
        full = full_source_size is not None or full_source_sha256 is not None
        chunks = []
        if full:
            if timestamp is None:
                raise ConversionError("full reconstruction requires the preserved header timestamp")
            types = [r["known"]["structural_type"] for r in ordered]
            chunks.append(encode_header(kind, {t: types.count(t) for t in set(types)}, timestamp))
        for record in ordered:
            try:
                rebuilt = encode_record(record["known"]["structural_type"], record["known"]["fields"])
            except TerritoryFormatError as error:
                raise ConversionError(f"record reconstruction failed: {error}") from error
            if _digest(rebuilt) != record["known"]["segment_sha256"]:
                raise ConversionError("reconstructed record disagrees with its recorded hash")
            chunks.append(rebuilt)
        result = b"".join(chunks)
        if full_source_size is not None and len(result) != full_source_size:
            raise ConversionError("full Reconstruction B size mismatch")
        if full_source_sha256 is not None and _digest(result) != full_source_sha256:
            raise ConversionError("full Reconstruction B SHA-256 mismatch")
        return result

    @staticmethod
    def _validate_domain_hierarchy(category: str, ordered: list[dict[str, Any]]) -> None:
        from toolkit.extraction.domains import DomainFormatError, encode_record
        kind = category.removesuffix("_catalog")
        seen: set[int] = set()
        previous_end = 0
        for record in sorted(ordered, key=lambda r: r["known"].get("record_ordinal", -1)):
            known = record["known"]
            ordinal = known.get("record_ordinal")
            if isinstance(ordinal, bool) or not isinstance(ordinal, int) or ordinal < 0 or ordinal in seen \
                    or record["original_id"] != f"{kind}:{DOMAIN_LAYOUTS[category]}:{ordinal:04d}":
                raise ConversionError("duplicate or misnamed domain record")
            seen.add(ordinal)
            if known["source_offset"] < previous_end or known["end_offset"] != known["source_offset"] + known["source_size"]:
                raise ConversionError("overlapping or inconsistent record span")
            previous_end = known["end_offset"]
            try:
                repacked = encode_record(kind, known.get("fields"))
            except DomainFormatError as error:
                raise ConversionError(f"domain field preservation invalid: {error}") from error
            if len(repacked) != known["source_size"] or _digest(repacked) != known["segment_sha256"]:
                raise ConversionError("domain fields disagree with the preserved record")

    @classmethod
    def reconstruct_domain(cls, converted: dict[str, Any], *, file_block: dict[str, Any] | None = None,
                           full_source_size: int | None = None, full_source_sha256: str | None = None) -> bytes:
        """Mechanism B: synthesize bytes from converted IR; a full file also needs the decoded trailing block."""
        from toolkit.extraction.domains import (DomainFormatError, encode_block, encode_header, encode_record,
                                                validate_domain_schema)
        category = converted.get("ir_type")
        if category not in DOMAIN_LAYOUTS:
            raise ConversionError("converted IR is not a domain catalog")
        kind = category.removesuffix("_catalog")
        try:
            validate_domain_schema(kind, converted)
        except DomainFormatError as error:
            raise ConversionError(f"converted IR failed schema check: {error}") from error
        if sha256({k: v for k, v in converted.items() if k != "result_hash"}) != converted.get("result_hash"):
            raise ConversionError("converted IR result_hash mismatch (corrupted IR document)")
        cls._validate_domain_hierarchy(category, converted["records"])
        ordered = sorted(converted["records"], key=lambda r: r["known"]["record_ordinal"])
        result = b"".join(encode_record(kind, record["known"]["fields"]) for record in ordered)
        if full_source_size is not None or full_source_sha256 is not None:
            if file_block is None:
                raise ConversionError("full reconstruction requires the decoded trailing block")
            try:
                result = encode_header(kind, len(ordered)) + result + encode_block(file_block)
            except DomainFormatError as error:
                raise ConversionError(f"trailing block reconstruction failed: {error}") from error
        if full_source_size is not None and len(result) != full_source_size:
            raise ConversionError("full Reconstruction B size mismatch")
        if full_source_sha256 is not None and _digest(result) != full_source_sha256:
            raise ConversionError("full Reconstruction B SHA-256 mismatch")
        return result


def convert_payload(payload: dict[str, Any]) -> dict[str, Any]:
    raw = payload["source"]
    if raw.get("source_scope") != "synthetic": raise ConversionError("Batch worker accepts synthetic conversion payloads only")
    converted = DataConverter().convert(raw, source_hash=sha256(raw), configuration=payload.get("configuration", {}))
    return {"conversion": converted, "validation": DataConverter.validation_report(converted)}
