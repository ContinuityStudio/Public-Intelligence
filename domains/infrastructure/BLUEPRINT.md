# 05 Infrastructure: blueprint

> How often do residents in each City of Cape Town ward report water supply failures and pipe
> leaks, how is that changing, and how quickly are those reports closed?
>
> In plain words: is water in my ward less reliable than elsewhere in Cape Town, is it getting
> better or worse, and how fast does the City close the reports?

| | |
|---|---|
| Status | Research ✔ · Plan ✔ · Code: partial (raw → harmonised runs) · Release: none |
| Readiness tier | **Ready**: you can write code today |
| Plan | [`docs/products/05-infrastructure/plan.md`](../../docs/products/05-infrastructure/plan.md) |
| Research | [`docs/products/05-infrastructure/research.md`](../../docs/products/05-infrastructure/research.md) |
| Data profile | [`docs/research/cct-service-requests-profile.md`](../../docs/research/cct-service-requests-profile.md) |
| Question and gates | [`question.yaml`](question.yaml) |
| Maintainer | Wanted |
| Domain reviewer | Wanted: a water-services expert to sign the method gate |

This is the first product in the programme. Its job is twofold: to be useful to Cape Town
residents, and to prove the shared platform end to end. Every other product will copy its
patterns, so care here pays off more than anywhere else.

## 1. What we are building first

A ward page for Cape Town water. For each ward it shows:

- water fault reports per 1,000 residents, by month, split into separate groups: supply failure,
  network leak, water quality and informal-settlement water;
- a 12-month trend with uncertainty bands;
- a "reporting intensity" baseline, meaning all non-infrastructure requests per 1,000 residents,
  so readers can tell a ward that reports a lot of everything from one that reports a lot of
  water faults;
- an **experimental** share of reports closed within 1, 3 and 7 days;
- the caveats from `question.yaml`, every time.

Wards appear in a funnel plot ("above, within or below the expected range"). Never in a ranked list.

**Left out of the first version:** electricity (Eskom supplies part of the metro and the City's
data does not see it), sanitation on the pages (the counts exist since INF-14), maps of individual
points, interruption notices, and any AI-written text.

## 2. Gates

| Gate | Status | Blocked by |
|---|---|---|
| Data | Pending | Population denominator not chosen (PLT-02); 2021 ward boundaries not registered (PLT-01); City reuse terms not confirmed in writing |
| Method | Pending | No water-services reviewer; informal-settlement codes and reporting-intensity baseline not yet in the spec (INF-01) |
| Value | Pending (research says provisional pass) | Needs confirmation from journalists and ward committees |
| Safety | Pending | Suppression and aggregation rules must be built (INF-08, PLT-04) |
| Upkeep | Pending | Schema-change alert not built (PLT-08) |

## 3. Depends on

| Needs | From | Status |
|---|---|---|
| Source registry, `arcgis_rest` connector, raw zone, staging | Platform | ✔ Built |
| `harm_service_request` (deduplicated, ward from point, H3 res 8) | `transform/models/harmonised/` | ✔ Built |
| 2026 ward boundaries | Registry `cct_wards_2026` | ✔ Built |
| 2021 ward boundaries plus a 2021 → 2026 crosswalk | PLT-01 | Open |
| Ward population (WorldPop, calibrated to Stats SA) | PLT-02 | Open, decision pending |
| Indicator contract schema and checker | PLT-03 | Open |
| Small-cell suppression | PLT-04 | Open |
| Claims store v1 | PLT-05 | Open |
| API and web shell | PLT-06, PLT-07 | Open |
| Schema-change alert | PLT-08 | Open |

## 4. Publishes

| Contract | Version | Consumed by | Status |
|---|---|---|---|
| `water_fault_reports` (ward × month × group, per 1,000) | v1 | 11 Social Vulnerability, 12 ClearSkies | Draft; published when the gates are signed |
| `sanitation_fault_reports` (ward × month × group, per 1,000) | v1 | — | Draft; not in the topic taxonomy or on a page yet |
| `service_reliability_index` | — | 11 | Later. The plan says no combined score; this will be a set of separate measures |

## 5. Where the code goes

```
domains/infrastructure/
  BLUEPRINT.md              ✔ this file
  question.yaml             ✔ question, measures, rules, five gates
  methods.md                  public method notes, with "## Source bias" per source (INF-11)
  contracts/
    water_fault_reports.v1.yaml   (INF-09)
transform/
  seeds/
    service_prefix.csv      ✔ prefix → service
    c3_water_measure_group.csv    complaint code → measure group (INF-02)
  models/harmonised/        ✔ shared, owned by the platform
  models/infrastructure/      this product's marts (INF-03 to INF-07)
pi_platform/registry/sources/
  cct_service_requests.yaml ✔
  cct_wards_2026.yaml       ✔
tests/
  fixtures/arcgis/          ✔ small real extracts (extend in INF-12)
```

Product marts go in `transform/models/infrastructure/` with the prefix `m_`. Products never read
another product's marts. They read published contracts only.

## 6. Work packages

| ID | Title | Skill | Size | Blocked by | Status |
|---|---|---|---|---|---|
| [INF-01](https://github.com/ContinuityStudio/Public-Intelligence/issues/20) | Add informal-settlement water group and reporting-intensity measure to `question.yaml` | `data-research`, `domain-review` | S | — | Done |
| [INF-02](https://github.com/ContinuityStudio/Public-Intelligence/issues/21) ⭐ | Complaint code → measure group seed, with tests | `dbt` | S | INF-01 | Done |
| [INF-03](https://github.com/ContinuityStudio/Public-Intelligence/issues/22) | `m_water_fault_reports`: counts by ward, month and group | `dbt` | M | INF-02 | Done |
| [INF-04](https://github.com/ContinuityStudio/Public-Intelligence/issues/23) | `m_reporting_intensity`: all non-infrastructure requests by ward and month | `dbt` | M | INF-02 | Done |
| [INF-05](https://github.com/ContinuityStudio/Public-Intelligence/issues/24) | Rates per 1,000 residents | `dbt` | S | INF-03, INF-04, PLT-02 | Done |
| [INF-06](https://github.com/ContinuityStudio/Public-Intelligence/issues/25) | 12-month trend with intervals | `python`, `dbt` | M | INF-05 | Done |
| [INF-07](https://github.com/ContinuityStudio/Public-Intelligence/issues/26) ⭐ | `m_time_to_complete` (experimental) | `dbt` | S | INF-03 | Done |
| [INF-08](https://github.com/ContinuityStudio/Public-Intelligence/issues/27) | Apply suppression to every public mart | `dbt` | S | INF-03, PLT-04 | Done |
| [INF-09](https://github.com/ContinuityStudio/Public-Intelligence/issues/28) | `water_fault_reports` v1 contract | `python`, `docs` | S | INF-05, PLT-03 | Done |
| [INF-10](https://github.com/ContinuityStudio/Public-Intelligence/issues/29) | Observation claims from the marts | `python` | M | INF-05, PLT-05 | Done |
| [INF-11](https://github.com/ContinuityStudio/Public-Intelligence/issues/30) ⭐ | `methods.md` with source-bias section | `docs` | S | — | Done |
| [INF-12](https://github.com/ContinuityStudio/Public-Intelligence/issues/31) ⭐ | Extend fixtures: several months, `WINF` codes, a provisional month | `python` | S | — | Done |
| [INF-13](https://github.com/ContinuityStudio/Public-Intelligence/issues/32) | Ward water section: ward comparison, trend, caveats | `frontend` | L | INF-06, PLT-06, PLT-07 | Done |
| [INF-14](https://github.com/ContinuityStudio/Public-Intelligence/issues/33) | Sanitation v1.1: `SEW` and `SINF` groups on the same pipeline | `dbt`, `data-research` | M | INF-05 | Done |
| [INF-15](https://github.com/ContinuityStudio/Public-Intelligence/issues/97) | Contracts for the trend, reporting-intensity and time-to-complete tables | `python`, `docs` | M | — | Done |
| [INF-16](https://github.com/ContinuityStudio/Public-Intelligence/issues/98) | Expected range for monthly water reports | `python`, `dbt` | L | — | Done |
| [INF-17](https://github.com/ContinuityStudio/Public-Intelligence/issues/99) | Water reports by small area (H3 resolution 8), with suppression | `dbt`, `geo` | L | — | Done |
| [INF-18](https://github.com/ContinuityStudio/Public-Intelligence/issues/104) | "Standing out now": wards and topics with unusual reporting | `python`, `dbt` | M | INF-16, PLT-25 | Done |
| [INF-19](https://github.com/ContinuityStudio/Public-Intelligence/issues/105) | "What could explain it?": tests and verdict rules | `python`, `domain-review` | L | INF-16, INF-17 | Done |
| [INF-20](https://github.com/ContinuityStudio/Public-Intelligence/issues/111) | Result page: small-area map and month-by-type chart | `frontend` | M | PLT-36, PLT-34 | Done |
| [INF-21](https://github.com/ContinuityStudio/Public-Intelligence/issues/112) | Result page: possible explanations, timeline and missing records | `frontend` | M | PLT-36 | Done |

### INF-01: Update the spec with the research findings

- **Goal:** add an `informal_settlement_water` group (`WINF:` codes plus standpipe and tap codes),
  and add a `reporting_intensity` measure, to `question.yaml`.
- **Touches:** `domains/infrastructure/question.yaml`.
- **Done when:** the exact complaint-code strings are listed, each one checked against the live
  layer (give the query and the date checked in the PR). `uv run pi gates-check` still passes.
  A maintainer approves the PR. This file is a governance record.
- **Notes:** research §6 step 2, §11 changes 1–2. Leaving these codes out silently removes
  informal-settlement faults from the measure.

### INF-02 ⭐: Complaint code → measure group seed

- **Goal:** one seed row per C3 complaint code that counts, mapped to its group. Codes not in the
  seed are excluded on purpose, as `question.yaml` explains.
- **Touches:** `transform/seeds/c3_water_measure_group.csv`, a schema YAML next to it.
- **Done when:** the seed's codes match `question.yaml` `measures_groups` exactly. Add a test that
  fails if the two drift apart. `accepted_values` covers the group column.
  `cd transform && uv run dbt build --profiles-dir .` passes.

### INF-03: `m_water_fault_reports`

- **Goal:** distinct notifications per ward × month × group, from `harm_service_request`.
- **Columns:** `ward_2026`, `month`, `measure_group`, `reports`, `reports_with_coords_share`,
  `repeat_share` (reports that share a ward, day and code with another report), `is_provisional`
  (month ends less than `settled_after_months` before the latest data), plus the lineage columns
  `_source_ids`, `_raw_paths` and `_transform_run_id`.
- **Unit rule:** use `ward_2026_from_point`. Count reports with no point and no usable ward as
  `unknown`. Never drop them.
- **Done when:** dbt tests pass: unique key, not-null lineage, `reports >= 0`, and the sum of
  reports equals the count of matching rows in the harmonised table.

### INF-04: `m_reporting_intensity`

- **Goal:** all requests per ward × month that are **not** water, sanitation or electricity
  infrastructure (for example refuse, street lights, billing). This is a proxy for how much a
  ward reports in general.
- **Done when:** the list of excluded prefixes is in a seed, not hard-coded, and has tests like
  INF-03.
- **Notes:** research §6 step 4. Label it "proxy" wherever it is shown.

### INF-05: Rates per 1,000 residents

- **Goal:** join ward population from PLT-02 and add `per_1000` to INF-03 and INF-04.
- **Done when:** a test checks the rate against a hand-worked fixture example. Wards with
  unknown population give a null rate, not zero.

### INF-06: 12-month trend with intervals

- **Goal:** compare the last 12 settled months with the 12 before. Give 90% Poisson or
  empirical-Bayes intervals. Mark a change only when the intervals do not overlap and the ward
  has at least 30 reports in each period.
- **Done when:** the method is a pure function with unit tests on known inputs. The thresholds
  live in `question.yaml`, not in code. The method reviewer must approve the choice of interval
  before the method gate can pass.

### INF-07 ⭐: `m_time_to_complete` (experimental)

- **Goal:** share of reports closed within 1, 3 and 7 days, by ward and month.
- **Rule:** only for months where at least 90% of reports have a completion date. Other months
  are null with a reason column.
- **Done when:** dbt tests pass. The mart carries a `status = 'experimental'` column.

### INF-08: Suppression

- **Goal:** every mart that can be served publicly hides cells with fewer than 5 reports, using
  the shared privacy filter.
- **Done when:** a test proves that no public row has `0 < reports < 5`.

### INF-09: `water_fault_reports` v1 contract

- **Goal:** write the contract YAML (table, unit, area, period, definition, confidence, licence,
  version) in the format PLT-03 defines.
- **Done when:** `pi contract-check` passes in CI.

### INF-10: Observation claims

- **Goal:** create observation claims from the marts, using only the templates in
  `claims_allowed`. Each claim links to its mart rows and lineage.
- **Done when:** a test rejects any template that is not in `claims_allowed`. Every claim has at
  least one evidence row. No association or explanation claims are created by code.

### INF-11 ⭐: `methods.md`

- **Goal:** the public method page. It covers the measure groups, the unit, the denominator,
  settled months, suppression, and one `## Source bias` section per source.
- **Done when:** a reader with no data background understands why a low rate does not mean good
  service. Plain language. Link every number to the research report.

### INF-12 ⭐: Better fixtures

- **Goal:** extend `tests/fixtures/arcgis/` so tests cover several months (needed for the trend
  test), `WINF` codes, and one provisional month.
- **Done when:** fixtures stay small (under 200 rows), come from the live open layer (note the
  query and date in `tests/fixtures/README.md`), and contain no free-text field values.

### INF-13: Ward water section

- **Goal:** the water section of a ward's search result page (`00` §1.1): position among all wards (a dot plot in ward order, with
  likely ranges), trend chart with provisional months dotted, the reporting-intensity baseline, caveats, and links to source and method.
- **Done when:** the page weighs under 500 KB on first load, works without a map, prints on one
  A4 page, and shows every caveat in `question.yaml`.

### INF-14: Sanitation v1.1

- **Goal:** count sanitation faults per ward, month and group, and per 1,000 residents, with the same rules
  as water. The rules live once, in `transform/macros/fault_reports.sql`.
- **Groups:** `sewer_fault` (the City's network) and `informal_settlement_sanitation` (shared toilets and
  their sewers). The codes and the reasons for leaving others out are in `question.yaml`.
- **Suppression:** counts below 5 are hidden. No total over these counts is published, so none needs a second
  hidden count. Add margins first if a trend or a small-area table is built.
- **Not included:** trend, expected range, small areas, claims and pages. The topic taxonomy does not link
  the contract, so search and coverage do not use it.
- **Done when:** the seed matches `question.yaml`, no code counts as both water and sanitation, the totals
  reconcile with the harmonised table, and the draft contract matches the table.

## 7. Rules for this product

From `question.yaml`. PRs that break these are not merged.

- Never say a ward "had more outages". Reports are not outages.
- No causes (pipe age, neglect, politics) unless a human reviewer writes or approves them.
- No ranking or scoring of wards or communities. Use funnel plots and ranges.
- Do not read the post-2025 drop in completion dates as worse performance.
- Never colour a low rate as "good". A low rate can mean under-reporting.
- Publish ward and H3 res-8 aggregates only. Never points. Suppress cells under 5.
- Do not carry the free-text `Notification_type` field or `Work_Center` names into any mart.
- No AI-written text in the first version.

## 8. Data access

| Source | Registry id | Open? | Licence status | Fixture in repo? |
|---|---|---|---|---|
| City of Cape Town C3 service requests | `cct_service_requests` | Yes, ArcGIS API | City terms; no named licence. Written confirmation requested | ✔ |
| City of Cape Town 2026 wards | `cct_wards_2026` | Yes | City terms | ✔ |
| MDB 2021 wards | not yet (PLT-01) | Yes | To check | No |
| WorldPop 100 m population | not yet (PLT-02) | Yes | CC BY 4.0 | No |
| Stats SA ward population estimates 2022 | not yet | Unclear (PDF returned 403) | To check | No |
| EskomSePush | **not allowed** | Paid API | Licence forbids redistribution | **Never** |

## 9. Done when (first version)

- [ ] INF-01 to INF-11 merged.
- [ ] Full backfill from Jan 2023 runs on a schedule, with a schema-change alert.
- [ ] All five gates `pass` and signed in `question.yaml`.
- [ ] City reuse terms confirmed in writing.
- [ ] Shown to 5 journalists and 3 ward committees, and their feedback recorded.
- [ ] Private release tagged, with method page, CSV exports and claims.

## 10. Not for contributors (maintainer tasks)

- Ask the City of Cape Town to confirm reuse and attribution wording, and to explain the
  completion-date drop and the settle time.
- Find and sign up a water-services reviewer (UCT Future Water Institute is the first candidate).
- Run the Phase 1 resident interviews and write the needs brief.
- Sign gates.

## 11. Open questions

See `open_decisions` in [`question.yaml`](question.yaml). Contributors can help research these:

- Where is an official City informal-settlements boundary layer? Only third-party copies have
  been found.
- Can Stats SA ward population estimates for 2022 be downloaded as data, and under what terms?
- When did the City switch reported wards from the 2021 to the 2026 delimitation?
