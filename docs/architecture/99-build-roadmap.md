# 99 — Build Roadmap

Order is driven by the dependency graph in `00-system-architecture.md` §6: shared services first, producers next, consumers last.

## Phase 0 — Foundation skeleton (weeks 1–4)

- Repo layout, Dagster + dbt-duckdb running locally, MinIO raw zone.
- Source registry schema + loader; 3 connectors: `file_drop`, `arcgis_rest`/`ckan`, `osm`.
- Geography: boundary registry with one boundary set + vintage, H3 utilities, population grid.
- Provenance columns + `transform_run` table.
- Pandera + dbt test harness in CI on fixtures.
- `question.yaml` + `gates-check` CI job.

Exit: one source flows raw → staged → harmonised with lineage, on CI.

**Status (6 Dec 2026): exit met locally.** Built: registry (2 sources), `arcgis_rest` + `file_drop` connectors (keyset paging, incremental watermark), raw writer with manifests, staging with Pandera + quarantine, dbt-duckdb harmonised models (`harm_geo_boundary`, `harm_service_request`) with H3 res 8, `audit.transform_run`, gates-check, Dagster asset graph + daily schedule, CI workflow, 10 tests on real-data fixtures. Not yet: `osm` connector (not needed for the water slice), population grid (source decision open), MinIO (raw writer uses fsspec, so `s3://` works once a bucket exists), CI run on GitHub (no remote yet). Package folder is `pi_platform/`, not `platform/`, to avoid hiding Python's `platform` module.

## Phase 1 — Cape Town coverage seed (weeks 5–14)

Reframed 19 Dec 2026 by the search-first decision (`00` §1.1, [#37](https://github.com/ContinuityStudio/Public-Intelligence/issues/37)). Search is not a tool for one problem, so the first goal is to collect and connect enough Cape Town data for search to answer a few topics well. Depth beats breadth. The pilot stays locked to the City of Cape Town.

### 1.0 Backbone (needed before any topic works)

- **Gazetteer v0** (`01` §5.6): wards, suburbs, municipality, common aliases and spellings.
- **Time dimension:** already in the harmonised zone.
- **Base population:** ward level (source decision open in `docs/tasks/p3-03`; PLT-02).
- **Topic taxonomy v0** (`01` §5.7): built from the topic packs.
- **Knowledge graph schema v0** (`01` §5.8): generated nodes and edges from the registry, harmonised zone, marts and claims.
- **Claims store v1** with epistemic status (`03` §6).

### 1.1 Seed topics (3–5)

Chosen because open data exists and the topics share place and time keys, so the graph connects them:

| Topic | Why | Status |
|---|---|---|
| Water and sanitation | Anchor. ArcGIS connector and schema-change alert (PLT-08) exist. Detail below. | In progress |
| Service requests | Cut across every topic. Profiled in `docs/research/cct-service-requests-profile.md`. | Data registered |
| Municipal spending | Links money to outcomes (from the 04 civic spending topic pack). | To scope |
| Electricity | High public interest. | To scope |

A topic counts as done for Phase 1 when it meets the coverage bar in `03` §6.1.

### 1.2 Search v0

- Query interpretation (touchpoint G) and graph walk (touchpoint F) over the seed topics, with the gold query set (`02` §6).
- Result page with the evidence chain, epistemic status and one audience lens; other lenses after the lens-parity test passes (`03` §8).
- *Not covered yet* page and `coverage_request` logging (`03` §6.2).
- Candidate source store and verification queue (`01` §1.1). Source discovery (touchpoint H) only after the live-fetch policy is decided (`00` §8).

Exit: a private release where a Cape Town resident, journalist, councillor or researcher can search the seed topics and see verified evidence with its source chain, and where every other query gets a useful *not covered yet* page.

### 1.3 Anchor topic: water (detail)

Water was decided as the first slice on 6 Dec 2026, replacing ClearSkies. It is now the anchor topic of the coverage seed.

Why Infrastructure first:
- Cape Town publishes ~3.34M C3 service requests (Jan 2023 to now) as a live ArcGIS layer, with ward, complaint type, created and completed dates. Verified 6 Dec 2026.
- High public interest. No routing needed.
- Exercises geo (ward + H3), the claims store and coverage-gap display, which are the hardest shared pieces.
- ClearSkies carried three open risks at once: patchy SAAQIS stations, a fragile emissions portal and no science reviewer.

Build: `arcgis_rest` connector for the service-request layer, complaint-type taxonomy (water subset), `m_water_fault_reports` and `m_time_to_complete` marts by ward and H3, claims store v1, FastAPI + tiles, minimal mobile-first web map.

Boundary: service requests measure *reported faults*, not outages. Reporting rates differ between areas, so every view shows reports per 1,000 people next to the caveat. Planned-maintenance notices are a later add-on.

Exit for the water topic: meets the coverage bar, with methods, exports and claims.

## Phase 1b — ClearSkies MVP (moved, after Phase 1)

Unchanged scope. Starts once a science reviewer is found and SAAQIS/OpenAQ coverage for Cape Town is confirmed.

## Phase 2 — AI layer v1 (weeks 8–14, overlaps)

- `ai/client.py` wrapper with call log.
- Touchpoints G (query interpretation) and F (graph walk) for search v0, with eval gates. These move here from Phase 6 because search is now the main entry point.
- Touchpoint A extraction for compliance PDFs (ClearSkies) with quote verification.
- Touchpoint E narrative + validator, hard-gated in CI with a golden set.
- Eval runner in CI.

From Phase 3 on, each "MVP" below means a topic pack that meets the coverage bar (`03` §6.1) and joins search. Order may change based on `coverage_request` counts from Phase 1.

## Phase 3 — Routing + access products (weeks 12–22)

- Travel-time service (r5py + GTFS), matrices cached per release.
- 07 Healthcare MVP, then 10 Food MVP (both reuse matrices).
- ClearSkies consumes 07 clinics contract.

## Phase 4 — Document-heavy products (weeks 18–30)

- 04 Civic MVP (OCDS + budgets, AI extraction).
- 05 Infrastructure v2: add interruption-notice extraction, consume 04 capital spend.
- 12 ClearSkies MVP, if not already started as Phase 1b (needs science reviewer).

## Phase 5 — Education + labour (weeks 24–36)

- 09 Education MVP.
- Shared job-advert ingestion, 08 Economic MVP.
- 18 Curriculum MVP with competency taxonomy and review workflow.

## Phase 6 — Housing + Social Vulnerability (weeks 30–42)

- 06 Housing MVP.
- 11 Social Vulnerability overlap view once ≥ 3 contracts exist.
- Question agent (touchpoint F) extended to the semantic layer across all topic packs (graph walk ships in Phase 2).

## Cross-cutting from Phase 1 onward

- Corrections endpoint and review queue.
- Release workflow with gates.
- Licence allowlist check at publish.

## First decisions to make

1. ~~Jurisdiction (country + first municipality/metro).~~ Decided: South Africa, City of Cape Town (6 Dec 2026).
2. Hosting (single cloud VM + managed Postgres is enough until Phase 3).
3. Domain reviewers for ClearSkies (environmental science) and the evidence/narrative rules.
4. ~~Entry point.~~ Decided: search-first, products become topic packs (19 Dec 2026, #37). Follow-up decisions are listed in `00` §8: name, verification capacity, live-fetch policy, graph curation, default lens, gazetteer authority, search evaluation.
