# Open Trade Commons — Technical & Academic Review Dossier

**Prepared for:** Fouaz, Expert Systems Engineer  
**Subject:** Architectural, Epistemological & Systems-Engineering Review of *Open Trade Commons* (v1.0 Reference Contracts & Pilot Architecture)  
**Date:** December 5, 2026  
**Repository:** [`open-trade-commons`](https://github.com/kadsam123/open-trade-commons)  
**Status:** Technical Contracts v1.0 Reference Kit + Verified Minimal Pilot Adapter *(Pre-Production / Pre-Legal-Validation)*

---

## 1. Executive Brief

**Open Trade Commons (OTC)** is an open, self-hostable public infrastructure for **evidence-based, independently verifiable regulatory decisions in international trade**. Its founding engineering maxim is:

> *"Don't trust the AI. Verify the reasoning."*

Rather than deploying Large Language Models (LLMs) directly as opaque compliance oracles—and rather than promising an unattainable *"zero hallucination"* guarantee—OTC separates **probabilistic document extraction** from **deterministic legal rule evaluation**, connected by an append-only, content-addressed graph of typed claims, documentary evidence, qualified evidence links, versioned legal rules, and four-state epistemic decisions.

> [!IMPORTANT]
> **Epistemic Discipline & Current Scope Honesty**
> OTC explicitly distinguishes three orthogonal properties that are frequently conflated in AI-for-law systems:
> 1. **Schema validity** (structural conformance to JSON Schema Draft 2020-12),
> 2. **Software determinism** (bit-reproducible evaluation given pinned inputs, rule versions, and engine version), and
> 3. **Legal validity** (normative correctness validated by competent customs/legal reviewers).
>
> The current v1.0 release delivers the **formal technical contracts, cross-object validator, and a minimal demonstration adapter**. It is **not** a deployed production engine, and **no AfCFTA product-specific rule is claimed to be legally validated** at this stage.

---

## 2. Motivation & Architectural Evolution

The project evolved across four distinct engineering iterations driven by empirical field observations and epistemic benchmarking:

| Generation | Prototype(s) | Core Lesson / Structural Limitation |
| :--- | :--- | :--- |
| **V0 — Field Discovery** | `dzair_teranga_app` | On the Algeria–Senegal (`DZ → SN`) corridor, small agro-food exporters are blocked less by lack of demand than by customs opacity, fragmented documentation, and prohibitive verification costs. |
| **V1 — Commercial SaaS** | `atlas_corr`, `meridian-tariff-shield` | Coupling LLM extraction directly to tariff/origin determination creates unquantified legal hallucination risk; locking verification inside a proprietary SaaS prevents independent third-party audit or contestation. |
| **V2 — Deterministic Separation** | `ifc-compliance`, `epistemic-engine`, `dual-reality-engine` | Decoupling probabilistic extraction from deterministic rule checking—and measuring LLM epistemic failure modes empirically—revealed the need for formal provenance invariants and explicit abstention states. |
| **V3 — Public Commons (Current)** | **`open-trade-commons`** | Inversion of the stack: OTC becomes an open, self-hostable public infrastructure (`Apache-2.0` code / `CC BY 4.0` schemas & benchmarks). Commercial platforms (*Meridiens.co*, *Atlas Corr*) remain strictly decoupled external consumers. |

---

## 3. Systems Architecture: Six-Stage Separated Pipeline

OTC enforces strict stage boundaries so that extraction uncertainty never silently mutates into legal certainty. Every mutating write requires an `Idempotency-Key` header (identical key + identical payload returns the original result; identical key + divergent payload yields `409 IDEMPOTENCY_KEY_REUSED`), and all material records are **append-only** (corrections create superseding versions; historical records are never overwritten).

```mermaid
flowchart TD
    D["1. Document Registry (Immutable bytes + SHA-256)"] --> X["2. Probabilistic Extraction (OCR/LLM + Source Locators, Confidence Only)"]
    X --> C["3. Claim Registry (Atomic Claims, Origin Method, Truth Unestablished)"]
    D --> E["4. Evidence Registry (Source Items + Absence States)"]
    C --> L["EvidenceLink Graph (SUPPORTS / CONTRADICTS / NEITHER / QUALIFIES / LIMITS + Sufficiency)"]
    E --> L
    R["5a. Legal Source & Rule Registry (Immutable RuleVersion + Citations)"] --> A["5b. Applicability Checker (Agreement, Corridor, HS Edition, Date)"]
    L --> EV["5c. Deterministic Evaluation Engine (Pinned Manifest Hash + Trace)"]
    A --> EV
    EV --> DEC["6a. Decision Engine (4-State Epistemic Output)"]
    DEC --> OVEP["6b. OVEP Exporter (Verifiable Audit Dossier + Checksums)"]
    DEC --> MET["6c. Metric Engine - OTVB (JG, Coverage, Selective Risk)"]
```

### Component Contract Surface

Defined formally in [INTERFACE_CONTRACTS.md](https://github.com/kadsam123/open-trade-commons/blob/main/contracts/INTERFACE_CONTRACTS.md) and [openapi.yaml](https://github.com/kadsam123/open-trade-commons/blob/main/openapi.yaml) (`/v1`, payload schema `otc-1.0`):

| Component | API Endpoint | Core Responsibility & Hard Boundary |
| :--- | :--- | :--- |
| **Document Registry** | `POST /v1/documents` | Persists original bytes + SHA-256 digest. Derived OCR/translation outputs remain strictly separate artifacts. |
| **Extraction** | `POST /v1/documents/{id}/extractions` | Emits passages, page/span locators, and extractor manifest. Distinguishes extraction failure, empty document, and inaccessible source. **Cannot assign legal sufficiency.** |
| **Claim Registry** | `POST /v1/claims` | Registers atomic claims (`claim.schema.json`). Extracted claims **must** carry a document locator; `extraction_confidence` is strictly non-legal. |
| **Evidence & EvidenceLink** | `POST /v1/evidence`, `POST /v1/evidence-links` | Separates source artifacts from claim-specific evidentiary relations (`evidence.schema.json`, `evidence-link.schema.json`). |
| **Rule Registry** | `POST /v1/rules/{id}/versions` | Publishes immutable `RuleVersion` records anchored to `legal_source_ids`, effective dates, publication status, and legal validation status (`rule-version.schema.json`). Draft/unconfirmed statuses cannot be silently promoted to `OFFICIAL_PUBLISHED`. |
| **Applicability Checker** | `POST /v1/applicability-checks` | Verifies agreement, territories (ISO 3166-1 alpha-2), direction, HS edition, transaction date, and exceptions (`applicability.schema.json`). Never infers applicability from text similarity alone. |
| **Evaluation Engine** | `POST /v1/evaluations` | Executes a pinned `RuleVersion` against a content-hashed `input_manifest_hash` only when applicability is `APPLICABLE`; otherwise records `BLOCKED` (`evaluation.schema.json`). |
| **Decision Engine** | `POST /v1/decisions` | Produces a 4-state epistemic decision enforcing strict decision guardrails (`decision.schema.json`). |
| **Metric Engine & OVEP** | `POST /v1/metric-runs`, `POST /v1/ovep-exports` | Computes OTVB metrics ($JG$, coverage, selective risk) and packages self-contained verifiable dossiers (manifests, hashes, redaction notices, limitations). |

---

## 4. Formal Data Model & Epistemic Invariants

### 4.1 Normalized `Evidence` vs. `EvidenceLink` Separation

A key modeling refinement introduced in the v1.0 Technical Contracts (co-architected with Abdelali Mahrouk; documented in [OTC_Technical_Contracts_v1.0.docx](https://github.com/kadsam123/open-trade-commons/blob/main/OTC_Technical_Contracts_v1.0.docx)) is the strict normalization of `Evidence` and `EvidenceLink`:

- **`Evidence`** represents an identifiable source item (document, registry observation, or explicit absence record).
- **`EvidenceLink`** reifies the directed relationship between **one `Evidence`** and **one `Claim`**, carrying:
  - `relation` $\in \{\texttt{SUPPORTS}, \texttt{CONTRADICTS}, \texttt{NEITHER}, \texttt{QUALIFIES}, \texttt{LIMITS}\}$
  - `sufficiency_status` $\in \{\texttt{NOT\_ASSESSED}, \texttt{SUFFICIENT}, \texttt{INSUFFICIENT}, \texttt{CONTRADICTORY}, \texttt{UNRESOLVED}, \texttt{NOT\_APPLICABLE}\}$
  - `rationale` (required non-empty justification whenever `sufficiency_status == "SUFFICIENT"`)
  - `assessor_type` $\in \{\texttt{HUMAN\_EXPERT}, \texttt{VALIDATED\_POLICY}, \texttt{RULE\_ENGINE}, \texttt{UNASSESSED}\}$

**Why this matters architecturally:** Storing an array of `claim_ids` directly inside `Evidence` breaks under real commercial dossiers where a single invoice or certificate simultaneously *supports* an exporter identity claim, *qualifies* a value-added breakdown, and *contradicts* a declared HS heading. Making sufficiency claim- and requirement-relative prevents evidentiary over-generalization.

### 4.2 Four-State Epistemic Decision Logic

OTC rejects binary compliance classification in favor of a four-state epistemic algebra enforced programmatically in [validation.py](https://github.com/kadsam123/open-trade-commons/blob/main/otc_contracts/validation.py#L33-L57):

| State | Formal Semantic Condition | Enforced Guardrail |
| :--- | :--- | :--- |
| **`CONFORME`** | Applicable rule satisfied on all determinative conditions | `applicability.result == APPLICABLE` $\land$ `evaluation.execution_status == COMPLETED` $\land$ `unresolved_conditions == []` $\land$ `blocking_reasons == []` $\land$ $\forall l \in \text{determinative links},\; l.\text{sufficiency\_status} = \texttt{SUFFICIENT}$ |
| **`NON_CONFORME`** | At least one determinative legal condition **proven false** | `applicability.result == APPLICABLE` $\land$ `evaluation.execution_status == COMPLETED` $\land$ `failed_conditions != []` $\land$ `failure_based_only_on_missing_evidence == False` |
| **`INDETERMINE`** | Rule applicable, but material evidence is insufficient or contradictory | `applicability.result == APPLICABLE` $\land$ (`unresolved_conditions != []` $\lor$ `blocking_reasons != []`) |
| **`NON_EVALUE`** | Coverage, applicability, classification scope, or rule representation unresolved | `applicability.result` $\in \{\texttt{NOT\_EVALUABLE}, \texttt{UNCONFIRMED}, \texttt{LEGAL\_CONFLICT}, \texttt{NOT\_APPLICABLE}\}$ |

### 4.3 Explicit Absence Ontology

Absence of evidence is never collapsed into evidence of absence. Claims and evidence differentiate four mutually exclusive absence states:

- `NOT_SEARCHED` — verification has not been attempted *(invariant #9: never serialized as `NOT_FOUND_AFTER_SEARCH`)*.
- `INACCESSIBLE` — source exists or is referenced, but cannot be retrieved/read.
- `NOT_PROVIDED` — required commercial/customs artifact was not supplied in the dossier.
- `NOT_FOUND_AFTER_SEARCH` — admissible only when search scope, date, method, and negative outcome are recorded.

### 4.4 Core Contract Invariants

The cross-object validator and interface specification enforce 10 system-wide invariants:

1. Every `DOCUMENT_EXTRACTION` claim must reference a registered source document and locator (non-document origins must be declared explicitly).
2. Every `EvidenceLink` must reference existing `Claim` and `Evidence` objects in compatible scope.
3. Every `RuleVersion` must reference $\ge 1$ `LegalSource` and a valid effective period (`effective_to >= effective_from` or `null`).
4. Every `ApplicabilityResult` must bind an exact `RuleVersion` and `transaction_date`.
5. Every `Evaluation` must bind an exact `RuleVersion`, `ApplicabilityResult`, and `input_manifest_hash`.
6. Every `Decision` must bind exactly one `Evaluation`.
7. `CONFORME` forbids unresolved determinative conditions, blocking reasons, or insufficient determinative links.
8. `NON_CONFORME` requires a proven determinative breach; missing evidence alone is rejected with `DECISION_GUARDRAIL_FAILED`.
9. `NOT_SEARCHED` is never silently converted into `NOT_FOUND_AFTER_SEARCH`.
10. All historical records are immutable (append-only).

---

## 5. Scientific Evaluation Framework: OTVB & Justification Gap ($JG$)

To enable rigorous, reproducible academic evaluation of hybrid AI-regulatory systems, OTC introduces the **Open Trade Verification Benchmark (OTVB)** centered on the **Justification Gap ($JG$)** metric ([validation.py](https://github.com/kadsam123/open-trade-commons/blob/main/otc_contracts/validation.py#L59-L68)):

$$JG(S, T) = \begin{cases} \dfrac{|U(S, T)|}{|A(S, T)|} & \text{if } |A(S, T)| > 0 \\[8pt] \texttt{NOT\_COMPUTABLE} & \text{if } |A(S, T)| = 0 \end{cases}$$

Where:
- $A(S, T)$ is the set of **determinative (`decision_relevance == "DETERMINANT"`) atomic claims actually emitted by system $S$** on task $T$ (`system_asserted == True`) that are evaluable against the reference annotation (`reference_evaluable == True`).
- $U(S, T) \subseteq A(S, T)$ is the subset of claims in $A(S, T)$ lacking sufficient justification (`justification_sufficient is not True`).

### Methodological Safeguards Against Metric Gaming

1. **Zero-Denominator Guardrail:** Returning `0.0` when $|A(S, T)| = 0$ would allow a degenerate system that outputs no claims to score a "perfect" $JG = 0$. OTC mandates `status: "NOT_COMPUTABLE"` with `value: null`.
2. **Orthogonal Coverage & Selective Risk Reporting:** Gold reference claims omitted by $S$ (`system_asserted == False`) intentionally do **not** enter the $JG$ denominator; instead, OTVB requires reporting **coverage / recall** and **selective risk** alongside $JG$, preventing trivial abstention strategies from gaming reliability scores.
3. **Empirical Lineage in LLM Epistemic Research:** The metric and audit methodology build directly on prior experimental instrumentation in:
   - **`dual-reality-engine`** (*Candidate Epistemic Dissociation / Cross-Frame Influence in Frontier LLMs*, Abdelali et al., Sept 2026): a pre-registered, SHA-256-hashed 351-cell factorial evaluation (3 frontier models × 3 domains × 13 conditions × 3 formulations, seed 42) with blind-judge canary validation (`100%` audit alignment on 8 ground-truth canaries) and immutable JSONL/CSV telemetry logs.
   - **`epistemic-engine`**: a zero-dependency 10-layer epistemic validation pipeline explicitly tracking source provenance chains, temporal validity, Consensus vs. Truth divergence, Dialectical Tension (DT), and Fringe Divergence derivatives ($\Delta\text{FD}, \Delta^2\text{FD}$).

---

## 6. Reference Implementation & Verification Status

The current [`open-trade-commons`](https://github.com/kadsam123/open-trade-commons) repository is **100% dependency-free** (pure Python 3.9+ standard library) so any researcher or reviewer can verify every invariant immediately without container or cloud lock-in.

### Delivered Artifacts

- **Schemas ([`schemas/`](https://github.com/kadsam123/open-trade-commons/tree/main/schemas)):** 9 JSON Schema Draft 2020-12 contracts (`common`, `claim`, `evidence`, `evidence-link`, `rule-version`, `applicability`, `evaluation`, `decision`, `error`), all strictly `additionalProperties: false` with standardized regex-validated identifiers (`^[A-Z]{3,8}-[A-Za-z0-9._:-]+$`) and `sha256:` content hashes.
- **API & Provenance:** [openapi.yaml](https://github.com/kadsam123/open-trade-commons/blob/main/openapi.yaml), [INTERFACE_CONTRACTS.md](https://github.com/kadsam123/open-trade-commons/blob/main/contracts/INTERFACE_CONTRACTS.md), [SHA256SUMS.txt](https://github.com/kadsam123/open-trade-commons/blob/main/SHA256SUMS.txt) (16/16 preserved v1.0 artifacts SHA-256 verified), and [TEST_RESULTS.txt](https://github.com/kadsam123/open-trade-commons/blob/main/TEST_RESULTS.txt).
- **Cross-Object Validator:** [validation.py](https://github.com/kadsam123/open-trade-commons/blob/main/otc_contracts/validation.py) + 7 invariant tests in [test_validation.py](https://github.com/kadsam123/open-trade-commons/blob/main/tests/test_validation.py).
- **Minimal Pilot Adapter:** [adapters.py](https://github.com/kadsam123/open-trade-commons/blob/main/otc_contracts/adapters.py) + 4 end-to-end schema & guardrail tests in [test_adapters.py](https://github.com/kadsam123/open-trade-commons/blob/main/tests/test_adapters.py).

### Concrete Walkthrough: Algeria → Senegal (`DZ → SN`) Agro-Food Demo

Running `python -m otc_contracts.adapters` executes an illustrative non-normative fixture (`CASE-DZSN-AGRO-2026-001`, processed Deglet Nour date paste, HS `2007.99`, `legal_validation_status: "NOT_VALIDATED"`):

1. Ingests two real-schema `dzair_teranga_app` records:
   - `doc-phyto` (*Phytosanitary Certificate*, Ministry of Agriculture DZ, `filename: "doc-phyto_phytosanitary.pdf"`) $\rightarrow$ `evidence_status: "OBSERVED"` $\rightarrow$ `EvidenceLink` (`SUPPORTS`, `SUFFICIENT`).
   - `doc-coo` (*AfCFTA Certificate of Origin*, Ministry of Trade DZ, `filename: null`) $\rightarrow$ `evidence_status: "NOT_PROVIDED"` $\rightarrow$ `EvidenceLink` (`NEITHER`, `INSUFFICIENT`).
2. Adapts two `epistemic-engine`-shaped extracted claims (high extraction confidence `0.94` and `0.87`, both anchored to source locators).
3. Validates the complete graph (`validate_case_graph`) and decision guardrails (`validate_decision`), producing:
   - `decision_state`: **`INDETERMINE`** *(test suite explicitly verifies that attempting to force `NON_CONFORME` on the missing certificate raises `ContractError: DECISION_GUARDRAIL_FAILED`)*.
   - `justification_gap`: **`{"status": "COMPUTED", "value": 0.5, "numerator": 1, "denominator": 2}`** — exposing that despite `0.87` extraction confidence on the origin claim, 50% of determinative assertions lack sufficient documentary justification.

**Local Test Verification (`python -m unittest discover -s tests -v`):** `11/11` tests passing in `0.011s` (`7` core v1.0 contract invariant tests + `4` adapter/schema-conformance tests).

---

## 7. Year-1 Pilot Scope & Upstream Proof-of-Concept Lineage

### Strict Year-1 Boundary

- **Regime:** AfCFTA (ZLECAf) — Annex 2 Preferential Rules of Origin.
- **Sector:** Processed agro-food products.
- **Corridor:** Algeria → Senegal (`DZ → SN`).
- **Explicit Exclusions:** Non-pilot trade agreements (e.g., EU–Canada CETA/AECG) and unrelated corridors are strictly excluded to prevent legal-context contamination.

### Upstream Research & Engineering Lineage

| Upstream Repository | Reusable Architectural Primitive Mapped into OTC |
| :--- | :--- |
| `epistemic-engine` | Claim provenance chains, temporal anomaly checks, consensus-vs-truth separation $\rightarrow$ **Claim Registry & `EvidenceLink`**. |
| `dual-reality-engine` | Pre-registered factorial LLM epistemic benchmarks, blind-judge canary validation, immutable telemetry $\rightarrow$ **OTVB & $JG$ Metric Engine**. |
| `ifc-compliance` | Deterministic regulatory rule evaluation patterns (originally BIM/IFC) $\rightarrow$ **Rule Registry & Evaluation Engine**. |
| `knowledge-graph-v01` | Formal ontology & dependency graph traversal $\rightarrow$ **Rule Dependency & Impact Analysis**. |
| `meridian-tariff-shield` | HS nomenclature & tariff schedule structures $\rightarrow$ **Applicability Checker**. |
| `dzair_teranga_app` | Field-collected `DZ → SN` agro-food trade document workflows $\rightarrow$ **Document Registry & Pilot Fixtures**. |

### Dual Licensing & Governance

- **Executable Code** (`otc_contracts/`, `tests/`): **Apache-2.0** ([LICENSE](https://github.com/kadsam123/open-trade-commons/blob/main/LICENSE)).
- **Schemas, Interface Contracts, OpenAPI & Benchmarks** (`schemas/`, `contracts/`, `openapi.yaml`): **CC BY 4.0** ([DATA_LICENSE.md](https://github.com/kadsam123/open-trade-commons/blob/main/DATA_LICENSE.md)).
- **Data Protection:** Confidential commercial trade documents are never published without lawful basis and explicit consent; OVEP exports explicitly document redactions and missing dependencies.

---

## 8. Open Research & Systems-Engineering Questions for Fouaz

We would particularly welcome your critique and academic perspective on five open design fronts ahead of the Year-1 integration phase:

1. **Formal Rule Representation (`RuleVersion.formal_expression`):**
   What declarative formalism best balances auditability by customs legal experts with deterministic execution and formal verification—e.g., a restricted Datalog/Horn-clause AST, a Catala-inspired literate-law intermediate representation, or typed JSON-AST predicates with explicit unit/threshold semantics (for Regional Value Content / Change in Tariff Classification rules)?
2. **Defeasible Reasoning & Conflict Aggregation over `EvidenceLink` Graphs:**
   When a single `Claim` receives mixed `EvidenceLink` relations (`SUPPORTS`, `CONTRADICTS`, `QUALIFIES`, `LIMITS`), should the Decision Engine formalize aggregation via **four-valued Belnap–Dunn logic** or **structured argumentation (e.g., ASPIC+ / Dung frameworks)** to preserve deterministic escalation to `INDETERMINE` while remaining transparent to non-logician auditors?
3. **Selective Disclosure in OVEP Export Dossiers:**
   How should OVEP bundles balance **independent third-party reproducibility** with **commercial confidentiality** (e.g., supplier pricing on commercial invoices)? Would a canonical-JSON Merkle tree with hashed/redacted leaf commitments suffice for auditability, or do customs contestation workflows require signed zero-knowledge/verifiable-credential attestations?
4. **OTVB Statistical Coupling ($JG$ vs. Coverage / Selective Risk):**
   Since $JG$ conditions on system-emitted claims $A(S, T)$, what composite evaluation protocol (e.g., Risk–Coverage curves, Area Under Risk–Coverage Curve [AURC], or stratified confidence intervals across absence regimes `NOT_PROVIDED` vs. `CONTRADICTORY`) would best meet peer-review standards in trustworthy AI / legal informatics venues?
5. **Temporal & Multi-Edition Nomenclature Versioning:**
   AfCFTA rules of origin reference specific Harmonized System editions (e.g., HS 2017 vs. HS 2022) and phased tariff/rule gazetting. What event-sourcing / bi-temporal schema pattern (`valid_time` vs. `transaction_time`) would you recommend so retroactive legal corrections trigger deterministic impact analysis without violating append-only history?

---

*Reproduce locally in <1 second (zero external dependencies):*

```bash
git clone https://github.com/kadsam123/open-trade-commons.git
cd open-trade-commons
python -m unittest discover -s tests -v
python -m otc_contracts.adapters
```
