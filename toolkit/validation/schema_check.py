"""Standard-library interpreter for the JSON Schema subset used by the toolkit contracts.

It is not an independent validator.  It fails on any keyword it does not implement, and it
claims no general ECMA-262 conformance: the only regular-expression adjustment is that an
anchoring ``$`` means the absolute end of the string (Python would also accept a final newline).
Validation never converts values, so ``1.0`` satisfies ``integer`` while the document, and
therefore its canonical hash, stays exactly as supplied.  Binary-layout requirements belong
to the extractors and the converter, not here.
"""
from __future__ import annotations

import math
import re
from pathlib import Path
from typing import Any

from toolkit.core.foundation import load_json

_ANNOTATIONS = frozenset({"$schema", "$id", "title", "description", "$defs"})
_ASSERTIONS = frozenset({"$ref", "type", "const", "enum", "pattern", "minLength", "minimum", "maximum", "required",
                         "properties", "additionalProperties", "items", "minItems", "maxItems", "oneOf", "allOf"})
_LOCAL_REF = "#/$defs/"
_ENVELOPE_KEYS = (
    ("source_scope", "format", "category", "classification", "records"),
    ("contract_version", "schema_version", "ir_type", "records", "provenance", "classification", "limitations",
     "result_hash"),
)


class SchemaViolation(RuntimeError):
    """The value breaks the contract, or the contract uses something this interpreter lacks."""


def _is_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


_TYPES = {
    "object": lambda value: isinstance(value, dict),
    "array": lambda value: isinstance(value, list),
    "string": lambda value: isinstance(value, str),
    "boolean": lambda value: isinstance(value, bool),
    "null": lambda value: value is None,
    "number": _is_number,
    "integer": lambda value: _is_number(value) and (isinstance(value, int) or value.is_integer()),
}


def _equal(left: Any, right: Any) -> bool:
    """JSON equality: booleans are not numbers, while ``1`` and ``1.0`` are the same number."""
    if _is_number(left) and _is_number(right):
        return left == right
    if isinstance(left, dict) and isinstance(right, dict):
        return left.keys() == right.keys() and all(_equal(left[key], right[key]) for key in left)
    if isinstance(left, list) and isinstance(right, list):
        return len(left) == len(right) and all(map(_equal, left, right))
    return type(left) is type(right) and left == right


def _anchored(pattern: str) -> str:
    """Rewrite every ``$`` anchor outside a character class as ``\\Z``."""
    parts, position, in_class = [], 0, False
    while position < len(pattern):
        character = pattern[position]
        if character == "\\":
            parts.append(pattern[position:position + 2])
            position += 2
            continue
        if in_class:
            in_class = character != "]"
        elif character == "[":
            in_class = True
        elif character == "$":
            character = r"\Z"
        parts.append(character)
        position += 1
    return "".join(parts)


def _audit(rule: Any) -> None:
    """Reject an unsupported contract up front, including in branches no document reaches."""
    if not isinstance(rule, dict):
        raise SchemaViolation("schema: every subschema must be an object")
    unknown = sorted(set(rule) - _ANNOTATIONS - _ASSERTIONS)
    if unknown:
        raise SchemaViolation(f"schema: unsupported keyword {unknown}")
    kinds = rule.get("type", [])
    if any(kind not in _TYPES for kind in ([kinds] if isinstance(kinds, str) else kinds)):
        raise SchemaViolation(f"schema: unsupported type {kinds}")
    if "$ref" in rule and not rule["$ref"].startswith(_LOCAL_REF):
        raise SchemaViolation("schema: only local $defs references are supported")
    if not isinstance(rule.get("additionalProperties", True), bool):
        raise SchemaViolation("schema: additionalProperties must be a boolean")
    for keyword in ("properties", "$defs"):
        for child in rule.get(keyword, {}).values():
            _audit(child)
    for keyword in ("oneOf", "allOf"):
        for child in rule.get(keyword, []):
            _audit(child)
    if "items" in rule:
        _audit(rule["items"])


def _require_finite(value: Any, where: str) -> None:
    if isinstance(value, float) and not math.isfinite(value):
        raise SchemaViolation(f"schema: {where} is not a finite JSON number")
    if isinstance(value, dict):
        for key, child in value.items():
            _require_finite(child, f"{where}.{key}")
    elif isinstance(value, (list, tuple)):
        for index, child in enumerate(value):
            _require_finite(child, f"{where}[{index}]")


def _check(value: Any, rule: dict[str, Any], root: dict[str, Any], where: str) -> None:
    if "$ref" in rule:
        _check(value, root["$defs"][rule["$ref"][len(_LOCAL_REF):]], root, where)
    for part in rule.get("allOf", []):
        _check(value, part, root, where)
    if "oneOf" in rule:
        matches = 0
        for option in rule["oneOf"]:
            try:
                _check(value, option, root, where)
                matches += 1
            except SchemaViolation:
                pass
        if matches != 1:
            raise SchemaViolation(f"schema: {where} matches {matches} variants")
    kinds = rule.get("type")
    if kinds is not None and not any(_TYPES[kind](value) for kind in ([kinds] if isinstance(kinds, str) else kinds)):
        raise SchemaViolation(f"schema: {where} has the wrong type")
    if "const" in rule and not _equal(value, rule["const"]):
        raise SchemaViolation(f"schema: {where} differs from its constant")
    if "enum" in rule and not any(_equal(value, option) for option in rule["enum"]):
        raise SchemaViolation(f"schema: {where} is outside its enumeration")
    if isinstance(value, str):
        if "pattern" in rule and not re.search(_anchored(rule["pattern"]), value):
            raise SchemaViolation(f"schema: {where} does not match its pattern")
        if len(value) < rule.get("minLength", 0):
            raise SchemaViolation(f"schema: {where} is too short")
    if _is_number(value):
        if value < rule.get("minimum", value) or value > rule.get("maximum", value):
            raise SchemaViolation(f"schema: {where} is out of range")
    if isinstance(value, dict):
        missing = [key for key in rule.get("required", []) if key not in value]
        if missing:
            raise SchemaViolation(f"schema: {where} is missing {missing}")
        properties = rule.get("properties", {})
        if rule.get("additionalProperties", True) is False and set(value) - set(properties):
            raise SchemaViolation(f"schema: {where} has unknown properties")
        for key, child in properties.items():
            if key in value:
                _check(value[key], child, root, f"{where}.{key}")
    if isinstance(value, list):
        if len(value) < rule.get("minItems", 0) or len(value) > rule.get("maxItems", len(value)):
            raise SchemaViolation(f"schema: {where} has the wrong length")
        if "items" in rule:
            for index, item in enumerate(value):
                _check(item, rule["items"], root, f"{where}[{index}]")


def validate(document: Any, schema: dict[str, Any], error: type[Exception] = SchemaViolation) -> None:
    """Raise ``error`` unless ``document`` satisfies ``schema`` and holds only finite numbers."""
    try:
        _audit(schema)
        _require_finite(document, "document")
        _check(document, schema, schema, "document")
    except SchemaViolation as violation:
        raise error(str(violation)) from violation


def validate_file(document: Any, schema_path: Path, error: type[Exception] = SchemaViolation) -> None:
    validate(document, load_json(Path(schema_path).read_text(encoding="utf-8-sig")), error)


def matches_both_envelopes(document: Any) -> bool:
    """Catalog invariant: a document must never present both the extraction and converted envelopes."""
    return isinstance(document, dict) and all(all(key in document for key in keys) for keys in _ENVELOPE_KEYS)
