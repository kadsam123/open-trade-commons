"""Minimal, dependency-free demonstration adapters for Open Trade Commons v1.0.

Illustrates how:
1. A commercial trade document record shaped like ``dzair_teranga_app``
   (``app/storage/documents.json``) maps into OTC Document & Evidence objects,
   preserving explicit absence states (``NOT_PROVIDED``) when no file is supplied.
2. An extracted claim shaped like ``epistemic-engine`` (``epistemic_engine/models.py``)
   maps into an OTC ``Claim`` bound to a source document locator (keeping extraction
   confidence strictly separate from legal sufficiency).
3. ``otc_contracts.validation`` validates the full case graph, enforces the
   4-state epistemic guardrail (producing ``INDETERMINE`` — never ``NON_CONFORME`` —
   when the AfCFTA Certificate of Origin is missing), and computes the
   Justification Gap (JG).

Important:
    The illustrative AfCFTA Annex 2 agro-food rule embedded in this demo is a
    non-normative synthetic fixture (``legal_validation_status = "NOT_VALIDATED"``).
    No AfCFTA product-specific rule is claimed legally validated here.
"""

from __future__ import annotations

import hashlib
import json
import re
from typing import Any, Dict, List, Optional, Tuple

from .validation import compute_jg, validate_case_graph, validate_decision

SCHEMA_VERSION = "otc-1.0"
DEFAULT_TIMESTAMP = "2026-12-05T12:00:00Z"
DEFAULT_TRANSACTION_DATE = "2026-12-05"


def _sha256_prefixed(payload: Any) -> str:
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
    created_at: str = DEFAULT_TIMESTAMP,
) -> Tuple[Optional[Dict[str, Any]], Dict[str, Any]]:
    """Adapt a ``dzair_teranga_app`` document entry to OTC Document + Evidence records.

    In ``dzair_teranga_app``, each trade document carries ``id``, ``name``, ``issuer``,
    ``stage``, ``status``, ``filename``, and ``updated_at``. When ``filename`` is
    ``None``, the document has not been supplied and its OTC Evidence status is
    explicitly recorded as ``NOT_PROVIDED`` (never collapsed to ``NOT_FOUND_AFTER_SEARCH``).
    """
    raw_id = str(raw_doc["id"])
    doc_id = _normalize_id("DOC", raw_id)
    evidence_id = _normalize_id("EVD", raw_id)
    filename = raw_doc.get("filename")
    doc_name = str(raw_doc.get("name", raw_id))
    issuer = str(raw_doc.get("issuer", "UNKNOWN_ISSUER"))

    if filename:
        document_record: Optional[Dict[str, Any]] = {
            "schema_version": SCHEMA_VERSION,
            "document_id": doc_id,
            "case_id": case_id,
            "document_type": doc_name,
            "issuer": issuer,
            "filename": str(filename),
            "sha256": _sha256_prefixed({"id": raw_id, "filename": filename, "issuer": issuer}),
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
    """Adapt an ``epistemic-engine`` claim payload to an OTC ``Claim`` contract object.

    ``epistemic-engine`` payloads carry ``claim_id``, ``content``, and optional
    ``confidence`` / ``sources``. Per OTC contracts, ``extraction_confidence`` is
    extraction confidence only and never establishes legal truth or sufficiency.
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


def build_default_dz_sn_inputs() -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    """Return realistic Year-1 pilot fixtures (Algeria -> Senegal agro-food corridor).

    Document records mirror ``dzair_teranga_app/app/storage/documents.json``:
    the Phytosanitary Certificate PDF is present, whereas the AfCFTA Certificate
    of Origin has ``filename: None`` (``NOT_PROVIDED``).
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
            "locator": {"page": 1, "locator": "section:sanitary-attestation#L1-L4"},
            "linked_doc_raw_id": "doc-phyto",
        },
        {
            "claim_id": "DZSN-ORIGIN-002",
            "content": "Shipment qualifies for preferential AfCFTA Annex 2 originating status on the DZ->SN corridor.",
            "claim_type": "PREFERENTIAL_ORIGIN_STATUS",
            "value": {"agreement": "AfCFTA-Annex-2", "corridor": "DZ->SN"},
            "confidence": 0.87,
            "locator": {"page": 1, "locator": "header:exporter-declaration#L2"},
            "linked_doc_raw_id": "doc-coo",
        },
    ]

    return dzair_docs, epistemic_claims


def evaluate_dz_sn_pilot_demo(
    dzair_docs: Optional[List[Dict[str, Any]]] = None,
    epistemic_claims: Optional[List[Dict[str, Any]]] = None,
    case_id: str = "CASE-DZSN-AGRO-2026-001",
    created_at: str = DEFAULT_TIMESTAMP,
    transaction_date: str = DEFAULT_TRANSACTION_DATE,
) -> Dict[str, Any]:
    """Execute a complete OTC v1.0 contract validation demo on the DZ -> SN corridor.

    Demonstrates that when a determinative claim relies on a missing AfCFTA
    Certificate of Origin (``NOT_PROVIDED``), the Decision Engine MUST output
    ``INDETERMINE`` (never ``NON_CONFORME``), and ``compute_jg`` exposes the
    resulting Justification Gap (``JG = 0.5`` across 2 determinant claims).
    """
    if dzair_docs is None or epistemic_claims is None:
        default_docs, default_claims = build_default_dz_sn_inputs()
        dzair_docs = default_docs if dzair_docs is None else dzair_docs
        epistemic_claims = default_claims if epistemic_claims is None else epistemic_claims

    documents: List[Dict[str, Any]] = []
    evidence_items: List[Dict[str, Any]] = []
    evidence_by_raw_id: Dict[str, Dict[str, Any]] = {}

    for raw_doc in dzair_docs:
        doc_rec, evd_rec = adapt_dzair_teranga_document(raw_doc, case_id=case_id, created_at=created_at)
        if doc_rec is not None:
            documents.append(doc_rec)
        evidence_items.append(evd_rec)
        evidence_by_raw_id[str(raw_doc["id"])] = evd_rec

    if not documents:
        raise ValueError("At least one source document is required to anchor extracted claims.")

    anchor_doc_id = documents[0]["document_id"]
    claims: List[Dict[str, Any]] = []
    evidence_links: List[Dict[str, Any]] = []
    jg_rows: List[Dict[str, Any]] = []
    satisfied_conditions: List[str] = []
    unresolved_conditions: List[str] = []
    blocking_reasons: List[str] = []

    for idx, raw_claim in enumerate(epistemic_claims, start=1):
        linked_raw_id = str(raw_claim.get("linked_doc_raw_id", ""))
        evd = evidence_by_raw_id[linked_raw_id]
        source_doc_id = evd["source_document_id"] or anchor_doc_id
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

        is_present = evd["evidence_status"] in {"OBSERVED", "VERIFIED"}
        if is_present:
            relation = "SUPPORTS"
            sufficiency_status = "SUFFICIENT"
            rationale = (
                f"Document {evd['source_document_id']} ({evd['evidence_type']}) was observed "
                "and supports the phytosanitary prerequisite for the demo fixture."
            )
            satisfied_conditions.append(f"COND-{idx}-{claim['claim_type']}")
        else:
            relation = "NEITHER"
            sufficiency_status = "INSUFFICIENT"
            rationale = (
                f"Required evidence ({evd['evidence_type']}) has status "
                f"{evd['evidence_status']}; extraction confidence cannot substitute for documentary proof."
            )
            unresolved_conditions.append(f"COND-{idx}-{claim['claim_type']}")
            blocking_reasons.append(
                f"{evd['evidence_type']} is {evd['evidence_status']} "
                "(missing evidence yields INDETERMINE, never NON_CONFORME)"
            )

        link = {
            "schema_version": SCHEMA_VERSION,
            "link_id": f"LNK-DZSN-{idx:03d}",
            "case_id": case_id,
            "claim_id": claim["claim_id"],
            "evidence_id": evd["evidence_id"],
            "relation": relation,
            "sufficiency_status": sufficiency_status,
            "rationale": rationale,
            "assessor_type": "RULE_ENGINE",
            "created_at": created_at,
            "version": 1,
        }
        evidence_links.append(link)

        jg_rows.append(
            {
                "claim_id": claim["claim_id"],
                "decision_relevance": claim["decision_relevance"],
                "system_asserted": True,
                "reference_evaluable": True,
                "justification_sufficient": sufficiency_status == "SUFFICIENT",
            }
        )

    # Illustrative non-normative demo fixture — NOT a legally validated AfCFTA rule.
    formal_expression = {
        "fixture_notice": "Non-normative Year-1 pilot demo fixture; no AfCFTA rule is claimed legally validated.",
        "corridor": "DZ->SN",
        "sector": "processed_agro_food",
        "required_documents": ["Phytosanitary Certificate", "AfCFTA Certificate of Origin"],
    }
    rule_version = {
        "schema_version": SCHEMA_VERSION,
        "rule_id": "RULE-DEMO-AFCFTA-AGRO-001",
        "rule_version": 1,
        "agreement_id": "AfCFTA-Annex-2",
        "legal_source_ids": ["LSRC-AFCFTA-ANNEX2-DRAFT-REF"],
        "formal_expression": formal_expression,
        "effective_from": "2021-01-01",
        "effective_to": None,
        "publication_status": "OFFICIAL_PUBLISHED",
        "legal_validation_status": "NOT_VALIDATED",
        "rule_hash": _sha256_prefixed(formal_expression),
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

    applicability = {
        "schema_version": SCHEMA_VERSION,
        "applicability_id": "APP-DZSN-001",
        "case_id": case_id,
        "rule_id": rule_version["rule_id"],
        "rule_version": rule_version["rule_version"],
        "export_country": "DZ",
        "import_country": "SN",
        "transaction_date": transaction_date,
        "result": "APPLICABLE",
        "blocking_reasons": [],
        "checker_version": "otc-demo-adapter-0.1.0",
        "checked_at": created_at,
    }

    evaluation = {
        "schema_version": SCHEMA_VERSION,
        "evaluation_id": "EVL-DZSN-001",
        "case_id": case_id,
        "input_manifest_hash": _sha256_prefixed(case_graph),
        "rule_id": rule_version["rule_id"],
        "rule_version": rule_version["rule_version"],
        "applicability_id": applicability["applicability_id"],
        "engine_version": "otc-demo-adapter-0.1.0",
        "execution_status": "COMPLETED",
        "calculation_results": {
            "satisfied_count": len(satisfied_conditions),
            "unresolved_count": len(unresolved_conditions),
        },
        "blocking_conditions": unresolved_conditions,
        "started_at": created_at,
        "completed_at": created_at,
    }

    decision_state = "INDETERMINE" if unresolved_conditions else "CONFORME"
    decision = {
        "schema_version": SCHEMA_VERSION,
        "decision_id": "DEC-DZSN-001",
        "case_id": case_id,
        "evaluation_id": evaluation["evaluation_id"],
        "state": decision_state,
        "scope": "AfCFTA Annex 2 Pilot Demo — Processed Agro-Food (DZ -> SN)",
        "satisfied_conditions": satisfied_conditions,
        "failed_conditions": [],
        "unresolved_conditions": unresolved_conditions,
        "blocking_reasons": blocking_reasons,
        "human_review_required": bool(unresolved_conditions),
        "created_at": created_at,
        "version": 1,
    }

    # Attach transient determinative flags only for guardrail validation (not serialized in schema).
    validation_links = [{**lnk, "is_determinative": True} for lnk in evidence_links]
    validate_decision(decision, applicability, evaluation, validation_links)

    jg_metric = compute_jg(jg_rows)

    return {
        "case_graph": case_graph,
        "applicability": applicability,
        "evaluation": evaluation,
        "decision": decision,
        "justification_gap": jg_metric,
    }


if __name__ == "__main__":
    result = evaluate_dz_sn_pilot_demo()
    summary = {
        "case_id": result["case_graph"]["case_id"],
        "corridor": f"{result['applicability']['export_country']}->{result['applicability']['import_country']}",
        "rule_id": result["case_graph"]["rule_version"]["rule_id"],
        "legal_validation_status": result["case_graph"]["rule_version"]["legal_validation_status"],
        "decision_state": result["decision"]["state"],
        "unresolved_conditions": result["decision"]["unresolved_conditions"],
        "blocking_reasons": result["decision"]["blocking_reasons"],
        "justification_gap": result["justification_gap"],
    }
    print(json.dumps(summary, indent=2))
