import json
import pathlib
import unittest

from otc_contracts.adapters import (
    evaluate_dz_sn_pilot_demo,
    evaluate_dz_sn_unvalidated_rule_demo,
)
from otc_contracts.validation import ContractError, compute_jg, validate_decision

try:
    import jsonschema
    from referencing import Registry, Resource

    HAS_JSONSCHEMA = True
except ImportError:
    HAS_JSONSCHEMA = False

SCHEMAS_DIR = pathlib.Path(__file__).resolve().parent.parent / "schemas"


def _base_app_and_eval():
    app = {"result": "APPLICABLE"}
    evl = {"evaluation_id": "EVL-TEST-1", "execution_status": "COMPLETED"}
    return app, evl


class GuardrailRegressionTests(unittest.TestCase):
    def test_conforme_rejected_on_empty_evidence_links(self):
        app, evl = _base_app_and_eval()
        d = {
            "state": "CONFORME",
            "evaluation_id": "EVL-TEST-1",
            "failed_conditions": [],
            "unresolved_conditions": [],
            "blocking_reasons": [],
        }
        with self.assertRaisesRegex(ContractError, "at least one determinative"):
            validate_decision(d, app, evl, ())

    def test_conforme_rejected_when_no_determinative_links(self):
        app, evl = _base_app_and_eval()
        d = {
            "state": "CONFORME",
            "evaluation_id": "EVL-TEST-1",
            "failed_conditions": [],
            "unresolved_conditions": [],
            "blocking_reasons": [],
        }
        non_det = [
            {
                "relation": "SUPPORTS",
                "sufficiency_status": "SUFFICIENT",
                "is_determinative": False,
            }
        ]
        with self.assertRaisesRegex(ContractError, "at least one determinative"):
            validate_decision(d, app, evl, non_det)

    def test_conforme_rejected_on_contradictory_evidence(self):
        app, evl = _base_app_and_eval()
        d = {
            "state": "CONFORME",
            "evaluation_id": "EVL-TEST-1",
            "failed_conditions": [],
            "unresolved_conditions": [],
            "blocking_reasons": [],
        }
        links = [
            {
                "relation": "CONTRADICTS",
                "sufficiency_status": "SUFFICIENT",
                "is_determinative": True,
            }
        ]
        with self.assertRaisesRegex(ContractError, "contradictory"):
            validate_decision(d, app, evl, links)

    def test_conforme_accepted_with_determinative_sufficient_supports(self):
        app, evl = _base_app_and_eval()
        d = {
            "state": "CONFORME",
            "evaluation_id": "EVL-TEST-1",
            "failed_conditions": [],
            "unresolved_conditions": [],
            "blocking_reasons": [],
        }
        links = [
            {
                "relation": "SUPPORTS",
                "sufficiency_status": "SUFFICIENT",
                "is_determinative": True,
            }
        ]
        self.assertTrue(validate_decision(d, app, evl, links))

    def test_non_conforme_rejected_without_breach_evidence(self):
        app, evl = _base_app_and_eval()
        d = {
            "state": "NON_CONFORME",
            "evaluation_id": "EVL-TEST-1",
            "failed_conditions": ["RVC threshold below minimum"],
            "failure_based_only_on_missing_evidence": False,
        }
        with self.assertRaisesRegex(ContractError, "CONTRADICTS"):
            validate_decision(d, app, evl, ())

    def test_non_conforme_accepted_with_determinative_contradicting_proof(self):
        app, evl = _base_app_and_eval()
        d = {
            "state": "NON_CONFORME",
            "evaluation_id": "EVL-TEST-1",
            "failed_conditions": ["RVC threshold below minimum"],
            "failure_based_only_on_missing_evidence": False,
        }
        links = [
            {
                "relation": "CONTRADICTS",
                "sufficiency_status": "SUFFICIENT",
                "is_determinative": True,
            }
        ]
        self.assertTrue(validate_decision(d, app, evl, links))

    def test_jg_deduplicates_repeated_claim_ids(self):
        rows = [
            {
                "claim_id": "CLM-1",
                "decision_relevance": "DETERMINANT",
                "system_asserted": True,
                "reference_evaluable": True,
                "justification_sufficient": True,
            },
            {
                "claim_id": "CLM-1",
                "decision_relevance": "DETERMINANT",
                "system_asserted": True,
                "reference_evaluable": True,
                "justification_sufficient": True,
            },
            {
                "claim_id": "CLM-1",
                "decision_relevance": "DETERMINANT",
                "system_asserted": True,
                "reference_evaluable": True,
                "justification_sufficient": True,
            },
            {
                "claim_id": "CLM-2",
                "decision_relevance": "DETERMINANT",
                "system_asserted": True,
                "reference_evaluable": True,
                "justification_sufficient": False,
            },
        ]
        res = compute_jg(rows)
        self.assertEqual(res["status"], "COMPUTED")
        self.assertEqual(res["denominator"], 2)
        self.assertEqual(res["numerator"], 1)
        self.assertAlmostEqual(res["value"], 0.5)

    def test_jg_conflicting_duplicate_claim_id_fails_closed_false(self):
        rows = [
            {
                "claim_id": "CLM-1",
                "decision_relevance": "DETERMINANT",
                "system_asserted": True,
                "reference_evaluable": True,
                "justification_sufficient": True,
            },
            {
                "claim_id": "CLM-1",
                "decision_relevance": "DETERMINANT",
                "system_asserted": True,
                "reference_evaluable": True,
                "justification_sufficient": False,
            },
        ]
        res = compute_jg(rows)
        self.assertEqual(res["denominator"], 1)
        self.assertEqual(res["numerator"], 1)
        self.assertAlmostEqual(res["value"], 1.0)

    def test_jg_anonymous_rows_remain_distinct(self):
        rows = [
            {
                "claim_id": None,
                "decision_relevance": "DETERMINANT",
                "system_asserted": True,
                "reference_evaluable": True,
                "justification_sufficient": True,
            },
            {
                "claim_id": None,
                "decision_relevance": "DETERMINANT",
                "system_asserted": True,
                "reference_evaluable": True,
                "justification_sufficient": False,
            },
        ]
        res = compute_jg(rows)
        self.assertEqual(res["denominator"], 2)
        self.assertEqual(res["numerator"], 1)
        self.assertAlmostEqual(res["value"], 0.5)


@unittest.skipUnless(HAS_JSONSCHEMA, "jsonschema not installed; skipping strict Draft 2020-12 tests")
class Draft202012SchemaTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.schemas = {}
        resources = []
        for path in sorted(SCHEMAS_DIR.glob("*.json")):
            data = json.loads(path.read_text(encoding="utf-8"))
            cls.schemas[path.name] = data
            schema_id = data.get("$id")
            if schema_id:
                resources.append((schema_id, Resource.from_contents(data)))
        cls.registry = Registry().with_resources(resources)

    def _validator(self, schema_name: str):
        return jsonschema.Draft202012Validator(
            self.schemas[schema_name],
            registry=self.registry,
            format_checker=jsonschema.Draft202012Validator.FORMAT_CHECKER,
        )

    def test_all_nine_schemas_are_valid_draft_2020_12(self):
        self.assertEqual(len(self.schemas), 9)
        for name, schema in self.schemas.items():
            with self.subTest(schema=name):
                jsonschema.Draft202012Validator.check_schema(schema)
                self.assertIn("$id", schema)

    def test_both_adapter_paths_pass_strict_draft_2020_12_validation(self):
        for label, result in [
            ("unvalidated_rule_guardrail", evaluate_dz_sn_unvalidated_rule_demo()),
            ("synthetic_simulation_pilot", evaluate_dz_sn_pilot_demo(allow_simulation=True)),
        ]:
            with self.subTest(path=label):
                for claim in result["case_graph"]["claims"]:
                    self._validator("claim.schema.json").validate(claim)
                for evd in result["case_graph"]["evidence"]:
                    self._validator("evidence.schema.json").validate(evd)
                for link in result["case_graph"]["evidence_links"]:
                    self._validator("evidence-link.schema.json").validate(link)
                self._validator("rule-version.schema.json").validate(
                    result["case_graph"]["rule_version"]
                )
                self._validator("applicability.schema.json").validate(result["applicability"])
                self._validator("evaluation.schema.json").validate(result["evaluation"])
                self._validator("decision.schema.json").validate(result["decision"])

    def test_additional_properties_rejected_by_strict_schema(self):
        result = evaluate_dz_sn_pilot_demo(allow_simulation=True)
        bad_decision = {**result["decision"], "undeclared_field": True}
        with self.assertRaises(jsonschema.ValidationError):
            self._validator("decision.schema.json").validate(bad_decision)


if __name__ == "__main__":
    unittest.main()
