# OTC Interface Contracts v1.0

Status: implementation-ready draft; not a deployed service or legal validation.

## Contract-wide rules
- API prefix `/v1`; payload schema `otc-1.0`; RFC 3339 UTC timestamps; ISO 8601 dates; ISO 3166-1 alpha-2 country codes.
- Every write requires `Idempotency-Key` and emits/accepts `correlation_id`. Same key + same body returns the original result; same key + different body returns `409 IDEMPOTENCY_KEY_REUSED`.
- Material records are append-only. Corrections create a new version or superseding record; historical records are never overwritten.
- Schema validation, software determinism and legal correctness are three different properties.

## Normalized evidence model
`Evidence` is the evidence item. `EvidenceLink` is the relation between one Evidence and one Claim. The relation carries SUPPORTS / CONTRADICTS / NEITHER / QUALIFIES / LIMITS, sufficiency status, rationale, requirement assessed and assessor. Do not store only arrays of claim IDs inside Evidence: one item may support one claim and contradict another.

## Interface contracts

### Document Registry — POST /v1/documents
Input: case ID, document type, media type, original-byte SHA-256, storage reference.
Preconditions: original bytes available to the service and hash computed from those bytes.
Output: immutable document record. Never silently replace bytes. Derived OCR/translation artifacts remain separate.

### Extraction — POST /v1/documents/{id}/extractions
Input: document ID, extractor/model version, configuration hash.
Output: extraction run, passages, source locators, warnings and manifest.
Must distinguish extraction failure, empty document and inaccessible source. Extraction cannot assign legal sufficiency.

### Claim Registry — POST /v1/claims
Input: Claim schema. Extracted claims require document locator; inference/derivation declares origin method. Registration does not establish truth. Confidence is extraction confidence only.

### Evidence Registry — POST /v1/evidence and POST /v1/evidence-links
Evidence records identifiable source material. EvidenceLink requires existing Claim and Evidence, same case or explicitly shared scope. SUFFICIENT requires rationale and identified assessor. Sufficiency is claim- and requirement-relative.

### Legal Source / Rule Registry — POST /v1/legal-sources and POST /v1/rules/{id}/versions
Rule version must reference one or more legal sources, exact citations, effective period, publication status, legal validation status, formal expression and test suite. ADOPTED_NOT_PUBLISHED, UNDER_NEGOTIATION, NOT_ACCESSIBLE and UNKNOWN cannot be silently promoted to OFFICIAL_PUBLISHED. New versions preserve supersession reason and trigger impact analysis.

### Classification — POST /v1/classifications
Store candidate HS code, nomenclature edition, method, evidence and review status. Model-proposed classification remains provisional until the declared validation procedure is complete.

### Applicability Checker — POST /v1/applicability-checks
Input: transaction direction/date, product, classification, exact rule version and legal sources. Check agreement, territories, direction, product scope, HS code/edition, effective period, legal status, tariff measure where relevant and exceptions. Never infer applicability from text similarity alone.
Results: APPLICABLE, NOT_APPLICABLE, UNCONFIRMED, NOT_EVALUABLE, LEGAL_CONFLICT.

### Evaluation Engine — POST /v1/evaluations
Requires exact rule version, applicability result and input manifest. Normal execution requires APPLICABLE. Otherwise record BLOCKED with reasons. Store engine version, environment, trace and results.

### Decision Engine — POST /v1/decisions
- CONFORME: applicable rule; completed evaluation; determinative classification/data established; sufficient evidence for each determinative condition; all conditions met; no unresolved material conflict.
- NON_CONFORME: at least one determinative legal condition is proven false using adequate evidence.
- INDETERMINE: rule applicable, but material facts/evidence remain insufficient or contradictory.
- NON_EVALUE: legal coverage, applicability, classification scope or rule representation is not established.
Missing, inaccessible or unsearched evidence alone cannot yield NON_CONFORME.

### Metric Engine — POST /v1/metric-runs
Inputs: benchmark case, system output, gold annotation version, metric-spec version. Output numerator, denominator, value, status, exclusions and diagnostics. JG denominator zero => NOT_COMPUTABLE, never zero. Publish coverage and selective risk beside abstention metrics.

### OVEP Exporter — POST /v1/ovep-exports
Export manifest, source hashes, rule/motor versions, traces, metrics, limitations, omissions and checksums. Identify redactions and reasons. Do not claim independent reproduction if essential dependencies or sources are inaccessible.

## Required invariants
1. Every extracted Claim has a source document and locator; otherwise its non-document origin is explicit.
2. Every EvidenceLink references existing Claim and Evidence.
3. Every RuleVersion references at least one LegalSource and an effective period.
4. Every ApplicabilityResult references exact RuleVersion and transaction date.
5. Every Evaluation references exact RuleVersion, ApplicabilityResult and input manifest.
6. Every Decision references one Evaluation.
7. CONFORME cannot have unresolved determinative conditions or blocking reasons.
8. NON_CONFORME requires a proven determinative breach.
9. NOT_SEARCHED is never serialized as NOT_FOUND_AFTER_SEARCH.
10. Historical records are immutable.

## Error envelope
`error_code`, `component`, `message`, `retryable`, `occurred_at`, `correlation_id`, optional `entity_id`, `details`.
Codes: DOC_HASH_MISSING, CLAIM_PROVENANCE_MISSING, EVIDENCE_LINK_INVALID, EVIDENCE_SUFFICIENCY_UNSUPPORTED, RULE_SOURCE_MISSING, RULE_VERSION_UNRESOLVED, RULE_EFFECTIVE_PERIOD_INVALID, APPLICABILITY_UNCONFIRMED, CLASSIFICATION_UNCONFIRMED, CONFLICT_UNRESOLVED, INSUFFICIENT_EVIDENCE, EVALUATION_INCOMPLETE, DECISION_GUARDRAIL_FAILED, IDEMPOTENCY_KEY_REUSED, METRIC_NOT_COMPUTABLE.

## Security and governance
Authenticate writes; separate public read from rule publication rights; preserve audit logs; sign/hash rule releases and OVEP manifests; minimize and protect commercial documents; do not publish confidential trade data without lawful basis and permission.
