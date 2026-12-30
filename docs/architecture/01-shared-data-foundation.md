# 01 — Shared Data Foundation

Board section 13: *reuse the infrastructure, not the assumptions.*

The platform owns mechanics. Topic packs (formerly products, see `00` §1.1) own meaning. This file defines the mechanics, including the concept layer that search needs: candidate sources (§1.1), gazetteer (§5.6), topic taxonomy (§5.7) and knowledge graph (§5.8).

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

### 1.1 Candidate source store

A search can find a relevant source that has no registry entry (`02` touchpoint H). The source is shown to the user at once, labelled *found, not yet verified*, and stored as a candidate. The team works through candidates in its own time. An approved candidate becomes a registry entry with a connector, and from then on serves every search as verified evidence. Each search therefore improves the verified layer for the next person.

The rule above still holds: nothing is *fetched into the pipeline* without a registry entry. A candidate keeps only a snapshot of what the user saw.

```sql
create type candidate_status as enum ('candidate', 'in_review', 'verified', 'rejected');

create table candidate_source (
  candidate_id     bigserial primary key,
  url              text not null unique,
  publisher        text,
  licence          text,                   -- null when unknown
  first_found_at   timestamptz not null,
  last_seen_at     timestamptz not null,
  request_count    integer not null default 1,  -- verification priority
  snapshot_path    text not null,          -- object storage: what the user saw
  snapshot_sha256  text not null,
  status           candidate_status not null default 'candidate',
  status_reason    text,                   -- required for 'rejected'
  registry_id      text,                   -- set when promoted to sources.yaml
  reviewed_by      text,
  reviewed_at      timestamptz
);

create table candidate_query (            -- queries that surfaced each candidate
  candidate_id     bigint references candidate_source(candidate_id),
  query_text       text not null,
  resolved_place   text,
  resolved_topic   text,
  asked_at         timestamptz not null
);
```

Rules:
- Rejected candidates keep their record and reason, so they are not proposed again without review.
- Status changes are append-only in an audit table, like other reviewer actions (`03` §2).
- Promotion follows the normal path: registry entry by PR, licence check, connector, staging schema.
- Showing candidates to users follows `03` §7.

## 2. Connectors

One connector class per *access pattern*, not per dataset.

| Connector | Covers | Notes |
|---|---|---|
| `ckan`, `socrata`, `arcgis_rest` | Most government portals | Paginated; capture dataset metadata as well as rows |
| `ocds` | Procurement (Open Contracting Data Standard) | Release packages; keep `ocid` as stable key |
| `gtfs` | Public transport schedules | Feeds into routing service |
| `openaq` | Air quality | Incremental by timestamp |
| `osm` | Roads, shops, facilities | PBF extracts from the inbox; tag-based filters per domain |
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

### 5.6 Gazetteer

Search needs to turn the place names people type into geography keys. The gazetteer does that.

```sql
create table gazetteer_place (
  place_id       text primary key,          -- e.g. 'cct:suburb:khayelitsha'
  place_type     text not null,             -- 'municipality' | 'ward' | 'suburb' | 'informal_settlement' | ...
  canonical_name text not null,
  boundary_set   text,                      -- link to geo_boundary when a polygon exists
  vintage        text,
  unit_id        text,
  parent_ids     text[] not null,           -- suburb → ward(s) → municipality
  source_ids     text[] not null
);

create table gazetteer_alias (
  place_id   text references gazetteer_place(place_id),
  alias      text not null,                 -- other spellings, languages, abbreviations
  alias_kind text,                          -- 'spelling' | 'language' | 'historic' | 'colloquial'
  source     text
);
```

Rules:
- Suburbs and wards do not nest cleanly. A suburb can map to several wards through `geo_crosswalk`, with weights. The result page says so.
- Aliases are data with a source, not prompt text. The query interpreter proposes; the gazetteer decides.

Authority for Cape Town places (SEED-04, decided 30 December 2026):

| Places | Authority | Licence | Updates |
|---|---|---|---|
| Municipality, wards | Municipal Demarcation Board codes; City ward layer for 2026 polygons | City open data terms | Per delimitation |
| Suburbs | City **Official Suburb** layer (`ODP_SPLIT_5/FeatureServer/3`): 778 polygons, each with a unique `SL_OFC_SBRB_KEY` | City open data terms; written permission still pending | Not stated. Records were last edited between June 2025 and July 2026 |
| Informal settlements | None yet. No official public layer was found. Names stay unresolved until there is one | n/a | n/a |
| Aliases | `gazetteer/aliases.yaml`, reviewed by pull request, each with a source | Ours | On change |

Why: the City names and uses these suburbs itself, every one has a stable key and a polygon, and names can be linked to wards by area. OSM is not an authority: its place names have no official key, and ODbL share-alike would apply to the gazetteer. It may suggest aliases. Stats SA main and sub places follow census geography, not the names in City data.

The key identifies a suburb, never the name. The City's population and billing tables use other suburb lists, so they must not be joined by name.

### 5.7 Topic taxonomy

Maps the words people use to topics, and topics to indicators and sources.

`topic(topic_id, label, parent_id, synonyms text[], topic_pack)` and `topic_indicator(topic_id, indicator_contract, version)`.

- Built from the topic packs in `docs/products/` and the `indicators.yaml` files in `domains/`.
- A topic is **covered** for a place only when it meets the coverage bar in `03` §6.1.

### 5.8 Knowledge graph

The graph is the connected layer that search walks, and the evidence chain users see. It is built in Postgres next to PostGIS and the claims store (see `00` §4).

Two jobs:

1. **Retrieval (GraphRAG).** The query resolves to Place and Topic nodes. Retrieval follows edges instead of matching loose text, and every retrieved fact keeps its path back to a source.
2. **Visible evidence.** A result page shows the local chain behind a claim, for example `Claim → Indicator → Dataset → Publisher` with `Place → Ward → Municipality`. Show the chain for the current query, never the whole graph. Candidate sources appear as dashed nodes.

Schema v0:

| Node type | Examples | Built from |
|---|---|---|
| `Place` | Ward 87, Khayelitsha, City of Cape Town | Gazetteer |
| `Topic` | Water and sanitation, electricity, municipal spending | Topic taxonomy |
| `Indicator` | Water fault reports per 1,000 people | Indicator contracts |
| `Source` | CCT C3 service requests layer | Source registry |
| `CandidateSource` | A municipal notice page found during a search | Candidate store (§1.1) |
| `Institution` | City of Cape Town Water and Sanitation Directorate | Entity registry (`public_body`) + curated |
| `Asset` | Treatment works, reservoir | Harmonised zone |
| `Event` | Reported interruption, planned maintenance | Marts |
| `Document` | Budget, audit report, council minutes | `pdf_document` connector |
| `Claim` | "Ward 87 had the highest fault rate in 2025" | Claims store |

| Edge type | Meaning |
|---|---|
| `LOCATED_IN` | Place or asset sits inside a larger place |
| `MEASURES` | Indicator measures a topic |
| `DERIVED_FROM` | Claim or indicator comes from a source |
| `PUBLISHED_BY` | Source or document comes from an institution |
| `RESPONSIBLE_FOR` | Institution is responsible for a service or asset |
| `REPORTS_ON` | Document covers a place, topic or event |
| `CONTRADICTS` | Two sources or claims disagree; links to `source_conflict` (§5.5) |
| `CANDIDATE_FOR` | Candidate source might support a topic or place |

```sql
create table graph_node (
  node_id    text primary key,              -- '{type}:{natural key}'
  node_type  text not null,
  label      text not null,
  props      jsonb not null default '{}',
  origin     text not null check (origin in ('generated', 'curated')),
  release_tag text
);

create table graph_edge (
  src_id     text references graph_node(node_id),
  dst_id     text references graph_node(node_id),
  edge_type  text not null,
  props      jsonb not null default '{}',   -- weights, periods, confidence
  origin     text not null check (origin in ('generated', 'curated')),
  evidence   jsonb,                         -- source_ids, transform_run_id
  primary key (src_id, dst_id, edge_type)
);
```

Planned for v1, after Phase 1 (`03` §10):

| Type | Meaning |
|---|---|
| `Intervention` (node) | A programme or project with a public source, an owner, a place and dates |
| `Gap` (node) | A coverage, evidence, service or research gap |
| `BEFORE`, `AFTER` (edges) | Intervention → Claim. Neither means that the intervention caused the change |

Rules:
- Generated nodes and edges are rebuilt from harmonised rows, marts and claims at each release. Curated ones live as YAML in the repo and are reviewed by PR.
- Every edge carries evidence. An edge with no evidence is not served.
- No nodes for private individuals. Entity types follow §5.3 and the privacy filter (§9).
- The graph never stores numbers that are not already in a mart or claim. It links; it does not compute.
- If query load needs it, the same tables can be loaded into Apache AGE or a graph database. The schema is the contract, not the engine.

## 6. Travel-time service

Used by Healthcare (07), Economic (08), Education (09), Food (10).

- Input: origins (H3 cell centroids, population-weighted), destinations (facility points), mode (walk, public transport, car), departure time window.
- Engine: r5py for multimodal with GTFS; OSRM for car-only.
- Output: `travel_time_matrix(origin_id, dest_entity_id, mode, depart_at, window_minutes, minutes, scheduled_stop_near, run_id)`.
- Matrices are expensive. Compute once per GTFS release and road network release, share across products.
- Record the limitation: GTFS describes scheduled service, not reliability. Informal transport (if jurisdiction relies on minibus taxis or similar) may be missing from GTFS — mark coverage per area.

Built in `pi_platform/routing/travel_time.py` with r5py for all three modes (PLT-14). OSRM is not used, and origins are cell centres, not population-weighted. The [platform blueprint](../../pi_platform/BLUEPRINT.md) says how to run it.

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
