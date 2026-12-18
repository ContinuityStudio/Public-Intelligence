# 12 — ClearSkies: Environmental Justice Intelligence

First-class product (board). Own science, exposure models, indicators and validation rules on shared infrastructure.

## 1. Question
Who is exposed to environmental harm, where does that exposure occur, how does it change over time, and how are burdens and protections distributed?

## 2. Sources and connectors

| Source type | Connector | Notes |
|---|---|---|
| Air quality measurements | `openaq`, national monitoring network API | Reference vs low-cost sensors flagged |
| Water quality | regulator reports (`pdf_document`), `file_drop` | Often PDF |
| Industrial and pollution-source locations | emissions inventory, permit registry, `osm` (industrial landuse) | Entity type `pollution_source` |
| Emissions and discharge records | pollutant release register (PRTR-style) where exists | |
| Land use | zoning layers, land-cover rasters | |
| Environmental permits, compliance, enforcement | permit registry, compliance reports (`pdf_document`) | AI extraction |
| Waste facilities | registry, `osm` | |
| Climate and weather | ERA5 reanalysis, national met service | Wind direction for source-receptor |
| Satellite air products (optional) | Sentinel-5P NO₂, aerosol optical depth | Modelled estimates, not measurements |
| Population distribution | population grid | Shared |
| Sensitive sites | 07 clinics, 09 schools | Contracts |
| Health and socioeconomic indicators | aggregated, lawful only | |
| Water and sanitation service | 05 contract | |

## 3. Pipeline

```mermaid
flowchart LR
  AQ[Air monitors] --> SAQ[stg_aq_measurement] --> QC[QC: sensor type,\ncalibration flags,\noutlier rules] --> HAQ[h_aq_hourly]
  SAT[Satellite NO2] --> HSAT[h_sat_grid\nflag: modelled]
  WX[Weather] --> HWX[h_weather_grid]
  PS[Permit / emissions registers] --> SPS[stg_source]
  CP[Compliance PDFs] --> AX[AI extraction:\nfacility, violation, date, action] --> SCP[stg_compliance]
  SPS & OSMI[OSM industrial] --> ER[Splink: source resolution] --> HPS[h_pollution_source]
  SCP --> HPS
  HAQ & HSAT & HWX --> EXP[Exposure model\nmonitor interpolation + satellite fusion\nper H3 × day]
  EXP --> M1[m_exposure\nmeasured / modelled flag]
  HPS & POP[population] --> M2[m_proximity_burden\nsources within buffers]
  HAQ & POP --> M3[m_monitoring_coverage\npeople per monitor, gaps]
  HPS --> M4[m_enforcement_vs_burden]
  M1 & M2 & SS[sensitive sites\n07 + 09] --> M5[m_sensitive_site_exposure]
  M1 & M2 & M3 & M4 & M5 --> CLAIMS[claims]
```

## 4. Core entities
- `aq_measurement(station_id, ts, pollutant, value, unit, sensor_class, qc_flags)`
- `pollution_source(entity_id, sector, geom, permit_ids, reported_emissions jsonb, source_ids)`
- `compliance_event(entity_id, date, event_type, outcome, quote, doc_id)`
- `exposure_estimate(h3, date, pollutant, value, method, evidence_kind, ci_low, ci_high)` — `evidence_kind` ∈ {measured, modelled, interpolated}
- `monitoring_coverage(unit_id, pollutant, monitors, population, nearest_monitor_km_p50)`

## 5. Analysis
- Exposure surfaces from monitors (kriging / IDW, with cross-validation error) and satellite fusion (where calibrated).
- Proximity burden: count and type of sources within distance buffers of populated cells; distance-weighted.
- Monitoring coverage vs concern: population and source density in areas with no monitor.
- Trends: exposure change over time per unit.
- Enforcement vs burden: compliance actions per source vs burden in surrounding area.
- Distribution: exposure by income band (from 11 / census) — association only.

## 6. AI integration
- **A** Compliance and water-quality report extraction.
- **C** Facility sector classification from permit descriptions.
- **D** Source entity resolution notes.
- **E** Narrative — strict rules: never say "clean" where no monitor exists; never link exposure to individual health or legal wrongdoing.

## 7. Cross-product interfaces
- **Publishes:** `exposure_indicators` (to 11).
- **Consumes:** `water_sanitation_status` (05), `sensitive_sites_clinics` (07), `school_locations_capacity` (09), population, weather.
- Board: *connect without collapsing* — ClearSkies keeps its own validation rules; contracts are inputs only.

## 8. Validation and boundary enforcement
- Board boundary: *proximity ≠ measured exposure; exposure ≠ proof of health impact or wrongdoing.* Four evidence kinds kept separate in schema: monitoring data, modelled estimates, reported incidents, causal claims.
- **Missing monitoring is shown as missing**, never interpolated past a maximum distance. Cells beyond max distance → `null` with reason `no_monitor_within_X_km`.
- Low-cost sensor data shown separately unless calibrated against a reference monitor.
- Interpolation cross-validation error published with surfaces.

## 9. MVP slice
One metro: air-quality monitors + permitted facilities + population grid →
1. monitoring coverage gaps map,
2. proximity burden by ward,
3. schools and clinics within buffers of multiple sources.
No interpolated exposure surface in MVP (needs method review).

## 10. Open decisions and risks
- Monitoring networks are often sparse and biased toward certain areas; coverage map is itself a key finding.
- Exposure modelling needs environmental science review before publishing (method gate).
- Industrial facility data may be incomplete; compliance records may be PDF-only.
