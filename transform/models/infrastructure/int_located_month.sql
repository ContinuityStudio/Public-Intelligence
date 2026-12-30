-- Citywide share of water fault reports with a location, per month (INF-17). A month counts for small
-- areas when the share is high enough and every month of its half-year is settled and loaded.
with months as (
    select
        month,
        make_date(year(month), case when month(month) <= 6 then 1 else 7 end, 1) as period_start,
        avg(has_point::int) as located_share,
        {{ is_provisional('month') }} as is_provisional
    from {{ ref('int_water_fault_report') }}
    group by month
)
select
    month,
    period_start,
    located_share,
    count(*) over half = 6 and not bool_or(is_provisional) over half
        and located_share >= {{ var('min_located_share') }} as is_included
from months
window half as (partition by period_start)
