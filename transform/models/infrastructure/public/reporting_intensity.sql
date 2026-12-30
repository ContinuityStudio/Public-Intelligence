-- PUBLIC, PROXY: how much a ward reports in general (INF-04, INF-08). Show it next to the water rate, never alone.
select
    ward_2026,
    month,
    case when not {{ is_small('reports') }} then reports end as reports,
    case when not {{ is_small('reports') }} then per_1000 end as per_1000,
    population,
    {{ is_small('reports') }} as suppressed,
    label,
    is_provisional,
    case when is_provisional or ward_2026 = 'unknown' then 'low' else 'medium' end as confidence,
    _source_ids,
    _raw_paths,
    {{ transform_run_id() }} as _transform_run_id
from {{ ref('m_reporting_intensity') }}
