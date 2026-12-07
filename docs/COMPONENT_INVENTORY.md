# Component & Upstream Lineage Inventory

**Repository:** [`open-trade-commons`](https://github.com/kadsam123/open-trade-commons)  
**Release Alignment:** `v1.0.0` (`80c0f40`) → `v1.1.0` (`7e5901f`) → `v1.1.1` (Documentation, Inventory & Provenance Polish)  
**Purpose:** Provide co-architects, external reviewers, and grant evaluators with a clear provenance inventory of internal OTC components and upstream proof-of-concept repositories—explicitly separating **open Apache-2.0 / CC BY 4.0 public-good primitives** from **commercial or private upstream systems**.

---

## 1. Open Trade Commons Core Components (Public Commons — Zero External Runtime Dependencies)

All executable code inside `open-trade-commons` runs on **Python 3.9+ standard library only** (`Apache-2.0`), and all schemas, interface specifications, and review documents are open under **CC BY 4.0**.

| Component | Path in Repository | License | Current Maturity (`v1.1.1`) |
| :--- | :--- | :--- | :--- |
| **JSON Schemas (9 files, Draft 2020-12)** | [`schemas/`](../schemas/) | CC BY 4.0 | Active (`otc-1.0`, `$id` resolved, `additionalProperties: false`, validated via `jsonschema 4.26`). Six additional schemas (`Document`, `Extraction`, `LegalSource`, `Classification`, `MetricRun`, `OVEP`) deferred to `v1.2.0`. |
| **OpenAPI 3.1 Specification** | [`openapi.yaml`](../openapi.yaml) | CC BY 4.0 | Draft `/v1` contract surface (idempotent `Idempotency-Key` writes). |
| **Interface Contracts** | [`contracts/INTERFACE_CONTRACTS.md`](../contracts/INTERFACE_CONTRACTS.md) | CC BY 4.0 | Normative component boundaries, 10 invariants, error envelope. |
| **Cross-Object Validator & `$JG$` Engine** | [`otc_contracts/validation.py`](../otc_contracts/validation.py) | Apache-2.0 | Active, zero-dependency Python stdlib. Hardened `CONFORME` / `NON_CONFORME` guardrails and conservative fail-closed `claim_id` deduplication in `compute_jg`. |
| **Honest `DZ → SN` Pilot Adapter** | [`otc_contracts/adapters.py`](../otc_contracts/adapters.py) | Apache-2.0 | Active, zero-dependency Python stdlib. Raw-byte SHA-256, honest provenance, explicit policy assessment, two paths (`NOT_VALIDATED -> NON_EVALUE` and `SIMULATION_FIXTURE -> INDETERMINE`), and independent reference-table `$JG$` scoring. |
| **Verification & Regression Suite** | [`tests/`](../tests/) | Apache-2.0 | `29/29` tests passing (`7` original `v1.0` + `10` adapter honesty + `9` guardrail/JG regression + `3` strict Draft 2020-12 tests). |
| **Provenance & Checksums** | [`SHA256SUMS.txt`](../SHA256SUMS.txt), [`provenance/`](../provenance/) | CC BY 4.0 | `28/28` LF-normalized repository files verified (`sha256sum -c`); verbatim `v1.0` upstream manifest and test log archived under `provenance/`. |

---

## 2. Upstream Proof-of-Concept Lineage & Independence Boundary

Open Trade Commons synthesizes conceptual and architectural lessons from six earlier local prototypes while keeping **zero runtime coupling** and **zero proprietary/commercial code** inside the public repository.

| Upstream Repository | Classification & Access Posture | Observed Snapshot / Runtime Stack | Reusable Primitives Extracted for OTC (Open Scope) | Commercial / Independence Boundary |
| :--- | :--- | :--- | :--- | :--- |
| **`epistemic-engine`** | **Open Research Prototype** *(Phase B candidate)* | Local snapshot (no VCS tag / no license file yet); pure Python 3.8+ stdlib (`python run_tests.py`). | Claim provenance chains, temporal checks, consensus-vs-truth separation → informs **Claim Registry & `EvidenceLink`**. | Independent research code; no commercial dependency. |
| **`dual-reality-engine`** | **Open Research Benchmark** *(Phase B candidate)* | Local snapshot; Python experimental runner + pre-registered SHA-256 manifests (`manifest_v2_formal.json`, `execution_queue.json`, `canary_dataset.json`). | Pre-registered factorial LLM evaluation, blind-judge canary auditing, immutable logs → informs **OTVB & `$JG$`**. | Independent research methodology; no commercial dependency. |
| **`ifc-compliance`** | **Open Engineering Prototype** *(pattern reference)* | Git commit `a84b7a3` (no license file yet); Python + `streamlit`, `ifcopenshell`, `pandas`. | Deterministic regulatory rule-checking architecture (BIM/IFC domain) → informs **Rule Registry & Evaluation Engine**. | Domain-specific BIM dependencies are **not** imported into OTC. |
| **`knowledge-graph-v01`** | **Open Research Prototype** *(pattern reference)* | Local snapshot; pure Python stdlib (`engine.py`, `ontology.py`, `graph.json`). | Ontology and dependency-graph traversal concepts → informs **Rule Dependency & Impact Analysis**. | Independent research code; no runtime import into OTC. |
| **`meridian-tariff-shield`** | **Commercial-Adjacent Private Prototype** *(Excluded from OTC codebase)* | Git commit `064dc90`; Python + `streamlit`, `crewai`, `langchain-google-genai`, `neo4j`. | Conceptual Harmonized System (HS) classification & tariff-schedule data requirements only → informs **`Applicability Checker` contract design**. | **Strictly decoupled.** No code, prompts, credentials, or LLM agent stacks are copied into OTC. |
| **`dzair_teranga_app`** | **Field / Product-Adjacent Prototype** *(Excluded from OTC codebase)* | Local snapshot; Python + `fastapi`, `uvicorn`, `pydantic`. | Real-world Algeria–Senegal (`DZ → SN`) trade document workflow & absence patterns (`doc-phyto` vs. missing `doc-coo`) → recreated cleanly as synthetic Apache-2.0 fixtures in `otc_contracts/adapters.py`. | **Strictly decoupled.** No private corridor data, user records, or application code are included in OTC. |

---

## 3. Strictly Excluded Commercial & Unrelated Systems

The following commercial platforms and unrelated repositories are **permanently outside the Open Trade Commons governance and codebase boundary**:

- ***Meridiens.co*** (`meridiens-website`, `meridian_tradematch_superapp`, `meridian-protocol`, `meridian-flow-builder`)
- ***Atlas Corr*** (`atlas_corr`, `atlascorr-ai`)
- **`circletrade-ai`**, **`Rawi Engine`**

If any commercial platform consumes Open Trade Commons in the future, it interacts **exclusively as an external, unprivileged API/contract consumer** via the public `/v1` OpenAPI specification—preserving full autonomy, auditability, and neutrality of the Commons.
