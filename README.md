# Open Trade Commons

**An Open, Evidence-Based and Independently Verifiable Infrastructure for Regulatory Decisions in International Trade**

> *"Don't trust the AI. Verify the reasoning."*

[![Release: v1.1.1](https://img.shields.io/badge/Release-v1.1.1-brightgreen.svg)](./SHA256SUMS.txt)
[![License: Apache-2.0](https://img.shields.io/badge/Code%20License-Apache--2.0-blue.svg)](./LICENSE)
[![Data License: CC BY 4.0](https://img.shields.io/badge/Data%20%26%20Schemas-CC%20BY%204.0-lightgrey.svg)](./DATA_LICENSE.md)
[![Schemas: JSON Schema 2020-12](https://img.shields.io/badge/Schemas-JSON%20Schema%202020--12-green.svg)](./schemas/)
[![API: OpenAPI 3.1](https://img.shields.io/badge/API-OpenAPI%203.1%20draft-orange.svg)](./openapi.yaml)

---

## 1. Core Thesis & Non-Negotiable Principles

Small and medium exporters across emerging trade corridors are frequently blocked not by a lack of market demand, but by the opacity, fragmentation, and verification cost of customs and preferential origin compliance. Yet wiring Large Language Models (LLMs) directly into regulatory determinations introduces legal hallucination risk, while locking compliance verification inside proprietary SaaS platforms prevents independent third-party audit.

**Open Trade Commons (OTC)** inverts that stack. It is an open, self-hostable public infrastructure designed so that **any independent party**—exporter, customs authority, auditor, researcher, or civil-society reviewer—can inspect, reproduce, and contest a regulatory compliance assessment. Commercial platforms (*Meridiens.co*, *Atlas Corr*, etc.) remain strictly decoupled external consumers.

### Foundational Guardrails

1. **Verifiability over Illusion:** OTC never promises *"zero hallucination"*. It guarantees **reproducible, traceable, evidence-conditioned regulatory evaluations** where every unsupported assertion is exposed rather than concealed.
2. **Three Distinct Properties:** Schema validity is **not** software determinism, and neither is **legal validity**. Model extraction confidence is **never** legal evidence sufficiency, and file presence alone is **never** evidentiary sufficiency.
3. **Append-Only Immutability (Target Architecture):** Material records (`Document`, `Claim`, `Evidence`, `EvidenceLink`, `RuleVersion`, `ApplicabilityResult`, `Evaluation`, `Decision`) are designed to be append-only and idempotent (`Idempotency-Key` writes). Corrections supersede prior versions; historical records are never overwritten.
4. **Honest Current Scope (`v1.1.0` / `v1.1.1`):** This repository ships the consolidated Technical Contracts reference kit, a zero-dependency Python 3.9+ cross-object validator, and an honest synthetic pilot adapter. **It is pre-production, and zero AfCFTA product-specific rules are claimed legally validated yet.**

### Release Tag History (Immutable)

- **`v1.0.0`** (`80c0f40`): Historical baseline (initial `OTC_Technical_Contracts_v1_0` integration + initial adapter + review dossier).
- **`v1.1.0`** (`7e5901f`): Consolidated surgical release (schema/validator alignment, hardened decision guardrails, `$JG$` deduplication, honest two-path adapter, `29/29` tests, `26/26` LF-normalized checksums).
- **`v1.1.1`** (`f1f6f08`): Documentation, link-integrity, and provenance polish adding [`docs/COMPONENT_INVENTORY.md`](./docs/COMPONENT_INVENTORY.md), archived `v1.0` test log, refreshed [`TEST_RESULTS.txt`](./TEST_RESULTS.txt), and `28/28` verified LF-normalized checksums.
- **`main` *(current evaluator surface)***: Preserves all `v1.1.1` zero-dependency contracts and `29/29` stdlib tests unchanged while adding verified `OTC-H-1.0.3` integrated research prototype milestones ([`docs/RESEARCH_PROTOTYPE_MILESTONES.md`](./docs/RESEARCH_PROTOTYPE_MILESTONES.md)) and `29/29` LF-normalized checksums.

---

## 2. Six-Stage Separated Pipeline Architecture

OTC strictly isolates probabilistic document extraction from deterministic legal evaluation so that extraction uncertainty never silently mutates into legal certainty:

```text
┌───────────────────┐     ┌─────────────────────────┐     ┌─────────────────────────┐
│  1. Document      │────▶│  2. Probabilistic       │────▶│  3. Unverified Claims   │
│  Registry         │     │  Extraction             │     │  (Claim Registry)       │
│  (immutable bytes │     │  (OCR/LLM + locators,   │     │  (provenance-bound,     │
│   + SHA-256 hash) │     │   confidence only)      │     │   truth unestablished)  │
└───────────────────┘     └─────────────────────────┘     └───────────┬─────────────┘
                                                                      │
┌───────────────────┐     ┌─────────────────────────┐     ┌───────────▼─────────────┐
│  6. Decision &    │◀────│  5. Versioned Rule      │◀────│  4. Documented Evidence │
│  OVEP Dossier     │     │  Engine & Applicability │     │  & EvidenceLink         │
│  (4-state output, │     │  (deterministic trace,  │     │  (SUPPORTS/CONTRADICTS/ │
│   contestable)    │     │   legal source refs)    │     │   sufficiency+assessor) │
└───────────────────┘     └─────────────────────────┘     └─────────────────────────┘
```

### Normalized `Evidence` vs. `EvidenceLink` Model

A single piece of documentary evidence can support one claim while contradicting or qualifying another. OTC therefore separates:

- **`Evidence`** ([`schemas/evidence.schema.json`](./schemas/evidence.schema.json)): Describes the identifiable source artifact, its observation method, and its availability/verification status.
- **`EvidenceLink`** ([`schemas/evidence-link.schema.json`](./schemas/evidence-link.schema.json)): Qualifies the explicit relation between **one `Evidence`** and **one `Claim`**:
  - `relation`: `SUPPORTS` | `CONTRADICTS` | `NEITHER` | `QUALIFIES` | `LIMITS`
  - `sufficiency_status`: `NOT_ASSESSED` | `SUFFICIENT` | `INSUFFICIENT` | `CONTRADICTORY` | `UNRESOLVED` | `NOT_APPLICABLE`
  - `is_determinative` (optional boolean in `otc-1.0` schema, aligned with [`otc_contracts/validation.py`](./otc_contracts/validation.py))
  - `rationale` (mandatory non-empty string for `SUFFICIENT`) and `assessor_type` (`HUMAN_EXPERT` | `VALIDATED_POLICY` | `RULE_ENGINE` | `UNASSESSED`).

---

## 3. Four-State Epistemic Decision Logic

Regulatory compliance under incomplete real-world trade documentation cannot be reduced to a binary pass/fail flag. OTC enforces a strict **4-state epistemic logic** in [`otc_contracts/validation.py`](./otc_contracts/validation.py):

| Decision State | Meaning | Programmatically Enforced Guardrail (`v1.1.0+`) |
| :--- | :--- | :--- |
| **`CONFORME`** | Applicable rule satisfied | Requires `applicability == APPLICABLE`, `execution_status == COMPLETED`, zero failed/unresolved/blocking conditions, zero `CONTRADICTS`/`CONTRADICTORY` links, $\ge 1$ determinative `EvidenceLink`, and **every** determinative link must have `relation == SUPPORTS` and `sufficiency_status == SUFFICIENT`. |
| **`NON_CONFORME`** | Applicable rule proven breached | Requires `applicability == APPLICABLE`, `execution_status == COMPLETED`, non-empty `failed_conditions`, `failure_based_only_on_missing_evidence == False`, AND $\ge 1$ determinative `SUFFICIENT` `CONTRADICTS` link proving a breach. **Missing evidence alone can NEVER produce `NON_CONFORME`.** |
| **`INDETERMINE`** | Applicable rule, insufficient or contradictory evidence | Requires `applicability == APPLICABLE` and explicit recording of `unresolved_conditions` or `blocking_reasons`. |
| **`NON_EVALUE`** | Coverage, applicability, or rule representation unresolved | Required whenever applicability is `NOT_EVALUABLE`, `UNCONFIRMED`, `LEGAL_CONFLICT`, or `NOT_APPLICABLE` (including any `NOT_VALIDATED` rule). |

### Explicit Absence States

Absence of evidence is never collapsed into evidence of absence. Claims and evidence distinguish explicitly between:
- `NOT_SEARCHED` *(never serialized as `NOT_FOUND_AFTER_SEARCH`)*
- `INACCESSIBLE`
- `NOT_PROVIDED`
- `NOT_FOUND_AFTER_SEARCH`

---

## 4. Core Scientific Metric — Justification Gap ($JG$)

To evaluate both human-assisted and AI-assisted trade verification systems rigorously within the **Open Trade Verification Benchmark (OTVB)**, OTC defines the **Justification Gap ($JG$)**:

$$JG(S, T) = \frac{|U(S, T)|}{|A(S, T)|}$$

Where:
- $A(S, T)$ is the deduplicated set of **decision-relevant (`DETERMINANT`) atomic claims actually emitted by system $S$** on task $T$ (`system_asserted == True` and `reference_evaluable == True`).
- $U(S, T) \subseteq A(S, T)$ is the subset of those claims emitted **without sufficient justification** (`justification_sufficient is not True`).
- **Anti-gaming deduplication (`v1.1.0+`):** Duplicate emissions sharing the same non-empty `claim_id` are deduplicated with **conservative fail-closed aggregation** (if any duplicate emission lacks sufficient justification, that `claim_id` counts as unjustified).
- **Undefined denominator rule:** When $|A(S, T)| = 0$, $JG$ returns **`NOT_COMPUTABLE`** (`value: null`) — **never `0.0`**.
- **Independent reference requirement:** $JG$ must be scored against an independent gold/reference table (never self-graded by the evaluated system), and reported alongside **coverage / recall** and **selective risk**.

---

## 5. Year-1 Pilot Scope & Explicit Limitations

### Strict Year-1 Pilot Scope
- **Legal Instrument:** **AfCFTA (ZLECAf) — Annex 2 Preferential Rules of Origin**
- **Product Sector:** **Processed agro-food products**
- **Pilot Corridor:** **Algeria–Senegal (`DZ → SN`)**
- **Exclusions:** Non-pilot trade regimes (e.g., EU–Canada CETA/AECG) and unrelated corridors are strictly excluded.

### Explicit Current Limitations
- **Zero external runtime dependencies / pre-production reference kit:** The core library (`otc_contracts/`) uses Python 3.9+ standard library only. No deployed HTTP service, persistence layer, or append-only database is shipped yet; immutability and `Idempotency-Key` semantics are specified in [`contracts/INTERFACE_CONTRACTS.md`](./contracts/INTERFACE_CONTRACTS.md) and [`openapi.yaml`](./openapi.yaml) for Phase C/D implementation.
- **Zero legally validated AfCFTA rules:** The `DZ → SN` demo exercises two machine-distinguishable rule states: `NOT_VALIDATED` (blocked to `NON_EVALUE`) and `SIMULATION_FIXTURE` (explicit synthetic benchmark fixture, never labeled `VALIDATED_BY_COMPETENT_REVIEWER`).
- **Deferred to `v1.2.0` (post-December 17):** Six additional domain schemas (`Document`, `Extraction`, `LegalSource`, `Classification`, `MetricRun`, `OVEP`), expanded OpenAPI endpoints, and deep multi-repo integration audits are intentionally deferred to `v1.2.0` to keep this release minimal, sound, and fully verifiable.

---

## 6. Integrated Research Prototype Milestones (`OTC-H-1.0.3`)

Alongside the zero-dependency `v1.1.1` contract kit runnable directly from this repository, our co-architected **`OTC-H-1.0.3`** integrated research prototype (**Abdelaali Mahrouk** & **Issam Kadri**; verified candidate SHA-256 `2220251a30c4dbb06b2c4ccf4248daf726e8a7135042210b0ac6d93a02dbb20a`) validates the end-to-end **OTC / OTVB / OVEP** architecture in an open, self-contained synthetic setting (zero commercial dependency on *Meridiens.co* or *Atlas Corr*; `226` OpenAPI schema components, `1,911` local `$ref`s, `83` audited HTTP operations, `864` exact recomputations across `1,728` stored observations):

| Local Deterministic Profile (216 synthetic tasks, FR/EN/AR) | Expected Decisions | Justification Gap ($JG$) | Global Coverage | Selective Risk | Required Abstention Recall | Trace Global Correctness |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **`B3`** *(Structured intact baseline)* | `216/216` | `0/735` (`0.000`) | `165/216` | `0/165` (`0.000`) | `51/51` | `735/735` |
| **`B4-UTF8-LOCAL`** *(Raw UTF-8 intact local profile)* | `216/216` | `0/735` (`0.000`) | `165/216` | `0/165` (`0.000`) | `51/51` | `735/735` |
| **`B5-NO-EXPORTED-PROVENANCE`** *(Strip provenance ablation)* | `216/216` | **`735/735` (`1.000`)** | `165/216` | `0/165` (`0.000`) | `51/51` | **`0/735`** |
| **`B5-NO-QUALIFICATION`** *(Strip qualification ablation)* | `51/216` | **`447/768` (`0.582`)** | **`0/216`** | `NOT_COMPUTABLE` | `51/51` | `321/768` |

> **Explicit Boundaries:** The four profiles are local deterministic reference/ablation configurations—**not** four LLMs (`external_runs = 0`). The prototype uses synthetic rules and synthetic documents (`0` activated AfCFTA legal rules, `0` admitted real customs cases, `0` independent human annotations). See [`docs/RESEARCH_PROTOTYPE_MILESTONES.md`](./docs/RESEARCH_PROTOTYPE_MILESTONES.md) for the complete verification report.

---

## 7. Unified Year-1 Roadmap (Q1–Q4 Mapped to Phases A–H)

| Quarter | Integrated Phases | Key Deliverables |
| :--- | :--- | :--- |
| **Q1** | **Phase A** (Contracts & Validation) + **Phase B** (Upstream Integration Audit) | Finalize surgical contracts (`v1.1.0` / `v1.1.1`), expand `v1.2.0` with the 6 remaining schemas + OpenAPI operations, complete focused interface mapping from upstream prototypes. |
| **Q2** | **Phase C** (OTVB Scientific Engine) + **Phase D** (Integrated Prototype) | Implement full OTVB metric suite ($JG$ sub-categories, coverage, selective risk, abstention metrics), Belnap–Dunn evidentiary layer, typed JSON rule AST, and append-only prototype service. |
| **Q3** | **Phase E** (AfCFTA Legal Registry) + **Phase F** (Independent Reference Corpus) | Collect official AfCFTA Annex 2 agro-food sources, conduct competent legal review for `DZ → SN` pilot rules, build independently annotated OTVB gold corpus. |
| **Q4** | **Phase G** (Comparative Benchmark & Replication) + **Phase H** (Public Demonstrator) | Run reproducible comparative benchmarks (LLM-only vs. hybrid deterministic OTC), publish OVEP audit packages, open public demonstrator and academic paper. |

---

## 8. Repository Structure

```text
open-trade-commons/
├── README.md                                        # Foundational documentation
├── LICENSE                                          # Apache-2.0 license for source code
├── DATA_LICENSE.md                                  # CC-BY 4.0 license for schemas, specs & benchmarks
├── .gitattributes                                   # Cross-platform LF normalization for checksums
├── openapi.yaml                                     # OpenAPI 3.1 draft specification (/v1)
├── SHA256SUMS.txt                                   # Cross-platform SHA-256 manifest (29/29 OK)
├── TEST_RESULTS.txt                                 # Latest verified unittest output (29/29 OK)
├── OTC_Technical_Contracts_v1.0.docx                # Normative v1.0 reference specification
├── provenance/
│   ├── OTC_Technical_Contracts_v1_0.SHA256SUMS.txt  # Verbatim upstream v1.0 checksum manifest
│   └── OTC_Technical_Contracts_v1_0.TEST_RESULTS.txt# Verbatim upstream v1.0 test log
├── docs/
│   ├── TECHNICAL_REVIEW_DOSSIER.md                  # Academic & systems-engineering review dossier
│   ├── COMPONENT_INVENTORY.md                       # Open vs. private/commercial lineage inventory
│   └── RESEARCH_PROTOTYPE_MILESTONES.md             # OTC-H-1.0.3 verification & 4-profile ablation brief
├── contracts/
│   └── INTERFACE_CONTRACTS.md                       # Component contracts, invariants, error envelope
├── schemas/                                         # 9 JSON Schema Draft 2020-12 definitions (otc-1.0)
│   ├── common.schema.json
│   ├── claim.schema.json
│   ├── evidence.schema.json
│   ├── evidence-link.schema.json
│   ├── rule-version.schema.json
│   ├── applicability.schema.json
│   ├── evaluation.schema.json
│   ├── decision.schema.json
│   └── error.schema.json
├── otc_contracts/
│   ├── __init__.py                                  # Public validation exports
│   ├── validation.py                                # Zero-dependency cross-object validator & JG engine
│   └── adapters.py                                  # Honest DZ->SN pilot adapter (2 paths + independent JG)
└── tests/
    ├── test_validation.py                           # 7 original v1.0 contract invariant tests
    ├── test_adapters.py                             # 10 adapter honesty & provenance tests
    └── test_v1_1_guardrails.py                      # 9 guardrail/JG regression + 3 Draft 2020-12 tests
```

---

## 9. Quickstart & Local Verification

The core library (`otc_contracts/`) requires **zero external dependencies** — only Python 3.9+ standard library. When `jsonschema` (`>=4.20`) is installed in the test environment, the test suite automatically executes 3 additional strict JSON Schema Draft 2020-12 validation tests across all 9 schemas (`29/29` total tests: `7` original v1.0 + `10` adapter honesty + `9` v1.1 guardrail/JG regression + `3` strict Draft 2020-12 `jsonschema` tests).

### Run the full test suite

```bash
python -m unittest discover -s tests -v
```

### Run both `DZ → SN` demonstration paths

```bash
python -m otc_contracts.adapters
```

This outputs both paths side-by-side:
1. **`unvalidated_rule_guardrail` (`NOT_VALIDATED`):** Confirms an unvalidated draft rule resolves to `applicability: UNCONFIRMED`, `evaluation: BLOCKED`, `decision: NON_EVALUE`.
2. **`synthetic_simulation_pilot` (`SIMULATION_FIXTURE`, `simulation_mode: true`):** Hashes raw document fixture bytes, anchors the origin claim to `DOC-DOC-EXPORTER-DECL` (never borrowing `DOC-DOC-PHYTO`), requires explicit policy assessment rather than equating presence with sufficiency, records the missing AfCFTA Certificate of Origin as `NOT_PROVIDED` → `INDETERMINE`, and computes `JG = 0.5` (`1/2`) against `INDEPENDENT_DZ_SN_REFERENCE`.

### Verify repository checksums

```bash
sha256sum -c SHA256SUMS.txt
```

---

## 10. Lineage & Upstream Proof-of-Concept Repositories

For the full breakdown of open Apache-2.0 / CC BY 4.0 primitives versus strictly decoupled commercial/private upstream systems (*Meridiens.co*, *Atlas Corr*, `meridian-tariff-shield`, `dzair_teranga_app`), see [`docs/COMPONENT_INVENTORY.md`](./docs/COMPONENT_INVENTORY.md).

| Upstream Prototype | Classification | Architectural Contribution to Open Trade Commons |
| :--- | :--- | :--- |
| **`epistemic-engine`** | Open Research Prototype | Multi-source claim validation, provenance chains, and epistemic gating → **Claim Registry & `EvidenceLink`**. |
| **`dual-reality-engine`** | Open Research Benchmark | Empirical epistemic dissociation benchmarks → **OTVB & Justification Gap ($JG$)**. |
| **`ifc-compliance`** | Open Engineering Prototype | Deterministic regulatory rule-checking patterns (BIM/IFC) → **Rule Registry & Evaluation Engine**. |
| **`knowledge-graph-v01`** | Open Research Prototype | Structured ontology & graph traversal primitives → **Rule Dependency & Impact Analysis**. |
| **`meridian-tariff-shield`** | Commercial-Adjacent *(Decoupled)* | Conceptual HS classification & tariff-schedule structures → **`Applicability Checker` design** *(no code imported)*. |
| **`dzair_teranga_app`** | Field / Product-Adjacent *(Decoupled)* | Field-grounded `DZ → SN` trade document workflow & absence patterns → **synthetic fixtures only** *(no code imported)*. |

---

## 11. Licensing, Attribution & Governance

- **Joint Co-Architecture Attribution:** **Abdelaali Mahrouk** (scientific co-architecture, OTVB, decision logic, Justification Gap, technical contracts & validation design) and **Issam Kadri** (systems architecture, initial repository integration & publication, legacy documentary pilot & tests, upstream component mapping, `v1.1.x` targeted corrections & documentation).
- **Source Code** (`otc_contracts/`, `tests/`): Licensed under the **Apache License, Version 2.0** — see [LICENSE](./LICENSE).
- **Schemas, Specifications, Interface Contracts & Benchmarks** (`schemas/`, `contracts/`, `openapi.yaml`, `OTC_Technical_Contracts_v1.0.docx`, `docs/`): Licensed under **Creative Commons Attribution 4.0 International (CC BY 4.0)** — see [DATA_LICENSE.md](./DATA_LICENSE.md).

### Security & Data Protection

Per [contracts/INTERFACE_CONTRACTS.md](./contracts/INTERFACE_CONTRACTS.md), deployments of OTC must authenticate mutating writes, separate public read access from rule publication rights, preserve append-only audit logs, sign/hash rule releases and OVEP export manifests, and **never publish confidential commercial trade documents without lawful basis and explicit permission**.
