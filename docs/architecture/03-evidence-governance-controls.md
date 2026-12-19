# 03 — Evidence, Governance and Feasibility as Code

Board sections 14 (evidence), 15 (ethics), 16 (public value) and 17 (feasibility gates) are written as principles. This file turns each into a data structure, a check or a CI gate.

## 1. Claims store (section 14)

### Model

```sql
create type claim_level as enum ('observation', 'association', 'explanation');
create type evidence_kind as enum ('verified_record', 'reported', 'estimate', 'inference');
create type epistemic_status as enum ('known', 'estimated', 'reported');  -- see §6; 'missing' is a coverage gap, not a claim

create table claim (
  claim_id         bigserial primary key,
  domain           text not null,
  release_tag      text not null,
  level            claim_level not null,
  statement        text not null,          -- template with {placeholders}
  values           jsonb not null,         -- numbers used in statement
  geography        jsonb,                  -- boundary_set, vintage, unit ids
  period           jsonb,
  confidence       text check (confidence in ('high','medium','low')),
  epistemic        epistemic_status not null,   -- derived from claim_evidence, see §6
  limitations      text[] not null,
  author_type      text check (author_type in ('analyst','machine','machine_reviewed')),
  reviewed_by      text,
  supersedes       bigint references claim(claim_id),
  created_at       timestamptz default now()
);

create table claim_evidence (
  claim_id         bigint references claim(claim_id),
  evidence_kind    evidence_kind not null,
  mart_table       text,
  mart_row_keys    jsonb,
  source_ids       text[],
  raw_paths        text[],
  transform_run_id text
);

create table claim_dependency (            -- explanation depends on associations, etc.
  claim_id   bigint references claim(claim_id),
  depends_on bigint references claim(claim_id)
);
```

### Rules enforced in code

| Rule | Check |
|---|---|
| Every claim has evidence | `claim_evidence` row count ≥ 1 |
| Association claims cite ≥ 2 observations | `claim_dependency` count by level |
| Explanation claims need analyst authorship or review | `author_type != 'machine'` |
| Every finding shows: source, publisher, dates, coverage, definitions, missingness, transforms, assumptions, confidence, limitations | API response schema requires these fields; null → 500 in staging |
| Corrections never overwrite | New claim with `supersedes`; old claim stays readable with a "superseded" flag |

## 2. Governance checks (section 15)

| Board constraint | Implementation |
|---|---|
| Data minimisation | Registry field `columns_used`; staging drops nothing, but domain marts select only declared columns. CI fails on undeclared columns in marts. |
| Avoid identifying individuals | Registry `personal_data` flag; privacy filter; mart columns tagged `pii` cannot be served on public role. |
| Re-identification risk | Release checklist requires a `risk_note` when a release joins ≥ 2 sources at a unit smaller than the configured minimum. |
| Licensing | Publish step compares each source's licence to an allowlist; unknown → block. |
| Source bias documented | `methods.md` must contain a `## Source bias` heading per source (CI lint). |
| Correction pathways | Public `POST /corrections` endpoint → review queue → may create superseding claim. |
| Sensitive locations | Per-domain `location_precision` setting used by the privacy filter. |
| Audit trail | `transform_run`, AI call log, claim history, reviewer actions — all append-only. |
| Editorial vs machine | `author_type` on claims; UI badge from it. |

## 3. Feasibility gates (section 17)

Each topic pack (formerly product, see `00` §1.1) has `domains/<x>/question.yaml`. A topic pack cannot be deployed to `prod` until every gate is `pass` and signed. Since the search-first decision, passing the gates is what lets search treat a topic as covered for a place (§6.1).

```yaml
question: "Where does public money go, what is it intended to achieve, and what can be established about the public value delivered?"
users: [residents, journalists, oversight_bodies]
gates:
  data:
    status: pass | fail | pending
    evidence: "OCDS feed covers 2019–2026, monthly; budget PDFs 2020–2026"
    signed_by: ""
  method:
    status: pending
    evidence: ""
    domain_reviewer: ""
  value:
    status: pending
    evidence: "Insight not available from existing portal because …"
  safety:
    status: pending
    risk_note: ""
  sustainability:
    status: pending
    maintenance_estimate_hours_per_month: null
    source_stability: ""
```

CI job `gates-check` reads these files and blocks a prod deploy for any product with a non-pass gate.

## 4. Public value levels (section 16)

Map each output type to the level it supports, so the roadmap covers all four:

| Level | Output | Technical requirement |
|---|---|---|
| Visibility | Maps, indicator pages | Tiles + API |
| Understanding | Linked explanations across sources | Claims store + narrative |
| Scrutiny | Downloadable data, method docs, conflicts shown | Exports + `source_conflict` exposure |
| Agency | Correction pathway, subscriptions to changes, data for submissions | Corrections API, change feeds per area |

## 5. Release workflow

```mermaid
flowchart LR
  B[dbt build on staging] --> T[Tests + coverage report]
  T --> C[Claims generated / updated]
  C --> N[AI narrative drafts]
  N --> V[Claims + narrative validator]
  V --> R[Domain review\nmethod + safety]
  R --> G{Gates all pass?}
  G -->|yes| P[Tag release\ncopy to serving\nbuild tiles + exports]
  G -->|no| X[Blocked\nissue opened]
```

## 6. Epistemic status and coverage

Every claim tells the user what kind of knowledge it is. The label appears in every view and every audience lens.

| Status | Meaning | Derived from `claim_evidence.evidence_kind` |
|---|---|---|
| **Known** | Directly measured or officially recorded | All evidence is `verified_record` |
| **Estimated** | Modelled or derived; method linked | Any evidence is `estimate` or `inference` |
| **Reported** | Comes from complaints, media or community input. It reflects reporting, not necessarily reality | Any evidence is `reported`, and none is `estimate` or `inference` |
| **Missing** | No evidence available | Not a claim. Recorded as a coverage gap (§6.2) |

The weakest evidence decides the status. For example, water fault reports from C3 service requests are **Reported**: they measure reporting, not outages.

CI check: `epistemic` on each claim must match the rule above, computed from its evidence rows.

### 6.1 Coverage bar

A topic counts as **covered** for a place only when:

- At least one verified indicator exists at ward level, with history.
- The indicator is linked to Place, Topic and Source nodes in the knowledge graph (`01` §5.8).
- Every claim shown carries an epistemic status.
- The topic pack's gates pass (§3), and its methods page and caveats are published.

Search shows a topic × place as covered only when this bar is met.

### 6.2 Coverage gaps and the "not covered yet" page

When a query resolves to a place or topic that is not covered, the result is a *not covered yet* page, never an empty list and never a generated answer. It shows:

- The closest thing we do cover (a nearby topic or place).
- Candidate sources found, labelled unverified (§7).
- A "request this" or "notify me" action, with a count of how many others asked.

```sql
create table coverage_request (
  place_id     text,                       -- gazetteer place, null if unresolved
  topic_id     text,                       -- taxonomy topic, null if unresolved
  query_text   text not null,
  asked_at     timestamptz not null,
  notify       boolean not null default false
  -- contact details for "notify me" are stored separately, under the privacy filter
);
```

Request counts per place × topic are published. They become an evidence-based roadmap of what to build next.

## 7. Unverified sources

Sources found during a search (`02` touchpoint H) are useful to users before they are verified, but they are not evidence.

| Rule | Check |
|---|---|
| Shown only in a separate *found, not yet verified* panel | Result-page schema keeps `candidates[]` apart from `claims[]`; UI test |
| Never blended into verified charts, numbers or summaries | Agent eval F: unverified material in answers must be 0 (`02` §6) |
| Link, metadata and a short excerpt only; full content after verification | Snapshot served to reviewers, not to the public |
| Never a source for a claim | `claim_evidence.source_ids` may only hold registry IDs; CI check |
| Rejected candidates keep their reason | `candidate_source.status_reason` required when `rejected` |
| Promotion goes through the normal registry path | Registry PR, licence allowlist, staging schema (`01` §1.1) |

This limits exposure to disinformation, scraped personal data and unlicensed content.

## 8. Audience lenses

Users choose how results are shown: concerned citizen, journalist, ward councillor or researcher.

| Lens | Emphasis |
|---|---|
| Concerned citizen | Plain language, "what this means for my area", short digests |
| Journalist | Sources first, contradictions, quotable figures, downloads |
| Ward councillor | Ward comparisons, budget against outcomes, trend over a term |
| Researcher | Methods, uncertainty, raw data, lineage, exports |

Rule: **a lens changes presentation, never facts.** Every lens shows the same claims, values, epistemic status, limitations and source conflicts. A lens may change order, wording level and default detail, but it may never hide a caveat or an unfavourable finding that another lens shows.

Check: for a fixed query, the set of `claim_id`s, limitations and conflict IDs in the result payload is identical across lenses. Snapshot test per lens in CI.
