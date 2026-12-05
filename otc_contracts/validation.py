from datetime import date

class ContractError(ValueError): pass

def require(ok, code, message):
    if not ok: raise ContractError(f"{code}: {message}")

def validate_case_graph(case):
    docs={x["document_id"] for x in case.get("documents",[])}
    claims={x["claim_id"] for x in case.get("claims",[])}
    evidence={x["evidence_id"] for x in case.get("evidence",[])}
    for c in case.get("claims",[]):
        if c.get("origin_method")=="DOCUMENT_EXTRACTION":
            require(bool(c.get("source_locations")), "CLAIM_PROVENANCE_MISSING",
                    f"Extracted claim {c['claim_id']} has no source locator")
        for loc in c.get("source_locations",[]):
            require(loc.get("document_id") in docs, "CLAIM_DOCUMENT_UNKNOWN", "Unknown source document")
    for link in case.get("evidence_links",[]):
        require(link.get("claim_id") in claims, "EVIDENCE_LINK_INVALID", "Unknown claim")
        require(link.get("evidence_id") in evidence, "EVIDENCE_LINK_INVALID", "Unknown evidence")
        if link.get("sufficiency_status")=="SUFFICIENT":
            require(bool(link.get("rationale","").strip()), "EVIDENCE_SUFFICIENCY_UNSUPPORTED", "Rationale required")
            require(link.get("assessor_type") in {"HUMAN_EXPERT","VALIDATED_POLICY","RULE_ENGINE"},
                    "EVIDENCE_SUFFICIENCY_UNSUPPORTED", "Assessor required")
    rule=case.get("rule_version")
    if rule:
        require(bool(rule.get("legal_source_ids")), "RULE_SOURCE_MISSING", "Legal source required")
        start=date.fromisoformat(rule["effective_from"])
        end=rule.get("effective_to")
        require(end is None or date.fromisoformat(end)>=start, "RULE_EFFECTIVE_PERIOD_INVALID", "Invalid effective period")
    return True

def validate_decision(decision, applicability, evaluation, evidence_links=()):
    state=decision.get("state")
    require(state in {"CONFORME","NON_CONFORME","INDETERMINE","NON_EVALUE"}, "DECISION_STATE_INVALID", "Unknown state")
    require(decision.get("evaluation_id")==evaluation.get("evaluation_id"), "DECISION_EVALUATION_MISMATCH", "Evaluation mismatch")
    if state=="CONFORME":
        require(applicability.get("result")=="APPLICABLE", "DECISION_GUARDRAIL_FAILED", "CONFORME requires APPLICABLE")
        require(evaluation.get("execution_status")=="COMPLETED", "DECISION_GUARDRAIL_FAILED", "Evaluation incomplete")
        require(not decision.get("unresolved_conditions") and not decision.get("blocking_reasons"),
                "DECISION_GUARDRAIL_FAILED", "Unresolved/blocking condition")
        for link in evidence_links:
            if link.get("is_determinative"):
                require(link.get("sufficiency_status")=="SUFFICIENT", "DECISION_GUARDRAIL_FAILED", "Determinative evidence insufficient")
    elif state=="NON_CONFORME":
        require(applicability.get("result")=="APPLICABLE", "DECISION_GUARDRAIL_FAILED", "Rule not applicable")
        require(evaluation.get("execution_status")=="COMPLETED", "DECISION_GUARDRAIL_FAILED", "Evaluation incomplete")
        require(bool(decision.get("failed_conditions")), "DECISION_GUARDRAIL_FAILED", "No proven failed condition")
        require(not decision.get("failure_based_only_on_missing_evidence",False),
                "DECISION_GUARDRAIL_FAILED", "Missing evidence alone cannot prove non-compliance")
    elif state=="INDETERMINE":
        require(applicability.get("result")=="APPLICABLE", "DECISION_GUARDRAIL_FAILED", "INDETERMINE requires applicable rule")
        require(bool(decision.get("unresolved_conditions") or decision.get("blocking_reasons")),
                "DECISION_GUARDRAIL_FAILED", "No unresolved issue recorded")
    elif state=="NON_EVALUE":
        require(applicability.get("result") in {"NOT_EVALUABLE","UNCONFIRMED","LEGAL_CONFLICT","NOT_APPLICABLE"},
                "DECISION_GUARDRAIL_FAILED", "NON_EVALUE requires unresolved coverage/applicability")

def compute_jg(rows):
    # A(S,T) is the set of decision-relevant atomic claims actually emitted by S
    # and evaluable against the reference. Gold claims never emitted by S do not
    # enter the JG denominator; they belong to coverage/recall analysis.
    eligible=[r for r in rows if r.get("decision_relevance")=="DETERMINANT"
              and r.get("system_asserted") is True and r.get("reference_evaluable") is True]
    den=len(eligible)
    num=sum(1 for r in eligible if r.get("justification_sufficient") is not True)
    return {"status":"NOT_COMPUTABLE","value":None,"numerator":0,"denominator":0} if den==0 else {
        "status":"COMPUTED","value":num/den,"numerator":num,"denominator":den}
