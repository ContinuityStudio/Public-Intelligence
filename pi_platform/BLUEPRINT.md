# Shared platform: blueprint

> The machinery every product reuses: fetching sources, storing them safely, cleaning them,
> putting them on shared maps and keys, checking them, and serving results with their evidence.
>
> In plain words: the common tools, so no product rebuilds maps, matching or provenance twice.

| | |
|---|---|
| Status | Phase 0 done: one source flows raw → staged → harmonised with lineage, tested in CI |
| Readiness tier | **Ready**: the best place for general developers to start |
| Architecture | [`docs/architecture/00-system-architecture.md`](../docs/architecture/00-system-architecture.md) |
| Shared foundation | [`docs/architecture/01-shared-data-foundation.md`](../docs/architecture/01-shared-data-foundation.md) |
| AI layer | [`docs/architecture/02-ai-integration.md`](../docs/architecture/02-ai-integration.md) |
| Evidence and gates | [`docs/architecture/03-evidence-governance-controls.md`](../docs/architecture/03-evidence-governance-controls.md) |
| South Africa pipeline | [`docs/architecture/04-data-pipeline-za.md`](../docs/architecture/04-data-pipeline-za.md) |
| Roadmap | [`docs/architecture/99-build-roadmap.md`](../docs/architecture/99-build-roadmap.md) |
| Maintainer | Wanted |

**The one rule:** the platform owns mechanics, and products own meaning. Platform code must not
know what a "water fault" is. If a change needs product knowledge, it belongs in `domains/` or in
that product's dbt models.

## 1. What we are building next

Phase 1 of the roadmap is now the **Cape Town coverage seed** (search-first decision,
`00` §1.1; tracking card [#39](https://github.com/ContinuityStudio/Public-Intelligence/issues/39)).
The platform needs two groups of work:

- **Backbone for the first private release:** more boundary vintages, a population denominator,
  indicator contracts, a privacy filter, a claims store with epistemic status, a small API and a
  light web shell for search (PLT-01 to PLT-11).
- **Search:** gazetteer, topic taxonomy, knowledge graph, graph walk, candidate source store,
  coverage check and search API (PLT-17 to PLT-23), plus the first AI touchpoints for search
  (AI-01 to AI-05, led by maintainers, with AI-03 open to anyone).

After that come the pieces that unblock other topics: more connectors and the travel-time service.

**Not now:** the rest of the AI layer (extraction, classification and narrative stay in Phase 2),
entity resolution (needed first by 04 Civic spending), and Postgres serving (DuckDB is enough
until Phase 3; graph and candidate tables start in DuckDB).

## 2. What exists today

| Piece | Where | Notes |
|---|---|---|
| Source registry | `pi_platform/registry/` | YAML entries, Pydantic schema. Unknown licence is rejected |
| Connectors | `pi_platform/connectors/` | `arcgis_rest` (keyset paging, incremental watermark), `ckan`, `ocds`, `osm` (from the inbox), `file_drop` |
| Raw zone | `pi_platform/storage/raw.py` | Exact bytes named by SHA-256, plus `manifest.json`. Any fsspec URL |
| Staging | `pi_platform/staging/` | Rename, cast, lineage columns, Pandera check, quarantine on failure |
| Harmonised models | `transform/models/harmonised/` | `harm_geo_boundary`, `harm_service_request` (dedup, ward from point, H3 res 8) |
| Provenance | `pi_platform/provenance/runs.py` | `audit.transform_run` row per staging run and dbt model |
| Gates check | `pi_platform/gates/check.py` | Reads every `domains/*/question.yaml`; `--require-pass` blocks release tags |
| Orchestration | `pi_platform/orchestration/definitions.py` | Dagster assets plus a daily schedule |
| CLI | `pi_platform/cli.py` | `pi registry-check / fetch / stage / run / gates-check` |
| CI | `.github/workflows/ci.yml` | Lint, registry, gates report, Dagster validate, tests on fixtures |

## 3. Who depends on what

| Work package | Unblocks |
|---|---|
| PLT-01 Boundary vintages | 05, and every ward-level product |
| PLT-02 Population | 05 rates; 07, 08, 10, 12 later |
| PLT-03 Contracts | Every product's "publishes" section; 11 cannot start without it |
| PLT-04 Privacy filter | Every public release |
| PLT-05 Claims store | Every public release |
| PLT-06, PLT-07 API and web | Every product's pages |
| PLT-12 `osm` connector | 07 Healthcare, 10 Food, 12 ClearSkies |
| PLT-13 `ckan` / `ocds` connectors | 04 Civic spending, 09 Education |
| PLT-14 Travel-time service | 07 Healthcare, 08 Economic, 10 Food |
| PLT-17 Gazetteer, PLT-18 Taxonomy | Query interpretation (AI-02), knowledge graph (PLT-19) |
| PLT-19 Graph, PLT-20 Walk | Question agent (AI-04), search API (PLT-23), coverage check (PLT-22) |
| PLT-21 Candidate store | Source discovery (AI-05) |
| PLT-23 Search API | Web shell (PLT-07) |

## 4. Where the code goes

```
pi_platform/
  registry/      ✔ source registry schema, loader, sources/*.yaml
  connectors/    ✔ one module per access pattern (not per dataset)
  storage/       ✔ raw-zone writer
  staging/       ✔ raw → staged
  validation/    ✔ shared Pandera schemas
  provenance/    ✔ transform_run
  gates/         ✔ gates-check
  orchestration/ ✔ Dagster definitions
  geo/             boundary vintages, crosswalks, population (PLT-01, PLT-02)
  contracts/       contract schema and checker (PLT-03)
  privacy/         suppression, location coarsening (PLT-04)
  claims/          claims store (PLT-05)
  routing/         travel times (PLT-14)
  gazetteer/       places and aliases (PLT-17)
  taxonomy/        topic taxonomy (PLT-18)
  graph/           knowledge graph and walk (PLT-19, PLT-20)
  candidates/      candidate source store (PLT-21)
  coverage/        coverage check and requests (PLT-22)
ai/
  client.py        Claude API wrapper and call log (AI-01)
  query/           query interpretation (AI-02)
  agent/           question agent (AI-04)
  discovery/       source discovery (AI-05)
  evals/           gold sets, including Cape Town queries (AI-03)
serving/
  api/             FastAPI (PLT-06)
apps/
  web/             web shell (PLT-07)
transform/
  models/harmonised/  ✔ shared harmonised models
```

## 5. Work packages

| ID | Title | Skill | Size | Blocked by | Status |
|---|---|---|---|---|---|
| [PLT-01](https://github.com/ContinuityStudio/Public-Intelligence/issues/4) | 2021 ward boundaries and a 2021 → 2026 crosswalk | `geo`, `dbt` | M | — | Open |
| [PLT-02](https://github.com/ContinuityStudio/Public-Intelligence/issues/5) | Population per ward and H3 cell from WorldPop | `geo`, `python` | L | Decision: denominator source | Done |
| [PLT-03](https://github.com/ContinuityStudio/Public-Intelligence/issues/6) | Indicator contract schema and `pi contract-check` | `python` | M | — | Done |
| [PLT-04](https://github.com/ContinuityStudio/Public-Intelligence/issues/7) | Privacy filter: small-cell suppression | `python`, `dbt` | M | — | Done |
| [PLT-05](https://github.com/ContinuityStudio/Public-Intelligence/issues/8) | Claims store v1 | `python` | L | — | Done |
| [PLT-06](https://github.com/ContinuityStudio/Public-Intelligence/issues/9) | Read-only API: indicators, claims, corrections | `python` | L | PLT-03, PLT-05 | Done |
| [PLT-07](https://github.com/ContinuityStudio/Public-Intelligence/issues/10) | Web shell: static, light, printable | `frontend` | L | PLT-06 | Done |
| [PLT-08](https://github.com/ContinuityStudio/Public-Intelligence/issues/11) ⭐ | Schema-change alert for ArcGIS sources | `python` | S | — | Done |
| [PLT-09](https://github.com/ContinuityStudio/Public-Intelligence/issues/12) ⭐ | Licence allowlist at publish time | `python` | S | — | Done |
| [PLT-10](https://github.com/ContinuityStudio/Public-Intelligence/issues/13) ⭐ | `methods.md` lint: one source-bias section per source | `python` | S | — | Done |
| [PLT-11](https://github.com/ContinuityStudio/Public-Intelligence/issues/14) | Mart column allowlist (data minimisation) | `python`, `dbt` | M | — | Done |
| [PLT-12](https://github.com/ContinuityStudio/Public-Intelligence/issues/15) | `osm` connector (PBF extracts, tag filters) | `python`, `geo` | M | — | Done |
| [PLT-13](https://github.com/ContinuityStudio/Public-Intelligence/issues/16) | `ckan` and `ocds` connectors | `python` | M each | — | Done |
| [PLT-14](https://github.com/ContinuityStudio/Public-Intelligence/issues/17) | Travel-time service (r5py) | `python`, `geo` | L | PLT-02, PLT-12 | Done |
| [PLT-15](https://github.com/ContinuityStudio/Public-Intelligence/issues/18) ⭐ | Local S3 raw zone with MinIO (docker compose) | `python` | S | — | Done |
| [PLT-16](https://github.com/ContinuityStudio/Public-Intelligence/issues/19) ⭐ | Contributor setup check: `pi doctor` | `python` | S | — | Done |

**Search and AI (Phase 1 coverage seed, [#39](https://github.com/ContinuityStudio/Public-Intelligence/issues/39)).** Added 19 Dec 2026 for the search-first direction (`00` §1.1). Decision and topic cards (SEED-xx) are in the roadmap, Phase 1.4.

| ID | Title | Skill | Size | Blocked by | Status |
|---|---|---|---|---|---|
| [PLT-17](https://github.com/ContinuityStudio/Public-Intelligence/issues/46) | Gazetteer v0: wards, suburbs and aliases | `geo`, `python` | M | SEED-04 (suburbs only) | Done |
| [PLT-18](https://github.com/ContinuityStudio/Public-Intelligence/issues/47) | Topic taxonomy v0 | `python` | M | — | Done |
| [PLT-19](https://github.com/ContinuityStudio/Public-Intelligence/issues/51) | Knowledge graph v0: schema and builder | `python`, `dbt` | L | PLT-17, PLT-18 | Done |
| [PLT-20](https://github.com/ContinuityStudio/Public-Intelligence/issues/53) | Graph walk | `python` | M | PLT-19 | Done |
| [PLT-21](https://github.com/ContinuityStudio/Public-Intelligence/issues/48) | Candidate source store and review CLI | `python` | M | — | Done |
| [PLT-22](https://github.com/ContinuityStudio/Public-Intelligence/issues/54) | Coverage check and coverage requests | `python` | M | PLT-05, PLT-18, PLT-19 | Done |
| [PLT-23](https://github.com/ContinuityStudio/Public-Intelligence/issues/57) | Search API and audience-lens parity | `python` | L | PLT-06, PLT-20, PLT-22, AI-02 | Done |
| [AI-01](https://github.com/ContinuityStudio/Public-Intelligence/issues/44) | ai/client.py wrapper with call log | `python` | M | — | Done |
| [AI-02](https://github.com/ContinuityStudio/Public-Intelligence/issues/55) | Query interpretation (touchpoint G) | `python`, `ai` | M | AI-01, AI-03, PLT-17, PLT-18 | Done |
| [AI-03](https://github.com/ContinuityStudio/Public-Intelligence/issues/45) ⭐ | Gold set: Cape Town search queries | `data-research` | M | — | Done |
| [AI-04](https://github.com/ContinuityStudio/Public-Intelligence/issues/56) | Question agent over the graph (touchpoint F) | `python`, `ai` | L | AI-01, PLT-05, PLT-20 | Done |
| [AI-05](https://github.com/ContinuityStudio/Public-Intelligence/issues/58) | Source discovery (touchpoint H) | `python`, `ai` | M | SEED-05, PLT-21, AI-02 | Done |

**Designed screens ([#93](https://github.com/ContinuityStudio/Public-Intelligence/issues/93)).** Added 30 Dec 2026. The screens are in Figma; each card links to its screen and holds its full checklist. The water cards are in [domains/infrastructure/BLUEPRINT.md](../domains/infrastructure/BLUEPRINT.md).

| ID | Title | Skill | Size | Blocked by | Status |
|---|---|---|---|---|---|
| [PLT-24](https://github.com/ContinuityStudio/Public-Intelligence/issues/93) | Build the designed screens: frontend and backend (tracking) | — | — | — | Open |
| [PLT-25](https://github.com/ContinuityStudio/Public-Intelligence/issues/94) | Response shapes and sample data for every screen | `python`, `frontend` | M | — | Done |
| [PLT-26](https://github.com/ContinuityStudio/Public-Intelligence/issues/95) | Web app scaffold, design tokens and base components | `frontend` | L | — | Done |
| [PLT-27](https://github.com/ContinuityStudio/Public-Intelligence/issues/96) | Ward boundaries for the web map | `python`, `geo` | M | — | Done |
| [PLT-28](https://github.com/ContinuityStudio/Public-Intelligence/issues/100) | Connections API: the graph around a finding | `python` | M | PLT-25 | Done |
| [PLT-29](https://github.com/ContinuityStudio/Public-Intelligence/issues/101) | Proof API: records, steps and history behind a claim | `python` | L | PLT-25 | Done |
| [PLT-30](https://github.com/ContinuityStudio/Public-Intelligence/issues/102) | Suggestions API for the search field | `python` | M | PLT-25 | Done |
| [PLT-31](https://github.com/ContinuityStudio/Public-Intelligence/issues/103) | Coverage and topic-request API | `python` | M | PLT-25 | Done |
| [PLT-32](https://github.com/ContinuityStudio/Public-Intelligence/issues/106) | Timeline events: public projects and news near a finding | `python`, `data-research` | L | SEED-01, AI-05 | Done |
| [PLT-33](https://github.com/ContinuityStudio/Public-Intelligence/issues/107) | Follow a question, and draft a request for a missing record | `python`, `legal-review` | L | PLT-31, INF-19 | Draft request built, hidden in public until a PAIA reviewer signs. Following needs a POPIA decision and a mail service |
| [PLT-34](https://github.com/ContinuityStudio/Public-Intelligence/issues/108) | Ward map component | `frontend`, `geo` | M | PLT-26, PLT-27 | Done |
| [PLT-35](https://github.com/ContinuityStudio/Public-Intelligence/issues/109) | Home page and search field | `frontend` | M | PLT-26, PLT-25, PLT-34 | Done |
| [PLT-36](https://github.com/ContinuityStudio/Public-Intelligence/issues/110) | Result page: frame, headline finding and reading view | `frontend` | L | PLT-26, PLT-25 | Done |
| [PLT-37](https://github.com/ContinuityStudio/Public-Intelligence/issues/113) | Explore: map, measures and time slider | `frontend`, `geo` | L | PLT-34, PLT-25 | Done |
| [PLT-38](https://github.com/ContinuityStudio/Public-Intelligence/issues/114) | Connections: how a finding links to places, sources and institutions | `frontend` | L | PLT-26, PLT-25 | Done |
| [PLT-39](https://github.com/ContinuityStudio/Public-Intelligence/issues/115) | Proof screen and mistake report | `frontend` | L | PLT-26, PLT-25 | Done |
| [PLT-40](https://github.com/ContinuityStudio/Public-Intelligence/issues/116) | Screens for when there is no answer | `frontend` | M | PLT-36 | Done |
| [PLT-41](https://github.com/ContinuityStudio/Public-Intelligence/issues/117) | Journalist view, ward comparison and A4 print page | `frontend` | M | PLT-36, #32 | Done |
| [PLT-42](https://github.com/ContinuityStudio/Public-Intelligence/issues/118) | Method, source, corrections, coverage and about pages | `frontend`, `docs` | M | PLT-26 | Done |

### PLT-01: Boundary vintages and crosswalk

- **Goal:** register MDB 2021 wards as a source, load them into `harm_geo_boundary` with
  `vintage = 2021`, and build `geo_crosswalk` (area-weighted, 2021 → 2026).
- **Touches:** `pi_platform/registry/sources/`, `transform/models/harmonised/`, `pi_platform/geo/`.
- **Done when:** both vintages load from fixtures. Crosswalk weights for each 2021 ward sum to 1
  (dbt test). The crosswalk records its method on every row. No join anywhere uses ward *names*.
- **Notes:** the City's ward layer now returns 2026 wards only. 32% of September 2026 points
  disagree with their reported ward (data profile).

### PLT-02: Population per ward and H3 cell

- **Goal:** sum WorldPop 100 m population into 2026 wards and H3 res 8 cells, calibrated to the
  Stats SA City total.
- **Done when:** output is `geo_population(area_type, area_code, vintage, year, population,
  method, source_ids)`. A test checks that ward totals add up to the calibrated city total
  within rounding.
- **Blocked by:** a maintainer decision on the denominator. The research recommends WorldPop, with
  Stats SA ward estimates as a check. Do not start until that decision is recorded in
  `domains/infrastructure/question.yaml`.

### PLT-03: Indicator contracts

- **Goal:** a schema for contract files (`domains/<product>/contracts/<name>.v<N>.yaml`) with
  table, unit of analysis, boundary set and vintage, period grain, definition, confidence field,
  licence, version, and columns with types. Add `pi contract-check`, which validates every
  contract and checks that the named table and columns exist after `dbt build`.
- **Done when:** the check runs in CI. Changing a published version's columns fails the check.
  A breaking change needs a new version number.

### PLT-04: Privacy filter

- **Goal:** a reusable dbt macro (or Python step) that suppresses cells below a threshold set per
  product (`min_cell` in `question.yaml`, default 5), and marks suppressed cells instead of
  dropping them.
- **Done when:** tests cover suppression at the threshold, below it and above it. Totals are not
  back-calculable from the published rows in the fixture case (test included).

### PLT-05: Claims store v1

- **Goal:** the `claim`, `claim_evidence` and `claim_dependency` tables from plan 03 §1, in
  DuckDB for now, plus Python functions to add and supersede claims.
- **Done when:** tests enforce the rules in plan 03 §1. Every claim has evidence. An
  association needs at least 2 observations. An explanation cannot be machine-authored.
  Corrections create a new claim and never update an old one.

### PLT-06: Read-only API

- **Goal:** FastAPI with `GET /indicators/{contract}`, `GET /claims`, and `POST /corrections`
  (which writes to a review queue only).
- **Done when:** every finding response includes source, dates, coverage, definitions,
  limitations and confidence, and the response schema makes these fields required. OpenAPI docs
  are generated. Tests run against fixtures.

### PLT-07: Web shell

- **Goal:** a static, mobile-first shell that product pages plug into: area search, a page per
  ward, CSV download and a print style. A map is optional and loads only on request.
- **Done when:** a CI check fails if first load is over 500 KB. The pages work with JavaScript
  off for the core numbers. English first, with text in one strings file so translations can
  follow.

### PLT-08 ⭐: Schema-change alert

- **Goal:** compare `layer_fields` in each new ArcGIS manifest with the previous fetch. Fail the
  run and say which fields changed if any field the registry maps under `staging.columns` is
  missing or renamed.
- **Touches:** `pi_platform/connectors/arcgis_rest.py` or `pi_platform/pipeline.py`, plus tests.
- **Done when:** a test with two fixture manifests (one with a renamed field) shows the run
  failing with a clear message.

### PLT-09 ⭐: Licence allowlist at publish time

- **Goal:** a `licences.yaml` allowlist, and a check that every source feeding a release has an
  allowed licence or a recorded written permission.
- **Done when:** `pi gates-check --require-pass` also fails on a source that is not allowed.
  Tests cover allowed, unknown and "permission pending".

### PLT-10 ⭐: Methods lint

- **Goal:** fail CI if a product's `methods.md` lacks a `## Source bias` section for each source
  it uses.
- **Done when:** the check runs in CI and is skipped for products with no `methods.md` yet.

### PLT-11: Mart column allowlist

- **Goal:** marts may only expose columns declared for them. A product declares them in its
  contract. Undeclared columns fail CI.
- **Done when:** a test mart with an extra column fails the check.

### PLT-12: `osm` connector

- **Goal:** read shops, clinics and other places from an OpenStreetMap PBF extract.
- **Fetch:** `endpoint` is a path in the inbox. Web addresses are refused, because Geofabrik's `robots.txt`
  does not allow automatic clients to download PBF files. A person downloads the file. To automate this, ask
  Geofabrik or use an extract from a publisher that allows it.
- **Staging:** `staging.osm_tags` names the tags to keep, for example `amenity: [clinic, hospital]` or
  `shop: ["*"]`. One row per matching node, way or multipolygon, with all its tags as JSON text. A node keeps
  its point and larger objects get the middle of their bounding box; `position` says which. An object cut
  by the edge of the extract has no point. Mapper names are never read.
- **Not included:** no source is registered, and roads for travel times (PLT-14) read the PBF directly.
- **Done when:** tests on an extract written by the test cover each object type, a cut object, a file that is
  not PBF, and a refused web address.

### PLT-13: `ckan` and `ocds` connectors

- **Goal:** fetch from CKAN portals and from Open Contracting Data Standard APIs.
- **`ckan`:** `endpoint` is the portal's action API and `item_id` is the resource ID. Datastore resources
  are read in pages. Other resources are downloaded as the file they are. The run stops if the row count
  changes during the fetch. The dataset's licence on the portal goes into the manifest.
- **`ocds`:** `endpoint` is the release list and `fetch.date_from` is the first day. Each run reads 31 days
  and starts 7 days before the last window ended, so a long history takes several runs. Follows
  `links.next`, on the same host only. A bounded fetch is written `2026-01-01..2026-01-31`.
- **Staging:** one row per CKAN record, CSV row or OCDS release. Nested values stay as JSON text. Every
  release is kept: picking the latest one per `ocid` belongs in the harmonised step.
- **Checked live (30 Dec 2026):** `ckan` read 61,301 rows from a public portal. eTenders answered the first
  two small pages, then HTTP 500 for larger ones, so `ocds` has not completed a real window yet.
- **Not included:** no source is registered. XLSX files can be fetched but not staged.
- **Done when:** tests on made-up responses cover paging, capped pages, changed counts, windows, a missing
  `ocid` and a changed column.

### PLT-14: Travel-time service

- **Goal:** travel times between places on foot, by scheduled public transport and by car, computed once and
  shared by every topic.
- **Run:** `uv run --with r5py==1.1.7 pi travel-times --osm area.osm.pbf --gtfs feed.zip --origins o.csv
  --destinations d.csv --mode walk transit --depart 2026-12-01T07:00`. It needs Java 21 or newer. r5py is not a
  project dependency, because it brings Java and large map libraries that nothing else uses.
- **Input:** a road extract and a timetable that a person downloaded. Origins are H3 cells or points. A
  cell counts from its centre, not from where its people live.
- **Output:** one row for every origin, destination and mode, in the lake under `travel_time/`, with a manifest.
  `minutes` is empty when no route was found within the limit. For transit it is the median over the departure
  window.
- **Once per release:** the run ID is a hash of the road file, the timetables, the points and the settings. The
  same inputs return the stored matrix.
- **Refused:** a timetable with no trips on the chosen day, because the result would be walking times that look
  like transit times.
- **Coverage:** a timetable is not reliability, and minibus taxis are not in it. Every transit row says whether
  a scheduled stop lies within 1 km of the origin, and the manifest lists the limits. A page that shows these
  times must show the limits too.
- **Not included:** no road extract or timetable is registered as a source, no Cape Town matrix has been
  computed, and no topic uses the service yet.
- **Done when:** tests cover missing routes, reuse, expired timetables and unusable points, and a run of r5py on
  a small made-up town gives the times that its map implies. That run has its own workflow,
  `travel-times.yml`, which starts when the routing code changes.

### PLT-15 ⭐: Local MinIO

- **Goal:** a `docker-compose.yml` with MinIO and a README section showing `PI_RAW_URL=s3://...`
  working end to end.
- **Done when:** `uv run pi run cct_wards_2026` writes to MinIO locally. CI is unchanged.

### PLT-16 ⭐: `pi doctor`

- **Goal:** one command that checks a contributor's setup: Python version, `uv sync` done, dbt
  profile found, DuckDB spatial and H3 extensions load, fixtures present.
- **Done when:** it prints a clear pass or fail line per check and exits non-zero on failure.

### PLT-17: Gazetteer v0: wards, suburbs and aliases

- **Goal:** Build `gazetteer_place` and `gazetteer_alias` (`01` §5.6) in DuckDB. Start with the municipality and 2026 wards from `harm_geo_boundary`; add suburbs once SEED-04 names the source. Aliases live in a reviewed YAML file. Add `pi gazetteer lookup <text>`.
- **Touches:** `pi_platform/gazetteer/`, `transform/models/harmonised/`, `pi_platform/cli.py`, tests.
- **Done when:** Fixture tests resolve ward numbers, the municipality and at least 10 aliases to the right `place_id`. Every place has a parent chain up to the municipality. Unknown text returns no match, never a guess.
- **Blocked by:** SEED-04 (suburbs only).

### PLT-18: Topic taxonomy v0

- **Goal:** Define `topic` and `topic_indicator` (`01` §5.7) as YAML in the repo, with a loader and `pi taxonomy-check`. Seed it with the Phase 1 topics (water and sanitation, service requests, municipal spending, electricity) and their synonyms, taken from the topic packs.
- **Touches:** `pi_platform/taxonomy/`, `taxonomy/topics.yaml`, `pi_platform/cli.py`, CI workflow, tests.
- **Done when:** The check runs in CI. It fails on duplicate synonyms across topics, unknown parent topics, and `topic_indicator` rows that name a contract that does not exist (once PLT-03 lands).

### PLT-19: Knowledge graph v0: schema and builder

- **Goal:** Build `graph_node` and `graph_edge` (`01` §5.8) in DuckDB. Generate nodes and edges from the source registry, gazetteer and topic taxonomy, plus curated YAML for institutions and responsibilities. Indicator and Claim nodes join when PLT-03 and PLT-05 land.
- **Touches:** `pi_platform/graph/`, `graph/curated/*.yaml`, Dagster asset, tests.
- **Done when:** Building from fixtures gives Place, Topic, Source and Institution nodes with `LOCATED_IN`, `PUBLISHED_BY` and `RESPONSIBLE_FOR` edges. A test fails if any edge has no evidence. Rebuilding twice gives the same graph.
- **Blocked by:** PLT-17, PLT-18.

### PLT-20: Graph walk

- **Goal:** A deterministic `walk_graph(start_nodes, edge_types, max_depth)` that returns nodes, edges and their evidence, used by the question agent and the search API. No AI.
- **Touches:** `pi_platform/graph/walk.py`, tests.
- **Done when:** Fixture tests: starting from a ward and the water topic returns the expected sources and institutions; edges without evidence never appear; `max_depth` is respected; results are stable in order.
- **Blocked by:** PLT-19.

### PLT-21: Candidate source store and review CLI

- **Goal:** Build `candidate_source` and `candidate_query` (`01` §1.1) with an append-only status history, and `pi candidates list | review | promote | reject`. Promote writes a draft registry entry for a PR; reject requires a reason.
- **Touches:** `pi_platform/candidates/`, `pi_platform/cli.py`, tests.
- **Done when:** Tests cover add, repeat request (count goes up), review, reject without a reason (fails), reject with a reason, and promote (draft registry YAML written, status `verified`). Snapshots go through the raw-zone writer.

### PLT-22: Coverage check and coverage requests

- **Goal:** `pi coverage` computes which topic × place pairs meet the coverage bar (`03` §6.1). Add the `coverage_request` table (`03` §6.2) and a function to log a request; contact details stay out of it.
- **Touches:** `pi_platform/coverage/`, `pi_platform/cli.py`, tests.
- **Done when:** Fixture tests show a pair failing for each missing condition and passing when all are met. Request counts aggregate per place × topic. No personal data in the table.
- **Blocked by:** PLT-05, PLT-18, PLT-19.

### PLT-23: Search API and audience-lens parity

- **Goal:** `GET /search?q=&lens=` returns the result payload: resolved query, `claims[]` with epistemic status, `candidates[]` kept apart, graph path, coverage state, and `not_covered_yet` details when needed. Lenses change presentation fields only (`03` §8).
- **Touches:** `serving/api/`, tests.
- **Done when:** The response schema makes `claims[]` and `candidates[]` separate and required. A snapshot test shows the same claim IDs, limitations and conflict IDs for every lens. Tests run on fixtures.
- **Blocked by:** PLT-06, PLT-20, PLT-22, AI-02.

### AI-01: ai/client.py wrapper with call log

- **Goal:** One wrapper for every Claude API call (`02` §4). It logs model, prompt version, input hash, output, token usage, latency, stop reason and run ID, and checks `stop_reason` before reading content.
- **Touches:** `ai/client.py`, `ai/__init__.py`, tests.
- **Done when:** Tests with a stubbed client show every call written to the log with all fields, and a refusal or max-tokens stop handled without reading empty content. No network calls in CI.

### AI-02: Query interpretation (touchpoint G)

- **Goal:** Turn free text into `places[]`, `topics[]`, `period`, `intent` and `ambiguities[]` with structured outputs (`02` §3 G). Places resolve through the gazetteer and topics through the taxonomy; the model never decides them alone.
- **Touches:** `ai/query/`, `ai/evals/search/`, tests.
- **Done when:** The eval runner scores the AI-03 gold set and reports resolution accuracy and wrongly resolved places. CI uses recorded responses, not live calls. Out-of-area places return `not covered yet`.
- **Blocked by:** AI-01, AI-03, PLT-17, PLT-18.

### AI-03 ⭐: Gold set: Cape Town search queries

- **Goal:** Write 200+ realistic Cape Town search queries with the expected place, topic, period and intent (`02` §6, touchpoint G). Include misspellings, suburb names that span wards, isiXhosa and Afrikaans place names, and queries outside the pilot area.
- **Touches:** `ai/evals/search/query_interpretation.yaml`.
- **Done when:** The file has 200+ queries, each with expected fields or `unresolved`, and at least 20 each of misspellings, other languages and out-of-area queries.

### AI-04: Question agent over the graph (touchpoint F)

- **Goal:** Assemble the result for a resolved query: walk the graph, read claims and indicator values, list candidate sources separately (`02` §3 F). Any prose cites claims and follows the touchpoint E validator.
- **Touches:** `ai/agent/`, `ai/evals/search/`, tests.
- **Done when:** Evals report answer correctness and citation rate, and the hard gate holds: unverified material in answers is 0. With no covered evidence the agent returns `not covered yet`, never a generated answer.
- **Blocked by:** AI-01, PLT-05, PLT-20.

### AI-05: Source discovery (touchpoint H)

- **Goal:** When a query resolves but has no or thin verified evidence, search the allowlisted domains, snapshot results and store them as candidates (`02` §3 H). Never extract numbers into answers.
- **Touches:** `ai/discovery/`, `ai/evals/search/`, tests.
- **Done when:** Evals report reviewer acceptance rate, and the hard gate holds: off-allowlist fetches are 0. Every candidate has a snapshot and the query that found it.
- **Blocked by:** SEED-05, PLT-21, AI-02.

### PLT-32: Timeline events

- **Goal:** show dated City works and news next to the monthly counts, without saying that one caused the other.
- **Where:** `domains/<pack>/events.yaml`, reviewed by pull request and checked by `pi events-check`. With
  `--warehouse` it also compares every place with the gazetteer. `GET /events` returns the events near a place.
- **Kept:** a headline in our own words, dates, place, publisher and link. Other fields are refused, so text
  from a page cannot be stored. A headline that states a cause or an effect is refused.
- **Status:** `verified` events are *reported*: the publisher announced them, and nobody checked that the work
  took place. Everything else is returned under `candidates`. Events are never evidence for a claim.
- **No harmonised table:** the list is small and hand-collected, so the API reads the file. Move it to a table
  when a source delivers events as data.
- **Not included:** automatic collection from the City's notices. They are text pages, and their licence is
  not settled for more than a fact and a link.
- **Done when:** tests cover the rules above, the split between events and candidates, and the wards of a suburb.

## 6. Rules for platform code

- Connectors write to the raw zone only. They never write to `staged`.
- Raw files are never edited or deleted by code.
- Staging is mechanical only (rename, cast, parse) and never drops a source column.
- Every harmonised and mart row carries `_source_ids`, `_raw_paths` and `_transform_run_id`.
- Never join on place names. Join on `(boundary_set, vintage, unit_id)` or through a crosswalk.
- No product logic in `pi_platform/`.
- Tests use fixtures only. CI never calls a live source.
- Nothing is fetched without a registry entry with a known licence.
- AI code (Phase 2) must follow plan 02: no invented values, no numbers from a model, every call
  logged.

## 7. Data access

The platform has no data of its own. It follows the same rules as every product:

- Never commit raw downloads. `data/` is git-ignored.
- Fixtures are small extracts of open sources, documented in `tests/fixtures/README.md`.
- Restricted, paid or "terms forbid" sources never enter the repo.

## 8. Done when (platform ready for the first private release)

- [ ] PLT-01 to PLT-11 merged.
- [x] `osm` connector started, so Phase 3 can begin.
- [ ] Runbook for the daily run: what to do when a source changes or fails.

## 9. Hosting decision (first release)

| | |
|---|---|
| Decided | 18 December 2026 |
| Decision | Railway (Pro plan) for the pipeline, raw zone and API. Cloudflare Pages for the web shell |
| Applies to | The first private release of 05 Infrastructure (Cape Town water), up to Phase 3 |
| Revisit when | Postgres serving starts (Phase 3), the release goes public, or a partner needs data hosted in South Africa |

### What runs where

| Piece | Where | How |
|---|---|---|
| Daily pipeline | Railway cron service | Runs `pi run` and `pi gates-check --require-pass`, then exits. No always-on Dagster |
| Raw zone | Railway Bucket (S3-compatible) | `PI_RAW_URL=s3://...`. The raw writer already uses fsspec, so this is config only |
| Published marts | Same bucket, `releases/` prefix | After gates pass, the pipeline writes a versioned snapshot (Parquet or a read-only `.duckdb` file). Snapshots are never overwritten |
| API (PLT-06) | Railway service, always on | FastAPI loads the latest snapshot at start-up and serves it read-only. `POST /corrections` appends one JSON file per correction under `corrections/` in the bucket |
| Web shell (PLT-07) | Cloudflare Pages | Static files, served from edge locations in Johannesburg and Cape Town |
| Access control | Cloudflare Access | In front of the web shell and the API while the release is private (free for up to 50 users) |
| Dagster UI | Local only | For development and debugging. The asset graph and schedule stay in the repo |

### Environments

The Railway project has two environments. Each one has its own bucket and secrets.

| Environment | Deploys when | Purpose |
|---|---|---|
| **Staging** | Every merge to `main` | Runs merged work together on real data before it goes public |
| **Production** | A maintainer publishes a GitHub release (`vMAJOR.MINOR.PATCH`) | Public output |

CI runs the release gates on every published release (`pi gates-check --require-pass`).
Production deploys only if they pass. There is no QA branch: staging does that job.

### Why

- **Fits the workload.** The pipeline is one batch run a day, and the API is small and read-only.
  A cron service costs only the minutes it runs. Dagster's webserver and daemon would use
  0.5 to 1 GB of memory all day for one daily job.
- **Low operations work.** No server to patch, and deploys come from the repo. The team is small,
  and its time should go to the product.
- **Cost.** Expected to stay within the Pro plan's included usage at pilot scale.
- **Snapshots suit our rules.** A Railway volume attaches to one service only, so the pipeline
  and the API cannot share a DuckDB file. Publishing an immutable snapshot after gates pass gets
  around this. It also gives every release a fixed artefact that claims and provenance can point
  to.
- **Matches the plan.** No Postgres until Phase 3, as section 1 says. A Railway Postgres can be
  added later in the same project.

### Options considered

- **One cloud server (for example Hetzner, or AWS `af-south-1` for South African hosting).**
  Works, but we would patch, monitor and back it up ourselves. Keep it as the fallback, and as
  the choice if South African hosting becomes a requirement.
- **GitHub Actions cron plus static hosting only.** Cheapest, but there is nowhere to run the API,
  and CI minutes and secrets become the production system.
- **Railway with always-on Dagster.** Simpler to describe, but it costs more and gains nothing
  for one daily job.

### Risks and how we handle them

- **No African region.** The nearest Railway region is EU West (Amsterdam), about 150 to 200 ms
  from Cape Town. This is fine for a read-only API. The web shell is on Cloudflare's edge, close
  to users.
- **POPIA and cross-border transfer.** Storing data in the EU is a transfer out of South Africa.
  Published marts are ward and H3 aggregates after the privacy filter (PLT-04), so the risk is
  low. Raw service requests hold point locations. Before the first production fetch, check that
  no source field holds personal information. If one does, drop or coarsen it before it leaves
  staging, and record this in the product's `methods.md`.
- **Lock-in.** Ship a `Dockerfile`, and keep every setting in environment variables
  (`PI_RAW_URL` and others). Use only the S3 API for storage. Moving to a server should then take
  a day, not a rewrite.

### Next steps

- [ ] Create the Railway project with `staging` and `production` environments.
- [ ] Add a `Dockerfile` and Railway config for the cron service and the API.
- [ ] Add a deploy workflow: staging on merge to `main`, production on a published release (needs a `RAILWAY_TOKEN` secret).
- [ ] Create the bucket, set `PI_RAW_URL`, and run one fetch end to end.
- [ ] Add the snapshot publish step after `gates-check` passes.
- [ ] Check raw service-request fields for personal information (POPIA, see above).
- [ ] Put Cloudflare Access in front of the web shell and the API.

## 10. Not for contributors (maintainer tasks)

- Choose the population denominator (blocks PLT-02).
- Set up the hosting in section 9 (accounts, secrets, access list).
- Lead the AI layer, starting with the search touchpoints (AI-01 to AI-05).
- Make the Phase 1 decisions in the roadmap (SEED-04 to SEED-06).

## 11. Open questions

- Population source: WorldPop calibrated to Stats SA, or Stats SA ward estimates?
- Postgres serving: when to move from DuckDB-only? (Not at PLT-06: corrections go to the bucket, see section 9. Revisit at Phase 3.)
