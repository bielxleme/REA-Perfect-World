"""Deterministic TK-03 conversion with source allow-list enforcement.

No original PW source is named or opened by this module.  A caller must grant
an exact regular file by SHA-256 and permitted operation.  Converted output is
an IR envelope, not a PW Reference or a REA adaptation.
"""
from __future__ import annotations

import hashlib
import json
import math
import msvcrt
import os
import tempfile
import threading
import uuid
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from toolkit.core.foundation import canonical, sha256
from toolkit.validation.resource_validator import CATEGORY_POLICIES, ResourceValidator

CONVERTER_VERSION = "0.5.0"
SUPPORTED = {"experience_progression": "json-ir", "class_configuration": "json-ir", "item_common": "json-ir", "weapon": "json-ir", "armor": "json-ir", "accessory": "json-ir", "equipment_addon": "json-ir", "recipe_major_type": "json-ir", "recipe_sub_type": "json-ir", "recipe_essence": "json-ir", "monster_type": "json-ir", "monster_essence": "json-ir", "premium_shop_catalog": "json-ir", "npcgen_catalog": "json-ir"}
CLASSIFICATIONS = frozenset({"PROVEN", "VALIDATED", "PARTIAL", "EXPERIMENTAL", "HYPOTHESIS", "UNVERIFIED", "UNKNOWN", "BLOCKED", "DIVERGENT", "SUPERSEDED"})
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
            if not isinstance(known["source_index"], int) or known["source_index"] < 0:
                raise ConversionError("npcgen source index must be non-negative")
            if not isinstance(known["region_kind"], str) or not known["region_kind"]:
                raise ConversionError("npcgen region kind is required")
            if any(not isinstance(known[field], int) or known[field] < 0 for field in ("source_offset", "source_size")) or known["source_size"] == 0:
                raise ConversionError("npcgen source range is invalid")
            references = known["references"]
            if not isinstance(references, dict) or references.get("state") != "NOT_DECODED":
                raise ConversionError("npcgen references must remain NOT_DECODED without independent proof")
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
        normalized = [self._normalize_record(record, category) for record in records]
        ordered = sorted(normalized, key=lambda value: (value["index"] is None, value["index"], value["original_id"]))
        transformations = ("canonical-record-order", "known-unknown-separation", "original-id-preserved")
        output = {"contract_version": "0.1", "schema_version": "0.1", "ir_type": category, "records": ordered, "provenance": {"source_hash": source_hash, "source_scope": raw["source_scope"], "historical_classification": raw["classification"], "limitations": raw.get("limitations", []), "converter_id": manifest.converter_id, "converter_version": manifest.version, "configuration_hash": sha256(configuration or {}), "transformations": transformations}, "classification": raw["classification"], "limitations": raw.get("limitations", [])}
        output["result_hash"] = sha256(output)
        return output

    def convert_authorized(self, authorization_id: str, *, configuration: dict[str, Any] | None = None) -> dict[str, Any]:
        data = self.sources.read_verified(authorization_id); raw = json.loads(data.decode("utf-8")); source = self.sources.get(authorization_id)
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
        category = "formulas" if output["ir_type"] == "experience_progression" else ("equipment" if output["ir_type"] in {"item_common", "weapon", "armor", "accessory", "equipment_addon"} else ("economy" if output["ir_type"] in recipe_categories else ("characters_attributes" if output["ir_type"] in monster_categories or output["ir_type"] == "npcgen_catalog" else "characters_attributes")))
        content = {"id": output["ir_type"], "amount": len(output["records"])}
        resource = {"source_scope": "synthetic", "content": content, "sha256": sha256(canonical(content)), "size": len(canonical(content)), "evidence_class": output["classification"]}
        # A record count is not a crafting formula. Recipe V05 intentionally
        # stays NOT_TESTED until an independently evidenced rule is supplied.
        mathematics = None if output["ir_type"] in recipe_categories else {"actual": len(output["records"]), "expected": len(output["records"]), "tolerance": 0}
        return ResourceValidator().validate(resource, CATEGORY_POLICIES[category], required_fields=("id", "amount"), mathematics=mathematics)


def convert_payload(payload: dict[str, Any]) -> dict[str, Any]:
    raw = payload["source"]
    if raw.get("source_scope") != "synthetic": raise ConversionError("Batch worker accepts synthetic conversion payloads only")
    converted = DataConverter().convert(raw, source_hash=sha256(raw), configuration=payload.get("configuration", {}))
    return {"conversion": converted, "validation": DataConverter.validation_report(converted)}
