# 10 — Food Access: Affordability & Proximity

## 1. Question
Can households access affordable, nutritious food within realistic travel and budget constraints?

## 2. Sources and connectors

| Source type | Connector | Notes |
|---|---|---|
| Retailer and market locations | `osm`, business registry, field surveys | Informal traders often missing |
| Food prices, basket costs | official CPI food items, published food-basket monitors, retailer price data (licensed) | Must be current and comparable |
| Household income | `census` | |
| Public transport, roads | shared travel-time service | |
| Vehicle access | `census` | Determines which travel mode applies |
| Population density | population grid | |
| Retail type | OSM tags + AI classification | supermarket / convenience / informal / market |
| Nutrition indicators | health surveys (aggregated) | Optional |

## 3. Pipeline

```mermaid
flowchart LR
  OSM[OSM shops] --> SR[stg_retailer]
  BR[Business registry] --> SR
  SR --> ER[Splink: retailer resolution] --> CL[AI: retailer type classification] --> HR[h_retailer]
  PR[Price data] --> SP[stg_price] --> NB[Normalise:\nunit price per kg/l,\nbasket definition] --> HP[h_basket_cost\nby region × period]
  TT[Travel time] & HR --> MA[m_food_proximity\nminutes to nearest full-range retailer]
  HP & INC[income] --> MB[m_basket_affordability\nbasket cost / income]
  MA & MB & VEH[vehicle access] --> MC[m_combined_food_access\ntravel cost + basket cost]
```

## 4. Core entities
- `retailer(entity_id, retail_type, geom, carries_fresh bool, confidence, source_ids)`
- `basket_cost(region_id, period, basket_def_version, cost, n_prices, comparability_flag)`
- `food_access(h3, mode, minutes_nearest_full_range, trip_cost, basket_share_of_income)`

## 5. Analysis
- Travel time to nearest full-range retailer by mode, weighted by vehicle access.
- Basket cost vs local income.
- Combined measure: (basket + trip cost) as share of income. Components kept separate in outputs.

## 6. AI integration
- **C** Retailer type classification from names/tags.
- **E** Narrative.

## 7. Cross-product interfaces
- **Publishes:** `food_basket_affordability` (to 11).
- **Consumes:** travel-time, income, population.

## 8. Validation and boundary enforcement
- Board boundary: *store locations do not prove households shop there.* No claim about shopping behaviour; outputs are "reachable within X".
- Price data freshness check: older than declared window → blocks publish.
- Basket definition is versioned; series breaks shown.

## 9. MVP slice
One city, OSM + registry retailers, one published basket series → travel time to full-range retailer + basket share of income by ward.

## 10. Open decisions and risks
- Informal food trade may be the main access route in some areas; absent from data → must be visible as a coverage gap.
- Retail price data licensing.
