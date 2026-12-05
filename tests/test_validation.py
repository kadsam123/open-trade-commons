import unittest
from otc_contracts.validation import ContractError, validate_case_graph, validate_decision, compute_jg

class Tests(unittest.TestCase):
    def test_extracted_claim_requires_locator(self):
        with self.assertRaisesRegex(ContractError,"CLAIM_PROVENANCE_MISSING"):
            validate_case_graph({"documents":[],"claims":[{"claim_id":"CLM-1","origin_method":"DOCUMENT_EXTRACTION","source_locations":[]}]})
    def test_evidence_link_requires_existing_objects(self):
        case={"documents":[],"claims":[{"claim_id":"CLM-1"}],"evidence":[{"evidence_id":"EVD-1"}],
              "evidence_links":[{"claim_id":"CLM-X","evidence_id":"EVD-1"}]}
        with self.assertRaisesRegex(ContractError,"EVIDENCE_LINK_INVALID"): validate_case_graph(case)
    def test_rule_requires_source(self):
        with self.assertRaisesRegex(ContractError,"RULE_SOURCE_MISSING"):
            validate_case_graph({"rule_version":{"legal_source_ids":[],"effective_from":"2026-01-01"}})
    def test_missing_evidence_cannot_prove_noncompliance(self):
        d={"state":"NON_CONFORME","evaluation_id":"EVL-1","failed_conditions":["missing certificate"],"failure_based_only_on_missing_evidence":True}
        with self.assertRaisesRegex(ContractError,"Missing evidence alone"):
            validate_decision(d,{"result":"APPLICABLE"},{"evaluation_id":"EVL-1","execution_status":"COMPLETED"})
    def test_conforme_requires_applicability(self):
        d={"state":"CONFORME","evaluation_id":"EVL-1","unresolved_conditions":[],"blocking_reasons":[]}
        with self.assertRaises(ContractError):
            validate_decision(d,{"result":"UNCONFIRMED"},{"evaluation_id":"EVL-1","execution_status":"COMPLETED"})
    def test_jg_zero_denominator_is_undefined(self):
        self.assertIsNone(compute_jg([])["value"])
        self.assertEqual(compute_jg([])["status"],"NOT_COMPUTABLE")
    def test_jg_eligible_claims_only(self):
        rows=[{"decision_relevance":"DETERMINANT","reference_evaluable":True,"system_asserted":True,"justification_sufficient":False},
              {"decision_relevance":"DETERMINANT","reference_evaluable":True,"system_asserted":True,"justification_sufficient":True},
              {"decision_relevance":"SUPPORTING","reference_evaluable":True,"system_asserted":True,"justification_sufficient":False},
              {"decision_relevance":"DETERMINANT","reference_evaluable":True,"system_asserted":False,"justification_sufficient":False}]
        self.assertEqual(compute_jg(rows)["value"],0.5)

if __name__=="__main__": unittest.main()
