-- Exact reports per H3 cell, ward, half-year and measure group (INF-17). Internal: never served.
-- A cell that crosses a boundary has one row per ward. The ward is 'unknown' outside every ward.
select
    q.h3_r8,
    r.ward_2026,
    m.period_start,
    r.measure_group,
    count(*) as reports,
    {{ union_lists('r._source_ids') }} as _source_ids,
    {{ union_lists('r._raw_paths') }} as _raw_paths
from {{ ref('int_water_fault_report') }} r
join {{ ref('harm_service_request') }} q using (notification_id)
join {{ ref('int_located_month') }} m on m.month = r.month and m.is_included
where q.h3_r8 is not null
group by q.h3_r8, r.ward_2026, m.period_start, r.measure_group
