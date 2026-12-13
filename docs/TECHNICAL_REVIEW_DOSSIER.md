# Open Trade Commons — Technical & Academic Review Dossier

**Prepared for:** Fouaz, Expert Systems Engineer  
**Subject:** Architectural, Epistemological & Systems-Engineering Review of *Open Trade Commons* (`v1.1.0` / `v1.1.1` Consolidated Contracts & Pilot Architecture)  
**Date:** December 6, 2026 *(Updated from `v1.0.0` following internal co-architect audit)*  
**Repository:** [`open-trade-commons`](https://github.com/kadsam123/open-trade-commons)  
**Immutable Release Tags:** `v1.0.0` (`80c0f40`, historical baseline) → `v1.1.0` (`7e5901f`, consolidated release) → `v1.1.1` (`f1f6f08`, documentation, inventory & provenance polish)  
**Integrated Research Prototype Brief:** [`RESEARCH_PROTOTYPE_MILESTONES.md`](https://github.com/kadsam123/open-trade-commons/blob/main/docs/RESEARCH_PROTOTYPE_MILESTONES.md) (`OTC-H-1.0.3`, synthetic 216-task OTVB ablation & 864-recomputation replay)  
**Status:** Consolidated Technical Contracts Kit + Verified Honest Pilot Adapter *(Pre-Production / Zero Legally Validated AfCFTA Rules)*

---

> [!NOTE]
> **Transparent `v1.0.0 → v1.1.0` Audit Errata & Remediation Summary**
> An internal cross-audit between co-architects of the initial `v1.0.0` snapshot (`80c0f40`) identified concrete gaps between our written specification and executable code—specifically: schema/validator field drift (`is_determinative`, `failure_based_only_on_missing_evidence`), missing `$id` on `common.schema.json`, overly permissive `CONFORME` / `NON_CONFORME` checks in `validation.py`, sensitivity of `compute_jg` to duplicate `claim_id` rows, stale `.pyc` entries in `SHA256SUMS.txt`, and shortcut approximations in the initial demo adapter (metadata hashing, borrowed provenance for a missing certificate, presence-equals-sufficiency, hardcoded applicability, and self-graded $JG$).
>
> **All six remediation items were implemented and regression-tested in `v1.1.0` (`7e5901f`) and documented with full lineage provenance in `v1.1.1` (`29/29` tests passing, including strict Draft 2020-12 validation).** Invariants belonging to the target HTTP/storage layer (append-only database persistence, `Idempotency-Key` enforcement, and 6 additional schemas deferred to `v1.2.0`) are explicitly separated below from invariants already enforced programmatically in `otc_contracts/validation.py`.

---

## 1. Executive Brief

**Open Trade Commons (OTC)** is an open, self-hostable public infrastructure for **evidence-based, independently verifiable regulatory decisions in international trade**. Its founding engineering maxim is:

> *"Don't trust the AI. Verify the reasoning."*

Rather than deploying Large Language Models (LLMs) directly as opaque compliance oracles—and rather than promising an unattainable *"zero hallucination"* guarantee—OTC separates **probabilistic document extraction** from **deterministic legal rule evaluation**, connected by an append-only, content-addressed graph of typed claims, documentary evidence, qualified evidence links, versioned legal rules, and four-state epistemic decisions.

> [!IMPORTANT]
> **Epistemic Discipline & Current Scope Honesty**
> OTC explicitly distinguishes three orthogonal properties frequently conflated in AI-for-law systems:
> 1. **Schema validity** (structural conformance to JSON Schema Draft 2020-12),
> 2. **Software determinism** (bit-reproducible evaluation given pinned inputs, rule versions, and engine version), and
> 3. **Legal validity** (normative correctness validated by competent customs/legal reviewers).
>
> The `v1.1.0` / `v1.1.1` release delivers the **consolidated technical contracts, hardened zero-dependency Python 3.9+ cross-object validator, and honest two-path demonstration adapter**. It is **pre-production**, and **zero AfCFTA product-specific rules are claimed legally validated yet**.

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

OTC enforces strict stage boundaries so that extraction uncertainty never silently mutates into legal certainty. In the target service architecture, every mutating write requires an `Idempotency-Key` header (identical key + identical payload returns the original result; identical key + divergent payload yields `409 IDEMPOTENCY_KEY_REUSED`), and all material records are **append-only** (corrections create superseding versions; historical records are never overwritten).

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

| Component | API Endpoint | Core Responsibility & Status (`v1.1.0+`) |
| :--- | :--- | :--- |
| **Document Registry** | `POST /v1/documents` | Persists original bytes + raw-byte SHA-256 digest. *(Contract specified; dedicated JSON schema deferred to `v1.2.0`.)* |
| **Extraction** | `POST /v1/documents/{id}/extractions` | Emits passages, page/span locators, and extractor manifest. Cannot assign legal sufficiency. *(Dedicated schema deferred to `v1.2.0`.)* |
| **Claim Registry** | `POST /v1/claims` | Registers atomic claims (`claim.schema.json`). Extracted claims **must** carry a document locator; `extraction_confidence` is non-legal. *(Schema + validator active.)* |
| **Evidence & EvidenceLink** | `POST /v1/evidence`, `POST /v1/evidence-links` | Separates source artifacts from claim-specific evidentiary relations (`evidence.schema.json`, `evidence-link.schema.json` with `is_determinative`). *(Schemas + validator active.)* |
| **Rule Registry** | `POST /v1/rules/{id}/versions` | Publishes immutable `RuleVersion` records anchored to `legal_source_ids`, effective dates, `publication_status`, and `legal_validation_status` including `SIMULATION_FIXTURE` (`rule-version.schema.json`). *(Schema + validator active; `LegalSource` schema deferred to `v1.2.0`.)* |
| **Applicability Checker** | `POST /v1/applicability-checks` | Verifies agreement, territories (ISO 3166-1 alpha-2), direction, HS edition, transaction date, publication/validation status (`applicability.schema.json`). *(Schema + adapter checker active; `Classification` schema deferred to `v1.2.0`.)* |
| **Evaluation Engine** | `POST /v1/evaluations` | Executes a pinned `RuleVersion` against a content-hashed `input_manifest_hash` only when applicability is `APPLICABLE`; otherwise records `BLOCKED` (`evaluation.schema.json`). *(Schema + validator active.)* |
| **Decision Engine** | `POST /v1/decisions` | Produces a 4-state epistemic decision enforcing hardened decision guardrails (`decision.schema.json`). *(Schema + validator active.)* |
| **Metric Engine & OVEP** | `POST /v1/metric-runs`, `POST /v1/ovep-exports` | Computes OTVB metrics ($JG$ with deduplication, coverage, selective risk) and verifiable dossiers. *(`compute_jg` active; `MetricRun` & `OVEP` schemas deferred to `v1.2.0`.)* |

---

## 4. Formal Data Model & Epistemic Invariants

### 4.1 Normalized `Evidence` vs. `EvidenceLink` Separation

A key modeling refinement introduced in the Technical Contracts (co-architected with Abdelali Mahrouk; documented in [OTC_Technical_Contracts_v1.0.docx](https://github.com/kadsam123/open-trade-commons/blob/main/OTC_Technical_Contracts_v1.0.docx)) is the strict normalization of `Evidence` and `EvidenceLink`:

- **`Evidence`** represents an identifiable source item (document, registry observation, or explicit absence record).
- **`EvidenceLink`** reifies the directed relationship between **one `Evidence`** and **one `Claim`**, carrying:
  - `relation` $\in \{\texttt{SUPPORTS}, \texttt{CONTRADICTS}, \texttt{NEITHER}, \texttt{QUALIFIES}, \texttt{LIMITS}\}$
  - `sufficiency_status` $\in \{\texttt{NOT\_ASSESSED}, \texttt{SUFFICIENT}, \texttt{INSUFFICIENT}, \texttt{CONTRADICTORY}, \texttt{UNRESOLVED}, \texttt{NOT\_APPLICABLE}\}$
  - `is_determinative` (`boolean`, aligned in `v1.1.0` between `evidence-link.schema.json` and `validation.py`)
  - `rationale` (required non-empty justification whenever `sufficiency_status == "SUFFICIENT"`)
  - `assessor_type` $\in \{\texttt{HUMAN\_EXPERT}, \texttt{VALIDATED\_POLICY}, \texttt{RULE\_ENGINE}, \texttt{UNASSESSED}\}$

**Why this matters architecturally:** Storing an array of `claim_ids` directly inside `Evidence` breaks under real commercial dossiers where a single invoice or certificate simultaneously *supports* an exporter identity claim, *qualifies* a value-added breakdown, and *contradicts* a declared HS heading. Making sufficiency claim- and requirement-relative prevents evidentiary over-generalization.

### 4.2 Four-State Epistemic Decision Logic

OTC rejects binary compliance classification in favor of a four-state epistemic algebra enforced programmatically in [validation.py](https://github.com/kadsam123/open-trade-commons/blob/main/otc_contracts/validation.py#L57-L166):

| State | Formal Semantic Condition | Programmatically Enforced Guardrail (`v1.1.0+`) |
| :--- | :--- | :--- |
| **`CONFORME`** | Applicable rule satisfied on all determinative conditions | `applicability.result == APPLICABLE` $\land$ `evaluation.execution_status == COMPLETED` $\land$ `failed/unresolved/blocking == []` $\land$ zero `CONTRADICTS`/`CONTRADICTORY` links $\land$ $\ge 1$ determinative link $\land$ $\forall l \in \text{determinative links},\; l.\text{relation} = \texttt{SUPPORTS} \land l.\text{sufficiency\_status} = \texttt{SUFFICIENT}$ |
| **`NON_CONFORME`** | At least one determinative legal condition **proven false** | `applicability.result == APPLICABLE` $\land$ `evaluation.execution_status == COMPLETED` $\land$ `failed_conditions != []` $\land$ `failure_based_only_on_missing_evidence == False` $\land$ $\exists l \in \text{determinative links},\; l.\text{relation} = \texttt{CONTRADICTS} \land l.\text{sufficiency\_status} = \texttt{SUFFICIENT}$ |
| **`INDETERMINE`** | Rule applicable, but material evidence is insufficient or contradictory | `applicability.result == APPLICABLE` $\land$ (`unresolved_conditions != []` $\lor$ `blocking_reasons != []`) |
| **`NON_EVALUE`** | Coverage, applicability, classification scope, or rule representation unresolved | `applicability.result` $\in \{\texttt{NOT\_EVALUABLE}, \texttt{UNCONFIRMED}, \texttt{LEGAL\_CONFLICT}, \texttt{NOT\_APPLICABLE}\}$ |

### 4.3 Explicit Absence Ontology

Absence of evidence is never collapsed into evidence of absence. Claims and evidence differentiate four mutually exclusive absence states:

- `NOT_SEARCHED` — verification has not been attempted *(never serialized as `NOT_FOUND_AFTER_SEARCH`)*.
- `INACCESSIBLE` — source exists or is referenced, but cannot be retrieved/read.
- `NOT_PROVIDED` — required commercial/customs artifact was not supplied in the dossier.
- `NOT_FOUND_AFTER_SEARCH` — admissible only when search scope, date, method, and negative outcome are recorded.

### 4.4 Contract Invariant Enforcement Matrix (`v1.1.0+` Honesty Audit)

| # | Contract Invariant | Enforcement Status |
| :---: | :--- | :--- |
| 1 | Every `DOCUMENT_EXTRACTION` claim has a registered document locator | **Programmatically enforced** (`validate_case_graph`) |
| 2 | Every `EvidenceLink` references existing `Claim` and `Evidence`; `SUFFICIENT` requires rationale + authorized assessor | **Programmatically enforced** (`validate_case_graph`) |
| 3 | Every `RuleVersion` references $\ge 1$ `LegalSource` and valid effective period (`effective_to >= effective_from`) | **Programmatically enforced** (`validate_case_graph`) |
| 4 | Every `ApplicabilityResult` binds exact `RuleVersion` and `transaction_date` | **Schema-validated** (`applicability.schema.json` + adapter checker) |
| 5 | Every `Evaluation` binds exact `RuleVersion`, `ApplicabilityResult`, and `input_manifest_hash` | **Schema-validated** (`evaluation.schema.json`) |
| 6 | Every `Decision` references one `Evaluation` | **Programmatically enforced** (`validate_decision`) |
| 7 | `CONFORME` requires $\ge 1$ determinative `SUPPORTS` + `SUFFICIENT` link, zero contradictions, zero unresolved/blocking conditions | **Programmatically enforced** (`validate_decision`, hardened in `v1.1.0`) |
| 8 | `NON_CONFORME` requires proven determinative `CONTRADICTS` + `SUFFICIENT` breach; missing evidence alone rejected | **Programmatically enforced** (`validate_decision`, hardened in `v1.1.0`) |
| 9 | `NOT_SEARCHED` is never serialized as `NOT_FOUND_AFTER_SEARCH` | **Specification-level** (target extraction/search-log service in Phase C/D) |
| 10 | Historical records are append-only and idempotent (`Idempotency-Key`) | **Specification-level** (target persistence/API service in Phase C/D) |

---

## 5. Scientific Evaluation Framework: OTVB & Justification Gap ($JG$)

To enable rigorous, reproducible academic evaluation of hybrid AI-regulatory systems, OTC introduces the **Open Trade Verification Benchmark (OTVB)** centered on the **Justification Gap ($JG$)** metric ([validation.py](https://github.com/kadsam123/open-trade-commons/blob/main/otc_contracts/validation.py#L169-L205)):

$$JG(S, T) = \begin{cases} \dfrac{|U(S, T)|}{|A(S, T)|} & \text{if } |A(S, T)| > 0 \\[8pt] \texttt{NOT\_COMPUTABLE} & \text{if } |A(S, T)| = 0 \end{cases}$$

Where:
- $A(S, T)$ is the **deduplicated** set of determinative (`decision_relevance == "DETERMINANT"`) atomic claims actually emitted by system $S$ on task $T$ (`system_asserted == True`) that are evaluable against an independent reference annotation (`reference_evaluable == True`).
- $U(S, T) \subseteq A(S, T)$ is the subset of claims in $A(S, T)$ lacking sufficient justification (`justification_sufficient is not True`).

### Methodological Safeguards Against Metric Gaming

1. **Zero-Denominator Guardrail:** Returning `0.0` when $|A(S, T)| = 0$ would allow a degenerate system emitting zero claims to score $JG = 0$. OTC mandates `status: "NOT_COMPUTABLE"` with `value: null`.
2. **Claim Deduplication (`v1.1.0+`):** Duplicate emissions carrying the same non-empty `claim_id` are deduplicated with **conservative fail-closed aggregation**: if any duplicate emission lacks sufficient justification, that `claim_id` counts as unjustified. Anonymous fixture rows (`claim_id: None`) remain distinct for backward compatibility.
3. **Orthogonal Coverage & Selective Risk Reporting:** Gold reference claims omitted by $S$ (`system_asserted == False`) do **not** enter the $JG$ denominator; instead, OTVB requires reporting **coverage / recall**, **selective risk**, and **abstention precision/recall** alongside $JG$.
4. **Empirical Lineage in LLM Epistemic Research:** Builds directly on prior instrumentation in **`dual-reality-engine`** (*Candidate Epistemic Dissociation / Cross-Frame Influence in Frontier LLMs*, 351-cell pre-registered factorial evaluation across Gemini, Claude 4.5 Sonnet, and DeepSeek-Chat with blind-judge canary validation) and **`epistemic-engine`** (zero-dependency 10-layer provenance/tension/fringe-divergence validator).

---

## 6. Reference Implementation & Verification Status (`v1.1.0` / `v1.1.1`)

The [`open-trade-commons`](https://github.com/kadsam123/open-trade-commons) core package (`otc_contracts/`) is **100% dependency-free** (pure Python 3.9+ standard library). When `jsonschema` (`>=4.20`) is available in the test environment, the test suite additionally runs strict Draft 2020-12 schema validation across all 9 schemas.

### Delivered Artifacts

- **Schemas ([`schemas/`](https://github.com/kadsam123/open-trade-commons/tree/main/schemas)):** 9 JSON Schema Draft 2020-12 contracts (`common` with explicit `$id`, `claim`, `evidence`, `evidence-link`, `rule-version` with `SIMULATION_FIXTURE`, `applicability`, `evaluation`, `decision`, `error`), all strictly `additionalProperties: false` and `schema_version: "otc-1.0"`.
- **API & Integrity:** [openapi.yaml](https://github.com/kadsam123/open-trade-commons/blob/main/openapi.yaml), [INTERFACE_CONTRACTS.md](https://github.com/kadsam123/open-trade-commons/blob/main/contracts/INTERFACE_CONTRACTS.md), cross-platform LF-normalized [SHA256SUMS.txt](https://github.com/kadsam123/open-trade-commons/blob/main/SHA256SUMS.txt) (`26/26` verified at `v1.1.0`; `28/28` verified at `v1.1.1`; `29/29` verified on `main` via `sha256sum -c`), refreshed [TEST_RESULTS.txt](https://github.com/kadsam123/open-trade-commons/blob/main/TEST_RESULTS.txt), and archived verbatim `v1.0` provenance in [OTC_Technical_Contracts_v1_0.SHA256SUMS.txt](https://github.com/kadsam123/open-trade-commons/blob/main/provenance/OTC_Technical_Contracts_v1_0.SHA256SUMS.txt) and [OTC_Technical_Contracts_v1_0.TEST_RESULTS.txt](https://github.com/kadsam123/open-trade-commons/blob/main/provenance/OTC_Technical_Contracts_v1_0.TEST_RESULTS.txt).
- **Integrated Prototype Verification Brief:** [RESEARCH_PROTOTYPE_MILESTONES.md](https://github.com/kadsam123/open-trade-commons/blob/main/docs/RESEARCH_PROTOTYPE_MILESTONES.md) (summarizing the co-architected `OTC-H-1.0.3` synthetic demonstrator, `226`-schema OpenAPI surface, `83` HTTP operations, `864` recomputations / `1,728` observations, and 4-profile OTVB ablation table under explicit pre-production boundaries).
- **Cross-Object Validator & Tests:** [validation.py](https://github.com/kadsam123/open-trade-commons/blob/main/otc_contracts/validation.py), [test_validation.py](https://github.com/kadsam123/open-trade-commons/blob/main/tests/test_validation.py) (`7` original v1.0 invariant tests), and [test_v1_1_guardrails.py](https://github.com/kadsam123/open-trade-commons/blob/main/tests/test_v1_1_guardrails.py) (`9` v1.1 guardrail/JG regression tests + `3` strict Draft 2020-12 `jsonschema` tests).
- **Honest Pilot Adapter & Tests:** [adapters.py](https://github.com/kadsam123/open-trade-commons/blob/main/otc_contracts/adapters.py) + `10` adapter honesty tests in [test_adapters.py](https://github.com/kadsam123/open-trade-commons/blob/main/tests/test_adapters.py).

### Concrete Walkthrough: Two-Path Algeria → Senegal (`DZ → SN`) Demo

Running `python -m otc_contracts.adapters` executes **two distinct, machine-separated paths**:

1. **Unvalidated Rule Guardrail (`NOT_VALIDATED`):** Runs a draft AfCFTA rule (`RULE-DRAFT-DZSN-AGRO-001`) with `legal_validation_status: "NOT_VALIDATED"` $\rightarrow$ Applicability Checker refuses `APPLICABLE` and returns `UNCONFIRMED` $\rightarrow$ `evaluation.execution_status: "BLOCKED"` $\rightarrow$ **`decision.state: "NON_EVALUE"`**.
2. **Explicit Synthetic Simulation Fixture (`SIMULATION_FIXTURE`, `simulation_mode: true`):**
   - Computes `sha256:` strictly over deterministic raw fixture document bytes (`doc-phyto`, `doc-exporter-decl`), never metadata.
   - Anchors Claim 2 (`CLM-DZSN-ORIGIN-002`) honestly to `DOC-DOC-EXPORTER-DECL` (never borrowing `DOC-DOC-PHYTO`), while `doc-coo` (*AfCFTA Certificate of Origin*) is explicitly `NOT_PROVIDED`.
   - Separates file presence from sufficiency via explicit `policy_assessments` (absent policy assessment leaves a present document `NOT_ASSESSED`).
   - Enforces **`decision.state: "INDETERMINE"`** (never `NON_CONFORME`).
   - Scores system-emitted claims against `INDEPENDENT_DZ_SN_REFERENCE` (no self-grading) $\rightarrow$ **`JG = 0.5`** (`1/2`).

**Verified Test Suite (`python -m unittest discover -s tests -v`):** **`29/29` tests passing** (`7` original v1.0 tests + `10` adapter honesty tests + `9` v1.1 guardrail/JG regression tests + `3` strict Draft 2020-12 `jsonschema` tests).

---

## 7. Year-1 Pilot Scope, Unified Roadmap & Component Inventory

### Strict Year-1 Boundary
- **Regime:** AfCFTA (ZLECAf) — Annex 2 Preferential Rules of Origin.
- **Sector:** Processed agro-food products (`DZ → SN` corridor).
- **Exclusions:** EU–Canada CETA/AECG and non-pilot corridors are strictly excluded.

### Unified Year-1 Roadmap (Q1–Q4 Integrating Phases A–H)

| Quarter | Phases | Milestone Scope |
| :--- | :--- | :--- |
| **Q1** | **A** (Contracts) + **B** (Upstream Audit) | Consolidated `v1.1.0` / `v1.1.1` contracts (complete), `v1.2.0` addition of the 6 deferred domain schemas (`Document`, `Extraction`, `LegalSource`, `Classification`, `MetricRun`, `OVEP`) + OpenAPI expansion, focused upstream interface mapping. |
| **Q2** | **C** (OTVB Engine) + **D** (Integrated Prototype) | Full OTVB metric engine ($JG$ categories, coverage, selective risk), Belnap–Dunn evidentiary layer, typed declarative JSON rule AST, append-only idempotent prototype service. |
| **Q3** | **E** (AfCFTA Legal Registry) + **F** (Reference Corpus) | Official AfCFTA Annex 2 legal text ingestion, competent legal review for pilot rules, independent OTVB gold reference corpus. |
| **Q4** | **G** (Comparative Benchmark) + **H** (Public Demonstrator) | Reproducible comparative evaluation & replication, OVEP export packages, public demonstrator and academic publication. |

### Component & Upstream Lineage Inventory

Full inventory and commercial independence boundaries are maintained in [COMPONENT_INVENTORY.md](https://github.com/kadsam123/open-trade-commons/blob/main/docs/COMPONENT_INVENTORY.md):

| System / Upstream Prototype | Governance & License Tier | Reusable Primitive / Boundary |
| :--- | :--- | :--- |
| `open-trade-commons` (`otc_contracts/`, `tests/`) | **Public Commons (Apache-2.0)** | Zero-dependency Python 3.9+ validator, `$JG$` engine, honest `DZ → SN` adapter, `29` unit/schema tests. |
| `open-trade-commons` (`schemas/`, `contracts/`, `docs/`) | **Public Commons (CC BY 4.0)** | 9 Draft 2020-12 schemas, OpenAPI 3.1 draft, interface contracts, review dossier & provenance manifests. |
| `epistemic-engine`, `dual-reality-engine`, `ifc-compliance`, `knowledge-graph-v01` | **Open Research Prototypes** *(Phase B candidates)* | Claim provenance chains, pre-registered LLM epistemic benchmarks, deterministic rule-checking & ontology patterns *(zero runtime coupling)*. |
| `meridian-tariff-shield`, `dzair_teranga_app` | **Commercial / Product-Adjacent *(Strictly Decoupled)*** | Conceptual HS/tariff applicability requirements & `DZ → SN` document absence patterns only; **no private code, prompts, or user data included in OTC**. |
| *Meridiens.co*, *Atlas Corr* (`atlas_corr`, `atlascorr-ai`), `meridian_tradematch_superapp`, `circletrade-ai`, `Rawi Engine` | **Excluded Commercial Systems** | Permanently outside OTC; may only consume public `/v1` contracts as external unprivileged clients. |

### Dual Licensing & Governance

- **Executable Code** (`otc_contracts/`, `tests/`): **Apache-2.0** ([LICENSE](https://github.com/kadsam123/open-trade-commons/blob/main/LICENSE)).
- **Schemas, Interface Contracts, OpenAPI & Benchmarks** (`schemas/`, `contracts/`, `openapi.yaml`, `docs/`): **CC BY 4.0** ([DATA_LICENSE.md](https://github.com/kadsam123/open-trade-commons/blob/main/DATA_LICENSE.md)).

---

## 8. Open Research & Systems-Engineering Questions for Fouaz (with Working Design Baseline)

We have formulated an internal working hypothesis on five open design fronts (to be refined in Phases C–F) and welcome your adversarial critique:

1. **Formal Rule Representation (`RuleVersion.formal_expression`):**
   *Working baseline:* A typed, versioned declarative JSON AST (`AND`/`OR`/`NOT`, numeric thresholds, CTC checks, temporal conditions, cumulation, tolerances, legal citations) decoupled from the execution engine—holding off on heavy Datalog/Catala dependencies until real AfCFTA pilot rules demand them. *Where do you see expressiveness or decidability breaking first?*
2. **Defeasible Reasoning & Conflict Aggregation over `EvidenceLink` Graphs:**
   *Working baseline:* A four-valued **Belnap–Dunn** `(t, f)` propositional evidence layer `(1,0), (0,1), (1,1), (0,0)` strictly decoupled from the 4 OTC regulatory decision states (`CONFORME`, `NON_CONFORME`, `INDETERMINE`, `NON_EVALUE`). *Would structured argumentation (e.g., ASPIC+) buy anything essential beyond Belnap–Dunn + explicit exception evaluation?*
3. **Selective Disclosure in OVEP Export Dossiers:**
   *Working baseline:* Progressive cryptographic verification—raw-byte SHA-256 + canonical manifests + signed releases + explicit public/confidential/redacted tiers first, Merkle trees for partial document-set verification next, ZKPs only if concretely justified later.
4. **OTVB Statistical Coupling ($JG$ vs. Coverage / Selective Risk):**
   *Working baseline:* Keep metrics strictly unbundled ($JG$ with non-overlapping diagnostic categories `JG-D`, `JG-R`, `JG-V`, `JG-C`, paired with overall/evaluable coverage, selective risk, and abstention precision/recall) so abstention cannot artificially deflate $JG$.
5. **Temporal & Multi-Edition Nomenclature Versioning:**
   *Working baseline:* Bi-temporal model (`valid_time` vs. `transaction_time`) distinguishing five timestamps (publication date, effective period, registry ingestion date, legal validation date, commercial transaction date) with append-only impact analysis and dual replay (historical vs. updated legal knowledge).

---

*Reproduce locally in <1 second (zero external dependencies required for core):*

```bash
git clone https://github.com/kadsam123/open-trade-commons.git
cd open-trade-commons
python -m unittest discover -s tests -v
python -m otc_contracts.adapters
sha256sum -c SHA256SUMS.txt
```
