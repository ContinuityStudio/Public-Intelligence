-- Distinct water fault reports per ward, month and measure group (INF-03).
-- Only combinations with at least one report have a row. No row means no reports.
with flagged as (
    select
        *,
        -- Meaningless for 'unknown': two reports with no known ward do not share a place.
        case when ward_2026 <> 'unknown'
             then count(*) over (partition by ward_2026, created_date, complaint_type) > 1
        end as is_repeat
    from {{ ref('int_water_fault_report') }}
)
select
    ward_2026,
    month,
    measure_group,
    count(*) as reports,
    avg(has_point::int) as reports_with_coords_share,
    avg(is_repeat::int) as repeat_share,
    {{ is_provisional('month') }} as is_provisional,
    {{ union_lists('_source_ids') }} as _source_ids,
    {{ union_lists('_raw_paths') }} as _raw_paths,
    {{ transform_run_id() }} as _transform_run_id
from flagged
group by ward_2026, month, measure_group
