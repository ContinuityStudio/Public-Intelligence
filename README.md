# Public Intelligence

Tools that turn scattered public data into evidence anyone can check. South Africa first, starting
with the City of Cape Town. Plans live in `docs/plans/`; start with `docs/plans/README.md`.

**Want to help?** Each product has a blueprint: what it is for, how far along it is, and work
packages you can pick up. Start with the shared platform (`pi_platform/BLUEPRINT.md`) or the first
product, Cape Town water (`domains/infrastructure/BLUEPRINT.md`). New blueprints follow
`docs/blueprints/TEMPLATE.md`.

## Phase 0: what runs today

One source flows **raw → staged → harmonised**, with lineage on every row:

| Zone | What happens | Where |
|---|---|---|
| Registry | Every source is a YAML entry. Not on the list = not fetched. Unknown licence = rejected. | `pi_platform/registry/sources/` |
| Raw | Exact bytes as downloaded, named by SHA-256, plus a `manifest.json` receipt. Unchanged refetch writes a manifest only. | `data/raw/{source}/{fetch_ts}/` |
| Staged | Renamed, typed, tidied, lineage columns added, Pandera-checked. Failures go to quarantine. | `data/lake/staged/{source}/release={fetch_ts}/` |
| Harmonised | dbt-duckdb: deduplicated, ward codes normalised, 2026 ward from point, H3 res 8, service. | `transform/`, DuckDB schema `harm` |
| Audit | One `audit.transform_run` row per staging run and dbt model. | `data/warehouse.duckdb` |

Sources registered: `cct_service_requests` (C3 service requests, daily), `cct_wards_2026` (2026 ward boundaries).

## Quick start

```bash
uv sync
uv run pi registry-check
uv run pi run cct_wards_2026
# Bounded backfill (one day). Bounded fetches never move the incremental watermark.
uv run pi run cct_service_requests --where "CreatedOnDT >= TIMESTAMP '2026-09-01 00:00:00' AND CreatedOnDT < TIMESTAMP '2026-09-02 00:00:00'"
cd transform && uv run dbt build --profiles-dir . && cd ..
uv run pi gates-check            # report; add --require-pass to block a release
uv run pytest -q                 # fixtures only, no network
uv run dagster dev               # UI with the asset graph and the daily schedule
```

Settings come from environment variables: `PI_RAW_URL` (any fsspec URL, e.g. `s3://pi-raw` with the
`s3` extra), `PI_LAKE_DIR`, `PI_WAREHOUSE`, `PI_USER_AGENT`.

## Layout

```
pi_platform/    registry, connectors (arcgis_rest, file_drop), storage, staging, validation,
                provenance, gates, orchestration (Dagster), cli
transform/      dbt project: harmonised models, tests, lineage hooks
domains/        one folder per product; question.yaml holds the question and the five gates
tests/          fixtures are small real extracts of City of Cape Town open data
docs/           plans and research
```

The plans call the platform folder `platform/`. It is `pi_platform/` here, because a package named
`platform` hides Python's standard-library `platform` module.

## Licence

Code is licensed under the Apache License 2.0 (see `LICENSE`). Data keeps the licence of its source;
see each entry in `pi_platform/registry/sources/`.
