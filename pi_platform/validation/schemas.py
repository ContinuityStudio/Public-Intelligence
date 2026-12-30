"""Pandera schemas for staged tables. A failed check quarantines the release."""

from __future__ import annotations

import pandera.pandas as pa

LINEAGE = {
    "_source_id": pa.Column(str, nullable=False),
    "_raw_path": pa.Column(str, nullable=False),
    "_fetch_ts": pa.Column(str, nullable=False),
    "_row_num": pa.Column(int, pa.Check.ge(0), nullable=False),
    "_staged_run_id": pa.Column(str, nullable=False),
}

SCHEMAS: dict[str, pa.DataFrameSchema] = {
    "cct_service_requests": pa.DataFrameSchema(
        {
            "notification_id": pa.Column("Int64", nullable=False),
            "object_id": pa.Column("Int64", nullable=False, unique=True),
            "complaint_type": pa.Column(str, nullable=True),
            "ward_reported": pa.Column(str, nullable=True),
            # Cape Town metro bounding box, generous. Out-of-box points are a data error.
            "latitude": pa.Column(float, pa.Check.in_range(-34.5, -33.3), nullable=True),
            "longitude": pa.Column(float, pa.Check.in_range(18.2, 19.2), nullable=True),
            "created_on": pa.Column("datetime64[ns, UTC]", nullable=False),
            "changed_on": pa.Column("datetime64[ns, UTC]", nullable=True),
            "completed_on": pa.Column("datetime64[ns, UTC]", nullable=True),
            **LINEAGE,
        },
        strict=False,
        coerce=False,
    ),
    "cct_wards_2026": pa.DataFrameSchema(
        {
            "object_id": pa.Column("Int64", nullable=False, unique=True),
            "ward_name": pa.Column(str, pa.Check.str_matches(r"^\d{1,3}$"), nullable=False, unique=True),
            "ward_year": pa.Column("Int64", nullable=False),
            "geometry_geojson": pa.Column(str, nullable=False),
            **LINEAGE,
        },
        strict=False,
    ),
    "cct_official_suburbs": pa.DataFrameSchema(
        {
            "object_id": pa.Column("Int64", nullable=False, unique=True),
            "suburb_key": pa.Column("Int64", nullable=False, unique=True),
            "suburb_name": pa.Column(str, pa.Check.str_length(min_value=1), nullable=False),
            "geometry_geojson": pa.Column(str, nullable=False),
            **LINEAGE,
        },
        strict=False,
    ),
}
