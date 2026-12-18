# 08 — Economic Opportunity: Employment Access

## 1. Question
Are economic opportunities accessible to the people and communities that need them?

## 2. Sources and connectors

| Source type | Connector | Notes |
|---|---|---|
| Employment / unemployment statistics | `census`, labour force survey | Survey-based; small-area estimates have wide intervals |
| Business and job locations | business registry, `osm`, job-advert locations | Proxy for job density |
| Income | `census` | |
| Education and skills indicators | `census`; 18 Curriculum outputs | |
| Transport routes, travel time | shared travel-time service | |
| Broadband access | regulator coverage maps, census | |
| Local economic activity | business counts, nightlights (optional) | |
| Job adverts | `web_listing` / licensed feed | Shared with 18 |

## 3. Pipeline

```mermaid
flowchart LR
  LFS[Labour stats] --> HU[h_unemployment_by_unit]
  BR[Business registry] --> SB[stg_business] --> GEO[Geocode] --> HJ[h_job_location\nestimated jobs per H3]
  JA[Job adverts] --> CL[AI: ISCO occupation coding] --> HJA[h_job_advert]
  HJA --> HJ
  BB[Broadband maps] --> HBB[h_broadband]
  TT[Travel-time matrix] --> MA
  HJ --> MA[m_job_access\njobs reachable in 45/60 min\nper H3, by mode]
  MA & HU --> MM[m_spatial_mismatch]
  MM & HBB & INC[income] --> MB[m_travel_burden\ncost share of income]
```

## 4. Core entities
- `job_location(h3, period, est_jobs, sector, method, source_ids)`
- `job_access(h3, mode, threshold_min, jobs_reachable, competing_workers, access_index)`
- `job_advert(advert_id, dedup_group, posted, employer_entity_id, isco_code, location_h3, salary_band)`

## 5. Analysis
- Cumulative opportunity measure: jobs reachable within 45/60 min by mode.
- Competition-adjusted access (jobs / competing workers).
- Spatial mismatch: units with high unemployment and low job access.
- Travel burden: estimated fare cost as share of local median income.

## 6. AI integration
- **C** Occupation coding of job adverts (shared pipeline with 18).
- **E** Narrative.

## 7. Cross-product interfaces
- **Publishes:** `job_access_index` (to 11), `labour_demand_by_occupation_region` (to 18).
- **Consumes:** travel-time matrices, `skills_supply_by_region` (from 18), geography.

## 8. Validation and boundary enforcement
- Board boundary: *geographic patterns do not explain an individual's employment status.* No individual-level outputs. Narrative blocklist on single-cause wording ("because residents lack skills").
- Survey sampling error published with all unemployment figures.

## 9. MVP slice
One metro, business-registry job estimates + GTFS → jobs reachable within 60 min by PT per H3, overlaid on unemployment by ward.

## 10. Open decisions and risks
- Job location data is weak in most jurisdictions; method choice for estimating jobs per cell needs domain review.
- Informal employment largely invisible in these sources; must be stated.
