import json
import pathlib
import re
import unittest

from otc_contracts.adapters import (
    adapt_dzair_teranga_document,
    adapt_epistemic_engine_claim,
    evaluate_dz_sn_pilot_demo,
)
from otc_contracts.validation import ContractError, validate_case_graph, validate_decision

SCHEMAS_DIR = pathlib.Path(__file__).resolve().parent.parent / "schemas"
ID_PATTERN = re.compile(r"^[A-Z]{3,8}-[A-Za-z0-9._:-]+$")
HASH_PATTERN = re.compile(r"^sha256:[a-fA-F0-9]{64}$")


def _assert_matches_schema_contract(tc: unittest.TestCase, obj: dict, schema_filename: str) -> None:
    schema = json.loads((SCHEMAS_DIR / schema_filename).read_text(encoding="utf-8"))
    required = set(schema.get("required", []))
    allowed = set(schema.get("properties", {}).keys())
    keys = set(obj.keys())

    tc.assertTrue(required.issubset(keys), f"{schema_filename} missing required keys: {required - keys}")
    if schema.get("additionalProperties") is False:
        tc.assertTrue(keys.issubset(allowed), f"{schema_filename} unexpected keys: {keys - allowed}")

    for prop_name, prop_spec in schema.get("properties", {}).items():
        if prop_name not in obj or obj[prop_name] is None:
            continue
        val = obj[prop_name]
        if "const" in prop_spec:
            tc.assertEqual(val, prop_spec["const"])
        if "enum" in prop_spec:
            tc.assertIn(val, prop_spec["enum"])
        if prop_spec.get("$ref") == "common.schema.json#/$defs/id":
            tc.assertRegex(val, ID_PATTERN)
        if prop_spec.get("$ref") == "common.schema.json#/$defs/hash":
            tc.assertRegex(val, HASH_PATTERN)


class AdapterTests(unittest.TestCase):
    def test_dzair_teranga_missing_file_maps_to_not_provided(self):
        raw_coo = {
            "id": "doc-coo",
            "name": "AfCFTA Certificate of Origin",
            "issuer": "Ministry of Trade (DZ)",
            "stage": "Customs Filing",
            "status": "Draft",
            "filename": None,
            "updated_at": None,
        }
        doc, evd = adapt_dzair_teranga_document(raw_coo, case_id="CASE-DZSN-001")
        self.assertIsNone(doc)
        self.assertEqual(evd["evidence_status"], "NOT_PROVIDED")
        self.assertIsNone(evd["source_document_id"])
        _assert_matches_schema_contract(self, evd, "evidence.schema.json")

    def test_epistemic_claim_without_locator_rejected_by_validator(self):
        claim = adapt_epistemic_engine_claim(
            raw_claim={"claim_id": "G-0001", "content": "Unanchored claim", "confidence": 0.91},
            case_id="CASE-DZSN-001",
            source_locations=[],
        )
        with self.assertRaisesRegex(ContractError, "CLAIM_PROVENANCE_MISSING"):
            validate_case_graph({"documents": [], "claims": [claim]})

    def test_dz_sn_pilot_demo_produces_indetermine_and_jg(self):
        result = evaluate_dz_sn_pilot_demo()

        self.assertEqual(result["applicability"]["export_country"], "DZ")
        self.assertEqual(result["applicability"]["import_country"], "SN")
        self.assertEqual(result["decision"]["state"], "INDETERMINE")
        self.assertEqual(result["decision"]["failed_conditions"], [])
        self.assertEqual(len(result["decision"]["unresolved_conditions"]), 1)
        self.assertTrue(result["decision"]["human_review_required"])

        jg = result["justification_gap"]
        self.assertEqual(jg["status"], "COMPUTED")
        self.assertEqual(jg["numerator"], 1)
        self.assertEqual(jg["denominator"], 2)
        self.assertAlmostEqual(jg["value"], 0.5)

        # Verify every contract object conforms to its JSON Schema v1.0 contract
        for claim in result["case_graph"]["claims"]:
            _assert_matches_schema_contract(self, claim, "claim.schema.json")
        for evd in result["case_graph"]["evidence"]:
            _assert_matches_schema_contract(self, evd, "evidence.schema.json")
        for link in result["case_graph"]["evidence_links"]:
            _assert_matches_schema_contract(self, link, "evidence-link.schema.json")
        _assert_matches_schema_contract(self, result["case_graph"]["rule_version"], "rule-version.schema.json")
        _assert_matches_schema_contract(self, result["applicability"], "applicability.schema.json")
        _assert_matches_schema_contract(self, result["evaluation"], "evaluation.schema.json")
        _assert_matches_schema_contract(self, result["decision"], "decision.schema.json")

    def test_missing_coo_cannot_be_forced_to_non_conforme(self):
        result = evaluate_dz_sn_pilot_demo()
        forced_non_conforme = {
            **result["decision"],
            "state": "NON_CONFORME",
            "failed_conditions": ["Missing AfCFTA Certificate of Origin"],
            "failure_based_only_on_missing_evidence": True,
        }
        with self.assertRaisesRegex(ContractError, "Missing evidence alone"):
            validate_decision(
                forced_non_conforme,
                result["applicability"],
                result["evaluation"],
                result["case_graph"]["evidence_links"],
            )


if __name__ == "__main__":
    unittest.main()
