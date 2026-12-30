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
),
counted as (
    select
        ward_2026,
        month,
        count(*) as reports,
        {{ union_lists('_source_ids') }} as _source_ids,
        {{ union_lists('_raw_paths') }} as _raw_paths
    from general
    group by ward_2026, month
)
select
    c.ward_2026,
    c.month,
    c.reports,
    p.population,
    {{ per_1000('c.reports', 'p.population') }} as per_1000,
    'proxy' as label,
    {{ is_provisional('c.month') }} as is_provisional,
    {{ with_population_sources('c._source_ids', 'p._source_ids') }} as _source_ids,
    c._raw_paths,
    {{ transform_run_id() }} as _transform_run_id
from counted c
left join {{ ref('harm_geo_population') }} p
    on p.area_type = 'cct_ward' and p.vintage = '2026' and p.area_code = c.ward_2026
