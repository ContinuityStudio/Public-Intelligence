-- PUBLIC: what the fixed checks say about each ward that stands out (INF-19). No cause is stated.
-- Contract water_fault_checks.v1. The API shows it only after a person has approved the rules.
with lineage as (
    select {{ union_lists('_source_ids') }} as _source_ids, {{ union_lists('_raw_paths') }} as _raw_paths
    from {{ ref('m_water_fault_reports') }}
)
select
    c.ward_2026,
    c.measure_group,
    c.band,
    cast(c.since as date) as since,
    cast(c.until as date) as until,
    c.check_id,
    c.verdict,
    round(nullif(c.share, 'nan'::double), 2) as share,
    round(nullif(c.change_pct, 'nan'::double), 1) as change_pct,
    'low' as confidence,
    l._source_ids,
    l._raw_paths,
    {{ transform_run_id() }} as _transform_run_id
from {{ ref('m_water_fault_check') }} c cross join lineage l
