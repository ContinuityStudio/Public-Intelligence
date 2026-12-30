-- PUBLIC: wards and measure groups whose latest settled months are outside the expected range (INF-18).
-- Contract water_fault_signals.v1. Not a ranking: it has no score and no position.
with lineage as (
    select {{ union_lists('_source_ids') }} as _source_ids, {{ union_lists('_raw_paths') }} as _raw_paths
    from {{ ref('m_water_fault_reports') }}
)
select
    s.ward_2026,
    s.measure_group,
    s.band,
    cast(s.since as date) as since,
    cast(s.until as date) as until,
    s.months,
    'medium' as confidence,
    l._source_ids,
    l._raw_paths,
    {{ transform_run_id() }} as _transform_run_id
from {{ ref('m_water_fault_signal') }} s cross join lineage l
