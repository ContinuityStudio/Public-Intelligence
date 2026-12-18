# 07 — Healthcare Equity: Access & Distribution

## 1. Question
Can people realistically reach appropriate healthcare, and how does access differ across communities?

## 2. Sources and connectors

| Source type | Connector | Notes |
|---|---|---|
| Public facility list + locations | `file_drop` / health ministry API, `osm` | Master facility list; resolve against OSM |
| Population and age distribution | `census`, population grid | Shared dimension |
| Transport networks | `gtfs`, `osm` | Shared travel-time service |
| Facility capacity, staffing | `pdf_document`, data requests | Where available |
| Service availability (which services at which facility) | facility registry, `pdf_document` | AI extraction from service lists |
| Opening hours | registry, OSM | Affects reachable-at-time analysis |
| Public investment | from 04 Civic | `sector_spend_by_unit` (health) |
| Referral pathways | `pdf_document` (provincial/district policy) | Tiered facility model |
| Deprivation indicators | census | |

## 3. Pipeline

```mermaid
flowchart LR
  FL[Facility list] --> SF[stg_facility]
  OSM[OSM health] --> SO[stg_osm_health]
  SF & SO --> ER[Splink: facility resolution] --> HF[h_facility\nlevel, services, hours]
  SV[Service lists PDF] --> AX[AI extraction:\nservices offered] --> HF
  POP[Population grid by age band] --> M1
  TT[Travel-time matrix\nwalk / PT / car] --> M1[m_access_time\nby H3 × service type × mode]
  HF --> M1
  HF & POP --> M2[m_capacity_vs_need\n2SFCA catchments]
  M1 & M2 & INV[04 health spend] --> M3[m_access_change_after_investment]
```

## 4. Core entities
- `facility(entity_id, level, geom, services text[], hours jsonb, beds, staff_fte, source_ids)`
- `access_time(h3, service_type, mode, depart_window, nearest_minutes, n_within_30, n_within_60)`
- `catchment_ratio(h3, service_type, method='2SFCA', ratio, params jsonb)`

## 5. Analysis
- Travel time to nearest appropriate facility per service type (primary care, maternity, emergency), by mode.
- Population share beyond 30/60/90 min thresholds by unit and age band.
- Two-step floating catchment area (2SFCA) for capacity relative to need; parameters (catchment size, distance decay) documented and sensitivity-tested.
- Before/after comparison where new facilities or investment appear.

## 6. AI integration
- **A** Extract service lists and capacity figures from facility documents.
- **D** Facility entity-resolution notes (registry vs OSM).
- **E** Narrative.

## 7. Cross-product interfaces
- **Publishes:** `travel_time_to_care` (to 11), `sensitive_sites_clinics` (to 12).
- **Consumes:** travel-time matrices, population by age, `sector_spend_by_unit` from 04.

## 8. Validation and boundary enforcement
- Board boundary: *access indicators do not establish quality of care or health outcomes.* No outcome data joined in MVP; narrative blocklist includes "quality of care", "health outcomes" unless separate claims exist.
- No individual health data. Facility-level utilisation only if aggregated and above `k`.
- Sensitivity test: publish results under ≥ 2 parameter sets for 2SFCA.

## 9. MVP slice
One district, primary-care facilities, walk + public transport travel time → share of population beyond 60 min by ward.

## 10. Open decisions and risks
- GTFS may not cover informal transport. Without it, PT travel times overstate inaccessibility; must label coverage.
- Facility registries are often outdated; resolution with OSM and field verification needed.
