"""Versioned, deterministic TK-02 validation contracts.

This module accepts only caller-supplied, already-authorized data.  It does
not open original PW files, private laboratory IRs, disks, processes, or
network resources.  A result is evidence about a fixture or a supplied
resource, never a claim of fidelity to the Perfect World original.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field, replace
from decimal import Decimal, InvalidOperation
from typing import Any, Callable

from toolkit.core.foundation import canonical, sha256

LEVELS = tuple(f"V{number:02d}" for number in range(1, 11))
RESULT_STATES = frozenset({"PASS", "FAIL", "WARNING", "PARTIAL", "BLOCKED", "NOT_TESTED", "NOT_APPLICABLE"})
HISTORICAL_CLASSIFICATIONS = frozenset({"PROVEN", "VALIDATED", "PARTIAL", "EXPERIMENTAL", "HYPOTHESIS", "UNVERIFIED", "UNKNOWN", "BLOCKED", "DIVERGENT", "SUPERSEDED"})

_SPECIALIZED = {
    "formulas": ("V04", "V05", "V06", "V09"),
    "characters_attributes": ("V04", "V05", "V06", "V08", "V09"),
    "equipment": ("V04", "V05", "V06", "V09"),
    "models_3d": ("V04", "V07", "V09"),
    "textures": ("V04", "V07", "V09"),
    "skeletons": ("V04", "V06", "V07", "V09"),
    "animations": ("V04", "V06", "V07", "V08", "V09"),
    "terrain": ("V04", "V06", "V07", "V08", "V09"),
    "collisions": ("V04", "V05", "V06", "V08", "V09"),
    "graphics_effects": ("V04", "V06", "V07", "V08", "V09"),
    "creatures_ai": ("V04", "V05", "V06", "V08", "V09"),
    "missions": ("V04", "V06", "V08", "V09"),
    "economy": ("V04", "V05", "V06", "V08", "V09"),
    "interfaces": ("V04", "V06", "V07", "V08", "V09"),
    "audio": ("V04", "V06", "V08", "V09"),
    "persistence": ("V04", "V06", "V08", "V09"),
}


@dataclass(frozen=True)
class ValidationPolicy:
    policy_id: str
    version: str
    category: str
    purpose: str = "investigative"
    criticality: str = "normal"
    maturity: str = "EXPERIMENTAL"
    required_levels: tuple[str, ...] = ()
    reference_required: bool = False

    def validate(self) -> None:
        if self.category not in _SPECIALIZED:
            raise ValueError("unknown validation category")
        if not self.policy_id or not self.version:
            raise ValueError("policy id and version are required")
        required = ("V01", "V02", *self.required_levels)
        if len(set(required)) != len(required) or any(level not in LEVELS for level in required):
            raise ValueError("invalid or duplicate required validation level")

    @property
    def mandatory(self) -> tuple[str, ...]:
        self.validate()
        base = ["V01", "V02", *self.required_levels]
        if self.reference_required and "V10" not in base:
            base.append("V10")
        return tuple(base)

    def as_dict(self) -> dict[str, Any]:
        self.validate(); return {**asdict(self), "mandatory_levels": list(self.mandatory)}


CATEGORY_POLICIES: dict[str, ValidationPolicy] = {
    category: ValidationPolicy(f"tk02.{category}.default", "0.1", category, required_levels=levels)
    for category, levels in _SPECIALIZED.items()
}


@dataclass(frozen=True)
class ValidatorManifest:
    validator_id: str
    version: str
    levels: tuple[str, ...]
    categories: tuple[str, ...]
    capabilities: tuple[str, ...] = ()
    dependencies: tuple[str, ...] = ()
    contract_version: str = "0.1"
    schema_version: str = "0.1"
    available: bool = True

    def validate(self) -> None:
        if not self.validator_id or not self.version:
            raise ValueError("validator id and version are required")
        if not self.levels or any(level not in LEVELS for level in self.levels):
            raise ValueError("validator levels are invalid")
        if len(set(self.levels)) != len(self.levels) or len(set(self.categories)) != len(self.categories):
            raise ValueError("validator duplicates are not allowed")
        if any(category not in _SPECIALIZED for category in self.categories):
            raise ValueError("validator category is invalid")
        if self.validator_id in self.dependencies:
            raise ValueError("validator cannot depend on itself")

    def as_dict(self) -> dict[str, Any]: self.validate(); return asdict(self)


class ValidatorRegistry:
    def __init__(self) -> None: self._items: dict[str, ValidatorManifest] = {}

    def register(self, manifest: ValidatorManifest) -> None:
        manifest.validate()
        if manifest.validator_id in self._items: raise ValueError("duplicate validator id")
        if set(manifest.dependencies) - set(self._items): raise ValueError("unavailable validator dependency")
        self._items[manifest.validator_id] = manifest

    def available(self, level: str, category: str) -> tuple[ValidatorManifest, ...]:
        return tuple(item for item in self.list() if item.available and level in item.levels and category in item.categories)

    def list(self) -> tuple[ValidatorManifest, ...]: return tuple(self._items[key] for key in sorted(self._items))


@dataclass(frozen=True)
class ValidationRequest:
    request_id: str
    resource_hash: str
    policy_id: str
    requested_levels: tuple[str, ...] = LEVELS
    configuration_hash: str = ""

    def validate(self) -> None:
        if not self.request_id or not self.policy_id or any(level not in LEVELS for level in self.requested_levels):
            raise ValueError("invalid validation request")
        for digest in (self.resource_hash, self.configuration_hash):
            if digest and (len(digest) != 64 or any(char not in "0123456789abcdefABCDEF" for char in digest)):
                raise ValueError("request hashes must be SHA-256")

    def as_dict(self) -> dict[str, Any]: self.validate(); return {**asdict(self), "requested_levels": list(self.requested_levels)}


@dataclass(frozen=True)
class Evidence:
    evidence_id: str
    source_reference: str
    source_sha256: str
    limitation: str = ""

    def validate(self) -> None:
        if not self.evidence_id or not self.source_reference or len(self.source_sha256) != 64:
            raise ValueError("evidence id, reference and SHA-256 are required")

    def as_dict(self) -> dict[str, Any]: self.validate(); return asdict(self)


@dataclass(frozen=True)
class Divergence:
    divergence_id: str
    severity: str
    impact: str
    evidence: tuple[str, ...]
    treatment: str
    contradictory: bool = False

    def as_dict(self) -> dict[str, Any]: return {**asdict(self), "evidence": list(self.evidence)}


@dataclass(frozen=True)
class ValidationResult:
    level: str
    state: str
    validator_id: str
    validator_version: str
    detail: str
    evidence: tuple[str, ...] = ()
    divergences: tuple[Divergence, ...] = ()
    not_applicable_justification: str | None = None

    def validate(self) -> None:
        if self.level not in LEVELS or self.state not in RESULT_STATES:
            raise ValueError("invalid validation result")
        if self.state == "NOT_APPLICABLE" and not self.not_applicable_justification:
            raise ValueError("NOT_APPLICABLE requires a verifiable justification")
        if self.state != "NOT_APPLICABLE" and self.not_applicable_justification:
            raise ValueError("justification is reserved for NOT_APPLICABLE")

    def as_dict(self) -> dict[str, Any]:
        self.validate(); return {**asdict(self), "evidence": list(self.evidence), "divergences": [item.as_dict() for item in self.divergences]}


@dataclass(frozen=True)
class PromotionDecision:
    eligible: bool
    state: str
    reasons: tuple[str, ...]
    policy_id: str
    policy_version: str

    def as_dict(self) -> dict[str, Any]: return {**asdict(self), "reasons": list(self.reasons)}


class ResourceValidator:
    """Deterministic policy evaluator for synthetic resources and contracts."""
    implementation_version = "0.1.0"

    def __init__(self, registry: ValidatorRegistry | None = None) -> None:
        self.registry = registry or ValidatorRegistry()

    @staticmethod
    def cache_key(resource: dict[str, Any], policy: ValidationPolicy, validator_versions: dict[str, str], references: dict[str, Any] | None = None) -> str:
        return sha256({"resource": resource, "policy": policy.as_dict(), "validator_versions": validator_versions, "contract_version": "0.1", "schema_version": "0.1", "references": references or {}})

    @staticmethod
    def _result(level: str, state: str, detail: str, *, evidence: tuple[str, ...] = (), divergences: tuple[Divergence, ...] = (), justification: str | None = None) -> ValidationResult:
        result = ValidationResult(level, state, "tk02.resource-validator", ResourceValidator.implementation_version, detail, evidence, divergences, justification)
        result.validate(); return result

    def validate(self, resource: dict[str, Any], policy: ValidationPolicy, *, required_fields: tuple[str, ...] = (), references: dict[str, set[str]] | None = None, semantic: Callable[[dict[str, Any]], tuple[bool, str]] | None = None, mathematics: dict[str, Any] | None = None, regression_reference: dict[str, Any] | None = None, requested_levels: tuple[str, ...] = LEVELS) -> dict[str, Any]:
        """Validate only declared data. Missing specialized validators stay NOT_TESTED."""
        policy.validate()
        if not isinstance(resource, dict): raise ValueError("resource must be an object")
        if any(level not in LEVELS for level in requested_levels): raise ValueError("unknown requested validation level")
        if resource.get("source_scope", "synthetic") != "synthetic":
            raise ValueError("TK-02 accepts synthetic sources only")
        # Applicability elevates V03/V10 to mandatory for this individual
        # request.  This creates a versioned effective policy rather than
        # silently weakening the category policy when references exist.
        specialized = list(policy.required_levels)
        if references is not None and "V03" not in specialized: specialized.append("V03")
        effective_policy = replace(policy, required_levels=tuple(specialized), reference_required=policy.reference_required or regression_reference is not None)
        results: list[ValidationResult] = []
        source_hash = resource.get("sha256")
        body = resource.get("content")
        encoded = canonical(body) if body is not None else b""
        integrity = source_hash is not None and source_hash == sha256(encoded) and resource.get("size", len(encoded)) == len(encoded)
        results.append(self._result("V01", "PASS" if integrity else "FAIL", "declared hash and size match canonical content" if integrity else "hash, size, or content mismatch"))
        missing = [field for field in required_fields if field not in (body or {})]
        results.append(self._result("V02", "PASS" if not missing else "FAIL", "required structural fields present" if not missing else "missing required fields: " + ",".join(missing)))
        if references is None:
            results.append(self._result("V03", "NOT_APPLICABLE", "resource declares no referential constraints", justification="no references were declared by the synthetic fixture"))
        else:
            invalid = [f"{key}:{value}" for key, values in references.items() for value in resource.get("references", {}).get(key, []) if value not in values]
            results.append(self._result("V03", "PASS" if not invalid else "FAIL", "all declared references resolve" if not invalid else "invalid references: " + ",".join(invalid)))
        if semantic is None:
            results.append(self._result("V04", "NOT_TESTED", "no category semantic rule supplied"))
        else:
            accepted, detail = semantic(resource); results.append(self._result("V04", "PASS" if accepted else "FAIL", detail))
        if mathematics is None:
            results.append(self._result("V05", "NOT_TESTED", "no explicit mathematical vector supplied"))
        else:
            actual, expected = mathematics["actual"], mathematics["expected"]
            tolerance = mathematics.get("tolerance", 0)
            inclusive = bool(mathematics.get("inclusive", True))
            try:
                # Decimal through str makes the declared policy explicit and
                # avoids silently changing an inclusive decimal boundary due
                # to the binary float representation used by a fixture.
                actual_decimal = Decimal(str(actual)); expected_decimal = Decimal(str(expected)); limit = Decimal(str(tolerance))
                if not all(value.is_finite() for value in (actual_decimal, expected_decimal, limit)) or limit < 0:
                    raise ValueError("mathematical inputs must be finite and tolerance non-negative")
                delta = abs(actual_decimal - expected_decimal)
            except (InvalidOperation, ValueError) as error:
                raise ValueError("mathematical inputs must be finite decimal values") from error
            accepted = delta <= limit if inclusive else delta < limit
            results.append(self._result("V05", "PASS" if accepted else "FAIL", f"delta={delta}; tolerance={tolerance}; inclusive={inclusive}"))
        for level in ("V06", "V07", "V08", "V09"):
            results.append(self._result(level, "NOT_TESTED", "extensible contract available; specialized validation was not executed"))
        if regression_reference is None:
            results.append(self._result("V10", "NOT_APPLICABLE", "no prior reference applies", justification="synthetic fixture has no declared versioned regression reference"))
        else:
            same = canonical(regression_reference) == canonical(body)
            divergence = () if same else (Divergence("regression-content", "high", "reference mismatch", ("synthetic://regression",), "review; reference is immutable"),)
            results.append(self._result("V10", "PASS" if same else "FAIL", "reference matches" if same else "regression detected", divergences=divergence))
        report_results = [result for result in results if result.level in requested_levels]
        decision = self.promotion(effective_policy, tuple(report_results), resource.get("evidence_class", "EXPERIMENTAL"))
        return {"contract_version": "0.1", "schema_version": "0.1", "resource_hash": sha256(resource), "policy": effective_policy.as_dict(), "results": [result.as_dict() for result in report_results], "promotion": decision.as_dict(), "limitations": ["synthetic sources only", "no fidelity claim to PW original"]}

    @staticmethod
    def promotion(policy: ValidationPolicy, results: tuple[ValidationResult, ...], evidence_class: str) -> PromotionDecision:
        policy.validate()
        if evidence_class not in HISTORICAL_CLASSIFICATIONS: raise ValueError("unknown historical evidence classification")
        found = {result.level: result for result in results}
        reasons: list[str] = []
        for level in policy.mandatory:
            result = found.get(level)
            if result is None: reasons.append(f"mandatory {level} was not executed")
            elif result.state not in {"PASS", "WARNING"}: reasons.append(f"mandatory {level} is {result.state}")
        if evidence_class == "EXPERIMENTAL": reasons.append("experimental evidence cannot be promoted automatically")
        for result in results:
            if any(item.contradictory for item in result.divergences): reasons.append(f"contradictory evidence at {result.level}")
        return PromotionDecision(not reasons, "ELIGIBLE" if not reasons else "BLOCKED", tuple(reasons), policy.policy_id, policy.version)


def default_registry() -> ValidatorRegistry:
    registry = ValidatorRegistry()
    registry.register(ValidatorManifest("tk02.resource-validator", ResourceValidator.implementation_version, LEVELS, tuple(CATEGORY_POLICIES), ("integrity", "structural", "referential", "semantic", "mathematical", "regression")))
    return registry
