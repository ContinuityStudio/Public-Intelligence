-- PUBLIC: how many reports would be normal per ward, month and measure group (INF-16).
-- Contract water_fault_expected.v1. It holds no counts: join water_fault_reports for them.
with lineage as (
    select {{ union_lists('_source_ids') }} as _source_ids, {{ union_lists('_raw_paths') }} as _raw_paths
    from {{ ref('m_water_fault_reports') }}
)
select
    e.ward_2026,
    cast(e.month as date) as month,
    e.measure_group,
    {% for part in ['low', 'expected', 'high'] -%}
    round(nullif(e.range_{{ part }}, 'nan'::double), 1) as range_{{ part }},
    {% endfor -%}
    e.band,
    e.no_band_reason,
    e.is_provisional,
    case when e.band is null then 'low' else 'medium' end as confidence,
    l._source_ids,
    l._raw_paths,
    {{ transform_run_id() }} as _transform_run_id
from {{ ref('m_water_fault_expected') }} e cross join lineage l
