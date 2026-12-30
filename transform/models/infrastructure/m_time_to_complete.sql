-- EXPERIMENTAL: share of water fault reports closed within 1, 3 and 7 days (INF-07).
-- The City's recording of completion dates fell from about 97% (2023) to about 80% (2025/26), so
-- shares are published only for months where enough reports, citywide, have a completion date.
-- "Closed" is the City's own record. It does not prove that the fault was fixed.
with city_month as (
    select month, avg((completed_date is not null)::int) as completion_recorded_share
    from {{ ref('int_water_fault_report') }}
    group by month
),
ward_month as (
    select
        ward_2026,
        month,
        count(*) as reports,
        avg(coalesce(days_to_complete <= 1, false)::int) as within_1,
        avg(coalesce(days_to_complete <= 3, false)::int) as within_3,
        avg(coalesce(days_to_complete <= 7, false)::int) as within_7,
        {{ union_lists('_source_ids') }} as _source_ids,
        {{ union_lists('_raw_paths') }} as _raw_paths
    from {{ ref('int_water_fault_report') }}
    group by ward_2026, month
),
judged as (
    select w.*, c.completion_recorded_share,
           c.completion_recorded_share >= {{ var('min_completion_recorded_share') }} as usable
    from ward_month w join city_month c using (month)
)
select
    ward_2026,
    month,
    reports,
    completion_recorded_share,
    case when usable then within_1 end as closed_within_1_day_share,
    case when usable then within_3 end as closed_within_3_days_share,
    case when usable then within_7 end as closed_within_7_days_share,
    case when not usable then 'too_few_completion_dates' end as null_reason,
    {{ is_provisional('month') }} as is_provisional,
    'experimental' as status,
    _source_ids,
    _raw_paths,
    {{ transform_run_id() }} as _transform_run_id
from judged
