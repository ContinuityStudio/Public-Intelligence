# 19 Electricity: scoping note for Cape Town

Card: [SEED-02](https://github.com/ContinuityStudio/Public-Intelligence/issues/50). Measured on 30 December 2026.
This note covers sources only. The problem, the users and the reporting-bias literature are in
[`05-infrastructure/research.md`](../05-infrastructure/research.md).

## 1. Answer

**Electricity can meet the coverage bar ([`03` §6.1](../../architecture/03-evidence-governance-controls.md#61-coverage-bar)) in Phase 1 for part of the city only.**
It does not meet the bar today.

| Part of the bar | Can it be met? | Why |
|---|---|---|
| Ward-level indicator with history | Yes, where the City supplies | Fault reports since January 2023. 82% of them have coordinates. |
| Links to Place, Topic and Source | Yes | Same source and place keys as water. The topic is already in the taxonomy. |
| Epistemic status on every claim | Yes | Status is *reported*, as for water: a report is not a confirmed outage. |
| Gates, methods page and caveats | Not yet | The City's terms name no licence. A method reviewer must sign. |

Three rules follow from the data:

1. **Take the ward from the coordinates, never from the `Ward` field.** The field is wrong for most electricity reports (section 3).
2. **Do not show a fault rate for areas that Eskom supplies.** Residents there report to Eskom, so a low number would look like good supply (section 4).
3. **Say "reports", not "outages".** One outage can cause many reports or none.

This updates the earlier verdict in `05-infrastructure/research.md` that electricity is not ready. That verdict still
holds for the whole city. It does not hold for City-supplied areas, once Eskom areas are shown as *not covered*.

## 2. Sources

"City terms" means the [City of Cape Town open data terms of use](https://www.capetown.gov.za/General/Terms-of-use-open-data).
They name no licence, so nothing can be published until the City confirms reuse in writing.

| Source | Coverage and cadence | Grain | Link to place and time | Licence | State |
|---|---|---|---|---|---|
| C3 service requests (`cct_service_requests`, registered) | January 2023 to now, daily | One report | Coordinates, created and completed dates | City terms | **Use.** Already ingested for water. |
| [Electricity supply areas](https://services6.arcgis.com/nyYfO9SxHU2ChQd9/arcgis/rest/services/Theme_Based/ODP_SPLIT_1/FeatureServer/3) | 21 polygons: 10 Eskom, 11 City. No stated cadence | Area | Polygon overlay on wards. No date | City terms | **Use, with a caveat.** Does not cover the whole city (section 4). |
| Load-shedding status (`Loadshedding_Extended_Status`, City portal) | Rows from May 2023 | Stage, start and end | Time only. No place: one stage for the whole city | City terms | Context only. |
| Load Shedding Blocks (`ODP_SPLIT_7`, layer 13, City portal) | Not stated | Block | Polygon | City terms | Context only. Combined with the status table and the City's schedule, it could say when a block was due to be off. |
| Loadshedding Schedule 2018 to 2025 (City portal) | 2018 to 2025 | Listed, not opened | Not checked | City terms | Not checked. |
| City planned-maintenance notices | News posts on capetown.gov.za, for example [Century City](https://www.capetown.gov.za/Media-and-news/City%20advises%20of%20planned%20electricity%20supply%20maintenance%20in%20Century%20City,%20surrounds). Weekly lists were found for 2021 and 2022 only | Street or area, in text | Would need text extraction and place matching | Website terms, not checked | **Do not use yet.** No dataset was found. |
| Eskom outages, maintenance and load reduction | No open dataset found. Press reports carry [weekly load-reduction lists](https://www.citizen.co.za/news/south-africa/these-cape-town-areas-will-experience-load-reduction-this-week-4-november-2025) | Suburb, in text | Text only | Not checked | **Gap.** Ask Eskom. |
| Billing and prepaid electricity by suburb, household connections, distribution capacity, public lighting, substation load profiles (City portal) | Differs by dataset | Suburb, site or substation | Suburb names must match the gazetteer | City terms | Listed on the portal, not profiled. Candidates for a second indicator. |

EskomSePush data cannot be republished under its licence. See `05-infrastructure/research.md`.

## 3. What the service requests contain

Between July 2025 and June 2026 the City logged 1,115,580 requests across 925 complaint types. The main electricity types:

| Complaint type | Reports |
|---|---:|
| No Power | 114,916 |
| Street Lights, single light out | 50,912 |
| Street Lights, all lights out | 47,892 |
| Cable Exposed | 3,273 |
| Low Voltage and/or Shocks | 1,759 |
| No Power, single unit | 1,061 |
| Cable Fault | 520 |
| No Power, multiple units | 307 |

The supply-fault group (all "No Power" types, low and high voltage, cable faults and exposed cables) has **121,885**
reports. Of these, 100,009 (82%) have coordinates and 121,870 have a completion date.

"No Power" reports per calendar year: 128,159 in 2023, 133,053 in 2024, 96,662 in 2025 and 119,570 in 2026 to date.
Do not read this as a trend in supply. Load-shedding and reporting habits changed over the same years.

**The `Ward` field cannot be used.** For "No Power" reports from March to June 2026, values 1 to 20 dominate. A sample of
2,790 reports from three short periods was checked against the 2026 ward polygons:

- 2,012 reports had both a ward value and a point inside a ward. Only 562 (28%) agreed.
- 768 reports had no ward value.
- By coordinates, the reports fell in 102 different wards.

The values may belong to another numbering, such as subcouncils. This is not confirmed. Ask the City.

## 4. Areas the City does not supply directly

The supply-area layer was laid over the 118 wards of 2026:

| Share of ward area marked Eskom | Wards | Ward numbers |
|---|---:|---|
| 90% or more | 30 | 6, 13, 16, 17, 18, 20, 22, 24, 35, 36, 42, 87, 89, 91, 93, 94, 95, 96, 97, 98, 104, 105, 106, 107, 108, 109, 113, 114, 117, 118 |
| Between 10% and 90% | 20 | 1, 4, 5, 7, 8, 12, 14, 19, 23, 25, 26, 28, 31, 32, 76, 88, 90, 99, 101, 102 |
| Under 10% | 68 | All others |

- These are shares of **land area**, not of homes. A ward can be mostly Eskom by area and mostly City by households.
- **Under 10% does not prove City supply.** The layer has no polygon for most of the central and southern city. Of 2,092
  sampled reports, 1,821 fell in no polygon, 153 in a City polygon and 118 in an Eskom polygon.
- Reports to the City also come from Eskom areas, so a report does not show who supplies the address.

**Display rule proposed:** in the 30 wards, show *not covered: supplied by Eskom*. In the 20 split wards, show the count
with a warning and no rate. Elsewhere show the rate, and say that the supplier is assumed until the City confirms it.

## 5. First indicator proposed

**Electricity supply fault reports per 1,000 residents, by ward and month, since January 2023.**

- Numerator: the supply-fault group in section 3, one count per notification number, ward from coordinates.
- Show the share of reports without coordinates beside it. They cannot be placed in a ward.
- Denominator: the same population estimate as the water indicator.
- Leave out street lights. They are a separate service and a good second indicator.
- Reuse the water method, including suppression, late-arriving data and the reporting-bias caveat.

## 6. What must happen first

1. Written permission from the City to reuse its data. The same request covers water.
2. Ask the City what the `Ward` values mean, and who supplies the areas with no polygon.
3. Register the supply-area layer. A proposed entry is below. It is not loaded.
4. Map the complaint types to the `electricity` topic, and get the method reviewed.
5. Ask Eskom for outage data by area. Without it, about a quarter of wards stay *not covered*.

```yaml
id: cct_electricity_supply_areas
title: City of Cape Town electricity supply areas (City and Eskom)
publisher: City of Cape Town
connector: arcgis_rest
endpoint: https://services6.arcgis.com/nyYfO9SxHU2ChQd9/arcgis/rest/services/Theme_Based/ODP_SPLIT_1/FeatureServer/3
licence: City of Cape Town open data terms of use (https://www.capetown.gov.za/General/Terms-of-use-open-data)
legal_basis: open data publication by the City
geography: polygon
personal_data: none
sensitivity: public
quality_notes: >
  21 polygons (10 Eskom, 11 City). Most of the central and southern city has no polygon,
  so a missing polygon does not mean City supply.
```
