# Project board: tasks by phase

This file lists every task for the project board, grouped by the eight phases of the Execution
Roadmap on the Campaign Strategy board. Each row becomes one card.

## How to use this file

- **One row = one card.** Put the ID in the card title, for example `P2-03: Interview journalists`.
- **IDs never get reused.** `P<phase>-<number>` is a campaign task. `INF-xx` and `PLT-xx` are
  technical work packages that already exist. Their full description and "done when" are in
  [`domains/infrastructure/BLUEPRINT.md`](../../domains/infrastructure/BLUEPRINT.md) and
  [`pi_platform/BLUEPRINT.md`](../../pi_platform/BLUEPRINT.md). Link to them; don't copy them.
- **Labels** say which kind of work it is:
  `org` (structure, governance, legal), `research` (interviews, validation),
  `tech` (code and data), `partnerships`, `funding`, `comms` (public material and documents).
- **Blocked by** lists the tasks that must finish first. A card with open blockers stays in
  *Backlog*.
- **Phases overlap.** Technical work does not wait for a phase to "start". Phase 0 of the code
  (raw → harmonised pipeline for Cape Town service requests) is already done.

Suggested board columns: *Backlog → Ready → In progress → Review → Done*.

---

## Phase 1: Strategic Foundation

**Goal:** agree who we are, how the two organisations relate, and who decides what.
**Exit:** governance decisions written down, and strategy documents consistent and ready to share.

| ID | Task | Labels | Blocked by | Done when |
|---|---|---|---|---|
| P1-01 | Confirm the roles of the two organisations: which one is the public-interest initiative and which one is the commercial company | `org` | — | A one-page note names each organisation, what it does, and what it may not do |
| P1-02 | Decide which organisation owns the code repository, open data and community contributions | `org` | P1-01 | Ownership is written in the note and in the repository README |
| P1-03 | Decide who approves spending, who signs agreements and who handles conflicts of interest | `org` | P1-01 | Named people per role, agreed by all partners |
| P1-04 | Write a conflict-of-interest rule for the commercial company bidding on work from an institution the initiative is investigating | `org` | P1-01 | The rule is added to Section 09, section 04 (separation controls) |
| P1-05 | Set basic financial controls: separate accounts, record keeping, approval steps | `org`, `funding` | P1-03 | Controls listed and in use, even before formal registration |
| P1-06 | Research legal form options (NPO, PBO, company, trust) and their requirements in South Africa | `org` | P1-01 | A short comparison with sources; decision can wait for Phase 4 |
| P1-07 | Fix the evidence links on the Six Areas board so each evidence note points to the right problem | `comms` | — | Each evidence sticky connects to the problem it supports |
| P1-08 | Separate "Human consequences" from the six problem areas on the board | `comms` | — | Board shows six areas and one consequence |
| P1-09 | Use one list of philosophy principles in both the board and Section 04 | `comms` | — | Board and Section 04 list the same principles |
| P1-10 | Answer the Section 04 identity questions using the two-organisation structure | `comms` | P1-01 | Section 04, part 8 has written answers |
| P1-11 | Redraw the broken funding diagram on page 4 of Section 09 | `comms` | — | Diagram labels are readable in the PDF |
| P1-12 | Set up the shared project board and invite all partners | `org` | — | Every partner can see and move cards |

---

## Phase 2: Research & Validation

**Goal:** check that the problem and the first question matter to the people we want to serve.
**Exit:** interview notes, a needs brief and a shortlist of priority questions.

| ID | Task | Labels | Blocked by | Done when |
|---|---|---|---|---|
| P2-01 | Write an interview guide and a consent statement | `research` | — | Guide covers needs, current information sources and trust; consent text is plain language |
| P2-02 | Run the full Cape Town water data backfill (January 2023 to now) so interviews can use real numbers | `tech` | — | All months loaded to harmonised tables; run logged in `audit.transform_run` |
| P2-03 | Prepare a one-page sample: "water reports in your ward last year", for a few wards | `tech`, `research` | P2-02 | Printable page with counts and the caveat that reports are not outages; for interviews only, not public |
| P2-04 | Interview at least 5 journalists | `research` | P2-01 | Notes stored; key needs summarised |
| P2-05 | Interview at least 3 ward committees or councillors | `research` | P2-01 | Notes stored; key needs summarised |
| P2-06 | Interview residents in at least 3 different wards, including an informal settlement | `research` | P2-01 | Notes stored; key needs summarised |
| P2-07 | Interview civil society and research organisations working on water or local government | `research` | P2-01 | Notes stored; key needs summarised |
| P2-08 | Validate the institutional problems with officials or researchers (record keeping, paper records, systems) | `research` | P2-01 | Notes confirm, correct or reject each of the six problem areas |
| P2-09 | Ask the City of Cape Town to confirm in writing that its service-request data may be reused, and the attribution wording | `org`, `tech` | — | Written reply saved; licence status updated in the source registry |
| P2-10 | Write the needs brief from all interviews | `research` | P2-04 to P2-08 | Brief lists the top needs, quotes and what surprised us |
| P2-11 | Shortlist priority public-interest questions | `research` | P2-10 | Up to 5 questions, each with who asked for it and whether data exists |
| P2-12 | Validate the youth problem hypotheses in Section 07 with students and graduates | `research` | P2-01 | Notes confirm or correct each hypothesis |

---

## Phase 3: Pilot Design

**Goal:** choose one bounded pilot and define it well enough to cost, fund and build.
**Exit:** a signed-off pilot brief. Cape Town water ward reliability is the leading candidate.

| ID | Task | Labels | Blocked by | Done when |
|---|---|---|---|---|
| P3-01 | Choose the pilot from the shortlist | `org`, `research` | P2-11 | Decision recorded with reasons |
| P3-02 | Write the pilot brief: question, data sources, method, outputs, users, risks, success measures | `research`, `tech` | P3-01 | One to two pages, agreed by all partners |
| P3-03 | Decide the population source for per-1,000 rates (WorldPop or Stats SA estimates) | `tech` | — | Decision recorded in `domains/infrastructure/question.yaml`; unblocks PLT-02 |
| P3-04 | INF-01: Add informal-settlement water group and reporting-intensity measure to the spec | `tech` | — | See infrastructure blueprint |
| P3-05 | INF-11: Write the public methods page with a source-bias section | `tech`, `comms` | — | See infrastructure blueprint |
| P3-06 | Write the risk register for the pilot (data, privacy, reputation, misuse) | `org`, `research` | P3-02 | Each risk has an owner and a mitigation |
| P3-07 | Cost the pilot: setup, running costs, people, partner costs, contingency, upkeep after funding ends | `funding` | P3-02 | Budget follows the six-part approach in Section 09 |
| P3-08 | Decide hosting for the first release | `tech` | — | Decision recorded in `pi_platform/BLUEPRINT.md` |

---

## Phase 4: Mobilisation & Partnerships

**Goal:** get the people, partners and money the pilot needs.
**Exit:** reviewer signed up, first contributors working, pilot funding applied for.

| ID | Task | Labels | Blocked by | Done when |
|---|---|---|---|---|
| P4-01 | Find and sign up a water-services reviewer (first candidate: UCT Future Water Institute) | `partnerships` | P3-02 | Reviewer agrees in writing to review the method gate |
| P4-02 | Approach at least two universities about research collaboration and student participation | `partnerships` | P3-02 | Meeting notes; at least one agreed next step |
| P4-03 | Approach civil society networks for community access and distribution | `partnerships` | P3-02 | At least one organisation agrees to share or test findings |
| P4-04 | Fix the contributor incentives: stipends, recognition and what the certificate means | `org`, `funding` | P1-01 | Written terms that match Section 07 safeguards against unpaid labour |
| P4-05 | Define the legal arrangement for each youth programme type (training, volunteering, fellowship, internship) | `org` | P4-04 | Each type has written terms checked by an adviser |
| P4-06 | Write the contributor onboarding guide (how to pick a card, set up, submit work) | `tech`, `comms` | — | A new contributor can run the tests without help |
| P4-07 | PLT-16: `pi doctor` setup check | `tech` | — | See platform blueprint |
| P4-08 | Turn every open INF and PLT work package into a GitHub issue | `tech` | — | Issues exist with matching IDs |
| P4-09 | Recruit the first youth and technical contributors | `org` | P4-04, P4-05, P4-06 | First group selected through a transparent process |
| P4-10 | Prepare the funding proposal pack (profile, problem and evidence, pilot, budget, governance, safeguards, outcomes, after-funding plan) | `funding` | P3-02, P3-07, P1-03 | Pack matches the Section 09 proposal checklist |
| P4-11 | List aligned funders and their criteria | `funding` | — | Shortlist with deadlines and fit |
| P4-12 | Submit at least one pilot funding application | `funding` | P4-10, P4-11 | Application sent |
| P4-13 | Request in-kind support (cloud credits, software) | `funding`, `partnerships` | P3-08 | At least one request sent |

---

## Phase 5: Pilot Execution

**Goal:** build the pilot: collect, clean, connect, check and analyse the data.
**Exit:** all pilot work packages merged and the method reviewed.

Technical cards: full details are in the two blueprints.

| ID | Task | Labels | Blocked by | Done when |
|---|---|---|---|---|
| PLT-01 | 2021 ward boundaries and 2021 → 2026 crosswalk | `tech` | — | See platform blueprint |
| PLT-02 | Population per ward and H3 cell | `tech` | P3-03 | See platform blueprint |
| PLT-03 | Indicator contract schema and `pi contract-check` | `tech` | — | See platform blueprint |
| PLT-04 | Privacy filter: small-cell suppression | `tech` | — | See platform blueprint |
| PLT-05 | Claims store v1 | `tech` | — | See platform blueprint |
| PLT-08 | Schema-change alert for ArcGIS sources | `tech` | — | See platform blueprint |
| PLT-09 | Licence allowlist at publish time | `tech` | — | See platform blueprint |
| PLT-10 | Methods lint | `tech` | — | See platform blueprint |
| PLT-11 | Mart column allowlist | `tech` | — | See platform blueprint |
| INF-02 | Complaint code → measure group seed | `tech` | INF-01 | See infrastructure blueprint |
| INF-03 | `m_water_fault_reports` | `tech` | INF-02 | See infrastructure blueprint |
| INF-04 | `m_reporting_intensity` | `tech` | INF-02 | See infrastructure blueprint |
| INF-05 | Rates per 1,000 residents | `tech` | INF-03, INF-04, PLT-02 | See infrastructure blueprint |
| INF-06 | 12-month trend with intervals | `tech` | INF-05 | See infrastructure blueprint |
| INF-07 | `m_time_to_complete` (experimental) | `tech` | INF-03 | See infrastructure blueprint |
| INF-08 | Apply suppression to every public mart | `tech` | INF-03, PLT-04 | See infrastructure blueprint |
| INF-09 | `water_fault_reports` v1 contract | `tech` | INF-05, PLT-03 | See infrastructure blueprint |
| INF-10 | Observation claims from the marts | `tech` | INF-05, PLT-05 | See infrastructure blueprint |
| INF-12 | Better test fixtures | `tech` | — | See infrastructure blueprint |
| P5-01 | Put the daily data run on a schedule | `tech` | PLT-08 | Daily run succeeds for 14 days in a row |
| P5-02 | Write the runbook: what to do when a source changes or fails | `tech` | P5-01 | Any maintainer can follow it |
| P5-03 | Analyse the results and write the findings in plain language | `research` | INF-06, INF-07 | Draft findings, each linked to its evidence |
| P5-04 | Method review by the water-services reviewer | `research`, `partnerships` | P4-01, INF-06 | Reviewer signs the method gate in `question.yaml` |
| P5-05 | Pass and sign all five gates (data, method, value, safety, upkeep) | `org`, `tech` | P5-04, P2-09, INF-08 | `uv run pi gates-check --require-pass` passes |
| P5-06 | Record actual costs against the pilot budget | `funding` | P3-07 | Expenditure record kept up to date |

---

## Phase 6: Public Release

**Goal:** make the findings, data and tools public, and share them with the people they affect.
**Exit:** public release live and shared with communities and stakeholders.

| ID | Task | Labels | Blocked by | Done when |
|---|---|---|---|---|
| PLT-06 | Read-only API: indicators, claims, corrections | `tech` | PLT-03, PLT-05 | See platform blueprint |
| PLT-07 | Web shell | `tech` | PLT-06 | See platform blueprint |
| INF-13 | Ward page: funnel plot, trend, caveats | `tech` | INF-06, PLT-06, PLT-07 | See infrastructure blueprint |
| P6-01 | Tag a private release and test it with 5 journalists and 3 ward committees | `tech`, `research` | INF-13, P5-05 | Feedback recorded and acted on |
| P6-02 | Publish the findings with their sources and the methods page | `comms` | P6-01 | Live and linked from the ward pages |
| P6-03 | Release CSV exports and dataset documentation | `tech` | P6-01 | Downloads work and carry licence and attribution |
| P6-04 | Write the launch messages in the Section 04 tone of voice | `comms` | P6-01 | Messages checked against the product rules (no "outages", no ranking, no causes) |
| P6-05 | Brief the City of Cape Town before launch | `partnerships` | P6-01 | Briefing held; their response recorded |
| P6-06 | Share findings with ward committees, community organisations and media | `comms`, `partnerships` | P6-02 | List of who received it and how |
| P6-07 | Publish a short public summary of funding and spending | `funding`, `comms` | P5-06 | Summary published without sensitive personal data |

---

## Phase 7: Evaluation & Improvement

**Goal:** learn what worked and what to change before going further.
**Exit:** an evaluation report and a decision: expand, or loop back to Phase 3.

| ID | Task | Labels | Blocked by | Done when |
|---|---|---|---|---|
| P7-01 | Turn on the corrections review queue so the public can report errors | `tech` | PLT-06 | Corrections arrive, get reviewed and get answered |
| P7-02 | Measure public use (visits, downloads, citations, media use) | `tech`, `research` | P6-02 | Usage report for the first 3 months |
| P7-03 | Collect feedback from users, partners and contributors | `research` | P6-06 | Feedback summarised |
| P7-04 | Review the method, costs and limits of the pilot | `research`, `funding` | P7-02, P7-03 | Written review, including actual vs planned cost |
| P7-05 | Measure the youth programme against Section 07 outcomes | `research` | P4-09 | Participation, completion and progression figures |
| P7-06 | Write the pilot report and lessons learned | `comms` | P7-04 | Report shared with partners and funders |
| P7-07 | Decision meeting: ready to expand? | `org` | P7-06 | "Yes" goes to Phase 8; "Not yet" goes back to Phase 3 with listed changes |

---

## Phase 8: Expansion & Replication

**Goal:** repeat the method on a new question or place. Only starts after a "yes" in P7-07.
**Exit:** the second slice planned with the same phases.

| ID | Task | Labels | Blocked by | Done when |
|---|---|---|---|---|
| INF-14 | Sanitation v1.1 on the same pipeline | `tech` | INF-05 | See infrastructure blueprint |
| P8-01 | Choose the next slice (second Cape Town product, such as ClearSkies, or a second metro) | `org`, `research` | P7-07 | Decision recorded with reasons |
| P8-02 | Write the blueprint for the next slice from the template | `tech` | P8-01 | Blueprint follows `docs/templates/blueprint.md` |
| P8-03 | Write the Participation Strategy (Section 06) from what the pilot taught us | `comms`, `research` | P7-06 | Section 06 drafted |
| P8-04 | Write the Institutional Partnerships strategy (Section 08) | `comms`, `partnerships` | P7-06 | Section 08 drafted |
| P8-05 | Apply for multi-year funding | `funding` | P7-06 | At least one application sent |
| P8-06 | Annual sustainability review: reserves, recurring costs, funding concentration | `funding`, `org` | P7-04 | Review written; continuity plan updated |
