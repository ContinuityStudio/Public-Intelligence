# 18 — Curriculum & Labour-Market Intelligence

Sub-module of Education Intelligence (09). Most AI-heavy product in the family.

## 1. Question
For a desired career, what capabilities does the labour market require, where are those capabilities developed in the curriculum, and where are the gaps, strengths or mismatches?

Unit of analysis: **(programme, competency, occupational pathway)**.

## 2. Sources and connectors

| Source type | Connector | Notes |
|---|---|---|
| Programme and module descriptors, learning outcomes | `pdf_document`, `web_listing` (university handbooks) | Public handbooks |
| Assessment methods, practical work, tools taught | same | Often only partially stated |
| Qualification frameworks (levels) | national qualifications framework | |
| Job advertisements | licensed feed preferred, `web_listing` under terms | Dedup required |
| Occupational standards | ESCO, O*NET, national occupational framework | Taxonomy backbone |
| Employer competency frameworks, industry reports | `pdf_document` | |
| Professional certifications | vendor/professional body syllabi | |
| Graduate employment outcomes | tracer studies, longitudinal data where available | Aggregate |
| Evidence of student practice | optional partnership data (projects, assessments) | Only with institution consent |

## 3. Pipeline

```mermaid
flowchart LR
  subgraph CURR[Curriculum side]
    HB[Handbooks PDF/HTML] --> AX1[AI extraction:\nmodule, outcomes, topics,\nassessment, tools, credits] --> SM[stg_module]
    SM --> MO[h_learning_outcome]
  end

  subgraph LAB[Labour side]
    JA[Job adverts] --> DD[Dedup:\nnear-duplicate text + employer + date] --> SJ[stg_job_advert]
    SJ --> AX2[AI extraction:\nskills, tools, experience, qualification, seniority\n+ 'required' vs 'nice to have'] --> HJR[h_job_requirement]
    OS[Occupational standards] --> HOS[h_occupation_competency]
  end

  TAX[(Competency taxonomy\nESCO/O*NET-anchored,\nversioned)]
  MO --> MAP1[AI: outcome → competency\nwith reason + depth level] --> HCM[h_curriculum_competency]
  HJR --> MAP2[AI: requirement → competency] --> HLC[h_labour_competency]
  HOS --> HLC
  TAX --> MAP1 & MAP2

  HCM & HLC --> COV[m_competency_coverage\nprogramme × competency × role:\ncoverage, depth, recency, practice evidence]
  COV --> GAP[m_gap_analysis]
  HLC --> TR[m_skill_demand_trend\nby role, region, quarter]
  COV --> AL[m_alignment_3d\nfoundational / occupational / future]
  REV[Educator + practitioner review] -.validates.-> HCM & HLC
```

## 4. Core entities
- `programme(programme_id, institution_id, name, nqf_level, credits, year)`
- `module(module_id, programme_id, title, credits, year_of_study, assessment jsonb, tools text[])`
- `learning_outcome(outcome_id, module_id, text, verb, bloom_level)`
- `competency(competency_id, label, esco_uri, onet_id, category, durability: foundational|occupational|emerging)`
- `curriculum_competency(outcome_id, competency_id, depth: aware|apply|master, practice_evidence: stated|assessed|demonstrated, reason, confidence, reviewed)`
- `job_requirement(advert_id, competency_id, requirement_type: required|preferred, seniority, quote)`
- `role(role_id, label, isco_code, stage: junior|mid|senior)` — e.g. Software Engineer → Backend Engineer → Cloud Engineer.

## 5. Analysis
- **Coverage matrix:** for each (programme, role), each competency gets coverage (yes/partial/no), depth, recency (year module last updated), practice evidence.
- **Demand weighting:** share of deduplicated adverts for the role requiring the competency, by region and quarter; "required" weighted above "preferred".
- **Gap categories** (from board): demanded but absent; taught but rarely required; theory without practice; emerging not reflected; durable foundations.
- **Three dimensions, never one score:** foundational relevance, occupational relevance, future readiness reported separately.
- **Trends:** competency demand change over quarters; curriculum change over years.

## 6. AI integration
This product depends on AI at four points; all are versioned transforms with golden sets.

| Step | Input | Output | Safeguard |
|---|---|---|---|
| Handbook extraction (A) | PDF pages | Modules, outcomes, assessment, tools | Quote verification |
| Job-advert extraction (A) | Advert text | Requirements with required/preferred, seniority | Quote verification; inflated wish-list flag (≥ N requirements or seniority mismatch) |
| Competency mapping (C) | Outcome or requirement text + top-k taxonomy candidates from pgvector | Competency ID + depth + reason | Must pick from candidates; reason stored; educator review sample |
| Narrative (E) | Coverage and gap claims | Skills-gap report text | No claims about institution quality; method-is-illustrative label where applicable |

Board: *a match should be explainable, not a black-box similarity score.* Embedding similarity is only used to retrieve candidates. The final mapping is a model decision with a stored reason, reviewable by a person, and the UI shows the outcome text, the advert text and the reason side by side.

## 7. Cross-product interfaces
- **Publishes:** `skills_supply_by_region` (to 08).
- **Consumes:** `labour_demand_by_occupation_region` (from 08) — or shares the job-advert pipeline with 08 directly, one ingestion, two products. Recommend shared ingestion under `platform/` with product-specific extraction.
- Lives under `domains/education/curriculum/`.

## 8. Validation and boundary enforcement
- Board boundary: *similarity between module descriptions and job descriptions does not prove competence.* `practice_evidence` field separates stated / assessed / demonstrated. Only "demonstrated" supports competence wording.
- Job adverts are imperfect proxies; publish advert counts, dedup rate, employer concentration, and regional skew.
- Time-bound and geography-specific: every output has `period` and `region`.
- Example career path is illustrative; no measured claims about any named institution until validated with the institution.

## 9. MVP slice
One programme (BSc Computer Science or equivalent at one institution, public handbook) × one role path (Software → Backend → Cloud) × one region × 4 quarters of adverts → coverage matrix and gap report, reviewed by one educator and one practitioner.

## 10. Open decisions and risks
- Job advert source licensing is the largest risk; scraping job boards often breaches terms.
- Taxonomy choice: ESCO (EU, multilingual) vs O*NET (US) vs local framework. Recommend own taxonomy anchored to ESCO URIs.
- Institutions may object to public comparison; start with self-assessment use (institution as user) before public comparisons.
