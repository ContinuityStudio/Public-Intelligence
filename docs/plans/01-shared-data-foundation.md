# 01 — Shared Data Foundation

Board section 13: *reuse the infrastructure, not the assumptions.*

The platform owns mechanics. Products own meaning. This file defines the mechanics.

## 1. Source registry

Every source is a record in `platform/registry/sources/*.yaml`. Nothing is fetched without a registry entry.

```yaml
id: openaq_measurements
title: OpenAQ air quality measurements
publisher: OpenAQ
connector: openaq_api
endpoint: https://api.openaq.org/v3/
licence: CC BY 4.0
legal_basis: open licence
cadence: hourly
geography: point (station)
temporal_grain: hour
personal_data: none
sensitivity: public
owner_domain: clearskies
fetch:
  schedule: "15 * * * *"
  incremental_key: datetime
quality_notes: "Low-cost sensors mixed with reference monitors; flag sensor type."
```

Fields that drive behaviour:
- `licence`, `legal_basis` — checked by the publish step. Unknown licence blocks publishing.
- `personal_data`, `sensitivity` — route data through the privacy filter.
- `cadence` — generates the Dagster schedule.
- `owner_domain` — who reviews changes.

## 2. Connectors

One connector class per *access pattern*, not per dataset.

| Connector | Covers | Notes |
|---|---|---|
| `ckan`, `socrata`, `arcgis_rest` | Most government portals | Paginated; capture dataset metadata as well as rows |
| `ocds` | Procurement (Open Contracting Data Standard) | Release packages; keep `ocid` as stable key |
| `gtfs` | Public transport schedules | Feeds into routing service |
| `openaq` | Air quality | Incremental by timestamp |
| `osm` | Roads, shops, facilities | Geofabrik extracts; tag-based filters per domain |
| `census` | Population, income, household data | Jurisdiction-specific, `TBD` |
| `file_drop` | CSV/XLSX published as files | Detect schema drift by hashing header row |
| `pdf_document` | Budgets, audit reports, curricula, permits | Stores PDF in raw; text and layout extraction runs in `ai/extraction` |
| `web_listing` | Job adverts, retail prices | Respect robots.txt and terms; rate-limited; prefer official APIs and data partnerships |

Connector contract:

```python
class Connector(Protocol):
    def discover(self, source: SourceSpec) -> list[RemoteResource]: ...
    def fetch(self, resource: RemoteResource) -> FetchResult: ...  # bytes + manifest
```

`FetchResult` always goes to the raw-zone writer. Connectors never write to `staged`.

## 3. Raw zone and fetch manifest

```
raw/{source_id}/{fetch_ts}/{sha256}.{ext}
raw/{source_id}/{fetch_ts}/manifest.json
```

Manifest:

```json
{
  "source_id": "treasury_budget_2026",
  "url": "https://…",
  "fetched_at": "2026-11-28T02:14:00Z",
  "http_status": 200,
  "etag": "…",
  "sha256": "…",
  "bytes": 4823112,
  "licence_snapshot": "…",
  "connector_version": "ckan@0.4.1"
}
```

If `sha256` matches the previous fetch, no downstream run is triggered. This keeps compute tied to real source change.

## 4. Staged zone

- One dbt `source` + one staging model per source release.
- Only mechanical changes: rename, cast, parse dates, parse geometry, add `_source_row_id`, `_raw_path`, `_fetch_ts`.
- Original column values kept in `_orig_*` columns when casting is lossy.
- Pandera schema per staging table. A failed schema check stops downstream assets for that partition, not the whole pipeline.

## 5. Harmonised zone — shared dimensions

### 5.1 Geography

| Table | Purpose |
|---|---|
| `geo_boundary` | Every boundary set with vintage: `(boundary_set, vintage, unit_id, geom)` |
| `geo_crosswalk` | Area-weighted or population-weighted mapping between vintages and between boundary sets |
| `geo_h3` | H3 cells (resolution 7–9) with population estimate per cell |
| `geo_point_lookup` | Cached point-in-polygon results for facility/station points |

Rules:
- Store geometry in a projected CRS for area and distance work; serve in EPSG:4326.
- Never join two datasets on boundary names. Join on `(boundary_set, vintage, unit_id)` or through `geo_crosswalk`.
- Areal interpolation (population-weighted where population grid exists) lives in `platform/geo/interpolate.py` and records its method on every output row.

### 5.2 Time

`dim_period(period_id, grain, start, end, fiscal_year, label)`. Fiscal-year mapping is per jurisdiction. Products declare the grain they publish at.

### 5.3 Entities

`entity_registry(entity_id, entity_type, canonical_name, identifiers jsonb, valid_from, valid_to)`.

Entity types: `public_body`, `supplier`, `facility_health`, `school`, `employer`, `retailer`, `pollution_source`, `programme`.

Board rule: *entity resolution where justified.* Each product declares which entity types it resolves and why.

### 5.4 Entity resolution flow

```mermaid
flowchart LR
  S1[staged records\nfrom source A] --> B[Blocking\nname tokens, postcode, H3 cell]
  S2[staged records\nfrom source B] --> B
  B --> SP[Splink scoring\nmatch weights per field]
  SP -->|p ≥ 0.95| AUTO[auto-link]
  SP -->|0.6 ≤ p < 0.95| REV[review queue\noptional AI adjudication note]
  SP -->|p < 0.6| NO[no link]
  AUTO & REV --> ER[(entity_link\nwith match weights)]
```

Thresholds are per entity type and stored in config. Every link stores its match weights so a user can see why two records were joined.

### 5.5 Source disagreements

Board rule: *record when two sources disagree instead of silently choosing one.*

```sql
create table source_conflict (
  conflict_id     bigserial primary key,
  subject_type    text,      -- 'entity', 'geo_unit', 'measure'
  subject_id      text,
  attribute       text,
  source_a        text, value_a jsonb,
  source_b        text, value_b jsonb,
  resolution      text,      -- 'unresolved' | 'prefer_a' | 'prefer_b' | 'range'
  resolution_note text,
  decided_by      text,
  decided_at      timestamptz
);
```

Downstream marts read the resolution rule; the API exposes conflicts next to the value.

## 6. Travel-time service

Used by Healthcare (07), Economic (08), Education (09), Food (10).

- Input: origins (H3 cell centroids, population-weighted), destinations (facility points), mode (walk, public transport, car), departure time window.
- Engine: r5py for multimodal with GTFS; OSRM for car-only.
- Output: `travel_time_matrix(origin_h3, dest_entity_id, mode, depart_window, minutes, run_id)`.
- Matrices are expensive. Compute once per GTFS release and road network release, share across products.
- Record the limitation: GTFS describes scheduled service, not reliability. Informal transport (if jurisdiction relies on minibus taxis or similar) may be missing from GTFS — mark coverage per area.

## 7. Provenance

Two layers:

1. **Table lineage** — Dagster asset graph + OpenLineage events.
2. **Row lineage** — every harmonised and domain row has:
   - `_source_ids text[]` — source registry IDs that contributed
   - `_raw_paths text[]` — raw files used
   - `_transform_run_id` — FK to `transform_run(run_id, git_sha, dbt_model, started_at, params jsonb)`

Row lineage is what lets the claims store link a finding to the exact records.

## 8. Validation framework

| Zone | Check type | Tool | Failure action |
|---|---|---|---|
| raw | Fetch success, size within expected range, licence unchanged | Python | Alert, keep previous release |
| staged | Schema, types, nulls, ranges, geometry validity | Pandera, dbt tests | Block partition |
| harmonised | Join coverage (% rows with geo key, % with entity ID), crosswalk weights sum to 1 | dbt tests | Block + report coverage |
| domain | Indicator range, period-over-period change outliers, small-cell counts | dbt tests + custom | Block publish, open review |
| claims | Every numeric value in text matches a mart value; every claim has ≥1 evidence link | Claims validator | Block publish |

Coverage numbers are published with outputs. Missing data is shown, not filled silently.

## 9. Privacy filter

Applied at serving, and before any data reaches an AI prompt that leaves the staging environment.

- Small-cell suppression: counts below threshold `k` (default 10, configurable per domain) are suppressed or rounded.
- Location coarsening: sensitive point locations snapped to H3 resolution set per domain.
- Linkage guard: publishing a join of two datasets requires a re-identification risk note in the release record.
- Personal data columns (from registry `personal_data`) never enter `domain` marts unless the domain's legal basis is recorded.

## 10. Access control

| Role | Access |
|---|---|
| `public` | Published releases via API, tiles, exports |
| `researcher` | Plus harmonised zone extracts with licence terms |
| `domain_reviewer` | Plus staging, review queues |
| `engineer` | Full, audited |

Row-level security in Postgres for sensitive tiers.

## 11. Export

Each published release produces:
- CSV + GeoParquet per mart
- `methods.md` rendered to HTML
- `datapackage.json` (Frictionless) with schema, sources, licences
- Claims as JSON with evidence links

## 12. What is *not* shared

From board section 13, each product defines its own:
source-selection rules, cleaning procedures, matching logic, units of analysis, indicators, thresholds, confidence criteria, validation methods.

The platform enforces that these exist (CI fails if a domain has no `indicators.yaml` or `methods.md`), but never supplies defaults for them.
