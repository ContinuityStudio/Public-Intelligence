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

Everything the first product (05 Infrastructure, Cape Town water) needs to reach a private
release: more boundary vintages, a population denominator, indicator contracts, a privacy filter,
a claims store, a small API and a light web shell. After that come the pieces that unblock other
products: more connectors and the travel-time service.

**Not now:** the AI layer (Phase 2 in the roadmap, led by maintainers), entity resolution
(needed first by 04 Civic spending), and Postgres serving (DuckDB is enough until Phase 3).

## 2. What exists today

| Piece | Where | Notes |
|---|---|---|
| Source registry | `pi_platform/registry/` | YAML entries, Pydantic schema. Unknown licence is rejected |
| Connectors | `pi_platform/connectors/` | `arcgis_rest` (keyset paging, incremental watermark), `file_drop` |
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
| [PLT-02](https://github.com/ContinuityStudio/Public-Intelligence/issues/5) | Population per ward and H3 cell from WorldPop | `geo`, `python` | L | Decision: denominator source | Open |
| [PLT-03](https://github.com/ContinuityStudio/Public-Intelligence/issues/6) | Indicator contract schema and `pi contract-check` | `python` | M | — | Open |
| [PLT-04](https://github.com/ContinuityStudio/Public-Intelligence/issues/7) | Privacy filter: small-cell suppression | `python`, `dbt` | M | — | Open |
| [PLT-05](https://github.com/ContinuityStudio/Public-Intelligence/issues/8) | Claims store v1 | `python` | L | — | Open |
| [PLT-06](https://github.com/ContinuityStudio/Public-Intelligence/issues/9) | Read-only API: indicators, claims, corrections | `python` | L | PLT-03, PLT-05 | Open |
| [PLT-07](https://github.com/ContinuityStudio/Public-Intelligence/issues/10) | Web shell: static, light, printable | `frontend` | L | PLT-06 | Open |
| [PLT-08](https://github.com/ContinuityStudio/Public-Intelligence/issues/11) ⭐ | Schema-change alert for ArcGIS sources | `python` | S | — | Open |
| [PLT-09](https://github.com/ContinuityStudio/Public-Intelligence/issues/12) ⭐ | Licence allowlist at publish time | `python` | S | — | Open |
| [PLT-10](https://github.com/ContinuityStudio/Public-Intelligence/issues/13) ⭐ | `methods.md` lint: one source-bias section per source | `python` | S | — | Open |
| [PLT-11](https://github.com/ContinuityStudio/Public-Intelligence/issues/14) | Mart column allowlist (data minimisation) | `python`, `dbt` | M | — | Open |
| [PLT-12](https://github.com/ContinuityStudio/Public-Intelligence/issues/15) | `osm` connector (Geofabrik extracts, tag filters) | `python`, `geo` | M | — | Later |
| [PLT-13](https://github.com/ContinuityStudio/Public-Intelligence/issues/16) | `ckan` and `ocds` connectors | `python` | M each | — | Later |
| [PLT-14](https://github.com/ContinuityStudio/Public-Intelligence/issues/17) | Travel-time service (r5py) | `python`, `geo` | L | PLT-02, PLT-12 | Later |
| [PLT-15](https://github.com/ContinuityStudio/Public-Intelligence/issues/18) ⭐ | Local S3 raw zone with MinIO (docker compose) | `python` | S | — | Open |
| [PLT-16](https://github.com/ContinuityStudio/Public-Intelligence/issues/19) ⭐ | Contributor setup check: `pi doctor` | `python` | S | — | Open |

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

### PLT-15 ⭐: Local MinIO

- **Goal:** a `docker-compose.yml` with MinIO and a README section showing `PI_RAW_URL=s3://...`
  working end to end.
- **Done when:** `uv run pi run cct_wards_2026` writes to MinIO locally. CI is unchanged.

### PLT-16 ⭐: `pi doctor`

- **Goal:** one command that checks a contributor's setup: Python version, `uv sync` done, dbt
  profile found, DuckDB spatial and H3 extensions load, fixtures present.
- **Done when:** it prints a clear pass or fail line per check and exits non-zero on failure.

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
- [ ] `osm` connector started, so Phase 3 can begin.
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
- Lead the AI layer in Phase 2.

## 11. Open questions

- Population source: WorldPop calibrated to Stats SA, or Stats SA ward estimates?
- Postgres serving: when to move from DuckDB-only? (Not at PLT-06: corrections go to the bucket, see section 9. Revisit at Phase 3.)
