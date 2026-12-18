# 05 — Infrastructure Intelligence: Public Services

## 1. Question
Where are essential services available, reliable and adequate relative to the people who depend on them?

## 2. Sources and connectors

| Source type | Connector | Format | Notes |
|---|---|---|---|
| Water, electricity, sanitation, road networks | `arcgis_rest`, `osm`, `file_drop` | GeoJSON, shapefile | Asset layers |
| Service interruption notices | `web_listing`, utility APIs, social posts from official accounts | HTML, JSON, text | Unstructured; needs extraction |
| Maintenance and repair records | `file_drop` | CSV | Often only via data request |
| Infrastructure investment | from 04 Civic contract | — | `capital_spend_by_unit` |
| Asset condition | `pdf_document` (asset management plans) | PDF | AI extraction |
| Settlements, population growth | census, building footprints | Raster/vector | Shared population dimension |
| Household service access (census questions) | `census` | CSV | Self-reported access; distinct from asset presence |

## 3. Pipeline

```mermaid
flowchart LR
  N[Network layers] --> SN[stg_asset] --> HA[h_asset\nwith H3 + boundary]
  I[Interruption notices] --> AX[AI extraction:\narea, service, start, end, cause] --> SI[stg_interruption] --> GC[Geocode affected area\nto H3 cells] --> HI[h_interruption_event]
  M[Maintenance records] --> SM[stg_maintenance] --> HM[h_maintenance]
  C[Census access] --> SC[stg_household_access] --> HC[h_access_reported]
  CIV[04 capital_spend_by_unit] --> MI
  POP[population grid] --> MD
  HA & HI & HM --> MR[m_service_reliability\noutage hours per cell per period]
  HA & POP --> MD[m_demand_vs_capacity]
  MR & HC & MD & MI[m_investment_vs_need] --> MS[m_service_gap_by_unit]
```

## 4. Core entities
- `asset(asset_id, service, asset_type, geom, capacity, install_year, condition, source_ids)`
- `interruption_event(event_id, service, affected_h3 text[], start_ts, end_ts, planned bool, cause, source_quote)`
- `maintenance_job(job_id, asset_id, opened, closed, type)`
- `service_status(h3, service, period, availability, reliability_hours_lost, capacity_ratio, reported_access_pct)`

## 5. Analysis
- Reliability: outage hours per H3 cell per month; recurrence (cells with ≥ N events in 12 months).
- Capacity: demand estimate (population × per-capita norm, norm documented) vs asset capacity.
- Investment vs need: capital spend per unit compared to service gap per unit, lagged by 1–3 years.
- Growth vs provision: population change vs asset expansion by unit.

## 6. AI integration
- **A** Extract structured interruption events from notices (area names, times). Area names → geocoded by gazetteer lookup, not by the model.
- **A** Asset condition tables from asset management plan PDFs.
- **E** Narrative.

## 7. Cross-product interfaces
- **Publishes:** `service_reliability_index` (to 11), `water_sanitation_status` (to 12 ClearSkies).
- **Consumes:** `capital_spend_by_unit` from 04; population; geography.

## 8. Validation and boundary enforcement
- Board boundary: *asset presence ≠ service quality.* Store four separate measures — availability, reliability, capacity, reported experience. No combined score.
- Notice coverage bias: areas with fewer published notices may have more unreported outages. Publish notice-source coverage per area.

## 9. MVP slice
One municipality, one service (water or electricity), 24 months of interruption notices → reliability map by H3 cell with event table.

**Updated 6 Dec 2026 (first vertical slice for the whole programme):** City of Cape Town, water. Primary input is the C3 service-request layer (Jan 2023 to now; see `../../research/za-data-sources.md`), not notices. Outputs: water fault reports per 1,000 residents by ward (H3 res 8 only for months with enough coordinates), a 12-month trend, and an experimental share closed within 1/3/7 days. Spec: `domains/infrastructure/question.yaml`. Data profile: `../../research/cct-service-requests-profile.md` (coordinates and completion dates arrive late; timestamps are dates only). Notices (planned maintenance) become a second input once the request-based view ships.

## 10. Open decisions and risks
- Interruption notices may be on social media only; terms of use for collection must be checked.
- Gazetteer quality decides geocoding precision; build a local gazetteer early.
