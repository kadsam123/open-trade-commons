import hashlib
import json
import pathlib
import re
import unittest

from otc_contracts.adapters import (
    FIXTURE_DOCUMENT_BYTES,
    adapt_dzair_teranga_document,
    adapt_epistemic_engine_claim,
    build_default_dz_sn_inputs,
    evaluate_dz_sn_pilot_demo,
    evaluate_dz_sn_unvalidated_rule_demo,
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
    def test_document_sha256_hashes_raw_bytes_not_metadata(self):
        raw_phyto_a = {
            "id": "doc-phyto",
            "name": "Phytosanitary Certificate",
            "issuer": "Ministry of Agriculture (DZ)",
            "filename": "doc-phyto_phytosanitary.pdf",
        }
        raw_phyto_b = {
            **raw_phyto_a,
            "issuer": "Different Metadata Label",
        }
        payload = FIXTURE_DOCUMENT_BYTES["doc-phyto"]
        expected = f"sha256:{hashlib.sha256(payload).hexdigest()}"

        doc_a, evd_a = adapt_dzair_teranga_document(raw_phyto_a, case_id="CASE-DZSN-001", raw_bytes=payload)
        doc_b, _ = adapt_dzair_teranga_document(raw_phyto_b, case_id="CASE-DZSN-001", raw_bytes=payload)
        doc_mutated, _ = adapt_dzair_teranga_document(
            raw_phyto_a, case_id="CASE-DZSN-001", raw_bytes=payload + b"\n"
        )

        self.assertEqual(doc_a["sha256"], expected)
        self.assertEqual(doc_a["sha256"], doc_b["sha256"])
        self.assertNotEqual(doc_a["sha256"], doc_mutated["sha256"])
        self.assertEqual(evd_a["evidence_status"], "OBSERVED")
        _assert_matches_schema_contract(self, evd_a, "evidence.schema.json")

    def test_document_with_filename_requires_raw_bytes(self):
        raw_phyto = {
            "id": "doc-phyto",
            "name": "Phytosanitary Certificate",
            "issuer": "Ministry of Agriculture (DZ)",
            "filename": "doc-phyto_phytosanitary.pdf",
        }
        with self.assertRaisesRegex(ContractError, "DOC_HASH_MISSING"):
            adapt_dzair_teranga_document(raw_phyto, case_id="CASE-DZSN-001", raw_bytes=None)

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

    def test_missing_coo_does_not_borrow_phyto_provenance(self):
        result = evaluate_dz_sn_pilot_demo(allow_simulation=True)
        claims_by_id = {c["claim_id"]: c for c in result["case_graph"]["claims"]}
        origin_claim = claims_by_id["CLM-DZSN-ORIGIN-002"]
        self.assertEqual(origin_claim["source_locations"][0]["document_id"], "DOC-DOC-EXPORTER-DECL")
        self.assertNotEqual(origin_claim["source_locations"][0]["document_id"], "DOC-DOC-PHYTO")

        # Pointing a claim's provenance to a missing document must raise CLAIM_DOCUMENT_UNKNOWN
        docs, doc_bytes, claims, assessments = build_default_dz_sn_inputs()
        bad_claims = [claims[0], {**claims[1], "source_doc_raw_id": "doc-coo"}]
        with self.assertRaisesRegex(ContractError, "CLAIM_DOCUMENT_UNKNOWN"):
            evaluate_dz_sn_pilot_demo(
                allow_simulation=True,
                dzair_docs=docs,
                document_bytes=doc_bytes,
                epistemic_claims=bad_claims,
                policy_assessments=assessments,
            )

    def test_file_presence_alone_is_not_sufficient(self):
        # Empty policy_assessments: doc-phyto is OBSERVED but NOT assessed -> must remain NOT_ASSESSED
        result = evaluate_dz_sn_pilot_demo(allow_simulation=True, policy_assessments={})
        links_by_claim = {lnk["claim_id"]: lnk for lnk in result["case_graph"]["evidence_links"]}
        self.assertEqual(links_by_claim["CLM-DZSN-PHYTO-001"]["sufficiency_status"], "NOT_ASSESSED")
        self.assertEqual(links_by_claim["CLM-DZSN-PHYTO-001"]["assessor_type"], "UNASSESSED")
        self.assertEqual(result["decision"]["state"], "INDETERMINE")
        self.assertEqual(len(result["decision"]["unresolved_conditions"]), 2)

    def test_unvalidated_rule_yields_unconfirmed_and_non_evalue(self):
        result = evaluate_dz_sn_unvalidated_rule_demo()
        self.assertFalse(result["simulation_mode"])
        self.assertEqual(result["case_graph"]["rule_version"]["legal_validation_status"], "NOT_VALIDATED")
        self.assertEqual(result["applicability"]["result"], "UNCONFIRMED")
        self.assertEqual(result["evaluation"]["execution_status"], "BLOCKED")
        self.assertEqual(result["decision"]["state"], "NON_EVALUE")
        self.assertTrue(result["decision"]["human_review_required"])

    def test_simulation_fixture_blocked_when_allow_simulation_false(self):
        result = evaluate_dz_sn_pilot_demo(allow_simulation=False)
        self.assertFalse(result["simulation_mode"])
        self.assertEqual(result["applicability"]["result"], "UNCONFIRMED")
        self.assertEqual(result["evaluation"]["execution_status"], "BLOCKED")
        self.assertEqual(result["decision"]["state"], "NON_EVALUE")

    def test_epistemic_claim_without_locator_rejected_by_validator(self):
        claim = adapt_epistemic_engine_claim(
            raw_claim={"claim_id": "G-0001", "content": "Unanchored claim", "confidence": 0.91},
            case_id="CASE-DZSN-001",
            source_locations=[],
        )
        with self.assertRaisesRegex(ContractError, "CLAIM_PROVENANCE_MISSING"):
            validate_case_graph({"documents": [], "claims": [claim]})

    def test_dz_sn_simulation_pilot_produces_indetermine_and_independent_jg(self):
        result = evaluate_dz_sn_pilot_demo(allow_simulation=True)

        self.assertTrue(result["simulation_mode"])
        self.assertEqual(result["case_graph"]["rule_version"]["legal_validation_status"], "SIMULATION_FIXTURE")
        self.assertEqual(result["applicability"]["export_country"], "DZ")
        self.assertEqual(result["applicability"]["import_country"], "SN")
        self.assertEqual(result["applicability"]["result"], "APPLICABLE")
        self.assertEqual(result["decision"]["state"], "INDETERMINE")
        self.assertEqual(result["decision"]["failed_conditions"], [])
        self.assertEqual(len(result["decision"]["unresolved_conditions"]), 1)
        self.assertTrue(result["decision"]["human_review_required"])

        jg = result["justification_gap"]
        self.assertEqual(jg["status"], "COMPUTED")
        self.assertEqual(jg["numerator"], 1)
        self.assertEqual(jg["denominator"], 2)
        self.assertAlmostEqual(jg["value"], 0.5)

        # Verify JG is computed strictly from the independent reference table (not self-graded)
        alt_ref = {
            "CLM-DZSN-PHYTO-001": {"reference_evaluable": True, "justification_sufficient": False},
            "CLM-DZSN-ORIGIN-002": {"reference_evaluable": True, "justification_sufficient": False},
        }
        alt_result = evaluate_dz_sn_pilot_demo(allow_simulation=True, reference_table=alt_ref)
        self.assertAlmostEqual(alt_result["justification_gap"]["value"], 1.0)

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
        result = evaluate_dz_sn_pilot_demo(allow_simulation=True)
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
