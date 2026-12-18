# 03 — Evidence, Governance and Feasibility as Code

Board sections 14 (evidence), 15 (ethics), 16 (public value) and 17 (feasibility gates) are written as principles. This file turns each into a data structure, a check or a CI gate.

## 1. Claims store (section 14)

### Model

```sql
create type claim_level as enum ('observation', 'association', 'explanation');
create type evidence_kind as enum ('verified_record', 'reported', 'estimate', 'inference');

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

Each product has `domains/<x>/question.yaml`. A product cannot be deployed to `prod` until every gate is `pass` and signed.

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
