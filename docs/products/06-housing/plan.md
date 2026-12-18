# 06 — Housing Intelligence: Affordability & Displacement

## 1. Question
Where is housing becoming unaffordable, and which households or communities face increasing pressure to move?

## 2. Sources and connectors

| Source type | Connector | Notes |
|---|---|---|
| Rental and sale prices | Deeds/transfer registry (`file_drop`), listing data (`web_listing` or licensed feed) | Listings ≠ transactions; keep separate |
| Household income | `census`, household surveys | Usually lower frequency than prices |
| Housing stock and condition | census, building footprints | |
| Zoning and rezoning | `arcgis_rest`, council minutes (`pdf_document`) | AI extraction of rezoning decisions |
| Permits and development activity | `file_drop` / portal | Building plan approvals |
| Transport access | shared travel-time service | |
| Tenure | census | |
| Public housing supply + waiting lists | `pdf_document`, data requests | Often aggregated |
| Displacement indicators | address-change data (if lawfully available, aggregated), eviction court records (aggregated) | High sensitivity |

## 3. Pipeline

```mermaid
flowchart LR
  TR[Transfers] --> ST[stg_transfer] --> HT[h_transaction\ngeocoded to parcel/H3]
  LI[Listings] --> SL[stg_listing] --> DD[Dedup listings\nsame property re-listed] --> HL[h_listing]
  CE[Census] --> HC[h_household_income\nh_tenure]
  ZO[Zoning + minutes] --> AX[AI extraction:\nrezoning decisions] --> HZ[h_zoning_change]
  PE[Permits] --> HP[h_permit]
  HT & HL --> MP[m_price_index\nrepeat-sales / hedonic by unit]
  MP & HC --> MA[m_affordability\nprice-to-income, rent-to-income]
  HZ & HP & MA --> MDV[m_development_vs_affordability]
  DISP[Displacement indicators\naggregated] --> MDP[m_displacement_evidence]
```

## 4. Core entities
- `transaction(txn_id, parcel_id, h3, date, price, property_type)`
- `listing(listing_id, dedup_group, h3, first_seen, last_seen, ask_price, rent_or_sale, bedrooms)`
- `zoning_change(change_id, parcel_ids, from_zone, to_zone, decision_date, quote, doc_id)`
- `affordability(unit_id, period, median_price, median_rent, median_income, ratio, ci_low, ci_high, n_obs)`

## 5. Analysis
- Price index by unit (repeat-sales where enough transactions; median with confidence interval otherwise; `n_obs` always published).
- Affordability ratios with income interpolated to price period; interpolation method recorded.
- Development intensity vs affordability change (association only).
- Public housing supply vs need.

## 6. AI integration
- **A** Rezoning decisions and approvals from council minutes.
- **C** Listing deduplication support (text similarity notes); dedup decision is deterministic + Splink.
- **E** Narrative.

## 7. Cross-product interfaces
- **Publishes:** `affordability_pressure` (to 11).
- **Consumes:** travel-time matrices, geography, population.

## 8. Validation and boundary enforcement
- Board boundary: *rising prices do not prove displacement.* `m_price_index` claims are `observation`; displacement claims require evidence from `m_displacement_evidence` and are `explanation`-level, analyst-authored only.
- Minimum transactions per unit-period; below → suppress or widen unit.
- Eviction and address-change data only at aggregated level; never parcel-level.

## 9. MVP slice
One city, transfers + census income → price-to-income map by ward with `n_obs` and confidence intervals.

## 10. Open decisions and risks
- Listing data licensing; scraped listings may breach terms.
- Income data is often several years old; temporal mismatch must be shown.
