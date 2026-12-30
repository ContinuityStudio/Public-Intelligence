-- PROXY: how much a ward reports in general (INF-04). Counts every request that is not water,
-- sanitation or electricity infrastructure. Shown next to the water rate, never alone.
with general as (
    select
        coalesce(r.ward_2026_from_point, 'unknown') as ward_2026,
        cast(r.created_month as date) as month,
        r._source_ids,
        r._raw_paths
    from {{ ref('harm_service_request') }} r
    where r.complaint_type is not null
      and not exists (
          select 1 from {{ ref('c3_infrastructure_prefix') }} p
          where starts_with(lower(r.complaint_type), lower(p.prefix))
      )
)
select
    ward_2026,
    month,
    count(*) as reports,
    'proxy' as label,
    {{ is_provisional('month') }} as is_provisional,
    {{ union_lists('_source_ids') }} as _source_ids,
    {{ union_lists('_raw_paths') }} as _raw_paths,
    {{ transform_run_id() }} as _transform_run_id
from general
group by ward_2026, month
