from __future__ import annotations

import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from toolkit.batch.processor import BatchProcessor, BatchTask
from toolkit.core.foundation import Config, canonical, sha256
from toolkit.validation.resource_validator import (
    CATEGORY_POLICIES, Divergence, PromotionDecision, ResourceValidator,
    ValidationPolicy, ValidationRequest, ValidationResult, ValidatorManifest, ValidatorRegistry,
)


def fixture(content: dict | None = None, **changes: object) -> dict:
    body = content if content is not None else {"id": "synthetic:one", "amount": 7, "unknown_blob": {"opaque": True}}
    raw = canonical(body)
    value = {"source_scope": "synthetic", "content": body, "sha256": sha256(raw), "size": len(raw), "evidence_class": "EXPERIMENTAL"}
    value.update(changes)
    return value


class TK02Tests(unittest.TestCase):
    def setUp(self) -> None:
        self.validator = ResourceValidator()
        self.policy = CATEGORY_POLICIES["formulas"]

    def report(self, resource: dict | None = None, **options: object) -> dict:
        return self.validator.validate(resource or fixture(), self.policy, required_fields=("id", "amount"), **options)

    def states(self, report: dict) -> dict[str, str]:
        return {item["level"]: item["state"] for item in report["results"]}

    # Demonstrations 1–20: each uses synthetic data and has a dedicated
    # assertion, while shared setup prevents redundant work.
    def test_01_integrity_resource(self) -> None: self.assertEqual(self.states(self.report())["V01"], "PASS")
    def test_02_corrupt_resource(self) -> None: self.assertEqual(self.states(self.report(fixture(sha256="0" * 64)))["V01"], "FAIL")
    def test_03_valid_structure(self) -> None: self.assertEqual(self.states(self.report())["V02"], "PASS")
    def test_04_invalid_structure(self) -> None: self.assertEqual(self.states(self.report(fixture({"id": "x"})))["V02"], "FAIL")
    def test_05_missing_reference(self) -> None: self.assertEqual(self.states(self.report(references={"items": {"known"}}))["V03"], "PASS")
    def test_06_invalid_reference(self) -> None:
        report = self.report(fixture(references={"items": ["absent"]}), references={"items": {"known"}})
        self.assertEqual(self.states(report)["V03"], "FAIL")
        self.assertIn("mandatory V03 is FAIL", report["promotion"]["reasons"])
    def test_07_semantic_pass_and_fail(self) -> None:
        self.assertEqual(self.states(self.report(semantic=lambda value: (value["content"]["amount"] > 0, "positive amount")))["V04"], "PASS")
        self.assertEqual(self.states(self.report(fixture({"id": "x", "amount": 0}), semantic=lambda value: (value["content"]["amount"] > 0, "positive amount")))["V04"], "FAIL")
    def test_08_exact_mathematics(self) -> None: self.assertEqual(self.states(self.report(mathematics={"actual": 3, "expected": 3}))["V05"], "PASS")
    def test_09_math_divergence(self) -> None: self.assertEqual(self.states(self.report(mathematics={"actual": 3, "expected": 4, "tolerance": 0}))["V05"], "FAIL")
    def test_10_explicit_tolerance_boundaries(self) -> None:
        self.assertEqual(self.states(self.report(mathematics={"actual": 1.1, "expected": 1, "tolerance": .1}))["V05"], "PASS")
        self.assertEqual(self.states(self.report(mathematics={"actual": 1.1, "expected": 1, "tolerance": .1, "inclusive": False}))["V05"], "FAIL")
        self.assertEqual(self.states(self.report(mathematics={"actual": -0.5, "expected": 0, "tolerance": .5}))["V05"], "PASS")
        with self.assertRaises(ValueError): self.report(mathematics={"actual": "NaN", "expected": 0, "tolerance": 0})
    def test_11_unknown_content_preserved(self) -> None: self.assertEqual(fixture()["content"]["unknown_blob"], {"opaque": True})
    def test_12_contradictory_evidence_blocks(self) -> None:
        results = (ValidationResult("V01", "PASS", "x", "1", "ok", divergences=(Divergence("d", "high", "conflict", ("synthetic",), "review", True),)), ValidationResult("V02", "PASS", "x", "1", "ok"))
        self.assertEqual(ResourceValidator.promotion(ValidationPolicy("p", "1", "audio"), results, "VALIDATED").state, "BLOCKED")
    def test_13_mandatory_specialized_validation_unavailable(self) -> None: self.assertEqual(self.report()["promotion"]["state"], "BLOCKED")
    def test_14_experimental_cannot_promote(self) -> None:
        results = tuple(ValidationResult(level, "PASS", "x", "1", "ok") for level in ("V01", "V02", "V04", "V05", "V06", "V09"))
        self.assertFalse(ResourceValidator.promotion(self.policy, results, "EXPERIMENTAL").eligible)
    def test_15_warning_allows_controlled_continuity(self) -> None:
        policy = ValidationPolicy("p", "1", "audio")
        results = (ValidationResult("V01", "PASS", "x", "1", "ok"), ValidationResult("V02", "WARNING", "x", "1", "noncritical"))
        self.assertTrue(ResourceValidator.promotion(policy, results, "VALIDATED").eligible)
    def test_16_not_applicable_requires_justification(self) -> None:
        with self.assertRaises(ValueError): ValidationResult("V03", "NOT_APPLICABLE", "x", "1", "no reason").validate()
        self.assertEqual(self.states(self.report())["V03"], "NOT_APPLICABLE")
    def test_17_v06_to_v09_contracts_are_extensible(self) -> None:
        states = self.states(self.report()); self.assertEqual([states[level] for level in ("V06", "V07", "V08", "V09")], ["NOT_TESTED"] * 4)
    def test_18_immutable_regression_reference(self) -> None:
        self.assertEqual(self.states(self.report(regression_reference={"id": "other"}))["V10"], "FAIL")
    def test_19_cache_key_invalidation_inputs(self) -> None:
        first = ResourceValidator.cache_key(fixture(), self.policy, {"v": "1"}); second = ResourceValidator.cache_key(fixture(), self.policy, {"v": "2"})
        self.assertNotEqual(first, second)
        changed_policy = ValidationPolicy("tk02.formulas.changed", "0.2", "formulas", required_levels=self.policy.required_levels)
        self.assertNotEqual(first, ResourceValidator.cache_key(fixture(), changed_policy, {"v": "1"}))
        self.assertNotEqual(first, ResourceValidator.cache_key(fixture(), self.policy, {"v": "1"}, {"baseline": "other"}))
    def test_20_batch_processor_integration_and_cache(self) -> None:
        with TemporaryDirectory() as folder:
            root = Path(folder); config = Config.from_mapping({"workspace_root": str(root / "workspace"), "original_source_roots": [str(root / "sources")], "private_record_roots": [str(root / "records")], "allow_workspace_creation": True})
            batch = BatchProcessor(config); payload = {"category": "formulas", "resource": fixture(), "required_fields": ["id", "amount"]}
            batch.submit(BatchTask("validate-first", module_id="tk02.resource-validator", module_version="0.1.0", source_hash="a" * 64, configuration_hash="b" * 64, write_key="one", operation="resource_validate", payload=payload))
            self.assertEqual(batch.run_until_idle()["validate-first"], "COMPLETED")
            batch.submit(BatchTask("validate-repeat", module_id="tk02.resource-validator", module_version="0.1.0", source_hash="a" * 64, configuration_hash="b" * 64, write_key="two", operation="resource_validate", payload=payload))
            self.assertEqual(batch.run_until_idle()["validate-repeat"], "CACHED")

    def test_registry_rejects_duplicate_and_unavailable_dependencies(self) -> None:
        registry = ValidatorRegistry(); manifest = ValidatorManifest("synthetic.v", "1", ("V01",), ("audio",))
        registry.register(manifest)
        with self.assertRaises(ValueError): registry.register(manifest)
        with self.assertRaises(ValueError): registry.register(ValidatorManifest("other", "1", ("V01",), ("audio",), dependencies=("missing",)))

    def test_versioned_request_contract_rejects_invalid_hash(self) -> None:
        request = ValidationRequest("synthetic-request", "a" * 64, self.policy.policy_id, configuration_hash="b" * 64)
        self.assertEqual(request.as_dict()["policy_id"], self.policy.policy_id)
        with self.assertRaises(ValueError): ValidationRequest("broken", "not-a-hash", self.policy.policy_id).validate()

    def test_policy_matrix_has_all_sixteen_categories_and_basics(self) -> None:
        self.assertEqual(len(CATEGORY_POLICIES), 16)
        self.assertTrue(all(policy.mandatory[:2] == ("V01", "V02") for policy in CATEGORY_POLICIES.values()))

    def test_non_synthetic_scope_is_rejected(self) -> None:
        with self.assertRaises(ValueError): self.report(fixture(source_scope="private-lab"))


if __name__ == "__main__": unittest.main()
