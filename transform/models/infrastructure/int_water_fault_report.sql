-- One row per service request that counts as a water fault, with its measure group and ward.
-- Reports with no point, or a point outside every ward, are 'unknown'. The reported ward is not
-- used: its delimitation (2021 or 2026) is not stated by the source.
select
    r.notification_id,
    r.complaint_type,
    g.measure_group,
    coalesce(r.ward_2026_from_point, 'unknown') as ward_2026,
    r.created_date,
    cast(r.created_month as date) as month,
    r.days_to_complete,
    r.completed_date,
    r.geo_precision = 'point' as has_point,
    r._source_ids,
    r._raw_paths
from {{ ref('harm_service_request') }} r
join {{ ref('c3_water_measure_group') }} g using (complaint_type)
