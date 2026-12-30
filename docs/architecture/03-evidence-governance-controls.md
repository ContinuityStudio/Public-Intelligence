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

create table claim_change (                -- only for a claim that replaces another
  claim_id   bigint primary key references claim(claim_id),
  reason     text not null                 -- published in the corrections log
);
```

### Rules enforced in code

| Rule | Check |
|---|---|
| Every claim has evidence | `claim_evidence` row count ≥ 1 |
| Association claims cite ≥ 2 observations | `claim_dependency` count by level |
| Explanation claims need analyst authorship or review | `author_type != 'machine'` |
| Every finding shows: source, publisher, dates, coverage, definitions, missingness, transforms, assumptions, confidence, limitations | API response schema requires these fields; null → 500 in staging |
| Corrections never overwrite | New claim with `supersedes`; old claim stays readable with a "superseded" flag, and the new one needs a reason |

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

The API never writes to the warehouse: `POST /coverage-requests` queues a file, and `pi coverage-requests` counts the queued files at the next build. There is no "notify me" yet, because nothing stores contact details. Request counts per place × topic are published. They become an evidence-based roadmap of what to build next.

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

### 7.1 Review checklist and reviewers (SEED-06, decided 30 December 2026)

A reviewer answers every question. One "no" on a required item means `rejected`, or `in_review` until it is solved.

| Check | Question | Required |
|---|---|---|
| Publisher | Is the publisher who the page says it is, and responsible for this data? | Yes |
| Licence | Is reuse allowed, or is there written permission? | Yes |
| Method | Does the source say how the data was collected? | Yes, or the gap is written in `quality_notes` |
| Coverage | Which places and dates does it cover, and what is missing? | Yes |
| Personal data | Can a person be identified? If so, can we use it without that part? | Yes |
| Stability | Is there a stable address, and how often does it change? | No, but record it |

- **Who:** the repository maintainer, until volunteers join. Volunteers sign up as described in CONTRIBUTING.md. Nobody reviews a source that they publish.
- **How often:** once a week, most requested first (`pi candidates list`).
- **Target:** 7 days for a candidate with 5 or more requests, 30 days for the others. Overdue candidates stay labelled *found, not yet verified*.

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

### 8.1 Manifesto terms (ARCH-07, decided 30 December 2026)

The manifesto uses more words for knowledge than the system stores. This is how they map:

| Manifesto term | In the system |
|---|---|
| Known, retrieved information | `known` |
| Reported | `reported` |
| Estimated, statistical estimate | `estimated`, evidence kind `estimate` |
| Inferred | `estimated`, evidence kind `inference` |
| Unknown | A coverage gap (§6.2), never a claim |
| Generated explanation | Not a claim until an analyst writes or reviews it: level `explanation` |
| Model-generated hypothesis | Stays out of the claims store |

- **Inference stays inside `estimated`.** Readers need to know that a figure was worked out, not measured. The evidence kind and the linked method show how.
- **There is no `hypothesis` level.** A hypothesis in the claims store could be published by mistake.
- **The four lenses stay.** Policymakers use the ward councillor lens. Engineers, economists and entrepreneurs use the researcher lens. A new lens needs evidence from users that no current lens serves them.

## 9. Observations from residents (ARCH-02, decided 30 December 2026)

This is a design for after Phase 1. Until it is built, `reported` evidence comes only from the City's service requests.

**Three separate states.** Each has its own record, date and evidence. None implies the next.

| State | Question | Values |
|---|---|---|
| Observation | What did someone see? | `submitted`, `withdrawn` |
| Verification | Is it supported by other evidence? | `unverified`, `corroborated`, `not_supported` |
| Resolution | Is the condition gone? | `unknown`, `resolved`, `recurred` |

A corroborated pothole is not a repaired pothole. A C3 request with status "closed" is the City's record that work ended. It is not evidence of resolution. Resolution needs a later observation of the same place, or an inspection record.

**Evidence kind.** Add `civic_observation` to `evidence_kind`. It counts as `reported` in §6, even when corroborated. It is separate from `reported` so that readers can tell the City's records from residents' own.

**Verification rules**

| Category | Location | Photo | Independent support |
|---|---|---|---|
| Visible and fixed (pothole, leak, dumping) | Inside the ward, accuracy under 50 m | Required | One other person, or a matching C3 request |
| Service interruption (no water, no power) | Ward or suburb | Not needed | Three other people within 24 hours, or a City notice |
| Quality (taste, smell, colour) | Ward or suburb | Optional | A test result. Reports alone stay `unverified` |

Reports of the same category within 50 m and 7 days are linked as possible duplicates and never deleted. A moderator checks every photo and free text before anyone else sees it. Submissions stay closed until moderators are named (§7.1).

**Protection of people**

- No names, accusations or reports about private individuals. No reports about a person's conduct.
- Photos: remove EXIF data on upload, blur faces and number plates, reject photos taken inside homes.
- Public views show ward totals under the same small-count rule as other data, never the point.
- Contact details are optional, stored apart from the observation, used only to follow up, and deleted after 12 months. The POPIA basis is consent, which can be withdrawn.

**Separation.** Observations are never merged into institutional datasets. They are not candidate sources either (§7): a candidate is a publisher to check, and an observation is one person's account.

**Client.** A report flow inside the web app. A separate mobile app waits until use shows that it is needed.

**Naming.** "Civic intelligence" now means residents' observations. Topic pack 04 is called **Municipal spending**. Its folder and slug do not change.

## 10. Gaps and interventions (ARCH-03, decided 30 December 2026)

People may use the platform to find where something is missing. The platform shows gaps. It does not rank places or prescribe solutions.

| Gap | Meaning | Needs |
|---|---|---|
| Coverage gap | We hold no verified data for this topic and place | A failed coverage bar (§6.1) |
| Evidence gap | Data exists but cannot support a claim, for example too few reports | An observation claim with its limitation |
| Service gap | A measured value is outside its expected range | An observation claim with denominator, expected range and limitations |
| Research gap | No known source or study answers the question | A statement written by an analyst |

| Guardrail | Check |
|---|---|
| A service gap always shows its denominator, expected range and limitations | Response schema requires the fields |
| No ranking of places, and no composite score across topics | No rank or score column in a contract; review |
| "Underserved" and "unequal access" need an analyst's claim that names the measure and comparison | Word check on machine-written text |
| A gap never carries a suggested fix, or a label such as "business opportunity" | The gap schema has no such field |
| A low report count is never a sign of good service | Caveat shown with every report-based measure |

The checks are built together with the first gap feature. Topic pack 11 (social vulnerability) follows the same rules: it shows its measures side by side.

### 10.1 Interventions and what changed after them (ARCH-04)

An intervention is a programme or project with a public source, an owner, a place and dates. It links to claims from `before` and `after` it. Rules:

- A change after an intervention is an **association** at most. It never says that the intervention worked.
- "It worked" is an `explanation`. An analyst must write or review it, and must state the comparison area or other method used.
- Show the same measure for the same period in similar places next to it, when one exists.
- Outcomes that did not improve are shown in the same way as those that did.

This comes after Phase 1.

## 11. Public challenges (ARCH-06, decided 30 December 2026)

Anyone can challenge a claim. A challenge must have the claim ID, a reason, and a supporting source (link or document). A contact address is optional and stored separately.

```sql
create table claim_challenge (
  challenge_id   bigserial primary key,
  claim_id       bigint not null references claim(claim_id),
  reason         text not null,
  source_url     text not null,
  status         text not null check (status in ('open', 'under_review', 'upheld', 'rejected')),
  outcome_reason text,                     -- required when upheld or rejected
  new_claim_id   bigint references claim(claim_id),  -- required when upheld
  reviewed_by    text,
  submitted_at   timestamptz not null,
  decided_at     timestamptz
);
```

- **States.** `open` → `under_review` → `upheld` or `rejected`. An upheld challenge creates a superseding claim (§1). Status changes are append-only.
- **What the public sees.** Every claim shows its number of open challenges. Decided challenges stay visible with their reason, including rejected ones. The text is public only after moderation.
- **Who reviews.** The maintainer, with the topic pack's domain reviewer for questions of method. The person who wrote the claim cannot decide alone. If nobody else is available, the challenge stays open and says so.
- **Time.** First response within 10 working days, decision within 30 days. Late ones are marked late.
- **Abuse limits.** Five challenges per address per day, no personal data in the text, and moderation before display. Repeats of a decided challenge are linked to it.

`POST /corrections` (PLT-06) is the first step. It writes to a review queue only.

## 12. Following a question, and requests for a missing record (PLT-33)

### 12.1 Draft requests (in force)

- The result page offers a draft only when a check says that a record is missing. The draft names the record, the ward and the months. Its text is `record_request` in the topic's `question.yaml`.
- The reader edits the draft and sends it. We do not send it, store it or receive it. The text box is outside any form, and a test checks that typing in it sends nothing.
- In public the draft stays hidden until a person who knows access-to-information requests (PAIA) signs `record_request.reviewed_by`. This is separate from the approval of the explanations.

### 12.2 Contact details of people who follow a question (proposed, not in force)

Nothing in this part is built. It needs a decision by a person who is responsible for POPIA, and a mail service.

- **Basis.** Consent, given for one question and one place. The page says what we send and how to stop.
- **What we keep.** The address, the question, the place, the date of consent and the date of confirmation. No name, no phone number, no IP address.
- **Kept apart.** Contact details live in their own store. They never enter the warehouse, the search log, a request draft or an export. No record links an address to the text of a request.
- **Confirmed first.** We send one message with a confirmation link. An address that is not confirmed within 7 days is deleted.
- **Stopping.** Every message has a link that stops messages without a login. Stopping deletes the address within 24 hours.
- **How long.** After 12 months we ask again. Without an answer in 30 days the address is deleted. If the question is withdrawn, all its addresses are deleted after one last message.
- **Access and mistakes.** A person can ask what we hold and have it corrected or deleted. A leak is reported to the Information Regulator and to the people affected.

Still to decide: who the information officer is, which mail service is used and in which country it stores data, and whether the periods above are right.
