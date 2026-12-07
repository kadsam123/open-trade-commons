"""Minimal, dependency-free demonstration adapters for Open Trade Commons v1.1.0.

Illustrates two strictly separated execution paths on the Algeria -> Senegal
(DZ -> SN) processed agro-food pilot corridor:

1. Unvalidated Rule Guardrail Path (``evaluate_dz_sn_unvalidated_rule_demo``):
   When a rule carries ``legal_validation_status = "NOT_VALIDATED"``, the
   Applicability Checker refuses to treat it as ``APPLICABLE``, returning
   ``UNCONFIRMED`` -> ``evaluation.execution_status = "BLOCKED"`` ->
   ``decision.state = "NON_EVALUE"``.

2. Explicit Synthetic Simulation Path (``evaluate_dz_sn_pilot_demo``):
   When a benchmark fixture explicitly uses ``legal_validation_status =
   "SIMULATION_FIXTURE"`` with ``allow_simulation=True``, the adapter executes
   under an explicit ``simulation_mode = True`` envelope:
   - Computes SHA-256 strictly over original raw document bytes (never metadata).
   - Anchors every extracted claim to the real document from which it was
     extracted (never borrows another document's ID for a missing certificate).
   - Separates file presence (``OBSERVED``) from evidentiary sufficiency
     (requires an explicit assessment record).
   - Produces ``INDETERMINE`` (never ``NON_CONFORME``) when the AfCFTA
     Certificate of Origin is ``NOT_PROVIDED``.
   - Computes Justification Gap (JG) against an independent reference fixture
     rather than self-grading its own output.

Important:
    No AfCFTA product-specific rule is claimed legally validated in this release.
"""

from __future__ import annotations

import hashlib
import json
import re
from datetime import date
from typing import Any, Dict, List, Optional, Tuple

from .validation import ContractError, compute_jg, require, validate_case_graph, validate_decision

SCHEMA_VERSION = "otc-1.0"
ADAPTER_VERSION = "otc-demo-adapter-1.1.0"
DEFAULT_TIMESTAMP = "2026-12-06T12:00:00Z"
DEFAULT_TRANSACTION_DATE = "2026-12-06"

# Deterministic raw bytes for synthetic pilot fixture documents (never hashed from metadata).
FIXTURE_DOCUMENT_BYTES: Dict[str, bytes] = {
    "doc-phyto": (
        b"%PDF-1.4\n"
        b"% OTC v1.1.0 Synthetic Fixture: Phytosanitary Certificate (DZ -> SN)\n"
        b"Issuer: Ministry of Agriculture (DZ)\n"
        b"Product: Processed Deglet Nour date paste (HS 2007.99)\n"
        b"Attestation: Sanitary inspection passed.\n"
        b"%%EOF\n"
    ),
    "doc-exporter-decl": (
        b"OTC v1.1.0 Synthetic Fixture: Exporter Commercial Origin Declaration\n"
        b"Exporter: Atlas Agro Cooperative (DZ)\n"
        b"Corridor: DZ -> SN\n"
        b"Declaration: Consignment declared originating under AfCFTA Annex 2.\n"
    ),
}

# Explicit independent OTVB reference table (decoupled from the adapter's own output).
# Used to score system-asserted claims without self-grading.
INDEPENDENT_DZ_SN_REFERENCE: Dict[str, Dict[str, Any]] = {
    "CLM-DZSN-PHYTO-001": {
        "reference_evaluable": True,
        "justification_sufficient": True,
        "reference_note": "Independent fixture key: phytosanitary attestation verified against DZ Ministry certificate.",
    },
    "CLM-DZSN-ORIGIN-002": {
        "reference_evaluable": True,
        "justification_sufficient": False,
        "reference_note": "Independent fixture key: exporter declaration alone is insufficient without AfCFTA Certificate of Origin.",
    },
}


def _sha256_bytes(raw_bytes: bytes) -> str:
    require(
        isinstance(raw_bytes, (bytes, bytearray)) and len(raw_bytes) > 0,
        "DOC_HASH_MISSING",
        "Original non-empty document bytes are required to compute SHA-256",
    )
    return f"sha256:{hashlib.sha256(bytes(raw_bytes)).hexdigest()}"


def _sha256_canonical_json(payload: Any) -> str:
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return f"sha256:{hashlib.sha256(canonical).hexdigest()}"


def _normalize_id(prefix: str, raw_id: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9._:-]+", "-", raw_id.strip().upper()).strip("-")
    if not cleaned:
        cleaned = "UNKNOWN"
    return f"{prefix}-{cleaned}"


def adapt_dzair_teranga_document(
    raw_doc: Dict[str, Any],
    case_id: str,
    raw_bytes: Optional[bytes] = None,
    created_at: str = DEFAULT_TIMESTAMP,
) -> Tuple[Optional[Dict[str, Any]], Dict[str, Any]]:
    """Adapt a ``dzair_teranga_app`` document record into OTC Document + Evidence records.

    When ``filename`` is present, ``raw_bytes`` MUST be supplied so ``sha256`` is
    computed over the original document bytes (never over metadata JSON).
    When ``filename`` is ``None``, the Evidence status is explicitly recorded as
    ``NOT_PROVIDED`` with ``source_document_id = None``.
    """
    raw_id = str(raw_doc["id"])
    doc_id = _normalize_id("DOC", raw_id)
    evidence_id = _normalize_id("EVD", raw_id)
    filename = raw_doc.get("filename")
    doc_name = str(raw_doc.get("name", raw_id))
    issuer = str(raw_doc.get("issuer", "UNKNOWN_ISSUER"))

    if filename:
        content_hash = _sha256_bytes(raw_bytes if raw_bytes is not None else b"")
        document_record: Optional[Dict[str, Any]] = {
            "schema_version": SCHEMA_VERSION,
            "document_id": doc_id,
            "case_id": case_id,
            "document_type": doc_name,
            "issuer": issuer,
            "filename": str(filename),
            "byte_length": len(raw_bytes),
            "sha256": content_hash,
            "created_at": created_at,
        }
        evidence_record: Dict[str, Any] = {
            "schema_version": SCHEMA_VERSION,
            "evidence_id": evidence_id,
            "case_id": case_id,
            "evidence_type": doc_name,
            "source_document_id": doc_id,
            "source_reference": f"{filename} ({issuer})",
            "observation_method": "DZAIR_TERANGA_VAULT_INGEST",
            "evidence_status": "OBSERVED",
            "created_at": created_at,
            "version": 1,
        }
    else:
        document_record = None
        evidence_record = {
            "schema_version": SCHEMA_VERSION,
            "evidence_id": evidence_id,
            "case_id": case_id,
            "evidence_type": doc_name,
            "source_document_id": None,
            "source_reference": f"Expected from {issuer}; not provided in shipment dossier",
            "observation_method": "DZAIR_TERANGA_VAULT_CHECK",
            "evidence_status": "NOT_PROVIDED",
            "created_at": created_at,
            "version": 1,
        }

    return document_record, evidence_record


def adapt_epistemic_engine_claim(
    raw_claim: Dict[str, Any],
    case_id: str,
    source_locations: List[Dict[str, Any]],
    claim_type: str = "REGULATORY_ASSERTION",
    decision_relevance: str = "DETERMINANT",
    origin_method: str = "DOCUMENT_EXTRACTION",
    created_at: str = DEFAULT_TIMESTAMP,
) -> Dict[str, Any]:
    """Adapt an ``epistemic-engine`` claim payload to an OTC ``Claim`` object.

    ``extraction_confidence`` records extractor confidence only and never
    establishes legal truth or evidentiary sufficiency.
    """
    claim_id = _normalize_id("CLM", str(raw_claim["claim_id"]))
    confidence = raw_claim.get("confidence")
    if confidence is not None:
        confidence = float(confidence)

    return {
        "schema_version": SCHEMA_VERSION,
        "claim_id": claim_id,
        "case_id": case_id,
        "statement": str(raw_claim["content"]),
        "claim_type": claim_type,
        "value": raw_claim.get("value"),
        "origin_method": origin_method,
        "information_status": "EXTRACTED",
        "decision_relevance": decision_relevance,
        "source_locations": source_locations,
        "extraction_confidence": confidence,
        "created_at": created_at,
        "version": 1,
    }


def assess_evidence_link(
    link_id: str,
    case_id: str,
    claim: Dict[str, Any],
    evidence: Dict[str, Any],
    policy_assessments: Dict[Tuple[str, str], Dict[str, Any]],
    is_determinative: bool = True,
    created_at: str = DEFAULT_TIMESTAMP,
) -> Dict[str, Any]:
    """Build an ``EvidenceLink`` without equating file presence to sufficiency.

    A present (``OBSERVED``) document only becomes ``SUFFICIENT`` when an
    explicit entry exists in ``policy_assessments`` with an authorized assessor
    and rationale. Without such an assessment, it remains ``NOT_ASSESSED``.
    """
    evd_status = evidence["evidence_status"]
    if evd_status in {"NOT_PROVIDED", "NOT_SEARCHED", "INACCESSIBLE", "NOT_FOUND_AFTER_SEARCH"}:
        return {
            "schema_version": SCHEMA_VERSION,
            "link_id": link_id,
            "case_id": case_id,
            "claim_id": claim["claim_id"],
            "evidence_id": evidence["evidence_id"],
            "relation": "NEITHER",
            "sufficiency_status": "INSUFFICIENT",
            "rationale": (
                f"Required evidence ({evidence['evidence_type']}) has status {evd_status}; "
                "extraction confidence or exporter declarations cannot substitute for missing proof."
            ),
            "assessor_type": "RULE_ENGINE",
            "is_determinative": is_determinative,
            "created_at": created_at,
            "version": 1,
        }

    assessment = policy_assessments.get((claim["claim_id"], evidence["evidence_id"]))
    if assessment is None:
        return {
            "schema_version": SCHEMA_VERSION,
            "link_id": link_id,
            "case_id": case_id,
            "claim_id": claim["claim_id"],
            "evidence_id": evidence["evidence_id"],
            "relation": "NEITHER",
            "sufficiency_status": "NOT_ASSESSED",
            "rationale": (
                f"Document {evidence['source_document_id']} is {evd_status}, "
                "but presence alone does not establish evidentiary sufficiency without explicit assessment."
            ),
            "assessor_type": "UNASSESSED",
            "is_determinative": is_determinative,
            "created_at": created_at,
            "version": 1,
        }

    return {
        "schema_version": SCHEMA_VERSION,
        "link_id": link_id,
        "case_id": case_id,
        "claim_id": claim["claim_id"],
        "evidence_id": evidence["evidence_id"],
        "relation": assessment["relation"],
        "sufficiency_status": assessment["sufficiency_status"],
        "rationale": assessment["rationale"],
        "assessor_type": assessment["assessor_type"],
        "is_determinative": is_determinative,
        "created_at": created_at,
        "version": 1,
    }


def check_applicability(
    case_id: str,
    rule_version: Dict[str, Any],
    export_country: str,
    import_country: str,
    transaction_date: str,
    allow_simulation: bool = False,
    applicability_id: str = "APP-DZSN-001",
    checked_at: str = DEFAULT_TIMESTAMP,
) -> Dict[str, Any]:
    """Deterministically evaluate rule applicability without hardcoding ``APPLICABLE``."""
    blocking_reasons: List[str] = []
    result = "APPLICABLE"

    tx_date = date.fromisoformat(transaction_date)
    eff_from = date.fromisoformat(rule_version["effective_from"])
    eff_to_raw = rule_version.get("effective_to")
    eff_to = date.fromisoformat(eff_to_raw) if eff_to_raw else None

    expected_corridor = rule_version.get("formal_expression", {}).get("corridor")
    actual_corridor = f"{export_country}->{import_country}"
    if expected_corridor and expected_corridor != actual_corridor:
        result = "NOT_APPLICABLE"
        blocking_reasons.append(
            f"Corridor {actual_corridor} does not match rule corridor {expected_corridor}."
        )
    elif tx_date < eff_from or (eff_to is not None and tx_date > eff_to):
        result = "NOT_APPLICABLE"
        blocking_reasons.append(
            f"Transaction date {transaction_date} falls outside effective period "
            f"[{rule_version['effective_from']}, {eff_to_raw or 'open'}]."
        )
    else:
        pub_status = rule_version.get("publication_status")
        val_status = rule_version.get("legal_validation_status")
        if pub_status != "OFFICIAL_PUBLISHED":
            result = "UNCONFIRMED"
            blocking_reasons.append(f"Rule publication_status is {pub_status}, not OFFICIAL_PUBLISHED.")
        if val_status == "VALIDATED_BY_COMPETENT_REVIEWER":
            pass
        elif val_status == "SIMULATION_FIXTURE":
            if not allow_simulation:
                result = "UNCONFIRMED"
                blocking_reasons.append(
                    "Rule legal_validation_status is SIMULATION_FIXTURE and allow_simulation is False."
                )
        else:
            result = "UNCONFIRMED"
            blocking_reasons.append(
                f"Rule legal_validation_status is {val_status}; unvalidated rules cannot be treated as APPLICABLE."
            )

    return {
        "schema_version": SCHEMA_VERSION,
        "applicability_id": applicability_id,
        "case_id": case_id,
        "rule_id": rule_version["rule_id"],
        "rule_version": rule_version["rule_version"],
        "export_country": export_country,
        "import_country": import_country,
        "transaction_date": transaction_date,
        "result": result,
        "blocking_reasons": blocking_reasons,
        "checker_version": ADAPTER_VERSION,
        "checked_at": checked_at,
    }


def score_claims_against_reference(
    claims: List[Dict[str, Any]],
    reference_table: Dict[str, Dict[str, Any]],
) -> Dict[str, Any]:
    """Compute Justification Gap against an independent reference table (no self-grading)."""
    jg_rows: List[Dict[str, Any]] = []
    for claim in claims:
        cid = claim["claim_id"]
        ref = reference_table.get(cid)
        if ref is None:
            jg_rows.append(
                {
                    "claim_id": cid,
                    "decision_relevance": claim["decision_relevance"],
                    "system_asserted": True,
                    "reference_evaluable": False,
                    "justification_sufficient": False,
                }
            )
        else:
            jg_rows.append(
                {
                    "claim_id": cid,
                    "decision_relevance": claim["decision_relevance"],
                    "system_asserted": True,
                    "reference_evaluable": bool(ref.get("reference_evaluable", False)),
                    "justification_sufficient": ref.get("justification_sufficient") is True,
                }
            )
    return compute_jg(jg_rows)


def build_default_dz_sn_inputs() -> Tuple[
    List[Dict[str, Any]],
    Dict[str, bytes],
    List[Dict[str, Any]],
    Dict[Tuple[str, str], Dict[str, Any]],
]:
    """Return honest Year-1 pilot fixtures (Algeria -> Senegal agro-food corridor).

    - ``doc-phyto`` has real deterministic fixture bytes and an explicit policy assessment.
    - ``doc-exporter-decl`` has real deterministic fixture bytes anchoring Claim 2's provenance.
    - ``doc-coo`` (AfCFTA Certificate of Origin) has ``filename = None`` -> ``NOT_PROVIDED``.
    """
    dzair_docs = [
        {
            "id": "doc-phyto",
            "name": "Phytosanitary Certificate",
            "issuer": "Ministry of Agriculture (DZ)",
            "stage": "Pre-Shipment",
            "status": "Customs Approved",
            "filename": "doc-phyto_phytosanitary.pdf",
            "updated_at": "2026-07-20T06:53:46.292900",
        },
        {
            "id": "doc-exporter-decl",
            "name": "Exporter Commercial Origin Declaration",
            "issuer": "Atlas Agro Cooperative (DZ)",
            "stage": "Pre-Shipment",
            "status": "Signed",
            "filename": "doc-exporter-decl_origin_statement.txt",
            "updated_at": "2026-07-21T09:15:00.000000",
        },
        {
            "id": "doc-coo",
            "name": "AfCFTA Certificate of Origin",
            "issuer": "Ministry of Trade (DZ)",
            "stage": "Customs Filing",
            "status": "Draft",
            "filename": None,
            "updated_at": None,
        },
    ]

    epistemic_claims = [
        {
            "claim_id": "DZSN-PHYTO-001",
            "content": "Consignment of processed Deglet Nour date paste (HS 2007.99) passed Algerian phytosanitary inspection.",
            "claim_type": "PHYTOSANITARY_CONFORMITY",
            "value": {"hs_code": "2007.99", "origin_country": "DZ", "destination_country": "SN"},
            "confidence": 0.94,
            "source_doc_raw_id": "doc-phyto",
            "locator": {"page": 1, "locator": "section:sanitary-attestation#L1-L4"},
            "required_evidence_raw_id": "doc-phyto",
        },
        {
            "claim_id": "DZSN-ORIGIN-002",
            "content": "Shipment qualifies for preferential AfCFTA Annex 2 originating status on the DZ->SN corridor.",
            "claim_type": "PREFERENTIAL_ORIGIN_STATUS",
            "value": {"agreement": "AfCFTA-Annex-2", "corridor": "DZ->SN"},
            "confidence": 0.87,
            "source_doc_raw_id": "doc-exporter-decl",
            "locator": {"page": 1, "locator": "line:exporter-declaration#L4"},
            "required_evidence_raw_id": "doc-coo",
        },
    ]

    policy_assessments = {
        ("CLM-DZSN-PHYTO-001", "EVD-DOC-PHYTO"): {
            "relation": "SUPPORTS",
            "sufficiency_status": "SUFFICIENT",
            "assessor_type": "VALIDATED_POLICY",
            "rationale": (
                "Explicit synthetic fixture policy verified DZ Ministry of Agriculture "
                "phytosanitary attestation for HS 2007.99."
            ),
        }
    }

    return dzair_docs, dict(FIXTURE_DOCUMENT_BYTES), epistemic_claims, policy_assessments


def _run_dz_sn_pipeline(
    legal_validation_status: str,
    allow_simulation: bool,
    dzair_docs: Optional[List[Dict[str, Any]]] = None,
    document_bytes: Optional[Dict[str, bytes]] = None,
    epistemic_claims: Optional[List[Dict[str, Any]]] = None,
    policy_assessments: Optional[Dict[Tuple[str, str], Dict[str, Any]]] = None,
    reference_table: Optional[Dict[str, Dict[str, Any]]] = None,
    case_id: str = "CASE-DZSN-AGRO-2026-001",
    created_at: str = DEFAULT_TIMESTAMP,
    transaction_date: str = DEFAULT_TRANSACTION_DATE,
) -> Dict[str, Any]:
    default_docs, default_bytes, default_claims, default_assessments = build_default_dz_sn_inputs()
    dzair_docs = default_docs if dzair_docs is None else dzair_docs
    document_bytes = default_bytes if document_bytes is None else document_bytes
    epistemic_claims = default_claims if epistemic_claims is None else epistemic_claims
    policy_assessments = default_assessments if policy_assessments is None else policy_assessments
    reference_table = INDEPENDENT_DZ_SN_REFERENCE if reference_table is None else reference_table

    documents: List[Dict[str, Any]] = []
    docs_by_raw_id: Dict[str, Dict[str, Any]] = {}
    evidence_items: List[Dict[str, Any]] = []
    evidence_by_raw_id: Dict[str, Dict[str, Any]] = {}

    for raw_doc in dzair_docs:
        raw_id = str(raw_doc["id"])
        raw_payload = document_bytes.get(raw_id)
        doc_rec, evd_rec = adapt_dzair_teranga_document(
            raw_doc,
            case_id=case_id,
            raw_bytes=raw_payload,
            created_at=created_at,
        )
        if doc_rec is not None:
            documents.append(doc_rec)
            docs_by_raw_id[raw_id] = doc_rec
        evidence_items.append(evd_rec)
        evidence_by_raw_id[raw_id] = evd_rec

    claims: List[Dict[str, Any]] = []
    evidence_links: List[Dict[str, Any]] = []
    required_conditions: List[str] = []
    satisfied_conditions: List[str] = []
    failed_conditions: List[str] = []
    unresolved_conditions: List[str] = []
    blocking_reasons: List[str] = []

    for idx, raw_claim in enumerate(epistemic_claims, start=1):
        source_raw_id = str(raw_claim["source_doc_raw_id"])
        require(
            source_raw_id in docs_by_raw_id,
            "CLAIM_DOCUMENT_UNKNOWN",
            f"Source document '{source_raw_id}' is not present; never borrow another document's provenance.",
        )
        source_doc_id = docs_by_raw_id[source_raw_id]["document_id"]
        loc_meta = raw_claim.get("locator", {})
        source_locations = [
            {
                "document_id": source_doc_id,
                "page": loc_meta.get("page"),
                "locator": loc_meta.get("locator"),
            }
        ]

        claim = adapt_epistemic_engine_claim(
            raw_claim=raw_claim,
            case_id=case_id,
            source_locations=source_locations,
            claim_type=str(raw_claim.get("claim_type", "REGULATORY_ASSERTION")),
            decision_relevance="DETERMINANT",
            origin_method="DOCUMENT_EXTRACTION",
            created_at=created_at,
        )
        claims.append(claim)

        evd = evidence_by_raw_id[str(raw_claim["required_evidence_raw_id"])]
        link = assess_evidence_link(
            link_id=f"LNK-DZSN-{idx:03d}",
            case_id=case_id,
            claim=claim,
            evidence=evd,
            policy_assessments=policy_assessments,
            is_determinative=True,
            created_at=created_at,
        )
        evidence_links.append(link)

        cond_id = f"COND-{idx}-{claim['claim_type']}"
        required_conditions.append(cond_id)
        if link["relation"] == "SUPPORTS" and link["sufficiency_status"] == "SUFFICIENT":
            satisfied_conditions.append(cond_id)
        elif link["relation"] == "CONTRADICTS" and link["sufficiency_status"] == "SUFFICIENT":
            failed_conditions.append(cond_id)
        else:
            unresolved_conditions.append(cond_id)
            blocking_reasons.append(
                f"{evd['evidence_type']} status={evd['evidence_status']}, "
                f"link sufficiency={link['sufficiency_status']} "
                "(insufficient/unassessed evidence yields INDETERMINE, never NON_CONFORME)"
            )

    formal_expression = {
        "fixture_notice": (
            "Synthetic Year-1 pilot fixture; no AfCFTA product-specific rule is claimed legally validated."
        ),
        "corridor": "DZ->SN",
        "sector": "processed_agro_food",
        "required_conditions": required_conditions,
    }
    rule_id = (
        "RULE-SIM-DZSN-AGRO-001"
        if legal_validation_status == "SIMULATION_FIXTURE"
        else "RULE-DRAFT-DZSN-AGRO-001"
    )
    rule_version = {
        "schema_version": SCHEMA_VERSION,
        "rule_id": rule_id,
        "rule_version": 1,
        "agreement_id": "AfCFTA-Annex-2",
        "legal_source_ids": ["LSRC-AFCFTA-ANNEX2-DRAFT-REF"],
        "formal_expression": formal_expression,
        "effective_from": "2021-01-01",
        "effective_to": None,
        "publication_status": "OFFICIAL_PUBLISHED",
        "legal_validation_status": legal_validation_status,
        "rule_hash": _sha256_canonical_json(formal_expression),
        "created_at": created_at,
    }

    case_graph = {
        "case_id": case_id,
        "documents": documents,
        "claims": claims,
        "evidence": evidence_items,
        "evidence_links": evidence_links,
        "rule_version": rule_version,
    }
    validate_case_graph(case_graph)

    applicability = check_applicability(
        case_id=case_id,
        rule_version=rule_version,
        export_country="DZ",
        import_country="SN",
        transaction_date=transaction_date,
        allow_simulation=allow_simulation,
        applicability_id="APP-DZSN-001",
        checked_at=created_at,
    )

    simulation_mode = legal_validation_status == "SIMULATION_FIXTURE" and allow_simulation

    if applicability["result"] != "APPLICABLE":
        evaluation = {
            "schema_version": SCHEMA_VERSION,
            "evaluation_id": "EVL-DZSN-001",
            "case_id": case_id,
            "input_manifest_hash": _sha256_canonical_json(case_graph),
            "rule_id": rule_version["rule_id"],
            "rule_version": rule_version["rule_version"],
            "applicability_id": applicability["applicability_id"],
            "engine_version": ADAPTER_VERSION,
            "execution_status": "BLOCKED",
            "calculation_results": {"evaluated": False},
            "blocking_conditions": list(applicability["blocking_reasons"]),
            "started_at": created_at,
            "completed_at": created_at,
        }
        decision = {
            "schema_version": SCHEMA_VERSION,
            "decision_id": "DEC-DZSN-001",
            "case_id": case_id,
            "evaluation_id": evaluation["evaluation_id"],
            "state": "NON_EVALUE",
            "scope": "AfCFTA Annex 2 Pilot — Unvalidated Rule Guardrail (DZ -> SN)",
            "satisfied_conditions": [],
            "failed_conditions": [],
            "unresolved_conditions": required_conditions,
            "blocking_reasons": list(applicability["blocking_reasons"]),
            "failure_based_only_on_missing_evidence": False,
            "human_review_required": True,
            "created_at": created_at,
            "version": 1,
        }
    else:
        evaluation = {
            "schema_version": SCHEMA_VERSION,
            "evaluation_id": "EVL-DZSN-001",
            "case_id": case_id,
            "input_manifest_hash": _sha256_canonical_json(case_graph),
            "rule_id": rule_version["rule_id"],
            "rule_version": rule_version["rule_version"],
            "applicability_id": applicability["applicability_id"],
            "engine_version": ADAPTER_VERSION,
            "execution_status": "COMPLETED",
            "calculation_results": {
                "required_count": len(required_conditions),
                "satisfied_count": len(satisfied_conditions),
                "failed_count": len(failed_conditions),
                "unresolved_count": len(unresolved_conditions),
            },
            "blocking_conditions": unresolved_conditions,
            "started_at": created_at,
            "completed_at": created_at,
        }
        if failed_conditions:
            decision_state = "NON_CONFORME"
        elif unresolved_conditions or not required_conditions or len(satisfied_conditions) != len(required_conditions):
            decision_state = "INDETERMINE"
            if not unresolved_conditions and not blocking_reasons:
                blocking_reasons.append("Not all required conditions were positively evaluated and satisfied.")
        else:
            decision_state = "CONFORME"

        decision = {
            "schema_version": SCHEMA_VERSION,
            "decision_id": "DEC-DZSN-001",
            "case_id": case_id,
            "evaluation_id": evaluation["evaluation_id"],
            "state": decision_state,
            "scope": (
                "SIMULATION FIXTURE — AfCFTA Annex 2 Pilot Demo (Processed Agro-Food, DZ -> SN)"
                if simulation_mode
                else "AfCFTA Annex 2 Pilot Evaluation (Processed Agro-Food, DZ -> SN)"
            ),
            "satisfied_conditions": satisfied_conditions,
            "failed_conditions": failed_conditions,
            "unresolved_conditions": unresolved_conditions,
            "blocking_reasons": blocking_reasons,
            "failure_based_only_on_missing_evidence": False,
            "human_review_required": decision_state != "CONFORME",
            "created_at": created_at,
            "version": 1,
        }

    validate_decision(decision, applicability, evaluation, evidence_links)
    jg_metric = score_claims_against_reference(claims, reference_table)

    return {
        "simulation_mode": simulation_mode,
        "case_graph": case_graph,
        "applicability": applicability,
        "evaluation": evaluation,
        "decision": decision,
        "justification_gap": jg_metric,
    }


def evaluate_dz_sn_unvalidated_rule_demo(**kwargs: Any) -> Dict[str, Any]:
    """Demonstrate guardrail: ``NOT_VALIDATED`` rule -> ``UNCONFIRMED`` -> ``NON_EVALUE``."""
    return _run_dz_sn_pipeline(
        legal_validation_status="NOT_VALIDATED",
        allow_simulation=False,
        **kwargs,
    )


def evaluate_dz_sn_pilot_demo(
    allow_simulation: bool = True,
    **kwargs: Any,
) -> Dict[str, Any]:
    """Demonstrate explicit synthetic fixture: ``SIMULATION_FIXTURE`` -> ``INDETERMINE`` + JG."""
    return _run_dz_sn_pipeline(
        legal_validation_status="SIMULATION_FIXTURE",
        allow_simulation=allow_simulation,
        **kwargs,
    )


if __name__ == "__main__":
    unvalidated = evaluate_dz_sn_unvalidated_rule_demo()
    simulated = evaluate_dz_sn_pilot_demo(allow_simulation=True)

    output = {
        "unvalidated_rule_guardrail": {
            "simulation_mode": unvalidated["simulation_mode"],
            "rule_id": unvalidated["case_graph"]["rule_version"]["rule_id"],
            "legal_validation_status": unvalidated["case_graph"]["rule_version"]["legal_validation_status"],
            "applicability_result": unvalidated["applicability"]["result"],
            "evaluation_status": unvalidated["evaluation"]["execution_status"],
            "decision_state": unvalidated["decision"]["state"],
            "blocking_reasons": unvalidated["decision"]["blocking_reasons"],
        },
        "synthetic_simulation_pilot": {
            "simulation_mode": simulated["simulation_mode"],
            "case_id": simulated["case_graph"]["case_id"],
            "corridor": f"{simulated['applicability']['export_country']}->{simulated['applicability']['import_country']}",
            "rule_id": simulated["case_graph"]["rule_version"]["rule_id"],
            "legal_validation_status": simulated["case_graph"]["rule_version"]["legal_validation_status"],
            "applicability_result": simulated["applicability"]["result"],
            "decision_state": simulated["decision"]["state"],
            "unresolved_conditions": simulated["decision"]["unresolved_conditions"],
            "blocking_reasons": simulated["decision"]["blocking_reasons"],
            "justification_gap_vs_independent_reference": simulated["justification_gap"],
        },
    }
    print(json.dumps(output, indent=2))
