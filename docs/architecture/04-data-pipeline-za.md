# 04 — Data Pipeline: Fetch, Clean, Transform, Store (South Africa)

Builds on `01-shared-data-foundation.md`. Source details and evidence in [`../research/za-data-sources.md`](../research/za-data-sources.md).

Jurisdiction: South Africa. First metro: City of Cape Town (proposed).

## 1. End-to-end flow

```mermaid
flowchart LR
  subgraph S[1 Sources]
    S1[APIs\nMunicipal Money, eTenders OCDS,\nvulekamali CKAN, CCT ArcGIS,\nAdzuna, OpenAQ, EskomSePush]
    S2[Files\nCensus 2022, SAPE wards,\nMDB boundaries, WorldPop,\nDBE schools, CPI XLSX, OSM PBF]
    S3[PDFs\nAGSA, Blue/Green Drop,\nPMBEJD, NEIMS, handbooks]
    S4[Restricted\nDeeds, MFL, NAEIS via PAIA]
  end

  subgraph F[2 Fetch]
    F1[Connector per access pattern]
    F2[Manifest + sha256]
    F3{Changed?}
  end

  subgraph R[3 Raw zone]
    R1[(object storage\nraw/source/fetch_ts/sha.ext)]
  end

  subgraph C[4 Clean → staged]
    C1[Parse\nJSON, CSV, XLSX, SHP, PDF]
    C2[Type + rename\nkeep _orig columns]
    C3[Source-specific fixes\nrule IDs ZA-xx]
    C4[Pandera checks]
    C5[(staged Parquet)]
    C6[Quarantine]
  end

  subgraph T[5 Transform → harmonised]
    T1[Geography\nward vintage, H3, crosswalk]
    T2[Time\nnational FY, municipal FY, quarter]
    T3[Money\nZAR nominal + CPI real]
    T4[Entities\nmunicipality, school, facility,\nsupplier, source]
    T5[Codes\nmSCOA, OFO, CPV, sector]
    T6[Conflicts table]
    T7[(harmonised\nParquet + PostGIS)]
  end

  subgraph D[6 Domain → contracts]
    D1[dbt domain marts]
    D2[Privacy filter\nk=10, coarsen]
    D3[(indicator contracts\nversioned)]
    D4[(claims store)]
  end

  subgraph V[7 Serve]
    V1[FastAPI]
    V2[Tiles]
    V3[Exports + methods]
  end

  S1 & S2 & S3 & S4 --> F1 --> F2 --> F3
  F3 -- yes --> R1
  F3 -- no --> X[stop]
  R1 --> C1 --> C2 --> C3 --> C4
  C4 -- pass --> C5
  C4 -- fail --> C6
  S3 -. AI extraction with quotes .-> C1
  C5 --> T1 & T2 & T3 & T4 & T5
  T1 & T2 & T3 & T4 & T5 --> T7
  T4 --> T6 --> T7
  T7 --> D1 --> D2 --> D3
  D1 --> D4
  D3 & D4 --> V1 & V2 & V3
```

## 2. Fetch layer

### 2.1 Connector inventory (Phase 0–2 scope)

| Connector | Sources served | Trigger | Incremental key | Notes |
|---|---|---|---|---|
| `municipal_money` | Municipal Money cubes (income/expenditure v2, capital, cash flow, audit opinions, financial position) | Weekly poll; real change quarterly | Cube `financial_period` + `amount_type` | Use `/api/cubes/{cube}/facts` with drilldowns; page through results. Pin to `v2` cubes. |
| `ocds` | eTenders | Daily 06:00 SAST | `date` on releases | Store release packages as-is; keep every release in staged and compile records in harmonised. 31-day windows with a 7-day overlap. |
| `ckan` | vulekamali | Weekly | None: full fetch, skipped when the bytes are unchanged | One resource per source, from the datastore or as a file; CKAN metadata stored in manifest. |
| `arcgis_rest` | CCT Open Data Service layers (service requests, zoning, assets, building plans) | Daily (service requests), monthly (others) | `objectid` + edit date field | `resultOffset` paging; `f=geojson`; request `outSR=4326` and also store native SR. |
| `file_drop` | Stats SA CSV/XLSX, DBE Master List (DataFirst), CPI average prices | Manual register + monthly check | File hash | Some DataFirst files need login → download manually into `inbox/` bucket; connector picks up. |
| `geofile` | MDB boundaries, WorldPop GeoTIFF | Manual per release | Hash | Large; stored once per vintage. |
| `osm` | Geofabrik `south-africa-latest.osm.pbf` | Manual download into the inbox | Extract date | Geofabrik's `robots.txt` asks automatic clients not to download PBF files. Filter with osmium tag filters per domain. |
| `pdf_document` | AGSA, DWS Drop reports, PMBEJD, NEIMS, university handbooks | Watch listing page weekly | URL + hash | Store PDF; text/layout extraction in clean step; AI extraction where tables fail. |
| `openaq` | OpenAQ v3 | Hourly | `datetime` | Check ZA station coverage first. |
| `adzuna` | Job adverts `jobs/za/search` | Daily | `created` | Rate-limited; store full advert JSON. |
| `eskomsepush` | Load-shedding status and area schedules | Hourly for status, daily for schedules | — | Paid quota; cache aggressively. |
| `manual_restricted` | Deeds extract, MFL, NAEIS PAIA response | Manual upload | Hash | Registry flags `personal_data: yes` → special path (§4.4). |

### 2.2 Fetch rules
- Every request sends a project User-Agent with a contact address owned by the project.
- Respect `robots.txt` and API terms. No scraping of sources whose terms forbid it.
- Back-off and retry 3 times; then mark fetch failed and keep the previous release live.
- Write bytes first, then the manifest. A fetch without a manifest is invalid and is deleted by the nightly sweep.
- Same sha256 as previous fetch → manifest only, no downstream materialisation.

## 3. Raw zone (storage)

```
s3://pi-raw/
  {source_id}/
    {fetch_ts:YYYYMMDDTHHMMSSZ}/
      {sha256}.{ext}
      manifest.json
s3://pi-inbox/          # manual drops (DataFirst, PAIA responses)
s3://pi-quarantine/     # files that failed parse or schema
```

- Object lock (write-once) on `pi-raw`.
- Bucket encryption on. `pi-raw/restricted/*` prefix for personal-data sources with separate IAM policy.
- Lifecycle: keep all versions for open sources; restricted sources keep raw only as long as the licence or PAIA terms allow.

## 4. Clean → staged

### 4.1 Generic steps (every source)

1. **Parse** to a dataframe or GeoDataFrame. Encoding detection (`charset-normalizer`); XLSX via `openpyxl`, reading every sheet; SHP/GeoJSON via `pyogrio`.
2. **Rename** columns to `snake_case`. Mapping file per source in repo.
3. **Cast** types. If cast is lossy, keep `_orig_<col>` as text.
4. **Add lineage columns**: `_source_id`, `_raw_path`, `_fetch_ts`, `_row_num`, `_staged_run_id`.
5. **Geometry**: validate (`make_valid`), set CRS. Store geometry in EPSG:4326 and a projected copy in EPSG:32734 / 32735 (UTM 34S / 35S) or Lo-band (Hartebeesthoek94) for distance/area work. Cape Town → UTM 34S.
6. **Text**: trim, normalise Unicode (NFC), standardise null tokens (`""`, `"-"`, `"N/A"`, `"n/a"`, `"#N/A"`) to null and record count.
7. **Pandera check**. Failure → partition goes to quarantine with report; downstream assets for this source skip this partition.

### 4.2 South Africa source-specific cleaning rules

Rules live in `platform/cleaning/za_rules.py`, each with an ID, a test and a note that appears in methods docs.

| ID | Source | Problem | Rule |
|---|---|---|---|
| ZA-01 | DBE Master List of Schools | Eastern Cape `GIS_lat` and `GIS_long` swapped | If `province = EC` and `lat > 0` or `lon < 0`: swap. Test: all points fall inside ZA boundary after fix. |
| ZA-02 | Any point data | Coordinates outside South Africa or in the sea | Point-in-polygon against national boundary + 1 km buffer; outside → null geometry, flag `geo_invalid`. |
| ZA-03 | Municipal Money | v1 and v2 cubes overlap from 2019/20 | Use `v2` for FY ≥ 2019/20, `v1` before; never sum across both. |
| ZA-04 | Municipal Money | Amount types (`ORGB` original budget, `ADJB` adjusted, `AUDA` audited actual, `IBY1` etc.) | Keep `amount_type` as dimension; never aggregate across types. |
| ZA-05 | Municipal Money / vulekamali | Fiscal year conventions differ | Municipal FY = 1 Jul–30 Jun; national/provincial FY = 1 Apr–31 Mar. Store `fy_label` and `fy_start` per row. |
| ZA-06 | Any money | Rand formatting `R 1 234 567,89`, `1,234,567.89`, `R1.2m`, `(123)` negatives | Parser handles space and comma thousands, comma decimals, `m`/`bn` suffix, bracket negatives; keep `_orig`. |
| ZA-07 | Municipalities | Codes changed through demarcation (mergers, e.g. 2016) | Map to MDB code + vintage; keep `muni_code_orig`. Successor table `muni_lineage(from_code, to_code, effective_date, share)`. |
| ZA-08 | Wards | Ward IDs are 8-digit codes tied to vintage (2016 vs 2021) | Store `(ward_id, vintage)`; never join across vintages without crosswalk. |
| ZA-09 | Census 2022 | Suppressed small cells | Keep as null with `suppressed=true`; never impute. |
| ZA-10 | eTenders OCDS | Duplicate releases, amendments | Compile to latest record per `ocid` using OCDS merge rules; keep all releases in staged. |
| ZA-11 | eTenders OCDS | Supplier names vary (`(PTY) LTD`, `Pty Ltd`, `CC`, trading-as) | Normalise legal suffix into separate column; keep raw name. Registration number primary key when present. |
| ZA-12 | CCT service requests | Status changes produce several rows per notification | Collapse to one row per notification with `opened_at`, `closed_at`, `status_history jsonb`. |
| ZA-13 | CCT service requests | Location sometimes suburb only | `geo_precision` = `point` / `suburb` / `none`; suburb → suburb polygon, not centroid, for spatial stats. |
| ZA-14 | Load-shedding | Area names differ between Eskom-direct and municipal supply areas | Separate `supply_authority`; map area polygons per authority. |
| ZA-15 | PMBEJD / CPI | Basket composition changes | Store `basket_version`; series break flag when version changes. |
| ZA-16 | AGSA reports | Opinion labels written in prose | Controlled vocabulary: `unqualified_no_findings`, `unqualified_with_findings`, `qualified`, `adverse`, `disclaimed`, `outstanding`. AI extraction maps prose → label with quote. |
| ZA-17 | DWS Drop reports | Scores per water supply system, WSA names inconsistent | Resolve WSA name → municipality code (WSAs are municipalities or water boards). |
| ZA-18 | Adzuna adverts | Same advert from several boards | Near-duplicate detection (MinHash on description + employer + 14-day window); keep `dedup_group`. |
| ZA-19 | Deeds extract | Owner names, ID numbers | Drop identifiers at clean step. Keep only parcel, date, price, property type. Hash parcel ID with project salt if not public. |
| ZA-20 | Any dates | Mixed `DD/MM/YYYY`, `YYYY/MM/DD`, Excel serials | Parse with explicit day-first; Excel serial base 1899-12-30; ambiguous → null + flag. |
| ZA-21 | Province names | `KZN`, `KwaZulu-Natal`, `Kwazulu Natal`, `GP`/`Gauteng` | Map to Stats SA province codes 1–9 and ISO 3166-2:ZA. |

### 4.3 PDF clean path

```mermaid
flowchart LR
  P[PDF in raw] --> T1[pdfplumber / PyMuPDF\ntext + layout per page]
  T1 --> T2{Table detected\nand parsed?}
  T2 -- yes --> ST[staged table]
  T2 -- no --> AI[Claude extraction\nJSON schema + quote per field]
  AI --> QV{Quote found in page text?}
  QV -- yes --> NP[Re-parse numbers from quote in code] --> ST
  QV -- no --> RQ[review queue]
```

Batch API for backfills (e.g. all AGSA MFMA reports since 2015-16; all Blue/Green Drop reports).

### 4.4 Restricted / personal-data path
- Lands in `pi-raw/restricted/`.
- Clean step drops direct identifiers (ZA-19) before writing to staged.
- Staged table for restricted source lives in Postgres schema `stg_restricted` with row-level security; only aggregated outputs flow on.
- Registry record must hold legal basis (POPIA s15 public record, s27(1)(d) research, or Regulator exemption) and retention end date.

## 5. Transform → harmonised

### 5.1 Geography

| Table | Content | Build |
|---|---|---|
| `geo.boundary` | Province, district, local municipality, ward (2016, 2021 vintages), Census 2022 main place / sub-place, CCT suburbs | MDB + Stats SA + CCT files |
| `geo.crosswalk` | Weights between any two boundary sets | Population-weighted using WorldPop 100m raster; area-weighted fallback flagged |
| `geo.h3_cell` | H3 res 8 (~0.7 km²) for metros, res 7 for rural, with population | WorldPop zonal sum calibrated to Stats SA ward SAPE totals |
| `geo.muni_lineage` | Demarcation history | ZA-07 |

Every harmonised fact row has: `h3_r8` (where point-level), `ward_2021`, `local_muni`, `district`, `province`, `geo_precision`.

### 5.2 Time

`dim.period(period_id, grain, start_date, end_date, muni_fy, national_fy, quarter_label)`.
Municipal quarter Q1 = Jul–Sep. National quarter Q1 = Apr–Jun. Both labels stored.

### 5.3 Money

- `amount_nominal_zar` always.
- `amount_real_zar` = nominal × (CPI_base / CPI_period), base = latest full year, CPI from Stats SA P0141 headline. Deflator version stored.
- Per-capita values use population from `geo` for the same period; population source recorded.

### 5.4 Entities

| Entity type | Primary key source | Resolution method |
|---|---|---|
| `municipality` | MDB code | Deterministic + lineage |
| `school` | DBE EMIS number | Deterministic; OSM match by Splink for missing coordinates |
| `facility_health` | MFL ID (if obtained) else generated | Splink: name tokens + type + H3 res 9 neighbourhood |
| `supplier` | Registration number when in OCDS; else generated | Splink: normalised name + registration number + address |
| `pollution_source` | AEL number when known; else generated | Splink across permit list, OSM industrial, NAEIS summary |
| `employer` | Generated | Splink on Adzuna company names |
| `programme` | SAQA qualification ID | Deterministic |

### 5.5 Codes and taxonomies

| Dimension | Standard |
|---|---|
| Municipal finance item | mSCOA segments (as in Municipal Money v2) |
| Procurement category | CPV (OCDS `items.classification`), else AI-assigned with confidence |
| Occupation | OFO 2021 (DHET), linked to ISCO-08 |
| Skills | ESCO URIs + project competency taxonomy |
| Province | Stats SA code + ISO 3166-2:ZA |
| Audit opinion | ZA-16 vocabulary |

### 5.6 Conflicts

Written to `harm.source_conflict` (schema in `01`). Examples expected early:
- Municipal Money audited actual vs AGSA report figure.
- DBE school coordinates vs OSM school polygon > 500 m apart.
- Facility in MFL vs not in OSM, and reverse.

## 6. Storage design

### 6.1 Physical layout

| Layer | Store | Path / schema | Partitioning | Format |
|---|---|---|---|---|
| raw | Object storage | `pi-raw/{source}/{fetch_ts}/` | by fetch | original |
| staged | Object storage | `pi-lake/staged/{source}/release={id}/` | release | Parquet (zstd), GeoParquet |
| harmonised | Object storage + Postgres | `pi-lake/harm/{table}/`; Postgres schema `harm` | period, province | Parquet; PostGIS tables for spatial joins |
| domain | Postgres + object storage | schema `dom_{product}`; `pi-lake/domain/{product}/{release_tag}/` | release_tag | Tables + Parquet snapshot |
| contracts | Postgres | schema `contracts`, table per contract with `contract_version` | version | Views over pinned domain release |
| claims | Postgres | schema `claims` | — | Append-only tables |
| serving | Postgres read replica + object storage | schema `serve`; `pi-public/` bucket for exports and PMTiles | release | Tables, PMTiles, CSV, GeoParquet |
| audit | Postgres | schema `audit` (`transform_run`, `ai_call`, `review_action`) | month | Append-only |

### 6.2 Postgres conventions
- PostGIS geometry columns `geom` (4326) + `geom_utm` (projected); GiST index on both.
- H3 columns as `h3index` (h3-pg extension) with btree index.
- Every table has `_source_ids text[]`, `_transform_run_id uuid`.
- Restricted schemas use row-level security policies keyed to role.

### 6.3 Sizing estimate (Cape Town first, national tables included)

| Data | Rough size |
|---|---|
| Municipal Money all cubes, national | < 5 GB |
| eTenders OCDS all releases | 5–20 GB JSON raw |
| CCT service requests (multi-year) | 1–5 GB |
| WorldPop ZA 100m | < 1 GB |
| OSM ZA PBF | ~1 GB per weekly snapshot (keep 4 + monthly) |
| PDFs (AGSA, DWS, PMBEJD, handbooks) | < 10 GB |
| Adzuna adverts per year | < 5 GB |

Fits one managed Postgres (4 vCPU, 16 GB) + object storage for Phase 0–3.

## 7. Orchestration (Dagster)

| Asset group | Partitions | Trigger | Freshness policy |
|---|---|---|---|
| `raw__*` | per fetch | Schedules from registry cadence; sensors for `pi-inbox` | Alert if older than 2 × cadence |
| `staged__*` | per source release | Upstream materialised | — |
| `harm__geo` | per boundary vintage | Manual on new vintage | — |
| `harm__facts_*` | period | Upstream staged | — |
| `dom_{product}__*` | release_tag | Manual release or schedule | Per product |
| `contracts__*` | version | Release action | — |

Failure handling: a failed partition blocks only its downstream; other sources continue. Quarantine report posted to the review queue.

## 8. How the pipeline meets the board's goals

| Board goal (section) | Pipeline mechanism |
|---|---|
| Preserve original record (13) | Write-once raw zone; `_orig` columns; staged rebuildable |
| Transformations traceable (13) | Rule IDs ZA-xx; `transform_run`; row lineage columns |
| Harmonise only comparable concepts (13) | v1/v2 separation (ZA-03); amount types not aggregated (ZA-04); vintages not mixed (ZA-08) |
| Record source disagreement (13) | `harm.source_conflict` |
| Make missingness visible (14, 12) | Suppressed cells stay null (ZA-09); `geo_precision`; coverage metrics per release |
| Distinguish verified / reported / estimate / inference (14) | `evidence_kind` carried from source registry through to claims |
| Data minimisation, re-identification risk (15) | Restricted path (§4.4); identifiers dropped at clean; k=10 suppression at serve |
| Respect licences (15) | Registry licence field; publish-step allowlist; OSM ODbL noted on exports |
| Do not build because a dataset exists (17) | Connectors only built for sources referenced by a product with a passed DATA gate |

## 9. Worked example: Cape Town water reliability (05)

```mermaid
sequenceDiagram
  participant DG as Dagster
  participant CCT as CCT ArcGIS REST
  participant RAW as raw zone
  participant STG as staged
  participant HAR as harmonised
  participant DOM as dom_infrastructure
  participant CON as contracts
  DG->>CCT: daily: service requests edited since last run
  CCT-->>DG: GeoJSON pages
  DG->>RAW: bytes + manifest (sha256)
  DG->>STG: parse, rename, ZA-12 collapse status rows, ZA-13 geo_precision, Pandera
  DG->>HAR: add ward_2021, h3_r8, muni FY quarter; classify request type → service + fault class
  DG->>DOM: m_service_reliability: water fault notifications per 1,000 people per H3 per month, median time-to-close
  DOM->>DOM: privacy filter (k=10), coverage metrics (% rows with point geometry)
  DOM->>CON: publish service_reliability_index v1 (consumed by 11 Social Vulnerability)
```

Limitations published with this output: service requests measure *reported* faults, so reporting rates differ by area; requests with suburb-only location are spread over the suburb polygon; outages from load-shedding are a separate series.

## 10. Data quality metrics published per release

| Metric | Example |
|---|---|
| Rows fetched / staged / quarantined | 412,093 / 411,870 / 223 |
| Geo coverage | 94.1 % point, 5.2 % suburb, 0.7 % none |
| Entity link rate | Schools 99.8 % (EMIS), facilities 87 % (Splink) |
| Conflicts open | 31 |
| Freshness | Latest source date per input |
| Suppressed cells | Count per output table |

(Example numbers are illustrative placeholders, not measured values.)
  