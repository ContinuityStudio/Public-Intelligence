# Test fixtures

Small extracts of real City of Cape Town open data (service requests from 1 Sep 2026 and four
2026 ward polygons), used under the City's open data terms of use. Edge cases were added on
purpose: one unpadded ward number, one "000" ward, three records without coordinates, and one
repeated Notification ID with a later edit date.

`arcgis/wards_layer.json` carries the ward layer's field list as published on 18 Dec 2026
(`ODP_SPLIT_5/FeatureServer/6?f=json`), so the schema-change check (PLT-08) runs against it.
