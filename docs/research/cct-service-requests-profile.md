# Cape Town service requests: data profile

Profiled 6 Dec 2026, for the first vertical slice (05 Infrastructure, water). The question it supports is in `domains/infrastructure/question.yaml`.

## Source

| Item | Value |
|---|---|
| Layer (tabular, all records) | `schema_jan2023_iso`, item `da3b6d46845e4671bde500e8de7e1d3e` |
| Layer (spatial, records with coordinates only) | `service_requests_2023_01_02_spatial` |
| Host | `services6.arcgis.com/nyYfO9SxHU2ChQd9` (ArcGIS FeatureServer) |
| Rows | 4,622,191 tabular; 3,340,095 spatial (Jan 2023 to early Dec 2026) |
| Page size | 1,000 rows per request (`maxRecordCount`) |
| Export formats | csv, geojson, geopackage, filegdb and others |

The two layers name their date fields differently: `CreatedOnDT / ChangedOnDT / CompletedDT` in the tabular layer, and `Created_On_Date / Changed_on / Completed_Date` in the spatial layer. The connector must map both.

## Sample: October 2026, all departments

- 108,293 requests. Paging the full month took about 3.5 minutes.
- 17,633 (16.3%) are water (`C3_Complaint_Type` starts with `WAT` or `WMM`). Sewer is a separate prefix (`SEW`). `SEW: Blocked/Overflow` alone has 11,171 requests.
- `C3_Complaint_Type` is a clean code list. `Notification_type` is free text: it holds the same codes with suffixes (`[C] IKAPA`, `[MM]`), notes such as "No water since Wednesday", and even bare notification numbers. Use only `C3_Complaint_Type`.

### Top water complaint codes (Oct 2026)

| Code | Requests |
|---|---|
| WMM: Leak at Meter/Stopcock Below 40mm | 2,695 |
| WMM: No Water Below 40mm | 2,601 |
| WAT: Leak in Road/Pavement/Undergr | 1,546 |
| WAT: Burst Pipe | 1,469 |
| WAT: Re-instatement | 1,351 |
| WMM: Damaged Meter Below 40mm | 1,329 |
| WAT: Broken Leading | 1,210 |
| WAT: Low Pressure | 1,153 |
| WAT: No Water 40mm and Above | 888 |
| WAT: Run to Waste | 609 |

### Completeness (water, Oct 2026)

| Field | Missing |
|---|---|
| Ward | 8.9% |
| Sub_Council | 1.8% |
| Coordinates | 86.4% (latest month; see lag below) |
| CompletedDT | 72.1% (latest month; see lag below) |

- Ward has 218 distinct values for 116 real wards. The same ward appears with and without zero padding ("096" and "96"), and "000" means unknown. Normalise to 3 digits.
- About 6% of rows (6,022) repeat a `Notification` ID. Deduplicate on that ID and keep the latest `ChangedOnDT`.
- 3,592 water reports share type, ward, suburb and day with another report. Most are probably several people reporting one burst. Keep them, and publish the repeat share.
- Every timestamp falls at 00:00 SAST. **Dates only, no time of day.** Time-to-close can only be measured in whole days.
- Reports are uneven across wards. The busiest ward had 471 water reports in the month, and the median ward had 37.

## The data settles over time

The City adds coordinates and completion dates weeks to months after a request is logged. Water requests by month:

| Month | Water requests | With completion date | With coordinates |
|---|---|---|---|
| 2023-10 | 21,841 | 97% | 93% |
| 2024-10 | 19,372 | 100% | 96% |
| 2025-04 | 18,920 | 72% | 87% |
| 2025-10 | 18,725 | 80% | 72% |
| 2026-04 | 17,228 | 79% | 75% |
| 2026-08 | 16,405 | 33% | 89% |
| 2026-10 | 17,814 | 28% | 14% |

What this means for the first version:

1. **Ward is the main unit, not the hex grid.** In settled months, coordinates are present for 72–96% of requests. That is not enough for a citywide hex map in every month. Ward is present for about 91%.
2. **Recent months are provisional.** The headline uses months at least 3 months old. Newer months are shown, but labelled provisional.
3. **Time-to-close is experimental.** Recorded completion fell from about 97–100% (2023–24) to 72–80% (2025–26), even in older months. We cannot tell whether work is left open, closed without a date, or recorded differently. Do not present this as a fall in performance. Ask the City first.
4. **Water volume fell from about 21.8k to 17.8k requests a month between Oct 2023 and Oct 2026.** That could be fewer faults, fewer people reporting, or channel changes. No interpretation without a reviewer.

## Ward boundaries changed in 2026

The City publishes 2026 ward boundaries (118 wards, `WARD_YEAR = 2026`). Older requests use the 2021 delimitation (116 wards). October 2026 already has requests in wards 117 and 118. In a 1 Sep 2026 sample, 32% of requests with a point gave a `Ward` that differs from the 2026 ward the point falls in. Ward numbers therefore mean different areas over time.

Harmonised rule: keep `ward_reported_code` (vintage `unknown`) and derive `ward_2026_from_point` from coordinates. Before ward trends are published, register the 2021 boundaries (MDB) and find the switch-over date.

## Questions for the City of Cape Town open data team

- Why did recorded completion dates fall from 2025? Is there a recording change?
- How long until coordinates and completion dates are final for a month?
- Do repeated `Notification` IDs mean status updates, or are they export duplicates?
- Which ward delimitation do the `Ward` values use, and from what date did they switch to the 2026 wards?

## Complaint types and topics

Service requests cut across every topic. [`taxonomy/service_request_topics.yaml`](../../taxonomy/service_request_topics.yaml) maps each complaint type to a topic, or marks it `unmapped` with a reason (SEED-03). Checked on 30 December 2026 against all 765 complaint types in the requests of July to September 2026 (313,297 rows):

| Topic | Rows |
|---|---|
| Electricity | 99,789 |
| Water and sanitation | 96,901 |
| Service requests (refuse, parks, roads, public spaces) | 38,317 |
| `unmapped` (billing, council housing repairs, law enforcement, health and other) | 78,290 |

Rows can repeat a `Notification` ID, so these are not counts of distinct requests. Older complaint types that no longer appear may still be missing from the mapping. Looking one up raises an error, so it cannot be miscounted silently.
