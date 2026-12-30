-- Distinct water fault reports per ward, month and measure group (INF-03), also per 1,000 residents (INF-05).
-- Only combinations with at least one report have a row. No row means no reports.
with flagged as (
    select
        *,
        -- Meaningless for 'unknown': two reports with no known ward do not share a place.
        case when ward_2026 <> 'unknown'
             then count(*) over (partition by ward_2026, created_date, complaint_type) > 1
        end as is_repeat
    from {{ ref('int_water_fault_report') }}
),
counted as (
    select
        ward_2026,
        month,
        measure_group,
        count(*) as reports,
        avg(has_point::int) as reports_with_coords_share,
        avg(is_repeat::int) as repeat_share,
        {{ union_lists('_source_ids') }} as _source_ids,
        {{ union_lists('_raw_paths') }} as _raw_paths
    from flagged
    group by ward_2026, month, measure_group
)
select
    c.ward_2026,
    c.month,
    c.measure_group,
    c.reports,
    p.population,
    {{ per_1000('c.reports', 'p.population') }} as per_1000,
    c.reports_with_coords_share,
    c.repeat_share,
    {{ is_provisional('c.month') }} as is_provisional,
    {{ with_population_sources('c._source_ids', 'p._source_ids') }} as _source_ids,
    c._raw_paths,
    {{ transform_run_id() }} as _transform_run_id
from counted c
left join {{ ref('harm_geo_population') }} p
    on p.area_type = 'cct_ward' and p.vintage = '2026' and p.area_code = c.ward_2026
