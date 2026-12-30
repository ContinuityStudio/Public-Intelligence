# Test fixtures

Small extracts of real City of Cape Town open data (service requests from 1 Sep 2026 and four
2026 ward polygons), used under the City's open data terms of use. Edge cases were added on
purpose: one unpadded ward number, one "000" ward, three records without coordinates, and one
repeated Notification ID with a later edit date.

On 30 Dec 2026 (INF-12) 143 rows were added to `arcgis/sr_rows.json`, so the file has 167 rows
that cover 26 months, `WINF` codes and a provisional period:

- **Query:** the live layer `schema_jan2023_iso/FeatureServer/0`, one request per month from
  June 2024 to July 2026, with `Ward` in 10, 43, 61 and 92, `Latitude < 0`, and
  `C3_Complaint_Type` in the `measures_groups` of `domains/infrastructure/question.yaml` or one of
  `Street Sweeping`, `Illegal Dumping`, `Damaged Bin - 240L`, `No Power` and
  `Street Lights - Single Light Out`.
- **Selection:** only points inside the four fixture wards. For each month, the lowest `ObjectId`
  values: up to two informal-settlement water codes, three other water codes and one other code.
- **Privacy:** `Notification_type` is free text at the source. It is replaced by the notification
  number, and rows handled by a named person's work centre are left out.
- **Provisional months:** the latest record is from 1 Sep 2026, so June 2026 onwards is provisional
  under the three-month rule.
- **Kept on purpose:** one row has the completion date `-9223372036855`, a "no date" marker from
  the publisher's own export. Staging must read it as missing.

`arcgis/wards_layer.json` carries the ward layer's field list as published on 18 Dec 2026
(`ODP_SPLIT_5/FeatureServer/6?f=json`), so the schema-change check (PLT-08) runs against it.

On 30 Dec 2026 `arcgis/suburbs_rows.geojson` was added: 50 of the City's 778 official suburbs, mostly
the ones named in the AI-03 gold set. Query: `ODP_SPLIT_5/FeatureServer/3` with `outSR=4326`,
`maxAllowableOffset=0.0002` and `geometryPrecision=5`, so the outlines are simplified. Only five of
them lie in the four fixture wards. `arcgis/suburbs_layer.json` is the field list.
