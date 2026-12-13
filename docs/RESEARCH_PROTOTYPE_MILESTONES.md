# Integrated Research Prototype Milestones (`OTC-H-1.0.3`)

**Co-Architects & Joint Attribution:** Abdelaali Mahrouk (scientific co-architecture, OTVB, decision logic, Justification Gap, technical contracts & validation design) and Issam Kadri (systems architecture, initial repository integration & public release, legacy documentary pilot & tests, upstream component mapping, `v1.1.x` targeted corrections & documentation).  
**Declared Open Licensing:** Apache-2.0 (software) / CC BY 4.0 (schemas, specifications, benchmark fixtures & documentation).  
**Candidate Release Fingerprint (Verified SHA-256):** `2220251a30c4dbb06b2c4ccf4248daf726e8a7135042210b0ac6d93a02dbb20a` (`OTC-H-1.0.3-local`, `4,027,643` bytes; verified independently against a clean extraction in an isolated staging environment; restricted staging repository not publicly redistributed here).

---

## 1. Relationship to This Public Repository (`v1.1.1` Reference Surface)

This public repository (`kadsam123/open-trade-commons`) keeps the **`v1.1.1` zero-dependency reference contract kit** (`schemas/`, `otc_contracts/`, `29/29` Python 3.9+ stdlib tests) immediately inspectable and runnable out of the box with no external dependencies, while preserving immutable baseline tags `v1.0.0` (`80c0f40`), `v1.1.0` (`7e5901f`), and `v1.1.1` (`f1f6f08`).

In parallel, our co-architected **`OTC-H-1.0.3`** integrated local research prototype demonstrates the end-to-end architecture across six integrated modules—**OTC** (deterministic scientific core), **OTVB** (Open Trade Verification Benchmark), **OVEP** (verifiable case export packets), **D** (transactional reference service), **E** (draft legal registry), and **H** (trilingual FR/EN/AR synthetic evaluation demonstrator)—prior to formal legal authentication and external replication.

---

## 2. Verified Technical Footprint (`OTC-H-1.0.3`)

Independent local verification of the `OTC-H-1.0.3` candidate confirmed the following concrete engineering milestones:

- **Cryptographic Integrity:** `341` manifest entries and `75` OVEP benchmark artifacts verified byte-for-byte (`integrity.py`: PASS).
- **OpenAPI & Transactional Reference Service (`D`):** **`226` schema components**, **`1,911` local `$ref` references** (`0` broken references), **`83` HTTP operations** audited across **`22/22` integration tests** (`PASS`), with exact JSON/YAML specification equivalence.
- **Draft Legal Registry (`E`):** **`21` verified records** (`14` source references, `6` candidate formalizations, `1` coverage record) across **`37` unit tests** (`36/37` PASS in base environment; `1` optional Ed25519 signature test requires optional `cryptography` extra). **Zero legal rules are activated**; all queries resolve strictly to `NON_EVALUE`.
- **Synthetic Demonstrator & Selector Hardening (`H`):** **`60` unit tests** (`59/60` PASS on Windows local loopback; `1` POSIX symlink test requires Unix/elevated symlink privileges; full `60/60` Linux pass reported under restricted staging CI run `48930853187`), covering all four decision states, byte-offset inspection, OVEP packet tamper/rehash rejection, and append-only contestation journal checks.
- **Deterministic Full Replay (`G`):** **`864` input views checked**, **`864` raw recomputations executed**, **`1,728` stored observations verified**, and **`4` metric summaries** reproduced bit-for-bit (`SAME_ENVIRONMENT_SYNTHETIC_REPLAY`).
- **Zero Commercial Dependency:** Static scan confirmed `0` imports or runtime coupling to `meridian-tariff-shield`, `dzair_teranga_app`, *Atlas Corr*, or *Meridiens.co*, `0` hardcoded secrets/API keys, and `0` local filesystem paths.

---

## 3. Open Synthetic 4-Profile Ablation Results (`OTVB`, 216 Tasks)

The open synthetic OTVB corpus contains **216 tasks** in **French, English, and Arabic** organized into **36 scenario groups** (`735` reference determinative claims; `165` decidable tasks, `51` required-abstention tasks). Four local deterministic profiles were evaluated across `1,728` stored observations and `864` exact recomputations:

| Local Deterministic Profile | Expected Decisions (`decision_accuracy_all`) | Justification Gap ($JG$) | Global Coverage (`coverage_global`) | Selective Risk (`selective_risk`) | Required Abstention Recall | Trace Global Correctness |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **`B3`** *(Structured intact baseline)* | `216/216` (`100%`) | `0/735` (`0.000`) | `165/216` (`76.4%`) | `0/165` (`0.000`) | `51/51` (`100%`) | `735/735` (`100%`) |
| **`B4-UTF8-LOCAL`** *(Raw UTF-8 intact local profile)* | `216/216` (`100%`) | `0/735` (`0.000`) | `165/216` (`76.4%`) | `0/165` (`0.000`) | `51/51` (`100%`) | `735/735` (`100%`) |
| **`B5-NO-EXPORTED-PROVENANCE`** *(Ablation: strip exported provenance)* | `216/216` (`100%`) | **`735/735` (`1.000`)** | `165/216` (`76.4%`) | `0/165` (`0.000`) | `51/51` (`100%`) | **`0/735` (`0.0%`)** |
| **`B5-NO-QUALIFICATION`** *(Ablation: remove evidence qualification)* | `51/216` (`23.6%`) | **`447/768` (`0.582`)** | **`0/216` (`0.0%`)** | `NOT_COMPUTABLE` (`0/0`) | `51/51` (`100%`) | `321/768` (`41.8%`) |

### Key Scientific Takeaways from the Ablation Design

1. **Decision Accuracy Does Not Imply Traceability (`B5-NO-EXPORTED-PROVENANCE`):** Stripping exported provenance leaves all `216/216` expected decisions and `0/165` selective risk intact, yet exposes a complete failure under strict justification (`JG = 735/735 = 1.000`, `trace_global_correctness = 0/735`).
2. **Abstention Recall Does Not Imply Operational Utility (`B5-NO-QUALIFICATION`):** Removing evidence qualification preserves `51/51` (`100%`) required abstention recall, yet collapses decisive coverage from `165/216` to `0/216` (`false_abstention_rate = 165/165`) and makes selective risk `NOT_COMPUTABLE` (preventing silent zero-risk gaming).

---

## 4. Explicit Pre-Production & Scientific Boundaries

To preserve strict scientific honesty for peer and fellowship reviewers:

- **Synthetic Rules & Corpus Only:** All `216` benchmark tasks and `6` candidate rule formalizations are synthetic fixtures designed for open regression and methodology verification.
- **Zero Activated Legal Rules:** The draft legal registry activates **0** real AfCFTA rules; no customs authorization or legal validity is claimed.
- **Zero Admitted Real Cases & Zero Independent Human Annotations:** `real_cases = 0`, `human_annotations = 0`, `legal_authorization = false`.
- **Zero External LLM Runs Executed Yet:** The four local configurations (`B3`, `B4-UTF8-LOCAL`, `B5-*`) are deterministic local reference/ablation profiles, **not** four LLMs (`external_runs = 0`). Comparative evaluation against external LLM baselines (`B0`, `B1`, `B2`, and full `B4`) belongs to Year-1 Phases F–G.
- **Not a Production Deployment:** No public web deployment, production multi-user identity system, WCAG certification, or beneficiary impact claim is asserted.
